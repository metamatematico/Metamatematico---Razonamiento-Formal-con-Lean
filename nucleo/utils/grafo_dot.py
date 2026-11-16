# -*- coding: utf-8 -*-
"""Los subcarcajes de una consulta, y trozos del grafo, en DOT para la pantalla.

POR QUÉ DOT EN LA PANTALLA Y TIKZ EN EL PDF
-------------------------------------------
Son el mismo dibujo con los mismos datos (`nucleo/graph/subcarcaj.py`) y la
misma paleta. En la pantalla lo coloca Graphviz (`st.graphviz_chart`): su
trazado por capas no pone un nodo encima de otro y lleva las flechas por
fuera de los nodos. En el PDF lo coloca `nucleo/utils/trazado.py`, que además
se comprueba con las cajas que LaTeX compuso, porque el PDF es lo que el
alumno se lleva.

Hasta el 14-11-2026 la pestaña «Grafo de conceptos» dibujaba los 367 nodos y
1 320 flechas a la vez con un trazado propio: los nodos se montaban unos en
otros en una sola fila. Un grafo así no se puede leer en ninguna disposición;
aquí se dibuja por partes que sí se leen.

LOS COLORES
-----------
Rellenos claros con texto oscuro y bordes saturados: se leen igual sobre el
fondo oscuro de la app que sobre uno blanco. El color dice el PAPEL del nodo
en la consulta; el borde, su CLASE; el trazo de la flecha, su tipo.
"""
from __future__ import annotations

import html
import textwrap
from typing import Iterable, Optional

#: papel -> (relleno, borde, cómo se dice)
PAPELES = {
    "activado": ("#E4E7FB", "#3F4BD1", "lo activaron tus palabras"),
    "requisito": ("#EEF1F5", "#6B7686", "el grafo lo pone como requisito"),
    "tactica": ("#FDF1D7", "#A8691A", "táctica asociada"),
    "estrategia": ("#F6E4F3", "#8E3A83", "estrategia de prueba"),
    "enunciado": ("#DCEBFB", "#2F6FD0", "lo dice el enunciado que Lean aceptó"),
    "prueba": ("#EFF3FA", "#6F84AD", "solo llega la prueba, por un lema"),
    "confirmado": ("#DDF3E8", "#23875A", "lo activaron tus palabras y Lean lo usó"),
    "lean": ("#DCEBFB", "#2F6FD0", "lo dice el enunciado que Lean aceptó, y tus palabras no"),
    "palabras": ("#F1F2F4", "#7C828C", "solo tus palabras: Lean no lo usó"),
    # por clase, para las vistas del grafo entero
    "CONCEPTO": ("#E4E7FB", "#3F4BD1", "concepto"),
    "AREA": ("#EEF1F5", "#4A5160", "área"),
    "MODULO": ("#EAF4EE", "#3C7A57", "módulo de Mathlib"),
    "TACTICA": ("#FDF1D7", "#A8691A", "táctica"),
    "ESTRATEGIA": ("#F6E4F3", "#8E3A83", "estrategia"),
}

#: tipo de flecha -> (atributos DOT, cómo se lee)
FLECHAS = {
    "DEPENDENCY": ('color="#8B949E", penwidth=1.2',
                   "requisito: para escribir el de la punta hace falta el del origen"),
    "SPECIALIZATION": ('color="#8B949E", penwidth=1.2', "caso particular"),
    "TRANSLATION": ('color="#C08A3E", style=dashed, penwidth=1.1',
                    "del concepto a una táctica con la que se trabaja"),
    "STUDY": ('color="#8B949E", style=dotted, penwidth=1.6',
              "orden de estudio: el del origen se aprende antes"),
    "ANALOGY": ('color="#B565A7", style=dashed, dir=both, penwidth=1.1',
                "analogía entre los dos"),
}
_TEXTO = "#1F2430"
_TENUE = "#5B6270"


def _envuelve(s: str, ancho: int = 24) -> str:
    """El nombre partido en líneas cortas, escapado para una etiqueta HTML."""
    lineas = textwrap.wrap(s or "", width=ancho, break_long_words=False,
                           break_on_hyphens=False) or [s or ""]
    return "<BR/>".join(html.escape(l) for l in lineas)


def etiqueta(nombre: str, ident: str, extra: str = "") -> str:
    """`<nombre en negrita · identificador en gris · extra>` como etiqueta HTML."""
    partes = ["<B>%s</B>" % _envuelve(nombre)]
    if ident and ident != nombre:
        partes.append('<FONT POINT-SIZE="9" FACE="Courier" COLOR="%s">%s</FONT>'
                      % (_TENUE, html.escape(ident)))
    if extra:
        partes.append('<FONT POINT-SIZE="9" COLOR="%s">%s</FONT>'
                      % (_TENUE, _envuelve(extra, 34)))
    return "<%s>" % "<BR/>".join(partes)


#: El ancho máximo del dibujo, en pulgadas. Graphviz encoge lo que lo pase y
#: no agranda lo que no llega; la página lo enseña a su tamaño (sin estirarlo
#: al ancho de la columna, que convertía un grafo estrecho y alto en uno con
#: letras enormes). 10,5 pulgadas es la columna de la app.
ANCHO_MAXIMO = 10.5


def _cabecera(nombre: str, rankdir: str = "TB") -> list:
    return ["digraph %s {" % nombre,
            '  rankdir=%s; bgcolor="transparent"; nodesep=0.30; ranksep=0.55;'
            ' splines=true; pad=0.15; size="%.1f,80";' % (rankdir, ANCHO_MAXIMO),
            '  node [shape=box, style="rounded,filled", fontname="Helvetica",'
            ' fontsize=12, fontcolor="%s", margin="0.14,0.07", penwidth=1.4];' % _TEXTO,
            '  edge [arrowsize=0.7];']


def dot_de_subcarcaj(sub: Optional[dict], nombre: str = "subcarcaj",
                     con_motivo: bool = False, rankdir: str = "TB",
                     papel_por_clase: bool = False) -> str:
    """Un subcarcaj en DOT. Cadena vacía si no hay nada que dibujar.

    `con_motivo` añade bajo cada nodo la constante o el lema por el que Lean lo
    encendió (el subcarcaj de Lean); `papel_por_clase` colorea por la clase
    del nodo en vez de por su papel (las vistas del grafo entero).
    """
    if not sub or not sub.get("nodos"):
        return ""
    lineas = _cabecera(nombre, rankdir)
    ids = set()
    for n in sub["nodos"]:
        clave = n.get("clase") if papel_por_clase else n.get("papel")
        relleno, borde, _ = PAPELES.get(clave, PAPELES["requisito"])
        extra = n.get("nota") or ""
        if con_motivo and n.get("por"):
            por = list(n["por"])
            extra = "por " + ", ".join(por[:2]) + (" y %d más" % (len(por) - 2) if len(por) > 2 else "")
        estilo = '"rounded,filled,dashed"' if n.get("sin_denotacion") else '"rounded,filled"'
        if n.get("clase") == "AREA":
            estilo = '"filled,bold"'
        elif n.get("clase") == "MODULO":
            estilo = '"filled,dashed"'
        lineas.append('  "%s" [label=%s, fillcolor="%s", color="%s", style=%s];'
                      % (n["id"], etiqueta(n.get("es") or n.get("nombre") or n["id"],
                                           n["id"], extra),
                         relleno, borde, estilo))
        ids.add(n["id"])
    for f in sub.get("flechas") or []:
        if f["de"] in ids and f["a"] in ids and f.get("tipo") in FLECHAS:
            lineas.append('  "%s" -> "%s" [%s];' % (f["de"], f["a"], FLECHAS[f["tipo"]][0]))
    lineas.append("}")
    return "\n".join(lineas)


def leyenda(sub: Optional[dict], papel_por_clase: bool = False) -> str:
    """La leyenda en una línea de Markdown: solo lo que aparece."""
    if not sub or not sub.get("nodos"):
        return ""
    vistos = list(dict.fromkeys(
        (n.get("clase") if papel_por_clase else n.get("papel")) for n in sub["nodos"]))
    partes = ["**%s**: %s" % (_muestra(p), PAPELES[p][2]) for p in vistos if p in PAPELES]
    if any(n.get("sin_denotacion") for n in sub["nodos"]):
        partes.append("borde a rayas: sin constantes de Lean, Lean no puede confirmarlo")
    tipos = list(dict.fromkeys(f.get("tipo") for f in sub.get("flechas") or []
                               if f.get("tipo") in FLECHAS))
    partes += ["%s %s" % (_trazo(t), FLECHAS[t][1]) for t in tipos]
    return " · ".join(partes)


def _muestra(papel: str) -> str:
    return {"activado": "azul", "requisito": "gris", "tactica": "ámbar",
            "estrategia": "malva", "enunciado": "celeste", "prueba": "celeste pálido",
            "confirmado": "verde", "lean": "celeste", "palabras": "gris claro",
            "CONCEPTO": "azul", "AREA": "gris, borde grueso", "MODULO": "verde, borde a rayas",
            "TACTICA": "ámbar", "ESTRATEGIA": "malva"}.get(papel, papel)


def _trazo(tipo: str) -> str:
    return {"DEPENDENCY": "flecha continua:", "SPECIALIZATION": "flecha continua:",
            "TRANSLATION": "flecha ámbar a rayas:", "STUDY": "flecha de puntos:",
            "ANALOGY": "flecha malva de doble punta:"}.get(tipo, "flecha:")


def dot_de_mathlib(mathlib: Optional[dict], nombre: str = "mathlib") -> str:
    """Las carpetas de Mathlib que tocó una prueba, de izquierda a derecha."""
    nodos = (mathlib or {}).get("arbol") or []
    if not nodos:
        return ""
    lineas = _cabecera(nombre, "LR")
    pila: list = []
    for i, n in enumerate(nodos):
        while len(pila) > n["hondura"]:
            pila.pop()
        ident = "c%d" % i
        extra = []
        if n.get("constantes"):
            cs = n["constantes"]
            extra.append(", ".join(cs[:3]) + (" y %d más" % (len(cs) - 3) if len(cs) > 3 else ""))
        if n.get("area"):
            extra.append("área del grafo: %s" % n["area"])
        if n.get("nodo"):
            extra.append("nodo del grafo: %s" % n["nodo"])
        if n.get("nodo") or n.get("area"):
            relleno, borde = PAPELES["MODULO"][:2] if n.get("nodo") else PAPELES["AREA"][:2]
        elif n.get("constantes"):
            relleno, borde = PAPELES["prueba"][:2]
        else:
            relleno, borde = "#FFFFFF", "#9AA4B2"
        lineas.append('  "%s" [label=%s, fillcolor="%s", color="%s"];'
                      % (ident, etiqueta(n["rotulo"], "", " · ".join(extra)), relleno, borde))
        if pila:
            lineas.append('  "%s" -> "%s" [color="#9AA4B2", arrowhead=none, penwidth=1.0];'
                          % (pila[-1], ident))
        pila.append(ident)
    lineas.append("}")
    return "\n".join(lineas)


def dot_del_grafo(grafo, ids: Iterable, nombre: str = "grafo",
                  tipos=("DEPENDENCY", "STUDY", "ANALOGY", "SPECIALIZATION")) -> tuple:
    """Unos nodos del grafo y todas las flechas entre ellos (de esos tipos).

    Devuelve (DOT, subcarcaj). Lo usa la pestaña «Grafo de conceptos» para
    enseñar el grafo por partes que se leen: un área, sus conceptos y sus
    flechas, en vez de los 367 nodos a la vez.
    """
    from nucleo.graph import subcarcaj as sc
    ids = list(dict.fromkeys(ids))
    nodos = [sc._nodo(grafo, i, "") for i in ids]
    flechas = sc.flechas_entre(grafo, ids)
    flechas = [f for f in flechas if f["tipo"] in tipos]
    sub = {"nodos": nodos, "flechas": flechas}
    return dot_de_subcarcaj(sub, nombre, papel_por_clase=True), sub
