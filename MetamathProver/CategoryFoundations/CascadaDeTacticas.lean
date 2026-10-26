/-
# CascadaDeTacticas.lean — la cascada de tácticas y el orden de sus intentos

## Qué prueba (sin sorry y sin axiomas propios)

1. La cascada tiene éxito si y solo si alguna de sus tácticas cierra el goal
   (`cascade_success_iff_exists`), y añadir tácticas no puede hacerla fallar
   (`cascade_monotone`).
2. **El orden no cambia el veredicto**: para CUALQUIER permutación de la lista,
   la cascada tiene éxito si y solo si lo tiene con la lista original
   (`cascade_perm_iff`). Es lo que justifica `TacticRanker`
   (nucleo/lean/solver_cascade.py), que reordena las tácticas para gastar menos
   compilaciones de Lean: reordenar no puede volver demostrable lo que no lo es.

## De dónde viene (22-10-2026)

Este fichero era `CoRegulatorNetwork.lean`. Lo que describía a la red de
co-reguladores —el orden de prioridad entre los cuatro y el protocolo de
decisión global— se quitó con el código Python que modelaba: medida, la red no
cambiaba ninguna decisión ni el grafo (data/descartado.json). Con ello se
fueron también:

  · el `axiom gnnRankTactics_perm`, que SUPONÍA que el ranking del GNN —retirado
    el 21-09-2026— era una permutación. Aquí la permutación es una HIPÓTESIS
    del teorema, no un axioma, y vale para cualquier ordenador;
  · la «E-equivalencia» de clasificadores, que era la igualdad punto a punto de
    dos funciones con el nombre de un concepto de Ehresmann;
  · el modelo del flujo «enrutar y verificar», que no era fiel: en él una
    pregunta nunca llegaba a Lean, y en el sistema sí llega.

## Qué NO prueba

- Que `applyTactic` sea Lean: es opaco. La fuente de verdad es el kernel.
- Que el ordenador acierte: eso se mide (scripts/ranker_en_la_cascada.py).
-/

import Mathlib.Tactic

namespace MetamathProver.CascadaDeTacticas

/-- Goal abstracto de Lean (opaco: su representación es la del kernel). -/
opaque LeanGoal : Type

/-- Resultado de aplicar una táctica al goal. -/
inductive TacticResult
  | Success  -- la táctica cerró el goal sin subgoals restantes
  | Failure  -- la táctica no aplicó o dejó subgoals abiertos
  deriving DecidableEq, Repr

instance : Inhabited TacticResult := ⟨.Failure⟩

/-- Aplicar una táctica: abstracta, determinista, total. -/
opaque applyTactic : LeanGoal → String → TacticResult

/-- La cascada: intenta cada táctica en orden y se detiene en la primera que
    cierra el goal. Es `SolverCascade` (nucleo/lean/solver_cascade.py). -/
def tryTacticCascade (goal : LeanGoal) : List String → Bool
  | []      => false
  | t :: ts =>
    if applyTactic goal t = .Success
    then true
    else tryTacticCascade goal ts

theorem cascade_empty_fails (goal : LeanGoal) : tryTacticCascade goal [] = false := rfl

/-- Si la primera táctica tiene éxito, la cascada termina ahí. -/
theorem cascade_first_success_wins (goal : LeanGoal) (t : String) (ts : List String)
    (h : applyTactic goal t = .Success) :
    tryTacticCascade goal (t :: ts) = true := by
  simp [tryTacticCascade, h]

/-- Si la primera táctica falla, la cascada sigue con las demás. -/
theorem cascade_skip_failure (goal : LeanGoal) (t : String) (ts : List String)
    (h : applyTactic goal t = .Failure) :
    tryTacticCascade goal (t :: ts) = tryTacticCascade goal ts := by
  simp [tryTacticCascade, h]

/-- Con una sola táctica, la cascada es esa táctica. -/
theorem cascade_singleton_iff (goal : LeanGoal) (t : String) :
    tryTacticCascade goal [t] = true ↔ applyTactic goal t = .Success := by
  simp [tryTacticCascade]

/-- **Correctitud**: la cascada tiene éxito si y solo si alguna táctica cierra
    el goal. -/
theorem cascade_success_iff_exists {goal : LeanGoal} {tactics : List String} :
    tryTacticCascade goal tactics = true ↔
    ∃ t ∈ tactics, applyTactic goal t = .Success := by
  induction tactics with
  | nil => simp [tryTacticCascade]
  | cons hd tl ih =>
    constructor
    · intro hcasc
      unfold tryTacticCascade at hcasc
      split_ifs at hcasc with heq
      · exact ⟨hd, List.mem_cons.mpr (Or.inl rfl), heq⟩
      · obtain ⟨t, ht, hres⟩ := ih.mp hcasc
        exact ⟨t, List.mem_cons.mpr (Or.inr ht), hres⟩
    · rintro ⟨t, ht, hres⟩
      simp only [List.mem_cons] at ht
      rcases ht with rfl | ht
      · simp [tryTacticCascade, hres]
      · unfold tryTacticCascade
        split_ifs with h
        · rfl
        · exact ih.mpr ⟨t, ht, hres⟩

/-- **Monotonía**: añadir tácticas no puede hacer fallar una cascada que
    tenía éxito. -/
theorem cascade_monotone (goal : LeanGoal) (tactics extra : List String)
    (h : tryTacticCascade goal tactics = true) :
    tryTacticCascade goal (tactics ++ extra) = true := by
  rw [cascade_success_iff_exists] at h ⊢
  obtain ⟨t, ht, hres⟩ := h
  exact ⟨t, List.mem_append_left extra ht, hres⟩

/-- **El orden no cambia el veredicto.** Para cualquier permutación `l'` de la
    lista `l`, la cascada sobre `l'` tiene éxito si y solo si lo tiene sobre
    `l`. Un ordenador de tácticas que devuelva una permutación —como
    `TacticRanker`— solo puede cambiar cuántas compilaciones se gastan, nunca
    si el goal se cierra. -/
theorem cascade_perm_iff {goal : LeanGoal} {l l' : List String} (h : l'.Perm l) :
    tryTacticCascade goal l' = true ↔ tryTacticCascade goal l = true := by
  rw [cascade_success_iff_exists, cascade_success_iff_exists]
  constructor
  · rintro ⟨t, ht, hres⟩
    exact ⟨t, h.mem_iff.mp ht, hres⟩
  · rintro ⟨t, ht, hres⟩
    exact ⟨t, h.mem_iff.mpr ht, hres⟩

end MetamathProver.CascadaDeTacticas
