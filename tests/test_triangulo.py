# -*- coding: utf-8 -*-
"""El triángulo: el carcaj, su transcripción a Lean y Mathlib
(`scripts/triangulo_en_lean.py`).

Del carcaj vivo salen dos caminos hacia Mathlib: el directo, que nombra cada
flecha y la manda a Lean, y el que pasa por la transcripción
(`Verdad/LasDosCategorias.lean`). La pregunta del 03-10-2026 fue si conmutan.
Lo decide Lean (`#triangulo`, en `Verdad/Relaciones.lean`); aquí se vigila que
la respuesta sea del grafo de hoy y que siga siendo «sí».
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "triangulo.json")
LEAN = os.path.join(RAIZ, "MetamathProver", "Verdad", "Triangulo.lean")


@pytest.fixture(scope="module")
def informe():
    if not os.path.exists(SALIDA):
        pytest.skip("falta la medición; correr python -m scripts.triangulo_en_lean")
    return json.load(io.open(SALIDA, encoding="utf-8"))


def test_conmuta_en_los_dos_ordenes(informe):
    assert informe["compila"] is True
    assert informe["conmuta"] == {"Lean": True, "Estudio": True}


def test_es_del_grafo_de_hoy(informe):
    from nucleo.graph.huella import desajuste, huella_viva
    viva = huella_viva()
    assert not desajuste(informe["grafo"], viva), "triangulo.json es de otro grafo"
    assert "huella %s" % viva["hash"] in io.open(LEAN, encoding="utf-8").read(400)


def test_lo_que_queda_fuera_es_solo_la_regla_del_orden(informe):
    """En el orden de Lean no falta ninguna flecha; en el de estudio, solo las
    dependencias que una flecha de estudio anula, cada una con su motivo, y
    esas siguen en el orden de Lean."""
    o = informe["ordenes"]
    assert o["Lean"]["fuera"] == []
    assert o["Lean"]["flechas_transcripcion"] == o["Lean"]["juzgadas_directo"]
    fuera = o["Estudio"]["fuera"]
    assert all("la anula la flecha de estudio" in motivo for _a, _b, motivo in fuera)
    assert o["Estudio"]["flechas_transcripcion"] + len(fuera) == o["Estudio"]["juzgadas_directo"]


def test_lean_lo_vuelve_a_decidir_en_cada_compilacion():
    raiz = io.open(os.path.join(RAIZ, "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.Verdad.Triangulo" in raiz
    t = io.open(LEAN, encoding="utf-8").read()
    assert len(re.findall(r"(?m)^#triangulo ", t)) == 2
    rel = io.open(os.path.join(RAIZ, "MetamathProver", "Verdad", "Relaciones.lean"),
                  encoding="utf-8").read()
    # falla si no conmuta: no basta con anotar, cada caso es un error
    for frase in ("está en la transcripción y el camino directo no la juzgó",
                  "por la transcripción y «{v}» por el camino directo",
                  "la juzgó el camino directo y no está en la transcripción"):
        assert frase in rel, frase
