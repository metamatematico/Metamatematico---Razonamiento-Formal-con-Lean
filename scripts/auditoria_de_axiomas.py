# -*- coding: utf-8 -*-
"""¿De qué axiomas depende cada prueba que el sistema dio por verificada?

POR QUÉ (27-10-2026). Un VERIFICADO dice que el núcleo de Lean aceptó la
prueba, pero Lean acepta también un fichero que declara su propio `axiom`, y
el verificador del sistema no mira `#print axioms`. Una prueba solo cuenta si
depende únicamente de los tres axiomas de Lean: `propext`, `Classical.choice` y
`Quot.sound`.

Las primeras formalizaciones y el suelo ya los traen del censo
(`ramas_con_mathlib_entera.compilar_casos` imprime los axiomas de cada
teorema); aquí se compilan, con Mathlib entera, las pruebas FINALES de
completo, las que salen de la reparación y que el sistema juzgó con su
cabecera. No gasta API: compila.

    python -m scripts.auditoria_de_axiomas data/campana_banco_a_2026-10-27.json ...
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402
from scripts import ramas_con_mathlib_entera as R                  # noqa: E402

#: Los tres axiomas de Lean. Cualquier otro —uno declarado en el propio
#: fichero, `Lean.ofReduceBool` de `native_decide`, `sorryAx`— no cuenta.
ESTANDAR = frozenset({"propext", "Classical.choice", "Quot.sound"})

SALIDA = dato("auditoria_de_axiomas_2026-10-27.json")


def verificadas(ruta: str, config: str = "completo") -> list:
    """(id, código) de las filas que el sistema dio por verificadas."""
    d = json.load(io.open(ruta, encoding="utf-8"))
    return [(f["id"], f.get("codigo") or "") for f in d.get("filas") or []
            if f.get("config") == config and not f.get("error")
            and str(f.get("veredicto")).endswith("SUCCESS")]


def juzgar(veredictos: list) -> dict:
    """Cuántas dependen solo de los tres, cuáles no y cuáles no se pudieron
    auditar (con Mathlib entera no elaboran o fallan)."""
    limpias, fuera, sin_auditar = 0, [], []
    for i, v in veredictos:
        if v["estado"] != "SUCCESS":
            sin_auditar.append({"id": i, "estado": v["estado"], "error": v.get("primer_error", "")})
        elif set(v.get("axiomas") or ()) - ESTANDAR:
            fuera.append({"id": i, "axiomas": v["axiomas"]})
        else:
            limpias += 1
    return {"solo_los_tres": limpias, "con_otros_axiomas": fuera, "sin_auditar": sin_auditar}


def main(rutas: list, salida=SALIDA) -> int:
    resultado = {"que_mide": "los axiomas de las pruebas finales que el sistema dio por "
                             "verificadas, compiladas con Mathlib entera",
                 "estandar": sorted(ESTANDAR), "fecha": time.strftime("%Y-%m-%d"),
                 "tandas": {}}
    print("=== LOS AXIOMAS DE LO VERIFICADO ===")
    for ruta in rutas:
        filas = verificadas(ruta)
        t0 = time.time()
        veredictos = R.con_mathlib_entera([c for _i, c in filas])
        j = juzgar(list(zip([i for i, _c in filas], veredictos)))
        resultado["tandas"][os.path.basename(ruta)] = dict(verificadas=len(filas), **j)
        print("  %-40s %3d verificadas · solo los tres %3d · con otros %d · sin auditar %d  (%.0f s)"
              % (os.path.basename(ruta), len(filas), j["solo_los_tres"],
                 len(j["con_otros_axiomas"]), len(j["sin_auditar"]), time.time() - t0))
        for f in j["con_otros_axiomas"]:
            print("     OTROS AXIOMAS: %s %s" % (f["id"], f["axiomas"]))
    json.dump(resultado, io.open(salida, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("-> %s" % salida)
    return 1 if any(t["con_otros_axiomas"] for t in resultado["tandas"].values()) else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("campanas", nargs="+", help="ficheros de campaña")
    ap.add_argument("--salida", default=str(SALIDA))
    a = ap.parse_args()
    raise SystemExit(main(a.campanas, a.salida))
