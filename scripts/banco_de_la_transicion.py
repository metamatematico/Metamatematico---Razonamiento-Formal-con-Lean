# -*- coding: utf-8 -*-
"""El banco de la transición: consultas en español con potencia para medir.

POR QUÉ (26-10-2026). El censo del paso consulta → Lean
(`censo_de_la_transicion.py`) midió el ruido de muestreo: dos ramas con el MISMO
prompt discrepan en 7 de 20 consultas. Con 20, la potencia de McNemar no llega
a 0,20 ni para una mejora de 20 puntos, así que ni la curación, ni el
emparejador, ni nada de lo que venga se puede juzgar. Con unas 300 consultas
una mejora de 10 puntos se detecta con potencia de 0,82 a 0,91.

QUÉ LLEVA. Los 23 casos de la campaña (`campana_de_grabacion.CASOS`), primero y
en su orden, para que el principio del banco siga siendo comparable con el
25-10; después los 371 ejercicios de ProofNet (test y valid), barajados con
semilla para que una tanda cortada por el tope siga siendo una muestra de todos
los libros. Cada ejercicio va en español, en la versión de
`data/proofnet_es.json`: la traducción del 18-10, hecha por
`traductor_local_contra_claude` con claude-opus-5 y un prompt fijo. Los que
falten se traducen con ESA MISMA función, para que el banco no mezcle métodos.

NO GASTA SIN QUE SE LO PIDAN. Por defecto dice cuántos faltan por traducir y
escribe el banco con los que hay; `--traducir` llama a Opus para los que faltan
(lotes de 20).

CON EL PRESUPUESTO CASI NULO (27-10-2026), B se traduce con Haiku 5.5: unos
$0,02 en vez de $0,69. Es otro método, así que cada consulta lleva quién la
tradujo (`traductor`): la mezcla queda a la vista y el análisis puede partir
por ella. Como todo se mide pareado —el sistema y el suelo sobre el mismo
texto—, la traducción no favorece a ninguna rama.

    python -m scripts.banco_de_la_transicion              # en seco
    python -m scripts.banco_de_la_transicion --traducir   # gasta API
    python -m scripts.banco_de_la_transicion --traducir --modelo claude-haiku-5-5
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import random
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402

SALIDA = dato("banco_de_la_transicion.json")
SEMILLA = 20261026

#: ENUNCIADOS ROTOS EN LA FUENTE (27-10-2026). En ProofNet el `nl_statement` de
#: Putnam 2014 A5 es «Let», y el de 1998 A3 acaba en «…such that»: las dos
#: ramas recibían media frase y no miden nada. Siguen en el banco, para que no
#: se muevan las posiciones de B, pero no entran en las comparaciones.
ROTAS = frozenset({"Putnam|exercise_2014_a5", "Putnam|exercise_1998_a3"})


def armar(casos: list, proofnet: list, es: dict, previo=(), semilla: int = SEMILLA) -> list:
    """Los casos primero y en su orden; ProofNet barajado con semilla. Un
    ejercicio sin español no entra: el banco es de consultas en español.

    EL BANCO SOLO CRECE POR EL FINAL. Lo que ya estaba (`previo`, la lista de
    ids del banco anterior) conserva su orden y lo nuevo va detrás, barajado:
    así una tanda corrida sobre las primeras N sigue siendo el principio del
    banco cuando se traducen más, y la ampliación es correr lo que falta."""
    nuevos = [{"id": "caso-%02d" % i, "fuente": "campaña", "es": q, "en": ""}
              for i, q in enumerate(casos, 1)]
    todos = sorted(proofnet)
    random.Random(semilla).shuffle(todos)
    nuevos += [{"id": i, "fuente": i.split("|")[0], "es": es[i], "en": nl}
               for i, nl, _f in todos if i in es]
    por_id = {c["id"]: c for c in nuevos}
    viejos = [por_id[i] for i in previo if i in por_id]
    ya = {c["id"] for c in viejos}
    return viejos + [c for c in nuevos if c["id"] not in ya]


def traductores(banco: list, previo: dict, nuevas: set, modelo: str, de_antes: str) -> dict:
    """Anota en cada consulta quién la tradujo y devuelve cuántas cada uno.

    Los casos de la campaña se escribieron en español (`""`); lo traducido en
    esta pasada, con `modelo`; lo de antes conserva lo que el banco anterior
    decía, que hasta el 27-10 era un solo modelo para todo (`de_antes`)."""
    general = previo.get("traduccion")
    general = general if isinstance(general, str) else de_antes
    antes = {c["id"]: c.get("traductor", general) for c in previo.get("consultas") or []}
    for c in banco:
        if c["fuente"] == "campaña":
            c["traductor"] = ""
        elif c["id"] in nuevas:
            c["traductor"] = modelo
        else:
            c["traductor"] = antes.get(c["id"], de_antes)
    cuenta = {}
    for c in banco:
        if c["traductor"]:
            cuenta[c["traductor"]] = cuenta.get(c["traductor"], 0) + 1
    return cuenta


def main(traducir: bool, modelo: str = "") -> int:
    from scripts.campana_de_grabacion import CASOS
    from scripts.recuperacion_contra_proofnet import cargar
    from scripts import traductor_local_contra_claude as T

    modelo = modelo or T.MODELO_BANCO
    proofnet = cargar()
    es = json.load(io.open(T.BANCO_ES, encoding="utf-8")) if os.path.exists(T.BANCO_ES) else {}
    faltan = [f for f in proofnet if f[0] not in es]
    nuevas = set()
    print("=== EL BANCO DE LA TRANSICIÓN ===")
    print("  casos de la campaña   : %d" % len(CASOS))
    print("  ProofNet              : %d  (en español ya: %d · faltan: %d)"
          % (len(proofnet), len(proofnet) - len(faltan), len(faltan)))
    if faltan and traducir:
        if not _cargar_clave():
            print("\n  No hay ANTHROPIC_API_KEY ni .env. No se traduce.")
            return 1
        from nucleo.llm.contador import Contador
        antes = Contador.total()
        es = asyncio.run(T._banco_es(proofnet, modelo))
        nuevas = {f[0] for f in faltan if f[0] in es}
        print("  traducidos con %s · gasto $%.3f" % (modelo, Contador.total() - antes))
    elif faltan:
        from nucleo.llm.contador import precio_de
        pe, ps = precio_de(modelo)
        lotes = -(-len(faltan) // 20)
        # un lote: el prompt y veinte enunciados (~1 300 tokens de entrada) y
        # veinte traducciones (~1 700 de salida)
        coste = lotes * (1300 / 1e6 * pe + 1700 / 1e6 * ps)
        print("\n  EN SECO: los %d que faltan quedan fuera. Traducirlos con %s"
              " son %d lotes de 20: ~$%.2f. Para hacerlo: --traducir"
              % (len(faltan), modelo, lotes, coste))
    previo = json.load(io.open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
    banco = armar(CASOS, proofnet, es, [c["id"] for c in previo.get("consultas") or []])
    quien = traductores(banco, previo, nuevas, modelo, T.MODELO_BANCO)
    json.dump({"que_es": "consultas en español para medir el paso consulta → Lean: "
                         "los casos de la campaña y ProofNet",
               "fecha": time.strftime("%Y-%m-%d"), "semilla": SEMILLA,
               "traduccion": quien,
               "por_fuente": {f: sum(1 for c in banco if c["fuente"] == f)
                              for f in sorted({c["fuente"] for c in banco})},
               "consultas": banco},
              io.open(SALIDA, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n  %d consultas -> %s" % (len(banco), SALIDA))
    return 0


def _cargar_clave() -> bool:
    from scripts.campana_de_grabacion import _cargar_clave as cargar
    return cargar()


def leer(ruta=SALIDA) -> list:
    """Las consultas del banco, en su orden."""
    return json.load(io.open(ruta, encoding="utf-8"))["consultas"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--traducir", action="store_true",
                    help="traducir los ejercicios que faltan (gasta API)")
    ap.add_argument("--modelo", default="",
                    help="con qué modelo se traduce lo que falta (def. el del 18-10, Opus)")
    a = ap.parse_args()
    raise SystemExit(main(a.traducir, a.modelo))
