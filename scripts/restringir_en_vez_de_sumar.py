# -*- coding: utf-8 -*-
"""¿Restringir en vez de sumar? La lectura de la consulta, contra ProofNet.

LA PROPUESTA (el usuario, 16-11-2026): «Cuando pongo la palabra X, cualquiera
que sea X, se debería prender la subred relacionada con X, y mientras más se va
leyendo qué cumple X —si X cumple H, H(X)— nos tenemos que ir restringiendo a
los que cumplen X y H(X), y si esa H(X) ahora cumple P… Así podremos tener más
control en nuestro grafo.»

HOY se suma: cada palabra vota por su cuenta (`Nucleo._match_skills_to_query`)
y se toman las dos primeras plazas con nombres (`ofrecidos_de`, la regla del
camino servido). En «teorema espectral del álgebra lineal» la palabra
«álgebra» metió álgebra conmutativa, álgebra homológica y `ring`.

RESTRINGIR: los conceptos votados se leen en el orden en que aparecen en el
enunciado. El primero es X. Cada uno de los siguientes se queda solo si «va
con» TODOS los que ya se quedaron; si no, sale. Las plazas se llenan con la
misma regla de hoy, en el mismo orden de hoy, con lo que quedó. Los nodos que
no son conceptos (tácticas, módulos) no se tocan.

«VA CON», DE DOS MANERAS, y se miden las dos:

  grafo    a RADIO flechas o menos, por flechas entre conceptos (de cualquier
           tipo) y sin pasar por las áreas, que lo unen todo
  mathlib  Mathlib tiene al menos MINIMO_JUNTAS enunciados que nombran
           constantes de los dos (`codificacion.tabla`, sobre los 183 433 de
           `data/lemas_mathlib.jsonl`), y más de los que daría el azar

Un concepto sin constantes de Lean no se puede juzgar con Mathlib: se queda
(lo que no se puede juzgar no se quita).

LOS UMBRALES SE FIJARON ANTES DE CORRER, y no se tocan mirando el resultado:
RADIO = 2 (la subred que se enseñó al usuario), MINIMO_JUNTAS = 3, y «más que
el azar» (exceso > 1). Ajustarlos sobre ProofNet y medir sobre ProofNet sería
medir el ajuste.

MEDIDA: la de `scripts/recuperacion_contra_proofnet.py`, mismo banco (371
ejercicios), misma regla de plazas (k = 2), mismo nulo. Precisión y cobertura
de los nombres ofrecidos contra la formalización de referencia. Y, ejercicio a
ejercicio, si ofrece al menos un nombre que la formalización usa: pares
discordantes con lo de hoy y McNemar exacto.

Sin API y sin Lean.

    python -m scripts.restringir_en_vez_de_sumar
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import math
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

SALIDA = os.path.join(RAIZ, "data", "restringir_en_vez_de_sumar.json")
LEMAS = os.path.join(RAIZ, "data", "lemas_mathlib.jsonl")

#: fijados ANTES de correr (16-11-2026)
RADIO = 2
MINIMO_JUNTAS = 3
EXCESO_MINIMO = 1.0

_IDENT = re.compile(r"(?<![\w.'])([A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)*)")


# ── «va con», por el grafo ──────────────────────────────────────────────────
def adyacencia_de_conceptos(g, clase: dict) -> dict:
    vec = collections.defaultdict(set)
    for m in g.morphisms:
        a, b = m.source_id, m.target_id
        if a != b and clase.get(a) == "CONCEPTO" and clase.get(b) == "CONCEPTO":
            vec[a].add(b)
            vec[b].add(a)
    return vec


def bolas(vec: dict, radio: int) -> dict:
    """concepto -> los que están a `radio` flechas o menos."""
    fuera = {}
    for x in list(vec) + []:
        vistos, borde = {x}, {x}
        for _ in range(radio):
            borde = {y for z in borde for y in vec[z]} - vistos
            vistos |= borde
        fuera[x] = vistos
    return fuera


# ── «va con», por Mathlib ───────────────────────────────────────────────────
def enunciados_por_nodo() -> tuple:
    """(nodo -> índices de los enunciados de Mathlib que nombran alguna de sus
    constantes, número de enunciados).

    Una constante se reconoce por su nombre entero (`CategoryTheory.Abelian`)
    o por su último tramo si ese tramo es de una sola constante de la tabla y
    tiene al menos 4 letras (`Abelian`): los enunciados se escriben con los
    espacios de nombres abiertos."""
    from nucleo.graph import codificacion as cod
    tabla = cod.tabla()                      # constante -> nodos
    cortos = collections.defaultdict(set)
    for c in tabla:
        cortos[c.split(".")[-1]].add(c)
    por_nombre = dict(tabla)
    for corto, cs in cortos.items():
        if len(cs) == 1 and len(corto) >= 4 and corto not in por_nombre:
            por_nombre[corto] = tabla[next(iter(cs))]
    por_nodo = collections.defaultdict(set)
    n = 0
    with io.open(LEMAS, encoding="utf-8") as f:
        for i, l in enumerate(f):
            n += 1
            try:
                enunciado = json.loads(l).get("enunciado") or ""
            except Exception:                                   # noqa: BLE001
                continue
            for ident in set(_IDENT.findall(enunciado)):
                for nodo in por_nombre.get(ident, ()):
                    por_nodo[nodo].add(i)
    return por_nodo, n


# ── el orden de lectura ─────────────────────────────────────────────────────
def posiciones(g, consulta: str, votados: list) -> dict:
    """nodo -> dónde aparece por primera vez en el enunciado lo que lo votó.

    Las mismas piezas que `_match_skills_to_query`: los tokens del id y del
    nombre que no son genéricos, y las palabras clave declaradas."""
    from nucleo.core import _GENERICAS, sin_comandos_latex
    from nucleo.texto import normalizar, tokens
    texto = normalizar(sin_comandos_latex(consulta))
    fuera = {}
    for sid in votados:
        s = g.get_skill(sid)
        if s is None:
            continue
        piezas = [t for t in (tokens(sid) | tokens(s.name)) if t not in _GENERICAS]
        piezas += [normalizar(k).strip() for k in ((s.metadata or {}).get("keywords") or [])
                   if (k or "").strip()]
        mejor = None
        for p in piezas:
            m = re.search(r"(?<!\w)%s(?!\w)" % re.escape(p), texto)
            if m and (mejor is None or m.start() < mejor):
                mejor = m.start()
        fuera[sid] = mejor if mejor is not None else 10 ** 9
    return fuera


def restringir(votados: list, pos: dict, clase: dict, va_con,
               por_lectura: bool = True) -> tuple:
    """(los votados sin los conceptos que no van con lo ya leído, los quitados).

    `por_lectura`: la X es lo primero que se lee (la propuesta). Si no, la X es
    el concepto con más evidencia, el primero del orden de hoy (variante
    EXPLORATORIA, decidida después de ver que leer en orden elige como X una
    palabra genérica: «sets», «order»)."""
    conceptos = [s for s in votados if clase.get(s) == "CONCEPTO"]
    leidos = (sorted(conceptos, key=lambda s: (pos.get(s, 10 ** 9), votados.index(s)))
              if por_lectura else list(conceptos))
    quedan: list = []
    for s in leidos:
        if not quedan or all(va_con(s, q) for q in quedan):
            quedan.append(s)
    fuera = [s for s in conceptos if s not in quedan]
    return [s for s in votados if s not in fuera], fuera


def mcnemar(b: int, c: int) -> float:
    """McNemar exacto, a dos colas: binomial(b + c, 1/2)."""
    n = b + c
    if n == 0:
        return 1.0
    cola = sum(math.comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * cola)


def main(k: int) -> int:
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.interpretacion import nombres_de_trabajo
    from scripts.recuperacion_contra_proofnet import (_norm, cargar, nombres_de_oro,
                                                      ofrecidos_de)

    filas = cargar()
    print("ProofNet: %d ejercicios" % len(filas))
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    n._set_theory_pillar = None
    Nucleo._load_foundational_skills(n)
    g = n._graph
    clase = {s.id: (s.metadata or {}).get("sort") or "CONCEPTO" for s in g.skills}

    vec = adyacencia_de_conceptos(g, clase)
    bola = bolas(vec, RADIO)

    def va_con_grafo(a, b):
        return b in bola.get(a, {a})

    t0 = time.time()
    por_nodo, n_enunciados = enunciados_por_nodo()
    print("Mathlib: %d enunciados; %d nodos con alguno (%.0f s)"
          % (n_enunciados, len(por_nodo), time.time() - t0))
    cache: dict = {}

    def va_con_mathlib(a, b):
        if a not in por_nodo or b not in por_nodo:
            return True                    # sin constantes no se puede juzgar
        clave = (a, b) if a < b else (b, a)
        if clave not in cache:
            la, lb = por_nodo[a], por_nodo[b]
            juntas = len(la & lb)
            esperadas = len(la) * len(lb) / n_enunciados
            cache[clave] = (juntas >= MINIMO_JUNTAS
                            and juntas > EXCESO_MINIMO * esperadas)
        return cache[clave]

    # el nulo de la medida de siempre
    todos = collections.Counter()
    for s in g.skill_ids:
        for pieza in re.split(r"[,+]", nombres_de_trabajo(s) or ""):
            if pieza.strip():
                todos[pieza.strip()] += 1
    nulo = {_norm(p) for p, _ in todos.most_common(3 * k)}
    nulo |= {_norm(p.split(".")[0]) for p, _ in todos.most_common(3 * k)}

    ramas = ("hoy", "grafo", "mathlib", "grafo_x_fuerte", "mathlib_x_fuerte", "nulo")
    cuenta = {r: collections.Counter() for r in ramas}
    acierto = {r: [] for r in ramas}
    quitados = {r: collections.Counter() for r in ramas[1:-1]}
    cambia = collections.Counter()
    ejemplos = {r: [] for r in ramas[1:-1]}
    for _id, nl, formal in filas:
        oro = nombres_de_oro(formal)
        if not oro:
            continue
        votados = Nucleo._match_skills_to_query(n, nl, g)
        pos = posiciones(g, nl, votados)
        ofertas = {"hoy": ofrecidos_de(n, votados, k, nl), "nulo": set(nulo)}
        for rama, va_con, lectura in (("grafo", va_con_grafo, True),
                                      ("mathlib", va_con_mathlib, True),
                                      ("grafo_x_fuerte", va_con_grafo, False),
                                      ("mathlib_x_fuerte", va_con_mathlib, False)):
            quedan, fuera = restringir(votados, pos, clase, va_con, lectura)
            ofertas[rama] = ofrecidos_de(n, quedan, k, nl)
            quitados[rama].update(fuera)
            if ofertas[rama] != ofertas["hoy"]:
                cambia[rama] += 1
                if len(ejemplos[rama]) < 12:
                    ejemplos[rama].append({
                        "id": _id, "enunciado": nl[:220], "quitados": fuera,
                        "acierta_hoy": bool(ofertas["hoy"] & oro),
                        "acierta": bool(ofertas[rama] & oro)})
        for rama in ramas:
            ofr = ofertas[rama]
            c = cuenta[rama]
            c["tp"] += len(ofr & oro)
            c["fp"] += len(ofr - oro)
            c["fn"] += len(oro - ofr)
            c["con_algo"] += bool(ofr)
            acierto[rama].append(bool(ofr & oro))

    res = {}
    for rama in ramas:
        c = cuenta[rama]
        res[rama] = {"precision": 100.0 * c["tp"] / max(1, c["tp"] + c["fp"]),
                     "cobertura": 100.0 * c["tp"] / max(1, c["tp"] + c["fn"]),
                     "ofrece_algo": c["con_algo"],
                     "acierta_alguno": sum(acierto[rama]),
                     **{x: c[x] for x in ("tp", "fp", "fn")}}
    for rama in ramas[1:-1]:
        b = sum(1 for h, r in zip(acierto["hoy"], acierto[rama]) if h and not r)
        c_ = sum(1 for h, r in zip(acierto["hoy"], acierto[rama]) if r and not h)
        res[rama].update({"cambia_lo_ofrecido": cambia[rama], "pierde": b, "gana": c_,
                          "p_mcnemar": mcnemar(b, c_),
                          "mas_quitados": quitados[rama].most_common(10)})

    print("\n  %-8s %10s %10s %8s %9s" % ("", "precisión", "cobertura", "ofrece", "acierta"))
    for rama in ramas:
        r = res[rama]
        print("  %-17s %9.1f %% %9.1f %% %8d %9d" % (rama, r["precision"], r["cobertura"],
                                                    r["ofrece_algo"], r["acierta_alguno"]))
    for rama in ramas[1:-1]:
        r = res[rama]
        print("\n  %s: cambia lo ofrecido en %d; gana %d, pierde %d (McNemar p = %.3f)"
              % (rama, r["cambia_lo_ofrecido"], r["gana"], r["pierde"], r["p_mcnemar"]))
        print("    lo que más quita:", ", ".join("%s ×%d" % x for x in r["mas_quitados"][:6]))

    from nucleo.graph.huella import huella
    json.dump({"n": len(filas), "k": k, "grafo": huella(g),
               "umbrales": {"radio": RADIO, "minimo_juntas": MINIMO_JUNTAS,
                            "exceso_minimo": EXCESO_MINIMO},
               "enunciados_de_mathlib": n_enunciados, "resultados": res,
               "ejemplos": ejemplos},
              io.open(SALIDA, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    from nucleo.core import PLAZAS_CON_NOMBRES
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--k", type=int, default=PLAZAS_CON_NOMBRES)
    sys.exit(main(ap.parse_args().k))
