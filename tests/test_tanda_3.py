# -*- coding: utf-8 -*-
"""La tanda 3 (03-10-2026): la jerarquía algebraica de Mathlib entra en el grafo.

Lo que se decidió y se midió está en `scripts/tanda_3.py`. Aquí se vigila que
siga siendo cierto: los cuatro conceptos nuevos y sus siete flechas, las anclas
como un canal aparte del prompt, los diez conceptos que se quedaron sin ancla
por regla, y la corrección del nombre que se midió en un canal que la puerta no
ve.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NUEVOS = {"semigroups", "monoids-with-zero", "semirings", "division-rings"}
FLECHAS = [("semigroups", "monoids"), ("monoids", "monoids-with-zero"),
           ("monoids-with-zero", "semirings"), ("semirings", "ring-theory"),
           ("ring-theory", "division-rings"), ("monoids-with-zero", "division-rings"),
           ("division-rings", "field-theory")]


def _json(nombre):
    ruta = os.path.join(RAIZ, "data", nombre)
    if not os.path.exists(ruta):
        pytest.skip("falta data/%s" % nombre)
    return json.load(io.open(ruta, encoding="utf-8"))


@pytest.fixture(scope="module")
def grafo():
    from scripts.verdad_en_lean import cargar_grafo
    return cargar_grafo()


def test_los_cuatro_conceptos_entran_callados(grafo):
    """Son conceptos de estructura: entran por la correspondencia F, no por el
    vocabulario, y no gastan plaza de nombres."""
    from nucleo.core import Nucleo
    from nucleo.graph import interpretacion as I
    assert NUEVOS <= set(grafo.skill_ids)
    assert I.TANDA_CURACION_3 == NUEVOS
    assert NUEVOS <= I.CALLAN_EN_EL_PROMPT
    for c in NUEVOS:
        assert I.VEREDICTO[c].marca == I.C, c
        assert I.nombres_de_trabajo(c), c
        assert not I.ofrece_nombres(c), c
    n = Nucleo.__new__(Nucleo)
    assert Nucleo._nombres_mathlib(n, sorted(NUEVOS)) == {}


def test_las_siete_flechas_son_dependencias_y_lean_las_da_por_verdaderas(grafo):
    """La regla escrita antes de medir: toda flecha nueva sale VERDADERA en
    `verdad_en_lean`, o no entra como dependencia. Las siete, por `extends`."""
    deps = {(m.source_id, m.target_id) for m in grafo.morphisms
            if m.morphism_type.name == "DEPENDENCY"}
    assert set(FLECHAS) <= deps
    v = _json("verdad.json")
    from nucleo.graph.huella import desajuste, huella_viva
    if desajuste(v["grafo"], huella_viva()):
        pytest.skip("verdad.json es de otro grafo")
    idx = {(f["de"], f["a"]): f for f in v["flechas"]}
    for a, b in FLECHAS:
        f = idx[(a, b)]
        assert (f["veredicto"], f["relacion"]) == ("verdadera", "extiende"), (a, b, f)


def test_las_anclas_son_un_canal_aparte_del_prompt():
    """Denotan el concepto para F y no llegan al modelo: ni una está entre los
    nombres de trabajo de su propio concepto."""
    from nucleo.graph import interpretacion as I
    con_anclas = [k for k in I.VEREDICTO if I.anclas_de(k)]
    # 3 nuevos (division-rings no lleva: sus dos clases van en `teoria`), 4 con
    # clases de la jerarquía, 4 con el nombre real de un espacio de nombres y
    # 10 que no denotaban nada. +1 el 04-10-2026: arithmetic-geometry, que
    # pierde `CategoryTheory.Over` y se distingue de algebraic-geometry por
    # «separado» y «de tipo finito». -3 el 29-10-2026: en ideals-quotient-rings,
    # subgroups-cosets y triangle-geometry el nombre real pasó a la identidad
    # (curación de los nombres que no existían), y el ancla sobraba.
    assert len(con_anclas) == 19
    for k in con_anclas:
        trabajo = {p.strip() for p in re.split(r"[,+]", I.nombres_de_trabajo(k) or "")}
        assert not (set(I.anclas_de(k)) & trabajo), k


def test_cada_ancla_la_comprobo_lean():
    """Ninguna se escribió de memoria: las de la tanda 3 están en la
    verificación de su propuesta; las que se pusieron después (04-10-2026,
    arithmetic-geometry), en la ficha de Lean del grafo de hoy, que
    `scripts.anclas --sondear` rehace con la Mathlib fijada. Y existen."""
    from nucleo.graph import interpretacion as I
    k = _json("tanda_3_propuesta.json")["verificacion"]
    ficha = {}
    for c in _json("anclas.json")["conceptos"].values():
        ficha.update(c["nombres"])
    for c in I.VEREDICTO:
        for a in I.anclas_de(c):
            if a in k:
                assert k[a] != "NO EXISTE", (c, a)
            else:
                assert ficha.get(a, "sin sondear") not in (
                    "falta", "namespace", "error", "sin sondear"), (c, a, ficha.get(a))


def test_la_denotacion_las_incluye(grafo):
    from scripts.contrapartes_formales import nombres_por_concepto
    noms = nombres_por_concepto(grafo)
    assert ("AddGroup", "ancla") in noms["group-theory"]
    assert ("CategoryTheory.yonedaEquiv", "ancla") in noms["yoneda-lemma"]
    # y lo que ya ofrecía el prompt sigue con su origen
    assert ("Group", "trabajo") in noms["group-theory"]


def test_las_62_clases_tienen_concepto_una_sola_vez():
    from scripts import tanda_3 as T
    asignadas = ([x for c in T.NUEVOS.values() for x in c["clases"]]
                 + [x for xs in T.ANCLAS_DE_CLASES.values() for x in xs])
    assert len(asignadas) == len(set(asignadas)) == 62
    assert set(T.NUEVOS) == NUEVOS


def test_los_que_se_quedan_sin_ancla_lo_dicen():
    """Diez sin ancla, cada uno con su motivo: ramas cuyos temas son nodos
    propios, objetos que Mathlib no tiene, teoremas que no están."""
    from scripts import tanda_3 as T
    from nucleo.graph import interpretacion as I
    assert len(T.SIN_ANCLA) == 10 and len(T.SIN_DENOTACION) == 10
    assert not set(T.SIN_ANCLA) & set(T.SIN_DENOTACION)
    for c, motivo in T.SIN_ANCLA.items():
        assert not I.anclas_de(c), c
        assert len(motivo) > 30, c
    # el de homotopía, por decisión de curación: Top[W^-1], no hTop
    assert "Top[W^-1]" in T.SIN_ANCLA["homotopy-theory"]


def test_brownian_motion_no_se_toco():
    """Su nombre está verificado en el árbol de septiembre y el prompt ya lo
    filtra: no era un error, y la tanda no lo arregla."""
    from nucleo.graph import interpretacion as I
    assert I.VEREDICTO["brownian-motion"].lean == "ProbabilityTheory.IsBrownianReal"
    assert "ProbabilityTheory.IsBrownianReal" in I.SIN_VERIFICAR_EN_ESTE_ARBOL
    assert not I.anclas_de("brownian-motion")


def test_el_monoide_con_cero_no_se_cuela_en_un_ejercicio_de_grupos(grafo):
    """Se llamaba `groups-with-zero` y el token «groups» lo metía en el top-4
    de 7 ejercicios de grupos de ProofNet: el cargador ordena por nivel y un
    nivel 1 gana los empates. Las cuatro primeras skills eligen los módulos que
    importa Lean, y la puerta de nombres no lo ve."""
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    for q in ("Prove that any two nonabelian groups of order 21 are isomorphic.",
              "Let $A$ and $B$ be groups. Prove that $A \\times B \\cong B \\times A$."):
        top = Nucleo._match_skills_to_query(n, q, n._graph)[:4]
        assert "monoids-with-zero" not in top, (q, top)
    # y las frases propias siguen encontrándolo
    top = Nucleo._match_skills_to_query(n, "Let G be a group with zero.", n._graph)
    assert "monoids-with-zero" in top


def test_la_puerta_de_la_tanda_dejo_igual_lo_que_se_ofrece():
    """La regla «neutra», escrita antes de medir: ProofNet no baja en
    precisión, y en la zona no bajan ni la precisión ni la cobertura."""
    p = _json("puerta_tanda_3.json")
    assert p["regla"] == "neutra" and p["veredicto"] == "ENTRA" and not p["fallos"]
    for banco in ("proofnet", "docstrings", "herald"):
        assert p["B"][banco]["precision"] >= p["A"][banco]["precision"], banco
