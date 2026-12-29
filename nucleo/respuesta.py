# -*- coding: utf-8 -*-
"""Lo primero que se lee en una respuesta con prueba: qué se preguntó y qué comprobó Lean.

POR QUÉ (27-12-2026)
--------------------
Lean comprueba el teorema que se escribió, no que ese teorema sea la pregunta. De
unos 160 verificados de la campaña del 29-10, 7 demostraban otra cosa sin avisar, y
para verlo había que leer el código, al final de la respuesta. El modelo ya
escribía una sección «Qué queda demostrado, exactamente», en medio. Aquí se sube,
al lado de la pregunta, con el enunciado de Lean debajo, y se dice lo que vio el
segundo modelo (`nucleo/fidelidad.py`) y cuánto acierta.
"""
from __future__ import annotations

import functools
import json
import re

from nucleo.lean.forma import enunciado

#: la sección que escribe el modelo y que aquí se sube
SECCION = "Qué queda demostrado, exactamente"
TOPE_PREGUNTA = 600


def separa_seccion(texto: str, titulo: str = SECCION) -> tuple:
    """(el contenido de la sección, el texto sin ella). ("", texto) si no está."""
    m = re.search(r"^#{1,4}[ \t]*\**%s\**[ \t]*:?[ \t]*\n(.*?)(?=^#{1,4}[ \t]|\Z)"
                  % re.escape(titulo), texto or "", re.S | re.M | re.I)
    if not m or not m.group(1).strip():
        return "", texto or ""
    resto = (texto[:m.start()].rstrip() + "\n\n" + texto[m.end():].lstrip()).strip()
    return m.group(1).strip().strip("-").strip(), resto


@functools.lru_cache(maxsize=1)
def acierto_del_juez() -> tuple:
    """(acuerdos, de cuántos) del segundo modelo con la revisión a mano, o ()."""
    from nucleo.rutas import RAIZ
    try:
        d = json.loads((RAIZ / "data" / "fidelidad_cotejo_2026-10-29.json")
                       .read_text(encoding="utf-8"))
        return int(d["de_acuerdo"]), int(d["de"])
    except Exception:                                           # noqa: BLE001
        return ()


def _cita(texto: str) -> str:
    return "\n".join("> " + l if l.strip() else ">" for l in texto.split("\n"))


def aviso_de_fidelidad(fiel, motivo: str = "", dijo_que_si: bool = False,
                       que: str = "tu pregunta") -> str:
    """Lo que se sabe de si el teorema es lo preguntado, dicho sin prometer."""
    if dijo_que_si:
        return "✔️ Ya habías dicho que esto es lo que preguntabas."
    if fiel is False:
        return ("⚠️ **Puede que no sea lo mismo.** Un segundo modelo comparó %s con el teorema "
                "y ve una diferencia%s. Léelo antes de darlo por respondido: Lean comprueba el "
                "teorema, no que sea %s."
                % (que, ": «%s»" % motivo.strip().rstrip(".") if motivo.strip() else "", que))
    if fiel is True:
        a = acierto_del_juez()
        return ("Un segundo modelo los comparó y no vio diferencia. No es una garantía%s: "
                "compáralos tú." % (" (frente a una revisión a mano acertó en %d de %d)" % a
                                    if a else ""))
    return "Compáralos: Lean comprueba el teorema, no que sea %s." % que


def lo_preguntado_y_lo_comprobado(pregunta: str, codigo: str, veredicto: str,
                                  en_palabras: str = "", aviso: str = "",
                                  de_documento: bool = False) -> str:
    """El bloque de arriba, en markdown. "" si no hay teorema que enseñar.

    El enunciado va en un bloque SIN la etiqueta `lean`: el PDF y la app buscan el
    primer bloque `lean` para sacar el código completo, y sería este."""
    e = enunciado(codigo)
    if not e or veredicto not in ("verificado", "refutado", "parcial"):
        return ""
    from nucleo.peticion import TRAS_EL_ARCHIVO, del_archivo

    def corta(t: str) -> str:
        t = " ".join(t.replace("```", " ").split())
        return t if len(t) <= TOPE_PREGUNTA else t[:TOPE_PREGUNTA].rsplit(" ", 1)[0] + " […]"
    # con un archivo cargado la consulta lleva lo que se tomó de él: se enseña aparte, que
    # «demuestra el Teorema 3» no se puede comparar con lo que Lean comprobó (28-12-2026)
    p = corta((pregunta or "").split(TRAS_EL_ARCHIVO)[-1])
    suyo = del_archivo(pregunta)
    rotulo = {"verificado": "Lo que Lean comprobó",
              "refutado": "Lo que Lean comprobó: lo contrario",
              "parcial": "Lo que quedó escrito en Lean, sin demostrar del todo"}[veredicto]
    trozos = ["**%s**" % ("El enunciado del documento" if de_documento else "Lo que preguntaste"),
              _cita(p)]
    if suyo.get("que") == "de él se nombra esto":
        trozos += ["**Lo que dice tu archivo**", _cita(corta(suyo["tomado"]))]
    trozos.append("**%s**" % rotulo)
    if en_palabras:
        trozos.append(en_palabras)
    trozos.append("```text\n%s\n```" % e)
    if aviso:
        trozos.append(aviso)
    return "\n\n".join(trozos)
