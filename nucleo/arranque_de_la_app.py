# -*- coding: utf-8 -*-
"""El arranque del Núcleo de la app, SIN INTERFAZ (28-11-2026).

Vivía en `app.py`, y las páginas lo alcanzaban con `importlib.import_module("app")`.
Pero importar `app.py` lo EJECUTA entero, chat incluido: la primera vez por proceso, el
botón «1 · Leer los pasos» del Verificador pintaba dentro de su página los selectores
del chat («StreamlitDuplicateElementId: … selectbox …») y la ejecución se cortaba sin
el botón «2 · Escribir en Lean». Como la app arranca sola al iniciar sesión, el primer
intento de cada día fallaba así (lo destapó el agente probador, entrando en
/Verificador como una persona). Y como `app.py` como página principal no queda
registrado como módulo `app`, el proceso acababa con DOS Núcleos en memoria.

Aquí solo está el arranque, con `st.cache_resource` en un módulo con nombre propio:
la página principal y las demás comparten un único Núcleo por proceso.
"""
from __future__ import annotations

import logging
import os

import streamlit as st

log = logging.getLogger("app")
_proj_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@st.cache_resource(show_spinner=False)
def _nucleo_holder() -> dict:
    """
    Estado del arranque del Nucleo, unico por proceso.

    Es un dict mutable bajo cache_resource porque los globals del script se
    recrean en cada rerun de Streamlit: solo lo cacheado sobrevive.
    """
    return {"nucleo": None, "error": "", "thread": None, "arrancado": False}


# Espera del PRIMER render. El coste real no es initialize() —medido en 0,5 s—
# sino los imports de torch y torch_geometric que dispara por dentro: 25 s
# largos en frio. El limite anterior de 20 s se quedaba corto y, al estar
# _init_nucleo bajo cache_resource, el (None, "Timeout") se cacheaba PARA
# SIEMPRE: el Nucleo terminaba de arrancar a los 26 s y la app ya no lo
# recogia nunca. Toda la sesion quedaba sin NLE.
_ESPERA_PRIMER_RENDER = 45.0


def _init_nucleo():
    """
    Devuelve (nucleo_o_None, error_str).

    error_str vacio con nucleo None significa ARRANCANDO, no fallido: el hilo
    sigue vivo y un rerun posterior recogera el resultado. Solo se considera
    fallo si el hilo termino con excepcion.
    """
    import traceback, threading, asyncio

    h = _nucleo_holder()
    if h["nucleo"] is not None or h["error"]:
        return h["nucleo"], h["error"]

    if not h["arrancado"]:
        try:
            from nucleo.core import Nucleo
            from nucleo.config import NucleoConfig
            _cfg_yaml = os.path.join(_proj_dir, "nucleo_config.yaml")
            _cfg = (NucleoConfig.from_yaml(_cfg_yaml)
                    if os.path.exists(_cfg_yaml) else NucleoConfig())
            n = Nucleo(_cfg)
            n.recordar_pruebas()       # solo la app: ver nucleo/memoria_de_pruebas.py
        except Exception:
            h["error"] = traceback.format_exc()
            log.warning("Nucleo no disponible:\n%s", h["error"])
            return None, h["error"]

        fallo: list[str] = []

        def _worker():
            # Loop propio: no debe competir con el de Streamlit (Python 3.14).
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(n.initialize())
            except BaseException:
                fallo.append(traceback.format_exc())
            finally:
                loop.close()

        t = threading.Thread(target=_worker, daemon=True, name="nucleo-init")
        t.start()
        h.update({"arrancado": True, "thread": t,
                  "_pendiente": n, "_fallo": fallo})
        espera = _ESPERA_PRIMER_RENDER
    else:
        # Reruns siguientes: solo comprobar, sin bloquear la interfaz.
        espera = 0.5

    t = h["thread"]
    fallo = h["_fallo"]
    n = h["_pendiente"]
    t.join(timeout=espera)

    if t.is_alive():
        return None, ""            # arrancando; NO se cachea como fallo
    if fallo:
        h["error"] = fallo[0]
        log.warning("Nucleo fallo al inicializar:\n%s", h["error"])
        return None, h["error"]

    h["nucleo"] = n
    log.info("Nucleo listo")
    return n, ""


def _nucleo_arrancando() -> bool:
    """True si el Nucleo sigue inicializandose (ni listo ni fallido)."""
    h = _nucleo_holder()
    if h["nucleo"] is not None or h["error"]:
        return False
    t = h.get("thread")
    return bool(t is not None and t.is_alive())


def _get_nucleo():
    nucleo, _ = _init_nucleo()
    return nucleo


def _get_nucleo_error() -> str:
    _, err = _init_nucleo()
    return err
