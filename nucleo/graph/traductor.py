# -*- coding: utf-8 -*-
"""Las consultas llegan en español; todo lo demás del sistema está en inglés.

QUE HAY DEBAJO. Los alumnos preguntan en español. El grafo compara contra 3 839
palabras clave mayormente inglesas, los 183 433 hechos de Mathlib son inglés,
los ejemplos few-shot de miniF2F son inglés y el reconocedor de área se entrenó
con MATH, que es inglés. Medido:

    el emparejador léxico se queda mudo en  27 %  de las consultas en español
                                y sólo en   8,4 % de las de ProofNet (inglesas)

Así que el español se traduce ANTES de entrar, y el inglés pasa directo.

PARA QUÉ SIRVE LA TRADUCCIÓN, Y PARA QUÉ NO (19-12-2026). Para BUSCAR: los nombres de
Mathlib, sus mapas y los ejemplos están en inglés. El enunciado que se formaliza y lo que
se entiende que pide la persona se leen en SU texto (`core._math_via_lean`,
`nucleo/peticion.py`): una traducción que cambia «cuerpo» por «body» no puede cambiar lo
que se demuestra.

QUIÉN TRADUCE: EL MODELO QUE LA PERSONA ELIGIÓ, y si no hay clave o falla, el local.
Lo propuso el usuario el 19-12-2026 y se midió sin gastar:
  · leyendo 100 enunciados de ProofNet, el local cambia las matemáticas en 27 («orden» ->
    command, «cuerpo» -> body, «conexo» -> related, «primos» -> cousins) y Claude en 0;
  · en 60 preguntas de alumno sobre temas de los mapas de Mathlib sacados al azar, la
    declaración del tema llega al formalizador en 53 con una traducción correcta, en 44 con
    el local y en 16 con el español sin traducir (53 contra 44: 9 a 0, p = 0,004). Se
    repite gratis con `scripts/buscar_segun_quien_traduce.py`;
  · con Haiku 5.5, el de la app (20-12-2026, 0,003 $): 52 de las 60 (8 a 0 contra el local,
    p = 0,008; la que falta, «cono saliente» → pointed cone, un sinónimo), y ninguno de los 27
    enunciados que estropea el local (`data/traductor_haiku_los_27.json`).
Cuesta una llamada corta por consulta. Va con la misma petición que se midió el 18-10.

EL LOCAL: `Helsinki-NLP/opus-mt-es-en`, 74 M de parámetros, preparado por
`scripts/preparar_traductor.py`. Sin API, sin coste por consulta, sin red una vez
convertido. No está en el repositorio (555 MB): sin prepararlo, no hay respaldo.

LA NOTACION SE PROTEGE, Y NO ES OPCIONAL. Medido sobre el modelo desnudo:

    $x^2 - 5x + 6$        ->  $x^2 - 5x + $6        (el delimitador se mueve)
    \\mathbb{R}$           ->  \\mathbb{R$            (se pierde la llave)
    \\int_0^\\infty ... dx$ ->  int_0=infty ... dx$   (destruido)
    \\sin x                ->  \\without x            (!)

El último lo explica todo: `\\sin` es el seno, pero «sin» en español es una
preposición y el traductor la traduce. Un modelo de traducción general no
distingue notación de prosa, así que la notación se saca del texto antes, se
sustituye por marcas que sobreviven al tokenizador, y se vuelve a poner después.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)

#: La petición al modelo. Es la que se midió el 18-10-2026 (`scripts/
#: traductor_local_contra_claude.py`, que la toma de aquí): si se cambia, la medida no vale.
SISTEMA_TRADUCTOR = ("You translate mathematics questions from Spanish to "
                     "English for a formalization pipeline.")
PEDIR_TRADUCCION = (
    "Translate this question into English. Keep every piece of LaTeX or "
    "mathematical notation exactly as written. Write mathematicians' names "
    "with their correct spelling, even if the student misspelled them. "
    "Output only the translation.\n\n{texto}")
#: quién tradujo, cuando fue el de este módulo
LOCAL = "local"

MODELO = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "data", "traductor-es-en")

#: Lo que NO se traduce. En este orden: primero los bloques delimitados, luego
#: los comandos sueltos, para que `\int` dentro de `$...$` no se marque dos
#: veces. Se incluyen los comandos fuera de `$` porque los alumnos escriben
#: `demuestra que \sin x < x` sin dólares.
NOTACION = re.compile(
    r"\$\$.+?\$\$"           # $$ ... $$
    r"|\$[^$\n]+?\$"         # $ ... $
    r"|\\\[.+?\\\]"          # \[ ... \]
    r"|\\\(.+?\\\)"          # \( ... \)
    r"|\\[A-Za-z]+"          # \sin, \int, \mathbb ...
    r"|\b\d+(?:[.,]\d+)?\s*[+\-*/^=<>≤≥≠]\s*\S+",   # 2+2, x^2 = 4
    re.S)

#: La marca tiene que sobrevivir al tokenizador de SentencePiece sin partirse
#: ni traducirse. Probadas siete sobre una frase con cinco marcas: `«%d»` se
#: convierte en comillas simples y las pierde las cinco; `QQ%dQQ`, `@%d@`,
#: `[%d]`, `xx%dxx` y ésta vuelven las cinco.
#:
#: Se elige `MTH<n>MTH` y se lee con un patrón TOLERANTE, porque el modelo
#: duplica letras en los bordes: con `QQ%dQQ` salía `$p$Q order group`, una Q
#: suelta metida en el texto. Con tres letras distintas el patrón las absorbe
#: sin ambigüedad, y lo que quede de una marca rota se borra en vez de quedarse.
_MARCA = "MTH%dMTH"
_MARCA_RE = re.compile(r"M+T+H+\s*(\d+)\s*M*T*H+")
_RESTO_RE = re.compile(r"M+T+H+\d*|M*T*H+\d+M*T*H*")

#: Señales de castellano, en DOS PESOS. No se adivina el idioma en general: se
#: pregunta si ESTE texto trae señales de español, que es lo único que hay que
#: decidir aquí.
#:
#: FUERTES: no existen en inglés, y una sola basta. Hizo falta separarlas
#: porque `Calcula $\int_0^\infty ...$` se quedaba sin traducir — al quitar la
#: notación sólo sobrevivía una palabra y el umbral de dos no se alcanzaba.
#:
#: LA TILDE DE UN NOMBRE PROPIO NO CUENTA (19-12-2026): «Szemerédi» y «Carathéodory» la
#: llevan también en inglés, y «Prove Szemerédi's regularity lemma» se tomaba por español
#: y se «traducía» de inglés a inglés. Cuenta en una palabra que empieza en minúscula.
_ES_FUERTE = re.compile(
    r"[¿¡]|(?-i:(?<!\w)(?=[a-zñáéíóúü])\w*[ñáéíóú]|^\W*[ÁÍÓÚ])"
    r"|\b(?:demuestra|demostrar|demuestre|prueba|probar|pruebe|calcula"
    r"|calcular|calcule|encuentra|encontrar|halla|hallar|resuelve|resolver"
    r"|cuantos|cuantas|cuales|donde|entonces|numero|numeros|grupo|grupos"
    r"|anillo|cuerpo|conjunto|conjuntos|funcion|ecuacion|teorema|dado|dada"
    r"|sea|sean|siendo|tambien|ademas|raiz|suma|resta|producto)\b", re.I)

#: DEBILES: aparecen sueltas en textos ingleses —`no`, `si`, `a`, `la`— así que
#: hacen falta dos DISTINTAS para que cuenten.
_ES_DEBIL = re.compile(
    r"\b(?:el|la|los|las|un|una|unos|unas|del|que|para|con|por|sin|es|son"
    r"|todo|toda|todos|todas|si|no|al|se|su|sus|mas|menos|de|y|o)\b", re.I)

_CACHE = None
_INTENTADO = False


def es_espanol(texto: str, minimo_debiles: int = 2) -> bool:
    """¿Trae este texto señales de castellano?

    Una señal FUERTE basta: no existen en inglés. De las débiles hacen falta
    dos distintas, porque `no`, `si`, `a` y `la` aparecen sueltas en textos
    ingleses y traducir de inglés a inglés estropea más de lo que arregla.

    Se mira el texto SIN la notación: `$\\sin x$` trae una «sin» que no es la
    preposición, y ese mismo choque es el que hace que el traductor convierta
    `\\sin x` en `\\without x` si no se protege.
    """
    limpio = NOTACION.sub(" ", texto or "")
    if _ES_FUERTE.search(limpio):
        return True
    debiles = set(m.group(0).lower() for m in _ES_DEBIL.finditer(limpio))
    return len(debiles) >= minimo_debiles


def _cargar():
    global _CACHE, _INTENTADO
    if _INTENTADO:
        return _CACHE
    _INTENTADO = True
    try:
        from transformers import MarianMTModel, MarianTokenizer
        tok = MarianTokenizer.from_pretrained(MODELO)
        mod = MarianMTModel.from_pretrained(MODELO)
        mod.eval()
        _CACHE = (tok, mod)
    except Exception as exc:                      # noqa: BLE001
        # Sin traductor el sistema funciona como antes: peor en español.
        logger.info("traductor es→en no disponible: %s", exc)
        _CACHE = None
    return _CACHE


#: Los apellidos con que Mathlib nombra sus resultados («Lagrange's theorem»),
#: sacados de su fuente por `scripts/eponimos_de_mathlib.py`.
_EPONIMOS: Optional[dict] = None
#: Lo que deja claro que la palabra que sigue es un apellido: «teorema DE
#: lagranje», «bolzano Y weierstrass», «cauchy-schwarz».
_ANTES_DE_APELLIDO = {"de", "del", "y", "e", "-"}
_PALABRA = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+|-")


def _plano(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", (s or "").lower())
                   if not unicodedata.combining(c))


def _eponimos() -> dict:
    """apellido en minuscula y sin acentos -> como lo escribe Mathlib."""
    global _EPONIMOS
    if _EPONIMOS is None:
        _EPONIMOS = {}
        try:
            import json
            from nucleo.rutas import dato
            d = json.load(open(dato("eponimos_mathlib.json"), encoding="utf-8"))
            veces = d.get("apariciones", {})
            # `Bezout` y `Bézout` son el mismo: manda la forma mas usada
            for e in sorted(d.get("eponimos", []), key=lambda x: -veces.get(x, 0)):
                _EPONIMOS.setdefault(_plano(e), e)
        except Exception as exc:                  # noqa: BLE001
            logger.debug("sin lista de apellidos: %s", exc)
    return _EPONIMOS


def _a_un_cambio(a: str, b: str) -> bool:
    """¿Difieren `a` y `b` en una edicion como mucho: una letra cambiada, una
    de mas, una de menos o dos vecinas cruzadas?"""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    i = 0
    while i < min(la, lb) and a[i] == b[i]:
        i += 1
    if la == lb:
        return (a[i + 1:] == b[i + 1:]
                or (i + 1 < la and a[i] == b[i + 1] and a[i + 1] == b[i]
                    and a[i + 2:] == b[i + 2:]))
    return a[i + 1:] == b[i:] if la > lb else a[i:] == b[i + 1:]


_VOCABULARIO: Optional[frozenset] = None


def _vocabulario() -> frozenset:
    """Las palabras ENTERAS que conoce el traductor, sin acentos."""
    global _VOCABULARIO
    if _VOCABULARIO is None:
        try:
            import json
            voc = json.load(open(os.path.join(MODELO, "vocab.json"), encoding="utf-8"))
            _VOCABULARIO = frozenset(_plano(k[1:]) for k in voc if k.startswith("▁"))
        except Exception as exc:                  # noqa: BLE001
            logger.debug("sin vocabulario del traductor: %s", exc)
            _VOCABULARIO = frozenset()
    return _VOCABULARIO


def apellido(palabra: str, anterior: str = "") -> str:
    """El apellido de Mathlib que nombra esta palabra, escrito como en Mathlib,
    o "" si no nombra ninguno.

    SOLO CON CONTEXTO: con mayuscula, o detras de «de», «del», «y» o un guion.
    Sin el, «si descartes un caso» se leeria como Descartes.

    LA ERRATA SOLO EN LO QUE EL TRADUCTOR NO CONOCE. A una edicion,
    «lagranje» es Lagrange y «bolsano» es Bolzano; pero medido sobre las
    28 819 palabras enteras del vocabulario del traductor, la misma regla
    cambiaba 90 palabras de verdad: «cambio de bases» por Bayes, «curvas de
    nivel» por Niven, «teoría de haces» por Hales. Esas el traductor las
    conoce; las erratas, no. Sin vocabulario, solo coincidencias exactas.
    """
    if not palabra or not (palabra[:1].isupper()
                           or (anterior or "").lower() in _ANTES_DE_APELLIDO):
        return ""
    ep = _eponimos()
    p = _plano(palabra)
    if p in ep:
        return ep[p]
    vocabulario = _vocabulario()
    if len(p) < 5 or not vocabulario or p in vocabulario:
        return ""
    for plano, canon in ep.items():
        if plano[:1] == p[:1] and len(plano) >= 5 and _a_un_cambio(p, plano):
            return canon
    return ""


def proteger(texto: str) -> tuple[str, list[str]]:
    """Saca la notación y los apellidos y deja marcas en su sitio.

    LOS APELLIDOS SE PROTEGEN COMO LA NOTACION. El traductor los traduce como
    palabras si llegan en minuscula o mal escritos —«lagranje» -> «the farm»,
    «rolle» -> «role», «bolsano» -> «bagan» (18-10-2026)— y con la consulta
    destrozada el modelo contesto el teorema chino del resto. Vuelven ESCRITOS
    COMO EN MATHLIB, no como los tecleo el alumno.
    """
    piezas: list[str] = []

    def guarda(m):
        piezas.append(m.group(0))
        return " " + (_MARCA % (len(piezas) - 1)) + " "

    # LOS NOMBRES DE TEOREMAS, ANTES QUE NADA, Y VUELVEN EN INGLES. «Demuestra
    # el teorema chino del resto» salia «Shows the Chinese theorem of the
    # rest», y con eso ni el grafo ni los mapas de Mathlib reconocian nada
    # (23-10-2026). Los nombres en español de los teoremas de `1000.yaml`
    # vienen de Wikidata (`nucleo.lean.mapas`). Van primero para que el
    # apellido de dentro —«de Banach»— no se proteja dos veces.
    try:
        from nucleo.lean.mapas import teoremas_en_espanol, titulo_en_ingles
        patron = teoremas_en_espanol()[0]
    except Exception:                                          # noqa: BLE001
        patron = None
    if patron is not None:
        def nombra(m):
            titulo = titulo_en_ingles(m.group(0))
            if not titulo:
                return m.group(0)
            piezas.append(titulo)
            return " " + (_MARCA % (len(piezas) - 1)) + " "
        texto = patron.sub(nombra, texto or "")

    texto = NOTACION.sub(guarda, texto or "")
    trozos, desde, anterior = [], 0, ""
    for m in _PALABRA.finditer(texto):
        canon = "" if m.group(0) == "-" else apellido(m.group(0), anterior)
        if canon:
            piezas.append(canon)
            trozos.append(texto[desde:m.start()] + _MARCA % (len(piezas) - 1))
            desde = m.end()
        anterior = m.group(0)
    return "".join(trozos) + texto[desde:], piezas


def restaurar(texto: str, piezas: list[str]) -> str:
    """Devuelve la notación a su sitio. Lo que falte se añade al final.

    Un traductor puede PERDER una marca. Perder notación en silencio sería
    peor que no traducir, así que lo que no vuelva se pega detrás: el
    emparejador y el LLM lo siguen viendo.
    """
    vistas = set()

    def pon(m):
        i = int(m.group(1))
        vistas.add(i)
        return piezas[i] if 0 <= i < len(piezas) else ""

    fuera = _MARCA_RE.sub(pon, texto)
    fuera = _RESTO_RE.sub("", fuera)   # restos de marca rota
    perdidas = [p for i, p in enumerate(piezas) if i not in vistas]
    if perdidas:
        fuera = fuera.rstrip() + " " + " ".join(perdidas)
    return re.sub(r"\s{2,}", " ", fuera).strip()


def traducir(texto: str) -> Optional[str]:
    """El texto en inglés, o None si no hay traductor."""
    m = _cargar()
    if not m or not (texto or "").strip():
        return None
    tok, mod = m
    protegido, piezas = proteger(texto)
    try:
        import torch
        lote = tok([protegido], return_tensors="pt", padding=True,
                   truncation=True, max_length=512)
        with torch.no_grad():
            salida = mod.generate(**lote, max_new_tokens=256, num_beams=4)
        crudo = tok.batch_decode(salida, skip_special_tokens=True)[0]
    except Exception as exc:                      # noqa: BLE001
        logger.debug("traducción falló: %s", exc)
        return None
    return restaurar(crudo, piezas)


def al_ingles(texto: str) -> tuple[str, bool]:
    """El texto listo para el resto del sistema, y si se tradujo.

    Si ya viene en inglés pasa directo: traducir de inglés a inglés sólo mete
    ruido. Si no hay traductor, también pasa directo — peor, pero igual que
    antes de que esto existiera.
    """
    if not es_espanol(texto):
        return texto, False
    fuera = traducir(texto)
    if not fuera:
        return texto, False
    return fuera, True


def _vale_como_traduccion(original: str, fuera: str) -> bool:
    """¿Es una traducción y no otra cosa? Un modelo puede contestar la pregunta en vez de
    traducirla, dejarla en español o devolver el texto de la demo."""
    return bool(fuera) and not es_espanol(fuera) \
        and ("```" not in fuera or "```" in (original or "")) \
        and len(fuera) <= 3 * len(original) + 80


def _lo_que_no_volvio(original: str, fuera: str) -> list[str]:
    """Las fórmulas delimitadas del original que la traducción no trae (sin mirar espacios)."""
    plano = re.sub(r"\s+", "", fuera)
    return [m.group(0) for m in NOTACION.finditer(original or "")
            if m.group(0).startswith(("$", "\\[", "\\("))
            and re.sub(r"\s+", "", m.group(0)).strip("$") not in plano]


async def al_ingles_con(llm, texto: str) -> tuple[str, str]:
    """(el texto en inglés, quién lo tradujo): el modelo de `llm` o, si no hay o falla, el
    local. "" si no se tradujo: ya venía en inglés, o no hay con qué.

    LA NOTACIÓN NO SE SACA: un modelo de lenguaje distingue `\\sin` de «sin». Lo que se
    comprueba es que vuelva; la fórmula que falte se añade detrás, como en `restaurar`.

    CON UN ARCHIVO CARGADO el modelo traduce la PREGUNTA; el archivo, el local, que no cuesta.
    Iba todo en la llamada, se pagaba y se tiraba siempre (traía ```; 19-12-2026)."""
    from nucleo.peticion import ANTES_EN_EL_ARCHIVO, TRAS_EL_ARCHIVO
    archivo, marca, pregunta = (texto or "").rpartition(TRAS_EL_ARCHIVO)
    if marca:
        # se busca por el enunciado, no por las páginas que lleva delante (28-12-2026)
        archivo = archivo.split(ANTES_EN_EL_ARCHIVO)[0]
        en_ingles, quien = await al_ingles_con(llm, pregunta.strip())
        return "%s%s %s" % (al_ingles(archivo)[0], marca, en_ingles), quien
    if not es_espanol(texto):
        return texto, ""
    if llm is not None and not getattr(llm, "is_demo", False):
        try:
            r = await llm.generate(PEDIR_TRADUCCION.format(texto=texto),
                                   system=SISTEMA_TRADUCTOR, sin_historial=True)
            fuera = (getattr(r, "content", "") or "").strip()
            if _vale_como_traduccion(texto, fuera):
                faltan = _lo_que_no_volvio(texto, fuera)
                return (" ".join([fuera] + faltan),
                        getattr(getattr(llm, "config", None), "model", "") or "modelo")
            logger.info("la traducción del modelo no vale; traduce el local")
        except Exception as exc:                  # noqa: BLE001
            logger.info("el modelo no pudo traducir (%s); traduce el local",
                        type(exc).__name__)
    fuera, traducida = al_ingles(texto)
    return fuera, LOCAL if traducida else ""


def disponible() -> bool:
    return _cargar() is not None
