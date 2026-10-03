# -*- coding: utf-8 -*-
"""Los dos órdenes del grafo y sus colímites.

DOS ÓRDENES SOBRE LOS MISMOS OBJETOS
------------------------------------
Desde el 02-10-2026 una flecha curada entre conceptos es de una de dos clases:

  DEPENDENCY  la lectura de Lean: «para escribir b en Lean hace falta a».
              Lean la juzga y, si la ve, la certifica.
  STUDY       el orden de estudio: «a se estudia antes que b». Lean no la
              juzga, porque el orden en que se aprende algo no es un enunciado
              de Mathlib. Es lo que hace navegable el grafo.

Hasta ese día las dos iban como DEPENDENCY. Lean juzgó cada dependencia curada
y en 87 no vio que una necesite a la otra (`data/verdad.json`); no sobraban,
eran navegación, y pasaron a STUDY. De ahí dos preórdenes:

  estudio  DEPENDENCY + SPECIALIZATION + STUDY, con una regla: la flecha de
           estudio anula a la dependencia contraria. Es el orden del sistema
           (`SkillCategory.ORDER_MORPHISMS`) y el que recorre quien aprende.
  lean     DEPENDENCY + SPECIALIZATION (`SkillCategory.LEAN_ORDER`), el que
           Lean puede certificar.

No es uno el refinamiento del otro, porque pueden contradecirse: para enseñar,
el álgebra homológica de módulos va antes que la categórica; para Lean, al
revés. Por eso los colímites se calculan en cada orden, y cada uno dice en
cuál vale.

CÓMO SE CALCULAN
----------------
Con la misma maquinaria (`build_hierarchy_to_fixpoint`) sobre una COPIA del
grafo cuya clase declara el orden. La maquinaria lee el orden de `type(graph)`,
así que no hay una segunda implementación que se pueda desalinear de la
primera. La copia hace falta porque la jerarquía escribe `cn` en las skills y
el grafo del sistema no se toca desde aquí.
"""
from __future__ import annotations

import copy

from nucleo.graph.category import SkillCategory
from nucleo.types import MorphismType


class VistaDeLean(SkillCategory):
    """El grafo con el orden de Lean: las flechas de estudio no ordenan."""

    ORDER_MORPHISMS = SkillCategory.LEAN_ORDER


def _copia(graph: SkillCategory, clase: type) -> SkillCategory:
    """El mismo grafo, nodos y aristas, en un objeto de `clase`."""
    v = clase(name=graph.name)
    for s in graph.skills:
        v.add_skill(copy.deepcopy(s))
    for m in graph.morphisms:
        if m.morphism_type == MorphismType.IDENTITY:
            continue                        # `add_skill` ya pone la suya
        v.add_morphism(m.source_id, m.target_id, m.morphism_type,
                       weight=m.weight, metadata=dict(m.metadata or {}))
    return v


def vista_de_lean(graph: SkillCategory) -> VistaDeLean:
    """El grafo con el orden de Lean."""
    return _copia(graph, VistaDeLean)


def colimites(graph: SkillCategory) -> list:
    """`(componentes, ápice)` de cada colímite del orden de `graph`, ordenados.

    Calcula sobre una copia: el grafo que se pasa no se modifica.
    """
    from nucleo.graph.complexity import build_hierarchy_to_fixpoint
    from nucleo.mes.patterns import ColimitBuilder, PatternManager

    g = _copia(graph, type(graph))
    pm = PatternManager()
    cb = ColimitBuilder(pm)
    build_hierarchy_to_fixpoint(g, pm, cb)
    out = set()
    for p in pm.all_patterns:
        c = cb.get_colimit_for_pattern(p.id)
        if c:
            out.add((tuple(sorted(p.component_ids)), c.skill_id))
    return sorted(out)


def colimites_por_orden(graph: SkillCategory) -> dict:
    """Los colímites de cada orden y cuáles valen en los dos."""
    estudio = set(colimites(graph))
    lean = set(colimites(vista_de_lean(graph)))
    return {
        "estudio": sorted(estudio),
        "lean": sorted(lean),
        "en_los_dos": sorted(estudio & lean),
        "solo_estudio": sorted(estudio - lean),
        "solo_lean": sorted(lean - estudio),
    }


def orden_aciclico(graph: SkillCategory, morphism_types: frozenset) -> bool:
    """Si las aristas del orden, sin identidades, no forman ningún ciclo.

    Recorrido en profundidad propio, sin librerías de grafos: el núcleo no
    delega en terceros nada de su maquinaria categórica.
    """
    sucesores: dict[str, list[str]] = {}
    for m in graph.morphisms:
        if m.source_id != m.target_id and graph.en_orden(m, morphism_types):
            sucesores.setdefault(m.source_id, []).append(m.target_id)
    BLANCO, GRIS, NEGRO = 0, 1, 2
    color: dict[str, int] = {}
    for inicio in sucesores:
        if color.get(inicio, BLANCO) != BLANCO:
            continue
        pila = [(inicio, iter(sucesores.get(inicio, ())))]
        color[inicio] = GRIS
        while pila:
            nodo, hijos = pila[-1]
            siguiente = next(hijos, None)
            if siguiente is None:
                color[nodo] = NEGRO
                pila.pop()
            elif color.get(siguiente, BLANCO) == GRIS:
                return False                       # arista de vuelta: ciclo
            elif color.get(siguiente, BLANCO) == BLANCO:
                color[siguiente] = GRIS
                pila.append((siguiente, iter(sucesores.get(siguiente, ()))))
    return True
