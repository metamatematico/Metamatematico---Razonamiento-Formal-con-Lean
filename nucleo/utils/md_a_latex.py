# -*- coding: utf-8 -*-
"""Del Markdown que escribe el modelo a LaTeX, para el informe en PDF.

POR QUÉ EXISTE (14-11-2026)
---------------------------
La explicación en español de la prueba —lo que en el código se llama «la
traducción»— llega en Markdown con fórmulas entre `$…$`. La pantalla las
compone; el PDF anterior no: quitaba el Markdown, dejaba la fórmula como
código fuente (`\\int_a^b f(x)\\,dx`) y cambiaba cada símbolo por una palabra
inglesa («forall», «in», «subset»). El alumno descargaba un documento peor que
lo que acababa de leer.

Aquí cada fórmula va a LaTeX tal cual y el resto se convierte: títulos, listas,
negritas, citas, tablas, código. No hay `pandoc` en el equipo, y aunque lo
hubiera: lo que entra es texto de un modelo, y hay dos cosas que un conversor
general no hace.

LAS DOS COSAS
-------------
1. **Una fórmula rota no puede tumbar el documento.** Cada fórmula se marca con
   su número (`%%F12a` … `%%F12z`, líneas de comentario), de modo que un error
   de LaTeX se puede atribuir a UNA fórmula por su número de línea, y esa
   fórmula —solo esa— se vuelve a escribir como texto literal. Las que tienen
   llaves o entornos sin cerrar ni llegan a LaTeX: salen literales desde el
   principio.

2. **El texto de un modelo no ejecuta nada.** Fuera de las fórmulas todo se
   escapa. Dentro, una fórmula que nombre una orden que no es de matemáticas
   (`\\input`, `\\directlua`, `\\write`, `\\def`…) sale literal. LuaLaTeX se
   llama además sin `shell-escape`.

LO QUE NO HACE
--------------
No es un Markdown completo. Cubre lo que el formalizador y el explicador
escriben —está en sus prompts— y lo que no reconoce lo deja como texto, que es
lo seguro: un asterisco de más se ve, no rompe nada.
"""
from __future__ import annotations

import re
from typing import Optional

# ═══════════════════════════════════════════════════════════════════════════
# CARACTERES
# ═══════════════════════════════════════════════════════════════════════════
_ESPECIALES = {
    "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "$": r"\$", "&": r"\&",
    "#": r"\#", "_": r"\_", "%": r"\%", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

#: Los emoji que el propio sistema pone en sus avisos, dichos con un signo que
#: las fuentes del informe sí tienen. Los demás emoji se quitan: una fuente de
#: color no entra en un PDF de LaTeX, y un cuadro vacío es peor que nada.
_EMOJI = {
    "✅": "✓", "✔": "✓", "☑": "✓", "❌": "✗", "✖": "✗", "❎": "✗",
    "⚠": "⚠", "ℹ": "", "⏱": "⏱", "☁": "☁", "🔍": "", "💡": "", "📌": "",
    "👉": "→", "➡": "→", "⬅": "←", "🟩": "■", "🟦": "■", "⬜": "□", "⬛": "■",
    "🔹": "·", "🔸": "·", "⭐": "★", "📎": "", "🧮": "", "📊": "", "🔬": "",
}

#: Símbolos matemáticos que, sueltos en el texto, se componen con la fuente de
#: matemáticas (la misma de las fórmulas) y no con una fuente de respaldo.
#: Solo los que Latin Modern Math trae seguro; el resto sale por el respaldo.
_MATEMATICOS = set(
    "∀∃∄∈∉∋⊆⊂⊇⊃⊄∪∩∖∅→←↔⇒⇐⇔⟹⟸⟺↦⟶⟵↪↠∧∨¬≤≥≠≈≡≅≃∼∝∞√∑∏∫∮∂∇∘⊕⊗⊤⊥⊢⊨∣∤∥×÷±∓"
    "⌊⌋⌈⌉⟨⟩‖ℝℕℤℚℂℙℍℵℓ∎□"
    "αβγδεζηθικλμνξπρστυφχψωϵϑϕϱ"
    "ΓΔΘΛΞΠΣΦΨΩ"
)


def _es_emoji_sin_tabla(c: str) -> bool:
    o = ord(c)
    return (0x1F000 <= o <= 0x1FAFF or 0x2700 <= o <= 0x27BF and c not in "✓✗✔✖"
            or o in (0xFE0F, 0x200D, 0x20E3))


def texto(s: str) -> str:
    """Texto corrido, escapado para LaTeX.

    Los símbolos matemáticos sueltos se meten en `\\ensuremath`, los emoji
    conocidos se dicen con un signo y los desconocidos se quitan.
    """
    out = []
    for c in s or "":
        if c in _ESPECIALES:
            out.append(_ESPECIALES[c])
        elif c in _EMOJI:
            out.append(_EMOJI[c])
        elif c in _MATEMATICOS:
            out.append(r"\ensuremath{%s}" % c)
        elif _es_emoji_sin_tabla(c):
            continue
        elif c == "\u00a0" or c == "\u202f":
            out.append("~")
        elif ord(c) < 32 and c not in "\n\t":
            continue
        else:
            out.append(c)
    return "".join(out)


def codigo_en_linea(s: str) -> str:
    """Un nombre o un trozo de código dentro de una frase.

    Se escapa entero —aquí un `_` es un guion bajo, nunca una cursiva— y se
    deja partir tras un punto, un guion bajo o una barra, para que
    `intervalIntegral.integral_eq_sub_of_hasDerivAt` no se salga del margen.
    """
    out = []
    for c in s or "":
        if c in _ESPECIALES:
            out.append(_ESPECIALES[c])
        elif c == " ":
            out.append(r"\ ")
        elif ord(c) < 32:
            out.append(r"\ ")
        else:
            out.append(c)
        if c in "._/":
            out.append(r"\allowbreak{}")
    return r"\cod{%s}" % "".join(out)


# ═══════════════════════════════════════════════════════════════════════════
# FÓRMULAS
# ═══════════════════════════════════════════════════════════════════════════
#: Órdenes que no son de matemáticas. Una fórmula que nombre alguna sale
#: literal: lo que escribe un modelo no define, no lee ficheros y no ejecuta.
_PROHIBIDAS = frozenset("""
input include includeonly openin openout read readline write immediate closein
closeout newwrite newread def edef gdef xdef let futurelet catcode lccode uccode
csname endcsname expandafter noexpand newcommand renewcommand providecommand
DeclareRobustCommand newenvironment renewenvironment usepackage RequirePackage
documentclass directlua latelua luaexec luadirect luacode special pdfliteral
pdfextension pdfobj shipout loop repeat afterassignment aftergroup everypar
everymath everydisplay everyhbox everyvbox everyjob everycr jobname errmessage
message typeout scantokens scantextokens lowercase uppercase makeatletter
makeatother begingroup endgroup global long outer chardef mathchardef countdef
dimendef skipdef toksdef font fontspec setmainfont setmathfont newfontfamily
verb lstinline url href includegraphics end@document enddocument bye dump
ShellEscape write18 pdfshellescape InputIfFileExists IfFileExists
""".split())

_ORDEN = re.compile(r"\\([A-Za-z@]+)")
_ENTORNO = re.compile(r"\\(begin|end)\s*\{([^{}]*)\}")
#: entornos que solo valen fuera de una fórmula, y con qué se sustituyen dentro
_ENTORNOS_DE_FUERA = {
    "align": "aligned", "align*": "aligned", "eqnarray": "aligned",
    "eqnarray*": "aligned", "gather": "gathered", "gather*": "gathered",
    "multline": "gathered", "multline*": "gathered", "flalign": "aligned",
    "flalign*": "aligned", "alignat": "aligned", "alignat*": "aligned",
    "equation": None, "equation*": None, "displaymath": None, "math": None,
}
_ENTORNOS_DE_DENTRO = frozenset("""
aligned gathered split cases dcases rcases matrix pmatrix bmatrix Bmatrix
vmatrix Vmatrix smallmatrix array alignedat gathered subarray
""".split())


def _equilibrada(src: str) -> bool:
    """Llaves, `\\left`/`\\right` y entornos, todos cerrados y en orden."""
    hondo = 0
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if c == "\\":
            i += 2
            continue
        if c == "{":
            hondo += 1
        elif c == "}":
            hondo -= 1
            if hondo < 0:
                return False
        i += 1
    if hondo:
        return False
    if len(re.findall(r"\\left(?![A-Za-z])", src)) != len(re.findall(r"\\right(?![A-Za-z])", src)):
        return False
    pila = []
    for m in _ENTORNO.finditer(src):
        if m.group(1) == "begin":
            pila.append(m.group(2))
        elif not pila or pila.pop() != m.group(2):
            return False
    return not pila


#: un subíndice o un exponente que es una orden con argumentos, sin llaves:
#: `_\mathbb{R}`, `^\frac{1}{2}`
_SUBINDICE_CON_ORDEN = re.compile(
    r"([_^])\s*(\\[A-Za-z]+\*?(?:\s*\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})+)")


def cortes_en_comas(s: str) -> str:
    """Deja partir una fórmula aparte detrás de sus comas de primer nivel.

    TeX solo parte una fórmula en línea detrás de una relación o de una
    operación. Una fórmula larga del modelo —«∀ T simétrica, ∃ n ∈ ℕ, ∃ b :
    base ortonormal…, ∀ i, T(bᵢ) = μᵢ bᵢ»— se partía en el último `=` y dejaba
    «μᵢ bᵢ.» sola en otra línea (15-11-2026). Una coma entre paréntesis,
    corchetes o llaves no se toca: `f(x, y)` no se parte."""
    out, hondo, i, n = [], 0, 0, len(s)
    while i < n:
        c = s[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|.)", s[i:])
            tok = m.group(0) if m else c
            nombre = m.group(1) if m else ""
            if nombre in ("left", "{", "langle", "lvert", "lVert"):
                hondo += 1
            elif nombre in ("right", "}", "rangle", "rvert", "rVert"):
                hondo -= 1
            out.append(tok)
            i += len(tok)
            continue
        if c in "{([":
            hondo += 1
        elif c in "})]":
            hondo -= 1
        out.append(c)
        if c == "," and hondo == 0:
            out.append("\\allowbreak ")
        i += 1
    return "".join(out)


def formula_segura(src: str) -> Optional[str]:
    """La fórmula lista para LaTeX, o None si hay que escribirla literal."""
    s = (src or "").strip()
    if not s:
        return None
    if any(m.group(1) in _PROHIBIDAS for m in _ORDEN.finditer(s)):
        return None
    if "\\\\[" in s and re.search(r"\\\\\[[^\]]*[A-Za-z]{3}", s):
        # `\\[1cm]` vale; `\\[texto…` abriría un argumento que no lo es
        s = re.sub(r"\\\\\[(?![0-9.\s-]*(pt|em|ex|cm|mm|mu)\])", r"\\\\ [", s)
    # lo que solo entiende MathJax/KaTeX
    s = re.sub(r"\\require\s*\{[^{}]*\}", "", s)
    s = re.sub(r"\\label\s*\{[^{}]*\}", "", s)
    s = re.sub(r"\\(nonumber|notag)\b", "", s)
    s = re.sub(r"\\tag\*?\s*\{([^{}]*)\}", r"\\qquad(\\text{\1})", s)
    s = s.replace("\\newline", "\\\\")
    # los entornos de primer nivel que no valen dentro de `\[ … \]`
    for viejo, nuevo in _ENTORNOS_DE_FUERA.items():
        for marca in ("begin", "end"):
            patron = "\\%s{%s}" % (marca, viejo)
            if patron in s:
                s = s.replace(patron, "\\%s{%s}" % (marca, nuevo) if nuevo else "")
    s = s.strip()
    if not s or not _equilibrada(s):
        return None
    # `\mathrm{finrank}_\mathbb{R} E`: TeX toma como subíndice solo la orden
    # `\mathbb`, sin su argumento, y con unicode-math eso es un error. MathJax
    # lo acepta, así que los modelos lo escriben; la fórmula salía literal en
    # el informe del teorema espectral (15-11-2026). Se le ponen las llaves.
    s = _SUBINDICE_CON_ORDEN.sub(r"\1{\2}", s)
    # un `%` sin escapar se comería el resto de la línea, con su `\)`
    if re.search(r"(?<!\\)%", s):
        return None
    # una línea en blanco dentro de una fórmula es un `\par`: error seguro
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s


def _en_display(s: str) -> str:
    """Una fórmula de varias líneas necesita un entorno que las entienda."""
    if "\\begin{" in s:
        return s
    if re.search(r"\\\\", s) or re.search(r"(?<!\\)&", s):
        env = "aligned" if re.search(r"(?<!\\)&", s) else "gathered"
        return "\\begin{%s}\n%s\n\\end{%s}" % (env, s, env)
    return s


# ═══════════════════════════════════════════════════════════════════════════
# EL CONVERSOR
# ═══════════════════════════════════════════════════════════════════════════
_A, _Z = "\ue000", "\ue001"          # delimitan una pieza protegida
_PIEZA = re.compile(_A + r"(\d+)" + _Z)
_B1, _B0, _I1, _I0, _T1, _T0 = "\ue010", "\ue011", "\ue012", "\ue013", "\ue014", "\ue015"

_DISPLAY = re.compile(r"(?<!\\)\$\$(.+?)(?<!\\)\$\$|\\\[(.+?)\\\]", re.S)
_INLINE = re.compile(
    r"(?<![\\$])\$(?![\s$])((?:[^$\\\n]|\\.)+?)(?<![\s\\])\$(?![\d$])"
    r"|\\\((.+?)\\\)", re.S)
_CODIGO = re.compile(r"(`+)(.+?)\1", re.S)
_VALLA = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*([^\n`]*)$")
_TITULO = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
_RAYA = re.compile(r"^\s{0,3}([-*_])(\s*\1){2,}\s*$")
_ITEM = re.compile(r"^(\s*)([-*+•]|\d{1,3}[.)])\s+(.*)$")
_SEPARADOR_DE_TABLA = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


class Conversor:
    """Convierte un texto y recuerda sus fórmulas, para poder repetir la
    conversión dejando literales las que LaTeX rechazó.

        c = Conversor(literales={12})
        tex = c.convertir(markdown)
        c.formulas            # número -> fuente, de las que se compusieron
    """

    def __init__(self, literales=None, todo_literal: bool = False,
                 nivel_de_titulo: int = 2):
        self.literales = set(literales or ())
        self.todo_literal = todo_literal
        self.nivel = nivel_de_titulo
        self.piezas: list = []          # LaTeX de cada pieza protegida
        self.formulas: dict = {}        # número de fórmula -> fuente
        self._n_formula = 0

    # ── piezas protegidas ────────────────────────────────────────────────
    def _guarda(self, latex: str) -> str:
        self.piezas.append(latex)
        return "%s%d%s" % (_A, len(self.piezas) - 1, _Z)

    def _formula(self, src: str, display: bool) -> str:
        self._n_formula += 1
        k = self._n_formula
        segura = None if (self.todo_literal or k in self.literales) else formula_segura(src)
        if segura is None:
            limpio = " ".join((src or "").split())
            if display:
                return self._guarda("\\par\\smallskip\\noindent\\hspace*{1.5em}%s\\par\\smallskip\n"
                                    % codigo_en_linea(limpio))
            return self._guarda(codigo_en_linea(limpio))
        self.formulas[k] = src
        if display:
            # Un entorno propio y no `\[ … \]`: vale igual al empezar un
            # párrafo, dentro de una lista o de una cita, sin dejar la línea
            # en blanco que `\[` deja cuando abre párrafo.
            dentro = _en_display(segura)
            if "\\begin{" not in dentro:
                dentro = cortes_en_comas(dentro)
            cuerpo = "\\begin{formula}\\(\\displaystyle\n%s\n\\)\\end{formula}" % dentro
            return self._guarda("%%\n%%%%F%da\n%s%%\n%%%%F%dz\n" % (k, cuerpo, k))
        cuerpo = "\\(%s\\)" % segura.replace("\n", " ")
        # Las marcas van en líneas propias de comentario. El `%` de delante se
        # come el salto de línea y deja el espacio que hubiera antes. Detrás va
        # `{}`: TeX tira los espacios con que EMPIEZA una línea, y sin él
        # «$x$ tres puntos» salía «xtres puntos».
        return self._guarda("%%\n%%%%F%da\n%s%%\n%%%%F%dz\n{}" % (k, cuerpo, k))

    def _protege(self, s: str) -> str:
        """Saca código en línea y fórmulas; lo que queda es texto y marcas."""
        def _cod(m):
            return self._guarda(codigo_en_linea(m.group(2).strip() or m.group(2)))

        def _disp(m):
            # La fórmula va en su propio párrafo, CON LA SANGRÍA de su línea:
            # dentro de un punto de una lista tiene que seguir siendo de ese
            # punto, o la lista se parte y la numeración vuelve a empezar.
            origen = m.string
            linea = origen.rfind("\n", 0, m.start()) + 1
            sangria = re.match(r"[ \t]*", origen[linea:m.start()]).group(0)
            return "\n\n%s%s\n\n%s" % (sangria, self._formula(m.group(1) or m.group(2), True),
                                      sangria)

        def _inl(m):
            return self._formula(m.group(1) or m.group(2), False)

        s = _CODIGO.sub(_cod, s)
        s = _DISPLAY.sub(_disp, s)
        s = _INLINE.sub(_inl, s)
        return s

    # ── en línea ─────────────────────────────────────────────────────────
    def _en_linea(self, s: str) -> str:
        # enlaces: el texto se queda, la dirección va a `\href`
        def _enlace(m):
            url = m.group(2).strip().replace("\\", "/")
            url = re.sub(r"([%#&_{}])", r"\\\1", url)
            return self._guarda("\\href{%s}{%s}" % (url, self._en_linea(m.group(1))))
        s = re.sub(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)", _enlace, s)
        # HTML suelto que usa el panel
        s = re.sub(r"<\s*br\s*/?>", "\n", s, flags=re.I)
        s = re.sub(r"<\s*sub\s*>(.*?)<\s*/\s*sub\s*>",
                   lambda m: _T1 + m.group(1) + _T0, s, flags=re.I | re.S)
        s = re.sub(r"</?\s*(span|div|p|b|i|em|strong|u|sup|small|center)\b[^>]*>", "", s, flags=re.I)
        # negrita y cursiva. El guion bajo solo es cursiva en frontera de
        # palabra (CommonMark): `snake_case` nunca lo es.
        s = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", lambda m: _B1 + m.group(1) + _B0, s, flags=re.S)
        s = re.sub(r"(?<![\w\\])__(?=\S)(.+?)(?<=\S)__(?!\w)", lambda m: _B1 + m.group(1) + _B0, s, flags=re.S)
        s = re.sub(r"(?<![\w*\\])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![\w*])",
                   lambda m: _I1 + m.group(1) + _I0, s)
        s = re.sub(r"(?<![\w\\])_(?=[^\s_])([^_\n]+?)(?<=[^\s_])_(?!\w)",
                   lambda m: _I1 + m.group(1) + _I0, s)
        s = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"\1", s)
        s = texto(s)
        for marca, tex in ((_B1, "\\textbf{"), (_B0, "}"), (_I1, "\\emph{"), (_I0, "}"),
                           (_T1, "{\\footnotesize\\color{tinta2}"), (_T0, "}")):
            s = s.replace(marca, tex)
        return s

    # ── bloques ──────────────────────────────────────────────────────────
    def _titulo(self, nivel: int, cuerpo: str) -> str:
        orden = {1: "\\subsection*", 2: "\\subsection*", 3: "\\subsubsection*"}.get(
            max(1, nivel + self.nivel - 2), "\\paragraph*")
        return "%s{%s}\n" % (orden, self._en_linea(cuerpo))

    def _lista(self, lineas: list) -> str:
        """Una lista con sus sublistas, por sangría."""
        out, pila = [], []          # pila de (sangría, entorno)
        abierto = False

        def _cierra_hasta(sangria):
            nonlocal abierto
            while pila and pila[-1][0] > sangria:
                out.append("\\end{%s}" % pila.pop()[1])
            abierto = bool(pila)

        for l in lineas:
            m = _ITEM.match(l)
            if not m:
                if out:
                    out.append(self._en_linea(l.strip()))
                continue
            sangria = len(m.group(1).replace("\t", "    "))
            env = "enumerate" if m.group(2)[0].isdigit() else "itemize"
            if pila and sangria < pila[-1][0]:
                _cierra_hasta(sangria)
            if not pila or sangria > pila[-1][0]:
                if len(pila) >= 3:                  # LaTeX admite cuatro niveles
                    sangria = pila[-1][0]
                else:
                    pila.append((sangria, env))
                    out.append("\\begin{%s}" % env)
            elif pila[-1][1] != env:
                out.append("\\end{%s}" % pila.pop()[1])
                pila.append((sangria, env))
                out.append("\\begin{%s}" % env)
            out.append("\\item %s" % self._en_linea(m.group(3)))
        while pila:
            out.append("\\end{%s}" % pila.pop()[1])
        return "\n".join(out) + "\n"

    def _tabla(self, filas: list) -> str:
        def _celdas(l):
            l = l.strip()
            if l.startswith("|"):
                l = l[1:]
            if l.endswith("|") and not l.endswith("\\|"):
                l = l[:-1]
            return [c.strip() for c in re.split(r"(?<!\\)\|", l)]
        cab = _celdas(filas[0])
        cuerpo = [_celdas(l) for l in filas[2:]]
        n = max(1, len(cab))
        out = ["\\par\\smallskip\\noindent\\begingroup\\small",
               "\\begin{tabularx}{\\linewidth}{%s}" % ("".join(["Y"] * n)),
               "\\toprule",
               " & ".join("\\textbf{%s}" % self._en_linea(c) for c in cab) + " \\\\",
               "\\midrule"]
        for f in cuerpo:
            f = (f + [""] * n)[:n]
            out.append(" & ".join(self._en_linea(c) for c in f) + " \\\\")
        out += ["\\bottomrule", "\\end{tabularx}\\endgroup\\par\\smallskip"]
        return "\n".join(out) + "\n"

    def _bloques(self, s: str) -> str:
        lineas = s.split("\n")
        out, parrafo = [], []
        i, n = 0, len(lineas)

        def _suelta():
            if parrafo:
                out.append(self._en_linea(" ".join(x.strip() for x in parrafo)) + "\n")
                parrafo.clear()

        while i < n:
            l = lineas[i]
            if not l.strip():
                _suelta()
                i += 1
                continue
            m = _TITULO.match(l)
            if m:
                _suelta()
                out.append(self._titulo(len(m.group(1)), m.group(2)))
                i += 1
                continue
            if _RAYA.match(l):
                _suelta()
                out.append("\\raya\n")
                i += 1
                continue
            if l.lstrip().startswith(">"):
                _suelta()
                cita = []
                while i < n and lineas[i].lstrip().startswith(">"):
                    cita.append(re.sub(r"^\s*>\s?", "", lineas[i]))
                    i += 1
                out.append("\\begin{cita}\n%s\\end{cita}\n" % self._bloques("\n".join(cita)))
                continue
            if _ITEM.match(l):
                _suelta()
                bloque = []
                while i < n:
                    li = lineas[i]
                    if _ITEM.match(li) or (li.strip() and li[:1] in " \t" and bloque):
                        bloque.append(li)
                        i += 1
                    elif (not li.strip() and i + 1 < n
                          and (_ITEM.match(lineas[i + 1]) or lineas[i + 1][:1] in " \t")
                          and lineas[i + 1].strip()):
                        i += 1                       # línea en blanco dentro de la lista
                    else:
                        break
                out.append(self._lista(bloque))
                continue
            if ("|" in l and i + 1 < n and _SEPARADOR_DE_TABLA.match(lineas[i + 1])
                    and "|" in lineas[i + 1]):
                _suelta()
                filas = []
                while i < n and "|" in lineas[i] and lineas[i].strip():
                    filas.append(lineas[i])
                    i += 1
                out.append(self._tabla(filas))
                continue
            parrafo.append(l)
            i += 1
        _suelta()
        return "\n".join(out)

    # ── entrada ──────────────────────────────────────────────────────────
    def convertir(self, markdown: str) -> str:
        """El documento entero. Los bloques de código van primero: dentro de
        una valla nada es Markdown ni fórmula."""
        tramos, actual, valla, lenguaje, codigo = [], [], None, "", []
        for l in (markdown or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            m = _VALLA.match(l)
            if valla is None:
                if m:
                    tramos.append(("md", "\n".join(actual)))
                    actual, valla, lenguaje, codigo = [], m.group(1)[0], m.group(2).strip(), []
                else:
                    actual.append(l)
            elif m and m.group(1)[0] == valla and not m.group(2).strip():
                tramos.append(("codigo", (lenguaje, "\n".join(codigo))))
                valla = None
            else:
                codigo.append(l)
        if valla is not None:                         # valla sin cerrar
            tramos.append(("codigo", (lenguaje, "\n".join(codigo))))
        else:
            tramos.append(("md", "\n".join(actual)))

        out = []
        for clase, x in tramos:
            if clase == "codigo":
                out.append(bloque_de_codigo(x[1], x[0]))
            elif x.strip():
                out.append(self._bloques(self._protege(x)))
        tex = "\n".join(out)
        # las piezas pueden contener piezas (un enlace con código dentro)
        for _ in range(4):
            if not _PIEZA.search(tex):
                break
            tex = _PIEZA.sub(lambda m: self.piezas[int(m.group(1))], tex)
        return tex

    def en_linea(self, s: str) -> str:
        """Una frase suelta —un título, una celda—, sin párrafos ni listas."""
        tex = self._en_linea(self._protege(s or ""))
        for _ in range(4):
            if not _PIEZA.search(tex):
                break
            tex = _PIEZA.sub(lambda m: self.piezas[int(m.group(1))], tex)
        return tex.replace("\n\n", " ").strip()


def bloque_de_codigo(codigo: str, lenguaje: str = "", numerado: bool = False) -> str:
    """Un bloque de código literal. Dentro no se interpreta nada; lo único que
    podría cerrarlo antes de tiempo es su propia orden de cierre."""
    cuerpo = (codigo or "").replace("\t", "    ").rstrip("\n")
    cuerpo = cuerpo.replace("\\end{Verbatim}", "\\end {Verbatim}")
    cuerpo = "".join(c for c in cuerpo if c == "\n" or ord(c) >= 32)
    if not cuerpo.strip():
        return ""
    lean = (lenguaje or "").lower().startswith("lean")
    opciones = "numbers=left" if numerado else ""
    return ("\\begin{%s}\n\\begin{Verbatim}[%s]\n%s\n\\end{Verbatim}\n\\end{%s}\n"
            % ("codigolean" if lean else "codigo", opciones, cuerpo,
               "codigolean" if lean else "codigo"))


_MARCA_A = re.compile(r"^%%F(\d+)a$")
_MARCA_Z = re.compile(r"^%%F(\d+)z$")


def formulas_por_linea(tex: str) -> dict:
    """número de línea del .tex (desde 1) -> número de la fórmula que ocupa
    esa línea. Sirve para atribuir un error de LaTeX a su fórmula."""
    fuera, dentro = {}, None
    for i, l in enumerate(tex.split("\n"), 1):
        a = _MARCA_A.match(l)
        if a:
            dentro = int(a.group(1))
            continue
        if _MARCA_Z.match(l):
            # el error de una fórmula sin cerrar se declara a veces una línea
            # después: la de la marca de cierre también es suya
            fuera[i] = dentro if dentro is not None else int(_MARCA_Z.match(l).group(1))
            dentro = None
            continue
        if dentro is not None:
            fuera[i] = dentro
    return fuera
