# -*- coding: utf-8 -*-
"""El juez de fidelidad: ¿el teorema del código dice lo que se preguntó?

VIVÍA EN `scripts/banco_fidelidad.py`, donde se calibró. Con este prompt,
Haiku 5.5, temperatura 0 y `effort="low"` coincidió con la revisión a mano del
usuario en 17 de 20 (`data/fidelidad_cotejo_2026-10-29.json`), y en los
desacuerdos vale el juez (29-10-2026). Con los fieles es estable; con los
infieles LÍMITE no: con el mismo texto cambió 3 de 14, justo en la
convención de orden de Mathlib y en lo trivial
(`data/estabilidad_del_juez_2026-11-02.json`, 02-11-2026).

Se movió aquí SIN CAMBIAR UNA LETRA (01-11-2026), y los bancos lo importan de
aquí: un juez copiado en dos sitios acaba siendo dos jueces. La huella del
prompt la fija `tests/test_juez_de_fidelidad.py`. La capacidad que lo
llamaba desde el camino servido, `enunciado_primero`, se quitó el 06-11-2026
sin haber llegado a actuar (`data/descartado.json`).
"""
from __future__ import annotations

import json
import re

#: El modelo de la calibración.
MODELO = "claude-haiku-5-5"


JUEZ = """Eres un revisor de formalizaciones matemáticas. Se te da una PREGUNTA en \
lenguaje natural y un CÓDIGO Lean 4 que pretende formalizarla.

Tu única tarea: decir si el teorema del código es LA MISMA afirmación que la \
pregunta pide, o si formaliza otra cosa.

Ejemplos de INFIEL:
- la pregunta es «¿cuánto es 127 + 458?» y el teorema habla de vectores ortogonales
- la pregunta pide (a+b)²=a²+2ab+b² y el teorema lo enuncia en espacios normados
- el teorema toma la conclusión como hipótesis (tautología)
- el teorema demuestra un caso particular cuando se pedía el general, o al revés

Ejemplos de FIEL:
- se pide 127+458 y el teorema dice `127 + 458 = 585`
- se pide que √2 es irracional y el teorema dice `Irrational (Real.sqrt 2)`
- el teorema generaliza de forma natural y evidente (ℕ en vez de un número concreto) \
manteniendo exactamente lo que se preguntó

Responde SOLO con un JSON, sin nada más:
{"fiel": true|false, "motivo": "una frase"}"""


def cliente(modelo: str = MODELO, api_key=None):
    """El juez con los ajustes con los que se calibró.

    2048 tokens y no 512: con el pensamiento adaptativo, los tokens de pensar
    cuentan contra el tope, y con 512 el juez se quedó sin dictamen en 8 de 84
    (27-10-2026): pensaba y no llegaba a escribir el JSON.
    """
    from nucleo.llm.client import LLMClient, LLMConfig
    return LLMClient(LLMConfig(model=modelo, temperature=0.0, effort="low",
                               max_tokens=2048, api_key=api_key))


async def juzgar(llm, pregunta, codigo):
    """El juez ve la pregunta y el código. NO ve el veredicto de Lean."""
    if not codigo:
        return None, "sin código que juzgar"
    # Sin historial: un juez que lee sus juicios anteriores ya no es ciego, y
    # cada llamada costaria mas que la anterior (la reparacion, 27-10-2026).
    r = await llm.generate(
        f"PREGUNTA: {pregunta}\n\nCÓDIGO Lean 4:\n```lean\n{codigo}\n```",
        system=JUEZ, sin_historial=True,
    )
    m = re.search(r"\{.*\}", r.content, re.S)
    if not m:
        return None, "el juez no devolvió JSON"
    try:
        d = json.loads(m.group(0))
    except Exception:
        return None, "JSON del juez ilegible"
    # Un JSON sin «fiel», o con un texto, no es un dictamen: `bool()` lo daba
    # por infiel, y entonces se reformulaba (02-11-2026, guardián del camino).
    fiel = d.get("fiel") if isinstance(d, dict) else None
    if isinstance(fiel, str):
        fiel = {"true": True, "false": False}.get(fiel.strip().lower())
    if not isinstance(fiel, bool):
        return None, "el juez no dijo si es fiel"
    return fiel, str(d.get("motivo", ""))[:160]
