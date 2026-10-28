# -*- coding: utf-8 -*-
"""¿Lo que el sistema da por verificado es lo que se preguntó? La fidelidad, en el banco.

POR QUÉ (27-10-2026). Lean certifica el enunciado formal, no que diga lo mismo
que la consulta. El banco de fidelidad (`banco_fidelidad.py`) nació de eso —el
sistema llegó a responder VERIFICADO a tautologías que nadie había preguntado—,
pero solo se corrió con 8 casos fáciles. Y en el banco de la transición la
ventaja del sistema sobre el modelo solo (+13 puntos en R) no vale nada si
viene de enunciados más fáciles que los pedidos: hay que juzgar las dos ramas.

CÓMO. El mismo juez de `banco_fidelidad` (ve la consulta y el código, NUNCA el
veredicto de Lean), sobre todo lo verificado de cada rama: completo y el suelo
tal cual. Las pruebas van barajadas, sin decir de qué rama vienen. Cuenta
«verificado Y fiel» por rama y las parea por consulta.

EL JUEZ ES UN MODELO, y de la misma familia que el que formaliza. Por eso sale
también una muestra para que la revise a mano el usuario, sin el dictamen del
juez delante: con ella se sabe cuánto fiarse del juez.

    python -m scripts.fidelidad_del_banco             # en seco: cuántas y cuánto
    python -m scripts.fidelidad_del_banco --ejecutar  # gasta API (~$0,02)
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
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402

MODELO = "claude-haiku-5-5"
CAMPANA = dato("campana_banco_a_2026-10-27.json")
SUELO = dato("linea_base_banco_a_2026-10-26.json")
SALIDA = dato("fidelidad_del_banco_2026-10-27.json")
MUESTRA = dato("fidelidad_muestra_para_revisar_2026-10-27.md")
SEMILLA = 20261027
TOPE = 0.10
EN_LA_MUESTRA = 20


def verificadas(campana=CAMPANA, suelo=SUELO) -> list:
    """(rama, id, código) de todo lo verificado: completo por el sistema, el
    suelo compilado tal cual con Mathlib entera."""
    filas = []
    for f in json.load(io.open(campana, encoding="utf-8"))["filas"]:
        if f.get("config") == "completo" and not f.get("error") \
                and str(f.get("veredicto")).endswith("SUCCESS"):
            filas.append(("completo", f["id"], f.get("codigo") or ""))
    for f in json.load(io.open(suelo, encoding="utf-8"))["filas"]:
        if not f.get("error") and str(f.get("veredicto_tal_cual")).endswith("SUCCESS"):
            filas.append(("modelo-solo", f["id"], f.get("codigo") or ""))
    return filas


def enunciado(codigo: str) -> str:
    """El enunciado del primer teorema, sin la prueba: lo que se revisa a mano."""
    m = re.search(r"\b(theorem|lemma)\b(.*?):=", codigo or "", re.S)
    return " ".join((m.group(1) + m.group(2)).split()) if m else (codigo or "")[:400]


def parear(juicios: list, ids: list) -> dict:
    """Verificado y fiel, por rama y pareado por consulta."""
    from scripts.ramas_con_mathlib_entera import mcnemar
    bien = {r: {j["id"] for j in juicios if j["rama"] == r and j["fiel"]}
            for r in ("completo", "modelo-solo")}
    rescata = len([i for i in ids if i in bien["completo"] and i not in bien["modelo-solo"]])
    rompe = len([i for i in ids if i in bien["modelo-solo"] and i not in bien["completo"]])
    por_rama = {}
    for r in ("completo", "modelo-solo"):
        js = [j for j in juicios if j["rama"] == r]
        por_rama[r] = {"verificadas": len(js),
                       "fieles": sum(1 for j in js if j["fiel"] is True),
                       "infieles": sum(1 for j in js if j["fiel"] is False),
                       "sin_dictamen": sum(1 for j in js if j["fiel"] is None)}
    return {"por_rama": por_rama, "verificado_y_fiel": {r: len(b) for r, b in bien.items()},
            "completo_frente_al_suelo": {"rescata": rescata, "rompe": rompe,
                                         "p_mcnemar": mcnemar(rescata, rompe)}}


def muestra(juicios: list, codigos: dict, consultas: dict, n=EN_LA_MUESTRA) -> list:
    """Lo que revisa el usuario: de lo verificado por completo, todas las que el
    juez dio por infieles y, hasta n, fieles al azar. Sin el dictamen."""
    js = [j for j in juicios if j["rama"] == "completo" and j["fiel"] is not None]
    infieles = [j for j in js if not j["fiel"]]
    fieles = [j for j in js if j["fiel"]]
    rng = random.Random(SEMILLA)
    elegidas = infieles[:n] + rng.sample(fieles, max(0, min(len(fieles), n - len(infieles))))
    rng.shuffle(elegidas)
    return [{"n": k, "id": j["id"], "consulta": consultas[j["id"]],
             "enunciado": enunciado(codigos[("completo", j["id"])]), "juez": j["fiel"]}
            for k, j in enumerate(elegidas, 1)]


def escribir_muestra(filas: list, ruta=MUESTRA) -> None:
    lineas = ["# Fidelidad: revisión a mano (27-10-2026)", "",
              "Para cada consulta, ¿el enunciado de Lean dice **lo mismo** que la consulta?",
              "Marca **F** (fiel) o **I** (infiel; una frase de por qué ayuda) en la línea",
              "«Tu juicio». El dictamen del juez no está aquí a propósito.", ""]
    for f in filas:
        lineas += ["## %d · `%s`" % (f["n"], f["id"]), "",
                   "**Consulta:** %s" % f["consulta"], "",
                   "```lean", f["enunciado"], "```", "", "Tu juicio: ", ""]
    io.open(ruta, "w", encoding="utf-8").write("\n".join(lineas))


async def juzgar(filas: list, consultas: dict, modelo=MODELO, tope=TOPE) -> tuple:
    from nucleo.llm.client import LLMClient, LLMConfig
    from nucleo.llm.contador import Contador
    from scripts import banco_fidelidad as F
    # 2048 y no 512: con el pensamiento adaptativo, los tokens de pensar cuentan
    # contra el tope, y con 512 el juez se quedó sin dictamen en 8 de 84
    # (27-10-2026): pensaba y no llegaba a escribir el JSON.
    llm = LLMClient(LLMConfig(model=modelo, temperature=0.0, effort="low", max_tokens=2048))
    antes = Contador.total()
    orden = list(filas)
    random.Random(SEMILLA).shuffle(orden)        # el juez no sabe de qué rama viene
    juicios = []
    for k, (rama, i, codigo) in enumerate(orden, 1):
        if Contador.total() - antes > tope:
            print("  TOPE DE $%.2f: se para en %d de %d" % (tope, k - 1, len(orden)))
            break
        try:
            fiel, motivo = await F._juzgar(llm, consultas[i], codigo)
        except Exception as e:                                 # noqa: BLE001
            if "credit balance" in str(e):
                print("  SIN SALDO en %d de %d" % (k, len(orden)))
                break
            fiel, motivo = None, "fallo del juez: %s" % type(e).__name__
        juicios.append({"rama": rama, "id": i, "fiel": fiel, "motivo": motivo})
    return juicios, Contador.total() - antes


def rejuzgar() -> int:
    """Vuelve a juzgar solo lo que se quedó sin dictamen y rehace las cuentas."""
    from scripts.banco_de_la_transicion import leer
    from scripts.banco_fidelidad import _cargar_clave
    if not _cargar_clave():
        print("  No hay ANTHROPIC_API_KEY ni .env.")
        return 1
    d = json.load(io.open(SALIDA, encoding="utf-8"))
    consultas = {c["id"]: c["es"] for c in leer()}
    codigos = {(r, i): c for r, i, c in verificadas()}
    pendientes = [(j["rama"], j["id"], codigos[(j["rama"], j["id"])])
                  for j in d["juicios"] if j["fiel"] is None]
    nuevos, gasto = asyncio.run(juzgar(pendientes, consultas))
    por_clave = {(j["rama"], j["id"]): j for j in nuevos}
    d["juicios"] = [por_clave.get((j["rama"], j["id"]), j) for j in d["juicios"]]
    d.update(parear(d["juicios"], list(consultas)))
    d["gasto"] = round(d.get("gasto", 0) + gasto, 4)
    json.dump(d, io.open(SALIDA, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("  rejuzgadas %d · siguen sin dictamen %d · gasto $%.4f"
          % (len(nuevos), sum(1 for j in nuevos if j["fiel"] is None), gasto))
    return 0


_SECCION = re.compile(r"(?m)^## (\d+) · `([^`]+)`")
_JUICIO = re.compile(r"(?m)^Tu juicio:[ \t]*([FfIi])?(.*)$")


def leer_revision(ruta=MUESTRA) -> dict:
    """n -> (id, True si fiel, False si infiel, None si sin marcar, nota)."""
    texto = io.open(ruta, encoding="utf-8").read()
    secciones = list(_SECCION.finditer(texto))
    out = {}
    for k, s in enumerate(secciones):
        fin = secciones[k + 1].start() if k + 1 < len(secciones) else len(texto)
        j = _JUICIO.search(texto, s.end(), fin)
        letra = (j.group(1) or "").upper() if j else ""
        out[int(s.group(1))] = (s.group(2), {"F": True, "I": False}.get(letra),
                                (j.group(2) if j else "").strip(" .,;:-—"))
    return out


def cotejar(ruta_muestra=MUESTRA, salida=SALIDA) -> dict:
    """La revisión a mano del usuario frente al juez, sobre la misma muestra."""
    juez = {m["n"]: m for m in json.load(io.open(salida, encoding="utf-8"))["muestra_para_revisar"]}
    rev = leer_revision(ruta_muestra)
    marcadas = {n: r for n, r in rev.items() if r[1] is not None}
    acuerdo = [n for n, r in marcadas.items() if r[1] == juez[n]["juez"]]
    return {"marcadas": len(marcadas), "de": len(rev), "de_acuerdo": len(acuerdo),
            "desacuerdos": [{"n": n, "id": r[0], "usuario": r[1], "juez": juez[n]["juez"],
                             "nota": r[2]} for n, r in sorted(marcadas.items())
                            if r[1] != juez[n]["juez"]]}


def main(ejecutar: bool) -> int:
    from scripts.banco_de_la_transicion import leer
    consultas = {c["id"]: c["es"] for c in leer()}
    filas = verificadas()
    print("=== LA FIDELIDAD DE LO VERIFICADO, EN EL BANCO ===")
    print("  completo %d · modelo solo tal cual %d · juez %s · tope $%.2f"
          % (sum(1 for f in filas if f[0] == "completo"),
             sum(1 for f in filas if f[0] == "modelo-solo"), MODELO, TOPE))
    if not ejecutar:
        print("  EN SECO. Para juzgar (~$0,02): --ejecutar")
        return 0
    from scripts.banco_fidelidad import _cargar_clave
    if not _cargar_clave():
        print("  No hay ANTHROPIC_API_KEY ni .env.")
        return 1
    juicios, gasto = asyncio.run(juzgar(filas, consultas))
    ids = [c for c in consultas]
    s = parear(juicios, ids)
    codigos = {(r, i): c for r, i, c in filas}
    revisar = muestra(juicios, codigos, consultas)
    escribir_muestra(revisar)
    json.dump({"que_mide": "si lo verificado formaliza la consulta, a juicio de un modelo "
                           "que no ve el veredicto de Lean ni la rama",
               "fecha": time.strftime("%Y-%m-%d"), "juez": MODELO, "gasto": round(gasto, 4),
               "campana": str(CAMPANA), "suelo": str(SUELO), **s,
               "muestra_para_revisar": [{k: f[k] for k in ("n", "id", "juez")} for f in revisar],
               "juicios": juicios},
              io.open(SALIDA, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for r, d in s["por_rama"].items():
        print("  %-12s verificadas %3d · fieles %3d · infieles %2d · sin dictamen %d"
              % (r, d["verificadas"], d["fieles"], d["infieles"], d["sin_dictamen"]))
    c = s["completo_frente_al_suelo"]
    print("  verificado Y fiel: completo %d · modelo solo %d · rescata %d · rompe %d · p=%.4f"
          % (s["verificado_y_fiel"]["completo"], s["verificado_y_fiel"]["modelo-solo"],
             c["rescata"], c["rompe"], c["p_mcnemar"]))
    print("  gasto $%.4f -> %s\n  la muestra para revisar a mano -> %s" % (gasto, SALIDA, MUESTRA))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true", help="gastar de verdad")
    ap.add_argument("--rejuzgar", action="store_true",
                    help="solo lo que se quedó sin dictamen (gasta API)")
    ap.add_argument("--cotejar", action="store_true",
                    help="la revisión a mano de la muestra frente al juez (sin API)")
    a = ap.parse_args()
    if a.cotejar:
        c = cotejar()
        print("  marcadas %d de %d · de acuerdo con el juez %d" % (c["marcadas"], c["de"],
                                                                  c["de_acuerdo"]))
        for d in c["desacuerdos"]:
            print("  #%d %s · tú %s · el juez %s · %s"
                  % (d["n"], d["id"], "F" if d["usuario"] else "I",
                     "F" if d["juez"] else "I", d["nota"]))
        raise SystemExit(0)
    raise SystemExit(rejuzgar() if a.rejuzgar else main(a.ejecutar))
