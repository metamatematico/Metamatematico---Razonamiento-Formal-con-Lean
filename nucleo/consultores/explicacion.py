# -*- coding: utf-8 -*-
"""El rastro de un candidato de Consultores Avanzados, para el alumno.

QUÉ HACE ESTE CAMINO, DICHO ENTERO (15-11-2026)
-----------------------------------------------
Es otro camino que el del chat, y el panel tiene que decir cuál:

    1. UNA llamada al modelo con unas instrucciones fijas
       (`master_prompt.py`) y la pregunta tal como se escribió: sin traducir,
       sin el grafo de conceptos y sin nombres de Mathlib comprobados.
    2. Lean compila el `.lean` de cada candidato (`check_code`, el mismo
       verificador del chat: exige un teorema y audita los axiomas). No hay
       rondas de reparación con el error de Lean, ni la cascada de tácticas,
       ni las comprobaciones de «vacuo» y «refutado».
    3. Los candidatos se ordenan con una fórmula fija (`artifacts.py`).

Lo que sí se puede llevar al grafo es lo que Lean dijo que usó cada
candidato: las mismas dos reglas exactas del chat (`codificacion.decodificar`)
y el mismo rastro en Mathlib. Eso es lo que este módulo prepara, con la misma
forma que el rastro del chat, para que el panel y el informe en PDF sirvan
igual.
"""
from __future__ import annotations

from typing import Optional

#: lo que contestó Lean -> (clave del veredicto en el informe, frase)
ESTADOS = {
    "SUCCESS": ("lean_acepta", "Lean compiló el candidato contra Mathlib y lo aceptó, sin "
                "huecos. En este camino no se comprueba además si el enunciado es vacío "
                "o es la negación de lo pedido, como sí hace el chat."),
    "SORRY": ("lean_sorry", "el candidato compila, pero deja al menos un `sorry`: un "
              "paso que se da por bueno sin demostrarlo."),
    "ERROR": ("lean_rechaza", "Lean rechazó el candidato: el código no compila tal como "
              "lo escribió el modelo, y en este camino no hay rondas de reparación."),
    "SIN_LLEGAR": ("sin_llegar", "el sistema no llegó a mandar el candidato a Lean, y en este "
                   "camino no hay rondas de reparación."),
    "TIMEOUT": ("timeout", "Lean no terminó dentro del límite de tiempo."),
    "NOT_AVAILABLE": ("sin_entorno", "no hay un Lean instalado con el que comprobar."),
}


def _paso(clave: str, titulo: str, detalle: str = "", items=None, respaldo: str = "") -> dict:
    return {"clave": clave, "titulo": titulo, "detalle": detalle,
            "items": list(items or []), "respaldo": respaldo}


def explicacion_del_candidato(nucleo, result, rc, n_candidatos: Optional[int] = None) -> dict:
    """El dict de explicabilidad de un candidato, con la forma del chat
    (`Explicacion.a_dict`): pasos, grafos y entrada."""
    from nucleo.graph import codificacion as cod
    from nucleo.explicabilidad import _paso_decodificado

    cand, m = rc.candidate, rc.metrics
    n = n_candidatos or len(getattr(result, "ranked_candidates", []) or []) or 1
    crudo = getattr(cand, "lean_constantes", None) or {}
    deco = (cod.decodificar(crudo) if crudo
            else {"disponible": False,
                  "motivo": "Lean no llegó a decir qué usó este candidato"})

    pasos = []
    spec = getattr(result, "spec", None)
    items = []
    tipo = getattr(getattr(result, "request_type", None), "value", "") or ""
    if tipo:
        items.append("el modelo clasificó la petición como «%s»" % tipo)
    if spec is not None and getattr(spec, "enunciado_formal", ""):
        items.append("enunciado formal que propuso: %s" % spec.enunciado_formal[:300])
    if spec is not None and getattr(spec, "mathlib_anchors", None):
        items.append("nombres de Mathlib que el modelo dice usar (dichos por él, sin "
                     "comprobar): %s" % ", ".join(spec.mathlib_anchors[:8]))
    pasos.append(_paso(
        "consultores", "Qué se le pidió al modelo",
        detalle=("una sola llamada al modelo, con unas instrucciones fijas y tu pregunta "
                 "tal como la escribiste, para que escribiera %d %s. En este camino la "
                 "pregunta no se traduce, el modelo no recibe el grafo de conceptos ni "
                 "nombres de Mathlib comprobados, y no hay rondas de reparación con el "
                 "error de Lean: es lo que lo distingue del chat."
                 % (n, "candidato" if n == 1 else "candidatos")),
        items=items))

    sin_llegar = getattr(cand, "sin_llegar_a_lean", False)
    estado = "SIN_LLEGAR" if sin_llegar else (getattr(cand, "lean_status", "") or "")
    clave_v, frase = ESTADOS.get(estado, ("", "este candidato no pasó por Lean."))
    items_lean = []
    if getattr(cand, "lean_errors", None):
        items_lean.append("%s: %s" % ("el motivo" if sin_llegar else "lo primero que dijo Lean",
                                      " ".join(cand.lean_errors[0].split())[:400]))
    pasos.append(_paso(
        "lean", "Qué dijo Lean de este candidato",
        detalle=frase[:1].upper() + frase[1:], items=items_lean,
        respaldo=("el verificador es el mismo del chat: exige que haya un teorema y "
                  "rechaza un `axiom` propio, así que compilar un fichero sin teorema "
                  "no cuenta; y no compila lo que ejecutaría algo en este ordenador")))

    p = _paso_decodificado(deco, [])
    pasos.append({"clave": p.clave, "titulo": p.titulo, "detalle": p.detalle,
                  "items": p.items, "respaldo": p.respaldo})

    pasos.append(_paso(
        "orden", "Cómo se ordenaron los candidatos",
        detalle=("con una fórmula fija escrita en el código, no medida contra un nulo: "
                 "0,25 × sintaxis + 0,15 × proporción de imports de Mathlib + 0,10 × "
                 "brevedad + 0,25 × completitud + 0,25 × lo que dijo Lean (1 sin "
                 "huecos, 0,5 con `sorry`, 0 si no compila). Este candidato quedó el "
                 "%d.º de %d." % (rc.rank, n)),
        items=["puntuación total %.2f · completitud %.0f %% · Lean %.2f"
               % (m.total_score, 100 * m.completeness, m.lean_score)]))

    grafos = {}
    try:
        grafos = nucleo.grafos_de_la_consulta(None, deco)
    except Exception:                                           # noqa: BLE001
        grafos = {}
    query = getattr(result, "query", "") or ""
    return {
        "pasos": pasos, "apagadas": [], "coste": {"llamada al modelo": 1,
                                                  "compilado de Lean": n},
        "dibujo": "", "grafos": grafos,
        "entrada": {"original": query, "leida": query, "traducida": False,
                    "lectura": "", "area": ""},
        "veredicto": clave_v,
    }
