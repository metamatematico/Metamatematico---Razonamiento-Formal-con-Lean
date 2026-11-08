# -*- coding: utf-8 -*-
"""¿Por qué la cascada servida no cierra con `exact?` lo que el lazo cierra con `exact?`? (07-11-2026)

En los 3 casos que cierra el lazo (B y C), el brazo A —la cascada servida, que
tiene `exact?` en su lista— falla. Aquí, en la misma sesión y en modo comando
como en producción, el mismo sorry con tres bloques:
    produccion      el orden que da `orden_para` con los ajustes del brazo A
    exact_solo      `exact?` y nada más
    exact_primero   el orden de producción con `exact?` delante
    sin_aesop_[]    el orden de producción sin la táctica `aesop [lemas]`

RESULTADO: la sospecha era que las tácticas de delante agotaban el
presupuesto de cómputo del bloque y `exact?` no llegaba. Era falsa. El bloque
de producción NO SE LEÍA: «unexpected token '['; expected ')'», porque
`aesop [lemas]` no es sintaxis de Aesop, y un error de lectura tumba el
`first` entero. `exact_solo` y `sin_aesop_[]` cierran los tres en 0,1 s;
`exact_primero` falla igual que producción. Arreglado en
nucleo/lean/premisas.py el mismo día; desde entonces producción cierra.

Gratis: solo Lean.
"""
from __future__ import annotations

import asyncio
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
    os.environ.pop(k, None)

CLAVES = ("a:caso-15", "a:caso-23", "a:Munkres|exercise_32_3")


async def main() -> int:
    from nucleo.core import Nucleo, NucleoConfig, _TODAS_LAS_GOBERNADAS
    from nucleo.decisor import Contexto, decidir
    from nucleo.lean import cascada_sesion
    from nucleo.multi_agent.specialized_agent import classify_query
    from scripts.cerrar_los_sorry_grabados import casos

    todos = {c["clave"]: c for c in casos()}
    nucleo = Nucleo(NucleoConfig())
    ini = getattr(nucleo, "initialize", None)
    if ini is not None:
        r = ini()
        if asyncio.iscoroutine(r):
            await r
    casc, cl = nucleo._solver_cascade, nucleo._lean
    orq = getattr(nucleo, "_multi_agent_orchestrator", None)
    comp = cascada_sesion.compartida()
    comp.abrir()
    for k in CLAVES:
        caso = todos[k]
        q = caso["consulta"]
        area = classify_query(q)
        corre = {c.nombre for c in decidir(Contexto(consulta=q, es_matematica=True,
                                                    area=area, rasgos={})).activas}
        casc.set_tactic_ranker(nucleo._tactic_ranker if "modelo_de_orden_de_cascada" in corre else None)
        tac = (orq.mes_bridge.query_best_tactic(area, q) or "") if orq is not None else ""
        texto = cl._normalize_code(caso["codigo"])
        cab, cuerpo, _ = cascada_sesion.partir(texto)
        env = comp.entorno(cab)
        r0 = comp.sesion.comando(cuerpo, env=env)
        goal = (r0.sorries[0].get("goal") or "") if r0.sorries else ""
        prod = list(casc.orden_para(goal, domain_tactic=tac, area_premisas=area))
        print("\n%s · %s\n  orden de producción (%d): %s" % (
            k, q[:60], len(prod), " · ".join("%s/%s" % (t, s) for t, s in prod)))
        ex = [p for p in prod if p[0] == "exact?"] or [("exact?", 30)]
        for nombre, orden in (("produccion", prod), ("exact_solo", ex),
                              ("exact_primero", ex + [p for p in prod if p[0] != "exact?"]),
                              ("sin_aesop_[]", [p for p in prod if not p[0].startswith("aesop [")])):
            cierres, err = cascada_sesion.cerrar_sorries_por_comando(comp.sesion, cuerpo, orden, env=env)
            c = cierres[0] if cierres else None
            print("  %-14s %-10s %-10s %5.1f s  %s" % (
                nombre, c.motivo if c else "—", (c.ganadora if c else "")[:10],
                c.segundos if c else 0.0, ((c.error if c else err) or "")[:110].replace("\n", " ")), flush=True)
            if c and c.motivo == "agotada":
                comp.abrir()
                env = comp.entorno(cab)
    comp.cerrar()
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
