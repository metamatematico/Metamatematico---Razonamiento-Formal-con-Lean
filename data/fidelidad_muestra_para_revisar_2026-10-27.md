# Fidelidad: revisión a mano (27-10-2026)

Para cada consulta, ¿el enunciado de Lean dice **lo mismo** que la consulta?
Marca **F** (fiel) o **I** (infiel; una frase de por qué ayuda) en la línea
«Tu juicio». El dictamen del juez no está aquí a propósito.

## 1 · `Rudin|exercise_4_1a`

**Consulta:** Supón que $f$ es una función real definida en $\mathbb{R}$ que satisface $\lim_{h \rightarrow 0} f(x + h) - f(x - h) = 0$ para todo $x \in \mathbb{R}$. Demuestra que $f$ no tiene por qué ser continua.

```lean
theorem exists_limit_zero_not_continuous : ∃ f : ℝ → ℝ, (∀ x : ℝ, Filter.Tendsto (fun h : ℝ => f (x + h) - f (x - h)) (𝓝 0) (𝓝 0)) ∧ ¬ Continuous f
```

Tu juicio: F

## 2 · `Axler|exercise_1_2`

**Consulta:** Demuestra que $\frac{-1 + \sqrt{3}i}{2}$ es una raíz cúbica de 1 (es decir, que su cubo es igual a 1).

```lean
theorem cube_root_of_unity_complex : ((-1 + ((Real.sqrt 3 : ℝ) : ℂ) * Complex.I) / 2) ^ 3 = 1
```

Tu juicio: F

## 3 · `Artin|exercise_13_4_10`

**Consulta:** Demuestra que si un entero primo $p$ tiene la forma $2^r+1$, entonces en realidad tiene la forma $2^{2^k}+1$.

```lean
theorem not_fermat_form_of_two_pow_add_one : ¬ (∀ p r : ℕ, p.Prime → p = 2 ^ r + 1 → ∃ k : ℕ, p = 2 ^ (2 ^ k) + 1)
```

Tu juicio: I — Lean niega la afirmación; la consulta pide demostrarla (el universal es falso por p = 2, r = 0)

## 4 · `Axler|exercise_5_12`

**Consulta:** Supón que $T \in \mathcal{L}(V)$ es tal que todo vector de $V$ es un vector propio de $T$. Demuestra que $T$ es un múltiplo escalar del operador identidad.

```lean
import Mathlib.Analysis.CStarAlgebra.Classes
import Mathlib.Topology.Algebra.Module.LinearMap
import Mathlib.Algebra.Module.Defs
import Mathlib.Algebra.Module.LinearMap.Defs
import Mathlib.LinearAlgebra.Matrix.Defs
import Mathlib.Analysis.Analytic.IsolatedZeros
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Tactic.Positivity
import Mathlib.Ta
```

Tu juicio: I — no hay enunciado: solo imports truncados

## 5 · `Munkres|exercise_22_2a`

**Consulta:** Sea $p: X \rightarrow Y$ una aplicación continua. Demuestra que si existe una aplicación continua $f: Y \rightarrow X$ tal que $p \circ f$ es igual a la aplicación identidad de $Y$, entonces $p$ es una aplicación cociente.

```lean
theorem continuous_section_isQuotientMap {X Y : Type*} [TopologicalSpace X] [TopologicalSpace Y] (p : X → Y) (hp : Continuous p) (f : Y → X) (hf : Continuous f) (h : p ∘ f = id) : Topology.IsQuotientMap p
```

Tu juicio: F

## 6 · `Ireland-Rosen|exercise_1_31`

**Consulta:** Demuestra que 2 es divisible por $(1+i)^{2}$ en $\mathbb{Z}[i]$.

```lean
theorem gaussian_two_dvd_one_add_i_sq : (⟨1, 1⟩ : GaussianInt) ^ 2 ∣ (2 : GaussianInt)
```

Tu juicio: F

## 7 · `caso-15`

**Consulta:** Demuestra que un espacio métrico compacto es completo

```lean
theorem compact_metric_is_complete {α : Type*} [MetricSpace α] [CompactSpace α] : CompleteSpace α
```

Tu juicio: F

## 8 · `caso-04`

**Consulta:** Demuestra que el orden de un elemento divide al orden del grupo

```lean
theorem order_dvd_card_group {G : Type*} [Group G] [Fintype G] (x : G) : orderOf x ∣ Fintype.card G
```

Tu juicio: F

## 9 · `Rudin|exercise_4_8b`

**Consulta:** Sea $E$ un conjunto acotado en $R^{1}$. Demuestra que existe una función real $f$ tal que $f$ es uniformemente continua y no es acotada en $E$.

```lean
theorem bounded_set_no_unbounded_uniform_continuous : ¬ (∀ E : Set ℝ, Bornology.IsBounded E → ∃ f : ℝ → ℝ, UniformContinuous f ∧ ¬ Bornology.IsBounded (f '' E))
```

Tu juicio: I — Lean niega la afirmación (es falsa con E finito)

## 10 · `Artin|exercise_10_7_10`

**Consulta:** Sea $R$ un anillo y sea $M$ un ideal de $R$. Supón que todo elemento de $R$ que no está en $M$ es una unidad de $R$. Demuestra que $M$ es un ideal maximal y que, además, es el único ideal maximal de $R$.

```lean
theorem not_every_unit_ideal_maximal_unique : ¬ (∀ (R : Type) [CommRing R] (M : Ideal R), (∀ x : R, x ∉ M → IsUnit x) → (M.IsMaximal ∧ ∀ N : Ideal R, N.IsMaximal → N = M))
```

Tu juicio: I — Lean niega la afirmación (falla con M = R)

## 11 · `Dummit-Foote|exercise_1_6_11`

**Consulta:** Sean $A$ y $B$ grupos. Demuestra que $A \times B \cong B \times A$.

```lean
theorem prod_comm_iso_group (A : Type u) (B : Type v) [Group A] [Group B] : Nonempty (A × B ≃* B × A)
```

Tu juicio: F

## 12 · `Axler|exercise_6_3`

**Consulta:** Demuestra que $\left(\sum_{j=1}^{n} a_{j} b_{j}\right)^{2} \leq\left(\sum_{j=1}^{n} j a_{j}{ }^{2}\right)\left(\sum_{j=1}^{n} \frac{b_{j}{ }^{2}}{j}\right)$ para todos los números reales $a_{1}, \ldots, a_{n}$ y $b_{1}, \ldots, b_{n}$.

```lean
theorem sum_weighted_cauchy_schwarz (n : ℕ) (a b : ℕ → ℝ) : (∑ j ∈ Finset.Icc 1 n, a j * b j) ^ 2 ≤ (∑ j ∈ Finset.Icc 1 n, (j : ℝ) * a j ^ 2) * (∑ j ∈ Finset.Icc 1 n, b j ^ 2 / (j : ℝ))
```

Tu juicio: F

## 13 · `caso-22`

**Consulta:** Demuestra que la cohomología de un complejo es un objeto graduado

```lean
theorem homology_is_graded_object (R : Type u) [Ring R] (K : HomologicalComplex (ModuleCat.{u} R) (ComplexShape.up ℤ)) [∀ i : ℤ, K.HasHomology i] : ∃ G : GradedObject ℤ (ModuleCat.{u} R), ∀ i : ℤ, Nonempty (G i ≅ K.homology i)
```

Tu juicio: F

## 14 · `caso-16`

**Consulta:** Demuestra que la unión de dos conjuntos abierto es abierto

```lean
theorem union_of_two_open_is_open {X : Type*} [TopologicalSpace X] (U V : Set X) (hU : IsOpen U) (hV : IsOpen V) : IsOpen (U ∪ V)
```

Tu juicio: F

## 15 · `Rudin|exercise_3_2a`

**Consulta:** Demuestra que $\lim_{n \rightarrow \infty}\sqrt{n^2 + n} -n = 1/2$.

```lean
import Mathlib.Order.Filter.AtTopBot.Defs
import Mathlib.Order.Filter.Defs
import Mathlib.Topology.UniformSpace.Cauchy
import Mathlib.Data.Real.Basic
import Mathlib.NumberTheory.Real.Irrational
import Mathlib.RingTheory.PowerSeries.Basic
import Mathlib.Algebra.Field.GeomSum
import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.
```

Tu juicio: I — no hay enunciado: solo imports truncados

## 16 · `Munkres|exercise_28_5`

**Consulta:** Demuestra que X es numerablemente compacto si y sólo si toda sucesión encajada $C_1 \supset C_2 \supset \cdots$ de conjuntos cerrados no vacíos de X tiene intersección no vacía.

```lean
theorem countably_compact_iff_nested_closed (X : Type*) [TopologicalSpace X] : (∀ x : ℕ → X, ∃ p : X, ∀ U ∈ nhds p, ∃ᶠ n in Filter.atTop, x n ∈ U) ↔ (∀ C : ℕ → Set X, (∀ n, (C n).Nonempty ∧ IsClosed (C n)) → (∀ n, C (n + 1) ⊆ C n) → (⋂ n, C n).Nonempty)
```

Tu juicio: I — usa «toda sucesión tiene punto de acumulación» en vez de compacto numerable

## 17 · `caso-21`

**Consulta:** Demuestra que toda variedad afín es un esquema

```lean
theorem affine_variety_is_scheme (R : CommRingCat.{u}) : IsAffine (Spec R)
```

Tu juicio: I — IsAffine (Spec R) es trivial; no captura «toda variedad afín es un esquema»

## 18 · `caso-20`

**Consulta:** Demuestra que todo anillo finito sin divisores de cero es un cuerpo

```lean
theorem finite_noZeroDivisors_has_inverse (R : Type*) [Ring R] [Finite R] [NoZeroDivisors R] [Nontrivial R] : ∀ a : R, a ≠ 0 → ∃ b : R, a * b = 1 ∧ b * a = 1
```

Tu juicio: F

## 19 · `Rudin|exercise_5_3`

**Consulta:** Supón que $g$ es una función real sobre $R^{1}$, con derivada acotada (digamos $\left|g^{\prime}\right| \leq M$ ). Fija $\varepsilon>0$ y define $f(x)=x+\varepsilon g(x)$. Demuestra que $f$ es inyectiva si $\varepsilon$ es suficientemente pequeño.

```lean
theorem injective_of_small_perturbation (g : ℝ → ℝ) (hg : Differentiable ℝ g) (M : ℝ) (hM : ∀ x, |deriv g x| ≤ M) : ∃ ε0 : ℝ, 0 < ε0 ∧ ∀ ε : ℝ, 0 < ε → ε < ε0 → Function.Injective (fun x : ℝ => x + ε * g x)
```

Tu juicio: F

## 20 · `caso-02`

**Consulta:** Demuestra que un grupo de orden primo es cíclico

```lean
theorem prime_order_group_isCyclic {G : Type*} [Group G] [Finite G] {p : ℕ} [Fact p.Prime] (h : Nat.card G = p) : IsCyclic G
```

Tu juicio: F
