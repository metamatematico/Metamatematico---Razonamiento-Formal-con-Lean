# -*- coding: utf-8 -*-
"""El piloto de las dos categorías: la jerarquía algebraica de Mathlib y la nuestra.

`scripts/jerarquia_de_mathlib.py` calcula sobre lo que vuelca
`MetamathProver/Verdad/Jerarquia.lean`. Aquí se fija la máquina con preórdenes
pequeños y, si existe la medición, lo que dijo.
"""
import io
import json
import os

import pytest

from scripts.jerarquia_de_mathlib import Preorden, clasificar, como_grafo, multiplicidad
from nucleo.graph import multiplicidad_declarada as md

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "jerarquia_mathlib.json")


def _rombo():
    """a, b debajo de x por dos lados, y c, d que también lo generan."""
    objetos = ["a", "b", "c", "d", "x"]
    menores = {("a", "x"), ("b", "x"), ("c", "x"), ("d", "x")}
    return Preorden(objetos, menores)


class TestElPreorden:
    def test_el_supremo_es_la_menor_cota(self):
        P = _rombo()
        assert P.sup(("a", "b")) == "x"
        assert P.sup(("a",)) == "a"

    def test_sin_menor_cota_no_hay_supremo(self):
        P = Preorden(["a", "b", "x", "y"], {("a", "x"), ("b", "x"), ("a", "y"), ("b", "y")})
        assert P.sup(("a", "b")) is None

    def test_la_clausura_se_completa_y_se_cuenta(self):
        P = Preorden(["a", "b", "c"], {("a", "b"), ("b", "c")})
        assert P.le("a", "c") and P.faltaban == [("a", "c")]

    def test_las_equivalentes_son_un_objeto(self):
        P = Preorden(["a", "b", "c"], {("a", "b"), ("b", "a"), ("a", "c"), ("b", "c")})
        assert P.equivalentes == [("a", "b")] and P.objetos == ["a", "c"]

    def test_irreducible_es_no_ser_supremo_de_lo_de_abajo(self):
        P = _rombo()
        assert P.irreducible("a") and not P.irreducible("x")
        # una cadena: lo de debajo de y tiene supremo z, no y
        Q = Preorden(["z", "y"], {("z", "y")})
        assert Q.irreducible("y")


class TestLaMultiplicidad:
    def test_caras_sin_cluster_en_ningun_sentido(self):
        """x = a ∨ b = c ∨ d, y ninguna componente de una cara llega a la otra."""
        P = _rombo()
        K = md.CategoriaDeFirmas(como_grafo(P, "rombo"))
        m = multiplicidad(P, K)
        assert ("a", "b") in m["x"]["caras"] and ("c", "d") in m["x"]["caras"]
        assert (("a", "b"), ("c", "d")) in m["x"]["fuertes"]

    def test_si_una_cara_refina_a_la_otra_hay_cluster(self):
        """a ≤ c y b ≤ d: de {a, b} a {c, d} hay cluster (`cluster_discreto_iff`)."""
        objetos = ["a", "b", "c", "d", "x"]
        menores = {("a", "c"), ("b", "d"), ("c", "x"), ("d", "x"), ("a", "x"), ("b", "x")}
        P = Preorden(objetos, menores)
        K = md.CategoriaDeFirmas(como_grafo(P, "refina"))
        D = lambda c: md.Descomposicion("x", "cara", c, ())
        assert md.hay_cluster(K, D(("a", "b")), D(("c", "d")))
        assert not md.hay_cluster(K, D(("c", "d")), D(("a", "b")))


class TestElFuntor:
    def test_los_cuatro_veredictos(self):
        P = Preorden(["m", "g", "r"], {("m", "g"), ("m", "r")})
        assert clasificar(P, ["m"], ["g"]) == "conserva"
        assert clasificar(P, ["g"], ["m"]) == "al revés"
        assert clasificar(P, ["g"], ["r"]) == "no se ve"
        assert clasificar(P, ["g", "m"], ["m"]) == "colapsa"


@pytest.fixture(scope="module")
def medicion():
    if not os.path.exists(SALIDA):
        pytest.skip("falta la medición; correr python -m scripts.jerarquia_de_mathlib")
    return json.load(io.open(SALIDA, encoding="utf-8"))


class TestLoQueDijoLean:
    def test_la_jerarquia_es_delgada_y_no_hay_emergencia(self, medicion):
        """Todos los diamantes conmutan: es un preorden, y por
        `Complexificacion.lean` §8 iterar supremos no sube el orden. Si un día
        Mathlib rompe un diamante, la conclusión sobre la emergencia deja de
        valer y este test lo dice antes que nadie."""
        L = medicion["lean"]
        assert L["errores"] == 0
        assert L["diamantes"] > 0 and L["no_conmutan"] == 0 and L["delgada"]
        assert L["aplanado_falla"] == []

    def test_field_tiene_dos_caras_que_no_se_tocan(self, medicion):
        """El ejemplo que se cuenta: Field = CommRing ∨ DivisionRing = Ring ∨
        Semifield, sin cluster entre ellas en ningún sentido."""
        L = medicion["lean"]
        caras = [tuple(c) for c in L["caras"]["Field"]]
        assert ("CommRing", "DivisionRing") in caras and ("Ring", "Semifield") in caras
        objetos = sorted({x for p in L["cubrimientos_lista"] for x in p})
        P = Preorden(objetos, {tuple(p) for p in L["cubrimientos_lista"]})
        llega = lambda S, T: all(any(P.le(s, t) for t in T) for s in S)
        assert not llega(("CommRing", "DivisionRing"), ("Ring", "Semifield"))
        assert not llega(("Ring", "Semifield"), ("CommRing", "DivisionRing"))
        assert L["caras_declaradas"]["Field"] == ["CommRing", "DivisionRing"]

    def test_las_construcciones_no_son_inclusiones_de_clases(self, medicion):
        """Las cuatro de `ring-theory -> field-theory` —el anillo subyacente, el
        de matrices, el trivial y la genérica— caen en la única relación
        Ring ⇒ Field: la denotación no es fiel donde la curada no es delgada.

        Y desde la tanda 3 (03-10-2026) pasa lo mismo con las cuatro de
        `group-theory -> ring-theory` —unidades, grupo aditivo, grupo trivial y
        la genérica—. Antes la jerarquía no las veía: group-theory solo denotaba
        `Group`, que no está debajo de `Ring`. Con las anclas denota también
        `AddGroup`, que sí lo está, y las cuatro se conservan en una sola
        relación."""
        F = medicion["funtor"]
        for par in (("group-theory", "ring-theory"), ("ring-theory", "field-theory")):
            paralelas = [f for f in F["flechas"] if (f["de"], f["a"]) == par]
            assert len(paralelas) >= 2 and {f["veredicto"] for f in paralelas} == {"conserva"}, par
            assert len({f["construccion"] for f in paralelas}) == len(paralelas), par
