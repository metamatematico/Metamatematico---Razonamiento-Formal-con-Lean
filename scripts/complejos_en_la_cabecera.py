# -*- coding: utf-8 -*-
"""`ℂ` sin su modulo: una notacion de una letra que la cabecera no traia.

EL FALLO. `_normalize_code` cambia `import Mathlib` por la cabecera estrecha, y
`_TOPIC_IMPORTS` añadia el modulo de los numeros complejos solo si el codigo
decia «Complex». La notacion `ℂ` vive en `Mathlib.Data.Complex.Basic`, junto
con sus instancias; sin ella `ℂ` es un identificador de UNA letra, y
`relaxedAutoImplicit false` deja que esos sigan volviendose variables. El
enunciado elabora con `ℂ` como un tipo cualquiera y Lean contesta «failed to
synthesize Star ℂ» o «NonUnitalNonAssocSemiring ℂ», que no nombran nada que
reparar. «Demuestra el teorema espectral» (23-10-2026): resuelto el campo
`IsHermitian`, era lo siguiente que salia.

EL TRATAMIENTO. «ℂ» entra en las claves que ya traian
`Mathlib.Analysis.SpecialFunctions.Complex.Circle` cuando el codigo decia
«Complex». Con la cache caliente compila en los mismos ~13 s que
`Mathlib.Data.Complex.Basic` (medido el 23-10), y trae ademas la norma y la
exponencial.

EL NULO. La misma tabla sin «ℂ» —el sistema de antes— sobre el mismo codigo.

BANCOS. Solo codigo que usa `ℂ` y que con la tabla de antes se queda sin el
modulo tras normalizar; en el resto los dos brazos compilan el mismo fichero.
    leanworkbook  pruebas de LeanWorkbookProofs, que COMPILAN con `import
                  Mathlib`; muestra con semilla 0
    herald        enunciados de Herald con su `sorry`, con los `open` y
                  `variable` de su fuente; muestra con semilla 0
    ejemplos      los de data/lean_examples.json que usan `ℂ`: van al prompt
                  como ejemplos few-shot
Pasos 2a-2b de produccion, como scripts/campos_en_la_reparacion.py: el
reparador de nombres, la compilacion con la cabecera estrecha y
`Nucleo._reparar_imports`. Se mide si el codigo ELABORA, SUCCESS o SORRY.

REGLA, escrita antes de medir: se queda si, sumando los bancos, gana mas de lo
que pierde; se quita si no.

    python -m scripts.complejos_en_la_cabecera             # ~45 min en el USB
    python -m scripts.complejos_en_la_cabecera --limite 3
"""
import argparse
import asyncio
import collections
import io
import json
import os
import random
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402
from scripts.campos_en_la_reparacion import (                      # noqa: E402
    _elabora, _signos, nucleo_ligero)

SALIDA = dato("complejos_en_la_cabecera.json")


def tabla_sin(clave: str) -> list:
    """`_TOPIC_IMPORTS` sin una de sus claves: el sistema de antes de ponerla."""
    from nucleo.lean.client import LeanClient
    return [([k for k in claves if k != clave], mod)
            for claves, mod in LeanClient._TOPIC_IMPORTS]


def tabla_sin_c() -> list:
    """`_TOPIC_IMPORTS` como estaba: sin la clave «ℂ»."""
    return tabla_sin("ℂ")


def _sin_su_modulo(cliente, codigo: str) -> bool:
    """¿Usa `ℂ` y, normalizado, ningun import trae los complejos?"""
    if "ℂ" not in codigo:
        return False
    norm = cliente._normalize_code(codigo)
    return not any("Complex" in l for l in norm.splitlines()
                   if l.strip().startswith("import "))


def _contexto(header: str):
    """Los `open`, `variable` y `universe` de la fuente, como en
    scripts/autoimplicit_relajado.py; None si hay algo mas (namespace...)."""
    contexto, sigue = [], False
    for linea in (header or "").splitlines():
        s = linea.strip()
        if not s or s.startswith("import "):
            sigue = False
            continue
        if s.startswith(("open ", "variable", "universe")):
            contexto.append(linea)
            sigue = True
        elif sigue and linea[:1].isspace():
            contexto.append(linea)
        else:
            return None
    return "\n".join(contexto)


def bancos(cliente, n_lw: int, n_herald: int):
    """(casos, elegibles por banco). El cliente lleva ya la tabla de antes."""
    from datasets import load_from_disk
    from scripts.autoimplicit_relajado import _NOMBRE, _renombrar

    lw = load_from_disk("E:/MetamatematicoDataSet/LeanWorkbookProofs")
    textos, ids = lw["full_proof"], lw["problem_id"]
    de_lw = [("leanworkbook", ids[i], textos[i]) for i in range(len(textos))
             if _sin_su_modulo(cliente, textos[i] or "")]

    he = load_from_disk("E:/MetamatematicoDataSet/Herald_proofs")
    cabeceras, teoremas, hids = he["header"], he["formal_theorem"], he["id"]
    de_he = []
    for k in range(len(teoremas)):
        teo = (teoremas[k] or "").strip()
        if "ℂ" not in teo + (cabeceras[k] or ""):
            continue
        ctx = _contexto(cabeceras[k])
        if ctx is None or not teo.endswith("sorry") or not _NOMBRE.search(teo):
            continue
        codigo = "import Mathlib\n%s\n\n%s\n" % (ctx, _renombrar(teo, k))
        if _sin_su_modulo(cliente, codigo):
            de_he.append(("herald", str(hids[k]), codigo))

    de_ej = []
    for xs in json.load(io.open(dato("lean_examples.json"), encoding="utf-8")).values():
        for x in xs:
            codigo = ("import Mathlib\nopen BigOperators Real Nat Topology Rat\n\n%s\n"
                      % (x.get("statement") or "").strip())
            if _sin_su_modulo(cliente, codigo):
                de_ej.append(("ejemplos", x.get("name", ""), codigo))

    elegibles = {"leanworkbook": len(de_lw), "herald": len(de_he), "ejemplos": len(de_ej)}
    rng = random.Random(0)
    rng.shuffle(de_lw)
    rng.shuffle(de_he)
    return de_lw[:n_lw] + de_he[:n_herald] + de_ej, elegibles


async def pasar(nucleo, codigo: str, con_c: bool, control=tabla_sin_c) -> dict:
    """Los pasos 2a-2b de produccion, con la tabla de hoy o con la de antes
    (`control`, la tabla sin la clave que se mide)."""
    from nucleo.lean import nombres as _nom

    lean = nucleo._lean
    if con_c:
        lean.__dict__.pop("_TOPIC_IMPORTS", None)
    else:
        lean._TOPIC_IMPORTS = control()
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
        lean.__dict__.pop("_TOPIC_IMPORTS", None)
    primero = (r.error_messages or [""])[0]
    return {"estado": r.status.name, "errores": len(r.error_messages or []),
            "primer_error": " ".join(primero.split())[:240],
            "reparado": hecho, "compilados": len(vistos),
            "segundos": round(time.time() - t0, 1)}


async def main(n_lw: int, n_herald: int, limite: int) -> int:
    nucleo = nucleo_ligero()
    nucleo._lean._TOPIC_IMPORTS = tabla_sin_c()
    casos, elegibles = bancos(nucleo._lean, n_lw, n_herald)
    nucleo._lean.__dict__.pop("_TOPIC_IMPORTS", None)
    if limite:
        por = collections.defaultdict(list)
        for c in casos:
            por[c[0]].append(c)
        casos = [c for xs in por.values() for c in xs[:limite]]
    print("elegibles: %s · se pasan: %s" % (
        elegibles, dict(collections.Counter(c[0] for c in casos))))

    detalle = []
    for i, (banco, ident, codigo) in enumerate(casos, 1):
        control = await pasar(nucleo, codigo, False)
        tratamiento = await pasar(nucleo, codigo, True)
        detalle.append({"banco": banco, "id": ident, "control": control,
                        "tratamiento": tratamiento})
        print("  %3d/%d  %-12s %-28s %-7s %-7s  %s" % (
            i, len(casos), banco, str(ident)[:28], control["estado"],
            tratamiento["estado"], control["primer_error"][:60]), flush=True)

    resumen = {}
    for banco in ("leanworkbook", "herald", "ejemplos"):
        ds = [d for d in detalle if d["banco"] == banco]
        if not ds:
            continue
        gana = [d["id"] for d in ds if _elabora(d["tratamiento"]) and not _elabora(d["control"])]
        pierde = [d["id"] for d in ds if _elabora(d["control"]) and not _elabora(d["tratamiento"])]
        resumen[banco] = {
            "elegibles": elegibles[banco], "n": len(ds),
            "elaboran_control": sum(_elabora(d["control"]) for d in ds),
            "elaboran_tratamiento": sum(_elabora(d["tratamiento"]) for d in ds),
            "gana": gana, "pierde": pierde,
            "p_signos": round(_signos(len(gana), len(pierde)), 4),
            "segundos": {
                "control": round(sum(d["control"]["segundos"] for d in ds) / len(ds), 1),
                "tratamiento": round(sum(d["tratamiento"]["segundos"] for d in ds) / len(ds), 1)},
            "primer_error_del_control": dict(collections.Counter(
                ("failed to synthesize" if "failed to synthesize" in d["control"]["primer_error"]
                 else d["control"]["primer_error"][:40])
                for d in ds if not _elabora(d["control"])).most_common(6)),
        }
    gana_t = sum(len(r["gana"]) for r in resumen.values())
    pierde_t = sum(len(r["pierde"]) for r in resumen.values())
    salida = {
        "que_mide": "cuanto codigo que usa ℂ ELABORA (SUCCESS o SORRY) tras los pasos "
                    "2a-2b de produccion cuando «ℂ» trae el modulo de los complejos",
        "nulo": "la misma tabla _TOPIC_IMPORTS sin la clave «ℂ» (control)",
        "regla": "se queda si, sumando los bancos, gana mas de lo que pierde; se quita si no",
        "decision": "se queda" if gana_t > pierde_t else "se quita",
        "total": {"gana": gana_t, "pierde": pierde_t,
                  "p_signos": round(_signos(gana_t, pierde_t), 6)},
        "fecha": time.strftime("%Y-%m-%d"),
        "resumen": resumen, "detalle": detalle,
    }
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()      # la clave que lee scripts/alineacion.py
    except Exception:                                          # noqa: BLE001
        pass
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "=" * 64)
    for banco, r in resumen.items():
        print("  %-12s elegibles %4d · pasados %3d · elaboran %3d -> %3d · gana %d · "
              "pierde %d · p = %.4f · %.1f s -> %.1f s"
              % (banco, r["elegibles"], r["n"], r["elaboran_control"],
                 r["elaboran_tratamiento"], len(r["gana"]), len(r["pierde"]),
                 r["p_signos"], r["segundos"]["control"], r["segundos"]["tratamiento"]))
    print("-> %s (gana %d, pierde %d) · %s" % (salida["decision"], gana_t, pierde_t, SALIDA))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--leanworkbook", type=int, default=50)
    ap.add_argument("--herald", type=int, default=30)
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.leanworkbook, a.herald, a.limite)))
