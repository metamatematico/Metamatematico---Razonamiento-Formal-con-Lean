# -*- coding: utf-8 -*-
"""`‖x‖` sin su modulo: la norma, una notacion que la cabecera no traia.

EL FALLO. Midiendo `ℂ` (scripts/complejos_en_la_cabecera.py) salio que 12 de
los 50 casos de LeanWorkbook morian, con la tabla de antes, en «expected
token»: los doce escriben `‖z‖`. La notacion de la norma vive en
`Mathlib.Analysis.Normed.Group.Defs` y no esta en la cabecera estrecha, asi que
Lean no PARSEA el enunciado y contesta con un error que no nombra nada: la
reparacion de imports no tiene que buscar. Con `Normed.Group.Defs` se parsea,
pero falta `Norm ℝ`; con `Mathlib.Analysis.Normed.Field.Basic` compila
`‖x‖ = |x|` (12,0 s frente a 11,0; 23-10-2026).

EL TRATAMIENTO. La clave «‖» en `LeanClient._TOPIC_IMPORTS`, con ese modulo.

EL NULO. La misma tabla sin la clave —el sistema de antes— sobre el mismo
codigo.

BANCOS. Solo codigo que usa `‖` y cuyo fichero normalizado CAMBIA con la clave:
en el resto los dos brazos compilan el mismo fichero.
    leanworkbook  pruebas de LeanWorkbookProofs, que COMPILAN con `import
                  Mathlib`; muestra con semilla 0
    herald        enunciados de Herald con su `sorry`; muestra con semilla 0
    ejemplos      los de data/lean_examples.json que usan `‖`
Pasos 2a-2b de produccion, como scripts/complejos_en_la_cabecera.py.

REGLA, escrita antes de medir: se queda si, sumando los bancos, gana mas de lo
que pierde; se quita si no.

    python -m scripts.normas_en_la_cabecera                # ~45 min en el USB
    python -m scripts.normas_en_la_cabecera --limite 3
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
from scripts.complejos_en_la_cabecera import _contexto, pasar, tabla_sin  # noqa: E402

SALIDA = dato("normas_en_la_cabecera.json")
CLAVE = "‖"


def tabla_sin_norma() -> list:
    return tabla_sin(CLAVE)


def _cambia(cliente, codigo: str) -> bool:
    """¿Usa `‖` y la clave cambia el fichero que compila Lean?"""
    if CLAVE not in codigo:
        return False
    cliente._TOPIC_IMPORTS = tabla_sin_norma()
    antes = cliente._normalize_code(codigo)
    cliente.__dict__.pop("_TOPIC_IMPORTS", None)
    return cliente._normalize_code(codigo) != antes


def bancos(cliente, n_lw: int, n_herald: int):
    from datasets import load_from_disk
    from scripts.autoimplicit_relajado import _NOMBRE, _renombrar

    lw = load_from_disk("E:/MetamatematicoDataSet/LeanWorkbookProofs")
    textos, ids = lw["full_proof"], lw["problem_id"]
    de_lw = [("leanworkbook", ids[i], textos[i]) for i in range(len(textos))
             if _cambia(cliente, textos[i] or "")]

    he = load_from_disk("E:/MetamatematicoDataSet/Herald_proofs")
    cabeceras, teoremas, hids = he["header"], he["formal_theorem"], he["id"]
    de_he = []
    for k in range(len(teoremas)):
        teo = (teoremas[k] or "").strip()
        if CLAVE not in teo:
            continue
        ctx = _contexto(cabeceras[k])
        if ctx is None or not teo.endswith("sorry") or not _NOMBRE.search(teo):
            continue
        codigo = "import Mathlib\n%s\n\n%s\n" % (ctx, _renombrar(teo, k))
        if _cambia(cliente, codigo):
            de_he.append(("herald", str(hids[k]), codigo))

    de_ej = []
    for xs in json.load(io.open(dato("lean_examples.json"), encoding="utf-8")).values():
        for x in xs:
            codigo = ("import Mathlib\nopen BigOperators Real Nat Topology Rat\n\n%s\n"
                      % (x.get("statement") or "").strip())
            if _cambia(cliente, codigo):
                de_ej.append(("ejemplos", x.get("name", ""), codigo))

    elegibles = {"leanworkbook": len(de_lw), "herald": len(de_he), "ejemplos": len(de_ej)}
    rng = random.Random(0)
    rng.shuffle(de_lw)
    rng.shuffle(de_he)
    return de_lw[:n_lw] + de_he[:n_herald] + de_ej, elegibles


async def main(n_lw: int, n_herald: int, limite: int) -> int:
    nucleo = nucleo_ligero()
    casos, elegibles = bancos(nucleo._lean, n_lw, n_herald)
    if limite:
        por = collections.defaultdict(list)
        for c in casos:
            por[c[0]].append(c)
        casos = [c for xs in por.values() for c in xs[:limite]]
    print("elegibles: %s · se pasan: %s" % (
        elegibles, dict(collections.Counter(c[0] for c in casos))))

    detalle = []
    for i, (banco, ident, codigo) in enumerate(casos, 1):
        control = await pasar(nucleo, codigo, False, control=tabla_sin_norma)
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
                d["control"]["primer_error"][:40]
                for d in ds if not _elabora(d["control"])).most_common(6)),
        }
    gana_t = sum(len(r["gana"]) for r in resumen.values())
    pierde_t = sum(len(r["pierde"]) for r in resumen.values())
    salida = {
        "que_mide": "cuanto codigo que usa ‖ ELABORA (SUCCESS o SORRY) tras los pasos "
                    "2a-2b de produccion cuando «‖» trae Mathlib.Analysis.Normed.Field.Basic",
        "nulo": "la misma tabla _TOPIC_IMPORTS sin la clave «‖» (control)",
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
    ap.add_argument("--leanworkbook", type=int, default=40)
    ap.add_argument("--herald", type=int, default=40)
    ap.add_argument("--limite", type=int, default=0)
    a = ap.parse_args()
    raise SystemExit(asyncio.run(main(a.leanworkbook, a.herald, a.limite)))
