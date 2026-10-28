# -*- coding: utf-8 -*-
"""Cada rama de la campaña, con su primera formalización y Mathlib entera.

LA PREGUNTA. La tanda del 25-10 (Haiku 5.5) dio 5 de 20 al modelo solo a
través de `check_code` y 12 de 20 con su mismo código compilado tal cual: la
cabecera estrecha le costaba siete. Si eso le pasa al suelo, también les pasa
a las ramas del sistema, que compilan con la misma cabecera. ¿Cuánto de lo que
hace el sistema después de la primera formalización —cabecera, reparación,
cascada, revisión— es arreglar lo que rompe su propia cabecera?

CÓMO. Lo grabado es el código del modelo ANTES de normalizar
(`nucleo/grabacion.py`). Se compila igual para todas las ramas y para el
suelo: `import Mathlib` en lugar de sus imports, `relaxedAutoImplicit false`
—la opción del sistema—, y nada más: sin reparación, sin cascada, sin
revisión. Veinte casos por fichero, cada uno en su `namespace`, y un `#print
axioms` por teorema, para que un caso que no llegó a elaborarse no cuente
como verificado y para que ninguno se apoye en un axioma suyo ni en
`sorryAx`. El que no elabora en el fichero común se compila solo.

LAS GRABACIONES GUARDAN LA CONSULTA TRADUCIDA, y la campaña la guarda en
español, así que no casan por texto: se casan por orden dentro de cada rama,
que es el de `CASOS`, y se comprueba que las dos listas tienen la misma
longitud.

LO QUE NO MIDE. Si la REVISIÓN —otra llamada al modelo— habría rescatado
algo con Mathlib entera: eso cuesta API. Esto es la primera formalización.

No gasta API.

    python -m scripts.ramas_con_mathlib_entera            # ~4 min en el USB
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from math import comb

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

CAMPANA = dato("campana_haiku_2026-10-25.json")
LINEA_BASE = dato("linea_base_haiku_2026-10-25.json")
GRABACIONES = dato("grabaciones") / "formalizaciones_haiku_2026-10-25.jsonl"
SALIDA = dato("ramas_con_mathlib_entera_haiku_2026-10-25.json")

CABECERA = ["import Mathlib", "set_option relaxedAutoImplicit false", ""]
_AXIOMAS = re.compile(r"'([^']+)' depends on axioms: \[(.*)\]")


def nombres_de_teoremas(cuerpo: str) -> list:
    """Los teoremas que declara el código, sin los universos que el modelo a
    veces pega al nombre (`vector_space_has_basis.{u, v}`)."""
    return [n.split(".{")[0] for n in
            re.findall(r"(?m)^\s*(?:theorem|lemma)\s+([^\s(:\[]+)", cuerpo)]


def _sin_imports(codigo: str) -> list:
    return [l for l in codigo.splitlines() if not l.strip().startswith("import ")]


def compilar_casos(codigos: list, cabecera=CABECERA, cola=(), primero: int = 0) -> list:
    """Un veredicto por código: SUCCESS, SORRY, ERROR o SIN ELABORAR.

    `cabecera` y `cola` son para quien reutiliza la compilación: el censo de la
    transición importa además sus comandos y añade al final su volcado. Y
    `primero` es el número del primer caso, para que uno compilado solo se
    llame como en el fichero común."""
    lineas, rangos, nombres = list(cabecera), [], []
    for i, cod in enumerate(codigos, primero):
        cuerpo = _sin_imports(cod)
        ini = len(lineas) + 1
        lineas += ["namespace Caso%d" % i] + cuerpo + ["end Caso%d" % i, ""]
        rangos.append((ini, len(lineas)))
        nombres.append(["Caso%d.%s" % (i, n) for n in nombres_de_teoremas("\n".join(cuerpo))])
    for ns in nombres:
        lineas += ["#print axioms %s" % n for n in ns]
    lineas += list(cola)
    errores = {i: [] for i in range(len(codigos))}
    sorry = set()
    axiomas = {}
    with tempfile.TemporaryDirectory() as tmp:
        ruta = os.path.join(tmp, "ramas.lean")
        io.open(ruta, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
        # SIN EL TOPE DE 100 ERRORES (27-10-2026): con las 271 del suelo de B,
        # Lean paraba a los 101 y lo de detrás quedaba SIN ELABORAR —65 min
        # compilándolo de uno en uno— y el censo no llegaba a su volcado
        p = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", "--json", ruta],
                           cwd=str(RAIZ), capture_output=True, timeout=1500)
    for linea in p.stdout.decode("utf-8", "replace").splitlines():
        try:
            m = json.loads(linea)
        except ValueError:
            continue
        texto = " ".join((m.get("data") or "").split())
        a = _AXIOMAS.match(texto)
        if a:
            axiomas[a.group(1)] = a.group(2)
            continue
        if "does not depend on any axioms" in texto:
            axiomas[texto.split("'")[1]] = ""
            continue
        fila = (m.get("pos") or {}).get("line", 0)
        for i, (ini, fin) in enumerate(rangos):
            if ini <= fila <= fin:
                if m.get("severity") == "error":
                    errores[i].append(texto[:200])
                elif "sorry" in texto:
                    sorry.add(i)
    out = []
    for i in range(len(codigos)):
        ax = [axiomas.get(n) for n in nombres[i]]
        if errores[i]:
            estado = "ERROR"
        elif i in sorry or any("sorryAx" in (a or "") for a in ax):
            estado = "SORRY"
        elif not nombres[i] or any(a is None for a in ax):
            estado = "SIN ELABORAR"
        else:
            estado = "SUCCESS"
        out.append({"estado": estado, "primer_error": (errores[i] or [""])[0],
                    "axiomas": sorted({x.strip() for a in ax if a for x in a.split(",")})})
    return out


def con_mathlib_entera(codigos: list) -> list:
    """Todos juntos y, el que no elabora junto a los demás, solo."""
    r = compilar_casos(codigos)
    for i, v in enumerate(r):
        if v["estado"] == "SIN ELABORAR":
            r[i] = dict(compilar_casos([codigos[i]])[0], solo=True)
    return r


def mcnemar(gana: int, pierde: int) -> float:
    n = gana + pierde
    if not n:
        return 1.0
    return min(1.0, 2.0 * sum(comb(n, k) for k in range(0, min(gana, pierde) + 1)) / 2 ** n)


def parear(a: list, b: list) -> dict:
    ga = sum(1 for x, y in zip(a, b) if x == "SUCCESS" and y != "SUCCESS")
    pe = sum(1 for x, y in zip(a, b) if y == "SUCCESS" and x != "SUCCESS")
    return {"rescata": ga, "rompe": pe, "p_mcnemar": mcnemar(ga, pe)}


def main() -> int:
    from scripts.campana_de_grabacion import CASOS
    casos = CASOS[:20]
    camp = json.load(io.open(CAMPANA, encoding="utf-8"))
    base = json.load(io.open(LINEA_BASE, encoding="utf-8"))
    grab = [json.loads(l) for l in io.open(GRABACIONES, encoding="utf-8")]

    ramas = {"modelo-solo": ([f["codigo"] for f in base["filas"]],
                             [f["veredicto"] for f in base["filas"]],
                             [f["consulta"] for f in base["filas"]])}
    for cfg in ("sin-reparacion", "sin-vocabulario", "completo"):
        gs = [x for x in grab if x["config"] == cfg]
        cs = [f for f in camp["filas"] if f["config"] == cfg]
        if len(gs) != len(cs):
            print("  %s: %d grabaciones y %d filas; no se pueden casar por orden"
                  % (cfg, len(gs), len(cs)))
            return 1
        ramas[cfg] = ([x["codigo"] for x in gs], [f["veredicto"] for f in cs],
                      [f["consulta"] for f in cs])
    for cfg, (_, _, qs) in ramas.items():
        if qs != casos:
            print("  %s no sigue el orden de CASOS" % cfg)
            return 1

    salida = {
        "que_mide": "la primera formalizacion de cada rama compilada igual para "
                    "todas: import Mathlib, relaxedAutoImplicit false, sin "
                    "reparacion, cascada ni revision",
        "nulo": "el veredicto que dio el sistema a esa rama, con su cabecera "
                "estrecha y su reparacion",
        "fecha": time.strftime("%Y-%m-%d"),
        "fuentes": {"campana": str(CAMPANA), "linea_base": str(LINEA_BASE),
                    "grabaciones": str(GRABACIONES), "modelo": camp.get("modelo")},
        "ramas": {},
    }
    entera = {}
    print("=== la primera formalización, con Mathlib entera ===")
    for cfg, (codigos, sistema, _) in ramas.items():
        t = time.time()
        r = con_mathlib_entera(codigos)
        entera[cfg] = [v["estado"] for v in r]
        sis = [s.split(".")[-1] for s in sistema]
        ok, ok_s = entera[cfg].count("SUCCESS"), sis.count("SUCCESS")
        print("\n  %-16s con Mathlib entera %2d de 20 · el sistema %2d de 20  (%.0f s)"
              % (cfg, ok, ok_s, time.time() - t))
        for q, v, s in zip(casos, r, sis):
            if (v["estado"] == "SUCCESS") != (s == "SUCCESS"):
                print("    entera %-8s sistema %-8s %s" % (v["estado"], s, q[:50]))
        salida["ramas"][cfg] = {
            "verifica_con_mathlib_entera": ok, "verifica_el_sistema": ok_s,
            "el_sistema_frente_a_mathlib_entera": parear(sis, entera[cfg]),
            "detalle": [dict(v, consulta=q, sistema=s) for q, v, s in zip(casos, r, sis)],
        }
    # EL PROMPT, CON LA COMPILACIÓN IGUALADA: cada rama frente al suelo, las
    # dos con Mathlib entera. Lo que quede es lo que cambia la PRIMERA
    # formalización: ejemplos, vocabulario, instrucciones.
    print("\n  frente al modelo solo, las dos con Mathlib entera:")
    for cfg in ("sin-reparacion", "sin-vocabulario", "completo"):
        pr = parear(entera[cfg], entera["modelo-solo"])
        salida["ramas"][cfg]["primera_frente_al_suelo"] = pr
        print("    %-16s rescata %d · rompe %d · p=%.4f"
              % (cfg, pr["rescata"], pr["rompe"], pr["p_mcnemar"]))
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()
    except Exception:                                          # noqa: BLE001
        pass
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), indent=1,
              ensure_ascii=False)
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--campana", default=str(CAMPANA))
    ap.add_argument("--linea-base", default=str(LINEA_BASE))
    ap.add_argument("--grabaciones", default=str(GRABACIONES))
    ap.add_argument("--salida", default=str(SALIDA))
    a = ap.parse_args()
    CAMPANA, LINEA_BASE, GRABACIONES, SALIDA = a.campana, a.linea_base, a.grabaciones, a.salida
    raise SystemExit(main())
