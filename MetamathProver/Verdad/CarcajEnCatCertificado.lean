import Mathlib
import MetamathProver.Verdad.Comprension
import MetamathProver.CategoryFoundations.CarcajEnCat

/-!
# El carcaj en `Cat`, certificado

GENERADO por `scripts/carcaj_en_cat.py`: no se edita a mano.

Grafo 367 nodos / 1687 morfismos (huella 10e5efafaddfd4f4), 2026-10-29.

Lo que el censo afirma de cada concepto y de cada flecha, para que Lean lo
vuelva a comprobar en cada compilación: qué categoría es la comprensión de qué
clase (`afirma_comprension`), qué flechas son una instancia sobre el mismo
portador, cuáles un funtor que vive sobre `Type` y cuáles un funtor sin más.
Al final, la traducción: la parte del carcaj que tiene categoría en `Cat`,
como un funtor desde su categoría de caminos hasta `Catᵒᵖ`.
-/

open CategoryTheory Opposite

namespace MetamathProver.Verdad.CarcajEnCatCertificado

/-! ## La comprensión de cada concepto -/

afirma_comprension "AddCommGrpCat" "AddCommGroup"
afirma_comprension "CommRingCat" "CommRing"
afirma_comprension "CommSemiRingCat" "CommSemiring"
afirma_comprension "FintypeCat" "Fintype"
afirma_comprension "GrpCat" "Group"
afirma_comprension "GrpWithZero" "GroupWithZero"
afirma_comprension "MeasCat" "MeasurableSpace"
afirma_comprension "MonCat" "Monoid"
afirma_comprension "PartOrd" "PartialOrder"
afirma_comprension "RingCat" "Ring"
afirma_comprension "SemiRingCat" "Semiring"
afirma_comprension "Semigrp" "Semigroup"
afirma_comprension "TopCat" "TopologicalSpace"

/-! ## Clase 1: la misma estructura sobre el mismo portador -/

-- abelian-groups → ring-theory
example (α : Type) [Ring α] : AddCommGroup α := inferInstance
-- commutative-algebra → field-theory
example (α : Type) [Field α] : CommRing α := inferInstance
-- division-rings → field-theory
example (α : Type) [Field α] : DivisionRing α := inferInstance
-- group-theory → abelian-groups
example (α : Type) [CommGroup α] : Group α := inferInstance
-- group-theory → ring-theory
example (α : Type) [Ring α] : SubNegMonoid α := inferInstance
-- monoids → group-theory
example (α : Type) [Group α] : Monoid α := inferInstance
-- monoids → monoids-with-zero
example (α : Type) [MonoidWithZero α] : Monoid α := inferInstance
-- monoids-with-zero → division-rings
example (α : Type) [DivisionRing α] : MonoidWithZero α := inferInstance
-- monoids-with-zero → semirings
example (α : Type) [Semiring α] : MonoidWithZero α := inferInstance
-- ring-theory → commutative-algebra
example (α : Type) [CommRing α] : Ring α := inferInstance
-- ring-theory → division-rings
example (α : Type) [DivisionRing α] : Ring α := inferInstance
-- ring-theory → field-theory
example (α : Type) [Field α] : Ring α := inferInstance
-- semigroups → monoids
example (α : Type) [Monoid α] : Semigroup α := inferInstance
-- semirings → ring-theory
example (α : Type) [Ring α] : Semiring α := inferInstance

/-! ## Los funtores que viven sobre `Type` (clases 1 y 2) -/

-- abelian-groups → ring-theory (clase 1)
example : forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget AddCommGrpCat.{0} = forget RingCat.{0} :=
  (HasForget₂.forget_comp (C := RingCat.{0}) (D := AddCommGrpCat.{0}))
-- group-theory → abelian-groups (clase 1)
example : (forget₂ AddCommGrpCat.{0} AddGrpCat.{0} ⋙ AddGrpCat.toGrp.{0}) ⋙ forget GrpCat.{0} = forget AddCommGrpCat.{0} :=
  (MetamathProver.CarcajEnCat.sobre_Type_comp (forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) (AddGrpCat.toGrp.{0}) (HasForget₂.forget_comp (C := AddCommGrpCat.{0}) (D := AddGrpCat.{0})) (CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl) : AddGrpCat.toGrp.{0} ⋙ forget GrpCat.{0} = forget AddGrpCat.{0}))
-- group-theory → ring-theory (clase 1)
example : ((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) ⋙ AddGrpCat.toGrp.{0}) ⋙ forget GrpCat.{0} = forget RingCat.{0} :=
  (MetamathProver.CarcajEnCat.sobre_Type_comp ((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0})) (AddGrpCat.toGrp.{0}) (MetamathProver.CarcajEnCat.sobre_Type_comp (forget₂ RingCat.{0} AddCommGrpCat.{0}) (forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) (HasForget₂.forget_comp (C := RingCat.{0}) (D := AddCommGrpCat.{0})) (HasForget₂.forget_comp (C := AddCommGrpCat.{0}) (D := AddGrpCat.{0}))) (CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl) : AddGrpCat.toGrp.{0} ⋙ forget GrpCat.{0} = forget AddGrpCat.{0}))
-- monoids → group-theory (clase 1)
example : forget₂ GrpCat.{0} MonCat.{0} ⋙ forget MonCat.{0} = forget GrpCat.{0} :=
  (HasForget₂.forget_comp (C := GrpCat.{0}) (D := MonCat.{0}))
-- monoids → monoids-with-zero (clase 1)
example : forget₂ GrpWithZero.{0} MonCat.{0} ⋙ forget MonCat.{0} = forget GrpWithZero.{0} :=
  (HasForget₂.forget_comp (C := GrpWithZero.{0}) (D := MonCat.{0}))
-- point-set-topology → algebraic-topology (clase 2)
example : (𝟭 TopCat.{0}) ⋙ forget TopCat.{0} = forget TopCat.{0} :=
  (Functor.id_comp (forget TopCat.{0}))
-- point-set-topology → compactness (clase 2)
example : compHausToTop.{0} ⋙ forget TopCat.{0} = forget CompHaus.{0} :=
  (CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl) : compHausToTop.{0} ⋙ forget TopCat.{0} = forget CompHaus.{0})
-- ring-theory → commutative-algebra (clase 1)
example : forget₂ CommRingCat.{0} RingCat.{0} ⋙ forget RingCat.{0} = forget CommRingCat.{0} :=
  (HasForget₂.forget_comp (C := CommRingCat.{0}) (D := RingCat.{0}))
-- semigroups → monoids (clase 1)
example : forget₂ MonCat.{0} Semigrp.{0} ⋙ forget Semigrp.{0} = forget MonCat.{0} :=
  (HasForget₂.forget_comp (C := MonCat.{0}) (D := Semigrp.{0}))
-- semirings → ring-theory (clase 1)
example : forget₂ RingCat.{0} SemiRingCat.{0} ⋙ forget SemiRingCat.{0} = forget RingCat.{0} :=
  (HasForget₂.forget_comp (C := RingCat.{0}) (D := SemiRingCat.{0}))

/-! ## Clase 3: un funtor, sin probar que viva sobre `Type` -/

-- ninguna en este grafo

/-! ## La traducción

Los conceptos con una categoría elegida y las flechas DEPENDENCY entre ellos
que tienen funtor, una por flecha del carcaj (las paralelas, con el mismo
funtor: el grafo no dice cuál es cada una).

Las que se quedan fuera:
* monoids-with-zero → semirings: no hay funtor de `SemiRingCat` en `GrpWithZero`. -/

inductive Concepto
  | «abelian-groups»
  | «algebraic-topology»
  | «commutative-algebra»
  | «compactness»
  | «finite-sets»
  | «group-theory»
  | «measure-theory»
  | «monoids»
  | «monoids-with-zero»
  | «partial-orders»
  | «point-set-topology»
  | «ring-theory»
  | «semigroups»
  | «semirings»

/-- El identificador del concepto en el grafo. -/
def Concepto.id : Concepto → String
  | .«abelian-groups» => "abelian-groups"
  | .«algebraic-topology» => "algebraic-topology"
  | .«commutative-algebra» => "commutative-algebra"
  | .«compactness» => "compactness"
  | .«finite-sets» => "finite-sets"
  | .«group-theory» => "group-theory"
  | .«measure-theory» => "measure-theory"
  | .«monoids» => "monoids"
  | .«monoids-with-zero» => "monoids-with-zero"
  | .«partial-orders» => "partial-orders"
  | .«point-set-topology» => "point-set-topology"
  | .«ring-theory» => "ring-theory"
  | .«semigroups» => "semigroups"
  | .«semirings» => "semirings"

/-- `a ⟶ b` es «b requiere a», una por flecha DEPENDENCY. -/
inductive Flecha : Concepto → Concepto → Type
  | f0 : Flecha .«abelian-groups» .«ring-theory»
  | f1 : Flecha .«group-theory» .«abelian-groups»
  | f2 : Flecha .«group-theory» .«ring-theory»
  | f3 : Flecha .«group-theory» .«ring-theory»
  | f4 : Flecha .«group-theory» .«ring-theory»
  | f5 : Flecha .«group-theory» .«ring-theory»
  | f6 : Flecha .«monoids» .«group-theory»
  | f7 : Flecha .«monoids» .«monoids-with-zero»
  | f8 : Flecha .«point-set-topology» .«algebraic-topology»
  | f9 : Flecha .«point-set-topology» .«compactness»
  | f10 : Flecha .«ring-theory» .«commutative-algebra»
  | f11 : Flecha .«semigroups» .«monoids»
  | f12 : Flecha .«semirings» .«ring-theory»

instance : Quiver Concepto := ⟨Flecha⟩

def categoria : Concepto → Cat.{0, 1}
  | .«abelian-groups» => Cat.of AddCommGrpCat.{0}
  | .«algebraic-topology» => Cat.of TopCat.{0}
  | .«commutative-algebra» => Cat.of CommRingCat.{0}
  | .«compactness» => Cat.of CompHaus.{0}
  | .«finite-sets» => Cat.of FintypeCat.{0}
  | .«group-theory» => Cat.of GrpCat.{0}
  | .«measure-theory» => Cat.of MeasCat.{0}
  | .«monoids» => Cat.of MonCat.{0}
  | .«monoids-with-zero» => Cat.of GrpWithZero.{0}
  | .«partial-orders» => Cat.of PartOrd.{0}
  | .«point-set-topology» => Cat.of TopCat.{0}
  | .«ring-theory» => Cat.of RingCat.{0}
  | .«semigroups» => Cat.of Semigrp.{0}
  | .«semirings» => Cat.of SemiRingCat.{0}

def funtor : {a b : Concepto} → Flecha a b → (categoria b ⟶ categoria a)
  | _, _, .f0 => (forget₂ RingCat.{0} AddCommGrpCat.{0}).toCatHom
  | _, _, .f1 => ((forget₂ AddCommGrpCat.{0} AddGrpCat.{0} ⋙ AddGrpCat.toGrp.{0})).toCatHom
  | _, _, .f2 => (((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) ⋙ AddGrpCat.toGrp.{0})).toCatHom
  | _, _, .f3 => (((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) ⋙ AddGrpCat.toGrp.{0})).toCatHom
  | _, _, .f4 => (((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) ⋙ AddGrpCat.toGrp.{0})).toCatHom
  | _, _, .f5 => (((forget₂ RingCat.{0} AddCommGrpCat.{0} ⋙ forget₂ AddCommGrpCat.{0} AddGrpCat.{0}) ⋙ AddGrpCat.toGrp.{0})).toCatHom
  | _, _, .f6 => (forget₂ GrpCat.{0} MonCat.{0}).toCatHom
  | _, _, .f7 => (forget₂ GrpWithZero.{0} MonCat.{0}).toCatHom
  | _, _, .f8 => ((𝟭 TopCat.{0})).toCatHom
  | _, _, .f9 => (compHausToTop.{0}).toCatHom
  | _, _, .f10 => (forget₂ CommRingCat.{0} RingCat.{0}).toCatHom
  | _, _, .f11 => (forget₂ MonCat.{0} Semigrp.{0}).toCatHom
  | _, _, .f12 => (forget₂ RingCat.{0} SemiRingCat.{0}).toCatHom

def φ : Concepto ⥤q Catᵒᵖ where
  obj c := op (categoria c)
  map f := (funtor f).op

/-- **La traducción del carcaj a `Cat`**, por la propiedad universal de la
categoría de caminos. -/
def traduccion : Paths Concepto ⥤ Catᵒᵖ := Paths.lift φ


end MetamathProver.Verdad.CarcajEnCatCertificado
