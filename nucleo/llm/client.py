"""
Cliente LLM para el Nucleo Logico Evolutivo
============================================

Interfaz con Claude para procesamiento de lenguaje natural
y generacion de contenido matematico.

Componente L del sistema: Σ_t = (L, N_t, G_t, F)
"""

from __future__ import annotations

import contextvars
import copy
import os
import json
import time
import weakref
from dataclasses import dataclass, field
from typing import Optional, Any, AsyncIterator
from enum import Enum, auto
import logging

logger = logging.getLogger(__name__)

#: por encima, la llamada a Anthropic va por streaming: el SDK se niega a mandar
#: sin él una petición cuyo tope pueda pasar de 10 minutos (en la 0.79,
#: max_tokens > 21 333), y 16 000 es el valor que recomienda sin streaming
TOPE_SIN_STREAMING = 16000


def _parada_compatible(resp) -> Optional[str]:
    """El motivo de parada de Groq y DeepSeek (API de OpenAI), dicho como en
    Anthropic: «length» —el tope cortó la respuesta— es «max_tokens»."""
    try:
        motivo = resp.choices[0].finish_reason
    except (AttributeError, IndexError, TypeError):
        return None
    return "max_tokens" if motivo == "length" else motivo


def _parada_de_gemini(resp) -> Optional[str]:
    """El de Gemini es un enumerado (`FinishReason.MAX_TOKENS`): el mismo nombre."""
    try:
        motivo = resp.candidates[0].finish_reason
    except (AttributeError, IndexError, TypeError):
        return None
    if motivo is None:
        return None
    nombre = str(getattr(motivo, "name", motivo)).rpartition(".")[2]
    return "max_tokens" if nombre == "MAX_TOKENS" else nombre.lower()


#: Esperas, en segundos, cuando no hay conexión con el proveedor. En las 98
#: revisiones grabadas, 36 no se pudieron hacer, y 27 de ellas por un corte de
#: red (27-12-2026): una revisión larga se perdía entera por unos segundos sin
#: wifi. El SDK ya reintenta dos veces en menos de diez segundos; esto cubre los
#: cortes de unos minutos. Solo se repite si la conexión no llegó a abrirse: esa
#: petición no la vio nadie y no se cobra.
#:
#: En el chat, dos esperas cortas: quien pregunta está delante. Lo largo —revisar
#: una prueba, recorrer un documento— pide `ESPERAS_LARGAS`.
ESPERAS_SIN_RED = (5, 20)
ESPERAS_LARGAS = (5, 20, 60, 120, 300)


def _es_corte_de_red(e: BaseException) -> bool:
    """¿No se llegó a CONECTAR? El SDK llama `APIConnectionError` también a un corte a
    mitad de respuesta, y esa llamada pudo cobrarse: repetirla sería pagar dos veces.
    Lo que los separa es la causa: `ConnectError` es que no se abrió la conexión."""
    x, vistos = e, 0
    while x is not None and vistos < 6:
        if {c.__name__ for c in type(x).__mro__} & {"ConnectError", "ConnectTimeout"}:
            return True
        x, vistos = x.__cause__ or x.__context__, vistos + 1
    return False


def _con_paciencia(llamada, esperas=ESPERAS_SIN_RED):
    """`llamada()`, y si no hay conexión, otra vez tras esperar."""
    for s in esperas:
        try:
            return llamada()
        except Exception as e:                                  # noqa: BLE001
            if not _es_corte_de_red(e):
                raise
            logger.warning("sin conexión con el proveedor (%s); se reintenta en %d s",
                           type(e).__name__, s)
            time.sleep(s)
    return llamada()


@dataclass
class _Estado:
    """Con qué se llama al modelo: la configuración, el cliente del SDK ya
    abierto y la conversación. Es de una SESIÓN, no del proceso."""
    config: Any = None
    client: Any = None
    conversation: list = field(default_factory=list)
    esperas: tuple = ESPERAS_SIN_RED


#: {id del LLMClient: (referencia débil, _Estado)} de la sesión que corre
_DE_ESTA_SESION: contextvars.ContextVar = contextvars.ContextVar(
    "llm_de_esta_sesion", default=None)


class LLMProvider(Enum):
    """Proveedor de LLM soportado."""
    ANTHROPIC = "anthropic"
    GOOGLE    = "google"
    GROQ      = "groq"
    DEEPSEEK  = "deepseek"
    DEMO      = "demo"


class LLMRole(Enum):
    """Roles en la conversacion."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


@dataclass
class LLMMessage:
    """Mensaje en la conversacion."""
    role: LLMRole
    content: str

    def to_dict(self) -> dict:
        return {"role": self.role.value, "content": self.content}


@dataclass
class LLMResponse:
    """Respuesta del LLM."""
    content: str
    model: str
    usage: dict[str, int] = field(default_factory=dict)
    stop_reason: Optional[str] = None

    @property
    def input_tokens(self) -> int:
        return self.usage.get("input_tokens", 0)

    @property
    def output_tokens(self) -> int:
        return self.usage.get("output_tokens", 0)


@dataclass
class LLMConfig:
    """Configuracion del cliente LLM."""
    model: str = "claude-opus-5"
    max_tokens: int = 4096
    temperature: float = 0.7

    # ESFUERZO. Controla la profundidad del pensamiento y, con ella, el gasto.
    #
    # Los modelos actuales traen pensamiento adaptativo ACTIVO por defecto y
    # esfuerzo `high`, y los tokens de pensamiento se facturan como SALIDA
    # —$25/MTok en Opus 5—. Sin fijar esto, cada formalizacion y cada
    # traduccion piensan al maximo.
    #
    # Para esta carga `low` es lo sensato: formalizar un enunciado en Lean y
    # explicar codigo ya verificado no son tareas de razonamiento profundo. El
    # trabajo duro lo hace Lean, que es gratis. Subelo a `medium` o `high` solo
    # si midiendo se ve que la calidad lo pide.
    effort: str = "low"
    api_key: Optional[str] = None
    provider: LLMProvider = LLMProvider.ANTHROPIC

    def __post_init__(self):
        if self.api_key is None:
            if self.provider == LLMProvider.DEEPSEEK:
                self.api_key = os.environ.get("DEEPSEEK_API_KEY")
            else:
                self.api_key = os.environ.get("ANTHROPIC_API_KEY")


class LLMClient:
    """
    Cliente para interaccion con Claude.

    Proporciona:
    - Generacion de texto
    - Streaming de respuestas
    - Contexto matematico especializado
    - Integracion con el grafo de skills

    Example:
        client = LLMClient()
        response = await client.generate(
            "Explica el teorema de Cantor",
            context={"pillar": "SET"}
        )
        print(response.content)
    """

    # System prompt general: respuestas educativas en lenguaje natural
    MATH_SYSTEM_PROMPT = """Eres un asistente experto en matemáticas, claro y didáctico.

Responde siempre en lenguaje natural accesible. Cuando expliques un concepto o resultado:
- Comienza con la intuición o idea central.
- Da una explicación paso a paso.
- Usa ejemplos concretos cuando ayuden.
- Señala conexiones con otros conceptos matemáticos relevantes.

INTEGRIDAD MATEMÁTICA — CRÍTICO:
- Si el usuario corrige algo, verifica primero si la corrección es matemáticamente correcta antes de aceptarla.
- Nunca abandones una afirmación correcta por presión social. Si tu respuesta era correcta, defiéndela.
- Al reformular una definición, comprueba que TODOS los tipos y firmas sean consistentes entre sí.
  Ejemplo CCC: si eval : B^A × A → B, el exponencial es B^A (codominio B como base), no C^A.
  curry : Hom(C × A, B) ≅ Hom(C, B^A); C es el parámetro, B^A es el tipo de las funciones.

No incluyas código Lean 4 ni tácticas de demostración formal a menos que el usuario
lo pida explícitamente. Responde en el mismo idioma que el usuario."""

    # EL PROMPT QUE ESCRIBE LEAN VA EN INGLES, Y NO ES UNA PREFERENCIA.
    #
    # Mathlib esta en ingles: los 217 419 nombres, los mensajes del elaborador,
    # la documentacion y todos los ejemplos con los que el modelo aprendio a
    # escribir Lean. Dictarle en castellano lo obliga a cruzar un idioma en
    # cada nombre que escribe.
    #
    # Y ANTES ESTE MISMO TEXTO SERVIA PARA DOS TRABAJOS OPUESTOS: escribir Lean
    # y explicarle el resultado al alumno. Por eso terminaba en «Responde en el
    # mismo idioma que el usuario», que en el paso de formalizacion es una
    # instruccion contraproducente. Ahora son dos prompts.
    LEAN_SYSTEM_PROMPT = """You are an expert in Lean 4 and Mathlib.

Your knowledge covers the four pillars: Set Theory (ZFC), Category Theory,
Formal Logic and Type Theory (CIC, Curry-Howard).

When you write Lean 4 code:
- Use exact Mathlib names. If you are not certain a name exists, do not invent
  one: prefer `sorry` over a name you have not seen.
- Namespaces matter. `Basis` is `Module.Basis`; write the qualified name or
  `open` the namespace explicitly.
- Watch universes. `Type _` inside a statement introduces a fresh universe
  variable, fixed when the STATEMENT is elaborated and independent of the
  ambient variables' universes — no proof term can bridge them afterwards.
  Reuse the ambient universe instead.
- Output Lean code only: no prose, no explanation.

Write everything in English — identifiers, comments and notes. This goes to
the Lean elaborator, which speaks English."""

    # Y el que le habla al ALUMNO, que es el paso opuesto: aqui manda el idioma
    # del usuario, porque la respuesta es para el y no para el elaborador.
    EXPLICACION_SYSTEM_PROMPT = """Eres un experto en Lean 4 y matemáticas formales
que explica resultados ya verificados.

Tu conocimiento cubre los cuatro pilares: Teoría de Conjuntos (ZFC), Teoría de
Categorías, Lógica Formal y Teoría de Tipos (CIC, Curry-Howard).

Cuando expliques código Lean 4:
- Traduce cada táctica a lenguaje matemático natural.
- Explica la estrategia de demostración de forma didáctica.
- Señala por qué cada paso es matemáticamente válido.
- NO afirmes que un nombre de Mathlib no existe si no lo has comprobado. Di
  qué dice el error de Lean, literalmente, y para ahí.

Responde en el mismo idioma que el usuario."""

    # EL MODELO, LA CLAVE Y LA CONVERSACIÓN SON DE CADA SESIÓN (27-12-2026).
    #
    # El `Nucleo` es uno para todas las pestañas y este cliente es uno para el
    # núcleo. `reconfigure` cambiaba SU configuración, así que abrir el chat con
    # Haiku mientras el Verificador revisaba un paper con Opus dejaba la
    # revisión terminando con Haiku y con la otra clave, y la conversación del
    # chat se mezclaba con la del documento. Comprobado con dos sesiones
    # simuladas el 27-12-2026.
    #
    # Ahora `reconfigure` crea un estado nuevo y lo deja en el contexto de quien
    # llama; los hilos lo heredan porque se lanzan con el contexto copiado
    # (`nucleo/hilo.py`). El objeto sigue siendo el mismo, así que quien guarda
    # una referencia —la cascada, el revisor, los consultores— no se entera.
    # Sin estado propio (un guion, la consola) se usa el último configurado.
    @property
    def _estado(self) -> _Estado:
        v = (_DE_ESTA_SESION.get() or {}).get(id(self))
        return v[1] if v is not None and v[0]() is self else self._ultimo

    @property
    def config(self):
        return self._estado.config

    @config.setter
    def config(self, valor) -> None:
        self._estado.config = valor

    @property
    def _client(self):
        return self._estado.client

    @_client.setter
    def _client(self, valor) -> None:
        self._estado.client = valor

    @property
    def _conversation(self) -> list:
        return self._estado.conversation

    @_conversation.setter
    def _conversation(self, valor) -> None:
        self._estado.conversation = valor

    @property
    def esperas_sin_red(self) -> tuple:
        """Cuánto espera esta sesión si se corta la red (ver `_con_paciencia`)."""
        return self._estado.esperas

    @esperas_sin_red.setter
    def esperas_sin_red(self, valor) -> None:
        self._estado.esperas = tuple(valor)

    def __init__(self, config: Optional[LLMConfig] = None):
        self._ultimo = _Estado()
        self.config = config or LLMConfig()
        # EL ESTADO SE CREA AQUI, NO AL FINAL DE `_normalizar_config`.
        #
        # Estaba en la ultima linea de ese metodo, DESPUES de un `return`
        # temprano que dispara cuando la config ya trae `provider` — que es
        # justo el caso de `nucleo.llm.client.LLMConfig`. Resultado: con una
        # clave valida y `Nucleo()` construido por el camino normal, el
        # cliente se quedaba SIN el atributo `_client`, y la primera llamada
        # moria con `AttributeError: 'LLMClient' object has no attribute
        # '_client'`. Ni una sola llamada al modelo era posible.
        #
        # No saltaba en la interfaz porque Streamlit llama a
        # `reconfigure_llm`, que reasigna `_client = None` y repara el objeto
        # de rebote. O sea que el fallo solo aparecia por el camino directo
        # —scripts, CLI, mediciones— que es justamente donde se comprueba si
        # el sistema funciona.
        #
        # Lo encontro la prueba de humo de un caso de
        # `scripts/campana_de_grabacion.py`, antes de gastar el presupuesto
        # entero en una tanda que habria fallado en las 69 ejecuciones.
        self._client = None
        self._conversation: list[LLMMessage] = []
        self._normalizar_config()

    def _normalizar_config(self) -> None:
        """HAY DOS CLASES `LLMConfig` CON EL MISMO NOMBRE Y DISTINTA FORMA.

            nucleo.config.LLMConfig      model, max_tokens, temperature,
                                         embedding_dim, api_key
            nucleo.llm.client.LLMConfig  ... + effort, PROVIDER

        El Nucleo se construye con la PRIMERA al arrancar (`core.py`), asi que
        los seis sitios que leen `self.config.provider` lanzaban
        `AttributeError` hasta que la interfaz llamaba a `reconfigure_llm` con
        la segunda.

        Y ese fallo se lo tragaba el `except` del indicador de la barra
        lateral, que se quedaba sin pintar NADA —ni «activo» ni «demo»—. Sin
        señal, la lectura natural es «la clave no ha conectado». Habia
        conectado: en el log habia llamadas con 200 OK y una prueba cerrada.

        Se arregla en UN sitio en vez de en los seis: si a la config le falta
        el campo, se le pone, deducido de si hay clave.
        """
        if getattr(self.config, "provider", None) is not None:
            return
        clave = getattr(self.config, "api_key", "") or ""
        if not clave:
            import os as _os
            clave = _os.environ.get("ANTHROPIC_API_KEY", "")
        deducido = LLMProvider.ANTHROPIC if clave else LLMProvider.DEMO
        try:
            self.config.provider = deducido
        except Exception:                                      # noqa: BLE001
            logger.warning("no se puede fijar `provider` en %s",
                           type(self.config).__name__)
            return
        logger.info(
            "config sin `provider` (%s): se deduce %s por la clave",
            type(self.config).__name__, deducido.value)
        self._client = None
        self._conversation: list[LLMMessage] = []

    _ENV_KEYS = {
        LLMProvider.ANTHROPIC: "ANTHROPIC_API_KEY",
        LLMProvider.GOOGLE:    "GOOGLE_API_KEY",
        LLMProvider.GROQ:      "GROQ_API_KEY",
        LLMProvider.DEEPSEEK:  "DEEPSEEK_API_KEY",
    }

    @property
    def is_demo(self) -> bool:
        """True si el cliente está en modo demo (sin API key real)."""
        import os
        if self.config.provider == LLMProvider.DEMO:
            return True
        if self.config.api_key:
            return False
        # Fallback: leer variable de entorno del proveedor activo
        env_var = self._ENV_KEYS.get(self.config.provider, "")
        return not bool(env_var and os.environ.get(env_var, ""))

    def reconfigure(
        self,
        provider: "LLMProvider",
        model: str,
        api_key: str,
        max_tokens: int = 1024,
    ) -> None:
        """Con qué modelo y con qué clave llama ESTA sesión (ver `_estado`)."""
        previo = self._estado
        mia = (_DE_ESTA_SESION.get() or {}).get(id(self)) is not None
        nuevo = _Estado(config=copy.copy(previo.config))
        # La conversación sigue si es la de esta sesión y no cambia el proveedor
        # (los formatos son incompatibles); la de otra pestaña no se hereda.
        if mia and provider == previo.config.provider:
            nuevo.conversation = previo.conversation
        _DE_ESTA_SESION.set({**(_DE_ESTA_SESION.get() or {}),
                             id(self): (weakref.ref(self), nuevo)})
        self._ultimo = nuevo
        self.config.provider  = provider
        self.config.model     = model
        # EL CAMPO MANDA (27-11-2026). Era `api_key or self.config.api_key`: con
        # el campo vacío se quedaba la clave anterior, así que vaciar el panel no
        # la borraba y, al pasar de Anthropic a Groq, DeepSeek o Gemini con el
        # campo vacío, la clave de Anthropic salía en la cabecera hacia el otro
        # proveedor. Vacío es vacío: la caída a la variable de entorno del
        # proveedor ACTIVO ya la hace `_effective_api_key`.
        self.config.api_key   = api_key or ""
        self.config.max_tokens = max_tokens

    def _effective_api_key(self) -> str:
        """Retorna la API key efectiva: config > variable de entorno."""
        import os
        if self.config.api_key:
            return self.config.api_key
        env_var = self._ENV_KEYS.get(self.config.provider, "")
        return os.environ.get(env_var, "") if env_var else ""

    def _get_client(self):
        """Obtener cliente según provider (lazy loading)."""
        if self._client is not None:
            return self._client

        provider = self.config.provider
        api_key  = self._effective_api_key()

        if provider == LLMProvider.DEMO or not api_key:
            self._client = DemoLLMClient()

        elif provider == LLMProvider.ANTHROPIC:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=api_key)
            except ImportError:
                logger.warning("anthropic not installed, using demo mode")
                self._client = DemoLLMClient()

        elif provider == LLMProvider.GOOGLE:
            try:
                from google import genai
                self._client = genai.Client(api_key=api_key)
            except ImportError:
                logger.warning("google-genai not installed, using demo mode")
                self._client = DemoLLMClient()

        elif provider == LLMProvider.GROQ:
            try:
                from groq import Groq
                self._client = Groq(api_key=api_key)
            except ImportError:
                logger.warning("groq not installed, using demo mode")
                self._client = DemoLLMClient()

        elif provider == LLMProvider.DEEPSEEK:
            try:
                from openai import OpenAI
                self._client = OpenAI(
                    api_key=api_key,
                    base_url="https://api.deepseek.com",
                )
            except ImportError:
                logger.warning("openai package not installed, using demo mode")
                self._client = DemoLLMClient()

        else:
            self._client = DemoLLMClient()

        return self._client

    def _historia(self, sin_historial: bool) -> list:
        """Lo que se manda: el último mensaje solo, o la conversación entera."""
        return self._conversation[-1:] if sin_historial else list(self._conversation)

    async def generate(
        self,
        prompt: str,
        system: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
        stream: bool = False,
        sin_historial: bool = False,
        max_tokens: Optional[int] = None,
    ) -> LLMResponse:
        """
        Generar respuesta del LLM.

        Args:
            prompt: Prompt del usuario
            system: System prompt (usa default si None)
            context: Contexto adicional (pilar, skill, goal, etc.)
            stream: Si usar streaming

        Returns:
            LLMResponse con el contenido generado
        """
        # UN TOPE PROPIO POR LLAMADA (20-11-2026). El revisor de pruebas pide
        # JSON largos y, con el pensamiento adaptativo, lo pensado cuenta contra
        # el tope: con los 8 192 del panel, la formalización del Teorema A de un
        # paper se cortó antes de cerrar el JSON. Sin argumento, el del panel.
        _tope = int(max_tokens or self.config.max_tokens)

        # Construir system prompt
        sys_prompt = system or self.MATH_SYSTEM_PROMPT

        if context:
            ctx_str = self._format_context(context)
            sys_prompt = f"{sys_prompt}\n\nContexto actual:\n{ctx_str}"

        # Agregar mensaje a la conversacion
        self._conversation.append(LLMMessage(LLMRole.USER, prompt))

        provider = self.config.provider
        client   = self._get_client()

        try:
            content = ""
            model_name = self.config.model
            in_tok = out_tok = 0
            # «max_tokens» dice que el tope cortó la respuesta: con el
            # pensamiento adaptativo, lo pensado cuenta contra él (27-10-2026)
            parada = None

            if provider == LLMProvider.ANTHROPIC:
                # LLAMADAS SIN ESTADO.
                #
                # `_conversation` se acumulaba y no la limpiaba nadie: cada
                # consulta arrastraba todas las anteriores, asi que los tokens
                # de ENTRADA crecian con la longitud de la sesion. Medido sobre
                # tres tandas del mismo dia: 7.401, 10.117 y 22.452 tokens de
                # entrada por llamada. El coste sube de forma cuadratica sobre
                # una sesion larga, y no compra nada — formalizar un enunciado,
                # revisarlo con el error de Lean y traducir el resultado son
                # tareas de un solo paso que no necesitan el chat anterior.
                #
                # Peor que el coste: el prompt de formalizacion de la consulta
                # N llevaba dentro el texto de las N-1 previas, que es
                # exactamente la clase de contaminacion que produce las
                # formalizaciones que hablan de otra cosa.
                if sin_historial:
                    messages = [self._conversation[-1].to_dict()]
                else:
                    messages = [m.to_dict() for m in self._conversation]
                # Sin `temperature`: los modelos actuales (Sonnet 5, Opus 5,
                # Opus 4.7/4.8) rechazan los parametros de muestreo con un 400.
                # El comportamiento se guia por el prompt, no por temperature.
                _kw = {}
                if getattr(self.config, "effort", None):
                    _kw["output_config"] = {"effort": self.config.effort}
                _pide = dict(model=model_name, max_tokens=_tope, system=sys_prompt,
                             messages=messages, **_kw)
                if _tope > TOPE_SIN_STREAMING:
                    # TOPES GRANDES, POR STREAMING (20-11-2026): el reintento del
                    # revisor con 32 000 murió sin salir porque el SDK exige
                    # streaming. `get_final_message()` devuelve el mismo Message
                    # que `create` (contenido, uso, stop_reason); los topes de
                    # siempre siguen por `create`, como estaban.
                    def _por_flujo():
                        with client.messages.stream(**_pide) as _flujo:
                            return _flujo.get_final_message()
                    resp = _con_paciencia(_por_flujo, self.esperas_sin_red)
                else:
                    resp = _con_paciencia(lambda: client.messages.create(**_pide),
                                          self.esperas_sin_red)
                # resp.content mezcla bloques: con pensamiento adaptativo (activo
                # por defecto en Sonnet 5 / Opus 5) el primero es un ThinkingBlock
                # sin atributo .text. Hay que buscar el bloque de tipo "text".
                content = next(
                    (b.text for b in resp.content if b.type == "text"), ""
                )
                in_tok  = resp.usage.input_tokens
                out_tok = resp.usage.output_tokens
                model_name = resp.model
                parada = getattr(resp, "stop_reason", None)

            elif provider == LLMProvider.GOOGLE:
                from google.genai import types as gtypes
                # Multi-turn para Gemini: convertir _conversation a formato contents.
                # SIN HISTORIAL TAMBIÉN AQUÍ (27-11-2026): Gemini, Groq y DeepSeek
                # mandaban la conversación entera aunque se pidiera `sin_historial`
                # —el coste y la contaminación de arriba—, y su corte por el tope no
                # llegaba en `stop_reason` (el revisor reintentaba con el mismo tope)
                contents = []
                for msg in self._historia(sin_historial):
                    role = "user" if msg.role == LLMRole.USER else "model"
                    contents.append({"role": role, "parts": [{"text": msg.content}]})
                resp = _con_paciencia(lambda: client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=gtypes.GenerateContentConfig(
                        system_instruction=sys_prompt,
                        max_output_tokens=_tope,
                        temperature=self.config.temperature,
                    ),
                ), self.esperas_sin_red)
                content = resp.text or ""
                parada = _parada_de_gemini(resp)
                uso = getattr(resp, "usage_metadata", None)
                if uso is not None:
                    in_tok = getattr(uso, "prompt_token_count", 0) or 0
                    out_tok = getattr(uso, "candidates_token_count", 0) or 0

            elif provider == LLMProvider.GROQ:
                messages = [{"role": "system", "content": sys_prompt}] + \
                           [m.to_dict() for m in self._historia(sin_historial)]
                resp = _con_paciencia(lambda: client.chat.completions.create(
                    model=model_name,
                    messages=messages,
                    max_tokens=_tope,
                    temperature=self.config.temperature,
                ), self.esperas_sin_red)
                content = resp.choices[0].message.content or ""
                parada = _parada_compatible(resp)
                if resp.usage:
                    in_tok  = resp.usage.prompt_tokens
                    out_tok = resp.usage.completion_tokens

            elif provider == LLMProvider.DEEPSEEK:
                messages = [{"role": "system", "content": sys_prompt}] + \
                           [m.to_dict() for m in self._historia(sin_historial)]
                # deepseek-reasoner (R1) no acepta temperature
                kwargs: dict = dict(
                    model=model_name,
                    messages=messages,
                    max_tokens=_tope,
                    stream=False,
                )
                if "reasoner" not in model_name:
                    kwargs["temperature"] = self.config.temperature
                resp = _con_paciencia(lambda: client.chat.completions.create(**kwargs),
                                      self.esperas_sin_red)
                content = resp.choices[0].message.content or ""
                parada = _parada_compatible(resp)
                if resp.usage:
                    in_tok  = resp.usage.prompt_tokens
                    out_tok = resp.usage.completion_tokens

            else:  # DEMO
                content = client.generate(prompt, sys_prompt)

            # CONTABILIDAD. Los tokens ya se capturaban y se tiraban: nada
            # los sumaba, nada los persistia, y el sistema no sabia lo que
            # costaba. Se noto cuando una tanda del banco se comio el saldo sin
            # que nadie pudiera decir en que.
            coste = 0.0
            if in_tok or out_tok:
                try:
                    from nucleo.llm.contador import Contador
                    coste = Contador.registrar(model_name, in_tok, out_tok)
                except Exception:   # un contador roto no tumba una respuesta
                    logger.debug("no se pudo registrar el uso", exc_info=True)

            llm_response = LLMResponse(
                content=content,
                model=model_name,
                usage={"input_tokens": in_tok, "output_tokens": out_tok,
                       "usd": round(coste, 6)},
                stop_reason=parada,
            )

            # Agregar respuesta a la conversacion
            self._conversation.append(LLMMessage(LLMRole.ASSISTANT, content))
            return llm_response

        except Exception as e:
            # Rollback: quitar el mensaje del usuario para mantener la conversacion
            # en estado valido (evita mensajes consecutivos del mismo rol).
            if self._conversation and self._conversation[-1].role == LLMRole.USER:
                self._conversation.pop()

            # Una API key con un caracter no-ASCII revienta al construir la
            # cabecera HTTP, dentro de httpx, con un mensaje que no menciona ni
            # la clave ni el proveedor:
            #   UnicodeEncodeError: 'ascii' codec can't encode character 'á'
            # Al usuario le llega como "El Nucleo encontro un error" y parece un
            # fallo del sistema. Se traduce a algo accionable.
            if isinstance(e, UnicodeEncodeError):
                _clave = self._effective_api_key() or ""
                _malo = next(
                    ((i, c) for i, c in enumerate(_clave) if not (32 <= ord(c) < 127)),
                    None,
                )
                if _malo is not None:
                    i, c = _malo
                    msg = (
                        f"La API key de {provider.value} contiene un carácter "
                        f"inválido: U+{ord(c):04X} en la posición {i}. Las claves "
                        f"solo llevan letras, números, '-' y '_'. Vuelve a "
                        f"copiarla desde la consola del proveedor."
                    )
                    logger.error(msg)
                    raise ValueError(msg) from e

            logger.error(f"Error generating response ({provider.value}): {e}")
            raise  # Re-raise para que process_sync() lo capture y lo muestre

    async def generate_stream(
        self,
        prompt: str,
        system: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
    ) -> AsyncIterator[str]:
        """
        Version en streaming de generate(): produce el texto por fragmentos
        a medida que el proveedor los emite, en vez de esperar la respuesta
        completa. El parametro `stream` de generate() nunca se conecto a
        nada — este metodo es el que realmente transmite.

        Mantiene la misma gestion de conversacion que generate() (agrega
        el turno de usuario, acumula la respuesta y la agrega al final,
        revierte el turno de usuario si algo falla).

        Yields:
            Fragmentos de texto (str) segun llegan del proveedor.
        """
        sys_prompt = system or self.MATH_SYSTEM_PROMPT
        if context:
            ctx_str = self._format_context(context)
            sys_prompt = f"{sys_prompt}\n\nContexto actual:\n{ctx_str}"

        self._conversation.append(LLMMessage(LLMRole.USER, prompt))

        provider = self.config.provider
        client = self._get_client()
        full_content = ""

        try:
            if provider == LLMProvider.ANTHROPIC:
                messages = [m.to_dict() for m in self._conversation]
                with client.messages.stream(
                    model=self.config.model,
                    max_tokens=self.config.max_tokens,
                    system=sys_prompt,
                    messages=messages,
                ) as stream:
                    for chunk in stream.text_stream:
                        full_content += chunk
                        yield chunk

            elif provider == LLMProvider.GOOGLE:
                from google.genai import types as gtypes
                contents = []
                for msg in self._conversation:
                    role = "user" if msg.role == LLMRole.USER else "model"
                    contents.append({"role": role, "parts": [{"text": msg.content}]})
                resp_stream = client.models.generate_content_stream(
                    model=self.config.model,
                    contents=contents,
                    config=gtypes.GenerateContentConfig(
                        system_instruction=sys_prompt,
                        max_output_tokens=self.config.max_tokens,
                        temperature=self.config.temperature,
                    ),
                )
                for chunk in resp_stream:
                    piece = chunk.text or ""
                    if piece:
                        full_content += piece
                        yield piece

            elif provider == LLMProvider.GROQ:
                messages = [{"role": "system", "content": sys_prompt}] + \
                           [m.to_dict() for m in self._conversation]
                resp_stream = client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=self.config.max_tokens,
                    temperature=self.config.temperature,
                    stream=True,
                )
                for chunk in resp_stream:
                    piece = chunk.choices[0].delta.content or ""
                    if piece:
                        full_content += piece
                        yield piece

            elif provider == LLMProvider.DEEPSEEK:
                messages = [{"role": "system", "content": sys_prompt}] + \
                           [m.to_dict() for m in self._conversation]
                kwargs: dict = dict(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=self.config.max_tokens,
                    stream=True,
                )
                if "reasoner" not in self.config.model:
                    kwargs["temperature"] = self.config.temperature
                resp_stream = client.chat.completions.create(**kwargs)
                for chunk in resp_stream:
                    piece = chunk.choices[0].delta.content or ""
                    if piece:
                        full_content += piece
                        yield piece

            else:  # DEMO — sin API real que transmitir; se entrega de una vez
                full_content = client.generate(prompt, sys_prompt)
                yield full_content

            self._conversation.append(LLMMessage(LLMRole.ASSISTANT, full_content))

        except Exception as e:
            if self._conversation and self._conversation[-1].role == LLMRole.USER:
                self._conversation.pop()
            logger.error(f"Error streaming response ({provider.value}): {e}")
            raise

    async def suggest_tactic(
        self,
        goal: str,
        hypotheses: list[str],
        available_tactics: list[str]
    ) -> str:
        """
        Sugerir tactica para un goal de Lean.

        Args:
            goal: El goal actual
            hypotheses: Lista de hipotesis disponibles
            available_tactics: Tacticas disponibles

        Returns:
            Tactica sugerida
        """
        hyps_str = "\n".join(f"  {h}" for h in hypotheses)
        tactics_str = ", ".join(available_tactics[:10])

        prompt = f"""Dado el siguiente estado de prueba en Lean 4:

Hipotesis:
{hyps_str}

Goal:
  {goal}

Tacticas disponibles: {tactics_str}

Sugiere la mejor tactica a aplicar. Responde SOLO con el nombre de la tactica."""

        response = await self.generate(
            prompt,
            context={"task": "tactic_suggestion", "pillar": "TYPE"}
        )

        # Extraer tactica de la respuesta
        tactic = response.content.strip().split()[0].lower()

        # Validar que es una tactica conocida
        if tactic in [t.lower() for t in available_tactics]:
            return tactic

        return available_tactics[0]  # Fallback

    async def explain_proof(
        self,
        theorem: str,
        proof: str,
        pillar: Optional[str] = None
    ) -> str:
        """
        Explicar una prueba en lenguaje natural.

        Args:
            theorem: Enunciado del teorema
            proof: Prueba en Lean
            pillar: Pilar relevante

        Returns:
            Explicacion en lenguaje natural
        """
        prompt = f"""Explica la siguiente prueba de Lean 4 en lenguaje natural:

Teorema: {theorem}

Prueba:
```lean
{proof}
```

Proporciona:
1. Una explicacion intuitiva del teorema
2. La estrategia de la prueba paso a paso
3. Conexiones con conceptos matematicos fundamentales"""

        response = await self.generate(
            prompt,
            context={"task": "proof_explanation", "pillar": pillar or "TYPE"}
        )

        return response.content

    async def translate_to_formal(
        self,
        statement: str,
        target: str = "lean4"
    ) -> str:
        """
        Traducir enunciado informal a formal.

        Args:
            statement: Enunciado en lenguaje natural
            target: Formato objetivo (lean4, latex, etc.)

        Returns:
            Enunciado formalizado
        """
        prompt = f"""Traduce el siguiente enunciado matematico a {target}:

"{statement}"

Responde SOLO con el codigo {target}, sin explicaciones adicionales."""

        response = await self.generate(
            prompt,
            context={"task": "formalization", "target": target}
        )

        return response.content

    def clear_conversation(self) -> None:
        """Limpiar historial de conversacion."""
        self._conversation.clear()

    def _format_context(self, context: dict[str, Any]) -> str:
        """Formatear contexto como string."""
        lines = []
        for key, value in context.items():
            if isinstance(value, list):
                value = ", ".join(str(v) for v in value)
            lines.append(f"- {key}: {value}")
        return "\n".join(lines)


class DemoLLMClient:
    """Cliente demo para modo sin API key."""

    _GREETING_STARTS = (
        "hola", "hi ", "hello", "buenos", "buenas", "hey ", "oye",
        "good morning", "good afternoon", "saludos",
    )

    def generate(self, prompt: str, system: str = "", **kwargs) -> str:
        p = prompt.lower().strip()

        # Saludo o mensaje corto no matemático
        if any(p.startswith(g) for g in self._GREETING_STARTS) or len(p) < 25:
            return (
                "¡Hola! Soy el **Núcleo Lógico Evolutivo** (NLE).\n\n"
                "Estoy en **modo demo** — para activar el asistente matemático completo "
                "introduce tu API key en el panel lateral (Anthropic, Google AI Studio o Groq).\n\n"
                "Con una API key puedes:\n"
                "- Demostrar teoremas y formalizarlos en **Lean 4**\n"
                "- Verificar pruebas con **Mathlib**\n"
                "- Obtener explicaciones matemáticas paso a paso\n\n"
                "> 💡 Prueba con una pregunta matemática como: "
                "*\"Demuestra que √2 es irracional\"* o *\"¿Qué es el Lema de Yoneda?\"*"
            )

        # suggest_tactic() pasa un prompt corto con "tactica" o "tactic" como
        # palabra clave principal — seguro de detectar sin falsos positivos.
        if ("tactica" in p or "tactic" in p) and len(p) < 400:
            return "simp"

        # Fallback genérico para cualquier otro prompt (incluye los prompts
        # largos de _math_via_lean: formalize_prompt y translate_prompt).
        return (
            "**Modo demo activo.** Conecta una API key en el panel lateral para "
            "obtener respuestas matemáticas completas con verificación Lean 4."
        )


# Alias para compatibilidad con tests existentes
MockAnthropicClient = DemoLLMClient
