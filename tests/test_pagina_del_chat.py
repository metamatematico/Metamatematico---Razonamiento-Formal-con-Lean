# -*- coding: utf-8 -*-
"""La página del chat entera, con un archivo cargado (28-12-2026).

`app.py` se ejecuta tal cual, en memoria: sin servidor, sin precalentar Lean y con un modelo
de mentira. Lo que se fija es lo que ve la persona: qué se dice del archivo, que su pregunta
sale como la escribió, y que un reintento sigue siendo sobre el mismo archivo.
"""
import asyncio
import logging
import types

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest                        # noqa: E402

from nucleo.rutas import RAIZ                                   # noqa: E402

TEXTO = ("Una señal es plana si todos sus términos son iguales.\n\nLema 1. Toda señal constante es "
         "plana.\nDem. Por definición. □\n\nTeorema 2. La suma de dos señales planas es plana.\n"
         "Dem. Se suman término a término. □\n")


class _Modelo:
    is_demo = False

    def __init__(self):
        self.config = types.SimpleNamespace(model="modelo-de-prueba", provider=None)
        self.vistos, self.falla, self._conversation = [], False, []

    def _get_client(self):
        return self

    async def generate(self, prompt, system=None, **k):
        self.vistos.append((prompt, system or ""))
        if self.falla:
            raise RuntimeError("se cayó la red")
        return types.SimpleNamespace(content="Trata de señales.", model="modelo-de-prueba",
                                     stop_reason="end_turn")


@pytest.fixture(scope="module")
def el_nucleo():
    from nucleo.core import Nucleo
    n = Nucleo()
    asyncio.run(n.initialize())
    return n


@pytest.fixture
def abre(el_nucleo, monkeypatch, tmp_path):
    from nucleo import arranque_de_la_app as arranque
    from nucleo.lean import client
    from nucleo.revisor import texto as T
    el_nucleo._llm = _Modelo()
    monkeypatch.setattr(el_nucleo, "reconfigure_llm", lambda *a, **k: None)
    monkeypatch.setattr(arranque, "_get_nucleo", lambda: el_nucleo)
    monkeypatch.setattr(T, "_ruta_grabacion", lambda: str(tmp_path / "ninguna.jsonl"))

    # la página cambia el flujo de los registros que encuentra, y pytest necesita el suyo
    monkeypatch.setattr(logging.StreamHandler, "setStream", lambda *a: None)

    def sin_lean(*a, **k):
        raise RuntimeError("en esta prueba no se precalienta Lean")
    monkeypatch.setattr(client, "LeanClient", sin_lean)

    def _abre(archivo="senales.txt", pagina="app.py"):
        at = AppTest.from_file(str(RAIZ / pagina), default_timeout=90)
        at.session_state["onboarded"] = True
        if archivo:
            at.session_state["_active_file"] = {"name": archivo, "text": TEXTO, "datos": TEXTO.encode(),
                                                "avisos": ("La página 3 no tiene texto.",)}
        at.run()
        assert not at.exception, at.exception
        return at, el_nucleo._llm
    return _abre


def _todo(at):
    return "\n".join([m.value for m in at.markdown] + [c.value for c in at.caption])


def _boton(at, clave):
    return next(b for b in at.button if b.key == clave)


def test_se_dice_que_se_leyo_del_archivo(abre):
    at, _m = abre()
    visto = _todo(at)
    assert "senales.txt" in visto and "2 enunciados, 2 con su prueba" in visto
    assert "La página 3 no tiene texto." in visto
    assert {"_verify_file", "_revisar_con_lean", "_clear_file"} <= {b.key for b in at.button}


def test_una_pregunta_sobre_el_archivo(abre):
    at, m = abre()
    at.chat_input[0].set_value("¿de qué trata?").run()
    assert not at.exception, at.exception
    ((prompt, sistema),) = m.vistos
    assert prompt == "¿de qué trata?" and "Una señal es plana si" in sistema
    item = at.session_state["history"][0]
    assert (item["q"], item["archivo"]) == ("¿de qué trata?", "senales.txt")
    visto = _todo(at)
    assert "Trata de señales." in visto and "Sin verificación de Lean" in visto
    assert "📎 senales.txt" in visto and "0%" not in item["model"]
    assert "current_query" not in at.session_state, "no buscó nada en el grafo"


def test_buscar_errores_y_volver_a_intentarlo(abre):
    at, m = abre()
    m.falla = True
    _boton(at, "_verify_file").click().run()
    assert at.session_state["history"][0]["fallo"] and "QUE BUSQUES ERRORES" in m.vistos[0][1]
    m.falla = False
    _boton(at, "_reintenta_0").click().run()
    assert len(m.vistos) == 2 and "Una señal es plana si" in m.vistos[1][1], "sigue siendo sobre su archivo"
    (item,) = at.session_state["history"]
    assert item["archivo"] == "senales.txt" and not item.get("fallo")


def test_el_archivo_que_ya_no_esta_se_dice(abre):
    at, m = abre()
    m.falla = True
    at.chat_input[0].set_value("¿de qué trata?").run()
    del at.session_state["_active_file"]
    _boton(at, "_reintenta_0").click().run()
    assert len(m.vistos) == 1 and any("ya no está cargado" in w.value for w in at.warning)


def test_un_ejemplo_no_va_del_archivo(abre):
    at, m = abre(archivo="")
    at.chat_input[0].set_value("¿Qué puedes hacer?").run()
    assert "PREGUNTA POR EL PROPIO SISTEMA" in m.vistos[0][1]
    assert at.session_state["history"][0]["archivo"] == ""
    assert "Sin verificación de Lean" not in _todo(at)


def test_el_verificador_coge_el_archivo_del_chat(abre):
    at, m = abre(pagina="pages/2_Verificador.py")
    assert any("senales.txt" in i.value and "abierto en el chat" in i.value for i in at.info)
    # sus dos pruebas, para marcarlas, y sin gastar nada
    assert "Marcar todas (2) para revisar el documento entero" in [c.label for c in at.checkbox]
    assert not m.vistos


def test_las_dos_paginas_cortan_igual_el_documento():
    """De sus piezas depende encontrar en el chat lo que se revisó en el Verificador."""
    from nucleo.conversacion import Documento
    from nucleo.revisor.pruebas_del_documento import es_latex
    for nombre, texto, si in (("a.tex", "nada", True), ("a.pdf", "\\frac{1}{2}", False), ("a.txt", TEXTO, False),
                              ("a.txt", "\\begin{lemma} x \\end{lemma}", True)):
        assert es_latex(nombre, texto) is si and Documento(nombre, texto).es_latex is si, nombre
