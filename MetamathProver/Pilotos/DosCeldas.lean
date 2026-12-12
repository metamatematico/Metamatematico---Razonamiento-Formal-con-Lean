-- DosCeldas.lean: la primera 2-celda de la metacategoría, fuera de la compilación por defecto
import MetamathProver.CategoryFoundations.CarcajEnCat
import Mathlib.CategoryTheory.Category.Cat.Adjunction

/-!
# Hacia la dimensión 2: una 2-celda que no es invertible

## De dónde viene

El usuario (30-10-2026) fijó el lenguaje del proyecto: el objeto es la
metacategoría de conceptos, una teoría en el lenguaje de ETCC con ET2CC como su
extensión 2-categórica; «carcaj» nombra solo su sintaxis. Ese vocabulario se
sustituyó el 31-10 y el 06-11-2026: hoy el carcaj con relaciones es la
sintaxis, la metacategoría es su lectura en `Cat` y lo que aquí se prueba es la
dimensión 2 de esa lectura; ETCC y ET2CC ya no se usan. En dimensión 1, la
traducción (`CarcajEnCat.lean`) manda dos flechas paralelas
group-theory → ring-theory a funtores distintos, el grupo aditivo y el de
unidades (`paralelas_distintas`). Lo que relaciona funtores paralelos son las
2-celdas: transformaciones naturales.

## Qué se comprueba aquí

* `inclusionDeUnidades`: la 2-celda de «unidades, y luego olvidar el grupo» al
  monoide multiplicativo del anillo. Es la counidad de
  `forget₂ GrpCat MonCat ⊣ MonCat.units`, puesta detrás del olvido del anillo a
  su monoide multiplicativo.
* `no_es_iso`: no es invertible; sobre `ZMod 5` su componente va de 4
  elementos a 5.
* `conjuntosComoCategorias`: los conjuntos como categorías discretas,
  `typeToCat ⊣ Cat.objects`, ya son una adjunción de Mathlib (la definición de
  Lawvere de los conjuntos dentro de la categoría de las categorías).
* `conjuntosYAnillos`: `Type 0` y `RingCat` son objetos del mismo `Cat.{0, 1}`
  en el que cae la traducción.

## Qué no dice

Es el principio del piloto de 2-celdas, que sigue pendiente del usuario: no hay
aún 2-celdas en el grafo ni una traducción 2-funtorial. Comprobado el 26-10-2026
en el scratch de la sesión y guardado aquí el 30-10; no entra en `lake build`
(compruébese con `lake env lean MetamathProver/Pilotos/DosCeldas.lean`).
-/

open CategoryTheory MetamathProver.CarcajEnCat

namespace MetamathProver.Pilotos.DosCeldas

/-- La 2-celda: de «unidades, y luego olvidar el grupo» al monoide
multiplicativo del anillo. -/
noncomputable def inclusionDeUnidades :
    unidades ⋙ forget₂ GrpCat MonCat ⟶ forget₂ RingCat SemiRingCat ⋙ forget₂ SemiRingCat MonCat :=
  Functor.whiskerLeft (forget₂ RingCat SemiRingCat ⋙ forget₂ SemiRingCat MonCat)
    GrpCat.forget₂MonAdj.counit

/-- Y no es un isomorfismo: sobre `ZMod 5` su componente va de 4 elementos a 5. -/
theorem no_es_iso : ¬ IsIso inclusionDeUnidades := by
  intro h
  let X := RingCat.of (ZMod 5)
  let e := ((forget MonCat).mapIso (asIso (inclusionDeUnidades.app X))).toEquiv
  have h₁ : Nat.card ((forget MonCat).obj ((unidades ⋙ forget₂ GrpCat MonCat).obj X)) = 4 := by
    show Nat.card (ZMod 5)ˣ = 4
    rw [Nat.card_eq_fintype_card]
    decide
  have h₂ : Nat.card ((forget MonCat).obj
      ((forget₂ RingCat SemiRingCat ⋙ forget₂ SemiRingCat MonCat).obj X)) = 5 := by
    show Nat.card (ZMod 5) = 5
    rw [Nat.card_eq_fintype_card, ZMod.card]
  have h₃ := Nat.card_congr e
  omega

/-- Los conjuntos como categorías discretas: una adjunción que Mathlib ya trae. -/
def conjuntosComoCategorias : typeToCat.{0} ⊣ Cat.objects.{0, 0} :=
  Cat.typeToCatObjectsAdj

/-- `Type 0` y `RingCat` son objetos del mismo `Cat.{0, 1}`. -/
def conjuntosYAnillos : Cat.{0, 1} × Cat.{0, 1} := (Cat.of (Type 0), Cat.of RingCat.{0})

end MetamathProver.Pilotos.DosCeldas

#print axioms MetamathProver.Pilotos.DosCeldas.no_es_iso
