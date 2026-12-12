-- CarcajEnCat.lean: el carcaj dentro de Cat, donde su traducción sí es un funtor
import Mathlib.Algebra.Category.Ring.Basic
import Mathlib.Algebra.Category.Grp.EquivalenceGroupAddGroup
import Mathlib.Algebra.Category.Grp.Adjunctions
import Mathlib.Algebra.Category.GrpWithZero
import Mathlib.CategoryTheory.PathCategory.Basic
import Mathlib.CategoryTheory.Category.Cat
import Mathlib.Data.ZMod.Basic
import Mathlib.Data.ZMod.Units

/-!
# El carcaj dentro de `Cat`

## De dónde viene

El 25-10-2026 el usuario: «nuestro carcaj sí debería de ser un ETCC, y habría
una traducción a Tipos hacia Lean». Un carcaj finito no puede ser un MODELO de
ETCC —todo modelo contiene **1**, **2**, **3** y exponenciales—, pero sí una
teoría escrita en su lenguaje: cada concepto, una constante de tipo
«categoría»; cada flecha, una de tipo «funtor». La traducción a tipos es
interpretarla en el `Cat` de Mathlib, que es `Cat(Type)`: los modelos de la
versión 2-categórica son de esa forma (Hughes y Miranda, TAC 43, 2025).

El proyecto ya no habla así desde el 31-10 y el 06-11-2026. El carcaj, con
sus relaciones, es la sintaxis del grafo de conceptos, y su lectura en `Cat`,
en sentido contrario a las flechas, es la metacategoría de conceptos. ETCC
salió del vocabulario; lo que queda de esa idea es este fichero: cada concepto
una categoría, cada flecha un funtor.

Y la semántica categórica de la teoría de tipos dependientes precisa qué
significa traducir a tipos: un tipo dependiente ES un morfismo de presentación.
La clase `Group : Type → Type` es un tipo dependiente sobre `α : Type`, y
`forget GrpCat : GrpCat ⥤ Type` su morfismo de presentación; la categoría
empaquetada es su comprensión. Una flecha del carcaj se lee en `Cat` al revés,
como el funtor de la comprensión de quien requiere en la de lo requerido.

## Qué se demuestra aquí

Sobre los cinco conceptos del testigo de `F_no_es_funtor`
(`Verdad/JerarquiaCategoria.lean`), con las flechas del carcaj vivo entre ellos
y dos de las cuatro paralelas group-theory → ring-theory:

* `traduccion` existe: un funtor desde la categoría de caminos hasta `Catᵒᵖ`,
  con UNA categoría por concepto, sacada de su propia lista de denotaciones
  (`Verdad/Triangulo.lean`). El testigo que impide la denotación `F` hacia el
  orden de clases no aparece en `Cat`: la flecha group-theory → abelian-groups
  pasa de notación aditiva a multiplicativa con `AddGrpCat.toGrp`, que es un
  funtor y no una instancia (`cambio_de_notacion_no_es_instancia`). Se llama
  `traduccion` y no `F` a propósito: `F`, la denotación hacia el orden de
  clases, NO es un funtor, y eso sigue demostrado.
* `paralelas_distintas`: dos paralelas van a funtores distintos, el grupo
  aditivo y las unidades, que sobre `ZMod 5` tienen 5 y 4 elementos.
* `no_pasa_por_un_orden`: por eso la traducción no se factoriza por ninguna
  categoría delgada. La traducción sale de `K` o de la categoría libre, nunca de los
  órdenes.
* `aditivo_sobre_Type` y `cambio_de_notacion_sobre_Type`: esos funtores viven
  sobre `Type` —olvidar después da el mismo olvido—, por reflexividad.
  `unidades_no_sobre_Type`: las unidades no, porque cambian el portador.
* `sobre_Type_comp`: lo que vive sobre `Type` compone. Lo usa el certificado
  generado del carcaj entero (`Verdad/CarcajEnCatCertificado.lean`).

## Qué no dice

Son 5 conceptos de 367. De las cuatro paralelas, el grafo sí nombra la
construcción de tres —grupo-aditivo, grupo-unidades y grupo-trivial, en
`nucleo/graph/no_delgado.py::MORFISMOS_CERTIFICADOS`, con su teorema en
`MorfismosGrupoAnillo.lean`— y solo la curada no lleva ninguna. Este fichero no
lee esas etiquetas: el aditivo y las unidades son una elección suya.
monoids-with-zero va a `GrpWithZero` porque Mathlib no tiene categoría de
monoides con cero; no está en su lista de denotaciones (`lean=None` en
`interpretacion.py`), es su ancla, y es una aproximación.
-/

open CategoryTheory Opposite

namespace MetamathProver.CarcajEnCat

inductive Concepto
  | monoids | monoidsWithZero | groupTheory | abelianGroups | ringTheory

/-- `A ⟶ B` es «B requiere A», como DEPENDENCY en el grafo. -/
inductive Flecha : Concepto → Concepto → Type
  | m_mz : Flecha .monoids .monoidsWithZero
  | m_g : Flecha .monoids .groupTheory
  | g_ab : Flecha .groupTheory .abelianGroups
  | ab_r : Flecha .abelianGroups .ringTheory
  | g_r₁ : Flecha .groupTheory .ringTheory
  | g_r₂ : Flecha .groupTheory .ringTheory

instance : Quiver Concepto := ⟨Flecha⟩

/-- Cada concepto, a una categoría de su lista de denotaciones; monoids-with-zero,
a su ancla `GrpWithZero` (ver arriba). -/
def categoria : Concepto → Cat.{0, 1}
  | .monoids => Cat.of MonCat.{0}
  | .monoidsWithZero => Cat.of GrpWithZero.{0}
  | .groupTheory => Cat.of GrpCat.{0}
  | .abelianGroups => Cat.of AddCommGrpCat.{0}
  | .ringTheory => Cat.of RingCat.{0}

/-- El grupo aditivo de un anillo, escrito multiplicativamente: la
interpretación por términos de `MorfismosGrupoAnillo.lean`. -/
def aditivo : RingCat.{0} ⥤ GrpCat.{0} :=
  forget₂ RingCat AddCommGrpCat ⋙ forget₂ AddCommGrpCat AddGrpCat ⋙ AddGrpCat.toGrp

/-- El grupo de unidades de un anillo: un funtor legítimo que no es
interpretación. -/
def unidades : RingCat.{0} ⥤ GrpCat.{0} :=
  forget₂ RingCat SemiRingCat ⋙ forget₂ SemiRingCat MonCat ⋙ MonCat.units

/-- Cada flecha, a un funtor en sentido contrario. -/
def funtor : {a b : Concepto} → Flecha a b → (categoria b ⟶ categoria a)
  | _, _, .m_mz => (forget₂ GrpWithZero.{0} MonCat.{0}).toCatHom
  | _, _, .m_g => (forget₂ GrpCat.{0} MonCat.{0}).toCatHom
  | _, _, .g_ab => (forget₂ AddCommGrpCat.{0} AddGrpCat.{0} ⋙ AddGrpCat.toGrp).toCatHom
  | _, _, .ab_r => (forget₂ RingCat.{0} AddCommGrpCat.{0}).toCatHom
  | _, _, .g_r₁ => aditivo.toCatHom
  | _, _, .g_r₂ => unidades.toCatHom

/-- El carcaj en `Catᵒᵖ`: las flechas se invierten. -/
def φ : Concepto ⥤q Catᵒᵖ where
  obj c := op (categoria c)
  map f := (funtor f).op

/-- **La traducción, en `Cat`.** Sale de la categoría de caminos del carcaj por
su propiedad universal: un funtor sin excepciones, con un objeto por concepto. -/
def traduccion : Paths Concepto ⥤ Catᵒᵖ := Paths.lift φ

/-! ## El cambio de notación es un término, no una instancia

El testigo de `F_no_es_funtor` necesita pasar de `AddCommGroup α` a un grupo
multiplicativo. Como tipo dependiente sobre `α` el mapa existe, porque
`Multiplicative α` es `α` por definición; pero la síntesis de instancias no lo
encuentra, y el orden de clases es el de la síntesis de instancias. -/

/-- El mapa fibra a fibra `AddGroup α → Group α`. -/
abbrev cambioDeNotacion (α : Type) [AddGroup α] : Group α :=
  (inferInstance : Group (Multiplicative α))

/-- La síntesis de instancias no lo encuentra: falla si algún día lo hiciera. -/
theorem cambio_de_notacion_no_es_instancia (α : Type) [AddGroup α] :
    Nonempty (Group α) := by
  fail_if_success exact ⟨inferInstance⟩
  exact ⟨cambioDeNotacion α⟩

/-! ## Las paralelas no se pueden identificar -/

/-- Sobre `ZMod 5` el grupo aditivo tiene 5 elementos y el de unidades 4. -/
theorem aditivo_ne_unidades : aditivo ≠ unidades := by
  intro h
  have h₁ : Nat.card (aditivo.obj (RingCat.of (ZMod 5))) = 5 := by
    -- `Multiplicative (ZMod 5)` es `ZMod 5` por definición
    show Nat.card (ZMod 5) = 5
    rw [Nat.card_eq_fintype_card, ZMod.card]
  have h₂ : Nat.card (unidades.obj (RingCat.of (ZMod 5))) = 4 := by
    show Nat.card (ZMod 5)ˣ = 4
    rw [Nat.card_eq_fintype_card]
    decide
  rw [h] at h₁
  omega

theorem paralelas_distintas : φ.map Flecha.g_r₁ ≠ φ.map Flecha.g_r₂ := by
  intro h
  exact aditivo_ne_unidades
    (congrArg (fun x : φ.obj .groupTheory ⟶ φ.obj .ringTheory => x.unop.toFunctor) h)

theorem paralelas_distintas_en_la_traduccion :
    traduccion.map (Quiver.Hom.toPath Flecha.g_r₁)
      ≠ traduccion.map (Quiver.Hom.toPath Flecha.g_r₂) := by
  rw [traduccion, Paths.lift_toPath, Paths.lift_toPath]
  exact paralelas_distintas

/-- **La traducción no pasa por ningún orden.** Si saliera de una categoría
delgada, las dos paralelas tendrían la misma imagen. -/
theorem no_pasa_por_un_orden {Q : Type*} [Category Q] [Quiver.IsThin Q]
    (π : Paths Concepto ⥤ Q) (G : Q ⥤ Catᵒᵖ) : π ⋙ G ≠ traduccion := by
  intro h
  have e₁ := Functor.congr_hom h (Quiver.Hom.toPath Flecha.g_r₁)
  have e₂ := Functor.congr_hom h (Quiver.Hom.toPath Flecha.g_r₂)
  have igual : (π ⋙ G).map (Quiver.Hom.toPath Flecha.g_r₁)
      = (π ⋙ G).map (Quiver.Hom.toPath Flecha.g_r₂) := by
    simp only [Functor.comp_map]
    congr 1
    exact Subsingleton.elim _ _
  rw [e₁, e₂] at igual
  simp only [cancel_epi, cancel_mono] at igual
  exact paralelas_distintas_en_la_traduccion igual

/-! ## Sobre `Type` o no

Una flecha que vive SOBRE `Type` —olvidar después da el mismo olvido— es un
mapa fibra a fibra entre tipos dependientes. `HasForget₂` lleva esa ecuación
como campo (`forget_comp`): son los funtores algebraicos de Lawvere. Una que
cambia el portador, no. -/

/-- El grupo aditivo vive sobre `Type`, en la nariz. -/
theorem aditivo_sobre_Type : aditivo ⋙ forget GrpCat = forget RingCat :=
  CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl)

/-- El cambio de notación también: `Multiplicative α` es `α` por definición. -/
theorem cambio_de_notacion_sobre_Type :
    (forget₂ AddCommGrpCat AddGrpCat ⋙ AddGrpCat.toGrp) ⋙ forget GrpCat
      = forget AddCommGrpCat :=
  CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl)

/-- Las unidades no: cambian el portador (`Rˣ` no es `R`). -/
theorem unidades_no_sobre_Type : unidades ⋙ forget GrpCat ≠ forget RingCat := by
  intro h
  have e := congrArg (fun G : RingCat.{0} ⥤ Type => Nat.card (G.obj (RingCat.of (ZMod 5)))) h
  have h₁ : Nat.card ((unidades ⋙ forget GrpCat).obj (RingCat.of (ZMod 5))) = 4 := by
    show Nat.card (ZMod 5)ˣ = 4
    rw [Nat.card_eq_fintype_card]
    decide
  have h₂ : Nat.card ((forget RingCat).obj (RingCat.of (ZMod 5))) = 5 := by
    show Nat.card (ZMod 5) = 5
    rw [Nat.card_eq_fintype_card, ZMod.card]
  simp only at e
  omega

universe w

/-- **Lo que vive sobre `Type` compone.** Una cadena de funtores que viven
sobre `Type` vive sobre `Type`. -/
theorem sobre_Type_comp {X Y Z : Type*} [Category* X] [Category* Y] [Category* Z]
    {FX : X → X → Type*} {CX : X → Type w} [∀ a b, FunLike (FX a b) (CX a) (CX b)]
    [ConcreteCategory.{w} X FX]
    {FY : Y → Y → Type*} {CY : Y → Type w} [∀ a b, FunLike (FY a b) (CY a) (CY b)]
    [ConcreteCategory.{w} Y FY]
    {FZ : Z → Z → Type*} {CZ : Z → Type w} [∀ a b, FunLike (FZ a b) (CZ a) (CZ b)]
    [ConcreteCategory.{w} Z FZ]
    (P : X ⥤ Y) (Q : Y ⥤ Z) (hP : P ⋙ forget Y = forget X) (hQ : Q ⋙ forget Z = forget Y) :
    (P ⋙ Q) ⋙ forget Z = forget X := by
  rw [Functor.assoc, hQ, hP]

end MetamathProver.CarcajEnCat
