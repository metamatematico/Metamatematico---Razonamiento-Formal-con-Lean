# -*- coding: utf-8 -*-
"""Leer la prueba de una persona: su enunciado y sus pasos, CON ÁMBITO (20-11-2026).

UNA LLAMADA, Y LAS REGLAS AL REVÉS QUE EN EL MODO DOCUMENTO
-----------------------------------------------------------
`nucleo/documento.py` pide escribir cada enunciado «autocontenido» y, si una
afirmación solo es cierta con una hipótesis que el texto no dice, AÑADIRLA. Para
revisar una prueba eso convierte en cierto lo falso antes de que llegue a Lean.
Aquí: no añadir hipótesis, no arreglar nada, y marcar lo implícito.

PASOS CON ÁMBITO (lo pidió el crítico de solidez: sin ámbito, «Caso 1: n par» o
«supongamos √2 = p/q» se juzgaban como afirmaciones, y una suposición sale
«falsa» con n = 1). Cada paso tiene una clase:

    afirma     la persona afirma algo: se juzga
    supone     abre un bloque —un caso, una reducción al absurdo, la hipótesis
               de inducción—: NO se juzga; se juzga su descarga
    sea        introduce un objeto («sea ε > 0»)
    obtiene    saca un objeto de algo que existe («sea k con n = 2k»)
    define     da nombre a algo («tomemos δ = ε/2»)
    casos      la disyunción que reparte en casos: se juzga (¿es exhaustiva?)

y `dentro_de`: el `supone` que lo encierra. Los hechos que afirma el «porque»
(«como n es par») van aparte, en `hechos`: una afirmación verdadera con una
razón falsa es el error más común de una prueba, y la razón también se comprueba.

EL LECTOR NO ESCONDE NADA. A diferencia de `documento.leer_respuesta`, no quita
repetidos, no renumera y no corta en silencio: lo que no cuadra (un «usa» que
apunta a un paso de detrás, una cita que no está en el texto) se marca.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Optional

LIMITE_DE_CARACTERES = 30_000
CLASES = ("afirma", "supone", "sea", "obtiene", "define", "casos")
SUBCLASES = ("caso", "absurdo", "induccion", "")

SISTEMA_LEER = ("Eres un lector de demostraciones matemáticas. Respondes solo con JSON "
                "válido, sin texto alrededor.")

PROMPT_LEER = """Lee la demostración que sigue y escríbela como una lista de pasos, SIN ARREGLARLA.

Devuelve SOLO un objeto JSON con esta forma:
{{
  "enunciado": {{"hipotesis": [{{"id": "h1", "dice": "..."}}],
                 "conclusion": "...", "cita": "..."}},
  "pasos": [
    {{"id": "p1", "clase": "afirma", "subclase": "", "dentro_de": "",
      "afirma": "...", "porque": "...", "hechos": ["..."], "usa": ["h1"],
      "cita": "...", "implicito": ""}}
  ]
}}

Reglas, todas obligatorias:
1. No añadas hipótesis, no corrijas pasos, no completes lo que falta. Si la prueba
   tiene un error, el error tiene que seguir ahí.
2. Un paso por inferencia, en el orden del texto: lo que el texto afirma seguido,
   sin una razón nueva entre medias, va en un mismo paso. En una prueba larga, no
   más de unos 15 pasos. Las frases que no afirman nada matemático —anuncian lo que
   viene, recuerdan o comentan la prueba («veamos…», «esto solo usa…», «falta
   identificar…»)— no son pasos. "clase" es una de:
   "afirma" (la persona afirma algo), "supone" (abre un caso, una reducción al
   absurdo o la hipótesis de inducción; "subclase": "caso", "absurdo" o
   "induccion"), "sea" (introduce un objeto: «sea ε > 0»), "obtiene" (saca un
   objeto de algo que existe: «sea k con n = 2k»), "define" (da nombre a algo:
   «tomemos δ = ε/2»), "casos" (la disyunción que reparte en casos).
3. "dentro_de": el id del paso "supone" que encierra a este paso; "" si ninguno.
4. "afirma": lo que el paso afirma (o supone, o introduce), en matemáticas
   claras, con los nombres del texto.
5. "porque": la razón que da la persona, con sus palabras; "" si no da ninguna.
   "hechos": las afirmaciones matemáticas que esa razón da por ciertas («como n
   es par» → ["n es par"]); [] si no hay.
6. "usa": los ids de las hipótesis (h1, h2…) y de los pasos ANTERIORES que el
   paso usa según el texto. Si usa algo que el texto no dice, escríbelo en
   "implicito" y no lo añadas a "usa".
7. "cita": la frase EXACTA del texto de la que sale el paso, copiada sin cambiar
   nada (como mucho 300 caracteres).
8. El enunciado: sus hipótesis (h1, h2…) y su conclusión, sin añadir ninguna salvo las
   de la regla 9.
9. SUPUESTOS DEL DOCUMENTO. Si hay un «Contexto del documento» abajo y la prueba usa un
   supuesto general que está ahí y no en el enunciado —«en todo el artículo los grupos
   son finitos», «X es un espacio métrico completo», «p es un primo impar fijo», una cota
   o una normalización fijada antes («0 < δ ≤ 1», «normalizamos u ≤ 0», «|f| ≤ M»), lo que
   dice una definición—, añádelo a las hipótesis con "del_contexto": true, en "dice" lo
   que el contexto dice y en "cita" la frase EXACTA del contexto de la que sale, copiada
   sin cambiar nada. Solo lo que la prueba USA, y solo si el contexto lo dice; nunca algo
   que solo la prueba afirme.
{contexto}
Documento `{nombre}`:
<<<
{texto}
>>>"""

#: lo que va delante de la pieza en el documento, como mucho (28-11-2026)
CONTEXTO_MAXIMO = 8000
#: de esos, los del PRINCIPIO del documento: notación, convenios y lo de «en todo el
#: artículo…» (29-11-2026)
CONTEXTO_DEL_PRINCIPIO = 3000
_SALTO = "\n[…]\n"
_CONTEXTO = """
Contexto del documento (lo que va ANTES del enunciado: definiciones, notación y supuestos
generales; NO es parte de la prueba y sus pasos no se leen):
<<<
{contexto}
>>>
"""


@dataclass
class Hipotesis:
    id: str
    dice: str
    #: SUPUESTO DEL DOCUMENTO (28-11-2026, la Proposición 3.2 del paper: «K es compacto»
    #: y «Ω es una componente de U» están en la sección 2, no en el enunciado, y sin
    #: ellos tres pasos no podían seguirse): lo tomó la lectura del contexto
    del_contexto: bool = False
    #: LA FRASE DEL DOCUMENTO de la que sale, y si está allí (19-12-2026, la revisión
    #: adversarial): lo decía el modelo y nadie lo miraba. None: no dio la frase, o es una
    #: lectura de antes
    cita: str = ""
    en_el_documento: Optional[bool] = None


@dataclass
class Paso:
    id: str
    clase: str
    afirma: str
    subclase: str = ""
    dentro_de: str = ""
    porque: str = ""
    hechos: list = field(default_factory=list)
    usa: list = field(default_factory=list)
    cita: str = ""
    implicito: str = ""
    #: lo que no cuadra en la lectura, para enseñarlo antes de Lean
    problemas: list = field(default_factory=list)


@dataclass
class Lectura:
    hipotesis: list = field(default_factory=list)
    conclusion: str = ""
    cita: str = ""
    pasos: list = field(default_factory=list)
    leidos: int = 0
    total: int = 0
    gasto: Optional[dict] = None
    error: str = ""
    #: la respuesta del modelo si no se pudo leer, para diagnosticar
    crudo: str = ""

    def a_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def de_dict(cls, d: dict) -> "Lectura":
        d = dict(d or {})
        d["hipotesis"] = [Hipotesis(**h) for h in d.get("hipotesis") or []]
        d["pasos"] = [Paso(**p) for p in d.get("pasos") or []]
        return cls(**d)


def contexto_de(texto: str, inicio: int) -> str:
    """El «Contexto del documento» de la pieza que empieza en `inicio`: el PRINCIPIO del
    documento y lo que va JUSTO DELANTE, como mucho CONTEXTO_MAXIMO caracteres entre los dos.

    POR QUÉ (29-11-2026, el barrido de generalidad): se mandaban solo los 8 000 caracteres
    de delante, así que en una pieza de la sección 6 no llegaban los supuestos fijados en
    la 1 («en todo el artículo los espacios son de Hausdorff», la notación, una constante
    fija). Si lo de delante cabe entero, va entero."""
    texto = texto or ""
    antes = texto[:max(0, min(int(inicio or 0), len(texto)))]
    # en LaTeX, el documento empieza en `\begin{document}`: lo de antes es el preámbulo
    # (paquetes y macros), no la notación ni los supuestos (la revisión adversarial)
    k = antes.find("\\begin{document}")
    if k >= 0:
        antes = antes[k:]
    if len(antes) <= CONTEXTO_MAXIMO:
        return antes
    return (antes[:CONTEXTO_DEL_PRINCIPIO] + _SALTO
            + antes[-(CONTEXTO_MAXIMO - CONTEXTO_DEL_PRINCIPIO):])


def prompt(texto: str, nombre: str = "", contexto: str = "") -> tuple:
    leidos = min(len(texto or ""), LIMITE_DE_CARACTERES)
    ctx = (contexto or "").strip()[-(CONTEXTO_MAXIMO + len(_SALTO)):]
    return (PROMPT_LEER.format(nombre=nombre or "subido", texto=(texto or "")[:leidos],
                               contexto=_CONTEXTO.format(contexto=ctx) if ctx else ""),
            leidos)


def _objeto(respuesta: str) -> Optional[dict]:
    """El objeto JSON de la respuesta, con o sin valla de código."""
    t = (respuesta or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        d = json.loads(t[i:j + 1])
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None


def _plano(s) -> str:
    return " ".join(str(s or "").split())


def _lista(v) -> list:
    if isinstance(v, list):
        return [_plano(x) for x in v if _plano(x)]
    return [_plano(v)] if _plano(v) else []


def esta_en(cita: str, texto: str) -> bool:
    """¿Está la frase en el texto? Por sus letras seguidas: ni los saltos de línea, ni los
    guiones de corte de un PDF, ni la puntuación cuentan."""
    def letras(s):
        return re.sub(r"[\W_]+", "", (s or "").lower())
    c = letras(cita)
    return len(c) >= 8 and c in letras(texto)


def de_donde_sale(h: dict) -> str:
    """De dónde salió una hipótesis de la lectura, en palabras."""
    if not h.get("del_contexto"):
        return "tu enunciado"
    if h.get("en_el_documento"):
        return "el resto del documento: «%s»" % _plano(h.get("cita"))
    if h.get("en_el_documento") is False:
        return "el modelo dice que del resto del documento, pero la frase que da no está allí"
    return "el resto del documento, según el modelo"


def leer_respuesta(respuesta: str, texto: str = "", contexto: str = "") -> Lectura:
    """La respuesta del modelo → `Lectura`. Lo que no cuadra va en `problemas`
    de cada paso o en `error`; nada se quita ni se renumera. `contexto`: lo que se le dio
    del resto del documento, para mirar si la frase que cita está allí."""
    d = _objeto(respuesta)
    if d is None:
        return Lectura(error="El modelo no devolvió una lectura que se pueda leer (JSON).")
    en = d.get("enunciado") or {}
    if not isinstance(en, dict):
        # «"enunciado": "Sea G un grupo…"», una cadena: `en.get` lanzaba y se perdía
        # la respuesta pagada (la revisión adversarial, 21-11-2026)
        en = {"conclusion": _plano(en)}
    hips = []
    for k, h in enumerate(en.get("hipotesis") or [], 1):
        if isinstance(h, dict):
            suyo = h.get("del_contexto") is True
            cita = _plano(h.get("cita"))[:400] if suyo else ""
            hips.append(Hipotesis(id=_plano(h.get("id")) or "h%d" % k, dice=_plano(h.get("dice")),
                                  del_contexto=suyo, cita=cita,
                                  en_el_documento=(esta_en(cita, contexto + "\n" + texto)
                                                   if cita and contexto else None)))
        elif _plano(h):
            hips.append(Hipotesis(id="h%d" % k, dice=_plano(h)))
    lect = Lectura(hipotesis=hips, conclusion=_plano(en.get("conclusion")),
                   cita=_plano(en.get("cita")))
    vistos = {h.id for h in hips}
    supuestos = set()
    plano_del_texto = _plano(texto)
    for k, p in enumerate(d.get("pasos") or [], 1):
        if not isinstance(p, dict):
            continue
        clase = _plano(p.get("clase")).lower()
        paso = Paso(id=_plano(p.get("id")) or "p%d" % k,
                    clase=clase if clase in CLASES else "afirma",
                    afirma=_plano(p.get("afirma")),
                    subclase=_plano(p.get("subclase")).lower(),
                    dentro_de=_plano(p.get("dentro_de")),
                    porque=_plano(p.get("porque")), hechos=_lista(p.get("hechos")),
                    usa=_lista(p.get("usa")), cita=_plano(p.get("cita"))[:400],
                    implicito=_plano(p.get("implicito")))
        if clase not in CLASES:
            paso.problemas.append("clase desconocida «%s»: se trata como «afirma»" % clase)
        if paso.subclase not in SUBCLASES:
            paso.problemas.append("subclase desconocida «%s»" % paso.subclase)
            paso.subclase = ""
        if paso.id in vistos:
            paso.problemas.append("id repetido: %s" % paso.id)
        for u in paso.usa:
            if u not in vistos:
                paso.problemas.append("usa «%s», que no es una hipótesis ni un paso anterior" % u)
        if paso.dentro_de and paso.dentro_de not in supuestos:
            paso.problemas.append("está dentro de «%s», que no es un «supone» anterior"
                                  % paso.dentro_de)
        if paso.cita and plano_del_texto and paso.cita not in plano_del_texto:
            paso.problemas.append("la cita no está tal cual en el texto")
        if not paso.afirma:
            paso.problemas.append("el paso no dice qué afirma")
        vistos.add(paso.id)
        if paso.clase == "supone":
            supuestos.add(paso.id)
        lect.pasos.append(paso)
    if not lect.pasos:
        lect.error = "La lectura no trae ningún paso."
    return lect


def _celda(v) -> str:
    """El texto de una celda de la tabla: None y NaN (pandas) son vacío."""
    if v is None or (isinstance(v, float) and v != v):
        return ""
    return str(v)


def corregida(lect: dict, filas: list, hipotesis: Optional[list] = None,
              conclusion: Optional[str] = None) -> dict:
    """La lectura con lo que la persona corrigió en la tabla de la página, y nada
    más: cada paso parte del ORIGINAL (por id) y solo cambian las columnas que se
    editan (clase, dentro_de, afirma, porque, hechos, usa).

    POR QUÉ (21-11-2026, la revisión adversarial): rehecha desde la tabla, cada
    paso perdía su subclase —un absurdo dejaba de serlo, y con él el pegamento y
    la vacuidad de su bloque— y los hechos se partían por «;» aunque nadie tocara
    nada.

    `hipotesis` ([{"id", "dice"}]) y `conclusion`: el enunciado, también corregido (19-12-2026).
    Lo que se demuestra es ESO, y hasta ese día ni se enseñaba: con una hipótesis de menos,
    «verdadero» era de un enunciado que no es el del texto. Una fila sin id es una hipótesis
    que la persona añade; una que falta, o vacía, una que quita. None: no se tocó."""
    originales = {x.get("id"): x for x in lect.get("pasos") or []}
    pasos = []
    for fila in filas:
        o = dict(originales.get(_celda(fila.get("id"))) or {"id": _celda(fila.get("id"))})
        clase = _celda(fila.get("clase")) or o.get("clase", "")
        if clase != o.get("clase"):
            o["subclase"] = ""              # otra clase: su subclase ya no vale
        o.update(clase=clase, dentro_de=_celda(fila.get("dentro_de")),
                 afirma=_celda(fila.get("afirma")), porque=_celda(fila.get("porque")))
        hechos = _celda(fila.get("hechos"))
        if hechos != "; ".join(o.get("hechos") or []):      # solo si se tocó
            o["hechos"] = [h.strip() for h in hechos.split(";") if h.strip()]
        o["usa"] = [u.strip() for u in _celda(fila.get("usa")).split(",") if u.strip()]
        pasos.append(o)
    d = dict(lect)
    d["pasos"] = pasos
    if hipotesis is not None:
        antes = {h.get("id"): h for h in lect.get("hipotesis") or []}
        ids = set(antes) | {p.get("id") for p in pasos}
        nuevas = []
        for fila in hipotesis:
            dice, h_id = _celda(fila.get("dice")), _celda(fila.get("id"))
            if not dice:
                continue
            if h_id not in antes or h_id in {h["id"] for h in nuevas}:
                h_id = next("h%d" % k for k in range(1, 10**6) if "h%d" % k not in ids)
                ids.add(h_id)
            era = antes.get(h_id) or {}
            if era.get("en_el_documento") is False and dice != era.get("dice"):
                era = {}                    # la escribió la persona: ya es de su enunciado
            nuevas.append({**(era or {"del_contexto": False}), "id": h_id, "dice": dice})
        d["hipotesis"] = nuevas
        fuera = set(antes) - {h["id"] for h in nuevas}
        for p in pasos:                     # nadie puede usar una hipótesis que ya no está
            if fuera & set(p.get("usa") or []):
                p["usa"] = [u for u in p["usa"] if u not in fuera]
    if conclusion is not None and _celda(conclusion):
        d["conclusion"] = _celda(conclusion)
    return d


#: EL TOPE DEL REVISOR (20-11-2026). Con los 8 192 tokens del panel, la
#: formalización del Teorema A de un paper se cortó antes de cerrar el JSON: con
#: el pensamiento adaptativo, lo pensado cuenta contra el tope (16 041 tokens de
#: salida en dos llamadas). Con el prompt de las citas con hipótesis tampoco
#: bastaron 16 000, y el reintento con 32 000 lo rechazó el SDK antes de salir,
#: por no ir en streaming. Ahora el cliente va por streaming por encima de
#: 16 000 (`client.TOPE_SIN_STREAMING`), y un tope alto no cuesta nada si no se
#: usa: se paga lo generado. Si aun así se corta, UN reintento con el doble.
TOPE_DEL_REVISOR = 32000
TOPE_MAXIMO = 64000

#: UN CORTE DE RED NO ES UNA RESPUESTA (20-12-2026, el «visor» sobre las revisiones grabadas).
#: «peer closed connection without sending complete message body (incomplete chunked read)»
#: llegó a mitad de una respuesta y la prueba salió «no se pudo»: el SDK reintenta los fallos al
#: conectar, no un flujo que se corta. Y el 18-12, con la red caída diez minutos, 47 pruebas
#: seguidas salieron «No se pudo formalizar: Connection error.» mientras la página seguía con
#: las demás. Lo que cuenta como corte: la red, la conexión con el proveedor, su saturación.
#: (Los revisores, 20-12-2026: «timed out» casaba con cualquier texto —«Lean timed out»— y un 500
#: o un `TimeoutError()` sin texto no casaban.) Por el mensaje, solo los de los SDK; por la clase,
#: la familia entera: `httpx.TransportError` y las suyas, las de conexión de los SDK, el 500.
_CORTE_DE_RED = re.compile(
    r"connection error|peer closed connection|incomplete chunked read|remoteprotocolerror|"
    r"server disconnected|connection (?:reset|aborted|refused)|request timed out|"
    r"read timed out|connect(?:ion)? timed out|getaddrinfo failed|name resolution|"
    r"overloaded|internal server error|service unavailable|bad gateway|gateway time-?out", re.I)
_CLASES_DE_RED = frozenset({
    "APIConnectionError", "APITimeoutError", "InternalServerError", "OverloadedError",
    "TransportError", "NetworkError", "TimeoutException", "ConnectError", "ReadError",
    "WriteError", "CloseError", "RemoteProtocolError", "ConnectTimeout", "ReadTimeout",
    "WriteTimeout", "PoolTimeout", "TimeoutError", "ConnectionError"})
#: la nota de un corte superado: SIN el texto de la excepción, que casaría con la regla de arriba
#: si luego la respuesta no se pudo leer (los revisores, 20-12-2026)
NOTA_DE_CORTE = "se cortó una vez la conexión con el modelo y se pidió otra vez"
#: la pausa antes de pedir otra vez tras un corte (segundos)
ESPERA_TRAS_UN_CORTE = 5


def es_corte_de_red(e) -> bool:
    """¿Es un fallo de la red o de la conexión con el proveedor del modelo, y no una respuesta?
    `e`: la excepción o el texto de un error. Solo para lo que sale de llamar al modelo."""
    if e is None or e == "":
        return False
    if not isinstance(e, BaseException):
        return bool(_CORTE_DE_RED.search(str(e)))
    x, vistos = e, 0
    while x is not None and vistos < 6:         # también la causa: `raise X from httpx.ReadError`
        if any(c.__name__ in _CLASES_DE_RED for c in type(x).__mro__):
            return True
        if _CORTE_DE_RED.search(str(x)):
            return True
        x, vistos = x.__cause__ or x.__context__, vistos + 1
    return False


def paciencia(nucleo) -> None:
    """Que las llamadas de ESTE trabajo esperen a que vuelva la red (`llm/client.py`)."""
    from nucleo.llm.client import ESPERAS_LARGAS, LLMClient
    llm = getattr(nucleo, "_llm", None)
    if isinstance(llm, LLMClient):
        llm.esperas_sin_red = ESPERAS_LARGAS


async def _generar(nucleo, prompt: str, sistema: str, tope: int, notas: list):
    """Una llamada al modelo; ante un corte de red, UNA vez más tras una pausa (y lo apunta)."""
    import asyncio
    try:
        return await nucleo._llm.generate(prompt, system=sistema, sin_historial=True,
                                          max_tokens=tope)
    except Exception as e:
        if not es_corte_de_red(e):
            raise
        notas.append(NOTA_DE_CORTE)
        await asyncio.sleep(ESPERA_TRAS_UN_CORTE)
        return await nucleo._llm.generate(prompt, system=sistema, sin_historial=True,
                                          max_tokens=tope)


async def pedir_json(nucleo, prompt: str, sistema: str, lector):
    """Pide al modelo y lee su respuesta con `lector(texto) -> objeto con .error`.

    Si no se puede leer, UN reintento: con el tope doblado si la respuesta se
    cortó (`stop_reason == "max_tokens"`), o recordando «solo el JSON» si vino
    con texto alrededor. Lo que pasó se dice en el error y la respuesta cruda
    se guarda en `.crudo`: un fallo sin rastro no se puede arreglar. Si el
    reintento muere (la API, la red, el SDK), queda el primer intento con su
    crudo y la causa; solo si muere el primero, el error sube al llamante. Un corte de red
    en una llamada se reintenta una vez antes de nada de eso (`_generar`, 20-12-2026)."""
    config = getattr(getattr(nucleo, "_llm", None), "config", None)
    del_panel = int(getattr(config, "max_tokens", 0) or 0)
    # EL TOPE DEL REVISOR, SOLO CON ANTHROPIC (21-11-2026, la revisión adversarial):
    # es el único proveedor que va por streaming por encima de 16 000; DeepSeek,
    # Groq y Gemini rechazan más de 8 192 con un 400, y todas las pruebas salían
    # «No se pudo leer». Con ellos, el tope del panel y sin doblarlo.
    proveedor = str(getattr(getattr(config, "provider", None), "value",
                            getattr(config, "provider", "")) or "").lower()
    es_anthropic = proveedor in ("", "anthropic")
    tope = max(TOPE_DEL_REVISOR, del_panel) if es_anthropic else (del_panel or 8192)
    tope_maximo = TOPE_MAXIMO if es_anthropic else tope
    notas, res, crudo, intentos = [], None, "", 0
    for intento in (1, 2):
        try:
            r = await _generar(nucleo, prompt, sistema, tope, notas)
        except Exception as e:
            if res is None:
                raise                       # ni un intento: lo dice el llamante
            # 20-11-2026: el reintento con 32 000 murió en el SDK y se llevó el
            # crudo del primero; sin él no se supo en qué se fueron 16 000 tokens
            notas.append("el reintento falló: %s" % " ".join(str(e).split())[:200])
            break
        intentos += 1
        texto = getattr(r, "content", "") or ""
        try:
            res = lector(texto)
        except Exception as e:              # noqa: BLE001
            # un lector que lanza no se salta el reintento ni pierde el crudo (la
            # revisión adversarial, 21-11-2026): se toma como «no era el JSON»
            res = lector("")
            notas.append("no se pudo leer (%s)" % " ".join(str(e).split())[:120])
        if res is None:
            res = lector("")
        if not getattr(res, "error", ""):
            if NOTA_DE_CORTE in notas:
                # se dice en la revisión: la llamada cortada pudo cobrarse sin que conste
                res.corte_superado = True
            return res
        if getattr(res, "no_insistir", False):
            return res                      # se leyó, y no se acepta: pedirlo otra vez no lo cambia
        crudo = texto[:6000]
        if getattr(r, "stop_reason", None) == "max_tokens" and tope < tope_maximo:
            notas.append("la respuesta se cortó al llegar al tope de %d tokens" % tope)
            tope = min(tope * 2, tope_maximo)
        elif getattr(r, "stop_reason", None) == "max_tokens":
            notas.append("la respuesta se cortó al llegar al tope de %d tokens, el máximo "
                         "de este proveedor" % tope)
            # el mismo pedido con el mismo tope se volvería a cortar: una llamada
            # pagada para nada (21-11-2026, code-review)
            break
        else:
            notas.append("la respuesta no era el JSON pedido")
            prompt = (prompt + "\n\nIMPORTANTE: responde SOLO con el objeto JSON, compacto, "
                      "sin explicaciones ni texto alrededor.")
    res.error = "%s (%s, en %d intento%s)" % (res.error, "; ".join(notas), intentos,
                                              "" if intentos == 1 else "s")
    res.crudo = crudo
    return res


async def leer(nucleo, texto: str, nombre: str = "", contexto: str = "") -> Lectura:
    """Una llamada al modelo, sin historial y con el gasto medido. `contexto`: lo que va
    delante de la pieza en el documento, de donde salen los supuestos generales."""
    from nucleo.llm.contador import gasto_de_la_consulta
    if not getattr(nucleo, "_initialized", True):
        await nucleo.initialize()
    p, leidos = prompt(texto, nombre, contexto)
    with gasto_de_la_consulta() as gasto:
        try:
            lect = await pedir_json(nucleo, p, SISTEMA_LEER,
                                    lambda c: leer_respuesta(c, texto, contexto))
        except Exception as e:                                  # noqa: BLE001
            lect = Lectura(error="No se pudo leer la prueba: %s" % e)
    lect.leidos, lect.total = leidos, len(texto or "")
    lect.gasto = gasto.a_dict()
    if getattr(lect, "corte_superado", False):
        lect.gasto["corte_de_red"] = True
    return lect


def ambito(pasos: list) -> dict:
    """id del paso → la cadena de `supone` que lo encierran, de fuera a dentro."""
    por_id = {p.id: p for p in pasos}
    out = {}
    for p in pasos:
        cadena, x, vistos = [], p.dentro_de, set()
        while x and x in por_id and x not in vistos:
            vistos.add(x)
            cadena.insert(0, x)
            x = por_id[x].dentro_de
        out[p.id] = cadena
    return out


def en_su_ambito(pasos: list, id_: str) -> list:
    """Los pasos ANTERIORES a `id_` que están a su alcance: los de su mismo
    bloque o de un bloque que lo encierra (no los de un caso hermano)."""
    amb = ambito(pasos)
    mio = amb.get(id_, [])
    out = []
    for p in pasos:
        if p.id == id_:
            break
        suyo = amb.get(p.id, [])
        if suyo == mio[:len(suyo)]:
            out.append(p)
    return out


def leer_sync(nucleo, texto: str, nombre: str = "", contexto: str = "") -> Lectura:
    """`leer`, para la página: en su propio hilo y con su propio bucle."""
    from nucleo.hilo import en_su_hilo
    return en_su_hilo(lambda: leer(nucleo, texto, nombre, contexto))
