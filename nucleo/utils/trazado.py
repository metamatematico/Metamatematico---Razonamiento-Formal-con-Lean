# -*- coding: utf-8 -*-
"""Trazado por capas de un grafo pequeño, hecho para que nada se pise.

POR QUÉ NO EL DE TIKZ (14-11-2026)
----------------------------------
`layered layout` de TikZ coloca bien los nodos, pero dibuja cada flecha larga
con UN punto por capa, en el centro de la capa. El tramo que sale de ese punto
hacia la capa siguiente es una diagonal que empieza a media altura de los
nodos vecinos, y si el destino queda lejos les corta la esquina por detrás.
Pasó en una consulta real de teoría de grupos: la flecha de «Área · Álgebra» a
«Acciones de grupos» pasaba por debajo de «Teoría de grupos».

QUÉ SE GARANTIZA AQUÍ, Y POR QUÉ
--------------------------------
1. **Dos nodos no se pisan.** En una capa, dos cajas vecinas guardan al menos
   `sep_x` entre sus bordes; dos capas, al menos `sep_y`.

2. **Una flecha no pasa por un nodo que no es suyo.** Una flecha solo hace dos
   cosas: cruzar el pasillo vacío que hay entre dos capas —donde no hay
   ninguna caja—, o atravesar una capa EN VERTICAL, de arriba abajo de la
   banda, por un carril propio que guarda `aire` con las cajas de al lado.
   Nunca sale en diagonal desde dentro de una banda.

3. **Dos flechas no van una encima de otra.** Cada flecha tiene su propio
   punto de salida y de llegada en el borde de cada nodo, y su propio carril
   si atraviesa capas; dos flechas entre los mismos dos nodos salen paralelas.

Que dos flechas se CRUCEN en un pasillo no se puede evitar siempre —hay
grafos que no son planos—; se reduce ordenando cada capa (baricentro y
trasposiciones). `cruces_con_cajas` y `cajas_solapadas` comprueban los puntos
1 y 2 sobre unas cajas dadas, y el informe las pasa con las cajas que LaTeX
midió de verdad antes de dar por bueno un dibujo.

Las medidas son en centímetros. El eje y crece hacia arriba, como en TikZ: la
primera capa está en y = 0 y las demás por debajo.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Trazado:
    centro: dict = field(default_factory=dict)     # nodo -> (x, y)
    caja: dict = field(default_factory=dict)       # nodo -> (x0, y0, x1, y1)
    alto_de_capa: dict = field(default_factory=dict)   # nodo -> alto de su banda
    rutas: list = field(default_factory=list)      # una lista de puntos por flecha
    capas: list = field(default_factory=list)      # los nodos de cada capa, en orden
    ancho: float = 0.0
    alto: float = 0.0
    cruces_entre_flechas: int = 0


def _isotonica(deseos: list, pesos: list) -> list:
    """La sucesión no decreciente más cercana a `deseos` (mínimos cuadrados
    con pesos): el algoritmo de los violadores adyacentes."""
    bloques = []                                   # [suma ponderada, peso, cuántos]
    for d, w in zip(deseos, pesos):
        bloques.append([d * w, w, 1])
        while len(bloques) > 1 and (bloques[-2][0] / bloques[-2][1]
                                    > bloques[-1][0] / bloques[-1][1]):
            s, w2, k = bloques.pop()
            bloques[-1][0] += s
            bloques[-1][1] += w2
            bloques[-1][2] += k
    fuera = []
    for s, w, k in bloques:
        fuera.extend([s / w] * k)
    return fuera


def _cruces(capas: list, arriba: dict) -> int:
    """Cuántas veces se cruzan los tramos entre capas vecinas."""
    total = 0
    for i in range(1, len(capas)):
        pos = {x: j for j, x in enumerate(capas[i - 1])}
        tramos = []
        for j, x in enumerate(capas[i]):
            for u in arriba.get(x, ()):
                tramos.append((pos[u], j))
        tramos.sort()
        for a in range(len(tramos)):
            for b in range(a + 1, len(tramos)):
                if tramos[a][0] < tramos[b][0] and tramos[a][1] > tramos[b][1]:
                    total += 1
    return total


def trazar(ids: list, flechas: list, tam: dict, sep_x: float = 0.6,
           sep_y: float = 1.15, aire: float = 0.42) -> Trazado:
    """Coloca `ids` por capas y da el camino de cada flecha.

        ids      los nodos, en el orden en que se prefieren de izquierda a derecha
        flechas  pares (origen, destino); puede haber varias entre los mismos
                 dos nodos y en los dos sentidos
        tam      nodo -> (ancho, alto)

    Las flechas apuntan hacia abajo salvo las que cierran un ciclo, que suben.
    `Trazado.rutas[k]` es el camino de `flechas[k]`, del origen al destino.
    """
    ids = list(dict.fromkeys(ids))
    t = Trazado()
    if not ids:
        return t
    flechas = [(u, v) for u, v in flechas]
    validas = [k for k, (u, v) in enumerate(flechas) if u != v and u in tam and v in tam]

    # ── 1 · sin ciclos: las flechas que vuelven se trazan al revés ────────
    sal = {i: [] for i in ids}
    for k in validas:
        u, v = flechas[k]
        if v not in sal[u]:
            sal[u].append(v)
    color, atras = {}, set()
    for raiz in ids:
        if color.get(raiz):
            continue
        pila = [(raiz, iter(sal[raiz]))]
        color[raiz] = 1
        while pila:
            u, it = pila[-1]
            for v in it:
                if not color.get(v):
                    color[v] = 1
                    pila.append((v, iter(sal[v])))
                    break
                if color[v] == 1:
                    atras.add((u, v))
            else:
                color[u] = 2
                pila.pop()
    orientada = {}                                 # k -> (de arriba, de abajo, invertida)
    for k in validas:
        u, v = flechas[k]
        orientada[k] = (v, u, True) if (u, v) in atras else (u, v, False)

    # ── 2 · capas: camino más largo, y luego se baja lo que se pueda ──────
    pred = {i: set() for i in ids}
    succ = {i: set() for i in ids}
    for a, b, _ in orientada.values():
        pred[b].add(a)
        succ[a].add(b)
    grado = {i: len(pred[i]) for i in ids}
    cola = [i for i in ids if not grado[i]]
    topo = []
    while cola:
        u = cola.pop(0)
        topo.append(u)
        for v in ids:
            if v in succ[u]:
                grado[v] -= 1
                if not grado[v]:
                    cola.append(v)
    capa = {}
    for v in topo:
        capa[v] = max((capa[u] + 1 for u in pred[v]), default=0)
    for v in reversed(topo):
        if succ[v]:
            destino = min(capa[s] for s in succ[v]) - 1
            if destino > capa[v]:
                capa[v] = destino
    niveles = sorted(set(capa.values()))
    capa = {v: niveles.index(c) for v, c in capa.items()}
    n_capas = len(niveles)

    # ── 3 · una flecha que salta capas pasa por un carril en cada una ─────
    capas = [[] for _ in range(n_capas)]
    for v in ids:
        capas[capa[v]].append(v)
    cadena = {}                                    # k -> [arriba, carriles…, abajo]
    arriba = {}                                    # elemento -> los de la capa de encima
    abajo = {}
    for k in validas:
        a, b, _ = orientada[k]
        eslabones = [a]
        for c in range(capa[a] + 1, capa[b]):
            d = ("~", k, c)
            capas[c].append(d)
            eslabones.append(d)
        eslabones.append(b)
        cadena[k] = eslabones
        for p, q in zip(eslabones, eslabones[1:]):
            abajo.setdefault(p, []).append(q)
            arriba.setdefault(q, []).append(p)

    def _es_carril(x) -> bool:
        return isinstance(x, tuple)

    # ── 4 · el orden dentro de cada capa: baricentro y trasposiciones ─────
    def _ordena(i: int, vecinos: dict, ref: int) -> None:
        pos = {x: j for j, x in enumerate(capas[ref])}
        con, huecos = [], []
        for j, x in enumerate(capas[i]):
            vs = vecinos.get(x)
            if vs:
                con.append((sum(pos[v] for v in vs) / len(vs), j, x))
                huecos.append(j)
        con.sort(key=lambda z: (z[0], z[1]))
        nueva = list(capas[i])
        for j, (_, _, x) in zip(huecos, con):
            nueva[j] = x
        capas[i] = nueva

    mejor = ([list(c) for c in capas], _cruces(capas, arriba))
    for _ in range(12):
        if not mejor[1]:
            break
        for i in range(1, n_capas):
            _ordena(i, arriba, i - 1)
        for i in range(n_capas - 2, -1, -1):
            _ordena(i, abajo, i + 1)
        c = _cruces(capas, arriba)
        if c < mejor[1]:
            mejor = ([list(x) for x in capas], c)
    capas = [list(c) for c in mejor[0]]
    mejora = bool(mejor[1])
    vueltas = 0
    while mejora and vueltas < 20:
        mejora = False
        vueltas += 1
        actual = _cruces(capas, arriba)
        for i in range(n_capas):
            for j in range(len(capas[i]) - 1):
                capas[i][j], capas[i][j + 1] = capas[i][j + 1], capas[i][j]
                c = _cruces(capas, arriba)
                if c < actual:
                    actual, mejora = c, True
                else:
                    capas[i][j], capas[i][j + 1] = capas[i][j + 1], capas[i][j]
    t.cruces_entre_flechas = _cruces(capas, arriba)

    # ── 5 · la x de cada elemento ─────────────────────────────────────────
    def _ancho(x) -> float:
        return 0.0 if _es_carril(x) else tam[x][0]

    def _hueco(a, b) -> float:
        if _es_carril(a) and _es_carril(b):
            return aire * 0.8
        if _es_carril(a) or _es_carril(b):
            return aire
        return sep_x

    desfase = []                                   # distancia mínima acumulada, por capa
    for c in capas:
        s = [0.0]
        for a, b in zip(c, c[1:]):
            s.append(s[-1] + _ancho(a) / 2 + _ancho(b) / 2 + _hueco(a, b))
        desfase.append(s)
    x = {}
    for c, s in zip(capas, desfase):
        medio = s[-1] / 2
        for e, d in zip(c, s):
            x[e] = d - medio

    def _peso(e, vecinos) -> float:
        if _es_carril(e):
            return 8.0 if any(_es_carril(v) for v in vecinos) else 4.0
        return 1.0

    def _acerca(i: int, fuentes: tuple) -> None:
        c, s = capas[i], desfase[i]
        deseos, pesos = [], []
        for e, d in zip(c, s):
            vs = [v for f in fuentes for v in f.get(e, ())]
            deseo = sum(x[v] for v in vs) / len(vs) if vs else x[e]
            deseos.append(deseo - d)
            pesos.append(_peso(e, vs) if vs else 0.2)
        for e, d, y in zip(c, s, _isotonica(deseos, pesos)):
            x[e] = y + d

    for _ in range(10):
        for i in range(1, n_capas):
            _acerca(i, (arriba,))
        for i in range(n_capas - 2, -1, -1):
            _acerca(i, (abajo,))
    for _ in range(6):
        for i in range(n_capas):
            _acerca(i, (arriba, abajo))

    # Una flecha que atraviesa varias capas baja RECTA si cabe: sus carriles
    # se ponen todos en la misma x, la más cercana a donde ya estaban que
    # respete el aire con los vecinos de cada capa. Si no hay una x que valga
    # para todas las capas, se deja como está (hará un quiebro, sin pisar nada).
    for _ in range(2):
        for k, es in cadena.items():
            carriles = es[1:-1]
            if len(carriles) < 2:
                continue
            lo, hi = float("-inf"), float("inf")
            for d in carriles:
                fila = capas[d[2]]
                j = fila.index(d)
                if j > 0:
                    v = fila[j - 1]
                    lo = max(lo, x[v] + _ancho(v) / 2 + _hueco(v, d))
                if j < len(fila) - 1:
                    v = fila[j + 1]
                    hi = min(hi, x[v] - _ancho(v) / 2 - _hueco(d, v))
            if lo <= hi:
                medio = sum(x[d] for d in carriles) / len(carriles)
                recta = min(max(medio, lo), hi)
                for d in carriles:
                    x[d] = recta

    izquierda = min(x[e] - _ancho(e) / 2 for c in capas for e in c)
    for e in x:
        x[e] -= izquierda

    # ── 6 · la y de cada capa: más pasillo cuanto más tendida va una flecha
    alto = [max(tam[e][1] for e in c if not _es_carril(e)) for c in capas]
    y = [0.0]
    for i in range(1, n_capas):
        tendido = max((abs(x[e] - x[u]) for e in capas[i] for u in arriba.get(e, ())),
                      default=0.0)
        pasillo = max(sep_y, min(2.6, 0.2 * tendido + 0.5))
        y.append(y[-1] - alto[i - 1] / 2 - pasillo - alto[i] / 2)

    # ── 7 · un punto de salida y uno de llegada por flecha y por nodo ─────
    def _puertos(lado: dict) -> dict:
        """(nodo, k) -> x del punto donde la flecha k toca al nodo."""
        fuera = {}
        for v, lista in lado.items():
            lista.sort(key=lambda z: (z[1], z[0]))
            n = len(lista)
            paso = min(0.42, (tam[v][0] - 0.9) / (n - 1)) if n > 1 else 0.0
            paso = max(paso, 0.0)
            for j, (k, _) in enumerate(lista):
                fuera[(v, k)] = x[v] + (j - (n - 1) / 2) * paso
        return fuera

    salen, llegan = {}, {}
    for k, es in cadena.items():
        salen.setdefault(es[0], []).append((k, x[es[1]]))
        llegan.setdefault(es[-1], []).append((k, x[es[-2]]))
    p_sal, p_lle = _puertos(salen), _puertos(llegan)

    rutas = [[] for _ in flechas]
    for k, es in cadena.items():
        a, b = es[0], es[-1]
        pts = [(p_sal[(a, k)], y[capa[a]] - alto[capa[a]] / 2)]
        for d in es[1:-1]:
            c = d[2]
            pts.append((x[d], y[c] + alto[c] / 2))
            pts.append((x[d], y[c] - alto[c] / 2))
        pts.append((p_lle[(b, k)], y[capa[b]] + alto[capa[b]] / 2))
        if orientada[k][2]:
            pts.reverse()
        rutas[k] = [(round(px, 3), round(py, 3)) for px, py in pts]

    for i, c in enumerate(capas):
        for e in c:
            if _es_carril(e):
                continue
            w = tam[e][0]
            t.centro[e] = (round(x[e], 3), round(y[i], 3))
            t.alto_de_capa[e] = alto[i]
            t.caja[e] = (x[e] - w / 2, y[i] - alto[i] / 2, x[e] + w / 2, y[i] + alto[i] / 2)
    t.rutas = rutas
    t.capas = [[e for e in c if not _es_carril(e)] for c in capas]
    t.ancho = max(b[2] for b in t.caja.values())
    t.alto = -min(b[1] for b in t.caja.values()) + alto[0] / 2
    return t


# ═══════════════════════════════════════════════════════════════════════════
# LAS COMPROBACIONES
# ═══════════════════════════════════════════════════════════════════════════
def cajas_solapadas(cajas: dict, margen: float = 0.0) -> list:
    """Los pares de nodos cuyas cajas se tocan o se pisan. Tiene que salir vacía."""
    fuera, nombres = [], sorted(cajas, key=str)
    for i, a in enumerate(nombres):
        ax0, ay0, ax1, ay1 = cajas[a]
        for b in nombres[i + 1:]:
            bx0, by0, bx1, by1 = cajas[b]
            if (ax0 < bx1 + margen and bx0 < ax1 + margen
                    and ay0 < by1 + margen and by0 < ay1 + margen):
                fuera.append((a, b))
    return fuera


def _corta(p, q, caja, margen: float) -> bool:
    """¿El segmento p–q entra en la caja (encogida `margen` por cada lado)?"""
    x0, y0, x1, y1 = caja
    x0, y0, x1, y1 = x0 + margen, y0 + margen, x1 - margen, y1 - margen
    if x0 >= x1 or y0 >= y1:
        return False
    (ax, ay), (bx, by) = p, q
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for d, lo, hi, a in ((dx, x0, x1, ax), (dy, y0, y1, ay)):
        if abs(d) < 1e-12:
            if a <= lo or a >= hi:
                return False
            continue
        ta, tb = (lo - a) / d, (hi - a) / d
        if ta > tb:
            ta, tb = tb, ta
        t0, t1 = max(t0, ta), min(t1, tb)
        if t0 >= t1:
            return False
    return True


def cruces_con_cajas(rutas: list, flechas: list, cajas: dict,
                     margen: float = 0.02) -> list:
    """Las flechas que pasan por dentro de alguna caja. Tiene que salir vacía.

    Se mira cada tramo contra TODAS las cajas, también las de sus dos
    extremos: una flecha toca el borde de su origen y de su destino, y nada
    más. `margen` es lo que se perdona en el borde (redondeo y grosor de línea).
    """
    fuera = []
    for k, pts in enumerate(rutas):
        if not pts:
            continue
        for nodo, caja in cajas.items():
            if any(_corta(p, q, caja, margen) for p, q in zip(pts, pts[1:])):
                fuera.append((k, flechas[k], nodo))
    return fuera
