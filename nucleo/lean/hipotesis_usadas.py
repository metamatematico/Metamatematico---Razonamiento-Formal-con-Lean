# -*- coding: utf-8 -*-
"""Qué hipótesis usó de verdad cada prueba de un fichero de Lean: se lo dice Lean.

POR QUÉ (19-12-2026)
--------------------
El revisor de pruebas monta cada paso como una declaración con lo que tiene delante:
las hipótesis del enunciado, lo que la prueba cita, los pasos anteriores… y los hechos
que el propio sistema escribió al traducir el texto. Todo entra como ARGUMENTO, así que
la auditoría de axiomas sale limpia aunque la prueba se apoye en un hecho que no dice
la persona y que nadie demostró. Saber que la declaración compila no dice en qué se
apoya; lo dice el TÉRMINO de la prueba, y ese solo lo tiene Lean.

LA ORDEN
--------
`ORDEN` va al final del fichero, detrás de todo lo demás, y de cada teorema dice qué
argumentos suyos que son proposiciones hacen falta en su prueba, por su sitio:

    NLE-HIP   teorema := OK|SORRY [COTA] | [sitio:nombre, …]
    NLE-HIP-FIN

EL SITIO, Y NO SOLO EL NOMBRE. Un `∀ h1 : …` de la propia proposición también es un
argumento y puede llamarse igual que una hipótesis de delante. Con el sitio se sabe cuál.

CÓMO LO SABE: RECORTA LA PRUEBA Y SE LA DA AL NÚCLEO. Que una hipótesis aparezca en el
término no quiere decir que haga falta: `subst`, una inducción o un `match` ARRASTRAN las
que hablan de lo que tocan, las use alguien después o no. Así que se recorta:
  · un `have` que nadie usa, y lo que se pasa a una función o a un lema que no lo usa;
  · la hipótesis arrastrada que ninguna rama usa (y en una inducción, también lo que se le
    daba a la hipótesis de inducción);
  · al partir en casos, si una rama no usa lo que sale de partir y lo que se demuestra no
    depende de ello, esa rama ya es la prueba.
Esos pasos se reconocen por su FORMA —lo que demuestran es uno de sus argumentos—, no por
una lista de nombres. Y lo que queda no se da por bueno sin más: se monta el MISMO teorema
sin las hipótesis que sobran y lo comprueba el núcleo de Lean. Si no lo acepta, sale
`COTA`: todas las que aparecen en la prueba.

En los dos casos, lo que NO sale en la lista no hace falta, y eso está comprobado. Lo que sí
sale lo usa ESTA prueba: otra podría no usarlo.

Si la marca final no llega, la lectura no se hizo y `leer` lo dice. Que falle no cambia
ningún veredicto: decide qué se puede decir de cada paso, no qué está comprobado.

Probado en Lean v4.29.0-rc4 (tests/test_hipotesis_usadas.py trae los casos).
"""
from __future__ import annotations

import re

MARCA = "NLE-HIP"
MARCA_FIN = "NLE-HIP-FIN"

ORDEN = r"""
namespace NleHip
open Lean Meta

/-- quita hasta `k` lambdas de delante: lo que queda y los tipos de las que quitó -/
partial def lambdas (e : Expr) (k : Nat) (ts : Array Expr := #[]) : Expr × Array Expr :=
  match e with
  | .mdata _ a => lambdas a k ts
  | .lam _ t b _ => if k == 0 then (e, ts) else lambdas b (k - 1) (ts.push t)
  | _ => (e, ts)

/-- lo mismo con los `∀` -/
partial def foralls (e : Expr) (k : Nat) (ts : Array Expr := #[]) : Expr × Array Expr :=
  match e with
  | .mdata _ a => foralls a k ts
  | .forallE _ t b _ => if k == 0 then (e, ts) else foralls b (k - 1) (ts.push t)
  | _ => (e, ts)

/-- Un eliminador, reconocido por su FORMA y no por su nombre: lo que demuestra es uno de
sus argumentos (el motivo), que en los demás solo sale como conclusión de las ramas. -/
structure Forma where
  aridad : Nat
  motivo : Nat
  indices : Nat
  nivel : Level
  /-- de cada rama: su sitio, cuántas variables trae y cuáles son hipótesis de inducción
  (con cuántas variables cada una) -/
  ramas : Array (Nat × Nat × Array (Nat × Nat))
  deriving Inhabited

/-- ¿es `t` un `∀ …, motivo …` que no nombra al motivo (la variable `m`) en otro sitio? -/
def concluye (t : Expr) (m : Nat) : Bool := Id.run do
  let (fin, ts) := foralls t 100000
  let .bvar i := fin.getAppFn | return false
  if i != m + ts.size then return false
  for j in [0:ts.size] do
    if ts[j]!.hasLooseBVar (m + j) then return false
  return !(fin.getAppArgs.any (·.hasLooseBVar (m + ts.size)))

def forma (ci : ConstantInfo) : Option Forma := Id.run do
  let (fin, ts) := foralls ci.type 100000
  let .bvar i := fin.getAppFn | return none
  if i ≥ ts.size || fin.getAppArgs.any (·.hasLooseBVar i) then return none
  let p := ts.size - 1 - i
  let (s, idx) := foralls ts[p]! 100000
  let .sort nivel := s | return none
  let mut ramas := #[]
  for k in [p+1:ts.size] do
    let m := k - 1 - p
    if !ts[k]!.hasLooseBVar m then continue
    let (c, ys) := foralls ts[k]! 100000
    let .bvar j := c.getAppFn | return none
    if j != m + ys.size || c.getAppArgs.any (·.hasLooseBVar (m + ys.size)) then return none
    let mut his := #[]
    for q in [0:ys.size] do
      if ys[q]!.hasLooseBVar (m + q) then
        if !(concluye ys[q]! (m + q)) then return none
        his := his.push (q, (foralls ys[q]! 100000).2.size)
    ramas := ramas.push (k, ys.size, his)
  return some { aridad := ts.size, motivo := p, indices := idx.size, nivel, ramas }

/-- Un conjunto de variables sueltas va en un número: el bit `i` es la variable `i`. -/
abbrev Bits := Nat

def todas (n : Nat) : Bits := (1 <<< n) - 1
def toca (u : Bits) (i n : Nat) : Bool := (u >>> i) &&& todas n != 0
partial def cuantas (u : Bits) : Nat := if u == 0 then 0 else u % 2 + cuantas (u / 2)

/-- Cuánto se recorta como mucho: pasado esto, lo que queda se deja como está. -/
def presupuesto : Nat := 400000

structure Memoria where
  pasos : Nat := 0
  podas : Std.HashMap Expr Expr := {}
  sueltas : Std.HashMap Expr Bits := {}
  formas : Std.HashMap Name (Option Forma) := {}

abbrev M := StateM Memoria

/-- las variables sueltas que salen en `e` -/
partial def sueltas (e : Expr) : M Bits := do
  if e.looseBVarRange == 0 then return 0
  if let some u := (← get).sueltas[e]? then return u
  let u ← match e with
    | .bvar i => pure (1 <<< i)
    | .mdata _ a | .proj _ _ a => sueltas a
    | .lam _ t b _ | .forallE _ t b _ => pure ((← sueltas t) ||| ((← sueltas b) >>> 1))
    | .letE _ t v b _ => pure ((← sueltas t) ||| (← sueltas v) ||| ((← sueltas b) >>> 1))
    | .app f a => pure ((← sueltas f) ||| (← sueltas a))
    | _ => pure 0
  modify fun m => { m with sueltas := m.sueltas.insert e u }
  return u

/-- Con cada variable, las que hacen falta para escribir su tipo. `ts`: los tipos de las
`ts.size` más internas; la última es la variable 0. -/
def cierra (u : Bits) (ts : Array Expr) : M Bits := do
  let mut d := u
  for j in [0:ts.size] do
    if d.testBit j then d := d ||| ((← sueltas ts[ts.size - 1 - j]!) <<< (j + 1))
  return d

/-- `fun ts => c` (o `∀ ts, c`) con solo las variables de `quedan` -/
def ata (esFun : Bool) (ts : Array Expr) (c : Expr) (quedan : Bits) : Expr := Id.run do
  let mut c := c
  for j in [0:ts.size] do
    let t := ts[ts.size - 1 - j]!
    if !(quedan.testBit j) then c := c.lowerLooseBVars 1 1
    else if esFun then c := .lam `x t c .default
    else c := .forallE `x t c .default
  return c

def formaDe (c : Name) (ci : ConstantInfo) : M (Option Forma) := do
  if let some f := (← get).formas[c]? then return f
  let f := forma ci
  modify fun m => { m with formas := m.formas.insert c f }
  return f

mutual
/-- La misma prueba sin lo que no hace falta. -/
partial def poda (env : Environment) (e : Expr) : M Expr := do
  if e.isBVar || e.isConst || e.isSort || e.isFVar || e.isLit then return e
  let m ← get
  if let some p := m.podas[e]? then return p
  if m.pasos ≥ presupuesto then return e
  modify fun m => { m with pasos := m.pasos + 1 }
  let p ← podada env e
  modify fun m => { m with podas := m.podas.insert e p }
  return p

/-- `(fun ts => cuerpo) args`, o un teorema de este fichero: solo los argumentos que usa -/
partial def aplica (env : Environment) (cabeza : Option Expr) (niveles : Expr → Expr)
    (cuerpo : Expr) (ts args : Array Expr) : M Expr := do
  let n := ts.size
  let c ← poda env cuerpo
  let ts ← ts.mapM (poda env)
  let d ← cierra (← sueltas c) ts
  let nada := (d &&& todas n) == todas n
  let mut e := match nada, cabeza with
    | true, some f => f
    | _, _ => niveles (ata true ts c d)
  for k in [0:args.size] do
    if k ≥ n || d.testBit (n - 1 - k) then e := .app e (← poda env args[k]!)
  return e

/-- Partir en casos, sustituir una igualdad o hacer inducción, para demostrar algo. Sobra la
hipótesis arrastrada que ninguna rama usa; y si una rama no usa lo que sale de partir, y lo
que se demuestra no depende de lo partido, esa rama ya es la prueba. -/
partial def elimina (env : Environment) (cabeza : Expr) (f : Forma) (args : Array Expr) :
    M Expr := do
  let podados ← args.mapM (poda env)
  let entera := mkAppN cabeza podados
  let r := args.size - f.aridad
  let (c, im) := lambdas podados[f.motivo]! f.indices
  let (dice, tm) := foralls c r
  if im.size != f.indices || tm.size != r then return entera
  let ud ← sueltas dice
  let mut quedan := (← cierra ud tm) &&& todas r
  let mut sola : Option (Nat × Expr) := none
  for (sitio, n, _) in f.ramas do
    let (b, tb) := lambdas podados[sitio]! (n + r)
    if tb.size < n + r then
      quedan := todas r
      continue
    let d ← cierra ((← sueltas b) ||| (ud &&& todas r)) tb
    quedan := quedan ||| (d &&& todas r)
    if toca ud r f.indices || toca d r n then continue
    let mut vale := true
    let mut e := ata true tb b (d &&& todas r)
    for k in [0:r] do
      if d.testBit (r - 1 - k) then
        if toca (← sueltas tm[k]!) k f.indices then vale := false
        e := .app e podados[f.aridad + k]!
    if vale then
      let cu := cuantas (← sueltas e)
      let mejor := match sola with
        | some (x, _) => decide (cu < x)
        | none => true
      if mejor then sola := some (cu, e)
  if let some (_, e) := sola then return e
  if r > 0 && f.ramas.any (fun (_, _, his) => his.size > 0) then
    return ← induce env cabeza f podados entera dice im tm
  quedan := (← cierra quedan tm) &&& todas r
  if quedan == todas r then return entera
  let mut nuevos := podados
  nuevos := nuevos.set! f.motivo (ata true im (ata false tm dice quedan) (todas im.size))
  for (sitio, n, _) in f.ramas do
    let (b, tb) := lambdas podados[sitio]! (n + r)
    nuevos := nuevos.set! sitio (ata true tb b (quedan ||| (todas n <<< r)))
  let mut e := mkAppN cabeza (nuevos.extract 0 f.aridad)
  for k in [0:r] do
    if quedan.testBit (r - 1 - k) then e := .app e podados[f.aridad + k]!
  return e

/-- Una inducción que arrastra hipótesis. Al quitar una, la hipótesis de inducción deja de
pedirla, y lo que se le daba también sobra: se prueba quitándolas todas y vuelven las que
alguna rama sigue nombrando. -/
partial def induce (env : Environment) (cabeza : Expr) (f : Forma) (podados : Array Expr)
    (entera dice : Expr) (im tm : Array Expr) : M Expr := do
  let r := tm.size
  let mut quedan := (← cierra (← sueltas dice) tm) &&& todas r
  for _ in [0:r+1] do
    if quedan == todas r then return entera
    let r' := cuantas quedan
    let mut faltan : Bits := 0
    let mut nuevos := podados
    nuevos := nuevos.set! f.motivo (ata true im (ata false tm dice quedan) (todas im.size))
    for (sitio, n, his) in f.ramas do
      let (b, tb) := lambdas podados[sitio]! (n + r)
      if tb.size < n + r then return entera
      let mut tipos := tb.extract 0 n
      let mut pone : Array Expr := #[]      -- qué va en lugar de cada variable de la rama
      for q in [0:n] do
        let yo := r' + n - 1 - q
        match his.find? (·.1 == q) with
        | none => pone := pone.push (.bvar yo)
        | some (_, z) =>
          let (g, tz) := foralls tb[q]! (z + r)
          if tz.size < z + r then return entera
          tipos := tipos.set! q (ata false tz g (quedan ||| (todas z <<< r)))
          let mut e : Expr := .bvar (yo + z + r)
          for a in [0:z] do e := .app e (.bvar (z + r - 1 - a))
          for k in [0:r] do
            if quedan.testBit (r - 1 - k) then e := .app e (.bvar (r - 1 - k))
          let subido := tb[q]!.liftLooseBVars 0 (n - q + r')
          pone := pone.push (ata true (foralls subido (z + r)).2 e (todas (z + r)))
      for k in [0:r] do
        pone := pone.push (if quedan.testBit (r - 1 - k)
          then .bvar (cuantas (quedan &&& todas (r - 1 - k)))
          else .const (.num `NleHip.sobra k) [])
      let b ← poda env ((b.liftLooseBVars (n + r) (n + r')).instantiate pone.reverse)
      for k in [0:r] do
        if (b.find? (·.isConstOf (.num `NleHip.sobra k))).isSome then
          faltan := faltan ||| (1 <<< (r - 1 - k))
      let mut e := b
      for j in [0:r] do
        let k := r - 1 - j
        if quedan.testBit j then
          let mut t := tb[n + k]!
          for i in [0:k] do
            if !(quedan.testBit (r - 1 - i)) then t := t.lowerLooseBVars (k - i) 1
          e := .lam `x t e .default
      nuevos := nuevos.set! sitio (ata true tipos e (todas n))
    if faltan == 0 then
      let mut e := mkAppN cabeza (nuevos.extract 0 f.aridad)
      for k in [0:r] do
        if quedan.testBit (r - 1 - k) then e := .app e podados[f.aridad + k]!
      return e
    quedan := (← cierra (quedan ||| faltan) tm) &&& todas r
  return entera

partial def podada (env : Environment) (e : Expr) : M Expr := do
  match e with
  | .mdata _ a => poda env a
  | .proj s i a => return .proj s i (← poda env a)
  | .lam n t b bi => return .lam n (← poda env t) (← poda env b) bi
  | .forallE n t b bi => return .forallE n (← poda env t) (← poda env b) bi
  | .letE n t v b nd =>
    let b ← poda env b
    if b.hasLooseBVar 0 then return .letE n (← poda env t) (← poda env v) b nd
    return b.lowerLooseBVars 1 1
  | .app .. =>
    let f := e.getAppFn
    let args := e.getAppArgs
    if f.isLambda then
      let (cuerpo, ts) := lambdas f args.size
      return ← aplica env none id cuerpo ts args
    if let .const c us := f then
      if let some ci := env.find? c then
        if let .thmInfo ti := ci then
          if env.constants.map₂.contains c then
            let (cuerpo, ts) := lambdas ti.value args.size
            return ← aplica env (some f) (·.instantiateLevelParams ci.levelParams us) cuerpo ts args
        if let some fo ← formaDe c ci then
          if fo.ramas.size > 0 && args.size ≥ fo.aridad
              && (fo.nivel.instantiateParams ci.levelParams us).normalize.isZero then
            return ← elimina env f fo args
    let mut s ← poda env f
    for a in args do s := .app s (← poda env a)
    return s
  | _ => return e
end

/-- De un teorema: cuántos argumentos tiene, cuáles usa (por bits: el último es el 0), y si
el núcleo de Lean ha comprobado el MISMO teorema sin los demás. Si no lo da por bueno, la
respuesta es la cota de siempre: todo lo que sale en la prueba. -/
def lee (env : Environment) (opts : Options) (ci : ConstantInfo) (valor : Expr) :
    Nat × Bits × Bool := Id.run do
  let n := min (foralls ci.type 100000).2.size (lambdas valor 100000).2.size
  let (dice, td) := foralls ci.type n
  let (cuerpo, tv) := lambdas valor n
  let m : M (Bits × Bits × Expr × Expr) := do
    let cota ← cierra (← cierra ((← sueltas cuerpo) ||| (← sueltas dice)) td) tv
    let c ← poda env cuerpo
    let d ← cierra ((← sueltas c) ||| (← sueltas dice)) td
    return (cota, d, ata false td dice d, ata true td c d)
  let (cota, d, tipo, prueba) := (m.run {}).run.1
  if d == cota then return (n, d, true)
  let decl := Declaration.thmDecl {
    name := `NleHip.sin_lo_que_sobra, levelParams := ci.levelParams, type := tipo, value := prueba }
  match env.toKernelEnv.addDecl opts decl with
  | .ok _ => return (n, d, true)
  | .error _ => return (n, cota, false)

end NleHip

open Lean Meta Elab Command in
#eval show CommandElabM Unit from do
  let env ← getEnv
  let opts ← getOptions
  for (n, ci) in env.constants.map₂.toList do
    if n.isInternal || (`NleHip).isPrefixOf n then continue
    if let .thmInfo ti := ci then
      let (k, u, bien) := NleHip.lee env opts ci ti.value
      liftTermElabM <| forallBoundedTelescope ti.type (some k) fun xs _ => do
        let mut si : Array String := #[]
        for h : i in [0:xs.size] do
          let d ← xs[i].fvarId!.getDecl
          if u.testBit (k - 1 - i) && (← isProp d.type) then
            si := si.push s!"{i}:{d.userName}"
        logInfo m!"NLE-HIP {n} := {if ti.value.hasSorry then "SORRY" else "OK"}{if bien then "" else " COTA"} | {si.toList}"
  logInfo "NLE-HIP-FIN"
"""

_HIP = re.compile(r"^" + MARCA + r" (.+?) := (OK|SORRY)( COTA)? \| \[(.*)\]$")


def es_de_la_orden(texto: str) -> bool:
    """¿Es este mensaje uno de los que escribe `ORDEN`?"""
    return (texto or "").lstrip().startswith(MARCA)


def leer(mensajes) -> dict:
    """Los mensajes de `ORDEN` → {"completa": bool, "teoremas": {nombre: {"sorry": bool,
    "cota": bool, "usadas": [(sitio, nombre)]}}}. `cota`: el núcleo no aceptó la prueba
    recortada y van todas las que aparecen. `mensajes` son textos, o los dict de Lean."""
    out = {"completa": False, "teoremas": {}}
    for m in mensajes or []:
        dato = m if isinstance(m, str) else (m or {}).get("data")
        texto = " ".join(str(dato or "").split())
        if texto == MARCA_FIN:
            out["completa"] = True
            continue
        a = _HIP.match(texto)
        if not a:
            continue
        usadas = []
        for x in a.group(4).split(","):
            sitio, _, nombre = x.strip().partition(":")
            if sitio.isascii() and sitio.isdecimal():
                usadas.append((int(sitio), nombre))
        out["teoremas"][a.group(1)] = {"sorry": a.group(2) == "SORRY", "cota": bool(a.group(3)),
                                        "usadas": usadas}
    return out
