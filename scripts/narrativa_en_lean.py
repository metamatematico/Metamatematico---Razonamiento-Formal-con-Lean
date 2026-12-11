# -*- coding: utf-8 -*-
"""La narrativa conjuntista, mostrada en Lean: qué hecho usa el tercero excluido.

El estudiante piensa en conjuntos; Lean construye sobre tipos, con un núcleo de
lógica intuicionista, y el propio Lean declara en su preludio el axioma de
elección y deduce de él, en `Init/Classical.lean`, el tercero excluido.
`MetamathProver/Verdad/Narrativa.lean` escribe cada hecho de
la narrativa conjuntista como un teorema de Lean —los conjuntos como
predicados, el complemento, los axiomas de ZFC sobre `ZFSet`— con la prueba
más corta posible. Este script lee de ese fichero los teoremas y su
docstring, pregunta a Lean con `#print axioms` de qué axiomas depende cada uno,
y escribe `data/narrativa.json`.

Un hecho es CLÁSICO si depende de `Classical.choice`: ahí entra el tercero
excluido. La lista de axiomas es la de la prueba que está en el fichero, no la
del enunciado: por eso las pruebas son mínimas. Las de Mathlib pasan casi
siempre por estructuras clásicas y dirían «clásico» incluso de lo que no lo es
(`Set.inter_compl_self` depende de `Classical.choice`; la prueba de aquí, no).

    python -m scripts.narrativa_en_lean
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
FUENTE = RAIZ + "/MetamathProver/Verdad/Narrativa.lean"
CONSULTA = RAIZ + "/tmp/narrativa_axiomas.lean"
SALIDA = RAIZ + "/data/narrativa.json"
ESPACIO = "MetamathProver.Narrativa"


def teoremas() -> list:
    """(nombre, docstring, sección) de cada teorema del fichero, en orden."""
    t = io.open(FUENTE, encoding="utf-8").read()
    out, seccion = [], ""
    patron = re.compile(r"/-! ## (.+?) -/|/--\s*(.*?)\s*-/\s*theorem\s+(\S+)", re.S)
    for m in patron.finditer(t):
        if m.group(1):
            seccion = m.group(1).strip()
        else:
            out.append({"teorema": m.group(3),
                        "dice": " ".join(m.group(2).split()),
                        "seccion": seccion})
    return out


def axiomas(nombres: list) -> dict:
    io.open(CONSULTA, "w", encoding="utf-8", newline="\n").write(
        "import MetamathProver.Verdad.Narrativa\n"
        + "".join("#print axioms %s.%s\n" % (ESPACIO, n) for n in nombres))
    r = subprocess.run(["lake", "env", "lean", CONSULTA], cwd=RAIZ, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=1800)
    salida = (r.stdout or "") + (r.stderr or "")
    res = {}
    for linea in salida.splitlines():
        m = re.match(r"'%s\.(\S+)' (does not depend on any axioms|depends on axioms: \[(.*)\])"
                     % re.escape(ESPACIO), linea.strip())
        if m:
            res[m.group(1)] = [a.strip() for a in (m.group(3) or "").split(",") if a.strip()]
    if r.returncode != 0 or len(res) != len(nombres):
        raise SystemExit("Lean no dio los axiomas de todos:\n" + salida[-2000:])
    return res


def main() -> int:
    t0 = time.time()
    ts = teoremas()
    ax = axiomas([x["teorema"] for x in ts])
    for x in ts:
        x["axiomas"] = ax[x["teorema"]]
        x["clasico"] = "Classical.choice" in x["axiomas"]
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(
        {"fecha": time.strftime("%Y-%m-%d"), "fuente": "MetamathProver/Verdad/Narrativa.lean",
         "hechos": ts}, ensure_ascii=False, indent=1))
    for x in ts:
        print("  %-24s %-9s %s" % (x["teorema"], "CLÁSICO" if x["clasico"] else "intuic.",
                                   ", ".join(x["axiomas"]) or "ninguno"))
    print("-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
