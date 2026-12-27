# -*- coding: utf-8 -*-
"""Qué capacidades se ejecutan para una consulta, y por qué.

EL PROBLEMA QUE RESUELVE
------------------------
El sistema tiene una docena de capacidades —inyectar nombres de Mathlib,
elegir premisas, ordenar la cascada, buscar ejemplos, revisar la sintaxis— y
hasta aquí la decisión de cuál corre estaba repartida en `if`s por mil líneas
de `core.py`. Eso tiene dos consecuencias malas: nadie puede decir de un
vistazo qué corre para una consulta dada, y —peor— una capacidad que se midió
PEOR QUE NO HACER NADA se sigue ejecutando porque su `if` sigue ahí.

LA REGLA, Y ES UNA SOLA
-----------------------
Una capacidad se ejecuta si y sólo si:

    1. su guarda dice que aplica a esta consulta, Y
    2. su EVIDENCIA gana a su MODELO NULO.

La condición 2 no se negocia y no depende de la consulta. Una capacidad que
mide peor que su nulo está APAGADA siempre, aunque su guarda diga que sí,
aunque alguien esté convencido de que ayuda. Y una capacidad SIN evidencia
sólo corre si es gratis: si cuesta una llamada al modelo o una compilación de
Lean, no se gasta en algo que nadie ha medido.

Esto hace al decisor honesto POR CONSTRUCCIÓN. No puede encender algo que
mide peor que no hacer nada, porque lee el veredicto de los ficheros de
medición en vez de llevarlo escrito a mano.

LO QUE APAGÓ, Y DÓNDE QUEDÓ
---------------------------
Al leer la evidencia salieron diez capacidades que NO batían a su nulo, cuatro
de ellas en producción. La más cara:

    orden de la cascada por área   posición media 1,262
    el nulo (simp primero)         posición media 1,091

O sea que la regla que decidía en qué orden probar las tácticas hacía falta
MÁS invocaciones de Lean que probar `simp` y seguir por frecuencia. Comparar dos
versiones de la misma idea —que era lo que se había medido antes— no es una
medición.

Las diez se quitaron del código el 2026-09-21. Su registro, con la cifra y el
nulo de cada una y el commit donde sigue su código, está en
`data/descartado.json`.

UNA GUARDA NO ES UN ADORNO: PARTE EL PROMEDIO
---------------------------------------------
La condición 1 hace más trabajo del que parece. Los rasgos del árbol de la
consulta suman +0,8 puntos sobre los n-gramas EN PROMEDIO — poco. Pero en el
5,9 % de consultas donde los n-gramas no aciertan ni un lema, la estructura
sola cubre el 12,9 % contra el 3,4 % del nulo. El promedio diluía eso entre el
94 % de casos donde el léxico ya funciona.

Por eso hay DOS capacidades de sintaxis y no una: la de siempre, justificada
por el promedio, y la que sólo entra cuando el léxico calla, justificada por
el estrato. Sintaxis y semántica no compiten por el mismo puesto.

EL MODELO NULO DEL PROPIO DECISOR
---------------------------------
Es «ejecutarlo todo», y está implementado en `decidir_todo()`. Sin él, decir
que el decisor ahorra no significaría nada. Lo que se compara es COSTE:
llamadas al modelo y compilaciones de Lean por consulta. La calidad no se
compara aquí —haría falta gastar API y Lean— y el argumento de que no baja es
el de la regla: lo que se apaga se apagó porque se midió que no batía a no
hacerlo.
"""
from __future__ import annotations

import json
import pathlib
from dataclasses import dataclass, field
from typing import Callable, Optional

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"

#: Lo que cuesta ejecutar una capacidad. Es lo que decide qué pasa cuando no
#: hay evidencia: lo gratis se ejecuta, lo caro no.
LOCAL = "local"
LLAMADA = "llamada al modelo"
COMPILADO = "compilado de Lean"


@dataclass(frozen=True)
class Evidencia:
    """De dónde sale el veredicto de una capacidad.

    `ruta` es el camino de claves dentro del JSON hasta el número. Se guarda
    el CAMINO y no el número para que el veredicto se recalcule al volver a
    medir: un número copiado a mano envejece en silencio, que es exactamente
    lo que este módulo existe para impedir.
    """
    fichero: str
    metrica: str
    ruta_real: tuple
    ruta_nulo: tuple
    #: fichero del nulo, si vive en otra medición
    fichero_nulo: Optional[str] = None
    #: en «posición media de la táctica que cierra», menos es mejor
    mas_es_mejor: bool = True
    #: qué se comparó, en una línea, para el informe
    contra: str = "el modelo nulo"


@dataclass
class Veredicto:
    real: Optional[float] = None
    nulo: Optional[float] = None
    gana: Optional[bool] = None
    motivo: str = ""


@dataclass
class Capacidad:
    nombre: str
    que_hace: str
    coste: str
    evidencia: Optional[Evidencia] = None
    #: cuándo APLICA a una consulta. None = siempre.
    guarda: Optional[Callable[["Contexto"], bool]] = None
    #: dónde vive en el código, para poder ir a mirarlo
    donde: str = ""
    #: ¿es el PROPOSITO del sistema en vez de un extra?
    #:
    #: La regla «sin evidencia y cara -> apagada» es la correcta para un
    #: anadido, cuyo nulo es no hacerlo. Para el nucleo no: el nulo de
    #: «verificar con Lean» seria «responder sin verificar», que es otro
    #: sistema, no una version mas barata de este. Marcarlo aqui no lo exime
    #: de medicion —`banco_fidelidad.py` y `ablacion_nucleo.py` son sus
    #: medidas— sino que dice que esta decision no es del decisor.
    nucleo: bool = False
    #: por que no hay evidencia comparable, cuando la hay pero no encaja
    sin_evidencia_porque: str = ""
    #: medida, gana a su nulo, y AUN ASI no esta cableada. Por que.
    #:
    #: Hace falta porque «bate a su nulo» y «corre» son cosas distintas, y
    #: confundirlas es como se cuela el peor error de este catalogo: acreditar
    #: a lo que corre la medicion de lo que no corre. Si esto lleva texto, la
    #: capacidad sale APAGADA por mucho que su evidencia gane, y el texto dice
    #: donde esta medido que no paga.
    fuera_del_camino: str = ""


@dataclass
class Contexto:
    """Lo que se sabe de la consulta ANTES de gastar nada."""
    consulta: str = ""
    es_matematica: bool = True
    area: str = ""
    #: los rasgos de `nucleo.sintaxis.revisar`, si se calcularon
    rasgos: dict = field(default_factory=dict)
    #: ¿el emparejador léxico no encontró NADA para esta consulta?
    #:
    #: Es el corte que separa las dos capacidades de sintaxis: en el promedio
    #: los rasgos del árbol suman poco, pero en el estrato donde el léxico
    #: calla suman mucho. Una guarda que mira este campo es lo que permite
    #: encender la segunda sin encender la primera de más.
    lexico_mudo: bool = False
    hay_lean: bool = True
    hay_modelo: bool = True


def _cifra(x: float) -> str:
    """Una cifra como se escribe en castellano: coma decimal, sin ceros de más.

    18.0 -> «18»   ·   1.262 -> «1,262»   ·   7.78 -> «7,78»
    """
    if abs(x - round(x)) < 5e-4:
        return "%d" % round(x)
    return ("%.3f" % x).rstrip("0").rstrip(".").replace(".", ",")


@dataclass
class Decision:
    activas: list = field(default_factory=list)
    apagadas: list = field(default_factory=list)
    motivos: dict = field(default_factory=dict)
    veredictos: dict = field(default_factory=dict)

    @property
    def coste(self) -> dict:
        """Cuántas llamadas y compilados implica esta decisión."""
        c = {LLAMADA: 0, COMPILADO: 0, LOCAL: 0}
        for cap in self.activas:
            c[cap.coste] = c.get(cap.coste, 0) + 1
        return c


# ═══════════════════════════════════════════════════════════════════════════
# EL CATALOGO
# ═══════════════════════════════════════════════════════════════════════════
def _hay_repl() -> bool:
    import os
    try:
        from nucleo.lean.sesion import _ruta_repl
        return os.path.exists(_ruta_repl())
    except Exception:                                          # noqa: BLE001
        return False


def _tiene_notacion(ctx: Contexto) -> bool:
    return not ctx.rasgos.get("sin_notacion", 1)


def _lexico_mudo_y_hay_notacion(ctx: Contexto) -> bool:
    return ctx.lexico_mudo and _tiene_notacion(ctx)


CAPACIDADES: list[Capacidad] = [
    Capacidad(
        nombre="revision_de_sintaxis",
        que_hace="mira si la notación de la consulta está bien escrita y avisa"
                 " de delimitadores descasados antes de formalizar",
        coste=LOCAL,
        donde="nucleo/sintaxis/revision.py",
        evidencia=Evidencia(
            fichero="sintaxis_falsos_positivos.json",
            metrica="caza de roturas (%)",
            ruta_real=("tasa_caza",), ruta_nulo=("nulo_moneda",),
            contra="una moneda que rechaza a la misma tasa"),
    ),
    Capacidad(
        nombre="rasgos_de_sintaxis_para_lemas",
        que_hace="añade los rasgos del árbol de la consulta a los n-gramas"
                 " para elegir qué lemas ofrecer",
        coste=LOCAL,
        donde="nucleo/sintaxis/rasgos.py",
        guarda=_tiene_notacion,
        evidencia=Evidencia(
            fichero="sintaxis_de_consulta_contra_lemas.json",
            metrica="cobertura de lemas (%)",
            ruta_real=("resultados", "las dos", 0),
            ruta_nulo=("resultados", "n-gramas", 0),
            contra="los n-gramas solos, que es lo que ya había"),
        # SE ACREDITABA LO QUE NO HACE (14-11-2026). Con notación en la
        # consulta el decisor la daba por «corrió» y el panel del alumno lo
        # decía, pero ningún paso del camino servido ofrece lemas con estos
        # rasgos: la revisión de la notación los calcula y solo los lee la
        # guarda de aquí. Las premisas de la cascada salen del léxico y de la
        # frecuencia (`nucleo/lean/premisas.py`). La medición es fuera de línea.
        fuera_del_camino=(
            "los rasgos del árbol se calculan, pero ningún paso del camino"
            " servido ofrece lemas con ellos; está medida fuera de línea"
            " (data/sintaxis_de_consulta_contra_lemas.json)"),
    ),
    Capacidad(
        nombre="rasgos_de_sintaxis_cuando_el_lexico_calla",
        que_hace="ofrece lemas a partir del árbol SOLO en las consultas donde"
                 " el emparejador léxico no encuentra nada",
        coste=LOCAL,
        donde="nucleo/sintaxis/rasgos.py",
        guarda=_lexico_mudo_y_hay_notacion,
        # POR QUE ESTA CAPACIDAD EXISTE APARTE DE LA DE ARRIBA. En el
        # PROMEDIO los rasgos del arbol suman +0,8 puntos sobre los n-gramas,
        # que es real pero poco. Ese promedio esconde el reparto: en el 5,9 %
        # de consultas donde los n-gramas no aciertan NI UN lema, la
        # estructura sola cubre el 12,9 % contra el 3,4 % del nulo, y las dos
        # juntas el 21,1 %. Sintaxis y semantica no compiten por el mismo
        # puesto: se reparten el trabajo, y el reparto solo se ve estratificando.
        evidencia=Evidencia(
            fichero="sintaxis_de_consulta_contra_lemas.json",
            metrica="cobertura donde el léxico no acierta nada (%)",
            ruta_real=("estrato_sin_lexico", "resultados", "ESTRUCTURA", 0),
            ruta_nulo=("estrato_sin_lexico", "resultados", "nulo", 0),
            contra="los lemas más frecuentes, en ese mismo estrato"),
        # Igual que la de arriba (14-11-2026): no hay en el camino servido un
        # paso que ofrezca lemas a partir del árbol, así que no se acredita.
        fuera_del_camino=(
            "ningún paso del camino servido ofrece lemas a partir del árbol;"
            " está medida fuera de línea"
            " (data/sintaxis_de_consulta_contra_lemas.json)"),
    ),
    Capacidad(
        nombre="clasificacion_por_palabras_clave",
        que_hace="asigna un área contando palabras clave, y con ella el agente"
                 " de esa área",
        coste=LOCAL,
        # ESTO ES LO QUE CORRE DE VERDAD, y no estaba en el catalogo. Antes
        # estaba en el sitio de `reconocedor_de_area`, que apuntaba aqui con
        # `donde` pero citaba la medicion de OTRO modulo —el de
        # graph/reconocedor.py, que no esta cableado—. Cada una con la suya.
        donde="nucleo/multi_agent/specialized_agent.py::classify_query",
        evidencia=Evidencia(
            fichero="emparejamiento.json",
            metrica="acierto de área, equilibrado (%)",
            ruta_real=("area_equilibrada",),
            ruta_nulo=("nulo_mayoria_equilibrada",),
            contra="responder siempre «algebra», que es la clase mayoritaria"),
        # POR QUE EL NULO ES EL EQUILIBRADO Y NO EL CRUDO. Esta funcion, si
        # ninguna palabra clave aparece, devuelve "algebra" — o sea que su
        # desempate ES el modelo nulo. Y el banco de 3 000 consultas es 89 %
        # algebra, asi que en crudo el nulo saca 85,12 % (sobre las 2 358 que
        # se juzgan) y le gana por 25 puntos: en esa metrica no se puede
        # distinguir el trabajo del sesgo. El acierto equilibrado —la media de
        # los aciertos DENTRO de cada area— es el que separa las dos cosas, y
        # ahi el nulo se hunde al 33,33 % y esto queda 28,7 puntos por encima
        # (62,07 %). La misma cifra sale en el artefacto como «Area de la
        # consulta · equilibrada · 1,86x».
    ),
    # SIGUE ENCENDIDA, Y AHORA SE SABE LO QUE NO SE SABE.
    #
    # La evidencia que la enciende mide PUNTERÍA: de los nombres que ofrece,
    # cuántos usa la formalización de oro. 21,6 % contra un nulo de 1,5 %.
    # Eso está bien medido y no ha cambiado.
    #
    # Lo que no medía —y era la pregunta abierta del repositorio— es si eso
    # hace que LEAN ACEPTE MÁS. Ya está medido, y la respuesta es NO SE VE:
    #
    #     `scripts/campana_de_grabacion.py`, 20 consultas en español donde el
    #     grafo sí habla, las mismas dos veces, Lean de juez, $3,42:
    #
    #         completo          12 de 20 verifican  (60 %)
    #         sin-vocabulario   11 de 20 verifican  (55 %)
    #
    #         rescata 3 · rompe 2 · empatan 15
    #
    # Cinco pares discordantes repartidos 3-2 es lo que da una moneda. El
    # vocabulario CAMBIÓ lo que el modelo escribió en 19 de los 20 —sólo un
    # par salió con código idéntico— pero no movió el veredicto en una
    # dirección consistente.
    #
    # NO SE APAGA, y el motivo es el criterio, no el apego: la regla de este
    # módulo es apagar lo que MIDE PEOR QUE SU NULO, y esto no mide peor —mide
    # IGUAL dentro del ruido de n=20, sobre un banco que además le favorece
    # porque las consultas se eligieron entre las que el grafo sabe contestar.
    # Un empate no es una derrota, y su evidencia de puntería sigue en pie.
    #
    # LO QUE HARÍA FALTA para zanjarlo: del orden de 200 pares para ver un
    # efecto de 10 puntos, que a $0,088 por ejecución son unos $35. Hasta
    # entonces, la afirmación honesta es «ofrece los nombres correctos» y NO
    # «hace que Lean verifique más».
    Capacidad(
        nombre="nombres_de_mathlib_en_el_prompt",
        que_hace="inyecta nombres de Mathlib verificados en el prompt de"
                 " formalización",
        coste=LOCAL,
        donde="nucleo/core.py::_find_relevant_context",
        evidencia=Evidencia(
            fichero="recuperacion_proofnet.json",
            metrica="precisión de los nombres (%)",
            ruta_real=("resultados", "lexico", "precision"),
            ruta_nulo=("resultados", "nulo", "precision"),
            contra="ofrecer los nombres más frecuentes de Mathlib"),
    ),
    # LOS MAPAS CURADOS DE MATHLIB (`docs/*.yaml`), al lado del carcaj.
    #
    # La pregunta del usuario (23-10-2026): ¿somos redundantes haciendo el
    # carcaj, si Mathlib ya tiene su mapa? Para NOMBRAR, si: con la misma vara
    # que la capacidad de arriba, una busqueda lexica sobre los mapas empata
    # con el carcaj a igual volumen (61 contra 64 sobre ProofNet, p = 0,86) y
    # acierta en enunciados distintos, asi que juntos cubren mas —21,2 % frente
    # a 16,6 %, sin quitar en ninguno—. Y traen teoremas, que el carcaj no.
    #
    # SE DECIDIO ANTES DE MEDIR EL EFECTO EN LEAN: la campaña
    # `scripts/mapas_en_la_verificacion.py` (Haiku 5.5, pares con y sin los
    # mapas) la QUITA si con mapas verifican significativamente menos; un
    # empate no la apaga, igual que con el vocabulario del carcaj.
    Capacidad(
        nombre="mapas_de_mathlib_en_el_prompt",
        que_hace="añade al prompt de formalización los nombres de los mapas"
                 " curados de Mathlib cuyos temas nombra la pregunta",
        coste=LOCAL,
        donde="nucleo/core.py::_math_via_lean · nucleo/lean/mapas.py",
        evidencia=Evidencia(
            fichero="mapas_de_mathlib_contra_el_carcaj.json",
            metrica="precisión de los nombres de los mapas (%)",
            ruta_real=("resultados", "proofnet_en", "mapas", "precision"),
            ruta_nulo=("resultados", "proofnet_en", "nulo", "precision"),
            contra="ofrecer los nombres más frecuentes del grafo"),
    ),
    # LO QUE EL GRAFO PONE EN EL PROMPT DE SISTEMA, QUE NO ESTABA EN EL CATALOGO.
    #
    # `LLMClient.generate` añade al prompt de sistema el dict de
    # `_find_relevant_context` entero, bajo «Contexto actual»: los conceptos
    # emparejados, sus prerrequisitos, las tácticas y estrategias vecinas y el
    # pilar. Va en cada llamada del camino de formalización, y en todas las
    # ramas de todas las campañas, también en `sin-vocabulario`, que solo quita
    # los nombres. Por eso el «107 contra 107» aísla los nombres y no esto.
    #
    # Lo encontró `scripts/lazos_del_carcaj.py` el 10-11-2026. Corre porque es
    # gratis y corría ya: quitarlo sin medir sería cambiar lo servido a
    # ciegas. Su medición es la rama `sin-grafo` de la campaña.
    Capacidad(
        nombre="contexto_del_grafo_en_el_sistema",
        que_hace="pone en el prompt de sistema de cada llamada al modelo lo que"
                 " el grafo saca de la consulta: los conceptos emparejados, sus"
                 " prerrequisitos, las tácticas y estrategias vecinas y el pilar",
        coste=LOCAL,
        donde="nucleo/llm/client.py::_format_context",
        sin_evidencia_porque=(
            "no se ha medido nunca por separado: va en todas las ramas de todas"
            " las campañas, así que ninguna comparación lo aísla. Lo mide la"
            " rama `sin-grafo` de `scripts/campana_de_grabacion.py`, que gasta"
            " API"),
    ),
    Capacidad(
        nombre="contexto_estructural_en_el_prompt",
        que_hace="repite en el prompt de formalización, en inglés y con su"
                 " rótulo, lo que el grafo sabe por sus ARISTAS: prerrequisitos,"
                 " tácticas conectadas y el concepto compuesto con los conceptos"
                 " que lo acompañan",
        coste=LLAMADA,
        donde="nucleo/core.py::_bloque_estructural",
        # Hasta el 10-11-2026 este motivo decía que estos campos no los leía
        # nadie; llegan por el prompt de sistema. La medición está preparada:
        # la rama `con-estructura` de `scripts/campana_de_grabacion.py`. Lo
        # medido que empeoró: los 12 nodos de `interpretacion.py` y los nodos
        # de cobertura. El texto de abajo lo lee el alumno (15-11-2026).
        sin_evidencia_porque=(
            "está apagado: su efecto solo se ve en lo que el modelo escribe, eso"
            " cuesta una llamada, y añadir texto correcto al prompt puede"
            " empeorar —se midió dos veces—. Los mismos datos ya le llegan al"
            " modelo por el prompt de sistema"
            " (`contexto_del_grafo_en_el_sistema`)"),
    ),
    Capacidad(
        nombre="premisas_hibridas",
        que_hace="elige qué premisas de Mathlib ofrecer combinando léxico y"
                 " frecuencia",
        coste=LOCAL,
        donde="scripts/premisas_sin_simp.py",
        evidencia=Evidencia(
            fichero="premisas_sin_simp.json",
            metrica="precisión de premisas",
            ruta_real=("global", "HIBRIDO", "precision"),
            ruta_nulo=("global", "nulo", "precision"),
            contra="las premisas más frecuentes"),
    ),
    Capacidad(
        nombre="cascada_por_estado",
        que_hace="aplica la cascada al estado de cada sorry en una sesión de"
                 " Lean viva, en vez de compilar un fichero por sorry; el"
                 " fichero sigue confirmando cada cierre",
        coste=COMPILADO,
        donde="nucleo/lean/cascada_sesion.py::resolver",
        # SOLO SI HAY REPL: sin el binario la sesión no abre, y `resolver`
        # volvería al fichero de todas formas; la guarda lo dice antes.
        guarda=lambda ctx: ctx.hay_lean and _hay_repl(),
        # La cifra real SOLO EXISTE si no se perdió ningún cierre: el banco
        # escribe `segundos_B_si_no_pierde` como null cuando pierde uno. Así
        # una medición que pierda cierres apaga esto sola, aunque sea más
        # barata: un canal rápido que cierra menos no es el mismo sistema.
        evidencia=Evidencia(
            fichero="cascada_por_estado.json",
            metrica="segundos de la cascada, sin perder ningún cierre",
            ruta_real=("segundos_B_si_no_pierde",),
            ruta_nulo=("segundos_A",),
            mas_es_mejor=False,
            contra="la cascada en fichero, un compilado por sorry"),
    ),
    Capacidad(
        nombre="mathlib_entero_ante_error",
        que_hace="si la cabecera recortada da ERROR, vuelve a compilar con"
                 " `import Mathlib` entero antes de revisar con el modelo, y se"
                 " queda con eso si compila sin errores",
        coste=COMPILADO,
        donde="nucleo/core.py::_mathlib_entero_si_compila",
        guarda=lambda ctx: ctx.hay_lean,
        # Lo que se cuenta son los ERROR de la campaña del 29-10 que, por el
        # camino servido, terminan compilando sin errores (SUCCESS o SORRY):
        # con el reintento contra sin él, sobre los mismos códigos. Lo mide
        # `scripts/reintento_con_mathlib_entero.py` con el código de verdad.
        evidencia=Evidencia(
            fichero="reintento_con_mathlib_entero_2026-11-07.json",
            metrica="ERROR del 29-10 que compilan sin errores",
            ruta_real=("resumen", "sin_errores_con_reintento"),
            ruta_nulo=("resumen", "sin_errores_sin_reintento"),
            contra="la cabecera recortada sola"),
    ),
    Capacidad(
        nombre="vecinos_en_el_lazo",
        # en el código: la fuente D1v, detrás de D0 (la cascada)
        que_hace="en la búsqueda paso a paso, cuando la cascada de tácticas no"
                 " cierra un estado de la prueba, prueba las tácticas enteras"
                 " que cerraron estados parecidos",
        coste=LOCAL,
        donde="nucleo/lazo/proponentes.py::D1Vecinos",
        # Medido sin modelo en `scripts/fuentes_del_lazo.py`: 60 estados raíz
        # de prueba, mismo presupuesto. D0+D1v verifica 48 contra 41 de D0,
        # +7 −0, p = 0,016, y con MENOS llamadas a Lean (13,0 contra 14,6).
        evidencia=Evidencia(
            fichero="fuentes_del_lazo.json",
            metrica="estados raíz verificados por el lazo",
            ruta_real=("D0+D1v",), ruta_nulo=("D0",),
            contra="el lazo sólo con la cascada"),
        fuera_del_camino=(
            "bate a su nulo dentro de la búsqueda paso a paso, pero esa búsqueda"
            " no está en el camino que responde: falta medirla con el modelo"),
    ),
    Capacidad(
        nombre="etiquetado_phi",
        # en el código y en los documentos: φ
        que_hace="etiqueta cada estado de una prueba hecha paso a paso con los"
                 " conceptos del grafo cuyas constantes usa, para explicar al"
                 " alumno qué cambió en cada paso",
        coste=LOCAL,
        donde="nucleo/lazo/phi.py",
        # EXPLICA, NO BUSCA (§9): se evalúa por exactitud, y la exactitud NO
        # está medida. Lo que sí está medido (`scripts/phi_de_estados.py`):
        # leer constantes cubre 168 de 168 estados frente a 21 del texto, pero
        # es hueco —145 de 150 de LeanWorkbook se etiquetaban sólo con el tipo
        # de número—; sin los tipos portadores, 5 contra 5. La muestra para
        # revisar a mano está en `data/phi_muestra_para_revisar.json`.
        evidencia=None,
        sin_evidencia_porque=(
            "su exactitud la tiene que revisar alguien leyendo; la cobertura"
            " automática no dice si una etiqueta es pertinente"),
        fuera_del_camino=(
            "explica las pruebas de la búsqueda paso a paso, que no está en el"
            " camino que responde"),
    ),
    Capacidad(
        nombre="lazo_por_pasos",
        # en el código: D0 (la cascada) y D3 (el modelo) proponen sobre la
        # categoría de estados; el fichero da el veredicto
        que_hace="cuando la primera formalización no verifica, busca la prueba"
                 " paso a paso: la cascada de tácticas y el modelo proponen, una"
                 " sesión de Lean prueba cada táctica y el fichero entero da el"
                 " veredicto",
        coste=LLAMADA,
        donde="nucleo/lazo/mediador.py::Mediador",
        # SIN EVIDENCIA TODAVÍA, y se dice. La evidencia será la puerta del
        # paso 3 con modelo (`scripts/lazo_por_pasos.py --con-api`), que
        # escribirá `lazo_por_pasos.con_api.json` con las ramas A (lo servido)
        # y B (el lazo); entonces se pone aquí `Evidencia(fichero=…,
        # ruta_real=("B",), ruta_nulo=("A",))`. Apuntar ya a un fichero que no
        # existe es una ruta rota, y `test_ninguna_ruta_de_evidencia_esta_rota`
        # lo impide con razón.
        #
        # El suelo sin API (`lazo_por_pasos.sin_api.json`) NO sirve de
        # evidencia: mide la búsqueda SIN modelo contra el código que el
        # modelo ya había escrito, que es otra pregunta.
        evidencia=None,
        sin_evidencia_porque=(
            "la puerta con modelo del paso 3 no se ha corrido todavía; el suelo"
            " sin API mide otra cosa"),
        # (la «puerta con modelo» del paso 3: `scripts/lazo_por_pasos.py --con-api`)
        fuera_del_camino=(
            "está construido y probado contra Lean, pero falta medirlo con el"
            " modelo, y algo que gasta llamadas no entra en el camino que"
            " responde solo por estar construido"),
    ),
    Capacidad(
        nombre="modelo_de_orden_de_cascada",
        que_hace="ordena las tácticas de la cascada con un modelo entrenado"
                 " sobre 9 488 pares (estado de la prueba → táctica) de"
                 " LeanWorkbook",
        coste=LOCAL,
        # OJO: la evidencia NO es `modelo_en_la_cascada.json`, aunque ahi haya
        # una columna que se llama «modelo». Ese modelo se entreno sobre
        # pruebas de una linea de Mathlib y este sobre LeanWorkbook: son dos
        # modelos distintos sobre datos distintos, y usar el numero de uno
        # para respaldar al otro seria justo el error que este modulo existe
        # para impedir. La medicion propia de ESTE es tactic_ranker_report.
        donde="nucleo/lean/solver_cascade.py::TacticRanker",
        evidencia=Evidencia(
            fichero="tactic_ranker_report.json",
            metrica="acierto de la táctica",
            ruta_real=("accuracy",), ruta_nulo=("baseline_mayoritaria",),
            contra="responder siempre la táctica mayoritaria, nlinarith"),
    ),
    Capacidad(
        nombre="lo_que_lean_uso_en_el_grafo",
        que_hace="decodifica al grafo lo que Lean dice que usó: las constantes"
                 " del enunciado y de la prueba ya elaborada se llevan a los"
                 " nodos que denotan, y eso —no las palabras de la consulta— es"
                 " lo que el alumno ve como «qué usó Lean»; queda apuntado en"
                 " la traza",
        coste=LOCAL,
        donde="nucleo/graph/codificacion.py::decodificar",
        # NO COMPITE POR SUBIR LA TASA: decide qué se enseña, y la orden que se
        # añade al fichero va detrás de la auditoría, así que no toca el
        # veredicto. Su comprobación no es un nulo sino la ida y vuelta
        # —decodificar(codificar(nodo)) contiene al nodo—, en pytest y pasando
        # por Lean (`scripts/lo_que_lean_uso.py`). NINGÚN MODELO LEE LA TRAZA:
        # la vuelta hacia los modelos (memoria por concepto) no está construida.
        evidencia=None,
        sin_evidencia_porque=(
            "no es una apuesta por verificar más: es una garantía de lo que se"
            " enseña, y no se mide contra un nulo sino con la ida y vuelta por"
            " Lean de cada ancla (`data/lo_que_lean_uso_2026-11-10.json`)"),
    ),
    # OTRO INTENTO, Y QUIÉN LO PIDE (27-12-2026). En 182 de los 191 parciales de
    # la campaña del 29-10 el modelo dejaba la prueba entera en `sorry`: no se
    # había equivocado, no lo había intentado. Volver a pedírselo desde cero es lo
    # que más sube la tasa de todo lo medido. Con campañas ya grabadas sobre las
    # mismas 392 consultas (`scripts/varios_intentos.py`).
    Capacidad(
        nombre="varios_intentos",
        que_hace="si Lean no verifica, el modelo escribe la formalización otra vez"
                 " desde cero, hasta tres intentos y con dos prompts distintos, y se"
                 " entrega el mejor",
        coste=LLAMADA,
        donde="nucleo/core.py::_intentar · nucleo/intento.py",
        evidencia=Evidencia(
            fichero="varios_intentos_2026-12-27.json",
            metrica="consultas verificadas y fieles, de 392",
            ruta_real=("ordenes", "29-10 primero", "tres", "fieles"),
            ruta_nulo=("ordenes", "29-10 primero", "uno", "fieles"),
            contra="un solo intento"),
    ),
    # DÓNDE SE BUSCA, NO CON QUÉ. Siete familias de tácticas nuevas no cerraron nada que
    # no cerraran las de hoy (`scripts/busqueda_ampliada.py`); las de hoy, con toda
    # Mathlib importada, sí. Va detrás de todos los intentos y una sola vez, porque
    # cargar Mathlib entera cuesta medio minuto.
    Capacidad(
        nombre="busqueda_en_toda_mathlib",
        que_hace="si tras todos los intentos solo hay enunciados sin prueba, prueba"
                 " las tácticas de la cascada con Mathlib entera, y no solo con los"
                 " módulos de la consulta",
        coste=COMPILADO,
        donde="nucleo/core.py::_buscar_en_toda_mathlib · nucleo/lean/busqueda_amplia.py",
        guarda=lambda ctx: ctx.hay_lean,
        evidencia=Evidencia(
            fichero="busqueda_en_toda_mathlib_2026-12-27.json",
            metrica="pruebas sin hacer que se cierran, de las dos campañas",
            ruta_real=("resumen", "con_toda_mathlib"),
            ruta_nulo=("resumen", "la_servida"),
            contra="la cascada con la cabecera recortada"),
    ),
    # EL JUEZ, DESPUÉS DE LEAN Y NO ANTES. `enunciado_primero` lo ponía delante,
    # para rehacer el enunciado, y se quitó porque no llegó a actuar. Aquí solo
    # mira lo que Lean ya verificó: si no le parece lo preguntado, pide otro
    # intento y, si no hay nada mejor, se entrega lo mismo CON AVISO. Nunca puede
    # quitar un resultado.
    Capacidad(
        nombre="aviso_de_fidelidad",
        que_hace="un segundo modelo compara el teorema que Lean verificó con la"
                 " pregunta: si ve una diferencia, avisa y pide otro intento",
        coste=LLAMADA,
        donde="nucleo/core.py::_dictamen · nucleo/fidelidad.py",
        evidencia=Evidencia(
            fichero="varios_intentos_2026-12-27.json",
            metrica="consultas verificadas y fieles, de 392",
            ruta_real=("ordenes", "29-10 primero", "tres_con_juez", "fieles"),
            ruta_nulo=("ordenes", "29-10 primero", "tres", "fieles"),
            contra="repetir solo cuando Lean no verifica"),
    ),
    Capacidad(
        nombre="verificacion_con_lean",
        que_hace="formaliza el enunciado y lo verifica con Mathlib",
        coste=COMPILADO,
        donde="nucleo/core.py::_math_via_lean",
        guarda=lambda ctx: ctx.es_matematica and ctx.hay_lean,
        evidencia=None,
        nucleo=True,
    ),
]


# ═══════════════════════════════════════════════════════════════════════════
# LEER EL VEREDICTO DE LOS FICHEROS
# ═══════════════════════════════════════════════════════════════════════════
def _busca(d, ruta):
    for k in ruta:
        if d is None:
            return None
        d = d[k] if isinstance(k, int) else d.get(k)
    return d


def leer_veredicto(cap: Capacidad, datos: pathlib.Path = DATOS) -> Veredicto:
    """El veredicto de una capacidad, recalculado desde el fichero de medición.

    Si el fichero no está, el veredicto es None y NO «gana»: una medición que
    no se puede releer no respalda nada.
    """
    if cap.evidencia is None:
        return Veredicto(motivo="sin evidencia con modelo nulo")
    #: el motivo lo LEE UN ALUMNO, y en castellano el punto son los millares
    #:
    #: Con `%.3f` salia «enunciados que elaboran, de 20 18.000 contra 18.000»,
    #: que se lee «dieciocho mil contra dieciocho mil» y no significa nada. La
    #: cifra era correcta y la frase era mentira, que es la peor combinacion:
    #: nada falla y el lector entiende otra cosa.
    ev = cap.evidencia
    try:
        d = json.loads((datos / ev.fichero).read_text(encoding="utf-8"))
        dn = (json.loads((datos / ev.fichero_nulo).read_text(encoding="utf-8"))
              if ev.fichero_nulo else d)
    except Exception:                                       # noqa: BLE001
        return Veredicto(motivo="falta %s" % ev.fichero)
    real, nulo = _busca(d, ev.ruta_real), _busca(dn, ev.ruta_nulo)
    if real is None or nulo is None:
        return Veredicto(motivo="la ruta ya no existe en %s" % ev.fichero)
    gana = real > nulo if ev.mas_es_mejor else real < nulo
    return Veredicto(real=float(real), nulo=float(nulo), gana=gana,
                     motivo="%s %s contra %s (%s)"
                            % (ev.metrica, _cifra(real), _cifra(nulo),
                               ev.contra))


# ═══════════════════════════════════════════════════════════════════════════
# DECIDIR
# ═══════════════════════════════════════════════════════════════════════════
def decidir(ctx: Contexto, capacidades: Optional[list] = None,
            datos: pathlib.Path = DATOS) -> Decision:
    """Qué se ejecuta para esta consulta, y por qué cada cosa sí o no."""
    d = Decision()
    for cap in (capacidades if capacidades is not None else CAPACIDADES):
        v = leer_veredicto(cap, datos)
        d.veredictos[cap.nombre] = v

        if v.gana is False:
            d.apagadas.append(cap)
            d.motivos[cap.nombre] = "NO bate a su nulo: " + v.motivo
            continue
        if cap.fuera_del_camino:
            d.apagadas.append(cap)
            d.motivos[cap.nombre] = ("NO está cableada: "
                                     + cap.fuera_del_camino)
            continue
        if v.gana is None and cap.coste != LOCAL and not cap.nucleo:
            d.apagadas.append(cap)
            d.motivos[cap.nombre] = (
                cap.sin_evidencia_porque
                or "sin medición contra un nulo y cuesta %s: no se gasta"
                % cap.coste)
            continue
        if cap.guarda is not None and not cap.guarda(ctx):
            d.apagadas.append(cap)
            d.motivos[cap.nombre] = "su guarda no aplica a esta consulta"
            continue
        d.activas.append(cap)
        if v.gana:
            d.motivos[cap.nombre] = v.motivo
        elif cap.nucleo:
            d.motivos[cap.nombre] = "es el propósito del sistema, no un extra"
        else:
            d.motivos[cap.nombre] = "gratis y sin contraindicación"
    return d


def decidir_todo(ctx: Contexto, capacidades: Optional[list] = None) -> Decision:
    """EL MODELO NULO DEL DECISOR: ejecutarlo todo, sin mirar nada.

    Es contra esto que hay que comparar. Un decisor que no ahorra respecto a
    «hazlo todo» y no mejora la calidad no está decidiendo: está adornando.
    """
    d = Decision()
    d.activas = list(capacidades if capacidades is not None else CAPACIDADES)
    d.motivos = {c.nombre: "el nulo lo ejecuta todo" for c in d.activas}
    return d
