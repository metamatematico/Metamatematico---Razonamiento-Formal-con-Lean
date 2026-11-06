# -*- coding: utf-8 -*-
"""El juez de fidelidad: uno solo, el calibrado, y sin dictámenes inventados.

Sin API: el modelo que contesta es de mentira. Lo que se fija:

- el juez es el calibrado, letra por letra (17 de 20 con el usuario, 29-10);
- los bancos usan ese mismo, importado de `nucleo/fidelidad.py`;
- un JSON sin «fiel» no es un «infiel» (02-11-2026, guardián del camino).
"""
import asyncio
import hashlib
from types import SimpleNamespace

#: La huella del prompt con el que se calibró el juez. Si cambia, la
#: calibración ya no vale.
HUELLA_DEL_JUEZ = "a8b81fdc56c2d6c1"


def test_el_juez_es_el_calibrado():
    from nucleo import fidelidad
    huella = hashlib.sha1(fidelidad.JUEZ.encode("utf-8")).hexdigest()[:16]
    assert huella == HUELLA_DEL_JUEZ, (
        "el prompt del juez cambió: su calibración (17 de 20 con el usuario) "
        "ya no vale")


def test_el_banco_usa_el_mismo_juez():
    from nucleo import fidelidad
    from scripts import banco_fidelidad as F
    assert F.JUEZ is fidelidad.JUEZ
    assert F._juzgar is fidelidad.juzgar


class _Modelo:
    def __init__(self, respuesta):
        self.respuesta = respuesta

    async def generate(self, prompt, **k):
        return SimpleNamespace(content=self.respuesta)


def test_un_json_sin_fiel_no_es_infiel():
    """`bool(d.get("fiel"))` daba INFIEL a un JSON sin la clave."""
    from nucleo import fidelidad
    for respuesta, esperado in (('{"motivo": "x"}', None),
                                ('{"fiel": "false", "motivo": "x"}', False),
                                ('{"fiel": true, "motivo": "x"}', True),
                                ('[1, 2]', None)):
        fiel, _ = asyncio.run(fidelidad.juzgar(_Modelo(respuesta), "P",
                                               "theorem t : True := trivial"))
        assert fiel is esperado, respuesta
