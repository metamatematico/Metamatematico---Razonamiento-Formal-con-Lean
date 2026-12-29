# -*- coding: utf-8 -*-
"""El informe en PDF de una revisión de pruebas (20-11-2026).

Pedido del usuario: «que cargue el pdf o LaTeX y se pueda tomar la opción de
prueba y se arroje el resultado del análisis y verificación de la prueba en pdf».

Reutiliza lo del informe de cada consulta (`nucleo/utils/informe_pdf.py`): su
preámbulo, la tabla que se parte entre páginas, las cajas de código y
`componer`, que vuelve a componer con una fórmula literal si una no compila.
Tiene lo que `componer` le pide a un informe: `tex()`, `figuras` y `conv`.

LO QUE DICE Y LO QUE NO. Cada veredicto es de Lean, salvo lo que se marca como
lectura del modelo. Que cada paso escrito en Lean diga lo mismo que tu frase no
lo comprueba nadie: por eso van juntos, y el informe lo dice arriba.

LAS TABLAS de los pasos, del enunciado y de lo que la prueba toma de fuera salen de
`presentar.py`, las mismas que pinta la página (19-12-2026).
"""
from __future__ import annotations

import logging
import os
import re
from datetime import datetime
from typing import Optional

from nucleo.utils import grafo_tikz as gt
from nucleo.utils.informe_pdf import (Conversor, _PREAMBULO, _fecha, _fuentes_de_respaldo,
                                      _tabla_larga, componer, lualatex)
from nucleo.utils.md_a_latex import bloque_de_codigo, codigo_en_linea, texto

logger = logging.getLogger(__name__)

VEREDICTO_PRUEBA = {
    "bien_hecha": ("La prueba está bien hecha", "verde"),
    "no_se_sigue": ("Un paso no se sigue", "azul"),
    "sin_decidir": ("Lean no decidió todos los pasos", "gris"),
    "no_se_pudo": ("No se pudo revisar", "gris"),
}
def titulo_de_la_prueba(rev: dict) -> tuple:
    """(título, color) del veredicto de una prueba. «Bien hecha» que solo lo es gracias a
    hechos de enlace lleva la condición en el título (28-11-2026, el revisor matemático:
    varios de esos hechos eran falsos o demasiado fuertes como leyes generales, y «La
    prueba está bien hecha» sonaba a más de lo que Lean comprobó)."""
    # RELATIVA, TAMBIÉN EN EL TÍTULO (29-11-2026, el guardián del camino: el cuerpo decía
    # «relativa a lo que cita» y el título, en verde, «bien hecha» sin más). El título sale
    # de `documento.titulo_condicionado`, la misma función que la tabla del documento
    from nucleo.revisor.documento import fila, titulo_condicionado
    return (titulo_condicionado(fila({}, rev or {}))
            or VEREDICTO_PRUEBA.get((rev or {}).get("veredicto_prueba"), ("Revisión", "gris")))


VEREDICTO_ENUNCIADO = {
    "verdadero": "verdadero (Lean lo demostró)",
    "verdadero_relativo": "verdadero si lo es lo que toma de fuera sin comprobar",
    "falso": "falso (Lean comprobó un contraejemplo)",
    "vacuo": "vacuo (sus hipótesis se contradicen)",
    "no_decidido": "Lean no lo decidió",
}
VEREDICTO_LEAN = {
    "completa": ("Lean comprobó tu prueba", "verde"),
    "falla": ("Lean rechaza tu código", "rojo"),
    "incompleta": ("Tu prueba deja huecos", "ambar"),
    "axiomas_ajenos": ("Depende de axiomas que no son de Lean", "rojo"),
    "sin_teorema": ("No hay ningún teorema que comprobar", "gris"),
    "rechazada": ("No se da por comprobada", "rojo"),
    "no_se_pudo": ("No se pudo comprobar", "gris"),
}

_AVISO = ("Lo que está comprobado es el código de Lean. En una prueba escrita en texto, "
          "cada paso lo pasó a Lean un modelo de lenguaje: que el paso escrito en Lean diga "
          "lo mismo que tu frase no lo comprueba nadie, y por eso van juntos en la tabla. "
          "«No se sigue» solo se dice cuando Lean compiló un contraejemplo; «no se sigue de "
          "lo que cita», cuando compiló un modelo en que lo citado vale y el paso no (falta "
          "una cita o una definición: no es un contraejemplo al resultado); «Lean no lo "
          "decidió» no es un veredicto contra la prueba: dice hasta dónde llegan sus "
          "tácticas automáticas. LO QUE PUSO EL SISTEMA: al pasar tu prueba a Lean, el "
          "sistema escribe hechos que el texto usa o da por sabidos (F1, F2…). Lean los toma "
          "como hipótesis y no los comprueba, igual que lo citado. Cada paso dice si depende "
          "de alguno («Se sigue si vale el hecho F2») y cuándo ES uno de ellos («No "
          "comprobado»): comprobarlos es cosa de una persona. Lo comprobado vale también con los "
          "supuestos que la lectura tomó del resto del documento y con las estructuras que "
          "se supusieron; el veredicto de cada prueba los nombra.")


def _corta(s: str, n: int) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


#: lo que un modelo pone entre acentos graves
_ENTRE_ACENTOS = re.compile(r"`([^`\n]+)`")


def _prosa(s: str) -> str:
    """Lo que escribió un modelo, con lo que puso entre acentos graves como código: sueltos, LaTeX
    los pinta como comillas de abrir (28-12-2026)."""
    s, out, fin = str(s or ""), [], 0
    for m in _ENTRE_ACENTOS.finditer(s):
        out += [texto(s[fin:m.start()]), codigo_en_linea(m.group(1))]
        fin = m.end()
    return "".join(out) + texto(s[fin:])


def _codigo_en_lineas(s: str, maximo: int = 40) -> str:
    """Código de Lean en una casilla, con sus saltos de línea: una `structure` con un campo por
    axioma no se puede comparar con el texto si va toda seguida (28-12-2026)."""
    lineas = [l.rstrip() for l in str(s or "").splitlines() if l.strip()]
    if len(lineas) > maximo:
        lineas = lineas[:maximo] + ["… (sigue en el fichero de Lean)"]
    return "\\newline ".join(codigo_en_linea(l) for l in lineas)


def _testigo(t: dict) -> str:
    return ", ".join("%s = %s" % (k, v) for k, v in (t or {}).items())


class InformeDeRevision:
    """`revisiones`: [(pieza, revisión)] del camino de texto —`pieza` es un
    `PruebaDelDocumento.a_dict()` y `revisión` un `RevisionTexto.a_dict()`—.
    `lean`: un `RevisionLean.a_dict()` del camino Lean, o None."""

    def __init__(self, adjunto: str, revisiones: list, lean: Optional[dict] = None,
                 modelo: str = "", momento: Optional[datetime] = None,
                 gasto: str = ""):
        self.adjunto, self.revisiones, self.lean = adjunto, revisiones or [], lean
        self.modelo, self.momento, self.gasto = modelo, momento or datetime.now(), gasto
        self.figuras: list = []
        self.conv: Optional[Conversor] = None

    # ── piezas ──────────────────────────────────────────────────────────────
    def _caja(self, titulo: str, color: str, cuerpo: str) -> str:
        return ("\\begin{veredicto}{%s}{%s}\n%s\n\\end{veredicto}\n"
                % (color, texto(titulo), cuerpo))

    # ── LA VUELTA (21-11-2026): lo que usó Lean, en el grafo de conceptos ─────
    @staticmethod
    def _conceptos(conceptos: Optional[dict]) -> str:
        from nucleo.graph.nombres_es import nombre_es
        c = conceptos or {}
        dice = sorted(c.get("enunciado") or {})
        usa = [x for x in sorted(c.get("prueba") or {}) if x not in dice]
        partes = [", ".join(nombre_es(x) for x in dice)] if dice else []
        if usa:
            partes.append("para probarlo: " + ", ".join(nombre_es(x) for x in usa))
        return " · ".join(partes)

    def _figura(self, sub: Optional[dict], clave: str, pie: str, altos=None,
                sin_figura=()) -> str:
        """El subcarcaj de lo que usó Lean, con su leyenda: por `componer`, que mide
        las cajas que dibujó LaTeX y, si algo pisa algo, lo rehace o lo cambia por
        una tabla con lo mismo (como el informe de una consulta)."""
        if not sub or not sub.get("nodos"):
            return ""
        if clave in sin_figura:
            filas = ["%s & %s \\\\" % (texto(n.get("es") or n["id"]),
                                       texto(", ".join(n.get("por") or [])))
                     for n in sub["nodos"]]
            filas += ["%s & %s \\\\" % (texto("flecha"), texto("%s → %s" % (f["de"], f["a"])))
                      for f in sub.get("flechas") or []]
            return (_tabla_larga("\\footnotesize", (0.35, 0.65), ("Concepto", "Por"), filas)
                    + "{\\small\\raggedright %s\\par}" % texto(pie))
        fig = gt.figura(sub, clave, con_motivo=True, altos=(altos or {}).get(clave))
        if not fig:
            return ""
        self.figuras.append(fig)
        return ("\\par\\medskip\\noindent\\begin{minipage}{\\linewidth}\\centering\n"
                + fig["tex"]
                + "\n\\par\\medskip\n{\\footnotesize\\raggedright\\color{tinta2} "
                + gt.leyenda(fig) + "\\par}\n\\smallskip\n"
                + "{\\small\\raggedright\\textbf{Figura %d.} %s\\par}\n"
                % (len(self.figuras), texto(pie))
                + "\\end{minipage}\\par\\medskip\n")

    _LA_VUELTA = ("Cada constante de Mathlib que aparece en lo que Lean comprobó se lleva al "
                  "concepto del grafo que la nombra, con dos reglas exactas: el nombre en Lean "
                  "de un concepto lo enciende, y un lema usado en la prueba enciende los "
                  "conceptos de su enunciado. Ningún modelo interviene; solo cuenta lo "
                  "certificado.")

    def _seccion_lean(self, altos=None, sin_figura=()) -> list:
        from nucleo.revisor.lean_ajeno import ESTADOS
        c, r = self.conv, self.lean
        titulo, color = VEREDICTO_LEAN.get(r.get("veredicto"), ("Revisión", "gris"))
        out = ["\\section{Tu prueba en Lean}",
               self._caja(titulo, color, c.en_linea(r.get("resumen") or ""))]
        for a in r.get("avisos") or []:
            out.append("{\\footnotesize\\color{tinta2}%s\\par}" % texto(a))
        filas = []
        for d in r.get("declaraciones") or []:
            filas.append("%s & %s & %s & %s \\\\" % (
                codigo_en_linea(d.get("visible") or d.get("nombre") or ""),
                texto("%s–%s" % (d.get("linea"), d.get("hasta"))),
                texto(ESTADOS.get(d.get("estado"), d.get("estado") or "")),
                texto(", ".join(d.get("axiomas") or []) or "—")))
        out.append("\\subsection*{Cada declaración}")
        out.append(_tabla_larga("\\footnotesize", (0.30, 0.10, 0.25, 0.35),
                                ("Declaración", "Líneas", "Lo que dijo Lean",
                                 "Axiomas de los que depende"), filas))
        usadas = [d for d in r.get("declaraciones") or [] if self._conceptos(d.get("conceptos"))]
        if usadas or (r.get("en_el_grafo") or {}).get("nodos"):
            out.append("\\subsection*{Lo que usó Lean, en el grafo de conceptos}")
            out.append(texto(self._LA_VUELTA))
            if usadas:
                out.append(_tabla_larga(
                    "\\footnotesize", (0.30, 0.70), ("Declaración", "Conceptos del grafo"),
                    ["%s & %s \\\\" % (codigo_en_linea(d.get("visible") or d.get("nombre") or ""),
                                       texto(self._conceptos(d.get("conceptos"))))
                     for d in usadas]))
            out.append(self._figura(r.get("en_el_grafo"), "lean",
                                    "Tu código dentro del grafo de conceptos: lo que usó Lean, "
                                    "con las flechas curadas que hay entre esos conceptos.",
                                    altos, sin_figura))
        if r.get("errores"):
            out.append("\\subsection*{Dónde falla, y con qué meta}")
            for e in r["errores"]:
                out.append("\\textbf{Línea %s}%s: %s" % (
                    e.get("linea"), (" (%s)" % codigo_en_linea(e["declaracion"]))
                    if e.get("declaracion") else "", texto(_corta(e.get("texto"), 300))))
                if e.get("meta"):
                    out.append(bloque_de_codigo(e["meta"], "lean"))
        if r.get("metas_de_huecos"):
            out.append("\\subsection*{Lo que queda por demostrar en cada hueco}")
            for linea, meta in sorted(r["metas_de_huecos"].items(), key=lambda x: int(x[0])):
                out.append("\\textbf{Hueco de la línea %s}:" % linea)
                out.append(bloque_de_codigo(meta, "lean"))
        return out

    def _seccion_definiciones(self) -> list:
        """LAS DEFINICIONES DEL DOCUMENTO (28-12-2026, `hoja.py`), una vez: cada una al lado de su
        frase, con lo que conviene mirar. Es lo que una persona tiene que comparar, y de ellas
        depende todo lo que Lean comprobó después."""
        from nucleo.revisor import presentar as pre
        from nucleo.revisor.hoja import lo_que_no_se_definio
        distintas = pre.hojas(self.revisiones)
        if not distintas:
            return []
        out = ["\\section{Las definiciones de tu documento, en Lean}",
               texto("Las escribió en Lean un modelo de lenguaje, una vez para todas las pruebas. "
                     "Lean comprobó que están bien escritas; que digan lo mismo que tu texto no lo "
                     "comprueba nadie. Compáralas: lo que se demostró con una que no lo diga no es "
                     "de tu documento.")]
        for h, titulos in distintas:
            if len(distintas) > 1:
                out.append("\\subsection*{%s}" % texto("Con las que se revisó %s"
                                                        % ", ".join(titulos)))
            if h.get("corregida"):
                out.append(texto("Las corregiste tú en la página, y Lean las volvió a comprobar."))
            ds = h.get("definiciones") or []
            filas = []
            for d in ds:
                if not d.get("aceptada"):
                    continue
                mirar = pre.avisos_de_definicion(d)
                filas.append("%s & %s%s \\\\" % (
                    _prosa(_corta(d.get("frase"), 700) or "— sin frase"),
                    _codigo_en_lineas(d.get("lean")),
                    "".join("\\par\\smallskip\\textbf{Ojo:} %s" % texto(a) for a in mirar)))
            out.append(_tabla_larga("\\footnotesize", (0.42, 0.58),
                                    ("Lo que dice tu documento", "En Lean"), filas, aire=True))
            mal = [d for d in ds if not d.get("aceptada")]
            if mal:
                out.append(texto("Lean no aceptó %s, y no se %s: %s." % (
                    "esta otra" if len(mal) == 1 else "estas otras",
                    "usó" if len(mal) == 1 else "usaron",
                    ", ".join(d.get("nombre") or "(sin nombre)" for d in mal))))
            if h.get("sin_definir"):
                out.append(_prosa("El modelo contestó que con Mathlib no se puede definir: %s."
                                 % "; ".join(_corta(x, 200) for x in
                                             lo_que_no_se_definio(h["sin_definir"]))))
        return out

    def _seccion_prueba(self, k: int, pieza: dict, rev: dict, altos=None,
                        sin_figura=()) -> list:
        from nucleo.revisor import presentar as pre
        c = self.conv
        titulo = pieza.get("titulo") or "Prueba %d" % k
        out = ["\\section{%s}" % texto(titulo)]
        if pieza.get("enunciado"):
            # es el texto que se sacó del fichero, no el documento tal cual: en un PDF, los
            # símbolos pueden salir mal leídos (20-12-2026)
            out.append(texto("Lo que dice el documento, tal como se sacó del fichero%s:" % (
                " (de un PDF los símbolos pueden salir mal leídos)"
                if str(self.adjunto or "").lower().endswith(".pdf") else "")))
            out.append("\\begin{cita}\n%s\n\\end{cita}" % texto(_corta(pieza["enunciado"], 1200)))
        tp, color = titulo_de_la_prueba(rev)
        # el veredicto, y debajo lo demás en lista: eran hasta diez frases en un párrafo
        frases = pre.frases_del_resumen(rev)
        cuerpo = c.en_linea(frases[0] if frases else "")
        if frases[1:]:
            cuerpo += "\n\\begin{itemize}\n%s\n\\end{itemize}\n" % "\n".join(
                "\\item %s" % c.en_linea(x) for x in frases[1:])
        # lo del enunciado ya va en la lista: «El enunciado: Lean no lo decidió» lo repetía
        # debajo (20-12-2026). El contraejemplo, que la lista no trae, sí
        if rev.get("testigo_del_enunciado"):
            cuerpo += "\\par\\smallskip\\textbf{Contraejemplo del enunciado:} %s." % texto(
                _testigo(rev["testigo_del_enunciado"]))
        out.append(self._caja(tp, color, cuerpo))
        # los avisos de la formalización, en llano (los grabados traían «vuelve a ligar»)
        avisos_formales = pre.avisos(rev)
        if avisos_formales:
            out.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                "\\item \\textbf{Ojo:} %s" % texto(a) for a in avisos_formales))
        # EL ENUNCIADO, LADO A LADO (19-12-2026): lo que se demuestra es lo que está en Lean
        lado = pre.enunciado(rev)
        if lado["filas"]:
            out.append("\\subsection*{El enunciado: el tuyo y el de Lean}")
            out.append(texto("Lean comprueba lo de la derecha. Que diga lo mismo que tu texto no "
                             "lo comprueba nadie: compáralos tú."))
            out.append(_tabla_larga(
                "\\footnotesize", (0.13, 0.42, 0.45), ("", "Lo que se leyó de tu texto", "En Lean"),
                ["%s & %s & %s \\\\" % (
                    texto(x["id"]), texto(x["tuyo"] or "— %s" % x["aviso"]),
                    codigo_en_linea(x["lean"]) if x["lean"] else texto("— %s" % x["aviso"]))
                 for x in lado["filas"]], aire=True))
            if lado["avisos"]:
                out.append("\\begin{itemize}\n%s\n\\end{itemize}" % "\n".join(
                    "\\item \\textbf{Ojo:} %s" % texto(a) for a in lado["avisos"]))
        fuera = pre.de_fuera(rev)
        if fuera:
            out.append("\\subsection*{Lo que la prueba toma de fuera}")
            suyos = [x for x in fuera if x["clase"] != "abstracta"]
            if suyos:
                out.append(texto(
                    "Todo esto entra en Lean como hipótesis: Lean comprueba la lógica de tu prueba "
                    "relativa a ello, no que sea verdad. %sLo que cita la prueba es tuyo, "
                    "pero cómo está escrito en Lean %slo escribió el sistema: compáralo con "
                    "su fuente." % (("Los que llevan número (F1, F2…) los escribió el sistema al pasar "
                                     "tu prueba a Lean. ", "también ")
                                    if any(x["numero"] for x in suyos) else ("", ""))))
                out.append(_tabla_larga(
                    "\\footnotesize", (0.07, 0.24, 0.35, 0.20, 0.14),
                    ("Nº", "Qué dice", "En Lean", "De dónde sale", "Quién lo usa"),
                    ["%s & %s & %s & %s & %s \\\\" % (
                        texto(x["numero"] or ("cita" if x["clase"] == "cita" else "—")),
                        texto(x["dice"]),
                        codigo_en_linea(x["lean"]), texto(x["que"]), texto(pre.quien_lo_usa(x)))
                     for x in suyos], aire=True))
            nociones = [x for x in fuera if x["clase"] == "abstracta"]
            if nociones:
                out.append(texto("Mathlib no tiene estas nociones: aquí son abstractas —un nombre "
                                 "y un tipo, sin definición—, y lo que se comprueba es la lógica "
                                 "de la prueba, no lo que las nociones son."))
                out.append(_tabla_larga(
                    "\\footnotesize", (0.35, 0.65), ("Noción abstracta", "En Lean"),
                    ["%s & %s \\\\" % (codigo_en_linea(x["nombre"]), codigo_en_linea(x["lean"]))
                     for x in nociones]))
            # los hechos que la pasada de enlace descartó iban aquí, en gris y con «regla 4» y
            # «pegamento» (20-12-2026): lo que el modelo vio en el texto va ahora en la fila de
            # su paso (`presentar.lo_que_apunto_el_modelo`); lo demás, en la explicabilidad
        filas = []
        for x in pre.pasos(rev):
            filas.append("%s & %s & %s & %s & %s \\\\" % (
                texto(x["paso"]), texto(_corta(x["frase"], 320)),
                codigo_en_linea(_corta(x["lean"], 600)),
                texto(x["dicho"]),
                _prosa(_corta(". ".join(y for y in (x["sale_de"], x["por_que"]) if y), 480))))
        if filas:
            out.append("\\subsection*{Paso a paso}")
            out.append(_tabla_larga("\\footnotesize", (0.09, 0.23, 0.23, 0.19, 0.26),
                                    ("Paso", "Tu frase", "En Lean", "Lo que dijo Lean",
                                     "De qué sale y por qué"), filas, aire=True))
            out.append("{\\footnotesize\\color{tinta2}%s\\par}" % texto(pre.leyenda(rev)))
        if rev.get("motivo_composicion"):
            out.append("{\\footnotesize\\color{tinta2}Composición de los pasos: %s.\\par}"
                       % texto(rev["motivo_composicion"]))
        # LA VUELTA, PASO A PASO (21-11-2026): solo de lo certificado
        con_conceptos = [(pid, d) for pid, d in (rev.get("decisiones") or {}).items()
                         if self._conceptos(d.get("conceptos"))]
        if con_conceptos or (rev.get("en_el_grafo") or {}).get("nodos"):
            out.append("\\subsection*{Lo que usó Lean, paso a paso, en el grafo de conceptos}")
            out.append(texto(self._LA_VUELTA))
            if con_conceptos:
                # las filas iguales, juntas, y «la conclusión», no «pegamento» (20-12-2026)
                from nucleo.revisor import dependencias as dep
                juntas: dict = {}
                for pid, d in con_conceptos:
                    juntas.setdefault(self._conceptos(d.get("conceptos")), []).append(
                        pre.nombre_de_fila(pid))
                out.append(_tabla_larga(
                    "\\footnotesize", (0.22, 0.78), ("Pasos", "Conceptos del grafo"),
                    ["%s & %s \\\\" % (texto(dep._y(ids)), texto(cs))
                     for cs, ids in juntas.items()]))
            out.append(self._figura(rev.get("en_el_grafo"), "r%d" % k,
                                    "La prueba dentro del grafo de conceptos: lo que usó Lean en "
                                    "lo certificado, con las flechas curadas que hay entre esos "
                                    "conceptos.", altos, sin_figura))
        if rev.get("fichero"):
            out.append("\\subsection*{El fichero que comprobó Lean}")
            # las definiciones del documento van una vez, en su sección (28-12-2026)
            sin_ellas = pre.sin_las_definiciones(rev["fichero"])
            compacto, quitadas = pre.fichero_compacto(sin_ellas)
            adjunto = self._adjunta(rev["fichero"], "prueba_%d.lean" % k)
            if quitadas:
                # 16 de 35 páginas eran el mismo contexto repetido (20-12-2026)
                out.append(texto(
                    "Cada paso es una declaración con lo que tiene delante; cada contraejemplo, "
                    "la negación de esa declaración. Lo que todas tienen delante —%d piezas: "
                    "objetos, nociones, hipótesis y citas— va escrito una vez arriba, y en "
                    "cada declaración pone "
                    "%s: así se lee, pero no compila. %s"
                    % (quitadas, pre.CONTEXTO_COMUN,
                       "El fichero exacto va adjunto a este PDF (%s; se ve en el panel de "
                       "adjuntos de lectores como Adobe Reader o Firefox) y se descarga en la "
                       "página de la revisión." % adjunto[1] if adjunto else
                       "El fichero exacto se descarga en la página de la revisión.")))
                out.append(adjunto[0] if adjunto else "")
                out.append(bloque_de_codigo(compacto, "lean", numerado=True))
            else:
                # ADJUNTO TAMBIÉN AQUÍ (21-12-2026, probando la app): solo iba con el compacto, y
                # un documento de 5 pruebas salía con 3 adjuntos. Copiar Lean de un PDF rompe
                # las líneas y algún símbolo: el adjunto es el que compila
                out.append(texto(
                    "Cada paso es una declaración con lo que tiene delante; cada contraejemplo, "
                    "la negación de esa declaración. %s%s"
                    % ("Está tal cual: puedes compilarlo tú" if sin_ellas == rev["fichero"] else
                       "Aquí va sin las definiciones de tu documento; entero, puedes compilarlo tú",
                       " (va adjunto a este PDF como %s)." % adjunto[1] if adjunto else ".")))
                out.append(adjunto[0] if adjunto else "")
                out.append(bloque_de_codigo(sin_ellas, "lean", numerado=True))
        return out

    def _adjunta(self, contenido: str, nombre: str):
        """(LaTeX que adjunta `contenido` al PDF como `nombre`, nombre), o None si no se pudo
        escribir. Va a una carpeta temporal propia: LaTeX la lee al componer."""
        import hashlib
        import tempfile
        try:
            carpeta = os.path.join(tempfile.gettempdir(), "metamatematico_adjuntos")
            os.makedirs(carpeta, exist_ok=True)
            ruta = os.path.join(carpeta, "%s_%s" % (
                hashlib.sha1(contenido.encode("utf-8")).hexdigest()[:12], nombre))
            with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(contenido)
        except OSError:
            return None
        ruta = ruta.replace("\\", "/")
        if any(c in ruta for c in " %#{}~^&$"):
            return None
        return ("\\embedfile[filespec=%s,desc={El fichero que compiló Lean}]{%s}"
                % (nombre, ruta), nombre)

    def _modelos(self) -> str:
        """Los modelos que MIDIÓ el gasto de las revisiones, la lectura incluida; si no
        consta ninguno, el que se pasó. Sin revisiones de texto, ninguno: el camino
        Lean no usa modelo. POR QUÉ (07-12-2026): era siempre el elegido en la página
        al pulsar el botón, y unas revisiones recuperadas del disco —o hechas antes de
        cambiar de modelo— salían firmadas por otro. La explicabilidad dice quién hizo
        cada cosa: el modelo es parte de eso. Y (10-12-2026): la lectura, que la página
        paga aparte y no va en `gasto`, no se miraba; y el PDF de una prueba en Lean
        decía «modelo: <el del panel>» junto a «Ningún modelo de lenguaje»."""
        if not self.revisiones:
            return ""
        from nucleo.revisor.explicacion import _gasto
        vistos: set = set()
        for _pieza, rev in self.revisiones:
            vistos.update(m for m in (_gasto(rev or {}).get("modelos") or {}) if m)
        return ", ".join(sorted(vistos)) or self.modelo

    # ── el documento ────────────────────────────────────────────────────────
    def tex(self, literales=(), todo_literal: bool = False, altos=None, sin_figura=()) -> str:
        self.conv = c = Conversor(literales=literales, todo_literal=todo_literal)
        # `componer` llama a `tex` una vez por compilado: las figuras, de cero
        self.figuras = []
        datos = [_fecha(self.momento)]
        modelo = self._modelos()
        if modelo:
            datos.append("%s: %s" % ("modelos" if ", " in modelo else "modelo", texto(modelo)))
        # «2 revisiones» parecía decir que se revisó dos veces: son dos pruebas (20-12-2026)
        n = len(self.revisiones)
        if n:
            datos.append("%d %s" % (n, "prueba" if n == 1 else "pruebas"))
        if self.lean:
            datos.append("1 demostración en Lean")
        # `embedfile`: el fichero exacto de Lean va adjunto al PDF (20-12-2026, `_adjunta`)
        out = [_PREAMBULO.replace("@@RESPALDO@@", _fuentes_de_respaldo())
               .replace("\\usepackage{fvextra}", "\\usepackage{fvextra}\n\\usepackage{embedfile}")
               .replace("@@GRAFOS@@", gt.PREAMBULO)
               .replace("@@PIE@@", texto("revisión de %s" % (self.adjunto or "una prueba"))),
               "{\\sffamily\\bfseries\\LARGE\\color{marca}METAMATEMÁTICO}\\par\\vspace{-3pt}\n"
               "{\\sffamily\\large\\color{tinta2}Revisión de demostraciones}\\par\\vspace{1pt}\n"
               "{\\sffamily\\footnotesize\\color{tinta3}%s}\\par\n\\raya\n"
               % " \\ · \\ ".join(datos),
               "Fichero revisado: %s." % codigo_en_linea(self.adjunto or "—")]
        # LO QUE NECESITA QUIEN LEE, PRIMERO (20-12-2026, el usuario: «que la respuesta pueda
        # entenderse»). Antes abría un párrafo de doce líneas sobre rótulos que a veces ni
        # salían; ahora va el veredicto, lo que conviene mirar y el resumen, y después «Cómo
        # leer este informe», con solo lo que sale en él (`presentar.como_leer`)
        from nucleo.revisor import presentar as _pre
        leer = self._caja("Cómo leer este informe", "gris", "\\begin{itemize}\n%s\n\\end{itemize}"
                          % "\n".join("\\item %s" % texto(x)
                                      for x in _pre.como_leer(self.revisiones))) \
            if self.revisiones else self._caja("Qué se comprobó y qué no", "gris", texto(_AVISO))
        if self.revisiones:
            # EL DOCUMENTO ENTERO (27-11-2026): con varias pruebas, el veredicto del
            # documento, los pasos que certificó Lean, lo citado que hay que comprobar
            # y lo que conviene mirar —lo que se dio a mano para el paper modelo
            #—, todo desde las decisiones de Lean (`revisor/documento.py`)
            from nucleo.revisor import documento as _doc
            res = _doc.resumen(self.revisiones)
            varias = len(self.revisiones) > 1
            if varias:
                out.append("\\section*{El documento}")
                out.append(self._caja("Veredicto del documento", "gris",
                                      "\\par\\smallskip ".join(texto(f)
                                                               for f in _doc.frases(res))))
            # lo que conviene mirar, justo después del veredicto: es lo que hay que hacer
            mirar = _doc.para_revisar(res) if varias else []
            if mirar:
                out.append("\\section*{Lo que conviene mirar}")
                out.append("\\begin{itemize}\n" + "\n".join(
                    "\\item \\textbf{%s}: %s" % (texto(t), _prosa(fr)) for t, fr in mirar)
                    + "\n\\end{itemize}")
            filas = []
            for k, ((pieza, rev), f) in enumerate(zip(self.revisiones, res["filas"]), 1):
                filas.append("%d & %s & %s & %s & %s \\\\" % (
                    k, texto(pieza.get("titulo") or "—"),
                    texto(_doc.en_palabras(f)), texto(titulo_de_la_prueba(rev)[0]),
                    texto(VEREDICTO_ENUNCIADO.get(rev.get("veredicto_enunciado"), "—"))))
            out.append("\\section*{Resumen}")
            out.append(_tabla_larga("\\small", (0.05, 0.22, 0.21, 0.26, 0.26),
                                    ("Nº", "Enunciado", "Pasos que se siguen", "La prueba",
                                     "El enunciado"), filas, aire=True))
            if varias and res["citas"]:
                citan = ["%d & %s & %s \\\\" % (k, texto(f["titulo"]), texto("; ".join(f["citas"])))
                         for k, f in enumerate(res["filas"], 1) if f["citas"]]
                out.append("\\section*{Lo que citan las pruebas}")
                out.append(texto("Lean toma estos resultados como hipótesis y no los comprueba: "
                                 "que digan lo que la prueba les atribuye lo tiene que mirar "
                                 "una persona contra su fuente."))
                out.append(_tabla_larga("\\small", (0.05, 0.30, 0.65),
                                        ("Nº", "Prueba", "Resultados citados"), citan))
        out.append(leer)
        if self.lean:
            out += self._seccion_lean(altos, sin_figura)
        out += self._seccion_definiciones()
        for k, (pieza, rev) in enumerate(self.revisiones, 1):
            out += self._seccion_prueba(k, pieza, rev, altos, sin_figura)
        out += self._seccion_explicabilidad()
        out.append("\\end{document}\n")
        return "\n\n".join(x for x in out if x)

    # ── LA EXPLICABILIDAD, EN SU SECCIÓN (06-12-2026) ───────────────────────
    def _seccion_explicabilidad(self) -> list:
        """Quién hizo cada cosa, en qué orden, qué no se hizo y por qué, lo que costó y
        las palabras del informe. Lo general va una vez; lo de cada prueba, con su título.
        Todo sale del rastro de la revisión (`revisor/explicacion.py`)."""
        from nucleo.documento import gasto_total
        from nucleo.explicabilidad import coste_en_palabras
        from nucleo.revisor import explicacion as ex
        from nucleo.revisor.decidir import ORDEN_EN_PALABRAS
        from nucleo.utils.informe_pdf import (apagadas_tex, etapas_tex, glosario_tex,
                                              pasos_tex)
        c = self.conv
        out = ["\\section{%s}" % texto(ex.TITULO), texto(ex.INTRO)]
        generales, costes = [], []

        def _aparte(apagadas: list) -> list:
            propias = []
            for a in apagadas:
                if a.get("nombre") in ex.GENERALES:
                    if a["nombre"] not in [g["nombre"] for g in generales]:
                        generales.append(a)
                else:
                    propias.append(a)
            return propias

        if self.lean:
            e = ex.explicar_revision_lean(self.lean)
            out.append("\\subsection{Quién hace qué con una prueba en Lean}")
            out.append(etapas_tex(c, ex.ETAPAS_LEAN))
            out.append("\\subsection{Lo que se hizo con tu código}")
            out.append(pasos_tex(c, e["pasos"]))
            propias = _aparte(e["apagadas"])
            if propias:
                out.append(apagadas_tex(c, propias, nombre_en_codigo=False, etiqueta="Por qué no"))
            costes.append(e["coste"])
        if self.revisiones:
            out.append("\\subsection{Quién hace qué con una prueba escrita}")
            out.append(etapas_tex(c, ex.ETAPAS_TEXTO))
            out.append("\\subsection{Cómo decide Lean un paso}")
            out.append(texto(ex.INTRO_ORDEN))
            out.append(_tabla_larga("\\footnotesize", (0.06, 0.56, 0.38),
                                    ("Nº", "Qué se intenta", "Si basta, se dice"),
                                    ["%d & %s & %s \\\\" % (i, texto(q), texto(s))
                                     for i, (q, s) in enumerate(ORDEN_EN_PALABRAS, 1)]))
            varias = len(self.revisiones) > 1
            # LO GENERAL, UNA VEZ (20-12-2026): con dos pruebas eran 9 páginas casi iguales.
            # Lo que se explica igual en todas va en la primera; en las demás, sus datos
            dichos: set = set()
            primera = ""
            for k, (pieza, rev) in enumerate(self.revisiones, 1):
                e = ex.explicar_revision(rev, pieza)
                titulo = pieza.get("titulo") or "la prueba %d" % k
                primera = primera or titulo
                out.append("\\subsection{%s}" % texto(
                    "Lo que se hizo con %s" % titulo if varias else "Lo que se hizo con tu prueba"))
                pasos, quitados = _sin_lo_ya_dicho(e["pasos"], dichos)
                if quitados:
                    out.append(texto("Cómo se hace cada etapa está explicado en «Lo que se hizo "
                                     "con %s»; aquí va solo lo de esta prueba." % primera))
                out.append(pasos_tex(c, pasos))
                propias = _aparte(e["apagadas"])
                if propias:
                    out.append("\\subsubsection{%s}" % texto("Lo que no se hizo con esta prueba, "
                                                             "y por qué"))
                    out.append(apagadas_tex(c, propias, nombre_en_codigo=False,
                                            etiqueta="Por qué no"))
                if e["coste"]:
                    costes.append(e["coste"])
                    if varias:
                        out.append("{\\small %s\\par}" % texto(
                            "Lo que costó esta prueba: %s." % coste_en_palabras(e["coste"])))
            costes += ex.gasto_de_las_hojas(self.revisiones)
        if generales:
            out.append("\\subsection{Lo que no se hace en ninguna revisión, y por qué}")
            out.append(apagadas_tex(c, generales, nombre_en_codigo=False, etiqueta="Por qué no"))
        out.append("\\subsection{Lo que costó}")
        if self.gasto:
            # lo que la página midió de todo (también las lecturas de las pruebas que no
            # se llegaron a comprobar)
            out.append(texto(self.gasto))
        elif costes:
            out.append(texto("Lo que gastó esta revisión, medido: %s."
                             % coste_en_palabras(gasto_total(costes))))
        out.append(texto("Es lo que se contó mientras corría: cada llamada al modelo con sus "
                         "tokens y su precio. Lean corre en este equipo y no se paga."))
        out.append("\\subsection{Palabras de este informe}")
        out.append(glosario_tex(c, ex.GLOSARIO))
        return out


def _sin_lo_ya_dicho(pasos: list, dichos: set) -> tuple:
    """(los pasos de la explicabilidad sin el detalle ni el respaldo que ya salieron, tal
    cual, en otra prueba; cuántos se quitaron). `dichos` se va llenando."""
    out, quitados = [], 0
    for p in pasos or []:
        p = dict(p)
        for campo in ("detalle", "respaldo"):
            clave = (p.get("clave"), campo, p.get(campo) or "")
            if not p.get(campo):
                continue
            if clave in dichos:
                p[campo] = ""
                quitados += 1
            else:
                dichos.add(clave)
        out.append(p)
    return out, quitados


def pdf_de_la_revision(adjunto: str, revisiones: list, lean: Optional[dict] = None,
                       modelo: str = "", momento: Optional[datetime] = None,
                       gasto: str = "") -> bytes:
    """El PDF de la revisión. Sin LaTeX, una página de texto: nunca lanza."""
    informe = InformeDeRevision(adjunto, revisiones, lean, modelo, momento, gasto)
    if lualatex():
        try:
            return componer(informe)[0]
        except Exception as e:                                   # noqa: BLE001
            logger.warning("revisión en PDF: LaTeX no la sacó (%s); va la sencilla", e)
    return _pdf_sencillo(adjunto, revisiones, lean)


def _fuentes_unicode() -> list:
    """Fuentes con ℝ, ∀, ‖ para el PDF sin LaTeX (la Helvetica de PyMuPDF no los
    tiene), sin rutas absolutas en el código: la DejaVu que trae matplotlib, la
    carpeta de fuentes de Windows (WINDIR) y la de los Linux."""
    import os
    out = []
    try:
        import matplotlib
        out.append(os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts",
                                "ttf", "DejaVuSans.ttf"))
    except Exception:                                            # noqa: BLE001
        pass
    if os.environ.get("WINDIR"):
        out += [os.path.join(os.environ["WINDIR"], "Fonts", n)
                for n in ("DejaVuSans.ttf", "seguisym.ttf", "arial.ttf")]
    out += [os.path.join(os.sep, "usr", "share", "fonts", "truetype", "dejavu", "DejaVuSans.ttf")]
    return out


def _pdf_sencillo(adjunto: str, revisiones: list, lean: Optional[dict] = None) -> bytes:
    """Sin LaTeX: texto plano en las páginas que hagan falta, línea a línea.

    POR QUÉ (21-11-2026, la revisión adversarial): antes iba todo en un solo
    cuadro de texto, y si no cabía PyMuPDF no escribía NADA (devuelve el déficit
    en negativo): con unas 20 pruebas, la descarga era una página en blanco."""
    import os
    import textwrap

    import fitz
    lineas = ["Revisión de %s" % adjunto, ""]
    if len(revisiones) > 1:
        # el veredicto del documento, también sin LaTeX (27-11-2026)
        from nucleo.revisor import documento as _doc
        res = _doc.resumen(revisiones)
        lineas.append("EL DOCUMENTO")
        for f in _doc.frases(res):
            lineas += textwrap.wrap(f, 96, initial_indent="   ", subsequent_indent="   ")
        for t, f in _doc.para_revisar(res):
            lineas += textwrap.wrap("%s: %s" % (t, f), 96, initial_indent="   · ",
                                    subsequent_indent="     ")
        lineas.append("")
    if lean:
        lineas += textwrap.wrap("Lean: %s" % (lean.get("resumen") or ""), 100) + [""]
    # las definiciones del documento, una vez (28-12-2026)
    from nucleo.revisor.presentar import avisos_de_definicion, hojas
    for h, _titulos in hojas(revisiones):
        lineas.append("LAS DEFINICIONES DE TU DOCUMENTO, EN LEAN (las escribió un modelo: compáralas)")
        for d in h.get("definiciones") or []:
            if d.get("aceptada"):
                lineas += textwrap.wrap("%s · en Lean: %s" % (d.get("frase") or "— sin frase",
                                                              d.get("lean")), 96,
                                        initial_indent="   ", subsequent_indent="     ")
                for a in avisos_de_definicion(d):
                    lineas += textwrap.wrap("Ojo: %s" % a, 96, initial_indent="     ",
                                            subsequent_indent="     ")
        lineas.append("")
    for pieza, rev in revisiones:
        lineas += textwrap.wrap("%s — %s" % (pieza.get("titulo") or "",
                                             titulo_de_la_prueba(rev)[0]), 100)
        # lo mismo que el compuesto, sin sus tablas (19-12-2026: antes no decía qué dijo
        # Lean de cada paso, solo los conceptos)
        from nucleo.revisor import presentar as pre
        for x in pre.frases_del_resumen(rev):
            lineas += textwrap.wrap(x, 96, initial_indent="   ", subsequent_indent="     ")
        lado = pre.enunciado(rev)
        for x in lado["filas"]:
            lineas += textwrap.wrap("%s · %s · en Lean: %s" % (
                x["id"], x["tuyo"] or x["aviso"], x["lean"] or x["aviso"]), 96,
                initial_indent="   ", subsequent_indent="     ")
        for a in lado["avisos"]:
            lineas += textwrap.wrap("Ojo: %s" % a, 96, initial_indent="   ",
                                    subsequent_indent="     ")
        for x in pre.de_fuera(rev):
            if x["clase"] != "abstracta":
                lineas += textwrap.wrap("%s · %s · en Lean: %s · %s · lo usa: %s" % (
                    x["numero"] or x["clase"], x["dice"], x["lean"], x["que"],
                    pre.quien_lo_usa(x)), 96, initial_indent="   ", subsequent_indent="     ")
        for x in pre.pasos(rev):
            dicho = InformeDeRevision._conceptos(x["conceptos"])
            lineas += textwrap.wrap(" · ".join(y for y in (
                x["paso"], x["rotulo"], x["sale_de"],
                "conceptos: %s" % dicho if dicho else "") if y), 96,
                initial_indent="   ", subsequent_indent="     ")
        lineas.append("")
    # LA EXPLICABILIDAD, TAMBIÉN SIN LATEX (06-12-2026): la misma que en el compuesto
    from nucleo.explicabilidad import en_texto_plano
    from nucleo.revisor import explicacion as ex
    lineas += ["", ex.TITULO.upper(), ""]
    lineas += textwrap.wrap(ex.INTRO, 100) + [""]
    if lean:
        lineas += en_texto_plano(ex.explicar_revision_lean(lean)) + [""]
    for pieza, rev in revisiones:
        if len(revisiones) > 1:
            lineas += ["— %s" % (pieza.get("titulo") or "Prueba"), ""]
        lineas += en_texto_plano(ex.explicar_revision(rev, pieza)) + [""]
    fuente = next((p for p in _fuentes_unicode() if os.path.exists(p)), None)
    d, pag, y = fitz.open(), None, 0
    for linea in lineas:
        if pag is None or y > 800:
            pag, y = d.new_page(), 60
            if fuente:
                pag.insert_font(fontname="nle", fontfile=fuente)
        if linea:
            pag.insert_text((50, y), linea, fontsize=9, fontname="nle" if fuente else "helv")
        y += 12
    return d.tobytes()
