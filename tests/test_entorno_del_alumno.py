# -*- coding: utf-8 -*-
"""El entorno de un teorema, como lo ve el alumno (`scripts/entorno_del_alumno.py`).

La página `docs/entorno_del_alumno.html` le enseña a quien pregunta dónde vive
su teorema y dónde se buscó y se demostró. Aquí se vigila que diga lo que el
sistema calcula y nada más: que la página lleve los datos que se generaron y no
otros, que cada ejemplo traiga sus cuatro estaciones, que las pruebas sigan
compilando, y que cuando el grafo calla, se diga.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "entorno_del_alumno.json")
PAGINA = os.path.join(RAIZ, "docs", "entorno_del_alumno.html")


@pytest.fixture(scope="module")
def datos():
    if not os.path.exists(SALIDA):
        pytest.skip("faltan los datos; correr python -m scripts.entorno_del_alumno --pagina")
    return json.load(io.open(SALIDA, encoding="utf-8"))


def test_la_pagina_lleva_los_datos_generados(datos):
    """La página no se edita a mano para cambiar una cifra: se regenera. Si los
    datos incrustados no son los del fichero, alguien tocó uno de los dos. Lo
    mismo las dos cifras del mapa —objetos del grafo, teoremas y lemas del
    índice de Mathlib—, que se escriben desde los datos: una puesta a mano se
    quedaría vieja sin que nadie lo viera."""
    from nucleo.lean.nombres import BANCO
    t = io.open(PAGINA, encoding="utf-8").read()
    m = re.search(r'<script id="datos-entorno" type="application/json">(.*?)</script>', t, re.S)
    assert m, "la página perdió su bloque de datos"
    assert json.loads(m.group(1).replace("<\\/", "</")) == datos
    with io.open(BANCO, encoding="utf-8") as f:
        assert datos["lemas_de_mathlib"] == sum(1 for linea in f if linea.strip())
    for ident, esperado in (("n-nodos", datos["grafo"]["nodos"]),
                            ("n-lemas", datos["lemas_de_mathlib"])):
        m = re.search(r'<span id="%s">([^<]*)</span>' % ident, t)
        assert m, "el mapa perdió la cifra %s" % ident
        assert int(re.sub(r"\D", "", m.group(1))) == esperado, ident


def test_cada_ejemplo_trae_sus_cuatro_estaciones(datos):
    assert len(datos["ejemplos"]) >= 6
    for e in datos["ejemplos"]:
        assert e["consulta"] and e["origen"]
        assert "ingles" in e["entendido"] and "activados" in e["entendido"]
        assert "nombres" in e["ofrecido"] and "modulos" in e["ofrecido"]
        assert e["frontera"]["enunciado"].startswith("theorem"), e["clave"]
        assert e["prueba"]["veredicto"] in ("verificado", "refutado"), (
            "%s ya no compila: la página enseñaría una prueba que Lean rechaza" % e["clave"])


def test_cuando_el_grafo_calla_se_dice(datos):
    """Un panel que oculta sus huecos enseña un sistema que no existe."""
    for e in datos["ejemplos"]:
        if not e["entendido"]["activados"]:
            assert e["entorno"] is None
            assert any("calla" in n for n in e["notas"]), e["clave"]


def test_el_entorno_es_el_del_grafo(datos):
    """Cada concepto del camino de estudio y de los prerrequisitos existe en el
    grafo, y el camino empieza en un fundamento y acaba en el foco."""
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    ids = set(g.skill_ids)
    nivel0 = {s.id for s in g.skills if getattr(s, "level", None) == 0}
    for e in datos["ejemplos"]:
        ent = e["entorno"]
        if not ent:
            continue
        camino = [x["id"] for x in ent["camino_de_estudio"]]
        assert set(camino) <= ids
        assert camino[-1] == ent["foco"]["id"]
        assert camino[0] in nivel0, (e["clave"], camino)
        assert len(ent["saltos"]) == len(camino) - 1
        for p in ent["previos"]:
            assert p["de"] in ids


def test_los_datos_son_del_grafo_de_hoy(datos):
    from nucleo.graph.huella import desajuste, huella_viva
    assert not desajuste(datos["grafo"], huella_viva()), "entorno_del_alumno.json es de otro grafo"
