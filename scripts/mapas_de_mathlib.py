# -*- coding: utf-8 -*-
"""Los mapas curados de Mathlib, en un fichero que el sistema lee.

Mathlib trae en `docs/` cuatro mapas tema -> declaracion que su comunidad
mantiene y que un CI comprueba contra la libreria: `overview.yaml`,
`undergrad.yaml`, `100.yaml` y `1000.yaml`. Medido el 23-10-2026
(`scripts/mapas_de_mathlib_contra_el_carcaj.py`): para nombrar, una busqueda
lexica sobre ellos empata con el carcaj a igual volumen, y aciertan en
enunciados distintos.

Esto los junta en `data/mapas_de_mathlib.json`:

    temas      por tema: mapa, titulo y sus declaraciones, cada una con su
               tipo (theorem, def, structure...) y su modulo, sacados de los
               indices de nombres del proyecto. Lo que no consta en el indice
               (instancias anonimas, enlaces) no entra: el sistema solo ofrece
               nombres comprobados
    teoremas   los 1 199 de `1000.yaml` con su id de Wikidata, su titulo en
               ingles y su nombre en español (etiqueta y alias), pedidos a
               Wikidata una vez y guardados: el traductor los protege para que
               «teorema chino del resto» no salga «Chinese theorem of the rest»
    mathlib    la version de la que salen

Solo se envian a Wikidata los identificadores, que son publicos.

    python -m scripts.mapas_de_mathlib            # lee docs/ y pide a Wikidata
    python -m scripts.mapas_de_mathlib --sin-red  # sin los nombres en español
"""
import argparse
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

SALIDA = dato("mapas_de_mathlib.json")
DOCS = os.path.join(str(RAIZ), ".lake", "packages", "mathlib", "docs")
MAPAS = ("overview.yaml", "undergrad.yaml", "100.yaml", "1000.yaml")
WIKIDATA = "https://www.wikidata.org/w/api.php"
AGENTE = "Metamatematico/1.0 (https://github.com/metamatematico)"


def _es_declaracion(v) -> bool:
    return isinstance(v, str) and bool(v.strip()) and not v.strip().startswith("http")


def _indice() -> dict:
    """nombre -> (tipo, modulo), de los dos indices del proyecto."""
    out = {}
    for f in ("sustantivos_mathlib.jsonl", "lemas_mathlib.jsonl"):
        for linea in io.open(dato(f), encoding="utf-8"):
            d = json.loads(linea)
            out.setdefault(d["nombre"], (d.get("tipo", ""), d.get("modulo", "")))
    return out


def leer_mapas() -> tuple:
    """(temas, teoremas de 1000.yaml) tal como los escribe Mathlib."""
    import yaml
    temas, mil = [], []

    def hojas(d, mapa):
        for k, v in d.items():
            if isinstance(v, dict):
                hojas(v, mapa)
            elif _es_declaracion(v):
                temas.append((mapa, str(k), [v.strip()]))

    for mapa in MAPAS:
        d = yaml.safe_load(io.open(os.path.join(DOCS, mapa), encoding="utf-8"))
        if mapa in ("overview.yaml", "undergrad.yaml"):
            hojas(d, mapa)
            continue
        for clave, v in d.items():
            if not isinstance(v, dict) or not v.get("title"):
                continue
            decls = v.get("decls") or ([v["decl"]] if v.get("decl") else [])
            decls = [x.strip() for x in decls if _es_declaracion(x)]
            if decls:
                temas.append((mapa, v["title"], decls))
            if mapa == "1000.yaml" and str(clave).startswith("Q"):
                mil.append((str(clave), v["title"], decls))
    return temas, mil


def _wikidata(ids: list) -> dict:
    q = urllib.parse.urlencode({
        "action": "wbgetentities", "ids": "|".join(ids),
        "props": "labels|aliases", "languages": "es", "format": "json"})
    req = urllib.request.Request(WIKIDATA + "?" + q, headers={"User-Agent": AGENTE})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def en_espanol(claves: list) -> dict:
    """clave de 1000.yaml -> [etiqueta y alias en español], de Wikidata.

    LAS CLAVES NO SON TODAS IDENTIFICADORES. Veinte llevan sufijo —`Q180345X`,
    `Q4724004A`— para un segundo teorema del mismo item, y Wikidata rechaza el
    lote ENTERO en el que vaya una: la primera pasada volvio con 216 de 1 199
    y sin el teorema chino del resto, sin un solo error a la vista. El
    identificador es la parte numerica; y un lote que vuelva con error se
    repite de uno en uno, para que una sola clave mala no se lleve cincuenta.
    """
    import re
    qid_de = {c: re.match(r"Q\d+", c).group(0) for c in claves if re.match(r"Q\d+", c)}
    ids = sorted(set(qid_de.values()), key=lambda q: int(q[1:]))
    por_qid, errores = {}, 0
    for i in range(0, len(ids), 50):
        lote = ids[i:i + 50]
        d = _wikidata(lote)
        if "error" in d:
            errores += 1
            ents = {}
            for q in lote:
                ents.update(_wikidata([q]).get("entities", {}))
        else:
            ents = d.get("entities", {})
        for qid, e in ents.items():
            nombres = []
            lab = (e.get("labels") or {}).get("es")
            if lab:
                nombres.append(lab["value"])
            nombres += [a["value"] for a in (e.get("aliases") or {}).get("es", [])]
            if nombres:
                por_qid[qid] = list(dict.fromkeys(nombres))
        time.sleep(0.5)                       # cortesia con la API
    if errores:
        print("  %d lotes de Wikidata volvieron con error y se repitieron de uno en uno"
              % errores)
    return {c: por_qid[q] for c, q in qid_de.items() if q in por_qid}


def _mathlib_rev() -> str:
    try:
        m = json.load(io.open(os.path.join(str(RAIZ), "lake-manifest.json"), encoding="utf-8"))
        return next(p["rev"] for p in m["packages"] if p["name"] == "mathlib")
    except Exception:                                          # noqa: BLE001
        return ""


def main(sin_red: bool) -> int:
    indice = _indice()
    crudos, mil = leer_mapas()
    temas, fuera = [], 0
    for mapa, titulo, decls in crudos:
        buenas = [{"nombre": d, "tipo": indice[d][0], "modulo": indice[d][1]}
                  for d in decls if d in indice]
        fuera += len(decls) - len(buenas)
        if buenas:
            temas.append({"mapa": mapa, "titulo": titulo, "declaraciones": buenas})
    es = {} if sin_red else en_espanol([q for q, _t, _d in mil])
    teoremas = [{"wikidata": q, "titulo": t, "es": es.get(q, []),
                 "declaraciones": [d for d in ds if d in indice]}
                for q, t, ds in mil]
    salida = {
        "que_es": "los mapas curados tema -> declaracion de Mathlib (docs/*.yaml), "
                  "con el tipo y el modulo de cada declaracion, y los nombres en "
                  "español de los teoremas de 1000.yaml (Wikidata)",
        "mathlib": _mathlib_rev(), "fecha": time.strftime("%Y-%m-%d"),
        "temas": temas, "teoremas": teoremas,
        "declaraciones_fuera_del_indice": fuera,
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    con_es = sum(1 for t in teoremas if t["es"])
    print("temas con declaracion del indice: %d (fuera del indice: %d declaraciones)"
          % (len(temas), fuera))
    print("teoremas de 1000.yaml: %d, con nombre en español: %d" % (len(teoremas), con_es))
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-red", action="store_true")
    raise SystemExit(main(ap.parse_args().sin_red))
