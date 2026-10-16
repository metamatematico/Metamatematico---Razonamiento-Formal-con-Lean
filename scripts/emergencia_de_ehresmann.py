# -*- coding: utf-8 -*-
"""La emergencia de Ehresmann sobre todo el grafo, con cada declaración y su nulo.

QUÉ SE MIDE
-----------
Con el motor de `nucleo/graph/multiplicidad_declarada.py` —clusters como en
`MultiplicidadDeclarada.lean`, enlaces simples y complejos, orden con el
teorema de reducción—, tres declaraciones de qué es una descomposición:

  * colímites de cada orden: los patrones que el preorden de estudio y el de
    Lean reconocen como colímites (la forma que impuso la maquinaria delgada);
  * predecesores: cada concepto es colímite de sus predecesores en cada
    lectura (la forma que impusimos nosotros), sin ciclos respecto de Lean;
  * decididas por Lean: los predecesores certificados y las construcciones
    que Mathlib demuestra equivalentes (`data/construcciones.json`), con K
    hecha solo de aristas certificadas.

EMERGENTE es lo que Ehresmann llama así: orden >= 2 porque un enlace COMPLEJO
impide aplanar. Un orden alto que bloquea un enlace que nada explica va aparte.

EL NULO, ESCRITO ANTES DE MIRAR (03-10-2026): para la declaración por
predecesores se reasigna al azar la lectura de cada flecha a mano —DEPENDENCY o
STUDY—, conservando cuántas hay de cada una; 40 réplicas, semilla 20261004. El
reparto real «aporta» si sus enlaces complejos superan el percentil 95.

    python -m scripts.emergencia_de_ehresmann            # ~2 min, sin Lean ni API
"""
from __future__ import annotations

import collections
import copy
import io
import json
import logging
import os
import random
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

SALIDA = RAIZ + "/data/emergencia.json"
SEMILLA, REPLICAS = 20261004, 40


def _copia(g, admite=lambda m: True, tipos=None):
    from nucleo.graph.category import SkillCategory
    from nucleo.types import MorphismType as MT
    v = SkillCategory(name=g.name)
    for s in g.skills:
        v.add_skill(copy.deepcopy(s))
    for m in g.morphisms:
        if m.morphism_type == MT.IDENTITY or not admite(m):
            continue
        v.add_morphism(m.source_id, m.target_id, (tipos or {}).get(m.id, m.morphism_type),
                       weight=m.weight, metadata=dict(m.metadata or {}))
    return v


def sin_ciclos(g, ds):
    """Fuera la descomposición con una componente POR ENCIMA de su ápice en el
    orden de Lean: una jerarquía de colímites tiene que estar bien fundada."""
    from nucleo.graph.category import SkillCategory as SC
    return [d for d in ds
            if not any(c in g.reachable_from(d.apice, SC.LEAN_ORDER) for c in d.componentes)]


def resumen(an) -> dict:
    return {"descomposiciones": len(an.descomposiciones),
            "apices": len({d.apice for d in an.descomposiciones}),
            "multifaceticos": sorted(an.multifaceticos),
            "simples": len(an.simples),
            "complejos": [list(t[:3]) for t in an.complejos],
            "emergentes": dict(sorted(an.emergentes.items())),
            "bloqueados_sin_explicar": dict(sorted(an.bloqueados_sin_explicar.items())),
            # K corta las firmas cuando una construcción queda en un ciclo del
            # carcaj: entonces lo de arriba vale hasta MAX_CONSTRUCCIONES y no
            # está certificado. Hasta el 15-10-2026 no salía de `analizar`.
            "truncado": an.truncado}


def main() -> int:
    from scripts.verdad_en_lean import cargar_grafo
    from scripts.forma_sobre_verdad import niveles
    from nucleo.graph import multiplicidad_declarada as md
    from nucleo.graph.category import SkillCategory as SC
    from nucleo.graph.huella import huella
    from nucleo.types import MorphismType as MT

    t0 = time.time()
    g = cargar_grafo()
    out = {"grafo": huella(g), "fecha": time.strftime("%Y-%m-%d"), "declaraciones": {}}
    # las aristas cuya construcción distingue caminos en K, y el tope de
    # construcciones por firma: el README las lee de aquí, no las escribe
    out["aristas_de_construccion"] = sum(
        1 for m in g.morphisms if m.morphism_type != MT.IDENTITY and md.firma_de(m))
    out["max_construcciones"] = md.MAX_CONSTRUCCIONES

    # 1 · colímites de cada orden
    col, _ = md.descomposiciones_declaradas(g)
    out["declaraciones"]["colimites de cada orden"] = resumen(md.analizar(g, col))

    # 2 · predecesores, y su nulo
    pre = sin_ciclos(g, md.descomposiciones_por_predecesores(g, "orden"))
    an_pre = md.analizar(g, pre)
    out["declaraciones"]["predecesores"] = resumen(an_pre)
    prer = [m for m in g.morphisms
            if m.morphism_type == MT.STUDY
            or (m.morphism_type == MT.DEPENDENCY
                and (m.metadata or {}).get("construccion") not in ("jerarquia", "cobertura"))]
    tipos = [m.morphism_type for m in prer]
    rnd = random.Random(SEMILLA)
    nulo = []
    for _r in range(REPLICAS):
        t = tipos[:]
        rnd.shuffle(t)
        gn = _copia(g, tipos={m.id: tt for m, tt in zip(prer, t)})
        an = md.analizar(gn, sin_ciclos(gn, md.descomposiciones_por_predecesores(gn, "orden")))
        nulo.append((len(an.complejos), len(an.emergentes), len(an.bloqueados_sin_explicar)))
    p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]           # noqa: E731
    med = lambda xs: sorted(xs)[len(xs) // 2]                        # noqa: E731
    cx = [x[0] for x in nulo]
    out["declaraciones"]["predecesores"]["nulo"] = {
        "replicas": len(nulo), "semilla": SEMILLA,
        "complejos": {"mediana": med(cx), "p95": p95(cx)},
        "emergentes": {"mediana": med([x[1] for x in nulo]), "p95": p95([x[1] for x in nulo])},
        "bloqueados": {"mediana": med([x[2] for x in nulo]), "p95": p95([x[2] for x in nulo])},
        "aporta": len(an_pre.complejos) > p95(cx)}

    # 3 · decididas por Lean
    inf = json.load(io.open(RAIZ + "/data/verdad.json", encoding="utf-8"))
    cert = niveles(inf)["con teorema"]
    gc = _copia(g, admite=lambda m: m.morphism_type == MT.DEPENDENCY
                and (m.source_id, m.target_id) in cert)
    cons = json.load(io.open(RAIZ + "/data/construcciones.json", encoding="utf-8"))
    lean = [md.Descomposicion(c, "lean", tuple(sorted(x["componentes"])),
                              md._enlaces_del_orden(gc, tuple(sorted(x["componentes"])),
                                                    SC.LEAN_ORDER))
            for c, lista in cons["descomposiciones"].items() for x in lista]
    r = resumen(md.analizar(g, lean, md.CategoriaDeFirmas(gc)))
    r["testigos_multifaceticos"] = {
        c: sorted({t for p in pares for t in p["testigos_desde"] + p["testigos_hasta"]})
        for c, pares in cons.get("multifaceticos", {}).items()}
    out["declaraciones"]["decididas por Lean"] = r

    for nombre, d in out["declaraciones"].items():
        print("%-26s descomp %3d · multifacéticos %s · complejos %d · emergentes %d · "
              "bloqueados sin explicar %d%s" % (nombre, d["descomposiciones"], d["multifaceticos"],
                                                 len(d["complejos"]), len(d["emergentes"]),
                                                 len(d["bloqueados_sin_explicar"]),
                                                 " · K CORTADA en %d construcciones"
                                                 % md.MAX_CONSTRUCCIONES if d["truncado"] else ""))
    nu = out["declaraciones"]["predecesores"]["nulo"]
    print("nulo de predecesores: complejos mediana %d, p95 %d -> %s"
          % (nu["complejos"]["mediana"], nu["complejos"]["p95"],
             "aporta" if nu["aporta"] else "no se distingue del reparto al azar"))
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
