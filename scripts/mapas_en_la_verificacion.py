# -*- coding: utf-8 -*-
"""¿Con los mapas de Mathlib en el prompt, Lean verifica mas?

LO QUE YA SE SABE. Con la vara de L1 los mapas curados de Mathlib nombran
como el carcaj y aciertan en enunciados distintos: juntos cubren mas
(`scripts/mapas_de_mathlib_contra_el_carcaj.py`). Eso es PUNTERIA. Esto mide
RESULTADO: el sistema entero, con Lean de juez, con y sin los mapas.

LOS PARES. Cada caso corre dos veces, intercaladas: con la capacidad
`mapas_de_mathlib_en_el_prompt` (el sistema tal como sirve) y sin ella —el
cuchillo fino: solo se apagan los mapas; carcaj, imports, reparacion, revision
y cascada siguen igual—. Cada brazo en su propio Nucleo, para que la memoria
de uno no cuente en el otro, y sin el llenado de huecos, que cambiaria el
grafo entre consultas.

LOS CASOS, fijados antes de medir: las preguntas en español donde los mapas
CAMBIAN el prompt —donde no, los dos brazos son la misma ejecucion y solo
medirian ruido—, de dos bancos:
    campana     las 23 de `scripts/campana_de_grabacion.py`
    proofnet    los 100 de `data/proofnet_es.json`
Las cinco consultas que motivaron la pregunta no entran.

EL MODELO es Claude Haiku 5.5 (`claude-haiku-5-5`, $0,10/$0,50 por millon):
lo pidio el usuario para gastar menos. Ojo al leer el resultado: mide los
mapas con el formalizador barato; con Sonnet el efecto puede ser otro.

EL VEREDICTO es `verification_status == "verificado"`: Lean acepto un
teorema que no es vacio, ni refutacion, ni un fichero sin teorema.

LA REGLA, ESCRITA ANTES DE MEDIR: la capacidad se quita si con mapas
verifican MENOS con p < 0,05 (prueba de signos sobre los pares que
discrepan). Un empate no la apaga, igual que con el vocabulario del carcaj.

EL GASTO se lee del contador real (`nucleo/llm/contador.py`) y se para antes
de un caso si no cabe su peor coste. Se guarda fila a fila
(`data/mapas_en_la_verificacion_filas.jsonl`), asi que se puede correr por
tandas: lo hecho no se repite.

    python -m scripts.mapas_en_la_verificacion                # en seco
    python -m scripts.mapas_en_la_verificacion --ejecutar --limite 30
    python -m scripts.mapas_en_la_verificacion --resumen      # solo el informe
"""
import argparse
import asyncio
import contextlib
import io
import json
import math
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402

FILAS = dato("mapas_en_la_verificacion_filas.jsonl")
SALIDA = dato("mapas_en_la_verificacion.json")
MODELO = "claude-haiku-5-5"
BRAZOS = ("con_mapas", "sin_mapas")
#: lo mas que puede costar un caso con Haiku 5.5: el peor de la campaña de
#: septiembre con Sonnet ($0,314) escalado a este precio, por diez de margen
PEOR_POR_EJECUCION = 0.03


def casos() -> list:
    """[(banco, id, pregunta, traduccion, titulos)] donde los mapas hablan."""
    import logging
    logging.disable(logging.WARNING)
    from scripts.campana_de_grabacion import CASOS
    from nucleo.core import PLAZAS_CON_NOMBRES
    from nucleo.graph.traductor import al_ingles
    from nucleo.lean import mapas
    import io as _io
    pn = json.load(_io.open(dato("proofnet_es.json"), encoding="utf-8"))
    fuentes = ([("campana", "c%02d" % i, q) for i, q in enumerate(CASOS, 1)]
               + [("proofnet", k, v) for k, v in pn.items()])
    out = []
    for banco, ident, q in fuentes:
        tr = al_ingles(q)[0]
        titulos = [t for t, _d in mapas.temas_para(tr, PLAZAS_CON_NOMBRES)]
        if titulos:
            out.append((banco, ident, q, tr, titulos))
    logging.disable(logging.NOTSET)
    return out


def _signo(gana: int, pierde: int) -> float:
    n = gana + pierde
    if not n:
        return 1.0
    k = min(gana, pierde)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def _filas() -> list:
    if not os.path.exists(FILAS):
        return []
    return [json.loads(l) for l in io.open(FILAS, encoding="utf-8") if l.strip()]


@contextlib.contextmanager
def _sin_mapas():
    """Los mapas callan mientras dura el bloque: el cuchillo fino."""
    from nucleo.lean import mapas
    original = mapas.temas_para
    mapas.temas_para = lambda texto, plazas: []
    try:
        yield
    finally:
        mapas.temas_para = original


async def _nucleo(clave: str):
    from nucleo.core import Nucleo
    n = Nucleo()
    await n.initialize()
    n.reconfigure_llm("anthropic", MODELO, clave, max_tokens=4096)
    if getattr(n._llm.config, "model", "") != MODELO:
        raise SystemExit("no se pudo fijar el modelo %s" % MODELO)

    async def _nada():
        return None
    n._intentar_llenar_hueco = _nada      # sin cambiar el grafo entre consultas
    return n


async def ejecutar(limite: int, tope: float) -> int:
    from scripts.campana_de_grabacion import _cargar_clave
    if not _cargar_clave():
        print("sin ANTHROPIC_API_KEY ni .env: no se ejecuta")
        return 1
    import logging
    logging.disable(logging.INFO)
    from nucleo.llm.contador import Contador

    todos = casos()
    hechos = {(f["id"], f["brazo"]) for f in _filas()}
    pendientes = [c for c in todos if any((c[1], b) not in hechos for b in BRAZOS)]
    if limite:
        pendientes = pendientes[:limite]
    print("casos donde los mapas hablan: %d · pendientes en esta tanda: %d"
          % (len(todos), len(pendientes)))
    if not pendientes:
        return 0
    inicio = Contador.total()
    # EL TOPE ES DE LA CAMPAÑA, NO DE LA TANDA: se corre por tandas y el limite
    # que puso el usuario es para todo
    previo = sum(f.get("dolares", 0) for f in _filas())
    nucleos = {b: await _nucleo(os.environ["ANTHROPIC_API_KEY"]) for b in BRAZOS}
    for i, (banco, ident, q, tr, titulos) in enumerate(pendientes, 1):
        for brazo in BRAZOS:
            if (ident, brazo) in hechos:
                continue
            gastado = previo + Contador.total() - inicio
            if gastado + PEOR_POR_EJECUCION > tope:
                print("  TOPE DE $%.2f PARA LA CAMPAÑA: gastados $%.3f. Se para."
                      % (tope, gastado))
                return 0
            antes, t0 = Contador.total(), time.time()
            fila = {"banco": banco, "id": ident, "brazo": brazo, "pregunta": q,
                    "traduccion": tr, "titulos": titulos, "modelo": MODELO}
            try:
                with (_sin_mapas() if brazo == "sin_mapas" else contextlib.nullcontext()):
                    r = await nucleos[brazo].process(q)
                lr = getattr(r, "lean_result", None)
                fila.update({
                    "verificacion": (r.metadata or {}).get("verification_status", ""),
                    "estado": str(getattr(getattr(lr, "status", None), "name", "")),
                    "codigo": getattr(lr, "codigo_verificado", "") or "",
                    "error": None})
            except Exception as exc:                            # noqa: BLE001
                fila.update({"verificacion": "", "estado": "", "codigo": "",
                             "error": "%s: %s" % (type(exc).__name__, exc)})
            fila["segundos"] = round(time.time() - t0, 1)
            fila["dolares"] = round(Contador.total() - antes, 5)
            with io.open(FILAS, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
            print("  [%2d/%d] %-9s %-10s %-34s %-13s %5.0fs  $%.4f%s" % (
                i, len(pendientes), banco, brazo, q[:34], fila["verificacion"],
                fila["segundos"], fila["dolares"], "  ERROR" if fila["error"] else ""),
                flush=True)
            if fila["error"] and "credit" in fila["error"].lower():
                print("  SALDO AGOTADO: se para.")
                return 0
    print("  gasto de esta tanda: $%.3f" % (Contador.total() - inicio))
    return 0


def resumen() -> int:
    filas = _filas()
    por = {}
    for f in filas:
        por.setdefault(f["id"], {})[f["brazo"]] = f
    pares = [v for v in por.values() if all(b in v for b in BRAZOS)
             and not any(v[b]["error"] for b in BRAZOS)]
    ok = lambda f: f["verificacion"] == "verificado"            # noqa: E731
    res = {"pares": len(pares)}
    for b in BRAZOS:
        res[b] = {"verifican": sum(ok(p[b]) for p in pares),
                  "elaboran": sum(p[b]["estado"] in ("SUCCESS", "SORRY") for p in pares)}
    rescata = sum(1 for p in pares if ok(p["con_mapas"]) and not ok(p["sin_mapas"]))
    rompe = sum(1 for p in pares if ok(p["sin_mapas"]) and not ok(p["con_mapas"]))
    p_val = _signo(rescata, rompe)
    # SECUNDARIA, Y SE DICE: no es la que decide. ¿Compila al menos el
    # enunciado —SUCCESS o SORRY—? Mide si los nombres ayudan a ESCRIBIRLO
    # bien, aunque el modelo no cierre la prueba.
    el = lambda f: f["estado"] in ("SUCCESS", "SORRY")          # noqa: E731
    el_gana = sum(1 for p in pares if el(p["con_mapas"]) and not el(p["sin_mapas"]))
    el_pierde = sum(1 for p in pares if el(p["sin_mapas"]) and not el(p["con_mapas"]))
    por_banco = {}
    for banco in ("campana", "proofnet"):
        ps = [p for p in pares if p["con_mapas"]["banco"] == banco]
        por_banco[banco] = {
            "pares": len(ps),
            "con_mapas": sum(ok(p["con_mapas"]) for p in ps),
            "sin_mapas": sum(ok(p["sin_mapas"]) for p in ps),
            "rescata": sum(1 for p in ps if ok(p["con_mapas"]) and not ok(p["sin_mapas"])),
            "rompe": sum(1 for p in ps if ok(p["sin_mapas"]) and not ok(p["con_mapas"]))}
    decision = ("se quita: con mapas verifican menos (p < 0,05)"
                if rompe > rescata and p_val < 0.05 else "se queda")
    salida = {
        "que_mide": "pares de la misma pregunta con y sin los mapas de Mathlib en el "
                    "prompt; veredicto = verification_status 'verificado'",
        "nulo": "el sistema sin los mapas (brazo sin_mapas)",
        "modelo": MODELO, "fecha": time.strftime("%Y-%m-%d"),
        "resultados": res, "rescata": rescata, "rompe": rompe,
        "p_signos": round(p_val, 4), "por_banco": por_banco,
        "secundaria_elaboran": {"con_mapas_y_no_sin": el_gana,
                                "sin_mapas_y_no_con": el_pierde,
                                "p_signos": round(_signo(el_gana, el_pierde), 4)},
        "dolares": round(sum(f.get("dolares", 0) for f in filas), 4),
        "segundos_medios": round(sum(f.get("segundos", 0) for f in filas) / max(1, len(filas)), 1),
        "errores": sum(1 for f in filas if f.get("error")),
        "regla": "se quita si con mapas verifican menos con p < 0,05; un empate no la apaga",
        "decision": decision,
    }
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()      # la clave que lee scripts/alineacion.py
    except Exception:                                          # noqa: BLE001
        pass
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("pares completos: %d · con mapas verifican %d · sin mapas %d"
          % (len(pares), res["con_mapas"]["verifican"], res["sin_mapas"]["verifican"]))
    print("rescata %d · rompe %d · p = %.4f -> %s" % (rescata, rompe, p_val, decision))
    print("secundaria, el enunciado compila: con mapas y no sin ellos %d · al reves %d · p = %.4f"
          % (el_gana, el_pierde, _signo(el_gana, el_pierde)))
    for banco, d in por_banco.items():
        print("   %-9s %s" % (banco, d))
    print("gasto total $%.3f · %.0f s por ejecucion · %d errores"
          % (salida["dolares"], salida["segundos_medios"], salida["errores"]))
    print("-> %s" % SALIDA)
    return 0


def en_seco() -> int:
    from nucleo.llm.contador import precio_de
    todos = casos()
    pe, ps = precio_de(MODELO)
    por = 18000 / 1e6 * pe + 3900 / 1e6 * ps      # tokens por caso, septiembre
    hechos = {(f["id"], f["brazo"]) for f in _filas()}
    faltan = sum(1 for c in todos for b in BRAZOS if (c[1], b) not in hechos)
    print("casos donde los mapas hablan: %d (%s)" % (
        len(todos), {b: sum(1 for c in todos if c[0] == b) for b in ("campana", "proofnet")}))
    print("ejecuciones que faltan: %d · modelo %s · ~$%.4f cada una -> ~$%.2f"
          % (faltan, MODELO, por, faltan * por))
    print("PASADA EN SECO: no se ha llamado a nadie. Para gastar: --ejecutar")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ejecutar", action="store_true")
    ap.add_argument("--resumen", action="store_true")
    ap.add_argument("--limite", type=int, default=0, help="casos por tanda (0 = todos)")
    ap.add_argument("--tope", type=float, default=3.0, help="tope duro en dolares")
    a = ap.parse_args()
    if a.resumen:
        raise SystemExit(resumen())
    raise SystemExit(asyncio.run(ejecutar(a.limite, a.tope)) if a.ejecutar else en_seco())
