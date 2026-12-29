# -*- coding: utf-8 -*-
"""El texto de un PDF, mirando dónde está cada línea en la página (28-12-2026).

POR QUÉ. Había tres lectores —el del chat, el del Verificador y el del revisor— y los tres
pegaban las líneas en el orden en que el PDF las DIBUJA. Con un documento de verdad eso
estropeaba tres cosas:

  · EL FIN DE LAS PRUEBAS. El programa que hizo el PDF dibuja los «∎» aparte, y salían
    todos juntos al empezar la página: ninguna prueba tenía fin y cada una se tragaba lo de
    detrás. Aquí cada marca va detrás de la línea que tiene a su altura.
  · LAS FIGURAS. Sus rótulos («lado a», «P», «eje x») se mezclaban con el enunciado o la
    prueba de al lado. Se apartan los que están dentro del dibujo que hay junto a un pie
    («Figura 3. …»); el pie se queda. Las tablas no se tocan: ahí van definiciones.
  · LOS EXPONENTES. «x²» salía «x2». La altura y el cuerpo de la letra dicen que va
    arriba o abajo: se escribe `x^2`, `a_n`, `p^{k+1}`.

Y dos más, que vio el banco de artículos de arXiv y que tienen casi todos los PDF hechos con
LaTeX que no están en inglés:

  · LOS ACENTOS SUELTOS. El acento y la letra son dos signos: «Demostraci´on», «n´umero»,
    «D´emonstration», «f¨ur». Ninguna palabra con tilde se reconocía, y con ellas ninguna
    prueba. Igual con las ligaduras («deﬁnición»).
  · EL CUADRADO DIBUJADO. Lo corriente en LaTeX es que el fin de la prueba no sea una letra,
    sino cuatro rayas. En el texto no había nada, y la prueba seguía hasta el enunciado
    siguiente.

Si en una página no hay nada de eso, su texto sale como salía. Lo que se aparta y lo que se
mueve se devuelve también, para poder enseñárselo a quien subió el documento.
"""
from __future__ import annotations

import functools
import re
import unicodedata
from dataclasses import dataclass, field

#: con lo que se dibuja el fin de una prueba, cuando va solo en su línea
_MARCA = re.compile(r"\s*(?:[□∎◻■▪▢]|⊓⊔|Q\.?\s?E\.?\s?D\.?)\s*", re.I)
#: el pie de una figura, en la primera línea de su bloque o con puntuación tras el número
_PIE = re.compile(
    r"\s*(?:Figur[ae]?|Fig|Abbildung|Abb|Gr[áa]fic[ao]|Diagram[ae]?|Esquema|Ilustraci[óo]n|"
    r"Illustration|Sch[ée]ma)s?\b\.?\s*\(?(?:\d+(?:\.\d+)*|[IVX]+)[a-z]?\)?(\s*[.:—–-]|\s*$)?", re.I)
#: el sello de arXiv, escrito de lado en el margen de la primera página
_SELLO = re.compile(r"\s*arXiv:\d{4}\.\d{4,5}")
#: los acentos que un PDF de LaTeX escribe como un signo aparte, delante de su letra, y la
#: marca combinante de cada uno. Con escapes: son signos que se confunden a la vista
_ACENTO = {"\u00b4": "\u0301", "\u0060": "\u0300", "\u00a8": "\u0308", "\u02c6": "\u0302",
           "\u02dc": "\u0303", "\u02dd": "\u030b", "\u02da": "\u030a", "\u02c7": "\u030c",
           "\u00af": "\u0304", "\u02d8": "\u0306", "\u00b8": "\u0327", "\u02d9": "\u0307"}
_SUELTO = re.compile("([%s])([A-Za-z\u0131\u0237])" % "".join(a for a in _ACENTO if a != "\u0060"))
#: el grave es también la comilla de los nombres de código (`foo`): solo sobre vocal, y si no
#: hay otra detrás que la cierre
_GRAVE = re.compile("(?<!\u0060)\u0060([aeiouAEIOU])(?![^\u0060\n]{0,40}\u0060)")
_LIGADURAS = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl",
              0xFB05: "st", 0xFB06: "st"}
#: por debajo de este tamaño, un trazo es una letra dibujada o un punto, no un dibujo
_TRAZO = 14.0
#: huecos, en puntos: entre trozos de un dibujo, y del dibujo a su pie (los rótulos del eje)
_HUECO, _HASTA_EL_PIE = 14.0, 60.0


@dataclass
class _Linea:
    texto: str
    x0: float
    y0: float
    x1: float
    y1: float
    letra: float
    bloque: int
    primera: bool = False           # la primera de su bloque
    de_lado: bool = False
    en_bloque: int = 1              # cuántas líneas tiene su bloque
    ancho_bloque: float = 0.0
    llanas: str = ""                # el texto sin `^` ni `_`, como salía antes

    @property
    def medio(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def ancho(self) -> float:
        return self.x1 - self.x0


@dataclass
class TextoDePDF:
    """El texto, y lo que se hizo para sacarlo."""
    texto: str = ""
    paginas: int = 0
    #: páginas sin una sola letra: escaneadas o solo imagen (de ellas no se leyó nada)
    sin_texto: list = field(default_factory=list)
    #: (página, rótulo) de lo que se apartó por estar dentro de una figura
    rotulos: list = field(default_factory=list)
    #: cuántas marcas de fin de prueba estaban fuera de su sitio
    marcas: int = 0
    #: cuántos exponentes y subíndices se han podido escribir como tales
    exponentes: int = 0

    def avisos(self) -> list:
        """Lo que se hizo, en frases, para la página y el chat."""
        out = []
        if self.sin_texto:
            n = len(self.sin_texto)
            out.append(
                "%s no %s texto: %s una imagen, y de %s no se ha leído nada." % (
                    "La página %d" % self.sin_texto[0] if n == 1 else
                    "%d páginas (%s)" % (n, _en_lista(self.sin_texto)),
                    "tiene" if n == 1 else "tienen", "es" if n == 1 else "son",
                    "ella" if n == 1 else "ellas"))
        if self.rotulos:
            pags = sorted({p for p, _t in self.rotulos})
            out.append("Se dejó fuera el texto de dentro de las figuras (%d %s, %s %s): se "
                       "mezclaba con los enunciados y las pruebas. Los pies sí se leen." % (
                           len(self.rotulos), "rótulo" if len(self.rotulos) == 1 else "rótulos",
                           "página" if len(pags) == 1 else "páginas", _en_lista(pags)))
        return out


def _en_lista(numeros: list, tope: int = 12) -> str:
    ns = [str(n) for n in numeros[:tope]]
    if len(numeros) > tope:
        return ", ".join(ns) + "…"
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " y " + ns[-1]


def letras_enteras(texto: str) -> str:
    """El texto con cada acento en su letra y sin ligaduras: «Demostraci´on» →
    «Demostración», «deﬁnición» → «definición». Sirve también para lo que se pega copiado
    de un PDF. Sobre un texto que ya está bien no cambia nada."""
    t = (texto or "").translate(_LIGADURAS)

    def junta(acento: str, letra: str) -> str:
        letra = {"\u0131": "i", "\u0237": "j"}.get(letra, letra)
        return unicodedata.normalize("NFC", letra + _ACENTO[acento])
    t = _SUELTO.sub(lambda m: junta(m.group(1), m.group(2)), t)
    return _GRAVE.sub(lambda m: junta("\u0060", m.group(1)), t)


# ── una línea ────────────────────────────────────────────────────────────────
def _escribe(trozo: str, signo: str) -> str:
    """` 2 ` + «^» → ` ^2 `, conservando los espacios de los lados."""
    dentro = trozo.strip()
    izq = trozo[:len(trozo) - len(trozo.lstrip())]
    der = trozo[len(trozo.rstrip()):]
    return "%s%s%s%s" % (izq, signo, dentro if len(dentro) == 1 else "{%s}" % dentro, der)


def _con_exponentes(spans: list) -> tuple:
    """(texto de la línea, cuántos exponentes y subíndices). Un trozo es exponente si su
    letra es claramente menor que la de la línea y su base está más arriba; subíndice, si
    está más abajo. A la misma altura no es nada (versalitas, notas al margen)."""
    llenos = [s for s in spans if s["text"].strip()]
    if len(llenos) < 2:
        return "".join(s["text"] for s in spans), 0
    grande = max(s["size"] for s in llenos)
    # la altura de la línea: la que más letras tiene entre los trozos de letra grande. Uno que
    # empieza por un espacio trae la altura de lo de DELANTE (la del subíndice anterior), así
    # que solo cuenta si no hay otros
    altos = [s for s in llenos if s["size"] >= 0.9 * grande]
    altos = [s for s in altos if not s["text"][0].isspace()] or altos
    letras: dict = {}
    for s in altos:
        k = round(s["origin"][1], 1)
        letras[k] = letras.get(k, 0) + len(s["text"])
    y = max(letras, key=letras.get)
    cuerpo = max(s["size"] for s in altos if round(s["origin"][1], 1) == y)
    trozos, n, antes = [], 0, None
    for s in spans:
        t, signo = s["text"], None
        if t.strip() and s["size"] <= 0.86 * cuerpo:
            sube = y - s["origin"][1]
            if sube > 0.18 * cuerpo:
                signo = "^"
            elif sube < -0.06 * cuerpo:
                signo = "_"
        if signo and antes and antes[0] == signo and not antes[1][-1:].isspace():
            antes[1] += t                   # el exponente partido en varios trozos («k», «+1»)
            continue
        antes = [signo, t]
        trozos.append(antes)
    previo = ""
    out = []
    for signo, t in trozos:
        # sin nada delante a lo que pertenecer no es un exponente: es una llamada a una nota
        # al principio de la línea, o el resto de una fórmula partida
        if signo and previo.strip():
            out.append(_escribe(t, signo))
            n += 1
        else:
            out.append(t)
        previo = t if t.strip() else previo
    return "".join(out), n


def _lineas(pagina) -> tuple:
    """(líneas en el orden del PDF, cajas de las imágenes, exponentes escritos)."""
    out, imagenes, n = [], [], 0
    for b in pagina.get_text("dict")["blocks"]:
        if b["type"] != 0:
            imagenes.append(tuple(b["bbox"]))
            continue
        x0, _y0, x1, _y1 = b["bbox"]
        for k, l in enumerate(b["lines"]):
            texto, m = _con_exponentes(l["spans"])
            n += m
            out.append(_Linea(
                texto=letras_enteras(texto), x0=l["bbox"][0], y0=l["bbox"][1], x1=l["bbox"][2], y1=l["bbox"][3],
                letra=max((s["size"] for s in l["spans"] if s["text"].strip()), default=0.0),
                bloque=b["number"], primera=k == 0,
                de_lado=abs(l["dir"][0]) < 0.7, en_bloque=len(b["lines"]), ancho_bloque=x1 - x0,
                llanas=letras_enteras("".join(s["text"] for s in l["spans"]))))
    return out, imagenes, n


# ── la página ────────────────────────────────────────────────────────────────
def _columnas(lineas: list, ancho: float) -> list:
    """[(x0, x1)] de las columnas de texto: una, o dos si hay muchas líneas anchas a cada
    lado del centro y pocas que lo crucen."""
    medio = ancho / 2
    anchas = [l for l in lineas if l.ancho >= 0.25 * ancho and not l.de_lado]
    izq = sum(l.x1 <= medio + 6 for l in anchas)
    der = sum(l.x0 >= medio - 6 for l in anchas)
    if izq >= 8 and der >= 8 and izq + der > 0.6 * len(anchas):
        return [(0.0, medio), (medio, ancho)]
    return [(0.0, ancho)]


def _columna_de(columnas: list, x0: float, x1: float) -> tuple:
    """La columna en la que cae [x0, x1]; la página entera si la cruza."""
    for c in columnas:
        if x0 >= c[0] - 6 and x1 <= c[1] + 6:
            return c
    return (columnas[0][0], columnas[-1][1])


def _ancho_del_texto(lineas: list, columna: tuple) -> float:
    """Lo que mide una línea llena de esa columna."""
    anchos = sorted(l.ancho for l in lineas if l.x0 >= columna[0] - 6 and l.x1 <= columna[1] + 6
                    and not l.de_lado and l.llanas.strip())
    return anchos[int(0.9 * (len(anchos) - 1))] if anchos else columna[1] - columna[0]


def _estructural(texto: str) -> bool:
    """¿Es un encabezado, el principio de una prueba o una definición? Nunca se aparta."""
    from nucleo.revisor.pruebas_del_documento import (_CORTE, _ENCABEZADO,
                                                      _ENCABEZADO_NUMERO_PRIMERO, _PRUEBA)
    t = texto + "\n"
    return any(p.match(t) for p in (_ENCABEZADO, _ENCABEZADO_NUMERO_PRIMERO, _CORTE, _PRUEBA))


def _es_del_texto(l: _Linea, cuerpo: float, ancho: float) -> bool:
    """¿Es una línea del texto corrido, y no un rótulo? Ancha y con la letra del texto, o de
    un párrafo de tres líneas o más, o un título de sección."""
    if _estructural(l.texto):
        return True
    if l.letra >= cuerpo + 1.2 and len(re.findall(r"[^\W\d_]{3,}", l.texto)) >= 2:
        return True
    return l.letra >= cuerpo - 0.6 and (
        l.ancho >= 0.6 * ancho or (l.en_bloque >= 3 and l.ancho_bloque >= 0.3 * ancho))


def _dibujos(pagina, imagenes: list) -> tuple:
    """([(x0, y0, x1, y1)] de lo dibujado, sin letras ni fondos de página, y aparte las rayas
    de lado a lado: las de una tabla, o las que separan)."""
    alto, ancho = pagina.rect.height, pagina.rect.width
    out, rayas = [tuple(i) for i in imagenes], []
    for d in pagina.get_cdrawings():
        x0, y0, x1, y1 = d["rect"]
        w, h = x1 - x0, y1 - y0
        if max(w, h) < _TRAZO or h > 0.9 * alto:
            continue
        (rayas if h < 2 and w > 0.4 * ancho else out).append((x0, y0, x1, y1))
    return out, rayas


def _cuadrados(pagina, lineas: list, columnas: list, figuras: list, cuerpo: float) -> list:
    """Los cuadrados de fin de prueba que están DIBUJADOS —cuatro rayas, o una caja— y no
    son letras, como líneas con «□». Solo los que están donde va un fin de prueba —en el
    margen derecho del texto, o al acabar un renglón de un párrafo— y fuera de las figuras,
    donde un cuadrado es un nodo."""
    verticales, horizontales, cajas = [], [], []
    for d in pagina.get_cdrawings():
        x0, y0, x1, y1 = d["rect"]
        w, h = x1 - x0, y1 - y0
        if w > 11 or h > 11 or max(w, h) < 4 or any(i[0] == "c" for i in d["items"]):
            continue
        if w < 1.2:
            verticales.append((x0, y0, x1, y1))
        elif h < 1.2:
            horizontales.append((x0, y0, x1, y1))
        elif min(w, h) >= 4 and abs(w - h) <= 2.5:
            cajas.append((x0, y0, x1, y1))
    for k, a in enumerate(verticales):
        for b in verticales[k + 1:k + 8]:
            ancho = abs(b[0] - a[0])
            if 4 <= ancho <= 11 and abs(a[1] - b[1]) <= 1 and abs(a[3] - b[3]) <= 1 and any(
                    abs(r[0] - min(a[0], b[0])) <= 1.5 and abs((r[2] - r[0]) - ancho) <= 2
                    and a[1] - 1.5 <= r[1] <= a[3] + 1.5 for r in horizontales):
                cajas.append((min(a[0], b[0]), a[1], max(a[2], b[2]), a[3]))
    out = []
    for x0, y0, x1, y1 in cajas:
        col = _columna_de(columnas, x0, x1)
        medio = (y0 + y1) / 2
        if any(f[0] <= medio <= f[1] and x1 > f[2][0] and x0 < f[2][1] for f in figuras):
            continue
        a_su_altura = [l for l in lineas if abs(l.medio - medio) <= 6 and l.llanas.strip()
                       and not l.de_lado]
        if any(-1 <= l.x0 - x1 <= 40 for l in a_su_altura):
            continue                        # con texto detrás: una viñeta o un símbolo
        suyas = [l.x1 for l in lineas if l.x0 >= col[0] - 6 and l.x1 <= col[1] + 6
                 and l.en_bloque >= 2 and l.letra >= cuerpo - 1.5]
        al_margen = suyas and abs(x1 - max(suyas)) <= 12
        tras_el_parrafo = any(0 <= x0 - l.x1 <= 25 and l.en_bloque >= 2
                              and l.letra >= cuerpo - 1.5 for l in a_su_altura)
        if (al_margen or tras_el_parrafo) and not any(
                abs(o.x0 - x0) < 2 and abs(o.y0 - y0) < 2 for o in out):
            out.append(_Linea("□", x0, y0, x1, y1, 0.0, -1, llanas="□"))
    return out


def _es_una_tabla(rayas: list, lineas: list, franja: tuple) -> bool:
    """¿Lo de esa franja es una tabla? Tres rayas de lado a lado o más, y entre raya y raya,
    casi siempre, dos celdas de texto o más. (En una gráfica con rejilla los números van A LA
    ALTURA de las rayas, no entre ellas.) `find_tables` de PyMuPDF tardaba de 2 a 4 s por
    página: un documento de 29 páginas, un minuto."""
    ys = sorted({round((r[1] + r[3]) / 2) for r in rayas if franja[0] - 4 <= r[1] <= franja[1] + 4})
    pisos = [(a, b) for a, b in zip(ys, ys[1:]) if b - a > 6]
    if len(pisos) < 2:
        return False
    con_celdas = sum(
        sum(a + 0.2 * (b - a) <= l.medio <= b - 0.2 * (b - a) for l in lineas if l.llanas.strip())
        >= 2 for a, b in pisos)
    return con_celdas >= 0.6 * len(pisos)


def _franja(dibujos: list, pie: tuple, columna: tuple, arriba: bool) -> tuple:
    """(y0, y1) del dibujo pegado al pie por ese lado, o None."""
    px0, py0, px1, py1 = pie
    suyos = sorted((d for d in dibujos if d[2] > columna[0] and d[0] < columna[1]
                    and (d[3] <= py0 + 4 if arriba else d[1] >= py1 - 4)),
                   key=lambda d: -d[3] if arriba else d[1])
    y0 = y1 = None
    for d in suyos:
        if y0 is None:
            if (py0 - d[3] if arriba else d[1] - py1) > _HASTA_EL_PIE:
                return None
            y0, y1 = d[1], d[3]
        elif (y0 - d[3] if arriba else d[1] - y1) <= _HUECO:
            y0, y1 = min(y0, d[1]), max(y1, d[3])
        else:
            break
    if y0 is None or y1 - y0 < 1.5 * _TRAZO:
        return None
    return (y0, py0) if arriba else (py1, y1)


def _de_figuras(pagina, lineas: list, imagenes: list, columnas: list, cuerpo: float) -> tuple:
    """(índices de las líneas que son rótulos de una figura con pie, [(y0, y1, columna)] de
    esas figuras)."""
    pies = []
    for i, l in enumerate(lineas):
        m = _PIE.match(l.llanas)
        if m and not l.de_lado and (m.group(1) or l.primera):
            pies.append(i)
    if not pies:
        return set(), []
    dibujos, rayas = _dibujos(pagina, imagenes)
    if not dibujos:
        return set(), []
    del_pie = {j for i in pies for j, l in enumerate(lineas) if l.bloque == lineas[i].bloque}
    fuera, figuras = set(), []
    for i in pies:
        suyas = [l for l in lineas if l.bloque == lineas[i].bloque]
        caja = (min(l.x0 for l in suyas), lineas[i].y0, max(l.x1 for l in suyas),
                max(l.y1 for l in suyas))
        col = _columna_de(columnas, caja[0], caja[2])
        ancho = _ancho_del_texto(lineas, col)
        for arriba in (True, False):
            f = _franja(dibujos, caja, col, arriba)
            if f is None:
                continue
            # un rótulo puede asomar un poco por encima del dibujo (el título de una gráfica)
            asoma = 8.0
            dentro = [j for j, l in enumerate(lineas)
                      if j not in del_pie and f[0] - asoma <= l.medio <= f[1] + (0 if arriba else asoma)
                      and l.x1 > col[0] and l.x0 < col[1]
                      and _columna_de(columnas, l.x0, l.x1) in (col, (columnas[0][0], columnas[-1][1]))]
            if any(_es_del_texto(lineas[j], cuerpo, ancho) and
                   f[0] + 2 <= lineas[j].y0 and lineas[j].y1 <= f[1] - 2 and
                   _dentro_de_un_dibujo(lineas[j], dibujos) for j in dentro):
                continue                    # un recuadro con texto (un teorema), no una figura
            if _es_una_tabla(rayas, lineas, f):
                continue                    # lo que hay en una tabla se lee
            fuera |= {j for j in dentro if not _es_del_texto(lineas[j], cuerpo, ancho)
                      and not _MARCA.fullmatch(lineas[j].llanas)}
            figuras.append((f[0] - asoma, f[1] + asoma, col))
            break
    return fuera, figuras


def _dentro_de_un_dibujo(l: _Linea, dibujos: list) -> bool:
    return any(d[0] - 2 <= l.x0 and l.x1 <= d[2] + 2 and d[1] - 2 <= l.y0 and l.y1 <= d[3] + 2
               for d in dibujos)


def _marcas_en_su_sitio(lineas: list, columnas: list, fuera: set) -> tuple:
    """(orden de los índices, cuántas marcas se movieron, cuáles son viñetas).

    Una marca sola en su línea es de la línea de texto que tiene a su altura, o de la
    última por encima. Con texto a su derecha y pegada a él no cierra nada: es una viñeta."""
    marcas = [i for i, l in enumerate(lineas)
              if _MARCA.fullmatch(l.llanas) and not l.de_lado]
    if not marcas:
        return list(range(len(lineas))), 0, set()
    vinetas, destino = set(), {}
    texto = [i for i, l in enumerate(lineas)
             if i not in marcas and i not in fuera and not l.de_lado and l.llanas.strip()
             and not re.fullmatch(r"\s*\d{1,4}\s*", l.llanas)]
    for i in marcas:
        m = lineas[i]
        tol = 0.6 * max(m.y1 - m.y0, 4.0)
        col = _columna_de(columnas, m.x0, m.x1)
        suyas = [j for j in texto
                 if _columna_de(columnas, lineas[j].x0, lineas[j].x1) == col or len(columnas) == 1]
        if any(abs(lineas[j].medio - m.medio) <= tol and 0 <= lineas[j].x0 - m.x1 <= 40
               for j in suyas):
            vinetas.add(i)
            continue
        antes = [j for j in suyas if lineas[j].medio <= m.medio + tol and lineas[j].x0 <= m.x0]
        if antes:
            # la más baja; a la misma altura, la de más a la derecha
            abajo = max(lineas[j].medio for j in antes)
            destino[i] = max((j for j in antes if abajo - lineas[j].medio <= tol),
                             key=lambda j: lineas[j].x1)
        elif len(columnas) == 2 and col == columnas[1]:
            # arriba de la segunda columna: cierra lo último de la primera
            izq = [j for j in texto if _columna_de(columnas, lineas[j].x0, lineas[j].x1)
                   == columnas[0]]
            destino[i] = max(izq, key=lambda j: lineas[j].medio) if izq else None
        else:
            destino[i] = None               # arriba de la página: cierra la página anterior
    movidas, detras, delante = 0, {}, []
    for i, j in destino.items():
        if j == i - 1 or (j is None and i == 0):
            continue
        movidas += 1
        (delante if j is None else detras.setdefault(j, [])).append(i)
    quitar = {i for v in detras.values() for i in v} | set(delante)
    orden = list(delante)
    for k in range(len(lineas)):
        if k not in quitar:
            orden.append(k)
        orden += detras.get(k, [])
    return orden, movidas, vinetas


def _simbolo_propio(paginas: list) -> str:
    """El signo con el que ESTE documento cierra sus pruebas, si no es uno de los de siempre:
    un signo que no es letra ni número ni puntuación, solo en su línea y pegado al margen
    derecho, tres veces o más. "" si no hay (un artículo cierra las suyas con un cubo, que en
    el texto sale como un carácter sin nombre)."""
    veces: dict = {}
    for lineas, ancho in paginas:
        cols = _columnas(lineas, ancho)
        for l in lineas:
            t = l.llanas.strip(" \t\n")
            if (len(t) != 1 or t.isalnum() or t in ".,;:!?()[]{}<>=+-–—−·•*/\\|'\"…%&#$"
                    or _MARCA.fullmatch(t) or l.de_lado):
                continue
            col = _columna_de(cols, l.x0, l.x1)
            margen = max((o.x1 for o in lineas if o.x1 <= col[1] + 6 and o.en_bloque >= 2),
                         default=0.0)
            if abs(l.x1 - margen) <= 12:
                veces[t] = veces.get(t, 0) + 1
    signo = max(veces, key=veces.get) if veces else ""
    return signo if veces.get(signo, 0) >= 3 else ""


def _cuerpo(paginas: list) -> float:
    """El tamaño de letra del texto: el que más letras tiene en todo el documento."""
    cuenta: dict = {}
    for lineas in paginas:
        for l in lineas:
            cuenta[round(l.letra, 1)] = cuenta.get(round(l.letra, 1), 0) + len(l.llanas)
    return max(cuenta, key=cuenta.get) if cuenta else 10.0


def leer(datos: bytes) -> TextoDePDF:
    """El texto de un PDF y lo que se hizo para sacarlo. Lanza lo que lance PyMuPDF si el
    fichero no es un PDF que se pueda abrir."""
    import fitz
    from nucleo.revisor.pruebas_del_documento import sin_cabeceras_de_paginas
    r = TextoDePDF()
    with fitz.open(stream=datos, filetype="pdf") as d:
        r.paginas = len(d)
        leidas = [_lineas(p) for p in d]
        cuerpo = _cuerpo([ls for ls, _im, _n in leidas])
        propio = _simbolo_propio([(ls, p.rect.width) for p, (ls, _im, _n) in zip(d, leidas)])
        if propio:
            for ls, _im, _n in leidas:
                for l in ls:
                    if l.llanas.strip(" \t\n") == propio:
                        l.texto = l.llanas = "□"
        textos = []
        for num, (pagina, (lineas, imagenes, n)) in enumerate(zip(d, leidas), 1):
            r.exponentes += n
            if not any(l.llanas.strip() for l in lineas):
                r.sin_texto.append(num)
                textos.append("")
                continue
            columnas = _columnas(lineas, pagina.rect.width)
            fuera, figuras = _de_figuras(pagina, lineas, imagenes, columnas, cuerpo)
            lineas = lineas + _cuadrados(pagina, lineas, columnas, figuras, cuerpo)
            r.rotulos += [(num, " ".join(lineas[j].llanas.split())) for j in sorted(fuera)
                          if lineas[j].llanas.strip()]
            fuera |= {j for j, l in enumerate(lineas) if l.de_lado and _SELLO.match(l.llanas)}
            orden, movidas, vinetas = _marcas_en_su_sitio(lineas, columnas, fuera)
            r.marcas += movidas
            textos.append("".join(("•" if j in vinetas else lineas[j].texto) + "\n"
                                  for j in orden if j not in fuera))
    r.texto = "\n".join(sin_cabeceras_de_paginas(textos))
    return r


def texto_de_pdf(datos: bytes) -> str:
    """Solo el texto."""
    return leer(datos).texto


class NoSePudoLeer(Exception):
    """El mensaje es para la persona que subió el archivo."""


def _descodifica(datos: bytes) -> str:
    """Un .txt o un .tex, en la codificación en la que esté. Uno en latin-1, que en español
    es corriente, entraba en el Verificador con cada tilde rota (28-12-2026)."""
    if datos[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return datos.decode("utf-16", errors="replace")
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return datos.decode(cod)
        except UnicodeDecodeError:
            continue
    return datos.decode("latin-1")


@functools.lru_cache(maxsize=4)
def leer_archivo(nombre: str, datos: bytes) -> tuple:
    """(texto, avisos) de lo que se sube en la app: PDF, LaTeX, Lean o texto. Los avisos son
    frases para enseñar junto al archivo. Lanza `NoSePudoLeer`.

    Es la única puerta: la usan el chat y el Verificador, que hasta el 28-12-2026 leían el
    mismo archivo de dos formas. Se recuerda el último, porque la página se ejecuta entera
    con cada clic."""
    if not nombre.lower().endswith(".pdf"):
        return _descodifica(datos), ()
    try:
        r = leer(datos)
    except Exception as e:                                      # noqa: BLE001
        clave = "encrypted" in str(e).lower()
        raise NoSePudoLeer("No se pudo abrir el PDF%s." % (
            ": está protegido con contraseña" if clave else
            ": el archivo está dañado o no es un PDF")) from e
    if not r.texto.strip():
        raise NoSePudoLeer("Este PDF no tiene texto: sus páginas son imágenes (un escaneo o una "
                           "foto) y el sistema no lee imágenes. Sube el .tex, o el PDF que "
                           "sale de él.")
    return r.texto, tuple(r.avisos())
