# -*- coding: utf-8 -*-
"""Dos construcciones del mismo objeto: los conceptos multifacéticos que decide Lean.

`Verdad/Construcciones.lean` vuelca cada equivalencia y cada caracterización de
Mathlib con los conceptos del grafo que menciona cada lado, por sus anclas. De
ahí salen DESCOMPOSICIONES DECIDIDAS POR LEAN de un concepto c:

  * la DEFINICIONAL: los predecesores de c cuya flecha Lean certifica
    (verdadera, de grano o de teorema; `data/verdad.json`);
  * una POR EQUIVALENCIA por cada declaración `L ≃ R` (o `≌`, `≃+*`...) con c
    en un lado y no en el otro: los conceptos del otro lado. El kernel ya
    aceptó la equivalencia: es una segunda construcción del mismo objeto.

Una descomposición tiene al menos dos componentes —con una sola, el objeto es
esa componente, no un colímite de nada— y ningún nodo de área.

c es MULTIFACÉTICO si tiene dos descomposiciones sin cluster de una a la otra
(`EhresmannLinks.PrincipioDeMultiplicidad`). Como las descomposiciones son
discretas, el cluster existe si y solo si cada componente de la primera
alcanza alguna de la segunda en K, y aquí K es lo que Lean certifica: las
aristas certificadas. La contrapuesta es `sin_cluster_si_no_llega`
(`MultiplicidadDeclarada.lean`).

Las caracterizaciones (`↔`) se cuentan aparte: son dos descripciones de una
propiedad, no dos construcciones de un objeto.

    python -m scripts.construcciones_en_lean            # ~3 min de Lean
    python -m scripts.construcciones_en_lean --reusar   # relee el volcado
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import logging
import os
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

INFORME = RAIZ + "/tmp/construcciones_informe.lean"
VOLCADO = RAIZ + "/tmp/construcciones.tsv"
SALIDA = RAIZ + "/data/construcciones.json"
MIN_COMPONENTES = 2


def escribir_informe(den: dict) -> None:
    from scripts.verdad_en_lean import _s
    p = ["import Mathlib", "import MetamathProver.Verdad.Construcciones", ""]
    for c in sorted(den):
        if den[c]:
            p.append("denota_si_existe %s [%s]" % (_s(c), ", ".join(_s(n) for n in den[c])))
    p += ["", "#volcar_construcciones %s" % _s(VOLCADO), ""]
    os.makedirs(os.path.dirname(INFORME), exist_ok=True)
    io.open(INFORME, "w", encoding="utf-8").write("\n".join(p))


def leer_volcado() -> list:
    out = []
    for linea in io.open(VOLCADO, encoding="utf-8").read().splitlines():
        partes = linea.split("\t")
        if len(partes) == 10 and partes[0] == "E":
            _e, decl, cabeza, clase, izq, der, cab_i, cab_d, anc_i, anc_d = partes
            out.append({"declaracion": decl, "cabeza": cabeza, "clase": clase,
                        "izquierda": izq.split(","), "derecha": der.split(","),
                        "cabeza_izquierda": cab_i, "cabeza_derecha": cab_d,
                        "anclas_izquierda": [x for x in anc_i.split(",") if x],
                        "anclas_derecha": [x for x in anc_d.split(",") if x]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reusar", action="store_true", help="no correr Lean")
    args = ap.parse_args()

    from scripts.verdad_en_lean import cargar_grafo, correr_lean, denotaciones
    from scripts.forma_sobre_verdad import niveles
    from nucleo.graph import multiplicidad_declarada as md
    from nucleo.graph.category import SkillCategory as SC
    from nucleo.graph.huella import huella
    from nucleo.types import MorphismType as MT

    t0 = time.time()
    g = cargar_grafo()
    inf = json.load(io.open(RAIZ + "/data/verdad.json", encoding="utf-8"))
    ausentes = {(c, n) for c, n in inf.get("ausentes", [])}
    den = {c: [n for n in ns if (c, n) not in ausentes] for c, ns in denotaciones(g).items()}

    if not args.reusar:
        escribir_informe(den)
        cod, salida, seg = correr_lean(INFORME)
        print("informe de Lean: código %d, %.0f s" % (cod, seg))
        if cod != 0 or not os.path.exists(VOLCADO):
            print(salida[-3000:])
            raise SystemExit("Lean no produjo el volcado")
        for linea in salida.splitlines():
            if "construcciones:" in linea:
                print(" ", linea.strip())

    filas = leer_volcado()
    print("equivalencias y caracterizaciones con conceptos distintos a cada lado: %d (%s)"
          % (len(filas), dict(collections.Counter(f["clase"] for f in filas))))

    # ── las descomposiciones decididas por Lean ─────────────────────────────
    cert = niveles(inf)["con teorema"]
    area = {s.id for s in g.skills if (s.metadata or {}).get("sort") == "AREA"}
    certificadas = collections.defaultdict(set)      # c -> predecesores certificados
    for a, b in cert:
        if a not in area and b not in area and a != b:
            certificadas[b].add(a)

    descomps = collections.defaultdict(dict)         # c -> {frozenset(S): [testigos]}
    for c, S in certificadas.items():
        if len(S) >= MIN_COMPONENTES:
            descomps[c].setdefault(frozenset(S), []).append("definicional")
    # LA REGLA, y por qué es estricta. `L ≃ R` identifica dos objetos
    # CONCRETOS, no los conceptos que nombran: que un conjunto de ideales de un
    # cuerpo de números mencione de pasada `MonoidHom` no hace de `group-theory`
    # un colímite de nada. Así que `L ≃ R` es una construcción del concepto `c`
    # solo si la CABEZA de L es un ancla de `c` —L es un objeto de `c`, como
    # `Rep k G` lo es de `representation-theory`—, y la descomposición son los
    # conceptos que denotan las anclas de R, sin `c`, sin áreas, y venidos de
    # al menos dos anclas distintas (una sola ancla compartida por dos
    # conceptos, como `ModuleCat`, es una componente, no dos).
    #
    # Y LOS PORTADORES NO APORTAN COMPONENTE. `Nat` entra en `2 * π` por el
    # numeral y `Set` en `span {a}` por la llave: una coincidencia en ellos no
    # dice que dos conceptos se relacionen (`contrapartes_formales.PORTADORES`,
    # la misma regla). Como CABEZA sí cuentan: `ℝ ≃ ...` construye ℝ.
    from scripts.contrapartes_formales import PORTADORES
    duenos = collections.defaultdict(set)
    for c, ns in den.items():
        for n in ns:
            duenos[n].add(c)
    por_clase = collections.Counter()
    for f in filas:
        for cabeza, anclas_otro in ((f["cabeza_izquierda"], f["anclas_derecha"]),
                                    (f["cabeza_derecha"], f["anclas_izquierda"])):
            for c in sorted(duenos.get(cabeza, ())):
                if c in area:
                    continue
                aporte = {a: {x for x in duenos.get(a, ()) if x != c and x not in area}
                          for a in anclas_otro if a not in PORTADORES}
                aporte = {a: xs for a, xs in aporte.items() if xs}
                S = frozenset().union(*aporte.values()) if aporte else frozenset()
                if len(S) < MIN_COMPONENTES or len(aporte) < 2:
                    continue
                if f["clase"] != "equivalencia":
                    por_clase["caracterizacion"] += 1
                    continue
                descomps[c].setdefault(S, []).append(f["declaracion"])
                por_clase["equivalencia"] += 1
    print("descomposiciones por equivalencia: %d (caracterizaciones que cumplirían la "
          "regla y no cuentan: %d)" % (por_clase["equivalencia"], por_clase["caracterizacion"]))

    # ── K: lo que Lean certifica ────────────────────────────────────────────
    import networkx as nx
    K = nx.DiGraph()
    K.add_edges_from((a, b) for a, b in cert if a not in area and b not in area)
    alc = {}

    def alcanza(x, y):
        if x == y:
            return True
        if x not in alc:
            alc[x] = nx.descendants(K, x) if x in K else set()
        return y in alc[x]

    def cluster(S, T):
        """`MultiplicidadDeclarada.Cluster` para patrones discretos."""
        return all(any(alcanza(x, y) for y in T) for x in S)

    multi = {}
    for c, ds in descomps.items():
        conjuntos = list(ds)
        pares = []
        for S in conjuntos:
            for T in conjuntos:
                if S != T and not cluster(S, T):
                    pares.append({"desde": sorted(S), "testigos_desde": ds[S][:3],
                                  "hasta": sorted(T), "testigos_hasta": ds[T][:3],
                                  "componente_que_no_llega": sorted(
                                      x for x in S if not any(alcanza(x, y) for y in T))})
        if pares:
            multi[c] = pares

    con_dos = {c: ds for c, ds in descomps.items() if len(ds) >= 2}
    print("conceptos con descomposición decidida por Lean: %d · con dos o más: %d"
          % (len(descomps), len(con_dos)))
    print("multifacéticos (dos descomposiciones sin cluster): %d" % len(multi))
    for c, pares in sorted(multi.items()):
        p = pares[0]
        print("  %-26s %s [%s]  ⊬  %s [%s]   no llega: %s"
              % (c, p["desde"], p["testigos_desde"][0], p["hasta"], p["testigos_hasta"][0],
                 p["componente_que_no_llega"]))

    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella(g), "fecha": time.strftime("%Y-%m-%d"),
        "mathlib": inf.get("mathlib", ""),
        "volcado": {"filas": len(filas),
                    "por_clase": dict(collections.Counter(f["clase"] for f in filas))},
        "descomposiciones": {c: [{"componentes": sorted(S), "testigos": t[:5]}
                                 for S, t in ds.items()] for c, ds in sorted(descomps.items())},
        "multifaceticos": multi,
        "aristas_certificadas": K.number_of_edges(),
    }, ensure_ascii=False, indent=1))
    print("-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
