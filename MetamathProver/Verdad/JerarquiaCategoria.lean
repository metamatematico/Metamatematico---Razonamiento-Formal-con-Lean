-- GENERADO por scripts/dos_categorias_en_lean.py: no editar a mano.
-- Grafo: 367 nodos · 1687 morfismos · huella fb89bc8faaf214f9
import Mathlib
import MetamathProver.Verdad.LasDosCategorias

/-!
# La categoría de Lean, en la jerarquía algebraica, demostrada

Las 70 clases de un solo argumento de `Mathlib.Algebra.{Group,GroupWithZero,
Ring,Field}.Defs`, con el orden que decide la síntesis de instancias
(`Verdad/Jerarquia.lean`).

* Es la categoría de un **orden parcial** de 70 objetos, generado por 124
  cubrimientos: delgada y esquelética.
* Cada cubrimiento es una **instancia** de Mathlib: un término que el kernel
  comprueba.
* Es delgada **de verdad**, no solo por definición: cada uno de los 4250
  diamantes —sacar `X` de `Y` directamente o pasando por `Z`— cierra por
  `with_reducible_and_instances rfl`.
* **F no es un funtor** entre nuestros órdenes y este: ninguna elección de
  una clase por concepto respeta a la vez monoids → monoids-with-zero
  (multiplicativo) y monoids → group-theory → abelian-groups → ring-theory
  (aditivo).
-/

set_option maxRecDepth 100000
set_option maxHeartbeats 0

namespace MetamathProver.JerarquiaCategoria

open MetamathProver.DosCategorias CategoryTheory

def clases_0 : List String :=
  ["AddCommMagma",
   "AddSemigroup",
   "AddCommSemigroup",
   "AddLeftCancelSemigroup",
   "AddRightCancelSemigroup",
   "AddZero",
   "AddZeroClass",
   "AddMonoid",
   "AddCommMonoid",
   "AddLeftCancelMonoid",
   "AddRightCancelMonoid",
   "AddCancelMonoid",
   "AddCancelCommMonoid",
   "CommMagma",
   "Distrib",
   "InvOneClass",
   "InvolutiveInv",
   "InvolutiveNeg",
   "MulOne",
   "MulOneClass",
   "MulZeroClass",
   "MulZeroOneClass",
   "NegZeroClass",
   "NonUnitalNonAssocSemiring",
   "NonAssocSemiring",
   "NonUnitalNonAssocCommSemiring",
   "NonAssocCommSemiring",
   "Semigroup",
   "CommSemigroup",
   "LeftCancelSemigroup",
   "Monoid",
   "CommMonoid",
   "DivInvMonoid",
   "DivInvOneMonoid",
   "DivisionMonoid",
   "DivisionCommMonoid",
   "LeftCancelMonoid",
   "RightCancelSemigroup",
   "RightCancelMonoid",
   "CancelMonoid",
   "CancelCommMonoid",
   "Group",
   "CommGroup",
   "SemigroupWithZero",
   "MonoidWithZero",
   "CommMonoidWithZero",
   "GroupWithZero",
   "CommGroupWithZero",
   "NonUnitalSemiring",
   "NonUnitalCommSemiring",
   "Semiring",
   "CommSemiring",
   "DivisionSemiring",
   "Semifield",
   "SubNegMonoid",
   "SubNegZeroMonoid",
   "SubtractionMonoid",
   "AddGroup",
   "SubtractionCommMonoid",
   "AddCommGroup",
   "NonUnitalNonAssocRing",
   "NonAssocRing",
   "NonUnitalNonAssocCommRing",
   "NonAssocCommRing",
   "NonUnitalRing",
   "NonUnitalCommRing",
   "Ring",
   "CommRing",
   "DivisionRing",
   "Field"]

def clases : List String := clases_0

def cubrimientos_0 : List (ℕ × ℕ) :=
  [(0, 2),
   (1, 2),
   (1, 3),
   (1, 4),
   (1, 7),
   (2, 8),
   (3, 9),
   (4, 10),
   (5, 6),
   (6, 7),
   (7, 8),
   (7, 9),
   (7, 10),
   (7, 54),
   (8, 12),
   (8, 23),
   (8, 58),
   (9, 11),
   (10, 11),
   (11, 12),
   (11, 57),
   (12, 59),
   (13, 25),
   (13, 28),
   (14, 23),
   (15, 33),
   (16, 34),
   (17, 56),
   (18, 19),
   (19, 21),
   (19, 30),
   (20, 21),
   (20, 23),
   (20, 43),
   (21, 24),
   (21, 44),
   (22, 55),
   (23, 24),
   (23, 25),
   (23, 48),
   (23, 60),
   (24, 26),
   (24, 50),
   (24, 61),
   (25, 26),
   (25, 49),
   (25, 62),
   (26, 51),
   (26, 63),
   (27, 28),
   (27, 29),
   (27, 30),
   (27, 37),
   (27, 43),
   (28, 31),
   (28, 49),
   (29, 36),
   (30, 31),
   (30, 32),
   (30, 36),
   (30, 38),
   (30, 44),
   (31, 35),
   (31, 40),
   (31, 45),
   (32, 33),
   (33, 34),
   (34, 35),
   (34, 41),
   (34, 46),
   (35, 42),
   (35, 47),
   (36, 39),
   (37, 38),
   (38, 39),
   (39, 40),
   (39, 41),
   (40, 42),
   (41, 42),
   (43, 44),
   (43, 48),
   (44, 45),
   (44, 46),
   (44, 50),
   (45, 47),
   (45, 51),
   (46, 47),
   (46, 52),
   (47, 53),
   (48, 49),
   (48, 50),
   (48, 64),
   (49, 51),
   (49, 65),
   (50, 51),
   (50, 52),
   (50, 66),
   (51, 53),
   (51, 67),
   (52, 53),
   (52, 68),
   (53, 69),
   (54, 55),
   (55, 56),
   (56, 57),
   (56, 58),
   (57, 59),
   (58, 59),
   (59, 60),
   (60, 61),
   (60, 62),
   (60, 64),
   (61, 63),
   (61, 66),
   (62, 63),
   (62, 65),
   (63, 67),
   (64, 65),
   (64, 66),
   (65, 67),
   (66, 67),
   (66, 68),
   (67, 69),
   (68, 69)]

def cubrimientos : List (ℕ × ℕ) := cubrimientos_0

/-- El orden de las clases: X ≤ Y si todo Y es un X. -/
def jerarquia : GrafoOrdenado where
  n := 70
  aristas := cubrimientos
  rango := id
  sube := by decide

/-- **Es una categoría delgada.** -/
theorem jerarquia_delgada (a b : jerarquia.Obj) (f g : a ⟶ b) : f = g :=
  jerarquia.delgada a b f g

/-- **Y esquelética.** -/
theorem jerarquia_esqueletica : Skeletal jerarquia.Obj := jerarquia.esqueletica

/-! ## Cada cubrimiento es una instancia de Mathlib -/

example (α : Type) [AddCommSemigroup α] : AddCommMagma α := inferInstance
example (α : Type) [AddCommSemigroup α] : AddSemigroup α := inferInstance
example (α : Type) [AddLeftCancelSemigroup α] : AddSemigroup α := inferInstance
example (α : Type) [AddRightCancelSemigroup α] : AddSemigroup α := inferInstance
example (α : Type) [AddMonoid α] : AddSemigroup α := inferInstance
example (α : Type) [AddCommMonoid α] : AddCommSemigroup α := inferInstance
example (α : Type) [AddLeftCancelMonoid α] : AddLeftCancelSemigroup α := inferInstance
example (α : Type) [AddRightCancelMonoid α] : AddRightCancelSemigroup α := inferInstance
example (α : Type) [AddZeroClass α] : AddZero α := inferInstance
example (α : Type) [AddMonoid α] : AddZeroClass α := inferInstance
example (α : Type) [AddCommMonoid α] : AddMonoid α := inferInstance
example (α : Type) [AddLeftCancelMonoid α] : AddMonoid α := inferInstance
example (α : Type) [AddRightCancelMonoid α] : AddMonoid α := inferInstance
example (α : Type) [SubNegMonoid α] : AddMonoid α := inferInstance
example (α : Type) [AddCancelCommMonoid α] : AddCommMonoid α := inferInstance
example (α : Type) [NonUnitalNonAssocSemiring α] : AddCommMonoid α := inferInstance
example (α : Type) [SubtractionCommMonoid α] : AddCommMonoid α := inferInstance
example (α : Type) [AddCancelMonoid α] : AddLeftCancelMonoid α := inferInstance
example (α : Type) [AddCancelMonoid α] : AddRightCancelMonoid α := inferInstance
example (α : Type) [AddCancelCommMonoid α] : AddCancelMonoid α := inferInstance
example (α : Type) [AddGroup α] : AddCancelMonoid α := inferInstance
example (α : Type) [AddCommGroup α] : AddCancelCommMonoid α := inferInstance
example (α : Type) [NonUnitalNonAssocCommSemiring α] : CommMagma α := inferInstance
example (α : Type) [CommSemigroup α] : CommMagma α := inferInstance
example (α : Type) [NonUnitalNonAssocSemiring α] : Distrib α := inferInstance
example (α : Type) [DivInvOneMonoid α] : InvOneClass α := inferInstance
example (α : Type) [DivisionMonoid α] : InvolutiveInv α := inferInstance
example (α : Type) [SubtractionMonoid α] : InvolutiveNeg α := inferInstance
example (α : Type) [MulOneClass α] : MulOne α := inferInstance
example (α : Type) [MulZeroOneClass α] : MulOneClass α := inferInstance
example (α : Type) [Monoid α] : MulOneClass α := inferInstance
example (α : Type) [MulZeroOneClass α] : MulZeroClass α := inferInstance
example (α : Type) [NonUnitalNonAssocSemiring α] : MulZeroClass α := inferInstance
example (α : Type) [SemigroupWithZero α] : MulZeroClass α := inferInstance
example (α : Type) [NonAssocSemiring α] : MulZeroOneClass α := inferInstance
example (α : Type) [MonoidWithZero α] : MulZeroOneClass α := inferInstance
example (α : Type) [SubNegZeroMonoid α] : NegZeroClass α := inferInstance
example (α : Type) [NonAssocSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
example (α : Type) [NonUnitalNonAssocCommSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
example (α : Type) [NonUnitalSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
example (α : Type) [NonUnitalNonAssocRing α] : NonUnitalNonAssocSemiring α := inferInstance
example (α : Type) [NonAssocCommSemiring α] : NonAssocSemiring α := inferInstance
example (α : Type) [Semiring α] : NonAssocSemiring α := inferInstance
example (α : Type) [NonAssocRing α] : NonAssocSemiring α := inferInstance
example (α : Type) [NonAssocCommSemiring α] : NonUnitalNonAssocCommSemiring α := inferInstance
example (α : Type) [NonUnitalCommSemiring α] : NonUnitalNonAssocCommSemiring α := inferInstance
example (α : Type) [NonUnitalNonAssocCommRing α] : NonUnitalNonAssocCommSemiring α := inferInstance
example (α : Type) [CommSemiring α] : NonAssocCommSemiring α := inferInstance
example (α : Type) [NonAssocCommRing α] : NonAssocCommSemiring α := inferInstance
example (α : Type) [CommSemigroup α] : Semigroup α := inferInstance
example (α : Type) [LeftCancelSemigroup α] : Semigroup α := inferInstance
example (α : Type) [Monoid α] : Semigroup α := inferInstance
example (α : Type) [RightCancelSemigroup α] : Semigroup α := inferInstance
example (α : Type) [SemigroupWithZero α] : Semigroup α := inferInstance
example (α : Type) [CommMonoid α] : CommSemigroup α := inferInstance
example (α : Type) [NonUnitalCommSemiring α] : CommSemigroup α := inferInstance
example (α : Type) [LeftCancelMonoid α] : LeftCancelSemigroup α := inferInstance
example (α : Type) [CommMonoid α] : Monoid α := inferInstance
example (α : Type) [DivInvMonoid α] : Monoid α := inferInstance
example (α : Type) [LeftCancelMonoid α] : Monoid α := inferInstance
example (α : Type) [RightCancelMonoid α] : Monoid α := inferInstance
example (α : Type) [MonoidWithZero α] : Monoid α := inferInstance
example (α : Type) [DivisionCommMonoid α] : CommMonoid α := inferInstance
example (α : Type) [CancelCommMonoid α] : CommMonoid α := inferInstance
example (α : Type) [CommMonoidWithZero α] : CommMonoid α := inferInstance
example (α : Type) [DivInvOneMonoid α] : DivInvMonoid α := inferInstance
example (α : Type) [DivisionMonoid α] : DivInvOneMonoid α := inferInstance
example (α : Type) [DivisionCommMonoid α] : DivisionMonoid α := inferInstance
example (α : Type) [Group α] : DivisionMonoid α := inferInstance
example (α : Type) [GroupWithZero α] : DivisionMonoid α := inferInstance
example (α : Type) [CommGroup α] : DivisionCommMonoid α := inferInstance
example (α : Type) [CommGroupWithZero α] : DivisionCommMonoid α := inferInstance
example (α : Type) [CancelMonoid α] : LeftCancelMonoid α := inferInstance
example (α : Type) [RightCancelMonoid α] : RightCancelSemigroup α := inferInstance
example (α : Type) [CancelMonoid α] : RightCancelMonoid α := inferInstance
example (α : Type) [CancelCommMonoid α] : CancelMonoid α := inferInstance
example (α : Type) [Group α] : CancelMonoid α := inferInstance
example (α : Type) [CommGroup α] : CancelCommMonoid α := inferInstance
example (α : Type) [CommGroup α] : Group α := inferInstance
example (α : Type) [MonoidWithZero α] : SemigroupWithZero α := inferInstance
example (α : Type) [NonUnitalSemiring α] : SemigroupWithZero α := inferInstance
example (α : Type) [CommMonoidWithZero α] : MonoidWithZero α := inferInstance
example (α : Type) [GroupWithZero α] : MonoidWithZero α := inferInstance
example (α : Type) [Semiring α] : MonoidWithZero α := inferInstance
example (α : Type) [CommGroupWithZero α] : CommMonoidWithZero α := inferInstance
example (α : Type) [CommSemiring α] : CommMonoidWithZero α := inferInstance
example (α : Type) [CommGroupWithZero α] : GroupWithZero α := inferInstance
example (α : Type) [DivisionSemiring α] : GroupWithZero α := inferInstance
example (α : Type) [Semifield α] : CommGroupWithZero α := inferInstance
example (α : Type) [NonUnitalCommSemiring α] : NonUnitalSemiring α := inferInstance
example (α : Type) [Semiring α] : NonUnitalSemiring α := inferInstance
example (α : Type) [NonUnitalRing α] : NonUnitalSemiring α := inferInstance
example (α : Type) [CommSemiring α] : NonUnitalCommSemiring α := inferInstance
example (α : Type) [NonUnitalCommRing α] : NonUnitalCommSemiring α := inferInstance
example (α : Type) [CommSemiring α] : Semiring α := inferInstance
example (α : Type) [DivisionSemiring α] : Semiring α := inferInstance
example (α : Type) [Ring α] : Semiring α := inferInstance
example (α : Type) [Semifield α] : CommSemiring α := inferInstance
example (α : Type) [CommRing α] : CommSemiring α := inferInstance
example (α : Type) [Semifield α] : DivisionSemiring α := inferInstance
example (α : Type) [DivisionRing α] : DivisionSemiring α := inferInstance
example (α : Type) [Field α] : Semifield α := inferInstance
example (α : Type) [SubNegZeroMonoid α] : SubNegMonoid α := inferInstance
example (α : Type) [SubtractionMonoid α] : SubNegZeroMonoid α := inferInstance
example (α : Type) [AddGroup α] : SubtractionMonoid α := inferInstance
example (α : Type) [SubtractionCommMonoid α] : SubtractionMonoid α := inferInstance
example (α : Type) [AddCommGroup α] : AddGroup α := inferInstance
example (α : Type) [AddCommGroup α] : SubtractionCommMonoid α := inferInstance
example (α : Type) [NonUnitalNonAssocRing α] : AddCommGroup α := inferInstance
example (α : Type) [NonAssocRing α] : NonUnitalNonAssocRing α := inferInstance
example (α : Type) [NonUnitalNonAssocCommRing α] : NonUnitalNonAssocRing α := inferInstance
example (α : Type) [NonUnitalRing α] : NonUnitalNonAssocRing α := inferInstance
example (α : Type) [NonAssocCommRing α] : NonAssocRing α := inferInstance
example (α : Type) [Ring α] : NonAssocRing α := inferInstance
example (α : Type) [NonAssocCommRing α] : NonUnitalNonAssocCommRing α := inferInstance
example (α : Type) [NonUnitalCommRing α] : NonUnitalNonAssocCommRing α := inferInstance
example (α : Type) [CommRing α] : NonAssocCommRing α := inferInstance
example (α : Type) [NonUnitalCommRing α] : NonUnitalRing α := inferInstance
example (α : Type) [Ring α] : NonUnitalRing α := inferInstance
example (α : Type) [CommRing α] : NonUnitalCommRing α := inferInstance
example (α : Type) [CommRing α] : Ring α := inferInstance
example (α : Type) [DivisionRing α] : Ring α := inferInstance
example (α : Type) [Field α] : CommRing α := inferInstance
example (α : Type) [Field α] : DivisionRing α := inferInstance

/-! ## Delgada de verdad: cada diamante conmuta

`via_X_Z α` es la instancia de `X` que sale de una de `Z`. Para cada
`X < Z < Y`, la `X` que sale de `Y` directamente es la misma que sale
pasando por `Z`. -/

@[reducible] def via_AddCancelCommMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_CommRing (α : Type) [CommRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_DivisionRing (α : Type) [DivisionRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelCommMonoid_Ring (α : Type) [Ring α] : AddCancelCommMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_AddGroup (α : Type) [AddGroup α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_CommRing (α : Type) [CommRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_DivisionRing (α : Type) [DivisionRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCancelMonoid_Ring (α : Type) [Ring α] : AddCancelMonoid α := inferInstance
@[reducible] def via_AddCommGroup_CommRing (α : Type) [CommRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_DivisionRing (α : Type) [DivisionRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonAssocRing (α : Type) [NonAssocRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommGroup_Ring (α : Type) [Ring α] : AddCommGroup α := inferInstance
@[reducible] def via_AddCommMagma_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_AddCommGroup (α : Type) [AddCommGroup α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_AddCommMonoid (α : Type) [AddCommMonoid α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_AddCommSemigroup (α : Type) [AddCommSemigroup α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_CommRing (α : Type) [CommRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_CommSemiring (α : Type) [CommSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_DivisionRing (α : Type) [DivisionRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_DivisionSemiring (α : Type) [DivisionSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonAssocRing (α : Type) [NonAssocRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_Ring (α : Type) [Ring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_Semifield (α : Type) [Semifield α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_Semiring (α : Type) [Semiring α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMagma_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddCommMagma α := inferInstance
@[reducible] def via_AddCommMonoid_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_CommRing (α : Type) [CommRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_CommSemiring (α : Type) [CommSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_DivisionRing (α : Type) [DivisionRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_DivisionSemiring (α : Type) [DivisionSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_Ring (α : Type) [Ring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_Semifield (α : Type) [Semifield α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_Semiring (α : Type) [Semiring α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommMonoid_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddCommMonoid α := inferInstance
@[reducible] def via_AddCommSemigroup_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_AddCommGroup (α : Type) [AddCommGroup α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_AddCommMonoid (α : Type) [AddCommMonoid α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_CommRing (α : Type) [CommRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_CommSemiring (α : Type) [CommSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_DivisionRing (α : Type) [DivisionRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_DivisionSemiring (α : Type) [DivisionSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonAssocRing (α : Type) [NonAssocRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_Ring (α : Type) [Ring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_Semifield (α : Type) [Semifield α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_Semiring (α : Type) [Semiring α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddCommSemigroup_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddCommSemigroup α := inferInstance
@[reducible] def via_AddGroup_AddCommGroup (α : Type) [AddCommGroup α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_CommRing (α : Type) [CommRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_DivisionRing (α : Type) [DivisionRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonAssocRing (α : Type) [NonAssocRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddGroup α := inferInstance
@[reducible] def via_AddGroup_Ring (α : Type) [Ring α] : AddGroup α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_AddGroup (α : Type) [AddGroup α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_CommRing (α : Type) [CommRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_DivisionRing (α : Type) [DivisionRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelMonoid_Ring (α : Type) [Ring α] : AddLeftCancelMonoid α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_AddCommGroup (α : Type) [AddCommGroup α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_AddGroup (α : Type) [AddGroup α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_AddLeftCancelMonoid (α : Type) [AddLeftCancelMonoid α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_CommRing (α : Type) [CommRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_DivisionRing (α : Type) [DivisionRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonAssocRing (α : Type) [NonAssocRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddLeftCancelSemigroup_Ring (α : Type) [Ring α] : AddLeftCancelSemigroup α := inferInstance
@[reducible] def via_AddMonoid_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddCommMonoid (α : Type) [AddCommMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddGroup (α : Type) [AddGroup α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddLeftCancelMonoid (α : Type) [AddLeftCancelMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_AddRightCancelMonoid (α : Type) [AddRightCancelMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_CommRing (α : Type) [CommRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_CommSemiring (α : Type) [CommSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_DivisionRing (α : Type) [DivisionRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_DivisionSemiring (α : Type) [DivisionSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_Ring (α : Type) [Ring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_Semifield (α : Type) [Semifield α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_Semiring (α : Type) [Semiring α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_SubNegMonoid (α : Type) [SubNegMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddMonoid_SubtractionMonoid (α : Type) [SubtractionMonoid α] : AddMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_AddCommGroup (α : Type) [AddCommGroup α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_AddGroup (α : Type) [AddGroup α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_CommRing (α : Type) [CommRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_DivisionRing (α : Type) [DivisionRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonAssocRing (α : Type) [NonAssocRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelMonoid_Ring (α : Type) [Ring α] : AddRightCancelMonoid α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_AddCommGroup (α : Type) [AddCommGroup α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_AddGroup (α : Type) [AddGroup α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_AddRightCancelMonoid (α : Type) [AddRightCancelMonoid α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_CommRing (α : Type) [CommRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_DivisionRing (α : Type) [DivisionRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonAssocRing (α : Type) [NonAssocRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddRightCancelSemigroup_Ring (α : Type) [Ring α] : AddRightCancelSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddCommGroup (α : Type) [AddCommGroup α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddCommMonoid (α : Type) [AddCommMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddCommSemigroup (α : Type) [AddCommSemigroup α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddGroup (α : Type) [AddGroup α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddLeftCancelMonoid (α : Type) [AddLeftCancelMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddLeftCancelSemigroup (α : Type) [AddLeftCancelSemigroup α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddMonoid (α : Type) [AddMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddRightCancelMonoid (α : Type) [AddRightCancelMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_AddRightCancelSemigroup (α : Type) [AddRightCancelSemigroup α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_CommRing (α : Type) [CommRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_CommSemiring (α : Type) [CommSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_DivisionRing (α : Type) [DivisionRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_DivisionSemiring (α : Type) [DivisionSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonAssocRing (α : Type) [NonAssocRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalRing (α : Type) [NonUnitalRing α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_Ring (α : Type) [Ring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_Semifield (α : Type) [Semifield α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_Semiring (α : Type) [Semiring α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_SubNegMonoid (α : Type) [SubNegMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddSemigroup_SubtractionMonoid (α : Type) [SubtractionMonoid α] : AddSemigroup α := inferInstance
@[reducible] def via_AddZero_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddCommGroup (α : Type) [AddCommGroup α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddCommMonoid (α : Type) [AddCommMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddGroup (α : Type) [AddGroup α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddLeftCancelMonoid (α : Type) [AddLeftCancelMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddMonoid (α : Type) [AddMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddRightCancelMonoid (α : Type) [AddRightCancelMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_AddZeroClass (α : Type) [AddZeroClass α] : AddZero α := inferInstance
@[reducible] def via_AddZero_CommRing (α : Type) [CommRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_CommSemiring (α : Type) [CommSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_DivisionRing (α : Type) [DivisionRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_DivisionSemiring (α : Type) [DivisionSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonAssocRing (α : Type) [NonAssocRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalRing (α : Type) [NonUnitalRing α] : AddZero α := inferInstance
@[reducible] def via_AddZero_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_Ring (α : Type) [Ring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_Semifield (α : Type) [Semifield α] : AddZero α := inferInstance
@[reducible] def via_AddZero_Semiring (α : Type) [Semiring α] : AddZero α := inferInstance
@[reducible] def via_AddZero_SubNegMonoid (α : Type) [SubNegMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZero_SubtractionMonoid (α : Type) [SubtractionMonoid α] : AddZero α := inferInstance
@[reducible] def via_AddZeroClass_AddCancelCommMonoid (α : Type) [AddCancelCommMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddCancelMonoid (α : Type) [AddCancelMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddCommGroup (α : Type) [AddCommGroup α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddCommMonoid (α : Type) [AddCommMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddGroup (α : Type) [AddGroup α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddLeftCancelMonoid (α : Type) [AddLeftCancelMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddMonoid (α : Type) [AddMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_AddRightCancelMonoid (α : Type) [AddRightCancelMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_CommRing (α : Type) [CommRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_CommSemiring (α : Type) [CommSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_DivisionRing (α : Type) [DivisionRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_DivisionSemiring (α : Type) [DivisionSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonAssocCommRing (α : Type) [NonAssocCommRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonAssocRing (α : Type) [NonAssocRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonAssocSemiring (α : Type) [NonAssocSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalRing (α : Type) [NonUnitalRing α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_Ring (α : Type) [Ring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_Semifield (α : Type) [Semifield α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_Semiring (α : Type) [Semiring α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_SubNegMonoid (α : Type) [SubNegMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_AddZeroClass_SubtractionMonoid (α : Type) [SubtractionMonoid α] : AddZeroClass α := inferInstance
@[reducible] def via_CancelMonoid_CancelCommMonoid (α : Type) [CancelCommMonoid α] : CancelMonoid α := inferInstance
@[reducible] def via_CancelMonoid_Group (α : Type) [Group α] : CancelMonoid α := inferInstance
@[reducible] def via_CommGroupWithZero_Semifield (α : Type) [Semifield α] : CommGroupWithZero α := inferInstance
@[reducible] def via_CommMagma_CancelCommMonoid (α : Type) [CancelCommMonoid α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommGroupWithZero (α : Type) [CommGroupWithZero α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommMonoid (α : Type) [CommMonoid α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommRing (α : Type) [CommRing α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommSemigroup (α : Type) [CommSemigroup α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_CommSemiring (α : Type) [CommSemiring α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonAssocCommRing (α : Type) [NonAssocCommRing α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : CommMagma α := inferInstance
@[reducible] def via_CommMagma_Semifield (α : Type) [Semifield α] : CommMagma α := inferInstance
@[reducible] def via_CommMonoid_CancelCommMonoid (α : Type) [CancelCommMonoid α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_CommRing (α : Type) [CommRing α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_CommSemiring (α : Type) [CommSemiring α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoid_Semifield (α : Type) [Semifield α] : CommMonoid α := inferInstance
@[reducible] def via_CommMonoidWithZero_CommGroupWithZero (α : Type) [CommGroupWithZero α] : CommMonoidWithZero α := inferInstance
@[reducible] def via_CommMonoidWithZero_CommRing (α : Type) [CommRing α] : CommMonoidWithZero α := inferInstance
@[reducible] def via_CommMonoidWithZero_CommSemiring (α : Type) [CommSemiring α] : CommMonoidWithZero α := inferInstance
@[reducible] def via_CommMonoidWithZero_Semifield (α : Type) [Semifield α] : CommMonoidWithZero α := inferInstance
@[reducible] def via_CommSemigroup_CancelCommMonoid (α : Type) [CancelCommMonoid α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_CommGroupWithZero (α : Type) [CommGroupWithZero α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_CommMonoid (α : Type) [CommMonoid α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_CommRing (α : Type) [CommRing α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_CommSemiring (α : Type) [CommSemiring α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemigroup_Semifield (α : Type) [Semifield α] : CommSemigroup α := inferInstance
@[reducible] def via_CommSemiring_CommRing (α : Type) [CommRing α] : CommSemiring α := inferInstance
@[reducible] def via_CommSemiring_Semifield (α : Type) [Semifield α] : CommSemiring α := inferInstance
@[reducible] def via_Distrib_CommRing (α : Type) [CommRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_CommSemiring (α : Type) [CommSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_DivisionRing (α : Type) [DivisionRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_DivisionSemiring (α : Type) [DivisionSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonAssocCommRing (α : Type) [NonAssocCommRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonAssocRing (α : Type) [NonAssocRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonAssocSemiring (α : Type) [NonAssocSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalRing (α : Type) [NonUnitalRing α] : Distrib α := inferInstance
@[reducible] def via_Distrib_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_Ring (α : Type) [Ring α] : Distrib α := inferInstance
@[reducible] def via_Distrib_Semifield (α : Type) [Semifield α] : Distrib α := inferInstance
@[reducible] def via_Distrib_Semiring (α : Type) [Semiring α] : Distrib α := inferInstance
@[reducible] def via_DivInvMonoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_DivisionMonoid (α : Type) [DivisionMonoid α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_DivisionRing (α : Type) [DivisionRing α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_DivisionSemiring (α : Type) [DivisionSemiring α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_Group (α : Type) [Group α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_GroupWithZero (α : Type) [GroupWithZero α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvMonoid_Semifield (α : Type) [Semifield α] : DivInvMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_DivisionMonoid (α : Type) [DivisionMonoid α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_DivisionRing (α : Type) [DivisionRing α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_DivisionSemiring (α : Type) [DivisionSemiring α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_Group (α : Type) [Group α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_GroupWithZero (α : Type) [GroupWithZero α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivInvOneMonoid_Semifield (α : Type) [Semifield α] : DivInvOneMonoid α := inferInstance
@[reducible] def via_DivisionCommMonoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : DivisionCommMonoid α := inferInstance
@[reducible] def via_DivisionCommMonoid_Semifield (α : Type) [Semifield α] : DivisionCommMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_DivisionRing (α : Type) [DivisionRing α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_DivisionSemiring (α : Type) [DivisionSemiring α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_Group (α : Type) [Group α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_GroupWithZero (α : Type) [GroupWithZero α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionMonoid_Semifield (α : Type) [Semifield α] : DivisionMonoid α := inferInstance
@[reducible] def via_DivisionSemiring_DivisionRing (α : Type) [DivisionRing α] : DivisionSemiring α := inferInstance
@[reducible] def via_DivisionSemiring_Semifield (α : Type) [Semifield α] : DivisionSemiring α := inferInstance
@[reducible] def via_GroupWithZero_CommGroupWithZero (α : Type) [CommGroupWithZero α] : GroupWithZero α := inferInstance
@[reducible] def via_GroupWithZero_DivisionRing (α : Type) [DivisionRing α] : GroupWithZero α := inferInstance
@[reducible] def via_GroupWithZero_DivisionSemiring (α : Type) [DivisionSemiring α] : GroupWithZero α := inferInstance
@[reducible] def via_GroupWithZero_Semifield (α : Type) [Semifield α] : GroupWithZero α := inferInstance
@[reducible] def via_InvOneClass_CommGroupWithZero (α : Type) [CommGroupWithZero α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_DivisionMonoid (α : Type) [DivisionMonoid α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_DivisionRing (α : Type) [DivisionRing α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_DivisionSemiring (α : Type) [DivisionSemiring α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_Group (α : Type) [Group α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_GroupWithZero (α : Type) [GroupWithZero α] : InvOneClass α := inferInstance
@[reducible] def via_InvOneClass_Semifield (α : Type) [Semifield α] : InvOneClass α := inferInstance
@[reducible] def via_InvolutiveInv_CommGroupWithZero (α : Type) [CommGroupWithZero α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_DivisionMonoid (α : Type) [DivisionMonoid α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_DivisionRing (α : Type) [DivisionRing α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_DivisionSemiring (α : Type) [DivisionSemiring α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_Group (α : Type) [Group α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_GroupWithZero (α : Type) [GroupWithZero α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveInv_Semifield (α : Type) [Semifield α] : InvolutiveInv α := inferInstance
@[reducible] def via_InvolutiveNeg_AddCommGroup (α : Type) [AddCommGroup α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_AddGroup (α : Type) [AddGroup α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_CommRing (α : Type) [CommRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_DivisionRing (α : Type) [DivisionRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonAssocCommRing (α : Type) [NonAssocCommRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonAssocRing (α : Type) [NonAssocRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_NonUnitalRing (α : Type) [NonUnitalRing α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_Ring (α : Type) [Ring α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : InvolutiveNeg α := inferInstance
@[reducible] def via_InvolutiveNeg_SubtractionMonoid (α : Type) [SubtractionMonoid α] : InvolutiveNeg α := inferInstance
@[reducible] def via_LeftCancelMonoid_CancelCommMonoid (α : Type) [CancelCommMonoid α] : LeftCancelMonoid α := inferInstance
@[reducible] def via_LeftCancelMonoid_CancelMonoid (α : Type) [CancelMonoid α] : LeftCancelMonoid α := inferInstance
@[reducible] def via_LeftCancelMonoid_Group (α : Type) [Group α] : LeftCancelMonoid α := inferInstance
@[reducible] def via_LeftCancelSemigroup_CancelCommMonoid (α : Type) [CancelCommMonoid α] : LeftCancelSemigroup α := inferInstance
@[reducible] def via_LeftCancelSemigroup_CancelMonoid (α : Type) [CancelMonoid α] : LeftCancelSemigroup α := inferInstance
@[reducible] def via_LeftCancelSemigroup_Group (α : Type) [Group α] : LeftCancelSemigroup α := inferInstance
@[reducible] def via_LeftCancelSemigroup_LeftCancelMonoid (α : Type) [LeftCancelMonoid α] : LeftCancelSemigroup α := inferInstance
@[reducible] def via_Monoid_CancelCommMonoid (α : Type) [CancelCommMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CancelMonoid (α : Type) [CancelMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CommGroupWithZero (α : Type) [CommGroupWithZero α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CommMonoid (α : Type) [CommMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CommRing (α : Type) [CommRing α] : Monoid α := inferInstance
@[reducible] def via_Monoid_CommSemiring (α : Type) [CommSemiring α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivInvMonoid (α : Type) [DivInvMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivisionMonoid (α : Type) [DivisionMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivisionRing (α : Type) [DivisionRing α] : Monoid α := inferInstance
@[reducible] def via_Monoid_DivisionSemiring (α : Type) [DivisionSemiring α] : Monoid α := inferInstance
@[reducible] def via_Monoid_Group (α : Type) [Group α] : Monoid α := inferInstance
@[reducible] def via_Monoid_GroupWithZero (α : Type) [GroupWithZero α] : Monoid α := inferInstance
@[reducible] def via_Monoid_LeftCancelMonoid (α : Type) [LeftCancelMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_MonoidWithZero (α : Type) [MonoidWithZero α] : Monoid α := inferInstance
@[reducible] def via_Monoid_RightCancelMonoid (α : Type) [RightCancelMonoid α] : Monoid α := inferInstance
@[reducible] def via_Monoid_Ring (α : Type) [Ring α] : Monoid α := inferInstance
@[reducible] def via_Monoid_Semifield (α : Type) [Semifield α] : Monoid α := inferInstance
@[reducible] def via_Monoid_Semiring (α : Type) [Semiring α] : Monoid α := inferInstance
@[reducible] def via_MonoidWithZero_CommGroupWithZero (α : Type) [CommGroupWithZero α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_CommRing (α : Type) [CommRing α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_CommSemiring (α : Type) [CommSemiring α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_DivisionRing (α : Type) [DivisionRing α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_DivisionSemiring (α : Type) [DivisionSemiring α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_GroupWithZero (α : Type) [GroupWithZero α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_Ring (α : Type) [Ring α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_Semifield (α : Type) [Semifield α] : MonoidWithZero α := inferInstance
@[reducible] def via_MonoidWithZero_Semiring (α : Type) [Semiring α] : MonoidWithZero α := inferInstance
@[reducible] def via_MulOne_CancelCommMonoid (α : Type) [CancelCommMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CancelMonoid (α : Type) [CancelMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CommGroupWithZero (α : Type) [CommGroupWithZero α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CommMonoid (α : Type) [CommMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CommRing (α : Type) [CommRing α] : MulOne α := inferInstance
@[reducible] def via_MulOne_CommSemiring (α : Type) [CommSemiring α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivInvMonoid (α : Type) [DivInvMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivisionMonoid (α : Type) [DivisionMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivisionRing (α : Type) [DivisionRing α] : MulOne α := inferInstance
@[reducible] def via_MulOne_DivisionSemiring (α : Type) [DivisionSemiring α] : MulOne α := inferInstance
@[reducible] def via_MulOne_Group (α : Type) [Group α] : MulOne α := inferInstance
@[reducible] def via_MulOne_GroupWithZero (α : Type) [GroupWithZero α] : MulOne α := inferInstance
@[reducible] def via_MulOne_LeftCancelMonoid (α : Type) [LeftCancelMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_Monoid (α : Type) [Monoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_MonoidWithZero (α : Type) [MonoidWithZero α] : MulOne α := inferInstance
@[reducible] def via_MulOne_MulOneClass (α : Type) [MulOneClass α] : MulOne α := inferInstance
@[reducible] def via_MulOne_MulZeroOneClass (α : Type) [MulZeroOneClass α] : MulOne α := inferInstance
@[reducible] def via_MulOne_NonAssocCommRing (α : Type) [NonAssocCommRing α] : MulOne α := inferInstance
@[reducible] def via_MulOne_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : MulOne α := inferInstance
@[reducible] def via_MulOne_NonAssocRing (α : Type) [NonAssocRing α] : MulOne α := inferInstance
@[reducible] def via_MulOne_NonAssocSemiring (α : Type) [NonAssocSemiring α] : MulOne α := inferInstance
@[reducible] def via_MulOne_RightCancelMonoid (α : Type) [RightCancelMonoid α] : MulOne α := inferInstance
@[reducible] def via_MulOne_Ring (α : Type) [Ring α] : MulOne α := inferInstance
@[reducible] def via_MulOne_Semifield (α : Type) [Semifield α] : MulOne α := inferInstance
@[reducible] def via_MulOne_Semiring (α : Type) [Semiring α] : MulOne α := inferInstance
@[reducible] def via_MulOneClass_CancelCommMonoid (α : Type) [CancelCommMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CancelMonoid (α : Type) [CancelMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CommGroupWithZero (α : Type) [CommGroupWithZero α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CommMonoid (α : Type) [CommMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CommRing (α : Type) [CommRing α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_CommSemiring (α : Type) [CommSemiring α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivInvMonoid (α : Type) [DivInvMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivisionMonoid (α : Type) [DivisionMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivisionRing (α : Type) [DivisionRing α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_DivisionSemiring (α : Type) [DivisionSemiring α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_Group (α : Type) [Group α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_GroupWithZero (α : Type) [GroupWithZero α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_LeftCancelMonoid (α : Type) [LeftCancelMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_Monoid (α : Type) [Monoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_MonoidWithZero (α : Type) [MonoidWithZero α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_MulZeroOneClass (α : Type) [MulZeroOneClass α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_NonAssocCommRing (α : Type) [NonAssocCommRing α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_NonAssocRing (α : Type) [NonAssocRing α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_NonAssocSemiring (α : Type) [NonAssocSemiring α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_RightCancelMonoid (α : Type) [RightCancelMonoid α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_Ring (α : Type) [Ring α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_Semifield (α : Type) [Semifield α] : MulOneClass α := inferInstance
@[reducible] def via_MulOneClass_Semiring (α : Type) [Semiring α] : MulOneClass α := inferInstance
@[reducible] def via_MulZeroClass_CommGroupWithZero (α : Type) [CommGroupWithZero α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_CommRing (α : Type) [CommRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_CommSemiring (α : Type) [CommSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_DivisionRing (α : Type) [DivisionRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_DivisionSemiring (α : Type) [DivisionSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_GroupWithZero (α : Type) [GroupWithZero α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_MonoidWithZero (α : Type) [MonoidWithZero α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_MulZeroOneClass (α : Type) [MulZeroOneClass α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonAssocCommRing (α : Type) [NonAssocCommRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonAssocRing (α : Type) [NonAssocRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonAssocSemiring (α : Type) [NonAssocSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalNonAssocSemiring (α : Type) [NonUnitalNonAssocSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalRing (α : Type) [NonUnitalRing α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_Ring (α : Type) [Ring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_Semifield (α : Type) [Semifield α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_SemigroupWithZero (α : Type) [SemigroupWithZero α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroClass_Semiring (α : Type) [Semiring α] : MulZeroClass α := inferInstance
@[reducible] def via_MulZeroOneClass_CommGroupWithZero (α : Type) [CommGroupWithZero α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_CommRing (α : Type) [CommRing α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_CommSemiring (α : Type) [CommSemiring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_DivisionRing (α : Type) [DivisionRing α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_DivisionSemiring (α : Type) [DivisionSemiring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_GroupWithZero (α : Type) [GroupWithZero α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_MonoidWithZero (α : Type) [MonoidWithZero α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_NonAssocCommRing (α : Type) [NonAssocCommRing α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_NonAssocRing (α : Type) [NonAssocRing α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_NonAssocSemiring (α : Type) [NonAssocSemiring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_Ring (α : Type) [Ring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_Semifield (α : Type) [Semifield α] : MulZeroOneClass α := inferInstance
@[reducible] def via_MulZeroOneClass_Semiring (α : Type) [Semiring α] : MulZeroOneClass α := inferInstance
@[reducible] def via_NegZeroClass_AddCommGroup (α : Type) [AddCommGroup α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_AddGroup (α : Type) [AddGroup α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_CommRing (α : Type) [CommRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_DivisionRing (α : Type) [DivisionRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonAssocRing (α : Type) [NonAssocRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_NonUnitalRing (α : Type) [NonUnitalRing α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_Ring (α : Type) [Ring α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : NegZeroClass α := inferInstance
@[reducible] def via_NegZeroClass_SubtractionMonoid (α : Type) [SubtractionMonoid α] : NegZeroClass α := inferInstance
@[reducible] def via_NonAssocCommRing_CommRing (α : Type) [CommRing α] : NonAssocCommRing α := inferInstance
@[reducible] def via_NonAssocCommSemiring_CommRing (α : Type) [CommRing α] : NonAssocCommSemiring α := inferInstance
@[reducible] def via_NonAssocCommSemiring_CommSemiring (α : Type) [CommSemiring α] : NonAssocCommSemiring α := inferInstance
@[reducible] def via_NonAssocCommSemiring_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonAssocCommSemiring α := inferInstance
@[reducible] def via_NonAssocCommSemiring_Semifield (α : Type) [Semifield α] : NonAssocCommSemiring α := inferInstance
@[reducible] def via_NonAssocRing_CommRing (α : Type) [CommRing α] : NonAssocRing α := inferInstance
@[reducible] def via_NonAssocRing_DivisionRing (α : Type) [DivisionRing α] : NonAssocRing α := inferInstance
@[reducible] def via_NonAssocRing_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonAssocRing α := inferInstance
@[reducible] def via_NonAssocRing_Ring (α : Type) [Ring α] : NonAssocRing α := inferInstance
@[reducible] def via_NonAssocSemiring_CommRing (α : Type) [CommRing α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_CommSemiring (α : Type) [CommSemiring α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_DivisionRing (α : Type) [DivisionRing α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_DivisionSemiring (α : Type) [DivisionSemiring α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_NonAssocRing (α : Type) [NonAssocRing α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_Ring (α : Type) [Ring α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_Semifield (α : Type) [Semifield α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonAssocSemiring_Semiring (α : Type) [Semiring α] : NonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalCommRing_CommRing (α : Type) [CommRing α] : NonUnitalCommRing α := inferInstance
@[reducible] def via_NonUnitalCommSemiring_CommRing (α : Type) [CommRing α] : NonUnitalCommSemiring α := inferInstance
@[reducible] def via_NonUnitalCommSemiring_CommSemiring (α : Type) [CommSemiring α] : NonUnitalCommSemiring α := inferInstance
@[reducible] def via_NonUnitalCommSemiring_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalCommSemiring α := inferInstance
@[reducible] def via_NonUnitalCommSemiring_Semifield (α : Type) [Semifield α] : NonUnitalCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommRing_CommRing (α : Type) [CommRing α] : NonUnitalNonAssocCommRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommRing_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonUnitalNonAssocCommRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommRing_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalNonAssocCommRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_CommRing (α : Type) [CommRing α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_CommSemiring (α : Type) [CommSemiring α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocCommSemiring_Semifield (α : Type) [Semifield α] : NonUnitalNonAssocCommSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_CommRing (α : Type) [CommRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_DivisionRing (α : Type) [DivisionRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_NonAssocRing (α : Type) [NonAssocRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_NonUnitalRing (α : Type) [NonUnitalRing α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocRing_Ring (α : Type) [Ring α] : NonUnitalNonAssocRing α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_CommRing (α : Type) [CommRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_CommSemiring (α : Type) [CommSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_DivisionRing (α : Type) [DivisionRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_DivisionSemiring (α : Type) [DivisionSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonAssocCommRing (α : Type) [NonAssocCommRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonAssocCommSemiring (α : Type) [NonAssocCommSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonAssocRing (α : Type) [NonAssocRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonAssocSemiring (α : Type) [NonAssocSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring (α : Type) [NonUnitalNonAssocCommSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalRing (α : Type) [NonUnitalRing α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_Ring (α : Type) [Ring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_Semifield (α : Type) [Semifield α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalNonAssocSemiring_Semiring (α : Type) [Semiring α] : NonUnitalNonAssocSemiring α := inferInstance
@[reducible] def via_NonUnitalRing_CommRing (α : Type) [CommRing α] : NonUnitalRing α := inferInstance
@[reducible] def via_NonUnitalRing_DivisionRing (α : Type) [DivisionRing α] : NonUnitalRing α := inferInstance
@[reducible] def via_NonUnitalRing_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalRing α := inferInstance
@[reducible] def via_NonUnitalRing_Ring (α : Type) [Ring α] : NonUnitalRing α := inferInstance
@[reducible] def via_NonUnitalSemiring_CommRing (α : Type) [CommRing α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_CommSemiring (α : Type) [CommSemiring α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_DivisionRing (α : Type) [DivisionRing α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_DivisionSemiring (α : Type) [DivisionSemiring α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_NonUnitalRing (α : Type) [NonUnitalRing α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_Ring (α : Type) [Ring α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_Semifield (α : Type) [Semifield α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_NonUnitalSemiring_Semiring (α : Type) [Semiring α] : NonUnitalSemiring α := inferInstance
@[reducible] def via_RightCancelMonoid_CancelCommMonoid (α : Type) [CancelCommMonoid α] : RightCancelMonoid α := inferInstance
@[reducible] def via_RightCancelMonoid_CancelMonoid (α : Type) [CancelMonoid α] : RightCancelMonoid α := inferInstance
@[reducible] def via_RightCancelMonoid_Group (α : Type) [Group α] : RightCancelMonoid α := inferInstance
@[reducible] def via_RightCancelSemigroup_CancelCommMonoid (α : Type) [CancelCommMonoid α] : RightCancelSemigroup α := inferInstance
@[reducible] def via_RightCancelSemigroup_CancelMonoid (α : Type) [CancelMonoid α] : RightCancelSemigroup α := inferInstance
@[reducible] def via_RightCancelSemigroup_Group (α : Type) [Group α] : RightCancelSemigroup α := inferInstance
@[reducible] def via_RightCancelSemigroup_RightCancelMonoid (α : Type) [RightCancelMonoid α] : RightCancelSemigroup α := inferInstance
@[reducible] def via_Ring_CommRing (α : Type) [CommRing α] : Ring α := inferInstance
@[reducible] def via_Ring_DivisionRing (α : Type) [DivisionRing α] : Ring α := inferInstance
@[reducible] def via_Semigroup_CancelCommMonoid (α : Type) [CancelCommMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CancelMonoid (α : Type) [CancelMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommGroupWithZero (α : Type) [CommGroupWithZero α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommMonoid (α : Type) [CommMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommRing (α : Type) [CommRing α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommSemigroup (α : Type) [CommSemigroup α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_CommSemiring (α : Type) [CommSemiring α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivInvMonoid (α : Type) [DivInvMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivInvOneMonoid (α : Type) [DivInvOneMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivisionCommMonoid (α : Type) [DivisionCommMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivisionMonoid (α : Type) [DivisionMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivisionRing (α : Type) [DivisionRing α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_DivisionSemiring (α : Type) [DivisionSemiring α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_Group (α : Type) [Group α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_GroupWithZero (α : Type) [GroupWithZero α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_LeftCancelMonoid (α : Type) [LeftCancelMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_LeftCancelSemigroup (α : Type) [LeftCancelSemigroup α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_Monoid (α : Type) [Monoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_MonoidWithZero (α : Type) [MonoidWithZero α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_NonUnitalRing (α : Type) [NonUnitalRing α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_RightCancelMonoid (α : Type) [RightCancelMonoid α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_RightCancelSemigroup (α : Type) [RightCancelSemigroup α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_Ring (α : Type) [Ring α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_Semifield (α : Type) [Semifield α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_SemigroupWithZero (α : Type) [SemigroupWithZero α] : Semigroup α := inferInstance
@[reducible] def via_Semigroup_Semiring (α : Type) [Semiring α] : Semigroup α := inferInstance
@[reducible] def via_SemigroupWithZero_CommGroupWithZero (α : Type) [CommGroupWithZero α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_CommMonoidWithZero (α : Type) [CommMonoidWithZero α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_CommRing (α : Type) [CommRing α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_CommSemiring (α : Type) [CommSemiring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_DivisionRing (α : Type) [DivisionRing α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_DivisionSemiring (α : Type) [DivisionSemiring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_GroupWithZero (α : Type) [GroupWithZero α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_MonoidWithZero (α : Type) [MonoidWithZero α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_NonUnitalCommSemiring (α : Type) [NonUnitalCommSemiring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_NonUnitalRing (α : Type) [NonUnitalRing α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_NonUnitalSemiring (α : Type) [NonUnitalSemiring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_Ring (α : Type) [Ring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_Semifield (α : Type) [Semifield α] : SemigroupWithZero α := inferInstance
@[reducible] def via_SemigroupWithZero_Semiring (α : Type) [Semiring α] : SemigroupWithZero α := inferInstance
@[reducible] def via_Semiring_CommRing (α : Type) [CommRing α] : Semiring α := inferInstance
@[reducible] def via_Semiring_CommSemiring (α : Type) [CommSemiring α] : Semiring α := inferInstance
@[reducible] def via_Semiring_DivisionRing (α : Type) [DivisionRing α] : Semiring α := inferInstance
@[reducible] def via_Semiring_DivisionSemiring (α : Type) [DivisionSemiring α] : Semiring α := inferInstance
@[reducible] def via_Semiring_Ring (α : Type) [Ring α] : Semiring α := inferInstance
@[reducible] def via_Semiring_Semifield (α : Type) [Semifield α] : Semiring α := inferInstance
@[reducible] def via_SubNegMonoid_AddCommGroup (α : Type) [AddCommGroup α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_AddGroup (α : Type) [AddGroup α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_CommRing (α : Type) [CommRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_DivisionRing (α : Type) [DivisionRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonAssocRing (α : Type) [NonAssocRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_Ring (α : Type) [Ring α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_SubNegZeroMonoid (α : Type) [SubNegZeroMonoid α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegMonoid_SubtractionMonoid (α : Type) [SubtractionMonoid α] : SubNegMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_AddCommGroup (α : Type) [AddCommGroup α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_AddGroup (α : Type) [AddGroup α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_CommRing (α : Type) [CommRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_DivisionRing (α : Type) [DivisionRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonAssocRing (α : Type) [NonAssocRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_Ring (α : Type) [Ring α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubNegZeroMonoid_SubtractionMonoid (α : Type) [SubtractionMonoid α] : SubNegZeroMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_AddCommGroup (α : Type) [AddCommGroup α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_CommRing (α : Type) [CommRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_DivisionRing (α : Type) [DivisionRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonAssocRing (α : Type) [NonAssocRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionCommMonoid_Ring (α : Type) [Ring α] : SubtractionCommMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_AddCommGroup (α : Type) [AddCommGroup α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_AddGroup (α : Type) [AddGroup α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_CommRing (α : Type) [CommRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_DivisionRing (α : Type) [DivisionRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonAssocCommRing (α : Type) [NonAssocCommRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonAssocRing (α : Type) [NonAssocRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonUnitalCommRing (α : Type) [NonUnitalCommRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonUnitalNonAssocCommRing (α : Type) [NonUnitalNonAssocCommRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonUnitalNonAssocRing (α : Type) [NonUnitalNonAssocRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_NonUnitalRing (α : Type) [NonUnitalRing α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_Ring (α : Type) [Ring α] : SubtractionMonoid α := inferInstance
@[reducible] def via_SubtractionMonoid_SubtractionCommMonoid (α : Type) [SubtractionCommMonoid α] : SubtractionMonoid α := inferInstance

example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCancelMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommGroup α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddGroup α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddLeftCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddLeftCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddLeftCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddLeftCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddLeftCancelMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddRightCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddRightCancelMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [AddRightCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [AddRightCancelMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [AddRightCancelMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : LeftCancelMonoid α) = via_LeftCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : RightCancelMonoid α) = via_RightCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Monoid α) = via_Monoid_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Monoid α) = via_Monoid_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CancelMonoid α) = via_CancelMonoid_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CancelMonoid α) = via_CancelMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMagma α) = via_CommMagma_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMagma α) = via_CommMagma_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMonoid α) = via_CommMonoid_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommMonoid α) = via_CommMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvOneClass α) = via_InvOneClass_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelMonoid α) = via_LeftCancelMonoid_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelMonoid α) = via_LeftCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelMonoid α) = via_LeftCancelMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Monoid α) = via_Monoid_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOne α) = via_MulOne_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : MulOneClass α) = via_MulOneClass_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelMonoid α) = via_RightCancelMonoid_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelMonoid α) = via_RightCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelMonoid α) = via_RightCancelMonoid_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_CancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_Group α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroup α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommMonoid α) = via_CommMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommGroupWithZero α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommMonoidWithZero α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddGroup α) = via_AddGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommRing α) = via_NonUnitalNonAssocCommRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommRing α) = via_NonUnitalNonAssocCommRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semiring α) = via_Semiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : Semiring α) = via_Semiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Monoid α) = via_Monoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [CommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivInvOneMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionCommMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddGroup α) = via_AddGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvOneClass α) = via_InvOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semiring α) = via_Semiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : Semiring α) = via_Semiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : InvOneClass α) = via_InvOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [DivisionSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddGroup α) = via_AddGroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommGroupWithZero α) = via_CommGroupWithZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMagma α) = via_CommMagma_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoid α) = via_CommMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemiring α) = via_CommSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : CommSemiring α) = via_CommSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionCommMonoid α) = via_DivisionCommMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionCommMonoid α) = via_DivisionCommMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionSemiring α) = via_DivisionSemiring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : DivisionSemiring α) = via_DivisionSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvOneClass α) = via_InvOneClass_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocCommRing α) = via_NonAssocCommRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocRing α) = via_NonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalCommRing α) = via_NonUnitalCommRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommRing α) = via_NonUnitalNonAssocCommRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommRing α) = via_NonUnitalNonAssocCommRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommRing α) = via_NonUnitalNonAssocCommRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalRing α) = via_NonUnitalRing_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Ring α) = via_Ring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Ring α) = via_Ring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : Semiring α) = via_Semiring_Semifield α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_CommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_DivisionRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_Ring α := by
  with_reducible_and_instances rfl
example (α : Type) [Field α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : LeftCancelMonoid α) = via_LeftCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : LeftCancelSemigroup α) = via_LeftCancelSemigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Monoid α) = via_Monoid_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOne α) = via_MulOne_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : MulOneClass α) = via_MulOneClass_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : RightCancelMonoid α) = via_RightCancelMonoid_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : RightCancelSemigroup α) = via_RightCancelSemigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_CancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Group α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [GroupWithZero α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [LeftCancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [LeftCancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [LeftCancelMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [LeftCancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_LeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [LeftCancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Monoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [MonoidWithZero α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [MulZeroOneClass α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocCommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonAssocSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocCommRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalCommSemiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocCommSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalNonAssocSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalRing α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [NonUnitalSemiring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [RightCancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [RightCancelMonoid α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [RightCancelMonoid α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [RightCancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [RightCancelMonoid α] : (inferInstance : Semigroup α) = via_Semigroup_RightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelCommMonoid α) = via_AddCancelCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCancelMonoid α) = via_AddCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommGroup α) = via_AddCommGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddGroup α) = via_AddGroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddGroup α) = via_AddGroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddGroup α) = via_AddGroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelMonoid α) = via_AddLeftCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddLeftCancelSemigroup α) = via_AddLeftCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelMonoid α) = via_AddRightCancelMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddRightCancelSemigroup α) = via_AddRightCancelSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddLeftCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddRightCancelSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddLeftCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddRightCancelMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocRing α) = via_NonUnitalNonAssocRing_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionCommMonoid α) = via_SubtractionCommMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddCommGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_AddGroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalNonAssocRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_NonUnitalRing α := by
  with_reducible_and_instances rfl
example (α : Type) [Ring α] : (inferInstance : SubtractionMonoid α) = via_SubtractionMonoid_SubtractionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddMonoid α) = via_AddMonoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZero α) = via_AddZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMagma α) = via_CommMagma_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoid α) = via_CommMonoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoid α) = via_CommMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommMonoidWithZero α) = via_CommMonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : CommSemigroup α) = via_CommSemigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Distrib α) = via_Distrib_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvMonoid α) = via_DivInvMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivInvOneMonoid α) = via_DivInvOneMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivisionCommMonoid α) = via_DivisionCommMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : DivisionMonoid α) = via_DivisionMonoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : GroupWithZero α) = via_GroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvOneClass α) = via_InvOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : InvolutiveInv α) = via_InvolutiveInv_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Monoid α) = via_Monoid_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MonoidWithZero α) = via_MonoidWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOne α) = via_MulOne_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulOneClass α) = via_MulOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonAssocCommSemiring α) = via_NonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonAssocSemiring α) = via_NonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalCommSemiring α) = via_NonUnitalCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocCommSemiring α) = via_NonUnitalNonAssocCommSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalNonAssocCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : NonUnitalSemiring α) = via_NonUnitalSemiring_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_DivInvOneMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semigroup α) = via_Semigroup_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommGroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommMonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_GroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalCommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_Semiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semiring α) = via_Semiring_CommSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semifield α] : (inferInstance : Semiring α) = via_Semiring_DivisionSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommMonoid α) = via_AddCommMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddMonoid α) = via_AddMonoid_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZero α) = via_AddZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Distrib α) = via_Distrib_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Distrib α) = via_Distrib_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Monoid α) = via_Monoid_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOne α) = via_MulOne_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOne α) = via_MulOne_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOne α) = via_MulOne_MulOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOne α) = via_MulOne_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOne α) = via_MulOne_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulOneClass α) = via_MulOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_MulZeroOneClass α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalNonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroClass α) = via_MulZeroClass_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : MulZeroOneClass α) = via_MulZeroOneClass_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonAssocSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : NonUnitalNonAssocSemiring α) = via_NonUnitalNonAssocSemiring_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Semigroup α) = via_Semigroup_Monoid α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Semigroup α) = via_Semigroup_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Semigroup α) = via_Semigroup_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : Semigroup α) = via_Semigroup_SemigroupWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_MonoidWithZero α := by
  with_reducible_and_instances rfl
example (α : Type) [Semiring α] : (inferInstance : SemigroupWithZero α) = via_SemigroupWithZero_NonUnitalSemiring α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubNegZeroMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddCommMagma α) = via_AddCommMagma_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddCommSemigroup α) = via_AddCommSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddCommSemigroup α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddCommMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : InvolutiveNeg α) = via_InvolutiveNeg_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionCommMonoid α] : (inferInstance : SubNegZeroMonoid α) = via_SubNegZeroMonoid_SubtractionMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddMonoid α) = via_AddMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddSemigroup α) = via_AddSemigroup_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZero α) = via_AddZero_AddZeroClass α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZero α) = via_AddZero_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_AddMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : AddZeroClass α) = via_AddZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : NegZeroClass α) = via_NegZeroClass_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl
example (α : Type) [SubtractionMonoid α] : (inferInstance : SubNegMonoid α) = via_SubNegMonoid_SubNegZeroMonoid α := by
  with_reducible_and_instances rfl

/-! ## F no es un funtor entre los dos órdenes

Un concepto denota varias clases —monoids, `Monoid` y `AddMonoid`;
group-theory, `Group` y `AddGroup`—, así que la pregunta es si ALGUNA
elección de una clase por concepto hace monótona a F. Cada flecha, sola,
admite alguna; ninguna elección sirve para todas a la vez. El testigo son
cuatro flechas de nuestro orden (en el de Lean y en el de estudio):

* abelian-groups → ring-theory obliga a `AddCommGroup`: `CommGroup` no
  está debajo de ningún anillo (`paso1`);
* group-theory → abelian-groups obliga a una clase aditiva (`paso2`);
* monoids → group-theory obliga a un monoide aditivo (`paso3`);
* monoids → monoids-with-zero, y ningún monoide aditivo está debajo de un
  monoide con cero (`paso4`).

`sobre` es, para cada clase de la que sale una flecha del testigo, la lista
de las que están por encima; Lean comprueba que es cerrada, y con eso
`menor` se lee como un `Bool` (`DosCategorias.alcanza_en`). -/

/-- Lo que está por encima de cada clase que hace falta (vacía en las demás). -/
def sobre_0 : List (List ℕ) :=
  [[],
   [],
   [],
   [],
   [],
   [],
   [],
   [7, 8, 9, 10, 11, 12, 23, 24, 25, 26, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [8, 12, 23, 24, 25, 26, 48, 49, 50, 51, 52, 53, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [9, 11, 12, 57, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [10, 11, 12, 57, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [11, 12, 57, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [12, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [],
   [],
   [15, 33, 34, 35, 41, 42, 46, 47, 52, 53, 68, 69],
   [16, 34, 35, 41, 42, 46, 47, 52, 53, 68, 69],
   [17, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [],
   [],
   [],
   [],
   [22, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 42, 44, 45, 46, 47, 50, 51, 52, 53, 66, 67, 68, 69],
   [31, 35, 40, 42, 45, 47, 51, 53, 67, 69],
   [32, 33, 34, 35, 41, 42, 46, 47, 52, 53, 68, 69],
   [33, 34, 35, 41, 42, 46, 47, 52, 53, 68, 69],
   [34, 35, 41, 42, 46, 47, 52, 53, 68, 69],
   [35, 42, 47, 53, 69],
   [36, 39, 40, 41, 42],
   [],
   [38, 39, 40, 41, 42],
   [39, 40, 41, 42],
   [40, 42],
   [41, 42],
   [42],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [57, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   [],
   []]

def sobre : List (List ℕ) := sobre_0

/-- `x ≤ y` en la jerarquía, leído en la tabla. -/
def B (x y : ℕ) : Bool := (sobre.getD x []).contains y

/-- Las clases de las que sale una flecha del testigo. -/
def fuentes : List ℕ := [7, 8, 9, 10, 11, 12, 15, 16, 17, 22, 30, 31, 32, 33, 34, 35, 36, 38, 39, 40, 41, 42, 54, 55, 56, 57, 58, 59]

/-- La tabla es de verdad lo que está por encima: contiene a cada clase y es
cerrada por los cubrimientos. -/
theorem sobre_cerrada : ∀ x ∈ fuentes, B x x = true ∧
    ∀ e ∈ cubrimientos, B x e.1 = true → B x e.2 = true := by decide

theorem menor_B {x : ℕ} (hx : x ∈ fuentes) {a b : jerarquia.Obj}
    (ha : (a : Fin jerarquia.n).val = x) (h : jerarquia.menor a b) :
    B x (b : Fin jerarquia.n).val = true :=
  jerarquia.alcanza_en (B x) (sobre_cerrada x hx).2
    (by rw [ha]; exact (sobre_cerrada x hx).1) h

/-- Las clases que denota cada concepto del testigo. -/
def denMonoids : List ℕ := [7, 8, 9, 10, 11, 12, 30, 31, 36, 38, 39, 40]
def denMonoidesConCero : List ℕ := [20, 21, 43, 44, 45, 46, 47]
def denGrupos : List ℕ := [15, 16, 17, 22, 32, 33, 34, 35, 41, 54, 55, 56, 57, 58]
def denAbelianos : List ℕ := [42, 59]
def denAnillos : List ℕ := [60, 61, 62, 63, 64, 65, 66]
def addCommGroup : ℕ := 59
def gruposAditivos : List ℕ := [17, 22, 54, 55, 56, 57, 58]
def monoidesAditivos : List ℕ := [7, 8, 9, 10, 11]

theorem fuentes_bien : (∀ x ∈ denMonoids, x ∈ fuentes) ∧ (∀ x ∈ denGrupos, x ∈ fuentes) ∧
    (∀ x ∈ denAbelianos, x ∈ fuentes) := by decide

theorem paso1 : ∀ a ∈ denAbelianos, ∀ r ∈ denAnillos, B a r = true → a = addCommGroup := by
  decide
theorem paso2 : ∀ g ∈ denGrupos, B g addCommGroup = true → g ∈ gruposAditivos := by decide
theorem paso3 : ∀ m ∈ denMonoids, ∀ g ∈ gruposAditivos, B m g = true →
    m ∈ monoidesAditivos := by decide
theorem paso4 : ∀ m ∈ monoidesAditivos, ∀ z ∈ denMonoidesConCero, B m z = false := by
  decide

def monoidsLean : LasDosCategorias.ordenLean.Obj := ⟨276, by decide⟩
def monoidsWithZeroLean : LasDosCategorias.ordenLean.Obj := ⟨282, by decide⟩
def groupTheoryLean : LasDosCategorias.ordenLean.Obj := ⟨278, by decide⟩
def abelianGroupsLean : LasDosCategorias.ordenLean.Obj := ⟨279, by decide⟩
def ringTheoryLean : LasDosCategorias.ordenLean.Obj := ⟨284, by decide⟩
def monoidsEstudio : LasDosCategorias.ordenEstudio.Obj := ⟨245, by decide⟩
def monoidsWithZeroEstudio : LasDosCategorias.ordenEstudio.Obj := ⟨253, by decide⟩
def groupTheoryEstudio : LasDosCategorias.ordenEstudio.Obj := ⟨247, by decide⟩
def abelianGroupsEstudio : LasDosCategorias.ordenEstudio.Obj := ⟨248, by decide⟩
def ringTheoryEstudio : LasDosCategorias.ordenEstudio.Obj := ⟨256, by decide⟩

/-- Los nodos del testigo son esos conceptos en la transcripción, y la
transcripción es el carcaj: lo comprueba el triángulo (`Verdad/Triangulo.lean`). -/
theorem testigo_nombrado :
    LasDosCategorias.nombresLean[276]? = some "monoids" ∧
    LasDosCategorias.nombresLean[282]? = some "monoids-with-zero" ∧
    LasDosCategorias.nombresLean[278]? = some "group-theory" ∧
    LasDosCategorias.nombresLean[279]? = some "abelian-groups" ∧
    LasDosCategorias.nombresLean[284]? = some "ring-theory" ∧
    LasDosCategorias.nombresEstudio[245]? = some "monoids" ∧
    LasDosCategorias.nombresEstudio[253]? = some "monoids-with-zero" ∧
    LasDosCategorias.nombresEstudio[247]? = some "group-theory" ∧
    LasDosCategorias.nombresEstudio[248]? = some "abelian-groups" ∧
    LasDosCategorias.nombresEstudio[256]? = some "ring-theory" :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- **F no es un funtor**: las cuatro flechas están en nuestros dos órdenes,
y ninguna elección de clases —una por concepto, de las que denota— las
respeta a la vez en la jerarquía de Lean. -/
theorem F_no_es_funtor :
    (LasDosCategorias.ordenLean.menor monoidsLean monoidsWithZeroLean ∧
     LasDosCategorias.ordenLean.menor monoidsLean groupTheoryLean ∧
     LasDosCategorias.ordenLean.menor groupTheoryLean abelianGroupsLean ∧
     LasDosCategorias.ordenLean.menor abelianGroupsLean ringTheoryLean ∧
     LasDosCategorias.ordenEstudio.menor monoidsEstudio monoidsWithZeroEstudio ∧
     LasDosCategorias.ordenEstudio.menor monoidsEstudio groupTheoryEstudio ∧
     LasDosCategorias.ordenEstudio.menor groupTheoryEstudio abelianGroupsEstudio ∧
     LasDosCategorias.ordenEstudio.menor abelianGroupsEstudio ringTheoryEstudio) ∧
    ∀ cm cz cg ca cr : jerarquia.Obj,
      (cm : Fin jerarquia.n).val ∈ denMonoids →
      (cz : Fin jerarquia.n).val ∈ denMonoidesConCero →
      (cg : Fin jerarquia.n).val ∈ denGrupos →
      (ca : Fin jerarquia.n).val ∈ denAbelianos →
      (cr : Fin jerarquia.n).val ∈ denAnillos →
      ¬ (jerarquia.menor cm cz ∧ jerarquia.menor cm cg ∧
         jerarquia.menor cg ca ∧ jerarquia.menor ca cr) := by
  refine ⟨⟨Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide), Relation.ReflTransGen.single (by decide)⟩, ?_⟩
  intro cm cz cg ca cr hm hz hg ha hr ⟨h1, h2, h3, h4⟩
  obtain ⟨fm, fg, fa⟩ := fuentes_bien
  have e1 := paso1 _ ha _ hr (menor_B (fa _ ha) rfl h4)
  have b3 := menor_B (fg _ hg) rfl h3
  rw [e1] at b3
  have g' := paso2 _ hg b3
  have m' := paso3 _ hm _ g' (menor_B (fm _ hm) rfl h2)
  have b1 := menor_B (fm _ hm) rfl h1
  rw [paso4 _ m' _ hz] at b1
  exact Bool.noConfusion b1

end MetamathProver.JerarquiaCategoria
