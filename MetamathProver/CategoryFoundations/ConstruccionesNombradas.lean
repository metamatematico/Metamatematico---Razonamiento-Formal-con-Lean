-- ConstruccionesNombradas.lean: los testigos de las construcciones nombradas
-- que no son de multiplicidad
import Mathlib.Algebra.Category.ModuleCat.Abelian
import Mathlib.CategoryTheory.Abelian.FreydMitchell

/-!
# Testigos de construcciones nombradas

Una flecha del grafo puede llevar una **construcción nombrada**: la etiqueta que
dice qué construcción matemática la realiza. `MultiplicidadDelGrafo.lean`
certifica las que vienen en grupo —dos o más construcciones entre los mismos
objetos que el kernel separa por cómputo—. Este archivo certifica las que van
solas: cada teorema cita el hecho de Mathlib que hace verdadera la
construcción, y la flecha lo nombra en sus metadatos (`teorema_lean`).

## «modulos-abeliana»

La dependencia curada `homological-algebra-cat → homological-algebra`: el
álgebra homológica de módulos se escribe sobre la de categorías abelianas
porque los módulos sobre un anillo forman una categoría abeliana. En Mathlib
eso es la instancia `ModuleCat.abelian`
(`Mathlib.Algebra.Category.ModuleCat.Abelian`).

## «freyd-mitchell»

La traducción `homological-algebra → homological-algebra-cat`, que va en sentido
contrario a la dependencia anterior. Toda categoría abeliana se sumerge de forma
plena, fiel y exacta en una categoría de módulos: lo que se demuestra para
módulos sobre diagramas finitos se traslada a cualquier categoría abeliana. Es
el teorema de inmersión de Freyd–Mitchell, `CategoryTheory.Abelian.freyd_mitchell`
(`Mathlib.CategoryTheory.Abelian.FreydMitchell`). En la literatura se enuncia
para categorías pequeñas; Mathlib no lo exige, porque pasa por `AsSmall` y
aterriza en `ModuleCat.{max u v}`.

Es una TRADUCCIÓN y no una dependencia. Una dependencia en este sentido
cerraría un ciclo con la de arriba, y el orden de Lean dejaría de ser
antisimétrico. Las traducciones no entran en los órdenes.
-/

universe u v

namespace MetamathProver.ConstruccionesNombradas

open CategoryTheory

/-- **«modulos-abeliana»**: para todo anillo `R`, los `R`-módulos forman una
categoría abeliana. Es la instancia `ModuleCat.abelian` de Mathlib, citada por
su nombre. -/
theorem modulos_abeliana (R : Type u) [Ring R] :
    Nonempty (Abelian (ModuleCat.{v} R)) :=
  ⟨ModuleCat.abelian⟩

/-- **«freyd-mitchell»**: toda categoría abeliana `C` admite un funtor pleno,
fiel y exacto —conserva límites y colímites finitos— a la categoría de módulos
sobre algún anillo. Es el teorema de Mathlib
`CategoryTheory.Abelian.freyd_mitchell`, citado por su nombre. -/
theorem freyd_mitchell_traduccion (C : Type u) [Category.{v} C] [Abelian C] :
    ∃ (R : Type (max u v)) (_ : Ring R) (F : C ⥤ ModuleCat.{max u v} R),
      F.Full ∧ F.Faithful ∧ Limits.PreservesFiniteLimits F ∧
        Limits.PreservesFiniteColimits F :=
  Abelian.freyd_mitchell C

end MetamathProver.ConstruccionesNombradas
