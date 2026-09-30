# -*- coding: utf-8 -*-
"""La puerta de una tanda sobre problemas de CONCURSO: LeanWorkbook.

POR QUE ESTE BANCO
------------------
La tanda 2 se midio primero contra ProofNet y contra docstrings y Herald
restringidos a sus modulos. Solo `convexity` y `finite-sets` pasaban. Pero
varios conceptos de la tanda —sumatorias, exponencial y logaritmo,
trigonometria, cuerpos ordenados, intervalos— viven en problemas de concurso,
y esos bancos casi no los contienen: un banco que no contiene el fenomeno no
puede medirlo.

LeanWorkbook trae 25 214 problemas de concurso con su enunciado en lenguaje
natural y su formalizacion en Lean 4. La verdad de cada fila son los
identificadores de la firma formal, con la misma regla que Herald.

LAS RAMAS, EXPLICITAS
---------------------
    A'    la tanda presente y CALLADA: sus conceptos no ofrecen nombres
    B_c   solo habla el concepto c; el resto de la tanda, callada
    B     habla toda la tanda
    A0    el grafo del commit anterior, sin la tanda (`--grafo-sin-tanda`,
          corrido en otra copia del repositorio)

Cada B_c se compara con A', que tiene la misma estructura: la unica diferencia
es la voz de c.

LA PUERTA, ESCRITA ANTES DE MEDIR (29-09-2026)
----------------------------------------------
Un concepto c pasa en concurso si, sobre la misma muestra de LeanWorkbook:
    cobertura(B_c) > cobertura(A')   y   precision(B_c) >= precision(A')
y en ProofNet la precision de B_c no baja de la de A'.

Lo que se decide con esto y con la zona de Herald y docstrings lo decide una
persona: aqui solo se mide.

Sin API.

    python -m scripts.puerta_de_concurso
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import os
import random
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
LEANWORKBOOK = "E:/MetamatematicoDataSet/LeanWorkbook"
SALIDA = RAIZ + "/data/puerta_concurso.json"
#: LAS FILAS VAN APARTE, fuera del repositorio (`data/_*.json` esta en
#: .gitignore): son 4 000 enunciados de LeanWorkbook, que `cargar_muestra`
#: reconstruye con la semilla. El resultado no necesita redistribuirlos.
FILAS = RAIZ + "/data/_puerta_concurso_filas.json"
SEMILLA = 20260929
MUESTRA = 4000
MINIMO_PALABRAS = 5


def cargar_muestra() -> list:
    from datasets import load_from_disk
    from scripts.banco_herald import _limpiar, _oro
    d = load_from_disk(LEANWORKBOOK)
    filas = []
    for x in d:
        nl = _limpiar(x.get("natural_language_statement") or "")
        if len(nl.split()) < MINIMO_PALABRAS:
            continue
        oro = _oro(x.get("formal_statement") or "")
        oro = {n for n in oro if not n.startswith("lean_workbook")}
        if oro:
            filas.append({"informal": nl, "oro": sorted(oro)})
    rnd = random.Random(SEMILLA)
    rnd.shuffle(filas)
    return filas[:MUESTRA]


def silenciar(hablan):
    """Que de la tanda solo ofrezcan nombres los de `hablan`.

    Son DOS llaves y hay que girar las dos. Desde que la decision de la tanda
    dejo a seis conceptos en `CALLAN_EN_EL_PROMPT`, el runtime y el banco
    preguntan tambien `ofrece_nombres`; tocando solo `nombres_de_trabajo`, la
    rama B_c de un concepto callado salia identica a A' por construccion, y
    esta puerta ya no podia medir a los que callan —que es para lo que se
    vuelve a correr—.
    """
    import nucleo.graph.interpretacion as I
    tanda = getattr(I, "TANDA_CURACION_2", frozenset())
    orig = getattr(I, "_nombres_de_trabajo_original", I.nombres_de_trabajo)
    I._nombres_de_trabajo_original = orig
    orig_of = getattr(I, "_ofrece_nombres_original", I.ofrece_nombres)
    I._ofrece_nombres_original = orig_of

    def f(clave):
        if clave in tanda and clave not in hablan:
            return ""
        return orig(clave)

    def ofrece(clave):
        return (clave in hablan) if clave in tanda else orig_of(clave)
    I.nombres_de_trabajo = f
    I.ofrece_nombres = ofrece


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grafo-sin-tanda", action="store_true",
                    help="mide A0 con las filas guardadas; correr en una copia "
                         "del repositorio sin la tanda")
    ap.add_argument("--filas", default=FILAS,
                    help="de donde leer las filas (para A0)")
    args = ap.parse_args()
    from nucleo.core import PLAZAS_CON_NOMBRES as K
    from scripts.puerta_de_tanda import medir, proofnet

    if args.grafo_sin_tanda:
        guardadas = json.load(io.open(args.filas, encoding="utf-8"))
        # el formato viejo las llevaba dentro del resultado
        filas = guardadas["filas"] if isinstance(guardadas, dict) else guardadas
        r = {"leanworkbook": medir(filas, K), "proofnet": proofnet(K)}
        print(json.dumps(r))
        return 0

    import nucleo.graph.interpretacion as I
    tanda = sorted(I.TANDA_CURACION_2)
    filas = cargar_muestra()
    print("LeanWorkbook: %d filas (semilla %d)" % (len(filas), SEMILLA))
    # REANUDABLE. Cada corrida tarda ~8 min y la primera la corto un apagon a
    # la quinta: se guarda cada rama al terminarla y se salta al volver.
    #
    # PERO SOLO SOBRE EL MISMO GRAFO Y LOS MISMOS NOMBRES. El control solo
    # miraba la semilla y la muestra: volver a correr tras cambiar el grafo
    # habria reusado en silencio las ramas del grafo viejo. Y se borra al
    # terminar, que es cuando deja de ser un control para ser un sobrante.
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import huella
    _n = Nucleo.__new__(Nucleo)
    _n._graph = SkillCategory()
    Nucleo._load_foundational_skills(_n)
    firma = {"grafo": huella(_n._graph),
             "nombres": {c: I.nombres_de_trabajo(c) for c in tanda}}
    res = {}
    parcial = SALIDA + ".parcial"
    if os.path.exists(parcial):
        guardado = json.load(io.open(parcial, encoding="utf-8"))
        if (guardado.get("semilla") == SEMILLA and guardado.get("muestra") == len(filas)
                and guardado.get("firma") == firma):
            res = guardado["resultados"]
            print("reanudando: ya medidas %s" % sorted(res))
        else:
            print("hay un control de otra corrida (otro grafo, otros nombres u "
                  "otra muestra): se ignora")
    for etq, hablan in ([("A'", set())] + [(c, {c}) for c in tanda]
                        + [("B", set(tanda))]):
        if etq in res:
            continue
        silenciar(hablan)
        t0 = time.time()
        res[etq] = {"leanworkbook": medir(filas, K), "proofnet": proofnet(K)}
        lw, pn = res[etq]["leanworkbook"], res[etq]["proofnet"]
        print("%-24s LW prec %6.2f cob %6.2f (tp %d fp %d) · ProofNet prec %6.2f   %.0f s"
              % (etq, lw["precision"], lw["cobertura"], lw["tp"], lw["fp"],
                 pn["precision"], time.time() - t0), flush=True)
        io.open(parcial, "w", encoding="utf-8").write(json.dumps(
            {"semilla": SEMILLA, "muestra": len(filas), "firma": firma,
             "resultados": res}, ensure_ascii=False, indent=1))
    silenciar(set(tanda))

    a = res["A'"]
    veredicto = {}
    for c in tanda:
        b = res[c]
        pasa = (b["leanworkbook"]["cobertura"] > a["leanworkbook"]["cobertura"]
                and b["leanworkbook"]["precision"] >= a["leanworkbook"]["precision"]
                and b["proofnet"]["precision"] >= a["proofnet"]["precision"])
        veredicto[c] = "pasa" if pasa else "no"
    print("\nPASAN EN CONCURSO:", [c for c, v in veredicto.items() if v == "pasa"])
    io.open(FILAS, "w", encoding="utf-8").write(json.dumps(filas, ensure_ascii=False))
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "fecha": time.strftime("%Y-%m-%d %H:%M"), "k": K, "semilla": SEMILLA,
        "muestra": len(filas), "resultados": res, "veredicto": veredicto,
        "filas": {"en": "data/_puerta_concurso_filas.json", "n": len(filas)}},
        ensure_ascii=False, indent=1))
    os.remove(parcial)
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
