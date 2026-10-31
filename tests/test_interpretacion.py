"""
Guardia de la interpretacion del grafo.

El veredicto del autor sobre las 172 etiquetas es un dato editorial: si el
grafo cambia y la tabla no, o al reves, el desajuste tiene que saltar aqui y no
descubrirse tres pasos despues.
"""
import sys

import pytest

from nucleo.graph.interpretacion import (
    VEREDICTO, DUPLICADOS, MORFISMO_SIN_FIJAR, VERTICES,
    C, S, F, O, T, marca, vertices, aristas, recuento,
    forma_de, admite_colimite, FORMA_COPRODUCTO, FORMA_PUSHOUT,
    SIN_PUSHOUT, PUSHOUT_SI_DETERMINISTA, RESTRICCIONES,
    DEGRADADAS, FUSIONES, SUBCATEGORIA_PLENA, NOTA_FUSION,
    cambia_de_valor, resolver, vertices_tras_fusionar,
    APICE_FALTANTE, NO_SON_DOS_COCIENTES, DEGRADADAS_A_FLECHA,
    PATRONES_ESPURIOS, VECINO_VERDADERO, FUNCTORS_SOBRA,
    VERTICES_ANADIDOS, LAS_DEL_AUTOR, TANDA_CURACION, TANDA_CURACION_2,
    TANDA_CURACION_3,
    CALLAN_EN_EL_PROMPT, ofrece_nombres,
    RETIRADAS_DEL_GRAFO, DEL_VEREDICTO_48, RAMAS_DECLARADAS,
    A_LA_CAPA_DE_AREAS, nombres_de_trabajo, rol, RAMA,
)


@pytest.fixture(scope="module")
def grafo():
    sys.argv = ["x"]
    from nucleo.graph.category import SkillCategory
    from nucleo.pillars.math_domains import load_math_domains
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    g = SkillCategory(name="Interp")
    n._graph = g
    Nucleo._load_foundational_skills(n)
    load_math_domains(g)
    return g


class TestCobertura:

    def test_todo_nodo_interpretado_tiene_veredicto(self, grafo):
        """Los nodos CURADOS necesitan veredicto; los de cobertura, no.

        Al añadir los 44 conceptos generados desde la taxonomia de Mathlib esta
        guardia salto, y tenia razon: eran nodos sin veredicto. Pero la
        respuesta correcta no es inventarles uno. Un veredicto dice «un objeto
        de este nodo es un grupo y las flechas son homomorfismos», y de los
        generados nadie ha decidido eso: solo se sabe DONDE VIVEN en Mathlib.

        Asi que la guardia distingue. Sigue exigiendo veredicto a todo lo
        curado —que es lo que protegia— y exige a lo generado que este MARCADO,
        que es la otra mitad de la misma disciplina.
        """
        sin_interpretar = {
            sid for sid in grafo.skill_ids
            if ((grafo.get_skill(sid).metadata or {}).get("interpretado")
                is False)
        }
        faltan = sorted(set(grafo.skill_ids) - set(VEREDICTO) - sin_interpretar)
        assert not faltan, f"nodos curados sin veredicto: {faltan}"

    def test_los_nodos_de_cobertura_van_marcados(self, grafo):
        """Sin la marca serian indistinguibles de los interpretados.

        Y entonces `interpretacion.py` afirmaria sobre ellos lo que nadie ha
        decidido, que es exactamente lo que este fichero existe para impedir.
        """
        for sid in grafo.skill_ids:
            md = grafo.get_skill(sid).metadata or {}
            if md.get("origen") == "mathlib":
                assert md.get("interpretado") is False, (
                    f"{sid} viene de Mathlib y no esta marcado como "
                    f"no interpretado")
                assert md.get("modulo"), f"{sid} sin modulo de origen"
                assert sid not in VEREDICTO, (
                    f"{sid} es de cobertura y alguien le puso veredicto: o se "
                    f"interpreta de verdad y se quita la marca, o se retira el "
                    f"veredicto")

    def test_la_cobertura_no_entra_en_los_colimites(self, grafo):
        """Un colimite exige propiedad universal sobre objetos y flechas
        definidos. De los nodos de cobertura nadie ha dicho cuales son, asi que
        no pueden ser componente ni apice de nada.

        Es tambien lo que mantiene la maquinaria viable: con ellos dentro el
        grafo pasa de 173 a 217 nodos y de 855 a 1162 morfismos, y la suite
        paso de 35 s a mas de 600 s. Pero el motivo es el primero.
        """
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import congruencia_automatica
        from nucleo.mes.patterns import ColimitBuilder, PatternManager
        cobertura = {
            sid for sid in grafo.skill_ids
            if (grafo.get_skill(sid).metadata or {}).get("origen") == "mathlib"
        }
        assert cobertura, "no hay nodos de cobertura: esta guardia no prueba nada"
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        _cn, huecos = build_hierarchy_to_fixpoint(
            grafo, pm, cb, cong=congruencia_automatica(grafo))
        for col in cb.all_colimits:
            comps = set(getattr(col, "component_ids", ()) or ())
            assert not (comps & cobertura), (
                f"un nodo de cobertura entro en un colimite: {comps & cobertura}")
        for h in huecos:
            comps = set(getattr(h, "component_ids", ()) or ())
            assert not (comps & cobertura), (
                f"un nodo de cobertura entro en un hueco: {comps & cobertura}")

    def test_no_hay_veredictos_inventados(self, grafo):
        """Salvo los que el propio grafo obligo a añadir, y esos estan
        declarados aparte precisamente para que esta guardia siga sirviendo."""
        sobran = sorted(set(VEREDICTO) - set(grafo.skill_ids)
                        - VERTICES_ANADIDOS - DEGRADADAS_A_FLECHA
                        - set(RETIRADAS_DEL_GRAFO))
        assert not sobran, f"no estan en el grafo: {sobran}"

    def test_las_retiradas_siguen_en_la_tabla_y_no_en_el_grafo(self, grafo):
        """Retirar un nodo NO es borrar su veredicto.

        Las dos cosas se confundieron al aplicar las fusiones: se quitaron los
        nodos y, de paso, la etiqueta renombrada desapareciode la tabla. Eso
        movio el recuento publicado por el autor —74 C y 53 T— que otra
        guardia de este mismo fichero protege, y perdio la traza de por que
        esa etiqueta dejo de existir. El veredicto es un dato editorial: se
        anota la retirada, no se borra la fila.
        """
        for k, motivo in RETIRADAS_DEL_GRAFO.items():
            assert k in VEREDICTO, f"{k} se retiro del grafo Y de la tabla"
            assert k not in grafo.skill_ids, f"{k} sigue siendo nodo"
            assert motivo

    def test_los_tres_anadidos_ya_estan_en_el_grafo(self, grafo):
        """Los tres vertices que el grafo detecto que le faltaban ya estan
        puestos. Ninguno se invento: cada uno cerro un hueco que estaba
        marcado, y su nombre lo puso la matematica."""
        assert VERTICES_ANADIDOS <= set(grafo.skill_ids)

    def test_las_degradadas_a_flecha_ya_no_son_vertices(self, grafo):
        """`homology` y `cohomology` son funtores, y un funtor es una flecha.
        Siguen en el veredicto por trazabilidad, no en el grafo."""
        assert not (DEGRADADAS_A_FLECHA & set(grafo.skill_ids))
        for k in DEGRADADAS_A_FLECHA:
            assert marca(k) == F

    def test_el_recuento_cuadra_con_el_documento(self):
        """Las cifras del veredicto, tal como las publico el autor: sobre sus
        173, sin contar los dos vertices que el grafo obligo a añadir."""
        del_autor = {k: v for k, v in VEREDICTO.items()
                     if k not in VERTICES_ANADIDOS
                     and k not in TANDA_CURACION
                     and k not in TANDA_CURACION_2
                     and k not in TANDA_CURACION_3
                     and k not in DEL_VEREDICTO_48}
        assert len(del_autor) == LAS_DEL_AUTOR
        cuenta: dict = {}
        for v in del_autor.values():
            cuenta[v.marca] = cuenta.get(v.marca, 0) + 1
        assert cuenta == {C: 74, S: 14, F: 28, O: 4, T: 53}

    def test_88_vertices_28_aristas(self):
        """87 son los del autor; los añadidos y la tanda van aparte.

        Los TOTALES si se mueven con la tanda de curacion: 91 -> 105 vertices
        (8 marcas C y 6 S) y 28 -> 43 aristas (15 marcas F). Lo que NO se
        mueve, y es lo que esta guardia protege, es la cifra del autor.
        """
        assert len(set(vertices()) - VERTICES_ANADIDOS - TANDA_CURACION
                   - TANDA_CURACION_2 - TANDA_CURACION_3 - DEL_VEREDICTO_48) == 88
        # 109 -> 116 y 43 -> 47 con la tanda 2 (29-09-2026): 5 C, 2 S y 4 F;
        # 116 -> 120 con la tanda 3 (03-10-2026): 4 C
        assert len(vertices()) == 120
        assert len(aristas()) == 47
        # y el reparto de las tandas, para que no se cuele una marca cambiada
        for tanda, esperado in ((TANDA_CURACION, {C: 8, S: 6, F: 15, O: 2}),
                                (TANDA_CURACION_2, {C: 5, S: 2, F: 4}),
                                (TANDA_CURACION_3, {C: 4})):
            cuenta: dict = {}
            for k in tanda:
                cuenta[VEREDICTO[k].marca] = cuenta.get(VEREDICTO[k].marca, 0) + 1
            assert cuenta == esperado

    def test_los_que_callan_son_de_la_tanda_y_no_ofrecen_nombres(self):
        """Callan los seis conceptos de estructura de la tanda 2, que medidos
        no ganaban plaza en ningun banco. Tienen veredicto y nombres —sirven
        para la ficha y la explicabilidad— pero no gastan plaza."""
        assert CALLAN_EN_EL_PROMPT <= TANDA_CURACION_2 | TANDA_CURACION_3
        # 6 de la tanda 2 y la tanda 3 entera (03-10-2026)
        assert len(CALLAN_EN_EL_PROMPT) == 10
        assert TANDA_CURACION_3 <= CALLAN_EN_EL_PROMPT
        for k in CALLAN_EN_EL_PROMPT:
            assert not ofrece_nombres(k)
            assert nombres_de_trabajo(k), k
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        assert Nucleo._nombres_mathlib(n, sorted(CALLAN_EN_EL_PROMPT)) == {}


class TestCoherencia:

    def test_toda_marca_es_valida(self):
        assert {e.marca for e in VEREDICTO.values()} <= {C, S, F, O, T}

    def test_los_vertices_declaran_objetos_y_morfismos(self):
        """Un vertice sin morfismos declarados no sirve: la categoria son las
        flechas tanto como los objetos."""
        for k, e in VEREDICTO.items():
            if e.marca in VERTICES:
                assert e.objeto, f"{k} es vertice y no dice que es un objeto"

    def test_las_aristas_declaran_su_funtor(self):
        for k, e in VEREDICTO.items():
            if e.marca == F:
                assert e.morfismos, f"{k} es arista y no dice que funtor es"

    def test_los_duplicados_tienen_veredicto(self, grafo):
        for nombre, ids in DUPLICADOS:
            for i in ids:
                assert i in VEREDICTO, f"{i} en DUPLICADOS sin veredicto"
                if i in RETIRADAS_DEL_GRAFO:
                    continue      # ya fundida: sigue en la tabla, no en el grafo
                assert i in grafo.skill_ids, f"{i} no esta en el grafo"

    def test_las_marcas_dentro_de_un_grupo_pueden_diferir(self):
        """DUPLICADOS agrupa etiquetas que DENOTAN la misma categoria, no
        que compartan marca.

        `proof-theory` denota la categoria deductiva pero es T —nombra
        una rama—; `nat-trans` denota [C,D] pero es F —nombra la capa
        de flechas—. Confundir las dos relaciones fue un error de este
        test, no de la tabla.
        """
        grupos = {n: ids for n, ids in DUPLICADOS}
        assert marca("proof-theory") == T
        assert marca("fol-deduction") == C
        assert {"proof-theory", "fol-deduction"} <= set(
            grupos["categoria deductiva"])
        assert marca("nat-trans") == F
        assert marca("functors") == C

    def test_cuantos_vertices_redundantes_hay(self):
        """El hallazgo: hay grupos con MAS DE UN vertice legitimo.

        Un colimite sobre dos vertices que nombran la misma categoria sale
        degenerado. Esta cifra es la medida del problema, y el test existe para
        que no cambie en silencio.
        """
        redundantes = sum(
            max(0, sum(1 for i in ids if marca(i) in VERTICES) - 1)
            for _, ids in DUPLICADOS
        )
        assert redundantes == 8

    def test_las_de_morfismo_sin_fijar_son_vertices(self):
        for i in MORFISMO_SIN_FIJAR:
            assert marca(i) in VERTICES, (
                f"{i} no es vertice; no tiene sentido decir que le falta el morfismo"
            )


class TestHallazgos:
    """Las tres cosas que el veredicto descubrio y que conviene no perder."""

    def test_homotopy_type_theory_es_la_unica_imposible_por_fundamento(self):
        e = VEREDICTO["homotopy-type-theory"]
        assert e.lean is None
        assert "IMPOSIBLE en Lean 4" in e.nota

    def test_fol_deduction_no_es_tema(self):
        """Un sistema deductivo es una categoria (Lambek), y es el domicilio de
        las quince tacticas."""
        assert marca("fol-deduction") == C
        assert VEREDICTO["fol-deduction"].lean is None, "Mathlib no lo tiene"

    def test_las_tacticas_y_estrategias_estan_fuera(self, grafo):
        tacticas = [i for i in grafo.skill_ids
                    if i.startswith(("tactic-", "strategy-"))]
        assert len(tacticas) == 15
        assert all(marca(i) == T for i in tacticas)

    def test_homology_y_limits_son_aristas(self):
        """Eran los dos vertices del bloque 1 que resultaron ser funtores."""
        assert marca("homology") == F
        assert marca("limits") == F


class TestLasDosDecisiones:
    """
    Las dos elecciones de morfismos que el autor tomo, y su precio.

    Ninguna la podia tomar el codigo: cambian QUE colimites existen, no como
    se calculan.
    """

    def test_measure_theory_usa_nucleos(self):
        e = VEREDICTO["measure-theory"]
        assert "nucleo" in e.morfismos.lower()
        assert "MEDIBLE" in e.objeto, "el objeto ya no es un espacio de medida"

    def test_probability_es_subcategoria_ancha_de_measure(self):
        """Mismos objetos, nucleos de Markov contenidos en los nucleos."""
        assert "ancha" in VEREDICTO["probability-theory"].nota.lower()
        assert marca("probability-theory") == C
        assert marca("measure-theory") == C

    def test_homotopy_theory_es_la_localizacion(self):
        """Top[W^-1], no hTop. Lo imponen las aristas que ya salen del vertice.

        Todas —homology, cohomology, fundamental-group— invierten W, luego
        factorizan por la localizacion, que es el vertice inicial con esa
        propiedad.
        """
        e = VEREDICTO["homotopy-theory"]
        assert "RELATIVA" in e.objeto
        assert e.lean is None, "sin estructura de Quillen sobre Top en Mathlib"
        for arista in ("homology", "cohomology", "fundamental-group"):
            assert marca(arista) == F

    def test_solo_quedan_dos_sin_fijar(self):
        assert set(MORFISMO_SIN_FIJAR) == {"metric-spaces", "banach-spaces"}


class TestLaReglaDeLaForma:
    """La regla mira la FORMA del diagrama, no su contenido."""

    class _P:
        def __init__(self, links):
            self.index_morphisms = links

    def test_diagrama_discreto_es_coproducto(self):
        assert forma_de(self._P({})) == FORMA_COPRODUCTO

    def test_con_enlaces_distinguidos_es_pushout(self):
        assert forma_de(self._P({"d_0_1": ("0", "1")})) == FORMA_PUSHOUT

    def test_el_coproducto_existe_siempre(self):
        """Hom(coproducto, X) = producto de Hom(A_i, TX): sobrevive en nucleos."""
        for apex in ("homotopy-theory", "measure-theory", "cualquiera"):
            ok, _ = admite_colimite(self._P({}), apex)
            assert ok

    def test_el_pushout_no_existe_en_el_vertice_homotopico(self):
        """Ni hTop ni Top[W^-1] tienen pushouts.

        Y el resultado correcto no es «el colimite vale X» sino «este vertice
        no admite la operacion»: el colimite homotopico es otra operacion.
        """
        ok, motivo = admite_colimite(self._P({"d": ("0", "1")}), "homotopy-theory")
        assert ok is False
        assert "no admite la operacion" in motivo
        assert "homotopico" in motivo.lower()

    def test_el_pushout_en_medida_pide_flechas_deterministas(self):
        ok, motivo = admite_colimite(self._P({"d": ("0", "1")}), "measure-theory")
        assert ok is True
        assert "determinista" in motivo


class TestFormaDelGrafoReal:
    """Lo medido: las dos decisiones no invalidan nada de lo que ya habia."""

    @pytest.fixture(scope="class")
    def descomposiciones(self):
        sys.argv = ["x"]
        from nucleo.graph.category import SkillCategory
        from nucleo.pillars.math_domains import load_math_domains
        from nucleo.mes.patterns import PatternManager, ColimitBuilder
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import registrar_morfismos_certificados
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        g = SkillCategory(name="Forma")
        n._graph = g
        Nucleo._load_foundational_skills(n)
        load_math_domains(g)
        registrar_morfismos_certificados(g)
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        build_hierarchy_to_fixpoint(g, pm, cb)
        out = []
        for p in pm.all_patterns:
            col = cb.get_colimit_for_pattern(p.id)
            if col:
                out.append((p, col.skill_id))
        return out

    def test_casi_todas_son_coproducto(self, descomposiciones):
        """19 de 24 siguen siendo coproductos, y eso NO es neutral.

        Las cifras anteriores —29 de 31— median dos defectos a la vez:

          · la rama de descomposiciones alternativas recogia las PATAS del
            co-cono en vez de los enlaces entre componentes, asi que sus
            subpatrones salian discretos por un bug, no por su forma;
          · `find_colimit` solo pedia cota superior, asi que cuatro patrones
            de `homological-algebra-cat` registraban colimite sin que ninguna
            eleccion de flechas conmutara.

        Corregidos los dos, quedan 27 colimites de los que 3 tienen estructura.
        Que 24 sigan siendo discretos importa: el colimite de un diagrama
        discreto es un COPRODUCTO, y un coproducto de coproductos vuelve a ser
        un coproducto — se aplana sea la categoria delgada o no. O sea que
        salir de la delgadez es NECESARIO para el orden >= 2 pero no
        suficiente: hacen falta diagramas con enlaces.
        """
        formas = [forma_de(p) for p, _ in descomposiciones]
        # 22 -> 24 por DOS cambios de esta tanda: el cargador conecta las
        # dependencias en una segunda pasada y recupera
        # `measure-theory -> ergodic-theory`, que se perdia por el orden; y
        # `schemes` pasa a depender de `algebraic-geometry` en vez de
        # `projective-varieties`, que iba contra la convencion
        # general->especifico del grafo.
        #
        # 24 -> 30 (19+5 -> 21+9) por las dos flechas corregidas el
        # 28-09-2026: `homological-algebra-cat -> homological-algebra` hace de
        # homological-algebra un colimite (+4); `sheafed-space-complexes ->
        # arithmetic-geometry` le da a esta seis mas y le quita a
        # sheafed-space-complexes las cuatro suyas.
        #
        # 30 -> 32 (21+9 -> 23+9) por la tanda 2 (29-09-2026): dos coproductos
        # nuevos, `ordered-rings` = {partial-orders, ring-theory} y
        # `convexity` = {linear-algebra, ordered-rings}.
        # 32 -> 29 por la flecha de enseñanza restaurada (02-10-2026): en el
        # orden de estudio `homological-algebra` va ANTES que -cat, así que
        # pierde los cuatro pushouts que tenían a -cat de componente; y
        # arithmetic-geometry gana {algebraic-geometry, sheafed-space-complexes},
        # que dejan de ser comparables al anularse la dependencia contraria.
        # 29 -> 28 (23+6 -> 22+6) por las dos aristas que faltaban
        # (03-10-2026): con `abelian-groups -> ring-theory` hay 17 morfismos de
        # abelian-groups a graded-objects —los caminos por los anillos y la
        # homologia—, y el coproducto {abelian-groups, derived-category} pierde
        # su colimite.
        # 28 -> 32 (22+6 -> 25+7) por la tanda 3 (03-10-2026), y no se pierde
        # ninguna: son los diamantes de la jerarquia de Mathlib. `ring-theory`
        # gana {group-theory, semirings}, {abelian-groups, semirings} y el
        # pushout de los tres —`Ring` extiende `Semiring` y `AddCommGroup`—, y
        # `field-theory` gana {commutative-algebra, division-rings} —`Field`
        # extiende `CommRing` y `DivisionRing`—.
        # 32 -> 33 (25+7 -> 25+8) el 04-10-2026: declarado el diamante de los
        # cuerpos (`no_delgado.RELACIONES_DECLARADAS`), field-theory es
        # tambien el pushout de {commutative-algebra, ring-theory,
        # division-rings}. Es el unico colimite que necesita una relacion
        # declarada (test_no_delgado::POR_RELACION_DECLARADA).
        assert len(descomposiciones) == 33
        assert formas.count(FORMA_COPRODUCTO) == 25
        assert formas.count(FORMA_PUSHOUT) == 8

    def test_ninguna_pierde_su_colimite_por_las_decisiones(self, descomposiciones):
        """Las cuatro que tocan un vertice decidido son de forma coproducto,
        luego las dos elecciones no cuestan ningun colimite de los que habia."""
        decididos = SIN_PUSHOUT | PUSHOUT_SI_DETERMINISTA
        for p, apex in descomposiciones:
            if (set(p.component_ids) | {apex}) & decididos:
                ok, _ = admite_colimite(p, apex)
                assert ok, f"{sorted(p.component_ids)} -> {apex} deja de admitir"


class TestDegradaciones:
    """`limits` y `nat-trans` no se borran: se degradan."""

    def test_las_dos_estan_degradadas(self):
        assert set(DEGRADADAS) == {"limits", "nat-trans"}

    def test_ninguna_era_vertice(self):
        """Por eso degradarlas no baja el recuento de vertices."""
        for k in DEGRADADAS:
            assert marca(k) == F

    def test_cada_una_dice_que_hacer_con_sus_aristas(self):
        for k, d in DEGRADADAS.items():
            assert d["entrantes"] and d["salientes"], (
                f"{k}: hay que repartir las aristas incidentes por direccion"
            )

    def test_limits_nombra_la_operacion_del_propio_grafo(self):
        """La razon de fondo: no fallaba por estar mal poblado."""
        assert "confusion de nivel" in VEREDICTO["limits"].nota


class TestFusiones:

    def test_los_alias_resuelven_a_un_superviviente(self):
        for retirada, superviviente in FUSIONES.items():
            assert resolver(retirada) == resolver(superviviente)
            assert superviviente not in FUSIONES or resolver(superviviente) != retirada

    def test_ninguna_etiqueta_se_borra(self, grafo):
        """Las retiradas quedan como alias: si se borraran, las 172 dejarian
        de mapear sobre el grafo.

        `FUSIONES` son ocho y estuvieron declaradas sin aplicar:
        las ocho seguian siendo nodo vivo. El veredicto sobre las 48 aplica
        dos —`sequent-calculus` y `recursion-theory`— y esas ya NO son nodo.
        Lo que esta guardia protege no cambia: la fila sigue en la tabla, y
        `resolver()` sigue llevando la etiqueta vieja a la superviviente.
        """
        for retirada in FUSIONES:
            assert retirada in VEREDICTO
            if retirada in RETIRADAS_DEL_GRAFO:
                assert resolver(retirada) in grafo.skill_ids, (
                    "%s se aplico pero su superviviente no esta en el grafo"
                    % retirada)
                continue
            assert retirada in grafo.skill_ids

    def test_el_recuento_de_vertices(self):
        """87 -> 81. No 79 ni 76.

        De las once etiquetas que se retiran o degradan, CUATRO no eran
        vertices en el propio veredicto: proof-theory y recursion-theory son T,
        nat-trans y limits son F. Nunca estuvieron en los 87.
        """
        assert len(set(vertices()) - VERTICES_ANADIDOS - TANDA_CURACION
                   - TANDA_CURACION_2 - TANDA_CURACION_3 - DEL_VEREDICTO_48) == 88
        assert len(set(vertices_tras_fusionar()) - VERTICES_ANADIDOS
                   - TANDA_CURACION - TANDA_CURACION_2 - TANDA_CURACION_3
                   - DEL_VEREDICTO_48) == 82
        no_eran = [k for k in list(FUSIONES) + list(DEGRADADAS)
                   if marca(k) not in VERTICES]
        assert set(no_eran) == {"proof-theory", "recursion-theory",
                                "nat-trans", "limits"}


class TestNoFusionar:
    """La regla condicional, y por que se activo en dos de los tres grupos."""

    def test_las_dos_distinciones_se_respetan(self):
        assert set(SUBCATEGORIA_PLENA) == {"arithmetic-geometry", "number-fields"}

    def test_ninguna_subcategoria_plena_esta_fusionada(self):
        """Retirar la etiqueta y meter la inclusion arreglan igual el colimite;
        lo que no se puede es hacer las dos cosas."""
        for sub in SUBCATEGORIA_PLENA:
            assert sub not in FUSIONES

    def test_cada_una_declara_su_ambiente(self):
        for sub, (ambiente, porque) in SUBCATEGORIA_PLENA.items():
            assert marca(ambiente) in VERTICES
            assert porque


class TestElCocienteNoMueveNingunValor:
    """
    El aviso: una fusion es un cociente del diagrama indice, y el colimite del
    cociente no es el del original. Donde dos etiquetas fusionadas coexistian,
    lo que era un coproducto pasa a ser un coigualador.

    Aplicada la regla condicional, ninguna descomposicion queda en ese caso —
    que es precisamente para lo que sirve la regla.
    """

    @pytest.fixture(scope="class")
    def descomposiciones(self):
        sys.argv = ["x"]
        from nucleo.graph.category import SkillCategory
        from nucleo.pillars.math_domains import load_math_domains
        from nucleo.mes.patterns import PatternManager, ColimitBuilder
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import registrar_morfismos_certificados
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        g = SkillCategory(name="Cociente")
        n._graph = g
        Nucleo._load_foundational_skills(n)
        load_math_domains(g)
        registrar_morfismos_certificados(g)
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        build_hierarchy_to_fixpoint(g, pm, cb)
        return [(p, cb.get_colimit_for_pattern(p.id).skill_id)
                for p in pm.all_patterns if cb.get_colimit_for_pattern(p.id)]

    def test_ninguna_cambia_de_valor(self, descomposiciones):
        movidas = [(sorted(p.component_ids), ap, cambia_de_valor(p, ap))
                   for p, ap in descomposiciones if cambia_de_valor(p, ap)]
        assert movidas == [], (
            f"estas cambian de valor al fusionar y hay que recalcularlas: {movidas}"
        )

    def test_si_se_fusionara_arithmetic_geometry_si_cambiarian(self, descomposiciones):
        """Contraprueba: la regla no es decorativa.

        Con `arithmetic-geometry` fusionado en `algebraic-geometry`, siete
        descomposiciones tendrian el apice colapsado dentro de sus propias
        componentes. Eran tres; tres mas son de las que gano
        arithmetic-geometry al quedar debajo de sheafed-space-complexes
        (28-09-2026), y la septima, {algebraic-geometry,
        sheafed-space-complexes}, aparece el 02-10-2026 con el orden de
        estudio. Todas llevan algebraic-geometry.
        """
        colapsan = 0
        for p, ap in descomposiciones:
            nodos = set(p.component_ids) | {ap}
            if {"algebraic-geometry", "arithmetic-geometry"} <= nodos:
                colapsan += 1
        assert colapsan == 7


class TestElApiceQueFaltaba:
    """`homology` de apice: el grafo detecto un vertice que FALTA.

    El diagnostico no es el de `limits`. Alli habia un objeto donde debia haber
    una operacion y el patron estaba mal poblado. Aqui las componentes son
    legitimas, la forma es correcta y el co-cono esta bien formado; lo unico
    que falla es que el vertice de llegada se etiqueto con el nombre del
    invariante que ese vertice calcula, porque era la etiqueta mas cercana
    disponible entre las 172.
    """

    @pytest.fixture(scope="class")
    def grafo_patrones(self):
        sys.argv = ["x"]
        from nucleo.graph.category import SkillCategory
        from nucleo.pillars.math_domains import load_math_domains
        from nucleo.mes.patterns import PatternManager, ColimitBuilder
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import registrar_morfismos_certificados
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        g = SkillCategory(name="Apice")
        n._graph = g
        Nucleo._load_foundational_skills(n)
        load_math_domains(g)
        registrar_morfismos_certificados(g)
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        build_hierarchy_to_fixpoint(g, pm, cb)
        descs = [(p, cb.get_colimit_for_pattern(p.id).skill_id)
                 for p in pm.all_patterns if cb.get_colimit_for_pattern(p.id)]
        return g, descs

    # ── LO QUE ERA UNA LECTURA, Y AHORA ES EL GRAFO ─────────────────────

    def test_la_inclusion_de_los_aciclicos_ya_existe(self, grafo_patrones):
        """La arista que el pushout necesitaba y que NO estaba.

        El test estructural que decidia entre las dos lecturas —«¿emite
        `exact-sequences` alguna flecha, o solo recibe?»— lo pasaba: emitia
        tres. Pero ninguna de las tres era esta, y sin ella el cuadrado no era
        un cuadrado. Al grafo le faltaba un vertice Y una arista.
        """
        g, _ = grafo_patrones
        ms = [m for m in g.hom("exact-sequences", "homological-algebra")
              if m.metadata.get("construccion") == "inclusion-de-aciclicos"]
        assert len(ms) == 1, "la inclusion de los aciclicos falta o esta doble"

    def test_el_cuadrado_del_pushout_conmuta_por_declaracion(self, grafo_patrones):
        """Incluir un aciclico y luego localizar da lo mismo que colapsarlo a
        cero, porque eso es exactamente lo que hace invertir los
        cuasi-isomorfismos. No es conjetura: es la definicion.

        Y no es opcional: sin declararlo, `derived-category` es cota superior
        MINIMAL de su propio patron y aun asi no admite co-cono.
        """
        from nucleo.graph.no_delgado import (RELACIONES_DECLARADAS,
                                             congruencia_declarada,
                                             congruencia_automatica)
        g, _ = grafo_patrones
        assert any("pushout" in m.lower() for _a, _b, m in RELACIONES_DECLARADAS)
        assert (len(congruencia_declarada(g).relaciones)
                > len(congruencia_automatica(g).relaciones))

    def test_las_tres_patas_son_tres_construcciones_distintas(self, grafo_patrones):
        """Ninguna de las tres es la homologia: por eso la descomposicion deja
        de ser circular y pasa a ser un teorema."""
        g, _ = grafo_patrones
        esperadas = {
            "exact-sequences": "colapso",
            "homological-algebra": "localizacion",
            "algebraic-topology": "cadenas-singulares",
        }
        for origen, construccion in esperadas.items():
            ms = [m for m in g.hom(origen, "derived-category")
                  if m.metadata.get("construccion") == construccion]
            assert len(ms) == 1, f"falta la pata {construccion} desde {origen}"
        assert len(set(esperadas.values())) == 3

    def test_derived_category_es_el_colimite_del_patron_de_tres(self, grafo_patrones):
        _, descs = grafo_patrones
        conj = {frozenset(p.component_ids) for p, a in descs
                if a == "derived-category"}
        assert frozenset(APICE_FALTANTE["homology"]["componentes"]) in conj

    def test_homology_y_cohomology_son_las_dos_flechas_del_apice(self, grafo_patrones):
        """Son funtores entre categorias, luego flechas. Difieren en el signo
        de la graduacion, no en dominio ni codominio, asi que van con
        `construccion` para que la congruencia no las confunda: `Hom` tiene
        DOS elementos ahi, y eso es multiplicidad de verdad.
        """
        g, _ = grafo_patrones
        cs = {m.metadata.get("construccion")
              for m in g.hom("derived-category", "graded-objects")
              if m.metadata.get("construccion")}
        assert cs == {"H_*", "H^*"}

    def test_no_son_cuatro_niveles_de_cociente_sino_uno_y_sus_subconjuntos(
            self, grafo_patrones):
        """Se esperaba que las cuatro se distinguieran por el nivel al que
        toman el cociente (Ch -> K, K -> D) y colapsaran a dos. No: eran un
        patron de tres componentes mas sus subconjuntos.

        Tras poner la inclusion, `{exact-seq, hom-alg}` deja de aparecer: su
        supremo pasa a ser trivialmente `homological-algebra`, una componente.
        Eso no es una perdida, es la inclusion haciendo su trabajo.
        """
        _, descs = grafo_patrones
        conj = {frozenset(p.component_ids) for p, a in descs
                if a == "derived-category"}
        grande = frozenset(APICE_FALTANTE["homology"]["componentes"])
        assert grande in conj
        assert frozenset({"exact-sequences", "homological-algebra"}) not in conj
        assert all(c <= grande for c in conj)
        assert NO_SON_DOS_COCIENTES

    # ── LOS VERTICES AÑADIDOS ───────────────────────────────────────────────

    def test_el_apice_correcto_esta_en_la_tabla_y_es_categoria(self):
        assert marca("derived-category") == C
        assert marca("graded-objects") == C
        assert APICE_FALTANTE["homology"]["apice_correcto"] == "derived-category"
        assert APICE_FALTANTE["homology"]["codominio"] == "graded-objects"

    def test_homology_sigue_siendo_arista_pero_ahora_con_dominio(self):
        """Su sitio no cambia —arista, no vertice, como decia el veredicto—.
        Lo que cambia es que ahora tiene dominio propio: H_* : D(A) -> grAb.
        """
        assert marca("homology") == F
        assert "D(A)" in VEREDICTO["homology"].morfismos
        assert "derived-category" in VEREDICTO["homology"].nota

    def test_las_tres_patas_son_distintas_y_ninguna_es_la_homologia(self):
        """Ahi esta el nudo: con apice `grAb` la descomposicion seria circular
        —las patas serian la propia homologia—; con el cociente, las tres patas
        son la inclusion, el colapso y las cadenas singulares.
        """
        patas = APICE_FALTANTE["homology"]["patas"]
        assert set(patas) == set(APICE_FALTANTE["homology"]["componentes"])
        assert "homolog" not in patas["algebraic-topology"].lower()
        assert "cadenas singulares" in patas["algebraic-topology"]

    def test_el_apice_no_es_ninguna_de_sus_componentes(self):
        """`homological-algebra` es componente: no puede ser tambien el vertice
        de llegada. El apice tiene que ser un vertice nuevo.
        """
        apice = APICE_FALTANTE["homology"]["apice_correcto"]
        assert apice not in APICE_FALTANTE["homology"]["componentes"]

    def test_cohomology_no_aparece_de_apice(self, grafo_patrones):
        """Valdria lo mismo sin cambiar nada —mismo cociente, misma arista,
        distinto signo en la graduacion— pero hoy no hace falta.
        """
        _, descs = grafo_patrones
        assert not [p for p, ap in descs if ap == "cohomology"]


class TestElApiceDeLosHaces:
    """`sheafed-space-complexes`: FUE «el primer objeto de orden 3 del sistema».

    Lo era como colimite de {arithmetic-geometry, homological-algebra,
    point-set-topology}, y heredaba el 3 de `arithmetic-geometry`, de orden 2.

    RETIRADO EL 28-09-2026. La pata `arithmetic-geometry -> sheafed-space-
    complexes` estaba al reves para la lectura con la que el sistema USA las
    dependencias —como prerrequisitos: `_find_relevant_context` las pasa al
    prompt como `prerequisites`— y para Mathlib: `Scheme` extiende
    `SheafedSpace`, asi que para escribir un esquema hace falta el espacio con
    haz, y no al reves. Con la flecha corregida el vertice deja de ser
    colimite de nada y el orden maximo del grafo es 2.

    Ese subgrafo se habia escrito con otra lectura —la flecha como
    construccion covariante: de un esquema se obtiene un espacio con haz—, en
    la que la pata original SI era coherente. Se eligio la de prerrequisitos
    para todo el grafo; lo que se pierde se queda escrito aqui.
    """

    @pytest.fixture(scope="class")
    def sistema(self):
        sys.argv = ["x"]
        from nucleo.graph.category import SkillCategory
        from nucleo.pillars.math_domains import load_math_domains
        from nucleo.mes.patterns import PatternManager, ColimitBuilder
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import (registrar_morfismos_certificados,
                                             congruencia_automatica)
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        g = SkillCategory(name="Haces")
        n._graph = g
        Nucleo._load_foundational_skills(n)
        load_math_domains(g)
        registrar_morfismos_certificados(g)
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        cong = congruencia_automatica(g)
        build_hierarchy_to_fixpoint(g, pm, cb, cong=cong)
        return g, pm, cb, cong

    def test_el_orden_tres_vuelve_por_la_jerarquia_no_por_los_haces(self, sistema):
        """«Si vuelve a haber uno, es otra flecha: mirar cual antes de
        publicarlo.» Volvio con la tanda 3 (03-10-2026), y se miro:

        `ring-theory` pasa a ser colimite de {group-theory, semirings} y de
        {abelian-groups, semirings} —`Ring` extiende `Semiring` y
        `AddCommGroup` en Mathlib—, asi que sube a orden 1; `ordered-rings`,
        colimite de {partial-orders, ring-theory}, a 2; y `convexity`, colimite
        de {linear-algebra, ordered-rings}, a 3. No es una flecha al reves como
        la de los haces: cada paso es una flecha de la jerarquia algebraica.
        En el orden de Lean pasa lo mismo, con `convex-optimization` arriba.
        """
        from nucleo.graph.complexity import orden_irreducible
        g, _pm, cb, _c = sistema
        o = orden_irreducible(g, cb)
        assert o.get("sheafed-space-complexes", 0) < 3
        assert max(o.values()) == 3
        assert [k for k, v in o.items() if v == 3] == ["convexity"]
        assert (o["ring-theory"], o["ordered-rings"]) == (1, 2)

    def test_ya_no_es_colimite_de_las_tres_componentes(self, sistema):
        _g, pm, cb, _c = sistema
        conj = {frozenset(pm.get_pattern(c.pattern_id).component_ids)
                for c in cb.all_colimits
                if c.skill_id == "sheafed-space-complexes" and c.pattern_id}
        assert frozenset({"arithmetic-geometry", "homological-algebra",
                          "point-set-topology"}) not in conj

    def test_arithmetic_geometry_cuelga_ahora_de_el(self, sistema):
        """La flecha, del lado correcto: el esquema va DESPUES del espacio con
        haz. Y `arithmetic-geometry` ya no es de orden 2 irreducible: admite
        una descomposicion de objetos de base, {algebraic-number-theory,
        sheafed-space-complexes}."""
        from nucleo.graph.complexity import orden_irreducible
        g, pm, cb, _c = sistema
        dep = {(m.source_id, m.target_id) for m in g.morphisms
               if m.morphism_type.name == "DEPENDENCY"}
        assert ("sheafed-space-complexes", "arithmetic-geometry") in dep
        assert ("arithmetic-geometry", "sheafed-space-complexes") not in dep
        assert orden_irreducible(g, cb)["arithmetic-geometry"] == 1
        conj = {frozenset(pm.get_pattern(c.pattern_id).component_ids)
                for c in cb.all_colimits
                if c.skill_id == "arithmetic-geometry" and c.pattern_id}
        assert frozenset({"algebraic-number-theory",
                          "sheafed-space-complexes"}) in conj

    def test_functors_sobra_en_el_patron(self, sistema):
        """La cuarta pata seria la hacificacion y solo existe instanciando
        `functors` como prehaces. Sin eso sus unicos caminos al apice son
        COMPUESTOS y pasan por sus propias co-componentes: eso no es una pata,
        es la enfermedad del vertice de segundo nivel.
        """
        from nucleo.graph.no_delgado import caminos
        g, _pm, _cb, _c = sistema
        apice, _motivo = FUNCTORS_SOBRA
        cs = caminos(g, "functors", apice, 4)
        assert cs, "si no hay ningun camino, este test ya no dice nada"
        assert all(len(c) > 1 for c in cs), (
            "existe un camino DIRECTO functors -> apice: alguien añadio la "
            "hacificacion y hay que instanciar `functors` como prehaces"
        )
        for c in cs:
            intermedios = {g.get_morphism(m).target_id for m in c[:-1]}
            assert intermedios & {"algebraic-geometry", "homological-algebra"}

    def test_los_dos_espurios_se_retiran_con_su_motivo(self):
        assert len(PATRONES_ESPURIOS) == 2
        combi = ("algebraic-combinatorics", "group-theory", "module-theory")
        assert "NO ES UNA CATEGORIA" in PATRONES_ESPURIOS[combi]
        otro = ("algebraic-geometry", "functors", "homological-algebra",
                "limits", "operator-theory")
        assert "pata forzada no es una pata" in PATRONES_ESPURIOS[otro]

    def test_el_espurio_tiene_un_vecino_que_si_se_pega(self, sistema):
        """Sustituyendo la etiqueta T por el vertice que si nombra objetos, el
        apice existe y ya tenia etiqueta: `representation-theory`."""
        _g, pm, cb, _c = sistema
        combi = ("algebraic-combinatorics", "group-theory", "module-theory")
        v = VECINO_VERDADERO[combi]
        assert v["sustituir"] == ("algebraic-combinatorics", "group-actions")
        assert marca("algebraic-combinatorics") == T   # no es categoria
        assert marca("group-actions") == C             # si lo es
        conj = {frozenset(pm.get_pattern(c.pattern_id).component_ids)
                for c in cb.all_colimits
                if c.skill_id == v["apice"] and c.pattern_id}
        assert frozenset({"group-actions", "group-theory",
                          "module-theory"}) in conj

    def test_el_vecino_declara_sus_tres_patas(self):
        combi = ("algebraic-combinatorics", "group-theory", "module-theory")
        patas = VECINO_VERDADERO[combi]["patas"]
        assert set(patas) == {"group-actions", "group-theory", "module-theory"}
        assert "linearization" in patas["group-actions"]
        assert "grupo trivial" in patas["module-theory"]


class TestElPdfNoSeDesfasa:
    """La guardia contra el patrón que ya pasó dos veces en este proyecto.

    `LAS_172_ETIQUETAS.pdf` y `LO_QUE_HAY_QUE_DECIDIR.pdf` se escribieron a
    mano, el sistema creció, y quedaron mintiendo con toda confianza. El
    reemplazo se genera desde `interpretacion.py`, que es la única fuente de
    verdad, así que no puede divergir — pero solo mientras nadie lo edite a
    mano ni resucite los viejos.
    """

    def test_el_generador_existe_y_lee_de_la_tabla(self):
        import pathlib
        raiz = pathlib.Path(__file__).resolve().parent.parent
        gen = raiz / "scripts" / "generar_pdf_interpretacion.py"
        assert gen.exists()
        fuente = gen.read_text(encoding="utf-8")
        assert "from nucleo.graph.interpretacion import" in fuente, (
            "el generador dejó de leer de la tabla: puede desfasarse otra vez"
        )
        for nombre in ("VEREDICTO", "VERTICES_ANADIDOS", "DEGRADADAS_A_FLECHA",
                       "FUSIONES", "PATRONES_ESPURIOS"):
            assert nombre in fuente, f"el PDF ya no reporta {nombre}"

    def test_los_pdf_superados_no_vuelven(self):
        """Si alguien los regenera, vuelven a contradecir a la tabla."""
        import pathlib
        docs = pathlib.Path(__file__).resolve().parent.parent / "docs"
        for viejo in ("LAS_172_ETIQUETAS.pdf", "LO_QUE_HAY_QUE_DECIDIR.pdf"):
            assert not (docs / viejo).exists(), (
                f"{viejo} volvió: lo superó INTERPRETACION_DEL_GRAFO.pdf, que "
                "se genera desde la tabla en vez de escribirse a mano"
            )

    def test_los_generadores_viejos_estan_marcados(self):
        import pathlib
        scripts = pathlib.Path(__file__).resolve().parent.parent / "scripts"
        for viejo in ("generar_pdf_etiquetas.py", "generar_pdf_decisiones.py"):
            fuente = (scripts / viejo).read_text(encoding="utf-8")
            assert "SUPERADO por" in fuente, (
                f"{viejo} no dice que está superado: alguien lo va a correr"
            )


class TestSoloLosObjetosSonComponentes:
    """Un patrón es un funtor `P : I → K`: sus componentes son OBJETOS de K.

    Casi la mitad de las etiquetas del grafo no lo son —26 funtores, 4 objetos
    dentro de una categoría, 53 nombres de tema— y el detector las admitía
    igual. Un diagrama que las incluya es un error de tipo, y los «huecos» que
    producía no eran conceptos que faltaran: eran patrones que no debieron
    existir.
    """

    @pytest.fixture(scope="class")
    def sistema(self):
        sys.argv = ["x"]
        from nucleo.graph.category import SkillCategory
        from nucleo.pillars.math_domains import load_math_domains
        from nucleo.mes.patterns import PatternManager, ColimitBuilder
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.no_delgado import (registrar_morfismos_certificados,
                                             congruencia_declarada)
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)
        g = SkillCategory(name="Obj")
        n._graph = g
        Nucleo._load_foundational_skills(n)
        load_math_domains(g)
        registrar_morfismos_certificados(g)
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        cong = congruencia_declarada(g)
        _cn, gaps = build_hierarchy_to_fixpoint(g, pm, cb, cong=cong)
        return g, pm, cb, gaps

    def test_ninguna_componente_es_funtor_objeto_ni_tema(self, sistema):
        _g, pm, _cb, _gaps = sistema
        for p in pm.all_patterns:
            for c in p.component_ids:
                e = VEREDICTO.get(c)
                if e is None:
                    continue          # una ligadura que insertó el sistema: legítima
                assert e.marca in VERTICES, (
                    f"«{c}» es {e.marca} y aparece como componente de "
                    f"{sorted(p.component_ids)}: es un error de tipo"
                )

    def test_ningun_apice_es_funtor_objeto_ni_tema(self, sistema):
        _g, pm, cb, _gaps = sistema
        for col in cb.all_colimits:
            e = VEREDICTO.get(col.skill_id)
            if e is None:
                continue
            assert e.marca in VERTICES, (
                f"«{col.skill_id}» es {e.marca} y figura como colímite"
            )

    def test_lo_que_no_esta_en_el_veredicto_se_conserva(self):
        """Los objetos que inserta la complexificación son legítimos y no
        figuran en la tabla: el filtro no puede tragárselos."""
        import inspect
        from nucleo.graph import complexity
        fuente = inspect.getsource(complexity._detect_convergence_patterns)
        assert "e is None or e.marca in _VTX" in fuente, (
            "el filtro dejó de conservar lo que no está en el veredicto"
        )

    def test_solo_queda_un_hueco_y_es_el_espurio(self, sistema):
        """El estado limpio: todo hueco está cerrado o adjudicado.

        El único que sobrevive es el que el veredicto declaró espurio — dos de
        sus cuatro patas no son canónicas, y «una pata forzada no es una pata».

        Los huecos previos al paso K→K′ son 4 desde el 03-10-2026: el cuarto,
        {abelian-groups, derived-category}, lo abre `abelian-groups ->
        ring-theory`, que le quita a graded-objects su papel de colímite.

        Fueron 5 con la tanda 3 (03-10-2026): {commutative-algebra,
        ring-theory, division-rings} lo abrió el segundo camino de ring-theory
        a field-theory, por division-rings. Lean demuestra que ese cuadrado
        conmuta —el anillo de un cuerpo es el mismo vía `CommRing` y vía
        `DivisionRing`, por `rfl`, en `Verdad/JerarquiaCategoria.lean`—, y el
        04-10-2026 el usuario decidió declararlo en
        `no_delgado.RELACIONES_DECLARADAS`. Vuelven a ser 4.
        """
        _g, _pm, _cb, gaps = sistema
        assert len(gaps) == 4, "cambió el recuento de huecos previos al paso K→K′"
        assert not any(set(gp.component_ids) == {"commutative-algebra", "ring-theory",
                                                 "division-rings"} for gp in gaps), (
            "el diamante de los cuerpos está declarado y su hueco sigue abierto")
        espurio = {"algebraic-geometry", "functors", "homological-algebra",
                   "operator-theory"}
        assert any(set(gp.component_ids) == espurio for gp in gaps)
        assert any(espurio <= set(k) for k in PATRONES_ESPURIOS), (
            "el hueco que queda ya no coincide con ningún patrón espurio "
            "declarado: hay que volver a mirarlo"
        )


# ═══════════════════════════════════════════════════════════════════════════
# EL ENVOLTORIO CATEGORICO NO PUEDE VOLVER A COLARSE COMO IMPORT
#
# `Etiqueta.lean` dice que ES el nodo: para group-theory, la categoria GrpCat.
# Es correcto. Pero el mismo campo se estaba usando para decidir que modulo
# importa Lean, y ahi es un desastre: `Algebra.Category.Grp.Basic` vive arriba
# del DAG de imports de Mathlib, asi que ante «demuestra que un grupo de orden
# primo es ciclico» el sistema ofrecia la categoria de todos los grupos en vez
# de `Subgroup` y `MonoidHom`.
#
# Medido contra el DAG real (scripts/funtor_dag_mathlib.py): eran 10 de 76
# skills, y explicaban 7 de las 13 dependencias que salian invertidas. Con
# `teoria` puesto: confirmadas 56.2 % -> 78.1 %, invertidas 17.8 % -> 8.2 %.
# ═══════════════════════════════════════════════════════════════════════════

#: Las diez que divergen: su identidad categorica NO sirve para importar.
_CON_TEORIA = frozenset({
    "abelian-groups", "algebraic-topology", "cat-basics", "commutative-algebra",
    "compactness", "group-theory", "linear-algebra", "measure-theory",
    "point-set-topology", "ring-theory",
})


def test_las_diez_divergentes_conservan_su_teoria():
    """Si alguien vacia `teoria`, el import vuelve al envoltorio en silencio."""
    from nucleo.graph.interpretacion import VEREDICTO
    sin = sorted(k for k in _CON_TEORIA if not (VEREDICTO[k].teoria or "").strip())
    assert not sin, "perdieron el campo `teoria`: %s" % ", ".join(sin)


def test_nombres_de_trabajo_prefiere_la_teoria():
    from nucleo.graph.interpretacion import VEREDICTO, nombres_de_trabajo
    # curación del 29-10-2026: el orden de un elemento y los cíclicos
    assert nombres_de_trabajo("group-theory") == "Group, orderOf, IsCyclic, Subgroup, MonoidHom"
    assert VEREDICTO["group-theory"].lean == "GrpCat"      # la identidad, intacta
    # sin divergencia, cae a `lean`
    assert nombres_de_trabajo("schemes") == VEREDICTO["schemes"].lean


def test_ninguna_teoria_nombra_un_envoltorio_categorico():
    """`GrpCat`, `TopCat`, `CommRingCat`… no son teoria, son la categoria."""
    from nucleo.graph.interpretacion import VEREDICTO
    malos = []
    for k, e in VEREDICTO.items():
        for pieza in (e.teoria or "").replace("+", ",").split(","):
            n = pieza.strip()
            if n.endswith("Cat") or n.endswith("CatMax") or ".Category." in n:
                malos.append("%s: %s" % (k, n))
    assert not malos, "teoria apuntando al envoltorio: %s" % "; ".join(malos)


def test_el_mapa_de_modulos_no_importa_tacticas():
    """`Continuous` se declara de paso en Tactic.FunProp; no es donde vive."""
    import io
    import json
    import os
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "data", "mathlib_modulos.json")
    if not os.path.exists(ruta):
        return
    d = json.load(io.open(ruta, encoding="utf-8"))["por_skill"]
    malos = ["%s: %s" % (k, m) for k, v in d.items() for m in v
             if ".Tactic." in m]
    assert not malos, "modulos de tacticas en el mapa: %s" % "; ".join(malos)




def _raiz():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_la_marca_F_declara_su_ambiente_y_no_se_dice_absoluta():
    """La marca `F` NO puede documentarse como «arista, no vertice» a secas.

    Eso es falso y esta demostrado que lo es: las flechas de `C` son
    exactamente los objetos de `Arrow C`, y los funtores son los objetos de
    `C => D`. Lo unico que `F` afirma con verdad es algo sobre ESTE grafo, y
    por tanto el docstring tiene que nombrar el ambiente.

    Si alguien vuelve a escribir la version absoluta, este test lo para.
    """
    import io
    import os
    ruta = os.path.join(_raiz(), "nucleo", "graph", "interpretacion.py")
    doc = io.open(ruta, encoding="utf-8").read().split('"""')[1]

    # LA FILA DE LA TABLA, no el docstring entero. El texto SI cita la version
    # absoluta, pero para refutarla; lo que no puede volver es que la TABLA la
    # enuncie.
    fila = [l for l in doc.splitlines() if l.strip().startswith("F   ")]
    assert len(fila) == 1, "no se encuentra la fila de la marca F en la tabla"
    assert "ambiente" in fila[0].lower(), (
        "la fila de `F` no declara el ambiente: %r" % fila[0].strip())
    assert "no vertice" not in fila[0].lower(), (
        "la tabla vuelve a enunciar la marca F como principio absoluto")

    # y la prueba que la refuta, citada
    plano = " ".join(doc.lower().split())
    for exigido in ("arrow c", "flechascomoobjetos.lean"):
        assert exigido in plano, "el docstring no cita %r" % exigido


def test_la_prueba_en_lean_de_que_F_es_relativa_existe_y_no_tiene_sorry():
    """El docstring apunta a un archivo Lean. Si no esta, o si se apoya en un
    `sorry`, la afirmacion de arriba no esta respaldada por nada.
    """
    import io
    import os
    ruta = os.path.join(_raiz(), "MetamathProver", "CategoryFoundations",
                        "FlechasComoObjetos.lean")
    assert os.path.exists(ruta), "falta la prueba que el docstring invoca"
    src = io.open(ruta, encoding="utf-8").read()

    # `sorry` dentro de codigo, no dentro de comentarios ni de docstrings
    cuerpo = []
    dentro = False
    for linea in src.splitlines():
        if "/-" in linea:
            dentro = True
        if dentro:
            if "-/" in linea:
                dentro = False
            continue
        cuerpo.append(linea.split("--")[0])
    assert "sorry" not in "\n".join(cuerpo), "la prueba usa sorry"

    # y prueba las dos mitades: flechas como objetos, funtores como objetos
    assert "Arrow C" in src and "NatTrans" in src
    assert "Comma" in src, "falta la generalizacion a categoria coma"


def test_quien_da_nombre_al_prompt_tiene_que_dar_modulo():
    """LA ASIMETRIA QUE ROMPIA CONSULTAS, y que este test impide que vuelva.

    `nombres_de_trabajo` no mira la marca: las 28 etiquetas `F` inyectan su
    nombre en el prompt igual que las demas. El mapa de modulos SI la miraba, y
    les negaba el fichero donde vive ese nombre. Resultado: el sistema ofrecia
    `TensorProduct` al modelo y luego no tenia como importarlo.

    Era un error de tipo. La marca contesta «¿objeto o flecha DE ESTE GRAFO?»;
    el mapa contesta «¿en que fichero se declara este nombre?». La segunda no
    depende de la primera —ver `FlechasComoObjetos.lean`, donde las flechas de
    `C` resultan ser los objetos de `Arrow C`.

    Al quitar el filtro, las etiquetas que dan nombre sin dar modulo caen de 40
    a 8, y ninguna de las 8 es por la marca.
    """
    import io
    import json
    import os
    from nucleo.graph.interpretacion import VEREDICTO, nombres_de_trabajo
    ruta = os.path.join(_raiz(), "data", "mathlib_modulos.json")
    if not os.path.exists(ruta):
        return
    por_skill = json.load(io.open(ruta, encoding="utf-8"))["por_skill"]

    huecos = [k for k in VEREDICTO
              if nombres_de_trabajo(k) and k not in por_skill]

    # NINGUN hueco puede deberse a la marca. Eran 8, y con el mapa al dia
    # (04-10-2026) quedan 2: `brownian-motion` y `cardinal-arithmetic`, cuyos
    # nombres no tienen modulo en esta Mathlib. El mapa llevaba sin rehacerse
    # desde antes de la tanda 2: `exponential-logarithm` ofrecia `Real.exp` y
    # `trigonometric-functions` `Real.sin` sin su modulo, y los cuatro
    # conceptos de la tanda 3 no estaban. EL TOPE ES EL RECUENTO, no un margen:
    # un concepto nuevo que de nombre sin modulo tiene que fallar aqui, o el
    # mapa se vuelve a quedar atras sin que nadie lo vea.
    por_marca = {}
    for k in huecos:
        por_marca.setdefault(VEREDICTO[k].marca, []).append(k)
    assert len(huecos) <= 2, (
        "%d etiquetas dan nombre al prompt y no dan modulo (son 2). "
        "¿Hay que rehacer el mapa (python -m scripts.mapa_modulos_mathlib), o "
        "volvio el filtro por marca? %s" % (len(huecos), por_marca))

    # y en concreto: el grueso de las `F` tiene modulo
    efes = [k for k, e in VEREDICTO.items() if e.marca == F]
    sin = [k for k in efes if k not in por_skill]
    assert len(sin) <= 3, (
        "%d de las %d etiquetas `F` no tienen modulo: %s"
        % (len(sin), len(efes), sin))


def test_el_mapa_de_modulos_no_filtra_por_la_marca():
    """El filtro se quito por escrito; que nadie lo reponga sin leer el porque.

    Es mas barato que el test de arriba —no necesita el json regenerado— y
    dice exactamente que linea no debe volver.
    """
    import io
    import os
    ruta = os.path.join(_raiz(), "scripts", "mapa_modulos_mathlib.py")
    src = io.open(ruta, encoding="utf-8").read()
    codigo = "\n".join(l.split("#")[0] for l in src.splitlines())
    assert "marca not in VERTICES" not in codigo, (
        "el mapa de modulos vuelve a filtrar por la marca: la marca dice si "
        "algo es objeto del grafo, no en que fichero de Mathlib vive")


class TestElRolDeRama:
    """La columna que faltaba, y la regla que la hace auditable.

    `CURACION_INTERNA` saco 36 conceptos marcados `T` —«ni objetos ni
    flechas», es decir FUERA— que sin embargo eran nodos con hijos y palabras
    clave. La hoja pregunto si hacia falta una sexta marca, `R`. El veredicto
    dice que no: si `R` entra en la columna de `marca`, se pierde el veredicto
    `T` —que es lo unico que impide que estos nodos tomen nombre manana— y la
    auditoria que produjo la hoja deja de poder ejecutarse, porque ya no habria
    contradiccion que detectar.

    Asi que el rol va en campo aparte y la marca se queda intacta. Estos tests
    son la contrapartida: si el rol es una columna de verdad, tiene reglas
    propias que se pueden comprobar.
    """

    def test_un_nodo_rama_no_toma_nombre_nunca(self):
        """LA REGLA, tal cual la escribio el veredicto.

        «El objeto que encuentre el indice nunca entra en el nodo-rama. Si es
        C, S u O, es un hijo nuevo; si es F, es evidencia.»

        Es lo que permite que una rama conserve su `T` sin contradecirse: no
        promete ser un objeto porque no ofrece ninguno. El dia que una rama
        tome nombre, la contradiccion vuelve — y este test la caza antes.
        """
        con_voz = sorted(k for k in RAMAS_DECLARADAS
                         if (nombres_de_trabajo(k) or "").strip())
        assert not con_voz, (
            "estos nodos-rama ofrecen nombres al prompt, y una rama no puede: "
            "o el objeto es un hijo nuevo, o es evidencia — %s" % con_voz)

    def test_toda_rama_declarada_sigue_marcada_T(self):
        """El rol no sustituye a la marca, la acompaña."""
        for k in RAMAS_DECLARADAS:
            assert k in VEREDICTO, f"{k} es rama y no tiene veredicto"
            assert marca(k) == T, (
                f"{k} es rama pero su marca es {marca(k)}: el rol es una "
                "columna aparte, no un reemplazo de la marca")

    def test_el_rol_no_se_pisa_con_la_capa_de_areas(self):
        """`zfc-axioms` y `lean-kernel` no son ramas: son raices, y su sitio
        es la capa de areas. Son decisiones distintas y excluyentes."""
        assert not (RAMAS_DECLARADAS & A_LA_CAPA_DE_AREAS)
        for k in A_LA_CAPA_DE_AREAS:
            assert rol(k) is None

    def test_rol_solo_dice_rama_o_nada(self):
        for k in VEREDICTO:
            assert rol(k) in (None, RAMA)
