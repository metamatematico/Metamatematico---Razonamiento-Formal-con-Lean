# -*- coding: utf-8 -*-
"""¿El alumno trae codigo Lean, o hace una pregunta? Por la FORMA del texto.

POR QUE EXISTE (22-10-2026). Lo decidia el co-regulador tactico buscando
PALABRAS dentro del texto —`lean`, `sorry`, `simp`, `rfl`…— como subcadenas:
«grupo simple», «anillo booleano», «Simplifica», «simplicial» o «simplex»
pasaban por codigo (12 de los 371 enunciados de ProofNet). Y una lista de
excepciones pensada para «dame un ejemplo» hacia que el codigo escrito con
`example` pasara por pregunta: el modelo lo reescribia en vez de que Lean
verificara lo que el alumno escribio.

Lo que separa el codigo de la prosa no son sus palabras sino su forma: un
bloque ```lean, un comando (`#check`, `#eval`…), o una declaracion —`theorem`,
`lemma`, `example`, `def`…— con su enunciado tipado y su `:=`. Una pregunta no
tiene eso.
"""
from __future__ import annotations

import re

_BLOQUE_LEAN = re.compile(
    r"```[ \t]*lean[ \t]*[0-9]*[^\n]*\n(.*?)(?:```|\Z)", re.S | re.I)
_BLOQUE = re.compile(r"```[^\n]*\n(.*?)(?:```|\Z)", re.S)
#: Donde empieza una declaracion: modificadores y la palabra clave, en
#: minuscula —«Theorem:» en prosa no lo es—, detras de un espacio, un salto o
#: dos puntos («Ayúdame con esta prueba: example (a b : ℕ) …»).
_DECLARACION = re.compile(
    r"(?:^|(?<=[\s:;]))(?:@\[[^\]]*\]\s*)?"
    r"(?:(?:private|protected|noncomputable)\s+)*"
    r"(?P<clave>theorem|lemma|example|def|abbrev|instance)\b")
_COMANDO = re.compile(r"(?m)^[ \t]*#(?:check|eval|print|reduce)\b")
#: Lo que puede ir delante de la declaracion y forma parte del codigo.
_CABECERA = re.compile(
    r"(?m)^[ \t]*(?:import|open|set_option|namespace|variable|universe)\b")


def _declaracion(texto: str):
    """La primera declaracion con forma de codigo, con su `:=` detras y una de
    dos firmas:

      · unos dos puntos de tipo antes del `:=` —`(a b : ℕ) : … :=`—. «For
        example (see below), let x := 2» tiene la palabra y el `:=`, pero no
        enunciado;
      · o, salvo en `example`, un NOMBRE pegado a la palabra clave. Codigo
        roto sigue siendo codigo: 13 de los 240 enunciados de Lean Workbook
        no llevan los dos puntos —`theorem t (Nat.choose 9 2) = 36 := …`— y
        lo que toca es que Lean diga que esta mal, no que el modelo lo
        reescriba.
    """
    for m in _DECLARACION.finditer(texto):
        resto = texto[m.end():]
        fin = resto.find(":=")
        if fin <= 0:
            continue
        if re.search(r":(?!=)", resto[:fin]):
            return m
        if m.group("clave") != "example" and re.match(r"[ \t]+[A-Za-z_][\w'.]*\s", resto):
            return m
    return None


def codigo_lean(texto: str) -> str:
    """El codigo Lean que trae el texto, sin la prosa de alrededor, o "".

    En este orden: un bloque etiquetado ```lean; un bloque sin etiqueta que
    tenga forma de codigo; y codigo suelto —una declaracion o un comando—,
    desde su cabecera (`import`, `open`…) si la lleva delante.
    """
    t = texto or ""
    m = _BLOQUE_LEAN.search(t)
    if m:
        return m.group(1).strip()
    for m in _BLOQUE.finditer(t):
        dentro = m.group(1)
        if _declaracion(dentro) or _COMANDO.search(dentro):
            return dentro.strip()
    inicios = [x.start() for x in (_declaracion(t), _COMANDO.search(t)) if x]
    if not inicios:
        return ""
    inicio = min(inicios)
    cabecera = _CABECERA.search(t)
    if cabecera and cabecera.start() < inicio:
        inicio = cabecera.start()
    return t[inicio:].strip()


def trae_codigo_lean(texto: str) -> bool:
    """¿Trae el texto codigo Lean que verificar tal cual?"""
    return bool(codigo_lean(texto))
