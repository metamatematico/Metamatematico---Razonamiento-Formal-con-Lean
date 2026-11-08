# -*- coding: utf-8 -*-
"""Control del instrumento (07-11-2026): ¿la cascada por estado cierra pasos TRIVIALES
con la cabecera de los esqueletos del piloto? Si no, el 0 de 88 es del instrumento.

Cerró 2 de 2 (`linarith`) y compuso la prueba. Pero el control no veía el fallo
de `aesop [lemas]`: estos objetivos triviales no enganchan con el catálogo de
premisas, así que su bloque no llevaba la táctica rota. El 0 de 88 SÍ estaba
afectado: tras el arreglo son 2 de 88 (scripts/pasos_del_esqueleto.py).
Un control tiene que poder fallar por la misma causa que el caso que vigila."""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
    os.environ.pop(k, None)

CUERPO = """
theorem control_trivial (a b : ℕ) (h : a = b) (x : ℝ) (hx : 0 < x) : b = a ∧ 0 < x + 1 := by
  -- paso fácil para la cascada
  have k1 : a + 0 = b := by
    sorry
  -- otro paso fácil
  have k2 : (0 : ℝ) < x + 1 := by
    sorry
  exact ⟨by omega, k2⟩
"""


async def main() -> int:
    from nucleo.core import Nucleo, NucleoConfig
    from nucleo.lean import cascada_sesion
    f = [f for f in json.load(io.open(os.path.join(RAIZ, "data", "piloto_esqueleto_2026-11-06.json"),
                                      encoding="utf-8"))["filas"]
         if f["config"] == "esqueleto" and f["id"] == "a:Herstein|exercise_2_9_2"][0]
    cab = f["codigo"].split("\ntheorem")[0]
    nucleo = Nucleo(NucleoConfig())
    ini = getattr(nucleo, "initialize", None)
    if ini is not None:
        r = ini()
        if asyncio.iscoroutine(r):
            await r
    casc = nucleo._solver_cascade
    r = await cascada_sesion.resolver(cab + "\n" + CUERPO, nucleo._lean,
                                      lambda o: casc.orden_para(o, domain_tactic="", area_premisas="algebra"))
    cascada_sesion.compartida().cerrar()
    print("CONTROL:", None if r is None else {k: r[k] for k in ("cerrados", "total", "ganadoras")},
          "· compuesta:", bool(r and r.get("codigo")))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
