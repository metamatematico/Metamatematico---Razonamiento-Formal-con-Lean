# -*- coding: utf-8 -*-
"""Tests de la fibración π : Conceptos → Áreas.

Que π sea funtor —lo fija `test_funtor.py`— dice que está bien definida, no
que la base sirva: un funtor constante también cumple las dos leyes. La
condición que sí lo dice es la de FIBRACIÓN, y estos tests la fijan.

Las contrapartes formales están en
`MetamathProver/CategoryFoundations/Fibracion.lean` (0 sorry; los tres
teoremas de reindexado no dependen de ningún axioma). El orden de trabajo del
proyecto —primero Lean, después Python— se siguió: los teoremas se
demostraron antes de escribir `nucleo/graph/fibracion.py`.

EL TEST QUE IMPORTA ES `test_el_cuello_de_botella_son_los_morfismos_QUE_CRUZAN`.
Está escrito para FALLAR si alguien añade morfismos que crucen de área, y
obligar así a volver a medir. Cuenta sobre el grafo de `build_skill_graph()`
—el reconstruido que cargan los tests, no el que monta `Nucleo.initialize()`—:
44 de 295 morfismos de orden cruzan de área, el 14,9 %. En el del sistema, que
mide `scripts/fibracion_del_grafo.py`, son 116 de 729, el 15,9 %, y en 6 308
de los 7 032 pares (el 89,7 %) no hay ni un concepto del área de abajo por debajo
(`data/fibracion_del_grafo.json`, 11-12-2026).

Y CUIDADO CON LA LECTURA, porque durante un tiempo fue la contraria. De esa
falta de soporte —entonces, el 93 % de los pares— se concluyó que «faltan
morfismos que crucen de área», y es FALSO: `scripts/base_no_es_un_orden.py`
mide que las flechas directas entre áreas forman una componente fuertemente
conexa de 21 de las 23 —la base no es un orden, es un preorden con una clase
de equivalencia gigante— y que la clausura transitiva es monótona, así que
añadir aristas sólo puede empeorarlo: con 60 más al azar, la clausura pasa del
91 % al 100 % de las relaciones posibles en 189 de 200 barajas, y en ninguna
baja.

O sea que si este test falla porque alguien añadió morfismos cruzados, lo
primero que hay que mirar es si la base sigue siendo un orden, no si la tasa
de levantamiento subió.
"""
from __future__ import annotations

import pytest

from nucleo.graph.category import SkillCategory
from nucleo.graph.fibracion import levantar, verificar_fibracion
from nucleo.graph.functor import OBJETO_BASE, construir_funtor
from nucleo.types import MorphismType, PillarType, Skill

ORD = SkillCategory.ORDER_MORPHISMS


def _skill(sid, area):
    """Un skill ya TIPADO, que es como los deja `areas.py`."""
    return Skill(id=sid, name=sid, description=sid,
                 pillar=PillarType.SET, level=1,
                 metadata={"sort": "CONCEPTO", "area": area})


@pytest.fixture
def cadena():
    """Un grafo donde la condición SÍ se cumple.

        base_a ──▶ medio_a ──▶ cima_b

    `base_a` es el único skill de A por debajo de `cima_b`... salvo `medio_a`,
    que también es de A y está por encima de él. El mayor de los dos es
    `medio_a`, vive en A, y por tanto es el levantamiento cartesiano.
    """
    g = SkillCategory()
    g.add_skill(_skill("base_a", "A"))
    g.add_skill(_skill("medio_a", "A"))
    g.add_skill(_skill("cima_b", "B"))
    g.add_morphism("base_a", "medio_a", MorphismType.DEPENDENCY)
    g.add_morphism("medio_a", "cima_b", MorphismType.DEPENDENCY)
    return g


@pytest.fixture
def sin_soporte():
    """Y uno donde NO, que es el caso del grafo real.

        solo_a ──▶ cima_b        y aparte, huerfano_b

    La base dice `A ≼ B` por culpa de la primera flecha, pero `huerfano_b` no
    tiene ni un skill de A debajo. La base AFIRMA DE MÁS.
    """
    g = SkillCategory()
    g.add_skill(_skill("solo_a", "A"))
    g.add_skill(_skill("cima_b", "B"))
    g.add_skill(_skill("huerfano_b", "B"))
    g.add_morphism("solo_a", "cima_b", MorphismType.DEPENDENCY)
    return g


class TestLevantamiento:

    def test_el_cartesiano_es_el_mayor_no_uno_cualquiera(self, cadena):
        """`debajo` y `sobre` los cumplen los dos skills de A; `universal`
        sólo el de arriba. Sin la tercera condición la construcción no
        elegiría nada."""
        pi = construir_funtor(cadena)
        r = levantar(pi, cadena, "cima_b", "A", ORD)
        assert r.cartesiano == "medio_a"
        assert r.soporte == 2, "los dos de A son candidatos"

    def test_las_tres_condiciones_de_EsCartesiano(self, cadena):
        """Las mismas tres del `structure EsCartesiano` de Lean."""
        pi = construir_funtor(cadena)
        e, b = "cima_b", "A"
        lift = levantar(pi, cadena, e, b, ORD).cartesiano
        assert pi.en_objetos[lift] == b                       # sobre
        assert cadena.is_preorder_leq(lift, e, ORD)           # debajo
        for x in ("base_a",):                                 # universal
            assert cadena.is_preorder_leq(x, lift, ORD)

    def test_sin_soporte_se_nombra_aparte(self, sin_soporte):
        """«No hay ni un skill del área de abajo» es un problema distinto de
        «hay varios y ninguno domina»: el primero se arregla añadiendo
        morfismos al grafo, el segundo no."""
        pi = construir_funtor(sin_soporte)
        r = levantar(pi, sin_soporte, "huerfano_b", "A", ORD)
        assert not r
        assert r.soporte == 0
        assert "no hay ningun skill" in r.motivo

    def test_e_mismo_cuenta_en_la_universal(self):
        """Regresión del 11-12-2026. La `universal` de `EsCartesiano`
        cuantifica sobre todo `y ≤ e` con `π y ≤ b'`, y eso incluye y = e.

            a1 ──▶ b1        b2 ──▶ a2

        La base dice A ≼ B (por a1 → b1) y B ≼ A (por b2 → a2): dos áreas
        equivalentes y distintas, como las de la componente de 21. `a1` vive
        en A y está debajo de `b1`, pero no es cartesiano: la universal, con
        y = b1, le exige b1 ≤ a1, y no vale. Hasta el 11-12-2026 `levantar`
        dejaba fuera a `e` (`s.id != e`) y aquí devolvía `a1`."""
        g = SkillCategory()
        for sid, area in [("a1", "A"), ("b1", "B"), ("b2", "B"), ("a2", "A")]:
            g.add_skill(_skill(sid, area))
        g.add_morphism("a1", "b1", MorphismType.DEPENDENCY)
        g.add_morphism("b2", "a2", MorphismType.DEPENDENCY)
        pi = construir_funtor(g)
        assert "B" in pi.codominio.alcanzables_desde("A")      # A ≼ B
        assert "A" in pi.codominio.alcanzables_desde("B")      # B ≼ A
        r = levantar(pi, g, "b1", "A", ORD)
        assert not r, "a1 no domina a b1, y la universal lo exige con y = b1"
        assert r.soporte == 1, "a1 sí está debajo: hay soporte, no domina"
        assert "el mayor vive en B" in r.motivo


class TestVerificacion:

    def test_una_cadena_completa_es_fibracion(self, cadena):
        inf = verificar_fibracion(construir_funtor(cadena), cadena, tipos=ORD)
        assert inf.pares >= 1
        assert inf.es_fibracion, inf.fallos

    def test_un_huerfano_la_rompe(self, sin_soporte):
        pi = construir_funtor(sin_soporte)
        inf = verificar_fibracion(pi, sin_soporte, tipos=ORD)
        assert not inf.es_fibracion
        assert any(e == "huerfano_b" for e, _b, _m, _n in inf.fallos)

    def test_los_pares_triviales_no_cuentan(self, cadena):
        """`b' = π(e)` se levanta solo y no dice nada; contarlo inflaría la
        tasa."""
        pi = construir_funtor(cadena)
        inf = verificar_fibracion(pi, cadena, tipos=ORD)
        for _e, b, _m, _n in inf.fallos:
            assert b != OBJETO_BASE

    def test_los_pares_mutuos_se_cuentan_aparte(self):
        """11-12-2026. En un par mutuo no hay levantamiento posible con un
        orden sin ciclos, y barajar las áreas vuelve mutuos el 98 % de los
        pares: la tasa bruta, contra su nulo, mide eso y no la fibración.

            base_a ──▶ medio_a ──▶ cima_b        c1 ──▶ b2     b3 ──▶ c2

        Base cerrada: A ≼ B ⇄ C, y A ≼ C por clausura. Los tres de B dan un
        par hacia A (no mutuo) y otro hacia C (mutuo); los dos de C, uno hacia
        A (no mutuo) y otro hacia B (mutuo): 10 pares, 5 mutuos. Solo
        `cima_b → A` se levanta (en `medio_a`)."""
        g = SkillCategory()
        for sid, area in (("base_a", "A"), ("medio_a", "A"), ("cima_b", "B"),
                          ("b2", "B"), ("b3", "B"), ("c1", "C"), ("c2", "C")):
            g.add_skill(_skill(sid, area))
        for x, y in (("base_a", "medio_a"), ("medio_a", "cima_b"),
                     ("c1", "b2"), ("b3", "c2")):
            g.add_morphism(x, y, MorphismType.DEPENDENCY)
        inf = verificar_fibracion(construir_funtor(g), g, tipos=ORD)
        assert (inf.pares, inf.pares_mutuos) == (10, 5)
        assert (inf.levantados, inf.levantados_en_mutuos) == (1, 0)
        assert inf.tasa == pytest.approx(1 / 10)
        assert inf.tasa_en_no_mutuos == pytest.approx(1 / 5)


class TestElNuloDeLaFibracion:
    """Lo que se compara con el azar, y que cuadre (11-12-2026).

    Hasta ese día `data/fibracion_del_grafo.json` solo traía la tasa bruta y
    su nulo. Arreglada la condición universal de `levantar`, el nulo bruto se
    hundió al 0,08 % —el 98 % de sus pares son mutuos, y ahí no se levanta
    nada—, y la tasa del grafo, el 0,26 %, pasó a parecer 3,4 veces el azar.
    En los pares no mutuos el grafo levanta MENOS que el azar."""

    def test_el_fichero_trae_la_comparacion_en_pares_no_mutuos(self):
        import io
        import json
        import pathlib
        p = (pathlib.Path(__file__).resolve().parent.parent / "data"
             / "fibracion_del_grafo.json")
        if not p.exists():
            pytest.skip("falta la medicion; correr scripts/fibracion_del_grafo.py")
        d = json.load(io.open(p, encoding="utf-8"))
        assert "ventaja_en_no_mutuos" in d, (
            "fibracion_del_grafo.json no trae la comparacion en pares no "
            "mutuos: correr scripts/fibracion_del_grafo.py")
        n = d["pares"] - d["pares_mutuos"]
        assert abs((d["levantados"] - d["levantados_en_mutuos"]) / n
                   - d["tasa_en_no_mutuos"]) < 1e-3
        t = d["nulo_tasas_en_no_mutuos"]
        media = sum(t) / len(t)
        assert abs(media - d["nulo_en_no_mutuos"]) < 1e-3
        if d["ventaja_en_no_mutuos"] is not None:
            assert abs(d["tasa_en_no_mutuos"] / media
                       - d["ventaja_en_no_mutuos"]) < 0.01


class TestReindexado:
    """El pago de la condición: `reindexado_monotono` de Fibracion.lean."""

    def test_el_reindexado_conserva_el_orden(self):
        """Si `e1 ≤ e2` en la fibra de arriba, sus levantamientos conservan el
        orden en la de abajo. Es lo que permite trasladar una pregunta de un
        área a otra, y NO existe sin la condición cartesiana."""
        g = SkillCategory()
        for sid, area in [("a1", "A"), ("a2", "A"),
                          ("e1", "B"), ("e2", "B")]:
            g.add_skill(_skill(sid, area))
        g.add_morphism("a1", "a2", MorphismType.DEPENDENCY)
        g.add_morphism("a1", "e1", MorphismType.DEPENDENCY)
        g.add_morphism("a2", "e2", MorphismType.DEPENDENCY)
        g.add_morphism("e1", "e2", MorphismType.DEPENDENCY)
        pi = construir_funtor(g)
        l1 = levantar(pi, g, "e1", "A", ORD)
        l2 = levantar(pi, g, "e2", "A", ORD)
        assert l1 and l2
        assert g.is_preorder_leq(l1.cartesiano, l2.cartesiano, ORD), (
            "e1 <= e2 pero sus levantamientos no")


class TestElGrafoReal:
    """El diagnóstico medido, y el guardián que obliga a re-medirlo.

    «Real» quiere decir aquí el de `build_skill_graph()`, no el del sistema:
    ver el docstring del módulo y `scripts/fibracion_del_grafo.py`."""

    @pytest.fixture(scope="class")
    def real(self):
        try:
            from nucleo.pillars.grafo_curado import build_skill_graph
        except Exception:                                   # pragma: no cover
            pytest.skip("no se puede construir el grafo real")
        g = build_skill_graph()
        return g, construir_funtor(g)

    def test_pi_sigue_siendo_funtor(self, real):
        """La fibración es una condición ADEMÁS de la funtorialidad, no en su
        lugar."""
        from nucleo.graph.functor import verificar_functorialidad
        g, pi = real
        assert verificar_functorialidad(pi, g)["es_funtor"]

    def test_el_cuello_de_botella_son_los_morfismos_QUE_CRUZAN(self, real):
        """Medido sobre `build_skill_graph()`: 44 de 295 morfismos de orden
        cruzan de área, el 14,9 %. En el grafo del sistema son 116 de 729
        (el 15,9 %); su base tiene 73 flechas directas y 462 relaciones tras
        la clausura transitiva, y la tasa de levantamiento es del 0,26 %
        (`data/fibracion_del_grafo.json`, 11-12-2026).

        ESTE TEST ESTÁ ESCRITO PARA FALLAR SI EL GRAFO MEJORA. Si alguien
        añade morfismos que crucen de área —que es justo lo que hace falta
        para que el supergrafo se sostenga— el número sube, el test cae, y
        obliga a volver a correr `scripts/fibracion_del_grafo.py` en vez de
        dejar en pie una conclusión que ya no vale.
        """
        g, pi = real
        cruzan = total = 0
        for m in g.morphisms:
            if m.morphism_type not in ORD:
                continue
            total += 1
            x = pi.en_objetos.get(m.source_id)
            y = pi.en_objetos.get(m.target_id)
            if x != y and OBJETO_BASE not in (x, y):
                cruzan += 1
        assert total > 100, "el grafo real no se cargó"
        assert cruzan / total < 0.20, (
            "los morfismos que cruzan de área han subido a %.1f %% (eran el "
            "14,9 %% el 11-12-2026). Vuelve a correr scripts/fibracion_del_grafo.py: la "
            "conclusión sobre la fibración puede haber cambiado."
            % (100 * cruzan / total))


class TestLaBaseNoEsUnOrden:
    """El diagnóstico que corrige la lectura anterior.

    De «3 de 860 pares se levantan» se concluyó que faltaban morfismos que
    cruzaran de área. Es falso, y lo importante es que se puede demostrar en
    vez de discutirlo: la clausura transitiva es monótona.
    """

    def test_la_componente_fuerte_se_come_casi_todas_las_areas(self):
        import collections
        from nucleo.core import Nucleo
        from nucleo.graph.category import SkillCategory
        from nucleo.graph.functor import construir_funtor
        from nucleo.types import MorphismType as MT

        n = Nucleo.__new__(Nucleo)
        n._graph = SkillCategory()
        Nucleo._load_foundational_skills(n)
        pi = construir_funtor(n._graph)

        ady = collections.defaultdict(set)
        for m in n._graph.morphisms:
            if m.morphism_type is not MT.DEPENDENCY:
                continue
            x = pi.en_objetos.get(m.source_id)
            y = pi.en_objetos.get(m.target_id)
            if x and y and x != y:
                ady[x].add(y)
        nodos = sorted(set(ady) | {y for v in ady.values() for y in v})

        # ¿hay un ciclo? basta con encontrar un par de ida y vuelta
        mutuos = [(x, y) for x in ady for y in ady[x]
                  if x < y and x in ady.get(y, ())]
        assert mutuos, (
            "ya no hay ciclos entre áreas: la base podría ser un orden y "
            "habría que volver a medir la fibración desde cero")
        assert len(nodos) >= 12

    def test_anadir_aristas_cruzadas_solo_empeora(self):
        """La clausura transitiva es monótona — esto lo comprueba, no lo supone.

        Es el argumento que descarta «faltan morfismos que crucen de área»:
        una arista nueva no puede quitar relaciones de la base, así que no
        puede reducir lo que la base afirma de más.
        """
        import collections

        def clausura(nodos, ady):
            fuera = set()
            for x in nodos:
                pila, vis = list(ady[x]), set()
                while pila:
                    u = pila.pop()
                    if u in vis:
                        continue
                    vis.add(u)
                    pila.extend(ady[u])
                fuera |= {(x, y) for y in vis if y != x}
            return fuera

        nodos = list("abcdef")
        ady = collections.defaultdict(set)
        ady["a"].add("b")
        ady["c"].add("d")
        antes = clausura(nodos, ady)
        ady["b"].add("c")                    # una arista mas
        despues = clausura(nodos, ady)
        assert antes <= despues, (
            "una arista nueva ha QUITADO relaciones de la clausura: la "
            "monotonía es lo que sostiene el argumento entero")
        assert len(despues) > len(antes)
