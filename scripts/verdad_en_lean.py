# -*- coding: utf-8 -*-
"""La verdad del grafo, decidida por Lean.

EL ENUNCIADO
------------
Lean ve lo que ya es Lean: módulos, declaraciones, estados, tácticas y
enunciados. El grafo de conceptos lo construyeron Python y la curación, y
hasta aquí Lean solo verificaba su FORMA —orden, colímites— sobre la instancia
que Python le pasaba. Aquí decide también su VERDAD, con dos condiciones:

  1. cada extremo está ligado a términos de Lean: un concepto se DENOTA por
     constantes (`finite-sums` es `Finset.sum` y `Finset.prod`), un área por
     prefijos de módulo (`area-algebra` es `Mathlib.Algebra`). Desde aquí el
     nodo ES su denotación; las palabras del emparejador son su índice, y ése
     se mide contra bancos, no aquí;
  2. cada arista es una relación que Lean comprueba entre esos términos:
       - una dependencia `a -> b` (a es prerrequisito de b) es verdadera si
         alguna constante de b EXTIENDE o USA a alguna de a
         (`MetamathProver/Verdad/Relaciones.lean` dice exactamente qué es cada
         cosa);
       - una arista de un área a un concepto es verdadera si alguna constante
         del concepto se DECLARA en un módulo del área.

Python solo escribe lo que el modelo afirma; los veredictos los da Lean, y se
guardan de dos formas:
  * `data/verdad.json`, el informe, con un modelo nulo al lado;
  * `MetamathProver/Verdad/Certificados.lean`, una línea `afirma` por cada
    flecha que Lean dio por verdadera. `lake build` la vuelve a decidir en
    cada compilación: si cambia Mathlib o un ancla y una deja de serlo, la
    compilación falla con su nombre.

LA PUERTA, ESCRITA ANTES DE MEDIR (30-09-2026)
----------------------------------------------
Una relación que se cumple entre casi cualquier par no certifica nada —la
lección del DAG de imports, que confirmaba el 100 % de las flechas desde
`sets` porque su nulo era del 100 %—. Así que antes de certificar:

  * EL NULO: 600 pares ordenados de conceptos curados con denotación que el
    grafo NO une en ningún sentido, con semilla fija, decididos igual.
  * PASA si la tasa de `verdadera` en el nulo es ≤ 5 % y la de las
    dependencias a mano con denotación en los dos extremos es ≥ 5 veces la
    del nulo.
  * SI NO PASA, no se escribe ningún certificado: la relación mediría que los
    nombres viven en la misma biblioteca, no que se necesitan.

LO QUE LEAN NO CONFIRMA, CLASIFICADO; ESCRITO ANTES DE MEDIR (02-10-2026)
------------------------------------------------------------------------
«Sin relación» no dice por qué. Lean lo separa en tres clases, con dos
relaciones más decididas en `Relaciones.lean` (`#volcar_clases`):

  * GRANO: la dependencia existe un escalón más arriba o más abajo en la
    jerarquía de estructuras: alguna constante de b necesita (extiende o usa)
    una estructura que es antepasada o descendiente, por `extends`, de una
    estructura de a. Mathlib enuncia con la estructura más débil que basta
    —`IsStrictOrderedRing` pide `Semiring`, no `Ring`—. Dos variantes, en este
    orden: G (toda la jerarquía) y G1 (un solo escalón).
  * TEOREMA: el vínculo está en un enunciado, no en una definición. En Lean el
    tipo de un teorema ES la proposición que afirma y su prueba es un término
    de ese tipo, ya comprobado por el kernel; por la irrelevancia de las
    pruebas, lo que dice está todo en el tipo, y solo el tipo se mira. Tres
    variantes, en este orden: T1 (el tipo menciona una constante de a y una de
    b), T2 (fuera de los argumentos de instancia `[inst : C]`, que son el
    contexto de estructura) y T3 (una de las dos es la cabeza de la conclusión,
    la propiedad que el teorema afirma, y la otra aparece fuera de los
    argumentos de instancia).
  * NAVEGACIÓN: ni definición, ni grano, ni teorema. Orden de estudio.

LA PUERTA de cada variante es la de arriba sobre la relación ampliada «D o X»:
mismas 156 dependencias juzgables, mismos pares nulos. De cada familia se queda
la PRIMERA variante que pasa. Si ninguna de una familia pasa, sus marcas se
escriben igual —son hechos de Lean, con testigo— pero llevan `discrimina:
false` y no pueden certificar. Precedencia de la marca: grano, teorema,
navegación. Marcar no cambia el grafo ni certifica nada.

COBERTURA; ESCRITO ANTES DE MEDIR (02-10-2026, segunda pasada)
--------------------------------------------------------------
  * LO COMPARTIDO. La regla del 30-09 quitaba de los dos extremos las
    constantes que denotan a los dos, y 11 dependencias se quedaban sin nada
    que juzgar: `group-theory` ofrece `Subgroup`, que es TODO lo que denota
    `subgroups-cosets`. Nueva regla: lo compartido no cuenta, salvo que sea
    todo lo que denota un extremo; entonces es su identidad, y que el otro
    también lo ofrezca dice que su vocabulario es más amplio. Si los dos
    denotan exactamente lo mismo, el veredicto es «misma denotación»: dos
    nodos para un solo objeto de Lean. La puerta de las dependencias se vuelve
    a pasar con esta regla.
  * LOS MÓDULOS. Un nodo MODULO se denota por su prefijo de módulo, como un
    área. Dos relaciones más, decididas por Lean:
      - CONTIENE (área → módulo, la jerarquía): hay módulos importados bajo el
        prefijo del módulo, y todos están bajo algún prefijo del área.
      - USADO EN (concepto → módulo o área, las costuras): alguna declaración
        de esos módulos menciona en su TIPO —enunciado o firma— una constante
        que denota al concepto. Dos variantes, en este orden: U1 (al menos una
        declaración) y U2 (la proporción de declaraciones de esos módulos que
        lo mencionan es al menos el doble que en toda la biblioteca, con al
        menos 3).
  * LOS NULOS. La pertenencia área → concepto nunca tuvo nulo: 300 pares
    (área, concepto) que el grafo no une. Contiene: 300 pares (área, módulo)
    no unidos. Usado en: 300 pares (concepto, módulo o área) no unidos.
    Semilla 20261002. Puerta: la de siempre (nulo ≤ 5 %, factor ≥ 5). Una
    relación que no pasa no certifica; si es la pertenencia, sus 153
    certificados se quedan sin respaldo y se dice.

TEOREMA, MÁS ESTRICTO, Y LA NARRATIVA; ESCRITO ANTES DE MEDIR (02-10-2026, tercera)
--------------------------------------------------------------------------------
  * T4: T3 (la cabeza de la conclusión es una constante de uno, el otro
    aparece fuera de las instancias) y además el teorema se declara en el
    TERRITORIO de b: es un teorema de b que habla de a. Dos variantes, en este
    orden: T4a (territorio = el segundo nivel del módulo de un ancla de b,
    `Mathlib.FieldTheory`) y T4b (el directorio del módulo del ancla,
    `Mathlib.FieldTheory.Galois`). Como T4 se pensó DESPUÉS de ver el nulo de
    T3, se mide contra un NULO NUEVO: otros 600 pares, semilla 20261003, sin
    repetir los del primero. Orden de la familia teorema: T1, T2, T3, T4a, T4b.
  * LA NARRATIVA CONJUNTISTA. `zfc-axioms` se denota por los axiomas de ZFC tal
    como están en Mathlib: teoremas sobre el tipo `ZFSet` (`ZFSet.ext`,
    `ZFSet.mem_pair`, ...). Una arista que sale de `zfc-axioms` o de `sets` y
    que Lean no confirma se marca NARRATIVA: es la narrativa conjuntista del
    estudiante, que se muestra, y Lean no la sostiene así —Mathlib no
    construye sobre los axiomas de ZFC: los demuestra, sobre `ZFSet`—. El
    puente está en `MetamathProver/Verdad/Narrativa.lean`.

LAS DOS LECTURAS DE UNA FLECHA (02-10-2026, después de medir, y no cambia nada)
------------------------------------------------------------------------------
Con lo de arriba, el grafo SEPARÓ lo que una sola clase de flecha cargaba: las
87 dependencias a mano que Lean clasificó como navegación o narrativa pasaron a
STUDY, el orden de estudio, que Lean no juzga y que hace navegable el grafo.
DEPENDENCY quedó con la lectura de Lean. Y se recuperó una flecha de
enseñanza, `homological-algebra => homological-algebra-cat`.

No es una regla nueva de medir y no toca la puerta: las STUDY son la misma
población de flechas a mano, se juzgan igual y entran en la misma tasa. Lo que
cambia es que el informe las separa (`lectura`) y vigila la separación con dos
guardas: ninguna DEPENDENCY a mano puede ser navegación o narrativa
(`dependencias_que_lean_no_ve`), y una STUDY que Lean confirma es candidata a
volver a DEPENDENCY (`estudio_que_lean_confirma`). Los colímites se calculan
en cada orden: los del de estudio con su cuenta de siempre, y los del de Lean
aparte (`colimites_del_orden_de_lean`).

FUERA DE ESTA PASADA, CON SU MOTIVO
-----------------------------------
Las 567 traducciones de un concepto a una táctica afirman que la táctica
cierra enunciados de ese concepto; eso se decide ejecutándola en la categoría
de estados de prueba, que es otra máquina. Se cuentan, no se juzgan aquí.

COSTE
-----
Dos compilaciones con `import Mathlib`: el informe (~5 min en el USB) y los
certificados. Sin API.

    python -m scripts.verdad_en_lean
    python -m scripts.verdad_en_lean --reusar         # sin Lean: relee tmp/verdad.tsv
    python -m scripts.verdad_en_lean --sin-certificar # informe sí, certificados no
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import logging
import os
import random
import subprocess
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

INFORME = RAIZ + "/tmp/verdad_informe.lean"
CRUDO = RAIZ + "/tmp/verdad.tsv"
CLASES = RAIZ + "/tmp/verdad_clases.tsv"
#: las variantes de cada clase, en el orden en que se prueban: ver la cabecera
VARIANTES = {"grano": ("G", "G1"), "teorema": ("T1", "T2", "T3", "T4a", "T4b")}
#: contra qué nulo se mide cada variante: T4 se pensó después de ver el
#: primero, y se mide contra uno nuevo
NULO_DE = {"T4a": "nulo2", "T4b": "nulo2"}
SEMILLA_NULO2 = 20261003
#: el suelo de la narrativa conjuntista: lo que sale de aquí y Lean no confirma
#: se marca NARRATIVA (ver la cabecera)
NARRATIVA_CONJUNTISTA = frozenset({"zfc-axioms", "sets"})
#: la denotación de los fundamentos que no ofrecen nombres al prompt: los
#: axiomas de ZFC son, en Mathlib, teoremas sobre `ZFSet`
FUNDAMENTOS = {
    "zfc-axioms": ["ZFSet.ext", "ZFSet.notMem_empty", "ZFSet.mem_pair", "ZFSet.mem_sUnion",
                   "ZFSet.mem_powerset", "ZFSet.mem_sep", "ZFSet.mem_image",
                   "ZFSet.omega_zero", "ZFSet.omega_succ", "ZFSet.regularity"],
}
#: lo que Lean puede juzgar de una dependencia: los dos extremos denotados y con
#: algo que los distinga. «sin denotación» y «misma denotación» no se juzgan.
JUZGABLES = frozenset({"verdadera", "al revés", "sin relación"})
SALIDA = RAIZ + "/data/verdad.json"
CERTIFICADOS = RAIZ + "/MetamathProver/Verdad/Certificados.lean"
SEMILLA = 20260930
N_NULO = 600
#: los nulos de la cobertura, con su propia semilla (ver la cabecera)
SEMILLA_COBERTURA = 20261002
N_NULO_COBERTURA = 300
#: la puerta: ver la cabecera
FACTOR_MINIMO = 5.0
NULO_MAXIMO = 0.05

#: Desde el 02-10-2026 una flecha a mano es de una de dos lecturas: la de
#: Lean (DEPENDENCY) o el orden de estudio (STUDY). Las dos se juzgan igual
#: —son la misma población que la puerta midió— y el resumen las separa.
LECTURA = {"DEPENDENCY": "lean", "STUDY": "estudio"}


# ── el modelo, tal como lo construye el runtime ──────────────────────────────
def cargar_grafo():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    return n._graph


def grupo_de(m) -> str:
    """El mismo reparto que `scripts/anclas.py`."""
    t = m.morphism_type.name
    c = (m.metadata or {}).get("construccion")
    return ("analogía" if t == "ANALOGY" else
            "traducción" if t == "TRANSLATION" else
            "jerarquía de módulos" if c == "jerarquia" else
            "cosido a área" if c == "cobertura" else
            "dependencia a mano")


def denotaciones(graph) -> dict:
    """id -> constantes que lo denotan: las que ofrece al prompt más su nombre
    categórico, como en `contrapartes_formales`. Se incluyen los conceptos que
    callan en el prompt: callar es no ofrecer nombres, no dejar de denotar."""
    from scripts.contrapartes_formales import nombres_por_concepto
    den = {k: [n for n, _ in v] for k, v in nombres_por_concepto(graph).items()}
    for k, ns in FUNDAMENTOS.items():
        if k in graph.skill_ids and k not in den:
            den[k] = list(ns)
    return den


def prefijos_de_area() -> dict:
    """`area-algebra` -> ["Mathlib.Algebra"]: la misma regla que `_area_de`."""
    from nucleo.pillars import math_domains as md
    from nucleo.pillars.areas import AREAS_CANONICAS
    inverso = {v: k for k, v in md._RENOMBRA_AREA.items()}
    res = {}
    for a in sorted(AREAS_CANONICAS):
        ps = ["Mathlib." + inverso.get(a, a)]
        ps += ["Mathlib.Data." + x for x, dest in sorted(md._AREA_DE_DATA.items())
               if dest == a]
        res["area-" + a.lower()] = ps
    return res


def area_de_modulo(modulo: str) -> str:
    from nucleo.pillars import math_domains as md
    from nucleo.pillars.areas import AREAS_CANONICAS
    if not modulo.startswith("Mathlib."):
        return ""
    a = md._area_de(modulo)
    return a if a in AREAS_CANONICAS else ""


def _s(t: str) -> str:
    return '"%s"' % t.replace("\\", "\\\\").replace('"', '\\"')


# ── el informe: lo que el modelo afirma, para que Lean lo decida ────────────
def afirmaciones(graph, den: dict, areas: dict):
    """(consultas de flecha, consultas de pertenencia, pares nulos, fuera)."""
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    flechas, pertenencias, fuera = {}, {}, collections.Counter()
    unidos = set()
    for m in graph.morphisms:
        t = m.morphism_type.name
        if t == "IDENTITY":
            continue
        unidos.add((m.source_id, m.target_id))
        unidos.add((m.target_id, m.source_id))
        g = grupo_de(m)
        destino_sort = meta.get(m.target_id, {}).get("sort")
        if t == "TRANSLATION" and destino_sort in ("TACTICA", "ESTRATEGIA"):
            fuera["traducción a táctica o estrategia"] += 1
            continue
        flechas.setdefault((m.source_id, m.target_id), g)
        if m.source_id in areas:
            pertenencias.setdefault((m.source_id, m.target_id), g)
    curados = sorted(s for s in den
                     if (meta[s].get("sort") or "CONCEPTO") == "CONCEPTO"
                     and not meta[s].get("origen"))
    rnd = random.Random(SEMILLA)
    nulos, vistos = [], set()
    while len(nulos) < N_NULO:
        a, b = rnd.sample(curados, 2)
        if (a, b) in unidos or (a, b) in vistos:
            continue
        vistos.add((a, b))
        nulos.append((a, b))
    return flechas, pertenencias, nulos, fuera


def nulos_frescos(graph, den: dict, ya: list) -> list:
    """El segundo nulo: 600 pares de conceptos curados que el grafo no une, con
    otra semilla y sin repetir los del primero. Para las variantes pensadas
    después de ver el primero (T4)."""
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    unidos = set()
    for m in graph.morphisms:
        if m.morphism_type.name != "IDENTITY":
            unidos.add((m.source_id, m.target_id))
            unidos.add((m.target_id, m.source_id))
    curados = sorted(s for s in den
                     if (meta[s].get("sort") or "CONCEPTO") == "CONCEPTO"
                     and not meta[s].get("origen"))
    rnd = random.Random(SEMILLA_NULO2)
    vistos = set(ya)
    out = []
    while len(out) < N_NULO:
        a, b = rnd.sample(curados, 2)
        if (a, b) in unidos or (a, b) in vistos:
            continue
        vistos.add((a, b))
        out.append((a, b))
    return out


def prefijos_de_modulo(graph) -> dict:
    """`mathlib-algebra-order` -> ["Mathlib.Algebra.Order"]: un nodo MODULO se
    denota por su prefijo de módulo, como un área."""
    return {s.id: [s.metadata["modulo"]] for s in graph.skills
            if (s.metadata or {}).get("sort") == "MODULO" and (s.metadata or {}).get("modulo")}


def afirmaciones_cobertura(graph, den: dict, areas: dict, modulos: dict) -> dict:
    """Las consultas de los módulos —contiene y usado en— y los tres nulos de la
    cobertura, con su propia semilla (ver la cabecera)."""
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    conjuntos = {**areas, **modulos}
    contiene, usos, unidos = {}, {}, set()
    for m in graph.morphisms:
        if m.morphism_type.name == "IDENTITY":
            continue
        a, b = m.source_id, m.target_id
        unidos.add((a, b))
        unidos.add((b, a))
        g = grupo_de(m)
        if a in areas and b in modulos:
            contiene.setdefault((a, b), g)
        elif a in den and b in conjuntos and a not in conjuntos:
            # un concepto —o un fundamento con denotación, como `zfc-axioms`—
            # hacia un conjunto de módulos
            usos.setdefault((a, b), g)
    curados = sorted(s for s in den
                     if (meta[s].get("sort") or "CONCEPTO") == "CONCEPTO"
                     and not meta[s].get("origen"))
    rnd = random.Random(SEMILLA_COBERTURA)

    def muestra(xs, ys):
        out, vistos, intentos = [], set(), 0
        while len(out) < N_NULO_COBERTURA and intentos < 200000:
            intentos += 1
            x, y = rnd.choice(xs), rnd.choice(ys)
            if x == y or (x, y) in unidos or (x, y) in vistos:
                continue
            vistos.add((x, y))
            out.append((x, y))
        return out

    return {"contiene": contiene, "usos": usos,
            "nulo_pertenencia": muestra(sorted(areas), curados),
            "nulo_contiene": muestra(sorted(areas), sorted(modulos)),
            "nulo_uso": muestra(curados, sorted(conjuntos))}


def escribir_informe(den, areas, flechas, pertenencias, nulos,
                     modulos: dict | None = None, cob: dict | None = None,
                     nulos2: list | None = None) -> None:
    modulos, cob, nulos2 = modulos or {}, cob or {}, nulos2 or []
    p = ["import Mathlib", "import MetamathProver.Verdad.Relaciones", ""]
    for c in sorted(den):
        p.append("denota_si_existe %s [%s]" % (_s(c), ", ".join(_s(n) for n in den[c])))
    for a in sorted(areas):
        p.append("denota_area %s [%s]" % (_s(a), ", ".join(_s(x) for x in areas[a])))
    for a in sorted(modulos):
        p.append("denota_area %s [%s]" % (_s(a), ", ".join(_s(x) for x in modulos[a])))
    p.append("#preparar_relaciones")
    if cob:
        p.append("#preparar_usos")
    for (a, b), g in sorted(flechas.items()):
        p.append("consulta %s %s %s" % (_s(g), _s(a), _s(b)))
    for (a, b) in nulos:
        p.append("consulta %s %s %s" % (_s("nulo"), _s(a), _s(b)))
    for (a, b) in nulos2:
        p.append("consulta %s %s %s" % (_s("nulo2"), _s(a), _s(b)))
    for (a, c), g in sorted(pertenencias.items()):
        p.append("consulta_pertenece %s %s %s" % (_s(g), _s(a), _s(c)))
    if cob:
        for (a, c) in cob["nulo_pertenencia"]:
            p.append("consulta_pertenece %s %s %s" % (_s("nulo"), _s(a), _s(c)))
        for (a, m), g in sorted(cob["contiene"].items()):
            p.append("consulta_contiene %s %s %s" % (_s(g), _s(a), _s(m)))
        for (a, m) in cob["nulo_contiene"]:
            p.append("consulta_contiene %s %s %s" % (_s("nulo"), _s(a), _s(m)))
        for (c, m), g in sorted(cob["usos"].items()):
            p.append("consulta_uso %s %s %s" % (_s(g), _s(c), _s(m)))
        for (c, m) in cob["nulo_uso"]:
            p.append("consulta_uso %s %s %s" % (_s("nulo"), _s(c), _s(m)))
    p.append("#volcar_verdad %s" % _s(CRUDO))
    p.append("#volcar_clases %s" % _s(CLASES))
    io.open(INFORME, "w", encoding="utf-8", newline="\n").write("\n".join(p) + "\n")


def correr_lean(ruta: str) -> tuple:
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", ruta], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=5400)
    return r.returncode, (r.stdout or "") + (r.stderr or ""), time.time() - t0


def leer_crudo() -> dict:
    d = {"V": [], "P": [], "A": [], "M": [], "K": [], "U": [], "F": {}, "T": 0}
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0] == "V":
            # grupo a b veredicto relacion x y [instancia construccion]
            d["V"].append((c[1:] + ["-", "-"])[:9])
        elif c[0] in ("P", "A", "M", "K"):
            # K: grupo área módulo veredicto testigo
            d[c[0]].append(c[1:])
        elif c[0] == "U":
            # grupo concepto nodo veredicto k n k_global total testigo módulo
            g, a, m, v, k, n, kg, t, w, wm = c[1:11]
            d["U"].append((g, a, m, v, int(k), int(n), int(kg), int(t), w, wm))
        elif c[0] == "F":
            d["F"][c[1]] = int(c[2])
        elif c[0] == "T":
            d["T"] = int(c[1])
    return d


def leer_clases() -> dict:
    """(grupo, a, b) -> lo que Lean dijo de grano y de teorema para ese par."""
    d = {}
    if not os.path.exists(CLASES):
        return d
    for linea in io.open(CLASES, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0] != "C" or len(c) < 20:
            continue
        x = {"G": c[4], "G_testigo": c[5:9], "G1": c[9], "G1_testigo": c[10:14],
             "T1": int(c[14]), "T1_testigo": c[15], "T2": int(c[16]), "T2_testigo": c[17],
             "T3": int(c[18]), "T3_testigo": c[19]}
        if len(c) >= 24:
            x.update({"T4a": int(c[20]), "T4a_testigo": c[21],
                      "T4b": int(c[22]), "T4b_testigo": c[23]})
        d[(c[1], c[2], c[3])] = x
    return d


def _cumple(x: dict, variante: str) -> bool:
    """El grano tiene sentido —cuenta solo hacia delante, como `verdadera`—; el
    teorema no lo tiene: un enunciado que menciona a los dos no dice quién
    necesita a quién."""
    if variante.startswith("G"):
        return x[variante] == "adelante"
    return x[variante] > 0


def clasificar_lo_no_confirmado(inf: dict, crudo: dict, clases: dict) -> dict:
    """Las puertas de grano y teorema, y la marca de cada flecha que Lean no
    confirma. Escribe la marca en cada flecha (`no_confirmada`) y devuelve el
    resumen. Las reglas están en la cabecera, escritas antes de medir."""
    mano = [(f["veredicto"], clases.get((f["grupo"], f["de"], f["a"])))
            for f in inf["flechas"]
            if f["grupo"] == "dependencia a mano" and f["veredicto"] in JUZGABLES]
    nulos = {g0: [(v, clases.get((g, a, b))) for g, a, b, v, *_ in crudo["V"]
                  if g == g0 and v in JUZGABLES]
             for g0 in ("nulo", "nulo2")}

    def tasa(filas, var):
        return sum(1 for v, x in filas
                   if v == "verdadera" or (x is not None and var in x and _cumple(x, var))
                   ) / max(1, len(filas))

    puertas, elegida = {}, {}
    for familia, variantes in VARIANTES.items():
        elegida[familia] = None
        for var in variantes:
            nulo = nulos[NULO_DE.get(var, "nulo")]
            if not nulo:
                continue
            tf, tn = tasa(mano, var), tasa(nulo, var)
            pasa = bool(tn <= NULO_MAXIMO and tf >= FACTOR_MINIMO * tn)
            puertas[var] = {"tasa_flechas": round(tf, 4), "tasa_nulo": round(tn, 4),
                            "factor": round(tf / tn, 2) if tn else None, "pasa": pasa,
                            "solo_la_variante_en_el_nulo": round(sum(
                                1 for v, x in nulo if x is not None and var in x and _cumple(x, var)
                            ) / max(1, len(nulo)), 4),
                            "nulo": NULO_DE.get(var, "nulo"), "pares_nulos": len(nulo)}
            if pasa and elegida[familia] is None:
                elegida[familia] = var
    # si ninguna variante de una familia pasa, la marca usa la más estricta y
    # lo dice (`discrimina: false`): es un hecho de Lean, pero no distingue
    usar = {fam: (elegida[fam] or vs[-1]) for fam, vs in VARIANTES.items()}

    cuenta = collections.Counter()
    for f in inf["flechas"]:
        if f["veredicto"] not in ("sin relación", "al revés"):
            continue
        x = clases.get((f["grupo"], f["de"], f["a"]))
        if x is None:
            continue
        if f["veredicto"] == "al revés":
            clase = "al revés"
        elif _cumple(x, usar["grano"]):
            clase = "grano"
        elif usar["teorema"] in x and _cumple(x, usar["teorema"]):
            clase = "teorema"
        elif f["de"] in NARRATIVA_CONJUNTISTA:
            # la narrativa conjuntista del estudiante: se muestra, y Lean no la
            # sostiene así (ver la cabecera y Narrativa.lean)
            clase = "narrativa"
        else:
            clase = "navegación"
        nc = {"clase": clase}
        if clase == "grano":
            xx, y, z, como = x[usar["grano"] + "_testigo"]
            nc.update(variante=usar["grano"], discrimina=elegida["grano"] is not None,
                      testigo={"de_b": xx, "necesita": y, "de_a": z, "y_es": como})
        elif clase == "teorema":
            nc.update(variante=usar["teorema"], discrimina=elegida["teorema"] is not None,
                      testigo=x[usar["teorema"] + "_testigo"], teoremas=x[usar["teorema"]])
        nc["medido"] = {v: x[v] for v in ("G", "G1", "T1", "T2", "T3", "T4a", "T4b") if v in x}
        f["no_confirmada"] = nc
        cuenta[(f["grupo"], clase)] += 1
    return {"puertas": puertas, "elegida": elegida, "marca_con": usar,
            "por_grupo": {"%s · %s" % k: n for k, n in sorted(cuenta.items())}}


def _puerta(tf: float, tn: float) -> dict:
    return {"tasa_flechas": round(tf, 4), "tasa_nulo": round(tn, 4),
            "factor": round(tf / tn, 2) if tn else None,
            "pasa": bool(tn <= NULO_MAXIMO and tf >= FACTOR_MINIMO * tn)}


def _uso_denso(k, n, kg, t) -> bool:
    """U2, la misma cuenta que `usoDenso` en Relaciones.lean."""
    return k >= 3 and n > 0 and k * t >= 2 * kg * n


def clasificar_cobertura(inf: dict, crudo: dict) -> dict:
    """Las puertas de la pertenencia (con su nulo, por fin), de CONTIENE y de
    USADO EN, y la marca de cada arista que toca módulos. Reglas en la
    cabecera, escritas antes de medir."""
    def tasa(filas, ok):
        filas = list(filas)
        return sum(1 for x in filas if ok(x)) / max(1, len(filas))

    # pertenencia: lo que el grafo afirma frente al nulo
    per_g = [v for g, a, c, v, *_ in crudo["P"] if g != "nulo" and v in ("verdadera", "fuera")]
    per_n = [v for g, a, c, v, *_ in crudo["P"] if g == "nulo" and v in ("verdadera", "fuera")]
    p_per = _puerta(tasa(per_g, lambda v: v == "verdadera"), tasa(per_n, lambda v: v == "verdadera"))
    p_per.update(afirmadas=len(per_g), nulos=len(per_n))
    # contiene
    con_g = [(a, m, v, w) for g, a, m, v, w in crudo["K"] if g != "nulo" and v != "sin denotación"]
    con_n = [(a, m, v, w) for g, a, m, v, w in crudo["K"] if g == "nulo" and v != "sin denotación"]
    p_con = _puerta(tasa(con_g, lambda x: x[2] == "verdadera"), tasa(con_n, lambda x: x[2] == "verdadera"))
    p_con.update(afirmadas=len(con_g), nulos=len(con_n))
    # usado en: dos variantes, se queda la primera que pase
    uso_g = [u for u in crudo["U"] if u[0] != "nulo" and u[3] != "sin denotación"]
    uso_n = [u for u in crudo["U"] if u[0] == "nulo" and u[3] != "sin denotación"]
    cumple = {"U1": lambda u: u[3] == "verdadera",
              "U2": lambda u: u[3] == "verdadera" and _uso_denso(*u[4:8])}
    p_uso, elegida_uso = {}, None
    for var in ("U1", "U2"):
        p_uso[var] = _puerta(tasa(uso_g, cumple[var]), tasa(uso_n, cumple[var]))
        p_uso[var].update(afirmadas=len(uso_g), nulos=len(uso_n))
        if p_uso[var]["pasa"] and elegida_uso is None:
            elegida_uso = var
    marca_uso = elegida_uso or "U2"

    # la marca de cada arista de módulos
    por_par = {(f["de"], f["a"]): f for f in inf["flechas"]}
    for g, a, m, v, w in crudo["K"]:
        if g != "nulo" and (a, m) in por_par:
            por_par[(a, m)]["contiene"] = {"veredicto": v, "testigo": w,
                                          "discrimina": p_con["pasa"]}
    for u in crudo["U"]:
        g, c, m, v, k, n, kg, t, w, wm = u
        if g != "nulo" and (c, m) in por_par:
            por_par[(c, m)]["uso"] = {
                "veredicto": "verdadera" if cumple[marca_uso](u) else
                             ("sin denotación" if v == "sin denotación" else "sin relación"),
                "variante": marca_uso, "discrimina": elegida_uso is not None,
                "declaraciones": k, "del_nodo": n, "en_la_biblioteca": kg, "total": t,
                "testigo": [w, wm], "narrativa": c in NARRATIVA_CONJUNTISTA}
    return {"pertenencia": p_per, "contiene": p_con, "uso": p_uso,
            "uso_elegida": elegida_uso, "uso_marca_con": marca_uso,
            "contiene_veredictos": dict(collections.Counter(x[2] for x in con_g)),
            "uso_veredictos": dict(collections.Counter(
                ("verdadera" if cumple[marca_uso](u) else "sin relación") for u in uso_g))}


# ── lo que Lean dijo ────────────────────────────────────────────────────────
def clasificar(graph, den, crudo, fuera) -> dict:
    from nucleo.graph.huella import huella, mathlib_fijada
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    # las aristas del grafo, y solo ellas: los nulos —el primero y el fresco—
    # son pares que el grafo NO une, y colados aquí acabarían certificados
    ver = {(a, b): (g, v, r, x, y, i, c)
           for g, a, b, v, r, x, y, i, c in crudo["V"] if not g.startswith("nulo")}
    nulo = [v for g, a, b, v, r, x, y, i, c in crudo["V"] if g == "nulo"]
    nulo_ext = [(v, i, c) for g, a, b, v, r, x, y, i, c in crudo["V"] if g == "nulo"]
    per = {(a, c): (g, v, n, m) for g, a, c, v, n, m in crudo["P"]}

    tipos = collections.defaultdict(set)
    for m in graph.morphisms:
        if m.morphism_type.name != "IDENTITY":
            tipos[(m.source_id, m.target_id)].add(m.morphism_type.name)
    flechas = []
    for (a, b), (g, v, r, x, y, i, c) in sorted(ver.items()):
        f = {"de": a, "a": b, "grupo": g, "veredicto": v,
             "tipos": sorted(tipos.get((a, b), ()))}
        if g == "dependencia a mano":
            # la lectura de la flecha a mano: si es de estudio lo dice su tipo
            f["lectura"] = "estudio" if "STUDY" in f["tipos"] else "lean"
        if r:
            f["relacion"], f["testigo"] = r, [x, y]
        if v != "verdadera" and (i == "adelante" or c == "adelante"):
            f["medidas"] = {"instancia": i, "construccion": c}
        if (a, b) in per:
            _g, pv, pn, pm = per[(a, b)]
            f["pertenencia"] = {"veredicto": pv, "testigo": [pn, pm]}
        flechas.append(f)

    resumen = collections.defaultdict(collections.Counter)
    for f in flechas:
        resumen[f["grupo"]][f["veredicto"]] += 1
    pertenencia = collections.defaultdict(collections.Counter)
    for (a, c), (g, v, n, m) in per.items():
        pertenencia[g][v] += 1

    # la puerta
    mano = [f for f in flechas if f["grupo"] == "dependencia a mano"
            and f["veredicto"] in JUZGABLES]
    # las dos tasas sobre lo que Lean pudo juzgar: los dos extremos denotados,
    # y con algo que los distinga (no «misma denotación»)
    nulo_j = [v for v in nulo if v in JUZGABLES]
    t_fl = sum(f["veredicto"] == "verdadera" for f in mano) / max(1, len(mano))
    t_nu = sum(v == "verdadera" for v in nulo_j) / max(1, len(nulo_j))
    puerta = {"factor_minimo": FACTOR_MINIMO, "nulo_maximo": NULO_MAXIMO,
              "flechas_juzgadas": len(mano), "tasa_flechas": round(t_fl, 4),
              "pares_nulos": len(nulo), "nulo_juzgados": len(nulo_j),
              "tasa_nulo": round(t_nu, 4),
              "nulo_al_reves": round(sum(v == "al revés" for v in nulo_j) / max(1, len(nulo_j)), 4),
              "factor": round(t_fl / t_nu, 2) if t_nu else None}
    puerta["pasa"] = bool(t_nu <= NULO_MAXIMO and t_fl >= FACTOR_MINIMO * t_nu)

    # LAS AMPLIACIONES MEDIDAS, cada una contra el mismo nulo y la misma puerta.
    # No certifican: dicen cuánto ganaría la verdad si una arista pudiera
    # afirmar también «b es una instancia de a» o «de a se construye b».
    def admite(v, i, c, cuales):
        return v == "verdadera" or ("instancia" in cuales and i == "adelante") \
            or ("construccion" in cuales and c == "adelante")
    mano_ext = [(f["veredicto"], f.get("medidas", {}).get("instancia", "no"),
                 f.get("medidas", {}).get("construccion", "no")) for f in mano]
    nulo_ext_j = [t for t in nulo_ext if t[0] in JUZGABLES]
    ampliaciones = {}
    for nombre, cuales in (("instancia", ("instancia",)), ("construccion", ("construccion",)),
                           ("las dos", ("instancia", "construccion"))):
        tf = sum(admite(*t, cuales) for t in mano_ext) / max(1, len(mano_ext))
        tn = sum(admite(*t, cuales) for t in nulo_ext_j) / max(1, len(nulo_ext_j))
        ampliaciones[nombre] = {
            "ganadas": sum(admite(*t, cuales) and t[0] != "verdadera" for t in mano_ext),
            "tasa_flechas": round(tf, 4), "tasa_nulo": round(tn, 4),
            "factor": round(tf / tn, 2) if tn else None,
            "pasaria": bool(tn <= NULO_MAXIMO and tf >= FACTOR_MINIMO * tn)}

    # la proyección a la base, vista por Lean: dónde se declaran las anclas
    modulos = collections.defaultdict(list)
    for c, n, m in crudo["M"]:
        modulos[c].append(m)
    proyeccion = {}
    for c in sorted(den):
        md = meta.get(c, {})
        if (md.get("sort") or "CONCEPTO") != "CONCEPTO" or md.get("origen"):
            continue
        ars = sorted({area_de_modulo(m) for m in modulos.get(c, [])} - {""})
        declarada = md.get("area") or ""
        proyeccion[c] = {"area_declarada": declarada, "areas_de_sus_anclas": ars,
                         "coincide": (declarada in ars) if ars else None}

    return {
        "grafo": huella(graph), "mathlib": mathlib_fijada(),
        "fecha": time.strftime("%Y-%m-%d"),
        "puerta": puerta,
        "ampliaciones_medidas": ampliaciones,
        "resumen": {g: dict(c) for g, c in sorted(resumen.items())},
        "pertenencia": {g: dict(c) for g, c in sorted(pertenencia.items())},
        "fuera_de_esta_pasada": dict(fuera),
        "ausentes": sorted(crudo["A"]),
        "proyeccion": proyeccion,
        "teoremas": crudo["T"],
        "fibra": dict(sorted(crudo["F"].items())),
        "flechas": flechas,
    }


def por_lectura(inf: dict) -> dict:
    """Lo que Lean dice de cada lectura, y las dos guardas de la separación.

    `lean`: las DEPENDENCY a mano. Si Lean clasifica una como navegación o
    narrativa, la lectura de Lean está afirmando lo que Lean no ve: es la
    guarda `dependencias_que_lean_no_ve`, y vacía es lo correcto.

    `estudio`: las STUDY. Que Lean no las vea es lo esperado; si confirma una
    —verdadera, o de grano o teorema certificable—, es candidata a pasar a
    DEPENDENCY: `estudio_que_lean_confirma`.
    """
    cuenta = {"lean": collections.Counter(), "estudio": collections.Counter()}
    no_ve, confirma = [], []
    for f in inf["flechas"]:
        lec = f.get("lectura")
        if lec is None:
            continue
        clase = (f.get("no_confirmada") or {}).get("clase")
        cuenta[lec][clase or f["veredicto"]] += 1
        if lec == "lean" and clase in ("navegación", "narrativa"):
            no_ve.append([f["de"], f["a"], clase])
        if lec == "estudio" and (f["veredicto"] == "verdadera"
                                 or clase in ("grano", "teorema")):
            confirma.append([f["de"], f["a"], clase or f["veredicto"]])
    return {"lean": dict(cuenta["lean"]), "estudio": dict(cuenta["estudio"]),
            "dependencias_que_lean_no_ve": sorted(no_ve),
            "estudio_que_lean_confirma": sorted(confirma)}


# ── forma y verdad juntas ───────────────────────────────────────────────────
def colimites_sobre_verdad(graph, inf: dict) -> dict:
    """Cuántos colímites registrados lo siguen siendo si el orden contiene SOLO
    aristas que Lean dio por verdaderas.

    La forma se decide en Lean sobre el orden que Python pasa
    (`build_colimit(..., con_lean=True)`); si una pata del co-cono es una
    arista falsa, es forma verificada sobre un modelo que no es verdad. Aquí
    se rehace la cuenta sobre el orden verdadero: cada componente tiene que
    llegar al ápice por aristas verdaderas, y el ápice tiene que seguir siendo
    la MENOR cota superior.
    """
    import networkx as nx
    from nucleo.graph.complexity import build_hierarchy_to_fixpoint
    from nucleo.mes.patterns import ColimitBuilder, PatternManager
    pm = PatternManager()
    cb = ColimitBuilder(pm)
    build_hierarchy_to_fixpoint(graph, pm, cb)
    descs = []
    for p in pm.all_patterns:
        c = cb.get_colimit_for_pattern(p.id)
        if c:
            descs.append((sorted(p.component_ids), c.skill_id))

    # EL ORDEN ES EL DE LOS COLÍMITES, no todas las aristas. Los colímites se
    # calculan sobre `ORDER_MORPHISMS` (dependencia y especialización); una
    # primera cuenta que metió traducciones y analogías dio 31 aristas en vez
    # de estas, y tres colímites que «no eran el menor» y sí lo son.
    def estado(f):
        if f.get("pertenencia", {}).get("veredicto") == "verdadera":
            return "pertenece"
        return f["veredicto"]
    por_par = {(f["de"], f["a"]): f for f in inf["flechas"]}
    # el orden de estudio, que es el del sistema, CON su regla: la dependencia
    # que contradice una flecha de estudio no está en él (`en_orden`)
    orden = {(m.source_id, m.target_id) for m in graph.morphisms
             if graph.en_orden(m, type(graph).ORDER_MORPHISMS)}

    def grafo(admite):
        G = nx.DiGraph()
        G.add_nodes_from(s.id for s in graph.skills)
        G.add_edges_from(e for e in orden
                         if e in por_par and admite(por_par[e]))
        return G

    def veredicto(G, comp, apex):
        alc = lambda u: nx.descendants(G, u) | {u}
        if not all(apex in alc(c) for c in comp):
            return "el ápice ya no es cota"
        cotas = set.intersection(*[alc(c) for c in comp])
        return "colímite" if all(u in alc(apex) for u in cotas) else "cota, no la menor"

    G_verdad = grafo(lambda f: estado(f) in ("verdadera", "pertenece"))
    # el segundo nivel de verdad: la estricta más el grano que se certifica
    certificables = {(f["de"], f["a"]) for f in granos_certificables(inf)}
    G_grano = grafo(lambda f: estado(f) in ("verdadera", "pertenece")
                    or (f["de"], f["a"]) in certificables)
    # el tercer nivel: además, lo que une un teorema certificado
    por_teorema = certificables | {(f["de"], f["a"]) for f in teoremas_certificables(inf)}
    G_teorema = grafo(lambda f: estado(f) in ("verdadera", "pertenece")
                      or (f["de"], f["a"]) in por_teorema)
    G_juzgable = grafo(lambda f: estado(f) in ("verdadera", "pertenece", "sin denotación"))
    G_todo = grafo(lambda f: True)
    filas, sostienen = [], collections.defaultdict(list)
    for comp, apex in descs:
        v = veredicto(G_verdad, comp, apex)
        if v == "colímite":
            por_que = "sigue sobre aristas verdaderas"
        elif veredicto(G_todo, comp, apex) != "colímite":
            por_que = "no lo es ni en el orden entero"
        elif veredicto(G_juzgable, comp, apex) == "colímite":
            por_que = "cae solo por falta de denotación"
        else:
            por_que = "lo tumba una arista que Lean juzgó y no confirmó"
            # las aristas no confirmadas de los caminos de cada pata que cae
            for c in comp:
                if nx.has_path(G_juzgable, c, apex):
                    continue
                for camino in nx.all_simple_paths(G_todo, c, apex):
                    for e in zip(camino, camino[1:]):
                        if estado(por_par[e]) in ("sin relación", "al revés"):
                            if (apex, tuple(comp)) not in sostienen[e]:
                                sostienen[e].append((apex, tuple(comp)))
        filas.append({"apice": apex, "componentes": comp, "veredicto": v, "por_que": por_que})
    aristas = []
    for (a, b), cs in sorted(sostienen.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        f = por_par[(a, b)]
        nc = f.get("no_confirmada", {})
        aristas.append({"de": a, "a": b, "veredicto": f["veredicto"],
                        "lectura": f.get("lectura"),
                        "clase": nc.get("clase"), "testigo": nc.get("testigo"),
                        "colimites": [{"apice": ap, "componentes": list(cp)} for ap, cp in cs]})
        f["sostiene_colimites"] = len(cs)
    return {"registrados": len(descs),
            "siguen": sum(f["veredicto"] == "colímite" for f in filas),
            "siguen_con_grano": sum(1 for comp, apex in descs
                                    if veredicto(G_grano, comp, apex) == "colímite"),
            "siguen_con_teorema": sum(1 for comp, apex in descs
                                      if veredicto(G_teorema, comp, apex) == "colímite"),
            "por_que": dict(collections.Counter(f["por_que"] for f in filas)),
            "aristas_que_los_sostienen": aristas,
            "filas": filas}


def colimites_del_orden_de_lean(graph, inf: dict) -> dict:
    """Los colímites del ORDEN DE LEAN, calculados en él y no heredados.

    El orden de estudio y el de Lean no son uno refinamiento del otro, así que
    sus colímites no se deducen entre sí: se calculan con la misma maquinaria
    sobre la vista de Lean (`nucleo/graph/ordenes.py`). Luego cada uno se mira
    en los tres niveles de verdad: si sigue siendo colímite cuando el orden de
    Lean se queda con lo que Lean certifica. Lo que no llega pasa por una punta
    sin denotación, que Lean no puede juzgar.
    """
    import networkx as nx
    from nucleo.graph import ordenes

    estudio = set(ordenes.colimites(graph))
    lean = ordenes.colimites(ordenes.vista_de_lean(graph))
    orden = {(m.source_id, m.target_id) for m in graph.morphisms
             if graph.en_orden(m, type(graph).LEAN_ORDER)}
    por_par = {(f["de"], f["a"]): f for f in inf["flechas"]}
    estricta = {e for e, f in por_par.items()
                if f["veredicto"] == "verdadera"
                or f.get("pertenencia", {}).get("veredicto") == "verdadera"}
    grano = estricta | {(f["de"], f["a"]) for f in granos_certificables(inf)}
    teorema = grano | {(f["de"], f["a"]) for f in teoremas_certificables(inf)}
    nodos = [s.id for s in graph.skills]

    def es_colimite(aristas, comp, apex) -> bool:
        G = nx.DiGraph()
        G.add_nodes_from(nodos)
        G.add_edges_from(aristas)
        alc = lambda u: nx.descendants(G, u) | {u}           # noqa: E731
        if not all(apex in alc(c) for c in comp):
            return False
        cotas = set.intersection(*[alc(c) for c in comp])
        return all(u in alc(apex) for u in cotas)

    niveles = {"estricta": estricta, "con grano": grano, "con teorema": teorema}
    filas = []
    for comp, apex in lean:
        fila = {"apice": apex, "componentes": list(comp),
                "tambien_en_el_de_estudio": (comp, apex) in estudio}
        for nombre, cert in niveles.items():
            fila[nombre] = es_colimite(orden & cert, comp, apex)
        filas.append(fila)
    return {"colimites": len(lean),
            "en_los_dos": sum(f["tambien_en_el_de_estudio"] for f in filas),
            "certificados": {n: sum(f[n] for f in filas) for n in niveles},
            "filas": filas}


# ── los certificados ────────────────────────────────────────────────────────
def granos_certificables(inf: dict) -> list:
    """Las dependencias a mano cuya marca es GRANO con la variante que pasó su
    puerta. Si ninguna variante de grano pasó, ninguna se certifica."""
    return [f for f in inf["flechas"]
            if f["grupo"] == "dependencia a mano"
            and f.get("no_confirmada", {}).get("clase") == "grano"
            and f["no_confirmada"].get("discrimina")]


def teoremas_certificables(inf: dict) -> list:
    """Las dependencias a mano cuya marca es TEOREMA con la variante T4a, que
    pasó su puerta contra un nulo nuevo; cada una con su teorema testigo."""
    return [f for f in inf["flechas"]
            if f["grupo"] == "dependencia a mano"
            and f.get("no_confirmada", {}).get("clase") == "teorema"
            and f["no_confirmada"].get("discrimina")
            and f["no_confirmada"].get("variante") == "T4a"
            and f["no_confirmada"].get("testigo") not in (None, "-")]


def cobertura_certificable(inf: dict) -> tuple:
    """(contiene, usos): las aristas de módulos que Lean dio por verdaderas,
    solo si su relación pasó la puerta. Y la pertenencia, solo si la suya —que
    hasta el 02-10 no tenía nulo— pasó."""
    cob = inf.get("cobertura") or {}
    con = [f for f in inf["flechas"]
           if f.get("contiene", {}).get("veredicto") == "verdadera"
           and cob.get("contiene", {}).get("pasa")]
    uso = [f for f in inf["flechas"]
           if f.get("uso", {}).get("veredicto") == "verdadera" and f["uso"].get("discrimina")]
    return con, uso


def escribir_certificados(inf: dict, den: dict, areas: dict, ausentes: set,
                          modulos: dict | None = None) -> tuple:
    modulos = modulos or {}
    conjuntos = {**areas, **modulos}
    verdaderas = [f for f in inf["flechas"] if f["veredicto"] == "verdadera"]
    per_pasa = (inf.get("cobertura") or {}).get("pertenencia", {}).get("pasa", True)
    pertenecen = [f for f in inf["flechas"]
                  if f.get("pertenencia", {}).get("veredicto") == "verdadera"] if per_pasa else []
    granos = granos_certificables(inf)
    teoremas = teoremas_certificables(inf)
    con, uso = cobertura_certificable(inf)
    usados = sorted({f["de"] for f in verdaderas} | {f["a"] for f in verdaderas}
                    | {f["a"] for f in pertenecen}
                    | {f["de"] for f in granos} | {f["a"] for f in granos}
                    | {f["de"] for f in teoremas} | {f["a"] for f in teoremas}
                    | {f["de"] for f in uso})
    arr = sorted({f["de"] for f in pertenecen} | {f["de"] for f in con}
                 | {f["a"] for f in con} | {f["a"] for f in uso})
    g = inf["grafo"]
    p = ["import Mathlib", "import MetamathProver.Verdad.Relaciones", "",
         "/-!",
         "# Certificados de verdad del grafo de conceptos",
         "",
         "GENERADO por `scripts/verdad_en_lean.py`: no se edita a mano.",
         "",
         "Grafo %d nodos / %d morfismos (huella %s), Mathlib %s, %s."
         % (g["nodos"], g["morfismos"], g["hash"], inf["mathlib"], inf["fecha"]),
         "",
         "Cada `afirma \"a\" \"b\"` es una dependencia del modelo que Lean dio por",
         "verdadera: alguna constante que denota a `b` extiende o usa a alguna que",
         "denota a `a`. Cada `afirma_grano` es una dependencia verdadera A OTRO",
         "GRANO: alguna constante de `b` necesita una estructura que está a un",
         "escalón de `extends` de una de `a` (la relación pasó su propia puerta;",
         "es una verdad más débil y va con su nombre). Cada `pertenece` es una",
         "arista de un área a un concepto que Lean dio por verdadera: el concepto",
         "se declara en un módulo del área. Lean las vuelve a decidir en cada",
         "compilación; si una deja de ser verdad, la compilación falla con su",
         "nombre.",
         "-/", ""]
    for c in usados:
        ns = [n for n in den.get(c, []) if (c, n) not in ausentes]
        p.append("denota %s [%s]" % (_s(c), ", ".join(_s(n) for n in ns)))
    for a in arr:
        p.append("denota_area %s [%s]" % (_s(a), ", ".join(_s(x) for x in conjuntos[a])))
    p.append("")
    for f in verdaderas:
        p.append("afirma %s %s" % (_s(f["de"]), _s(f["a"])))
    p.append("")
    for f in granos:
        p.append("afirma_grano %s %s" % (_s(f["de"]), _s(f["a"])))
    p.append("")
    for f in teoremas:
        p.append("afirma_teorema %s %s %s" % (_s(f["de"]), _s(f["a"]),
                                              _s(f["no_confirmada"]["testigo"])))
    p.append("")
    for f in pertenecen:
        p.append("pertenece %s %s" % (_s(f["de"]), _s(f["a"])))
    if con:
        p.append("")
        for f in con:
            p.append("afirma_contiene %s %s" % (_s(f["de"]), _s(f["a"])))
    if uso:
        p.append("")
        p.append("#preparar_usos")
        cmd = "afirma_uso" if uso[0]["uso"]["variante"] == "U1" else "afirma_uso_denso"
        for f in uso:
            p.append("%s %s %s" % (cmd, _s(f["de"]), _s(f["a"])))
    io.open(CERTIFICADOS, "w", encoding="utf-8", newline="\n").write("\n".join(p) + "\n")
    return len(verdaderas), len(granos), len(teoremas), len(pertenecen), len(con), len(uso)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reusar", action="store_true", help="no correr el informe de Lean")
    ap.add_argument("--sin-certificar", action="store_true")
    args = ap.parse_args()

    graph = cargar_grafo()
    den = denotaciones(graph)
    areas = {a: ps for a, ps in prefijos_de_area().items() if a in graph.skill_ids}
    modulos = prefijos_de_modulo(graph)
    flechas, pertenencias, nulos, fuera = afirmaciones(graph, den, areas)
    cob = afirmaciones_cobertura(graph, den, areas, modulos)
    nulos2 = nulos_frescos(graph, den, nulos)
    print("denotados %d · áreas %d · módulos %d · flechas a decidir %d · pertenencias %d · nulos %d"
          % (len(den), len(areas), len(modulos), len(flechas), len(pertenencias), len(nulos)))
    print("cobertura: contiene %d · usado en %d · nulos %d / %d / %d"
          % (len(cob["contiene"]), len(cob["usos"]), len(cob["nulo_pertenencia"]),
             len(cob["nulo_contiene"]), len(cob["nulo_uso"])))
    print("fuera de esta pasada:", dict(fuera))

    if not args.reusar:
        escribir_informe(den, areas, flechas, pertenencias, nulos, modulos, cob, nulos2)
        for ruta in (CRUDO, CLASES):
            if os.path.exists(ruta):
                os.remove(ruta)
        cod, salida, seg = correr_lean(INFORME)
        print("informe de Lean: código %d, %.0f s" % (cod, seg))
        if cod != 0 or not os.path.exists(CRUDO) or not os.path.exists(CLASES):
            print(salida[-3000:])
            raise SystemExit("Lean no produjo el informe")

    crudo = leer_crudo()
    inf = clasificar(graph, den, crudo, fuera)
    inf["no_confirmadas"] = clasificar_lo_no_confirmado(inf, crudo, leer_clases())
    inf["cobertura"] = clasificar_cobertura(inf, crudo)
    inf["lecturas"] = por_lectura(inf)
    inf["colimites_sobre_verdad"] = colimites_sobre_verdad(graph, inf)
    inf["colimites_del_orden_de_lean"] = colimites_del_orden_de_lean(graph, inf)
    cb = inf["cobertura"]
    print("\nCOBERTURA")
    for nombre, p in (("pertenencia", cb["pertenencia"]), ("contiene", cb["contiene"]),
                      ("usado en U1", cb["uso"]["U1"]), ("usado en U2", cb["uso"]["U2"])):
        print("  %-12s afirmadas %.1f %% (%d) · nulo %.1f %% (%d) · factor %s -> %s"
              % (nombre, 100 * p["tasa_flechas"], p["afirmadas"], 100 * p["tasa_nulo"],
                 p["nulos"], p["factor"], "pasa" if p["pasa"] else "no pasa"))
    print("  contiene: %s · usado en (%s): %s"
          % (cb["contiene_veredictos"], cb["uso_marca_con"], cb["uso_veredictos"]))
    pu = inf["puerta"]
    print("\nLA PUERTA: flechas %.1f %% (%d) · nulo %.1f %% (%d pares) · factor %s -> %s"
          % (100 * pu["tasa_flechas"], pu["flechas_juzgadas"], 100 * pu["tasa_nulo"],
             pu["pares_nulos"], pu["factor"], "PASA" if pu["pasa"] else "NO PASA"))
    for g, c in inf["resumen"].items():
        print("  %-22s %s" % (g, c))
    for nombre, a in inf["ampliaciones_medidas"].items():
        print("  si se admitiera %-13s +%d flechas · %.1f %% frente a nulo %.1f %% · factor %s -> %s"
              % (nombre, a["ganadas"], 100 * a["tasa_flechas"], 100 * a["tasa_nulo"],
                 a["factor"], "pasaría" if a["pasaria"] else "no pasaría"))
    print("pertenencia:", inf["pertenencia"])
    pr = inf["proyeccion"]
    ok = sum(1 for v in pr.values() if v["coincide"] is True)
    mal = sum(1 for v in pr.values() if v["coincide"] is False)
    print("proyección a la base: %d coinciden · %d no · %d sin módulo de Mathlib"
          % (ok, mal, len(pr) - ok - mal))
    nc = inf["no_confirmadas"]
    print("\nLO NO CONFIRMADO, CLASIFICADO (la variante elegida de cada familia: %s)"
          % nc["elegida"])
    for var, p in nc["puertas"].items():
        print("  %-3s flechas %.1f %% · nulo %.1f %% (solo la variante %.1f %%) · factor %s -> %s"
              % (var, 100 * p["tasa_flechas"], 100 * p["tasa_nulo"],
                 100 * p["solo_la_variante_en_el_nulo"], p["factor"],
                 "pasa" if p["pasa"] else "no pasa"))
    for k, n in nc["por_grupo"].items():
        print("  %-45s %d" % (k, n))
    cs = inf["colimites_sobre_verdad"]
    print("forma y verdad: %d de %d colímites siguen siéndolo sobre aristas verdaderas "
          "(%d con el grano certificado, %d con grano y teorema) · %s"
          % (cs["siguen"], cs["registrados"], cs["siguen_con_grano"],
             cs["siguen_con_teorema"], cs["por_que"]))
    cl = inf["colimites_del_orden_de_lean"]
    print("orden de Lean: %d colímites (%d también en el de estudio) · sobre lo "
          "certificado: %s" % (cl["colimites"], cl["en_los_dos"], cl["certificados"]))
    le = inf["lecturas"]
    print("lecturas: lean %s · estudio %s" % (le["lean"], le["estudio"]))
    print("  dependencias que Lean no ve: %s" % (le["dependencias_que_lean_no_ve"] or "ninguna"))
    print("  flechas de estudio que Lean confirma: %s" % (le["estudio_que_lean_confirma"] or "ninguna"))
    print("aristas no confirmadas que los sostienen: %d" % len(cs["aristas_que_los_sostienen"]))
    for a in cs["aristas_que_los_sostienen"]:
        print("  %-48s %-12s colímites %d  %s" % ("%s → %s" % (a["de"], a["a"]), a["clase"],
                                                  len(a["colimites"]), a["testigo"]))

    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(inf, ensure_ascii=False, indent=1))
    print("-> %s" % SALIDA)

    if args.sin_certificar:
        return 0
    if not pu["pasa"]:
        print("La puerta no pasa: no se escribe ningún certificado.")
        return 1
    ausentes = {(c, n) for c, n in crudo["A"]}
    nv, ng, nt, npe, nco, nus = escribir_certificados(inf, den, areas, ausentes, modulos)
    print("certificados: %d flechas, %d de grano, %d de teorema, %d pertenencias, "
          "%d contiene, %d usado en -> %s" % (nv, ng, nt, npe, nco, nus, CERTIFICADOS))
    t0 = time.time()
    r = subprocess.run(["lake", "build", "MetamathProver.Verdad.Certificados"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=5400)
    print("lake build de los certificados: código %d, %.0f s" % (r.returncode, time.time() - t0))
    if r.returncode != 0:
        print(((r.stdout or "") + (r.stderr or ""))[-3000:])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
