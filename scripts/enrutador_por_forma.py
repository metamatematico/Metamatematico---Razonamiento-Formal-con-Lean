# -*- coding: utf-8 -*-
"""El enrutador viejo (palabras dentro del texto) contra el nuevo (la forma del
codigo), sobre prosa que no debe pasar por codigo y codigo que si.

    python -m scripts.enrutador_por_forma

Sin API ni Lean. Escribe data/enrutador_por_forma.json.
"""
from __future__ import annotations

import io
import json
import os
import random
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from nucleo.lean.codigo import trae_codigo_lean                    # noqa: E402
from nucleo.rutas import dato                                      # noqa: E402

BANCO_L0 = "E:/datadeentrenamientovalidacion_test/all_test.jsonl"


#: La regla del co-regulador tactico tal como estaba el 22-10-2026, copiada
#: aqui al retirarlo para que la comparacion se pueda repetir: palabras como
#: SUBCADENAS del texto, con excepciones que mandaban a «responder».
_VIEJO_ASSIST = ['#check', '#eval', '```lean', 'aesop', 'lean', 'linarith',
                 'native_decide', 'norm_num', 'rfl', 'simp', 'sorry']
_VIEJO_FRASES = ['apply tactic', 'código lean', 'decide tactic', 'en lean',
                 'escribe el proof', 'exact tactic', 'formal proof', 'formaliza',
                 'formalize', 'in lean', 'lean 4', 'lean code', 'lean4',
                 'prueba formal', 'ring tactic', 'write the proof']
_VIEJO_EXCEPCIONES = ['como funciona', 'cual es', 'cuando', 'cuál es', 'cuándo',
                      'cómo funciona', 'dame un ejemplo', 'define', 'definición',
                      'definition', 'describe', 'ejemplo', 'example', 'explain',
                      'explica', 'how does', 'intuicion', 'intuición', 'intuition',
                      'por qué', 'porque', 'que es', 'qué es', 'what are',
                      'what is', 'when', 'why']


def _viejo():
    """¿El enrutador viejo mandaba este texto a «asistir»?"""
    def asistir(q):
        q = q.lower()
        if any(f in q for f in _VIEJO_EXCEPCIONES):
            return False
        return any(k in q for k in _VIEJO_ASSIST) or any(f in q for f in _VIEJO_FRASES)
    return asistir


def bancos():
    from scripts.recuperacion_contra_proofnet import cargar
    from scripts import traduccion_apaga_lean as B
    pn = cargar()
    prosa = {
        "proofnet_ingles": [nl for _i, nl, _f in pn],
        "proofnet_espanol": list(json.load(io.open(dato("proofnet_es.json"),
                                                   encoding="utf-8")).values()),
        "consultas_en_espanol": list(max(
            (c for c in vars(B).values() if isinstance(c, (list, tuple)) and c
             and all(isinstance(x, str) for x in c)), key=len)),
        "palabras_trampa": [
            "Demuestra que todo grupo simple de orden 60 es isomorfo a A5",
            "Prove that every finite boolean ring is commutative",
            "Simplifica la expresión (x^2-1)/(x-1)",
            "Demuestra que el complejo simplicial es contráctil",
            "Calcula el valor de la integral por el método simplex",
            "Dame un ejemplo de grupo no abeliano",
            "Prove the following lemma: every group of prime order is cyclic.",
            "For example (see below), let x := 2 and compute x^2.",
            "Enuncia el lema de Zorn"],
    }
    if os.path.exists(BANCO_L0):
        filas = [json.loads(l) for l in io.open(BANCO_L0, encoding="utf-8")]
        textos = [f.get("problem") for f in filas if f.get("problem")]
        prosa["banco_L0_muestra"] = random.Random(20261022).sample(
            textos, min(2000, len(textos)))
    # data/lean_examples.json: por area, cada uno con su enunciado Lean, sus
    # tacticas y el problema en lenguaje natural (que va al banco de prosa)
    por_area = json.load(io.open(dato("lean_examples.json"), encoding="utf-8"))
    ejemplos = [e for lista in por_area.values() for e in lista if isinstance(e, dict)]
    mini = [e["statement"].replace("by sorry", "by\n  " + "\n  ".join(e["tactics"]))
            for e in ejemplos if e.get("statement") and e.get("tactics")]
    prosa["leanworkbook_lenguaje_natural"] = [e["nl"] for e in ejemplos if e.get("nl")]
    pegado = [
        "theorem t (n : ℕ) : n + 0 = n := by\n  sorry",
        "```lean\nexample : 2 + 2 = 4 := by norm_num\n```",
        "Ayúdame con esta prueba: example (a b : ℕ) : a + b = b + a := by ring",
        "¿Por qué falla esto?\n\nlemma foo (x : ℝ) (h : 0 < x) : 0 < x ^ 2 := by\n  positivity",
        "#check Nat.Prime",
    ]
    codigo = {
        "proofnet_formal_lean3": [f for _i, _nl, f in pn],
        "leanworkbook_lean4": mini,
        "leanworkbook_con_bloque": ["Verifica esto:\n```lean\n%s\n```" % c for c in mini],
        "leanworkbook_tras_prosa": ["Revisa mi prueba: %s" % c for c in mini],
        "pegado_a_mano": pegado,
    }
    return prosa, codigo


def main() -> int:
    viejo = _viejo()
    prosa, codigo = bancos()
    res = {"prosa_tomada_por_codigo": {}, "codigo_tomado_por_prosa": {}}
    print("%-26s %6s %14s %14s" % ("banco", "n", "viejo: errores", "nuevo: errores"))
    for clave, bancos_, esperado in (("prosa_tomada_por_codigo", prosa, False),
                                     ("codigo_tomado_por_prosa", codigo, True)):
        for nombre, textos in bancos_.items():
            nuevo = sum(1 for t in textos if trae_codigo_lean(t) != esperado)
            v = (sum(1 for t in textos if viejo(t) != esperado) if viejo else None)
            res[clave][nombre] = {"n": len(textos), "viejo": v, "nuevo": nuevo}
            print("%-26s %6d %14s %14d" % (nombre, len(textos),
                                          "-" if v is None else v, nuevo))
    json.dump(res, io.open(dato("enrutador_por_forma.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("-> %s" % dato("enrutador_por_forma.json"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
