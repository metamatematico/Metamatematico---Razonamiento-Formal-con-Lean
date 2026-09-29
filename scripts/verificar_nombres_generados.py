# -*- coding: utf-8 -*-
"""¿Existen de verdad los nombres de los 125 nodos generados? Que lo diga Lean.

EL PENDIENTE QUE CIERRA. Los 125 nodos generados proponen 447 identificadores
distintos, y estan DEDUCIDOS de la ruta del modulo: el ultimo componente
—`Polynomial` de `Mathlib.Algebra.Polynomial`— y las declaraciones en CamelCase
que se encontraron debajo. Deducir no es comprobar, y por eso hoy no se
inyectan al prompt: al activarlos, la precision contra ProofNet cayo de 13,5 %
a 3,2 %, por debajo del modelo nulo.

LA CIFRA QUE DIO ESTO DURANTE UN MES ERA FALSA
----------------------------------------------
Del 2 al 28 de septiembre de 2026 este script dijo «95 de 447 no existen» (y
346 validos, el 77,4 %). Eran 226 los que no son un termino: 206 no existen y
20 son solo un namespace. Validos, 221 — el 49,4 %.

La causa no estaba en los nombres sino en el instrumento. Comprobaba con un
`#check` por linea y contaba como validos los que no daban error, y Lean SE
PARA a los 100 errores:

    error: maximum number of errors (100; from option `maxErrors`) reached,
    exiting

Asi que vio 100 fallos —mas la linea del corte— y dio por buenos los 126
restantes. El sintoma estaba a la vista: 95 + 6 = 101. Lo destapo la sonda de
`scripts/categorias_del_grafo.py`, que pregunta al entorno de Lean nombre por
nombre (`env.find?`, y `env.isNamespace` para distinguir los namespaces) y no
depende de contar errores.

Por eso ya no compila nada: lee lo que dejo esa sonda en
`data/categorias_del_grafo.json`, que comprueba en la misma carga de Mathlib
todos los nombres que el grafo ofrece. Una sola fuente de verdad para «existe».

    python -m scripts.categorias_del_grafo     # si la sonda no esta al dia
    python scripts/verificar_nombres_generados.py
"""
import argparse
import collections
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONDA = os.path.join(RAIZ, "data", "categorias_del_grafo.json")
SALIDA = os.path.join(RAIZ, "data", "nombres_generados_verificados.json")


def main(_):
    from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    from nucleo.graph.huella import mathlib_fijada

    sonda = json.load(io.open(SONDA, encoding="utf-8"))
    if sonda.get("mathlib") != mathlib_fijada():
        print("la sonda es de otra Mathlib: python -m scripts.categorias_del_grafo")
        return 1
    clase = {n: v.get("clase") for n, v in sonda["sondeo"].items()}

    por_nodo = {n.id: list(getattr(n, "nombres", None) or [])
                for n in NODOS_MATHLIB}
    nombres = sorted({x for v in por_nodo.values() for x in v})
    sin_sondear = [n for n in nombres if n not in clase]
    if sin_sondear:
        print("la sonda no ha visto %d nombres (%s): "
              "python -m scripts.categorias_del_grafo"
              % (len(sin_sondear), sin_sondear[:5]))
        return 1

    validos = [n for n in nombres
               if clase[n] not in ("falta", "namespace", "error")]
    namespaces = [n for n in nombres if clase[n] == "namespace"]
    inexistentes = [n for n in nombres if clase[n] in ("falta", "error")]

    print("nodos: %d · nombres distintos: %d" % (len(por_nodo), len(nombres)))
    print("=" * 62)
    print("  existen como termino : %3d de %d = %.1f %%"
          % (len(validos), len(nombres), 100.0 * len(validos) / len(nombres)))
    print("  son solo NAMESPACE   : %3d  (agrupan, no son un termino)"
          % len(namespaces))
    print("  no existen           : %3d" % len(inexistentes))
    print("  por clase: %s" % dict(collections.Counter(clase[n] for n in validos)))

    sin_ninguno, con_todos = [], 0
    for nid, ns in sorted(por_nodo.items()):
        if not ns:
            continue
        ok = [x for x in ns if x in validos]
        if not ok:
            sin_ninguno.append(nid)
        elif len(ok) == len(ns):
            con_todos += 1
    print("\n  nodos con TODOS sus nombres validos : %d de %d"
          % (con_todos, len(por_nodo)))
    print("  nodos que se quedan SIN NINGUNO     : %d" % len(sin_ninguno))

    json.dump({"nombres": len(nombres), "validos": validos,
               "namespaces": namespaces, "inexistentes": inexistentes,
               "nodos_sin_ningun_nombre": sin_ninguno,
               "mathlib": sonda.get("mathlib"),
               "fuente": "data/categorias_del_grafo.json (%s)" % sonda.get("fecha")},
              io.open(SALIDA, "w", encoding="utf-8"), indent=1,
              ensure_ascii=False)
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    a = ap.parse_args()
    sys.exit(main(a))
