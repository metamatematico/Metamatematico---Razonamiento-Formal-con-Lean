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

_TIPOS_EN = r"Theorem|Lemma|Proposition|Corollary|Claim|Example|Remark"
_TIPOS_ES = r"Teorema|Lema|Proposici[oó]n|Corolario|Afirmaci[oó]n|Ejemplo|Observaci[oó]n"
#: «Lemma 2.1.» con el número COMPLETO antes del punto: «Lemma 5.2 derives…»,
#: partido al final de una línea, no es un encabezado (sonda del 20-11 sobre el
#: paper modelo)
_ENCABEZADO = re.compile(
    r"(?m)^\s*((?:%s|%s))\s+([A-Z]|\d+(?:\.\d+)*)\.(?=\s)" % (_TIPOS_EN, _TIPOS_ES))
#: «Proof of Corollary 1.1.»: el nombre entero, con su número y sus puntos
_PRUEBA = re.compile(
    r"(?m)^\s*(?:Proof|Demostraci[oó]n|Prueba)(?:\s+(?:of|de(?:l| la)?)\s+"
    r"((?:%s|%s)\s+(?:[A-Z]|\d+(?:\.\d+)*)|[^.\n]{1,60}))?\." % (_TIPOS_EN, _TIPOS_ES))
#: el texto de un PDF no dice dónde acaba un enunciado (va en cursiva, que el
#: texto plano pierde): se corta en un tope razonable
TOPE_DEL_ENUNCIADO = 1500
_FIN = re.compile(r"□|∎|\bQED\b|\bq\.e\.d\.", re.I)

_LATEX_ENTORNOS = (r"theorem|lemma|proposition|corollary|claim|example|remark|thm|lem|prop|"
                   r"cor|teorema|lema|proposicion|corolario")
_LATEX_ENUNCIADO = re.compile(
    r"\\begin\{(%s)\*?\}(?:\[([^\]]*)\])?(.*?)\\end\{\1\*?\}" % _LATEX_ENTORNOS, re.S | re.I)
_LATEX_PRUEBA = re.compile(r"\\begin\{proof\}(?:\[([^\]]*)\])?(.*?)\\end\{proof\}", re.S)
_LATEX_ETIQUETA = re.compile(r"\\label\{([^}]*)\}")

_TIPO_ES = {"theorem": "teorema", "thm": "teorema", "lemma": "lema", "lem": "lema",
            "proposition": "proposición", "prop": "proposición", "corollary": "corolario",
            "cor": "corolario", "claim": "afirmación", "example": "ejemplo",
            "remark": "observación"}


@dataclass
class PruebaDelDocumento:
    numero: int
    tipo: str
    nombre: str
    enunciado: str
    prueba: str
    #: dónde empieza el enunciado en el texto (para ordenar y citar)
    inicio: int = 0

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


def de_texto(texto: str) -> list:
    """Los pares (enunciado, prueba) del texto de un PDF."""
    texto = sin_cabeceras(texto or "")
    encabezados = list(_ENCABEZADO.finditer(texto))
    pruebas = list(_PRUEBA.finditer(texto))
    cortes = sorted([m.start() for m in encabezados] + [m.start() for m in pruebas]
                    + [len(texto)])

    def _hasta(desde: int) -> int:
        return next((c for c in cortes if c > desde), len(texto))

    out, por_clave = [], {}
    for m in encabezados:
        clave = (_clave(m.group(1) + " " + m.group(2)), _tipo(m.group(1)))
        if clave in por_clave:
            # el mismo nombre otra vez: es una mención («…and proves\nTheorem B.
            # The remaining…»), no un enunciado nuevo
            continue
        enunciado = _limpio(texto[m.start():_hasta(m.start())])
        if len(enunciado) > TOPE_DEL_ENUNCIADO:
            enunciado = enunciado[:TOPE_DEL_ENUNCIADO].rsplit(" ", 1)[0] + " …"
        p = PruebaDelDocumento(numero=0, tipo=clave[1], nombre=m.group(2),
                               enunciado=enunciado, prueba="", inicio=m.start())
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
            # «Proof of Theorem A»: el enunciado con ese nombre, esté donde esté
            nombre = m.group(1).strip()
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
    enunciados = list(_LATEX_ENUNCIADO.finditer(tex))
    for k, m in enumerate(enunciados):
        cuerpo = m.group(3)
        etiqueta = _LATEX_ETIQUETA.search(cuerpo)
        nombre = (m.group(2) or (etiqueta.group(1) if etiqueta else "") or str(k + 1)).strip()
        p = PruebaDelDocumento(numero=0, tipo=_tipo(m.group(1)), nombre=nombre,
                               enunciado=_limpio(_LATEX_ETIQUETA.sub("", cuerpo)), prueba="",
                               inicio=m.start())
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


def texto_de_pdf(datos: bytes) -> str:
    import fitz
    with fitz.open(stream=datos, filetype="pdf") as d:
        return "\n".join(p.get_text() for p in d)
