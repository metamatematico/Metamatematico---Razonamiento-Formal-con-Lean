# -*- coding: utf-8 -*-
"""Qué hipótesis usa cada prueba, dicho por Lean (19-12-2026, `nucleo/lean/hipotesis_usadas.py`).

El revisor de pruebas monta cada paso con lo que tiene delante como ARGUMENTOS, también los
hechos que escribió el propio sistema, y la auditoría de axiomas no distingue si la prueba se
apoya en ellos. Esto sí. Los casos son de respuesta conocida: los que una lectura ingenua del
término cuenta de más (lo que un `casesm` parte y nadie usa, la hipótesis que `subst` o una
inducción arrastran) o de menos (lo partido cuando lo que se demuestra depende de ello:
`h ▸ t`, un `Bool`).
"""
import asyncio
import os
import pathlib
import shutil

import pytest

from nucleo.lean import hipotesis_usadas as hu
from nucleo.lean.client import LeanClient

RAIZ = pathlib.Path(__file__).resolve().parent.parent

CASOS = """import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Tauto
import Mathlib.Tactic.CasesM
import Mathlib.Data.Nat.Basic
import Mathlib.Algebra.BigOperators.Group.Finset.Basic
import Mathlib.Algebra.Group.Even
set_option autoImplicit false

theorem c01_cases_igualdad (a b : ℕ) (h : a = b) (h2 : a = 3) : b = 3 := by cases h; exact h2
theorem c02_triangulo (a b : ℕ) (h : a = b) (h2 : a = 3) : b = 3 := h ▸ h2
theorem c03_conjuncion_que_sobra (p q r : Prop) (h1 : p ∧ q) (h2 : r) : r := by
  casesm* _ ∧ _
  assumption
theorem c04_disyuncion_que_sobra (p q : Prop) (h : p ∨ q) (hq : q) : q := by
  rcases h with h | h
  · exact hq
  · exact hq
theorem c05_disyuncion (p q : Prop) (h : p ∨ q) (hp : p → q) : q := by
  rcases h with h | h
  · exact hp h
  · exact h
theorem c06_bool (b : Bool) (f : Bool → Prop) (h0 : f false) (h1 : f true) : f b := by
  cases b
  · exact h0
  · exact h1
theorem c07_have_que_sobra (p q : Prop) (hp : p) (hq : q) : p := by
  have := hq
  exact hp
theorem c08_let (p q : Prop) (hp : p) (hq : q) : p := (fun _h : q => hp) hq
theorem c09_natural (n : ℕ) (P : ℕ → Prop) (h0 : P 0) (hs : ∀ n, P (n+1)) : P n := by
  cases n
  · exact h0
  · exact hs _
theorem c11_existe_que_sobra (P : ℕ → Prop) (q : Prop) (h : ∃ n, P n) (hq : q) : q := by
  obtain ⟨n, hn⟩ := h
  exact hq
theorem c12_mismo_nombre (p q : Prop) (h1 : p) (h2 : q) : ∀ h1 : p, p ∧ q := by
  intro h1
  exact ⟨h1, h2⟩
theorem c13_subst (a b : ℕ) (h : b = a) (h2 : a = 3) (h3 : b < 5) : b = 3 := by
  subst h
  exact h2
theorem c14_conjuncion (p q : Prop) (h : p ∧ q) : q ∧ p := by
  cases h
  constructor <;> assumption
theorem c15_omega (a b c : ℕ) (h1 : a < b) (h2 : b < c) (h3 : c < 100) : a < c := by omega
theorem c16_linarith (a b c : ℤ) (h1 : a < b) (h2 : b < c) (h3 : c < 100) : a < c := by linarith
theorem c18_tauto (p q r : Prop) (h1 : p → q) (h2 : p) (h3 : r) : q := by tauto
theorem c19_dependiente (p : Prop) (h : p ∨ ¬p) (f : (p ∨ ¬p) → Prop)
    (ha : ∀ x, f (Or.inl x)) (hb : ∀ x, f (Or.inr x)) : f h := by
  cases h with
  | inl x => exact ha x
  | inr x => exact hb x
theorem c21_simp_con_un_lema (n : ℕ) : (0 : ℤ) ≤ (n : ℤ) := by simp
theorem c22_simp_sin_lema (p : Prop) (h : p) : p ∧ True := by simp [h]
theorem c20_sorry (p : Prop) (h : p) : p ∧ p := ⟨h, sorry⟩
theorem c22_igualdad_en_tipo (a b : ℕ) (v : Fin a → ℕ) (h : a = b) (hv : ∀ i, v i = 0)
    (i : Fin b) : v (h ▸ i) = 0 := hv _
-- d, e: lo que se ARRASTRA. La lectura del 19-12 por la mañana contaba de más en diez de estos
theorem d01_arrastrada_sin_uso (n k : ℕ) (h1 : n = 2 * k) (h2 : 0 < n) : n % 2 = 0 := by
  subst h1
  exact Nat.mul_mod_right 2 k
theorem d02_arrastrada_y_usada (n k : ℕ) (h1 : n = 2 * k) (h2 : 0 < n) : 0 < 2 * k := by
  subst h1
  exact h2
theorem d03_dos_veces (a b c : ℕ) (h1 : a = b) (h2 : b = c) (h3 : 0 < a) (h4 : b < 9) (h5 : c = 7) :
    a = 7 := by
  subst h1
  subst h2
  exact h5
theorem d04_igualdad_que_sobra (a b : ℕ) (h1 : a = b) (h2 : 0 < a) (p : Prop) (hp : p) : p := by
  subst h1
  exact hp
theorem d05_induccion_sin_uso (n m : ℕ) (h1 : 0 < n) (h2 : m = 0) : m * n = 0 := by
  induction n with
  | zero => rfl
  | succ k ih => rw [h2, Nat.zero_mul]
theorem d06_induccion_con_uso (n : ℕ) (h1 : 0 < n) (h2 : n < 9) : ∃ k, n = k + 1 := by
  induction n with
  | zero => exact absurd h1 (Nat.lt_irrefl 0)
  | succ k ih => exact ⟨k, rfl⟩
theorem d07_rfl_en_el_patron (n : ℕ) (h1 : ∃ k, n = 2 * k) (h2 : 0 < n) (h3 : n < 9) :
    n % 2 = 0 := by
  obtain ⟨k, rfl⟩ := h1
  exact Nat.mul_mod_right 2 k
theorem d08_una_nombra_a_otra (n : ℕ) (h1 : 0 < n) (h2 : (⟨n, h1⟩ : {m : ℕ // 0 < m}) = ⟨3, by decide⟩)
    (h3 : n < 9) : n = 3 := congrArg Subtype.val h2
theorem d09_la_conclusion_la_nombra (n : ℕ) (h1 : 0 < n) (h2 : n < 9) :
    (⟨n, h1⟩ : {m : ℕ // 0 < m}).1 = n := rfl
theorem d10_match (p q r : Prop) (h1 : p ∧ q) (h2 : r) : r := match h1 with | ⟨_, _⟩ => h2
theorem d11_or_elim (p q r : Prop) (h1 : p ∨ q) (h2 : p → r) (h3 : r) : r :=
  Or.elim h1 h2 (fun _ => h3)
theorem d12_or_elim_de_verdad (p q r : Prop) (h1 : p ∨ q) (h2 : p → r) (h3 : q → r) : r :=
  Or.elim h1 h2 h3
theorem d13_lema_de_al_lado (p q : Prop) (hp : p) (hq : q) : p := hp
theorem d14_usa_el_lema (p q : Prop) (h1 : p) (h2 : q) : p := d13_lema_de_al_lado p q h1 h2
theorem d15_omega_tras_subst (a b c : ℕ) (h1 : a = b) (h2 : 0 < a) (h3 : a < c) : b < c := by
  subst h1
  omega
theorem d16_dato_con_hipotesis (p : Prop) [Decidable p] (a b : ℕ) (h1 : a = b) (h2 : p) :
    (if p then a else 0) = b := by
  rw [if_pos h2]; exact h1
theorem d17_byCases_una_basta (p r : Prop) (h1 : p → r) (h2 : r) : r := by
  by_cases h : p
  · exact h1 h
  · exact h2
theorem d18_el_tipo_de_la_rama (n : ℕ) (v : ℕ → Prop) (h1 : n = 0 ∨ n = 1) (h2 : v 0) (h3 : v 1)
    (h4 : v 2) : v n := by
  rcases h1 with rfl | rfl
  · exact h2
  · exact h3
theorem d19_absurdo (a b : ℕ) (h1 : a = b) (h2 : a ≠ b) (h3 : 0 < a) : False := by
  subst h1
  exact h2 rfl
theorem d20_induccion_fuerte (n : ℕ) (h1 : 0 < n) (p : Prop) (hp : p) : p := by
  induction n using Nat.strong_induction_on with
  | _ n ih => exact hp
theorem d21_simp_at (a b : ℕ) (h1 : a = b) (h2 : b = 0) (h3 : a + b < 5) : a + 0 = 0 := by
  simp only [Nat.add_zero]
  rw [h1, h2]
theorem d22_ramas_distintas (a b : ℕ) (h1 : a = b ∨ a = 0) (h2 : 0 < a) (h3 : b < 9) : a < 9 := by
  rcases h1 with h | h
  · subst h; exact h3
  · exact absurd h (Nat.pos_iff_ne_zero.mp h2)
theorem e01_induccion_y_la_hi (P : ℕ → Prop) (n : ℕ) (h1 : 0 < n) (h2 : n < 9) (h3 : P 1)
    (h4 : ∀ k, P (k+1) → P (k+2)) : P n := by
  induction n with
  | zero => exact absurd h1 (Nat.lt_irrefl 0)
  | succ k ih =>
    rcases Nat.eq_zero_or_pos k with h | h
    · subst h; exact h3
    · obtain ⟨j, rfl⟩ : ∃ j, k = j + 1 := ⟨k - 1, by omega⟩
      exact h4 j (ih (by omega) (by omega))
theorem e02_la_hi_pide_lo_que_nadie_usa (f : ℕ → ℕ) (n : ℕ) (h1 : n < 100) (h0 : f 0 = 0)
    (hs : ∀ k, f (k+1) = f k) : f n = 0 := by
  induction n with
  | zero => exact h0
  | succ k ih => rw [hs, ih (by omega)]
theorem e03_le_induction (f : ℕ → ℕ) (n : ℕ) (hn : 1 ≤ n) (h9 : 0 < n) (h1 : f 1 = 0)
    (hs : ∀ k, f (k+1) = f k) : f n = 0 := by
  induction n, hn using Nat.le_induction with
  | base => exact h1
  | succ k hk ih => rw [hs, ih (by omega)]
theorem e04_finset (s : Finset ℕ) (f : ℕ → ℕ) (h1 : s.card < 9) (h2 : ∀ x, f x = 0) :
    ∑ x ∈ s, f x = 0 := by
  induction s using Finset.induction_on with
  | empty => rfl
  | insert a s ha ih =>
    rw [Finset.sum_insert ha, h2, ih (by rw [Finset.card_insert_of_notMem ha] at h1; omega)]
theorem e05_arrastra_dos_y_usa_una (n m : ℕ) (h1 : n = m) (h2 : 0 < n) (h3 : n < 9) : m < 9 := by
  subst h1
  exact h3
theorem e06_fuerte_con_carga (P : ℕ → Prop) (n : ℕ) (h1 : 0 < n) (h2 : n < 50)
    (h3 : ∀ k, (∀ j < k, 0 < j → P j) → P k) : P n := by
  induction n using Nat.strong_induction_on with
  | _ n ih => exact h3 n (fun j hj hp => ih j hj hp (by omega))
theorem e07_paridad (n : ℕ) (h1 : Even n) (h2 : 0 < n) (h3 : n ≠ 7) : Even (n + 2) := by
  obtain ⟨k, rfl⟩ := h1
  exact ⟨k + 1, by omega⟩
theorem e08_casos_anidados (p q r : Prop) (a b c : ℕ) (h1 : a = b ∧ b = c) (h2 : 0 < a) (h3 : a < 5)
    (h4 : p ∨ q) (hp : p → r) (hq : q → r) : r ∧ c < 5 := by
  obtain ⟨rfl, rfl⟩ := h1
  rcases h4 with h | h
  · exact ⟨hp h, h3⟩
  · exact ⟨hq h, h3⟩
"""
ESPERO = {
    "c01_cases_igualdad": {"h", "h2"}, "c02_triangulo": {"h", "h2"},
    "c03_conjuncion_que_sobra": {"h2"}, "c04_disyuncion_que_sobra": {"hq"},
    "c05_disyuncion": {"h", "hp"}, "c06_bool": {"h0", "h1"}, "c07_have_que_sobra": {"hp"},
    "c08_let": {"hp"}, "c09_natural": {"h0", "hs"}, "c11_existe_que_sobra": {"hq"},
    "c12_mismo_nombre": {"h2"}, "c13_subst": {"h", "h2"}, "c14_conjuncion": {"h"},
    "c15_omega": {"h1", "h2"}, "c16_linarith": {"h1", "h2"}, "c18_tauto": {"h1", "h2"},
    "c19_dependiente": {"h", "ha", "hb"}, "c22_igualdad_en_tipo": {"hv", "h"},
    "d01_arrastrada_sin_uso": {"h1"}, "d02_arrastrada_y_usada": {"h1", "h2"},
    "d03_dos_veces": {"h1", "h2", "h5"}, "d04_igualdad_que_sobra": {"hp"},
    "d05_induccion_sin_uso": {"h2"}, "d06_induccion_con_uso": {"h1"},
    "d07_rfl_en_el_patron": {"h1"}, "d08_una_nombra_a_otra": {"h1", "h2"},
    "d09_la_conclusion_la_nombra": {"h1"}, "d10_match": {"h2"}, "d11_or_elim": {"h3"},
    "d12_or_elim_de_verdad": {"h1", "h2", "h3"}, "d13_lema_de_al_lado": {"hp"},
    "d14_usa_el_lema": {"h1"}, "d15_omega_tras_subst": {"h1", "h3"},
    "d16_dato_con_hipotesis": {"h1", "h2"}, "d17_byCases_una_basta": {"h2"},
    "d18_el_tipo_de_la_rama": {"h1", "h2", "h3"}, "d19_absurdo": {"h1", "h2"},
    "d20_induccion_fuerte": {"hp"}, "d21_simp_at": {"h1", "h2"},
    "d22_ramas_distintas": {"h1", "h2", "h3"},
    # h2 (n < 9) no hace falta, pero llega a la hipótesis de inducción a través de dos
    # sustituciones: la lectura la cuenta. De más, nunca de menos
    "e01_induccion_y_la_hi": {"h1", "h2", "h3", "h4"},
    "e02_la_hi_pide_lo_que_nadie_usa": {"h0", "hs"}, "e03_le_induction": {"hn", "h1", "hs"},
    "e04_finset": {"h2"}, "e05_arrastra_dos_y_usa_una": {"h1", "h3"},
    "e06_fuerte_con_carga": {"h3"}, "e07_paridad": {"h1"},
    "e08_casos_anidados": {"h1", "h3", "h4", "hp", "hq"}}


class TestLeer:

    def test_lee_lo_que_escribe_la_orden(self):
        d = hu.leer([{"data": "NLE-HIP paso_p1 := OK | [2:h1, 5:lema_2]"},
                     "NLE-HIP paso_p2 := SORRY | []", {"data": "otra cosa"}, "NLE-HIP-FIN"])
        assert d["completa"]
        assert d["teoremas"] == {
            "paso_p1": {"sorry": False, "cota": False, "usadas": [(2, "h1"), (5, "lema_2")]},
            "paso_p2": {"sorry": True, "cota": False, "usadas": []}}

    def test_la_cota_se_dice(self):
        """El núcleo no aceptó la prueba recortada: van todas las que aparecen."""
        t = hu.leer(["NLE-HIP a := OK COTA | [0:h]", "NLE-HIP-FIN"])["teoremas"]["a"]
        assert t == {"sorry": False, "cota": True, "usadas": [(0, "h")]}

    def test_sin_la_marca_final_no_esta_completa(self):
        assert hu.leer(["NLE-HIP paso_p1 := OK | [0:h1]"])["completa"] is False
        assert hu.leer(None) == {"completa": False, "teoremas": {}}

    def test_reconoce_sus_mensajes_y_no_los_de_otros(self):
        assert hu.es_de_la_orden("NLE-HIP-FIN") and hu.es_de_la_orden(" NLE-HIP x := OK | []")
        assert not hu.es_de_la_orden("unused variable `h`")


def test_la_orden_solo_va_si_se_pide():
    """Va la última, detrás de la auditoría: si falla, ningún veredicto cambia."""
    import inspect
    assert inspect.signature(LeanClient.check_code).parameters["hipotesis"].default is False
    fuente = (RAIZ / "nucleo" / "lean" / "client.py").read_text(encoding="utf-8")
    assert fuente.index("texto += \"\\n\" + _RANGOS") < fuente.index(
        "texto += \"\\n\" + _hipotesis_usadas.ORDEN")


def _hay_lean():
    lake = LeanClient(project_path=RAIZ).lean_path
    return bool(shutil.which(lake) or os.path.exists(lake))


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_lo_que_dice_lean_de_casos_de_respuesta_conocida():
    """Un compilado (~15 s). Por el camino de verdad: `check_code(hipotesis=True)`."""
    r = asyncio.run(LeanClient(project_path=RAIZ).check_code(CASOS, fiel=True, hipotesis=True))
    assert r.hipotesis.get("completa"), "la orden no llegó al final"
    t = r.hipotesis["teoremas"]
    # los argumentos de delante; en c12 la prueba introduce otro que también se llama h1
    delante = {"c12_mismo_nombre": 4}
    visto = {k: {n for i, n in t[k]["usadas"] if i < delante.get(k, 99)} for k in ESPERO}
    assert visto == ESPERO
    assert (4, "h1") in t["c12_mismo_nombre"]["usadas"], "el sitio distingue los dos h1"
    assert t["c20_sorry"]["sorry"] and not t["c05_disyuncion"]["sorry"]
    # y no es palabra de la lectura: el núcleo comprobó cada teorema sin lo que sobra
    assert not [k for k in t if t[k]["cota"]]
    # LOS LEMAS QUE `simp` GUARDA CON OTRO NOMBRE (`X._simp_1`) salen como X, con su módulo:
    # si no, una prueba con un teorema de Mathlib parecía pura lógica
    from nucleo.revisor.dependencias import solo_logica
    suyas = r.constantes["declaraciones"]["c21_simp_con_un_lema"]["prueba"]
    assert not [n for n in suyas if "._simp_" in n and not n.startswith("c21")]
    assert [n for n in suyas if r.constantes["modulos"].get(n, "").startswith("Mathlib.")
            or n.startswith(("Int.", "Nat."))]
    assert not solo_logica("c21_simp_con_un_lema", r.constantes)
    assert solo_logica("c22_simp_sin_lema", r.constantes)


# ═══════════════════════════════════════════════════════════════════════════
# DAR NOMBRE NO ES AFIRMAR (`revisor/decidir.py`: `dar_nombre`, `con_su_definicion`)
# ═══════════════════════════════════════════════════════════════════════════
#: (cuántos objetos, enunciado). Lo que solo da nombre a algo
NOMBRAN = [
    (1, "(n : ℕ) : ∃ (L : ℕ), L = n * n"),
    (1, ": ∃ (g : ℝ → ℝ), ∀ x, g x = x ^ 2"),
    (1, ": ∃ (S : Set ℝ), ∀ x, x ∈ S ↔ 0 < x"),
    (1, "(f : ℕ → ℕ) (N : ℕ) : ∃ (S : Set ℕ), S = {n | f n ≤ N}"),
    (2, "(x : ℝ) : ∃ (a : ℝ) (b : ℝ), a = x ∧ b = x + 1"),
    (1, ": ∃ (P : ℕ → Prop), ∀ n, P n ↔ Even n"),
    (1, ": ∃ (g : ℤ → ℤ), ∀ t : ℤ, g t = (if t % 4 = 0 ∨ t % 4 = 1 then 1 else -1)"),
    (2, "(n : ℤ) : ∃ (u : ℤ) (v : ℤ), u = n + 1 ∧ v = u * 2"),
    (1, ": ∃ (g : ℕ → ℕ → ℕ), ∀ a b, g a b = a + 2 * b"),
    (1, "(f g : ℝ → ℝ) : ∃ (h : ℝ → ℝ), h = fun x => f x - g x"),
    (2, "(f : ℝ → ℝ) : ∃ (A : Set ℝ) (m : ℝ), A = {x | f x = 0} ∧ m = sInf A"),
    (1, "(V : Set ℕ) (f : ℕ → ℝ) : ∃ (S : ℕ → ℝ), ∀ e, e ∈ V → S e = f e"),
    (1, "(x : ℝ) : ∃ (a : ℝ), x + 1 = a"),
    (1, "(T : ℕ → Prop) (c : ℕ) : ∃ (P : ℕ → Prop), ∀ t : ℕ, P t ↔ ((T t ∧ 2 < t) ∨ t = c)")]
#: y lo que además afirma algo, sea cierto (`∃ C, x ≤ C`) o no
AFIRMAN = [
    (1, "(m : ℤ) : ∃ (r : ℤ), m = 2 * r"),
    (1, "(S : Set ℕ) : ∃ (n₀ : ℕ), n₀ ∈ S ∧ ∀ m ∈ S, m ≤ n₀"),
    (2, "(r n : ℤ) : ∃ (s : ℤ) (t : ℤ), r = 2 * s + 1 ∧ n = 2 * t + 1"),
    (1, "(x : ℝ) : ∃ (y : ℝ), y = x ^ 2 ∧ x < y"),
    (1, "(x : ℝ) : ∃ (k : ℕ), x = k"),
    (1, "(A B : ℝ) : ∃ (c : ℝ), c = A ∧ c = B"),
    (1, "(A B : ℝ → ℝ) : ∃ (g : ℝ → ℝ), ∀ x, g x = A x ∧ g x = B x"),
    (1, ": ∃ (δ : ℝ), 0 < δ"),
    (1, "(x : ℝ) : ∃ (C : ℝ), x ≤ C"),
    (2, "(b : ℕ) (m : ℕ) : ∃ (u : ℕ) (r : ℕ), m = b * u + r ∧ r < b"),
    (1, "(x : ℕ) : ∃ (C : ℕ), x ≤ C"),
    (1, "(f : ℝ → ℝ) : ∃ (a : ℕ → ℝ), ∀ x, f x = a 0 + a 1 * x"),
    (1, "(A : ℝ) : ∃ (y : ℝ), y = A ∧ y ≠ 0")]
#: afirman algo cierto: la definición hace de testigo y lo demás se demuestra
CIERTAS = [
    (1, "(n : ℤ) : ∃ (m : ℤ), m = n ^ 2 + 1 ∧ 0 < m"),
    (1, "(x : ℝ) (h : 1 < x) : ∃ (y : ℝ), y = x - 1 ∧ 0 < y"),
    (2, "(f : ℝ → ℝ) : ∃ (g : ℝ → ℝ) (c : ℝ), (∀ x, g x = f x ^ 2) ∧ c = 1 ∧ (∀ x, 0 ≤ g x) "
        "∧ 0 < c"),
    (1, "(a b : ℕ) (h : a < b) : ∃ (d : ℕ), a + d = b ∧ d = b - a"),
    (1, "(n k : ℤ) (h : n = 2 * k) : ∃ (r : ℤ), n = 2 * r"),
    (2, "(e : ℝ) (he : 0 < e) : ∃ (a b : ℝ), a = e / 2 ∧ b = a / 2 ∧ 0 < b")]
#: y algo falso, o que no sale de lo que hay
FALSAS = [
    (1, "(x : ℝ) : ∃ (y : ℝ), y = x ^ 2 ∧ x < y"), (1, "(m : ℤ) : ∃ (r : ℤ), m = 2 * r"),
    (1, "(n : ℤ) : ∃ (m : ℤ), m = n ^ 2 - 1 ∧ 0 < m"),
    (1, "(A B : ℝ) : ∃ (c : ℝ), c = A ∧ c = B"),
    (1, "(S : Set ℕ) : ∃ (n₀ : ℕ), n₀ ∈ S ∧ ∀ m ∈ S, m ≤ n₀"),
    (2, "(m b : ℕ) : ∃ (u r : ℕ), m = b * u + r ∧ r < b")]


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_dar_nombre_y_afirmar_no_son_lo_mismo():
    """Un compilado (~20 s) con las mismas tácticas que usa el revisor, cada una en su teorema,
    que es como las lanza: tienen que dar error justo los que afirman y los falsos."""
    from nucleo.revisor.decidir import con_su_definicion, dar_nombre
    lineas = ["import Mathlib.Data.Real.Basic", "import Mathlib.Data.Set.Basic",
              "import Mathlib.Data.Real.Archimedean", "import Mathlib.Algebra.Group.Even",
              "import Mathlib.Tactic.Ring", "import Mathlib.Tactic.Linarith",
              "import Mathlib.Tactic.NormNum", "import Mathlib.Tactic.Positivity",
              "set_option autoImplicit false", ""]
    empieza, fallan = [], set()
    for pre, casos, tac, cierra in (("nombra", NOMBRAN, dar_nombre, True),
                                    ("afirma", AFIRMAN, dar_nombre, False),
                                    ("cierta", CIERTAS, con_su_definicion, True),
                                    ("falsa", FALSAS, con_su_definicion, False)):
        for i, (n, enunciado) in enumerate(casos, 1):
            quien = "%s_%d" % (pre, i)
            fallan |= set() if cierra else {quien}
            empieza.append((len(lineas) + 1, quien))
            lineas += ["theorem %s %s := by" % (quien, enunciado)] + [
                "  " + x for x in tac(n).split("\n")]
            if tac is con_su_definicion:        # y en una línea, como va dentro de un `first`
                empieza.append((len(lineas) + 1, quien + "_f"))
                fallan |= set() if cierra else {quien + "_f"}
                lineas.append("theorem %s_f %s := by first | (%s; done) | (exfalso; done)"
                              % (quien, enunciado, tac(n).replace("\n", "; ")))
    r = asyncio.run(LeanClient(project_path=RAIZ).check_code("\n".join(lineas) + "\n", fiel=True))
    con_error = {max(x for x in empieza if x[0] <= m["pos"]["line"])[1]
                 for m in r.messages if m.get("severity") == "error"}
    assert con_error == fallan
