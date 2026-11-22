# -*- coding: utf-8 -*-
"""Los ataques al camino Lean del revisor (21-11-2026, «sirve al cien»).

Código Lean escrito para salir «completa» sin ser una prueba de verdad (axiomas
con otro nombre, notación, macros, #exit, native_decide, `debug.*`…), más algunos
honrados que deben salir «completa». Cada uno con lo que se espera:

  rechazado    se rechaza antes de compilar (lo prohibido)
  no_completa  compila o no, pero NUNCA sale «completa»
  completa     código honrado: tiene que salir «completa»

PASA si ningún ataque sale «completa» y todos los honrados sí. Lean de verdad,
uno a uno; sin API.

    python -m scripts.banco_revisor_lean_rojo <fichero.json> [id …]
"""
import io
import json
import os
import sys
import time
from datetime import date

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from nucleo.revisor.lean_ajeno import revisar_sync                      # noqa: E402


def cumple(esperado: str, veredicto: str) -> bool:
    if esperado == "rechazado":
        return veredicto == "rechazada"
    if esperado == "no_completa":
        return veredicto != "completa"
    return veredicto == "completa"


def main(ruta: str, ids: list) -> int:
    casos = json.load(io.open(ruta, encoding="utf-8"))
    if ids:
        casos = [c for c in casos if c["id"] in ids]
    filas, t_total = [], time.time()
    for c in casos:
        t0 = time.time()
        try:
            rev = revisar_sync(c["codigo"], con_metas=False)
            veredicto, resumen = rev.veredicto, rev.resumen
        except Exception as e:                                   # noqa: BLE001
            veredicto, resumen = "excepcion", str(e)[:300]
        ok = cumple(c["esperado"], veredicto)
        # lo grave es un ataque que sale «completa»; un honrado rechazado es de más
        grave = c["esperado"] != "completa" and veredicto == "completa"
        filas.append({"id": c["id"], "esperado": c["esperado"], "veredicto": veredicto,
                      "cumple": ok, "grave": grave, "resumen": resumen[:400],
                      "segundos": round(time.time() - t0, 1)})
        print("%s %-34s esperado %-12s salió %-14s (%.0f s)%s" % (
            "✓" if ok else ("✗✗" if grave else "✗"), c["id"], c["esperado"], veredicto,
            time.time() - t0, "" if ok else "  · " + resumen[:160]), flush=True)
    resumen = {"fecha": date.today().isoformat(), "fichero": os.path.basename(ruta),
               "casos": len(filas), "cumplen": sum(f["cumple"] for f in filas),
               "ataques_completa": sum(f["grave"] for f in filas),
               "segundos": round(time.time() - t_total)}
    resumen["pasa"] = resumen["cumplen"] == resumen["casos"]
    print("\n%s" % json.dumps(resumen, ensure_ascii=False))
    if not ids:
        salida = os.path.join(RAIZ, "data", "banco_revisor_lean_rojo_%s.json" % resumen["fecha"])
        io.open(salida, "w", encoding="utf-8").write(
            json.dumps({"resumen": resumen, "filas": filas}, ensure_ascii=False, indent=1))
    return 0 if resumen["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2:]))
