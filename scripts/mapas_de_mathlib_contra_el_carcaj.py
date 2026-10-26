# -*- coding: utf-8 -*-
"""¿Nombran mejor los mapas curados de Mathlib que el carcaj?

LA PREGUNTA (del usuario, 23-10-2026): «quiero pensar que no estamos siendo
redundantes al hacer el carcaj en vez de ocupar el grafo que Mathlib ya tiene».
Mathlib trae en `docs/` cuatro mapas curados tema -> declaracion
—`overview.yaml`, `undergrad.yaml`, `100.yaml`, `1000.yaml`— que la comunidad
mantiene para sus paginas y que un CI comprueba contra la libreria. El carcaj
hace, entre otras cosas, ese mismo trabajo: de la pregunta a los nombres de
Mathlib que se le ofrecen al formalizador (L1). Esto mide ESE uso, y solo ese.

LA VARA es la de L1 (`scripts/recuperacion_contra_proofnet.py`): de los
nombres ofrecidos, cuantos aparecen en la formalizacion de oro (precision) y
de los que hacian falta, cuantos se ofrecieron (cobertura), con la misma
normalizacion `_norm` y el mismo nulo —los nombres mas frecuentes del grafo—.

LOS BRAZOS:
    carcaj        el runtime: `_match_skills_to_query` + `ofrecidos_de`, con
                  `PLAZAS_CON_NOMBRES` plazas
    mapas         los temas de los mapas cuyo titulo esta en la pregunta, con
                  las mismas plazas
    mapas_mismo_volumen
                  los mapas con las plazas que dan, de media, tantos nombres
                  por pregunta como el carcaj: la precision y la cobertura solo
                  se comparan a igual volumen
    carcaj+mapas  la union: lo que seria anadir los mapas al carcaj
    nulo          el de L1

LA REGLA DE LOS MAPAS, fijada antes de medir y sin ajustar despues: un tema
dispara si TODAS las palabras de contenido de su titulo estan en la pregunta,
o todas menos una cuando el titulo tiene tres o mas («Banach fixed-point
theorem» dispara con «fixed point theorem»). Se ordenan por la fraccion del
titulo que aparece, despues por cuantas palabras casan, y entran los
`PLAZAS_CON_NOMBRES` primeros que traen declaracion. Es una busqueda lexica
simple: da una cota INFERIOR de lo que los mapas pueden dar.

LOS BANCOS:
    proofnet_en    los 371 de ProofNet, en ingles
    proofnet_es    100 de ProofNet en español, pasados por el traductor local
                   (data/traductor_local_contra_claude.json), que es lo que
                   ve el sistema con una pregunta en español
    grabaciones    las consultas grabadas cuyo codigo verifica Lean
                   (data/cabecera_de_los_nombres.json), traducidas igual; el
                   oro son los nombres de Mathlib de ese codigo. SOLO las
                   grabadas SIN el vocabulario del grafo en el prompt: con el,
                   el modelo escribia los nombres que el carcaj le daba y el
                   oro saldria a favor del carcaj por construccion

Las cinco consultas que motivaron la pregunta (punto fijo, Lagrange,
espectral, base, chino del resto) se muestran aparte y NO cuentan.

    python -m scripts.mapas_de_mathlib_contra_el_carcaj
"""
import collections
import io
import json
import math
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

SALIDA = dato("mapas_de_mathlib_contra_el_carcaj.json")
MOTIVADORAS = (
    "Demuestra el teorema del punto fijo",
    "Demuestra el teorema de interpolación de Lagrange",
    "Demuestra el teorema espectral del álgebra lineal",
    "Demuestra que todo espacio vectorial tiene una base",
    "Demuestra el teorema chino del resto",
)


def cargar_mapas() -> list:
    """Los temas de `data/mapas_de_mathlib.json`, como los lee el sistema."""
    from nucleo.lean import mapas
    return mapas._temas()


def ofrecidos_por_los_mapas(temas: list, texto: str, plazas: int) -> tuple:
    """(nombres normalizados, titulos que entraron) para una pregunta.

    LA REGLA ES LA DEL SISTEMA (`nucleo.lean.mapas.temas_para`): si medidor y
    sistema tuvieran cada uno la suya, la cifra hablaria del medidor. `temas`
    se conserva en la firma por las llamadas que ya lo pasaban.
    """
    from nucleo.lean import mapas
    from scripts.recuperacion_contra_proofnet import _norm
    out, titulos = set(), []
    for titulo, decls in mapas.temas_para(texto, plazas):
        titulos.append(titulo)
        for d in decls:
            out.add(_norm(d["nombre"]))
            out.add(_norm(d["nombre"].split(".")[0]))
    return out, titulos


def _signo(gana: int, pierde: int) -> float:
    n = gana + pierde
    if not n:
        return 1.0
    k = min(gana, pierde)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def oro_del_codigo(codigo: str) -> set:
    """Los nombres de Mathlib que usa un codigo que Lean acepto."""
    from nucleo.lean import nombres as N
    from scripts.recuperacion_contra_proofnet import _norm
    N._cargar()
    zonas = N._zonas_intocables(codigo)
    out = set()
    for m in N._IDENT_CODIGO.finditer(codigo):
        n = m.group(1)
        if N._dentro(m.start(), zonas) or n in N._PALABRAS_LEAN or n not in N._NOMBRES:
            continue
        out.add(_norm(n))
        out.add(_norm(n.split(".")[0]))
    return out


def bancos() -> dict:
    """{banco: [(id, texto que ve el sistema, oro)]}"""
    from scripts.recuperacion_contra_proofnet import cargar, nombres_de_oro
    from nucleo.grabacion import cargar as grabaciones
    from nucleo.graph.traductor import al_ingles
    pn = cargar()
    formal = {i: f for i, _nl, f in pn}
    out = {"proofnet_en": [(i, nl, nombres_de_oro(f)) for i, nl, f in pn]}
    tr = json.load(io.open(dato("traductor_local_contra_claude.json"), encoding="utf-8"))
    out["proofnet_es"] = [(e["id"], e["local"], nombres_de_oro(formal[e["id"]]))
                          for e in tr["ejemplos"] if e["id"] in formal]
    med = json.load(io.open(dato("cabecera_de_los_nombres.json"), encoding="utf-8"))
    verifican = {d["consulta"] for d in med["detalle"]
                 if d["tratamiento"]["estado"] in ("SUCCESS", "SORRY")}
    vistas, filas = set(), []
    for f in grabaciones():
        q = f["consulta"]
        if q[:80] not in verifican or q in vistas or f.get("config") != "sin-vocabulario":
            continue
        vistas.add(q)
        oro = oro_del_codigo(f["codigo"])
        if oro:
            filas.append((q, al_ingles(q)[0], oro))
    out["grabaciones"] = filas
    return out


def main() -> int:
    from nucleo.core import Nucleo, PLAZAS_CON_NOMBRES
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import huella
    from nucleo.graph.interpretacion import nombres_de_trabajo
    from scripts.recuperacion_contra_proofnet import _norm, ofrecidos_de

    t0 = time.time()
    from nucleo.lean import mapas as _mapas
    temas = cargar_mapas()
    por_mapa = collections.Counter(t["mapa"] for t in _mapas._cargar().get("temas", []))
    print("temas con declaracion: %d %s" % (len(temas), dict(por_mapa)))

    nuc = Nucleo.__new__(Nucleo)
    nuc._graph = SkillCategory()
    Nucleo._load_foundational_skills(nuc)
    g, k = nuc._graph, PLAZAS_CON_NOMBRES
    frec = collections.Counter(p.strip() for s in g.skill_ids
                               for p in re.split(r"[,+]", nombres_de_trabajo(s) or "")
                               if p.strip())
    nulo = ({_norm(p) for p, _ in frec.most_common(3 * k)}
            | {_norm(p.split(".")[0]) for p, _ in frec.most_common(3 * k)})

    def carcaj(texto):
        return ofrecidos_de(nuc, Nucleo._match_skills_to_query(nuc, texto, g), k, texto)

    resultados, comparaciones, muestras, plazas_iguales = {}, {}, {}, {}
    for banco, filas in bancos().items():
        filas = [f for f in filas if f[2]]
        ofr = {"carcaj": [], "mapas": [], "mapas_mismo_volumen": [],
               "carcaj+mapas": [], "nulo": []}
        for _id, texto, _oro in filas:
            c = carcaj(texto)
            m, _t = ofrecidos_por_los_mapas(temas, texto, k)
            ofr["carcaj"].append(c)
            ofr["mapas"].append(m)
            ofr["carcaj+mapas"].append(c | m)
            ofr["nulo"].append(set(nulo))
        # A IGUAL VOLUMEN: las plazas de los mapas que mas se acercan a los
        # nombres por pregunta del carcaj
        vol = sum(len(x) for x in ofr["carcaj"]) / max(1, len(filas))
        mejor = None
        for p in range(1, 9):
            xs = [ofrecidos_por_los_mapas(temas, f[1], p)[0] for f in filas]
            dif = abs(sum(len(x) for x in xs) / max(1, len(filas)) - vol)
            if mejor is None or dif < mejor[0]:
                mejor = (dif, p, xs)
        plazas_iguales[banco] = mejor[1]
        ofr["mapas_mismo_volumen"] = mejor[2]
        oros = [f[2] for f in filas]
        resultados[banco] = {}
        for brazo, xs in ofr.items():
            tp = sum(len(x & o) for x, o in zip(xs, oros))
            fp = sum(len(x - o) for x, o in zip(xs, oros))
            fn = sum(len(o - x) for x, o in zip(xs, oros))
            resultados[banco][brazo] = {
                "precision": round(100.0 * tp / max(1, tp + fp), 2),
                "cobertura": round(100.0 * tp / max(1, tp + fn), 2),
                "ofrece_algo": sum(1 for x in xs if x),
                "con_algun_acierto": sum(1 for x, o in zip(xs, oros) if x & o),
                "nombres_por_pregunta": round(sum(len(x) for x in xs) / max(1, len(xs)), 2),
                "tp": tp, "fp": fp, "fn": fn}
        comparaciones[banco] = {}
        for brazo in ("mapas", "mapas_mismo_volumen", "carcaj+mapas"):
            gana = sum(1 for a, b, o in zip(ofr[brazo], ofr["carcaj"], oros)
                       if len(a & o) > len(b & o))
            pierde = sum(1 for a, b, o in zip(ofr[brazo], ofr["carcaj"], oros)
                         if len(a & o) < len(b & o))
            comparaciones[banco][brazo + "_contra_carcaj"] = {
                "acierta_mas": gana, "acierta_menos": pierde, "p_signos": round(_signo(gana, pierde), 4)}
        muestras[banco] = [
            {"id": f[0], "texto": f[1][:160],
             "carcaj": sorted(ofr["carcaj"][i] & f[2]),
             "mapas": sorted(ofr["mapas"][i] & f[2]),
             "titulos": ofrecidos_por_los_mapas(temas, f[1], k)[1]}
            for i, f in enumerate(filas[:12])]
        print("\n== %s (%d preguntas con oro; mismo volumen con %d plazas)"
              % (banco, len(filas), plazas_iguales[banco]))
        for brazo, r in resultados[banco].items():
            print("   %-20s precision %5.1f %%  cobertura %5.1f %%  ofrece %3d  acierta %3d  "
                  "%.1f nombres" % (brazo, r["precision"], r["cobertura"], r["ofrece_algo"],
                                    r["con_algun_acierto"], r["nombres_por_pregunta"]))
        for nombre, c in comparaciones[banco].items():
            print("   %-26s acierta mas en %d, menos en %d · p = %.4f"
                  % (nombre, c["acierta_mas"], c["acierta_menos"], c["p_signos"]))

    # las que motivaron la pregunta: se ensenan, no se cuentan
    from nucleo.graph.traductor import al_ingles
    motivadoras = []
    for q in MOTIVADORAS:
        texto = al_ingles(q)[0]
        m, titulos = ofrecidos_por_los_mapas(temas, texto, k)
        skills = Nucleo._match_skills_to_query(nuc, texto, g)
        motivadoras.append({"consulta": q, "traduccion": texto,
                            "carcaj_skills": list(skills)[:4],
                            "carcaj_nombres": sorted(carcaj(texto)),
                            "mapas_titulos": titulos, "mapas_nombres": sorted(m)})
        print("\n   «%s» -> %s\n      carcaj: %s\n      mapas:  %s"
              % (q, texto, sorted(carcaj(texto))[:6] or "nada", titulos or "nada"))

    salida = {
        "que_mide": "los nombres de Mathlib que se ofrecen al formalizador: el carcaj "
                    "contra los mapas curados de Mathlib (docs/*.yaml), con la vara de L1",
        "nulo": "los nombres mas frecuentes del grafo (el de L1)",
        "plazas": k, "plazas_de_los_mapas_a_igual_volumen": plazas_iguales,
        "temas": len(temas), "temas_por_mapa": dict(por_mapa),
        "regla_de_los_mapas": "todas las palabras del titulo en la pregunta, o todas "
                              "menos una si tiene tres o mas; por fraccion, aciertos y "
                              "longitud; las primeras con declaracion",
        "fecha": time.strftime("%Y-%m-%d"), "grafo": huella(g),
        "resultados": resultados, "comparaciones": comparaciones,
        "muestras": muestras, "motivadoras_no_cuentan": motivadoras,
        "segundos": round(time.time() - t0),
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
