"""
Cliente Lean 4
==============

Cliente bidireccional para comunicacion con Lean 4.
Utiliza el REPL de Lake para enviar comandos y recibir feedback.

Flujo:
    Usuario -> LLM -> Nucleo -> LeanClient -> Lean 4
                                    |
                              LeanResult
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import json
import os
import re
import tempfile
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Optional, Any
import logging

from nucleo.lean import constantes_usadas as _constantes_usadas
from nucleo.lean import hipotesis_usadas as _hipotesis_usadas
from nucleo.lean import instancias_ajenas as _instancias_ajenas
from nucleo.lean.filtro import prohibido

logger = logging.getLogger(__name__)


# LO QUE NO PUEDE SER UN «VERIFICADO» (27-10-2026). En el banco de la
# transición, 3 de los 50 verificados de la repetición de A eran ficheros con
# solo la cabecera: el modelo agotó sus tokens pensando, el sistema puso sus
# imports, Lean compiló sin errores y el veredicto fue SUCCESS. Y Lean acepta
# también un `axiom` declarado en el propio fichero, que hace verdadero
# cualquier enunciado. Un verificado tiene que enunciar algo, y su prueba solo
# puede apoyarse en los tres axiomas de Lean.
AXIOMAS_DE_LEAN = frozenset({"propext", "Classical.choice", "Quot.sound"})
_DECLARA = re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*"
                      r"(?:theorem|lemma|example)\b")
_AXIOMA_PROPIO = re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected)\s+)*axiom\s")
#: Un `example` no deja nada en el entorno: para auditarlo se compila con nombre.
_EJEMPLO = re.compile(r"(?m)^(\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*)"
                      r"example\b")
SIN_TEOREMA = ("El código no enuncia ningún `theorem`, `lemma` ni `example`: "
               "no hay nada que verificar.")
AXIOMA_PROPIO = ("El código declara un `axiom` propio: con él se demuestra cualquier "
                 "cosa, así que no cuenta como verificado.")
#: Lo que se ejecutaría al compilarlo (29-12-2026, ver `nucleo/lean/filtro.py`). Lo lee la persona y
#: también el modelo, que en la revisión recibe este texto como error.
NO_SE_COMPILA = ("El código no se ha compilado: trae %s. Eso se ejecuta en este ordenador al "
                 "compilarlo, o cambia lo que significa un enunciado sin que se vea. Hay que "
                 "quitarlo, también si solo está en un comentario.")
#: Lean lo acepta, pero el enunciado ya no dice lo que parece (29-12-2026, `instancias_ajenas.py`):
#: con una `instance` de `<` propia, el chat daba «5 < 3» por verificado.
INSTANCIA_AJENA = ("El código redefine una estructura que Mathlib ya da (%s): con ella, un enunciado "
                   "como «5 < 3» puede no significar lo que parece, y no cuenta como verificado. Hay "
                   "que quitar esa instancia, o usarla sobre un tipo propio.")
SIN_MIRAR_INSTANCIAS = ("No se pudo comprobar que las instancias del código no cambien lo que dice "
                        "el enunciado: no cuenta como verificado.")

# LA AUDITORÍA RECORRE EL ENTORNO (02-11-2026). Se añadía un `#print axioms`
# por cada `theorem`/`lemma` con nombre que reconocía una regex, y solo de los
# que no eran `private`; el que no encontraba su teorema se callaba. Quedaban
# sin auditar un `example`, un `private theorem` y todo lo que hubiera detrás
# de un `#exit` del modelo: con un `native_decide` dentro, el sello de
# verificado salía igual. Lo encontró el guardián del camino en el primer
# barrido del equipo de alineación.
#
# Ahora una sola orden al final recorre TODO lo declarado en el fichero, con el
# nombre que Lean le dio de verdad (`map₂`: lo de aquí, no lo importado), y
# cierra con una marca. Si la marca no llega, la auditoría no se hizo y el
# código no cuenta como verificado. Probado en Lean v4.29 sobre un `private` y
# un `example` con `native_decide` (tmp/auditoria_verificador/, 02-11-2026).
_MARCA_AXIOMAS = "NLE-AXIOMAS"
_MARCA_FIN = "NLE-AUDITORIA-FIN"
_AUDITORIA = (
    "#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
    "  let env ← Lean.getEnv\n"
    "  for (n, _) in env.constants.map₂.toList do\n"
    "    let axs ← Lean.collectAxioms n\n"
    '    Lean.logInfo m!"' + _MARCA_AXIOMAS + ' {n} := {axs.toList}"\n'
    '  Lean.logInfo "' + _MARCA_FIN + '"\n'
)
_AXIOMAS_DE = re.compile(re.escape(_MARCA_AXIOMAS) + r" (.+?) := \[(.*)\]$")
# EL RANGO DE CADA DECLARACIÓN, DICHO POR LEAN (20-11-2026). Para revisar el
# código de otra persona hay que saber a qué declaración pertenece cada error y
# cada `sorry`; la regex de nombres corta los que llevan punto y no ve los
# `namespace`. Lean guarda el rango de cada declaración del fichero
# (`findDeclarationRanges?`). Va en su propia orden, DETRÁS de la marca final
# de la auditoría: si fallara, la auditoría ya terminó y el veredicto no cambia.
# Solo se añade en el modo fiel (`check_code(fiel=True)`).
_MARCA_RANGO = "NLE-RANGO"
_RANGOS = (
    "#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
    "  let env ← Lean.getEnv\n"
    "  for (n, _) in env.constants.map₂.toList do\n"
    "    if let some r ← Lean.findDeclarationRanges? n then\n"
    '      Lean.logInfo m!"' + _MARCA_RANGO + ' {n} := {r.range.pos.line} '
    '{r.range.endPos.line}"\n'
)
_RANGO_DE = re.compile(re.escape(_MARCA_RANGO) + r" (.+?) := (\d+) (\d+)$")
#: Lean deja de informar a los 100 errores y sale; `set_option maxErrors` dentro
#: del fichero no sirve, solo la línea de órdenes (memoria del 28-09-2026: «95 de
#: 447» cuando eran 226). Con un tope alto, un fichero con muchos errores sigue
#: diciendo los de detrás.
MAX_ERRORES = 100000


def con_saltos_lf(texto: str) -> str:
    """Los finales de línea, en LF. Un `.lean` guardado en Windows llega con CRLF y,
    escrito en modo texto, Python le añadía otro CR: «isolated carriage returns are
    not allowed» en la línea 1 de una prueba correcta (21-11-2026, la prueba por la
    app). CRLF → LF y CR suelto → LF dejan las mismas líneas: la «línea N» que se
    dice es la del editor de la persona."""
    return (texto or "").replace("\r\n", "\n").replace("\r", "\n")


SIN_AUDITAR = ("La auditoría de axiomas no llegó al final (un `#exit`, o un error al "
               "recorrer las declaraciones): sin ella no se puede decir que la prueba "
               "solo use los axiomas de Lean.")
#: Cómo empieza cada rechazo del propio verificador, no de Lean: con algo que se
#: ejecuta, sin teorema o con un `axiom` propio, Lean ni llega a correr; con axiomas o
#: instancias ajenos, o sin auditar, Lean aceptó y quien rechaza es la auditoría.
RECHAZOS_DEL_VERIFICADOR = (SIN_TEOREMA[:40], AXIOMA_PROPIO[:40], SIN_AUDITAR[:40],
                            "La prueba depende de axiomas que no son los de Lean",
                            INSTANCIA_AJENA.split("%s")[0], SIN_MIRAR_INSTANCIAS[:40],
                            NO_SE_COMPILA.split("%s")[0])
#: Y los que se dan sin llamar a Lean: de esos no se puede decir que Lean rechazara nada.
SIN_LLEGAR_A_LEAN = (SIN_TEOREMA[:40], AXIOMA_PROPIO[:40], NO_SE_COMPILA.split("%s")[0])


# ═══════════════════════════════════════════════════════════════════════════
# MATHLIB ENTERO (07-11-2026)
# ═══════════════════════════════════════════════════════════════════════════
#: Para compilar en ~15 s y no en ~61 s (en el disco USB), `_normalize_code`
#: cambia `import Mathlib` por una cabecera recortada. Lo que se queda fuera no
#: siempre da un error que lo nombre: una instancia que falta (`UniformSpace ℝ`)
#: da «failed to synthesize», y una notación sin su módulo (`∫`) da «expected
#: token». Ni la reparación de imports ni el modelo pueden arreglar lo que el
#: mensaje no nombra. Medido el 07-11-2026 sobre los 40 ERROR de la campaña del
#: 29-10, por el camino servido: con el reintento, 17 pasan a compilar sin
#: errores —5 pruebas completas, 4 fieles según el juez, y 12 SORRY con el
#: enunciado ya bien— (scripts/reintento_con_mathlib_entero.py).
#:
#: El modo vale para TODA la consulta una vez elegido: la cascada que viene
#: después compila con la misma cabecera que el enunciado. Es una variable de
#: contexto, y no un atributo del cliente, porque la interfaz puede atender dos
#: consultas a la vez con el mismo cliente.
_MATHLIB_ENTERO: contextvars.ContextVar = contextvars.ContextVar("mathlib_entero", default=False)


@contextlib.contextmanager
def con_mathlib_entero(activo: bool = True):
    """Dentro de este bloque, `_normalize_code` deja `import Mathlib` entero."""
    token = _MATHLIB_ENTERO.set(bool(activo))
    try:
        yield
    finally:
        _MATHLIB_ENTERO.reset(token)


def mathlib_entero() -> bool:
    """¿Está la consulta en curso compilando con Mathlib entero?"""
    return bool(_MATHLIB_ENTERO.get())


def cabecera_entera(code: str) -> str:
    """Los `import` del principio, cambiados por un solo `import Mathlib`."""
    lineas = code.split("\n")
    i = 0
    while i < len(lineas) and (lineas[i].strip().startswith("import ")
                               or not lineas[i].strip()):
        i += 1
    return "\n".join(["import Mathlib"] + lineas[i:])


def _sin_comentarios(codigo: str) -> str:
    return re.sub(r"--[^\n]*", "", re.sub(r"/-.*?-/", " ", codigo, flags=re.S))


def _auditar_axiomas(result: "LeanResult", desde: int, exigir: bool = True,
                     instancias: bool = False) -> "LeanResult":
    """Separa lo que Lean dijo del código de lo que dijo la auditoría añadida
    (desde la línea `desde`; ver `_AUDITORIA`), y deja en ERROR un SUCCESS que
    dependa de un axioma que no es de Lean.

    Con `exigir`, un SUCCESS cuya auditoría no llegó a su marca final pasa a
    ERROR: antes se callaba, y por ese hueco pasaban el `example`, el `private`
    y el `#exit`. Quien compila definiciones y no pruebas no lo exige.
    Con `instancias`, tampoco vale el que redefina una estructura de Mathlib."""
    propios, auditoria = [], []
    for m in result.messages:
        linea = (m.get("pos") or {}).get("line", 0)
        (auditoria if linea >= desde else propios).append(m)
    completa = False
    de_la_orden, de_hipotesis = [], []
    for m in auditoria:
        texto = " ".join((m.get("data") or "").split())
        a = _AXIOMAS_DE.match(texto)
        if a:
            result.axiomas[a.group(1)] = [x.strip() for x in a.group(2).split(",") if x.strip()]
        elif texto == _MARCA_FIN:
            completa = True
        elif _RANGO_DE.match(texto):
            r = _RANGO_DE.match(texto)
            result.rangos[r.group(1)] = (int(r.group(2)), int(r.group(3)))
        elif _constantes_usadas.es_de_la_orden(texto):
            de_la_orden.append(texto)
        elif _hipotesis_usadas.es_de_la_orden(texto):
            de_hipotesis.append(texto)
    result.auditoria_completa = completa
    # Lo que Lean usó, para decodificarlo al grafo. No toca el veredicto: si
    # la orden falla, el alumno pierde ese paso del panel y nada más.
    if de_la_orden:
        result.constantes = _constantes_usadas.leer(de_la_orden)
    if de_hipotesis:
        result.hipotesis = _hipotesis_usadas.leer(de_hipotesis)
    result.messages = propios
    errores_propios = any(m.get("severity") == "error" for m in propios)
    if (result.status == LeanResultStatus.ERROR and not errores_propios
            and any(m.get("severity") == "error" for m in auditoria)):
        texto = " ".join((m.get("data") or "") for m in propios).lower()
        result.status = (LeanResultStatus.SORRY if "sorry" in texto else
                         LeanResultStatus.INCOMPLETE if result.goals else
                         LeanResultStatus.SUCCESS)
    if exigir and not completa and result.status == LeanResultStatus.SUCCESS:
        result.status = LeanResultStatus.ERROR
        result.messages.append({"severity": "error", "pos": {"line": 1, "column": 0},
                                "data": SIN_AUDITAR})
    ajenos = sorted({x for xs in result.axiomas.values() for x in xs}
                    - AXIOMAS_DE_LEAN - {"sorryAx"})
    if ajenos and result.status == LeanResultStatus.SUCCESS:
        result.status = LeanResultStatus.ERROR
        result.messages.append({"severity": "error", "pos": {"line": 1, "column": 0},
                                "data": "La prueba depende de axiomas que no son los de "
                                        "Lean: %s" % ", ".join(ajenos)})
    if instancias and result.status == LeanResultStatus.SUCCESS:
        ajenas, fin = _instancias_ajenas.leer(auditoria)
        if ajenas or not fin:
            result.status = LeanResultStatus.ERROR
            result.messages.append({
                "severity": "error", "pos": {"line": 1, "column": 0},
                "data": (INSTANCIA_AJENA % _instancias_ajenas.en_palabras(ajenas) if ajenas
                         else SIN_MIRAR_INSTANCIAS)})
    return result


class LeanResultStatus(Enum):
    """Estado del resultado de Lean."""
    SUCCESS = auto()        # Prueba completada
    ERROR = auto()          # Error de compilacion/tipo
    TIMEOUT = auto()        # Timeout excedido
    INCOMPLETE = auto()     # Prueba incompleta (goals pendientes)
    SORRY = auto()          # Contiene sorry
    NOT_AVAILABLE = auto()  # lake/lean no instalado en este entorno


@dataclass
class LeanGoal:
    """Un goal de Lean pendiente de resolver."""
    index: int
    hypothesis: list[str]
    target: str

    def __str__(self) -> str:
        hyps = "\n".join(f"  {h}" for h in self.hypothesis)
        return f"Goal {self.index}:\n{hyps}\n⊢ {self.target}"


@dataclass
class LeanResult:
    """
    Resultado de ejecutar codigo Lean.

    Attributes:
        status: Estado del resultado
        goals: Lista de goals pendientes (si hay)
        messages: Mensajes de Lean (errores, warnings, info)
        output: Output completo de Lean
        elapsed_ms: Tiempo de ejecucion en ms
    """
    status: LeanResultStatus
    goals: list[LeanGoal] = field(default_factory=list)
    messages: list[dict[str, Any]] = field(default_factory=list)
    output: str = ""
    elapsed_ms: float = 0.0
    #: EL CODIGO QUE LEAN VIO DE VERDAD, que no es el que se le paso.
    #:
    #: `check_code` normaliza antes de compilar y —entre otras cosas— BORRA
    #: `import Mathlib` (cabecera estrecha ~11 s frente a ~24 s de Mathlib
    #: entero, data/coste_de_mathlib.json; no los 742 s que decia antes).
    #: El llamante se quedaba con el codigo ORIGINAL y era ese el que se
    #: enseñaba junto al veredicto: el alumno veia `import Mathlib` y un error
    #: diciendo que un lema no existe, cuando con ese import si existe.
    #:
    #: En un sistema cuya tesis es «Lean respalda este codigo», enseñar un
    #: codigo que Lean no ha visto rompe la tesis. Aqui viaja el de verdad.
    codigo_verificado: str = ""
    #: teorema -> los axiomas de los que depende, de `#print axioms`
    #: (27-10-2026; ver `_auditar_axiomas`)
    axiomas: dict[str, list[str]] = field(default_factory=dict)
    #: lo que Lean dice que usó cada declaración del fichero —las constantes
    #: de su enunciado y las de su prueba elaborada—, sin interpretar
    #: (10-11-2026; ver `nucleo/lean/constantes_usadas.py`). Lo decodifica al
    #: grafo `nucleo/graph/codificacion.py`. Vacío si la orden no corrió.
    constantes: dict[str, Any] = field(default_factory=dict)
    #: qué hipótesis usó la prueba de cada teorema, por su sitio (19-12-2026; ver
    #: `nucleo/lean/hipotesis_usadas.py`). Solo si se pidió; vacío si la orden no corrió
    hipotesis: dict[str, Any] = field(default_factory=dict)
    #: si la auditoría de axiomas llegó a su marca final (20-11-2026). Sin ella,
    #: `axiomas` puede estar incompleto: una declaración que no aparece ahí no
    #: es una declaración sin axiomas, es una que no se miró.
    auditoria_completa: bool = False
    #: declaración -> (primera línea, última línea), dicho por Lean; solo en el
    #: modo fiel, donde las líneas son las del código de la persona
    rangos: dict[str, tuple] = field(default_factory=dict)

    @property
    def is_success(self) -> bool:
        return self.status == LeanResultStatus.SUCCESS

    @property
    def has_errors(self) -> bool:
        return any(m.get("severity") == "error" for m in self.messages)

    @property
    def error_messages(self) -> list[str]:
        # Lean emite el texto en "data"; "message" es de otros formatos. Leer
        # solo "message" devolvia [''] siempre, lo que dejaba ciego todo el
        # diagnostico de errores (incluidos los _LEAN_HINTS del nucleo).
        return [
            (m.get("data") or m.get("message") or "")
            for m in self.messages
            if m.get("severity") == "error"
        ]

    @property
    def error_kinds(self) -> list[str]:
        """El TIPO estructurado de cada error, tal como lo emite Lean.

        Lean con `--json` etiqueta cada mensaje:

            {"kind": "lean.unknownIdentifier._namedError",
             "data": "Unknown identifier `Basis.exists_basis`", ...}

        Ese campo llegaba entero en `messages` y no lo miraba nadie: el triaje
        de `core.py` clasificaba por SUBCADENA sobre el texto. Y el texto no es
        estable — para el MISMO fallo Lean escribe

            «Unknown identifier `Basis.exists_basis`»            (coincide)
            «The identifier `Basis` is unknown, y autoImplicit…»  (NO coincide)

        La segunda forma es la que aparece cuando `autoImplicit` convierte el
        nombre desconocido en una variable implicita, que es justo el caso que
        se colo. Clasificar por `kind` no depende de como este redactado el
        mensaje.
        """
        return [
            (m.get("kind") or "")
            for m in self.messages
            if m.get("severity") == "error"
        ]

    def get_first_error(self) -> Optional[str]:
        errors = self.error_messages
        return errors[0] if errors else None

    # Backwards-compat aliases used across codebase
    @property
    def success(self) -> bool:
        return self.is_success

    @property
    def errors(self) -> list[str]:
        return self.error_messages

    @property
    def error_message(self) -> Optional[str]:
        return self.get_first_error()


class LeanClient:
    """
    Cliente para comunicacion bidireccional con Lean 4.

    Metodos principales:
    - check_code: Verificar codigo Lean
    - check_theorem: Verificar un teorema

    Example:
        client = LeanClient(project_path="./")
        result = await client.check_theorem(
            name="my_theorem",
            statement="∀ n : Nat, n + 0 = n",
            proof="intro n; rfl"
        )
        if result.is_success:
            print("Prueba verificada!")
    """

    def __init__(
        self,
        project_path: Optional[Path | str] = None,
        lean_path: str = "lake",
        timeout_ms: int = 360000,
    ):
        """
        Inicializar cliente Lean.

        Args:
            project_path: Ruta al proyecto Lean (con lakefile.toml)
            lean_path: Ruta al ejecutable lake
            timeout_ms: Timeout en milisegundos
        """
        self.project_path = Path(project_path) if project_path else Path.cwd()
        self.lean_path = self._resolve_lake(lean_path)
        self.timeout_s = timeout_ms / 1000.0

    @staticmethod
    def _resolve_lake(lean_path: str) -> str:
        """Resolver ruta real de lake: PATH → elan default → argumento original."""
        import shutil
        # Si ya es una ruta absoluta existente, usarla directamente
        if Path(lean_path).is_absolute() and Path(lean_path).exists():
            return lean_path
        # Buscar en PATH (funciona en Linux/Mac y Windows si elan está en PATH)
        found = shutil.which(lean_path)
        if found:
            return found
        # Fallback: ubicación por defecto de elan en Windows y Unix
        candidates = [
            Path.home() / ".elan" / "bin" / "lake",
            Path.home() / ".elan" / "bin" / "lake.exe",
            Path("/usr/local/bin/lake"),
        ]
        for c in candidates:
            if c.exists():
                logger.info(f"lake encontrado en: {c}")
                return str(c)
        logger.warning(f"lake no encontrado — usando '{lean_path}' (puede fallar)")
        return lean_path

    # Header mínimo garantizado para tácticas y tipos básicos
    #
    # `FieldSimp` NO ES OPCIONAL, y su falta apagaba la cascada entera.
    # `SOLVER_CASCADE` incluye `field_simp`, y desde el 2026-09-04 la cascada
    # va en UN `first | (t ; done) | …`. Un `first` es una sola pieza de
    # sintaxis: si UNA táctica no existe, Lean rechaza el bloque entero al
    # analizarlo —«unknown tactic»— sin probar ninguna rama. Sin este import
    # la cascada servida no cerraba ni `a + b = b + a`. Medido el 2026-09-21
    # contra Lean, cuatro casos con la cascada de doce:
    #
    #     sin FieldSimp   0 de 3 cierran (+ el agotado)   ~10,8 s
    #     con FieldSimp   3 de 3 (ring, field_simp, linarith)   ~11,2 s
    #
    # Lo vigila `tests/test_cascada_un_compilado.py::test_el_bloque_compila_
    # contra_lean`, que compila de verdad: los tests de antes usaban un Lean
    # de mentira y por eso no podían verlo.
    _SAFE_HEADER = (
        "import Mathlib.Tactic.Ring\n"
        "import Mathlib.Tactic.Linarith\n"
        "import Mathlib.Tactic.NormNum\n"
        "import Mathlib.Tactic.Positivity\n"
        "import Mathlib.Tactic.FieldSimp\n"
        "import Mathlib.Algebra.Order.Field.Basic\n"
        "import Mathlib.Data.Real.Basic\n"
    )

    #: `set_option relaxedAutoImplicit false`: solo los nombres de UNA letra
    #: (con cifras, subindices o primas: `α`, `x₁`, `n'`) se vuelven variables
    #: implicitas. Un nombre largo que Lean no conoce es un nombre que falta,
    #: no una variable.
    #:
    #: CON AUTOIMPLICIT RELAJADO, UN IMPORT QUE FALTA NO SE NOMBRA. Ante
    #: `[MetricSpace X]` sin su modulo, Lean hace de `MetricSpace` una variable
    #: y contesta «invalid binder annotation, type is not a class instance
    #: ?m.2», sin nombre que buscar: la reparacion de imports no puede actuar,
    #: y la revision tampoco, porque el sistema le vuelve a quitar al modelo el
    #: `import Mathlib`. Paso con `Module.Basis` y otra vez con el teorema del
    #: punto fijo (22-10-2026). Sin relajar, Lean dice «Unknown identifier
    #: `MetricSpace`», que la reparacion si sabe tratar.
    #:
    #: Y ES ADEMAS LO QUE SE VERIFICA. Un concepto que falta convertido en
    #: variable cambia el enunciado: ya no habla de espacios metricos sino de
    #: cualquier cosa que se llame asi. Mathlib compila con autoImplicit
    #: apagado por esa razon.
    #:
    #: Medido (scripts/cabecera_de_los_nombres.py): sobre las 66
    #: formalizaciones grabadas, 34 elaboran frente a 32, con 0 perdidas. Y
    #: de 1 140 enunciados reales con Mathlib entera dejan de compilar 3
    #: (scripts/autoimplicit_relajado.py): dos estaban mal formalizados y solo
    #: compilaban porque un producto se volvia variable —`(abc)^(1/3)` por
    #: `a*b*c`, `ax^3` por `a*x^3`— y uno nombra un universo de dos letras.
    #: Interruptor para poder medirlo contra su ausencia.
    _AUTOIMPLICIT_SOLO_CORTOS = True

    #: Los `import` del modelo suben al principio (ver `_normalize_code`).
    #: Interruptor para poder medirlo contra su ausencia.
    _SUBIR_LOS_IMPORT = True

    # Imports adicionales disparados por palabras clave en el código
    _TOPIC_IMPORTS: list[tuple[list[str], str]] = [
        # Producto interno / normas
        (["inner", "⟪", "InnerProductSpace", "norm_sq", "inner_self"],
         "import Mathlib.Analysis.InnerProductSpace.Basic"),
        (["inner", "⟪", "InnerProductSpace"],
         "import Mathlib.Analysis.InnerProductSpace.PiL2"),
        # Análisis real / complejo
        # 'Topology' entra como palabra clave por los `open ... Topology ...`:
        # el normalizador CONSERVA las lineas `open` pero retira el
        # `import Mathlib` que las respaldaba, asi que el namespace se queda
        # sin modulo y Lean aborta con "unknown namespace". Medido sobre
        # LeanWorkbookProofs: 6 de 8 roturas en la muestra eran esto.
        (["Continuous", "continuous", "IsOpen", "isClosed", "Filter", "Topology"],
         "import Mathlib.Topology.Basic"),
        (["deriv", "HasDerivAt", "differentiable"],
         "import Mathlib.Analysis.Calculus.Deriv.Basic"),
        (["integral", "MeasureTheory", "∫"],
         "import Mathlib.MeasureTheory.Integral.IntervalIntegral"),
        # Álgebra lineal. Determinant se movio a un subdirectorio: el modulo
        # antiguo no existe, y al inyectarlo Lean abortaba con "object file
        # ... does not exist" antes de mirar el teorema.
        (["LinearMap", "Matrix", "det", "eigenvalue"],
         "import Mathlib.LinearAlgebra.Matrix.Determinant.Basic"),
        (["trace", "Matrix.trace"],
         "import Mathlib.LinearAlgebra.Matrix.Trace"),
        # Números
        (["Nat.Prime", "prime", "Finset.sum"],
         "import Mathlib.Data.Nat.Prime.Basic"),
        # Aritmetica modular. La NOTACION `a ≡ b [MOD n]` vive aqui, no solo
        # los lemas: sin este import Lean ni siquiera PARSEA el enunciado y
        # devuelve "expected token", un error de sintaxis que no menciona
        # ningun identificador — asi que repair_imports, que busca
        # "unknown identifier", tampoco puede rescatarlo.
        #
        # Es el caso del teorema chino del residuo: el modelo escribia
        # `import Mathlib` (correcto), _normalize_code lo quitaba por coste
        # —~24 s frente a ~11 s— y la cabecera estrecha no traia ModEq, asi
        # que el codigo valido se volvia imparseable.
        (["[MOD ", "ModEq", "Nat.Coprime", "chineseRemainder", "≡"],
         "import Mathlib.Data.Nat.ModEq"),
        (["ZMod", "Nat.totient", "eulerPhi", "orderOf"],
         "import Mathlib.Data.ZMod.Basic"),
        (["gcd", "lcm", "Nat.gcd", "Nat.lcm"],
         "import Mathlib.Data.Nat.GCD.Basic"),
        # ── Huecos encontrados auditando LeanWorkbookProofs ────────────────
        #
        # scripts/audit_normalizer.py pasa las 29.750 pruebas Lean 4 del
        # dataset —que compilan— por _normalize_code y comprueba si la
        # notacion que usan se queda sin su modulo al retirar `import Mathlib`.
        # Resultado del barrido: 2.591 pruebas (8,7%) quedaban cojas. Estos
        # son los siete huecos, por frecuencia. Todos los modulos verificados
        # contra el arbol de fuentes de este Mathlib.
        (["Finset", "∑ ", "∏ ", "Finset.sum", "Finset.prod"],
         "import Mathlib.Algebra.BigOperators.Group.Finset.Defs"),   # 1.005 + 1.000
        (["[ZMOD ", "Int.ModEq", "Int.emod", "Int.gcd"],
         "import Mathlib.Data.Int.ModEq"),                            # 698
        (["Real.sqrt", "Real.log", "Real.exp", "Real.rpow", "Real.pi"],
         "import Mathlib.Analysis.SpecialFunctions.Log.Basic"),       # 604
        (["Real.rpow", "^(", "rpow"],
         "import Mathlib.Analysis.SpecialFunctions.Pow.Real"),
        (["Nat.choose", "choose ", "binomial"],
         "import Mathlib.Data.Nat.Choose.Basic"),                     # 236
        (["Nat.factorial", "factorial", "!"],
         "import Mathlib.Data.Nat.Factorial.Basic"),                  # 86
        (["⌊", "⌉", "⌈", "Int.floor", "Int.ceil", "Nat.floor"],
         "import Mathlib.Algebra.Order.Floor.Defs"),                  # 77
        # Factorizacion en primos: aqui viven primeFactorsList y sus lemas
        (["primeFactorsList", "factors", "factorization"],
         "import Mathlib.Data.Nat.Factors"),
        # `ℂ` SOLO TAMBIEN. La notacion vive en `Mathlib.Data.Complex.Basic`
        # junto con sus instancias, y sin ella `ℂ` es un nombre de UNA letra:
        # `relaxedAutoImplicit false` lo sigue dejando volverse variable, y
        # `(A : Matrix (Fin n) (Fin n) ℂ)` acaba en «failed to synthesize
        # Star ℂ», que no nombra nada que reparar (teorema espectral,
        # 23-10-2026). Con «Complex» como unica clave, 137 de las 328 pruebas
        # de LeanWorkbookProofs que usan `ℂ` se quedaban sin su modulo.
        (["Complex", "ℂ", "re ", "im ", "Complex.abs"],
         "import Mathlib.Analysis.SpecialFunctions.Complex.Circle"),
        # La NORMA, por lo mismo: `‖x‖` es notacion, y sin su modulo Lean no
        # parsea el enunciado —«expected token», que no nombra nada—. La
        # notacion esta en `Normed.Group.Defs`, pero `Norm ℝ` no: con
        # `Normed.Field.Basic` compila `‖x‖ = |x|` (12,0 s frente a 11,0,
        # 23-10-2026).
        (["‖"], "import Mathlib.Analysis.Normed.Field.Basic"),
        # Teorema fundamental del algebra: aqui vive Complex.exists_root, y
        # tambien la instancia IsAlgClosed de C. Sin este import, al sustituir
        # `import Mathlib` por el header estrecho el lema quedaba inaccesible.
        (["exists_root", "IsRoot", "IsAlgClosed", "ℂ[X]", "raiz", "root"],
         "import Mathlib.Analysis.Complex.Polynomial.Basic"),
        # Grupos / anillos abstractos
        (["Group", "Subgroup", "QuotientGroup"],
         "import Mathlib.GroupTheory.QuotientGroup.Basic"),
        (["Polynomial", "polynomial"],
         "import Mathlib.RingTheory.Polynomial.Basic"),
        # `ℝ≥0` y `ℝ≥0∞` son NOTACION CON AMBITO: sin su modulo y su `open
        # scoped` Lean lee `(K : ℝ≥0)` como `K : ℝ ≥ 0` y contesta «failed to
        # synthesize LE Type», que no nombra nada que reparar (teorema del
        # punto fijo, 22-10-2026). Los `open` van en `_normalize_code`.
        (["ℝ≥0", "NNReal"], "import Mathlib.Data.NNReal.Defs"),
        (["ℝ≥0∞", "ENNReal"], "import Mathlib.Data.ENNReal.Basic"),
    ]

    # Nombres de lemas obsoletos → reemplazo actual en Mathlib 4
    _DEPRECATED_LEMMAS: list[tuple[str, str]] = [
        ("inner_self_eq_norm_sq_to_K",   "real_inner_self_eq_norm_sq"),
        ("inner_self_eq_norm_mul_norm",   "real_inner_self_eq_norm_sq"),
        ("sq_abs",                         "sq_abs"),          # sigue igual, forzar import
        ("norm_sq_eq_inner",               "real_inner_self_eq_norm_sq"),
        ("abs_sq",                         "sq_abs"),
        ("real_inner_comm",                "inner_comm"),
        ("inner_add_left",                 "inner_add_left"),
        ("inner_smul_left",                "inner_smul_left"),
        ("norm_add_sq_real",               "norm_add_sq_real"),
        ("norm_sub_sq_real",               "norm_sub_sq_real"),
        # Tácticas renombradas
        ("ring_nf;",                       "ring_nf\n  "),
        ("nlinarith [sq_nonneg",           "nlinarith [sq_nonneg"),
        # Factorizacion en primos: `Nat.factors` ya no existe en Mathlib
        # (verificado en Mathlib/Data/Nat/Factors.lean de este proyecto).
        # El orden importa: la sustitucion es textual y secuencial, asi que
        # los nombres largos van antes que los cortos.
        ("Nat.prime_of_mem_factors",       "Nat.prime_of_mem_primeFactorsList"),
        ("Nat.prod_factors",               "Nat.prod_primeFactorsList"),
        ("Nat.factors_unique",             "Nat.primeFactorsList_unique"),
        ("Nat.factors",                    "Nat.primeFactorsList"),
        # Notacion de proyeccion (`n.factors`). Va la ultima: para entonces
        # los nombres cualificados ya son `primeFactorsList` y no reaparecen.
        # Riesgo acotado: `.factorization` y `.primeFactorsList` no contienen
        # `.factors`, asi que no se corrompen.
        (".factors",                       ".primeFactorsList"),
    ]

    def _mathlib_src_root(self) -> Optional[Path]:
        """Raiz de las fuentes de Mathlib, o None si no esta disponible."""
        if not hasattr(self, "_ml_root_cache"):
            root = self.project_path / ".lake" / "packages" / "mathlib"
            self._ml_root_cache = root if (root / "Mathlib").is_dir() else None
        return self._ml_root_cache

    def _is_unknown_mathlib_import(self, line: str) -> bool:
        """True si la linea importa un modulo `Mathlib.*` que no existe.

        Se valida contra el arbol de fuentes: `Mathlib.Data.Nat.Factors`
        corresponde a `Mathlib/Data/Nat/Factors.lean`. Solo se juzgan los
        imports de Mathlib; `Init`, `Std`, `Batteries` y demas se respetan.
        Si Mathlib no esta instalado (despliegue en la nube) no se descarta
        nada, para no romper entornos donde no se puede comprobar.
        """
        s = line.strip()
        if not s.startswith("import Mathlib"):
            return False
        root = self._mathlib_src_root()
        if root is None:
            return False
        module = s[len("import "):].strip()
        if not module or module == "Mathlib":
            return False
        rel = Path(*module.split("."))
        return not (root / rel.with_suffix(".lean")).is_file()

    def _expand_split_module(self, line: str) -> list[str]:
        """
        Si `import Mathlib.A.B` no existe pero `Mathlib/A/B/` SI es un
        directorio, devuelve los imports de sus submodulos.

        Mathlib parte modulos grandes en directorios y elimina el fichero
        agregador. `Mathlib.Topology.Instances.Real` ya no es un .lean: ahora
        es un directorio con `Real/Lemmas.lean`. El LLM pide el nombre
        historico —que es el correcto conceptualmente— y antes se DESCARTABA
        en silencio, garantizando que la prueba fallara por falta del modulo
        que ella misma habia pedido bien.

        Returns:
            Lista de lineas `import ...` (vacia si no es un modulo partido).
        """
        s = line.strip()
        if not s.startswith("import Mathlib"):
            return []
        root = self._mathlib_src_root()
        if root is None:
            return []
        module = s[len("import "):].strip()
        if not module:
            return []
        d = root / Path(*module.split("."))
        if not d.is_dir():
            return []
        hijos = sorted(f.stem for f in d.glob("*.lean"))
        if not hijos:
            return []
        # Cota: un directorio muy grande convertiria una linea en veinte y
        # dispararia el tiempo de carga. Con 4 se cubren los casos reales
        # (Defs/Lemmas/Basic/Instances).
        return [f"import {module}.{h}" for h in hijos[:4]]

    # ── Reparacion de imports a partir del error de Lean ───────────────────
    #
    # Un LLM escribiendo Lean falla una y otra vez por lo mismo: usa un lema
    # que existe pero no importa su modulo. En vez de mantener a mano una
    # tabla de parches por area, se busca la declaracion en las fuentes de
    # Mathlib y se deduce el modulo. Medido: 2,2 s de escaneo frente a los
    # ~15 s que cuesta una ejecucion de Lean, asi que reintentar sale a cuenta.

    # Lean nombra un identificador ausente de varias formas segun el contexto
    # en que aparezca. Con solo "unknown identifier" se escapaban los casos en
    # que el nombre se usa como tipo o como funcion.
    _RE_UNKNOWN = [
        # Lean 4 encomilla los identificadores con ACENTO GRAVE:
        #     Unknown identifier `le_div_iff`
        # El patron solo aceptaba comillas simples, asi que no extraia nada de
        # los mensajes reales y repair_imports no se disparaba NUNCA. Medido
        # sobre LeanWorkbookProofs: 0 rescates en la muestra pese a que los
        # lemas existian y su modulo era localizable.
        re.compile(r"unknown (?:identifier|constant)\s+`([^`]+)`", re.I),
        re.compile(r"unknown (?:identifier|constant)\s+'([^']+)'", re.I),
        re.compile(r"unknown (?:identifier|constant)\s+([A-Za-z_][\w.']*)", re.I),
        re.compile(r"Function expected at\s*\n\s*([A-Za-z_][\w.']*)"),
        re.compile(r"unknown namespace\s+[`']?([A-Za-z_][\w.']*)[`']?", re.I),
        # LA FORMA LARGA, que faltaba. Para el MISMO fallo Lean escribe unas
        # veces «Unknown constant `X`» y otras «The identifier `X` is unknown,
        # y autoImplicit…». Eso ya estaba documentado en `_ERRORES_MECANICOS`
        # de core.py —donde se resolvio leyendo el tipo estructurado del JSON—
        # y aqui nadie lo aplico: `repair_imports` no reparaba NADA cuando Lean
        # elegia la forma larga, aunque el lema existiera y su modulo fuera
        # localizable.
        re.compile(r"the (?:identifier|constant)\s+`([^`]+)`\s+is unknown", re.I),
        re.compile(r"the (?:identifier|constant)\s+'([^']+)'\s+is unknown", re.I),
    ]
    #: Mathlib usa el sufijo de SUBINDICE (`div_le_div_iff₀`, `le_div_iff₀`)
    #: para las variantes sobre grupos con cero. La clase de caracteres no lo
    #: incluia, asi que la captura se cortaba en el subindice y
    #: `div_le_div_iff₀` se registraba como `div_le_div_iff`.
    #:
    #: Efecto: find_module_for_identifier daba por HALLADO un lema que no
    #: existe, repair_imports anadia el modulo correcto, y Lean seguia
    #: diciendo "Unknown identifier". Un falso positivo que hacia imposible
    #: distinguir "falta el import" de "el lema se renombro".
    _RE_DECL = re.compile(
        r"^\s*(?:@\[[^\]]*\]\s*)?"
        r"(?:private\s+|protected\s+|noncomputable\s+|nonrec\s+)*"
        r"(?:theorem|lemma|def|abbrev|structure|class|instance|opaque)\s+"
        r"([A-Za-z_][A-Za-z0-9_'!?.\u2080-\u2089]*)"
    )

    #: Sufijos con los que Mathlib renombra un lema al generalizarlo. Si el
    #: identificador no aparece pero si `ident + sufijo`, no falta un import:
    #: el lema se renombro, y lo que hay que hacer es sustituirlo.
    _SUFIJOS_RENOMBRE = ("\u2080", "'", "_of_pos", "\u2081")
    _RE_NS = re.compile(r"^namespace\s+([A-Za-z_][A-Za-z0-9_'.]*)")
    #: Lo demas que un `end` cierra. Contar solo los `namespace` hacia que el
    #: `end BasisDivisor` de una seccion sacara de la pila al namespace que la
    #: contenia: en `Mathlib/LinearAlgebra/Lagrange.lean`, `def interpolate`
    #: quedaba registrado sin namespace, `Lagrange.interpolate` no casaba con
    #: su modulo por el desempate de namespace, y se importaba tambien el
    #: `interpolate` homonimo de `Topology.MetricSpace.Holder` (18-10-2026).
    #: Mathlib abre cada fichero con `@[expose] public section` sin cerrarla.
    _RE_BLOQUE = re.compile(
        r"^(?:@\[[^\]]*\]\s*)?(?:public\s+|noncomputable\s+)*section\b|^mutual\s*$")
    _RE_END = re.compile(r"^end(?:\s+[A-Za-z_][\w'.]*)?\s*$")

    def _mathlib_lean_files(self) -> list[Path]:
        """Lista cacheada de fuentes .lean de Mathlib."""
        if getattr(self, "_ml_files_cache", None) is None:
            root = self._mathlib_src_root()
            self._ml_files_cache = (
                sorted((root / "Mathlib").rglob("*.lean")) if root else []
            )
        return self._ml_files_cache

    def find_modules_for_identifiers(
        self, cualificados: list[str]
    ) -> dict[str, str]:
        """Localiza varios identificadores en UNA sola pasada por las fuentes.

        Escanear Mathlib cuesta ~2 s; hacerlo una vez por identificador seria
        lineal en el numero de errores. Se resuelven todos a la vez.

        Se prefiere el candidato cuyo `namespace` coincide con el prefijo del
        identificador (`Complex.exists_root` -> namespace `Complex`); si
        ninguno coincide, se devuelve el primero hallado.
        """
        ficheros = self._mathlib_lean_files()
        if not ficheros or not cualificados:
            return {}

        # base -> lista de identificadores cualificados que la piden.
        # Se buscan tambien las variantes renombradas (`ident₀`): si el lema
        # original ya no existe, es lo que hay que proponer en su lugar.
        por_base: dict[str, list[str]] = {}
        variante_de: dict[str, str] = {}
        for q in cualificados:
            base = q.split(".")[-1]
            por_base.setdefault(base, []).append(q)
            for suf in self._SUFIJOS_RENOMBRE:
                por_base.setdefault(base + suf, [])
                variante_de[base + suf] = base

        # base -> [(namespace, modulo)]
        hallados: dict[str, list[tuple[str, str]]] = {b: [] for b in por_base}
        raiz = self._mathlib_src_root()

        for f in ficheros:
            try:
                texto = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            bases_aqui = [b for b in por_base if b in texto]
            if not bases_aqui:
                continue                          # descarte rapido
            # (nombre, es_namespace): las secciones entran para que su `end`
            # cierre la seccion y no el namespace de fuera
            pila: list[tuple[str, bool]] = []
            for linea in texto.splitlines():
                m_ns = self._RE_NS.match(linea)
                if m_ns:
                    pila.append((m_ns.group(1), True))
                    continue
                if self._RE_BLOQUE.match(linea):
                    pila.append(("", False))
                    continue
                if self._RE_END.match(linea):
                    if pila:
                        pila.pop()
                    continue
                m = self._RE_DECL.match(linea)
                if m and m.group(1) in bases_aqui:
                    modulo = ".".join(
                        f.with_suffix("").relative_to(raiz).parts
                    )
                    ns = ".".join(n for n, es_ns in pila if es_ns)
                    hallados[m.group(1)].append((ns, modulo))

        resultado: dict[str, str] = {}
        for base, quals in por_base.items():
            candidatos = hallados.get(base) or []
            if not candidatos:
                continue
            for q in quals:
                *prefijo, _ = q.split(".")
                ns_buscado = ".".join(prefijo)
                elegido = None
                if ns_buscado:
                    elegido = next(
                        (mod for ns, mod in candidatos if ns == ns_buscado), None
                    )
                if elegido:
                    resultado[q] = elegido
                    continue

                # Sin namespace que desempate hay HOMONIMOS: `le_div_iff` esta
                # declarado tanto en Algebra.Algebra.Operations (submodulos)
                # como en Algebra.Order.GroupWithZero.Unbundled.Basic (cuerpos
                # ordenados). Quedarse con el primero del recorrido elegia el
                # equivocado y la reparacion fallaba pese a haber encontrado el
                # lema: medido sobre LeanWorkbookProofs, 0 rescates.
                #
                # Se ordenan por afinidad con el codigo que fallo —un modulo
                # cuyo camino comparte terminos con el enunciado es mas
                # probable que el homonimo de otra rama— y se devuelven varios
                # separados por coma; el llamante los importa todos.
                mods = []
                for _ns, mod in candidatos:
                    if mod not in mods:
                        mods.append(mod)
                pistas = getattr(self, "_pistas_reparacion", set())
                if pistas:
                    mods.sort(
                        key=lambda m: -sum(
                            1 for t in pistas if t in m
                        )
                    )
                resultado[q] = ",".join(mods[:3])

        # Renombres detectados: el identificador pedido no aparece en ninguna
        # parte pero si una variante suya. Se anota para que repair_imports
        # pueda SUSTITUIR en vez de limitarse a importar un modulo que no va a
        # resolver nada.
        self._renombres_detectados = {}
        for var, base in variante_de.items():
            if hallados.get(var) and not hallados.get(base):
                self._renombres_detectados[base] = var

        # NAMESPACES. Un identificador puede existir y aun asi no resolverse,
        # porque vive dentro de un `namespace`. Mathlib mueve declaraciones de
        # namespace con frecuencia: `Basis` paso a `Module.Basis` y dejo de
        # resolverse a secas, aunque el import fuera el correcto y el modulo se
        # encontrara sin problema.
        #
        # Ese caso no lo arregla añadir imports —el import ya estaba— sino
        # abrir el namespace o cualificar el nombre. Sin esto, repair_imports
        # añadia modulos una y otra vez sobre un error que no era de modulos.
        self._namespaces_detectados = {}
        for q in cualificados:
            if "." in q:
                continue                      # ya viene cualificado
            candidatos = hallados.get(q) or []
            espacios = [ns for ns, _ in candidatos if ns]
            if espacios and not any(ns == "" for ns, _ in candidatos):
                # se prefiere el namespace mas corto: el mas general
                self._namespaces_detectados[q] = min(espacios, key=len)
        return resultado

    def find_module_for_identifier(self, qualified: str) -> Optional[str]:
        """Modulo de Mathlib que declara `qualified`, o None."""
        return self.find_modules_for_identifiers([qualified]).get(qualified)

    #: «Invalid field `IsSymm`: The environment does not contain …»
    _RE_CAMPO = re.compile(r"invalid field\s+[`']?([A-Za-z_][\w']*)[`']?", re.I)

    def _modulos_de_campos(self, code: str, errores: list[str]) -> list[str]:
        """Los modulos que definen los campos de notacion de punto que Lean
        no encontro.

        UN CAMPO CUYO MODULO FALTA NO DA «UNKNOWN IDENTIFIER». Da

            Invalid field `IsSymm`: The environment does not contain
            `Function.IsSymm` … from an expression A of type
            `Fin n → Fin n → ℝ`

        aunque el codigo declare `A : Matrix (Fin n) (Fin n) ℝ`: sin
        `Mathlib.LinearAlgebra.Matrix.Symmetric`, Lean no encuentra
        `Matrix.IsSymm`, despliega `Matrix` a funciones y busca en `Function`
        (comprobado el 15-10-2026, consulta «teorema espectral»). Ningun
        patron de `_RE_UNKNOWN` lo veia, asi que el import no se añadia nunca
        y la reparacion iba al modelo, que no puede adivinarlo.

        El campo se resuelve primero por el tipo con que el codigo DECLARA el
        termino, y si no, por el sinonimo del tipo desplegado
        (`nombres.ordenar_por_tipo`). Sin candidato claro no se importa nada.
        """
        try:
            from nucleo.lean import nombres as _nom
        except Exception:                                   # noqa: BLE001
            return []
        out: list[str] = []
        for err in errores or []:
            mc = self._RE_CAMPO.search(err or "")
            if not mc:
                continue
            campo = mc.group(1)
            me = re.search(r"from an expression\s+(.+?)\s+of type", err,
                           re.I | re.S)
            termino = " ".join(me.group(1).split()) if me else ""
            mt = re.search(r"of type\s+(.+?)\s*$", err, re.I | re.M)
            tipo = (mt.group(1).strip().rstrip(".").strip("`").strip()
                    if mt else "")
            cand = ""
            todos = _nom.con_nombre_corto(campo)
            # 1. el tipo con que el codigo DECLARA el termino, en un binder
            #    —`(A : Matrix …)`, `(hA : A.IsHermitian)`— o en un `have`.
            #    Manda su cabeza: `A.IsHermitian` pide `….IsHermitian.campo`.
            #    El `have` faltaba: `have hH : A.IsHermitian` y luego
            #    `hH.eigenvectorUnitary` daba «Invalid field … from hH of type
            #    `Aᴴ = A`» —Lean despliega la definicion y busca en `Eq`— y no
            #    se importaba nada (teorema espectral, 18-10-2026).
            if termino and re.fullmatch(r"[\w'₀-₉]+", termino):
                md = (re.search(r"[({⦃]\s*(?:[\w'₀-₉]+\s+)*" + re.escape(termino)
                                + r"(?:\s+[\w'₀-₉]+)*\s*:\s*([\w.']+)", code)
                      or re.search(r"\b(?:have|haveI|let|obtain)\s+"
                                   + re.escape(termino) + r"\s*:\s*([\w.']+)", code))
                cabeza = ([p for p in md.group(1).split(".") if p[:1].isupper()]
                          if md else [])
                if cabeza:
                    encajan = [x for x in todos
                               if x == cabeza[-1] + "." + campo
                               or x.endswith("." + cabeza[-1] + "." + campo)]
                    if len(encajan) == 1:
                        cand = encajan[0]
            # 2. si no, el sinonimo del tipo desplegado: `m → n → α` es Matrix
            if not cand:
                orden, motivo, _ = _nom.ordenar_por_tipo(todos, tipo)
                if motivo and orden:
                    cand = orden[0]
            # 3. y si el indice solo conoce UN campo con ese nombre, es ese:
            #    no hay nada que desempatar.
            if not cand and len(todos) == 1:
                cand = todos[0]
            mod = _nom.modulo_de(cand) if cand else ""
            if mod and mod not in out:
                out.append(mod)
                logger.info("Lean: el campo '%s' es %s, de %s", campo, cand, mod)
        return out

    def repair_imports(self, code: str, errores: list[str]) -> Optional[str]:
        """Añade los imports que faltan segun los errores de Lean.

        Devuelve el codigo con los imports nuevos, o None si no hay nada que
        reparar (ni identificadores desconocidos, ni modulo localizable).
        """
        desconocidos: list[str] = []
        for err in errores:
            for patron in self._RE_UNKNOWN:
                for m in patron.finditer(err or ""):
                    ident = m.group(1).strip(" '\"")
                    # Los nombres muy cortos son casi siempre variables de los
                    # propios mensajes de Lean ("where C is a constant"), y
                    # arrastran imports irrelevantes que solo cuestan tiempo
                    # de compilacion.
                    #
                    # Pero SOLO LOS SUELTOS. Se miraba el ultimo componente, y
                    # `Real.pi` o `Matrix.mem_unitaryGroup_iff.mp` —un lema con
                    # su proyeccion— acaban en dos letras: se tiraban sin
                    # buscarlos (teorema espectral, 18-10-2026).
                    if "." not in ident and len(ident) < 3:
                        continue
                    if ident and ident not in desconocidos:
                        desconocidos.append(ident)
        campos = self._modulos_de_campos(code, errores)
        if not desconocidos and not campos:
            return None

        ya = {l.strip() for l in code.splitlines() if l.strip().startswith("import")}
        nuevos: list[str] = []
        for mod in campos:
            linea = f"import {mod}"
            if linea not in ya and linea not in nuevos:
                nuevos.append(linea)
                logger.info(f"Lean: reparando un campo con '{linea}'")
        # cota: no perseguir 40 errores en cascada, y una sola pasada por las
        # fuentes para todos los candidatos
        # Pistas de afinidad para desempatar homonimos: los terminos que
        # aparecen en el codigo que fallo (Real, Nat, Order, Field...).
        import re as _re_p
        self._pistas_reparacion = {
            t for t in _re_p.findall(r"[A-Z][a-zA-Z]{2,}", code)
        } | {"Order", "Basic"}

        # LO QUE YA VIENE CUALIFICADO Y CONSTA TAL CUAL se resuelve en el
        # indice, que sale del entorno de Lean: `Lagrange.interpolate` es de
        # `Mathlib.LinearAlgebra.Lagrange`, sin conjetura. El barrido de las
        # fuentes queda para lo que el indice no zanja —nombres cortos con
        # homonimos, renombres— y deja de colar el homonimo de otra rama.
        #
        # Lo detectado se vacia en cada llamada: si no habia nada que barrer,
        # quedaban los renombres y namespaces de la consulta ANTERIOR.
        self._renombres_detectados, self._namespaces_detectados = {}, {}
        exactos: dict[str, str] = {}
        #
        # Y SI EL NOMBRE ENTERO NO CONSTA, SU PREFIJO. Lean da «Unknown
        # constant `Matrix.mem_unitaryGroup_iff.mp`» cuando no conoce el lema:
        # `.mp` no es una declaracion sino la proyeccion del `Iff`, y buscar el
        # nombre entero no encontraba nada (teorema espectral, 18-10-2026). Se
        # quita UN componente, y solo si es de proyeccion —minuscula o cifra:
        # `.mp`, `.mpr`, `.1`, `.symm`—.
        try:
            from nucleo.lean import nombres as _nom_idx
            for ident in desconocidos[:8]:
                if "." not in ident:
                    continue
                base, _, ultimo = ident.rpartition(".")
                for nombre in (ident, base if "." in base and
                               (ultimo[:1].islower() or ultimo.isdigit()) else ""):
                    if nombre and _nom_idx.nombre_completo(nombre) == nombre:
                        mod = _nom_idx.modulo_de(nombre)
                        if mod:
                            exactos[ident] = mod
                        break
        except Exception:                                       # noqa: BLE001
            logger.debug("indice de nombres no disponible en la reparacion",
                         exc_info=True)
        pendientes = [d for d in desconocidos[:8] if d not in exactos]
        modulos = (self.find_modules_for_identifiers(pendientes)
                   if pendientes else {})
        modulos.update(exactos)
        _ns = getattr(self, "_namespaces_detectados", {}) or {}
        for ident in desconocidos[:8]:
            if ident in _ns:
                # El identificador EXISTE y el modulo esta importado: lo unico
                # que falta es abrir su namespace. Añadir modulos aqui mete
                # ruido —para `Basis` metia QuaternionBasis y una libreria de
                # asintotica— sin resolver nada.
                logger.debug(f"Lean: '{ident}' es cuestion de namespace, no de import")
                continue
            modulo = modulos.get(ident)

            # UN NAMESPACE NO ES UNA DECLARACION, y tratarlo como tal trae el
            # modulo equivocado.
            #
            # `unknown namespace intervalIntegral`: buscar `intervalIntegral`
            # entre las declaraciones encuentra
            # `...IntervalIntegral.Basic` —es donde se ABRE el namespace— y se
            # importaba ese. Pero el lema que el codigo usaba,
            # `intervalIntegral.integral_eq_sub_of_hasDerivAt`, vive en
            # `...IntervalIntegral.FundThmCalculus`. Import correcto de un
            # modulo inutil: Lean volvia a fallar y parecia que la reparacion
            # no servia.
            #
            # EL CODIGO DICE QUE LEMA DEL NAMESPACE SE ESTA USANDO, asi que se
            # resuelve ESE y se importa SU modulo. Y si el codigo no nombra
            # ninguno, se cae a los modulos mas poblados del namespace, que es
            # mejor que nada pero se marca como lo que es: una conjetura.
            #
            # Un nombre que el indice ya resolvio tal cual es una declaracion,
            # no un namespace: no pasa por aqui.
            try:
                from nucleo.lean import nombres as _nom
                usados = sorted({
                    m.group(0) for m in re.finditer(
                        re.escape(ident) + r"\.[A-Za-z_][\w.']*", code)})
                mods_ns = ([] if ident in exactos else
                           [x for x in (_nom.modulo_de(u) for u in usados) if x])
                if not mods_ns and ident not in exactos:
                    mods_ns = _nom.modulos_del_namespace(ident)
                    if mods_ns:
                        logger.info("Lean: '%s' es un namespace y el codigo no "
                                    "nombra ningun lema suyo; se importan los "
                                    "modulos mas poblados", ident)
                if mods_ns:
                    # los del lema PRIMERO: son los que resuelven de verdad
                    modulo = ",".join(dict.fromkeys(mods_ns + (
                        [modulo] if modulo else [])))
                    logger.info("Lean: namespace '%s' -> %s", ident, modulo)
            except Exception:                                   # noqa: BLE001
                logger.debug("no se pudo resolver el namespace '%s'", ident,
                             exc_info=True)

            if not modulo:
                logger.debug(f"Lean: sin modulo para '{ident}'")
                continue
            # find_modules_for_identifiers puede devolver VARIOS candidatos
            # separados por coma cuando el identificador tiene homonimos en
            # ramas distintas de Mathlib. Se importan todos: acertar importa
            # mas que ahorrar un modulo, y quedarse con el primero elegia el
            # equivocado (0 rescates medidos sobre LeanWorkbookProofs).
            for mod in str(modulo).split(","):
                mod = mod.strip()
                if not mod:
                    continue
                linea = f"import {mod}"
                if linea not in ya and linea not in nuevos:
                    nuevos.append(linea)
                    logger.info(f"Lean: reparando '{ident}' con '{linea}'")

        # Sustituir los lemas renombrados. Importar su modulo no sirve de nada
        # si el nombre pedido ya no existe: hay que cambiarlo.
        renombres = getattr(self, "_renombres_detectados", {}) or {}
        code_out = code
        aplicados = []
        for viejo_id, nuevo_id in renombres.items():
            patron = re.compile(rf"(?<![A-Za-z0-9_.]){re.escape(viejo_id)}(?![A-Za-z0-9_'\u2080-\u2089])")
            if patron.search(code_out):
                code_out = patron.sub(nuevo_id, code_out)
                aplicados.append(f"{viejo_id} -> {nuevo_id}")
        if aplicados:
            logger.info("Lean: lemas renombrados: %s", ", ".join(aplicados))
            code = code_out

        # Abrir los namespaces que faltan.
        #
        # Es distinto de añadir un import: el modulo puede estar importado y el
        # identificador seguir sin resolverse porque vive dentro de un
        # `namespace`. Le paso a Mathlib con `Basis`, que se movio a
        # `Module.Basis`: el import era correcto y aun asi Lean respondia
        # "unknown identifier Basis", con lo que repair_imports añadia modulos
        # irrelevantes —QuaternionBasis, Perm.Centralizer— sobre un error que
        # no era de modulos.
        espacios = getattr(self, "_namespaces_detectados", {}) or {}
        abiertos = {ns for ns in espacios.values()
                    if ns and ("open " + ns) not in code_out}
        if abiertos:
            logger.info("Lean: abriendo namespaces %s", ", ".join(sorted(abiertos)))
            partes = code_out.splitlines()
            corte = 0
            for k, linea in enumerate(partes):
                if linea.strip().startswith("import"):
                    corte = k + 1
            nl = chr(10)
            code_out = nl.join(partes[:corte]
                               + ["open " + ns for ns in sorted(abiertos)]
                               + partes[corte:])
            code = code_out
            aplicados.append("open " + ", ".join(sorted(abiertos)))

        if not nuevos:
            return code if aplicados else None

        lineas = code.splitlines()
        insert_at = 0
        for i, l in enumerate(lineas):
            s = l.strip()
            if s.startswith("import") or s == "":
                insert_at = i + 1
            else:
                break
        return "\n".join(lineas[:insert_at] + nuevos + lineas[insert_at:])

    #: Modulos que el GRAFO sugiere para la consulta en curso.
    #:
    #: `_normalize_code` descarta `import Mathlib` —~24 s frente a ~11 s de la
    #: estrecha, data/coste_de_mathlib.json— y lo sustituye por una cabecera estrecha
    #: mas imports elegidos POR PALABRAS CLAVE del enunciado. Ese es el punto
    #: donde se decide QUE VE LEAN, y hasta ahora lo decidia un diccionario de
    #: terminos en vez de la estructura de conceptos que el sistema ya tiene.
    #:
    #: Aqui entran los modulos derivados de las skills activadas, sacados del
    #: fuente de Mathlib —donde se declara cada nombre— y no de una tabla
    #: escrita a mano. Se ponen antes de verificar y se limpian despues, para
    #: que una consulta no herede los de la anterior.
    _imports_del_grafo: list = []

    def sugerir_imports(self, modulos) -> None:
        """Fija los modulos que el grafo propone para esta consulta."""
        self._imports_del_grafo = [m for m in (modulos or []) if m]

    def _normalize_code(self, code: str) -> str:
        """
        Normaliza el código Lean antes de verificarlo:
        1. Sustituye `import Mathlib` completo por imports estrechos.
        2. Añade el header mínimo seguro (ring, linarith, etc.).
        3. Detecta el tema del código y añade imports específicos.
        4. Reemplaza nombres de lemas obsoletos por los actuales.
        """
        lines = code.lstrip().splitlines()

        # `import Mathlib` a secas carga los ~1.58 GB de .olean. Aqui decia
        # «742 s medidos, SIEMPRE expira»: esa cifra no tiene procedencia y la
        # medicion de 2026-09-21 (data/coste_de_mathlib.json) da ~24 s, muy
        # por DEBAJO del timeout de 360 s. La razon que queda es de coste, no
        # de viabilidad: el header estrecho compila en ~11 s, la mitad. Si la
        # ancha acierta MAS no lo mide ese fichero; eso es otro banco.
        # Se descarta esa linea y se deja que el header estrecho la sustituya. Si la prueba necesitaba un modulo fuera del header, Lean
        # dara "unknown identifier" en segundos — un error diagnosticable por
        # la cascada de solvers es mejor que un timeout seguro sin resultado.
        if any(l.strip() == "import Mathlib" for l in lines):
            lines = [l for l in lines if l.strip() != "import Mathlib"]
            code = "\n".join(lines)

        # LOS `import` VAN ANTES QUE NADA. El prompt pide que `-- READING:` sea
        # la primera linea del bloque, y el modelo pone a veces sus imports
        # detras. La cabecera se inserta delante del primer renglon que no es
        # un import, asi que sus `open` caian por encima de esos imports y Lean
        # rechazaba el fichero entero: «invalid 'import' command, it must be
        # used in the beginning of the file». 4 de las 66 formalizaciones
        # grabadas morian de esto (22-10-2026). Se suben sin tocar los que
        # esten dentro de un comentario de bloque.
        bloques = [(m.start(), m.end())
                   for m in re.finditer(r"/-[\s\S]*?-/", "\n".join(lines))]
        imports, resto, pos = [], [], 0
        for l in lines:
            en_bloque = any(a <= pos < b for a, b in bloques)
            (imports if l.strip().startswith("import ") and not en_bloque
             else resto).append(l)
            pos += len(l) + 1
        if self._SUBIR_LOS_IMPORT and imports and lines[:len(imports)] != imports:
            lines = imports + resto
            code = "\n".join(lines)

        # LOS MODULOS QUE PROPONE EL GRAFO, delante de todo.
        #
        # Van primero porque son los especificos de la consulta; la cabecera
        # generica de tacticas viene despues. Si el grafo no propuso nada, no
        # se toca nada — el comportamiento anterior queda intacto.
        if self._imports_del_grafo:
            ya = {l.strip() for l in lines}
            nuevos = ["import " + m for m in self._imports_del_grafo
                      if "import " + m not in ya]
            if nuevos:
                logger.info("Lean: el grafo aporta %d import(s): %s",
                            len(nuevos),
                            ", ".join(m.split(".")[-1] for m in
                                      self._imports_del_grafo[:4]))
                lines = nuevos + lines
                code = "\n".join(lines)

        # Descartar imports de Mathlib que no existen. El LLM los inventa con
        # frecuencia (p.ej. `Mathlib.GroupTheory.QuotientGroup`, cuando el
        # modulo real es `...QuotientGroup.Basic`) y un modulo inexistente
        # aborta la compilacion entera antes de mirar el teorema. Al quitarlo,
        # los imports tematicos de abajo suelen aportar el modulo correcto.
        dropped = [l for l in lines if self._is_unknown_mathlib_import(l)]
        if dropped:
            nuevas: list[str] = []
            for l in lines:
                if l not in dropped:
                    nuevas.append(l)
                    continue
                # Antes de tirarlo: puede ser un modulo PARTIDO en directorio,
                # en cuyo caso el nombre que pidio el LLM es correcto y solo
                # hay que expandirlo a sus submodulos.
                expandido = self._expand_split_module(l)
                if expandido:
                    logger.info(
                        f"Lean: '{l.strip()}' es un modulo partido -> "
                        f"{len(expandido)} submodulo(s): "
                        f"{', '.join(e.split('.')[-1] for e in expandido)}"
                    )
                    nuevas.extend(expandido)
                else:
                    logger.debug(f"Lean: descartado import inexistente '{l.strip()}'")
            lines = nuevas
            code = "\n".join(lines)

        code_lower = code.lower()

        existing = {l.strip() for l in lines if l.strip().startswith("import")}

        # Header base
        base_imports = [
            ln for ln in self._SAFE_HEADER.splitlines()
            if ln.startswith("import") and ln.strip() not in existing
        ]

        # Imports temáticos según contenido
        topic_imports = []
        for keywords, imp in self._TOPIC_IMPORTS:
            if any(kw in code for kw in keywords):
                if imp.strip() not in existing:
                    topic_imports.append(imp)

        # `open` condicionales. `open Real` va siempre (historico); `open List`
        # solo si el codigo usa permutaciones: la notacion `l ~ l'` es *scoped*
        # al espacio List, asi que sin abrirlo Lean falla con "type expected".
        # No se abre siempre para no introducir ambigüedades de nombres
        # (length, prod, sum...) en pruebas que no lo necesitan.
        extra_opens = ["open Real"]
        if " ~ " in code or "Perm" in code:
            extra_opens.append("open List")
        # la notacion con ambito de los reales no negativos (ver _TOPIC_IMPORTS)
        if "ℝ≥0∞" in code:
            extra_opens.append("open scoped ENNReal")
        if "ℝ≥0" in code.replace("ℝ≥0∞", ""):
            extra_opens.append("open scoped NNReal")

        # Los imports que inyecta el propio sistema pasan por el mismo filtro
        # que los del LLM. Sin esto, un modulo renombrado en _TOPIC_IMPORTS
        # (le paso a Matrix.Determinant) tumba la compilacion entera y el
        # fallo es mucho mas dificil de atribuir, porque no lo escribio nadie
        # a la vista.
        all_new = [
            ln for ln in (base_imports + topic_imports)
            if not self._is_unknown_mathlib_import(ln)
        ]

        ajustes = (["set_option relaxedAutoImplicit false"]
                   if self._AUTOIMPLICIT_SOLO_CORTOS else [])
        if all_new or ajustes:
            header = ("\n".join(all_new + extra_opens + ajustes) + "\n")
            # Los `import` solo son validos al principio del fichero: hay que
            # detenerse en la primera linea que NO sea vacia ni un import. Si
            # se avanzara tambien sobre los `open`, el header caeria detras de
            # ellos y Lean fallaria con "invalid 'import' command".
            insert_at = 0
            for i, line in enumerate(lines):
                s = line.strip()
                if s.startswith("import") or s == "":
                    insert_at = i + 1
                else:
                    break
            lines = lines[:insert_at] + header.splitlines() + lines[insert_at:]
            code = "\n".join(lines)

        # Reemplazar lemas obsoletos
        for old, new in self._DEPRECATED_LEMMAS:
            if old in code and old != new:
                code = code.replace(old, new)
                logger.debug(f"Lean: reemplazado '{old}' → '{new}'")

        # con Mathlib entero, la cabecera recortada se cambia por `import
        # Mathlib`; lo demás de la normalización (aperturas, opciones,
        # nombres obsoletos) sigue igual (ver `con_mathlib_entero`)
        if _MATHLIB_ENTERO.get():
            code = cabecera_entera(code)
        return code

    async def check_code(self, code: str, exigir_teorema: bool = True,
                         mathlib_entero: bool = False, fiel: bool = False,
                         hipotesis: bool = False) -> LeanResult:
        """
        Verificar codigo Lean arbitrario.

        Args:
            code: Codigo Lean a verificar
            exigir_teorema: sin un `theorem`/`lemma`/`example`, o con un
                `axiom` propio, ERROR sin llamar a Lean. Lo apagan quienes
                compilan definiciones y no pruebas: el código que pega el
                usuario y el hueco conceptual. Lo que se ejecutaría al
                compilarlo no llega a Lean en ningún caso (`filtro.py`)
            mathlib_entero: compilar con `import Mathlib` entero en vez de la
                cabecera recortada (ver `con_mathlib_entero`)
            fiel: compilar el código TAL CUAL, sin `_normalize_code` (20-11-2026).
                Para revisar la prueba de otra persona: la normalización cambia
                lemas reales por otros distintos (`abs_sq` → `sq_abs`), sube
                imports, añade `open Real` y mueve líneas. En el modo fiel solo
                se añaden, al final, la auditoría, la orden de constantes y la
                de rangos: las líneas de los mensajes son las de la persona.
            hipotesis: preguntar además qué hipótesis usa la prueba de cada
                teorema (19-12-2026, el revisor de pruebas). Va la última: si
                falla, ni la auditoría ni las constantes se pierden.

        Returns:
            LeanResult con el estado de verificacion
        """
        if mathlib_entero and not _MATHLIB_ENTERO.get():
            with con_mathlib_entero():
                return await self.check_code(code, exigir_teorema=exigir_teorema,
                                             fiel=fiel, hipotesis=hipotesis)
        import time
        start = time.perf_counter()

        # LO QUE SE EJECUTA NO LLEGA A LEAN (29-12-2026). Por aquí pasa todo lo del
        # chat: lo que escribe el modelo, lo que pega la persona y la prueba guardada.
        # En el modo fiel ya lo miró quien llama, y el texto lleva órdenes nuestras.
        malos: list = []
        if not fiel:
            code = self._normalize_code(code)
            malos = prohibido(code)

        # Sin teorema no hay nada que verificar, y con un axioma propio todo
        # se verifica: ninguno de los dos llega a Lean (ver AXIOMAS_DE_LEAN).
        cuerpo = _sin_comentarios(code)
        for falta, aviso in ((bool(malos), NO_SE_COMPILA % " y ".join(malos)),
                             (exigir_teorema and not _DECLARA.search(cuerpo), SIN_TEOREMA),
                             (exigir_teorema and bool(_AXIOMA_PROPIO.search(cuerpo)),
                              AXIOMA_PROPIO)):
            if falta:
                return LeanResult(status=LeanResultStatus.ERROR, output=aviso,
                                  messages=[{"severity": "error", "data": aviso,
                                             "pos": {"line": 1, "column": 0}}],
                                  codigo_verificado=code)
        # y de qué axiomas depende cada declaración, al final del fichero (ver
        # `_AUDITORIA`). Lean ve los `example` con nombre; el alumno, su código.
        compilado = code
        if exigir_teorema:
            k = [0]

            def _con_nombre(m):
                k[0] += 1
                return "%stheorem _nle_ejemplo_%d" % (m.group(1), k[0])
            compilado = _EJEMPLO.sub(_con_nombre, code)
        desde = compilado.count("\n") + 2
        # Detrás de la auditoría, la orden que dice qué constantes usó cada
        # declaración. Va DESPUÉS a propósito: si fallara, la marca final de
        # la auditoría ya ha llegado y el veredicto no depende de ella.
        texto = compilado + "\n" + _AUDITORIA + "\n" + _constantes_usadas.ORDEN
        # Solo si el código nombra alguna (el Verificador ya trae la orden puesta)
        instancias = (exigir_teorema and re.search(r"\binstance\b", code) is not None
                      and not code.endswith(_instancias_ajenas.ORDEN))
        if instancias:
            texto += _instancias_ajenas.ORDEN
        if fiel:
            texto += "\n" + _RANGOS
        if hipotesis:
            texto += "\n" + _hipotesis_usadas.ORDEN

        # Crear archivo temporal con el codigo, con saltos LF y escrito TAL CUAL
        # (`newline="\n"`): en modo texto, Windows añade un CR a cada salto, y un
        # `.lean` guardado con CRLF llegaba a Lean como CR CR LF (21-11-2026)
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".lean",
            delete=False,
            dir=self.project_path,
            encoding="utf-8",
            newline="\n",
        ) as f:
            f.write(con_saltos_lf(texto))
            temp_file = Path(f.name)

        try:
            t_lean = time.perf_counter()
            result = await self._run_lean_check(temp_file)
            # en la cuenta de la consulta en curso: el informe dice lo que se
            # gastó, no lo que el catálogo dice que cuesta (15-11-2026)
            try:
                from nucleo.llm.contador import apuntar_compilado
                if result.status != LeanResultStatus.NOT_AVAILABLE:
                    apuntar_compilado(time.perf_counter() - t_lean)
            except Exception:                                   # noqa: BLE001
                pass
            result = _auditar_axiomas(result, desde, exigir=exigir_teorema,
                                      instancias=instancias)
            if result.codigo_verificado:
                result.codigo_verificado = code
            result.elapsed_ms = (time.perf_counter() - start) * 1000
            return result
        finally:
            temp_file.unlink(missing_ok=True)

    async def check_theorem(
        self,
        name: str,
        statement: str,
        proof: str,
        imports: Optional[list[str]] = None,
    ) -> LeanResult:
        """
        Verificar un teorema con su prueba.

        Args:
            name: Nombre del teorema
            statement: Enunciado del teorema
            proof: Prueba del teorema
            imports: Lista de imports necesarios

        Returns:
            LeanResult con el estado de verificacion
        """
        # Construir codigo completo
        import_lines = ""
        if imports:
            import_lines = "\n".join(f"import {imp}" for imp in imports) + "\n\n"

        code = f"""{import_lines}theorem {name} : {statement} := by
  {proof}
"""
        return await self.check_code(code)

    @staticmethod
    def _kill_process_tree(pid: int) -> None:
        """Mata el árbol de procesos (padre + hijos) en Windows para evitar zombies de lean.exe."""
        import sys, subprocess as _sp
        if sys.platform == "win32":
            try:
                _sp.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    capture_output=True, timeout=10,
                )
            except Exception:
                pass

    def _run_lean_check_sync(self, file_path: Path) -> LeanResult:
        """Usa Popen para poder matar el árbol de procesos en timeout (Windows)."""
        import subprocess, sys
        try:
            proc = subprocess.Popen(
                [self.lean_path, "env", "lean", "-DmaxErrors=%d" % MAX_ERRORES,
                 str(file_path), "--json"],
                cwd=self.project_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
        except FileNotFoundError:
            logger.info(f"lake no encontrado ({self.lean_path!r})")
            return LeanResult(status=LeanResultStatus.NOT_AVAILABLE,
                              output="lake no está instalado en este entorno")
        except Exception as e:
            err = str(e)
            if any(s in err.lower() for s in ("no such file", "cannot find", "not found")):
                logger.info(f"lake/lean no disponible: {e}")
                return LeanResult(status=LeanResultStatus.NOT_AVAILABLE, output=err)
            logger.error(f"Error al iniciar Lean: {e}")
            return LeanResult(status=LeanResultStatus.ERROR,
                              messages=[{"severity": "error", "message": err}], output=err)

        try:
            stdout_b, stderr_b = proc.communicate(timeout=self.timeout_s)
            output = stdout_b.decode("utf-8", errors="replace")
            errors = stderr_b.decode("utf-8", errors="replace")
            # El codigo que Lean vio esta en el fichero que se le paso, que
            # es el YA NORMALIZADO. Leerlo de ahi es lo unico fiable: este
            # ayudante recibe la ruta, no el texto original.
            try:
                _visto = Path(file_path).read_text(encoding="utf-8")
            except Exception:                                  # noqa: BLE001
                _visto = ""
            return self._parse_lean_output(output, errors, proc.returncode,
                                           codigo_verificado=_visto)
        except subprocess.TimeoutExpired:
            logger.warning(f"Lean timeout after {self.timeout_s}s — matando proceso {proc.pid}")
            # Matar árbol completo (lake + lean hijos) para que communicate() no cuelgue
            self._kill_process_tree(proc.pid)
            try:
                proc.communicate(timeout=5)  # drena el buffer con tiempo límite
            except Exception:
                pass
            proc.kill()
            return LeanResult(status=LeanResultStatus.TIMEOUT,
                              output=f"Timeout after {self.timeout_s}s")
        except Exception as e:
            err = str(e)
            if any(s in err.lower() for s in ("no such file", "cannot find", "not found")):
                logger.info(f"lake/lean no disponible: {e}")
                return LeanResult(status=LeanResultStatus.NOT_AVAILABLE, output=err)
            logger.error(f"Error running Lean: {e}")
            return LeanResult(status=LeanResultStatus.ERROR,
                              messages=[{"severity": "error", "message": err}], output=err)

    async def _run_lean_check(self, file_path: Path) -> LeanResult:
        """
        Ejecutar verificacion de Lean en un archivo.
        Usa un thread executor para que subprocess.run no bloquee el event loop
        y evita el problema de ProactorEventLoop en Windows con create_subprocess_exec.
        """
        try:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, self._run_lean_check_sync, file_path)
        except Exception as e:
            # También cubrir PermissionError / OSError que ocultan la ausencia de lake
            if "No such file" in str(e) or "cannot find" in str(e).lower() or "not found" in str(e).lower():
                logger.info(f"lake/lean no disponible: {e}")
                return LeanResult(
                    status=LeanResultStatus.NOT_AVAILABLE,
                    output=str(e),
                )
            logger.error(f"Error running Lean: {e}")
            return LeanResult(
                status=LeanResultStatus.ERROR,
                messages=[{"severity": "error", "message": str(e)}],
                output=str(e)
            )

    def _parse_lean_output(
        self,
        stdout: str,
        stderr: str,
        return_code: int,
        codigo_verificado: str = "",
    ) -> LeanResult:
        """Parsear output de Lean."""
        messages = []
        goals = []

        # Parsear lineas JSON
        for line in stdout.strip().split("\n"):
            if not line:
                continue
            try:
                msg = json.loads(line)
                messages.append(msg)

                # Extraer goals si los hay
                if "goals" in msg:
                    for i, goal_str in enumerate(msg["goals"]):
                        goals.append(LeanGoal(
                            index=i,
                            hypothesis=[],  # TODO: parsear hipotesis
                            target=goal_str
                        ))
            except json.JSONDecodeError:
                # Linea no es JSON, ignorar
                pass

        # Determinar estado
        has_errors = any(m.get("severity") == "error" for m in messages)
        has_sorry = "sorry" in stdout.lower()

        if has_errors:
            status = LeanResultStatus.ERROR
        elif has_sorry:
            status = LeanResultStatus.SORRY
        elif goals:
            status = LeanResultStatus.INCOMPLETE
        elif return_code == 0:
            status = LeanResultStatus.SUCCESS
        else:
            status = LeanResultStatus.ERROR

        return LeanResult(
            status=status,
            goals=goals,
            messages=messages,
            output=stdout + stderr,
            codigo_verificado=codigo_verificado,
        )

    def check_code_sync(self, code: str) -> LeanResult:
        """Version sincrona de check_code."""
        return asyncio.run(self.check_code(code))

