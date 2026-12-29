# -*- coding: utf-8 -*-
"""Revisar una prueba escrita en texto, LaTeX o PDF, de punta a punta (20-11-2026).

    1 leer          una llamada: enunciado y pasos con ámbito (`lectura.py`)
    2 formalizar    una llamada: proposiciones en JSON; Python monta (`formal.py`)
    3 decidir       sin modelo: la sesión busca paso a paso (`decidir.py`)
    4 certificar    sin modelo: UN fichero, leído declaración por declaración
    5 dictaminar    sin modelo: qué hipótesis usa cada prueba y quién las puso
                    (`dependencias.py`), y dos veredictos separados: la prueba y el enunciado

CON LAS DEFINICIONES DEL DOCUMENTO, SI LA PERSONA LAS PIDE (28-12-2026, `hoja=`, `hoja.py`).
Se escriben en Lean una vez para todas las pruebas de un documento. El paso 2 las usa en vez de
dejar esas nociones abstractas, no se añade ningún hecho del sistema, y lo que las tácticas no
deciden lo demuestra el modelo, con Lean delante (`probar.py`). Sin `hoja`, todo como siempre.

LOS DOS VEREDICTOS
------------------
La prueba:   bien_hecha   cada paso se sigue con tácticas locales y la
                          composición de tus pasos compila con axiomas estándar; si
                          algo depende de lo que escribió el sistema, se dice, y un
                          paso que es uno de esos hechos no deja que salga (19-12-2026)
             no_se_sigue  un paso tiene un contraejemplo certificado
             sin_decidir  Lean no decidió algunos pasos. NO es «incompleta»:
                          dice hasta dónde llegan las tácticas automáticas
             no_se_pudo   la lectura, la formalización o Lean fallaron
El enunciado: verdadero / falso (con contraejemplo certificado) / vacuo (sus
hipótesis se contradicen) / no_decidido. Solo sobre la declaración `enunciado`
que se juzgó: nunca se lee de `Nucleo.demostrar`, que reformula desde el texto.

GRABAR PARA REPETIR GRATIS. Cada revisión se apunta (lectura, formalización y
decisiones) en data/grabaciones/revisiones_de_pruebas.jsonl: la parte de Lean se
puede repetir sin volver a llamar al modelo (`revisar_texto(lectura=…, formal=…)`).
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import time
import unicodedata
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from typing import Optional

from nucleo.revisor import cuantificadores
from nucleo.revisor import decidir as dec
from nucleo.revisor import dependencias as dep
from nucleo.revisor.formal import (Declaracion, Formal, enunciado, formalizar,
                                   religadas_en_el_enunciado)
from nucleo.revisor import lectura as _lectura
from nucleo.revisor.lectura import Lectura, leer, paciencia

#: con `getattr`: una app que ya corría y recarga este módulo sin recargar `lectura` no se cae
es_corte_de_red = getattr(_lectura, "es_corte_de_red", lambda _e: False)

logger = logging.getLogger(__name__)


@dataclass
class RevisionTexto:
    veredicto_prueba: str
    veredicto_enunciado: str
    resumen: str
    lectura: dict = field(default_factory=dict)
    formal: dict = field(default_factory=dict)
    decisiones: dict = field(default_factory=dict)
    composicion: str = ""
    motivo_composicion: str = ""
    modulos: list = field(default_factory=list)
    fichero: str = ""
    testigo_del_enunciado: dict = field(default_factory=dict)
    gasto: list = field(default_factory=list)
    segundos: float = 0.0
    avisos: list = field(default_factory=list)
    #: LA VUELTA (21-11-2026): lo que Lean usó en la prueba entera, llevado al grafo
    #: (`codificacion.decodificar`), su subcarcaj para el PDF y su dibujo (DOT)
    lo_que_lean_uso: dict = field(default_factory=dict)
    en_el_grafo: Optional[dict] = None
    dibujo: str = ""
    #: la hora de la revisión de la que sale, si esta es la misma leída otra vez (`releer`)
    releida_de: str = ""
    #: las definiciones del documento con que se revisó (`hoja.Hoja.para_la_revision`), o None
    hoja: Optional[dict] = None
    #: los pasos cuya prueba se le pidió al modelo (`probar.escribir`), o None
    pruebas: Optional[dict] = None

    def a_dict(self) -> dict:
        return asdict(self)


def la_vuelta(decisiones: dict, crudo: Optional[dict], entera: list, grafo=None) -> tuple:
    """LA VUELTA, PASO A PASO (21-11-2026, a petición del usuario): qué conceptos
    del grafo usó Lean en cada paso CERTIFICADO, con las dos reglas exactas de la
    consulta (`codificacion.decodificar`, sembrando solo desde la declaración de
    ese paso: sus auxiliares se despliegan igual), y la prueba entera dentro del
    grafo, sembrada desde `entera` (la composición si está certificada; si no, los
    pasos certificados). Devuelve (lo decodificado, su subcarcaj, su dibujo DOT).
    Ningún modelo lo lee: es para la persona."""
    from nucleo.graph import codificacion as cod
    crudo = crudo or {}
    if not crudo.get("completa"):
        return {}, None, ""
    certificadas = []
    for d in decisiones.values():
        n = (d.declaracion or {}).get("nombre")
        if not (d.certificado and n):
            continue
        de = cod.decodificar(crudo, solo=[n])
        if de.get("disponible"):
            d.conceptos = {"enunciado": de["enunciado"], "prueba": de["prueba"]}
            certificadas.append(n)
    toda = cod.decodificar(crudo, solo=entera or certificadas)
    if not toda.get("disponible") or not cod.nodos_de(toda):
        return (toda if toda.get("disponible") else {}), None, ""
    try:
        from nucleo.graph import subcarcaj as sc
        g = grafo if grafo is not None else sc.grafo_del_runtime()
        return toda, sc.de_lean(g, toda), cod.dibujo(g, [], toda)
    except Exception as e:                                      # noqa: BLE001
        logger.debug("revisor: no se dibujó lo que usó Lean (%s)", e)
        return toda, None, ""


def _ruta_grabacion() -> str:
    from nucleo.rutas import RAIZ
    return os.path.join(str(RAIZ), "data", "grabaciones", "revisiones_de_pruebas.jsonl")


#: caracteres del texto que se guardan con cada revisión
_SE_GRABA = 20000


def _grabar(rev: RevisionTexto, texto: str, nombre: str) -> None:
    try:
        ruta = _ruta_grabacion()
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        fila = {"ts": datetime.now().isoformat(timespec="seconds"), "nombre": nombre,
                "texto": texto[:_SE_GRABA], **rev.a_dict()}
        with io.open(ruta, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    except Exception as e:                                      # noqa: BLE001
        logger.warning("revisor: no se grabó la revisión (%s)", e)


#: las claves de una fila grabada que no son de la revisión (las pone `_grabar`)
_DE_LA_FILA = ("ts", "nombre", "texto")


def _huella(texto: str, con_marcas: bool = True) -> str:
    """El texto sin lo que depende de cómo se leyó: los espacios, los saltos, los acentos
    sueltos y las marcas de fin de prueba. Los signos y las mayúsculas se quedan: «x < y»
    y «x ≤ y» son dos textos."""
    from nucleo.leer_pdf import letras_enteras
    t = unicodedata.normalize("NFC", letras_enteras(texto or ""))
    return re.sub(r"[\s□∎◻■▪▢%s]+" % ("" if con_marcas else r"\^_{}"), "", t)


def _mismo_texto(grabado: str, ahora: str) -> bool:
    """¿Es lo grabado este texto, aunque se leyera del PDF de otra forma?

    POR QUÉ (28-12-2026): el lector de PDF escribe desde entonces los exponentes y los
    acentos, y con la comparación letra por letra la página dejaba de encontrar 76 de las
    79 revisiones ya pagadas de tres documentos. Los exponentes solo dejan de contar si lo
    grabado no los tenía: en una revisión de ahora, x^2 y x_2 son distintos."""
    marcas = "^" in grabado or "_" in grabado
    a, b = _huella(grabado, marcas), _huella(ahora, marcas)
    if max(len(grabado), len(ahora)) >= _SE_GRABA:      # se cortó al grabarlo
        n = min(len(a), len(b))
        return n > _SE_GRABA // 2 and a[:n] == b[:n]
    return a == b


def revisiones_grabadas(pedidas: dict, ruta: Optional[str] = None) -> dict:
    """{clave: (ts, revisión)}: la ÚLTIMA revisión grabada de cada (nombre, texto).

    `pedidas` es {clave: (nombre, texto)} con el mismo nombre y el mismo texto que
    recibió `revisar_texto`; `revisión` es un `RevisionTexto.a_dict()`. Solo cuenta
    una grabación con el MISMO texto (`_mismo_texto`): si el documento cambió, la de antes
    no vale.
    No llama al modelo ni a Lean.

    POR QUÉ (07-12-2026): cada revisión se graba al terminar, pero la página solo
    enseñaba las de su sesión. Un documento de 24 pruebas tardó 2 h 15 min; el
    navegador perdió la conexión antes del final, la sesión caducó, y la página quedó
    en blanco con las 24 revisiones —5,73 $ medidos, lecturas incluidas— guardadas en
    el disco."""
    ruta = ruta or _ruta_grabacion()
    if not pedidas or not os.path.exists(ruta):
        return {}
    # la página se vuelve a ejecutar con cada clic y el fichero crece (7 MB el 07-12):
    # se relee solo si cambió el fichero o lo pedido
    est = os.stat(ruta)
    clave = (ruta, est.st_mtime_ns, est.st_size,
             tuple(sorted((str(k), n, t[:_SE_GRABA]) for k, (n, t) in pedidas.items())))
    # UNA sola tupla, que se lee y se reemplaza de una vez: cada sesión de Streamlit
    # corre en su hilo, y con «clave» y «valor» por separado un clear() de otra
    # pestaña entre las dos lecturas daba KeyError (11-12-2026)
    c = _CACHE_GRABADAS.get("c")
    if c is not None and c[0] == clave:
        return dict(c[1])
    out = _leer_grabadas(pedidas, ruta)
    _CACHE_GRABADAS["c"] = (clave, out)
    return dict(out)


_CACHE_GRABADAS: dict = {}


def _leer_grabadas(pedidas: dict, ruta: str) -> dict:
    # cada fila se escribió con `json.dumps(..., ensure_ascii=False)`: el nombre del fichero
    # sale tal cual en la línea, y así solo se decodifican las de este documento
    # un nombre puede ser de varias piezas («d.pdf» con dos pruebas sin título, dos
    # «Lema» sin número): hasta el 10-12-2026 la última pisaba a las demás, y lo
    # grabado de las otras no se recuperaba nunca. Se decide por el texto.
    marcas: set = {json.dumps(n.split(" · ")[0], ensure_ascii=False)[:-1] for n, _t in pedidas.values()}
    por_nombre: dict = {}
    for k, (n, _t) in pedidas.items():
        por_nombre.setdefault(_huella(n), []).append(k)
    out: dict = {}
    try:
        # errors="replace": una línea cortada a mitad de un carácter de varios bytes
        # (una escritura interrumpida) lanzaba UnicodeDecodeError al iterar, fuera
        # del `except ValueError`, y la página caía con cualquier documento hasta
        # reparar el fichero a mano (11-12-2026). Así solo se pierde esa línea.
        with io.open(ruta, encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                if not any(m in linea for m in marcas):
                    continue
                try:
                    fila = json.loads(linea)
                except ValueError:
                    continue                   # una línea a medio escribir
                ts = str(fila.get("ts", ""))
                for k in por_nombre.get(_huella(str(fila.get("nombre") or ""))) or []:
                    if not _mismo_texto(str(fila.get("texto") or ""), pedidas[k][1][:_SE_GRABA]):
                        continue
                    # UNA QUE NO SE PUDO HACER NO TAPA A UNA HECHA, aunque sea posterior
                    # (20-12-2026, el «visor»: una revisión cortada por la red, grabada después,
                    # escondía la buena que se había pagado antes). Entre las dos clases, la última
                    hecha = fila.get("veredicto_prueba") != "no_se_pudo"
                    if not hecha and es_corte_de_red(
                            (fila.get("formal") or {}).get("error")
                            or (fila.get("lectura") or {}).get("error")):
                        continue            # un corte de red no trae nada que recuperar
                    if k not in out or (hecha, ts) >= (out[k][2], out[k][0]):
                        out[k] = (ts, {c: v for c, v in fila.items() if c not in _DE_LA_FILA},
                                  hecha)
    except OSError as e:
        logger.warning("revisor: no se leyeron las revisiones grabadas (%s)", e)
        return {}
    return {k: (ts, rev) for k, (ts, rev, _hecha) in out.items()}


def aviso_de_enlace(error: str) -> str:
    """El aviso de una pasada de enlace que no salió. Si fue un corte de red, lo dice: los pasos
    sobre nociones abstractas se quedan como estaban por un fallo nuestro (los revisores,
    20-12-2026)."""
    return "No se escribieron los hechos que unen los pasos con lo anterior%s: %s" % (
        " (se cortó la conexión con el modelo; vuelve a comprobar esta prueba cuando la haya)"
        if es_corte_de_red(error) else "", error)


def _afirmaciones(decisiones: dict) -> dict:
    return {k: d for k, d in decisiones.items() if d.estado not in ("supuesto", "objeto")}


def _nombre_de(k: str) -> str:
    """Cómo se nombra en el veredicto lo que no es un paso de la persona."""
    return {"pegamento": "que tus pasos den la conclusión",
            "induccion_base": "la base de la inducción",
            "induccion_paso": "el paso de la inducción"}.get(k) or (
        "el cierre del caso %s" % k.partition(":")[2] if k.startswith("cierre:") else
        "la contradicción de la reducción al absurdo %s" % k.partition(":")[2]
        if k.startswith("contradiccion:") else k)


#: los estados de un paso que, certificados, dicen que el paso VALE: los de «se
#: sigue», el que repite lo que tiene delante y el que demuestra un teorema de
#: Mathlib (un teorema se sigue de cualquier cosa; lo que no se comprobó es la
#: RAZÓN, y eso se dice aparte). 21-11-2026, el banco de verdad: una prueba por
#: casos nunca salía «bien hecha» porque «en ambos casos x² ≥ 0» repetía el
#: resultado del reparto y «x ≥ 0 o x < 0» lo cerraba `le_or_gt`. Lo que sería
#: peligroso —repetir una cita que ya es el paso— lo para `citas_que_no_valen`.
VALIDOS = dec.BIEN + ("trivial", "cierto_biblioteca")


def veredictos(decisiones: dict, cert: dict, vacuo: bool, citados: tuple = (),
               citas_sin_hipotesis: tuple = (), supuestas: tuple = (),
               motivo_sin_composicion: str = "", riesgos: tuple = (),
               enlaces: tuple = (), del_documento: tuple = (),
               hechos: Optional[dict] = None, cambian: Optional[dict] = None,
               definiciones: int = 0) -> tuple:
    """(veredicto de la prueba, del enunciado, resumen en español).

    `definiciones`: cuántas del documento están escritas en Lean (`hoja.py`). Lo comprobado lo
    está con ellas, y que digan lo mismo que las del documento no lo comprueba nadie.

    `hechos`: lo que puso el sistema y Lean dijo que se USA (`dictaminar`): {"num": los
    números con que se nombran, "pasos": [ids de los que usa algún paso], "enunciado": [ids
    de los que pide el enunciado], "enunciado_comprobado": bool}. Sin él, cuentan todos los
    de `enlaces`, que es lo que hay cuando Lean no lo leyó.

    `hechos["sin_juzgar"]`: las definiciones que se toman como dadas (`dependencias.dados`).
    `hechos["razones_sin_mirar"]`: cuántas razones de dentro de un paso no fueron a Lean.

    `cambian`: las constantes que el texto dice que no dependen de algo y en Lean pueden
    (`cuantificadores.las_que_niega`), para decirlo con sus nombres.

    `citados`: las fuentes de los resultados que la prueba cita y que Lean tomó
    como hipótesis. Con ellos, todo lo que se certifica es RELATIVO a lo
    citado, y se dice. `supuestas`: las estructuras que se supusieron sobre los
    tipos abstractos (`decidir._suponer_instancia`): también se dicen en el
    veredicto, no solo en un aviso (21-11-2026, la revisión adversarial)."""
    af = _afirmaciones(decisiones)
    # «tus N pasos» son los de la persona: el pegamento, la base y el paso de una
    # inducción y el cierre de un caso son piezas de la estructura (21-11-2026)
    # (20-12-2026) ni las razones de dentro de un paso («p3.r1»): «10 de tus 21 pasos» en una
    # prueba de 17. Lo que se dice de ellas va aparte y con su nombre
    tuyos = [k for k in af if not dec.frase_de_estructura(k) and not dec.es_razon(k)]
    n = len(tuyos)
    # UN PASO QUE ES UN HECHO DEL SISTEMA (19-12-2026) no lo comprobó nadie: Lean lo tomó
    # como hipótesis y se lo devolvió a sí mismo. Es lo que ya se hacía con la cita que
    # dice el paso (`citas_que_no_valen`): no cuenta para «bien hecha»
    # (ni el que quedó VACÍO al pasarlo a Lean, ni el que allí dice menos que el texto)
    sin_comprobar = [k for k, d in af.items() if d.certificado
                     and d.depende in dep.SIN_COMPROBAR]
    num = (hechos or {}).get("num") or {}
    # los hechos, aparte de las hipótesis de más: el veredicto llamaba «un hecho que el texto
    # da por sabido» a una hipótesis que añadió el sistema (19-12-2026, la revisión adversarial)
    de_pasos = (hechos or {}).get("pasos")
    puestas = [i for i in de_pasos or [] if i not in num]
    n_enlaces = len(enlaces) if de_pasos is None else len(de_pasos) - len(puestas)
    de_enunciado = (hechos or {}).get("enunciado", enlaces)
    negadas = cambian or {}
    # un contraejemplo CERTIFICADO manda aunque no se llegara a mirar todo (certificar
    # ya exige la auditoría entera): antes salía «no se pudo» y se perdía (code-review)
    if any(d.estado == "no_se_sigue" and d.certificado for d in af.values()):
        prueba = "no_se_sigue"
    elif any(d.estado == "no_se_miro" for d in af.values()) or not cert.get("auditoria_completa"):
        prueba = "no_se_pudo"
    elif (cert.get("composicion_certificada") and not vacuo and not citas_sin_hipotesis
          and not sin_comprobar
          and all(d.estado in VALIDOS and d.certificado for d in af.values())):
        prueba = "bien_hecha"
    else:
        prueba = "sin_decidir"
    # LA ARITMÉTICA DE LEAN (21-11-2026, el equipo rojo): con la resta truncada o la
    # división entera, «a ≤ b ⇒ (a − b)² = 0» es VERDAD en ℕ y falso en ℤ, y
    # «n² − 2n + 1 = 0» es imposible en ℕ y no en ℤ. El revisor no sabe qué quería
    # decir la persona: nada positivo ni ningún «se contradice» sale sin condición
    aritmetica = [r for r in riesgos if r in dec.ARITMETICA]
    por_aritmetica = aritmetica and (prueba == "bien_hecha" or vacuo)
    if aritmetica and prueba == "bien_hecha":
        prueba = "sin_decidir"
    if vacuo and not aritmetica:
        enun = "vacuo"
    elif (hechos or {}).get("enunciado_comprobado") is False:
        enun = "no_decidido"                    # Lean tomó la conclusión como hipótesis
    elif cert.get("composicion_certificada") or cert.get("enunciado_directo_certificado"):
        # con supuestos que la lectura tomó del documento, el enunciado demostrado lleva
        # esas hipótesis de más: verdadero CON ELLAS (29-11-2026, el guardián del camino)
        enun = "verdadero_relativo" if (citados or de_enunciado or supuestas or aritmetica
                                        or del_documento or definiciones) else "verdadero"
    elif cert.get("enunciado_falso_certificado"):
        enun = "falso"
    else:
        enun = "no_decidido"
    frases = []
    # LOS HECHOS DE ENLACE (28-11-2026) son hipótesis como lo citado, pero los escribió el
    # sistema desde el texto: se cuentan aparte y se pide comprobarlos
    usados = [i for i in de_pasos or [] if i in num]
    de_enlace = ("de %s que el texto usa o da por sabido%s sin demostrarlo%s y que el sistema "
                 "escribió en Lean para unir tus pasos%s"
                 % (("un hecho", "", "") + (dep.entre_parentesis(usados, num),)
                    if n_enlaces == 1 else
                    ("%d hechos" % n_enlaces, "s", "s", dep.entre_parentesis(usados, num)))
                 ) if n_enlaces else ""
    if prueba == "bien_hecha" and (citados or n_enlaces or puestas or del_documento
                                   or supuestas):
        # todo lo que toma de fuera, nombrado igual que en el título (la revisión de los
        # mensajes, 29-11-2026: con solo estructuras supuestas el cuerpo decía «bien hecha»
        # y el título «relativa a las estructuras supuestas»)
        partes = (["de los resultados citados (%s)" % ", ".join(citados)] if citados else []) \
            + ([de_enlace] if de_enlace else []) \
            + (["de %s, que tu enunciado no trae y puso el sistema"
                % dep._nombrados(puestas, {})[0]] if puestas else []) \
            + (["de %s que toma del resto del documento"
                % ("un supuesto general" if len(del_documento) == 1
                   else "%d supuestos generales" % len(del_documento))]
               if del_documento else []) \
            + (["de las estructuras supuestas (%s)" % ", ".join(supuestas)]
               if supuestas else [])
        frases.append("Tu prueba está bien hecha RELATIVA A %s: Lean comprobó que %s se "
                      "sigue de lo anterior y %s, que toma como hipótesis sin demostrar, y "
                      "que %s la conclusión."
                      % ("LO QUE CITA" if citados and not (n_enlaces or puestas
                                                            or del_documento or supuestas)
                         else "LO QUE TOMA DE FUERA",
                         "tu único paso" if n == 1 else "cada uno de tus %d pasos" % n,
                         " y ".join(partes), "da" if n == 1 else "juntos dan"))
    elif prueba == "bien_hecha":
        frases.append("Tu prueba %s: Lean comprobó %s con lo que tenía delante "
                      "y que %s la conclusión."
                      % ("está bien hecha" if not definiciones else
                         "se sigue, si las definiciones escritas en Lean dicen lo que las de tu "
                         "documento",
                         "tu único paso" if n == 1 else "cada uno de tus %d pasos" % n,
                         "da" if n == 1 else "juntos dan"))
    elif prueba == "no_se_sigue":
        malos = [k for k, d in af.items() if d.estado == "no_se_sigue" and d.certificado]
        frases.append("%s no se sigue: %s. Lean encontró un caso en que lo de delante, tal "
                      "como está escrito en Lean, se cumple y %s no." % (
                          ("Un paso", "el " + malos[0], "el paso") if malos[0] in tuyos else
                          ("Una razón que das", "la %s, dentro de %s"
                           % (malos[0], malos[0].rpartition(".r")[0]), "esa razón")
                          if dec.es_razon(malos[0]) else
                          ("Algo de la estructura", _nombre_de(malos[0]), "eso")))
        sin_mirar = [k for k, d in af.items() if d.estado == "no_se_miro"]
        if sin_mirar:
            frases.append("No se llegó a mirar todo (%s): puede haber más." % ", ".join(
                k if k in tuyos else _nombre_de(k) for k in sin_mirar))
    elif prueba == "sin_decidir":
        nd = [k for k, d in af.items() if d.estado not in VALIDOS or not d.certificado]
        # lo que Lean SÍ decidió sin que sea «se sigue» va con su nombre, como en la
        # tabla; «Lean no decidió» queda para lo que de verdad quedó sin decidir, y
        # «lo demás se sigue» solo si queda algo que se siga (27-11-2026: «Lean no
        # decidió 3 de tus 3 pasos…; lo demás se sigue», sin nada más)
        # LAS NOCIONES SUELTAS (28-11-2026) no son un límite de las tácticas ni un hueco
        # de la prueba: lo que une el paso con lo anterior no quedó escrito (25 de 28 en
        # la Prop. 4.1 con Haiku). Con contramodelo o sin él, van a su frase, como en el
        # veredicto del documento (`documento.fila`)
        # solo los pasos de la persona: el pegamento y los cierres siguen con su frase
        # («ni que tus pasos den la conclusión»)
        sueltas = [k for k in nd if (k in tuyos or dec.es_razon(k))
                   and getattr(af[k], "sueltas", None)
                   and af[k].estado in ("no_decidido", "no_se_sigue_de_lo_citado")]
        de_lo_citado = [k for k in nd if af[k].estado == "no_se_sigue_de_lo_citado"
                        and af[k].certificado and k not in sueltas]
        vacuos = [k for k in nd if af[k].estado == "vacuo" and af[k].certificado]
        sin_escribir = [k for k in nd if af[k].estado == "no_formalizado"]
        otros = de_lo_citado + vacuos + sin_escribir + sueltas
        resto = [k for k in nd if k not in otros]
        sigue = [k for k in af if k not in nd and k in tuyos]

        def _nombres(ks):
            # «p3, p4, p7 y p8», como se escribe una lista (20-12-2026)
            return dep._y(k if k in tuyos else _nombre_de(k) for k in ks)
        if resto:
            resto_tuyos = [k for k in resto if k in tuyos]
            partes = (["%d de tus %d pasos (%s)" % (len(resto_tuyos), n,
                                                    ", ".join(resto_tuyos))]
                      if resto_tuyos else [])
            razones = [k for k in resto if dec.es_razon(k)]
            if razones:
                de = list(dict.fromkeys(k.rpartition(".r")[0] for k in razones))
                partes.append("%s que das dentro de %s (%s)" % (
                    "la razón" if len(razones) == 1 else "%d razones" % len(razones),
                    dep._y(de), ", ".join(razones)))
            partes += [_nombre_de(k) for k in resto if k not in tuyos and k not in razones]
            frases.append("Lean no decidió %s%s.%s%s"
                          % (" ni ".join(partes),
                             "; lo demás se sigue" if sigue and not otros else "",
                             # con el enunciado refutado, sí dice algo: `donde_falla`, abajo
                             " Esto no dice que tu prueba esté incompleta: dice hasta dónde "
                             "llegan %s." % (
                                 "las tácticas automáticas de Lean" if not definiciones else
                                 "las tácticas automáticas y las pruebas que intentó el modelo")
                             if enun != "falso" else "",
                             # antes, «(una definición de varios objetos a la vez.)» sin
                             # decir de qué era (la simulación de la Prop. 4.1, 28-11)
                             " La prueba entera no se pudo montar en Lean: %s."
                             % motivo_sin_composicion if motivo_sin_composicion else ""))
        if sueltas:
            uno = len(sueltas) == 1
            # sin «No es un límite de las tácticas ni dice que tu prueba esté mal» (20-12-2026:
            # va una vez, en la leyenda de la tabla) ni «en la lectura», que es jerga
            frases.append(
                ("El %s usa una noción que nada de lo de delante menciona: lo que la une con lo "
                 "anterior —una cita, un hecho del texto o lo que dice su definición— no quedó "
                 "escrito en Lean, y sin eso lo escrito no lo da." if uno else
                 "Los pasos %s usan nociones que nada de lo de delante menciona: lo que las "
                 "une con lo anterior —una cita, un hecho del texto o lo que dice su "
                 "definición— no quedó escrito en Lean, y sin eso lo escrito no los da.")
                % _nombres(sueltas)
                + " Escríbelo en la razón del paso y vuelve a comprobar.")
        # LA CONCLUSIÓN SUELTA (20-12-2026): si lo que usa la conclusión no lo nombra ningún paso,
        # la conclusión y los pasos quedaron sin conectar al pasarlos a Lean; no es que falte un
        # hecho en un paso
        pg = af.get("pegamento")
        if pg is not None and pg.estado == "no_decidido" and getattr(pg, "sueltas", None):
            frases.append(
                "La conclusión, tal como quedó escrita en Lean, usa %s, que ningún paso nombra: "
                "la conclusión y los pasos quedaron sin conectar al pasarlos a Lean. Es un fallo "
                "de la traducción, no necesariamente de tu prueba: compara la conclusión de Lean "
                "con la tuya." % dep._y("«%s»" % s for s in pg.sueltas))
        # EL CONTRAMODELO (27-11-2026) se prueba con TODO lo anterior delante: su frase
        # no puede decir «con todo lo anterior delante no lo decidió» (la revisión
        # adversarial de los cambios de ese día)
        en_modelo = [k for k in de_lo_citado if af[k].falla_contexto == "maximo"]
        de_lo_citado = [k for k in de_lo_citado if k not in en_modelo]
        if de_lo_citado:
            frases.append("%s solo de lo que citas: Lean encontró un caso en que eso se cumple "
                          "y %s no; con todo lo anterior delante no lo decidió. Puede que falte "
                          "citar algo."
                          % (("El %s no se sigue" % _nombres(de_lo_citado),
                              "el paso") if len(de_lo_citado) == 1 else
                             ("Los pasos %s no se siguen" % _nombres(de_lo_citado), "ellos")))
        if en_modelo:
            frases.append("%s de lo que %s delante tal como está escrito: Lean construyó un "
                          "modelo de las nociones abstractas en que todo eso se cumple y %s no. "
                          "Falta algo —una cita, o lo que dice la definición de una de esas "
                          "nociones—; no es un contraejemplo al resultado."
                          % (("El %s no se sigue" % _nombres(en_modelo), "tiene", "el paso")
                             if len(en_modelo) == 1 else
                             ("Los pasos %s no se siguen" % _nombres(en_modelo), "tienen",
                              "ellos")))
        if vacuos:
            frases.append("En %s, lo que tiene delante se contradice: cualquier cosa se sigue de "
                          "ahí, así que no cuenta." % _nombres(vacuos))
        if sin_escribir:
            frases.append("%s escribir en Lean, así que Lean no %s."
                          % (("El %s no se pudo" % _nombres(sin_escribir), "lo decidió")
                             if len(sin_escribir) == 1 else
                             ("Los pasos %s no se pudieron" % _nombres(sin_escribir),
                              "los decidió")))
        if otros and not resto and motivo_sin_composicion:
            frases.append("Que tus pasos juntos den la conclusión no se comprobó: %s."
                          % motivo_sin_composicion)
        elif not nd and motivo_sin_composicion:
            frases.append("Lean comprobó cada uno de tus %d pasos, pero no que juntos den la "
                          "conclusión: %s." % (n, motivo_sin_composicion))
        if por_aritmetica:
            frases.append("Lean %s con su aritmética, que no es la de los enteros ni la de los "
                          "reales (%s: en ℕ, 0 − 1 = 0 y 7 / 2 = 3). Si tu enunciado habla de "
                          "eso, así está comprobado; si habla de enteros o de reales, no: "
                          "escríbelo con ellos."
                          % ("comprobó tus pasos" if not vacuo else
                             "ve que tus hipótesis se contradicen, pero solo", ", ".join(aritmetica)))
    else:
        # SE ACABÓ EL TIEMPO NO ES «ALGO FALLÓ» (28-11-2026: el Lema 2.2 del paper, con
        # `⨆` y `Real.log`, agotó los 10 minutos sin que nada fallara)
        sin_tiempo = [k for k, d in af.items() if d.estado == "no_se_miro"
                      and "Se acabó el tiempo" in (d.nota or "")]
        if sin_tiempo:
            frases.append("Se acabó el tiempo de la revisión (%d min) antes de que Lean mirara "
                          "%s: no es un fallo de tu prueba ni de Lean. Lo que sí miró está en la "
                          "tabla; con una formalización más corta, o en un disco más rápido, "
                          "llega a todo."
                          % (dec.TIEMPO_MAXIMO_POR_PRUEBA // 60,
                             ", ".join(k if k in tuyos else _nombre_de(k) for k in sin_tiempo)))
        else:
            frases.append("No se pudo revisar la prueba entera: algo falló antes de que Lean "
                          "terminara de mirar.")
    # DE QUÉ SALE LO QUE SE SIGUE (19-12-2026, el usuario: «no distingue suficientemente
    # entre verificar una demostración y verificarla bajo hipótesis introducidas por su
    # propio proceso de traducción»). Los recuentos, separados
    rec = dep.recuento(decisiones)
    se_siguen = len(rec[dep.LIMPIO]) + len(rec[dep.SI_VALE]) + len(rec[dep.NO_SE_SABE])
    partido = dep.reparto(rec)
    if prueba != "no_se_pudo" and (partido or sin_comprobar):
        # con un solo paso, la primera frase (o la de «no está comprobado») ya lo dice
        if n > 1:
            frases.append("%s%s." % (
                "Lean no comprobó ninguno de tus pasos" if not se_siguen else
                "Lean comprobó que se sigue%s %d de tus %d pasos"
                % ("" if se_siguen == 1 else "n", se_siguen, n),
                ": %s" % partido if partido else ""))
        for clase, frase in ((dep.NO_COMPROBADO, lambda ks: dep.frase_sin_comprobar(
                ks, decisiones, num)), (dep.VACIO, dep.frase_de_vacios),
                (dep.MAS_DEBIL, lambda ks: " ".join("En %s, %s." % (k, cuantificadores.en_palabras(
                    negadas.get(k) or [], minuscula=True)) for k in ks))):
            ks = [k for k in sin_comprobar if (k in tuyos or dec.es_razon(k))
                  and af[k].depende == clase]
            if ks:
                frases.append(frase(ks))
    # SE SIGUE DE LO QUE LEAN NO CONFIRMÓ (19-12-2026, la revisión adversarial): les pasaba a 42
    # de los 137 pasos de dos artículos, y solo lo decía la casilla «De qué sale»
    apoyados = [k for k in tuyos if af[k].sin_confirmar and af[k].certificado
                and af[k].estado in VALIDOS and k not in sin_comprobar]
    if apoyados and n > 1 and prueba in ("sin_decidir", "no_se_sigue"):
        from nucleo.revisor.documento import _orden
        en = [_nombre_de(x) for x in sorted({x for k in apoyados for x in af[k].sin_confirmar},
                                            key=_orden)]
        uno = len(apoyados) == 1
        frases.append("De los que se siguen, %s sale%s, directamente o por otros, de algo que Lean "
                      "no confirmó (%s%s): está%s bien deducido%s, pero eso queda por comprobar."
                      % ("el %s" % apoyados[0] if uno else "%d (%s%s)" % (
                          len(apoyados), ", ".join(apoyados[:8]),
                          "…" if len(apoyados) > 8 else ""), "" if uno else "n",
                         ", ".join(en[:8]), "…" if len(en) > 8 else "",
                         "" if uno else "n", "" if uno else "s"))
    if citas_sin_hipotesis:
        frases.append("Ojo: %s para los objetos de esta prueba y no en general (%s); "
                      "así la cita ya dice la conclusión y la prueba no puede salir "
                      "«bien hecha»."
                      % ("un resultado citado está escrito" if len(citas_sin_hipotesis) == 1
                         else "%d resultados citados están escritos"
                         % len(citas_sin_hipotesis),
                         ", ".join(citas_sin_hipotesis)))
    # los que valen sin que Lean comprobara TU razón: se dicen, sin bloquear nada
    # CON QUÉ SE CERRÓ, SIN INVENTAR (21-11-2026, code-review): de un término de
    # `exact?` se ve que no usa lo citado; `aesop` no dice qué usó —pudo usar justo
    # lo que citas, y ningún teorema de Mathlib—, así que de él solo se dice eso
    por_lema = [k for k, d in af.items() if d.estado == "cierto_biblioteca" and d.certificado
                and (d.tactica or "").lstrip().startswith("exact")]
    # leída la prueba, ya se sabe qué usó: va en «De qué sale», y la frase sobra
    por_aesop = [k for k, d in af.items() if d.estado == "cierto_biblioteca" and d.certificado
                 and k not in por_lema and d.usa is None]
    con_usa = [k for k, d in af.items() if d.estado == "cierto_biblioteca" and d.certificado
               and k not in por_lema and d.usa is not None
               and d.depende not in dep.SIN_COMPROBAR]

    def _quien(ks):
        return "El %s es" % ks[0] if len(ks) == 1 else "Los pasos %s son" % ", ".join(ks)
    if por_lema and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s cierto (lo demuestra un teorema de Mathlib), pero tu razón no se "
                      "comprobó: Lean lo cerró sin usar lo que citas." % _quien(por_lema))
    if por_aesop and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s cierto, pero tu razón no se comprobó: Lean lo cerró con una "
                      "búsqueda automática (aesop) que no dice qué usó." % _quien(por_aesop))
    if con_usa and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s cierto, pero Lean lo cerró buscando por su cuenta (aesop) y no "
                      "siguiendo tu razón: en «De qué sale» está lo que usó." % _quien(con_usa))
    # LA PRUEBA LA ESCRIBIÓ EL MODELO (28-12-2026): dice que el paso sale, no por qué razón
    del_modelo = [k for k in tuyos if af[k].estado == "se_sigue_con_prueba" and af[k].certificado
                  and af[k].depende not in dep.SIN_COMPROBAR]
    if del_modelo and prueba != "no_se_pudo":
        uno = len(del_modelo) == 1
        frases.append("En %s las tácticas automáticas no llegaban y la prueba la escribió el "
                      "modelo. Lean la aceptó: %s de lo que tiene%s delante, pero eso no dice que "
                      "salga%s por la razón que das."
                      % (del_modelo[0] if uno else "%d de tus pasos (%s)"
                         % (len(del_modelo), dep._y(del_modelo)),
                         "el paso sale" if uno else "salen", "" if uno else "n",
                         "" if uno else "n"))
    if definiciones and prueba != "no_se_pudo":
        frases.append("Se comprobó con %s de tu documento tal como está%s en Lean: si "
                      "%s no dice lo que dice tu texto, lo comprobado con ella no es de tu "
                      "documento."
                      % ("la definición" if definiciones == 1 else "las %d definiciones"
                         % definiciones, "" if definiciones == 1 else "n",
                         "esa definición" if definiciones == 1 else "alguna"))
    # UNA RAZÓN FALSA NO SE VERÍA (28-12-2026): sin las definiciones, «como n es par» se juzga
    # aparte; con ellas no va a Lean, y «bien hecha» no puede callarlo
    razones = (hechos or {}).get("razones_sin_mirar") or 0
    if razones and prueba != "no_se_pudo":
        frases.append("%s dentro de un paso no se %s aparte: Lean mira si cada paso sale de lo que "
                      "tiene delante, no si es por eso. Si %s fuera falsa, aquí no se vería."
                      % (("La razón que das", "miró", "esa razón") if razones == 1 else
                         ("Las %d razones que das" % razones, "miraron", "alguna")))
    if del_documento:
        # LOS SUPUESTOS DEL DOCUMENTO (28-11-2026) son parte de lo que se comprobó: se dicen
        frases.append("Del documento se %s que el enunciado no dice y la prueba usa: "
                      "%s; lo comprobado vale con %s."
                      % ("tomó un supuesto general" if len(del_documento) == 1 else
                         "tomaron %d supuestos generales" % len(del_documento),
                         "; ".join("«%s»" % d for d in del_documento),
                         "él" if len(del_documento) == 1 else "ellos"))
    if n_enlaces and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s en «Lo que la prueba toma de fuera», con el paso que une: "
                      "compruébal%s, porque si %s no dice lo que el texto quería, lo que se "
                      "sigue de %s no vale."
                      % ("El hecho que escribió el sistema está" if n_enlaces == 1 else
                         "Los %d hechos que escribió el sistema están" % n_enlaces
                         if hechos is None else
                         "Los %d hechos que usa y que escribió el sistema están" % n_enlaces,
                         "o" if n_enlaces == 1 else "os",
                         "él" if n_enlaces == 1 else "alguno",
                         "él" if n_enlaces == 1 else "ellos"))
    if puestas and prueba in ("bien_hecha", "sin_decidir"):
        uno = len(puestas) == 1
        frases.append("En Lean hay %s que tu enunciado no trae (%s): %s puso el sistema. Lo que "
                      "se apoya en %s vale solo si la tuya también %s supone."
                      % ("una hipótesis" if uno else "%d hipótesis" % len(puestas),
                         ", ".join(puestas), "la" if uno else "las",
                         "ella" if uno else "ellas", "la" if uno else "las"))
    if supuestas:
        frases.append("Para escribirla en Lean se supuso %s sobre los tipos abstractos de la "
                      "prueba: lo que Lean comprobó vale con %s."
                      % (", ".join(supuestas), "esa estructura" if len(supuestas) == 1
                         else "esas estructuras"))
    if "valores por convenio" in riesgos and (prueba == "bien_hecha" or enun.startswith(
            "verdadero")):
        frases.append("Ojo: aparecen funciones que Lean define también donde las matemáticas "
                      "no (log 0 = 0, x / 0 = 0, √ de un negativo = 0…): lo comprobado vale "
                      "con esos valores; si tu enunciado no excluye esos puntos, revísalo.")
    condiciones = (["si lo son los resultados citados"] if citados else []) + (
        ([dep.quien_vale(de_enunciado, num)] if hechos else
         ["si lo son los hechos que unen los pasos"]) if de_enunciado else []) + (
        ["si las definiciones de Lean dicen lo que las de tu documento"] if definiciones else []) + (
        ["con los supuestos del documento"] if del_documento else []) + (
        ["con las estructuras supuestas"] if supuestas else []) + (
        ["con la aritmética de Lean (%s)" % ", ".join(aritmetica)] if aritmetica else [])
    frases.append({
        "verdadero": "El enunciado es verdadero tal como está escrito en Lean: Lean lo "
                     "demostró. Compáralo con el tuyo.",
        "verdadero_relativo": "El enunciado, tal como está escrito en Lean, es verdadero %s: "
                              "Lean lo demostró así. Compáralo con el tuyo."
                              % " y ".join(condiciones),
        "falso": "El enunciado, tal como está escrito en Lean, es falso: Lean encontró un "
                 "contraejemplo y lo comprobó. Compáralo con el tuyo.",
        "vacuo": "Ojo: las hipótesis del enunciado se contradicen, así que cualquier cosa "
                 "se sigue de ellas.",
        # «Si el enunciado es verdadero, Lean no lo decidió» se leía como una condición, y no
        # lo es (20-12-2026, el usuario con el PDF del paper: «que la respuesta pueda entenderse»)
        "no_decidido": "Lean no decidió si el enunciado es verdadero."
        if (hechos or {}).get("enunciado_comprobado") is not False else
        "Lean no decidió si el enunciado es verdadero: lo que hay escrito en Lean dice menos "
        "que el tuyo. %s." % cuantificadores.en_palabras(negadas["conclusión"], "tu enunciado")
        if negadas.get("conclusión") else
        "Lean no decidió si el enunciado es verdadero: su conclusión quedó vacía al pasarla a "
        "Lean, y lo escrito es cierto por sí solo. Es un fallo de la traducción, no tuyo: "
        "compárala con la tuya."
        if not de_enunciado else
        "Lean no decidió si el enunciado es verdadero: lo que dice su conclusión %s que escribió "
        "el sistema%s, y Lean %s tomó como hipótesis."
        % (("lo dice ya un hecho", dep.entre_parentesis(de_enunciado, num), "lo")
           if len(de_enunciado) == 1 else
           ("lo dicen ya hechos", dep.entre_parentesis(de_enunciado, num), "los")),
    }[enun])
    fallo = [_nombre_de(k) for k in dep.donde_falla(
        decisiones, enun, (hechos or {}).get("sin_juzgar") or ())] if prueba == "sin_decidir" else []
    if fallo:
        frases.append("Si ese es tu enunciado, tu prueba tiene un fallo; y como lo demás se sigue, "
                      "está %s." % ("en %s" % fallo[0] if len(fallo) == 1 else
                                    "en alguno de estos: %s" % ", ".join(fallo)))
    # UNA FRASE POR LÍNEA (19-12-2026): eran hasta diez seguidas en un solo párrafo; quien
    # las pinta las pone en lista (`presentar.frases_del_resumen`)
    return prueba, enun, "\n".join(" ".join(x.split()) for x in frases)


async def revisar_texto(nucleo, texto: str, nombre: str = "",
                        lectura: Optional[Lectura] = None, formal: Optional[Formal] = None,
                        cliente=None, sesion=None, grabar: bool = True,
                        enlazar: bool = True, citables=(), hoja=None) -> RevisionTexto:
    """`enlazar`: la pasada de enlace (`revisor/enlace.py`), una llamada más al modelo
    con los pasos sobre nociones abstractas que no se siguieron. Sin modelo de verdad
    (los bancos, el modo demo) no se hace. `citables`: [(título, enunciado)] de los
    resultados del propio documento que la prueba cita (29-11-2026,
    `pruebas_del_documento.enunciados_citados`): la formalización los recibe para
    escribir esas citas como las dice el documento. `hoja`: las definiciones del documento
    en Lean (`hoja.Hoja`); sin ninguna aceptada, todo va como sin ella. Con la misma
    `sesion` para todas las pruebas, Mathlib se carga una vez."""
    t0 = time.time()
    gasto = []
    # una revisión dura horas: si se cae la red, se espera (27 de las 36 que no se
    # pudieron hacer murieron por un corte; 27-12-2026)
    paciencia(nucleo)
    if lectura is None:
        lectura = await leer(nucleo, texto, nombre)
        gasto.append(lectura.gasto)
    # UN CORTE DE RED NO SE GRABA (20-12-2026): no trae nada, y al recuperar tapaba la revisión
    # buena de antes. El 18-12 dejó 47 filas vacías en el registro
    if lectura.error:
        rev = RevisionTexto("no_se_pudo", "no_decidido", lectura.error,
                            lectura=lectura.a_dict(), gasto=gasto)
        if grabar and not es_corte_de_red(lectura.error):
            _grabar(rev, texto, nombre)
        return rev
    resto = (nucleo, texto, nombre, lectura, formal, cliente, grabar, enlazar, citables, gasto, t0)
    if hoja is None or not hoja.trozos:
        return await _escribir_y_revisar(*resto, sesion=sesion)
    from nucleo.revisor.hoja import lista
    try:
        with lista(sesion, hoja) as (abierta, env):
            return await _escribir_y_revisar(*resto, sesion=abierta, hoja=hoja, env=env)
    except Exception as e:                                      # noqa: BLE001
        # lo de dentro no lanza: es Lean, que no pudo cargar las definiciones
        logger.exception("revisor: no se cargaron las definiciones del documento")
        return RevisionTexto("no_se_pudo", "no_decidido",
                             "No se pudo revisar: Lean no cargó las definiciones de tu documento "
                             "(fallo nuestro, no de la prueba): %s" % " ".join(str(e).split())[:300],
                             lectura=lectura.a_dict(), hoja=hoja.para_la_revision(), gasto=gasto,
                             segundos=round(time.time() - t0, 1))


async def _escribir_y_revisar(nucleo, texto: str, nombre: str, lectura: Lectura,
                              formal: Optional[Formal], cliente, grabar: bool, enlazar: bool,
                              citables, gasto: list, t0: float, sesion=None, hoja=None,
                              env=None) -> RevisionTexto:
    """Lo de después de leer: escribirla en Lean, decidirla y dictaminar. Con `hoja`, en `env`,
    el entorno de `sesion` que ya tiene sus definiciones."""
    if formal is None:
        if hoja is not None:
            from nucleo.revisor.hoja import formalizar as con_definiciones
            formal = await con_definiciones(nucleo, sesion, env, lectura, hoja, citables, texto)
        else:
            formal = await formalizar(nucleo, lectura, citables)
        gasto.append(formal.gasto)
    de_la_hoja = hoja.para_la_revision() if hoja is not None else None
    if formal.error:
        rev = RevisionTexto("no_se_pudo", "no_decidido", formal.error,
                            lectura=lectura.a_dict(), formal=formal.a_dict(), gasto=gasto,
                            hoja=de_la_hoja)
        if grabar and not es_corte_de_red(formal.error):
            _grabar(rev, texto, nombre)
        return rev
    # UN CORTE DE RED SUPERADO (20-12-2026): se pidió otra vez y salió bien, pero la llamada cortada
    # pudo cobrarse y no está en el gasto medido. Se dice
    cortes = [q for q, g in (("leer la prueba", lectura.gasto), ("escribirla en Lean", formal.gasto))
              if (g or {}).get("corte_de_red")]
    if cortes:
        formal.avisos.append("Al %s se cortó una vez la conexión con el modelo y se pidió otra "
                             "vez: lo que cobrara la llamada cortada no está en el gasto medido."
                             % " y al ".join(cortes))
    try:
        return await _revisar_con_lean(lectura, formal, texto, nombre, gasto, t0, cliente,
                                       sesion, grabar, grafo=getattr(nucleo, "_graph", None),
                                       nucleo=nucleo if enlazar else None, hoja=hoja, env=env)
    except Exception as e:                                      # noqa: BLE001
        # 21-11-2026 (la revisión adversarial): si algo lanzaba aquí —la sesión de
        # Lean muerta a mitad, un fallo nuestro al montar el fichero—, no se
        # grababa nada y se perdían la lectura y la formalización, pagadas
        logger.exception("revisor: falló la parte de Lean")
        rev = RevisionTexto("no_se_pudo", "no_decidido",
                            "No se pudo revisar: falló la parte de Lean (fallo nuestro, no de "
                            "la prueba): %s" % " ".join(str(e).split())[:300],
                            lectura=lectura.a_dict(), formal=formal.a_dict(), gasto=gasto,
                            hoja=de_la_hoja, segundos=round(time.time() - t0, 1))
        if grabar:
            _grabar(rev, texto, nombre)
        return rev


async def _revisar_con_lean(lectura: Lectura, formal: Formal, texto: str, nombre: str,
                            gasto: list, t0: float, cliente, sesion, grabar: bool,
                            grafo=None, nucleo=None, hoja=None, env=None) -> RevisionTexto:
    """Todo lo de después de formalizar: la base, la pasada previa, cada paso, el
    enunciado y el fichero final. Con UN plazo para todo (21-11-2026: el de
    `decidir` dejaba fuera la pasada previa y el enunciado).

    Con `hoja`, `env` ya tiene Mathlib entera y las definiciones del documento, y la
    formalización se comprobó con ellas: no hay cabecera que reparar ni completar."""
    leida = lectura                     # la entera: la que se guarda
    if hoja is not None:
        from nucleo.revisor.hoja import sin_razones
        lectura = sin_razones(leida)
    from nucleo.revisor.formal import normalizar_objetos, supuestos_que_repiten_hipotesis
    # con el texto de la persona: lo que el modelo volvió a introducir y ella no
    # (el «mismo k» del 21-11-2026) habla del objeto que ya había
    normalizar_objetos(formal, lectura, texto)
    for p_id, h_id in supuestos_que_repiten_hipotesis(lectura, formal):
        aviso = ("El paso %s supone lo que ya dice la hipótesis %s del enunciado: no abre un "
                 "caso, y lo que va detrás se juzga como el resto de la prueba." % (p_id, h_id))
        if aviso not in formal.avisos:
            formal.avisos.append(aviso)
    from nucleo.revisor.enlace import (citas_que_el_texto_no_nombra,
                                       hechos_con_objetos_de_pasos)
    hechos_con_objetos_de_pasos(formal)
    citas_que_el_texto_no_nombra(formal, texto)
    from nucleo.revisor.hoja import MODULOS as MATHLIB_ENTERA
    modulos = (list(MATHLIB_ENTERA) if hoja is not None else
               dec.modulos_que_existen(dec.MODULOS_BASE + list(formal.modulos)))
    avisos = [m for m in formal.modulos if m not in modulos]
    if avisos:
        avisos = ["La formalización pidió módulos que esta Mathlib no tiene: %s."
                  % ", ".join(avisos)]
    propia = sesion is None
    if propia:
        from nucleo.lean.sesion import SesionLean
        sesion = SesionLean().abrir()
    try:
        motivo = ""
        if hoja is None:
            env, modulos, motivo = dec.reparar_cabecera(sesion, modulos, formal)
        if env is None:
            decisiones = {p.id: dec.Decision(id=p.id, estado="no_se_miro", nota=motivo)
                          for p in lectura.pasos}
            rev = RevisionTexto("no_se_pudo", "no_decidido",
                                "No se pudo revisar: %s." % motivo,
                                lectura=leida.a_dict(), formal=formal.a_dict(),
                                decisiones={k: asdict(v) for k, v in decisiones.items()},
                                modulos=modulos, gasto=gasto, avisos=avisos,
                                segundos=round(time.time() - t0, 1))
            # 20-11-2026: este camino no grababa, y la formalización (dos llamadas
            # pagadas) se perdió: sin ella no se pudo ver qué nombre rompía la base
            if grabar:
                _grabar(rev, texto, nombre)
            return rev
        limite = time.time() + dec.TIEMPO_MAXIMO_POR_PRUEBA
        if hoja is None:
            # las instancias que piden los pasos sobre tipos abstractos, a la base
            # ANTES de decidir: todas las declaraciones llevan así la misma base
            dec.cosechar_instancias(sesion, env, lectura, formal, limite=limite)
            # LO QUE NO TIPÓ POR UN MÓDULO QUE LA CABECERA RECORTADA NO TRAE (20-12-2026): una
            # instancia, un campo o una notación, que el error de Lean no nombra. Se pregunta a
            # Lean con Mathlib entera y, si faltaba algo, la pasada previa se repite con la
            # cabecera nueva. Lo que tarda es fallo nuestro: no se descuenta del plazo de la
            # prueba
            env2, modulos2, segundos = dec.completar_cabecera(sesion, env, modulos, lectura,
                                                              formal)
            limite += segundos
            # SE MIRA LA LISTA DE MÓDULOS, NO EL NÚMERO DE ENTORNO: cada cabecera nueva va en un
            # proceso nuevo, que numera sus entornos desde 0, así que `env2 != env` no se cumplía
            # nunca y la pasada previa no se repetía (los dos revisores adversariales, 20-12-2026)
            if modulos2 != modulos:
                env, modulos = env2, modulos2
                dec.cosechar_instancias(sesion, env, lectura, formal, limite=limite)
        decisiones = dec.decidir(sesion, env, lectura, formal, limite=limite)
        # LA PASADA DE ENLACE (28-11-2026): el hecho que el texto usa en cada paso sobre
        # nociones abstractas que no se siguió, y esos pasos otra vez (`revisor/enlace.py`)
        from nucleo.revisor import enlace as _enl
        pruebas = None
        if hoja is not None:
            # CON LAS DEFINICIONES NO HAY HECHOS QUE AÑADIR (28-12-2026): lo que las tácticas no
            # deciden lo demuestra el modelo, y Lean acepta la prueba o no (`probar.py`)
            if nucleo is not None and _enl.hay_modelo(nucleo):
                from nucleo.revisor import probar
                pruebas, g = await probar.escribir(nucleo, sesion, env, lectura, formal, hoja,
                                                   decisiones)
                gasto += [g] if g else []
                limite = max(limite, time.time() + 120)
        elif nucleo is not None and _enl.hay_modelo(nucleo):
            ids = _enl.huecos(lectura, formal, decisiones)
            if ids:
                r, g = await _enl.pedir_enlaces(nucleo, lectura, formal, ids, texto)
                gasto.append(g)
                if r.error:
                    formal.avisos.append(aviso_de_enlace(r.error))
                else:
                    _enl.aplicar(sesion, env, lectura, formal, decisiones, r, ids)
                    # LA SEGUNDA VUELTA: solo lo que no tipó o no bastó, con lo que falló
                    otra = _enl.fallos(r, decisiones)
                    if otra:
                        ids2 = [i for i in ids if i in {p for p, _e, _m in otra}]
                        r2, g2 = await _enl.pedir_enlaces(nucleo, lectura, formal, ids2,
                                                          texto, otra)
                        gasto.append(g2)
                        if not r2.error:
                            _enl.aplicar(sesion, env, lectura, formal, decisiones, r2, ids2)
                        r.rechazados += [(p, "segunda vuelta: %s" % m)
                                         for p, m in r2.rechazados]
                formal.enlaces_rechazados = [list(x) for x in r.rechazados]
                # lo que sigue (las hipótesis contradictorias, sobre todo) no puede
                # quedarse sin mirar porque la segunda pasada gastó el plazo
                limite = max(limite, time.time() + 120)
        # LO QUE SE SIGUIÓ, OTRA VEZ SIN LO QUE PUSO EL SISTEMA (19-12-2026): con su propio
        # tope, y cuando ya está decidido todo lo demás
        dec.sin_lo_del_sistema(sesion, env, lectura, formal, decisiones)
        # el enunciado: ¿se contradicen sus hipótesis? ¿lo cierra Lean solo? ¿es
        # falso? Si el plazo se acabó, no se mira (queda «no decidido»)
        a_tiempo = time.time() < limite
        en = enunciado(formal)
        dv = Declaracion(id="enunciado", nombre="hipotesis_contradictorias",
                         binders=en.binders, prop="False")
        t_vacuo, _ = (dec._prueba(sesion, env, dv, dec.VACUIDAD) if en.binders and a_tiempo
                      else ("", None))
        # sobre nociones abstractas, `exact?` recorre Mathlib entera con decenas de
        # hipótesis delante para nada, y no hay contraejemplos que buscar
        abstracto = bool(formal.abstractos)
        t_directo, _ = (dec._prueba(sesion, env, en, dec.locales_para(en) + (
            () if abstracto else dec.BIBLIOTECA)) if a_tiempo else ("", None))
        if t_directo:
            t_directo = dec.sin_ellas(sesion, env, en, t_directo, dep.lo_del_sistema(
                en.binders, formal, lectura)) or t_directo
        # sin una hipótesis que la formalización perdió, un contraejemplo del
        # enunciado no lo es: podría no cumplirla (la revisión adversarial, 21-11).
        # Tampoco si la conclusión vuelve a ligar una variable del enunciado: lo
        # que el enunciado supone de ella no le llega (27-11-2026)
        religa = religadas_en_el_enunciado(formal)
        if religa:
            from nucleo.revisor.formal import aviso_de_religadas
            aviso = aviso_de_religadas(religa)
            if aviso not in formal.avisos:
                formal.avisos.append(aviso)
        testigo, falla = ({}, "") if (t_directo or abstracto or not a_tiempo
                                      or formal.hipotesis_fuera or religa
                                      or formal.fuera_de_la_base) else \
            dec.buscar_contraejemplo(sesion, env, en)
        # los convenios del enunciado, como Lean lo elaboró (el equipo rojo, 21-11)
        r_en = sesion.comando(dec._cmd(en.texto("sorry")), env=env)
        riesgos = (dec.riesgos_de_convenio(dec.constantes_del_enunciado(sesion, r_en.env,
                                                                         en.nombre))
                   if r_en.env is not None else [])
    finally:
        try:
            dec.cerrar_aparte(sesion)      # el proceso de Mathlib entera, si quedó abierto
        except Exception:                                       # noqa: BLE001
            pass
        if propia:
            try:
                sesion.cerrar()
            except Exception:                                   # noqa: BLE001
                pass
    compuesto, motivo_comp = dec.composicion(lectura, formal, decisiones)
    extras = (dv.texto(t_vacuo),) if t_vacuo else ()
    texto_lean = dec.fichero(modulos, decisiones, compuesto, formal, falla, t_directo, extras,
                             **({"preambulo": hoja.preambulo()} if hoja is not None else {}))
    if cliente is None:
        from nucleo.lean.client import LeanClient
        from nucleo.rutas import RAIZ
        cliente = LeanClient(project_path=str(RAIZ))
    result = await cliente.check_code(texto_lean, exigir_teorema=True, fiel=True,
                                      hipotesis=True)
    de_la_hoja = hoja.para_la_revision() if hoja is not None else None
    dicho = dictaminar(result, leida, formal, decisiones, motivo_comp=motivo_comp,
                       contradictorias=bool(t_vacuo), riesgos=riesgos, grafo=grafo,
                       hoja=de_la_hoja)
    rev = RevisionTexto(lectura=leida.a_dict(), formal=formal.a_dict(),
                        decisiones={k: asdict(v) for k, v in decisiones.items()},
                        composicion=compuesto, motivo_composicion=motivo_comp,
                        modulos=modulos, fichero=texto_lean,
                        testigo_del_enunciado=(testigo if dicho["veredicto_enunciado"] == "falso"
                                               else {}),
                        gasto=gasto, segundos=round(time.time() - t0, 1), avisos=avisos,
                        hoja=de_la_hoja, pruebas=pruebas, **dicho)
    if grabar:
        _grabar(rev, texto, nombre)
    return rev


def dictaminar(result, lectura: Lectura, formal: Formal, decisiones: dict, *,
               motivo_comp: str = "", contradictorias: bool = False, riesgos=(),
               grafo=None, hoja: Optional[dict] = None) -> dict:
    """TODO LO QUE SE DICE DESPUÉS DE COMPILAR, desde lo que Lean contestó (`LeanResult`):
    qué quedó certificado, de qué depende cada paso y quién lo puso, lo que Lean usó y los
    dos veredictos. Cambia las `decisiones` y devuelve los campos de `RevisionTexto`.

    Aparte de `_revisar_con_lean` (19-12-2026) para que una revisión ya grabada se pueda
    leer otra vez con lo que Lean sabe decir hoy, sin el modelo y sin buscar tácticas
    (`releer`). `contradictorias`: el fichero trae la prueba de que las hipótesis del
    enunciado se contradicen. `hoja`: las definiciones del documento con que se revisó
    (`RevisionTexto.hoja`); con ellas, las razones de dentro de los pasos no se miraron."""
    sin_mirar = 0
    if hoja:
        from nucleo.revisor.hoja import sin_razones
        sin_mirar = sum(len(p.hechos) for p in lectura.pasos)
        lectura = sin_razones(lectura)
    cert = dec.leer_fichero(result, decisiones)
    # «se contradicen», solo con la auditoría entera y axiomas de Lean: una declaración
    # que falla en el fichero entra con `sorryAx` y SIGUE en la lista (21-11-2026,
    # code-review: con estar en la lista bastaba)
    from nucleo.lean.client import AXIOMAS_DE_LEAN
    ax_vacuo = (getattr(result, "axiomas", {}) or {}).get("hipotesis_contradictorias")
    vacuo = (contradictorias and bool(getattr(result, "auditoria_completa", False))
             and ax_vacuo is not None and not set(ax_vacuo) - AXIOMAS_DE_LEAN)
    # LO QUE SE ARRASTRA, DESDE LO CERTIFICADO (21-11-2026, code-review): en la sesión
    # un contraejemplo puede salir y el compilado final no confirmarlo; lo de detrás
    # quedaba «se sigue de pX, que no se sigue» con pX ya «no decidido»
    dec.propagar(lectura, decisiones, solo_certificados=True)
    # y los de cada declaración del fichero, que la auditoría ya trae
    constantes = getattr(result, "constantes", None)
    usa = (constantes or {}).get("declaraciones") or {}
    definidas = [d for d in (hoja or {}).get("definiciones") or [] if d.get("aceptada")]
    # un convenio puede ir DENTRO de una definición del documento (28-12-2026): el enunciado del
    # paso solo la nombra
    de_dentro = {d.get("nombre"): (d.get("convenios") or []) + (d.get("hereda") or [])
                 for d in definidas}

    def riesgos_de(enunciado) -> list:
        propios = dec.riesgos_de_convenio(enunciado)
        return propios + sorted({r for c in enunciado or () for r in de_dentro.get(c, ())}
                                - set(propios))
    riesgos = sorted(set(riesgos) | {r for x in usa.values()
                                     for r in riesgos_de(x.get("enunciado"))})
    if set(riesgos) & set(dec.ARITMETICA):
        # un «se contradice» que puede ser solo de la aritmética de Lean no se afirma
        for d in decisiones.values():
            if d.estado == "vacuo":
                d.estado, d.certificado = "no_decidido", False
                d.nota = ("Lo que este paso tiene delante parece contradecirse, pero puede "
                          "ser solo por la aritmética de Lean (%s): no se decide."
                          % ", ".join(r for r in riesgos if r in dec.ARITMETICA))
    # DE QUÉ DEPENDE CADA PASO, Y QUIÉN LO PUSO (19-12-2026): con todo ya rebajado
    dep.anotar(decisiones, lectura, formal, getattr(result, "hipotesis", None), constantes)
    # cada paso con su aritmética: lo que se afirme de él vale CON ella, y se dice
    for d in decisiones.values():
        if d.estado == "se_sigue_con_enlace" and d.usa is not None:
            d.nota = ""             # decía «Lean no dice si lo usó»: ahora lo dice, y va en
            #                         su rótulo y en «De qué sale»
        # `de_lean` y no `nombre`: `nombre` es el de la revisión, el que se graba
        # (21-11-2026: lo tapaba, y las revisiones se grababan como «pegamento»)
        de_lean = (d.declaracion or {}).get("nombre")
        arit = [r for r in riesgos_de((usa.get(de_lean) or {}).get("enunciado"))
                if r in dec.ARITMETICA] if de_lean else []
        if arit:
            d.convenios = arit
            if d.nota.startswith(_CON_LA_ARITMETICA):   # una revisión que se lee otra vez
                d.nota = d.nota.partition(_ASI_NO)[2].strip()
            if d.estado in VALIDOS and d.depende not in dep.SIN_COMPROBAR:
                d.nota = ("%s (%s: en ℕ, 0 − 1 = 0): si tu paso habla de enteros o de reales, "
                          "%s %s" % (_CON_LA_ARITMETICA, ", ".join(arit), _ASI_NO, d.nota)).strip()
    # lo que Lean usó en cada paso certificado y en la prueba entera, al grafo
    lo_usado, en_el_grafo, dibujo = la_vuelta(
        decisiones, constantes,
        ["por_tus_pasos"] if cert.get("composicion_certificada") else [], grafo)
    # LO CITADO, APARTE DE LO QUE ESCRIBIÓ EL SISTEMA (28-11-2026, la Proposición 3.2): los
    # «hecho del texto»/«hecho estándar» de la formalización salían como «resultados
    # citados», igual que la Proposición 3.1. Son hechos que el sistema escribió, como los
    # de enlace, y se cuentan con ellos
    from nucleo.revisor.enlace import es_hecho
    fuentes = tuple(fu or c_id for c_id, _p, fu in formal.citados if not es_hecho(c_id, fu))
    enlaces = tuple(fu or c_id for c_id, _p, fu in formal.citados if es_hecho(c_id, fu))
    from nucleo.revisor.formal import avisos_de_citas, citas_que_no_valen
    sin_hip = tuple(fu for _id, fu, _m in citas_que_no_valen(formal))
    for a in avisos_de_citas(formal):
        if a not in formal.avisos:
            formal.avisos.append(a)
    supuestas = tuple(v.tipo for v in formal.abstractos if v.nombre.startswith("inst_nle_"))
    del_documento = tuple(h.dice for h in lectura.hipotesis
                          if h.del_contexto and h.en_el_documento is not False)
    # LO QUE PUSO EL SISTEMA Y SE USA: con lo que Lean leyó, no con todo lo escrito
    del_enun, comprobado = dep.del_enunciado(decisiones, cert, lectura, formal,
                                             getattr(result, "hipotesis", None), constantes)
    num = dep.numeros({"citados": formal.citados})
    de_pasos = list(dict.fromkeys(i for d in decisiones.values() if d.certificado
                                  for i in d.del_sistema))
    prueba, enun, resumen = veredictos(
        decisiones, cert, vacuo, fuentes, sin_hip, supuestas, motivo_comp, riesgos, enlaces,
        del_documento, {"num": num, "pasos": de_pasos, "enunciado": del_enun,
                        "enunciado_comprobado": comprobado,
                        "sin_juzgar": dep.dados(decisiones, lectura, formal),
                        "razones_sin_mirar": sin_mirar},
        cuantificadores.las_que_niega(lectura, formal), len(definidas))
    return {"veredicto_prueba": prueba, "veredicto_enunciado": enun, "resumen": resumen,
            "lo_que_lean_uso": lo_usado, "en_el_grafo": en_el_grafo, "dibujo": dibujo}


_CON_LA_ARITMETICA = "Se sigue con la aritmética de Lean"
_ASI_NO = "así no está comprobado."


async def releer(rev: dict, texto: str = "", nombre: str = "", cliente=None, grafo=None,
                 grabar: bool = True, de: str = "") -> Optional[RevisionTexto]:
    """LA MISMA REVISIÓN, LEÍDA OTRA VEZ: compila el fichero que quedó grabado y vuelve a
    dictaminar. Solo Lean, unos segundos por prueba: ni modelo, ni API, ni buscar tácticas.

    POR QUÉ (19-12-2026): las revisiones de antes no dicen de qué depende cada paso. Pagar
    otra vez la lectura y la formalización daría otra formalización; aquí se juzga LA MISMA.
    None si no hay fichero o Lean no terminó: lo de antes vale más que media lectura."""
    if not (rev or {}).get("fichero") or not rev.get("decisiones"):
        return None
    t0 = time.time()
    lectura = Lectura.de_dict(rev.get("lectura") or {})
    formal = Formal.de_dict(rev.get("formal") or {})
    from nucleo.revisor.enlace import citas_que_el_texto_no_nombra
    citas_que_el_texto_no_nombra(formal, texto)
    campos = {c.name for c in fields(dec.Decision)}
    decisiones = {k: dec.Decision(**{"id": k, **{c: v for c, v in (d or {}).items()
                                                 if c in campos}})
                  for k, d in rev["decisiones"].items()}
    if cliente is None:
        from nucleo.lean.client import LeanClient
        from nucleo.rutas import RAIZ
        cliente = LeanClient(project_path=str(RAIZ))
    result = await cliente.check_code(rev["fichero"], exigir_teorema=True, fiel=True,
                                      hipotesis=True)
    if not getattr(result, "auditoria_completa", False) \
            or not (getattr(result, "hipotesis", None) or {}).get("completa"):
        return None             # sin la lectura que se vino a buscar, se queda la de antes
    dicho = dictaminar(result, lectura, formal, decisiones,
                       motivo_comp=rev.get("motivo_composicion") or "",
                       contradictorias="theorem hipotesis_contradictorias" in rev["fichero"],
                       grafo=grafo, hoja=rev.get("hoja"))
    propios = {c.name for c in fields(RevisionTexto)}
    nueva = RevisionTexto(**{**{c: v for c, v in rev.items() if c in propios}, **dicho,
                             "lectura": lectura.a_dict(), "formal": formal.a_dict(),
                             "decisiones": {k: asdict(v) for k, v in decisiones.items()},
                             "releida_de": de or rev.get("releida_de") or "antes"})
    logger.info("revisor: «%s» leída otra vez en %.0f s", nombre, time.time() - t0)
    if grabar:
        _grabar(nueva, texto, nombre)
    return nueva


def por_leer(rev: dict) -> bool:
    """¿Es una revisión que no dice de qué depende cada paso (las de antes del 19-12-2026, o
    una en que Lean no terminó esa lectura), y Lean lo puede leer ahora en el fichero que
    quedó grabado?"""
    from nucleo.revisor.documento import SE_SIGUEN
    cerrados = [d for d in ((rev or {}).get("decisiones") or {}).values()
                if d.get("certificado") and d.get("estado") in SE_SIGUEN]
    return bool((rev or {}).get("fichero") and cerrados
                and all(d.get("usa") is None for d in cerrados))


def releer_sync(rev: dict, texto: str = "", nombre: str = "", **kw) -> Optional[RevisionTexto]:
    """`releer` para la página, en su propio hilo (`revisar_texto_sync`)."""
    return _en_su_hilo(lambda: releer(rev, texto, nombre, **kw))


def revisar_texto_sync(nucleo, texto: str, nombre: str = "", **kw) -> RevisionTexto:
    """Para la página: en su propio hilo, con su propio bucle y sin tope de tiempo
    (`nucleo/hilo.py`)."""
    return _en_su_hilo(lambda: revisar_texto(nucleo, texto, nombre, **kw))


def _en_su_hilo(corrutina_de):
    from nucleo.hilo import en_su_hilo
    return en_su_hilo(corrutina_de)
