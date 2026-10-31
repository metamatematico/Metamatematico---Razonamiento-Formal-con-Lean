"""
Mathematical Domain Skills
==========================

Higher-level mathematical domain skills (levels 1-2) that build on
the foundational pillar skills (level 0).

Adapted from the lean-proving-skills library which covers 13 categories
of mathematical knowledge for Lean 4 proof automation.

Categories:
  Algebra, Geometry, Analysis, Topology, Logic, Number Theory,
  Combinatorics, Probability, Set Theory, Category Theory,
  Computation, Optimization

Each skill is assigned:
  - A primary pillar (SET, CAT, LOG, TYPE)
  - A hierarchical level (1 = basic domain, 2 = advanced/cross-domain)
  - Dependencies on foundational pillar skills (level 0)
  - Dependencies on other domain skills where applicable
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from nucleo.types import Skill, MorphismType, PillarType
from nucleo.pillars import areas as _areas
from nucleo.graph.category import SkillCategory


# =========================================================================
# SKILL DEFINITIONS
# =========================================================================

@dataclass
class DomainSkillDef:
    """Definition of a mathematical domain skill."""
    id: str
    name: str
    description: str
    pillar: PillarType
    level: int
    # LO QUE LEAN NECESITA: «para escribir esta skill en Lean hace falta
    # aquella». Son aristas DEPENDENCY, y Lean las juzga y certifica.
    dependencies: list[str] = field(default_factory=list)
    category: str = ""
    # LO QUE SE ESTUDIA ANTES SIN QUE LEAN LO VEA: el orden de estudio, la
    # navegacion. Son aristas STUDY. Se separaron el 02-10-2026: Lean juzgo
    # cada dependencia curada y en 87 no ve que una necesite a la otra —72 de
    # navegacion y 15 de la narrativa conjuntista— (`data/verdad.json`). No
    # sobran: son las que hacen navegable el grafo. Antes iban en
    # `dependencies` y DEPENDENCY cargaba dos lecturas a la vez.
    estudio: list[str] = field(default_factory=list)
    # Terminos (ES + EN) para emparejar consultas con esta skill. Los nombres
    # e IDs estan en ingles, asi que sin esto ninguna consulta en español
    # encuentra la skill y el grafo de la vista Visual sale equivocado.
    keywords: list[str] = field(default_factory=list)


# -- Algebra (7 skills) ---------------------------------------------------

ALGEBRA_SKILLS = [
    DomainSkillDef(
        id="group-theory", name="Group Theory",
        description="Groups, subgroups, homomorphisms, Sylow theorems, classification",
        pillar=PillarType.SET, level=1,
        # `monoids` debajo (tanda 2, 29-09-2026): `Group` extiende `Monoid`.
        dependencies=["monoids"],
        estudio=["zfc-axioms"],
        category="algebra",
    ),
    DomainSkillDef(
        id="ring-theory", name="Ring Theory",
        description="Rings, ideals, quotients, PIDs, UFDs, polynomial rings",
        pillar=PillarType.SET, level=1,
        # `abelian-groups` (03-10-2026): `Ring` extiende `AddCommGroup`. La
        # jerarquia de clases de Mathlib lo ordena y el grafo no lo hacia; lo
        # vio el piloto de las dos categorias (`scripts/jerarquia_de_mathlib.py`).
        # `semirings` (tanda 3, 03-10-2026): `Ring` extiende `Semiring`.
        dependencies=["group-theory", "abelian-groups", "semirings"],
        estudio=["zfc-axioms"],
        category="algebra",
    ),
    DomainSkillDef(
        id="field-theory", name="Field Theory",
        description="Field extensions, Galois theory, algebraic closure, splitting fields",
        pillar=PillarType.SET, level=1,
        # `commutative-algebra` (03-10-2026): `Field` extiende `CommRing`. Era
        # lo unico que impedia levantar las flechas de la imagen en el piloto.
        # `division-rings` (tanda 3, 03-10-2026): `Field` extiende `DivisionRing`.
        dependencies=["ring-theory", "commutative-algebra", "division-rings"],
        category="algebra",
    ),
    DomainSkillDef(
        id="module-theory", name="Module Theory",
        description="Modules, exact sequences, tensor products, flatness",
        pillar=PillarType.SET, level=1,
        dependencies=["ring-theory"],
        category="algebra",
    ),
    DomainSkillDef(
        id="commutative-algebra", name="Commutative Algebra",
        description="Noetherian rings, localization, primary decomposition, Krull dimension",
        pillar=PillarType.SET, level=1,
        dependencies=["ring-theory"],
        estudio=["module-theory"],
        category="algebra",
    ),
    DomainSkillDef(
        id="homological-algebra", name="Homological Algebra",
        description="Chain complexes, derived functors, Ext, Tor, spectral sequences",
        pillar=PillarType.CAT, level=2,
        dependencies=[],
        estudio=["module-theory", "functors"],
        category="algebra",
    ),
    DomainSkillDef(
        id="representation-theory", name="Representation Theory",
        description="Group representations, characters, Schur's lemma, Maschke's theorem",
        pillar=PillarType.SET, level=2,
        dependencies=["group-theory", "module-theory"],
        category="algebra",
    ),
]

# -- Geometry (6 skills) --------------------------------------------------

GEOMETRY_SKILLS = [
    DomainSkillDef(
        id="euclidean-geometry", name="Euclidean Geometry",
        description="Metric spaces, inner product spaces, convexity, classical constructions",
        pillar=PillarType.SET, level=1,
        dependencies=[],
        estudio=["zfc-axioms"],
        category="geometry",
    ),
    DomainSkillDef(
        id="projective-geometry", name="Projective Geometry",
        description="Projective spaces, duality, cross-ratio, homogeneous coordinates",
        pillar=PillarType.SET, level=1,
        dependencies=[],
        estudio=["euclidean-geometry"],
        category="geometry",
    ),
    DomainSkillDef(
        id="differential-geometry", name="Differential Geometry",
        description="Manifolds, tangent bundles, connections, curvature, Riemannian geometry",
        pillar=PillarType.SET, level=2,
        dependencies=["real-analysis", "point-set-topology"],
        category="geometry",
    ),
    DomainSkillDef(
        id="algebraic-geometry", name="Algebraic Geometry",
        description="Varieties, schemes, sheaves, cohomology, divisors",
        pillar=PillarType.CAT, level=2,
        dependencies=["commutative-algebra"],
        estudio=["functors"],
        category="geometry",
    ),
    DomainSkillDef(
        id="symplectic-geometry", name="Symplectic Geometry",
        description="Symplectic manifolds, Hamiltonian mechanics, moment maps",
        pillar=PillarType.SET, level=2,
        dependencies=["differential-geometry", "real-analysis"],
        category="geometry",
    ),
    DomainSkillDef(
        id="complex-geometry", name="Complex Geometry",
        description="Complex manifolds, Kahler geometry, Hodge theory",
        pillar=PillarType.SET, level=2,
        dependencies=[],
        estudio=["complex-analysis", "differential-geometry"],
        category="geometry",
    ),
]

# -- Analysis (6 skills) --------------------------------------------------

ANALYSIS_SKILLS = [
    DomainSkillDef(
        id="real-analysis", name="Real Analysis",
        description="Limits, continuity, differentiation, integration, measure theory",
        pillar=PillarType.SET, level=1,
        # `ordered-rings` debajo (tanda 2): R es el cuerpo ordenado completo.
        dependencies=["ordered-rings"],
        estudio=["zfc-axioms"],
        category="analysis",
    ),
    DomainSkillDef(
        id="complex-analysis", name="Complex Analysis",
        description="Holomorphic functions, Cauchy theory, residues, conformal maps",
        pillar=PillarType.SET, level=1,
        dependencies=["real-analysis"],
        category="analysis",
    ),
    DomainSkillDef(
        id="functional-analysis", name="Functional Analysis",
        description="Banach/Hilbert spaces, bounded operators, spectral theory, distributions",
        pillar=PillarType.SET, level=2,
        dependencies=["point-set-topology"],
        estudio=["real-analysis"],
        category="analysis",
    ),
    DomainSkillDef(
        id="harmonic-analysis", name="Harmonic Analysis",
        description="Fourier analysis, singular integrals, Littlewood-Paley, wavelets",
        pillar=PillarType.SET, level=2,
        dependencies=[],
        estudio=["real-analysis", "functional-analysis"],
        category="analysis",
    ),
    DomainSkillDef(
        id="pde-techniques", name="PDE Techniques",
        description="Elliptic/parabolic/hyperbolic PDEs, Sobolev spaces, weak solutions",
        pillar=PillarType.SET, level=2,
        dependencies=["real-analysis", "functional-analysis"],
        category="analysis",
    ),
    DomainSkillDef(
        id="operator-theory", name="Operator Theory",
        description="Bounded/unbounded operators, C*-algebras, von Neumann algebras",
        pillar=PillarType.CAT, level=2,
        dependencies=[],
        estudio=["functional-analysis", "functors"],
        category="analysis",
    ),
]

# -- Topology (5 skills) --------------------------------------------------

TOPOLOGY_SKILLS = [
    DomainSkillDef(
        id="point-set-topology", name="Point-Set Topology",
        description="Topological spaces, compactness, connectedness, separation axioms",
        pillar=PillarType.SET, level=1,
        dependencies=[],
        estudio=["zfc-axioms"],
        category="topology",
    ),
    DomainSkillDef(
        id="algebraic-topology", name="Algebraic Topology",
        description="Fundamental group, homology, cohomology, exact sequences",
        pillar=PillarType.CAT, level=2,
        dependencies=["point-set-topology"],
        estudio=["functors"],
        category="topology",
    ),
    DomainSkillDef(
        id="differential-topology", name="Differential Topology",
        description="Smooth manifolds, transversality, Morse theory, cobordism",
        pillar=PillarType.SET, level=2,
        dependencies=["point-set-topology"],
        estudio=["differential-geometry"],
        category="topology",
    ),
    DomainSkillDef(
        id="homotopy-theory", name="Homotopy Theory",
        description="Homotopy groups, fibrations, cofibrations, model categories",
        pillar=PillarType.CAT, level=2,
        dependencies=["algebraic-topology", "functors"],
        category="topology",
    ),
    DomainSkillDef(
        id="geometric-topology", name="Geometric Topology",
        description="3-manifolds, knot theory, surgery theory, mapping class groups",
        pillar=PillarType.SET, level=2,
        dependencies=["point-set-topology", "algebraic-topology"],
        category="topology",
    ),
]

# -- Logic (3 new skills) -------------------------------------------------
# (mathematical-logic and type-theory already covered by pillar level-0)

LOGIC_SKILLS = [
    DomainSkillDef(
        id="model-theory", name="Model Theory",
        description="Structures, elementary equivalence, ultraproducts, types, stability",
        pillar=PillarType.LOG, level=1,
        dependencies=["fol-metatheory"],
        category="logic",
    ),
    DomainSkillDef(
        id="proof-theory", name="Proof Theory",
        description="Cut elimination, ordinal analysis, proof complexity, normalization",
        pillar=PillarType.LOG, level=1,
        dependencies=["fol-deduction"],
        category="logic",
    ),
    DomainSkillDef(
        id="homotopy-type-theory", name="Homotopy Type Theory",
        description="Univalence axiom, higher inductive types, synthetic homotopy theory",
        pillar=PillarType.TYPE, level=2,
        dependencies=["cic", "homotopy-theory"],
        category="logic",
    ),
]

# -- Number Theory (4 skills) ---------------------------------------------

NUMBER_THEORY_SKILLS = [
    DomainSkillDef(
        id="elementary-number-theory", name="Elementary Number Theory",
        description="Divisibility, primes, congruences, quadratic reciprocity",
        pillar=PillarType.SET, level=1,
        dependencies=[],
        estudio=["zfc-axioms"],
        category="number-theory",
    ),
    DomainSkillDef(
        id="algebraic-number-theory", name="Algebraic Number Theory",
        description="Number fields, rings of integers, ideals, class groups, Dirichlet units",
        pillar=PillarType.SET, level=2,
        dependencies=["field-theory"],
        estudio=["ring-theory"],
        category="number-theory",
    ),
    DomainSkillDef(
        id="analytic-number-theory", name="Analytic Number Theory",
        description="Zeta functions, L-functions, prime number theorem, sieve methods",
        pillar=PillarType.SET, level=2,
        dependencies=["complex-analysis", "elementary-number-theory"],
        category="number-theory",
    ),
    DomainSkillDef(
        id="arithmetic-geometry", name="Arithmetic Geometry",
        description="Elliptic curves, modular forms, Langlands program, etale cohomology",
        pillar=PillarType.SET, level=2,
        # `sheafed-space-complexes` va DEBAJO: un esquema es un espacio con haz
        # (`Scheme` extiende `SheafedSpace`). Estuvo al reves; ver alli.
        dependencies=["sheafed-space-complexes"],
        estudio=["algebraic-geometry", "algebraic-number-theory", "field-theory"],
        category="number-theory",
    ),
]

# -- Combinatorics (6 skills) ---------------------------------------------

COMBINATORICS_SKILLS = [
    DomainSkillDef(
        id="enumerative-combinatorics", name="Enumerative Combinatorics",
        description="Counting, generating functions, inclusion-exclusion, Polya theory",
        pillar=PillarType.SET, level=1,
        dependencies=["zfc-axioms"],
        category="combinatorics",
    ),
    DomainSkillDef(
        id="graph-theory", name="Graph Theory",
        description="Graph coloring, planarity, matching, flow, spectral graph theory",
        pillar=PillarType.SET, level=1,
        dependencies=[],
        estudio=["zfc-axioms"],
        category="combinatorics",
    ),
    DomainSkillDef(
        id="ramsey-theory", name="Ramsey Theory",
        description="Ramsey numbers, Hales-Jewett, Szemeredi regularity",
        pillar=PillarType.SET, level=2,
        dependencies=["enumerative-combinatorics", "graph-theory"],
        category="combinatorics",
    ),
    DomainSkillDef(
        id="extremal-combinatorics", name="Extremal Combinatorics",
        description="Turan-type problems, extremal graph/set theory, VC dimension",
        pillar=PillarType.SET, level=2,
        dependencies=["graph-theory"],
        category="combinatorics",
    ),
    DomainSkillDef(
        id="algebraic-combinatorics", name="Algebraic Combinatorics",
        description="Symmetric functions, Young tableaux, matroids, posets",
        pillar=PillarType.SET, level=2,
        dependencies=["group-theory", "enumerative-combinatorics"],
        category="combinatorics",
    ),
    DomainSkillDef(
        id="probabilistic-method", name="Probabilistic Method",
        description="Lovasz Local Lemma, second moment method, entropy method",
        pillar=PillarType.SET, level=2,
        dependencies=["probability-theory", "enumerative-combinatorics"],
        category="combinatorics",
    ),
]

# -- Probability (4 skills) -----------------------------------------------

PROBABILITY_SKILLS = [
    DomainSkillDef(
        id="probability-theory", name="Probability Theory",
        description="Measure-theoretic probability, convergence, CLT, large deviations",
        pillar=PillarType.SET, level=1,
        dependencies=["real-analysis"],
        category="probability",
    ),
    DomainSkillDef(
        id="stochastic-processes", name="Stochastic Processes",
        description="Brownian motion, Markov chains, Poisson processes, Ito calculus",
        pillar=PillarType.SET, level=2,
        dependencies=[],
        estudio=["probability-theory"],
        category="probability",
    ),
    DomainSkillDef(
        id="martingale-theory", name="Martingale Theory",
        description="Martingale convergence, optional stopping, Doob inequalities",
        pillar=PillarType.SET, level=2,
        dependencies=["probability-theory"],
        category="probability",
    ),
    DomainSkillDef(
        id="ergodic-theory", name="Ergodic Theory",
        description="Ergodic theorems, mixing, entropy, symbolic dynamics",
        pillar=PillarType.SET, level=2,
        # `measure-theory` FALTABA, y es el prerrequisito de verdad: la teoria
        # ergodica estudia transformaciones que PRESERVAN LA MEDIDA, y eso es
        # una nocion de teoria de la medida, no de probabilidad. Salio de un
        # enunciado real que nombraba `MeasureTheory` y no llegaba aqui.
        # El DAG lo confirma: Dynamics.Ergodic.MeasurePreserving importa
        # MeasureTheory.MeasurableSpace.Defs.
        dependencies=["measure-theory", "point-set-topology"],
        estudio=["probability-theory"],
        category="probability",
    ),
]

# -- Set Theory (1 new skill) ---------------------------------------------
# (axiomatic-set-theory, ordinals-cardinals, forcing already at level 0)

SET_THEORY_SKILLS = [
    DomainSkillDef(
        id="descriptive-set-theory", name="Descriptive Set Theory",
        description="Borel/analytic sets, determinacy, large cardinals, Polish spaces",
        pillar=PillarType.SET, level=1,
        dependencies=["point-set-topology"],
        estudio=["ordinals"],
        category="set-theory",
    ),
]

# -- Category Theory (2 new skills) ---------------------------------------
# (category basics through topos already at level 0)

CATEGORY_THEORY_SKILLS = [
    DomainSkillDef(
        id="higher-category-theory", name="Higher Category Theory",
        description="2-categories, bicategories, infinity-categories, quasi-categories",
        pillar=PillarType.CAT, level=2,
        dependencies=[],
        estudio=["functors", "nat-trans"],
        category="category-theory",
    ),
    DomainSkillDef(
        id="homological-algebra-cat", name="Categorical Homological Algebra",
        description="Abelian categories, derived categories, triangulated categories",
        pillar=PillarType.CAT, level=2,
        dependencies=[],
        # `homological-algebra` VUELVE el 02-10-2026, como orden de estudio:
        # la version de modulos se enseña antes que la categorica. Se perdio
        # el 28-09 al invertir la flecha para que DEPENDENCY fuera la de Lean,
        # y Lean confirma esa inversion (`DerivedCategory` pide
        # `[Abelian C]`). Las dos van en sentidos opuestos y las dos son
        # verdad, cada una en su orden: en el de estudio manda esta.
        estudio=["functors", "limits", "homological-algebra"],
        category="category-theory",
    ),
]

# -- Computation (4 skills) -----------------------------------------------

COMPUTATION_SKILLS = [
    DomainSkillDef(
        id="computability-theory", name="Computability Theory",
        description="Turing machines, recursive functions, halting problem, degrees",
        pillar=PillarType.LOG, level=1,
        dependencies=["fol-metatheory"],
        category="computation",
    ),
    DomainSkillDef(
        id="computational-complexity", name="Computational Complexity",
        description="P, NP, PSPACE, circuit complexity, communication complexity",
        pillar=PillarType.LOG, level=1,
        dependencies=["computability-theory"],
        category="computation",
    ),
    DomainSkillDef(
        id="algorithm-analysis", name="Algorithm Analysis",
        description="Correctness proofs, termination, amortized analysis, data structures",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic"],
        category="computation",
    ),
    DomainSkillDef(
        id="formal-verification", name="Formal Verification",
        description="Program logics, Hoare logic, separation logic, refinement types",
        pillar=PillarType.TYPE, level=1,
        dependencies=["lean-kernel"],
        category="computation",
    ),
]

# -- Optimization (3 skills) ----------------------------------------------

OPTIMIZATION_SKILLS = [
    DomainSkillDef(
        id="convex-optimization", name="Convex Optimization",
        description="Convex sets/functions, duality, KKT conditions, interior point methods",
        pillar=PillarType.SET, level=1,
        # `convexity` debajo (tanda 2): la optimizacion convexa se construye
        # sobre los conjuntos y funciones convexas, que ahora son un concepto.
        dependencies=["real-analysis", "convexity"],
        category="optimization",
    ),
    DomainSkillDef(
        id="discrete-optimization", name="Discrete Optimization",
        description="Integer programming, network flow, submodular functions, matroids",
        pillar=PillarType.SET, level=1,
        dependencies=["graph-theory", "enumerative-combinatorics"],
        category="optimization",
    ),
    DomainSkillDef(
        id="variational-methods", name="Variational Methods",
        description="Calculus of variations, Euler-Lagrange, Gamma-convergence",
        pillar=PillarType.SET, level=2,
        dependencies=["functional-analysis", "pde-techniques", "real-analysis"],
        category="optimization",
    ),
]


# -- Lean Tactics (9 skills) ------------------------------------------------

# Las tacticas dependen de `cic` + `lean-kernel`, que son las skills
# fundacionales reales de core._load_foundational_skills(). Antes ponia
# "type-theory", un nombre que no existe: el cargador descartaba las 9 tacticas
# y, en cascada, 5 de las 6 estrategias — los "14 skipped" que aparecian en
# cada arranque. Sin ellas el grafo no tenia capa tactica y `suggested_tactics`
# salia siempre vacio en el prompt del LLM.
LEAN_TACTICS_SKILLS = [
    DomainSkillDef(
        id="tactic-simp", name="Simplification",
        description="simp, simp_all, norm_num — automated simplification",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-rewrite", name="Rewriting",
        description="rw, conv, simp with lemmas — term rewriting",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-exact", name="Exact Proof",
        description="exact, refine, use — provide exact proof terms",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-apply", name="Apply Rule",
        description="apply, have, suffices — rule application and intermediate goals",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-induction", name="Induction",
        description="induction, cases, rcases — structural induction and case analysis",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-omega", name="Arithmetic",
        description="omega, linarith, norm_num — linear arithmetic decision procedures",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-ring", name="Ring Algebra",
        description="ring, ring_nf, field_simp — algebraic normalization",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-aesop", name="Automation",
        description="aesop, decide, tauto — automated proof search",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
    DomainSkillDef(
        id="tactic-calc", name="Calculation",
        description="calc blocks — step-by-step equational reasoning",
        pillar=PillarType.TYPE, level=1,
        dependencies=["cic", "lean-kernel"],
        category="lean-tactics",
    ),
]


# -- Proof Strategies (6 skills) --------------------------------------------

PROOF_STRATEGY_SKILLS = [
    DomainSkillDef(
        id="strategy-backward", name="Backward Reasoning",
        description="Goal-directed reasoning, working from conclusion to hypotheses",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-apply", "tactic-exact"],
        category="proof-strategies",
    ),
    DomainSkillDef(
        id="strategy-forward", name="Forward Reasoning",
        description="Hypothesis-driven reasoning, deriving consequences toward goal",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-apply", "tactic-rewrite"],
        category="proof-strategies",
    ),
    DomainSkillDef(
        id="strategy-contradiction", name="Contradiction",
        description="by_contra, absurd — proof by contradiction or contrapositive",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-exact", "fol-deduction"],
        category="proof-strategies",
    ),
    DomainSkillDef(
        id="strategy-cases", name="Case Analysis",
        description="Split on disjunctions, exhaustive case enumeration",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-induction", "tactic-simp"],
        category="proof-strategies",
    ),
    DomainSkillDef(
        id="strategy-inductive", name="Inductive Proof",
        description="Induction pattern: establish base case, prove inductive step",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-induction", "tactic-simp"],
        category="proof-strategies",
    ),
    DomainSkillDef(
        id="strategy-construction", name="Construction",
        description="Exhibit witness or construct object satisfying goal",
        pillar=PillarType.LOG, level=2,
        dependencies=["tactic-exact", "tactic-apply"],
        category="proof-strategies",
    ),
]


# =========================================================================
# ALL DOMAIN SKILLS
# =========================================================================

# -- Sub-ramas (nivel 3) ----------------------------------------------------
# Granularidad fina dentro de cada campo. Los `keywords` se comparan como
# palabra completa, asi que las variantes (singular/plural, ES/EN) van
# explicitas: es lo que permite que "homomorfismo" encuentre la skill.

def _sb(id, name, desc, deps, cat, kw, pillar=PillarType.SET, level=3,
        estudio=()):
    return DomainSkillDef(id=id, name=name, description=desc, pillar=pillar,
                          level=level, dependencies=deps, category=cat,
                          keywords=kw, estudio=list(estudio))


SUBBRANCH_SKILLS = [
    # ---- Algebra lineal (faltaba por completo) ----------------------------
    _sb("linear-algebra", "Linear Algebra",
        "Vector spaces, linear maps, matrices, determinants, rank",
        [], "algebra",
        ["algebra lineal", "lineal", "vectorial", "vector", "vectores",
         "matriz", "matrices", "determinante", "determinantes", "rango",
         "linear", "matrix", "determinant",
         # los subespacios, con la curacion del 29-10-2026
         "subespacio", "subespacios", "subspace", "subspaces"],
        level=1, estudio=["zfc-axioms"]),
    # BASE, DIMENSION E INDEPENDENCIA FALTABAN POR COMPLETO, y son lo mas
    # central que se pregunta de algebra lineal. Se vio en produccion: ante
    # «todo espacio vectorial tiene una base» el unico nodo que casaba era
    # `linear-algebra`, cuyo vocabulario es `Module, LinearMap, Matrix` — los
    # tres correctos y ninguno sobre bases. El modelo tuvo que sacar
    # `Module.Basis.exists_basis` de su memoria.
    #
    # OJO CON EL NOMBRE: `Basis` a secas NO es esto. En el indice resuelve a
    # `Mathlib.Algebra.QuaternionBasis`, que es otra cosa. El nombre bueno
    # desde que Mathlib lo movio de espacio de nombres es `Module.Basis`.
    _sb("bases-and-dimension", "Bases and Dimension",
        "Bases, linear independence, spanning sets, dimension and finrank",
        ["linear-algebra"], "algebra",
        ["base", "bases", "base de hamel", "hamel",
         "dimension", "dimensiones", "finitamente generado",
         "independencia lineal", "linealmente independiente",
         "linealmente independientes", "dependencia lineal",
         "generadores", "sistema generador", "genera", "generado",
         "span", "basis", "linear independence", "linearly independent",
         "spanning set", "dimension theorem", "finite dimensional"]),
    _sb("eigen-theory", "Eigenvalues and Eigenvectors",
        "Eigenvalues, eigenvectors, diagonalization, characteristic polynomial",
        ["linear-algebra"], "algebra",
        ["autovalor", "autovalores", "autovector", "autovectores",
         "valor propio", "valores propios", "diagonalizacion", "diagonalizable",
         "eigenvalue", "eigenvalues", "eigenvector", "eigenvectors"]),
    _sb("canonical-forms", "Canonical Forms",
        "Jordan normal form, rational canonical form, invariant factors",
        ["eigen-theory"], "algebra",
        ["jordan", "forma canonica", "formas canonicas", "canonical form"]),
    _sb("inner-product-spaces", "Inner Product Spaces",
        "Inner products, orthogonality, Gram-Schmidt, spectral theorem",
        ["linear-algebra"], "algebra",
        ["producto interior", "producto interno", "ortogonal", "ortogonalidad",
         "ortonormal", "gram-schmidt", "inner product", "orthogonal"]),
    _sb("bilinear-forms", "Bilinear and Quadratic Forms",
        "Bilinear forms, quadratic forms, signature, Sylvester's law",
        ["linear-algebra"], "algebra",
        ["forma bilineal", "formas bilineales", "forma cuadratica",
         "formas cuadraticas", "bilinear", "quadratic form", "sylvester"]),

    # ---- Teoria de grupos -------------------------------------------------
    _sb("subgroups-cosets", "Subgroups and Cosets",
        "Subgroups, cosets, index, Lagrange's theorem",
        ["group-theory"], "algebra",
        ["subgrupo", "subgrupos", "clase lateral", "clases laterales",
         "coclase", "lagrange", "indice", "subgroup", "subgroups", "coset",
         "cosets"]),
    _sb("group-homomorphisms", "Group Homomorphisms",
        "Homomorphisms, kernel, image, the isomorphism theorems",
        [], "algebra",
        ["homomorfismo", "homomorfismos", "isomorfismo", "isomorfismos",
         "nucleo", "kernel", "imagen", "epimorfismo", "monomorfismo",
         "endomorfismo", "automorfismo",
         "homomorphism", "homomorphisms", "isomorphism", "isomorphisms",
         "image"], estudio=["group-theory"]),
    _sb("quotient-groups", "Quotient Groups",
        "Normal subgroups, quotient groups, correspondence theorem",
        ["group-homomorphisms"], "algebra",
        ["cociente", "cocientes", "grupo cociente", "grupos cociente",
         "subgrupo normal", "subgrupos normales", "quotient", "quotients"]),
    _sb("group-actions", "Group Actions",
        "Actions, orbits, stabilizers, orbit-stabilizer, Burnside's lemma",
        ["group-theory"], "algebra",
        ["accion", "acciones", "orbita", "orbitas", "estabilizador",
         "burnside", "action", "actions", "orbit", "orbits", "stabilizer"]),
    _sb("sylow-theory", "Sylow Theory",
        "p-groups, Sylow's theorems, classification of finite groups",
        ["group-actions"], "algebra",
        ["sylow", "p-grupo", "p-grupos", "p-group"]),
    _sb("abelian-groups", "Abelian Groups",
        "Structure theorem for finitely generated abelian groups",
        ["group-theory"], "algebra",
        ["abeliano", "abeliana", "abelianos", "conmutativo", "abelian"]),
    _sb("free-groups", "Free Groups and Presentations",
        "Free groups, generators and relations, group presentations",
        [], "algebra",
        ["grupo libre", "grupos libres", "generadores", "presentacion",
         "free group", "generators", "presentation"], estudio=["group-theory"]),
    _sb("solvable-groups", "Solvable and Nilpotent Groups",
        "Solvable, nilpotent, composition series, Jordan-Holder theorem",
        [], "algebra",
        ["soluble", "resoluble", "nilpotente", "serie de composicion",
         "jordan-holder", "solvable", "nilpotent"], estudio=["quotient-groups"]),

    # ---- Teoria de anillos ------------------------------------------------
    _sb("ideals-quotient-rings", "Ideals and Quotient Rings",
        "Ideals, quotient rings, prime and maximal ideals",
        ["ring-theory"], "algebra",
        ["ideal", "ideales", "ideal primo", "ideal maximal", "anillo cociente",
         "ideals", "prime ideal", "maximal ideal"]),
    _sb("polynomial-rings", "Polynomial Rings",
        "Polynomial rings, division algorithm, Gauss's lemma, irreducibility",
        ["ring-theory"], "algebra",
        ["polinomio", "polinomios", "polinomial", "irreducible",
         "eisenstein", "polynomial", "polynomials"]),
    _sb("unique-factorization", "Unique Factorization Domains",
        "UFDs, PIDs, Euclidean domains, unique factorization",
        ["ideals-quotient-rings"], "algebra",
        ["factorizacion", "factorizacion unica", "dfu", "dip", "euclideo",
         "dominio euclideo", "ufd", "pid", "factorization"]),
    _sb("localization", "Localization",
        "Localization, local rings, field of fractions",
        ["ideals-quotient-rings"], "algebra",
        ["localizacion", "anillo local", "cuerpo de fracciones",
         "localization", "local ring"]),
    _sb("noetherian-rings", "Noetherian and Artinian Rings",
        "Noetherian and Artinian conditions, Hilbert basis theorem",
        ["ideals-quotient-rings"], "algebra",
        ["noetheriano", "artiniano", "hilbert", "noetherian", "artinian"]),

    # ═══ TANDA DE CURACION · los cuatro de `RingTheory` ══════════════════
    _sb("different-ideal", "The Different Ideal",
        "The different of an extension of Dedekind domains, via the trace dual",
        ["commutative-algebra"], "algebra",
        ["ideal diferente", "dual respecto de la traza", "dominio de dedekind", "ramificacion",
         "different ideal", "trace dual", "discriminant",
         "dedekind domain", "ramification"]),
    _sb("derivations", "Derivations",
        "Derivations: additive maps satisfying the Leibniz rule",
        [], "algebra",
        ["derivacion", "derivaciones", "regla de leibniz", "leibniz",
         "modulo de diferenciales", "diferenciales de kahler",
         "derivation", "derivations", "leibniz rule", "kahler differentials"], estudio=["commutative-algebra"]),
    _sb("homogeneous-ideals", "Homogeneous Ideals",
        "Ideals generated by homogeneous elements in a graded algebra",
        ["commutative-algebra"], "algebra",
        ["ideal homogeneo", "ideales homogeneos", "homogeneo", "graduado",
         "algebra graduada", "componente homogenea",
         "homogeneous ideal", "homogeneous ideals", "graded algebra",
         "homogeneous component"]),
    _sb("homogeneous-localization", "Homogeneous Localization",
        "Localization of a graded algebra at homogeneous fractions of degree 0",
        ["commutative-algebra"], "algebra",
        ["localizacion homogenea", "fraccion homogenea", "grado cero",
         "mismo grado", "localizar graduado",
         "homogeneous localization", "homogeneous fraction", "degree zero"]),

    # ═══ TANDA DE CURACION · los dos de `Algebra.Lie` y el de modulos ════
    #
    # `lie-algebras` NO EXISTIA: es el dagger de la hoja, y el dagger se
    # resuelve como creacion. `Algebra.Lie` es una rama entera de Mathlib y
    # el grafo no tenia por donde entrar en ella.
    _sb("lie-algebras", "Lie Algebras",
        "Lie algebras: modules with an alternating bracket satisfying Jacobi",
        [], "algebra",
        ["algebra de lie", "algebras de lie", "corchete", "corchete de lie",
         "jacobi", "identidad de jacobi", "alternado", "subalgebra de lie",
         "ideal de lie", "nilpotente", "resoluble",
         "lie algebra", "lie algebras", "bracket", "lie bracket",
         "jacobi identity", "lie subalgebra", "lie ideal"], estudio=["module-theory"]),
    _sb("lie-algebra-morphisms", "Lie Algebra Morphisms",
        "Morphisms of Lie algebras and of Lie modules",
        ["lie-algebras"], "algebra",
        ["morfismo de lie", "morfismos de lie", "homomorfismo de lie",
         "aplicacion de lie", "modulo de lie", "representacion de lie",
         "lie homomorphism", "lie morphism", "lie module map"]),
    _sb("character-modules", "Character Modules",
        "The contravariant functor sending a module to its additive characters",
        [], "algebra",
        ["modulo de caracteres", "caracter aditivo", "caracteres aditivos",
         "dual de pontryagin", "pontryagin", "character module", "character modules", "additive character",
         "pontryagin dual"], estudio=["module-theory"]),

    # ---- Teoria de cuerpos ------------------------------------------------
    _sb("field-extensions", "Field Extensions",
        "Algebraic and transcendental extensions, degree, tower law",
        ["field-theory"], "algebra",
        ["extension", "extensiones", "extension de cuerpos", "grado",
         "algebraico", "trascendente", "field extension", "degree"]),
    _sb("galois-theory", "Galois Theory",
        "Galois groups, fundamental theorem, solvability by radicals",
        ["field-extensions", "solvable-groups"], "algebra",
        ["galois", "radicales", "resoluble por radicales", "solvability"]),
    _sb("finite-fields", "Finite Fields",
        "Finite fields, Frobenius endomorphism, existence and uniqueness",
        ["field-extensions"], "algebra",
        ["cuerpo finito", "cuerpos finitos", "campo finito", "frobenius",
         "finite field", "finite fields"]),
    _sb("splitting-fields", "Splitting Fields and Algebraic Closure",
        "Splitting fields, algebraic closure, separability, normality",
        ["field-extensions"], "algebra",
        ["cuerpo de descomposicion", "clausura algebraica", "separable",
         "splitting field", "algebraic closure"]),

    # ---- Modulos y homologica ---------------------------------------------
    _sb("exact-sequences", "Exact Sequences",
        "Exact sequences, five lemma, snake lemma, splitting",
        ["module-theory"], "algebra",
        ["sucesion exacta", "sucesiones exactas", "secuencia exacta",
         "lema de la serpiente", "exact sequence", "snake lemma"]),
    _sb("tensor-products", "Tensor Products",
        "Tensor products, bilinear maps, base change, flatness",
        [], "algebra",
        ["producto tensorial", "productos tensoriales", "tensor", "tensorial",
         "tensor product"], estudio=["module-theory"]),
    _sb("projective-injective-modules", "Projective and Injective Modules",
        "Free, projective, injective and flat modules, resolutions",
        ["module-theory"], "algebra",
        ["proyectivo", "inyectivo", "modulo libre", "resolucion",
         "projective", "injective", "resolution"]),
    _sb("character-theory", "Character Theory",
        "Characters of representations, orthogonality relations",
        ["representation-theory"], "algebra",
        ["caracter", "caracteres", "tabla de caracteres", "character",
         "characters"]),

    # ---- Teoria de numeros ------------------------------------------------
    _sb("divisibility-gcd", "Divisibility and GCD",
        "Divisibility, gcd and lcm, Bezout's identity, Euclidean algorithm",
        [], "number-theory",
        # La paridad es divisibilidad por 2: se indexa aqui. Se evita el termino
        # suelto "par" (colisiona con "un par de ..."); "pares"/"impar" bastan.
        ["divisibilidad", "divisor", "divisores", "multiplo", "mcd", "mcm",
         "maximo comun divisor", "bezout", "euclides", "algoritmo de euclides",
         "divisibility", "gcd", "lcm", "euclidean algorithm",
         "pares", "impar", "impares", "paridad", "numero par", "numero impar",
         "even", "odd", "parity"], estudio=["elementary-number-theory"]),
    # ESTUDIO desde el 04-10-2026 (era dependencia). Al anclarlo, la tanda 3
    # dejo que Lean la juzgara por primera vez y no la ve: ni `Nat.factorization`
    # ni `Nat.primeFactors` mencionan `GCDMonoid` o `Associates`, ni a cuatro
    # pasos. Es navegacion, y la navegacion es STUDY desde el 02-10.
    _sb("prime-factorization", "Prime Factorization",
        "Primes, the fundamental theorem of arithmetic, sieves",
        [], "number-theory",
        ["primo", "primos", "numero primo", "numeros primos", "factorizacion",
         "criba", "eratostenes", "aritmetica", "prime", "primes",
         "fundamental theorem of arithmetic", "sieve"],
        estudio=["divisibility-gcd"]),
    _sb("modular-arithmetic", "Modular Arithmetic",
        "Congruences, Chinese remainder theorem, Fermat and Euler theorems",
        [], "number-theory",
        ["congruencia", "congruencias", "modular", "modulo", "resto",
         "teorema chino", "fermat", "euler", "congruence", "modular arithmetic",
         "chinese remainder"], estudio=["divisibility-gcd"]),
    _sb("diophantine-equations", "Diophantine Equations",
        "Linear and Pell equations, integer solutions, descent",
        ["modular-arithmetic"], "number-theory",
        ["diofantica", "diofanticas", "diofantina", "pell", "descenso",
         "diophantine"]),
    _sb("quadratic-residues", "Quadratic Residues",
        "Legendre symbol, quadratic reciprocity, Jacobi symbol",
        ["modular-arithmetic"], "number-theory",
        ["residuo cuadratico", "residuos cuadraticos", "legendre",
         "reciprocidad", "jacobi", "quadratic residue", "reciprocity"]),
    _sb("number-fields", "Number Fields",
        "Number fields, rings of integers, discriminants, units",
        ["field-extensions"], "number-theory",
        ["cuerpo de numeros", "cuerpos de numeros", "anillo de enteros",
         "discriminante", "number field", "ring of integers"], estudio=["algebraic-number-theory"]),
    _sb("ideal-class-group", "Ideal Class Group",
        "Class groups, unique factorization of ideals, Dedekind domains",
        [], "number-theory",
        ["grupo de clases", "clase de ideales", "dedekind", "class group"], estudio=["number-fields"]),

    # ═══ TANDA DE CURACION · los tres de `NumberTheory` ══════════════════
    #
    # LAS FORMAS MODULARES NO TENIAN NODO, y la hoja lo comprueba en vez de
    # suponerlo: entre `modular-arithmetic` y `number-fields` la lista del
    # area es contigua, asi que no es que el corte alfabetico lo escondiera
    # — faltaba. Lo abre `SlashInvariantForm`, que es lo que define los
    # objetos; la holomorfia llega despues y por eso `ModularForm` es la
    # subcategoria plena y no al reves. Es una de las cuatro aristas entre
    # nodos nuevos.
    _sb("slash-invariant-forms", "Slash Invariant Forms",
        "Functions on the upper half plane invariant under the weight-k slash action",
        ["analytic-number-theory"], "number-theory",
        ["forma invariante", "accion slash", "invariancia de peso",
         "peso", "grupo modular", "congruencia", "semiplano superior",
         "slash invariant", "slash action", "weight", "modular group"]),
    _sb("modular-forms", "Modular Forms",
        "Slash invariant forms that are holomorphic and bounded at the cusps",
        ["slash-invariant-forms"], "number-theory",
        ["forma modular", "formas modulares", "cuspide", "cuspides",
         "holomorfa en el infinito", "serie de eisenstein", "eisenstein",
         "modular form", "modular forms", "cusp", "cusp form",
         "eisenstein series"]),
    _sb("infinite-places", "Infinite Places",
        "Archimedean absolute values on a number field, up to equivalence",
        [], "number-theory",
        ["plaza infinita", "plazas infinitas", "lugar infinito",
         "valor absoluto arquimediano", "arquimediano", "encaje",
         "encaje real", "encaje complejo",
         "infinite place", "infinite places", "archimedean absolute value",
         "archimedean", "real embedding", "complex embedding"], estudio=["number-fields"]),

    # `ring-theory` faltaba: una valuacion es una estructura sobre un ANILLO
    # —Mathlib la define en RingTheory.Valuation.Basic— y sin esa flecha no se
    # llegaba aqui desde ningun enunciado de anillos. El DAG lo confirma:
    # RingTheory.Valuation.Basic importa RingTheory.Ideal.Defs.
    _sb("p-adic-valuations", "p-adic Numbers and Valuations",
        "p-adic numbers, valuations, local fields, Hensel's lemma",
        ["ring-theory"], "number-theory",
        ["p-adico", "p-adicos", "valuacion", "valuaciones", "hensel",
         "cuerpo local", "p-adic", "valuation"], estudio=["number-fields"]),
    _sb("prime-number-theorem", "Prime Number Theorem",
        "PNT, Chebyshev bounds, zero-free regions, prime counting",
        ["analytic-number-theory"], "number-theory",
        ["teorema de los numeros primos", "chebyshev", "distribucion de primos",
         "prime number theorem"]),
    _sb("riemann-zeta", "Riemann Zeta and L-functions",
        "Riemann zeta, Dirichlet series, Euler products, functional equation",
        ["analytic-number-theory"], "number-theory",
        ["zeta", "riemann", "dirichlet", "funcion l", "producto de euler",
         "hipotesis de riemann", "l-function"]),

    # ---- Analisis real ----------------------------------------------------
    # `finite-sums` debajo (tanda 2): una serie es el limite de sus sumas
    # parciales; `HasSum` usa `Finset.sum`.
    _sb("sequences-series", "Sequences and Series",
        "Convergence, Cauchy sequences, series tests, power series",
        ["real-analysis", "finite-sums"], "analysis",
        ["sucesion", "sucesiones", "serie", "series", "convergencia",
         "convergente", "divergente", "cauchy", "serie de potencias",
         "sequence", "sequences", "convergence"]),
    _sb("limits-continuity", "Limits and Continuity",
        "Limits, continuity, uniform continuity, intermediate value theorem",
        ["real-analysis"], "analysis",
        ["limite", "limites", "continuidad", "continua", "continuo",
         "uniformemente continua", "bolzano", "limit", "continuity",
         "continuous"]),
    _sb("differentiation", "Differentiation",
        "Derivatives, mean value theorem, Taylor's theorem, L'Hopital",
        ["limits-continuity"], "analysis",
        ["derivada", "derivadas", "derivable", "diferenciable",
         "valor medio", "taylor", "lhopital", "derivative", "differentiable"]),
    _sb("riemann-integration", "Riemann Integration",
        "Riemann integral, fundamental theorem of calculus",
        ["limits-continuity"], "analysis",
        ["integral", "integrales", "integracion", "riemann", "primitiva",
         "teorema fundamental del calculo", "integration"]),
    _sb("metric-spaces", "Metric Spaces",
        "Metric spaces, completeness, Baire category, contraction mapping",
        ["real-analysis"], "analysis",
        ["espacio metrico", "espacios metricos", "metrica", "completitud",
         "completo", "baire", "banach fijo", "metric space", "completeness"]),

    # ═══ TANDA DE CURACION · las tres de `Topology.MetricSpace` ══════════
    #
    # `Topology.Category.TopCat.Basic` NO entra como nodo: `TopCat` ya es la
    # identidad de `point-set-topology`, que es exactamente lo que la hoja
    # dice que el modulo nombra. La convencion del proyecto pone el
    # envoltorio categorico en el campo `lean` del concepto —group-theory
    # lleva GrpCat, ring-theory lleva RingCat—, no en un nodo aparte.
    #
    # `similarity` y `congruence` viven en la carpeta de topologia y el
    # concepto es euclidiano: manda el padre, no la carpeta.
    _sb("similarity-transformations", "Similarity Transformations",
        "Maps that scale all distances by a fixed ratio",
        [], "geometry",
        ["semejanza", "semejanzas", "semejante", "semejantes", "homotecia", "figuras semejantes",
         "similarity", "similar figures", "homothety"], estudio=["euclidean-geometry"]),
    _sb("congruence-transformations", "Congruence Transformations",
        "Similarities of ratio one: maps preserving all distances",
        ["similarity-transformations"], "geometry",
        ["congruencia", "figuras congruentes",
         "conserva distancias", "movimiento rigido",
         "congruence", "congruent figures", "distance preserving", "rigid motion"]),
    _sb("holder-continuity", "Holder Continuity",
        "Holder and Lipschitz growth conditions on maps between metric spaces",
        ["point-set-topology"], "analysis",
        ["holder", "condicion de holder", "lipschitz", "continuidad de holder",
         "modulo de continuidad",
         "holder continuity", "holder condition", "lipschitz condition",
         "modulus of continuity"]),

    _sb("measure-theory", "Measure Theory",
        "Sigma-algebras, measures, measurable functions, Borel sets",
        ["real-analysis"], "analysis",
        ["medida", "medidas", "sigma-algebra", "medible", "borel",
         "lebesgue", "measure", "measurable"]),
    _sb("lebesgue-integration", "Lebesgue Integration",
        "Lebesgue integral, convergence theorems, Lp spaces, Fubini",
        ["measure-theory"], "analysis",
        ["integral de lebesgue", "convergencia dominada", "fatou", "fubini",
         "espacios lp", "lebesgue integral"]),

    # ---- Analisis complejo y funcional ------------------------------------
    _sb("holomorphic-functions", "Holomorphic Functions",
        "Cauchy-Riemann equations, analyticity, power series expansions",
        ["complex-analysis"], "analysis",
        ["holomorfa", "holomorfas", "analitica", "cauchy-riemann",
         "holomorphic", "analytic"]),

    # ═══ TANDA DE CURACION · los dos objetos individuales (marca O) ══════
    # Vertices degenerados: no son una coleccion de objetos, son UNO.
    # `unit-circle` NO va aqui aunque le tocara: su padre `circle-geometry`
    # se define mas abajo y este cargador es SENSIBLE AL ORDEN —un nodo cuya
    # dependencia aun no existe se descarta en silencio—. Esta junto a su
    # padre, en la seccion de geometria.
    _sb("upper-half-plane", "The Upper Half Plane",
        "The complex upper half plane, domain of the modular forms",
        [], "analysis",
        ["semiplano superior", "semiplano complejo", "parte imaginaria positiva",
         "plano hiperbolico", "upper half plane", "upper half-plane",
         "poincare half plane"], estudio=["complex-analysis"]),

    # ESTUDIO desde el 04-10-2026: `circleIntegral` se define para cualquier
    # funcion, no menciona `AnalyticOnNhd` ni a cuatro pasos. Lo holomorfo
    # entra en los teoremas de Cauchy, no en la integral. Navegacion.
    _sb("contour-integration", "Contour Integration",
        "Cauchy's theorem and formula, Morera, Liouville, maximum modulus",
        [], "analysis",
        ["contorno", "integral de contorno", "cauchy", "liouville", "morera",
         "contour"], estudio=["holomorphic-functions"]),
    _sb("residue-theorem", "Residue Theorem",
        "Residues, poles, argument principle, Rouche's theorem",
        ["contour-integration"], "analysis",
        ["residuo", "residuos", "polo", "polos", "rouche", "residue",
         "residues", "pole"]),
    _sb("conformal-maps", "Conformal Mappings",
        "Conformal maps, Mobius transformations, Riemann mapping theorem",
        [], "analysis",
        ["conforme", "conformes", "mobius", "aplicacion conforme",
         "conformal"], estudio=["holomorphic-functions"]),
    _sb("banach-spaces", "Banach Spaces",
        "Banach spaces, Hahn-Banach, open mapping, closed graph theorems",
        ["functional-analysis"], "analysis",
        ["banach", "hahn-banach", "espacio normado", "norma", "normed"]),
    _sb("hilbert-spaces", "Hilbert Spaces",
        "Hilbert spaces, orthonormal bases, Riesz representation",
        ["functional-analysis"], "analysis",
        ["hilbert", "riesz", "base ortonormal", "espacio de hilbert"]),
    _sb("spectral-theory", "Spectral Theory",
        "Spectrum, compact and self-adjoint operators, spectral theorem",
        [], "analysis",
        ["espectro", "espectral", "autoadjunto", "operador compacto",
         "spectrum", "spectral", "self-adjoint"], estudio=["hilbert-spaces"]),

    # ---- Topologia --------------------------------------------------------
    _sb("compactness", "Compactness",
        "Compact spaces, Heine-Borel, Tychonoff, local compactness",
        ["point-set-topology"], "topology",
        ["compacto", "compacta", "compacidad", "heine-borel", "tychonoff",
         "compact", "compactness"]),
    _sb("connectedness", "Connectedness",
        "Connected and path-connected spaces, components",
        ["point-set-topology"], "topology",
        ["conexo", "conexa", "conexidad", "arcoconexo", "componente conexa",
         "connected", "connectedness"]),
    _sb("separation-axioms", "Separation Axioms",
        "Hausdorff, regular, normal spaces, Urysohn's lemma",
        ["point-set-topology"], "topology",
        ["hausdorff", "separacion", "axioma de separacion", "urysohn",
         "espacio regular", "espacio normal", "separation"]),
    _sb("fundamental-group", "Fundamental Group",
        "The fundamental group, homotopy of paths, van Kampen theorem",
        [], "topology",
        ["grupo fundamental", "van kampen", "lazo", "camino",
         "fundamental group"], estudio=["algebraic-topology"]),

    # ═══ TANDA DE CURACION · topologia algebraica y dinamica ═════════════
    #
    # `SimplexCategory` es una categoria en sentido literal: es el indice de
    # todo objeto simplicial. `GeneratorsRelations` se queda FUERA porque es
    # la MISMA categoria presentada por generadores — dos nombres para un
    # objeto gastan dos plazas del prompt y no anaden concepto.
    _sb("simplex-category", "The Simplex Category",
        "The category of finite ordinals: the index of every simplicial object",
        [], "topology",
        ["categoria simplicial", "simplice", "simplices", "objeto simplicial",
         "conjunto simplicial", "cara", "caras", "degeneracion",
         "simplex category", "simplicial object", "simplicial set",
         "face map", "degeneracy"], estudio=["algebraic-topology"]),
    _sb("rotation-number", "Rotation and Translation Number",
        "Degree-one lifts of circle maps and their translation number",
        [], "probability",
        ["numero de rotacion", "numero de traslacion", "levantamiento",
         "grado uno", "homeomorfismo del circulo", "invariante de rotacion",
         "rotation number", "translation number", "degree one lift",
         "circle homeomorphism"], estudio=["ergodic-theory"]),
    _sb("flows", "Flows",
        "A dynamical system as a space together with a continuous action",
        [], "probability",
        ["flujo", "flujos", "sistema dinamico", "orbita", "orbitas",
         "conjunto invariante", "accion continua", "tiempo continuo",
         "flow", "flows", "dynamical system", "orbit", "invariant set"], estudio=["ergodic-theory"]),

    _sb("covering-spaces", "Covering Spaces",
        "Covering maps, deck transformations, universal cover",
        [], "topology",
        ["recubrimiento", "revestimiento", "espacio recubridor",
         "covering space", "deck transformation"], estudio=["fundamental-group"]),
    # `homology` y `cohomology` YA NO SON VERTICES: son FUNTORES entre
    # categorias, y un funtor es una flecha. Se degradan como `limits`.
    #
    #     H_*, H^* : derived-category -> graded-objects
    #
    # Estan bien definidos precisamente porque el cociente ya invirtio lo que
    # la homologia no distingue. La cohomologia es la misma flecha con el signo
    # de la graduacion cambiado, no otro vertice.
    #
    # Sus aristas se reparten segun la direccion, que es lo que hace que no se
    # pierda nada al degradarlas:
    #   · las que ENTRABAN (alg-top, exact-seq, hom-alg -> homology) pasan a
    #     `derived-category`, que es el apice que de verdad tenian encima;
    #   · las que SALIAN (-> tactic-simp) pasan a `graded-objects`, que es su
    #     codominio.
    #
    # Las palabras clave se reparten igual: las que nombran el INVARIANTE van
    # al vertice del que sale la flecha, las que nombran TEOREMAS DE ESPACIOS
    # se quedan en `algebraic-topology`, que es de donde hablan.
    # EL APICE QUE FALTABA de {arithmetic-geometry, homological-algebra,
    # point-set-topology}. El grafo detecto el hueco y no tenia nombre para el.
    # Es donde vive la cohomologia de haces ANTES de tomar cohomologia.
    #
    # Objeto:   un par (X, K) — espacio topologico X con un haz de complejos
    #           de grupos abelianos sobre X.
    # Morfismo: un par (f, phi) — f : X -> Y continua, mas phi : K_Y -> f_* K_X
    #           sobre Y (equivalentemente f^-1 K_Y -> K_X sobre X). Es la
    #           convencion estandar de los espacios anillados.
    # Mathlib:  AlgebraicGeometry.SheafedSpace C con
    #           C = CochainComplex AddCommGrp Z. El marco esta; lo que NO esta
    #           es la version derivada, invirtiendo cuasi-isomorfismos fibra a
    #           fibra.
    #
    # COEFICIENTES: se toma sobre grupos abelianos. La pata desde
    # `arithmetic-geometry` olvida la multiplicacion de O_X y por tanto TIRA
    # INFORMACION. Conservarla obligaria a tomar el apice sobre complejos de
    # MODULOS, y entonces la pata del haz constante habria que reescribirla
    # sobre el anillo base. Queda anotado como la holgura que tiene.
    # EL APICE de {algebraic-topology, exact-sequences, homological-algebra}.
    # Es el cociente `homological-algebra` modulo `exact-sequences`: el pushout
    # que mata los complejos aciclicos, que es literalmente lo que hace la
    # localizacion por cuasi-isomorfismos.
    #
    #     exact-sequences ──inclusion──> homological-algebra
    #            │                              │
    #        colapso                            │
    #            v                              v
    #            0       ─────────────────>   D(A)
    #
    # Las tres patas son tres cosas DISTINTAS —la inclusion de los aciclicos,
    # el colapso, y las cadenas singulares C_* desde `algebraic-topology`, que
    # mandan equivalencias debiles a cuasi-isomorfismos y por tanto descienden
    # al cociente—. Ninguna es la homologia: por eso la descomposicion deja de
    # ser circular y pasa a ser un teorema.
    # Las tres patas NO van como `dependencies`: van abajo como morfismos
    # explicitos, porque cada una lleva su `construccion` y son tres cosas
    # distintas. Declararlas aqui ademas crearia una arista generica PARALELA a
    # cada una, y una generica junto a una con construccion son dos morfismos
    # distintos para la congruencia —con razon—, o sea multiplicidad inventada.
    _sb("derived-category", "Derived Category",
        "Complexes modulo quasi-isomorphism; the localization at qis",
        [],
        "algebra",
        ["categoria derivada", "categorias derivadas", "cuasi-isomorfismo",
         "cuasi isomorfismo", "complejo de cadenas", "complejos de cadenas",
         "homologia", "homologico", "cohomologia",
         "derived category", "quasi-isomorphism", "homology", "cohomology"],
        pillar=PillarType.CAT),

    # El CODOMINIO de H_* y H^*. Tampoco estaba entre las 172: las aristas
    # `homology` y `cohomology` no tenian donde llegar.
    _sb("graded-objects", "Graded Objects",
        "Graded abelian groups; the codomain of the (co)homology functors",
        [], "algebra",
        ["objeto graduado", "objetos graduados", "grupo abeliano graduado",
         "graduacion", "graded object", "graded"],
        pillar=PillarType.CAT, estudio=["abelian-groups"]),

    # SIN `arithmetic-geometry` DEBAJO (28-09-2026). Estaba como tercera pata,
    # y con ella este vertice salia como colimite de {arithmetic-geometry,
    # homological-algebra, point-set-topology} y «el primer objeto de orden
    # 3». La flecha iba al reves segun la propia convencion (A) de
    # `no_delgado.py` —a -> b pide un funtor I(b) -> I(a), y de un espacio con
    # un haz de complejos no se extrae un esquema aritmetico— y segun Mathlib:
    # `AlgebraicGeometry.Scheme` EXTIENDE `SheafedSpace`. Lo que existe es el
    # olvido Sch -> SheafedSpace, o sea la flecha contraria, que ahora esta en
    # `arithmetic-geometry`. El orden 3 era un artefacto de esa inversion.
    _sb("sheafed-space-complexes", "Sheafed Spaces of Complexes",
        "Spaces with a sheaf of chain complexes; where sheaf cohomology lives "
        "before taking cohomology",
        ["point-set-topology"],
        "topology",
        ["espacio anillado", "espacios anillados", "haz de complejos",
         "haces de complejos", "cohomologia de haces", "espacio con haz",
         "ringed space", "sheafed space", "sheaf of complexes",
         "sheaf cohomology"],
        pillar=PillarType.CAT, estudio=["homological-algebra"]),


    # ---- Geometria --------------------------------------------------------
    _sb("smooth-manifolds", "Smooth Manifolds",
        "Charts, atlases, smooth maps, tangent and cotangent bundles",
        [], "geometry",
        ["variedad", "variedades", "carta", "atlas", "tangente", "fibrado",
         "manifold", "manifolds", "tangent bundle"], estudio=["differential-geometry"]),

    # ═══ TANDA DE CURACION · geometria y geometria algebraica ════════════
    #
    # `lie-groups` va con marca C y NO con S, y el motivo esta en la hoja:
    # no es subcategoria plena de las variedades, porque los morfismos son
    # los homomorfismos suaves y no todas las aplicaciones suaves. Es
    # exactamente el aviso que ya estaba escrito en interpretacion.py: el
    # morfismo no esta determinado por los objetos.
    _sb("lie-groups", "Lie Groups",
        "Groups that are smooth manifolds with smooth multiplication",
        ["differential-geometry"], "geometry",
        ["grupo de lie", "grupos de lie", "grupo topologico suave",
         "multiplicacion suave", "grupo matricial", "invariante por traslacion",
         "lie group", "lie groups", "smooth group", "matrix group"]),
    # El padre es `derivations`, de la tanda de RingTheory, y NO el area:
    # las invariantes por traslacion izquierda son una subclase de las
    # derivaciones. Es una de las cuatro aristas entre nodos nuevos.
    _sb("left-invariant-derivations", "Left Invariant Derivations",
        "Derivations invariant under left translation; the Lie algebra of a group",
        ["derivations"], "geometry",
        ["derivacion invariante", "invariante por la izquierda",
         "traslacion izquierda", "algebra de lie de un grupo",
         "espacio tangente en la identidad", "campo invariante",
         "left invariant derivation", "left translation",
         "lie algebra of a lie group", "invariant vector field"]),
    _sb("projective-spectrum", "Projective Spectrum",
        "Proj of a graded ring: the homogeneous prime spectrum with its topology",
        [], "geometry",
        ["espectro proyectivo", "proj", "primo homogeneo", "primos homogeneos",
         "lugar de ceros", "ideal de anulacion", "abierto basico",
         "projective spectrum", "proj", "homogeneous prime", "zero locus",
         "vanishing ideal", "basic open"], estudio=["algebraic-geometry"]),

    _sb("riemannian-geometry", "Riemannian Geometry",
        "Riemannian metrics, geodesics, curvature, Levi-Civita connection",
        [], "geometry",
        ["riemanniana", "metrica riemanniana", "geodesica", "geodesicas",
         "curvatura", "conexion", "riemannian", "geodesic", "curvature"], estudio=["smooth-manifolds"]),
    _sb("differential-forms", "Differential Forms",
        "Differential forms, exterior derivative, Stokes' theorem",
        [], "geometry",
        ["forma diferencial", "formas diferenciales", "derivada exterior",
         "stokes", "differential form"], estudio=["smooth-manifolds"]),
    _sb("affine-varieties", "Affine Varieties",
        "Affine varieties, Nullstellensatz, coordinate rings, Zariski topology",
        ["algebraic-geometry"], "geometry",
        ["variedad afin", "variedades afines", "nullstellensatz", "zariski",
         "affine variety"], estudio=["ideals-quotient-rings"]),
    _sb("projective-varieties", "Projective Varieties",
        "Projective space, homogeneous ideals, Bezout's theorem",
        ["schemes"], "geometry",
        ["variedad proyectiva", "espacio proyectivo", "bezout",
         "projective variety"]),
    _sb("schemes", "Schemes",
        "Schemes, sheaves, morphisms of schemes, spectra of rings",
        ["algebraic-geometry"], "geometry",
        ["esquema", "esquemas", "haz", "haces", "gavilla", "espectro",
         "scheme", "schemes", "sheaf"]),
    _sb("triangle-geometry", "Triangle Geometry",
        "Congruence, similarity, Pythagorean theorem, classical centres",
        [], "geometry",
        ["triangulo", "triangulos", "congruencia", "semejanza", "pitagoras",
         "hipotenusa", "baricentro", "triangle", "pythagorean"], estudio=["euclidean-geometry"]),
    # ESTUDIO desde el 04-10-2026: `EuclideanGeometry.Sphere`, `Cospherical`
    # y `Concyclic` viven en cualquier espacio metrico (o afin), sin
    # `EuclideanSpace` ni `AffineIsometry`, ni a cuatro pasos. Navegacion.
    _sb("circle-geometry", "Circle Geometry",
        "Circles, inscribed angles, power of a point, cyclic quadrilaterals",
        [], "geometry",
        ["circulo", "circunferencia", "angulo inscrito", "cuerda", "tangente",
         "circle", "inscribed angle"], estudio=["euclidean-geometry"]),
    # TANDA DE CURACION · el segundo objeto individual (marca O). Va aqui y
    # no con `upper-half-plane` porque el cargador es sensible al orden.
    # ESTUDIO desde el 04-10-2026: `Circle` es la esfera unidad de C
    # (`Metric.sphere`), no la `EuclideanGeometry.Sphere` de circle-geometry;
    # Lean no ve relacion ni a cuatro pasos. Navegacion.
    _sb("unit-circle", "The Unit Circle",
        "The unit circle of the complex plane, with its group structure",
        [], "geometry",
        ["circulo unidad", "circunferencia unidad", "circulo unitario",
         "modulo uno", "grupo del circulo", "unit circle", "circle group", ],
        estudio=["circle-geometry"]),

    # ---- Teoria de categorias ---------------------------------------------
    _sb("yoneda-lemma", "Yoneda Lemma",
        "The Yoneda embedding and lemma, representable functors",
        ["functors"], "category-theory",
        ["yoneda", "representable", "encaje de yoneda"],
        pillar=PillarType.CAT),
    _sb("adjunctions", "Adjunctions",
        "Adjoint functors, unit and counit, free-forgetful adjunctions",
        ["functors"], "category-theory",
        ["adjuncion", "adjunciones", "adjunto", "adjunta", "adjoint",
         "adjunction"],
        pillar=PillarType.CAT),
    _sb("universal-properties", "Universal Properties",
        "Universal properties, representability, uniqueness up to isomorphism",
        ["limits"], "category-theory",
        ["propiedad universal", "propiedades universales", "universal property"],
        pillar=PillarType.CAT),
    _sb("monads", "Monads",
        "Monads, algebras over a monad, Kleisli and Eilenberg-Moore categories",
        [], "category-theory",
        ["monada", "monadas", "kleisli", "eilenberg-moore", "monad", "monads"],
        pillar=PillarType.CAT, estudio=["adjunctions"]),
    _sb("abelian-categories", "Abelian Categories",
        "Additive and abelian categories, kernels, cokernels, exactness",
        ["exact-sequences"], "category-theory",
        ["categoria abeliana", "categorias abelianas", "aditiva", "conucleo",
         "abelian category"],
        pillar=PillarType.CAT, estudio=["limits"]),
    _sb("kan-extensions", "Kan Extensions",
        "Left and right Kan extensions, ends and coends",
        [], "category-theory",
        ["extension de kan", "extensiones de kan", "kan"],
        pillar=PillarType.CAT, estudio=["adjunctions"]),
    _sb("topos-theory", "Topos Theory",
        "Elementary topoi, subobject classifier, internal logic",
        [], "category-theory",
        ["topos", "clasificador de subobjetos", "logica interna"],
        pillar=PillarType.CAT, estudio=["adjunctions"]),

    # ═══ TANDA DE CURACION · algebra lineal afin y teoria de modelos ═════
    #
    # `Collinear` y `Coplanar` van JUNTAS en un nodo: son la misma nocion con
    # el rango afin acotado por 1 y por 2, y separarlas duplicaria la arista
    # sin ganar nada.
    _sb("collinearity-coplanarity", "Collinearity and Coplanarity",
        "Subsets of an affine space whose affine span has rank at most 1 or 2",
        [], "geometry",
        ["colineal", "colineales", "colinealidad", "alineados", "alineado",
         "coplanar", "coplanares", "coplanariedad", "misma recta",
         "mismo plano", "envolvente afin", "rango afin",
         "collinear", "collinearity", "coplanar", "coplanarity",
         "affine span", "affine rank"], estudio=["euclidean-geometry"]),

    # ---- Logica y fundamentos ---------------------------------------------
    _sb("semilinear-sets", "Semilinear Sets",
        "Semilinear subsets of N^n: exactly the Presburger-definable ones",
        [], "logic",
        ["semilineal", "semilineales", "conjunto semilineal", "presburger", "aritmetica de presburger", "semilinear", "semilinear set", "linear set", "presburger arithmetic",
         "presburger definable"],
        pillar=PillarType.LOG, estudio=["model-theory"]),
    # ESTUDIO desde el 04-10-2026. Es un prerrequisito de verdad, pero
    # INDIRECTO: el teorema de compacidad habla de `IsSatisfiable`, que usa
    # `ModelType`, que usa `Structure` —tres pasos—, y la relacion de Lean es
    # de un paso a proposito (`Verdad/Relaciones.lean`: la clausura de «usa»
    # acaba uniendolo todo). Lo que Lean no certifica no es dependencia.
    _sb("compactness-theorem", "Compactness and Lowenheim-Skolem",
        "Compactness theorem, Lowenheim-Skolem theorems, elementary embeddings",
        [], "logic",
        ["compacidad", "lowenheim", "skolem", "modelo", "modelos",
         "compactness theorem"],
        pillar=PillarType.LOG, estudio=["model-theory"]),
    # ESTUDIO desde el 04-10-2026: `Filter.Germ` no menciona el teorema de
    # compacidad ni el teorema lo menciona a el, ni a cuatro pasos —en
    # Mathlib, si acaso, la compacidad se demuestra CON ultraproductos—.
    # Navegacion: el orden en que se estudian.
    _sb("ultraproducts", "Ultraproducts",
        "Ultrafilters, ultraproducts, Los's theorem",
        [], "logic",
        ["ultrafiltro", "ultrafiltros", "ultraproducto", "ultraproductos",
         "ultraproduct", "teorema de los"],
        pillar=PillarType.LOG, estudio=["compactness-theorem"]),
    # `sequent-calculus` SE RETIRO POR FUSION con `fol-deduction`.
    # `FUSIONES` lo declaraba desde hace tiempo y nunca se habia aplicado; el
    # veredicto sobre las 48 lo manda aplicar. No se decide buscando un
    # nombre: Mathlib no tiene calculo de secuentes, y aunque lo tuviera seria
    # el mismo vertice —la categoria deductiva— con otra presentacion.
    # Salia con 3 flechas y las tres eran TRANSLATION a tacticas, asi que la
    # retirada no dejo ningun hijo suelto. Sus palabras clave se las queda
    # `fol-deduction`, que es donde contestan.
    _sb("incompleteness", "Godel Incompleteness",
        "Godel numbering, first and second incompleteness theorems",
        ["proof-theory"], "logic",
        ["incompletitud", "godel", "goedel", "indecidible", "consistencia",
         "incompleteness", "undecidable"],
        pillar=PillarType.LOG),
    # `numerable`/`countable` vienen de descriptive-set-theory, que las
    # reclamaba y contestaba `PolishSpace`. Aqui contestan `Set.Countable`.
    # RENOMBRADO desde `cardinal-arithmetic`, y con la marca cambiada de `T`
    # a `C`. El nodo estaba MAL NOMBRADO, no mal marcado: la aritmetica son
    # operaciones —eso si era `T`— pero `Cardinal` es un objeto con 645 citas,
    # y el propio veredicto ya decia que el sustrato es categoria delgada.
    # Objetos los cardinales, flechas `<=`; la aritmetica pasa a ser lo que
    # es, la estructura de semianillo SOBRE este vertice.
    _sb("cardinals", "Cardinals",
        "Cardinals and their order; cofinality, continuum hypothesis, exponentiation",
        [], "set-theory",
        ["cardinal", "cardinales", "cardinalidad", "cofinalidad",
         "hipotesis del continuo", "cardinality",
         "numerable", "contable", "no numerable", "numerabilidad",
         "countable", "uncountable", "denumerable"], estudio=["zfc-axioms"]),
    _sb("forcing", "Forcing",
        "Forcing, generic extensions, independence results",
        ["cardinals"], "set-theory",
        ["forcing", "forzamiento", "independencia", "extension generica"]),
    _sb("large-cardinals", "Large Cardinals",
        "Inaccessible, measurable and other large cardinal axioms",
        ["cardinals"], "set-theory",
        ["cardinal grande", "cardinales grandes", "inaccesible", "medible",
         "large cardinal"]),

    # ═══ TANDA DE CURACION · la cadena Class -> ZFSet -> Lists ═══════════
    #
    # LA HOJA DECIA que el area `set-theory` no tiene raiz y que `Class`
    # entraba como tal. NO ES ASI: la raiz existe y es `zfc-axioms` —una de
    # las diez skills fundacionales de core.py—, y `cardinals` y
    # `ordinals` ya cuelgan de ella. El razonamiento de la hoja era correcto
    # (ninguna de las cuatro especializaciones puede ser padre de las otras)
    # y la conclusion no.
    #
    # Asi que `Class` cuelga de `zfc-axioms`: la TEORIA arriba —marcada T,
    # sin nombre Lean, porque los axiomas no son un objeto— y el OBJETO
    # debajo. Entrar como segunda raiz habria dejado el area con dos.
    _sb("zfc-classes", "Classes",
        "Classes as collections of ZF sets; sets are the small classes",
        [], "set-theory",
        ["clase propia", "clases propias",
         "universo de von neumann", "von neumann",
         "proper class", "proper classes",
         "von neumann universe"], estudio=["zfc-axioms"]),
    _sb("zfc-sets", "ZF Sets",
        "The sets of ZFC as the small classes; membership, extensionality",
        ["zfc-classes"], "set-theory",
        ["conjunto zf", "conjuntos zf", "conjunto zfc", "conjuntos zfc",
         "pertenencia", "extensionalidad", "conjunto puro", "rango",
         "zf set", "zf sets", "zfc set", "membership", "extensionality",
         "pure set", "rank"]),
    _sb("hereditarily-finite-sets", "Hereditarily Finite Sets",
        "Hereditarily finite sets as a computable model of ZF sets",
        [], "set-theory",
        ["hereditariamente finito", "hereditariamente finitos",
         "conjunto hereditariamente finito", "modelo computable",
         "hereditarily finite", "hereditarily finite set"], estudio=["zfc-sets"]),

    # ---- Combinatoria -----------------------------------------------------
    # `ring-theory` faltaba: una funcion generatriz ES una serie formal de
    # potencias, y `PowerSeries` es una construccion de anillos. Sin esa
    # flecha, un enunciado sobre series formales no llegaba aqui. El DAG lo
    # confirma: RingTheory.PowerSeries.Basic importa Algebra.Ring.Defs.
    _sb("generating-functions", "Generating Functions",
        "Ordinary and exponential generating functions, recurrences",
        ["enumerative-combinatorics"], "combinatorics",
        ["funcion generatriz", "funciones generatrices", "recurrencia",
         "generating function"], estudio=["ring-theory"]),
    _sb("inclusion-exclusion", "Inclusion-Exclusion",
        "Inclusion-exclusion principle, derangements, Mobius inversion",
        ["enumerative-combinatorics"], "combinatorics",
        ["inclusion-exclusion", "desarreglo", "desarreglos", "mobius",
         "inclusion exclusion"]),
    _sb("partitions", "Integer Partitions",
        "Integer partitions, Young diagrams, partition identities",
        ["enumerative-combinatorics"], "combinatorics",
        ["particion", "particiones", "young", "partition", "partitions"]),
    _sb("graph-coloring", "Graph Coloring",
        "Chromatic number, four colour theorem, chromatic polynomial",
        ["graph-theory"], "combinatorics",
        ["coloracion", "cromatico", "numero cromatico", "cuatro colores",
         "coloring", "chromatic"]),
    _sb("matching-theory", "Matching Theory",
        "Matchings, Hall's marriage theorem, Konig's theorem, flows",
        ["graph-theory"], "combinatorics",
        ["emparejamiento", "apareamiento", "hall", "konig", "flujo",
         "matching", "matchings"]),
    # ═══ VEREDICTO SOBRE LAS 48 · los tres objetos que esperaban ════════
    #
    # `matching-theory` y `extremal-combinatorics` estaban marcadas `T` y
    # tenian hijos: la contradiccion que destapo CURACION_INTERNA. El
    # veredicto NO se la quita dandoles nombre —una rama no toma nombre
    # nunca— sino bajando el objeto un nivel, a hijo propio. La rama se
    # queda con su `T` y con su rol de enrutar, y el objeto queda donde se
    # puede nombrar.
    #
    # Las palabras clave son ESTRECHAS a proposito: `matching`, `extremal`,
    # `turing`. Es la condicion que fallo la primera vez con `different`,
    # que sale en media biblioteca y gastaba una plaza del prompt sin
    # acertar ni una vez.
    _sb("matchings", "Matchings",
        "Matchings as subgraphs: perfect matchings, Hall's condition",
        ["matching-theory"], "combinatorics",
        ["emparejamiento perfecto", "emparejamientos", "subgrafo emparejador",
         "perfect matching", "matching", "matchings", "is matching"]),
    _sb("extremal-graphs", "Extremal Graphs",
        "Extremal graphs and the extremal number for a forbidden subgraph",
        ["extremal-combinatorics"], "combinatorics",
        ["grafo extremal", "grafos extremales", "numero extremal",
         "subgrafo prohibido", "turan", "extremal graph", "extremal number",
         "forbidden subgraph"]),
    _sb("planar-graphs", "Planar Graphs",
        "Planarity, Euler's formula, Kuratowski's theorem",
        ["graph-theory"], "combinatorics",
        ["planar", "grafo planar", "kuratowski", "formula de euler"]),

    # ---- Probabilidad -----------------------------------------------------
    _sb("random-variables", "Random Variables",
        "Random variables, distributions, expectation, variance, independence",
        [], "probability",
        ["variable aleatoria", "variables aleatorias", "esperanza", "varianza",
         "distribucion", "independencia", "random variable", "expectation"], estudio=["probability-theory"]),
    # ESTUDIO desde el 04-10-2026. Prerrequisito de verdad pero INDIRECTO: la
    # ley fuerte (`strong_law_ae`) pide `IdentDistrib`, que usa `AEMeasurable`,
    # que usa `Measurable` —tres pasos—, y Lean certifica solo el paso directo.
    _sb("limit-theorems", "Limit Theorems",
        "Laws of large numbers, central limit theorem, characteristic functions",
        [], "probability",
        ["ley de los grandes numeros", "teorema central del limite",
         "funcion caracteristica", "central limit theorem"],
        estudio=["random-variables"]),
    _sb("conditional-expectation", "Conditional Expectation",
        "Conditioning, conditional expectation, filtrations",
        ["measure-theory"], "probability",
        ["esperanza condicional", "condicionada", "filtracion",
         "conditional expectation"], estudio=["random-variables"]),
    _sb("markov-chains", "Markov Chains",
        "Markov chains, transition matrices, stationary distributions",
        [], "probability",
        ["markov", "cadena de markov", "cadenas de markov", "estacionaria",
         "markov chain"], estudio=["stochastic-processes"]),
    _sb("brownian-motion", "Brownian Motion",
        "Brownian motion, Ito calculus, stochastic differential equations",
        ["stochastic-processes"], "probability",
        ["browniano", "movimiento browniano", "ito", "wiener",
         "brownian motion"]),

    # ---- Computacion ------------------------------------------------------
    _sb("turing-machines", "Turing Machines",
        "Turing machines, the halting problem, Church-Turing thesis",
        ["computability-theory"], "computation",
        ["turing", "maquina de turing", "problema de la parada", "church",
         "halting problem"],
        pillar=PillarType.TYPE),
    # EL OBJETO QUE SOSTENIA A `recursion-theory`. Al fusionarla no se
    # pierde: baja un nivel y queda como hijo de `computability-theory`, que
    # es donde debia estar. Los grados de Turing son un orden parcial —
    # objetos los grados, flechas `<=` de reducibilidad— asi que es `C`.
    _sb("turing-degrees", "Turing Degrees",
        "Turing degrees: the partial order of relative computability",
        ["computability-theory"], "computation",
        ["grado de turing", "grados de turing", "reducibilidad de turing",
         "turing degree", "turing degrees", "turing reducible"],
        pillar=PillarType.TYPE),
    # `recursion-theory` SE RETIRO POR FUSION con `computability-theory`:
    # son sinonimos, y `DUPLICADOS` ya lo decia. Sus dos hijos reales
    # —`partial-recursive-functions` y `primitive-recursive-functions`—
    # pasaron a colgar de `computability-theory`, y el objeto que el indice
    # habia encontrado bajo ella, `TuringDegree`, no se pierde: baja un nivel
    # y queda donde debia, como hijo propio.

    # ═══ TANDA DE CURACION (41 modulos decididos a mano) ═════════════════
    # Los cuatro de `Computability`. `Computability.AkraBazzi.SumTransform`
    # se queda FUERA: es el teorema de Akra-Bazzi y sus piezas de
    # demostracion, no un objeto — el mismo caso que `prime-factorization`.
    _sb("finite-automata", "Finite Automata",
        "Deterministic and nondeterministic finite automata, regular languages",
        [], "computation",
        ["automata", "automatas", "automata finito", "automatas finitos",
         "afd", "afn", "lenguaje regular", "lenguajes regulares",
         "estado", "estados", "transicion", "aceptacion",
         "finite automaton", "finite automata", "dfa", "nfa",
         "regular language", "regular languages", "accepting state"],
        pillar=PillarType.TYPE, estudio=["turing-machines"]),
    _sb("formal-languages", "Formal Languages",
        "Languages as sets of words, concatenation, Kleene star",
        ["computability-theory"], "computation",
        ["lenguaje formal", "lenguajes formales", "palabra", "palabras",
         "cadena", "cadenas", "alfabeto", "concatenacion", "estrella de kleene",
         "formal language", "formal languages", "word", "string", "alphabet",
         "concatenation", "kleene star"],
        pillar=PillarType.TYPE),
    _sb("partial-recursive-functions", "Partial Recursive Functions",
        "Partial recursive and computable functions, the mu operator",
        ["computability-theory"], "computation",
        ["funcion parcial recursiva", "funciones parciales recursivas",
         "recursiva parcial", "computable", "computabilidad",
         "operador mu", "busqueda no acotada",
         "partial recursive", "partially recursive", "computable function",
         "mu operator", "unbounded search"],
        pillar=PillarType.TYPE),
    _sb("primitive-recursive-functions", "Primitive Recursive Functions",
        "Primitive recursion, bounded search, primitive recursive predicates",
        ["computability-theory"], "computation",
        ["recursiva primitiva", "recursivas primitivas",
         "recursion primitiva", "busqueda acotada", "codificacion",
         "primitive recursive", "primitive recursion", "bounded search"],
        pillar=PillarType.TYPE),
    # `Data.PFun` NO es de la rama `Computability`, pero el concepto si:
    # sobre `PFun` se define `Partrec`. La rama no es area; el concepto tiene
    # donde colgar.
    _sb("partial-functions", "Partial Functions",
        "Partial functions as arrows with a domain of definition",
        ["computability-theory"], "computation",
        ["funcion parcial", "funciones parciales", "dominio de definicion",
         "indefinido", "grafo de una funcion",
         "partial function", "partial functions", "domain of definition",
         "undefined"],
        pillar=PillarType.TYPE),

    _sb("np-completeness", "NP-Completeness",
        "P vs NP, polynomial reductions, Cook-Levin theorem",
        ["computational-complexity"], "computation",
        ["np", "np-completo", "npcompleto", "reduccion", "cook", "levin",
         "np-complete", "np-completeness"],
        pillar=PillarType.TYPE),
    _sb("lambda-calculus", "Lambda Calculus",
        "Untyped and typed lambda calculus, beta reduction, normalization",
        ["cic"], "computation",
        ["lambda", "calculo lambda", "beta", "normalizacion",
         "lambda calculus"],
        pillar=PillarType.TYPE),

    # ---- Optimizacion -----------------------------------------------------
    _sb("linear-programming", "Linear Programming",
        "Linear programs, simplex method, LP duality",
        ["convex-optimization"], "optimization",
        ["programacion lineal", "simplex", "linear programming"]),
    _sb("duality-theory", "Duality Theory",
        "Lagrangian duality, KKT conditions, strong duality",
        ["convex-optimization"], "optimization",
        ["dualidad", "lagrangiano", "kkt", "duality"]),
]


#: TANDA 2 DE CURACION (29-09-2026): la primera que se elige con el mapa de
#: huecos (`scripts/huecos_de_curacion.py`) y no a ojo. Diez conceptos de las
#: ramas de Mathlib con mas teoremas y ningun concepto curado que las ancle:
#: `Algebra.Order`, `Analysis.SpecialFunctions`, `Data.Set`, `Data.Finset`,
#: `Order.Interval`, `Analysis.Convex`, `CategoryTheory.Monoidal`, y los
#: monoides dentro de `Algebra.Group`.
#:
#: Lo que Lean decidio: que los 38 nombres existen, que son y con que
#: conceptos curados se relacionan por definicion (`scripts/proponer_tanda.py`
#: -> `data/tanda_propuesta.json`). Lo que decidio una persona: la marca, las
#: palabras y los padres. Y la entrada la decide la puerta
#: (`scripts/puerta_de_tanda.py`): en ProofNet la precision no baja, y en su
#: zona la cobertura sube sin que baje la precision.
#:
#: Las palabras van en FRASE donde una suelta competiria con un concepto
#: curado: «cardinal» es de `cardinals`, «tangente» de las variedades, «imagen»
#: de los homomorfismos. Y «positivo» no entra: robaria las consultas de
#: «entero positivo» a la teoria de numeros.
#:
#: Se cargan AL FINAL para no mover el orden de los que ya estaban, que decide
#: los empates del emparejador.
TANDA_2_SKILLS = [
    # LA PUERTA LA TUMBO LA PRIMERA VERSION DE ESTA TANDA, y por dos causas
    # generales que valen para toda tanda futura:
    #   · PALABRAS SUELTAS GENERICAS. La consulta llega en ingles y «subset»,
    #     «interval» o «inequality» salen en todas partes: `sets` ganaba 30
    #     plazas de ProofNet por «subset» con 7 aciertos y 113 sobrantes, y
    #     bajaba la precision global de 23,9 % a 21,9 %. Solo frases o
    #     terminos propios del concepto, como `_GENERICAS` en core.py.
    #   · MAS DE TRES NOMBRES. El runtime ofrece `piezas[:3]` de cada nodo;
    #     un cuarto nombre no llega nunca al prompt y el banco lo cuenta igual.
    _sb("sets", "Sets and Subsets",
        "Sets as predicates on a type: subsets, union, intersection, image, preimage",
        [], "set-theory",
        ["subconjunto", "subconjuntos", "union de conjuntos",
         "interseccion de conjuntos", "complemento de un conjunto",
         "imagen de un conjunto", "imagen inversa", "preimagen",
         "union of sets", "intersection of sets", "image of a set",
         "inverse image"], level=1, estudio=["zfc-axioms"]),
    # `semigroups` debajo y sus palabras se van con el (tanda 3, 03-10-2026):
    # `Monoid` extiende `Semigroup`.
    _sb("monoids", "Monoids",
        "Monoids and submonoids: an associative operation with identity; units",
        ["semigroups"], "algebra",
        ["monoide", "monoides", "submonoide", "submonoides",
         "elemento invertible", "monoid", "monoids",
         "submonoid"], level=1, estudio=["sets"]),
    _sb("partial-orders", "Partial Orders and Lattices",
        "Partial and linear orders, monotone maps, lattices, suprema and infima",
        [], "set-theory",
        ["orden parcial", "ordenes parciales", "conjunto parcialmente ordenado",
         "orden total", "orden lineal", "reticulo", "reticulos",
         "funcion monotona", "funciones monotonas", "partial order",
         "linear order", "lattice", "monotone function"], level=1, estudio=["sets"]),
    _sb("ordered-rings", "Ordered Rings and Fields",
        "Ordered semirings, rings and fields; absolute value; algebraic inequalities",
        ["ring-theory", "partial-orders"], "algebra",
        # sin «desigualdad» ni «valor absoluto»: ganaban 66 plazas de Herald
        # por «inequality» con CERO aciertos. Una desigualdad concreta no se
        # formaliza con `IsStrictOrderedRing`, sino con sus lemas.
        ["cuerpo ordenado", "cuerpos ordenados", "anillo ordenado",
         "anillos ordenados", "ordered field", "ordered fields",
         "ordered ring", "ordered semiring"], level=2),
    # PARTIDA EN DOS por la regla de los tres nombres: con cinco, `Real.cos`
    # y `Real.rpow` no llegaban nunca al prompt.
    _sb("exponential-logarithm", "Exponential and Logarithm",
        "The real exponential and logarithm, and real powers x^y",
        ["real-analysis"], "analysis",
        ["funcion exponencial", "exponencial", "logaritmo", "logaritmos",
         "logaritmo natural", "potencia real", "exponential function",
         "logarithm", "natural logarithm", "real power"], level=2),
    _sb("trigonometric-functions", "Trigonometric Functions",
        "Sine, cosine and tangent as real functions",
        ["real-analysis"], "analysis",
        ["seno", "coseno", "funcion tangente", "funciones trigonometricas",
         "trigonometrica", "trigonometricas", "sine", "cosine",
         "trigonometric", "trigonometric function"], level=2),
    _sb("finite-sets", "Finite Sets",
        "Finite sets and finite types; the number of elements of a finite set",
        [], "combinatorics",
        ["conjunto finito", "conjuntos finitos", "numero de elementos",
         "cuantos elementos", "tipo finito", "finite set", "finite sets",
         "number of elements", "finite type"], level=1, estudio=["sets"]),
    _sb("finite-sums", "Finite Sums and Products",
        "Sums and products over finite sets: the big operators",
        ["finite-sets", "monoids"], "algebra",
        ["sumatoria", "sumatorio", "suma finita", "sumas finitas",
         "productorio", "producto finito", "suma de los primeros",
         "summation", "finite sum", "finite product", "sum of the first"],
        level=2),
    _sb("intervals", "Intervals",
        "Closed, open and half-open intervals in an ordered type",
        ["partial-orders"], "set-theory",
        ["intervalo cerrado", "intervalo abierto", "intervalo semiabierto",
         "intervalos cerrados", "intervalos abiertos", "closed interval",
         "open interval", "half-open interval"], level=2),
    _sb("convexity", "Convexity",
        "Convex sets and convex and concave functions; Jensen's inequality",
        ["linear-algebra"], "analysis",
        ["conjunto convexo", "conjuntos convexos", "funcion convexa",
         "funciones convexas", "funcion concava", "jensen",
         "desigualdad de jensen", "envolvente convexa", "convex set",
         "convex function", "concave function", "convex hull"], level=2, estudio=["ordered-rings"]),
    _sb("monoidal-categories", "Monoidal Categories",
        "Monoidal and braided categories; monoid objects",
        ["cat-basics"], "category-theory",
        ["categoria monoidal", "categorias monoidales", "trenzada",
         "categoria trenzada", "objeto monoide", "monoidal category",
         "braided category", "monoid object"],
        pillar=PillarType.CAT, level=2),
]

#: LA TANDA 3 (03-10-2026): la jerarquia algebraica de Mathlib. 32 de las 62
#: clases que el grafo no nombraba dan estos cuatro conceptos
#: (`scripts/tanda_3.py`); cada flecha DEPENDENCY la respalda una `extends`
#: de Mathlib, y tiene que salir verdadera en `verdad_en_lean`. Callan en el
#: prompt (`interpretacion.CALLAN_EN_EL_PROMPT`) y van al final de la lista.
#:
#: OJO: ir al final NO basta para perder los empates. El cargador ordena por
#: nivel, asi que un concepto de nivel 1 entra antes que todos los de nivel 2 y
#: 3 y les gana el empate. Medido: con «groups» en el id, el de los monoides con
#: cero se metia en el top-4 de 7 ejercicios de grupos de ProofNet. Por eso se
#: llama `monoids-with-zero` —que es su objeto— y no `groups-with-zero`.
TANDA_3_SKILLS = [
    _sb("semigroups", "Semigroups and Magmas",
        "Semigroups and magmas: an associative operation without identity; cancellation",
        [], "algebra",
        ["semigrupo", "semigrupos", "magma", "magmas", "semigroup", "semigroups"],
        level=1, estudio=["sets"]),
    _sb("monoids-with-zero", "Monoids with Zero",
        "Monoids and groups with an absorbing zero: the multiplicative structure "
        "of rings and fields",
        ["monoids"], "algebra",
        ["monoide con cero", "monoides con cero", "grupo con cero",
         "grupos con cero", "monoid with zero", "group with zero",
         "groups with zero"], level=1),
    _sb("semirings", "Semirings",
        "Semirings: two operations, without additive inverses; the natural "
        "numbers, ideals of a ring",
        ["monoids-with-zero"], "algebra",
        ["semianillo", "semianillos", "semiring", "semirings"], level=1),
    _sb("division-rings", "Division Rings",
        "Division rings (skew fields): every nonzero element is invertible; "
        "quaternions, Wedderburn's theorem",
        ["ring-theory", "monoids-with-zero"], "algebra",
        ["anillo de division", "anillos de division", "cuerpo no conmutativo",
         "cuerpos no conmutativos", "division ring", "division rings",
         "skew field"], level=2),
]


ALL_DOMAIN_SKILLS: list[DomainSkillDef] = (
    ALGEBRA_SKILLS
    + SUBBRANCH_SKILLS
    + GEOMETRY_SKILLS
    + ANALYSIS_SKILLS
    + TOPOLOGY_SKILLS
    + LOGIC_SKILLS
    + NUMBER_THEORY_SKILLS
    + COMBINATORICS_SKILLS
    + PROBABILITY_SKILLS
    + SET_THEORY_SKILLS
    + CATEGORY_THEORY_SKILLS
    + COMPUTATION_SKILLS
    + OPTIMIZATION_SKILLS
    + LEAN_TACTICS_SKILLS
    + PROOF_STRATEGY_SKILLS
    + TANDA_2_SKILLS
    + TANDA_3_SKILLS
)

#: LA taxonomia de categorias matematicas del sistema, DERIVADA de las
#: habilidades y no declarada aparte.
#:
#: Es la imagen del funtor pi: Skills -> Agentes restringida a las habilidades
#: de dominio (ver nucleo/graph/functor.py). Antes esta misma lista estaba
#: escrita a mano en cinco sitios de tres subsistemas, atadas solo por un
#: comentario que decia "deben coincidir con balance_datasets.py". Coincidian,
#: pero nada lo garantizaba.
#:
#: Se ordena para que sea determinista: `classify_query` puntua recorriendola,
#: y un orden inestable resolveria los empates de forma distinta entre
#: ejecuciones.
CATEGORIAS_DE_DOMINIO: list[str] = sorted(
    {d.category for d in ALL_DOMAIN_SKILLS if getattr(d, "category", None)}
)

# Terminos ES+EN para las skills originales (L1-L2), que se definieron sin
# `keywords`. Sin esto solo las 96 sub-ramas eran localizables y consultas
# corrientes como "raiz de 2 irracional" o "numero complejo" dejaban el
# contexto del grafo completamente vacio en el prompt.
# Se aplica en load_math_domains() y NO pisa los keywords ya declarados.
EXTRA_KEYWORDS: dict[str, list[str]] = {
    # Algebra
    # el orden de un elemento y los ciclicos, con la curacion del 29-10-2026
    "group-theory":       ["grupo", "grupos", "group", "groups", "ciclico",
                           "ciclicos", "cyclic", "orden de un elemento",
                           "order of an element"],
    "ring-theory":        ["anillo", "anillos", "ring", "rings"],
    "field-theory":       ["cuerpo", "cuerpos", "campo", "campos", "field"],
    "module-theory":      ["modulo", "modulos", "module", "modules"],
    "commutative-algebra": ["algebra conmutativa", "conmutativa"],
    "representation-theory": ["representacion", "representaciones",
                              "representation"],
    "homological-algebra": ["algebra homologica", "homologica"],
    # Analisis
    "real-analysis":      ["analisis real", "real", "reales", "irracional",
                           "irracionales", "racional", "racionales",
                           "raiz cuadrada", "supremo", "infimo", "irrational"],
    "complex-analysis":   ["complejo", "complejos", "numero complejo",
                           "imaginario", "complex"],
    "functional-analysis": ["analisis funcional", "funcional", "functional"],
    "harmonic-analysis":  ["fourier", "armonico", "harmonic", "wavelet"],
    "operator-theory":    ["operador", "operadores", "operator"],
    "pde-techniques":     ["ecuacion en derivadas parciales", "edp", "pde"],
    # Geometria
    "euclidean-geometry": ["euclidiana", "euclides", "euclidean", "angulo",
                           "angulos", "grados"],
    "projective-geometry": ["proyectiva", "projective"],
    "differential-geometry": ["geometria diferencial", "green", "stokes",
                              "divergencia", "rotacional", "flujo"],
    "algebraic-geometry": ["geometria algebraica"],
    "complex-geometry":   ["geometria compleja", "kahler"],
    "symplectic-geometry": ["simplectica", "symplectic", "hamiltoniano"],
    # Topologia
    "point-set-topology": ["topologia", "topologico", "topologica", "abierto",
                           "cerrado", "entorno", "topology"],
    # Las palabras que nombran TEOREMAS SOBRE ESPACIOS se quedan aqui, que es
    # de donde hablan; las que nombran el INVARIANTE se fueron a
    # `derived-category`, que es el vertice del que sale la flecha H_*.
    "algebraic-topology": ["topologia algebraica", "mayer-vietoris",
                            "caracteristica de euler", "producto cup",
                            "poincare", "de rham", "euler characteristic",
                            "cup product"],
    "differential-topology": ["topologia diferencial"],
    "geometric-topology": ["topologia geometrica", "nudo", "nudos", "knot"],
    "homotopy-theory":    ["homotopia", "homotopy"],
    # Logica y conjuntos
    "model-theory":       ["teoria de modelos", "modelo", "modelos",
                           "satisfacibilidad", "model theory"],
    "proof-theory":       ["teoria de la demostracion", "demostracion",
                           "prueba", "proof theory"],
    "homotopy-type-theory": ["hott", "univalencia", "univalence"],
    # CADA NODO RECLAMA A SU NIVEL, Y ESTE LOS RECLAMABA TODOS.
    #
    # Declaraba `conjunto`, `conjuntos` y `set` —las palabras mas genericas
    # que hay— y contestaba `PolishSpace, StandardBorelSpace`, que es teoria
    # descriptiva de verdad y no es lo que pide quien escribe «la union de dos
    # conjuntos abiertos». Medido contra ProofNet: ocupaba 33 plazas y fallaba
    # las 33. Repartirlas sube la precision de 21,0 % a 22,0 %.
    #
    # Las genericas se van al nodo que SI las nombra: `numerable`/`countable`
    # a cardinals (Set.Countable), `zorn` a zfc-axioms, y `conjunto`
    # se queda solo en el nodo de AREA, que ya lo tenia y rankea detras.
    "descriptive-set-theory": ["espacio polaco", "espacios polacos",
                               "boreliano", "borelianos", "conjunto proyectivo",
                               "determinacion", "teoria descriptiva",
                               "teoria descriptiva de conjuntos",
                               "polish space", "borel set", "borel sets",
                               "descriptive set theory", "determinacy"],
    # Numeros
    "elementary-number-theory": ["teoria de numeros", "entero", "enteros",
                                 "number theory", "integer"],
    "algebraic-number-theory": ["teoria algebraica de numeros"],
    "analytic-number-theory": ["teoria analitica de numeros"],
    "arithmetic-geometry": ["geometria aritmetica", "curva eliptica",
                            "elliptic curve"],
    # Combinatoria
    "enumerative-combinatorics": ["combinatoria", "binomio", "binomial",
                                  "newton", "combinacion", "combinaciones",
                                  "permutacion", "permutaciones", "factorial",
                                  "combinatorics"],
    "graph-theory":       ["grafo", "grafos", "vertice", "arista", "graph"],
    "extremal-combinatorics": ["combinatoria extremal", "extremal"],
    "ramsey-theory":      ["ramsey"],
    "probabilistic-method": ["metodo probabilistico"],
    "algebraic-combinatorics": ["combinatoria algebraica"],
    # Probabilidad
    "probability-theory": ["probabilidad", "aleatorio", "aleatoria",
                           "probability"],
    "stochastic-processes": ["proceso estocastico", "estocastico",
                             "stochastic"],
    "martingale-theory":  ["martingala", "martingale"],
    "ergodic-theory":     ["ergodico", "ergodica", "ergodic"],
    # Categorias
    "higher-category-theory": ["categoria superior", "infinito-categoria",
                               "n-categoria"],
    "homological-algebra-cat": ["categoria derivada", "derived category"],
    # Computacion
    "computability-theory": ["computabilidad", "decidible", "indecidible",
                             "computability"],
    "computational-complexity": ["complejidad", "complexity"],
    "algorithm-analysis": ["algoritmo", "algoritmos", "algorithm"],
    "formal-verification": ["verificacion formal", "verification"],
    # Optimizacion
    "convex-optimization": ["optimizacion", "convexo", "convexa", "convex"],
    "discrete-optimization": ["optimizacion discreta", "entera"],
    "variational-methods": ["variacional", "variational", "euler-lagrange"],
}


# Tactica Lean por defecto de cada area matematica.
#
# Espeja CATEGORY_DEFAULT_TACTICS de multi_agent/colimit_agents.py, pero
# apuntando a las skills que EXISTEN en el grafo: los nombres sueltos del
# diccionario original ("norm_num", "linarith", "decide", "tauto") no son
# nodos, sino tacticas documentadas dentro de tactic-omega y tactic-aesop.
#
# Por que importa: ese conocimiento vivia en un diccionario de Python, al lado
# del grafo y no dentro. `_find_relevant_context` recorre vecinos, y como
# ningun morfismo unia un dominio con su tactica, `suggested_tactics` salia
# vacio en todos los prompts. Con estos morfismos el saber pasa a circular por
# la estructura categorica, que es lo que el paper afirma.
#
# El tipo es TRANSLATION y no DEPENDENCY a proposito: las tacticas son del
# pilar TYPE y los dominios de SET/CAT/LOG, asi que el morfismo cruza pilares
# (Definicion 4.2: TRANSLATION = transformacion entre pilares fundacionales).
#: Area -> cajones de tactica que MAS CIERRAN en esa area de Mathlib, en orden.
#:
#: Era un cajon por area, elegido a mano, y estaba mal: medido contra las
#: pruebas de Mathlib que cierran en una linea, siete de once areas apuntaban
#: primero a una tactica que no cierra ni una prueba de su propia area
#: (scripts/tacticas_reales_mathlib.py, y el analisis en CATEGORY_TACTIC_ORDER).
#:
#: Ahora son hasta tres, por frecuencia real, con su cuota. Que sean varios
#: importa: `_find_relevant_context` recorre vecinos, y un solo vecino obligaba
#: a acertar a la primera. El porcentaje viaja en el morfismo para que quien lo
#: lea sepa cuanta evidencia hay detras, en vez de tratar las tres igual.
CATEGORY_TACTIC_SKILLS: dict[str, list[tuple[str, int]]] = {
    "algebra":         [("tactic-simp", 61), ("tactic-rewrite", 29), ("tactic-aesop", 4)],
    "analysis":        [("tactic-simp", 50), ("tactic-rewrite", 23), ("tactic-aesop", 12)],
    "category-theory": [("tactic-simp", 66), ("tactic-rewrite", 21), ("tactic-aesop", 6)],
    "combinatorics":   [("tactic-simp", 56), ("tactic-rewrite", 16), ("tactic-aesop", 11)],
    "computation":     [("tactic-simp", 29), ("tactic-aesop", 22), ("tactic-ring", 19)],
    "geometry":        [("tactic-simp", 54), ("tactic-rewrite", 29), ("tactic-aesop", 5)],
    "logic":           [("tactic-simp", 66), ("tactic-rewrite", 19), ("tactic-induction", 9)],
    "number-theory":   [("tactic-simp", 55), ("tactic-rewrite", 22), ("tactic-ring", 7)],
    "probability":     [("tactic-simp", 52), ("tactic-rewrite", 28), ("tactic-aesop", 11)],
    "set-theory":      [("tactic-simp", 59), ("tactic-rewrite", 26), ("tactic-induction", 8)],
    "topology":        [("tactic-simp", 58), ("tactic-rewrite", 20), ("tactic-aesop", 11)],
    # SIN MEDIR: Mathlib no tiene un directorio para esta area. Se deja lo que
    # habia, con cuota 0 para que se vea que no hay evidencia detras.
    "optimization":    [("tactic-omega", 0)],
}

#: Compatibilidad: el cajon principal de cada area. Derivado, no escrito
#: aparte, para que no puedan divergir.
CATEGORY_TACTIC_SKILL: dict[str, str] = {
    k: v[0][0] for k, v in CATEGORY_TACTIC_SKILLS.items()
}


# Inter-pillar translation morphisms between domain skills
INTER_PILLAR_TRANSLATIONS = [
    # -- Orden faltante entre teorias de nivel medio (revision 2026-08-21) ----
    # Solo aristas inequivocas: el algebra homologica es prerrequisito real de
    # la (co)homologia y de su version categorica. Se anaden como DEPENDENCY
    # porque son relaciones de ORDEN (teoria ⊃ subteoria), no traducciones.
    #
    # NO se anaden aristas para "cerrar" los huecos [module+ring theory] ni
    # [functors+module theory]: exigirian commutative-algebra <= tensor-products
    # o homological-algebra <= abelian-categories, que son FALSAS (los productos
    # tensoriales y las categorias abelianas son mas primitivos). Esos huecos
    # son genuinos: el patron no tiene minima cota superior porque la matematica
    # se ramifica ahi. Forzarlos seria justo el error que se elimino de
    # build_join_for_pattern.
    # LA INCLUSION QUE FALTABA: una de las dos patas del pushout que define la
    # categoria derivada. El grafo tenia el vertice a medias y esta arista no
    # estaba en absoluto.
    ("exact-sequences", "homological-algebra", MorphismType.DEPENDENCY,
     {"relation": "acyclic-complexes-include-into-homological-algebra",
      "construccion": "inclusion-de-aciclicos"}),
    # Las que ENTRABAN en homology/cohomology pasan al apice real.
    ("homological-algebra", "derived-category", MorphismType.STUDY,
     {"relation": "quotient-by-quasi-isomorphisms",
      "construccion": "localizacion"}),
    ("exact-sequences", "derived-category", MorphismType.DEPENDENCY,
     {"relation": "acyclics-collapse-to-zero", "construccion": "colapso"}),
    ("algebraic-topology", "derived-category", MorphismType.STUDY,
     {"relation": "singular-chains-descend-to-the-quotient",
      "construccion": "cadenas-singulares"}),
    # Y LAS FLECHAS QUE SON: H_* y H^*, del apice a su codominio. Difieren en
    # el signo de la graduacion, no en dominio ni codominio, asi que llevan
    # `construccion` para que la congruencia automatica no las confunda.
    ("derived-category", "graded-objects", MorphismType.STUDY,
     {"relation": "homology-functor", "construccion": "H_*"}),
    ("derived-category", "graded-objects", MorphismType.STUDY,
     {"relation": "cohomology-functor", "construccion": "H^*"}),
    # Las que SALIAN de homology/cohomology salen ahora del codominio.
    ("graded-objects", "tactic-simp", MorphismType.TRANSLATION,
     {"relation": "graded-computations-normalize-by-simp"}),
    # AL REVES HASTA EL 28-09-2026: iba homological-algebra -> ...-cat, «la
    # version de modulos precede a la categorica», que es un orden de
    # ENSEÑANZA. Bajo la convencion (A) la arista pide un funtor I(b) -> I(a),
    # y el que existe es el de un complejo sobre una categoria abeliana a esa
    # categoria: `DerivedCategory` pide `[Abelian C]`, y el veredicto de
    # `homological-algebra` dice «un complejo de cadenas sobre una categoria
    # abeliana». Lo mismo que ya decia el comentario de arriba: las
    # categorias abelianas son mas primitivas. La TRADUCCION de abajo no es un
    # morfismo de orden y se queda como estaba.
    #
    # El orden de ENSEÑANZA no se perdio para siempre: desde el 02-10-2026 es
    # una flecha de estudio, `homological-algebra => homological-algebra-cat`
    # (ver su definicion), y en el orden de estudio anula a esta.
    #
    # LA CONSTRUCCION QUE LA REALIZA (14-10-2026): los modulos sobre un anillo
    # forman una categoria abeliana, la instancia `ModuleCat.abelian` de
    # Mathlib. El testigo la cita por su nombre.
    ("homological-algebra-cat", "homological-algebra", MorphismType.DEPENDENCY,
     {"relation": "complexes-live-over-an-abelian-category",
      "construccion": "modulos-abeliana",
      "teorema_lean": "ConstruccionesNombradas.modulos_abeliana"}),
    # Algebra <-> Category Theory
    ("homological-algebra", "algebraic-topology", MorphismType.ANALOGY,
     {"analogy": "homology-in-algebra-and-topology"}),
    # LA TRADUCCION LLEVA SU TEOREMA (14-10-2026): es la inmersion de
    # Freyd–Mitchell, `CategoryTheory.Abelian.freyd_mitchell`. Toda categoria
    # abeliana entra plena, fiel y exactamente en una de modulos, y por eso lo
    # que se demuestra para modulos se traslada a ella. La flecha ya existia;
    # se le pone la construccion en vez de anadir otra paralela que diria lo
    # mismo. Y es TRADUCCION, no DEPENDENCIA: con la dependencia de arriba
    # cerraria un ciclo y el orden de Lean dejaria de ser antisimetrico.
    ("homological-algebra", "homological-algebra-cat", MorphismType.TRANSLATION,
     {"translation": "module-to-abelian-category",
      "construccion": "freyd-mitchell",
      "teorema_lean": "ConstruccionesNombradas.freyd_mitchell_traduccion"}),
    # Geometry <-> Category Theory
    ("algebraic-geometry", "homological-algebra-cat", MorphismType.STUDY,
     {"relation": "sheaf-cohomology-via-derived-categories"}),
    # Topology <-> Type Theory
    ("homotopy-theory", "homotopy-type-theory", MorphismType.TRANSLATION,
     {"translation": "spaces-as-types"}),
    # Analysis <-> Category Theory
    ("operator-theory", "homological-algebra-cat", MorphismType.ANALOGY,
     {"analogy": "operator-algebras-categorical-structure"}),
    # Logic <-> Type Theory
    ("proof-theory", "algorithm-analysis", MorphismType.TRANSLATION,
     {"translation": "proofs-as-programs"}),
    ("model-theory", "computability-theory", MorphismType.ANALOGY,
     {"analogy": "definability-computability"}),
    # Number Theory cross-connections
    ("arithmetic-geometry", "algebraic-topology", MorphismType.ANALOGY,
     {"analogy": "etale-cohomology"}),
    # Combinatorics <-> Algebra
    ("algebraic-combinatorics", "representation-theory", MorphismType.ANALOGY,
     {"analogy": "symmetric-group-representations"}),
    # LA PATA QUE FALTABA. `representation-theory`, leida como categoria TOTAL
    # sobre grupos variables —objeto (G, M), morfismo (phi, f) con phi : G -> H
    # y f : M -> Res_phi N equivariante— es el apice de
    # {group-actions, group-theory, module-theory}:
    #
    #   group-actions  -> linealizacion,  (G, X) |-> (G, k[X])   [Rep.linearization]
    #   group-theory   -> regular,        G      |-> (G, k[G])
    #   module-theory  -> grupo trivial,  M      |-> (1, M)
    #
    # Las tres covariantes. En Mathlib `Rep k G` es la version con G FIJO; la
    # version sobre G variable es la construccion de Grothendieck de la
    # restriccion y hay que montarla a mano.
    ("group-actions", "representation-theory", MorphismType.DEPENDENCY,
     {"relation": "linearization-of-a-G-set", "construccion": "linearization"}),
    # Lean Tactics <-> Proof Strategies
    ("tactic-apply", "strategy-backward", MorphismType.DEPENDENCY,
     {"relation": "apply-enables-backward-reasoning"}),
    ("tactic-induction", "strategy-inductive", MorphismType.DEPENDENCY,
     {"relation": "induction-tactic-enables-inductive-strategy"}),
    ("strategy-contradiction", "proof-theory", MorphismType.ANALOGY,
     {"analogy": "contradiction-as-proof-theoretic-method"}),
]


# =========================================================================
# LOADING FUNCTION
# =========================================================================

def get_domain_skill_count() -> int:
    """Return the total number of domain skills."""
    return len(ALL_DOMAIN_SKILLS)


def get_domain_categories() -> dict[str, int]:
    """Return skill count by category."""
    cats: dict[str, int] = {}
    for s in ALL_DOMAIN_SKILLS:
        cats[s.category] = cats.get(s.category, 0) + 1
    return cats


def load_math_domains(graph: SkillCategory) -> dict[str, int]:
    """
    Load all mathematical domain skills into a SkillCategory.

    Only adds skills whose dependencies are already present in the graph.
    Skills are added in topological order (level 1 first, then level 2)
    so that intra-domain dependencies resolve correctly.

    Args:
        graph: The SkillCategory to populate.

    Returns:
        Dict with counts: added, skipped, translations.
    """
    existing_ids = set(graph._skills.keys())
    added = 0
    skipped = 0

    sorted_skills = sorted(ALL_DOMAIN_SKILLS, key=lambda s: s.level)

    # LA ADMISION SE CALCULA POR PUNTO FIJO, no en una sola pasada.
    #
    # La puerta existe para DEGRADAR CON GRACIA: si se carga sobre un grafo sin
    # los cimientos L0, las skills cuyos prerrequisitos no existen no entran, y
    # no se construye medio grafo colgando de nada. Eso hay que conservarlo.
    #
    # Pero se comprobaba contra `existing_ids` SOBRE LA MARCHA, asi que el
    # veredicto dependia del ORDEN del fichero: una skill cuyo prerrequisito se
    # procesa despues se descartaba ENTERA —no una arista, el nodo—, y en
    # silencio.
    #
    # Se vio al invertir cuatro dependencias contra el DAG de Mathlib: al pasar
    # `zfc-classes` a depender de `zfc-sets`, `zfc-classes` DESAPARECIO del
    # grafo, y con ella `similarity-transformations` y `projective-varieties`.
    # Tres nodos menos por reordenar una lista de prerrequisitos.
    #
    # El punto fijo da las dos cosas: se repasa la lista hasta que no entre
    # nada nuevo, asi que el orden deja de importar, y una skill cuya cadena de
    # prerrequisitos no llega a nada existente sigue sin entrar. Sobre un grafo
    # vacio admite lo mismo que antes; sobre el grafo real, tambien, mas las
    # que solo se caian por la posicion en el fichero.
    #
    # Cuentan las dos clases de prerrequisito, el de Lean y el de estudio: una
    # skill cuelga del grafo por cualquiera de los dos, y pasar una arista de
    # `dependencies` a `estudio` no puede dejar fuera al nodo.
    admitidos = set(existing_ids)
    while True:
        nuevos = [s for s in sorted_skills
                  if s.id not in admitidos
                  and (not (s.dependencies or s.estudio)
                       or any(d in admitidos
                              for d in [*s.dependencies, *s.estudio]))]
        if not nuevos:
            break
        admitidos |= {s.id for s in nuevos}

    for sdef in sorted_skills:
        if sdef.id in existing_ids:
            skipped += 1
            continue

        if sdef.id not in admitidos:
            skipped += 1
            continue

        skill = Skill(
            id=sdef.id,
            name=sdef.name,
            description=sdef.description,
            pillar=sdef.pillar,
            level=sdef.level,
            metadata={
                # HEREDADO. Se conserva porque hay tests y vistas que lo leen;
                # nada nuevo deberia decidir un area con este campo. La base
                # canonica es `area` y la clase de objeto es `sort`.
                "category": sdef.category,
                # LA BASE. None cuando la etiqueta no nombra un area: una
                # tactica no es de topologia ni de algebra, y eso es una
                # respuesta, no un hueco.
                "area": _areas.area_de_categoria(sdef.category),
                "sort": (_areas.sort_de_categoria(sdef.category)
                         or _areas.CONCEPTO),
                # Los keywords propios mandan; EXTRA_KEYWORDS solo rellena las
                # definiciones antiguas que se escribieron sin ellos.
                "keywords": sdef.keywords or EXTRA_KEYWORDS.get(sdef.id, []),
            },
        )
        graph.add_skill(skill)
        existing_ids.add(sdef.id)
        added += 1

    # ── LAS DEPENDENCIAS, EN UNA SEGUNDA PASADA ────────────────────────────
    #
    # Esto se hacia DENTRO del bucle de arriba, con `if dep_id in existing_ids`,
    # y esa condicion descartaba EN SILENCIO cualquier prerrequisito que se
    # procesara despues. El orden por nivel tapaba casi todo el problema —
    # medido: una sola arista perdida, `measure-theory -> ergodic-theory`,
    # porque `ergodic-theory` esta declarada en el nivel 2 y su prerrequisito
    # `measure-theory` en el 3, y un prerrequisito nunca deberia estar mas
    # abajo que quien lo necesita.
    #
    # Una sola arista es poco, pero el descarte es silencioso y la lista tiene
    # 251 dependencias: basta reordenar dos declaraciones o tocar un nivel para
    # perder aristas sin que nada avise. Separar las dos pasadas quita la
    # restriccion de orden de raiz, y de paso permite declarar prerrequisitos
    # en cualquier sentido sin pelearse con la posicion en el fichero.
    #
    # Se sigue comprobando que el destino exista: una dependencia hacia un id
    # que no esta en el grafo es un error de escritura, no una arista.
    for sdef in sorted_skills:
        if sdef.id not in existing_ids:
            continue
        for dep_id in sdef.dependencies:
            if dep_id in existing_ids:
                graph.add_morphism(dep_id, sdef.id, MorphismType.DEPENDENCY)
        for previo in sdef.estudio:
            if previo in existing_ids:
                graph.add_morphism(previo, sdef.id, MorphismType.STUDY)

    # Add inter-pillar translations
    translations = 0
    for src, tgt, mtype, meta in INTER_PILLAR_TRANSLATIONS:
        if src in existing_ids and tgt in existing_ids:
            result = graph.add_morphism(src, tgt, mtype, metadata=meta)
            if result:
                translations += 1

    # Conectar cada skill de dominio con la tactica Lean por defecto de su area.
    # Sin estos morfismos el grafo tiene capa tactica pero nadie llega a ella:
    # `_find_relevant_context` mira los vecinos de las skills que casan con la
    # consulta, y ninguno era una tactica.
    tactic_links = 0
    for sdef in ALL_DOMAIN_SKILLS:
        for tactic_id, cuota in CATEGORY_TACTIC_SKILLS.get(sdef.category, ()):
            if sdef.id == tactic_id:
                continue
            if sdef.id in existing_ids and tactic_id in existing_ids:
                result = graph.add_morphism(
                    sdef.id, tactic_id, MorphismType.TRANSLATION,
                    metadata={"translation": "area-to-measured-tactic",
                              "cuota_mathlib": cuota,
                              "construccion": "tactica-%s" % tactic_id},
                )
                if result:
                    tactic_links += 1

    return {
        "added": added,
        "skipped": skipped,
        "translations": translations,
        "tactic_links": tactic_links,
    }


# ═══════════════════════════════════════════════════════════════════════════
# LOS NODOS DE COBERTURA GENERADOS DESDE MATHLIB
#
# El grafo curado cubria el 32,7 % de los teoremas de Mathlib, y el hueco no
# estaba repartido al azar: `Order` a cero con 12 128 teoremas, `Data` al 3,4 %
# con 19 303 — es decir, orden, desigualdades y la matematica elemental. Medido:
# ante `(a+b)^2 = a^2+2ab+b^2` NO HABIA NODO que recuperar, y por eso tres
# emparejadores distintos sacaron ~7 % en algebra mientras acertaban 53-66 % en
# geometria, donde el nodo si existe.
#
# Este cargador mete los 44 conceptos que mas pesan (>= 500 teoremas), leidos de
# la taxonomia de Mathlib por scripts/generar_nodos_mathlib.py.
#
# TRES CAUTELAS, y las tres importan:
#
# 1. VAN MARCADOS. `origen="mathlib"`, `interpretado=False`. Los 173 de arriba
#    llevan un veredicto categorico decidido a mano —«un objeto es un grupo, las
#    flechas son homomorfismos»—; estos solo dicen donde vive algo. Sin la marca,
#    interpretacion.py afirmaria sobre ellos lo que nadie ha decidido.
#
# 2. SUS DEPENDENCIAS SON REALES. Salen del DAG de imports de Mathlib, que es
#    aciclico y esta en el fuente. No son curacion humana y no pueden estar al
#    reves, a diferencia de las 223 escritas a mano, de las que 6 siguen bajo
#    sospecha.
#
# 3. SE ENGANCHAN AL PILAR COMO LOS DEMAS. Un nodo sin conexion con el resto
#    rompe la conexidad del grafo. Se usa la misma convencion que ya seguian los
#    163 de dominio —`dependencies=["zfc-axioms"]`— y no una arista inventada.
# ═══════════════════════════════════════════════════════════════════════════

#: Pilar -> el nodo de nivel 0 del que cuelga. Misma convencion que los curados.
_BASE_DE_PILAR = {
    "SET": "zfc-axioms",
    "CAT": "cat-basics",
    "LOG": "fol-deduction",
    "TYPE": "cic",
}


def load_mathlib_coverage(graph) -> dict:
    """Añade al grafo los nodos de cobertura generados desde Mathlib.

    Devuelve el recuento, o ceros si el modulo generado no esta — que es un
    estado legitimo: el grafo curado funciona sin el.
    """
    import logging
    _log = logging.getLogger(__name__)
    try:
        from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    except ImportError:
        _log.info("sin nucleo/pillars/mathlib_taxonomy.py: no se añade cobertura")
        return {"added": 0, "skipped": 0, "links": 0}

    existentes = set(graph.skill_ids)
    added = skipped = links = 0

    for nodo in NODOS_MATHLIB:
        if nodo.id in existentes:
            skipped += 1
            continue
        graph.add_skill(Skill(
            id=nodo.id,
            name=nodo.name,
            description=nodo.description,
            pillar=PillarType[nodo.pillar],
            level=nodo.level,
            metadata={
                "category": nodo.category,
                # EL AREA SE DERIVA DEL MODULO, no de la etiqueta curada: es
                # la ruta de Mathlib la que dice donde vive este nodo, y es la
                # unica de las dos fuentes que no se escribio a mano.
                "area": (_area_de(nodo.modulo)
                         if _areas.es_area(_area_de(nodo.modulo)) else None),
                "sort": _areas.MODULO,
                "keywords": nodo.keywords,
                # La marca. Sin esto no se distingue de un nodo interpretado.
                "origen": "mathlib",
                "interpretado": False,
                "modulo": nodo.modulo,
                "teoremas": nodo.teoremas,
            },
        ))
        added += 1
        existentes.add(nodo.id)

    # ── LOS IMPORTS AGREGADOS NO SON UNA DEPENDENCIA ──────────────────────
    #
    # Aqui se creaban 618 aristas DEPENDENCY con `nodo.dependencies`, que son
    # los imports de Mathlib AGREGADOS a estos 125 nodos. Agregar un DAG no da
    # un DAG: si un modulo del grupo A importa uno de B y otro de B importa uno
    # de A, el agregado tiene un 2-ciclo. Medido con networkx: 4 componentes
    # fuertemente conexas, la mayor de 80 nodos, con 426 aristas dentro.
    #
    # No es un detalle estetico. El grafo AFIRMA ser una categoria delgada —los
    # colimites de `patterns.py` y la prueba de `ColimitVerifier.lean` piden que
    # la alcanzabilidad sea un preorden— y una componente fuerte de 80 nodos
    # dice que esos 80 objetos son mutuamente isomorfos. Es falso.
    #
    # Y rompian la puerta de entrada al grafo: con ellas, `area-algebra`
    # alcanzaba 178 de 315 nodos y un nodo pertenecia a 4,3 areas de media.
    # Entrar por area no podaba nada. Sin ellas: mediana 10 nodos por cono,
    # 0,9 areas por nodo — casi una particion.
    #
    # La jerarquia REAL de estos nodos no se pierde: esta en las aristas
    # `general-se-inyecta-en-especial`, que salen del anidamiento de modulos y
    # si son aciclicas. El mapa de modulos sigue en su JSON para quien lo
    # necesite; lo que desaparece es la pretension de que sea un orden.
    for nodo in NODOS_MATHLIB:
        if nodo.id not in existentes:
            continue
        base = _BASE_DE_PILAR.get(nodo.pillar)
        if base and base in existentes:
            if graph.add_morphism(base, nodo.id, MorphismType.DEPENDENCY,
                                  metadata={"relation": "cobertura-sobre-el-pilar",
                                            "construccion": "cobertura"}):
                links += 1

    _log.info("Cobertura Mathlib: %d nodos, %d aristas", added, links)
    return {"added": added, "skipped": skipped, "links": links}


# ═══════════════════════════════════════════════════════════════════════════
# EL ESQUELETO DE AREAS: lo que faltaba entre los pilares y los dominios
#
# Medido: los 173 curados y los 125 generados eran DOS GRAFOS. Cero aristas
# entre ellos sin contar la costura al pilar, y los 125 generados cuelgan
# directos de `zfc-axioms` porque asi los enganche yo «para no dejar islas».
#
# `mathlib-linearalgebra-basis` alcanzaba 81 nodos hacia arriba y ni uno era
# curado: no pasaba por `linear-algebra`, ni por `module-theory`, ni por
# `ring-theory` —los tres existen— sino que saltaba a ZFC de una vez.
#
# LA JERARQUIA YA ESTABA ESCRITA, en el anidamiento de modulos de Mathlib:
#
#     Algebra  ->  Algebra.Field  ->  Algebra.Field.Defs
#
# Y LA DIRECCION ES DE LO GENERAL A LO ESPECIAL, que es la convencion que el
# grafo curado ya seguia —`group-theory -> ring-theory -> field-theory`—. Un
# cuerpo es un anillo con mas axiomas: la teoria general SE INYECTA en la
# especializada. `Algebra` no es el colimite de sus ramas; es su base.
#
# De ahi que estos nodos entren con cn=0, como bases declaradas, y no como
# colimites construidos. Lo construido esta mas arriba, en lo que las liga.
#
# POR QUE ESTO Y NO EL DAG DE IMPORTS. Se probo: el DAG solo relacionaba 7 de
# los 125, porque cada lado apunta a zonas distintas de Mathlib. El anidamiento
# si los relaciona, y ademas es un ARBOL por construccion —un padre por modulo,
# sin ciclos— a diferencia de la dependencia, que al agregarla producia 133
# ciclos y una mega-area con el 68 % de Mathlib.
#
# QUE SE DEJA FUERA. `Data`, con 21 generados. No es una teoria matematica sino
# infraestructura de Lean, y la lectura «lo general se inyecta en lo especial»
# no dice nada de ella: `Data` no es una teoria mas general de `Data.Set`. Sus
# nodos siguen colgando del pilar hasta que alguien decida que es.
# ═══════════════════════════════════════════════════════════════════════════

#: Area de primer nivel de Mathlib -> el nodo base del que cuelga.
_PILAR_DE_AREA = {
    "CategoryTheory": "cat-basics",
    "Logic": "fol-deduction",
    # el orden es una estructura sobre conjuntos, y su base es ZFC como el
    # resto; se deja explicito para que no dependa del valor por defecto
    "OrderTheory": "zfc-axioms",
    "ModelTheory": "fol-deduction",
    "Computability": "cic",
}
_PILAR_POR_DEFECTO = "zfc-axioms"

#: Fuera del esqueleto, con su motivo. Vacio hoy: `Data` estuvo aqui con el
#: motivo «infraestructura de Lean, no una teoria», y era falso —`Data.Set`,
#: `Data.Nat` y `Data.Real` son los objetos de la matematica elemental—. Lo
#: cierto era otra cosa: «Data» no es el nombre de un area, es una carpeta.
_AREAS_EXCLUIDAS: set[str] = set()

#: `Data.X` -> el area de la que X habla de verdad.
#:
#: ESTO ES UN JUICIO, no una derivacion. La ruta del modulo no lo contiene:
#: Mathlib guarda en la misma carpeta los naturales y las matrices. Sin este
#: mapa los 21 nodos de `Data` cuelgan del pilar y de nada mas, que es donde
#: se quedaron al retirar los imports agregados.
_AREA_DE_DATA = {
    # los conjuntos y los tipos finitos basicos
    "Set": "SetTheory", "Fin": "SetTheory", "Sum": "SetTheory",
    # los sistemas numericos
    "Nat": "NumberTheory", "Int": "NumberTheory", "Rat": "NumberTheory",
    "PNat": "NumberTheory", "ENat": "NumberTheory", "Num": "NumberTheory",
    # la recta real y sus compactificaciones, y las sucesiones
    "Real": "Analysis", "NNReal": "Analysis", "ENNReal": "Analysis",
    "EReal": "Analysis", "Seq": "Analysis",
    # matrices y funciones de soporte finito: la base de los modulos libres
    "Matrix": "LinearAlgebra", "Finsupp": "LinearAlgebra",
    "DFinsupp": "LinearAlgebra",
    # estructuras de conteo
    "Finset": "Combinatorics", "List": "Combinatorics",
    "Multiset": "Combinatorics", "Sym": "Combinatorics",
}

#: Carpetas de Mathlib cuyo nombre no es el del area matematica.
_RENOMBRA_AREA = {"Order": "OrderTheory"}


def _area_de(modulo: str) -> str:
    """`Mathlib.Algebra.Field.Defs` -> `Algebra`.

    Con dos excepciones curadas: `Data.X` se resuelve por X, porque «Data» es
    una carpeta y no un area; y `Order` se llama teoria del orden.
    """
    p = (modulo or "").replace("Mathlib.", "", 1).split(".")
    if not p or not p[0]:
        return ""
    if p[0] == "Data" and len(p) > 1:
        return _AREA_DE_DATA.get(p[1], "")
    return _RENOMBRA_AREA.get(p[0], p[0])


def load_jerarquia_areas(graph) -> dict:
    """Inserta los nodos de área que unen los dos grafos.

    Antes solo se creaban las áreas con AMBOS TIPOS —curados y generados—,
    porque el área servía para COSER los dos grafos y una con un solo tipo no
    cosía nada.

    Ese criterio ya no vale: el área es ahora la PUERTA DE ENTRADA al grafo, y
    una puerta con sólo nodos generados sigue siendo una puerta. El grafo no
    tiene ninguna skill curada de orden ni de retículos, y la teoría del orden
    no deja de existir por eso — con el criterio viejo, los doce nodos de
    `Order.*` se quedaban sin área y sin forma de ser alcanzados.
    """
    import json as _json
    import logging as _logging
    _log = _logging.getLogger(__name__)

    try:
        from nucleo.rutas import dato
        with open(dato("mathlib_modulos.json"), encoding="utf-8") as fh:
            por_skill = _json.load(fh)["por_skill"]
    except Exception as e:
        _log.warning("sin mapa de modulos (%s): no se crea el esqueleto de "
                     "areas", type(e).__name__)
        return {"areas": 0, "aristas": 0}
    try:
        from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    except ImportError:
        NODOS_MATHLIB = []

    existentes = set(graph.skill_ids)
    miembros = {}          # area -> {"curados": [...], "generados": [...]}
    for sk, mods in por_skill.items():
        if sk not in existentes:
            continue
        for m in mods:
            a = _area_de(m)
            if a:
                miembros.setdefault(a, {"curados": set(), "generados": set()})
                miembros[a]["curados"].add(sk)
                break
    for nodo in NODOS_MATHLIB:
        if nodo.id not in existentes:
            continue
        a = _area_de(nodo.modulo)
        if a:
            miembros.setdefault(a, {"curados": set(), "generados": set()})
            miembros[a]["generados"].add(nodo.id)

    areas = aristas = 0
    for a, m in sorted(miembros.items()):
        if a in _AREAS_EXCLUIDAS:
            continue
        if not (m["curados"] or m["generados"]):
            continue          # un area vacia no es una puerta
        aid = "area-" + a.lower()
        if aid in existentes:
            continue
        base = _PILAR_DE_AREA.get(a, _PILAR_POR_DEFECTO)
        graph.add_skill(Skill(
            id=aid,
            name="Área · %s" % a,
            description="La teoría general de %s, tal como Mathlib la agrupa. "
                        "Se inyecta en cada una de sus especializaciones."
                        % a,
            pillar=graph.get_skill(base).pillar if graph.get_skill(base)
            else PillarType.SET,
            level=1,
            metadata={
                "category": "area",
                # UN NODO DE AREA ES SU PROPIA AREA. Es un objeto de la BASE,
                # no de una fibra, y por eso `sort` lo separa de los otros.
                "area": a,
                "sort": _areas.AREA,
                # LA PUERTA ESTABA CERRADA. Los 22 nodos de area tenian cero
                # keywords —medido, `0 de 22`— asi que el emparejador lexico
                # no podia entrar por ellos: el id `area-numbertheory` no casa
                # con «numeros primos» ni con «number theory».
                "keywords": _areas.keywords_de_area(a),
                "origen": "jerarquia-mathlib",
                # No lleva veredicto categorico: es un nodo de ESTRUCTURA,
                # leido del anidamiento de modulos y no interpretado a mano.
                "interpretado": False,
                "modulo": "Mathlib." + a,
                "miembros_curados": sorted(m["curados"]),
                "miembros_generados": sorted(m["generados"]),
            },
        ))
        existentes.add(aid)
        areas += 1
        # el pilar es prerrequisito del area
        if graph.add_morphism(base, aid, MorphismType.DEPENDENCY,
                              metadata={"relation": "pilar-sostiene-area",
                                        "construccion": "jerarquia"}):
            aristas += 1
        # y el area es prerrequisito de todo lo suyo: de lo general a lo
        # especial, que es la direccion que el grafo curado ya seguia
        for hijo in sorted(m["curados"] | m["generados"]):
            # EL PILAR NO ES HIJO DEL AREA QUE SOSTIENE.
            # `cat-basics` sostiene a `area-categorytheory` y ademas figuraba
            # entre sus miembros: las dos aristas juntas daban un 2-ciclo, el
            # unico que quedaba tras quitar los imports agregados.
            if hijo == base:
                continue
            if graph.add_morphism(aid, hijo, MorphismType.DEPENDENCY,
                                  metadata={"relation": "general-se-inyecta-en-especial",
                                            "construccion": "jerarquia"}):
                aristas += 1

    _log.info("Esqueleto de areas: %d nodos, %d aristas", areas, aristas)
    return {"areas": areas, "aristas": aristas}
