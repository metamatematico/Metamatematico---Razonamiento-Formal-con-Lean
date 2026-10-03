# -*- coding: utf-8 -*-
"""La cadena de una prueba, paso a paso: dos leyes de De Morgan.

Muestra lo que `nucleo/lean/cadena.py` puede enseñar al alumno sobre una prueba
ya verificada: cada paso con lo que se tenía, lo que hizo, el hecho de la
biblioteca que usó con su enunciado, lo que quedó, y si razonó clásicamente.

Las dos leyes están escogidas por la frontera que el alumno tiene que ver: en
la narrativa de conjuntos las dos valen igual; en Lean, `(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ`
se demuestra sin el tercero excluido y `(A ∩ B)ᶜ = Aᶜ ∪ Bᶜ` lo necesita: para
saber de qué lado cae `x` hay que decidir si `x ∈ A`.

    python -m scripts.cadena_de_la_prueba      # ~2 min: carga Mathlib una vez
"""
from __future__ import annotations

import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
SALIDA = RAIZ + "/data/cadena_ejemplo.json"

EJEMPLOS = {
    "de_morgan_union": """theorem de_morgan_union {α : Type} (A B : Set α) :
    (A ∪ B)ᶜ = Aᶜ ∩ Bᶜ := by
  ext x
  simp only [Set.mem_compl_iff, Set.mem_union, Set.mem_inter_iff]
  constructor
  · intro h
    exact ⟨fun ha => h (Or.inl ha), fun hb => h (Or.inr hb)⟩
  · rintro ⟨ha, hb⟩ (h | h)
    · exact ha h
    · exact hb h""",
    "de_morgan_inter": """theorem de_morgan_inter {α : Type} (A B : Set α) :
    (A ∩ B)ᶜ = Aᶜ ∪ Bᶜ := by
  ext x
  simp only [Set.mem_compl_iff, Set.mem_inter_iff, Set.mem_union]
  constructor
  · intro h
    by_cases ha : x ∈ A
    · exact Or.inr (fun hb => h ⟨ha, hb⟩)
    · exact Or.inl ha
  · rintro (ha | hb) ⟨h1, h2⟩
    · exact ha h1
    · exact hb h2""",
}


def main() -> int:
    from nucleo.lean.cadena import cadena, explicar
    from nucleo.lean.sesion import SesionLean
    t0 = time.time()
    res = {}
    with SesionLean() as s:
        env = s.cabecera(["Mathlib"])
        print("cabecera: env %s (%.0f s)" % (env, time.time() - t0))
        for nombre, codigo in EJEMPLOS.items():
            c = cadena(s, codigo, env=env)
            res[nombre] = {"codigo": codigo, **c}
            print("\n=== %s ===\n%s" % (nombre, explicar(c)))
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(
        {"fecha": time.strftime("%Y-%m-%d"), "ejemplos": res}, ensure_ascii=False, indent=1))
    print("\n-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
