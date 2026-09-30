# -*- coding: utf-8 -*-
"""La hoja de una tanda de conceptos nuevos, con todo lo que Lean puede decir.

PARA QUE
--------
El mapa de huecos (`scripts/huecos_de_curacion.py`) dice DONDE falta un
concepto. Esto prepara la decision de QUE concepto entra, con la parte que no
es opinion ya resuelta:

  · LOS NOMBRES. Si existen en esta Mathlib, que son (tipo, propiedad,
    termino), sobre que estructuras se enuncian y si son una categoria.
  · LAS FLECHAS. Con que conceptos ya curados se relaciona cada candidato
    POR DEFINICION: «la definicion de `Group` extiende `Monoid`» es un padre
    con evidencia, y va en la lectura de prerrequisitos que usa el grafo
    (ver la memoria `flechas_como_prerrequisitos`).
  · LAS PALABRAS. Que palabras propuestas ya declara otro nodo: dos nodos con
    la misma palabra compiten por la misma consulta.
  · EL TERRITORIO. Cuantos teoremas sin ancla curada pasarian a tenerla.

Lo que queda para una persona: la marca (C/S/F/O/T), las palabras en español
y la eleccion entre los padres que Lean propone. Y despues la puerta: la
tanda entra solo si mejora en su zona y no baja la precision global contra
ProofNet.

Sin API. Una carga de Mathlib (~2 min).

    python -m scripts.proponer_tanda
    python -m scripts.proponer_tanda --reusar
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
LEAN = RAIZ + "/tmp/tanda.lean"
CRUDO = RAIZ + "/tmp/tanda_lean.tsv"
SALIDA = RAIZ + "/data/tanda_propuesta.json"
HOJA = RAIZ + "/docs/TANDA_PROPUESTA.md"

#: LA PROPUESTA. Cada candidato con lo que hay que decidir ya rellenado como
#: propuesta: la marca, las palabras y los padres son SUGERENCIAS para que una
#: persona las acepte o las cambie. Los nombres los comprueba Lean.
#:
#: ESTA ES LA PROPUESTA INICIAL DE LA TANDA 2, tal como se sondeo, y no lo que
#: entro. Lo que entro esta en `TANDA_CURACION_2` (interpretacion.py) y la
#: decision, con sus cifras, en `data/puerta_tanda.json`. Diferencias:
#: `elementary-functions` se partio en `exponential-logarithm` y
#: `trigonometric-functions`; las palabras clave pasaron a frases (ninguna
#: palabra inglesa suelta y generica); `ordered-rings` se quedo solo con
#: «cuerpo/anillo ordenado»; y seis de los once callan en el prompt
#: (`CALLAN_EN_EL_PROMPT`). Para la tanda siguiente se sustituye esta lista:
#: el script se niega a proponer un id que ya esta en el grafo.
CANDIDATOS = {
    "monoids": dict(
        nombre="Monoids", ramas=["Algebra.Group"],
        descripcion="Monoids and submonoids: an associative operation with identity; units",
        marca="C", objeto="un monoide", morfismos="homomorfismos de monoides",
        lean="MonCat", teoria="Monoid, Submonoid, MonoidHom, IsUnit",
        categoria="algebra", pilar="SET", padres=["zfc-axioms"],
        keywords=["monoide", "monoides", "submonoide", "submonoides",
                  "semigrupo", "semigrupos", "elemento invertible",
                  "monoid", "monoids", "submonoid", "semigroup"]),
    "partial-orders": dict(
        nombre="Partial Orders and Lattices", ramas=["Order.Basic", "Order.Lattice"],
        descripcion="Partial and linear orders, monotone maps, lattices, suprema and infima",
        marca="C", objeto="un conjunto parcialmente ordenado",
        morfismos="funciones monotonas", lean="PartOrd",
        teoria="PartialOrder, LinearOrder, Lattice, Monotone",
        categoria="set-theory", pilar="SET", padres=["zfc-axioms"],
        keywords=["orden parcial", "ordenes parciales", "orden total",
                  "orden lineal", "reticulo", "reticulos", "monotona",
                  "supremo", "infimo", "partial order", "linear order",
                  "lattice", "monotone"]),
    "ordered-rings": dict(
        nombre="Ordered Rings and Fields", ramas=["Algebra.Order"],
        descripcion="Ordered semirings, rings and fields; absolute value; algebraic inequalities",
        marca="S", objeto="un anillo con un orden compatible",
        morfismos="homomorfismos de anillos monotonos",
        lean="IsStrictOrderedRing", teoria="IsStrictOrderedRing, IsOrderedRing, abs",
        categoria="algebra", pilar="SET", padres=["ring-theory", "partial-orders"],
        keywords=["cuerpo ordenado", "cuerpos ordenados", "anillo ordenado",
                  "desigualdad", "desigualdades", "valor absoluto",
                  "positivo", "no negativo", "ordered field", "ordered ring",
                  "inequality", "absolute value"]),
    "elementary-functions": dict(
        nombre="Elementary Functions", ramas=["Analysis.SpecialFunctions"],
        descripcion="Exponential, logarithm, trigonometric functions and real powers",
        marca="F", objeto="", morfismos="funciones concretas R -> R: exp, log, sin, cos, x^y",
        lean="Real.exp, Real.log, Real.sin, Real.cos, Real.rpow",
        teoria="", categoria="analysis", pilar="SET",
        padres=["real-analysis"],
        keywords=["exponencial", "logaritmo", "logaritmos", "seno", "coseno",
                  "tangente", "trigonometrica", "trigonometricas", "potencia real",
                  "exponential", "logarithm", "sine", "cosine", "trigonometric"]),
    "sets": dict(
        nombre="Sets and Subsets", ramas=["Data.Set"],
        descripcion="Sets as predicates on a type: subsets, union, intersection, image, preimage",
        marca="C", objeto="un subconjunto de un tipo", morfismos="la inclusion",
        lean="Set", teoria="Set, Set.image, Set.preimage, Set.Nonempty",
        categoria="set-theory", pilar="SET", padres=["cic"],
        keywords=["subconjunto", "subconjuntos", "union", "interseccion",
                  "complemento", "imagen", "preimagen", "imagen inversa",
                  "subset", "intersection", "preimage"]),
    "finite-sets": dict(
        nombre="Finite Sets", ramas=["Data.Finset", "Data.Fintype"],
        descripcion="Finite sets and finite types; cardinality of finite sets",
        marca="C", objeto="un conjunto finito", morfismos="funciones entre ellos",
        lean="FintypeCat", teoria="Finset, Fintype, Finset.card",
        categoria="combinatorics", pilar="SET", padres=["sets"],
        keywords=["conjunto finito", "conjuntos finitos", "cardinal",
                  "cardinalidad", "numero de elementos", "finite set",
                  "finite sets", "cardinality"]),
    "finite-sums": dict(
        nombre="Finite Sums and Products", ramas=["Algebra.BigOperators"],
        descripcion="Sums and products over finite sets: the big operators",
        marca="F", objeto="", morfismos="la suma y el producto sobre un Finset",
        lean="Finset.sum, Finset.prod", teoria="",
        categoria="algebra", pilar="SET", padres=["finite-sets", "monoids"],
        keywords=["sumatoria", "sumatorio", "suma finita", "productorio",
                  "producto finito", "suma de los primeros",
                  "summation", "finite sum", "finite product"]),
    "intervals": dict(
        nombre="Intervals", ramas=["Order.Interval"],
        descripcion="Closed, open and half-open intervals in an ordered type",
        marca="F", objeto="", morfismos="a, b |-> [a, b], (a, b), [a, b), (a, b]",
        lean="Set.Icc, Set.Ioo, Set.Ico, Set.Ioc", teoria="",
        categoria="set-theory", pilar="SET", padres=["partial-orders", "sets"],
        keywords=["intervalo", "intervalos", "intervalo cerrado",
                  "intervalo abierto", "interval", "closed interval",
                  "open interval"]),
    "convexity": dict(
        nombre="Convexity", ramas=["Analysis.Convex"],
        descripcion="Convex sets and convex and concave functions; Jensen",
        marca="S", objeto="un conjunto convexo de un espacio vectorial",
        morfismos="la inclusion", lean="Convex",
        teoria="Convex, ConvexOn, ConcaveOn",
        categoria="analysis", pilar="SET", padres=["linear-algebra", "ordered-rings"],
        keywords=["convexo", "convexa", "convexos", "convexas", "concava",
                  "concavo", "jensen", "envolvente convexa", "convex",
                  "concave", "convex hull"]),
    "monoidal-categories": dict(
        nombre="Monoidal Categories", ramas=["CategoryTheory.Monoidal"],
        descripcion="Monoidal and braided categories; monoid objects",
        marca="C", objeto="una categoria monoidal",
        morfismos="funtores monoidales", lean="CategoryTheory.MonoidalCategory",
        teoria="CategoryTheory.MonoidalCategory, CategoryTheory.BraidedCategory, CategoryTheory.MonObj",
        categoria="category-theory", pilar="CAT", padres=["cat-basics", "functors"],
        keywords=["categoria monoidal", "categorias monoidales",
                  "producto tensorial de categorias", "trenzada",
                  "objeto monoide", "monoidal category", "braided category",
                  "monoid object"]),
}

PLANTILLA = r"""import Mathlib
open Lean Meta

set_option maxHeartbeats 0

def metamatCand : Array String := #[%(cand)s]
def metamatExist : Array String := #[%(exist)s]

def metamatClase (env : Environment) (n : Name) (ci : ConstantInfo) : String :=
  if isClass env n then "clase"
  else if isStructure env n then "estructura"
  else match ci with
    | .defnInfo _ => "def"
    | .inductInfo _ => "inductivo"
    | .thmInfo _ => "teorema"
    | .opaqueInfo _ => "opaco"
    | _ => "otro"

def metamatDescribir (n : Name) : MetaM String := do
  let env ← getEnv
  let noEsta := if env.isNamespace n then "namespace" else "falta"
  let some ci := env.find? n | return s!"D\t{n}\t{noEsta}\t\t\t\t"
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
    let mut cat := "no aplica"
    if queEs == "Type" then
      let e := mkAppN (mkConst n (ci.levelParams.map mkLevelParam)) xs
      try
        let u := match (← whnf (← inferType e)) with
          | .sort l => l.dec.getD l
          | _ => levelZero
        let ty := mkApp (mkConst ``CategoryTheory.Category [← mkFreshLevelMVar, u]) e
        match ← synthInstance? ty with
        | some i => cat := s!"si:{i.getAppFn.constName?.getD `anonima}"
        | none => cat := "no"
      catch _ => cat := "error"
    let sep := ","
    return s!"D\t{n}\t{clase}\t{queEs}\t{sep.intercalate sobre.toList}\t{cat}"

/-- Las constantes que usa la DEFINICION de `n`: su tipo, su valor si es una
definicion, y los tipos de sus constructores si es una estructura. -/
def metamatUsa (n : Name) : MetaM (Array Name) := do
  let env ← getEnv
  let some ci := env.find? n | return #[]
  let mut us := ci.type.getUsedConstants
  if let .defnInfo dv := ci then
    us := us ++ dv.value.getUsedConstants
  if let .inductInfo iv := ci then
    for c in iv.ctors do
      if let some cc := env.find? c then
        us := us ++ cc.type.getUsedConstants
  return us

def metamatMain : MetaM Unit := do
  let env ← getEnv
  let cand := metamatCand.map String.toName
  let exist := metamatExist.map String.toName
  let mut C : NameSet := {}
  for n in cand do C := C.insert n
  let mut E : NameSet := {}
  for n in exist do E := E.insert n
  let mut out : Array String := #[]
  for n in cand do
    out := out.push (← try metamatDescribir n catch _ => pure s!"D\t{n}\terror\t\t\t\t")
  -- lo que usa cada candidato, de los existentes y de los otros candidatos
  for n in cand do
    if (env.find? n).isNone then continue
    let mut vistos : NameSet := {}
    for u in (← metamatUsa n) do
      if u != n && !vistos.contains u && (E.contains u || C.contains u) then
        vistos := vistos.insert u
        out := out.push s!"U\t{n}\t{u}"
    if isStructure env n then
      for p in (← getAllParentStructures n) do
        if p != n && (E.contains p || C.contains p) then
          out := out.push s!"H\t{n}\t{p}"
  -- que existentes usan a algun candidato: el candidato va DEBAJO de ellos
  for e in exist do
    if (env.find? e).isNone then continue
    let mut vistos : NameSet := {}
    for u in (← metamatUsa e) do
      if C.contains u && !vistos.contains u then
        vistos := vistos.insert u
        out := out.push s!"U\t{e}\t{u}"
    if isStructure env e then
      for p in (← getAllParentStructures e) do
        if C.contains p then
          out := out.push s!"H\t{e}\t{p}"
  IO.FS.writeFile "%(crudo)s" ("\n".intercalate out.toList)

#eval metamatMain
"""


def _fichas(texto):
    from scripts.contrapartes_formales import _fichas as f
    return f(texto)


def nombres_de(c: dict) -> list:
    out = []
    for campo in ("lean", "teoria"):
        for n in _fichas(c.get(campo) or ""):
            if n not in out:
                out.append(n)
    return out


def correr_lean(cand: list, exist: list) -> float:
    io.open(LEAN, "w", encoding="utf-8", newline="\n").write(PLANTILLA % {
        "cand": ", ".join('"%s"' % n for n in cand),
        "exist": ", ".join('"%s"' % n for n in exist),
        "crudo": CRUDO})
    if os.path.exists(CRUDO):
        os.remove(CRUDO)
    t0 = time.time()
    p = subprocess.run(["lake", "env", "lean", LEAN], cwd=RAIZ, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=5400)
    if p.returncode != 0 or not os.path.exists(CRUDO):
        print(p.stdout[-3000:], p.stderr[-1500:])
        raise SystemExit("Lean no produjo la salida")
    return time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reusar", action="store_true")
    args = ap.parse_args()

    import logging
    import warnings
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    from nucleo.graph.huella import huella, mathlib_fijada
    from nucleo.texto import normalizar
    from scripts.contrapartes_formales import cargar_grafo, nombres_por_concepto
    from scripts import generar_nodos_mathlib as G

    g = cargar_grafo()
    ids = set(g.skill_ids)
    choque_id = sorted(set(CANDIDATOS) & ids)
    if choque_id:
        raise SystemExit("ya existen en el grafo: %s" % choque_id)
    noms = nombres_por_concepto(g)
    exist = sorted({n for l in noms.values() for n, _ in l})
    dueno = collections.defaultdict(list)          # nombre -> conceptos que lo ofrecen
    for sid, l in noms.items():
        for n, _ in l:
            dueno[n].append(sid)
    cand = []
    for c in CANDIDATOS.values():
        for n in nombres_de(c):
            if n not in cand:
                cand.append(n)
    print("candidatos: %d · nombres a comprobar: %d · nombres existentes: %d"
          % (len(CANDIDATOS), len(cand), len(exist)))

    seg = None
    if not args.reusar:
        seg = correr_lean(cand, exist)
        print("Lean: %.0f s" % seg)

    desc, usa, extiende = {}, set(), set()
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t") + [""] * 6
        if c[0] == "D":
            desc[c[1]] = {"clase": c[2], "que_es": c[3],
                          "sobre": [x for x in c[4].split(",") if x], "categoria": c[5]}
        elif c[0] == "U":
            usa.add((c[1], c[2]))
        elif c[0] == "H":
            extiende.add((c[1], c[2]))

    # palabras clave que ya declara otro nodo
    kw_de = collections.defaultdict(list)
    for s in g.skills:
        for k in (s.metadata or {}).get("keywords") or []:
            kw_de[normalizar(k).strip()].append(s.id)

    # territorio: modulos de los nombres y teoremas sin ancla que ganan
    modulo_de = {}
    for f in ("sustantivos_mathlib.jsonl", "lemas_mathlib.jsonl"):
        for l in io.open(RAIZ + "/data/" + f, encoding="utf-8"):
            d = json.loads(l)
            modulo_de.setdefault(d["nombre"], d.get("modulo"))
    datos = G.recorrer()
    por_skill = json.load(io.open(G.MAPA, encoding="utf-8"))["por_skill"]
    cub = G.ramas_cubiertas(por_skill)

    def sin_ancla(mods: set) -> int:
        """Teoremas bajo estos modulos (con subarbol) que HOY no tienen ancla."""
        anclas = {m for ms in por_skill.values() for m in ms}
        total = 0
        for m_ in mods:
            rama = G.rama_de(m_)
            d = datos.get(rama)
            if not d:
                continue
            for f_, t in d["por_fichero"].items():
                bajo_nuevo = f_ == m_ or f_.startswith(m_ + ".")
                ya = any(f_ == a or f_.startswith(a + ".") for a in anclas)
                if bajo_nuevo and not ya:
                    total += t
        return total

    concepto_de = collections.defaultdict(set)   # nombre -> concepto(s): existentes y candidatos
    for n, ss in dueno.items():
        concepto_de[n].update(ss)
    for cid, c in CANDIDATOS.items():
        for n in nombres_de(c):
            concepto_de[n].add(cid)

    fichas = {}
    for cid, c in CANDIDATOS.items():
        ns = nombres_de(c)
        estado = {n: desc.get(n, {"clase": "sin sondear"}) for n in ns}
        mods = {modulo_de[n] for n in ns if modulo_de.get(n)}
        # flechas con evidencia: X -> cid si la definicion de un nombre de cid
        # usa/extiende uno de X; cid -> Y si la de un nombre de Y usa uno de cid
        padres, hijos = collections.defaultdict(list), collections.defaultdict(list)
        for n in ns:
            for (a, b) in usa | extiende:
                verbo = "extiende" if (a, b) in extiende else "usa"
                if a == n:
                    for x in concepto_de.get(b, ()):
                        if x != cid:
                            padres[x].append("%s %s %s" % (a, verbo, b))
                if b == n:
                    for y in concepto_de.get(a, ()):
                        if y != cid:
                            hijos[y].append("%s %s %s" % (a, verbo, b))
        comunes = {n: dueno[n] for n in ns if n in dueno}
        choques = {k: kw_de[normalizar(k).strip()] for k in c["keywords"]
                   if kw_de.get(normalizar(k).strip())}
        # marca que sugiere Lean, como contraste de la propuesta
        cats = [e["categoria"] for e in estado.values() if e.get("categoria", "").startswith("si")]
        qs = {e.get("que_es") for e in estado.values()}
        lean_dice = ("C: hay instancia de categoria (%s)" % cats[0] if cats else
                     "S: es una propiedad (Prop)" if qs == {"Prop"} else
                     "F u O: son terminos" if qs <= {"termino"} else
                     "C o S: es un tipo sin categoria propia")
        fichas[cid] = {
            **c, "nombres": estado, "modulos": sorted(mods),
            "teoremas_sin_ancla_que_gana": sin_ancla(mods),
            "padres_con_evidencia": {k: v[:3] for k, v in padres.items()},
            "hijos_con_evidencia": {k: v[:3] for k, v in hijos.items()},
            "nombres_ya_ofrecidos_por": comunes,
            "palabras_que_ya_declara_otro": choques,
            "lean_sugiere": lean_dice,
        }

    # informe
    for cid, f in fichas.items():
        malos = [n for n, e in f["nombres"].items()
                 if e["clase"] in ("falta", "namespace", "error", "sin sondear")]
        print("\n== %s (%s) marca propuesta %s · Lean: %s" % (cid, f["nombre"], f["marca"], f["lean_sugiere"]))
        print("   nombres: %s%s" % (", ".join("%s[%s/%s]" % (n, e["clase"], e.get("que_es", "")) for n, e in f["nombres"].items()),
                                   ("  ¡NO EXISTEN: %s!" % malos) if malos else ""))
        print("   territorio sin ancla que gana: %d teoremas" % f["teoremas_sin_ancla_que_gana"])
        print("   padres propuestos: %s · con evidencia: %s" % (f["padres"], {k: v[0] for k, v in f["padres_con_evidencia"].items()}))
        print("   hijos con evidencia: %s" % {k: v[0] for k, v in f["hijos_con_evidencia"].items()})
        if f["nombres_ya_ofrecidos_por"]:
            print("   nombres que ya ofrece otro: %s" % f["nombres_ya_ofrecidos_por"])
        if f["palabras_que_ya_declara_otro"]:
            print("   palabras que ya declara otro: %s" % f["palabras_que_ya_declara_otro"])

    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella(g), "mathlib": mathlib_fijada(), "fecha": time.strftime("%Y-%m-%d"),
        "segundos_lean": seg, "candidatos": fichas}, ensure_ascii=False, indent=1))
    print("\n-> %s" % SALIDA)


if __name__ == "__main__":
    main()
