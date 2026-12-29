# -*- coding: utf-8 -*-
"""Qué pide la consulta: demostrar, enunciar, definir, una prueba visual, revisar un texto
o conversar (una pista, una duda sobre un paso, comparar, preguntar por un documento).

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

NO TODO ES UN TEOREMA (28-12-2026). «Dame una pista para…», «¿qué diferencia hay entre…?»,
«no entiendo el paso 3» o «¿de qué trata?» acababan en Lean, que escribía y comprobaba un
teorema que nadie había pedido. Ahora se conversa, y se dice que Lean no lo comprobó. SIN
ARCHIVO, hace falta una señal clara: ante la duda se formaliza, porque equivocarse al revés
devuelve prosa sin comprobar. CON UN ARCHIVO CARGADO es al contrario: solo una orden clara
(«demuestra el Teorema 3») va a Lean, y lo demás es una pregunta sobre el documento.

Lo que decide se devuelve también, con las palabras de la persona, para poder enseñárselo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from nucleo.texto import normalizar

DEMOSTRAR, ENUNCIAR, DEFINIR = "demostrar", "enunciar", "definir"
VISUAL, REVISAR = "visual", "revisar"
#: lo que se contesta conversando, sin Lean (`nucleo/conversacion.py`)
SISTEMA, PISTA, PASO, CONVERSAR = "sistema", "pista", "paso", "conversar"
CONVERSACION = frozenset({SISTEMA, PISTA, PASO, CONVERSAR})


@dataclass(frozen=True)
class Peticion:
    """Lo que se pide y las palabras que lo dicen ("" si nada lo dice: se demuestra)."""
    clase: str = DEMOSTRAR
    por: str = ""


#: un resultado con nombre: de él se quiere el ENUNCIADO, no una definición
_RESULTADO = (r"(?:teoremas?|lemas?|proposicion(?:es)?|corolarios?|desigualdad|identidad|principio|"
              r"criterio|regla|formula|conjetura|theorem|lemma|inequality|identity|principle|"
              r"conjecture)")
#: lo que se le puede pedir que revise
_LO_ESCRITO = (r"(?:demostracion(?:es)?|pruebas?|razonamientos?|argumentos?|solucion(?:es)?|"
               r"(?:teorema|lema|corolario|proposicion) [\w.]+|documento|paper|articulo|texto|archivo)")
_REVISAR = re.compile(
    r"\b(?:encuentra|encuentre|busca|busque|se[nñ]ala|se[nñ]ale|identifica|identifique|detecta|"
    r"detecte|corrige|corrija)\s+(?:(?:todos|los|las|el|mis|sus|posibles)\s+){0,2}"
    r"(?:errores|error|fallos|fallo|problemas)\b"
    r"|\b(?:errores|fallos) que encuentres\b|\bque (?:errores|fallos) (?:tiene|hay|ves)\b"
    r"|\brevisa(?:me)? (?:el|la|este|esta|mi) (?:documento|paper|archivo|articulo|texto|"
    r"demostracion|prueba)\b"
    r"|\bfind (?:the |any )?(?:errors|mistakes)\b|\breview this (?:paper|document|proof)\b"
    r"|\bwhat (?:errors|mistakes)\b"
    # «¿es correcta esta prueba?», «revisa mi razonamiento», «¿ves algún fallo?», «comprueba si
    # el Teorema 5 está bien» (28-12-2026): se escribía una prueba nueva en vez de mirar la suya
    r"|\b(?:es|son|esta|estan) (?:bien|mal|correct[oa]s?|valid[oa]s?)(?: (?:hech|demostrad|probad)[oa]s?)?"
    r" (?:mi|mis|la|las|el|los|esta|estas|este|estos) " + _LO_ESCRITO + r"\b"
    r"|\b(?:revisa|corrige|verifica|comprueba|chec[ak]|chequea|evalua)(?:me|r|rme)? (?:si )?"
    r"(?:mi|mis|la|las|el|los|esta|estas|este|estos) " + _LO_ESCRITO + r"\b"
    r"|\b(?:ves|hay|tiene|encuentras|donde esta) (?:algun |el |un )?(?:error|fallo)\b"
    r"|\b(?:is|are) (?:my|this|the|these) (?:proofs?|solution|argument|reasoning) (?:correct|right|valid)\b"
    r"|\bcheck (?:whether |if )?(?:my|this|the) (?:proofs?|solution|argument|reasoning)\b")
_VISUAL = re.compile(
    r"\b(?:demostracion|prueba) (?:geometrica|visual)\b|\bprueba sin palabras\b"
    r"|\bcomo lo haria euclides\b|\bal estilo (?:de )?euclides\b|\bgeometricamente como\b"
    r"|\b(?:geometric|visual) proof\b|\bproof without words\b")
#: una orden: gana a «define…» y a «enuncia…» («Enuncia y demuestra el teorema de…»)
#: «¿Qué demuestra este artículo?» y «el Teorema 3 demuestra que…» cuentan, no ordenan
_ORDEN = re.compile(
    r"(?<!\bque )(?<!\bcomo )(?<!\bdonde )(?<!\bse )(?<!\bautor )(?<!\barticulo )(?<!\d )\bdemuestra\b"
    r"|\b(?:demuestre|demuestren|demuestrame|demuestralo|demuestrese|demostrad|"
    r"demostremos|pruebalo|pruebese)\b"
    r"|\b(?:prueba|pruebe|muestra|muestre|comprueba|compruebe|verifica|verifique|justifica|"
    r"justifique|deduce|deduzca|concluye|concluya) que\b"
    r"|\b(?:prueba|pruebe) (?:el|la|los|las) " + _RESULTADO + r"\b"
    r"|\b(?:prove|show that|verify that|deduce that)\b"
    r"|\bformaliza(?:r|lo|la|me)?\b"
    r"|\b(?:dame|escribe|haz|quiero|da) (?:una|otra) (?:demostracion|prueba) (?:de|del|en lean|formal)\b")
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

# ── lo que se conversa ───────────────────────────────────────────────────────
#: una pista, y no la prueba: gana a «demuestra» («una pista para demostrar…»). «(Hint: …)» y
#: «Pista:» dentro de un enunciado no piden nada
_PISTA = re.compile(
    r"\b(?:una|alguna|otra) pista\b|\bpistas (?:para|sobre)\b"
    r"|\b(?:dame|dime|necesito|quiero|solo|me das|darme)\s+(?:solo )?(?:una )?(?:idea|ayudita|orientacion) "
    r"(?:para|de como|sobre como)\b|\bpor donde (?:empiez|empez|comien|comenz|se empieza)\w*"
    r"|\bcomo (?:empiez|empez|comien|comenz|arranc)\w*|\borientame\b"
    r"|\bque estrategia (?:segui|sigo|sigue|us)\w*"
    r"|\bsin (?:decirme|darme|dar|decir|que me des|que me digas) (?:la|el|toda la) (?:respuesta|solucion|"
    r"prueba|demostracion|resultado)\b"
    r"|\bno (?:me )?(?:des|digas|escribas|quiero)?\s*(?:la|toda la) (?:respuesta|solucion|prueba|"
    r"demostracion)(?: (?:completa|entera))?\b(?=.{0,60}\b(?:idea|pista|ayuda)\b)"
    r"|\b(?:give me|just|need|want) (?:a |some )?hints?\b|\ba hint (?:to|for|on|about)\b")
_EL_PASO = r"(?:paso|linea|renglon|parte|igualdad|desigualdad)"
_ORDINAL = r"(?:primer|segund|tercer|cuart|quint|sext|ultim|penultim)[oa]?"
#: una duda sobre algo ya dicho: aquí, o en el documento
_DUDA = r"(?:expli\w*|explain|entien\w*|entend\w*|understand|detalla\w*|aclara\w*|repit\w*|por que|why|de donde)"
_PASO = re.compile(
    r"\b" + _DUDA + r"\b.{0,60}\b(?:paso|step) \d+\b|\b(?:paso|step) \d+\b.{0,60}\b" + _DUDA + r"\b"
    r"|\b" + _ORDINAL + r" " + _EL_PASO + r"\b|\b(?:ese|este|esa|esta|el|la) " + _EL_PASO +
    r" (?:anterior|siguiente|donde|en (?:el |la )?que)\b|\ben (?:ese|este|esa|esta) " + _EL_PASO + r"\b"
    r"|\bno (?:entendi|entiendo|comprendo|capto|me queda claro)\b.{0,40}\b(?:dijiste|pusiste|escribiste|"
    r"hiciste|eso|esto|anterior)\b|\bme perdi\b"
    r"|\bde donde (?:sale|salen|sacas|sacaste|aparece|aparecen)\b"
    r"|\bexplica(?:lo|la|melo|mela|me|r)? (?:eso |esto )?(?:otra vez|de nuevo|mas|mejor|de otra (?:forma|manera))\b"
    r"|\bpor que (?:dices|pones|usas|haces|divides|multiplicas|sumas|restas|puedes|tomas|eliges|supones|aplicas)\b"
    r"|\bque usaste\b|\b(?:don't|do not|didn't|did not) (?:understand|follow|get) (?:step|the (?:last|first|"
    r"second|third)|that|what you)\b")
#: comparar dos conceptos. Con cifras no se compara, se calcula: «compara 2^100 y 3^70», «what
#: is the difference between the ages of…» (29 de 12 874 problemas se iban a conversar)
_COMPARAR = re.compile(
    r"\bque (?:diferencias?|relacion|relaciones|semejanzas?|parecidos?) (?:hay|existen?|tienen?|guardan?|ves)\b"
    r"|\bcual(?:es)? (?:es|son|seria) (?:la|las) (?:principal(?:es)? )?(?:diferencias?|semejanzas?) "
    r"(?:principal(?:es)? )?entre\b|^\W*(?:las )?diferencias? (?:principales )?entre\b(?!.*\b(?:es|son|esta)\b)"
    r"|\ben que se (?:diferencian?|distinguen?|parecen?)\b"
    r"|" + _ABRE + r"compara(?:me|r)?\b|\bes lo mismo\b.{1,60}\bque\b"
    r"|\bwhat(?:'s| is| are) the (?:main )?(?:differences?|relationship) between\b")
#: preguntar por qué o para qué, por la historia, por ejercicios, por una opinión o por un
#: resumen
_CONVERSAR = re.compile(
    r"\bventajas? (?:y desventajas |e inconvenientes )?(?:de|del|tiene|tienen)\b"
    r"|" + _ABRE + r"(?:para que (?:sirven?|se usan?|se utilizan?)|que (?:utilidad|aplicaciones|usos) (?:tiene|tienen|hay))\b"
    r"|\bpor que (?:es|son|fue) (?:tan )?(?:importantes?|util|utiles|necesari[oa]s?|famos[oa]s?|relevantes?)\b"
    r"|\bpor que (?:hace falta|hacen falta|se (?:necesitan?|piden?|exigen?|requieren?|llaman?|estudian?))\b"
    r"|\bque (?:pasa|pasaria|ocurre|ocurriria|falla|fallaria) si (?:se )?(?:quit|elimin|omit|no|falta)\w*"
    r"|\b(?:intuicion|motivacion|idea) (?:detras|que hay detras)\b"
    r"|\bcual es la (?:intuicion|motivacion)\b|\b(?:intuition|motivation|idea) behind\b"
    r"|" + _ABRE + r"(?:who (?:proved|discovered|invented|was)|quien(?:es)? (?:demostro|demostraron|probo|probaron|invento|descubrio|formulo|introdujo|fue|fueron))\b"
    r"|\bcuando se (?:demostro|probo|descubrio|invento)\b"
    r"|" + _ABRE + r"(?:cual es |cuentame )?(?:la |un poco de )?historia (?:de|del)\b"
    r"|\bde donde viene (?:el nombre|la palabra|la idea)\b|\bse le ocurrio\b"
    r"|\b(?:ponme|dame|propon|proponme|plantea|planteame|inventa|inventame|inventate|genera|generame|sugiere|"
    r"sugiereme|preparame|hazme|hacer|quiero|necesito|give me|suggest)\s+(?:(?:un|una|unos|unas|algun|algunos|"
    r"varios|mas|otro|otros|dos|tres|cuatro|cinco|diez|\d+|an?|some|three|five)\s+){0,2}(?:ejercicios?|"
    r"problemas?|retos?|examen|examenes|exercises?|problems?)\s+(?:(?:faciles|facil|dificiles|dificil|"
    r"sencillos?|easy|hard)\s+)?(?:de|del|sobre|para|con|about|on|in)\b|\bquiero practicar\b"
    r"|\bque (?:opinas|piensas|opinion|te parece|te parecio)\b|\btu opinion\b|\bwhat do you think\b"
    r"|\bque (?:mejorarias|cambiarias|corregirias|me recomiendas)\b|\brecom(?:ienda|iendas|iendame|endarias)\b"
    r"|\b(?:que|cual) (?:libros?|temas?|curso|cursos) (?:me|deberia|debo|conviene|leer|estudi)\w*"
    r"|\bque (?:debo|deberia|tengo que|necesito|hay que|hace falta) (?:saber|estudiar|leer)\b"
    r"|\b(?:haz|hazme|dame|escribe|quiero|necesito) (?:un|el) resumen\b|" + _ABRE + r"resume(?:me|lo|la)?\b"
    r"|\bde que (?:trata|va|habla)\b|\bsummar(?:ize|ise)\b")
#: preguntas sobre el propio sistema
_SISTEMA = re.compile(
    r"\bque (?:mas )?(?:puedes|sabes|sabe|puede) hacer\b|\bwhat can you do\b|\bhow do (?:you work|i use you)\b"
    r"|\b(?:para que sirve|como funciona|como se usa|que hace) (?:este |esta |el |la |tu )(?:programa|sistema|"
    r"aplicacion|app|herramienta|pagina|asistente|verificador|chat)\b"
    r"|\bcomo (?:te (?:uso|puedo usar|utilizo)|funcionas)\b|^\W*(?:ayuda|help)\W*$"
    r"|\bcuanto (?:me )?(?:cuesta|costaria|cobra|cobras|gasta|gastas|tarda|tardas) (?:en )?(?:usar(?:te)?|"
    r"revisar|verificar|cada (?:consulta|pregunta|revision)|una (?:consulta|pregunta|revision))\b"
    r"|\bque modelos? (?:puedo|se puede|usas|usa|utilizas|admites|hay)\b"
    r"|\bque (?:significa|quiere decir) (?:que (?:salga|ponga|diga) |el sello |lo de )[\"«']?(?:no )?"
    r"(?:verificad[oa]|parcial|refutad[oa]|sin (?:lean|decidir|verificar))"
    r"|\b(?:puedes|podrias|sabes|puede) (?:leer|abrir|recibir|aceptar|procesar|equivocarte|fallar|hablar|"
    r"recordar)\b|\b(?:aceptas|admites|soportas|lees) (?:un|una|unas|unos|mis|las|los|fotos|archivos?|pdf|imagenes)\b"
    r"|\ben que idiomas?\b|\bcuant[oa]s? (?:texto|caracteres|paginas) (?:lees|puedes|aceptas)\b"
    r"|\b(?:si te (?:paso|doy|subo|mando|envio|cargo|adjunto)|dandote|pasandote|subiendote)\b.{0,80}"
    r"\b(?:puedes|podrias|sabes)\b|\bcan you\b.{0,80}\bif i (?:upload|give|send)\b")
#: con un archivo cargado, las formas de pedir una demostración que no son un imperativo. En
#: «¿qué usa para demostrar el Lema 2?» nadie la pide
_QUIERE_DEMOSTRAR = re.compile(
    r"\b(?:puedes|podrias|quiero|intenta|ayudame a|ayudas a|hay que|como)\s+(?:demostrar|probar)\b|"
    r"^\W*(?:demostrar|probar)\b")
_NO_ENTIENDE = re.compile(r"\bno (?:entiendo|entendi|comprendo|veo|me queda claro)\b|\bpor que (?:dice|pone|usa|es "
                          r"inmediato|es trivial|es obvio)\b|\bdon't (?:understand|follow|see)\b")

#: «demuestra todos los teoremas» es del Verificador, que va uno por uno: aquí se dice
_TODOS = re.compile(r"\b(?:tod[oa]s (?:los|las|sus)|cada un[oa] de (?:los|las|sus)|all (?:the|its)?) ?(?:teoremas|"
                    r"enunciados|lemas|resultados|proposiciones|corolarios|demostraciones|pruebas|theorems|"
                    r"statements|results|lemmas|proofs)\b")

# ── una orden sobre el archivo cargado ───────────────────────────────────────
#: Se arma y se vuelve a separar aquí, para enseñar lo que se pidió y lo que se tomó del
#: archivo en vez de todo junto (28-12-2026).
TRAS_EL_ARCHIVO = "Pregunta del usuario sobre ese archivo:"
ANTES_EN_EL_ARCHIVO = "Lo que el archivo dice antes, por si hacen falta sus definiciones y su notación:"
_ENVUELTA = re.compile(
    r"\AEl usuario tiene cargado el archivo `([^`\n]*)`(?:; ([^\n]*))?:\n\n```\n(.*?)\n```\n\n"
    r"(?:%s\n\n```\n(.*?)\n```\n\n)?%s ?(.*)\Z" % (
        re.escape(ANTES_EN_EL_ARCHIVO), re.escape(TRAS_EL_ARCHIVO)), re.S)


def sobre_el_archivo(nombre: str, que: str, tomado: str, pregunta: str, antes: str = "") -> str:
    """La orden, con lo que se toma del archivo (`tomado`) y lo que va delante (`antes`)."""
    def bloque(t):
        return "```\n%s\n```\n\n" % t.strip().replace("```", "~~~")
    return "El usuario tiene cargado el archivo `%s`; %s:\n\n%s%s%s %s" % (
        nombre.replace("`", "'"), que, bloque(tomado),
        ANTES_EN_EL_ARCHIVO + "\n\n" + bloque(antes) if antes.strip() else "",
        TRAS_EL_ARCHIVO, pregunta)


def del_archivo(texto: str) -> dict:
    """Lo que juntó `sobre_el_archivo`; {} si el texto no es de esos."""
    m = _ENVUELTA.match(texto or "")
    return dict(zip(("nombre", "que", "tomado", "antes", "pregunta"),
                    (g or "" for g in m.groups()))) if m else {}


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


def que_pide(texto: str, con_archivo: bool = False) -> Peticion:
    """Qué pide este texto, leído en lo que escribió la persona. Sin nada que lo diga:
    demostrar, o conversar sobre el documento si hay uno cargado (`con_archivo`)."""
    pregunta = lo_que_pregunta(texto)
    # «paso a paso» no es un paso
    t = normalizar(pregunta).replace("paso a paso", "paso_a_paso")

    def es(patron):
        m = patron.search(t)
        return _en_sus_palabras(pregunta, m) if m else ""

    for clase, patron in ((SISTEMA, _SISTEMA), (PISTA, _PISTA), (REVISAR, _REVISAR), (VISUAL, _VISUAL),
                          (DEMOSTRAR, _ORDEN), (PASO, _PASO), (CONVERSAR, _CONVERSAR),
                          (CONVERSAR, _COMPARAR)):
        por = es(patron)
        if por and con_archivo and clase == DEMOSTRAR and es(_TODOS):
            return Peticion(SISTEMA, es(_TODOS))
        if por and not (patron is _COMPARAR and re.search(r"\d", t)):
            return Peticion(clase, por)
    if con_archivo:
        for clase, patron in ((DEMOSTRAR, _QUIERE_DEMOSTRAR), (PASO, _NO_ENTIENDE)):
            por = es(patron)
            if por:
                return Peticion(clase, por)
        return Peticion(CONVERSAR)
    por = es(_ENUNCIAR)
    if por:
        return Peticion(ENUNCIAR, por)
    tilde = _CON_TILDE.search(pregunta.lower())
    por = tilde.group(0) if tilde else es(_DEFINIR)
    # «What is the sum of the first 10 primes?» pide un resultado, no una definición: uno de
    # cada cuatro problemas en inglés iba por el camino que prohíbe demostrar (28-12-2026)
    if por and re.search(r"\bwhat(?:'s| is| are) (?:the|\$?\\?\w*[\d(])", t) and re.search(r"[\d=]", t):
        return Peticion()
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
    # «explícame los grupos cociente»; «explica por qué la suma de los ángulos es 180» pide
    # una prueba, y por el camino de las definiciones no se demuestra nada (28-12-2026)
    if por and not re.search(r"\b(?:%s|(?:por que|why))\b" % _RESULTADO, t):
        return Peticion(DEFINIR, por)
    return Peticion()
