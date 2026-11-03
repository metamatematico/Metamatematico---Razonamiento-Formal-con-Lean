# -*- coding: utf-8 -*-
"""Piloto de «enunciado primero» (01-11-2026). Aprobado por el usuario: ~$0,05.

B · El sistema, con la capacidad encendida A MANO, sobre las 7 consultas cuyo
    verificado era infiel sin aviso en la campaña del 29-10. Sin la traducción
    a prosa, que no toca ni el código ni el veredicto.
F · Los códigos finales de B, compilados con Mathlib entera como en la
    comparación simétrica, y el juez.
A · Solo el juez, sobre las primeras formalizaciones GRABADAS el 29-10:
    ¿marca las de los 7, y cuántas de 20 fieles marcaría por error?

No hace falta una rama apagada: el juez del primer paso dice qué habría pasado
sin la capacidad. Si da por infiel la primera formalización, seguir con ella
solo podía acabar en un infiel o en un fallo.

Tope duro de $0,05, con reserva antes de cada paso. Gasta API: sin
`--ejecutar` no hace nada. Escribe data/piloto_enunciado_primero_2026-11-01.json.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import random
import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)
sys.stdout.reconfigure(encoding="utf-8")

SALIDA = RAIZ / "data" / "piloto_enunciado_primero_2026-11-01.json"
GRABACIONES = RAIZ / "data" / "grabaciones" / "formalizaciones_piloto_enunciado_primero.jsonl"
TOPE = 0.05
#: El máximo por fila del 29-10 fue $0,0081, con la traducción; aquí se suman
#: el juez y una reformulación.
RESERVA_CONSULTA = 0.010
RESERVA_JUICIO = 0.001
MODELO = "claude-haiku-5-5"
GRAFO = "10e5efafaddfd4f4"
SEMILLA = 20261101
N_CONTROLES = 20
MARCA = re.compile(r"REFUTATION\s*:|REFUTACI[OÓ]N\s*:", re.I)
FIRMA = re.compile(r"(?ms)^\s*(?:theorem|lemma|example)\b.*?:=")

E = {"tope": TOPE, "modelo": MODELO, "grafo": GRAFO, "B": [], "A": [], "gastado": 0.0}


def guardar(gastado):
    E["gastado"] = round(gastado(), 5)
    tmp = str(SALIDA) + ".tmp"
    with io.open(tmp, "w", encoding="utf-8") as fh:
        json.dump(E, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, SALIDA)


def firma(codigo):
    from nucleo.lean.client import _sin_comentarios
    m = FIRMA.search(_sin_comentarios(codigo or ""))
    return " ".join(m.group(0).split()) if m else ""


def datos():
    from scripts.analisis_del_banco import enunciado
    from scripts.comparacion_simetrica import huella
    J = json.load(io.open("data/juicios_de_fidelidad.json", encoding="utf-8"))
    censo = {f["id"]: f for f in json.load(io.open(
        "data/censo_del_banco_curado_2026-10-29.json", encoding="utf-8"))["detalle"]}
    filas, primeras = {}, {}
    for m in ("a", "b"):
        for f in json.load(io.open("data/campana_banco_curado_%s_2026-10-29.json" % m,
                                   encoding="utf-8"))["filas"]:
            if f.get("config") == "completo" and f.get("codigo"):
                filas[f["id"]] = f
        # la grabación guarda la consulta YA TRADUCIDA: se casa por `consulta_en`
        for linea in io.open("data/grabaciones/formalizaciones_banco_curado_%s_2026-10-29.jsonl" % m,
                             encoding="utf-8"):
            g = json.loads(linea)
            if g.get("config") == "completo":
                primeras[g["consulta"]] = g.get("codigo", "")

    def primera(i):
        return primeras.get((censo.get(i) or {}).get("consulta_en", ""))

    def juicio(i):
        return J.get(huella(filas[i]["consulta"], filas[i]["codigo"])) or {}

    silenciosos = sorted(i for i in filas if juicio(i).get("fiel") is False
                         and not MARCA.search(filas[i]["codigo"]))
    fieles = sorted(i for i in filas if juicio(i).get("fiel") is True and primera(i)
                    and enunciado(primera(i)) == enunciado(filas[i]["codigo"]))
    return filas, primera, juicio, silenciosos, fieles


async def fase_b(filas, ids, gastado):
    from nucleo import decisor, grabacion
    from nucleo.core import Nucleo
    from nucleo.graph.huella import huella
    from nucleo.llm.client import LLMClient, LLMResponse

    destino = GRABACIONES
    grabacion._ruta = lambda: destino
    actual = {"id": ""}
    grabar = grabacion.grabar

    def grabar_con_id(*a, extra=None, **k):
        return grabar(*a, extra=dict(extra or {}, id=actual["id"]), **k)

    n = Nucleo()
    await n.initialize()
    h = huella(n._graph)
    if h.get("hash") != GRAFO:
        raise SystemExit("el grafo no es el de la campaña del 29-10 (%s): no se compara" % h)
    n.reconfigure_llm("anthropic", MODELO, os.environ["ANTHROPIC_API_KEY"], max_tokens=4096)
    if getattr(n._llm.config, "model", "") != MODELO:
        raise SystemExit("no se pudo fijar el modelo (%s)" % getattr(n._llm.config, "model", "?"))

    async def _nada():
        return None
    n._intentar_llenar_hueco = _nada

    # la traducción a prosa no toca ni el código ni el veredicto
    generar = n._llm.generate

    async def sin_traduccion(prompt, *a, system=None, **k):
        if system == LLMClient.EXPLICACION_SYSTEM_PROMPT:
            return LLMResponse(content="(traducción omitida en el piloto)", model="piloto")
        return await generar(prompt, *a, system=system, **k)
    n._llm.generate = sin_traduccion

    # la capacidad, encendida A MANO y solo aquí, como `con-estructura` en la campaña
    decidir = decisor.decidir

    def con_enunciado(ctx, *a, **k):
        plan = decidir(ctx, *a, **k)
        for cap in list(plan.apagadas):
            if cap.nombre == "enunciado_primero":
                plan.apagadas.remove(cap)
                plan.activas.append(cap)
                plan.motivos[cap.nombre] = "encendida por el piloto"
        return plan

    decisor.decidir = con_enunciado
    grabacion.grabar = grabar_con_id
    grabacion.activar("enunciado-primero")
    try:
        for k, i in enumerate(ids, 1):
            if gastado() + RESERVA_CONSULTA > TOPE:
                print("  TOPE: quedan $%.4f y la reserva es $%.3f; B se para en %d de %d"
                      % (TOPE - gastado(), RESERVA_CONSULTA, k - 1, len(ids)))
                break
            q = filas[i]["consulta"]
            actual["id"] = i
            t0, g0 = time.time(), gastado()
            fila = {"id": i, "consulta": q}
            try:
                r = await n.process(q)
                lr = getattr(r, "lean_result", None)
                fila["veredicto"] = str(getattr(lr, "status", "")).split(".")[-1] if lr else ""
                fila["codigo"] = (getattr(lr, "codigo_verificado", "") or "") if lr else ""
                fila["error"] = None
            except Exception as e:                              # noqa: BLE001
                fila.update(veredicto="", codigo="", error="%s: %s" % (type(e).__name__, e))
            # None: el paso no corrió (refutación marcada, definición o sin teorema)
            fila["paso"] = getattr(n, "_ultimo_enunciado_primero", None)
            fila["firma_final"] = firma(fila["codigo"])
            fila["seg"] = round(time.time() - t0, 1)
            fila["coste"] = round(gastado() - g0, 5)
            E["B"].append(fila)
            guardar(gastado)
            p = fila["paso"] or {}
            print("  B [%d/%d] %-28s juez1=%-6s reformula=%-5s %-8s %5.1fs $%.4f%s"
                  % (k, len(ids), i, {True: "fiel", False: "INFIEL", None: "-"}.get(p.get("juicio")),
                     bool(p.get("reformulado")), fila["veredicto"], fila["seg"], fila["coste"],
                     "  ERROR " + fila["error"][:80] if fila["error"] else ""))
            if fila["error"] and "credit balance" in fila["error"].lower():
                print("  SIN SALDO: se para.")
                break
    finally:
        decisor.decidir = decidir
        grabacion.grabar = grabar


async def fase_f(juez, gastado):
    from nucleo import fidelidad
    from scripts import ramas_con_mathlib_entera as R
    from scripts.comparacion_simetrica import verificada

    cods = [f["codigo"] for f in E["B"] if f.get("codigo")]
    t0 = time.time()
    compilados = dict(zip(cods, R.con_mathlib_entera(cods))) if cods else {}
    print("  F: %d compilados con Mathlib entera (%.0f s)" % (len(cods), time.time() - t0))
    for f in E["B"]:
        v = compilados.get(f.get("codigo"))
        f["mathlib_entera"] = v and {"estado": v["estado"], "axiomas": v.get("axiomas", [])}
        f["verificada"] = bool(verificada(v))
        if f.get("codigo"):
            if gastado() + RESERVA_JUICIO > TOPE:
                print("  TOPE: sin juicio final para %s" % f["id"])
                continue
            fiel, motivo = await fidelidad.juzgar(juez, f["consulta"], f["codigo"])
            f["juicio_final"] = {"fiel": fiel, "motivo": motivo}
        guardar(gastado)


async def fase_a(filas, primera, silenciosos, fieles, juez, gastado):
    from nucleo import fidelidad
    controles = random.Random(SEMILLA).sample(fieles, min(N_CONTROLES, len(fieles)))
    for grupo, ids in (("silencioso", silenciosos), ("fiel", controles)):
        for i in ids:
            if gastado() + RESERVA_JUICIO > TOPE:
                print("  TOPE: A se para antes de %s (%s)" % (i, grupo))
                return
            fiel, motivo = await fidelidad.juzgar(juez, filas[i]["consulta"], primera(i))
            E["A"].append({"grupo": grupo, "id": i, "fiel": fiel, "motivo": motivo})
            guardar(gastado)


def resumen():
    print("\n=== B: las 7, con la capacidad encendida ===")
    for f in E["B"]:
        p = f.get("paso") or {}
        jf = (f.get("juicio_final") or {}).get("fiel")
        print("  %-28s juez1=%-12s reformula=%-5s servido=%-8s Mathlib=%-5s final=%s"
              % (f["id"], {True: "fiel", False: "INFIEL", None: "sin dictamen"}.get(p.get("juicio"), "no corrió"),
                 bool(p.get("reformulado")), f.get("veredicto"), f.get("verificada"),
                 {True: "FIEL", False: "infiel", None: "-"}.get(jf)))
    b = E["B"]
    print("  verificada y fiel: %d · fiel sin verificar: %d · infiel: %d · de %d"
          % (sum(1 for f in b if f.get("verificada") and (f.get("juicio_final") or {}).get("fiel") is True),
             sum(1 for f in b if not f.get("verificada") and (f.get("juicio_final") or {}).get("fiel") is True),
             sum(1 for f in b if (f.get("juicio_final") or {}).get("fiel") is False), len(b)))
    print("\n=== A: el juez del primer paso sobre lo grabado el 29-10 ===")
    for g in ("silencioso", "fiel"):
        xs = [x for x in E["A"] if x["grupo"] == g]
        print("  %-10s marcados INFIEL: %d de %d (sin dictamen %d)"
              % (g, sum(1 for x in xs if x["fiel"] is False), len(xs),
                 sum(1 for x in xs if x["fiel"] is None)))
    print("\n  gastado: $%.4f de $%.2f -> %s" % (E["gastado"], TOPE, SALIDA))


async def main():
    from nucleo import fidelidad
    from nucleo.llm.contador import Contador
    from scripts.banco_fidelidad import _cargar_clave

    if not _cargar_clave():
        print("No hay ANTHROPIC_API_KEY ni .env.")
        return 1
    antes = Contador.total()

    def gastado():
        return Contador.total() - antes

    filas, primera, juicio, silenciosos, fieles = datos()
    print("silenciosos: %s" % silenciosos)
    print("fieles candidatos a control: %d" % len(fieles))
    if len(silenciosos) != 7:
        print("NO SON 7: algo cambió en los datos. Se para sin gastar.")
        return 1
    E["silenciosos"] = silenciosos
    E["antes"] = {i: {"juicio": juicio(i), "firma": firma(filas[i]["codigo"]),
                      "firma_primera": firma(primera(i))} for i in silenciosos}
    juez = fidelidad.cliente()
    t0 = time.time()
    await fase_b(filas, silenciosos, gastado)
    await fase_f(juez, gastado)
    await fase_a(filas, primera, silenciosos, fieles, juez, gastado)
    E["segundos"] = round(time.time() - t0)
    guardar(gastado)
    resumen()
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true",
                    help="gasta API, con tope de $%.2f" % TOPE)
    if not ap.parse_args().ejecutar:
        print("Gasta API (tope $%.2f). Sin --ejecutar no hace nada." % TOPE)
        sys.exit(0)
    sys.exit(asyncio.run(main()))
