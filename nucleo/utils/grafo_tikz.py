# -*- coding: utf-8 -*-
"""Un subcarcaj (`nucleo/graph/subcarcaj.py`) dibujado con TikZ.

QUÉ GARANTIZA EL DIBUJO
-----------------------
Que ningún nodo pisa a otro y que ninguna flecha pasa por un nodo que no es
suyo. La colocación la calcula `nucleo/utils/trazado.py` —ahí está por qué no
se usa el trazado automático de TikZ— y aquí se escribe en coordenadas
explícitas: cada nodo en su sitio, cada flecha por su camino.

Y SE COMPRUEBA CON LO QUE LATEX COMPUSO, no con lo que se calculó. El alto de
un nodo depende de en cuántas líneas parte LaTeX su nombre, y eso aquí solo se
puede estimar. Por eso cada figura apunta la caja REAL de cada nodo en un
fichero (`\\cajadenodo`), y `comprobar` las lee:

    pisadas       dos cajas reales que se solapan
    atravesadas   una flecha que entra en una caja real
    mas_altos     nodos que salieron más altos de lo previsto, con su alto

Si algo sale, el informe vuelve a componer la figura con los altos medidos
(`altos=`), y si aun así fallara la cambia por una tabla. Un dibujo con algo
encima de algo no se entrega (ver `informe_pdf.py`).

QUÉ DICE CADA COSA
------------------
El color dice el PAPEL del nodo en esta consulta —lo activaron tus palabras,
es un requisito, lo encendió Lean…—; el borde y las esquinas, su CLASE
—concepto, área, táctica, estrategia, módulo—; el trazo de la flecha, su tipo.
Las flechas van de arriba abajo salvo las que cierran un ciclo. La leyenda de
cada figura solo nombra lo que aparece en ella.
"""
from __future__ import annotations

import re
from typing import Optional

from nucleo.utils import trazado as tz
from nucleo.utils.md_a_latex import texto

CM = 28.45274          # puntos de TeX en un centímetro

#: papel -> (estilo de TikZ, cómo se dice en la leyenda)
PAPELES = {
    "activado": ("papel activado", "lo activaron tus palabras"),
    "requisito": ("papel requisito", "el grafo lo pone como requisito de uno activado"),
    "tactica": ("papel tactica", "táctica asociada"),
    "estrategia": ("papel estrategia", "estrategia de prueba"),
    "enunciado": ("papel enunciado", "lo dice el enunciado que Lean aceptó"),
    "prueba": ("papel prueba", "solo llega la prueba, por un lema"),
    "confirmado": ("papel confirmado", "lo activaron tus palabras y Lean lo usó"),
    "lean": ("papel enunciado", "lo dice el enunciado que Lean aceptó, y tus palabras no"),
    "palabras": ("papel palabras", "solo tus palabras: Lean no lo usó"),
}

#: clase del nodo -> (estilo de TikZ, cómo se dice, cómo se reconoce)
CLASES = {
    "CONCEPTO": ("clase concepto", "concepto", "esquinas redondeadas"),
    "AREA": ("clase area", "área", "esquinas rectas y borde grueso"),
    "TACTICA": ("clase tactica", "táctica", "extremos muy redondos"),
    "ESTRATEGIA": ("clase estrategia", "estrategia", "borde doble"),
    "MODULO": ("clase modulo", "módulo de Mathlib", "borde a rayas"),
}

#: tipo de flecha -> (estilo de TikZ, cómo se lee)
FLECHAS = {
    "DEPENDENCY": ("flecha requisito",
                   "requisito: para escribir en Lean el nodo de la punta hace falta el del origen"),
    "SPECIALIZATION": ("flecha requisito", "caso particular"),
    "TRANSLATION": ("flecha tactica", "del concepto a una táctica con la que se trabaja"),
    "STUDY": ("flecha estudio", "orden de estudio: el del origen se aprende antes"),
    "ANALOGY": ("flecha analogia", "analogía entre los dos"),
}
_ORDEN_DE_TIPOS = ["DEPENDENCY", "SPECIALIZATION", "TRANSLATION", "STUDY", "ANALOGY"]

#: Lo que va en el preámbulo del documento: colores, estilos y la orden que
#: apunta la caja real de cada nodo.
PREAMBULO = r"""
\usepackage{tikz}
\usetikzlibrary{arrows.meta}
\definecolor{tinta}{HTML}{1F2430}
\definecolor{tinta2}{HTML}{4A5160}
\definecolor{tinta3}{HTML}{6B7280}
\definecolor{activadoF}{HTML}{E4E7FB}\definecolor{activadoB}{HTML}{3F4BD1}
\definecolor{requisitoF}{HTML}{EEF1F5}\definecolor{requisitoB}{HTML}{6B7686}
\definecolor{tacticaF}{HTML}{FDF1D7}\definecolor{tacticaB}{HTML}{A8691A}
\definecolor{estrategiaF}{HTML}{F6E4F3}\definecolor{estrategiaB}{HTML}{8E3A83}
\definecolor{enunciadoF}{HTML}{DCEBFB}\definecolor{enunciadoB}{HTML}{2F6FD0}
\definecolor{pruebaF}{HTML}{EFF3FA}\definecolor{pruebaB}{HTML}{6F84AD}
\definecolor{confirmadoF}{HTML}{DDF3E8}\definecolor{confirmadoB}{HTML}{23875A}
\definecolor{palabrasF}{HTML}{F1F2F4}\definecolor{palabrasB}{HTML}{7C828C}
\tikzset{
  nodo/.style={rectangle, draw, line width=0.7pt, align=center, inner xsep=5pt,
               inner ysep=4pt, outer sep=0pt, text=tinta,
               % entre llaves: un valor con «=» sin llaves se corta en el
               % segundo «=», y lo que queda se come la alineación del nodo
               font={\small\hyphenpenalty=4000\exhyphenpenalty=50\relax}},
  clase concepto/.style={rounded corners=3pt},
  clase area/.style={rounded corners=0pt, line width=1.4pt},
  clase tactica/.style={rounded corners=9pt},
  clase estrategia/.style={rounded corners=0pt, double=white, double distance=1.1pt},
  clase modulo/.style={rounded corners=0pt, densely dashed},
  papel activado/.style={fill=activadoF, draw=activadoB},
  papel requisito/.style={fill=requisitoF, draw=requisitoB},
  papel tactica/.style={fill=tacticaF, draw=tacticaB},
  papel estrategia/.style={fill=estrategiaF, draw=estrategiaB},
  papel enunciado/.style={fill=enunciadoF, draw=enunciadoB},
  papel prueba/.style={fill=pruebaF, draw=pruebaB},
  papel confirmado/.style={fill=confirmadoF, draw=confirmadoB},
  papel palabras/.style={fill=palabrasF, draw=palabrasB},
  sin denotacion/.style={dashed},
  flecha/.style={draw=tinta2, line width=0.7pt, rounded corners=5pt, line cap=round,
                 -{Stealth[length=2.6mm,width=2mm]}},
  flecha requisito/.style={flecha},
  flecha tactica/.style={flecha, draw=tacticaB, densely dashed},
  flecha estudio/.style={flecha, draw=tinta3, dash pattern=on 1pt off 2pt, line width=1pt},
  flecha analogia/.style={flecha, draw=estrategiaB, dash pattern=on 5pt off 2pt on 1pt off 2pt,
                          {Stealth[length=2.6mm,width=2mm]}-{Stealth[length=2.6mm,width=2mm]}},
  muestra/.style={rectangle, draw, line width=0.6pt, minimum width=4.2mm,
                  minimum height=2.6mm, inner sep=0pt, rounded corners=1pt},
  rotulo de fila/.style={font=\footnotesize, text=tinta2, anchor=west, inner sep=0pt},
}
\newwrite\cajas
\immediate\openout\cajas=\jobname.cajas
\newcommand{\cajadenodo}[2]{%
  \path (#2.south west); \pgfgetlastxy{\cjxa}{\cjya}%
  \path (#2.north east); \pgfgetlastxy{\cjxb}{\cjyb}%
  \immediate\write\cajas{#1 #2 \cjxa\space\cjya\space\cjxb\space\cjyb}}
\newcommand{\muestra}[1]{\tikz[baseline=-0.6ex]\node[muestra,#1]{};}
\newcommand{\muestraflecha}[1]{\tikz[baseline=-0.6ex]\draw[#1] (0,0) -- (9mm,0);}
"""

#: márgenes interiores del estilo `nodo`, en cm, y lo que el borde añade
_XSEP = 5 / CM
_BORDE = 1.5 / CM
#: El alto de un nodo de n líneas es 12·n más una base. Medido componiendo los
#: 367 nodos del grafo a los cuatro anchos (14-11-2026): la base va de 3 a 6,4
#: puntos según lleve acentos altos o letras que bajan. Se toma el tope.
_LINEA = 12.0          # distancia entre líneas de un nodo, en puntos
_BASE = 6.5            # lo que no son líneas: márgenes y la altura de la letra

# ── cuánto ocupa un texto, para saber en cuántas líneas lo parte LaTeX ──────
#
# El alto de un nodo depende de eso, y el trazado necesita el alto ANTES de
# componer. Se mide con los anchos de las letras de las dos fuentes del nodo,
# leídos de sus ficheros. Si no se pueden leer se usa un ancho por letra que
# tira por lo alto. En los dos casos manda la comprobación de después: un nodo
# que salga más alto de lo previsto hace que la figura se recomponga con su
# alto medido (`comprobar` → `mas_altos`).
_FUENTES = {"romana": "lmroman10-regular.otf",     # el nombre, en `\small`
            "menuda": "lmroman8-regular.otf",      # «por … y 2 más», en `\scriptsize`
            "mono": "DejaVuSansMono.ttf"}          # el identificador y los nombres de Lean
_ROMANA_PT = 10.0                  # `\small` en un documento de 11 pt
_MENUDA_PT = 8.0                   # `\scriptsize`
_MONO_PT = 8.0 * 0.84              # `\scriptsize` con la escala de la mono
_ANCHO_POR_DEFECTO = {"romana": 0.525, "menuda": 0.56, "mono": 0.632}   # en em, por lo alto
#: Se cuenta con casi todo el ancho de la línea. Con menos (0,96) uno de cada
#: cinco nodos salía con una línea de aire; el ajuste entre letras, que aquí
#: no se mide, hace que el texto real ocupe un poco MENOS que la suma.
_HOLGURA = 0.995
_anchos_de_fuente: dict = {}


def _fuente(fichero: str):
    """letra -> ancho en em, de un fichero de fuente de la instalación de TeX.
    None si no se puede leer; se pregunta una sola vez por proceso."""
    if fichero in _anchos_de_fuente:
        return _anchos_de_fuente[fichero]
    tabla = None
    try:
        import subprocess
        from fontTools.ttLib import TTFont
        ruta = subprocess.run(["kpsewhich", fichero], capture_output=True, text=True,
                              timeout=20).stdout.strip()
        if ruta:
            f = TTFont(ruta, lazy=True)
            em = float(f["head"].unitsPerEm)
            cmap, hmtx = f.getBestCmap(), f["hmtx"]
            tabla = {chr(c): hmtx[g][0] / em for c, g in cmap.items()}
            f.close()
    except Exception:                                           # noqa: BLE001
        tabla = None
    _anchos_de_fuente[fichero] = tabla
    return tabla


def _ancho(s: str, clase: str, pt: float) -> float:
    """Lo que ocupa `s`, en puntos, en la fuente `romana`, `menuda` o `mono` a
    `pt` puntos."""
    tabla = _fuente(_FUENTES[clase])
    por_defecto = _ANCHO_POR_DEFECTO[clase]
    if tabla is None:
        return len(s) * por_defecto * pt
    return sum(tabla.get(c, por_defecto) for c in s) * pt


def _lineas(trozos: list, ancho_pt: float) -> int:
    """En cuántas líneas caben estos trozos. Cada uno es (ancho en puntos,
    espacio que lleva delante si no empieza línea): LaTeX solo parte entre
    trozos."""
    lineas, llevo = 1, 0.0
    for w, espacio in trozos:
        if llevo and llevo + espacio + w > ancho_pt:
            lineas += 1
            llevo = 0.0
        if w > ancho_pt:
            # Un trozo más largo que la línea: LaTeX lo parte por sílabas, no
            # donde se acaba el ancho, así que no se sabe cuánto deja en la
            # última. Se cuenta por lo alto: ocupa sus líneas enteras y lo
            # siguiente empieza en otra.
            lineas += int(w // ancho_pt)
            llevo = ancho_pt
            continue
        llevo += (espacio if llevo else 0.0) + w
    return lineas


def _nombre(s: str) -> str:
    """Un nombre de Lean dentro de un nodo: escapado y con sitios donde partir."""
    return re.sub(r"(\\_|\.)", r"\1\\allowbreak{}", texto(s))


def alto_estimado(n: dict, ancho_cm: float, con_motivo: bool) -> float:
    """El alto de la caja de un nodo, en cm, antes de que LaTeX lo componga."""
    ancho_pt = (ancho_cm - 2 * _XSEP - _BORDE) * CM * _HOLGURA
    espacio = _ROMANA_PT / 3                        # `\spaceskip` de un nodo centrado
    nombre = (n.get("es") or n.get("nombre") or n["id"]).split()
    lineas = _lineas([(_ancho(p, "romana", _ROMANA_PT), espacio) for p in nombre], ancho_pt)
    # el identificador solo se parte tras un guion
    partes = re.findall(r"[^-]+-?", n["id"]) or [n["id"]]
    lineas += _lineas([(_ancho(p, "mono", _MONO_PT), 0.0) for p in partes], ancho_pt)
    por = list(n.get("por") or [])
    if con_motivo and por:
        trozos = [(_ancho("por", "menuda", _MENUDA_PT), 0.0)]
        for i, p in enumerate(por[:2]):
            piezas = [_ancho(x, "mono", _MONO_PT) for x in (re.findall(r"[^._]+[._]?", p) or [p])]
            if i < len(por[:2]) - 1:
                piezas[-1] += _ancho(",", "menuda", _MENUDA_PT)
            for j, w in enumerate(piezas):
                trozos.append((w, espacio if j == 0 else 0.0))
        if len(por) > 2:
            for palabra in ("y", "%d" % (len(por) - 2), "más"):
                trozos.append((_ancho(palabra, "menuda", _MENUDA_PT), espacio))
        # Esta línea mezcla dos fuentes y LaTeX la reparte para que no quede
        # una palabra suelta al final: se cuenta con algo menos de ancho.
        lineas += _lineas(trozos, ancho_pt * 0.97)
    return (lineas * _LINEA + _BASE) / CM


def _rotulo(n: dict, con_motivo: bool) -> str:
    """El texto de un nodo: su nombre en español, su identificador y, en el
    grafo de Lean, qué constante o qué lema lo encendió."""
    lineas = [texto(n.get("es") or n.get("nombre") or n["id"]),
              r"{\scriptsize\ttfamily\color{tinta3}%s}" % texto(n["id"])]
    por = list(n.get("por") or [])
    if con_motivo and por:
        nombres = ", ".join(r"\texttt{%s}" % _nombre(p) for p in por[:2])
        if len(por) > 2:
            nombres += " y %d más" % (len(por) - 2)
        lineas.append(r"{\scriptsize\color{tinta2}por %s}" % nombres)
    return r" \\ ".join(lineas)


#: ancho de un nodo, en cm, según cuántos lleva la capa más llena
ANCHOS = ((3, 4.0), (4, 3.5), (5, 3.0))
ANCHO_MINIMO = 2.7
#: lo que mide de ancho la caja del texto del informe, en cm (A4 con sus
#: márgenes). Una figura más ancha se encoge entera para caber.
ANCHO_DE_PAGINA = 16.4


def _ancho_de_nodo(mas_poblada: int) -> float:
    """Cuanto más llena va una capa, más estrechos los nodos: la figura tiene
    que caber en el ancho de la página sin encogerse hasta no leerse."""
    for tope, ancho in ANCHOS:
        if mas_poblada <= tope:
            return ancho
    return ANCHO_MINIMO


def _componentes(ids: list, pares: list) -> list:
    """Los trozos conexos del grafo (sin mirar el sentido de las flechas), en
    el orden de `ids`."""
    vecinos = {i: set() for i in ids}
    for a, b in pares:
        if a in vecinos and b in vecinos:
            vecinos[a].add(b)
            vecinos[b].add(a)
    visto, fuera = set(), []
    for i in ids:
        if i in visto:
            continue
        trozo, pila = [], [i]
        visto.add(i)
        while pila:
            x = pila.pop()
            trozo.append(x)
            for y in vecinos[x]:
                if y not in visto:
                    visto.add(y)
                    pila.append(y)
        orden = {x: k for k, x in enumerate(ids)}
        fuera.append(sorted(trozo, key=orden.get))
    return fuera


#: lo que se deja entre dos trozos apilados, en cm
_ENTRE_TROZOS = 0.9


def _apilados(trozos: list, pares: list, tam: dict) -> "tz.Trazado":
    """Cada trozo conexo trazado por su cuenta y puestos uno debajo de otro.

    POR QUÉ (15-11-2026). El trazado pone los trozos uno al lado de otro, y
    con dos trozos anchos la figura pasaba del ancho de la página: se encogía
    entera y el texto de los nodos quedaba en letra de cinco puntos (la
    búsqueda del teorema espectral: «Área · Álgebra» con sus seis conceptos y,
    a la derecha, el núcleo de Lean con la táctica `ring`). Apilados, cada
    trozo cabe con su letra. `rutas[k]` sigue siendo el camino de `pares[k]`.
    """
    t = tz.Trazado()
    rutas: list = [None] * len(pares)
    y0 = 0.0
    ancho = 0.0
    planes = []
    for trozo in trozos:
        dentro = set(trozo)
        ks = [k for k, (a, b) in enumerate(pares) if a in dentro and b in dentro]
        p = tz.trazar(trozo, [pares[k] for k in ks], {i: tam[i] for i in trozo})
        planes.append((p, ks))
        ancho = max(ancho, p.ancho)
    for p, ks in planes:
        dx = (ancho - p.ancho) / 2
        alto = max([b[3] for b in p.caja.values()]) - min([b[1] for b in p.caja.values()])
        arriba = max(b[3] for b in p.caja.values())
        dy = y0 - arriba
        for i, (x, y) in p.centro.items():
            t.centro[i] = (round(x + dx, 3), round(y + dy, 3))
        for i, (a, b, c, d) in p.caja.items():
            t.caja[i] = (a + dx, b + dy, c + dx, d + dy)
        t.alto_de_capa.update(p.alto_de_capa)
        for k, r in zip(ks, p.rutas):
            rutas[k] = [(round(x + dx, 3), round(y + dy, 3)) for x, y in r]
        t.capas += p.capas
        t.cruces_entre_flechas += p.cruces_entre_flechas
        y0 = y0 - alto - _ENTRE_TROZOS
    t.rutas = [r or [] for r in rutas]
    t.ancho = ancho
    t.alto = -y0 - _ENTRE_TROZOS
    return t


def figura(sub: Optional[dict], clave: str, con_motivo: bool = False,
           altos: Optional[dict] = None, por_fila: int = 4,
           ancho_fijo: Optional[float] = None) -> Optional[dict]:
    """El código TikZ de un subcarcaj, su plan y lo que hace falta para la leyenda.

    Devuelve None si no hay nada que dibujar. Si no:

        tex       el dibujo, listo para ir dentro de un `center`
        clave     la que se le dio: con ella se buscan sus cajas reales
        plan      {alias: (x0, y0, x1, y1)} en puntos, las cajas previstas
        rutas     el camino de cada flecha, en puntos; `flechas`, sus extremos
        alias     nodo -> nombre del nodo en TikZ
        papeles, clases, tipos   lo que aparece, para la leyenda

    `altos` es nodo -> alto en cm ya medido por LaTeX: con él se recompone una
    figura cuyos nodos salieron más altos de lo estimado. `ancho_fijo` impone
    el ancho de los nodos, en cm, en vez de elegirlo; es para las pruebas.
    """
    if not sub or not sub.get("nodos"):
        return None
    nodos = list(sub["nodos"])
    por_id = {n["id"]: n for n in nodos}
    ids = [n["id"] for n in nodos]
    alias = {sid: "%s%d" % (clave, i) for i, sid in enumerate(ids)}
    flechas = [f for f in (sub.get("flechas") or [])
               if f.get("tipo") in FLECHAS and f["de"] in por_id and f["a"] in por_id
               and f["de"] != f["a"]]
    flechas.sort(key=lambda f: _ORDEN_DE_TIPOS.index(f["tipo"]))
    tocados = {x for f in flechas for x in (f["de"], f["a"])}
    unidos = [i for i in ids if i in tocados]
    sueltos = [i for i in ids if i not in tocados]
    pares = [(f["de"], f["a"]) for f in flechas]

    def _tam(ancho: float) -> dict:
        return {i: (ancho, (altos or {}).get(i) or alto_estimado(por_id[i], ancho, con_motivo))
                for i in ids}

    ancho = ancho_fijo or _ancho_de_nodo(min(len(sueltos), por_fila))
    plan = None
    if unidos and ancho_fijo:
        plan = tz.trazar(unidos, pares, _tam(ancho))
    elif unidos:
        # Las capas no dependen del ancho de los nodos: se traza una vez para
        # saber cuántos lleva la más llena, y luego con el ancho que toca. Si
        # aun así no cabe en la página, se estrechan los nodos antes que
        # dejar que la figura entera se encoja; y si ni con los más estrechos
        # cabe, los trozos sueltos del grafo se ponen uno debajo de otro.
        def _el_que_cabe(trazar_con):
            plan = trazar_con(ANCHOS[0][1])
            ancho = _ancho_de_nodo(max([len(c) for c in plan.capas]
                                       + [min(len(sueltos), por_fila)]))
            candidatos = [a for _, a in ANCHOS if a <= ancho] + [ANCHO_MINIMO]
            for ancho in dict.fromkeys(candidatos):
                plan = trazar_con(ancho)
                if plan.ancho <= ANCHO_DE_PAGINA:
                    return plan, ancho, True
            return plan, ancho, False

        plan, ancho, cabe = _el_que_cabe(lambda a: tz.trazar(unidos, pares, _tam(a)))
        trozos = _componentes(unidos, pares)
        if not cabe and len(trozos) > 1:
            apilado, ancho_a, cabe_a = _el_que_cabe(lambda a: _apilados(trozos, pares, _tam(a)))
            if cabe_a or apilado.ancho < plan.ancho:
                plan, ancho = apilado, ancho_a
    tam = _tam(ancho)

    centro, alto_de = {}, {}
    y_base = 0.0
    if plan is not None:
        centro.update(plan.centro)
        alto_de.update(plan.alto_de_capa)
        y_base = min(b[1] for b in plan.caja.values())
    cuerpo, rotulo_de_sueltos = [], ""
    if sueltos:
        # Los que no tienen flechas con los demás van debajo, en filas, y se
        # dice: meterlos en el trazado los pondría en fila india a un lado.
        filas = [sueltos[i:i + por_fila] for i in range(0, len(sueltos), por_fila)]
        ancho_total = max(len(f) for f in filas) * (ancho + 0.6) - 0.6
        x_izq = max(0.0, ((plan.ancho if plan else ancho_total) - ancho_total) / 2)
        y = y_base
        if unidos:
            y -= 0.75
            rotulo_de_sueltos = (r"\node[rotulo de fila] at (%.3f,%.3f) "
                                 r"{Sin flechas del grafo con los demás nodos de la figura:};"
                                 % (x_izq, y))
            y -= 0.35
        for fila in filas:
            alto_fila = max(tam[s][1] for s in fila)
            y -= alto_fila / 2
            for j, s in enumerate(fila):
                centro[s] = (round(x_izq + ancho / 2 + j * (ancho + 0.6), 3), round(y, 3))
                alto_de[s] = alto_fila
            y -= alto_fila / 2 + 0.45

    cajas_plan = {}
    for sid in ids:
        n = por_id[sid]
        x, y = centro[sid]
        h = alto_de[sid]
        estilos = ["nodo", CLASES.get(n.get("clase"), CLASES["CONCEPTO"])[0],
                   PAPELES.get(n.get("papel"), PAPELES["requisito"])[0],
                   "text width=%.3fcm" % (ancho - 2 * _XSEP - _BORDE),
                   "minimum height=%.3fcm" % h]
        if n.get("sin_denotacion"):
            estilos.append("sin denotacion")
        cuerpo.append(r"\node[%s] (%s) at (%.3f,%.3f) {%s};"
                      % (", ".join(estilos), alias[sid], x, y, _rotulo(n, con_motivo)))
        cajas_plan[alias[sid]] = ((x - ancho / 2) * CM, (y - h / 2) * CM,
                                  (x + ancho / 2) * CM, (y + h / 2) * CM)
    rutas = []
    if plan is not None:
        for f, pts in zip(flechas, plan.rutas):
            cuerpo.append(r"\draw[%s] %s;" % (
                FLECHAS[f["tipo"]][0], " -- ".join("(%.3f,%.3f)" % p for p in pts)))
            rutas.append([(px * CM, py * CM) for px, py in pts])
    if rotulo_de_sueltos:
        cuerpo.append(rotulo_de_sueltos)
    cuerpo += [r"\cajadenodo{%s}{%s}" % (clave, alias[s]) for s in ids]

    tex = ("\\adjustbox{max width=\\linewidth}{%\n\\begin{tikzpicture}[x=1cm,y=1cm]\n"
           + "\n".join(cuerpo) + "\n\\end{tikzpicture}%\n}")
    return {
        "tex": tex, "clave": clave, "plan": cajas_plan, "rutas": rutas,
        "flechas": [(alias[f["de"]], alias[f["a"]]) for f in flechas],
        "alias": alias, "nodos": len(nodos), "unidos": len(unidos), "sueltos": len(sueltos),
        "papeles": list(dict.fromkeys(n.get("papel") for n in nodos if n.get("papel") in PAPELES)),
        "clases": list(dict.fromkeys(n.get("clase") for n in nodos if n.get("clase") in CLASES)),
        "tipos": [t for t in _ORDEN_DE_TIPOS if any(f["tipo"] == t for f in flechas)],
        "sin_denotacion": any(n.get("sin_denotacion") for n in nodos),
        "suben": plan is not None and any(
            r and r[0][1] < r[-1][1] for r in plan.rutas),
        "cruces_entre_flechas": plan.cruces_entre_flechas if plan else 0,
    }


def leyenda(fig: dict) -> str:
    """La leyenda de UNA figura: solo lo que aparece en ella."""
    partes = []
    for p in fig["papeles"]:
        estilo, dicho = PAPELES[p]
        partes.append(r"\muestra{%s}~%s" % (estilo, dicho))
    if fig.get("sin_denotacion"):
        partes.append(r"\muestra{papel palabras, sin denotacion}~borde a rayas: el nodo no "
                      "tiene constantes de Lean, así que Lean no puede confirmarlo ni "
                      "desmentirlo")
    if len(fig["clases"]) > 1:
        partes.append("clase del nodo: " + ", ".join(
            "%s (%s)" % (CLASES[c][1], CLASES[c][2]) for c in fig["clases"]))
    for t in fig["tipos"]:
        estilo, dicho = FLECHAS[t]
        partes.append(r"\muestraflecha{%s}~%s" % (estilo, dicho))
    if fig.get("suben"):
        partes.append("una flecha que sube cierra un ciclo: el grafo la tiene en ese sentido")
    return r"\\ ".join(partes)


# ═══════════════════════════════════════════════════════════════════════════
# LA COMPROBACIÓN, con las cajas que LaTeX compuso de verdad
# ═══════════════════════════════════════════════════════════════════════════
_CAJA = re.compile(r"^(\S+) (\S+) (-?[\d.]+)pt (-?[\d.]+)pt (-?[\d.]+)pt (-?[\d.]+)pt\s*$")


def leer_cajas(contenido: str) -> dict:
    """figura -> {nodo de TikZ: (x0, y0, x1, y1)}, en puntos, del fichero `.cajas`."""
    fuera: dict = {}
    for l in (contenido or "").splitlines():
        m = _CAJA.match(l.strip())
        if not m:
            continue
        x0, y0, x1, y1 = (float(m.group(i)) for i in (3, 4, 5, 6))
        fuera.setdefault(m.group(1), {})[m.group(2)] = (
            min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    return fuera


def comprobar(fig: dict, cajas_reales: dict, holgura: float = 1.5) -> dict:
    """Lo que está mal en una figura ya compuesta. Todo vacío es lo que tiene
    que salir.

        faltan        nodos cuya caja LaTeX no apuntó (la figura no se compuso)
        pisadas       pares de nodos cuyas cajas reales se solapan
        atravesadas   (flecha, nodo): la flecha entra en la caja real del nodo
        mas_altos     nodo -> alto real en cm, si salió más alto de lo previsto
    """
    reales = cajas_reales.get(fig["clave"]) or {}
    plan = fig["plan"]
    faltan = sorted(a for a in plan if a not in reales)
    de_alias = {a: sid for sid, a in fig["alias"].items()}
    mas_altos = {}
    for a, (x0, y0, x1, y1) in reales.items():
        if a not in plan:
            continue
        previsto = plan[a][3] - plan[a][1]
        if (y1 - y0) > previsto + holgura:
            mas_altos[de_alias[a]] = round((y1 - y0) / CM + 0.05, 3)
    pisadas = tz.cajas_solapadas(reales, margen=2.0)
    atravesadas = [(par, nodo) for _, par, nodo in
                   tz.cruces_con_cajas(fig["rutas"], fig["flechas"], reales, margen=holgura)]
    return {"faltan": faltan, "pisadas": pisadas, "atravesadas": atravesadas,
            "mas_altos": mas_altos}


def bien(resultado: dict) -> bool:
    return not (resultado["faltan"] or resultado["pisadas"] or resultado["atravesadas"]
                or resultado["mas_altos"])
