# -*- coding: utf-8 -*-
"""Qué nodos del grafo son una categoría, de cuál forman parte, y qué es cada
uno en Lean: un tipo, una propiedad o un término.

LA PREGUNTA
-----------
El veredicto del autor (`interpretacion.VEREDICTO`) marca cada concepto:

    C  una categoría                     S  una subcategoría plena de otra
    F  un funtor o construcción: en ESTE grafo es flecha, no vértice
    O  un objeto concreto                T  ni objeto ni flecha

y a los que lo son les da un nombre de Mathlib (`GrpCat` para `group-theory`).
Es un juicio escrito el 28 de agosto de 2026. Este script se lo pregunta a
Lean, nombre por nombre:

  1. ¿EXISTE? Y si no es una constante, ¿es un namespace? `QuotientGroup`
     no es un término, pero agrupa cientos: no es un nombre inventado.
  2. ¿QUÉ ES? Se abre su tipo hasta la conclusión:
        Type   un constructor de tipos: `GrpCat : Type (u+1)`, `Polynomial R`
        Prop   una propiedad: `IsNoetherianRing R : Prop`
        término  un valor o una función: `QuotientGroup.mk' N : G →* G ⧸ N`
  3. ¿SOBRE QUÉ? Las clases de sus argumentos de instancia: `IsSolvable G`
     pide `[Group G]`, así que es una propiedad de grupos.
  4. ¿ES UNA CATEGORÍA EN MATHLIB? Si es un tipo, se le pide a Lean una
     instancia de `CategoryTheory.Category` y se anota CUÁL encuentra, porque
     no es lo mismo `GrpCat.instCategory` que `Preorder.smallCategory`: la
     segunda hace categoría a cualquier conjunto ordenado —ℝ incluido— y
     leída sin su nombre diría «ℝ es una categoría» sin avisar de que es la
     delgada de su orden.

LO QUE NO HACE
--------------
No cambia el veredicto: lo contrasta. Donde Lean y el autor discrepan, la
fila lo dice y decide una persona. Una marca S sobre una propiedad `Prop` es
correcta —la subcategoría plena es la de los objetos que la cumplen— aunque
Mathlib no la construya con nombre propio.

Sin API. Una compilación con `import Mathlib`.

    python -m scripts.categorias_del_grafo
    python -m scripts.categorias_del_grafo --reusar
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.contrapartes_formales import (cargar_grafo, _fichas,   # noqa: E402
                                           nombres_por_concepto)

R = "E:/Metamatematico/"
LEAN = R + "tmp/categorias.lean"
CRUDO = R + "tmp/categorias_lean.tsv"
SALIDA = R + "data/categorias_del_grafo.json"

#: Lo que la sonda pone en `clase` cuando el nombre no es una constante.
NO_ES_CONSTANTE = ("falta", "namespace", "error", "sin sondear")


def nombres_a_comprobar(graph) -> set:
    """Todo nombre que el grafo ofrece: los de trabajo y categóricos de cada
    concepto, y los de los nodos generados desde Mathlib."""
    todos = {n for lista in nombres_por_concepto(graph).values() for n, _ in lista}
    try:
        from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    except ImportError:
        NODOS_MATHLIB = []
    for nodo in NODOS_MATHLIB:
        todos.update(x for x in (nodo.nombres or []) if x)
    return todos

PLANTILLA = r"""import %(importar)s
open Lean Meta

set_option maxHeartbeats 0

def metamatNombres : Array String := #[%(nombres)s]

/-- Nombres que solo se comprueban: existe o no, y que es. Sin buscar la
instancia de categoria, que con `maxHeartbeats 0` podria no volver. -/
def metamatSoloExistencia : Array String := #[%(existencia)s]

def metamatClase (env : Environment) (n : Name) (ci : ConstantInfo) : String :=
  if isClass env n then "clase"
  else if isStructure env n then "estructura"
  else match ci with
    | .defnInfo _ => "def"
    | .inductInfo _ => "inductivo"
    | .thmInfo _ => "teorema"
    | .opaqueInfo _ => "opaco"
    | .axiomInfo _ => "axioma"
    | .ctorInfo _ => "constructor"
    | _ => "otro"

def metamatDescribir (n : Name) (conCategoria : Bool := true) : MetaM String := do
  let env ← getEnv
  -- UN NAMESPACE NO ES UN NOMBRE QUE FALTE. `EuclideanGeometry` o
  -- `QuotientGroup` no son constantes, pero agrupan cientos: el prompt que los
  -- ofrece no miente sobre Mathlib, solo no da un termino que usar.
  let noEsta := if env.isNamespace n then "namespace" else "falta"
  let some ci := env.find? n | return s!"{n}\t{noEsta}\t\t\t\t\t"
  let clase := metamatClase env n ci
  forallTelescopeReducing ci.type fun xs concl => do
    let concl ← whnf concl
    let queEs := if concl.isProp then "Prop" else if concl.isSort then "Type" else "termino"
    let mut sobre : Array String := #[]
    for x in xs do
      let t ← inferType x
      if (← isClass? t).isSome then
        if let some h := t.getAppFn.constName? then
          sobre := sobre.push h.toString
    let cabeza := match concl.getAppFn.constName? with
      | some c => c.toString
      | none => ""
    let mut cat := "no aplica"
    let mut inst := ""
    if queEs == "Type" && !conCategoria then
      cat := "sin sondear"
    else if queEs == "Type" then
      let e := mkAppN (mkConst n (ci.levelParams.map mkLevelParam)) xs
      try
        -- `Category.{v, u} obj`: u es el universo de los objetos, que se lee
        -- del tipo; v, el de los morfismos, lo decide la instancia. `mkAppM`
        -- no sirve aqui: rechaza el resultado con v sin asignar.
        let u := match (← whnf (← inferType e)) with
          | .sort l => l.dec.getD l
          | _ => levelZero
        let ty := mkApp (mkConst ``CategoryTheory.Category [← mkFreshLevelMVar, u]) e
        match ← synthInstance? ty with
        | some i =>
          cat := "si"
          inst := match i.getAppFn.constName? with
            | some c => c.toString
            | none => "?"
        | none => cat := "no"
      catch _ => cat := "error"
    let sep := ","
    return s!"{n}\t{clase}\t{queEs}\t{sep.intercalate sobre.toList}\t{cabeza}\t{cat}\t{inst}"

partial def metamatPartirPi : Expr → List Expr × Expr
  | .forallE _ d b _ => let (hs, c) := metamatPartirPi b; (d :: hs, c)
  | .mdata _ e => metamatPartirPi e
  | e => ([], e)

partial def metamatConclusion : Expr → Expr
  | .forallE _ _ b _ => metamatConclusion b
  | .mdata _ e => metamatConclusion e
  | e => e

/-- Las categorías CON NOMBRE de Mathlib: la cabeza `X` de cada instancia
`Category X` (o `LargeCategory X`, `SmallCategory X`), y las clases que usa
la definición de `X`. Así se sabe que `MeasCat` está hecha con
`MeasurableSpace` aunque el grafo sólo nombre la clase. -/
def metamatCategorias : MetaM (Array String) := do
  let env ← getEnv
  let cabezas : List Name := [``CategoryTheory.Category,
    ``CategoryTheory.LargeCategory, ``CategoryTheory.SmallCategory]
  let xs := env.constants.fold (init := ({} : NameSet)) fun acc n ci =>
    if n.isInternal then acc else
    match ci with
    | .defnInfo dv =>
      let c := metamatConclusion dv.type
      match c.getAppFn.constName? with
      | some h =>
        if cabezas.contains h && c.getAppNumArgs > 0 then
          match c.appArg!.getAppFn.constName? with
          | some x => acc.insert x
          | none => acc
        else acc
      | none => acc
    | _ => acc
  -- LA CLASE DE UNA CATEGORIA EMPAQUETADA ES UN CAMPO, NO UNA MENCION.
  -- `GrpCat` es la categoria de `Group` porque su estructura tiene el campo
  -- `[str : Group carrier]`. Mirar todo lo que su definicion menciona emparejaba
  -- `CompleteSpace` con `CpltSepUniformSpace` y `Abelian` con las sucesiones
  -- espectrales, que se construyen SOBRE una categoria abeliana pero no son
  -- la categoria de ellas. Se leen los campos (sin los parametros) de una
  -- estructura, y los argumentos de un `def` del tipo `Bundled X`.
  let mut out : Array String := #[]
  for x in xs.toList do
    let some ci := env.find? x | continue
    let mut clases : Array Name := #[]
    match ci with
    | .inductInfo iv =>
      for c in iv.ctors do
        if let some cc := env.find? c then
          let hs := (metamatPartirPi cc.type).1.drop iv.numParams
          for h in hs do
            if let some hn := h.getAppFn.constName? then
              if isClass env hn then clases := clases.push hn
    | .defnInfo dv =>
      for a in dv.value.getAppArgs do
        if let some an := a.getAppFn.constName? then
          if isClass env an then clases := clases.push an
    | _ => pure ()
    let sep := ","
    let cs := clases.toList.eraseDups.map toString
    out := out.push s!"K\t{x}\t{sep.intercalate cs}"
  return out

def metamatMain : MetaM Unit := do
  let mut out : Array String := #[]
  for s in metamatNombres do
    let n := s.toName
    let linea ← try metamatDescribir n catch _ => pure s!"{n}\terror\t\t\t\t\t"
    out := out.push linea
  for s in metamatSoloExistencia do
    let n := s.toName
    let linea ← try metamatDescribir n false catch _ => pure s!"{n}\terror\t\t\t\t\t"
    out := out.push linea
  out := out ++ (← metamatCategorias)
  IO.FS.writeFile "%(crudo)s" ("\n".intercalate out.toList)

#eval metamatMain
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reusar", action="store_true")
    ap.add_argument("--importar", default="Mathlib")
    args = ap.parse_args()

    from nucleo.graph import interpretacion as I
    from nucleo.graph.huella import huella
    g = cargar_grafo()
    meta = {s.id: (s.metadata or {}) for s in g.skills}
    V = I.VEREDICTO
    vivos = [s.id for s in g.skills]

    por_nodo = {}
    for sid in vivos:
        et = V.get(sid)
        if et is None:
            continue
        por_nodo[sid] = {
            "marca": et.marca, "objeto": et.objeto, "morfismos": et.morfismos,
            "lean": _fichas(et.lean or ""), "teoria": _fichas(et.teoria or ""),
            "ambiente": I.SUBCATEGORIA_PLENA.get(sid, (None, ""))[0],
            "sort": meta[sid].get("sort") or "CONCEPTO",
        }
    nombres = sorted({n for d in por_nodo.values() for n in d["lean"] + d["teoria"]})
    print("nodos con veredicto: %d · nombres categóricos distintos: %d"
          % (len(por_nodo), len(nombres)))
    # De paso, SOLO EXISTENCIA para el resto de nombres que el grafo ofrece:
    # los de trabajo de cada concepto y los de los nodos generados. Es la
    # misma carga de Mathlib; comprobarlos aparte costaba ~12 min con `#check`.
    existencia = sorted(nombres_a_comprobar(g) - set(nombres))
    print("nombres solo para comprobar existencia: %d" % len(existencia))

    if not args.reusar:
        io.open(LEAN, "w", encoding="utf-8", newline="\n").write(PLANTILLA % {
            "importar": args.importar, "crudo": CRUDO,
            "nombres": ", ".join('"%s"' % n for n in nombres),
            "existencia": ", ".join('"%s"' % n for n in existencia)})
        if os.path.exists(CRUDO):
            os.remove(CRUDO)
        t0 = time.time()
        p = subprocess.run(["lake", "env", "lean", LEAN], cwd=R,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=5400)
        if p.returncode != 0 or not os.path.exists(CRUDO):
            print(p.stdout[-4000:], p.stderr[-2000:])
            raise SystemExit("Lean no produjo la salida")
        print("Lean: %.0f s" % (time.time() - t0))

    lean, cats = {}, {}
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t") + [""] * 7
        if c[0] == "K":
            cats[c[1]] = [x for x in c[2].split(",") if x]
            continue
        lean[c[0]] = {"clase": c[1], "que_es": c[2],
                      "sobre": [x for x in c[3].split(",") if x],
                      "cabeza": c[4], "categoria": c[5], "instancia": c[6]}
    print("categorías con nombre en Mathlib (cabezas de instancia): %d" % len(cats))

    def empaquetadas(clases) -> list:
        """Categorías de Mathlib cuya definición usa alguna de estas clases.
        Primero las que usan MENOS clases: `GrpCat` usa `Group` y poco más;
        una categoría de módulos sobre un cuerpo usa `Field` de pasada."""
        clases = set(clases)
        hits = [(len(v), k) for k, v in cats.items() if clases & set(v)]
        return [k for _, k in sorted(hits)[:3]]

    def es_clase(n):
        return lean.get(n, {}).get("clase") == "clase"

    #: palabras del veredicto que dicen «la categoría es la de un orden»
    ORDEN = re.compile(r"delgad|≤|<=|orden|inclusi|retícul|reticul", re.I)

    filas = []
    for sid, d in sorted(por_nodo.items(), key=lambda x: ("CSOFT".index(x[1]["marca"]), x[0])):
        info = [dict(nombre=n, **lean.get(n, {"clase": "sin sondear"})) for n in d["lean"]]
        existe = [i for i in info if i["clase"] not in NO_ES_CONSTANTE]
        es_cat = [i for i in existe if i.get("categoria") == "si"]
        propia = [i for i in es_cat if i.get("instancia") != "Preorder.smallCategory"]
        delgada = [i for i in es_cat if i.get("instancia") == "Preorder.smallCategory"]
        tipos = sorted({i["que_es"] for i in existe})
        sobre = sorted({s for i in existe for s in i.get("sobre", [])})
        #: sólo las clases que LLEVAN DATOS: `NormedSpace`, no `CompleteSpace`.
        #: Una clase `Prop` recorta una subcategoría; no tiene categoría propia.
        clases_propias = [n for n in d["lean"] + d["teoria"]
                          if es_clase(n) and lean[n].get("que_es") == "Type"]
        paquete = empaquetadas(clases_propias)
        # el ambiente de una propiedad: la categoría de la estructura sobre la
        # que se enuncia, SOLO si es una. `IsSolvable` pide `[Group G]` -> GrpCat;
        # `Collinear` pide cuerpo, grupo, módulo y torsor: ambiente ambiguo.
        amb_por_clase = {s: empaquetadas([s]) for s in sobre}
        amb_unicos = sorted({v[0] for v in amb_por_clase.values() if v})
        # de qué categoría forma parte
        if d["marca"] == "C":
            parte_de = "es ella misma una categoría"
        elif d["marca"] == "S":
            if d["ambiente"]:
                parte_de = "subcategoría plena de %s (declarado)" % d["ambiente"]
            elif len(amb_unicos) == 1:
                parte_de = "subcategoría plena de %s" % amb_unicos[0]
            else:
                parte_de = "subcategoría plena de estructuras con %s%s" % (
                    ", ".join(sobre) or "?",
                    " (ambiente ambiguo)" if len(amb_unicos) > 1 else "")
        elif d["marca"] == "O":
            parte_de = "objeto: %s" % d["objeto"]
        elif d["marca"] == "F":
            parte_de = {"Type": "construye un objeto nuevo",
                        "Prop": "es una propiedad de flechas o de construcciones",
                        "termino": "es una función o una flecha concreta"}.get(
                (tipos or [""])[0], "construcción") + " — en este grafo, arista"
        else:
            parte_de = "ninguna"
        # lo que dice Lean
        if not d["lean"]:
            formal = "sin nombre en Mathlib"
        elif not existe:
            formal = "el nombre no existe en esta Mathlib"
        elif d["marca"] == "C" and propia:
            formal = "categoría en Mathlib"
        elif d["marca"] == "C" and delgada and ORDEN.search(d["morfismos"] + d["objeto"]):
            formal = "categoría delgada en Mathlib, y el veredicto dice lo mismo"
        elif d["marca"] == "C" and paquete:
            formal = "Mathlib la tiene empaquetada con otro nombre"
        elif d["marca"] == "C" and delgada:
            formal = "Lean sólo ve la categoría de su orden; la del veredicto no está"
        elif d["marca"] == "C":
            formal = "la estructura existe; la categoría no está en Mathlib"
        elif d["marca"] == "S" and "Prop" in tipos:
            formal = "propiedad formalizada; la subcategoría no tiene nombre propio"
        else:
            formal = "formalizado"
        filas.append({
            "nodo": sid, "marca": d["marca"], "sort": d["sort"],
            "objeto": d["objeto"], "morfismos": d["morfismos"],
            "parte_de": parte_de, "formalizacion": formal,
            "en_lean_es": tipos, "sobre": sobre,
            "instancias_de_categoria": sorted({i["instancia"] for i in es_cat}),
            "empaquetada_como": paquete if d["marca"] == "C" and not propia else [],
            "nombres": info,
        })

    # informe
    cuenta = collections.Counter((f["marca"], f["formalizacion"]) for f in filas)
    print("\nMARCA · QUÉ DICE LEAN")
    for (m, fz), k in sorted(cuenta.items()):
        print("  %s  %-62s %3d" % (m, fz, k))
    print("\nEN LEAN ES (por marca):")
    for m in "CSFOT":
        c = collections.Counter("/".join(f["en_lean_es"]) or "—" for f in filas if f["marca"] == m)
        print("  %s  %s" % (m, dict(c)))
    no_estan = collections.Counter(v["clase"] for k, v in lean.items()
                                   if v["clase"] in NO_ES_CONSTANTE)
    print("\nnombres sondeados: %d · no son constante: %s"
          % (len(lean), dict(no_estan)))
    from nucleo.graph.huella import mathlib_fijada
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella(g), "mathlib": mathlib_fijada(),
        "fecha": time.strftime("%Y-%m-%d"),
        "importar": args.importar, "filas": filas,
        "sondeo": lean}, ensure_ascii=False, indent=1))
    print("\nescrito", SALIDA)


if __name__ == "__main__":
    main()
