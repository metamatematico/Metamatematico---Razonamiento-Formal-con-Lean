# -*- coding: utf-8 -*-
"""La puerta de una tanda de conceptos: entra si mejora donde debe y no
empeora donde no debe.

LAS DOS RAMAS, DEFINIDAS FUERA DEL CODIGO QUE SE MIDE
-----------------------------------------------------
Los bancos de Herald y docstrings traen un `--tanda` cuyo control «sin la
tanda» quita los nodos de la tanda DESPUES del corte de los diez primeros del
emparejador: si un nodo de la tanda ocupaba una plaza, el que desplazo no
vuelve. No es el grafo sin la tanda. Y con `--tanda` escriben encima de la
medicion global.

Aqui las dos ramas son dos corridas del mismo programa sobre dos grafos:

    A   el grafo ANTES de la tanda     python -m scripts.puerta_de_tanda --antes
    B   el grafo CON la tanda          python -m scripts.puerta_de_tanda --despues

A se guarda antes de tocar `math_domains.py`; B se compara contra lo
guardado. Las filas de la zona se fijan en A y se reutilizan en B, asi que las
dos ramas miden exactamente lo mismo.

LA PUERTA, ESCRITA ANTES DE MEDIR
---------------------------------
  * GLOBAL (ProofNet, 371 enunciados de libro de texto): la precision de B no
    baja respecto a la de A. Es la regla de la tanda anterior: «si la
    precision baja, esa tanda no entra».
  * ZONA (docstrings y teoremas de Herald de los modulos donde viven los
    nombres de la tanda): en los dos bancos la cobertura de B SUBE y su
    precision no baja.

Si falla cualquiera, la tanda no entra tal cual: se mira por que (la tanda
anterior bajaba la precision porque entraba en plaza por un token del id) y
se decide.

LA PUERTA DE LA TANDA 3, ESCRITA ANTES DE MEDIR (03-10-2026)
------------------------------------------------------------
La tanda 3 (`scripts/tanda_3.py`) no busca vocabulario: sus cuatro conceptos
van callados en el prompt y las demas clases entran como anclas que el prompt
no ve. Su efecto en los nombres que se ofrecen debe ser NULO, y eso es lo que
se exige (`--regla neutra`): ProofNet no baja en precision, y en la zona no
bajan ni la precision ni la cobertura. Lo que la tanda gana se mide en F, no
aqui. La regla se guarda con la rama A, y la B usa la guardada.

Cada tanda tiene sus propios ficheros (`--propuesta`, `--salida`, `--filas`),
para que medir una no borre el registro de la anterior.

Sin API.
"""
from __future__ import annotations

import argparse
import io
import json
import logging
import os
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
PROPUESTA = RAIZ + "/data/tanda_propuesta.json"
SALIDA = RAIZ + "/data/puerta_tanda.json"
#: LAS FILAS VAN APARTE, fuera del repositorio (`data/_*.json` esta en
#: .gitignore). Son texto de Herald y de los docstrings de Mathlib: el
#: resultado no necesita redistribuirlo, y `filas_de_la_zona` las reconstruye
#: desde los modulos de la zona, que si van en el resultado.
FILAS = RAIZ + "/data/_puerta_tanda_filas.json"


def zona_de_modulos() -> list:
    d = json.load(io.open(PROPUESTA, encoding="utf-8"))
    return sorted({m for c in d["candidatos"].values() for m in c["modulos"]})


def filas_de_la_zona(mods: list) -> dict:
    """Las filas de docstrings y de Herald que caen en los modulos de la zona."""
    from scripts import banco_docstrings as BD
    from scripts import banco_herald as BH
    ficheros = [os.path.join(BD.MATHLIB, m.replace("Mathlib.", "", 1).replace(".", "/") + ".lean")
                for m in mods]
    ficheros = [f for f in ficheros if os.path.exists(f)]
    doc, _ = BD.extraer(ficheros)
    modulo_de = {}
    for l in io.open(RAIZ + "/data/lemas_mathlib.jsonl", encoding="utf-8"):
        x = json.loads(l)
        modulo_de[x["nombre"]] = x.get("modulo")
    her_todo, _ = BH.cargar(False)
    zona = set(mods)
    her = [f for f in her_todo if modulo_de.get(f["nombre"]) in zona]
    return {"docstrings": [{"informal": f["informal"], "oro": f["oro"]} for f in doc],
            "herald": [{"informal": f["informal"], "oro": f["oro"]} for f in her]}


def medir(filas: list, k: int) -> dict:
    """Precision y cobertura de los nombres que el grafo ofrece, con la regla
    del runtime (`ofrecidos_de`)."""
    import re
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.texto import normalizar as _norm
    from scripts.recuperacion_contra_proofnet import ofrecidos_de
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    tp = fp = fn = con = 0
    for f in filas:
        oro = set()
        for x in f["oro"]:
            oro.add(_norm(x))
            oro.add(_norm(x.split(".")[0]))
        ofr = ofrecidos_de(n, Nucleo._match_skills_to_query(n, f["informal"], g),
                           k, f["informal"])
        con += bool(ofr)
        tp += len(ofr & oro)
        fp += len(ofr - oro)
        fn += len(oro - ofr)
    return {"n": len(filas), "tp": tp, "fp": fp, "fn": fn, "con_algo": con,
            "precision": round(100.0 * tp / (tp + fp), 2) if tp + fp else 0.0,
            "cobertura": round(100.0 * tp / (tp + fn), 2) if tp + fn else 0.0}


def proofnet(k: int) -> dict:
    """ProofNet con la misma regla; el oro es el de su script."""
    from scripts.recuperacion_contra_proofnet import cargar, nombres_de_oro
    filas = []
    for _id, nl, formal in cargar():
        oro = nombres_de_oro(formal)
        if oro:
            filas.append({"informal": nl, "oro_norm": oro})
    # nombres_de_oro ya normaliza: se mide aparte para no normalizar dos veces
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from scripts.recuperacion_contra_proofnet import ofrecidos_de
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    tp = fp = fn = con = 0
    for f in filas:
        ofr = ofrecidos_de(n, Nucleo._match_skills_to_query(n, f["informal"], g),
                           k, f["informal"])
        con += bool(ofr)
        tp += len(ofr & f["oro_norm"])
        fp += len(ofr - f["oro_norm"])
        fn += len(f["oro_norm"] - ofr)
    return {"n": len(filas), "tp": tp, "fp": fp, "fn": fn, "con_algo": con,
            "precision": round(100.0 * tp / (tp + fp), 2) if tp + fp else 0.0,
            "cobertura": round(100.0 * tp / (tp + fn), 2) if tp + fn else 0.0}


def main() -> int:
    global PROPUESTA, SALIDA, FILAS
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--antes", action="store_true")
    g.add_argument("--despues", action="store_true")
    # cada tanda con sus ficheros; por defecto, los de la tanda 2
    ap.add_argument("--propuesta", default=PROPUESTA)
    ap.add_argument("--salida", default=SALIDA)
    ap.add_argument("--filas", default=FILAS)
    ap.add_argument("--regla", choices=("mejora", "neutra"), default="mejora",
                    help="solo con --antes: queda guardada con la rama A")
    args = ap.parse_args()
    PROPUESTA, SALIDA, FILAS = args.propuesta, args.salida, args.filas
    from nucleo.core import PLAZAS_CON_NOMBRES as K
    from nucleo.graph.huella import huella_viva

    if args.antes:
        mods = zona_de_modulos()
        zona = filas_de_la_zona(mods)
        print("zona: %d modulos · %d docstrings · %d teoremas de Herald"
              % (len(mods), len(zona["docstrings"]), len(zona["herald"])))
        io.open(FILAS, "w", encoding="utf-8").write(json.dumps(zona, ensure_ascii=False))
        guardado = {"k": K, "modulos": mods, "regla": args.regla,
                    "filas": {"en": os.path.relpath(FILAS, RAIZ).replace("\\", "/"),
                              "docstrings": len(zona["docstrings"]),
                              "herald": len(zona["herald"])},
                    "A": {"grafo": huella_viva(), "fecha": time.strftime("%Y-%m-%d %H:%M"),
                          "proofnet": proofnet(K),
                          "docstrings": medir(zona["docstrings"], K),
                          "herald": medir(zona["herald"], K)}}
        io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(guardado, ensure_ascii=False, indent=1))
        for b in ("proofnet", "docstrings", "herald"):
            print("A %-10s %s" % (b, guardado["A"][b]))
        return 0

    guardado = json.load(io.open(SALIDA, encoding="utf-8"))
    if os.path.exists(FILAS):
        zona = json.load(io.open(FILAS, encoding="utf-8"))
    else:
        print("no estan las filas de A (%s): se reconstruyen desde sus modulos" % FILAS)
        zona = filas_de_la_zona(guardado["modulos"])
    for b in ("docstrings", "herald"):
        if len(zona[b]) != guardado["filas"][b]:
            raise SystemExit("las filas de %s no son las de A (%d frente a %d): "
                             "las dos ramas no medirian lo mismo"
                             % (b, len(zona[b]), guardado["filas"][b]))
    B = {"grafo": huella_viva(), "fecha": time.strftime("%Y-%m-%d %H:%M"),
         "proofnet": proofnet(guardado["k"]),
         "docstrings": medir(zona["docstrings"], guardado["k"]),
         "herald": medir(zona["herald"], guardado["k"])}
    A = guardado["A"]
    fallos = []
    if B["proofnet"]["precision"] < A["proofnet"]["precision"]:
        fallos.append("ProofNet: la precision baja %.2f -> %.2f"
                      % (A["proofnet"]["precision"], B["proofnet"]["precision"]))
    regla = guardado.get("regla", "mejora")
    for b in ("docstrings", "herald"):
        if regla == "mejora" and not B[b]["cobertura"] > A[b]["cobertura"]:
            fallos.append("%s: la cobertura no sube %.2f -> %.2f"
                          % (b, A[b]["cobertura"], B[b]["cobertura"]))
        if regla == "neutra" and B[b]["cobertura"] < A[b]["cobertura"]:
            fallos.append("%s: la cobertura baja %.2f -> %.2f"
                          % (b, A[b]["cobertura"], B[b]["cobertura"]))
        if B[b]["precision"] < A[b]["precision"]:
            fallos.append("%s: la precision baja %.2f -> %.2f"
                          % (b, A[b]["precision"], B[b]["precision"]))
    print("%-11s %24s   %24s" % ("", "A (sin la tanda)", "B (con la tanda)"))
    for b in ("proofnet", "docstrings", "herald"):
        print("%-11s prec %6.2f cob %6.2f n=%-5d   prec %6.2f cob %6.2f  tp %d->%d fp %d->%d"
              % (b, A[b]["precision"], A[b]["cobertura"], A[b]["n"],
                 B[b]["precision"], B[b]["cobertura"], A[b]["tp"], B[b]["tp"],
                 A[b]["fp"], B[b]["fp"]))
    veredicto = "ENTRA" if not fallos else "NO ENTRA"
    print("\n%s%s" % (veredicto, "".join("\n  · " + f for f in fallos)))
    guardado["B"] = B
    guardado["veredicto"] = veredicto
    guardado["fallos"] = fallos
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(guardado, ensure_ascii=False, indent=1))
    return 0 if not fallos else 1


if __name__ == "__main__":
    sys.exit(main())
