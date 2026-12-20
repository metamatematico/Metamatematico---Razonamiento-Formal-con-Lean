# -*- coding: utf-8 -*-
"""Lo que el texto llama constante y en Lean puede cambiar (19-12-2026,
`nucleo/revisor/cuantificadores.py`).

«|a_n| ≤ C, con C independiente de n» escrito `∃ C, |a n| ≤ C`, con `n` fijada antes, es
trivial: C = |a n|. Salía «✅ Se sigue», y lo que el texto afirma se había perdido al pasarlo.
"""
import json
from dataclasses import asdict

import pytest

from nucleo.revisor import cuantificadores as cuan
from nucleo.revisor import documento as doc
from nucleo.revisor import presentar as pre

R, N = "ℝ", "ℕ"
SUC = ("a", "ℕ → ℝ")


@pytest.mark.parametrize("texto,prop,declaradas,sale", [
    # lo que tiene que avisar
    ("Existe una constante C tal que |f(x)| ≤ C", "∃ C : ℝ, |f x| ≤ C",
     [("f", "ℝ → ℝ"), ("x", R)], [("C", ["x"], False)]),
    ("a constant C with |a_n| ≤ C", "∀ n : ℕ, ∃ C : ℝ, |a n| ≤ C", [SUC], [("C", ["n"], False)]),
    ("a constant C independent of n with |a_n| ≤ C", "∃ C : ℝ, |a n| ≤ C * b",
     [SUC, ("n", N), ("b", R)], [("C", ["n"], True)]),
    ("la diferencia no depende de n", "∃ C : ℝ, a n - a 0 = C * n", [SUC, ("n", N)],
     [("C", ["n"], True)]),
    ("las funciones están uniformemente acotadas", "∃ M : ℝ, ∀ x, |f n x| ≤ M",
     [("f", "ℕ → ℝ → ℝ"), ("n", N)], [("M", ["n"], False)]),
    ("y hay una constante", "P ∧ (Q → ∃ C : ℝ, 0 < C ∧ t ≤ C)", [("t", R)], [("C", ["t"], False)]),
    # y lo que no: el «para todo» va dentro
    ("Existe una constante C tal que |f(x)| ≤ C para todo x", "∃ C : ℝ, ∀ x, |f x| ≤ C",
     [("f", "ℝ → ℝ")], []),
    ("the bound does not depend on n", "∃ C : ℝ, ∀ n : ℕ, |a n| ≤ C * b", [SUC, ("b", R)], []),
    ("las funciones están uniformemente acotadas", "∃ M : ℝ, ∀ n x, |f n x| ≤ M",
     [("f", "ℕ → ℝ → ℝ")], []),
    # en «uniformemente continua», δ depende de ε con razón
    ("Como f es uniformemente continua, existe δ > 0 con |f x − f y| < ε",
     "∃ δ > 0, ∀ x y : ℝ, |x - y| < δ → |f x - f y| < ε", [("f", "ℝ → ℝ"), ("ε", R)], []),
    ("f_n converge uniformemente: existe N", "∃ N : ℕ, ∀ n ≥ N, ∀ x, |f n x - g x| < ε",
     [("ε", R), ("f", "ℕ → ℝ → ℝ")], []),
    # «constante» dicho de otra cosa
    ("f es constante", "∃ c : ℝ, ∀ x, f x = c", [("f", "ℝ → ℝ")], []),
    ("La sucesión es eventualmente constante", "∃ N : ℕ, ∀ m ≥ N, s m = s N",
     [("s", "ℕ → ℕ"), ("k", N)], []),
    ("un polinomio no constante tiene una raíz", "∃ z : ℂ, P.eval z = 0",
     [("P", "Polynomial ℂ")], []),
    ("La constante de Lipschitz es a lo sumo 1", "∃ K ≤ 1, LipschitzWith K f",
     [("f", "ℝ → ℝ")], []),
    # sin la palabra no se dice nada
    ("n = 2k para algún k", "∃ k : ℤ, n = 2 * k", [("n", "ℤ")], []),
    ("", "", [], [])])
def test_que_puede_cambiar(texto, prop, declaradas, sale):
    assert cuan.que_puede_cambiar(texto, prop, declaradas) == sale


@pytest.mark.parametrize("prop,si", [
    ("∃ L : ℕ, L = n * n", True), ("∃ g : ℝ → ℝ, ∀ x, g x = x ^ 2", True), ("∃ k : ℤ, n = k", True),
    ("∃ S : Set ℝ, ∀ x, x ∈ S ↔ 0 < x", True), ("∃ (a : ℝ) (b : ℝ), a = x ∧ b = x + 1", True),
    ("∀ t : ℝ, 0 < t → ∃ d : ℝ, d = t / 2", True),
    ("∃ (S : Set ℕ), S = {n | f n = 0}", True), ("∃ (b : ℝ) (a : ℝ), b = a + 1 ∧ a = x", True),
    ("∃ (g : ℤ → ℤ), ∀ t : ℤ, g t = (if t % 4 = 0 then 1 else -1)", True),
    ("∃ (u : ℝ → ℝ) (v : ℝ → ℝ), (∀ x, u x = x ^ 2) ∧ ∀ x, v x = u x + 1", True),
    ("∃ (P : ℕ → Prop), ∀ n, P n ↔ Even n", True), ("∃ (S : ℕ → ℝ), ∀ e, e ∈ V → S e = f e", True),
    ("∃ c : ℝ, c = 2 ∧ c = 3", False), ("∃ (a : ℝ) (b : ℝ), a = b + 1 ∧ b = a - 1", False),
    ("∃! x : ℝ, x = 2", False), ("∃ C : ℝ, x <= C", False), ("∃ y : ℝ, y = x ^ 2 ∧ x < y", False),
    ("∃ (a : ℕ → ℝ), ∀ x, f x = a 0 + a 1 * x", False), ("∃ (g : ℝ → ℝ), ∀ x, g (x + 1) = x", False),
    ("∃ C : ℝ, |x| ≤ C", False), ("∃ g : ℝ → ℝ, g 2 = 5", False), ("∃ k : ℤ, n = 2 * k", False),
    ("∃ (a : ℝ) (b : ℝ), a = x ∧ a ≤ b", False), ("∃ C : ℝ, C = C", False), ("x = 2", False)])
def test_dar_nombre_no_es_afirmar(prop, si):
    from nucleo.revisor.formal import da_nombre
    assert da_nombre(prop) is si


def test_lo_que_ligan():
    from nucleo.revisor.formal import ligadas
    assert ligadas("∀ (f : ℝ → (ℕ → ℝ)) (z w : Celda)") == [
        ("f", "ℝ → (ℕ → ℝ)"), ("z", "Celda"), ("w", "Celda")]
    assert ligadas("∃ δ > 0") == [("δ", "")] == ligadas("∃ δ ∈ (S : Set ℝ)")


def _prueba(afirma, prop, conclusion=("la sucesión está acotada", "∃ M : ℝ, |a n| ≤ M")):
    """Un paso, con lo que diría Lean: se sigue usando h1 y un teorema de Mathlib."""
    from nucleo.revisor.formal import declaracion, leer_respuesta as lf, pegamento
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.lectura import leer_respuesta as ll
    from tests.test_revisor_dependencias import _resultado
    from nucleo.revisor.texto import dictaminar
    lect = ll(json.dumps({
        "enunciado": {"hipotesis": [{"id": "h1", "dice": "a_n ≥ 0"}], "conclusion": conclusion[0]},
        "pasos": [{"id": "p1", "clase": "afirma", "afirma": afirma, "usa": ["h1"]}]}))
    f = lf(json.dumps({
        "variables": [{"nombre": "a", "tipo": "ℕ → ℝ"}, {"nombre": "n", "tipo": "ℕ"}],
        "hipotesis": [{"id": "h1", "prop": "∀ k, 0 ≤ a k"}], "conclusion": conclusion[1],
        "pasos": [{"id": "p1", "prop": prop}]}), lect)
    dd = {"p1": Decision("p1", "se_sigue", "nlinarith", certificado=True,
                         declaracion=asdict(declaracion(lect, f, "p1"))),
          "pegamento": Decision("pegamento", "se_sigue", "tauto", certificado=True,
                                declaracion=asdict(pegamento(lect, f)))}
    r = dictaminar(_resultado(dd, {"p1": ["h1"], "pegamento": ["c_p1"]}, calcula=("p1",)),
                   lect, f, dd)
    return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
            "decisiones": {k: asdict(d) for k, d in dd.items()}}


class TestLoQueSeDice:

    def test_si_el_texto_niega_que_dependa_no_es_bien_hecha(self):
        r = _prueba("|a_n| ≤ C con C una constante independiente de n", "∃ C : ℝ, |a n| ≤ C + 1")
        assert r["veredicto_prueba"] == "sin_decidir"
        dicho = ("En p1, tu texto dice que no depende de n, y en Lean C se elige después y puede "
                 "depender: eso no está comprobado.")
        assert dicho in pre.frases_del_resumen(r)
        assert "puede depender" in next(x for x in pre.pasos(r) if x["id"] == "p1")["por_que"]
        res = doc.resumen([({"titulo": "Lema"}, r)])
        assert any("el texto dice que no depende de n" in x for _t, x in doc.para_revisar(res))

    def test_si_el_texto_no_lo_niega_se_avisa_y_no_se_juzga(self):
        r = _prueba("|a_n| ≤ C para una constante C", "∃ C : ℝ, |a n| ≤ C + 1")
        assert r["veredicto_prueba"] == "bien_hecha"
        assert "puede cambiar con n" in next(
            x for x in pre.pasos(r) if x["id"] == "p1")["por_que"]
        assert doc.fila({}, r)["cambian"] == {}

    def test_con_el_para_todo_dentro_no_hay_nada_que_decir(self):
        r = _prueba("|a_n| ≤ C con C una constante independiente de n", "∃ C : ℝ, ∀ n, |a n| ≤ C")
        assert r["veredicto_prueba"] == "bien_hecha"
        assert "depende" not in r["resumen"]

    def test_tambien_en_el_enunciado(self):
        r = _prueba("a_n ≤ a_n + 1", "a n ≤ a n + 1",
                    ("|a_n| ≤ M con M independiente de n", "∃ M : ℝ, |a n| ≤ M"))
        # salía «verdadero» con un «Ojo» detrás: lo que Lean demostró no es eso
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "no_decidido")
        assert ("lo que hay escrito en Lean dice menos que el tuyo. Tu enunciado dice que no "
                "depende de n") in r["resumen"]
        assert any("En la conclusión" in x for x in pre.enunciado(r)["avisos"])

    def test_un_objeto_de_otro_paso_tambien_va_delante(self):
        from nucleo.revisor.formal import leer_respuesta as lf
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [], "conclusion": "fin"}, "pasos": [
            {"id": "p1", "clase": "sea", "afirma": "sea t un real"},
            {"id": "p2", "clase": "define", "afirma": "sea C la constante 2t"},
            {"id": "p3", "clase": "afirma", "afirma": "hay una constante K ≥ t", "usa": ["p1"]}]}))
        f = lf(json.dumps({"variables": [], "hipotesis": [], "conclusion": "True", "pasos": [
            {"id": "p1", "prop": "", "nuevas": [{"nombre": "t", "tipo": "ℝ"}]},
            {"id": "p2", "prop": "C = 2 * t", "nuevas": [{"nombre": "C", "tipo": "ℝ"}]},
            {"id": "p3", "prop": "∃ K : ℝ, t ≤ K"}]}), lect)
        assert cuan.de_la_prueba(lect, f) == {"p3": [("K", ["t"], False)]}, (
            "«sea C = 2t» ya dice de qué depende")
