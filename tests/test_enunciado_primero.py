# -*- coding: utf-8 -*-
"""«Enunciado primero»: el juez de fidelidad antes que Lean (01-11-2026).

Sin Lean ni API: el juez y el formalizador son de mentira. Lo que se fija:

- el juez del camino servido es el calibrado, letra por letra, y el banco
  usa ese mismo;
- la capacidad nace apagada: cuesta una llamada y no tiene medición;
- fiel, sin dictamen, juez caído o sin pregunta: el código no se toca;
- infiel: UNA reformulación, con el motivo del juez en el prompt;
- una refutación marcada no pasa por el juez.
"""
import asyncio
import hashlib
import io
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

#: La huella del prompt con el que se calibró el juez (17 de 20 con el
#: usuario, 29-10-2026). Si cambia, la calibración ya no vale.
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


def test_la_capacidad_nace_apagada():
    from nucleo.decisor import CAPACIDADES, Contexto, decidir
    assert "enunciado_primero" in {c.nombre for c in CAPACIDADES}
    plan = decidir(Contexto(consulta="demuestra que 2 + 2 = 4",
                            es_matematica=True, area="algebra", rasgos={}))
    assert "enunciado_primero" in {c.nombre for c in plan.apagadas}


def test_una_refutacion_no_pasa_por_el_juez():
    """El juez llama infiel a la negación; rehacerla tiraría la respuesta
    correcta a un enunciado falso."""
    src = io.open(Path(__file__).resolve().parent.parent / "nucleo" / "core.py",
                  encoding="utf-8").read()
    m = re.search(r'if \("enunciado_primero" in _corre(.*?)\):', src, re.S)
    assert m, "el paso no mira al decisor"
    assert "not _es_refutacion(lean_code)" in m.group(1)


class _Formalizador:
    def __init__(self, respuesta=""):
        self.respuesta, self.prompts = respuesta, []
        self.config = SimpleNamespace(api_key="sk-de-mentira")

    async def generate(self, prompt, **k):
        self.prompts.append(prompt)
        return SimpleNamespace(content=self.respuesta)


@pytest.fixture
def juez(monkeypatch):
    from nucleo import fidelidad
    estado = {"dictamen": (True, "dice lo mismo"), "llamadas": 0, "falla": False}

    async def juzgar(llm, pregunta, codigo):
        estado["llamadas"] += 1
        estado["pregunta"] = pregunta
        if estado["falla"]:
            raise RuntimeError("el juez no contesta")
        return estado["dictamen"]

    monkeypatch.setattr(fidelidad, "juzgar", juzgar)
    monkeypatch.setattr(fidelidad, "cliente", lambda **k: object())
    return estado


ORIGINAL = "theorem t (G : Type) [Group G] [Finite G] : True := trivial"


def _correr(formalizador, consulta="Demuestra que H es característico en G"):
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    n._llm = formalizador
    n._consulta_original = consulta
    codigo = asyncio.run(n._enunciado_primero(ORIGINAL, "FORMALIZA", "SISTEMA", {}))
    return codigo, n._ultimo_enunciado_primero


def test_fiel_no_se_toca(juez):
    f = _Formalizador()
    codigo, info = _correr(f)
    assert codigo == ORIGINAL and not f.prompts
    assert info["juicio"] is True and not info["reformulado"]


def test_el_juez_lee_la_pregunta_del_alumno(juez):
    _correr(_Formalizador(), consulta="  Demuestra que H es característico  ")
    assert juez["pregunta"] == "Demuestra que H es característico"


@pytest.mark.parametrize("como", ["sin dictamen", "caido"])
def test_sin_dictamen_no_se_toca(juez, como):
    juez["dictamen"] = (None, "el juez no devolvió JSON")
    juez["falla"] = como == "caido"
    f = _Formalizador()
    codigo, info = _correr(f)
    assert codigo == ORIGINAL and not f.prompts
    assert info["juicio"] is None


def test_sin_pregunta_no_se_juzga(juez):
    f = _Formalizador()
    codigo, _ = _correr(f, consulta="")
    assert codigo == ORIGINAL and juez["llamadas"] == 0 and not f.prompts


def test_infiel_se_reformula_una_vez_con_el_motivo(juez):
    juez["dictamen"] = (False, "añade la hipótesis [Finite G]")
    f = _Formalizador("```lean\ntheorem t2 : 1 = 1 := rfl\n```")
    codigo, info = _correr(f)
    assert codigo == "theorem t2 : 1 = 1 := rfl"
    assert len(f.prompts) == 1
    assert f.prompts[0].startswith("FORMALIZA")
    assert "añade la hipótesis [Finite G]" in f.prompts[0]
    assert info["reformulado"] and info["original"] == ORIGINAL


@pytest.mark.parametrize("respuesta", ["", "```lean\n%s\n```" % ORIGINAL])
def test_una_reformulacion_vacia_o_igual_deja_lo_que_habia(juez, respuesta):
    juez["dictamen"] = (False, "más débil")
    codigo, info = _correr(_Formalizador(respuesta))
    assert codigo == ORIGINAL and not info["reformulado"]
