# -*- coding: utf-8 -*-
"""El informe en PDF de una consulta, compuesto con LaTeX.

POR QUÉ EXISTE (14-11-2026)
---------------------------
El alumno descargaba un PDF peor que lo que acababa de leer en pantalla: las
fórmulas salían como código fuente, cada símbolo cambiado por una palabra
inglesa («forall», «in», «subset»), los rótulos sin acentos, y ni rastro del
grafo ni del panel «cómo se llegó a esta respuesta». Petición del usuario: que
la explicación en español salga bien, que se vean los grafos de la búsqueda y
el que sale de Lean —claros, sin nada encima de nada, hechos con LaTeX— y que
el PDF dé toda la explicabilidad que se pueda.

QUÉ LLEVA
---------
    1  tu pregunta, y lo que el sistema leyó si la tradujo
    2  la respuesta, con sus fórmulas compuestas
    3  el código que Lean comprobó, tal cual, para copiarlo
    4  el recorrido en el grafo de conceptos: el subcarcaj de la búsqueda, las
       tácticas, el subcarcaj que salió de Lean y los dos comparados
    5  el proceso paso a paso, entero —el panel de la pantalla lo enseña breve—
    6  lo que no se usó y por qué, y lo que costó

NADA DE ESTO SE CALCULA AQUÍ. Los pasos son los de `nucleo/explicabilidad.py`
y los grafos los de `nucleo/graph/subcarcaj.py`, guardados con la respuesta.
Este fichero solo los pone en página: si dijera algo distinto de lo que dice
la pantalla, habría dos versiones de la misma consulta.

LAS TRES COSAS QUE PUEDEN SALIR MAL, Y QUÉ SE HACE
--------------------------------------------------
1. **Una fórmula que LaTeX no entiende** —el texto lo escribe un modelo—. El
   error se atribuye a su fórmula por el número de línea, esa fórmula se
   escribe literal y se compone otra vez (`md_a_latex.py`).

2. **Un dibujo en el que algo pisa algo.** Tras componer se leen las cajas
   que LaTeX midió de verdad (`grafo_tikz.comprobar`). Si un nodo salió más
   alto de lo previsto, la figura se rehace con su alto medido; si aun así
   algo se pisara, la figura se cambia por una tabla con las mismas flechas.
   Un grafo con algo encima de algo no se entrega.

3. **No hay LaTeX, o no compila.** `pdf_de_la_respuesta` cae al PDF sencillo
   de `pdf_export.py`, que no necesita nada instalado. Peor, pero sale.
"""
from __future__ import annotations

import hashlib
import io
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
from collections import OrderedDict
from datetime import datetime
from typing import Optional

from nucleo.utils import grafo_tikz as gt
from nucleo.utils.md_a_latex import (Conversor, bloque_de_codigo, codigo_en_linea,
                                     formulas_por_linea, texto)

logger = logging.getLogger(__name__)

#: Cuántas veces, como mucho, se compone un informe. Lo normal es una. Cada
#: cosa que sale mal cuesta otra: una fórmula que LaTeX rechaza, un nodo más
#: alto de lo previsto, una figura que hay que cambiar por tabla.
MAX_COMPILADOS = 6
#: segundos que se espera a LuaLaTeX. La primera vez construye su caché de
#: fuentes y tarda cerca de un minuto; después, unos segundos.
ESPERA = 240
#: con más cruces entre flechas que estos, el grafo de tácticas se da en tabla
TOPE_DE_CRUCES = 3

_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre")

#: las áreas, en español: las mismas palabras que usa el panel de la pantalla
from nucleo.explicabilidad import AREA_ES as AREAS  # noqa: E402

#: veredicto -> (título de la caja, color)
VEREDICTOS = {
    "verificado": ("Verificado por Lean 4", "verde"),
    "refutado": ("El enunciado es falso: Lean verificó su negación", "azul"),
    "parcial": ("Verificación parcial: quedó un hueco en la prueba", "ambar"),
    "no_verificado": ("Lean no lo verificó", "rojo"),
    "sin_teorema": ("No hay ningún teorema que verificar", "rojo"),
    "vacuo": ("El enunciado no afirma nada", "rojo"),
    "timeout": ("Lean no terminó a tiempo", "gris"),
    "sin_entorno": ("No hay un Lean instalado con el que comprobar", "gris"),
    # los de Consultores Avanzados, que no pasa por el veredicto del chat
    # (`nucleo/consultores/explicacion.py::ESTADOS`)
    "lean_acepta": ("Lean aceptó este candidato", "verde"),
    "lean_sorry": ("El candidato compila, con huecos (sorry)", "ambar"),
    "lean_rechaza": ("Lean rechazó este candidato", "rojo"),
    "sin_llegar": ("Este candidato no llegó a Lean", "rojo"),
}

_PORTADOR = {"Real": "ℝ", "Nat": "ℕ", "Int": "ℤ", "Rat": "ℚ", "Complex": "ℂ",
             "NNReal": "ℝ≥0", "ENNReal": "ℝ≥0∞", "EReal": "ℝ ∪ {±∞}", "PNat": "ℕ⁺"}

_TIPO_DE_FLECHA = {"DEPENDENCY": "requisito", "SPECIALIZATION": "caso particular",
                   "TRANSLATION": "táctica asociada", "STUDY": "orden de estudio",
                   "ANALOGY": "analogía"}

_PREAMBULO = r"""\documentclass[11pt,a4paper]{article}
\usepackage[spanish,es-noshorthands,es-tabla,es-nodecimaldot,es-noindentfirst]{babel}
\usepackage{fontspec}
\usepackage{amsmath}
\usepackage{unicode-math}
\setmathfont{Latin Modern Math}
\directlua{luaotfload.add_fallback("respaldo", {@@RESPALDO@@})}
\setmainfont{Latin Modern Roman}[RawFeature={fallback=respaldo}]
\setsansfont{Latin Modern Sans}[RawFeature={fallback=respaldo}]
\setmonofont{DejaVu Sans Mono}[Scale=0.84,RawFeature={fallback=respaldo}]
\usepackage[a4paper,left=2.2cm,right=2.2cm,top=2.2cm,bottom=2.4cm,footskip=1.1cm]{geometry}
\usepackage{xcolor}
\usepackage{adjustbox}
\usepackage{array,booktabs,tabularx}
\usepackage{enumitem}
\usepackage{fvextra}
\usepackage{fancyhdr}
\usepackage[most]{tcolorbox}
\usepackage{dirtree}
\usepackage{titlesec}
\usepackage[bookmarks=false,colorlinks=true,urlcolor=marca,linkcolor=marca,
            pdftitle={Metamatemático: informe de la consulta},pdfauthor={Metamatemático}]{hyperref}
@@GRAFOS@@
\definecolor{marca}{HTML}{4B2BB8}
\definecolor{verde}{HTML}{1F7A4D}\definecolor{verdeF}{HTML}{E8F5EE}
\definecolor{ambar}{HTML}{94600A}\definecolor{ambarF}{HTML}{FBF2DF}
\definecolor{rojo}{HTML}{A8322A}\definecolor{rojoF}{HTML}{FBEAE8}
\definecolor{gris}{HTML}{5B6270}\definecolor{grisF}{HTML}{EFF1F4}
\definecolor{azul}{HTML}{2459A6}\definecolor{azulF}{HTML}{E6EFFA}
\definecolor{fondoCodigo}{HTML}{F6F7FA}\definecolor{bordeCodigo}{HTML}{C9CEDA}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.55em plus 0.1em minus 0.05em}
\linespread{1.05}
\emergencystretch=2em
\setlist{topsep=2pt,itemsep=2pt,parsep=1pt,leftmargin=1.6em}
\newcolumntype{Y}{>{\raggedright\arraybackslash}X}
% `\leavevmode`: un cambio de color al empezar una celda la baja una línea
\newcommand{\cod}[1]{\leavevmode{\ttfamily\color{tinta}#1}}
\newcommand{\raya}{\par\smallskip{\color{bordeCodigo}\hrule height 0.5pt}\smallskip}
\newenvironment{formula}{\par\vspace{0.1em}\begingroup\centering}{\par\endgroup\vspace{0.1em}}
\newtcolorbox{cita}{enhanced, breakable, frame hidden, colback=grisF, boxrule=0pt, arc=0pt,
  borderline west={2.5pt}{0pt}{tinta3}, left=9pt, right=6pt, top=3pt, bottom=3pt,
  before skip=6pt, after skip=6pt}
\newtcolorbox{codigolean}{enhanced, breakable, colback=fondoCodigo, colframe=bordeCodigo,
  boxrule=0.5pt, arc=2pt, left=6pt, right=6pt, top=1pt, bottom=1pt,
  before skip=6pt, after skip=6pt}
\newtcolorbox{codigo}{enhanced, breakable, colback=fondoCodigo, colframe=bordeCodigo,
  boxrule=0.5pt, arc=2pt, left=6pt, right=6pt, top=1pt, bottom=1pt,
  before skip=6pt, after skip=6pt}
\fvset{fontsize=\footnotesize, breaklines=true, breakanywhere=true, baselinestretch=1.05}
\newtcolorbox{veredicto}[2]{enhanced, colback=#1F, colframe=#1, boxrule=0.8pt, arc=3pt,
  title={#2}, fonttitle=\sffamily\bfseries, coltitle=white, colbacktitle=#1,
  left=8pt, right=8pt, top=5pt, bottom=5pt, before skip=8pt, after skip=8pt}
\newtcolorbox{pregunta}{enhanced, breakable, colback=white, colframe=marca, boxrule=0.7pt,
  arc=3pt, left=8pt, right=8pt, top=5pt, bottom=5pt, before skip=6pt, after skip=6pt}
\newtcolorbox{leido}{enhanced, breakable, colback=grisF, colframe=bordeCodigo, boxrule=0.5pt,
  arc=3pt, left=8pt, right=8pt, top=4pt, bottom=4pt, before skip=6pt, after skip=6pt}
\newtcolorbox{paso}[1]{enhanced, breakable, colback=white, colframe=bordeCodigo, boxrule=0.5pt,
  arc=2pt, title={#1}, fonttitle=\sffamily\bfseries\small, coltitle=tinta,
  colbacktitle=grisF, left=8pt, right=8pt, top=4pt, bottom=4pt,
  before skip=7pt, after skip=7pt}
\titleformat{\section}{\sffamily\bfseries\Large\color{marca}}{\thesection.}{0.5em}{}
\titleformat{\subsection}{\sffamily\bfseries\large\color{tinta}}{\thesubsection.}{0.5em}{}
\titleformat{\subsubsection}{\sffamily\bfseries\normalsize\color{tinta}}{}{0em}{}
\titlespacing*{\section}{0pt}{1.4em}{0.3em}
\titlespacing*{\subsection}{0pt}{1.0em}{0.2em}
\titlespacing*{\subsubsection}{0pt}{0.8em}{0.1em}
\pagestyle{fancy}\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\fancyfoot[L]{\sffamily\footnotesize\color{tinta3}Metamatemático · @@PIE@@}
\fancyfoot[R]{\sffamily\footnotesize\color{tinta3}\thepage}
\providecommand{\R}{\mathbb{R}}\providecommand{\N}{\mathbb{N}}
\providecommand{\Z}{\mathbb{Z}}\providecommand{\Q}{\mathbb{Q}}
\providecommand{\lt}{<}\providecommand{\gt}{>}
\begin{document}
"""

#: La cola que el núcleo añade a la respuesta: la insignia y el código. En el
#: informe van en su propia sección, así que de la respuesta se quitan.
_COLA = re.compile(
    r"\n\s*-{3,}\s*\n+\s*\*\*Lean 4[^\n]*\n+\s*```[ \t]*lean[^\n]*\n(.*?)```\s*$",
    re.S | re.I)
_SOLO_CODIGO = re.compile(r"\n\s*```[ \t]*lean[^\n]*\n(.*?)```\s*$", re.S | re.I)
#: «ℹ️ **La pregunta admitía varias lecturas.** Se ha tomado ésta: … ---», que el
#: núcleo pone delante de la respuesta (`Nucleo._math_via_lean`)
_BLOQUE_DE_LECTURA = re.compile(
    r"\A\s*(?:ℹ️?\s*)?\*\*La pregunta admitía varias lecturas\.\*\*[^\n]*(?:\n(?!\s*-{3,}\s*$)[^\n]*)*"
    r"\n\s*-{3,}\s*\n", re.M)


# ═══════════════════════════════════════════════════════════════════════════
# ¿HAY LATEX?
# ═══════════════════════════════════════════════════════════════════════════
_lualatex: Optional[str] = None
_buscado = False


def lualatex() -> Optional[str]:
    """La ruta de LuaLaTeX, o None si este equipo no lo tiene."""
    global _lualatex, _buscado
    if _buscado:
        return _lualatex
    _buscado = True
    candidatos = [shutil.which("lualatex")]
    # Las instalaciones de MiKTeX, por las variables del sistema y no con la
    # letra de la unidad escrita: el proyecto no debe depender de en qué disco
    # esté nada (`tests/test_cobertura_consultas.py`).
    for base, partes in ((os.environ.get("LOCALAPPDATA"), ("Programs", "MiKTeX")),
                         (os.environ.get("ProgramFiles"), ("MiKTeX",))):
        if base:
            candidatos.append(os.path.join(base, *partes, "miktex", "bin", "x64",
                                           "lualatex.exe"))
    candidatos += ["/usr/bin/lualatex", "/Library/TeX/texbin/lualatex"]
    _lualatex = next((c for c in candidatos if c and os.path.exists(c)), None)
    return _lualatex


def _fuentes_de_respaldo() -> str:
    """Las fuentes a las que se acude cuando a la principal le falta un signo,
    en el orden en que se prueban. Solo las que este equipo tiene."""
    lista = ['"DejaVu Sans:mode=node;"']
    sistema = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or ""
    if sistema:
        fuentes = os.path.join(sistema, "Fonts")
        if os.path.exists(os.path.join(fuentes, "cambria.ttc")):
            lista.append('"Cambria Math:mode=node;"')
        if os.path.exists(os.path.join(fuentes, "seguisym.ttf")):
            lista.append('"Segoe UI Symbol:mode=node;"')
    return ", ".join(lista)


# ═══════════════════════════════════════════════════════════════════════════
# EL DOCUMENTO
# ═══════════════════════════════════════════════════════════════════════════
def _fecha(m: datetime) -> str:
    return "%d de %s de %d, %02d:%02d" % (m.day, _MESES[m.month - 1], m.year, m.hour, m.minute)


def _lista(xs: list, tope: int = 8) -> str:
    xs = list(xs)
    if len(xs) == tope + 1:          # nunca «y 1 más»: cabe en su sitio
        tope += 1
    s = ", ".join(xs[:tope])
    if len(xs) > tope:
        s += " y %d más" % (len(xs) - tope)
    return s


def _tabla_larga(tamano: str, proporciones: tuple, cabeceras: tuple, filas: list,
                 aire: bool = False) -> str:
    """Una tabla que puede seguir en la página siguiente.

    POR QUÉ (15-11-2026). Una `tabularx` no se parte: la de lo que usó Lean
    no cabía en lo que quedaba de página y saltó entera a la siguiente,
    dejando media página en blanco.

    POR QUÉ NO `longtable`. Es lo de siempre para esto, y la que trae esta
    instalación (v4.24, 2025-10-13) no funciona con LuaLaTeX: cualquier tabla
    que cruza de página da «Infinite glue shrinkage found in box being split»,
    también en un `article` sin ningún otro paquete (`tmp/probar_longtable_minimo.py`).

    CÓMO. Una `tabular` por fila, con los mismos anchos de columna —fijos, en
    fracciones del ancho de la línea—, una pegada a la otra sin espacio
    (`\\nointerlineskip`) y con permiso para cortar entre ellas. Se lee como
    una sola tabla y LaTeX puede pasar de página entre dos filas cualesquiera.
    La cabecera va en la misma `tabular` que la primera fila, para que nunca
    quede sola al pie de una página.

    `aire`: un poco de espacio entre filas, para las tablas cuyas casillas ocupan
    varias líneas: sin él no se ve dónde acaba una fila (19-12-2026).
    """
    if not filas:
        return ""
    cols = "".join(">{\\raggedright\\arraybackslash}p{\\dimexpr %.3f\\linewidth-2\\tabcolsep\\relax}"
                   % p for p in proporciones)
    cabecera = " & ".join("\\textbf{%s}" % texto(c) for c in cabeceras) + " \\\\"
    trozos = []
    for i, fila in enumerate(filas):
        cuerpo = ["\\toprule", cabecera, "\\midrule"] if i == 0 else []
        cuerpo.append(fila)
        if i == len(filas) - 1:
            cuerpo.append("\\bottomrule")
        elif aire:
            cuerpo.append("\\addlinespace[4pt]")
        trozos.append("\\noindent\\begin{tabular}{%s}\n%s\n\\end{tabular}\\par"
                      % (cols, "\n".join(cuerpo)))
    return ("\\par\\smallskip\\begingroup%s\\setlength{\\parskip}{0pt}\n" % tamano
            + "\n\\penalty0\\nointerlineskip\n".join(trozos)
            + "\n\\endgroup\\par\\smallskip\n")


# ═══════════════════════════════════════════════════════════════════════════
# LA EXPLICABILIDAD, EN SU PROPIA SECCIÓN (06-12-2026)
# ═══════════════════════════════════════════════════════════════════════════
# Petición del usuario: «Para mí esa parte es primordial que exista, porque la
# herramienta es para los alumnos, y necesitan tener explicabilidad de qué es lo que
# se hace. Me gustaría que esa explicabilidad tuviera su sección especial, cuando se
# arroje el PDF, ya sea para la tarea de verificación de demostraciones, o para todas
# las otras tareas». En el informe de una consulta estaba repartida en cinco secciones
# sueltas (el grafo, los pasos, lo que no se usó, lo que costó, las palabras); en el de
# una revisión de pruebas no estaba. Ahora cada PDF lleva UNA sección con ese nombre,
# y lo que va dentro se pinta con las mismas piezas en todos.
TITULO_EXPLICABILIDAD = "Explicabilidad: qué hizo el sistema, y por qué"


def bajar_un_nivel(tex: str) -> str:
    """Las secciones de un trozo, un nivel más abajo, para que quepan dentro de la de
    explicabilidad. Solo al principio de una línea: así no toca nada de lo escrito."""
    tex = re.sub(r"(?m)^\\subsection(\*?)\{", r"\\subsubsection\1{", tex)
    return re.sub(r"(?m)^\\section(\*?)\{", r"\\subsection\1{", tex)


def pasos_tex(conv, pasos: list) -> str:
    """Los pasos de una explicación (`Explicacion.a_dict()["pasos"]`), uno por caja,
    con lo que respalda cada uno en letra pequeña."""
    out = []
    pasos = [p for p in (pasos or []) if p.get("detalle") or p.get("items")]
    for i, p in enumerate(pasos, 1):
        cuerpo = [conv.en_linea(p.get("detalle") or "")]
        clave, items = p.get("clave"), [str(x) for x in (p.get("items") or [])]
        if clave == "lean" and items:
            # son las líneas del teorema: código, no una lista
            cuerpo.append(bloque_de_codigo("\n".join(items), "lean"))
        elif clave == "modulos" and items and any("`" in x for x in items):
            # «**de dónde** (n): `A`, `B`»: ya vienen con su código marcado.
            # En bandera: justificados, los nombres largos de los módulos
            # abrían huecos enormes entre palabras.
            cuerpo.append("{\\raggedright\\begin{itemize}\n%s\n\\end{itemize}\\par}"
                          % "\n".join("\\item %s" % conv.en_linea(x) for x in items))
        elif clave in ("vocabulario", "modulos", "reparacion") and items:
            # son nombres de Lean: se escriben como código, uno a uno
            cuerpo.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                "\\item %s" % ", ".join(codigo_en_linea(n.strip())
                                        for n in x.split(",") if n.strip())
                for x in items))
        elif clave == "decisor" and items:
            filas = []
            for x in items:
                nombre, _, que = x.partition(" — ")
                filas.append("\\item %s%s" % (codigo_en_linea(nombre.strip()),
                                             " — %s" % conv.en_linea(que) if que else ""))
            cuerpo.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(filas))
        elif items:
            cuerpo.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                "\\item %s" % conv.en_linea(x) for x in items))
        if p.get("respaldo"):
            cuerpo.append("{\\footnotesize\\color{tinta2}\\textbf{En qué se apoya:} %s.\\par}"
                          % conv.en_linea(p["respaldo"]))
        out.append("\\begin{paso}{%d · %s}\n%s\n\\end{paso}"
                   % (i, conv.en_linea(p.get("titulo") or ""), "\n\n".join(cuerpo)))
    return "\n\n".join(out)


def apagadas_tex(conv, apagadas: list, nombre_en_codigo: bool = True,
                 etiqueta: str = "Por qué no corrió") -> str:
    """Lo que no corrió, con lo que hace y por qué no corrió. `nombre_en_codigo`: el
    nombre es el de una capacidad del código (consulta) o una frase (revisión)."""
    filas = []
    for a in apagadas or []:
        nombre = a.get("nombre") or "?"
        linea = "\\item %s" % (codigo_en_linea(nombre) if nombre_en_codigo
                               else "\\textbf{%s}" % texto(nombre))
        if a.get("que_hace"):
            linea += " — %s." % conv.en_linea(a["que_hace"]).rstrip(".")
        if a.get("por_que"):
            linea += " \\emph{%s:} %s." % (texto(etiqueta),
                                           conv.en_linea(a["por_que"]).rstrip("."))
        filas.append(linea)
    return ("{\\raggedright\\begin{itemize}\n%s\n\\end{itemize}\\par}" % "\n".join(filas)
            if filas else "")


def etapas_tex(conv, etapas) -> str:
    """«Quién hace qué»: (qué, quién, cómo, si gasta modelo), en una tabla."""
    filas = ["%s & %s & %s & %s \\\\" % (texto(q), texto(quien), conv.en_linea(como),
                                         texto(modelo))
             for q, quien, como, modelo in etapas]
    return _tabla_larga("\\footnotesize", (0.25, 0.15, 0.40, 0.20),
                        ("Qué", "Quién", "Cómo", "Llamadas al modelo"), filas)


def glosario_tex(conv, terminos) -> str:
    """(término, qué es) en una lista de descripciones."""
    return ("\\begin{description}[leftmargin=1.6em,itemsep=1pt,font=\\sffamily\\bfseries\\small]\n"
            + "\n".join("\\item[%s] %s" % (texto(t), conv.en_linea(d)) for t, d in terminos)
            + "\n\\end{description}\n")


def separar_codigo(respuesta: str, lean_code: str = "") -> tuple:
    """(la respuesta sin su cola de insignia y código, el código)."""
    r = respuesta or ""
    m = _COLA.search(r)
    if m:
        return r[:m.start()].rstrip(), (lean_code or m.group(1)).strip()
    if lean_code:
        m = _SOLO_CODIGO.search(r)
        if m and m.group(1).strip() == lean_code.strip():
            return r[:m.start()].rstrip(), lean_code.strip()
    return r, (lean_code or "").strip()


class Informe:
    """Lo que hace falta para componer el informe de UNA consulta.

    `tex()` devuelve el documento y deja en `self.figuras` el plan de cada
    figura que entró, para comprobarlas después con las cajas reales.
    """

    #: de qué página viene la consulta, y cómo se llama lo que el alumno dio
    ORIGENES = {
        "chat": ("Tu pregunta", "Informe de tu consulta"),
        "verificador": ("Lo que subiste", "Informe del Verificador"),
        "consultores": ("Tu pregunta", "Informe de Consultores Avanzados"),
        # un enunciado que el Verificador sacó de un documento entero
        "documento": ("El enunciado", "Informe de un enunciado del documento"),
    }

    def __init__(self, consulta: str, respuesta: str, explic: Optional[dict] = None,
                 lean_code: str = "", veredicto: str = "", area: str = "",
                 modelo: str = "", momento: Optional[datetime] = None,
                 segundos: Optional[float] = None, origen: str = "chat",
                 encargo: str = "", adjunto: str = "", pie: str = "",
                 cita: str = "", donde: str = "", primera_pagina: int = 1):
        self.origen = origen if origen in self.ORIGENES else "chat"
        #: el número de su primera hoja: dentro del PDF de un documento, los
        #: informes siguen la numeración del resumen
        self.primera_pagina = max(1, int(primera_pagina or 1))
        #: lo que la página le pidió al sistema («Verificar demostración»,
        #: «Candidato 2 de 3»…), y el nombre del fichero que se subió
        self.encargo = (encargo or "").strip()
        self.adjunto = (adjunto or "").strip()
        #: lo que va en el pie de cada página; dentro del PDF de un documento,
        #: a qué enunciado pertenece la página («enunciado 3 de 5»)
        self.pie = (pie or "").strip()
        #: en el modo documento, lo que dice el documento con sus palabras y
        #: dónde lo dice («Def. 2.1»): Lean comprueba el enunciado, no la cita
        self.cita = (cita or "").strip()
        self.donde = (donde or "").strip()
        self.consulta = (consulta or "").strip()
        self.respuesta, self.codigo = separar_codigo(respuesta, lean_code)
        self.explic = explic or {}
        # LA LECTURA, UNA VEZ. El núcleo la pone delante de la respuesta para
        # el chat, y el informe la cuenta en la sección 1: salía dos veces
        # seguidas, la segunda sin su punto final (15-11-2026).
        if (self.explic.get("entrada") or {}).get("lectura"):
            self.respuesta = _BLOQUE_DE_LECTURA.sub("", self.respuesta, count=1).lstrip()
        self.veredicto = veredicto or ""
        self.area = area or ""
        self.modelo = modelo or ""
        self.momento = momento or datetime.now()
        self.segundos = segundos
        self.figuras: list = []
        self.conv: Optional[Conversor] = None

    # ── piezas ───────────────────────────────────────────────────────────
    def _paso(self, clave: str) -> dict:
        for p in self.explic.get("pasos") or []:
            if p.get("clave") == clave:
                return p
        return {}

    def _nodo(self, n: dict) -> str:
        return "%s {\\footnotesize(%s)}" % (texto(n.get("es") or n.get("nombre") or n["id"]),
                                           codigo_en_linea(n["id"]))

    def _nombres(self, xs: list, tope: int = 8) -> str:
        return _lista([codigo_en_linea(x) for x in xs], tope)

    def _figura(self, sub: Optional[dict], clave: str, pie: str, con_motivo: bool = False,
                altos: Optional[dict] = None, sin_figura=()) -> str:
        """Una figura con su leyenda y su pie, o la tabla de sus flechas si el
        dibujo no pasó la comprobación."""
        if not sub or not sub.get("nodos"):
            return ""
        if clave in sin_figura:
            return self._tabla_de_flechas(sub, pie)
        fig = gt.figura(sub, clave, con_motivo=con_motivo, altos=(altos or {}).get(clave))
        if not fig:
            return ""
        self.figuras.append(fig)
        n = len(self.figuras)
        omitidos = ""
        if sub.get("omitidos"):
            omitidos = (" No caben en el dibujo %d nodos más: %s."
                        % (len(sub["omitidos"]), self._nombres(sub["omitidos"], 10)))
        cruces = ""
        if fig["cruces_entre_flechas"]:
            cruces = (" Hay %d %s entre flechas que no se %s evitar; ninguna flecha pasa "
                      "por un nodo que no sea su origen o su destino."
                      % (fig["cruces_entre_flechas"],
                         "cruce" if fig["cruces_entre_flechas"] == 1 else "cruces",
                         "puede" if fig["cruces_entre_flechas"] == 1 else "pueden"))
        return ("\\par\\medskip\\noindent\\begin{minipage}{\\linewidth}\\centering\n"
                + fig["tex"]
                + "\n\\par\\medskip\n{\\footnotesize\\raggedright\\color{tinta2} "
                + gt.leyenda(fig) + "\\par}\n\\smallskip\n"
                + "{\\small\\raggedright\\textbf{Figura %d.} %s%s%s\\par}\n"
                % (n, pie, omitidos, cruces)
                + "\\end{minipage}\\par\\medskip\n")

    def _tabla_de_flechas(self, sub: dict, pie: str) -> str:
        """Lo mismo que diría el dibujo, en una tabla: los nodos y las flechas."""
        por_id = {n["id"]: n for n in sub["nodos"]}
        filas = []
        for f in sub.get("flechas") or []:
            if f["de"] in por_id and f["a"] in por_id:
                filas.append("%s & %s & %s \\\\" % (
                    self._nodo(por_id[f["de"]]), self._nodo(por_id[f["a"]]),
                    texto(_TIPO_DE_FLECHA.get(f.get("tipo"), f.get("tipo") or ""))))
        sueltos = [n for n in sub["nodos"]
                   if not any(f["de"] == n["id"] or f["a"] == n["id"]
                              for f in sub.get("flechas") or [])]
        out = ["\\par\\smallskip{\\small %s Aquí va en tabla y no en dibujo: el dibujo no "
               "se pudo componer sin que algo quedara encima de algo, y así no se "
               "entrega.}\\par" % pie]
        if filas:
            out += ["\\par\\smallskip\\noindent\\begingroup\\small",
                    "\\begin{tabularx}{\\linewidth}{YYl}", "\\toprule",
                    "\\textbf{De} & \\textbf{A} & \\textbf{Flecha} \\\\", "\\midrule"]
            out += filas
            out += ["\\bottomrule", "\\end{tabularx}\\endgroup\\par"]
        if sueltos:
            out.append("{\\small Sin flechas con los demás: %s.}\\par"
                       % ", ".join(self._nodo(n) for n in sueltos))
        return "\n".join(out) + "\n"

    # ── secciones ────────────────────────────────────────────────────────
    def _cabecera(self) -> str:
        datos = [_fecha(self.momento)]
        if self.modelo:
            datos.append("modelo: %s" % texto(self.modelo))
        if self.area:
            datos.append("área: %s" % texto(AREAS.get(self.area, self.area)))
        if self.segundos:
            datos.append("%s s" % ("%.0f" % self.segundos))
        return ("{\\sffamily\\bfseries\\LARGE\\color{marca}METAMATEMÁTICO}\\par\\vspace{-3pt}\n"
                "{\\sffamily\\large\\color{tinta2}%s}\\par\\vspace{1pt}\n"
                "{\\sffamily\\footnotesize\\color{tinta3}%s}\\par\n\\raya\n"
                % (texto(self.ORIGENES[self.origen][1]), " \\ · \\ ".join(datos)))

    def _caja_del_veredicto(self) -> str:
        from nucleo.explicabilidad import VEREDICTO, veredicto_de_un_enunciado
        c = self.conv
        if self.veredicto in VEREDICTOS:
            titulo, color = VEREDICTOS[self.veredicto]
            cuerpo = (veredicto_de_un_enunciado(self.veredicto) if self.origen == "documento"
                      else VEREDICTO.get(self.veredicto, ""))
            if not cuerpo:
                try:
                    from nucleo.consultores.explicacion import ESTADOS
                    cuerpo = next((f for k, f in ESTADOS.values() if k == self.veredicto), "")
                except Exception:                               # noqa: BLE001
                    cuerpo = ""
            cuerpo = cuerpo[:1].upper() + cuerpo[1:]
            guia = ("Lo que está comprobado es el código de la sección 3. La explicación "
                    "de la sección 2 la escribió un modelo de lenguaje a partir de ese "
                    "código: sirve para entender, pero quien verifica es Lean."
                    if self.veredicto in ("verificado", "refutado", "lean_acepta") else
                    "La explicación de la sección 2 la escribió un modelo de lenguaje y "
                    "en esta consulta no tiene detrás una prueba verificada: léela como "
                    "una explicación, no como algo comprobado.")
            return ("\\begin{veredicto}{%s}{%s}\n%s\\par\\smallskip\n%s\n\\end{veredicto}\n"
                    % (color, texto(titulo), c.en_linea(cuerpo), texto(guia)))
        return ("\\begin{veredicto}{gris}{Respuesta sin verificación formal}\n"
                "Esta respuesta no pasó por Lean: es una explicación escrita por un modelo "
                "de lenguaje, sin una prueba comprobada detrás.\n\\end{veredicto}\n")

    def _seccion_pregunta(self) -> str:
        c = self.conv
        entrada = self.explic.get("entrada") or {}
        # Lo que el ALUMNO dio. En el chat es su pregunta; en el Verificador,
        # el texto del fichero: la página lo envuelve en unas instrucciones, y
        # esas instrucciones no son la pregunta del alumno.
        original = (self.consulta if self.origen != "chat"
                    else (entrada.get("original") or self.consulta or "")).strip()
        if len(original) > 4000:
            original = original[:4000].rstrip() + " …"
        out = ["\\section{%s}" % texto(self.ORIGENES[self.origen][0])]
        if self.origen == "consultores" and self.encargo:
            out.append("Este informe es del %s que escribió el modelo." % texto(self.encargo))
        elif self.origen == "documento":
            out.append("%s del fichero %s. El modelo lo sacó del documento y lo escribió "
                       "para que se pueda comprobar solo, con sus hipótesis y con las "
                       "definiciones que necesita; esto es lo que se formalizó en Lean:"
                       % (texto(self.encargo or "Un enunciado"),
                          codigo_en_linea(self.adjunto or "subido")))
        elif self.adjunto or self.encargo:
            datos = []
            if self.adjunto:
                datos.append("el fichero %s" % codigo_en_linea(self.adjunto))
            if self.encargo:
                datos.append("con el encargo «%s»" % texto(self.encargo))
            out.append("Se analizó %s." % ", ".join(datos))
        out.append("\\begin{pregunta}\n%s\n\\end{pregunta}" % c.convertir(original))
        if self.origen == "documento" and self.cita:
            cita = self.cita if len(self.cita) <= 2500 else self.cita[:2500].rstrip() + " …"
            out.append("Lo que dice el documento%s, con sus palabras:"
                       % ((" (%s)" % texto(self.donde)) if self.donde else ""))
            out.append("\\begin{cita}\n%s\n\\end{cita}" % c.convertir(cita))
            out.append("Lean comprueba el enunciado de arriba, no la cita. Que digan lo "
                       "mismo no lo comprueba el sistema: compáralos tú.")
        idioma = self._paso("idioma")
        leida = (entrada.get("leida") or "").strip()
        if entrada.get("traducida") and leida and leida != original:
            if len(leida) > 2500:
                leida = leida[:2500].rstrip() + " …"
            from nucleo.explicabilidad import quien_traduce
            out.append("Para buscar, %s se tradujo al inglés, porque los nombres de "
                       "Mathlib, sus mapas y los ejemplos están en inglés. Lo tradujo %s. "
                       "Esto es lo que leyó la búsqueda%s:"
                       % ({"chat": "tu pregunta", "documento": "el enunciado"}
                          .get(self.origen, "el texto"),
                          texto(quien_traduce(entrada.get("traductor") or "")),
                          "" if self.origen in ("chat", "documento")
                          else " —con las instrucciones que la página le pone delante—"))
            out.append("\\begin{leido}\n%s\n\\end{leido}" % c.convertir(leida))
            if self.origen == "documento":
                out.append("Lo que se formaliza no es esa frase: es el enunciado en español. "
                           "Si la frase no dice lo mismo, lo que se pierde es la búsqueda: los "
                           "nombres de Mathlib que se ofrecen pueden no ser los del tema.")
            else:
                out.append("Lo que se formaliza no es esa frase: son tus palabras, tal como "
                           "las escribiste. Si la frase no dice lo que preguntaste, lo que se "
                           "pierde es la búsqueda: los nombres de Mathlib que se ofrecen pueden "
                           "no ser los del tema.")
            if idioma.get("respaldo"):
                out.append("{\\footnotesize\\color{tinta2}En qué se apoya esto: %s.\\par}"
                           % c.en_linea(idioma["respaldo"]))
        elif idioma.get("detalle") and not entrada:
            out.append(c.en_linea(idioma["detalle"]))
            if idioma.get("items"):
                out.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                    "\\item %s" % c.en_linea(i) for i in idioma["items"]))
        lectura = (entrada.get("lectura") or "").strip()
        if lectura:
            from nucleo.explicabilidad import partes_de_la_lectura
            tomada, otras = partes_de_la_lectura(lectura)
            frase = ("La pregunta admitía más de una lectura. El formalizador declaró cuál "
                     "tomó: «%s»." % c.en_linea(tomada))
            if otras:
                frase += " También cabía: %s." % c.en_linea(otras)
            out.append(frase)
        return "\n\n".join(out) + "\n"

    def _seccion_respuesta(self) -> str:
        cuerpo = self.conv.convertir(self.respuesta)
        if not cuerpo.strip():
            return ""
        return "\\section{La respuesta}\n" + cuerpo + "\n"

    def _seccion_codigo(self) -> str:
        if not self.codigo:
            return ""
        c = self.conv
        lean = self._paso("lean")
        if self.veredicto in ("verificado", "lean_acepta"):
            intro = ("Este es el código que Lean compiló contra Mathlib y aceptó. Está tal "
                     "cual: puedes copiarlo y comprobarlo tú.")
        elif self.veredicto == "refutado":
            intro = ("Este es el código que Lean aceptó. Demuestra la negación de lo que "
                     "preguntaste.")
        elif self.veredicto:
            intro = ("Este es el código que se quiso comprobar con Lean. No quedó comprobado "
                     "entero.")
        else:
            intro = "Este es el código que acompaña a la respuesta."
        out = ["\\section{El código de Lean}", texto(intro)]
        if lean.get("detalle") and self.veredicto not in ("verificado", "lean_acepta"):
            out.append(c.en_linea(lean["detalle"]))
        out.append(bloque_de_codigo(self.codigo, "lean", numerado=True))
        return "\n\n".join(out) + "\n"

    def _tabla_de_la_busqueda(self, sub: dict) -> str:
        por_id = {n["id"]: n for n in sub["nodos"]}
        filas = []
        for n in sub["nodos"]:
            if n["papel"] == "activado":
                papel = "lo activaron tus palabras"
                nombres = (self._nombres(n.get("nombres") or [], 6) if n.get("nombres")
                           else "ninguno")
            else:
                de = [por_id[f["a"]] for f in sub["flechas"]
                      if f["de"] == n["id"] and f["tipo"] == "DEPENDENCY"
                      and por_id.get(f["a"], {}).get("papel") == "activado"]
                papel = ("requisito de %s" % _lista(
                    [texto(x.get("es") or x["id"]) for x in de], 3) if de
                    else "requisito de un concepto activado")
                nombres = "—"
            filas.append("%s & %s & %s & %s \\\\" % (
                self._nodo(n), texto(gt.CLASES.get(n.get("clase"), gt.CLASES["CONCEPTO"])[1]),
                papel, nombres))
        return _tabla_larga(
            "\\footnotesize", (0.29, 0.11, 0.27, 0.33),
            ("Nodo", "Clase", "Por qué está",
             "Nombres de Mathlib que se le pasaron al modelo"), filas)

    def _tabla_de_tacticas(self, sub: dict) -> str:
        """Una fila por GRUPO de conceptos que van a las mismas tácticas.

        Una fila por concepto repetía la misma lista cuatro veces en la
        consulta del teorema espectral: los cuatro iban a simp, rw y aesop."""
        por_id = {n["id"]: n for n in sub["nodos"]}
        grupos: "OrderedDict[tuple, list]" = OrderedDict()
        for n in sub["nodos"]:
            if n["papel"] != "activado":
                continue
            ts = tuple(por_id[f["a"]]["id"] for f in sub["flechas"]
                       if f["de"] == n["id"] and por_id.get(f["a"], {}).get("papel") == "tactica")
            grupos.setdefault(ts, []).append(n)
        filas = []
        for ts, ns in grupos.items():
            filas.append("%s & %s \\\\" % (
                "; ".join(self._nodo(n) for n in ns),
                _lista([texto(por_id[t].get("es") or t) for t in ts], 9) or "—"))
        return _tabla_larga("\\small", (0.5, 0.5),
                            ("Conceptos activados", "Tácticas a las que el grafo los une "
                             "con una flecha"), filas)

    def _tabla_de_lean(self, sub: dict) -> str:
        """De lo que Lean dijo que usó a los nodos que eso enciende.

        UNA FILA POR CONSTANTE, con todos los nodos que enciende. Agrupar por
        nodo repetía la misma constante —`CompleteSpace` salía dos veces, una
        por Espacios de Banach y otra por Espacios de Hilbert— y el alumno no
        veía que es UNA cosa la que enciende dos nodos.
        """
        por_id = {n["id"]: n for n in sub["nodos"]}
        lemas = {l["nombre"]: l for l in sub.get("lemas") or []}

        def _nodos(ids):
            return _lista([self._nodo(por_id[i]) if i in por_id
                           else codigo_en_linea(i) for i in ids], 4)

        # constante -> nodos, por dónde apareció
        del_enunciado, de_la_prueba = OrderedDict(), OrderedDict()
        for n in sub["nodos"]:
            if n["papel"] == "enunciado":
                for c in n.get("por") or []:
                    del_enunciado.setdefault(c, []).append(n["id"])
                for c in n.get("tambien") or []:
                    if c not in lemas:
                        de_la_prueba.setdefault(c, []).append(n["id"])
            else:
                for c in n.get("por") or []:
                    if c not in lemas:
                        de_la_prueba.setdefault(c, []).append(n["id"])

        filas = []
        for c, ids in del_enunciado.items():
            filas.append((codigo_en_linea(c), "en el enunciado que Lean aceptó", _nodos(ids)))
        for l in list(lemas.values())[:12]:
            filas.append((codigo_en_linea(l["nombre"]),
                          "en la prueba: un lema de Mathlib",
                          _nodos(l["nodos"]) if l["nodos"]
                          else "ninguno todavía: está fuera del grafo"))
        if len(lemas) > 12:
            filas.append(("y %d lemas más" % (len(lemas) - 12), "en la prueba", "—"))
        for c, ids in de_la_prueba.items():
            filas.append((codigo_en_linea(c), "solo en la prueba: una definición",
                          _nodos(ids)))
        definiciones = (sub.get("fuera") or {}).get("definiciones") or []
        if definiciones:
            filas.append((self._nombres(definiciones, 10), "una definición de Mathlib",
                          "ninguno todavía: está fuera del grafo"))
        if sub.get("portadores"):
            filas.append((texto(", ".join(_PORTADOR.get(p, p) for p in sub["portadores"])),
                          "un tipo de número: dice dónde vive el enunciado",
                          "ninguno, a propósito"))
        if not filas:
            return ""
        return _tabla_larga("\\footnotesize", (0.36, 0.26, 0.38),
                            ("Lo que Lean usó", "Dónde", "Nodo del grafo que enciende"),
                            ["%s & %s & %s \\\\" % f for f in filas])

    def _arbol_de_mathlib(self, mathlib: dict) -> str:
        """Las carpetas de Mathlib que tocó la prueba, como árbol de carpetas.

        Lo dibuja `dirtree`, el paquete de LaTeX para árboles de directorios:
        una línea por carpeta, con su línea de unión a la izquierda, sin
        cruces. En cada módulo, lo que se usó de él; en cada carpeta que es un
        nodo o un área del grafo, cuál. (Con `forest` las líneas de unión
        pasaban por encima del texto.)
        """
        nodos = mathlib.get("arbol") or []
        if not nodos:
            return ""
        from nucleo.graph.nombres_es import NOMBRES

        def _rotulo(n: dict) -> str:
            # TODO entre llaves: `dirtree` corta cada entrada en el primer
            # punto, y los nombres de Lean están llenos de puntos
            partes = [texto(n["rotulo"])]
            if n.get("constantes"):
                cs = n["constantes"]
                lista = ", ".join(codigo_en_linea(c) for c in cs[:4])
                if len(cs) > 4:
                    lista += " y %d más" % (len(cs) - 4)
                partes = ["\\textbf{%s}:\\ %s" % (texto(n["rotulo"]), lista)]
            if n.get("area"):
                partes.append("{\\footnotesize\\color{azul}\\quad área del grafo: %s}"
                              % texto(NOMBRES.get(n["area"], n["area"]).replace("Área · ", "")))
            if n.get("nodo"):
                partes.append("{\\footnotesize\\color{verde}\\quad es el nodo %s del grafo}"
                              % codigo_en_linea(n["nodo"]))
            return "{%s}" % "".join(partes)

        lineas = [".%d %s. " % (n["hondura"] + 1, _rotulo(n)) for n in nodos]
        arbol = ("\\begingroup\\small\n"
                 "\\setlength{\\DTbaselineskip}{14pt}\n"
                 "\\DTsetlength{0.3em}{1.4em}{0.3em}{0.5pt}{1.5pt}\n"
                 "\\renewcommand*{\\DTstyle}{\\rmfamily}\n"
                 "\\dirtree{%%\n%s\n}\n\\endgroup" % "\n".join(lineas))
        pie = ("{\\small\\raggedright\\textbf{Árbol de carpetas de Mathlib.} Cada línea es "
               "una carpeta o un módulo; tras los dos puntos, lo que la prueba usó de ese "
               "módulo. En azul, las carpetas que son áreas del grafo; en verde, las que "
               "son nodos del grafo.\\par}")
        # EL ÁRBOL NO SE PARTE (15-11-2026): la raíz «Mathlib» quedaba sola al
        # pie de una página y el resto en la siguiente. Hasta 30 líneas —unos
        # 15 cm— va entero en una caja, con su pie; más largo, se deja partir.
        if len(nodos) <= 30:
            return ("\\par\\smallskip\\noindent\\begin{minipage}{\\linewidth}\n%s\n"
                    "\\par\\smallskip\n%s\n\\end{minipage}\\par\\smallskip\n" % (arbol, pie))
        return "\\par\\smallskip\n%s\n\\par\\smallskip\n%s\n" % (arbol, pie)

    def _seccion_mathlib(self, mathlib: Optional[dict]) -> str:
        if not mathlib or not mathlib.get("constantes"):
            return ""
        filas = mathlib["constantes"]
        modulos = sorted({f["modulo"] for f in filas})
        cifras = (self.explic.get("grafos") or {}).get("grafo") or {}
        n_mod, n_areas = cifras.get("modulos"), cifras.get("areas_de_mathlib")
        # «sus primeras carpetas son las áreas del grafo» no era cierto: lo son
        # las que nombran un área de las matemáticas (22), no `Tactic`, `Lean`
        # o `Util` (15-11-2026).
        out = ["\\subsection{En Mathlib: dónde vive lo que usó Lean}",
               "Cada cosa que Lean usó está declarada en un módulo de Mathlib, y es Lean "
               "quien dice cuál: no se adivina por el nombre. Las carpetas de Mathlib son "
               "también parte del grafo de conceptos: %s de sus carpetas de primer nivel "
               "—las que nombran un área de las matemáticas— son las \\emph{áreas} del "
               "grafo, y %s de sus carpetas de segundo nivel son nodos del grafo, los que "
               "el sistema llama \\emph{módulos de Mathlib}. Esta prueba usó %d %s de %d %s:"
               % (("%d" % n_areas) if n_areas else "las",
                  ("%d" % n_mod) if n_mod else "algunas",
                  len(filas), "constante" if len(filas) == 1 else "constantes",
                  len(modulos), "módulo" if len(modulos) == 1 else "módulos")]
        out.append(self._arbol_de_mathlib(mathlib))
        areas, carpetas = mathlib.get("areas") or [], mathlib.get("carpetas") or []
        from nucleo.graph.nombres_es import NOMBRES
        frase = []
        if areas:
            frase.append("%s %s" % ("el área" if len(areas) == 1 else "las áreas", _lista(
                ["%s (%s)" % (texto(NOMBRES.get(a, a).replace("Área · ", "")),
                              codigo_en_linea(a)) for a in areas], 6)))
        if carpetas:
            frase.append("%s %s" % ("el nodo de módulo" if len(carpetas) == 1
                                    else "los nodos de módulo", self._nombres(carpetas, 6)))
        if frase:
            out.append("Del grafo, la prueba pasó por %s." % " y ".join(frase))
        sin_carpeta = sorted({f["modulo"] for f in filas
                              if f["modulo"].startswith("Mathlib.") and not f["carpeta"]})
        if sin_carpeta:
            out.append("{\\footnotesize\\color{tinta2}%d %s no %s dentro de ninguna "
                       "carpeta que sea nodo del grafo: el grafo solo los ve por su área.\\par}"
                       % (len(sin_carpeta), "módulo" if len(sin_carpeta) == 1 else "módulos",
                          "cae" if len(sin_carpeta) == 1 else "caen"))
        return "\n\n".join(o for o in out if o) + "\n"

    def _seccion_grafo(self, altos: dict, sin_figura) -> str:
        g = self.explic.get("grafos") or {}
        if not g:
            return ""
        c = self.conv
        busqueda, tacticas = g.get("busqueda") or {}, g.get("tacticas") or {}
        lean, comparacion = g.get("lean"), g.get("comparacion")
        # LA SECCIÓN VA SIEMPRE QUE HAYA RASTRO, también cuando no se activó
        # nada: que el grafo no encontrara nada es parte de lo que pasó, y
        # callarlo deja al alumno sin saber por qué el modelo trabajó a ciegas.
        out = ["\\section{El recorrido en el grafo de conceptos}"]
        cifras = g.get("grafo") or {}
        intro = "El sistema guarda las matemáticas que conoce en un grafo de conceptos"
        if cifras.get("nodos") and cifras.get("flechas"):
            intro += (": %s nodos y %s flechas entre ellos"
                      % (_miles(cifras["nodos"]), _miles(cifras["flechas"])))
        intro += (". Tu consulta tocó una parte pequeña, y aquí está. Cada figura es un "
                  "\\emph{subcarcaj}: unos nodos del grafo y \\emph{todas} las flechas del "
                  "grafo que hay entre ellos, sin añadir ni quitar ninguna. Con las "
                  "identidades de sus nodos y las composiciones de sus flechas, cada uno "
                  "genera una subcategoría de la categoría del grafo. En cada nodo va su "
                  "nombre y, debajo, su identificador en el grafo.")
        out.append(intro)

        # ── la búsqueda ──────────────────────────────────────────────────
        paso = self._paso("grafo")
        if self.origen == "consultores":
            # EN ESTE CAMINO NO HAY BÚSQUEDA, y se dice. Enseñar lo que la
            # pregunta «activaría» en el grafo sería enseñar algo que aquí no
            # pasó: el modelo escribe los candidatos sin el grafo.
            out.append("\\subsection{La búsqueda: en este camino no la hay}")
            out.append("En Consultores Avanzados el modelo escribe los candidatos sin el "
                       "grafo de conceptos: tu pregunta no se compara con los nodos y no se "
                       "le pasan nombres de Mathlib comprobados. Por eso no hay subcarcaj de "
                       "búsqueda. Lo que sí hay es lo que Lean dijo que usó este candidato, "
                       "llevado al grafo y a Mathlib.")
        elif busqueda.get("nodos"):
            out.append("\\subsection{La búsqueda: lo que activaron tus palabras}")
            activados = [n for n in busqueda["nodos"] if n["papel"] == "activado"]
            requisitos = [n for n in busqueda["nodos"] if n["papel"] == "requisito"]
            frase = ("Las palabras de tu pregunta se comparan con las palabras clave de "
                     "cada nodo. Así se %s %d %s"
                     % ("activó" if len(activados) == 1 else "activaron", len(activados),
                        "nodo" if len(activados) == 1 else "nodos"))
            if requisitos:
                frase += (", y el grafo añade %d que tiene como requisito de %s"
                          % (len(requisitos), "ese" if len(activados) == 1 else "esos"))
            frase += (". Esto pasa \\emph{antes} de que Lean diga nada: es lo que se le dio "
                      "al modelo para escribir la formalización.")
            out.append(frase)
            out.append(self._figura(
                busqueda, "b", "El subcarcaj de la búsqueda: los nodos que activaron tus "
                "palabras y los que el grafo les pone como requisito.",
                altos=altos, sin_figura=sin_figura))
            out.append(self._tabla_de_la_busqueda(busqueda))
            if busqueda.get("temas"):
                out.append("Además de los nodos del grafo, el modelo recibió nombres de los "
                           "mapas temáticos de Mathlib: %s." % "; ".join(
                               "%s (%s)" % (texto(str(k).replace("Mathlib · ", "")),
                                            self._nombres(v, 4))
                               for k, v in busqueda["temas"].items()))
            if paso.get("respaldo"):
                out.append("{\\footnotesize\\color{tinta2}%s\\par}" % c.en_linea(paso["respaldo"]))
        else:
            out.append("\\subsection{La búsqueda: lo que activaron tus palabras}")
            out.append(c.en_linea(paso.get("detalle") or "Ningún nodo del grafo se activó "
                                  "con las palabras de tu pregunta: el modelo trabajó sin "
                                  "vocabulario del grafo."))

        # ── las tácticas ─────────────────────────────────────────────────
        if tacticas.get("nodos"):
            out.append("\\subsection{De esos conceptos a las tácticas y las estrategias}")
            out.append("En el grafo, cada concepto está unido con flechas a tácticas de "
                       "Lean, y cada táctica a estrategias de prueba. El modelo recibe "
                       "esto en su prompt de sistema como una sugerencia; qué táctica "
                       "cierra de verdad la prueba lo decide Lean.")
            # CUÁNTO DICE ESTO DE TU PREGUNTA (15-11-2026): casi nada, cuando
            # los conceptos activados van a las tácticas a las que va casi
            # todo el grafo. Se dice con la cuenta del grafo entero.
            for g_ in tacticas.get("comunes") or []:
                if len(g_.get("tacticas") or []) and g_.get("de") and \
                        g_.get("conceptos", 0) * 2 >= g_["de"]:
                    nombres_t = [texto(next((n.get("es") for n in tacticas["nodos"]
                                             if n["id"] == t), t)) for t in g_["tacticas"]]
                    nombres_t = (", ".join(nombres_t[:-1]) + " y " + nombres_t[-1]
                                 if len(nombres_t) > 1 else nombres_t[0])
                    out.append("Ojo con cuánto dice esto de tu pregunta: %s de los %s "
                               "conceptos del grafo van exactamente a %s, como %s. Es lo "
                               "que el grafo dice de casi todo, no algo propio de lo que "
                               "preguntaste."
                               % (g_["conceptos"], g_["de"], nombres_t,
                                  "el concepto que activaste" if len(g_["activados"]) == 1
                                  else "los %d conceptos que activaste" % len(g_["activados"])))
            prueba = gt.figura(tacticas, "t")
            if prueba and prueba["cruces_entre_flechas"] <= TOPE_DE_CRUCES:
                out.append(self._figura(
                    tacticas, "t", "De los conceptos activados a sus tácticas, y de las "
                    "tácticas a las estrategias.", altos=altos, sin_figura=sin_figura))
            else:
                # Con varios conceptos unidos a las mismas tácticas las flechas
                # se cruzan sin remedio. Se dan en tabla, y se dibuja la parte
                # que sí queda limpia: de las tácticas a las estrategias.
                n_cruces = prueba["cruces_entre_flechas"] if prueba else 0
                out.append("Las flechas de los conceptos a las tácticas son muchas para "
                           "dibujarlas sin que se crucen (%d cruces en el mejor orden), así "
                           "que van en tabla: cada concepto de una fila está unido con una "
                           "flecha del grafo a cada táctica de esa fila." % n_cruces)
                out.append(self._tabla_de_tacticas(tacticas))
                herramientas = [n for n in tacticas["nodos"] if n["papel"] != "activado"]
                ids = {n["id"] for n in herramientas}
                solo = {"nodos": herramientas,
                        "flechas": [f for f in tacticas["flechas"]
                                    if f["de"] in ids and f["a"] in ids]}
                if solo["flechas"]:
                    out.append(self._figura(
                        solo, "t", "De las tácticas asociadas a las estrategias de prueba "
                        "en las que entran.", altos=altos, sin_figura=sin_figura))

        # ── lo que salió de Lean ─────────────────────────────────────────
        out.append("\\subsection{El resultado: lo que usó Lean}")
        deco = self._paso("decodificado")
        if lean:
            out.append(("Esto ya no sale de tus palabras. " if self.origen != "consultores"
                        else "Esto sale de Lean, no del modelo. ")
                       + "Cuando Lean acepta un enunciado se "
                       "le pregunta qué constantes de Mathlib aparecen en él y en qué lemas "
                       "se apoya la prueba, y cada una se lleva al nodo del grafo que la "
                       "nombra. Dos reglas, las dos exactas: una constante que es el nombre "
                       "en Lean de un nodo enciende ese nodo; un lema usado en la prueba "
                       "enciende los nodos cuyas constantes aparecen en su enunciado.")
            if lean.get("declaraciones"):
                out.append("Lo que Lean aceptó: %s." % self._nombres(lean["declaraciones"], 6))
            tabla = self._tabla_de_lean(lean)
            if tabla:
                out.append(tabla)
            if lean.get("maquinaria"):
                out.append("{\\footnotesize\\color{tinta2}Otras %d constantes eran maquinaria "
                           "de Lean —instancias, notación, lógica— y no se listan.\\par}"
                           % lean["maquinaria"])
            if lean.get("nodos"):
                out.append(self._figura(
                    lean, "l", "El subcarcaj que salió de Lean. En cada nodo, debajo de su "
                    "identificador, la constante o el lema por el que se encendió.",
                    con_motivo=True, altos=altos, sin_figura=sin_figura))
            else:
                out.append("Ningún nodo del grafo nombra lo que Lean usó en esta consulta, "
                           "así que no hay subcarcaj que dibujar. Lo que Lean usó y el "
                           "grafo no nombra todavía está en la tabla.")
            if lean.get("con_sorry"):
                out.append("La prueba quedó con un hueco (\\cod{sorry}): lo de arriba es del "
                           "enunciado y de lo que sí se llegó a escribir.")
            out.append(self._seccion_mathlib(g.get("mathlib")))
        else:
            out.append(c.en_linea(deco.get("detalle") or "Lean no llegó a decir qué usó, "
                                  "así que no hay nada que llevar al grafo."))

        # ── los dos juntos ───────────────────────────────────────────────
        # (en Consultores no hay palabras activadas con las que comparar)
        if comparacion and comparacion.get("nodos") and self.origen != "consultores":
            out.append("\\subsection{Lo que se creyó y lo que pasó}")
            por_papel = {}
            for n in comparacion["nodos"]:
                por_papel.setdefault(n["papel"], []).append(n)
            frases = []
            if por_papel.get("confirmado"):
                frases.append("De lo que activaron tus palabras, Lean confirmó: %s."
                              % ", ".join(self._nodo(n) for n in por_papel["confirmado"]))
            elif busqueda.get("nodos"):
                frases.append("De lo que activaron tus palabras, Lean no usó nada.")
            # «Lean no lo usó» solo se puede decir de un nodo que Lean PODÍA
            # encender. Uno sin constantes de Lean no está desmentido.
            no_usados = [n for n in por_papel.get("palabras", []) if not n.get("sin_denotacion")]
            sin_voz = [n for n in por_papel.get("palabras", []) if n.get("sin_denotacion")]
            if no_usados:
                frases.append("Lo activaron tus palabras y Lean no lo usó: %s."
                              % ", ".join(self._nodo(n) for n in no_usados))
            if sin_voz:
                frases.append("Lo activaron tus palabras y no tiene constantes de Lean, así "
                              "que Lean no puede confirmarlo ni desmentirlo: %s."
                              % ", ".join(self._nodo(n) for n in sin_voz))
            if por_papel.get("lean"):
                frases.append("El enunciado que Lean aceptó habla de esto, y tus palabras no "
                              "lo habían activado: %s."
                              % ", ".join(self._nodo(n) for n in por_papel["lean"]))
            if por_papel.get("prueba"):
                frases.append("Solo llega la prueba, por un lema: %s."
                              % ", ".join(self._nodo(n) for n in por_papel["prueba"]))
            out.append("\\begin{itemize}\n%s\n\\end{itemize}"
                       % "\n".join("\\item %s" % f for f in frases))
            out.append(self._figura(
                comparacion, "c", "Los dos subcarcajes juntos: qué confirmó Lean de lo que "
                "activaron tus palabras, qué no usó y qué añadió.",
                altos=altos, sin_figura=sin_figura))
            if deco.get("respaldo"):
                out.append("{\\footnotesize\\color{tinta2}%s.\\par}" % c.en_linea(deco["respaldo"]))
        return "\n\n".join(x for x in out if x) + "\n"

    def _seccion_pasos(self) -> str:
        pasos = [p for p in (self.explic.get("pasos") or []) if p.get("detalle") or p.get("items")]
        if not pasos:
            return ""
        out = ["\\section{Cómo se llegó a esta respuesta, paso a paso}",
               "Los pasos van en el orden en que le pasaron a tu consulta, no por "
               "importancia. Debajo de cada uno, en letra pequeña, la medida en la que se "
               "apoya, siempre con aquello contra lo que se comparó.",
               pasos_tex(self.conv, pasos)]
        return "\n\n".join(out) + "\n"

    def _seccion_apagadas(self) -> str:
        apagadas = self.explic.get("apagadas") or []
        coste = self.explic.get("coste") or {}
        if not apagadas and not coste:
            return ""
        c = self.conv
        out = []
        if apagadas:
            out.append("\\section{Qué no se usó, y por qué}")
            out.append("El sistema tiene piezas construidas que en tu consulta no corrieron. "
                       "Se enseñan igual que las que sí: una pieza que existe y no se usa "
                       "porque se midió y no ganó dice tanto del sistema como las que corren.")
            out.append(apagadas_tex(c, apagadas))
        if coste:
            from nucleo.explicabilidad import coste_en_palabras
            out.append("\\section{Lo que costó}")
            if coste.get("medido"):
                # LO MEDIDO, no la suma del catálogo (15-11-2026)
                out.append("Lo que gastó responder a esta consulta: %s." % c.en_linea(
                    coste_en_palabras(coste)))
                out.append("Es lo que se contó mientras corría: cada llamada al modelo "
                           "con sus tokens y su precio, y cada fichero que se le dio a "
                           "Lean. Traducir tu pregunta, buscar en el grafo y llevar al "
                           "grafo lo que usó Lean se hace en este equipo y no se paga.")
            else:
                out.append("Responder a esta consulta costó: %s."
                           % texto(coste_en_palabras(coste)))
        return "\n\n".join(out) + "\n"

    def _glosario(self) -> str:
        return ("\\section{Palabras de este informe}\n"
                "\\begin{description}[leftmargin=1.6em,itemsep=1pt,font=\\sffamily\\bfseries\\small]\n"
                "\\item[Lean 4] Un programa que comprueba demostraciones. Solo acepta una "
                "prueba si cada paso está justificado; no opina, comprueba.\n"
                "\\item[Mathlib] La biblioteca de matemáticas ya demostradas en Lean. Una "
                "prueba nueva se apoya en sus definiciones y en sus lemas.\n"
                "\\item[Grafo de conceptos] El mapa de las matemáticas que guarda el "
                "sistema: nodos (conceptos, áreas, tácticas, estrategias) y flechas entre "
                "ellos, escrito a mano y comprobado contra Lean donde se puede.\n"
                "\\item[Subcarcaj] Un trozo del grafo: unos nodos y todas las flechas del "
                "grafo que hay entre ellos.\n"
                "\\item[Táctica] Una orden de Lean que hace un paso de la prueba, como "
                "\\cod{simp} (simplificar) o \\cod{rw} (reescribir).\n"
                "\\item[\\cod{sorry}] La marca de un hueco: un paso que se da por bueno "
                "sin demostrarlo. Una prueba con \\cod{sorry} no está verificada.\n"
                "\\item[Formalizar] Escribir un enunciado y su prueba en el lenguaje de "
                "Lean, de modo que Lean pueda comprobarlos.\n"
                "\\end{description}\n")

    #: de qué habla la sección de explicabilidad, según el camino que siguió la consulta
    _INTRO_EXPLICABILIDAD = {
        "consultores": ("Esta sección no explica la matemática —eso lo hace la respuesta—: "
                        "explica el proceso. Qué escribió el modelo, qué contestó Lean, qué "
                        "usó de verdad y dónde vive en Mathlib, qué no se usó y por qué, y lo "
                        "que costó. Cada paso va con aquello en que se apoya."),
    }
    _INTRO_POR_DEFECTO = ("Esta sección no explica la matemática —eso lo hace la respuesta—: "
                          "explica el proceso. Qué entendió el sistema, qué buscó en su grafo "
                          "de conceptos, qué le pasó al modelo, qué decidió y qué contestó "
                          "Lean; qué no se usó y por qué, y lo que costó. Cada paso va con "
                          "aquello en que se apoya, y lo que no se usó se cuenta igual, con "
                          "su motivo.")

    def _seccion_explicabilidad(self, altos: dict, sin_figura) -> str:
        """El grafo, los pasos, lo que no se usó, lo que costó y las palabras, bajo UNA
        sección (06-12-2026): antes eran cinco secciones sueltas, y el alumno no veía
        dónde empezaba la explicación del proceso."""
        dentro = [self._seccion_grafo(altos, sin_figura), self._seccion_pasos(),
                  self._seccion_apagadas(),
                  self._glosario() if self.explic.get("pasos") else ""]
        dentro = [bajar_un_nivel(x) for x in dentro if x]
        if not dentro:
            return ""
        return "\n\n".join(["\\section{%s}" % texto(TITULO_EXPLICABILIDAD),
                            texto(self._INTRO_EXPLICABILIDAD.get(self.origen,
                                                                 self._INTRO_POR_DEFECTO))]
                           + dentro) + "\n"

    # ── el documento entero ──────────────────────────────────────────────
    def tex(self, literales=(), todo_literal: bool = False, altos: Optional[dict] = None,
            sin_figura=()) -> str:
        self.conv = Conversor(literales=literales, todo_literal=todo_literal)
        self.figuras = []
        partes = [
            _PREAMBULO.replace("@@RESPALDO@@", _fuentes_de_respaldo())
                      .replace("@@GRAFOS@@", gt.PREAMBULO)
                      .replace("@@PIE@@", texto(self.pie or
                                                self.ORIGENES[self.origen][1].lower())),
            ("\\setcounter{page}{%d}" % self.primera_pagina
             if self.primera_pagina != 1 else ""),
            self._cabecera(),
            self._caja_del_veredicto(),
            self._seccion_pregunta(),
            self._seccion_respuesta(),
            self._seccion_codigo(),
            self._seccion_explicabilidad(altos or {}, sin_figura),
            "\\end{document}\n",
        ]
        return "\n".join(p for p in partes if p)


def _miles(n) -> str:
    try:
        return "{:,}".format(int(n)).replace(",", "\\,")
    except Exception:                                           # noqa: BLE001
        return texto(str(n))


# ═══════════════════════════════════════════════════════════════════════════
# COMPILAR
# ═══════════════════════════════════════════════════════════════════════════
class NoCompila(RuntimeError):
    """LaTeX no produjo el informe. El mensaje dice por qué."""


_ERROR_CON_LINEA = re.compile(r"^(?:\./)?informe\.tex:(\d+): (.*)$")
_LINEA_DE_ERROR = re.compile(r"^l\.(\d+) ")


def _errores(log: str) -> list:
    """[(línea del .tex o None, mensaje)] de los errores del registro."""
    fuera, pendiente = [], None
    for l in log.splitlines():
        m = _ERROR_CON_LINEA.match(l)
        if m:
            fuera.append((int(m.group(1)), m.group(2).strip()))
            pendiente = None
            continue
        if l.startswith("! "):
            pendiente = l[2:].strip()
            continue
        m = _LINEA_DE_ERROR.match(l)
        if m and pendiente is not None:
            fuera.append((int(m.group(1)), pendiente))
            pendiente = None
    if pendiente is not None:
        fuera.append((None, pendiente))
    return fuera


def _compila(tex: str, carpeta: str) -> tuple:
    """(bytes del PDF o None, registro, contenido del fichero de cajas)."""
    ruta = os.path.join(carpeta, "informe.tex")
    with io.open(ruta, "w", encoding="utf-8", newline="\n") as f:
        f.write(tex)
    for resto in ("informe.pdf", "informe.cajas", "informe.log"):
        try:
            os.remove(os.path.join(carpeta, resto))
        except OSError:
            pass
    opciones = {}
    if os.name == "nt":
        opciones["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.run(
            [lualatex(), "--interaction=nonstopmode", "--file-line-error",
             "--no-shell-escape", "informe.tex"],
            cwd=carpeta, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=ESPERA, **opciones)
    except subprocess.TimeoutExpired:
        raise NoCompila("LuaLaTeX no terminó en %d s" % ESPERA)
    except OSError as e:
        raise NoCompila("no se pudo lanzar LuaLaTeX: %s" % e)

    def _lee(nombre, binario=False):
        p = os.path.join(carpeta, nombre)
        if not os.path.exists(p):
            return b"" if binario else ""
        if binario:
            with open(p, "rb") as f:
                return f.read()
        with io.open(p, encoding="utf-8", errors="replace") as f:
            return f.read()

    pdf = _lee("informe.pdf", binario=True)
    return (pdf if pdf.startswith(b"%PDF") else None), _lee("informe.log"), _lee("informe.cajas")


def componer(informe: Informe, guardar_en: Optional[str] = None) -> tuple:
    """(bytes del PDF, resumen de cómo fue). Lanza `NoCompila` si no sale.

    El resumen dice cuántas veces se compuso, qué fórmulas quedaron literales
    y qué figuras se cambiaron por tabla; es para el registro y para los tests.
    """
    if not lualatex():
        raise NoCompila("no hay LuaLaTeX en este equipo")
    carpeta = guardar_en or tempfile.mkdtemp(prefix="informe_")
    os.makedirs(carpeta, exist_ok=True)
    literales: set = set()
    todo_literal = False
    altos: dict = {}
    sin_figura: set = set()
    recompuestas: set = set()
    resumen = {"compilados": 0, "formulas_literales": [], "todo_literal": False,
               "figuras_rehechas": [], "figuras_en_tabla": [], "figuras": 0,
               "faltan_signos": []}
    try:
        for _ in range(MAX_COMPILADOS):
            tex = informe.tex(literales=literales, todo_literal=todo_literal,
                              altos=altos, sin_figura=sin_figura)
            pdf, log, cajas = _compila(tex, carpeta)
            resumen["compilados"] += 1
            errores = _errores(log)
            if errores:
                de_linea = formulas_por_linea(tex)
                culpables = {de_linea[n] for n, _ in errores if n in de_linea}
                nuevas = culpables - literales
                if nuevas and not todo_literal:
                    literales |= nuevas
                    continue
                if not todo_literal and informe.conv and informe.conv.formulas:
                    # Hay error y no se sabe de qué fórmula es: todas literales.
                    todo_literal = True
                    continue
                raise NoCompila("LaTeX da errores que no son de una fórmula: %s"
                                % "; ".join("línea %s: %s" % e for e in errores[:3]))
            if pdf is None:
                raise NoCompila("LaTeX terminó sin errores y sin PDF")
            # ── las figuras, con las cajas que LaTeX midió ──────────────────
            reales = gt.leer_cajas(cajas)
            rehacer = False
            for fig in informe.figuras:
                r = gt.comprobar(fig, reales)
                if gt.bien(r):
                    continue
                clave = fig["clave"]
                if r["mas_altos"] and clave not in recompuestas and not (
                        r["faltan"] or r["pisadas"]):
                    altos.setdefault(clave, {}).update(r["mas_altos"])
                    recompuestas.add(clave)
                    resumen["figuras_rehechas"].append(clave)
                else:
                    logger.warning("informe: la figura %s no pasa la comprobación (%s); "
                                   "va en tabla", clave,
                                   {k: v for k, v in r.items() if v})
                    sin_figura.add(clave)
                    resumen["figuras_en_tabla"].append(clave)
                rehacer = True
            if rehacer:
                continue
            resumen["formulas_literales"] = sorted(literales)
            resumen["todo_literal"] = todo_literal
            resumen["figuras"] = len(informe.figuras)
            resumen["faltan_signos"] = sorted({
                l.split("Missing character:")[-1].strip()[:80]
                for l in log.splitlines() if "Missing character" in l})[:20]
            return pdf, resumen
        raise NoCompila("el informe no quedó bien en %d compilados" % MAX_COMPILADOS)
    finally:
        if guardar_en is None:
            shutil.rmtree(carpeta, ignore_errors=True)


# ═══════════════════════════════════════════════════════════════════════════
# LA ENTRADA
# ═══════════════════════════════════════════════════════════════════════════
_cache: "OrderedDict[str, bytes]" = OrderedDict()
_cerrojo = threading.Lock()
_CACHE_MAX = 8


def _clave(*piezas) -> str:
    import json
    h = hashlib.sha256()
    for p in piezas:
        h.update(json.dumps(p, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


def pdf_de_la_respuesta(consulta: str, respuesta: str, explic: Optional[dict] = None,
                        lean_code: str = "", veredicto: str = "", area: str = "",
                        modelo: str = "", momento: Optional[datetime] = None,
                        confianza: float = 0.0, segundos: Optional[float] = None,
                        origen: str = "chat", encargo: str = "",
                        adjunto: str = "", pie: str = "", cita: str = "",
                        donde: str = "", primera_pagina: int = 1) -> bytes:
    """El PDF de una respuesta: el informe con LaTeX si se puede, y si no el
    PDF sencillo. Nunca lanza por culpa de LaTeX: el alumno pidió un PDF.

    El mismo contenido no se compone dos veces: se guarda el resultado, porque
    la página puede pedirlo otra vez al redibujarse.
    """
    momento = momento or datetime.now()
    clave = _clave(consulta, respuesta, explic, lean_code, veredicto, area, modelo,
                   momento.strftime("%Y-%m-%d %H:%M"), origen, encargo, adjunto, pie,
                   cita, donde, primera_pagina)
    with _cerrojo:
        if clave in _cache:
            _cache.move_to_end(clave)
            return _cache[clave]
    pdf = None
    if lualatex():
        try:
            pdf, resumen = componer(Informe(consulta, respuesta, explic=explic,
                                            lean_code=lean_code, veredicto=veredicto,
                                            area=area, modelo=modelo, momento=momento,
                                            segundos=segundos, origen=origen,
                                            encargo=encargo, adjunto=adjunto,
                                            pie=pie, cita=cita, donde=donde,
                                            primera_pagina=primera_pagina))
            logger.info("informe en PDF: %d bytes, %s", len(pdf), resumen)
        except Exception as e:                                  # noqa: BLE001
            logger.warning("informe en PDF: LaTeX no lo sacó (%s); va el PDF sencillo", e)
            pdf = None
    if pdf is None:
        from nucleo.explicabilidad import en_texto_plano
        from nucleo.utils.pdf_export import generate_pdf
        _, codigo = separar_codigo(respuesta, lean_code)
        pdf = generate_pdf(query=consulta, response=respuesta, lean_code=codigo,
                           confidence=confianza, area=area, status=veredicto,
                           timestamp=momento, explicabilidad=en_texto_plano(explic))
    with _cerrojo:
        _cache[clave] = pdf
        while len(_cache) > _CACHE_MAX:
            _cache.popitem(last=False)
    return pdf


# ═══════════════════════════════════════════════════════════════════════════
# TODAS LAS PRUEBAS DE UN DOCUMENTO, EN UN SOLO PDF
# ═══════════════════════════════════════════════════════════════════════════
class ResumenDelDocumento:
    """La primera parte del PDF de un documento: qué se analizó, qué dijo Lean
    de cada enunciado y en qué página empieza su informe.

    Tiene lo que `componer` le pide a un informe —`tex`, `figuras` y `conv`—,
    así que una fórmula rota en un enunciado sale literal igual que en los
    informes de cada prueba."""

    def __init__(self, adjunto: str, resultados: list, aparte: list, modelo: str,
                 momento: datetime, gasto: Optional[dict], paginas: dict):
        self.adjunto, self.resultados, self.aparte = adjunto, resultados, aparte
        self.modelo, self.momento, self.gasto, self.paginas = modelo, momento, gasto, paginas
        self.figuras: list = []
        self.conv: Optional[Conversor] = None

    def tex(self, literales=(), todo_literal: bool = False, altos=None, sin_figura=()) -> str:
        from nucleo.explicabilidad import coste_en_palabras
        self.conv = c = Conversor(literales=literales, todo_literal=todo_literal)
        n = len(self.resultados)
        datos = [_fecha(self.momento)]
        if self.modelo:
            datos.append("modelo: %s" % texto(self.modelo))
        datos.append("%d %s" % (n, "prueba" if n == 1 else "pruebas"))
        out = [_PREAMBULO.replace("@@RESPALDO@@", _fuentes_de_respaldo())
               .replace("@@GRAFOS@@", gt.PREAMBULO)
               .replace("@@PIE@@", texto("las pruebas de %s" % self.adjunto)),
               "{\\sffamily\\bfseries\\LARGE\\color{marca}METAMATEMÁTICO}\\par\\vspace{-3pt}\n"
               "{\\sffamily\\large\\color{tinta2}Las pruebas de un documento}\\par\\vspace{1pt}\n"
               "{\\sffamily\\footnotesize\\color{tinta3}%s}\\par\n\\raya\n"
               % " \\ · \\ ".join(datos),
               "\\section*{El documento}",
               "Se analizó el fichero %s. De él se sacaron sus enunciados matemáticos —cada "
               "uno con sus hipótesis escritas y con las definiciones que necesita, para que "
               "se pueda comprobar solo— y cada uno se formalizó en Lean y se intentó "
               "demostrar por separado. Detrás de este resumen va el informe de cada prueba, "
               "en el orden de la tabla: su enunciado, la cita del documento, la explicación, "
               "el código que comprobó Lean y su recorrido en el grafo de conceptos y en "
               "Mathlib." % codigo_en_linea(self.adjunto or "documento"),
               "Lo que está comprobado es el código de Lean de cada prueba. Que cada enunciado "
               "formal diga lo mismo que el documento no lo comprueba Lean: por eso cada "
               "informe pone la cita del documento al lado."]
        cuenta: "OrderedDict[str, int]" = OrderedDict()
        for r in self.resultados:
            v = r.get("veredicto") or ""
            cuenta[v] = cuenta.get(v, 0) + 1
        out.append("\\section*{Lo que dijo Lean}")
        out.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
            "\\item %s: %d" % (texto(VEREDICTOS.get(v, ("Con un fallo del sistema",))[0]), k)
            for v, k in cuenta.items()))
        filas = []
        for r in self.resultados:
            e = r.get("enunciado") or {}
            num = str(e.get("numero", ""))
            enun = " ".join(str(e.get("enunciado") or "").split())
            if len(enun) > 260:
                enun = enun[:260].rsplit(" ", 1)[0] + " …"
            filas.append("%s & %s & %s & %s & %s \\\\" % (
                texto(num), texto(e.get("donde") or "—"), c.en_linea(enun),
                texto(VEREDICTOS.get(r.get("veredicto") or "", ("con un fallo del sistema",))[0]),
                texto(str(self.paginas.get(num, "—")))))
        out.append(_tabla_larga("\\footnotesize", (0.05, 0.17, 0.46, 0.23, 0.09),
                                ("Nº", "Dónde", "Enunciado", "Lo que dijo Lean", "Pág."),
                                filas))
        fallos = [r for r in self.resultados if r.get("error")]
        if fallos:
            out.append("Sin informe, porque el sistema falló antes de que Lean dijera "
                       "nada: %s." % "; ".join(
                           "el %s (%s)" % (texto(str((r.get("enunciado") or {})
                                                    .get("numero", ""))),
                                         texto(" ".join(str(r["error"]).split())[:200]))
                           for r in fallos))
        # LA EXPLICABILIDAD DEL DOCUMENTO, EN SU SECCIÓN (06-12-2026): quién hizo cada
        # cosa, lo que no pasó por Lean y lo que costó. La de cada enunciado va en su
        # informe, detrás, con el grafo y los pasos de su camino
        from nucleo.documento import ETAPAS_EN_PALABRAS
        out.append("\\section*{%s}" % texto(TITULO_EXPLICABILIDAD))
        out.append(texto("Esta sección explica el proceso, no la matemática: quién hizo cada "
                         "cosa con el documento, qué no pasó por Lean y por qué, y lo que "
                         "costó. El informe de cada enunciado, detrás, trae además su propia "
                         "explicabilidad: qué activó en el grafo de conceptos, qué se le pasó "
                         "al modelo, qué contestó Lean y qué usó."))
        out.append("\\subsection*{Quién hace qué}")
        out.append(etapas_tex(c, ETAPAS_EN_PALABRAS))
        if self.aparte:
            out.append("\\subsection*{Lo que no se formalizó, y por qué}")
            out.append("Estos enunciados del documento no pasaron por Lean, y el motivo:")
            out.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                "\\item %s%s %s" % (
                    ("\\textbf{%s.} " % texto(e.get("donde"))) if e.get("donde") else "",
                    c.en_linea(" ".join(str(e.get("enunciado") or "").split())),
                    ("\\emph{%s}" % c.en_linea(e.get("nota"))) if e.get("nota")
                    else "\\emph{(no se marcó para demostrar)}")
                for e in self.aparte))
        if self.gasto:
            out.append("\\subsection*{Lo que costó todo}")
            out.append("Lo que gastó sacar los enunciados y demostrarlos, medido: %s."
                       % c.en_linea(coste_en_palabras(self.gasto)))
        out.append("\\end{document}\n")
        return "\n\n".join(out)


def pdf_del_documento(adjunto: str, resultados: list, aparte: Optional[list] = None,
                      modelo: str = "", momento: Optional[datetime] = None,
                      gasto: Optional[dict] = None) -> bytes:
    """Todas las pruebas de un documento en un PDF: el resumen y, detrás, el
    informe de cada enunciado, con marcadores para saltar a cada uno.

    POR QUÉ ASÍ (17-11-2026). El usuario pidió, además del PDF de cada prueba,
    poder imprimir o descargar todas juntas. El informe de cada prueba ya se
    compone y se comprueba solo —sus figuras, sus fórmulas—, así que aquí se
    reutiliza tal cual y se le pone en el pie a qué enunciado pertenece cada
    página; el resumen dice en qué página empieza cada prueba.

    La numeración es la del PDF entero: cada informe se compone empezando en
    la hoja en que cae, para que la hoja impresa diga el número que da el
    resumen (al principio cada informe empezaba en 1). Por eso el resumen se
    cuenta antes: cuántas hojas ocupa no depende de los números de su tabla.
    Un enunciado en el que el sistema falló no lleva informe: lo dice el resumen.

    `resultados` son los de `nucleo/documento.py::resultado_de`; `aparte`, los
    enunciados que no pasaron por Lean (no formalizables o no marcados).
    """
    import fitz
    momento = momento or datetime.now()
    aparte = list(aparte or [])
    resultados = sorted(resultados, key=lambda r: int((r.get("enunciado") or {})
                                                      .get("numero", 0) or 0))
    n = len(resultados)
    con_informe = [r for r in resultados if not r.get("error")]
    # (el sistema falló: no hay respuesta que contar, y un informe vacío
    # parecería otra cosa; el resumen dice qué pasó)

    def _resumen(paginas: dict) -> bytes:
        informe = ResumenDelDocumento(adjunto, resultados, aparte, modelo,
                                      momento, gasto, paginas)
        if lualatex():
            try:
                return componer(informe)[0]
            except Exception as err:                            # noqa: BLE001
                logger.warning("resumen del documento: LaTeX no lo sacó (%s)", err)
        # sin LaTeX, una página de texto
        d = fitz.open()
        pag = d.new_page()
        lineas = ["Las pruebas de %s" % adjunto, ""]
        for r in resultados:
            e = r.get("enunciado") or {}
            num = str(e.get("numero", ""))
            lineas.append("%s. %s — %s (página %s)" % (
                num, e.get("donde") or "", VEREDICTOS.get(r.get("veredicto") or "",
                                                          ("sin veredicto",))[0],
                paginas.get(num, "—")))
        pag.insert_textbox(fitz.Rect(50, 50, 545, 800), "\n".join(lineas), fontsize=10)
        return d.tobytes()

    def _hojas(pdf: bytes) -> int:
        return fitz.open(stream=pdf, filetype="pdf").page_count

    def _informes(desde: int) -> list:
        """Cada informe, numerado desde la hoja en que cae dentro del PDF entero:
        el número del pie es el que dice el resumen."""
        partes, siguiente = [], desde
        for k, r in enumerate(con_informe, 1):
            e = r.get("enunciado") or {}
            num = e.get("numero", k)
            donde = (" (%s)" % e["donde"]) if e.get("donde") else ""
            pdf = pdf_de_la_respuesta(
                e.get("enunciado") or "", r.get("contenido") or "",
                explic=r.get("explic") or {}, veredicto=r.get("veredicto") or "",
                area=r.get("area") or "", modelo=modelo, momento=momento,
                segundos=r.get("segundos"), origen="documento",
                encargo="Enunciado %s de %d%s" % (num, n, donde), adjunto=adjunto,
                pie="enunciado %s de %d · %s" % (num, n, adjunto),
                cita=e.get("cita") or "", donde=e.get("donde") or "",
                primera_pagina=siguiente)
            partes.append((str(num), e, r, pdf, siguiente))
            siguiente += _hojas(pdf)
        return partes

    # Las hojas del resumen no dependen de los números que pone en la tabla
    # (salvo un dígito más de ancho): se cuentan con números de tres cifras.
    hojas = _hojas(_resumen({str((r.get("enunciado") or {}).get("numero", "")): 999
                             for r in con_informe}))
    for _ in range(3):
        partes = _informes(hojas + 1)
        resumen = _resumen({p[0]: p[4] for p in partes})
        reales = _hojas(resumen)
        if reales == hojas:
            break
        hojas = reales

    salida = fitz.open()
    salida.insert_pdf(fitz.open(stream=resumen, filetype="pdf"))
    indice = [[1, "Resumen del documento", 1]]
    for num, e, r, pdf, _desde in partes:
        inicio = salida.page_count + 1
        salida.insert_pdf(fitz.open(stream=pdf, filetype="pdf"))
        titulo = VEREDICTOS.get(r.get("veredicto") or "", ("sin veredicto",))[0]
        indice.append([1, "Enunciado %s%s — %s" % (
            num, (" · %s" % e["donde"]) if e.get("donde") else "", titulo), inicio])
    salida.set_toc(indice)
    salida.set_metadata({"title": "Metamatemático: las pruebas de %s" % adjunto,
                         "author": "Metamatemático"})
    return salida.tobytes()
