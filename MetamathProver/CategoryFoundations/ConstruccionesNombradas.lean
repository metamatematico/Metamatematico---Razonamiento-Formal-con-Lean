-- ConstruccionesNombradas.lean: los testigos de las construcciones nombradas
-- que no son de multiplicidad
import Mathlib.Algebra.Category.ModuleCat.Abelian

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

end MetamathProver.ConstruccionesNombradas
