-- ComplexificacionLibre.lean: complexificar sin delgadez, y por que la forma
-- libre TAMPOCO produce emergencia
import Mathlib.CategoryTheory.Yoneda
import Mathlib.CategoryTheory.Limits.FunctorCategory.Basic
import Mathlib.CategoryTheory.Limits.Types.Colimits
import Mathlib.CategoryTheory.Limits.Presheaf

/-!
# La complexificacion libre: todo patron se liga, y nada emerge

## De donde viene la pregunta

`Complexificacion.lean` construye la complexificacion de Ehresmann en el caso
DELGADO —la complecion de MacNeille— y su §8 demuestra que ahi el orden de
complejidad no pasa de 1 (`lub_de_lubs`): el colimite es el supremo y el
supremo es asociativo. La salida es dejar la delgadez y complexificar la
categoria ENTERA: todos los nodos, todos los enlaces de todos los tipos, con
`Hom(a,b)` como conjunto y no como booleano.

La forma canonica de añadirle un colimite a una categoria cualquiera es la de
las pregavillas: el objeto nuevo que liga un patron `P` es el colimite de
`P ⋙ yoneda` en `Cᵒᵖ ⥤ Type u`. Es la complexificacion LIBRE. Antes de
construirla sobre el grafo hay que saber que hace, y este archivo lo demuestra:

1. `colectivo_factoriza` — todo patron, tenga o no colimite en `C`, adquiere uno,
   y todo enlace colectivo de `P` hacia un objeto de `C` factoriza de modo unico
   por el. Es el objetivo «ligar» de la opcion de Ehresmann.
2. `enlace_entrante_por_componente` — todo enlace de un objeto de `C` hacia el
   objeto nuevo PASA POR UNA COMPONENTE de `P`. Los representables son
   «diminutos»: el objeto nuevo no recibe nada que no venga de sus partes.
3. `descomposiciones_conectadas` — si hay un morfismo del objeto de `Q` al de
   `P` (en particular, si son el mismo objeto), cada componente de `Q` va a
   alguna de `P` y el cono conmuta: hay un cluster de `Q` a `P`. Dos
   descomposiciones del mismo objeto libre estan siempre conectadas.
4. `todo_objeto_es_colimite_de_la_base` — por el teorema de densidad, TODO
   objeto de las pregavillas, tambien los que salen de iterar, es colimite de
   un patron de objetos de `C`: su orden de complejidad respecto de `C` es a lo
   sumo 1.

## Lo que eso dice

Por (3), en la complexificacion libre ningun objeto es multifacetico respecto
de patrones de la base: el Principio de Multiplicidad falla, y
`EhresmannLinks.multiplicidad_necesaria_para_complejidad` dice que entonces no
hay enlaces complejos. Por (4), aunque se itere, nada sube de orden 1. Es
reduccionista exactamente como el caso delgado, por otra via: alli por la
asociatividad del supremo, aqui por la densidad de los representables.

Asi que la emergencia de Ehresmann no puede salir de complexificar el grafo
LIBREMENTE. Eso no la descarta: dice donde tiene que estar.

## Donde puede estar

Ehresmann no complexifica libremente. Su complexificacion parte de una
categoria con colimites DECLARADOS —un esbozo— y los respeta; la libre no
respeta ninguno, porque `yoneda` no preserva colimites. La multiplicidad, en su
modelo, es un DATO del sistema: un componente que opera a traves de varias
descomposiciones estructuralmente distintas y no conectadas.

En el grafo hay exactamente eso. Un concepto tiene una descomposicion en la
lectura de Lean (lo que hace falta para escribirlo) y otra en el orden de
estudio (lo que se estudia antes), y nada obliga a que esten conectadas: son
lecturas distintas, y desde el 02-10-2026 son flechas de tipo distinto. Un
concepto asi es multifacetico por dato. El paso siguiente es la
complexificacion relativa a esas descomposiciones declaradas, no la libre.
-/

namespace MetamathProver.ComplexificacionLibre

open CategoryTheory CategoryTheory.Limits Opposite

universe u

variable {C : Type u} [SmallCategory C]

/-- El objeto que la complexificacion libre añade para ligar el patron `P`: el
colimite de sus componentes vistas como pregavillas. -/
noncomputable abbrev ligar {J : Type u} [SmallCategory J] (P : J ⥤ C) :
    Cᵒᵖ ⥤ Type u :=
  colimit (P ⋙ yoneda)

/-- **(1) Ligar.** Todo enlace colectivo de `P` hacia un objeto `A` de `C`
—un co-cono, en terminos de Ehresmann— factoriza de modo UNICO por el objeto
nuevo. Vale para cualquier patron, tenga o no colimite en `C`. -/
theorem colectivo_factoriza {J : Type u} [SmallCategory J] (P : J ⥤ C)
    (s : Cocone P) :
    ∃! h : ligar P ⟶ yoneda.obj s.pt,
      ∀ j, colimit.ι (P ⋙ yoneda) j ≫ h = yoneda.map (s.ι.app j) := by
  refine ⟨colimit.desc (P ⋙ yoneda) (yoneda.mapCocone s), ?_, ?_⟩
  · intro j
    exact colimit.ι_desc (yoneda.mapCocone s) j
  · intro h hh
    apply colimit.hom_ext
    intro j
    rw [hh j]
    exact (colimit.ι_desc (yoneda.mapCocone s) j).symm

/-- **(2) Lo que entra pasa por una componente.** Todo enlace de un objeto `X`
de `C` hacia el objeto que liga `P` es la composicion de un enlace `X ⟶ P_j`
con la pata `j` del cono. El objeto nuevo no recibe nada que no venga de sus
partes: es lo que hace «diminutos» a los representables. -/
theorem enlace_entrante_por_componente {J : Type u} [SmallCategory J]
    (P : J ⥤ C) {X : C} (g : yoneda.obj X ⟶ ligar P) :
    ∃ (j : J) (f : X ⟶ P.obj j), g = yoneda.map f ≫ colimit.ι (P ⋙ yoneda) j := by
  let e := colimitObjIsoColimitCompEvaluation (P ⋙ yoneda) (op X)
  obtain ⟨j, y, hy⟩ := Types.jointly_surjective' (e.hom (yonedaEquiv g))
  refine ⟨j, y, yonedaEquiv.injective ?_⟩
  rw [yonedaEquiv_comp, yonedaEquiv_yoneda_map]
  have h1 : e.inv (colimit.ι ((P ⋙ yoneda) ⋙ (evaluation Cᵒᵖ (Type u)).obj (op X)) j y)
      = (colimit.ι (P ⋙ yoneda) j).app (op X) y :=
    congrFun (colimitObjIsoColimitCompEvaluation_ι_inv (P ⋙ yoneda) j (op X)) y
  rw [← h1, hy]
  simp [e]

/-- **(3) Dos descomposiciones del mismo objeto libre estan conectadas.** Si
hay un morfismo del objeto que liga `Q` al que liga `P` —en particular si son
el mismo objeto—, cada componente de `Q` va a alguna componente de `P`, y la
pata del cono de `Q` es esa flecha seguida de la pata de `P`. Es un cluster de
`Q` a `P`: en la complexificacion libre no hay objetos multifaceticos respecto
de patrones de la base. -/
theorem descomposiciones_conectadas {J J' : Type u} [SmallCategory J]
    [SmallCategory J'] (P : J ⥤ C) (Q : J' ⥤ C) (φ : ligar Q ⟶ ligar P) (k : J') :
    ∃ (j : J) (f : Q.obj k ⟶ P.obj j),
      colimit.ι (Q ⋙ yoneda) k ≫ φ = yoneda.map f ≫ colimit.ι (P ⋙ yoneda) j :=
  enlace_entrante_por_componente P (colimit.ι (Q ⋙ yoneda) k ≫ φ)

/-- **(3') Con el mismo objeto, en los dos sentidos.** Si `Q` y `P` ligan
objetos isomorfos, hay cluster de `Q` a `P` y de `P` a `Q`. -/
theorem mismo_objeto_conectados {J J' : Type u} [SmallCategory J]
    [SmallCategory J'] (P : J ⥤ C) (Q : J' ⥤ C) (e : ligar Q ≅ ligar P) :
    (∀ k : J', ∃ (j : J) (f : Q.obj k ⟶ P.obj j),
        colimit.ι (Q ⋙ yoneda) k ≫ e.hom = yoneda.map f ≫ colimit.ι (P ⋙ yoneda) j) ∧
    (∀ j : J, ∃ (k : J') (f : P.obj j ⟶ Q.obj k),
        colimit.ι (P ⋙ yoneda) j ≫ e.inv = yoneda.map f ≫ colimit.ι (Q ⋙ yoneda) k) :=
  ⟨fun k => descomposiciones_conectadas P Q e.hom k,
   fun j => descomposiciones_conectadas Q P e.inv j⟩

/-- **(4) Reduccionismo de la complexificacion libre.** Todo objeto de las
pregavillas —el que añade `ligar` y cualquiera que salga de iterar— es el
colimite de un patron de objetos de `C`: el de sus elementos. Su orden de
complejidad respecto de la base es a lo sumo 1. Es el teorema de densidad. -/
theorem todo_objeto_es_colimite_de_la_base (F : Cᵒᵖ ⥤ Type u) :
    ∃ (I : Type u) (_ : SmallCategory I) (Q : I ⥤ C) (c : Cocone (Q ⋙ yoneda)),
      c.pt = F ∧ Nonempty (IsColimit c) :=
  ⟨CostructuredArrow yoneda F, inferInstance, CostructuredArrow.proj yoneda F,
    Presheaf.tautologicalCocone F, rfl, ⟨Presheaf.isColimitTautologicalCocone F⟩⟩

end MetamathProver.ComplexificacionLibre
