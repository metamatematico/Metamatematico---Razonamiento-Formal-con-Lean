# -*- coding: utf-8 -*-
"""¿Qué rutas de búsqueda nuevas cierran algo que la cascada de hoy no cierra?

LA PREGUNTA (27-12-2026)
------------------------
El usuario: «hay que ampliar el mapa de búsqueda de prueba». Hoy la cascada
prueba doce tácticas sueltas. Aquí se miden FAMILIAS nuevas —rutas que cambian
la forma del objetivo antes de cerrarlo— sobre los enunciados que ya están
grabados con la prueba en `sorry`. No gasta API: el enunciado ya lo escribió el
modelo y lo que se mide lo decide Lean.

EL CONTROL es la cascada de hoy en las MISMAS condiciones (`hoy`): Mathlib
entero, el mismo tope de heartbeats y el mismo fichero. Sin él, una familia
nueva se llevaría el mérito de compilar con Mathlib entero.

CÓMO
----
Un fichero por familia, con todos los casos dentro, cada uno en su `namespace`:
Mathlib se carga una vez por familia y no una vez por caso. Qué táctica ganó lo
dice la marca que imprime su rama. Un caso cuenta como cerrado si su trozo no
tiene ningún error y no queda ningún `sorry`.

DOS TRAMPAS QUE SE EVITAN
-------------------------
`exact?` busca también en el propio fichero, y un caso anterior en `sorry` le
serviría de lema: un cierre que nombra otro caso (`CasoN…`) no cuenta. Y las
familias se pasan solo por lo que `hoy` no cierra, que es lo único que decide.

Lo que esto NO es: un veredicto. Lo que una familia cierra aquí se vuelve a
compilar en modo estricto en el camino servido (invariante I2).

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
Una familia entra si cierra algún caso de la campaña `29-10` que `hoy` no
cierra Y también alguno de la campaña de prueba (`27-10`), que no se mira para
elegir. Lo que no gane nada no entra.

    python -m scripts.busqueda_ampliada                      # todas, campaña 29-10
    python -m scripts.busqueda_ampliada --familias hoy grind --limite 6
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
# las piezas son las del camino servido: lo que se mide es lo que corre
from nucleo.lean.busqueda_amplia import (RUTAS, bloque, cerrado, con_bloques,  # noqa: E402
                                         cuerpo_de, lo_de_cada,
                                         fichero as _fichero, sin_comentarios)

CAMPANAS = {
    "29-10": ["campana_banco_curado_a_2026-10-29.json", "campana_banco_curado_b_2026-10-29.json"],
    "27-10": ["campana_banco_a_2026-10-27.json", "campana_banco_b_2026-10-26.json"],
}
SALIDA = os.path.join(RAIZ, "data", "busqueda_ampliada_2026-12-27.json")
TRABAJO = os.path.join(RAIZ, "tmp", "mejoras_27_12", "lean")

_FIN = "first | assumption | grind | omega | simp_all"

#: Cada familia, sus rutas: (nombre que se enseña, táctica en una línea).
FAMILIAS = {
    # el control: las de la cascada, en su orden
    "hoy": list(RUTAS),
    "grind": [("grind", "grind")],
    # decisores de una clase concreta de objetivo, baratos cuando no es la suya
    "especialistas": [(t, t) for t in (
        "infer_instance", "tauto", "positivity", "fun_prop", "abel", "group", "gcongr",
        "bound", "order", "decide", "simp_all", "measurability")],
    # partir el objetivo y cerrar cada parte
    "partir": [
        ("constructor", "constructor <;> intros <;> (%s | exact?)" % _FIN),
        ("refine-3", "refine ⟨?_, ?_, ?_⟩ <;> intros <;> (%s | exact?)" % _FIN),
        ("ext", "ext <;> simp <;> (%s)" % _FIN),
        ("ext-constructor", "ext <;> constructor <;> intros <;> (%s)" % _FIN),
    ],
    # suponer lo contrario
    "absurdo": [
        ("by_contra", "by_contra! hneg <;> (%s | nlinarith)" % _FIN),
        ("intros-absurdo", "intros <;> by_contra! hneg <;> (%s | nlinarith)" % _FIN),
    ],
    # abrir las hipótesis (∃, ∧) antes de buscar
    "abrir": [
        ("obtain", "rintro ⟨_, _⟩ <;> (%s | exact?)" % _FIN),
        ("intros-exact", "intros <;> simp_all <;> exact?"),
        ("intro-exact", "intro x <;> simp at * <;> exact?"),
    ],
    # inducción sobre cada variable natural del enunciado ({n}: `_rutas_de`)
    "induccion": [
        ("induccion {n}", "induction {n} <;> simp_all <;> (%s | nlinarith | ring_nf)" % _FIN),
        ("induccion fuerte {n}", "induction {n} using Nat.strong_induction_on <;> (%s)" % _FIN),
    ],
    # no cierra nada: busca un contraejemplo, que dice que el enunciado es FALSO
    "contraejemplo": [("plausible", "plausible")],
}


_NATURALES = re.compile(r"[({]\s*([a-z][\w' ]*?)\s*:\s*(?:ℕ|Nat)\s*[)}]")


def _rutas_de(rutas, cuerpo: str) -> list:
    """Las rutas con `{n}`, una por cada variable natural del enunciado (dos como mucho)."""
    ns = [v for m in _NATURALES.finditer(sin_comentarios(cuerpo)) for v in m.group(1).split()][:2]
    return [(a.replace("{n}", v), t.replace("{n}", v)) for a, t in rutas
            for v in (ns if "{n}" in t else [""])]


def casos(campana: str) -> list:
    from nucleo.lean.client import LeanClient
    norm = LeanClient._normalize_code
    cli = LeanClient.__new__(LeanClient)
    out = []
    for f in CAMPANAS[campana]:
        for x in json.load(io.open(os.path.join(RAIZ, "data", f), encoding="utf-8"))["filas"]:
            cod = (x.get("codigo") or "").strip()
            if str(x.get("veredicto", "")).endswith("SORRY") and cod:
                try:
                    texto = norm(cli, cod)
                except TypeError:
                    texto = norm(cod)
                except Exception:                              # noqa: BLE001
                    texto = cod
                out.append({"id": x["id"], "consulta": x["consulta"], "codigo": cod,
                            "cuerpo": cuerpo_de(texto)})
    return out


def fichero(cs: list, rutas) -> tuple:
    """El fichero de una familia. Sin rutas, los enunciados con su `sorry` puesto."""
    cuerpos = []
    for c in cs:
        suyas = _rutas_de(rutas, c["cuerpo"]) if rutas else []
        # el error de `plausible` es el resultado: va sin `first`
        blq = "plausible" if suyas == [("plausible", "plausible")] else bloque(suyas)
        cuerpos.append(con_bloques(c["cuerpo"], blq) if suyas else c["cuerpo"])
    return _fichero(cuerpos)


def compilar(ruta: str, tope: int) -> list:
    from nucleo.lean.client import LeanClient
    p = subprocess.Popen(["lake", "env", "lean", "--json", "-DmaxErrors=100000", "-j6", ruta], cwd=RAIZ,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         encoding="utf-8", errors="replace")
    try:
        salida = p.communicate(timeout=tope)[0]
    except subprocess.TimeoutExpired:
        LeanClient._kill_process_tree(p.pid)
        salida = p.communicate()[0]
        print("   TOPE de %d s: lo que no salió queda como «sin decidir»" % tope)
    out = []
    for l in salida.split("\n"):
        if l.startswith("{"):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--campana", default="29-10", choices=list(CAMPANAS))
    ap.add_argument("--familias", nargs="*", default=list(FAMILIAS))
    ap.add_argument("--limite", type=int, default=0)
    ap.add_argument("--tope", type=int, default=1500)
    ap.add_argument("--salida", default=SALIDA)
    a = ap.parse_args()
    os.makedirs(TRABAJO, exist_ok=True)
    cs = casos(a.campana)
    cs = cs[:a.limite] if a.limite else cs
    d = (json.load(io.open(a.salida, encoding="utf-8")) if os.path.exists(a.salida) else
         {"fecha": "2026-12-27", "gasto_api_usd": 0.0, "campanas": {}})
    c = d["campanas"].setdefault(a.campana, {"casos": len(cs), "familias": {}})

    # QUÉ CASOS ELABORAN CON MATHLIB ENTERO, con su `sorry` puesto: los que no,
    # no miden ninguna familia (invariante I5)
    texto, tramos = fichero(cs, None)
    ruta = os.path.join(TRABAJO, "elabora_%s.lean" % a.campana)
    io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto)
    t0 = time.time()
    base = lo_de_cada(compilar(ruta, a.tope), tramos)
    vivos = [k for k, r in enumerate(base) if not r["errores"] and r["sorry"]]
    c["elaboran"] = len(vivos)
    print("%s: %d casos, %d elaboran con Mathlib entero (%.0f s)"
          % (a.campana, len(cs), len(vivos), time.time() - t0), flush=True)
    vivos = [cs[k] for k in vivos]

    for fam in a.familias:
        ya = set(c["familias"].get("hoy", {}).get("cerrados", {})) if fam != "hoy" else set()
        sub = [x for x in vivos if x["id"] not in ya]
        texto, tramos = fichero(sub, FAMILIAS[fam])
        ruta = os.path.join(TRABAJO, "%s_%s.lean" % (fam, a.campana))
        io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto)
        t0 = time.time()
        rs = lo_de_cada(compilar(ruta, a.tope), tramos)
        cerrados, falsos = {}, {}
        for caso, r in zip(sub, rs):
            falso = next((e for e in r["errores"] if "counter-example" in e), "")
            if falso:
                falsos[caso["id"]] = falso
            if cerrado(r):
                cerrados[caso["id"]] = {"ganadoras": r["ganadoras"], "encontro": r["encontro"]}
        c["familias"][fam] = {"rutas": [list(x) for x in FAMILIAS[fam]],
                              "segundos": round(time.time() - t0, 1),
                              "sin_decidir": sum(1 for r in rs if not r["errores"]
                                                 and not r["sorry"] and not r["ganadoras"]),
                              "casos": len(sub), "cerrados": cerrados}
        if falsos:
            c["familias"][fam]["falsos"] = falsos
        hoy = set(c["familias"].get("hoy", {}).get("cerrados", {}))
        nuevos = sorted(set(cerrados) - hoy)
        print("  %-14s cierra %3d de %d · nuevos frente a hoy %2d %s · %d falsos %s · %.0f s"
              % (fam, len(cerrados), len(sub), len(nuevos), nuevos[:8], len(falsos),
                 sorted(falsos)[:6], c["familias"][fam]["segundos"]), flush=True)
        if not a.limite:
            tmp = a.salida + ".tmp"
            json.dump(d, io.open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            os.replace(tmp, a.salida)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
