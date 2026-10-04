# -*- coding: utf-8 -*-
"""Las dos categorías, demostradas en Lean con los datos reales.

LA PREGUNTA (03-10-2026)
------------------------
Llamamos «dos categorías» al grafo y a Mathlib, unidas por un funtor. ¿Lo son,
y de qué tipo? Hasta hoy había teoremas generales —un preorden es una
categoría delgada, sus colímites son supremos— y uno que decía demostrar que
el grafo es una categoría y demostraba `True`. Aquí se demuestra sobre los
objetos concretos.

LO QUE GENERA
-------------
`MetamathProver/Verdad/LasDosCategorias.lean`, nuestra categoría-grafo:
  * el orden de estudio y el de Lean, cada uno como `GrafoOrdenado`: un orden
    parcial de todos los nodos, luego una categoría DELGADA y ESQUELÉTICA. El
    certificado de que no hay ciclos es la numeración: los nodos van en orden
    topológico, así que cada arista sube de índice y `decide` lo comprueba;
  * K, la categoría de firmas (`multiplicidad_declarada.CategoriaDeFirmas`):
    todas las aristas con su construcción. Es una categoría y NO es delgada:
    hay dos morfismos distintos de ring-theory a field-theory.

`MetamathProver/Verdad/JerarquiaCategoria.lean`, la categoría de Lean en la
jerarquía algebraica (la de `scripts/jerarquia_de_mathlib.py`):
  * el orden parcial de las 70 clases, generado por sus cubrimientos;
  * cada cubrimiento realizado por una instancia de Mathlib (`inferInstance`,
    comprobado por el kernel), y cada diamante cerrado por
    `with_reducible_and_instances rfl`: las instancias forman de verdad una
    categoría delgada;
  * F no es un funtor entre los dos órdenes. Hasta la tanda 3 bastaba con
    «group-theory precede a ring-theory y Group no está debajo de Ring»; desde
    que un concepto denota varias clases hay que demostrar que NINGUNA
    elección de una clase por concepto es monótona (`testigo_de_F`).

COSTE: dos compilaciones; la de la jerarquía importa Mathlib entero.

    python -m scripts.dos_categorias_en_lean
"""
from __future__ import annotations

import collections
import io
import json
import os
import subprocess
import sys
import time
import warnings
import logging

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

NUESTRA = RAIZ + "/MetamathProver/Verdad/LasDosCategorias.lean"
LEAN = RAIZ + "/MetamathProver/Verdad/JerarquiaCategoria.lean"
VOLCADO = RAIZ + "/tmp/jerarquia.tsv"
SALIDA = RAIZ + "/data/dos_categorias.json"
TROZO = 150          # elementos por trozo de lista: listas enormes ahogan al elaborador


def topologico(nodos, aristas):
    """Orden topológico determinista (Kahn, desempate por nombre)."""
    import heapq
    entra = {x: 0 for x in nodos}
    sale = collections.defaultdict(list)
    for a, b in aristas:
        sale[a].append(b)
        entra[b] += 1
    cola = [x for x in nodos if entra[x] == 0]
    heapq.heapify(cola)
    orden = []
    while cola:
        x = heapq.heappop(cola)
        orden.append(x)
        for y in sorted(sale[x]):
            entra[y] -= 1
            if entra[y] == 0:
                heapq.heappush(cola, y)
    if len(orden) != len(nodos):
        raise SystemExit("hay un ciclo: el orden no es parcial")
    return orden


def lista_lean(nombre, tipo, elementos, fmt):
    """`def nombre : tipo := t0 ++ t1 ++ ...`, en trozos."""
    trozos = [elementos[i:i + TROZO] for i in range(0, len(elementos), TROZO)] or [[]]
    out = []
    for k, t in enumerate(trozos):
        out.append("def %s_%d : %s :=\n  [%s]\n" % (nombre, k, tipo, ",\n   ".join(fmt(x) for x in t)))
    out.append("def %s : %s := %s\n" % (nombre, tipo, " ++ ".join("%s_%d" % (nombre, k) for k in range(len(trozos)))))
    return "\n".join(out)


def cadena(s):
    return '"%s"' % s.replace("\\", "\\\\").replace('"', '\\"')


# ── nuestra categoría-grafo ─────────────────────────────────────────────────
def nuestra(graph):
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.multiplicidad_declarada import firma_de
    from nucleo.types import MorphismType

    nodos = sorted(graph.skill_ids)

    def orden(tipos):
        return sorted({(m.source_id, m.target_id) for m in graph.morphisms
                       if m.morphism_type in tipos and m.source_id != m.target_id
                       and graph.en_orden(m, tipos)})

    ordenes = {}
    for clave, tipos in (("Estudio", SkillCategory.ORDER_MORPHISMS),
                         ("Lean", SkillCategory.LEAN_ORDER)):
        ar = orden(tipos)
        topo = topologico(nodos, ar)
        idx = {x: i for i, x in enumerate(topo)}
        ordenes[clave] = {"nombres": topo, "idx": idx,
                          "aristas": sorted((idx[a], idx[b]) for a, b in ar)}

    # K: todas las aristas salvo las identidades, con la numeración del estudio
    idx = ordenes["Estudio"]["idx"]
    k = []
    for m in graph.morphisms:
        if m.morphism_type == MorphismType.IDENTITY:
            continue
        k.append((idx[m.source_id], idx[m.target_id], list(firma_de(m)), m.source_id, m.target_id))
    k.sort(key=lambda t: (t[0], t[1], t[2]))
    rt, ft = idx["ring-theory"], idx["field-theory"]
    entre = [(i, t) for i, t in enumerate(k) if t[0] == rt and t[1] == ft]
    generica = next(i for i, t in entre if t[2] == [])
    matrices = next(i for i, t in entre if t[2] == ["anillo-matrices"])
    return ordenes, k, {"rt": rt, "ft": ft, "generica": generica, "matrices": matrices,
                        "entre": len(entre), "firmas_entre": sorted(t[2] for _i, t in entre)}


def escribir_nuestra(graph, ordenes, k, kk, huella):
    nn = len(ordenes["Estudio"]["nombres"])
    t = ["-- GENERADO por scripts/dos_categorias_en_lean.py: no editar a mano.",
         "-- Grafo: %d nodos · %d morfismos · huella %s" % (huella["nodos"], huella["morfismos"], huella["hash"]),
         "import MetamathProver.CategoryFoundations.DosCategorias",
         "",
         "/-!",
         "# Nuestra categoría-grafo, demostrada sobre los datos",
         "",
         "Los %d nodos del grafo, con las flechas tal como las carga el runtime." % nn,
         "",
         "* **El orden de estudio** (`DEPENDENCY`, `SPECIALIZATION` y `STUDY`, con la",
         "  regla de que una flecha de estudio manda sobre la dependencia contraria) y",
         "  **el orden de Lean** (`DEPENDENCY` y `SPECIALIZATION`) son cada uno un",
         "  orden parcial de %d objetos: una categoría delgada y esquelética. El" % nn,
         "  certificado de que no tienen ciclos es la numeración, topológica en cada",
         "  orden: toda arista sube de índice.",
         "* **K**, la categoría de firmas, con todas las aristas y su construcción, es",
         "  una categoría y no es delgada: hay dos morfismos distintos de",
         "  ring-theory a field-theory, el genérico y el anillo de matrices.",
         "-/",
         "",
         "set_option maxRecDepth 100000",
         "",
         "namespace MetamathProver.LasDosCategorias",
         "",
         "open MetamathProver.DosCategorias CategoryTheory",
         ""]
    for clave, o in ordenes.items():
        t.append("/-! ## El orden de %s -/\n" % ("estudio" if clave == "Estudio" else "Lean"))
        t.append(lista_lean("nombres" + clave, "List String", o["nombres"], cadena))
        t.append(lista_lean("aristas" + clave, "List (ℕ × ℕ)", o["aristas"], lambda e: "(%d, %d)" % e))
        t.append("/-- El orden %s: %d flechas entre %d objetos. -/" % (
            "de estudio" if clave == "Estudio" else "de Lean", len(o["aristas"]), len(o["nombres"])))
        t.append("def orden%s : GrafoOrdenado where\n  n := %d\n  aristas := aristas%s\n"
                 "  rango := id\n  sube := by decide\n" % (clave, len(o["nombres"]), clave))
        t.append("/-- **Es una categoría delgada**: entre dos nodos, a lo sumo una flecha. -/")
        t.append("theorem %s_delgada (a b : orden%s.Obj) (f g : a ⟶ b) : f = g :=\n"
                 "  orden%s.delgada a b f g\n" % (clave.lower(), clave, clave))
        t.append("/-- **Y esquelética**: dos nodos isomorfos son el mismo. -/")
        t.append("theorem %s_esqueletica : Skeletal orden%s.Obj := orden%s.esqueletica\n"
                 % (clave.lower(), clave, clave))
    t.append("/-! ## K, la categoría de firmas: todas las aristas con su construcción -/\n")
    t.append(lista_lean("aristasK", "List (ℕ × ℕ × List String)", k,
                        lambda e: "(%d, %d, [%s])" % (e[0], e[1], ", ".join(cadena(x) for x in e[2]))))
    t.append("/-- El grafo entero como carcaj: una flecha por arista. -/")
    t.append("instance carcajK : Quiver (Fin %d) where\n"
             "  Hom a b := {i : Fin aristasK.length //\n"
             "    (aristasK.get i).1 = a.val ∧ (aristasK.get i).2.1 = b.val}\n" % len(ordenes["Estudio"]["nombres"]))
    t.append("/-- La construcción de cada arista. -/")
    t.append("def etiquetaK {a b : Fin %d} (e : a ⟶ b) : List String := (aristasK.get e.1).2.2\n"
             % len(ordenes["Estudio"]["nombres"]))
    t.append("def ringTheory : Fin %d := ⟨%d, by decide⟩" % (len(ordenes["Estudio"]["nombres"]), kk["rt"]))
    t.append("def fieldTheory : Fin %d := ⟨%d, by decide⟩\n" % (len(ordenes["Estudio"]["nombres"]), kk["ft"]))
    t.append("/-- La flecha genérica de ring-theory a field-theory. -/")
    t.append("def generica : ringTheory ⟶ fieldTheory := Subtype.mk ⟨%d, by decide⟩ (by decide)\n" % kk["generica"])
    t.append("/-- La del anillo de matrices sobre el cuerpo. -/")
    t.append("def matrices : ringTheory ⟶ fieldTheory := Subtype.mk ⟨%d, by decide⟩ (by decide)\n" % kk["matrices"])
    t.append("/-- **K no es delgada**: el camino genérico y el del anillo de matrices son\n"
             "dos morfismos distintos de ring-theory a field-theory. -/")
    t.append("theorem K_no_es_delgada :\n"
             "    deCamino (@etiquetaK) (a := ringTheory) (b := fieldTheory) generica.toPath ≠\n"
             "      deCamino (@etiquetaK) (a := ringTheory) (b := fieldTheory) matrices.toPath :=\n"
             "  no_delgada_si_firmas_distintas _ _ _ (by decide)\n")
    t.append("end MetamathProver.LasDosCategorias\n")
    io.open(NUESTRA, "w", encoding="utf-8", newline="\n").write("\n".join(t))


# ── la de Lean: la jerarquía algebraica ────────────────────────────────────
def jerarquia():
    from scripts.jerarquia_de_mathlib import leer, Preorden
    v = leer(VOLCADO)
    P = Preorden(v["clases"], v["orden"])
    cub = P.cubrimientos()
    topo = topologico(P.objetos, cub)
    idx = {x: i for i, x in enumerate(topo)}
    diamantes = [(x, z, y) for x, z, y, ok in v["diamantes"]]
    fallan = [d for d in v["diamantes"] if not d[3]]
    return {"P": P, "cub": cub, "topo": topo, "idx": idx, "diamantes": diamantes,
            "fallan": fallan, "clases": v["clases"]}


def escribir_lean(J, ordenes, huella, F):
    P, idx = J["P"], J["idx"]
    t = ["-- GENERADO por scripts/dos_categorias_en_lean.py: no editar a mano.",
         "-- Grafo: %d nodos · %d morfismos · huella %s" % (huella["nodos"], huella["morfismos"], huella["hash"]),
         "import Mathlib",
         "import MetamathProver.Verdad.LasDosCategorias",
         "",
         "/-!",
         "# La categoría de Lean, en la jerarquía algebraica, demostrada",
         "",
         "Las %d clases de un solo argumento de `Mathlib.Algebra.{Group,GroupWithZero,"
         % len(J["topo"]),
         "Ring,Field}.Defs`, con el orden que decide la síntesis de instancias",
         "(`Verdad/Jerarquia.lean`).",
         "",
         "* Es la categoría de un **orden parcial** de %d objetos, generado por %d"
         % (len(J["topo"]), len(J["cub"])),
         "  cubrimientos: delgada y esquelética.",
         "* Cada cubrimiento es una **instancia** de Mathlib: un término que el kernel",
         "  comprueba.",
         "* Es delgada **de verdad**, no solo por definición: cada uno de los %d"
         % len(J["diamantes"]),
         "  diamantes —sacar `X` de `Y` directamente o pasando por `Z`— cierra por",
         "  `with_reducible_and_instances rfl`.",
         "* **F no es un funtor** entre nuestros órdenes y este: ninguna elección de",
         "  una clase por concepto respeta a la vez monoids → monoids-with-zero",
         "  (multiplicativo) y monoids → group-theory → abelian-groups → ring-theory",
         "  (aditivo).",
         "-/",
         "",
         "set_option maxRecDepth 100000",
         "set_option maxHeartbeats 0",
         "",
         "namespace MetamathProver.JerarquiaCategoria",
         "",
         "open MetamathProver.DosCategorias CategoryTheory",
         "",
         lista_lean("clases", "List String", J["topo"], cadena),
         lista_lean("cubrimientos", "List (ℕ × ℕ)", sorted((idx[a], idx[b]) for a, b in J["cub"]),
                    lambda e: "(%d, %d)" % e),
         "/-- El orden de las clases: X ≤ Y si todo Y es un X. -/",
         "def jerarquia : GrafoOrdenado where\n  n := %d\n  aristas := cubrimientos\n"
         "  rango := id\n  sube := by decide\n" % len(J["topo"]),
         "/-- **Es una categoría delgada.** -/",
         "theorem jerarquia_delgada (a b : jerarquia.Obj) (f g : a ⟶ b) : f = g :=\n"
         "  jerarquia.delgada a b f g\n",
         "/-- **Y esquelética.** -/",
         "theorem jerarquia_esqueletica : Skeletal jerarquia.Obj := jerarquia.esqueletica\n",
         "/-! ## Cada cubrimiento es una instancia de Mathlib -/\n"]
    for a, b in sorted(J["cub"], key=lambda p: (idx[p[0]], idx[p[1]])):
        t.append("example (α : Type) [%s α] : %s α := inferInstance" % (b, a))
    t.append("\n/-! ## Delgada de verdad: cada diamante conmuta\n\n"
             "`via_X_Z α` es la instancia de `X` que sale de una de `Z`. Para cada\n"
             "`X < Z < Y`, la `X` que sale de `Y` directamente es la misma que sale\n"
             "pasando por `Z`. -/\n")
    pares = sorted({(x, z) for x, z, _y in J["diamantes"]})
    for x, z in pares:
        t.append("@[reducible] def via_%s_%s (α : Type) [%s α] : %s α := inferInstance" % (x, z, z, x))
    t.append("")
    for x, z, y in J["diamantes"]:
        t.append("example (α : Type) [%s α] : (inferInstance : %s α) = via_%s_%s α := by\n"
                 "  with_reducible_and_instances rfl" % (y, x, x, z))
    t += f_no_es_funtor(J, ordenes, F)
    t.append("end MetamathProver.JerarquiaCategoria\n")
    io.open(LEAN, "w", encoding="utf-8", newline="\n").write("\n".join(t))
    return len(pares)


# ── F no es un funtor ──────────────────────────────────────────────────────
#: El testigo: cuatro flechas de nuestro orden que ninguna elección de clases
#: respeta a la vez (ver `testigo_de_F`).
TESTIGO = [("monoids", "monoids-with-zero"), ("monoids", "group-theory"),
           ("group-theory", "abelian-groups"), ("abelian-groups", "ring-theory")]


def testigo_de_F(graph, J, ordenes) -> dict:
    """Por qué F no es un funtor, con las denotaciones de hoy.

    DESDE LA TANDA 3 (03-10-2026) un concepto denota varias clases: monoids,
    `Monoid` y `AddMonoid`; group-theory, `Group` y `AddGroup`. Ya no vale «Group
    no está debajo de Ring»: group-theory puede elegir `AddGroup`. Lo que hay que
    demostrar es que NINGUNA elección de una clase por concepto hace monótona a
    F, y el testigo son cuatro flechas:

        abelian-groups -> ring-theory    obliga a AddCommGroup (CommGroup no está
                                         debajo de ningún anillo)
        group-theory -> abelian-groups   obliga a una clase aditiva de grupo
        monoids -> group-theory          obliga a un monoide aditivo
        monoids -> monoids-with-zero     y ningún monoide aditivo está debajo de
                                         un monoide con cero

    Python calcula los conjuntos y comprueba la cadena; Lean la vuelve a
    decidir (`paso1` a `paso4`) con una tabla de «lo que está por encima» que
    demuestra cerrada.
    """
    from scripts.verdad_en_lean import denotaciones
    P = J["P"]
    clases = set(P.objetos)
    den = {c: sorted(set(ns) & clases) for c, ns in denotaciones(graph).items()
           if set(ns) & clases}

    def le(x, y):
        return x == y or y in P.arriba[x]

    for clave in ("Lean", "Estudio"):
        for a, b in TESTIGO:
            o = ordenes[clave]
            assert (o["idx"][a], o["idx"][b]) in o["aristas"], (clave, a, b)
    m, z, g, ag, r = (den["monoids"], den["monoids-with-zero"], den["group-theory"],
                      den["abelian-groups"], den["ring-theory"])
    acg = "AddCommGroup"
    assert all(a == acg for a in ag for y in r if le(a, y)), "paso 1"
    adit_g = sorted(x for x in g if le(x, acg))
    adit_m = sorted(x for x in m if any(le(x, y) for y in adit_g))
    assert adit_g and adit_m
    assert not any(le(x, y) for x in adit_m for y in z), "paso 4"
    # cada flecha del orden de Lean entre conceptos con clases, sola, y la
    # consistencia de arcos sobre todas
    o = ordenes["Lean"]
    nombres = o["nombres"]
    flechas = [(nombres[i], nombres[j]) for i, j in o["aristas"]
               if nombres[i] in den and nombres[j] in den]
    sola = {"%s -> %s" % (a, b): sum(1 for x in den[a] for y in den[b] if le(x, y))
            for a, b in flechas}
    dom = {c: set(den[c]) for e in flechas for c in e}
    cambio = True
    while cambio:
        cambio = False
        for a, b in flechas:
            na = {x for x in dom[a] if any(le(x, y) for y in dom[b])}
            nb = {y for y in dom[b] if any(le(x, y) for x in dom[a])}
            if na != dom[a] or nb != dom[b]:
                dom[a], dom[b], cambio = na, nb, True
    return {"den": den, "aditivos_group_theory": adit_g, "aditivos_monoids": adit_m,
            "testigo": ["%s -> %s" % e for e in TESTIGO],
            "cada_flecha_sola": sola,
            "ninguna_sola_vacia": all(v > 0 for v in sola.values()),
            "consistencia_de_arcos_vacia": sorted(c for c, d in dom.items() if not d)}


def f_no_es_funtor(J, ordenes, F) -> list:
    idx = J["idx"]
    den = F["den"]
    fuentes = sorted({idx[x] for c in ("monoids", "group-theory", "abelian-groups")
                      for x in den[c]})
    P = J["P"]
    filas = [sorted(idx[y] for y in P.arriba[x] | {x}) if idx[x] in fuentes else []
             for x in J["topo"]]

    def lista(xs):
        return "[%s]" % ", ".join(str(i) for i in xs)

    def ids(c):
        return lista(sorted(idx[x] for x in den[c]))

    t = ["\n/-! ## F no es un funtor entre los dos órdenes\n\n"
         "Un concepto denota varias clases —monoids, `Monoid` y `AddMonoid`;\n"
         "group-theory, `Group` y `AddGroup`—, así que la pregunta es si ALGUNA\n"
         "elección de una clase por concepto hace monótona a F. Cada flecha, sola,\n"
         "admite alguna; ninguna elección sirve para todas a la vez. El testigo son\n"
         "cuatro flechas de nuestro orden (en el de Lean y en el de estudio):\n\n"
         "* abelian-groups → ring-theory obliga a `AddCommGroup`: `CommGroup` no\n"
         "  está debajo de ningún anillo (`paso1`);\n"
         "* group-theory → abelian-groups obliga a una clase aditiva (`paso2`);\n"
         "* monoids → group-theory obliga a un monoide aditivo (`paso3`);\n"
         "* monoids → monoids-with-zero, y ningún monoide aditivo está debajo de un\n"
         "  monoide con cero (`paso4`).\n\n"
         "`sobre` es, para cada clase de la que sale una flecha del testigo, la lista\n"
         "de las que están por encima; Lean comprueba que es cerrada, y con eso\n"
         "`menor` se lee como un `Bool` (`DosCategorias.alcanza_en`). -/\n",
         "/-- Lo que está por encima de cada clase que hace falta (vacía en las demás). -/",
         lista_lean("sobre", "List (List ℕ)", filas, lista),
         "/-- `x ≤ y` en la jerarquía, leído en la tabla. -/",
         "def B (x y : ℕ) : Bool := (sobre.getD x []).contains y\n",
         "/-- Las clases de las que sale una flecha del testigo. -/",
         "def fuentes : List ℕ := %s\n" % lista(fuentes),
         "/-- La tabla es de verdad lo que está por encima: contiene a cada clase y es\n"
         "cerrada por los cubrimientos. -/",
         "theorem sobre_cerrada : ∀ x ∈ fuentes, B x x = true ∧\n"
         "    ∀ e ∈ cubrimientos, B x e.1 = true → B x e.2 = true := by decide\n",
         "theorem menor_B {x : ℕ} (hx : x ∈ fuentes) {a b : jerarquia.Obj}\n"
         "    (ha : (a : Fin jerarquia.n).val = x) (h : jerarquia.menor a b) :\n"
         "    B x (b : Fin jerarquia.n).val = true :=\n"
         "  jerarquia.alcanza_en (B x) (sobre_cerrada x hx).2\n"
         "    (by rw [ha]; exact (sobre_cerrada x hx).1) h\n",
         "/-- Las clases que denota cada concepto del testigo. -/",
         "def denMonoids : List ℕ := %s" % ids("monoids"),
         "def denMonoidesConCero : List ℕ := %s" % ids("monoids-with-zero"),
         "def denGrupos : List ℕ := %s" % ids("group-theory"),
         "def denAbelianos : List ℕ := %s" % ids("abelian-groups"),
         "def denAnillos : List ℕ := %s" % ids("ring-theory"),
         "def addCommGroup : ℕ := %d" % idx["AddCommGroup"],
         "def gruposAditivos : List ℕ := %s" % lista(sorted(idx[x] for x in F["aditivos_group_theory"])),
         "def monoidesAditivos : List ℕ := %s\n" % lista(sorted(idx[x] for x in F["aditivos_monoids"])),
         "theorem fuentes_bien : (∀ x ∈ denMonoids, x ∈ fuentes) ∧ (∀ x ∈ denGrupos, x ∈ fuentes) ∧\n"
         "    (∀ x ∈ denAbelianos, x ∈ fuentes) := by decide\n",
         "theorem paso1 : ∀ a ∈ denAbelianos, ∀ r ∈ denAnillos, B a r = true → a = addCommGroup := by\n"
         "  decide",
         "theorem paso2 : ∀ g ∈ denGrupos, B g addCommGroup = true → g ∈ gruposAditivos := by decide",
         "theorem paso3 : ∀ m ∈ denMonoids, ∀ g ∈ gruposAditivos, B m g = true →\n"
         "    m ∈ monoidesAditivos := by decide",
         "theorem paso4 : ∀ m ∈ monoidesAditivos, ∀ z ∈ denMonoidesConCero, B m z = false := by\n"
         "  decide\n"]
    for clave in ("Lean", "Estudio"):
        o = ordenes[clave]
        for c in ("monoids", "monoids-with-zero", "group-theory", "abelian-groups", "ring-theory"):
            t.append("def %s%s : LasDosCategorias.orden%s.Obj := ⟨%d, by decide⟩"
                     % (camel(c), clave, clave, o["idx"][c]))
    t.append("")
    nombrados = []
    for clave in ("Lean", "Estudio"):
        o = ordenes[clave]
        for c in ("monoids", "monoids-with-zero", "group-theory", "abelian-groups", "ring-theory"):
            nombrados.append("LasDosCategorias.nombres%s[%d]? = some %s" % (clave, o["idx"][c], cadena(c)))
    t.append("/-- Los nodos del testigo son esos conceptos en la transcripción, y la\n"
             "transcripción es el carcaj: lo comprueba el triángulo (`Verdad/Triangulo.lean`). -/")
    t.append("theorem testigo_nombrado :\n    %s :=\n  ⟨%s⟩\n"
             % (" ∧\n    ".join(nombrados), ", ".join(["rfl"] * len(nombrados))))
    flechas = []
    for clave in ("Lean", "Estudio"):
        for a, b in TESTIGO:
            flechas.append("LasDosCategorias.orden%s.menor %s%s %s%s"
                           % (clave, camel(a), clave, camel(b), clave))
    t.append("/-- **F no es un funtor**: las cuatro flechas están en nuestros dos órdenes,\n"
             "y ninguna elección de clases —una por concepto, de las que denota— las\n"
             "respeta a la vez en la jerarquía de Lean. -/")
    t.append("theorem F_no_es_funtor :\n"
             "    (%s) ∧\n"
             "    ∀ cm cz cg ca cr : jerarquia.Obj,\n"
             "      (cm : Fin jerarquia.n).val ∈ denMonoids →\n"
             "      (cz : Fin jerarquia.n).val ∈ denMonoidesConCero →\n"
             "      (cg : Fin jerarquia.n).val ∈ denGrupos →\n"
             "      (ca : Fin jerarquia.n).val ∈ denAbelianos →\n"
             "      (cr : Fin jerarquia.n).val ∈ denAnillos →\n"
             "      ¬ (jerarquia.menor cm cz ∧ jerarquia.menor cm cg ∧\n"
             "         jerarquia.menor cg ca ∧ jerarquia.menor ca cr) := by\n"
             "  refine ⟨⟨%s⟩, ?_⟩\n"
             "  intro cm cz cg ca cr hm hz hg ha hr ⟨h1, h2, h3, h4⟩\n"
             "  obtain ⟨fm, fg, fa⟩ := fuentes_bien\n"
             "  have e1 := paso1 _ ha _ hr (menor_B (fa _ ha) rfl h4)\n"
             "  have b3 := menor_B (fg _ hg) rfl h3\n"
             "  rw [e1] at b3\n"
             "  have g' := paso2 _ hg b3\n"
             "  have m' := paso3 _ hm _ g' (menor_B (fm _ hm) rfl h2)\n"
             "  have b1 := menor_B (fm _ hm) rfl h1\n"
             "  rw [paso4 _ m' _ hz] at b1\n"
             "  exact Bool.noConfusion b1\n"
             % (" ∧\n     ".join(flechas),
                ", ".join(["Relation.ReflTransGen.single (by decide)"] * len(flechas))))
    return t


def camel(c: str) -> str:
    p = c.split("-")
    return p[0] + "".join(x.capitalize() for x in p[1:])


def compilar(modulo, ruta) -> tuple[int, float, str]:
    t0 = time.time()
    r = subprocess.run(["lake", "build", modulo], cwd=RAIZ, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    salida = (r.stdout + r.stderr)
    errores = [l for l in salida.splitlines() if "error" in l.lower()]
    print("  %-48s código %d · %.0f s%s" % (modulo, r.returncode, time.time() - t0,
                                             (" · " + errores[0][:160]) if errores else ""))
    return r.returncode, time.time() - t0, "\n".join(errores[:20])


def main() -> int:
    from scripts.verdad_en_lean import cargar_grafo
    from nucleo.graph.huella import huella_viva
    graph = cargar_grafo()
    hv = huella_viva()
    ordenes, k, kk = nuestra(graph)
    escribir_nuestra(graph, ordenes, k, kk, hv)
    J = jerarquia()
    if J["fallan"]:
        raise SystemExit("hay diamantes que no conmutan: la jerarquía no es delgada")
    F = testigo_de_F(graph, J, ordenes)
    print("F: cada flecha sola admite alguna elección: %s · consistencia de arcos vacía en %d "
          "conceptos" % (F["ninguna_sola_vacia"], len(F["consistencia_de_arcos_vacia"])))
    n_via = escribir_lean(J, ordenes, hv, F)
    print("nuestra: estudio %d flechas · Lean %d flechas · K %d aristas (%d entre ring y field: %s)"
          % (len(ordenes["Estudio"]["aristas"]), len(ordenes["Lean"]["aristas"]), len(k),
             kk["entre"], kk["firmas_entre"]))
    print("Lean: %d clases · %d cubrimientos · %d diamantes · %d instancias auxiliares"
          % (len(J["topo"]), len(J["cub"]), len(J["diamantes"]), n_via))
    print("compilando:")
    c1 = compilar("MetamathProver.CategoryFoundations.DosCategorias", None)
    c2 = compilar("MetamathProver.Verdad.LasDosCategorias", NUESTRA)
    c3 = compilar("MetamathProver.Verdad.JerarquiaCategoria", LEAN) if c2[0] == 0 else (1, 0, "no se intentó")
    out = {
        "grafo": hv,
        "nuestra": {"nodos": len(ordenes["Estudio"]["nombres"]),
                    "flechas_estudio": len(ordenes["Estudio"]["aristas"]),
                    "flechas_lean": len(ordenes["Lean"]["aristas"]),
                    "aristas_K": len(k), "K_entre_ring_y_field": kk["entre"],
                    "firmas_entre_ring_y_field": kk["firmas_entre"],
                    "tipo": "orden parcial en cada lectura (delgada y esquelética); K no delgada"},
        "lean": {"clases": len(J["topo"]), "cubrimientos": len(J["cub"]),
                 "diamantes": len(J["diamantes"]), "instancias_auxiliares": n_via,
                 "tipo": "orden parcial generado por instancias; delgada: los diamantes cierran por rfl"},
        "F": {"es_funtor": False,
              "testigo": F["testigo"],
              "denotaciones_del_testigo": {c: F["den"][c] for c in
                                           ("monoids", "monoids-with-zero", "group-theory",
                                            "abelian-groups", "ring-theory")},
              "aditivos_group_theory": F["aditivos_group_theory"],
              "aditivos_monoids": F["aditivos_monoids"],
              "cada_flecha_sola_admite": F["cada_flecha_sola"],
              "ninguna_flecha_sola_es_imposible": F["ninguna_sola_vacia"],
              "consistencia_de_arcos_vacia": F["consistencia_de_arcos_vacia"]},
        "compila": {"DosCategorias": c1[0] == 0, "LasDosCategorias": c2[0] == 0,
                    "JerarquiaCategoria": c3[0] == 0},
        "segundos": {"DosCategorias": round(c1[1]), "LasDosCategorias": round(c2[1]),
                     "JerarquiaCategoria": round(c3[1])},
        "errores": {"LasDosCategorias": c2[2], "JerarquiaCategoria": c3[2]},
    }
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("-> %s" % SALIDA)
    return 0 if all(out["compila"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
