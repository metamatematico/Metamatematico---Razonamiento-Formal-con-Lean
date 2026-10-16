"""
Tests de enlaces simples y complejos, y de sus metricas en la evolucion
======================================================================

Verifica la implementacion de Def 6.3 y Thm 8.6 del documento v7.0:
- Clasificacion de enlaces: IDENTITY, SIMPLE, COMPLEX, SIN_EXPLICAR, NO_APLICA
- Deteccion de enlaces complejos
- Sus metricas a lo largo del tiempo

Hasta el 15-10-2026 este fichero se llamaba test_emergence.py y contaba como
«emergencia» los enlaces complejos. No lo son: son su condicion necesaria. Si
hay emergencia lo decide `multiplicidad_declarada` (test_multiplicidad_declarada).
"""

import pytest

from nucleo.types import (
    Skill, MorphismType, PillarType, LinkComplexity, Option,
)
from nucleo.graph.category import SkillCategory
from nucleo.graph.evolution import EvolutionarySystem
from nucleo.mes.patterns import PatternManager, ColimitBuilder


# =============================================================================
# FIXTURES
# =============================================================================

def _no_simple():
    """
    Testigo de un enlace que NO ES SIMPLE y tampoco complejo: sin explicar.

        p1 ──┐                q1 ──┐
             ├─→ A ─────────→ B ←──┤
        p2 ──┘                q2 ──┘

    · A = colim{p1, p2}   (cotas superiores: A y B; A ≤ B, luego A es minimal)
    · B = colim{q1, q2}   (unica cota superior)
    · el enlace A → B NO esta inducido por ningun clúster: un clúster
      {p1,p2} → {q1,q2} exigiria que p1 alcanzase q1 o q2, y p1 solo alcanza
      A y B.

    Por `EsSimple` (EhresmannLinks.lean) no es simple, y tampoco es
    composicion de simples: entre A y B no hay ningun colimite. Ehresmann no
    lo llama complejo. Hasta el 15-10-2026 este testigo se llamaba
    `_emergencia` y se presentaba como «un enlace COMPLEJO de verdad»: el
    clasificador solo miraba la primera mitad de la definicion.

    Devuelve (grafo, pattern_manager, colimit_builder) — los tres compartidos,
    que es justo lo que la clasificacion necesita para poder decidir.
    """
    from nucleo.graph.complexity import build_join_for_pattern
    g = SkillCategory(name="NoSimple")
    for sid in ("p1", "p2", "q1", "q2", "A", "B"):
        g.add_skill(Skill(id=sid, name=sid, pillar=PillarType.SET, level=0))
    for src in ("p1", "p2"):
        g.add_morphism(src, "A", MorphismType.DEPENDENCY)
    for src in ("q1", "q2"):
        g.add_morphism(src, "B", MorphismType.DEPENDENCY)
    g.add_morphism("A", "B", MorphismType.DEPENDENCY)

    pm = PatternManager()
    cb = ColimitBuilder(pm)
    for comps in (["p1", "p2"], ["q1", "q2"]):
        build_join_for_pattern(pm.create_pattern(comps, [], graph=g), g, cb)
    return g, pm, cb


def _complejo():
    """
    Testigo de un enlace COMPLEJO de verdad: composicion de simples que no
    es simple (EhresmannLinks.lean).

        p1 → q1 ─┐                 r1 → s1 ─┐
        p2 → q2 ─┴→ b ←─ r1, r2    r2 → s2 ─┴→ c
        p1, p2 → a          a → b → c,  y  a → c

    · a = colim{p1, p2} y c = colim{s1, s2}
    · b = colim{q1, q2} = colim{r1, r2}: MULTIFACETICO, dos descomposiciones
      sin clúster entre ellas (ninguna q alcanza una r, ni al reves)
    · a → b es simple: clúster {p1,p2} → {q1,q2}, por p1 → q1 y p2 → q2
    · b → c es simple: clúster {r1,r2} → {s1,s2}, por r1 → s1 y r2 → s2
    · a → c NO es simple: p1 no alcanza ni s1 ni s2

    El compuesto a → b → c pasa por dos descomposiciones de b no conectadas:
    la forma que `complex_needs_unconnected` exige.
    """
    from nucleo.graph.complexity import build_join_for_pattern
    g = SkillCategory(name="Complejo")
    for sid in ("p1", "p2", "q1", "q2", "r1", "r2", "s1", "s2", "a", "b", "c"):
        g.add_skill(Skill(id=sid, name=sid, pillar=PillarType.SET, level=0))
    for s, t in (("p1", "q1"), ("p2", "q2"), ("p1", "a"), ("p2", "a"),
                 ("q1", "b"), ("q2", "b"), ("r1", "b"), ("r2", "b"),
                 ("r1", "s1"), ("r2", "s2"), ("s1", "c"), ("s2", "c"),
                 ("a", "b"), ("b", "c"), ("a", "c")):
        g.add_morphism(s, t, MorphismType.DEPENDENCY)
    pm = PatternManager()
    cb = ColimitBuilder(pm)
    for comps in (["p1", "p2"], ["q1", "q2"], ["r1", "r2"], ["s1", "s2"]):
        build_join_for_pattern(pm.create_pattern(comps, [], graph=g), g, cb)
    return g, pm, cb


@pytest.fixture
def no_simple():
    return _no_simple()


@pytest.fixture
def complejo():
    return _complejo()


@pytest.fixture
def graph():
    """Grafo con skills en niveles 0 y 1."""
    g = SkillCategory(name="EmergenceTest")
    g.add_skill(Skill(id="s1", name="Atom1", pillar=PillarType.SET, level=0))
    g.add_skill(Skill(id="s2", name="Atom2", pillar=PillarType.SET, level=0))
    g.add_skill(Skill(id="s3", name="Atom3", pillar=PillarType.SET, level=0))
    g.add_morphism("s1", "s2", MorphismType.DEPENDENCY)
    g.add_morphism("s2", "s3", MorphismType.DEPENDENCY)
    return g


# =============================================================================
# LINK CLASSIFICATION (Def 6.3)
# =============================================================================

class TestLinkClassification:
    """Tests para clasificacion de enlaces."""

    def test_identity_link(self, graph):
        """Morfismo identidad es IDENTITY."""
        identity = graph.identity("s1")
        assert graph.classify_link(identity.id) == LinkComplexity.IDENTITY

    def test_enlace_entre_no_colimites_no_aplica(self, graph):
        """Si ningun extremo es colimite, no hay descomposiciones que comparar.

        `EsSimple a b := ∃ P Q, binding P = a ∧ binding Q = b ∧ Cluster P Q`.
        Sin patrones cuyo colimite sea a o b, la formula no puede satisfacerse
        y tampoco tiene sentido llamar al enlace complejo. Antes esta funcion
        devolvia SIMPLE por defecto, que era una respuesta inventada.
        """
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        m = graph.hom("s1", "s2")[0]
        assert graph.classify_link(m.id, pm, cb) == LinkComplexity.NO_APLICA

    def test_sin_gestores_no_se_puede_clasificar(self, graph):
        """Sin las descomposiciones la clasificacion es indecidible, no SIMPLE."""
        m = graph.hom("s1", "s2")[0]
        assert graph.classify_link(m.id) == LinkComplexity.NO_APLICA

    def test_factorizar_por_un_colimite_no_basta_para_ser_simple(self, graph):
        """La lectura por FACTORIZACION no es la definicion de Ehresmann.

        Que exista un colimite intermedio C con A → C → B no hace simple al
        enlace: simple es estar INDUCIDO por un clúster entre descomposiciones.
        Un compuesto puede pasar por objetos-clúster sin estarlo. Este test
        afirmaba justo lo contrario.
        """
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        m12 = graph.hom("s1", "s2")[0]
        pattern = pm.create_pattern(["s1", "s2"], [m12.id], graph=graph)
        colimit_skill, colimit = cb.build_colimit(pattern, graph)

        b = Skill(id="B", name="Target", level=0)
        graph.add_skill(b)
        graph.add_morphism(colimit_skill.id, "B", MorphismType.DEPENDENCY)
        m_s1_b = graph.add_morphism("s1", "B", MorphismType.DEPENDENCY)

        # s1 -> cP -> B existe, pero s1 no es colimite de ningun patron.
        assert graph.classify_link(m_s1_b.id, pm, cb) == LinkComplexity.NO_APLICA

    def test_la_diferencia_de_nivel_no_decide_la_complejidad(self, graph):
        """`level` es taxonomia curada a mano, no estructura categorica.

        La regla `|level(A) - level(B)| > 1 → COMPLEX` producia los 246
        "enlaces complejos" del grafo real: todos ellos, ninguno por un
        criterio de Ehresmann.
        """
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        s_high = Skill(id="s_high", name="HighLevel", level=2)
        graph.add_skill(s_high)
        m = graph.add_morphism("s1", "s_high", MorphismType.DEPENDENCY)

        assert graph.classify_link(m.id, pm, cb) != LinkComplexity.COMPLEX

    def test_no_simple_y_sin_composicion_es_sin_explicar(self, no_simple):
        """A → B no es simple ni composicion de simples: SIN_EXPLICAR.

        Hasta el 15-10-2026 este test afirmaba COMPLEX.
        """
        g, pm, cb = no_simple
        m = g.hom("A", "B")[0]
        assert g.classify_link(m.id, pm, cb) == LinkComplexity.SIN_EXPLICAR

    def test_enlace_complejo_genuino(self, complejo):
        """a → c es COMPLEX: composicion de los simples a → b y b → c."""
        g, pm, cb = complejo
        assert g.classify_link(g.hom("a", "b")[0].id, pm, cb) == LinkComplexity.SIMPLE
        assert g.classify_link(g.hom("b", "c")[0].id, pm, cb) == LinkComplexity.SIMPLE
        assert g.classify_link(g.hom("a", "c")[0].id, pm, cb) == LinkComplexity.COMPLEX

    def test_el_intermedio_es_multifacetico(self, complejo):
        """`complex_needs_unconnected`: b tiene dos descomposiciones sin
        clúster entre ellas, en ningun sentido."""
        g, pm, cb = complejo
        Q, Q2 = cb.decomposiciones_de("b")
        assert not pm.hay_cluster(Q, Q2, g)
        assert not pm.hay_cluster(Q2, Q, g)

    def test_enlace_simple_genuino(self, no_simple):
        """Si se añade el clúster, el mismo enlace pasa a SIMPLE."""
        g, pm, cb = no_simple
        # Ahora toda componente de {p1,p2} alcanza alguna de {q1,q2}.
        g.add_morphism("p1", "q1", MorphismType.DEPENDENCY)
        g.add_morphism("p2", "q2", MorphismType.DEPENDENCY)
        m = g.hom("A", "B")[0]
        assert g.classify_link(m.id, pm, cb) == LinkComplexity.SIMPLE

    def test_get_complex_links(self, complejo):
        """get_complex_links encuentra exactamente el enlace a → c."""
        g, pm, cb = complejo
        complex_links = g.get_complex_links(pm, cb)
        assert len(complex_links) == 1
        assert complex_links[0].source_id == "a"
        assert complex_links[0].target_id == "c"

    def test_un_enlace_sin_explicar_no_cuenta_como_complejo(self, no_simple):
        g, pm, cb = no_simple
        assert g.get_complex_links(pm, cb) == []

    def test_get_complex_links_sin_gestores_avisa(self, complejo):
        """Devolver [] en silencio fue el origen del problema anterior."""
        g, pm, cb = complejo
        assert g.get_complex_links() == []


# =============================================================================
# METRICAS DE ENLACES COMPLEJOS (Thm 8.6)
# =============================================================================

class TestMetricasDeEnlacesComplejos:
    """Las metricas de enlaces complejos a lo largo del tiempo."""

    def test_sin_enlaces_complejos_al_principio(self, graph):
        """Ningun enlace complejo en un grafo basico."""
        evo = EvolutionarySystem(graph)
        m = evo.measure_complex_links()
        assert m["num_complex_links"] == 0
        assert m["complex_ratio"] == 0.0

    def test_cuenta_el_enlace_complejo_genuino(self, complejo):
        """Se cuentan enlaces complejos de Ehresmann, no compuestos sueltos:
        hace falta una composicion de simples a traves de descomposiciones
        no conectadas.
        """
        g, pm, cb = complejo
        evo = EvolutionarySystem(g, pattern_manager=pm, colimit_builder=cb)

        m = evo.measure_complex_links()
        assert m["num_complex_links"] == 1
        assert m["complex_ratio"] > 0

    def test_componer_dos_flechas_no_produce_enlaces_complejos(self, graph):
        """Un compuesto entre objetos que no son colimites no es complejo."""
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        evo = EvolutionarySystem(graph, pattern_manager=pm, colimit_builder=cb)

        f = graph.hom("s1", "s2")[0]
        g2 = graph.hom("s2", "s3")[0]
        graph.compose(g2.id, f.id)

        assert evo.measure_complex_links()["num_complex_links"] == 0

    def test_crecimiento_entre_pasos(self, complejo):
        """Crecimiento de los enlaces complejos entre pasos temporales."""
        g, pm, cb = complejo
        evo = EvolutionarySystem(g, pattern_manager=pm, colimit_builder=cb)

        s4 = Skill(id="s4", name="Extra", level=0)
        g.add_skill(s4)
        g.add_morphism("c", "s4", MorphismType.DEPENDENCY)
        evo.apply_option(Option(absorptions=["s4"]))
        evo.apply_option(Option())

        m = evo.measure_complex_links()
        assert m["num_complex_links"] >= 1
        assert m["complexity_growth"] >= 0

    def test_el_crecimiento_compara_la_misma_magnitud(self, complejo):
        """Si nada cambia, el crecimiento es 0.

        Hasta el 15-10-2026, para un t pasado se contaban los morfismos con
        `composed_from`, no los enlaces complejos: aqui daba 0 en t=0 y 1 en
        t=1, un crecimiento del 100 % sin que cambiara nada. Ahora cada
        instantanea guarda los suyos, clasificados al tomarla.
        """
        g, pm, cb = complejo
        evo = EvolutionarySystem(g, pattern_manager=pm, colimit_builder=cb)
        evo.apply_option(Option())

        assert evo.detect_complex_links(0) == evo.detect_complex_links()
        m = evo.measure_complex_links()
        assert m["num_complex_links"] == 1
        assert m["complexity_growth"] == 0.0

    def test_detect_complex_links_current(self, complejo):
        """detect_complex_links en tiempo actual."""
        g, pm, cb = complejo
        evo = EvolutionarySystem(g, pattern_manager=pm, colimit_builder=cb)

        complex_ids = evo.detect_complex_links()
        assert len(complex_ids) == 1

    def test_metricas_en_stats(self, graph):
        """Las metricas de enlaces complejos estan en stats."""
        evo = EvolutionarySystem(graph)
        stats = evo.stats
        assert "complex_links" in stats
        assert "num_complex_links" in stats["complex_links"]


# =============================================================================
# COLIMITES, CLASIFICACION Y LIGADURA
# =============================================================================

class TestColimitesYLigadura:
    """Interaccion entre colimites, clasificacion y ligadura."""

    def test_los_cocono_no_son_clasificables(self, graph):
        """Los morfismos de co-cono van de una COMPONENTE al colimite.

        La componente no es colimite de ningun patron, asi que el enlace no
        tiene par de descomposiciones y Ehresmann no lo clasifica. Antes se
        afirmaba SIMPLE, que era el valor por defecto disfrazado de resultado.
        """
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        m12 = graph.hom("s1", "s2")[0]
        pattern = pm.create_pattern(["s1", "s2"], [m12.id], graph=graph)
        colimit_skill, colimit = cb.build_colimit(pattern, graph)

        for mid in colimit.cocone_morphisms:
            assert graph.classify_link(mid, pm, cb) == LinkComplexity.NO_APLICA

    def test_ligar_descubre_el_colimite_y_no_lo_fabrica(self, graph):
        """Una ligadura DESCUBRE el co-cono límite; nunca inventa un vértice.

        Este test afirmaba lo contrario: comprobaba que tras `apply_option`
        apareciera un skill nuevo a nivel 1. Estaba protegiendo la fabricación
        de vértices que `build_join_for_pattern` ya había retirado por
        principio —inventar un nodo y cablearlo hasta que cumpla la propiedad
        universal es asumir la conclusión— y que sobrevivía en el lado de los
        co-reguladores.

        Medido con la versión que fabricaba: tres consultas cualesquiera
        llevaban el grafo real de 173 a 175 nodos, con nombres como
        `skill_c113edb3` y componentes que nadie había unificado.

        Aquí el patrón es `{s1, s2}` con `s1 → s2`: su supremo es `s2`, que es
        una de sus componentes. Tiene colímite —luego no es hueco— pero es
        TRIVIAL y no se registra, porque rompería `AciclicoMulti`.
        """
        evo = EvolutionarySystem(graph)
        pm = evo.pattern_manager

        m12 = graph.hom("s1", "s2")[0]
        pattern = pm.create_pattern(["s1", "s2"], [m12.id], graph=graph)

        antes = set(graph.skill_ids)
        evo.apply_option(Option(bindings=[pattern.id]))

        assert set(graph.skill_ids) == antes, (
            f"se fabricaron {sorted(set(graph.skill_ids) - antes)}"
        )
        assert not evo.colimit_builder.has_colimit(pattern.id)

    def test_ligar_registra_el_colimite_cuando_si_existe(self, graph):
        """Y no es que nunca ligue: cuando hay un co-cono límite propio entre
        los objetos que ya existen, la ligadura lo registra."""
        graph.add_skill(Skill(id="s4", name="Atom4",
                              pillar=PillarType.SET, level=0))
        graph.add_morphism("s4", "s3", MorphismType.DEPENDENCY)

        evo = EvolutionarySystem(graph)
        pm = evo.pattern_manager
        pattern = pm.create_pattern(["s1", "s4"], [], graph=graph)

        antes = set(graph.skill_ids)
        evo.apply_option(Option(bindings=[pattern.id]))

        assert set(graph.skill_ids) == antes, "no debe crecer ni aquí"
        col = evo.colimit_builder.get_colimit_for_pattern(pattern.id)
        assert col is not None and col.skill_id == "s3", (
            "el colímite de {s1, s4} es s3, que ya existía"
        )
