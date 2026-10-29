# -*- coding: utf-8 -*-
"""Completo contra el modelo solo, medidos igual: la comparación simétrica.

POR QUÉ (27-10-2026). La revisión a fondo de R encontró que las dos ramas no se
medían igual:
- el sistema se juzgaba con su cabecera estrecha y el suelo, tal cual, con
  Mathlib entera;
- un fichero sin teorema contaba como verificado: el verificador lo acepta;
- el suelo pensaba con 2048 tokens y el sistema con 4096, y el tope le cortó
  34 de 123 respuestas (se repitieron: `linea_base_llm --repetir-cortadas`);
- y nadie miraba si lo verificado era lo que se preguntó.

CÓMO. Las dos ramas, por el mismo camino:
1. el código final de cada una, compilado con `ramas_con_mathlib_entera`
   (`import Mathlib`, `relaxedAutoImplicit false`, un `#print axioms` por
   teorema): SUCCESS exige un teorema con nombre que elabore sin `sorryAx`;
2. sin más axiomas que los tres de Lean (`auditoria_de_axiomas.ESTANDAR`);
3. fiel a la consulta, a juicio del juez de `fidelidad_del_banco`, que no ve
   el veredicto de Lean ni la rama.
Pareado por consulta (McNemar exacto), con la diferencia y su intervalo, en
todo el banco y por grupos: ProofNet y los casos de la campaña.

Lo compilado se guarda por la huella del código, y lo juzgado por la de la
consulta y el código: al volver a correrlo solo se compila y se juzga lo nuevo.

    python -m scripts.comparacion_simetrica              # sin API: dice qué falta juzgar
    python -m scripts.comparacion_simetrica --ejecutar   # juzga lo que falte (céntimos)
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import hashlib
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402
from scripts import analisis_del_banco as AB                       # noqa: E402
from scripts import ramas_con_mathlib_entera as R                  # noqa: E402
from scripts.auditoria_de_axiomas import ESTANDAR                  # noqa: E402

CAMPANA = dato("campana_banco_a_2026-10-27.json")
SUELO = dato("linea_base_banco_a_sin_cortar_2026-10-27.json")
#: Lo ya juzgado, para no pagarlo dos veces: `fidelidad_del_banco` (lo que el
#: sistema verificó y el suelo tal cual) y, aparte el mismo día, lo que de
#: completo solo verifica con Mathlib entera. Cada una dice qué campaña y qué
#: suelo juzgó.
SEMILLAS = (dato("fidelidad_del_banco_2026-10-27.json"),
            dato("fidelidad_tal_cual_2026-10-27.json"))
COMPILADOS = dato("compilados_con_mathlib_entera.json")
#: Y lo juzgado por esta comparación, de cualquier campaña (huella de consulta
#: y código -> juicio): A, B y R+B comparten juez sin pagarlo dos veces.
JUICIOS = dato("juicios_de_fidelidad.json")
SALIDA = dato("comparacion_simetrica_banco_a_2026-10-27.json")
RAMAS = ("completo", "modelo-solo")
TOPE = 0.05


def huella(*partes: str) -> str:
    return hashlib.sha1("\x00".join(partes).encode("utf-8")).hexdigest()[:16]


def _varias(rutas) -> list:
    """Una ruta o varias: R y B juntos son dos campañas y dos suelos."""
    return [rutas] if isinstance(rutas, (str, os.PathLike)) else list(rutas)


def codigos(campana=CAMPANA, suelo=SUELO) -> dict:
    """(rama, id) -> el código final de cada rama; una fila con error no tiene."""
    out = {}
    for ruta in _varias(campana):
        for f in json.load(io.open(ruta, encoding="utf-8"))["filas"]:
            if f.get("config") == "completo":
                out[("completo", f["id"])] = "" if f.get("error") else (f.get("codigo") or "")
    for ruta in _varias(suelo):
        for f in json.load(io.open(ruta, encoding="utf-8"))["filas"]:
            out[("modelo-solo", f["id"])] = "" if f.get("error") else (f.get("codigo") or "")
    return out


def grafo_de(campana) -> dict:
    """El grafo de las campañas, que tiene que ser uno: el suelo no lo usa."""
    grafos = [json.load(io.open(r, encoding="utf-8")).get("grafo") for r in _varias(campana)]
    if any(g != grafos[0] for g in grafos):
        raise SystemExit("las campañas son de grafos distintos: %s" % grafos)
    return grafos[0]


def compilar(cods: dict, ruta=COMPILADOS) -> dict:
    """huella del código -> {estado, axiomas}; solo se compila lo que no esté.
    Cada rama en su fichero, como en el censo."""
    hechos = json.load(io.open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    for rama in RAMAS:
        faltan = sorted({c for (r, _i), c in cods.items()
                         if r == rama and c and huella(c) not in hechos})
        if not faltan:
            continue
        t0 = time.time()
        for c, v in zip(faltan, R.con_mathlib_entera(faltan)):
            hechos[huella(c)] = {"estado": v["estado"], "axiomas": v["axiomas"]}
        json.dump(hechos, io.open(ruta, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
        print("  %s: %d compiladas con Mathlib entera (%.0f s)" % (rama, len(faltan), time.time() - t0))
    return hechos


def sembrar(consultas: dict, semillas=SEMILLAS) -> dict:
    """huella de consulta y código -> juicio, de lo que ya se juzgó."""
    juicios = {}
    for ruta in semillas:
        if not os.path.exists(ruta):
            continue
        d = json.load(io.open(ruta, encoding="utf-8"))
        juzgados = codigos(d["campana"], d["suelo"])
        for j in d["juicios"]:
            if j.get("fiel") is None:
                continue
            c = juzgados.get((j["rama"], j["id"]))
            if c:
                juicios[huella(consultas[j["id"]], c)] = {
                    "rama": j["rama"], "id": j["id"], "fiel": j["fiel"], "motivo": j["motivo"]}
    return juicios


def verificada(v) -> bool:
    """Compila con un teorema con nombre y sin más axiomas que los tres."""
    return bool(v) and v["estado"] == "SUCCESS" and not set(v["axiomas"]) - ESTANDAR


def lectura(v, juicio) -> str:
    """El veredicto simétrico: SUCCESS solo si está verificada y es fiel; si
    no, por qué no."""
    if not v:
        return "SIN CÓDIGO"
    if v["estado"] != "SUCCESS":
        return v["estado"]
    if not verificada(v):
        return "OTROS AXIOMAS"
    if juicio is None:
        return "SIN JUZGAR"
    return "SUCCESS" if juicio["fiel"] else "INFIEL"


def comparar(ids: list, v: dict) -> dict:
    """Por rama y pareado, en todo el banco y por grupos."""
    grupos = {"todas": ids,
              "ProofNet": [i for i in ids if not i.startswith("caso-")],
              "campana": [i for i in ids if i.startswith("caso-")]}
    out = {}
    for g, sub in grupos.items():
        ok = {r: sum(AB.exito(v[i][r]) for i in sub) for r in RAMAS}
        par = AB.parear(sub, v, "completo", "modelo-solo")
        out[g] = {"n": len(sub), **{r: {"verifica": ok[r], "ic95": AB.wilson(ok[r], len(sub))}
                                     for r in RAMAS}, **par}
    return out


def guardados(ruta=JUICIOS) -> dict:
    return json.load(io.open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}


def analizar(campana=CAMPANA, suelo=SUELO, ejecutar=False, salida=SALIDA,
             sin_fidelidad=False, tope=TOPE, ruta_juicios=JUICIOS) -> dict:
    """`sin_fidelidad`: verificado con teorema y los tres axiomas, sin el juez;
    la lectura que hay mientras lo verificado está por juzgar."""
    from scripts.banco_de_la_transicion import ROTAS, leer
    consultas = {c["id"]: c["es"] for c in leer()}
    cods = codigos(campana, suelo)
    ids = [i for i in consultas if ("completo", i) in cods and ("modelo-solo", i) in cods
           and i not in ROTAS]
    hechos = compilar(cods)
    previo = json.load(io.open(salida, encoding="utf-8")) if os.path.exists(salida) else {}
    juicios = {**sembrar(consultas), **guardados(ruta_juicios), **previo.get("juicios", {})}
    def pendientes():
        return [(r, i, cods[(r, i)]) for i in ids for r in RAMAS
                if verificada(hechos.get(huella(cods[(r, i)])))
                and huella(consultas[i], cods[(r, i)]) not in juicios]
    gasto = 0.0
    if pendientes() and ejecutar:
        from scripts import fidelidad_del_banco as F
        nuevos, gasto = asyncio.run(F.juzgar(pendientes(), consultas, tope=tope))
        por_clave = {(j["rama"], j["id"]): j for j in nuevos if j["fiel"] is not None}
        for r, i, c in pendientes():
            if (r, i) in por_clave:
                juicios[huella(consultas[i], c)] = por_clave[(r, i)]
        # al almacén común, con lo que otra comparación haya guardado entretanto
        json.dump({**guardados(ruta_juicios), **juicios},
                  io.open(ruta_juicios, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    v = {i: {r: lectura(hechos.get(huella(cods[(r, i)])),
                        {"fiel": True} if sin_fidelidad
                        else juicios.get(huella(consultas[i], cods[(r, i)])))
             for r in RAMAS} for i in ids}
    return {"que_mide": "completo frente al modelo solo, las dos ramas compiladas tal cual con "
                        "Mathlib entera, con un teorema, los tres axiomas de Lean" +
                        ("" if sin_fidelidad else
                         " y fieles a la consulta a juicio de un modelo"),
            "sin_fidelidad": sin_fidelidad,
            "fecha": time.strftime("%Y-%m-%d"),
            "campana": [str(r) for r in _varias(campana)],
            "suelo": [str(r) for r in _varias(suelo)],
            "grafo": grafo_de(campana),
            "por_juzgar": [[r, i] for r, i, _c in pendientes()],
            "gasto": round(previo.get("gasto", 0.0) + gasto, 4),
            "comparacion": comparar(ids, v),
            "lecturas": {r: dict(collections.Counter(v[i][r] for i in ids).most_common())
                         for r in RAMAS},
            "detalle": v, "juicios": juicios}


def informe(s: dict) -> None:
    print("=== LA COMPARACIÓN SIMÉTRICA ===")
    print("  %s\n  frente a %s" % (" + ".join(s["campana"]), " + ".join(s["suelo"])))
    for r in RAMAS:
        print("  %-12s %s" % (r, s["lecturas"][r]))
    for g, c in s["comparacion"].items():
        print("  %-9s n=%3d · completo %3d · modelo solo %3d · %+.1f puntos [%+.1f, %+.1f]"
              " · rescata %d, rompe %d · p=%.4f"
              % (g, c["n"], c["completo"]["verifica"], c["modelo-solo"]["verifica"],
                 c["diferencia_en_puntos"], c["ic95_en_puntos"][0], c["ic95_en_puntos"][1],
                 c["rescata"], c["rompe"], c["p_mcnemar"]))
    if s["por_juzgar"]:
        print("  FALTAN POR JUZGAR %d (cuentan como no verificadas): --ejecutar"
              % len(s["por_juzgar"]))


def main(ejecutar=False, campana=CAMPANA, suelo=SUELO, salida=SALIDA,
         sin_fidelidad=False, tope=TOPE) -> int:
    if ejecutar:
        from scripts.banco_fidelidad import _cargar_clave
        if not _cargar_clave():
            print("  No hay ANTHROPIC_API_KEY ni .env.")
            return 1
    s = analizar(campana, suelo, ejecutar and not sin_fidelidad, salida, sin_fidelidad, tope)
    informe(s)
    json.dump(s, io.open(salida, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("-> %s" % salida)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true", help="juzgar lo que falte (gasta API)")
    ap.add_argument("--campana", nargs="+", default=[str(CAMPANA)],
                    help="una campaña o varias (R y B: RB)")
    ap.add_argument("--suelo", nargs="+", default=[str(SUELO)],
                    help="el suelo de cada una")
    ap.add_argument("--salida", default=str(SALIDA))
    ap.add_argument("--sin-fidelidad", action="store_true",
                    help="sin el juez: verificado con teorema y los tres axiomas (sin API)")
    ap.add_argument("--tope", type=float, default=TOPE,
                    help="tope duro del juez, en dólares (def. %.2f)" % TOPE)
    a = ap.parse_args()
    raise SystemExit(main(a.ejecutar, a.campana, a.suelo, a.salida, a.sin_fidelidad, a.tope))
