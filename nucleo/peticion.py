# -*- coding: utf-8 -*-
"""Qué pide la consulta: demostrar, enunciar, definir, una prueba visual o revisar un texto.

POR QUÉ ES UN MÓDULO (19-12-2026)
---------------------------------
Eran cuatro listas de palabras dentro de `core._math_via_lean`, casi todas en español, y
desde que la consulta se traduce al entrar (03-09-2026) se miraban sobre la TRADUCCIÓN al
inglés. Medido con 40 peticiones de alumno: sobre lo que escribió la persona aciertan 39;
sobre la traducción, 21 —ninguna de las 7 de «enuncia…» ni de las 5 de «demostración
visual»—. Es la misma clase de fallo que la puerta a Lean (`_es_consulta_matematica`): se
le preguntaba a la traducción algo que solo sabe el original.

LA REGLA: qué se pide se lee en lo que ESCRIBIÓ LA PERSONA. La traducción es para buscar en
índices ingleses.

UNA ORDEN DE DEMOSTRAR MANDA. «Define f_n … Demuestra que la sucesión converge» casa con dos
señales; con listas sueltas ganaba la primera que se mirara, y 5 de las 394 consultas del
banco (todas piden demostrar) iban por el camino de las definiciones, cuyo prompt prohíbe
escribir una prueba.

«QUÉ ES» NO ES «QUE ES». «Un espacio que es la unión de…» no pregunta nada. Con tilde, o
abriendo la frase, pregunta; sin tilde y en medio, no.

Lo que decide se devuelve también, con las palabras de la persona, para poder enseñárselo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from nucleo.texto import normalizar

DEMOSTRAR, ENUNCIAR, DEFINIR = "demostrar", "enunciar", "definir"
VISUAL, REVISAR = "visual", "revisar"


@dataclass(frozen=True)
class Peticion:
    """Lo que se pide y las palabras que lo dicen ("" si nada lo dice: se demuestra)."""
    clase: str = DEMOSTRAR
    por: str = ""


#: un resultado con nombre: de él se quiere el ENUNCIADO, no una definición
_RESULTADO = (r"(?:teoremas?|lemas?|proposicion(?:es)?|corolarios?|desigualdad|identidad|principio|"
              r"criterio|regla|formula|conjetura|theorem|lemma|inequality|identity|principle|"
              r"conjecture)")
_REVISAR = re.compile(
    r"\b(?:encuentra|encuentre|busca|busque|se[nñ]ala|se[nñ]ale|identifica|identifique|detecta|"
    r"detecte|corrige|corrija)\s+(?:(?:todos|los|las|el|mis|sus|posibles)\s+){0,2}"
    r"(?:errores|error|fallos|fallo|problemas)\b"
    r"|\b(?:errores|fallos) que encuentres\b|\bque (?:errores|fallos) (?:tiene|hay|ves)\b"
    r"|\brevisa(?:me)? (?:el|la|este|esta|mi) (?:documento|paper|archivo|articulo|texto|"
    r"demostracion|prueba)\b"
    r"|\bfind (?:the |any )?(?:errors|mistakes)\b|\breview this (?:paper|document|proof)\b"
    r"|\bwhat (?:errors|mistakes)\b")
_VISUAL = re.compile(
    r"\b(?:demostracion|prueba) (?:geometrica|visual)\b|\bprueba sin palabras\b"
    r"|\bcomo lo haria euclides\b|\bal estilo (?:de )?euclides\b|\bgeometricamente como\b"
    r"|\b(?:geometric|visual) proof\b|\bproof without words\b")
#: una orden: gana a «define…» y a «enuncia…» («Enuncia y demuestra el teorema de…»)
_ORDEN = re.compile(
    r"\b(?:demuestra|demuestre|demuestren|demuestrame|demuestralo|demuestrese|demostrad|"
    r"demostremos|pruebalo|pruebese)\b"
    r"|\b(?:prueba|pruebe|muestra|muestre|comprueba|compruebe|verifica|verifique|justifica|"
    r"justifique|deduce|deduzca|concluye|concluya) que\b"
    r"|\b(?:prueba|pruebe) (?:el|la|los|las) " + _RESULTADO + r"\b"
    r"|\b(?:prove|show that|verify that|deduce that)\b")
#: el infinitivo: pide demostrar si no está dentro de una pregunta («¿qué significa
#: demostrar por inducción?»)
_INFINITIVO = re.compile(r"\b(?:demostrar|probar|mostrar que|comprobar que|verificar que)\b")
_ENUNCIAR = re.compile(
    r"\benunci(?:a|e|ar|ame|ad)\b|\benunciado (?:de|del)\b"
    r"|\bque (?:dice|establece|afirma|asegura) (?:el|la|los|las) " + _RESULTADO + r"\b"
    r"|\bstate (?:the|a)\b|\bwhat does .{0,60}\b(?:say|state|assert)\b")
#: sin tilde, la pregunta tiene que abrir la frase (o venir tras «dime», «explícame»…)
_ABRE = (r"(?:^|[¿?¡!.:;\n]\s*|\b(?:hola|dime|di|explica|explicame|explique|expliqueme|sabes|saber|"
         r"entiendo|entender|decir|decirme|pregunto),?\s+)")
_DEFINIR = re.compile(
    _ABRE + r"(?:que (?:es|son|significa|quiere decir)\b|defin(?:e|a|ir|eme)\b|"
            r"descri(?:be|ba|bir|beme)\b)"
    r"|\bdefinicion (?:de|del|formal|precisa)\b|\bdescripcion (?:de|del)\b|\bconcepto de\b"
    r"|\bcomo (?:funciona|funcionan|se define|se definen)\b"
    r"|\bwhat(?:'s| is| are)\b|\bdefinition of\b|\bexplain what\b|\bhow does\b.{0,60}\bwork\b"
    r"|\bwhat does\b.{0,80}\bmean\b")
_CON_TILDE = re.compile(r"\bqué\s+(?:es|son|significa|quiere decir)\b")
_EXPLICAR = re.compile(r"\bexpli(?:ca|came|que|queme|car)\b")
#: lo que el chat pone alrededor de la pregunta cuando hay un archivo cargado (`app.py`)
TRAS_EL_ARCHIVO = "Pregunta del usuario sobre ese archivo:"


#: el saludo, la despedida o las gracias que abren un mensaje
_CORTESIA = re.compile(
    r"^[\s¡!¿?.,;:…-]*(?:hola(?:\s+a\s+tod[oa]s)?|buen[oa]s?\s+(?:d[ií]as?|tardes?|noches?)|buenas|"
    r"hey|oye|saludos|(?:muchas\s+|mil\s+)?gracias(?:\s+por\s+[^.,;:!?\n]*)?|adi[oó]s|chao|"
    r"hasta\s+(?:luego|pronto|ma[nñ]ana|la\s+vista)|qu[eé]\s+tal(?:\s+est[aá]s?)?|"
    r"c[oó]mo\s+est[aá]s?|por\s+favor|hi|hello|good\s+(?:morning|afternoon|evening)|"
    r"thanks|thank\s+you|bye|please)(?!\w)", re.I)


def sin_cortesia(texto: str) -> str:
    """El mensaje sin el saludo ni las gracias del principio; "" si no había más.

    POR QUÉ (27-12-2026). La puerta a Lean contestaba «no es matemática» a todo lo
    que EMPEZARA por «hola», «buenos», «gracias» o «hasta», sin mirar el resto:
    «Buenos días, demuestra que la raíz de 2 es irracional» recibía prosa sin
    verificar. De diez consultas con saludo, cinco no llegaban a Lean."""
    t = (texto or "").strip()
    while True:
        m = _CORTESIA.match(t)
        if not m:
            return t
        t = t[m.end():].lstrip(" \t\n.,;:!¡…-")


def lo_que_pregunta(texto: str) -> str:
    """Solo la petición: sin el archivo adjunto ni los bloques de código."""
    t = texto or ""
    if TRAS_EL_ARCHIVO in t:
        t = t.rsplit(TRAS_EL_ARCHIVO, 1)[1]
    return re.sub(r"```.*?```", " ", t, flags=re.S).strip()


def _en_sus_palabras(texto: str, m) -> str:
    """El trozo tal como lo escribió la persona. `normalizar` quita tildes sin cambiar la
    longitud salvo en letras raras: si no encaja, va la forma normalizada."""
    limpio = m.group(0).strip(" \n\t¿?¡!.:;,")
    crudo = texto[m.start():m.end()].strip(" \n\t¿?¡!.:;,")
    return crudo if normalizar(crudo) == limpio else limpio


def que_pide(texto: str) -> Peticion:
    """Qué pide este texto, leído en lo que escribió la persona. Por defecto, demostrar."""
    pregunta = lo_que_pregunta(texto)
    t = normalizar(pregunta)

    def es(patron):
        m = patron.search(t)
        return _en_sus_palabras(pregunta, m) if m else ""

    por = es(_REVISAR)
    if por:
        return Peticion(REVISAR, por)
    por = es(_VISUAL)
    if por:
        return Peticion(VISUAL, por)
    por = es(_ORDEN)
    if por:
        return Peticion(DEMOSTRAR, por)
    por = es(_ENUNCIAR)
    if por:
        return Peticion(ENUNCIAR, por)
    tilde = _CON_TILDE.search(pregunta.lower())
    por = tilde.group(0) if tilde else es(_DEFINIR)
    if por:
        # «¿Qué es el teorema de Pitágoras?» pregunta por un enunciado
        detras = t[t.find(normalizar(por)) + len(por):][:40]
        if re.match(r"\s*(?:el|la|los|las|un|una|the|a)?\s*" + _RESULTADO + r"\b", detras):
            return Peticion(ENUNCIAR, por)
        return Peticion(DEFINIR, por)
    por = es(_INFINITIVO)
    if por:
        return Peticion(DEMOSTRAR, por)
    por = es(_EXPLICAR)
    if por and not re.search(r"\b" + _RESULTADO + r"\b", t):
        return Peticion(DEFINIR, por)          # «explícame los grupos cociente»
    return Peticion()
