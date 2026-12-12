# -*- coding: utf-8 -*-
"""Los viajes que EXISTEN por la fibración, calculados y dejados por escrito.

QUE HACE, Y POR QUE NO LO CALCULA LA INTERFAZ
---------------------------------------------
`fibracion_del_grafo.py` contesta «¿es π una fibración?» — no lo es, y no
puede serlo. Este script contesta la pregunta útil: «¿QUÉ traslados hay?».

Recorre todos los pares (concepto, área con flecha DIRECTA hacia la suya) y
guarda los que tienen soporte: el mayor concepto de esa área por debajo del
de partida. Son 161 de 1 694 (11-12-2026). Cada uno contesta a «¿qué parte de
aquella área sostiene a esto?», y el soporte está por debajo en el orden del
grafo: una cadena de flechas de orden lo une al concepto de partida (un
camino del grafo, no un certificado de Lean).

    probability-theory   [Probability]   <- Analysis  =  real-analysis
    descriptive-set-th.  [SetTheory]     <- Topology  =  point-set-topology
    analytic-number-th.  [NumberTheory]  <- Analysis  =  complex-analysis   (cartesiano)

PERO SOLO 18 SON LEVANTAMIENTOS CARTESIANOS (11-12-2026). La base directa no
es un preorden —no es transitiva— y π no es monótona hacia ella, así que lo
que se levanta en ella no es el `EsCartesiano` de Fibracion.lean. Lo es cuando
la base cerrada da el mismo soporte: 18 de los 161, los 18 de la fibración, y
todos salen de NumberTheory y Computability, las dos áreas fuera de la
componente de 21. Cada viaje lleva la marca `cartesiano`. Los otros 143 son el
mayor soporte con la vista de un paso, sin teorema detrás.

Calcularlos son ~1 700 levantamientos sobre el grafo entero, que no se pueden
hacer dentro de una página de Streamlit en cada recarga. Se dejan en
`data/viajes.json` y la página los lee, igual que lee el resto de mediciones.

LA BASE ES LA DIRECTA. Ver la cabecera de `nucleo/graph/viaje.py`: la clausura
transitiva convierte 73 flechas en 462 relaciones, y por las 389 que sobran no
se puede viajar porque ningún morfismo las induce.

SE GUARDA LA COBERTURA JUNTO A LOS VIAJES, no en otro fichero. Una lista de
161 traslados da la impresión de un sistema que sabe viajar; la cobertura dice
que son el 9,5 % de lo que la base promete. Separarlos sería invitar a
publicar lo primero sin lo segundo.

Y CON EL NULO, LAS DOS RAZONES (11-12-2026). La bruta —tasa contra tasa con
las áreas barajadas— mezcla los pares MUTUOS, donde no hay viaje posible con
el orden de π (no tiene ciclos), y barajar los multiplica; la que se lee es la
de los pares no mutuos (`ventaja_en_no_mutuos`). Con las CINCO barajas de
aquí es una estimación rápida: su media del azar salía 9,2 % y con 200, 7,6 %
(1,46x contra 1,77x). La comparación con 200 barajas y a igualdad de
población es la de `scripts/nulo_estratificado.py`, que comprueba que sus
cinco primeras son estas: sale entre 1,7x y 2,1x sin alcanzar su criterio, y
todo el exceso lo ponen SetTheory y OrderTheory, que reciben 77 de los 161;
sin ellas, 84 viajes contra 84,3 del azar. Ver `Cobertura` y `orden_de_pi` en
`nucleo/graph/viaje.py`: hasta el 11-12-2026 se levantaba con todas las
flechas, también traducciones y analogías, y salían 163.

No gasta API.

    python -m scripts.viajes_del_grafo
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

RAIZ = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

SALIDA = RAIZ / "data" / "viajes.json"

#: las mismas que el nulo de `fibracion_del_grafo.py`, para que los dos nulos
#: se puedan poner uno al lado del otro
REPETICIONES, SEMILLA = 5, 20260904


def nulo(g, pi) -> list:
    """Las coberturas con las areas barajadas, conservando cada fibra.

    Iba ESCRITO A MANO —0,068 y «1,1x»— desde que la tasa era del 7,3 %. El
    29-09-2026 la tasa estaba en el 10,0 % y el fichero seguia diciendo 1,1x
    sobre un nulo que nadie habia vuelto a medir: la cifra coherente con su
    comentario y rancia contra el grafo. Ahora se mide cada vez.

    Devuelve las `Cobertura` enteras, no solo la tasa (11-12-2026): al barajar,
    tres de cada cuatro pares salen MUTUOS, donde no hay viaje posible, y la
    comparacion justa es la de los pares no mutuos (ver `Cobertura`).
    """
    import collections
    import random

    from nucleo.graph.category import SkillCategory
    from nucleo.graph.functor import CategoriaAgentes, Funtor, MorfismoAgente
    from nucleo.graph.viaje import cobertura

    coberturas = []
    for i in range(REPETICIONES):
        rng = random.Random(SEMILLA + i)
        ids = list(pi.en_objetos)
        areas = list(pi.en_objetos.values())
        rng.shuffle(areas)
        mezcla = dict(zip(ids, areas))
        cod = CategoriaAgentes(objetos=set(mezcla.values()))
        agr = collections.defaultdict(list)
        for m in g.morphisms:
            if not g.en_orden(m, SkillCategory.ORDER_MORPHISMS):
                continue
            x, y = mezcla.get(m.source_id), mezcla.get(m.target_id)
            if x is None or y is None or x == y:
                continue
            agr[(x, y)].append(m)
        for (x, y), ms in agr.items():
            cod.morfismos[(x, y)] = MorfismoAgente(
                source_id=x, target_id=y, multiplicidad=len(ms),
                tipos=frozenset(str(m.morphism_type).split(".")[-1] for m in ms))
        coberturas.append(cobertura(g, Funtor(en_objetos=mezcla, codominio=cod)))
    return coberturas


def main() -> int:
    import logging
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)

    from nucleo.config import NucleoConfig
    from nucleo.core import Nucleo
    from nucleo.graph.fibracion import levantar
    from nucleo.graph.functor import OBJETO_BASE
    from nucleo.graph.huella import huella
    from nucleo.graph.viaje import base_directa, cobertura, orden_de_pi, viajar
    from nucleo.graph.functor import construir_funtor

    yaml = RAIZ / "nucleo_config.yaml"
    cfg = NucleoConfig.from_yaml(str(yaml)) if yaml.exists() else NucleoConfig()
    n = Nucleo(cfg)
    # el constructor no monta el grafo: lo monta initialize(), que es async
    asyncio.run(n.initialize())
    g = n._graph

    # LA CERRADA, PARA MARCAR LOS CARTESIANOS (11-12-2026). La base directa no
    # es un preorden —no es transitiva— y π no es monótona hacia ella, así que
    # lo que se levanta en ella solo es el levantamiento cartesiano de
    # `EsCartesiano` (Fibracion.lean) cuando la base cerrada da el MISMO
    # soporte. Cada viaje lleva esa marca; la página y los textos la cuentan.
    pi_cerrada = construir_funtor(g)
    pi = base_directa(pi_cerrada)
    print("grafo: %d skills, %d morfismos" % (len(list(g.skills)),
                                              len(list(g.morphisms))))
    print("base directa: %d areas, %d flechas"
          % (len(pi.codominio.objetos), len(pi.codominio.morfismos)))

    viajes = []
    for s in g.skills:
        a = pi.en_objetos.get(s.id)
        if a is None:
            continue
        for b in sorted(pi.codominio.objetos):
            if b == a or b == OBJETO_BASE:
                continue
            if a not in pi.codominio.alcanzables_desde(b):
                continue
            v = viajar(g, s.id, b, pi)
            if v:
                r = levantar(pi_cerrada, g, s.id, b, orden_de_pi(g, pi_cerrada))
                viajes.append({"origen": v.origen, "area_origen": v.area_origen,
                               "destino": v.destino, "soporte": v.soporte,
                               "candidatos": v.candidatos,
                               "cartesiano": bool(r) and r.cartesiano == v.soporte})

    c = cobertura(g, pi)
    n_cart = sum(1 for v in viajes if v["cartesiano"])
    print("\nviajes que existen: %d de %d pares  (%.1f %%)"
          % (len(viajes), c.pares, 100 * c.tasa))
    print("de ellos, cartesianos en la base cerrada: %d" % n_cart)
    print("\npor area destino:")
    for b, (ok, tot) in sorted(c.por_area.items(), key=lambda t: -t[1][0]):
        if tot:
            print("   %-24s %4d/%-5d %5.1f %%" % (b, ok, tot, 100.0 * ok / tot))

    print("\nunos cuantos:")
    for v in viajes[:10]:
        print("   %-26s [%-14s] <- %-20s = %s"
              % (v["origen"], v["area_origen"], v["destino"], v["soporte"]))

    barajas = nulo(g, pi)
    tasas = [b.tasa for b in barajas]
    media = sum(tasas) / len(tasas)
    print("\nnulo (areas barajadas, %d veces): %s  ->  media %.1f %%"
          % (len(tasas), " ".join("%.1f" % (100 * t) for t in tasas), 100 * media))
    print("real %.1f %%  ->  %.2fx sobre el nulo" % (100 * c.tasa, c.tasa / media))
    # LA COMPARACION JUSTA. En un par mutuo no hay viaje posible, y barajar
    # las areas vuelve mutuos tres de cada cuatro pares: el nulo pierde ahi
    # casi todos sus viajes y la ventaja de arriba mide sobre todo eso.
    tasas_nm = [b.tasa_en_no_mutuos for b in barajas]
    media_nm = sum(tasas_nm) / len(tasas_nm)
    mutuos_nulo = sum(b.pares_mutuos / b.pares for b in barajas if b.pares) / len(barajas)
    print("pares mutuos: real %.0f %%, nulo %.0f %%"
          % (100 * c.pares_mutuos / max(1, c.pares), 100 * mutuos_nulo))
    ventaja_nm = (round(c.tasa_en_no_mutuos / media_nm, 2) if media_nm else None)
    print("en los NO mutuos: real %.1f %%, nulo %.1f %%  ->  %sx"
          % (100 * c.tasa_en_no_mutuos, 100 * media_nm, ventaja_nm))

    datos = {
        "grafo": huella(g),
        "pares": c.pares,
        "con_viaje": c.con_viaje,
        "tasa": round(c.tasa, 4),
        # los que además son el cartesiano de Fibracion.lean en la base
        # cerrada: los únicos con teorema detrás (ver arriba)
        "cartesianos_en_la_cerrada": n_cart,
        # LA VENTAJA SOBRE EL AZAR VA AQUI Y NO EN UN COMENTARIO. Quien lea
        # este fichero tiene que tropezarse con ella antes de citar la tasa.
        "nulo_base_directa": round(media, 4),
        "nulo_tasas": [round(t, 4) for t in tasas],
        "ventaja_sobre_el_nulo": round(c.tasa / media, 2),
        # Y LA QUE SE LEE. La de arriba mezcla los pares mutuos, donde no hay
        # viaje posible y que el nulo tiene a montones; esta compara solo los
        # pares donde un viaje puede existir (11-12-2026).
        "pares_mutuos": c.pares_mutuos,
        "con_viaje_en_mutuos": c.con_viaje_en_mutuos,
        "tasa_en_no_mutuos": round(c.tasa_en_no_mutuos, 4),
        "nulo_fraccion_de_mutuos": round(mutuos_nulo, 3),
        "nulo_en_no_mutuos": round(media_nm, 4),
        "nulo_tasas_en_no_mutuos": [round(t, 4) for t in tasas_nm],
        "ventaja_en_no_mutuos": ventaja_nm,
        # ORDENADO AL ESCRIBIR: se llena recorriendo un conjunto, y su orden
        # cambiaba de una corrida a otra con los mismos datos.
        "por_area": {k: {"con_viaje": v[0], "pares": v[1]}
                     for k, v in sorted(c.por_area.items())},
        "viajes": sorted(viajes, key=lambda v: (v["area_origen"], v["origen"])),
    }
    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(datos, ensure_ascii=False, indent=2))
    print("\nescrito -> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
