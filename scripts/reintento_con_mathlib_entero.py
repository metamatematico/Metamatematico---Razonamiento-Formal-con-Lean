# -*- coding: utf-8 -*-
"""El reintento con Mathlib entero, medido con el código servido (07-11-2026).

DE DÓNDE VIENE
--------------
El usuario propuso que el ERROR y el SORRY de Lean volvieran al grafo para
hacer una consulta mejor. Al medir el techo de esa idea
(scripts/techo_del_lazo_con_el_grafo.py) salió otra cosa: de los 34 ERROR de
Lean de la campaña del 29-10, 18 compilan sin errores con `import Mathlib`
entero. La cabecera recortada que el sistema usa para compilar más rápido no
traía una instancia (`UniformSpace ℝ`) o una notación (`∫`), y Lean fallaba
con un mensaje que no nombra lo que falta. Uno de los 18 es una `def` sin
teorema, que el verificador rechaza antes de compilar: por el camino servido
son 17.

RESULTADO (07-11-2026)
----------------------
De los 40 ERROR, compilan sin errores 20 con el reintento y 3 sin él. Pasan
por el reintento 17: 5 como prueba completa (4 fieles según el juez; el
infiel es Rudin 4.8b) y 12 como SORRY, de los que la cascada no completa
ninguno. El decisor enciende `mathlib_entero_ante_error` (20 contra 3).

QUÉ SE MIDE
-----------
`Nucleo._mathlib_entero_si_compila`, el paso 2b' de `_math_via_lean`, sobre los
40 ERROR de la campaña del 29-10 (data/campana_banco_curado_{a,b}_2026-10-29.json),
con el código tal como Lean lo vio. Por cada uno:

    sin reintento   `check_code` y la reparación de imports, como hasta hoy
    con reintento   lo mismo y, si queda ERROR, el reintento con Mathlib entero

Cuando el reintento deja un SORRY, se corre además la cascada como la corre el
camino servido (paso 3), con Mathlib entero, y la prueba compuesta se compila
otra vez en modo estricto.

La revisión con el modelo NO corre aquí, porque gastaría API. En el camino
servido el reintento va antes que ella: lo que se mide es lo que hace él solo.

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
El decisor enciende `mathlib_entero_ante_error` si `sin_errores_con_reintento`
supera a `sin_errores_sin_reintento` (nucleo/decisor.py). La fidelidad de lo
que pasa a verificar la dice el juez, que ya se pasó en
`scripts/techo_del_lazo_con_el_grafo.py --parte J`.

Gratis: solo Lean, nunca junto a otra tanda. Reanudable.

    python -m scripts.reintento_con_mathlib_entero
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

CAMPANA = {s: os.path.join(RAIZ, "data", "campana_banco_curado_%s_2026-10-29.json" % s)
           for s in ("a", "b")}
SALIDA = os.path.join(RAIZ, "data", "reintento_con_mathlib_entero_2026-11-07.json")
TECHO = os.path.join(RAIZ, "data", "techo_del_lazo_con_el_grafo_2026-11-07.json")


def errores() -> list:
    out = []
    for s, p in CAMPANA.items():
        for f in json.load(io.open(p, encoding="utf-8"))["filas"]:
            if str(f.get("veredicto", "")).endswith("ERROR") and (f.get("codigo") or "").strip():
                out.append(dict(f, clave="%s:%s" % (s, f["id"])))
    return out


def leer() -> dict:
    if os.path.exists(SALIDA):
        return json.load(io.open(SALIDA, encoding="utf-8"))
    return {"fecha": "2026-11-07", "campana": sorted(os.path.basename(p) for p in CAMPANA.values()),
            "casos": {}}


def guardar(d: dict) -> None:
    tmp = SALIDA + ".tmp"
    json.dump(d, io.open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)


def sin_errores(r) -> bool:
    from nucleo.lean.client import LeanResultStatus
    return r.status in (LeanResultStatus.SUCCESS, LeanResultStatus.SORRY) and not r.has_errors


async def principal() -> int:
    for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
        os.environ.pop(k, None)
    from nucleo.core import Nucleo, NucleoConfig
    from nucleo.lean.client import LeanResultStatus, con_mathlib_entero

    nucleo = Nucleo(NucleoConfig())
    ini = getattr(nucleo, "initialize", None)
    if ini is not None:
        r = ini()
        if asyncio.iscoroutine(r):
            await r
    cl = getattr(nucleo, "_lean", None)
    if cl is None:
        print("ERROR: el cliente de Lean no arrancó")
        return 1
    d = leer()
    casos = errores()
    print("ERROR de la campaña del 29-10: %d" % len(casos), flush=True)
    for i, f in enumerate(casos, 1):
        if f["clave"] in d["casos"]:
            continue
        t0 = time.time()
        r0 = await cl.check_code(f["codigo"])
        code, r, _rep = await nucleo._reparar_imports(f["codigo"], r0, set())
        x = {"consulta": f["consulta"][:120],
             "sin_reintento": r.status.name, "sin_errores_sin": sin_errores(r)}
        entero = False
        if r.status == LeanResultStatus.ERROR:
            code, r, entero = await nucleo._mathlib_entero_si_compila(code, r)
        x.update(con_reintento=r.status.name, mathlib_entero=entero,
                 sin_errores_con=sin_errores(r))
        if entero and r.status == LeanResultStatus.SORRY:
            # la cascada como en el paso 3 del camino servido
            with con_mathlib_entero(True):
                msg, _c, _v, comp = await nucleo._try_solve_sorries(code, r, por_estado=True)
                rc = await cl.check_code(comp) if comp else None
            x["cascada"] = {"mensaje": (msg or "")[:200],
                            "compuesta_verificada": bool(rc is not None and rc.is_success)}
        x["seg"] = round(time.time() - t0, 1)
        d["casos"][f["clave"]] = x
        guardar(d)
        print("  %2d/%d %-32s %-7s -> %-7s entero=%s %s %5.1f s" % (
            i, len(casos), f["clave"][:32], x["sin_reintento"], x["con_reintento"], entero,
            ("cascada=%s" % x["cascada"]["compuesta_verificada"]) if "cascada" in x else "",
            x["seg"]), flush=True)

    juez = (json.load(io.open(TECHO, encoding="utf-8")).get("juez", {})
            if os.path.exists(TECHO) else {})
    xs = d["casos"]
    pasan = [k for k, x in xs.items() if x["mathlib_entero"]]
    d["resumen"] = {
        "n": len(xs),
        "sin_errores_sin_reintento": sum(1 for x in xs.values() if x["sin_errores_sin"]),
        "sin_errores_con_reintento": sum(1 for x in xs.values() if x["sin_errores_con"]),
        "verificados_sin_reintento": sum(1 for x in xs.values() if x["sin_reintento"] == "SUCCESS"),
        "verificados_con_reintento": sum(1 for x in xs.values() if x["con_reintento"] == "SUCCESS"),
        "pasan_por_el_reintento": len(pasan),
        "de_ellos_SUCCESS": sum(1 for k in pasan if xs[k]["con_reintento"] == "SUCCESS"),
        "de_ellos_SORRY": sum(1 for k in pasan if xs[k]["con_reintento"] == "SORRY"),
        "de_ellos_fieles_segun_el_juez": sum(1 for k in pasan if (juez.get(k) or {}).get("fiel") is True),
        "de_ellos_infieles_segun_el_juez": sum(1 for k in pasan if (juez.get(k) or {}).get("fiel") is False),
        "sorry_que_la_cascada_completa": sum(1 for x in xs.values()
                                             if (x.get("cascada") or {}).get("compuesta_verificada")),
        "segundos_medios_del_reintento": round(sum(x["seg"] for k, x in xs.items() if k in pasan)
                                               / max(1, len(pasan)), 1),
    }
    guardar(d)
    print(json.dumps(d["resumen"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(principal()))
