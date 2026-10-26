# -*- coding: utf-8 -*-
"""Lo que sigue fallando con la cabecera arreglada, ¿es de la cabecera o del
modelo?

Cada formalizacion grabada que el tratamiento de
`scripts/cabecera_de_los_nombres.py` deja en ERROR se compila otra vez con
`import Mathlib` entero —y el mismo `relaxedAutoImplicit false`—. Si entonces
elabora, el fallo era de la cabecera estrecha: una instancia que no trae, una
notacion. Si no, es del codigo que escribio el modelo, y no lo arregla ningun
import: hace falta la revision.

Sirve para decidir si el sistema debe reintentar con Mathlib entera cuando la
cabecera estrecha falla, y cuanto cuesta: es una compilacion mas por consulta
que falla.

    python -m scripts.cabecera_de_los_nombres     # antes: escribe el detalle
    python -m scripts.restos_con_mathlib_entera   # ~12 min en el USB
"""
import collections
import io
import json
import os
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

ENTRADA = dato("cabecera_de_los_nombres.json")
SALIDA = dato("restos_con_mathlib_entera.json")


def _cuerpo(codigo: str) -> str:
    return "\n".join(l for l in codigo.splitlines() if not l.strip().startswith("import "))


def compilar(texto: str):
    """(estado, errores, segundos) de un fichero compilado tal cual."""
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "x.lean")
        io.open(ruta, "w", encoding="utf-8").write(texto)
        t = time.time()
        p = subprocess.run(["lake", "env", "lean", "--json", ruta], cwd=str(RAIZ),
                           capture_output=True, timeout=1200)
        seg = time.time() - t
    errores, sorry = [], False
    for linea in p.stdout.decode("utf-8", "replace").splitlines():
        try:
            m = json.loads(linea)
        except ValueError:
            continue
        if m.get("severity") == "error":
            errores.append(" ".join((m.get("data") or "").split())[:240])
        elif "sorry" in (m.get("data") or ""):
            sorry = True
    return ("ERROR" if errores else ("SORRY" if sorry else "SUCCESS")), errores, seg


def main() -> int:
    from nucleo.grabacion import cargar
    from nucleo.lean import nombres as _nom

    med = json.load(io.open(ENTRADA, encoding="utf-8"))
    por_consulta = {f["consulta"][:80]: f for f in cargar()}
    restos = [d for d in med["detalle"] if d["tratamiento"]["estado"] == "ERROR"]
    print("siguen en ERROR con el tratamiento: %d de %d" % (len(restos), med["n"]))
    detalle = []
    for d in restos:
        codigo, _ = _nom.reparar_codigo(por_consulta[d["consulta"]]["codigo"])
        estado, errores, seg = compilar(
            "import Mathlib\nopen Real\nset_option relaxedAutoImplicit false\n" + _cuerpo(codigo))
        detalle.append({"consulta": d["consulta"],
                        "clase_con_la_estrecha": d["tratamiento"]["clase"],
                        "error_con_la_estrecha": d["tratamiento"]["primer_error"],
                        "con_mathlib_entera": estado, "error": (errores or [""])[0],
                        "segundos": round(seg, 1)})
        print("  %-44s estrecha:[%s]  entera:%s (%.0f s)" % (
            d["consulta"][:42], d["tratamiento"]["clase"], estado, seg), flush=True)
    estados = collections.Counter(x["con_mathlib_entera"] for x in detalle)
    salida = {
        "que_mide": "de las formalizaciones grabadas que siguen en ERROR con la "
                    "cabecera estrecha arreglada, cuantas elaboran con import "
                    "Mathlib entero",
        "nulo": "la cabecera estrecha con relaxedAutoImplicit apagado "
                "(data/cabecera_de_los_nombres.json, brazo tratamiento)",
        "fecha": time.strftime("%Y-%m-%d"),
        "n_banco": med["n"], "siguen_en_error": len(detalle),
        "elaboran_con_mathlib_entera": estados.get("SUCCESS", 0) + estados.get("SORRY", 0),
        "segundos_por_compilado": round(sum(x["segundos"] for x in detalle) / max(1, len(detalle)), 1),
        "detalle": detalle,
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("con Mathlib entera elaboran %d de %d, a %.1f s el compilado"
          % (salida["elaboran_con_mathlib_entera"], len(detalle), salida["segundos_por_compilado"]))
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
