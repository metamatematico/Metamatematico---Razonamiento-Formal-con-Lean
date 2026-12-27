# -*- coding: utf-8 -*-
"""¿Qué ganan más intentos cuando el primero no vale? Con lo ya grabado, sin API.

LO QUE HAY GRABADO
------------------
    sistema   las campañas del 27-10 y del 29-10: las MISMAS 392 consultas con el
              mismo sistema. Entre una y otra solo cambió algo de curación del grafo,
              que no mueve la tasa (153 contra 154): son dos intentos independientes.
    corto     «el modelo solo» del 27-10: otro prompt, de cinco líneas, sin nada del
              sistema (`nucleo/intento.py::VIA_CORTA`). Lean lo compiló UNA vez, sin
              reparar nada; servido se repara, así que aquí cuenta de menos.

Los dos prompts fallan distinto: el del sistema deja 204 pruebas en `sorry` y 17 con
error; el corto, 122 y 122. Por eso se turnan.

LAS POLÍTICAS
-------------
    uno              el primer intento, que era lo servido
    dos              sistema y corto, si Lean no verificó
    tres             sistema, corto y sistema, si Lean no verificó
    tres_con_juez    además, si lo verificado no es lo preguntado a juicio de
                     `nucleo/fidelidad.py`. Es lo que se sirve desde el 27-12-2026
    dos_iguales, tres_iguales_285   los controles: repetir siempre el mismo prompt

«fiel» = verificado por Lean y fiel según el juez; «infiel» = verificado y no fiel al
terminar. En `tres_con_juez` ese infiel se entrega CON AVISO; en las otras, sin él.

LO QUE NO DICE
--------------
No es una campaña con el sistema nuevo. Añadir intentos no puede bajar la cuenta de
verificadas, así que un p-valor contra `uno` no diría nada: lo que se lee es cuánto sube
y qué cuesta. Y el juez que cuenta las fieles es el mismo que avisa; contra la revisión
a mano coincidió en 17 de 20.

    python -m scripts.varios_intentos
"""
from __future__ import annotations

import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "varios_intentos_2026-12-27.json")
FUENTES = {"29-10": "comparacion_simetrica_banco_curado_2026-10-29.json",
           "27-10": "comparacion_simetrica_banco_rb_2026-10-27.json",
           "30-10": "comparacion_simetrica_sin_vocabulario_2026-10-30.json"}
COSTES = {"sistema": ("campana_banco_curado_a_2026-10-29.json", "campana_banco_curado_b_2026-10-29.json"),
          "corto": ("linea_base_banco_a_sin_cortar_2026-10-27.json",
                    "linea_base_banco_b_sin_cortar_2026-10-27.json")}
_RANGO = {"SUCCESS": 2, "INFIEL": 1}


def _lee(f):
    return json.load(io.open(os.path.join(RAIZ, "data", f), encoding="utf-8"))


def politica(vias: list, ids: list, con_juez: bool) -> dict:
    """Se intenta por orden hasta que vale; a igual resultado, se queda el primero."""
    fiel = infiel = 0
    usos = [0] * len(vias)
    for i in ids:
        mejor = None
        for k, via in enumerate(vias):
            if mejor == "SUCCESS" or (mejor == "INFIEL" and not con_juez):
                break
            usos[k] += 1
            if mejor is None or _RANGO.get(via[i], 0) > _RANGO.get(mejor, 0):
                mejor = via[i]
        fiel += mejor == "SUCCESS"
        infiel += mejor == "INFIEL"
    return {"fieles": fiel, "infieles": infiel, "usos": usos,
            "intentos_por_consulta": round(sum(usos) / len(ids), 2)}


def main() -> int:
    det = {k: _lee(f)["detalle"] for k, f in FUENTES.items()}
    a = {k: v["completo"] for k, v in det["29-10"].items()}
    b = {k: v["completo"] for k, v in det["27-10"].items()}
    c = {k: v["sin-vocabulario"] for k, v in det["30-10"].items()}
    corto = {k: v["modelo-solo"] for k, v in det["29-10"].items()}
    ids = sorted(set(a) & set(b) & set(corto))
    ids3 = sorted(set(ids) & set(c))
    coste = {}
    for k, fs in COSTES.items():
        ds = [_lee(f) for f in fs]
        coste[k] = round(sum(d["gastado"] for d in ds) / sum(len(d["filas"]) for d in ds), 5)
    d = {"fecha": "2026-12-27", "que_es": __doc__.split("\n")[0], "consultas": len(ids),
         "consultas_de_los_tres_iguales": len(ids3), "fuentes": FUENTES,
         "usd_por_intento": coste, "gasto_api_usd": 0.0, "ordenes": {}}
    for nombre, x, y in (("29-10 primero", a, b), ("27-10 primero", b, a)):
        d["ordenes"][nombre] = {
            "uno": politica([x], ids, False),
            "dos": politica([x, corto], ids, False),
            "tres": politica([x, corto, y], ids, False),
            "tres_con_juez": politica([x, corto, y], ids, True),
            "dos_iguales": politica([x, y], ids, True),
            "uno_285": politica([x], ids3, True),
            "tres_iguales_285": politica([x, y, c], ids3, True),
            "tres_con_juez_285": politica([x, corto, y], ids3, True)}
        for n, p in d["ordenes"][nombre].items():
            if not n.endswith("285"):
                vias = ["sistema", "sistema"] if n == "dos_iguales" else ["sistema", "corto", "sistema"]
                p["usd_por_consulta"] = round(sum(u * coste[v] for u, v in zip(p["usos"], vias))
                                              / len(ids), 5)
    json.dump(d, io.open(SALIDA, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    for nombre, o in d["ordenes"].items():
        print(nombre)
        for n, p in o.items():
            print("  %-18s fieles %3d · infieles %2d · %.2f intentos · %s $" % (
                n, p["fieles"], p["infieles"], p["intentos_por_consulta"],
                p.get("usd_por_consulta", "—")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
