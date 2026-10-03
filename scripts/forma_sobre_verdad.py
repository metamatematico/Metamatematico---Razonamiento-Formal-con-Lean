# -*- coding: utf-8 -*-
"""La forma, demostrada en cada orden: qué colímites hay, y el kernel de Lean
lo decide.

Los teoremas de `CategoryFoundations/` demuestran la forma —ser colímite es ser
join en un preorden delgado, el mediador es único— para cualquier grafo. Lo que
el grafo afirma de SUS colímites depende del orden en que se calculan, y desde
el 02-10-2026 hay dos (`nucleo/graph/ordenes.py`):

  * EL ORDEN DE ESTUDIO, el del sistema: dependencias de Lean, especializaciones
    y flechas de estudio. Sus colímites son hechos de navegación —dónde
    convergen las rutas de estudio—, y el kernel los confirma como colímites
    DE ESE ORDEN.
  * EL ORDEN DE LEAN: sin flechas de estudio. Sus colímites se calculan en él,
    no se heredan del otro, y el kernel los confirma; los que además siguen
    siéndolo con solo lo que Lean certifica son forma y verdad a la vez.

Y, como antes, los del orden de estudio en tres niveles de verdad —el orden
restringido a lo que Lean certifica—: ESTRICTA (`afirma` y `pertenece`), CON
GRANO (además `afirma_grano`) y CON TEOREMA (además `afirma_teorema`).

A cada colímite que se afirma se le pide al KERNEL con `decide`
—`verify_colimit_in_lean`, sin `import Mathlib`—. `True` es «el kernel lo
comprobó», `False` «lo refutó» y `None` «no se sabe»: un fallo del instrumento
no se lee como resultado.

    python -m scripts.forma_sobre_verdad
"""
from __future__ import annotations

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
VERDAD = RAIZ + "/data/verdad.json"
SALIDA = RAIZ + "/data/forma_sobre_verdad.json"


def niveles(inf: dict) -> dict:
    """Las aristas que certifica cada nivel de verdad."""
    from scripts.verdad_en_lean import granos_certificables, teoremas_certificables
    estricta = {(f["de"], f["a"]) for f in inf["flechas"]
                if f["veredicto"] == "verdadera"
                or f.get("pertenencia", {}).get("veredicto") == "verdadera"}
    grano = estricta | {(f["de"], f["a"]) for f in granos_certificables(inf)}
    teorema = grano | {(f["de"], f["a"]) for f in teoremas_certificables(inf)}
    return {"estricta": estricta, "con grano": grano, "con teorema": teorema}


def main() -> int:
    import networkx as nx
    from nucleo.core import Nucleo
    from nucleo.graph import ordenes
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import desajuste, huella
    from nucleo.graph.lean_proof_generator import verify_colimit_in_lean

    t0 = time.time()
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    inf = json.load(io.open(VERDAD, encoding="utf-8"))
    d = desajuste(inf.get("grafo"), huella(g))
    if d:
        raise SystemExit("data/verdad.json es de otro grafo (%s)" % d)

    nodos = [s.id for s in g.skills]
    estudio = ordenes.colimites(g)
    lean = ordenes.colimites(ordenes.vista_de_lean(g))
    orden_estudio = {(m.source_id, m.target_id) for m in g.morphisms
                     if g.en_orden(m, SkillCategory.ORDER_MORPHISMS)}
    orden_lean = {(m.source_id, m.target_id) for m in g.morphisms
                  if g.en_orden(m, SkillCategory.LEAN_ORDER)}

    def grafo(aristas):
        G = nx.DiGraph()
        G.add_nodes_from(nodos)
        G.add_edges_from(aristas)
        return G

    def es_colimite(G, comp, apex) -> bool:
        alc = lambda u: nx.descendants(G, u) | {u}           # noqa: E731
        if not all(apex in alc(c) for c in comp):
            return False
        cotas = set.intersection(*[alc(c) for c in comp])
        return all(u in alc(apex) for u in cotas)

    def al_kernel(nombre, aristas, colimites) -> dict:
        """Los que son colímite en `aristas`, preguntados uno a uno al kernel."""
        G = grafo(aristas)
        filas = []
        for comp, apex in colimites:
            comp = list(comp)
            if not es_colimite(G, comp, apex):
                continue
            # al kernel le viaja el ORDEN DELGADO —el cierre desde el diagrama
            # y el ápice—, no las aristas: es lo que decide Python, y con
            # aristas directas el enunciado de Lean decidía otra cosa (ver
            # `ColimitBuilder.verificar_con_lean`)
            cierre = sorted({(s, t) for s in set(comp) | {apex}
                             for t in nx.descendants(G, s)})
            r = verify_colimit_in_lean(diagram_ids=comp, apex_id=apex, all_skill_ids=nodos,
                                       morphisms=cierre, timeout=300)
            filas.append({"apice": apex, "componentes": comp, "kernel": r["verified"]})
            print("  %-18s %-28s %-58s kernel: %s" % (nombre, apex, ", ".join(comp), r["verified"]))
        out = {"aristas": len(aristas), "colimites": filas, "siguen": len(filas),
               "kernel_confirma": sum(1 for f in filas if f["kernel"] is True)}
        print("%s: %d aristas · %d colímites · el kernel confirma %d"
              % (nombre, len(aristas), len(filas), out["kernel_confirma"]))
        return out

    certificadas = niveles(inf)
    res_ordenes = {
        "estudio": al_kernel("orden de estudio", orden_estudio, estudio),
        "lean": al_kernel("orden de Lean", orden_lean, lean),
    }
    # los del orden de Lean que siguen siéndolo con solo lo certificado
    lean_cert = al_kernel("Lean, certificado", orden_lean & certificadas["con teorema"], lean)
    # los del orden de estudio sobre lo certificado, en tres niveles
    res_niveles = {nombre: al_kernel("estudio · " + nombre, orden_estudio & cert, estudio)
                   for nombre, cert in certificadas.items()}

    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(
        {"grafo": huella(g), "fecha": time.strftime("%Y-%m-%d"),
         "registrados": len(estudio),
         "colimites_por_orden": {"estudio": len(estudio), "lean": len(lean),
                                 "en_los_dos": len(set(estudio) & set(lean))},
         "ordenes": res_ordenes, "lean_certificado": lean_cert,
         "niveles": res_niveles}, ensure_ascii=False, indent=1))
    print("-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
