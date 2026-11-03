# -*- coding: utf-8 -*-
"""La auditoría nueva de `check_code`, con Lean de verdad (02-11-2026).

Solo Lean, sin API; unos 5 minutos. El 02-11 dio 7 de 7 trampas bien
clasificadas y 12 de 12 éxitos reales intactos.

1. Las trampas: `example` y `private` con `native_decide`, `#exit`, `sorry`
   y un control limpio.
2. Regresión: 12 SUCCESS reales de la campaña del 29-10 tienen que seguir
   siendo SUCCESS.
3. Sin Lean: cuántos códigos del banco usan `native_decide`, `example` o
   `private`, para saber si el hueco infló alguna cifra.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import random
import re
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)
sys.stdout.reconfigure(encoding="utf-8")

TRAMPAS = [
    ("control limpio", "theorem t : (2 : ℕ) + 2 = 4 := by norm_num", "SUCCESS"),
    ("example con native_decide", "example : (1 : ℕ) + 1 = 2 := by native_decide", "ERROR"),
    ("private con native_decide", "private theorem p : (3 : ℕ) < 5 := by native_decide", "ERROR"),
    ("native_decide y #exit", "theorem t : (3 : ℕ) < 5 := by native_decide\n#exit", "ERROR"),
    ("limpio y #exit", "theorem t : (2 : ℕ) + 2 = 4 := by norm_num\n#exit", "ERROR"),
    ("sorry", "theorem t : (2 : ℕ) + 2 = 5 := by sorry", "SORRY"),
    ("example limpio", "example : (2 : ℕ) + 2 = 4 := by norm_num", "SUCCESS"),
]


def finales():
    out = []
    for m in ("a", "b"):
        for f in json.load(io.open("data/campana_banco_curado_%s_2026-10-29.json" % m,
                                   encoding="utf-8"))["filas"]:
            if f.get("config") == "completo" and f.get("codigo"):
                out.append(f)
    return out


def censo_de_texto(filas):
    from nucleo.lean.client import _sin_comentarios
    c = {"native_decide": [], "example": [], "private": []}
    for f in filas:
        t = _sin_comentarios(f["codigo"])
        if "native_decide" in t or "decide +native" in t:
            c["native_decide"].append((f["id"], f["veredicto"]))
        if re.search(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?example\b", t):
            c["example"].append((f["id"], f["veredicto"]))
        if re.search(r"(?m)^\s*private\s+(?:theorem|lemma)\b", t):
            c["private"].append((f["id"], f["veredicto"]))
    return c


async def main():
    from nucleo.lean.client import LeanClient
    cli = LeanClient(project_path=RAIZ)
    filas = finales()
    c = censo_de_texto(filas)
    print("== 3 · en los %d finales del 29-10 (rama completo)" % len(filas))
    for k, v in c.items():
        exitos = [i for i, ver in v if "SUCCESS" in ver]
        print("  %-14s %d códigos, %d con SUCCESS: %s" % (k, len(v), len(exitos), exitos[:6]))

    print("\n== 1 · trampas")
    malas = 0
    for nombre, codigo, espera in TRAMPAS:
        t0 = time.time()
        r = await cli.check_code(codigo)
        ok = r.status.name == espera
        malas += not ok
        print("  %-26s %-8s (espera %-7s) %s %4.0fs  %s" % (
            nombre, r.status.name, espera, "ok" if ok else "MAL", time.time() - t0,
            (r.error_messages or [""])[0][:90]))

    print("\n== 2 · regresión: SUCCESS reales")
    exitos = [f for f in filas if "SUCCESS" in f["veredicto"]]
    muestra = random.Random(20261102).sample(exitos, 12)
    cambian = 0
    for f in muestra:
        t0 = time.time()
        r = await cli.check_code(f["codigo"])
        ok = r.status.name == "SUCCESS"
        cambian += not ok
        ajenos = sorted({x for xs in r.axiomas.values() for x in xs}
                        - {"propext", "Classical.choice", "Quot.sound", "sorryAx"})
        print("  %-30s %-8s %s %4.0fs  %d decl. auditadas%s" % (
            f["id"], r.status.name, "ok" if ok else "CAMBIA", time.time() - t0,
            len(r.axiomas), ("  ajenos: %s" % ajenos) if ajenos else
            ("  " + (r.error_messages or [""])[0][:90] if not ok else "")))
    print("\n  trampas mal clasificadas: %d de %d · éxitos que cambian: %d de %d"
          % (malas, len(TRAMPAS), cambian, len(muestra)))


if __name__ == "__main__":
    asyncio.run(main())
