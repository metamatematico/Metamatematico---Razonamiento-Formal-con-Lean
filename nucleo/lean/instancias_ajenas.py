# -*- coding: utf-8 -*-
"""Las instancias que cambian lo que dice un enunciado de Mathlib: se lo pregunta a Lean.

Con `instance … : LT ℕ := ⟨fun _ _ => True⟩`, `(5 : ℕ) < 3` se demuestra con `trivial`, y la
auditoría de axiomas sale limpia. Lo encontraron los ataques al camino Lean del Verificador
(21-11-2026), que lo mira desde entonces; el chat lo daba por verificado hasta el 29-12-2026.

Lo mira Lean, no una expresión regular: cada definición del código que es una clase de DATOS (una de
`Prop`, como `Fact`, no cambia lo que se dice) sobre clase y tipos que NO son suyos, y que está activa
o APARECE EN UN ENUNCIADO. Lo segundo es del 29-12-2026: una instancia `local`, o puesta con
`scoped[Foo] attribute [instance]`, ya no está activa al final del fichero, pero el enunciado que la
usó la lleva dentro. Las de sus propios tipos valen.

`ORDEN` va pegada DETRÁS del código (es nuestra: su `#eval` no pasa por `filtro.prohibido`).
"""
from __future__ import annotations

_MARCA = "NLE-INSTANCIA-AJENA"
_FIN = "NLE-INSTANCIAS-FIN"
ORDEN = '''

open Lean Meta Elab Command in
#eval show CommandElabM Unit from do
  let env ← getEnv
  let propias := env.constants.map₂
  let mut enunciados : NameSet := {}
  for (_, ci) in propias.toList do
    for u in ci.type.getUsedConstants do enunciados := enunciados.insert u
  for (n, ci) in propias.toList do
    unless isInstanceCore env n || enunciados.contains n do continue
    let r ← liftTermElabM <| forallTelescopeReducing ci.type fun _ cuerpo => do
      return (cuerpo.getAppFn.constName?, ← isProp cuerpo,
              cuerpo.getAppArgs.toList.map (·.getUsedConstants.toList))
    match r with
    | (some clase, false, args) =>
      if isClass env clase && !propias.contains clase && !args.any (·.any propias.contains) then
        logInfo m!"%s {n} : {clase}"
    | _ => pure ()
  logInfo "%s"
''' % (_MARCA, _FIN)


def leer(mensajes, desde: int = 0) -> tuple:
    """([(instancia, clase)], ¿llegó la orden a su final?), de los mensajes de Lean.

    `desde`: la línea en la que empieza la orden. Lo de antes lo dice el código de la persona, que
    puede escribir la marca con un `#print`."""
    ajenas, fin = [], False
    for m in mensajes or []:
        if ((m or {}).get("pos") or {}).get("line", desde) < desde:
            continue
        t = " ".join(str((m or {}).get("data") or (m or {}).get("message") or "").split())
        if t.startswith(_MARCA + " "):
            nombre, _, clase = t[len(_MARCA) + 1:].partition(" : ")
            ajenas.append((nombre.strip(), clase.strip()))
        elif t == _FIN:
            fin = True
    return ajenas, fin


def en_palabras(ajenas: list) -> str:
    return ", ".join("%s, una instancia de %s" % a for a in ajenas)
