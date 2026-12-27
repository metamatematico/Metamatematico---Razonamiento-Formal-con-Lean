# -*- coding: utf-8 -*-
"""Los botones de una respuesta del chat, pulsándolos.

Hasta el 27-12-2026 la respuesta recién dada se pintaba dentro de `if prompt`: al
pulsar 👍 o 👎 la página se ejecutaba otra vez sin `prompt`, el botón ya no estaba y
el clic se perdía. Y con un error de saldo o de clave se guardaba en el historial una
entrada sin `q` ni `a`, y la página entera caía al repintarla."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent


def _pagina():
    import streamlit as st
    from nucleo.utils import chat_app
    from nucleo import arranque_de_la_app as arranque

    class _N:
        def opinar(self, i, vale):
            st.session_state["dicho"] = (i, vale)
            return st.session_state.get("se_guarda", True)

    arranque._get_nucleo = lambda: _N()
    chat_app.boton_pdf = lambda **kw: None
    n = len(st.session_state.history)
    for k, item in enumerate(reversed(st.session_state.history)):
        chat_app.pinta_respuesta(item, k, ultima=k == n - 1)


RESPUESTA = {"ts": "10:00", "q": "¿es irracional?", "prompt": "la consulta entera", "a": "Sí.",
             "model": "m", "t": 1.0, "vstatus": "verificado", "id_prueba": "abc", "opinion": None}


def _abre(*items, **estado):
    at = AppTest.from_function(_pagina)
    at.session_state["history"] = [dict(i) for i in items]
    for k, v in estado.items():
        at.session_state[k] = v
    return at.run()


def _boton(at, texto):
    return next(b for b in at.button if b.label == texto)


@pytest.fixture(autouse=True)
def _restaura():
    from nucleo import arranque_de_la_app as arranque
    from nucleo.utils import chat_app
    a, b = arranque._get_nucleo, chat_app.boton_pdf
    yield
    arranque._get_nucleo, chat_app.boton_pdf = a, b


def test_decir_que_si_se_guarda_y_se_ve():
    at = _abre(RESPUESTA)
    _boton(at, "Sí").click().run()
    assert not at.exception and at.session_state["dicho"] == ("abc", True)
    assert not at.button and any("responde a tu pregunta" in c.value for c in at.caption)


def test_decir_que_no_ofrece_volver_a_intentarlo_con_la_consulta_entera():
    at = _abre(RESPUESTA)
    _boton(at, "No").click().run()
    assert at.session_state["dicho"] == ("abc", False)
    _boton(at, "Volver a intentarlo").click().run()
    assert at.session_state["_pending_query"] == "la consulta entera"
    assert at.session_state["_pending_query_display"] == "¿es irracional?"
    assert len(at.session_state["history"]) == 1, "la respuesta que no valía no se borra"


def test_si_no_se_pudo_guardar_se_dice():
    at = _abre(RESPUESTA, se_guarda=False)
    _boton(at, "Sí").click().run()
    assert any("No se pudo guardar" in c.value for c in at.caption)


def test_sin_prueba_guardada_no_se_pregunta():
    assert not _abre({**RESPUESTA, "id_prueba": ""}).button


def test_un_fallo_se_pinta_y_se_puede_reintentar():
    fallo = {"ts": "10:01", "q": "otra", "prompt": "otra", "a": "**Saldo agotado.**", "fallo": True}
    at = _abre(fallo, RESPUESTA)
    assert not at.exception and at.error[0].value == "**Saldo agotado.**"
    _boton(at, "Volver a intentarlo").click().run()
    assert at.session_state["_pending_query"] == "otra"
    assert [h["q"] for h in at.session_state["history"]] == ["¿es irracional?"], (
        "el aviso se quita al reintentar: si no, se queda delante de la respuesta")


def test_la_app_no_paga_otra_vez_por_detras_ni_calla_que_no_hubo_lean():
    """Si el núcleo falla, no se llama al modelo por su cuenta; y si no arrancó, se dice."""
    fuente = (RAIZ / "app.py").read_text(encoding="utf-8")
    i = fuente.index("except Exception as _nucleo_err:")
    rama = fuente[i:fuente.index("if res is None:", i)]
    assert "_falla(" in rama and "call_" not in rama
    assert "**Sin Lean.**" in fuente[i:]
    assert "history.append(" not in fuente, "toda entrada del historial lleva `q` y `a`"
    assert "apply_feedback" not in fuente


def test_un_aviso_de_error_no_se_le_cuenta_al_modelo():
    from nucleo.core import Nucleo
    from nucleo.llm.client import LLMClient

    class N:
        _llm = LLMClient()
    Nucleo.sync_conversation(N, [{"q": "b", "a": "Saldo agotado", "fallo": True},
                                 {"q": "a", "a": "respuesta"}])
    assert [m.content for m in N._llm._conversation] == ["a", "respuesta"]
