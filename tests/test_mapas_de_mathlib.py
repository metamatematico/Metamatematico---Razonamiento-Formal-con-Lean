# -*- coding: utf-8 -*-
"""Los mapas curados de Mathlib, al lado del carcaj.

«Quiero pensar que no estamos siendo redundantes al hacer el carcaj en vez de
ocupar el grafo que Mathlib ya tiene» (el usuario, 23-10-2026). Para nombrar,
si lo eramos: Mathlib trae en `docs/*.yaml` mapas tema -> declaracion que
nombran como el carcaj a igual volumen y aciertan en enunciados distintos
(`scripts/mapas_de_mathlib_contra_el_carcaj.py`). Y tenian el nombre que le
falto al sistema en las consultas que fallaron.
"""
import io
import json

import pytest

from nucleo.lean import mapas
from nucleo.rutas import dato

pytestmark = pytest.mark.skipif(not mapas.disponible(),
                                reason="falta data/mapas_de_mathlib.json")


def _nombres(temas):
    return {d["nombre"] for _t, ds in temas for d in ds}


def test_el_punto_fijo_lleva_a_banach():
    """El carcaj no ofrecia nada ante «el teorema del punto fijo»."""
    temas = mapas.temas_para("Prove the fixed point theorem", 2)
    assert "ContractingWith.exists_fixedPoint" in _nombres(temas)


def test_la_interpolacion_de_lagrange_no_es_el_teorema_de_grupos():
    """El carcaj ofrecia `Subgroup`: confundia a Lagrange de subgrupos con la
    interpolacion."""
    temas = mapas.temas_para("Proves the interpolation theorem of Lagrange", 2)
    assert "Lagrange.interpolate" in _nombres(temas)


def test_cada_nombre_trae_su_tipo_y_su_modulo():
    assert mapas.tipo_de("ContractingWith.exists_fixedPoint") == "theorem"
    assert mapas.modulo_de("ContractingWith.exists_fixedPoint") == \
        "Mathlib.Topology.MetricSpace.Contracting"


def test_los_teoremas_tienen_nombre_en_espanol():
    assert mapas.titulo_en_ingles("teorema chino del resto") == "Chinese remainder theorem"
    assert mapas.titulo_en_ingles("Teorema del punto fijo de Banach") == \
        "Banach fixed-point theorem"


def test_un_alias_comun_no_se_toma_por_un_teorema():
    """Wikidata da alias como «congruente a», que casaria con cualquier «x es
    congruente a 3 modulo 5»."""
    patron, _ = mapas.teoremas_en_espanol()
    assert patron.search("x es congruente a 3 modulo 5") is None
    assert patron.search("Demuestra el teorema chino del resto")


def test_el_traductor_protege_el_nombre_y_lo_devuelve_en_ingles():
    """«Demuestra el teorema chino del resto» salia «Shows the Chinese theorem of
    the rest». Se comprueba la proteccion, que no necesita el modelo."""
    from nucleo.graph.traductor import proteger, restaurar
    protegido, piezas = proteger("Demuestra el teorema chino del resto")
    assert "Chinese remainder theorem" in piezas
    assert "resto" not in protegido
    assert "Chinese remainder theorem" in restaurar(protegido, piezas)


def test_el_nucleo_trae_el_modulo_y_la_clase_de_los_nombres_de_los_mapas():
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    ctx = {"mathlib_verificado": {
        "Mathlib · Banach fixed-point theorem": "ContractingWith.exists_fixedPoint"}}
    assert "Mathlib.Topology.MetricSpace.Contracting" in Nucleo._modulos_de_los_nombres(n, ctx)
    assert Nucleo._con_su_clase(n, "ContractingWith.exists_fixedPoint") == \
        "ContractingWith.exists_fixedPoint (theorem)"


def test_el_decisor_la_gobierna_y_el_nucleo_la_lee():
    import inspect
    from nucleo.core import Nucleo
    from nucleo.decisor import CAPACIDADES, leer_veredicto
    cap = next(c for c in CAPACIDADES if c.nombre == "mapas_de_mathlib_en_el_prompt")
    v = leer_veredicto(cap)
    assert v.gana, v.motivo
    assert '"mapas_de_mathlib_en_el_prompt" in _corre' in inspect.getsource(Nucleo._math_via_lean)


def test_el_contador_conoce_el_precio_de_haiku_5_5():
    """Sin su clave, `claude-haiku-5-5` contaba $0 y un tope de gasto no paraba
    nunca; `claude-opus-5-5` se cobraba como `claude-opus-5`."""
    from nucleo.llm.contador import precio_de
    assert precio_de("claude-haiku-5-5") == (0.10, 0.50)
    assert precio_de("claude-opus-5-5") == (4.0, 20.0)


def test_la_campana_en_lean_no_la_quita():
    """La regla se escribio antes de medir: la capacidad se quita si con mapas
    verifican MENOS con p < 0,05. Si una campaña nueva lo dijera, esto falla
    hasta que se quite del decisor."""
    p = dato("mapas_en_la_verificacion.json")
    if not p.exists():
        pytest.skip("falta data/mapas_en_la_verificacion.json")
    d = json.load(io.open(p, encoding="utf-8"))
    assert d["decision"] == "se queda", d
    assert not (d["rompe"] > d["rescata"] and d["p_signos"] < 0.05)


def test_la_medicion_sostiene_lo_que_se_dice():
    """A igual volumen los mapas no pierden contra el carcaj, y juntos cubren
    mas sin quitar en ningun enunciado."""
    p = dato("mapas_de_mathlib_contra_el_carcaj.json")
    if not p.exists():
        pytest.skip("falta data/mapas_de_mathlib_contra_el_carcaj.json")
    d = json.load(io.open(p, encoding="utf-8"))
    r, c = d["resultados"]["proofnet_en"], d["comparaciones"]["proofnet_en"]
    assert c["mapas_mismo_volumen_contra_carcaj"]["p_signos"] > 0.05
    assert r["carcaj+mapas"]["cobertura"] > r["carcaj"]["cobertura"]
    assert c["carcaj+mapas_contra_carcaj"]["acierta_menos"] == 0
