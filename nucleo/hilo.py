# -*- coding: utf-8 -*-
"""Correr una corrutina desde la interfaz, que ya tiene su propio bucle.

POR QUÉ UNA SOLA FUNCIÓN (27-12-2026)
-------------------------------------
Había cuatro, y dos tenían un plazo que no servía para lo que parecía:

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(f).result(timeout=420)

A los 420 s `result` lanza `TimeoutError`, pero el `with` ESPERA al hilo antes
de salir. O sea: ni cortaba la consulta ni ahorraba nada; esperaba a que
terminase, tiraba la respuesta ya pagada y daba error (comprobado con un plazo
de 0,5 s y un trabajo de 3: el error llega a los 3,0 s). Aquí no hay plazo:
cada paso de dentro tiene el suyo —Lean, el modelo— y lo que termina se entrega.

EL CONTEXTO VIAJA CON EL HILO. Un hilo nuevo empieza con el contexto vacío, y
ahí viven el modelo y la clave de cada sesión (`LLMClient._estado`) y lo que
escribió la persona (`core._DeEstaConsulta`). Sin copiarlo, la consulta de una
pestaña correría con lo último que configurase otra.
"""
from __future__ import annotations

import asyncio
import contextvars
import threading


def en_su_hilo(corrutina_de):
    """Corre `corrutina_de()` en un hilo con su bucle y espera lo que tarde.

    Recibe una función que CREA la corrutina, no la corrutina: así se crea
    dentro del hilo que la corre. Si falla, la excepción sale aquí tal cual."""
    caja: dict = {}

    def _corre():
        try:
            caja["r"] = asyncio.run(corrutina_de())
        except BaseException as e:                              # noqa: BLE001
            caja["e"] = e

    h = threading.Thread(target=contextvars.copy_context().run, args=(_corre,),
                         daemon=True, name="consulta")
    h.start()
    h.join()
    if "e" in caja:
        raise caja["e"]
    return caja["r"]
