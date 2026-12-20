# -*- coding: utf-8 -*-
"""¿Cuánto encuentra la búsqueda según quién traduce la pregunta?

LA PREGUNTA (19-12-2026). El usuario propuso que la consulta la tradujera el modelo
elegido y no el traductor local. La traducción solo sirve para BUSCAR, así que lo que hay
que medir es la búsqueda: si la declaración de Mathlib de la que habla la pregunta llega a
lo que se le ofrece al formalizador.

LAS PREGUNTAS (`data/preguntas_sobre_los_mapas.json`): 60 temas de los mapas de Mathlib
sacados al azar y, para cada uno, la pregunta como la haría un alumno y su traducción
correcta, escritas a mano antes de ver ningún resultado.

LAS RAMAS:

    sin_traducir   el español tal cual
    local          el traductor local (`opus-mt-es-en`), como sale hoy de `al_ingles`
    correcta       la traducción escrita a mano: el techo de lo que puede dar un modelo
    modelo         lo que traduce un modelo de verdad (solo con `--modelo`, que GASTA API)

Acierto: alguna declaración del tema está entre los nombres de Mathlib que
`Nucleo.traza_de_la_busqueda` pone en el prompt. Son las mismas funciones que sirven.

QUÉ NO DICE. Son temas que ESTÁN en los mapas: mide si la pregunta los alcanza, no cuántas
preguntas de alumno hablan de ellos. Y encontrar el nombre no es demostrar el teorema: el
efecto sobre lo que Lean acepta no se ha medido.

    python -m scripts.buscar_segun_quien_traduce
    python -m scripts.buscar_segun_quien_traduce --modelo claude-haiku-5-5   (gasta: 60 llamadas cortas)
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from nucleo.rutas import dato                                      # noqa: E402

PREGUNTAS = dato("preguntas_sobre_los_mapas.json")
SALIDA = dato("buscar_segun_quien_traduce.json")


def mcnemar(a: list, b: list) -> dict:
    """Pares discordantes de dos listas de aciertos y su p exacta de dos colas."""
    solo_a = sum(x and not y for x, y in zip(a, b))
    solo_b = sum(y and not x for x, y in zip(a, b))
    n = solo_a + solo_b
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(solo_a, solo_b) + 1))
            / 2 ** n) if n else 1.0
    return {"solo_la_primera": solo_a, "solo_la_segunda": solo_b, "p": round(p, 5)}


async def con_el_modelo(modelo: str, textos: list) -> list:
    """Las traducciones del modelo, por el mismo camino que una consulta. GASTA API."""
    from nucleo.graph.traductor import al_ingles_con
    from scripts.traductor_local_contra_claude import _cliente as cliente
    llm = cliente(modelo)
    fuera = []
    for t in textos:
        fuera.append(await al_ingles_con(llm, t))
    return fuera


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--modelo", default="", help="traduce también con este modelo (gasta API)")
    args = ap.parse_args(argv)

    from nucleo.core import Nucleo
    from nucleo.graph import traductor as T

    with open(PREGUNTAS, encoding="utf-8") as f:
        preguntas = json.load(f)["preguntas"]
    es = [q["es"] for q in preguntas]
    ramas = {"sin_traducir": es,
             "local": [T.al_ingles(t)[0] for t in es],
             "correcta": [q["en"] for q in preguntas]}
    por_el_local = 0
    if args.modelo:
        hechas = asyncio.run(con_el_modelo(args.modelo, es))
        # Si el modelo falla, contesta el local: se cuenta aparte, para no
        # apuntarle al modelo lo que no tradujo.
        por_el_local = sum(quien == T.LOCAL for _, quien in hechas)
        ramas["modelo"] = [t for t, _ in hechas]

    nucleo = Nucleo()
    asyncio.run(nucleo.initialize())
    de_verdad = T.al_ingles
    T.al_ingles = lambda t: (t, False)      # cada rama trae ya su texto
    filas = []
    try:
        for i, q in enumerate(preguntas):
            fila = {"tema": q["tema"], "es": q["es"]}
            for rama, textos in ramas.items():
                contexto = nucleo.traza_de_la_busqueda(textos[i])["contexto"]
                ofrecidos = {n.strip() for v in
                             (contexto.get("mathlib_verificado") or {}).values()
                             for n in str(v).split(",")}
                fila[rama] = {"texto": textos[i], "nombres": len(ofrecidos),
                              "acierta": bool(ofrecidos & set(q["declaraciones"]))}
            filas.append(fila)
    finally:
        T.al_ingles = de_verdad

    def lista(rama):
        return [f[rama]["acierta"] for f in filas]

    pares = {"correcta contra local": mcnemar(lista("correcta"), lista("local")),
             "local contra sin_traducir": mcnemar(lista("local"), lista("sin_traducir"))}
    if args.modelo:
        pares["modelo contra local"] = mcnemar(lista("modelo"), lista("local"))
        pares["correcta contra modelo"] = mcnemar(lista("correcta"), lista("modelo"))
    doc = {"fecha": dt.date.today().isoformat(), "n": len(filas),
           "aciertos": {r: sum(lista(r)) for r in ramas}, "pares": pares,
           "modelo": args.modelo, "modelo_que_contesto_el_local": por_el_local,
           "filas": filas}
    with open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    for r in ramas:
        print("%-14s %2d de %d   (%.1f nombres ofrecidos de media)" % (
            r, doc["aciertos"][r], len(filas),
            sum(f[r]["nombres"] for f in filas) / len(filas)))
    for k, v in pares.items():
        print("  %s: %d a %d, p = %s" % (k, v["solo_la_primera"], v["solo_la_segunda"], v["p"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
