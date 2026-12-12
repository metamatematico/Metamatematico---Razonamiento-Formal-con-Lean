# -*- coding: utf-8 -*-
"""Los viajes y la fibración contra el azar, ESTRATIFICADOS (11-12-2026).

QUÉ PREGUNTA
------------
`viajes_del_grafo.py` y `fibracion_del_grafo.py` comparan su tasa con la de
las áreas barajadas en los pares NO mutuos, y ninguna de las dos comparaciones
establece nada: los viajes salen 1,46× con una baraja que llega al 15,1 % y
77 de los 161 hacia dos áreas, y la fibración 0,53× con otra población —sus
820 pares no mutuos son todos de NumberTheory y Computability—. Las dos
comparan poblaciones distintas: los pares no mutuos del grafo no son los de
una baraja.

Aquí se compara a igualdad de población. El grafo no cambia entre barajas,
solo las etiquetas de área, así que cada concepto de partida existe en el
real y en todas las barajas. Tres estandarizaciones directas:

  origen          por concepto de partida: lo que daría el azar a ESOS mismos
                  conceptos, con su posición en el orden (el nulo que conserva
                  el origen de los pares);
  destino         por área de llegada: el tamaño de su fibra se conserva al
                  barajar, y 77 de los 161 viajes van a dos áreas (el
                  desglose área a área va en `por_estrato`, y la razón sin
                  las dos que más viajes reciben, en
                  `sin_las_dos_de_mas_viajes`);
  origen_destino  por par (área de partida, área de llegada).

Para cada una, esperado = Σ pares reales del estrato × tasa del azar en ese
estrato (agregada sobre las barajas), y la razón es observado / esperado en
los estratos que el azar llega a producir (la cobertura se publica). El
intervalo es un bootstrap que remuestrea a la vez los conceptos de partida
—con todos sus pares— y las barajas; el p de permutación compara la razón real
con la de cada baraja, estandarizada con las demás.

CÓMO SE LEE. Las dos cosas miden incertidumbres distintas: el intervalo, la
de la estimación con este etiquetado; la permutación, la del azar mismo —una
baraja puede alinear áreas y orden por suerte, como la que llegó al 15,1 %—.
Una estandarización dice «por encima» o «por debajo» solo si el intervalo
deja fuera el 1 y la permutación lo confirma en esa cola (2,5 %), y no cuenta
si el azar no produce estratos para la mitad de los pares reales
(`COBERTURA_MIN`). La lectura de una tanda pide que todas las que cuentan
digan lo mismo, y la que se publica (`lectura_entre_tandas`), que lo digan
las tres tandas de 200 barajas: la de la semilla de los otros dos scripts y
dos más (`OTRAS_SEMILLAS`). La tercera condición se añadió el 11-12-2026,
después de la primera medición, cuando la revisión vio que los p de
permutación rondan el 2,5 % y el veredicto de cada estandarización cambia con
la semilla; solo puede quitar conclusiones, no ponerlas.

LO QUE LA REGLA TIENE DE AJUSTADA. `COBERTURA_MIN` y las dos colas se
añadieron tras una prueba de 6 barajas con las semillas de los publicados,
que son también las 6 primeras de la tanda principal: esa tanda no es una
prueba limpia de la regla, y las de `OTRAS_SEMILLAS` sí.

LO QUE NO DICE. «No establece nada» es una decisión de umbral, no un «igual
que el azar»: la dirección puede ser estable en todas las tandas sin que la
regla la confirme, y entonces se dice la dirección y que no llega al
criterio. El intervalo mide la incertidumbre de la estimación con este
etiquetado, no la del azar —es más estrecho que la dispersión de las
barajas, y por eso puede dejar fuera el 1 con un p de 0,035—; el p es el que
compara con las barajas. Y barajar conserva el tamaño de cada área, no la
forma del grafo dentro de ella: aunque la regla confirmara algo, diría «más
alineado que un reparto al azar del tamaño de cada área», no que las áreas
ordenen la matemática.

QUÉ GARANTIZA QUE SE MIDE LO MISMO
----------------------------------
El levantamiento es una versión rápida del de `nucleo/graph/fibracion.py`
(`levantar`): el orden de los conceptos se calcula una vez, porque barajar no
lo toca. Antes de medir se VALIDA par a par contra `levantar` en el grafo real
y en dos barajas, y las cinco primeras barajas tienen que dar las tasas
publicadas en `data/viajes.json` y `data/fibracion_del_grafo.json`; si algo no
cuadra, no se escribe nada.

No gasta API ni Lean.

    python -m scripts.nulo_estratificado [--barajas 200] [--bootstrap 2000]
                                         [--otras-semillas 20270000 20280000]
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import io
import json
import os
import pathlib
import random
import sys
import time

import numpy as np

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:       # importado desde los tests, la salida es otra
    pass

RAIZ = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

SALIDA = RAIZ / "data" / "nulo_estratificado.json"

#: la semilla de `viajes_del_grafo.py` y `fibracion_del_grafo.py`: la baraja
#: i-ésima es la misma en los tres
SEMILLA = 20260904
#: otras dos tandas de barajas, para ver si la lectura depende de la semilla.
#: Con 200 barajas el p de permutación avanza de 1/201 en 1/201, y los de esta
#: medición rondan el umbral: el veredicto de cada estandarización cambia de
#: una tanda a otra (revisión del 11-12-2026). La lectura que se publica pide
#: que las tres tandas digan lo mismo.
OTRAS_SEMILLAS = (20270000, 20280000)
ESTRATOS = ("origen", "destino", "origen_destino")


# ── el orden, fijo en todas las barajas ─────────────────────────────────────

class Orden:
    """El orden de los conceptos: barajar las áreas no lo toca."""

    def __init__(self, g):
        orden = type(g).ORDER_MORPHISMS
        self.ids = [s.id for s in g.skills]
        arriba = {x: g.reachable_from(x, morphism_types=orden) for x in self.ids}
        # por debajo de e, en el orden de graph.skills (el de `levantar`), y
        # con e dentro: `universal` cuantifica también sobre x = e
        self.abajo_lista = {e: [x for x in self.ids if x == e or e in arriba[x]]
                            for e in self.ids}
        self.abajo = {e: set(v) for e, v in self.abajo_lista.items()}
        self.aristas = [(m.source_id, m.target_id) for m in g.morphisms
                        if g.en_orden(m, orden)]


def alcance(etiquetas: dict, aristas: list, cerrada: bool) -> dict:
    """área -> áreas alcanzables desde ella (con ella), en la base que inducen
    las flechas de orden: la directa (un paso) o su clausura."""
    objetos = set(etiquetas.values())
    sale = collections.defaultdict(set)
    for s, t in aristas:
        x, y = etiquetas.get(s), etiquetas.get(t)
        if x is None or y is None or x == y:
            continue
        sale[x].add(y)
    if not cerrada:
        return {a: {a} | sale[a] for a in objetos}
    out = {}
    for a in objetos:
        vistos, pila = {a}, [a]
        while pila:
            for y in sale[pila.pop()]:
                if y not in vistos:
                    vistos.add(y)
                    pila.append(y)
        out[a] = vistos
    return out


def pares(orden: Orden, etiquetas: dict, alc: dict, objeto_base: str) -> list:
    """(e, π(e), b, mutuo, soporte o None) para cada par que la base afirma.

    Los pares son los de `cobertura` (base directa) y `verificar_fibracion`
    (base cerrada, sin el objeto base): b distinta de π(e) con π(e)
    alcanzable desde b. El soporte es el de `levantar`: de los conceptos por
    debajo de e con área por debajo de b, el mayor, si existe y vive en b.
    """
    abajo_de = {b: {c for c in alc if c == b or b in alc[c]} for b in alc}
    out = []
    for e in orden.ids:
        a = etiquetas.get(e)
        if a is None:
            continue
        for b in sorted(alc):
            if b == a or b == objeto_base or a not in alc[b]:
                continue
            mutuo = b in alc[a]
            ab = abajo_de[b]
            cand = [x for x in orden.abajo_lista[e] if etiquetas.get(x) in ab]
            soporte = None
            if any(etiquetas.get(x) == b for x in cand):
                cs = set(cand)
                mayores = [y for y in cand if cs <= orden.abajo[y]]
                exactos = [y for y in mayores if etiquetas.get(y) == b]
                if exactos:
                    soporte = exactos[0]
            out.append((e, a, b, mutuo, soporte))
    return out


def barajar(etiquetas: dict, semilla: int) -> dict:
    """Como `_barajar` de fibracion_del_grafo.py y el nulo de viajes_del_grafo.py."""
    rng = random.Random(semilla)
    ids = list(etiquetas)
    areas = list(etiquetas.values())
    rng.shuffle(areas)
    return dict(zip(ids, areas))


# ── la validación contra `levantar` ─────────────────────────────────────────

def _funtor(g, etiquetas: dict, directa: bool):
    from nucleo.graph.functor import CategoriaAgentes, Funtor, MorfismoAgente
    from nucleo.graph.viaje import base_directa
    cod = CategoriaAgentes(objetos=set(etiquetas.values()))
    agr = collections.defaultdict(list)
    for m in g.morphisms:
        if not g.en_orden(m, type(g).ORDER_MORPHISMS):
            continue
        x, y = etiquetas.get(m.source_id), etiquetas.get(m.target_id)
        if x is None or y is None or x == y:
            continue
        agr[(x, y)].append(m)
    for (x, y), ms in agr.items():
        cod.morfismos[(x, y)] = MorfismoAgente(
            source_id=x, target_id=y, multiplicidad=len(ms),
            tipos=frozenset(str(m.morphism_type).split(".")[-1] for m in ms))
    pi = Funtor(en_objetos=etiquetas, codominio=cod)
    return base_directa(pi) if directa else pi


def validar(g, orden: Orden, etiquetas: dict, objeto_base: str) -> dict:
    """Par a par, la versión rápida contra `levantar`, en las dos bases."""
    from nucleo.graph.fibracion import levantar
    tipos = type(g).ORDER_MORPHISMS
    out = {}
    for nombre, directa in (("viajes", True), ("fibracion", False)):
        pi = _funtor(g, etiquetas, directa)
        mios = pares(orden, etiquetas, alcance(etiquetas, orden.aristas,
                                               not directa), objeto_base)
        distintos = 0
        for e, _a, b, _m, soporte in mios:
            r = levantar(pi, g, e, b, tipos)
            if (r.cartesiano if r else None) != soporte:
                distintos += 1
        # y los pares mismos: los de la base, ni uno más ni uno menos
        esperados = sum(
            1 for s in g.skills if pi.en_objetos.get(s.id) is not None
            for b in pi.codominio.objetos
            if b != pi.en_objetos[s.id] and b != objeto_base
            and pi.en_objetos[s.id] in pi.codominio.alcanzables_desde(b))
        out[nombre] = {"pares": len(mios), "pares_de_la_base": esperados,
                       "distintos": distintos}
    return out


# ── la estadística ──────────────────────────────────────────────────────────

def _clave(estrato: str, e: str, a: str, b: str):
    return {"origen": e, "destino": b, "origen_destino": (a, b)}[estrato]


def recuento(registros: list) -> dict:
    """Pares no mutuos y éxitos por estrato, y en total."""
    n = {k: collections.Counter() for k in ESTRATOS}
    o = {k: collections.Counter() for k in ESTRATOS}
    tot_n = tot_o = 0
    for e, a, b, mutuo, soporte in registros:
        if mutuo:
            continue
        tot_n += 1
        tot_o += soporte is not None
        for k in ESTRATOS:
            c = _clave(k, e, a, b)
            n[k][c] += 1
            o[k][c] += soporte is not None
    return {"n": n, "o": o, "pares": tot_n, "exitos": tot_o}


def _semilla_base(semilla) -> list:
    """La semilla del bootstrap como lista, para derivar de ella un generador
    por estandarización."""
    if isinstance(semilla, np.random.Generator):
        return [int(semilla.integers(2 ** 32))]
    if isinstance(semilla, int):
        return [semilla]
    return [int(x) for x in semilla]


def estandarizar(real: list, nulos: list, semilla, bootstrap: int) -> dict:
    """Las tres razones observado / esperado, con su intervalo y su p.

    `semilla` (un entero, una lista de enteros o un generador) fija el
    bootstrap. Cada estandarización tiene SU generador, derivado de ella: el
    intervalo de una no depende de cuántos números gastaron las anteriores
    (revisión del 11-12-2026: compartido, el intervalo de la fibración
    cambiaba al tocar el de los viajes)."""
    base = _semilla_base(semilla)
    S = len(nulos)
    rec_real = recuento(real)
    rec_nulo = [recuento(r) for r in nulos]
    # los conceptos de partida con algún par no mutuo: la unidad del bootstrap
    por_concepto = collections.defaultdict(list)
    for reg in real:
        if not reg[3]:
            por_concepto[reg[0]].append(reg)
    conceptos = sorted(por_concepto)
    out = {}
    for j, k in enumerate(ESTRATOS):
        rng = np.random.default_rng(base + [j])
        claves = sorted(set(rec_real["n"][k])
                        | {c for r in rec_nulo for c in r["n"][k]}, key=str)
        ix = {c: i for i, c in enumerate(claves)}
        n0 = np.zeros((S, len(claves)))
        o0 = np.zeros((S, len(claves)))
        for i, r in enumerate(rec_nulo):
            for c, v in r["n"][k].items():
                n0[i, ix[c]] = v
            for c, v in r["o"][k].items():
                o0[i, ix[c]] = v
        cn = np.zeros((len(conceptos), len(claves)))
        co = np.zeros((len(conceptos), len(claves)))
        for j, e in enumerate(conceptos):
            for (_e, a, b, _m, soporte) in por_concepto[e]:
                c = ix[_clave(k, e, a, b)]
                cn[j, c] += 1
                co[j, c] += soporte is not None

        def razon(nr, or_, nn, on):
            cubre = nn > 0
            p = np.where(cubre, on / np.where(cubre, nn, 1), 0.0)
            esperado = float((nr * p)[cubre].sum())
            observado = float(or_[cubre].sum())
            return observado, esperado, cubre

        nr, or_ = cn.sum(0), co.sum(0)
        obs, esp, cubre = razon(nr, or_, n0.sum(0), o0.sum(0))
        r_real = obs / esp if esp else None

        # bootstrap: conceptos y barajas a la vez
        rs = []
        for _ in range(bootstrap):
            jc = rng.integers(0, len(conceptos), len(conceptos))
            js = rng.integers(0, S, S)
            ob, es, _c = razon(cn[jc].sum(0), co[jc].sum(0),
                               n0[js].sum(0), o0[js].sum(0))
            if es:
                rs.append(ob / es)
        ic = ([round(float(np.percentile(rs, 2.5)), 3),
               round(float(np.percentile(rs, 97.5)), 3)] if rs else None)

        # permutación: la razón de cada baraja, estandarizada con las demás
        tn, to = n0.sum(0), o0.sum(0)
        razones_nulo = []
        for i in range(S):
            ob, es, _c = razon(n0[i], o0[i], tn - n0[i], to - o0[i])
            if es:
                razones_nulo.append(ob / es)
        def cola(cmp):
            if r_real is None:
                return None
            return round((1 + sum(cmp(x) for x in razones_nulo))
                         / (1 + len(razones_nulo)), 4)
        extra = {}
        if k == "destino":
            # ÁREA A ÁREA (revisión del 11-12-2026): en los viajes, todo el
            # exceso lo ponen dos áreas de llegada, y sin ellas el grafo da lo
            # que daría el azar. Las dos se eligen por sus viajes, no por
            # nombre: es una descomposición, no una prueba aparte.
            filas = [{"estrato": c, "pares": int(nr[i]), "observado": int(or_[i]),
                      "esperado": float(nr[i] * to[i] / tn[i]) if tn[i] > 0 else None}
                     for c, i in ix.items() if nr[i] > 0]
            filas.sort(key=lambda f: (-f["observado"], str(f["estrato"])))
            dos = [f["estrato"] for f in filas[:2]]
            resto = [f for f in filas[2:] if f["esperado"] is not None]
            so = sum(f["observado"] for f in resto)
            se = sum(f["esperado"] for f in resto)
            for f in filas:
                if f["esperado"] is not None:
                    f["esperado"] = round(f["esperado"], 2)
            extra = {
                "por_estrato": filas,
                "sin_las_dos_de_mas_viajes": {
                    "fuera": dos, "observado": so, "esperado": round(se, 2),
                    "razon": round(so / se, 3) if se else None},
            }
        out[k] = {
            **extra,
            "observado": int(obs), "esperado": round(esp, 2),
            "razon": None if r_real is None else round(r_real, 3),
            "ic95_bootstrap": ic,
            # las dos colas: cuántas barajas llegan a la razón real o la pasan
            # (por encima) y cuántas se quedan en ella o por debajo
            "p_por_encima": cola(lambda x: x >= r_real),
            "p_por_debajo": cola(lambda x: x <= r_real),
            "cobertura_pares": round(float(nr[cubre].sum() / nr.sum()), 4)
            if nr.sum() else None,
            "cobertura_exitos": round(float(or_[cubre].sum() / or_.sum()), 4)
            if or_.sum() else None,
            "estratos_reales": int((nr > 0).sum()),
            "estratos_sin_azar": int(((nr > 0) & ~cubre).sum()),
            # las barajas cuya razón existe: una sin pares en los estratos de
            # las demás no tiene esperado y no entra en la permutación
            "barajas_en_la_permutacion": len(razones_nulo),
            "razones_nulo_cuantiles": [round(float(np.percentile(razones_nulo, q)), 3)
                                       for q in (2.5, 50, 97.5)] if razones_nulo else None,
        }
    # una baraja sin pares no mutuos no tiene tasa: no entra en la media ni
    # en el p (antes entraba como 0 y bajaba la media de la fibración; una de
    # sus 200 barajas no tiene ninguno)
    tasas = [r["exitos"] / r["pares"] if r["pares"] else None for r in rec_nulo]
    validas = [t for t in tasas if t is not None]
    tasa_real = rec_real["exitos"] / rec_real["pares"] if rec_real["pares"] else 0.0
    agregada = (sum(r["exitos"] for r in rec_nulo)
                / max(1, sum(r["pares"] for r in rec_nulo)))
    media = sum(validas) / len(validas) if validas else None
    llegan = sum(t >= tasa_real for t in validas)
    return {
        "real": {"pares_no_mutuos": rec_real["pares"],
                 "exitos": rec_real["exitos"], "tasa": round(tasa_real, 4)},
        "nulo": {
            "barajas": S,
            "pares_no_mutuos_por_baraja": [r["pares"] for r in rec_nulo],
            "exitos_por_baraja": [r["exitos"] for r in rec_nulo],
            # la de cada baraja (null si no tiene pares): la tabla de
            # mediciones de la app pide que ninguna llegue a la real para
            # decir «aporta»
            "tasas_por_baraja": [None if t is None else round(t, 4) for t in tasas],
            "barajas_sin_pares": S - len(validas),
            "tasa_media": None if media is None else round(media, 4),
            "tasa_agregada": round(agregada, 4),
            "tasa_cuantiles": [round(float(np.percentile(validas, q)), 4)
                               for q in (2.5, 50, 97.5)] if validas else None,
            "barajas_que_llegan": llegan,
            "p_bruta": round((1 + llegan) / (len(validas) + 1), 4),
        },
        "razon_bruta_media": round(tasa_real / media, 3) if media else None,
        "razon_bruta_agregada": round(tasa_real / agregada, 3) if agregada else None,
        "estandarizada": out,
    }


#: una estandarización solo cuenta si el azar produce estratos para la mitad
#: de los pares reales, por lo menos: con menos, la razón habla de unos pocos
#: pares y no de la población (en la fibración, el azar casi nunca da pares no
#: mutuos a los conceptos de NumberTheory y Computability)
COBERTURA_MIN = 0.5
#: cada cola al 2,5 %: un 5 % en total
ALFA_COLA = 0.025


def veredicto(e: dict) -> str:
    """El de una estandarización. Pide las dos cosas: que el intervalo no
    contenga el 1 —la estimación, con los conceptos y las barajas
    remuestreados— y que el p de permutación lo confirme —el azar mismo, que
    es lo que el intervalo no ve—."""
    if e["razon"] is None or (e["cobertura_pares"] or 0) < COBERTURA_MIN:
        return "sin cobertura"
    ic = e["ic95_bootstrap"]
    if ic and ic[0] > 1 and e["p_por_encima"] < ALFA_COLA:
        return "por encima"
    if ic and ic[1] < 1 and e["p_por_debajo"] < ALFA_COLA:
        return "por debajo"
    return "no se separa"


def lectura(m: dict) -> str:
    """Lo que la medición permite decir, con una regla fija y escrita."""
    est = m["estandarizada"]
    v = {k: est[k]["veredicto"] for k in ESTRATOS}
    con = [k for k in ESTRATOS if v[k] != "sin cobertura"]
    if not con:
        return "no se puede leer: ninguna estandarización tiene cobertura"
    for lado in ("por encima", "por debajo"):
        if all(v[k] == lado for k in con):
            return "%s del azar en las %d estandarizaciones con cobertura (%s)" % (
                lado, len(con), ", ".join(con))
    return "no establece nada: " + "; ".join("%s, %s" % (k, v[k]) for k in ESTRATOS)


def sentido(lect: str) -> str:
    """Lo que dice una lectura, sin el detalle: «por encima del azar», «por
    debajo del azar», «no establece nada» o «no se puede leer»."""
    for s in ("por encima del azar", "por debajo del azar",
              "no establece nada", "no se puede leer"):
        if lect.startswith(s):
            return s
    raise ValueError("lectura desconocida: %r" % lect)


def lectura_entre_tandas(lecturas: list) -> str:
    """La que se publica: la de las tandas si todas dicen lo mismo; si no,
    ninguna se puede dar por buena y no se establece nada."""
    sentidos = {sentido(x) for x in lecturas}
    if len(sentidos) == 1:
        return sentidos.pop()
    return "no establece nada: depende de la semilla"


def _resumen(m: dict) -> dict:
    """Lo de una tanda extra que hace falta para leerla y para rehacer su
    veredicto con la regla."""
    claves = ("observado", "esperado", "razon", "ic95_bootstrap", "p_por_encima",
              "p_por_debajo", "cobertura_pares", "barajas_en_la_permutacion",
              "veredicto")
    nu = m["nulo"]
    return {
        "real": m["real"],
        "nulo": {k: nu[k] for k in ("barajas", "tasa_media", "tasa_agregada",
                                    "tasa_cuantiles", "barajas_que_llegan",
                                    "p_bruta")},
        "estandarizada": {k: {c: m["estandarizada"][k][c] for c in claves
                              + ("sin_las_dos_de_mas_viajes",)
                              if c in m["estandarizada"][k]}
                          for k in ESTRATOS},
        "lectura": m["lectura"],
    }


def _medir(reales: dict, orden: Orden, etiquetas: dict, objeto_base: str,
           semilla: int, barajas: int, bootstrap: int) -> dict:
    """Una tanda de barajas, con su bootstrap, para las dos medidas."""
    nulos = {"viajes": [], "fibracion": []}
    for i in range(barajas):
        et = barajar(etiquetas, semilla + i)
        nulos["viajes"].append(pares(orden, et, alcance(et, orden.aristas, False),
                                     objeto_base))
        nulos["fibracion"].append(pares(orden, et, alcance(et, orden.aristas, True),
                                        objeto_base))
    out = {}
    for i, nombre in enumerate(("viajes", "fibracion")):
        # el bootstrap de cada medida y estandarización, con su generador
        m = estandarizar(reales[nombre], nulos[nombre], [semilla, i], bootstrap)
        for k in ESTRATOS:
            m["estandarizada"][k]["veredicto"] = veredicto(m["estandarizada"][k])
        m["lectura"] = lectura(m)
        out[nombre] = m
    return out, nulos


# ── principal ───────────────────────────────────────────────────────────────

def _grafo():
    from nucleo.config import NucleoConfig
    from nucleo.core import Nucleo
    yaml = RAIZ / "nucleo_config.yaml"
    cfg = NucleoConfig.from_yaml(str(yaml)) if yaml.exists() else NucleoConfig()
    n = Nucleo(cfg)
    # el constructor no monta el grafo: lo monta initialize(), que es async
    asyncio.run(n.initialize())
    return n._graph


def main(argv=None) -> int:
    import logging
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--barajas", type=int, default=200)
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--otras-semillas", type=int, nargs="*",
                    default=list(OTRAS_SEMILLAS),
                    help="las tandas extra; vacío, ninguna")
    a = ap.parse_args(argv)

    from nucleo.graph.functor import OBJETO_BASE, construir_funtor
    from nucleo.graph.huella import huella

    t0 = time.time()
    g = _grafo()
    pi = construir_funtor(g)
    etiquetas = dict(pi.en_objetos)
    orden = Orden(g)
    hu = huella(g)
    print("grafo: %d nodos, %d morfismos, huella %s"
          % (hu["nodos"], hu["morfismos"], hu["hash"]))

    # 1 · la validación: si no cuadra, no se mide
    fallos = []
    val = {"real": validar(g, orden, etiquetas, OBJETO_BASE)}
    for i in (0, 1):
        val["baraja_%d" % i] = validar(g, orden, barajar(etiquetas, SEMILLA + i),
                                       OBJETO_BASE)
    for donde, v in val.items():
        for nombre, x in v.items():
            if x["distintos"] or x["pares"] != x["pares_de_la_base"]:
                fallos.append("%s/%s: %s" % (donde, nombre, x))
    print("validación par a par contra levantar:", "OK" if not fallos else fallos)

    # 2 · el real y las barajas
    reales = {
        "viajes": pares(orden, etiquetas, alcance(etiquetas, orden.aristas, False),
                        OBJETO_BASE),
        "fibracion": pares(orden, etiquetas, alcance(etiquetas, orden.aristas, True),
                           OBJETO_BASE),
    }
    principal, nulos = _medir(reales, orden, etiquetas, OBJETO_BASE, SEMILLA,
                              a.barajas, a.bootstrap)
    print("   %d barajas con la semilla de los publicados (%.0f s)"
          % (a.barajas, time.time() - t0))

    # 3 · las cinco primeras tienen que ser las publicadas
    publicadas = {
        "viajes": json.load(io.open(RAIZ / "data" / "viajes.json", encoding="utf-8")),
        "fibracion": json.load(io.open(RAIZ / "data" / "fibracion_del_grafo.json",
                                       encoding="utf-8")),
    }
    for nombre, pub in publicadas.items():
        if pub.get("grafo", {}).get("hash") != hu["hash"]:
            fallos.append("%s: el fichero publicado es de otro grafo" % nombre)
        mias = []
        for r in nulos[nombre][:5]:
            nm = [x for x in r if not x[3]]
            mias.append(round(sum(x[4] is not None for x in nm) / len(nm), 4)
                        if nm else 0.0)
        if mias != pub.get("nulo_tasas_en_no_mutuos"):
            fallos.append("%s: las 5 primeras barajas dan %s y se publicó %s"
                          % (nombre, mias, pub.get("nulo_tasas_en_no_mutuos")))
        rr = [x for x in reales[nombre] if not x[3]]
        tasa = round(sum(x[4] is not None for x in rr) / len(rr), 4)
        if tasa != pub.get("tasa_en_no_mutuos"):
            fallos.append("%s: la tasa real da %s y se publicó %s"
                          % (nombre, tasa, pub.get("tasa_en_no_mutuos")))
    if fallos:
        print("\nNO SE ESCRIBE NADA: lo que se mide no es lo publicado")
        for x in fallos:
            print("   ", x)
        return 1
    print("las 5 primeras barajas y las tasas reales son las publicadas: OK")

    # 4 · las otras tandas: ¿cambia la lectura con la semilla?
    otras = []
    for s in a.otras_semillas:
        t, _n = _medir(reales, orden, etiquetas, OBJETO_BASE, s, a.barajas,
                       a.bootstrap)
        otras.append({"semilla": s, "viajes": _resumen(t["viajes"]),
                      "fibracion": _resumen(t["fibracion"])})
        print("   tanda %d: %d barajas (%.0f s)" % (s, a.barajas, time.time() - t0))

    # 5 · la estadística
    datos = {"grafo": hu, "barajas": a.barajas, "bootstrap": a.bootstrap,
             "semilla": SEMILLA, "otras_semillas": list(a.otras_semillas),
             "validacion": val}
    for nombre in ("viajes", "fibracion"):
        m = principal[nombre]
        m["lectura_entre_tandas"] = lectura_entre_tandas(
            [m["lectura"]] + [t[nombre]["lectura"] for t in otras])
        m["razones_entre_tandas"] = {
            k: [m["estandarizada"][k]["razon"]]
            + [t[nombre]["estandarizada"][k]["razon"] for t in otras]
            for k in ESTRATOS}
        datos[nombre] = m
        print("\n%s: real %d de %d no mutuos (%.1f %%)"
              % (nombre.upper(), m["real"]["exitos"], m["real"]["pares_no_mutuos"],
                 100 * m["real"]["tasa"]))
        nu = m["nulo"]
        print("   azar, %d barajas: media %.1f %%, agregada %.1f %%, 95 %% de "
              "las barajas entre %.1f y %.1f %%; llegan %d (p bruta %.3f)"
              % (nu["barajas"], 100 * nu["tasa_media"], 100 * nu["tasa_agregada"],
                 100 * nu["tasa_cuantiles"][0], 100 * nu["tasa_cuantiles"][2],
                 nu["barajas_que_llegan"], nu["p_bruta"]))
        for k in ESTRATOS:
            e = m["estandarizada"][k]
            print("   %-15s %3d obs / %6.1f esp = %s  IC95 %s  p(>=) %s  p(<=) %s"
                  "  cobertura %s  -> %s"
                  % (k, e["observado"], e["esperado"], e["razon"],
                     e["ic95_bootstrap"], e["p_por_encima"], e["p_por_debajo"],
                     e["cobertura_pares"], e["veredicto"]))
        print("   lectura:", m["lectura"])
        s2 = m["estandarizada"]["destino"].get("sin_las_dos_de_mas_viajes")
        if s2:
            print("   por área de llegada, sin %s: %d obs / %.1f esp = %s; en las "
                  "otras tandas, %s" % (
                      " ni ".join(s2["fuera"]), s2["observado"], s2["esperado"],
                      s2["razon"], ", ".join(
                          str(t[nombre]["estandarizada"]["destino"]
                              ["sin_las_dos_de_mas_viajes"]["razon"]) for t in otras)))
        for t in otras:
            x = t[nombre]
            print("   tanda %d: %s · %s" % (
                t["semilla"],
                ", ".join("%s %s (%s)" % (k, x["estandarizada"][k]["razon"],
                                          x["estandarizada"][k]["veredicto"])
                          for k in ESTRATOS),
                x["lectura"]))
        print("   entre las %d tandas: %s" % (1 + len(otras), m["lectura_entre_tandas"]))
    datos["tandas"] = otras

    # escribir de una vez: quien lo lea a la vez ve el de antes o el nuevo
    tmp = SALIDA.with_name(SALIDA.name + ".tmp")
    io.open(tmp, "w", encoding="utf-8").write(
        json.dumps(datos, ensure_ascii=False, indent=2))
    os.replace(tmp, SALIDA)
    print("\nescrito -> %s  (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
