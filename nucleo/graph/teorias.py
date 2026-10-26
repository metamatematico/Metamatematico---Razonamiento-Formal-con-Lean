# -*- coding: utf-8 -*-
"""La teoría de cada concepto del carcaj: sus axiomas, su firma y sus teoremas.

Un concepto del carcaj se denota por constantes de Lean; cuando una es una
clase o una estructura, Lean sabe su teoría. La calcula
`MetamathProver/Verdad/Teorias.lean` (vía `scripts/teorias_en_lean.py`) y queda
en `data/teorias.json`:

    axiomas      las proposiciones de la clase que Mathlib no cierra por
                 reflexividad: para `Group`, `mul_assoc`, `one_mul`, `mul_one`
                 e `inv_mul_cancel`, cada uno con su enunciado y la clase de la
                 que viene. `AxiomasCertificados.lean` los vuelve a comprobar
                 en cada `lake build`
    operaciones  los datos de la firma que no son derivados: `mul`, `one`, `inv`
    enunciados   si el ancla es un teorema, su enunciado: los axiomas de ZFC son,
                 en Mathlib, teoremas sobre el modelo `ZFSet`
    teoremas     recuentos: la fibra (enunciado que menciona el ancla), los de
                 la teoría (hipótesis `[Group G]`: valen en todo modelo) y la
                 palabra con que los declaró Mathlib —`theorem`, `lemma`,
                 `alias` o generados por un atributo—. Lean no distingue lema
                 de teorema, y corolario no existe: los «corolarios» son los
                 que su docstring llama así

La lista entera de teoremas está en `cache/teorias/teoremas.tsv.gz`, que no se
versiona (ocupa ~7 MB); si falta, `teoremas()` devuelve None y la regenera
`python -m scripts.teorias_en_lean`.
"""
from __future__ import annotations

import functools
import gzip
import io
import json
import os
from typing import Optional

from nucleo.rutas import RAIZ, dato

TABLA = os.path.join(str(RAIZ), "cache", "teorias", "teoremas.tsv.gz")


@functools.lru_cache(maxsize=1)
def _datos() -> dict:
    p = dato("teorias.json")
    if not p.exists():
        return {}
    return json.load(io.open(p, encoding="utf-8"))


def teoria(cid: str) -> Optional[dict]:
    """La teoría del concepto `cid`, o None si no tiene denotación en Lean."""
    return (_datos().get("por_concepto") or {}).get(cid)


def axiomas(cid: str) -> list:
    """Los axiomas de `cid`: [{ancla, campo, enunciado, viene_de[, se_intenta_con]}]."""
    return (teoria(cid) or {}).get("axiomas", [])


def teoremas(cid: str, solo_teoria: bool = False) -> Optional[list]:
    """Los teoremas de la fibra de `cid` —o solo los de su teoría— con la
    palabra de Mathlib, su docstring (0 no, 1 sí, 2 dice «corollary») y su
    módulo. None si la tabla no está."""
    if not os.path.exists(TABLA):
        return None
    out = []
    with gzip.open(TABLA, "rt", encoding="utf-8") as fh:
        next(fh)
        for linea in fh:
            n, p, doc, mod, fibra, de_la_teoria = linea.rstrip("\n").split("\t")
            if cid in (de_la_teoria if solo_teoria else fibra).split(","):
                out.append({"teorema": n, "palabra": p, "doc": int(doc), "modulo": mod})
    return out
