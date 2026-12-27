# -*- coding: utf-8 -*-
"""Los enunciados matemáticos de un documento, para demostrarlos uno a uno en Lean.

POR QUÉ EXISTE (17-11-2026)
---------------------------
El usuario subió al Verificador un paper —«Formalización categórica y dinámica de
la simbiosis micorrízica arbuscular»— y pidió que el sistema se concentre en
DEMOSTRAR sus enunciados matemáticos: primero formalizarlos bien en Lean, con sus
hipótesis, y después probarlos. No pasaba, por cuatro motivos:

  · el Verificador mandaba los primeros 3 000 caracteres (8 000 como mucho) de
    un documento de 30 000: título, resumen e índice, ninguna definición;
  · en un PDF no buscaba enunciados (solo `\\begin{theorem}` en un .tex);
  · pedía «el enunciado principal» y lo metía por el camino del chat, que
    escribe UN bloque de Lean;
  · instrucciones y documento iban juntos por el traductor local, hecho para
    frases cortas.

LO QUE HACE
-----------
1. `extraer`: UNA llamada al modelo lee el documento entero y devuelve sus
   enunciados matemáticos, cada uno AUTOCONTENIDO —con sus hipótesis y las
   definiciones que necesita dentro—, porque se verificará solo. De una
   definición se saca lo que la hace estar bien definida o lo que el texto
   afirma de ella. Lo que depende de nociones sin definir se marca como no
   formalizable, con su motivo.
2. Cada enunciado marcado pasa por `Nucleo.demostrar`: el camino del chat
   —formalizar, Lean, reparación, Mathlib entero, cascada, ocho veredictos y
   lo que usó Lean— sin historial.

Lo que el modelo dice del documento es una lectura: el veredicto de cada
enunciado lo da Lean, y la cita del documento va al lado para que se vea si el
enunciado formalizado es el del texto.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Optional

#: lo que se le da a leer al modelo: unas 15 000 palabras, de sobra para un paper
LIMITE_DE_CARACTERES = 60_000
#: cuántos enunciados, como mucho; los más importantes primero
MAXIMO_DE_ENUNCIADOS = 12

#: QUIÉN HACE QUÉ, PARA EL ALUMNO (06-12-2026, la explicabilidad en el PDF): (qué,
#: quién, cómo, llamadas al modelo). Va aquí, al lado del proceso que describe; lo
#: pinta el resumen del PDF del documento (`informe_pdf.ResumenDelDocumento`).
ETAPAS_EN_PALABRAS = (
    ("Sacar los enunciados del documento", "el modelo",
     "lee el documento (hasta %d caracteres) y da hasta %d enunciados, cada uno con sus "
     "hipótesis y las definiciones que necesita, para que se pueda comprobar solo. Si "
     "añade una hipótesis que el texto no escribe, lo dice en su nota; lo que depende de "
     "nociones sin definir lo marca como no formalizable"
     % (LIMITE_DE_CARACTERES, MAXIMO_DE_ENUNCIADOS),
     "1 llamada"),
    ("Elegir cuáles demostrar", "tú", "en la página", "no"),
    ("Pasar cada enunciado al inglés, para buscar", "el modelo",
     "los nombres de Mathlib están en inglés. Lo que se formaliza es el enunciado en "
     "español, no su traducción. Sin clave, o si falla, traduce un programa local",
     "1 llamada corta por enunciado"),
    ("Formalizar y demostrar cada uno", "el modelo y Lean",
     "el camino de una pregunta del chat: el modelo escribe el enunciado y la prueba en "
     "Lean, Lean los comprueba y, si los rechaza, el modelo repara con el error de Lean y "
     "unas tácticas automáticas intentan cerrar los huecos. Sin historial y sin llenar "
     "huecos del grafo",
     "las que haga falta; se cuentan abajo"),
    ("Comparar el enunciado formal con el del documento", "nadie: tú",
     "por eso cada informe pone la cita del documento al lado", "no"),
    ("Llevar lo que usó Lean al grafo y a Mathlib", "reglas fijas", "dos reglas exactas",
     "no"),
)

TIPOS = ("teorema", "proposición", "lema", "corolario", "definición", "afirmación",
         "ecuación")

PROMPT_EXTRAER = """Vas a preparar un documento para que un asistente de pruebas (Lean 4 con \
Mathlib) compruebe sus enunciados matemáticos.

Saca del documento sus ENUNCIADOS MATEMÁTICOS: lo que el texto afirma o define y se \
puede comprobar con matemáticas. Para cada uno da:

- "tipo": uno de {tipos}. «afirmación» es algo que el texto da por cierto sin llamarlo \
teorema.
- "donde": dónde está (por ejemplo "Definición 3.1" o "§4.2, ecuación (1c)").
- "cita": el trozo del documento, copiado tal cual, de no más de 300 caracteres.
- "enunciado": la afirmación que hay que DEMOSTRAR, en español, completa y \
AUTOCONTENIDA: con todas sus hipótesis escritas (qué es cada objeto, sus tipos, signos y \
dominios) y con las definiciones que necesita copiadas dentro, porque se va a verificar \
sola, sin el resto del documento. Para una definición, el enunciado es lo que la hace \
estar bien definida o lo que el texto afirma de ella (que es una categoría, que es un \
funtor, que una aplicación selecciona algo, que una variable se queda en un intervalo).
- "formalizable": true si se puede escribir en Lean con Mathlib; false si depende de \
nociones que el texto deja sin definir.
- "nota": si no es formalizable, por qué; si tuviste que añadir una hipótesis que el \
texto no escribe, cuál.

Reglas:
- No inventes hipótesis que el texto no permita. Si una afirmación solo es cierta con \
una hipótesis que el texto no dice, escríbela en el enunciado y dilo en "nota".
- Nada de afirmaciones biológicas, empíricas, históricas o de opinión.
- No resumas el documento ni repitas el mismo enunciado.
- Como mucho {maximo} enunciados, los más importantes primero.

Devuelve SOLO un JSON: una lista de objetos con las claves "tipo", "donde", "cita", \
"enunciado", "formalizable" y "nota". Nada antes ni después.

--- DOCUMENTO ({nombre}) ---
{texto}
--- FIN DEL DOCUMENTO ---"""

SISTEMA_EXTRAER = ("Eres un matemático riguroso. Separas lo que un texto afirma de "
                   "matemáticas de lo que solo cuenta, y escribes cada enunciado de modo "
                   "que se pueda comprobar solo. Respondes solo con JSON válido.")


@dataclass
class Enunciado:
    numero: int
    tipo: str
    donde: str
    cita: str
    enunciado: str
    formalizable: bool = True
    nota: str = ""

    def a_dict(self) -> dict:
        return asdict(self)


@dataclass
class Lectura:
    """Lo que salió de leer el documento."""
    enunciados: list = field(default_factory=list)
    #: caracteres del documento que se le dieron al modelo, y los que tenía
    leidos: int = 0
    total: int = 0
    #: el gasto medido de la llamada (`nucleo/llm/contador.py::Gasto.a_dict`)
    gasto: dict = field(default_factory=dict)
    #: si la respuesta del modelo no se pudo leer, por qué
    error: str = ""

    def a_dict(self) -> dict:
        return {"enunciados": [e.a_dict() for e in self.enunciados], "leidos": self.leidos,
                "total": self.total, "gasto": self.gasto, "error": self.error}


def prompt_de_extraccion(texto: str, nombre: str = "documento") -> tuple:
    """(el prompt, cuántos caracteres del documento entran)."""
    recorte = (texto or "")[:LIMITE_DE_CARACTERES]
    return (PROMPT_EXTRAER.format(tipos=", ".join('"%s"' % t for t in TIPOS),
                                  maximo=MAXIMO_DE_ENUNCIADOS, nombre=nombre or "documento",
                                  texto=recorte),
            len(recorte))


def _la_lista(respuesta: str):
    """La lista JSON de la respuesta del modelo: dentro de ```json … ``` o suelta."""
    t = (respuesta or "").strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    if not t.startswith("["):
        i, j = t.find("["), t.rfind("]")
        if i < 0 or j <= i:
            raise ValueError("la respuesta no trae una lista JSON")
        t = t[i:j + 1]
    datos = json.loads(t)
    if isinstance(datos, dict):
        datos = datos.get("enunciados") or []
    if not isinstance(datos, list):
        raise ValueError("el JSON no es una lista")
    return datos


def leer_respuesta(respuesta: str) -> list:
    """Los enunciados de la respuesta del modelo, limpios. Los que no traen
    enunciado se descartan; los repetidos, también."""
    fuera, vistos = [], set()
    for d in _la_lista(respuesta):
        if not isinstance(d, dict):
            continue
        texto = " ".join(str(d.get("enunciado") or "").split())
        if not texto or texto.lower() in vistos:
            continue
        vistos.add(texto.lower())
        tipo = str(d.get("tipo") or "afirmación").strip().lower()
        formalizable = d.get("formalizable", True)
        if isinstance(formalizable, str):
            formalizable = formalizable.strip().lower() not in ("false", "no", "0")
        fuera.append(Enunciado(
            numero=len(fuera) + 1,
            tipo=tipo if tipo in TIPOS else "afirmación",
            donde=" ".join(str(d.get("donde") or "").split())[:80],
            cita=" ".join(str(d.get("cita") or "").split())[:400],
            enunciado=texto,
            formalizable=bool(formalizable),
            nota=" ".join(str(d.get("nota") or "").split())[:400]))
        if len(fuera) >= MAXIMO_DE_ENUNCIADOS:
            break
    return fuera


async def extraer(nucleo, texto: str, nombre: str = "documento") -> Lectura:
    """UNA llamada al modelo: los enunciados matemáticos del documento entero."""
    from nucleo.llm.contador import gasto_de_la_consulta
    prompt, leidos = prompt_de_extraccion(texto, nombre)
    lectura = Lectura(leidos=leidos, total=len(texto or ""))
    if not getattr(nucleo, "_initialized", True):
        await nucleo.initialize()
    from nucleo.revisor.lectura import paciencia
    paciencia(nucleo)
    with gasto_de_la_consulta() as gasto:
        respuesta = await nucleo._llm.generate(prompt, system=SISTEMA_EXTRAER,
                                               sin_historial=True)
    lectura.gasto = gasto.a_dict()
    try:
        lectura.enunciados = leer_respuesta(getattr(respuesta, "content", "") or "")
    except Exception as e:                                       # noqa: BLE001
        lectura.error = "no se pudo leer la lista de enunciados: %s" % e
    return lectura


def extraer_sync(nucleo, texto: str, nombre: str = "documento") -> Lectura:
    """`extraer`, para Streamlit."""
    return nucleo._en_un_hilo(lambda: extraer(nucleo, texto, nombre))


def resultado_de(enunciado: Enunciado, respuesta) -> dict:
    """Lo que se guarda y se enseña de un enunciado ya pasado por Lean."""
    md = getattr(respuesta, "metadata", None) or {}
    return {"enunciado": enunciado.a_dict(),
            "veredicto": md.get("verification_status", ""),
            "contenido": getattr(respuesta, "content", "") or "",
            "explic": md.get("explicabilidad") or {},
            "gasto": md.get("gasto") or {},
            "area": md.get("area", "")}


def gasto_total(gastos) -> dict:
    """La suma de varios gastos medidos, con la misma forma que cada uno."""
    total = {"medido": True, "llamadas": 0, "entrada": 0, "salida": 0, "dolares": 0.0,
             "modelos": {}, "compilados": 0, "segundos_lean": 0.0}
    for g in gastos:
        for tramo in (g or {}, (g or {}).get("despues") or {}):
            if not tramo:
                continue
            for k in ("llamadas", "entrada", "salida", "compilados"):
                total[k] += int(tramo.get(k) or 0)
            for k in ("dolares", "segundos_lean"):
                total[k] += float(tramo.get(k) or 0.0)
            for m, n in (tramo.get("modelos") or {}).items():
                total["modelos"][m] = total["modelos"].get(m, 0) + n
    return total
