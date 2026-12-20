"""
Nucleo Logico Evolutivo - Core
==============================

Orquestador principal del sistema Sigma_t = (L, G_t, F)

Donde:
- L: Modelo de Lenguaje (Claude)
- G_t: Grafo Categorico de Skills
- F: Pilares Fundamentales

Este modulo coordina la interaccion entre todos los componentes.

LA RED DE CO-REGULADORES SE QUITO el 22-10-2026. Era una analogia en Python
del formalismo de Ehresmann y, medido sobre 96 consultas, no cambiaba ninguna
decision ni el grafo: la accion la decidia una lista de palabras clave, y lo
demas proponia cosas que se tiraban. Que hacer con cada consulta lo decide
ahora la forma del texto (`nucleo/lean/codigo.py`). La cifra queda en
data/descartado.json.
"""

from __future__ import annotations

import asyncio
import contextvars
import re
import logging
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Any, Callable
from datetime import datetime
from enum import Enum, auto

from nucleo.types import (
    Skill, Morphism, MorphismType, PillarType,
    State, Action, ActionType, Option,
    ExperienceRecord, CoRegulatorType,
)
from nucleo.config import NucleoConfig
from nucleo.graph.category import SkillCategory
from nucleo.graph.evolution import EvolutionarySystem
from nucleo.llm.client import LLMClient, LLMConfig
from nucleo.lean.client import LeanClient, LeanResult, LeanResultStatus
from nucleo.lean.tactics import TacticMapper
from nucleo.lean.solver_cascade import SolverCascade
from nucleo.lean.sorry_filler import SorryFiller, SorryContext
from nucleo.lean.sorry_analyzer import find_sorries_in_text
from nucleo.lean.parser import LeanParser, parse_error_structured
from nucleo.mes.patterns import PatternManager, ColimitBuilder
from nucleo.mes.memory import MESMemory
from nucleo.lean.codigo import codigo_lean, trae_codigo_lean
from nucleo.pillars.math_domains import load_math_domains
from nucleo.eval.math_evaluator import MathEvaluator, EvaluationResult

logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# LA POLITICA DE RANKING DEL EMPAREJADOR
# ═══════════════════════════════════════════════════════════════════════════
#
# El top-10 de `_match_skills_to_query` alimenta DOS consumidores con
# necesidades distintas: la inyeccion de nombres en el prompt —que quiere
# nodos precisos y CON nombres— y el recorrido del cono en
# `_find_relevant_context` —al que le sirve la estructura—. Quien gana las
# plazas no es una constante fisica: es una decision, y por eso tiene nombre.
#
#   "plano"      nadie tiene preferencia; gana el solapamiento lexico a secas.
#   "puerta"     el AREA va detras. Declara 389 keywords a +2 cada una, asi
#                que gana casi siempre y no aporta ningun identificador.
#   "concepto"   solo el CONCEPTO —lo que lleva veredicto categorico— compite
#                de tu a tu. MODULO y AREA son estructura y van detras.
#
# Medido, y ninguna domina a las otras: ver `scripts/politica_emparejador.py`,
# que barre las tres sobre los dos bancos e imprime sus modelos nulos.
POLITICA_RANKING = "concepto"

#: CUANTAS skills aportan nombres al prompt de formalizacion.
#:
#: Era 6, escrito a mano. Es el mando que gobierna el compromiso
#: precision/cobertura, y estaba confundido con la politica de ranking: `plano`
#: parecia mas preciso que `concepto` —16,2 % frente a 9,5 %— y no era que
#: acertara mas, es que OFRECIA UN TERCIO DE LOS NOMBRES. Solo 2,02 CONCEPTOs
#: sobrevivian a su corte de top-10 frente a 5,87, y los MODULO no tienen ni un
#: nombre. A volumen igualado `concepto` gana en las dos.
#:
#: El valor se eligio en MEDIA ProofNet y se comprobo en la otra media, que no
#: se uso para elegir (`scripts/politica_emparejador.py --curva` da la curva):
#:
#:     mitad de reporte      precision   cobertura
#:     plano   k=6 (antes)      16,2 %      12,3 %
#:     concepto k=2 (hoy)       16,5 %      14,4 %
#:     modelo nulo               2,2 %       3,2 %
#:
#: La precision EMPATA —+0,3 es ruido— y la cobertura sube 2,1 puntos. Se elige
#: por la cobertura: un nombre que falta hace que el modelo se lo invente, y
#: §4 midio que de los 28 que propuso de memoria los 21 inexistentes eran TODOS
#: lemas. Un nombre de mas solo ocupa sitio en el prompt. Los dos errores no
#: cuestan igual.
PLAZAS_CON_NOMBRES = 2

#: rango por sort para cada politica. Menor = compite antes.
_RANGOS = {
    "plano":    {},
    "puerta":   {"AREA": 1},
    "concepto": {"AREA": 2, "MODULO": 1},
}


def _rango_de_sort(sort: Optional[str]) -> int:
    """Que tan atras va un nodo de este sort, bajo la politica vigente."""
    return _RANGOS.get(POLITICA_RANKING, {}).get(sort or "CONCEPTO", 0)


#: LOS MODULO, FUERA DE LA ELECCION (28-10-2026, decidido por el usuario). En
#: el censo de R+B (392 consultas) aciertan el 9,8 % frente al 40 % de los
#: CONCEPTO, y quitarlos no cambia el prompt de nombres en ninguna de 383
#: consultas: no tienen nombres de trabajo. Solo ensuciaban lo que se muestra
#: como «activado». Siguen en el grafo.
FUERA_DE_LA_ELECCION = frozenset({"MODULO"})

#: Y LOS COMANDOS LaTeX NO SON PALABRAS (28-10-2026). `\left(` contaba como
#: «left», `\prime` como «prime», `\lim` como «lim»: en R+B, 167 elecciones
#: salian solo de eso, y ninguna de las de CONCEPTO era pertinente
#: (`left-invariant-derivations` 25 veces por `\left`).
_COMANDO_LATEX = re.compile(r"\\[A-Za-z]+")


def sin_comandos_latex(texto: str) -> str:
    return _COMANDO_LATEX.sub(" ", texto or "")


class NucleoMode(Enum):
    """Modos de operacion del Nucleo."""
    INTERACTIVE = auto()   # Interaccion con usuario
    AUTONOMOUS = auto()    # Modo autonomo (entrenamiento)
    VERIFICATION = auto()  # Modo verificacion Lean


@dataclass
class NucleoState:
    """
    Estado interno del Nucleo.

    Corresponde a x = (c_L, g_Lean, G, h, m) del documento.
    """
    context: str = ""              # c_L: Contexto LLM
    lean_goal: Optional[str] = None  # g_Lean: Goal actual
    history: list[dict] = field(default_factory=list)  # h: Historial
    metadata: dict[str, Any] = field(default_factory=dict)  # m: Metadatos

    def to_state(self, graph: SkillCategory) -> State:
        """Convertir a State del MDP."""
        return State(
            llm_context=None,  # Se calcularia con embeddings
            lean_goal=self.lean_goal,
            graph_snapshot=graph.stats if graph else {},
            history=[],  # Simplificado por ahora
            metrics=self.metadata.copy()
        )


@dataclass
class NucleoResponse:
    """Respuesta del Nucleo a una interaccion."""
    content: str
    action_type: ActionType
    lean_result: Optional[LeanResult] = None
    suggested_skills: list[str] = field(default_factory=list)
    confidence: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)



def enunciado_vacuo(code: str) -> bool:
    """¿La conclusión del teorema es literalmente `True`?

    EL AGUJERO QUE TAPA. `_prueba_algo` exige una declaración con
    cuerpo, y `theorem t : True := trivial` la tiene. Lean lo compila
    con exit 0 y sin una sola línea de salida, así que el pipeline lo
    tomaba por SUCCESS y estampaba «prueba verificada formalmente»
    sobre un enunciado que no dice nada. Comprobado ejecutándolo.

    Con hipótesis es peor todavía: `theorem t (h : 2+2=5) : True` sale
    verificado y encima parece que habla del problema.

    LA REGLA ES ESTRECHA A PROPÓSITO: sólo cuando la conclusión es
    EXACTAMENTE `True`. `∃ (n : Nat), True` NO es vacuo —lo que afirma
    es la existencia de `n`, y el `True` es relleno del cuerpo—, y
    rechazarlo sería tumbar formalizaciones legítimas. Se prefiere
    dejar pasar un vacuo raro antes que rechazar una prueba buena.

    LO QUE NO CUBRE: `True ∧ True`, `P → True` y demás disfraces. Se
    dice para que nadie lea esto como una garantía de no-vacuidad.
    """
    import re as _re
    limpio = _re.sub(r"/-[\s\S]*?-/", " ", code)
    limpio = _re.sub(r"--[^\n]*", " ", limpio)
    _ABRE, _CIERRA = "([{⟨", ")]}⟩"
    for m in _re.finditer(r"\b(?:theorem|lemma|example)\b", limpio):
        # la cabecera va del nombre hasta el `:=` del cuerpo
        fin = limpio.find(":=", m.end())
        if fin == -1:
            continue
        cabecera = limpio[m.end():fin]
        # el ULTIMO `:` a profundidad cero separa hipótesis de tesis;
        # los `:` de `(n : Nat)` van a profundidad uno y no cuentan
        prof, corte = 0, -1
        for i, c in enumerate(cabecera):
            if c in _ABRE:
                prof += 1
            elif c in _CIERRA:
                prof -= 1
            elif c == ":" and prof == 0:
                corte = i
        if corte == -1:
            continue
        tesis = cabecera[corte + 1:].strip().strip("()").strip()
        if tesis == "True":
            return True
    return False


#: Palabras que salen en media biblioteca y no distinguen nada. Un
#: solapamiento que consista SOLO en estas no es una coincidencia: es ruido.
#:
#: No se eliminan del texto —«prime number theorem» tiene que seguir casando
#: entero—, solo se les niega el poder de abrir la puerta ellas solas.
#: Lo que el prompt de formalización dice sobre `sorry`. Es una constante para
#: que el piloto del esqueleto (06-11-2026) la cambie en una rama sin tocar el
#: resto del prompt. Con esta frase, en 182 de los 191 SORRY de la campaña del
#: 29-10 la prueba ENTERA era `sorry`: el modelo no intentaba ni un paso.
_INSTRUCCION_SORRY = "- If you do not know the full proof, use `sorry` as a placeholder.\n"

#: Las capacidades cuyo `if` mira de verdad al decisor.
#:
#: Existe para que el respaldo —cuando el decisor no esta disponible— pueda
#: decir «se ejecuta todo» de verdad, en vez de un conjunto escrito a mano que
#: se queda corto en cuanto se cablea una capacidad mas. El test
#: `test_decisor_gobierna_lo_que_dice` comprueba que esta lista coincide con
#: los `in _corre` que hay en el codigo.
_TODAS_LAS_GOBERNADAS = frozenset({
    "contexto_del_grafo_en_el_sistema",
    "contexto_estructural_en_el_prompt",
    "modelo_de_orden_de_cascada",
    "cascada_por_estado",
    "mapas_de_mathlib_en_el_prompt",
    "mathlib_entero_ante_error",
    "lo_que_lean_uso_en_el_grafo",
})


_GENERICAS = frozenset({
    # LAS PALABRAS DE PARADA, QUE FALTABAN.
    #
    # `the` esta en el nombre de cuatro nodos —«The Different Ideal», «The
    # Upper Half Plane», «The Simplex Category», «The Unit Circle»— y no
    # estaba aqui. Resultado, medido con una consulta real: ante «Is **the**
    # square root of 2 irrational?» el grafo activaba esos cuatro, ninguno de
    # los cuales declara una sola palabra sobre raices ni irracionalidad.
    # CUALQUIER consulta en ingles con «the» los activaba, dijera lo que
    # dijera. Ruido puro presentado como senal.
    #
    # De los tokens del grafo solo `the` y `and` son palabras de parada, y
    # `and` ya estaba. `tests/test_desempate_y_parada.py` comprueba que no
    # vuelva a quedarse ninguna suelta si mañana entra un nodo «A …» o «Of …».
    #
    # Rechazar NO cierra la puerta a lo legitimo: la regla de abajo solo anula
    # cuando TODAS las coincidencias son genericas, asi que «the unit circle»
    # sigue activando `unit-circle` por `unit` y `circle`.
    #
    # Y AHORA LA PARTE INCOMODA: ESTE ARREGLO MIDE PEOR EN UN BANCO
    # ----------------------------------------------------------------------
    # `scripts/parada_y_desempate.py`, sobre las 3 000 consultas etiquetadas:
    #
    #     area de la 1a skill, equilibrada    antes 45,18 %   con el arreglo 39,37 %
    #     consultas mudas                           114                     195
    #
    # Cinco puntos y ocho decimas PEOR. Se entra igual, y el motivo hay que
    # leerlo entero antes de revertirlo:
    #
    #  1. ESA CIFRA NO LA LEE NADIE. El area de `relevant_skills[0]` no se
    #     consume en ningun punto del runtime —el `_area` sale de
    #     `classify_query`, que es otra cosa— ni la mira el decisor. Es un
    #     proxy sin consumidor, la categoria que este repositorio ya tiene
    #     nombrada para otras medidas.
    #
    #  2. LA CIFRA QUE SI TIENE CONSUMIDOR NO SE MUEVE. ProofNet, que es de
    #     donde el decisor lee el veredicto de `nombres_de_mathlib_en_el_prompt`,
    #     da IDENTICO al decimal con y sin el arreglo: precision 23,88 %,
    #     cobertura 16,48 %, 963 nombres ofrecidos en 273 de 371. Comprobado
    #     a volumen igualado, y comprobado ademas que el parche llegaba.
    #
    #  3. POR QUE ESE BANCO NO PUEDE DECIDIR ESTO. Cuando ninguna skill
    #     CONCEPTO casa de verdad, el emparejador cae en un nodo basura igual:
    #     con `the` cae en `different-ideal` —area `algebra`— y sin `the` cae
    #     en un MODULO con area gruesa. Las dos opciones son malas y la medida
    #     premia la que dice «algebra», porque el banco es 88,9 % algebra. Es
    #     el mismo caso que el orden de tacticas, donde `simp` cierra el
    #     95,8 % y el banco no puede decidir nada.
    #
    #  4. Y EL BENEFICIO NO ESTA MEDIDO, que es lo que hay que decir en vez de
    #     celebrarlo: lo que esto quita son cuatro identificadores sin relacion
    #     —`differentIdeal`, `UpperHalfPlane`, `SimplexCategory`, `Circle`— del
    #     prompt de cualquier consulta con un articulo. Medir si eso mejora lo
    #     que el modelo escribe exige un banco de consultas en lenguaje natural
    #     con nombres de oro, y NO EXISTE: los 371 enunciados de ProofNet no
    #     contienen `the` suelta ni una sola vez.
    "the",
    "theorem", "teorema", "lemma", "lema", "proof", "prueba", "demostracion",
    "prove", "demuestra", "demostrar", "show", "muestra", "point", "punto",
    "set", "conjunto", "number", "numero", "function", "funcion", "space",
    "espacio", "group", "grupo", "problem", "problema", "result", "resultado",
    "property", "propiedad", "general", "basic", "basico", "mathlib", "math",
    "matematica", "matematicas", "formula", "ecuacion", "equation",

    # PALABRAS QUE SON A LA VEZ NOMBRE MATEMATICO Y PALABRA CORRIENTE.
    #
    # Las destapo la tanda de curacion, y el fallo es el mismo de `and`: el
    # emparejador tokeniza el ID y el NOMBRE de la skill, asi que
    # `different-ideal` —el diferente de una extension de Dedekind— aporta el
    # token `different`, que sale en media biblioteca. Medido sobre ProofNet:
    # entraba en el top-4 de 106 de los 371 ejercicios, casi todos sobre
    # numerabilidad y abiertos de R, con CERO nombres acertados.
    #
    # Entran aqui y NO se le cambia el nombre al nodo, porque el nombre es
    # correcto: «el diferente» se llama asi. Lo que no vale es que la palabra
    # SOLA abra la puerta; acompanada —«different ideal»— sigue contando,
    # porque las keywords de frase esquivan esta lista a proposito.
    "different", "ratio", "razon", "class", "clase", "classes", "clases",
    "divisible", "flow", "flujo", "similar", "linear", "lineal",

    # `and` — LA CONJUNCION INGLESA, y el token que mas puertas abria.
    #
    # `tokens(minimo=3)` descarta los de una y dos letras, asi que `of`, `to`,
    # `la` y `de` nunca llegaron aqui. `and` tiene exactamente tres y se
    # colaba. El emparejador tokeniza el NOMBRE de la skill —una cadena
    # escrita para que la lea una persona— como si fuera vocabulario, y en 15
    # nombres del grafo hay una `and`.
    #
    # Medido sobre las 3 000 consultas etiquetadas, entradas al top-3:
    #
    #   eigen-theory     «Eigenvalues AND Eigenvectors»  1452, las 1452 por `and`
    #   bilinear-forms   «Bilinear AND Quadratic Forms»  1266, 1253 por `and`
    #   subgroups-cosets «Subgroups AND Cosets»           830,  829 por `and`
    #
    # Tres skills copaban la mitad del banco sin que una sola de sus keywords
    # —autovalor, eigenvalue, forma bilineal— apareciese en la consulta. Es el
    # fallo de `the` del §12.1 otra vez: contar una coincidencia en una palabra
    # que sale en media biblioteca y presentarla como señal.
    #
    # QUITARLO, CONTRA PROOFNET Y CON EL VOLUMEN IGUALADO (283 ejercicios
    # donde las dos versiones ofrecen algo, K=2):
    #
    #     precision  18,8 % -> 21,0 %     cobertura  17,8 % -> 17,7 %
    #     nombres ofrecidos  1102 -> 981
    #
    # Misma cobertura, 121 nombres erroneos menos en el prompt. En los 22
    # ejercicios que pasan a no ofrecer nada la version anterior acertaba 3
    # nombres y fallaba 129: callar ahi es lo correcto.
    #
    # LO QUE EMPEORA, Y POR QUE NO MANDA. En el banco MATH la «1a skill es del
    # area buena» cae del 52,1 % al 34,3 % (equilibrada 46,0 % -> 40,9 %),
    # porque las tres skills basura son TODAS de area algebra y ese banco es
    # 89 % algebra: acertaban por el sesgo de clase, no por punteria. Esa
    # medida es un proxy sin consumidor —el orden de la cascada lo fija
    # `classify_query`, que esto no toca— y pierde contra el nulo de responder
    # siempre «algebra» por 37 puntos. ProofNet mide con formalizaciones de oro
    # lo que si esta en produccion: los nombres que entran en el prompt.
    #
    # SE PROBARON TAMBIEN los plurales de las que ya estaban —`numbers`,
    # `functions`, `groups`— y una lista de 50 palabras funcion en los dos
    # idiomas. Las dos miden EXACTAMENTE lo mismo que `and` sola en ProofNet
    # (21,2 % contra 21,0 %, tres nombres de diferencia) y cuestan medio punto
    # en MATH. No entran: una lista que no mueve nada es decoracion.
    "and",

    # TANDA 3 (03-10-2026): `with`, `zero` y `division` llegan con los ids
    # `monoids-with-zero` y `division-rings`, y NINGUN otro nodo las lleva, asi
    # que esto no mueve nada de lo que ya habia. `with` es palabra de parada
    # (lo exige `test_ninguna_palabra_de_parada_queda_suelta`); las otras dos,
    # solas, no nombran el concepto: «zero» sale en cualquier enunciado y
    # «division» en el algoritmo de la division. Acompañadas siguen sumando,
    # y las frases declaradas —«group with zero», «division ring»— las esquivan.
    "with", "zero", "division",
})


# ── Referencias ancladas de Mathlib ─────────────────────────────────────
# Fuente de verdad que el LLM NO debe improvisar: nombres de lemas y modulos
# reales, comprobados con `lake env lean`. Se consultan tanto en la ruta de
# formalizacion como en la ruta educativa, para que ninguna respuesta cite
# Mathlib de memoria.
_MATHLIB_REFS: dict[tuple[str, ...], str] = {
    # Verificado con `lake env lean` (exit 0). Notas:
    #  - EuclideanSpace vive en PiL2, no en InnerProductSpace.Basic.
    #  - La notacion ⟪·,·⟫ exige `open scoped RealInnerProductSpace`.
    #  - norm_add_sq_real es la EXPANSION (deja el termino cruzado
    #    2*⟪a,b⟫); Pitagoras necesita ademas la hipotesis h.
    #  - norm_add_sq_eq_norm_sq_add_norm_sq_real se enuncia con
    #    producto (‖·‖*‖·‖), no con potencia: de ahi el `simpa [sq]`.
    ("pitagor", "pythag", "hipotenusa"): (
        "-- Teorema de Pitágoras en Lean 4 / Mathlib (versión norma)\n"
        "import Mathlib.Analysis.InnerProductSpace.PiL2\n"
        "open scoped RealInnerProductSpace\n\n"
        "example (a b : EuclideanSpace ℝ (Fin 2)) (h : ⟪a, b⟫ = 0) :\n"
        "    ‖a + b‖^2 = ‖a‖^2 + ‖b‖^2 := by\n"
        "  rw [norm_add_sq_real, h, mul_zero, add_zero]\n\n"
        "-- Vía el lema dedicado de Mathlib\n"
        "example (a b : EuclideanSpace ℝ (Fin 2)) (h : ⟪a, b⟫ = 0) :\n"
        "    ‖a + b‖^2 = ‖a‖^2 + ‖b‖^2 := by\n"
        "  simpa [sq] using norm_add_sq_eq_norm_sq_add_norm_sq_real h"
    ),
    ("yoneda",): (
        "import Mathlib.CategoryTheory.Yoneda\n"
        "-- yonedaEquiv : (yoneda.obj X ⟶ F) ≃ F.obj X\n"
        "#check CategoryTheory.yonedaEquiv"
    ),
    ("curry", "howard"): (
        "-- Propositions as types (Curry-Howard) en Lean 4\n"
        "example (P Q : Prop) (h : P → Q) (hp : P) : Q := h hp\n"
        "-- La implicación P → Q ES el tipo de funciones P → Q"
    ),
    ("irrac", "raiz cuadrada de 2", "sqrt 2"): (
        "import Mathlib.Data.Real.Irrational\n"
        "example : Irrational (Real.sqrt 2) := irrational_sqrt_two"
    ),
    # Teoría de categorías — definiciones clave
    ("cartesianamente cerrada", "ccc", "closed cartesian", "cartesian closed"): (
        "import Mathlib.CategoryTheory.Closed.Cartesian\n"
        "-- CartesianClosed: categoría con productos finitos y exponenciales\n"
        "#check CartesianClosed\n"
        "-- eval : B^A × A → B  (NO C^A — el exponencial es B^A)\n"
        "#check CategoryTheory.CartesianClosed.curry\n"
        "-- curry : Hom(C × A, B) ≅ Hom(C, B^A)"
    ),
    ("funtor", "functor"): (
        "import Mathlib.CategoryTheory.Functor.Basic\n"
        "#check CategoryTheory.Functor\n"
        "-- Functor C D : tipo de funtores entre categorías C y D\n"
        "#check CategoryTheory.Functor.map"
    ),
    ("colimite", "colimit", "colimits"): (
        "import Mathlib.CategoryTheory.Limits.HasLimits\n"
        "#check CategoryTheory.Limits.IsColimit\n"
        "-- IsColimit: propiedad universal del colímite"
    ),
    ("adjuncion", "adjoint", "adjunction"): (
        "import Mathlib.CategoryTheory.Adjunction.Basic\n"
        "#check CategoryTheory.Adjunction\n"
        "-- Adjunction F G : F ⊣ G  (F adjunto izquierdo de G)\n"
        "#check CategoryTheory.Adjunction.homEquiv"
    ),
    ("transformacion natural", "natural transformation"): (
        "import Mathlib.CategoryTheory.NatTrans\n"
        "#check CategoryTheory.NatTrans\n"
        "-- NatTrans F G : transformación natural entre funtores F y G"
    ),
    ("grupo", "group theory"): (
        "import Mathlib.Algebra.Group.Basic\n"
        "#check Group\n"
        "-- Group: tipo de grupos (mul, inv, one, axiomas)\n"
        "#check mul_comm  -- en grupos abelianos"
    ),
    ("anillo", "ring theory"): (
        "import Mathlib.Algebra.Ring.Basic\n"
        "#check Ring\n"
        "example (R : Type*) [Ring R] (a b : R) : a * b + b * a = b * a + a * b := by ring"
    ),
    ("espacio vectorial", "vector space", "modulo"): (
        "import Mathlib.Algebra.Module.Basic\n"
        "#check Module\n"
        "#check Submodule"
    ),
    ("topologia", "espacio topologico", "topological space"): (
        "import Mathlib.Topology.Basic\n"
        "#check TopologicalSpace\n"
        "#check IsOpen\n"
        "#check IsClosed"
    ),
}


def _mathlib_ref_for(texto_normalizado: str) -> str:
    """Devuelve el snippet Mathlib anclado para la consulta, o cadena vacia."""
    for claves, ref in _MATHLIB_REFS.items():
        if any(k in texto_normalizado for k in claves):
            return ref
    return ""

class _DeEstaConsulta:
    """Un atributo del `Nucleo` que cada consulta ve por su cuenta.

    EL NÚCLEO ES UNO PARA TODAS LAS PESTAÑAS (`st.cache_resource`), y cada consulta corre en
    su hilo. Con un atributo corriente, el Verificador recorriendo un documento y el chat
    abierto a la vez se pisaban «lo que escribió la persona»: uno podía acabar formalizando el
    enunciado del otro, y el sello de Lean saldría en la pregunta equivocada (19-12-2026, la
    revisión adversarial). Con una variable de contexto, cada hilo y cada tarea tienen la suya."""

    def __init__(self, nombre: str, defecto=""):
        self._valor = contextvars.ContextVar(nombre, default=None)
        self._defecto = defecto

    def __get__(self, nucleo, _clase=None):
        if nucleo is None:
            return self
        v = self._valor.get()
        return v[1] if v is not None and v[0]() is nucleo else self._defecto

    def __set__(self, nucleo, valor) -> None:
        self._valor.set((weakref.ref(nucleo), valor))


class Nucleo:
    """
    Nucleo Logico Evolutivo.

    Sistema adaptativo que coordina:
    - LLM (Claude) para procesamiento de lenguaje
    - Red de Co-reguladores (Dinamica Global) para decisiones
    - Grafo categorico de skills
    - Verificador Lean 4

    La Dinamica Global (Seccion 8, paper v7.0) reemplaza al agente RL
    con 4 co-reguladores autonomos que operan a diferentes escalas
    temporales y niveles jerarquicos.

    Example:
        nucleo = Nucleo()
        await nucleo.initialize()

        response = await nucleo.process(
            "Demuestra que todo grupo abeliano finito es producto de ciclicos"
        )
        print(response.content)
    """

    #: lo que escribió la persona, quién lo tradujo y en qué idioma se le contesta: de cada
    #: consulta, no del núcleo, que es uno para todas (`_DeEstaConsulta`)
    _consulta_original = _DeEstaConsulta("consulta_original")
    _traductor = _DeEstaConsulta("traductor")
    _respuesta_en_espanol = _DeEstaConsulta("respuesta_en_espanol", False)

    def __init__(self, config: Optional[NucleoConfig] = None):
        """
        Inicializar el Nucleo.

        Args:
            config: Configuracion del sistema
        """
        self.config = config or NucleoConfig()

        # Componentes
        self._graph: Optional[SkillCategory] = None
        self._llm: Optional[LLMClient] = None
        self._lean: Optional[LeanClient] = None

        # MES Components (v7.0) — Dinamica Global
        self._evolution: Optional[EvolutionarySystem] = None
        self._pattern_manager: Optional[PatternManager] = None
        self._colimit_builder: Optional[ColimitBuilder] = None
        self._memory: Optional[MESMemory] = None

        # lean4-skills integration (v7.0 Phase 6)
        self._solver_cascade: Optional[SolverCascade] = None
        self._sorry_filler: Optional[SorryFiller] = None

        # Estado
        self._state = NucleoState()
        self._mode = NucleoMode.INTERACTIVE
        self._initialized = False
        # la accion de la ultima consulta: RESPONSE o ASSIST
        self._ultima_accion: Optional[ActionType] = None

        # Banco de ejemplos few-shot Lean (cargado desde lean_examples.json)
        self._lean_examples: dict = {}

        # Neural agent for live PPO learning (optional)
        self._live_learning_steps = 0

        # Multi-agent orchestrator (14 specialized agents, one per category)
        self._multi_agent_orchestrator = None

        # Consultores Avanzados (optional module)
        self._consultores: Optional["ConsultoresModule"] = None

        # Huecos conceptuales: patrones con co-conos pero sin co-cono limite.
        # Los llena build_hierarchy_to_fixpoint en initialize().
        self._concept_gaps: list = []

        # La congruencia con la que se decide si un candidato es CO-CONO y no
        # solo cota superior. Fuera de la delgadez las dos cosas dejan de
        # coincidir, y sin ella el sistema volveria a contar como colimites los
        # que solo son alcanzables. La llena initialize().
        self._congruencia = None

        # Objetos de orden IRREDUCIBLE >= 2. No son emergentes: Ehresmann
        # exige ademas que un enlace complejo impida aplanarlos, y la medicion
        # (data/emergencia.json) da cero. Distinto de `max_cn`, que es una
        # altura y puede estar inflada.
        self._orden_alto: dict = {}

        # Feedback tracking — last experience for retroactive update
        self._last_experience_id: Optional[str] = None
        self._last_action_type = None

        # Math answer evaluator (MATH / GSM8K benchmarks)
        self._evaluator: MathEvaluator = MathEvaluator()

        # Cache perezosa del pilar formal de teoria de conjuntos, usada por
        # _formal_pillar_note para anclar el LLM a la formula exacta de ZFC.
        self._set_theory_pillar = None

        # Callbacks
        self._on_action: Optional[Callable] = None
        self._on_reward: Optional[Callable] = None

    async def initialize(self) -> None:
        """
        Inicializar todos los componentes.

        Carga:
        - Grafo de skills
        - Red de co-reguladores (Dinamica Global)
        - Cliente LLM
        - Cliente Lean
        - Memoria persistente (si existe)
        """
        if self._initialized:
            return

        logger.info("Inicializando Nucleo Logico Evolutivo...")

        # Grafo categorico
        self._graph = SkillCategory(name="NucleoSkillGraph")
        self._load_foundational_skills()

        # LLM Client — no sobreescribir si ya fue configurado via reconfigure_llm()
        if self._llm is None:
            llm_config = LLMConfig(
                model=self.config.llm.model,
                max_tokens=self.config.llm.max_tokens,
                temperature=self.config.llm.temperature,
                api_key=self.config.llm.api_key,
            )
            self._llm = LLMClient(llm_config)

        # Lean Client — project_path fijado al root del repo (donde está lakefile.toml)
        # independientemente de desde qué directorio se lanzó `streamlit run`.
        _lean_project = (
            Path(self.config.lean.project_path)
            if self.config.lean.project_path
            else Path(__file__).parent.parent  # nucleo/core.py → nucleo/ → repo root
        )
        self._lean = LeanClient(
            project_path=_lean_project,
            timeout_ms=self.config.lean.timeout_ms
        )


        # lean4-skills integration: Solver Cascade + Sorry Filler (graph-aware)
        self._solver_cascade = SolverCascade(self._lean, graph=self._graph)
        self._sorry_filler = SorryFiller(solver_cascade=self._solver_cascade)

        # L3 — EVIDENCIA. El rankeador del estado de prueba.
        #
        # ESTABA MEDIDO Y NO ESTABA CABLEADO, que es la familia de fallo que
        # este repositorio persigue: `set_tactic_ranker` existia, el modelo
        # entrenado estaba en disco y NADIE lo llamaba, asi que el `getattr`
        # de `_orden_inteligente` devolvia None en todas las consultas y la
        # cascada corria solo con la heuristica.
        #
        # Lo que se pierde por no cablearlo, medido sobre 1 530 casos que el
        # modelo no vio (scripts/ranker_en_la_cascada.py):
        #
        #     orden fijo SOLVER_CASCADE   5,79 posiciones
        #     NULO: por frecuencia        2,44
        #     el rankeador                1,57   <- 3,7x menos compilados
        #
        # Cada posicion es una invocacion de Lean de 12 a 30 s.
        #
        # SOUNDNESS: `rank` devuelve una PERMUTACION de la lista que recibe.
        # Es la hipotesis del teorema `cascade_perm_iff`
        # (CascadaDeTacticas.lean, sin axiomas propios): reordenar no puede
        # hacer demostrable lo que no lo es, asi que el orden es libre para
        # optimizar y esto no puede cambiar ningun veredicto.
        #
        # Se construye aqui y se ENCIENDE POR CONSULTA en `_math_via_lean`,
        # segun lo que diga el decisor de `modelo_de_orden_de_cascada`. El
        # pickle se carga solo la primera vez que se usa.
        try:
            from nucleo.lean.solver_cascade import TacticRanker
            self._tactic_ranker = TacticRanker()
        except Exception as e:                                  # noqa: BLE001
            logger.warning("TacticRanker no disponible: %s", e)
            self._tactic_ranker = None

        # Cargar banco de ejemplos Lean few-shot (miniF2F, seeded por seed_from_datasets.py)
        lean_ex_path = self.config.data_dir / "lean_examples.json"
        if lean_ex_path.exists():
            import json as _json
            with open(lean_ex_path, encoding="utf-8") as _f:
                self._lean_examples = _json.load(_f)
            n_ex = sum(len(v) for v in self._lean_examples.values())
            logger.info(f"lean_examples.json: {n_ex} ejemplos few-shot cargados")

        # MES Components (v7.0) — Dinamica Global
        self._pattern_manager = PatternManager()
        self._colimit_builder = ColimitBuilder(self._pattern_manager)
        self._memory = MESMemory(
            max_records=self.config.mes.max_records,
            consolidation_threshold=self.config.mes.consolidation_threshold,
            econcept_min_records=self.config.mes.econcept_min_records,
        )
        # El sistema evolutivo comparte el gestor de patrones y el constructor
        # de colimites con la jerarquia: sin eso se crearia un registro vacio
        # propio y no veria los colimites que la jerarquia descubre.
        #
        # L4 YA NO SE SIEMBRA AQUI. La coocurrencia verificada
        # (data/l4_coocurrencia_verificada.json) alimentaba el paisaje del
        # co-regulador organizativo, que proponia ligaduras; y una ligadura
        # nunca fabrica un vertice —solo registra un colimite que ya existe—,
        # asi que no podia cambiar el grafo. Medido: 10 propuestas en 96
        # consultas, 0 cambios. Se quito con los co-reguladores el 22-10-2026.
        self._evolution = EvolutionarySystem(
            self._graph,
            pattern_manager=self._pattern_manager,
            colimit_builder=self._colimit_builder,
        )

        # Cargar memoria persistente si existe
        memory_path = self.config.data_dir / "memory.json"
        if memory_path.exists():
            self._memory.load(memory_path)

        # ── Jerarquia de colimites: MEDIR el orden de complejidad ──────────
        # ComplexityOrder.lean: cn(J) = 1 + max{cn(Pi)} para J = join[P].
        # Se escribe en skill.cn; skill.level (taxonomia curada) no se toca.
        #
        # Se DESCUBREN los co-conos limite que ya existen en el grafo; no se
        # fabrica ningun vertice. Por eso converge (punto fijo en la iteracion
        # 2) y no muta la estructura que analiza.
        #
        # Los patrones con co-conos pero SIN limite se devuelven como
        # ConceptGap: son los huecos conceptuales del grafo de conocimiento y
        # el disparador legitimo de complexificacion para el MES.
        #
        # Con 0 colimites el resultado correcto es cn = 0 para todos: nada ha
        # sido construido todavia, solo declarado. Ese 0 no es un fallo — es la
        # medicion de partida. max_cn y num_joins son el KPI de si el motor de
        # complejificacion esta produciendo algo.
        try:
            from nucleo.graph.complexity import (
                build_hierarchy_to_fixpoint, objetos_de_orden_alto,
            )
            from nucleo.graph.no_delgado import congruencia_declarada

            # La congruencia se calcula UNA VEZ y se conserva: la
            # complexificacion le añade las relaciones constitutivas de los
            # objetos que inserta, y el siguiente punto fijo tiene que verlas.
            self._congruencia = congruencia_declarada(self._graph)

            _cn, self._concept_gaps = build_hierarchy_to_fixpoint(
                self._graph, self._pattern_manager, self._colimit_builder,
                cong=self._congruencia,
            )

            if self.config.complexificacion_automatica:
                self._complexificar_hasta_punto_fijo()

            # `max_cn` es una ALTURA (maximo sobre descomposiciones), no el
            # orden irreducible: un objeto puede tener cn alto y ser reducible
            # a un colimite de objetos de base. Se publican las dos.
            orden_alto = objetos_de_orden_alto(self._graph, self._colimit_builder)
            self._orden_alto = orden_alto
            self._marcar_compuestos(orden_alto)
            logger.info(
                f"Jerarquia de colimites: max_cn={self._graph.stats['max_cn']}, "
                f"colimites={self._graph.stats['num_joins']}, "
                f"huecos conceptuales={len(self._concept_gaps)}, "
                f"skills={len(self._graph.skill_ids)}, "
                f"de orden irreducible >= 2={len(orden_alto)}"
            )
        except Exception as e:
            logger.warning(
                f"build_hierarchy_to_fixpoint fallo (no bloqueante): {e}",
                exc_info=True,
            )
            self._concept_gaps = []
            if self._congruencia is None:
                from nucleo.graph.no_delgado import Congruencia
                self._congruencia = Congruencia()

        # Los huecos señalan donde falta el concepto que unifica un patron;
        # `_intentar_llenar_hueco` los trabaja (ver tambien
        # `_complexificar_hasta_punto_fijo`).

        # LA RED NEURONAL SE RETIRO. Ver `ARQUITECTURA.md`.
        #
        # El GNN+PPO se entreno hasta el «100 % de precision» sobre el objetivo
        # «todo problema matematico -> ASSIST», que SE SATISFACE CON UNA
        # CONSTANTE, y eso fue lo que aprendio: daba la misma accion a un
        # teorema, a un saludo, a una pregunta de geografia y a codigo Lean.
        # El runtime la detectaba degenerada y la ignoraba en cada arranque.
        #
        # Lo que ordena la cascada hoy es `TacticRanker` (n-gramas + 74 rasgos
        # estructurales del estado de prueba), medido en 5,79 -> 1,57
        # invocaciones de Lean. Eso es L3 y esta en `nucleo/lean/`.

        # ── Sistema multi-agente (14 especialistas por categoria) ──────────
        # Antes se construia pero nunca se activaba (set_multi_agent_orchestrator
        # no se llamaba desde ningun punto de la app). Activarlo aporta
        # sugerencias de tactica por memoria procedimental especifica de cada
        # area, ademas de la metadata de categoria ya expuesta en las
        # respuestas.
        if self.config.enable_multi_agent:
            try:
                self.set_multi_agent_orchestrator()
            except Exception as e:
                logger.warning(f"MultiAgentOrchestrator no se pudo activar: {e}")

        self._initialized = True
        logger.info("Nucleo inicializado correctamente")

    @staticmethod
    def _bloque_estructural(context) -> str:
        """Lo que el grafo sabe por sus ARISTAS, en el prompt. En ingles.

        `_find_relevant_context` recorre el grafo para producir
        `prerequisites`, `suggested_tactics`, `proof_strategies` y —desde que
        los conceptos compuestos se marcan en los nodos— `concepto_compuesto` y
        `skills_que_suelen_acompanar`. Aqui decia que ninguno se leia y que
        morian en el dict. NO ERA ASI (10-11-2026): `LLMClient.generate` pone
        el dict entero en el prompt de sistema, bajo «Contexto actual», asi que
        esos campos llegan al modelo en cada llamada, sin rotulo y con los ids
        en crudo (`contexto_del_grafo_en_el_sistema`). Este bloque es otra
        cosa: los repite en el prompt de formalizacion, en ingles y diciendo
        que son.

        Va en INGLES porque el prompt de formalizacion lo esta: mezclar
        idiomas dentro de un mismo prompt es una via conocida de degradacion.

        Y va APAGADO. Lo gobierna `contexto_estructural_en_el_prompt`, que el
        decisor deja fuera porque su efecto solo se ve en lo que el modelo
        escribe y eso cuesta una llamada. Este repositorio ya ha medido DOS
        veces que anadir contenido correcto al prompt puede empeorar —los 12
        nodos de `interpretacion.py` y los nodos de cobertura—, asi que
        cablearlo encendido seria justo el error contra el que existe el
        decisor.
        """
        if not isinstance(context, dict):
            return ""
        def _limpia(ids, prefijo):
            return [s[len(prefijo):] if s.startswith(prefijo) else s
                    for s in (ids or [])]
        lineas = []
        prereq = context.get("prerequisites") or []
        if prereq:
            lineas.append("  Prerequisite concepts (graph dependencies): "
                          + ", ".join(prereq[:5]))
        tact = _limpia(context.get("suggested_tactics"), "tactic-")
        if tact:
            lineas.append("  Lean tactics linked to these concepts: "
                          + ", ".join(tact[:5]))
        # `proof_strategies` NO ENTRA, Y ESTA MEDIDO POR QUE.
        #
        # Sobre los 371 enunciados de ProofNet da TRES conjuntos distintos, y
        # uno solo —{cases, forward, inductive}— sale en 304, el 82 %. Los
        # otros 65 son el conjunto vacio. O sea que el campo dice lo mismo
        # casi siempre o no dice nada: es una constante disfrazada de senal,
        # y meterla en el prompt es gastar tokens en tres palabras fijas.
        #
        # Se sigue calculando en `_find_relevant_context` —lo usa el camino
        # demo y cuesta un recorrido que ya se hace— pero no se le paga sitio
        # en ESTE bloque hasta que alguien lo haga discriminar. Por el prompt
        # de sistema si llega (`contexto_del_grafo_en_el_sistema`).
        #
        # Para comparar, en el mismo banco:
        #     prerequisites        221 conjuntos distintos, el mayor 3 %
        #     suggested_tactics      9 conjuntos, el mayor 52 %  (flojo)
        #     proof_strategies       3 conjuntos, el mayor 82 %  (constante)
        #     concepto compuesto dispara en 83 de 371, el 22,4 %
        comp = context.get("concepto_compuesto") or []
        herm = context.get("skills_que_suelen_acompanar") or []
        if comp:
            # El concepto compuesto es el colimite por el que factoriza toda
            # accion colectiva del patron (Def. 2.2): decir sus componentes es
            # decirle al modelo que conceptos suelen hacer falta JUNTOS aunque
            # el enunciado solo nombre uno.
            lineas.append("  This statement sits under the composite "
                          "concept: " + ", ".join(comp[:2]))
            if herm:
                lineas.append("  Concepts that usually come with it: "
                              + ", ".join(herm[:5]))
        if not lineas:
            return ""
        return ("Structural context from the skill graph "
                "(guidance, not verified names):\n"
                + "\n".join(lineas) + "\n\n")

    def _marcar_compuestos(self, orden_alto: dict) -> None:
        """Marca EN EL GRAFO los conceptos compuestos, que es donde se leen.

        Se marcan los de orden irreducible >= 2 (`objetos_de_orden_alto`)
        con `metadata["compuesto"]`. NO SON EMERGENTES: hasta el 15-10-2026
        la marca se llamaba `emergent` y el modo demo hablaba de «competencia
        emergente» para objetos que la medicion de Ehresmann deja en
        «bloqueados sin explicar». Un concepto compuesto es un colimite: el
        objeto que integra a sus componentes.

        EL CABLE QUE FALTABA, Y LLEVABA TIEMPO CORTADO.

        El resultado se guardaba SOLO en `self._orden_alto`. Pero quien
        pregunta por el es `_find_relevant_context`, y pregunta por otro
        sitio: recorre los vecinos de las skills emparejadas y mira la marca
        del nodo.

        Nadie escribia esa clave durante el arranque —solo la escribe
        `patterns.build_colimit`, que no corre aqui— asi que la comprobacion
        se hacia sobre 0 nodos SIEMPRE. La rama del concepto compuesto y la
        de «skills que suelen acompañar» eran inalcanzables: codigo muerto
        que parecia vivo.

        Es el fallo mas caro de los baratos: la parte del sistema que sostiene
        la tesis —que el grafo RECUERDA que unos skills resuelven problemas
        juntos— estaba calculada, probada en Lean y desconectada del prompt
        por una clave que nadie ponia.

        Se escriben las tres cosas que el lector necesita:
          compuesto          el booleano que abre la rama
          orden_irreducible  por que no es un colimite simple de la base
          components         los objetos de los que es colimite, que es lo que
                             permite recuperar los hermanos que la consulta
                             no nombro
        """
        if not orden_alto:
            return
        cb = getattr(self, "_colimit_builder", None)
        pm = getattr(cb, "_pattern_manager", None) if cb else None
        # Componentes por objeto: la union de las descomposiciones que lo
        # tienen por colimite. Se unen porque el Principio de Multiplicidad
        # admite VARIAS —un objeto puede ser colimite de patrones distintos— y
        # quedarse con una sola perderia hermanos legitimos.
        componentes: dict[str, list[str]] = {}
        if cb is not None and pm is not None:
            try:
                for col in cb.all_colimits:
                    if col.skill_id not in orden_alto or not col.pattern_id:
                        continue
                    pat = pm.get_pattern(col.pattern_id)
                    if pat is None or not pat.component_ids:
                        continue
                    vistos = componentes.setdefault(col.skill_id, [])
                    for c in pat.component_ids:
                        if c not in vistos:
                            vistos.append(c)
            except Exception as exc:                            # noqa: BLE001
                logger.debug("componentes del colimite no disponibles: %s", exc)

        marcados = 0
        for sid, orden in orden_alto.items():
            skill = self._graph.get_skill(sid)
            if skill is None:
                continue
            if skill.metadata is None:
                skill.metadata = {}
            skill.metadata["compuesto"] = True
            skill.metadata["orden_irreducible"] = orden
            if componentes.get(sid):
                skill.metadata["components"] = componentes[sid]
            marcados += 1
        logger.info(
            "conceptos compuestos marcados en el grafo: %d objetos, %d con "
            "componentes", marcados,
            sum(1 for s in orden_alto if componentes.get(s)))

    def _complexificar_hasta_punto_fijo(self, max_pasos: int = 5) -> list:
        """
        K -> K' -> K'' ... hasta que un paso no añada nada.

        Cada paso cierra los huecos que TIENEN cotas superiores insertando
        `eta(P)` como minimo entre ellas, y vuelve a calcular el punto fijo con
        la congruencia ampliada. Un hueco SIN cotas superiores no se puede
        cerrar asi —`eta(P)` seria el objeto maximo y colgaria de todo el
        grafo— y se deja abierto: el concepto que lo llena lo aporta la
        matematica, no la cirugia sobre el grafo.

        PRESERVACION. El objetivo (iii) de la opcion de Ehresmann exige no
        romper los colimites que ya existian. Se cumple por RETIRADA SELECTIVA:
        si un objeto insertado roba la minimalidad de un colimite previo, se
        retira ese objeto, no el paso entero. Antes era todo-o-nada y la
        complexificacion resultaba inerte —medido: 8 objetos cerraban 8 huecos
        y los 8 se tiraban por culpa de 1—.

        LO QUE NO HACE. No produce emergencia. `eta(P)` se inserta justo encima
        de las componentes de P, luego su orden irreducible es
        `1 + max(orden de las componentes)`; con componentes de orden 0 el
        resultado es orden 1, siempre. Para orden >= 2 hace falta cerrar un
        hueco cuyas componentes ya sean colimites, y los que hay de esos no
        tienen cotas superiores.

        Returns:
            La lista de `ResultadoComplexificacion`, un elemento por paso.
        """
        from nucleo.graph.complexity import build_hierarchy_to_fixpoint
        from nucleo.graph.complexificacion import complexificar

        pasos = []
        for i in range(max_pasos):
            res = complexificar(
                self._graph, self._pattern_manager, self._colimit_builder,
                self._concept_gaps, preservar=True, cong=self._congruencia,
            )
            pasos.append(res)
            logger.info(f"complexificacion paso {i + 1}: {res}")
            if not res.nuevos:
                break
            _cn, self._concept_gaps = build_hierarchy_to_fixpoint(
                self._graph, self._pattern_manager, self._colimit_builder,
                cong=self._congruencia,
            )
        return pasos

    def _load_foundational_skills(self) -> None:
        """Cargar skills fundamentales de los 4 pilares (nivel 0).

        LOS DIEZ LLEVAN PALABRAS CLAVE, Y SE APLICARON SIN MEDICION POSITIVA.
        Hace falta explicar por que, porque este repositorio no suele hacerlo.

        Eran los unicos conceptos del grafo sin ninguna: ninguna consulta podia
        activarlos por via lexica y solo se llegaba a ellos recorriendo flechas
        desde otro nodo que si hubiese casado. El suelo del grafo era
        inalcanzable desde el texto de una pregunta.

        MEDIDO EN LOS DOS BANCOS, el cambio sale IDENTICO en todas las
        columnas: ProofNet 21,0 % / 17,7 % y MATH 38,9 % equilibrada, con las
        mismas 232 consultas mudas y los mismos 7,00 conceptos por consulta.

        Y la causa de que salga identico no es que sea neutro: es que los
        bancos NO PUEDEN MEDIRLO. De las 3 000 consultas de MATH solo UNA
        contiene alguna de estas palabras, y de los 371 ejercicios de ProofNet
        NINGUNO — son matematica de concurso y de licenciatura, y esto son
        fundamentos. Sobre las consultas para las que el sistema existe
        —«demuestra que los colimites conmutan», «que es un funtor adjunto»,
        «que dice el axioma de eleccion»— si disparan.

        Asi que se aplica con riesgo de regresion medido en cero y beneficio
        NO medido, y queda pendiente el banco que podria medirlo: consultas
        de fundamentos con premisas de oro.

        Las palabras son deliberadamente ESTRECHAS. `zfc-axioms` no lleva
        `conjunto` —saldria en media consulta de teoria de conjuntos y ese
        nodo emite 142 aristas, o sea que abre un cono enorme—; lleva `zfc`,
        `zermelo`, `axioma de eleccion`.
        """
        # F_Set: Teoria de Conjuntos
        self._graph.add_skill(Skill(
            id="zfc-axioms", name="ZFC Axioms",
            description="Axiomas de Zermelo-Fraenkel con Eleccion",
            pillar=PillarType.SET, level=0,
            # `zorn` viene de descriptive-set-theory, que lo reclamaba junto
            # con `conjunto` y `set` y contestaba `PolishSpace`. El lema de
            # Zorn es equivalente al axioma de eleccion: su sitio es este.
            metadata={"keywords": [
                "zfc", "zermelo", "fraenkel", "axioma de eleccion",
                "axiom of choice", "teoria de conjuntos axiomatica",
                "zorn", "lema de zorn", "zorn's lemma"]},
        ))
        self._graph.add_skill(Skill(
            id="ordinals", name="Ordinals",
            description="Numeros ordinales y aritmetica ordinal",
            pillar=PillarType.SET, level=0,
            metadata={"keywords": [
                "ordinal", "ordinales", "ordinals", "aritmetica ordinal",
                "induccion transfinita", "transfinite induction"]},
        ))

        # F_Cat: Teoria de Categorias
        self._graph.add_skill(Skill(
            id="cat-basics", name="Category Basics",
            description="Objetos, morfismos, composicion",
            pillar=PillarType.CAT, level=0,
            metadata={"keywords": [
                "categoria", "categorias", "category", "categories",
                "morfismo", "morfismos", "morphism", "morphisms"]},
        ))
        self._graph.add_skill(Skill(
            id="functors", name="Functors",
            description="Funtores covariantes y contravariantes",
            pillar=PillarType.CAT, level=0,
            metadata={"keywords": [
                "funtor", "funtores", "functor", "functors",
                "covariante", "contravariante", "covariant", "contravariant"]},
        ))
        self._graph.add_skill(Skill(
            id="nat-trans", name="Natural Transformations",
            description="Transformaciones naturales entre funtores",
            pillar=PillarType.CAT, level=0,
            metadata={"keywords": [
                "transformacion natural", "transformaciones naturales",
                "natural transformation", "natural transformations",
                "naturalidad", "naturality"]},
        ))
        self._graph.add_skill(Skill(
            id="limits", name="Limits & Colimits",
            description="Limites y colimites categoricos",
            pillar=PillarType.CAT, level=0,
            metadata={"keywords": [
                "colimite", "colimites", "colimit", "colimits",
                "limite categorico", "cono", "cocono", "cocone",
                "producto fibrado", "pullback", "pushout"]},
        ))

        # F_Log: Logica
        self._graph.add_skill(Skill(
            id="fol-deduction", name="FOL Deduction",
            description="Deduccion natural en logica de primer orden",
            pillar=PillarType.LOG, level=0,
            metadata={"keywords": [
                "logica de primer orden", "primer orden", "first order logic",
                "deduccion natural", "natural deduction",
                "cuantificador", "cuantificadores", "quantifier"]},
        ))
        self._graph.add_skill(Skill(
            id="fol-metatheory", name="FOL Metatheory",
            description="Completitud, compacidad, Lowenheim-Skolem",
            pillar=PillarType.LOG, level=0,
            metadata={"keywords": [
                "completitud", "completeness", "compacidad",
                "lowenheim", "skolem", "teorema de completitud",
                "incompletitud", "godel"]},
        ))

        # F_Type: Teoria de Tipos
        self._graph.add_skill(Skill(
            id="cic", name="CIC",
            description="Calculo de Construcciones Inductivas",
            pillar=PillarType.TYPE, level=0,
            metadata={"keywords": [
                "teoria de tipos", "type theory", "tipo dependiente",
                "dependent type", "calculo de construcciones",
                "tipos inductivos", "inductive type"]},
        ))
        self._graph.add_skill(Skill(
            id="lean-kernel", name="Lean 4 Kernel",
            description="Kernel de verificacion de Lean 4",
            pillar=PillarType.TYPE, level=0,
            metadata={"keywords": [
                "lean", "kernel", "asistente de pruebas", "proof assistant",
                "verificador de pruebas", "mathlib"]},
        ))

        # ── LOS DIEZ L0, TIPADOS ──────────────────────────────────────────
        #
        # Se sellan aqui en bloque y no en cada `Skill(...)` de arriba para que
        # un skill L0 nuevo no pueda quedarse sin `sort`: el bucle recorre lo
        # que haya, no una lista repetida a mano.
        #
        # Son CONCEPTO —llevan veredicto categorico— y su area sale del pilar.
        # `cic` y `lean-kernel` se quedan sin area a proposito: ver
        # `AREA_DE_PILAR` en nucleo/pillars/areas.py.
        from nucleo.pillars import areas as _areas
        from nucleo.graph import interpretacion as _interp

        # DOS DE LOS DIEZ NO SON CONCEPTOS, SON RAICES.
        #
        # `CURACION_INTERNA` los saco con marca `T` —«ni objetos ni flechas»,
        # o sea FUERA— y con 143 y 10 hijos respectivamente. El veredicto
        # sobre las 48 resuelve la contradiccion moviendolos DE CAPA en vez de
        # cambiarles la marca: con 143 hijos `zfc-axioms` no es un concepto,
        # es la raiz fundacional de medio grafo, y su sitio es la capa de las
        # 22 areas — que precisamente no llevan marca «porque no son suyas».
        # `lean-kernel` es el mismo caso sobre el subarbol del metalenguaje.
        #
        # No pierden ni una flecha: cambia el sort, no el nodo. Y la marca `T`
        # se queda intacta en el veredicto, que es lo que impide que manana
        # tomen nombre — el token de `zfc-axioms` seria `set`, de los mas
        # genericos de Mathlib.
        for _sid in _interp.A_LA_CAPA_DE_AREAS:
            _sk = self._graph.get_skill(_sid)
            if not _sk:
                continue
            _sk.metadata = dict(_sk.metadata or {})
            _sk.metadata["sort"] = _areas.AREA

        for _sid in list(self._graph.skill_ids):
            _sk = self._graph.get_skill(_sid)
            if not _sk or (_sk.metadata or {}).get("sort"):
                continue
            _sk.metadata = dict(_sk.metadata or {})
            _sk.metadata["sort"] = _areas.CONCEPTO
            _sk.metadata["area"] = _areas.AREA_DE_PILAR.get(
                _sk.pillar.name if _sk.pillar else "SET")

        # Morfismos internos. `zfc-axioms => ordinals` es ORDEN DE ESTUDIO
        # desde el 02-10-2026: es la narrativa conjuntista —los ordinales de
        # von Neumann como conjuntos—, y Mathlib define `Ordinal` como cociente
        # de buenos ordenes sin pasar por `ZFSet`. Lean no la ve; se estudia.
        self._graph.add_morphism("zfc-axioms", "ordinals", MorphismType.STUDY)
        self._graph.add_morphism("cat-basics", "functors", MorphismType.DEPENDENCY)
        self._graph.add_morphism("functors", "nat-trans", MorphismType.DEPENDENCY)
        self._graph.add_morphism("functors", "limits", MorphismType.DEPENDENCY)
        self._graph.add_morphism("cic", "lean-kernel", MorphismType.DEPENDENCY)
        self._graph.add_morphism("fol-deduction", "fol-metatheory", MorphismType.DEPENDENCY)

        # LA LOGICA ES PRERREQUISITO DE ZFC, y faltaba.
        #
        # ZFC es una TEORIA DE PRIMER ORDEN: sus axiomas son formulas de primer
        # orden con igualdad. Es el ejemplo canonico. Sin esta arista la logica
        # alcanzaba 158 de los 315 nodos y la teoria de conjuntos 289 — o sea
        # que la mitad de la matematica del grafo no tenia la logica detras.
        #
        # Con ella, la logica alcanza todo lo que se construye sobre conjuntos,
        # que es donde la afirmacion es cierta. Una sola arista en lugar de las
        # trescientas que haria falta poner una a una.
        #
        # LO QUE ALCANZA, MEDIDO Y SEPARADO POR TIPO DE ARISTA:
        #
        #     solo por DEPENDENCY      284 de 315   (20 de 31 CAT, 5 de 19 TYPE)
        #     con TRANSLATION incluida 314 de 315
        #
        # La diferencia importa y conviene no confundirla. Que la logica llegue
        # a la teoria de tipos NO dice que la teoria de tipos sea de primer
        # orden: llega por la traduccion de Curry-Howard que se declara justo
        # debajo, que es una CORRESPONDENCIA y no un prerrequisito.
        #
        # Y por dependencia alcanza ya 20 nodos CAT, porque hay categorias
        # construidas sobre conjuntos. Eso es correcto: lo que no seria correcto
        # es afirmar que `cat-basics` depende de la logica de primer orden, y
        # esa arista no se pone.
        #
        # ES UNA ARISTA CURADA, no derivada: Mathlib no construye ZFC sobre
        # `Logic.Basic`, asi que el DAG de imports no la contiene. Sale de un
        # juicio matematico y va marcada como tal.
        self._graph.add_morphism(
            "fol-deduction", "zfc-axioms", MorphismType.DEPENDENCY,
            metadata={"relation": "zfc-es-una-teoria-de-primer-orden",
                      "construccion": "curada-no-derivada"},
        )

        # Inter-pillar translations
        self._graph.add_morphism(
            "fol-deduction", "cic",
            MorphismType.TRANSLATION,
            metadata={"translation": "curry-howard"},
        )
        self._graph.add_morphism(
            "zfc-axioms", "cat-basics",
            MorphismType.ANALOGY,
            metadata={"analogy": "sets-as-categories"},
        )

        # Load mathematical domain skills (levels 1-2)
        result = load_math_domains(self._graph)
        logger.info(
            "Math domains loaded: %d added, %d skipped, %d translations",
            result["added"], result["skipped"], result["translations"],
        )

        # LA COBERTURA QUE FALTABA.
        #
        # Los 173 curados cubrian el 32,7 % de los teoremas de Mathlib, y el
        # hueco era sistematico: `Order` a cero, `Data` al 3,4 % — orden,
        # desigualdades y matematica elemental. Ante `(a+b)^2 = a^2+2ab+b^2` no
        # habia ningun nodo que recuperar, y ningun emparejador recupera lo que
        # no esta: tres estrategias distintas sacaron ~7 % en algebra mientras
        # acertaban 53-66 % en geometria, donde el nodo si existia.
        #
        # Estos 44 vienen leidos de la taxonomia de Mathlib y van marcados como
        # NO INTERPRETADOS: dicen donde vive algo, no que es categoricamente.
        from nucleo.pillars.math_domains import load_mathlib_coverage
        cobertura = load_mathlib_coverage(self._graph)
        logger.info(
            "Cobertura Mathlib: %d nodos, %d aristas",
            cobertura["added"], cobertura["links"],
        )

        # EL ESQUELETO QUE UNE LOS DOS GRAFOS.
        #
        # Sin esto habia DOS grafos: cero aristas entre curados y generados sin
        # contar el enganche al pilar, y los 125 generados colgando directos de
        # `zfc-axioms`. `mathlib-linearalgebra-basis` alcanzaba 81 nodos hacia
        # arriba y ninguno era curado — no pasaba por `linear-algebra` ni por
        # `ring-theory`, que existen.
        #
        # La jerarquia estaba escrita en el anidamiento de modulos de Mathlib, y
        # va de lo GENERAL a lo ESPECIAL: `Algebra` se inyecta en
        # `Algebra.Field`. Es la misma direccion que el grafo curado ya seguia.
        from nucleo.pillars.math_domains import load_jerarquia_areas
        jer = load_jerarquia_areas(self._graph)
        logger.info(
            "Esqueleto de areas: %d nodos, %d aristas",
            jer["areas"], jer["aristas"],
        )

        # LA MULTIPLICIDAD QUE LEAN CERTIFICO.
        #
        # Sin esta llamada los seis morfismos demostrados distintos en Lean
        # —tres Ring -> Grp, tres Field -> Ring, cada uno con su teorema— vivian
        # solo en los tests, y el grafo del runtime era mas delgado que el que
        # se estaba midiendo. Medido antes de añadirla: 3 de 387 pares con
        # |Hom| > 1 en el runtime frente a 5 en la medicion. Es justo la
        # multiplicidad que costo demostrar, y no estaba llegando.
        from nucleo.graph.no_delgado import registrar_morfismos_certificados
        certificados = registrar_morfismos_certificados(self._graph)
        logger.info(
            "Morfismos certificados por Lean registrados: %d",
            len(certificados),
        )

    async def process(self, input_text: str) -> NucleoResponse:
        """
        Procesar entrada del usuario via Dinamica Global.

        Flujo (Seccion 8, paper v7.0):
        1. Actualizar contexto con input
        2. Red de CRs decide accion (protocolo de transicion global)
        3. Ejecutar accion (LLM, Lean, o reorganizacion)
        4. CRs evaluan resultado
        5. Registrar en memoria (enriquecimiento monotono)

        Args:
            input_text: Texto de entrada del usuario

        Returns:
            NucleoResponse con la respuesta
        """
        if not self._initialized:
            await self.initialize()

        # ── LA FRONTERA DEL IDIOMA ────────────────────────────────────────
        # Los alumnos preguntan en español, y lo que se busca —los 183 433 hechos
        # de Mathlib, sus mapas, los ejemplos few-shot de miniF2F— está en inglés.
        # La pregunta se traduce UNA VEZ, más abajo (`_leer_en_ingles`), y SOLO PARA
        # BUSCAR: qué se pide y qué se demuestra se lee en lo que escribió la persona.
        self._consulta_original = input_text

        self._state.history.append({
            "role": "user",
            # el historial guarda LO QUE EL ALUMNO ESCRIBIO, no la traducción
            "content": self._consulta_original,
            "timestamp": datetime.now().isoformat()
        })

        # QUE HACER CON LA CONSULTA. Si trae codigo Lean, Lean lo verifica tal
        # cual (ASSIST); si no, se responde, y si es matematica pasa por Lean
        # igual (RESPONSE -> _math_via_lean). Lo decide la FORMA del texto, no
        # una lista de palabras: la red de co-reguladores mandaba «grupo
        # simple» a ASSIST y codigo con `example` a RESPONSE. Medido sobre
        # 2 732 textos de prosa y 1 096 de codigo: 66 y 364 errores, frente a
        # 0 y 0 (data/enrutador_por_forma.json). Se mira lo que ESCRIBIO EL
        # ALUMNO: el codigo pegado sin comillas pasa por el traductor, que
        # deja `ℕ` en `N` y traduce los comentarios (22-10-2026).
        accion = (ActionType.ASSIST if trae_codigo_lean(self._consulta_original)
                  else ActionType.RESPONSE)
        self._ultima_accion = accion

        if self._on_action:
            self._on_action(accion)

        # LO QUE GASTA ESTA CONSULTA, MEDIDO (15-11-2026). El informe decía
        # «Lo que costó» con la suma del catálogo del decisor y callaba las
        # llamadas al modelo; ver `nucleo/llm/contador.py::Gasto`.
        from nucleo.llm.contador import gasto_de_la_consulta
        with gasto_de_la_consulta() as _gasto:
            # traducirla es parte de lo que cuesta atenderla
            # (en una conversación, o con código Lean pegado, no hay nada que buscar
            # que valga una llamada: la traduce el local)
            input_text = await self._leer_en_ingles(
                input_text, con_modelo=(accion is ActionType.RESPONSE
                                        and self._is_mathematical(input_text)))
            self._state.context = input_text
            response = await self._execute_action(Action(action_type=accion), input_text)

        # Actualizar historial
        self._state.history.append({
            "role": "assistant",
            "content": response.content,
            "action": accion.name,
            "timestamp": datetime.now().isoformat()
        })

        # Evaluar resultado y registrar en memoria
        success = self._evaluate_result(accion, response)

        if self._on_reward:
            self._on_reward(success)

        # Registrar en memoria MES
        self._record_experience(input_text, accion, success)

        # Llenado de un hueco conceptual: donde a un patron le falta el
        # concepto que lo unifica, el LLM lo propone y Lean lo verifica.
        # Gasta DESPUÉS de responder, y se cuenta aparte: no es parte de la
        # respuesta, pero sí de lo que costó atender esta consulta.
        with gasto_de_la_consulta() as _gasto_despues:
            await self._intentar_llenar_hueco()

        self._apuntar_el_gasto(response, _gasto, _gasto_despues)
        return response

    async def _leer_en_ingles(self, texto: str, con_modelo: bool = True) -> str:
        """La consulta en inglés, PARA BUSCAR en lo que está en inglés. Deja en
        `_traductor` quién la tradujo: el nombre de un modelo, "local" o "" (nadie).

        Con `con_modelo` la traduce el que eligió la persona, en una llamada corta
        (19-12-2026, propuesta del usuario; la medida, en `nucleo/graph/traductor.py`); sin
        él, sin clave o si falla, el local. Se guarda: repetir la pregunta no la repite."""
        from nucleo.graph import traductor as T
        self._respuesta_en_espanol = T.es_espanol(texto)
        self._traductor = ""
        llm = self._llm if con_modelo and not getattr(self._llm, "is_demo", True) else None
        clave = (texto, getattr(getattr(llm, "config", None), "model", ""))
        hechas = self.__dict__.setdefault("_traducciones", {})
        if clave not in hechas:
            try:
                hechas[clave] = await T.al_ingles_con(llm, texto)
            except Exception as exc:              # noqa: BLE001
                logger.debug("traductor no disponible: %s", exc)
                return texto
            while len(hechas) > 200:
                hechas.pop(next(iter(hechas)))
        ingles, self._traductor = hechas[clave]
        if self._traductor:
            logger.info("consulta traducida es→en para buscar (%s)", self._traductor)
        return ingles

    @staticmethod
    def _apuntar_el_gasto(response, gasto, despues) -> None:
        """Lo medido, en el rastro que ven el panel y el informe en PDF."""
        try:
            md = getattr(response, "metadata", None)
            if md is None:
                return
            coste = gasto.a_dict()
            if despues.llamadas or despues.compilados:
                coste["despues"] = despues.a_dict()
            md["gasto"] = coste
            explic = md.get("explicabilidad")
            if isinstance(explic, dict) and explic.get("pasos"):
                explic["coste"] = coste
        except Exception:                                       # noqa: BLE001
            logger.debug("no se pudo apuntar el gasto", exc_info=True)

    async def _execute_action(
        self,
        action: Action,
        input_text: str
    ) -> NucleoResponse:
        """Ejecutar la accion seleccionada."""

        if action.action_type == ActionType.RESPONSE:
            # Consulta matematica → Lean primero, LLM solo traduce
            if self._es_consulta_matematica(input_text):
                # Enrutar al agente especializado si está disponible
                if self._multi_agent_orchestrator is not None:
                    category, _agent = self.get_specialized_agent(input_text)
                    if category:
                        logger.debug(f"Agente especializado: {category}")
                        # Registrar categoría en metadata para el response
                        self._state.metadata["math_category"] = category
                return await self._math_via_lean(input_text)

            # Conversacion pura → LLM directamente
            if self._llm is not None and self._llm.is_demo:
                # Incluso en conversacion, intentar dar contenido educativo
                return self._demo_educational_response(input_text)
            context = self._find_relevant_context(input_text, self._graph)
            context["mode"] = self._mode.name
            llm_response = await self._llm.generate(
                input_text,
                context=context,
            )
            return NucleoResponse(
                content=llm_response.content,
                action_type=ActionType.RESPONSE,
                confidence=0.8
            )

        elif action.action_type == ActionType.ASSIST:
            # el usuario trae codigo Lean: se verifica tal cual
            return await self._assist_lean(input_text)

        # Default
        return NucleoResponse(
            content="Accion no reconocida",
            action_type=action.action_type,
            confidence=0.0
        )

    async def _assist_lean(self, input_text: str) -> NucleoResponse:
        """
        Asistir con prueba Lean.

        Estructura de la respuesta (en ambos casos):
          1. Explicación matemática didáctica (LLM, lenguaje natural)
          2. Código Lean 4 en bloque separado y limpio
          3. Estado de verificación
        """
        # Demo mode: skip Lean pipeline
        if self._llm is not None and self._llm.is_demo:
            return self._demo_educational_response(input_text)

        from nucleo.llm.client import LLMClient
        lean_system = LLMClient.LEAN_SYSTEM_PROMPT

        context = self._find_relevant_context(input_text, self._graph)
        context["task"] = "lean_formalization"

        # ── Caso A: usuario pide formalizacion sin adjuntar codigo ───────────
        # El pipeline Lean-primero aplica siempre: Lean verifica, LLM traduce.
        # EL CODIGO SE RECONOCE POR SU FORMA, con la misma funcion que enruta
        # la consulta (`nucleo/lean/codigo.py`): un bloque ```lean, pero
        # tambien una declaracion suelta —«Ayúdame con esta prueba: example
        # (a b : ℕ) … := by ring»—. Antes solo contaba el bloque, y el codigo
        # pegado sin comillas lo reescribia el modelo en vez de verificarlo.
        # Y SE SACA DE LO QUE ESCRIBIO EL ALUMNO, no de la traduccion: el
        # tokenizador del traductor normaliza `ℕ` a `N` y `ℝ` a `R`, y Lean
        # recibia «example (a b : N) …», que no compila (22-10-2026). El
        # bloque con comillas el traductor no lo toca; lo suelto, si.
        original = getattr(self, "_consulta_original", None) or ""
        codigo_del_usuario = codigo_lean(original) or codigo_lean(input_text)
        if not codigo_del_usuario:
            # Defensa en profundidad: la rama RESPONSE filtra por
            # _is_mathematical, pero ASSIST no lo hacia. Si el clasificador se
            # equivoca (o la red devuelve ASSIST para todo), un saludo acababa
            # formalizandose en Lean 4: una llamada al LLM y una ejecucion de
            # Lean tiradas para devolver un sinsentido.
            if not self._es_consulta_matematica(input_text):
                context = self._find_relevant_context(input_text, self._graph)
                context["mode"] = self._mode.name
                llm_response = await self._llm.generate(input_text, context=context)
                return NucleoResponse(
                    content=llm_response.content,
                    action_type=ActionType.RESPONSE,
                    confidence=0.8,
                )
            return await self._math_via_lean(input_text)

        # ── Caso B: usuario envió código Lean → verificar, luego explicar ───
        # solo el codigo: la prosa de alrededor no va al verificador
        code = codigo_del_usuario

        # el usuario puede traer solo definiciones: que compilen ya es la
        # respuesta. Si declara un teorema, la auditoría es la estricta
        # (20-11-2026): sin `exigir_teorema`, un `example` con native_decide
        # o un `#exit` delante de la auditoría no se miraban.
        from nucleo.lean.client import _DECLARA, _sin_comentarios
        _con_teorema = bool(_DECLARA.search(_sin_comentarios(code)))
        result = await self._lean.check_code(code, exigir_teorema=_con_teorema)

        # El código del alumno también puede necesitar algo que la cabecera
        # recortada no trae (paso 2b' de `_math_via_lean`): con su
        # `import Mathlib` entero puede que compile.
        _entero_b = False
        if (not result.is_success
                and getattr(result, "status", None) == LeanResultStatus.ERROR
                and self._gobernada_activa("mathlib_entero_ante_error", code)):
            code_b, result_b, _entero_b = await self._mathlib_entero_si_compila(code, result)
            if _entero_b:
                # lo que se explica es lo que Lean compiló
                code, result = code_b, result_b

        if result.is_success:
            verification_line = "✓ **Verificado** — Lean 4 aceptó la prueba sin errores."
            confidence    = 0.95
            success_value = 1.0
            error_section = ""
        elif result.status == LeanResultStatus.SORRY:
            from nucleo.lean.client import con_mathlib_entero as _entero_ctx
            with _entero_ctx(_entero_b):
                sorry_content, confidence, success_value, _compuesta = await self._try_solve_sorries(
                    code, result
                )
                _r_comp = (await self._lean.check_code(_compuesta, exigir_teorema=_con_teorema)
                           if _compuesta else None)
            if _r_comp is not None and _r_comp.is_success:
                # la prueba completa, con los cierres de la cascada, es lo que
                # se explica: es lo que Lean verificó. PERO NO ES LA DEL
                # ALUMNO (20-11-2026): decía «Verificado» de una prueba con
                # huecos que el sistema había cerrado. Se dice quién los cerró.
                code = _r_comp.codigo_verificado or _compuesta
                verification_line = ("⚠ **Tu prueba deja huecos (`sorry`)**. La cascada de "
                                     "tácticas los cerró y Lean 4 aceptó la prueba completa "
                                     "con esos cierres: el código de abajo es tu prueba "
                                     "completada por el sistema, no la tuya tal cual.")
                confidence, success_value = 0.95, 1.0
            elif _compuesta:
                verification_line = ("⚠ **Sorry detectado** — la cascada cerró cada "
                                     "`sorry`, pero la prueba completa no pasó la "
                                     "verificación.")
            else:
                verification_line = f"⚠ **Sorry detectado** — {sorry_content}"
            error_section = ""
        else:
            error_info = self._analyze_lean_errors(result)
            first_err   = result.get_first_error() or "desconocido"
            mapper = TacticMapper()
            suggestions = (
                mapper.suggest_tactics(self._state.lean_goal)
                if self._state.lean_goal else []
            )
            verification_line = f"✗ **Error** (`{error_info.get('type', 'unknown')}`): {first_err}"
            error_section = (
                f"\n\n**Tácticas sugeridas:** {', '.join(f'`{t}`' for t in suggestions[:4])}"
                if suggestions else ""
            )
            confidence    = 0.5
            success_value = -0.5

        if _entero_b:
            verification_line += " (compilado con `import Mathlib` entero)"

        # El LLM genera SOLO la explicación didáctica (sin repetir el código)
        explain_prompt = (
            "Aquí hay una prueba en Lean 4. Tu tarea es explicarla en lenguaje natural.\n\n"
            f"```lean\n{code}\n```\n\n"
            f"Estado de la verificación: {verification_line}\n\n"
            "Estructura tu respuesta EXACTAMENTE así:\n\n"
            "## ¿Qué demuestra esta prueba?\n"
            "[Explica el enunciado matemático con tus palabras. Sin código.]\n\n"
            "## Idea central\n"
            "[La estrategia o intuición matemática que hace funcionar la prueba.]\n\n"
            "## Paso a paso\n"
            "[Explica cada táctica o bloque de código: qué hace y por qué se usa ahí. "
            "Puedes mencionar los nombres de las tácticas pero explica su significado.]\n\n"
            + (
                "## Cómo corregir los errores\n"
                "[Explica la causa del error y cómo solucionarlo.]\n"
                if success_value < 0 else
                "## Por qué es matemáticamente válida\n"
                "[Señala qué hace que la prueba sea correcta y completa.]\n"
            )
        )
        # Explicar, no formalizar: va el prompt del alumno.
        llm_response = await self._llm.generate(
            explain_prompt, system=LLMClient.EXPLICACION_SYSTEM_PROMPT,
            context=context)

        # Ensamblar: explicación LLM → código limpio → estado de verificación
        content = (
            f"{llm_response.content}\n\n"
            f"---\n\n"
            f"## Código Lean 4\n\n"
            f"```lean\n{code}\n```\n\n"
            f"{verification_line}{error_section}"
        )

        self._record_lean_experience("lean-tactics", success_value)

        # EL VEREDICTO DE LEAN SOBRE EL CÓDIGO DEL ALUMNO (20-11-2026). Sin
        # metadata, el Verificador pintaba «Respuesta sin verificación formal:
        # no pasó por Lean» al lado de «Lean OK». Es el de SU código: si la
        # cascada cerró sus huecos, su prueba sigue siendo parcial.
        _estado = getattr(result, "status", None)
        if getattr(result, "is_success", False):
            _veredicto = "verificado" if _con_teorema else "sin_teorema"
        elif _estado == LeanResultStatus.SORRY:
            _veredicto = "parcial"
        elif _estado == LeanResultStatus.TIMEOUT:
            _veredicto = "timeout"
        elif _estado == LeanResultStatus.NOT_AVAILABLE:
            _veredicto = "sin_entorno"
        else:
            _veredicto = "no_verificado"

        return NucleoResponse(
            content=content,
            action_type=ActionType.ASSIST,
            lean_result=result,
            confidence=confidence,
            metadata={"verification_status": _veredicto, "codigo_del_usuario": True},
        )

    # =========================================================================
    # LEAN-FIRST PIPELINE (v7.0 — arquitectura central)
    # =========================================================================

    _MATH_KEYWORDS = frozenset({
        # Español
        "teorema", "lema", "proposicion", "corolario", "demostracion",
        "prueba", "demostrar", "demuestra", "probar", "verifica", "verificar",
        "calcular", "hallar", "encontrar", "enuncia", "enunciar",
        "derivada", "integral", "limite", "serie", "sucesion",
        "convergencia", "divergencia", "continua", "diferenciable", "analitica",
        "grupo", "anillo", "campo", "espacio", "subespacio", "base", "dimension",
        "vector", "matriz", "determinante", "eigenvalor", "autovalor",
        "polinomio", "funcion", "biyeccion", "inyectiva", "sobreyectiva",
        "isomorfismo", "homomorfismo", "endomorfismo", "automorfismo",
        "conjunto", "subconjunto", "interseccion", "union", "complemento",
        "cardinalidad", "infinito", "infinitos", "axioma", "hipotesis", "conclusion",
        "logica", "cuantificador", "implicacion", "equivalencia", "negacion",
        "topologia", "metrica", "norma", "producto", "suma", "algebra",
        "geometria", "numero", "numeros", "primo", "primos", "divisible", "modulo", "congruencia",
        "categoria", "funtor", "transformacion", "natural", "adjunto",
        # Términos matemáticos comunes (con y sin acento)
        "irracional", "racional", "real", "complejo", "raiz", "raices",
        "pitagoras", "pitágoras", "yoneda", "curry", "howard", "fermat",
        "euler", "gauss", "riemann", "cantor", "galois", "noether",
        "demostracion", "induccion", "contradiccion", "absurdo",
        "inyectivo", "sobreyectivo", "biyectivo", "isomorfo",
        "triangulo", "angulo", "hipotenusa", "cateto", "rectangulo",
        # English
        "theorem", "lemma", "proposition", "corollary", "proof",
        "prove", "show", "verify", "compute", "find", "calculate",
        "derivative", "integral", "limit", "series", "sequence",
        "convergence", "continuous", "differentiable", "analytic",
        "group", "ring", "field", "space", "subspace", "basis", "dimension",
        "vector", "matrix", "determinant", "eigenvalue",
        "polynomial", "function", "bijection", "injection", "surjection",
        "isomorphism", "homomorphism", "endomorphism", "automorphism",
        "set", "subset", "intersection", "union", "complement", "cardinality",
        "axiom", "hypothesis", "logic", "quantifier", "implication",
        "topology", "metric", "norm", "algebra", "geometry",
        "prime", "divisible", "modulo", "congruence",
        "category", "functor", "adjoint",
        # Lean / formal
        "lean", "simp", "ring", "omega", "induction", "cases",
        "have", "intro", "apply", "exact", "rfl", "sorry",
    })

    _MATH_SYMBOLS = frozenset("∀∃∈∉⊆⊇⊂⊃∪∩∅∑∏∫∂∇∞αβγδεζηθλμνξρστφχψω")

    _MATH_LATEX = (
        r"\frac", r"\sum", r"\int", r"\forall", r"\exists",
        r"\in", r"\subset", r"\mathbb", r"\sqrt", r"\prod",
        r"\lim", r"\infty", r"\partial",
    )

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Quita acentos y pasa a minúsculas (para matching robusto)."""
        import unicodedata
        return "".join(
            c for c in unicodedata.normalize("NFD", text.lower())
            if unicodedata.category(c) != "Mn"
        )

    #: Formas ARITMÉTICAS Y ALGEBRAICAS que hacen matemática a una consulta.
    #:
    #: Cada patrón exige un operador ENTRE operandos. Un dígito suelto no basta
    #: —«tengo 2 gatos», «quedamos a las 3»— y por eso ninguna se dispara con
    #: un número aislado. Se evalúan sobre el texto normalizado (sin acentos).
    _MATH_FORMAS = (
        # 2 + 2 · 15*4 · 3.5 / 7 · 2^10
        r"\d\s*[+\-*/^]\s*\d",
        # x^2 · n^k — potencia; el acento circunflejo casi no aparece en prosa
        r"[a-z0-9]\s*\^\s*[a-z0-9]",
        # x = 5 · 2x + 1 = 0 · f(x)=... — ecuación con incógnita o número
        r"[a-z0-9)]\s*=\s*[-+]?\s*[a-z0-9(]",
        # desigualdades entre operandos
        r"[a-z0-9)]\s*(<=|>=|<|>)\s*[-+]?\s*[a-z0-9(]",
        # operadores escritos: 15 por 4 · 7 mas 3 · 20 entre 5 · 9 menos 2
        r"\d\s+(por|mas|menos|entre|dividido|multiplicado|elevado)\s+\d",
        # raiz/factorial/porcentaje aplicados a algo
        r"raiz\s+(cuadrada|cubica|de)",
        r"\d\s*!\B",
        r"\d\s*%",
        # notación de conjuntos o funciones con argumento
        r"[a-z]\s*\(\s*[a-z0-9]",
    )

    def _es_consulta_matematica(self, texto: str) -> bool:
        """La puerta a Lean, preguntada sobre LO QUE ESCRIBIO EL ALUMNO.

        EL FALLO QUE CIERRA, y es el mas caro que ha tenido este sistema.
        Consulta real:

            «Demuestra que la raiz cuadrada de 2 es irracional»

        El traductor —`Helsinki-NLP/opus-mt-es-en`, 74 M— la convierte en

            «It shows that the square root of 2 is irrational.»

        El imperativo «demuestra» se vuelve declarativo «it shows that», y
        sobre ESA frase `_is_mathematical` contesta False. Resultado: la
        consulta canonica del proyecto —la irracionalidad de raiz de 2— nunca
        llegaba a Lean. Devolvia prosa plausible sin verificar, que es
        exactamente lo que este sistema existe para no hacer.

        Nadie lo veia porque las dos piezas estaban bien por separado: el
        traductor traduce y el clasificador clasifica. Lo que estaba mal era
        el ORDEN — se le preguntaba al clasificador sobre un texto que el
        alumno no escribio.

        SE PREGUNTA POR LAS DOS, y la razon es de coste asimetrico: un falso
        positivo gasta una llamada y una compilacion de Lean; un falso
        negativo apaga el producto entero para esa consulta y devuelve prosa
        con aspecto de respuesta. Ante la duda, se formaliza.
        """
        original = getattr(self, "_consulta_original", None)
        if original and original != texto and self._is_mathematical(original):
            return True
        return self._is_mathematical(texto)

    def _is_mathematical(self, text: str) -> bool:
        """
        Clasificar si una consulta es matematica.

        Criterios (cualquiera es suficiente):
        - Contiene vocabulario matematico formal (keywords)
        - Contiene simbolos matematicos Unicode
        - Contiene comandos LaTeX matematicos

        Excluye frases puramente conversacionales como saludo/despedida.
        """
        low = text.lower()
        # Versión sin acentos para matching más robusto
        normalized = self._normalize_text(text)

        # Frases puramente conversacionales → no matematico
        conversational_starters = (
            "hola", "buenos", "buenas", "gracias", "adios", "hasta",
            "como estas", "como te llamas", "que eres", "quien eres",
            "hi ", "hello", "thanks", "bye",
        )
        if any(normalized.strip().startswith(s) for s in conversational_starters):
            return False

        # Simbolos matematicos Unicode
        if any(ch in text for ch in self._MATH_SYMBOLS):
            return True

        # LaTeX matematico
        if any(cmd in text for cmd in self._MATH_LATEX):
            return True

        # «MUESTRA QUE» Y LAS VARIABLES ENTRE DÓLARES (27-10-2026). «Muestra
        # que si $U$ es abierto en $X$ y $A$ es cerrado en $X$…» (Munkres
        # 17.4, en el banco de la transición) no tenía keyword, símbolo ni
        # comando LaTeX: se fue a la rama conversacional y Lean no lo vio. El
        # `$` tiene que abrir con una letra o una barra, para que «cuesta $5 o
        # $10» no cuente.
        if "muestra que" in normalized or re.search(r"\$[A-Za-z\\][^$\n]{0,80}\$", text):
            return True

        # Keywords: match sobre tokens (versión original y sin acentos)
        punct = "¿?.,;:!()[]{}\"'"
        tokens_raw = set(w.strip(punct) for w in low.split())
        tokens_norm = set(w.strip(punct) for w in normalized.split())
        if (tokens_raw | tokens_norm) & self._MATH_KEYWORDS:
            return True

        # Substring match para nombres propios y términos compuestos
        if any(kw in normalized for kw in (
            "pitagor", "pythag", "yoneda", "fermat", "euler", "gauss",
            "riemann", "cantor", "noether", "galois", "curry-howard",
            "irracional", "irracionalidad",
        )):
            return True

        # ARITMÉTICA Y ECUACIONES, que no tenían ninguna regla.
        #
        # El clasificador solo miraba VOCABULARIO —keywords, símbolos Unicode,
        # LaTeX— así que «¿cuánto es 2 + 2?» salía NO matemático y se iba a la
        # rama conversacional, saltándose Lean por completo. Es justo el caso
        # para el que existe el pipeline: `_lean_reward` del entrenamiento
        # trata explícitamente la forma `a OP b = N`.
        #
        # Se exige un OPERADOR ENTRE OPERANDOS, no solo la presencia de un
        # dígito: «tengo 2 gatos» no es una consulta matemática y no debe
        # entrar. Por eso ninguna de estas reglas se dispara con un número
        # suelto.
        if any(re.search(p, normalized) for p in self._MATH_FORMAS):
            return True

        return False

    def _demo_educational_response(self, input_text: str) -> "NucleoResponse":
        """
        Respuesta educativa para modo demo (sin API key).

        Clasifica la consulta usando el grafo de skills del NLE y construye
        una respuesta matemática estructurada que incluye:
        - Explicación del concepto/teorema
        - Plantilla Lean 4 con sorry
        - Nota sobre las capacidades completas del sistema
        """
        import unicodedata
        def _norm(s: str) -> str:
            """Quita acentos y pasa a minúsculas para matching robusto."""
            return "".join(
                c for c in unicodedata.normalize("NFD", s.lower())
                if unicodedata.category(c) != "Mn"
            )

        q = _norm(input_text)

        # ── Clasificar dominio y elegir contenido ─────────────────────────────
        # Diccionario: (keywords sin acento) → (título, explicación, lean_template)
        _KNOWN = {
            ("pitagor", "pythag", "hipotenusa", "cateto"): (
                "Teorema de Pitágoras",
                (
                    "El **Teorema de Pitágoras** establece que en todo triángulo rectángulo, "
                    "el cuadrado de la longitud de la hipotenusa $c$ es igual a la suma de los "
                    "cuadrados de los dos catetos $a$ y $b$:\n\n"
                    "$$a^2 + b^2 = c^2$$\n\n"
                    "**Prueba clásica (por álgebra de áreas):** Considera un cuadrado de lado "
                    "$(a+b)$. Su área es $(a+b)^2 = a^2 + 2ab + b^2$. Coloca cuatro triángulos "
                    "rectángulos iguales en sus esquinas: cada uno tiene área $\\frac{1}{2}ab$. "
                    "El cuadrado interior tiene lado $c$, así que $c^2 = (a+b)^2 - 4\\cdot\\frac{ab}{2} "
                    "= a^2 + b^2$. $\\blacksquare$\n\n"
                    "**En Mathlib (Lean 4):** El teorema está disponible como "
                    "`EuclideanGeometry.dist_sq_eq_dist_sq_add_dist_sq_of_angle_eq_pi_div_two` "
                    "o, para vectores, vía el producto interno."
                ),
                (
                    "import Mathlib.Geometry.Euclidean.Basic\n"
                    "import Mathlib.Analysis.InnerProductSpace.Basic\n\n"
                    "-- Pitágoras para vectores ortogonales en ℝ²\n"
                    "example (a b : ℝ) : (a, b).1 ^ 2 + (a, b).2 ^ 2 =\n"
                    "    ‖(a, b)‖ ^ 2 := by\n"
                    "  simp [Prod.norm_sq, sq_abs]\n\n"
                    "-- Para triángulos rectángulos reales:\n"
                    "-- ver Mathlib.Geometry.Euclidean.Angle.Sphere"
                ),
            ),
            ("yoneda",): (
                "Lema de Yoneda",
                (
                    "El **Lema de Yoneda** es uno de los resultados centrales de la Teoría de "
                    "Categorías. Dado un funtor $F : \\mathcal{C} \\to \\mathbf{Set}$ y un objeto "
                    "$A \\in \\mathcal{C}$, existe una biyección natural:\n\n"
                    "$$\\mathrm{Nat}(\\mathcal{C}(A, -),\\, F) \\cong F(A)$$\n\n"
                    "**Significado:** Un objeto queda completamente determinado por los morfismos "
                    "que salen de él. Dos objetos con los mismos funtores representables son "
                    "isomorfos (full faithfulness de la inmersión de Yoneda).\n\n"
                    "**Corolario clave:** La inmersión de Yoneda "
                    "$\\mathbf{y}: \\mathcal{C} \\hookrightarrow [\\mathcal{C}^{op}, \\mathbf{Set}]$ "
                    "es plena y fiel."
                ),
                (
                    "import Mathlib.CategoryTheory.Yoneda\n\n"
                    "open CategoryTheory\n\n"
                    "-- El lema de Yoneda está en Mathlib:\n"
                    "-- yonedaEquiv : (yoneda.obj X ⟶ F) ≃ F.obj X\n\n"
                    "example {C : Type*} [Category C] (X : C)\n"
                    "    (F : Cᵒᵖ ⥤ Type*) :\n"
                    "    (yoneda.obj X ⟶ F) ≃ F.obj (Opposite.op X) :=\n"
                    "  yonedaEquiv"
                ),
            ),
            ("curry", "howard", "curry-howard"): (
                "Correspondencia Curry-Howard",
                (
                    "La **Correspondencia Curry-Howard** (o isomorfismo proposiciones-tipos) "
                    "establece una equivalencia profunda entre:\n\n"
                    "| Lógica | Tipos |\n"
                    "|---|---|\n"
                    "| Proposición $P$ | Tipo $\\alpha$ |\n"
                    "| Prueba de $P$ | Término $t : \\alpha$ |\n"
                    "| $P \\Rightarrow Q$ | Función $\\alpha \\to \\beta$ |\n"
                    "| $P \\wedge Q$ | Par $(\\alpha \\times \\beta)$ |\n"
                    "| $P \\vee Q$ | Suma $\\alpha \\oplus \\beta$ |\n"
                    "| $\\bot$ (falso) | Tipo vacío `Empty` |\n\n"
                    "En Lean 4 (y Coq), las proposiciones **son** tipos. Una prueba de "
                    "`P → Q` es literalmente una función que convierte pruebas de `P` en pruebas de `Q`."
                ),
                (
                    "-- En Lean 4, proposiciones son tipos (Sort 0 = Prop)\n"
                    "-- Una prueba es un término del tipo correspondiente\n\n"
                    "-- Implicación = función\n"
                    "example (P Q : Prop) (h : P → Q) (hp : P) : Q := h hp\n\n"
                    "-- Conjunción = par\n"
                    "example (P Q : Prop) (hp : P) (hq : Q) : P ∧ Q := ⟨hp, hq⟩\n\n"
                    "-- Disyunción = suma\n"
                    "example (P Q : Prop) (hp : P) : P ∨ Q := Or.inl hp"
                ),
            ),
            ("irrac", "sqrt", "raiz", "irracional", "sqrt(2)", "raiz cuadrada"): (
                "Irracionalidad de √2",
                (
                    "**Teorema:** $\\sqrt{2}$ es irracional.\n\n"
                    "**Prueba (por contradicción):** Supón que $\\sqrt{2} = p/q$ con $p, q \\in \\mathbb{Z}$, "
                    "$\\gcd(p, q) = 1$. Entonces $2 = p^2/q^2$, por lo que $p^2 = 2q^2$. "
                    "Luego $p^2$ es par, entonces $p$ es par: $p = 2k$. Sustituyendo: "
                    "$4k^2 = 2q^2$, o sea $q^2 = 2k^2$, así $q$ es par. "
                    "Pero entonces $\\gcd(p,q) \\geq 2$, contradicción. $\\blacksquare$"
                ),
                (
                    "import Mathlib.Data.Real.Irrational\n\n"
                    "-- Disponible directamente en Mathlib:\n"
                    "example : Irrational (Real.sqrt 2) :=\n"
                    "  irrational_sqrt_two\n\n"
                    "-- Versión manual con norm_num:\n"
                    "example : ¬ ∃ (p q : ℤ), q ≠ 0 ∧ Real.sqrt 2 = p / q := by\n"
                    "  sorry  -- demostración completa requiere API key"
                ),
            ),
        }

        title, explanation, lean_template = (
            "Consulta matemática",
            "",
            "-- Formalización pendiente: conecta una API key para generar código Lean 4 real.",
        )

        for keywords, content in _KNOWN.items():
            if any(k in q for k in keywords):
                title, explanation, lean_template = content
                break

        if not explanation:
            # Sin plantilla conocida: describir lo que el grafo sí sabe de la consulta.
            ctx = self._find_relevant_context(input_text, self._graph)
            # Las claves son las que devuelve _find_relevant_context, no "skills".
            skills_found = ctx.get("relevant_skills", [])
            pilar = ctx.get("pillar") or "—"
            compuesto = ctx.get("concepto_compuesto") or []

            if not self._es_consulta_matematica(input_text):
                title = "Modo demo"
                explanation = (
                    "Esta consulta no es matemática, así que el NLE no la envía a Lean. "
                    "Sin API key no hay conversación disponible: **conecta una clave** "
                    "(Anthropic, Google o Groq) en el panel lateral."
                )
                lean_template = "-- Sin formalización: la consulta no es matemática."
            else:
                lineas = [
                    f"El NLE clasificó la consulta en el pilar **{pilar}**.",
                    "",
                ]
                if skills_found:
                    lineas.append(
                        "Skills activados: "
                        + ", ".join(f"`{s}`" for s in skills_found[:4])
                    )
                else:
                    lineas.append(
                        "No se activó ningún skill concreto del grafo para esta consulta."
                    )
                if compuesto:
                    # es una lista: hasta el 15-10-2026 salia tal cual,
                    # «**['Convexity']**», y con la palabra «emergente»
                    lineas.append("Concepto compuesto que lo integra: **"
                                  + ", ".join(compuesto) + "**.")
                lineas += [
                    "",
                    "Para obtener enunciado preciso, demostración paso a paso y "
                    "código Lean 4 verificado con Mathlib, **conecta una API key** "
                    "en el panel lateral.",
                ]
                explanation = "\n".join(lineas)

        content = (
            f"## {title}\n\n"
            f"{explanation}\n\n"
            f"---\n\n"
            f"**Lean 4 — plantilla (modo demo)**\n\n"
            f"```lean\n{lean_template}\n```\n\n"
            f"> 🔑 **Modo demo activo.** Conecta una API key en el panel lateral "
            f"para obtener: formalización Lean 4 completa generada por el LLM, "
            f"verificación automática con Mathlib, y explicación detallada paso a paso."
        )
        return NucleoResponse(
            content=content,
            action_type=ActionType.ASSIST,
            confidence=0.7,
            metadata={"mode": "demo_educational"},
        )

    async def _math_educational_explanation(
        self, input_text: str, context: dict
    ) -> "NucleoResponse":
        """
        Respuesta educativa directa para queries históricas/geométricas/intuitivas.

        Usa el LLM para dar una respuesta en lenguaje natural rico (demostración
        geométrica, enunciado histórico, intuición), con Lean 4 como apéndice opcional.
        No fuerza la formalización Lean como paso principal.
        """
        from nucleo.llm.client import LLMClient
        edu_system = (
            "Eres un matemático y divulgador experto, con profundo conocimiento de "
            "la historia de las matemáticas y la demostración geométrica. "
            "Respondes en lenguaje natural claro y didáctico. "
            "Cuando explicas una demostración, la haces visual, paso a paso, con "
            "figuras descritas con palabras. No generes código Lean 4 a menos que "
            "el usuario lo pida explícitamente."
        )
        # Esta ruta NO ejecuta Lean (una prueba por reordenamiento de areas no
        # es formalizable directamente). Por eso el paso 4 es el punto debil:
        # si se le pide al LLM que hable de Mathlib sin material, improvisa
        # nombres de lemas. Se le ancla con la referencia verificada, y si no
        # hay ninguna se le prohibe nombrar lemas concretos.
        ref = _mathlib_ref_for(self._normalize_text(input_text))
        if ref:
            paso4 = (
                "4. **Nota Lean 4** (breve) — usa EXCLUSIVAMENTE la referencia "
                "verificada de abajo. No cites ningún otro nombre de lema ni de "
                "módulo, y no alteres los que aparecen ahí.\n\n"
                f"Referencia de Mathlib verificada con `lake env lean`:\n"
                f"```lean\n{ref}\n```\n"
            )
        else:
            paso4 = (
                "4. **Nota Lean 4** (breve) — describe en prosa CÓMO se abordaría "
                "la formalización. No inventes nombres de lemas, teoremas ni "
                "módulos de Mathlib: si no estás seguro de un nombre exacto, di "
                "que habría que localizarlo en Mathlib en vez de escribirlo.\n"
            )

        edu_prompt = (
            f"Responde a la siguiente pregunta matemática de forma educativa y completa:\n\n"
            f"{input_text}\n\n"
            "Estructura tu respuesta con:\n"
            "1. **Enunciado** — cómo se formula el resultado (con notación matemática $...$)\n"
            "2. **Contexto histórico** — si aplica, quién lo descubrió y cuándo\n"
            "3. **Demostración / Explicación** — paso a paso, geométrica/visual si se pide, "
            "con intuición clara\n"
            f"{paso4}\n"
            # NO «el mismo idioma que el usuario»: la pregunta que llega aquí
            # puede venir ya traducida al inglés, y con esa instrucción el
            # modelo contestaría en inglés a un alumno que escribió en español.
            + (self._idioma_de_salida())
        )
        resp = await self._llm.generate(edu_prompt, system=edu_system, context=context)
        return NucleoResponse(
            content=resp.content,
            action_type=ActionType.ASSIST,
            confidence=0.88,
            # sin_verificacion_lean: la UI debe poder avisar de que esta ruta
            # no paso por el verificador.
            metadata={"mode": "educational_explanation", "sin_verificacion_lean": True},
        )

    async def _review_document_for_errors(
        self, input_text: str, context: dict
    ) -> "NucleoResponse":
        """
        Revision critica de un documento/paper completo (no un objetivo unico).

        A diferencia de _math_via_lean (que formaliza UN enunciado puntual),
        aqui el LLM recorre TODO el texto adjunto — teoremas, corolarios,
        lemas, proposiciones — y lista errores concretos de cada uno, citando
        cual es el resultado afectado. No inventa ni sustituye un teorema
        distinto al pedido por el usuario.
        """
        from nucleo.llm.client import LLMClient

        if self._llm is not None and self._llm.is_demo:
            return self._demo_educational_response(input_text)

        review_system = (
            "Eres un revisor matematico riguroso (estilo referee de revista). "
            "Tu unica tarea es encontrar errores REALES en el documento que el "
            "usuario adjunta: errores logicos, definiciones mal planteadas, "
            "pasos de demostracion que no se siguen, hipotesis faltantes, "
            "notacion inconsistente, o enunciados formalmente vacios/triviales. "
            "Debes recorrer TODOS los teoremas, corolarios, lemas y "
            "proposiciones presentes en el texto adjunto, uno por uno — no "
            "selecciones solo uno ni inventes un enunciado distinto al que "
            "esta en el documento. Si un resultado esta correcto, dilo "
            "brevemente y sigue con el siguiente; no fuerces una critica "
            "donde no la hay. Cuando un error involucre codigo Lean 4, puedes "
            "citar el fragmento exacto, pero NO conviertas la respuesta en un "
            "intento de formalizar/probar el teorema desde cero."
        )
        review_prompt = (
            f"{input_text}\n\n"
            "Estructura tu respuesta como una lista, un item por cada "
            "teorema/corolario/lema/proposicion identificado en el documento:\n\n"
            "### [Nombre o numero del resultado]\n"
            "- **Enunciado**: (cita breve)\n"
            "- **Veredicto**: ✅ Correcto / ⚠️ Parcialmente correcto / ❌ Incorrecto\n"
            "- **Error encontrado**: (explicacion precisa y especifica; si no hay "
            "error, escribe 'Ninguno')\n\n"
            "Al final agrega un resumen general de cuantos resultados tienen "
            "errores y cuales son los mas graves."
        )
        resp = await self._llm.generate(review_prompt, system=review_system, context=context)
        return NucleoResponse(
            content=resp.content,
            action_type=ActionType.ASSIST,
            confidence=0.85,
            # es la opinión del modelo: la página tiene que decirlo, como en la otra
            # ruta sin Lean, y decir dónde la comprueba Lean
            metadata={"mode": "document_review", "sin_verificacion_lean": True,
                      "aviso_sin_lean": (
                          "Es la lectura del modelo: Lean no comprobó ninguno de estos "
                          "juicios. Para que Lean revise tu demostración paso a paso, usa "
                          "**Revisar una demostración** en la página **Verificador**.")},
        )

    async def _math_via_lean(self, input_text: str,
                             solo_prueba: bool = False) -> "NucleoResponse":
        """
        Pipeline principal para consultas matematicas.

        Arquitectura (Lean-primero):
          1. LLM formaliza el enunciado en Lean 4   (rol: formalizador)
          2. Lean verifier comprueba la prueba        (fuente de verdad)
          3. Si hay sorry → solver cascade intenta llenarlos
          4. LLM traduce el resultado a lenguaje natural amable
             (rol: traductor, NO razonador)

        La verdad matematica viene de Lean, no del LLM.
        """
        # Demo mode: skip Lean pipeline, return structured educational content
        if self._llm is not None and self._llm.is_demo:
            self._log_motivo_demo("is_demo")
            return self._demo_educational_response(input_text)

        # Extra guard: provider package not installed → _get_client() falls back
        # to DemoLLMClient even when api_key is set (is_demo would be False).
        # Running the pipeline with DemoLLMClient produces garbled output.
        from nucleo.llm.client import LLMClient, DemoLLMClient as _DemoClient
        if self._llm is not None and isinstance(self._llm._get_client(), _DemoClient):
            self._log_motivo_demo("cliente_demo")
            return self._demo_educational_response(input_text)

        from nucleo.multi_agent.specialized_agent import classify_query
        from nucleo.multi_agent.colimit_agents import domain_default_tactic

        # ── La sintaxis del enunciado, ANTES de gastar nada ──────────────────
        #
        # Un paréntesis sin cerrar no hace que el sistema falle: hace algo
        # peor. El modelo formaliza la fórmula que él cree que el alumno quiso
        # escribir, Lean verifica ESA, y la respuesta sale con el sello de
        # «verificado» puesto sobre un enunciado que nadie pidió. El único
        # momento en que eso se puede ver es aquí, mirando lo que el alumno
        # escribió antes de que nadie lo reinterprete.
        #
        # NO BLOQUEA. Sobre los 23 243 enunciados de LeanWorkbook —todos
        # correctos— el revisor se equivoca en el 0,6 % cuando dice
        # «delimitador», que es el único motivo que se le enseña al alumno.
        # Negarle el servicio a ese 0,6 % sería peor que el aviso de más.
        from nucleo.sintaxis import revisar as _revisar_sintaxis
        try:
            _revision = _revisar_sintaxis(input_text)
        except Exception as e:                                  # noqa: BLE001
            # La capa de sintaxis es un extra: si se cae, la consulta sigue.
            logger.debug(f"revisión de sintaxis no disponible: {e}")
            _revision = None

        lean_system = LLMClient.LEAN_SYSTEM_PROMPT
        context = self._find_relevant_context(input_text, self._graph)
        context["task"] = "lean_formalization"

        # ── Clasificación de área → táctica por defecto del ColimitAgent ─────
        # El join-envoltorio del área detectada provee la táctica de entrada
        # al SolverCascade (paper §3.5, Principio 3.1).
        _area = classify_query(input_text)

        # ── EL DECISOR: qué capacidades corren para esta consulta ────────────
        #
        # No es una preferencia: lee el veredicto de los ficheros de medición
        # y deja correr sólo lo que bate a su modelo nulo. Ver
        # `nucleo/decisor.py`. Lo que se midió peor que su nulo —entre ello el
        # orden de la cascada por área, 1,262 posiciones contra 1,091 de
        # «simp primero»— ya no está en el código.
        from nucleo.decisor import Contexto as _Ctx, decidir as _decidir
        try:
            _plan = _decidir(_Ctx(
                consulta=input_text, es_matematica=True, area=_area,
                rasgos=(_revision.rasgos if _revision is not None else {})))
            _corre = {c.nombre for c in _plan.activas}
        except Exception as e:                                  # noqa: BLE001
            # SI EL DECISOR NO ESTA, SE EJECUTA TODO — y hay que escribirlo
            # entero, no de memoria.
            #
            # El respaldo decia «se ejecuta todo» y traia UN solo nombre, asi
            # que cualquier capacidad que se cableara despues quedaba apagada
            # justo cuando el decisor fallaba. Un respaldo que apaga cosas en
            # silencio es peor que no tenerlo: el sistema degrada y nadie se
            # entera, que es la familia de fallo contra la que este repositorio
            # tiene una suite entera.
            #
            # La regla correcta es la conservadora: sin veredicto, se hace lo
            # que se hacia antes de que existiera el decisor.
            logger.warning("decisor no disponible, se ejecuta todo: %s", e)
            _plan, _corre = None, _TODAS_LAS_GOBERNADAS

        # LO QUE EL GRAFO PONE EN EL PROMPT DE SISTEMA (10-11-2026).
        #
        # `LLMClient.generate` añade al prompt de sistema, bajo «Contexto
        # actual», el dict de `_find_relevant_context` ENTERO: los conceptos
        # emparejados, sus prerrequisitos, las tácticas y estrategias vecinas,
        # el pilar y los nombres. Así ha sido siempre, en cada llamada de este
        # camino —formalizar, reintentar, revisar y explicar—, y el catálogo
        # decía que las aristas «morían en el dict». No morían: iban aquí, sin
        # decisor y sin medir (`scripts/lazos_del_carcaj.py`).
        #
        # No se cambia lo que se sirve. Se le pone nombre y se deja en manos
        # del decisor, para que el panel diga lo que corre y una campaña pueda
        # quitarlo. Si no corre, al modelo solo le llega la tarea.
        _ctx_modelo = (context if "contexto_del_grafo_en_el_sistema" in _corre
                       else {"task": context.get("task", "lean_formalization")})

        # L3 EN EL CAMINO. Se conecta o se desconecta por consulta, segun el
        # veredicto de `modelo_de_orden_de_cascada` (0,621 de acierto contra
        # 0,318 de responder siempre `nlinarith`).
        #
        # Se pasa None explicitamente cuando no corre, en vez de dejarlo sin
        # tocar: la cascada vive entre consultas, asi que no reponerlo lo
        # dejaria encendido para siempre desde la primera consulta que lo
        # encendiera — un estado pegajoso que ninguna medicion cubre.
        try:
            self._solver_cascade.set_tactic_ranker(
                self._tactic_ranker
                if ("modelo_de_orden_de_cascada" in _corre
                    and self._tactic_ranker is not None)
                else None)
        except Exception as e:                                  # noqa: BLE001
            logger.debug("no se pudo fijar el rankeador (%s)", type(e).__name__)

        # LOS MAPAS DE MATHLIB, AL LADO DEL CARCAJ.
        #
        # Mathlib trae mapas curados tema -> declaracion (docs/*.yaml,
        # `nucleo/lean/mapas.py`). Medido con la vara de L1
        # (scripts/mapas_de_mathlib_contra_el_carcaj.py): a igual volumen
        # nombran como el carcaj y aciertan en enunciados distintos —juntos, la
        # cobertura sobre ProofNet pasa de 16,6 % a 21,2 %—. Y traen TEOREMAS,
        # que el carcaj no ofrece: «teorema del punto fijo» ->
        # `ContractingWith.exists_fixedPoint`, que el grafo no tenia
        # (23-10-2026). Entran con la misma forma que los del carcaj
        # —«Mathlib · <tema>» -> nombres— y `_modulos_de_los_nombres` trae su
        # modulo igual.
        if "mapas_de_mathlib_en_el_prompt" in _corre:
            self._con_mapas_de_mathlib(context, input_text)

        # `_domain_tactic` NO llega a la cascada —ahí va `_tactica_aprendida`,
        # ver la llamada a `_try_solve_sorries`—: es la etiqueta con que se
        # reporta el resultado a la memoria de aprendizaje.
        _domain_tactic = domain_default_tactic(_area)
        # Vacia mientras no haya experiencia real. Se rellena abajo solo si el
        # agente especializado recuerda una tactica que YA funciono aqui; solo
        # entonces adelanta al orden medido.
        _tactica_aprendida = ""

        # Si el sistema multi-agente esta activo, preferir una tactica
        # aprendida de exito real en esta categoria (memoria procedimental
        # del agente especializado) sobre el valor estatico por defecto.
        # query_best_tactic nunca inventa: si no hay experiencia previa
        # suficiente devuelve None y _domain_tactic no cambia.
        if self._multi_agent_orchestrator is not None:
            try:
                _learned = self._multi_agent_orchestrator.mes_bridge.query_best_tactic(
                    _area, input_text
                )
                if _learned:
                    logger.debug(
                        f"_math_via_lean: tactica aprendida '{_learned}' "
                        f"reemplaza default '{_domain_tactic}' para area={_area!r}"
                    )
                    _domain_tactic = _learned
                    _tactica_aprendida = _learned
            except Exception as e:
                logger.debug(f"query_best_tactic error (no bloqueante): {e}")

        logger.debug(f"_math_via_lean: area={_area!r}, domain_tactic={_domain_tactic!r}")

        # ── Qué se pide, leído en LO QUE ESCRIBIÓ LA PERSONA (19-12-2026) ─────
        # Desde que la consulta se traduce (03-09-2026), las listas de palabras que
        # había aquí —en español— se miraban sobre la traducción: «enuncia…» y
        # «demostración visual» no casaban nunca. La regla y su medida, en
        # `nucleo/peticion.py`. Un enunciado sacado de un documento (`solo_prueba`) se
        # demuestra siempre: las palabras de la frase no lo desvían.
        from nucleo.peticion import (DEFINIR, ENUNCIAR, REVISAR, VISUAL, Peticion,
                                     que_pide)
        _escrito = (getattr(self, "_consulta_original", "") or input_text or "").strip()
        _pide = Peticion() if solo_prueba else que_pide(_escrito)
        # una prueba dibujada no se formaliza: la explica el modelo, y se avisa
        if _pide.clase == VISUAL:
            return await self._math_educational_explanation(_escrito, context)
        # revisar un texto no es UN objetivo que formalizar: por aquí el modelo inventaba
        # un teorema, a veces ajeno a lo pedido, en vez de listar los errores
        if _pide.clase == REVISAR:
            return await self._review_document_for_errors(_escrito, context)
        # → Lean formaliza la DEFINICIÓN (no una prueba): #check, structure, class
        _is_definitional = _pide.clase == DEFINIR

        # ── Paso 1: LLM formaliza → Lean 4 ──────────────────────────────────
        # Construir ejemplos few-shot relevantes (miniF2F)
        few_shot_block = self._build_few_shot_context(input_text)

        # ── Referencias ancladas (verdad matemática anclada en Mathlib) ─────
        # Ver _MATHLIB_REFS: el LLM no debe inventar nombres de lemas.
        q_norm = self._normalize_text(input_text)
        _ref = _mathlib_ref_for(q_norm)
        extra_ref = (
            f"\nMathlib reference for this topic:\n```lean\n{_ref}\n```\n"
            if _ref else ""
        )

        # EL ENUNCIADO ES EL QUE ESCRIBIÓ LA PERSONA; LA TRADUCCIÓN, UNA AYUDA
        # (19-12-2026). Iba al revés: primero la traducción como «Statement» y detrás sus
        # palabras, «por si» la otra no tenía sentido. El modelo lee español, y la
        # traducción local cambia las matemáticas en 27 de 100 enunciados («grupo de orden
        # par» → «pair-order group»): se formalizaba eso. Antes aún, hasta el 18-10, solo
        # veía la traducción, y «lagranje» llegó como «the farm».
        _linea_traduccion = (
            "Machine translation of it, made only to search the library: "
            f"«{input_text}»\n"
            "It may be wrong. Wherever the two disagree, the statement above is the "
            "right one.\n\n"
            if _escrito != (input_text or "").strip() else "")

        # ── Paso 1: Prompt de formalización — diferente para definiciones vs pruebas
        if _is_definitional:
            # Queries "qué es X" → Lean muestra la definición/tipo que ya existe
            # en Mathlib. El LLM NO inventa; Lean confirma que el tipo existe.
            formalize_prompt = (
                "Your only task is to write ONE Lean 4 code block that "
                "formalizes the DEFINITION or shows the concept in Mathlib.\n\n"
                f"Query: {_escrito}\n\n"
                + _linea_traduccion
                + (f"Mathlib references for this topic:\n```lean\n{extra_ref}\n```\n\n"
                   if extra_ref else "")
                + "MANDATORY instructions:\n"
                "- If the concept exists in Mathlib, use `#check ConceptName`.\n"
                "- If it is a structure or a class, write the `structure`/`class` with its fields.\n"
                "- Include the required Mathlib imports.\n"
                "- For definitions with universal properties, show the signature of the\n"
                "  evaluation map or the adjunction, with the correct types.\n"
                "- Do NOT try to prove any theorem — only formalize the definition.\n"
                "- Use `sorry` only if you need an unknown auxiliary term.\n"
                "- Output ONLY the Lean 4 block, nothing else.\n"
                "- CRITICAL: check that the types are consistent. Correct example:\n"
                "  eval : B^A × A → B  (the exponential is B^A, NOT C^A nor any other)."
            )
        else:
            # Queries de prueba → formalización estándar
            formalize_prompt = (
                "Your only task is to write ONE Lean 4 code block (not several) "
                "formalizing the following mathematical statement or question.\n\n"
                f"Statement: {_escrito}\n\n"
                + _linea_traduccion
                + extra_ref
                + (
                    f"Reference examples in Lean 4 (LeanWorkbook, real proofs):\n"
                    f"{few_shot_block}\n\n"
                    if few_shot_block else ""
                )
                + "MANDATORY instructions:\n"
                "- Write ONLY ONE Lean 4 code block. Nothing else.\n"
                "- The code must be self-contained (with the required imports).\n"
                "- If it is a claim, write it as a `theorem` or `lemma`.\n"
                + _INSTRUCCION_SORRY
                + "- FORBIDDEN: taking the main claim as a hypothesis and concluding it trivially.\n"
                "  FORBIDDEN EXAMPLE: `(h : a^2+b^2=c^2) : c^2=a^2+b^2 := h.symm` — a tautology.\n"
                "- FORBIDDEN: a statement whose conclusion is `True`. It compiles and proves\n"
                "  nothing; the pipeline rejects it as `vacuo`.\n"
                "- Universes: do NOT write `Type _` inside the statement. The `_` becomes a\n"
                "  fresh universe variable, fixed when the statement is elaborated, and no\n"
                "  proof term can then match it against the ambient variables' universes.\n"
                + (("VERIFIED Mathlib names for this query "
                    "(they exist; checked with #check):\n"
                    + "\n".join("  %s: %s" % (k, self._con_su_clase(v))
                                 for k, v in context["mathlib_verificado"].items())
                    + "\nUse these where they fit. If you need another one that is "
                      "not listed here, write it anyway, but be aware that it has "
                      "not been checked.\n"
                    # QUE CLASE ES CADA NOMBRE, Y POR QUE HACE FALTA DECIRLO.
                    #
                    # Los 205 nombres que el grafo ofrece son `structure` (53),
                    # `class` (43), `abbrev` (25) y `def` (84). NINGUNO es un
                    # teorema: el grafo aporta SUSTANTIVOS, y eso ya estaba
                    # medido. Lo que faltaba era decirselo al modelo.
                    #
                    # Sin esta linea, ante «demuestra que todo espacio
                    # vectorial tiene una base» escribio
                    #     ∃ (i) (b : i → V), Module.Basis i K V
                    # que pone un Type donde Lean espera un Prop. El nombre
                    # era correcto y el uso no: «existe una base» se escribe
                    # `Nonempty (Module.Basis i K V)`.
                    "A `structure`, `class`, `def` or `abbrev` is DATA, not a "
                    "proposition: it cannot be the body of an `exists ..., _` "
                    "nor the statement of a theorem. To say \"there exists an "
                    "X\" where X is one of those, write `Nonempty (X ...)`.\n\n")
                   if isinstance(context, dict) and context.get("mathlib_verificado")
                   else "")
                + (self._bloque_estructural(context)
                   if "contexto_estructural_en_el_prompt" in _corre else "")
                + "- FORBIDDEN: producing several versions of the same result.\n"
                "- If the statement you are given is FALSE, do NOT prove it: formalize its\n"
                "  NEGATION and open the block with the line\n"
                "  `-- REFUTATION: <why the statement is false>`.\n"
                # AMBIGÜEDAD: DECIRLA, NO RESOLVERLA EN SILENCIO.
                #
                # «Demuestra el teorema de punto fijo» tiene al menos cuatro
                # lecturas sin relación en Mathlib —Banach, Knaster-Tarski,
                # puntos fijos de acciones, punto fijo general— y el sistema
                # elegía Banach sin decir que elegía. Quien pregunta se
                # encuentra con la respuesta a otra cosa y no sabe por qué.
                #
                # Se pide por el mismo canal legible por máquina que la
                # refutación, para que el pipeline pueda leerlo y ponerlo
                # delante en vez de dejarlo enterrado en la prosa.
                "- If the request admits SEVERAL classical readings — there are four\n"
                "  unrelated fixed-point theorems in Mathlib, several completeness\n"
                "  theorems, and so on — pick the most likely one AND SAY WHICH, with\n"
                "  `-- READING: <the statement you chose> | also: <the other readings>`\n"
                "  as the FIRST line of the block. Do not resolve an ambiguity in\n"
                "  silence: the reader has to know which question is being answered.\n"
                # ESA LINEA LA LEE EL ALUMNO, no Lean: sale tal cual como
                # primera linea de la respuesta. En una consulta real en
                # español salio en ingles —«The compactness theorem of
                # first-order logic»—, que es la misma frontera de idioma que
                # el resto del sistema cruza de vuelta y esta no cruzaba.
                + ("  Write the text of that READING line in SPANISH: it is shown\n"
                   "  to the reader as-is, and the reader asked in Spanish.\n"
                   if getattr(self, "_respuesta_en_espanol", False) else "")
                +
                "- Use the appropriate Mathlib types and theorems.\n"
                "- Do not put explanations outside the code block."
            )
        lean_gen = await self._llm.generate(
            formalize_prompt, system=lean_system, context=_ctx_modelo
        , sin_historial=True)
        # Si DemoLLMClient fue usado (race condition con reconfigure()),
        # la respuesta no contiene código Lean — abortar el pipeline aquí.
        from nucleo.llm.client import DemoLLMClient as _DemoClientPipe
        if (
            isinstance(self._llm._get_client(), _DemoClientPipe)
            or "Modo demo activo" in lean_gen.content
        ):
            return self._demo_educational_response(input_text)
        lean_code = self._extract_lean_code(lean_gen.content)
        if not lean_code:
            lean_code = lean_gen.content.strip()

        # ── ¿El código DEMUESTRA algo, o Lean acepta un archivo vacío? ────
        def _prueba_algo(code: str) -> bool:
            """Un archivo sin proposiciones no puede estar «verificado».

            Lean procesa sin errores un archivo que solo tiene `import` y
            `#check`, y devuelve SUCCESS. El pipeline lo tomaba por bueno y
            estampaba la insignia. Medido en el banco de fidelidad, sobre
            «demuestra que la unión de dos abiertos es abierta»:

                import Mathlib
                #check @GrothendieckGroup
                #check @CategoryTheory.Limits.HasZeroMorphisms
                #check @Module.Projective
                #check @FredholmOperator

            Cero teoremas, cero relación con la pregunta, y respuesta con sello
            de verificada. `#check` consulta un tipo; no demuestra nada.

            Se exige una declaracion con CUERPO: `theorem`/`lemma`/`example`
            seguidos, mas adelante, de `:=`. Un `theorem ... := by sorry` sí
            cuenta aqui — que quede un `sorry` lo detecta el estado `parcial`,
            que es harina de otro costal.
            """
            import re
            # Fuera comentarios: un `-- theorem ...` o un docstring que hable
            # de teoremas no es un teorema. Y fuera la exigencia de inicio de
            # linea, que fallaba sobre codigo real por razones tontas
            # —indentacion, `namespace`, una declaracion partida—.
            limpio = re.sub(r"/-[\s\S]*?-/", " ", code)
            limpio = re.sub(r"--[^\n]*", " ", limpio)
            return bool(re.search(r"\b(theorem|lemma|example)\b[\s\S]*?:=",
                                  limpio))


        # ── ¿Lean va a verificar la NEGACIÓN de lo preguntado? ────────────
        def _es_refutacion(code: str) -> bool:
            """El formalizador marca los enunciados falsos con un comentario.

            Es un canal explicito para algo que el modelo ya hacia por su
            cuenta —escribir en un comentario que el enunciado propuesto era
            falso— y que el pipeline no leia: veia SUCCESS y estampaba la
            insignia de verificado sobre una respuesta a otra pregunta.

            SE ACEPTAN LAS DOS GRAFIAS. El prompt pide ahora `REFUTATION` en
            ingles —lo que va al elaborador va en ingles— pero el marcador
            castellano tiene que seguir valiendo: hay codigo grabado con el, y
            un detector que dejara de reconocerlo devolveria en silencio el
            fallo que este canal existe para evitar.
            """
            import re
            return bool(re.search(r"REFUTATION\s*:|REFUTACI[OÓ]N\s*:",
                                  code, re.I))

        # ── Detección de formalización trivial → regenerar ─────────────────
        def _is_trivial_lean(code: str) -> bool:
            """
            Detecta la tautologia real: la conclusion se prueba DEVOLVIENDO una
            hipotesis.

            LA VERSION ANTERIOR SE DISPARABA CASI SIEMPRE. Uno de sus patrones
            casaba con la forma `:= by` al final de linea —
            el idioma normal de Lean para una prueba tactica multilinea. Medido:
            `theorem add_127_458 : 127 + 458 = 585 := by norm_num` salia
            marcado como trivial, y no tiene ni una sola hipotesis.

            Ahora se exige lo que la palabra significa: que exista una hipotesis
            con nombre y que el CUERPO de la prueba sea exactamente ese nombre
            (o `h.symm`, o `by exact h`). Una prueba por tacticas nunca lo es.
            """
            import re

            cuerpo = code
            # nombres de hipotesis: los binders `(h : ...)` y `{h : ...}`
            hipotesis = set(re.findall(r"[({]\s*(\w+)\s*:", cuerpo))
            if not hipotesis:
                return False          # sin hipotesis no puede haber tautologia

            # el termino de prueba: lo que va tras el ULTIMO `:=`
            trozo = cuerpo.rsplit(":=", 1)
            if len(trozo) != 2:
                return False
            prueba = trozo[1].strip()

            # una prueba por tacticas no es una tautologia por devolver h
            if prueba.startswith("by"):
                cuerpo_tactico = prueba[2:].strip()
                m = re.fullmatch(r"exact\s+(\w+)(?:\.symm)?", cuerpo_tactico)
                return bool(m and m.group(1) in hipotesis)

            m = re.fullmatch(r"(\w+)(?:\.symm)?", prueba)
            return bool(m and m.group(1) in hipotesis)

        if _is_trivial_lean(lean_code):
            # Regenerar diciendo QUE esta mal, no QUE MATEMATICAS usar.
            #
            # El reintento llevaba cableado un dominio concreto —«usa la
            # geometria euclidiana o espacios con producto interior, con
            # inner_mul_le_norm_sq o norm_add_sq_real»—, escrito para un caso
            # de Pitagoras y aplicado a TODA consulta que disparase el
            # detector. Con el falso positivo de arriba, eso significaba que
            # «¿cuanto es 127 + 458?» se formalizaba como un teorema sobre
            # vectores ortogonales: Lean lo verificaba, la insignia decia
            # VERIFICADO, y el teorema no era el que nadie habia preguntado.
            #
            # Un reintento no debe elegir la matematica. Debe decir cual es el
            # defecto y devolver el problema al enunciado original.
            retry_prompt = (
                f"{formalize_prompt}\n\n"
                "WARNING: your previous answer was a TAUTOLOGY — it took the "
                "claim as a hypothesis and returned it as the proof, so it "
                "proves nothing.\n"
                "Formalize the ORIGINAL statement as it stands: the theorem must "
                "say what the question asks, with no hypothesis that already "
                "contains the conclusion. Do not change the subject nor move it "
                "to another branch of mathematics. If you do not know the proof, "
                "write the correct statement and close with `sorry`."
            )
            lean_gen2 = await self._llm.generate(
                retry_prompt, system=lean_system, context=_ctx_modelo
            , sin_historial=True)
            lean_code2 = self._extract_lean_code(lean_gen2.content) or lean_gen2.content.strip()
            if not _is_trivial_lean(lean_code2):
                lean_code = lean_code2

        # ── Paso 2: Lean verifier ─────────────────────────────────────────
        # OFRECER UN NOMBRE Y PODER IMPORTARLO SON EL MISMO ACTO.
        #
        # Esto estaba partido en dos capacidades que el decisor gobernaba por
        # separado, y la particion era el fallo:
        #
        #   nombres_de_mathlib_en_el_prompt  ENCENDIDA  22,8 % contra 1,45 %
        #   eleccion_de_imports              APAGADA    18 de 20 contra 18  (quitada)
        #
        # La segunda se apago por no batir a su nulo, y esa decision es
        # correcta DENTRO DE SU BANCO. Lo que nadie midio es la INTERACCION:
        # la primera mete en el prompt nombres que solo la segunda sabe
        # importar. Con la primera encendida y la segunda apagada, el sistema
        # le da al modelo un nombre que el fichero que compila no puede
        # resolver — y el fallo se lee como error del modelo o del alumno.
        #
        # Lo destapo una consulta real del chat: «demuestra que todo espacio
        # vectorial tiene una base». El grafo ofrecio `Module.Basis`, que es
        # el nombre correcto, y Lean contesto `invalid binder annotation,
        # type is not a class instance ?m.2` — porque con la cabecera
        # generica ni siquiera `Module` esta en el ambito. Comprobado: esas
        # seis lineas mas `[Module K V] : True := trivial` reproducen el
        # error palabra por palabra.
        #
        # Medido sobre ProofNet (`scripts/nombre_sin_import.py`): de las 284
        # consultas que reciben algun nombre, 282 —el 99,3 %— reciben alguno
        # cuyo modulo no se alcanza desde la cabecera. Con esto, 0.
        #
        # Asi que el modulo de un nombre OFRECIDO no es una optimizacion
        # opcional: es la precondicion de la capacidad que si esta encendida,
        # y va siempre. Proponer modulos ADEMAS de esos, por vecindad en el
        # grafo, se midio —18 de 20 enunciados elaboran, los mismos que con un
        # conjunto fijo de tres modulos— y se quito.
        mods: list = []
        try:
            mods = self._modulos_de_los_nombres(context)
            if mods:
                self._lean.sugerir_imports(mods)
        except Exception:
            logger.debug("no se pudieron sugerir imports", exc_info=True)

        # LA FRONTERA: aqui el codigo del LLM esta terminado y Lean aun no lo
        # ha visto. Todo lo de abajo —imports, reparaciones, cascada,
        # premisas— es del sistema y se puede volver a ejecutar sin pagar.
        #
        # Grabar aqui convierte cualquier medicion posterior en gratuita: el
        # modelo formaliza una vez y el resto se reprueba cuantas veces haga
        # falta con `scripts/replay.py`. Apagado por defecto; se enciende con
        # METAMAT_GRABAR=1.
        try:
            from nucleo.grabacion import grabar
            grabar(consulta=input_text, codigo=lean_code, area=_area,
                   skills=(context or {}).get("relevant_skills", ()),
                   extra={"original": _escrito[:1000],
                          "traductor": getattr(self, "_traductor", "")},
                   # el que formalizó de verdad, no el de la configuración
                   modelo=getattr(getattr(self._llm, "config", None), "model", "")
                   or getattr(self.config.llm, "model", ""))
        except Exception:
            logger.debug("grabacion no disponible", exc_info=True)

        # ── Paso 2a: cualificar los nombres ANTES de gastar un compilado ────
        #
        # El modelo escribía `Basis.exists_basis`, que no resuelve —en Mathlib
        # actual es `Module.Basis.exists_basis`— y el sistema lo descubría
        # GASTANDO un compilado de Lean y, después, una ronda de revisión con
        # el modelo. Tres veces seguidas sobre la misma consulta.
        #
        # El repositorio sabía la respuesta todo el rato: 217 419 nombres en un
        # `set`. Comprobarlo cuesta microsegundos.
        #
        # SÓLO SE TOCA LO QUE NO ADMITE OTRA LECTURA. Medido sobre las 241
        # pruebas reales de `data/lean_examples.json`: 0 modificadas. Un
        # reparador que rompe código bueno sería peor que no tenerlo.
        _cambios_nombres, _desconocidos = [], []
        # QUE SE REPARO, EN UNA FRASE, PARA EL PANEL DEL ALUMNO. Se inicializa
        # aqui y no dentro del `if` porque el panel se monta seiscientas lineas
        # mas abajo y una variable que solo existe en una rama es una variable
        # que el panel a veces no tiene: el hueco saldria como fallo del
        # modulo en vez de como «no hizo falta reparar nada».
        _reparacion_hecha = ""
        try:
            from nucleo.lean import nombres as _nom_lean
            _rep, _cambios_nombres = _nom_lean.reparar_codigo(lean_code)
            if _cambios_nombres:
                logger.info(
                    "Lean: nombres cualificados antes de compilar: %s",
                    ", ".join("%s -> %s" % (a, b) for a, b in _cambios_nombres))
                lean_code = _rep
            # LA NOTACION DE PUNTO NO ES UN NOMBRE INVENTADO, Y SE LE ESTABA
            # ENSEÑANDO AL ALUMNO COMO SI LO FUERA.
            #
            # En Lean, si `hf : Continuous f`, escribir `hf.continuous`
            # resuelve a `Continuous.continuous hf`. El nombre `hf.continuous`
            # no esta en el indice de Mathlib y no tiene por que estarlo: es
            # idiomatico. Pero `revisar_codigo` lo marcaba como desconocido, no
            # le encontraba sugerencia, y de ahi salia al panel como
            # «identificador que no aparece en el indice».
            #
            # MEDIDO sobre las 66 formalizaciones grabadas
            # (`scripts/techo_de_la_restriccion.py`): 33 de los nombres
            # marcados son notacion de punto y 26 son invenciones de verdad.
            # Mas falsos positivos que verdaderos — y el falso positivo aqui
            # es caro, porque le dice al alumno que algo correcto esta mal.
            #
            # La distincion la sabe el propio indice: si lo que va antes del
            # primer punto NO es un espacio de nombres conocido, es una
            # variable local.
            def _es_punto_local(nom: str) -> bool:
                if "." not in (nom or ""):
                    return False
                try:
                    return not _nom_lean.existe_namespace(nom.split(".")[0])
                except Exception:                              # noqa: BLE001
                    return False

            _desconocidos = [f for f in _nom_lean.revisar_codigo(lean_code)
                             if not f["sugerencia"]
                             and not _es_punto_local(f.get("nombre", ""))]
            if _desconocidos:
                logger.warning(
                    "Lean: nombres que NO estan en Mathlib y no se pueden "
                    "cualificar solos: %s",
                    ", ".join(f["nombre"] for f in _desconocidos[:6]))
        except Exception as e:                                  # noqa: BLE001
            logger.debug(f"reparacion de nombres no disponible: {e}")

        result = await self._lean.check_code(lean_code)

        # ── Paso 2b: reparacion de imports y reintento ────────────────────
        # El fallo mas comun de un LLM escribiendo Lean es usar un lema que
        # existe pero cuyo modulo no importa. En vez de mantener parches por
        # area, se busca la declaracion en las fuentes de Mathlib (~2 s) y se
        # reintenta. Solo se acepta el reintento si mejora: no se sustituye un
        # resultado por otro peor.
        #
        # HASTA TRES RONDAS: un nombre resuelto deja a Lean seguir leyendo, y
        # lo siguiente puede ser otro nombre real de OTRO modulo. Y los nombres
        # que se intentaron se apuntan: si Lean sigue sin resolverlos, el error
        # deja de ser «mecanico» y va a revision (paso 2c).
        _nombres_intentados: set = set()
        #: QUÉ ACTUÓ DE VERDAD EN ESTA CONSULTA (15-11-2026). El decisor dice
        #: qué está ENCENDIDO; esto dice qué HIZO algo. El panel listaba la
        #: cascada y el orden de sus tácticas como «corrieron» en una prueba
        #: sin un solo `sorry`, donde la cascada no llega a empezar.
        _actuaron: dict = {"reparacion": [], "entero_probado": False,
                           "cascada": False}
        lean_code, result, _reparacion_hecha = await self._reparar_imports(
            lean_code, result, _nombres_intentados,
            registro=_actuaron["reparacion"])

        # ── Paso 2b': Mathlib entero, antes de gastar en la revisión ───────
        # La cabecera recortada no trae todo: una instancia (`UniformSpace ℝ`)
        # o una notación (`∫`) que falta da un error que no nombra nada, así
        # que ni la reparación de imports ni el modelo pueden arreglarlo, y la
        # revisión gastaba llamadas en balde. Si con `import Mathlib` entero el
        # código compila sin errores (SUCCESS o SORRY), se queda eso, y la
        # consulta sigue —cascada incluida— con Mathlib entero. Medido el
        # 07-11-2026 sobre los 40 ERROR de la campaña del 29-10: compilan sin
        # errores 20 con el reintento y 3 sin él; 5 pasan a prueba completa
        # (ver `client.con_mathlib_entero`). Lo gobierna el decisor
        # (`mathlib_entero_ante_error`).
        _mathlib_entero = False
        _con_entero = "mathlib_entero_ante_error" in _corre
        if _con_entero and result.status == LeanResultStatus.ERROR:
            _actuaron["entero_probado"] = True
            lean_code, result, _mathlib_entero = await self._mathlib_entero_si_compila(
                lean_code, result)

        # ── Paso 2c: revision con el veredicto de Lean como realimentacion ──
        # Triaje por severidad. repair_imports solo arregla errores MECANICOS
        # (modulo que falta). Si el error es SEMANTICO —type mismatch, tactic
        # failed, unsolved goals— hay que reformular la prueba, y para eso el
        # generador necesita ver lo que Lean dijo.
        #
        # Antes ese diagnostico se calculaba y solo se imprimia para el usuario;
        # el intento moria ahi. Ahora vuelve al LLM, acotado a 2 rondas y
        # aceptando la revision solo si mejora.
        _rondas_revision = 0
        if result.status == LeanResultStatus.ERROR:
            _es_mecanico = self._es_error_mecanico(result)
            # LO QUE LA REPARACION YA INTENTO NO ES MECANICO. «Mecanico»
            # significa «repair_imports lo arregla solo»; si ya lo intento y
            # Lean sigue sin el nombre, saltarse la revision dejaba la consulta
            # en un callejon: el alumno recibia «lo que falta es ese import»
            # de un import que el sistema ya habia puesto (Lagrange,
            # 18-10-2026).
            _sin_resolver = self._nombres_desconocidos(result) & _nombres_intentados
            if _es_mecanico and _sin_resolver:
                logger.info("Lean: la reparacion de imports ya intento %s y "
                            "Lean sigue sin resolverlo; va a revision",
                            ", ".join(sorted(_sin_resolver)))
                _es_mecanico = False
            if not _es_mecanico:
                _antes_de_revisar = lean_code
                lean_code, result, _rondas_revision = await self._revisar_con_lean(
                    lean_code, result, formalize_prompt, lean_system, _ctx_modelo
                )
                # lo que la revisión escribió puede necesitar, a su vez, algo
                # que la cabecera recortada no trae
                if (_con_entero and result.status == LeanResultStatus.ERROR
                        and lean_code != _antes_de_revisar):
                    _actuaron["entero_probado"] = True
                    lean_code, result, _mathlib_entero = await self._mathlib_entero_si_compila(
                        lean_code, result)

        # ── Paso 3: la cascada sobre los sorry, ANTES del veredicto ─────────
        # domain_tactic: táctica por defecto del ColimitAgent del área
        # detectada, colocada primera en la cascada (paper §3.5).
        #
        # Si la cascada cierra todos, la prueba compuesta se compila otra vez
        # ENTERA en modo estricto (I2) y, si pasa, ES el resultado: el
        # veredicto de abajo la clasifica como a cualquier prueba —vacua,
        # refutación o verificada—. Hasta el 07-11-2026 se quedaba en
        # «parcial», con un mensaje que decía que la prueba entera no se había
        # verificado, cuando la sesión sí la había verificado.
        _compuesta = None
        _por_la_cascada = False
        _sorry_msg, _conf_sorry, _val_sorry = "", 0.3, -0.3
        if result.status == LeanResultStatus.SORRY:
            _actuaron["cascada"] = True
            from nucleo.lean.client import con_mathlib_entero as _entero_ctx
            with _entero_ctx(_mathlib_entero):
                _sorry_msg, _conf_sorry, _val_sorry, _compuesta = await self._try_solve_sorries(
                    lean_code, result, domain_tactic=_tactica_aprendida,
                    area_premisas=_area,
                    por_estado="cascada_por_estado" in _corre,
                )
                _r_comp = (await self._lean.check_code(_compuesta)
                           if _compuesta else None)
            if _r_comp is not None and _r_comp.is_success:
                lean_code = _r_comp.codigo_verificado or _compuesta
                result, _por_la_cascada = _r_comp, True
            elif _compuesta:
                _compuesta = None
                _sorry_msg = ("La cascada cerró cada `sorry`, pero la prueba "
                              "completa no pasó la verificación.")

        if result.status == LeanResultStatus.NOT_AVAILABLE:
            # lake no instalado (despliegue en la nube) — no es un error de lógica
            verification_status = "sin_entorno"
            verification_note   = (
                "Lean 4 no está disponible en este servidor. "
                "El código fue generado por el NLE pero no ejecutado. "
                "Para verificarlo localmente: `lake init my_project && lake update`, "
                "luego pega el código en un archivo `.lean` del proyecto."
            )
            confidence    = 0.75
            success_value = 0.5

        elif result.is_success and enunciado_vacuo(lean_code):
            # LEAN VERIFICO UN ENUNCIADO QUE NO DICE NADA.
            #
            # `theorem t : True := trivial` compila con exit 0 y sin una sola
            # linea de salida. `_prueba_algo` lo daba por bueno —tiene
            # `theorem` y tiene cuerpo— y la respuesta salia con el sello de
            # «prueba verificada formalmente». Con hipotesis es peor: `theorem
            # t (h : 2+2=5) : True` parece que habla del problema.
            #
            # Va ANTES de `sin_teorema` porque aqui SI hay teorema: lo que no
            # hay es contenido.
            verification_status = "vacuo"
            verification_note = (
                "El teorema compila, pero su conclusión es `True`: no afirma "
                "nada sobre la pregunta. Lean no puede rechazarlo —es "
                "verdadero— y por eso el sello de verificado sería engañoso."
            )
            confidence    = 0.25
            success_value = 0.0

        elif result.is_success and not _prueba_algo(lean_code):
            # LEAN ACEPTO UN ARCHIVO QUE NO DEMUESTRA NADA.
            #
            # No es un exito: es una formalizacion fallida que Lean no puede
            # rechazar, porque un archivo de `#check` es sintacticamente
            # correcto. La unica lectura honesta es que no hay prueba.
            verification_status = "sin_teorema"
            verification_note = (
                # se pidió una definición y al modelo se le pide que no pruebe nada: lo
                # que Lean comprueba es que el concepto existe y de qué tipo es
                "Lean aceptó el código: lo que nombra existe en Mathlib, con el tipo "
                "que se ve. No hay ningún teorema porque no se pidió demostrar nada."
                if _is_definitional else
                "El código generado no contiene ningún teorema: Lean lo aceptó "
                "porque es sintácticamente válido, pero no demuestra nada."
            )
            confidence    = 0.30
            success_value = 0.0

        elif result.is_success and _es_refutacion(lean_code):
            # LEAN VERIFICO, PERO LA NEGACION DE LO QUE SE PREGUNTO.
            #
            # Sin esta rama, pedir «demuestra que la raiz de 4 es irracional»
            # —que es falso— devolvia una respuesta con sello de VERIFICADA. El
            # modelo hacia lo correcto: detectaba la falsedad, formalizaba la
            # negacion y lo decia en un comentario del codigo. Era el pipeline
            # el que no miraba: veia SUCCESS y estampaba la insignia.
            #
            # La respuesta esta igual de respaldada que cualquier otra —Lean la
            # verifico— pero responde OTRA COSA, y eso tiene que ir delante.
            verification_status = "refutado"
            verification_note = (
                "Lean 4 verificó la NEGACIÓN del enunciado: lo que se preguntó "
                "es falso."
            )
            confidence    = 0.95
            success_value = 1.0

        elif result.is_success:
            verification_status = "verificado"
            verification_note = (
                "La prueba fue verificada formalmente por Lean 4 sin errores."
                if not _por_la_cascada else
                "El modelo dejó pasos en `sorry`; la cascada de tácticas los "
                "cerró y Lean 4 verificó la prueba completa sin errores."
            )
            confidence    = 0.95
            success_value = 1.0

        elif result.status == LeanResultStatus.SORRY:
            # la cascada ya corrió arriba (paso 3) y no los cerró todos
            verification_status = "parcial"
            verification_note = (
                f"Lean 4 aceptó la estructura de la prueba. {_sorry_msg}"
            )
            confidence, success_value = _conf_sorry, _val_sorry

        elif result.status == LeanResultStatus.TIMEOUT:
            verification_status = "timeout"
            verification_note = (
                "Lean 4 tardó demasiado verificando con Mathlib. "
                "El código fue generado correctamente pero no se pudo verificar en el tiempo límite. "
                "Esto es normal en la primera ejecución del día mientras Lean carga Mathlib (~500 MB de .olean). "
                "Intenta de nuevo — la segunda verificación será mucho más rápida."
            )
            confidence    = 0.65
            success_value = 0.0

        else:
            error_info = self._analyze_lean_errors(result)
            first_err  = result.get_first_error() or "error desconocido"
            err_type   = error_info.get("type", "unknown")
            hint = self._lean_hint(first_err)
            verification_status = "no_verificado"
            _tras = (
                " El sistema reintentó %d %s realimentando el error de Lean al "
                "generador, y el resultado sigue sin verificarse."
                % (_rondas_revision,
                   "vez" if _rondas_revision == 1 else "veces")
                if _rondas_revision else ""
            )
            _clase = self._TIPO_DE_ERROR.get(err_type, "")
            # LO QUE RECHAZA EL VERIFICADOR NO LO RECHAZÓ LEAN (02-11-2026): sin
            # teorema o con un `axiom` propio, Lean ni llegó a correr.
            from nucleo.lean.client import RECHAZOS_DEL_VERIFICADOR as _RV
            if any(first_err.startswith(p) for p in _RV):
                _cabeza = "El verificador rechazó la prueba: %s" % first_err
            else:
                _cabeza = ("Lean 4 rechazó la prueba por %s: %s." % (_clase, first_err)
                           if _clase else "Lean 4 rechazó la prueba: %s." % first_err)
            verification_note = (
                f"{_cabeza} Diagnóstico: {hint}.{_tras}"
            )
            confidence    = 0.6
            success_value = 0.2

        if _mathlib_entero:
            # que el alumno sepa con qué se compiló lo que ve
            verification_note += (
                " Se compiló con `import Mathlib` entero: la cabecera recortada "
                "que el sistema usa para ir más rápido no traía algo que el "
                "código necesita.")

        # Cerrar el ciclo con el sistema multi-agente: sin esto, report_lean_result
        # existia pero nunca se llamaba, la memoria procedimental por categoria
        # se quedaba vacia para siempre y query_best_tactic() (arriba) jamas
        # tenia nada que devolver. "sin_entorno" se omite: no es un intento real.
        if self._multi_agent_orchestrator is not None and verification_status != "sin_entorno":
            _lean_outcome = {
                "verificado": "success",
                "parcial": "partial",
            }.get(verification_status, "failed")
            self.report_lean_result(input_text, _domain_tactic, _lean_outcome, success_value)

        # ── SE ENSEÑA EL CODIGO QUE LEAN VIO, NO EL QUE SE LE PASO ──────────
        #
        # `check_code` normaliza antes de compilar y —entre otras cosas— BORRA
        # `import Mathlib` y lo sustituye por una cabecera estrecha, que
        # compila en ~11 s frente a ~24 s (data/coste_de_mathlib.json;
        # aqui decia 742 s y «siempre expira», cifra sin procedencia que la
        # medicion de 2026-09-21 desmiente). Medido: se le pasa
        #
        #     import Mathlib
        #     theorem t : 1 = 1 := rfl
        #
        # y Lean ve seis imports distintos, un `open Real` y el teorema.
        #
        # Se enseñaba el ORIGINAL junto al veredicto, así que se podía leer
        # `import Mathlib` al lado de un error diciendo que un lema no existe
        # —cuando con ese import sí existe—. En un sistema cuya tesis es que
        # Lean respalda este código, enseñar un código que Lean no ha visto
        # rompe la tesis justo donde se puede comprobar.
        _codigo_mostrado = (getattr(result, "codigo_verificado", "") or "").strip()
        if not _codigo_mostrado:
            _codigo_mostrado = lean_code
        lean_code = _codigo_mostrado

        # ── Paso 4: LLM traduce — el LLM es solo la boca, Lean es el cerebro ─
        _sin_entorno = verification_status == "sin_entorno"
        # Cuando lake no está disponible, el LLM NO debe ver el error de infraestructura.
        # Le pasamos un estado neutro para que se centre en el contenido matemático.
        _vn_for_llm = (
            "Código generado por el NLE, pendiente de ejecución local."
            if _sin_entorno else verification_note
        )
        if _is_definitional:
            translate_prompt = (
                self._REGLAS_TRADUCTOR
                +                 "Eres un matemático experto. Tu trabajo es explicar la definición "
                "matemática que Lean 4 acaba de formalizar.\n\n"
                "IMPORTANTE: El código Lean de abajo es la fuente de verdad. "
                "Tu explicación debe ser CONSISTENTE con los tipos que aparecen en él. "
                "Si el código dice `eval : B^A × A → B`, tu explicación debe usar exactamente eso.\n\n"
                # la pregunta que se le enseña al alumno es LA SUYA, no la traducción
                + f"Pregunta original:\n> {self._consulta_original}\n\n"
                f"Código Lean 4 (formalización de la definición):\n```lean\n{lean_code}\n```\n\n"
                f"Estado: {_vn_for_llm}\n\n"
                "Estructura tu respuesta así:\n\n"
                "## Definición formal\n"
                "[Enuncia la definición con notación matemática $...$ exactamente "
                "como aparece en el código Lean — mismos tipos, mismas firmas.]\n\n"
                "## Intuición\n"
                "[Explica qué *significa* esta definición en palabras simples. "
                "Un ejemplo concreto siempre ayuda.]\n\n"
                "## Propiedades clave\n"
                "[Las 2-3 propiedades más importantes, ancladas en el código Lean.]\n\n"
                "## En Lean / Mathlib\n"
                f"[Cómo se llama en Mathlib y cómo usarlo.]\n\n"
                + (f"## Nota de verificación\n[{verification_note}]\n\n"
                   if verification_status not in ("verificado", "sin_entorno") else "")
            )
        else:
            translate_prompt = (
                self._REGLAS_TRADUCTOR
                +                 "Eres un traductor matemático experto. Tu trabajo es explicar el siguiente "
                "código Lean 4 en lenguaje natural claro, preciso y amable.\n\n"
                "IMPORTANTE: Si el código Lean toma la afirmación principal como hipótesis "
                "y la concluye trivialmente, indícalo y explica el teorema REAL.\n\n"
                + f"Pregunta original del usuario:\n> {self._consulta_original}\n\n"
                f"Código Lean 4 generado:\n```lean\n{lean_code}\n```\n\n"
                f"Estado: {_vn_for_llm}\n\n"
                # LA MATEMATICA VA PRIMERA. LAS TACTICAS, AL FINAL Y CORTAS.
                #
                # El orden anterior era «qué dice · cómo lo demuestra Lean ·
                # por qué es correcto», y sobre «todo espacio vectorial tiene
                # una base» produjo media respuesta explicando `obtain` y
                # `exact` —o sea, la fontanería— mientras la demostración de
                # verdad (Zorn, cadenas, elemento maximal) caía TERCERA y
                # disfrazada de sección de intuición.
                #
                # Quien pregunta quiere la demostración, no el informe de lo
                # que hizo el verificador. Eso último interesa después, y en
                # tres líneas.
                "Escribe tu explicación con estas secciones, EN ESTE ORDEN:\n\n"
                + ("## El enunciado\n"
                   "[ES LO QUE TE PIDEN: el enunciado completo, con todas sus "
                   "hipótesis, en notación matemática $...$, y después dicho en una "
                   "frase.]\n\n" if _pide.clase == ENUNCIAR else "")
                + "## La demostración\n"
                "[EL ARGUMENTO MATEMÁTICO, paso a paso, como se lo explicarías "
                "a alguien en una pizarra. Es la sección principal y la más "
                "larga.\n"
                " SI EL CÓDIGO LEAN DELEGA EN UN LEMA DE MATHLIB, la "
                "demostración que hay que dar es LA DEL LEMA —el contenido "
                "matemático real—, no la de las dos tácticas que lo invocan. "
                "Di de qué lema se trata y demuestra lo que ese lema afirma.\n"
                " Si el código deja `sorry`, di exactamente qué paso falta.]\n\n"
                "## Qué queda demostrado, exactamente\n"
                "[El enunciado preciso, señalando sobre qué cuantifica cada "
                "`∃` y `∀`, y en qué se diferencia de lo que se preguntó si se "
                "diferencia en algo.]\n\n"
                "## Cómo lo comprueba Lean\n"
                "[DOS O TRES LÍNEAS, no más. Qué lema se invoca y qué hace la "
                "táctica. Es un apéndice: no repitas aquí la matemática.]"
                + (f"\n\n## Nota sobre la verificación\n[{verification_note}]"
                   if verification_status not in ("verificado", "sin_entorno") else "")
            )
        # Re-verificar que el cliente sigue siendo real antes de la traducción
        # (guard contra race condition con reconfigure() de otra sesión Streamlit)
        if isinstance(self._llm._get_client(), _DemoClientPipe):
            _translation_text = verification_note
        else:
            # EL PROMPT DEL ALUMNO, NO EL DE LEAN. Este paso es el opuesto
            # al de formalizar: aqui manda el idioma del usuario. Usaba el
            # mismo `lean_system`, que ahora esta en ingles y dice «output
            # Lean code only» — justo lo contrario de lo que toca aqui.
            translation = await self._llm.generate(
                translate_prompt, system=LLMClient.EXPLICACION_SYSTEM_PROMPT,
                context=_ctx_modelo, sin_historial=True)
            _translation_text = (
                translation.content
                if "Modo demo activo" not in translation.content
                else verification_note
            )

        # ── Ensamblaje final ───────────────────────────────────────────────
        # Badge diferenciado: definición vs prueba vs sin entorno
        if _sin_entorno:
            status_badge = f"**Lean 4 ☁ — código generado** · área: `{_area}`"
        elif verification_status == "timeout":
            status_badge = f"**Lean 4 ⏱ — timeout en primera carga de Mathlib** · área: `{_area}`"
        elif _is_definitional:
            status_badge = {
                "verificado":    f"**Lean 4 ✓ — definición verificada formalmente** · área: `{_area}`",
                "parcial":       f"**Lean 4 ~ — definición formalizada (parcial)** · área: `{_area}`",
                "no_verificado": f"**Lean 4 ↯ — definición pendiente de ajuste Mathlib** · área: `{_area}`",
                "refutado":      f"**Lean 4 ✓ — se verificó la NEGACIÓN del enunciado** · área: `{_area}`",
                "sin_teorema":   f"**Lean 4 ✓ — el concepto existe en Mathlib; no hay nada demostrado** · área: `{_area}`",
                "vacuo":         f"**Lean 4 ⊘ — el enunciado no dice nada (`True`)** · área: `{_area}`",
            }.get(verification_status,
                  f"**Lean 4 — {verification_status}** · área: `{_area}`")
        else:
            status_badge = {
                "verificado":    f"**Lean 4 ✓ — prueba verificada formalmente** · área: `{_area}`",
                "parcial":       f"**Lean 4 ~ — estructura verificada (sorry parcial)** · área: `{_area}`",
                "no_verificado": f"**Lean 4 ↯ — formalización pendiente de ajuste** · área: `{_area}`",
                "refutado":      f"**Lean 4 ✓ — se verificó la NEGACIÓN del enunciado** · área: `{_area}`",
                "sin_teorema":   f"**Lean 4 ⊘ — el código no contiene ningún teorema** · área: `{_area}`",
                "vacuo":         f"**Lean 4 ⊘ — el enunciado no dice nada (`True`)** · área: `{_area}`",
            }.get(verification_status,
                  f"**Lean 4 — {verification_status}** · área: `{_area}`")

        # POR QUE `.get` Y NO INDEXACION DIRECTA.
        #
        # Estos dos diccionarios indexaban con `[...]`, asi que cada estado
        # nuevo reventaba la respuesta entera con un KeyError. Paso justo con
        # `refutado` y `sin_teorema`: los dos arreglos de fidelidad tumbaban
        # las mismas consultas que venian a arreglar, y la excepcion se
        # tragaba mas arriba dejando una respuesta sin `lean_result` — es
        # decir, sin ninguna senal de que Lean hubiera corrido.
        #
        # Lo encontro el banco de fidelidad, no los tests: 766 tests en verde
        # y las tres consultas de refutacion caidas.

        # ── Compuerta: el veredicto de Lean gobierna la FORMA de la respuesta
        #
        # Hasta ahora las cinco ramas —verificado, parcial, no_verificado,
        # timeout, sin_entorno— producian exactamente la misma estructura:
        # prosa del LLM, badge, codigo. Solo cambiaba una etiqueta. Una prueba
        # que Lean RECHAZO se entregaba con el mismo aspecto que una verificada,
        # y el diagnostico de Lean (verification_note, con el error literal y la
        # pista) no se mostraba en ninguna parte: se usaba para el prompt de
        # traduccion y se tiraba.
        #
        # Para un sistema cuya tesis es "la verdad matematica la produce Lean",
        # que su veredicto no cambie nada visible es una contradiccion interna.
        # Ahora, cuando Lean no verifica, el aviso va DELANTE de la prosa y el
        # motivo se muestra.
        _verificado = verification_status == "verificado"

        if _verificado:
            content = (
                f"{_translation_text}\n\n"
                f"---\n\n"
                f"{status_badge}\n\n"
                f"```lean\n{lean_code}\n```"
            )
        else:
            _titulo = {
                "vacuo": "⊘ **El enunciado no dice nada.** Su conclusión es "
                         "`True`: Lean lo acepta porque es verdadero, pero no "
                         "afirma nada sobre lo que preguntaste. Un sello de "
                         "verificado aquí sería engañoso.",
                "sin_teorema": "ℹ️ **Pediste una definición, y una definición no se "
                               "demuestra.**" if _is_definitional else
                               "❌ **No hay prueba.** El código generado no "
                               "contiene ningún teorema — Lean lo aceptó por "
                               "ser sintácticamente válido, pero no demuestra "
                               "nada. Lo que sigue no tiene respaldo formal.",
                "refutado": "🔍 **El enunciado que preguntaste es FALSO.** "
                            "Lean 4 verificó formalmente su negación — lo que "
                            "sigue explica el enunciado verdadero, no el que "
                            "pediste.",
                "parcial": "⚠️ **Verificación parcial** — Lean aceptó la estructura, "
                           "pero la prueba entera no está verificada.",
                "no_verificado": "❌ **Lean 4 NO verificó esta prueba.** "
                                 "Lo que sigue es la explicación del modelo, "
                                 "sin respaldo formal.",
                "timeout": "⏱️ **Sin verificar** — Lean no terminó a tiempo. "
                           "La explicación no tiene respaldo formal todavía.",
                "sin_entorno": "☁️ **Sin verificar** — no hay Lean en este "
                               "servidor. El código está generado pero no ejecutado.",
            }.get(verification_status,
                  "⚠️ **Sin verificación formal.**")

            content = (
                f"{_titulo}\n\n"
                f"> {verification_note}\n\n"
                f"---\n\n"
                f"{_translation_text}\n\n"
                f"---\n\n"
                f"{status_badge}\n\n"
                f"```lean\n{lean_code}\n```"
            )

        self._record_lean_experience("lean-tactics", success_value)

        # El aviso de sintaxis va DELANTE de todo, incluso de un «verificado».
        # Es el único sitio donde tiene sentido: si el enunciado que Lean
        # verificó no era el que el alumno escribió, saberlo después de leer
        # la prueba no sirve de nada.
        if _revision is not None and _revision.aviso:
            content = f"{_revision.aviso}\n\n---\n\n{content}"

        # ── ¿Qué lectura tomó, si la pregunta admitía varias? ────────────────
        #
        # «Demuestra el teorema de punto fijo» tiene al menos cuatro lecturas
        # sin relación en Mathlib —Banach (31 nombres), Knaster-Tarski,
        # puntos fijos de acciones (41), punto fijo general (13)— y el sistema
        # elegía Banach EN SILENCIO. Quien pregunta recibe la respuesta a otra
        # cosa y no tiene forma de saber por qué.
        #
        # El formalizador lo declara en un comentario `-- READING:` y aquí se
        # saca a la primera línea de la respuesta. Enterrado en el código no
        # sirve: nadie lee los comentarios de un bloque que además falló.
        _lectura = ""
        try:
            _m_lect = re.search(r"^\s*--\s*READING\s*:\s*(.+)$",
                                lean_code or "", re.M | re.I)
            if _m_lect:
                _lectura = _m_lect.group(1).strip()
        except Exception:                                       # noqa: BLE001
            pass
        if _lectura:
            logger.info("lectura declarada: %s", _lectura[:120])
            # Dicha con palabras: el comentario trae «X | also: Y», que es un
            # formato para la máquina, y al alumno le llegaba tal cual.
            try:
                from nucleo.explicabilidad import lectura_legible as _legible
                _lectura_dicha = _legible(_lectura) or _lectura
            except Exception:                                   # noqa: BLE001
                _lectura_dicha = _lectura
            content = ("ℹ️ **La pregunta admitía varias lecturas.** Se ha "
                       "tomado ésta: %s\n\n---\n\n%s" % (_lectura_dicha, content))

        # ── ¿La explicación contradice a Mathlib? ────────────────────────────
        #
        # Un caso real: ante «todo espacio vectorial tiene una base» el
        # traductor escribió «la constante `Module.Basis.exists_basis` no
        # existe en Mathlib — es una invención o un nombre desactualizado».
        # `#check` dice que SÍ existe, y el error de Lean no era ése sino un
        # `Application type mismatch`. O sea: el modelo inventó un diagnóstico
        # y lo presentó como «el error es claro».
        #
        # En un sistema cuya tesis es que la verdad la produce Lean y el modelo
        # es sólo la boca, eso rompe la tesis justo donde el usuario la puede
        # comprobar — y le manda a buscar el nombre correcto de un lema que ya
        # lo tenía. Se comprueba contra los 183 351 nombres que el propio
        # repositorio tiene, y sólo se corrige lo demostrablemente falso.
        _correcciones = []
        try:
            from nucleo.lean import nombres as _nom
            _correcciones = _nom.revisar_afirmaciones(content)
            if _correcciones:
                logger.warning(
                    "la explicacion negaba nombres que SI existen en Mathlib: %s",
                    ", ".join(c["nombre"] for c in _correcciones))
                content = "%s\n\n---\n\n%s" % (
                    _nom.aviso_de_correccion(_correcciones), content)
        except Exception as e:                                  # noqa: BLE001
            logger.debug(f"revision de nombres no disponible: {e}")

        # LO QUE LEAN USÓ, DECODIFICADO AL GRAFO (10-11-2026).
        #
        # Los conceptos que el panel enseñaba salían de las PALABRAS de la
        # consulta, antes de que Lean corriera, y nadie los corregía con lo
        # que Lean aceptó: en 162 pruebas verificadas, de 463 conceptos
        # enseñados el código confirmaba 129. Ahora es Lean quien dice qué
        # constantes usó el enunciado y cuáles la prueba ya elaborada
        # (`result.constantes`), y `codificacion.decodificar` las lleva a los
        # nodos que denotan. Eso es lo que se enseña, se dibuja y se apunta.
        _lo_que_lean_uso, _dibujo = None, ""
        if ("lo_que_lean_uso_en_el_grafo" in _corre
                and result.status != LeanResultStatus.NOT_AVAILABLE):
            try:
                from nucleo.graph import codificacion as _cod
                _mostrado = list((context or {}).get("relevant_skills") or [])
                _lo_que_lean_uso = _cod.decodificar(getattr(result, "constantes", None))
                _dibujo = _cod.dibujo(self._graph, _mostrado, _lo_que_lean_uso)
                _cod.apuntar(input_text, verification_status, _mostrado,
                             _lo_que_lean_uso,
                             extra={"area": _area or "",
                                    "por_la_cascada": bool(_por_la_cascada),
                                    "mathlib_entero": bool(_mathlib_entero),
                                    "rondas": _rondas_revision})
            except Exception as e:                              # noqa: BLE001
                logger.debug("decodificacion no disponible: %s", e)
                _lo_que_lean_uso, _dibujo = None, ""

        # LOS SUBCARCAJES DE LA CONSULTA, COMO DATOS (14-11-2026).
        #
        # El informe en PDF dibuja con LaTeX lo que activaron las palabras, las
        # tácticas, lo que salió de Lean y los dos comparados, y los cuenta en
        # tablas. Para eso hace falta saber de cada nodo qué papel tiene y por
        # qué entró, no la cadena DOT ya pintada de `_dibujo`. Aquí no se
        # busca ni se decide nada: se lee el `context` que ya se calculó y lo
        # que Lean ya dijo (`nucleo/graph/subcarcaj.py`). Si falla, el alumno
        # pierde las figuras del PDF, no la respuesta.
        _grafos = self.grafos_de_la_consulta(context, _lo_que_lean_uso)

        # EL RASTRO DEL PROCESO. Se monta con lo que ya hay en el alcance: el
        # plan del decisor, el contexto con los conceptos y los nombres, la
        # revision de notacion y el veredicto de Lean.
        #
        # Va en un `try` porque explicar no puede tumbar una respuesta ya
        # verificada: si falla el panel, el alumno pierde el porque, no la
        # demostracion.
        try:
            from nucleo.explicabilidad import explicar as _explicar
            _explicabilidad = _explicar(
                consulta=input_text, area=_area or "", lectura=_lectura or "",
                contexto=context, plan=_plan, revision=_revision,
                rondas=_rondas_revision,
                estado_lean=getattr(getattr(result, "status", None),
                                    "name", ""),
                error_lean=(result.get_first_error() or ""
                            if hasattr(result, "get_first_error") else ""),
                veredicto=verification_status,
                # EL RECORRIDO ENTERO, no solo el tramo del medio. Todo esto
                # ya estaba calculado en el alcance de esta funcion y moria
                # aqui: la traduccion de entrada, los modulos que vio Lean, lo
                # que hubo que reparar antes de compilar y los nombres que no
                # estan en Mathlib.
                consulta_original=getattr(self, "_consulta_original", "") or "",
                traducida=bool(getattr(self, "_traductor", "")),
                traductor=getattr(self, "_traductor", ""),
                peticion=_pide,
                modulos=list(mods or []),
                reparacion=_reparacion_hecha,
                # SI LEAN ACEPTÓ EL CÓDIGO, SUS NOMBRES EXISTEN (17-11-2026). El
                # índice solo trae Mathlib: `Function.const` o `Quiver.Path.nil`
                # son del núcleo de Lean, y el panel le decía al alumno que «o no
                # existen o están mal cualificados» al lado de «verificado».
                nombres_dudosos=([] if result.status in (LeanResultStatus.SUCCESS,
                                                         LeanResultStatus.SORRY)
                                 else [f.get("nombre", "") for f in _desconocidos]),
                nombres_desmentidos=[c["nombre"] for c in _correcciones],
                codigo=lean_code or "",
                nota_veredicto=verification_note or "",
                lo_que_lean_uso=_lo_que_lean_uso,
                dibujo=_dibujo,
                grafos=_grafos,
                actuaron=_actuaron,
                mathlib_entero=bool(_mathlib_entero),
            ).a_dict()
        except Exception as e:                                  # noqa: BLE001
            logger.debug("explicabilidad no disponible: %s", e)
            _explicabilidad = {}

        return NucleoResponse(
            content=content,
            action_type=ActionType.ASSIST,
            lean_result=result,
            confidence=confidence,
            metadata={
                "verification_status": verification_status,
                # La prueba ENTERA que Lean compiló en modo estricto con los
                # cierres de la cascada, o None. Desde el 07-11-2026, si existe,
                # es el código verificado y el estado sale de ella.
                "prueba_compuesta": _compuesta,
                "por_la_cascada": _por_la_cascada,
                # Si se compiló con `import Mathlib` entero (paso 2b').
                "mathlib_entero": _mathlib_entero,
                # La revisión de la notación: qué tramos se reconocieron, cuál
                # es la relación principal, y si algo estaba mal escrito. Se
                # guarda siempre, se enseña casi nunca (ver nucleo/sintaxis).
                "sintaxis": (_revision.resumen() if _revision is not None
                             else {}),
                # La lectura que el formalizador declaro, si la consulta
                # admitia varias. Vacio es lo normal.
                "lectura": _lectura,
                # Los nombres que la explicación negaba y sí existen. Vacío es
                # lo normal; que deje de estarlo es la señal de que el
                # traductor está inventando diagnósticos.
                "nombres_desmentidos": [c["nombre"] for c in _correcciones],
                # Booleano explicito para que la interfaz pueda distinguir sin
                # tener que interpretar la cadena de estado.
                #
                # NO se marca aqui "sin_verificacion_lean": esa clave significa
                # que la respuesta NUNCA paso por el verificador (bypass
                # educativo/geometrico), y app.py le anade un aviso que dice
                # "el argumento no se formalizo ni lo comprobo el verificador".
                # Reutilizarla para "Lean rechazo" producia una respuesta que se
                # contradecia: la insignia decia que Lean corrio y fallo, y dos
                # lineas mas abajo que no se habia formalizado. Aqui Lean SI
                # corrio; el aviso correcto ya va delante de la explicacion.
                "verificado": _verificado,
                "area": _area,
                "rondas_revision": _rondas_revision,
                # Lo que Lean usó, decodificado al grafo: nodos del enunciado,
                # nodos de la prueba con el lema que lleva a cada uno, y lo que
                # ningún nodo nombra. None si Lean no corrió.
                "lo_que_lean_uso": _lo_que_lean_uso,
                # EL RASTRO DEL PROCESO, PARA EL ALUMNO.
                #
                # Todo esto ya se calculaba y moria en la pagina de ANALISIS o
                # en un script de informe: el decisor sabe que capacidades
                # corrieron y cuales estan apagadas por medir peor que su nulo,
                # el contexto sabe que conceptos se activaron y que nombres se
                # ofrecieron, y aqui se sabe que dijo Lean. Quien preguntaba
                # recibia el veredicto y la prosa, nunca el porque.
                #
                # Ver `nucleo/explicabilidad.py`. No calcula nada nuevo: deja
                # de tirar lo que ya habia.
                "explicabilidad": _explicabilidad,
            },
        )

    def _build_few_shot_context(self, query: str) -> str:
        """
        Buscar 2-3 ejemplos few-shot de miniF2F relevantes para la query.

        Usa el banco lean_examples.json (cargado en initialize).
        Selecciona por categoria y keyword overlap.
        """
        import re

        if not self._lean_examples:
            return ""

        query_lower = query.lower()
        tokens = set(query_lower.split())

        # Inferir categoria de la query
        cat_map = {
            "algebra":        {"algebra", "ecuacion", "polinomio", "equation", "polynomial"},
            "number_theory":  {"primo", "divisible", "modulo", "prime", "integer", "number"},
            "geometry":       {"geometria", "triangulo", "angulo", "geometry", "triangle"},
            "analysis":       {"limite", "continua", "integral", "limit", "continuous"},
            "combinatorics":  {"combinatoria", "permutacion", "combination", "counting"},
        }
        # Subcadena, no token exacto: con `tokens & keywords` la consulta
        # "numeros primos" no casaba con la clave "primo" (plural) y caia a la
        # categoria generica, sirviendo ejemplos de otra rama.
        best_cat = "general"
        best_score = 0
        for cat, keywords in cat_map.items():
            score = sum(1 for k in keywords if k in query_lower)
            if score > best_score:
                best_score = score
                best_cat = cat

        # Tomar ejemplos de la categoria inferida, o de competition_math como
        # fallback.
        candidates = (
            self._lean_examples.get(best_cat, [])
            or self._lean_examples.get("competition_math", [])
            or next(iter(self._lean_examples.values()), [])
        )
        if not candidates:
            return ""

        # Ordenar por afinidad. Antes se servian SIEMPRE los dos primeros de la
        # categoria, asi que la misma pareja acompanaba a cualquier consulta.
        #
        # La afinidad se mide sobre el ENUNCIADO FORMAL, no sobre el texto en
        # lenguaje natural: el banco esta en ingles y las consultas suelen venir
        # en español, asi que el solapamiento de palabras daba casi siempre cero
        # y el desempate quedaba al azar. Los simbolos matematicos, en cambio,
        # son los mismos en los dos idiomas.
        _SIMBOLOS = ("≤", "<", "≥", ">", "=", "^", "√", "∑", "∏", "∫",
                     "∀", "∃", "≡", "∣", "%")
        _q = query_lower
        _q_simbolos = {t for t in _SIMBOLOS if t in _q}
        _q_palabras = {
            t for t in re.findall(r"[a-záéíóúñ]{4,}", _q)
        }

        def _afinidad(ex: dict) -> int:
            formal = (ex.get("statement") or "")
            nl = (ex.get("nl") or "").lower()
            # Simbolos compartidos: senal fuerte y agnostica del idioma.
            p = 2 * sum(1 for t in _q_simbolos if t in formal)
            # Palabras largas del enunciado natural: ayuda cuando la consulta
            # viene en ingles.
            p += sum(1 for t in _q_palabras if t in nl)
            return p

        selected = sorted(candidates, key=_afinidad, reverse=True)[:2]
        if not selected:
            return ""

        # Renderizado en LEAN 4.
        #
        # Antes se envolvian las tacticas en `begin ... end`, que es Lean 3: el
        # propio renderizador inyectaba sintaxis obsoleta aunque el banco fuera
        # correcto. El banco tambien lo era —venia de miniF2F en Lean 3— y el
        # prompt terminaba pidiendo al modelo que tradujera de dialecto mientras
        # formalizaba. Ahora ambos son Lean 4 (scripts/seed_lean4_examples.py).
        lines = []
        for ex in selected:
            enunciado = (ex.get("statement") or "").strip()
            tacs = [t for t in (ex.get("tactics") or []) if t][:3]
            # El enunciado del banco termina en `:= by sorry`; se sustituye el
            # sorry por las tacticas reales.
            cuerpo = "\n  ".join(tacs) if tacs else "sorry"
            if enunciado.endswith("sorry"):
                enunciado = enunciado[: -len("sorry")].rstrip()
                bloque = f"{enunciado}\n  {cuerpo}"
            else:
                bloque = f"{enunciado} := by\n  {cuerpo}"
            # Cabecera SIN LaTeX: el enunciado natural del banco viene lleno de
            # `\left\{`, `\begin{aligned}`... que en un comentario `--` es ruido
            # puro y ademas ensucia el prompt con sintaxis que no es Lean.
            lines.append(f"-- {ex.get('name', 'ejemplo')}\n{bloque}")

        return "\n\n".join(lines)

    async def _try_solve_sorries(
        self, code: str, result: LeanResult, domain_tactic: str = "",
        domain_order: Optional[list[str]] = None, area_premisas: str = "",
        por_estado: bool = False,
    ) -> tuple[str, float, float, Optional[str]]:
        """Try solver cascade on sorry-containing code.

        Devuelve (mensaje, confianza, valor, compuesta). `compuesta` es la
        prueba ENTERA con cada cierre en su sitio, tal como Lean la compiló en
        modo estricto, o None si no la hay: la sesión la arma y la verifica
        (`cascada_sesion.resolver`), y en fichero, con un solo `sorry`, el
        fichero que compiló ya es la prueba entera. Con varios `sorry` en
        fichero cada uno se compila por separado, y entonces no hay compuesta.

        Args:
            code: Lean source with sorries
            result: LeanResult from prior check
            domain_tactic: Default tactic from the ColimitAgent of the
                detected area (paper §3.5). Placed first in the cascade
                via GoalAnalyzer.prioritize() → try_fill_sorry_smart().
            por_estado: la capacidad `cascada_por_estado` del decisor. Si
                corre, la cascada va primero a la sesión de Lean.
        """
        sorries = find_sorries_in_text(code)
        if not sorries and self._solver_cascade:
            return (
                "Prueba contiene sorry pero no se pudo localizar.",
                0.4, -0.2, None
            )

        # ── PASO 2 DEL LAZO: la cascada en la sesión, no en un fichero ─────
        #
        # Mismo bloque, mismo orden (`orden_para`), otro canal. Medido en
        # `scripts/cascada_por_estado.py`: los mismos cierres, 0 perdidos, y
        # en los que NO cierran 22,7 s frente a 223 — porque la sesión no
        # necesita compilar para saber que no cerró.
        #
        # Tres salidas, y la tercera es la que protege:
        #   · cierra TODOS  -> éxito; cada cierre ya lo confirmó el fichero (I2)
        #   · no cierra NINGUNO -> el camino de siempre, sin repetir la cascada
        #     en fichero: `sorry_filler` sigue corriendo como antes
        #   · cierra ALGUNOS, o la sesión no puede decirlo (None) -> el camino
        #     de siempre ENTERO. Lo parcial no se reconcilia por líneas: la
        #     sesión ve el código normalizado y el bucle de abajo el original,
        #     y casar posiciones entre los dos es donde se cuelan los errores.
        cascada_ya_en_sesion = False
        if por_estado and self._solver_cascade is not None:
            try:
                from nucleo.lean import cascada_sesion
                _casc = self._solver_cascade
                r = await cascada_sesion.resolver(
                    code, self._lean,
                    lambda objetivo: _casc.orden_para(
                        objetivo, domain_tactic=domain_tactic,
                        domain_order=domain_order, area_premisas=area_premisas))
            except Exception as e:                              # noqa: BLE001
                logger.info("cascada por estado no disponible (%s)", e)
                r = None
            if r is not None and r["total"] and r["cerrados"] == r["total"]:
                # `resolver` ya compiló la prueba compuesta en modo estricto:
                # hasta el 07-11-2026 este mensaje decía lo contrario
                return ("La cascada cerró cada `sorry` (%s) y Lean verificó la "
                        "prueba completa." % ", ".join(r["ganadoras"]),
                        0.95, 0.9, r.get("codigo"))
            if r is not None and r["cerrados"] == 0:
                cascada_ya_en_sesion = True

        solved = []
        failed = []
        compuesta = None
        for sorry in sorries:
            ctx = SorryContext(
                file_path=sorry.file,
                line_number=sorry.line,
                goal=sorry.in_declaration or "",
                goal_type="",
                surrounding_code="\n".join(sorry.context_before),
            )
            filled = False
            # si la sesión ya probó la cascada entera y no cerró nada, no se
            # repite en fichero: es el compilado que el paso 2 ahorra
            cascade_already_ran = cascada_ya_en_sesion
            # Smart cascade: domain_tactic placed first (paper §3.5)
            if (self._solver_cascade and not cascada_ya_en_sesion
                    and (domain_tactic or domain_order or ctx.goal)):
                cascade_result = await self._solver_cascade.try_fill_sorry_smart(
                    code=code,
                    sorry_line=ctx.line_number,
                    goal_text=ctx.goal,
                    domain_tactic=domain_tactic,
                    domain_order=domain_order,
                    area_premisas=area_premisas,
                )
                cascade_already_ran = True
                if cascade_result.success:
                    solved.append(cascade_result.replacement_code or "")
                    filled = True
                    if len(sorries) == 1:
                        compuesta = cascade_result.codigo
            if not filled and self._sorry_filler:
                # skip_cascade=True avoids re-running the same N solvers
                # in original order after smart cascade already tried them all
                fill_result = await self._sorry_filler.fill_sorry_with_cascade(
                    ctx, code, skip_cascade=cascade_already_ran
                )
                if fill_result.chosen_solution:
                    solved.append(fill_result.chosen_solution.code)
                    _cr = getattr(fill_result, "cascade_result", None)
                    if len(sorries) == 1 and _cr is not None:
                        compuesta = getattr(_cr, "codigo", None)
                else:
                    failed.append(sorry.line)
            elif not filled:
                failed.append(sorry.line)

        if solved and not failed:
            # Con un solo sorry, el fichero que compiló ya era la prueba
            # entera; con varios, cada uno se compiló por separado y la prueba
            # con todos a la vez NO se compiló: entonces el mensaje lo dice.
            content = (f"La cascada cerró el `sorry` ({', '.join(solved)}) y Lean "
                       "verificó la prueba completa." if compuesta else
                       f"Cada sorry se cerró por separado ({', '.join(solved)}), "
                       "pero la prueba entera, con todos a la vez, no se volvió "
                       "a verificar.")
            return content, 0.95, 0.9, compuesta
        elif solved:
            content = (
                f"Resueltos {len(solved)}/{len(sorries)} sorry. "
                f"Lineas pendientes: {failed}"
            )
            return content, 0.6, 0.3, None
        else:
            content = f"No se pudo resolver automaticamente {len(sorries)} sorry."
            return content, 0.3, -0.3, None

    def _analyze_lean_errors(self, result: LeanResult) -> dict:
        """Analyze Lean errors using structured parser."""
        messages = LeanParser.parse_messages(result.output)
        errors = [m for m in messages if m.is_error]
        if errors:
            structured = parse_error_structured(errors[0])
            return {
                "type": structured.error_type,
                "hash": structured.error_hash,
                "goal": structured.goal,
                "cascade_compatible": structured.is_cascade_compatible,
                "keywords": structured.suggestion_keywords,
            }
        return {"type": "unknown"}

    def _record_lean_experience(
        self, pattern_id: str, success_value: float
    ) -> None:
        """Record Lean verification result in MES memory."""
        if not self._memory:
            return

        record = ExperienceRecord(
            pattern_id=pattern_id,
            success_value=max(-1.0, min(1.0, success_value)),
        )
        self._memory.add_record(record)

        # Try to form E-concept
        self._memory.try_form_concept(pattern_id, CoRegulatorType.TACTICAL)

    # Diagnostico por tipo de error de Lean. Se usa DOS veces: como pista para
    # el usuario y —desde 2026-08-21— como realimentacion al generador.
    _LEAN_HINTS: dict[str, str] = {
        "unknown identifier": "posiblemente falta un `open` o un import de Mathlib.",
        "unknown constant": "ese nombre no existe en Mathlib; usa `exact?` o busca el lema real.",
        "type mismatch": "los tipos no coinciden; puede faltar una coerción o instancia.",
        "application type mismatch": "argumentos aplicados incorrectamente; revisa la aridad.",
        "failed to synthesize": "falta una instancia de typeclass (e.g., `Field ℝ`, `OrderedField`).",
        "function expected": "se usó algo como función que no lo es.",
        "tactic failed": "la táctica no cerró el goal; prueba `ring_nf` o `simp [*]` primero.",
        "unsolved goals": "la prueba no cierra todos los objetivos; faltan casos.",
        "invalid field": ("la notación de punto se resuelve por el TIPO del "
                          "término; ese tipo no declara ese campo."),
    }

    #: EL TIPO DE ERROR, EN CASTELLANO. El mensaje al alumno decía «Lean 4
    #: detectó un error de tipo `unknown`», que junta dos defectos: el nombre
    #: interno del clasificador y el caso en que no clasificó nada.
    _TIPO_DE_ERROR: dict[str, str] = {
        "invalid_field": "un campo que ese tipo no tiene",
        "unknown_ident": "un identificador que no reconoce",
        "type_mismatch": "tipos que no casan",
        "app_type_mismatch": "argumentos mal aplicados",
        "synth_instance": "una instancia de clase que no encuentra",
        "synth_implicit": "un argumento implícito que no puede deducir",
        "unsolved_goals": "objetivos sin cerrar",
        "sorry_present": "un `sorry` en la prueba",
        "unknown_tactic": "una táctica que no existe",
        "recursion_depth": "recursión demasiado profunda",
        "timeout": "tiempo agotado",
        "type_expected": "algo que no es un tipo donde esperaba uno",
    }

    # Errores que repair_imports puede arreglar solo: son de MODULO, no de
    # matematicas. El resto son semanticos y necesitan reformular la prueba.
    _ERRORES_MECANICOS = ("unknown identifier", "unknown constant", "unknown module")

    #: Y los mismos, por el TIPO estructurado que Lean emite en `--json`.
    #:
    #: La clasificacion por subcadena falla porque el texto no es estable: para
    #: el mismo fallo Lean escribe «Unknown identifier `X`» unas veces y «The
    #: identifier `X` is unknown, y autoImplicit…» otras. La segunda es la que
    #: aparece cuando `autoImplicit` convierte el nombre desconocido en una
    #: variable implicita —el caso que se colo con `Basis`— y no contiene la
    #: subcadena «unknown identifier», asi que el triaje la daba por semantica.
    _TIPOS_MECANICOS = ("lean.unknownIdentifier", "lean.unknownConstant",
                        "unknownIdentifier", "unknownConstant")

    def _nombres_desconocidos(self, result) -> set:
        """Los nombres que Lean no pudo resolver en este resultado, leidos con
        los mismos patrones que `repair_imports`: «resuelto» tiene que
        significar lo mismo a los dos lados.

        Los campos de notacion de punto van con su punto delante,
        `.IsHermitian`, para no confundirlos con un identificador: ver
        `_CAMPOS_SON_NOMBRES`."""
        patrones = getattr(self._lean, "_RE_UNKNOWN", None) or []
        campo = (getattr(self._lean, "_RE_CAMPO", None)
                 if self._CAMPOS_SON_NOMBRES else None)
        nombres: set = set()
        for err in getattr(result, "error_messages", None) or []:
            for patron in patrones:
                for m in patron.finditer(err or ""):
                    nombre = m.group(1).strip(" '\"`")
                    if nombre:
                        nombres.add(nombre)
            # «invalid field notation, type is not of the form (C ...)» no
            # nombra campo: la palabra que sigue es «notation»
            mc = campo.search(err or "") if campo is not None else None
            if mc and mc.group(1) != "notation":
                nombres.add("." + mc.group(1))
        return nombres

    #: UN CAMPO QUE LA REPARACION RESUELVE TAMBIEN ES UN NOMBRE RESUELTO.
    #: `repair_imports` pone el modulo de un campo de notacion de punto desde
    #: el 15-10 (`LeanClient._modulos_de_campos`), pero aqui solo se leian los
    #: `_RE_UNKNOWN`: para un campo no habia «resuelto» posible, y la ronda que
    #: lo arreglaba se tiraba en cuanto Lean, leyendo mas alla, encontraba
    #: tantos errores como antes. Al alumno le llegaba «Invalid field
    #: `IsHermitian`» con el diagnostico «lo que falta es `import
    #: Mathlib.LinearAlgebra.Matrix.Hermitian`», el import que el sistema
    #: acababa de poner (teorema espectral, 23-10-2026). Interruptor para
    #: medirlo contra su ausencia (scripts/campos_en_la_reparacion.py).
    _CAMPOS_SON_NOMBRES = True

    def _mejora_de_la_reparacion(self, antes, despues) -> str:
        """Por que el reintento con los imports reparados es mejor que el
        original, o "" si no lo es.

        CONTAR ERRORES NO BASTA. Un nombre que Lean no conoce corta la
        elaboracion de su termino y lo que va detras no se mira. Con el import
        puesto, Lean sigue leyendo y puede encontrar MAS errores que antes: el
        codigo esta mas cerca de compilar y el recuento dice que esta peor. Con
        ese criterio se tiraba la reparacion, y al alumno le llegaba el
        «Unknown identifier» del primer intento con el diagnostico «lo que
        falta es ese import»... de un import que el sistema ya habia puesto
        (consulta de Lagrange, 18-10-2026).

        Ahora tambien mejora si resuelve nombres, aunque aparezcan otros: ver
        `_NOMBRES_NUEVOS_SON_AVANCE`.
        """
        if despues.status in (LeanResultStatus.SUCCESS, LeanResultStatus.SORRY):
            return f"{antes.status.name} -> {despues.status.name}"
        n_antes = len(antes.error_messages or [])
        n_despues = len(despues.error_messages or [])
        if n_despues < n_antes:
            # EL MOTIVO, NO SOLO EL ESTADO: «reparacion efectiva (ERROR ->
            # ERROR)» parecia una contradiccion en el log.
            return f"{antes.status.name}, pero {n_antes} -> {n_despues} errores"
        d_antes = self._nombres_desconocidos(antes)
        d_despues = self._nombres_desconocidos(despues)
        resueltos = d_antes - d_despues
        if resueltos and (self._NOMBRES_NUEVOS_SON_AVANCE
                          or len(d_despues) <= len(d_antes)):
            return (f"{antes.status.name}, pero resuelve "
                    f"{', '.join(sorted(resueltos))}; Lean sigue leyendo y da "
                    f"{n_despues} errores")
        return ""

    #: RESOLVER UN NOMBRE ES AVANZAR AUNQUE APAREZCAN OTROS. Un import no crea
    #: nombres desconocidos: deja a Lean leer lo que habia detras. Con
    #: `relaxedAutoImplicit` apagado Lean se para en el primer nombre de la
    #: firma, y al resolverlo encuentra los del cuerpo. Exigir que no quedaran
    #: mas nombres desconocidos que antes tiraba la reparacion y devolvia al
    #: alumno el primer error —«Unknown identifier `MetricSpace`»—, el unico
    #: que el modelo no puede arreglar porque la cabecera la pone el sistema
    #: (teorema del punto fijo, 22-10-2026, segunda corrida). Interruptor para
    #: medirlo contra su ausencia (scripts/cabecera_de_los_nombres.py).
    _NOMBRES_NUEVOS_SON_AVANCE = True

    async def _reparar_imports(self, lean_code, result, intentados=None,
                               registro: Optional[list] = None):
        """Hasta tres rondas de `repair_imports`, cada una aceptada solo si
        mejora. `(codigo, resultado, que_se_reparo)`.

        LO MISMO PARA EL PRIMER INTENTO Y PARA CADA REVISION. Solo el primero
        pasaba por aqui: el codigo que devolvia la revision iba a Lean sin
        reparar, y un nombre nuevo cuyo modulo faltaba tumbaba una revision que
        con su import compilaba (22-10-2026). `intentados` recoge los nombres
        que se intentaron resolver, para el triaje del paso 2c.

        `registro`, si se da, recibe una entrada por ronda ACEPTADA: qué
        nombres no encontraba Lean, qué módulos se añadieron y qué dijo Lean
        antes y después. El alumno leía «se corrigió el encabezado: ERROR ->
        SUCCESS» sin saber qué faltaba ni qué se puso (15-11-2026).
        """
        reparar = getattr(self._lean, "repair_imports", None)
        hecho = ""
        for _ in range(3):
            if result.status != LeanResultStatus.ERROR or reparar is None:
                break
            faltaban = self._nombres_desconocidos(result)
            if intentados is not None:
                intentados |= faltaban
            reparado = reparar(lean_code, result.error_messages)
            if not reparado:
                break
            r2 = await self._lean.check_code(reparado)
            porque = self._mejora_de_la_reparacion(result, r2)
            if not porque:
                break
            logger.info(f"Lean: reparacion de imports efectiva ({porque})")
            hecho = "; ".join(x for x in (hecho, porque) if x)
            if registro is not None:
                ya = {l.strip() for l in (lean_code or "").splitlines()}
                registro.append({
                    "faltaban": sorted(n.lstrip(".") for n in faltaban),
                    "modulos": [l.strip()[len("import "):].strip()
                                for l in reparado.splitlines()
                                if l.strip().startswith("import ") and l.strip() not in ya],
                    "antes": result.status.name, "despues": r2.status.name,
                })
            lean_code, result = reparado, r2
        return lean_code, result, hecho

    def _gobernada_activa(self, nombre: str, consulta: str = "") -> bool:
        """¿Deja correr el decisor la capacidad `nombre` en esta consulta?

        Para los caminos que no calculan el plan entero (el código que pega el
        alumno). Sin decisor, sí: la misma regla conservadora que
        `_TODAS_LAS_GOBERNADAS`.
        """
        try:
            from nucleo.decisor import Contexto as _Ctx, decidir as _decidir
            plan = _decidir(_Ctx(consulta=consulta, es_matematica=True))
            return any(c.nombre == nombre for c in plan.activas)
        except Exception as e:                                  # noqa: BLE001
            logger.warning("decisor no disponible, se ejecuta todo: %s", e)
            return nombre in _TODAS_LAS_GOBERNADAS

    async def _mathlib_entero_si_compila(self, code: str, result):
        """(código, resultado, si se quedó con Mathlib entero).

        Compila `code` con `import Mathlib` entero y se queda con eso SOLO si
        no hay errores (SUCCESS o SORRY). Si sigue habiendo errores, o se agota
        el tiempo, devuelve lo que tenía: el error es del código, no de la
        cabecera, y sigue su camino de siempre. Lo que rechaza el verificador
        (sin teorema, `axiom` propio) no se reintenta: no es de la cabecera.
        """
        from nucleo.lean.client import RECHAZOS_DEL_VERIFICADOR as _RV
        primero = result.get_first_error() or ""
        if any(primero.startswith(p) for p in _RV):
            return code, result, False
        try:
            r = await self._lean.check_code(code, mathlib_entero=True)
        except Exception as e:                                  # noqa: BLE001
            logger.info("Lean: el reintento con Mathlib entero falló (%s)", e)
            return code, result, False
        if (r.status in (LeanResultStatus.SUCCESS, LeanResultStatus.SORRY)
                and not r.has_errors):
            logger.info("Lean: con `import Mathlib` entero compila (%s); la "
                        "cabecera recortada no traía lo necesario", r.status.name)
            return (r.codigo_verificado or code), r, True
        return code, result, False

    def _es_error_mecanico(self, result) -> bool:
        """¿El fallo es de MODULO y no de matematicas?

        Se mira primero el tipo estructurado y solo despues el texto: el tipo
        no depende de como este redactado el mensaje.

        Y DESPUES SE PREGUNTA AL INDICE, que es lo que faltaba. «Mecanico»
        significa aqui «`repair_imports` puede arreglarlo solo», y eso sólo es
        cierto si el nombre EXISTE y lo que falta es su modulo. Un nombre
        INVENTADO produce el mismo mensaje de Lean y no lo arregla ningun
        import: hay que cambiar el lema.

        Caso real, `Unknown constant Bool.RingHom` —en Mathlib `Bool` es un
        algebra de Boole, no un anillo—: el triaje lo daba por mecanico, ASI
        QUE SE SALTABA EL BUCLE DE REVISION, `repair_imports` no encontraba
        modulo porque no hay tal declaracion, y el alumno recibia el error en
        crudo. El unico camino capaz de arreglarlo —que el modelo elija otro
        lema— era justo el que el triaje apagaba.

        Ahora un error de nombre es mecanico sólo si el nombre existe. Si no
        existe es semantico, la revision corre, y le llega el diagnostico con
        los candidatos parecidos que el indice ya conoce.
        """
        es_de_nombre = False
        try:
            for k in result.error_kinds:
                if any(t in k for t in self._TIPOS_MECANICOS):
                    es_de_nombre = True
                    break
        except AttributeError:                       # LeanResult antiguo
            pass
        primero_crudo = result.get_first_error() or ""
        primero = primero_crudo.lower()
        if not es_de_nombre:
            es_de_nombre = any(m in primero for m in self._ERRORES_MECANICOS)
        if not es_de_nombre:
            return False

        # «unknown module» sí es de modulo por definicion: no lleva nombre que
        # comprobar y `repair_imports` es exactamente su herramienta.
        if "unknown module" in primero:
            return True

        try:
            from nucleo.lean import nombres as _nom
            m = re.search(
                r"(?:unknown (?:identifier|constant)|the (?:identifier|"
                r"constant))\s+[`']?([A-Za-z_][\w.']*)",
                primero_crudo, re.I)
            if m and _nom.disponible():
                existe = _nom.existe(m.group(1))
                if not existe:
                    logger.info(
                        "Lean: '%s' no esta en el indice; el fallo NO es de "
                        "modulo, va a revision", m.group(1))
                return existe
        except Exception:                                       # noqa: BLE001
            # SIN INDICE, EL COMPORTAMIENTO DE ANTES. Un respaldo que cambia
            # de criterio en silencio es peor que no tenerlo.
            logger.debug("no se pudo consultar el indice en el triaje",
                         exc_info=True)
        return True

    def _lean_hint(self, error: str) -> str:
        """El diagnostico del error de Lean, COMPROBADO contra el indice.

        EL FALLO QUE CIERRA, y salio en una consulta real sobre el teorema
        fundamental del calculo. Lean dijo:

            Unknown constant intervalIntegral.integral_eq_sub_of_hasDerivAt

        y este metodo contesto, de la tabla: «ese nombre no existe en Mathlib;
        usa `exact?` o busca el lema real». Es FALSO. El nombre existe, y el
        sistema lo sabia: `nombres.existe()` dice True, `nombres.modulo_de()`
        da `Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus` y
        `enunciados_de()` devuelve su enunciado entero.

        «Unknown constant» de Lean significa «no esta en el ambito de ESTE
        fichero», que casi siempre es un import que falta — no que el lema no
        exista. Y el dano es doble: al alumno se le afirma una falsedad, y al
        bucle de reparacion se le dice que abandone un lema correcto, porque
        el prompt de revision lleva escrito «si un lema no existe bajo ese
        nombre, usa otro o deja `sorry`».

        En la misma pantalla el verificador de nombres decia lo contrario:
        tres piezas del sistema contradiciendose, con el indice delante.
        """
        low = (error or "").lower()

        # UN NAMESPACE NO ES UNA DECLARACION, y por eso este caso caia al
        # mensaje generico «revisa la sintaxis y los imports», que no dice
        # nada. `intervalIntegral` no se busca como lema: se busca como
        # prefijo de los lemas que viven dentro.
        if "unknown namespace" in low:
            try:
                from nucleo.lean import nombres as _nom
                m = re.search(r"unknown namespace\s+[`']?([A-Za-z_][\w.']*)",
                              error or "", re.I)
                ns = m.group(1) if m else ""
                if ns and _nom.existe_namespace(ns):
                    mods = _nom.modulos_del_namespace(ns)
                    if mods:
                        return ("el namespace `%s` SI existe en Mathlib; sus "
                                "lemas viven en %s. Falta importar el modulo, "
                                "no cambiar el nombre."
                                % (ns, ", ".join("`%s`" % x for x in mods)))
                    return ("el namespace `%s` si existe; falta el import del "
                            "modulo que lo define." % ns)
            except Exception:                                   # noqa: BLE001
                logger.debug("no se pudo resolver el namespace", exc_info=True)

        # ANTES DE LA TABLA, PREGUNTAR AL INDICE. Solo para los errores de
        # nombre desconocido, que son los unicos donde la tabla afirma algo
        # comprobable.
        if "unknown identifier" in low or "unknown constant" in low or (
                " is unknown" in low):
            try:
                from nucleo.lean import nombres as _nom
                m = re.search(
                    r"(?:unknown (?:identifier|constant)|the (?:identifier|"
                    r"constant))\s+[`']?([A-Za-z_][\w.']*)",
                    error or "", re.I)
                nombre = m.group(1) if m else ""
                if nombre and _nom.existe(nombre):
                    modulo = _nom.modulo_de(nombre)
                    if modulo:
                        return ("`%s` SI existe en Mathlib, en `%s`: lo que "
                                "falta es ese import, no el lema."
                                % (nombre, modulo))
                    return ("`%s` si existe en Mathlib; Lean no lo ve en este "
                            "fichero, asi que falta un import o un `open`."
                            % nombre)

                # NO EXISTE — Y AUN ASI EL INDICE TIENE ALGO QUE DECIR.
                #
                # Hasta aqui el diagnostico contestaba «ese nombre no existe en
                # Mathlib; usa `exact?` o busca el lema real». Es CIERTO, pero
                # inutil: manda buscar a mano lo que el sistema ya sabe.
                #
                # Caso real, `Unknown constant Bool.RingHom`: el nombre es una
                # invencion del modelo —en Mathlib `Bool` es un algebra de
                # Boole, no un anillo— y el indice, preguntado, devuelve
                # `RingHom`, `BoolRing`, `RingEquiv.toRingHom`… `BoolRing` es
                # casi con seguridad lo que se buscaba.
                #
                # `nombres.parecidos()` llevaba tiempo escrito y el diagnostico
                # no lo llamaba: el dato estaba y no se pasaba, que es la forma
                # exacta de los otros tres fallos de esta familia.
                #
                # Se ofrecen como CANDIDATOS y no como respuesta: es semejanza
                # de cadenas, no de matematicas, y presentarla como la solucion
                # seria inventar con otro disfraz.
                if nombre:
                    cerca = [c for c in _nom.parecidos(nombre, 4) if c != nombre]
                    ns = nombre.rsplit(".", 1)[0] if "." in nombre else ""
                    intro = "`%s` no existe en Mathlib" % nombre
                    if ns and _nom.existe_namespace(ns):
                        intro += (" —el namespace `%s` si, pero no declara ese "
                                  "nombre—" % ns)
                    if cerca:
                        return ("%s. Lo mas parecido que si existe: %s. "
                                "Comprueba cual es el que sirve; son "
                                "candidatos por parecido de nombre, no una "
                                "respuesta."
                                % (intro, ", ".join("`%s`" % c for c in cerca)))
                    return intro + ". Usa `exact?` o busca el lema real."
            except Exception:                                   # noqa: BLE001
                logger.debug("no se pudo comprobar el nombre en el indice",
                             exc_info=True)

        # LA NOTACION DE PUNTO SE RESUELVE POR EL TIPO, y el indice sabe
        # donde vive el campo de verdad.
        #
        # Caso real, consulta «demuestra el teorema de compacidad»: el modelo
        # escribio `T0.IsSatisfiable` con `T0 : L.Sentence -> Prop`, Lean
        # contesto «Invalid field IsSatisfiable: the environment does not
        # contain Function.IsSatisfiable» y este metodo respondia «revisa la
        # sintaxis y los imports», que no dice nada. El indice, preguntado,
        # devuelve `FirstOrder.Language.Theory.IsSatisfiable` — que es
        # exactamente lo que faltaba saber, y ademas explica el fallo: el
        # termino tiene el tipo equivocado, no el nombre.
        #
        # Importa el doble porque esta pista no va solo al alumno: es la que
        # `_revisar_con_lean` le devuelve al modelo para que repare.
        if "invalid field" in low:
            try:
                from nucleo.lean import nombres as _nom
                _mc = re.search(r"invalid field\s+['`]?([A-Za-z_][\w']*)",
                                error or "", re.I)
                campo = _mc.group(1) if _mc else ""
                _mt = re.search(r"of type\s+(.+?)\s*$", error or "",
                                re.I | re.M)
                # Lean 4.29 pone el tipo y el nombre entre comillas invertidas
                tipo = (_mt.group(1).strip().rstrip(".").strip("`").strip()
                        if _mt else "")
                _mn = re.search(r"does not contain\s+['`]?([\w.']+)",
                                error or "", re.I)
                buscado = _mn.group(1).strip("`") if _mn else ""
                _me = re.search(r"from an expression\s+(.+?)\s+of type",
                                error or "", re.I | re.S)
                termino = " ".join(_me.group(1).split()) if _me else ""
                # TODOS los que tienen ese campo, con el que encaja con el TIPO
                # delante.
                #
                # Antes se tomaban los cuatro primeros de `parecidos` y se daba
                # el primero como LA respuesta, en el orden del fichero del
                # indice. Consulta «teorema espectral» (15-10-2026): para
                # `A.IsSymm` con `A : Fin n → Fin n → ℝ` salia `SetRel.IsSymm`
                # —relaciones— y no `Matrix.IsSymm`, y esa es la pista que
                # `_revisar_con_lean` le devuelve al modelo: la reparacion salio
                # por el camino equivocado, y la «Correccion automatica» de
                # encima decia lo contrario.
                reales = _nom.con_nombre_corto(campo) if campo else []
                if campo and reales:
                    reales, motivo, sugerido = _nom.ordenar_por_tipo(reales, tipo)

                    def _donde(c):
                        m = _nom.modulo_de(c)
                        return "`%s`%s" % (c, " (en `%s`)" % m if m else "")

                    extra = (" El término es de tipo `%s`, y por eso `.%s` se "
                             "busca como `%s`." % (tipo, campo, buscado)
                             if tipo and buscado else "")
                    cabeza = ("la notación de punto se resuelve por el TIPO del "
                              "término, no por el nombre del campo.%s" % extra)
                    if motivo:
                        simple = re.fullmatch(r"[\w.'↑]+", termino or "")
                        aplicado = ("`%s %s`" % (reales[0], termino if simple
                                                  else "(%s)" % termino)
                                    if termino and len(termino) <= 40
                                    else "el nombre completo")
                        otros = reales[1:4]
                        cola = (" Con ese campo hay también %s, para otros "
                                "tipos." % ", ".join("`%s`" % c for c in otros)
                                if otros else "")
                        # PRIMERO EL IMPORT. El mismo mensaje sale con el
                        # termino ya declarado `Matrix …`: si el modulo del
                        # campo no esta, Lean despliega `Matrix` a funciones
                        # y busca en `Function` (comprobado, 15-10-2026).
                        mod = _nom.modulo_de(reales[0])
                        falta = (" Si el término ya es %s, lo que falta es "
                                 "`import %s`: sin ese módulo Lean no encuentra "
                                 "el campo, despliega el tipo a funciones y lo "
                                 "busca en `Function`. Si no lo es,"
                                 % ("una matriz" if sugerido.startswith("Matrix")
                                    else "un conjunto", mod)
                                 if mod else "")
                        return ("%s Y %s, así que el campo que encaja es %s.%s "
                                "declara el término como `%s`, o escribe %s.%s"
                                % (cabeza, motivo, _donde(reales[0]), falta,
                                   sugerido, aplicado, cola))
                    if len(reales) == 1:
                        return ("%s `%s` SÍ existe en Mathlib, como %s: o el "
                                "término tiene que ser de ese tipo, o hay que "
                                "escribir el nombre completo."
                                % (cabeza, campo, _donde(reales[0])))
                    return ("%s `%s` SÍ existe en Mathlib, en %d tipos "
                            "distintos: %s. El que sirve es el del tipo que "
                            "querías para el término: decláralo de ese tipo, o "
                            "escribe el nombre completo. El parecido de nombre "
                            "no decide cuál."
                            % (cabeza, campo, len(reales),
                               ", ".join(_donde(c) for c in reales[:5])))
                if campo:
                    return ("`.%s` no se puede proyectar de ese término: la "
                            "notación de punto se resuelve por su TIPO, y ese "
                            "tipo no declara el campo. Comprueba el tipo del "
                            "término antes que el nombre." % campo)
            except Exception:                                   # noqa: BLE001
                logger.debug("no se pudo diagnosticar el campo", exc_info=True)

        return next(
            (h for k, h in self._LEAN_HINTS.items() if k in low),
            "revisa la sintaxis Lean 4 y los imports de Mathlib.",
        )

    #: Una consulta de cada N intenta llenar un hueco. Cada intento cuesta una
    #: llamada al LLM mas una verificacion de Lean (~20 s), asi que no puede ir
    #: en todas: la respuesta del usuario ya se envio, pero el proceso sigue
    #: ocupado y la siguiente consulta esperaria.
    _CADA_CUANTAS_INTERACCIONES_LLENAR = 5

    async def _intentar_llenar_hueco(self) -> None:
        """
        Intenta convertir UN hueco conceptual en conocimiento verificado.

        Se ejecuta despues de responder, con el mismo criterio que la
        complexificacion: la consulta actual se resuelve sobre un grafo estable
        y los cambios benefician a las siguientes.

        Elige el hueco con mas co-conos: es donde mas cotas superiores hay sin
        una minima, o sea donde mas evidente resulta que falta el concepto.

        Nunca bloquea ni propaga: si el LLM no lo reconoce, si Lean lo rechaza o
        si el nodo no resulta ser el colimite, el hueco simplemente sigue
        abierto. Eso es un resultado honesto, no un error.
        """
        if not self._concept_gaps:
            return
        self._interacciones_desde_llenado = getattr(
            self, "_interacciones_desde_llenado", 0
        ) + 1
        if self._interacciones_desde_llenado < self._CADA_CUANTAS_INTERACCIONES_LLENAR:
            return
        self._interacciones_desde_llenado = 0

        # Sin LLM no hay concepto que proponer; no gastar el turno.
        if self._llm is None or self._llm.is_demo:
            return

        intentados = getattr(self, "_huecos_intentados", None)
        if intentados is None:
            intentados = self._huecos_intentados = set()

        pendientes = [
            g for g in self._concept_gaps
            if frozenset(g.component_ids) not in intentados
        ]
        if not pendientes:
            return

        gap = max(pendientes, key=lambda g: g.n_cocones)
        intentados.add(frozenset(gap.component_ids))

        try:
            res = await self.llenar_hueco_conceptual(gap)
        except Exception as e:
            logger.debug(f"_intentar_llenar_hueco: {type(e).__name__}: {e}")
            return

        if res.get("ok"):
            # El grafo cambio: el hueco dejo de serlo y puede haber colimites
            # nuevos. Se recalcula el orden de complejidad.
            self._concept_gaps = [
                g for g in self._concept_gaps
                if frozenset(g.component_ids) != frozenset(gap.component_ids)
            ]
            try:
                from nucleo.graph.complexity import compute_complexity_order
                cn = compute_complexity_order(self._graph, self._colimit_builder)
                self._graph.apply_complexity_order(cn)
            except Exception as e:
                logger.debug(f"recalculo de cn tras llenar hueco: {e}")
            logger.info(
                f"Hueco cerrado: {res['skill_id']} ('{res['nombre']}'), "
                f"quedan {len(self._concept_gaps)}"
            )
        else:
            logger.info(f"Hueco no cerrado: {res.get('motivo', '')}")

    def _log_motivo_demo(self, compuerta: str) -> None:
        """
        Registra POR QUE se entro en modo demo.

        Sin esto, una respuesta de demo con la clave puesta es indepurable: el
        usuario ve la plantilla y no hay forma de saber si fallo el proveedor,
        la clave, la variable de entorno o el paquete. Solo se registran
        LONGITUDES y nombres de clase — nunca el valor de la clave.
        """
        import os as _os
        try:
            cfg = self._llm.config
            env_name = self._llm._ENV_KEYS.get(cfg.provider, "")
            logger.warning(
                "MODO DEMO por '%s': provider=%s model=%s "
                "config.api_key_len=%d env[%s]_len=%d cliente=%s",
                compuerta,
                getattr(cfg.provider, "name", cfg.provider),
                cfg.model,
                len(cfg.api_key or ""),
                env_name or "-",
                len(_os.environ.get(env_name, "")) if env_name else 0,
                type(self._llm._get_client()).__name__,
            )
        except Exception as e:
            logger.warning("MODO DEMO por '%s' (diagnostico fallo: %s)", compuerta, e)

    #: Reglas de rol del traductor. Sin ellas el modelo respondia como un
    #: asistente suelto: "No tengo un compilador de Lean conectado en esta
    #: conversacion", "si quieres puedo mostrarte una prueba manual". Las dos
    #: frases son falsas y desmontan la arquitectura: Lean ESTA conectado, ya
    #: se ejecuto, y su veredicto es lo que se le pasa en Estado. El modelo no
    #: decide si algo esta verificado ni tiene un turno siguiente que ofrecer.
    def _idioma_de_salida(self) -> str:
        """En qué idioma tiene que salir la respuesta.

        La pregunta se traduce al inglés en la frontera para que el grafo, los
        ejemplos y Lean trabajen en un solo idioma. La RESPUESTA no: sale en el
        idioma en que el alumno preguntó.
        """
        if getattr(self, "_respuesta_en_espanol", False):
            return ("Responde SIEMPRE en español, aunque el enunciado de arriba "
                    "esté en inglés: la pregunta se tradujo para procesarla y "
                    "el alumno escribe en español.")
        return "Responde en el mismo idioma que el usuario."

    _REGLAS_TRADUCTOR = (
        "REGLAS DE TU ROL (obligatorias):\n"
        "- Lean 4 con Mathlib YA SE EJECUTO sobre el codigo de abajo. El campo "
        "Estado es su veredicto real, no una suposicion.\n"
        "- NUNCA digas que no tienes Lean, que no puedes compilar o verificar "
        "en esta conversacion, ni que el codigo deberia tipar: ya se sabe si "
        "tipa, lo dice el Estado.\n"
        "- Si el Estado dice que Lean NO verifico, dilo con claridad y explica "
        "el porque a partir del error. No lo presentes como si estuviera bien.\n"
        "- No ofrezcas alternativas ni preguntes si el usuario quiere algo mas. "
        "Tu salida es la respuesta final.\n"
        "- No hables de ti ni de tus capacidades. Habla de las matematicas.\n"
        # LO QUE SE PIDE ES LA DEMOSTRACION, NO EL PARTE DEL VERIFICADOR.
        #
        # Sobre «todo espacio vectorial tiene una base» el sistema devolvio
        # media respuesta explicando `obtain` y `exact` —la fontaneria— y la
        # demostracion de verdad (Zorn, cadenas, elemento maximal) quedaba
        # tercera. Lean es el respaldo de la respuesta, no su tema.
        "- LO QUE SE PIDE ES LA DEMOSTRACION MATEMATICA. Las tacticas de Lean "
        "—`obtain`, `exact`, `simp`— son fontaneria: van al final y en dos "
        "lineas. Nadie pregunta que hizo el verificador.\n"
        "- Si la prueba se apoya en un lema de Mathlib, EL CONTENIDO ES EL DEL "
        "LEMA. Demuestra lo que ese lema afirma; no describas la linea que lo "
        "invoca.\n\n"
    )

    async def _revisar_con_lean(
        self,
        lean_code: str,
        result: "LeanResult",
        formalize_prompt: str,
        lean_system: str,
        context: dict,
        max_rondas: int = 2,
    ) -> tuple[str, "LeanResult", int]:
        """
        Bucle de revision: realimenta el veredicto de Lean al generador.

        Este es el eslabon que faltaba respecto a un lazo generador-verificador
        clasico (Aletheia y similares): el sistema YA calculaba el diagnostico
        —tipo de error, mensaje de Lean, sugerencia de tactica— pero solo lo
        imprimia para el usuario. Nunca volvia al LLM, asi que un rechazo de
        Lean por `type mismatch` o `tactic failed` terminaba el intento.

        Triaje por severidad, sobre el VEREDICTO de Lean (no sobre una regex):

          SUCCESS / SORRY   -> no se toca (SORRY lo cubre SolverCascade)
          ERROR mecanico    -> ya lo intento repair_imports antes de llegar aqui
          ERROR semantico   -> REGENERAR con el error como contexto

        Solo se acepta la revision si MEJORA, con el mismo criterio que
        repair_imports: nunca se sustituye un resultado por otro peor.

        Args:
            max_rondas: cota dura. Cada ronda cuesta una llamada al LLM mas una
                verificacion de Lean (~20 s), asi que 2 es el limite util.

        Returns:
            (codigo, resultado, rondas_usadas) — el mejor par obtenido.
        """
        if result.status != LeanResultStatus.ERROR:
            return lean_code, result, 0

        mejor_code, mejor_res = lean_code, result

        # RONDAS QUE DE VERDAD SE EJECUTAN, no las que se aceptan.
        #
        # Esto devolvia `0 if mejor_res is result else max_rondas`, y las dos
        # mitades eran falsas. Si la revision corria dos rondas y ninguna
        # mejoraba, devolvia 0 —indistinguible de no haber corrido— y la frase
        # que se le enseña al alumno, «Tras N ronda(s) de revision», DESAPARECIA
        # justo en el caso para el que existe: se le dice que Lean fallo y se le
        # oculta que el sistema intento arreglarlo dos veces, con dos llamadas
        # al modelo y dos compilaciones detras. Y al reves, una mejora en la
        # ronda 1 se reportaba como 2.
        #
        # Me lo comi yo leyendo la bateria: vi `rondas 0` y concluí que el bucle
        # no habia corrido. El instrumento mentia sobre su propio esfuerzo.
        hechas = 0

        for ronda in range(1, max_rondas + 1):
            errores = mejor_res.error_messages or []
            primero = (mejor_res.get_first_error() or "").strip()
            if not primero:
                break

            pista = self._lean_hint(primero)
            bloque_errores = "\n".join(f"  - {e.strip()[:300]}" for e in errores[:4])

            # LOS ENUNCIADOS REALES DE LO QUE EL CODIGO USA.
            #
            # La revision le repetia al modelo el error y le pedia que lo
            # arreglase, y el modelo fallaba dos rondas seguidas porque el
            # error no le decia lo unico que le faltaba: QUE FORMA TIENE el
            # lema que estaba usando.
            #
            # Caso real: escribio `exists (i : Type _), Nonempty (Basis i K V)`
            # y `exact <s, <hs>>` sobre `Module.Basis.exists_basis`, cuyo
            # enunciado es `exists s : Set V, Nonempty (Basis s K V)`. Con esa
            # linea delante los dos defectos son evidentes —el indice es un
            # `Set V`, no un `Type _`, y `hs` YA es un `Nonempty`—; sin ella
            # el modelo adivina la forma y la revision solo le confirma que se
            # equivoco.
            #
            # Es la tercera vez en esta misma consulta que el arreglo consiste
            # en pasar un dato que el sistema YA TENIA: primero el modulo,
            # luego la clase, ahora el enunciado.
            bloque_firmas = ""
            try:
                from nucleo.lean import nombres as _nom
                candidatos = set(re.findall(
                    r"\b[A-Z][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_']*)+",
                    mejor_code))
                firmas = _nom.enunciados_de(candidatos)
                # LA FIRMA DEL INDICE NO ES LA FIRMA ENTERA. Se lee del fuente,
                # y los argumentos que pone un `variable` de la seccion no
                # salen: en una muestra de 3 000, 1 203 firmas usan alguno.
                # Presentarla como «la firma REAL» hizo que el modelo creyera
                # que `Lagrange.eval_interpolate_at_node` no tenia el argumento
                # explicito `r` y estropeara una prueba a la que le faltaba
                # solo eso (18-10-2026). Se dice lo que falta, y que el error
                # de Lean manda sobre el orden de los argumentos.
                def _linea_firma(nombre, firma):
                    linea = "  %s %s" % (nombre, firma)
                    sueltas = _nom.variables_sin_ligar(firma)
                    if sueltas:
                        linea += ("\n      (also takes section variables this "
                                  "line omits: %s — implicit or EXPLICIT; "
                                  "explicit ones come BEFORE the arguments "
                                  "shown)" % ", ".join(sueltas))
                    return linea
                if firmas:
                    bloque_firmas = (
                        "\nSignatures of the Mathlib names your code uses, as "
                        "declared in the source:\n"
                        + "\n".join(_linea_firma(k, v)
                                    for k, v in sorted(firmas.items())[:8])
                        + "\nIf your proof assumed a different shape, that is "
                          "likely the error. Where a line omits section "
                          "variables, Lean's error says which argument it "
                          "expected: follow it.\n")
            except Exception:
                logger.debug("sin firmas para la revision", exc_info=True)

            revise_prompt = (
                f"{formalize_prompt}\n\n"
                "─────────────────────────────────────────────\n"
                f"ATTEMPT {ronda}: Lean 4 REJECTED your previous code.\n\n"
                "Code you sent:\n"
                f"```lean\n{mejor_code}\n```\n\n"
                "Exact errors Lean returned:\n"
                f"{bloque_errores}\n"
                f"{bloque_firmas}\n"
                f"Diagnosis: {pista}\n\n"
                "Fix it. Instructions:\n"
                "- Fix EXACTLY the listed errors; do not rewrite what already worked.\n"
                "- If a lemma does not exist under that name, use another Mathlib one or "
                "leave `sorry`.\n"
                "- `sorry` is preferable to an invented lemma: a `sorry` is detected, "
                "a false name makes the whole file fail.\n"
                "- If the error mentions an unknown identifier, the usual cause is a missing "
                "namespace: `Basis` is `Module.Basis`. Qualify it or `open` the namespace.\n"
                "- If the error is a universe mismatch, do not patch the proof: fix the "
                "STATEMENT, replacing `Type _` with the ambient universe.\n"
                "- Return ONLY the corrected Lean 4 block, complete and self-contained."
            )

            # SIN HISTORIAL, COMO FORMALIZAR Y TRADUCIR. El arreglo del
            # 31-08-2026 se salto esta llamada, y cada ronda mandaba el chat
            # entero de la sesion: las formalizaciones de todas las consultas
            # anteriores. En la tanda A del banco (26-10-2026) una consulta con
            # reparacion costaba $0,007 en la decima y $0,077 en la 62, y su
            # revisor leia el texto de las otras 61.
            try:
                gen = await self._llm.generate(
                    revise_prompt, system=lean_system, context=context,
                    sin_historial=True,
                )
            except Exception as e:
                logger.debug(f"_revisar_con_lean: fallo del LLM en ronda {ronda}: {e}")
                break

            code_n = self._extract_lean_code(gen.content) or gen.content.strip()
            if not code_n or code_n == mejor_code:
                break

            res_n = await self._lean.check_code(code_n)
            code_n, res_n, _ = await self._reparar_imports(code_n, res_n)
            hechas = ronda

            # NO es el criterio de `_mejora_de_la_reparacion`, aunque aqui
            # decia que si. Alli el codigo es el mismo con mas imports, y un
            # nombre que desaparece esta resuelto; aqui lo reescribio el modelo
            # y puede haberlo borrado. Se acepta solo con MENOS errores o si
            # compila. Que un empate deje correr la segunda ronda es una
            # decision pendiente: medirlo cuesta API (teorema espectral,
            # 23-10-2026: «7 -> 7 errores, descartada»).
            mejora = (
                res_n.status in (LeanResultStatus.SUCCESS, LeanResultStatus.SORRY)
                or len(res_n.error_messages) < len(mejor_res.error_messages)
            )
            logger.info(
                f"_revisar_con_lean ronda {ronda}: "
                f"{mejor_res.status.name} -> {res_n.status.name} "
                f"({len(mejor_res.error_messages)} -> {len(res_n.error_messages)} errores), "
                f"{'aceptada' if mejora else 'descartada'}"
            )
            if not mejora:
                break

            mejor_code, mejor_res = code_n, res_n
            if mejor_res.status != LeanResultStatus.ERROR:
                return mejor_code, mejor_res, hechas

        return mejor_code, mejor_res, hechas


    # =========================================================================
    # COMPLEXIFICACION QUE PRODUCE CONOCIMIENTO
    # =========================================================================

    async def llenar_hueco_conceptual(self, gap) -> dict:
        """
        Llena un hueco conceptual con un concepto matematico REAL.

        Un ConceptGap es un patron con co-conos pero sin co-cono limite: existen
        cotas superiores de las componentes pero ninguna es minimal, asi que el
        colimite no existe en G_n. Falta el concepto que las unifica.

        Ciclo (esto es lo que convierte la complexificacion en conocimiento en
        vez de topologia):

          1. El LLM PROPONE el concepto: nombre, definicion y su enunciado en
             Lean 4. No inventa un nodo "A + B" — nombra la matematica que
             realmente unifica las componentes.
          2. Lean VERIFICA que el concepto existe en Mathlib o que la definicion
             tipa. Si no verifica, no entra: el hueco sigue abierto, y eso es un
             resultado honesto.
          3. El nodo entra CON CONTENIDO (definicion + codigo Lean verificado) y
             con los morfismos DEPENDENCY del co-cono desde cada componente.
          4. Se RE-TESTEA el colimite con find_colimit. Si el nodo nuevo no
             resulta ser el co-cono limite, se REVIERTE: la propiedad universal
             es un test, y un nodo que no la cumple no se queda "por si acaso".

        Returns:
            dict con ok, motivo, skill_id, nombre, lean_code, lean_status.
        """
        from nucleo.graph.complexity import find_colimit
        from nucleo.llm.client import LLMClient as _LLMC, DemoLLMClient as _Demo
        from nucleo.types import Skill as _Skill, MorphismType as _MT
        import re

        comps = list(gap.component_ids)
        nombres = [
            (self._graph.get_skill(c).name if self._graph.get_skill(c) else c)
            for c in comps
        ]
        res = {
            "ok": False, "motivo": "", "skill_id": None, "nombre": None,
            "lean_code": None, "lean_status": None, "componentes": comps,
        }

        if self._llm is None or self._llm.is_demo or isinstance(
            self._llm._get_client(), _Demo
        ):
            res["motivo"] = "sin API key: el concepto lo debe proponer el LLM"
            return res

        # -- Paso 1: el LLM propone el concepto --------------------------------
        lineas = [
            "En un grafo de conocimiento matematico, estas areas forman un "
            "patron sin concepto unificador registrado:",
            "",
        ]
        lineas += [f"  - {n}" for n in nombres]
        lineas += [
            "",
            "Nombra la teoria matematica ESTABLECIDA que las unifica: la que un "
            "matematico reconoceria como el lugar donde estas areas convergen. "
            "Debe ser un area real y estandar, no un nombre inventado ni una "
            "yuxtaposicion de las anteriores.",
            "",
            "Responde EXACTAMENTE en este formato, sin nada mas:",
            "NOMBRE: <nombre del area>",
            "ID: <identificador-en-kebab-case>",
            "DEFINICION: <una frase: que estudia y por que unifica a las anteriores>",
            "LEAN:",
            "```lean",
            "<imports de Mathlib y un #check de una definicion central del area>",
            "```",
            "",
            "Si NO existe una teoria establecida que las unifique, responde "
            "unicamente: NINGUNA",
        ]
        prompt = "\n".join(lineas)

        # Sin historial: en la app esto corre cada cinco consultas, y se
        # llevaba el chat entero, como la revision (ver `_revisar_con_lean`).
        try:
            gen = await self._llm.generate(prompt, system=_LLMC.LEAN_SYSTEM_PROMPT,
                                           sin_historial=True)
        except Exception as e:
            res["motivo"] = f"fallo del LLM: {e}"
            return res

        texto = gen.content.strip()
        if "NINGUNA" in texto[:40].upper():
            res["motivo"] = "el LLM no reconoce una teoria establecida que unifique"
            return res

        def _campo(clave: str) -> str:
            m = re.search(r"^" + clave + r":\s*(.+)$", texto, re.MULTILINE)
            return m.group(1).strip() if m else ""

        nombre = _campo("NOMBRE")
        sid = _campo("ID").lower().replace(" ", "-")
        definicion = _campo("DEFINICION")
        lean_code = self._extract_lean_code(texto)

        if not (nombre and sid and lean_code):
            res["motivo"] = "respuesta del LLM incompleta (falta NOMBRE/ID/LEAN)"
            return res
        if self._graph.get_skill(sid) is not None:
            res["motivo"] = f"el skill '{sid}' ya existe en el grafo"
            return res

        res["nombre"] = nombre
        res["lean_code"] = lean_code

        # -- Paso 2: Lean verifica --------------------------------------------
        # (un concepto nuevo es una definición, no una prueba)
        try:
            lean_res = await self._lean.check_code(lean_code, exigir_teorema=False)
        except Exception as e:
            res["motivo"] = f"fallo al verificar con Lean: {e}"
            return res

        res["lean_status"] = lean_res.status.name
        if lean_res.status not in (
            LeanResultStatus.SUCCESS, LeanResultStatus.SORRY
        ):
            primer = (lean_res.get_first_error() or "")[:120]
            res["motivo"] = (
                f"Lean rechazo el concepto ({lean_res.status.name}): {primer}. "
                "El hueco sigue abierto."
            )
            return res

        # -- Paso 3: el nodo entra CON CONTENIDO ------------------------------
        try:
            pilar = self._dominant_pillar(comps)
        except Exception:
            pilar = None
        max_cn = max(
            (self._graph.get_skill(c).cn for c in comps if self._graph.get_skill(c)),
            default=0,
        )
        max_lv = max(
            (self._graph.get_skill(c).level for c in comps if self._graph.get_skill(c)),
            default=0,
        )

        nuevo = _Skill(
            id=sid,
            name=nombre,
            description=definicion or ("Concepto que unifica " + ", ".join(nombres)),
            pillar=pilar,
            level=max_lv,
            cn=max_cn + 1,
            pattern_ids=list(comps),
            content={"lean_code": lean_code, "lean_status": lean_res.status.name},
            metadata={
                "origen": "hueco_conceptual",
                "componentes": list(comps),
                "verificado_por_lean": True,
            },
        )
        self._graph.add_skill(nuevo)
        for c in comps:
            self._graph.add_morphism(
                c, sid, morphism_type=_MT.DEPENDENCY, weight=1.0,
                metadata={"is_cocone": True, "origen": "hueco_conceptual"},
            )

        # -- Paso 4: re-testear el colimite; si no lo es, revertir -------------
        apex = find_colimit(comps, self._graph, self._colimit_builder)
        if apex != sid:
            self._graph.remove_skill(sid)
            res["motivo"] = (
                f"'{nombre}' verifico en Lean pero NO resulta ser el co-cono "
                f"limite del patron (find_colimit dio {apex!r}). Revertido: la "
                "propiedad universal es un test, no una concesion."
            )
            return res

        res["ok"] = True
        res["skill_id"] = sid
        res["motivo"] = f"'{nombre}' verificado por Lean y confirmado como colimite"
        logger.info(
            f"Hueco llenado: {sorted(comps)} -> {sid} ('{nombre}'), "
            f"lean={lean_res.status.name}, cn={nuevo.cn}"
        )
        return res

    #: El bloque de código de la respuesta del modelo.
    #:
    #: LA ETIQUETA SE CONSUME ENTERA, hasta el salto de línea. La versión
    #: anterior hacía `text.find("```lean") + 7`, y 7 son exactamente las
    #: letras de «```lean», así que con la etiqueta más habitual
    #:
    #:     ```lean4
    #:
    #: el corte caía DETRÁS de `lean` y el `4` entraba en el código como una
    #: línea suelta. Lean respondía «unexpected token; expected command» y
    #: parecía culpa del modelo. Con `lean 4` pasaba igual, y con `Lean4` —L
    #: mayúscula— no encontraba el bloque y devolvía LA PROSA ENTERA como
    #: código, que se mandaba al verificador.
    #:
    #: Y el prompt dice «write ONE Lean 4 code block», con lo que `lean4` es la
    #: etiqueta más probable de todas.
    _BLOQUE_LEAN = re.compile(
        r"```[ \t]*lean[ \t]*[0-9]*[^\n]*\n(.*?)(?:```|\Z)", re.S | re.I)
    _BLOQUE_CUALQUIERA = re.compile(r"```[^\n]*\n(.*?)(?:```|\Z)", re.S)

    def _extract_lean_code(self, text: str) -> str:
        """Extraer codigo Lean del texto.

        Se prefiere un bloque etiquetado como Lean; si no, cualquier bloque; y
        sólo si no hay ninguno se devuelve el texto tal cual. Esa última rama
        es la peligrosa —manda la prosa al verificador— así que va la última.
        """
        if not text:
            return ""
        m = self._BLOQUE_LEAN.search(text)
        if m:
            return m.group(1).strip()
        m = self._BLOQUE_CUALQUIERA.search(text)
        if m:
            return m.group(1).strip()
        return text.strip()

    def _evaluate_result(
        self,
        accion: ActionType,
        response: NucleoResponse
    ) -> float:
        """
        Valor de exito de la respuesta, en [-1, 1].
        """
        if accion == ActionType.RESPONSE:
            return 0.5 if len(response.content) > 50 else 0.1

        elif accion == ActionType.ASSIST:
            if response.lean_result and response.lean_result.is_success:
                return 1.0
            elif response.lean_result:
                return 0.3
            else:
                return 0.5

        return 0.0

    def _record_experience(
        self,
        input_text: str,
        accion: ActionType,
        success: float,
    ) -> None:
        """
        Registrar experiencia en memoria MES (Teorema 9.9).

        Enriquecimiento monotono: la memoria solo crece. El registro lleva la
        ACCION; hasta el 22-10-2026 llevaba el co-regulador que la decidio, que
        era siempre el tactico (`query-tactical`).
        """
        if not self._memory:
            return

        record = ExperienceRecord(
            pattern_id=f"query-{accion.name.lower()}",
            success_value=max(-1.0, min(1.0, success)),
        )
        self._memory.add_record(record)

        # Guardar ID del último registro para retroactive feedback
        self._last_experience_id = record.id
        self._last_action_type   = accion

        # Intentar formar E-concepto. La memoria sigue etiquetando sus
        # E-conceptos por tipo de co-regulador; es otra pieza, sin tocar.
        self._memory.try_form_concept(record.pattern_id, CoRegulatorType.TACTICAL)

        # Aprender procedimiento si fue exitoso
        if success > 0.3:
            self._memory.learn_procedure(
                record.pattern_id,
                [accion.name],
                success=(success > 0.5),
                query_text=input_text,
            )

    def report_lean_result(
        self,
        query: str,
        tactic: str,
        lean_result: str,
        reward: float,
    ) -> None:
        """Reporta el resultado de Lean al sistema multi-agente (MES Bridge).

        Debe llamarse tras cada verificación Lean para que los agentes
        aprendan de las soluciones exitosas y detecten convergencias.

        Args:
            query:       Texto del problema
            tactic:      Táctica Lean usada
            lean_result: "success" | "partial" | "failed"
            reward:      Recompensa (0.0 - 1.0)
        """
        if self._multi_agent_orchestrator is None:
            return
        try:
            self._multi_agent_orchestrator.record_solution(
                query=query,
                tactic=tactic,
                lean_result=lean_result,
                reward=reward,
            )
        except Exception as e:
            logger.debug(f"report_lean_result error: {e}")

    def set_multi_agent_orchestrator(self, orchestrator=None) -> None:
        """
        Conecta el MultiAgentOrchestrator al Nucleo.

        Cuando está activo, las consultas matemáticas se enrutan al agente
        especializado de su categoría (algebra, geometry, etc.) en vez de
        usar el agente monolítico global.

        Args:
            orchestrator: instancia de MultiAgentOrchestrator,
                          o None para crear uno por defecto.
        """
        if orchestrator is None:
            try:
                from nucleo.multi_agent import MultiAgentOrchestrator
                orchestrator = MultiAgentOrchestrator(
                    lazy=True,
                    pattern_manager=self._pattern_manager,
                    colimit_builder=self._colimit_builder,
                    skill_graph=self._graph,
                )
            except ImportError:
                logger.warning("MultiAgentOrchestrator no disponible")
                return
        else:
            # Inyectar MES del Nucleo en el bridge existente
            if hasattr(orchestrator, "mes_bridge") and orchestrator.mes_bridge is not None:
                orchestrator.mes_bridge.pattern_manager = self._pattern_manager
                orchestrator.mes_bridge.colimit_builder = self._colimit_builder
                orchestrator.mes_bridge.skill_graph = self._graph

        self._multi_agent_orchestrator = orchestrator
        orchestrator._nucleo = self
        logger.info("MultiAgentOrchestrator integrado con Nucleo (MES Bridge conectado)")

    def get_specialized_agent(self, query: str):
        """Retorna el agente especializado para la categoría de query, o None."""
        if self._multi_agent_orchestrator is None:
            return None, None
        try:
            category, agent = self._multi_agent_orchestrator.route(query)
            return category, agent
        except Exception as e:
            logger.warning(f"Error al enrutar query: {e}")
            return None, None

    def set_consultores_mode(self, n_candidates: int = 3) -> None:
        """
        Activar el módulo Consultores Avanzados.

        Reutiliza los mismos LLMClient, LeanClient, PatternManager y
        MESMemory ya instanciados. Requiere que initialize() haya sido
        llamado previamente.

        Args:
            n_candidates: Número de candidatos a generar (mínimo 1).
        """
        if not self._initialized:
            raise RuntimeError(
                "Nucleo no inicializado — llama initialize() primero."
            )
        from nucleo.consultores.orchestrator import ConsultoresModule
        self._consultores = ConsultoresModule(
            llm_client=self._llm,
            lean_client=self._lean,
            pattern_manager=self._pattern_manager,
            memory=self._memory,
            n_candidates=max(1, n_candidates),
        )
        logger.info(
            "Consultores Avanzados activado (n_candidates=%d)", n_candidates
        )

    def disable_consultores_mode(self) -> None:
        """Desactivar el módulo Consultores Avanzados."""
        self._consultores = None
        logger.info("Consultores Avanzados desactivado")

    @property
    def consultores_active(self) -> bool:
        """True si el módulo Consultores Avanzados está activo."""
        return self._consultores is not None

    def reconfigure_llm(
        self,
        provider: str,
        model: str,
        api_key: str,
        max_tokens: int = 1024,
    ) -> None:
        """
        Cambiar proveedor LLM en caliente.

        Llamado desde Streamlit antes de cada process_sync() para usar
        el proveedor/modelo/key seleccionados por el usuario en la UI.
        """
        from nucleo.llm.client import LLMProvider, LLMConfig
        try:
            prov = LLMProvider(provider)
        except ValueError:
            # CAER A DEMO EN SILENCIO CON LA CLAVE PUESTA ES INDEPURABLE.
            #
            # Los valores del enum son minusculas (`anthropic`); pasar
            # `"Anthropic"` —el nombre que se ensena en la interfaz— lanza
            # ValueError y el sistema se iba a modo demo sin decir nada, con
            # una clave de 108 caracteres delante. El sintoma es el mismo que
            # el de no tener clave, asi que el rato se pierde buscando en el
            # sitio equivocado.
            if api_key:
                logger.warning(
                    "proveedor %r desconocido y hay clave de %d caracteres: "
                    "se cae a modo DEMO. Los valores validos son %s",
                    provider, len(api_key),
                    ", ".join(repr(p.value) for p in LLMProvider))
            prov = LLMProvider.DEMO

        if self._llm is not None:
            self._llm.reconfigure(prov, model, api_key, max_tokens)
        else:
            self._llm = LLMClient(LLMConfig(
                provider=prov,
                model=model,
                api_key=api_key,
                max_tokens=max_tokens,
            ))

    def sync_conversation(self, history: list) -> None:
        """
        Sincronizar la conversacion interna del LLM con el historial de Streamlit.

        Llamado desde app.py antes de process_sync() para que el LLM tenga
        el contexto correcto de la sesion actual. Solo conserva los ultimos
        N turnos para evitar exceder limites de tokens.

        Args:
            history: Lista de items {"q": str, "a": str} ordenados del mas reciente
                     al mas antiguo (como en session_state.history).
        """
        if self._llm is None:
            return
        from nucleo.llm.client import LLMMessage, LLMRole
        # Tomar los ultimos 5 turnos (10 mensajes: 5 user + 5 assistant)
        recent = list(reversed(history))[-5:]
        self._llm._conversation.clear()
        for item in recent:
            self._llm._conversation.append(LLMMessage(LLMRole.USER, item["q"]))
            self._llm._conversation.append(LLMMessage(LLMRole.ASSISTANT, item["a"]))

    def apply_feedback(self, score: float) -> None:
        """
        Aplicar feedback explícito del usuario a la última interacción.

        score > 0  →  respuesta fue útil (👍)
        score < 0  →  respuesta no fue útil (👎)

        Actualiza el registro en MESMemory y lanza un PPO update adicional
        con la recompensa real.
        """
        if not self._memory or not self._last_experience_id:
            return

        score = max(-1.0, min(1.0, score))

        # Actualizar registro en memoria
        record = self._memory.get_record(self._last_experience_id)
        if record:
            record.success_value = score
            logger.info(
                f"Feedback aplicado al registro {self._last_experience_id}: {score:+.1f}"
            )

    def evaluate_answer(
        self,
        prediction: str,
        reference: str,
        extract_answers: bool = True,
    ) -> EvaluationResult:
        """
        Verificar si una respuesta matematica es correcta.

        Usa MathEvaluator: extrae \\boxed{}, compara numerico/simbolico.

        Args:
            prediction: Respuesta generada (puede contener \\boxed{...})
            reference:  Respuesta de referencia
            extract_answers: Si extraer la respuesta del texto completo

        Returns:
            EvaluationResult con is_correct, match_type y detalles
        """
        return self._evaluator.evaluate(prediction, reference, extract_answers)

    async def demostrar(self, enunciado: str) -> "NucleoResponse":
        """Formaliza y demuestra UN enunciado, sin lo que el chat añade.

        POR QUÉ (17-11-2026). El Verificador metía un paper entero —recortado
        a 3 000 caracteres— en `process`, que escribe UN bloque de Lean: de un
        documento con siete afirmaciones salía, como mucho, un teorema elegido
        por el modelo. Ahora el documento se parte en enunciados
        (`nucleo/documento.py`) y cada uno pasa por aquí.

        Es el camino del chat (`_math_via_lean`, con su reparación, Mathlib
        entero, cascada, ocho veredictos y lo que usó Lean) con tres
        diferencias, todas para que una tanda de enunciados no haga cosas que
        nadie pidió:
          · siempre se formaliza y se demuestra (`solo_prueba`): una frase con
            «definición de» no se desvía a un `#check`;
          · no entra en el historial de la conversación ni en la memoria;
          · no dispara el llenado de huecos del grafo, que gasta una llamada y
            un compilado cada cinco consultas.
        """
        if not self._initialized:
            await self.initialize()
        self._consulta_original = enunciado
        from nucleo.llm.contador import Gasto, gasto_de_la_consulta
        with gasto_de_la_consulta() as _gasto:
            texto = await self._leer_en_ingles(enunciado)
            response = await self._math_via_lean(texto, solo_prueba=True)
        self._apuntar_el_gasto(response, _gasto, Gasto())
        return response

    def _en_un_hilo(self, corrutina_de, timeout: float = 420):
        """Corre una corrutina en un hilo con su propio bucle (ver `process_sync`)."""
        import asyncio
        import concurrent.futures

        def _run_in_thread():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(corrutina_de())
            finally:
                loop.close()

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(_run_in_thread).result(timeout=timeout)

    def demostrar_sync(self, enunciado: str) -> "NucleoResponse":
        """`demostrar`, para Streamlit."""
        return self._en_un_hilo(lambda: self.demostrar(enunciado))

    def process_sync(self, input_text: str) -> "NucleoResponse":
        """
        Wrapper síncrono de process() para uso en Streamlit.

        Siempre crea un thread separado con su propio event loop para
        evitar conflictos con el loop de Tornado/Streamlit que ya corre
        en el hilo principal.
        """
        import asyncio
        import concurrent.futures

        def _run_in_thread() -> "NucleoResponse":
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                return loop.run_until_complete(self.process(input_text))
            finally:
                loop.close()

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(_run_in_thread)
            return future.result(timeout=420)  # 7 min: Lean cold-start puede tardar ~100s

    # =========================================================================
    # PROPIEDADES
    # =========================================================================

    @property
    def concept_gaps(self) -> list:
        """
        Patrones con co-conos pero sin co-cono limite.

        Cada uno señala un lugar del grafo de conocimiento donde existen
        cotas superiores de un patron pero ninguna es minimal: falta el
        concepto que unifica las componentes, o falta una arista de orden
        en la base estructural.

        NO son errores. Son el disparador legitimo de complexificacion:
        el concepto que llena el hueco debe aportarlo la matematica
        (el LLM lo propone, Lean lo verifica), no la cirugia sobre el grafo.
        """
        return list(self._concept_gaps)

    @property
    def graph(self) -> SkillCategory:
        """Grafo de skills."""
        if not self._graph:
            raise RuntimeError("Nucleo no inicializado")
        return self._graph

    @property
    def stats(self) -> dict[str, Any]:
        """Estadisticas del sistema."""
        result = {
            "initialized": self._initialized,
            "mode": self._mode.name,
            "num_skills": self._graph.stats["num_skills"] if self._graph else 0,
            "num_interactions": len(self._state.history),
        }
        # Jerarquia: taxonomia curada (level) vs orden calculado (cn).
        # max_cn = 0 y num_joins = 0 significa que el sistema aun no ha
        # construido ningun concepto propio — es la metrica honesta del
        # motor de complejificacion, no un error.
        if self._graph:
            result["hierarchy"] = {
                "max_level": self._graph.stats.get("max_level", 0),
                "max_cn": self._graph.stats.get("max_cn", 0),
                "num_joins": self._graph.stats.get("num_joins", 0),
                "level_distribution": self._graph.get_level_distribution(),
                "cn_distribution": self._graph.get_cn_distribution(),
                "concept_gaps": len(self._concept_gaps),
            }
        if self._memory:
            result["memory"] = self._memory.stats
        if self._evolution:
            result["evolution"] = self._evolution.stats
        if self._ultima_accion:
            result["ultima_accion"] = self._ultima_accion.name
        return result

    # =========================================================================
    # GRAPH-AWARE CONTEXT (Hierarchy → Reasoning connection)
    # =========================================================================

    def _con_mapas_de_mathlib(self, context: dict, texto: str) -> dict:
        """Los temas de los mapas curados de Mathlib, al lado de los nombres
        del grafo (`mapas_de_mathlib_en_el_prompt`). Un solo sitio para el
        camino servido y para la traza de la página de visualizaciones: si
        cada uno lo hiciera a su manera, la página enseñaría otra búsqueda."""
        try:
            from nucleo.lean import mapas as _mapas
            for _titulo, _decls in _mapas.temas_para(texto, PLAZAS_CON_NOMBRES):
                context.setdefault("mathlib_verificado", {})[
                    "Mathlib · " + _titulo] = ", ".join(
                        d["nombre"] for d in _decls[:3])
        except Exception:                                       # noqa: BLE001
            logger.debug("mapas de Mathlib no disponibles", exc_info=True)
        return context

    def grafos_de_la_consulta(self, context: Optional[dict],
                              lo_que_lean_uso: Optional[dict]) -> dict:
        """Los subcarcajes de una consulta (`nucleo/graph/subcarcaj.py`) y las
        cifras del grafo entero, para el panel, la página y el informe en PDF.
        Nunca lanza: sin esto se pierden las figuras, no la respuesta."""
        try:
            from nucleo.graph import subcarcaj as _sc
            g = _sc.subcarcajes(self._graph, context, lo_que_lean_uso)
            g["grafo"] = {
                "nodos": len(self._graph.skills),
                # sin las identidades: son las flechas que se pueden dibujar
                "flechas": sum(1 for _m in self._graph.morphisms
                               if _m.source_id != _m.target_id),
                "modulos": sum(1 for _s in self._graph.skills
                               if (_s.metadata or {}).get("sort") == "MODULO"),
                # las áreas que son carpetas de primer nivel de Mathlib
                # (`math_domains.load_jerarquia_areas`); el núcleo de Lean y
                # los axiomas de ZFC son áreas del grafo y no son carpetas
                "areas_de_mathlib": sum(
                    1 for _s in self._graph.skills
                    if (_s.metadata or {}).get("sort") == "AREA"
                    and _s.id.startswith("area-")),
            }
            return g
        except Exception as e:                                  # noqa: BLE001
            logger.debug("subcarcajes no disponibles: %s", e)
            return {}

    def traza_de_la_busqueda(self, texto: str) -> dict:
        """Lo que la búsqueda en el grafo hace con un texto, SIN modelo y SIN Lean.

        Son los pasos del camino servido antes de la formalización, en el mismo
        orden y con las mismas funciones: la traducción de entrada, el área (`classify_query`), la revisión de la
        notación, el decisor, la búsqueda en el grafo (`_find_relevant_context`)
        y, si el decisor la deja correr, los mapas de Mathlib. La página de
        visualizaciones la usa para enseñar «qué haría el sistema con este
        texto»: hasta el 14-11-2026 llamaba al emparejador con el texto SIN
        traducir, así que enseñaba una búsqueda que el chat no hace.

        LA TRADUCCIÓN (19-12-2026): la del chat, si esta pregunta ya se hizo en la
        sesión; si no, la del traductor local, que es gratis y peor que la del modelo.
        `traductor` dice cuál, y la página lo enseña.

        Lo que viene después —la formalización, Lean y lo que Lean usó— no
        está aquí, porque no ha pasado: eso solo lo tiene una consulta real.
        """
        original = (texto or "").strip()
        leida, traductor = original, ""
        try:
            from nucleo.graph.traductor import LOCAL, al_ingles
            leida, traductor = next(
                (v for (t, _m), v in reversed(list(
                    self.__dict__.get("_traducciones", {}).items()))
                 if t.strip() == original and v[1]), (original, ""))
            if not traductor:
                leida, hecha = al_ingles(original)
                traductor = LOCAL if hecha else ""
        except Exception as e:                                  # noqa: BLE001
            logger.debug("traductor no disponible: %s", e)
        from nucleo.multi_agent.specialized_agent import classify_query
        area = classify_query(leida)
        revision = None
        try:
            from nucleo.sintaxis import revisar as _revisar_sintaxis
            revision = _revisar_sintaxis(leida)
        except Exception:                                       # noqa: BLE001
            revision = None
        corre: set = set()
        try:
            from nucleo.decisor import Contexto as _Ctx, decidir as _decidir
            corre = {c.nombre for c in _decidir(_Ctx(
                consulta=leida, es_matematica=True, area=area,
                rasgos=(revision.rasgos if revision is not None else {}))).activas}
        except Exception:                                       # noqa: BLE001
            corre = set(_TODAS_LAS_GOBERNADAS)
        context = self._find_relevant_context(leida, self._graph)
        if "mapas_de_mathlib_en_el_prompt" in corre:
            self._con_mapas_de_mathlib(context, leida)
        return {
            "original": original, "leida": leida, "traducida": bool(traductor),
            "traductor": traductor,
            "area": area, "contexto": context, "corre": sorted(corre),
            "grafos": self.grafos_de_la_consulta(context, None),
        }

    def _find_relevant_context(
        self, query: str, graph: SkillCategory
    ) -> dict:
        """
        Find graph-relevant context for a query.

        Traverses the skill graph to find:
        1. Skills matching the query (by keyword overlap)
        2. Their dependency chain (prerequisites)
        3. Connected tactic/strategy skills
        4. Dominant pillar

        This replaces the naive `skill_ids[:10]` approach with
        structurally-informed context that helps the LLM reason better.
        """
        # La consulta llega YA en inglés desde la frontera de `process()`.
        # Se vuelve a llamar a `al_ingles` porque este método también se invoca
        # directamente —los tests de jerarquía lo hacen— y ahí no ha pasado por
        # la frontera. Sobre un texto ya inglés la llamada es un no-op: `es_
        # espanol` lo detecta y devuelve el texto sin tocarlo.
        try:
            from nucleo.graph.traductor import al_ingles
            consulta_en, _ = al_ingles(query)
        except Exception as exc:                  # noqa: BLE001
            logger.debug("traductor no disponible: %s", exc)
            consulta_en = query

        matched = self._match_skills_to_query(consulta_en, graph)

        # Hubo un reconocedor de area por la forma del enunciado para cuando el
        # emparejador lexico calla: 75,9 % sobre MATH, pero contra ProofNet
        # ofrecia nombres en 11 casos mas y no se usaba ninguno. Se quito.

        deps: list[str] = []
        tactics: list[str] = []
        strategies: list[str] = []

        for sid in matched:
            # Traverse dependency chain. Es la lectura de LEAN —lo que hace
            # falta para escribirlo—, porque esto va al prompt de
            # formalizacion; el orden de estudio no entra (02-10-2026).
            for dep_id in graph.dependencies(sid):
                if dep_id not in deps:
                    deps.append(dep_id)

            # Find connected tactic and strategy skills
            for nbr_id in graph.neighbors(sid):
                if nbr_id.startswith("tactic-") and nbr_id not in tactics:
                    tactics.append(nbr_id)
                elif nbr_id.startswith("strategy-") and nbr_id not in strategies:
                    strategies.append(nbr_id)

        # Segundo salto: las estrategias dependen de tacticas, no de dominios,
        # asi que se alcanzan a traves de la tactica en vez de inventar aristas
        # dominio->estrategia que no estarian justificadas.
        for tid in tactics:
            for nbr_id in graph.neighbors(tid):
                if nbr_id.startswith("strategy-") and nbr_id not in strategies:
                    strategies.append(nbr_id)

        # ── Conceptos compuestos ─────────────────────────────────────────
        # Si una skill que casa con la consulta pertenece a un colimite, ese
        # colimite es el objeto por el que factoriza toda accion colectiva del
        # patron (Def. 2.2). Alcanzarlo cuesta un salto —el co-cono va de cada
        # componente al colimite— y desde el se recuperan los demas
        # componentes, que la consulta no habia nombrado.
        #
        # Aqui es donde la complejificacion deja de ser andamiaje: el sistema
        # recuerda que esos skills resuelven problemas juntos y los aporta
        # aunque el usuario solo haya mencionado uno.
        competencias: list[str] = []
        hermanos: list[str] = []
        for sid in matched:
            for nbr_id in graph.neighbors(sid):
                nbr = graph.get_skill(nbr_id)
                meta = (nbr.metadata or {}) if nbr else {}
                if not meta.get("compuesto"):
                    continue
                if nbr.name not in competencias:
                    competencias.append(nbr.name)
                for comp in meta.get("components", []):
                    if comp not in matched and comp not in hermanos:
                        hermanos.append(comp)

        pillar = self._dominant_pillar(matched, graph)

        ctx = {
            "relevant_skills": matched[:5],
            "prerequisites": deps[:5],
            "suggested_tactics": tactics,
            "proof_strategies": strategies,
            "pillar": pillar,
        }
        # Solo se anaden si existen: un bloque vacio en el prompt es ruido.
        if competencias:
            ctx["concepto_compuesto"] = competencias[:2]
        if hermanos:
            ctx["skills_que_suelen_acompanar"] = hermanos[:5]

        formal_note = self._formal_pillar_note(matched)
        if formal_note:
            ctx["formal_definitions"] = formal_note

        # NOMBRES DE MATHLIB VERIFICADOS.
        #
        # Medido: de 28 nombres de Mathlib que el modelo propuso de memoria,
        # 21 NO EXISTEN — `tsum_geometric_two`, `Subgroup.isCyclic`,
        # `isOpen_union` siguen la convencion al dedillo y no estan. El
        # vocabulario del grafo acierta el 95%, y no de memoria: cada nombre
        # esta comprobado con `#check` contra Mathlib entero
        # (`scripts/verificar_vocabulario_grafo.py`).
        #
        # Darselos al modelo es sustituir RECUERDO por CONSULTA en lo unico
        # donde el recuerdo falla tres de cada cuatro veces.
        nombres = self._nombres_mathlib(matched, consulta_en, graph)
        if nombres:
            ctx["mathlib_verificado"] = nombres

        return ctx

    #: Nombres que NO se ofrecen: namespaces y conceptos que esta version de
    #: Mathlib no tiene. Ofrecerlos seria reintroducir el problema que se
    #: viene a resolver.
    #:
    #: A esto se suma `interpretacion.SIN_VERIFICAR_EN_ESTE_ARBOL` (ver
    #: `_nombres_mathlib`). `tests/test_anclas.py` comprueba contra la ficha de
    #: Lean que ningun nombre que no sea una constante se escape de los dos.
    _MATHLIB_INVALIDOS = frozenset({
        "EuclideanGeometry", "Ideal.Quotient", "QuotientGroup",
        "RelCWComplex", "Turing.TM0", "Turing.TM1",
    })

    _MODULOS_CACHE = None

    def _con_su_clase(self, nombres: str) -> str:
        """`Module.Basis, LinearIndependent` -> `Module.Basis (structure), ...`

        La clase sale de `clase_por_nombre` en `mathlib_modulos.json`, que la
        anota al construir el mapa. Solo de los ~205 nombres que el grafo
        ofrece: el dato completo son 9 MB y cargarlo para anotar dos nombres
        seria pagar el indice entero en cada consulta.

        Si un nombre no tiene clase anotada se deja tal cual. Es la misma
        regla que gobierna toda la inyeccion de vocabulario: callarse es mejor
        que inventar.
        """
        clases = getattr(Nucleo, "_CLASES_CACHE", None)
        if clases is None:
            try:
                import json as _j
                from nucleo.rutas import dato as _dato
                with open(_dato("mathlib_modulos.json"), encoding="utf-8") as f:
                    clases = _j.load(f).get("clase_por_nombre") or {}
            except Exception:
                clases = {}
            Nucleo._CLASES_CACHE = clases
        fuera = []
        for pieza in re.split(r"[,+]", nombres or ""):
            pieza = pieza.strip()
            if not pieza:
                continue
            c = clases.get(pieza)
            if not c:
                # los de los mapas de Mathlib traen su tipo: `theorem` le dice
                # al modelo que es un hecho que se aplica, no un dato
                try:
                    from nucleo.lean import mapas as _mapas
                    c = _mapas.tipo_de(pieza)
                except Exception:                               # noqa: BLE001
                    c = ""
            fuera.append("%s (%s)" % (pieza, c) if c else pieza)
        return ", ".join(fuera)

    def _modulos_de_los_nombres(self, context) -> list:
        """Los modulos de los nombres que el prompt SI ofrecio. Obligatorios.

        `_modulos_mathlib` mira las cuatro primeras skills emparejadas, que no
        es lo mismo: de esas cuatro solo unas pocas ganan una de las
        `PLAZAS_CON_NOMBRES` y llegan al prompt. Las demas no aportan nombre,
        asi que su modulo no hace falta y solo cuesta compilacion.

        Aqui se leen los nombres REALMENTE ofrecidos —`mathlib_verificado`,
        que es lo que el prompt le enseña al modelo— y se devuelve el modulo
        de cada uno. Si el sistema le dice al modelo «usa `Module.Basis`, esta
        comprobado», el fichero que compila tiene que poder resolverlo: lo
        contrario es ofrecer un nombre y esconder su casa.
        """
        if not isinstance(context, dict):
            return []
        ofrecidos = context.get("mathlib_verificado") or {}
        if not ofrecidos:
            return []
        self._modulos_mathlib(context)      # asegura el cache cargado
        fuera = []
        for sid in ofrecidos:
            mods = (Nucleo._MODULOS_CACHE or {}).get(sid, [])
            if not mods and str(sid).startswith("Mathlib · "):
                # los de los mapas de Mathlib traen su modulo nombre a nombre
                from nucleo.lean import mapas as _mapas
                mods = [_mapas.modulo_de(p.strip())
                        for p in str(ofrecidos[sid]).split(",") if p.strip()]
            for m in mods:
                if m and m not in fuera:
                    fuera.append(m)
        return fuera

    def _modulos_mathlib(self, context) -> list:
        """Modulos de Mathlib para las skills activadas en esta consulta.

        EL VEREDICTO SIGUE SIENDO «INERTE», Y AHORA ESTA MEJOR SOSTENIDO.

        Durante mucho tiempo el mapa que se lee aqui conocia 76 de los 320
        nodos: se construye resolviendo los NOMBRES verificados de cada skill
        al fichero donde se declaran, y los 125 MODULO y los 22 AREA no tienen
        nombres. O sea que esta funcion devolvia vacio en cuanto las primeras
        skills eran generadas, y la medicion del paso 3 lo registro sin
        nombrarlo: en 14 de 20 casos las dos ramas eran LA MISMA EJECUCION.
        Un banco asi no puede detectar un beneficio aunque exista.

        Arreglado el mapa —223 skills, y los 147 derivados resueltos a un
        fichero .lean real desde su `metadata["modulo"]`— se repitio la
        medicion con Lean de juez sobre los mismos 20 enunciados:

                        elabora   segundos   modulos   casos donde
                                              /caso     difiere del fijo
            grafo        90,0 %     17,6       4,7          10
            fijo         90,0 %     15,9       3,0           —
            azar         60,0 %     12,4       3,2           —

        Los casos discriminantes pasan de 6 a 10, los modulos extra de 20 a
        33, y NO CAMBIA NI UN VEREDICTO: los mismos 18 de 20, y ninguno de los
        dos fallos es de imports. Contra el azar si gana —18 frente a 12—, o
        sea que hace trabajo real, redundante con una constante.

        LO QUE SI CAMBIA ES EL COSTE: +1,7 s por consulta, un 11 % mas. Con
        n=20 y una sola pasada eso puede ser ruido, pero va en la direccion
        que se espera de mas imports.

        Y LO QUE ESTE BANCO SIGUE SIN PODER DECIR. El «conjunto fijo» no es
        pequeño: `Mathlib.Tactic` arrastra 2 972 modulos por transitividad y
        los tres juntos cubren el 38,4 % de Mathlib. La medicion es aditiva
        —añadir imports nunca rompe una elaboracion— asi que la unica forma de
        ganar era rescatar un fallo, y los dos fallos no son de imports.
        «Inerte» sigue significando NO SE MIDIO BENEFICIO, no se demostro que
        no lo haya.
        """
        if not isinstance(context, dict):
            return []
        skills = context.get("relevant_skills") or []
        if not skills:
            return []
        if Nucleo._MODULOS_CACHE is None:
            # RUTA RELATIVA Y AVISO RUIDOSO.
            #
            # Esto era una ruta absoluta a E:/Metamatematico dentro de un
            # `try` cuyo `except` dejaba el cache en `{}` — que no es `None`,
            # asi que no se reintentaba nunca, y encima es atributo de clase.
            # El proyecto ya se movio una vez de sitio: si vuelve a pasar, el
            # grafo deja de elegir los modulos que importa Lean —uno de los
            # dos unicos puntos donde actua en caliente— y el unico rastro era
            # un `logger.debug`. Un fallo de infraestructura presentado como
            # funcionamiento normal, que es justo lo que este sistema existe
            # para no hacer.
            import json as _j
            from nucleo.rutas import dato as _dato
            ruta = _dato("mathlib_modulos.json")
            try:
                with open(ruta, encoding="utf-8") as _f:
                    Nucleo._MODULOS_CACHE = _j.load(_f)["por_skill"]
                logger.debug("mapa de modulos: %d skills",
                             len(Nucleo._MODULOS_CACHE))
            except Exception as _e:
                Nucleo._MODULOS_CACHE = {}
                logger.warning(
                    "SIN MAPA DE MODULOS (%s): %s. El grafo no podra elegir "
                    "que importa Lean y se usaran los imports genericos. "
                    "Regenerar con: python -m scripts.mapa_modulos_mathlib",
                    type(_e).__name__, ruta)
        fuera = []
        for s in skills[:4]:
            for m in Nucleo._MODULOS_CACHE.get(s, [])[:2]:
                if m not in fuera:
                    fuera.append(m)
        return fuera[:6]

    def _evidencia_declarada(self, sid: str, consulta: str,
                             graph=None) -> bool:
        """¿Caso una KEYWORD DECLARADA de esta skill, y no un token suelto?

        LA PUERTA DE LAS PLAZAS. `_match_skills_to_query` tokeniza tambien el
        ID y el NOMBRE de cada skill, y eso basta para entrar en el top-10: un
        nodo llamado `different-ideal` —el diferente de una extension de
        Dedekind— aporta el token `different`, que sale en media biblioteca.
        Estar en el top-10 es barato y esta bien que lo sea: el top-10 abre el
        cono del area. Lo que NO puede ser barato es gastar una de las DOS
        plazas de nombres, porque esas van al prompt.

        Asi que para la plaza se exige evidencia de la que puso una persona:
        una keyword declarada en `math_domains.py`, frase o palabra. Es el
        mismo principio que `_GENERICAS` —una palabra corriente no es senal—
        un nivel mas arriba: el ID y el NOMBRE de la skill no son vocabulario,
        son etiquetas para que las lea un humano.

        MEDIDO contra ProofNet (371 ejercicios, k=2), con volumen igualado
        sobre los 280 donde las dos versiones ofrecen algo:

                                    precision   cobertura
            sin la puerta             21,3 %      21,9 %
            con la puerta             22,3 %      21,4 %

        Un punto de precision a cambio de medio de cobertura, y ocho
        ejercicios menos en los que el grafo habla. Se acepta porque las dos
        plazas son un recurso escaso: lo que entra desplaza, y un nombre
        ofrecido por un token del id no es una recomendacion, es una
        coincidencia ortografica.

        LO DESTAPO LA TANDA DE CURACION. Sus 31 nodos bajaban la precision de
        21,3 % a 19,9 % sin mover la cobertura, y la causa no era su veredicto
        —los 47 nombres los acepta `#check`— sino que entraban en plaza con un
        token suelto. La puerta lo arregla Y MEJORA LA LINEA BASE, que es lo
        que la hace un arreglo y no un parche a medida.
        """
        try:
            from nucleo.texto import (normalizar as _norm, tokens as _tok,
                                      contiene_frase as _frase)
        except Exception:                                   # noqa: BLE001
            return True          # sin normalizador no se filtra nada
        g = graph if graph is not None else (
            getattr(self, "_graph", None) or getattr(self, "graph", None))
        sk = g.get_skill(sid) if g is not None else None
        kws = (getattr(sk, "metadata", None) or {}).get("keywords") or []
        if not kws:
            # LOS NODOS SIN KEYWORDS NO SE CASTIGAN. Los 10 fundacionales y
            # algun curado antiguo no declaran ninguna; para ellos la puerta
            # no puede decidir nada, asi que se deja pasar como antes.
            return True
        qn, qt = _norm(consulta), _tok(consulta)
        for kw in kws:
            kw = (kw or "").strip()
            if not kw:
                continue
            if " " in kw:
                if _frase(qn, kw):
                    return True
            elif _norm(kw) in qt:
                return True
        return False

    def _nombres_mathlib(self, skills: list[str], consulta: str = "",
                         graph=None) -> dict[str, str]:
        """Los nombres Mathlib comprobados de estas skills.

        Solo salen los que `verificar_vocabulario_grafo.py` dio por buenos: si
        un nombre no existe en la version instalada, callarse es mejor que
        ofrecerlo — el modelo ya inventa suficientes por su cuenta.

        Con `consulta` se aplica ademas la puerta de `_evidencia_declarada`.
        Sin ella —llamadas antiguas, tests— se comporta como antes.
        """
        # AVISO RUIDOSO: esto apaga la mejor capacidad medida del sistema.
        #
        # Devolver `{}` aqui deja el prompt SIN un solo nombre de Mathlib, que
        # es la unica de las tres actuaciones del grafo que bate a su nulo
        # —21,6 % de precision contra 1,6 %, 13 veces—. Si el import falla, el
        # sistema sigue respondiendo y pierde eso en silencio: exactamente la
        # familia de fallo contra la que este repositorio tiene una suite.
        #
        # No se convierte en excepcion porque una respuesta sin vocabulario es
        # peor que ninguna respuesta sólo para la medicion, no para el alumno.
        # Pero tiene que quedar en el log, y en `error`, no en `debug`.
        try:
            from nucleo.graph.interpretacion import (
                nombres_de_trabajo, SIN_VERIFICAR_EN_ESTE_ARBOL, ofrece_nombres)
        except Exception as exc:                                # noqa: BLE001
            logger.error(
                "SIN VOCABULARIO DE MATHLIB: no se pudo importar "
                "`nombres_de_trabajo` (%s). El prompt sale sin nombres "
                "verificados y el grafo pierde su unica aportacion medida.",
                exc)
            return {}
        fuera: dict[str, str] = {}
        # LOS QUE NO APORTAN NOMBRES NO GASTAN CUPO.
        #
        # Antes se cogian las seis primeras skills y punto. Con los nodos de
        # cobertura en el grafo eso salia caro: ganan sitio en el top-k del
        # emparejador y hoy no inyectan nada —sus nombres estan deducidos, no
        # comprobados con `#check`— asi que ocupaban una de las seis plazas y
        # la dejaban vacia. Medido contra ProofNet: la cobertura caia de 14,2 %
        # a 12,6 % solo por eso.
        #
        # Ahora se recorren en orden y se llenan seis plazas CON NOMBRES.
        for s in skills:
            if len(fuera) >= PLAZAS_CON_NOMBRES:
                break
            # LA PUERTA: sin evidencia declarada no se gasta plaza.
            if consulta and not self._evidencia_declarada(s, consulta, graph):
                continue
            # Y LOS QUE CALLAN TAMPOCO: conceptos de estructura que, medidos,
            # desplazaban nombres mejores (`interpretacion.CALLAN_EN_EL_PROMPT`).
            if not ofrece_nombres(s):
                continue
            # LA TEORIA, NO LA CATEGORIA.
            #
            # `Etiqueta.lean` dice que ES el nodo: para group-theory, la
            # categoria `GrpCat`. Ofrecerle eso al modelo ante «demuestra que
            # un grupo de orden primo es ciclico» es darle el vocabulario
            # equivocado — necesita `Subgroup` y `MonoidHom`, no la categoria
            # de todos los grupos. `nombres_de_trabajo` devuelve `teoria`
            # cuando las dos divergen, y `lean` cuando coinciden.
            nombres = nombres_de_trabajo(s)
            if not nombres:
                continue
            # LO QUE ESTE ARBOL NO PUEDE COMPILAR TAMPOCO SE OFRECE.
            #
            # `SIN_VERIFICAR_EN_ESTE_ARBOL` se escribio «para que no contamine
            # el vocabulario verificado», pero nada lo leia: `brownian-motion`
            # seguia ofreciendo `ProbabilityTheory.IsBrownianReal` como
            # comprobado, y la Mathlib de este repositorio no lo tiene. Lo
            # destapo la sonda de `scripts/categorias_del_grafo.py` (28-09).
            piezas = [p.strip() for p in nombres.replace("+", ",").split(",")
                      if p.strip() and p.strip() not in self._MATHLIB_INVALIDOS
                      and p.strip() not in SIN_VERIFICAR_EN_ESTE_ARBOL]
            if piezas:
                fuera[s] = ", ".join(piezas[:3])
        return fuera

    def _formal_pillar_note(self, matched_skill_ids: list[str]) -> Optional[str]:
        """
        Enriquecimiento con las formulas exactas de los 4 pilares formales
        (nucleo/pillars/{set_theory,category_theory,logic,type_theory}.py).
        Esas clases existian pero nada las consultaba: el grafo real usa
        Skill.description (texto libre), nunca las formulas/traductores que
        SI tienen SetTheoryPillar.describe_axiom, CurryHoward, etc. Aqui se
        ancla el prompt del LLM a la formula literal cuando la consulta toca
        una de esas skills, en vez de dejar que el LLM la recuerde de memoria.

        Devuelve None si ninguna skill emparejada tiene una nota formal
        conocida (caso comun) — no se inventa contenido para el resto.
        """
        if "zfc-axioms" not in matched_skill_ids:
            return None
        try:
            if self._set_theory_pillar is None:
                from nucleo.pillars.set_theory import SetTheoryPillar
                self._set_theory_pillar = SetTheoryPillar()
            from nucleo.pillars.set_theory import ZFCAxiom
            lines = [
                f"- {axiom.name}: {self._set_theory_pillar.describe_axiom(axiom)}"
                for axiom in ZFCAxiom
            ]
            return "Axiomas de ZFC (formula de primer orden exacta):\n" + "\n".join(lines)
        except Exception as e:
            logger.debug(f"_formal_pillar_note error (no bloqueante): {e}")
            return None

    def _match_skills_to_query(
        self, query: str, graph: SkillCategory
    ) -> list[str]:
        """
        Match skills in the graph to a query by keyword overlap.

        Tokenizes the query and compares against skill IDs and names.
        Returns skill IDs sorted by match relevance (most tokens matched first).
        """
        from nucleo.texto import tokens as _tok, normalizar as _norm,             contiene_frase as _frase

        # LOS DOS LADOS SE NORMALIZAN CON LA MISMA FUNCION.
        #
        # Antes se partia por espacios sobre el texto en crudo, y eso fallaba
        # en dos sitios a la vez:
        #   · la PUNTUACION — `primo?` no es `primo`, asi que «¿Es 17 un
        #     numero primo?» no casaba con ninguna skill que declarase `primo`;
        #   · los ACENTOS — las keywords se escribieron sin acentuar y el
        #     alumno escribe con ellos: `teoría` no era `teoria`.
        #
        # Normalizar SOLO la consulta empeoraria las cosas, porque entonces una
        # keyword acentuada dejaria de casar. Por eso `nucleo.texto` se aplica
        # tambien a los ids, los nombres y las keywords.
        query = sin_comandos_latex(query)
        query_norm = _norm(query)
        query_tokens = _tok(query)

        if not query_tokens:
            return []

        scored: list[tuple[str, int]] = []
        for skill_id in graph.skill_ids:
            skill = graph.get_skill(skill_id)
            if not skill:
                continue
            if (skill.metadata or {}).get("sort") in FUERA_DE_LA_ELECCION:
                continue

            # Tokens del id y del nombre, por la misma via
            # LAS SKILLS DE MATHLIB SON INALCANZABLES POR SU PROPIO NOMBRE,
            # Y PARTIRLAS EMPEORA. El id concatena los segmentos del modulo
            # —`mathlib-order-booleanalgebra`— y el nombre va en CamelCase, asi
            # que ni «boolean» ni «algebra» casan. Ante «toda algebra de Boole
            # tiene una complecion» el grafo activa `commutative-algebra` y
            # `homological-algebra` —anillos y modulos— y NO
            # `mathlib-order-booleanalgebra`, que existe y es la que hace falta.
            #
            # SE PROBO A PARTIRLOS por mayusculas y por diccionario, y MEDIDO
            # sobre las 3000 consultas etiquetadas SALIO PEOR: la 1a skill del
            # area buena caia del 52,1 % al 49,1 %. Partir `BooleanAlgebra` en
            # «algebra» crea coincidencias espurias en media biblioteca, y se
            # pierde mas de lo que se gana. Revertido; queda escrito para que
            # nadie lo intente otra vez sin medirlo.
            skill_tokens = _tok(skill_id) | _tok(skill.name)

            # UNA PALABRA GENERICA NO ES EVIDENCIA POR SI SOLA.
            #
            # Medido sobre «demuestra el teorema de punto fijo»: activaba
            # `prime-number-theorem`, `residue-theorem` y `compactness-theorem`
            # —los tres por la palabra «theorem»— y `point-set-topology` por
            # «point». Ninguno tiene que ver con puntos fijos.
            #
            # Es la misma familia que el fallo de `the` del §12.1: contar una
            # coincidencia en una palabra que sale en media biblioteca y
            # presentarla como senal. Las genericas siguen sumando cuando van
            # ACOMPANADAS —«prime number theorem» casa entero— pero solas no
            # abren la puerta.
            comunes = query_tokens & skill_tokens
            overlap = len(comunes)
            if comunes and comunes <= _GENERICAS:
                overlap = 0

            # Terminos declarados en la skill (ES + EN). Sin esto, los IDs y
            # nombres en ingles hacen que ninguna consulta en español case, y
            # todo acaba cayendo al mapa de palabras clave de get_viz_data().
            # Se comparan como frase completa delimitada por limites de
            # palabra, para no repetir el fallo de "prime" dentro de "primer".
            #
            # LAS KEYWORDS ESQUIVAN `_GENERICAS`, Y VALEN EL DOBLE. Esta
            # asimetria es real y esta comprobada: `point` esta en la lista y
            # se rechaza arriba como token del nombre, pero
            # `mathlib-geometry-euclidean` lo declara como keyword y entonces
            # suma +2. Ante «prove the fixed point theorem» eso activa ese
            # nodo y `mathlib-algebraicgeometry-ellipticcurve` por `point`, y
            # `mathlib-grouptheory-groupaction` por `fixed`.
            #
            # Y NO ES LO MISMO UNA KEYWORD QUE OTRA. Las de math_domains.py
            # las eligio una persona —autovalor, eigenvalue— y son evidencia.
            # Las de los 125 nodos generados salen de CONTAR PALABRAS en los
            # nombres de declaracion (`cnt.most_common` en
            # generar_nodos_mathlib.py), que ademas avisa de que «son
            # fragmentos en minuscula, no identificadores»: `excenter`,
            # `dist`, `vsub`, `touchpoint`.
            #
            # SE MIDIO NEGAR LAS GENERICAS SOLO EN LOS GENERADOS, y NO SE
            # APLICA porque no mejora nada:
            #
            #     ProofNet (k=2)   precision 21,0 %  cobertura 17,7 %  981 nombres
            #     con el cambio    precision 21,0 %  cobertura 17,7 %  981 nombres
            #     MATH equilibrada    40,9 %  ->  40,9 %   (cruda 34,3 -> 35,8)
            #     consultas mudas        232  ->     246
            #
            # Identico donde importa y 14 consultas mas mudas. El motivo es el
            # de §7.7: esos nodos NO APORTAN NOMBRES, asi que sacarlos del
            # top-10 no cambia lo que entra en el prompt. Un cambio sin mejora
            # medida y con coste medido no entra — es la misma regla con la
            # que el decisor apaga capacidades.
            #
            # Queda escrito para que nadie lo intente otra vez sin medirlo, y
            # por si algun dia se mide lo que esto SI podria estar tocando y
            # ningun banco cubre: que `relevant_skills` mete los nombres de
            # esos nodos en el prompt como contexto, y decirle al modelo
            # «geometria euclidea» ante un teorema de punto fijo no es inocuo.
            for kw in (skill.metadata or {}).get("keywords", []) or []:
                if not (kw or "").strip():
                    continue
                if " " in kw.strip():
                    if _frase(query_norm, kw):
                        overlap += 2   # una frase acierta mas que un token
                elif _norm(kw).strip() in query_tokens:
                    overlap += 2

            if overlap > 0:
                scored.append((skill_id, overlap))

        # EL AREA ES UNA PUERTA, NO UNA FUENTE DE NOMBRES.
        #
        # Los 22 nodos de area declaran 389 keywords entre todos, y cada una
        # vale +2. Con eso ganan casi siempre el ranking — y no aportan ningun
        # identificador de Mathlib, asi que desplazaban del top-10 justo a los
        # nodos concretos que si los traen. Medido contra ProofNet: la
        # cobertura de nombres caia de 13,6 % a 13,3 % mientras el emparejador
        # mejoraba (0 consultas perdidas, 25 ganadas).
        #
        # El motivo no es la cifra, es el criterio: un match de area es MAS
        # GRUESO que uno de concepto. `topology` casando con «topological» dice
        # bastante menos que `compactness` casando con «compact», y rankear lo
        # general por encima de lo preciso es incorrecto aunque sume mas
        # puntos.
        #
        # Asi que el area SE DEVUELVE —sigue siendo la puerta, y
        # `_find_relevant_context` la usa para abrir el cono del area— pero
        # detras: solo ocupa plazas que ningun nodo concreto reclamaba.
        # Y LO MISMO VALE PARA LOS GENERADOS, POR EL MISMO MOTIVO.
        #
        # Los 125 nodos `interpretado=False` dicen DONDE VIVE algo, no que es,
        # y §7.7 ya midio que no inyectan vocabulario util: la precision caia
        # de 13,5 % a 3,2 % con un nulo de 2,9 %. Al normalizar el emparejador
        # empezaron a ganar el ranking —`mathlib-analysis-boxintegral` paso a
        # ser el nodo mas activado de las 3 000 consultas del banco— y con
        # ellos delante la 1a skill acertaba el area en 39,5 % frente al 48,2 %
        # de antes. Es el fallo de §7.2 otra vez: arreglar el silencio y
        # estropear la punteria.
        #
        # El criterio, no la cifra: solo el CONCEPTO lleva veredicto
        # categorico. El MODULO y el AREA son estructura, y la estructura no
        # gana un ranking lexico a lo que si esta interpretado. Se devuelven
        # igual —abren el cono— pero detras.
        def _rango(sid: str) -> int:
            return _rango_de_sort(
                (graph.get_skill(sid).metadata or {}).get("sort"))

        scored.sort(key=lambda x: (_rango(x[0]), -x[1]))
        return [sid for sid, _ in scored[:10]]

    def _dominant_pillar(
        self, skill_ids: list[str], graph: SkillCategory
    ) -> str:
        """Determine the dominant pillar from a set of matched skills."""
        if not skill_ids:
            return "TYPE"  # Default to TYPE for Lean-related queries

        pillar_counts: dict[str, int] = {}
        for sid in skill_ids:
            skill = graph.get_skill(sid)
            if skill:
                p = skill.pillar.name
                pillar_counts[p] = pillar_counts.get(p, 0) + 1

        if not pillar_counts:
            return "TYPE"

        return max(pillar_counts, key=pillar_counts.get)


    def get_viz_data(self, query: str) -> dict:
        """
        Compute visualization data for the given query.

        Called by app.py after process_sync() to populate session_state["viz_data"]
        so that pages/1_Visualizaciones.py uses real graph/embedding/MES data
        instead of its hardcoded mock.
        """
        if not self._initialized or not self._graph:
            return {}

        import numpy as np
        from collections import Counter
        from nucleo.graph.embeddings import SkillEmbeddingModel

        graph = self._graph

        # 1. Graph nodes
        graph_nodes: list[dict] = []
        for node_data in graph._skills.values():
            skill = node_data.skill
            graph_nodes.append({
                "id":         skill.id,
                "name":       skill.name,
                "level":      skill.level,
                "pillar":     skill.pillar.name if skill.pillar else "SET",
                "category":   skill.metadata.get("category") or {"SET": "foundations", "CAT": "category-theory", "LOG": "logic", "TYPE": "foundations"}.get(skill.pillar.name if skill.pillar else "SET", "foundations"),
                "in_degree":  node_data.in_degree,
                "out_degree": node_data.out_degree,
            })

        # 2. Graph edges (skip identity loops)
        graph_edges: list[dict] = []
        for mor in graph.morphisms:
            if mor.morphism_type != MorphismType.IDENTITY and mor.source_id != mor.target_id:
                graph_edges.append({
                    "source":        mor.source_id,
                    "target":        mor.target_id,
                    "morphism_type": mor.morphism_type.name,
                })

        # 3. Matched / dependency / tactic sets
        matched = self._match_skills_to_query(query, graph)

        # Keyword fallback for multilingual queries (Spanish/English)
        if not matched:
            _VIZ_KW = {
                "irracional":   ["real-analysis", "elementary-number-theory", "zfc-axioms", "strategy-contradiction"],
                "raiz":         ["real-analysis", "elementary-number-theory"],
                "raíz":         ["real-analysis", "elementary-number-theory"],
                "primo":        ["elementary-number-theory", "algebraic-number-theory"],
                "prime":        ["elementary-number-theory", "algebraic-number-theory"],
                "grupo":        ["group-theory", "cat-basics"],
                "group":        ["group-theory", "cat-basics"],
                "anillo":       ["ring-theory"],
                "ring":         ["ring-theory"],
                "campo":        ["field-theory"],
                "field":        ["field-theory"],
                "modulo":       ["module-theory"],
                "módulo":       ["module-theory"],
                "module":       ["module-theory"],
                "yoneda":       ["cat-basics", "functors", "nat-trans", "limits"],
                "funtor":       ["functors", "cat-basics"],
                "functor":      ["functors", "cat-basics"],
                "categor":      ["cat-basics"],
                "colimite":     ["limits", "cat-basics", "functors"],
                "colimit":      ["limits", "cat-basics"],
                "límite":       ["limits"],
                "colímite":     ["limits", "cat-basics", "functors"],
                "limit":        ["limits"],
                "lean":         ["lean-kernel"],
                "simp":         ["lean-kernel"],
                "omega":        ["lean-kernel"],
                "exact":        ["lean-kernel"],
                "apply":        ["lean-kernel"],
                "induccion":    ["strategy-inductive", "lean-kernel"],
                "inducción":    ["strategy-inductive", "lean-kernel"],
                "induction":    ["strategy-inductive", "lean-kernel"],
                "curry":        ["cic", "proof-theory"],
                "howard":       ["cic", "proof-theory"],
                "tipos":        ["cic"],
                "type":         ["cic"],
                "hott":         ["homotopy-type-theory", "homotopy-theory"],
                "homotop":      ["homotopy-theory", "algebraic-topology"],
                "diferencial":  ["differential-geometry", "real-analysis"],
                "integral":     ["real-analysis", "complex-analysis"],
                "analisis":     ["real-analysis"],
                "análisis":     ["real-analysis"],
                "analysis":     ["real-analysis"],
                "topolog":      ["point-set-topology", "algebraic-topology"],
                "probabilidad": ["probability-theory"],
                "probability":  ["probability-theory"],
                "combinatoria": ["enumerative-combinatorics", "graph-theory"],
                "grafo":        ["graph-theory"],
                "graph":        ["graph-theory"],
                "demostr":      ["strategy-forward", "proof-theory"],
                "proof":        ["strategy-forward", "proof-theory"],
                "prueba":       ["strategy-forward", "proof-theory"],
                "contradiccion":["strategy-contradiction"],
                "contradicción":["strategy-contradiction"],
                "nat":          ["lean-kernel", "strategy-inductive"],
                "succ":         ["strategy-inductive", "lean-kernel"],
                "formal":       ["formal-verification", "lean-kernel"],
                "theorem":      ["proof-theory", "lean-kernel"],
                "lemma":        ["lean-kernel", "proof-theory"],
                "fol":          ["fol-deduction"],
                "logica":       ["fol-deduction", "model-theory"],
                "lógica":       ["fol-deduction", "model-theory"],
                "homolog":      ["homological-algebra", "algebraic-topology"],
                "geometria":    ["euclidean-geometry", "differential-geometry"],
                "geometry":     ["euclidean-geometry"],
                "algebr":       ["group-theory", "ring-theory", "field-theory"],
                # Teoria de grupos / homomorfismos
                "homomorf":     ["group-theory", "ring-theory"],
                "homomorph":    ["group-theory", "ring-theory"],
                "isomorf":      ["group-theory", "cat-basics"],
                "isomorph":     ["group-theory", "cat-basics"],
                "cociente":     ["group-theory"],
                "quotient":     ["group-theory"],
                "nucleo":       ["group-theory"],
                "núcleo":       ["group-theory"],
                "kernel":       ["group-theory"],
                # Aritmetica / factorizacion
                "aritmetica":   ["elementary-number-theory"],
                "aritmética":   ["elementary-number-theory"],
                "arithmetic":   ["elementary-number-theory"],
                "factoriz":     ["elementary-number-theory", "ring-theory"],
                "divisib":      ["elementary-number-theory"],
            }
            # Claves que son prefijos deliberados (deben casar "topolog" dentro
            # de "topologia"/"topological"). El resto se compara como palabra
            # completa: con subcadena cruda, "prime" casaba dentro de "primer"
            # y "el primer teorema de homomorfismo" acababa en teoria de numeros.
            _VIZ_STEMS = {
                "homolog", "topolog", "algebr", "demostr", "homotop",
                "categor", "homomorf", "homomorph", "isomorf", "isomorph",
                "factoriz", "divisib", "geometr",
            }
            import re as _re
            q_lower = query.lower()
            m_set: set[str] = set()
            for kw, sids in _VIZ_KW.items():
                patron = rf"\b{_re.escape(kw)}" if kw in _VIZ_STEMS else rf"\b{_re.escape(kw)}\b"
                if _re.search(patron, q_lower):
                    m_set.update(s for s in sids if graph.get_skill(s))
            if not m_set:
                m_set = {s for s in ["zfc-axioms", "fol-deduction", "strategy-contradiction", "proof-theory"]
                         if graph.get_skill(s)}
            matched = list(m_set)

        TACTIC_CATS = {"lean-tactics", "proof-strategies"}
        dep_skills: set[str] = set()
        tactic_skills: set[str] = set()

        # Separate matched skills into tactics vs regular
        matched_regular = []
        for sid in matched:
            sk = graph.get_skill(sid)
            if sk:
                cat = sk.metadata.get("category", "")
                if (cat in TACTIC_CATS or sid.startswith("tactic-")
                        or sid.startswith("strategy-")):
                    tactic_skills.add(sid)
                else:
                    matched_regular.append(sid)
            else:
                matched_regular.append(sid)
        matched = matched_regular  # Only keep non-tactic skills as "matched"

        for sid in matched:
            # La vista es NAVEGACION: lo que se estudia antes, no solo lo que
            # Lean necesita. `dependencies` dejaria fuera las flechas de
            # estudio desde el 02-10-2026.
            for dep_id in graph.prerrequisitos_de_estudio(sid):
                if dep_id not in matched:
                    dep_skills.add(dep_id)
            for nbr_id in graph.neighbors(sid):
                if nbr_id not in matched:
                    nbr_skill = graph.get_skill(nbr_id)
                    if nbr_skill:
                        cat = nbr_skill.metadata.get("category", "")
                        if (cat in TACTIC_CATS
                                or nbr_id.startswith("tactic-")
                                or nbr_id.startswith("strategy-")):
                            tactic_skills.add(nbr_id)

        # 4. Embeddings (text hash + structural features)
        emb_model = SkillEmbeddingModel(text_dim=256, structure_dim=64, use_gnn=False)
        skill_ids_ordered = [s.id for s in graph.skills]
        embeddings: list[list[float]] = []
        for skill in graph.skills:
            emb = emb_model.embed_skill(skill, graph)
            vec = np.concatenate([emb.text_embedding, emb.structure_embedding])
            embeddings.append(vec.tolist())

        # Query embedding — mismo espacio semántico que los skills (BOW 256-dim)
        # Usa semantic_embed() idéntico al de los skills: el query aterrizará
        # geométricamente cerca de los skills cuyo vocabulario comparte.
        from nucleo.graph.embeddings import semantic_embed
        query_text_emb = semantic_embed(query, dim=256)   # 256-dim BOW semántico
        query_struct_emb = np.zeros(64, dtype=np.float32) # sin estructura de grafo
        query_embedding: list[float] = np.concatenate(
            [query_text_emb, query_struct_emb]
        ).tolist()

        # 5. Colimit / complexification info
        _pillar_cat = {"SET": "foundations", "CAT": "category-theory",
                       "LOG": "logic", "TYPE": "foundations"}
        cats = []
        for sid in matched:
            sk = graph.get_skill(sid)
            if sk:
                c = sk.metadata.get("category") or                     _pillar_cat.get(sk.pillar.name if sk.pillar else "SET", "foundations")
                cats.append(c)
        dominant_cat = Counter(cats).most_common(1)[0][0] if cats else "foundations"

        # 6. Que se hizo con la ultima consulta: verificar codigo o responder
        accion = getattr(self, "_ultima_accion", None)

        # LO QUE DE VERDAD LLEGO AL PROMPT, y por que nodo.
        #
        # El subgrafo dice que se activo; esto dice que se OFRECIO, que es
        # otra cosa y es la que el alumno necesita para entender el sistema.
        # De los nodos emparejados, solo unos pocos ganan una de las
        # `PLAZAS_CON_NOMBRES` del prompt: los demas enrutan y se callan.
        #
        # Sin este dato la visualizacion enseña una subred bonita y deja fuera
        # el unico paso donde el grafo se juega su medida — el 23,9 % de
        # precision contra ProofNet sale de estos nombres, no del dibujo.
        try:
            nombres_ofrecidos = self._nombres_mathlib(
                list(matched) + list(dep_skills), query, graph)
        except Exception:
            nombres_ofrecidos = {}

        return {
            "query":             query,
            "graph_nodes":       graph_nodes,
            "graph_edges":       graph_edges,
            "matched_skills":    matched,
            "nombres_ofrecidos": nombres_ofrecidos,
            "dependency_skills": list(dep_skills),
            "tactic_skills":     list(tactic_skills),
            "skill_ids_ordered": skill_ids_ordered,
            "embeddings":        embeddings,
            "query_embedding":   query_embedding,
            "colimit_info": {
                "pattern_skills":    matched,
                "dominant_category": dominant_cat,
                "n_deps":            len(dep_skills),
                "n_tactics":         len(tactic_skills),
            },
            "accion": accion.name if accion else "",
        }

    def _save_memory(self) -> None:
        """Persistir memoria y buffer de experiencias a disco."""
        if self._memory:
            memory_path = self.config.data_dir / "memory.json"
            try:
                self._memory.save(memory_path)
            except OSError as e:
                logger.warning(f"No se pudo guardar memoria: {e}")

    # =========================================================================
    # CALLBACKS
    # =========================================================================

    def on_action(self, callback: Callable[[ActionType], None]) -> None:
        """Registrar callback para la accion de cada consulta."""
        self._on_action = callback

    def on_reward(self, callback: Callable[[float], None]) -> None:
        """Registrar callback para evaluacion de resultado."""
        self._on_reward = callback
