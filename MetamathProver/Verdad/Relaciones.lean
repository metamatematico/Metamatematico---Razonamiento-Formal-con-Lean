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
exporta, y el tipo de sus constructores si es inductiva.

DE UN TEOREMA, SOLO SU TIPO. Su valor es la prueba, y por la irrelevancia de
las pruebas lo que un teorema dice está entero en su tipo: «la manera en que se
prueba un enunciado no debe influir en el enunciado» (Theorem Proving in Lean
4, cap. 3). Mirar la prueba hacía que `ZFSet.omega_succ` —un axioma de ZFC,
denotado desde el 02-10-2026— «necesitara» la aritmética, porque su prueba
pasa por los naturales. -/
def menciona (env : Environment) (n : Name) : NameSet := Id.run do
  let some ci := env.find? n | return {}
  let mut s : NameSet := {}
  for c in ci.type.getUsedConstants do
    s := s.insert c
  let esTeorema := match ci with
    | .thmInfo _ => true
    | _ => false
  if !esTeorema then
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
/-- `(grupo, a, b)` de cada `consulta`, en orden: lo que `#volcar_clases`
clasifica. -/
initialize consultados : IO.Ref (Array (String × String × String)) ← IO.mkRef #[]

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

/-- Lo que distingue a cada extremo. Una constante que denota a los dos no
cuenta, porque habla de lo común; salvo que sea TODO lo que denota uno de
ellos: entonces es su identidad, y que el otro también la ofrezca dice que su
vocabulario es más amplio —`group-theory` ofrece `Subgroup`, que es todo lo
que denota `subgroups-cosets`—. Si los dos denotan exactamente lo mismo no hay
nada que juzgar: `none`. (Regla del 02-10-2026; la del 30-09 quitaba lo
compartido de los dos lados y dejaba sin juzgar 11 dependencias.) -/
def extremosDe (A B : Array Name) : Option (Array Name × Array Name) :=
  if A.isEmpty || B.isEmpty then none else
  let A' := A.filter (fun n => !B.contains n)
  let B' := B.filter (fun n => !A.contains n)
  if A'.isEmpty && B'.isEmpty then none
  else if A'.isEmpty then some (A, B')
  else if B'.isEmpty then some (A', B)
  else some (A', B')

/-- Decide la flecha `a → b`. Devuelve el veredicto, la relación y el testigo
`(x, y)`: `x` denota a `b`, `y` denota a `a`, y `x` necesita a `y`. -/
def decidir (a b : String) : CommandElabM (String × String × Name × Name) := do
  let den ← denotaciones.get
  let nada := ("sin denotación", "", Name.anonymous, Name.anonymous)
  let some A := den[a]? | return nada
  let some B := den[b]? | return nada
  if A.isEmpty || B.isEmpty then return nada
  let some (A', B') := extremosDe A B
    | return ("misma denotación", "", Name.anonymous, Name.anonymous)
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
  let some (A', B') := extremosDe A B | return ("-", "-")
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
    consultados.modify (·.push (g.getString, a.getString, b.getString))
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

/-! ## Lo que Lean no confirma: grano, teorema o navegación

Una dependencia «sin relación» no dice por qué. Dos relaciones más, decididas
aquí y con su puerta en `scripts/verdad_en_lean.py`, lo separan:

* GRANO. La dependencia existe un escalón más arriba o más abajo en la
  jerarquía de estructuras. Mathlib enuncia cada cosa con la estructura más
  débil que basta —`IsStrictOrderedRing` pide `Semiring`, no `Ring`—, así que
  un ancla de otro grano no ve la flecha. Testigo `(x, y, z)`: `x` denota a
  `b`, `x` necesita (extiende o usa) a `y`, y `y` es antepasada o descendiente
  por `extends` de `z`, que denota a `a`. Con toda la jerarquía (G) y con un
  solo escalón (G1).
* TEOREMA. El vínculo está en un enunciado, no en una definición. En la teoría
  de tipos de Lean el tipo de un teorema ES la proposición que afirma, y su
  prueba es un término de ese tipo que el kernel comprobó al compilar Mathlib;
  por la irrelevancia de las pruebas, todo lo que el teorema dice está en su
  tipo, así que solo se mira el tipo. Ese tipo es un `∀` —un tipo de función
  dependiente— cuyos dominios son las hipótesis y cuyo cuerpo es la
  conclusión. Tres grados: el tipo menciona una constante de `a` y una de `b`
  (T1); fuera de los argumentos de instancia `[inst : C]`, que son el contexto
  de estructura (T2); y con una de las dos como CABEZA de la conclusión, la
  propiedad que el teorema afirma (T3).
* NAVEGACIÓN. Ni lo uno ni lo otro.
-/

/-- Padres directos, por `extends`, de cada estructura del entorno. -/
def padresDirectos (env : Environment) : Std.HashMap Name (Array Name) :=
  env.constants.fold (fun (m : Std.HashMap Name (Array Name)) n _ =>
    if n.isInternal || !isStructure env n then m
    else m.insert n ((getStructureParentInfo env n).map (·.structName))) {}

/-- La relación inversa: quién extiende directamente a cada estructura. -/
def hijosDirectos (padres : Std.HashMap Name (Array Name)) : Std.HashMap Name (Array Name) :=
  padres.fold (fun (m : Std.HashMap Name (Array Name)) s ps =>
    ps.foldl (fun m2 p => m2.insert p ((m2.getD p #[]).push s)) m) {}

/-- Todo lo alcanzable desde `z` siguiendo `rel`, sin `z`. -/
def cierre (rel : Std.HashMap Name (Array Name)) (z : Name) : NameSet := Id.run do
  let mut vistos : NameSet := {}
  let mut pila : Array Name := rel.getD z #[]
  while !pila.isEmpty do
    let y := pila.back!
    pila := pila.pop
    unless vistos.contains y do
      vistos := vistos.insert y
      pila := pila ++ rel.getD y #[]
  return vistos

/-- Todo lo que `x` necesita, en el sentido de `necesita`: lo que menciona y,
si es estructura, todos sus antepasados. -/
def necesidades (x : Name) : CommandElabM NameSet := do
  let env ← getEnv
  let cache ← cacheMenciona.get
  let base ← match cache[x]? with
    | some m => pure m
    | none => do
      let m := menciona env x
      cacheMenciona.modify (·.insert x m)
      pure m
  let mut s := base
  if isStructure env x then
    for p in (← getAllParentStructures x) do
      s := s.insert p
  return s

/-- Grano: `(x, y, z, cómo)` con `x ∈ B`, `z ∈ A`, `x` necesita a `y`, e `y`
antepasada (más general) o descendiente (más fina) de `z`. `y` no puede ser
una constante de `B`: eso diría que el ancla de `b` es de otro grano que la de
`a`, no que `b` necesite a `a` a otro grano. -/
def granoDe (A B : Array Name) (anc desc : Name → NameSet) :
    CommandElabM (Option (Name × Name × Name × String)) := do
  for x in B do
    let ns ← necesidades x
    for z in A do
      let ha := anc z
      let hd := desc z
      for y in ns do
        if y != z && !B.contains y then
          if ha.contains y then return some (x, y, z, "antepasada")
          if hd.contains y then return some (x, y, z, "descendiente")
  return none

/-- Parte la proposición que afirma un teorema —un `∀`— en sus argumentos de
instancia (el contexto de estructura), sus demás hipótesis y su conclusión. -/
partial def partirEnunciado : Expr → Array Expr × Array Expr × Expr
  | .forallE _ d b bi =>
    let (ctx, hs, c) := partirEnunciado b
    if bi == .instImplicit then (ctx.push d, hs, c) else (ctx, hs.push d, c)
  | .mdata _ e => partirEnunciado e
  | e => (#[], #[], e)

/-- Cuántos teoremas atestiguan un par en cada grado, y el testigo de nombre
más corto. T4 es T3 con el teorema declarado en el territorio de `b`: el
segundo nivel del módulo de un ancla de `b` (T4a) o su directorio (T4b). -/
structure Vistos where
  n1 : Nat := 0
  n2 : Nat := 0
  n3 : Nat := 0
  n4a : Nat := 0
  n4b : Nat := 0
  w1 : Name := .anonymous
  w2 : Name := .anonymous
  w3 : Name := .anonymous
  w4a : Name := .anonymous
  w4b : Name := .anonymous
  deriving Inhabited

/-- Los dos primeros componentes de un módulo: `Mathlib.FieldTheory`. -/
def segundoNivel (m : Name) : Name :=
  (m.components.take 2).foldl (fun acc c => acc ++ c) .anonymous

def mejorTestigo (actual nuevo : Name) : Name :=
  if actual.isAnonymous || (toString nuevo).length < (toString actual).length then nuevo
  else actual

syntax (name := volcarClasesCmd) "#volcar_clases " str : command

@[command_elab volcarClasesCmd] def elabVolcarClases : CommandElab := fun stx => do
  match stx with
  | `(#volcar_clases $ruta:str) =>
    let env ← getEnv
    let den ← denotaciones.get
    let pares ← consultados.get
    -- las anclas, y de qué conceptos es cada una
    let mut duenos : Std.HashMap Name (Array String) := {}
    for (c, ns) in den.toList do
      for n in ns do
        duenos := duenos.insert n ((duenos.getD n #[]).push c)
    -- la jerarquía de estructuras, alrededor de cada ancla
    let padres := padresDirectos env
    let hijos := hijosDirectos padres
    let deArray (xs : Array Name) : NameSet := xs.foldl (fun (s : NameSet) n => s.insert n) {}
    let mut ancTodo : Std.HashMap Name NameSet := {}
    let mut descTodo : Std.HashMap Name NameSet := {}
    for (z, _) in duenos.toList do
      ancTodo := ancTodo.insert z (cierre padres z)
      descTodo := descTodo.insert z (cierre hijos z)
    -- los extremos de cada par, sin lo que denota a los dos
    let extremos : Array (Array Name × Array Name) := pares.map fun (_, a, b) =>
      (extremosDe (den.getD a #[]) (den.getD b #[])).getD (#[], #[])
    let mut porA : Std.HashMap String (Array Nat) := {}
    for i in [0:pares.size] do
      let (_, a, _) := pares[i]!
      porA := porA.insert a ((porA.getD a #[]).push i)
    -- el territorio de b: dónde se declaran sus anclas
    let mods := env.allImportedModuleNames
    let modDe (n : Name) : Name := match env.getModuleIdxFor? n with
      | some i => mods[i.toNat]!
      | none => .anonymous
    let territorios : Array (Array Name × Array Name) := extremos.map fun (_, B) =>
      (B.map (fun x => segundoNivel (modDe x)), B.map (fun x => (modDe x).getPrefix))
    -- una pasada por los enunciados de todos los teoremas
    let anclasEn (es : Array Expr) : Array Name :=
      es.foldl (fun l e => e.getUsedConstants.foldl
        (fun l2 u => if duenos.contains u && !l2.contains u then l2.push u else l2) l) #[]
    let vistos := env.constants.fold (fun (acc : Array Vistos) n ci =>
      if n.isInternal then acc else
      match ci with
      | .thmInfo tv =>
        let (ctx, hs, c) := partirEnunciado tv.type
        let m2 := anclasEn (hs.push c)
        let m1 := m2 ++ (anclasEn ctx).filter (fun u => !m2.contains u)
        if m1.size < 2 then acc else
        let cabeza := c.getAppFn.constName?
        let cs := m1.foldl (fun (l : Array String) u =>
          (duenos.getD u #[]).foldl (fun l2 k => if l2.contains k then l2 else l2.push k) l) #[]
        if cs.size < 2 then acc else
        let mt := modDe n
        cs.foldl (fun acc a => (porA.getD a #[]).foldl (fun (acc : Array Vistos) i =>
          let (A, B) := extremos[i]!
          let (_, _, b) := pares[i]!
          if !cs.contains b then acc else
          if !(A.any (fun u => m1.contains u) && B.any (fun u => m1.contains u)) then acc else
          let t2 := A.any (fun u => m2.contains u) && B.any (fun u => m2.contains u)
          let t3 := match cabeza with
            | some h => (A.contains h && B.any (fun u => m2.contains u))
                        || (B.contains h && A.any (fun u => m2.contains u))
            | none => false
          let (ter2, terD) := territorios[i]!
          let t4a := t3 && ter2.any (fun p => p.isPrefixOf mt)
          let t4b := t3 && terD.any (fun p => p.isPrefixOf mt)
          acc.modify i fun v =>
            let v := { v with n1 := v.n1 + 1, w1 := mejorTestigo v.w1 n }
            let v := if t2 then { v with n2 := v.n2 + 1, w2 := mejorTestigo v.w2 n } else v
            let v := if t3 then { v with n3 := v.n3 + 1, w3 := mejorTestigo v.w3 n } else v
            let v := if t4a then { v with n4a := v.n4a + 1, w4a := mejorTestigo v.w4a n } else v
            if t4b then { v with n4b := v.n4b + 1, w4b := mejorTestigo v.w4b n } else v) acc) acc
      | _ => acc) (Array.replicate pares.size ({} : Vistos))
    -- grano, en los dos sentidos, y la salida
    let nom (n : Name) : String := if n.isAnonymous then "-" else toString n
    let fmt (o : Option (Name × Name × Name × String)) : String := match o with
      | some (x, y, z, como) => s!"{x}\t{y}\t{z}\t{como}"
      | none => "-\t-\t-\t-"
    let anc (z : Name) : NameSet := ancTodo.getD z {}
    let desc (z : Name) : NameSet := descTodo.getD z {}
    let anc1 (z : Name) : NameSet := deArray (padres.getD z #[])
    let desc1 (z : Name) : NameSet := deArray (hijos.getD z #[])
    let mut out : Array String := #[]
    for i in [0:pares.size] do
      let (g, a, b) := pares[i]!
      let (A, B) := extremos[i]!
      let gT ← granoDe A B anc desc
      let gTr ← if gT.isSome then pure none else granoDe B A anc desc
      let g1 ← granoDe A B anc1 desc1
      let g1r ← if g1.isSome then pure none else granoDe B A anc1 desc1
      let sentido (f r : Option (Name × Name × Name × String)) : String :=
        if f.isSome then "adelante" else if r.isSome then "atrás" else "no"
      let v := vistos[i]!
      out := out.push (s!"C\t{g}\t{a}\t{b}\t{sentido gT gTr}\t{fmt (gT <|> gTr)}"
        ++ s!"\t{sentido g1 g1r}\t{fmt (g1 <|> g1r)}"
        ++ s!"\t{v.n1}\t{nom v.w1}\t{v.n2}\t{nom v.w2}\t{v.n3}\t{nom v.w3}"
        ++ s!"\t{v.n4a}\t{nom v.w4a}\t{v.n4b}\t{nom v.w4b}")
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList)
    logInfo m!"clases: {pares.size} pares clasificados, {padres.size} estructuras en la jerarquía"
  | _ => throwUnsupportedSyntax

/-! ## El grano, certificado

La relación de grano con UN escalón de `extends` pasó su puerta (02-10-2026:
40,4 % en las dependencias curadas, 3,7 % en los pares que el grafo no une), así
que puede certificar. `afirma_grano "a" "b"` falla si ninguna constante de `b`
necesita una estructura que sea padre o hija directa, por `extends`, de una
estructura de `a`. Es una verdad más débil que la de `afirma` y va con su propio
nombre: nunca se mezclan. -/

initialize jerarquia : IO.Ref (Option (Std.HashMap Name (Array Name) × Std.HashMap Name (Array Name)))
  ← IO.mkRef none

/-- Padres e hijos directos de cada estructura, calculados una vez. -/
def jerarquiaDirecta : CommandElabM (Std.HashMap Name (Array Name) × Std.HashMap Name (Array Name)) := do
  if let some j := (← jerarquia.get) then return j
  let padres := padresDirectos (← getEnv)
  let j := (padres, hijosDirectos padres)
  jerarquia.set (some j)
  return j

syntax (name := afirmaGranoCmd) "afirma_grano " str str : command

@[command_elab afirmaGranoCmd] def elabAfirmaGrano : CommandElab := fun stx => do
  match stx with
  | `(afirma_grano $a:str $b:str) =>
    let den ← denotaciones.get
    let (A', B') := (extremosDe (den.getD a.getString #[]) (den.getD b.getString #[])).getD (#[], #[])
    let (padres, hijos) ← jerarquiaDirecta
    let deArray (xs : Array Name) : NameSet := xs.foldl (fun (s : NameSet) n => s.insert n) {}
    match ← granoDe A' B' (fun z => deArray (padres.getD z #[])) (fun z => deArray (hijos.getD z #[])) with
    | some (x, y, z, como) =>
      veredictos.modify (·.push
        s!"G\tafirmada\t{a.getString}\t{b.getString}\t{x}\t{y}\t{z}\t{como}")
    | none =>
      throwError "la flecha {a.getString} → {b.getString} NO es verdadera en Lean ni a un escalón de grano"
  | _ => throwUnsupportedSyntax

/-! ## El teorema, certificado con su testigo

La relación de teorema pasó su puerta en su forma T4a (02-10-2026: 48,0 % en
las dependencias curadas frente a 3,7 % en un nulo NUEVO de 600 pares): un
teorema cuya conclusión es la propiedad de uno de los dos, que menciona al
otro fuera de los argumentos de instancia, y que está declarado en el
territorio de `b` —el segundo nivel del módulo de una de sus anclas—.
`afirma_teorema "a" "b" "t"` nombra al testigo `t` y Lean comprueba esas tres
cosas cada vez. El tipo de `t` es la proposición que afirma y su prueba ya la
comprobó el kernel: lo que se certifica es que ESE enunciado une a los dos. -/

def cumpleT4a (A B : Array Name) (t : Name) : CommandElabM Bool := do
  let env ← getEnv
  match env.find? t with
  | some (.thmInfo tv) =>
    let (_, hs, c) := partirEnunciado tv.type
    let m2 := (hs.push c).foldl (fun (l : Array Name) e =>
      e.getUsedConstants.foldl (fun l2 u => if l2.contains u then l2 else l2.push u) l) #[]
    let t3 := match c.getAppFn.constName? with
      | some h => (A.contains h && B.any (fun u => m2.contains u))
                  || (B.contains h && A.any (fun u => m2.contains u))
      | none => false
    if !t3 then return false
    let mods := env.allImportedModuleNames
    let modDe (n : Name) : Name := match env.getModuleIdxFor? n with
      | some i => mods[i.toNat]!
      | none => .anonymous
    let mt := modDe t
    return B.any (fun x => (segundoNivel (modDe x)).isPrefixOf mt)
  | _ => return false

syntax (name := afirmaTeoremaCmd) "afirma_teorema " str str str : command

@[command_elab afirmaTeoremaCmd] def elabAfirmaTeorema : CommandElab := fun stx => do
  match stx with
  | `(afirma_teorema $a:str $b:str $t:str) =>
    let den ← denotaciones.get
    let (A', B') := (extremosDe (den.getD a.getString #[]) (den.getD b.getString #[])).getD (#[], #[])
    unless (← cumpleT4a A' B' t.getString.toName) do
      throwError "el teorema {t.getString} ya no une en Lean {a.getString} y {b.getString} (T4a)"
  | _ => throwUnsupportedSyntax

/-! ## Los módulos: lo que Lean ve directamente

Un nodo MODULO se denota por su prefijo de módulo, como un área: `denota_area`
sirve para los dos, porque los dos son conjuntos de módulos. Dos relaciones que
Lean decide sobre módulos, con su puerta en el script:

* CONTIENE, área → módulo: hay módulos importados bajo el prefijo del módulo,
  y todos están bajo algún prefijo del área. Es lo que afirma la jerarquía.
* USADO EN, concepto → conjunto de módulos: alguna declaración de esos módulos
  menciona en su TIPO —el enunciado de un teorema, la firma de una
  definición— una constante que denota al concepto. Se cuenta además cuántas,
  frente a la proporción en toda la biblioteca. -/

def bajo (ps : Array Name) (m : Name) : Bool := ps.any (·.isPrefixOf m)

/-- Contiene: el veredicto y el testigo, un módulo de `M` (dentro de `A` si es
verdadera; fuera, si no lo es). -/
def decidirContiene (A M : String) : CommandElabM (String × String) := do
  let env ← getEnv
  let ars ← areas.get
  let some pa := ars[A]? | return ("sin denotación", "-")
  let some pm := ars[M]? | return ("sin denotación", "-")
  let mut alguno : Option Name := none
  for m in env.allImportedModuleNames do
    if bajo pm m then
      unless bajo pa m do
        return ("sin relación", toString m)
      if alguno.isNone then alguno := some m
  match alguno with
  | some m => return ("verdadera", toString m)
  | none => return ("sin denotación", "-")

/-- `(concepto, nodo)` ↦ cuántas declaraciones de los módulos del nodo
mencionan al concepto en su tipo, y la primera como testigo, con su módulo. -/
initialize usos : IO.Ref (Std.HashMap (String × String) (Nat × Name × Name)) ← IO.mkRef {}
/-- Declaraciones por nodo de módulos. -/
initialize declsPorNodo : IO.Ref (Std.HashMap String Nat) ← IO.mkRef {}
/-- Por concepto, cuántas declaraciones de toda la biblioteca lo mencionan en su
tipo; y cuántas declaraciones hay. -/
initialize usosGlobales : IO.Ref (Std.HashMap String Nat × Nat) ← IO.mkRef ({}, 0)

syntax (name := prepararUsosCmd) "#preparar_usos" : command

@[command_elab prepararUsosCmd] def elabPrepararUsos : CommandElab := fun _ => do
  let env ← getEnv
  let den ← denotaciones.get
  let ars ← areas.get
  let mut duenos : Std.HashMap Name (Array String) := {}
  for (c, ns) in den.toList do
    for n in ns do
      duenos := duenos.insert n ((duenos.getD n #[]).push c)
  let mut porPrefijo : Std.HashMap Name (Array String) := {}
  for (x, ps) in ars.toList do
    for p in ps do
      porPrefijo := porPrefijo.insert p ((porPrefijo.getD p #[]).push x)
  let mods := env.allImportedModuleNames
  -- para cada módulo importado, los nodos cuyo prefijo lo contiene
  let nodosDe : Array (Array String) := mods.map fun m => Id.run do
    let mut r : Array String := #[]
    let mut q := m
    while !q.isAnonymous do
      for x in porPrefijo.getD q #[] do
        unless r.contains x do r := r.push x
      q := q.getPrefix
    return r
  -- una pasada: por declaración, los conceptos que su tipo menciona
  let (u, porNodo, glob, total) := env.constants.fold
    (fun (acc : Std.HashMap (String × String) (Nat × Name × Name) × Std.HashMap String Nat
                × Std.HashMap String Nat × Nat) n ci =>
      if n.isInternal then acc else
      let (u, porNodo, glob, total) := acc
      let cs := ci.type.getUsedConstants.foldl (fun (l : Array String) k =>
        match duenos.get? k with
        | some ds => ds.foldl (fun l2 c => if l2.contains c then l2 else l2.push c) l
        | none => l) #[]
      let glob := cs.foldl (fun g c => g.insert c (g.getD c 0 + 1)) glob
      match env.getModuleIdxFor? n with
      | none => (u, porNodo, glob, total + 1)
      | some i =>
        let xs := nodosDe[i.toNat]!
        let m := mods[i.toNat]!
        let porNodo := xs.foldl (fun p x => p.insert x (p.getD x 0 + 1)) porNodo
        let u := cs.foldl (fun u c => xs.foldl (fun u x =>
          match u.get? (c, x) with
          | some (k, w, wm) => u.insert (c, x) (k + 1, w, wm)
          | none => u.insert (c, x) (1, n, m)) u) u
        (u, porNodo, glob, total + 1))
    (({} : Std.HashMap (String × String) (Nat × Name × Name)), ({} : Std.HashMap String Nat),
     ({} : Std.HashMap String Nat), 0)
  usos.set u
  declsPorNodo.set porNodo
  usosGlobales.set (glob, total)
  logInfo m!"usos: {u.size} pares (concepto, módulos), {total} declaraciones"

/-- Usado en: veredicto (U1), cuántas declaraciones del nodo mencionan al
concepto, cuántas tiene el nodo, cuántas de la biblioteca lo mencionan, cuántas
hay, y el testigo con su módulo. -/
def decidirUso (c M : String) :
    CommandElabM (String × Nat × Nat × Nat × Nat × String × String) := do
  let den ← denotaciones.get
  let ars ← areas.get
  let (glob, total) ← usosGlobales.get
  let kg := glob.getD c 0
  let some ns := den[c]? | return ("sin denotación", 0, 0, kg, total, "-", "-")
  if ns.isEmpty || !ars.contains M then return ("sin denotación", 0, 0, kg, total, "-", "-")
  let n := (← declsPorNodo.get).getD M 0
  match (← usos.get)[(c, M)]? with
  | some (k, w, m) => return ("verdadera", k, n, kg, total, toString w, toString m)
  | none => return ("sin relación", 0, n, kg, total, "-", "-")

/-- U2: la proporción en el nodo es al menos el doble que en la biblioteca, con
al menos 3 declaraciones. Se compara en naturales: `k·T ≥ 2·kg·n`. -/
def usoDenso (k n kg total : Nat) : Bool := k ≥ 3 && n > 0 && k * total ≥ 2 * kg * n

syntax (name := consultaContieneCmd) "consulta_contiene " str str str : command
syntax (name := consultaUsoCmd) "consulta_uso " str str str : command
syntax (name := afirmaContieneCmd) "afirma_contiene " str str : command
syntax (name := afirmaUsoCmd) "afirma_uso " str str : command
syntax (name := afirmaUsoDensoCmd) "afirma_uso_denso " str str : command

@[command_elab consultaContieneCmd] def elabConsultaContiene : CommandElab := fun stx => do
  match stx with
  | `(consulta_contiene $g:str $a:str $m:str) =>
    let (v, w) ← decidirContiene a.getString m.getString
    veredictos.modify (·.push s!"K\t{g.getString}\t{a.getString}\t{m.getString}\t{v}\t{w}")
  | _ => throwUnsupportedSyntax

@[command_elab consultaUsoCmd] def elabConsultaUso : CommandElab := fun stx => do
  match stx with
  | `(consulta_uso $g:str $c:str $m:str) =>
    let (v, k, n, kg, t, w, wm) ← decidirUso c.getString m.getString
    veredictos.modify (·.push
      s!"U\t{g.getString}\t{c.getString}\t{m.getString}\t{v}\t{k}\t{n}\t{kg}\t{t}\t{w}\t{wm}")
  | _ => throwUnsupportedSyntax

@[command_elab afirmaContieneCmd] def elabAfirmaContiene : CommandElab := fun stx => do
  match stx with
  | `(afirma_contiene $a:str $m:str) =>
    let (v, w) ← decidirContiene a.getString m.getString
    unless v == "verdadera" do
      throwError "{m.getString} NO está contenido en Lean en {a.getString}: {v} ({w})"
  | _ => throwUnsupportedSyntax

@[command_elab afirmaUsoCmd] def elabAfirmaUso : CommandElab := fun stx => do
  match stx with
  | `(afirma_uso $c:str $m:str) =>
    let (v, _, _, _, _, _, _) ← decidirUso c.getString m.getString
    unless v == "verdadera" do
      throwError "ninguna declaración de {m.getString} menciona a {c.getString}: {v}"
  | _ => throwUnsupportedSyntax

@[command_elab afirmaUsoDensoCmd] def elabAfirmaUsoDenso : CommandElab := fun stx => do
  match stx with
  | `(afirma_uso_denso $c:str $m:str) =>
    let (_, k, n, kg, t, _, _) ← decidirUso c.getString m.getString
    unless usoDenso k n kg t do
      throwError "{m.getString} no menciona a {c.getString} el doble que la biblioteca: {k} de {n} frente a {kg} de {t}"
  | _ => throwUnsupportedSyntax

/-! ## El triángulo: el carcaj, su transcripción y Mathlib

Del carcaj vivo salen dos caminos hacia Mathlib. El DIRECTO es el de todo este
fichero: Python nombra cada flecha `a → b` y Lean la decide sobre lo que denotan
`a` y `b`. El otro pasa por la TRANSCRIPCIÓN, el carcaj escrito en Lean
(`Verdad/LasDosCategorias.lean`): aquí Lean lee sus propios datos —los nombres
y las flechas de cada orden— y decide cada flecha con la misma denotación.

El triángulo conmuta si los dos caminos dan lo mismo: los objetos de la
transcripción son los del carcaj, sin repetir; cada flecha de la transcripción
tiene el veredicto que le dio el camino directo; y cada flecha que el camino
directo juzgó está en la transcripción, salvo las que la regla del propio orden
deja fuera, declaradas una a una con su motivo. `#triangulo` lo decide y FALLA
si no conmuta, así que `lake build` lo vuelve a decidir en cada compilación. -/

unsafe def leerNombresUnsafe (n : Name) : CommandElabM (List String) := do
  match (← getEnv).evalConst (List String) (← getOptions) n with
  | .ok v => pure v
  | .error e => throwError "no se pudo leer {n}: {e}"

/-- Lee una lista de nombres ya elaborada: la transcripción, o los objetos del
carcaj. -/
@[implemented_by leerNombresUnsafe] opaque leerNombres (n : Name) : CommandElabM (List String)

unsafe def leerAristasUnsafe (n : Name) : CommandElabM (List (Nat × Nat)) := do
  match (← getEnv).evalConst (List (Nat × Nat)) (← getOptions) n with
  | .ok v => pure v
  | .error e => throwError "no se pudo leer {n}: {e}"

/-- Lee las flechas de un orden de la transcripción, como pares de índices. -/
@[implemented_by leerAristasUnsafe] opaque leerAristas (n : Name) : CommandElabM (List (Nat × Nat))

unsafe def leerTernasUnsafe (n : Name) : CommandElabM (List (String × String × String)) := do
  match (← getEnv).evalConst (List (String × String × String)) (← getOptions) n with
  | .ok v => pure v
  | .error e => throwError "no se pudo leer {n}: {e}"

/-- Lee ternas `(a, b, texto)`: lo que dijo el camino directo de cada flecha, o
las flechas declaradas fuera con su motivo. -/
@[implemented_by leerTernasUnsafe] opaque leerTernas (n : Name) : CommandElabM (List (String × String × String))

syntax (name := trianguloCmd) "#triangulo " str ident ident ident ident ident : command

/-- `#triangulo "orden" nombres aristas directo fuera objetos`. -/
@[command_elab trianguloCmd] def elabTriangulo : CommandElab := fun stx => do
  match stx with
  | `(#triangulo $orden:str $ns:ident $ar:ident $dir:ident $exc:ident $obj:ident) =>
    let o := orden.getString
    let nombres ← leerNombres (← resolveGlobalConstNoOverload ns)
    let aristas ← leerAristas (← resolveGlobalConstNoOverload ar)
    let directo ← leerTernas (← resolveGlobalConstNoOverload dir)
    let fuera ← leerTernas (← resolveGlobalConstNoOverload exc)
    let objetos ← leerNombres (← resolveGlobalConstNoOverload obj)
    -- los objetos: los del carcaj, sin repetir
    let mut vistos : Std.HashSet String := {}
    for n in nombres do
      if vistos.contains n then
        throwError "triángulo ({o}): `{n}` se repite en la transcripción"
      vistos := vistos.insert n
    for n in objetos do
      unless vistos.contains n do
        throwError "triángulo ({o}): `{n}` es un objeto del carcaj y no está en la transcripción"
    unless nombres.length == objetos.length do
      throwError "triángulo ({o}): la transcripción tiene {nombres.length} objetos y el carcaj {objetos.length}"
    -- el camino directo, como tabla
    let mut tabla : Std.HashMap (String × String) String := {}
    for (a, b, v) in directo do
      tabla := tabla.insert (a, b) v
    -- cada flecha de la transcripción, decidida otra vez por Lean
    let mut deT : Std.HashSet (String × String) := {}
    let mut cuenta : Std.HashMap String Nat := {}
    for (i, j) in aristas do
      let some a := nombres[i]?
        | throwError "triángulo ({o}): la flecha ({i}, {j}) sale de un índice sin nombre"
      let some b := nombres[j]?
        | throwError "triángulo ({o}): la flecha ({i}, {j}) llega a un índice sin nombre"
      deT := deT.insert (a, b)
      let some v := tabla[(a, b)]?
        | throwError "triángulo ({o}): `{a} → {b}` está en la transcripción y el camino directo no la juzgó"
      let (v', _, _, _) ← decidir a b
      unless v' == v do
        throwError "triángulo ({o}): `{a} → {b}` sale «{v'}» por la transcripción y «{v}» por el camino directo"
      cuenta := cuenta.insert v (cuenta.getD v 0 + 1)
    -- y al revés: lo que el camino directo juzgó está en la transcripción
    let mut nFuera := 0
    for (a, b, _) in directo do
      unless deT.contains (a, b) do
        unless fuera.any (fun (x, y, _) => x == a && y == b) do
          throwError "triángulo ({o}): `{a} → {b}` la juzgó el camino directo y no está en la transcripción"
        nFuera := nFuera + 1
    -- las declaradas fuera lo están de verdad
    for (a, b, _) in fuera do
      if deT.contains (a, b) then
        throwError "triángulo ({o}): `{a} → {b}` se declaró fuera y está en la transcripción"
      unless tabla.contains (a, b) do
        throwError "triángulo ({o}): `{a} → {b}` se declaró fuera y el camino directo no la juzgó"
    let partes := cuenta.toList.map fun (k, n) => s!"{k} {n}"
    let resumen := ", ".intercalate (partes.toArray.qsort (fun a b => a < b)).toList
    logInfo m!"triángulo ({o}) conmuta: {nombres.length} objetos · {aristas.length} flechas, con el mismo veredicto por los dos caminos ({resumen}) · {nFuera} fuera por la regla del orden"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad
