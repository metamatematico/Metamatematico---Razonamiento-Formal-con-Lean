/-
# Skill Category — Formal Foundations

## What this file proves (honestly)

1. The skill graph is a valid **Quiver** (directed multigraph).
2. The **free category** (path category) on this quiver satisfies all category axioms:
   - Composition (path concatenation) is associative
   - Identity morphisms (empty paths) are left and right units
3. The categorical structure is the FREE CATEGORY on the quiver — NOT a claim about
   colimits or limits in general.

## What this file does NOT prove

- It does NOT prove that any specific node is a colimit in an infinite category.
- It does NOT claim that the Python NetworkX graph IS the category (it's a representation).
- Colimit properties are proven separately in ColimitVerifier.lean for FINITE instances.

## Relationship to the Python system

The Python `SkillCategory` (NetworkX graph) encodes a **quiver**. The mathematical
category is the FREE CATEGORY on that quiver, constructed here. This is a standard
construction: every directed graph generates a free category whose morphisms are
finite paths (including the empty path = identity).

## Why the free category is correct

In the Python system, morphisms compose: if skill A depends on B and B on C,
then A transitively depends on C. This is exactly path composition in the free category.
The identity morphism of a skill is the "no-op" path (a skill trivially relates to itself).
-/

import Mathlib.CategoryTheory.Category.Basic
import Mathlib.Combinatorics.Quiver.Basic
import Mathlib.Combinatorics.Quiver.Path
import Mathlib.CategoryTheory.PathCategory.Basic

namespace MetamathProver.SkillGraph

/-!
## Morphism types in the skill quiver

The Python system has 5 morphism types. Here we encode them as an inductive type.
-/
inductive MorphismKind : Type
  | dependency      -- skill B requires skill A
  | specialization  -- skill B is a special case of skill A
  | analogy         -- skill B is structurally analogous to A
  | translation     -- skill B translates A to a different domain
  | identity        -- reflexive relation (every skill relates to itself)
  deriving DecidableEq, Repr

/-!
## The Skill Quiver

An abstract quiver parameterized by a vertex type V and an edge relation.
The Python system instantiates this with concrete skill IDs and dependency edges.

Note: we use `Prop` (existence) rather than `Type` (data) for the Hom to
keep things simple. The full path structure uses the Quiver instance below.
-/

/-- Abstract skill quiver: V = skill type, edges = morphisms between skills -/
structure SkillQuiverData (V : Type*) where
  /-- Edge relation: edge k from a to b -/
  edge : V → V → MorphismKind → Prop

/-!
## The Free Category on the Skill Quiver

Given any quiver structure on a type V, the PATH CATEGORY (free category) has:
- Objects: elements of V (skill identifiers)
- Morphisms A → B: finite sequences of edges from A to B
- Composition: path concatenation
- Identity: empty path (nil)

Mathlib proves these axioms automatically via `CategoryTheory.Paths`.
-/

/--
**Los axiomas de categoría en la categoría libre del carcaj.** En
`CategoryTheory.Paths V` la composición de caminos es asociativa y el camino
vacío es neutro por los dos lados.

Hasta el 03-10-2026 este teorema demostraba `True`: no respaldaba nada, y la
auditoría de `scripts/auditar_respaldo_lean.py` lo contaba como respaldo de dos
operaciones. Ahora enuncia lo que dice. La categoría con los datos reales del
grafo —sus dos órdenes y la de firmas— está en `DosCategorias.lean` y
`Verdad/LasDosCategorias.lean`.
-/
theorem path_category_axioms (V : Type*) [Quiver V] {a b c d : CategoryTheory.Paths V}
    (f : a ⟶ b) (g : b ⟶ c) (h : c ⟶ d) :
    CategoryTheory.CategoryStruct.comp (CategoryTheory.CategoryStruct.comp f g) h =
        CategoryTheory.CategoryStruct.comp f (CategoryTheory.CategoryStruct.comp g h) ∧
      CategoryTheory.CategoryStruct.comp (CategoryTheory.CategoryStruct.id a) f = f ∧
      CategoryTheory.CategoryStruct.comp f (CategoryTheory.CategoryStruct.id b) = f :=
  ⟨CategoryTheory.Category.assoc f g h, CategoryTheory.Category.id_comp f,
   CategoryTheory.Category.comp_id f⟩

/-!
## What the free category gives us (and what it doesn't)

The free category on the skill quiver:

✅ IS a proper mathematical category (all axioms hold)
✅ Has well-defined composition (path concatenation is associative)
✅ Has identity morphisms (empty paths)
✅ Transitivity of dependencies is captured by morphism composition

❌ Does NOT automatically have all colimits (free categories rarely do)
❌ The universal property of colimits must be proven separately for each instance
❌ Claims about colimits require working in a QUOTIENT of the free category

## The correct claim about "colimits" in the Python system

What the Python system implements when it creates an "integration node" I for
a diagram D is:

  Given the FINITE set of currently known skills G_n = {s_1, ..., s_n},
  node I is a colimit of diagram D in the FULL SUBCATEGORY spanned by G_n.

This is a FINITE, DECIDABLE property. It is verified in ColimitVerifier.lean.

The claim is NOT: "I is a colimit in the free category over all possible skills."
The claim IS: "I is a colimit in the finite subcategory of currently known skills."

This distinction is mathematically essential.
-/

end MetamathProver.SkillGraph
