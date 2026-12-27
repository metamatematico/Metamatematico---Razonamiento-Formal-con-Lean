# -*- coding: utf-8 -*-
"""El modelo, la clave y la conversación son de cada sesión; el hilo hereda la suya;
no hay plazo que tire lo pagado; y si se corta la red se espera sin pagar dos veces.

Los cuatro fallos salieron de la revisión del 27-12-2026: con dos pestañas, la
revisión de un documento con Opus acababa con el modelo y la clave de la otra."""
import asyncio
import contextvars
import time

import pytest

from nucleo.hilo import en_su_hilo
from nucleo.llm import client as m
from nucleo.llm.client import LLMClient, LLMMessage, LLMProvider, LLMRole


def _en_otra_sesion(f):
    """Cada sesión de Streamlit corre con su contexto."""
    return contextvars.Context().run(f)


class TestCadaSesionLoSuyo:

    def test_dos_pestanas_no_se_pisan(self):
        c = LLMClient()
        a = contextvars.Context()
        a.run(c.reconfigure, LLMProvider.ANTHROPIC, "claude-opus-5-6", "clave-A", 8000)
        _en_otra_sesion(lambda: c.reconfigure(LLMProvider.GROQ, "llama", "clave-B", 1000))
        assert a.run(lambda: (c.config.model, c.config.api_key, c.config.max_tokens,
                              c.config.provider)) == (
            "claude-opus-5-6", "clave-A", 8000, LLMProvider.ANTHROPIC)

    def test_la_conversacion_de_una_no_la_ve_la_otra(self):
        c = LLMClient()
        a, b = contextvars.Context(), contextvars.Context()
        for x in (a, b):
            x.run(c.reconfigure, LLMProvider.ANTHROPIC, "m", "k")
        a.run(lambda: c._conversation.append(LLMMessage(LLMRole.USER, "lo de A")))
        assert b.run(lambda: list(c._conversation)) == []
        # y la suya sigue si vuelve a configurar lo mismo
        a.run(c.reconfigure, LLMProvider.ANTHROPIC, "otro", "k")
        assert [x.content for x in a.run(lambda: list(c._conversation))] == ["lo de A"]
        a.run(c.reconfigure, LLMProvider.GROQ, "otro", "k")
        assert a.run(lambda: list(c._conversation)) == [], "los formatos son incompatibles"

    def test_quien_no_tiene_sesion_usa_lo_ultimo_configurado(self):
        c = LLMClient()
        _en_otra_sesion(lambda: c.reconfigure(LLMProvider.GROQ, "llama", "k"))
        assert _en_otra_sesion(lambda: c.config.model) == "llama"

    def test_dos_clientes_en_la_misma_sesion_son_dos(self):
        """El juez de fidelidad es otro `LLMClient`: no puede cambiar el modelo del chat."""
        from nucleo import fidelidad
        c = LLMClient()

        def sesion():
            c.reconfigure(LLMProvider.ANTHROPIC, "claude-opus-5-6", "k")
            j = fidelidad.cliente(api_key="k")
            j.reconfigure(LLMProvider.ANTHROPIC, "claude-haiku-5-5", "k")
            return c.config.model
        assert _en_otra_sesion(sesion) == "claude-opus-5-6"


class TestElHilo:

    def test_hereda_el_modelo_de_su_sesion(self):
        c = LLMClient()

        def sesion():
            c.reconfigure(LLMProvider.ANTHROPIC, "el-mio", "k")
            _en_otra_sesion(lambda: c.reconfigure(LLMProvider.GROQ, "el-de-otra", "k"))

            async def cual():
                return c.config.model
            return en_su_hilo(cual)
        assert _en_otra_sesion(sesion) == "el-mio"

    def test_funciona_con_un_bucle_ya_en_marcha_y_el_error_sale(self):
        async def dentro():
            async def bien():
                return 7

            async def mal():
                raise ValueError("lo de dentro")
            assert en_su_hilo(bien) == 7
            with pytest.raises(ValueError, match="lo de dentro"):
                en_su_hilo(mal)
        asyncio.run(dentro())

    def test_nadie_vuelve_a_poner_un_plazo_que_tira_lo_pagado(self):
        """`result(timeout=…)` dentro del `with` del ejecutor esperaba igual y perdía la
        respuesta. En todo el código que corre una consulta, `en_su_hilo`."""
        import re
        from pathlib import Path
        raiz = Path(__file__).resolve().parent.parent
        malos = [str(p.relative_to(raiz)) for d in ("nucleo", "pages") for p in (raiz / d).rglob("*.py")
                 if p.name != "hilo.py"          # su docstring cuenta el caso
                 and re.search(r"\.result\(\s*timeout\s*=", p.read_text(encoding="utf-8"))]
        assert not malos, malos


class ConnectError(Exception):
    """Como la de httpx: no se abrió la conexión."""


class APIConnectionError(Exception):
    pass


def _corte(causa):
    e = APIConnectionError("Connection error.")
    e.__cause__ = causa
    return e


class TestSinRed:

    def test_espera_y_repite_si_no_se_abrio_la_conexion(self, monkeypatch):
        esperas, fallos = [], [_corte(ConnectError()), _corte(ConnectError())]
        monkeypatch.setattr(time, "sleep", esperas.append)

        def llamada():
            if fallos:
                raise fallos.pop()
            return "bien"
        assert m._con_paciencia(llamada, (5, 20)) == "bien" and esperas == [5, 20]

    @pytest.mark.parametrize("e", [_corte(None), _corte(OSError("reset")), ValueError("otra cosa")])
    def test_si_la_peticion_pudo_cobrarse_no_se_repite(self, e, monkeypatch):
        """El SDK llama igual a un corte a mitad de respuesta. Esa ya se pagó."""
        monkeypatch.setattr(time, "sleep", lambda s: pytest.fail("esperó"))
        veces = []

        def llamada():
            veces.append(1)
            raise e
        with pytest.raises(type(e)):
            m._con_paciencia(llamada, (5, 20))
        assert len(veces) == 1

    def test_si_la_red_no_vuelve_se_dice(self, monkeypatch):
        monkeypatch.setattr(time, "sleep", lambda s: None)

        def llamada():
            raise _corte(ConnectError())
        with pytest.raises(APIConnectionError):
            m._con_paciencia(llamada, (1, 1))

    def test_lo_largo_espera_mas_que_el_chat(self):
        import types
        from nucleo.revisor.lectura import paciencia
        c = LLMClient()
        assert c.esperas_sin_red == m.ESPERAS_SIN_RED
        paciencia(types.SimpleNamespace(_llm=c))
        assert c.esperas_sin_red == m.ESPERAS_LARGAS and sum(m.ESPERAS_LARGAS) > 300
