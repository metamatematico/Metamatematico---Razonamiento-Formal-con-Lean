import MetamathProver.Verdad.Relaciones

/-!
# Dos construcciones del mismo objeto: la multiplicidad que decide Lean

`MultiplicidadDeclarada.lean` demuestra que la multiplicidad de Ehresmann no se
construye: se declara. Un objeto es MULTIFACÉTICO si es colímite de dos
descomposiciones no conectadas, y sin objetos así no hay enlaces complejos ni
emergencia. Con las descomposiciones que hoy certifica Lean —los predecesores
de cada concepto— no aparece ninguno: cada concepto certificado tiene una sola.

Lo que falta buscar es lo que Mathlib SÍ sabe: que un mismo objeto se construye
por dos vías. Una representación de `G` sobre `k` es lo mismo que un módulo
sobre el álgebra de grupo (`Rep k G ≌ ModuleCat (MonoidAlgebra k G)`); la
completitud se dice con sucesiones o con filtros. Cada equivalencia demostrada
es una segunda descomposición del objeto, y la da el kernel, no la curación.

## Qué vuelca `#volcar_construcciones`

Cada declaración cuya CONCLUSIÓN es una equivalencia —`≃`, `≃*`, `≃+`, `≃+*`,
`≃ₐ`, `≃ₗ`, `≃o`, `≃ₜ`, `≃L`, `≃ₗᵢ`, `≃ᵢ`, `≌`— o una caracterización —`↔`—,
con los conceptos que cada LADO menciona por sus anclas (`denota`). Los lados
son los dos últimos argumentos explícitos de la cabeza cuyo tipo es un
universo: `α` y `β` en `Equiv α β`, `M` y `M₂` en `LinearEquiv σ M M₂`, `C` y
`D` en `Equivalence C D`, las dos proposiciones en `Iff`.

Una línea por declaración con conceptos en los dos lados y no los mismos:

    E <declaración> <cabeza> <clase> <conceptos izq.> <conceptos der.>
      <cabeza del lado izq.> <cabeza del der.> <anclas izq.> <anclas der.>

La cabeza de un lado importa: `L ≃ R` construye el objeto de un concepto `c`
solo si `L` ES un objeto de `c` —su cabeza es un ancla de `c`—, no si lo
menciona de pasada.

`clase` es `equivalencia` (objetos isomorfos: dos construcciones) o
`caracterizacion` (`↔`: dos descripciones de una propiedad). Python decide qué
es una descomposición; aquí solo se lee lo que el kernel ya aceptó.
-/

open Lean Elab Command

namespace MetamathProver.Verdad

/-- Las cabezas que dicen «es lo mismo que». Se escriben sin comprobar porque
este fichero no importa Mathlib; el informe que lo usa, sí. -/
def cabezasDeEquivalencia : List Name :=
  [`Equiv, `MulEquiv, `AddEquiv, `RingEquiv, `AlgEquiv, `LinearEquiv,
   `OrderIso, `Homeomorph, `ContinuousLinearEquiv, `LinearIsometryEquiv,
   `IsometryEquiv, `CategoryTheory.Equivalence, `Iff]

/-- Las posiciones de los dos lados en el tipo de una cabeza: los dos últimos
argumentos EXPLÍCITOS cuyo tipo es un universo. -/
def ladosDe (env : Environment) (cabeza : Name) : Option (Nat × Nat) := do
  let ci ← env.find? cabeza
  let rec go (e : Expr) (i : Nat) (acc : Array Nat) : Array Nat :=
    match e with
    | .forallE _ d b bi =>
      go b (i + 1) (if bi == .default && d.isSort then acc.push i else acc)
    | .mdata _ e => go e i acc
    | _ => acc
  let ps := go ci.type 0 #[]
  if ps.size < 2 then none else some (ps[ps.size - 2]!, ps[ps.size - 1]!)

/-- La conclusión de un tipo `∀ ...`, sin sus binders. -/
partial def conclusion : Expr → Expr
  | .forallE _ _ b _ => conclusion b
  | .mdata _ e => conclusion e
  | e => e

/-- Los conceptos que menciona una expresión por sus anclas, sin repetir. -/
def conceptosDe (duenos : Std.HashMap Name (Array String)) (e : Expr) : Array String :=
  e.getUsedConstants.foldl (fun l u =>
    match duenos.get? u with
    | some ds => ds.foldl (fun l2 c => if l2.contains c then l2 else l2.push c) l
    | none => l) #[]

/-- Las anclas que aparecen en una expresión, sin repetir. -/
def anclasDe (duenos : Std.HashMap Name (Array String)) (e : Expr) : Array Name :=
  e.getUsedConstants.foldl (fun l u => if duenos.contains u && !l.contains u then l.push u else l) #[]

/-- La cabeza de un lado: la constante que lo encabeza, si la hay. Un lado
`Rep k G` tiene cabeza `Rep`: ES un objeto de lo que `Rep` denota. -/
def cabezaDe (e : Expr) : String :=
  match e.getAppFn with
  | .const n _ => n.toString
  | _ => "-"

syntax (name := volcarConstruccionesCmd) "#volcar_construcciones " str : command

@[command_elab volcarConstruccionesCmd] def elabVolcarConstrucciones : CommandElab :=
  fun stx => do
  match stx with
  | `(#volcar_construcciones $ruta:str) =>
    let env ← getEnv
    let den ← denotaciones.get
    let mut duenos : Std.HashMap Name (Array String) := {}
    for (c, ns) in den.toList do
      for n in ns do
        duenos := duenos.insert n ((duenos.getD n #[]).push c)
    let lados : Std.HashMap Name (Nat × Nat) := cabezasDeEquivalencia.foldl
      (fun m h => match ladosDe env h with
        | some p => m.insert h p
        | none => m) {}
    let (out, vistas) := env.constants.fold
      (fun (acc : Array String × Nat) (n : Name) (ci : ConstantInfo) =>
        if n.isInternal then acc else
        let ty := match ci with
          | .thmInfo tv => some tv.type
          | .defnInfo dv => some dv.type
          | .opaqueInfo ov => some ov.type
          | _ => none
        match ty with
        | none => acc
        | some t =>
          let c := conclusion t
          match c.getAppFn with
          | .const h _ =>
            match lados.get? h with
            | none => acc
            | some (i, j) =>
              let args := c.getAppArgs
              if args.size ≤ j then acc else
              let l := conceptosDe duenos args[i]!
              let r := conceptosDe duenos args[j]!
              let clase := if h == `Iff then "caracterizacion" else "equivalencia"
              if l.isEmpty || r.isEmpty || l == r then (acc.1, acc.2 + 1) else
                let al := ",".intercalate ((anclasDe duenos args[i]!).toList.map (·.toString))
                let ar := ",".intercalate ((anclasDe duenos args[j]!).toList.map (·.toString))
                (acc.1.push (s!"E\t{n}\t{h}\t{clase}\t{",".intercalate l.toList}\t{",".intercalate r.toList}"
                   ++ s!"\t{cabezaDe args[i]!}\t{cabezaDe args[j]!}\t{al}\t{ar}"),
                 acc.2 + 1)
          | _ => acc)
      ((#[] : Array String), 0)
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList)
    logInfo m!"construcciones: {vistas} equivalencias y caracterizaciones recorridas, {out.size} con conceptos distintos a cada lado; cabezas encontradas: {lados.size} de {cabezasDeEquivalencia.length}"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad
