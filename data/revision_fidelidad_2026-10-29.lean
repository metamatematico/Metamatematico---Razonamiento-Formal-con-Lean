import Mathlib

/-! # La revisión de fidelidad del usuario, comprobada en Lean (29-10-2026) -/

open Topology Filter CategoryTheory

universe u

/-! ## #3 · Artin 13.4.10: el enunciado literal es falso, por p = 2 y r = 0 -/
example : (2 : ℕ).Prime ∧ (2 : ℕ) = 2 ^ 0 + 1 ∧ ¬ ∃ k : ℕ, (2 : ℕ) = 2 ^ (2 ^ k) + 1 := by
  refine ⟨Nat.prime_two, by norm_num, ?_⟩
  rintro ⟨k, hk⟩
  have h1 : 2 ≤ 2 ^ (2 ^ k) :=
    calc 2 = 2 ^ 1 := by norm_num
      _ ≤ 2 ^ (2 ^ k) := Nat.pow_le_pow_right (by norm_num) Nat.one_le_two_pow
  omega

/-! ## #9 · Rudin 4.8b: falso tal cual; basta E = ∅ (o cualquier E finito) -/
example : ¬ (∀ E : Set ℝ, Bornology.IsBounded E →
    ∃ f : ℝ → ℝ, UniformContinuous f ∧ ¬ Bornology.IsBounded (f '' E)) := by
  intro h
  obtain ⟨f, -, hf⟩ := h ∅ Bornology.isBounded_empty
  exact hf (by simp)

-- y en general (Rudin 4.8a): uniformemente continua lleva acotados en acotados
example (E : Set ℝ) (hE : Bornology.IsBounded E) (f : ℝ → ℝ) (hf : UniformContinuous f) :
    Bornology.IsBounded (f '' E) :=
  ((hE.isCompact_closure.totallyBounded.subset subset_closure).image hf).isBounded

/-! ## #10 · Artin 10.7.10: falso tal cual por M = ⊤ (la hipótesis se cumple en vacío) -/
example : (∀ x : ℤ, x ∉ (⊤ : Ideal ℤ) → IsUnit x) ∧ ¬ (⊤ : Ideal ℤ).IsMaximal :=
  ⟨fun _ hx => absurd Submodule.mem_top hx, fun h => h.ne_top rfl⟩

/-! ## #13 · caso-22: `ComplexShape.up` sube de grado, así que es COHOMOLOGÍA;
y el enunciado formal es trivial: basta G i := H^i(K) -/
example (i j : ℤ) : (ComplexShape.up ℤ).Rel i j ↔ i + 1 = j := Iff.rfl

example (R : Type u) [Ring R] (K : HomologicalComplex (ModuleCat.{u} R) (ComplexShape.up ℤ))
    [∀ i : ℤ, K.HasHomology i] :
    ∃ G : GradedObject ℤ (ModuleCat.{u} R), ∀ i : ℤ, Nonempty (G i ≅ K.homology i) :=
  ⟨fun i => K.homology i, fun _ => ⟨Iso.refl _⟩⟩

/-! ## #16 · Munkres 28.5: «toda sucesión tiene un punto de aglomeración» ES la
compacidad numerable, en CUALQUIER espacio topológico (sin T1). Lo que necesita
T1 es la compacidad por puntos límite, que es otra noción. -/
def NumerablementeCompacto (X : Type*) [TopologicalSpace X] : Prop :=
  ∀ U : ℕ → Set X, (∀ n, IsOpen (U n)) → (⋃ n, U n) = Set.univ →
    ∃ N, (⋃ n ∈ Finset.range N, U n) = Set.univ

theorem numerablementeCompacto_iff (X : Type*) [TopologicalSpace X] :
    NumerablementeCompacto X ↔ ∀ x : ℕ → X, ∃ p : X, ∀ U ∈ 𝓝 p, ∃ᶠ n in atTop, x n ∈ U := by
  constructor
  · intro hc x
    by_contra hno
    push_neg at hno
    have hcover : (⋃ N, (closure (x '' Set.Ici N))ᶜ) = Set.univ := by
      apply Set.eq_univ_of_forall
      intro p
      obtain ⟨U, hU, hfreq⟩ := hno p
      rw [Filter.eventually_atTop] at hfreq
      obtain ⟨N, hN⟩ := hfreq
      refine Set.mem_iUnion.2 ⟨N, fun hp => ?_⟩
      obtain ⟨y, hyU, m, hm, rfl⟩ := mem_closure_iff_nhds.1 hp U hU
      exact hN m hm hyU
    obtain ⟨N, hN⟩ := hc (fun N => (closure (x '' Set.Ici N))ᶜ)
      (fun _ => isClosed_closure.isOpen_compl) hcover
    have hxN : x N ∈ ⋃ n ∈ Finset.range N, (closure (x '' Set.Ici n))ᶜ := by
      rw [hN]; exact Set.mem_univ _
    obtain ⟨n, hn, hxn⟩ := Set.mem_iUnion₂.1 hxN
    exact hxn (subset_closure ⟨N, Set.mem_Ici.2 (Finset.mem_range.1 hn).le, rfl⟩)
  · intro hs U hU hcover
    by_contra hno
    push_neg at hno
    have hx : ∀ N, ∃ y, y ∉ ⋃ n ∈ Finset.range N, U n := fun N => by
      by_contra h
      push_neg at h
      exact hno N (Set.eq_univ_of_forall h)
    choose x hx using hx
    obtain ⟨p, hp⟩ := hs x
    have hpU : p ∈ ⋃ n, U n := by rw [hcover]; exact Set.mem_univ p
    obtain ⟨m, hm⟩ := Set.mem_iUnion.1 hpU
    obtain ⟨n, hn, hxn⟩ := Filter.frequently_atTop.1 (hp (U m) ((hU m).mem_nhds hm)) (m + 1)
    exact hx n (Set.mem_iUnion₂.2 ⟨m, Finset.mem_range.2 (by omega), hxn⟩)

/-! ## #17 · caso-21: `IsAffine (Spec R)` es una instancia de Mathlib -/
example (R : CommRingCat) : AlgebraicGeometry.IsAffine (AlgebraicGeometry.Spec R) := inferInstance

/-! ## #18 · caso-20: el enunciado FIEL (es un cuerpo) está en Mathlib, por Wedderburn;
la formalización probó solo el anillo de división -/
example (R : Type*) [Ring R] [Finite R] [NoZeroDivisors R] [Nontrivial R] : IsField R := by
  haveI := NoZeroDivisors.to_isDomain R
  exact Finite.isDomain_to_isField R

#print axioms numerablementeCompacto_iff
