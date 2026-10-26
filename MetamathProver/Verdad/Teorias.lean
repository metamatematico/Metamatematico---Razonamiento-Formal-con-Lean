import Lean

/-!
# La teoría de cada concepto, leída de Mathlib

Un concepto del carcaj se denota por constantes de Lean (`Verdad/Relaciones.lean`).
Cuando una de ellas es una clase o una estructura, Lean sabe cuál es su TEORÍA:
la firma y los axiomas son sus campos, y los teoremas de la teoría son los que
valen para toda instancia.

## Axiomas

Se leen del constructor plano de la estructura (`S.mk._flat_ctor`): un
argumento por campo, los heredados por `extends` incluidos y en orden, y el
tipo de cada uno se refiere a los anteriores como variables. Cada campo es:

* **un dato o una proposición.** `mul : G → G → G` es una operación de la
  firma; `mul_assoc : ∀ a b c, a * b * c = a * (b * c)` es una proposición.
* **algo que hay que dar o algo que Mathlib cierra solo**, con la táctica de su
  `autoParam` o con su valor por defecto. Y aquí hay dos cosas distintas que
  Mathlib escribe igual:
  - `npow_zero : ∀ x, npow 0 x = 1 := by intros; rfl` vale POR DEFINICIÓN de
    `npow`, una operación derivada con su valor por defecto. Es una
    especificación de implementación: está para que la potencia, la resta o la
    división tengan la igualdad definicional que conviene.
  - `id_comp : 𝟙 X ≫ f = f := by cat_disch` es un axioma de categoría: Mathlib
    intenta probarlo solo, pero sigue siendo un axioma.

  La diferencia la dice la táctica: lo que Mathlib cierra por reflexividad
  (`rfl`) es especificación; lo demás, axioma. Medido el 23-10-2026: con la
  regla «todo lo que se cierra solo es implementación» se perdían los axiomas de
  las categorías, de los funtores, de las monoidales y de los grafos simples, y
  con «depende de un dato con valor por defecto» se perdían
  `associator_naturality` y los invariantes de `Rat`. La regla de `rfl` deja dos
  compatibilidades como axiomas de más (`edist_dist`, que se cierra con un lema,
  y `tensorHom_def`, con `cat_disch`), y es el error barato: sobra una
  compatibilidad en vez de faltar un axioma.

Los AXIOMAS de la teoría son sus proposiciones que no son especificación. Para
`Group`: `mul_assoc`, `one_mul`, `mul_one` e `inv_mul_cancel`, con la clase de la
que viene cada uno (`findField?`): `mul_assoc` de `Semigroup`, `inv_mul_cancel`
del propio `Group`.

## Teoremas

* **La fibra**: los teoremas cuyo ENUNCIADO menciona una constante del ancla,
  la misma regla que `#volcar_verdad`. Solo el enunciado: por la irrelevancia
  de las pruebas, lo que un teorema dice está entero en su tipo.
* **Los de la teoría**: los de la fibra que toman como hipótesis de instancia
  una clase del ancla —`[Group G]`—, es decir, los que valen en todo modelo.

Lema, teorema y corolario no son clases de declaración de Lean: `lemma` es una
macro de Mathlib que se expande a `theorem` («para teoremas menos
importantes»), y «corolario» no existe. Lo que Lean sí conserva es dónde se
declaró cada teorema y su docstring; con eso `scripts/teorias_en_lean.py` lee en
el fuente la palabra que eligió el autor de Mathlib.

## Qué escriben los comandos

`#volcar_teorias "ruta" ["concepto=Ancla1,Ancla2", ...]` escribe

    K <ancla> <clase|estructura|def|teorema|inductivo|otro|falta>
    E <ancla> <enunciado>          si el ancla es un teorema
    C <ancla> <campo> <axioma|especificacion|operacion|derivada|?> <clase de origen> <cierre> <enunciado>
    T <teorema> <fibra> <teoria> <módulo> <l0> <c0> <l1> <c1> <doc>
    N <teoremas recorridos>

donde `cierre` es la táctica o el valor con que Mathlib cierra el campo (vacío
si hay que darlo siempre), `fibra` y `teoria` son conceptos separados por
comas, `l0 c0` el principio de la declaración y `l1 c1` el de su nombre en el
fuente, y `doc` vale 0 sin docstring, 1 con docstring y 2 si el docstring dice
«corollary».

`afirma_axiomas "Clase" ["axioma", ...]` falla si los axiomas de la clase ya no
son esos: si Mathlib los cambia debajo, la compilación lo dice con su nombre.
-/

open Lean Meta Elab Command

namespace MetamathProver.Verdad.Teorias

/-- Un campo de una estructura, con lo que Lean sabe de él. -/
structure Campo where
  nombre : Name
  /-- `some true` si es una proposición, `some false` si es un dato, `none`
  si Lean no pudo leer su tipo. -/
  esProp : Option Bool
  /-- La estructura que lo declara, siguiendo `extends`. -/
  origen : Name
  /-- Con qué lo cierra Mathlib si quien construye la instancia no lo da: la
  táctica de su `autoParam` o la cabeza de su valor por defecto. Vacío si hay
  que darlo siempre. -/
  cierre : String
  /-- Una proposición que Mathlib cierra por reflexividad: vale por la
  definición de una operación derivada (`npow_zero`). -/
  porDefinicion : Bool
  /-- Un dato del que depende una de esas proposiciones: una operación
  derivada (`npow`). -/
  derivado : Bool
  enunciado : String

/-- axioma, especificación, operación o derivada. -/
def Campo.clase (c : Campo) : String :=
  match c.esProp with
  | some true => if c.porDefinicion then "especificacion" else "axioma"
  | some false => if c.derivado then "derivada" else "operacion"
  | none => "?"

/-- Una línea: los saltos y los espacios repetidos de la impresión, fuera. -/
def enUnaLinea (s : String) : String :=
  " ".intercalate ((s.replace "\n" " ").splitOn " " |>.filter (· ≠ ""))

/-- Las cadenas de una sintaxis citada: los átomos de una táctica. -/
partial def cadenas : Expr → Array String
  | .lit (.strVal s) => #[s]
  | .app f a => cadenas f ++ cadenas a
  | .lam _ d b _ => cadenas d ++ cadenas b
  | .forallE _ d b _ => cadenas d ++ cadenas b
  | .letE _ t v b _ => cadenas t ++ cadenas v ++ cadenas b
  | .mdata _ e => cadenas e
  | _ => #[]

partial def sinLambdas : Expr → Expr
  | .lam _ _ b _ => sinLambdas b
  | .mdata _ e => sinLambdas e
  | e => e

/-- Lo que en la sintaxis citada de una táctica no es su nombre. -/
def ruido : List String :=
  ["Lean", "Parser", "Tactic", "Term", "tacticSeq", "tacticSeq1Indented", "null", ";",
   "intro", "intros", "optConfig", "app", "hole", "by", "exact"]

/-- Con qué cierra Mathlib el campo `f` de `n` si no se da, y si es por
reflexividad. `t` es su tipo en el constructor plano, con su `autoParam`. -/
def cierreDe (env : Environment) (orden : Array Name) (n f : Name) (t : Expr) :
    String × Bool :=
  let tactica : Option (Array String) :=
    if t.isAppOfArity ``autoParam 2 then
      let stx := t.appArg!
      some (cadenas (((stx.constName? >>= env.find?) >>= (·.value?)).getD stx))
    else
      ((orden.findSome? (fun s => getAutoParamFnForField? env s f) >>= env.find?)
        >>= (·.value?)).map cadenas
  match tactica with
  | some ts =>
    let porRfl := ts.contains "tacticRfl" || ts.contains "rfl"
    let nombre := (ts.filter (fun s => !ruido.contains s && s.length > 1)).back?.getD "?"
    (if porRfl then "rfl" else nombre, porRfl)
  | none =>
    let d := (getEffectiveDefaultFnForField? env n f) <|>
      orden.findSome? (fun s => getDefaultFnForField? env s f)
    match (d >>= env.find?) >>= (·.value?) with
    | some v =>
      let cabeza := (sinLambdas v).getAppFn.constName?
      let porRfl := cabeza == some ``rfl || cabeza == some ``Eq.refl ||
                    cabeza == some ``Iff.rfl || cabeza == some ``HEq.refl
      (if porRfl then "rfl" else toString (cabeza.getD `valor), porRfl)
    | none => ("", false)

/-- Los campos de la estructura `n`, leídos de su constructor plano. Vacío si no
es una estructura o si no lo tiene. -/
def camposDe (n : Name) : MetaM (Array Campo) := do
  let env ← getEnv
  unless isStructure env n do return #[]
  let ctor := getStructureCtor env n
  let some fci := env.find? (mkFlatCtorOfStructCtorName ctor.name) | return #[]
  let orden ← getStructureResolutionOrder n
  let nombres := getStructureFieldsFlattened env n (includeSubobjectFields := false)
  forallTelescope fci.type fun xs _ => do
    let campos := xs.extract ctor.numParams xs.size
    if campos.size != nombres.size then return #[]
    let mut filas : Array (Name × Expr × Option Bool × String × Bool) := #[]
    for (x, f) in campos.zip nombres do
      let t ← inferType x
      let p ← try some <$> isProp t catch _ => pure none
      let (cierre, porRfl) := cierreDe env orden n f t
      filas := filas.push (f, t, p, cierre, porRfl && p == some true)
    -- el dato que especifica una proposición cerrada por reflexividad es el
    -- ÚLTIMO de los que menciona: `npow_succ` menciona `mul` y `npow`, y
    -- especifica `npow`. Marcar todos los mencionados hacía de `mul`, `one` e
    -- `inv` operaciones derivadas de `Group` (23-10-2026)
    let mut derivados : Array FVarId := #[]
    for i in [0:filas.size] do
      let (_, t, _, _, porDef) := filas[i]!
      if !porDef then continue
      let mut sujeto : Option FVarId := none
      for j in [0:i] do
        let (_, _, pj, _, _) := filas[j]!
        if pj == some false && t.containsFVar campos[j]!.fvarId! then
          sujeto := some campos[j]!.fvarId!
      if let some s := sujeto then derivados := derivados.push s
    -- EL ENUNCIADO, A TRAVÉS DE LA PROYECCIÓN. En el constructor plano los
    -- campos son variables y Lean imprime `inv a * a = 1`; leído como campo de
    -- una instancia `self`, con la notación de siempre: `a⁻¹ * a = 1`. Si no se
    -- puede proyectar, el del constructor plano.
    let some sci := env.find? n | return #[]
    let s := mkAppN (mkConst n (sci.levelParams.map mkLevelParam)) (xs.extract 0 ctor.numParams)
    withLocalDeclD `self s fun self => do
      let mut out := #[]
      for (x, (f, t, p, cierre, porDef)) in campos.zip filas do
        let tipo ← try inferType (← mkProjection self f) catch _ => pure t.cleanupAnnotations
        out := out.push { nombre := f, esProp := p, origen := (findField? env n f).getD n,
                          cierre, porDefinicion := porDef,
                          derivado := p == some false && derivados.contains x.fvarId!,
                          enunciado := enUnaLinea (toString (← ppExpr tipo)) }
      return out

/-- Los axiomas de la teoría de `n`, en orden alfabético. -/
def axiomasDe (n : Name) : MetaM (Array Name) := do
  let cs := (← camposDe n).filter (·.clase == "axioma")
  return (cs.map (·.nombre)).qsort (·.toString < ·.toString)

/-- Qué es la constante `n` para el informe. -/
def claseDe (env : Environment) (n : Name) : String :=
  if isClass env n then "clase" else if isStructure env n then "estructura" else
  match env.find? n with
  | some (.thmInfo _) => "teorema"
  | some (.defnInfo _) => "def"
  | some (.inductInfo _) => "inductivo"
  | some _ => "otro"
  | none => "falta"

/-- Las clases de las hipótesis de instancia del principio del enunciado:
`∀ {G} [Group G], …` da `Group`. -/
partial def clasesDeInstancia : Expr → Array Name
  | .forallE _ d b bi =>
    let resto := clasesDeInstancia b
    if bi == .instImplicit then
      match d.getAppFn.constName? with
      | some c => resto.push c
      | none => resto
    else resto
  | .mdata _ e => clasesDeInstancia e
  | _ => #[]

def moduloDe (env : Environment) (n : Name) : String :=
  match env.getModuleIdxFor? n with
  | some i => (env.allImportedModuleNames[i]?.map toString).getD "?"
  | none => "?"

syntax (name := volcarTeoriasCmd) "#volcar_teorias " str " [" str,* "]" : command

@[command_elab volcarTeoriasCmd] def elabVolcarTeorias : CommandElab := fun stx => do
  match stx with
  | `(#volcar_teorias $ruta:str [$cs:str,*]) =>
    let env ← getEnv
    -- concepto -> anclas, y ancla -> conceptos que denota
    let mut duenos : Std.HashMap Name (Array String) := {}
    let mut anclas : Array Name := #[]
    for c in cs.getElems do
      match c.getString.splitOn "=" with
      | [concepto, lista] =>
        for a in lista.splitOn "," do
          let n := a.toName
          duenos := duenos.insert n ((duenos.getD n #[]).push concepto)
          unless anclas.contains n do anclas := anclas.push n
      | _ => throwError "entrada mal formada: {c.getString}"
    let mut out : Array String := #[]
    for a in anclas do
      out := out.push s!"K\t{a}\t{claseDe env a}"
      -- un ancla que es un teorema es ella misma un enunciado de la teoría:
      -- los axiomas de ZFC, en Mathlib, son teoremas sobre el modelo `ZFSet`
      if let some (.thmInfo tv) := env.find? a then
        let e ← liftTermElabM <| return enUnaLinea (toString (← ppExpr tv.type))
        out := out.push s!"E\t{a}\t{e}"
      for c in ← liftTermElabM (camposDe a) do
        out := out.push s!"C\t{a}\t{c.nombre}\t{c.clase}\t{c.origen}\t{c.cierre}\t{c.enunciado}"
    -- los teoremas del propio proyecto no cuentan: la estructura auxiliar de
    -- un instrumento genera `mk.sizeOf_spec`, que menciona ℕ, y no es un
    -- teorema de Mathlib (`#volcar_verdad` contaba tres de `Vistos`)
    let propio (n : Name) : Bool := match env.getModuleIdxFor? n with
      | some i => (env.allImportedModuleNames[i]?.map (·.getRoot == `MetamathProver)).getD false
      | none => true
    -- la fibra y la teoría de cada concepto, teorema a teorema: primero una
    -- pasada pura por el entorno, y solo para los que caen en alguna fibra se
    -- busca dónde se declararon y su docstring
    let (enFibra, total) := env.constants.fold
      (fun (acc : Array (Name × Array String × Array String) × Nat) n ci =>
        if n.isInternal || propio n then acc else
        match ci with
        | .thmInfo tv =>
          let fibra := tv.type.getUsedConstants.foldl (fun (l : Array String) u =>
            (duenos.getD u #[]).foldl (fun l2 d => if l2.contains d then l2 else l2.push d) l) #[]
          if fibra.isEmpty then (acc.1, acc.2 + 1) else
          let teoria := (clasesDeInstancia tv.type).foldl (fun (l : Array String) k =>
            if !isClass env k then l else
            (duenos.getD k #[]).foldl (fun l2 d => if l2.contains d then l2 else l2.push d) l) #[]
          (acc.1.push (n, fibra, teoria), acc.2 + 1)
        | _ => acc)
      (#[], 0)
    let lineas ← liftTermElabM do
      let mut ls : Array String := #[]
      for (n, fibra, teoria) in enFibra do
        let (l0, c0, l1, c1) := match ← findDeclarationRanges? n with
          | some r => (r.range.pos.line, r.range.pos.column,
                       r.selectionRange.pos.line, r.selectionRange.pos.column)
          | none => (0, 0, 0, 0)
        let doc := match ← findDocString? env n with
          | some s => if (s.toLower.splitOn "corollary").length > 1 then 2 else 1
          | none => 0
        ls := ls.push s!"T\t{n}\t{",".intercalate fibra.toList}\t{",".intercalate teoria.toList}\t{moduloDe env n}\t{l0}\t{c0}\t{l1}\t{c1}\t{doc}"
      return ls
    out := out ++ lineas
    out := out.push s!"N\t{total}"
    liftTermElabM <| IO.FS.writeFile ruta.getString ("\n".intercalate out.toList ++ "\n")
    logInfo m!"teorías: {anclas.size} anclas, {total} teoremas recorridos, {enFibra.size} en alguna fibra"
  | _ => throwUnsupportedSyntax

syntax (name := afirmaAxiomasCmd) "afirma_axiomas " str " [" str,* "]" : command

@[command_elab afirmaAxiomasCmd] def elabAfirmaAxiomas : CommandElab := fun stx => do
  match stx with
  | `(afirma_axiomas $n:str [$xs:str,*]) =>
    let nombre := n.getString.toName
    let esperados := (xs.getElems.map (·.getString.toName)).qsort (·.toString < ·.toString)
    let reales ← liftTermElabM <| axiomasDe nombre
    unless reales == esperados do
      throwError "los axiomas de {nombre} ya no son los certificados: Lean da {reales}, el certificado dice {esperados}"
  | _ => throwUnsupportedSyntax

end MetamathProver.Verdad.Teorias
