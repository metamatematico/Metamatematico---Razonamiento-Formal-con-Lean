# -*- coding: utf-8 -*-
"""El triángulo: el carcaj, su transcripción a Lean y Mathlib.

LA PREGUNTA (03-10-2026)
------------------------
Del carcaj vivo —el grafo que carga el runtime— salen dos caminos hacia
Mathlib, y el usuario preguntó si conmutan:

    carcaj ──τ──▶ transcripción (Verdad/LasDosCategorias.lean)
       │                 │
       F                 F' = la misma denotación, leída en Lean
       ▼                 ▼
    Mathlib ◀───────────┘

  * F, el camino DIRECTO, es el de `verdad_en_lean`: Python nombra cada flecha
    del carcaj y Lean la decide sobre las constantes que denotan sus extremos.
  * τ es la transcripción que escribe `dos_categorias_en_lean` para que Lean
    demuestre qué categorías presenta el carcaj.
  * F' es el camino por la transcripción: Lean lee SUS PROPIOS DATOS —los
    nombres y las flechas de cada orden de LasDosCategorias.lean— y decide cada
    flecha con la misma denotación.

Los dos generadores leen el grafo por separado y con reglas distintas
(`verdad_en_lean` toma todas las flechas; la transcripción, las de cada orden,
con la regla de que una flecha de estudio anula a la dependencia contraria).
Que conmuten no es gratis.

LO QUE SE DECIDE, Y QUIÉN LO DECIDE
----------------------------------
`MetamathProver/Verdad/Triangulo.lean`, generado aquí, registra la denotación,
los objetos del carcaj y lo que dijo el camino directo (`data/verdad.json`), y
llama dos veces a `#triangulo` (en `Verdad/Relaciones.lean`), una por orden.
Lean comprueba:
  1. objetos: la transcripción tiene los mismos objetos que el carcaj, sin
     repetir;
  2. flechas de la transcripción: cada una la juzgó el camino directo, y Lean,
     al decidirla otra vez desde la transcripción, da el mismo veredicto;
  3. al revés: cada flecha que el camino directo juzgó en esa lectura está en
     la transcripción, salvo las que la regla del orden deja fuera, que van
     declaradas una a una con su motivo y Lean comprueba que lo estén.
Si algo no conmuta la compilación falla con el nombre de la flecha, y como el
módulo está en la compilación por defecto, `lake build` lo vuelve a decidir.

    python -m scripts.triangulo_en_lean
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import time
import warnings
import logging

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

LEAN = RAIZ + "/MetamathProver/Verdad/Triangulo.lean"
TRANSCRIPCION = RAIZ + "/MetamathProver/Verdad/LasDosCategorias.lean"
VERDAD = RAIZ + "/data/verdad.json"
SALIDA = RAIZ + "/data/triangulo.json"
#: los tipos de flecha que entran en cada orden, como en `SkillCategory`
TIPOS = {"Lean": {"DEPENDENCY", "SPECIALIZATION"},
         "Estudio": {"DEPENDENCY", "SPECIALIZATION", "STUDY"}}


def fuera_de_estudio(graph, directo: set, transcritas: set) -> list:
    """Las flechas que el camino directo juzgó y el orden de estudio no tiene:
    tienen que ser dependencias que la regla del orden anula, y cada una lleva
    el nombre de la flecha de estudio que la anula."""
    from nucleo.types import MorphismType
    estudio = {(m.source_id, m.target_id) for m in graph.morphisms
               if m.morphism_type == MorphismType.STUDY}
    out = []
    for a, b in sorted(directo - transcritas):
        if (b, a) not in estudio:
            raise SystemExit("%s -> %s falta en el orden de estudio y no la anula ninguna flecha "
                             "de estudio: el triángulo no conmuta" % (a, b))
        out.append((a, b, "la anula la flecha de estudio %s ⇒ %s: en el orden de estudio manda "
                          "ella, y la dependencia sigue en el orden de Lean" % (b, a)))
    return out


def main() -> int:
    from scripts.verdad_en_lean import cargar_grafo, denotaciones, _s
    from scripts.dos_categorias_en_lean import nuestra, lista_lean, cadena
    from nucleo.graph.huella import huella_viva, desajuste

    graph = cargar_grafo()
    hv = huella_viva()
    v = json.load(io.open(VERDAD, encoding="utf-8"))
    if desajuste(v["grafo"], hv):
        raise SystemExit("data/verdad.json es de otro grafo: correr antes python -m scripts.verdad_en_lean")
    cabeza = io.open(TRANSCRIPCION, encoding="utf-8").read(400)
    if "huella %s" % hv["hash"] not in cabeza:
        raise SystemExit("LasDosCategorias.lean es de otro grafo: correr antes "
                         "python -m scripts.dos_categorias_en_lean")
    ordenes, _k, _kk = nuestra(graph)
    den = denotaciones(graph)
    objetos = sorted(s.id for s in graph.skills)

    directos, fueras, resumen = {}, {}, {}
    for clave, tipos in TIPOS.items():
        d = sorted((f["de"], f["a"], f["veredicto"]) for f in v["flechas"]
                   if set(f.get("tipos", [])) & tipos)
        o = ordenes[clave]
        transcritas = {(o["nombres"][i], o["nombres"][j]) for i, j in o["aristas"]}
        pares = {(a, b) for a, b, _ in d}
        if clave == "Lean":
            if pares - transcritas:
                raise SystemExit("el orden de Lean no tiene %s: el triángulo no conmuta"
                                 % sorted(pares - transcritas)[:5])
            fueras[clave] = []
        else:
            fueras[clave] = fuera_de_estudio(graph, pares, transcritas)
        directos[clave] = d
        resumen[clave] = {"flechas_transcripcion": len(o["aristas"]), "juzgadas_directo": len(d),
                          "fuera": [list(x) for x in fueras[clave]]}
        print("%s: transcripción %d flechas · camino directo %d · fuera por la regla %d"
              % (clave, len(o["aristas"]), len(d), len(fueras[clave])))

    terna = lambda t: "(%s, %s, %s)" % tuple(cadena(x) for x in t)
    t = ["-- GENERADO por scripts/triangulo_en_lean.py: no editar a mano.",
         "-- Grafo: %d nodos · %d morfismos · huella %s" % (hv["nodos"], hv["morfismos"], hv["hash"]),
         "import Mathlib",
         "import MetamathProver.Verdad.Relaciones",
         "import MetamathProver.Verdad.LasDosCategorias",
         "",
         "/-!",
         "# El triángulo: el carcaj, su transcripción a Lean y Mathlib",
         "",
         "Del carcaj vivo salen dos caminos hacia Mathlib. El DIRECTO nombra cada",
         "flecha y Lean la decide sobre lo que denotan sus extremos (`verdad_en_lean`).",
         "El otro pasa por la TRANSCRIPCIÓN (`LasDosCategorias.lean`): Lean lee sus",
         "propios datos —los nombres y las flechas de cada orden— y decide cada flecha",
         "con la misma denotación. `#triangulo` comprueba que los dos caminos dan lo",
         "mismo, en objetos y en flechas, y falla si no.",
         "-/",
         "",
         "/-! ## F: la denotación, la misma que usa el camino directo -/",
         ""]
    for c in sorted(den):
        t.append("denota_si_existe %s [%s]" % (_s(c), ", ".join(_s(n) for n in den[c])))
    t += ["", "namespace MetamathProver.Triangulo", "",
          "/-- Los objetos del carcaj vivo, tal como los carga el runtime. -/",
          lista_lean("objetos", "List String", objetos, cadena)]
    for clave in TIPOS:
        t.append("/-- Lo que dijo el camino directo de cada flecha de la lectura «%s» "
                 "(`data/verdad.json`). -/" % clave)
        t.append(lista_lean("directo" + clave, "List (String × String × String)",
                            directos[clave], terna))
        t.append("/-- Las que la regla del orden deja fuera, con su motivo. -/")
        t.append(lista_lean("fuera" + clave, "List (String × String × String)",
                            fueras[clave], terna))
    t += ["end MetamathProver.Triangulo", "",
          "/-! ## El triángulo, decidido por Lean en cada orden -/", ""]
    for clave in TIPOS:
        t.append("#triangulo %s MetamathProver.LasDosCategorias.nombres%s "
                 "MetamathProver.LasDosCategorias.aristas%s MetamathProver.Triangulo.directo%s "
                 "MetamathProver.Triangulo.fuera%s MetamathProver.Triangulo.objetos"
                 % (cadena(clave), clave, clave, clave, clave))
    t.append("")
    io.open(LEAN, "w", encoding="utf-8", newline="\n").write("\n".join(t))

    print("compilando MetamathProver.Verdad.Triangulo ...")
    t0 = time.time()
    r = subprocess.run(["lake", "build", "MetamathProver.Verdad.Triangulo"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    salida = r.stdout + r.stderr
    seg = time.time() - t0
    conmuta = re.findall(r"triángulo \((\w+)\) conmuta: ([^\n]+)", salida)
    errores = [l for l in salida.splitlines() if "error" in l.lower()][:20]
    print("  código %d · %.0f s" % (r.returncode, seg))
    for o, m in conmuta:
        print("  %s: %s" % (o, m))
    for e in errores:
        print("  " + e[:220])
    for o, m in conmuta:
        resumen[o]["lean_dice"] = m
    out = {"grafo": hv, "fecha": time.strftime("%Y-%m-%d %H:%M"),
           "compila": r.returncode == 0, "segundos": round(seg),
           "conmuta": {o: True for o, _ in conmuta},
           "ordenes": resumen, "errores": errores}
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("-> %s" % SALIDA)
    return 0 if r.returncode == 0 and len(conmuta) == len(TIPOS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
