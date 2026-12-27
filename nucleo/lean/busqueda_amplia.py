# -*- coding: utf-8 -*-
"""La última búsqueda: las mismas tácticas, en TODA Mathlib.

POR QUÉ (27-12-2026)
--------------------
El usuario: «hay que ampliar el mapa de búsqueda de prueba». Se midieron siete familias
de tácticas nuevas (`scripts/busqueda_ampliada.py`) y ninguna cierra algo que no cierren
las de hoy. Lo que sí amplía el mapa es DÓNDE buscan: para ir rápido, la consulta compila
con una cabecera recortada, y `exact?` solo encuentra lemas de lo que está importado.

CUÁNDO Y CÓMO
-------------
Solo si, tras todos los intentos, lo mejor que hay es un enunciado con la prueba sin
hacer. Un fichero, una compilación: Mathlib se carga una vez y dentro van los enunciados
distintos de todos los intentos, cada uno en su `namespace`.

LA TRAMPA: `exact?` busca también en el propio fichero, y un enunciado anterior, que está
en `sorry`, le serviría de lema. El cierre que nombra otro caso no cuenta, y lo que
cierre se vuelve a compilar solo antes de darlo por bueno: decide Lean, no la búsqueda.
"""
from __future__ import annotations

import logging
import re
from typing import Optional

from nucleo.lean.forma import sin_comentarios

logger = logging.getLogger(__name__)

#: las de la cascada, en su orden. Sin `apply?`: busca lo mismo que `exact?` y, cuando no
#: lo encuentra, deja un `sorry`; era la mitad del tiempo
TACTICAS = ("rfl", "simp", "norm_num", "ring", "ring_nf", "field_simp", "linarith",
            "nlinarith", "omega", "exact?", "aesop")
RUTAS = tuple((t, t) for t in TACTICAS)

_CASO = "CasoN"
_SUGERENCIA = re.compile(r"Try this:\s*(?:\[\w+\]\s*)?(.+)", re.S)


def bloque(rutas) -> str:
    """Las rutas en un `first`; la que cierra se nombra sola."""
    return "first | " + " | ".join('((%s) ; done ; trace "ELEGIDA:%s")' % (t, n)
                                   for n, t in rutas)


def con_bloques(cuerpo: str, bloques) -> str:
    """El `sorry` número i del código, cambiado por el bloque i. `bloques` es una lista
    o un texto, que vale para todos."""
    limpio, out, fin = sin_comentarios(cuerpo), [], 0
    for i, m in enumerate(re.finditer(r"\bsorry\b", limpio)):
        blq = bloques if isinstance(bloques, str) else bloques[i]
        antes = limpio[:m.start()].rstrip()
        tac = "(by %s)" % blq if antes.endswith((":=", "(", ",", "⟨")) else "(%s)" % blq
        out += [cuerpo[fin:m.start()], tac]
        fin = m.end()
    return "".join(out) + cuerpo[fin:]


def cierres(cuerpo: str) -> str:
    """Los `end` que le faltan al cuerpo para no comerse los casos siguientes."""
    pila = []
    for l in sin_comentarios(cuerpo).split("\n"):
        l = l.strip()
        m = re.match(r"(?:noncomputable\s+)?(namespace|section)\b\s*(\S*)", l)
        if m:
            pila.append(m.group(2))
        elif re.match(r"end\b", l) and pila:
            pila.pop()
    return "\n".join(("end " + n).strip() for n in reversed(pila))


def cuerpo_de(texto: str) -> str:
    """El código sin sus `import`: van una vez, al principio del fichero."""
    from nucleo.lean.cascada_sesion import partir
    return "\n".join(l for l in partir(texto)[1].split("\n")
                     if not l.strip().startswith("import "))


def fichero(cuerpos: list) -> tuple:
    """(texto, [(primera línea, última línea) de cada cuerpo])."""
    lineas, tramos = ["import Mathlib", ""], []
    for k, cuerpo in enumerate(cuerpos):
        fin = cierres(cuerpo)
        trozo = (["namespace %s%d" % (_CASO, k), "section"] + cuerpo.split("\n")
                 + (fin.split("\n") if fin else []) + ["end", "end %s%d" % (_CASO, k), ""])
        tramos.append((len(lineas) + 1, len(lineas) + len(trozo)))
        lineas += trozo
    return "\n".join(lineas) + "\n", tramos


def lo_de_cada(mensajes: list, tramos: list) -> list:
    """Los mensajes de Lean, repartidos: errores, si queda `sorry`, qué ganó y qué encontró."""
    out = [{"errores": [], "sorry": False, "ganadoras": [], "encontro": []} for _ in tramos]
    for m in mensajes or []:
        lin = (m.get("pos") or {}).get("line") or 0
        k = next((i for i, (a, b) in enumerate(tramos) if a <= lin <= b), None)
        if k is None:
            continue
        t = str(m.get("data") or "")
        if m.get("severity") == "error":
            out[k]["errores"].append(t[:200])
        elif "declaration uses" in t and "sorry" in t:
            out[k]["sorry"] = True
        elif t.startswith("ELEGIDA:"):
            out[k]["ganadoras"].append(t[8:].strip())
        elif "Try this" in t:
            out[k]["encontro"].append(" ".join(t.split())[:400])
    return out


def cerrado(r: dict) -> bool:
    return bool(not r["errores"] and not r["sorry"] and r["ganadoras"]
                and _CASO not in " ".join(r["encontro"]))


def _tacticas_que_ganaron(r: dict, cuantos: int) -> Optional[list]:
    """Una por `sorry`, con lo que encontró `exact?` en vez de la búsqueda; None si no
    se sabe cuál fue de cuál."""
    if len(r["ganadoras"]) != cuantos:
        return None
    halladas = [m.group(1).strip() for m in map(_SUGERENCIA.search, r["encontro"]) if m]
    if len(halladas) != r["ganadoras"].count("exact?"):
        return None
    halladas = iter(halladas)
    return [next(halladas) if g == "exact?" else g for g in r["ganadoras"]]


async def cerrar(cliente, codigos: list):
    """(índice, resultado de Lean, tácticas) del primer código que se cierra buscando en
    toda Mathlib, o None. El resultado es de compilar esa prueba sola, en modo estricto."""
    cuerpos = [cuerpo_de(cliente._normalize_code(c)) for c in codigos]
    if not cuerpos:
        return None
    texto, tramos = fichero([con_bloques(c, bloque(RUTAS)) for c in cuerpos])
    r = await cliente.check_code(texto, exigir_teorema=False, fiel=True)
    for k, suyo in enumerate(lo_de_cada(r.messages, tramos)):
        if not cerrado(suyo):
            continue
        cuantos = len(re.findall(r"\bsorry\b", sin_comentarios(cuerpos[k])))
        ganaron = _tacticas_que_ganaron(suyo, cuantos)
        # primero con lo que encontró; si el texto sugerido no se deja releer, con el bloque
        for blq in ([ganaron] if ganaron else []) + [bloque(RUTAS)]:
            solo = await cliente.check_code("import Mathlib\n\n" + con_bloques(cuerpos[k], blq),
                                            mathlib_entero=True)
            if solo.is_success:
                return k, solo, ganaron or suyo["ganadoras"]
        logger.warning("búsqueda en toda Mathlib: cerró en el fichero común y no sola")
    return None
