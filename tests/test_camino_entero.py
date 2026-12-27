# -*- coding: utf-8 -*-
"""De la pregunta a la respuesta por el núcleo de verdad, con un modelo y un Lean de mentira.

Las demás pruebas miran piezas sueltas o leen el código. Ninguna recorría
`Nucleo.process` entero, y el 27-12-2026 se fue una constante con 200 líneas quitadas:
importar no fallaba, fallaba cada consulta. Esta es la que lo habría visto. No gasta API
ni arranca Lean."""
import asyncio
import contextvars

import pytest

from nucleo.core import Nucleo
from nucleo.lean.client import LeanResult, LeanResultStatus as E
from nucleo.llm.client import LLMProvider, LLMResponse

PREGUNTA = "Demuestra que 2 + 2 = 4"
BIEN = "```lean4\nimport Mathlib.Tactic.NormNum\ntheorem dos : 2 + 2 = 4 := by\n  norm_num\n```"
SORRY = "```lean\ntheorem dos : 2 + 2 = 4 := by\n  sorry\n```"
EXPLICA = ("## La demostración\nSe calcula.\n\n## Qué queda demostrado, exactamente\n"
           "Que dos y dos son cuatro.\n\n## Cómo lo comprueba Lean\nCon `norm_num`.")


@pytest.fixture(scope="module")
def nucleo():
    n = Nucleo()
    asyncio.run(n.initialize())
    return n


class _Guion:
    """El modelo contesta por orden; traducir y explicar se reconocen por su prompt."""

    def __init__(self, *formalizaciones):
        self.quedan, self.formaliza, self.explica = list(formalizaciones), [], 0
        self.traduce, self.contextos = 0, []

    async def generate(self, prompt, system=None, **kw):
        if "Pregunta original" in prompt:
            self.explica += 1
            return LLMResponse(content=EXPLICA, model="falso")
        if prompt.startswith("Translate this question"):
            self.traduce += 1
            return LLMResponse(content="Prove that 2 + 2 = 4", model="falso")
        self.formaliza.append(prompt)
        self.contextos.append(kw.get("context"))
        r = self.quedan.pop(0)
        if isinstance(r, Exception):
            raise r
        return LLMResponse(content=r, model="falso")


@pytest.fixture
def corre(nucleo, monkeypatch, tmp_path):
    from nucleo import fidelidad
    from nucleo.memoria_de_pruebas import MemoriaDePruebas
    juicios, compilado = [], []

    async def juzgar(llm, pregunta, codigo):
        return juicios.pop(0) if juicios else (True, "")

    async def check_code(codigo, **kw):
        compilado.append(codigo)
        e = E.SORRY if "sorry" in codigo else E.SUCCESS
        return LeanResult(status=e, output="", messages=[], codigo_verificado=codigo)

    async def sin_cascada(*a, **k):
        return "No se pudo resolver.", 0.3, -0.3, None

    monkeypatch.setattr(fidelidad, "juzgar", juzgar)
    monkeypatch.setattr(nucleo._lean, "check_code", check_code)
    monkeypatch.setattr(nucleo, "_try_solve_sorries", sin_cascada)
    monkeypatch.setattr(nucleo, "_pruebas", MemoriaDePruebas(str(tmp_path / "m.jsonl")))
    from nucleo.graph import codificacion, traductor
    # el traductor local es un modelo de 300 MB: aquí no traduce nadie
    monkeypatch.setattr(traductor, "traducir", lambda texto: None)
    nucleo.__dict__.pop("_traducciones", None)
    monkeypatch.setattr(codificacion, "apuntar", lambda *a, **k: None)

    def _corre(pregunta, *formalizaciones, juez=()):
        juicios[:] = list(juez)
        compilado.clear()
        g = _Guion(*formalizaciones)

        def sesion():
            nucleo.reconfigure_llm("anthropic", "claude-haiku-5-5", "clave-de-mentira", 2048)
            monkeypatch.setattr(nucleo._llm, "generate", g.generate)
            return asyncio.run(nucleo.process(pregunta))
        return contextvars.Context().run(sesion), g, list(compilado)
    return _corre


def _pasos(r):
    return {p["clave"]: p for p in r.metadata["explicabilidad"]["pasos"]}


def test_a_la_primera(corre):
    r, g, _ = corre(PREGUNTA, BIEN)
    m = r.metadata
    assert m["verification_status"] == "verificado" and len(g.formaliza) == 1 and g.explica == 1
    # lo primero: qué se preguntó y qué comprobó Lean, con las palabras del modelo subidas
    i, j, k = (r.content.index(x) for x in ("**Lo que preguntaste**", "Que dos y dos son cuatro.",
                                            "## La demostración"))
    assert i < j < k and r.content.count("Que dos y dos son cuatro.") == 1
    assert "norm_num" in m["codigo_lean"] and "4\nimport" not in m["codigo_lean"]
    assert m["fiel"] is True and m["id_prueba"] and "intentos" not in _pasos(r)
    assert "17 de 20" in _pasos(r)["fidelidad"]["respaldo"]


def test_un_saludo_no_la_deja_sin_lean(corre):
    r, g, compilado = corre("Buenos días, demuestra que 2 + 2 = 4", BIEN)
    assert compilado and r.metadata["verification_status"] == "verificado"


def test_si_queda_en_sorry_lo_intenta_otra_vez(corre):
    r, g, _ = corre(PREGUNTA, SORRY, BIEN)
    assert r.metadata["verification_status"] == "verificado" and len(g.formaliza) == 2
    assert g.explica == 1, "solo se explica el que se entrega"
    assert [i["estado"] for i in r.metadata["intentos"]] == ["SORRY", "SUCCESS"]
    assert "Se entrega el intento 2" in _pasos(r)["intentos"]["detalle"]


def test_el_segundo_va_por_la_otra_via(corre):
    """El prompt corto, tal como se midió: sin nada del grafo ni del sistema."""
    from nucleo.intento import VIA_CORTA
    _, g, _ = corre(PREGUNTA, SORRY, SORRY, SORRY)
    assert g.formaliza[1] == VIA_CORTA % PREGUNTA and g.contextos[1] is None
    assert g.formaliza[0] == g.formaliza[2] != g.formaliza[1] and g.contextos[0]


def test_si_todos_quedan_en_sorry_es_parcial(corre):
    r, g, _ = corre(PREGUNTA, SORRY, SORRY, SORRY)
    assert r.metadata["verification_status"] == "parcial" and len(g.formaliza) == 3
    assert not r.metadata["id_prueba"], "solo se guarda lo que Lean verificó"
    assert "sin demostrar del todo" in r.content


def test_si_no_es_lo_preguntado_se_entrega_con_el_aviso_delante(corre):
    r, g, _ = corre(PREGUNTA, BIEN, BIEN, BIEN, juez=[(False, "habla de otra suma")] * 3)
    assert r.metadata["verification_status"] == "verificado" and len(g.formaliza) == 3
    assert r.content.index("Puede que no sea lo mismo") < r.content.index("## La demostración")
    assert "habla de otra suma" in r.content and r.metadata["fiel"] is False


def test_repetida_no_se_paga_y_lean_la_comprueba_otra_vez(corre):
    corre(PREGUNTA, BIEN)
    r, g, compilado = corre("Hola. " + PREGUNTA + ".")
    assert (g.formaliza, g.explica, g.traduce) == ([], 0, 0) and len(compilado) == 1
    assert r.metadata["verification_status"] == "verificado" and r.metadata["de_memoria"] == "pregunta"
    assert "Lean ha comprobado la prueba otra vez" in r.content and "## La demostración" in r.content
    assert "ya se había demostrado aquí" in _pasos(r)["intentos"]["detalle"]


def test_con_un_no_se_formaliza_de_nuevo_y_se_dice_cual_no_era(corre, nucleo):
    r, _, _ = corre(PREGUNTA, BIEN)
    assert nucleo.opinar(r.metadata["id_prueba"], False)
    r2, g, _ = corre(PREGUNTA, BIEN)
    assert len(g.formaliza) == 1 and "already rejected" in g.formaliza[0]
    assert "theorem dos : 2 + 2 = 4" in g.formaliza[0]


def test_si_falla_el_segundo_se_entrega_el_primero(corre):
    r, _, _ = corre(PREGUNTA, SORRY, RuntimeError("sin saldo"))
    assert r.metadata["verification_status"] == "parcial"
