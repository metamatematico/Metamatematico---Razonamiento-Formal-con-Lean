-- DosCategorias.lean: que lo que llamamos «las dos categorías» lo son, y de
-- qué tipo. Aquí lo general; las instancias con los datos reales están en
-- `Verdad/LasDosCategorias.lean` y `Verdad/JerarquiaCategoria.lean`.
import Mathlib.CategoryTheory.Category.Preorder
import Mathlib.CategoryTheory.Skeletal
import Mathlib.Combinatorics.Quiver.Path
import Mathlib.Logic.Relation

/-!
# Dos categorías: de qué tipo es cada una

`SkillCategory.lean` decía que el grafo es una categoría con un teorema que
demuestra `True`: no demostraba nada. Aquí se dice qué estructura es y se
demuestra.

## 1. Un grafo con rango: la categoría de un orden parcial

Un grafo finito cuyas aristas suben un `rango` (un número que crece en cada
arista: el certificado de que no hay ciclos) genera, por cierre
reflexivo-transitivo, un **orden parcial**. Y un orden parcial es una
categoría (`Preorder.smallCategory` de Mathlib) de un tipo preciso:

* **delgada**: entre dos objetos hay a lo sumo una flecha;
* **esquelética**: dos objetos isomorfos son el mismo.

Es el tipo de las dos lecturas de nuestro grafo —el orden de estudio y el de
Lean— y el de la jerarquía de clases de Mathlib.

## 2. Un grafo con etiquetas: la categoría de firmas

Si las aristas llevan etiquetas (las construcciones: `H_*`, `anillo-matrices`),
un morfismo de `a` a `b` es la FIRMA de un camino: la lista de etiquetas por
las que pasa. Componer es concatenar. Es una categoría, cociente de la
categoría libre de caminos por «misma firma», y en general **no es delgada**:
dos caminos con firmas distintas son morfismos distintos. Es la `K` de
`nucleo/graph/multiplicidad_declarada.py`.

## 3. Lo que no se alcanza

Un conjunto cerrado hacia arriba por las aristas que contiene a `a` y no a `b`
demuestra que `b` no está por encima de `a`. Es como se demuestra que una
asignación de objetos NO es un funtor.
-/

namespace MetamathProver.DosCategorias

open CategoryTheory

/-! ## 1. La categoría de un orden parcial -/

/-- Un grafo finito con un rango que crece en cada arista. -/
structure GrafoOrdenado where
  /-- cuántos objetos -/
  n : ℕ
  /-- las aristas, como pares de índices -/
  aristas : List (ℕ × ℕ)
  /-- el rango: el certificado de que no hay ciclos -/
  rango : ℕ → ℕ
  /-- cada arista sube el rango -/
  sube : ∀ e ∈ aristas, rango e.1 < rango e.2

namespace GrafoOrdenado

variable (G : GrafoOrdenado)

/-- Los objetos: `Fin n`. -/
def Obj : Type := Fin G.n

/-- Hay arista de `a` a `b`. -/
def arista (a b : G.Obj) : Prop :=
  ((a : Fin G.n).val, (b : Fin G.n).val) ∈ G.aristas

/-- Que haya arista se decide mirando la lista. -/
instance (a b : G.Obj) : Decidable (G.arista a b) := by
  unfold arista; infer_instance

/-- `a ≤ b`: hay un camino de `a` a `b`. -/
def menor (a b : G.Obj) : Prop := Relation.ReflTransGen G.arista a b

/-- A lo largo de un camino el rango no baja, y si el camino no es vacío sube. -/
theorem menor_rango {a b : G.Obj} (h : G.menor a b) :
    a = b ∨ G.rango (a : Fin G.n).val < G.rango (b : Fin G.n).val := by
  induction h with
  | refl => exact Or.inl rfl
  | tail _ hbc ih =>
    right
    have hs := G.sube _ hbc
    rcases ih with rfl | hlt
    · exact hs
    · exact lt_trans hlt hs

/-- **Es un orden parcial.** Reflexivo y transitivo por construcción;
antisimétrico por el rango. -/
instance ordenParcial : PartialOrder G.Obj where
  le := G.menor
  le_refl _ := Relation.ReflTransGen.refl
  le_trans _ _ _ := Relation.ReflTransGen.trans
  le_antisymm a b h₁ h₂ := by
    rcases G.menor_rango h₁ with h | h
    · exact h
    · rcases G.menor_rango h₂ with h' | h'
      · exact h'.symm
      · exact absurd (lt_trans h h') (lt_irrefl _)

/-- **Es una categoría**: la del orden parcial. -/
instance categoriaDelOrden : SmallCategory G.Obj := Preorder.smallCategory G.Obj

/-- **Delgada**: entre dos objetos hay a lo sumo una flecha. -/
theorem delgada (a b : G.Obj) (f g : a ⟶ b) : f = g := Subsingleton.elim f g

/-- **Esquelética**: dos objetos isomorfos son el mismo. -/
theorem esqueletica : Skeletal G.Obj := fun _ _ ⟨e⟩ =>
  le_antisymm (leOfHom e.hom) (leOfHom e.inv)

/-- Una arista es una flecha de la categoría. -/
theorem flecha_de_arista {a b : G.Obj} (h : G.arista a b) : Nonempty (a ⟶ b) :=
  ⟨homOfLE (Relation.ReflTransGen.single h)⟩

/-! ## 3. Lo que no se alcanza -/

/-- Si un conjunto contiene a `a`, no contiene a `b` y es cerrado hacia arriba
por las aristas, entonces `b` no está por encima de `a`: no hay flecha. -/
theorem no_alcanza (S : ℕ → Bool) (cerrado : ∀ e ∈ G.aristas, S e.1 = true → S e.2 = true)
    {a b : G.Obj} (ha : S (a : Fin G.n).val = true) (hb : S (b : Fin G.n).val = false) :
    ¬ G.menor a b := by
  intro h
  have arriba : ∀ {c : G.Obj}, G.menor a c → S (c : Fin G.n).val = true := by
    intro c hc
    induction hc with
    | refl => exact ha
    | tail _ hbc ih => exact cerrado _ hbc ih
  rw [arriba h] at hb
  exact Bool.noConfusion hb

/-- La otra cara: todo lo que está por encima de `a` cae en cualquier conjunto
cerrado hacia arriba que contenga a `a`. Con una tabla de «lo que está por
encima» que `decide` comprueba cerrada, `menor` se lee como un `Bool`. -/
theorem alcanza_en (S : ℕ → Bool) (cerrado : ∀ e ∈ G.aristas, S e.1 = true → S e.2 = true)
    {a b : G.Obj} (ha : S (a : Fin G.n).val = true) (h : G.menor a b) :
    S (b : Fin G.n).val = true := by
  induction h with
  | refl => exact ha
  | tail _ hbc ih => exact cerrado _ hbc ih

end GrafoOrdenado

/-! ## 2. La categoría de firmas -/

section Firmas

universe u v w

variable {V : Type u} [Quiver.{v} V] {L : Type w}

/-- La firma de un camino: las etiquetas por las que pasa, en orden. -/
def firma (lab : ∀ {a b : V}, (a ⟶ b) → List L) {a : V} : ∀ {b : V}, Quiver.Path a b → List L
  | _, .nil => []
  | _, .cons p e => firma lab p ++ lab e

@[simp] theorem firma_nil (lab : ∀ {a b : V}, (a ⟶ b) → List L) {a : V} :
    firma lab (Quiver.Path.nil : Quiver.Path a a) = [] := rfl

@[simp] theorem firma_cons (lab : ∀ {a b : V}, (a ⟶ b) → List L) {a b c : V}
    (p : Quiver.Path a b) (e : b ⟶ c) : firma lab (p.cons e) = firma lab p ++ lab e := rfl

theorem firma_comp (lab : ∀ {a b : V}, (a ⟶ b) → List L) {a b c : V}
    (p : Quiver.Path a b) (q : Quiver.Path b c) :
    firma lab (p.comp q) = firma lab p ++ firma lab q := by
  induction q with
  | nil => simp
  | cons q e ih => simp [ih]

/-- Los objetos de la categoría de firmas: los del grafo. -/
def Firmas (_lab : ∀ {a b : V}, (a ⟶ b) → List L) : Type u := V

/-- **La categoría de firmas.** Un morfismo de `a` a `b` es la firma de algún
camino de `a` a `b`; componer es concatenar. -/
instance categoriaDeFirmas (lab : ∀ {a b : V}, (a ⟶ b) → List L) :
    Category.{w} (Firmas lab) where
  Hom a b := {w : List L // ∃ p : @Quiver.Path V _ a b, firma lab p = w}
  id _ := ⟨[], ⟨.nil, firma_nil lab⟩⟩
  comp f g := ⟨f.1 ++ g.1, by
    obtain ⟨p, hp⟩ := f.2
    obtain ⟨q, hq⟩ := g.2
    exact ⟨p.comp q, by rw [firma_comp, hp, hq]⟩⟩
  id_comp f := Subtype.ext (List.nil_append _)
  comp_id f := Subtype.ext (List.append_nil _)
  assoc f g h := Subtype.ext (List.append_assoc _ _ _)

/-- El morfismo que da un camino: su firma. -/
def deCamino (lab : ∀ {a b : V}, (a ⟶ b) → List L) {a b : Firmas lab}
    (p : @Quiver.Path V _ a b) : a ⟶ b :=
  Subtype.mk (firma lab p) ⟨p, rfl⟩

/-- Dos caminos con firmas distintas dan morfismos distintos: la categoría de
firmas no es delgada en cuanto dos construcciones distintas van entre los
mismos objetos. -/
theorem no_delgada_si_firmas_distintas (lab : ∀ {a b : V}, (a ⟶ b) → List L)
    {a b : Firmas lab} (p q : @Quiver.Path V _ a b) (h : firma lab p ≠ firma lab q) :
    deCamino lab p ≠ deCamino lab q :=
  fun e => h (congrArg Subtype.val e)

end Firmas

end MetamathProver.DosCategorias
