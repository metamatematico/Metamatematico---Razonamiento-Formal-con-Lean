import Lean

/-!
# La jerarquía algebraica, leída de Mathlib

`Verdad/Relaciones.lean` hace de árbitro: nosotros afirmamos una flecha y Lean
dice si es verdad. Aquí Lean no juzga nuestro grafo: LEE la estructura que
Mathlib se dio a sí misma en la jerarquía algebraica, para compararla con la
nuestra. Son dos categorías, las dos legítimas: la de Lean y la curada.

## La categoría de Lean

* **Objetos**: las clases declaradas en los módulos que se le pasan cuyo único
  argumento es un tipo explícito —`Monoid`, `Ring`, `Field`—. Las que piden
  instancias (`IsDomain α [Semiring α]`) son añadidos, no estructuras, y quedan
  fuera.
* **Flechas**: `X ⇒ Y` si, con un tipo `α` y una instancia `[Y α]`, la síntesis
  de instancias encuentra `X α`: todo `Y` es un `X`. Es la dirección de
  `DEPENDENCY` —`X` hace falta para escribir `Y`—.
* **Delgadez**: si `X ⇒ Z ⇒ Y`, el `X` que la síntesis saca directamente de
  `[Y α]` y el que saca pasando por `Z` son la misma instancia, comprobado por
  igualdad definicional a transparencia de instancias —la de
  `with_reducible_and_instances rfl`, con la que Mathlib vigila sus diamantes—.
  Si todo diamante conmuta, la categoría es un preorden y
  `Complexificacion.lean` §8 se aplica: iterar colímites no sube el orden.

## Qué vuelca `#volcar_jerarquia`

    C <clase> <módulo> <padres de `extends`> <padres subobjeto> <campos nuevos>
    O <X> <Y>                  todo Y es un X
    D <X> <Z> <Y> ok|falla     el diamante X ⇐ Z ⇐ Y contra X ⇐ Y
    E <X> <Y> <mensaje>        la síntesis lanzó una excepción

Los campos nuevos de una clase son los de su estructura aplanada que no tiene
ningún padre: lo que añade además de combinar. Python decide qué es un colímite
y qué es multiplicidad; aquí solo se lee lo que Lean ya decide.
-/

open Lean Meta Elab Command

namespace MetamathProver.Verdad.Jerarquia

/-- `∀ (α : Type u), Sort v`: un solo argumento, explícito, que es un tipo. -/
def esUnaria (t : Expr) : Bool :=
  match t.consumeMData with
  | .forallE _ d b bi => bi == .default && d.consumeMData.isSort && b.consumeMData.isSort
  | _ => false

/-- Las clases unarias declaradas en `mods`, con su módulo, ordenadas por nombre. -/
def clasesDe (env : Environment) (mods : Array Name) : Array (Name × Name) :=
  let cs := env.constants.fold (fun (acc : Array (Name × Name)) n ci =>
    if n.isInternal || !isClass env n || !esUnaria ci.type then acc else
    match env.getModuleIdxFor? n with
    | some i => match env.allImportedModuleNames[i]? with
      | some m => if mods.contains m then acc.push (n, m) else acc
      | none => acc
    | none => acc) #[]
  cs.qsort (fun a b => a.1.toString < b.1.toString)

/-- La clase como función de tipos, en el universo más bajo. -/
def enCero (env : Environment) (n : Name) : Expr :=
  match env.find? n with
  | some ci => mkConst n (ci.levelParams.map fun _ => levelZero)
  | none => mkConst n

/-- Los campos que la clase añade: los de su estructura aplanada que no tiene
ningún padre. -/
def camposNuevos (env : Environment) (n : Name) : Array Name :=
  let propios := getStructureFieldsFlattened env n (includeSubobjectFields := false)
  let heredados := (getStructureParentInfo env n).foldl (fun acc p =>
    acc ++ getStructureFieldsFlattened env p.structName (includeSubobjectFields := false)) #[]
  propios.filter (fun f => !heredados.contains f)

/-- `fun (α : Type) [Y α] => (instancia de X α)`, si la síntesis la encuentra.
Cerrada: se puede aplicar en cualquier contexto. -/
def desde (y x : Expr) : MetaM (Except String (Option Expr)) :=
  withLocalDeclD `α (mkSort levelOne) fun α =>
  withLocalDecl `inst .instImplicit (mkApp y α) fun inst => do
    try
      match ← synthInstance? (mkApp x α) with
      | some t => return .ok (some (← mkLambdaFVars #[α, inst] t))
      | none => return .ok none
    catch e => return .error (← e.toMessageData.toString)

syntax (name := volcarJerarquiaCmd) "#volcar_jerarquia " str (ppSpace str)* : command

@[command_elab volcarJerarquiaCmd] def elabVolcarJerarquia : CommandElab :=
  fun stx => do
  match stx with
  | `(#volcar_jerarquia $ruta:str $mods:str*) =>
    let env ← getEnv
    let modulos := mods.map (fun m => m.getString.toName)
    let clases := clasesDe env modulos
    let mut out : Array String := #[]
    for (n, m) in clases do
      let padres := getStructureParentInfo env n
      let todos := ",".intercalate (padres.toList.map (·.structName.toString))
      let sub := ",".intercalate ((padres.filter (·.subobject)).toList.map (·.structName.toString))
      let nuevos := ",".intercalate ((camposNuevos env n).toList.map (·.toString))
      out := out.push s!"C\t{n}\t{m}\t{todos}\t{sub}\t{nuevos}"
    -- el orden: X ⇒ Y si de [Y α] sale X α
    let mut lam : Std.HashMap (Name × Name) Expr := {}
    let mut errores := 0
    for (y, _) in clases do
      for (x, _) in clases do
        if x == y then continue
        let r ← liftTermElabM <| desde (enCero env y) (enCero env x)
        match r with
        | .ok (some l) =>
          lam := lam.insert (x, y) l
          out := out.push s!"O\t{x}\t{y}"
        | .ok none => pure ()
        | .error msg =>
          errores := errores + 1
          out := out.push s!"E\t{x}\t{y}\t{(msg.replace "\n" " ").take 200}"
    -- los diamantes: X sacado de Y directamente, contra pasando por Z
    let mut diamantes := 0
    let mut fallan := 0
    for (y, _) in clases do
      for (x, _) in clases do
        let some d := lam.get? (x, y) | continue
        for (z, _) in clases do
          if z == x || z == y then continue
          let some zy := lam.get? (z, y) | continue
          let some xz := lam.get? (x, z) | continue
          let ok ← liftTermElabM <|
            withLocalDeclD `α (mkSort levelOne) fun α =>
            withLocalDecl `inst .instImplicit (mkApp (enCero env y) α) fun inst => do
              let directo := d.beta #[α, inst]
              let porZ := xz.beta #[α, zy.beta #[α, inst]]
              withTransparency .instances <| isDefEq directo porZ
          diamantes := diamantes + 1
          if !ok then fallan := fallan + 1
          out := out.push s!"D\t{x}\t{z}\t{y}\t{if ok then "ok" else "falla"}"
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList)
    logInfo m!"jerarquía: {clases.size} clases en {modulos.size} módulos, {lam.size} flechas, {errores} errores de síntesis, {diamantes} diamantes, {fallan} no conmutan"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad.Jerarquia
