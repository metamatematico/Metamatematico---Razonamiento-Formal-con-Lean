"""
Tests de Colimites y Propiedad Universal
=========================================

Verifica la implementacion de Def 2.1-2.2 y Teorema 2.10 del documento v7.0:
- Patron como funtor P: I -> K (datos de funtor)
- Co-cono valido (Def 2.2a: conmutatividad)
- Propiedad universal (Def 2.2b: existencia de morfismo mediador unico)
- Complejificacion (Thm 2.10)

Hasta el 11-12-2026 casi todos construian colimites sobre la cadena
s1 -> s2 -> s3, donde una componente siempre domina a las demas. Ahi el
colimite YA existe —es esa componente— y un apice nuevo no es el supremo: el
kernel de Lean lo refutaba y Python lo aceptaba (RL-4). Los que necesitan un
apice nuevo usan ahora componentes incomparables (`incomparables`), y el caso
dominante tiene sus propios tests.
"""

import pytest

from nucleo.types import Skill, Morphism, MorphismType, PillarType, Pattern, Colimit
from nucleo.graph.category import SkillCategory
from nucleo.mes.patterns import PatternManager, ColimitBuilder


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def graph():
    """Grafo base con 3 skills conectados: s1 -> s2 -> s3."""
    g = SkillCategory(name="TestColimit")
    s1 = Skill(id="s1", name="Axiom1", pillar=PillarType.SET, level=0)
    s2 = Skill(id="s2", name="Axiom2", pillar=PillarType.SET, level=0)
    s3 = Skill(id="s3", name="Axiom3", pillar=PillarType.SET, level=0)
    g.add_skill(s1)
    g.add_skill(s2)
    g.add_skill(s3)
    g.add_morphism("s1", "s2", MorphismType.DEPENDENCY)
    g.add_morphism("s2", "s3", MorphismType.DEPENDENCY)
    return g


@pytest.fixture
def incomparables():
    """Grafo con a, b y c sin flechas entre ellos: ninguna componente domina,
    asi que el colimite de cualquier patron suyo hay que construirlo."""
    g = SkillCategory(name="TestColimitIncomparables")
    for sid in ("a", "b", "c"):
        g.add_skill(Skill(id=sid, name=f"Axiom{sid.upper()}",
                          pillar=PillarType.SET, level=0))
    return g


@pytest.fixture
def pattern_mgr():
    """PatternManager limpio."""
    return PatternManager()


@pytest.fixture
def colimit_builder(pattern_mgr):
    """ColimitBuilder con PatternManager."""
    return ColimitBuilder(pattern_mgr)


# =============================================================================
# PATTERN AS DIAGRAM (Def 2.1)
# =============================================================================

class TestPatternAsDiagram:
    """Tests para Pattern como funtor P: I -> K."""

    def test_pattern_without_graph_has_no_diagram(self, pattern_mgr):
        """Pattern sin graph no tiene datos de funtor."""
        p = pattern_mgr.create_pattern(["s1", "s2"], ["m1"])
        assert not p.is_diagram
        assert p.index_objects == []
        assert p.functor_map_objects == {}

    def test_pattern_with_graph_is_diagram(self, graph, pattern_mgr):
        """Pattern con graph tiene datos de funtor completos."""
        m12 = graph.hom("s1", "s2")[0]
        p = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )
        assert p.is_diagram
        assert len(p.index_objects) == 2
        assert "0" in p.functor_map_objects
        assert "1" in p.functor_map_objects
        assert p.functor_map_objects["0"] == "s1"
        assert p.functor_map_objects["1"] == "s2"

    def test_pattern_functor_morphisms(self, graph, pattern_mgr):
        """Los datos de funtor incluyen los morfismos del diagrama."""
        m12 = graph.hom("s1", "s2")[0]
        p = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )
        assert len(p.index_morphisms) == 1
        d_name = "d_0_1"
        assert d_name in p.index_morphisms
        assert p.index_morphisms[d_name] == ("0", "1")
        assert p.functor_map_morphisms[d_name] == m12.id

    def test_pattern_three_components(self, graph, pattern_mgr):
        """Patron de 3 componentes con datos de funtor."""
        m12 = graph.hom("s1", "s2")[0]
        m23 = graph.hom("s2", "s3")[0]
        p = pattern_mgr.create_pattern(
            ["s1", "s2", "s3"], [m12.id, m23.id], graph=graph
        )
        assert p.is_diagram
        assert len(p.index_objects) == 3
        assert len(p.index_morphisms) == 2
        assert p.functor_map_objects["0"] == "s1"
        assert p.functor_map_objects["1"] == "s2"
        assert p.functor_map_objects["2"] == "s3"

    def test_pattern_size_property(self, pattern_mgr):
        """Property size devuelve el numero de componentes."""
        p = pattern_mgr.create_pattern(["a", "b", "c"], [])
        assert p.size == 3


# =============================================================================
# COCONE VERIFICATION (Def 2.2a)
# =============================================================================

class TestCoconeVerification:
    """Tests para verificacion de co-cono."""

    def test_valid_cocone_simple(self, graph, pattern_mgr, colimit_builder):
        """Co-cono valido para patron {s1 -> s2}."""
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )

        # Crear colimite manualmente
        colimit_skill = Skill(id="cP", name="colimit", level=1, pillar=PillarType.SET)
        graph.add_skill(colimit_skill)
        c1 = graph.add_morphism("s1", "cP", MorphismType.SPECIALIZATION)
        c2 = graph.add_morphism("s2", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"s1": c1.id, "s2": c2.id}

        assert colimit_builder.verify_cocone(pattern, "cP", cocone_map, graph) is True

    def test_cocone_missing_component(self, graph, pattern_mgr, colimit_builder):
        """Co-cono invalido: falta morfismo para un componente."""
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )

        colimit_skill = Skill(id="cP", name="colimit", level=1)
        graph.add_skill(colimit_skill)
        c1 = graph.add_morphism("s1", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"s1": c1.id}  # Missing s2

        assert colimit_builder.verify_cocone(pattern, "cP", cocone_map, graph) is False

    def test_cocone_wrong_target(self, graph, pattern_mgr, colimit_builder):
        """Co-cono invalido: morfismo apunta a skill incorrecto."""
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )

        colimit_skill = Skill(id="cP", name="colimit", level=1)
        graph.add_skill(colimit_skill)
        c1 = graph.add_morphism("s1", "cP", MorphismType.SPECIALIZATION)
        # c2 points to s3 instead of cP
        c2 = graph.add_morphism("s2", "s3", MorphismType.SPECIALIZATION)
        cocone_map = {"s1": c1.id, "s2": c2.id}

        assert colimit_builder.verify_cocone(pattern, "cP", cocone_map, graph) is False

    def test_cocone_without_diagram_data(self, graph, pattern_mgr, colimit_builder):
        """Co-cono sin datos de funtor: solo verifica estructura."""
        pattern = pattern_mgr.create_pattern(["s1", "s2"], ["fake_link"])
        assert not pattern.is_diagram

        colimit_skill = Skill(id="cP", name="colimit", level=1)
        graph.add_skill(colimit_skill)
        c1 = graph.add_morphism("s1", "cP", MorphismType.SPECIALIZATION)
        c2 = graph.add_morphism("s2", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"s1": c1.id, "s2": c2.id}

        # Passes because no functor data to check commutativity
        assert colimit_builder.verify_cocone(pattern, "cP", cocone_map, graph) is True


# =============================================================================
# UNIVERSAL PROPERTY (Def 2.2b)
# =============================================================================

class TestUniversalProperty:
    """Tests para propiedad universal del colimite."""

    def test_universal_property_vacuous(self, incomparables, pattern_mgr, colimit_builder):
        """Propiedad universal vacuamente verdadera (sin B candidatos)."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        g.add_skill(Skill(id="cP", name="colimit", level=1))
        c1 = g.add_morphism("a", "cP", MorphismType.SPECIALIZATION)
        c2 = g.add_morphism("b", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"a": c1.id, "b": c2.id}

        # Ningun B, aparte de cP, recibe de a y de b; tampoco a ni b, que
        # no se llegan entre si
        assert colimit_builder.verify_universal_property(
            pattern, "cP", cocone_map, g
        ) is True

    def test_una_componente_que_domina_es_cocono(self, graph, pattern_mgr, colimit_builder):
        """RL-4: sobre {s1 -> s2}, s2 recibe de s1 y de si misma (identidad),
        asi que es co-cono, y un apice nuevo que no llega a s2 no es el
        colimite. El kernel de Lean lo refuta; hasta el 11-12-2026 Python lo
        aceptaba porque `reachable_from` excluye a la propia componente."""
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(
            ["s1", "s2"], [m12.id], graph=graph
        )

        graph.add_skill(Skill(id="cP", name="colimit", level=1))
        c1 = graph.add_morphism("s1", "cP", MorphismType.SPECIALIZATION)
        c2 = graph.add_morphism("s2", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"s1": c1.id, "s2": c2.id}

        assert "s2" in colimit_builder._find_compatible_targets(
            pattern, "cP", graph), "la identidad no cuenta en el co-cono"
        assert colimit_builder.verify_universal_property(
            pattern, "cP", cocone_map, graph
        ) is False

    def test_universal_property_with_compatible_target(self, incomparables, pattern_mgr, colimit_builder):
        """Propiedad universal con un B que recibe de todos los componentes."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        # B y morfismos g1: a -> B, g2: b -> B
        g.add_skill(Skill(id="B", name="Target", level=0))
        g.add_morphism("a", "B", MorphismType.DEPENDENCY)
        g.add_morphism("b", "B", MorphismType.DEPENDENCY)

        g.add_skill(Skill(id="cP", name="colimit", level=1))
        c1 = g.add_morphism("a", "cP", MorphismType.SPECIALIZATION)
        c2 = g.add_morphism("b", "cP", MorphismType.SPECIALIZATION)
        cocone_map = {"a": c1.id, "b": c2.id}

        # Sin h: cP -> B, falla
        assert colimit_builder.verify_universal_property(
            pattern, "cP", cocone_map, g
        ) is False

        g.add_morphism("cP", "B", MorphismType.DEPENDENCY,
                       metadata={"is_universal": True})

        # Con h, pasa
        assert colimit_builder.verify_universal_property(
            pattern, "cP", cocone_map, g
        ) is True

    def test_build_universal_morphisms(self, incomparables, pattern_mgr, colimit_builder):
        """build_colimit crea automaticamente los morfismos universales."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        # B recibe de las dos componentes
        g.add_skill(Skill(id="B", name="Target", level=0))
        g.add_morphism("a", "B", MorphismType.DEPENDENCY)
        g.add_morphism("b", "B", MorphismType.DEPENDENCY)

        # Construir el colimite: debe crear h: cP -> B
        skill, colimit = colimit_builder.build_colimit(pattern, g)

        assert colimit.universal_property_verified is True
        assert "B" in colimit.universal_morphisms
        h = g.get_morphism(colimit.universal_morphisms["B"])
        assert h is not None
        assert h.source_id == skill.id
        assert h.target_id == "B"
        assert h.metadata.get("is_universal") is True


# =============================================================================
# BUILD COLIMIT (Integration)
# =============================================================================

class TestBuildColimit:
    """Tests integrales de construccion de colimites."""

    def test_basic_colimit(self, incomparables, pattern_mgr, colimit_builder):
        """Construir colimite basico de {a, b}, incomparables."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)

        # Skill colimite creado
        assert skill is not None
        assert skill.id not in ("a", "b")
        assert skill.level == 1  # max(0, 0) + 1
        assert skill.pillar == PillarType.SET

        # Colimite tiene co-cono
        assert len(colimit.cocone_morphisms) == 2
        assert len(colimit.cocone_map) == 2
        assert "a" in colimit.cocone_map
        assert "b" in colimit.cocone_map

        # Verificaciones pasaron
        assert colimit.cocone_verified is True
        assert colimit.universal_property_verified is True

    def test_colimit_level_hierarchy(self, incomparables, pattern_mgr, colimit_builder):
        """Colimite tiene nivel max(componentes) + 1."""
        g = incomparables
        g.get_skill("b").level = 2
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)
        assert skill.level == 3  # max(0, 2) + 1

    def test_colimit_mixed_pillar(self, pattern_mgr, colimit_builder):
        """Colimite de componentes con pilares distintos es meta-skill (None).

        Sin flecha entre ellos: con s1 -> s2 (tambien TRANSLATION, que
        `reachable_from` sigue por defecto) el colimite seria s2 mismo."""
        g = SkillCategory(name="MixedPillar")
        g.add_skill(Skill(id="s1", name="Set Axiom", pillar=PillarType.SET, level=0))
        g.add_skill(Skill(id="s2", name="Log Rule", pillar=PillarType.LOG, level=0))

        pattern = pattern_mgr.create_pattern(["s1", "s2"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)
        assert skill.pillar is None  # Mixed pillar -> meta-skill

    def test_colimit_idempotent(self, incomparables, pattern_mgr, colimit_builder):
        """Construir colimite dos veces devuelve el mismo."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        skill1, colimit1 = colimit_builder.build_colimit(pattern, g)
        skill2, colimit2 = colimit_builder.build_colimit(pattern, g)

        assert skill1.id == skill2.id
        assert colimit1.id == colimit2.id

    def test_three_component_colimit(self, incomparables, pattern_mgr, colimit_builder):
        """Colimite de patron con 3 componentes."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b", "c"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)

        assert skill is not None
        assert len(colimit.cocone_morphisms) == 3
        assert colimit.cocone_verified is True
        assert colimit.universal_property_verified is True

    def test_colimit_cocone_morphisms_structure(self, incomparables, pattern_mgr, colimit_builder):
        """Los morfismos del co-cono apuntan al colimite."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)

        for comp_id, morph_id in colimit.cocone_map.items():
            morph = g.get_morphism(morph_id)
            assert morph is not None
            assert morph.source_id == comp_id
            assert morph.target_id == skill.id
            assert morph.metadata.get("is_cocone") is True

    def test_colimit_pattern_ids_stored(self, incomparables, pattern_mgr, colimit_builder):
        """El skill colimite almacena los IDs de los componentes."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        skill, colimit = colimit_builder.build_colimit(pattern, g)
        assert "a" in skill.pattern_ids
        assert "b" in skill.pattern_ids


class TestColimiteQueYaExiste:
    """Si una componente recibe de todas las demas, el patron YA tiene
    colimite: esa componente. `build_colimit` la devuelve sin crear nodo ni
    flecha, y no la registra —`AciclicoMulti` exige cada componente
    estrictamente menor que su colimite, como en TrivialColimit—. Hasta el
    11-12-2026 creaba un apice encima: Python lo aceptaba y el kernel de
    Lean lo refutaba, porque el supremo es la componente (RL-4)."""

    def test_el_colimite_es_la_componente_y_no_se_crea_nada(self, graph, pattern_mgr, colimit_builder):
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(["s1", "s2"], [m12.id], graph=graph)
        nodos, flechas = len(graph.skills), len(graph.morphisms)

        skill, colimit = colimit_builder.build_colimit(pattern, graph)

        assert skill.id == "s2" and colimit.skill_id == "s2"
        assert (len(graph.skills), len(graph.morphisms)) == (nodos, flechas)
        assert colimit.cocone_map == {"s1": m12.id, "s2": ""}
        assert colimit.cocone_morphisms == [m12.id]
        assert colimit.cocone_verified and colimit.universal_property_verified
        assert "s1" not in graph.reachable_from("s2"), "se cerro un ciclo"

    def test_la_pata_que_es_un_camino_queda_vacia(self, graph, pattern_mgr, colimit_builder):
        """En {s1, s2, s3} manda s3; s1 le llega solo por s2."""
        m12 = graph.hom("s1", "s2")[0]
        m23 = graph.hom("s2", "s3")[0]
        pattern = pattern_mgr.create_pattern(
            ["s1", "s2", "s3"], [m12.id, m23.id], graph=graph)

        skill, colimit = colimit_builder.build_colimit(pattern, graph)

        assert skill.id == "s3"
        assert colimit.cocone_map == {"s1": "", "s2": m23.id, "s3": ""}

    def test_no_se_registra(self, graph, pattern_mgr, colimit_builder):
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(["s1", "s2"], [m12.id], graph=graph)

        colimit_builder.build_colimit(pattern, graph)

        assert colimit_builder.has_colimit(pattern.id) is False
        assert colimit_builder.stats["num_colimits"] == 0

    def test_sin_dominante_no_hay_atajo(self, incomparables, pattern_mgr, colimit_builder):
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=incomparables)
        assert colimit_builder._componente_dominante(pattern, incomparables) is None


# =============================================================================
# COMPLEXIFICATION (Thm 2.10)
# =============================================================================

class TestComplexification:
    """Tests para complejificacion."""

    def test_complexify_single_pattern(self, incomparables, pattern_mgr, colimit_builder):
        """Complejificar con un solo patron."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        results = colimit_builder.complexify(g, [pattern])

        assert len(results) == 1
        skill, colimit = results[0]
        assert skill is not None
        assert colimit.cocone_verified is True

    def test_complexify_multiple_patterns(self, pattern_mgr, colimit_builder):
        """Complejificar con multiples patrones independientes."""
        g = SkillCategory(name="MultiPattern")
        # Dos pares, cada uno sin flecha entre sus dos componentes
        for sid in ["a1", "a2", "b1", "b2"]:
            g.add_skill(Skill(id=sid, name=sid, pillar=PillarType.SET, level=0))

        p1 = pattern_mgr.create_pattern(["a1", "a2"], [], graph=g)
        p2 = pattern_mgr.create_pattern(["b1", "b2"], [], graph=g)

        results = colimit_builder.complexify(g, [p1, p2])

        assert len(results) == 2
        # Both should have verified colimits
        for skill, colimit in results:
            assert colimit.cocone_verified is True
            assert colimit.universal_property_verified is True

    def test_complexify_skip_existing(self, incomparables, pattern_mgr, colimit_builder):
        """Complejificar salta patrones que ya tienen colimite."""
        g = incomparables
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=g)

        # Build colimit first
        colimit_builder.build_colimit(pattern, g)

        # Complexify should return empty (already has colimit)
        results = colimit_builder.complexify(g, [pattern])
        assert len(results) == 0

    def test_complexify_salta_el_que_ya_tiene_colimite_en_el_grafo(self, graph, pattern_mgr, colimit_builder):
        """{s1 -> s2} ya tiene colimite, s2: no se le anade otro."""
        m12 = graph.hom("s1", "s2")[0]
        pattern = pattern_mgr.create_pattern(["s1", "s2"], [m12.id], graph=graph)
        nodos = len(graph.skills)

        assert colimit_builder.complexify(graph, [pattern]) == []
        assert len(graph.skills) == nodos


# =============================================================================
# DETECT PATTERNS WITH DIAGRAM DATA
# =============================================================================

class TestDetectPatterns:
    """Tests para deteccion de patrones con datos de funtor."""

    def test_detect_produces_diagrams(self, graph, pattern_mgr):
        """detect_pattern_in_graph produce patrones con datos de funtor."""
        patterns = pattern_mgr.detect_pattern_in_graph(graph, min_size=2)

        assert len(patterns) >= 1
        for p in patterns:
            assert p.is_diagram
            assert len(p.index_objects) == len(p.component_ids)
            assert len(p.functor_map_objects) == len(p.component_ids)

    def test_detect_and_build(self, graph, pattern_mgr, colimit_builder):
        """Detectar patron y construir colimite."""
        patterns = pattern_mgr.detect_pattern_in_graph(graph, min_size=2, max_size=3)

        for pattern in patterns:
            skill, colimit = colimit_builder.build_colimit(pattern, graph)
            assert colimit.cocone_verified is True
            assert colimit.universal_property_verified is True


# =============================================================================
# STATS
# =============================================================================

class TestStats:
    """Tests para estadisticas."""

    def test_pattern_stats_include_diagrams(self, graph, pattern_mgr):
        """Stats de patron incluyen numero de diagramas."""
        # Create pattern without graph
        pattern_mgr.create_pattern(["s1", "s2"], ["x"])
        # Create pattern with graph
        m12 = graph.hom("s1", "s2")[0]
        pattern_mgr.create_pattern(["s1", "s2"], [m12.id], graph=graph)

        stats = pattern_mgr.stats
        assert stats["num_patterns"] == 2
        assert stats["num_diagrams"] == 1

    def test_colimit_stats_include_verification(self, incomparables, pattern_mgr, colimit_builder):
        """Stats de colimite incluyen conteos de verificacion."""
        pattern = pattern_mgr.create_pattern(["a", "b"], [], graph=incomparables)
        colimit_builder.build_colimit(pattern, incomparables)

        stats = colimit_builder.stats
        assert stats["num_colimits"] == 1
        assert stats["cocone_verified"] == 1
        assert stats["universal_property_verified"] == 1
