# -*- coding: utf-8 -*-
"""Cuando se corta la red (20-12-2026, el «visor» sobre las revisiones grabadas).

El 18-12, con la red caída diez minutos, 47 pruebas seguidas de un documento salieron «No se
pudo formalizar: Connection error.»: la página siguió con todas, cada una se grabó vacía y, al
recuperar, una de esas filas podía tapar la revisión buena que se había pagado antes. Otra salió
«no se pudo» porque la conexión se cortó a mitad de la respuesta, y nadie lo volvió a pedir.

Aquí no se llama a ningún modelo: sus respuestas y sus fallos se ponen a mano.
"""
import asyncio
import io
import json
from types import SimpleNamespace

import pytest

from nucleo.revisor import lectura as L
from nucleo.revisor import texto as T
from tests.test_revisor_pagina import RAIZ

CORTE = ("peer closed connection without sending complete message body (incomplete chunked "
         "read)")


class TestQueEsUnCorte:

    @pytest.mark.parametrize("e", [
        "No se pudo formalizar: Connection error.", CORTE, "Request timed out.",
        "Error code: 529 - {'type': 'overloaded_error', 'message': 'Overloaded'}",
        "Error code: 500 - {'type': 'error', 'error': {'type': 'api_error', 'message': "
        "'Internal server error'}}",
        ConnectionError("[Errno 11001] getaddrinfo failed"), TimeoutError(),
        type("ReadError", (Exception,), {})("")])
    def test_lo_es(self, e):
        assert L.es_corte_de_red(e)

    def test_tambien_por_la_causa(self):
        """`raise RuntimeError(...) from httpx.ReadError(...)`: la clase de la causa cuenta."""
        try:
            try:
                raise type("ReadError", (Exception,), {})("")
            except Exception as causa:
                raise RuntimeError("falló la llamada") from causa
        except RuntimeError as e:
            assert L.es_corte_de_red(e)

    @pytest.mark.parametrize("e", [
        "", None, "la respuesta no era el JSON pedido (en 2 intentos)",
        "Error code: 400 - prompt is too long", ValueError("Expecting value: line 1 column 1"),
        "la respuesta se cortó al llegar al tope de 32000 tokens", "Lean timed out",
        "TIMEOUT tras 600 s", L.NOTA_DE_CORTE])
    def test_no_lo_es(self, e):
        assert not L.es_corte_de_red(e)


class _Modelo:
    """`generate` que contesta, por orden, lo de `guion`: una excepción se lanza."""

    def __init__(self, *guion):
        self.guion, self.llamadas = list(guion), 0

    async def generate(self, *a, **k):
        self.llamadas += 1
        x = self.guion.pop(0)
        if isinstance(x, BaseException):
            raise x
        return SimpleNamespace(content=x, stop_reason="end_turn")


def _lector(texto):
    try:
        json.loads(texto)
        return SimpleNamespace(error="", crudo="")
    except ValueError:
        return SimpleNamespace(error="no es JSON", crudo="")


class TestPedirOtraVez:

    @pytest.fixture(autouse=True)
    def _sin_esperar(self, monkeypatch):
        monkeypatch.setattr(L, "ESPERA_TRAS_UN_CORTE", 0)

    def _pide(self, modelo):
        return asyncio.run(L.pedir_json(SimpleNamespace(_llm=modelo), "p", "s", _lector))

    def test_un_corte_se_pide_otra_vez(self):
        m = _Modelo(RuntimeError(CORTE), '{"ok": 1}')
        assert self._pide(m).error == "" and m.llamadas == 2

    def test_dos_cortes_seguidos_suben_al_llamante(self):
        m = _Modelo(RuntimeError("Connection error."), RuntimeError("Connection error."))
        with pytest.raises(RuntimeError):
            self._pide(m)
        assert m.llamadas == 2

    def test_lo_que_no_es_un_corte_no_se_repite(self):
        m = _Modelo(RuntimeError("Error code: 400 - invalid request"), '{"ok": 1}')
        with pytest.raises(RuntimeError):
            self._pide(m)
        assert m.llamadas == 1

    def test_el_corte_en_el_reintento_del_json_se_dice(self):
        """Primera respuesta sin JSON; el reintento se corta dos veces: queda la primera con su
        crudo y la nota de lo que pasó."""
        m = _Modelo("no es json", RuntimeError(CORTE), RuntimeError(CORTE))
        res = self._pide(m)
        assert res.error and L.NOTA_DE_CORTE in res.error
        assert "el reintento falló" in res.error and m.llamadas == 3

    def test_un_json_malo_tras_un_corte_superado_no_es_un_corte(self):
        """La nota del corte superado no lleva el texto de la excepción: si luego la respuesta no
        se pudo leer, el fallo es de formato y la página no debe parar ni dejar de grabar."""
        m = _Modelo(RuntimeError("Connection error."), "no es json", "tampoco json")
        res = self._pide(m)
        assert res.error and L.NOTA_DE_CORTE in res.error
        assert not L.es_corte_de_red(res.error)

    def test_un_corte_superado_deja_rastro(self):
        res = self._pide(_Modelo(RuntimeError(CORTE), '{"ok": 1}'))
        assert res.error == "" and getattr(res, "corte_superado", False)
        assert not getattr(self._pide(_Modelo('{"ok": 1}')), "corte_superado", False)


class TestSeDiceEnLaRevision:

    def test_un_corte_superado_al_leer_sale_en_los_avisos(self):
        from nucleo.revisor.formal import leer_respuesta as lf
        from tests.test_revisor_texto import FORMAL_B, LECTURA_B, TEXTO_B, SesionFingida

        class Cliente:
            async def check_code(self, codigo, **k):
                return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={})

        lect = L.leer_respuesta(json.dumps(LECTURA_B), TEXTO_B)
        lect.gasto = {"corte_de_red": True}
        f = lf(json.dumps(FORMAL_B), lect)
        rev = asyncio.run(T.revisar_texto(SimpleNamespace(), TEXTO_B, "b.txt", lectura=lect,
                                          formal=f, cliente=Cliente(), sesion=SesionFingida(),
                                          grabar=False, enlazar=False))
        assert any(a.startswith("Al leer la prueba se cortó una vez la conexión con el modelo")
                   and "no está en el gasto medido" in a for a in rev.formal["avisos"])

    def test_un_corte_en_la_pasada_de_enlace_se_dice_como_corte(self):
        assert "se cortó la conexión con el modelo" in T.aviso_de_enlace(
            "No se pudieron pedir los hechos de enlace: Connection error.")
        assert "se cortó" not in T.aviso_de_enlace("la respuesta no era el JSON pedido")
        assert T.aviso_de_enlace("x").startswith("No se escribieron los hechos que unen")


class TestNoSeGraba:

    def _revisa(self, tmp_path, monkeypatch, fallo):
        ruta = tmp_path / "grabadas.jsonl"
        monkeypatch.setattr(T, "_ruta_grabacion", lambda: str(ruta))
        monkeypatch.setattr(L, "ESPERA_TRAS_UN_CORTE", 0)
        nucleo = SimpleNamespace(_initialized=True, _llm=_Modelo(fallo, fallo, fallo, fallo))
        rev = asyncio.run(T.revisar_texto(nucleo, "Sea n par. Entonces n² es par.", "t.txt"))
        return rev, (ruta.read_text(encoding="utf-8") if ruta.exists() else "")

    def test_un_corte_de_red_no_se_graba(self, tmp_path, monkeypatch):
        rev, grabado = self._revisa(tmp_path, monkeypatch, RuntimeError("Connection error."))
        assert rev.veredicto_prueba == "no_se_pudo" and "Connection error" in rev.resumen
        assert grabado == ""

    def test_otro_fallo_si(self, tmp_path, monkeypatch):
        """Una respuesta que no se pudo leer sí se graba: con su crudo se ve qué falló."""
        rev, grabado = self._revisa(tmp_path, monkeypatch, "esto no es JSON")
        assert rev.veredicto_prueba == "no_se_pudo" and grabado.count("\n") == 1


class TestRecuperar:

    def _escribe(self, ruta, filas):
        with io.open(ruta, "w", encoding="utf-8") as fh:
            for ts, veredicto in filas:
                fh.write(json.dumps({"ts": ts, "nombre": "d · Lema", "texto": "T",
                                     "veredicto_prueba": veredicto}, ensure_ascii=False) + "\n")

    def _cual(self, tmp_path, filas):
        ruta = tmp_path / "g.jsonl"
        self._escribe(ruta, filas)
        T._CACHE_GRABADAS.clear()
        (ts, rev), = T.revisiones_grabadas({1: ("d · Lema", "T")}, str(ruta)).values()
        return ts, rev["veredicto_prueba"]

    def test_una_que_no_se_pudo_hacer_no_tapa_a_una_hecha(self, tmp_path):
        assert self._cual(tmp_path, [("2026-12-18T12:40:00", "sin_decidir"),
                                     ("2026-12-18T12:50:00", "no_se_pudo")]) == (
            "2026-12-18T12:40:00", "sin_decidir")

    def test_entre_dos_hechas_la_ultima(self, tmp_path):
        assert self._cual(tmp_path, [("2026-12-18T12:40:00", "sin_decidir"),
                                     ("2026-12-18T13:50:00", "bien_hecha"),
                                     ("2026-12-18T14:00:00", "no_se_pudo")]) == (
            "2026-12-18T13:50:00", "bien_hecha")

    def test_un_corte_grabado_no_se_ofrece(self, tmp_path):
        """Las 47 filas «Connection error.» del 18-12: no hay nada que recuperar de ellas."""
        ruta = tmp_path / "g.jsonl"
        with io.open(ruta, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": "2026-12-18T12:50:00", "nombre": "d · Lema", "texto": "T",
                                 "veredicto_prueba": "no_se_pudo", "formal": {
                                     "error": "No se pudo formalizar: Connection error."}},
                                ensure_ascii=False) + "\n")
        T._CACHE_GRABADAS.clear()
        assert T.revisiones_grabadas({1: ("d · Lema", "T")}, str(ruta)) == {}

    def test_si_solo_hay_fallidas_la_ultima(self, tmp_path):
        assert self._cual(tmp_path, [("2026-12-18T12:40:00", "no_se_pudo"),
                                     ("2026-12-18T12:50:00", "no_se_pudo")])[0] == (
            "2026-12-18T12:50:00")


class TestLaPagina:

    def _fuente(self):
        return (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")

    def test_los_dos_bucles_paran_al_primer_corte_y_siguen_sin_repetir(self):
        f = self._fuente()
        leer = f.split('"📖 1 · Leer los pasos')[1].split("listas = [p for p in marcadas")[0]
        comprobar = f.split('"🔬 2 · Escribir en Lean y comprobar"')[1].split("hechas = [")[0]
        assert "if _corte(lect.error):" in leer and "break" in leer
        # se sigue por lo de ESTA tanda, no por lo que hubiera de antes
        assert 'estado["tanda_lectura"] = []' in leer
        assert 'if _seguir and str(p["numero"]) in estado.get("tanda_lectura", []):' in leer
        assert 'estado["tanda_comprobar"] = []' in comprobar
        assert 'if _seguir and str(p["numero"]) in estado.get("tanda_comprobar", []):' in comprobar
        # un corte no pisa lo que había
        assert leer.index("if _corte(lect.error):") < leer.index(
            'estado["lecturas"][str(p["numero"])] = lect.a_dict()')
        assert comprobar.index("if _de_red(_r):") < comprobar.index(
            'estado["revisiones"][str(p["numero"])] = _r')
        assert "if _corte(e):" in comprobar and comprobar.count("break") >= 3
        assert 'startswith("No se escribieron los hechos que unen") and _corte(a)' in comprobar
        assert '_aviso_de_corte("lectura")' in f and '_aviso_de_corte("comprobar")' in f

    def test_si_la_app_corre_con_la_lectura_de_antes_no_se_cae(self):
        assert 'getattr(_lec, "es_corte_de_red", lambda _e: False)' in self._fuente()
