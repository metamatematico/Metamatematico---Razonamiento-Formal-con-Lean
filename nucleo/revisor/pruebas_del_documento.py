# -*- coding: utf-8 -*-
"""Los enunciados de un documento y SUS pruebas, sin modelo (20-11-2026).

Para revisar las pruebas de un paper hay que saber dónde empieza y acaba cada
una, y de qué enunciado es. Eso está escrito en el documento y no hace falta
preguntárselo a un modelo:

  · en LaTeX, los entornos: `\\begin{lemma}…\\end{lemma}` seguido de
    `\\begin{proof}…\\end{proof}` (o `\\begin{proof}[Proof of Theorem A]` más abajo);
  · en el texto de un PDF, los encabezados («Lemma 2.1.», «Theorem A.»,
    «Proposición 3.»…) y las pruebas desde «Proof.» / «Proof of Theorem A.» /
    «Demostración.» hasta el «□» (o «∎», «QED»).

Lo que no se encuentra no se inventa: un enunciado sin prueba sale con la
prueba vacía, y una prueba sin enunciado reconocible sale con el suyo vacío.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass

#: las palabras de un resultado. Junto al inglés, el francés y el alemán; junto al
#: español, el portugués y el italiano (28-12-2026: de cinco artículos de arXiv que no
#: estaban en inglés, en cuatro no se reconocía ninguna prueba)
_TIPOS_EN = (r"Theorem|Lemma|Proposition|Corollary|Claim|Example|Remark|Fact|Observation|"
             r"Exercise|Th[ée]or[èe]me|Lemme|Corollaire|Remarque|Exemple|Fait|Affirmation|Satz|"
             r"Hilfssatz|Korollar|Folgerung|Behauptung|Beispiel|Bemerkung")
_TIPOS_ES = (r"Teorema|Lema|Proposici[oó]n|Corolario|Afirmaci[oó]n|Ejemplo|Observaci[oó]n|"
             r"Ejercicio|Hecho|Proposi[çc][ãa]o|Corol[áa]rio|Afirma[çc][ãa]o|Exemplo|"
             r"Observa[çc][ãa]o|Proposizione|Corollario|Affermazione|Esempio|Osservazione")
#: los que se escriben también sin número («Teorema. …», «Lema (Zorn). …»), que es lo
#: corriente en un trabajo de clase. Sin «Claim» ni «Observación»: sin número suelen ir
#: DENTRO de una prueba, y la partirían
_TIPOS_SIN_NUMERO = (r"Theorem|Lemma|Proposition|Corollary|Th[ée]or[èe]me|Lemme|Corollaire|Satz|"
                     r"Hilfssatz|Korollar|Folgerung|Teorema|Lema|Proposici[oó]n|Corolario|"
                     r"Proposi[çc][ãa]o|Corol[áa]rio|Proposizione|Corollario")
#: lo que solo CORTA un enunciado (no trae prueba que revisar): una definición o una
#: conjetura detrás de un teorema marca dónde acaba este (29-11-2026)
_SOLO_CORTAN = (r"Definition|Notation|Convention|Conjecture|Question|Problem|Assumption|"
                r"Setting|Axiom[ae]?|D[ée]finition|Vermutung|Bezeichnung|Definici[oó]n|"
                r"Notaci[oó]n|Convenci[oó]n|Conjetura|Pregunta|Problema|Nota|Defini[çc][ãa]o|"
                r"Nota[çc][ãa]o|Definizione")
#: el número: «A», «2.1», «A.1» (apéndices), «IV»
_NUM = r"[IVXLC]{2,}(?![A-Za-z])|[A-Z](?:\.\d+)*|\d+(?:\.\d+)*"
#: el título que va detrás del número, entre paréntesis o corchetes. Puede llevar dentro
#: una cita o un paréntesis («(Ramsey [Ram29, Theorem B])», «(Bolzano (caso real))») y
#: pasar de una línea a otra
_TITULO = (r"(?:[ \t]*(?:\((?:[^()\n]|\n(?!\s*\n)|\([^()\n]{0,60}\)){1,160}\)|"
           r"\[[^\]\n]{1,80}\]))")
#: lo que va detrás: un punto o dos puntos (también «1.-» y «1. —»), una raya, o el fin de
#: la línea
_PUNTO = r"(?:[ \t]*[.:](?=\s|[-–—]|\Z)|[ \t]+[–—](?=\s))"
_TRAS = _TITULO + r"?(?:" + _PUNTO + r"|[ \t]*(?=\n))"
#: empieza por mayúscula: «…se sigue de la\ndemostración. Además…» no es un encabezado
_MAYUSCULA = r"(?=[A-ZÁÉÍÓÚÀÈÂÊÇÖ])"
#: «Lemma 2.1.» con el número COMPLETO antes del punto: «Lemma 5.2 derives…»,
#: partido al final de una línea, no es un encabezado (sonda del 20-11 sobre el
#: paper modelo). OTROS ESTILOS (29-11-2026, el barrido de generalidad:
#: con «Theorem 1 (Main).», «THEOREM 1.» o «Lemma A.1.» un artículo salía con 0
#: enunciados): la palabra en cualquier caja, títulos, apéndices y dos puntos
_ENCABEZADO = re.compile(
    r"(?m)^[ \t]*((?i:%s|%s))[ \t]+(%s)%s" % (_TIPOS_EN, _TIPOS_ES, _NUM, _TRAS))
#: EL NÚMERO DELANTE («1.20 Theorem.», como en Rudin y en muchos apuntes): solo con un
#: número con punto, para no tomar «3 Lemmas follow» por un encabezado
_ENCABEZADO_NUMERO_PRIMERO = re.compile(
    r"(?m)^[ \t]*(\d+(?:\.\d+)+)[ \t]+((?i:%s|%s))%s" % (_TIPOS_EN, _TIPOS_ES, _TRAS))
#: SIN NÚMERO: solo con mayúscula y con su punto. El segundo grupo es el título
_ENCABEZADO_SIN_NUMERO = re.compile(
    r"(?m)^[ \t]*%s((?i:%s))(%s?)%s" % (_MAYUSCULA, _TIPOS_SIN_NUMERO, _TITULO, _PUNTO))
_CORTE = re.compile(r"(?m)^[ \t]*(?:(?i:%s)[ \t]+(?:%s)|%s(?i:%s))%s" % (
    _SOLO_CORTAN, _NUM, _MAYUSCULA, _SOLO_CORTAN, _TRAS))
#: CÓMO EMPIEZA UNA PRUEBA. Solo se conocían «Proof», «Demostración» y «Prueba»
#: (28-12-2026): un documento con «Dem.» salía con sus 21 pruebas vacías, pegadas a los
#: enunciados. Las abreviaturas, siempre con su punto; las palabras enteras valen también
#: solas en su línea
_PRUEBA_ENTERA = (r"Proof|Demostraci[oó]n|Prueba|Soluci[oó]n|Solution|D[ée]monstration|Preuve|"
                  r"Beweis|L[öo]sung|Demonstra[çc][ãa]o|Prova|Solu[çc][ãa]o|Dimostrazione|"
                  r"Soluzione|Sketch|Esbozo|Bosquejo|Esquisse|Beweisskizze")
_PRUEBA_BREVE = r"Pf|Dem|D[ée]m|Bew|Dim"
_BOSQUEJO = (r"(?:(?:sketch|idea|outline|esbozo|bosquejo|esquisse|id[ée]e)[ \t]+(?:of|de)"
             r"(?:[ \t]+(?:the|la))?[ \t]+)?")
#: «Proof of Corollary 1.1.»: el nombre entero, con su número y sus puntos; también
#: «Proof of Lemma 3.2 (a).», «PROOF.», «Proof:», «Proof sketch.» y «Proof (⇒).»
_PRUEBA = re.compile(
    r"(?m)^[ \t]*%s(?i:%s)(?:"
    r"(?i:%s|%s)(?:[ \t]+(?i:sketch))?(?:[ \t]*\([^)\n]{1,20}\))?"
    r"(?:[ \t]+(?i:of(?: the)?|de(?:l| la| los| las)?|du|von|des|zu[mr]?|do|da|dell[ao'’]?)[ \t]+"
    r"((?i:%s|%s)[ \t]+(?:%s)(?:[ \t]*\([^)\n]{1,40}\))?|[^.:\n]{1,60}))?%s"
    r"|(?i:%s)[ \t]*(?=\n|\Z))"
    % (_MAYUSCULA, _BOSQUEJO, _PRUEBA_ENTERA, _PRUEBA_BREVE, _TIPOS_EN, _TIPOS_ES, _NUM, _PUNTO,
       _PRUEBA_ENTERA))
#: el texto de un PDF no dice dónde acaba un enunciado (va en cursiva, que el
#: texto plano pierde): se corta en un tope razonable
TOPE_DEL_ENUNCIADO = 1500
#: el fin de una prueba: □ ∎, las cajas con que otras fuentes la dibujan (◻ ■ ▪ ▢ ⊓⊔) y las
#: siglas: QED, l.q.q.d., c.q.d., c.q.f.d., w.z.b.w.
_FIN = re.compile(r"□|∎|◻|■|▪|▢|⊓⊔|\b(?:QED|LQQD|CQD|CQFD|WZBW)\b|"
                  r"\b(?:q\.\s?e|l\.\s?q\.\s?q|c\.\s?q(?:\.\s?f)?)\.\s?d\.|"
                  r"\bw\.\s?z\.\s?b\.\s?w\.", re.I)

_LATEX_ENTORNOS = (r"theorem|lemma|proposition|corollary|claim|example|remark|fact|"
                   r"observation|thm|lem|prop|cor|teorema|lema|proposicion|corolario")
_LATEX_ETIQUETA = re.compile(r"\\label\{([^}]*)\}")
#: `\newtheorem{thmmain}{Main Theorem}`, `\newtheorem{lem}[thm]{Lemma}`: los entornos
#: propios del documento, con su nombre visible (29-11-2026)
_NEWTHEOREM = re.compile(r"\\newtheorem\*?\{([^}]+)\}(?:\[[^\]]*\])?\{([^}]+)\}")
_ES_ENUNCIADO = re.compile(r"\b(?:%s|%s)\b" % (_TIPOS_EN, _TIPOS_ES), re.I)
#: la palabra con la que empieza una prueba, en la definición de un entorno o de una orden
#: del documento. Con mayúscula, y las breves con su punto: `\operatorname{dim}` no es «Dim.»
_DICE_PRUEBA = re.compile(r"(?<![^\W\d_])%s(?:(?i:%s)(?![^\W\d_])|(?i:%s)\.)" % (
    _MAYUSCULA, _PRUEBA_ENTERA, _PRUEBA_BREVE))
_NEWENVIRONMENT = re.compile(r"\\(?:re)?newenvironment\*?\s*\{([^}]+)\}(?:\s*\[[^\]]*\])*\s*(?=\{)")
_NEWCOMMAND = re.compile(r"\\(?:(?:re|provide)?newcommand|providecommand)\*?\s*\{?\s*\\([A-Za-z]+)\s*\}?"
                         r"(?:\s*\[[^\]]*\])*\s*(?=\{)|\\def\s*\\([A-Za-z]+)\s*(?=\{)")
#: con lo que un fuente LaTeX cierra una prueba que no va en un entorno
_LATEX_FIN = r"\\qed(?![A-Za-z])|\\Box(?![A-Za-z])|\\(?:black)?square(?![A-Za-z])|\\rule\s*\{[^}]*\}\s*\{[^}]*\}"
#: «\noindent\textbf{Demostración.}», «{\it Prueba.}», «\textit{Proof}.»: escrita a mano
_LATEX_A_MANO = re.compile(
    r"(?m)^[ \t]*(?:\\(?:noindent|medskip|bigskip|smallskip|par|vspace\*?\{[^}]*\})\s*)*"
    r"(?:\\(?:textbf|textit|textsc|textsl|emph|underline)\s*\{|\{\s*\\(?:bf|it|em|sc|sl|bfseries|"
    r"itshape|scshape|slshape)\s*)\s*%s(?i:%s|%s)([^{}\n.:]{0,60})[ \t]*(?:[.:][ \t]*\}|\}[ \t]*[.:])"
    % (_MAYUSCULA, _PRUEBA_ENTERA, _PRUEBA_BREVE))
#: un acento escrito como orden: `\'o`, `\'{\i}`, `\~n`, `\c{c}`
_ACENTO_DE_TEX = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "^": "\u0302", "~": "\u0303",
                  "=": "\u0304", "c": "\u0327", "v": "\u030c", "H": "\u030b", "u": "\u0306", "r": "\u030a"}
_TEX_ACENTO = re.compile(r"\\(?:(['`\"^~=])\s*|([cvHur])(?:\s+|(?=\{)))"
                         r"(?:\{\s*\\?([A-Za-z])\s*\}|\\([ij])(?![A-Za-z])\s?|([A-Za-z]))")

#: cómo se llama aquí cada tipo, por su palabra sin acentos
_TIPO_ES = {"theorem": "teorema", "thm": "teorema", "theoreme": "teorema", "satz": "teorema",
            "lemma": "lema", "lem": "lema", "lemme": "lema", "hilfssatz": "lema",
            "proposition": "proposición", "prop": "proposición", "proposicion": "proposición",
            "proposicao": "proposición", "proposizione": "proposición",
            "corollary": "corolario", "cor": "corolario", "corollaire": "corolario",
            "corolario": "corolario",
            "korollar": "corolario", "folgerung": "corolario", "corollario": "corolario",
            "claim": "afirmación", "affirmation": "afirmación", "behauptung": "afirmación",
            "afirmacion": "afirmación", "afirmacao": "afirmación", "affermazione": "afirmación",
            "example": "ejemplo", "exemple": "ejemplo", "beispiel": "ejemplo",
            "exemplo": "ejemplo", "esempio": "ejemplo",
            "remark": "observación", "observation": "observación", "remarque": "observación",
            "bemerkung": "observación", "observacion": "observación",
            "observacao": "observación", "osservazione": "observación",
            "fact": "hecho", "fait": "hecho", "exercise": "ejercicio"}


def _grupo(tex: str, i: int) -> str:
    """Lo que hay entre la llave de `i` y la que la cierra."""
    nivel = 0
    for k in range(i, min(len(tex), i + 4000)):
        if tex[k] == "{" and tex[k - 1:k] != "\\":
            nivel += 1
        elif tex[k] == "}" and tex[k - 1:k] != "\\":
            nivel -= 1
            if nivel == 0:
                return tex[i + 1:k]
    return ""


#: LO QUE ESTÁ EN EL FUENTE Y NO SE IMPRIME (28-12-2026, un artículo de álgebra de arXiv): los
#: borradores que quedan en `\begin{comment}` o tras `\iffalse`, y lo que va detrás de
#: `\end{document}`. Una prueba traía delante su versión vieja y se leían las dos juntas
_NO_SE_IMPRIME = re.compile(r"\\begin\{comment\}.*?\\end\{comment\}"
                            r"|\\iffalse(?![A-Za-z]).*?\\fi(?![A-Za-z])"
                            r"|(?<=\\end\{document\}).*", re.S)


def _latex_limpio(tex: str) -> str:
    """El fuente sin lo que no se imprime y con cada acento en su letra: `Proposici\\'on` →
    `Proposición`. Es el texto sobre el que se miden los `inicio`."""
    import unicodedata

    def junta(m) -> str:
        letra = m.group(3) or m.group(4) or m.group(5)
        return unicodedata.normalize("NFC", letra + _ACENTO_DE_TEX[m.group(1) or m.group(2)])
    sin_notas = re.sub(r"(?m)(?<!\\)%.*$", "", tex or "")
    return _TEX_ACENTO.sub(junta, _NO_SE_IMPRIME.sub("", sin_notas))


def _pruebas_latex(tex: str, patron) -> list:
    """[(inicio, nombre entre corchetes, cuerpo)] de las pruebas de un fuente LaTeX: las de
    `proof` y las de los entornos que el documento declara con ese sentido, las que abre una
    orden suya (`\\newcommand{\\dem}{…Demostración…}`) y las escritas a mano
    (`\\textbf{Proof.}`). Hasta el 28-12-2026 solo las de `proof`."""
    entornos = {"proof"} | {n.strip() for n, t in _NEWTHEOREM.findall(tex) if _DICE_PRUEBA.search(t)}
    entornos |= {m.group(1).strip() for m in _NEWENVIRONMENT.finditer(tex)
                 if _DICE_PRUEBA.search(_grupo(tex, m.end()))}
    out = [(m.start(), m.group(2) or "", m.group(3), m.end()) for m in re.finditer(
        r"\\begin\{(%s)\*?\}(?:\[([^\]]*)\])?(.*?)\\end\{\1\*?\}" % "|".join(
            re.escape(n) for n in entornos), tex, re.S)]
    abren, cierran = [], [_LATEX_FIN]
    for m in _NEWCOMMAND.finditer(tex):
        nombre, cuerpo = m.group(1) or m.group(2), _grupo(tex, m.end())
        if len(cuerpo) < 200 and _DICE_PRUEBA.search(cuerpo):
            abren.append(nombre)
        elif len(cuerpo) < 200 and re.search(_LATEX_FIN, cuerpo) and re.search(
                r"\\hf|\\qed|\\null|\\rule|\\quad", cuerpo):
            cierran.append(r"\\%s(?![A-Za-z])" % nombre)
    principio = max(tex.find("\\begin{document}"), 0)
    sueltas = [(m.start(), m.end(), m.group(1).strip()) for m in _LATEX_A_MANO.finditer(tex, principio)]
    if abren:
        sueltas += [(m.start(), m.end(), "") for m in re.compile(
            r"\\(?:%s)(?![A-Za-z])" % "|".join(abren)).finditer(tex, principio)]
    fin = re.compile("|".join(cierran))
    corte = re.compile(r"\\(?:chapter|section|subsection|end\{document)|\\begin\{thebib")
    for k, (ini, desde, nombre) in enumerate(sorted(sueltas)):
        if any(a <= ini < d for a, _n, _c, d in out):
            continue                        # dentro de una que ya se tiene
        topes = [m.start() for m in (fin.search(tex, desde), corte.search(tex, desde),
                                     patron.search(tex, desde)) if m]
        topes += [s[0] for s in sorted(sueltas)[k + 1:k + 2]]
        hasta = min(topes) if topes else len(tex)
        out.append((ini, nombre, tex[desde:hasta], hasta))
    return [(a, n, c) for a, n, c, _d in sorted(out)]


def _latex_a_texto(tex: str) -> str:
    """Un fuente LaTeX sin entornos de teorema («{\\bf Teorema 1.} …»), como texto: sin las
    órdenes de formato y con el fin de la prueba escrito «□»."""
    k = tex.find("\\begin{document}")
    t = tex[k + len("\\begin{document}"):] if k >= 0 else tex
    t = re.sub(r"\$?\s*(?:%s)\s*\$?" % _LATEX_FIN, " □", t)
    t = re.sub(r"\\(?:noindent|medskip|bigskip|smallskip|par)(?![A-Za-z])[ \t]*", "", t)
    t = re.sub(r"\{\s*\\(?:bf|it|em|sc|sl|bfseries|itshape|scshape|slshape)(?![A-Za-z])\s*([^{}]*)\}",
               r"\1", t)
    return re.sub(r"\\(?:textbf|textit|textsc|textsl|emph|underline)\s*\{([^{}]*)\}", r"\1", t)


def _patron_latex(tex: str) -> tuple:
    """(regex de los enunciados, {entorno: nombre visible}) con los entornos de siempre y
    los que el documento declara con `\\newtheorem` y se llaman teorema, lema…"""
    propios = {n.strip(): t.strip() for n, t in _NEWTHEOREM.findall(tex or "")
               if _ES_ENUNCIADO.search(t)}
    entornos = _LATEX_ENTORNOS + "".join("|" + re.escape(n) for n in propios)
    return (re.compile(r"\\begin\{(%s)\*?\}(?:\[([^\]]*)\])?(.*?)\\end\{\1\*?\}" % entornos,
                       re.S | re.I), propios)


#: el de siempre, para quien lo importe
_LATEX_ENUNCIADO = _patron_latex("")[0]


@dataclass
class PruebaDelDocumento:
    numero: int
    tipo: str
    nombre: str
    enunciado: str
    prueba: str
    #: dónde empieza el enunciado en el texto (para ordenar y citar)
    inicio: int = 0
    #: su `\label{…}` en LaTeX: así se encuentra un `\ref{…}` de otra prueba (29-11-2026)
    etiqueta: str = ""

    @property
    def titulo(self) -> str:
        return ("%s %s" % (self.tipo.capitalize(), self.nombre)).strip()

    def a_dict(self) -> dict:
        d = asdict(self)
        d["titulo"] = self.titulo
        return d


def _limpio(s: str) -> str:
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", s or "")).strip()


def _tipo(t: str) -> str:
    from nucleo.texto import normalizar
    t = (t or "").lower()
    # `normalizar` deja la ç y la ñ como letras: la ç de «proposição» se quita aquí
    return _TIPO_ES.get(normalizar(t).replace("ç", "c"), t)


def _clave(nombre: str) -> str:
    """«Theorem A», «theorem a», «Teorema A» → «a»; «Corollary 1.1» → «1.1»."""
    partes = (nombre or "").strip().split()
    return partes[-1].lower().rstrip(".") if partes else ""


def sin_cabeceras(texto: str) -> str:
    """El texto de un PDF sin lo que se repite en cada página: la cabecera
    («ON THE TITLE OF THE PAPER 7», con o sin número) y las
    líneas que son solo un número de página. Se colaban dentro del enunciado
    del Teorema A (20-11-2026). Una línea se quita si, sin sus cifras, aparece
    tres veces o más, tiene al menos 12 letras y casi todas en mayúscula."""
    lineas = (texto or "").split("\n")

    def _clave(l: str) -> str:
        return re.sub(r"[\d\s]+", " ", l).strip()

    cuenta: dict = {}
    for l in lineas:
        k = _clave(l)
        if k:
            cuenta[k] = cuenta.get(k, 0) + 1

    def _cabecera(l: str) -> bool:
        k = _clave(l)
        letras = [c for c in k if c.isalpha()]
        return (cuenta.get(k, 0) >= 3 and len(letras) >= 12
                and sum(c.isupper() for c in letras) >= 0.8 * len(letras))
    return "\n".join(l for l in lineas
                     if not re.fullmatch(r"\s*\d{1,4}\s*", l) and not _cabecera(l))


#: cuántas líneas de arriba y de abajo de cada página pueden ser cabecera o pie
_ZONA = 2


def sin_cabeceras_de_paginas(paginas: list) -> list:
    """Las páginas de un PDF sin su cabecera ni su pie: las líneas de arriba o de abajo
    de la página que, sin sus cifras, se repiten arriba o abajo en al menos 3 páginas y en
    al menos un tercio de ellas, y las que son solo un número de página.

    POR QUÉ (29-11-2026, el barrido de generalidad): `sin_cabeceras` solo reconoce
    cabeceras casi enteras en MAYÚSCULAS (las del paper modelo). En otras revistas son
    de caja mixta y alternan autor y título («J. Smith», «On finite groups», «J. Algebra
    312 (2007) 45–67»). Mirarlas por página es lo seguro: una frase del texto que se
    repite en medio de una página no se toca."""
    paginas = [p or "" for p in paginas]

    def _clave(l: str) -> str:
        return re.sub(r"[\d\s]+", " ", l).strip().lower()

    def _zona(lineas: list) -> set:
        llenas = [k for k, l in enumerate(lineas) if l.strip()]
        return set(llenas[:_ZONA] + llenas[-_ZONA:])

    def _estructura(l: str) -> bool:
        # NUNCA LO QUE ORGANIZA LA PRUEBA (la revisión adversarial, 29-11-2026): un «□»,
        # un «Proof.», un encabezado o una línea con menos de 4 letras («(3.4)») pueden caer
        # arriba o abajo de varias páginas sin ser cabecera; sin el □ la prueba se alargaba
        letras = sum(c.isalpha() for c in l)
        return (letras < 4 or bool(_FIN.search(l)) or bool(_PRUEBA.match(l))
                or bool(_ENCABEZADO.match(l)) or bool(_CORTE.match(l)))

    cuenta: dict = {}
    for p in paginas:
        lineas = p.split("\n")
        for k in {_clave(lineas[i]) for i in _zona(lineas) if not _estructura(lineas[i])}:
            if k:
                cuenta[k] = cuenta.get(k, 0) + 1
    umbral = max(3, -(-len(paginas) // 3))
    repetidas = {k for k, n in cuenta.items() if n >= umbral}
    out = []
    for p in paginas:
        lineas = p.split("\n")
        zona = _zona(lineas)
        out.append("\n".join(
            l for i, l in enumerate(lineas)
            if not (i in zona and (_clave(l) in repetidas
                                   or re.fullmatch(r"\s*\d{1,4}\s*", l)))))
    return out


def _encabezados(texto: str) -> list:
    """[(inicio, palabra de tipo, número o título, fuerte)] de los encabezados, en orden.

    FUERTE = con «.» o «:» detrás del número (o de su título). Uno que acaba en el fin de
    la línea solo cuenta si la línea siguiente empieza como empieza un enunciado (una
    mayúscula, una fórmula): «…se prueba en\\nTheorem 5.2\\nque es…» es una mención partida
    por el PDF, no un encabezado (la revisión adversarial, 29-11-2026)."""
    def fuerte(m) -> bool:
        return texto[m.end() - 1:m.end()] in (".", ":", "–", "—")

    def empieza_enunciado(m) -> bool:
        siguiente = next((l.strip() for l in texto[m.end():].split("\n")[1:4] if l.strip()), "")
        return bool(siguiente) and (siguiente[0].isupper() or siguiente[0] in "($\\∀∃")

    out = []
    for m in _ENCABEZADO.finditer(texto):
        if fuerte(m) or empieza_enunciado(m):
            out.append((m.start(), m.group(1), m.group(2), fuerte(m)))
    for m in _ENCABEZADO_NUMERO_PRIMERO.finditer(texto):
        if fuerte(m) or empieza_enunciado(m):
            out.append((m.start(), m.group(2), m.group(1), fuerte(m)))
    for m in _ENCABEZADO_SIN_NUMERO.finditer(texto):
        out.append((m.start(), m.group(1), " ".join(m.group(2).split()).strip("()[] "), True))
    return sorted(out)


def _principios(texto: str) -> list:
    """Dónde empieza cada prueba. La palabra sola en su línea vale si lo de detrás empieza
    como empieza una frase: «…como en la\nPrueba\nanterior» no es una prueba."""
    out = []
    for m in _PRUEBA.finditer(texto):
        if texto[m.end() - 1:m.end()] not in (".", ":", "–", "—"):
            sig = next((l.strip() for l in texto[m.end():].split("\n")[1:4] if l.strip()), "")
            if not sig or not (sig[0].isupper() or sig[0] in "($\\∀∃¿¡"):
                continue
        out.append(m)
    return out


def de_texto(texto: str) -> list:
    """Los pares (enunciado, prueba) del texto de un PDF."""
    texto = texto_limpio(texto)
    encabezados = _encabezados(texto)
    pruebas = _principios(texto)
    # una definición, una notación o una conjetura no traen prueba, pero marcan dónde
    # acaba el enunciado de delante
    solo_cortan = [m.start() for m in _CORTE.finditer(texto)]
    cortes = sorted([e[0] for e in encabezados] + [m.start() for m in pruebas]
                    + solo_cortan + [len(texto)])

    def _hasta(desde: int) -> int:
        return next((c for c in cortes if c > desde), len(texto))

    # el mismo nombre otra vez es una mención («…and proves\nTheorem B. The remaining…»),
    # no un enunciado nuevo. De los que tienen el mismo nombre se queda el primero
    # FUERTE; si no hay ninguno, el primero (29-11-2026)
    elegidos = {}
    for e in encabezados:
        clave = (_clave(e[1] + " " + e[2]), _tipo(e[1]))
        if not re.fullmatch(_NUM, e[2]):
            clave = (e[0], _tipo(e[1]))     # sin número: cada uno es otro, aunque se llamen igual
        if clave not in elegidos or (e[3] and not elegidos[clave][3]):
            elegidos[clave] = e
    out, por_clave = [], {}
    for clave, (inicio, _palabra, numero, _f) in sorted(elegidos.items(), key=lambda x: x[1][0]):
        enunciado = _limpio(texto[inicio:_hasta(inicio)])
        if len(enunciado) > TOPE_DEL_ENUNCIADO:
            enunciado = enunciado[:TOPE_DEL_ENUNCIADO].rsplit(" ", 1)[0] + " …"
        p = PruebaDelDocumento(numero=0, tipo=clave[1], nombre=numero,
                               enunciado=enunciado, prueba="", inicio=inicio)
        out.append(p)
        por_clave[clave] = p
    for m in pruebas:
        fin_m = _FIN.search(texto, m.end())
        siguiente = _hasta(m.start())
        # el □ puede caer detrás de una línea que solo PARECE un encabezado (de ahí el
        # margen), pero no detrás de la prueba siguiente: ese □ es suyo. Sin esto, una
        # prueba que perdió su □ al extraer el PDF se tragaba el enunciado y la prueba
        # de detrás (21-11-2026, code-review)
        otra = next((q.start() for q in pruebas if q.start() > m.start()), len(texto))
        limite = min(max(siguiente, m.end() + 20000), otra)
        fin = fin_m.end() if fin_m and fin_m.start() < limite else siguiente
        cuerpo = _limpio(texto[m.start():fin])
        destino = None
        if m.group(1):
            # «Proof of Theorem A»: el enunciado con ese nombre, esté donde esté (sin el
            # «(a)» de «Proof of Lemma 3.2 (a)», que no es parte del nombre)
            nombre = re.sub(r"\s*\([^)]*\)\s*$", "", m.group(1).strip())
            tipo = _tipo(nombre.split()[0]) if nombre.split() else ""
            conocido = bool(_ES_ENUNCIADO.fullmatch(nombre.split()[0])) if nombre.split() else False
            destino = por_clave.get((_clave(nombre), tipo))
            if destino is None and conocido and len(nombre.split()) == 1:
                # «Demostración del teorema.», sin número: la del último de ese tipo que no
                # tenga aún la suya
                destino = next((p for p in sorted(out, key=lambda p: -p.inicio)
                                if p.inicio < m.start() and p.tipo == tipo and not p.prueba), None)
            if destino is None:
                destino = PruebaDelDocumento(
                    numero=0, tipo=tipo if conocido else "",
                    nombre=nombre.split()[-1] if conocido else nombre,
                    enunciado="", prueba="", inicio=m.start())
                out.append(destino)
        else:
            previos = [p for p in out if p.inicio < m.start()]
            destino = max(previos, key=lambda p: p.inicio) if previos else None
            if destino is None or destino.prueba:
                destino = PruebaDelDocumento(numero=0, tipo="", nombre="", enunciado="",
                                             prueba="", inicio=m.start())
                out.append(destino)
        destino.prueba = cuerpo if not destino.prueba else destino.prueba + "\n\n" + cuerpo
    out.sort(key=lambda p: p.inicio)
    for k, p in enumerate(out, 1):
        p.numero = k
    return out


def de_latex(tex: str) -> list:
    """Los pares (enunciado, prueba) de un fuente LaTeX."""
    tex = _latex_limpio(tex)
    out, por_clave = [], {}
    patron, propios = _patron_latex(tex)
    if not patron.search(tex) and "\\begin{proof}" not in tex:
        return de_texto(_latex_a_texto(tex))
    for k, m in enumerate(patron.finditer(tex)):
        cuerpo = m.group(3)
        etiqueta = _LATEX_ETIQUETA.search(cuerpo)
        nombre = (m.group(2) or (etiqueta.group(1) if etiqueta else "") or str(k + 1)).strip()
        # un entorno propio (`\newtheorem{thmmain}{Main Theorem}`) se llama por su nombre
        # visible: la palabra de tipo que lleva («Theorem» → teorema)
        visible = propios.get(m.group(1))
        tipo = (_tipo(_ES_ENUNCIADO.search(visible).group(0)) if visible
                else _tipo(m.group(1)))
        p = PruebaDelDocumento(numero=0, tipo=tipo, nombre=nombre,
                               enunciado=_limpio(_LATEX_ETIQUETA.sub("", cuerpo)), prueba="",
                               inicio=m.start(),
                               etiqueta=etiqueta.group(1).strip() if etiqueta else "")
        out.append(p)
        por_clave[_clave(nombre)] = p
        if etiqueta:
            por_clave[etiqueta.group(1).lower()] = p
    for inicio, nombre, cuerpo in _pruebas_latex(tex, patron):
        cuerpo = _limpio(cuerpo)
        destino = None
        if nombre:
            ref = re.search(r"\\ref\{([^}]*)\}", nombre)
            destino = por_clave.get(ref.group(1).lower() if ref else _clave(nombre))
        if destino is None:
            # sin nombre, la del enunciado de JUSTO delante, si aún no tiene; no la del
            # último sin prueba, por lejos que esté (un «Main theorem» de la intro se
            # quedaba con la prueba de una observación del §5; code-review, 21-11-2026)
            previos = [p for p in out if p.inicio < inicio]
            previo = max(previos, key=lambda p: p.inicio) if previos else None
            destino = previo if previo is not None and not previo.prueba else None
        if destino is None:
            destino = PruebaDelDocumento(numero=0, tipo="", nombre=nombre,
                                         enunciado="", prueba="", inicio=inicio)
            out.append(destino)
        destino.prueba = cuerpo
    out.sort(key=lambda p: p.inicio)
    for k, p in enumerate(out, 1):
        p.numero = k
    return out


#: lo que se escribe en un fuente de LaTeX y no en un texto corriente
_DE_LATEX = ("\\begin{", "\\end{", "\\frac", "\\forall", "\\exists", "\\mathbb", "\\mathcal",
             "\\sum", "\\prod", "\\int")


def es_latex(nombre: str, texto: str) -> bool:
    """¿Es LaTeX? Por su extensión o, si no es un PDF, por lo que lleva escrito. Una sola
    respuesta para el chat y el Verificador (28-12-2026): de ella dependen las piezas que
    salen, y por ellas se encuentra lo que ya se revisó."""
    n = (nombre or "").lower()
    return n.endswith((".tex", ".latex")) or (
        not n.endswith(".pdf") and any(m in (texto or "") for m in _DE_LATEX))


def extraer(texto: str, es_latex: bool = False) -> list:
    return de_latex(texto) if es_latex else de_texto(texto)


def texto_limpio(texto: str, es_latex: bool = False) -> str:
    """El texto sobre el que `extraer` mide los `inicio` de sus piezas (en un PDF, sin las
    cabeceras en mayúsculas; en LaTeX, sin comentarios). El contexto de una pieza se corta
    de ESTE (la revisión adversarial, 29-11-2026: con el original, lo de justo delante se
    desplazaba tanto como se hubiera limpiado)."""
    if es_latex:
        limpio = _latex_limpio(texto)
        if _patron_latex(limpio)[0].search(limpio) or "\\begin{proof}" in limpio:
            return limpio
        texto = _latex_a_texto(limpio)      # sin entornos: se lee como texto (`de_latex`)
    from nucleo.leer_pdf import letras_enteras
    return sin_cabeceras(letras_enteras(texto or ""))


def texto_de_pdf(datos: bytes) -> str:
    """El de `nucleo/leer_pdf.py`, el único lector de PDF desde el 28-12-2026."""
    from nucleo.leer_pdf import texto_de_pdf as _leer
    return _leer(datos)


#: una mención a un resultado numerado del texto: «Theorem A», «Lemma 3.3», «Prop. 4.1»,
#: «Corollary 6.4», «Teorema 2», «Lema 2.1»
_MENCION = re.compile(
    r"\b((?i:%s|%s|Thm|Prop|Cor|Lem)\.?)[\s~]+(%s)\b(?![.]\d)" % (_TIPOS_EN, _TIPOS_ES, _NUM))
_ABREVIADO = {"thm": "theorem", "prop": "proposition", "cor": "corollary", "lem": "lemma"}
#: «Theorems 1, 2 and 3», «por los Teoremas 1 y 2» (28-12-2026: hasta entonces, ninguno)
_PLURAL = {"theorems": "theorem", "lemmas": "lemma", "lemmata": "lemma", "propositions": "proposition",
           "corollaries": "corollary", "claims": "claim", "teoremas": "teorema", "lemas": "lema",
           "proposiciones": "proposicion", "corolarios": "corolario", "théorèmes": "theoreme",
           "lemmes": "lemme", "corollaires": "corollaire", "sätze": "satz", "sätzen": "satz",
           "proposições": "proposicao", "corolários": "corolario"}
_MENCION_EN_PLURAL = re.compile(
    r"\b((?i:%s))[\s~]+((?:%s)\b(?:(?:\s*,\s*|\s+)(?:(?:and|y|et|und|e|to|a|bis|à)\s+)?(?:%s)\b)+)"
    % ("|".join(_PLURAL), _NUM, _NUM))
#: una referencia de LaTeX a una etiqueta: `\ref{lem:cota}`, `\cref{…}`, `\autoref{…}`
_REF = re.compile(r"\\(?:c|C|auto|eq)?ref\{([^}]+)\}")
#: una cita EXTERNA: dentro de corchetes («[AB, Prop. 10.6]») o «of / in / from / de» y un
#: corchete detrás («Theorem 1.2 of [CD]»): es de otro texto, aunque el documento tenga
#: una pieza con el mismo nombre (la revisión adversarial, 29-11-2026)
_DE_OTRO_TEXTO = re.compile(r"^\s*(?:of|in|from|de|en|del)\s*\[", re.I)
#: como mucho, enunciados citados por prueba y caracteres de cada uno (un enunciado cortado
#: haría que el modelo completara lo que falta a su gusto: el tope es alto y se avisa)
CITADOS_MAXIMO, CITADO_LARGO = 6, 3000


def _dentro_de_corchetes(texto: str, inicio: int) -> bool:
    antes = texto[max(0, inicio - 60):inicio]
    return antes.rfind("[") > antes.rfind("]")


def nombre_propio(p: dict) -> str:
    """«Lagrange», en «Theorem 5 (Lagrange).» o en `\\begin{theorem}[Lagrange]`; "" si no tiene."""
    for patron in (_ENCABEZADO, _ENCABEZADO_NUMERO_PRIMERO):
        m = patron.match(p.get("enunciado") or "")
        titulo = m and re.search(r"[(\[](.+)[)\]]", m.group(0), re.S)
        if titulo:
            return " ".join(titulo.group(1).split())
    nombre = (p.get("nombre") or "").strip()
    return "" if re.fullmatch(_NUM, nombre) else nombre


def con_su_titulo(p: dict) -> str:
    """El enunciado con su encabezado: el de un texto ya lo lleva; el de LaTeX, no."""
    e = (p.get("enunciado") or "").strip()
    lo_lleva = any(x.match(e) for x in (_ENCABEZADO, _ENCABEZADO_NUMERO_PRIMERO, _ENCABEZADO_SIN_NUMERO))
    return e if lo_lleva or not p.get("titulo") else "%s. %s" % (p["titulo"], e)


def texto_para_revisar(p: dict) -> str:
    """Lo que se revisa de una pieza: su enunciado y su prueba."""
    return ("%s\n\nDemostración:\n%s" % (p["enunciado"], p["prueba"])).strip()


def clave_de_revision(fichero: str, p: dict) -> tuple:
    """(nombre, texto) con los que se guarda la revisión de una pieza y se vuelve a encontrar
    (`texto.revisiones_grabadas`), desde el Verificador y desde el chat."""
    return "%s · %s" % (fichero, p["titulo"]), texto_para_revisar(p)


def mencionadas(prueba: str, piezas: list, propia: dict = None) -> list:
    """Las piezas del documento que ese texto nombra, en el orden en que salen: por su
    número («Teorema 3», «Lemmas 1 and 2») o por su etiqueta de LaTeX."""
    if not prueba or not piezas:
        return []
    por_clave, por_etiqueta = {}, {}
    for p in piezas:
        p = p if isinstance(p, dict) else p.a_dict()
        if not (p.get("enunciado") or "").strip():
            continue
        if p.get("nombre"):
            por_clave.setdefault((_tipo(p.get("tipo") or ""), _clave(p["nombre"])), p)
        if p.get("etiqueta"):
            por_etiqueta.setdefault(p["etiqueta"].strip().lower(), p)
    propio = None
    if propia:
        propia = propia if isinstance(propia, dict) else propia.a_dict()
        propio = (_tipo(propia.get("tipo") or ""), _clave(propia.get("nombre") or ""))
    menciones = []
    for m in _MENCION.finditer(prueba):
        if _dentro_de_corchetes(prueba, m.start()) or _DE_OTRO_TEXTO.match(prueba[m.end():]):
            continue                        # «[AB, Prop. 10.6]», «Theorem 1.2 of [CD]»
        palabra = m.group(1).rstrip(".").lower()
        tipo = _tipo(_ABREVIADO.get(palabra, palabra))
        clave = (tipo, _clave(m.group(2)))
        if clave != propio and clave in por_clave:
            menciones.append((m.start(), clave, por_clave[clave]))
    for m in _MENCION_EN_PLURAL.finditer(prueba):
        if _dentro_de_corchetes(prueba, m.start()) or _DE_OTRO_TEXTO.match(prueba[m.end():]):
            continue
        for n in re.finditer(r"(?:%s)\b" % _NUM, m.group(2)):
            clave = (_tipo(_PLURAL[m.group(1).lower()]), _clave(n.group(0)))
            if clave != propio and clave in por_clave:
                menciones.append((m.start(2) + n.start(), clave, por_clave[clave]))
    for m in _REF.finditer(prueba):
        p = por_etiqueta.get(m.group(1).strip().lower())
        if p is not None and p is not propia and (propia is None or
                                                  p.get("inicio") != propia.get("inicio")):
            menciones.append((m.start(), ("etiqueta", m.group(1).strip().lower()), p))
    out, vistos = [], set()
    for _ini, _clave_m, p in sorted(menciones, key=lambda x: x[0]):
        if id(p) not in vistos:
            vistos.add(id(p))
            out.append(p)
    return out


def enunciados_citados(prueba: str, piezas: list, propia: dict = None) -> list:
    """[(título, enunciado)] de los resultados DEL MISMO DOCUMENTO que la prueba menciona
    por su nombre («by Theorem A», «Lemma 3.3 gives…»), sacados de sus piezas.

    POR QUÉ (29-11-2026): el hueco de cita del paper modelo (su Cor. 6.5 usa del Teorema A
    algo que el Teorema A no dice) solo se ve si la cita se formaliza como LA DICE EL
    DOCUMENTO. Con Haiku se formalizaba como la necesitaba la prueba y el hueco no salía.
    Es la clase general «una prueba cita un resultado del propio documento»: el enunciado
    está en el documento, y la formalización lo recibe para escribir la cita tal cual."""
    out = []
    for p in mencionadas(prueba, piezas, propia)[:CITADOS_MAXIMO]:
        enunciado = " ".join(p["enunciado"].split())
        if len(enunciado) > CITADO_LARGO:
            enunciado = (enunciado[:CITADO_LARGO].rsplit(" ", 1)[0]
                         + " … [el enunciado sigue: no se copió entero]")
        out.append((p.get("titulo") or ("%s %s" % ((p.get("tipo") or "").capitalize(),
                                                   p.get("nombre") or "")).strip(),
                    enunciado))
    return out
