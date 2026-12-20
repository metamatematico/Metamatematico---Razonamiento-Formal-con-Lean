# -*- coding: utf-8 -*-
"""¿De qué dependen los pasos que el revisor ha certificado? Sobre las revisiones grabadas.

LA PREGUNTA (19-12-2026). El usuario: «no distingue suficientemente entre verificar una
demostración y verificar una demostración bajo hipótesis introducidas por su propio proceso
de traducción». Los hechos que escribe el sistema entran como argumentos, así que la
auditoría de axiomas no los ve. ¿Cuántos pasos certificados se apoyan en uno, y cuántos lo
decían?

CÓMO. Cada revisión grabada se vuelve a compilar entera (`texto.releer_sync`: Lean, sin
modelo y sin API) y Lean dice qué hipótesis usa cada prueba (`hipotesis_usadas.ORDEN`). Se
cuenta lo mismo que se enseña (`dependencias.recuento`). «Lo decían»: los que ya salían «se
sigue con un hecho de enlace», el único rótulo que había.

Lo grabado es privado (`data/grabaciones/`, fuera de git) y aquí solo se guardan cuentas. Se
puede cortar: lo releído queda en `--releidas` y no se repite. Una revisión que la página ya
releyó está grabada otra vez (`releida_de`): se cuenta una sola.

    python -m scripts.dependencias_de_los_pasos [--releidas fichero.jsonl] [--solo-contar]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from nucleo.rutas import dato                                      # noqa: E402

GRABADAS = os.path.join(RAIZ, "data", "grabaciones", "revisiones_de_pruebas.jsonl")
RELEIDAS = os.path.join(RAIZ, "data", "grabaciones", "revisiones_releidas.jsonl")
SALIDA = dato("dependencias_de_los_pasos.json")


def _filas(ruta: str):
    if os.path.exists(ruta):
        with io.open(ruta, encoding="utf-8", errors="replace") as f:
            for linea in f:
                try:
                    yield json.loads(linea)
                except ValueError:
                    continue


def releer(ruta: str) -> None:
    """Vuelve a compilar lo que falte. Una revisión por compilado, en serie."""
    from nucleo.revisor.texto import releer_sync
    hechas = {f["linea"] for f in _filas(ruta)}
    for n, r in enumerate(_filas(GRABADAS), 1):
        if n in hechas or r.get("releida_de"):
            continue
        rev = {k: v for k, v in r.items() if k not in ("ts", "nombre", "texto")}
        t = time.time()
        try:
            x = releer_sync(rev, r.get("texto") or "", r.get("nombre") or "", grabar=False,
                            de=r.get("ts") or "")
            fila = {"linea": n, "nueva": x.a_dict() if x else None}
        except Exception as e:                                  # noqa: BLE001
            fila = {"linea": n, "error": repr(e)[:300]}
        fila["segundos"] = round(time.time() - t, 1)
        with io.open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps(fila, ensure_ascii=False) + "\n")
        print(n, fila["segundos"], "s", fila.get("error", ""), flush=True)


def contar(ruta: str) -> dict:
    """Las cuentas: pasos certificados por clase, y cuántos de los que dependen lo decían."""
    from nucleo.revisor import dependencias as dep
    c = collections.Counter()
    for f in _filas(ruta):
        rev = f.get("nueva")
        if not rev:
            c["sin_releer"] += 1
            continue
        dec = rev["decisiones"]
        rec = dep.recuento(dec)
        n = sum(len(ks) for ks in rec.values())
        c["revisiones"] += bool(n)
        c["certificados"] += n
        for clase, ks in rec.items():
            c[clase] += len(ks)
        dependen = rec[dep.SI_VALE] + rec[dep.NO_COMPROBADO]
        c["dependen"] += len(dependen)
        c["lo_decian"] += sum(dec[k]["estado"] == "se_sigue_con_enlace" for k in dependen)
    return dict(c)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--releidas", default=RELEIDAS)
    ap.add_argument("--solo-contar", action="store_true", help="sin Lean: lo que ya esté releído")
    args = ap.parse_args(argv)
    if not args.solo_contar:
        releer(args.releidas)
    doc = {"fecha": dt.date.today().isoformat(), "todas": contar(args.releidas)}
    with io.open(SALIDA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(json.dumps(doc["todas"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
