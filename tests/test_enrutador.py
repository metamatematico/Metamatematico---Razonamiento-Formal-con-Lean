# -*- coding: utf-8 -*-
"""Que hacer con cada consulta: verificar el codigo que trae, o responderla.

Lo decidia el co-regulador tactico buscando PALABRAS como subcadenas —`lean`,
`simp`, `sorry`…—, y se equivocaba en las dos direcciones: «grupo simple» o
«anillo booleano» pasaban por codigo, y el codigo escrito con `example` pasaba
por pregunta (una lista de excepciones pensada para «dame un ejemplo»), con lo
que el modelo lo reescribia en vez de que Lean verificara lo que el alumno
escribio. Medido sobre 2 732 textos de prosa y 1 096 de codigo: 66 y 364
errores (data/enrutador_por_forma.json).

Ahora lo decide la FORMA (`nucleo/lean/codigo.py`), y la red de co-reguladores
se quito el 22-10-2026: medida, no cambiaba ninguna decision ni el grafo.
"""
import io
import json

import pytest

from nucleo.lean.codigo import codigo_lean, trae_codigo_lean
from nucleo.rutas import RAIZ, dato


class TestLaProsaNoEsCodigo:

    @pytest.mark.parametrize("texto", [
        "Demuestra que todo grupo simple de orden 60 es isomorfo a A5",
        "Prove that every finite boolean ring is commutative",
        "Simplifica la expresión (x^2-1)/(x-1)",
        "Demuestra que el complejo simplicial es contráctil",
        "Calcula el valor de la integral por el método simplex",
        "Dame un ejemplo de grupo no abeliano",
        "Prove the following lemma: every group of prime order is cyclic.",
        "For example (see below), let x := 2 and compute x^2.",
        "Theorem: every finite integral domain is a field. Prove it.",
        "Formaliza en Lean 4 el teorema de Lagrange",
    ])
    def test_no_se_toma_por_codigo(self, texto):
        assert not trae_codigo_lean(texto), texto


class TestElCodigoSeReconocePorSuForma:

    @pytest.mark.parametrize("texto", [
        "theorem t (n : ℕ) : n + 0 = n := by\n  sorry",
        "```lean\nexample : 2 + 2 = 4 := by norm_num\n```",
        "```lean4\n#check Nat.Prime\n```",
        "Ayúdame con esta prueba: example (a b : ℕ) : a + b = b + a := by ring",
        "¿Por qué falla esto?\n\nlemma foo (x : ℝ) (h : 0 < x) : 0 < x ^ 2 := by\n  positivity",
        "#check Nat.Prime",
        # codigo ROTO sigue siendo codigo: que lo diga Lean, no el modelo
        "theorem t (Nat.choose 9 2) = 36 := by norm_num",
    ])
    def test_se_toma_por_codigo(self, texto):
        assert trae_codigo_lean(texto), texto

    def test_la_prosa_de_alrededor_no_va_al_verificador(self):
        c = codigo_lean("Ayúdame con esta prueba: example (a b : ℕ) : a + b = b + a := by ring")
        assert c == "example (a b : ℕ) : a + b = b + a := by ring"

    def test_los_imports_de_delante_van_con_el_codigo(self):
        c = codigo_lean("Revisa esto:\nimport Mathlib\nopen Real\n\ntheorem t : (0:ℝ) < 1 := by norm_num")
        assert c.startswith("import Mathlib") and c.endswith("by norm_num")

    def test_un_bloque_lean_va_entero(self):
        assert codigo_lean("mira:\n```lean\n#eval 2 + 2\n```\ngracias") == "#eval 2 + 2"


def test_la_medicion_da_cero_errores_en_todos_los_bancos():
    """La guardia de la medicion: si alguien cambia la regla y empeora un
    banco, `python -m scripts.enrutador_por_forma` lo escribe y esto falla."""
    p = dato("enrutador_por_forma.json")
    if not p.exists():
        pytest.skip("falta data/enrutador_por_forma.json")
    d = json.load(io.open(p, encoding="utf-8"))
    malos = {b: v["nuevo"] for clase in d.values() for b, v in clase.items() if v["nuevo"]}
    assert not malos, malos


def test_el_nucleo_enruta_por_la_forma_y_sin_co_reguladores():
    """`process` decide con `trae_codigo_lean` sobre lo que escribio el
    alumno, y `_assist_lean` verifica el codigo que extrae `codigo_lean`, no
    el texto entero."""
    import inspect
    from nucleo.core import Nucleo
    proceso = inspect.getsource(Nucleo.process)
    asistir = inspect.getsource(Nucleo._assist_lean)
    assert "trae_codigo_lean(self._consulta_original)" in proceso
    assert "codigo_lean(original)" in asistir
    assert not (RAIZ / "nucleo" / "mes" / "co_regulators.py").exists()
    assert "_cr_network" not in inspect.getsource(Nucleo)


def test_a_lean_llega_el_codigo_del_alumno_y_no_su_traduccion():
    """El codigo pegado sin comillas pasa por el traductor, cuyo tokenizador
    deja `ℕ` en `N`: Lean recibia «example (a b : N) …» y contestaba que no
    sabe sumar en `N` (22-10-2026, probando el enrutador de punta a punta).
    La traduccion va escrita a mano, como en test_traduccion_no_apaga_lean:
    lo que se comprueba es de donde sale el codigo, no el traductor."""
    import asyncio
    from types import SimpleNamespace
    from nucleo.core import Nucleo

    original = "Ayúdame con esta prueba: example (a b : ℕ) : a + b = b + a := by omega"
    traducida = "Help me with this test: example (a b : N) : a + b = b + a := by omega"
    llegado = []

    class Lean:
        async def check_code(self, code, **k):
            llegado.append(code)
            return SimpleNamespace(is_success=True)

    class Modelo:
        is_demo = False

        async def generate(self, *a, **k):
            return SimpleNamespace(content="")

    n = Nucleo.__new__(Nucleo)
    n._consulta_original = original
    n._lean, n._llm, n._graph = Lean(), Modelo(), None
    n._find_relevant_context = lambda *a, **k: {}
    n._record_lean_experience = lambda *a, **k: None
    r = asyncio.run(Nucleo._assist_lean(n, traducida))
    assert llegado == ["example (a b : ℕ) : a + b = b + a := by omega"]
    assert "(a b : ℕ)" in r.content
