# -*- coding: utf-8 -*-
"""La multiplicidad declarada: Ehresmann sobre TODO el grafo, sin delgadez.

POR QUÉ EXISTE
--------------
`Complexificacion.lean` §8 demuestra que en una categoría delgada nada sube de
orden 1, y `ComplexificacionLibre.lean` que la complexificación libre (la de
pregavillas) tampoco: allí todo enlace entrante pasa por una componente, dos
descomposiciones del mismo objeto están conectadas y, por densidad, todo es
colímite de la base. La emergencia de Ehresmann no se construye: necesita
objetos MULTIFACÉTICOS, colímites de descomposiciones declaradas no conectadas,
y enlaces complejos que impidan aplanar (su teorema de reducción).

`MultiplicidadDeclarada.lean` da el puente: un cluster de P a Q es un morfismo
entre sus objetos libres, los clusters componen, y con ligaduras DECLARADAS
todo es un `MESData`. Este módulo calcula eso sobre el grafo.

LA CATEGORÍA K: TODO EL GRAFO
-----------------------------
Objetos: todos los nodos. Generadores: todas las aristas salvo las identidades,
de todos los tipos. Un morfismo a -> b es la FIRMA de un camino de a a b: la
sucesión de construcciones declaradas por las que pasa. Las aristas genéricas
no dejan rastro, así que dos caminos genéricos con los mismos extremos son el
mismo morfismo; los que pasan por construcciones distintas —H_*, H^*, los tres
funtores de grupos a anillos— no. Es la convención del proyecto para aristas
paralelas (`no_delgado.congruencia_automatica`) extendida a caminos: la
decisión 2 del 02-10-2026. Las etiquetas de capa —jerarquía, cobertura, las
costuras hacia tácticas— no son construcciones.

LAS DESCOMPOSICIONES DECLARADAS
-------------------------------
Las de cada orden (`nucleo/graph/ordenes.py`): los patrones que tienen al ápice
por colímite en el orden de estudio y en el de Lean. Sus enlaces distinguidos
son las aristas del MISMO orden entre sus componentes (decisión 1). Sin nodos
de área, que son pertenencia y no partes (decisión 3).

EL CLUSTER, COMO EN LEAN
------------------------
`Cluster P Q := Nonempty (ligar P ⟶ ligar Q)`: una clase de enlaces por
componente de P, compatible con los enlaces de P. Para cada componente P_i, los
elementos son los pares (j, firma) con firma ∈ Hom(P_i, Q_j); la clase es el
zigzag por los enlaces distinguidos de Q; y se busca una clase por componente
que respete los enlaces distinguidos de P: si d : P_i -> P_k, la clase de P_i
es la de P_k precompuesta con d.

EL ORDEN DE COMPLEJIDAD, CON EL TEOREMA DE REDUCCIÓN
----------------------------------------------------
Orden 0: sin descomposición declarada. Una descomposición D se APLANA (Ehresmann,
reducción de colímites iterados) si cada enlace distinguido de D es simple
respecto de descomposiciones de sus extremos —la trivial {x} para los de orden
0—: entonces el ápice es colímite de las componentes de esas descomposiciones y
no sube de nivel. Si algún enlace no es simple, D no se aplana y el ápice es de
orden 1 + máx(orden de sus componentes). El orden del ápice es el mínimo sobre
sus descomposiciones. Una descomposición sin enlaces se aplana siempre.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from functools import lru_cache
from typing import TYPE_CHECKING, Iterable, Optional

from nucleo.types import MorphismType

if TYPE_CHECKING:
    from nucleo.graph.category import SkillCategory

#: Etiquetas de `construccion` que son de CAPA, no matemática: no distinguen
#: caminos. Las costuras hacia tácticas empiezan por "tactica-".
ESTRUCTURALES = frozenset({"jerarquia", "cobertura", "curada-no-derivada"})
#: Tope de construcciones en una firma. Mientras ninguna construcción esté en
#: un ciclo del carcaj, ninguna firma lo alcanza. Si alguna lo está, los Hom
#: de K son infinitos y aquí se cortan: `truncado` lo dice, y
#: `scripts/emergencia_de_ehresmann.py` lo publica con cada declaración.
MAX_CONSTRUCCIONES = 4


def firma_de(m) -> tuple:
    """La firma de una arista: su construcción, si es una construcción."""
    c = (m.metadata or {}).get("construccion")
    if c is None or c in ESTRUCTURALES or str(c).startswith("tactica-"):
        return ()
    return (str(c),)


def es_area(graph, sid: str) -> bool:
    s = graph.get_skill(sid)
    return bool(s) and (s.metadata or {}).get("sort") == "AREA"


# ── la categoría K ─────────────────────────────────────────────────────────
class CategoriaDeFirmas:
    """K: los morfismos a -> b son las firmas de los caminos de a a b."""

    def __init__(self, graph: "SkillCategory"):
        self.graph = graph
        self.truncado = False
        self._salen: dict[str, list[tuple[str, tuple]]] = {}
        for m in graph.morphisms:
            if m.morphism_type == MorphismType.IDENTITY:
                continue
            self._salen.setdefault(m.source_id, []).append((m.target_id, firma_de(m)))
        self._cache: dict[str, dict[str, frozenset]] = {}

    def hom_desde(self, a: str) -> dict[str, frozenset]:
        """b -> conjunto de firmas de caminos a -> b (incluye la identidad en a)."""
        if a in self._cache:
            return self._cache[a]
        vistos = {(a, ())}
        pila = [(a, ())]
        while pila:
            x, w = pila.pop()
            for y, f in self._salen.get(x, ()):
                w2 = w + f
                if len(w2) > MAX_CONSTRUCCIONES:
                    self.truncado = True
                    continue
                if (y, w2) not in vistos:
                    vistos.add((y, w2))
                    pila.append((y, w2))
        out: dict[str, set] = {}
        for y, w in vistos:
            out.setdefault(y, set()).add(w)
        res = {y: frozenset(ws) for y, ws in out.items()}
        self._cache[a] = res
        return res

    def hom(self, a: str, b: str) -> frozenset:
        return self.hom_desde(a).get(b, frozenset())


# ── las descomposiciones declaradas ────────────────────────────────────────
@dataclass(frozen=True)
class Descomposicion:
    """Un patrón declarado: el ápice es su colímite en `orden`."""
    apice: str
    orden: str                 # "estudio" | "lean" | "hueco-estudio" | ...
    componentes: tuple         # ordenadas
    enlaces: tuple = ()        # ((i, k, firma), ...): índices en `componentes`

    def __repr__(self) -> str:
        return "%s = colim%s(%s)" % (self.apice, self.orden[:1], ", ".join(self.componentes))


def _enlaces_del_orden(graph, comps: tuple, tipos: frozenset) -> tuple:
    """Las aristas del orden entre componentes, como enlaces distinguidos."""
    idx = {c: i for i, c in enumerate(comps)}
    out = set()
    for c in comps:
        for m in graph.outgoing_morphisms(c):
            if (m.target_id in idx and m.target_id != c
                    and graph.en_orden(m, tipos)):
                out.add((idx[c], idx[m.target_id], firma_de(m)))
    return tuple(sorted(out))


def descomposiciones_declaradas(graph: "SkillCategory",
                                lecturas: Iterable[str] = ("estudio", "lean")):
    """(descomposiciones, apartadas_por_area): las de cada orden, sin áreas."""
    from nucleo.graph import ordenes
    from nucleo.graph.category import SkillCategory

    fuentes = {"estudio": (graph, SkillCategory.ORDER_MORPHISMS),
               "lean": (None, SkillCategory.LEAN_ORDER)}
    out, apartadas = [], 0
    for lec in lecturas:
        vista, tipos = fuentes[lec]
        if vista is None:
            vista = ordenes.vista_de_lean(graph)
        for comps, apice in ordenes.colimites(vista):
            if any(es_area(graph, c) for c in comps) or len(comps) < 2:
                apartadas += 1
                continue
            out.append(Descomposicion(apice, lec, tuple(comps),
                                      _enlaces_del_orden(graph, tuple(comps), tipos)))
    return out, apartadas


def descomposiciones_por_predecesores(graph: "SkillCategory", estudio: str = "solo-STUDY"):
    """La otra declaración: cada concepto es colímite de sus predecesores en cada
    lectura, con las aristas de esa lectura entre ellos como enlaces distinguidos.

    Lean: los predecesores por DEPENDENCY y SPECIALIZATION. Estudio: los que
    llegan por STUDY (`estudio="solo-STUDY"`) o todo el orden de estudio
    (`estudio="orden"`). Sin áreas, y con dos componentes al menos.
    """
    from nucleo.graph.category import SkillCategory
    T_LEAN = SkillCategory.LEAN_ORDER
    out = []
    for s in graph.skills:
        c = s.id
        if (s.metadata or {}).get("sort", "CONCEPTO") != "CONCEPTO":
            continue
        lean = sorted({m.source_id for m in graph.incoming_morphisms(c)
                       if m.morphism_type in T_LEAN and m.source_id != c
                       and not es_area(graph, m.source_id)})
        if estudio == "orden":
            est = sorted(x for x in graph.prerrequisitos_de_estudio(c) if not es_area(graph, x))
        else:
            est = sorted({m.source_id for m in graph.incoming_morphisms(c)
                          if m.morphism_type == MorphismType.STUDY and m.source_id != c
                          and not es_area(graph, m.source_id)})
        for lec, comps, tipos in (("lean", lean, T_LEAN),
                                  ("estudio", est, SkillCategory.ORDER_MORPHISMS)):
            if len(comps) >= 2:
                out.append(Descomposicion(c, lec, tuple(comps),
                                          _enlaces_del_orden(graph, tuple(comps), tipos)))
    return out


def huecos_declarables(graph: "SkillCategory", lecturas=("estudio", "lean")):
    """Los patrones con co-conos y sin colímite de cada orden: lo que la
    complexificación liga. Sin áreas, con sus enlaces del orden."""
    from nucleo.graph import ordenes
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.complexity import build_hierarchy_to_fixpoint
    from nucleo.mes.patterns import ColimitBuilder, PatternManager

    out = []
    for lec in lecturas:
        vista = (ordenes._copia(graph, SkillCategory) if lec == "estudio"
                 else ordenes.vista_de_lean(graph))
        tipos = type(vista).ORDER_MORPHISMS
        pm = PatternManager()
        cb = ColimitBuilder(pm)
        _cn, gaps = build_hierarchy_to_fixpoint(vista, pm, cb)
        vistos = set()
        for h in gaps:
            comps = tuple(sorted(h.component_ids))
            if comps in vistos or any(es_area(graph, c) for c in comps) or len(comps) < 2:
                continue
            vistos.add(comps)
            out.append(Descomposicion("η(%s)" % ", ".join(comps), "hueco-" + lec, comps,
                                      _enlaces_del_orden(graph, comps, tipos)))
    return out


# ── el cluster ─────────────────────────────────────────────────────────────
class _Clases:
    """Los elementos (j, firma) de colim_j Hom(P_i, Q_j) y su partición en clases."""

    def __init__(self, K: CategoriaDeFirmas, x: str, Q: Descomposicion):
        self.elems = [(j, w) for j, qj in enumerate(Q.componentes)
                      for w in sorted(K.hom(x, qj))]
        idx = {e: n for n, e in enumerate(self.elems)}
        padre = list(range(len(self.elems)))

        def raiz(n):
            while padre[n] != n:
                padre[n] = padre[padre[n]]
                n = padre[n]
            return n

        # zigzag por los enlaces distinguidos de Q: (j, w) ~ (l, w + e)
        for j, w in self.elems:
            for (a, b, f) in Q.enlaces:
                if a == j and (b, w + f) in idx:
                    ra, rb = raiz(idx[(j, w)]), raiz(idx[(b, w + f)])
                    if ra != rb:
                        padre[ra] = rb
        self.clase = {e: raiz(n) for e, n in idx.items()}
        self.clases = sorted(set(self.clase.values()))

    def vacio(self) -> bool:
        return not self.elems


def hay_cluster(K: CategoriaDeFirmas, P: Descomposicion, Q: Descomposicion,
                limite: int = 200000) -> bool:
    """`MultiplicidadDeclarada.Cluster P Q`: una clase por componente de P,
    compatible con los enlaces distinguidos de P."""
    cl = [_Clases(K, x, Q) for x in P.componentes]
    if any(c.vacio() for c in cl):
        return False          # `sin_cluster_si_no_llega`
    if not P.enlaces:
        return True           # patrón discreto: cualquier elección vale

    def imagen(d, k_clase_elem):
        """Clase en P_i de (j, s + w), con (j, w) un representante en P_k."""
        i, _k, s = d
        j, w = k_clase_elem
        e = (j, s + w)
        return cl[i].clase.get(e)

    # representantes de cada clase de cada componente
    reps = []
    for c in cl:
        r = {}
        for e in c.elems:
            r.setdefault(c.clase[e], e)
        reps.append(r)
    opciones = [list(c.clases) for c in cl]
    # Solo se enumeran las componentes que toca algún enlace distinguido. Las
    # demás no restringen nada y cualquier clase suya vale —ninguna está
    # vacía, se comprobó arriba—, así que el predicado es el mismo. Antes se
    # enumeraban todas: en el nulo de `emergencia_de_ehresmann` una réplica
    # pidió 211 680 combinaciones para un patrón de tres componentes cuyo
    # único enlace toca dos, y la medición entera abortaba.
    implicadas = sorted({i for i, _k, _s in P.enlaces} | {k for _i, k, _s in P.enlaces})
    pos = {x: n for n, x in enumerate(implicadas)}
    n = 1
    for x in implicadas:
        n *= len(opciones[x])
    if n > limite:
        raise ValueError("demasiadas combinaciones para decidir el cluster: %d" % n)
    for eleccion in itertools.product(*(opciones[x] for x in implicadas)):
        ok = True
        for d in P.enlaces:
            i, k, _s = d
            if imagen(d, reps[k][eleccion[pos[k]]]) != eleccion[pos[i]]:
                ok = False
                break
        if ok:
            return True
    return False


# ── el análisis de Ehresmann ───────────────────────────────────────────────
@dataclass
class Analisis:
    descomposiciones: list
    multifaceticos: dict = field(default_factory=dict)   # b -> [(Q, Q')]
    simples: set = field(default_factory=set)            # (a, b)
    complejos: list = field(default_factory=list)        # (a, b, c, P, Q, Q', R)
    orden: dict = field(default_factory=dict)            # ápice -> orden
    #: ápice -> [(descomposición que no aplana, enlaces que la bloquean,
    #:            si alguno de ellos es complejo)]
    irreducibles: dict = field(default_factory=dict)
    #: los EMERGENTES de Ehresmann: orden >= 2 porque un enlace COMPLEJO
    #: impide aplanar su descomposición de orden mínimo. Un orden alto que
    #: bloquea un enlace que no es simple ni complejo —que ninguna
    #: descomposición declarada explica— no es emergencia: es estructura que
    #: falta declarar, y va en `bloqueados_sin_explicar`.
    emergentes: dict = field(default_factory=dict)
    bloqueados_sin_explicar: dict = field(default_factory=dict)
    truncado: bool = False


def analizar(graph: "SkillCategory", descomposiciones: list,
             K: Optional[CategoriaDeFirmas] = None) -> Analisis:
    K = K or CategoriaDeFirmas(graph)
    por_apice: dict[str, list] = {}
    for D in descomposiciones:
        por_apice.setdefault(D.apice, []).append(D)

    @lru_cache(maxsize=None)
    def cluster(P, Q):
        return hay_cluster(K, P, Q)

    an = Analisis(descomposiciones=descomposiciones)

    # el Principio de Multiplicidad: dos descomposiciones del mismo objeto sin
    # cluster de una a la otra (`EhresmannLinks.PrincipioDeMultiplicidad`)
    for b, ds in por_apice.items():
        pares = [(Q, Q2) for Q in ds for Q2 in ds if Q != Q2 and not cluster(Q, Q2)]
        if pares:
            an.multifaceticos[b] = pares

    # enlaces simples entre ápices declarados (`EhresmannLinks.EsSimple`)
    apices = sorted(por_apice)
    for a in apices:
        for b in apices:
            if a != b and any(cluster(P, Q) for P in por_apice[a] for Q in por_apice[b]):
                an.simples.add((a, b))

    # enlaces complejos: compuestos de simples por descomposiciones no
    # conectadas de un objeto multifacético, que no son simples
    for b, pares in an.multifaceticos.items():
        for Q, Q2 in pares:
            for a in apices:
                if a == b:
                    continue
                Ps = [P for P in por_apice[a] if cluster(P, Q)]
                if not Ps:
                    continue
                for c in apices:
                    if c in (a, b):
                        continue
                    Rs = [R for R in por_apice[c] if cluster(Q2, R)]
                    if Rs and (a, c) not in an.simples:
                        an.complejos.append((a, b, c, Ps[0], Q, Q2, Rs[0]))

    # el orden de complejidad, con el teorema de reducción
    def decomps(x):
        return por_apice.get(x, [])

    def trivial(x):
        return Descomposicion(x, "trivial", (x,), ())

    orden: dict[str, int] = {}
    complejo_par = {(t[0], t[2]) for t in an.complejos}
    candidatos: dict[str, list] = {}       # x -> [(cand, bloqueada, por_complejo)]

    def ord_(x, pila=()):
        if x in orden:
            return orden[x]
        if x in pila or not decomps(x):
            return 0
        mejor = None
        for D in decomps(x):
            hijos = [ord_(c, pila + (x,)) for c in D.componentes]
            m = max(hijos)
            if m == 0:
                cand = 1
            else:
                # ¿se aplana? cada enlace distinguido, simple respecto de
                # descomposiciones de sus extremos (la trivial para orden 0)
                opciones = [decomps(c) if hijos[n] > 0 else [trivial(c)]
                            for n, c in enumerate(D.componentes)]
                aplana = None
                for elec in itertools.product(*opciones):
                    if all(cluster(elec[i], elec[k]) for i, k, _f in D.enlaces):
                        prof = max((max((ord_(cc, pila + (x,)) for cc in E.componentes),
                                        default=0) if E.orden != "trivial" else 0)
                                   for E in elec)
                        cand_e = 1 + prof
                        aplana = cand_e if aplana is None else min(aplana, cand_e)
                if aplana is not None:
                    cand = aplana
                    candidatos.setdefault(x, []).append((cand, False, False))
                else:
                    cand = 1 + m
                    # los enlaces que no son simples para NINGUNA elección
                    bloqueos = [(D.componentes[i], D.componentes[k])
                                for i, k, _f in D.enlaces
                                if not any(cluster(Ei, Ek) for Ei in opciones[i]
                                           for Ek in opciones[k])]
                    por_complejo = any(p in complejo_par for p in bloqueos)
                    an.irreducibles.setdefault(x, []).append((D, bloqueos, por_complejo))
                    candidatos.setdefault(x, []).append((cand, True, por_complejo))
            if m == 0:
                candidatos.setdefault(x, []).append((cand, False, False))
            mejor = cand if mejor is None else min(mejor, cand)
        orden[x] = mejor
        return mejor

    for x in apices:
        ord_(x)
    an.orden = orden
    # emergente: orden >= 2 y TODA descomposición de orden mínimo está
    # bloqueada por un enlace complejo
    for x, o in orden.items():
        if o < 2:
            continue
        minimas = [c for c in candidatos.get(x, []) if c[0] == o]
        if minimas and all(bloq and comp for _c, bloq, comp in minimas):
            an.emergentes[x] = o
        else:
            an.bloqueados_sin_explicar[x] = o
    an.truncado = K.truncado
    return an
