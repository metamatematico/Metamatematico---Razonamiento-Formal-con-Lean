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

_TIPOS_EN = (r"Theorem|Lemma|Proposition|Corollary|Claim|Example|Remark|Fact|Observation|"
             r"Exercise|Th[ée]or[èe]me|Lemme|Corollaire|Satz|Korollar")
_TIPOS_ES = (r"Teorema|Lema|Proposici[oó]n|Corolario|Afirmaci[oó]n|Ejemplo|Observaci[oó]n|"
             r"Ejercicio")
#: lo que solo CORTA un enunciado (no trae prueba que revisar): una definición o una
#: conjetura detrás de un teorema marca dónde acaba este (29-11-2026)
_SOLO_CORTAN = (r"Definition|Notation|Convention|Conjecture|Question|Problem|Assumption|"
                r"Setting|Definici[oó]n|Notaci[oó]n|Convenci[oó]n|Conjetura|Pregunta|Problema")
#: el número: «A», «2.1», «A.1» (apéndices)
_NUM = r"[A-Z](?:\.\d+)*|\d+(?:\.\d+)*"
#: lo que va detrás del número: un título entre paréntesis o corchetes («Theorem 3.2
#: (Hölder).», «Lemma 4 [Smith]:»), y un punto o dos puntos, o el fin de la línea
_TRAS = r"(?:[ \t]*[(\[][^)\]\n]{1,80}[)\]])?(?:[ \t]*[.:](?=\s)|[ \t]*(?=\n))"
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
_CORTE = re.compile(r"(?m)^[ \t]*(?i:%s)(?:[ \t]+(?:%s))?%s" % (_SOLO_CORTAN, _NUM, _TRAS))
#: «Proof of Corollary 1.1.»: el nombre entero, con su número y sus puntos; también
#: «Proof of Lemma 3.2 (a).», «PROOF.», «Proof:», «Proof sketch.» y «Proof (⇒).»
_PRUEBA = re.compile(
    r"(?m)^[ \t]*(?i:Proof|Demostraci[oó]n|Prueba)(?:[ \t]+(?i:sketch))?"
    r"(?:[ \t]*\([^)\n]{1,20}\))?(?:[ \t]+(?i:of|de(?:l| la)?)[ \t]+"
    r"((?i:%s|%s)[ \t]+(?:%s)(?:[ \t]*\([^)\n]{1,40}\))?|[^.:\n]{1,60}))?[ \t]*[.:]"
    % (_TIPOS_EN, _TIPOS_ES, _NUM))
#: el texto de un PDF no dice dónde acaba un enunciado (va en cursiva, que el
#: texto plano pierde): se corta en un tope razonable
TOPE_DEL_ENUNCIADO = 1500
#: el fin de una prueba: □ ∎ y las cajas con que otras fuentes la dibujan (◻ ■ ▪ ▢ ⊓⊔)
_FIN = re.compile(r"□|∎|◻|■|▪|▢|⊓⊔|\bQED\b|\bq\.\s?e\.\s?d\.", re.I)

_LATEX_ENTORNOS = (r"theorem|lemma|proposition|corollary|claim|example|remark|fact|"
                   r"observation|thm|lem|prop|cor|teorema|lema|proposicion|corolario")
_LATEX_PRUEBA = re.compile(r"\\begin\{proof\}(?:\[([^\]]*)\])?(.*?)\\end\{proof\}", re.S)
_LATEX_ETIQUETA = re.compile(r"\\label\{([^}]*)\}")
#: `\newtheorem{thmmain}{Main Theorem}`, `\newtheorem{lem}[thm]{Lemma}`: los entornos
#: propios del documento, con su nombre visible (29-11-2026)
_NEWTHEOREM = re.compile(r"\\newtheorem\*?\{([^}]+)\}(?:\[[^\]]*\])?\{([^}]+)\}")
_ES_ENUNCIADO = re.compile(r"\b(?:%s|%s)\b" % (_TIPOS_EN, _TIPOS_ES), re.I)

_TIPO_ES = {"theorem": "teorema", "thm": "teorema", "lemma": "lema", "lem": "lema",
            "proposition": "proposición", "prop": "proposición", "corollary": "corolario",
            "cor": "corolario", "claim": "afirmación", "example": "ejemplo",
            "remark": "observación", "fact": "hecho", "observation": "observación",
            "exercise": "ejercicio", "théorème": "teorema", "theoreme": "teorema",
            "théoreme": "teorema", "lemme": "lema", "corollaire": "corolario",
            "satz": "teorema", "korollar": "corolario"}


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
    t = t.lower()
    return _TIPO_ES.get(t, t.replace("proposicion", "proposición"))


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
    """[(inicio, palabra de tipo, número, fuerte)] de los encabezados del texto, en orden.

    FUERTE = con «.» o «:» detrás del número (o de su título). Uno que acaba en el fin de
    la línea solo cuenta si la línea siguiente empieza como empieza un enunciado (una
    mayúscula, una fórmula): «…se prueba en\\nTheorem 5.2\\nque es…» es una mención partida
    por el PDF, no un encabezado (la revisión adversarial, 29-11-2026)."""
    def fuerte(m) -> bool:
        return texto[m.end() - 1:m.end()] in (".", ":")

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
    return sorted(out)


def de_texto(texto: str) -> list:
    """Los pares (enunciado, prueba) del texto de un PDF."""
    texto = sin_cabeceras(texto or "")
    encabezados = _encabezados(texto)
    pruebas = list(_PRUEBA.finditer(texto))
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
            destino = por_clave.get((_clave(nombre), tipo))
            if destino is None:
                destino = PruebaDelDocumento(numero=0, tipo=tipo, nombre=nombre.split()[-1],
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
    tex = re.sub(r"(?m)(?<!\\)%.*$", "", tex or "")
    out, por_clave = [], {}
    patron, propios = _patron_latex(tex)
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
    for m in _LATEX_PRUEBA.finditer(tex):
        cuerpo = _limpio(m.group(2))
        destino = None
        if m.group(1):
            ref = re.search(r"\\ref\{([^}]*)\}", m.group(1))
            destino = por_clave.get(ref.group(1).lower() if ref else _clave(m.group(1)))
        if destino is None:
            # sin nombre, la del enunciado de JUSTO delante, si aún no tiene; no la del
            # último sin prueba, por lejos que esté (un «Main theorem» de la intro se
            # quedaba con la prueba de una observación del §5; code-review, 21-11-2026)
            previos = [p for p in out if p.inicio < m.start()]
            previo = max(previos, key=lambda p: p.inicio) if previos else None
            destino = previo if previo is not None and not previo.prueba else None
        if destino is None:
            destino = PruebaDelDocumento(numero=0, tipo="", nombre=m.group(1) or "",
                                         enunciado="", prueba="", inicio=m.start())
            out.append(destino)
        destino.prueba = cuerpo
    out.sort(key=lambda p: p.inicio)
    for k, p in enumerate(out, 1):
        p.numero = k
    return out


def extraer(texto: str, es_latex: bool = False) -> list:
    return de_latex(texto) if es_latex else de_texto(texto)


def texto_limpio(texto: str, es_latex: bool = False) -> str:
    """El texto sobre el que `extraer` mide los `inicio` de sus piezas (en un PDF, sin las
    cabeceras en mayúsculas; en LaTeX, sin comentarios). El contexto de una pieza se corta
    de ESTE (la revisión adversarial, 29-11-2026: con el original, lo de justo delante se
    desplazaba tanto como se hubiera limpiado)."""
    if es_latex:
        return re.sub(r"(?m)(?<!\\)%.*$", "", texto or "")
    return sin_cabeceras(texto or "")


def texto_de_pdf(datos: bytes) -> str:
    import fitz
    with fitz.open(stream=datos, filetype="pdf") as d:
        return "\n".join(sin_cabeceras_de_paginas([p.get_text() for p in d]))


#: una mención a un resultado numerado del texto: «Theorem A», «Lemma 3.3», «Prop. 4.1»,
#: «Corollary 6.4», «Teorema 2», «Lema 2.1»
_MENCION = re.compile(
    r"\b((?i:%s|%s|Thm|Prop|Cor|Lem)\.?)[\s~]+(%s)\b(?![.]\d)" % (_TIPOS_EN, _TIPOS_ES, _NUM))
_ABREVIADO = {"thm": "theorem", "prop": "proposition", "cor": "corollary", "lem": "lemma"}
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


def enunciados_citados(prueba: str, piezas: list, propia: dict = None) -> list:
    """[(título, enunciado)] de los resultados DEL MISMO DOCUMENTO que la prueba menciona
    por su nombre («by Theorem A», «Lemma 3.3 gives…»), sacados de sus piezas.

    POR QUÉ (29-11-2026): el hueco de cita del paper modelo (su Cor. 6.5 usa del Teorema A
    algo que el Teorema A no dice) solo se ve si la cita se formaliza como LA DICE EL
    DOCUMENTO. Con Haiku se formalizaba como la necesitaba la prueba y el hueco no salía.
    Es la clase general «una prueba cita un resultado del propio documento»: el enunciado
    está en el documento, y la formalización lo recibe para escribir la cita tal cual."""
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
    # por su nombre («Lemma 3.3», «Thm.~A») o, en LaTeX, por su etiqueta (`\ref{lem:cota}`),
    # en el orden en que salen en la prueba
    menciones = []
    for m in _MENCION.finditer(prueba):
        if _dentro_de_corchetes(prueba, m.start()) or _DE_OTRO_TEXTO.match(prueba[m.end():]):
            continue                        # «[AB, Prop. 10.6]», «Theorem 1.2 of [CD]»
        palabra = m.group(1).rstrip(".").lower()
        tipo = _tipo(_ABREVIADO.get(palabra, palabra))
        clave = (tipo, _clave(m.group(2)))
        if clave != propio and clave in por_clave:
            menciones.append((m.start(), clave, por_clave[clave]))
    for m in _REF.finditer(prueba):
        p = por_etiqueta.get(m.group(1).strip().lower())
        if p is not None and p is not propia and (propia is None or
                                                  p.get("inicio") != propia.get("inicio")):
            menciones.append((m.start(), ("etiqueta", m.group(1).strip().lower()), p))
    out, vistos = [], set()
    for _ini, _clave_m, p in sorted(menciones, key=lambda x: x[0]):
        if id(p) in vistos:
            continue
        vistos.add(id(p))
        enunciado = " ".join(p["enunciado"].split())
        if len(enunciado) > CITADO_LARGO:
            enunciado = (enunciado[:CITADO_LARGO].rsplit(" ", 1)[0]
                         + " … [el enunciado sigue: no se copió entero]")
        out.append((p.get("titulo") or ("%s %s" % ((p.get("tipo") or "").capitalize(),
                                                   p.get("nombre") or "")).strip(),
                    enunciado))
        if len(out) >= CITADOS_MAXIMO:
            break
    return out
