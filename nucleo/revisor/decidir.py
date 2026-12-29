# -*- coding: utf-8 -*-
"""Decidir cada paso de la prueba de una persona: la sesión busca, el fichero dictamina.

EL ORDEN, PARA CADA AFIRMACIÓN
------------------------------
    0. ¿tipa?                         no → ⚙️ no se pudo escribir en Lean
    1. repetición (assumption, rfl)   → «la formalización repite lo que citas»
    2. tácticas LOCALES con lo citado → ✅ se sigue
    3. añadiendo un paso anterior     → ✅ se sigue, usando también el paso j
    4. ¿su contexto da `False`?       → ∅ vacuo (no cuenta; no se mira dentro de
                                        una reducción al absurdo, donde es lo esperado)
    5. búsqueda en la biblioteca      → ✅ cierto, tu razón no se comprobó
    6. contraejemplo del MÁXIMO       → 🔍 no se sigue
    7. contraejemplo del citado       → 🔍· no se sigue de lo que citas
    8. nada                           → ❔ Lean no lo decidió

CON NOCIONES ABSTRACTAS (un binder de rol «abstracto»: lo que Mathlib no tiene) el
orden cambia en dos sitios. Si lo citado habla de ellas, 5 no se prueba: la
biblioteca no sabe nada de ellas. Si lo de delante habla de ellas, 6 y 7 no se
prueban y, en su lugar, se busca un CONTRAMODELO contra todo lo de delante
(`contramodelo`) → 🔍· no se sigue de lo que citas: falta una cita o lo que dice
la definición de una noción. Nunca dentro de un absurdo ni con algo excluido
delante. Hasta el 11-12-2026 ni esto ni `ORDEN_EN_PALABRAS` lo contaban.

CADA PASO EN SU PROPIO COMANDO, contra el entorno de la cabecera y SIN los demás
pasos: la sonda 2 vio a `exact?` cerrar un paso con otro paso falso declarado
con `sorry`. Un cierre vale si no hay error ni aviso de `sorry` (`plausible` que
no encuentra nada, `apply?` sin prueba: los dos cierran con `sorry`).

EL CONTRAEJEMPLO. `plausible` solo en un `example` aparte, para LEER «x := v»
(nunca dentro de la prueba de un paso: si no halla nada, cierra con `sorry`); en
ℝ y ℚ, una rejilla de valores pequeños. El candidato se comprueba instanciando
la NEGACIÓN DE LA PROPIA DECLARACIÓN, `¬ (type_of% @paso)` (sonda 2: compila), y
evitando los valores que Lean define por convenio (`formal.convenios`).

Y LO QUE SE SIGUIÓ, OTRA VEZ SIN LO QUE PUSO EL SISTEMA (19-12-2026,
`sin_lo_del_sistema`): los hechos y las hipótesis que la formalización añadió se borran
(`clear`) y se vuelve a intentar. Si cierra, esa es la prueba que se certifica.

LA SESIÓN NO CERTIFICA (invariante I2 de `nucleo/lean/sesion.py`): todo lo que
encuentra se escribe en UN fichero que se compila al final, y cada veredicto se
lee de los axiomas de SU declaración. Lo que el fichero no confirma baja a ❔.
"""
from __future__ import annotations

import itertools
import logging
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Optional

from nucleo.revisor.formal import (Declaracion, Formal, convenios, declaracion,
                                   enunciado, excluidos_delante, existe, lean_id, pegamento,
                                   religadas_en_el_pegamento)
from nucleo.revisor.lectura import Lectura

logger = logging.getLogger(__name__)

#: Los módulos de la cabecera del revisor: la recortada del sistema y lo que
#: piden las pruebas cortas (paridad, primos, intervalos, `plausible`).
MODULOS_BASE = [
    "Mathlib.Tactic.Ring", "Mathlib.Tactic.Linarith", "Mathlib.Tactic.NormNum",
    "Mathlib.Tactic.Positivity", "Mathlib.Tactic.FieldSimp", "Mathlib.Tactic.Common",
    "Mathlib.Algebra.Order.Field.Basic", "Mathlib.Data.Real.Basic",
    "Mathlib.Algebra.Ring.Parity", "Mathlib.Algebra.Group.Int.Even",
    "Mathlib.Data.Nat.Prime.Basic", "Mathlib.Tactic.IntervalCases",
    # para que `norm_num` decida `Nat.Prime 2` y `Odd 3` sobre números concretos: sin
    # ellas, el contraejemplo p = 2 de «todo primo es impar» no se certificaba
    # (21-11-2026, el banco de verdad)
    "Mathlib.Tactic.NormNum.Prime", "Mathlib.Tactic.NormNum.Parity",
    # las de ÁLGEBRA (29-11-2026, el banco de generalidad: los bancos solo tenían
    # aritmética, y en un grupo `(a * b)⁻¹ = b⁻¹ * a⁻¹` no lo cerraba ninguna local)
    "Mathlib.Tactic.Group", "Mathlib.Tactic.Abel",
]
REPETICION = ("assumption", "rfl", "trivial")
#: locales: no buscan en la biblioteca; trabajan con lo que el paso tiene
#: delante (sustituir una igualdad citada y operar es local: caso A del 20-11,
#: «como n = 2k, n² = 2(2k²)», no cerraba con ninguna de las de una sola pieza)
#: la contradicción de paridad («n² es par» y «n² es impar»): ninguna de las demás
#: relaciona `Even` con `Odd` (21-11-2026, el banco de verdad: el `False` del absurdo
#: de «n² impar ⇒ n impar» no cerraba; con esta, sí, en Lean real)
PARIDAD = "simp_all [← Int.not_even_iff_odd, ← Nat.not_even_iff_odd]"
#: el paso de una inducción sobre una suma: sacar el último término de cada `∑`/`∏`
#: sobre `range (k + 1)` (también en la hipótesis de inducción) deja un cálculo
#: lineal. Termina siempre: solo reescribe `range (k + 1)`. Medido en Lean real
#: (21-11-2026): cierra el paso de «2·(0 + … + n) = n(n + 1)», que nada cerraba
SUMAS = ("simp only [Finset.sum_range_succ, Finset.prod_range_succ] at *\nlinarith",
         "simp only [Finset.sum_range_succ, Finset.prod_range_succ] at *\nnlinarith")
#: una CADENA de igualdades («n² = 4k² = 2(2k²)»), que Haiku escribe `A = B ∧ B = C`:
#: `ring` no parte conjunciones (21-11-2026, Haiku de punta a punta). SIN `try`:
#: en una rama del `first` las líneas van con «; », y Lean 4.29 lee `try a; b` como
#: `try (a; b)` —la rama no falla nunca y las de detrás no se prueban— (medido en
#: tmp/prueba_try.lean); `subst_vars` sin nada que sustituir no falla
CADENA = "subst_vars\n(repeat' apply And.intro) <;> ring"
#: LAS DE OTRAS ÁREAS (29-11-2026, el banco de generalidad): identidades de grupo
#: (`group`), de grupos abelianos (`abel`) y con coerciones (`push_cast` y `ring`: la
#: suma de clases de restos en `ZMod n`). Fallan pronto si la meta no es suya
ALGEBRA = ("group", "abel", "push_cast\nring")
LOCALES = ("ring", "norm_num", "linarith", "nlinarith", "positivity", "omega", "decide",
           "simp_all", "tauto", "norm_num [*] at *", "subst_vars\nring", CADENA,
           "simp only [*]\nring", "solve_by_elim", PARIDAD) + SUMAS + ALGEBRA
BIBLIOTECA = ("exact?", "aesop")
VACUIDAD = ("linarith", "nlinarith", "omega", "simp_all", "norm_num at *", "tauto")
MAX_EXTRAS = 6
#: LA REJILLA, DE LO MÁS SENCILLO A LO MENOS (29-11-2026, el barrido de generalidad): solo
#: tenía ±1/2 entre las fracciones, y «x > 1 ⇒ x² > x + 1» (falso en x = 3/2) salía sin
#: contraejemplo. Ahora tercios y medios hasta 5/2, en orden de sencillez, y `candidatos`
#: recorre las combinaciones por la suma de sus puestos: con dos o tres variables, cada
#: una prueba sus valores sencillos antes de que el tope corte
_REJILLA = {
    "real": ["0", "1", "-1", "2", "1/2", "-2", "-1/2", "3", "3/2", "-3", "1/3", "-3/2",
             "2/3", "5/2", "-1/3", "-2/3", "4", "-5/2", "1/4", "-4"],
    "entero": ["0", "1", "-1", "2", "-2", "3", "-3", "4", "5", "-4", "10", "-10"],
    # y al final, números NOTABLES de la teoría de números y la combinatoria (la revisión
    # adversarial: «n² + n + 41 es primo» falla en 40; potencias de 2, múltiplos de 12)
    "natural": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "12", "16", "20",
                "24", "32", "40", "41", "64", "100"],
}
_TIPO = {"ℝ": "real", "Real": "real", "ℚ": "real", "Rat": "real",
         "ℤ": "entero", "Int": "entero", "ℕ": "natural", "Nat": "natural"}
_USA_SORRY = re.compile(r"declaration uses ['`]sorry['`]")
_CONTRAEJEMPLO = re.compile(r"(?m)^\s*([^\s:]+)\s*:=\s*(-?\d+(?:/\d+)?)\s*$")

ESTADOS = {
    "se_sigue": ("✅", "Se sigue"),
    "se_sigue_usando": ("✅", "Se sigue, usando también otro paso"),
    "se_sigue_con_lema": ("✅", "Se sigue, con un lema de Mathlib"),
    "se_sigue_con_enlace": ("✅", "Se sigue, con un hecho de enlace que hay que comprobar"),
    "se_sigue_con_prueba": ("✅", "Se sigue, con una prueba que escribió el modelo"),
    "cierto_biblioteca": ("✅", "Cierto; tu razón no se comprobó"),
    "trivial": ("✅", "La formalización repite lo que citas"),
    "no_se_sigue": ("🔍", "No se sigue: hay un contraejemplo"),
    "no_se_sigue_de_lo_citado": ("🔍", "No se sigue de lo que citas"),
    "depende_de_falso": ("↳", "Se sigue de un paso que no se sigue"),
    "vacuo": ("∅", "Vacuo: lo que tiene delante se contradice"),
    "no_decidido": ("❔", "Lean no lo decidió"),
    "no_formalizado": ("⚙️", "No se pudo escribir en Lean"),
    "supuesto": ("◇", "Supuesto"),
    "objeto": ("◇", "Introduce un objeto"),
    "no_se_miro": ("⏸", "No se llegó a mirar"),
}

#: EL ORDEN DE ARRIBA, PARA EL ALUMNO (06-12-2026, la explicabilidad del revisor):
#: (qué se intenta, qué se dice si basta). Va aquí, al lado del orden que describe,
#: para que si el orden cambia se cambie con él; lo lee `revisor/explicacion.py`.
ORDEN_EN_PALABRAS = (
    # el módulo que faltaba (20-12-2026): antes de culpar a la escritura del paso
    ("¿Se puede escribir en Lean? (¿la proposición tipa?)",
     "si no tipa porque a los módulos de Mathlib cargados les faltaba uno (una instancia, un "
     "campo o una notación que el error no nombra), Lean, con Mathlib entera, dice cuál y se "
     "añade; si ni así: «No se pudo escribir en Lean»"),
    ("¿Repite lo que tiene delante? (assumption, rfl)",
     "«La formalización repite lo que citas»"),
    ("Tácticas locales con lo que el paso cita (ring, linarith, norm_num, omega, simp_all, "
     "tauto…): no buscan en la biblioteca",
     "«Se sigue»"),
    ("Las mismas, añadiendo uno de tus pasos anteriores",
     "«Se sigue, usando también otro paso»"),
    ("¿Lo que tiene delante se contradice?",
     "«Vacuo»: de ahí se sigue cualquier cosa, así que no cuenta"),
    # 6, 7 y 8 dicen también lo que cambia con nociones abstractas (11-12-2026): la
    # tabla contaba el mismo orden para todos los pasos, y con ellas no se busca en
    # Mathlib ni se prueban valores, sino un contramodelo (ver el docstring)
    ("Búsqueda en Mathlib (exact?, aesop); no si lo que el paso cita habla de nociones "
     "abstractas, de las que la biblioteca no sabe nada",
     "«Se sigue, con un lema de Mathlib» si el lema usa lo que el paso tiene delante "
     "(«Se sigue, usando también otro paso» si usa un paso anterior); si no usa nada, "
     "o es aesop, que no dice qué usó, «Cierto; tu razón no se comprobó»"),
    ("Contraejemplo con todo lo que el paso tiene delante (valores pequeños, comprobados "
     "en Lean). Si habla de nociones abstractas, en su lugar, un contramodelo: un modelo "
     "de esas nociones en el que vale todo lo de delante y el paso no",
     "«No se sigue: hay un contraejemplo»; con un contramodelo, «No se sigue de lo que "
     "citas»: falta una cita o lo que dice la definición de una noción"),
    ("Contraejemplo solo con lo que el paso cita (valores pequeños; no con nociones "
     "abstractas)",
     "«No se sigue de lo que citas»: puede faltar una cita"),
    ("Nada de lo anterior",
     "«Lean no lo decidió»: el límite de las tácticas automáticas, no un juicio"),
    # no es un intento más: se hace con los pasos que ya se siguieron (19-12-2026)
    ("Al final, cada paso que se siguió teniendo delante algo que escribió el sistema, otra "
     "vez con eso borrado (clear)",
     "si cierra igual, «Se sigue» sin condiciones; si no, «Se sigue si vale el hecho F…, que "
     "escribió el sistema»"),
    # las definiciones que además afirman (19-12-2026) y los cierres a deshora (20-12-2026)
    ("Si el paso define algo («sea k con n = 2k»): ¿basta con dar nombre? Lo decide Lean",
     "si basta, «Introduce un objeto»; si además afirma algo, se juzga con su propia definición "
     "de testigo y las tácticas de siempre, y lo que no se deduce queda «Lean no lo decidió», "
     "nunca «No se sigue»: esa condición pudo añadirla la traducción"),
    ("Si se acaba el tiempo de la revisión (10 min): que tus pasos den la conclusión, los casos, "
     "los absurdos y la inducción se prueban igual, solo con las tácticas rápidas",
     "si cierran, «Se sigue»; si no, «No se llegó a mirar», nunca «No se sigue»"),
    # la prueba que escribe el modelo (28-12-2026, `revisor/probar.py`)
    ("Si las definiciones de tu documento están escritas en Lean y las tácticas no decidieron el "
     "paso: el modelo escribe una prueba y Lean la comprueba (tres intentos, viendo los errores)",
     "si Lean la acepta, «Se sigue, con una prueba que escribió el modelo»: el paso sale de lo "
     "que tiene delante, pero no dice que salga por tu razón"),
)


#: CON QUÉ CERRÓ LEAN, EN PALABRAS (19-12-2026): «casesm* _ ∧ _ (repeat' apply And.intro) <;>
#: solve_by_elim (maxDepth := 12)» es exacto y a un alumno no le dice nada. (cómo empieza la
#: táctica, cómo cierra); gana la primera que case. Una prueba exige que esté cada táctica que
#: usa el revisor (`tests/test_revisor_dependencias.py`)
TACTICAS_EN_PALABRAS = (
    (r"assumption", "porque es algo que ya tiene delante, tal cual"),
    (r"rfl", "porque los dos lados son lo mismo por definición"),
    (r"trivial", "porque es inmediato con lo que tiene delante"),
    (r"(?s).*\baesop\b", "con una búsqueda automática de demostraciones"),
    (r"exact ", "con un término que encontró buscando en Mathlib"),
    (r"simp_all \[← Int\.not_even", "pasando de «no es par» a «es impar» y simplificando"),
    (r"simp only \[Finset\.sum_range_succ", "separando el último término de la suma y operando"),
    (r"apply Exists\.intro", "con la propia definición como ejemplo, demostrando lo demás que "
                            "afirma de ella"),
    (r"rw \[", "sustituyendo con una igualdad que tiene delante y aplicando lo demás"),
    (r"solve_by_elim|casesm\*|simp only \[imp_and|have inst_",
     "aplicando lo que tiene delante, un hecho detrás de otro"),
    (r"tauto", "por pura lógica, encadenando lo que tiene delante"),
    (r"subst_vars|simp only \[\*\]", "sustituyendo las igualdades que tiene delante y operando"),
    (r"simp_all|norm_num (?:\[\*\] )?at", "simplificando lo que tiene delante hasta llegar"),
    (r"norm_num", "haciendo cuentas con números"),
    (r"linarith", "sumando igualdades y desigualdades de las que tiene delante"),
    (r"nlinarith", "multiplicando y sumando desigualdades de las que tiene delante"),
    (r"positivity", "viendo por su forma que no puede ser negativo, o cero"),
    (r"omega", "con la aritmética de los enteros: sumas, comparaciones y restos"),
    (r"push_cast", "operando, también entre números de tipos distintos"),
    (r"ring", "operando: los dos lados son la misma expresión"),
    (r"group|abel", "con las reglas de los grupos"),
    (r"decide", "comprobando los casos uno a uno"),
)


def en_palabras(tactica: str) -> str:
    """Cómo cerró Lean: «por pura lógica, encadenando lo que tiene delante (tauto)». De las
    de varias líneas, la primera: entera está en el código del informe."""
    t = tactica_de(tactica)[0].strip()
    if not t:
        return ""
    primera, *mas = t.splitlines()
    corta = "aesop" if re.search(r"\baesop\b", t) else " ".join(primera.split())
    if len(corta) > 60 or (mas and corta != "aesop"):
        corta = corta[:57].rstrip() + " …"
    dicho = next((d for patron, d in TACTICAS_EN_PALABRAS if re.match(patron, t)), "con")
    return "%s (%s)" % (dicho, corta)


def es_razon(pid: str) -> bool:
    """¿Es «pX.rK», un hecho de la razón que la persona da DENTRO de su paso pX? No es un paso
    más: el informe decía «10 de los 21 pasos» de una prueba de 17 (20-12-2026)."""
    cabeza, sep, k = (pid or "").rpartition(".r")
    return bool(sep and cabeza and k.isdigit())


def frase_de_estructura(pid: str) -> str:
    """Lo que dice, en español, una decisión que NO es un paso de la persona (el
    pegamento, la base y el paso de una inducción, el cierre de un caso); "" si lo
    es. La tabla de la página y la del informe ponían su id y «Tu frase» vacía."""
    if pid == "pegamento":
        return "La conclusión, desde tus pasos"
    if pid == "induccion_base":
        return "La base de la inducción: vale para 0"
    if pid == "induccion_paso":
        return "El paso de la inducción: si vale para un número, vale para el siguiente"
    if pid.startswith("cierre:"):
        return "El caso %s llega a lo que dan todos los casos" % pid.partition(":")[2]
    if pid.startswith("contradiccion:"):
        return "La reducción al absurdo %s llega a una contradicción" % pid.partition(":")[2]
    return ""


#: los estados de «se sigue». Para «bien hecha» cuentan además «trivial» —la
#: formalización repite lo que el paso cita— y «cierto_biblioteca» (`texto.VALIDOS`,
#: desde el 21-11-2026): el primero no afirma nada nuevo, pero tampoco nada falso; lo
#: peligroso, una cita que ya es el paso, lo para `formal.citas_que_no_valen`
#: «con enlace» (28-11-2026, `revisor/enlace.py`): se sigue con un hecho que el sistema
#: escribió desde el texto; el hecho va en la base como una cita más y se lista
#: «con prueba» (28-12-2026, `revisor/probar.py`): el enunciado es el de siempre y la prueba, del
#: modelo; Lean la acepta como cualquier otra
BIEN = ("se_sigue", "se_sigue_usando", "se_sigue_con_lema", "se_sigue_con_enlace",
        "se_sigue_con_prueba")


@dataclass
class Decision:
    id: str
    estado: str
    tactica: str = ""
    #: la declaración que se certifica (la del contexto con que cerró, o la citada)
    declaracion: Optional[dict] = None
    extra: list = field(default_factory=list)
    testigo: dict = field(default_factory=dict)
    #: la prueba de la negación, si hay contraejemplo
    falla: str = ""
    falla_contexto: str = ""
    nota: str = ""
    error: str = ""
    #: confirmado por el compilado final
    certificado: bool = False
    #: la aritmética de Lean que usa su enunciado («resta truncada», «división
    #: entera»): lo que se afirme del paso vale CON ella, y se dice en la nota
    convenios: list = field(default_factory=list)
    #: LA VUELTA DEL PASO (21-11-2026): los conceptos del grafo que Lean usó en él,
    #: si está certificado: {"enunciado": {nodo: [anclas]}, "prueba": {nodo: [lemas]}}
    conceptos: dict = field(default_factory=dict)
    #: las nociones abstractas de su proposición que NADA de lo de delante menciona
    #: (`nociones_sueltas`): lo que las une con lo anterior no quedó escrito en Lean
    sueltas: list = field(default_factory=list)
    #: DE QUÉ DEPENDE (19-12-2026, `revisor/dependencias.py`). Las hipótesis que usa su
    #: prueba, dichas por Lean: [[nombre, quién la puso, de dónde]]; None, no se leyó
    usa: Optional[list] = None
    #: lo que puso el sistema al traducir y de lo que depende: {nombre: "" si lo usa él, o
    #: el paso por el que le llega}
    del_sistema: dict = field(default_factory=dict)
    #: los pasos que Lean NO confirmó y de los que sale este, por sí mismo o por otros: que se
    #: siga de ellos no dice que ellos valgan
    sin_confirmar: list = field(default_factory=list)
    #: lo que se siguió con algo del sistema delante se vuelve a intentar sin ello
    #: (`sin_lo_del_sistema`). «no»: y no cerró; «tiempo»: no se llegó a intentar; "": cerró
    #: también así, o no había nada suyo
    sin_ello: str = ""
    #: «limpio», «si_vale», «no_comprobado», «vacio» o «no_se_sabe» (las clases de
    #: `dependencias.py`); "" si no es un paso que se siga
    depende: str = ""
    #: lo que puso el sistema y dice YA el paso para sus mismos objetos, con lo de delante como
    #: premisas (20-12-2026, `dependencias.lo_que_dice_de_los_suyos`): por eso no está comprobado
    lo_afirma: list = field(default_factory=list)


# ═══════════════════════════════════════════════════════════════════════════
# LA SESIÓN
# ═══════════════════════════════════════════════════════════════════════════
def _limpia(r) -> bool:
    """Cerró de verdad: sin error y sin aviso de `sorry`."""
    if r is None or r.clase == "error":
        return False
    for m in r.mensajes or []:
        if (m or {}).get("severity") == "error":
            return False
        if _USA_SORRY.search(" ".join(str((m or {}).get("data") or "").split())):
            return False
    return True


#: LATIDOS POR INTENTO (20-11-2026). Cortar un comando por tiempo deja la sesión
#: inservible (el hilo lector sigue vivo); el límite de Lean no: para la táctica
#: con un error limpio. Es EL MISMO del compilado final (el de siempre, 200 000):
#: así lo que cierra en la sesión cierra en el fichero, y al revés.
LATIDOS_POR_INTENTO = 200000
#: las tácticas que pueden entrar en bucle (la familia de `simp` ante una
#: igualdad que se contiene a sí misma) o agotar los latidos: nunca dentro del
#: `first` de las seguras, que tumbarían entero
#: PARTIR LAS CITAS (21-11-2026): una cita con la conclusión en conjunción detrás
#: de un ∀ (`∀ W H, CK W → EH W ∧ AP (S H W) W`, el Lema 3.3 del Teorema A con
#: Haiku) no la proyecta `solve_by_elim`, y `aesop` tampoco; con `imp_and` y
#: `forall_and` (equivalencias) se parte en una cita por pieza, y `subst_vars`
#: cambia `Δ` por `S Γ Ω`. Medido en p1: cierra con 100 000 latidos y no con
#: 50 000; con `solve_by_elim` en vez de `aesop` se agota a los 200 000.
PARTIR = "try simp only [imp_and, forall_and] at *\ntry subst_vars\naesop"
_ARRIESGADAS = frozenset({"simp_all", "norm_num [*] at *", "norm_num at *",
                          "simp only [*]\nring", "aesop", PARTIR, PARIDAD})
#: las arriesgadas que necesitan más que las demás (medido)
_LATIDOS_PROPIOS = {PARTIR: 100000}
#: lo que tumba un `first` entero en vez de pasar a la rama siguiente: Lean no
#: deja atrapar las excepciones de tiempo de ejecución (recursión, latidos)
_EXCEPCION_DE_EJECUCION = re.compile(r"maximum recursion depth|heartbeats|deterministic",
                                     re.I)


#: con el `first` caído, cada táctica suelta con un presupuesto pequeño: lo que
#: acierta es rápido (décimas, medido), lo que fracasa quemaba los 200 000 enteros
#: (~19 s cada uno; 404 comandos y 777 s en el Teorema A de Haiku). Lo que se
#: encuentra se certifica igual en el fichero, con el presupuesto normal.
LATIDOS_EN_CAIDA = 20000
LATIDOS_ARRIESGADAS = 50000
#: el tope de una revisión entera; lo que no se alcanza dice «no se llegó a mirar»
TIEMPO_MAXIMO_POR_PRUEBA = 600
_MARCA_GANA = "NLE-GANA "


def _cmd(texto: str, latidos: Optional[int] = None) -> str:
    return ("set_option autoImplicit false in\n"
            "set_option maxHeartbeats %d in\n" % (latidos or LATIDOS_POR_INTENTO) + texto)


def modulos_que_existen(modulos: list, raiz=None) -> list:
    import os
    from nucleo.rutas import RAIZ
    base = os.path.join(str(raiz or RAIZ), ".lake", "packages", "mathlib")
    out = []
    for m in modulos:
        # `modulo_exacto` da None si el nombre no es el completo, y `modulo_de` da ""
        # si no consta: los dos significan «ningún módulo». Un None aquí tumbaba la
        # revisión entera («'NoneType' object has no attribute 'split'», el Teorema 5.1
        # de un documento de 24 pruebas, 07-12-2026)
        if not m or not isinstance(m, str):
            continue
        ruta = os.path.join(base, *m.split(".")) + ".lean"
        if m.startswith("Mathlib.") and os.path.exists(ruta) and m not in out:
            out.append(m)
    return out


def _matar(p) -> None:
    """Mata el árbol de un proceso de `lake env repl`, como `SesionLean.cerrar`."""
    if p is None:
        return
    try:
        from nucleo.lean.client import LeanClient
        LeanClient._kill_process_tree(p.pid)
    except Exception:                                   # noqa: BLE001
        logger.debug("no se pudo matar el árbol de %s", getattr(p, "pid", "?"), exc_info=True)
    try:
        p.kill()
    except Exception:                                   # noqa: BLE001
        pass


def _proceso_nuevo(sesion):
    """Una SesionLean nueva y abierta si `sesion` es una de verdad que ya importó una cabecera;
    si no (la primera cabecera, o una sesión fingida), None."""
    from nucleo.lean.sesion import SesionLean
    if isinstance(sesion, SesionLean) and getattr(sesion, "_nle_importado", False):
        return SesionLean(raiz=sesion.raiz, repl=sesion.repl).abrir()
    return None


def abrir_cabecera(sesion, modulos: list, aceptar=None) -> tuple:
    """(env, motivo). Carga la cabecera y corre un CONTROL TRIVIAL: si un import
    no existe, la sesión devuelve un env sin avisar y todo lo de detrás da
    «expected token» (visto el 19-11). Sin control, todos los pasos saldrían ❔.

    CADA CABECERA NUEVA, EN UN PROCESO NUEVO (20-12-2026, medido con un vigilante de memoria):
    Lean proyecta los ficheros de Mathlib desde el disco la primera vez que un proceso los
    importa; la segunda los COPIA a su memoria. Volver a abrir la cabecera en el mismo REPL, con
    un módulo más, lo subía de 0,22 a 3,11 GB, e `import Mathlib` detrás, a más de 5 GB en 4 s: una
    revisión llegó a 11,3 GB con el equipo a 0,6 GB de quedarse sin memoria. Si la sesión ya cargó
    una cabecera, la nueva se abre en otro proceso; solo si carga, pasa el control y `aceptar(sesión,
    env)` —si se da— dice que sirve, sustituye al viejo, que se cierra. Si no, el viejo sigue como
    estaba y su entorno vale."""
    nueva = _proceso_nuevo(sesion)
    donde = nueva or sesion
    motivo = ""
    try:
        r = donde.comando("\n".join("import " + m for m in modulos), env=None)
        if r.env is None or r.clase == "error":
            motivo = "la cabecera no cargó: %s" % (r.error or r.clase)
        else:
            c = donde.comando("example : (2 : ℤ) + 2 = 4 := by norm_num", env=r.env)
            if not _limpia(c):
                motivo = "el control trivial falló tras cargar la cabecera: %s" % (
                    c.error or c.clase)
            elif aceptar is not None and not aceptar(donde, r.env):
                motivo = "con esa cabecera tampoco tipa lo que se buscaba"
    except Exception as e:                      # noqa: BLE001 — el proceso nuevo murió a mitad
        if nueva is None:
            raise                               # el de la sesión: como siempre, sube
        motivo = "la cabecera nueva no se pudo abrir: %s" % " ".join(str(e).split())[:200]
    if motivo:
        if nueva is not None:
            nueva.cerrar()
        return None, motivo
    if nueva is not None:                       # el proceso nuevo pasa a ser el de la sesión
        vieja, sesion.p, nueva.p, sesion.env = sesion.p, nueva.p, None, None
        _matar(vieja)
    try:
        sesion._nle_importado = True
    except AttributeError:                      # una sesión que no admite atributos nuevos
        pass
    return r.env, ""


_DESCONOCIDO = __import__("re").compile(r"Unknown (?:identifier|constant) `([^`]+)`")


#: «unexpected token 'GL'; expected '_' or identifier»: el nombre que eligió el
#: modelo es una palabra reservada en esta Mathlib (notación o palabra clave)
_RESERVADO = re.compile(r"unexpected token '([^'\s]+)'; expected [^.]*\bidentifier")
_PARECE_NOMBRE = re.compile(r"^[^\W\d][\w'!?]*$")
#: «failed to synthesize MeasurableSpace PV»: la prueba habla de medidas (o de
#: una topología…) sobre un tipo abstracto, que no trae ninguna estructura
#: Lean 4.29 dice «failed to synthesize instance of type class MeasurableSpace PV
#: Hint: …» (medido el 20-11-2026); las versiones anteriores, sin «instance of
#: type class»
_SIN_INSTANCIA = re.compile(r"failed to synthesize (?:instance of type class |instance )?"
                            r"(.+?)(?= Hint:| Additional diagnostic| \(deterministic|$)")
_CLASE_SOBRE = re.compile(r"^[A-Z][\w.]*((?:\s+(?:«[^»]+»|[^\s()«»]+))+)$")
_ES_TIPO = re.compile(r"^\s*(?:Type|Sort)\b")


#: ESTRUCTURAS QUE TODO TIPO ADMITE (la discreta, la trivial, la decidibilidad
#: clásica): suponer una no cambia lo que se demuestra —«para toda topología, Q»
#: da Q con la topología del paper—, así que se suponen aunque las pida un paso.
#: Las demás (`Group`, `Fintype`, `Nonempty`, `T2Space`…) DICEN algo del tipo:
#: «∀ X [Fintype X], P» es «X finito → P», otro teorema (21-11-2026, la revisión
#: adversarial: con `Fintype X` supuesta, «toda f : X → X inyectiva es
#: sobreyectiva», que es falso, podía salir «verdadero»). Esas solo se suponen si
#: las pide el ENUNCIADO mismo (sus variables, hipótesis y conclusión: `Γ :
#: Subgroup G` presupone `Group G`), nunca por lo que pida un paso o una cita.
#: Y LAS OPERACIONES SIN AXIOMAS (28-11-2026): `a - b := a`, `a + b := a`, `a * b := a`
#: y `-a := a` existen en cualquier tipo, también en el vacío, así que «para toda
#: resta, Q» es tratar la resta como una operación abstracta más. Con Haiku, el
#: Lema 2.1 del paper modelo escribió `f q - c` sobre elementos de
#: un tipo abstracto y la base entera caía. `Zero` y `One` no: piden un elemento.
_UNIVERSALES = frozenset({"TopologicalSpace", "MeasurableSpace", "UniformSpace", "Bornology",
                          "DecidableEq", "PseudoMetricSpace", "MetricSpace",
                          "PseudoEMetricSpace", "EMetricSpace",
                          "Sub", "Add", "Mul", "Neg"})
#: `HSub X X ?m` (lo que pide Lean al restar en X) es la resta de X: `Sub X`
_HETEROGENEA = re.compile(r"^H(Sub|Add|Mul) (\S+) (\S+) (?:\?m\.\d+|\S+)$")


def _homogenea(clase: str) -> str:
    """`HSub X X ?m.17` → `Sub X` (lo mismo con HAdd y HMul); lo demás, tal cual."""
    m = _HETEROGENEA.match((clase or "").strip())
    if m and m.group(2) == m.group(3):
        return "%s %s" % (m.group(1), m.group(2))
    return (clase or "").strip()


#: LOS NÚMEROS SOBRE LOS QUE SE DEFINE UNA ESTRUCTURA (28-11-2026): `Module ℝ V` es una
#: estructura sobre V —como `Group G`—, no algo que se diga de ℝ. Con Haiku, el
#: Corolario 1.1 del paper modelo la presuponía en cinco nociones y,
#: sin suponerla, la base perdía nueve piezas, entre ellas la variable K.
_ESCALARES = frozenset({"ℝ", "ℂ", "ℚ", "ℤ", "ℕ", "ℝ≥0", "ℝ≥0∞", "NNReal", "ENNReal",
                        "Real", "Complex"})


def instancia_sobre_abstractos(clase: str, f: Formal, con_escalares: bool = False) -> bool:
    """¿`clase` es `C T₁ … Tₙ` con cada Tᵢ un TIPO ABSTRACTO de la prueba? Sobre
    un tipo concreto NUNCA se supone nada: `Fintype ℝ` es falsa y con ella se
    demuestra todo. Qué clases, además, lo dice `_UNIVERSALES`.

    Con `con_escalares` (solo lo que presupone el ENUNCIADO), los argumentos de
    delante pueden ser también números (`_ESCALARES`), pero el último —el tipo que
    lleva la estructura— tiene que ser abstracto: `Module ℝ V` sí, `Module V ℝ` no."""
    m = _CLASE_SOBRE.match((clase or "").strip())
    if not m:
        return False
    tipos = {v.nombre for v in list(f.abstractos) + list(f.variables)
             if _ES_TIPO.match(v.tipo or "")}
    args = m.group(1).split()
    if not args:
        return False
    if con_escalares:
        return args[-1] in tipos and all(a in tipos or a in _ESCALARES for a in args[:-1])
    return all(a in tipos for a in args)


#: LOS QUE SE ESCRIBEN CON `open Set` O `open Filter` (29-11-2026, el banco de generalidad:
#: Munkres 13.1 escribió `(univ : Set X)`; el índice da decenas de lecturas de `univ` y
#: ninguna se elegía). Solo estos, que en un texto de matemáticas no son otra cosa
_PREFERIDOS = {"univ": "Set.univ", "atTop": "Filter.atTop", "atBot": "Filter.atBot",
               "Tendsto": "Filter.Tendsto", "Eventually": "Filter.Eventually",
               "Icc": "Set.Icc", "Ico": "Set.Ico", "Ioc": "Set.Ioc", "Ioo": "Set.Ioo",
               "Ici": "Set.Ici", "Iic": "Set.Iic", "Ioi": "Set.Ioi", "Iio": "Set.Iio",
               "preimage": "Set.preimage"}


def _cualificar(f: Formal, desconocidos) -> list:
    """Los nombres que Lean no conoce porque se escribieron SIN su espacio de
    nombres (`IsProbabilityMeasure` por `MeasureTheory.IsProbabilityMeasure`, el
    Teorema A con Haiku, 20-11-2026): si el índice de Mathlib da UNA sola lectura
    cualificada, se escribe esa en toda la formalización y se avisa. Un nombre
    que el índice tiene tal cual (`MulAut`) no se toca —le falta su módulo, y
    `Equiv.Perm.MulAut` sería otra cosa—, ni uno con varias lecturas: elegir
    entre ellas sería adivinar. Devuelve los nombres completos escritos.

    UN NOMBRE DE LA PROPIA PRUEBA NUNCA (29-11-2026, el banco de generalidad: en Artin
    2.2.9, `G : Group` no tipó, la variable `a : G` tampoco, y «Unknown identifier `a`» se
    «cualificó» como `PNat.XgcdType.a` en toda la formalización). Las variables, las
    nociones, los objetos de los pasos y los ids son de la prueba, no de Mathlib."""
    from nucleo.lean.nombres import con_nombre_corto, nombre_completo
    from nucleo.revisor.formal import renombrar
    propios = ({v.nombre for v in list(f.variables) + list(f.abstractos)}
               | {v.nombre for pf in f.pasos.values() for v in pf.nuevas}
               | {h for h, _p in f.hipotesis} | {c for c, _p, _f in f.citados})
    hechos = []
    for n in dict.fromkeys(desconocidos):
        if not n or n in propios:
            continue
        if n in _PREFERIDOS and renombrar(f, n, _PREFERIDOS[n]):
            hechos.append(_PREFERIDOS[n])
            f.avisos.append("%s se escribió sin su espacio de nombres (como con `open`): en "
                            "Lean, %s." % (n, _PREFERIDOS[n]))
            continue
        if nombre_completo(n) == n:
            continue
        largos = [x for x in con_nombre_corto(n.rsplit(".", 1)[-1]) if x.endswith("." + n)]
        if len(largos) == 1 and renombrar(f, n, largos[0]):
            hechos.append(largos[0])
            f.avisos.append("%s se escribió sin su espacio de nombres: en Lean, %s."
                            % (n, largos[0]))
    return hechos


def _supuestas(f: Formal) -> set:
    return {v.tipo for v in f.abstractos if v.nombre.startswith("inst_nle_")}


def _suponer_instancia(f: Formal, clase: str) -> None:
    """Una instancia más en la base, con su aviso (`inst_nle_1`, `inst_nle_2`…: la
    base las pone en cuanto sus tipos están declarados, `formal.en_orden`). El
    veredicto las nombra (`texto.veredictos`, `supuestas`)."""
    from nucleo.revisor.formal import Variable
    usados = [int(v.nombre[9:]) for v in f.abstractos
              if v.nombre.startswith("inst_nle_") and v.nombre[9:].isdigit()]
    f.abstractos.append(Variable("inst_nle_%d" % (max(usados, default=0) + 1), clase))
    if clase.split()[0] in _UNIVERSALES:
        f.avisos.append("La prueba usa una estructura de %s sobre un tipo abstracto, que "
                        "todo tipo admite: se supone una cualquiera, y lo que Lean "
                        "comprueba vale para todas." % clase)
    else:
        f.avisos.append("El enunciado presupone una estructura de %s sobre un tipo "
                        "abstracto (lo pide lo que dice): se supone, y lo que Lean "
                        "comprueba vale para los que la tienen." % clase)


def _deshacer_instancias(f: Formal, clases) -> None:
    """Quita las instancias supuestas de estas clases y sus avisos."""
    clases = set(clases)
    f.abstractos = [v for v in f.abstractos
                    if not (v.nombre.startswith("inst_nle_") and v.tipo in clases)]
    f.avisos = [a for a in f.avisos if not any("estructura de %s " % c in a for c in clases)]


def _base_tipa(sesion, env, f: Formal) -> bool:
    from nucleo.revisor.formal import base
    return _limpia(sesion.comando(
        _cmd(Declaracion("base", "_nle_base", base(f), "True").texto("trivial")), env=env))


#: LA BASE, PIEZA A PIEZA (28-11-2026). La base va delante de todas las declaraciones:
#: una sola pieza que no tipa —con Haiku, una cita de la Proposición 4.1 del paper modelo
#: escrita con una `B` que no declaró— dejaba los 18 pasos sin
#: mirar. En las grabaciones, 6 de 26 revisiones murieron en la base, cada una por
#: una cosa (un nombre sin espacio de nombres, un token, una instancia, `ℙ`, `ℂ`).
#: Cuando nada la repara, la primera pieza que no tipa se deja FUERA, como un paso
#: que no tipa, y se sigue. Lo que se sigue sin ella se sigue con ella (son
#: argumentos, no axiomas); con algo fuera no se certifica ninguna refutación.
MAX_FUERA_DE_LA_BASE = 12


def _texto_de_error(r) -> str:
    return " ".join(" ".join(str((m or {}).get("data") or "")
                             for m in r.mensajes or []).split())


def _primera_que_no_tipa(sesion, env, bs: list):
    """El índice de la primera pieza de `bs` que no tipa con las de delante; -1 si
    tipa entera; None si ni la base vacía tipa (eso es la cabecera, no una pieza).
    Por bisección sobre los prefijos: si uno no tipa, tampoco ninguno más largo,
    porque cada ligadura se elabora con las de delante."""
    def tipa(k: int) -> bool:
        return _limpia(sesion.comando(_cmd(Declaracion("base", "_nle_base", bs[:k], "True")
                                           .texto("trivial")), env=env))
    if tipa(len(bs)):
        return -1
    if not tipa(0):
        return None
    bien, mal = 0, len(bs)
    while mal - bien > 1:
        medio = (bien + mal) // 2
        if tipa(medio):
            bien = medio
        else:
            mal = medio
    return mal - 1


_PIEZA = {"externo": "la cita", "hip": "la hipótesis", "abstracto": "la noción",
          "var": "la variable"}


#: NOTACIONES CON ALCANCE (28-11-2026): Mathlib las declara `scoped` y, sin abrir su
#: espacio de nombres, no existen. Con Haiku, la Proposición 4.1 del paper modelo
#: escribió `ℙ ℂ (Fin (n + 1) → ℂ)` —la proyectivización, bien
#: escrita— y la base no tipaba. Se escriben por su nombre según cuántos argumentos
#: llevan: `ℙ K V` es la proyectivización; `ℙ s` es ambigua (en probabilidad, la
#: medida) y no se toca. (token, argumentos mínimos, nombre, módulo)
_CON_ALCANCE = [
    ("ℙ", 2, "Projectivization", "Mathlib.LinearAlgebra.Projectivization.Basic"),
    ("𝓝", 1, "nhds", "Mathlib.Topology.Defs.Filter"),
]
_ABRE = {"(": ")", "⟨": "⟩", "{": "}"}
_SEPARA = set(" \t,:;=<>≤≥≠∧∨¬↔→←×+*/^|•∘≃≅⁻¹∈∉⊆⊂∪∩\\") | {")", "]", "⟩", "}", "-"}


def _argumentos_detras(texto: str, i: int) -> int:
    """Cuántos argumentos lleva lo que está aplicado en `texto[:i]` (`i` justo tras el
    nombre): átomos y grupos `( )`, `⟨ ⟩`, `{ }` hasta un operador o un cierre. -1 si
    sigue un `[` (`𝓝[s] x` es otra notación)."""
    n, j, L = 0, i, len(texto)
    while True:
        while j < L and texto[j] in " \t":
            j += 1
        if j >= L or texto[j] in _SEPARA:
            return n
        if texto[j] == "[":
            return -1 if n == 0 else n
        if texto[j] in _ABRE:
            abre, cierra, prof = texto[j], _ABRE[texto[j]], 0
            while j < L:
                prof += (texto[j] == abre) - (texto[j] == cierra)
                j += 1
                if prof == 0:
                    break
        else:
            while j < L and texto[j] not in _SEPARA and texto[j] not in _ABRE and texto[j] != "[":
                j += 1
        n += 1


def _expandir_con_alcance(f: Formal, error: str, probados: set) -> list:
    """Las notaciones con alcance del error, escritas por su nombre allí donde llevan
    los argumentos que piden. Devuelve [(token, nombre, módulo)] de las cambiadas."""
    import re
    from nucleo.revisor.formal import renombrar
    hechas = []
    desconocidos = set(_DESCONOCIDO.findall(error))
    for token, minimo, nombre, modulo in _CON_ALCANCE:
        if token not in desconocidos or token in probados:
            continue
        probados.add(token)
        textos = [v.tipo for v in list(f.abstractos) + list(f.variables)]
        textos += [p for _i, p in f.hipotesis] + [p for _i, p, _f in f.citados]
        textos += [f.conclusion] + [p.prop for p in f.pasos.values()]
        textos += [v.tipo for p in f.pasos.values() for v in p.nuevas]
        usos = [_argumentos_detras(t, m.end()) for t in textos if t
                for m in re.finditer(r"(?<![\w.'])%s(?![\w'])" % re.escape(token), t)]
        if usos and all(u >= minimo for u in usos) and renombrar(f, token, nombre):
            f.avisos.append("%s es notación de Mathlib con alcance (hay que abrir su espacio "
                            "de nombres): se escribió por su nombre, %s." % (token, nombre))
            hechas.append((token, nombre, modulo))
    return hechas


def _usado_como_tipo(nombre: str, f: Formal) -> bool:
    """¿La formalización escribe `nombre` como un TIPO (`Set ℙ`, `ℙ → Prop`, `(x : ℙ)`),
    sin aplicarlo a nada, en el tipo de una noción, una variable o un objeto?"""
    import re
    patron = re.compile(r"(?<![\w.'])%s(?![\w'])\s*(?=$|[)\]},→×]|->)" % re.escape(nombre))
    tipos = [v.tipo for v in list(f.abstractos) + list(f.variables)]
    tipos += [v.tipo for p in f.pasos.values() for v in p.nuevas]
    return any(patron.search(t or "") for t in tipos)


def _suponer_tipos_desconocidos(f: Formal, error: str, probados: set) -> list:
    """LO QUE SE USA COMO TIPO Y MATHLIB NO DECLARA (28-11-2026): en la Proposición 4.1
    con Haiku, `ℙ` (el espacio proyectivo) en doce nociones, y la base no tipaba.
    Se declara como un tipo abstracto más: lo que Lean comprueba vale para cualquier
    tipo, en particular para el del texto. Devuelve los nombres declarados."""
    from nucleo.revisor.formal import Variable
    nuevos = []
    for n in dict.fromkeys(_DESCONOCIDO.findall(error)):
        if n in probados or modulo_de_nombre(n) or not _usado_como_tipo(n, f):
            continue
        probados.add(n)
        f.abstractos.insert(0, Variable(n, "Type"))
        f.avisos.append("La formalización usa %s como un tipo y Mathlib no lo declara: se "
                        "toma como un tipo abstracto, y lo que Lean comprueba vale para "
                        "cualquiera." % n)
        nuevos.append(n)
    return nuevos


def _dejar_fuera_de_la_base(sesion, env, f: Formal) -> str:
    """Deja fuera de la base la primera pieza que no tipa con las de delante, lo
    apunta en `Formal.fuera_de_la_base` y en los avisos, y devuelve su nombre ("" si
    no hay ninguna que quitar o ya van `MAX_FUERA_DE_LA_BASE`)."""
    from nucleo.revisor.formal import base
    if len(f.fuera_de_la_base) >= MAX_FUERA_DE_LA_BASE:
        return ""
    bs = base(f)
    k = _primera_que_no_tipa(sesion, env, bs)
    if k is None or k < 0 or bs[k].rol not in _PIEZA:
        return ""
    b = bs[k]
    error = _texto_de_error(sesion.comando(_cmd(Declaracion(
        "base", "_nle_base", bs[:k + 1], "True").texto("trivial")), env=env))
    if b.rol == "externo":
        f.citados = [c for c in f.citados if c[0] != b.nombre]
    elif b.rol == "hip":
        f.hipotesis = [h for h in f.hipotesis if h[0] != b.nombre]
        if b.ref and b.ref not in f.hipotesis_fuera:
            f.hipotesis_fuera.append(b.ref)
    elif b.rol == "abstracto":
        f.abstractos = [v for v in f.abstractos if v.nombre != b.nombre]
    else:
        f.variables = [v for v in f.variables if v.nombre != b.nombre]
    corto = error.split(" Note:")[0].split(" Hint:")[0][:160] or "no tipa"
    f.fuera_de_la_base.append([b.rol, b.nombre, b.tipo, error[:300]])
    f.avisos.append("No se pudo escribir en Lean %s %s (Lean dice: %s). Se deja fuera de lo "
                    "que tienen delante todos los pasos, que se juzgan sin ella; lo que se "
                    "siga sin ella también se sigue con ella, pero ningún paso puede salir "
                    "«No se sigue» ni el enunciado «falso» por esa falta."
                    % (_PIEZA[b.rol], b.nombre, corto))
    return b.nombre


def _instancias_que_faltan(error: str, f: Formal, del_enunciado: bool = False) -> list:
    """Las instancias que el error pide y que se pueden suponer: las de
    `_UNIVERSALES` siempre; las demás solo si el error es del ENUNCIADO."""
    ya = _supuestas(f)
    clases = [_homogenea(c) for c in _SIN_INSTANCIA.findall(error)]
    return list(dict.fromkeys(
        c for c in clases
        if instancia_sobre_abstractos(c, f, con_escalares=del_enunciado) and c not in ya
        and (del_enunciado or c.split()[0] in _UNIVERSALES)))


def _errores_de(r) -> str:
    """El texto de los errores de una respuesta (vacío si no los hay)."""
    if r.env is not None and r.clase != "error":
        return ""
    return " ".join(" ".join(str((m or {}).get("data") or "") for m in r.mensajes or []
                             if (m or {}).get("severity") == "error").split()) or (
        r.error or "error")


def _lo_que_presupone_el_enunciado(sesion, env, f: Formal) -> list:
    """Las instancias que pide el ENUNCIADO solo (nociones, variables, hipótesis
    y conclusión, sin lo citado): esas son de lo que dice, y se pueden suponer
    aunque digan algo del tipo (`Γ : Subgroup G` presupone `Group G`)."""
    from nucleo.revisor.formal import base
    solo = [b for b in base(f) if b.rol != "externo"]
    d = Declaracion("enunciado", "_nle_enunciado", solo, f.conclusion or "True")
    return _instancias_que_faltan(_errores_de(sesion.comando(_cmd(d.texto("sorry")),
                                                             env=env)), f, del_enunciado=True)


def _no_tipa(sesion, env, lect: Lectura, f: Formal, pid: str, con_prop: bool = True) -> str:
    """"" si la proposición de `pid` tipa en su contexto, con los objetos que el
    propio paso introduce (un «obtiene» habla de ellos); si no, el error. Con
    `con_prop=False`, solo sus objetos. La declaración es la de `_decl_de_tipado`: la misma que
    se elabora con Mathlib entera si no tipa (`completar_cabecera`)."""
    try:
        d = _decl_de_tipado(lect, f, pid, con_prop)
    except Exception as e:                  # noqa: BLE001 — un paso que no está en la lectura
        return "no se pudo montar su contexto (%s)" % e
    r = sesion.comando(_cmd(d.texto("trivial")), env=env)
    if r.env is not None and r.clase != "error":
        return ""
    error = " ".join(" ".join(str((m or {}).get("data") or "")
                              for m in r.mensajes or []).split())
    return error or r.error or "no tipa"


def cosechar_instancias(sesion, env, lect: Lectura, f: Formal, maximo: int = 8,
                        limite: Optional[float] = None) -> list:
    """La pasada previa por los pasos, ANTES de decidir nada, para que todas las
    declaraciones —y el fichero final— lleven la misma base:

    · las instancias que piden sobre tipos abstractos (en el Teorema A, `IsCompact
      C` pide `TopologicalSpace PV`) se suponen en la base;
    · lo que no tipa por otra cosa se deja FUERA de lo que tienen delante los
      demás (`Formal.no_tipan`; sus objetos también, si no tipan): 20-11-2026, p8
      del Teorema A con Haiku no tipaba y los 17 pasos de detrás caían con él.

    Cada hecho de una razón, antes que su paso (el máximo de un paso lleva sus
    hechos). Devuelve las instancias supuestas."""
    nuevas, fuera = [], []
    for p in lect.pasos:
        if limite and time.time() > limite:
            break                           # `decidir` dirá «no se llegó a mirar»
        for pid in ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)] + [p.id]:
            if not (f.pasos.get(pid) and f.pasos[pid].prop):
                continue
            error, vueltas = _no_tipa(sesion, env, lect, f, pid), 0
            while error and vueltas < 3:    # un paso puede pedir más de una
                faltan = _instancias_que_faltan(error, f) if len(nuevas) < maximo else []
                if not faltan:
                    break
                for c in faltan:
                    _suponer_instancia(f, c)
                # ¿sigue tipando la base? (`Module R M` necesita `AddCommGroup M`
                # delante): si no, detrás de las de la persona; si tampoco, se
                # deshace y el paso queda fuera (la revisión adversarial, 21-11)
                if not _base_tipa(sesion, env, f):
                    antes = f.instancias_tarde
                    f.instancias_tarde = True
                    if antes or not _base_tipa(sesion, env, f):
                        f.instancias_tarde = antes
                        _deshacer_instancias(f, faltan)
                        break
                nuevas += faltan
                vueltas += 1
                error = _no_tipa(sesion, env, lect, f, pid)
            if error:
                f.no_tipan.append(pid)
                fuera.append(pid)
                if ".r" not in pid and f.pasos[pid].nuevas and _no_tipa(
                        sesion, env, lect, f, pid, con_prop=False):
                    f.objetos_fuera.append(pid)
    if fuera:
        f.avisos.append("No se pudo escribir en Lean lo que dice%s %s: se deja fuera de lo "
                        "que tienen delante los pasos siguientes, que se juzgan sin ello (y "
                        "ninguno puede salir «No se sigue» por esa falta)."
                        % ("n" if len(fuera) > 1 else "", ", ".join(fuera)))
    return nuevas


#: NOTACIONES QUE `modulo_de` NO CONOCE (28-11-2026): no son nombres de Mathlib sino
#: notación, y la cabecera recortada no las trae. Con Haiku, la Proposición 4.1 del
#: paper modelo usaba `ℂ` en una noción abstracta y la base entera
#: caía con «Unknown identifier `ℂ`»
_NOTACIONES = {
    "ℂ": "Mathlib.Data.Complex.Basic",
    "ℝ≥0": "Mathlib.Data.NNReal.Basic",
    "ℝ≥0∞": "Mathlib.Data.ENNReal.Basic",
    # LOS NOMBRES QUE SE EXPORTAN DE UNA CLASE (29-11-2026, el banco de generalidad: Pugh
    # escribió `dist` y la base no lo conocía): el índice no los tiene con su nombre
    # corto (`Dist.dist`), y su búsqueda aproximada daba módulos de otra cosa
    "dist": "Mathlib.Topology.MetricSpace.Pseudo.Defs",
    "nhds": "Mathlib.Topology.Defs.Filter",
    "𝓝": "Mathlib.Topology.Defs.Filter",
    "ZMod": "Mathlib.Data.ZMod.Basic",
}


def modulo_de_nombre(nombre: str):
    """El módulo que declara un nombre desconocido o una notación, o None."""
    from nucleo.lean.nombres import modulo_de
    return _NOTACIONES.get(nombre) or modulo_de(nombre)


def modulo_exacto(nombre: str):
    """El módulo que declara EXACTAMENTE ese nombre (o uno de la tabla), o None. La
    búsqueda del índice es aproximada por el nombre corto: `univ` daba
    `Rack.toEnvelGroup.univ` (de Mathlib.Algebra.Quandle) y `nhds` daba
    `ContinuousLinearEquiv.nhds`. Para los nombres de los PASOS, que no han fallado en la
    base, solo se añade un módulo si el nombre es ese (29-11-2026)."""
    from nucleo.lean.nombres import modulo_de, nombre_completo
    if nombre in _NOTACIONES:
        return _NOTACIONES[nombre]
    return modulo_de(nombre) if nombre_completo(nombre) == nombre else None


#: «type expected, got (Group : Type ?u.2 → Type ?u.2)»: una variable declarada con una
#: CLASE como tipo (`G : Group`) en vez de un tipo con esa estructura
_CLASE_COMO_TIPO = re.compile(r"type expected, got\s*\(([\w.']+)\s*:\s*(?:Type|Sort)[^)]*?→")


def _nombres_que_faltan_en_los_pasos(sesion, env, f: Formal) -> list:
    """Los nombres que Lean no conoce en los PASOS y en la CONCLUSIÓN (no en la base, que
    ya tipó), sin contar los que declara la formalización. Un solo comando: todas las
    proposiciones en una conjunción, con la base y los objetos de los pasos delante.

    POR QUÉ (29-11-2026, el banco de generalidad): `reparar_cabecera` solo miraba la base.
    Con `ZMod` o `Filter.atTop` solo en los pasos y en la conclusión (Dummit-Foote 1.1.3,
    Pugh 2.12), su módulo no se añadía y 5 de 6 pasos salían «no se pudo escribir en
    Lean» por un import."""
    from nucleo.revisor.formal import Binder, base
    objetos, vistos = [], set()
    for pf in f.pasos.values():
        for v in pf.nuevas:
            if v.nombre not in vistos:
                vistos.add(v.nombre)
                objetos.append(Binder(v.nombre, v.tipo, "objeto", pf.id))
    props = [pf.prop for pf in f.pasos.values() if (pf.prop or "").strip()]
    props += [f.conclusion] if (f.conclusion or "").strip() else []
    if not props:
        return []
    prueba = Declaracion("pasos", "_nle_pasos", base(f) + objetos,
                         " ∧ ".join("(%s)" % p for p in props))
    r = sesion.comando(_cmd(prueba.texto("sorry")), env=env)
    declarados = ({v.nombre for v in list(f.variables) + list(f.abstractos)} | vistos
                  | {h for h, _p in f.hipotesis} | {c for c, _p, _f in f.citados})
    return [n for n in dict.fromkeys(_DESCONOCIDO.findall(_texto_de_error(r)))
            if n not in declarados]


def reparar_cabecera(sesion, modulos: list, f: Formal, intentos: int = 6) -> tuple:
    """(env, módulos, motivo). Abre la cabecera y comprueba que la BASE COMÚN
    —nociones abstractas, variables, hipótesis y lo citado— tipa. Si un nombre
    no se conoce, añade el módulo que lo declara y vuelve a abrir. Si un nombre
    de la prueba es una palabra reservada, lo escapa (`«GL»`); si falta una
    instancia sobre un tipo abstracto (`MeasurableSpace PV`), la supone como una
    noción abstracta más. Las dos cosas, en los avisos de la formalización.
    Si nada de eso la arregla, deja FUERA la primera pieza que no tipa (una cita,
    una hipótesis, una noción) y vuelve a mirar (`_dejar_fuera_de_la_base`).
    Solo devuelve un `env` cuya base TIPÓ.

    POR QUÉ (20-11-2026): Haiku escribió la energía del Teorema A con `ENNReal`
    y no pidió su módulo; como la base va en todas las declaraciones, los 19
    pasos salieron «no se pudo escribir en Lean» por un solo import. En otra
    corrida llamó `GL` a un tipo, y `GL` es notación de Mathlib: lo mismo."""
    from nucleo.lean.nombres import modulo_de
    from nucleo.revisor.formal import base, escapar_nombre
    env, motivo = abrir_cabecera(sesion, modulos)
    escapados, tipos_probados, con_alcance = set(), set(), set()
    intento, pasos_mirados = 0, False
    # ANTES DE DEJAR FUERA UNA PIEZA, UNA VEZ: ¿le falta un módulo que el error no nombra?
    # (`_con_lo_que_pide_lean`, 20-12-2026)
    pedido = False
    while True:
        if env is None:
            return None, modulos, motivo
        prueba = Declaracion("base", "_nle_base", base(f), "True")
        r = sesion.comando(_cmd(prueba.texto("trivial")), env=env)
        if _limpia(r):
            if not pasos_mirados:
                # la base tipa: ¿a los PASOS y a la conclusión les falta algún módulo?
                pasos_mirados = True
                faltan = _nombres_que_faltan_en_los_pasos(sesion, env, f)
                cualificados = _cualificar(f, faltan)
                nuevos = [m for m in modulos_que_existen(
                    [modulo_de(l) for l in cualificados]
                    + [modulo_exacto(n) for n in faltan if n not in cualificados])
                    if m not in modulos]
                if nuevos:
                    env2, motivo2 = abrir_cabecera(sesion, modulos + nuevos)
                    if env2 is not None:
                        modulos, env = modulos + nuevos, env2
                        continue            # la base, otra vez con la cabecera nueva
                elif cualificados:
                    continue                # solo cambiaron nombres: la base otra vez
            return env, modulos, ""
        error = _texto_de_error(r)
        fallo = ("la base común de la prueba no se pudo escribir en Lean "
                 "(fallo nuestro, no de la prueba): %s" % error[:400])
        if intento == intentos:
            # antes salía del bucle con el `env` de la última vuelta SIN mirar si
            # su base tipaba: los pasos caían luego uno a uno por lo mismo. Las
            # piezas que se dejan fuera no gastan intentos: cada una acorta la base
            if not pedido:
                pedido = True
                otra = _con_lo_que_pide_lean(sesion, env, modulos, f)
                if otra:
                    env, modulos = otra
                    continue
            if _dejar_fuera_de_la_base(sesion, env, f):
                continue
            return None, modulos, fallo
        intento += 1
        reservados = [t for t in _RESERVADO.findall(error)
                      if _PARECE_NOMBRE.match(t) and t not in escapados]
        if reservados:
            for t in reservados:
                escapados.add(t)
                if escapar_nombre(f, t):
                    f.avisos.append("El nombre %s es una palabra reservada en Mathlib "
                                    "(notación o palabra clave): en Lean se escribió «%s»."
                                    % (t, t))
            continue                        # la misma cabecera: solo cambian los nombres
        # UNA CLASE COMO TIPO (29-11-2026, el banco de generalidad: Artin 2.2.9, `G :
        # Group`): G pasa a ser un tipo con esa estructura, y todo lo demás tipa
        from nucleo.revisor.formal import clase_como_tipo
        if any(clase_como_tipo(f, c) for c in _CLASE_COMO_TIPO.findall(error)):
            continue                        # la misma cabecera: solo cambia la base
        # las universales, las pida quien las pida; las demás, solo si las pide
        # el enunciado mismo (no una cita: eso sería añadirle una hipótesis)
        instancias = (_instancias_que_faltan(error, f)
                      or _lo_que_presupone_el_enunciado(sesion, env, f))
        if instancias:
            for c in instancias:
                _suponer_instancia(f, c)
            continue                        # la misma cabecera: solo crece la base
        expandidas = _expandir_con_alcance(f, error, con_alcance)
        if expandidas:
            nuevos = [m for m in modulos_que_existen([m for _t, _n, m in expandidas])
                      if m not in modulos]
            if nuevos:
                modulos = modulos + nuevos
                env, motivo = abrir_cabecera(sesion, modulos)
            continue
        cualificados = _cualificar(f, _DESCONOCIDO.findall(error))
        if cualificados:
            nuevos = [m for m in modulos_que_existen([modulo_de(l) for l in cualificados])
                      if m not in modulos]
            if nuevos:
                modulos = modulos + nuevos
                env, motivo = abrir_cabecera(sesion, modulos)
            continue
        nuevos = modulos_que_existen([modulo_de_nombre(n) for n in _DESCONOCIDO.findall(error)])
        nuevos = [m for m in nuevos if m not in modulos]
        if not nuevos:
            if _supuestas(f) and not f.instancias_tarde:
                # las supuestas, detrás de las instancias de la persona (`Module R M`
                # necesita `AddCommGroup M` delante; la revisión adversarial, 21-11)
                f.instancias_tarde = True
                continue
            if _suponer_tipos_desconocidos(f, error, tipos_probados):
                continue                    # la misma cabecera: un tipo abstracto más
            if not pedido:
                pedido = True
                otra = _con_lo_que_pide_lean(sesion, env, modulos, f)
                if otra:
                    env, modulos = otra
                    continue
            if _dejar_fuera_de_la_base(sesion, env, f):
                continue
            return None, modulos, fallo
        modulos = modulos + nuevos
        env, motivo = abrir_cabecera(sesion, modulos)


#: LO QUE LA CABECERA RECORTADA NO TRAE, PREGUNTADO A LEAN (20-12-2026, el «visor» sobre las
#: revisiones grabadas). De los 110 pasos que salieron «no se pudo escribir en Lean» desde el
#: 28-11, 36 se escribían con Mathlib entera: no fallaba la prueba ni la traducción, faltaba un
#: import NUESTRO. La reparación de arriba no lo veía: solo entiende «Unknown identifier», y
#: junta todos los pasos en un comando (en un documento, un error de sintaxis en p3 escondía el
#: `Real.sqrt` de p7). Lean no nombra nada que reparar cuando lo que falta es una INSTANCIA
#: (`x ^ y` con exponente real: «failed to synthesize HPow ℝ ℝ»), un CAMPO («the environment
#: does not contain SimpleGraph.connectedComponentMk») o una NOTACIÓN (`ℕ∞`, `⌈x⌉`, `∀ᶠ`:
#: «expected token»). Con Mathlib entera la pieza se elabora, y Lean dice de qué módulos salen
#: las constantes de su enunciado —también las instancias que eligió— y los nodos de su
#: sintaxis (la notación). Se añaden los que la cabecera no tiene y la revisión sigue con la
#: cabecera recortada: las tácticas, igual de rápidas. Sonda en Lean:
#: tmp/hipotesis_19_12/pruebas/QueModulos.lean.
MARCA_CABECERA = "NLE-CABECERA"
#: como mucho, tantos módulos nuevos por revisión: cada uno alarga la carga de la cabecera
MAX_MODULOS_PEDIDOS = 8
_MODULO_LEAN = re.compile(r"^[A-Za-z_][\w.]*$")
#: lo que falla por NUESTRA parte al elaborar con Mathlib entera (el proceso, el tiempo, los latidos):
#: no es de cómo se escribió el paso, y no se dice nada de él (los revisores, 20-12-2026)
_FALLO_NUESTRO = re.compile(r"TIMEOUT tras|stdin:|la sesión no está abierta|respuesta no es JSON|"
                            r"heartbeats|deterministic|maximum recursion", re.I)


def _cadena_lean(s: str) -> str:
    """`s` como literal de cadena de Lean."""
    return '"%s"' % (s.replace("\\", "\\\\").replace('"', '\\"').replace("\r", "")
                     .replace("\n", "\\n").replace("\t", "\\t"))


def orden_de_modulos(nombre: str, texto: str) -> str:
    """La orden que va DETRÁS de la declaración `nombre` (su texto, `texto`): escribe
    «NLE-CABECERA <módulo>» por cada módulo de Mathlib del que sale una constante de su
    enunciado (también las instancias) o un nodo de su sintaxis (la notación)."""
    return (
        "open Lean Elab Command in\n"
        "#eval show CommandElabM Unit from do\n"
        "  let env ← getEnv\n"
        "  let mut ms : NameSet := {}\n"
        "  if let some ci := env.find? `«%s» then\n"
        "    for c in ci.type.getUsedConstants do\n"
        "      if let some i := env.getModuleIdxFor? c then\n"
        "        if let some m := env.header.moduleNames[i.toNat]? then\n"
        "          ms := ms.insert m\n"
        "  if let .ok stx := Parser.runParserCategory env `command %s then\n"
        "    for t in stx.topDown do\n"
        "      if let some i := env.getModuleIdxFor? t.getKind then\n"
        "        if let some m := env.header.moduleNames[i.toNat]? then\n"
        "          ms := ms.insert m\n"
        "  for m in ms.toList do\n"
        "    if (`Mathlib).isPrefixOf m then\n"
        "      logInfo m!\"%s {m}\"\n") % (nombre, _cadena_lean(texto), MARCA_CABECERA)


def orden_de_los_que_faltan(modulos: list) -> str:
    """La orden que escribe «NLE-CABECERA <módulo>» por cada uno de `modulos` que el entorno
    no tiene importado, ni directa ni indirectamente."""
    return (
        "open Lean Elab Command in\n"
        "#eval show CommandElabM Unit from do\n"
        "  let env ← getEnv\n"
        "  for m in [%s] do\n"
        "    if !(env.header.moduleNames.contains m) then\n"
        "      logInfo m!\"%s {m}\"\n") % (", ".join("`" + m for m in modulos), MARCA_CABECERA)


def _marcados(r) -> list:
    """Los módulos que escribió una de las dos órdenes de arriba."""
    out = []
    for m in (getattr(r, "mensajes", None) or []):
        txt = str((m or {}).get("data") or "").strip()
        if txt.startswith(MARCA_CABECERA + " "):
            out.append(txt.split(" ", 1)[1].strip())
    return out


def _abrir_aparte(sesion):
    """Otra SesionLean, abierta, para Mathlib entera si `sesion` es de verdad; si es fingida, ella."""
    from nucleo.lean.sesion import SesionLean
    if isinstance(sesion, SesionLean):
        return SesionLean(raiz=sesion.raiz, repl=sesion.repl).abrir()
    return sesion


def entorno_entero(sesion) -> tuple:
    """(sesión aparte, env, motivo, segundos) de Mathlib entera, EN OTRO PROCESO y una vez por
    revisión (lo cierra `cerrar_aparte`): en un proceso nuevo ocupa 0,65 GB; en el que ya cargó la
    cabecera recortada, más de 5 GB (ver `abrir_cabecera`). Tarda de 25 s a más de un minuto en el
    disco USB, y solo se abre si algo no tipó con la cabecera recortada."""
    guardado = getattr(sesion, "_nle_mathlib_entera", None)
    if guardado is not None and guardado[0] is not sesion and not getattr(guardado[0], "viva", True):
        cerrar_aparte(sesion)                   # murió: otra
        guardado = None
    if guardado is None:
        t = time.time()
        aparte = _abrir_aparte(sesion)
        env, motivo = abrir_cabecera(aparte, ["Mathlib"])
        guardado = (aparte, env, motivo, round(time.time() - t, 1))
        try:
            sesion._nle_mathlib_entera = guardado
        except AttributeError:                  # una sesión que no admite atributos nuevos
            pass
    return guardado


def cerrar_aparte(sesion) -> None:
    """Cierra el proceso de Mathlib entera, si se abrió y no es la propia sesión."""
    guardado = getattr(sesion, "_nle_mathlib_entera", None)
    if guardado is None:
        return
    try:
        del sesion._nle_mathlib_entera
    except AttributeError:
        pass
    if guardado[0] is not sesion:
        try:
            guardado[0].cerrar()
        except Exception:                       # noqa: BLE001
            logger.debug("no se pudo cerrar la sesión de Mathlib entera", exc_info=True)


def modulos_que_pide_lean(sesion, env, modulos: list, decls: list) -> tuple:
    """(módulos nuevos, {nombre de la declaración: error con Mathlib entera}, segundos).

    `decls`: declaraciones que no tiparon con la cabecera `modulos` (cuyo entorno es `env`).
    Cada una se elabora con Mathlib entera; de las que tipan, Lean dice de qué módulos salen sus
    piezas, y se devuelven los que `env` no tiene, sin los que ya trae otro de ellos. Las que ni
    así tipan no son de un import que falte: van con su error. Si lo que falla es la orden de
    los módulos (fallo nuestro), esa declaración no cuenta para nada."""
    t0 = time.time()
    if not decls:
        return [], {}, 0.0
    cuenta, ni_asi = {}, {}
    try:
        aparte, entera, motivo, _seg = entorno_entero(sesion)
        if entera is None:
            logger.info("revisor: Mathlib entera no cargó (%s)", motivo)
            return [], {}, round(time.time() - t0, 1)
        for d in decls:
            texto = d.texto("trivial")
            r = aparte.comando(_cmd(texto), env=entera)
            if _errores_de(r):
                if not _FALLO_NUESTRO.search(_errores_de(r)):
                    ni_asi[d.nombre] = _errores_de(r)
                continue
            r2 = aparte.comando(orden_de_modulos(d.nombre, texto), env=r.env)
            if _errores_de(r2):
                logger.warning("revisor: la orden de los módulos falló: %s", _errores_de(r2)[:300])
                continue
            for m in dict.fromkeys(_marcados(r2)):
                if _MODULO_LEAN.match(m):
                    cuenta[m] = cuenta.get(m, 0) + 1
        if not cuenta:
            return [], ni_asi, round(time.time() - t0, 1)
        # LOS MÁS PEDIDOS PRIMERO (los revisores, 20-12-2026): el tope corta, y cortaba por el
        # orden alfabético en que Lean los lista
        pedidos = sorted(cuenta, key=lambda m: -cuenta[m])
        r3 = sesion.comando(orden_de_los_que_faltan(pedidos), env=env)
    except Exception as e:                      # noqa: BLE001 — un extra: su fallo no se lleva la revisión
        logger.warning("revisor: falló la consulta a Mathlib entera (%s)", e)
        cerrar_aparte(sesion)
        return [], {}, round(time.time() - t0, 1)
    faltan = [] if _errores_de(r3) else _marcados(r3)
    from nucleo.lean import alcance
    if alcance.disponible():                    # sin los que ya trae otro de los que faltan
        faltan = [m for m in faltan
                  if not any(o != m and m in alcance.alcanza([o]) for o in faltan)]
    faltan = modulos_que_existen([m for m in faltan if m not in modulos])
    if len(faltan) > MAX_MODULOS_PEDIDOS:
        logger.info("revisor: se dejan fuera %s (tope de %d)", faltan[MAX_MODULOS_PEDIDOS:],
                    MAX_MODULOS_PEDIDOS)
    return faltan[:MAX_MODULOS_PEDIDOS], ni_asi, round(time.time() - t0, 1)


def _con_lo_que_pide_lean(sesion, env, modulos: list, f: Formal):
    """(env, módulos) con lo que, según Lean, le falta a la cabecera para que la primera pieza
    de la base que no tipa tipe; None si no le falta nada que se pueda importar."""
    from nucleo.revisor.formal import base
    bs = base(f)
    k = _primera_que_no_tipa(sesion, env, bs)
    if k is None or k < 0:
        return None
    d = Declaracion("base", "_nle_base_tipa", bs[:k + 1], "True")
    nuevos, _ni, seg = modulos_que_pide_lean(sesion, env, modulos, [d])
    if not nuevos:
        return None
    env2, _motivo = abrir_cabecera(sesion, modulos + nuevos, aceptar=lambda donde, e: not (
        _errores_de(donde.comando(_cmd(d.texto("trivial")), env=e))))
    if env2 is None:                            # el proceso y el entorno de antes siguen valiendo
        return None
    f.avisos.append("Con los módulos de Mathlib que se cargan al principio no se podía escribir "
                    "en Lean %s: le faltaba algo que el error de Lean no nombra (una instancia, "
                    "un campo o una notación). Con Mathlib entera, Lean dijo de qué módulos salen "
                    "sus piezas, y se añadieron: %s (%s s). Fallo nuestro, no de la prueba."
                    % ("una pieza del enunciado (%s)" % bs[k].nombre, ", ".join(nuevos),
                       ("%.0f" % seg)))
    return env2, modulos + nuevos


def _decl_de_tipado(lect: Lectura, f: Formal, pid: str, con_prop: bool = True) -> Declaracion:
    """La declaración con la que se mira si la proposición de `pid` tipa en su contexto, con
    los objetos que el propio paso introduce (un «obtiene» habla de ellos)."""
    from nucleo.revisor.formal import Binder, contexto
    pf = f.pasos[pid]
    bs = list(contexto(lect, f, pid, "maximo"))
    if ".r" not in pid:
        bs += [Binder(v.nombre, v.tipo, "objeto", pid) for v in pf.nuevas]
    if con_prop:
        bs.append(Binder("_nle_p", pf.prop, "citado", pid))
    return Declaracion(pid, lean_id(pid) + "_tipa", bs, "True")


def _conclusion_que_no_tipa(sesion, env, f: Formal) -> Optional[Declaracion]:
    """La declaración de la conclusión, con el enunciado delante, si NO tipa; None si tipa."""
    from nucleo.revisor.formal import Binder, base
    if not (f.conclusion or "").strip():
        return None
    d = Declaracion("enunciado", "_nle_conclusion_tipa",
                    base(f) + [Binder("_nle_c", f.conclusion, "citado", "enunciado")], "True")
    return d if _errores_de(sesion.comando(_cmd(d.texto("trivial")), env=env)) else None


_AVISO_DE_LA_COSECHA = "No se pudo escribir en Lean lo que dice"


def _y(xs: list) -> str:
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def completar_cabecera(sesion, env, modulos: list, lect: Lectura, f: Formal) -> tuple:
    """(env, módulos, segundos). Lo que tras la pasada previa sigue sin tipar (`f.no_tipan` y la
    conclusión), con Mathlib entera: si Lean dice que le faltaban módulos, se añaden y se abre
    la cabecera otra vez. Entonces se deshace la pasada previa: QUIEN LLAMA LA REPITE si cambió
    la lista de módulos (no el número de entorno: un proceso nuevo numera desde 0). Lo que ni con
    Mathlib entera tipa se dice en los avisos: es de cómo se escribió en Lean, no de un import que
    faltara. El proceso de Mathlib entera se cierra siempre al salir."""
    try:
        return _completar_cabecera(sesion, env, modulos, lect, f)
    finally:
        cerrar_aparte(sesion)                   # Mathlib entera ya no hace falta


def _completar_cabecera(sesion, env, modulos: list, lect: Lectura, f: Formal) -> tuple:
    decls = {}
    for pid in dict.fromkeys(f.no_tipan):
        if f.pasos.get(pid) and (f.pasos[pid].prop or "").strip():
            try:
                decls[pid] = _decl_de_tipado(lect, f, pid)
            except Exception:                   # noqa: BLE001 — sin contexto, no se mira
                continue
    dc = _conclusion_que_no_tipa(sesion, env, f)
    if dc is not None:
        decls["la conclusión"] = dc
    if not decls:
        return env, modulos, 0.0
    nuevos, ni_asi, seg = modulos_que_pide_lean(sesion, env, modulos, list(decls.values()))
    cerrar_aparte(sesion)                       # antes de abrir la cabecera nueva: menos memoria
    ni = [pid for pid, d in decls.items() if d.nombre in ni_asi]
    if ni:
        corto = ni_asi[decls[ni[0]].nombre].split(" Note:")[0].split(" Hint:")[0][:160]
        f.avisos.append("Ni con Mathlib entera se pudo escribir en Lean lo que dice%s %s: no es un "
                        "módulo que faltara, sino cómo se escribió en Lean (Lean dice, de %s: %s)."
                        % ("n" if len(ni) > 1 else "", _y(ni), ni[0], corto))
    if not nuevos:
        return env, modulos, seg
    t, ahora = time.time(), []

    def _sirve(donde, env2) -> bool:
        ahora[:] = [pid for pid, d in decls.items() if pid not in ni
                    and not _errores_de(donde.comando(_cmd(d.texto("trivial")), env=env2))]
        # y la base sigue tipando: un módulo nuevo puede traer una notación o una instancia que
        # la rompa (los revisores, 20-12-2026)
        return bool(ahora) and _base_tipa(donde, env2, f)

    env2, motivo = abrir_cabecera(sesion, modulos + nuevos, aceptar=_sirve)
    seg = round(seg + time.time() - t, 1)
    if env2 is None:                            # el proceso y el entorno de antes siguen valiendo
        logger.info("revisor: la cabecera con %s no sirvió (%s)", nuevos, motivo)
        return env, modulos, seg
    f.no_tipan, f.objetos_fuera = [], []
    f.avisos = [a for a in f.avisos if not a.startswith(_AVISO_DE_LA_COSECHA)]
    f.avisos.append("Con los módulos de Mathlib que se cargan al principio no se podía escribir "
                    "en Lean lo que dice%s %s: le faltaba algo que el error de Lean no nombra "
                    "(una instancia, un campo o una notación). Con Mathlib entera, Lean dijo de "
                    "qué módulos salen sus piezas, y se añadieron: %s (%.0f s). Fallo nuestro, no "
                    "de la prueba." % ("n" if len(ahora) > 1 else "", _y(ahora),
                                       ", ".join(nuevos), seg))
    return env2, modulos + nuevos, seg


def _en_un_first(tacticas) -> str:
    """`first | (t₁; done) | (t₂; done) …`. EL `done` NO SOBRA (20-11-2026):
    `first` se queda con la primera rama que no FALLA, aunque deje la meta
    abierta —`norm_num [*] at *` simplifica las hipótesis y «tiene éxito»—, y
    entonces el comando entero acababa en «unsolved goals» aunque `simp_all`,
    dos ramas más abajo, cerraba. Con `done`, una rama que no cierra falla."""
    # tras el `done`, la rama se nombra: si gana, su marca dice cuál fue, y no
    # hace falta volver a probarlas una a una para saberlo
    return "first\n" + "\n".join(
        "  | (%s; done; trace \"%s%d\")" % (t.replace("\n", "; "), _MARCA_GANA, k)
        for k, t in enumerate(tacticas))


def _ganadora(respuesta, tacticas) -> str:
    for m in respuesta.mensajes or []:
        txt = str((m or {}).get("data") or "").strip()
        if txt.startswith(_MARCA_GANA):
            try:
                return tacticas[int(txt[len(_MARCA_GANA):].split()[0])]
            except (ValueError, IndexError):
                return ""
    return ""


def _va_aparte(t: str) -> bool:
    """¿Se prueba sola, y no en el `first` de las seguras? Las arriesgadas, y las que pueden
    gastar los latidos de todas: las instancias de citas con «o» y `con_su_definicion`."""
    return t in _ARRIESGADAS or t.startswith(("have inst_", "apply Exists.intro"))


def _prueba(sesion, env, decl: Declaracion, tacticas, antes: str = "") -> tuple:
    """(táctica que cerró, respuesta) o ("", None). `antes`: lo que va delante de cada
    intento («clear h2\\n»); no se devuelve.

    TODAS DE UNA VEZ, Y LUEGO LA GANADORA: casi todos los intentos fallan, y
    con un `first | … | …` cada fallo cuesta un comando en vez de uno por
    táctica. Solo si cierra se busca cuál fue, en orden. Las búsquedas
    (`exact?`) van aparte: lo que cuenta de ellas es lo que encontraron."""
    tacticas = list(tacticas)
    # LA DE PARIDAD, SOLO CON PARIDAD (28-11-2026): sin `Even` ni `Odd` delante, sus lemas
    # no actúan y es un `simp_all` repetido. Medido en el Lema 2.2 del paper modelo
    # (Haiku, `⨆` y `Real.log`): 117 de los ~620 s de la primera pasada, que
    # agotaba el plazo sin decidir ningún paso (tmp/enlace_28/tiempos_27.log)
    if PARIDAD in tacticas and not re.search(
            r"\b(?:Even|Odd)\b", " ".join([decl.prop] + [b.tipo for b in decl.binders])):
        tacticas = [t for t in tacticas if t != PARIDAD]
    busquedas = [t for t in tacticas if t in ("exact?",)]
    simples = [t for t in tacticas if t not in busquedas]
    # LAS ARRIESGADAS, APARTE (20-11-2026): con una hipótesis como
    # `Δ = S Γ Ω`, la familia de `simp` entra en bucle y su excepción de
    # recursión tumba el `first` ENTERO; entonces se probaban las veinticinco
    # una a una, también con cada paso anterior: 17 minutos para el Teorema A
    # de Haiku. Las seguras van juntas; las arriesgadas, pocas, una a una.
    # las instancias de citas con «o» (27-11-2026) terminan en `tauto`: aparte, como
    # las arriesgadas, para no gastar los latidos del `first` de las seguras
    seguras = [t for t in simples if not _va_aparte(t)]
    arriesgadas = [t for t in simples if _va_aparte(t)]
    if len(seguras) > 2:
        r = sesion.comando(_cmd(decl.texto(antes + _en_un_first(seguras))), env=env)
        error = " ".join(" ".join(str((m or {}).get("data") or "")
                                  for m in r.mensajes or []).split())
        if _limpia(r):
            ganadora = _ganadora(r, seguras)
            if ganadora:
                return ganadora, r              # la rama que ganó se nombró sola
            orden, caida = seguras, False       # sin marca: cuál, en orden
        elif _EXCEPCION_DE_EJECUCION.search(error):
            orden, caida = seguras + arriesgadas, True   # una tumbó el `first`
        else:
            orden, caida = arriesgadas, False   # las seguras fallaron todas
    else:
        orden, caida = seguras + arriesgadas, False
    for t in orden + busquedas:
        latidos = (_LATIDOS_PROPIOS.get(t) or
                   (LATIDOS_EN_CAIDA if caida and t not in _ARRIESGADAS else
                    LATIDOS_ARRIESGADAS if t in _ARRIESGADAS else None))
        r = sesion.comando(_cmd(decl.texto(antes + t), latidos), env=env)
        if _limpia(r):
            if t in ("exact?",):
                from nucleo.lean.cascada_sesion import sugerencia_de
                s = sugerencia_de(r.mensajes, t)
                if not s:
                    continue
                t = s
            return t, r
    return "", None


#: tope de candidatos por declaración
MAX_CANDIDATOS = 120
_ENTEROS = ["0", "1", "-1", "2", "-2", "3"]


#: cada rama con su `done` (21-11-2026, el banco de verdad): `norm_num` reescribía
#: `Odd 3` sin cerrarlo, «tenía éxito», y `first` no probaba las ramas de detrás
_PRUEBA_CERRADA = ("first | (norm_num; done) | decide | (simp; done) | "
                   "(norm_num [Int.odd_iff, Int.even_iff, Nat.odd_iff, Nat.even_iff]; done)")


def piezas_entre_existenciales(meta: str) -> list:
    """Para cada nombre de `existenciales_con_cota` (en el mismo orden), cuántas
    piezas de conjunción hay que probar DETRÁS de su valor antes de llegar al
    siguiente `∃` de primer nivel: `∃ a b, Odd a ∧ Odd b ∧ ∃ k, …` → [0, 2, 0].

    POR QUÉ (21-11-2026, el banco de verdad): tras los valores de a y b la meta es
    `Odd 1 ∧ Odd 3 ∧ ∃ k, …`, y `refine ⟨0, ?_⟩` chocaba con la conjunción: el
    contraejemplo bueno (a = 1, b = 3, k = 0) no se certificaba."""
    meta = (meta or "").split("⊢", 1)[-1]
    grupos, prof, i = [], 0, 0
    while i < len(meta):
        ch = meta[i]
        if ch in "([{⟨":
            prof += 1
        elif ch in ")]}⟩":
            prof -= 1
        elif ch == "∃" and prof == 0:
            fin, p = i + 1, 0
            while fin < len(meta) and not (meta[fin] == "," and p == 0):
                p += meta[fin] in "([{⟨"
                p -= meta[fin] in ")]}⟩"
                fin += 1
            grupo = meta[i + 1:fin].replace("(", " ").replace(")", " ")
            partes = re.split(r"\s*(?::|<|>|≤|≥|∈|∉|≠|⊆)\s*", grupo, maxsplit=1)
            n = len([t for t in partes[0].split() if re.match(r"^[^\W\d][\w'₀-₉]*$", t)])
            grupos.append((i, fin, n))
            i = fin
        i += 1
    out = []
    for k, (_ini, fin, n) in enumerate(grupos):
        piezas = 0
        if k + 1 < len(grupos):
            p = 0
            for ch in meta[fin + 1:grupos[k + 1][0]]:
                p += ch in "([{⟨"
                p -= ch in ")]}⟩"
                piezas += ch == "∧" and p == 0
        out += [0] * (n - 1) + [piezas] if n else []
    return out


def tactica_de_negacion(valores: list, cotas: Optional[list] = None,
                        piezas: Optional[list] = None) -> str:
    """La prueba de `¬ (type_of% @decl)` con esos valores, en el orden de los
    `∃` que deja `push_neg`: Lean normaliza la negación (también la de un paso
    que dice «para todo a, b…») y cada valor entra con `refine ⟨v, ?_⟩`.

    LAS COTAS (sonda del 20-11): `push_neg` escribe `∃ x < 1, …`, que es
    `∃ x, x < 1 ∧ …`; detrás del valor de `x` va la PRUEBA de `x < 1`, no el
    valor siguiente (con `use` en bloque, Lean rechazaba el candidato bueno).
    El resto lo ven `norm_num` o `decide` sobre números concretos."""
    cotas = cotas or [False] * len(valores)
    piezas = piezas if piezas and len(piezas) == len(valores) else [0] * len(valores)
    lineas = ["push_neg"]
    for v, acotado, n in zip(valores, cotas, piezas):
        lineas.append("refine ⟨%s, ?_⟩" % v)
        if acotado:
            lineas.append("refine ⟨by %s, ?_⟩" % _PRUEBA_CERRADA)
        # las piezas de conjunción que hay antes del siguiente `∃`
        lineas += ["refine ⟨by %s, ?_⟩" % _PRUEBA_CERRADA] * n
    lineas.append("all_goals %s" % _PRUEBA_CERRADA)
    return "\n".join(lineas)


def _texto_de_negacion(decl: Declaracion, valores: list, nombre: str,
                       cotas: Optional[list] = None, piezas: Optional[list] = None) -> str:
    return ("theorem %s : ¬ (type_of%% @%s) := by\n  %s"
            % (nombre, decl.nombre,
               tactica_de_negacion(valores, cotas, piezas).replace("\n", "\n  ")))


def existenciales_con_cota(meta: str) -> list:
    """[(nombre, acotado)] de los `∃` de PRIMER NIVEL de la meta, en orden.
    Los que van dentro de un paréntesis —una hipótesis citada «(∃ k, n = 2k)»—
    no son variables del contraejemplo y no se cuentan. `acotado`: el grupo
    lleva su condición en el ligador (`∃ x < 1`, `∃ a b > 0`, `∃ x ∈ S`)."""
    meta = (meta or "").split("⊢", 1)[-1]
    out, prof, i = [], 0, 0
    while i < len(meta):
        ch = meta[i]
        if ch in "([{⟨":
            prof += 1
        elif ch in ")]}⟩":
            prof -= 1
        elif ch == "∃" and prof == 0:
            fin, p = i + 1, 0
            while fin < len(meta) and not (meta[fin] == "," and p == 0):
                p += meta[fin] in "([{⟨"
                p -= meta[fin] in ")]}⟩"
                fin += 1
            grupo = meta[i + 1:fin].replace("(", " ").replace(")", " ")
            partes = re.split(r"\s*(?::|<|>|≤|≥|∈|∉|≠|⊆)\s*", grupo, maxsplit=1)
            # `∃ (x : ℝ)` lleva tipo, no cota
            acotado = len(partes) > 1 and not re.search(r"^\s*[^:]*:(?!=)", grupo)
            out += [(t, acotado) for t in partes[0].split()
                    if re.match(r"^[^\W\d][\w'₀-₉]*$", t)]
            i = fin
        i += 1
    return out


def existenciales(meta: str) -> list:
    return [n for n, _ in existenciales_con_cota(meta)]


def candidatos(decl: Declaracion, nombres: list):
    """Valores para los `∃` de la negación, respetando los convenios de Lean.
    Las variables de la declaración, según su tipo; las que el paso liga por
    dentro («para todo a, b…»), con enteros pequeños. Una variable de la declaración
    de un tipo sin rejilla (un grupo, un conjunto, `Fin n`) no se rellena con números:
    no tiparía, y cada intento es un comando de Lean perdido (29-11-2026)."""
    if not nombres or len(nombres) > 3:
        return
    conv = convenios(decl)
    if conv["no_buscar"]:
        return
    tipo_de = {b.nombre: " ".join(b.tipo.split()) for b in decl.variables()}
    listas = []
    for n in nombres:
        clase = _TIPO.get(tipo_de.get(n, ""))
        if not clase and n in tipo_de:
            return                          # un tipo sin rejilla: no hay números que probar
        vals = list(_REJILLA[clase]) if clase else list(_ENTEROS)
        if conv["solo_positivos"]:
            vals = [x for x in vals if not x.startswith("-") and x != "0"]
        elif conv["sin_cero"]:
            vals = [x for x in vals if x != "0"]
        listas.append(vals)
    # por la suma de los puestos: (0,0), (1,0), (0,1), (2,0)…, así el tope no deja a
    # una variable con solo su primer valor
    k = 0
    for suma in range(sum(len(v) - 1 for v in listas) + 1):
        for puestos in itertools.product(*[range(len(v)) for v in listas]):
            if sum(puestos) != suma:
                continue
            if k >= MAX_CANDIDATOS:
                return
            k += 1
            yield [v[i] for v, i in zip(listas, puestos)]


def _de_plausible(sesion, env, decl: Declaracion, nombres: list) -> list:
    """Lo que `plausible` propone (solo si todo es ℕ o ℤ), en el orden de los
    `∃`; sin certificar."""
    vs = decl.variables()
    if not vs or any(_TIPO.get(b.tipo.strip()) not in ("entero", "natural") for b in vs):
        return []
    r = sesion.comando(_cmd("example : type_of%% @%s := by plausible" % decl.nombre), env=env)
    texto = "\n".join(str((m or {}).get("data") or "") for m in r.mensajes or [])
    if "Found a counter-example" not in texto:
        return []
    vistos = dict(_CONTRAEJEMPLO.findall(texto))
    return [[vistos[n] for n in nombres]] if all(n in vistos for n in nombres) else []


#: LOS CONVENIOS, LEÍDOS DE LO QUE LEAN ELABORÓ (21-11-2026, el equipo rojo): el
#: texto no basta. En `∀ k ∈ Finset.range 3, … k - 1` nada dice «ℕ», pero la resta
#: es la de ℕ; en `x ^ (1/2)` el `1/2` es división ENTERA (vale 0). Las constantes
#: del enunciado ya elaborado sí lo dicen: `instSubNat`, `Nat.instDiv`, `zpow`…
#: Y LAS DE DENTRO DE LAS DEFINICIONES DEL DOCUMENTO (28-12-2026, `hoja.py`): si el paso dice
#: `Gordo n` y `Gordo` resta en ℕ, el enunciado no nombra la resta. Se siguen las definiciones
#: hechas en la sesión (las que no vienen de ningún módulo importado); las de Mathlib, no
_CONSTANTES_DE = ("#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
                  "  let e ← Lean.getEnv\n"
                  "  let de : Lean.Name → Array Lean.Name := fun n => match e.find? n with\n"
                  "    | some (.inductInfo v) => v.type.getUsedConstants ++ v.ctors.toArray\n"
                  "    | some ci => ci.type.getUsedConstants ++ "
                  "(ci.value?.map Lean.Expr.getUsedConstants).getD #[]\n"
                  "    | none => #[]\n"
                  "  let mut cs : Array Lean.Name := match e.find? `%s with\n"
                  "    | some ci => ci.type.getUsedConstants\n"
                  "    | none => #[]\n"
                  "  let mut i := 0\n"
                  "  while i < cs.size do\n"
                  "    if (e.getModuleIdxFor? cs[i]!).isNone then\n"
                  "      for d in de cs[i]! do\n"
                  "        unless cs.contains d do cs := cs.push d\n"
                  "    i := i + 1\n"
                  "  Lean.logInfo m!\"NLE-CONST {cs.toList}\"\n")
_RESTA_TRUNCADA = frozenset({"instSubNat", "Nat.sub", "NNReal", "ENNReal", "ENat", "PNat"})
_DIVISION_ENTERA = frozenset({"Nat.instDiv", "Nat.div", "Int.instDivInt", "Int.div",
                              "Int.ediv", "Int.instDiv", "Nat.instMod", "Nat.mod",
                              "Int.instModInt", "Int.instMod", "Int.emod"})
#: sin distinguir mayúsculas: la potencia entera es `DivInvMonoid.toZPow` (medido en
#: Lean real, 21-11-2026: con «zpow» en minúsculas se colaba x = 0, n = −1)
#: Y LOS DE OTRAS ÁREAS (29-11-2026, el barrido de generalidad): el cardinal de un conjunto
#: o de un tipo INFINITO vale 0 (`Set.ncard`, `Nat.card`), la valoración p-ádica de 0 vale
#: 0, la inversa de una matriz singular vale 0 (`Matrix.inv`, `Ring.inverse`), y `head!`,
#: `invFun` o `limUnder` dan un valor de relleno: un «no se sigue» que solo sale de ahí
#: sería una afirmación falsa
_VALOR_DE_CONVENIO = re.compile(
    r"(?:^|\.)(?:log|logb|sqrt|rpow|cpow|zpow|arcsin|arccos|tsum|integral|deriv|fderiv|"
    r"toNat|pred|sInf|sSup|iInf|iSup)$|zpow|rpow|cpow|^DivInvMonoid\.Pow$|^Real\.instPow$|"
    r"^NNReal\.instPow$|^Complex\.instPow$|"
    r"(?:^|\.)(?:ncard|padicValNat|padicValInt|padicValRat|invFun|surjInv|limUnder|lim|"
    r"inverse)$|^Nat\.card$|^Matrix\.inv$|head!|getLast!|get!$|"
    # la revisión adversarial (29-11-2026): ⌊x⌋₊ de un negativo vale 0, ENNReal.toReal de ∞
    # vale 0, el orden de un elemento de orden infinito vale 0, arg 0 = 0, el grado del
    # polinomio 0 vale 0, una probabilidad condicionada a algo de medida 0 vale 0…
    r"(?:^|\.)(?:floor|ceil|toNNReal|toReal|orderOf|arg|natDegree|degree|condExp|cond|"
    r"variance|intervalIntegral)$", re.IGNORECASE)
ARITMETICA = ("resta truncada", "división entera")


def constantes_del_enunciado(sesion, env, nombre: str) -> Optional[list]:
    """Las constantes del ENUNCIADO de `nombre` (ya declarado en `env`), como
    Lean lo elaboró: con los tipos y las instancias que infirió, y con lo que hay dentro de
    las definiciones del documento que nombra. `None` si Lean no contestó: no es lo mismo que
    «ninguna», y quien pregunta por los convenios tiene que saberlo (28-12-2026)."""
    r = sesion.comando(_CONSTANTES_DE % nombre, env=env)
    for m in r.mensajes or []:
        t = str((m or {}).get("data") or "").strip()
        if t.startswith("NLE-CONST"):
            return [x.strip() for x in t[len("NLE-CONST"):].strip().strip("[]").split(",")
                    if x.strip()]
    logger.warning("revisor: Lean no dijo las constantes de %s", nombre)
    return None


def riesgos_de_convenio(constantes) -> list:
    """Lo que en Lean tiene un valor por convenio donde las matemáticas no lo tienen:
    «resta truncada» (ℕ, ℝ≥0…), «división entera» y «valores por convenio» (log 0,
    √ de un negativo, 0⁻¹ con exponente entero, rpow, ∑' y ∫ que no convergen…)."""
    cs = set(constantes or ())
    out = []
    if "HSub.hSub" in cs and cs & _RESTA_TRUNCADA:
        out.append("resta truncada")
    if cs & _DIVISION_ENTERA:
        out.append("división entera")
    if any(_VALOR_DE_CONVENIO.search(c) for c in cs):
        out.append("valores por convenio")
    return out


def buscar_contraejemplo(sesion, env, decl: Declaracion) -> tuple:
    """(valores {nombre: valor}, táctica de la negación) o ({}, "").

    Declara el paso con `sorry` en un entorno propio, pide a Lean la negación
    empujada (`push_neg`) para saber qué `∃` hay que llenar, y prueba
    candidatos: los de `plausible` primero, luego la rejilla.

    LOS CONVENIOS, ANTES DE CUALQUIER BÚSQUEDA (21-11-2026, el banco de verdad):
    la guarda estaba solo en la rejilla, y `plausible` propuso n = 0 para
    `n - 1 + 1 = n` en ℕ: «no se sigue» y «el enunciado es falso», certificados,
    por la resta truncada de Lean. Ahora no se busca nada si los convenios lo
    impiden, y lo que proponga `plausible` pasa el mismo filtro que la rejilla."""
    conv = convenios(decl)
    if conv["no_buscar"]:
        return {}, ""
    r = sesion.comando(_cmd(decl.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return {}, ""
    env_d = r.env
    # lo que Lean elaboró, no lo que dice el texto: un convenio en cualquier sitio
    # del enunciado (también inferido) y no se busca nada
    del_enunciado = constantes_del_enunciado(sesion, env_d, decl.nombre)
    if del_enunciado is None or riesgos_de_convenio(del_enunciado):
        return {}, ""
    m = sesion.comando(_cmd("example : ¬ (type_of%% @%s) := by\n  push_neg\n  sorry"
                            % decl.nombre), env=env_d)
    metas = [s.get("goal", "") for s in (m.sorries or m.crudo.get("sorries") or [])]
    ligados = existenciales_con_cota(metas[0]) if metas else []
    nombres, cotas = [n for n, _ in ligados], [a for _, a in ligados]
    piezas = piezas_entre_existenciales(metas[0]) if metas else []
    if not nombres:
        return {}, ""
    for valores in _de_plausible(sesion, env_d, decl, nombres) + list(candidatos(decl, nombres)):
        if (conv["solo_positivos"] and any(v.startswith("-") or v == "0" for v in valores)) or \
                (conv["sin_cero"] and "0" in valores):
            continue                        # el valor que fabrica el convenio
        c = sesion.comando(_cmd(_texto_de_negacion(decl, valores, "_nle_prueba", cotas,
                                                   piezas)), env=env_d)
        if _limpia(c):
            return dict(zip(nombres, valores)), tactica_de_negacion(valores, cotas, piezas)
    return {}, ""


def _dentro_de_absurdo(lect: Lectura, id_: str) -> bool:
    por_id = {p.id: p for p in lect.pasos}
    p = por_id.get(id_.partition(".r")[0])
    x, vistos = (p.dentro_de if p else ""), set()
    while x and x in por_id and x not in vistos:
        vistos.add(x)
        if por_id[x].clase == "supone" and por_id[x].subclase == "absurdo":
            return True
        x = por_id[x].dentro_de
    return False


def _nombra(termino: str, nombre: str) -> bool:
    return bool(re.search(r"(?<![\w.'])%s(?![\w'])" % re.escape(nombre), termino or ""))


def _por_la_biblioteca(id_: str, d: Declaracion, tactica: str, citados: set) -> Decision:
    """Un cierre que encontró una búsqueda. SI EL TÉRMINO USA LO QUE EL PASO
    TIENE DELANTE —«exact even_iff_two_dvd.mp h1»—, el paso se sigue de eso más
    un lema de Mathlib: cuenta. Si no usa nada —el «es evidente» que `exact?`
    cierra con el teorema entero—, es cierto, pero la razón no se comprobó.
    `aesop` no dice qué usó: no cuenta."""
    usados = [b for b in d.binders if b.rol not in ("var", "objeto")
              and _nombra(tactica, b.nombre)]
    if not usados:
        return Decision(id=id_, estado="cierto_biblioteca", tactica=tactica,
                        declaracion=asdict(d))
    extra = [b.ref for b in usados if b.rol in ("citado", "razon") and b.ref not in citados]
    if extra:
        return Decision(id=id_, estado="se_sigue_usando", tactica=tactica, extra=extra,
                        declaracion=asdict(d))
    return Decision(id=id_, estado="se_sigue_con_lema", tactica=tactica,
                    declaracion=asdict(d))


#: con nociones abstractas, encadenar lo citado: el Teorema A del paper modelo
#: (20-11-2026) necesitaba aplicar la Prop. 4.1 a los Lemas
#: 2.1 y 2.2 (profundidad > 6, la de `solve_by_elim` por defecto) y separar las
#: conjunciones de las hipótesis
_ELIM = "solve_by_elim (maxDepth := 12)"
LOGICA = (_ELIM,
          "casesm* _ ∧ _\n" + _ELIM,
          # `<;>` y no `all_goals`: `all_goals` RECUPERA los errores (los anota y
          # sigue), así que dentro de un `first` una rama que no cierra no falla, y
          # tapaba a las de detrás (p9 del Teorema A, 20-11-2026)
          "casesm* _ ∧ _\n(repeat' apply And.intro) <;> " + _ELIM,
          # LAS CITAS PARTIDAS, ENCADENADAS SIN `aesop` (27-11-2026): el paso 10 del
          # Teorema B del paper modelo necesitaba proyectar una cita
          # `∀ G, PD G → C (Lim G) ∧ NV (Lim G) ∧ …` y encadenarla con otras dos;
          # `aesop` se perdía entre trece citas y `solve_by_elim` no proyecta
          # conjunciones. Partidas con `imp_and` y `forall_and` (equivalencias),
          # `solve_by_elim` las encadena. Sin `try`: si no hay nada que partir,
          # esta rama falla y ya.
          "simp only [imp_and, forall_and] at *\ncasesm* _ ∧ _\n"
          "(repeat' apply And.intro) <;> " + _ELIM,
          # `aesop` con las citas partidas: con sus `try`, si no hay nada que
          # partir es `aesop` sin más (y un solo intento caro por paso, no dos)
          PARTIR)

#: una cita de UNA variable: `∀ g : T, …` o `∀ (g : T), …`
_CITA_DE_UNA = re.compile(r"^∀\s*\(?\s*([^\s:(),]+)\s*:\s*([^,()]+?)\s*\)?\s*,\s*(.+)$", re.S)


def instanciar_disyunciones(d: Declaracion) -> tuple:
    """La táctica que instancia las citas `∀ g : T, A g ∨ B g` en las variables
    de tipo T que el paso tiene delante y deja a `tauto` repartir los casos.

    POR QUÉ (27-11-2026): ninguna táctica local lo hacía —`tauto` no instancia un
    ∀ y `solve_by_elim` no reparte casos—, y el paso 4 del Corolario 6.1 del
    paper modelo («ningún caso permite una brecha interior»,
    con «todo elemento tiene orden finito o infinito» citado) quedaba sin
    decidir. Como mucho ocho instancias; si no hay nada que instanciar, ()."""
    por_tipo: dict = {}
    for b in d.binders:
        if b.rol in ("var", "objeto"):
            por_tipo.setdefault(b.tipo.strip(), []).append(b.nombre)
    lineas = []
    for b in d.binders:
        # los resultados citados de fuera entran como «externo»; «citado» y
        # «razon» son pasos y razones de la propia prueba (que también pueden
        # ser universales)
        if b.rol not in ("externo", "citado", "razon"):
            continue
        m = _CITA_DE_UNA.match(" ".join(b.tipo.split()))
        if not m or "∨" not in m.group(3):
            continue
        for v in por_tipo.get(m.group(2).strip(), [])[:4]:
            lineas.append("have inst_%d := %s %s" % (len(lineas), b.nombre, v))
    return ("\n".join(lineas[:8]) + "\ntauto",) if lineas else ()


#: tope de modelos por paso: el que lo hace todo verdadero y uno por predicado falso
MAX_CONTRAMODELOS = 12
_NUMERICOS = ("ℕ", "ℤ", "ℚ", "ℝ")


def _flechas(tipo: str) -> Optional[int]:
    """Cuántos argumentos toma un tipo `A → B → C`; None si es de orden superior."""
    if "(" in tipo or "∀" in tipo:
        return None
    return tipo.count("→")


def _argumento(b, tipos: set, falso: str) -> Optional[str]:
    """El valor de un binder en el contramodelo: tipos abstractos → Unit, predicados
    → verdaderos salvo `falso`, funciones → constantes, lo demás (hipótesis, citas,
    pasos anteriores) → que se cumplan en el modelo (`simp_all` sin la `h` entera,
    que si no agota los latidos simplificándose a sí misma)."""
    tipo = " ".join(b.tipo.split())
    if b.rol == "abstracto":
        if tipo == "Type":
            return "Unit"
        if b.nombre.startswith("inst_nle_"):
            return "inferInstance"
        n = _flechas(tipo)
        if n is None:
            return None
        fin = tipo.rsplit("→", 1)[-1].strip()
        if fin == "Prop":
            valor = "False" if b.nombre == falso else "True"
        elif fin in _NUMERICOS:
            valor = "0"
        elif fin in tipos:
            valor = "()"
        else:
            return None
        return "(fun %s => %s)" % (" ".join(["_"] * n), valor) if n else valor
    if b.rol in ("var", "objeto"):
        if tipo in tipos:
            return "()"
        if tipo in _NUMERICOS:
            return "0"
        return None
    return "(by clear h; intros; simp_all)"


def tacticas_de_contramodelo(d: Declaracion) -> list:
    """Las tácticas que prueban `¬ (∀ binders, prop)` con un modelo finito de las
    nociones abstractas: todo verdadero, y luego uno a uno cada predicado falso.

    POR QUÉ (27-11-2026): con nociones abstractas el revisor no buscaba
    contraejemplos y el paso quedaba «sin decidir». Pero si en un modelo se cumple
    todo lo que el paso tiene delante —hipótesis, pasos anteriores y lo citado— y
    el paso es falso, el paso NO se sigue de eso: un hueco de cita certificado. Fue
    el paso 2 del Corolario 6.5 del paper modelo («el Teorema A da
    un subgrupo sin torsión»: lo da su demostración, no su enunciado). No dice que
    el paso sea falso en la teoría de verdad: solo que lo escrito no lo da."""
    tipos = {b.nombre for b in d.binders
             if b.rol == "abstracto" and " ".join(b.tipo.split()) == "Type"}
    predicados = [b.nombre for b in d.binders if b.rol == "abstracto"
                  and " ".join(b.tipo.split()).rsplit("→", 1)[-1].strip() == "Prop"]
    out = []
    for falso in [""] + predicados[:MAX_CONTRAMODELOS - 1]:
        args = [_argumento(b, tipos, falso) for b in d.binders]
        if any(a is None for a in args):
            return []
        out.append("intro h\nhave hh := h %s\nclear h\nsimp at hh" % " ".join(args))
    return out


def contramodelo(sesion, env, d: Declaracion) -> str:
    """La táctica que prueba `¬ (∀ binders, prop)` en un modelo, o ""."""
    bs = " ".join("(%s : %s)" % (b.nombre, b.tipo) for b in d.binders)
    for tac in tacticas_de_contramodelo(d):
        texto = "theorem %s_cm : ¬ (∀ %s, %s) := by\n  %s" % (
            d.nombre, bs, d.prop, tac.replace("\n", "\n  "))
        if _limpia(sesion.comando(_cmd(texto, 50000), env=env)):
            return tac
    return ""


NOTA_CONTRAMODELO = (
    "Lean construyó un modelo de las nociones abstractas en el que se cumple todo lo que "
    "este paso tiene delante —las hipótesis, los pasos anteriores y lo citado— y el paso "
    "no: lo escrito no lo da. Falta algo —una cita, o lo que dice la definición de una de "
    "esas nociones, que aquí son abstractas—. No es un contraejemplo al resultado.")
#: un paso sobre nociones abstractas que Lean no dedujo, con el contramodelo BUSCADO y sin
#: hallar (20-12-2026: la nota decía «no puede buscar contraejemplos», y lo acababa de buscar)
NOTA_ABSTRACTAS_BUSCADO = (
    "Habla de nociones que aquí son abstractas (Mathlib no las tiene): Lean no lo dedujo de lo "
    "que tiene delante, ni encontró un caso de esas nociones en que eso se cumpla y el paso no. "
    "Para decidirlo hace falta lo que dicen sus definiciones.")
#: y donde no se busca: dentro de un absurdo, con algo excluido delante, o en una pieza de la
#: estructura
NOTA_ABSTRACTAS = (
    "Habla de nociones que aquí son abstractas (Mathlib no las tiene): Lean no lo dedujo de lo "
    "que tiene delante, y aquí no se busca un caso en contra. Para decidirlo hace falta lo que "
    "dicen sus definiciones.")

_IDENT = re.compile(r"[^\W\d][\w'.₀-₉]*")


def nociones_sueltas(f: Formal, d: Declaracion) -> list:
    """LO QUE NADA DE DELANTE MENCIONA (28-11-2026): las nociones abstractas que usa la
    proposición de `d` y que no salen en ninguna de sus ligaduras (los tipos de las
    otras nociones no cuentan: no dicen nada de ellas), ni en lo que se dejó fuera por
    no tipar. Con Haiku, en la Proposición 4.1 del paper modelo, 25 de
    los 28 pasos sin decidir eran así: un predicado nuevo por paso (`Brillante
    dev B`) sin el hecho que lo une con lo anterior. No es un límite de las tácticas:
    lo que lo justifica no quedó escrito en Lean. Con algo SIN ESCRIBIR o una
    hipótesis perdida no se dice nada: podían nombrarla."""
    if f.sin_escribir or f.hipotesis_fuera:
        return []
    abstractas = {v.nombre for v in f.abstractos if not v.nombre.startswith("inst_nle_")}
    usadas = [t for t in dict.fromkeys(_IDENT.findall(d.prop or "")) if t in abstractas]
    if not usadas:
        return []
    delante = [b.tipo for b in d.binders if b.rol != "abstracto"]
    delante += [x[2] for x in f.fuera_de_la_base]
    delante += [f.pasos[p].prop for p in list(f.no_tipan) + list(f.objetos_fuera)
                if p in f.pasos]
    delante += [v.tipo for p in f.objetos_fuera if p in f.pasos for v in f.pasos[p].nuevas]
    mencionadas = set(_IDENT.findall(" ".join(delante)))
    return [t for t in usadas if t not in mencionadas]


def nota_de_sueltas(sueltas: list) -> str:
    """La nota de la fila: corta (20-12-2026). Lo de «no es un límite de las tácticas ni dice
    que el paso esté mal» salía en cada fila; va una vez, en la leyenda de la tabla
    (`presentar.SIN_DECIDIR`)."""
    marcadas = ["«%s»" % s for s in sueltas]
    nombres = (marcadas[0] if len(marcadas) == 1
               else ", ".join(marcadas[:-1]) + " y " + marcadas[-1])
    return ("Usa %s, que nada de lo que tiene delante menciona (ni las hipótesis, ni lo citado, "
            "ni los pasos anteriores): falta escribir lo que lo une con lo anterior —una cita, un "
            "hecho del texto o lo que dice su definición—." % nombres)


def locales_para(d: Declaracion) -> tuple:
    """Las tácticas LOCALES para esta declaración.

    CON NOCIONES ABSTRACTAS, LA LÓGICA ES LOCAL (20-11-2026): Mathlib no sabe
    nada de un predicado sin definición, así que lo que encuentren `aesop` o
    `solve_by_elim` sale de las hipótesis —lo citado, los pasos anteriores— y
    de la lógica, no de la biblioteca. Y una igualdad que se contiene a sí
    misma («Γ = S Γ Ω») hace entrar a `simp` en bucle: se prueba a
    reescribir con ella, en los dos sentidos, y después a encadenar."""
    from nucleo.revisor.formal import cuantos_existen
    n = cuantos_existen(d.prop)
    testigo = (con_su_definicion(n),) if n else ()
    if not any(b.rol == "abstracto" for b in d.binders):
        return LOCALES + testigo
    igualdades = [b.nombre for b in d.binders
                  if b.rol not in ("var", "objeto", "abstracto") and " = " in b.tipo
                  and "∀" not in b.tipo and "∃" not in b.tipo][:4]
    reescrituras = tuple("rw [%s%s]\ncasesm* _ ∧ _\n%s" % (s, h, _ELIM)
                         for h in igualdades for s in ("", "← "))
    # las instancias, DELANTE de la lógica cara: dentro del `first` los latidos son
    # de todo el comando, y detrás de las búsquedas de `solve_by_elim` no llegaba
    # a probarse (el paso 4 del Corolario 6.1, 27-11-2026; sola, cierra al momento)
    return LOCALES + instanciar_disyunciones(d) + LOGICA + reescrituras + testigo


def decidir_afirmacion(sesion, env, lect: Lectura, f: Formal, id_: str,
                       decl0: Optional[Declaracion] = None,
                       decl_max: Optional[Declaracion] = None,
                       mirar_vacuidad: bool = True, refutar: bool = True) -> Decision:
    """El orden del docstring, para una afirmación (o un hecho «pX.rK», o el
    pegamento si se pasan sus declaraciones). Sin `refutar`, lo que no se deduce
    queda «no decidido» sin buscar contraejemplo (el cierre de un caso: su
    proposición la eligió el revisor, no la persona)."""
    d0 = decl0 or declaracion(lect, f, id_, "citado")
    dm = decl_max or declaracion(lect, f, id_, "maximo")
    r = sesion.comando(_cmd(d0.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return Decision(id=id_, estado="no_formalizado", declaracion=asdict(d0),
                        error=(r.error or r.clase))
    # el pegamento, la base y el paso de una inducción y el cierre de un caso:
    # cierres de la estructura
    es_pegamento = id_ in ("pegamento", "induccion_base", "induccion_paso") \
        or id_.startswith(("cierre:", "contradiccion:"))
    locales = locales_para(d0)
    citados = {b.ref for b in d0.binders if b.rol in ("citado", "razon")}
    extras = [b.ref for b in reversed(dm.binders)
              if b.rol in ("citado", "razon") and b.ref not in citados][:MAX_EXTRAS]
    # PRIMERO CON TODO LO ANTERIOR (el máximo contiene a lo citado): si así no
    # cierra, con lo citado tampoco, y se ahorra la pasada entera. Solo si
    # cierra se mira si bastaba lo citado y, si no, qué paso hacía falta.
    tm = ""
    if not es_pegamento and extras:
        tm, _ = _prueba(sesion, env, dm, REPETICION + locales_para(dm))
    if tm or es_pegamento or not extras:
        # la repetición va delante, en el mismo `first`: si gana ella, «trivial»
        t, _ = _prueba(sesion, env, d0, REPETICION + locales)
        if t:
            trivial = t in REPETICION and not es_pegamento
            return Decision(id=id_, estado="trivial" if trivial else "se_sigue",
                            tactica=t, declaracion=asdict(d0))
    if not es_pegamento and extras:
        if tm:
            for e in extras:
                de = declaracion(lect, f, id_, "citado", (e,))
                # la proposición de lo que se decide (un «obtiene» la lleva como `∃ k, P`;
                # sin esto, `k` quedaba suelto y ningún paso solo bastaba; code-review)
                de.prop = d0.prop
                t, _ = _prueba(sesion, env, de, locales)
                if t:
                    return Decision(id=id_, estado="se_sigue_usando", tactica=t, extra=[e],
                                    declaracion=asdict(de))
            todos = [b.ref for b in dm.binders
                     if b.rol in ("citado", "razon") and b.ref not in citados]
            return Decision(id=id_, estado="se_sigue_usando", tactica=tm, extra=todos,
                            declaracion=asdict(dm),
                            nota="Se sigue con todos los pasos anteriores juntos, pero no "
                                 "con ninguno de ellos solo añadido a lo que citas.")
    absurdo = _dentro_de_absurdo(lect, id_)
    if not absurdo and mirar_vacuidad:
        dv = Declaracion(id=id_, nombre=dm.nombre + "_vacuo", binders=dm.binders,
                         prop="False", contexto="maximo")
        t, _ = _prueba(sesion, env, dv, VACUIDAD)
        if t:
            # ¿SE CONTRADICE LO DE LA PERSONA, O LO QUE PUSO EL SISTEMA? (19-12-2026)
            suyas = _del_sistema(dv, f, lect)
            solo = sin_ellas(sesion, env, dv, t, suyas, VACUIDAD)
            if suyas and not solo:
                return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                                nota=NOTA_CHOCA % _quienes(f, culpables(
                                    sesion, env, dv, t, suyas, VACUIDAD) or suyas))
            t = solo or t
            return Decision(id=id_, estado="vacuo", tactica=t, declaracion=asdict(dv),
                            nota="Lo que este paso tiene delante se contradice: cualquier "
                                 "cosa se sigue de ahí, así que no cuenta.")
    # sobre nociones abstractas la biblioteca no sabe nada: `aesop` y
    # `solve_by_elim` ya se probaron como locales
    abstracto = any(b.rol == "abstracto" for b in d0.binders)
    for d in (() if abstracto else (d0, dm)):
        t, _ = _prueba(sesion, env, d, BIBLIOTECA)
        if t:
            return _por_la_biblioteca(id_, d, t, citados)
    # UN OBJETO SIN SU PROPIEDAD NO SE REFUTA (28-11-2026, la app con Haiku): con «k» en
    # "nuevas" y `∃ k, n = 2 * k + 1` como propiedad, la k declarada está libre, y n = 1,
    # k = −2 salía como contraejemplo certificado de «n² = 2(2k² + 2k) + 1», que sí se
    # sigue. `formal.normalizar_objetos` ya quita ese ∃; esto es por si otro se escapa
    from nucleo.revisor.formal import objeto_religado
    libres = [b.nombre for b in dm.binders if b.rol == "objeto" and b.ref in f.pasos
              and b.nombre in objeto_religado(f.pasos[b.ref])]
    if libres:
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="La formalización deja %s sin la propiedad que le da su paso (la "
                             "escribe con un ∃ que liga otra letra): con %s libre, un "
                             "contraejemplo no diría nada de tu prueba, así que no se buscan. "
                             "No quiere decir que el paso esté mal."
                             % (", ".join(libres), "ella" if len(libres) == 1 else "ellas"))
    if any(b.rol == "abstracto" for b in dm.binders):
        # EL CONTRAMODELO (27-11-2026): contra TODO lo que el paso tiene delante, y
        # nunca con algo excluido delante (quitarlo podría fabricar el «no se sigue»)
        # ni dentro de un absurdo, donde lo de delante se contradice a propósito
        # y nunca en un cierre ni en una contradicción (`refutar` apagado): su meta
        # la eligió el revisor, no la persona
        sueltas = nociones_sueltas(f, dm)
        buscado = refutar and not absurdo and not excluidos_delante(lect, f, id_)
        if buscado:
            tac = contramodelo(sesion, env, dm)
            if tac:
                return Decision(id=id_, estado="no_se_sigue_de_lo_citado",
                                declaracion=asdict(dm), falla=tac,
                                falla_contexto=dm.contexto, nota=NOTA_CONTRAMODELO,
                                sueltas=sueltas)
        if sueltas:
            return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                            sueltas=sueltas, nota=nota_de_sueltas(sueltas))
        # decía «no puede buscar contraejemplos» justo después de buscar uno (20-12-2026)
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota=NOTA_ABSTRACTAS_BUSCADO if buscado else NOTA_ABSTRACTAS)
    if absurdo:
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="Dentro de una reducción al absurdo lo que el paso tiene delante "
                             "se contradice a propósito: Lean no puede dar contraejemplos ahí.")
    if not refutar:
        nota = ("Lean no dedujo una contradicción de lo que la reducción al absurdo tiene "
                "delante al acabar" if id_.startswith("contradiccion:") else
                "Lean no dedujo que este caso llegue a lo que dan todos los casos con lo que el "
                "caso tiene delante" if id_.startswith("cierre:") else "")
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0), nota=nota and (
            nota + "; aquí no se buscan contraejemplos. No quiere decir que esté mal."))
    faltan = excluidos_delante(lect, f, id_)
    if faltan:
        # sin lo que no tipó, un contraejemplo de lo que queda no prueba nada:
        # lo que falta podría descartarlo (y «No se sigue» sería mentira)
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="Lo que dice%s %s no se pudo escribir en Lean y este paso se "
                             "juzgó sin ello: Lean no lo dedujo de lo que queda, y sin eso "
                             "delante no se buscan contraejemplos. No quiere decir que el "
                             "paso esté mal." % ("n" if len(faltan) > 1 else "",
                                                 ", ".join(faltan)))
    religadas = religadas_en_el_pegamento(lect, f) if id_ == "pegamento" else []
    if religadas:
        # la conclusión vuelve a decir «para todo» de lo que los pasos tienen
        # delante: un contraejemplo del «para todo» no dice nada de los pasos
        # (Haiku, «todo primo es impar», 27-11-2026)
        nombres = ", ".join(religadas)
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="La conclusión dice «para todo %s» y tus pasos hablan de %s: "
                             "lo que dicen no le llega a la conclusión tal como está escrita. "
                             "Lean no la dedujo, y aquí no se buscan contraejemplos: uno del "
                             "«para todo» no diría nada de tus pasos. No quiere decir que "
                             "estén mal." % (nombres, ("un %s concreto" % nombres)
                                             if len(religadas) == 1 else
                                             "%s concretos" % nombres))
    for d, estado in ((dm, "no_se_sigue"), (d0, "no_se_sigue_de_lo_citado")):
        if estado == "no_se_sigue_de_lo_citado" and d.binders == dm.binders:
            break
        valores, tac = buscar_contraejemplo(sesion, env, d)
        if valores:
            return Decision(id=id_, estado=estado, declaracion=asdict(d), testigo=valores,
                            falla=tac, falla_contexto=d.contexto)
    nota = ("Lean intentó deducirlo de lo que tiene delante con sus tácticas automáticas "
            "(%s) y buscó un contraejemplo, sin encontrar ninguno. No quiere decir que el "
            "paso esté mal." % ", ".join(LOCALES[:6]))
    if convenios(dm)["no_buscar"]:
        nota += (" Ojo: con división entera, resta en ℕ, derivadas, series o integrales no "
                 "se buscan contraejemplos, porque Lean define esos valores por convenio.")
    return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0), nota=nota)


# ═══════════════════════════════════════════════════════════════════════════
# SIN LO QUE PUSO EL SISTEMA (19-12-2026)
# ═══════════════════════════════════════════════════════════════════════════
#: el tope de volver a cerrar, sin eso, los pasos que ya se siguieron. Lo que no llega a
#: mirarse se queda como estaba: «se sigue si vale…», que es cierto igual
TIEMPO_SIN_EL_SISTEMA = 60

NOTA_CHOCA = ("Lo que este paso tiene delante se contradice, pero no por tu prueba: es por %s al "
              "pasarla a Lean. De ahí se seguiría cualquier cosa, así que Lean no puede juzgar "
              "el paso. Es un fallo de la traducción, no tuyo.")


def _del_sistema(d: Declaracion, f: Formal, lect: Lectura) -> list:
    from nucleo.revisor.dependencias import lo_del_sistema
    return lo_del_sistema(d.binders, f, lect)


def _quienes(f: Formal, ids: list) -> str:
    """«el hecho F2, que escribió el sistema»."""
    from nucleo.revisor import dependencias as dep
    num = dep.numeros({"citados": f.citados})
    cuales, uno = dep._nombrados(ids, num, 9)
    return "%s, que %s el sistema" % (cuales, "escribió" if all(i in num for i in ids)
                                      else "puso")


def sin_ellas(sesion, env, d: Declaracion, tactica: str, nombres: list,
              tacticas: tuple = ()) -> str:
    """La prueba de `d` con esas hipótesis BORRADAS («clear h2» y la táctica), o "". Primero
    la táctica con que cerró y luego `tacticas`, o las rápidas. La declaración no cambia: la
    prueba empieza tirando lo que no va a usar, y la composición sigue valiendo."""
    if not nombres:
        return ""
    antes = "clear %s\n" % " ".join(nombres)
    resto = [t for t in (tacticas or tuple(REPETICION) + tuple(locales_para(d)))
             if t != tactica and (tacticas or t not in _ARRIESGADAS)
             and not t.startswith("have inst_")]
    sola = _va_aparte(tactica)
    for grupo in ([[tactica], resto] if sola else [[tactica] + resto]):
        t, _ = _prueba(sesion, env, d, grupo, antes=antes)
        if t:
            return antes + t
    return ""


def culpables(sesion, env, d: Declaracion, tactica: str, nombres: list,
              tacticas: tuple = ()) -> list:
    """De esas hipótesis, las que sostienen el cierre: se borran de una en una las que sobran,
    y quedan unas sin las que ya no cierra."""
    fuera: list = []
    for n in nombres:
        if sin_ellas(sesion, env, d, tactica, fuera + [n], tacticas):
            fuera.append(n)
    return [n for n in nombres if n not in fuera]


def sin_lo_del_sistema(sesion, env, lect: Lectura, f: Formal, decisiones: dict,
                       limite: Optional[float] = None) -> list:
    """LO QUE SE SIGUIÓ, OTRA VEZ SIN LO QUE PUSO EL SISTEMA. Devuelve los pasos que cierran
    también así, con esa prueba ya guardada.

    POR QUÉ: Lean dice qué hipótesis USA la prueba que encontró, no cuáles hacen falta. Con
    «0 < n» delante, `nlinarith` la multiplica por lo demás aunque el paso salga sin ella, y
    el paso quedaba «se sigue si vale h2, que puso el sistema»: una falsa alarma (el control
    `control_hipotesis_de_mas_que_nadie_usa` del banco de fallos plantados).

    Los «con enlace» no se miran: no se seguían sin su hecho, que es por lo que se pidió. Lo
    que cerró la biblioteca se busca otra vez en ella: las demás tácticas ya habían fallado
    con todo delante. Lo que no sale, o no da tiempo a intentar, queda dicho en `sin_ello`."""
    limite = limite or (time.time() + TIEMPO_SIN_EL_SISTEMA)
    ganados = []
    for k, d in decisiones.items():
        de_biblioteca = d.estado in ("se_sigue_con_lema", "cierto_biblioteca")
        if not d.declaracion or not (de_biblioteca or d.estado in (
                "se_sigue", "se_sigue_usando", "trivial")):
            continue
        decl = _decl(d.declaracion)
        suyas = _del_sistema(decl, f, lect)
        if not suyas or (d.tactica.startswith("exact ")
                         and not any(_nombra(d.tactica, n) for n in suyas)):
            continue                    # nada suyo, o un término a la vista que no lo usa
        if time.time() > limite:
            d.sin_ello = "tiempo"
            continue
        t = sin_ellas(sesion, env, decl, d.tactica, suyas, BIBLIOTECA if de_biblioteca else ())
        if not t:
            d.sin_ello = "no"
            continue
        d.tactica = t
        if de_biblioteca:               # ¿usa lo de la persona, o es cierto sin ello?
            citados = {b.ref for b in declaracion(lect, f, k, "citado").binders
                       if b.rol in ("citado", "razon")}
            nueva = _por_la_biblioteca(k, decl, tactica_de(t)[0], citados)
            d.estado, d.extra = nueva.estado, nueva.extra
        elif d.estado == "trivial" and tactica_de(t)[0] not in REPETICION:
            d.estado = "se_sigue"
        ganados.append(k)
    return ganados


def tactica_de(tactica: str) -> tuple:
    """(la táctica, los nombres que tira antes de empezar). Para enseñarla: «clear F1 F2» no
    es con lo que cerró Lean, es lo que NO usó."""
    m = re.match(r"clear ([^\n]+)\n", tactica or "")
    return (tactica[m.end():], m.group(1).split()) if m else (tactica or "", [])


def quitar_lo_que_choca(sesion, env, lect: Lectura, f: Formal) -> list:
    """LO QUE ESCRIBIÓ EL SISTEMA NO PUEDE CONTRADECIR EL ENUNCIADO (19-12-2026): si de lo de
    delante sale `False` y sin lo del sistema no, lo que sobra se quita ANTES de decidir, y se
    dice. Los hechos de enlace ya tenían esta guarda (`enlace.se_contradice`); los de la
    formalización no, y «las hipótesis de tu enunciado se contradicen» culpaba a la persona de
    un hecho que no escribió. Devuelve los ids quitados."""
    from nucleo.revisor.formal import avisos_de_citas
    fuera, sus_avisos = [], avisos_de_citas(f)
    dicho = dict([(c[0], c[1]) for c in f.citados] + [(h[0], h[1]) for h in f.hipotesis])
    while True:                         # cada vuelta quita algo: dos hechos pueden chocar aparte
        d = Declaracion(id="enunciado", nombre="base_contradictoria",
                        binders=enunciado(f).binders, prop="False")
        suyas = _del_sistema(d, f, lect)
        t = _prueba(sesion, env, d, VACUIDAD)[0] if suyas else ""
        if not t or sin_ellas(sesion, env, d, t, suyas, VACUIDAD):
            break                       # no se contradice, o se contradice lo de la persona
        chocan = culpables(sesion, env, d, t, suyas, VACUIDAD)
        if not chocan:
            break                       # Lean no contestó dos veces lo mismo: no se toca nada
        fuera += chocan
        f.citados = [c for c in f.citados if c[0] not in chocan]
        f.hipotesis = [h for h in f.hipotesis if h[0] not in chocan]
    if not fuera:
        return []
    # el aviso de una cita que ya no está contradecía al resultado: «la prueba no puede salir
    # «bien hecha»» junto a una prueba bien hecha (el banco de fallos plantados, 19-12-2026)
    quedan = avisos_de_citas(f)
    f.avisos = [a for a in f.avisos if a not in sus_avisos or a in quedan]
    f.avisos.append("Al pasar la prueba a Lean el sistema escribió %s que contradice%s tu "
                    "enunciado, y se quit%s antes de mirar los pasos: %s. No es un fallo de tu "
                    "prueba; si un paso lo necesitaba, sale como «Lean no lo decidió»."
                    % ("algo" if len(fuera) == 1 else "%d cosas" % len(fuera),
                       "" if len(fuera) == 1 else "n", "ó" if len(fuera) == 1 else "aron",
                       "; ".join("«%s»" % dicho[i] for i in fuera)))
    return fuera


def _vacuidad_global(sesion, env, lect: Lectura, f: Formal) -> bool:
    """¿Se contradice TODO lo que la prueba afirma junto (las hipótesis, los
    pasos de primer nivel y los hechos de sus razones)? Si no, ningún paso de
    una prueba sin bloques tiene delante algo contradictorio: lo que cada uno
    tiene delante es una parte de eso. Una sola comprobación en vez de una por
    paso (20-11-2026)."""
    from nucleo.revisor.formal import Binder
    bs = list(pegamento(lect, f).binders)
    for p in lect.pasos:
        for i in range(1, len(p.hechos) + 1):
            hid = "%s.r%d" % (p.id, i)
            if f.pasos.get(hid) and f.pasos[hid].prop and hid not in f.no_tipan:
                bs.append(Binder(lean_id(hid, "c_"), f.pasos[hid].prop, "razon", hid))
    dv = Declaracion(id="todo", nombre="todo_vacuo", binders=bs, prop="False")
    r = sesion.comando(_cmd(dv.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return True                       # no se pudo mirar: se mira paso a paso
    t, _ = _prueba(sesion, env, dv, VACUIDAD)
    return bool(t)


_SIN_ESCRIBIR = ("El modelo no escribió este paso en Lean, así que Lean no lo decidió. "
                 "No quiere decir que esté mal.")


#: LO QUE DECIDE EL VEREDICTO, AUNQUE SE HAYA ACABADO EL PLAZO (20-12-2026, el «visor» sobre las
#: revisiones grabadas): de las 7 que agotaron los 10 minutos, en 3 lo único sin mirar fue que los
#: pasos den la conclusión, la pieza más barata y la que decide el veredicto. Los cierres de la
#: estructura (la conclusión, los casos, los absurdos, la inducción) se prueban igual, solo con
#: las tácticas rápidas y con este margen propio, en segundos. Si no cierran, siguen «sin mirar»:
#: no se busca contraejemplo ni se dice que no se siguen.
GRACIA_PARA_LOS_CIERRES = 90


def _a_deshora(sesion, env, d: Declaracion, limite: float, agotado: str) -> Decision:
    """Un cierre de la estructura cuando el plazo ya pasó: UN `first` con las tácticas rápidas
    (nunca una tras otra, aunque caiga: así cada cierre cuesta dos comandos, acotados por los
    latidos; los revisores, 20-12-2026) o «sin mirar»."""
    if time.time() > limite + GRACIA_PARA_LOS_CIERRES:
        return Decision(id=d.id, estado="no_se_miro", nota=agotado)
    r = sesion.comando(_cmd(d.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return Decision(id=d.id, estado="no_formalizado", declaracion=asdict(d),
                        error=(r.error or r.clase))
    tacticas = [t for t in tuple(REPETICION) + tuple(locales_para(d))
                if t not in _ARRIESGADAS and not _va_aparte(t)]
    t = ""
    if tacticas:
        r2 = sesion.comando(_cmd(d.texto(_en_un_first(tacticas))), env=env)
        t = _ganadora(r2, tacticas) if _limpia(r2) else ""
    if t:
        return Decision(id=d.id, estado="se_sigue", tactica=t, declaracion=asdict(d),
                        nota="Se acabó el tiempo de la revisión antes de llegar aquí, pero esto "
                             "se probó igual con las tácticas rápidas, y cerró.")
    # sin declaración, como antes: lo que no se miró no entra en el fichero final
    return Decision(id=d.id, estado="no_se_miro",
                    nota="Se acabó el tiempo de la revisión (%d min) antes de llegar aquí. Se "
                         "probó igual, solo con las tácticas rápidas (las que no buscan en la "
                         "biblioteca), y no cerró; las demás no se llegaron a probar, así que "
                         "esto no dice que no se siga." % (TIEMPO_MAXIMO_POR_PRUEBA // 60))


def decidir(sesion, env, lect: Lectura, f: Formal, limite: Optional[float] = None) -> dict:
    """id → Decision para cada paso, cada hecho y el pegamento. `limite`: el
    instante (time.time()) tras el cual lo que queda dice «no se llegó a mirar»;
    sin él, `TIEMPO_MAXIMO_POR_PRUEBA` desde ahora."""
    out = {}
    limite = limite or (time.time() + TIEMPO_MAXIMO_POR_PRUEBA)
    agotado = ("Se acabó el tiempo de la revisión (%d min) antes de llegar a este "
               "paso: no se llegó a mirar." % (TIEMPO_MAXIMO_POR_PRUEBA // 60))
    con_bloques = any(p.clase == "supone" for p in lect.pasos)
    vacuidad = con_bloques or _vacuidad_global(sesion, env, lect, f)
    if vacuidad:                        # si ni con todo se contradice, no hay nada que quitar
        quitar_lo_que_choca(sesion, env, lect, f)
    for p in lect.pasos:
        if time.time() > limite:
            for x in [p.id] + ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]:
                out[x] = Decision(id=x, estado="no_se_miro", nota=agotado)
            continue
        for i in range(1, len(p.hechos) + 1):
            hid = "%s.r%d" % (p.id, i)
            if hid in f.pasos:
                out[hid] = decidir_afirmacion(sesion, env, lect, f, hid,
                                              mirar_vacuidad=vacuidad)
            else:
                out[hid] = Decision(id=hid, estado="no_formalizado", nota=_SIN_ESCRIBIR)
        sin_juicio = p.clase == "define" or (p.clase == "sea" and _es_universal(f))
        if p.id not in f.pasos and p.clase != "supone" and not sin_juicio:
            # el modelo no lo escribió (`Formal.sin_escribir`): sin él no se decide
            out[p.id] = Decision(id=p.id, estado="no_formalizado", nota=_SIN_ESCRIBIR)
            continue
        if p.clase == "supone":
            out[p.id] = Decision(id=p.id, estado="supuesto")
        elif p.clase == "define":
            out[p.id] = _decidir_define(sesion, env, lect, f, p.id)
        elif p.clase == "sea" and _es_universal(f):
            out[p.id] = Decision(id=p.id, estado="objeto")
        elif p.clase == "sea":
            # «elige un compacto C con ΔC = Ω» dentro de una prueba que no es de
            # un «para todo»: se afirma que existe, y eso se juzga (20-11-2026)
            out[p.id] = _decidir_obtiene(sesion, env, lect, f, p.id)
        elif p.clase == "obtiene":
            out[p.id] = _decidir_obtiene(sesion, env, lect, f, p.id)
        elif p.id in f.pasos:
            out[p.id] = decidir_afirmacion(sesion, env, lect, f, p.id,
                                           mirar_vacuidad=vacuidad)
    # LA INDUCCIÓN (21-11-2026, el banco de verdad): la base, C(0), y el paso,
    # C(n+1) desde C(n), se deciden como un pegamento; que encajen, la composición
    from nucleo.revisor.formal import declaraciones_de_induccion, induccion
    ind = induccion(lect, f)
    for d in (declaraciones_de_induccion(lect, f, ind) if ind else ()):
        if time.time() > limite:
            out[d.id] = _a_deshora(sesion, env, d, limite, agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=vacuidad)
    # LOS CASOS QUE NO ACABAN EN LO MISMO (21-11-2026, Haiku de punta a punta): que
    # cada uno llegue a lo que da su reparto se decide como un pegamento, sin refutar
    from nucleo.revisor.formal import declaraciones_de_absurdos, declaraciones_de_casos
    for d in declaraciones_de_casos(lect, f):
        if time.time() > limite:
            out[d.id] = _a_deshora(sesion, env, d, limite, agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=vacuidad, refutar=False)
    # y las reducciones al absurdo que no acaban en `False`: que lleguen a una
    # contradicción. Sin mirar la vacuidad: que se contradiga es lo que se busca
    for d in declaraciones_de_absurdos(lect, f):
        if time.time() > limite:
            out[d.id] = _a_deshora(sesion, env, d, limite, agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=False, refutar=False)
    pg = pegamento(lect, f)
    pg_max = Declaracion(id="pegamento", nombre="pegamento_max", binders=pg.binders,
                         prop=pg.prop, contexto="maximo")
    if time.time() > limite:
        out["pegamento"] = _a_deshora(sesion, env, pg, limite, agotado)
    else:
        out["pegamento"] = decidir_afirmacion(sesion, env, lect, f, "pegamento", pg,
                                              pg_max, mirar_vacuidad=vacuidad)
    # `propagar` va DESPUÉS del compilado final (texto._revisar_con_lean), solo desde
    # las refutaciones certificadas: aquí aún no lo está ninguna
    return out


_SOLO_NOMBRAR = ("first | exact Eq.refl _ | exact Iff.refl _ | intro _ | "
                 "refine And.intro ?_ ?_")


def dar_nombre(cuantos: int) -> str:
    """La táctica que cierra `∃ a b, a = … ∧ b = …` SOLO si eso es dar nombre: con `=`, `↔` e `∧`
    y nada más. Con `rfl` cerraba también `∃ C, x ≤ C`; con `constructor`, un `≤` de naturales no
    acababa. Comprobada en Lean el 19-12-2026: cierra 14 definiciones y ninguna de 13
    afirmaciones (`tests/test_hipotesis_usadas.py`).

    SIEMPRE SOLA, nunca en un `first`: Lean anota el error de su `by` de dentro y sigue, y la
    rama «cerraría» con un hueco. Sola, el error se ve."""
    return "exact ⟨%s, by repeat' (%s)⟩" % (", ".join("_" * cuantos), _SOLO_NOMBRAR)


def con_su_definicion(cuantos: int) -> str:
    """«Sea m = n² + 1, que es positivo»: la propia definición hace de testigo, y solo se
    demuestra lo que AFIRMA. Sin esto, `∃ m, m = n ^ 2 + 1 ∧ 0 < m` se quedaba sin decidir:
    ninguna de las demás mira dentro de un «existe».

    Cada pieza va entre paréntesis: en una línea, `repeat' a; b` es `repeat' (a; b)`, como
    pasa con `try` (ver `CADENA`). Comprobada en Lean el 19-12-2026: cierra 11 definiciones de
    12 que son ciertas y ninguna de 8 que no lo son."""
    return "\n".join(["apply Exists.intro"] * cuantos + [
        "(repeat' (%s))" % _SOLO_NOMBRAR,
        "(all_goals (first | assumption | positivity | omega | linarith | nlinarith | "
        "(norm_num; done)))"])


def _decidir_define(sesion, env, lect, f, id_) -> Decision:
    """UNA DEFINICIÓN QUE ADEMÁS AFIRMA ALGO SE JUZGA (19-12-2026). «Sea r con m = 2r» dice que m
    es par; «sea n₀ el máximo de S», que lo hay. La lectura los deja como «define», salían
    «introduce un objeto», y los pasos de detrás lo usaban como dado sin que nadie lo dijera: 42
    de los 567 pasos certificados en 101 revisiones. Si basta con dar nombre —lo mira Lean—, es
    un objeto; si no, se juzga como un «obtiene»: que existe algo así.

    NO SE REFUTA: la condición de más suele ponerla la traducción y no la persona."""
    pf = f.pasos.get(id_)
    if not pf or not pf.nuevas or not (pf.prop or "").strip():
        return Decision(id=id_, estado="objeto")
    d0 = declaracion(lect, f, id_, "citado")
    d0.prop = existe(pf)
    t, _ = _prueba(sesion, env, d0, (dar_nombre(len(pf.nuevas)),))
    if t:
        return Decision(id=id_, estado="objeto", tactica=t, declaracion=asdict(d0))
    d = _decidir_obtiene(sesion, env, lect, f, id_, refutar=False)
    if d.estado != "no_formalizado":
        d.nota = ("Este paso no solo da nombre a %s: también afirma %s. %s" % (
            ", ".join(v.nombre for v in pf.nuevas),
            "algo de ello" if d.estado in BIEN + ("trivial", "cierto_biblioteca") else
            "que existe algo así, y Lean no lo dedujo de lo que tiene delante. Compara tu texto con "
            "lo de Lean: si el tuyo solo define, la condición la añadió la traducción; si también "
            "afirma, eso es lo que queda por comprobar", d.nota)).strip()
    return d


def _decidir_obtiene(sesion, env, lect, f, id_, refutar: bool = True) -> Decision:
    """«Sea k con n = 2k» se juzga como `∃ k, n = 2 * k` con lo que cita."""
    pf = f.pasos[id_]
    if not pf.nuevas:
        clase = next((p.clase for p in lect.pasos if p.id == id_), "")
        if clase == "obtiene" and (pf.prop or "").strip():
            # NADA NUEVO QUE OBTENER (21-11-2026): sus letras ya existían —el «mismo k»,
            # `formal._mismos_objetos`—, y lo que dice es una afirmación sobre ellas
            return decidir_afirmacion(sesion, env, lect, f, id_)
        return Decision(id=id_, estado="objeto")
    d0 = declaracion(lect, f, id_, "citado")
    d0.prop = existe(pf)
    dm = declaracion(lect, f, id_, "maximo")
    dm.prop = d0.prop
    return decidir_afirmacion(sesion, env, lect, f, id_, d0, dm, refutar=refutar)


def propagar(lect: Lectura, decisiones: dict, solo_certificados: bool = False) -> None:
    """Un paso que se sigue de uno que no se sigue: ↳ (por las flechas «usa»). Con
    `solo_certificados`, solo desde las refutaciones que confirmó el compilado."""
    malos = {k for k, d in decisiones.items() if d.estado == "no_se_sigue"
             and (d.certificado or not solo_certificados)}
    if not malos:
        return
    usa_de = {p.id: set(p.usa) for p in lect.pasos} if lect is not None else {}
    cambio = True
    while cambio:
        cambio = False
        for k, d in decisiones.items():
            if d.estado not in BIEN + ("cierto_biblioteca", "trivial") or not d.declaracion:
                continue
            usados = {b["ref"] for b in d.declaracion["binders"]
                      if b["rol"] in ("citado", "razon")}
            # la propiedad de un objeto de un «obtiene» que no se sigue, si el
            # paso habla de ese objeto (todo paso de detrás la lleva delante: sin
            # mirar si la nombra, «↳» saldría en todos; la revisión adversarial)
            from nucleo.revisor.formal import menciona
            prop = d.declaracion.get("prop") or ""
            usados |= {b["ref"] for b in d.declaracion["binders"]
                       if b["rol"] == "objeto" and b["ref"] in malos
                       and menciona(prop, b["nombre"])}
            # la propiedad de un «obtiene» sin objetos nuevos (el «mismo k»): no hay
            # objeto que seguir; cuenta si el paso lo cita (lo que dijo que usaba)
            usados |= {b["ref"] for b in d.declaracion["binders"]
                       if b["rol"] == "prop_objeto" and b["ref"] in malos
                       and b["ref"] in usa_de.get(k.partition(".r")[0], ())}
            origen = sorted(usados & malos)
            if origen:
                d.nota = ("Se sigue de %s, que no se sigue: este paso vale solo si aquel "
                          "fuera cierto." % ", ".join(origen))
                d.estado = "depende_de_falso"
                malos.add(k)
                cambio = True


# ═══════════════════════════════════════════════════════════════════════════
# EL FICHERO QUE DICTAMINA
# ═══════════════════════════════════════════════════════════════════════════
def _decl(d: dict) -> Declaracion:
    from nucleo.revisor.formal import Binder
    return Declaracion(id=d["id"], nombre=d["nombre"], prop=d["prop"],
                       contexto=d.get("contexto", ""),
                       binders=[Binder(**b) for b in d["binders"]])


def _args(decl: Declaracion) -> str:
    """Los argumentos con que la composición aplica una declaración."""
    out = []
    for b in decl.binders:
        if b.rol in ("citado", "razon"):
            out.append(lean_id(b.ref, "s_"))
        else:
            out.append(b.nombre)
    return " ".join(out)


def _es_universal(f: Formal) -> bool:
    """¿El enunciado es un «para todo»? Entonces un «sea x» es su variable."""
    return (f.conclusion or "").lstrip().startswith("∀")


def composicion(lect: Lectura, f: Formal, decisiones: dict) -> tuple:
    """(texto del teorema compuesto, motivo si no se puede componer).

    Una plantilla, sin automatización: `have` por paso, `obtain` por objeto
    obtenido, un bloque de absurdo como `fun a => …` y, al final, el pegamento.
    Lo que no es lineal (casos, inducción) no se compone todavía, y se dice."""
    from nucleo.revisor.formal import (es_contradiccion, induccion, lo_que_da_el_absurdo,
                                       ref_de_casos, resultados_de_casos)
    vacuos = [frase_de_estructura(k) or k for k, d in decisiones.items() if d.estado == "vacuo"]
    if vacuos:
        # la declaración de un paso vacuo dice `False`, no lo que dice el paso: con ella el teorema
        # no tipaba, y el fichero que se descarga traía un error (28-12-2026)
        return "", "lo que %s delante %s se contradice" % (
            "tiene" if len(vacuos) == 1 else "tienen", _y(vacuos))
    resultados = resultados_de_casos(lect, f)
    ind = induccion(lect, f)
    if any(p.subclase == "induccion" for p in lect.pasos) and not ind:
        return "", ("la inducción no está en la forma que se sabe componer —una sola, sobre "
                    "la única variable natural, con la conclusión como hipótesis de "
                    "inducción y sin hipótesis sobre esa variable—: que los pasos encajen "
                    "no se comprueba")
    if any(p.clase == "casos" and p.id not in resultados for p in lect.pasos):
        return "", ("un reparto en casos no está bien formado —no hay un caso por disyunto, "
                    "o los casos no acaban en lo mismo—: que encajen no se comprueba")
    if any(p.clase == "sea" for p in lect.pasos) and _es_universal(f):
        return "", ("la prueba introduce objetos con «sea» en un enunciado «para todo»: "
                    "la composición no se comprueba todavía")
    lineas = []

    def _bloque(dentro: str, sangria: str) -> None:
        for p in lect.pasos:
            if p.dentro_de != dentro:
                continue
            for i in range(1, len(p.hechos) + 1):
                hid = "%s.r%d" % (p.id, i)
                if hid in decisiones and decisiones[hid].declaracion:
                    d = _decl(decisiones[hid].declaracion)
                    lineas.append("%shave %s : %s := %s %s" % (
                        sangria, lean_id(hid, "s_"), d.prop, d.nombre, _args(d)))
            dec = decisiones.get(p.id)
            if p.clase == "supone" and p.subclase == "caso":
                continue                    # cada caso va dentro de su reparto (abajo)
            if p.clase in ("afirma", "casos") and dec and dec.declaracion:
                d = _decl(dec.declaracion)
                lineas.append("%shave %s : %s := %s %s" % (
                    sangria, lean_id(p.id, "s_"), d.prop, d.nombre, _args(d)))
            if p.clase == "casos":
                # EL REPARTO (21-11-2026): `rcases` sobre la disyunción y, en cada
                # rama, los pasos de su caso hasta lo que todos dan. Que encajen
                # —cada caso con su disyunto, cada uno con su final— lo dice Lean
                if not (dec and dec.declaracion):
                    raise ValueError("el reparto en casos no se decidió")
                q, casos, ultimos = resultados[p.id]
                lineas.append("%shave %s : %s := by" % (
                    sangria, lean_id(ref_de_casos(p.id), "s_"), q))
                lineas.append("%s  rcases %s with %s" % (
                    sangria, lean_id(p.id, "s_"), " | ".join(lean_id(c, "a_") for c in casos)))
                for c, u in zip(casos, ultimos):
                    inicio = len(lineas)
                    _bloque(c, sangria + "    ")
                    cierre = decisiones.get("cierre:" + c)
                    if u:                   # el caso acaba en lo que da el reparto
                        lineas.append("%s    exact %s" % (sangria, lean_id(u, "s_")))
                    elif cierre and cierre.declaracion:
                        dc = _decl(cierre.declaracion)
                        lineas.append("%s    exact %s %s" % (sangria, dc.nombre, _args(dc)))
                    else:
                        raise ValueError("el caso %s no se cerró" % c)
                    lineas[inicio] = sangria + "  · " + lineas[inicio][len(sangria) + 4:]
                continue
            elif p.clase == "define" and f.pasos.get(p.id) and f.pasos[p.id].nuevas \
                    and not (dec and dec.declaracion):      # sin decidir: la pieza se prueba aquí
                pf = f.pasos[p.id]
                if len(pf.nuevas) == 1:
                    v = pf.nuevas[0]
                    lineas.append("%sobtain ⟨%s, %s⟩ : ∃ %s : %s, %s := ⟨_, rfl⟩" % (
                        sangria, v.nombre, lean_id(p.id, "o_"), v.nombre, v.tipo, pf.prop))
                else:
                    # VARIOS OBJETOS A LA VEZ (28-11-2026, la Proposición 3.2: «u = v y
                    # h = 1 + M + u»): antes no se componía y la prueba no podía
                    # salir «bien hecha». Cada objeto, un hueco que llena `rfl` al partir la
                    # definición; si no los llena, el teorema no compila y se dice
                    nombres = [v.nombre for v in pf.nuevas]
                    lineas.append("%sobtain ⟨%s, %s⟩ : ∃ %s, %s := ⟨%s, by repeat' (first | "
                                  "rfl | intro _ | constructor)⟩" % (
                                      sangria, ", ".join(nombres), lean_id(p.id, "o_"),
                                      " ".join("(%s : %s)" % (v.nombre, v.tipo)
                                               for v in pf.nuevas),
                                      pf.prop, ", ".join("_" for _ in nombres)))
            elif p.clase in ("obtiene", "sea", "define") and dec and dec.declaracion:
                d = _decl(dec.declaracion)
                nombres = ", ".join(v.nombre for v in f.pasos[p.id].nuevas)
                if not nombres:
                    # sin objetos nuevos (el «mismo k»): lo que afirma, con el nombre
                    # de la propiedad de un objeto, que es como lo llevan los de detrás
                    lineas.append("%shave %s : %s := %s %s" % (
                        sangria, lean_id(p.id, "o_"), d.prop, d.nombre, _args(d)))
                    continue
                lineas.append("%sobtain ⟨%s, %s⟩ := id (%s %s)" % (
                    sangria, nombres, lean_id(p.id, "o_"), d.nombre, _args(d)))
            elif p.clase == "supone" and p.subclase == "induccion":
                # LA INDUCCIÓN: la base antes; en la rama `succ`, los pasos del
                # bloque con el `n` de la rama y la hipótesis con su nombre
                db, dp = decisiones.get("induccion_base"), decisiones.get("induccion_paso")
                if not (ind and db and db.declaracion and dp and dp.declaracion):
                    raise ValueError("la base o el paso de la inducción no se decidieron")
                b, pa = _decl(db.declaracion), _decl(dp.declaracion)
                lineas.append("%shave %s : %s := %s %s" % (
                    sangria, lean_id(p.id + ":base", "s_"), b.prop, b.nombre, _args(b)))
                # universal, con un `n` nuevo: la del teorema queda intacta y nada
                # de lo de antes depende del que se induce
                lineas.append("%shave %s : %s := by" % (
                    sangria, lean_id(ref_de_casos(p.id), "s_"), ind["universal"]))
                lineas.append("%s  intro %s" % (sangria, ind["var"]))
                lineas.append("%s  induction %s with" % (sangria, ind["var"]))
                lineas.append("%s  | zero => exact %s" % (sangria, lean_id(p.id + ":base", "s_")))
                lineas.append("%s  | succ %s %s =>" % (sangria, ind["var"], lean_id(p.id, "a_")))
                _bloque(p.id, sangria + "    ")
                lineas.append("%s    exact %s %s" % (sangria, pa.nombre, _args(pa)))
            elif p.clase == "supone" and p.subclase == "absurdo":
                pf = f.pasos.get(p.id)
                ultimo = [q for q in lect.pasos if q.dentro_de == p.id and q.clase == "afirma"]
                if not pf or not ultimo:
                    raise ValueError("bloque de absurdo sin pasos")
                # con objetos («supongamos que hay n con 2n = 1»), lo que da el bloque es
                # que no los hay, y el `fun` los saca con su nombre (29-11-2026)
                patron = ("⟨%s, %s⟩" % (", ".join(v.nombre for v in pf.nuevas),
                                        lean_id(p.id, "a_")) if pf.nuevas
                          else lean_id(p.id, "a_"))
                lineas.append("%shave %s : %s := fun %s => by" % (
                    sangria, lean_id(p.id, "s_"), lo_que_da_el_absurdo(pf), patron))
                _bloque(p.id, sangria + "  ")
                fin = f.pasos.get(ultimo[-1].id)
                contra = decisiones.get("contradiccion:" + p.id)
                if fin and es_contradiccion(fin.prop):
                    lineas.append("%s  exact %s" % (sangria, lean_id(ultimo[-1].id, "s_")))
                elif contra and contra.declaracion:     # no acaba en `False`: su cierre
                    dc = _decl(contra.declaracion)
                    lineas.append("%s  exact %s %s" % (sangria, dc.nombre, _args(dc)))
                else:
                    raise ValueError("la reducción al absurdo %s no llega a una contradicción"
                                     % p.id)

    try:
        _bloque("", "  ")
    except ValueError as e:
        return "", str(e)
    pg = _decl(decisiones["pegamento"].declaracion) if decisiones.get("pegamento") and \
        decisiones["pegamento"].declaracion else pegamento(lect, f)
    lineas.append("  exact %s %s" % (pg.nombre, _args(pg)))
    cab = enunciado(f, "por_tus_pasos")
    return cab.firma() + " := by\n" + "\n".join(lineas), ""


def fichero(modulos: list, decisiones: dict, compuesto: str, f: Formal,
            falla_del_enunciado: str = "", prueba_directa: str = "",
            extras: tuple = (), preambulo: str = "set_option autoImplicit false") -> str:
    """Todo lo encontrado, en un fichero: cada declaración con su táctica (o
    `sorry`), cada negación con su contraejemplo, la composición y el enunciado.
    Lo que no tipó (⚙️) no entra: ya se sabe que no compila. `preambulo`: lo que va detrás de
    los imports; con las definiciones del documento, ellas (`hoja.Hoja.preambulo`)."""
    partes = ["\n".join("import " + m for m in modulos), preambulo]
    vistos = set()
    for d in decisiones.values():
        if not d.declaracion or d.estado == "no_formalizado":
            continue
        decl = _decl(d.declaracion)
        if decl.nombre in vistos:
            continue
        vistos.add(decl.nombre)
        tac = d.tactica if (d.tactica and d.estado not in
                            ("no_se_sigue", "no_se_sigue_de_lo_citado")) else "sorry"
        partes.append(decl.texto(tac))
        if d.falla:
            partes.append("theorem %s_falla : ¬ (type_of%% @%s) := by\n  %s"
                          % (decl.nombre, decl.nombre, d.falla.replace("\n", "\n  ")))
    if compuesto:
        partes.append(compuesto)
    en = enunciado(f)
    partes.append(en.texto("sorry"))
    if prueba_directa:
        partes.append(enunciado(f, "enunciado_directo").texto(prueba_directa))
    if falla_del_enunciado:
        partes.append("theorem enunciado_falla : ¬ (type_of%% @enunciado) := by\n  %s"
                      % falla_del_enunciado.replace("\n", "\n  "))
    partes += [x for x in extras if x]
    return "\n\n".join(partes) + "\n"


def es_un_paso(constante: str) -> bool:
    """¿`constante` es la DECLARACIÓN de un paso (o el pegamento)? Una prueba que
    la usa se apoya en lo que ese paso concluye sin citarlo, y no cuenta.

    Un AUXILIAR no lo es (`paso_p1_max._simp_1_1`, `….proof_1`): `simp` y `aesop`
    los crean con el nombre de la declaración y son lemas cerrados y demostrados,
    que no suponen nada. 21-11-2026: la regla anterior («empieza por paso_»)
    rechazaba los de la propia declaración, y p1 y p2 del Teorema A con Haiku,
    que Lean demostró, salían «no decidido»."""
    # también la base y el paso de una inducción y el cierre de un caso: `exact?`
    # busca en todo el fichero y los encontraría (21-11-2026)
    return "." not in constante and (constante.startswith(("paso_", "induccion_", "cierre_",
                                                           "contradiccion_"))
                                     or constante == "pegamento")


def leer_fichero(result, decisiones: dict) -> dict:
    """Cada decisión, confirmada o rebajada por los axiomas de SU declaración.
    Devuelve lo que se certificó de la composición y del enunciado."""
    from nucleo.lean.client import AXIOMAS_DE_LEAN
    axiomas = getattr(result, "axiomas", {}) or {}
    usa = ((getattr(result, "constantes", {}) or {}).get("declaraciones") or {})
    completa = bool(getattr(result, "auditoria_completa", False))

    def _limpio(nombre: str) -> bool:
        if not completa or nombre not in axiomas:
            return False
        if set(axiomas[nombre]) - AXIOMAS_DE_LEAN:
            return False
        prueba = (usa.get(nombre) or {}).get("prueba") or []
        return not any(es_un_paso(c) and c != nombre for c in prueba)

    for d in decisiones.values():
        if not d.declaracion:
            continue
        nombre = d.declaracion["nombre"]
        if d.estado in ("no_se_sigue", "no_se_sigue_de_lo_citado"):
            d.certificado = _limpio(nombre + "_falla")
        elif d.estado in BIEN + ("cierto_biblioteca", "vacuo", "depende_de_falso", "trivial"):
            d.certificado = _limpio(nombre)
        if not d.certificado and d.estado not in ("no_decidido", "no_formalizado",
                                                   "supuesto", "objeto", "no_se_miro"):
            d.nota = ("La sesión lo encontró, pero el compilado final no lo confirmó: "
                      "no cuenta. " + d.nota).strip()
            d.estado = "no_decidido"
    compuesto = axiomas.get("por_tus_pasos")
    directo = axiomas.get("enunciado_directo")
    return {
        "composicion_certificada": bool(completa and compuesto is not None
                                        and not set(compuesto) - AXIOMAS_DE_LEAN),
        "enunciado_directo_certificado": bool(completa and directo is not None
                                              and not set(directo) - AXIOMAS_DE_LEAN),
        "enunciado_falso_certificado": bool(completa and "enunciado_falla" in axiomas
                                            and not set(axiomas["enunciado_falla"])
                                            - AXIOMAS_DE_LEAN),
        "auditoria_completa": completa,
    }
