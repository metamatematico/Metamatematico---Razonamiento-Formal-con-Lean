# -*- coding: utf-8 -*-
"""¿Cuántas pruebas sin hacer cierra la cascada con toda Mathlib y no con la cabecera corta?

LA PREGUNTA (27-12-2026)
------------------------
`scripts/busqueda_ampliada.py` midió que siete familias de tácticas nuevas no cierran nada
que no cierren las de hoy, y que las de hoy cierran más con `import Mathlib` que con la
cabecera recortada del camino servido. Aquí se mide eso con el código que corre:

    la_servida         `_try_solve_sorries`, como lo llama `_un_intento`
    con_toda_mathlib   lo mismo y, si no cierra, `busqueda_amplia.cerrar`

Sobre los casos que la familia `hoy` cerró, que son los únicos en los que puede haber
diferencia a favor; de los demás se mide una muestra, para saber cuánto tarda en no
encontrar nada. Todo cierre se cuenta tras compilar esa prueba sola y en modo estricto.

LA REGLA, ESCRITA ANTES DE CORRER: entra si cierra algo de más en la campaña 29-10 y
también en la 27-10, que no se miró para diseñarla. No gasta API.

    python -m scripts.busqueda_en_toda_mathlib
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
os.chdir(RAIZ)
from scripts.busqueda_ampliada import SALIDA as FAMILIAS_MEDIDAS, casos     # noqa: E402

SALIDA = os.path.join(RAIZ, "data", "busqueda_en_toda_mathlib_2026-12-27.json")
MUESTRA = 3      # grupos de tres enunciados que no cierran, por campaña


async def mide() -> dict:
    from nucleo.core import Nucleo
    from nucleo.lean import busqueda_amplia
    from scripts.cerrar_los_sorry_grabados import brazo_a
    n = Nucleo()
    await n.initialize()
    medidas = json.load(io.open(FAMILIAS_MEDIDAS, encoding="utf-8"))["campanas"]
    d = {"fecha": "2026-12-27", "gasto_api_usd": 0.0, "campanas": {}}
    for camp, med in medidas.items():
        cs = casos(camp)
        por_id = {c["id"]: c for c in cs}
        filas = []
        for i in sorted(med["familias"]["hoy"]["cerrados"]):
            c = por_id[i]
            a = await brazo_a(n, c)
            f = {"id": i, "la_servida": a["cierra"], "segundos_servida": a["seg"]}
            if not a["cierra"]:
                t0 = time.time()
                h = await busqueda_amplia.cerrar(n._lean, [c["codigo"]])
                f.update(con_toda_mathlib=h is not None, segundos=round(time.time() - t0, 1),
                         tacticas=h[2] if h else [], prueba=h[1].codigo_verificado if h else "")
            filas.append(f)
            print(camp, json.dumps({k: v for k, v in f.items() if k != "prueba"},
                                   ensure_ascii=False), flush=True)
        # cuánto tarda en NO encontrar: tres enunciados por fichero, como en el peor caso
        no = [c for c in cs if c["id"] not in med["familias"]["hoy"]["cerrados"]]
        paso, tiempos = max(1, len(no) // MUESTRA), []
        for k in range(MUESTRA):
            t0 = time.time()
            h = await busqueda_amplia.cerrar(
                n._lean, [c["codigo"] for c in no[k * paso:k * paso + 3]])
            tiempos.append(round(time.time() - t0, 1))
            print(camp, "tres que no cierran:", tiempos[-1], "s", "¡CERRÓ!" if h else "", flush=True)
        d["campanas"][camp] = {"sin_prueba": len(cs), "filas": filas,
                               "segundos_sin_encontrar": tiempos}
        filas = [f for c in d["campanas"].values() for f in c["filas"]]
        servida = sum(f["la_servida"] for f in filas)
        d["resumen"] = {"sin_prueba": sum(c["sin_prueba"] for c in d["campanas"].values()),
                        "la_servida": servida,
                        "con_toda_mathlib": servida + sum(f.get("con_toda_mathlib", False)
                                                          for f in filas)}
        io.open(SALIDA, "w", encoding="utf-8", newline="\n").write(
            json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    print(d["resumen"])
    return d


if __name__ == "__main__":
    asyncio.run(mide())
