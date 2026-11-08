# -*- coding: utf-8 -*-
"""El piloto del esqueleto (06-11-2026): ¿pedir los pasos de la prueba cierra más que permitir `sorry`?

LA PREGUNTA
-----------
Al comparar el sistema con la revisión de arquitecturas LLM–Lean, la idea que
se podía adaptar sin entrenar era la de DeepSeek-Prover V2. El modelo grande
escribe el esqueleto de la prueba en pasos, otro más pequeño cierra cada paso, y
después se compone. Aquí el modelo grande es Haiku y el pequeño, la cascada.

El dato que lo motiva: en 182 de los 191 SORRY de la campaña del 29-10 la
prueba ENTERA era `sorry`. El prompt dice «If you do not know the full proof,
use `sorry` as a placeholder», y el modelo no intentaba ni un paso.

LOS CASOS
---------
40 de las 179 consultas «Demuestra…» de esa campaña cuya prueba quedó entera
en `sorry`, elegidas con la semilla 20261106 (`--muestra`).

LAS RAMAS
---------
Las tres corren con scripts/campana_de_grabacion.py, sobre las mismas 40
consultas:

    completo                    el prompt de hoy, corrido otra vez: el control
                                no es «lo que haya» del 29-10
    esqueleto                   la frase del `sorry` cambiada por ESQUELETO
    esqueleto-sin-vocabulario   lo mismo, sin los nombres del carcaj

LA MEDIDA
---------
Verificado: Lean da SUCCESS, o la cascada cierra todos los `sorry` y Lean
compila la prueba compuesta en modo estricto. Fiel: lo que dice el juez
calibrado (nucleo/fidelidad.py).

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
- El esqueleto entra si da «verificado y fiel» en más casos que el control,
  con el McNemar exacto de los discordantes a la vista. Con 40 casos solo se
  verá un efecto grande, y así se dirá.
- El carcaj aporta al esqueleto si `esqueleto` gana a
  `esqueleto-sin-vocabulario` con la misma vara.

COSTE
-----
Unas 0,34 $ las tres ramas: 0,0028 $ por consulta, medido el 29-10. Más el
juez sobre lo que verifique. Hay tope duro en la campaña y aquí.

    python -m scripts.piloto_esqueleto --muestra
    python -m scripts.campana_de_grabacion --banco data/banco_piloto_esqueleto_2026-11-06.json \
        --casos 40 --configs completo,esqueleto,esqueleto-sin-vocabulario \
        --salida data/piloto_esqueleto_2026-11-06.json --tope 0.40 --ejecutar
    python -m scripts.piloto_esqueleto --juzgar --ejecutar --tope 0.06
    python -m scripts.piloto_esqueleto --informe
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import random
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

CAMPANA = {s: os.path.join(RAIZ, "data", "campana_banco_curado_%s_2026-10-29.json" % s)
           for s in ("a", "b")}
BANCO = os.path.join(RAIZ, "data", "banco_piloto_esqueleto_2026-11-06.json")
SALIDA = os.path.join(RAIZ, "data", "piloto_esqueleto_2026-11-06.json")
JUEZ = os.path.join(RAIZ, "data", "piloto_esqueleto_juez_2026-11-06.json")
INFORME = os.path.join(RAIZ, "data", "piloto_esqueleto_informe_2026-11-06.json")
LIBRO = os.path.join(RAIZ, "data", "uso_llm.json")
SEMILLA, N = 20261106, 40
RAMAS = ("completo", "esqueleto", "esqueleto-sin-vocabulario")

_ENTERA = re.compile(r":=\s*(?:by\s*)?sorry\s*$")
_ENUNCIA = re.compile(r"\benunci|\bformaliza|\bstate\b")
_DEMUESTRA = re.compile(r"demuestr|prueb|muestr|prove|show")


def muestra() -> int:
    """Las 179 de la campaña del 29-10, y 40 de ellas con la semilla."""
    pobl = []
    for s, p in CAMPANA.items():
        for f in json.load(io.open(p, encoding="utf-8"))["filas"]:
            cod = (f.get("codigo") or "").strip()
            q = f["consulta"].lower()
            if (str(f.get("veredicto", "")).endswith("SORRY") and cod and _ENTERA.search(cod)
                    and not _ENUNCIA.search(q) and _DEMUESTRA.search(q)):
                pobl.append({"id": "%s:%s" % (s, f["id"]), "es": f["consulta"]})
    pobl.sort(key=lambda c: c["id"])
    elegidas = random.Random(SEMILLA).sample(pobl, N)
    json.dump({"consultas": elegidas, "poblacion": len(pobl), "semilla": SEMILLA,
               "origen": "campana_banco_curado_{a,b}_2026-10-29: SORRY con la prueba "
                         "entera en sorry y la consulta pide demostrar"},
              io.open(BANCO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("población: %d · muestra: %d -> %s" % (len(pobl), len(elegidas), BANCO))
    return 0 if len(pobl) == 179 else 1


def final(fila: dict):
    """(verificado, código que se juzga)."""
    if fila.get("error"):
        return False, None
    if str(fila.get("veredicto", "")).endswith("SUCCESS"):
        return True, fila.get("codigo") or None
    if fila.get("compuesta"):
        return True, fila["compuesta"]
    return False, None


def filas() -> list:
    return json.load(io.open(SALIDA, encoding="utf-8"))["filas"]


def gastado() -> float:
    d = json.load(io.open(LIBRO, encoding="utf-8"))
    return float(sum(v.get("dolares", 0.0) for v in d.get("por_modelo", {}).values()))


async def juzgar(ejecutar: bool, tope: float) -> int:
    from nucleo import fidelidad
    previo = json.load(io.open(JUEZ, encoding="utf-8")) if os.path.exists(JUEZ) else {}
    pend = []
    for f in filas():
        ok, cod = final(f)
        k = "%s|%s" % (f["config"], f["id"])
        if ok and cod and k not in previo:
            pend.append((k, f["consulta"], cod))
    print("por juzgar: %d (ya juzgados: %d)" % (len(pend), len(previo)))
    if not ejecutar or not pend:
        return 0
    from scripts.campana_de_grabacion import _cargar_clave
    if not _cargar_clave():
        print("sin clave de API")
        return 1
    llm = fidelidad.cliente(api_key=os.environ["ANTHROPIC_API_KEY"])
    g0 = gastado()
    for k, q, cod in pend:
        if gastado() - g0 + 0.004 > tope:
            print("TOPE de %.2f $: se para (%.4f $ gastados)" % (tope, gastado() - g0))
            break
        fiel, motivo = await fidelidad.juzgar(llm, q, cod)
        previo[k] = {"fiel": fiel, "motivo": motivo}
        json.dump(previo, io.open(JUEZ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  %-40s %s" % (k[:40], {True: "fiel", False: "INFIEL", None: "sin dictamen"}[fiel]))
    print("gasto del juez: %.4f $" % (gastado() - g0))
    return 0


def mcnemar(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def informe() -> int:
    juez = json.load(io.open(JUEZ, encoding="utf-8")) if os.path.exists(JUEZ) else {}
    por = {r: {} for r in RAMAS}
    for f in filas():
        if f["config"] in por:
            por[f["config"]][f["id"]] = f
    res = {}
    for r in RAMAS:
        ver, vf, entera, haves = set(), set(), 0, []
        for i, f in por[r].items():
            ok, cod = final(f)
            if ok:
                ver.add(i)
                if (juez.get("%s|%s" % (r, i)) or {}).get("fiel") is True:
                    vf.add(i)
            c = (f.get("codigo") or "").strip()
            entera += bool(c and _ENTERA.search(c))
            haves.append(len(re.findall(r"\bhave\b", c)))
        res[r] = {"n": len(por[r]), "verificado": len(ver), "verificado_y_fiel": len(vf),
                  "prueba_entera_sorry": entera,
                  "have_por_codigo": round(sum(haves) / max(1, len(haves)), 2),
                  "_ver": ver, "_vf": vf}
    comp = {}
    for a, b in (("esqueleto", "completo"), ("esqueleto", "esqueleto-sin-vocabulario")):
        comunes = set(por[a]) & set(por[b])
        sa, sb = res[a]["_vf"] & comunes, res[b]["_vf"] & comunes
        comp["%s contra %s" % (a, b)] = {"n": len(comunes), "solo_%s" % a: len(sa - sb),
                                          "solo_%s" % b: len(sb - sa),
                                          "p": round(mcnemar(len(sa - sb), len(sb - sa)), 4)}
    for r in RAMAS:
        res[r].pop("_ver"), res[r].pop("_vf")
    out = {"ramas": res, "comparaciones": comp,
           "sin_dictamen": sum(1 for v in juez.values() if v.get("fiel") is None)}
    json.dump(out, io.open(INFORME, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--muestra", action="store_true")
    ap.add_argument("--juzgar", action="store_true")
    ap.add_argument("--ejecutar", action="store_true", help="gastar de verdad (el juez)")
    ap.add_argument("--tope", type=float, default=0.06)
    ap.add_argument("--informe", action="store_true")
    a = ap.parse_args()
    if a.muestra:
        return muestra()
    if a.juzgar:
        return asyncio.run(juzgar(a.ejecutar, a.tope))
    if a.informe:
        return informe()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
