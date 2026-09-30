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
SALIDA = RAIZ + "/data/verdad.json"
CERTIFICADOS = RAIZ + "/MetamathProver/Verdad/Certificados.lean"
SEMILLA = 20260930
N_NULO = 600
#: la puerta: ver la cabecera
FACTOR_MINIMO = 5.0
NULO_MAXIMO = 0.05

ORDEN = frozenset({"DEPENDENCY", "SPECIALIZATION"})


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
    return {k: [n for n, _ in v] for k, v in nombres_por_concepto(graph).items()}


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


def escribir_informe(den, areas, flechas, pertenencias, nulos) -> None:
    p = ["import Mathlib", "import MetamathProver.Verdad.Relaciones", ""]
    for c in sorted(den):
        p.append("denota_si_existe %s [%s]" % (_s(c), ", ".join(_s(n) for n in den[c])))
    for a in sorted(areas):
        p.append("denota_area %s [%s]" % (_s(a), ", ".join(_s(x) for x in areas[a])))
    p.append("#preparar_relaciones")
    for (a, b), g in sorted(flechas.items()):
        p.append("consulta %s %s %s" % (_s(g), _s(a), _s(b)))
    for (a, b) in nulos:
        p.append("consulta %s %s %s" % (_s("nulo"), _s(a), _s(b)))
    for (a, c), g in sorted(pertenencias.items()):
        p.append("consulta_pertenece %s %s %s" % (_s(g), _s(a), _s(c)))
    p.append("#volcar_verdad %s" % _s(CRUDO))
    io.open(INFORME, "w", encoding="utf-8", newline="\n").write("\n".join(p) + "\n")


def correr_lean(ruta: str) -> tuple:
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", ruta], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=5400)
    return r.returncode, (r.stdout or "") + (r.stderr or ""), time.time() - t0


def leer_crudo() -> dict:
    d = {"V": [], "P": [], "A": [], "M": [], "F": {}, "T": 0}
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0] == "V":
            # grupo a b veredicto relacion x y [instancia construccion]
            d["V"].append((c[1:] + ["-", "-"])[:9])
        elif c[0] in ("P", "A", "M"):
            d[c[0]].append(c[1:])
        elif c[0] == "F":
            d["F"][c[1]] = int(c[2])
        elif c[0] == "T":
            d["T"] = int(c[1])
    return d


# ── lo que Lean dijo ────────────────────────────────────────────────────────
def clasificar(graph, den, crudo, fuera) -> dict:
    from nucleo.graph.huella import huella, mathlib_fijada
    meta = {s.id: (s.metadata or {}) for s in graph.skills}
    ver = {(a, b): (g, v, r, x, y, i, c)
           for g, a, b, v, r, x, y, i, c in crudo["V"] if g != "nulo"}
    nulo = [v for g, a, b, v, r, x, y, i, c in crudo["V"] if g == "nulo"]
    nulo_ext = [(v, i, c) for g, a, b, v, r, x, y, i, c in crudo["V"] if g == "nulo"]
    per = {(a, c): (g, v, n, m) for g, a, c, v, n, m in crudo["P"]}

    flechas = []
    for (a, b), (g, v, r, x, y, i, c) in sorted(ver.items()):
        f = {"de": a, "a": b, "grupo": g, "veredicto": v}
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
            and f["veredicto"] != "sin denotación"]
    # las dos tasas sobre lo que Lean pudo juzgar: los dos extremos denotados
    nulo_j = [v for v in nulo if v != "sin denotación"]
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
    nulo_ext_j = [t for t in nulo_ext if t[0] != "sin denotación"]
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
    ver = {(f["de"], f["a"]) for f in inf["flechas"] if f["veredicto"] == "verdadera"}
    G = nx.DiGraph()
    G.add_nodes_from(s.id for s in graph.skills)
    G.add_edges_from(ver)
    alc = {u: nx.descendants(G, u) | {u} for u in G}
    filas = []
    for comp, apex in descs:
        if not all(apex in alc[c] for c in comp):
            v = "el ápice ya no es cota"
        else:
            cotas = [u for u in G if all(u in alc[c] for c in comp)]
            v = "colímite" if all(u in alc[apex] for u in cotas) else "cota, no la menor"
        filas.append({"apice": apex, "componentes": comp, "veredicto": v})
    return {"registrados": len(descs),
            "siguen": sum(f["veredicto"] == "colímite" for f in filas),
            "filas": filas}


# ── los certificados ────────────────────────────────────────────────────────
def escribir_certificados(inf: dict, den: dict, areas: dict, ausentes: set) -> tuple:
    verdaderas = [f for f in inf["flechas"] if f["veredicto"] == "verdadera"]
    pertenecen = [f for f in inf["flechas"]
                  if f.get("pertenencia", {}).get("veredicto") == "verdadera"]
    usados = sorted({f["de"] for f in verdaderas} | {f["a"] for f in verdaderas}
                    | {f["a"] for f in pertenecen})
    arr = sorted({f["de"] for f in pertenecen})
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
         "denota a `a`. Cada `pertenece` es una arista de un área a un concepto que",
         "Lean dio por verdadera: el concepto se declara en un módulo del área. Lean",
         "las vuelve a decidir en cada compilación; si una deja de ser verdad, la",
         "compilación falla con su nombre.",
         "-/", ""]
    for c in usados:
        ns = [n for n in den.get(c, []) if (c, n) not in ausentes]
        p.append("denota %s [%s]" % (_s(c), ", ".join(_s(n) for n in ns)))
    for a in arr:
        p.append("denota_area %s [%s]" % (_s(a), ", ".join(_s(x) for x in areas[a])))
    p.append("")
    for f in verdaderas:
        p.append("afirma %s %s" % (_s(f["de"]), _s(f["a"])))
    p.append("")
    for f in pertenecen:
        p.append("pertenece %s %s" % (_s(f["de"]), _s(f["a"])))
    io.open(CERTIFICADOS, "w", encoding="utf-8", newline="\n").write("\n".join(p) + "\n")
    return len(verdaderas), len(pertenecen)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reusar", action="store_true", help="no correr el informe de Lean")
    ap.add_argument("--sin-certificar", action="store_true")
    args = ap.parse_args()

    graph = cargar_grafo()
    den = denotaciones(graph)
    areas = {a: ps for a, ps in prefijos_de_area().items() if a in graph.skill_ids}
    flechas, pertenencias, nulos, fuera = afirmaciones(graph, den, areas)
    print("denotados %d · áreas %d · flechas a decidir %d · pertenencias %d · nulos %d"
          % (len(den), len(areas), len(flechas), len(pertenencias), len(nulos)))
    print("fuera de esta pasada:", dict(fuera))

    if not args.reusar:
        escribir_informe(den, areas, flechas, pertenencias, nulos)
        if os.path.exists(CRUDO):
            os.remove(CRUDO)
        cod, salida, seg = correr_lean(INFORME)
        print("informe de Lean: código %d, %.0f s" % (cod, seg))
        if cod != 0 or not os.path.exists(CRUDO):
            print(salida[-3000:])
            raise SystemExit("Lean no produjo el informe")

    crudo = leer_crudo()
    inf = clasificar(graph, den, crudo, fuera)
    inf["colimites_sobre_verdad"] = colimites_sobre_verdad(graph, inf)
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
    cs = inf["colimites_sobre_verdad"]
    print("forma y verdad: %d de %d colímites siguen siéndolo sobre aristas verdaderas"
          % (cs["siguen"], cs["registrados"]))

    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(inf, ensure_ascii=False, indent=1))
    print("-> %s" % SALIDA)

    if args.sin_certificar:
        return 0
    if not pu["pasa"]:
        print("La puerta no pasa: no se escribe ningún certificado.")
        return 1
    ausentes = {(c, n) for c, n in crudo["A"]}
    nv, npe = escribir_certificados(inf, den, areas, ausentes)
    print("certificados: %d flechas, %d pertenencias -> %s" % (nv, npe, CERTIFICADOS))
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
