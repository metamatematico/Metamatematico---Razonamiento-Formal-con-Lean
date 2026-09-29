# -*- coding: utf-8 -*-
"""Cuando un nodo MODULO entra en el contexto del prompt, ¿señala donde vive
la respuesta, o es ruido?

LA PREGUNTA, Y POR QUE NO ES LA QUE SE PLANTEO PRIMERO
------------------------------------------------------
Se propuso quitar las keywords de los 125 nodos generados del emparejador y
medir ProofNet, docstrings y Herald. Esa medicion no decide nada, y se puede
saber sin correrla:

  * el emparejador ordena por CLASE antes que por puntuacion (concepto, luego
    modulo, luego area), asi que un MODULO nunca desplaza a un concepto;
  * un MODULO no ofrece ningun nombre, asi que `ofrecidos_de` lo salta sin
    gastar plaza.

Los nombres que llegan al prompt son IDENTICOS con y sin sus keywords, por
construccion. Ya se midio una vez («identico donde importa», core.py). Un
banco que no contiene el fenomeno no puede medirlo.

Lo que un MODULO emparejado SI toca es `relevant_skills` —los cinco primeros
del emparejador, que van al prompt de formalizacion como contexto— cuando hay
menos de cinco conceptos. Asi que la pregunta con consumidor es:

    cuando un MODULO llega a `relevant_skills`, ¿su rama de Mathlib es la
    rama donde vive lo que hace falta, mas que un MODULO cualquiera?

LA VERDAD Y EL NULO
-------------------
  * ProofNet (DECIDE): enunciados de libro de texto, escritos sin mirar
    Mathlib. La verdad son las ramas (`Algebra.Order`, `Data.Real`) de los
    modulos donde se declaran los nombres de la formalizacion correcta. Esta
    en Lean 3, asi que el cruce es por nombre normalizado (`_norm`) y es
    aproximado; se descartan los nombres que caen en mas de 3 ramas.
  * Herald (INFORMA): enunciados en lenguaje natural de teoremas de Mathlib.
    La verdad es la rama del propio teorema. TIENE FUGA: las keywords de los
    MODULO se sacaron contando palabras de los nombres de declaracion de esas
    mismas ramas, y el enunciado parafrasea esos nombres. Infla a los MODULO.
    Los docstrings no se usan: ahi la fuga es total.
  * EL NULO, emparejado en frecuencia: cada aparicion de un MODULO se
    compara con un MODULO sacado al azar del conjunto de todas las
    apariciones del banco. Un nodo muy popular (`Data.Real`) acierta mucho
    solo por salir mucho; contra este nulo eso no cuenta. La esperanza del
    nulo se calcula exacta, sin sortear.
  * LA MISMA CUENTA PARA LOS CONCEPTOS, con las ramas de sus modulos ancla
    (`data/mathlib_modulos.json`). Es la referencia: si los conceptos tampoco
    baten a su nulo, el instrumento esta roto.

LA PUERTA, ESCRITA ANTES DE MEDIR
---------------------------------
Sobre ProofNet:
  * APORTAN si los MODULO aciertan >= 1,5 veces su nulo y el intervalo
    bootstrap al 95 % de (acierto - nulo) no toca el cero. Entonces señalan
    territorio real y son candidatos a anclar premisas.
  * SON RUIDO si la razon es < 1,2 o el intervalo toca el cero. Entonces lo
    que meten en el prompt no apunta a nada, y lo que toca es sacarlos del
    emparejador —se quedan como territorio para la explicabilidad—. Eso lo
    decide una persona; esto solo mide.
  * Entre medias: no concluye, y se dice.

Sin API.

    python -m scripts.modulos_en_el_prompt
"""
from __future__ import annotations

import collections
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

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "modulos_en_el_prompt.json")
SEMILLA = 20260928
MUESTRA_HERALD = 5000
BOOT = 2000
#: cuantas skills del emparejador van al prompt como contexto (core.py:
#: `"relevant_skills": matched[:5]`)
CONTEXTO = 5
MAX_RAMAS_POR_NOMBRE = 3


def rama(modulo: str) -> str:
    p = (modulo or "").replace("Mathlib.", "", 1).split(".")
    return ".".join(p[:2]) if p and p[0] else ""


def indices():
    """nombre exacto -> modulo, y nombre normalizado -> ramas."""
    from scripts.recuperacion_contra_proofnet import _norm
    exacto, norm = {}, collections.defaultdict(set)
    for f in ("lemas_mathlib.jsonl", "sustantivos_mathlib.jsonl"):
        for l in io.open(os.path.join(RAIZ, "data", f), encoding="utf-8"):
            d = json.loads(l)
            n, m = d.get("nombre"), d.get("modulo")
            if not n or not m:
                continue
            exacto.setdefault(n, m)
            norm[_norm(n)].add(rama(m))
    return exacto, norm


def banco_proofnet(norm):
    from scripts.recuperacion_contra_proofnet import cargar, nombres_de_oro
    filas, sin = [], 0
    for _id, nl, formal in cargar():
        ramas = set()
        for n in nombres_de_oro(formal):
            r = norm.get(n, ())
            if 0 < len(r) <= MAX_RAMAS_POR_NOMBRE:
                ramas |= r
        if ramas:
            filas.append((nl, ramas))
        else:
            sin += 1
    return filas, sin


def banco_herald(exacto):
    from scripts.banco_herald import cargar
    todas, _ = cargar(False)
    rnd = random.Random(SEMILLA)
    rnd.shuffle(todas)
    filas, sin = [], 0
    for x in todas:
        m = exacto.get(x["nombre"])
        if not m:
            sin += 1
            continue
        filas.append((x["informal"], {rama(m)}))
        if len(filas) >= MUESTRA_HERALD:
            break
    return filas, sin


def medir(filas, n, g, rama_de, sort_de):
    """Por fila: apariciones de MODULO y de CONCEPTO en el contexto, y si su
    rama es de las buenas."""
    from nucleo.core import Nucleo
    por_fila = []
    for nl, ramas in filas:
        ctx = Nucleo._match_skills_to_query(n, nl, g)[:CONTEXTO]
        mods = [s for s in ctx if sort_de.get(s) == "MODULO"]
        cons = [s for s in ctx if sort_de.get(s) == "CONCEPTO" and rama_de.get(s)]
        por_fila.append({
            "ramas": ramas, "mods": mods, "cons": cons,
            "solo_estructura": bool(ctx) and not any(
                sort_de.get(s) == "CONCEPTO" for s in ctx),
        })
    return por_fila


def contra_su_nulo(por_fila, clave, rama_de, rnd):
    """Aciertos reales frente a la esperanza exacta del nulo emparejado en
    frecuencia, con intervalo bootstrap por fila."""
    pool = [s for f in por_fila for s in f[clave]]
    if not pool:
        return {"apariciones": 0}
    frec = collections.Counter(pool)
    tot = len(pool)
    reales, nulos = [], []
    for f in por_fila:
        k = len(f[clave])
        acierta = sum(bool(rama_de[s] & f["ramas"]) for s in f[clave])
        p = sum(c for s, c in frec.items() if rama_de[s] & f["ramas"]) / tot
        reales.append(acierta)
        nulos.append(k * p)
    R, N = sum(reales), sum(nulos)
    idx = [i for i, f in enumerate(por_fila) if f[clave]]
    difs = []
    for _ in range(BOOT):
        muestra = [rnd.choice(idx) for _ in idx]
        difs.append((sum(reales[i] for i in muestra)
                     - sum(nulos[i] for i in muestra)) / tot)
    difs.sort()
    return {
        "apariciones": tot, "filas_con_alguna": len(idx),
        "acierto": round(100.0 * R / tot, 1),
        "nulo": round(100.0 * N / tot, 1),
        "razon": round(R / N, 2) if N else None,
        "ic95_diferencia_puntos": [round(100 * difs[int(0.025 * BOOT)], 1),
                                   round(100 * difs[int(0.975 * BOOT)], 1)],
        "nodos_distintos": len(frec),
        "mas_frecuentes": frec.most_common(5),
    }


def veredicto(r) -> str:
    if not r.get("apariciones"):
        return "sin apariciones: no se puede decir"
    lo = r["ic95_diferencia_puntos"][0]
    if r["razon"] and r["razon"] >= 1.5 and lo > 0:
        return "APORTAN"
    if (r["razon"] or 0) < 1.2 or lo <= 0:
        return "SON RUIDO"
    return "NO CONCLUYE"


def main():
    from nucleo.core import Nucleo
    from nucleo.graph.huella import huella
    from scripts.contrapartes_formales import cargar_grafo

    t0 = time.time()
    g = cargar_grafo()
    n = Nucleo.__new__(Nucleo)
    n._graph = g
    sort_de = {s.id: (s.metadata or {}).get("sort") for s in g.skills}
    por_skill = json.load(io.open(os.path.join(RAIZ, "data", "mathlib_modulos.json"),
                                  encoding="utf-8"))["por_skill"]
    rama_de = {}
    for s in g.skills:
        md = s.metadata or {}
        if md.get("sort") == "MODULO":
            rama_de[s.id] = {rama(md.get("modulo"))}
        elif md.get("sort") == "CONCEPTO":
            rama_de[s.id] = {rama(m) for m in por_skill.get(s.id, [])} - {""}

    exacto, norm = indices()
    print("indice: %d nombres" % len(exacto))
    salida = {"grafo": huella(g), "fecha": time.strftime("%Y-%m-%d"),
              "semilla": SEMILLA, "contexto": CONTEXTO, "bancos": {}}
    rnd = random.Random(SEMILLA)
    for nombre, (filas, sin) in (("proofnet", banco_proofnet(norm)),
                                 ("herald", banco_herald(exacto))):
        pf = medir(filas, n, g, rama_de, sort_de)
        con_mod = sum(bool(f["mods"]) for f in pf)
        solo = sum(f["solo_estructura"] for f in pf)
        mods = contra_su_nulo(pf, "mods", rama_de, rnd)
        cons = contra_su_nulo(pf, "cons", rama_de, rnd)
        solo_mod = contra_su_nulo([f for f in pf if f["solo_estructura"]],
                                  "mods", rama_de, rnd)
        b = {"filas": len(pf), "sin_verdad": sin,
             "con_algun_modulo_en_el_contexto": con_mod,
             "solo_modulos_o_areas_en_el_contexto": solo,
             "MODULO": mods, "MODULO_cuando_no_hay_concepto": solo_mod,
             "CONCEPTO": cons,
             "veredicto_MODULO": veredicto(mods),
             "veredicto_CONCEPTO": veredicto(cons)}
        salida["bancos"][nombre] = b
        print("\n== %s: %d filas (%d sin verdad) · con algun MODULO en el "
              "contexto: %d (%.1f %%) · sin ningun concepto: %d"
              % (nombre, len(pf), sin, con_mod, 100.0 * con_mod / max(1, len(pf)),
                 solo))
        for et, r in (("MODULO", mods), ("  sin concepto", solo_mod),
                      ("CONCEPTO", cons)):
            if not r.get("apariciones"):
                print("  %-15s sin apariciones" % et)
                continue
            print("  %-15s %5d apariciones · acierta %5.1f %% · nulo %5.1f %% · "
                  "x%s · IC95 dif %s" % (et, r["apariciones"], r["acierto"],
                                         r["nulo"], r["razon"],
                                         r["ic95_diferencia_puntos"]))
        print("  veredicto MODULO: %s · CONCEPTO: %s"
              % (b["veredicto_MODULO"], b["veredicto_CONCEPTO"]))
    salida["decide"] = salida["bancos"]["proofnet"]["veredicto_MODULO"]
    salida["segundos"] = round(time.time() - t0)
    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(salida, ensure_ascii=False, indent=1, default=sorted))
    print("\nDECIDE (ProofNet): %s   -> %s" % (salida["decide"], SALIDA))


if __name__ == "__main__":
    main()
