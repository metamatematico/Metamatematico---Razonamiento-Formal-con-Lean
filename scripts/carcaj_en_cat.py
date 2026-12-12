# -*- coding: utf-8 -*-
"""El carcaj dentro de `Cat`: cada concepto, su comprensión; cada flecha, su funtor.

LA PREGUNTA (25-10-2026). El usuario: «nuestro carcaj sí debería de ser un
ETCC, y habría una traducción a Tipos hacia Lean»; y, después de leer la
semántica categórica de la teoría de tipos dependientes, «Adelante y con sumo
cuidado». Un carcaj finito no puede ser un modelo de ETCC, pero sí una teoría
en su lenguaje —cada concepto una categoría, cada flecha un funtor—, y la
traducción a tipos es interpretarla en el `Cat` de Mathlib. Desde el 31-10 y
el 06-11-2026 el proyecto no habla de ETCC: el carcaj con relaciones es la
sintaxis y la metacategoría su lectura en `Cat`, que es lo que este script
construye.

LA TRADUCCIÓN DE UN CONCEPTO es un PAR. La semántica categórica dice que un tipo
dependiente es un morfismo de presentación: la clase `Group : Type → Type` es
un tipo dependiente sobre `α : Type`, y `forget GrpCat : GrpCat ⥤ Type` su
morfismo de presentación. El par (clase, categoría) se da cuando Lean comprueba
que la categoría es la COMPRENSIÓN de la clase (`afirma_comprension`): sus
objetos llevan la clase, `X.of α` hace un objeto de cualquier tipo que la
lleve, y el olvido devuelve el portador por definición. Las dos caras salen de
la denotación de siempre (`verdad_en_lean.denotaciones`): no se añade ni se
quita ninguna constante.

LA TRADUCCIÓN DE UNA FLECHA. «b requiere a» (DEPENDENCY a → b) se lee en `Cat`
al revés: un funtor de la comprensión de b en la de a. Cada par de conceptos
recibe UNA clase, la primera que se cumple:

  1  la misma estructura sobre el mismo portador: una instancia [CB α] → CA α
     entre una clase de b y una de a. Es lo que ve el orden de clases de
     Mathlib (`Verdad/JerarquiaCategoria.lean`).
  2  no hay instancia, pero hay un funtor que vive sobre `Type`
     (F ⋙ forget A = forget B): una cadena de olvidos `HasForget₂` y de
     funtores con nombre que Lean demuestra sobre `Type` por reflexividad.
  3  hay un funtor con nombre, pero no se ha demostrado que viva sobre `Type`
     (las unidades de un anillo cambian el portador).
  4  Lean no encontró nada de eso.
  fuera  un extremo no tiene ni clase de un argumento ni categoría concreta
     cerrada: el censo no puede juzgarla.

LO QUE LEAN DECIDE Y LO QUE NO. Que una instancia existe, que una cadena es un
funtor y que vive sobre `Type`: eso queda certificado en
`MetamathProver/Verdad/CarcajEnCatCertificado.lean`, que `lake build` compila.
Lo que NO decide: «no» en la prueba de reflexividad no demuestra que el funtor
cambie el portador, y la clase 4 dice que no hay camino de a lo sumo
`LARGO_MAX` aristas entre categorías CERRADAS —las familias con parámetros,
como `ModuleCat R`, quedan fuera—, no que no exista funtor alguno: «los funtores
`Ring ⥤ Grp`» ni siquiera es un conjunto (`MorfismosGrupoAnillo.lean`). Y la
clase de un argumento es una clase sobre `α : Type` y nada más: las que piden
otra estructura delante —`CompactSpace X` pide `[TopologicalSpace X]`— o tienen
dos parámetros —`Module R M`— son tipos dependientes sobre un contexto ya
extendido (Γ·A·B) y este censo no las juzga.

EL NULO. Pares de conceptos que el grafo NO une con ninguna flecha, con la misma
vara: una muestra con semilla para las instancias y todos los pares para los
funtores. Si las flechas del carcaj no se realizan más que pares al azar, la
traducción no dice nada de ellas (Fisher exacto, bilateral).

EL TESTIGO DE `F_no_es_funtor`. Las cuatro flechas del testigo se miran también
a la vez: ninguna elección de UNA clase por concepto puede realizarlas todas
—lo demuestra Lean— y una elección de una categoría por concepto sí
(`CategoryFoundations/CarcajEnCat.lean`). Si el censo dijera otra cosa, la
medición estaría mal.

LO QUE ESCRIBE
    data/carcaj_en_cat.json                       por concepto y por flecha
    MetamathProver/Verdad/CarcajEnCatCertificado.lean
                                                  comprensiones, instancias,
                                                  funtores sobre Type, y la
                                                  traducción del trozo del
                                                  carcaj que vive en Cat
    cache/carcaj_en_cat/                          los volcados de Lean

Sin API. Dos compilaciones con `import Mathlib` (la primera recorre las 720 000
constantes y prueba cada funtor con nombre: ~12 min en el USB) y la del
certificado.

    python -m scripts.carcaj_en_cat
    python -m scripts.carcaj_en_cat --reusar     # no vuelve a recorrer el entorno
"""
from __future__ import annotations

import argparse
import collections
import io
import itertools
import json
import os
import random
import subprocess
import sys
import time
from math import comb

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

RAIZ = str(RAIZ)
SALIDA = dato("carcaj_en_cat.json")
CERTIFICADO = os.path.join(RAIZ, "MetamathProver", "Verdad", "CarcajEnCatCertificado.lean")
CACHE = os.path.join(RAIZ, "cache", "carcaj_en_cat")
PROGRAMA_1 = os.path.join(RAIZ, "tmp", "carcaj_en_cat_funtores.lean")
CRUDO_1 = os.path.join(CACHE, "funtores.tsv")
PROGRAMA_2 = os.path.join(RAIZ, "tmp", "carcaj_en_cat_preguntas.lean")
CRUDO_2 = os.path.join(CACHE, "preguntas.tsv")

#: Aristas por camino. Las cadenas que hacen falta en el testigo tienen tres:
#: `RingCat → SemiRingCat → MonCat → GrpCat` son las unidades.
LARGO_MAX = 3
#: Pares sin flecha que se preguntan para el nulo de las instancias.
MUESTRA_NULO = 400
SEMILLA = 0
#: Las cuatro flechas del testigo de `F_no_es_funtor` (a → b: b requiere a).
TESTIGO = [("monoids", "monoids-with-zero"), ("monoids", "group-theory"),
           ("group-theory", "abelian-groups"), ("abelian-groups", "ring-theory")]
#: Por encima de esto, la elección de una categoría por concepto se busca por
#: ascenso y no entera.
ELECCIONES_MAX = 50000


# ── el carcaj y su denotación, la misma que juzga la verdad ─────────────────
def cargar():
    """(den, dep, unidos): concepto -> constantes; (a, b) -> cuántas flechas
    DEPENDENCY; y los pares que une alguna flecha de cualquier tipo."""
    from scripts.verdad_en_lean import cargar_grafo, denotaciones
    g = cargar_grafo()
    den = {c: list(ns) for c, ns in denotaciones(g).items() if ns}
    dep = collections.Counter((m.source_id, m.target_id) for m in g.morphisms
                              if m.morphism_type.name == "DEPENDENCY")
    unidos = {frozenset((m.source_id, m.target_id)) for m in g.morphisms
              if m.morphism_type.name != "IDENTITY"}
    return den, dep, unidos


def _s(texto: str) -> str:
    return json.dumps(texto, ensure_ascii=False)


CABEZA = "import Mathlib\nimport MetamathProver.Verdad.Comprension\n\nopen CategoryTheory\n\n"


def programa_funtores(anclas) -> str:
    return CABEZA + "#volcar_funtores %s [%s]\n" % (
        _s(CRUDO_1.replace("\\", "/")), ", ".join(_s(a) for a in anclas))


def programa_preguntas(preguntas: dict) -> str:
    return CABEZA + "#volcar_preguntas %s [%s]\n" % (
        _s(CRUDO_2.replace("\\", "/")),
        ", ".join(_s("%s=%s" % (k, t)) for k, t in preguntas.items()))


def correr(ruta: str, texto: str) -> None:
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto)
    r = subprocess.run(["lake", "build", "MetamathProver.Verdad.Comprension"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("no compila Verdad/Comprension.lean:\n" + (r.stdout + r.stderr)[-2000:])
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", ruta], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=5400)
    salida = (r.stdout or "") + (r.stderr or "")
    print("lean: código %d en %.0f s · %s" % (r.returncode, time.time() - t0,
                                              " ".join(salida.split())[:300]), flush=True)
    if r.returncode != 0:
        raise SystemExit("Lean no terminó:\n" + salida[-2000:])


def leer_funtores(ruta: str):
    anclas, aristas, total = {}, [], 0
    for linea in io.open(ruta, encoding="utf-8"):
        p = linea.rstrip("\n").split("\t")
        if p[0] == "K":
            anclas[p[1]] = {"tipo": p[2], "unaria": p[3] == "1", "concreta": p[4] == "1",
                            "universos": int(p[5])}
        elif p[0] == "E":
            aristas.append({"de": p[1], "a": p[2], "tipo": p[3], "nombre": p[4], "sobre": p[5],
                            "u_de": int(p[6]), "u_a": int(p[7]), "u_nombre": int(p[8])})
        elif p[0] == "N":
            total = int(p[1])
    return anclas, aristas, total


def leer_preguntas(ruta: str) -> dict:
    out = {}
    for linea in io.open(ruta, encoding="utf-8"):
        p = linea.rstrip("\n").split("\t")
        if p[0] == "R":
            out[p[1]] = p[2]
    return out


# ── los términos de Lean, con todos los universos en 0 ──────────────────────
def con_universos(nombre: str, n: int) -> str:
    return nombre if n == 0 else "%s.{%s}" % (nombre, ", ".join(["0"] * n))


def termino(a: dict) -> str:
    if a["tipo"] == "f2":
        return "forget₂ %s %s" % (con_universos(a["de"], a["u_de"]),
                                  con_universos(a["a"], a["u_a"]))
    return con_universos(a["nombre"], a["u_nombre"])


def prueba_sobre(a: dict) -> str:
    """La prueba de `F ⋙ forget D = forget C` para una arista sobre `Type`."""
    c, d = con_universos(a["de"], a["u_de"]), con_universos(a["a"], a["u_a"])
    if a["tipo"] == "f2":
        return "(HasForget₂.forget_comp (C := %s) (D := %s))" % (c, d)
    return ("(CategoryTheory.Functor.ext (fun _ => rfl) (fun _ _ _ => rfl) : "
            "%s ⋙ forget %s = forget %s)" % (termino(a), d, c))


def cadena(aristas: list, universos: dict, origen: str):
    """(término, prueba sobre Type o None) de una cadena; la vacía es la
    identidad de `origen`."""
    if not aristas:
        x = con_universos(origen, universos.get(origen, 0))
        return "(𝟭 %s)" % x, "(Functor.id_comp (forget %s))" % x
    t = termino(aristas[0])
    sobre = all(a["sobre"] in ("f2", "rfl") for a in aristas)
    h = prueba_sobre(aristas[0]) if sobre else None
    for a in aristas[1:]:
        if sobre:
            h = "(MetamathProver.CarcajEnCat.sobre_Type_comp (%s) (%s) %s %s)" % (
                t, termino(a), h, prueba_sobre(a))
        t = "(%s ⋙ %s)" % (t, termino(a))
    return t, h


# ── caminos entre categorías ────────────────────────────────────────────────
def adyacencia(aristas: list) -> dict:
    """De cada categoría, sus aristas: primero los olvidos, después por nombre,
    para que el camino elegido no dependa del orden del entorno."""
    ady = collections.defaultdict(list)
    for a in aristas:
        ady[a["de"]].append(a)
    for v in ady.values():
        v.sort(key=lambda a: (a["tipo"] != "f2", a["nombre"], a["a"]))
    return ady


def camino(ady: dict, origen: str, destino: str, largo_max: int, solo_sobre: bool):
    """El camino más corto de `origen` a `destino` (lista de aristas), o None."""
    if origen == destino:
        return []
    cola = collections.deque([(origen, [])])
    vistos = {origen}
    while cola:
        v, ruta = cola.popleft()
        if len(ruta) >= largo_max:
            continue
        for a in ady.get(v, ()):
            if solo_sobre and a["sobre"] not in ("f2", "rfl"):
                continue
            w = a["a"]
            if w == destino:
                return ruta + [a]
            if w not in vistos:
                vistos.add(w)
                cola.append((w, ruta + [a]))
    return None


def mejor_camino(ady, desde, hasta, solo_sobre):
    """(origen, destino, camino) más corto entre alguna categoría de `desde` y
    alguna de `hasta`."""
    mejor = None
    for xb in desde:
        for xa in hasta:
            c = camino(ady, xb, xa, LARGO_MAX, solo_sobre)
            if c is not None and (mejor is None or len(c) < len(mejor[2])):
                mejor = (xb, xa, c)
    return mejor


# ── las preguntas a Lean ────────────────────────────────────────────────────
def k_inst(cb: str, ca: str) -> str:
    return "inst|%s|%s" % (cb, ca)


def preguntas_de_instancia(cb: str, ca: str) -> str:
    return "fun (α : Type) [inst : %s α] => (inferInstance : %s α)" % (cb, ca)


def preguntas_de_comprension(x: str, c: str, u: int) -> dict:
    """Las de `afirma_comprension` (`Verdad/Comprension.lean`), con sus claves."""
    return {
        "comp|%s|%s|1a" % (x, c): "fun (y : %s) => (inferInstance : %s y)" % (x, c),
        "comp|%s|%s|1b" % (x, c): "fun (y : %s) => (inferInstance : %s (CategoryTheory.ToType y))" % (x, c),
        "comp|%s|%s|2" % (x, c): "fun (α : Type) [inst : %s α] => (%s.of α : %s)" % (c, x, x),
        "comp|%s|%s|3" % (x, c): ("fun (α : Type) [inst : %s α] => (rfl : (CategoryTheory.forget %s).obj "
                                  "(%s.of α) = α)" % (c, x, x)),
    }


def es_comprension(R: dict, x: str, c: str) -> bool:
    k = "comp|%s|%s|" % (x, c)
    return ((R.get(k + "1a") == "si" or R.get(k + "1b") == "si")
            and R.get(k + "2") == "si" and R.get(k + "3") == "si")


# ── la clase de cada flecha ─────────────────────────────────────────────────
def clasificar(a: str, b: str, T: dict, P: dict, R: dict, ady: dict) -> dict:
    """La flecha a → b (b requiere a), leída de b hacia a. Las claves con `_`
    llevan los caminos enteros para el certificado y no van al JSON."""
    inst = [(cb, ca) for cb in T.get(b, ()) for ca in T.get(a, ())
            if R.get(k_inst(cb, ca)) == "si"]
    sobre = mejor_camino(ady, P.get(b, ()), P.get(a, ()), True)
    cualquiera = sobre or mejor_camino(ady, P.get(b, ()), P.get(a, ()), False)
    alcance_clases = bool(T.get(a)) and bool(T.get(b))
    alcance_cats = bool(P.get(a)) and bool(P.get(b))
    if inst:
        clase = "1"
    elif sobre:
        clase = "2"
    elif cualquiera:
        clase = "3"
    elif alcance_clases or alcance_cats:
        clase = "4"
    else:
        clase = "fuera"

    def resumen(c):
        if c is None:
            return None
        return {"desde": c[0], "hasta": c[1],
                "cadena": [x["nombre"] for x in c[2]],
                "sobre_type": all(x["sobre"] in ("f2", "rfl") for x in c[2])}
    return {"a": a, "b": b, "clase": clase, "instancias": inst,
            "sobre_type": resumen(sobre), "funtor": resumen(cualquiera),
            "alcance": {"clases": alcance_clases, "categorias": alcance_cats},
            "_camino_sobre": sobre, "_camino": cualquiera}


def fisher(a: int, b: int, c: int, d: int) -> float:
    """p bilateral exacto de la tabla [[a, b], [c, d]]."""
    n, r1, c1 = a + b + c + d, a + b, a + c
    if n == 0:
        return 1.0
    total = comb(n, c1)

    def p(x):
        return comb(r1, x) * comb(n - r1, c1 - x) / total
    p0 = p(a)
    lo, hi = max(0, c1 - (n - r1)), min(r1, c1)
    return min(1.0, sum(p(x) for x in range(lo, hi + 1) if p(x) <= p0 * (1 + 1e-9)))


def eleccion_de_categorias(conceptos: list, P: dict, flechas: dict, ady: dict):
    """Una categoría por concepto que realice el máximo de flechas
    (con su multiplicidad): entera si cabe, por ascenso si no."""
    opciones = [P[c] for c in conceptos]
    total = 1
    for o in opciones:
        total *= len(o)
    # cada par de categorías se mira UNA vez: la búsqueda en anchura por
    # elección haría hasta ELECCIONES_MAX × flechas recorridos
    cats = sorted({x for o in opciones for x in o})
    llega = {(x, y): camino(ady, x, y, LARGO_MAX, False) is not None for x in cats for y in cats}

    def valor(eleccion):
        e = dict(zip(conceptos, eleccion))
        return sum(m for (a, b), m in flechas.items() if llega[(e[b], e[a])])
    if total <= ELECCIONES_MAX:
        mejor = max(itertools.product(*opciones), key=valor)
        return dict(zip(conceptos, mejor)), "entera", total
    actual = [o[0] for o in opciones]
    mejora = True
    while mejora:
        mejora = False
        for i, o in enumerate(opciones):
            for x in o:
                prueba = actual[:i] + [x] + actual[i + 1:]
                if valor(prueba) > valor(actual):
                    actual, mejora = prueba, True
    return dict(zip(conceptos, actual)), "ascenso", total


# ── el certificado ──────────────────────────────────────────────────────────
def _id_lean(c: str) -> str:
    return "«%s»" % c


def certificado(huella: dict, conceptos: dict, flechas: list, eleccion: dict,
                realizadas: list, no_realizadas: list, universos: dict) -> str:
    L = []
    NINGUNA = "-- ninguna en este grafo"
    L.append("import Mathlib\nimport MetamathProver.Verdad.Comprension\n"
             "import MetamathProver.CategoryFoundations.CarcajEnCat\n")
    L.append(
        "/-!\n# El carcaj en `Cat`, certificado\n\n"
        "GENERADO por `scripts/carcaj_en_cat.py`: no se edita a mano.\n\n"
        "Grafo %s nodos / %s morfismos (huella %s), %s.\n\n"
        "Lo que el censo afirma de cada concepto y de cada flecha, para que Lean lo\n"
        "vuelva a comprobar en cada compilación: qué categoría es la comprensión de qué\n"
        "clase (`afirma_comprension`), qué flechas son una instancia sobre el mismo\n"
        "portador, cuáles un funtor que vive sobre `Type` y cuáles un funtor sin más.\n"
        "Al final, la traducción: la parte del carcaj que tiene categoría en `Cat`,\n"
        "como un funtor desde su categoría de caminos hasta `Catᵒᵖ`.\n-/\n"
        % (huella.get("nodos"), huella.get("morfismos"), huella.get("hash"),
           time.strftime("%Y-%m-%d")))
    L.append("open CategoryTheory Opposite\n\nnamespace MetamathProver.Verdad.CarcajEnCatCertificado\n")

    L.append("/-! ## La comprensión de cada concepto -/\n")
    pares = sorted({(x, c) for v in conceptos.values() for x, c in v["comprension"]})
    for x, c in pares:
        L.append("afirma_comprension %s %s" % (_s(x), _s(c)))

    L.append("\n/-! ## Clase 1: la misma estructura sobre el mismo portador -/\n")
    vistas = set()
    for f in flechas:
        if f["clase"] != "1":
            continue
        cb, ca = f["instancias"][0]
        if (cb, ca) in vistas:
            continue
        vistas.add((cb, ca))
        L.append("-- %s → %s" % (f["a"], f["b"]))
        L.append("example (α : Type) [%s α] : %s α := inferInstance" % (cb, ca))
    if not vistas:
        L.append(NINGUNA)

    # TODA flecha de la que el JSON dice «vive sobre Type» trae aquí su prueba,
    # sea de clase 1 o 2: el volcado la decidió con el elaborador, y el
    # certificado la pasa por el kernel
    L.append("\n/-! ## Los funtores que viven sobre `Type` (clases 1 y 2) -/\n")
    hay = False
    for f in flechas:
        r = f["_camino_sobre"]
        if r is None:
            continue
        hay = True
        t, h = cadena(r[2], universos, r[0])
        L.append("-- %s → %s (clase %s)" % (f["a"], f["b"], f["clase"]))
        L.append("example : %s ⋙ forget %s = forget %s :=\n  %s" % (
            t, con_universos(r[1], universos.get(r[1], 0)),
            con_universos(r[0], universos.get(r[0], 0)), h))
    if not hay:
        L.append(NINGUNA)

    L.append("\n/-! ## Clase 3: un funtor, sin probar que viva sobre `Type` -/\n")
    hay = False
    for f in flechas:
        if f["clase"] != "3":
            continue
        hay = True
        r = f["_camino"]
        t, _ = cadena(r[2], universos, r[0])
        L.append("-- %s → %s" % (f["a"], f["b"]))
        L.append("example : %s ⥤ %s := %s" % (con_universos(r[0], universos.get(r[0], 0)),
                                              con_universos(r[1], universos.get(r[1], 0)), t))
    if not hay:
        L.append(NINGUNA)

    if eleccion and realizadas:
        cs = sorted(eleccion)
        sin = "".join("\n* %s → %s: no hay funtor de `%s` en `%s`." % (a, b, eleccion[b], eleccion[a])
                      for a, b in no_realizadas)
        L.append("\n/-! ## La traducción\n\nLos conceptos con una categoría elegida y las "
                 "flechas DEPENDENCY entre ellos\nque tienen funtor, una por flecha del carcaj "
                 "(las paralelas, con el mismo\nfuntor: el grafo no dice cuál es cada una).\n\n"
                 "Las que se quedan fuera:%s -/\n" % (sin or " ninguna."))
        L.append("inductive Concepto\n" + "\n".join("  | %s" % _id_lean(c) for c in cs))
        L.append("\n/-- El identificador del concepto en el grafo. -/\n"
                 "def Concepto.id : Concepto → String\n" +
                 "\n".join("  | .%s => %s" % (_id_lean(c), _s(c)) for c in cs))
        L.append("\n/-- `a ⟶ b` es «b requiere a», una por flecha DEPENDENCY. -/\n"
                 "inductive Flecha : Concepto → Concepto → Type\n" +
                 "\n".join("  | f%d : Flecha .%s .%s" % (i, _id_lean(a), _id_lean(b))
                           for i, (a, b, _) in enumerate(realizadas)))
        L.append("\ninstance : Quiver Concepto := ⟨Flecha⟩\n")
        L.append("def categoria : Concepto → Cat.{0, 1}\n" +
                 "\n".join("  | .%s => Cat.of %s" % (_id_lean(c), con_universos(eleccion[c], universos.get(eleccion[c], 0)))
                           for c in cs))
        L.append("\ndef funtor : {a b : Concepto} → Flecha a b → (categoria b ⟶ categoria a)\n" +
                 "\n".join("  | _, _, .f%d => (%s).toCatHom" % (i, cadena(r[2], universos, r[0])[0])
                           for i, (_, _, r) in enumerate(realizadas)))
        L.append("\ndef φ : Concepto ⥤q Catᵒᵖ where\n  obj c := op (categoria c)\n  map f := (funtor f).op\n")
        L.append("/-- **La traducción del carcaj a `Cat`**, por la propiedad universal de la\n"
                 "categoría de caminos. -/\ndef traduccion : Paths Concepto ⥤ Catᵒᵖ := Paths.lift φ\n")
    L.append("\nend MetamathProver.Verdad.CarcajEnCatCertificado\n")
    return "\n".join(L)


def compilar_certificado(texto: str) -> None:
    io.open(CERTIFICADO, "w", encoding="utf-8", newline="\n").write(texto)
    for mod in ("MetamathProver.CategoryFoundations.CarcajEnCat",
                "MetamathProver.Verdad.Comprension"):
        r = subprocess.run(["lake", "build", mod], cwd=RAIZ, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            raise SystemExit("no compila %s:\n%s" % (mod, (r.stdout + r.stderr)[-2000:]))
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", CERTIFICADO], cwd=RAIZ, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=5400)
    salida = (r.stdout or "") + (r.stderr or "")
    print("certificado: código %d en %.0f s" % (r.returncode, time.time() - t0), flush=True)
    if r.returncode != 0:
        raise SystemExit("el certificado no compila:\n" + salida[-3000:])


# ── todo junto ──────────────────────────────────────────────────────────────
def main(reusar: bool) -> int:
    den, dep, unidos = cargar()
    anclas = sorted({n for ns in den.values() for n in ns})
    if not reusar or not os.path.exists(CRUDO_1):
        correr(PROGRAMA_1, programa_funtores(anclas))
    K, aristas, total = leer_funtores(CRUDO_1)
    universos = {n: v["universos"] for n, v in K.items()}
    for a in aristas:
        universos.setdefault(a["de"], a["u_de"])
        universos.setdefault(a["a"], a["u_a"])
    ady = adyacencia(aristas)

    T = {c: [n for n in ns if K.get(n, {}).get("unaria")] for c, ns in den.items()}
    P = {c: [n for n in ns if K.get(n, {}).get("concreta")] for c, ns in den.items()}

    pares_flecha = sorted(p for p in dep if p[0] in den and p[1] in den)
    con_clases = sorted(c for c in den if T[c])
    con_cats = sorted(c for c in den if P[c])
    rnd = random.Random(SEMILLA)
    candidatos = [(a, b) for a in con_clases for b in con_clases
                  if a != b and frozenset((a, b)) not in unidos]
    nulo_clases = sorted(rnd.sample(candidatos, min(MUESTRA_NULO, len(candidatos))))
    nulo_cats = [(a, b) for a in con_cats for b in con_cats
                 if a != b and frozenset((a, b)) not in unidos]

    preguntas = {}
    for c in den:
        for x in P[c]:
            for k in T[c]:
                preguntas.update(preguntas_de_comprension(x, k, universos.get(x, 0)))
    for a, b in pares_flecha + nulo_clases:
        for cb in T.get(b, ()):
            for ca in T.get(a, ()):
                preguntas[k_inst(cb, ca)] = preguntas_de_instancia(cb, ca)
    for x in sorted({x for c in den for x in P[c]}):
        preguntas["cat01|%s" % x] = "(CategoryTheory.Cat.of %s : CategoryTheory.Cat.{0, 1})" % (
            con_universos(x, universos.get(x, 0)))
    print("preguntas a Lean: %d" % len(preguntas), flush=True)
    if not reusar or not os.path.exists(CRUDO_2) or set(leer_preguntas(CRUDO_2)) != set(preguntas):
        correr(PROGRAMA_2, programa_preguntas(preguntas))
    R = leer_preguntas(CRUDO_2)
    faltan = set(preguntas) - set(R)
    if faltan:
        raise SystemExit("Lean no contestó %d preguntas, p. ej. %s" % (len(faltan), sorted(faltan)[:3]))

    # los conceptos
    conceptos = {}
    for c in sorted(den):
        comp = [(x, k) for x in P[c] for k in T[c] if es_comprension(R, x, k)]
        conceptos[c] = {"clases": T[c], "categorias": P[c], "comprension": comp,
                        "otras": [n for n in den[c] if n not in T[c] and n not in P[c]]}

    # las flechas
    flechas = []
    for a, b in pares_flecha:
        f = clasificar(a, b, T, P, R, ady)
        f["multiplicidad"] = dep[(a, b)]
        flechas.append(f)
    por_clase = collections.Counter(f["clase"] for f in flechas)

    # el nulo
    n_inst = sum(1 for a, b in nulo_clases
                 if any(R.get(k_inst(cb, ca)) == "si" for cb in T[b] for ca in T[a]))
    f_cl = [f for f in flechas if f["alcance"]["clases"]]
    f_inst = sum(1 for f in f_cl if f["instancias"])
    n_fun = sum(1 for a, b in nulo_cats if mejor_camino(ady, P[b], P[a], False))
    n_sob = sum(1 for a, b in nulo_cats if mejor_camino(ady, P[b], P[a], True))
    f_ca = [f for f in flechas if f["alcance"]["categorias"]]
    f_fun = sum(1 for f in f_ca if f["funtor"])
    f_sob = sum(1 for f in f_ca if f["sobre_type"])

    # el testigo de F_no_es_funtor, a la vez
    def todas_con_clases():
        cs = sorted({c for p in TESTIGO for c in p})
        for e in itertools.product(*[T[c] for c in cs]):
            el = dict(zip(cs, e))
            if all(R.get(k_inst(el[b], el[a])) == "si" for a, b in TESTIGO):
                return el
        return None
    eleccion_testigo, _, _ = eleccion_de_categorias(
        sorted({c for p in TESTIGO for c in p}), P, {p: 1 for p in TESTIGO}, ady)
    testigo = {
        "flechas": [next(({"a": f["a"], "b": f["b"], "clase": f["clase"]} for f in flechas
                          if (f["a"], f["b"]) == p), None) for p in TESTIGO],
        "una_clase_por_concepto": todas_con_clases(),
        "una_categoria_por_concepto": eleccion_testigo,
        "con_categorias_se_realizan": sum(
            1 for a, b in TESTIGO
            if camino(ady, eleccion_testigo[b], eleccion_testigo[a], LARGO_MAX, False) is not None),
    }

    # la traducción: una categoría por concepto, la que más flechas realiza
    parte = sorted(c for c in con_cats
                   if any(R.get("cat01|%s" % x) == "si" for x in P[c]))
    Pparte = {c: [x for x in P[c] if R.get("cat01|%s" % x) == "si"] for c in parte}
    entre = {(a, b): dep[(a, b)] for a, b in pares_flecha if a in Pparte and b in Pparte}
    eleccion, busqueda, n_elecciones = (eleccion_de_categorias(parte, Pparte, entre, ady)
                                        if parte else ({}, "vacia", 0))
    realizadas, no_realizadas = [], []
    for (a, b), m in sorted(entre.items()):
        r = camino(ady, eleccion[b], eleccion[a], LARGO_MAX, True)
        if r is None:
            r = camino(ady, eleccion[b], eleccion[a], LARGO_MAX, False)
        if r is None:
            no_realizadas.append((a, b))
            continue
        for _ in range(m):
            realizadas.append((a, b, (eleccion[b], eleccion[a], r)))

    try:
        from nucleo.graph.huella import huella_viva
        huella = huella_viva()
    except Exception:                                          # noqa: BLE001
        huella = {}
    texto = certificado(huella, conceptos, flechas, eleccion, realizadas, no_realizadas, universos)
    compilar_certificado(texto)

    salida = {
        "que_mide": "cada concepto del carcaj como el par (clase, categoria) que Lean "
                    "certifica como comprension, y cada flecha DEPENDENCY como instancia "
                    "sobre el mismo portador (1), funtor sobre Type (2), funtor sin mas (3) "
                    "o nada encontrado (4)",
        "nulo": "pares de conceptos sin ninguna flecha entre ellos, con la misma vara: "
                "una muestra de %d (semilla %d) para las instancias y todos para los funtores"
                % (MUESTRA_NULO, SEMILLA),
        "fecha": time.strftime("%Y-%m-%d"),
        "grafo": huella,
        "largo_max": LARGO_MAX,
        "entorno": {"constantes_recorridas": total,
                    "aristas": len(aristas),
                    "por_tipo": dict(collections.Counter(
                        "%s/%s" % (a["tipo"], a["sobre"]) for a in aristas))},
        "conceptos": {"denotados": len(den),
                      "con_clase_de_un_argumento": len(con_clases),
                      "con_categoria_concreta_cerrada": len(con_cats),
                      "con_comprension": sum(1 for v in conceptos.values() if v["comprension"])},
        "flechas": {"pares_dependency": len(dep),
                    "con_ambos_extremos_denotados": len(pares_flecha),
                    "por_clase": dict(sorted(por_clase.items()))},
        "contra_el_nulo": {
            "instancias": {"flechas": [f_inst, len(f_cl)], "nulo": [n_inst, len(nulo_clases)],
                           "p_fisher": fisher(f_inst, len(f_cl) - f_inst, n_inst, len(nulo_clases) - n_inst)},
            "funtor": {"flechas": [f_fun, len(f_ca)], "nulo": [n_fun, len(nulo_cats)],
                       "p_fisher": fisher(f_fun, len(f_ca) - f_fun, n_fun, len(nulo_cats) - n_fun)},
            "sobre_type": {"flechas": [f_sob, len(f_ca)], "nulo": [n_sob, len(nulo_cats)],
                           "p_fisher": fisher(f_sob, len(f_ca) - f_sob, n_sob, len(nulo_cats) - n_sob)},
        },
        "testigo_de_F_no_es_funtor": testigo,
        "traduccion": {"eleccion": eleccion, "busqueda": busqueda, "elecciones": n_elecciones,
                       "flechas_entre_ellos": sum(entre.values()),
                       "flechas_realizadas": len(realizadas),
                       "sin_funtor": [list(p) for p in no_realizadas]},
        "detalle_conceptos": conceptos,
        "detalle_flechas": [{k: v for k, v in f.items() if not k.startswith("_")} for f in flechas],
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    print("\nCONCEPTOS  %d denotados · %d con clase de un argumento · %d con categoría "
          "concreta cerrada · %d con comprensión certificada"
          % (len(den), len(con_clases), len(con_cats), salida["conceptos"]["con_comprension"]))
    print("FLECHAS    %d pares DEPENDENCY · %d con los dos extremos denotados · por clase %s"
          % (len(dep), len(pares_flecha), dict(sorted(por_clase.items()))))
    for nombre, v in salida["contra_el_nulo"].items():
        print("  %-11s flechas %d/%d · nulo %d/%d · p=%.4f"
              % (nombre, v["flechas"][0], v["flechas"][1], v["nulo"][0], v["nulo"][1], v["p_fisher"]))
    print("TESTIGO    una clase por concepto: %s · una categoría por concepto: %d de 4"
          % ("hay" if testigo["una_clase_por_concepto"] else "NO hay",
             testigo["con_categorias_se_realizan"]))
    print("TRADUCCIÓN %d conceptos, %d de %d flechas realizadas (%s)"
          % (len(eleccion), len(realizadas), sum(entre.values()), busqueda))
    print("-> %s\n-> %s" % (SALIDA, CERTIFICADO))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reusar", action="store_true",
                    help="no vuelve a recorrer el entorno si ya hay volcado")
    raise SystemExit(main(ap.parse_args().reusar))
