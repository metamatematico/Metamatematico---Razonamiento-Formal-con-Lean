# -*- coding: utf-8 -*-
"""La ficha de cada concepto del grafo: qué es en Mathlib, dicho por Lean.

POR QUÉ
-------
Un concepto del grafo vive hoy en tres sitios que nada obliga a concordar:

    math_domains.py          el nodo, sus flechas, sus palabras
    interpretacion.py        su veredicto (C/S/F/O/T) y sus nombres de Mathlib
    data/mathlib_modulos.json  los módulos donde viven esos nombres

y lo que Lean dice de todo eso estaba en dos sondas sueltas
(`contrapartes_formales`, `categorias_del_grafo`) que nadie volvía a correr.
Un nombre podía dejar de existir con una Mathlib nueva, una flecha nueva
podía entrar al revés y un concepto C perder su categoría, y ningún test se
enteraba.

Esto junta las tres fuentes y las dos sondas en UNA ficha por concepto y por
flecha, `data/anclas.json`, con la huella del grafo y el commit de Mathlib
sobre los que se hizo. `tests/test_anclas.py` la lee SIN Lean y falla si el
grafo de hoy ofrece un nombre que la ficha no ha comprobado, si aparece una
flecha al revés que nadie ha aceptado, si un concepto pierde su categoría o
si Mathlib cambió de versión.

LA FICHA NO MANDA
-----------------
Los ficheros fuente se siguen editando a mano; la ficha es su comprobación,
no su sustituto. Y no decide nada del runtime: es la base de la
explicabilidad («`Field` extiende `CommRing`») y de la curación.

    python -m scripts.anclas             # con las sondas ya guardadas
    python -m scripts.anclas --reusar    # cambiaron flechas: sin Lean, segundos
    python -m scripts.anclas --sondear   # cambiaron nombres o Mathlib (Lean)
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import logging
import os
import subprocess
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "anclas.json")
CONTRAPARTES = os.path.join(RAIZ, "data", "contrapartes_formales.json")
CATEGORIAS = os.path.join(RAIZ, "data", "categorias_del_grafo.json")
MAPA = os.path.join(RAIZ, "data", "mathlib_modulos.json")

#: Estatus de `categorias_del_grafo` que dicen «Mathlib tiene esta categoría».
CON_CATEGORIA = (
    "categoría en Mathlib",
    "categoría delgada en Mathlib, y el veredicto dice lo mismo",
    "Mathlib la tiene empaquetada con otro nombre",
)

#: Flechas que no se someten a Lean porque son verdad POR CONSTRUCCIÓN: el
#: pilar cose el módulo que cubre, y el área contiene al que vive en su
#: carpeta de Mathlib.
ESTRUCTURALES = ("cosido a área", "jerarquía de módulos")


def _leer(ruta):
    return json.load(io.open(ruta, encoding="utf-8"))


def sondear(reusar: bool = False):
    extra = ["--reusar"] if reusar else []
    for mod in ("scripts.contrapartes_formales", "scripts.categorias_del_grafo"):
        print("── %s %s" % (mod, " ".join(extra)), flush=True)
        p = subprocess.run([sys.executable, "-m", mod] + extra, cwd=RAIZ)
        if p.returncode != 0:
            raise SystemExit("%s falló (código %s)" % (mod, p.returncode))


def origen_de(sid: str, md: dict) -> str:
    if md.get("origen") == "mathlib":
        return "mathlib"
    if md.get("sort") == "AREA":
        return "area"
    return "curado"


def frase(f: dict) -> str:
    """La evidencia de una flecha, en una línea que una persona pueda leer."""
    ev = f.get("evidencia") or {}
    if f["nivel"] == "N4":
        return "teorema propio: %s" % f.get("teorema_lean")
    if f["nivel"] in ("N3", "N2"):
        partes = (ev.get("extiende", []) + ev.get("construccion", [])
                  + ev.get("usa", []) + ev.get("extiende_al_reves", [])
                  + ev.get("usa_al_reves", []))
        return partes[0] if partes else f["nivel"]
    if f["nivel"] == "puente":
        return "se ve en %s" % ", ".join(ev.get("puentes_ejemplos", [])[:2])
    return "navegación"


def construir(graph, cp: dict, ct: dict, por_skill: dict) -> dict:
    from nucleo.graph import interpretacion as I
    from nucleo.pillars.math_domains import _area_de
    from scripts.contrapartes_formales import nombres_por_concepto
    try:
        from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    except ImportError:
        NODOS_MATHLIB = []

    sondeo = ct.get("sondeo", {})
    noms = nombres_por_concepto(graph)
    generados = {n.id: [x for x in (n.nombres or []) if x] for n in NODOS_MATHLIB}
    filas_cat = {f["nodo"]: f for f in ct.get("filas", [])}
    meta = {s.id: (s.metadata or {}) for s in graph.skills}

    areas_grafo = collections.defaultdict(set)
    for m in graph.morphisms:
        if m.morphism_type.name == "IDENTITY":
            continue
        if meta.get(m.source_id, {}).get("sort") == "AREA":
            areas_grafo[m.target_id].add(m.source_id)

    conceptos = {}
    for s in sorted(graph.skills, key=lambda x: x.id):
        md = meta[s.id]
        et = I.VEREDICTO.get(s.id)
        lista = [n for n, _ in noms.get(s.id, [])] or generados.get(s.id, [])
        nombres = {n: sondeo.get(n, {}).get("clase", "sin sondear") for n in lista}
        que_es = sorted({sondeo[n]["que_es"] for n in lista
                         if n in sondeo and sondeo[n].get("que_es")})
        mods = por_skill.get(s.id, [])
        ficha = {
            "sort": md.get("sort") or "CONCEPTO",
            "origen": origen_de(s.id, md),
            "marca": getattr(et, "marca", None),
            "nombres": nombres,
            "que_es": que_es,
            "modulos": mods,
            "area_declarada": md.get("area"),
            "areas_de_sus_modulos": sorted({_area_de(x) for x in mods} - {""}),
            "areas_en_el_grafo": sorted(areas_grafo.get(s.id, ())),
        }
        fc = filas_cat.get(s.id)
        if fc:
            ficha["categoria"] = {
                "formalizacion": fc["formalizacion"],
                "parte_de": fc["parte_de"],
                "instancias": fc["instancias_de_categoria"],
                "empaquetada_como": fc["empaquetada_como"],
            }
        conceptos[s.id] = ficha

    # las flechas: las que Lean midió, y el resto con su motivo.
    #
    # EL TEOREMA ENTRA EN LA CLAVE. Entre `group-theory` y `ring-theory` hay
    # morfismos PARALELOS —el principio de multiplicidad—, tres de ellos
    # certificados cada uno por su teorema. Con (origen, destino, tipo) de
    # clave los tres N4 heredaban la evidencia del paralelo sin teorema y
    # salían como N3.
    medidas = collections.defaultdict(list)
    for f in cp.get("flechas", []):
        medidas[(f["de"], f["a"], f["tipo"], f.get("teorema_lean"))].append(f)
    flechas = []
    for m in graph.morphisms:
        t = m.morphism_type.name
        if t == "IDENTITY":
            continue
        md = m.metadata or {}
        k = (m.source_id, m.target_id, t, md.get("teorema_lean"))
        if medidas.get(k):
            f = medidas[k][0]
            fila = {"de": k[0], "a": k[1], "tipo": t, "grupo": f["grupo"],
                    "contraparte": f["nivel"], "direccion": f["direccion"],
                    "por": frase(f)}
            if k[3]:
                fila["teorema_lean"] = k[3]
        else:
            c = md.get("construccion")
            grupo = ("analogía" if t == "ANALOGY" else
                     "traducción" if t == "TRANSLATION" else
                     "jerarquía de módulos" if c == "jerarquia" else
                     "cosido a área" if c == "cobertura" else
                     "dependencia a mano")
            fila = {"de": k[0], "a": k[1], "tipo": t, "grupo": grupo,
                    "contraparte": ("estructural" if grupo in ESTRUCTURALES
                                    else "sin nombres"),
                    "direccion": None,
                    "por": ("por construcción" if grupo in ESTRUCTURALES
                            else "algún extremo no ofrece nombres de Mathlib")}
        flechas.append(fila)

    invertidas = sorted({(f["de"], f["a"]) for f in flechas
                         if f["direccion"] == "invierte"})
    no_constante = collections.Counter()
    for c in conceptos.values():
        for n, clase in c["nombres"].items():
            if clase in ("falta", "namespace", "error", "sin sondear"):
                no_constante[(c["origen"], clase)] += 1
    resumen = {
        "conceptos": dict(collections.Counter(c["origen"] for c in conceptos.values())),
        "con_nombres": dict(collections.Counter(
            c["origen"] for c in conceptos.values() if c["nombres"])),
        "nombres_que_no_son_constante": {
            "%s · %s" % k: v for k, v in sorted(no_constante.items())},
        "con_categoria_en_mathlib": sorted(
            sid for sid, c in conceptos.items()
            if c.get("categoria", {}).get("formalizacion") in CON_CATEGORIA),
        "flechas": {g: dict(collections.Counter(
            f["contraparte"] for f in flechas if f["grupo"] == g))
            for g in sorted({f["grupo"] for f in flechas})},
        "invertidas": [list(p) for p in invertidas],
    }
    return {"conceptos": conceptos, "flechas": flechas, "resumen": resumen}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sondear", action="store_true",
                    help="corre antes las dos sondas de Lean")
    ap.add_argument("--reusar", action="store_true",
                    help="rehace las sondas SIN Lean, con su ultima salida "
                         "cruda: basta si solo cambiaron flechas, no nombres")
    args = ap.parse_args()
    if args.sondear or args.reusar:
        sondear(reusar=args.reusar and not args.sondear)

    from nucleo.graph.huella import huella, mathlib_fijada
    from scripts.contrapartes_formales import cargar_grafo
    graph = cargar_grafo()
    h, rev = huella(graph), mathlib_fijada()
    cp, ct = _leer(CONTRAPARTES), _leer(CATEGORIAS)
    for nombre, src in (("contrapartes_formales", cp), ("categorias_del_grafo", ct)):
        if src.get("grafo") != h:
            raise SystemExit("%s es de otro grafo (%s; hoy %s): "
                             "python -m scripts.anclas --sondear"
                             % (nombre, src.get("grafo"), h))
        if src.get("mathlib") != rev:
            raise SystemExit("%s es de otra Mathlib (%s; hoy %s): "
                             "python -m scripts.anclas --sondear"
                             % (nombre, (src.get("mathlib") or "?")[:10], rev[:10]))
    por_skill = _leer(MAPA)["por_skill"]

    ficha = construir(graph, cp, ct, por_skill)
    r = ficha["resumen"]
    print("conceptos por origen:", r["conceptos"])
    print("con nombres:", r["con_nombres"])
    print("nombres que no son constante:", r["nombres_que_no_son_constante"])
    print("con categoría en Mathlib: %d" % len(r["con_categoria_en_mathlib"]))
    print("flechas:")
    for g, c in r["flechas"].items():
        print("  %-22s %s" % (g, c))
    print("al revés: %d %s" % (len(r["invertidas"]), r["invertidas"]))

    salida = {"grafo": h, "mathlib": rev, "fecha": time.strftime("%Y-%m-%d"),
              "fuentes": {"contrapartes_formales": cp.get("fecha"),
                          "categorias_del_grafo": ct.get("fecha")}}
    salida.update(ficha)
    io.open(SALIDA, "w", encoding="utf-8").write(
        json.dumps(salida, ensure_ascii=False, indent=1))
    print("escrito", SALIDA)


if __name__ == "__main__":
    main()
