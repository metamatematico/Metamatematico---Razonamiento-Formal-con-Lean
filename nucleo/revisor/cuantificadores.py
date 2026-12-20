# -*- coding: utf-8 -*-
"""El orden de los «para todo» y los «existe»: lo que el texto llama constante y en Lean
puede cambiar (19-12-2026).

POR QUÉ
-------
«|a_n| ≤ C, con C una constante independiente de n» puede quedar en Lean como
`∃ C, |a n| ≤ C`, con `n` fijada antes: C se elige DESPUÉS de n y puede depender de ella, que
es justo lo que el texto niega. Así escrito es trivial (C = |a n|), y el paso salía «se sigue».
`∀ n, ∃ C` y `∃ C, ∀ n` se parecen tanto que es el error de traducción más fácil de no ver.

QUÉ HACE
--------
Compara dos cosas que están a la vista, sin modelo: lo que dice el texto («constante», «cota
uniforme», «independiente de n», «no depende de n») y qué nombra, en Lean, lo que se afirma del
número que «existe»: lo que va declarado antes puede cambiarlo. Es un aviso para comparar; salvo
que el texto diga de qué no depende: entonces lo escrito en Lean dice MENOS que el texto, y ni el
paso sale «se sigue», ni la prueba «bien hecha», ni el enunciado «verdadero».

«Uniformemente continua» no cuenta: ahí δ depende de ε con razón. Medido el 19-12-2026 en las
revisiones grabadas: 7 avisos en 158, los 7 ciertos al leerlos. Los casos de respuesta conocida,
en `tests/test_revisor_cuantificadores.py`.
"""
from __future__ import annotations

import re

from nucleo.revisor.formal import (_a_nivel_cero, _sin_parentesis, da_nombre, ligadas,
                                   menciona)

_NO_DEPENDE = re.compile(
    r"(?:independientes?\s+de|no\s+depende[n]?\s+(?:de|del)|sin\s+depender\s+de|"
    r"independent(?:ly)?\s+of|(?:does|do)\s+not\s+depend\s+on|not\s+depending\s+on)"
    r"\s+([^.;:,()]{1,60})", re.I)
#: «no constante», «eventualmente constante» no hablan de una cota
_CONSTANTE = re.compile(
    r"(?<!no )(?<!non)(?<!non-)(?<!eventualmente )(?<!eventually )\b(?:constantes?|constants?)\b|"
    r"\bcotas?\s+uniformes?|\buniform(?:ly)?\s+bound|\bbounded\s+uniformly|"
    r"\buniformemente\s+acotad|\bacotad[oa]s?\s+uniformemente", re.I)
_NUMERO = {"ℕ", "ℤ", "ℚ", "ℝ", "ℝ≥0", "ℝ≥0∞", "ℕ+", "NNReal", "ENNReal", "Nat", "Int", "Real"}
#: lo que vuelve a ligar una letra dentro de una fórmula
_LIGA = re.compile(r"(?:[∀∃λ∑∏⨆⨅]|\bfun\b)\s*([^,↦=⟨]{1,80}?)(?:,|↦|=>)")


def existenciales(prop: str, delante=()) -> list:
    """[(lo que liga, lo que dice de ello, lo ligado antes)] de cada «existe» que AFIRMA
    `prop`, también los que van dentro de un «y»."""
    s, delante = _sin_parentesis(" ".join((prop or "").split())), list(delante)
    while True:
        sep = "," if s.startswith("∀") else "→"
        cabeza, *detras = _a_nivel_cero(s, sep)
        if not detras or (sep == "→" and any(
                _a_nivel_cero(cabeza, b)[1:] for b in ("∀", "∃", "λ"))):
            break
        if sep == ",":
            delante += ligadas(cabeza)
        s = _sin_parentesis(sep.join(detras))
    if s.startswith("∃"):
        cabeza, *detras = _a_nivel_cero(s, ",")
        cuerpo = ",".join(detras).strip()
        return ([(ligadas(cabeza), cuerpo, delante)]
                + (existenciales(cuerpo, delante) if cuerpo.startswith("∃") else [])
                if cuerpo else [])
    piezas = _a_nivel_cero(s, "∧")
    return [x for p in piezas for x in existenciales(p, delante)] if len(piezas) > 1 else []


def que_puede_cambiar(texto: str, prop: str, declaradas=()) -> list:
    """[(C, [de qué puede depender], ¿lo niega el texto?)]. `declaradas`: [(nombre, tipo)] de
    lo que la declaración tiene delante. Si el texto nombra de qué no depende, solo se mira eso."""
    niega = _NO_DEPENDE.findall(texto or "")
    habla = bool(_CONSTANTE.search(texto or ""))
    if not niega and not habla:
        return []
    out = []
    for suyas, cuerpo, delante in existenciales(prop):
        numeros = [n for n, t in suyas if t in _NUMERO or not t]
        if not numeros:
            continue
        antes = {**dict(declaradas), **dict(delante)}
        dentro = {n for m in _LIGA.findall(cuerpo) for n in re.findall(r"[^\s():,<>≤≥∈=]+", m)}
        puede = [n for n in antes
                 if n not in numeros and n not in dentro and menciona(cuerpo, n)]
        negadas = [n for n in antes if any(menciona(x, n) for x in niega)]
        de = [n for n in puede if (n in negadas if negadas else habla and antes[n] in _NUMERO)]
        if de:
            out.append((numeros[0], de, bool(negadas)))
    return out


def de_la_prueba(lect, f) -> dict:
    """{id del paso, o «conclusión»: lo de `que_puede_cambiar`} de una prueba ya formalizada."""
    def _tipada(v):
        return v.nombre, " ".join((v.tipo or "").split())
    antes = [_tipada(v) for v in f.variables]
    out = {}

    def mira(k, texto, prop):
        if not da_nombre(prop):             # `∃ C, C = 2 * n`: de qué depende está a la vista
            xs = que_puede_cambiar(texto, prop, antes)
            if xs:
                out[k] = xs
    mira("conclusión", lect.conclusion, f.conclusion)
    for p in lect.pasos:
        for i, hecho in enumerate(p.hechos, 1):
            razon = f.pasos.get("%s.r%d" % (p.id, i))
            if razon is not None:
                mira(razon.id, hecho, razon.prop)
        pf = f.pasos.get(p.id)
        if pf is None:
            continue
        nuevas = [_tipada(v) for v in pf.nuevas]
        if p.clase not in ("supone", "define"):
            mira(p.id, "%s. %s" % (p.cita, p.afirma),
                 ("∃ %s, " % " ".join("(%s : %s)" % x for x in nuevas) if nuevas else "")
                 + (pf.prop or ""))
        antes += nuevas
    return out


def las_que_niega(lect, f) -> dict:
    """De `de_la_prueba`, solo los casos en que el TEXTO dice que no depende."""
    suyas = {k: [x for x in xs if x[2]] for k, xs in de_la_prueba(lect, f).items()}
    return {k: xs for k, xs in suyas.items() if xs}


def _y(xs) -> str:
    xs = list(xs)[:4]
    return "%s y %s" % (", ".join(xs[:-1]), xs[-1]) if len(xs) > 1 else "".join(xs)


def en_palabras(casos: list, de_quien: str = "tu texto", minuscula: bool = False) -> str:
    """Lo de un paso, en una o varias frases (`minuscula`: si va dentro de otra)."""
    out = []
    for C, de, niega in casos:
        cual = _y(de)
        out.append(
            "%s dice que no depende de %s, y en Lean %s se elige después y puede depender: eso no "
            "está comprobado" % (de_quien, cual, C) if niega else
            "en Lean, %s se elige después de %s y puede cambiar con %s: si en %s es la misma "
            "constante para todos, eso no está comprobado"
            % (C, cual, "ello" if len(de) > 1 else cual, de_quien))
    return ". ".join(x if minuscula and not i else x[:1].upper() + x[1:]
                     for i, x in enumerate(out))
