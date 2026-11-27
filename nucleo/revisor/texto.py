# -*- coding: utf-8 -*-
"""Revisar una prueba escrita en texto, LaTeX o PDF, de punta a punta (20-11-2026).

    1 leer          una llamada: enunciado y pasos con ámbito (`lectura.py`)
    2 formalizar    una llamada: proposiciones en JSON; Python monta (`formal.py`)
    3 decidir       sin modelo: la sesión busca paso a paso (`decidir.py`)
    4 certificar    sin modelo: UN fichero, leído declaración por declaración
    5 decir         dos veredictos separados: la prueba y el enunciado

LOS DOS VEREDICTOS
------------------
La prueba:   bien_hecha   cada paso se sigue con tácticas locales y la
                          composición de tus pasos compila con axiomas estándar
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
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Optional

from nucleo.revisor import decidir as dec
from nucleo.revisor.formal import Declaracion, Formal, enunciado, formalizar
from nucleo.revisor.lectura import Lectura, leer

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


def _grabar(rev: RevisionTexto, texto: str, nombre: str) -> None:
    try:
        ruta = _ruta_grabacion()
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        fila = {"ts": datetime.now().isoformat(timespec="seconds"), "nombre": nombre,
                "texto": texto[:20000], **rev.a_dict()}
        with io.open(ruta, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    except Exception as e:                                      # noqa: BLE001
        logger.warning("revisor: no se grabó la revisión (%s)", e)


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
               motivo_sin_composicion: str = "", riesgos: tuple = ()) -> tuple:
    """(veredicto de la prueba, del enunciado, resumen en español).

    `citados`: las fuentes de los resultados que la prueba cita y que Lean tomó
    como hipótesis. Con ellos, todo lo que se certifica es RELATIVO a lo
    citado, y se dice. `supuestas`: las estructuras que se supusieron sobre los
    tipos abstractos (`decidir._suponer_instancia`): también se dicen en el
    veredicto, no solo en un aviso (21-11-2026, la revisión adversarial)."""
    af = _afirmaciones(decisiones)
    # «tus N pasos» son los de la persona: el pegamento, la base y el paso de una
    # inducción y el cierre de un caso son piezas de la estructura (21-11-2026)
    tuyos = [k for k in af if not dec.frase_de_estructura(k)]
    n = len(tuyos)
    # un contraejemplo CERTIFICADO manda aunque no se llegara a mirar todo (certificar
    # ya exige la auditoría entera): antes salía «no se pudo» y se perdía (code-review)
    if any(d.estado == "no_se_sigue" and d.certificado for d in af.values()):
        prueba = "no_se_sigue"
    elif any(d.estado == "no_se_miro" for d in af.values()) or not cert.get("auditoria_completa"):
        prueba = "no_se_pudo"
    elif (cert.get("composicion_certificada") and not vacuo and not citas_sin_hipotesis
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
    elif cert.get("composicion_certificada") or cert.get("enunciado_directo_certificado"):
        enun = "verdadero_relativo" if (citados or supuestas or aritmetica) else "verdadero"
    elif cert.get("enunciado_falso_certificado"):
        enun = "falso"
    else:
        enun = "no_decidido"
    frases = []
    if prueba == "bien_hecha" and citados:
        frases.append("Tu prueba está bien hecha RELATIVA A LO QUE CITA: Lean comprobó "
                      "que cada uno de tus %d pasos se sigue de lo anterior y de los "
                      "resultados citados (%s), que toma como hipótesis sin "
                      "demostrarlos, y que juntos dan la conclusión."
                      % (n, ", ".join(citados)))
    elif prueba == "bien_hecha":
        frases.append("Tu prueba está bien hecha: Lean comprobó cada uno de tus %d pasos "
                      "con lo que tenía delante y que, juntos, dan la conclusión." % n)
    elif prueba == "no_se_sigue":
        malos = [k for k, d in af.items() if d.estado == "no_se_sigue" and d.certificado]
        frases.append("%s no se sigue: %s. Lean encontró un caso en que lo de delante "
                      "se cumple y %s no." % (
                          ("Un paso", "el " + malos[0], "el paso") if malos[0] in tuyos else
                          ("Algo de la estructura", _nombre_de(malos[0]), "eso")))
        sin_mirar = [k for k, d in af.items() if d.estado == "no_se_miro"]
        if sin_mirar:
            frases.append("No se llegó a mirar todo (%s): puede haber más." % ", ".join(
                k if k in tuyos else _nombre_de(k) for k in sin_mirar))
    elif prueba == "sin_decidir":
        nd = [k for k, d in af.items() if d.estado not in VALIDOS or not d.certificado]
        if nd:
            nd_tuyos = [k for k in nd if k in tuyos]
            partes = (["%d de tus %d pasos (%s)" % (len(nd_tuyos), n, ", ".join(nd_tuyos))]
                      if nd_tuyos else [])
            partes += [_nombre_de(k) for k in nd if k not in tuyos]
            frases.append("Lean no decidió %s; lo demás se sigue. Esto no dice que tu prueba "
                          "esté incompleta: dice hasta dónde llegan las tácticas automáticas "
                          "de Lean.%s"
                          % (" ni ".join(partes),
                             " (%s.)" % motivo_sin_composicion if motivo_sin_composicion else ""))
        elif motivo_sin_composicion:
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
        frases.append("No se pudo revisar la prueba entera: algo falló antes de que Lean "
                      "terminara de mirar.")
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
    por_aesop = [k for k, d in af.items() if d.estado == "cierto_biblioteca" and d.certificado
                 and k not in por_lema]

    def _quien(ks):
        return "El %s es" % ks[0] if len(ks) == 1 else "Los pasos %s son" % ", ".join(ks)
    if por_lema and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s cierto (lo demuestra un teorema de Mathlib), pero tu razón no se "
                      "comprobó: Lean lo cerró sin usar lo que citas." % _quien(por_lema))
    if por_aesop and prueba in ("bien_hecha", "sin_decidir"):
        frases.append("%s cierto, pero tu razón no se comprobó: Lean lo cerró con una "
                      "búsqueda automática (aesop) que no dice qué usó." % _quien(por_aesop))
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
    condiciones = ([ "si lo son los resultados citados"] if citados else []) + (
        ["con las estructuras supuestas"] if supuestas else []) + (
        ["con la aritmética de Lean (%s)" % ", ".join(aritmetica)] if aritmetica else [])
    frases.append({
        "verdadero": "El enunciado es verdadero: Lean lo demostró.",
        "verdadero_relativo": "El enunciado es verdadero %s: Lean lo demostró así."
                              % " y ".join(condiciones),
        "falso": "El enunciado es falso: Lean encontró un contraejemplo y lo comprobó.",
        "vacuo": "Ojo: las hipótesis del enunciado se contradicen, así que cualquier cosa "
                 "se sigue de ellas.",
        "no_decidido": "Si el enunciado es verdadero, Lean no lo decidió.",
    }[enun])
    return prueba, enun, " ".join(frases)


async def revisar_texto(nucleo, texto: str, nombre: str = "",
                        lectura: Optional[Lectura] = None, formal: Optional[Formal] = None,
                        cliente=None, sesion=None, grabar: bool = True) -> RevisionTexto:
    t0 = time.time()
    gasto = []
    if lectura is None:
        lectura = await leer(nucleo, texto, nombre)
        gasto.append(lectura.gasto)
    if lectura.error:
        rev = RevisionTexto("no_se_pudo", "no_decidido", lectura.error,
                            lectura=lectura.a_dict(), gasto=gasto)
        if grabar:
            _grabar(rev, texto, nombre)
        return rev
    if formal is None:
        formal = await formalizar(nucleo, lectura)
        gasto.append(formal.gasto)
    if formal.error:
        rev = RevisionTexto("no_se_pudo", "no_decidido", formal.error,
                            lectura=lectura.a_dict(), formal=formal.a_dict(), gasto=gasto)
        if grabar:
            _grabar(rev, texto, nombre)
        return rev
    try:
        return await _revisar_con_lean(lectura, formal, texto, nombre, gasto, t0, cliente,
                                       sesion, grabar, grafo=getattr(nucleo, "_graph", None))
    except Exception as e:                                      # noqa: BLE001
        # 21-11-2026 (la revisión adversarial): si algo lanzaba aquí —la sesión de
        # Lean muerta a mitad, un fallo nuestro al montar el fichero—, no se
        # grababa nada y se perdían la lectura y la formalización, pagadas
        logger.exception("revisor: falló la parte de Lean")
        rev = RevisionTexto("no_se_pudo", "no_decidido",
                            "No se pudo revisar: falló la parte de Lean (fallo nuestro, no de "
                            "la prueba): %s" % " ".join(str(e).split())[:300],
                            lectura=lectura.a_dict(), formal=formal.a_dict(), gasto=gasto,
                            segundos=round(time.time() - t0, 1))
        if grabar:
            _grabar(rev, texto, nombre)
        return rev


async def _revisar_con_lean(lectura: Lectura, formal: Formal, texto: str, nombre: str,
                            gasto: list, t0: float, cliente, sesion, grabar: bool,
                            grafo=None) -> RevisionTexto:
    """Todo lo de después de formalizar: la base, la pasada previa, cada paso, el
    enunciado y el fichero final. Con UN plazo para todo (21-11-2026: el de
    `decidir` dejaba fuera la pasada previa y el enunciado)."""
    from nucleo.revisor.formal import normalizar_objetos
    # con el texto de la persona: lo que el modelo volvió a introducir y ella no
    # (el «mismo k» del 21-11-2026) habla del objeto que ya había
    normalizar_objetos(formal, lectura, texto)
    modulos = dec.modulos_que_existen(dec.MODULOS_BASE + list(formal.modulos))
    avisos = [m for m in formal.modulos if m not in modulos]
    if avisos:
        avisos = ["La formalización pidió módulos que esta Mathlib no tiene: %s."
                  % ", ".join(avisos)]
    propia = sesion is None
    if propia:
        from nucleo.lean.sesion import SesionLean
        sesion = SesionLean().abrir()
    try:
        env, modulos, motivo = dec.reparar_cabecera(sesion, modulos, formal)
        if env is None:
            decisiones = {p.id: dec.Decision(id=p.id, estado="no_se_miro", nota=motivo)
                          for p in lectura.pasos}
            rev = RevisionTexto("no_se_pudo", "no_decidido",
                                "No se pudo revisar: %s." % motivo,
                                lectura=lectura.a_dict(), formal=formal.a_dict(),
                                decisiones={k: asdict(v) for k, v in decisiones.items()},
                                modulos=modulos, gasto=gasto, avisos=avisos,
                                segundos=round(time.time() - t0, 1))
            # 20-11-2026: este camino no grababa, y la formalización (dos llamadas
            # pagadas) se perdió: sin ella no se pudo ver qué nombre rompía la base
            if grabar:
                _grabar(rev, texto, nombre)
            return rev
        limite = time.time() + dec.TIEMPO_MAXIMO_POR_PRUEBA
        # las instancias que piden los pasos sobre tipos abstractos, a la base
        # ANTES de decidir: todas las declaraciones llevan así la misma base
        dec.cosechar_instancias(sesion, env, lectura, formal, limite=limite)
        decisiones = dec.decidir(sesion, env, lectura, formal, limite=limite)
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
        # sin una hipótesis que la formalización perdió, un contraejemplo del
        # enunciado no lo es: podría no cumplirla (la revisión adversarial, 21-11)
        testigo, falla = ({}, "") if (t_directo or abstracto or not a_tiempo
                                      or formal.hipotesis_fuera) else \
            dec.buscar_contraejemplo(sesion, env, en)
        # los convenios del enunciado, como Lean lo elaboró (el equipo rojo, 21-11)
        r_en = sesion.comando(dec._cmd(en.texto("sorry")), env=env)
        riesgos = (dec.riesgos_de_convenio(dec.constantes_del_enunciado(sesion, r_en.env,
                                                                         en.nombre))
                   if r_en.env is not None else [])
    finally:
        if propia:
            try:
                sesion.cerrar()
            except Exception:                                   # noqa: BLE001
                pass
    compuesto, motivo_comp = dec.composicion(lectura, formal, decisiones)
    extras = (dv.texto(t_vacuo),) if t_vacuo else ()
    texto_lean = dec.fichero(modulos, decisiones, compuesto, formal, falla, t_directo, extras)
    if cliente is None:
        from nucleo.lean.client import LeanClient
        from nucleo.rutas import RAIZ
        cliente = LeanClient(project_path=str(RAIZ))
    result = await cliente.check_code(texto_lean, exigir_teorema=True, fiel=True)
    cert = dec.leer_fichero(result, decisiones)
    # «se contradicen», solo con la auditoría entera y axiomas de Lean: una declaración
    # que falla en el fichero entra con `sorryAx` y SIGUE en la lista (21-11-2026,
    # code-review: con estar en la lista bastaba)
    from nucleo.lean.client import AXIOMAS_DE_LEAN
    ax_vacuo = (getattr(result, "axiomas", {}) or {}).get("hipotesis_contradictorias")
    vacuo = (bool(t_vacuo) and bool(getattr(result, "auditoria_completa", False))
             and ax_vacuo is not None and not set(ax_vacuo) - AXIOMAS_DE_LEAN)
    # LO QUE SE ARRASTRA, DESDE LO CERTIFICADO (21-11-2026, code-review): en la sesión
    # un contraejemplo puede salir y el compilado final no confirmarlo; lo de detrás
    # quedaba «se sigue de pX, que no se sigue» con pX ya «no decidido»
    dec.propagar(lectura, decisiones, solo_certificados=True)
    # y los de cada declaración del fichero, que la auditoría ya trae
    usa = (getattr(result, "constantes", {}) or {}).get("declaraciones") or {}
    riesgos = sorted(set(riesgos) | {r for x in usa.values()
                                     for r in dec.riesgos_de_convenio(x.get("enunciado"))})
    # cada paso con su aritmética: lo que se afirme de él vale CON ella, y se dice
    for d in decisiones.values():
        # `de_lean` y no `nombre`: `nombre` es el de la revisión, el que se graba
        # (21-11-2026: lo tapaba, y las revisiones se grababan como «pegamento»)
        de_lean = (d.declaracion or {}).get("nombre")
        arit = [r for r in dec.riesgos_de_convenio((usa.get(de_lean) or {}).get("enunciado"))
                if r in dec.ARITMETICA] if de_lean else []
        if arit:
            d.convenios = arit
            if d.estado in VALIDOS:
                d.nota = ("Se sigue con la aritmética de Lean (%s: en ℕ, 0 − 1 = 0): si tu "
                          "paso habla de enteros o de reales, así no está comprobado. %s"
                          % (", ".join(arit), d.nota)).strip()
    if set(riesgos) & set(dec.ARITMETICA):
        # un «se contradice» que puede ser solo de la aritmética de Lean no se afirma
        for d in decisiones.values():
            if d.estado == "vacuo":
                d.estado, d.certificado = "no_decidido", False
                d.nota = ("Lo que este paso tiene delante parece contradecirse, pero puede "
                          "ser solo por la aritmética de Lean (%s): no se decide."
                          % ", ".join(r for r in riesgos if r in dec.ARITMETICA))
    # lo que Lean usó en cada paso certificado y en la prueba entera, al grafo
    lo_usado, en_el_grafo, dibujo = la_vuelta(
        decisiones, getattr(result, "constantes", None),
        ["por_tus_pasos"] if cert.get("composicion_certificada") else [], grafo)
    fuentes = tuple(fu or c_id for c_id, _p, fu in formal.citados)
    from nucleo.revisor.formal import avisos_de_citas, citas_que_no_valen
    sin_hip = tuple(fu for _id, fu, _m in citas_que_no_valen(formal))
    for a in avisos_de_citas(formal):
        if a not in formal.avisos:
            formal.avisos.append(a)
    supuestas = tuple(v.tipo for v in formal.abstractos if v.nombre.startswith("inst_nle_"))
    prueba, enun, resumen = veredictos(decisiones, cert, vacuo, fuentes, sin_hip, supuestas,
                                       motivo_comp, riesgos)
    rev = RevisionTexto(prueba, enun, resumen, lectura=lectura.a_dict(),
                        formal=formal.a_dict(),
                        decisiones={k: asdict(v) for k, v in decisiones.items()},
                        composicion=compuesto, motivo_composicion=motivo_comp,
                        modulos=modulos, fichero=texto_lean,
                        testigo_del_enunciado=testigo if enun == "falso" else {},
                        gasto=gasto, segundos=round(time.time() - t0, 1), avisos=avisos,
                        lo_que_lean_uso=lo_usado, en_el_grafo=en_el_grafo, dibujo=dibujo)
    if grabar:
        _grabar(rev, texto, nombre)
    return rev


def revisar_texto_sync(nucleo, texto: str, nombre: str = "", **kw) -> RevisionTexto:
    """Para la página: en su propio hilo y con su propio bucle, SIN tope de
    tiempo (el de `Nucleo._en_un_hilo` no corta: tira el resultado tras gastar)."""
    import asyncio
    caja: dict = {}

    def _corre():
        try:
            caja["r"] = asyncio.run(revisar_texto(nucleo, texto, nombre, **kw))
        except Exception as e:                                  # noqa: BLE001
            caja["e"] = e
    h = threading.Thread(target=_corre, daemon=True)
    h.start()
    h.join()
    if "e" in caja:
        raise caja["e"]
    return caja["r"]
