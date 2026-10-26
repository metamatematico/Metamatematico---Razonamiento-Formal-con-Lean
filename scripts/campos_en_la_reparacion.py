# -*- coding: utf-8 -*-
"""Un campo que la reparacion de imports resuelve, ¿cuenta como avance?

EL FALLO. «Demuestra el teorema espectral» (23-10-2026). El modelo escribio
`(hA : A.IsHermitian)` y la cabecera estrecha no traia
`Mathlib.LinearAlgebra.Matrix.Hermitian`. Lean contesto «Invalid field
`IsHermitian` … `Function.IsHermitian`» y `repair_imports` puso el modulo,
como hace con los campos desde el 15-10. Pero `_mejora_de_la_reparacion`
juzga la ronda por los nombres que resuelve, y solo sabia leer
identificadores: con el campo resuelto Lean siguio leyendo, encontro tantos
errores como antes y la ronda se tiro. La revision tampoco salio adelante
(«7 -> 7 errores, descartada»), y al alumno le llego el error del campo con el
diagnostico «lo que falta es `import Mathlib.LinearAlgebra.Matrix.Hermitian`»:
el import que el sistema acababa de poner, dos veces.

EL TRATAMIENTO, un interruptor: `Nucleo._CAMPOS_SON_NOMBRES`. Los campos que
Lean no encuentra se apuntan como nombres (`.IsHermitian`), y una ronda que
resuelve un campo cuenta como avance igual que una que resuelve un
identificador.

POR QUE NO PUEDE PERDER, y que se mide entonces. Con el interruptor las rondas
aceptadas solo crecen, y en el control una ronda rechazada corta el bucle con
ERROR: el estado final del tratamiento es igual o mejor por construccion. Lo
que queda por medir es CUANTO: en cuantos enunciados importa y cuantos
compilados de mas cuesta. Que no pierda se comprueba igual.

DONDE PUEDE IMPORTAR. Solo en el codigo que en algun paso de la reparacion da
«Invalid field». Si el control no ve ninguno, el tratamiento recorre el mismo
camino —Lean y la reparacion son deterministas—, no se compila otra vez y la
fila se marca «identico».

BANCOS
    herald       enunciados de Herald (Mathlib, abstracto), muestra con semilla
                 0, con los `open` y `variable` de su fuente, renombrados
                 para que no choquen con Mathlib y con su `sorry`
    grabaciones  las 66 formalizaciones grabadas (salida real del modelo)
La consulta que lo motivo se pasa aparte y no se cuenta: la app no graba el
codigo, asi que es una reconstruccion del log.

Pasos de produccion 2a-2b, los mismos de scripts/cabecera_de_los_nombres.py:
el reparador de nombres, la compilacion con la cabecera estrecha y
`Nucleo._reparar_imports` (hasta tres rondas juzgadas por
`_mejora_de_la_reparacion`). Sin revision (cuesta API) ni cascada: se mide si
el codigo ELABORA, SUCCESS o SORRY.

REGLA, escrita antes de medir: el interruptor se queda si no pierde en ningun
banco; se quita si pierde en alguno.

    python -m scripts.campos_en_la_reparacion              # ~1,5 h en el USB
    python -m scripts.campos_en_la_reparacion --herald 20 --limite 10
"""
import argparse
import asyncio
import collections
import io
import json
import os
import sys
import time
from math import comb

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402

SALIDA = dato("campos_en_la_reparacion.json")

#: La consulta que lo motivo, reconstruida del log de la app (23-10-2026): en
#: la primera ronda lo unico reparable es el campo `A.IsHermitian`.
MOTIVO = {
    "consulta": "Demuestra el teorema espectral",
    "codigo": (
        "import Mathlib\n\nopen Matrix\n\n"
        "theorem spectral_theorem_hermitian {n : ℕ} (A : Matrix (Fin n) (Fin n) ℂ)\n"
        "    (hA : A.IsHermitian) :\n"
        "    ∀ j, A *ᵥ ⇑(hA.eigenvectorBasis j) = (hA.eigenvalues j) • "
        "⇑(hA.eigenvectorBasis j) :=\n"
        "  hA.mulVec_eigenvectorBasis\n"),
}


def _con_campo(lean, res) -> bool:
    """¿Algun error de este resultado nombra un campo? Con el mismo patron que
    `Nucleo._nombres_desconocidos`: es lo unico que el interruptor mira."""
    patron = lean._RE_CAMPO
    for e in getattr(res, "error_messages", None) or []:
        m = patron.search(e or "")
        if m and m.group(1) != "notation":
            return True
    return False


async def pasar(nucleo, codigo: str, campos: bool) -> dict:
    """Los pasos 2a-2b de produccion sobre un codigo."""
    from nucleo.lean import nombres as _nom

    lean = nucleo._lean
    nucleo._CAMPOS_SON_NOMBRES = campos
    t0 = time.time()
    try:
        codigo, _ = _nom.reparar_codigo(codigo)
    except Exception:                                          # noqa: BLE001
        pass
    lean.sugerir_imports([])
    vistos = []
    original = lean.check_code

    async def contar(code, *a, **k):
        res = await original(code, *a, **k)
        vistos.append(res)
        return res

    lean.check_code = contar
    try:
        r = await lean.check_code(codigo)
        _codigo, r, hecho = await nucleo._reparar_imports(codigo, r)
    finally:
        lean.check_code = original
    primero = (r.error_messages or [""])[0]
    return {"estado": r.status.name, "errores": len(r.error_messages or []),
            "primer_error": " ".join(primero.split())[:240],
            "reparado": hecho, "compilados": len(vistos),
            "vio_campo": any(_con_campo(lean, x) for x in vistos),
            "segundos": round(time.time() - t0, 1)}


def _elabora(d) -> bool:
    return d["estado"] in ("SUCCESS", "SORRY")


def _signos(gana: int, pierde: int) -> float:
    n, k = gana + pierde, min(gana, pierde)
    return (min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n)
            if n else 1.0)


def bancos(n_herald: int) -> list:
    """(banco, id, codigo)."""
    from nucleo.grabacion import cargar
    from scripts.autoimplicit_relajado import _renombrar, de_herald

    out = []
    for k, (_f, ident, contexto, teo) in enumerate(de_herald(n_herald)):
        out.append(("herald", ident, "import Mathlib\n%s\n\n%s\n"
                    % (contexto, _renombrar(teo, k))))
    for i, f in enumerate(cargar()):
        out.append(("grabaciones", "%d · %s" % (i, f["consulta"][:60]), f["codigo"]))
    return out


def nucleo_ligero():
    """Lo que `_reparar_imports` necesita del Nucleo es su `_lean` y los
    interruptores de la clase: sin grafo ni traductor arranca en segundos."""
    from nucleo.core import Nucleo
    from nucleo.lean.client import LeanClient
    from nucleo.rutas import RAIZ
    n = Nucleo.__new__(Nucleo)
    n._lean = LeanClient(project_path=str(RAIZ))
    return n


async def main(n_herald: int, limite: int) -> int:
    casos = bancos(n_herald)
    if limite:
        por = collections.defaultdict(list)
        for c in casos:
            por[c[0]].append(c)
        casos = [c for xs in por.values() for c in xs[:limite]]
    nucleo = nucleo_ligero()
    print("casos: %s" % dict(collections.Counter(c[0] for c in casos)))
    detalle = []
    for i, (banco, ident, codigo) in enumerate(casos, 1):
        control = await pasar(nucleo, codigo, False)
        if control["vio_campo"]:
            tratamiento = await pasar(nucleo, codigo, True)
        else:
            tratamiento = dict(control, identico=True)
        detalle.append({"banco": banco, "id": ident, "control": control,
                        "tratamiento": tratamiento})
        print("  %3d/%d  %-11s %-34s %-7s %-7s%s" % (
            i, len(casos), banco, ident[:34], control["estado"],
            tratamiento["estado"], "  campo" if control["vio_campo"] else ""),
            flush=True)

    resumen = {}
    for banco in sorted({d["banco"] for d in detalle}):
        ds = [d for d in detalle if d["banco"] == banco]
        con = [d for d in ds if d["control"]["vio_campo"]]
        gana = [d["id"] for d in ds if _elabora(d["tratamiento"]) and not _elabora(d["control"])]
        pierde = [d["id"] for d in ds if _elabora(d["control"]) and not _elabora(d["tratamiento"])]
        resumen[banco] = {
            "n": len(ds),
            "elaboran_control": sum(_elabora(d["control"]) for d in ds),
            "elaboran_tratamiento": sum(_elabora(d["tratamiento"]) for d in ds),
            "con_campo": len(con),
            "gana": gana, "pierde": pierde, "p_signos": round(_signos(len(gana), len(pierde)), 4),
            "compilados_con_campo": {
                "control": round(sum(d["control"]["compilados"] for d in con) / max(1, len(con)), 2),
                "tratamiento": round(sum(d["tratamiento"]["compilados"] for d in con) / max(1, len(con)), 2)},
            "segundos_con_campo": {
                "control": round(sum(d["control"]["segundos"] for d in con) / max(1, len(con)), 1),
                "tratamiento": round(sum(d["tratamiento"]["segundos"] for d in con) / max(1, len(con)), 1)},
        }
    pierde_alguno = any(r["pierde"] for r in resumen.values())

    motivo = {"consulta": MOTIVO["consulta"],
              "nota": "reconstruido del log de la app, que no graba el codigo; no se cuenta",
              "control": await pasar(nucleo, MOTIVO["codigo"], False),
              "tratamiento": await pasar(nucleo, MOTIVO["codigo"], True)}
    nucleo._CAMPOS_SON_NOMBRES = True

    salida = {
        "que_mide": "cuantos codigos ELABORAN (SUCCESS o SORRY) tras los pasos 2a-2b "
                    "de produccion cuando una ronda de reparacion que resuelve un "
                    "campo de notacion de punto cuenta como avance",
        "nulo": "el mismo sistema con Nucleo._CAMPOS_SON_NOMBRES apagado (control)",
        "regla": "se queda si no pierde en ningun banco; se quita si pierde en alguno",
        "decision": "se quita" if pierde_alguno else "se queda",
        "fecha": time.strftime("%Y-%m-%d"),
        "resumen": resumen, "motivo": motivo, "detalle": detalle,
    }
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()      # la clave que lee scripts/alineacion.py
    except Exception:                                          # noqa: BLE001
        pass
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "=" * 64)
    for banco, r in resumen.items():
        print("  %-11s elaboran %d -> %d de %d · con campo %d · gana %d · pierde %d · "
              "p = %.4f · compilados con campo %.2f -> %.2f"
              % (banco, r["elaboran_control"], r["elaboran_tratamiento"], r["n"],
                 r["con_campo"], len(r["gana"]), len(r["pierde"]), r["p_signos"],
                 r["compilados_con_campo"]["control"],
                 r["compilados_con_campo"]["tratamiento"]))
    print("  motivo: %s -> %s" % (motivo["control"]["estado"], motivo["tratamiento"]["estado"]))
    print("-> %s · %s" % (salida["decision"], SALIDA))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--herald", type=int, default=200)
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.herald, a.limite)))
