# -*- coding: utf-8 -*-
"""Las cifras que la interfaz escribe, contadas en su fuente.

POR QUE EXISTE. La app llevaba sus cifras escritas a mano: «353 objetos ·
1 586 morfismos · 206 nodos curados» en la barra lateral, «387 teoremas ·
0 sorry» en la cabecera, «147 generados» y «4 687 palabras clave» en la figura
del flujo. El 18-10-2026 el grafo tenia 367 objetos y 1 687 morfismos y el
corpus de Lean 461 teoremas. El README y los artefactos estaban al dia porque
tienen guardian; la app no, porque ningun guardian la miraba.

Cada cifra se cuenta como la cuentan `tests/test_ui_coherencia.py` y
`scripts/auditar_artefacto.py`, que vigilan la cifra publicada: con otra
definicion saldria otro numero con la misma etiqueta.
"""
from __future__ import annotations

import collections
import io
import re

from nucleo.rutas import RAIZ


def _sin_comentarios(texto: str) -> str:
    """El texto Lean sin comentarios. Los de bloque `/- -/` se anidan."""
    fuera, prof, i = [], 0, 0
    while i < len(texto):
        if texto.startswith("/-", i):
            prof, i = prof + 1, i + 2
        elif prof and texto.startswith("-/", i):
            prof, i = prof - 1, i + 2
        else:
            if not prof:
                fuera.append(texto[i])
            i += 1
    return re.sub(r"--[^\n]*", "", "".join(fuera))


_TEOREMA = re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?"
                      r"(?:private\s+|protected\s+|noncomputable\s+)*"
                      r"(?:theorem|lemma)\s+\S")


def contar_teoremas(ruta) -> int:
    """`theorem` y `lemma` de un fichero Lean, fuera de los comentarios."""
    return len(_TEOREMA.findall(_sin_comentarios(
        io.open(ruta, encoding="utf-8").read())))


def corpus_lean() -> dict:
    """Teoremas, ficheros y `sorry` de `MetamathProver/`.

    El `sorry` se cuenta fuera de los comentarios: un docstring que explica
    por que no hay ninguno no es uno.

    `Pilotos/` no entra: no lo importa nada y `lake build` no lo compila, y
    el corpus es lo que se le pregunta al compilador. Un piloto se comprueba
    aparte, con `lake env lean` (30-10-2026).
    """
    ficheros = sorted(f for f in (RAIZ / "MetamathProver").rglob("*.lean")
                      if "Pilotos" not in f.parts)
    teoremas = sorry = 0
    for f in ficheros:
        t = _sin_comentarios(io.open(f, encoding="utf-8").read())
        teoremas += len(_TEOREMA.findall(t))
        sorry += len(re.findall(r"\bsorry\b", t))
    return {"teoremas": teoremas, "ficheros": len(ficheros), "sorry": sorry}


def cifras_del_grafo() -> dict:
    """Lo que el grafo del runtime ES, leido del grafo.

    `curados` son los nodos escritos a mano (sin `origen`), como en la tabla
    del README; `generados`, los que vienen de Mathlib —modulos y areas—, el
    territorio de L2; `conceptos`, el sort CONCEPTO, que es L1.
    """
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory

    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    meta = [s.metadata or {} for s in n._graph.skills]
    sort = collections.Counter(md.get("sort") or "CONCEPTO" for md in meta)
    return {
        "objetos": len(meta),
        "morfismos": len(n._graph.morphisms),
        "curados": sum(1 for md in meta if not md.get("origen")),
        "generados": sum(1 for md in meta if md.get("origen")),
        "conceptos": sort["CONCEPTO"],
        "palabras_clave": sum(len(md.get("keywords") or ()) for md in meta),
    }


def medida(capacidad: str) -> tuple:
    """(real, nulo) de una capacidad del decisor, releídos de su fichero de
    medición con la misma ruta que usa el decisor; (None, None) si no se
    pueden leer.

    POR QUÉ (15-11-2026). El informe del alumno decía que del vocabulario del
    grafo «se usa de verdad el 23,9 %»; el fichero de la medición dice 21,5, y
    el propio informe, dos páginas más abajo, citaba el 21,531 del decisor. Y
    la app escribía «21,6 % vs 1,45 % (14,9x)». Cifras escritas a mano que
    nadie vigilaba: ahora se leen de donde las lee el decisor.
    """
    try:
        from nucleo.decisor import CAPACIDADES, leer_veredicto
        cap = next(c for c in CAPACIDADES if c.nombre == capacidad)
        v = leer_veredicto(cap)
        return v.real, v.nulo
    except Exception:                                           # noqa: BLE001
        return None, None


def busqueda_segun_quien_traduce() -> str:
    """La frase que respalda quién traduce la pregunta, leída de su medición
    (`scripts/buscar_segun_quien_traduce.py`); vacía si no se puede leer.

    POR QUÉ SE LEE (19-12-2026). Se escribió a mano «41 con el traductor local»
    y esa misma tarde eran 44: se había corregido la tabla de nombres que usa.
    """
    import json
    try:
        with io.open(RAIZ / "data" / "buscar_segun_quien_traduce.json",
                     encoding="utf-8") as f:
            d = json.load(f)
        a = d["aciertos"]
        return ("en %d preguntas sobre temas de Mathlib sacados al azar, la búsqueda "
                "encontró la declaración del tema en %d con una traducción correcta, en "
                "%d con el traductor local y en %d sin traducir"
                % (d["n"], a["correcta"], a["local"], a["sin_traducir"]))
    except Exception:                                           # noqa: BLE001
        return ""


def porcentaje(x) -> str:
    """21.5307 -> «21,5 %»; 1.452 -> «1,45 %»: una cifra decimal por encima de
    10 y dos por debajo, que es como lo publican los documentos vigilados."""
    if x is None:
        return "—"
    return ("%.*f" % (1 if x >= 10 else 2, x)).replace(".", ",") + " %"


def factor(real, nulo) -> str:
    """El cociente, sacado de las cifras sin redondear: «14,8x»."""
    if real is None or not nulo:
        return "—"
    return ("%.1fx" % (real / nulo)).replace(".", ",")


def con_miles(n) -> str:
    """`1687` -> `1 687`, con espacio que no parte la cifra al final de linea.
    Lo que no es un entero se escribe como «—»: mejor un hueco que una cifra
    inventada."""
    if not isinstance(n, int):
        return "—"
    return "{:,}".format(n).replace(",", " ")
