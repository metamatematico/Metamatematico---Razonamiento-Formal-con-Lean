# -*- coding: utf-8 -*-
"""¿Cuántos de los 191 SORRY de la campaña del 29-10 cierra el sistema DESPUÉS de formalizar?

LA PREGUNTA (06-11-2026)
------------------------
Surgió al comparar el sistema con una revisión de ocho arquitecturas LLM–Lean.
En la campaña del 29-10 (data/campana_banco_curado_{a,b}_2026-10-29.json: 394
consultas, el sistema entero con Haiku 5.5), 191 acabaron en SORRY, que son el
82 % de los fallos. En 182 de ellas la prueba ENTERA es `sorry`: el modelo
escribió el enunciado y no intentó ni un paso.

La campaña graba `lean_result.status`, que es el estado ANTES de la cascada.
Nadie sabe cuántos de esos 191 cerró después la cascada. Y si la cascada los
cierra todos, el sistema dice «parcial» aunque Lean haya compilado la prueba
entera: la sesión la arma y la verifica (`cascada_sesion.resolver`), y en
fichero, con un solo `sorry`, el fichero que compila ya es la prueba completa.

LOS BRAZOS
----------
Ninguno gasta API: el código del modelo ya está grabado, y todo lo que viene
después lo decide Lean.

    A  cascada        lo que el sistema hace hoy tras formalizar:
                      `_try_solve_sorries` con el plan del decisor para la
                      consulta (cascada por estado, rankeador), el área de
                      `classify_query` y el grafo en el orden de tácticas.
                      Cierra si hay prueba COMPUESTA, y se vuelve a compilar
                      en modo estricto antes de contarla (I2).
    B  lazo D0        el lazo del paso 3 con la cascada táctica a táctica,
                      con el presupuesto del paso 4 (30 llamadas a Lean, 90 s,
                      profundidad 4)
    C  lazo D0+D1v    lo mismo, más los vecinos de estado de LeanWorkbook

B y C corren solo sobre lo que A no cierra. La pregunta es qué AÑADE el lazo a
lo que ya se sirve, que es como entraría: detrás de la cascada.

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
- A: se publica cuántos cierra y, de esos, cuántos verifican la negación
  (`REFUTATION:`). La fidelidad necesita al juez, y el juez gasta API: no
  entra aquí.
- El lazo añade si B o C cierran algo que A no cierra. Los vecinos entran si C
  cierra más que B en los mismos casos, con el McNemar exacto a la vista.
- Nada de esto cambia lo servido: eso lo decide el usuario con las cifras.

Lean nunca junto a otra tanda. Es reanudable: cada caso se guarda al terminar,
y al relanzar se salta lo ya hecho.

    python -m scripts.cerrar_los_sorry_grabados                 # A, después B y C
    python -m scripts.cerrar_los_sorry_grabados --brazos A      # solo A
    python -m scripts.cerrar_los_sorry_grabados --limite 2      # prueba de humo
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
import re
import sys
import time

# SIN API: si algo intentara llamar al modelo, que falle en vez de gastar.
for _k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
    os.environ.pop(_k, None)

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

SALIDA = os.path.join(RAIZ, "data", "cerrar_los_sorry_grabados_2026-11-06.json")
CAMPANA = {s: os.path.join(RAIZ, "data", "campana_banco_curado_%s_2026-10-29.json" % s)
           for s in ("a", "b")}
LIBRO = os.path.join(RAIZ, "data", "uso_llm.json")

_ENTERA = re.compile(r":=\s*(?:by\s*)?sorry\s*$")
#: la misma marca que `_es_refutacion` en nucleo/core.py (_math_via_lean)
_REFUTA = re.compile(r"REFUTATION\s*:|REFUTACI[OÓ]N\s*:", re.I)


def casos() -> list[dict]:
    out = []
    for s, p in CAMPANA.items():
        for f in json.load(io.open(p, encoding="utf-8"))["filas"]:
            cod = (f.get("codigo") or "").strip()
            if str(f.get("veredicto", "")).endswith("SORRY") and cod:
                out.append({"clave": "%s:%s" % (s, f["id"]), "consulta": f["consulta"],
                            "codigo": f["codigo"], "entera": bool(_ENTERA.search(cod)),
                            "sorries": len(re.findall(r"\bsorry\b", cod))})
    return out


def leer() -> dict:
    if os.path.exists(SALIDA):
        return json.load(io.open(SALIDA, encoding="utf-8"))
    return {"fecha": "2026-11-06", "campana": sorted(os.path.basename(p) for p in CAMPANA.values()),
            "A": {}, "B": {}, "C": {}, "terminado": False}


def guardar(d: dict) -> None:
    tmp = SALIDA + ".tmp"
    json.dump(d, io.open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)


def gastado() -> float:
    """Los dólares del libro de gasto, sumados sobre los modelos. Las llamadas
    se cuentan aparte (`llamadas()`): una llamada barata apenas mueve los
    dólares, y aun así tiene que verse."""
    try:
        d = json.load(io.open(LIBRO, encoding="utf-8"))
        return float(sum(v.get("dolares", 0.0) for v in d.get("por_modelo", {}).values()))
    except Exception:                                          # noqa: BLE001
        return -1.0


def llamadas() -> int:
    try:
        d = json.load(io.open(LIBRO, encoding="utf-8"))
        return int(sum(v.get("llamadas", 0) for v in d.get("por_modelo", {}).values()))
    except Exception:                                          # noqa: BLE001
        return -1


def mcnemar(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


async def brazo_a(nucleo, caso: dict) -> dict:
    """La cascada tal como la llama `_math_via_lean` (core.py)."""
    from nucleo.core import _TODAS_LAS_GOBERNADAS
    from nucleo.decisor import Contexto, decidir
    from nucleo.lean.client import LeanResult, LeanResultStatus
    from nucleo.multi_agent.specialized_agent import classify_query

    q = caso["consulta"]
    area = classify_query(q)
    try:
        corre = {c.nombre for c in decidir(Contexto(
            consulta=q, es_matematica=True, area=area, rasgos={})).activas}
    except Exception:                                          # noqa: BLE001
        corre = set(_TODAS_LAS_GOBERNADAS)
    nucleo._solver_cascade.set_tactic_ranker(
        nucleo._tactic_ranker if ("modelo_de_orden_de_cascada" in corre
                                  and nucleo._tactic_ranker is not None) else None)
    tactica = ""
    orq = getattr(nucleo, "_multi_agent_orchestrator", None)
    if orq is not None:
        try:
            tactica = orq.mes_bridge.query_best_tactic(area, q) or ""
        except Exception:                                      # noqa: BLE001
            tactica = ""
    t0 = time.time()
    # `_try_solve_sorries` no lee el resultado previo: localiza los sorry en el texto
    previo = LeanResult(status=LeanResultStatus.SORRY, output="", messages=[])
    msg, _conf, _val, compuesta = await nucleo._try_solve_sorries(
        caso["codigo"], previo, domain_tactic=tactica, area_premisas=area,
        por_estado="cascada_por_estado" in corre)
    r = {"cierra": False, "seg": 0.0, "area": area,
         "por_estado": "cascada_por_estado" in corre, "mensaje": (msg or "")[:200]}
    if compuesta:
        # I2: lo que se cuenta, lo vuelve a compilar el fichero en modo estricto
        v = await nucleo._lean.check_code(compuesta)
        r["cierra"] = bool(v.is_success)
        r["sin_confirmar"] = not v.is_success
        if v.is_success:
            r["refuta"] = bool(_REFUTA.search(compuesta))
            r["compuesta"] = compuesta
    r["seg"] = round(time.time() - t0, 1)
    return r


async def brazos_del_lazo(nucleo, pendientes: list[dict], d: dict, brazos: list[str]) -> None:
    from sklearn.model_selection import train_test_split
    from nucleo.lazo.mediador import Mediador, Presupuesto
    from nucleo.lazo.proponentes import D0Cascada, D1Vecinos
    from nucleo.lazo.registro import Registro
    from nucleo.lazo.vecinos import IndiceDeVecinos
    from nucleo.lean import nombres
    from nucleo.lean.sesion import SesionLean
    from nucleo.lean.solver_cascade import SolverCascade
    from scripts.recuperacion_por_estado import PRUEBA, SEMILLA, cargar

    # el MISMO índice que midió el paso 4: la partición de entrenamiento
    filas = cargar()
    itr, _ite = train_test_split(list(range(len(filas))), test_size=PRUEBA,
                                 random_state=SEMILLA, stratify=[f["cabeza"] for f in filas])
    tr = [filas[i] for i in itr]
    indice = IndiceDeVecinos().construir([f["estado"] for f in tr], [f["tactica"] for f in tr])
    cl = nucleo._lean
    casc = SolverCascade(cl)
    viva = {"s": None, "env": None, "cab": None}

    def abrir(cab):
        s = viva["s"]
        if s is None or not s.viva or viva["cab"] != cab:
            if s is not None:
                s.cerrar()
            s = SesionLean().abrir()
            viva.update(s=s, env=s.comando(cab, env=None).env, cab=cab)
        return viva["s"], viva["env"]

    proponentes = {"B": lambda: [D0Cascada(casc)],
                   "C": lambda: [D0Cascada(casc), D1Vecinos(indice)]}
    p = Presupuesto(lean=30, llamadas=0, segundos=90, nodos=30, profundidad=4, tope_tactica=15)
    try:
        for i, caso in enumerate(pendientes, 1):
            linea = []
            for b in brazos:
                if caso["clave"] in d[b]:
                    linea.append("%s:%s" % (b, "hecho"))
                    continue
                m = Mediador(abrir, cl, proponentes[b](), p,
                             registro=Registro(problema=caso["clave"]),
                             existe=nombres.existe, cerrar_al_final=False)
                try:
                    r = await m.resolver(caso["codigo"])
                    x = {"v": r.veredicto, "lean": r.llamadas_lean,
                         "seg": round(r.segundos, 1), "caminos": r.caminos}
                    if r.veredicto == "verificado":
                        x["compuesta"] = r.codigo
                        x["refuta"] = bool(_REFUTA.search(r.codigo or ""))
                except Exception as e:                         # noqa: BLE001
                    x = {"v": "fallo_del_instrumento", "error": "%s: %s" % (type(e).__name__, e)}
                    if viva["s"] is not None:
                        viva["s"].cerrar()
                        viva["s"] = None
                d[b][caso["clave"]] = x
                guardar(d)
                linea.append("%s:%s" % (b, "SI" if x["v"] == "verificado" else "·"))
            print("  lazo %3d/%d  %-40s %s" % (i, len(pendientes), caso["consulta"][:40],
                                                "  ".join(linea)), flush=True)
    finally:
        if viva["s"] is not None:
            viva["s"].cerrar()


def resumen(d: dict, todos: list[dict]) -> dict:
    ent = {c["clave"]: c["entera"] for c in todos}
    a = d["A"]
    cierra = [k for k, x in a.items() if x.get("cierra")]
    out = {"A": {"n": len(a), "cierra": len(cierra),
                 "cierra_prueba_entera_sorry": sum(1 for k in cierra if ent.get(k)),
                 "refuta": sum(1 for k in cierra if a[k].get("refuta")),
                 "sin_confirmar": sum(1 for x in a.values() if x.get("sin_confirmar")),
                 "seg_medio": round(sum(x["seg"] for x in a.values()) / max(1, len(a)), 1)}}
    comunes = sorted(set(d["B"]) & set(d["C"]))
    if comunes:
        okb = {k for k in comunes if d["B"][k].get("v") == "verificado"}
        okc = {k for k in comunes if d["C"][k].get("v") == "verificado"}
        out["lazo"] = {"n": len(comunes), "B": len(okb), "C": len(okc),
                       "solo_C": len(okc - okb), "solo_B": len(okb - okc),
                       "p_C_contra_B": round(mcnemar(len(okc - okb), len(okb - okc)), 4),
                       "anade_a_A": len(okb | okc),
                       "fallos_del_instrumento": sum(
                           1 for k in comunes for b in ("B", "C")
                           if d[b][k].get("v") == "fallo_del_instrumento")}
    return out


async def principal(args) -> int:
    from nucleo.core import Nucleo, NucleoConfig
    from nucleo.lean.cascada_sesion import compartida

    todos = casos()
    if args.limite:
        todos = todos[:args.limite]
    brazos = [b.strip() for b in args.brazos.split(",") if b.strip()]
    d = leer()
    print("casos SORRY: %d (prueba entera = sorry: %d) · brazos: %s"
          % (len(todos), sum(c["entera"] for c in todos), ",".join(brazos)), flush=True)
    gasto0, llamadas0 = gastado(), llamadas()

    nucleo = Nucleo(NucleoConfig())
    ini = getattr(nucleo, "initialize", None)
    if ini is not None:
        r = ini()
        if asyncio.iscoroutine(r):
            await r
    if getattr(nucleo, "_lean", None) is None:
        print("ERROR: el cliente de Lean no arrancó; sin juez esto no mide nada.")
        return 1

    if "A" in brazos:
        for i, caso in enumerate(todos, 1):
            if caso["clave"] in d["A"]:
                continue
            try:
                x = await brazo_a(nucleo, caso)
            except Exception as e:                             # noqa: BLE001
                x = {"cierra": False, "seg": 0.0,
                     "fallo_del_instrumento": "%s: %s" % (type(e).__name__, e)}
            d["A"][caso["clave"]] = x
            guardar(d)
            print("  A %3d/%d  %-46s %s  %5.1f s" % (
                i, len(todos), caso["consulta"][:46], "CIERRA" if x.get("cierra") else "·",
                x.get("seg", 0.0)), flush=True)
        compartida().cerrar()

    lazo = [b for b in brazos if b in ("B", "C")]
    if lazo:
        pendientes = [c for c in todos if c["clave"] in d["A"] and not d["A"][c["clave"]].get("cierra")]
        print("\nlazo sobre lo que A no cierra: %d casos" % len(pendientes), flush=True)
        await brazos_del_lazo(nucleo, pendientes, d, lazo)

    d["resumen"] = resumen(d, casos())
    d["gasto_api_usd"] = (round(gastado() - gasto0, 4) if gasto0 >= 0 else "libro ilegible")
    d["llamadas_api"] = (llamadas() - llamadas0 if llamadas0 >= 0 else "libro ilegible")
    d["terminado"] = not args.limite and all(b in brazos for b in ("A", "B", "C"))
    guardar(d)
    print("\n" + json.dumps(d["resumen"], ensure_ascii=False, indent=1))
    print("gasto de API durante la medición: %s $ en %s llamadas"
          % (d["gasto_api_usd"], d["llamadas_api"]))
    print("-> %s" % SALIDA)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brazos", default="A,B,C")
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--salida", default="",
                    help="otro fichero de salida; p. ej. para repetir A tras un "
                         "arreglo sin pisar la medición anterior (07-11-2026)")
    args = ap.parse_args()
    if args.salida:
        global SALIDA
        SALIDA = os.path.abspath(args.salida)
    return asyncio.run(principal(args))


if __name__ == "__main__":
    sys.exit(main())
