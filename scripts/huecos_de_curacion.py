# -*- coding: utf-8 -*-
"""El mapa de lo que Mathlib tiene y el grafo curado todavia no ancla.

PARA QUE
--------
El grafo curado (`math_domains.py`) es el que lee la consulta del alumno: sus
conceptos llevan palabras en español, veredicto categorico y los nombres de
Mathlib con los que se formaliza. Crecerlo a ojo produce lo que ya paso —26
ramas con un curado encima que solo tocaba un rincon—. Mathlib trae el mapa
hecho, y esto lo lee:

    por cada rama de Mathlib con >= UMBRAL teoremas
      · cuanto de ella cubren DE VERDAD los curados (sus modulos ancla, cada
        uno con su subarbol: `generar_nodos_mathlib.cobertura_fina`)
      · si la representa un nodo generado
      · los sustantivos mas citados de la rama que NINGUN concepto ofrece aun:
        candidatos a concepto, con nombre de Mathlib que existe (leidos de la
        declaracion; `data/sustantivos_mathlib.jsonl`)

ordenado por teoremas SIN ancla curada, que es el territorio por el que una
consulta no puede llegar a un nombre tipado.

LO QUE NO HACE
--------------
No añade nada al grafo. Un concepto nuevo necesita lo que Mathlib no puede
dar: su marca (C/S/F/O/T), sus palabras en español y su sitio entre los demas
(las flechas candidatas con evidencia estan en
`data/contrapartes_formales.json`). Eso lo decide una persona.

Sin API. Recorre el fuente de Mathlib (~15 s).

    python -m scripts.huecos_de_curacion
"""
from __future__ import annotations

import collections
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts import generar_nodos_mathlib as G   # noqa: E402

SALIDA = os.path.join(G.RAIZ, "data", "huecos_de_curacion.json")
CANDIDATOS = 8


def main() -> int:
    import logging
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    from nucleo.graph.huella import huella, mathlib_fijada
    from nucleo.graph.interpretacion import nombres_de_trabajo
    from scripts.contrapartes_formales import cargar_grafo, _fichas

    graph = cargar_grafo()
    datos = G.recorrer()
    por_skill = json.load(io.open(G.MAPA, encoding="utf-8"))["por_skill"]
    cub = G.ramas_cubiertas(por_skill)
    generados = {n.metadata.get("modulo", "").replace("Mathlib.", "", 1): n.id
                 for n in graph.skills if (n.metadata or {}).get("origen") == "mathlib"}

    # lo que el grafo curado YA ofrece, para no proponerlo otra vez
    ofrecidos = set()
    for s in graph.skills:
        ofrecidos.update(_fichas(nombres_de_trabajo(s.id) or ""))

    # sustantivos de cada rama, todos (no solo los MAX_NOMBRES del generador)
    por_rama = collections.defaultdict(list)
    for l in io.open(G.SUSTANTIVOS, encoding="utf-8"):
        d = json.loads(l)
        corto = d.get("corto") or ""
        if (d.get("tipo") in G.TIPOS_SUSTANTIVO and corto[:1].isupper()
                and "_" not in corto):
            por_rama[G.rama_de(d["modulo"])].append(d)

    filas = []
    for rama, d in datos.items():
        if d["teoremas"] < G.UMBRAL:
            continue
        fina = G.cobertura_fina(rama, datos, por_skill, cub) if rama in cub else 0.0
        sin_ancla = round(d["teoremas"] * (1 - fina / 100.0))
        xs = sorted(por_rama.get(rama, ()),
                    key=lambda x: (-(x.get("citas") or 0), len(x["nombre"])))
        vistos, cand = set(), []
        for x in xs:
            if x["corto"] in vistos or x["nombre"] in ofrecidos:
                continue
            vistos.add(x["corto"])
            cand.append({"nombre": x["nombre"], "tipo": x["tipo"],
                         "citas": x.get("citas"), "modulo": x["modulo"]})
            if len(cand) >= CANDIDATOS:
                break
        filas.append({
            "rama": rama, "teoremas": d["teoremas"],
            "curados": cub.get(rama, []), "cobertura_curada": fina,
            "teoremas_sin_ancla": sin_ancla,
            "nodo_generado": generados.get(rama),
            "candidatos": cand,
        })
    filas.sort(key=lambda f: -f["teoremas_sin_ancla"])

    tot = sum(f["teoremas"] for f in filas)
    anclados = sum(f["teoremas"] - f["teoremas_sin_ancla"] for f in filas)
    print("ramas con >= %d teoremas: %d · %d teoremas" % (G.UMBRAL, len(filas), tot))
    print("bajo un ancla curada: %d (%.1f %%) · sin ancla: %d"
          % (anclados, 100.0 * anclados / tot, tot - anclados))
    print("sin ningun curado: %d ramas · con curado pero < %.0f %%: %d"
          % (sum(not f["curados"] for f in filas), G.COBERTURA_QUE_BASTA,
             sum(bool(f["curados"]) and f["cobertura_curada"] < G.COBERTURA_QUE_BASTA
                 for f in filas)))
    print("\nLAS 20 RAMAS CON MAS TEOREMAS SIN ANCLA CURADA")
    for f in filas[:20]:
        print("  %-30s %5d sin ancla de %5d · curados %-28s · %s"
              % (f["rama"], f["teoremas_sin_ancla"], f["teoremas"],
                 (",".join(f["curados"]) or "—")[:28],
                 ", ".join(c["nombre"] for c in f["candidatos"][:3])))

    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella(graph), "mathlib": mathlib_fijada(),
        "fecha": time.strftime("%Y-%m-%d"),
        "umbral_teoremas": G.UMBRAL, "teoremas": tot,
        "teoremas_bajo_ancla_curada": anclados,
        "ramas": filas,
    }, ensure_ascii=False, indent=1))
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
