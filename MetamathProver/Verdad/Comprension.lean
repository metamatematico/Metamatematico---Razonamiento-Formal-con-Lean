import Lean

/-!
# Cada concepto en `Cat`: su comprensión y los funtores entre ellas

La semántica categórica de la teoría de tipos dependientes dice que un tipo
dependiente ES un morfismo de presentación (nLab, «categorical semantics of
dependent type theory»: «predicado | familia de conjuntos | morfismo de
presentación | tipo dependiente»). En Mathlib las dos caras están escritas:

* la clase `Group : Type u → Type u` es un tipo dependiente sobre `α : Type u`;
* la categoría empaquetada `GrpCat`, con su olvido `forget GrpCat : GrpCat ⥤ Type`,
  es su morfismo de presentación: sus objetos son los tipos con la estructura.

Un concepto del carcaj se traduce al PAR (clase, categoría) cuando Lean
comprueba que la categoría es la comprensión de la clase: sus objetos llevan la
clase, `X.of α` construye un objeto con cualquier tipo que la lleve, y el olvido
devuelve el portador por definición.

Una flecha «b requiere a» se lee en `Cat` al revés, como un funtor de la
comprensión de `b` en la de `a`, y se distinguen tres maneras de tenerlo:

1. **la misma estructura sobre el mismo portador**: una instancia
   `[CB α] → CA α`. Es lo que ve el orden de clases de Mathlib
   (`Verdad/JerarquiaCategoria.lean`);
2. **un funtor que vive sobre `Type`**: después de él, olvidar da el mismo
   olvido (`F ⋙ forget A = forget B`). Es un mapa fibra a fibra entre tipos
   dependientes; `HasForget₂` lleva esa ecuación como campo (`forget_comp`), y
   son los funtores algebraicos de Lawvere;
3. **un funtor del que no se sabe que viva sobre `Type`**: las unidades de un
   anillo cambian el portador (`Rˣ` no es `R`).

## Qué escriben los comandos

`#volcar_funtores "ruta" ["Ancla", ...]` recorre el entorno y escribe

    K <ancla> <clase|estructura|def|teorema|inductivo|otro|falta> <unaria> <concreta> <universos>
    E <C> <D> <f2|nombrado> <nombre> <sobre> <universos de C> <de D> <del nombre>
    N <constantes recorridas>

`unaria` es 1 si la clase tiene UN argumento explícito, de tipo `Type`, sin
hipótesis de instancia delante, y `fun (α : Type) => (A α : Sort _)` elabora:
un tipo dependiente sobre el contexto `α : Type` y nada más. Con la
elaboración sola pasaban `CategoryTheory.MonObj` y `CategoryTheory.Injective`
(25-10-2026): su argumento es un objeto de una categoría `C`, y Lean tomaba
`C := Type`, así que «monoidal-categories» quedaba denotada por los objetos
monoide de `Type`. Las clases con hipótesis —`CompactSpace X` pide
`[TopologicalSpace X]`— son tipos dependientes sobre un contexto ya extendido
y este censo no las juzga. `concreta` es 1 si el ancla es una constante sin
argumentos y `CategoryTheory.forget A` elabora. Cada `E` es una arista entre
dos categorías concretas cerradas: una instancia `HasForget₂ C D` (`f2`, sobre
`Type` por su campo `forget_comp`) o una definición de tipo `C ⥤ D`
(`nombrado`). Para estas, `sobre` es `rfl` si Lean demuestra
`F ⋙ forget D = forget C` con `Functor.ext` por reflexividad, `no` si no, y
`tope` si se acabaron los latidos antes de decidir. `no` dice que la
reflexividad no lo demostró, no que el funtor cambie el portador. Los
`universos` son cuántos parámetros de universo tiene la constante, para que el
certificado los fije sin ambigüedad.

`#volcar_preguntas "ruta" ["clave=término", ...]` escribe una línea
`R <clave> <si|no|tope|no-parsea>` por término: si elabora sin errores y sin
huecos. Las preguntas las escribe `scripts/carcaj_en_cat.py`.

`afirma_comprension "X" "C"` falla si `X` deja de ser la comprensión de `C`.

`#volcar_usadas "ruta" ["Caso0", ...] ["Nombre", ...]` es para el censo del
paso consulta → Lean (`scripts/censo_de_la_transicion.py`). Recorre las
declaraciones de ESTE fichero que viven bajo esos espacios de nombres y escribe

    D <caso> <declaración> <clase|estructura|teorema|def|inductivo|otro>
    U <caso> <declaración> <T|V> <constante>
    I <constante> <módulo> <clase|estructura|teorema|def|inductivo|otro|falta> <instancia> <proyección>

`T` si la constante aparece en el tipo de la declaración —el enunciado—, `V`
si aparece en su valor —la prueba o el cuerpo—; las del propio caso no se
cuentan. Hay una línea `I` por constante usada y por cada nombre de la segunda
lista, para saber en qué módulo vive y si existe (`falta`). `instancia` y
`proyección` son 1 o 0: con ellas el script aparta lo que la elaboración mete
en el enunciado sin que el modelo lo nombrara.

Las preguntas se hacen a nivel de comando a propósito: en `TermElabM` un
`try/catch` no atrapa el agotamiento de latidos (`Core.tryCatch`), y una sola
comprobación de igualdad definicional que no termina tumbaría el volcado. Los
mensajes de cada pregunta se apartan y se descartan: un error dentro de una
pregunta es su respuesta, no un error del programa.
-/

open Lean Meta Elab Term Command

namespace MetamathProver.Verdad.Comprension

/-- Los latidos (en miles, como la opción `maxHeartbeats`) de cada pregunta. -/
def latidosPorPregunta : Nat := 400000

/-- ¿Elabora el término? `si`, `no`, `tope` o `no-parsea`. -/
def preguntar (texto : String) (latidos : Nat := latidosPorPregunta) :
    CommandElabM String := do
  match Parser.runParserCategory (← getEnv) `term texto with
  | .error _ => return "no-parsea"
  | .ok stx =>
    let antes := (← get).messages
    modify fun s => { s with messages := {} }
    let r ← try
        liftTermElabM <| withCurrHeartbeats <|
          withTheReader Core.Context (fun c => { c with maxHeartbeats := latidos * 1000 }) do
            let e ← withoutErrToSorry <| elabTerm stx none
            synthesizeSyntheticMVarsNoPostponing
            let e ← instantiateMVars e
            return if e.hasSorry then "no" else "si"
      catch ex =>
        pure (if ex.isRuntime then "tope" else "no")
    let errores := (← get).messages.hasErrors
    modify fun s => { s with messages := antes }
    return if r == "si" && errores then "no" else r

/-- Qué es la constante `n` para el informe. -/
def claseDe (env : Environment) (n : Name) : String :=
  if isClass env n then "clase" else if isStructure env n then "estructura" else
  match env.find? n with
  | some (.thmInfo _) => "teorema"
  | some (.defnInfo _) => "def"
  | some (.inductInfo _) => "inductivo"
  | some _ => "otro"
  | none => "falta"

/-- Cuántos parámetros de universo tiene la constante `n`. -/
def universos (env : Environment) (n : Name) : Nat :=
  ((env.find? n).map (·.levelParams.length)).getD 0

/-- La constante de una expresión que no es más que una constante con sus
universos. -/
def cerrada? (e : Expr) : Option Name :=
  match e.consumeMData with
  | .const n _ => some n
  | _ => none

/-- ¿Es `n` una clase sobre `α : Type` y nada más? Un solo argumento explícito,
que es un tipo, y ninguna hipótesis de instancia. -/
def esClaseSobreTipo (n : Name) : MetaM Bool := do
  let some ci := (← getEnv).find? n | return false
  forallTelescopeReducing ci.type fun xs _ => do
    let mut explicitos := #[]
    for x in xs do
      let bi ← x.fvarId!.getBinderInfo
      if bi == .instImplicit then return false
      if bi == .default then explicitos := explicitos.push x
    let #[x] := explicitos | return false
    return (← whnf (← inferType x)).isSort

/-- Las posiciones de los argumentos explícitos de la constante `c`. -/
def explicitos (c : Name) : MetaM (Array Nat) := do
  let some ci := (← getEnv).find? c | return #[]
  forallTelescopeReducing ci.type fun xs _ => do
    let mut out := #[]
    for i in [0:xs.size] do
      if (← xs[i]!.fvarId!.getBinderInfo) == .default then out := out.push i
    return out

/-- Los dos primeros argumentos explícitos de `t = c a₀ a₁ …`, si son constantes
cerradas. -/
def extremos (posiciones : Array Nat) (t : Expr) : Option (Name × Name) := do
  let args := t.getAppArgs
  let i ← posiciones[0]?
  let j ← posiciones[1]?
  let a ← args[i]?
  let b ← args[j]?
  return (← cerrada? a, ← cerrada? b)

syntax (name := volcarFuntoresCmd) "#volcar_funtores " str " [" str,* "]" : command

@[command_elab volcarFuntoresCmd] def elabVolcarFuntores : CommandElab := fun stx => do
  match stx with
  | `(#volcar_funtores $ruta:str [$as:str,*]) =>
    let env ← getEnv
    let mut out : Array String := #[]
    -- las anclas: qué son, si son clases de un argumento y si son categorías
    -- concretas cerradas
    for a in as.getElems do
      let n := a.getString.toName
      let clase := claseDe env n
      let unaria ← if clase == "clase" && (← liftTermElabM (esClaseSobreTipo n)) then
          (· == "si") <$> preguntar s!"fun (α : Type) => ({n} α : Sort _)"
        else pure false
      let sinArgs := match env.find? n with
        | some ci => !ci.type.isForall
        | none => false
      let concreta ← if sinArgs then
          (· == "si") <$> preguntar s!"CategoryTheory.forget {n}"
        else pure false
      out := out.push s!"K\t{n}\t{clase}\t{if unaria then 1 else 0}\t{if concreta then 1 else 0}\t{universos env n}"
    -- las aristas entre categorías cerradas
    let propio (n : Name) : Bool := match env.getModuleIdxFor? n with
      | some i => (env.allImportedModuleNames[i]?.map (·.getRoot == `MetamathProver)).getD false
      | none => true
    let pf2 ← liftTermElabM <| explicitos `CategoryTheory.HasForget₂
    let pfun ← liftTermElabM <| explicitos `CategoryTheory.Functor
    let (aristas, total) := env.constants.fold
      (fun (acc : Array (Name × Name × String × Name) × Nat) n ci =>
        if n.isInternal || propio n || ci.type.isForall then (acc.1, acc.2 + 1) else
        let t := ci.type.consumeMData
        match t.getAppFn with
        | .const `CategoryTheory.HasForget₂ _ =>
          match extremos pf2 t with
          | some (c, d) => (acc.1.push (c, d, "f2", n), acc.2 + 1)
          | none => (acc.1, acc.2 + 1)
        | .const `CategoryTheory.Functor _ =>
          match ci, extremos pfun t with
          | .defnInfo _, some (c, d) => (acc.1.push (c, d, "nombrado", n), acc.2 + 1)
          | _, _ => (acc.1, acc.2 + 1)
        | _ => (acc.1, acc.2 + 1))
      (#[], 0)
    -- solo entre categorías concretas: sin olvido no hay «sobre Type»
    let mut concretas : Std.HashMap Name Bool := {}
    for (c, d, _, _) in aristas do
      for x in [c, d] do
        unless concretas.contains x do
          concretas := concretas.insert x ((← preguntar s!"CategoryTheory.forget {x}") == "si")
    for (c, d, tipo, n) in aristas do
      unless concretas.getD c false && concretas.getD d false do continue
      let sobre ← if tipo == "f2" then pure "f2" else
        preguntar s!"(CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl) : CategoryTheory.Functor.comp {n} (CategoryTheory.forget {d}) = CategoryTheory.forget {c})"
      let sobre := if sobre == "si" then "rfl" else sobre
      out := out.push s!"E\t{c}\t{d}\t{tipo}\t{n}\t{sobre}\t{universos env c}\t{universos env d}\t{universos env n}"
    out := out.push s!"N\t{total}"
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList ++ "\n")
    logInfo m!"funtores: {as.getElems.size} anclas, {aristas.size} aristas entre categorías cerradas, {total} constantes recorridas"
  | _ => throwUnsupportedSyntax

syntax (name := volcarPreguntasCmd) "#volcar_preguntas " str " [" str,* "]" : command

@[command_elab volcarPreguntasCmd] def elabVolcarPreguntas : CommandElab := fun stx => do
  match stx with
  | `(#volcar_preguntas $ruta:str [$ps:str,*]) =>
    let mut out : Array String := #[]
    let mut cuenta : Std.HashMap String Nat := {}
    for p in ps.getElems do
      match p.getString.splitOn "=" with
      | clave :: resto =>
        let r ← preguntar ("=".intercalate resto)
        cuenta := cuenta.insert r (cuenta.getD r 0 + 1)
        out := out.push s!"R\t{clave}\t{r}"
      | [] => throwError "pregunta mal formada: {p.getString}"
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList ++ "\n")
    logInfo m!"preguntas: {ps.getElems.size} · {cuenta.toList}"
  | _ => throwUnsupportedSyntax

/-- Las preguntas de la comprensión de la clase `c` por la categoría `x`, en
grupos: cada grupo se cumple si se cumple una de sus preguntas.

1. los objetos llevan la clase, sobre su portador. La síntesis de instancias
   no despliega `(forget x).obj y` —probado el 25-10-2026: así preguntada,
   `GrpCat` no llevaba `Group`—, así que se pregunta sobre la coerción a tipo
   y, si la categoría no la tiene, sobre `ToType`;
2. `x.of α` es un objeto para todo tipo con la clase;
3. y el olvido le devuelve su portador por definición. -/
def preguntasDeComprension (x c : Name) : List (List String) :=
  [[s!"fun (y : {x}) => (inferInstance : {c} y)",
    s!"fun (y : {x}) => (inferInstance : {c} (CategoryTheory.ToType y))"],
   [s!"fun (α : Type) [inst : {c} α] => ({x}.of α : {x})"],
   [s!"fun (α : Type) [inst : {c} α] => (rfl : (CategoryTheory.forget {x}).obj ({x}.of α) = α)"]]

syntax (name := afirmaComprensionCmd) "afirma_comprension " str str : command

@[command_elab afirmaComprensionCmd] def elabAfirmaComprension : CommandElab := fun stx => do
  match stx with
  | `(afirma_comprension $x:str $c:str) =>
    let (xn, cn) := (x.getString.toName, c.getString.toName)
    for grupo in preguntasDeComprension xn cn do
      let mut alguna := false
      for q in grupo do
        if (← preguntar q) == "si" then alguna := true
      unless alguna do
        throwError "{xn} ya no es la comprensión de {cn}: no se cumple ninguna de {grupo}"
  | _ => throwUnsupportedSyntax

/-- El módulo donde se declaró `n`; `?` si es de este mismo fichero o no existe. -/
def moduloDe (env : Environment) (n : Name) : String :=
  match env.getModuleIdxFor? n with
  | some i => (env.allImportedModuleNames[i]?.map toString).getD "?"
  | none => "?"

syntax (name := volcarUsadasCmd)
  "#volcar_usadas " str " [" str,* "]" " [" str,* "]" : command

@[command_elab volcarUsadasCmd] def elabVolcarUsadas : CommandElab := fun stx => do
  match stx with
  | `(#volcar_usadas $ruta:str [$cs:str,*] [$xs:str,*]) =>
    let env ← getEnv
    let casos := cs.getElems.map (·.getString.toName)
    let delCaso (n : Name) : Option Name := casos.find? (·.isPrefixOf n)
    -- solo las declaraciones de este fichero (la segunda etapa del entorno)
    let decls := env.constants.foldStage2
      (fun (acc : Array (Name × Name × ConstantInfo)) n ci =>
        if n.isInternal then acc else
        match delCaso n with
        | some c => acc.push (c, n, ci)
        | none => acc) #[]
    let decls := decls.qsort (fun a b => Name.lt a.2.1 b.2.1)
    let mut out : Array String := #[]
    let mut vistas : Std.HashSet Name := {}
    for (c, n, ci) in decls do
      out := out.push s!"D\t{c}\t{n}\t{claseDe env n}"
      for (rol, e?) in [("T", some ci.type), ("V", ci.value?)] do
        let some e := e? | continue
        for k in e.getUsedConstants.qsort Name.lt do
          if (delCaso k).isSome then continue
          out := out.push s!"U\t{c}\t{n}\t{rol}\t{k}"
          vistas := vistas.insert k
    for x in xs.getElems do
      vistas := vistas.insert x.getString.toName
    for k in vistas.toArray.qsort Name.lt do
      let inst := if isInstanceCore env k then 1 else 0
      let proy := if (env.getProjectionFnInfo? k).isSome then 1 else 0
      out := out.push s!"I\t{k}\t{moduloDe env k}\t{claseDe env k}\t{inst}\t{proy}"
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList ++ "\n")
    logInfo m!"usadas: {decls.size} declaraciones de {casos.size} casos, {vistas.size} constantes descritas"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad.Comprension
