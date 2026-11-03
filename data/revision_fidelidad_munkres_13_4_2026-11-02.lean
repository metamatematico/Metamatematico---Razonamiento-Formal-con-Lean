import Mathlib.Topology.Order

/-!
Revisor matematico (equipo de alineacion): escrito el 01-11-2026 y compilado el
02-11-2026 con 0 errores; 15 teoremas, solo con los tres axiomas de Lean.
Decide la fidelidad de Munkres 13.4(b1) y (b2) en el banco de la transicion:
ver a_iff_interseccion, b_iff_menor y ej_sup_ne_inf.
Munkres 13.4: enunciados (a) y (b) del coordinador, en el orden de Mathlib:
t ≤ s <-> IsOpen[s] ≤ IsOpen[t]  (t es mas fina que s).
Cont V W := todo abierto de V es abierto en W (V contenida en W).
-/

open Set

namespace RevisorMat134

universe u v

variable {X : Type u} {ι : Type v}

/-- V contenida en W: todo abierto de V es abierto en W. -/
def Cont (V W : TopologicalSpace X) : Prop :=
  ∀ U : Set X, @IsOpen X V U → @IsOpen X W U

section Caracterizacion

variable (T : ι → TopologicalSpace X)

/-- (a) en palabras de conjuntos: t es la mayor topologia contenida en todas las T i. -/
theorem a_literal (t : TopologicalSpace X) :
    ((∀ i, T i ≤ t) ∧ ∀ s : TopologicalSpace X, (∀ i, T i ≤ s) → t ≤ s) ↔
      ((∀ i, Cont t (T i)) ∧ ∀ s : TopologicalSpace X, (∀ i, Cont s (T i)) → Cont s t) :=
  Iff.rfl

/-- (b) en palabras de conjuntos: S es la menor topologia que contiene a todas las T i. -/
theorem b_literal (S : TopologicalSpace X) :
    ((∀ i, S ≤ T i) ∧ ∀ U : TopologicalSpace X, (∀ i, U ≤ T i) → U ≤ S) ↔
      ((∀ i, Cont (T i) S) ∧ ∀ U : TopologicalSpace X, (∀ i, Cont (T i) U) → Cont S U) :=
  Iff.rfl

/-- Lectura de ⨆: abiertos = los comunes a todas las T i. -/
def capTop : TopologicalSpace X where
  IsOpen W := ∀ i, @IsOpen X (T i) W
  isOpen_univ := fun i => (T i).isOpen_univ
  isOpen_inter := fun s t hs ht => fun i => (T i).isOpen_inter s t (hs i) (ht i)
  isOpen_sUnion := fun S hS => fun i => (T i).isOpen_sUnion S (fun s hs' => hS s hs' i)

theorem capTop_isOpen_iff (W : Set X) :
    @IsOpen X (capTop T) W ↔ ∀ i, @IsOpen X (T i) W :=
  Iff.rfl

/-- (a) caracteriza ⨆ i, T i. -/
theorem a_caracteriza_sup (t : TopologicalSpace X) :
    ((∀ i, T i ≤ t) ∧ ∀ s : TopologicalSpace X, (∀ i, T i ≤ s) → t ≤ s) ↔
      t = ⨆ i, T i := by
  constructor
  · rintro ⟨h1, h2⟩
    exact le_antisymm (h2 (⨆ i, T i) fun i => le_iSup T i) (iSup_le h1)
  · rintro rfl
    exact ⟨fun i => le_iSup T i, fun s hs => iSup_le hs⟩

theorem a_existe_unica :
    ∃! t : TopologicalSpace X,
      (∀ i, T i ≤ t) ∧ ∀ s : TopologicalSpace X, (∀ i, T i ≤ s) → t ≤ s :=
  ⟨⨆ i, T i, (a_caracteriza_sup T (⨆ i, T i)).2 rfl,
    fun t ht => (a_caracteriza_sup T t).1 ht⟩

/-- Sentido: todo abierto de ⨆ es abierto en cada T i. -/
theorem sentido_sup_a_T (i : ι) (U : Set X) :
    @IsOpen X (⨆ j, T j) U → @IsOpen X (T i) U :=
  fun hU => (TopologicalSpace.le_def.mp (le_iSup T i)) U hU

/-- Sentido: todo abierto de cada T i es abierto en ⨅. -/
theorem sentido_T_inf (i : ι) (U : Set X) :
    @IsOpen X (T i) U → @IsOpen X (⨅ j, T j) U :=
  fun hU => (TopologicalSpace.le_def.mp (iInf_le T i)) U hU

/-- Abiertos de ⨆ = los comunes a todas las T i. -/
theorem sup_isOpen_iff (U : Set X) :
    @IsOpen X (⨆ i, T i) U ↔ ∀ i, @IsOpen X (T i) U := by
  constructor
  · intro hU i
    exact sentido_sup_a_T T i U hU
  · intro hU
    have hle : (⨆ i, T i) ≤ capTop T :=
      iSup_le fun i => TopologicalSpace.le_def.mpr fun W hW => (capTop_isOpen_iff T W).mp hW i
    exact (TopologicalSpace.le_def.mp hle) U ((capTop_isOpen_iff T U).mpr hU)

/-- (a) completo: el enunciado = «los abiertos son los comunes a todas las T i». -/
theorem a_iff_interseccion (t : TopologicalSpace X) :
    ((∀ i, T i ≤ t) ∧ ∀ s : TopologicalSpace X, (∀ i, T i ≤ s) → t ≤ s) ↔
      ∀ U : Set X, (@IsOpen X t U ↔ ∀ i, @IsOpen X (T i) U) := by
  constructor
  · intro h U
    have ht : t = ⨆ i, T i := (a_caracteriza_sup T t).1 h
    rw [ht]
    exact sup_isOpen_iff T U
  · intro h
    have hEq : t = ⨆ i, T i :=
      le_antisymm
        (TopologicalSpace.le_def.mpr fun U hU => (h U).mpr ((sup_isOpen_iff T U).mp hU))
        (TopologicalSpace.le_def.mpr fun U hU => (sup_isOpen_iff T U).mpr ((h U).mp hU))
    exact (a_caracteriza_sup T t).2 hEq

/-- (b) caracteriza ⨅ i, T i. -/
theorem b_caracteriza_inf (S : TopologicalSpace X) :
    ((∀ i, S ≤ T i) ∧ ∀ U : TopologicalSpace X, (∀ i, U ≤ T i) → U ≤ S) ↔
      S = ⨅ i, T i := by
  constructor
  · rintro ⟨h1, h2⟩
    exact le_antisymm (le_iInf h1) (h2 (⨅ i, T i) fun i => iInf_le T i)
  · rintro rfl
    exact ⟨fun i => iInf_le T i, fun U hU => le_iInf hU⟩

theorem b_existe_unica :
    ∃! S : TopologicalSpace X,
      (∀ i, S ≤ T i) ∧ ∀ U : TopologicalSpace X, (∀ i, U ≤ T i) → U ≤ S :=
  ⟨⨅ i, T i, (b_caracteriza_inf T (⨅ i, T i)).2 rfl,
    fun S hS => (b_caracteriza_inf T S).1 hS⟩

/-- Abiertos de ⨅ = los de toda topologia que contiene a todas las T i. -/
theorem inf_isOpen_iff (U : Set X) :
    @IsOpen X (⨅ i, T i) U ↔
      ∀ V : TopologicalSpace X, (∀ i, ∀ W : Set X, @IsOpen X (T i) W → @IsOpen X V W) →
        @IsOpen X V U := by
  constructor
  · intro hU V hV
    have hle : V ≤ ⨅ i, T i :=
      le_iInf fun i => TopologicalSpace.le_def.mpr fun W hW => hV i W hW
    exact (TopologicalSpace.le_def.mp hle) U hU
  · intro hU
    exact hU (⨅ i, T i) fun i W hW => (TopologicalSpace.le_def.mp (iInf_le T i)) W hW

/-- (b) completo: el enunciado = «los abiertos son los de la menor topologia que contiene a todas». -/
theorem b_iff_menor (S : TopologicalSpace X) :
    ((∀ i, S ≤ T i) ∧ ∀ U : TopologicalSpace X, (∀ i, U ≤ T i) → U ≤ S) ↔
      ∀ U : Set X, (@IsOpen X S U ↔
        ∀ V : TopologicalSpace X, (∀ i, ∀ W : Set X, @IsOpen X (T i) W → @IsOpen X V W) →
          @IsOpen X V U) := by
  constructor
  · intro h U
    have hS : S = ⨅ i, T i := (b_caracteriza_inf T S).1 h
    rw [hS]
    exact inf_isOpen_iff T U
  · intro h
    have hiff : ∀ U : Set X, @IsOpen X S U ↔ @IsOpen X (⨅ i, T i) U :=
      fun U => (h U).trans (inf_isOpen_iff T U).symm
    have hEq : S = ⨅ i, T i :=
      le_antisymm
        (TopologicalSpace.le_def.mpr fun U hU => (hiff U).mpr hU)
        (TopologicalSpace.le_def.mpr fun U hU => (hiff U).mp hU)
    exact (b_caracteriza_inf T S).2 hEq

end Caracterizacion

section Ejemplo

/-- Ejemplo en Bool: T true = discreta (⊥), T false = indiscreta (⊤). -/
def Tb : Bool → TopologicalSpace Bool := fun b => cond b ⊥ ⊤

theorem Tb_true : Tb true = ⊥ := rfl

theorem Tb_false : Tb false = ⊤ := rfl

/-- En el ejemplo ⨆ ≠ ⨅: {true} es abierta en ⨅ y no en ⨆. -/
theorem ej_sup_ne_inf : (⨆ i, Tb i) ≠ (⨅ i, Tb i) := by
  intro h
  have hinf : @IsOpen Bool (⨅ i, Tb i) {true} := by
    apply sentido_T_inf Tb true {true}
    rw [Tb_true]
    exact @isOpen_discrete Bool ⊥ (discreteTopology_bot Bool) {true}
  have hsup : ¬ @IsOpen Bool (⨆ i, Tb i) {true} := by
    intro hU
    have h2 : @IsOpen Bool (Tb false) {true} := sentido_sup_a_T Tb false {true} hU
    rw [Tb_false, TopologicalSpace.isOpen_top_iff] at h2
    rcases h2 with h2 | h2
    · have hmem : true ∈ ({true} : Set Bool) := Set.mem_singleton true
      rw [h2] at hmem
      simp at hmem
    · have hmem : false ∈ ({true} : Set Bool) := by
        rw [h2]
        exact Set.mem_univ _
      simp at hmem
  exact hsup (by rw [h]; exact hinf)

/-- (a) no caracteriza ⨅ (en el ejemplo). -/
theorem ej_a_no_caracteriza_inf : ¬ ∀ t : TopologicalSpace Bool,
    ((∀ i, Tb i ≤ t) ∧ ∀ s : TopologicalSpace Bool, (∀ i, Tb i ≤ s) → t ≤ s) ↔
      t = ⨅ i, Tb i := by
  intro h
  exact ej_sup_ne_inf ((h (⨆ i, Tb i)).1 ((a_caracteriza_sup Tb (⨆ i, Tb i)).2 rfl))

/-- (b) no caracteriza ⨆ (en el ejemplo). -/
theorem ej_b_no_caracteriza_sup : ¬ ∀ S : TopologicalSpace Bool,
    ((∀ i, S ≤ Tb i) ∧ ∀ U : TopologicalSpace Bool, (∀ i, U ≤ Tb i) → U ≤ S) ↔
      S = ⨆ i, Tb i := by
  intro h
  exact ej_sup_ne_inf ((h (⨅ i, Tb i)).1 ((b_caracteriza_inf Tb (⨅ i, Tb i)).2 rfl)).symm

end Ejemplo

end RevisorMat134

#print axioms RevisorMat134.a_literal
#print axioms RevisorMat134.b_literal
#print axioms RevisorMat134.a_caracteriza_sup
#print axioms RevisorMat134.a_existe_unica
#print axioms RevisorMat134.sentido_sup_a_T
#print axioms RevisorMat134.sentido_T_inf
#print axioms RevisorMat134.sup_isOpen_iff
#print axioms RevisorMat134.a_iff_interseccion
#print axioms RevisorMat134.b_caracteriza_inf
#print axioms RevisorMat134.b_existe_unica
#print axioms RevisorMat134.inf_isOpen_iff
#print axioms RevisorMat134.b_iff_menor
#print axioms RevisorMat134.ej_sup_ne_inf
#print axioms RevisorMat134.ej_a_no_caracteriza_inf
#print axioms RevisorMat134.ej_b_no_caracteriza_sup
