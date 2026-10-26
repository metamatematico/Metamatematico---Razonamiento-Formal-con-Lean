# -*- coding: utf-8 -*-
"""¿Cuantos enunciados reales solo compilan porque un nombre largo que Lean no
conoce se vuelve variable?

`LeanClient` pone desde el 22-10-2026 `set_option relaxedAutoImplicit false`:
solo los nombres de una letra (con cifras, subindices o primas) se vuelven
implicitos automaticos. El riesgo es romper codigo que se apoyaba en lo otro.
Y lo que se apoya en lo otro dice algo por si mismo: un concepto convertido en
variable cambia el enunciado.

METODO. Enunciados reales, con su `:= by sorry` —los implicitos automaticos
solo nacen en la firma—, compilados con `import Mathlib` entero dos veces: tal
cual (el nulo) y con el ajuste. Cada uno en su `section`, con los `open` y
`variable` de su fuente y el teorema renombrado para que no choque con
Mathlib. Lotes de 150 con `-DmaxErrors` en la linea de comandos: Lean deja de
informar a los 100 errores, y dentro del fichero esa opcion no sirve.

    regresion   compila tal cual y no con el ajuste
    nombre      el que Lean nombra entonces: lo que antes era una variable

Fuentes: 300 de Herald (Mathlib, abstracto), 600 de LeanWorkbookProofs
(competicion, autoformalizado) y los 240 de data/lean_examples.json. Muestras
con semilla 0.

    python -m scripts.autoimplicit_relajado     # ~20 min en el USB
"""
import collections
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

SALIDA = dato("autoimplicit_relajado.json")
LOTE = 150
AJUSTE = "set_option relaxedAutoImplicit false"
_NOMBRE = re.compile(r"^(\s*)(?:theorem|lemma)\s+[^\s(\[{:]+", re.M)
_DESCONOCIDO = re.compile(r"Unknown (?:identifier|constant) `([^`]+)`")


def _renombrar(enunciado: str, k: int) -> str:
    return _NOMBRE.sub(lambda m: "%stheorem t_%d" % (m.group(1), k), enunciado, count=1)


def de_herald(n: int) -> list:
    from datasets import load_from_disk
    d = load_from_disk("E:/MetamatematicoDataSet/Herald_proofs")
    idx = random.Random(0).sample(range(len(d)), min(len(d), n * 2))
    items = []
    for i in idx:
        r = d[i]
        contexto, ok, sigue = [], True, False
        for linea in (r["header"] or "").splitlines():
            s = linea.strip()
            if not s or s.startswith("import "):
                sigue = False
                continue
            if s.startswith(("open ", "variable", "universe")):
                contexto.append(linea)
                sigue = True
            elif sigue and linea[:1].isspace():
                contexto.append(linea)
            else:
                ok = False                       # namespace, notation...: fuera
                break
        teo = (r["formal_theorem"] or "").strip()
        if ok and teo.endswith("sorry") and _NOMBRE.search(teo):
            items.append(("herald", str(r["id"]), "\n".join(contexto), teo))
        if len(items) >= n:
            break
    return items


def de_leanworkbook(n: int) -> list:
    from datasets import load_from_disk
    d = load_from_disk("E:/MetamatematicoDataSet/LeanWorkbookProofs")
    idx = random.Random(0).sample(range(len(d)), min(len(d), n * 2))
    items = []
    for i in idx:
        texto = re.sub(r"/-[\s\S]*?-/", "", d[i]["full_proof"] or "")
        opens = [l for l in texto.splitlines() if l.startswith("open ")]
        m = _NOMBRE.search(texto)
        if not m:
            continue
        fin = texto.find(":=", m.end())
        if fin < 0:
            continue
        teo = texto[m.start():fin].rstrip() + " := by sorry"
        items.append(("leanworkbook", d[i]["problem_id"], "\n".join(opens), teo))
        if len(items) >= n:
            break
    return items


def de_ejemplos() -> list:
    d = json.load(io.open(dato("lean_examples.json"), encoding="utf-8"))
    items = []
    for area, xs in d.items():
        for x in xs:
            teo = (x.get("statement") or "").strip()
            if _NOMBRE.search(teo) and teo.endswith("sorry"):
                items.append(("lean_examples", x.get("name", ""),
                              "open BigOperators Real Nat Topology Rat", teo))
    return items


def compilar(items: list, con_ajuste: bool) -> dict:
    """k -> lista de errores (texto) de cada item del lote."""
    lineas = ["import Mathlib"] + ([AJUSTE] if con_ajuste else []) + [""]
    rango = {}
    for k, (_f, _id, contexto, teo) in items:
        a = len(lineas) + 1
        # LINEA A LINEA: un enunciado de varias lineas metido como un solo
        # elemento desplazaba la cuenta, y el error de un enunciado se le
        # atribuia al vecino (primera corrida, 22-10-2026).
        lineas += (["section s%d" % k] + contexto.splitlines()
                   + _renombrar(teo, k).splitlines() + ["end s%d" % k, ""])
        rango[k] = (a, len(lineas))
    texto = "\n".join(lineas) + "\n"
    errores = collections.defaultdict(list)
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "lote.lean")
        io.open(ruta, "w", encoding="utf-8").write(texto)
        p = subprocess.run(["lake", "env", "lean", "--json", "-DmaxErrors=100000", ruta],
                           cwd=str(RAIZ), capture_output=True, timeout=3600)
    for l in p.stdout.decode("utf-8", "replace").splitlines():
        try:
            m = json.loads(l)
        except ValueError:
            continue
        if m.get("severity") != "error":
            continue
        linea = (m.get("pos") or {}).get("line", 0)
        for k, (a, b) in rango.items():
            if a <= linea <= b:
                errores[k].append(" ".join((m.get("data") or "").split())[:300])
                break
    return errores


def main() -> int:
    t0 = time.time()
    items = de_herald(300) + de_leanworkbook(600) + de_ejemplos()
    numerados = list(enumerate(items))
    print("enunciados: %d (%s)" % (len(items), dict(collections.Counter(i[0] for i in items))))
    err = {False: {}, True: {}}
    for j in range(0, len(numerados), LOTE):
        lote = numerados[j:j + LOTE]
        for con in (False, True):
            t = time.time()
            err[con].update(compilar(lote, con))
            print("  lote %d-%d %s: %.0f s" % (j, j + len(lote) - 1,
                  "con ajuste" if con else "tal cual  ", time.time() - t), flush=True)
    por_fuente = {}
    regresiones = []
    for k, (fuente, ident, _c, teo) in numerados:
        f = por_fuente.setdefault(fuente, {"n": 0, "compila_tal_cual": 0,
                                           "compila_con_ajuste": 0, "regresiones": 0})
        a_ok, b_ok = not err[False].get(k), not err[True].get(k)
        f["n"] += 1
        f["compila_tal_cual"] += a_ok
        f["compila_con_ajuste"] += b_ok
        if a_ok and not b_ok:
            f["regresiones"] += 1
            nombres = sorted({n for e in err[True][k] for n in _DESCONOCIDO.findall(e)})
            regresiones.append({"fuente": fuente, "id": ident, "enunciado": teo[:300],
                                "nombres": nombres, "error": err[True][k][0]})
    salida = {
        "que_mide": "enunciados reales que compilan con autoImplicit relajado y no "
                    "con `%s`" % AJUSTE,
        "nulo": "el mismo enunciado con import Mathlib, tal cual",
        "fecha": time.strftime("%Y-%m-%d"),
        "por_fuente": por_fuente, "regresiones": regresiones,
        "segundos": round(time.time() - t0),
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "=" * 64)
    for fuente, f in por_fuente.items():
        print("  %-14s n=%3d  tal cual %3d  con ajuste %3d  regresiones %d"
              % (fuente, f["n"], f["compila_tal_cual"], f["compila_con_ajuste"],
                 f["regresiones"]))
    for r in regresiones[:12]:
        print("   · %s %s: %s" % (r["fuente"], r["id"], ", ".join(r["nombres"]) or r["error"][:120]))
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
