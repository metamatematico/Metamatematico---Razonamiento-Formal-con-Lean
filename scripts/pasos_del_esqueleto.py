# -*- coding: utf-8 -*-
"""¿Cuántos PASOS de los esqueletos del piloto cierra la cascada? (07-11-2026)

En el piloto, la rama `esqueleto` dejó 0 pruebas enteras en `sorry` (el
control, 32 de 40), con 4,5 `have` por código, pero la cascada no compuso
ninguna prueba: la campaña solo graba si se cerraron TODOS. Aquí se cuenta
cuántos de los `sorry` de cada esqueleto cierra, con la cascada por estado
y el mismo orden que el camino servido (`orden_para`, área de
`classify_query`, táctica del mapa, rankeador si el decisor lo pone).

DOS PASADAS, Y LA PRIMERA NO VALE. La primera (data/pasos_del_esqueleto_
2026-11-07.json) corrió con `aesop [lemas]` en la cascada, que tumbaba el
bloque entero (ver nucleo/lean/premisas.py): 0 de 88. La segunda, con el
arreglo y las dos ramas (`--todas`), es la que cuenta
(data/pasos_del_piloto_tras_aesop_2026-11-07.json): 2 de 82 pasos en el
esqueleto, 0 de 6 sin vocabulario y 0 de 32 en el control. La primera se
guarda como lo que es: la cifra de un instrumento roto.

Gratis: solo Lean. Nunca junto a otra tanda.

    python -m scripts.pasos_del_esqueleto data/pasos_del_piloto_tras_aesop_2026-11-07.json --todas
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
for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
    os.environ.pop(k, None)

PILOTO = os.path.join(RAIZ, "data", "piloto_esqueleto_2026-11-06.json")
SALIDA = (os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else
          os.path.join(RAIZ, "data", "pasos_del_esqueleto_2026-11-07.json"))
TODAS = "--todas" in sys.argv


async def main() -> int:
    from nucleo.core import Nucleo, NucleoConfig, _TODAS_LAS_GOBERNADAS
    from nucleo.decisor import Contexto, decidir
    from nucleo.lean import cascada_sesion
    from nucleo.multi_agent.specialized_agent import classify_query

    filas = [f for f in json.load(io.open(PILOTO, encoding="utf-8"))["filas"]
             if (TODAS or f["config"].startswith("esqueleto")) and str(f.get("veredicto", "")).endswith("SORRY")
             and (f.get("codigo") or "").strip()]
    d = json.load(io.open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}
    print("esqueletos en SORRY: %d" % len(filas), flush=True)

    nucleo = Nucleo(NucleoConfig())
    ini = getattr(nucleo, "initialize", None)
    if ini is not None:
        r = ini()
        if asyncio.iscoroutine(r):
            await r
    if getattr(nucleo, "_lean", None) is None:
        print("ERROR: Lean no arrancó")
        return 1
    casc = nucleo._solver_cascade
    orq = getattr(nucleo, "_multi_agent_orchestrator", None)

    for i, f in enumerate(filas, 1):
        k = "%s|%s" % (f["config"], f["id"])
        if k in d:
            continue
        q = f["consulta"]
        area = classify_query(q)
        try:
            corre = {c.nombre for c in decidir(Contexto(
                consulta=q, es_matematica=True, area=area, rasgos={})).activas}
        except Exception:                                      # noqa: BLE001
            corre = set(_TODAS_LAS_GOBERNADAS)
        casc.set_tactic_ranker(nucleo._tactic_ranker if ("modelo_de_orden_de_cascada" in corre
                                                        and nucleo._tactic_ranker is not None) else None)
        tac = ""
        if orq is not None:
            try:
                tac = orq.mes_bridge.query_best_tactic(area, q) or ""
            except Exception:                                  # noqa: BLE001
                tac = ""
        t0 = time.time()
        try:
            r = await cascada_sesion.resolver(
                f["codigo"], nucleo._lean,
                lambda obj: casc.orden_para(obj, domain_tactic=tac, area_premisas=area))
            x = ({"sesion_no_decide": True} if r is None else
                 {"cerrados": r["cerrados"], "total": r["total"], "ganadoras": r["ganadoras"]})
        except Exception as e:                                 # noqa: BLE001
            x = {"fallo": "%s: %s" % (type(e).__name__, e)}
        x["seg"] = round(time.time() - t0, 1)
        d[k] = x
        json.dump(d, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  %2d/%d %-48s %s  %5.1f s" % (i, len(filas), k[:48],
              "%s/%s" % (x.get("cerrados"), x.get("total")) if "total" in x else
              ("sin decidir" if x.get("sesion_no_decide") else x.get("fallo", "")[:40]),
              x["seg"]), flush=True)
    cascada_sesion.compartida().cerrar()

    t = [v for v in d.values() if "total" in v]
    print("\ncon dictamen: %d · sin decidir: %d · fallos: %d" % (
        len(t), sum(1 for v in d.values() if v.get("sesion_no_decide")),
        sum(1 for v in d.values() if "fallo" in v)))
    if t:
        print("pasos cerrados: %d de %d · esqueletos con alguno cerrado: %d · con todos: %d" % (
            sum(v["cerrados"] for v in t), sum(v["total"] for v in t),
            sum(1 for v in t if v["cerrados"]), sum(1 for v in t if v["cerrados"] == v["total"])))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
