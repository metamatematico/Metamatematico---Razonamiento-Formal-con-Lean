# -*- coding: utf-8 -*-
"""Viajar entre áreas: el concepto de otra área que sostiene a uno dado.

QUE ES UN VIAJE
---------------
Estás en `probability-theory`, que vive en el área `Probability`. La base
directa dice que `Analysis ≼ Probability` —una flecha del grafo va del análisis
a la probabilidad—. Viajar es responder: ¿QUÉ concepto de análisis sostiene a
éste? La respuesta es el MAYOR concepto de `Analysis` que está por debajo —una
cadena de flechas del grafo lo une a `probability-theory`— y que domina a los
demás candidatos; aquí, `real-analysis`.

SALVO EN 18 CASOS, NO ES EL LEVANTAMIENTO CARTESIANO DE LEAN (11-12-2026).
`EsCartesiano` (`MetamathProver/CategoryFoundations/Fibracion.lean`) habla de
un π monótono entre preórdenes, y la base directa no lo es: no es transitiva
—hay ternas a → b → c sin a → c— y π no es monótona hacia ella. Por eso aquí
la condición universal mira solo las áreas con flecha directa hacia el
destino, y es más floja que la de Lean. Con la base cerrada, que sí es un
preorden, el mismo `levantar` da el mismo soporte en 18 de los 161 viajes:
los 18 de la fibración, todos desde NumberTheory y Computability, las dos
áreas fuera de la componente de 21. Llevan `cartesiano` en `data/viajes.json`,
y solo para ellos valen `reindexado_monotono` —cada flecha de la base induce
una aplicación fibra(b) → fibra(b') que conserva el orden— y
`reindexado_compuesto`. En los otros 143, como en `probability-theory`, el
soporte está por debajo en el orden del grafo, pero con la base cerrada no hay
levantamiento —en 141 el mayor de los candidatos vive en el área de partida, y
en 2 ninguno domina—, y ningún teorema lo respalda como tal.

POR QUE ESTE MODULO NO SUPONE QUE PI SEA UNA FIBRACION
------------------------------------------------------
No lo es, y no puede serlo. Está medido (11-12-2026, `data/fibracion_del_grafo.json`
y `data/viajes.json`), y contra el azar se compara en los pares NO MUTUOS, los
únicos donde un levantamiento es posible con el orden de π, que no tiene
ciclos (ver `Cobertura` y `orden_de_pi`). El azar, con 200 barajas de las
áreas y a igualdad de población, en `scripts/nulo_estratificado.py`:

                                    todos los pares         no mutuos   nulo     a igualdad
    base cerrada transitivamente     18 de 7 032  0,26 %    2,2 %      4,3 %    0,15x - 0,56x
    base directa                    161 de 1 694  9,5 %    13,4 %      7,6 %    1,7x - 2,1x

Ninguna de las dos filas establece nada frente al azar: la dirección es
estable en tres tandas de 200 barajas, pero la regla del script —intervalo y
permutación a la vez en cada estandarización, todas de acuerdo, y las tres
tandas— no la confirma, y los p frente a las barajas rondan el 2,5 % por
cola. En la segunda, además, el exceso lo ponen enteras dos áreas de llegada:
SetTheory recibe 46 viajes donde el azar daría 6,2, y OrderTheory 31 donde
daría 5,1; sin ellas, 84 contra 84,3. En bruto saldría 4,19x, pero el nulo
bruto (2,27 %) es bajo porque al barajar las áreas tres de cada cuatro pares
salen mutuos, y en un par mutuo no hay viaje. Los 820 pares no mutuos de la
primera salen todos de NumberTheory y Computability, y los de las barajas, de
otras áreas: por eso se compara a igualdad de población. (Con las cinco
barajas de `viajes_del_grafo.py` y `fibracion_del_grafo.py` salían 1,46x y
0,53x: cinco barajas no bastan para la media del azar.)

(Antes, sin separar los mutuos: 1,1x a mano; 0,91x y 1,45x medidos el
29-09-2026, y 1,33x hasta el 11-12-2026. La subida de la tasa al no cerrar la
base era casi toda artefacto de achicar el denominador, no estructura.)

(29-09-2026. Ese 6,8 % iba escrito a mano en `viajes_del_grafo.py` y nadie lo
volvio a medir. Medido ahora, con la misma baraja que la fibracion: antes de la
tanda 2, 108 de 1 439 contra un nulo del 8,3 % —0,91x, POR DEBAJO del azar—;
despues, 166 de 1 651 contra un 7,0 % —1,45x—. La subida la dan `sets`, que
sostiene 39 viajes hacia SetTheory, y la puerta `area-ordertheory`, que al
colgar de ella `partial-orders` sostiene 31 hacia OrderTheory. Y se pierden
12, casi todos hacia Topology: no por falta de soporte, sino porque ahora hay
siete u ocho candidatos por debajo y ninguno domina.)

Y no se arregla añadiendo morfismos: `scripts/base_no_es_un_orden.py` demuestra
que la clausura transitiva es monótona, así que una arista nueva sólo puede
AÑADIR relaciones a la base, y las áreas ya forman una componente fuertemente
conexa de 21 de 23. Exigir que TODO objeto de cualquiera de esas áreas se
levante a cualquier otra es matemática falsa: no todo concepto de álgebra
depende de uno de probabilidad.

LO QUE SI HAY, Y ES LO QUE ESTE MODULO SIRVE. Los 161 viajes, cada uno con
su soporte por debajo en el orden del grafo —un camino de flechas de orden,
no un certificado de Lean—; los cartesianos, marcados:

    probability-theory   [Probability]   <- Analysis  =  real-analysis
    descriptive-set-th.  [SetTheory]     <- Topology  =  point-set-topology
    analytic-number-th.  [NumberTheory]  <- Analysis  =  complex-analysis  (cartesiano)
    algebraic-number-th. [NumberTheory]  <- Algebra   =  field-theory      (cartesiano)

(Hasta el 11-12-2026 la lista traía también `derived-category ← Topology =
algebraic-topology` y `differential-topology ← Geometry =
differential-geometry`. Algebra y Topology, y Topology y Geometry, son áreas
MUTUAS en la base directa —hay flechas en los dos sentidos—, y un
levantamiento cartesiano de un isomorfismo de la base tiene que ser un
isomorfismo arriba: en un orden parcial, el propio `e`, que vive en otra
fibra (`sin_cartesiano_en_un_par_mutuo`, en Fibracion.lean). No existen; se
contaban porque `levantar` dejaba fuera a `e`.)

Así que el viaje no es una capacidad general: es un conjunto concreto de
traslados reales. Este módulo los hace CONSULTABLES en vez de dejarlos en un
informe, y `cobertura()` dice cuántos son para que nadie los presente como más
de lo que son. Un viaje que no existe devuelve `None` con su motivo, nunca una
aproximación: inventar un traslado plausible es justo lo que este sistema
existe para no hacer.

LA BASE ES LA DIRECTA, NO SU CLAUSURA
-------------------------------------
`CategoriaAgentes.alcanzables_desde` cierra transitivamente. Para viajar eso no
vale: la clausura convierte 73 flechas en 462 relaciones, y las 389 nuevas no
las sostiene ningún morfismo. Viajar por una de ellas sería afirmar un soporte
que no existe. Aquí sólo se viaja por flechas que un morfismo real induce.
El precio está arriba: la base directa no es un preorden, y lo que se levanta
en ella solo es el cartesiano de Lean en los 18 que la cerrada confirma.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from nucleo.graph.fibracion import levantar
from nucleo.graph.functor import (OBJETO_BASE, CategoriaAgentes, Funtor,
                                  construir_funtor)


class BaseDirecta(CategoriaAgentes):
    """La base SIN cerrar: `b ≼ a` sólo si un morfismo real lo induce.

    Son las mismas áreas, con la relación de alcanzabilidad restringida a un
    paso. Se hereda en vez de copiarse para que `hom`, `hay_flecha` y las
    multiplicidades sigan siendo las mismas. Pero NO es un preorden —no es
    transitiva— ni, por tanto, una categoría delgada, y π no es monótona hacia
    ella: los teoremas de Fibracion.lean no hablan de esta base (11-12-2026).
    """

    def alcanzables_desde(self, a: str) -> set:
        return {a} | {t for (s, t) in self.morfismos if s == a}


def orden_de_pi(graph, pi: Optional[Funtor] = None) -> Optional[frozenset]:
    """Los tipos de flecha que ordenan los conceptos al levantar: los de π.

    `construir_funtor` hace la base solo con ORDER_MORPHISMS, y con STUDY
    dentro `en_orden` anula la dependencia que contradice una flecha de
    estudio. El levantamiento tiene que usar ese MISMO orden: `EsCartesiano`
    (Fibracion.lean) habla de un π monótono, y π solo lo es para las flechas
    con las que se construyó.

    Hasta el 11-12-2026 se levantaba con `None` —todas las flechas salvo
    IDENTITY—, y eso metía en el orden lo que la base deja fuera a propósito:
    TRANSLATION, ANALOGY y la dependencia anulada. Daba 3 viajes que nada
    sostiene (`algorithm-analysis ← Logic = proof-theory`, por una traducción;
    `homological-algebra ⇄ homological-algebra-cat`, por la dependencia
    anulada, el único ciclo de ese orden) y 4 soportes por una analogía: que
    `model-theory` «sostenía» a `computability-theory`, `partial-functions`,
    `computational-complexity` y `np-completeness`, donde ahora sale
    `fol-metatheory`. Y se perdía `homological-algebra ← SetTheory = sets`.

    El orden se lee de π, no se supone. Un π hecho con todas las flechas
    (`construir_funtor(graph, solo_jerarquia=False)`) tiene por orden el de
    todas —`None` para `levantar`, salvo IDENTITY—, y levantar sobre él con
    ORDER_MORPHISMS sería construir la base con un orden y levantar con otro.
    Hasta el 11-12-2026 esta función devolvía ORDER_MORPHISMS sin mirar π.
    """
    if pi is not None and not pi.solo_jerarquia:
        return None
    return type(graph).ORDER_MORPHISMS


def base_directa(pi: Funtor) -> Funtor:
    """El mismo π con la base sin cerrar."""
    return Funtor(
        en_objetos=pi.en_objetos,
        codominio=BaseDirecta(objetos=set(pi.codominio.objetos),
                              morfismos=dict(pi.codominio.morfismos)),
        colapsados=pi.colapsados,
        solo_jerarquia=pi.solo_jerarquia,
    )


@dataclass
class Viaje:
    """Un traslado de `origen` al área `destino`, o la razón de que no exista."""
    origen: str
    #: el área desde la que se pregunta, π(origen)
    area_origen: str = ""
    #: el área a la que se viaja
    destino: str = ""
    #: el concepto de `destino` que sostiene a `origen`, o None
    soporte: Optional[str] = None
    #: cuántos skills de `destino` estaban por debajo de `origen`
    candidatos: int = 0
    motivo: str = ""

    def __bool__(self) -> bool:
        return self.soporte is not None

    def __repr__(self) -> str:
        if self:
            return "%s [%s] -> %s = %s" % (self.origen, self.area_origen,
                                           self.destino, self.soporte)
        return "%s -> %s : SIN VIAJE (%s)" % (self.origen, self.destino,
                                              self.motivo)


def viajar(graph, origen: str, destino: str, pi: Optional[Funtor] = None) -> Viaje:
    """El concepto de `destino` que sostiene a `origen`, si lo hay.

    `destino` es un ÁREA, no un skill: se pregunta «¿qué parte del análisis
    sostiene esto?», no «¿llega esto hasta aquel nodo?».
    """
    pi = base_directa(pi or construir_funtor(graph))
    a = pi.en_objetos.get(origen)
    v = Viaje(origen=origen, area_origen=a or "", destino=destino)

    if a is None:
        v.motivo = "%s no esta en el grafo, o no tiene area" % origen
        return v
    if destino == a:
        v.motivo = "el origen ya vive en %s" % destino
        return v
    if destino not in pi.codominio.objetos:
        v.motivo = "%s no es un area de la base" % destino
        return v
    # LA BASE TIENE QUE AFIRMARLO PRIMERO. Sin esta comprobacion se contestaria
    # a pares que la base no relaciona, y el resultado seria «un nodo de aquella
    # area que resulta estar por debajo», sin ninguna flecha entre las areas.
    # Con ella tampoco es el cartesiano de Lean, salvo en los 18 que la base
    # cerrada confirma (ver la cabecera, 11-12-2026).
    if a not in pi.codominio.alcanzables_desde(destino):
        v.motivo = ("la base no afirma %s <= %s: ningun morfismo del grafo lo "
                    "induce" % (destino, a))
        return v

    r = levantar(pi, graph, origen, destino, orden_de_pi(graph, pi))
    v.candidatos = r.candidatos
    v.soporte = r.cartesiano
    v.motivo = r.motivo
    return v


def destinos(graph, origen: str, pi: Optional[Funtor] = None) -> list:
    """A donde se puede viajar DESDE `origen`, con su soporte.

    Devuelve sólo los viajes que existen: es la lista que se le puede enseñar
    a alguien sin prometerle nada que luego falle.
    """
    pi = base_directa(pi or construir_funtor(graph))
    a = pi.en_objetos.get(origen)
    if a is None:
        return []
    salida = []
    for b in sorted(pi.codominio.objetos):
        if b == a or b == OBJETO_BASE:
            continue
        if a not in pi.codominio.alcanzables_desde(b):
            continue
        v = viajar(graph, origen, b, pi)
        if v:
            salida.append(v)
    return salida


def ruta(graph, origen: str, destino: str, pi: Optional[Funtor] = None,
         tope: int = 4) -> list:
    """Encadena viajes hasta `destino` cuando no hay flecha directa.

    NO es `reindexado_compuesto` (11-12-2026). Ese teorema dice que, en una
    fibración, encadenar dos reindexados da el de la composición, y pide
    además el levantamiento directo; aquí la base es la directa, que no es un
    preorden, y nada garantiza que el resultado no dependa del camino. Cada
    paso es un viaje con su soporte por debajo en el orden del grafo, y eso es todo lo
    que se afirma. Se busca en anchura para dar el MAS CORTO, y `tope`
    acota la longitud porque una cadena larga traslada tan lejos del concepto
    original que deja de responder a la pregunta.

    Devuelve la lista de `Viaje` encadenados, o [] si no hay ruta.
    """
    pi = base_directa(pi or construir_funtor(graph))
    if pi.en_objetos.get(origen) is None:
        return []

    # (nodo actual, viajes hechos). En anchura: el primero que llega es el mas corto.
    cola = [(origen, [])]
    vistos = {origen}
    while cola:
        actual, hechos = cola.pop(0)
        if len(hechos) >= tope:
            continue
        for v in destinos(graph, actual, pi):
            if v.destino == destino:
                return hechos + [v]
            if v.soporte not in vistos:
                vistos.add(v.soporte)
                cola.append((v.soporte, hechos + [v]))
    return []


@dataclass
class Cobertura:
    """Cuantos viajes existen de verdad. Se publica junto a cualquier viaje."""
    pares: int = 0
    con_viaje: int = 0
    por_area: dict = field(default_factory=dict)
    #: pares (e, b') en que la base directa pone TAMBIÉN π(e) ≼ b': áreas
    #: MUTUAS. Ahí, con un orden sin ciclos, no hay viaje posible —la
    #: universal, con y = e, obliga a e ≤ e' ≤ e, y e' vive en otra fibra—;
    #: lo demuestra Lean (`sin_cartesiano_en_un_par_mutuo`, Fibracion.lean).
    #: El de π (`orden_de_pi`) no tiene ninguno en el grafo: con todas las
    #: flechas había uno, `homological-algebra ⇄ homological-algebra-cat`,
    #: que la regla del estudio corta, y daba los 2 viajes en mutuos de antes.
    #: Se cuentan aparte desde el 11-12-2026: al barajar las áreas, tres de
    #: cada cuatro pares salen mutuos (en el grafo, tres de cada diez), y una
    #: tasa que los mezcla compara cuántos pares mutuos tiene cada base, no
    #: los viajes.
    pares_mutuos: int = 0
    con_viaje_en_mutuos: int = 0

    @property
    def tasa(self) -> float:
        return self.con_viaje / self.pares if self.pares else 0.0

    @property
    def tasa_en_no_mutuos(self) -> float:
        """La tasa en los pares donde un viaje es posible: la comparable."""
        n = self.pares - self.pares_mutuos
        return (self.con_viaje - self.con_viaje_en_mutuos) / n if n else 0.0


def cobertura(graph, pi: Optional[Funtor] = None) -> Cobertura:
    """Los pares que la base afirma, y en cuantos existe el viaje.

    ESTA FUNCION ACOMPAÑA A LAS OTRAS A PROPOSITO. `destinos()` devuelve una
    lista bonita de traslados y da la impresion de un sistema que sabe viajar;
    esta dice que son el 9,5 % de los que la base promete (11-12-2026).
    Enseñar lo primero sin lo segundo es el mismo error que citar una
    precision sin su modelo nulo.
    """
    pi = base_directa(pi or construir_funtor(graph))
    c = Cobertura()
    for s in graph.skills:
        a = pi.en_objetos.get(s.id)
        if a is None:
            continue
        for b in pi.codominio.objetos:
            if b == a or b == OBJETO_BASE:
                continue
            if a not in pi.codominio.alcanzables_desde(b):
                continue
            mutuo = b in pi.codominio.alcanzables_desde(a)
            c.pares += 1
            c.pares_mutuos += mutuo
            par = c.por_area.setdefault(b, [0, 0])
            par[1] += 1
            if levantar(pi, graph, s.id, b, orden_de_pi(graph, pi)):
                c.con_viaje += 1
                c.con_viaje_en_mutuos += mutuo
                par[0] += 1
    return c
