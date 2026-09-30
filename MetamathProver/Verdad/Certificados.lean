import Mathlib
import MetamathProver.Verdad.Relaciones

/-!
# Certificados de verdad del grafo de conceptos

GENERADO por `scripts/verdad_en_lean.py`: no se edita a mano.

Grafo 362 nodos / 1652 morfismos (huella b4bcecf70a9722ea), Mathlib 401ee04251820d5c3604d9fb076a31c70690eb55, 2026-09-30.

Cada `afirma "a" "b"` es una dependencia del modelo que Lean dio por
verdadera: alguna constante que denota a `b` extiende o usa a alguna que
denota a `a`. Cada `pertenece` es una arista de un área a un concepto que
Lean dio por verdadera: el concepto se declara en un módulo del área. Lean
las vuelve a decidir en cada compilación; si una deja de ser verdad, la
compilación falla con su nombre.
-/

denota "abelian-categories" ["CategoryTheory.Abelian"]
denota "abelian-groups" ["CommGroup", "AddCommGroup", "AddCommGrpCat"]
denota "adjunctions" ["CategoryTheory.Adjunction"]
denota "affine-varieties" ["AlgebraicGeometry.AffineScheme"]
denota "algebraic-geometry" ["AlgebraicGeometry.Scheme"]
denota "algebraic-number-theory" ["NumberField", "FunctionField", "NumberField.RingOfIntegers"]
denota "algebraic-topology" ["FundamentalGroupoid", "Path.Homotopy", "TopCat", "TopCat.CWComplex"]
denota "arithmetic-geometry" ["AlgebraicGeometry.Scheme", "CategoryTheory.Over"]
denota "banach-spaces" ["NormedSpace", "CompleteSpace"]
denota "bases-and-dimension" ["Module.Basis", "LinearIndependent", "Module.finrank"]
denota "bilinear-forms" ["LinearMap.BilinForm", "QuadraticForm"]
denota "cardinals" ["Cardinal"]
denota "cat-basics" ["CategoryTheory.Category", "CategoryTheory.CategoryStruct", "CategoryTheory.Cat"]
denota "character-modules" ["CharacterModule"]
denota "character-theory" ["FDRep.character"]
denota "collinearity-coplanarity" ["Collinear", "Coplanar"]
denota "commutative-algebra" ["CommRing", "Ideal", "Ideal.span", "CommRingCat"]
denota "compactness" ["CompactSpace", "IsCompact", "CompHaus"]
denota "complex-analysis" ["AnalyticOnNhd", "DifferentiableOn"]
denota "complex-geometry" ["IsManifold"]
denota "conditional-expectation" ["MeasureTheory.condExp"]
denota "conformal-maps" ["IsConformalMap"]
denota "congruence-transformations" ["Congruent"]
denota "connectedness" ["ConnectedSpace"]
denota "convexity" ["Convex", "ConvexOn", "ConcaveOn"]
denota "covering-spaces" ["IsCoveringMap"]
denota "derivations" ["Derivation"]
denota "derived-category" ["DerivedCategory", "DerivedCategory.Q"]
denota "descriptive-set-theory" ["PolishSpace", "StandardBorelSpace"]
denota "different-ideal" ["differentIdeal"]
denota "differential-forms" ["ContinuousAlternatingMap"]
denota "differential-geometry" ["IsManifold", "ContMDiff"]
denota "differential-topology" ["IsManifold"]
denota "differentiation" ["deriv", "HasDerivAt", "DifferentiableAt", "mfderiv", "TangentBundle"]
denota "divisibility-gcd" ["GCDMonoid", "Associates"]
denota "duality-theory" ["Module.Dual", "Opposite"]
denota "eigen-theory" ["Module.End", "Module.End.HasEigenvalue"]
denota "elementary-number-theory" ["Int", "Nat", "Nat.Prime"]
denota "ergodic-theory" ["MeasureTheory.MeasurePreserving", "Ergodic"]
denota "euclidean-geometry" ["EuclideanSpace", "AffineIsometry"]
denota "exact-sequences" ["CategoryTheory.ShortComplex.Exact"]
denota "exponential-logarithm" ["Real.exp", "Real.log", "Real.rpow"]
denota "extremal-graphs" ["SimpleGraph.IsExtremal", "SimpleGraph.extremalNumber"]
denota "field-extensions" ["Algebra", "IntermediateField"]
denota "field-theory" ["Field"]
denota "finite-automata" ["DFA", "Language.IsRegular"]
denota "finite-fields" ["GaloisField", "Field", "Fintype"]
denota "finite-sets" ["Finset", "Fintype", "Finset.card", "FintypeCat"]
denota "finite-sums" ["Finset.sum", "Finset.prod"]
denota "flows" ["Flow"]
denota "fol-metatheory" ["FirstOrder.Language", "FirstOrder.Language.Theory", "FirstOrder.Language.LHom"]
denota "formal-languages" ["Language"]
denota "free-groups" ["FreeGroup"]
denota "functional-analysis" ["ContinuousLinearMap"]
denota "functors" ["CategoryTheory.Functor", "CategoryTheory.NatTrans"]
denota "fundamental-group" ["FundamentalGroup", "FundamentalGroupoid"]
denota "galois-theory" ["IsGalois", "IntermediateField"]
denota "generating-functions" ["PowerSeries"]
denota "graded-objects" ["CategoryTheory.GradedObject"]
denota "graph-coloring" ["SimpleGraph.Coloring"]
denota "graph-theory" ["SimpleGraph"]
denota "group-actions" ["MulAction", "Action"]
denota "group-homomorphisms" ["MonoidHom"]
denota "group-theory" ["Group", "Subgroup", "MonoidHom", "GrpCat"]
denota "harmonic-analysis" ["PontryaginDual"]
denota "hereditarily-finite-sets" ["Lists"]
denota "higher-category-theory" ["CategoryTheory.Bicategory", "SSet.Quasicategory"]
denota "hilbert-spaces" ["InnerProductSpace", "CompleteSpace", "ContinuousLinearMap.adjoint"]
denota "holder-continuity" ["HolderWith", "HolderOnWith"]
denota "holomorphic-functions" ["AnalyticOnNhd"]
denota "homogeneous-ideals" ["HomogeneousIdeal", "Ideal.IsHomogeneous"]
denota "homogeneous-localization" ["HomogeneousLocalization"]
denota "homological-algebra" ["HomologicalComplex", "DerivedCategory"]
denota "homological-algebra-cat" ["CategoryTheory.Abelian"]
denota "ideal-class-group" ["ClassGroup"]
denota "ideals-quotient-rings" ["Ideal"]
denota "infinite-places" ["NumberField.InfinitePlace"]
denota "inner-product-spaces" ["InnerProductSpace"]
denota "intervals" ["Set.Icc", "Set.Ioo", "Set.Ico", "Set.Ioc"]
denota "kan-extensions" ["CategoryTheory.Functor.IsLeftKanExtension"]
denota "large-cardinals" ["Cardinal.IsInaccessible"]
denota "lebesgue-integration" ["MeasureTheory.integral"]
denota "left-invariant-derivations" ["LeftInvariantDerivation"]
denota "lie-algebra-morphisms" ["LieHom", "LieModuleHom"]
denota "lie-algebras" ["LieAlgebra"]
denota "lie-groups" ["LieGroup"]
denota "limits" ["CategoryTheory.Limits.Cone", "CategoryTheory.Limits.HasLimits"]
denota "linear-algebra" ["Module", "LinearMap", "Matrix", "ModuleCat", "FGModuleCat"]
denota "localization" ["IsLocalization"]
denota "markov-chains" ["ProbabilityTheory.Kernel", "PMF"]
denota "martingale-theory" ["MeasureTheory.Martingale", "MeasureTheory.Filtration"]
denota "matchings" ["SimpleGraph.Subgraph.IsMatching"]
denota "measure-theory" ["MeasurableSpace", "MeasureTheory.Measure", "MeasureTheory.Integrable", "MeasCat", "MeasCat.Giry", "CategoryTheory.Kleisli"]
denota "metric-spaces" ["MetricSpace"]
denota "model-theory" ["FirstOrder.Language.Structure", "FirstOrder.Language.ElementaryEmbedding"]
denota "modular-forms" ["ModularForm"]
denota "module-theory" ["ModuleCat"]
denota "monads" ["CategoryTheory.Monad", "CategoryTheory.Kleisli"]
denota "monoidal-categories" ["CategoryTheory.MonoidalCategory", "CategoryTheory.BraidedCategory", "CategoryTheory.MonObj"]
denota "monoids" ["Monoid", "CommMonoid", "MonCat"]
denota "nat-trans" ["CategoryTheory.NatTrans"]
denota "noetherian-rings" ["IsNoetherianRing"]
denota "number-fields" ["NumberField"]
denota "operator-theory" ["CStarAlgebra", "ContinuousLinearMap"]
denota "ordered-rings" ["IsStrictOrderedRing", "IsOrderedRing"]
denota "ordinals" ["Ordinal"]
denota "p-adic-valuations" ["Valuation", "Padic", "PadicInt"]
denota "partial-orders" ["PartialOrder", "LinearOrder", "PartOrd"]
denota "partial-recursive-functions" ["Partrec", "Computable"]
denota "partitions" ["Nat.Partition", "YoungDiagram"]
denota "point-set-topology" ["TopologicalSpace", "IsOpen", "Continuous", "TopCat"]
denota "polynomial-rings" ["Polynomial", "MvPolynomial"]
denota "primitive-recursive-functions" ["Primrec"]
denota "probability-theory" ["ProbabilityTheory.Kernel", "ProbabilityTheory.IsMarkovKernel"]
denota "projective-geometry" ["Projectivization"]
denota "projective-injective-modules" ["Module.Projective", "Module.Injective", "CategoryTheory.Injective"]
denota "projective-spectrum" ["ProjectiveSpectrum"]
denota "projective-varieties" ["AlgebraicGeometry.Proj"]
denota "quotient-groups" ["QuotientGroup.mk'"]
denota "random-variables" ["Measurable", "MeasureTheory.AEEqFun", "ProbabilityTheory.Kernel"]
denota "real-analysis" ["Real", "Irrational", "Rat"]
denota "representation-theory" ["Rep", "FDRep", "Representation"]
denota "riemann-integration" ["BoxIntegral.integral", "intervalIntegral"]
denota "riemann-zeta" ["riemannZeta", "LSeries"]
denota "riemannian-geometry" ["IsRiemannianManifold", "Bundle.RiemannianMetric"]
denota "ring-theory" ["Ring", "Ideal", "RingHom", "RingCat"]
denota "rotation-number" ["CircleDeg1Lift", "CircleDeg1Lift.translationNumber"]
denota "schemes" ["AlgebraicGeometry.Scheme"]
denota "semilinear-sets" ["IsSemilinearSet", "IsLinearSet"]
denota "separation-axioms" ["T0Space", "T2Space"]
denota "sequences-series" ["Filter.Tendsto", "Filter.atTop", "CauchySeq", "HasSum"]
denota "sets" ["Set", "Set.image", "Set.preimage"]
denota "sheafed-space-complexes" ["AlgebraicGeometry.SheafedSpace"]
denota "similarity-transformations" ["Similar"]
denota "simplex-category" ["SimplexCategory"]
denota "slash-invariant-forms" ["SlashInvariantForm"]
denota "smooth-manifolds" ["IsManifold"]
denota "solvable-groups" ["IsSolvable"]
denota "spectral-theory" ["spectrum", "ContinuousFunctionalCalculus"]
denota "splitting-fields" ["Polynomial.SplittingField", "Polynomial.IsSplittingField"]
denota "stochastic-processes" ["MeasureTheory.Filtration", "MeasureTheory.Adapted"]
denota "subgroups-cosets" ["Subgroup"]
denota "sylow-theory" ["Sylow", "Sylow.mulAction"]
denota "tensor-products" ["TensorProduct"]
denota "topos-theory" ["CategoryTheory.Classifier", "CategoryTheory.Sheaf"]
denota "triangle-geometry" ["Affine.Triangle"]
denota "trigonometric-functions" ["Real.sin", "Real.cos", "Real.tan"]
denota "turing-degrees" ["TuringDegree"]
denota "turing-machines" ["Turing.TM0.Machine"]
denota "ultraproducts" ["Filter.Germ"]
denota "unique-factorization" ["UniqueFactorizationMonoid"]
denota "unit-circle" ["Circle"]
denota "upper-half-plane" ["UpperHalfPlane"]
denota "zfc-classes" ["Class"]
denota "zfc-sets" ["ZFSet"]
denota_area "area-algebra" ["Mathlib.Algebra"]
denota_area "area-algebraicgeometry" ["Mathlib.AlgebraicGeometry"]
denota_area "area-algebraictopology" ["Mathlib.AlgebraicTopology"]
denota_area "area-analysis" ["Mathlib.Analysis", "Mathlib.Data.ENNReal", "Mathlib.Data.EReal", "Mathlib.Data.NNReal", "Mathlib.Data.Real", "Mathlib.Data.Seq"]
denota_area "area-categorytheory" ["Mathlib.CategoryTheory"]
denota_area "area-combinatorics" ["Mathlib.Combinatorics", "Mathlib.Data.Finset", "Mathlib.Data.List", "Mathlib.Data.Multiset", "Mathlib.Data.Sym"]
denota_area "area-computability" ["Mathlib.Computability"]
denota_area "area-dynamics" ["Mathlib.Dynamics"]
denota_area "area-fieldtheory" ["Mathlib.FieldTheory"]
denota_area "area-geometry" ["Mathlib.Geometry"]
denota_area "area-grouptheory" ["Mathlib.GroupTheory"]
denota_area "area-linearalgebra" ["Mathlib.LinearAlgebra", "Mathlib.Data.DFinsupp", "Mathlib.Data.Finsupp", "Mathlib.Data.Matrix"]
denota_area "area-measuretheory" ["Mathlib.MeasureTheory"]
denota_area "area-modeltheory" ["Mathlib.ModelTheory"]
denota_area "area-numbertheory" ["Mathlib.NumberTheory", "Mathlib.Data.ENat", "Mathlib.Data.Int", "Mathlib.Data.Nat", "Mathlib.Data.Num", "Mathlib.Data.PNat", "Mathlib.Data.Rat"]
denota_area "area-ordertheory" ["Mathlib.Order"]
denota_area "area-probability" ["Mathlib.Probability"]
denota_area "area-representationtheory" ["Mathlib.RepresentationTheory"]
denota_area "area-ringtheory" ["Mathlib.RingTheory"]
denota_area "area-settheory" ["Mathlib.SetTheory", "Mathlib.Data.Fin", "Mathlib.Data.Set", "Mathlib.Data.Sum"]
denota_area "area-topology" ["Mathlib.Topology"]

afirma "algebraic-geometry" "affine-varieties"
afirma "cardinals" "large-cardinals"
afirma "cat-basics" "functors"
afirma "cat-basics" "monoidal-categories"
afirma "commutative-algebra" "algebraic-geometry"
afirma "commutative-algebra" "different-ideal"
afirma "commutative-algebra" "homogeneous-ideals"
afirma "commutative-algebra" "homogeneous-localization"
afirma "derivations" "left-invariant-derivations"
afirma "differential-geometry" "lie-groups"
afirma "field-extensions" "galois-theory"
afirma "field-extensions" "splitting-fields"
afirma "field-theory" "algebraic-number-theory"
afirma "field-theory" "field-extensions"
afirma "finite-sets" "finite-sums"
afirma "finite-sums" "sequences-series"
afirma "fol-metatheory" "model-theory"
afirma "functional-analysis" "hilbert-spaces"
afirma "functors" "adjunctions"
afirma "functors" "limits"
afirma "graph-theory" "graph-coloring"
afirma "group-actions" "representation-theory"
afirma "group-actions" "sylow-theory"
afirma "group-homomorphisms" "quotient-groups"
afirma "group-theory" "abelian-groups"
afirma "group-theory" "group-actions"
afirma "group-theory" "representation-theory"
afirma "group-theory" "ring-theory"
afirma "homological-algebra-cat" "homological-algebra"
afirma "lie-algebras" "lie-algebra-morphisms"
afirma "linear-algebra" "bases-and-dimension"
afirma "linear-algebra" "bilinear-forms"
afirma "linear-algebra" "eigen-theory"
afirma "linear-algebra" "inner-product-spaces"
afirma "measure-theory" "conditional-expectation"
afirma "measure-theory" "ergodic-theory"
afirma "measure-theory" "lebesgue-integration"
afirma "module-theory" "representation-theory"
afirma "monoids" "finite-sums"
afirma "monoids" "group-theory"
afirma "partial-orders" "ordered-rings"
afirma "point-set-topology" "algebraic-topology"
afirma "point-set-topology" "compactness"
afirma "point-set-topology" "connectedness"
afirma "point-set-topology" "descriptive-set-theory"
afirma "point-set-topology" "differential-geometry"
afirma "point-set-topology" "differential-topology"
afirma "point-set-topology" "functional-analysis"
afirma "point-set-topology" "separation-axioms"
afirma "real-analysis" "exponential-logarithm"
afirma "real-analysis" "metric-spaces"
afirma "real-analysis" "trigonometric-functions"
afirma "representation-theory" "character-theory"
afirma "ring-theory" "commutative-algebra"
afirma "ring-theory" "field-theory"
afirma "ring-theory" "module-theory"
afirma "ring-theory" "p-adic-valuations"
afirma "schemes" "projective-varieties"
afirma "sheafed-space-complexes" "arithmetic-geometry"
afirma "slash-invariant-forms" "modular-forms"

pertenece "area-algebra" "abelian-groups"
pertenece "area-algebra" "character-modules"
pertenece "area-algebra" "commutative-algebra"
pertenece "area-algebra" "derived-category"
pertenece "area-algebra" "divisibility-gcd"
pertenece "area-algebra" "eigen-theory"
pertenece "area-algebra" "exact-sequences"
pertenece "area-algebra" "field-theory"
pertenece "area-algebra" "finite-fields"
pertenece "area-algebra" "finite-sums"
pertenece "area-algebra" "group-actions"
pertenece "area-algebra" "group-homomorphisms"
pertenece "area-algebra" "group-theory"
pertenece "area-algebra" "homological-algebra"
pertenece "area-algebra" "lie-algebra-morphisms"
pertenece "area-algebra" "lie-algebras"
pertenece "area-algebra" "linear-algebra"
pertenece "area-algebra" "module-theory"
pertenece "area-algebra" "monoids"
pertenece "area-algebra" "ordered-rings"
pertenece "area-algebra" "polynomial-rings"
pertenece "area-algebra" "projective-injective-modules"
pertenece "area-algebra" "ring-theory"
pertenece "area-algebra" "spectral-theory"
pertenece "area-algebra" "subgroups-cosets"
pertenece "area-algebraicgeometry" "affine-varieties"
pertenece "area-algebraicgeometry" "algebraic-geometry"
pertenece "area-algebraicgeometry" "arithmetic-geometry"
pertenece "area-algebraicgeometry" "projective-spectrum"
pertenece "area-algebraicgeometry" "projective-varieties"
pertenece "area-algebraicgeometry" "schemes"
pertenece "area-algebraictopology" "algebraic-topology"
pertenece "area-algebraictopology" "fundamental-group"
pertenece "area-algebraictopology" "higher-category-theory"
pertenece "area-algebraictopology" "simplex-category"
pertenece "area-analysis" "banach-spaces"
pertenece "area-analysis" "complex-analysis"
pertenece "area-analysis" "conformal-maps"
pertenece "area-analysis" "convexity"
pertenece "area-analysis" "differentiation"
pertenece "area-analysis" "euclidean-geometry"
pertenece "area-analysis" "exponential-logarithm"
pertenece "area-analysis" "hilbert-spaces"
pertenece "area-analysis" "holomorphic-functions"
pertenece "area-analysis" "inner-product-spaces"
pertenece "area-analysis" "operator-theory"
pertenece "area-analysis" "real-analysis"
pertenece "area-analysis" "riemann-integration"
pertenece "area-analysis" "unit-circle"
pertenece "area-analysis" "upper-half-plane"
pertenece "area-categorytheory" "abelian-categories"
pertenece "area-categorytheory" "adjunctions"
pertenece "area-categorytheory" "functors"
pertenece "area-categorytheory" "graded-objects"
pertenece "area-categorytheory" "homological-algebra-cat"
pertenece "area-categorytheory" "kan-extensions"
pertenece "area-categorytheory" "limits"
pertenece "area-categorytheory" "monads"
pertenece "area-categorytheory" "monoidal-categories"
pertenece "area-categorytheory" "nat-trans"
pertenece "area-categorytheory" "topos-theory"
pertenece "area-combinatorics" "extremal-graphs"
pertenece "area-combinatorics" "finite-sets"
pertenece "area-combinatorics" "graph-coloring"
pertenece "area-combinatorics" "graph-theory"
pertenece "area-combinatorics" "matchings"
pertenece "area-combinatorics" "partitions"
pertenece "area-computability" "finite-automata"
pertenece "area-computability" "formal-languages"
pertenece "area-computability" "partial-recursive-functions"
pertenece "area-computability" "primitive-recursive-functions"
pertenece "area-computability" "turing-degrees"
pertenece "area-computability" "turing-machines"
pertenece "area-dynamics" "ergodic-theory"
pertenece "area-dynamics" "flows"
pertenece "area-dynamics" "rotation-number"
pertenece "area-fieldtheory" "field-extensions"
pertenece "area-fieldtheory" "galois-theory"
pertenece "area-fieldtheory" "splitting-fields"
pertenece "area-geometry" "complex-geometry"
pertenece "area-geometry" "differential-geometry"
pertenece "area-geometry" "differential-topology"
pertenece "area-geometry" "left-invariant-derivations"
pertenece "area-geometry" "lie-groups"
pertenece "area-geometry" "riemannian-geometry"
pertenece "area-geometry" "sheafed-space-complexes"
pertenece "area-geometry" "smooth-manifolds"
pertenece "area-grouptheory" "free-groups"
pertenece "area-grouptheory" "quotient-groups"
pertenece "area-grouptheory" "solvable-groups"
pertenece "area-grouptheory" "sylow-theory"
pertenece "area-linearalgebra" "bases-and-dimension"
pertenece "area-linearalgebra" "bilinear-forms"
pertenece "area-linearalgebra" "collinearity-coplanarity"
pertenece "area-linearalgebra" "duality-theory"
pertenece "area-linearalgebra" "projective-geometry"
pertenece "area-linearalgebra" "tensor-products"
pertenece "area-linearalgebra" "triangle-geometry"
pertenece "area-measuretheory" "conditional-expectation"
pertenece "area-measuretheory" "descriptive-set-theory"
pertenece "area-measuretheory" "lebesgue-integration"
pertenece "area-measuretheory" "measure-theory"
pertenece "area-measuretheory" "random-variables"
pertenece "area-modeltheory" "fol-metatheory"
pertenece "area-modeltheory" "model-theory"
pertenece "area-modeltheory" "semilinear-sets"
pertenece "area-numbertheory" "algebraic-number-theory"
pertenece "area-numbertheory" "elementary-number-theory"
pertenece "area-numbertheory" "infinite-places"
pertenece "area-numbertheory" "modular-forms"
pertenece "area-numbertheory" "number-fields"
pertenece "area-numbertheory" "p-adic-valuations"
pertenece "area-numbertheory" "riemann-zeta"
pertenece "area-numbertheory" "slash-invariant-forms"
pertenece "area-ordertheory" "intervals"
pertenece "area-ordertheory" "partial-orders"
pertenece "area-ordertheory" "sequences-series"
pertenece "area-ordertheory" "ultraproducts"
pertenece "area-probability" "markov-chains"
pertenece "area-probability" "martingale-theory"
pertenece "area-probability" "probability-theory"
pertenece "area-probability" "stochastic-processes"
pertenece "area-representationtheory" "character-theory"
pertenece "area-representationtheory" "representation-theory"
pertenece "area-ringtheory" "derivations"
pertenece "area-ringtheory" "different-ideal"
pertenece "area-ringtheory" "generating-functions"
pertenece "area-ringtheory" "homogeneous-ideals"
pertenece "area-ringtheory" "homogeneous-localization"
pertenece "area-ringtheory" "ideal-class-group"
pertenece "area-ringtheory" "ideals-quotient-rings"
pertenece "area-ringtheory" "localization"
pertenece "area-ringtheory" "noetherian-rings"
pertenece "area-ringtheory" "unique-factorization"
pertenece "area-settheory" "cardinals"
pertenece "area-settheory" "hereditarily-finite-sets"
pertenece "area-settheory" "large-cardinals"
pertenece "area-settheory" "ordinals"
pertenece "area-settheory" "sets"
pertenece "area-settheory" "zfc-classes"
pertenece "area-settheory" "zfc-sets"
pertenece "area-topology" "compactness"
pertenece "area-topology" "congruence-transformations"
pertenece "area-topology" "connectedness"
pertenece "area-topology" "covering-spaces"
pertenece "area-topology" "differential-forms"
pertenece "area-topology" "functional-analysis"
pertenece "area-topology" "harmonic-analysis"
pertenece "area-topology" "holder-continuity"
pertenece "area-topology" "metric-spaces"
pertenece "area-topology" "point-set-topology"
pertenece "area-topology" "separation-axioms"
pertenece "area-topology" "similarity-transformations"
