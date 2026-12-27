# -*- coding: utf-8 -*-
"""Lo que se publica sobre los lazos del carcaj caduca solo si el código cambia.

`data/lazos_del_carcaj_2026-11-10.json` dice qué escribe el sistema tras el
veredicto de Lean y quién lo lee. Son afirmaciones sobre el código, y el código
cambia: si alguien cablea la memoria, guarda la táctica que cerró o hace que la
opinión de la persona llegue a otro sitio, lo publicado pasa a ser falso sin que
ninguna cifra se mueva. Este test vuelve a leer el código y falla en ese
momento, que es cuando hay que volver a correr la medición y rehacer el texto.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHERO = os.path.join(RAIZ, "data", "lazos_del_carcaj_2026-11-10.json")


@pytest.fixture(scope="module")
def guardado():
    if not os.path.exists(FICHERO):
        pytest.skip("falta la medición: python -m scripts.lazos_del_carcaj")
    return json.load(io.open(FICHERO, encoding="utf-8"))


@pytest.fixture(scope="module")
def vivo():
    from scripts.lazos_del_carcaj import vuelta
    return vuelta()


def test_la_vuelta_publicada_es_la_del_codigo(guardado, vivo):
    """Las líneas se mueven; lo que no puede cambiar en silencio es el veredicto."""
    for clave in ("C1_memoria_de_experiencias", "C2_tactica_aprendida",
                  "C3_opinion_de_la_persona", "C5_medicion_decisor", "C6_lo_que_lean_uso"):
        assert guardado["parte_c"][clave]["veredicto"] == vivo[clave]["veredicto"], clave
    assert (guardado["parte_c"]["C4_escrituras_en_el_grafo_tras_el_veredicto"]
            == vivo["C4_escrituras_en_el_grafo_tras_el_veredicto"])


def test_la_memoria_sigue_sin_lector(vivo):
    c1 = vivo["C1_memoria_de_experiencias"]
    assert c1["se_escribe_en"], "si ya no se escribe, la medición describe otro sistema"
    assert not c1["se_guarda_en_disco_desde"] and not c1["la_lee_el_camino_servido_desde"], (
        "la memoria ya tiene lector o se guarda: volver a correr"
        " scripts.lazos_del_carcaj y rehacer la sección de los lazos")


def test_la_opinion_de_la_persona_se_guarda_y_se_lee(vivo):
    """27-12-2026: sustituye al 👍/👎, que cambiaba un registro que nadie leía."""
    c3 = vivo["C3_opinion_de_la_persona"]
    assert c3["se_guarda_en_disco"] and c3["la_lee_el_camino_servido_desde"]


def test_lo_que_lean_uso_vuelve_al_alumno_y_a_ningun_modelo(vivo):
    """10-11-2026: la vuelta que sí existe es la del alumno —lo que se le enseña
    del grafo sale de lo que Lean dice que usó—, y la traza tiene un lector, el
    informe de curación. Lo que NO existe es la vuelta a los modelos: si alguien
    hace que el camino servido lea la traza, eso es la memoria por concepto, y
    entra por el decisor con su medida, no en silencio."""
    c6 = vivo["C6_lo_que_lean_uso"]
    assert c6["se_decodifica_en_el_camino_servido"] and c6["se_apunta_en_la_traza"]
    assert c6["la_traza_la_lee"], "una traza sin lector es la memoria que nadie leía"
    assert not c6["la_lee_el_camino_servido_desde"], (
        "el camino servido ya lee la traza: es una capacidad nueva, va al catálogo"
        " del decisor con su nulo, y hay que rehacer la sección de los lazos")


def test_la_tactica_aprendida_ya_no_esta(vivo):
    """Apuntaba la táctica por defecto del área como si hubiera cerrado la prueba.
    Quien la reponga tiene que apuntar la que cerró, y medirla antes."""
    import json
    from pathlib import Path
    assert vivo["C2_tactica_aprendida"]["en_el_camino_servido"] == []
    registro = json.loads((Path(__file__).resolve().parent.parent / "data"
                           / "descartado.json").read_text(encoding="utf-8"))
    assert any(c["nombre"] == "tactica_aprendida" for c in registro["capacidades"])


def test_el_contexto_del_grafo_lo_gobierna_el_decisor():
    """Lo que el grafo pone en el prompt de sistema tiene nombre en el catálogo
    y pasa por `_corre`: ninguna llamada de `_math_via_lean` se lo salta."""
    from nucleo.core import _TODAS_LAS_GOBERNADAS
    from nucleo.decisor import CAPACIDADES, Contexto, decidir
    from scripts.lazos_del_carcaj import _fuente, _funcion
    nombre = "contexto_del_grafo_en_el_sistema"
    assert nombre in _TODAS_LAS_GOBERNADAS
    core = _fuente("nucleo/core.py")
    via = _funcion(core, "_math_via_lean")
    # desde el 27-12-2026, los pasos 1 a 3 son una función aparte que se repite
    uno = _funcion(core, "_un_intento")
    assert '"%s" in _corre' % nombre in via
    for f in (via, uno):
        assert "generate(" in f and "context=_ctx_modelo" in f
        assert re.findall(r"generate\([^)]*context=context\b", f) == [], (
            "una llamada al modelo vuelve a llevar el contexto del grafo sin pasar"
            " por el decisor")
    assert (via + uno).count("context=_ctx_modelo") >= 3
    # la vía corta va sin grafo a propósito: es la otra mitad de la apuesta
    assert "None if corta else _ctx_modelo" in via and "lean_system, _ctx_modelo" in uno
    cap = next(c for c in CAPACIDADES if c.nombre == nombre)
    assert cap.evidencia is None and cap.sin_evidencia_porque
    # corre porque es gratis y corría ya; quitarlo es cosa de una medición
    assert cap in decidir(Contexto(consulta="q", es_matematica=True)).activas


def test_el_modelo_recibe_el_contexto_tal_como_dice_el_catalogo():
    """El dict entero va al prompt de sistema: es lo que la medición afirma."""
    from nucleo.llm.client import LLMClient
    texto = LLMClient._format_context(None, {
        "relevant_skills": ["group-theory"], "prerequisites": ["monoids"],
        "suggested_tactics": ["tactic-simp"], "task": "lean_formalization"})
    for trozo in ("relevant_skills: group-theory", "prerequisites: monoids",
                  "suggested_tactics: tactic-simp"):
        assert trozo in texto


def test_la_rama_sin_grafo_quita_el_carcaj_y_lo_devuelve():
    from nucleo import decisor
    from scripts.campana_de_grabacion import _apagar

    class Cascada:
        _graph = "g"

    class N:
        _solver_cascade = Cascada()

        def _find_relevant_context(self, *a, **k):
            return {"relevant_skills": ["x"], "mathlib_verificado": {"x": "X"}}

    n, original = N(), decisor.decidir
    volver = _apagar(n, "sin-grafo")
    try:
        assert "mathlib_verificado" not in n._find_relevant_context()
        plan = decisor.decidir(decisor.Contexto(consulta="q", es_matematica=True))
        assert "contexto_del_grafo_en_el_sistema" not in [c.nombre for c in plan.activas]
        assert "contexto_del_grafo_en_el_sistema" in [c.nombre for c in plan.apagadas]
        assert n._solver_cascade._graph is None
    finally:
        volver()
    assert decisor.decidir is original
    assert n._solver_cascade._graph == "g"
    assert "mathlib_verificado" in n._find_relevant_context()


def test_la_medicion_lleva_la_huella_del_grafo(guardado):
    from nucleo.graph.huella import desajuste
    assert not desajuste(guardado.get("grafo")), (
        "el grafo cambió desde la medición: volver a correr scripts.lazos_del_carcaj")
