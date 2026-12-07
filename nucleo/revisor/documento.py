# -*- coding: utf-8 -*-
"""El documento entero: lo que dicen, juntas, las revisiones de sus pruebas (27-11-2026).

El Verificador revisa una a una las pruebas de un documento, cada una con Lean, y el
informe en PDF las ponía en fila. Faltaba lo que pide quien revisa un artículo:

  · un VEREDICTO DEL DOCUMENTO en pocas frases;
  · cuántos pasos de cada prueba certificó Lean, y cuáles no decidió;
  · qué resultados CITADOS se tomaron como hipótesis: son lo que una persona tiene que
    comprobar contra su fuente, porque el sistema no lo hace;
  · qué conviene mirar, pieza a pieza.

Todo sale de las decisiones de Lean que ya están en cada revisión: aquí no opina ningún
modelo. Lo mismo que dio a mano la verificación del paper modelo (27-11),
ahora para cualquier documento.
"""
from __future__ import annotations

import re
from collections import Counter

from nucleo.revisor.decidir import BIEN, frase_de_estructura

#: estados que no son un juicio sobre un paso: un supuesto abre un caso o un absurdo,
#: y un objeto solo se introduce
NO_SE_JUZGAN = ("supuesto", "objeto")
#: lo que cuenta como «se sigue» para «bien hecha» (`texto.VALIDOS`)
SE_SIGUEN = BIEN + ("trivial", "cierto_biblioteca")
#: lo que Lean certifica que NO se sigue, con un contraejemplo. Un hueco de cita
#: (`no_se_sigue_de_lo_citado`) va aparte, en `huecos_de_cita`: no se sigue de lo que la
#: prueba cita, que no es lo mismo (29-11-2026, el guardián del camino: se contaba en los
#: dos sitios, y la frase del documento lo llamaba «no se sigue» sin más)
REFUTADOS = ("no_se_sigue",)


def _es_paso(pid: str, d: dict) -> bool:
    """Un paso de la persona (no el pegamento, la inducción ni el cierre de un caso)."""
    return not frase_de_estructura(pid) and (d or {}).get("estado") not in NO_SE_JUZGAN


def _orden(pid: str):
    """p2 antes que p10, y p1.r1 detrás de p1."""
    return [int(x) if (x.isdecimal() and x.isascii()) else x
            for x in re.split(r"([0-9]+)", pid)]


def enlaces_de(rev: dict) -> list:
    """Los hechos que el sistema escribió desde el texto para unir pasos
    (`revisor/enlace.py`): [(paso, fuente)]."""
    return [(e.get("paso", ""), " ".join(str(e.get("fuente") or e.get("id") or "").split()))
            for e in (rev.get("formal") or {}).get("enlaces") or [] if isinstance(e, dict)]


def _citados(rev: dict) -> list:
    """[(id, fuente)] de lo que la formalización tomó de fuera."""
    out = []
    for c in (rev.get("formal") or {}).get("citados") or []:
        if isinstance(c, dict):
            out.append((c.get("id") or "", c.get("fuente") or c.get("id") or ""))
        elif c:
            c = list(c)
            out.append((c[0], c[2] if len(c) > 2 and c[2] else c[0]))
    return out


def hechos_de(rev: dict) -> list:
    """TODO lo que el sistema escribió desde el texto y Lean toma sin comprobar: los hechos
    de enlace y los «hecho del texto»/«hecho estándar» de la formalización (28-11-2026: estos
    salían como resultados citados). [(paso o "", fuente)]."""
    from nucleo.revisor.enlace import es_enlace, es_hecho
    out = enlaces_de(rev)
    out += [("", " ".join(str(fu).split())) for c_id, fu in _citados(rev)
            if es_hecho(c_id, fu) and not es_enlace(c_id)]
    return out


def citas_de(rev: dict) -> list:
    """Las fuentes de los resultados que la prueba CITA, en su orden y sin repetir (sin los
    hechos que escribió el sistema: van en `hechos_de`)."""
    from nucleo.revisor.enlace import es_hecho
    out = []
    for c_id, fuente in _citados(rev):
        if es_hecho(c_id, fuente):
            continue
        fuente = " ".join(str(fuente).split())
        if fuente and fuente not in out:
            out.append(fuente)
    return out


def fila(pieza: dict, rev: dict) -> dict:
    """Lo que dice de UNA prueba su revisión, contado."""
    dec = rev.get("decisiones") or {}
    pasos = {k: d for k, d in dec.items() if _es_paso(k, d)}

    def suelto(d):
        # LAS NOCIONES SUELTAS (28-11-2026): el paso usa una noción que nada de lo de
        # delante menciona. No es un hueco de la prueba ni un límite de Lean: el modelo
        # no escribió el hecho que lo une con lo anterior. Van aparte de los refutados
        # y de los sin decidir (25 de 28 en la Prop. 4.1 con Haiku)
        return bool(d.get("sueltas")) and d.get("estado") in ("no_decidido",
                                                               "no_se_sigue_de_lo_citado")

    def con(*estados):
        return sorted((k for k, d in pasos.items()
                       if d.get("estado") in estados and not suelto(d)), key=_orden)

    formal = rev.get("formal") or {}
    return {
        "titulo": pieza.get("titulo") or "Prueba",
        "prueba": rev.get("veredicto_prueba") or "no_se_pudo",
        "enunciado": rev.get("veredicto_enunciado") or "no_decidido",
        "pasos": len(pasos),
        # «se siguen» y «no se siguen», por separado: juntos, «certificó 36 de 36»
        # sonaba a que todo se seguía (27-11-2026)
        "certificados": sum(1 for d in pasos.values()
                            if d.get("certificado") and d.get("estado") in SE_SIGUEN),
        "refutados": sum(1 for d in pasos.values()
                         if d.get("certificado") and d.get("estado") in REFUTADOS
                         and not suelto(d)),
        "sueltos": sorted((k for k, d in pasos.items() if suelto(d)), key=_orden),
        "no_se_siguen": con("no_se_sigue"),
        "huecos_de_cita": con("no_se_sigue_de_lo_citado"),
        "sin_decidir": con("no_decidido", "no_se_miro"),
        "no_formalizados": con("no_formalizado"),
        "dependen_de_falso": con("depende_de_falso"),
        "estructura_sin_certificar": sorted(
            (k for k, d in dec.items() if frase_de_estructura(k) and not d.get("certificado")),
            key=_orden),
        "citas": citas_de(rev),
        # todo lo que escribió el sistema y Lean toma sin comprobar (enlaces y hechos de
        # la formalización), aparte de lo que la prueba cita
        "enlaces": hechos_de(rev),
        "con_enlace": sorted((k for k, d in pasos.items()
                              if d.get("estado") == "se_sigue_con_enlace"
                              and d.get("certificado")), key=_orden),
        "sin_tu_razon": sorted((k for k, d in pasos.items()
                                if d.get("estado") == "cierto_biblioteca"
                                and d.get("certificado")), key=_orden),
        "abstractos": len(formal.get("abstractos") or []),
        # lo demás de lo que depende lo comprobado (29-11-2026): los supuestos que la
        # lectura tomó del documento y las estructuras que se supusieron
        "del_documento": [h.get("dice", "") for h in
                          (rev.get("lectura") or {}).get("hipotesis") or []
                          if isinstance(h, dict) and h.get("del_contexto")],
        "supuestas": [v.get("tipo", "") for v in formal.get("abstractos") or []
                      if isinstance(v, dict) and str(v.get("nombre", "")).startswith("inst_nle_")],
        # «verdadero con la aritmética de Lean» (resta truncada, división entera): el
        # veredicto de la prueba lo dice en su resumen
        "aritmetica": "aritmética de Lean" in (rev.get("resumen") or ""),
        "segundos": round(float(rev.get("segundos") or 0)),
    }


def titulo_condicionado(f: dict):
    """(título, color) de una prueba «bien hecha» que toma algo de fuera, o None. UNA SOLA
    FUNCIÓN para el PDF, la página y la tabla del documento (la revisión de los mensajes,
    29-11-2026: los tres lo decían de tres maneras, y el ámbar callaba las citas):
      · con hechos que escribió el sistema, ámbar: «se sigue, si valen…»;
      · con citas, supuestos del documento o estructuras supuestas, verde y relativa."""
    if f.get("prueba") != "bien_hecha":
        return None
    rel = relativa_a(f)
    n = len(f.get("enlaces") or [])
    if n:
        return ("La prueba se sigue, si %s que escribió el sistema%s"
                % ("vale el hecho" if n == 1 else "valen los %d hechos" % n,
                   " (y es relativa a %s)" % rel if rel else ""), "ambar")
    if rel:
        return ("La prueba está bien hecha, relativa a %s" % rel, "verde")
    return None


def relativa_a(f: dict) -> str:
    """Para una prueba «bien hecha» sin hechos del sistema: de qué es relativa, en una frase
    corta («lo que cita y los supuestos del documento»), o ""."""
    de = ((["lo que cita"] if f.get("citas") else [])
          + (["los supuestos del documento"] if f.get("del_documento") else [])
          + (["las estructuras supuestas"] if f.get("supuestas") else [])
          + (["la aritmética de Lean"] if f.get("aritmetica") else []))
    return " y ".join([", ".join(de[:-1]), de[-1]]) if len(de) > 1 else (de[0] if de else "")


def de_lo_que_depende(f: dict) -> list:
    """Lo que una prueba toma de fuera sin comprobarlo, en palabras: lo citado, los hechos
    que escribió el sistema, los supuestos del documento y las estructuras supuestas."""
    return ((["los resultados citados"] if f.get("citas") else [])
            + (["los hechos que escribió el sistema"] if f.get("enlaces") else [])
            + (["los supuestos del documento"] if f.get("del_documento") else [])
            + (["las estructuras supuestas"] if f.get("supuestas") else [])
            + (["la aritmética de Lean"] if f.get("aritmetica") else []))


def resumen(revisiones: list) -> dict:
    """`revisiones`: [(pieza, revisión)], como las recibe el informe en PDF."""
    filas = [fila(p, r) for p, r in revisiones]
    citas = []
    for f in filas:
        citas += [c for c in f["citas"] if c not in citas]
    return {
        "n": len(filas),
        "filas": filas,
        "por_prueba": Counter(f["prueba"] for f in filas),
        "por_enunciado": Counter(f["enunciado"] for f in filas),
        "pasos": sum(f["pasos"] for f in filas),
        "certificados": sum(f["certificados"] for f in filas),
        "refutados": sum(f["refutados"] for f in filas),
        "huecos": sum(len(f["huecos_de_cita"]) for f in filas),
        "sueltos": sum(len(f["sueltos"]) for f in filas),
        # cerrados con un lema de Mathlib que no dice qué usó: se siguen, pero la razón de
        # la persona no se comprobó (el guardián del camino, 29-11-2026)
        "sin_tu_razon": sum(1 for f in filas for _k in f.get("sin_tu_razon") or []),
        "enlaces": sum(len(f.get("enlaces") or []) for f in filas),
        "con_enlace": sum(len(f.get("con_enlace") or []) for f in filas),
        "citas": citas,
        "con_abstractos": sum(1 for f in filas if f["abstractos"]),
    }


def _n(k: int, uno: str, varios: str) -> str:
    return "%d %s" % (k, uno if k == 1 else varios)


def frases(res: dict) -> list:
    """El veredicto del documento, en frases cortas y solo con lo que decidió Lean."""
    if not res["n"]:
        return ["No se revisó ninguna prueba."]
    p, e = res["por_prueba"], res["por_enunciado"]
    out = []
    partes = []
    if p["bien_hecha"]:
        # «bien hecha» sin más solo si no toma nada de fuera (el guardián del camino)
        relativas = sum(1 for f in res["filas"] if f["prueba"] == "bien_hecha"
                        and de_lo_que_depende(f))
        partes.append("%s bien hecha%s%s" % (
            _n(p["bien_hecha"], "está", "están"), "" if p["bien_hecha"] == 1 else "s",
            "" if not relativas else
            " (relativa%s a lo que toma%s de fuera)" % (("", "") if p["bien_hecha"] == 1
                                                        else ("s", "n"))
            if relativas == p["bien_hecha"] else
            " (%d de ellas, relativas a lo que toman de fuera)" % relativas))
    if p["no_se_sigue"]:
        partes.append("%s un paso que no se sigue" % _n(p["no_se_sigue"], "tiene", "tienen"))
    if p["sin_decidir"]:
        partes.append("%s sin decidir del todo" % _n(p["sin_decidir"], "queda", "quedan"))
    if p["no_se_pudo"]:
        partes.append("%s revisar" % _n(p["no_se_pudo"], "no se pudo", "no se pudieron"))
    otros = res["n"] - sum(p[k] for k in ("bien_hecha", "no_se_sigue", "sin_decidir",
                                         "no_se_pudo"))
    if otros:   # una revisión guardada por otra versión, con otro veredicto
        partes.append("%s un veredicto que este informe no reconoce" % _n(otros, "tiene", "tienen"))
    out.append("De %s, %s." % (_n(res["n"], "prueba revisada", "pruebas revisadas"),
                               ", ".join(partes[:-1]) + (" y " if len(partes) > 1 else "")
                               + partes[-1]))
    # LOS QUE SOLO SE SIGUEN CON UN HECHO DE ENLACE, aparte: dependen de algo que Lean no
    # comprobó (el guardián del camino, 28-11-2026)
    con_enlace = res.get("con_enlace") or 0
    sin_razon = res.get("sin_tu_razon") or 0
    matices = (["%s, solo con un hecho de enlace que nadie ha comprobado"
                % ("uno de ellos" if con_enlace == 1 else "%d de ellos" % con_enlace)]
               if con_enlace else []) + (
               ["%s, con un lema de Mathlib que no comprueba tu razón"
                % ("uno" if sin_razon == 1 else "%d" % sin_razon)] if sin_razon else [])
    out.append("Lean comprobó que se siguen %d de los %d pasos de esas pruebas%s%s%s."
               % (res["certificados"], res["pasos"],
                  " (%s)" % "; ".join(matices) if matices else "",
                  "; en %s encontró un contraejemplo: no se sigue%s"
                  % (_n(res["refutados"], "paso", "pasos"),
                     "" if res["refutados"] == 1 else "n") if res["refutados"] else "",
                  "; en %s certificó que no se sigue%s de lo que cita%s"
                  % (_n(res.get("huecos") or 0, "paso", "pasos"),
                     "" if res.get("huecos") == 1 else "n",
                     "" if res.get("huecos") == 1 else "n")
                  if res.get("huecos") else ""))
    if res.get("sueltos"):
        out.append("En %s, lo que se afirma usa una noción que nada de lo de delante "
                   "menciona: el hecho que lo une con lo anterior no quedó escrito en Lean. "
                   "No es un límite de Lean ni dice que la prueba esté mal."
                   % _n(res["sueltos"], "paso", "pasos"))
    enun = []
    if e["verdadero"]:
        enun.append("%s (Lean los demostró)" % _n(e["verdadero"], "verdadero", "verdaderos"))
    if e["verdadero_relativo"]:
        # de cada prueba, lo suyo: lo que de verdad toman de fuera ESAS pruebas (no solo
        # las citas: también los hechos del sistema, los supuestos del documento y las
        # estructuras supuestas; el guardián del camino, 29-11-2026)
        depende = []
        for f in res["filas"]:
            if f["enunciado"] == "verdadero_relativo":
                depende += [x for x in de_lo_que_depende(f) if x not in depende]
        enun.append("%s si lo es lo que toma%s de fuera (%s)"
                    % (_n(e["verdadero_relativo"], "verdadero", "verdaderos"),
                       "" if e["verdadero_relativo"] == 1 else "n",
                       " y ".join([", ".join(depende[:-1]), depende[-1]]) if len(depende) > 1
                       else (depende[0] if depende else "lo que se supuso")))
    if e["falso"]:
        enun.append("%s con un contraejemplo certificado" % _n(e["falso"], "falso", "falsos"))
    if e["vacuo"]:
        enun.append(_n(e["vacuo"], "vacuo", "vacuos"))
    if e["no_decidido"]:
        enun.append("%s sin decidir" % _n(e["no_decidido"], "enunciado", "enunciados"))
    if enun:
        out.append("Enunciados: %s." % "; ".join(enun))
    huecos = [f["titulo"] for f in res["filas"] if f["huecos_de_cita"]]
    if huecos:
        out.append("En %s hay pasos que no se siguen de lo que tienen delante tal como está "
                   "escrito: falta una cita o una definición; no es un contraejemplo al "
                   "resultado (%s)." % (_n(len(huecos), "prueba", "pruebas"),
                                                        ", ".join(huecos)))
    if res["citas"]:
        out.append("Las pruebas citan %s que el sistema toma como hipótesis: que digan lo que "
                   "se les atribuye lo tiene que comprobar una persona contra su fuente."
                   % _n(len(res["citas"]), "resultado", "resultados distintos"))
    if res.get("enlaces"):
        uno = res["enlaces"] == 1
        out.append("El sistema escribió desde el texto %s que las pruebas usan sin demostrar "
                   "(hechos del texto o estándar; %s). Lean %s toma como hipótesis: %s en el "
                   "informe de cada prueba y una persona tiene que comprobar que %s lo que el "
                   "texto quería."
                   % (_n(res["enlaces"], "hecho", "hechos"),
                      "a veces, para unir un paso con lo anterior" if uno else
                      "algunos, para unir un paso con lo anterior",
                      "lo" if uno else "los", "está" if uno else "están",
                      "dice" if uno else "dicen"))
    if res["con_abstractos"]:
        out.append("En %s hay nociones que Mathlib no tiene y que entraron como abstractas: "
                   "ahí Lean comprueba la lógica de la prueba, no esas nociones."
                   % _n(res["con_abstractos"], "prueba", "pruebas"))
    return out


def para_revisar(res: dict) -> list:
    """Lo que conviene mirar, pieza a pieza: (título, frase). Con el verbo concordado con
    cuántos pasos nombra (la revisión de los mensajes, 29-11-2026)."""
    out = []
    for f in res["filas"]:
        t = f["titulo"]

        def uno(lista) -> bool:
            return len(lista) == 1
        if f["no_se_siguen"]:
            k = f["no_se_siguen"]
            out.append((t, "Lean encontró un contraejemplo para %s: %s." % (
                ", ".join(k), "el paso no se sigue de lo que tiene delante" if uno(k)
                else "esos pasos no se siguen de lo que tienen delante")))
        if f["huecos_de_cita"]:
            k = f["huecos_de_cita"]
            out.append((t, "%s no se %s de lo que cita: falta una cita o una definición "
                           "que lo dé." % (", ".join(k), "sigue" if uno(k) else "siguen")))
        if f["no_formalizados"]:
            k = f["no_formalizados"]
            out.append((t, "%s no se %s escribir en Lean: revisa la lectura de %s."
                           % (", ".join(k), "pudo" if uno(k) else "pudieron",
                              "ese paso" if uno(k) else "esos pasos")))
        if f["sin_decidir"]:
            k = f["sin_decidir"]
            out.append((t, "Lean no decidió %s: las tácticas automáticas no llegaron; no dice "
                           "que %s mal." % (", ".join(k), "el paso esté" if uno(k)
                                            else "los pasos estén")))
        if f.get("sueltos"):
            out.append((t, "%s %s una noción que nada de lo de delante menciona: añade a la "
                           "razón del paso, en la lectura, el hecho que la une con lo anterior."
                           % (", ".join(f["sueltos"]), "usa" if len(f["sueltos"]) == 1
                              else "usan")))
        if f["dependen_de_falso"]:
            k = f["dependen_de_falso"]
            out.append((t, "%s se %s en un paso que no se sigue."
                           % (", ".join(k), "apoya" if uno(k) else "apoyan")))
        if f.get("enlaces"):
            out.append((t, "Comprueba %s que escribió el sistema desde el texto y que Lean "
                           "toma sin comprobar: %s."
                           % ("el hecho" if len(f["enlaces"]) == 1 else
                              "los %d hechos" % len(f["enlaces"]),
                              "; ".join("%s (%s)" % (fu, p) if p else fu for p, fu in f["enlaces"]))))
        if f.get("del_documento"):
            # LOS SUPUESTOS DEL DOCUMENTO, también aquí: lo comprobado vale con ellos
            k = f["del_documento"]
            out.append((t, "La prueba usa %s que la lectura tomó del resto del documento (%s): "
                           "comprueba que el documento %s da así."
                           % ("un supuesto general" if uno(k) else
                              "%d supuestos generales" % len(k),
                              "; ".join("«%s»" % d for d in k), "lo" if uno(k) else "los")))
        if f.get("sin_tu_razon"):
            k = f["sin_tu_razon"]
            out.append((t, "%s se %s con un lema de Mathlib que no dice qué usó: %s, "
                           "pero tu razón no se comprobó."
                           % (", ".join(k), "cerró" if uno(k) else "cerraron",
                              "es cierto" if uno(k) else "son ciertos")))
    return out
