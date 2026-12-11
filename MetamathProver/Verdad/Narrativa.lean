import Mathlib

/-!
# La narrativa conjuntista, mostrada en Lean

El estudiante aprende matemáticas en la narrativa de conjuntos: todo es un
conjunto, un objeto unido a su complemento completa el universo, ZFC es el
suelo. Lean construye sobre otra cosa —universos, tipos de función dependientes
y tipos inductivos, con un núcleo de lógica intuicionista—, y el propio Lean
declara en su preludio el axioma de elección (`Classical.choice`), del que el
propio Lean deduce en `Init/Classical.lean` el tercero excluido (`Classical.em`,
por el teorema de Diaconescu). Mathlib lo usa con libertad.

Este fichero no cambia una narrativa por otra: MUESTRA la conjuntista dentro de
Lean. Cada hecho de esa narrativa es aquí un teorema, y `#print axioms` (lo
lanza `scripts/narrativa_en_lean.py`, fuera de `lake build`) dice de cada uno
si su prueba pasa por `Classical.choice`, que es por donde entra el tercero
excluido. Dice lo que la prueba USA, no lo que el enunciado necesita. Las pruebas son
mínimas a propósito: las de Mathlib pasan casi siempre por estructuras
clásicas, y su lista de axiomas diría «clásico» incluso de lo que no lo es.

Entra en la compilación por defecto: si Mathlib cambia y un hecho deja de
valer, `lake build` falla con su nombre. `scripts/narrativa_en_lean.py` lee de
aquí los enunciados y pide a Lean los axiomas de cada uno.
-/

namespace MetamathProver.Narrativa

/-! ## Los conjuntos de cada día son predicados -/

/-- Un conjunto de elementos de `α` ES un predicado sobre `α`: `Set α` es
`α → Prop`. -/
theorem conjunto_es_predicado (α : Type) : Set α = (α → Prop) := rfl

/-- Pertenecer es cumplir el predicado: `x ∈ s` es `s x`. -/
theorem pertenecer_es_cumplir {α : Type} (s : Set α) (x : α) : (x ∈ s) = s x := rfl

/-! ## El complemento, y dónde entra el tercero excluido -/

/-- Un objeto y su complemento no se cortan: `s ∩ sᶜ = ∅`. -/
theorem inter_compl_vacio {α : Type} (s : Set α) : s ∩ sᶜ = ∅ :=
  Set.ext fun _ => Iff.intro (fun h => h.2 h.1) (fun h => False.elim h)

/-- Un objeto unido a su complemento completa el universo: `s ∪ sᶜ = univ`.
Para cada `x` hace falta saber que `x ∈ s ∨ x ∉ s`: el tercero excluido. -/
theorem union_compl_universo {α : Type} (s : Set α) : s ∪ sᶜ = Set.univ :=
  Set.ext fun x => Iff.intro (fun _ => trivial) (fun _ => Classical.em (x ∈ s))

/-- Todo conjunto está dentro del complemento de su complemento: `s ⊆ sᶜᶜ`. -/
theorem sub_compl_compl {α : Type} (s : Set α) : s ⊆ sᶜᶜ := by
  intro x h hn
  exact hn h

/-- El complemento del complemento es el conjunto: `sᶜᶜ = s`. La otra
inclusión es la doble negación, que es clásica. -/
theorem compl_compl_es {α : Type} (s : Set α) : sᶜᶜ = s :=
  Set.ext fun _ => Iff.intro (fun h => Classical.byContradiction fun hn => h hn)
    (fun h hn => hn h)

/-! ## ZFC dentro de Lean: sus axiomas son teoremas sobre `ZFSet` -/

/-- Extensionalidad: dos conjuntos con los mismos elementos son iguales. -/
theorem zfc_extensionalidad {x y : ZFSet} (h : ∀ z, z ∈ x ↔ z ∈ y) : x = y :=
  ZFSet.ext h

/-- Conjunto vacío: nada pertenece a `∅`. -/
theorem zfc_vacio (x : ZFSet) : x ∉ (∅ : ZFSet) :=
  ZFSet.notMem_empty x

/-- Par: los elementos de `{y, z}` son `y` y `z`. -/
theorem zfc_par {x y z : ZFSet} : x ∈ ({y, z} : ZFSet) ↔ x = y ∨ x = z :=
  ZFSet.mem_pair

/-- Unión: los elementos de `⋃₀ x` son los elementos de los elementos de `x`. -/
theorem zfc_union {x y : ZFSet} : y ∈ ZFSet.sUnion x ↔ ∃ z ∈ x, y ∈ z :=
  ZFSet.mem_sUnion

/-- Partes: los elementos de `𝒫 x` son los subconjuntos de `x`. -/
theorem zfc_partes {x y : ZFSet} : y ∈ x.powerset ↔ y ⊆ x :=
  ZFSet.mem_powerset

/-- Separación: de `x` se separan los elementos que cumplen `p`. -/
theorem zfc_separacion {p : ZFSet → Prop} {x y : ZFSet} :
    y ∈ ZFSet.sep p x ↔ y ∈ x ∧ p y :=
  ZFSet.mem_sep

/-- Reemplazo: la imagen de `x` por una función definible es un conjunto. -/
theorem zfc_reemplazo {f : ZFSet → ZFSet} [ZFSet.Definable₁ f] {x y : ZFSet} :
    y ∈ ZFSet.image f x ↔ ∃ z ∈ x, f z = y :=
  ZFSet.mem_image

/-- Infinito: hay un conjunto que contiene a `∅` y es cerrado por sucesor. -/
theorem zfc_infinito :
    (∅ : ZFSet) ∈ ZFSet.omega ∧ ∀ {n : ZFSet}, n ∈ ZFSet.omega → insert n n ∈ ZFSet.omega :=
  ⟨ZFSet.omega_zero, ZFSet.omega_succ⟩

/-- Regularidad: todo conjunto no vacío tiene un elemento disjunto de él. -/
theorem zfc_regularidad (x : ZFSet) (h : x ≠ ∅) : ∃ y ∈ x, x ∩ y = ∅ :=
  ZFSet.regularity x h

end MetamathProver.Narrativa
