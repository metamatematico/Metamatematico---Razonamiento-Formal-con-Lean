# -*- coding: utf-8 -*-
"""La multiplicidad declarada (`nucleo/graph/multiplicidad_declarada.py`).

Contrapartes en Lean: `ComplexificacionLibre.lean` (la forma libre es
reduccionista) y `MultiplicidadDeclarada.lean` (un cluster es un morfismo entre
objetos libres; la complejidad exige multiplicidad declarada).
"""
import io
import json
import os

import pytest

from nucleo.graph import multiplicidad_declarada as md
from nucleo.graph.category import SkillCategory
from nucleo.types import MorphismType, PillarType, Skill

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _grafo(nodos, aristas):
    g = SkillCategory(name="prueba")
    for n in nodos:
        g.add_skill(Skill(id=n, name=n, pillar=PillarType.SET, level=0))
    for a, b, *resto in aristas:
        meta = {"construccion": resto[0]} if resto else None
        g.add_morphism(a, b, MorphismType.DEPENDENCY, metadata=meta)
    return g


def _D(apice, comps, enlaces=()):
    return md.Descomposicion(apice, "prueba", tuple(comps), tuple(enlaces))


class TestLaCategoriaDeFirmas:
    def test_las_construcciones_distinguen_caminos(self):
        g = _grafo(["a", "b"], [("a", "b"), ("a", "b", "H_*")])
        K = md.CategoriaDeFirmas(g)
        assert K.hom("a", "b") == frozenset({(), ("H_*",)})

    def test_las_etiquetas_de_capa_no(self):
        """`jerarquia` y las costuras a tácticas son capa, no matemática."""
        g = _grafo(["a", "b", "c"], [("a", "b", "jerarquia"), ("b", "c", "tactica-tactic-simp")])
        assert md.CategoriaDeFirmas(g).hom("a", "c") == frozenset({()})

    def test_la_identidad_esta(self):
        g = _grafo(["a"], [])
        assert md.CategoriaDeFirmas(g).hom("a", "a") == frozenset({()})


class TestElCluster:
    def test_discreto_es_que_cada_componente_llegue(self):
        g = _grafo(["x", "y", "u", "v"], [("x", "u"), ("y", "v")])
        K = md.CategoriaDeFirmas(g)
        assert md.hay_cluster(K, _D("p", ["x", "y"]), _D("q", ["u", "v"]))

    def test_basta_una_componente_que_no_llegue(self):
        """`sin_cluster_si_no_llega`."""
        g = _grafo(["x", "y", "u", "v"], [("x", "u")])
        K = md.CategoriaDeFirmas(g)
        assert not md.hay_cluster(K, _D("p", ["x", "y"]), _D("q", ["u", "v"]))

    def test_con_enlaces_hay_que_conmutar(self):
        """Lo que NO es delgado: x tiene dos enlaces distinguidos, a y1 y a y2,
        que solo llegan a u y a v respectivamente. La clase de x tendría que ser
        a la vez la de u y la de v: no hay cluster, aunque todos lleguen."""
        g = _grafo(["x", "y1", "y2", "u", "v"],
                   [("x", "y1"), ("x", "y2"), ("y1", "u"), ("y2", "v")])
        K = md.CategoriaDeFirmas(g)
        P = _D("p", ["x", "y1", "y2"], [(0, 1, ()), (0, 2, ())])
        assert not md.hay_cluster(K, P, _D("q", ["u", "v"]))
        # si u y v están unidos en Q por un enlace distinguido, la clase es una
        Q = _D("q", ["u", "v"], [(0, 1, ())])
        g.add_morphism("u", "v", MorphismType.DEPENDENCY)
        K = md.CategoriaDeFirmas(g)
        assert md.hay_cluster(K, P, Q)


class TestEhresmann:
    @pytest.fixture
    def toy(self):
        """El modelo de `EhresmannLinks.lean`: b tiene dos descomposiciones no
        conectadas, Q = {q1, q2} y Q' = {q3, q4}; P (de a) llega a Q, Q' llega
        a R (de c), y nada lleva de P a R."""
        g = _grafo(["p1", "p2", "q1", "q2", "q3", "q4", "r1", "r2"],
                   [("p1", "q1"), ("p2", "q2"), ("q3", "r1"), ("q4", "r2")])
        ds = [_D("a", ["p1", "p2"]), _D("b", ["q1", "q2"]), _D("b", ["q3", "q4"]),
              _D("c", ["r1", "r2"])]
        return g, ds

    def test_el_objeto_intermedio_es_multifacetico(self, toy):
        g, ds = toy
        an = md.analizar(g, ds)
        assert "b" in an.multifaceticos

    def test_el_compuesto_es_complejo(self, toy):
        g, ds = toy
        an = md.analizar(g, ds)
        assert ("a", "b") in an.simples and ("b", "c") in an.simples
        assert ("a", "c") not in an.simples
        assert [(t[0], t[1], t[2]) for t in an.complejos] == [("a", "b", "c")]

    def test_sin_multiplicidad_no_hay_complejos(self, toy):
        """Si Q' llega a Q, las dos descomposiciones están conectadas y el
        compuesto vuelve a ser simple (`composite_simple_of_connected`)."""
        g, ds = toy
        g.add_morphism("q3", "q1", MorphismType.DEPENDENCY)
        g.add_morphism("q4", "q2", MorphismType.DEPENDENCY)
        g.add_morphism("q1", "q3", MorphismType.DEPENDENCY)
        g.add_morphism("q2", "q4", MorphismType.DEPENDENCY)
        an = md.analizar(g, ds)
        assert not an.multifaceticos and not an.complejos

    def test_un_enlace_sin_explicar_no_es_emergencia(self):
        """x se descompone en {a, c}, con un enlace distinguido a → c que no es
        simple ni complejo: bloquea la reducción, y aun así no es emergencia."""
        g = _grafo(["a1", "a2", "c1", "c2", "a", "c"],
                   [("a1", "a"), ("a2", "a"), ("c1", "c"), ("c2", "c"), ("a", "c")])
        ds = [_D("a", ["a1", "a2"]), _D("c", ["c1", "c2"]),
              _D("x", ["a", "c"], [(0, 1, ())])]
        an = md.analizar(g, ds)
        assert an.orden["x"] == 2
        assert "x" in an.bloqueados_sin_explicar and not an.emergentes

    def test_una_descomposicion_sin_enlaces_se_aplana(self):
        """El teorema de reducción: sin enlaces distinguidos, un colímite de
        colímites es colímite de la unión. Orden 1, aunque sus partes sean 1."""
        g = _grafo(["a1", "a2", "c1", "c2", "a", "c"],
                   [("a1", "a"), ("a2", "a"), ("c1", "c"), ("c2", "c")])
        ds = [_D("a", ["a1", "a2"]), _D("c", ["c1", "c2"]), _D("x", ["a", "c"])]
        an = md.analizar(g, ds)
        assert an.orden["x"] == 1


class TestElGrafoReal:
    @pytest.fixture(scope="class")
    def grafo(self):
        from scripts.verdad_en_lean import cargar_grafo
        return cargar_grafo()

    def test_las_descomposiciones_declaradas_no_tienen_areas(self, grafo):
        ds, _apartadas = md.descomposiciones_declaradas(grafo)
        assert ds
        for d in ds:
            assert len(d.componentes) >= 2
            assert not any(md.es_area(grafo, c) for c in d.componentes)

    def test_la_multiplicidad_que_decide_lean(self):
        """`scripts/construcciones_en_lean.py`: con la regla estricta y sin
        portadores, `linear-algebra` es multifacético por dos equivalencias de
        Mathlib —las aplicaciones lineales como módulo de caracteres de un
        producto tensorial y como dual tensorizado— sin cluster entre ellas.

        Desde la tanda 3 (03-10-2026) también `universal-properties`: anclado
        en `IsLimit`, `IsColimit`, `IsInitial`…, Lean encuentra caracterizaciones
        suyas sin cluster entre ellas, y una es la de los colímites por Yoneda
        (`Cocone.isColimitYonedaEquiv`). OJO: otras dos meten a
        arithmetic-geometry solo porque su denotación lleva
        `CategoryTheory.Over`, una constante genérica; está señalado para
        curación y no es mérito de la tanda."""
        ruta = os.path.join(RAIZ, "data", "construcciones.json")
        if not os.path.exists(ruta):
            pytest.skip("sin data/construcciones.json")
        d = json.load(io.open(ruta, encoding="utf-8"))
        assert sorted(d["multifaceticos"]) == ["linear-algebra", "universal-properties"]
        testigos = {t for p in d["multifaceticos"]["linear-algebra"]
                    for t in p["testigos_desde"] + p["testigos_hasta"]}
        assert {"CharacterModule.homEquiv", "dualTensorHomEquiv"} <= testigos
        testigos = {t for p in d["multifaceticos"]["universal-properties"]
                    for t in p["testigos_desde"] + p["testigos_hasta"]}
        assert "CategoryTheory.Limits.Cocone.isColimitYonedaEquiv" in testigos
