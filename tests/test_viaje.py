# -*- coding: utf-8 -*-
"""Viajar por la fibración: trasladar un concepto al área que lo sostiene.

QUE SE VIGILA AQUI, Y POR QUE NO ES LO MISMO QUE `test_fibracion.py`
--------------------------------------------------------------------
`test_fibracion.py` comprueba la CONDICION —si cada par admite levantamiento
cartesiano—. Estos tests comprueban el USO: que `viaje.py` devuelva el
traslado correcto cuando existe, y que se NIEGUE con su motivo cuando no.

La segunda mitad es la que importa. π no es una fibración —en la base directa,
161 de 1 694 pares, el 9,5 %; en los pares donde un viaje es posible, 13,4 %
contra un azar del 7,6 % de media en 200 barajas (`data/nulo_estratificado.json`,
11-12-2026)— así que la mayoría
de las preguntas no tienen respuesta, y un módulo de viajes que devolviera «lo
más parecido» convertiría ese 90 % en respuestas plausibles sin soporte. Es
exactamente lo que este sistema existe para no hacer, y por eso se testea el
NO.
"""
import pytest

from nucleo.graph.category import SkillCategory
from nucleo.graph.functor import construir_funtor
from nucleo.graph.viaje import (BaseDirecta, Cobertura, base_directa,
                                cobertura, destinos, orden_de_pi, ruta,
                                viajar)
from nucleo.types import MorphismType, PillarType, Skill


def _skill(sid, area):
    return Skill(id=sid, name=sid, description=sid,
                 pillar=PillarType.SET, level=1,
                 metadata={"sort": "CONCEPTO", "area": area})


@pytest.fixture
def cadena():
    """base_a -> medio_a -> cima_b. El viaje de `cima_b` a A da `medio_a`."""
    g = SkillCategory()
    for sid, ar in (("base_a", "A"), ("medio_a", "A"), ("cima_b", "B")):
        g.add_skill(_skill(sid, ar))
    g.add_morphism("base_a", "medio_a", MorphismType.DEPENDENCY)
    g.add_morphism("medio_a", "cima_b", MorphismType.DEPENDENCY)
    return g


@pytest.fixture
def tres_pisos():
    """a -> b -> c con tres areas, para encadenar dos viajes."""
    g = SkillCategory()
    for sid, ar in (("raiz_a", "A"), ("medio_b", "B"), ("cima_c", "C")):
        g.add_skill(_skill(sid, ar))
    g.add_morphism("raiz_a", "medio_b", MorphismType.DEPENDENCY)
    g.add_morphism("medio_b", "cima_c", MorphismType.DEPENDENCY)
    return g


class TestViajeSimple:

    def test_el_viaje_devuelve_el_soporte(self, cadena):
        v = viajar(cadena, "cima_b", "A")
        assert v, v.motivo
        assert v.soporte == "medio_a", "el cartesiano es el MAYOR, no `base_a`"
        assert v.area_origen == "B"

    def test_es_verdadero_o_falso_segun_exista(self, cadena):
        assert viajar(cadena, "cima_b", "A")
        assert not viajar(cadena, "cima_b", "Z")

    def test_negarse_a_un_area_que_la_base_no_afirma(self, cadena):
        """El caso que NO puede contestarse con una aproximacion."""
        v = viajar(cadena, "cima_b", "Z")
        assert v.soporte is None
        assert "no es un area" in v.motivo

    def test_no_se_viaja_al_area_propia(self, cadena):
        v = viajar(cadena, "cima_b", "B")
        assert not v and "ya vive" in v.motivo

    def test_un_nodo_que_no_existe_no_revienta(self, cadena):
        v = viajar(cadena, "no-existe", "A")
        assert not v and "no esta en el grafo" in v.motivo


class TestLaBaseEsLaDirecta:
    """Viajar por la clausura seria afirmar un soporte que nadie induce."""

    def test_la_base_directa_no_cierra(self, tres_pisos):
        pi = construir_funtor(tres_pisos)
        # cerrada: desde A se llega a B y a C
        assert pi.codominio.alcanzables_desde("A") >= {"A", "B", "C"}
        # directa: desde A solo a B
        d = base_directa(pi)
        assert d.codominio.alcanzables_desde("A") == {"A", "B"}
        assert isinstance(d.codominio, BaseDirecta)

    def test_no_se_viaja_por_una_relacion_solo_de_la_clausura(self, tres_pisos):
        """`A ≼ C` existe en la clausura y NINGUN morfismo la induce.

        Es la diferencia entre 69 flechas y 462 relaciones en el grafo real.
        Contestar por una de las 393 inventadas seria dar un soporte que el
        grafo no tiene.
        """
        v = viajar(tres_pisos, "cima_c", "A")
        assert not v
        assert "la base no afirma" in v.motivo

    def test_pero_si_por_la_flecha_directa(self, tres_pisos):
        assert viajar(tres_pisos, "cima_c", "B").soporte == "medio_b"

    def test_en_la_base_directa_un_viaje_no_es_el_cartesiano_de_la_cerrada(self):
        """11-12-2026. La base directa no es un preorden, y lo que se levanta en
        ella no es siempre el `EsCartesiano` de Fibracion.lean:

            a1 ──▶ b1        b2 ──▶ c1        c2 ──▶ a2

        Directas: A ≼ B, B ≼ C, C ≼ A, sin pares mutuos. Cerradas: las tres
        equivalentes. `b1` viaja a A por `a1` con la vista de un paso; en la
        cerrada, `b1` mismo es candidato (B ≼ A) y no está debajo de `a1`, así
        que no hay cartesiano. Es lo que pasa en 141 de los 161 viajes; en
        otros 2, ningún candidato domina a los demás."""
        from nucleo.graph.fibracion import levantar
        g = SkillCategory()
        for sid, ar in (("a1", "A"), ("b1", "B"), ("b2", "B"), ("c1", "C"),
                        ("c2", "C"), ("a2", "A")):
            g.add_skill(_skill(sid, ar))
        for x, y in (("a1", "b1"), ("b2", "c1"), ("c2", "a2")):
            g.add_morphism(x, y, MorphismType.DEPENDENCY)
        assert viajar(g, "b1", "A").soporte == "a1"
        assert not levantar(construir_funtor(g), g, "b1", "A",
                            SkillCategory.ORDER_MORPHISMS), (
            "en la base cerrada B ≼ A, y la universal con x = b1 lo impide")


class TestDestinos:

    def test_destinos_solo_devuelve_viajes_que_existen(self, cadena):
        ds = destinos(cadena, "cima_b")
        assert [v.destino for v in ds] == ["A"]
        assert all(bool(v) for v in ds), (
            "destinos() no puede devolver un viaje sin soporte: es la lista "
            "que se le enseña a alguien, y cada fila es una promesa")

    def test_desde_un_nodo_sin_area_no_hay_destinos(self, cadena):
        assert destinos(cadena, "no-existe") == []


class TestRuta:
    """Encadenar viajes. No es `reindexado_compuesto`: la base directa no es
    un preorden (11-12-2026), y aquí solo se comprueba que la cadena se arma
    paso a paso con viajes que existen."""

    def test_encadena_cuando_no_hay_flecha_directa(self, tres_pisos):
        r = ruta(tres_pisos, "cima_c", "A")
        assert [v.destino for v in r] == ["B", "A"], (
            "de C a A hay que pasar por B: la base no relaciona A y C "
            "directamente")
        assert r[0].soporte == "medio_b"
        assert r[1].soporte == "raiz_a"

    def test_la_ruta_de_un_solo_paso_es_el_viaje(self, tres_pisos):
        r = ruta(tres_pisos, "cima_c", "B")
        assert len(r) == 1 and r[0].soporte == "medio_b"

    def test_sin_ruta_devuelve_vacio(self, cadena):
        assert ruta(cadena, "cima_b", "Z") == []

    def test_el_tope_corta_la_cadena(self, tres_pisos):
        """Una cadena larga traslada tan lejos que deja de responder."""
        assert ruta(tres_pisos, "cima_c", "A", tope=1) == []


class TestCobertura:
    """Toda lista de viajes se publica con cuantos de los prometidos existen."""

    def test_la_cadena_entera_se_cubre(self, cadena):
        c = cobertura(cadena)
        assert c.pares == 1 and c.con_viaje == 1
        assert c.tasa == 1.0

    def test_cuenta_los_pares_que_la_base_afirma_y_no_se_cumplen(self):
        """El caso del grafo real: la base afirma y el total no lo sostiene."""
        g = SkillCategory()
        for sid, ar in (("solo_a", "A"), ("cima_b", "B"), ("huerfano_b", "B")):
            g.add_skill(_skill(sid, ar))
        g.add_morphism("solo_a", "cima_b", MorphismType.DEPENDENCY)
        c = cobertura(g)
        assert c.pares == 2, "la base afirma A ≼ B para LOS DOS de B"
        assert c.con_viaje == 1, "y solo `cima_b` tiene soporte"
        assert not viajar(g, "huerfano_b", "A")

    def test_una_cobertura_vacia_no_divide_por_cero(self):
        assert Cobertura().tasa == 0.0
        assert Cobertura().tasa_en_no_mutuos == 0.0

    def test_los_pares_mutuos_se_cuentan_aparte(self):
        """11-12-2026. En un par mutuo (b' ≼ π(e) y π(e) ≼ b') no hay viaje
        posible con un orden sin ciclos (`sin_cartesiano_en_un_par_mutuo`,
        Fibracion.lean), y barajar las áreas los multiplica:
        una tasa que los mezcla mide cuántos tiene cada base, no los viajes.

            base_a ──▶ medio_a ──▶ cima_b        c1 ──▶ b2     b3 ──▶ c2

        A ≼ B sin vuelta; B ⇄ C mutuas. Los tres de B dan un par hacia A (no
        mutuo) y otro hacia C (mutuo); los dos de C, uno hacia B (mutuo): 8
        pares, 5 mutuos. Solo `cima_b → A` tiene viaje (`medio_a`). `b2 → C`
        lo tenía con la condición vieja (`c1`), pero `c1` no domina a `b2`."""
        g = SkillCategory()
        for sid, ar in (("base_a", "A"), ("medio_a", "A"), ("cima_b", "B"),
                        ("b2", "B"), ("b3", "B"), ("c1", "C"), ("c2", "C")):
            g.add_skill(_skill(sid, ar))
        for x, y in (("base_a", "medio_a"), ("medio_a", "cima_b"),
                     ("c1", "b2"), ("b3", "c2")):
            g.add_morphism(x, y, MorphismType.DEPENDENCY)
        c = cobertura(g)
        assert (c.pares, c.pares_mutuos) == (8, 5)
        assert (c.con_viaje, c.con_viaje_en_mutuos) == (1, 0)
        assert c.tasa == pytest.approx(1 / 8)
        assert c.tasa_en_no_mutuos == pytest.approx(1 / 3), (
            "en los 3 pares donde un viaje es posible, existe 1")
        assert not viajar(g, "b2", "C"), "c1 está debajo de b2 pero no lo domina"


class TestElOrdenEsElDePi:
    """11-12-2026. Se levanta con el orden con el que se construye π.

    `construir_funtor` hace la base solo con ORDER_MORPHISMS, y con STUDY
    dentro `en_orden` anula la dependencia que contradice una flecha de
    estudio. Hasta ese día `viajar` y `cobertura` levantaban con `None` —todas
    las flechas—, y el soporte podía llegar por donde la base no mira: en el
    grafo real, `model-theory` «sostenía» a `computability-theory` por una
    analogía y `proof-theory` a `algorithm-analysis` por una traducción."""

    def test_el_orden_se_lee_de_pi_y_no_se_supone(self):
        """Un π hecho con todas las flechas tiene por orden el de todas: con
        él, `a2 ──TRANSLATION──▶ b2` entra en la base y sostiene el viaje.
        Hasta el 11-12-2026 `orden_de_pi` devolvía ORDER_MORPHISMS sin mirar
        π, y se levantaba con un orden distinto del de su base."""
        g = SkillCategory()
        for sid, ar in (("a2", "A"), ("b2", "B")):
            g.add_skill(_skill(sid, ar))
        g.add_morphism("a2", "b2", MorphismType.TRANSLATION)
        ORD = SkillCategory.ORDER_MORPHISMS

        assert orden_de_pi(g) == ORD
        assert orden_de_pi(g, construir_funtor(g)) == ORD
        todas = construir_funtor(g, solo_jerarquia=False)
        assert orden_de_pi(g, todas) is None
        assert base_directa(todas).solo_jerarquia is False, (
            "base_directa pierde con qué flechas se hizo π")

        assert not viajar(g, "b2", "A"), "con el orden de la jerarquía no hay base"
        assert viajar(g, "b2", "A", todas).soporte == "a2", (
            "con todas las flechas la base afirma A ≼ B y el levantamiento "
            "tiene que usar las mismas")

    @pytest.mark.parametrize("tipo", [MorphismType.ANALOGY,
                                      MorphismType.TRANSLATION])
    def test_una_flecha_fuera_del_orden_no_sostiene_un_viaje(self, tipo):
        """
            a1 ──DEPENDENCY──▶ b1        a2 ──tipo──▶ b2

        La primera flecha pone A ≼ B en la base; la segunda no entra en ella.
        `b1` viaja a A por `a1`; `b2` no, aunque `a2` le llegue por `tipo`."""
        g = SkillCategory()
        for sid, ar in (("a1", "A"), ("b1", "B"), ("a2", "A"), ("b2", "B")):
            g.add_skill(_skill(sid, ar))
        g.add_morphism("a1", "b1", MorphismType.DEPENDENCY)
        g.add_morphism("a2", "b2", tipo)
        assert viajar(g, "b1", "A").soporte == "a1"
        assert not viajar(g, "b2", "A"), (
            "una flecha %s no es soporte: π la deja fuera de la base" % tipo)
        c = cobertura(g)
        assert (c.pares, c.con_viaje) == (2, 1)

    def test_la_dependencia_que_anula_el_estudio_no_sostiene(self):
        """`homological-algebra ⇄ homological-algebra-cat` en pequeño:

            h ══STUDY══▶ hc ──DEPENDENCY──▶ h        c2 ──DEPENDENCY──▶ a2

        La dependencia contradice al estudio y se anula: la base pone A ≼ C
        por el estudio y C ≼ A por `c2 → a2`, áreas mutuas. Con todas las
        flechas, `hc → h` cerraba un ciclo y los dos viajaban (los 2 viajes en
        pares mutuos del grafo real); con el orden de π no viaja ninguno."""
        g = SkillCategory()
        for sid, ar in (("h", "A"), ("hc", "C"), ("a2", "A"), ("c2", "C")):
            g.add_skill(_skill(sid, ar))
        g.add_morphism("h", "hc", MorphismType.STUDY)
        g.add_morphism("hc", "h", MorphismType.DEPENDENCY)
        g.add_morphism("c2", "a2", MorphismType.DEPENDENCY)
        assert not viajar(g, "h", "C")
        assert not viajar(g, "hc", "A")
        c = cobertura(g)
        assert (c.pares, c.pares_mutuos, c.con_viaje) == (4, 4, 0)

    def test_con_un_ciclo_en_el_orden_un_par_mutuo_si_tiene_viaje(self):
        """Lo que dice `Cobertura`: en un par mutuo solo hay viaje si el orden
        de arriba tiene un ciclo, e ≤ e' ≤ e con e' ≠ e. El de π no tiene
        ninguno en el grafo real; aquí se fuerza uno para que la cuenta de
        `con_viaje_en_mutuos` no sea una línea que ningún test recorre.

            x_b ──DEPENDENCY──▶ y_c ──DEPENDENCY──▶ x_b"""
        g = SkillCategory()
        g.add_skill(_skill("x_b", "B"))
        g.add_skill(_skill("y_c", "C"))
        g.add_morphism("x_b", "y_c", MorphismType.DEPENDENCY)
        g.add_morphism("y_c", "x_b", MorphismType.DEPENDENCY)
        assert viajar(g, "x_b", "C").soporte == "y_c"
        c = cobertura(g)
        assert (c.pares, c.pares_mutuos) == (2, 2)
        assert (c.con_viaje, c.con_viaje_en_mutuos) == (2, 2)
        assert c.tasa_en_no_mutuos == 0.0, "sin pares no mutuos, la tasa es 0"


class TestElNuloDeLosViajesSeMide:
    """La ventaja de los viajes sobre el azar, medida y no escrita a mano.

    `viajes_del_grafo.py` guardaba `nulo_base_directa: 0.068` y
    `ventaja_sobre_el_nulo: 1.1` como constantes, medidas una vez cuando la
    tasa era del 7,3 %. El 29-09-2026 la tasa estaba en el 10,0 % y el fichero
    seguia diciendo 1,1x; medido de verdad, el grafo de antes de la tanda 2
    daba 0,91x —por DEBAJO del azar— y el de despues 1,45x. La pagina de
    visualizaciones leia esas constantes y las publicaba.
    """

    def test_el_fichero_trae_las_tasas_del_nulo_y_cuadran(self):
        import io
        import json
        import pathlib
        p = pathlib.Path(__file__).resolve().parent.parent / "data" / "viajes.json"
        if not p.exists():
            pytest.skip("falta la medicion; correr scripts/viajes_del_grafo.py")
        d = json.load(io.open(p, encoding="utf-8"))
        t = d.get("nulo_tasas")
        assert t, ("viajes.json no trae las tasas del nulo: se escribio a mano "
                   "o con una version vieja del script")
        media = sum(t) / len(t)
        assert abs(media - d["nulo_base_directa"]) < 1e-3
        assert abs(d["tasa"] / media - d["ventaja_sobre_el_nulo"]) < 0.01

    def test_trae_tambien_la_ventaja_comparable_y_cuadra(self):
        """11-12-2026. La ventaja que se lee es la de los pares NO mutuos: la
        bruta mezcla los mutuos, donde no hay viaje posible, y el azar tiene
        tres de cada cuatro (el grafo, tres de cada diez). La página la lee si
        está; si falta, vuelve a la bruta sin avisar, y por eso se exige aquí."""
        import io
        import json
        import pathlib
        p = pathlib.Path(__file__).resolve().parent.parent / "data" / "viajes.json"
        if not p.exists():
            pytest.skip("falta la medicion; correr scripts/viajes_del_grafo.py")
        d = json.load(io.open(p, encoding="utf-8"))
        assert d.get("ventaja_en_no_mutuos"), (
            "viajes.json no trae la ventaja en pares no mutuos: correr "
            "scripts/viajes_del_grafo.py")
        n = d["pares"] - d["pares_mutuos"]
        assert abs((d["con_viaje"] - d["con_viaje_en_mutuos"]) / n
                   - d["tasa_en_no_mutuos"]) < 1e-3
        t = d["nulo_tasas_en_no_mutuos"]
        media = sum(t) / len(t)
        assert abs(media - d["nulo_en_no_mutuos"]) < 1e-3
        assert abs(d["tasa_en_no_mutuos"] / media
                   - d["ventaja_en_no_mutuos"]) < 0.01

    def test_los_cartesianos_son_los_levantamientos_de_la_fibracion(self):
        """11-12-2026. Cada viaje lleva `cartesiano`: si la base CERRADA da el
        mismo soporte. Son LOS MISMOS PARES que levanta la fibración —medidos
        por otro camino—, no solo otros tantos: los documentos dicen «los
        mismos 18 de la fibración», y hasta que `fibracion_del_grafo.json`
        guardó los pares esto solo comparaba cuentas. Es la cifra que la página
        enseña («18 de 161»). Si un día no cuadran, alguno de los dos ficheros
        es de otro grafo."""
        import io
        import json
        import pathlib
        raiz = pathlib.Path(__file__).resolve().parent.parent / "data"
        pv, pf = raiz / "viajes.json", raiz / "fibracion_del_grafo.json"
        if not (pv.exists() and pf.exists()):
            pytest.skip("faltan las mediciones")
        v = json.load(io.open(pv, encoding="utf-8"))
        f = json.load(io.open(pf, encoding="utf-8"))
        assert all("cartesiano" in x for x in v["viajes"]), (
            "viajes.json no marca los cartesianos: correr scripts/viajes_del_grafo.py")
        assert "levantamientos" in f, (
            "fibracion_del_grafo.json no guarda los pares: correr scripts/fibracion_del_grafo.py")
        marcados = {(x["origen"], x["destino"], x["soporte"])
                    for x in v["viajes"] if x["cartesiano"]}
        levantados = {tuple(p) for p in f["levantamientos"]}
        assert len(marcados) == v["cartesianos_en_la_cerrada"] == f["levantados"]
        assert marcados == levantados, (
            "viajes cartesianos que la fibración no levanta: %s · levantamientos "
            "sin viaje: %s" % (sorted(marcados - levantados), sorted(levantados - marcados)))
        # «ninguno dentro del ciclo» (README §6quater, la anatomía, el
        # diagnóstico, la Fig. 8): ninguno en un par mutuo, y todos desde las
        # áreas que quedan fuera de la componente fuertemente conexa
        assert f["levantados_en_mutuos"] == 0
        pb = raiz / "base_no_es_un_orden.json"
        if pb.exists():
            fuera = set(json.load(io.open(pb, encoding="utf-8"))["areas_fuera_de_la_componente"])
            origenes = {x["area_origen"] for x in v["viajes"] if x["cartesiano"]}
            assert origenes <= fuera, (
                "levantamientos desde dentro de la componente: %s" % sorted(origenes - fuera))
