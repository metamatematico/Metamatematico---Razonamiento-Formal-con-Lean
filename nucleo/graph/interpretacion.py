"""
La interpretacion del grafo: que nombra cada etiqueta.

ORIGEN
------
Veredicto del autor sobre las 172 etiquetas, verificado contra Mathlib4
(commit 05322f9, 28 ago 2026). Los nombres Lean que aparecen aqui existen
literalmente en ese arbol salvo los marcados con `lean=None`.

EL CRITERIO, CORREGIDO
----------------------
La prueba que yo propuse —«¿puedo decir *sea X un ___*?»— detecta OBJETOS. La
maquinaria de Ehresmann necesita CATEGORIAS: objetos mas morfismos mas
composicion. Son dos preguntas distintas y la segunda es la que decide.

Con eso, lo que yo llamaba «TEMA» se parte en cinco cosas que no se pueden
tratar igual:

    C   objetos con morfismos canonicos          -> VERTICE
    S   propiedad que recorta una subcategoria   -> VERTICE (y la inclusion es arista)
        plena de un ambiente
    F   un funtor, una construccion o una        -> ARISTA *en este ambiente*
        clase de flechas
    O   un objeto individual concreto            -> vertice degenerado
    T   ni objetos ni flechas                    -> fuera

LA MARCA `F` ES RELATIVA AL AMBIENTE  (verificado en Lean)
----------------------------------------------------------
Este cuadro decia antes «F -> ARISTA, NO VERTICE». Dicho asi es FALSO como
principio, y esta demostrado que lo es:

    MetamathProver/CategoryFoundations/FlechasComoObjetos.lean   (0 sorry)

Ahi se prueba que las flechas de `C` son EXACTAMENTE los objetos de `Arrow C`
—una biyeccion `(Σ X Y, X ⟶ Y) ≃ Arrow C`, con las dos composiciones `rfl`— y
que los objetos de `C ⥤ D` son los funtores, con transformaciones naturales
por morfismos. La generalizacion de ambos casos es la categoria coma:
`Arrow C = Comma (𝟭 C) (𝟭 C)` cierra por `rfl`.

O sea: «ser flecha» no clasifica a la cosa, clasifica al par (cosa, ambiente).
`homology` es un funtor —un morfismo en la categoria de las categorias— y es
un objeto en la categoria de funtores donde vive; las dos lecturas son
ciertas y no se contradicen, porque hablan de categorias distintas
(`FlechasComoObjetos.lean`). No es un morfismo de la categoria de complejos.

Lo que la marca `F` dice de verdad, y que hasta ahora no estaba declarado, es:

    EN EL AMBIENTE DE ESTE GRAFO —cuyos objetos son conceptos matematicos y
    cuyas flechas son dependencias y traducciones— esta etiqueta nombra una
    flecha, no un objeto.

Eso es una afirmacion sobre ESTE grafo, no sobre las matematicas, y por eso
sobrevive a la correccion. Es el mismo aviso que ya esta escrito mas abajo
para los colimites («el morfismo NO esta determinado por los objetos»): el
ambiente manda, y hasta ahora el grafo no lo declaraba.

DONDE MUERDE LA MARCA `F`, Y DONDE MORDIA MAL
---------------------------------------------
Buscar los consumidores dio una sorpresa, asi que queda escrito.

BIEN, y se queda: `complexity.py::_es_objeto` impide que una etiqueta `F` sea
apice o pata de un patron de colimite. Ahi la pregunta SI es «¿esto es un
objeto de este grafo?», que es justo lo que la marca contesta. No las borra del
grafo: 26 de las 28 seguian siendo nodos vivos y tocaban 134 de los 1356
morfismos del grafo del 12-09-2026.

MAL, y se quito: `scripts/mapa_modulos_mathlib.py` filtraba por `VERTICES`
antes de decidir en que fichero de Mathlib vive cada nombre. Esa pregunta no
depende de la marca —`TensorProduct` vive donde vive— y el filtro producia una
ASIMETRIA que rompia consultas:

    `nombres_de_trabajo` NO mira la marca, asi que las 28 etiquetas `F` SI
    inyectan su nombre en el prompt. El mapa SI miraba la marca, y les negaba
    el modulo. El sistema le ofrecia `TensorProduct` al modelo y luego no
    tenia como importarlo.

MEDIDO al quitarlo: de 116 etiquetas que inyectan nombre, las que se quedaban
sin modulo caen de 40 a 8. De las 32 recuperadas, DOCE aportan un modulo que
la cabecera fija no alcanza transitivamente —o sea, doce casos de
`unknown identifier` garantizado—. Las 8 que quedan fallan por otra causa
(nombre no cualificado como `ModuleCat R`, o en la lista `invalidos`).

La capa L1 nunca dejo de indexarlas: el nombre salia igual. Lo que faltaba era
el import.

EL HALLAZGO
-----------
Las 28 etiquetas marcadas `F` no son perdida: son exactamente el material del
que estan hechas las aristas. `homology`, `tensor-products`, `quotient-groups`,
`localization`, `fundamental-group` no son colecciones que se puedan colimitar
— son los funtores A LO LARGO DE LOS CUALES se colimita.

Yo predije que la mayoria serian TEMA. Es menos de un tercio (53 de 172), y de
las que descartaba, veintiocho vuelven al grafo como aristas.

DOS AVISOS QUE AFECTAN A LOS 31 COLIMITES
-----------------------------------------
1. El morfismo NO esta determinado por los objetos. `metric-spaces` con
   contracciones tiene colimites que no tiene con continuas; `Ban` con
   contracciones es completa y cocompleta, con acotadas no. Si el grafo guarda
   solo el nombre del objeto, **el colimite esta subdeterminado**.

2. Colimites en subcategorias plenas. El colimite de espacios Hausdorff en
   `Top` no es el colimite en `Haus` — hay que aplicar el reflector.
   `separation-axioms` no es decorativo: es la razon por la que un colimite
   puede salir mal.
"""
from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Optional

#: Marcas. Ver el docstring del modulo.
C = "C"   # categoria: vertice
S = "S"   # subcategoria plena: vertice, y la inclusion es arista
F = "F"   # funtor / construccion / clase de flechas: ARISTA
O = "O"   # objeto individual: vertice degenerado
T = "T"   # fuera

#: Las marcas que dan un vertice legitimo del grafo categorico.
VERTICES = frozenset({C, S})


@dataclass(frozen=True)
class Etiqueta:
    """Lo que el autor decidio que nombra una etiqueta del grafo."""
    marca: str
    objeto: str = ""        # «un objeto es…»; vacio si F, O o T
    morfismos: str = ""     # cuales son las flechas
    lean: Optional[str] = None   # nombre en Mathlib4; None = no existe
    nota: str = ""

    #: El nombre de la TEORIA, cuando no coincide con el de la categoria.
    #:
    #: `lean` contesta «que es este nodo, categoricamente»: para group-theory
    #: la respuesta es `GrpCat`, la categoria cuyos objetos son grupos. Es
    #: correcta, y es la que sostiene los colimites y la medicion de Ehresmann.
    #:
    #: Pero el mismo campo se estaba usando para contestar otra pregunta muy
    #: distinta: «que modulo tiene que importar Lean para una consulta sobre
    #: grupos». Ahi `GrpCat` es un desastre: `Algebra.Category.Grp.Basic` vive
    #: ARRIBA del DAG de imports de Mathlib —para construir la categoria Grp
    #: hacen falta antes subgrupos y homomorfismos— asi que ante «demuestra que
    #: un grupo de orden primo es ciclico» el sistema ofrecia la categoria Grp
    #: en vez de `Subgroup` y `MonoidHom`, e importaba el envoltorio.
    #:
    #: Medido: 10 de 76 skills con modulo apuntaban al envoltorio categorico, y
    #: explicaban 7 de las 13 dependencias que salian invertidas contra el DAG
    #: real de Mathlib (data/funtor_mathlib.json).
    #:
    #: Vacio = no hay divergencia, la teoria y la categoria se nombran igual.
    teoria: str = ""

    #: VOCABULARIO QUE NO ES IDENTIDAD. El tercer campo, y el que faltaba.
    #:
    #: `CURACION_INTERNA` saco dos nodos marcados `T` —«ni objetos ni
    #: flechas»— que sin embargo alimentaban plazas del prompt:
    #: `limits-continuity` con `Continuous, ContinuousAt, Filter.Tendsto` y
    #: `cardinal-arithmetic` con `Cardinal, Set.Countable, Nat.card`. La hoja
    #: lo llamo «una de las dos mitades sobra». El veredicto dice que no sobra
    #: ninguna: el diagnostico es que `lean` HACE DOS TRABAJOS —identidad
    #: ontologica del vertice, y vocabulario para el prompt— y son cosas
    #: distintas, por eso pueden contradecirse.
    #:
    #: Con el campo partido, una `T` o una `F` pueden llevar vocabulario
    #: correcto sin prometer que son un objeto. `Continuous` no es la
    #: identidad de ningun vertice —continuidad es SER MORFISMO— y sigue
    #: siendo la palabra con la que se formaliza una consulta sobre
    #: continuidad.
    #:
    #: NO LLEGA AL PROMPT por ahora, a proposito: `nombres_de_trabajo` no lo
    #: mira. Moverlo aqui es exactamente el experimento barato que pide el
    #: veredicto —quitarlo y ver si baja su barrio—; si baja, estaba
    #: aportando y se decide entonces como entra.
    evidencia: str = ""
    #: LAS CONSTANTES DE LEAN QUE TAMBIEN DENOTAN EL CONCEPTO, solo para la
    #: correspondencia F con la categoria de Lean (tanda 3, 03-10-2026).
    #:
    #: La denotacion era `nombres_de_trabajo` mas `lean`, y los dos llegan al
    #: prompt. Para que F crezca sin tocar lo que se ofrece al modelo —medido:
    #: dar nombres a conceptos que no los daban bajo la precision en ProofNet—
    #: hace falta un tercer canal. Estas constantes entran en la denotacion
    #: (`scripts/contrapartes_formales.nombres_por_concepto`) y NO en
    #: `nombres_de_trabajo`, asi que ni el prompt ni el selector de modulos
    #: las ven. Cada una esta verificada en Lean (`data/tanda_3_propuesta.json`).
    anclas: str = ""

    @property
    def es_vertice(self) -> bool:
        return self.marca in VERTICES

    @property
    def es_arista(self) -> bool:
        return self.marca == F


def nombres_de_trabajo(clave: str) -> str:
    """Los nombres Mathlib con los que se TRABAJA en este nodo.

    `teoria` si la hay, y si no `lean`. Es lo que deben consultar el prompt de
    formalizacion y el selector de modulos; `Etiqueta.lean` a secas sigue
    siendo la identidad categorica y no debe usarse para importar.

    ─────────────────────────────────────────────────────────────────────────
    SE PROBO DAR `teoria` A 12 CONCEPTOS QUE NO INYECTAN NOMBRES, Y NO ENTRA.

    46 conceptos curados no aportan ningun nombre. En su mayoria eso es
    CORRECTO —estan marcados T, F u O, y un teorema no es un objeto de la
    categoria—, pero 12 tenian en su NOTA el objeto adyacente, escrito a mano
    por quien interpreto el nodo: «un lema; el funtor y si es objeto:
    CategoryTheory.yoneda».

    Los nombres son BUENOS: 14 de 15 los acepta `#check` con Mathlib entero
    importado, y el unico rechazado —`CategoryTheory.Functor.Representable`—
    ya lo daba por inexistente el indice de 217 419 nombres. Verificados, no
    deducidos. Ver `scripts/verificar_teoria_faltante.py` y
    `data/teoria_faltante_verificada.json`.

    Y AUN ASI EMPEORAN, contra ProofNet:

                          precision   cobertura   aciertos   nombres
        sin los 12          21,0 %      14,8 %       206       981
        con los 12          20,1 %      13,9 %       194       967
        con los 12, pero
        rankeando T detras  20,2 %      14,8 %       207      1024

    LA CAUSA ES MECANICA, y esta contada nodo a nodo: `PLAZAS_CON_NOMBRES` es
    2. Un nodo sin nombres se SALTABA y la plaza pasaba al siguiente; con
    nombres la ocupa. En 50 de los 352 ejercicios uno de los 12 entra en
    plaza, y el balance es GANA 0 · PIERDE 12. Lo que desplaza son justo los
    buenos:

        group-theory        7 veces   ofrecia Group, Subgroup, MonoidHom
        modular-arithmetic  5 veces   ofrecia ZMod, ZMod.castHom
        subgroups-cosets    5 veces   ofrecia Subgroup, QuotientGroup

    O sea que el hallazgo NO es sobre los nombres: es que el emparejador
    rankea `zfc-axioms` o `prime-factorization` por encima de `group-theory`
    en ejercicios de grupos. Los nombres solo hicieron VISIBLE ese fallo de
    ranking, al ocupar una plaza que antes se saltaban.

    Rankear los T detras recupera la cobertura y gana un acierto, pero ofrece
    43 nombres mas y la precision sigue por debajo: por el criterio declarado
    en `PLAZAS_CON_NOMBRES` —se elige por cobertura— es un empate que no
    justifica la maquinaria.

    Queda escrito para que nadie lo repita, y con la pista de por donde va lo
    que si arreglaria algo: el ranking, no el vocabulario.

    ─────────────────────────────────────────────────────────────────────────
    LO QUE SI ENTRA, Y POR QUE AQUEL INTENTO NO ERA UNA REFUTACION DE ESTE.

    Aquel experimento lleno nodos mudos con el nombre CATEGORICAMENTE correcto:
    `prime-factorization` -> `UniqueFactorizationMonoid`, `zfc-axioms` ->
    `ZFSet`, `cardinal-arithmetic` -> `Cardinal`. Son ciertos, y son de
    especialista. La consulta que activa esos nodos dice «primo», «conjunto»,
    «cardinalidad» — vocabulario de primer curso— y se le contestaba con
    algebra abstracta.

    Ese es el defecto, y tiene nombre: UN NODO CONTESTABA A UN NIVEL DE
    GENERALIDAD DISTINTO DEL QUE RECLAMAN SUS PALABRAS CLAVE. No pasaba solo
    en los mudos; pasaba en los que si tenian nombres:

        differentiation           reclama «derivada»   contestaba mfderiv
                                                       (derivada en variedades)
        descriptive-set-theory    reclama «conjunto»   contestaba PolishSpace
        real-analysis             reclama «irracional» contestaba Real, y ya
        elementary-number-theory  reclama «entero»     contestaba Int, y ya

    `descriptive-set-theory` ocupaba 33 plazas en ProofNet y FALLABA LAS 33.

    LA CORRECCION, MEDIDA contra ProofNet (n=352, k=2 plazas):

                                              precision   cobertura   ofrece
        base                                    21,0 %      14,8 %     283
        solo repartir las palabras clave        22,0 %      15,0 %     275
        + reapuntar los 6 al nivel que piden    21,8 %      17,9 %     282
        + cardinal-arithmetic  <- SE ADOPTA     21,7 %      18,3 %     288
        + prime-factorization                   20,8 %      19,2 %     290

    La adoptada gana en LOS DOS EJES a la vez: +0,7 de precision y +3,6 de
    cobertura, y ofrece nombres en 5 ejercicios mas.

    (El sistema sirve hoy 21,6 % / 18,3 %. La decima que falta no es de esta
    tabla: es de reparar los 13 nombres ROTOS que el guardian de vocabulario
    no miraba —ver `scripts/verificar_vocabulario_grafo.py`— y cualificar el
    namespace cambia que formas casan con el oro. Se prefiere el numero mas
    bajo con los nombres ciertos.)

    Y SIGUE SIN ENTRAR `prime-factorization`, que es el nodo mudo de mas
    trafico (51 entradas en el top-3). Se midio y baja la precision por debajo
    de la base — la misma firma que el intento de los 12. El motivo se lee en
    los datos: de esos 51 ejercicios, los nombres que hacian falta eran
    `card`(17), `fintype`(17), `group`(16) y solo `natprime`(15). O sea que
    ese nodo NO esta emparejando problemas de factorizacion: esta ganandole el
    ranking a `group-theory` en problemas de grupos, porque el enunciado dice
    «de orden p primo». Llenarlo de vocabulario no arregla eso, lo tapa.

    LA REGLA QUE QUEDA, y con la que se decide el proximo: se llena un nodo
    mudo cuando el TRAFICO QUE RECIBE pide su vocabulario, no cuando el nodo
    tiene un nombre correcto disponible. `limits-continuity` entra 34 veces y
    esos ejercicios piden `continuous`(19), `topologicalspace`(11),
    `metricspace`(6): entra. `prime-factorization` no.

    Los nombres nuevos estan comprobados uno a uno con `#check` contra Mathlib
    4.29.0-rc4 entero, no deducidos. `Nat.factors` se propuso y Lean lo
    rechazo —hoy es `Nat.primeFactorsList`—, asi que no esta.
    """
    e = VEREDICTO.get(clave)
    if e:
        return e.teoria or (e.lean or "")
    # LOS NODOS DE COBERTURA NO INYECTAN NOMBRES TODAVIA, y esto se midio.
    #
    # Tienen modulo, y de ahi se dedujeron identificadores. Parecia obvio que
    # ayudarian: sin ellos, un nodo de cobertura gana sitio en el top-k y no
    # aporta nada. PERO al activarlos, contra ProofNet:
    #
    #     precision   13,5 %  ->  3,2 %      (modelo nulo: 2,9 %)
    #     cobertura   14,2 %  -> 14,0 %      (modelo nulo: 14,4 %)
    #
    # Es decir: DEJARON DE SER MEJORES QUE OFRECER LOS NOMBRES MAS COMUNES. La
    # razon es la que este proyecto lleva entera defendiendo — los 117 nombres
    # curados estan COMPROBADOS con `#check` uno a uno, y estos estan DEDUCIDOS
    # de la ruta del modulo. Deducir no es comprobar.
    #
    # SE INTENTO CERRAR ESTO CON LOS SUSTANTIVOS LEIDOS, Y NO FUNCIONA.
    #
    # El hueco es real y esta medido: el grafo inyecta 169 nombres y Mathlib
    # tiene 34 084 sustantivos —el 0,50 %— mientras la lista de hechos cubre
    # los suyos entera. La mitad que el grafo dice aportar estaba casi vacia.
    #
    # `data/sustantivos_mathlib.jsonl` cierra la parte de datos y es correcta:
    # los nombres se LEEN de la declaracion, no se deducen de la ruta, y una
    # muestra de 200 dio 200 existentes con `#check` frente al 49,4 % de los
    # deducidos. El dato esta bien.
    #
    # Lo que falla es la VIA: ofrecer aqui los sustantivos del modulo del nodo.
    # Medido contra ProofNet A VOLUMEN IGUALADO, que es la unica comparacion
    # que vale cuando cambia cuantos nombres se ofrecen:
    #
    #     volumen ~1 800-2 000   sin: 14,0 % / 17,8 %   con: 11,5 % / 16,5 %
    #     volumen ~2 800-3 100   sin:  9,5 % / 18,9 %   con:  8,5 % / 19,1 %
    #
    # Pierde en precision en los dos puntos. No es dilucion: son peores
    # nombres.
    #
    # Y el motivo se ve sin estadistica. El modulo de un nodo generado es un
    # RINCON de su area, no su centro:
    #
    #     mathlib-analysis-real -> Hyperreal.Infinite, Real.ofDigits, ...
    #
    # `Real` y `Real.sqrt` viven en `Data/Real/Basic`, no en `Analysis/Real`.
    # La clave «modulo del nodo» no lleva a los sustantivos que hacen falta.
    #
    # LO QUE ESTO NO ZANJA: si un indice de sustantivos consultado POR LA
    # CONSULTA —como `premisas.py` hace con los lemas— funcionaria. Es otro
    # mecanismo y otra medicion. La lista ya esta construida para hacerla.
    return ""


logger = logging.getLogger(__name__)

_COBERTURA: Optional[dict] = None


def _nombres_de_cobertura() -> dict:
    """id -> identificadores, de los nodos generados desde Mathlib.

    Se importa perezosamente porque el modulo generado puede no existir: el
    grafo curado funciona sin el, y su ausencia no debe romper nada.
    """
    global _COBERTURA
    if _COBERTURA is None:
        try:
            from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
            _COBERTURA = {n.id: list(getattr(n, "nombres", ()) or ())
                          for n in NODOS_MATHLIB}
        except Exception:
            _COBERTURA = {}
    return _COBERTURA


def _e(marca, objeto="", morfismos="", lean=None, nota="", teoria="",
       evidencia="", anclas=""):
    return Etiqueta(marca, objeto, morfismos, lean, nota, teoria, evidencia, anclas)


def anclas_de(clave: str) -> list[str]:
    """Las constantes de Lean que denotan `clave` solo para F (ver `Etiqueta.anclas`)."""
    et = VEREDICTO.get(clave)
    return [p.strip() for p in (et.anclas if et else "").split(",") if p.strip()]


VEREDICTO: dict[str, Etiqueta] = {
    # ═══ BLOQUE 1 — las 15 de las preguntas pendientes ═══════════════════
    "algebraic-geometry": _e(
        C, "un esquema", "morfismos de espacios localmente anillados",
        "AlgebraicGeometry.Scheme"),
    "algebraic-number-theory": _e(
        C, "un cuerpo global (de numeros o de funciones)",
        "homomorfismos de cuerpos",
        "NumberField, FunctionField, NumberField.RingOfIntegers",
        "contiene a number-fields solo si es «cuerpos globales»; si es "
        "«cuerpos de numeros», los dos vertices coinciden"),
    "algebraic-topology": _e(
        C, "un CW-complejo", "aplicaciones continuas",
        # curacion del 29-10-2026: `RelCWComplex` vive en `Topology`, y la
        # identidad lleva ya el nombre real (comprobado con #check)
        "TopCat, Topology.RelCWComplex, TopCat.CWComplex",
        "si significara «espacio topologico» seria el mismo vertice que "
        "point-set-topology",
        teoria="FundamentalGroupoid, Path.Homotopy",
        anclas="Topology.RelCWComplex, Topology.CWComplex"),
    "arithmetic-geometry": _e(
        C, "un esquema separado y de tipo finito sobre Spec A_K",
        "morfismos sobre la base", "AlgebraicGeometry.Scheme",
        "«un esquema sobre un anillo de enteros» es vacio: Spec Z es terminal "
        "en Sch, luego Sch/Spec Z = Sch y colapsaria sobre algebraic-geometry",
        # 04-10-2026, por decision del usuario: FUERA `CategoryTheory.Over`.
        # Es la categoria coma de CUALQUIER categoria, y metia este concepto
        # en construcciones que no son suyas —dos de las descomposiciones de
        # universal-properties en la medicion de Ehresmann—. Pero sin nada
        # en su lugar el concepto denotaria solo `AlgebraicGeometry.Scheme`,
        # lo mismo que algebraic-geometry: para Lean, el mismo nodo. Lo que
        # lo distingue es lo que su objeto dice, «separado y de tipo finito»,
        # y va como ancla: denota, y el prompt no lo ve.
        anclas="AlgebraicGeometry.IsSeparated, AlgebraicGeometry.LocallyOfFiniteType"),
    "cic": _e(
        # El campo `lean` es una LISTA DE IDENTIFICADORES separada por comas,
        # no una frase: `_contexto_del_grafo` la trocea y mete las piezas en
        # el prompt con la etiqueta «verificado». Aqui decia
        # "Type u con CategoryTheory.types", que no se trocea en nada que
        # exista, asi que llegaba entera al prompt como si fuera un nombre de
        # Mathlib — exactamente lo que esa etiqueta promete que no pasa.
        # La aclaracion va en `nota`, que es el campo que existe para eso.
        C, "un contexto (equivalentemente, un tipo cerrado)", "sustituciones",
        None,
        nota="SIN NOMBRE, por decision de curacion. Mathlib no declara el "
             "calculo de construcciones inductivas: no hay nada que importar "
             "para hablar de el. `CategoryTheory.types` si existe —es la "
             "instancia de categoria sobre Type u, en "
             "Mathlib.CategoryTheory.Types.Basic— pero nombra OTRA COSA, la "
             "categoria de tipos, no el calculo. Ofrecerlo era darle al "
             "modelo un nombre que no responde a la pregunta"),
    "field-theory": _e(
        C, "un cuerpo", "homomorfismos de anillos, todos inyectivos",
        "Field", "no existe FieldCat",
        # tanda 3: la clase de la jerarquia que denota este concepto
        anclas="Semifield"),
    "fol-deduction": _e(
        C, "una formula o un secuente", "una derivacion, modulo normalizacion",
        None,
        "NO es tema: un sistema deductivo es una categoria (Lambek). Es el "
        "domicilio de las quince tacticas, que son generadores de flechas. "
        "Mathlib no tiene sistema deductivo sintactico; si el proyecto Foundation"),
    "functors": _e(
        C, "un funtor F : C => D", "transformaciones naturales",
        "CategoryTheory.Functor, CategoryTheory.NatTrans",
        "misma categoria [C,D] que nat-trans, vista en dos capas; ninguna de "
        "las dos fija C y D"),
    "homological-algebra": _e(
        C, "un complejo de cadenas sobre una categoria abeliana",
        "morfismos de complejos", "HomologicalComplex, DerivedCategory"),
    "homological-algebra-cat": _e(
        C, "una categoria abeliana", "funtores exactos",
        "CategoryTheory.Abelian", "mismo objeto que abelian-categories"),
    "homology": _e(
        F, "", "el funtor H_* : D(A) -> grAb",
        # `DerivedCategory.HomologySequence` no resuelve en 4.29.0-rc4 y se
        # ofrecia al modelo como comprobado. Fuera hasta que alguien lo
        # localice; el otro nombre si existe y basta.
        "HomologicalComplex.homology",
        "ARISTA, y ahora con DOMINIO PROPIO: sale de `derived-category` y llega "
        "a `graded-objects`. Esta bien definida precisamente porque el cociente "
        "ya invirtio lo que la homologia no distingue.\n"
        "El grupo abeliano graduado es su CODOMINIO, no lo que la etiqueta "
        "nombra; tomarlo como vertice borra la funtorialidad",
        # EL NOMBRE QUE BUSCABA `homotopy-theory` Y NO ERA SUYO. El arbol de
        # hoy trae `AlgebraicTopology/SingularHomology/`, y el veredicto de
        # las 48 lo coloca donde toca: no le da nombre al VERTICE
        # `homotopy-theory` —que sigue sin localizacion— sino a esta ARISTA,
        # que es la que sale de el y toca `algebraic-topology`. La firma lo
        # dice sola: `C ⥤ TopCat ⥤ C` es un funtor, no un objeto.
        evidencia="singularHomologyFunctor, singularChainComplexFunctor"),
    "limits": _e(
        F, "un cono sobre un diagrama fijo", "el funtor lim",
        "CategoryTheory.Limits.Cone, CategoryTheory.Limits.HasLimits",
        "ARISTA, y ademas reflexiva: un vertice que nombra la operacion con la "
        "que se calculan los colimites del propio grafo es confusion de nivel"),
    "operator-theory": _e(
        C, "una C*-algebra", "*-homomorfismos",
        "CStarAlgebra, ContinuousLinearMap",
        "«un operador acotado» son las FLECHAS de Hilb, no los objetos"),
    "strategy-contradiction": _e(T, nota="genera ¬¬P → P; propiedad universal: objeto inicial ⊥"),
    "tactic-exact": _e(T, nota="genera la identidad y la aplicacion de terminos"),

    # ═══ BLOQUE 2 — las 32 de los colimites ══════════════════════════════
    "abelian-categories": _e(
        C, "una categoria abeliana", "funtores exactos",
        "CategoryTheory.Abelian", "mismo objeto que homological-algebra-cat"),
    "affine-varieties": _e(
        C, "un esquema afin, Spec de una k-algebra reducida de tipo finito",
        "morfismos de esquemas", "AlgebraicGeometry.AffineScheme"),
    "algebraic-combinatorics": _e(T),
    "analytic-number-theory": _e(T),
    "commutative-algebra": _e(
        C, "un anillo conmutativo", "homomorfismos de anillos", "CommRingCat",
        teoria="CommRing, Ideal, Ideal.span"),
    "complex-analysis": _e(
        C, "un dominio de C, o una superficie de Riemann",
        "aplicaciones holomorfas", "AnalyticOnNhd, DifferentiableOn",
        "subcategoria plena de complex-geometry (dimension 1); sus clases de "
        "isomorfia son el teorema de la aplicacion de Riemann",
        # curacion del 29-10-2026: ningun nodo denotaba ℂ, y `Complex` era el
        # hueco mas claro del censo de R+B (10 consultas que verifican)
        teoria="Complex, AnalyticOnNhd, DifferentiableOn"),
    "complex-geometry": _e(
        # Mismo caso que `cic`: "IsManifold con modelo complejo" es prosa y
        # se ofrecia entera como identificador. El nombre real es
        # `IsManifold`; que el modelo sea complejo es una condicion sobre sus
        # parametros, no parte del nombre, asi que va en `nota`.
        C, "una variedad compleja", "aplicaciones holomorfas",
        "IsManifold",
        nota="el caso complejo se fija en los parametros del modelo "
             "(ModelWithCorners sobre C), no en el nombre"),
    "conditional-expectation": _e(
        F, "", "el operador E[.|N] : L1 -> L1", "MeasureTheory.condExp",
        "ARISTA. Con nucleos de Markov pasa a ser estructura, no añadido"),
    "descriptive-set-theory": _e(
        C, "un espacio polaco / boreliano estandar", "aplicaciones borelianas",
        "PolishSpace, StandardBorelSpace",
        "los borelianos y proyectivos son SUBOBJETOS, no los objetos"),
    "differential-geometry": _e(
        C, "una variedad diferenciable", "aplicaciones C^k",
        "IsManifold, ContMDiff"),
    "elementary-number-theory": _e(
        O, "Z, objeto inicial de CommRing", "", "Int",
        "nombra un OBJETO, no una clase. Como vertice es un punto",
        teoria="Int, Nat, Nat.Prime"),
    "enumerative-combinatorics": _e(T, nota="ambiente: FintypeCat"),
    "ergodic-theory": _e(
        C, "(Omega, mu, T) con T que preserva mu", "factores equivariantes",
        "MeasureTheory.MeasurePreserving, Ergodic"),
    "exact-sequences": _e(
        S, "un complejo aciclico", "morfismos de complejos",
        "CategoryTheory.ShortComplex.Exact"),
    "field-extensions": _e(
        C, "una extension L/k, objeto de la coslice k ↓ Field",
        "k-homomorfismos", "Algebra k L, IntermediateField"),
    "functional-analysis": _e(
        C, "un espacio vectorial topologico", "lineales continuas",
        "ContinuousLinearMap"),
    "galois-theory": _e(
        C, "una extension de Galois finita de k", "k-homomorfismos",
        "IsGalois, IntermediateField"),
    "group-theory": _e(C, "un grupo", "homomorfismos", "GrpCat",
        # curacion del 29-10-2026: el orden de un elemento y los grupos
        # ciclicos (12 consultas de R+B) entran en las tres plazas que llegan
        # al prompt; `Subgroup` y `MonoidHom` el modelo ya los usa sin que se
        # los ofrezcan (45 de 45; `MonoidHom` 70 ofertas y 4 usos)
        teoria="Group, orderOf, IsCyclic, Subgroup, MonoidHom",
        # tanda 3: las clases de la jerarquia que denotan este concepto
        anclas="DivInvMonoid, SubNegMonoid, InvolutiveInv, InvolutiveNeg, "
               "InvOneClass, NegZeroClass, DivInvOneMonoid, SubNegZeroMonoid, "
               "DivisionMonoid, SubtractionMonoid, DivisionCommMonoid, "
               "SubtractionCommMonoid, AddGroup"),
    "homotopy-theory": _e(
        C, "el par (Top, W): la categoria RELATIVA, no el cociente ya tomado",
        "las de Top, localizadas en las equivalencias debiles",
        None,
        "DECIDIDO: Top[W^-1], no hTop. La razon esta en el propio grafo: todas "
        "las aristas que salen de este vertice —homology, cohomology, "
        "fundamental-group— invierten W, luego por la propiedad universal de la "
        "localizacion factorizan por Top[W^-1], que es el vertice INICIAL con "
        "esa propiedad. No es una eleccion libre: la imponen las aristas que ya "
        "hay. Con hTop los invariantes dejan de ser conservativos (hay "
        "equivalencias debiles que no son de homotopia) y el vertice deja de "
        "estar determinado.\n"
        "Cierra ademas la arista con algebraic-topology: elegidos los "
        "CW-complejos, Whitehead mas aproximacion celular dan que "
        "hCW -> Top[W^-1] es una EQUIVALENCIA, luego la arista es comprobable, "
        "no declarativa.\n"
        "PRECIO EN LEAN: Mathlib tiene MorphismProperty, calculo de fracciones "
        "y el marco ModelCategory, pero la unica instancia concreta es la "
        "estructura inyectiva sobre complejos de cocadenas. NO hay estructura "
        "de Quillen sobre Top ni sobre SSet, asi que un colimite homotopico "
        "sobre este vertice no se enuncia hoy. El analogo que si se enuncia "
        "vive en DerivedCategory, que es el vertice homological-algebra."),
    "homotopy-type-theory": _e(
        C, "un tipo con su infinito-grupoide de caminos", "funciones y caminos",
        None,
        "IMPOSIBLE en Lean 4: Eq vive en Prop, Prop tiene irrelevancia de "
        "pruebas definicional, luego UIP es teorema y la univalencia es "
        "inconsistente. UNICA etiqueta excluida por fundamento, no por biblioteca"),
    "ideals-quotient-rings": _e(
        S, "un ideal de R (reticulo completo)",
        # `Ideal.Quotient` es un espacio de nombres; la identidad lleva desde
        # la curacion del 29-10-2026 la flecha R -> R/I, que si es constante
        "inclusiones; R ↦ R/I es el funtor", "Ideal, Ideal.Quotient.mk"),
    "measure-theory": _e(
        C, "un espacio MEDIBLE (no un espacio de medida)",
        "nucleos (CategoryTheory.Kleisli de la monada de MeasCat.Giry)",
        "MeasCat + MeasCat.Giry + CategoryTheory.Kleisli",
        "DECIDIDO. Entre los dos mundos solo hay un funtor y va en una "
        "direccion: Dirac, delta : Meas -> Stoch, identidad en objetos y fiel. "
        "No hay funtor al reves porque un nucleo no es una funcion; con "
        "funciones medibles aqui, ningun diagrama podria tener una pata funcion "
        "y otra nucleo. Fijados los nucleos en probability-theory, la "
        "compatibilidad obliga arriba.\n"
        "El objeto cambia: con funciones la medida era decoracion inerte "
        "—nada la preservaba—; con nucleos, una medida sobre X ES un morfismo "
        "1 -> X desde el espacio de un punto. Un espacio de probabilidad pasa a "
        "ser «objeto mas estado».",
        teoria="MeasurableSpace, MeasureTheory.Measure, MeasureTheory.Integrable"),
    "number-fields": _e(
        C, "un cuerpo de numeros", "Q-homomorfismos", "NumberField"),
    "ordinals": _e(C, "un ordinal", "<= (categoria delgada)", "Ordinal"),
    "point-set-topology": _e(
        C, "un espacio topologico", "continuas", "TopCat",
        teoria="TopologicalSpace, IsOpen, Continuous"),
    "probabilistic-method": _e(T),
    "probability-theory": _e(
        C, "un espacio medible con estado (= objeto mas un morfismo 1 -> X)",
        "nucleos de Markov", "ProbabilityTheory.Kernel, ProbabilityTheory.IsMarkovKernel",
        "SUBCATEGORIA ANCHA de measure-theory: mismos objetos, nucleos de "
        "Markov contenidos en los nucleos. Con funciones medibles la categoria "
        "no tiene el producto que hace falta para independencia; con nucleos es "
        "una categoria de Markov y el condicionamiento es estructura."),
    "random-variables": _e(
        F, "", "un nucleo: es flecha",
        "Measurable, MeasureTheory.AEEqFun, ProbabilityTheory.Kernel",
        "ARISTA. Con la decision de nucleos vive DENTRO de measure-theory, no "
        "entre dos categorias distintas: probability-theory es subcategoria "
        "ancha, no otro mundo."),
    "solvable-groups": _e(S, "un grupo resoluble", "homomorfismos", "IsSolvable"),
    "strategy-forward": _e(T, nota="genera encadenar hipotesis; composicion"),
    "tactic-apply": _e(T, nota="genera composicion hacia atras"),
    "tactic-rewrite": _e(T, nota="genera transporte por una igualdad; Eq.mpr"),

    # ═══ BLOQUE 3 — categorias y objetos ═════════════════════════════════
    "abelian-groups": _e(C, "un grupo abeliano", "homomorfismos", "AddCommGrpCat",
        teoria="CommGroup, AddCommGroup"),
    "adjunctions": _e(F, "", "un par F ⊣ G con unidad y counidad",
                      "CategoryTheory.Adjunction"),
    "banach-spaces": _e(
        C, "un espacio de Banach",
        "contracciones (o acotadas: CAMBIA los colimites)",
        "NormedSpace + CompleteSpace"),
    "bilinear-forms": _e(C, "un par (M, b) con b bilineal", "isometrias",
                         "LinearMap.BilinForm, QuadraticForm"),
    # NINGUNO DE LOS DOS NOMBRES EXISTE en Mathlib 4.29.0-rc4, y no hay
    # sustituto: no hay movimiento browniano ni medida de Wiener en el arbol
    # instalado. `lean=None` es la respuesta honesta —callarse— en vez de
    # ofrecerle al modelo dos nombres inventados bajo la etiqueta «verified».
    # LA UNICA DE LAS DIEZ QUE CADUCO. `lean=None` era cierto cuando se
    # escribio y dejo de serlo: el arbol de 14 sep 2026 trae
    # `Probability/BrownianMotion/`. El arbol LOCAL es de marzo y no lo
    # tiene, asi que el nombre va anotado en `SIN_VERIFICAR_EN_ESTE_ARBOL` —
    # comprobado alli, no aqui, y dicho en voz alta.
    "brownian-motion": _e(O, "el proceso W, o la medida de Wiener", "",
                          "ProbabilityTheory.IsBrownianReal",
                          "sin nombre hasta el arbol de sep 2026; "
                          "`IsPreBrownianReal` es la construccion previa",
                          evidencia="IsPreBrownianReal"),
    # RETIRADA DEL GRAFO, RENOMBRADA A `cardinals`. Se queda aqui, con la
    # marca que le puso el autor, porque el veredicto es un dato editorial:
    # borrarla habria movido su recuento publicado —74 C y 53 T— y perdido la
    # traza de que esta etiqueta existio y por que dejo de existir. Es la
    # misma razon por la que siguen `homology` y `cohomology`.
    "cardinal-arithmetic": _e(T, nota="el sustrato Cardinal si es categoria "
        "delgada. RETIRADA: renombrada a `cardinals`, que es el vertice que "
        "esa nota estaba describiendo",
        teoria="Cardinal, Set.Countable, Nat.card"),
    # GANA LA VOZ, Y LA MARCA CAMBIA — aqui el nodo estaba MAL NOMBRADO, no
    # mal marcado, y por eso es el reverso exacto de `limits-continuity`. La
    # aritmetica son operaciones, y eso si era `T`; pero `Cardinal` es un
    # objeto con 645 citas, y el propio veredicto ya decia que el sustrato es
    # categoria delgada. Renombrado desde `cardinal-arithmetic`: objetos los
    # cardinales, flechas `<=`, y la aritmetica pasa a ser lo que es —la
    # estructura de semianillo SOBRE este vertice, no el vertice—.
    #
    # El modulo es `SetTheory.Cardinal.Defs` segun el indice; el veredicto
    # citaba `SetTheory/Ordinal/Univ.lean`, que es donde se usa.
    "cardinals": _e(C, "un cardinal", "<=, la categoria delgada del orden",
        "Cardinal", nota="renombrado desde cardinal-arithmetic: la aritmetica "
        "es la estructura de semianillo sobre este vertice, no el vertice",
        evidencia="Nat.card, Set.Countable"),
    "cat-basics": _e(C, "una categoria pequeña", "funtores", "CategoryTheory.Cat",
        teoria="CategoryTheory.Category, CategoryTheory.CategoryStruct"),
    "character-theory": _e(F, "", "chi = tr . rho, invariante de una representacion",
                           "FDRep.character"),
    "cohomology": _e(F, "", "el funtor H^*",
                     "HomologicalComplex.homology, CochainComplex"),
    "compactness": _e(S, "un espacio compacto", "continuas",
                      "CompactSpace, CompHaus",
        teoria="CompactSpace, IsCompact"),
    "conformal-maps": _e(F, "", "las flechas de las superficies de Riemann",
                         "IsConformalMap"),
    "connectedness": _e(S, "un espacio conexo", "continuas", "ConnectedSpace"),
    "covering-spaces": _e(C, "un recubrimiento p : E -> X, objeto de Top/X",
                          "aplicaciones sobre X", "IsCoveringMap"),
    "differential-forms": _e(F, "", "el funtor contravariante M ↦ Omega^*(M)",
                             "ContinuousAlternatingMap", "sin de Rham completo"),
    "differential-topology": _e(C, "una variedad suave", "aplicaciones suaves",
                                "IsManifold"),
    "differentiation": _e(F, "", "el funtor tangente T, o D", "mfderiv, TangentBundle",
                          teoria="deriv, HasDerivAt, DifferentiableAt"),
    "divisibility-gcd": _e(
        C, "un elemento de un monoide, con a | b como flecha",
        "divisibilidad: gcd es el producto, lcm el coproducto",
        "GCDMonoid, Associates"),
    "duality-theory": _e(F, "", "una equivalencia contravariante C = D^op",
                         "Module.Dual, Opposite"),
    # Los tres nombres estan comprobados contra el indice de Mathlib, y el
    # orden importa: `_contexto_del_grafo` se queda con los TRES PRIMEROS.
    # `Module.Basis` va delante porque es el sustantivo que el modelo necesita
    # para enunciar; el teorema de existencia —`Module.Basis.exists_basis`, en
    # `Mathlib.LinearAlgebra.Basis.VectorSpace`— NO se ofrece aqui a
    # proposito: de los 173 identificadores que el grafo inyecta, ninguno es
    # un teorema, y esa frontera se sostiene por medicion (el grafo aporta los
    # sustantivos; los hechos los cubre el indice plano). Va en la nota.
    "bases-and-dimension": _e(
        C, "un espacio vectorial con una base elegida",
        "aplicaciones lineales que respetan la base",
        "Module.Basis, LinearIndependent, Module.finrank",
        nota="la existencia de base para todo espacio vectorial es "
             "Module.Basis.exists_basis, por Zorn, en "
             "Mathlib.LinearAlgebra.Basis.VectorSpace; `Basis` a secas es "
             "otra cosa (QuaternionAlgebra.Basis)"),
    "eigen-theory": _e(C, "un par (V, T) = un modulo sobre k[X]", "entrelazadores",
                       "Module.End, Module.End.HasEigenvalue"),
    "euclidean-geometry": _e(C, "un espacio afin euclideo", "isometrias afines",
                             "EuclideanSpace, AffineIsometry"),
    "finite-fields": _e(S, "un cuerpo finito", "homomorfismos",
                        "GaloisField, Field + Fintype"),
    "fol-metatheory": _e(C, "un lenguaje o una teoria de primer orden",
                         "interpretaciones (FirstOrder.Language.LHom)",
                         "FirstOrder.Language, FirstOrder.Language.Theory, FirstOrder.Language.LHom"),
    "free-groups": _e(S, "un grupo libre; imagen del adjunto izquierdo de Set -> Grp",
                      "homomorfismos", "FreeGroup"),
    "fundamental-group": _e(F, "", "pi_1 : Top* => Grp; sin punto base, el grupoide",
                            "FundamentalGroup, FundamentalGroupoid"),
    "generating-functions": _e(F, "", "la biyeccion (N -> R) = R[[X]]", "PowerSeries"),
    "geometric-topology": _e(C, "una variedad de dimension baja",
                             "homeomorfismos: es un GRUPOIDE", None),
    "graph-coloring": _e(F, "", "una coloracion es un homomorfismo G -> K_alpha",
                         "SimpleGraph.Coloring"),
    "graph-theory": _e(C, "un grafo simple", "homomorfismos de grafos", "SimpleGraph"),
    "group-actions": _e(C, "un G-conjunto = un funtor BG => Set",
                        "aplicaciones equivariantes",
                        "MulAction, Action"),
    "group-homomorphisms": _e(F, "", "la capa de flechas de group-theory", "MonoidHom"),
    "harmonic-analysis": _e(
        C, "un grupo abeliano localmente compacto",
        "homomorfismos continuos; Pontryagin es la autodualidad", "PontryaginDual"),
    "higher-category-theory": _e(C, "una n-categoria o una infinito-categoria",
                                 "funtores", "CategoryTheory.Bicategory, SSet.Quasicategory"),
    "hilbert-spaces": _e(C, "un espacio de Hilbert", "acotadas; es categoria daga",
                         "InnerProductSpace + CompleteSpace, ContinuousLinearMap.adjoint"),
    "holomorphic-functions": _e(F, "", "las flechas de complex-analysis", "AnalyticOnNhd"),
    "ideal-class-group": _e(F, "", "el invariante K ↦ Cl(K)", "ClassGroup"),
    "inner-product-spaces": _e(C, "un espacio con producto interno",
                               "lineales continuas", "InnerProductSpace"),
    "kan-extensions": _e(F, "", "Lan/Ran, adjuntos de la restriccion",
                         "CategoryTheory.Functor.IsLeftKanExtension"),
    "lambda-calculus": _e(C, "un tipo",
                          "los terminos modulo beta-eta: cartesiana cerrada",
                          None, "es el metanivel de Lean"),
    "large-cardinals": _e(S, "un cardinal con una propiedad de tamaño", "<=",
                          "Cardinal.IsInaccessible"),
    "lebesgue-integration": _e(F, "", "el funcional integral : L1 -> R",
                               "MeasureTheory.integral"),
    "linear-algebra": _e(C, "un espacio vectorial", "aplicaciones lineales",
                         "ModuleCat, FGModuleCat",
        # curacion del 29-10-2026: los subespacios (9 consultas de R+B con
        # `Submodule`, que ningun nodo ofrecia) entran primero
        teoria="Submodule, Module, LinearMap, Matrix"),
    "localization": _e(F, "", "S^-1 R; y la localizacion de categorias",
                       "IsLocalization"),
    "markov-chains": _e(C, "un objeto con un endomorfismo en la categoria de nucleos",
                        "intertwiners", "ProbabilityTheory.Kernel, PMF"),
    "martingale-theory": _e(S, "un proceso adaptado con la propiedad de martingala",
                            "", "MeasureTheory.Martingale, MeasureTheory.Filtration"),
    "metric-spaces": _e(C, "un espacio metrico",
                        "Lipschitz, o isometrias, o continuas: ELIGE", "MetricSpace",
                        "la eleccion cambia que colimites existen"),
    "model-theory": _e(C, "una L-estructura",
                       "homomorfismos, o inmersiones elementales",
                       "FirstOrder.Language.Structure, FirstOrder.Language.ElementaryEmbedding"),
    "modular-arithmetic": _e(C, "Z/nZ, un diagrama indexado por (N, |)",
                             "reducciones; el limite es Z-sombrero",
                             "ZMod, ZMod.castHom"),
    # `ModuleCat R` era una APLICACION, no un identificador: el anillo es
    # argumento, no parte del nombre, asi que el indice no lo encontraba y el
    # nodo se quedaba sin modulo que importar.
    "module-theory": _e(C, "un modulo sobre R", "R-lineales", "ModuleCat"),
    "monads": _e(C, "una monada sobre C, monoide en [C,C]", "morfismos de monadas",
                 "CategoryTheory.Monad, CategoryTheory.Kleisli"),
    "nat-trans": _e(F, "", "la capa de 2-celdas de functors", "CategoryTheory.NatTrans"),
    "noetherian-rings": _e(S, "un anillo noetheriano", "homomorfismos",
                           "IsNoetherianRing"),
    "p-adic-valuations": _e(C, "un cuerpo valuado (K, v)",
                            "homomorfismos que respetan v",
                            "Valuation, Padic, PadicInt"),
    "partitions": _e(C, "una particion de n; o un diagrama de Young",
                     "orden de dominancia", "Nat.Partition, YoungDiagram"),
    "planar-graphs": _e(S, "un grafo planar", "homomorfismos", None,
                        "sin planaridad en Mathlib"),
    "polynomial-rings": _e(F, "", "R ↦ R[X], adjunto izquierdo del olvido",
                           "Polynomial, MvPolynomial"),
    "projective-geometry": _e(C, "un espacio proyectivo", "proyectividades",
                              "Projectivization"),
    # `Module.Injective` llega de la tanda de curacion (Algebra.Module.Injective).
    # NO se creo un nodo aparte: este ya esta marcado S y ya cubre los
    # inyectivos, y un hermano casi identico habria duplicado la arista.
    # `CategoryTheory.Injective` es la nocion categorica y `Module.Injective`
    # la de modulos —la del criterio de Baer—; no son la misma declaracion.
    "projective-injective-modules": _e(S, "un modulo proyectivo o inyectivo",
                                       "R-lineales",
                                       "Module.Projective, Module.Injective, "
                                       "CategoryTheory.Injective",
                                       nota="Module.Baer es el criterio "
                                            "equivalente, un teorema con forma "
                                            "de definicion, y ExtensionOf/"
                                            "extensionOfMax la maquinaria de "
                                            "Zorn que lo prueba"),
    "projective-varieties": _e(C, "Proj de un anillo graduado",
                               "morfismos de esquemas", "AlgebraicGeometry.Proj"),
    # `QuotientGroup` es un ESPACIO DE NOMBRES, no una declaracion: `#check`
    # lo rechaza. Con marca F lo que hace falta es la FLECHA, y la flecha es
    # la proyeccion canonica. (Si algun dia se quisiera el objeto, seria
    # HasQuotient.Quotient.)
    "quotient-groups": _e(F, "", "G ↦ G/N: es el conucleo, un COLIMITE",
                          "QuotientGroup.mk'"),
    "real-analysis": _e(O, "R, terminal entre los cuerpos ordenados arquimedianos",
                        "", "Real", teoria="Real, Irrational, Rat"),
    "representation-theory": _e(C, "una representacion de G = un k[G]-modulo",
                                "aplicaciones equivariantes",
                                "Rep, FDRep, Representation"),
    "riemann-integration": _e(F, "", "el operador integral (Riemann/Henstock)",
                              "BoxIntegral.integral, intervalIntegral"),
    "riemann-zeta": _e(O, "la funcion zeta", "", "riemannZeta, LSeries"),
    "riemannian-geometry": _e(C, "una variedad riemanniana", "isometrias, o inmersiones",
                              "IsRiemannianManifold, Bundle.RiemannianMetric"),
    "ring-theory": _e(C, "un anillo", "homomorfismos", "RingCat",
        teoria="Ring, Ideal, RingHom",
        # tanda 3: las clases de la jerarquia que denotan este concepto
        anclas="NonUnitalNonAssocRing, NonUnitalRing, NonAssocRing, "
               "NonUnitalCommRing, NonUnitalNonAssocCommRing, NonAssocCommRing"),
    "schemes": _e(C, "un esquema", "morfismos de esquemas",
                  "AlgebraicGeometry.Scheme", "mismo vertice que algebraic-geometry"),
    "separation-axioms": _e(S, "un espacio T0, T1, T2…",
                            "continuas; cada nivel es reflexivo", "T0Space, T2Space",
                            "es la razon por la que un colimite puede salir mal"),
    "sequences-series": _e(F, "", "una sucesion es un funtor N => X: un diagrama",
                           "Filter.Tendsto, HasSum",
                           teoria="Filter.Tendsto, Filter.atTop, CauchySeq"),
    "sequent-calculus": _e(C, "un secuente", "derivaciones", None,
                           "mismo vertice que fol-deduction"),
    "smooth-manifolds": _e(C, "una variedad suave", "aplicaciones suaves", "IsManifold"),
    "spectral-theory": _e(C, "un par (H, T) con T normal = un C(sigma(T))-modulo",
                          "entrelazadores",
                          "spectrum, ContinuousFunctionalCalculus"),
    "splitting-fields": _e(F, "", "f ↦ SplittingField f",
                           "Polynomial.SplittingField, Polynomial.IsSplittingField"),
    "stochastic-processes": _e(C, "un proceso adaptado = un funtor desde el tiempo",
                               "", "MeasureTheory.Filtration, MeasureTheory.Adapted"),
    "subgroups-cosets": _e(C, "un subgrupo de G; forman un reticulo completo",
                           "inclusiones; G/H es el G-conjunto asociado",
                           # `QuotientGroup` es un espacio de nombres; desde la
                           # curacion del 29-10-2026 la identidad lleva la
                           # proyeccion G -> G/H, que si es constante
                           "Subgroup, QuotientGroup.mk"),
    "sylow-theory": _e(C, "un p-subgrupo de Sylow de G",
                       "conjugaciones: es un GRUPOIDE CONEXO (2.º teorema)",
                       "Sylow, Sylow.mulAction"),
    "symplectic-geometry": _e(C, "una variedad simplectica", "simplectomorfismos",
                              None, "solo SymplecticGroup"),
    "tensor-products": _e(F, "", "el bifuntor tensor, definido por coigualador",
                          "TensorProduct"),
    "topos-theory": _e(C, "un topos", "morfismos geometricos",
                       "CategoryTheory.Classifier, CategoryTheory.Sheaf", "sin topos elemental"),
    "triangle-geometry": _e(C, "un 2-simplex afin", "semejanzas",
                            # `EuclideanGeometry` es un espacio de nombres;
                            # desde la curacion del 29-10-2026 la identidad
                            # lleva el angulo de un triangulo
                            "Affine.Triangle, EuclideanGeometry.angle"),
    # DOS CORRECCIONES EN UNA ETIQUETA, que gastaba dos plazas y no resolvia
    # ninguna. `Turing.TM0` es un espacio de nombres; la maquina es
    # `Turing.TM0.Machine`, en Mathlib.Computability.PostTuringMachine desde
    # que se partio TuringMachine.lean. Y `TM1` SE VA: no tiene una
    # declaracion que sea «la maquina» —el modelo se da como familia indexada
    # de Turing.TM1.Stmt—, asi que ofrecerlo era ofrecer un nombre inexistente.
    "turing-machines": _e(C, "una maquina de Turing", "simulaciones",
                          "Turing.TM0.Machine"),
    "ultraproducts": _e(F, "", "producto ultrafiltrado: colimite filtrado",
                        "Filter.Germ"),
    "unique-factorization": _e(S, "un dominio de factorizacion unica", "homomorfismos",
                               "UniqueFactorizationMonoid"),

    # ═══ VERTICES AÑADIDOS — no estaban entre las 172 ════════════════════
    #
    # El grafo detecto un vertice que FALTA, no un vertice malo, y lo etiqueto
    # con el nombre del invariante que ese vertice calcula —`homology`— porque
    # era la etiqueta mas cercana disponible.
    "derived-category": _e(
        C, "un complejo modulo cuasi-isomorfismo",
        "los de la localizacion",
        "DerivedCategory C, DerivedCategory.Q",
        "EL APICE QUE FALTABA de las cuatro descomposiciones que apuntaban a "
        "`homology`. Es el cociente `homological-algebra` modulo "
        "`exact-sequences`: el pushout que mata los complejos aciclicos, que es "
        "literalmente lo que hace la localizacion por cuasi-isomorfismos.\n"
        "Las tres patas son tres cosas DISTINTAS —la inclusion de los "
        "aciclicos, el colapso, y las cadenas singulares C_* desde "
        "`algebraic-topology`, que manda equivalencias debiles a "
        "cuasi-isomorfismos y por tanto desciende al cociente—. Ninguna de las "
        "tres es la homologia: por eso la descomposicion deja de ser circular y "
        "pasa a ser un teorema.\n"
        "La variante intermedia es HomotopyCategory.quotient; la sucesion "
        "exacta larga que justifica la pata de `exact-sequences` esta en "
        "DerivedCategory/HomologySequence.lean"),
    "sheafed-space-complexes": _e(
        C, "un par (X, K): espacio topologico con un haz de complejos de "
           "grupos abelianos",
        "un par (f, phi): f : X -> Y continua mas phi : K_Y -> f_* K_X",
        # Lo que habia aqui era una APLICACION con el argumento fijado, y por
        # eso el indice no le encontraba modulo. El identificador es el de
        # abajo; si algun dia se quieren justamente los espacios anillados en
        # complejos de cocadenas, esa abreviatura hay que declararla en el
        # proyecto, porque Mathlib no la trae.
        "AlgebraicGeometry.SheafedSpace",
        "EL APICE QUE FALTABA de {arithmetic-geometry, homological-algebra, "
        "point-set-topology}. Donde vive la cohomologia de haces ANTES de "
        "tomar cohomologia.\n"
        "Las tres patas, todas covariantes: el HAZ CONSTANTE desde "
        "point-set-topology (X |-> (X, Z_X), funtorial porque f^-1 Z_Y = Z_X, "
        "luego phi es la identidad — la pata mas pobre y por eso la que fija "
        "la normalizacion); el OLVIDO a espacio anillado desde "
        "arithmetic-geometry (X |-> (X, O_X en grado 0), via la torre "
        "AlgebraicGeometry.Scheme -> LocallyRingedSpace -> SheafedSpace que Mathlib ya tiene); y "
        "la FIBRA SOBRE EL PUNTO desde homological-algebra (K |-> (pt, K)), "
        "plenamente fiel, que es la pata que explica por que el patron no es "
        "trivial: identifica el algebra homologica pura con la cohomologia de "
        "haces sobre el espacio terminal.\n"
        "El marco esta en Mathlib parametrizado por una categoria cualquiera; "
        "lo que NO esta es la version derivada, invirtiendo cuasi-isomorfismos "
        "fibra a fibra.\n"
        "FUE EL PRIMER OBJETO DE ORDEN IRREDUCIBLE 3 DEL SISTEMA, y dejo de "
        "serlo el 28-09-2026: esas patas son CONSTRUCCIONES covariantes, y el "
        "grafo lee sus dependencias como PRERREQUISITOS —asi las usa el "
        "prompt—. Leida asi, la de arithmetic-geometry va al reves: para "
        "escribir un esquema hace falta el espacio con haz (Scheme extiende "
        "SheafedSpace). Se invirtio, y el vertice ya no es colimite de las "
        "tres."),
    "graded-objects": _e(
        C, "un objeto graduado (grupos abelianos graduados)",
        "morfismos graduados", "CategoryTheory.GradedObject",
        "el CODOMINIO de H_*. Tampoco estaba entre las 172: la arista `homology` "
        "no tenia donde llegar"),

    # ═══ BLOQUE 3 — las que son tema, con su residuo ═════════════════════
    # TANDA 3 (03-10-2026): diez de estas ganan ANCLAS —constantes que las
    # denotan para F; la marca sigue siendo T y el prompt no las ve—. Las
    # otras se quedan sin ancla, cada una con su motivo en
    # `scripts/tanda_3.SIN_ANCLA` (ramas cuyos temas son nodos propios, objetos
    # que Mathlib no tiene, teoremas que no estan en Mathlib).
    "algorithm-analysis": _e(T, nota="una disciplina"),
    "canonical-forms": _e(T, nota="clasificacion; el esqueleto de eigen-theory"),
    "circle-geometry": _e(T, nota="un capitulo; objetos en EuclideanGeometry.Sphere",
        anclas="EuclideanGeometry.Sphere, EuclideanGeometry.Cospherical, "
               "EuclideanGeometry.Concyclic"),
    "compactness-theorem": _e(T, nota="un teorema; Theory.isSatisfiable_iff_isFinitelySatisfiable",
        anclas="FirstOrder.Language.Theory.isSatisfiable_iff_isFinitelySatisfiable"),
    "computability-theory": _e(T, nota="una rama; los grados de Turing son orden parcial: TuringDegree"),
    "turing-degrees": _e(C, "un grado de Turing", "<=, la reducibilidad",
        "TuringDegree", nota="el objeto que sostenia a `recursion-theory`: al "
        "fusionarla no se pierde, baja un nivel"),
    "computational-complexity": _e(T, nota="una rama; las reducciones son un preorden"),
    "contour-integration": _e(T, nota="una tecnica; el emparejamiento H_1 x H^1_dR -> C; circleIntegral es un operador, no un vertice",
        evidencia="circleIntegral", anclas="circleIntegral"),
    "convex-optimization": _e(T, nota="una tecnica; conjuntos convexos con afines"),
    "diophantine-equations": _e(T, nota="familia de problemas; X(Z) es el funtor de puntos"),
    "discrete-optimization": _e(T, nota="una tecnica"),
    "extremal-combinatorics": _e(T, nota="una rama; su objeto bajo un nivel "
        "a `extremal-graphs`, que es como una rama deja de contradecirse"),
    "extremal-graphs": _e(S, "un grafo extremal para un subgrafo prohibido",
        "la inclusion en SimpleGraph",
        "SimpleGraph.IsExtremal, SimpleGraph.extremalNumber"),
    "forcing": _e(T, nota="una tecnica; el topos de prehaces sobre P. Flypitch quedo en Lean 3"),
    "formal-verification": _e(T, nota="una actividad"),
    "inclusion-exclusion": _e(T, nota="una tecnica; inversion de Mobius: IncidenceAlgebra",
        anclas="Finset.inclusion_exclusion_card_biUnion, "
               "Finset.inclusion_exclusion_sum_biUnion, IncidenceAlgebra"),
    "incompleteness": _e(T, nota="dos teoremas; en Foundation (Lean 4), no en Mathlib"),
    "lean-kernel": _e(T, nota="un programa concreto"),
    "limit-theorems": _e(T, nota="teoremas (LGN, TCL)",
        # tanda 3: la ley fuerte; el teorema central del limite no esta en
        # esta Mathlib
        anclas="ProbabilityTheory.strong_law_ae"),
    # GANA LA MARCA, Y LOS NOMBRES SE MUEVEN. La `T` esta bien —continuidad es
    # ser morfismo y limite es una construccion: las dos son capa de flechas—
    # pero `Continuous`, `ContinuousAt` y `Filter.Tendsto` son vocabulario
    # correcto aunque no sean identidad de un vertice. No se borran: bajan a
    # `evidencia`, que es donde sirven sin prometer nada.
    # Tanda 3: de los tres, solo `ContinuousAt` es ancla; `Continuous` y
    # `Filter.Tendsto` ya denotan a point-set-topology y a sequences-series.
    "limits-continuity": _e(T, nota="dos nociones; continuidad = ser morfismo",
        evidencia="Continuous, ContinuousAt, Filter.Tendsto",
        anclas="ContinuousAt"),
    "linear-programming": _e(T, nota="una tecnica; la dualidad LP"),
    "matching-theory": _e(T, nota="familia de problemas; su objeto bajo un "
        "nivel a `matchings`"),
    "matchings": _e(S, "un emparejamiento, como subgrafo",
        "la inclusion de subgrafos",
        "SimpleGraph.Subgraph.IsMatching"),
    "np-completeness": _e(T, nota="una clase de problemas"),
    "pde-techniques": _e(T, nota="tecnicas"),
    "prime-factorization": _e(T, nota="un teorema; UniqueFactorizationMonoid",
        # tanda 3: la factorizacion misma; UniqueFactorizationMonoid ya
        # denota a unique-factorization
        anclas="Nat.factorization, Nat.primeFactors"),
    "prime-number-theorem": _e(T, nota="un teorema; en PrimeNumberTheoremAnd, no en Mathlib"),
    "proof-theory": _e(T, nota="una rama; su objeto es la categoria de fol-deduction"),
    "quadratic-residues": _e(T, nota="un capitulo; el simbolo de Legendre es un caracter",
        evidencia="legendreSym", anclas="legendreSym, jacobiSym"),
    "ramsey-theory": _e(T, nota="una rama; sin numeros de Ramsey en Mathlib"),
    "recursion-theory": _e(T, nota="sinonimo de computability-theory"),
    # CORRECCION DE CITA: decia `Complex.integral_circle`, que no existe. El
    # nombre real es `circleIntegral`, en
    # `MeasureTheory/Integral/CircleIntegral.lean`. El veredicto de las 48
    # atribuyo esta correccion a `contour-integration`; el nombre malo estaba
    # aqui, que es su vecino de tabla.
    "residue-theorem": _e(T, nota="un teorema; via circleIntegral"),
    "universal-properties": _e(T, nota="el mecanismo, no un tema; Functor.Representable, IsInitial",
        # tanda 3: `Functor.Representable` se llama hoy `Functor.IsRepresentable`
        anclas="CategoryTheory.Limits.IsInitial, CategoryTheory.Limits.IsTerminal, "
               "CategoryTheory.Limits.IsLimit, CategoryTheory.Limits.IsColimit, "
               "CategoryTheory.Functor.IsRepresentable"),
    "variational-methods": _e(T, nota="tecnicas; puntos criticos de funcionales"),
    "yoneda-lemma": _e(T, nota="un lema; el funtor y si es objeto, pero es funtor",
        evidencia="CategoryTheory.yoneda",
        anclas="CategoryTheory.yoneda, CategoryTheory.yonedaEquiv"),
    "zfc-axioms": _e(T, nota="enunciados; el universo V si es categoria: ZFSet"),

    # ═══ Las tacticas y estrategias restantes ════════════════════════════
    "tactic-calc": _e(T, nota="genera cadenas transitivas; composicion asociativa"),
    "tactic-simp": _e(T, nota="reescritura confluente; cociente por una congruencia"),
    "tactic-ring": _e(T, nota="decision en el anillo conmutativo libre; libertad de Z[X]"),
    "tactic-omega": _e(T, nota="decision en aritmetica de Presburger"),
    "tactic-induction": _e(T, nota="el recursor; algebra inicial"),
    "tactic-aesop": _e(T, nota="busqueda de pruebas"),
    "strategy-inductive": _e(T, nota="el recursor; algebra inicial"),
    "strategy-cases": _e(T, nota="eliminacion de la disyuncion; coproducto"),
    "strategy-construction": _e(T, nota="introduccion del existencial; objeto que representa el funtor"),
    "strategy-backward": _e(T, nota="descomponer el objetivo; levantamiento contra la meta"),

    # ═══════════════════════════════════════════════════════════════════════
    # TANDA DE CURACION · 41 modulos decididos a mano por el autor
    # ═══════════════════════════════════════════════════════════════════════
    #
    # Nueve modulos NO entran —marcados T en la hoja y por tanto sin nodo—:
    # Computability.AkraBazzi.SumTransform (es el teorema, no un objeto), los
    # cuatro de Control (interfaz de efectos de Lean: endofuntores sobre Type,
    # y un lazo no es una dependencia), SetTheory.Ordinal.Notation (notacion),
    # AlgebraicTopology.SimplexCategory.GeneratorsRelations.Basic (la misma
    # categoria con otro nombre), Data.TypeVec (infraestructura) y
    # Order.PFilter (el area de ordenes no existe y un nodo solo no la
    # justifica).
    #
    # DOS decisiones de la hoja se ejecutan distinto porque el nodo YA EXISTIA:
    #   · Topology.Category.TopCat.Basic -> `TopCat` ya es la identidad de
    #     `point-set-topology`. La convencion del proyecto pone el envoltorio
    #     categorico en `lean` del concepto (group-theory lleva GrpCat), no en
    #     un nodo aparte, y un test prohibe que `teoria` nombre un ...Cat.
    #   · Algebra.Module.Injective -> `projective-injective-modules` ya esta
    #     marcado S y cubre los inyectivos; se le anade el nombre.
    #
    # Los 47 identificadores de esta tanda pasaron por `#check` con Mathlib
    # entero importado: los 47 existen.

    # ── Computability · area computation ────────────────────────────────
    "finite-automata": _e(
        C, "un automata sobre un alfabeto", "comap y reindex: el reindice funtorial",
        "DFA, Language.IsRegular",
        nota="en la jerarquia de modelos de maquina, el AFD es el caso sin "
             "escritura ni movimiento libre; Language.IsRegular se declara "
             "aqui y nombra justo lo que este nodo decide"),
    "formal-languages": _e(
        C, "un conjunto de palabras sobre un alfabeto",
        "la inclusion; `map` es funtorial en el alfabeto",
        "Language",
        nota="reverse y map son operaciones; Symbol es el alfabeto de las "
             "gramaticas, otro concepto"),
    "partial-recursive-functions": _e(
        F, "", "la clase de flechas que se deja calcular, cerrada por composicion",
        "Partrec, Computable",
        nota="Nat.Partrec es la definicion primitiva sobre los naturales y "
             "rfind el operador de busqueda con el que se construye"),
    "primitive-recursive-functions": _e(
        F, "", "la misma clase de flechas, mas estrecha",
        "Primrec",
        nota="Primcodable es la codificacion que fija los objetos del "
             "ambiente, no la nocion, y Nat.Primrec su caso sobre los naturales"),
    "partial-functions": _e(
        F, "", "una funcion parcial ES una flecha; PFun es la clase entera",
        "PFun",
        nota="sobre ella se define Partrec; comp, restrict, lift e image son "
             "operaciones. La rama `Data` no es area, pero este concepto si "
             "tiene donde colgar"),

    # ── RingTheory · area algebra ───────────────────────────────────────
    "different-ideal": _e(
        F, "", "lo que la traza produce a partir de una extension de Dedekind",
        "differentIdeal",
        nota="FractionalIdeal.dual y Submodule.traceDual son el dual respecto "
             "de la forma traza con el que se construye"),
    "derivations": _e(
        F, "", "una flecha con Leibniz; el tipo nombra la clase entera",
        "Derivation",
        nota="restrictScalars, llcomp y coeFnAddMonoidHom son operaciones y "
             "empaquetado. Es el padre de left-invariant-derivations: una de "
             "las cuatro aristas entre nodos de esta tanda"),
    "homogeneous-ideals": _e(
        S, "un ideal generado por elementos homogeneos",
        "la inclusion en los ideales del algebra graduada",
        "HomogeneousIdeal, Ideal.IsHomogeneous",
        nota="las dos formas nombran la misma nocion y los enunciados usan "
             "ambas; homogeneousHull es una operacion e irrelevant un ideal "
             "concreto"),
    "homogeneous-localization": _e(
        F, "", "va de algebras graduadas a anillos",
        "HomogeneousLocalization",
        nota="NumDenSameDeg es su presentacion por fracciones del mismo grado "
             "y awayMap su funtorialidad"),

    # ── SetTheory · area set-theory ─────────────────────────────────────
    "zfc-classes": _e(
        C, "una clase: Class = Set ZFSet", "la inclusion de clases",
        "Class",
        nota="univ y powerset son operaciones. LA HOJA decia que el area no "
             "tenia raiz y que esta entraba como tal; la raiz existe y es "
             "`zfc-axioms` —marcada T, sin nombre Lean, porque los axiomas no "
             "son un objeto—, de la que ya cuelgan cardinal-arithmetic y "
             "ordinals. Asi que Class cuelga de ella: la teoria arriba, el "
             "objeto debajo"),
    "zfc-sets": _e(
        S, "un conjunto ES una clase pequena", "Class.ofSet es literalmente la inclusion",
        "ZFSet",
        nota="Nonempty, range, prod e image son operaciones del universo, no "
             "el universo"),
    "hereditarily-finite-sets": _e(
        S, "los conjuntos de rango y ramificacion finitos",
        "la inclusion en ZFSet",
        "Lists",
        nota="modelo computable de los hereditariamente finitos; Lists' es la "
             "mitad de la definicion mutua y toList/ofList la codificacion"),

    # ── Topology / geometria metrica ────────────────────────────────────
    "similarity-transformations": _e(
        F, "", "las aplicaciones que escalan toda distancia por una razon fija",
        "Similar",
        nota="el modulo esta en topologia y el concepto es euclidiano: manda "
             "el padre, no la carpeta"),
    "congruence-transformations": _e(
        F, "", "las que conservan todas las distancias: razon 1",
        "Congruent",
        nota="es el caso de razon 1 de Similar, y por eso cuelga de el y no "
             "del area"),
    "holder-continuity": _e(
        F, "", "condicion de crecimiento sobre una aplicacion; especializa la continuidad",
        "HolderWith, HolderOnWith",
        nota="la global y la relativa a un conjunto son la misma nocion y las "
             "dos aparecen en enunciados"),

    # ── Algebra ─────────────────────────────────────────────────────────
    "lie-algebras": _e(
        C, "un modulo con un corchete alternado que cumple Jacobi",
        "los homomorfismos de algebras de Lie",
        "LieAlgebra",
        nota="NODO NUEVO, no venia de ningun modulo: es el dagger de la hoja. "
             "`Algebra.Lie` es una rama entera de Mathlib y el grafo no tenia "
             "por donde entrar en ella"),
    "lie-algebra-morphisms": _e(
        F, "", "la capa de flechas de lie-algebras, y la de los modulos de Lie",
        "LieHom, LieModuleHom",
        nota="los cuatro identificadores mas citados del modulo son .comp y "
             ".symm: operaciones SOBRE flechas, no las flechas"),
    "character-modules": _e(
        F, "", "el funtor contravariante M ↦ Hom(M, Q/Z)",
        "CharacterModule",
        nota="uncurry y homEquiv son sus adjunciones, dual su iteracion"),

    # ── NumberTheory ────────────────────────────────────────────────────
    "slash-invariant-forms": _e(
        C, "una funcion del semiplano superior invariante bajo la accion slash de peso k",
        "prod y const dan la estructura de anillo graduado sobre ellos",
        "SlashInvariantForm",
        nota="la invariancia es la que define los objetos; la holomorfia llega "
             "despues. ABRE UN HUECO REAL: no habia nodo de formas modulares, "
             "y la hoja lo comprueba en vez de suponerlo —entre "
             "modular-arithmetic y number-fields la lista del area es "
             "contigua, asi que no estaba escondido por el corte alfabetico"),
    "modular-forms": _e(
        S, "las slash-invariantes holomorfas y acotadas en las cuspides",
        "el `extends` de Mathlib es la inclusion plena",
        "ModularForm",
        nota="ModularFormClass es la interfaz de coercion"),
    "infinite-places": _e(
        F, "", "un valor absoluto arquimediano: una flecha hacia R modulo equivalencia",
        "NumberField.InfinitePlace",
        nota="IsReal, IsComplex y embedding la parten en casos"),

    # ── AlgebraicTopology ───────────────────────────────────────────────
    "simplex-category": _e(
        C, "los ordinales finitos; es el INDICE de todo objeto simplicial",
        "las aplicaciones monotonas: caras y degeneraciones",
        "SimplexCategory",
        nota="Hom.comp es su composicion y Truncated.inclusion la inclusion de "
             "la truncada. GeneratorsRelations queda FUERA: es la misma "
             "categoria presentada por generadores, y dos nombres para un "
             "objeto gastan dos plazas del prompt sin anadir concepto"),

    # ── Analysis · los dos objetos individuales ─────────────────────────
    "unit-circle": _e(
        O, "el circulo unidad del plano complejo, con su estructura de grupo",
        "exp, toUnits y coeHom son las flechas que entran y salen de el",
        "Circle"),
    "upper-half-plane": _e(
        O, "el semiplano superior complejo",
        "re e im son coordenadas, I un punto suyo",
        "UpperHalfPlane",
        nota="es el dominio sobre el que viven las formas modulares"),

    # ── Dynamics · area probability ─────────────────────────────────────
    "rotation-number": _e(
        F, "", "los levantamientos de grado uno de la recta en si misma",
        "CircleDeg1Lift, CircleDeg1Lift.translationNumber",
        nota="el numero de traslacion es el invariante que el modulo existe "
             "para definir; la tabla de citas no lo ofrece —ofrece "
             "transnumAuxSeq, la sucesion auxiliar de la demostracion— y hubo "
             "que leerlo de su declaracion"),
    "flows": _e(
        C, "un sistema dinamico entero: el espacio mas la accion continua",
        "las aplicaciones que conmutan con la accion",
        "Flow",
        nota="orbit, restrict y reverse son operaciones sobre el, e "
             "IsInvariant una propiedad de subconjuntos"),

    # ── Geometry ────────────────────────────────────────────────────────
    "lie-groups": _e(
        C, "un grupo que es variedad suave con multiplicacion suave",
        "los homomorfismos SUAVES",
        "LieGroup",
        nota="C y NO S: no es subcategoria plena de las variedades, porque los "
             "morfismos son los homomorfismos suaves y no todas las "
             "aplicaciones suaves. Es el aviso que ya estaba escrito arriba: "
             "el morfismo no esta determinado por los objetos. LieAddGroup es "
             "el duplicado aditivo y ContMDiffInv0 una hipotesis tecnica"),
    "left-invariant-derivations": _e(
        F, "", "las derivaciones invariantes por traslacion izquierda",
        "LeftInvariantDerivation",
        nota="subclase de las derivaciones, asi que el padre es `derivations` "
             "y no el area. evalAt es la evaluacion en un punto, que da el "
             "isomorfismo con el espacio tangente en la identidad"),

    # ── AlgebraicGeometry ───────────────────────────────────────────────
    "projective-spectrum": _e(
        F, "", "lleva un anillo graduado a un espacio, igual que Spec",
        "ProjectiveSpectrum",
        nota="zeroLocus y vanishingIdeal son la conexion de Galois que la "
             "define y basicOpen la base de la topologia"),

    # ── LinearAlgebra ───────────────────────────────────────────────────
    "collinearity-coplanarity": _e(
        S, "los subconjuntos de un espacio afin con rango afin <= 1 o <= 2",
        "la inclusion",
        "Collinear, Coplanar",
        nota="van juntas en un nodo porque separarlas duplicaria la arista sin "
             "ganar nada"),

    # ── ModelTheory ─────────────────────────────────────────────────────
    "semilinear-sets": _e(
        S, "los subconjuntos semilineales de N^n",
        "la inclusion",
        "IsSemilinearSet, IsLinearSet",
        nota="son exactamente los definibles en la aritmetica de Presburger; "
             "los IsProper... son la variante normalizada que usa la "
             "demostracion"),

    # ═══ TANDA 2 (29-09-2026) · elegida con el mapa de huecos ═════════════
    # Los nombres los comprobo Lean (`scripts/proponer_tanda.py`); la marca
    # la sugirio Lean y la decidio una persona.
    "sets": _e(
        C, "un subconjunto de un tipo", "la inclusion",
        "Set", teoria="Set, Set.image, Set.preimage",
        nota="la categoria es DELGADA: la de los subconjuntos de un tipo "
             "ordenados por inclusion (Lean la encuentra como "
             "Preorder.smallCategory). Set a := a -> Prop: son los conjuntos "
             "de la teoria de tipos, no los de ZFC (`zfc-sets`)"),
    "monoids": _e(
        C, "un monoide", "homomorfismos de monoides",
        # UN CONCEPTO DE ESTRUCTURA OFRECE SU CLASE. Con `Submonoid` e
        # `IsUnit` ganaba 58 plazas de Herald con 16 aciertos: el enunciado
        # dice «sea M un monoide» y lo que hace falta es `[Monoid M]`. Las
        # subnociones seran conceptos propios si hacen falta.
        "MonCat", teoria="Monoid, CommMonoid",
        nota="Group, Ring y Field extienden Monoid en Mathlib: por eso va "
             "debajo de group-theory",
        # tanda 3: las clases de la jerarquia que denotan este concepto
        anclas="AddMonoid, AddCommMonoid, LeftCancelMonoid, RightCancelMonoid, "
               "CancelMonoid, CancelCommMonoid, AddLeftCancelMonoid, "
               "AddRightCancelMonoid, AddCancelMonoid, AddCancelCommMonoid"),
    "partial-orders": _e(
        C, "un conjunto parcialmente ordenado", "funciones monotonas",
        "PartOrd", teoria="PartialOrder, LinearOrder"),
    "ordered-rings": _e(
        S, "un anillo con un orden compatible con la suma y el producto",
        "homomorfismos de anillos monotonos",
        "IsStrictOrderedRing", teoria="IsStrictOrderedRing, IsOrderedRing",
        nota="en Mathlib actual un cuerpo ordenado se escribe [Field K] "
             "[LinearOrder K] [IsStrictOrderedRing K]: la clase es una "
             "propiedad (Prop), no una estructura con categoria propia"),
    # `elementary-functions` se partio en dos: el runtime ofrece tres nombres
    # por nodo, y con cinco `Real.cos` y `Real.rpow` no llegaban nunca.
    "exponential-logarithm": _e(
        F, "", "funciones concretas R -> R: exp, log, x |-> x^y",
        "Real.exp, Real.log, Real.rpow",
        nota="exp es un isomorfismo de (R, +) en (R>0, *) y log su inverso"),
    "trigonometric-functions": _e(
        F, "", "funciones concretas R -> R: sin, cos, tan",
        "Real.sin, Real.cos, Real.tan"),
    "finite-sets": _e(
        C, "un conjunto finito", "funciones entre conjuntos finitos",
        "FintypeCat", teoria="Finset, Fintype, Finset.card"),
    "finite-sums": _e(
        F, "", "la suma y el producto sobre un Finset",
        "Finset.sum, Finset.prod",
        nota="piden [AddCommMonoid b] y [CommMonoid b]: por eso cuelga de "
             "monoids y de finite-sets"),
    "intervals": _e(
        F, "", "a, b |-> [a, b], (a, b), [a, b), (a, b] en un orden",
        "Set.Icc, Set.Ioo, Set.Ico, Set.Ioc"),
    "convexity": _e(
        S, "un conjunto convexo de un espacio vectorial real",
        "la inclusion", "Convex", teoria="Convex, ConvexOn, ConcaveOn",
        nota="Convex pide un semianillo ordenado de escalares: por eso "
             "cuelga de ordered-rings"),
    "monoidal-categories": _e(
        C, "una categoria monoidal", "funtores monoidales",
        "CategoryTheory.MonoidalCategory",
        teoria="CategoryTheory.MonoidalCategory, CategoryTheory.BraidedCategory, "
               "CategoryTheory.MonObj",
        nota="MonoidalCategory es una estructura SOBRE una categoria; la "
             "categoria de las categorias monoidales no esta empaquetada "
             "en Mathlib"),

    # ═══ TANDA 3 (03-10-2026) · la jerarquia algebraica de Mathlib ════════
    # Las 62 clases de Mathlib.Algebra.{Group,GroupWithZero,Ring,Field}.Defs
    # que el grafo no nombraba (`scripts/jerarquia_de_mathlib.py`): 32 dan
    # estos cuatro conceptos y 30 van de ancla a los que ya habia. Los nombres
    # los comprobo Lean (`scripts/tanda_3.py`, `data/tanda_3_propuesta.json`).
    # Callan en el prompt, como `monoids`: lo que se busca es la
    # correspondencia F, no vocabulario.
    "semigroups": _e(
        C, "un semigrupo", "homomorfismos de semigrupos", "Semigrp",
        teoria="Semigroup, CommSemigroup",
        nota="Monoid extiende Semigroup y MulOneClass en Mathlib: por eso va "
             "debajo de monoids. Los magmas (MagmaCat, CommMagma) van de ancla",
        anclas="AddSemigroup, AddCommSemigroup, CommMagma, AddCommMagma, "
               "LeftCancelSemigroup, RightCancelSemigroup, AddLeftCancelSemigroup, "
               "AddRightCancelSemigroup, MulOne, AddZero, MulOneClass, AddZeroClass, "
               "MulHom, MagmaCat"),
    "monoids-with-zero": _e(
        C, "un monoide con cero", "homomorfismos de monoides con cero", None,
        teoria="MonoidWithZero, GroupWithZero",
        nota="Mathlib empaqueta solo la categoria de los grupos con cero "
             "(GrpWithZero, que va de ancla); la de los monoides con cero no. "
             "Semiring extiende MonoidWithZero y DivisionSemiring extiende "
             "GroupWithZero: por eso va debajo de semirings y de division-rings",
        anclas="MulZeroClass, SemigroupWithZero, MulZeroOneClass, "
               "CommMonoidWithZero, CommGroupWithZero, MonoidWithZeroHom, GrpWithZero"),
    "semirings": _e(
        C, "un semianillo", "homomorfismos de semianillos", "SemiRingCat",
        teoria="Semiring, CommSemiring",
        nota="Ring extiende Semiring en Mathlib, y Semiring extiende "
             "MonoidWithZero. RingHom se define sobre semianillos, pero ya "
             "denota a ring-theory y no se repite aqui",
        anclas="Distrib, NonUnitalNonAssocSemiring, NonUnitalSemiring, "
               "NonAssocSemiring, NonUnitalNonAssocCommSemiring, "
               "NonUnitalCommSemiring, NonAssocCommSemiring, CommSemiRingCat"),
    "division-rings": _e(
        C, "un anillo de division", "homomorfismos de anillos", None,
        teoria="DivisionRing, DivisionSemiring",
        nota="Mathlib no empaqueta la categoria. DivisionRing extiende Ring, y "
             "Field extiende CommRing y DivisionRing: por eso va entre "
             "ring-theory y field-theory"),
}


#: Etiquetas que nombran la MISMA categoria. Un colimite sobre vertices
#: duplicados sale degenerado.
DUPLICADOS: list[tuple[str, list[str]]] = [
    ("Sch", ["algebraic-geometry", "schemes", "arithmetic-geometry"]),
    ("categoria abeliana", ["homological-algebra-cat", "abelian-categories"]),
    ("variedad suave", ["differential-geometry", "differential-topology",
                        "smooth-manifolds"]),
    ("Top", ["point-set-topology", "algebraic-topology"]),
    ("cuerpo de numeros", ["algebraic-number-theory", "number-fields"]),
    ("categoria deductiva", ["fol-deduction", "sequent-calculus", "proof-theory"]),
    ("computabilidad", ["computability-theory", "recursion-theory"]),
    ("[C,D] en dos capas", ["functors", "nat-trans"]),
]

#: Etiquetas cuyos MORFISMOS siguen sin fijar. La eleccion cambia QUE
#: colimites existen, no como se calculan, asi que no la puede tomar el codigo.
#:
#: `measure-theory`, `probability-theory` y `homotopy-theory` salieron de esta
#: lista al decidirse (ver sus notas). Las dos que quedan no participan hoy en
#: ninguna descomposicion, asi que no bloquean nada — pero lo haran en cuanto
#: entren.
MORFISMO_SIN_FIJAR: list[str] = [
    "metric-spaces",    # Lipschitz / isometrias / continuas
    "banach-spaces",    # contracciones (cocompleta) / acotadas (no)
]


# ---------------------------------------------------------------------------
# La regla que decide si un colimite existe
# ---------------------------------------------------------------------------
#
# Mira la FORMA del diagrama, no su contenido. En los patrones del sistema la
# forma se lee directamente de `index_morphisms`:
#
#   FORMA COPRODUCTO — diagrama discreto, sin enlaces distinguidos.
#       Existe en los dos vertices decididos, sin condiciones. En nucleos
#       sobrevive siempre porque Hom(coproducto de A_i, X) = producto de
#       Hom(A_i, TX). No hay nada que decidir.
#
#   FORMA PUSHOUT O COIGUALADOR — hay enlaces distinguidos.
#       · en `measure-theory`: existe si y solo si las flechas del diagrama son
#         DETERMINISTAS, y entonces se calcula en Meas exactamente como antes.
#         Razon: delta es el funtor libre de la adjuncion de CategoryTheory.Kleisli, luego es
#         adjunto por la izquierda, luego preserva TODOS los colimites; y Meas
#         es cocompleta por ser topologica sobre Set. Con patas genuinamente
#         estocasticas no hay garantia: la categoria de nucleos no es cocompleta.
#       · en `homotopy-theory`: NO EXISTE NUNCA. Ni hTop ni Top[W^-1] tienen
#         pushouts — esa carencia es la razon historica de las categorias de
#         modelos. Lo que si existe es el colimite HOMOTOPICO, que es otra
#         operacion, no un caso particular de esta.
#
# Consecuencia para el codigo: sobre el vertice homotopico y forma pushout, el
# resultado correcto no es «este colimite vale X» sino «este vertice no admite
# la operacion», y la maquinaria debe decirlo con esas palabras.

FORMA_COPRODUCTO = "coproducto"
FORMA_PUSHOUT = "pushout-o-coigualador"

#: Vertices donde la forma pushout NO admite colimite en absoluto.
SIN_PUSHOUT: frozenset[str] = frozenset({"homotopy-theory"})

#: Vertices donde la forma pushout existe solo si las flechas son deterministas.
PUSHOUT_SI_DETERMINISTA: frozenset[str] = frozenset({
    "measure-theory", "probability-theory",
})


def forma_de(pattern) -> str:
    """La forma del diagrama: coproducto si es discreto, pushout si no."""
    return FORMA_COPRODUCTO if not pattern.index_morphisms else FORMA_PUSHOUT


def admite_colimite(pattern, apex: str) -> tuple[bool, str]:
    """
    ¿Admite este vertice la operacion que el patron le pide?

    Returns:
        (admite, motivo). `admite=False` no significa «el colimite no existe»
        sino «este vertice no admite la operacion», que es distinto y hay que
        decirlo con esas palabras.
    """
    forma = forma_de(pattern)
    if forma == FORMA_COPRODUCTO:
        return True, "forma coproducto: existe sin condiciones"
    if apex in SIN_PUSHOUT:
        return False, (
            f"«{apex}» no admite la operacion: ni hTop ni Top[W^-1] tienen "
            "pushouts. Lo que existe es el colimite HOMOTOPICO, que es otra "
            "operacion, no un caso particular de esta"
        )
    if apex in PUSHOUT_SI_DETERMINISTA:
        return True, (
            f"«{apex}»: forma pushout, existe solo si las flechas del diagrama "
            "son deterministas; entonces se calcula en Meas como antes"
        )
    return True, "forma pushout: sin restriccion declarada para este vertice"


# ---------------------------------------------------------------------------
# Degradaciones: dejan de ser vertices y pasan a la capa de flechas
# ---------------------------------------------------------------------------
#
# No se borran: se DEGRADAN. Nada se pierde si se reparten sus aristas
# incidentes segun la direccion.
#
#   aristas que ENTRAN  (X -> etiqueta)  -> atributo de X, un predicado
#   aristas que SALEN   (etiqueta -> Y)  -> un funtor
#
# `limits` fallaba no por estar mal poblado sino porque nombraba la operacion
# con la que se calcula el propio grafo. `nat-trans` es el mismo caso y no una
# fusion: `functors` y `nat-trans` no son dos vertices repetidos, son el nivel
# de objetos y el de flechas de [C,D].

DEGRADADAS: dict[str, dict[str, str]] = {
    "limits": {
        "entrantes": "atributo del vertice: «X tiene limites de forma J». "
                     "En Lean, HasLimitsOfShape J X — un predicado, no un vertice",
        "salientes": "el funtor lim : [J,Y] => Y, adjunto por la derecha de la "
                     "diagonal. En Lean, CategoryTheory.Limits.lim con la "
                     "adjuncion constLimAdj; su dual es colimConstAdj",
    },
    "nat-trans": {
        "entrantes": "atributo: la capa de 2-celdas de [C,D]",
        "salientes": "la capa de morfismos de `functors`, no un vertice propio",
    },
}


# ---------------------------------------------------------------------------
# Fusiones: etiquetas que nombran la misma categoria
# ---------------------------------------------------------------------------
#
# CRITERIO DE SUPERVIVENCIA: sobrevive la que nombra los OBJETOS, no la rama.
# Donde ninguna candidata nombra objetos, sobrevive la mas fundacional y queda
# anotado que el nombre es de rama — suciedad, no problema.
#
# Las retiradas NO se borran: quedan como ALIAS del superviviente. Si se
# borraran, las 172 dejarian de mapear sobre el grafo y se perderia la
# trazabilidad de por que desaparecieron.

FUSIONES: dict[str, str] = {
    # retirada                      -> superviviente
    "homological-algebra-cat": "abelian-categories",
    "differential-geometry": "smooth-manifolds",
    "differential-topology": "smooth-manifolds",
    "sequent-calculus": "fol-deduction",
    "proof-theory": "fol-deduction",
    "recursion-theory": "computability-theory",
    "schemes": "algebraic-geometry",
    "algebraic-topology": "point-set-topology",
}

#: Motivo por el que sobrevive cada uno, y la suciedad que queda.
NOTA_FUSION: dict[str, str] = {
    "abelian-categories": "nombra los objetos; homological-algebra-cat nombra la rama",
    "smooth-manifolds": "nombra los objetos; las otras dos nombran ramas",
    "fol-deduction": "ninguna candidata nombra los objetos de la categoria "
                     "deductiva; sobrevive la mas fundacional. El nombre sigue "
                     "siendo de rama: suciedad anotada",
    "computability-theory": "ambas son T; la fusion es de etiquetas, no de vertices",
    "algebraic-geometry": "el criterio pedia `schemes`, que nombra los objetos, "
                          "pero `algebraic-geometry` es el que aparece en las "
                          "descomposiciones; se conserva ese y `schemes` queda "
                          "como alias. Suciedad anotada",
    "point-set-topology": "ninguna nombra los objetos; sobrevive la mas "
                          "fundacional. Ver AVISO_TOP",
}

#: El documento separa `algebraic-topology` = CW-complejos (subcategoria plena)
#: de `point-set-topology` = Top. La regla operativa permite fusionar porque
#: NINGUNA descomposicion usa la distincion — pero la distincion es real. Si
#: alguna descomposicion futura la usa, hay que deshacer esta fusion y pasarla
#: a SUBCATEGORIA_PLENA.
AVISO_TOP = ("fusion permitida por la regla —ninguna descomposicion usa la "
             "distincion CW ⊊ Top— pero la distincion es matematicamente real")


# ---------------------------------------------------------------------------
# Las que NO se fusionan: ambiente mas subcategoria plena
# ---------------------------------------------------------------------------
#
# LA REGLA: fusiona SALVO que alguna descomposicion use precisamente esa
# distincion. Si la usa, no fusiones — convierte el par en ambiente mas
# subcategoria plena con una arista de inclusion, que es lo que realmente son.
# Retirar la etiqueta y meter la inclusion arreglan igual el colimite; lo que
# no se puede es hacer las dos cosas.
#
# MEDIDO: las cuatro descomposiciones que la fusion iba a «arreglar» son
# exactamente las cuatro que USAN la distincion, y en las cuatro uno de los
# miembros es el APICE y el otro una COMPONENTE. Fusionar colapsaria el apice
# dentro de su propio patron y el colimite pasaria a ser trivial.

SUBCATEGORIA_PLENA: dict[str, tuple[str, str]] = {
    # subcategoria            -> (ambiente, que la recorta)
    "arithmetic-geometry": (
        "algebraic-geometry",
        "esquemas separados y de tipo finito sobre Spec O_K, dentro de Sch"),
    "number-fields": (
        "algebraic-number-theory",
        "cuerpos de numeros, dentro de los cuerpos globales"),
}


# ---------------------------------------------------------------------------
# El aviso: una fusion es un COCIENTE del diagrama indice
# ---------------------------------------------------------------------------
#
# Identificar dos vertices no es solo rellenar un hueco: es tomar un cociente
# del diagrama, y el colimite del cociente NO es el colimite del original.
# Donde las dos etiquetas fusionadas coexistian en el mismo diagrama, lo que
# antes era un COPRODUCTO pasa a ser un COIGUALADOR, y el valor se mueve aunque
# el colimite ya existiera y estuviera bien.
#
# Por eso la comprobacion no va sobre las que se arreglan, sino sobre las que
# contienen A LA VEZ los dos miembros de un par fusionado: esas cambian de
# valor y hay que RECALCULARLAS, no celebrarlas.

def cambia_de_valor(pattern, apex: str) -> list[tuple[str, str]]:
    """
    Los pares fusionados que coexisten en esta descomposicion.

    No vacia = el colimite cambia de valor al fusionar, aunque ya existiera y
    fuera correcto. Hay que recalcular.
    """
    nodos = set(pattern.component_ids) | {apex}
    fuera: list[tuple[str, str]] = []
    for retirada, superviviente in FUSIONES.items():
        if retirada in nodos and superviviente in nodos:
            fuera.append((retirada, superviviente))
    return fuera


def resolver(etiqueta: str) -> str:
    """La etiqueta que sobrevive: sigue los alias hasta el final."""
    visto = set()
    while etiqueta in FUSIONES and etiqueta not in visto:
        visto.add(etiqueta)
        etiqueta = FUSIONES[etiqueta]
    return etiqueta


def vertices_tras_fusionar() -> list[str]:
    """Los vertices que quedan: los que sobreviven y no fueron degradados."""
    return sorted({
        resolver(k) for k, v in VEREDICTO.items()
        if v.es_vertice and k not in DEGRADADAS
    })


# ---------------------------------------------------------------------------
# El apice que faltaba
# ---------------------------------------------------------------------------
#
# Cuatro descomposiciones apuntaban a `homology`, que es una ARISTA. El
# diagnostico NO era el de `limits`:
#
#   · `limits` aparecia como COMPONENTE y el patron estaba mal poblado —habia
#     un objeto donde debia haber una operacion—, luego las descomposiciones
#     que lo contenian eran falsas como enunciados y hay que regenerarlas;
#   · `homology` aparece como APICE con componentes legitimas, forma correcta y
#     co-cono bien formado. Borrarlas seria tirar cuatro detecciones ciertas por
#     un nombre mal puesto en el vertice de llegada.
#
# El apice correcto es el COCIENTE `homological-algebra` modulo
# `exact-sequences` — la categoria derivada:
#
#       exact-sequences  ──inclusion──>  homological-algebra
#              │                                │
#          colapso                              │
#              v                                v
#              0        ──────────────────>    D(A)
#
# Y `homology` sale de ahi: H_* : D(A) -> grAb.

#: Los vertices que NO estaban entre las 172 del veredicto. El grafo los pedia
#: —una descomposicion apuntaba a un sitio que no existia como vertice— y los
#: habia etiquetado con lo mas cercano disponible.
#:
#: Se mantienen aparte para que la guardia sobre el veredicto del autor siga
#: siendo exacta: 172 etiquetas suyas, mas lo que el grafo obligue a añadir.
VERTICES_ANADIDOS: frozenset[str] = frozenset({
    "derived-category", "graded-objects", "sheafed-space-complexes",
})

#: Etiquetas del veredicto que YA NO SON VERTICES del grafo: se degradaron a
#: flechas y se retiraron. Siguen en la tabla —el veredicto es un dato
#: editorial y borrarlas perderia la trazabilidad de por que se fueron— pero no
#: hay que buscarlas en el grafo.
#:
#: `homology` y `cohomology` son FUNTORES entre categorias, y un funtor es una
#: flecha:
#:
#:     H_*, H^* : derived-category -> graded-objects
#:
#: Estan bien definidos precisamente porque el cociente ya invirtio lo que la
#: homologia no distingue. La cohomologia es la misma flecha con el signo de la
#: graduacion cambiado, no otro vertice.
DEGRADADAS_A_FLECHA: frozenset[str] = frozenset({
    "homology", "cohomology",
})

#: Cuantas etiquetas publico el autor.
LAS_DEL_AUTOR = 173

#: LA TANDA DE CURACION: 31 etiquetas decididas a mano sobre los 41 modulos
#: que `lo_que_falta_emerge` daba por «sin nodo».
#:
#: Van aparte de `LAS_DEL_AUTOR` POR EL MISMO MOTIVO que `VERTICES_ANADIDOS`:
#: la guardia sobre el veredicto original tiene que seguir siendo exacta. 173
#: son del autor, 3 los obligo el grafo, y estas 31 salen de una hoja de
#: curacion. Subir el 173 habria borrado lo que esa guardia comprueba.
#:
#: Treinta vienen de un modulo; `lie-algebras` no viene de ninguno —es el
#: dagger de la hoja: el padre que no existia y habia que crear—.
#:
#: NUEVE MODULOS NO PRODUJERON NODO (marca T en la hoja): el teorema de
#: Akra-Bazzi, los cuatro de `Control`, la notacion ordinal, la presentacion
#: por generadores de SimplexCategory, `Data.TypeVec` y `Order.PFilter`.
TANDA_CURACION: frozenset[str] = frozenset({
    # Computability
    "finite-automata", "formal-languages", "partial-recursive-functions",
    "primitive-recursive-functions", "partial-functions",
    # RingTheory
    "different-ideal", "derivations", "homogeneous-ideals",
    "homogeneous-localization",
    # SetTheory
    "zfc-classes", "zfc-sets", "hereditarily-finite-sets",
    # Topology / geometria metrica
    "similarity-transformations", "congruence-transformations",
    "holder-continuity",
    # Algebra
    "lie-algebras", "lie-algebra-morphisms", "character-modules",
    # NumberTheory
    "slash-invariant-forms", "modular-forms", "infinite-places",
    # AlgebraicTopology
    "simplex-category",
    # Analysis
    "unit-circle", "upper-half-plane",
    # Dynamics
    "rotation-number", "flows",
    # Geometry
    "lie-groups", "left-invariant-derivations",
    # AlgebraicGeometry
    "projective-spectrum",
    # LinearAlgebra / ModelTheory
    "collinearity-coplanarity", "semilinear-sets",
})

#: LA TANDA 2 (29-09-2026), aparte por lo mismo que la primera: las guardias
#: sobre las cifras del autor tienen que seguir siendo exactas.
TANDA_CURACION_2: frozenset[str] = frozenset({
    "sets", "monoids", "partial-orders", "ordered-rings",
    "exponential-logarithm", "trigonometric-functions", "finite-sets",
    "finite-sums", "intervals", "convexity", "monoidal-categories",
})

#: LA TANDA 3 (03-10-2026), aparte por lo mismo: la jerarquia algebraica de
#: Mathlib (`scripts/tanda_3.py`). Los cuatro callan en el prompt.
TANDA_CURACION_3: frozenset[str] = frozenset({
    "semigroups", "monoids-with-zero", "semirings", "division-rings",
})

#: CONCEPTOS QUE ESTAN EN EL GRAFO PERO NO OFRECEN NOMBRES AL PROMPT.
#:
#: Tienen nodo, flechas, veredicto y anclas —sirven como prerrequisitos, para
#: la explicabilidad y para la ficha de Lean—, pero no gastan ninguna de las
#: dos plazas de nombres. Medido concepto a concepto el 29-09-2026
#: (`scripts/puerta_de_tanda.py`, `scripts/puerta_de_concurso.py`): ninguno
#: gana aciertos ni en la zona de Herald y docstrings ni en los problemas de
#: concurso de LeanWorkbook, y en Herald desplazaban de la plaza a conceptos
#: que acertaban mas. Son conceptos de ESTRUCTURA: el enunciado dice «sea M
#: un monoide» y lo que hace falta es un lema concreto, no `Monoid`.
#:
#: Decidido por el usuario entre tres opciones, con las dos mediciones
#: delante. Un concepto sale de aqui cuando una medicion con su nulo diga que
#: sus nombres ayudan.
CALLAN_EN_EL_PROMPT: frozenset[str] = frozenset({
    "sets", "monoids", "partial-orders", "ordered-rings", "intervals",
    "monoidal-categories",
    # la tanda 3 entera: entra por la correspondencia F, no por vocabulario
    "semigroups", "monoids-with-zero", "semirings", "division-rings",
})


def ofrece_nombres(clave: str) -> bool:
    """¿Este concepto gasta plaza de nombres en el prompt?

    UNA SOLA REGLA para las dos copias que la aplican: el runtime
    (`Nucleo._nombres_mathlib`) y los bancos (`ofrecidos_de` en
    `scripts/recuperacion_contra_proofnet.py`). Si divergen, la cifra habla
    del medidor y no del sistema.
    """
    return clave not in CALLAN_EN_EL_PROMPT


APICE_FALTANTE: dict[str, dict] = {
    "homology": {
        "apice_correcto": "derived-category",
        "codominio": "graded-objects",
        "componentes": ["algebraic-topology", "exact-sequences",
                        "homological-algebra"],
        "patas": {
            "exact-sequences": "la inclusion de los aciclicos, y el colapso",
            "homological-algebra": "el cociente por cuasi-isomorfismos",
            "algebraic-topology": "las cadenas singulares C_*, que mandan "
                                  "equivalencias debiles a cuasi-isomorfismos",
        },
    },
}

#: LO QUE EL TEST ENCONTRO, y no estaba previsto.
#:
#: El test estructural que decide entre las lecturas (a) y (b) —«¿emite
#: `exact-sequences` alguna flecha, o solo recibe?»— lo pasa: emite tres. No es
#: una cospan, luego la deteccion no es vacia y la lectura del cociente
#: sobrevive.
#:
#: Pero al mirar CUALES emite aparece que la arista que el pushout necesita
#: —`exact-sequences -> homological-algebra`, la inclusion de los aciclicos—
#: NO EXISTE en el grafo. Emite a `abelian-categories`, a `homology` y a
#: `tactic-ring`; y recibe solo de `module-theory`.
#:
#: O sea: al grafo le falta un vertice Y una arista. Lo primero ya se sabia;
#: lo segundo es nuevo.
ARISTA_FALTANTE: tuple[str, str, str] = (
    "exact-sequences", "homological-algebra",
    "la inclusion de los complejos aciclicos, que es una de las dos patas del "
    "pushout que define la categoria derivada",
)

#: Y una prediccion que NO se cumple. Se esperaba que las cuatro variantes se
#: distinguieran por el nivel al que toman el cociente (Ch -> K, K -> D) y que
#: al regenerarlas colapsaran a dos. No: son UN patron de tres componentes mas
#: sus tres subconjuntos de dos, que es lo que emite el detector desde que se
#: habilito la multiplicidad. No hay dos cocientes ahi, hay uno y su conjunto
#: potencia.
NO_SON_DOS_COCIENTES = (
    "las cuatro son {alg-top, exact-seq, hom-alg} y sus tres subconjuntos de "
    "dos, no cuatro niveles de cociente"
)


# ---------------------------------------------------------------------------
# Patrones espurios: no les falta apice, les falta poder tenerlo
# ---------------------------------------------------------------------------
#
# Un hueco sin cotas superiores no significa siempre «falta un concepto». A
# veces significa que el patron no puede tener colimite, y entonces buscarle
# apice es perder el tiempo. Hay que retirarlo, como se retiraron los cuatro de
# `homological-algebra-cat`.

PATRONES_ESPURIOS: dict[tuple[str, ...], str] = {
    ("algebraic-combinatorics", "group-theory", "module-theory"): (
        "`algebraic-combinatorics` NO ES UNA CATEGORIA: esta marcada T porque "
        "no nombra objetos —nadie dice «sea X una combinatoria algebraica»—. "
        "Un co-cono exige un funtor desde CADA componente; sin objetos no hay "
        "funtor, sin funtor no hay pata, y con dos patas de tres no hay "
        "colimite. Lo que el sistema detecto es co-ocurrencia bibliografica "
        "—funciones simetricas, tablas de Young y caracteres del simetrico "
        "aparecen juntos en los tres sitios—: tema compartido, no vertice "
        "compartido"
    ),
    ("algebraic-geometry", "functors", "homological-algebra", "limits",
     "operator-theory"): (
        "dos motivos independientes, cualquiera basta. (a) Contiene `limits`, "
        "ya degradado: esta en el lote de los que hay que regenerar. (b) Lo "
        "que queda tampoco se pega: el unico apice concebible es el mundo no "
        "conmutativo —categorias dg o estables, X |-> Perf(X)— y ahi fallan "
        "dos patas de cuatro. Un objeto de `homological-algebra` es un "
        "complejo, no una categoria; uno de `functors` es un funtor, no una "
        "categoria. Se les pueden forzar patas —el algebra dg de "
        "endomorfismos, el colage— pero ninguna es canonica, y una pata "
        "forzada no es una pata. La de `algebraic-geometry` si existe pero es "
        "CONTRAVARIANTE, el caso Spec. Con dos patas ausentes y una invertida "
        "lo que hay es una cota superior en la literatura, no un co-cono"
    ),
}

#: El vecino verdadero del primer espurio. Sustituyendo la etiqueta T por el
#: vertice que si nombra objetos, el apice existe y ya tenia etiqueta.
VECINO_VERDADERO: dict[tuple[str, ...], dict] = {
    ("algebraic-combinatorics", "group-theory", "module-theory"): {
        "sustituir": ("algebraic-combinatorics", "group-actions"),
        "apice": "representation-theory",
        "lectura": "categoria TOTAL sobre grupos variables: objeto (G, M), "
                   "morfismo (phi, f) con phi : G -> H y f : M -> Res_phi N "
                   "equivariante",
        "patas": {
            "group-actions": "linealizacion, (G, X) |-> (G, k[X]) — en "
                             "Mathlib es Rep.linearization",
            "group-theory": "representacion regular, G |-> (G, k[G]); sobre "
                            "un morfismo phi, su extension lineal",
            "module-theory": "fibra sobre el grupo trivial, M |-> (1, M): un "
                             "modulo es una representacion del grupo trivial",
        },
        "mathlib": "Rep k G para G FIJO; la version sobre G variable es la "
                   "construccion de Grothendieck de la restriccion y hay que "
                   "montarla a mano",
    },
}

#: `functors` sobra en el patron de `sheafed-space-complexes`, y se comprueba.
#:
#: La cuarta pata seria la HACIFICACION, P |-> (X, P^++), y solo existe si
#: `functors` se instancia como PREHACES, [Abiertos(X)^op, Ch(Ab)]. Sin fijar
#: dominio y codominio, `functors` nombra `Cat` y no hay pata.
#:
#: MEDIDO: la variante de cuatro componentes registra colimite, pero los unicos
#: caminos de `functors` al apice son COMPUESTOS Y PASAN POR SUS PROPIAS
#: CO-COMPONENTES (functors -> algebraic-geometry -> arithmetic-geometry -> apice,
#: y functors -> homological-algebra -> apice). Eso no es una pata: es la
#: enfermedad del vertice de segundo nivel, la misma de `limits` y la misma de
#: `homological-algebra-cat`.
FUNCTORS_SOBRA = (
    "sheafed-space-complexes",
    "la pata de `functors` seria la hacificacion y solo existe instanciandolo "
    "como prehaces; sin eso sus unicos caminos al apice pasan por sus propias "
    "co-componentes",
)


#: Restricciones que hay que imponer si la descomposicion usa ciertas
#: operaciones. No son opcionales: son condiciones de existencia.
RESTRICCIONES: dict[str, str] = {
    "producto": "si la descomposicion usa el producto (independencia, tensor "
                "de nucleos), restringir a nucleos S-FINITOS. La composicion y "
                "su asociatividad valen sin hipotesis (Kernel.comp_assoc no las "
                "pide), pero compProd_apply y prod_apply' exigen IsSFiniteKernel",
    "condicionamiento": "si usa condicionamiento o inversion bayesiana, "
                        "restringir los objetos a BORELIANOS ESTANDAR, que es "
                        "donde existe la desintegracion. Eso explica la arista "
                        "con descriptive-set-theory: no es decorativa, es la "
                        "condicion de existencia",
}


# ---------------------------------------------------------------------------
# EL ROL: la columna que faltaba
# ---------------------------------------------------------------------------
#
# `CURACION_INTERNA` saco 36 conceptos marcados `T` —«ni objetos ni flechas»,
# es decir FUERA— que sin embargo eran nodos de pleno derecho, moviendo 284
# flechas de salida y 189 palabras clave. La hoja pregunto si hacia falta una
# sexta marca, `R` de enrutador. El veredicto dice que NO, y la razon es la
# que hay que conservar:
#
#   · si `R` entra en la columna de `marca`, SE PIERDE EL VEREDICTO `T`, que
#     es exactamente lo que impide que manana estos nodos tomen nombres;
#   · y la auditoria que produjo la hoja —marca `T` con hijos— deja de poder
#     ejecutarse, porque ya no habria contradiccion que detectar.
#
# No falta una marca: falta una DISTINCION. El grafo tiene dos clases de nodo
# —concepto y rama— y una sola columna para las dos. Asi que el rol va en
# campo aparte, y la marca se queda intacta diciendo lo que siempre dijo.
#
# La capa ya existia, ademas: los 22 nodos AREA no llevan marca «porque no son
# suyos». Estos 33 son ramas que acabaron en la capa de nodos.
#
# LA REGLA, QUE ES AUDITABLE Y ESTA EN UN TEST: el objeto que encuentre el
# indice NUNCA entra en el nodo-rama. Si es C, S u O, es un hijo nuevo; si es
# F, es evidencia. Un nodo-rama no toma nombre nunca, y por eso puede quedarse
# con su `T` sin contradiccion.
RAMA = "rama"

#: Los 33 nodos-rama. Marca `T` y rol `rama`: el veredicto los deja fuera como
#: objetos y dentro como estructura de enrutamiento, que son dos cosas
#: distintas y por eso caben las dos a la vez.
RAMAS_DECLARADAS: frozenset[str] = frozenset({
    # con un objeto esperando debajo: el hijo nuevo va en `HIJOS_DE_RAMA`
    "computability-theory", "extremal-combinatorics", "matching-theory",
    # con evidencia, no con objeto: lo que el indice encontro es una flecha
    "contour-integration",      # circleIntegral es un operador
    "quadratic-residues",       # legendreSym es un caracter
    "yoneda-lemma",             # CategoryTheory.yoneda es un funtor
    # el objeto ya tiene nodo propio en otro sitio
    "prime-factorization",      # -> unique-factorization
    "proof-theory",             # su objeto es su hijo `fol-deduction`
    # la tanda de retirada medida: rama discutible, se decide midiendo
    "algebraic-combinatorics", "probabilistic-method", "ramsey-theory",
    "analytic-number-theory", "discrete-optimization", "linear-programming",
    "variational-methods",
    # rama declarada, sin mas
    "canonical-forms", "pde-techniques", "residue-theorem",
    "universal-properties", "enumerative-combinatorics", "inclusion-exclusion",
    "algorithm-analysis", "computational-complexity", "formal-verification",
    "np-completeness", "circle-geometry", "compactness-theorem",
    "incompleteness", "diophantine-equations", "prime-number-theorem",
    "convex-optimization", "limit-theorems", "forcing",
})

#: LAS DOS QUE NO SON RAMA SINO RAIZ. Con 143 hijos, `zfc-axioms` no es un
#: concepto: es la raiz fundacional de medio grafo, y su sitio es la capa de
#: las 22 areas. `lean-kernel` es el mismo caso sobre el subarbol del
#: metalenguaje.
#:
#: Si alguna vez se prefiere mantener `zfc-axioms` como nodo, la marca honesta
#: es `C` con `ZFSet` —el universo V si es categoria—, pero su token seria
#: `set`, de los mas genericos de Mathlib, y habria que declararle una keyword
#: estrecha antes. Es la misma leccion que `different`.
A_LA_CAPA_DE_AREAS: frozenset[str] = frozenset({
    "zfc-axioms", "lean-kernel",
})

#: Los tres objetos que el indice encontro bajo una rama y que bajan un nivel
#: a ser hijos suyos, en vez de forzar a la rama a tomar nombre.
#:
#: `turing-degrees` es ademas lo que estaba sosteniendo a `recursion-theory`:
#: al fusionarla con `computability-theory`, el objeto que el indice encontro
#: bajo ella no se pierde — baja un nivel y queda donde debia estar.
HIJOS_DE_RAMA: dict[str, str] = {
    "turing-degrees": "computability-theory",
    "extremal-graphs": "extremal-combinatorics",
    "matchings": "matching-theory",
}

#: LAS DOS FUSIONES QUE SE APLICAN AHORA. `FUSIONES` las declaraba desde hace
#: tiempo —las ocho— pero ninguna se habia aplicado: los ocho seguian siendo
#: nodo vivo. El veredicto manda aplicar estas dos, y solo estas dos.
#:
#: OJO CON `proof-theory`: `FUSIONES` dice que se funde con `fol-deduction` y
#: el veredicto dice que se queda como RAMA con `fol-deduction` de hijo. Gana
#: el veredicto, que es posterior y mas fino: fundirlo perderia el enrutado.
#: Las otras cinco siguen declaradas y sin aplicar, que es como estaban.
FUSIONES_APLICADAS: frozenset[str] = frozenset({
    "sequent-calculus",     # -> fol-deduction; 3 hijos, 0 sueltos
    "recursion-theory",     # -> computability-theory; 5 hijos, 0 sueltos
})

#: Etiquetas que cambiaron de nombre. La vieja se queda en `VEREDICTO` con la
#: marca que le puso el autor —el veredicto es un dato editorial— y la nueva
#: entra aparte, en `DEL_VEREDICTO_48`.
RENOMBRADAS: dict[str, str] = {
    "cardinal-arithmetic": "cardinals",
}

#: TODO LO QUE YA NO ES NODO DEL GRAFO, con el motivo. Las guardias que
#: comprueban «cada veredicto es un nodo» miran aqui: sin esta lista, aplicar
#: una fusion declarada hace fallar un test que en realidad estaba pidiendo
#: justo eso.
RETIRADAS_DEL_GRAFO: dict[str, str] = dict(
    {k: "fusion con `%s`" % FUSIONES[k] for k in FUSIONES_APLICADAS},
    **{k: "renombrada a `%s`" % v for k, v in RENOMBRADAS.items()})

#: Vertices que entraron POR EL VEREDICTO SOBRE LAS 48, no por el del autor.
#:
#: Van aparte por el mismo motivo que `VERTICES_ANADIDOS` y `TANDA_CURACION`:
#: la guardia sobre las 173 del autor tiene que seguir siendo exacta. Subir
#: el 173 o tocar su reparto de marcas habria borrado lo que esa guardia
#: comprueba — que es precisamente lo que publico el autor y cuando.
DEL_VEREDICTO_48: frozenset[str] = frozenset({
    "cardinals",
    "turing-degrees", "extremal-graphs", "matchings",
})

#: NOMBRES QUE EL ARBOL LOCAL NO PUEDE VERIFICAR, y por que se anotan aparte.
#:
#: El veredicto sobre las 48 se hizo contra Mathlib4 `17019dc` (14 sep 2026).
#: El arbol que este repositorio compila es `401ee04`, de MARZO: seis meses
#: antes. `ProbabilityTheory.IsBrownianReal` existe en el primero y no en el
#: segundo, asi que `#check` lo rechazaria aqui y el indice de sustantivos
#: tampoco lo ve. Es exactamente la caducidad que la hoja predijo, solo que
#: al reves de lo habitual: no es que el nombre no exista, es que ESTE ARBOL
#: SE QUEDO ATRAS.
#:
#: Va aparte para que no contamine `vocabulario_verificado`: un nombre que no
#: se puede comprobar aqui NO es lo mismo que uno comprobado, y mezclarlos
#: seria el fallo que ese modulo existe para impedir. Cuando el repositorio
#: actualice Mathlib, esta tabla deberia quedarse vacia sola.
SIN_VERIFICAR_EN_ESTE_ARBOL: dict[str, str] = {
    "ProbabilityTheory.IsBrownianReal":
        "Probability/BrownianMotion/Basic.lean:302 en el arbol 17019dc "
        "(14 sep 2026). El arbol local es 401ee04 (7 mar 2026) y no tiene "
        "el directorio BrownianMotion",
}

#: POR QUE CADUCA CADA `lean=None`, que no es lo mismo en todos.
#:
#: Un `lean=None` es una decision escrita —«ese nombre no existe en
#: Mathlib»— y una decision sobre lo que una biblioteca NO tiene caduca sola
#: cada vez que la biblioteca crece. Pero no todas: hay dos que no pueden
#: caducar nunca, y por razones distintas entre si.
#:
#: Sin esta distincion las dos volvian a la hoja en cada pasada, a que alguien
#: comprobase otra vez algo que no puede cambiar.
NUNCA_CADUCA: dict[str, str] = {
    "homotopy-type-theory":
        "IMPOSIBLE por fundamento, no por biblioteca: `Eq : Prop` tiene "
        "irrelevancia de pruebas definicional, luego UIP es teorema y la "
        "univalencia es inconsistente. Ninguna version futura de Mathlib lo "
        "cambia porque no es cosa de Mathlib",
    "cic":
        "IMPOSIBLE por construccion: el CIC es aquello EN LO QUE Mathlib esta "
        "escrito, no algo que Mathlib pueda declarar. `lambda-calculus` lleva "
        "hoy el mismo `lean=None` y NO es el mismo caso — el calculo lambda "
        "si es formalizable como objeto dentro de Lean, asi que aquel es un "
        "hueco de biblioteca corriente y este no",
}


def rol(etiqueta: str) -> Optional[str]:
    """`rama` si el nodo es estructura de enrutamiento; `None` si es concepto.

    Va aparte de `marca` a proposito. Ver el comentario de `RAMAS_DECLARADAS`.
    """
    return RAMA if etiqueta in RAMAS_DECLARADAS else None


def es_rama(etiqueta: str) -> bool:
    return etiqueta in RAMAS_DECLARADAS


def caduca(etiqueta: str) -> bool:
    """Si su `lean=None` puede dejar de ser verdad cuando Mathlib crezca."""
    e = VEREDICTO.get(etiqueta)
    if e is None or e.lean is not None:
        return False
    return etiqueta not in NUNCA_CADUCA


def marca(etiqueta: str) -> Optional[str]:
    e = VEREDICTO.get(etiqueta)
    return e.marca if e else None


def vertices() -> list[str]:
    """Las etiquetas que son vertices legitimos del grafo categorico."""
    return sorted(k for k, v in VEREDICTO.items() if v.es_vertice)


def aristas() -> list[str]:
    """Las etiquetas que son FUNTORES: aristas EN EL AMBIENTE DE ESTE GRAFO.

    No son aristas en absoluto — en `Arrow C` las flechas son objetos, y en
    `C ⥤ D` los funtores lo son. Probado en `FlechasComoObjetos.lean`; ver el
    docstring del modulo.
    """
    return sorted(k for k, v in VEREDICTO.items() if v.es_arista)


def recuento() -> dict[str, int]:
    from collections import Counter
    return dict(Counter(v.marca for v in VEREDICTO.values()))
