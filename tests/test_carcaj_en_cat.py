# -*- coding: utf-8 -*-
"""El carcaj dentro de `Cat`: cada concepto, su comprensión; cada flecha, su funtor.

«Nuestro carcaj sí debería de ser un ETCC, y habría una traducción a Tipos
hacia Lean» (25-10-2026; desde el 31-10 y el 06-11 se dice «carcaj con
relaciones» para la sintaxis y «metacategoría» para su lectura en `Cat`, y
ETCC salió del vocabulario). La traducción de un concepto es el par (clase,
categoría) que Lean certifica como comprensión; la de una flecha «b requiere a»,
un funtor de la comprensión de b en la de a, de una de tres maneras: una
instancia sobre el mismo portador (1), un funtor que vive sobre `Type` (2) o un
funtor sin más (3).

Lo que fija la medición es el testigo de `F_no_es_funtor`: con una clase por
concepto sus cuatro flechas no se pueden realizar a la vez —lo demuestra Lean
en `Verdad/JerarquiaCategoria.lean`— y con una categoría por concepto sí
(`CategoryFoundations/CarcajEnCat.lean`). El censo tiene que decir lo mismo.
"""
import io
import json
import os
import re

import pytest

from nucleo.rutas import RAIZ, dato
from scripts import carcaj_en_cat as C

DATOS = dato("carcaj_en_cat.json")
CERTIFICADO = os.path.join(str(RAIZ), "MetamathProver", "Verdad", "CarcajEnCatCertificado.lean")
COMANDO = os.path.join(str(RAIZ), "MetamathProver", "Verdad", "Comprension.lean")

hay_datos = pytest.mark.skipif(not DATOS.exists(), reason="falta data/carcaj_en_cat.json")


def _arista(de, a, tipo, nombre, sobre):
    return {"de": de, "a": a, "tipo": tipo, "nombre": nombre, "sobre": sobre,
            "u_de": 1, "u_a": 1, "u_nombre": 1}


#: El trozo de Mathlib que separa el grupo aditivo de las unidades.
ARISTAS = [
    _arista("RingCat", "AddCommGrpCat", "f2", "RingCat.hasForgetToAddCommGrp", "f2"),
    _arista("AddCommGrpCat", "AddGrpCat", "f2", "a", "f2"),
    _arista("AddGrpCat", "GrpCat", "nombrado", "AddGrpCat.toGrp", "rfl"),
    _arista("RingCat", "SemiRingCat", "f2", "b", "f2"),
    _arista("SemiRingCat", "MonCat", "f2", "c", "f2"),
    _arista("MonCat", "GrpCat", "nombrado", "MonCat.units", "no"),
]


# ── las piezas, sin Lean ────────────────────────────────────────────────────
def test_el_camino_sobre_type_no_pasa_por_las_unidades():
    ady = C.adyacencia(ARISTAS)
    sobre = C.camino(ady, "MonCat", "GrpCat", 3, True)
    cualquiera = C.camino(ady, "MonCat", "GrpCat", 3, False)
    assert sobre is None and [a["nombre"] for a in cualquiera] == ["MonCat.units"]
    assert [a["nombre"] for a in C.camino(ady, "RingCat", "GrpCat", 3, True)] == [
        "RingCat.hasForgetToAddCommGrp", "a", "AddGrpCat.toGrp"]
    # con dos aristas como mucho, el grupo aditivo no llega
    assert C.camino(ady, "RingCat", "GrpCat", 2, True) is None


def test_la_cadena_vacia_es_la_identidad():
    t, h = C.cadena([], {"GrpCat": 1}, "GrpCat")
    assert t == "(𝟭 GrpCat.{0})" and h == "(Functor.id_comp (forget GrpCat.{0}))"


def test_la_prueba_de_una_cadena_compone_las_de_sus_aristas():
    c = C.camino(C.adyacencia(ARISTAS), "RingCat", "GrpCat", 3, True)
    t, h = C.cadena(c, {}, "RingCat")
    assert h.count("sobre_Type_comp") == len(c) - 1
    assert h.count("HasForget₂.forget_comp") == 2 and "Functor.ext" in h
    assert t.startswith("((forget₂ RingCat.{0} AddCommGrpCat.{0}")


def test_una_cadena_con_una_arista_sin_probar_no_trae_prueba():
    c = C.camino(C.adyacencia(ARISTAS), "MonCat", "GrpCat", 3, False)
    assert C.cadena(c, {}, "MonCat") == ("MonCat.units.{0}", None)


def test_fisher_da_los_valores_de_tabla():
    assert round(C.fisher(3, 1, 1, 3), 4) == 0.4857
    assert C.fisher(0, 0, 0, 0) == 1.0
    assert C.fisher(5, 5, 5, 5) == pytest.approx(1.0)


def test_la_clase_es_la_primera_que_se_cumple():
    ady = C.adyacencia(ARISTAS)
    T = {"ab": ["AddCommGroup"], "ring": ["Ring"], "grp": ["Group"], "mon": ["Monoid"],
         "solo": ["Foo"], "nada": []}
    P = {"ab": ["AddCommGrpCat"], "ring": ["RingCat"], "grp": ["GrpCat"], "mon": ["MonCat"],
         "solo": [], "nada": []}
    R = {C.k_inst("Ring", "AddCommGroup"): "si", C.k_inst("Ring", "Group"): "no",
         C.k_inst("Monoid", "Group"): "no", C.k_inst("Group", "Foo"): "no"}
    assert C.clasificar("ab", "ring", T, P, R, ady)["clase"] == "1"
    assert C.clasificar("grp", "ring", T, P, R, ady)["clase"] == "2"
    assert C.clasificar("grp", "mon", T, P, R, ady)["clase"] == "3"
    assert C.clasificar("solo", "grp", T, P, R, ady)["clase"] == "4"
    assert C.clasificar("nada", "nada", T, P, R, ady)["clase"] == "fuera"


def test_las_preguntas_de_comprension_son_las_del_comando_de_lean():
    """`afirma_comprension` y el censo tienen que preguntar lo mismo: si uno
    cambia y el otro no, el certificado diría una cosa y el JSON otra."""
    fuente = io.open(COMANDO, encoding="utf-8").read()
    bloque = fuente.split("def preguntasDeComprension", 1)[1].split("syntax", 1)[0]
    en_lean = [s.replace("{x}", "X").replace("{c}", "C")
               for s in re.findall(r's!"([^"]*)"', bloque)]
    en_python = list(C.preguntas_de_comprension("X", "C", 0).values())
    assert en_lean == en_python


# ── lo que midió ────────────────────────────────────────────────────────────
def _todo():
    return json.load(io.open(DATOS, encoding="utf-8"))


@hay_datos
def test_dice_sobre_que_grafo():
    assert _todo().get("grafo", {}).get("hash")


@hay_datos
def test_el_testigo_cuadra_con_las_dos_pruebas_de_lean():
    t = _todo()["testigo_de_F_no_es_funtor"]
    assert t["una_clase_por_concepto"] is None          # F_no_es_funtor
    assert t["con_categorias_se_realizan"] == 4          # CarcajEnCat.traduccion


@hay_datos
def test_los_conceptos_del_testigo_tienen_su_comprension():
    d = _todo()["detalle_conceptos"]
    for concepto, par in [("group-theory", ["GrpCat", "Group"]), ("ring-theory", ["RingCat", "Ring"]),
                          ("monoids", ["MonCat", "Monoid"]),
                          ("abelian-groups", ["AddCommGrpCat", "AddCommGroup"])]:
        assert par in d[concepto]["comprension"], concepto


@hay_datos
def test_un_anillo_es_un_grupo_abeliano_sobre_el_mismo_portador():
    f = next(f for f in _todo()["detalle_flechas"]
             if (f["a"], f["b"]) == ("abelian-groups", "ring-theory"))
    assert f["clase"] == "1" and ["Ring", "AddCommGroup"] in f["instancias"]


@hay_datos
def test_ninguna_flecha_de_clase_2_usa_una_arista_sin_probar():
    for f in _todo()["detalle_flechas"]:
        if f["clase"] == "2":
            assert f["sobre_type"]["sobre_type"], (f["a"], f["b"])


@hay_datos
def test_las_clases_suman_las_flechas_juzgadas():
    d = _todo()["flechas"]
    assert sum(d["por_clase"].values()) == d["con_ambos_extremos_denotados"]


def test_el_piloto_y_el_certificado_entran_en_la_compilacion():
    raiz = io.open(os.path.join(str(RAIZ), "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.CategoryFoundations.CarcajEnCat" in raiz
    assert "import MetamathProver.Verdad.CarcajEnCatCertificado" in raiz


@hay_datos
def test_el_certificado_es_del_mismo_grafo():
    huella = _todo()["grafo"]["hash"]
    assert huella in io.open(CERTIFICADO, encoding="utf-8").read()
