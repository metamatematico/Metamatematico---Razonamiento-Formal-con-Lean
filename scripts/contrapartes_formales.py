# -*- coding: utf-8 -*-
"""Qué flechas del grafo de conceptos tienen contraparte en Mathlib, y cuál.

LA PREGUNTA
-----------
Una flecha `A -> B` del grafo dice «B se construye sobre A». La escribió una
persona. ¿Mathlib dice lo mismo? No hay un sí o un no: hay grados, y cada uno
lo decide Lean, no una lectura del texto.

    N4  teorema propio       un teorema de MetamathProver/ certifica la flecha
                             (metadatos `teorema_lean`; hoy 6)
    N3  extiende             la estructura de B tiene a la de A entre sus
                             padres: `Field` extiende `CommRing`
    N3  construcción         hay una declaración que de un objeto construye el
                             otro: `Ring.toAddCommGroup`, `Subgroup.toGroup`
    N2  usa                  la DEFINICIÓN de B menciona a A: `Subgroup` pide
                             `[Group G]`
    ·   teorema puente       hay teoremas de Mathlib cuyo enunciado menciona a
                             los dos. No es una flecha: es la frase que la
                             explica («se ve en `Subgroup.card_mul_index`»)
    N0  ninguna              navegación humana

Los nombres de cada concepto son los que ofrece al prompt
(`interpretacion.nombres_de_trabajo`) más su nombre categórico (`GrpCat`), y
Lean dice si existen. Un concepto sin ningún nombre no se puede someter a esta
prueba: su flecha queda como navegación por construcción, no por veredicto.

LA DIRECCIÓN
------------
`extiende` y `usa` son asimétricas y deciden la dirección: si es la definición
de A la que menciona a B, la flecha está AL REVÉS, y va a la lista de
sospechosas. `construcción` y `puente` no deciden dirección: de un grupo se
construye un subgrupo (`⊤`) y de un subgrupo un grupo (`Subgroup.toGroup`).

LO QUE ESTO MIDE ES EL ORDEN DE DEFINICIÓN, que no siempre es la convención
del grafo. La convención (A) de `nucleo/graph/no_delgado.py` lee `a -> b` como
un funtor I(b) -> I(a): de un objeto de b se extrae uno de a. Coinciden en el
caso corriente —`CommGroup` extiende `Group`, y el olvido va de CommGroup a
Group— pero no en las inclusiones: Mathlib define `Class := Set ZFSet`, así
que «la definición de Class usa ZFSet», y sin embargo la flecha
`zfc-classes -> zfc-sets` es correcta bajo (A), porque el funtor que existe es
la inclusión `Class.ofSet : ZFSet -> Class`. Una «invertida» es una sospecha
que revisa una persona, no un veredicto.

Y SOLO SE JUZGAN LOS MORFISMOS DE ORDEN (DEPENDENCY, SPECIALIZATION). Una
analogía o una traducción no dice qué va antes; hasta el 28-09 se les juzgaba
la dirección igual, y dos de las siete «invertidas» eran eso.

LOS NOMBRES QUE OFRECEN LOS DOS EXTREMOS NO CUENTAN. Si A y B ofrecen los dos
`ProbabilityTheory.Kernel`, «la definición de Kernel usa Measurable» habla de
la parte común, no de A frente a B. Así salía al revés
`probability-theory -> random-variables`.

LA PUERTA, ESCRITA ANTES DE MEDIR
---------------------------------
Esto no es una capacidad del decisor: no cambia nada de lo que corre. Es un
inventario para la explicabilidad y para la curación. Aun así lleva su nulo,
porque sin él un inventario miente igual que una medición:

  * EL NULO: los mismos cuatro tests sobre pares de conceptos que el grafo NO
    une, al azar, con semilla fija. Si las flechas no superan a esos pares en
    un nivel, en ese nivel la «contraparte» es ruido — típicamente de nombres
    que salen en todo (`Nat`, `Real`, `Type`), el fallo que L4 y φ ya
    tuvieron que quitar a mano. Por eso cada tasa sale dos veces: con los
    nombres PORTADORES y sin ellos.
  * LO QUE CONTARÍA COMO QUE SIRVE: que N2 o N3 superen al nulo por un factor
    claro, y que cada flecha con nivel traiga una declaración concreta que una
    persona pueda leer. Una flecha «confirmada» sin declaración que enseñar no
    sirve para explicar nada.
  * LA ALARMA: si el nulo sale tan alto como las flechas en N2, el test mide
    que los nombres existen en la misma biblioteca, no que se relacionan.

De paso sale gratis la otra mitad: pares que el grafo NO une y en los que Lean
sí ve una relación definicional. Son CANDIDATAS a flecha; qué entra lo decide
una persona.

COSTE
-----
Una compilación con `import Mathlib` que recorre la biblioteca entera una vez.
Sin API. `--reusar` vuelve a analizar la última salida de Lean sin compilar.

    python -m scripts.contrapartes_formales
    python -m scripts.contrapartes_formales --reusar
    python -m scripts.contrapartes_formales --importar Mathlib.Algebra.Field.Basic   # prueba rápida
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import logging
import os
import random
import re
import subprocess
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

R = "E:/Metamatematico/"
LEAN = R + "tmp/contrapartes.lean"
CRUDO = R + "tmp/contrapartes_lean.tsv"
SALIDA = R + "data/contrapartes_formales.json"
SEMILLA = 20260927

#: nombres que aparecen en casi todo: el tipo donde viven los números y poco
#: más. Una coincidencia en ellos no dice que dos conceptos se relacionen.
PORTADORES = frozenset({"Nat", "Int", "Real", "Rat", "Complex", "Fintype",
                        "Finset", "Set", "Type"})

#: Los morfismos que dicen qué va antes (`SkillCategory.ORDER_MORPHISMS`). Desde
#: el 02-10-2026 incluye STUDY, el orden de estudio: son las mismas flechas de
#: antes, separadas por lectura, y la población que se juzga no cambia.
ORDEN = frozenset({"DEPENDENCY", "SPECIALIZATION", "STUDY"})

_IDENT = re.compile(r"^[A-Za-z_][\w.'₀-₉]*$")


# ── el grafo y sus nombres ─────────────────────────────────────────────────
def cargar_grafo():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    return n._graph


def _fichas(texto: str) -> list:
    """«Algebra k L, Field + Fintype» -> ["Algebra", "Field", "Fintype"]."""
    out = []
    for trozo in re.split(r"[,+]", texto or ""):
        t = trozo.strip().split()
        if not t:
            continue
        nom = t[0]
        if nom in ("Type", "Prop", "Sort") or not _IDENT.match(nom):
            continue
        out.append(nom)
    return out


def nombres_por_concepto(graph) -> dict:
    """id -> [(nombre, origen)], origen ∈ {trabajo, categorica, ancla}.

    `ancla`: constantes que denotan el concepto solo para la correspondencia F
    (`interpretacion.Etiqueta.anclas`, tanda 3); el prompt no las ve."""
    from nucleo.graph import interpretacion as I
    res = {}
    for s in graph.skills:
        vistos, lista = set(), []
        for nom in _fichas(I.nombres_de_trabajo(s.id)):
            if nom not in vistos:
                vistos.add(nom)
                lista.append((nom, "trabajo"))
        et = I.VEREDICTO.get(s.id)
        for nom in _fichas(getattr(et, "lean", None) or ""):
            if nom not in vistos:
                vistos.add(nom)
                lista.append((nom, "categorica"))
        for nom in _fichas(", ".join(I.anclas_de(s.id))):
            if nom not in vistos:
                vistos.add(nom)
                lista.append((nom, "ancla"))
        if lista:
            res[s.id] = lista
    return res


# ── el programa de Lean ────────────────────────────────────────────────────
PLANTILLA = r"""import %(importar)s
open Lean Meta

set_option maxHeartbeats 0

def metamatNombres : Array String := #[%(nombres)s]

partial def metamatPartirPi : Expr → List Expr × Expr
  | .forallE _ d b _ => let (hs, c) := metamatPartirPi b; (d :: hs, c)
  | .mdata _ e => metamatPartirPi e
  | e => ([], e)

def metamatCabeza (e : Expr) : Option Name :=
  (metamatPartirPi e).2.getAppFn.constName?

/-- Los TRES MENORES por `Name.quickLt`, no los tres primeros que salgan: el
recorrido de `env.constants` no sigue siempre el mismo orden, y con «los
primeros» dos corridas sobre la misma Mathlib enseñaban ejemplos distintos. -/
def metamatMeter (ej : Array Name) (n : Name) : Array Name :=
  if ej.contains n then ej else
  let ej := (ej.push n).qsort Name.quickLt
  if ej.size > 3 then ej.pop else ej

abbrev MetamatTabla := Std.HashMap (Name × Name) (Nat × Array Name)

def metamatSumar (m : MetamatTabla) (k : Name × Name) (n : Name) : MetamatTabla :=
  match m.get? k with
  | some (c, ej) => m.insert k (c + 1, metamatMeter ej n)
  | none => m.insert k (1, #[n])

def metamatAcumular (S : NameSet) (acc : MetamatTabla × MetamatTabla)
    (n : Name) (ci : ConstantInfo) : MetamatTabla × MetamatTabla :=
  if n.isInternal then acc else
  match ci with
  | .thmInfo tv =>
    let us := (tv.type.getUsedConstants.filter S.contains).toList.eraseDups
    let pares := us.foldl (fun p a => us.foldl (fun q b =>
      if a.toString < b.toString then (a, b) :: q else q) p) []
    (pares.foldl (fun m k => metamatSumar m k n) acc.1, acc.2)
  | .defnInfo dv =>
    let (hs, c) := metamatPartirPi dv.type
    match c.getAppFn.constName? with
    | some cn =>
      if S.contains cn then
        let hh := (hs.filterMap metamatCabeza).eraseDups.filter
          (fun h => S.contains h && h != cn)
        (acc.1, hh.foldl (fun m h => metamatSumar m (h, cn) n) acc.2)
      else acc
    | none => acc
  | _ => acc

def metamatMain : MetaM Unit := do
  let env ← getEnv
  let nombres := metamatNombres.map String.toName
  let mut S : NameSet := {}
  let mut out : Array String := #[]
  for n in nombres do
    match env.find? n with
    | none => out := out.push s!"N\t{n}\tfalta"
    | some ci =>
      S := S.insert n
      let tipo := if isClass env n then "clase"
        else if isStructure env n then "estructura"
        else match ci with
          | .defnInfo _ => "def"
          | .inductInfo _ => "inductivo"
          | .thmInfo _ => "teorema"
          | .opaqueInfo _ => "opaco"
          | .axiomInfo _ => "axioma"
          | _ => "otro"
      out := out.push s!"N\t{n}\t{tipo}"
  for n in nombres do
    if !S.contains n then continue
    let some ci := env.find? n | continue
    if isStructure env n then
      for p in (← getAllParentStructures n) do
        if S.contains p && p != n then
          out := out.push s!"H\t{n}\t{p}"
    let mut usados : Array Name := ci.type.getUsedConstants
    if let some v := ci.value? then
      usados := usados ++ v.getUsedConstants
    if let .inductInfo iv := ci then
      for c in iv.ctors do
        if let some cc := env.find? c then
          usados := usados ++ cc.type.getUsedConstants
    let mut vistos : NameSet := {}
    for u in usados do
      if S.contains u && u != n && !vistos.contains u then
        vistos := vistos.insert u
        out := out.push s!"U\t{n}\t{u}"
  let (puentes, constr) := env.constants.fold (metamatAcumular S)
    (({} : MetamatTabla), ({} : MetamatTabla))
  let sep := ";"
  for ((a, b), (c, ej)) in puentes.toList do
    let ejs := sep.intercalate (ej.toList.map toString)
    out := out.push s!"P\t{a}\t{b}\t{c}\t{ejs}"
  for ((h, cn), (c, ej)) in constr.toList do
    let ejs := sep.intercalate (ej.toList.map toString)
    out := out.push s!"C\t{h}\t{cn}\t{c}\t{ejs}"
  IO.FS.writeFile "%(crudo)s" ("\n".intercalate out.toList)

#eval metamatMain
"""


def escribir_lean(nombres: list, importar: str) -> None:
    lista = ", ".join('"%s"' % n for n in nombres)
    io.open(LEAN, "w", encoding="utf-8", newline="\n").write(
        PLANTILLA % {"importar": importar, "nombres": lista, "crudo": CRUDO})


def correr_lean() -> float:
    if os.path.exists(CRUDO):
        os.remove(CRUDO)
    t0 = time.time()
    p = subprocess.run(["lake", "env", "lean", LEAN], cwd=R,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=5400)
    seg = time.time() - t0
    if p.returncode != 0 or not os.path.exists(CRUDO):
        print(p.stdout[-4000:])
        print(p.stderr[-2000:])
        raise SystemExit("Lean no produjo la salida (código %s)" % p.returncode)
    return seg


# ── leer lo que Lean dijo ──────────────────────────────────────────────────
def leer_crudo():
    tipo, padres, usa, puente, constr = {}, set(), set(), {}, {}
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0] == "N":
            tipo[c[1]] = c[2]
        elif c[0] == "H":
            padres.add((c[1], c[2]))            # c[1] extiende a c[2]
        elif c[0] == "U":
            usa.add((c[1], c[2]))               # la definición de c[1] usa c[2]
        elif c[0] == "P":
            ej = c[4].split(";") if len(c) > 4 and c[4] else []
            puente[frozenset((c[1], c[2]))] = (int(c[3]), ej)
        elif c[0] == "C":
            ej = c[4].split(";") if len(c) > 4 and c[4] else []
            constr[(c[1], c[2])] = (int(c[3]), ej)  # de c[1] se construye c[2]
    return tipo, padres, usa, puente, constr


def evidencia(A, B, noms, lean, sin_portadores=False):
    """Lo que Lean sabe del par de conceptos A -> B (A prerrequisito de B)."""
    tipo, padres, usa, puente, constr = lean
    ea = [n for n, _ in noms.get(A, []) if tipo.get(n, "falta") != "falta"]
    eb = [n for n, _ in noms.get(B, []) if tipo.get(n, "falta") != "falta"]
    if sin_portadores:
        ea = [n for n in ea if n not in PORTADORES]
        eb = [n for n in eb if n not in PORTADORES]
    # lo que ofrecen los dos extremos es la parte comun: no distingue A de B
    comunes = set(ea) & set(eb)
    ea = [n for n in ea if n not in comunes]
    eb = [n for n in eb if n not in comunes]
    ev = {"extiende": [], "extiende_al_reves": [], "construccion": [],
          "usa": [], "usa_al_reves": [], "puentes": 0, "puentes_ejemplos": []}
    for a in ea:
        for b in eb:
            if a == b:
                continue
            if (b, a) in padres:
                ev["extiende"].append("%s extiende %s" % (b, a))
            if (a, b) in padres:
                ev["extiende_al_reves"].append("%s extiende %s" % (a, b))
            for x, y in ((b, a), (a, b)):
                if (x, y) in constr:
                    c, ej = constr[(x, y)]
                    ev["construccion"].append("de %s se construye %s: %d (%s)"
                                              % (x, y, c, ", ".join(ej[:2])))
            if (b, a) in usa:
                ev["usa"].append("la definición de %s usa %s" % (b, a))
            if (a, b) in usa:
                ev["usa_al_reves"].append("la definición de %s usa %s" % (a, b))
            p = puente.get(frozenset((a, b)))
            if p:
                ev["puentes"] += p[0]
                ev["puentes_ejemplos"] += p[1]
    ev["puentes_ejemplos"] = sorted(set(ev["puentes_ejemplos"]),
                                    key=lambda x: (len(x), x))[:3]
    adelante = bool(ev["extiende"] or ev["usa"])
    atras = bool(ev["extiende_al_reves"] or ev["usa_al_reves"])
    if ev["extiende"] or ev["extiende_al_reves"] or ev["construccion"]:
        nivel = "N3"
    elif ev["usa"] or ev["usa_al_reves"]:
        nivel = "N2"
    elif ev["puentes"]:
        nivel = "puente"
    else:
        nivel = "N0"
    direccion = ("confirma" if adelante else "invierte" if atras
                 else "sin dirección")
    return nivel, direccion, ev


def tasas(pares, noms, lean, sin_portadores=False) -> dict:
    c = collections.Counter()
    for A, B in pares:
        nivel, direc, ev = evidencia(A, B, noms, lean, sin_portadores)
        c["total"] += 1
        c["N3"] += nivel == "N3"
        c["N3 o N2"] += nivel in ("N3", "N2")
        c["alguna"] += nivel != "N0"
        c["con puente"] += ev["puentes"] > 0
        c["confirma"] += direc == "confirma"
        c["invierte"] += direc == "invierte"
    t = c["total"] or 1
    return {k: (round(100.0 * v / t, 1) if k != "total" else v)
            for k, v in c.items()}


# ── el análisis ─────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reusar", action="store_true",
                    help="analiza la última salida de Lean sin compilar")
    ap.add_argument("--importar", default="Mathlib",
                    help="módulo a importar; `Mathlib` para la medición real")
    args = ap.parse_args()

    from nucleo.graph.huella import huella
    graph = cargar_grafo()
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    noms = nombres_por_concepto(graph)
    todos = sorted({n for lista in noms.values() for n, _ in lista})
    print("conceptos con nombres: %d · nombres distintos: %d"
          % (len(noms), len(todos)))

    seg = None
    if not args.reusar:
        escribir_lean(todos, args.importar)
        print("compilando con `import %s` ..." % args.importar)
        seg = correr_lean()
        print("  Lean: %.0f s" % seg)
    lean = leer_crudo()
    tipo = lean[0]
    faltan = sorted(n for n in todos if tipo.get(n, "falta") == "falta")
    print("nombres que Lean no encuentra: %d %s" % (len(faltan), faltan[:12]))

    # las flechas, por grupo
    def grupo(m) -> str:
        t = m.morphism_type.name
        c = (m.metadata or {}).get("construccion")
        if t == "ANALOGY":
            return "analogía"
        if t == "TRANSLATION":
            return "traducción"
        if c == "jerarquia":
            return "jerarquía de módulos"
        if c == "cobertura":
            return "cosido a área"
        return "dependencia a mano"

    flechas, sin_nombres = [], collections.Counter()
    unidos = set()
    for m in graph.morphisms:
        if m.morphism_type.name == "IDENTITY":
            continue
        unidos.add(frozenset((m.source_id, m.target_id)))
        if m.source_id in noms and m.target_id in noms:
            flechas.append(m)
        else:
            sin_nombres[grupo(m)] += 1

    try:
        fm = json.load(io.open(R + "data/funtor_mathlib.json", encoding="utf-8"))
        inv_imports = {tuple(p) for p in fm.get("lista_invertidas", [])}
        ind_imports = {tuple(p) for p in fm.get("lista_independientes", [])}
    except Exception:                                          # noqa: BLE001
        inv_imports, ind_imports = set(), set()

    filas = []
    for m in flechas:
        A, B = m.source_id, m.target_id
        nivel, direc, ev = evidencia(A, B, noms, lean)
        if m.morphism_type.name not in ORDEN:
            direc = "no se juzga: no es de orden"
        nivel_sp, _, _ = evidencia(A, B, noms, lean, sin_portadores=True)
        md = m.metadata or {}
        if md.get("teorema_lean"):
            nivel = "N4"
        filas.append({
            "de": A, "a": B, "tipo": m.morphism_type.name, "grupo": grupo(m),
            "nivel": nivel, "nivel_sin_portadores": nivel_sp,
            "direccion": direc, "teorema_lean": md.get("teorema_lean"),
            "construccion_declarada": md.get("construccion"),
            "imports": ("invertida" if (A, B) in inv_imports else
                        "independiente" if (A, B) in ind_imports else None),
            "nombres_de": [n for n, _ in noms[A]],
            "nombres_a": [n for n, _ in noms[B]],
            "evidencia": ev,
        })

    # el nulo: pares con nombres que el grafo NO une, al azar
    rnd = random.Random(SEMILLA)
    ids = sorted(noms)
    pares_arista = [(f["de"], f["a"]) for f in filas
                    if f["grupo"] == "dependencia a mano"]
    nulo = set()
    while len(nulo) < 3 * max(1, len(pares_arista)):
        a, b = rnd.sample(ids, 2)
        if frozenset((a, b)) not in unidos:
            nulo.add((a, b))
    nulo = sorted(nulo)

    resumen = {}
    for g in sorted({f["grupo"] for f in filas}):
        pares = [(f["de"], f["a"]) for f in filas if f["grupo"] == g]
        resumen[g] = {"con portadores": tasas(pares, noms, lean),
                      "sin portadores": tasas(pares, noms, lean, True)}
        if g in ("analogía", "traducción"):          # no son de orden
            for var in resumen[g].values():
                var["confirma"] = var["invierte"] = None
    resumen["NULO: pares que el grafo no une"] = {
        "con portadores": tasas(nulo, noms, lean),
        "sin portadores": tasas(nulo, noms, lean, True)}

    # candidatas: pares no unidos donde Lean ve una relación definicional.
    # Se descartan las que el grafo ya tiene POR CAMINO: si A llega a B por
    # dependencias, «Field extiende AddCommGroup» no le enseña nada nuevo a un
    # grafo que ya dice abelian-groups -> ring-theory -> field-theory.
    import networkx as nx
    dag = nx.DiGraph()
    dag.add_edges_from((m.source_id, m.target_id) for m in graph.morphisms
                       if m.morphism_type.name == "DEPENDENCY")
    alcanza = {a: (nx.descendants(dag, a) if a in dag else set()) for a in ids}
    candidatas = []
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if frozenset((a, b)) in unidos:
                continue
            for A, B in ((a, b), (b, a)):
                if B in alcanza.get(A, ()):
                    continue
                nivel, direc, ev = evidencia(A, B, noms, lean, True)
                if direc == "confirma" and nivel in ("N3", "N2"):
                    candidatas.append({"de": A, "a": B, "nivel": nivel,
                                       "por": (ev["extiende"] + ev["usa"])[:3],
                                       "puentes": ev["puentes"],
                                       "ejemplos": ev["puentes_ejemplos"]})
    candidatas.sort(key=lambda c: (c["nivel"] != "N3", -c["puentes"]))

    # informe
    print("\nFLECHAS CON NOMBRES EN LOS DOS EXTREMOS: %d de %d"
          % (len(filas), len(filas) + sum(sin_nombres.values())))
    print("sin nombres en algún extremo (no se pueden someter):",
          dict(sin_nombres))
    niv = collections.Counter((f["grupo"], f["nivel"]) for f in filas)
    for g in sorted({f["grupo"] for f in filas}):
        print("  %-22s %s" % (g, {k[1]: v for k, v in niv.items() if k[0] == g}))
    print("\nTASAS (%) CONTRA EL NULO")
    for g, r in resumen.items():
        for var in ("con portadores", "sin portadores"):
            t = r[var]
            dirs = ("confirma %5.1f · invierte %5.1f" % (t["confirma"], t["invierte"])
                    if t["confirma"] is not None else "dirección: no se juzga")
            print("  %-34s %-15s n=%-4s N3 %5.1f · N3|N2 %5.1f · puente %5.1f · %s"
                  % (g, var, t["total"], t["N3"], t["N3 o N2"],
                     t["con puente"], dirs))
    inv = [f for f in filas if f["direccion"] == "invierte"]
    print("\nFLECHAS QUE LEAN VE AL REVÉS: %d" % len(inv))
    for f in inv[:15]:
        print("  %s -> %s   %s" % (f["de"], f["a"],
                                   (f["evidencia"]["extiende_al_reves"]
                                    + f["evidencia"]["usa_al_reves"])[:2]))
    print("\nCANDIDATAS A FLECHA NUEVA (N3/N2, sin portadores): %d"
          % len(candidatas))
    for c in candidatas[:15]:
        print("  %s -> %s  %s  %s" % (c["de"], c["a"], c["nivel"], c["por"][:1]))

    from nucleo.graph.huella import mathlib_fijada
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella(graph),
        "mathlib": mathlib_fijada(),
        "fecha": time.strftime("%Y-%m-%d"),
        "importar": args.importar,
        "segundos_lean": seg,
        "semilla_nulo": SEMILLA,
        "portadores": sorted(PORTADORES),
        "conceptos_con_nombres": len(noms),
        "nombres": len(todos),
        "nombres_que_faltan": faltan,
        "sin_nombres_por_grupo": dict(sin_nombres),
        "resumen": resumen,
        "flechas": filas,
        "invertidas": [[f["de"], f["a"]] for f in inv],
        "candidatas": candidatas[:300],
    }, ensure_ascii=False, indent=1))
    print("\nescrito", SALIDA)


if __name__ == "__main__":
    main()
