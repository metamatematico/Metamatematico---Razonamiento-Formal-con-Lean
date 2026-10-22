# -*- coding: utf-8 -*-
"""Los apellidos que Mathlib usa para nombrar teoremas, leidos de su fuente.

PARA QUE. El traductor local (`opus-mt-es-en`) traduce los apellidos como si
fueran palabras cuando llegan en minuscula o mal escritos. Medido el
18-10-2026 sobre consultas reales:

    «teorema de interpolación de lagranje»   ->  «… theorem of the farm»
    «teorema de rolle»                        ->  «role theorem»
    «teorema de bolsano»                      ->  «bagan theorem»

y con la consulta destrozada el modelo contesto el teorema chino del resto.
Con mayuscula y bien escritos los respeta. `nucleo/graph/traductor.py`
protege los apellidos de esta lista igual que protege la notacion.

DE DONDE SALE. No de una tabla escrita a mano: de como Mathlib nombra sus
propios resultados en comentarios y docstrings —«Lagrange's theorem»,
«Rolle's theorem», «Cauchy-Schwarz inequality», «Bolzano-Weierstrass
theorem»—. Un apellido entra si aparece al menos dos veces nombrando un
resultado.

    python -m scripts.eponimos_de_mathlib
"""
from __future__ import annotations

import collections
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from nucleo.rutas import dato                                      # noqa: E402

MATHLIB = os.path.join(RAIZ, ".lake", "packages", "mathlib", "Mathlib")
SALIDA = dato("eponimos_mathlib.json")

#: Lo que se nombra con un apellido.
_RESULTADO = (r"theorem|theorems|lemma|lemmas|inequality|inequalities|formula|"
              r"identity|criterion|test|rule|principle|law|equation|equations|"
              r"conjecture|bound|series|polynomials?|interpolation|construction|"
              r"trick|argument|method|algorithm|product|sum|space|spaces|"
              r"algebra|algebras|group|groups|integral|measure|topology|"
              r"transform|function|functions|number|numbers|symbol|basis|"
              r"decomposition|normal form|theory|map|sequence|filter")
_APELLIDO = r"[A-Z][a-zà-öø-ÿ]{2,}"
#: «Lagrange's theorem», «Hall's marriage theorem», y «Rolle's Theorem» en los
#: titulos: la palabra del resultado va en cualquier caja
_POSESIVO = re.compile(r"\b(%s(?:[-–]%s)*)(?:['’]s|(?<=s)['’])\s+"
                       r"(?:[a-z]+\s+){0,2}(?i:%s)\b"
                       % (_APELLIDO, _APELLIDO, _RESULTADO))
#: «Cauchy-Schwarz inequality», «Bolzano-Weierstrass theorem»
_COMPUESTO = re.compile(r"\b(%s(?:[-–]%s)+)\s+(?i:%s)\b"
                        % (_APELLIDO, _APELLIDO, _RESULTADO))
_COMENTARIO = re.compile(r"/-[\s\S]*?-/|--[^\n]*")
_CODIGO = re.compile(r"`[^`\n]*`")
#: Palabras con mayuscula que no son apellidos aunque caigan en el patron.
#: `Ind` y `Pro` son prefijos de la teoria de categorias (Ind-objetos).
_NO = {"The", "This", "That", "These", "Our", "Its", "Their", "Main", "First",
       "Second", "Third", "Fundamental", "Basic", "Strong", "Weak", "General",
       "Lean", "Mathlib", "Note", "See", "Let", "For", "Then", "Every",
       "Finite", "Infinite", "Local", "Global", "Linear", "Real", "Complex",
       "Ind", "Pro"}


def _con_mayuscula(candidatos, palabras):
    """Los candidatos que en Mathlib van mas veces con mayuscula que sin ella."""
    for a in candidatos:
        if palabras[a] > palabras[a.lower()]:
            yield a


def main() -> int:
    cuenta: collections.Counter = collections.Counter()
    compuestos: collections.Counter = collections.Counter()
    palabras: collections.Counter = collections.Counter()
    ficheros = 0
    for raiz, _dirs, nombres in os.walk(MATHLIB):
        for nombre in nombres:
            if not nombre.endswith(".lean"):
                continue
            ficheros += 1
            texto = io.open(os.path.join(raiz, nombre), encoding="utf-8",
                            errors="ignore").read()
            # LA CAJA SE CUENTA EN LA PROSA, no en el codigo: los lemas de
            # Lean van en minuscula (`zorn_le`, `taylor_mean_remainder`) y los
            # tipos con mayuscula (`Polynomial`, `Kernel`), y contarlos
            # tiraba a Zorn y a Taylor y dejaba entrar a Polynomial.
            prosa = _CODIGO.sub(" ", " ".join(_COMENTARIO.findall(texto)))
            palabras.update(re.findall(r"[A-Za-zÀ-ÿ]+", prosa))
            for patron, contador in ((_POSESIVO, cuenta), (_COMPUESTO, compuestos)):
                for m in patron.finditer(texto):
                    for apellido in re.split(r"[-–]", m.group(1)):
                        if apellido not in _NO:
                            contador[apellido] += 1
    # Un compuesto delante de «theorem» —«Bolzano-Weierstrass theorem»— es
    # tan especifico que basta una vez; el posesivo suelto pide dos.
    candidatos = {a for a, n in cuenta.items() if n >= 2} | set(compuestos)
    # UN APELLIDO NO SE ESCRIBE EN MINUSCULA. Los titulos —«Measure-Preserving
    # maps», «Quasi-Polynomial»— colaban palabras inglesas con mayuscula; esas
    # salen en minuscula miles de veces en la prosa de Mathlib, y «bolzano» o
    # «lagrange» ninguna. Se queda el que va mas veces con mayuscula.
    eponimos = sorted(_con_mayuscula(candidatos, palabras))
    cuenta.update(compuestos)
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "fuente": "comentarios y docstrings de Mathlib (.lake/packages/mathlib)",
        "ficheros": ficheros,
        "criterio": "apellido que nombra un resultado al menos 2 veces",
        "eponimos": eponimos,
        "apariciones": {a: cuenta[a] for a in eponimos},
    }, ensure_ascii=False, indent=1))
    print("%d apellidos de %d ficheros -> %s" % (len(eponimos), ficheros, SALIDA))
    print(", ".join(eponimos))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
