import Mathlib
import MetamathProver.Verdad.Relaciones

/-!
# Certificados de verdad del grafo de conceptos

GENERADO por `scripts/verdad_en_lean.py`: no se edita a mano.

Grafo 367 nodos / 1687 morfismos (huella 10e5efafaddfd4f4), Mathlib 401ee04251820d5c3604d9fb076a31c70690eb55, 2026-10-29.

Cada `afirma "a" "b"` es una dependencia del modelo que Lean dio por
verdadera: alguna constante que denota a `b` extiende o usa a alguna que
denota a `a`. Cada `afirma_grano` es una dependencia verdadera A OTRO
GRANO: alguna constante de `b` necesita una estructura que está a un
escalón de `extends` de una de `a` (la relación pasó su propia puerta;
es una verdad más débil y va con su nombre). Cada `pertenece` es una
arista de un área a un concepto que Lean dio por verdadera: el concepto
se declara en un módulo del área. Lean las vuelve a decidir en cada
compilación; si una deja de ser verdad, la compilación falla con su
nombre.
-/

denota "abelian-categories" ["CategoryTheory.Abelian"]
denota "abelian-groups" ["CommGroup", "AddCommGroup", "AddCommGrpCat"]
denota "adjunctions" ["CategoryTheory.Adjunction"]
denota "affine-varieties" ["AlgebraicGeometry.AffineScheme"]
denota "algebraic-geometry" ["AlgebraicGeometry.Scheme"]
denota "algebraic-number-theory" ["NumberField", "FunctionField", "NumberField.RingOfIntegers"]
denota "algebraic-topology" ["FundamentalGroupoid", "Path.Homotopy", "TopCat", "Topology.RelCWComplex", "TopCat.CWComplex", "Topology.CWComplex"]
denota "arithmetic-geometry" ["AlgebraicGeometry.Scheme", "AlgebraicGeometry.IsSeparated", "AlgebraicGeometry.LocallyOfFiniteType"]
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
denota "complex-analysis" ["Complex", "AnalyticOnNhd", "DifferentiableOn"]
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
denota "division-rings" ["DivisionRing", "DivisionSemiring"]
denota "duality-theory" ["Module.Dual", "Opposite"]
denota "eigen-theory" ["Module.End", "Module.End.HasEigenvalue"]
denota "elementary-number-theory" ["Int", "Nat", "Nat.Prime"]
denota "ergodic-theory" ["MeasureTheory.MeasurePreserving", "Ergodic"]
denota "euclidean-geometry" ["EuclideanSpace", "AffineIsometry"]
denota "exact-sequences" ["CategoryTheory.ShortComplex.Exact"]
denota "exponential-logarithm" ["Real.exp", "Real.log", "Real.rpow"]
denota "extremal-graphs" ["SimpleGraph.IsExtremal", "SimpleGraph.extremalNumber"]
denota "field-extensions" ["Algebra", "IntermediateField"]
denota "field-theory" ["Field", "Semifield"]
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
denota "group-theory" ["Group", "orderOf", "IsCyclic", "Subgroup", "MonoidHom", "GrpCat", "DivInvMonoid", "SubNegMonoid", "InvolutiveInv", "InvolutiveNeg", "InvOneClass", "NegZeroClass", "DivInvOneMonoid", "SubNegZeroMonoid", "DivisionMonoid", "SubtractionMonoid", "DivisionCommMonoid", "SubtractionCommMonoid", "AddGroup"]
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
denota "ideals-quotient-rings" ["Ideal", "Ideal.Quotient.mk"]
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
denota "limits-continuity" ["ContinuousAt"]
denota "linear-algebra" ["Submodule", "Module", "LinearMap", "Matrix", "ModuleCat", "FGModuleCat"]
denota "localization" ["IsLocalization"]
denota "markov-chains" ["ProbabilityTheory.Kernel", "PMF"]
denota "martingale-theory" ["MeasureTheory.Martingale", "MeasureTheory.Filtration"]
denota "matchings" ["SimpleGraph.Subgraph.IsMatching"]
denota "measure-theory" ["MeasurableSpace", "MeasureTheory.Measure", "MeasureTheory.Integrable", "MeasCat", "MeasCat.Giry", "CategoryTheory.Kleisli"]
denota "metric-spaces" ["MetricSpace"]
denota "model-theory" ["FirstOrder.Language.Structure", "FirstOrder.Language.ElementaryEmbedding"]
denota "modular-arithmetic" ["ZMod", "ZMod.castHom"]
denota "modular-forms" ["ModularForm"]
denota "module-theory" ["ModuleCat"]
denota "monads" ["CategoryTheory.Monad", "CategoryTheory.Kleisli"]
denota "monoidal-categories" ["CategoryTheory.MonoidalCategory", "CategoryTheory.BraidedCategory", "CategoryTheory.MonObj"]
denota "monoids" ["Monoid", "CommMonoid", "MonCat", "AddMonoid", "AddCommMonoid", "LeftCancelMonoid", "RightCancelMonoid", "CancelMonoid", "CancelCommMonoid", "AddLeftCancelMonoid", "AddRightCancelMonoid", "AddCancelMonoid", "AddCancelCommMonoid"]
denota "monoids-with-zero" ["MonoidWithZero", "GroupWithZero", "MulZeroClass", "SemigroupWithZero", "MulZeroOneClass", "CommMonoidWithZero", "CommGroupWithZero", "MonoidWithZeroHom", "GrpWithZero"]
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
denota "quadratic-residues" ["legendreSym", "jacobiSym"]
denota "quotient-groups" ["QuotientGroup.mk'"]
denota "random-variables" ["Measurable", "MeasureTheory.AEEqFun", "ProbabilityTheory.Kernel"]
denota "real-analysis" ["Real", "Irrational", "Rat"]
denota "representation-theory" ["Rep", "FDRep", "Representation"]
denota "riemann-integration" ["BoxIntegral.integral", "intervalIntegral"]
denota "riemann-zeta" ["riemannZeta", "LSeries"]
denota "riemannian-geometry" ["IsRiemannianManifold", "Bundle.RiemannianMetric"]
denota "ring-theory" ["Ring", "Ideal", "RingHom", "RingCat", "NonUnitalNonAssocRing", "NonUnitalRing", "NonAssocRing", "NonUnitalCommRing", "NonUnitalNonAssocCommRing", "NonAssocCommRing"]
denota "rotation-number" ["CircleDeg1Lift", "CircleDeg1Lift.translationNumber"]
denota "schemes" ["AlgebraicGeometry.Scheme"]
denota "semigroups" ["Semigroup", "CommSemigroup", "Semigrp", "AddSemigroup", "AddCommSemigroup", "CommMagma", "AddCommMagma", "LeftCancelSemigroup", "RightCancelSemigroup", "AddLeftCancelSemigroup", "AddRightCancelSemigroup", "MulOne", "AddZero", "MulOneClass", "AddZeroClass", "MulHom", "MagmaCat"]
denota "semilinear-sets" ["IsSemilinearSet", "IsLinearSet"]
denota "semirings" ["Semiring", "CommSemiring", "SemiRingCat", "Distrib", "NonUnitalNonAssocSemiring", "NonUnitalSemiring", "NonAssocSemiring", "NonUnitalNonAssocCommSemiring", "NonUnitalCommSemiring", "NonAssocCommSemiring", "CommSemiRingCat"]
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
denota "subgroups-cosets" ["Subgroup", "QuotientGroup.mk"]
denota "sylow-theory" ["Sylow", "Sylow.mulAction"]
denota "tensor-products" ["TensorProduct"]
denota "topos-theory" ["CategoryTheory.Classifier", "CategoryTheory.Sheaf"]
denota "triangle-geometry" ["Affine.Triangle", "EuclideanGeometry.angle"]
denota "trigonometric-functions" ["Real.sin", "Real.cos", "Real.tan"]
denota "turing-degrees" ["TuringDegree"]
denota "turing-machines" ["Turing.TM0.Machine"]
denota "ultraproducts" ["Filter.Germ"]
denota "unique-factorization" ["UniqueFactorizationMonoid"]
denota "unit-circle" ["Circle"]
denota "universal-properties" ["CategoryTheory.Limits.IsInitial", "CategoryTheory.Limits.IsTerminal", "CategoryTheory.Limits.IsLimit", "CategoryTheory.Limits.IsColimit", "CategoryTheory.Functor.IsRepresentable"]
denota "upper-half-plane" ["UpperHalfPlane"]
denota "yoneda-lemma" ["CategoryTheory.yoneda", "CategoryTheory.yonedaEquiv"]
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
denota_area "area-logic" ["Mathlib.Logic"]
denota_area "area-measuretheory" ["Mathlib.MeasureTheory"]
denota_area "area-modeltheory" ["Mathlib.ModelTheory"]
denota_area "area-numbertheory" ["Mathlib.NumberTheory", "Mathlib.Data.ENat", "Mathlib.Data.Int", "Mathlib.Data.Nat", "Mathlib.Data.Num", "Mathlib.Data.PNat", "Mathlib.Data.Rat"]
denota_area "area-ordertheory" ["Mathlib.Order"]
denota_area "area-probability" ["Mathlib.Probability"]
denota_area "area-representationtheory" ["Mathlib.RepresentationTheory"]
denota_area "area-ringtheory" ["Mathlib.RingTheory"]
denota_area "area-settheory" ["Mathlib.SetTheory", "Mathlib.Data.Fin", "Mathlib.Data.Set", "Mathlib.Data.Sum"]
denota_area "area-topology" ["Mathlib.Topology"]
denota_area "mathlib-algebra-bigoperators" ["Mathlib.Algebra.BigOperators"]
denota_area "mathlib-algebra-category" ["Mathlib.Algebra.Category"]
denota_area "mathlib-algebra-charp" ["Mathlib.Algebra.CharP"]
denota_area "mathlib-algebra-directsum" ["Mathlib.Algebra.DirectSum"]
denota_area "mathlib-algebra-lie" ["Mathlib.Algebra.Lie"]
denota_area "mathlib-algebra-monoidalgebra" ["Mathlib.Algebra.MonoidAlgebra"]
denota_area "mathlib-algebra-mvpolynomial" ["Mathlib.Algebra.MvPolynomial"]
denota_area "mathlib-algebra-order" ["Mathlib.Algebra.Order"]
denota_area "mathlib-algebra-polynomial" ["Mathlib.Algebra.Polynomial"]
denota_area "mathlib-algebra-quaternion" ["Mathlib.Algebra.Quaternion"]
denota_area "mathlib-algebra-star" ["Mathlib.Algebra.Star"]
denota_area "mathlib-algebraicgeometry-ellipticcurve" ["Mathlib.AlgebraicGeometry.EllipticCurve"]
denota_area "mathlib-algebraicgeometry-morphisms" ["Mathlib.AlgebraicGeometry.Morphisms"]
denota_area "mathlib-algebraictopology-simplicialset" ["Mathlib.AlgebraicTopology.SimplicialSet"]
denota_area "mathlib-analysis-asymptotics" ["Mathlib.Analysis.Asymptotics"]
denota_area "mathlib-analysis-boxintegral" ["Mathlib.Analysis.BoxIntegral"]
denota_area "mathlib-analysis-complex" ["Mathlib.Analysis.Complex"]
denota_area "mathlib-analysis-convex" ["Mathlib.Analysis.Convex"]
denota_area "mathlib-analysis-distribution" ["Mathlib.Analysis.Distribution"]
denota_area "mathlib-analysis-fourier" ["Mathlib.Analysis.Fourier"]
denota_area "mathlib-analysis-locallyconvex" ["Mathlib.Analysis.LocallyConvex"]
denota_area "mathlib-analysis-meromorphic" ["Mathlib.Analysis.Meromorphic"]
denota_area "mathlib-analysis-rclike" ["Mathlib.Analysis.RCLike"]
denota_area "mathlib-analysis-real" ["Mathlib.Analysis.Real"]
denota_area "mathlib-analysis-specialfunctions" ["Mathlib.Analysis.SpecialFunctions"]
denota_area "mathlib-categorytheory-adjunction" ["Mathlib.CategoryTheory.Adjunction"]
denota_area "mathlib-categorytheory-comma" ["Mathlib.CategoryTheory.Comma"]
denota_area "mathlib-categorytheory-limits" ["Mathlib.CategoryTheory.Limits"]
denota_area "mathlib-categorytheory-localization" ["Mathlib.CategoryTheory.Localization"]
denota_area "mathlib-categorytheory-monoidal" ["Mathlib.CategoryTheory.Monoidal"]
denota_area "mathlib-categorytheory-morphismproperty" ["Mathlib.CategoryTheory.MorphismProperty"]
denota_area "mathlib-categorytheory-objectproperty" ["Mathlib.CategoryTheory.ObjectProperty"]
denota_area "mathlib-categorytheory-shift" ["Mathlib.CategoryTheory.Shift"]
denota_area "mathlib-categorytheory-subobject" ["Mathlib.CategoryTheory.Subobject"]
denota_area "mathlib-categorytheory-triangulated" ["Mathlib.CategoryTheory.Triangulated"]
denota_area "mathlib-combinatorics-additive" ["Mathlib.Combinatorics.Additive"]
denota_area "mathlib-combinatorics-matroid" ["Mathlib.Combinatorics.Matroid"]
denota_area "mathlib-combinatorics-setfamily" ["Mathlib.Combinatorics.SetFamily"]
denota_area "mathlib-data-dfinsupp" ["Mathlib.Data.DFinsupp"]
denota_area "mathlib-data-enat" ["Mathlib.Data.ENat"]
denota_area "mathlib-data-ennreal" ["Mathlib.Data.ENNReal"]
denota_area "mathlib-data-ereal" ["Mathlib.Data.EReal"]
denota_area "mathlib-data-fin" ["Mathlib.Data.Fin"]
denota_area "mathlib-data-finset" ["Mathlib.Data.Finset"]
denota_area "mathlib-data-finsupp" ["Mathlib.Data.Finsupp"]
denota_area "mathlib-data-int" ["Mathlib.Data.Int"]
denota_area "mathlib-data-list" ["Mathlib.Data.List"]
denota_area "mathlib-data-matrix" ["Mathlib.Data.Matrix"]
denota_area "mathlib-data-multiset" ["Mathlib.Data.Multiset"]
denota_area "mathlib-data-nat" ["Mathlib.Data.Nat"]
denota_area "mathlib-data-nnreal" ["Mathlib.Data.NNReal"]
denota_area "mathlib-data-num" ["Mathlib.Data.Num"]
denota_area "mathlib-data-pnat" ["Mathlib.Data.PNat"]
denota_area "mathlib-data-rat" ["Mathlib.Data.Rat"]
denota_area "mathlib-data-real" ["Mathlib.Data.Real"]
denota_area "mathlib-data-seq" ["Mathlib.Data.Seq"]
denota_area "mathlib-data-set" ["Mathlib.Data.Set"]
denota_area "mathlib-data-sum" ["Mathlib.Data.Sum"]
denota_area "mathlib-data-sym" ["Mathlib.Data.Sym"]
denota_area "mathlib-fieldtheory-ratfunc" ["Mathlib.FieldTheory.RatFunc"]
denota_area "mathlib-geometry-euclidean" ["Mathlib.Geometry.Euclidean"]
denota_area "mathlib-geometry-ringedspace" ["Mathlib.Geometry.RingedSpace"]
denota_area "mathlib-grouptheory-groupaction" ["Mathlib.GroupTheory.GroupAction"]
denota_area "mathlib-grouptheory-perm" ["Mathlib.GroupTheory.Perm"]
denota_area "mathlib-grouptheory-specificgroups" ["Mathlib.GroupTheory.SpecificGroups"]
denota_area "mathlib-linearalgebra-basis" ["Mathlib.LinearAlgebra.Basis"]
denota_area "mathlib-linearalgebra-cliffordalgebra" ["Mathlib.LinearAlgebra.CliffordAlgebra"]
denota_area "mathlib-linearalgebra-dimension" ["Mathlib.LinearAlgebra.Dimension"]
denota_area "mathlib-linearalgebra-dual" ["Mathlib.LinearAlgebra.Dual"]
denota_area "mathlib-linearalgebra-finsupp" ["Mathlib.LinearAlgebra.Finsupp"]
denota_area "mathlib-linearalgebra-linearindependent" ["Mathlib.LinearAlgebra.LinearIndependent"]
denota_area "mathlib-linearalgebra-rootsystem" ["Mathlib.LinearAlgebra.RootSystem"]
denota_area "mathlib-linearalgebra-span" ["Mathlib.LinearAlgebra.Span"]
denota_area "mathlib-linearalgebra-tensorproduct" ["Mathlib.LinearAlgebra.TensorProduct"]
denota_area "mathlib-logic-basic" ["Mathlib.Logic.Basic"]
denota_area "mathlib-logic-equiv" ["Mathlib.Logic.Equiv"]
denota_area "mathlib-logic-function" ["Mathlib.Logic.Function"]
denota_area "mathlib-measuretheory-group" ["Mathlib.MeasureTheory.Group"]
denota_area "mathlib-measuretheory-integral" ["Mathlib.MeasureTheory.Integral"]
denota_area "mathlib-measuretheory-outermeasure" ["Mathlib.MeasureTheory.OuterMeasure"]
denota_area "mathlib-measuretheory-vectormeasure" ["Mathlib.MeasureTheory.VectorMeasure"]
denota_area "mathlib-numbertheory-arithmeticfunction" ["Mathlib.NumberTheory.ArithmeticFunction"]
denota_area "mathlib-numbertheory-lseries" ["Mathlib.NumberTheory.LSeries"]
denota_area "mathlib-numbertheory-modularforms" ["Mathlib.NumberTheory.ModularForms"]
denota_area "mathlib-order-booleanalgebra" ["Mathlib.Order.BooleanAlgebra"]
denota_area "mathlib-order-bounds" ["Mathlib.Order.Bounds"]
denota_area "mathlib-order-category" ["Mathlib.Order.Category"]
denota_area "mathlib-order-completelattice" ["Mathlib.Order.CompleteLattice"]
denota_area "mathlib-order-conditionallycompletelattice" ["Mathlib.Order.ConditionallyCompleteLattice"]
denota_area "mathlib-order-filter" ["Mathlib.Order.Filter"]
denota_area "mathlib-order-heyting" ["Mathlib.Order.Heyting"]
denota_area "mathlib-order-hom" ["Mathlib.Order.Hom"]
denota_area "mathlib-order-interval" ["Mathlib.Order.Interval"]
denota_area "mathlib-order-monotone" ["Mathlib.Order.Monotone"]
denota_area "mathlib-order-succpred" ["Mathlib.Order.SuccPred"]
denota_area "mathlib-order-upperlower" ["Mathlib.Order.UpperLower"]
denota_area "mathlib-probability-distributions" ["Mathlib.Probability.Distributions"]
denota_area "mathlib-probability-independence" ["Mathlib.Probability.Independence"]
denota_area "mathlib-probability-moments" ["Mathlib.Probability.Moments"]
denota_area "mathlib-representationtheory-homological" ["Mathlib.RepresentationTheory.Homological"]
denota_area "mathlib-ringtheory-dedekinddomain" ["Mathlib.RingTheory.DedekindDomain"]
denota_area "mathlib-ringtheory-extension" ["Mathlib.RingTheory.Extension"]
denota_area "mathlib-ringtheory-fractionalideal" ["Mathlib.RingTheory.FractionalIdeal"]
denota_area "mathlib-ringtheory-hahnseries" ["Mathlib.RingTheory.HahnSeries"]
denota_area "mathlib-ringtheory-integralclosure" ["Mathlib.RingTheory.IntegralClosure"]
denota_area "mathlib-ringtheory-localization" ["Mathlib.RingTheory.Localization"]
denota_area "mathlib-ringtheory-mvpolynomial" ["Mathlib.RingTheory.MvPolynomial"]
denota_area "mathlib-ringtheory-mvpowerseries" ["Mathlib.RingTheory.MvPowerSeries"]
denota_area "mathlib-ringtheory-polynomial" ["Mathlib.RingTheory.Polynomial"]
denota_area "mathlib-ringtheory-powerseries" ["Mathlib.RingTheory.PowerSeries"]
denota_area "mathlib-ringtheory-spectrum" ["Mathlib.RingTheory.Spectrum"]
denota_area "mathlib-ringtheory-tensorproduct" ["Mathlib.RingTheory.TensorProduct"]
denota_area "mathlib-ringtheory-wittvector" ["Mathlib.RingTheory.WittVector"]
denota_area "mathlib-settheory-zfc" ["Mathlib.SetTheory.ZFC"]
denota_area "mathlib-topology-category" ["Mathlib.Topology.Category"]
denota_area "mathlib-topology-compactness" ["Mathlib.Topology.Compactness"]
denota_area "mathlib-topology-constructions" ["Mathlib.Topology.Constructions"]
denota_area "mathlib-topology-continuousmap" ["Mathlib.Topology.ContinuousMap"]
denota_area "mathlib-topology-emetricspace" ["Mathlib.Topology.EMetricSpace"]
denota_area "mathlib-topology-instances" ["Mathlib.Topology.Instances"]
denota_area "mathlib-topology-openpartialhomeomorph" ["Mathlib.Topology.OpenPartialHomeomorph"]
denota_area "mathlib-topology-order" ["Mathlib.Topology.Order"]
denota_area "mathlib-topology-semicontinuity" ["Mathlib.Topology.Semicontinuity"]
denota_area "mathlib-topology-sets" ["Mathlib.Topology.Sets"]

afirma "abelian-groups" "ring-theory"
afirma "algebraic-geometry" "affine-varieties"
afirma "algebraic-geometry" "arithmetic-geometry"
afirma "cardinals" "large-cardinals"
afirma "cat-basics" "functors"
afirma "cat-basics" "monoidal-categories"
afirma "commutative-algebra" "algebraic-geometry"
afirma "commutative-algebra" "different-ideal"
afirma "commutative-algebra" "field-theory"
afirma "commutative-algebra" "homogeneous-ideals"
afirma "commutative-algebra" "homogeneous-localization"
afirma "complex-analysis" "upper-half-plane"
afirma "derivations" "left-invariant-derivations"
afirma "differential-geometry" "lie-groups"
afirma "division-rings" "field-theory"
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
afirma "functors" "nat-trans"
afirma "functors" "yoneda-lemma"
afirma "graph-theory" "graph-coloring"
afirma "group-actions" "representation-theory"
afirma "group-actions" "sylow-theory"
afirma "group-homomorphisms" "quotient-groups"
afirma "group-theory" "abelian-groups"
afirma "group-theory" "group-actions"
afirma "group-theory" "representation-theory"
afirma "group-theory" "ring-theory"
afirma "group-theory" "subgroups-cosets"
afirma "homological-algebra-cat" "homological-algebra"
afirma "lie-algebras" "lie-algebra-morphisms"
afirma "limits" "universal-properties"
afirma "linear-algebra" "bases-and-dimension"
afirma "linear-algebra" "bilinear-forms"
afirma "linear-algebra" "eigen-theory"
afirma "linear-algebra" "inner-product-spaces"
afirma "measure-theory" "conditional-expectation"
afirma "measure-theory" "ergodic-theory"
afirma "measure-theory" "lebesgue-integration"
afirma "modular-arithmetic" "quadratic-residues"
afirma "module-theory" "representation-theory"
afirma "monoids" "finite-sums"
afirma "monoids" "group-theory"
afirma "monoids" "monoids-with-zero"
afirma "monoids-with-zero" "division-rings"
afirma "monoids-with-zero" "semirings"
afirma "partial-orders" "ordered-rings"
afirma "point-set-topology" "algebraic-topology"
afirma "point-set-topology" "compactness"
afirma "point-set-topology" "connectedness"
afirma "point-set-topology" "descriptive-set-theory"
afirma "point-set-topology" "differential-geometry"
afirma "point-set-topology" "differential-topology"
afirma "point-set-topology" "functional-analysis"
afirma "point-set-topology" "separation-axioms"
afirma "real-analysis" "complex-analysis"
afirma "real-analysis" "exponential-logarithm"
afirma "real-analysis" "metric-spaces"
afirma "real-analysis" "trigonometric-functions"
afirma "representation-theory" "character-theory"
afirma "ring-theory" "commutative-algebra"
afirma "ring-theory" "division-rings"
afirma "ring-theory" "field-theory"
afirma "ring-theory" "ideals-quotient-rings"
afirma "ring-theory" "module-theory"
afirma "ring-theory" "p-adic-valuations"
afirma "schemes" "projective-varieties"
afirma "semigroups" "monoids"
afirma "semirings" "ring-theory"
afirma "sheafed-space-complexes" "arithmetic-geometry"
afirma "slash-invariant-forms" "modular-forms"

afirma_grano "partial-orders" "intervals"
afirma_grano "ring-theory" "ordered-rings"
afirma_grano "ring-theory" "polynomial-rings"

afirma_teorema "complex-analysis" "holomorphic-functions" "analyticOnNhd_cexp"
afirma_teorema "exact-sequences" "abelian-categories" "CategoryTheory.Functor.IsHomological.exact"
afirma_teorema "exact-sequences" "derived-category" "DerivedCategory.HomologySequence.exact₃"
afirma_teorema "exact-sequences" "homological-algebra" "HomologicalComplex.cycles_left_exact"
afirma_teorema "field-extensions" "number-fields" "NumberField.of_intermediateField"
afirma_teorema "functional-analysis" "banach-spaces" "ContinuousLinearMap.completeSpace"
afirma_teorema "ideals-quotient-rings" "localization" "IsLocalization.of_surjective"
afirma_teorema "ideals-quotient-rings" "noetherian-rings" "IsNoetherianRing.of_prime"
afirma_teorema "ideals-quotient-rings" "unique-factorization" "Ideal.uniqueFactorizationMonoid"
afirma_teorema "limits-continuity" "differentiation" "HasDerivAt.continuousAt"
afirma_teorema "limits-continuity" "riemann-integration" "intervalIntegral.continuousAt_of_dominated_interval"
afirma_teorema "linear-algebra" "convexity" "Submodule.convex"
afirma_teorema "module-theory" "exact-sequences" "ModuleCat.shortComplex_exact"
afirma_teorema "module-theory" "projective-injective-modules" "ModuleCat.ulift_injective_of_injective"
afirma_teorema "ordered-rings" "real-analysis" "Real.instIsOrderedRing"
afirma_teorema "point-set-topology" "ergodic-theory" "MonoidHom.ergodic_of_dense_iUnion_preimage_one"
afirma_teorema "point-set-topology" "holder-continuity" "HolderWith.continuous"
afirma_teorema "point-set-topology" "sheafed-space-complexes" "AlgebraicGeometry.LocallyRingedSpace.HasCoequalizer.imageBasicOpen_image_open"
afirma_teorema "probability-theory" "martingale-theory" "ProbabilityTheory.Kernel.martingale_densityProcess"
afirma_teorema "real-analysis" "differential-geometry" "instIsManifoldIcc"
afirma_teorema "real-analysis" "limits-continuity" "ContinuousAt.pathExtend"
afirma_teorema "real-analysis" "measure-theory" "Real.integrable_sinc"
afirma_teorema "real-analysis" "probability-theory" "ProbabilityTheory.instIsMarkovKernel_toKernel"
afirma_teorema "real-analysis" "sequences-series" "squeeze_zero"
afirma_teorema "similarity-transformations" "congruence-transformations" "Congruent.similar"
afirma_teorema "solvable-groups" "galois-theory" "solvableByRad.isSolvable"

pertenece "area-algebra" "abelian-groups"
pertenece "area-algebra" "character-modules"
pertenece "area-algebra" "commutative-algebra"
pertenece "area-algebra" "derived-category"
pertenece "area-algebra" "divisibility-gcd"
pertenece "area-algebra" "division-rings"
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
pertenece "area-algebra" "monoids-with-zero"
pertenece "area-algebra" "ordered-rings"
pertenece "area-algebra" "polynomial-rings"
pertenece "area-algebra" "projective-injective-modules"
pertenece "area-algebra" "ring-theory"
pertenece "area-algebra" "semigroups"
pertenece "area-algebra" "semirings"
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
pertenece "area-analysis" "trigonometric-functions"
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

afirma_contiene "area-algebra" "mathlib-algebra-bigoperators"
afirma_contiene "area-algebra" "mathlib-algebra-category"
afirma_contiene "area-algebra" "mathlib-algebra-charp"
afirma_contiene "area-algebra" "mathlib-algebra-directsum"
afirma_contiene "area-algebra" "mathlib-algebra-lie"
afirma_contiene "area-algebra" "mathlib-algebra-monoidalgebra"
afirma_contiene "area-algebra" "mathlib-algebra-mvpolynomial"
afirma_contiene "area-algebra" "mathlib-algebra-order"
afirma_contiene "area-algebra" "mathlib-algebra-polynomial"
afirma_contiene "area-algebra" "mathlib-algebra-quaternion"
afirma_contiene "area-algebra" "mathlib-algebra-star"
afirma_contiene "area-algebraicgeometry" "mathlib-algebraicgeometry-ellipticcurve"
afirma_contiene "area-algebraicgeometry" "mathlib-algebraicgeometry-morphisms"
afirma_contiene "area-algebraictopology" "mathlib-algebraictopology-simplicialset"
afirma_contiene "area-analysis" "mathlib-analysis-asymptotics"
afirma_contiene "area-analysis" "mathlib-analysis-boxintegral"
afirma_contiene "area-analysis" "mathlib-analysis-complex"
afirma_contiene "area-analysis" "mathlib-analysis-convex"
afirma_contiene "area-analysis" "mathlib-analysis-distribution"
afirma_contiene "area-analysis" "mathlib-analysis-fourier"
afirma_contiene "area-analysis" "mathlib-analysis-locallyconvex"
afirma_contiene "area-analysis" "mathlib-analysis-meromorphic"
afirma_contiene "area-analysis" "mathlib-analysis-rclike"
afirma_contiene "area-analysis" "mathlib-analysis-real"
afirma_contiene "area-analysis" "mathlib-analysis-specialfunctions"
afirma_contiene "area-analysis" "mathlib-data-ennreal"
afirma_contiene "area-analysis" "mathlib-data-ereal"
afirma_contiene "area-analysis" "mathlib-data-nnreal"
afirma_contiene "area-analysis" "mathlib-data-real"
afirma_contiene "area-analysis" "mathlib-data-seq"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-adjunction"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-comma"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-limits"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-localization"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-monoidal"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-morphismproperty"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-objectproperty"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-shift"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-subobject"
afirma_contiene "area-categorytheory" "mathlib-categorytheory-triangulated"
afirma_contiene "area-combinatorics" "mathlib-combinatorics-additive"
afirma_contiene "area-combinatorics" "mathlib-combinatorics-matroid"
afirma_contiene "area-combinatorics" "mathlib-combinatorics-setfamily"
afirma_contiene "area-combinatorics" "mathlib-data-finset"
afirma_contiene "area-combinatorics" "mathlib-data-list"
afirma_contiene "area-combinatorics" "mathlib-data-multiset"
afirma_contiene "area-combinatorics" "mathlib-data-sym"
afirma_contiene "area-fieldtheory" "mathlib-fieldtheory-ratfunc"
afirma_contiene "area-geometry" "mathlib-geometry-euclidean"
afirma_contiene "area-geometry" "mathlib-geometry-ringedspace"
afirma_contiene "area-grouptheory" "mathlib-grouptheory-groupaction"
afirma_contiene "area-grouptheory" "mathlib-grouptheory-perm"
afirma_contiene "area-grouptheory" "mathlib-grouptheory-specificgroups"
afirma_contiene "area-linearalgebra" "mathlib-data-dfinsupp"
afirma_contiene "area-linearalgebra" "mathlib-data-finsupp"
afirma_contiene "area-linearalgebra" "mathlib-data-matrix"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-basis"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-cliffordalgebra"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-dimension"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-dual"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-finsupp"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-linearindependent"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-rootsystem"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-span"
afirma_contiene "area-linearalgebra" "mathlib-linearalgebra-tensorproduct"
afirma_contiene "area-logic" "mathlib-logic-basic"
afirma_contiene "area-logic" "mathlib-logic-equiv"
afirma_contiene "area-logic" "mathlib-logic-function"
afirma_contiene "area-measuretheory" "mathlib-measuretheory-group"
afirma_contiene "area-measuretheory" "mathlib-measuretheory-integral"
afirma_contiene "area-measuretheory" "mathlib-measuretheory-outermeasure"
afirma_contiene "area-measuretheory" "mathlib-measuretheory-vectormeasure"
afirma_contiene "area-numbertheory" "mathlib-data-enat"
afirma_contiene "area-numbertheory" "mathlib-data-int"
afirma_contiene "area-numbertheory" "mathlib-data-nat"
afirma_contiene "area-numbertheory" "mathlib-data-num"
afirma_contiene "area-numbertheory" "mathlib-data-pnat"
afirma_contiene "area-numbertheory" "mathlib-data-rat"
afirma_contiene "area-numbertheory" "mathlib-numbertheory-arithmeticfunction"
afirma_contiene "area-numbertheory" "mathlib-numbertheory-lseries"
afirma_contiene "area-numbertheory" "mathlib-numbertheory-modularforms"
afirma_contiene "area-ordertheory" "mathlib-order-booleanalgebra"
afirma_contiene "area-ordertheory" "mathlib-order-bounds"
afirma_contiene "area-ordertheory" "mathlib-order-category"
afirma_contiene "area-ordertheory" "mathlib-order-completelattice"
afirma_contiene "area-ordertheory" "mathlib-order-conditionallycompletelattice"
afirma_contiene "area-ordertheory" "mathlib-order-filter"
afirma_contiene "area-ordertheory" "mathlib-order-heyting"
afirma_contiene "area-ordertheory" "mathlib-order-hom"
afirma_contiene "area-ordertheory" "mathlib-order-interval"
afirma_contiene "area-ordertheory" "mathlib-order-monotone"
afirma_contiene "area-ordertheory" "mathlib-order-succpred"
afirma_contiene "area-ordertheory" "mathlib-order-upperlower"
afirma_contiene "area-probability" "mathlib-probability-distributions"
afirma_contiene "area-probability" "mathlib-probability-independence"
afirma_contiene "area-probability" "mathlib-probability-moments"
afirma_contiene "area-representationtheory" "mathlib-representationtheory-homological"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-dedekinddomain"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-extension"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-fractionalideal"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-hahnseries"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-integralclosure"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-localization"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-mvpolynomial"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-mvpowerseries"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-polynomial"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-powerseries"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-spectrum"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-tensorproduct"
afirma_contiene "area-ringtheory" "mathlib-ringtheory-wittvector"
afirma_contiene "area-settheory" "mathlib-data-fin"
afirma_contiene "area-settheory" "mathlib-data-set"
afirma_contiene "area-settheory" "mathlib-data-sum"
afirma_contiene "area-settheory" "mathlib-settheory-zfc"
afirma_contiene "area-topology" "mathlib-topology-category"
afirma_contiene "area-topology" "mathlib-topology-compactness"
afirma_contiene "area-topology" "mathlib-topology-constructions"
afirma_contiene "area-topology" "mathlib-topology-continuousmap"
afirma_contiene "area-topology" "mathlib-topology-emetricspace"
afirma_contiene "area-topology" "mathlib-topology-instances"
afirma_contiene "area-topology" "mathlib-topology-openpartialhomeomorph"
afirma_contiene "area-topology" "mathlib-topology-order"
afirma_contiene "area-topology" "mathlib-topology-semicontinuity"
afirma_contiene "area-topology" "mathlib-topology-sets"
