import Lean

/-!
# La verdad del grafo de conceptos, decidida por Lean

Lean ve lo que ya es Lean: módulos, declaraciones, estados, tácticas y
enunciados. El grafo de conceptos lo construyeron Python y la curación, y hasta
aquí Lean solo podía verificar su FORMA —orden, colímites— sobre la instancia
que Python le pasaba. Este fichero es la otra mitad: que Lean decida su VERDAD.

## Qué es un nodo, y qué es una arista

* Un concepto se DENOTA por constantes de Lean: `denota "finite-sums"
  ["Finset.sum", "Finset.prod"]`. Lean comprueba que cada una existe. Desde
  aquí el nodo ES esas constantes; las palabras en castellano e inglés que el
  emparejador usa son su índice, y la calidad de ese índice se mide aparte,
  contra bancos, no aquí.
* Una arista `a → b` del grafo curado afirma que `a` es PRERREQUISITO de `b`
  —la lectura que decidió el usuario el 28-09-2026 y la que consume el
  prompt—: para escribir `b` en Lean hace falta `a`. Traducido a términos de
  Lean: alguna constante `x` que denota a `b` NECESITA a alguna constante `y`
  que denota a `a`, donde «x necesita a y» es una de dos cosas que Lean ve sin
  interpretar nada:
    - `extiende`: `y` es antepasado de `x` en la jerarquía de estructuras
      (`Field` extiende `CommRing`, que extiende `Ring`);
    - `usa`: `y` aparece en el tipo de `x`, en su valor, o en el tipo de sus
      constructores, que es donde viven los campos de una estructura.
  No se admite la clausura transitiva de `usa`: casi todo acaba mencionando
  `Nat`, y la relación dejaría de distinguir nada.
* Las constantes que DENOTAN A LOS DOS extremos no cuentan: una coincidencia
  en ellas habla de la parte común, no de `a` frente a `b`.

## Dos modos

* `consulta "grupo" "a" "b"` decide y ANOTA el veredicto —`verdadera`, `al
  revés`, `sin relación` o `sin denotación`— sin fallar. Es lo que corre el
  informe (`scripts/verdad_en_lean.py`), junto con un modelo nulo de pares que
  el grafo no une.
* `afirma "a" "b"` decide y FALLA si la flecha no es verdadera. Es lo que usa
  `Certificados.lean`: cada flecha que el modelo da por verdadera tiene que
  seguir siéndolo en cada compilación, y si Mathlib cambia debajo, la
  compilación lo dice.

`#volcar_verdad "ruta"` escribe los veredictos, el módulo donde se declara cada
constante de un ancla —la proyección del concepto a su área, que Lean ve— y
cuántos teoremas de la biblioteca mencionan en su enunciado al ancla de cada
concepto: la fibra de hechos sobre ese concepto, con la regla «el tipo del lema
menciona la constante».
-/

open Lean Elab Command

namespace MetamathProver.Verdad

/-- Las constantes que menciona la declaración `n`: su tipo, su valor si lo
exporta, y el tipo de sus constructores si es inductiva. -/
def menciona (env : Environment) (n : Name) : NameSet := Id.run do
  let some ci := env.find? n | return {}
  let mut s : NameSet := {}
  for c in ci.type.getUsedConstants do
    s := s.insert c
  if let some v := ci.value? then
    for c in v.getUsedConstants do
      s := s.insert c
  if let .inductInfo iv := ci then
    for k in iv.ctors do
      if let some kc := env.find? k then
        for c in kc.type.getUsedConstants do
          s := s.insert c
  return s

initialize denotaciones : IO.Ref (Std.HashMap String (Array Name)) ← IO.mkRef {}
initialize areas : IO.Ref (Std.HashMap String (Array Name)) ← IO.mkRef {}
initialize veredictos : IO.Ref (Array String) ← IO.mkRef #[]
initialize ausentes : IO.Ref (Array String) ← IO.mkRef #[]
initialize cacheMenciona : IO.Ref (Std.HashMap Name NameSet) ← IO.mkRef {}
/-- `(clase, tipo)`: hay una instancia de `clase` cuyos argumentos explícitos
mencionan `tipo` —`Group (FreeGroup α)`—. Solo se MIDE: no certifica. -/
initialize instPares : IO.Ref (Std.HashSet (Name × Name)) ← IO.mkRef {}
/-- `(de, a)`: una definición toma un `de` como argumento explícito y devuelve
un `a` —`Adjunction.toMonad`—. Solo se MIDE: no certifica. -/
initialize constrPares : IO.Ref (Std.HashSet (Name × Name)) ← IO.mkRef {}

/-- `x` necesita a `y` para escribirse, y cómo. -/
def necesita (x y : Name) : CommandElabM (Option String) := do
  let env ← getEnv
  if isStructure env x then
    if (← getAllParentStructures x).contains y then
      return some "extiende"
  let usados ← match (← cacheMenciona.get)[x]? with
    | some s => pure s
    | none => do
      let s := menciona env x
      cacheMenciona.modify (·.insert x s)
      pure s
  if usados.contains y then
    return some "usa"
  return none

/-- Registra la denotación de un concepto. `estricto`: un nombre que no es
constante es un error, no una nota. -/
def registrar (c : String) (ns : Array String) (estricto : Bool) : CommandElabM Unit := do
  let env ← getEnv
  let mut ok : Array Name := #[]
  for s in ns do
    let n := s.toName
    if env.contains n then
      ok := ok.push n
    else if estricto then
      throwError "denota {c}: `{s}` no es una constante de este Lean con esta Mathlib"
    else
      ausentes.modify (·.push s!"A\t{c}\t{s}")
  denotaciones.modify (·.insert c ok)

/-- Decide la flecha `a → b`. Devuelve el veredicto, la relación y el testigo
`(x, y)`: `x` denota a `b`, `y` denota a `a`, y `x` necesita a `y`. -/
def decidir (a b : String) : CommandElabM (String × String × Name × Name) := do
  let den ← denotaciones.get
  let nada := ("sin denotación", "", Name.anonymous, Name.anonymous)
  let some A := den[a]? | return nada
  let some B := den[b]? | return nada
  let A' := A.filter (fun n => !B.contains n)
  let B' := B.filter (fun n => !A.contains n)
  if A'.isEmpty || B'.isEmpty then return nada
  for x in B' do
    for y in A' do
      if let some r ← necesita x y then
        return ("verdadera", r, x, y)
  for y in A' do
    for x in B' do
      if let some r ← necesita y x then
        return ("al revés", r, y, x)
  return ("sin relación", "", Name.anonymous, Name.anonymous)

/-! ## Dos relaciones más, que solo se MIDEN

Lo que la relación estricta no ve y un matemático sí: que `FreeGroup α` ES un
grupo (una instancia, no parte de su definición) y que de una adjunción se
CONSTRUYE una mónada (`Adjunction.toMonad`). Se miden con su propio nulo, en
columnas aparte; no certifican nada hasta que se decida que una arista puede
afirmar eso. -/

/-- Los dominios EXPLÍCITOS de un tipo `∀ ...`, y su conclusión: un argumento
de instancia (`[Category C]`) no es aquello de lo que se construye algo. -/
partial def partirExplicito : Expr → List Expr × Expr
  | .forallE _ d b bi =>
    let (hs, c) := partirExplicito b
    (if bi == .default then d :: hs else hs, c)
  | .mdata _ e => partirExplicito e
  | e => ([], e)

partial def infosDeBinders : Expr → List BinderInfo
  | .forallE _ _ b bi => bi :: infosDeBinders b
  | .mdata _ e => infosDeBinders e
  | _ => []

syntax (name := prepararCmd) "#preparar_relaciones" : command

@[command_elab prepararCmd] def elabPreparar : CommandElab := fun _ => do
  let env ← getEnv
  let den ← denotaciones.get
  let mut S : NameSet := {}
  for (_, ns) in den.toList do
    for n in ns do
      S := S.insert n
  let (ins, con) := env.constants.fold
    (fun (acc : Std.HashSet (Name × Name) × Std.HashSet (Name × Name))
         (n : Name) (ci : ConstantInfo) =>
      if n.isInternal then acc else
      let (hs, c) := partirExplicito ci.type
      match c.getAppFn.constName? with
      | none => acc
      | some cabeza =>
        if !S.contains cabeza then acc
        else if Lean.Meta.isInstanceCore env n then
          let infos := match env.find? cabeza with
            | some cc => infosDeBinders cc.type
            | none => []
          let args := c.getAppArgs
          let nuevo := (List.range args.size).foldl (fun s i =>
            if infos[i]? == some BinderInfo.default then
              args[i]!.getUsedConstants.foldl (fun s2 u =>
                if S.contains u && u != cabeza then s2.insert (cabeza, u) else s2) s
            else s) acc.1
          (nuevo, acc.2)
        else match ci with
          | .defnInfo _ =>
            let hh := hs.filterMap (fun h => (partirExplicito h).2.getAppFn.constName?)
            (acc.1, hh.foldl (fun s h =>
              if S.contains h && h != cabeza then s.insert (h, cabeza) else s) acc.2)
          | _ => acc)
    (({} : Std.HashSet (Name × Name)), ({} : Std.HashSet (Name × Name)))
  instPares.set ins
  constrPares.set con
  logInfo m!"relaciones medidas: {ins.size} pares de instancia, {con.size} de construcción"

/-- Sentido de una relación medida entre las denotaciones de `a` y `b`:
`adelante` si algo de `a` da algo de `b`. -/
def extras (a b : String) : CommandElabM (String × String) := do
  let den ← denotaciones.get
  let some A := den[a]? | return ("-", "-")
  let some B := den[b]? | return ("-", "-")
  let A' := A.filter (fun n => !B.contains n)
  let B' := B.filter (fun n => !A.contains n)
  let sentido (rel : Std.HashSet (Name × Name)) : String := Id.run do
    for y in A' do
      for x in B' do
        if rel.contains (y, x) then return "adelante"
    for y in A' do
      for x in B' do
        if rel.contains (x, y) then return "atrás"
    return "no"
  return (sentido (← instPares.get), sentido (← constrPares.get))

syntax (name := denotaCmd) "denota " str " [" str,* "]" : command
syntax (name := denotaSiExisteCmd) "denota_si_existe " str " [" str,* "]" : command
syntax (name := afirmaCmd) "afirma " str str : command
syntax (name := consultaCmd) "consulta " str str str : command
syntax (name := volcarCmd) "#volcar_verdad " str : command

@[command_elab denotaCmd] def elabDenota : CommandElab := fun stx => do
  match stx with
  | `(denota $c:str [$ns:str,*]) =>
    registrar c.getString (ns.getElems.map (·.getString)) true
  | _ => throwUnsupportedSyntax

@[command_elab denotaSiExisteCmd] def elabDenotaSiExiste : CommandElab := fun stx => do
  match stx with
  | `(denota_si_existe $c:str [$ns:str,*]) =>
    registrar c.getString (ns.getElems.map (·.getString)) false
  | _ => throwUnsupportedSyntax

@[command_elab afirmaCmd] def elabAfirma : CommandElab := fun stx => do
  match stx with
  | `(afirma $a:str $b:str) =>
    let (v, r, x, y) ← decidir a.getString b.getString
    if v == "verdadera" then
      veredictos.modify (·.push
        s!"V\tafirmada\t{a.getString}\t{b.getString}\t{v}\t{r}\t{x}\t{y}")
    else
      throwError "la flecha {a.getString} → {b.getString} NO es verdadera en Lean: {v}"
  | _ => throwUnsupportedSyntax

@[command_elab consultaCmd] def elabConsulta : CommandElab := fun stx => do
  match stx with
  | `(consulta $g:str $a:str $b:str) =>
    let (v, r, x, y) ← decidir a.getString b.getString
    let (i, c) ← extras a.getString b.getString
    veredictos.modify (·.push
      s!"V\t{g.getString}\t{a.getString}\t{b.getString}\t{v}\t{r}\t{x}\t{y}\t{i}\t{c}")
  | _ => throwUnsupportedSyntax

/-- Módulo donde se declara `n`, si es de un módulo importado. -/
def moduloDe? (env : Environment) (n : Name) : Option Name :=
  match env.getModuleIdxFor? n with
  | some i => env.allImportedModuleNames[i.toNat]?
  | none => none

def moduloDe (env : Environment) (n : Name) : String :=
  ((moduloDe? env n).map toString).getD "?"

/-! ## La base: un área denota módulos

«Lean ve módulos»: un área no es una constante sino un conjunto de módulos,
dado por prefijos —`Mathlib.Algebra`, o `Mathlib.Data.Set` para la teoría de
conjuntos—. Que un concepto PERTENEZCA a un área es entonces algo que Lean
decide: alguna constante que lo denota se declara bajo uno de esos prefijos. -/

syntax (name := denotaAreaCmd) "denota_area " str " [" str,* "]" : command
syntax (name := perteneceCmd) "pertenece " str str : command
syntax (name := consultaPerteneceCmd) "consulta_pertenece " str str str : command

@[command_elab denotaAreaCmd] def elabDenotaArea : CommandElab := fun stx => do
  match stx with
  | `(denota_area $a:str [$ps:str,*]) =>
    areas.modify (·.insert a.getString (ps.getElems.map (·.getString.toName)))
  | _ => throwUnsupportedSyntax

/-- Decide si el concepto `c` pertenece al área `a`: el veredicto y el testigo
—la constante y el módulo donde se declara—. -/
def decidirPertenencia (a c : String) : CommandElabM (String × Name × String) := do
  let env ← getEnv
  let some ps := (← areas.get)[a]? | return ("área sin denotar", .anonymous, "")
  let some ns := (← denotaciones.get)[c]? | return ("sin denotación", .anonymous, "")
  if ns.isEmpty then return ("sin denotación", .anonymous, "")
  for n in ns do
    if let some m := moduloDe? env n then
      if ps.any (·.isPrefixOf m) then
        return ("verdadera", n, toString m)
  return ("fuera", ns[0]!, moduloDe env ns[0]!)

@[command_elab perteneceCmd] def elabPertenece : CommandElab := fun stx => do
  match stx with
  | `(pertenece $a:str $c:str) =>
    let (v, n, m) ← decidirPertenencia a.getString c.getString
    if v == "verdadera" then
      veredictos.modify (·.push s!"P\tafirmada\t{a.getString}\t{c.getString}\t{v}\t{n}\t{m}")
    else
      throwError "{c.getString} NO pertenece en Lean al área {a.getString}: {v} ({n} en {m})"
  | _ => throwUnsupportedSyntax

@[command_elab consultaPerteneceCmd] def elabConsultaPertenece : CommandElab := fun stx => do
  match stx with
  | `(consulta_pertenece $g:str $a:str $c:str) =>
    let (v, n, m) ← decidirPertenencia a.getString c.getString
    veredictos.modify (·.push s!"P\t{g.getString}\t{a.getString}\t{c.getString}\t{v}\t{n}\t{m}")
  | _ => throwUnsupportedSyntax

@[command_elab volcarCmd] def elabVolcar : CommandElab := fun stx => do
  match stx with
  | `(#volcar_verdad $ruta:str) =>
    let env ← getEnv
    let den ← denotaciones.get
    let mut out : Array String := (← veredictos.get) ++ (← ausentes.get)
    -- la proyección a la base: dónde declara Mathlib cada constante del ancla
    let mut duenos : Std.HashMap Name (Array String) := {}
    for (c, ns) in den.toList do
      for n in ns do
        out := out.push s!"M\t{c}\t{n}\t{moduloDe env n}"
        duenos := duenos.insert n ((duenos.getD n #[]).push c)
    -- la fibra de hechos: teoremas cuyo ENUNCIADO menciona el ancla
    let (fibra, total) := env.constants.fold
      (fun (acc : Std.HashMap String Nat × Nat) (n : Name) (ci : ConstantInfo) =>
        if n.isInternal then acc else
        match ci with
        | .thmInfo tv =>
          let cs := tv.type.getUsedConstants.foldl (fun (l : Array String) u =>
            match duenos.get? u with
            | some ds => ds.foldl (fun l2 c => if l2.contains c then l2 else l2.push c) l
            | none => l) #[]
          (cs.foldl (fun m c => m.insert c (m.getD c 0 + 1)) acc.1, acc.2 + 1)
        | _ => acc)
      (({} : Std.HashMap String Nat), 0)
    out := out.push s!"T\t{total}"
    for (c, k) in fibra.toList do
      out := out.push s!"F\t{c}\t{k}"
    let texto := "\n".intercalate out.toList
    liftTermElabM <| IO.FS.writeFile ruta.getString texto
    logInfo m!"verdad: {(← veredictos.get).size} veredictos, {den.size} conceptos denotados, {total} teoremas recorridos"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad
