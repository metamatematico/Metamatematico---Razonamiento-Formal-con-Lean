# -*- coding: utf-8 -*-
"""El documento entero: lo que dicen, juntas, las revisiones de sus pruebas (27-11-2026).

El Verificador revisa una a una las pruebas de un documento, cada una con Lean, y el
informe en PDF las ponía en fila. Faltaba lo que pide quien revisa un artículo:

  · un VEREDICTO DEL DOCUMENTO en pocas frases;
  · cuántos pasos de cada prueba certificó Lean, y cuáles no decidió;
  · de esos, cuántos salen de lo que dice el texto, cuántos solo si vale un hecho que
    escribió el sistema, y cuántos no comprobó nadie: los que SON uno de esos hechos y los
    que quedaron vacíos al pasarlos a Lean (19-12-2026, `dependencias.py`);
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

from nucleo.revisor import dependencias as dep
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


def hechos_con_numero(rev: dict) -> list:
    """[{id, numero, paso, fuente}] de lo que puso el sistema: los hechos, con el número con
    que los nombran los rótulos («F2»), y las hipótesis que tu enunciado no trae."""
    from nucleo.revisor.presentar import de_fuera
    paso = {e.get("id"): e.get("paso", "") for e in (rev.get("formal") or {}).get("enlaces") or []
            if isinstance(e, dict)}
    return [{"id": x["nombre"], "numero": x["numero"], "paso": paso.get(x["nombre"], ""),
             "fuente": x["dice"] if x["clase"] == "hecho" else
             "%s (%s)" % (x["dice"], x["lean"][:120])}
            for x in de_fuera(rev) if x["clase"] in ("hecho", "de_mas")]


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
    from nucleo.revisor.decidir import es_razon
    dec = dep.de_la_revision(rev)
    rec = dep.recuento(dec)
    usados = dep.uso_de_los_hechos(dict(rev, decisiones=dec))
    # LO QUE SE CUENTA SON LOS PASOS QUE ESCRIBIÓ LA PERSONA (20-12-2026): las razones de
    # dentro de un paso («p3.r1») salían como pasos («10 de los 21» en una prueba de 17). Las
    # listas de lo que hay que mirar sí las llevan: allí no se pierde nada
    todos = {k: d for k, d in dec.items() if _es_paso(k, d)}
    pasos = {k: d for k, d in todos.items() if not es_razon(k)}

    def suelto(d):
        # LAS NOCIONES SUELTAS (28-11-2026): el paso usa una noción que nada de lo de
        # delante menciona. No es un hueco de la prueba ni un límite de Lean: el modelo
        # no escribió el hecho que lo une con lo anterior. Van aparte de los refutados
        # y de los sin decidir (25 de 28 en la Prop. 4.1 con Haiku)
        return bool(d.get("sueltas")) and d.get("estado") in ("no_decidido",
                                                               "no_se_sigue_de_lo_citado")

    def con(*estados):
        return sorted((k for k, d in todos.items()
                       if d.get("estado") in estados and not suelto(d)), key=_orden)

    from nucleo.revisor.formal import es_estructura
    from nucleo.revisor.presentar import lo_que_puede_cambiar
    formal = rev.get("formal") or {}
    seguidos = [k for c in (dep.LIMPIO, dep.SI_VALE, dep.NO_SE_SABE) for k in rec[c]]
    return {
        "titulo": pieza.get("titulo") or "Prueba",
        "prueba": rev.get("veredicto_prueba") or "no_se_pudo",
        "enunciado": rev.get("veredicto_enunciado") or "no_decidido",
        "pasos": len(pasos),
        # «se siguen» y «no se siguen», por separado: juntos, «certificó 36 de 36»
        # sonaba a que todo se seguía (27-11-2026)
        "certificados": sum(1 for d in pasos.values()
                            if d.get("certificado") and d.get("estado") in SE_SIGUEN),
        # LOS CERTIFICADOS, REPARTIDOS (19-12-2026): de qué dependen. Los «no comprobados»
        # son un hecho del sistema: no se dice que se sigan
        "reparto": rec,
        "se_siguen": sum(len(ks) for c, ks in rec.items() if c not in dep.SIN_COMPROBAR),
        # las razones que Lean cerró sin comprobar lo que dicen, por clase: las cuentas no las
        # llevan, lo que hay que mirar sí (20-12-2026)
        "razones": {c: [k for k in ks if es_razon(k)]
                    for c, ks in dep.recuento(dec, razones=True).items()
                    if c in dep.SIN_COMPROBAR},
        # lo que puso el sistema y algún paso USA; None si no se leyó (una revisión de
        # antes): entonces pueden contar todos los que escribió
        "usados": None if usados is None else sorted(usados),
        "refutados": sum(1 for d in todos.values()
                         if d.get("certificado") and d.get("estado") in REFUTADOS
                         and not suelto(d)),
        # de ellos, los que son una razón: el veredicto los dice aparte (21-12-2026)
        "refutados_razones": sum(1 for k, d in todos.items()
                                 if es_razon(k) and d.get("certificado")
                                 and d.get("estado") in REFUTADOS and not suelto(d)),
        "sueltos": sorted((k for k, d in todos.items() if suelto(d)), key=_orden),
        "no_se_siguen": con("no_se_sigue"),
        "huecos_de_cita": con("no_se_sigue_de_lo_citado"),
        # con un «vacuo» que el compilado final no confirmó, que tampoco está decidido
        "sin_decidir": sorted(con("no_decidido", "no_se_miro")
                              + [k for k in con("vacuo") if not todos[k].get("certificado")],
                              key=_orden),
        # LOS VACUOS, CONTADOS (28-12-2026, leyendo un PDF): el veredicto del documento explicaba 4
        # pasos de 8 y callaba los otros 4, que son los que dicen que algo quedó mal en Lean
        "vacuos": [k for k in con("vacuo") if todos[k].get("certificado")],
        # lo que contestó el modelo al pedirle su prueba (`probar.py`): su opinión, paso a paso
        "segun_el_modelo": {k: str(v or "") for k, v in
                            ((rev.get("pruebas") or {}).get("imposibles") or {}).items()
                            if (dec.get(k) or {}).get("estado") == "no_decidido"},
        "no_formalizados": con("no_formalizado"),
        "dependen_de_falso": con("depende_de_falso"),
        # LO QUE NO ENTRA EN «N de M» (21-12-2026, probando la app con un documento de libro): una
        # razón de dentro de un paso o una pieza de la estructura (la contradicción de un absurdo,
        # la conclusión) que Lean no decidió, o una razón que no se sigue. Sin decirlo, la tabla
        # ponía «1 de 1» al lado de «Lean no decidió todos los pasos»
        "fuera_de_la_cuenta": {
            "sin decidir": sorted((k for k, d in dec.items()
                                   if (es_razon(k) or frase_de_estructura(k))
                                   and d.get("estado") in ("no_decidido", "no_se_miro")),
                                  key=_orden),
            "no se sigue": sorted((k for k, d in todos.items() if es_razon(k)
                                   and d.get("estado") in REFUTADOS + ("no_se_sigue_de_lo_citado",)
                                   and not suelto(d)), key=_orden)},
        "estructura_sin_certificar": sorted(
            (k for k, d in dec.items() if frase_de_estructura(k) and not d.get("certificado")),
            key=_orden),
        "citas": citas_de(rev),
        # todo lo que escribió el sistema y Lean toma sin comprobar (enlaces y hechos de
        # la formalización), aparte de lo que la prueba cita
        "enlaces": hechos_de(rev),
        "hechos": hechos_con_numero(rev),
        "con_enlace": sorted((k for k, d in todos.items()
                              if d.get("estado") == "se_sigue_con_enlace"
                              and d.get("certificado")), key=_orden),
        "sin_tu_razon": sorted((k for k, d in todos.items()
                                if d.get("estado") == "cierto_biblioteca"
                                and d.get("certificado")), key=_orden),
        # la prueba del paso la escribió el modelo (28-12-2026, `probar.py`)
        "con_prueba": sorted((k for k, d in todos.items()
                              if d.get("estado") == "se_sigue_con_prueba"
                              and d.get("certificado")), key=_orden),
        # las definiciones del documento con que se revisó (`hoja.py`)
        "definiciones": sum(1 for d in (rev.get("hoja") or {}).get("definiciones") or []
                            if d.get("aceptada")),
        # con ellas, las razones de dentro de los pasos no van aparte a Lean: no se miraron
        "razones_sin_mirar": sum(len(p.get("hechos") or []) for p in
                                 (rev.get("lectura") or {}).get("pasos") or []
                                 if isinstance(p, dict)) if rev.get("hoja") else 0,
        "abstractos": sum(1 for a in formal.get("abstractos") or []
                          if not es_estructura((a or {}).get("nombre"))),
        # los que se siguen de algo que Lean no confirmó (19-12-2026)
        "apoyados": [k for k in seguidos if dec[k].get("sin_confirmar")],
        # una constante que el texto dice que no depende de algo, y en Lean puede
        "cambian": {k: [x for x in xs if x[2]]
                    for k, xs in lo_que_puede_cambiar(rev).items() if any(x[2] for x in xs)},
        # lo demás de lo que depende lo comprobado (29-11-2026): los supuestos que la
        # lectura tomó del documento y las estructuras que se supusieron
        "del_documento": [h.get("dice", "") for h in
                          (rev.get("lectura") or {}).get("hipotesis") or []
                          if isinstance(h, dict) and h.get("del_contexto")
                          and h.get("en_el_documento") is not False],
        "supuestas": [v.get("tipo", "") for v in formal.get("abstractos") or []
                      if isinstance(v, dict) and str(v.get("nombre", "")).startswith("inst_nle_")],
        # «verdadero con la aritmética de Lean» (resta truncada, división entera): el
        # veredicto de la prueba lo dice en su resumen
        "aritmetica": "aritmética de Lean" in (rev.get("resumen") or ""),
        "segundos": round(float(rev.get("segundos") or 0)),
    }


def cuantos_hechos(f: dict) -> int:
    """Cuántas cosas que puso el sistema cuentan en esta prueba: las que se USAN si Lean lo
    leyó; si no, todas las que escribió."""
    u = f.get("usados")
    return len(f.get("enlaces") or []) if u is None else len(u)


def en_palabras(f: dict) -> str:
    """Los pasos que se siguen, para una casilla: «9 de 14 (5, solo si valen hechos del
    sistema); 2, sin comprobar»."""
    if not f.get("pasos") and f.get("prueba") == "no_se_pudo":
        return "—"                          # «0 de 0» no dice nada
    rec = f.get("reparto") or {}
    si_vale, no_se = (len(rec.get(c) or []) for c in (dep.SI_VALE, dep.NO_SE_SABE))
    sin = sum(len(rec.get(c) or []) for c in dep.SIN_COMPROBAR)
    todos = si_vale == f.get("se_siguen", f["certificados"])     # «2 de 2 (2, solo si…)» sobra
    matices = (["%ssolo si vale%s del sistema" % ("" if todos else "%d, " % si_vale,
                                                  " un hecho" if si_vale == 1 else "n hechos")]
               if si_vale else []) + (
        ["%d, sin leer de qué depende%s" % (no_se, "" if no_se == 1 else "n")] if no_se else [])
    fuera = "".join("; %s: %s" % (que, _lo_de_fuera(ks))
                    for que, ks in (f.get("fuera_de_la_cuenta") or {}).items() if ks)
    return "%d de %d%s%s%s" % (f["se_siguen"] if "se_siguen" in f else f["certificados"],
                               f["pasos"], " (%s)" % "; ".join(matices) if matices else "",
                               "; %d, sin comprobar" % sin if sin else "", fuera)


def _lo_de_fuera(ks) -> str:
    """«la razón p1.r1», «las razones p1.r1 y p2.r1», «la contradicción de la reducción al
    absurdo p1»: con las palabras del resumen de la prueba (`texto._nombre_de`)."""
    from nucleo.revisor.decidir import es_razon
    from nucleo.revisor.texto import _nombre_de
    razones = [k for k in ks if es_razon(k)]
    return dep._y((["la razón %s" % razones[0]] if len(razones) == 1 else
                   ["las razones %s" % dep._y(razones)] if razones else [])
                  + [_nombre_de(k) for k in ks if not es_razon(k)])


def _pasos_y_razones(ks) -> tuple:
    """(cuántos pasos, cuántas razones de dentro de un paso) de una lista de ids."""
    from nucleo.revisor.decidir import es_razon
    ks = list(ks or [])
    r = sum(1 for k in ks if es_razon(k))
    return len(ks) - r, r


def _en_unidades(pasos: int, razones: int) -> str:
    """«2 pasos y 1 razón dentro de un paso». LO QUE SE CUENTA, CON SU NOMBRE (21-12-2026,
    probando la app): el total cuenta solo pasos y los «no decidió» llevaban también las
    razones; «se siguen 8 de 10, 1 contraejemplo y otros 2 sin decidir» sumaba 11."""
    return dep._y(([_n(pasos, "paso", "pasos")] if pasos else []) + (
        [_n(razones, "razón dentro de un paso", "razones dentro de los pasos")]
        if razones else []))


def titulo_condicionado(f: dict):
    """(título, color) de una prueba «bien hecha» que toma algo de fuera, o None. UNA SOLA
    FUNCIÓN para el PDF, la página y la tabla del documento (la revisión de los mensajes,
    29-11-2026: los tres lo decían de tres maneras, y el ámbar callaba las citas):
      · con hechos que escribió el sistema, ámbar: «se sigue, si valen…»;
      · con las definiciones del documento, que las escribió un modelo y nadie ha comparado,
        ámbar también (28-12-2026): es lo mismo;
      · con citas, supuestos del documento o estructuras supuestas, verde y relativa."""
    if f.get("prueba") != "bien_hecha":
        return None
    rel = relativa_a(f)
    n = cuantos_hechos(f)
    if n:
        return ("La prueba se sigue, si %s que escribió el sistema%s"
                % ("vale el hecho" if n == 1 else "valen los %d hechos" % n,
                   " (y es relativa a %s)" % rel if rel else ""), "ambar")
    if f.get("definiciones"):
        return ("La prueba se sigue, si las definiciones escritas en Lean dicen lo que las de tu "
                "documento%s" % (" (y es relativa a %s)" % rel if rel else ""), "ambar")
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
    que escribió el sistema, sus definiciones escritas en Lean, los supuestos del documento y
    las estructuras supuestas."""
    return ((["los resultados citados"] if f.get("citas") else [])
            + (["los hechos que escribió el sistema"] if cuantos_hechos(f) else [])
            + (["las definiciones de tu documento tal como están en Lean"]
               if f.get("definiciones") else [])
            + (["los supuestos del documento"] if f.get("del_documento") else [])
            + (["las estructuras supuestas"] if f.get("supuestas") else [])
            + (["la aritmética de Lean"] if f.get("aritmetica") else []))


def resumen(revisiones: list) -> dict:
    """`revisiones`: [(pieza, revisión)], como las recibe el informe en PDF."""
    filas = [fila(p, r) for p, r in revisiones]
    # donde Lean llegó a mirar algo: sin eso, «Lean lo comprobó con las 23 definiciones» salía
    # también cuando no se había podido revisar ninguna (28-12-2026)
    miradas = [f for f in filas if f["prueba"] != "no_se_pudo" or f["enunciado"] != "no_decidido"]
    con_ellas = [f for f in miradas if f["definiciones"]]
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
        "se_siguen": sum(f["se_siguen"] for f in filas),
        "reparto": {c: [k for f in filas for k in f["reparto"][c]]
                    for c in (dep.LIMPIO, dep.SI_VALE, dep.NO_SE_SABE) + dep.SIN_COMPROBAR},
        # los que se usan, de todas las pruebas; None si de alguna no se leyó
        "usados": (None if any(f["usados"] is None and f["enlaces"] for f in filas) else
                   sum(len(f["usados"] or []) for f in filas)),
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
        "definiciones": max([f["definiciones"] for f in con_ellas] or [0]),
        "con_definiciones": len(con_ellas),
        "miradas": len(miradas),
        "razones_sin_mirar": sum(f["razones_sin_mirar"] for f in con_ellas),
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
    # DE QUÉ SALEN LOS QUE SE SIGUEN, aparte (19-12-2026): los limpios, los que solo valen
    # si vale un hecho que escribió el sistema, y los que SON uno de esos hechos, que no
    # se siguen de nada. Antes se decía solo de los de la pasada de enlace
    sin_razon = res.get("sin_tu_razon") or 0
    partido = dep.reparto(res["reparto"], nombrar=False)
    if res["pasos"]:
        out.append("Lean comprobó que se siguen %d de los %d pasos de esas pruebas%s."
                   % (res["se_siguen"], res["pasos"], (": " + partido) if partido else ""))
    apoyados = sum(len(f["apoyados"]) for f in res["filas"])
    if apoyados:
        out.append("De ellos, %s de algo que Lean no confirmó, directamente o por otros pasos: "
                   "está%s bien deducido%s, pero eso queda por comprobar."
                   % (_n(apoyados, "sale", "salen"), "" if apoyados == 1 else "n",
                      "" if apoyados == 1 else "s"))
    # CADA CUENTA, CON SU UNIDAD (21-12-2026): el total («de los 10 pasos») cuenta solo pasos;
    # las razones de dentro de un paso van aparte, con su nombre
    def _de_todas(campo):
        return _pasos_y_razones(k for f in res["filas"] for k in f.get(campo) or [])

    def _partido(total, campo):
        """(pasos, razones) de un total ya contado: las razones, de las listas de cada prueba."""
        r = _de_todas(campo)[1]
        return max(0, (total or 0) - r), r

    sin_razon, sin_razon_r = _partido(sin_razon, "sin_tu_razon")
    if sin_razon:
        # iba entre paréntesis detrás de «y 1, solo si vale algún hecho…»: parecía hablar
        # de ese mismo paso
        out.append("%s cerró con un lema de Mathlib: %s, pero eso no comprueba tu razón."
                   % (("1 de los que se siguen lo", "es cierto") if sin_razon == 1 else
                      ("%d de los que se siguen los" % sin_razon, "son ciertos")))
    if sin_razon_r:
        out.append("Lean cerró con un lema de Mathlib %s: %s, pero eso no comprueba tu razón."
                   % (_en_unidades(0, sin_razon_r),
                      "es cierta" if sin_razon_r == 1 else "son ciertas"))
    con_p, con_r = _de_todas("con_prueba")
    if con_p or con_r:
        out.append("En %s las tácticas automáticas no llegaban y la prueba la escribió el modelo: "
                   "Lean la aceptó, pero eso no dice que %s por tu razón."
                   % (_en_unidades(con_p, con_r), "salga" if con_p + con_r == 1 else "salgan"))
    ref_r = sum(f.get("refutados_razones") or 0 for f in res["filas"])
    ref_p = res["refutados"] - ref_r
    if ref_p or ref_r:
        out.append("En %s encontró un contraejemplo: no se sigue%s."
                   % (_en_unidades(ref_p, ref_r), "" if ref_p + ref_r == 1 else "n"))
    hue_p, hue_r = _partido(res.get("huecos"), "huecos_de_cita")
    if hue_p or hue_r:
        out.append("En %s certificó que no se sigue%s de lo que cita%s."
                   % (_en_unidades(hue_p, hue_r), "" if hue_p + hue_r == 1 else "n",
                      "" if hue_p + hue_r == 1 else "n"))
    sin = len(res["reparto"][dep.NO_COMPROBADO])
    if sin:
        out.append("%s: lo que afirma%s lo dice ya un hecho que el sistema escribió al pasar el "
                   "texto a Lean, y Lean lo tomó como hipótesis. No quiere decir que esté%s mal."
                   % ("Otro paso no está comprobado" if sin == 1 else
                      "Otros %d pasos no están comprobados" % sin,
                      "" if sin == 1 else " cada uno", "" if sin == 1 else "n"))
    vacios = len(res["reparto"][dep.VACIO])
    if vacios:
        out.append("%s al pasarlo%s a Lean: lo que quedó escrito es cierto por sí solo, así que "
                   "nadie ha comprobado lo que dice%s. Es un fallo de la traducción, no del texto."
                   % (("1 paso quedó vacío", "", "") if vacios == 1 else
                      ("%d pasos quedaron vacíos" % vacios, "s", "n")))
    menos = len(res["reparto"][dep.MAS_DEBIL])
    if menos:
        out.append("En %s, lo escrito en Lean dice menos que el texto: el texto dice que una "
                   "constante no depende de algo, y en Lean puede. Eso no está comprobado."
                   % _n(menos, "paso", "pasos"))
    dep_p, dep_r = _de_todas("dependen_de_falso")
    if dep_p or dep_r:
        out.append("%s se apoya%s en un paso que no se sigue." % (
            _en_unidades(dep_p, dep_r)[:1].upper() + _en_unidades(dep_p, dep_r)[1:],
            "" if dep_p + dep_r == 1 else "n"))
    vacu_p, vacu_r = _de_todas("vacuos")
    if vacu_p or vacu_r:
        uno = vacu_p + vacu_r == 1
        out.append("En %s, lo que %s delante se contradice: de ahí sale cualquier cosa, así que no "
                   "cuenta%s. Si tu texto no se contradice, algo quedó mal escrito en Lean."
                   % (_en_unidades(vacu_p, vacu_r), "tiene" if uno else "tienen", "" if uno else "n"))
    # LO QUE QUEDA, CONTADO TAMBIÉN: sin esto, «se siguen 127» escondía los otros 129
    quedan, quedan_r = _de_todas("sin_decidir")
    sin_escribir, sin_escribir_r = _de_todas("no_formalizados")
    if quedan or quedan_r or sin_escribir or sin_escribir_r:
        decidio = (("%s Lean no lo%s decidió" % ("En 1 paso más" if quedan == 1 else
                                                 "Otros %d pasos" % quedan,
                                                 "" if quedan == 1 else "s")
                    + (", ni %s%s" % ("en " if quedan == 1 else "",
                                      _en_unidades(0, quedan_r)) if quedan_r else ""))
                   if quedan else
                   "Lean no decidió %s" % _en_unidades(0, quedan_r) if quedan_r else "")
        n_esc = sin_escribir + sin_escribir_r
        out.append("%s%s%s." % (
            decidio, "; y " if decidio and n_esc else "",
            "%s no se %s escribir en Lean" % (_en_unidades(sin_escribir, sin_escribir_r),
                                              "pudo" if n_esc == 1 else "pudieron")
            if n_esc else ""))
    suel_p, suel_r = _partido(res.get("sueltos"), "sueltos")
    n_suel = suel_p + suel_r
    if n_suel:
        # sin la coletilla «No es un límite de Lean…»: va una vez, en «Cómo leer» (20-12-2026)
        out.append("En %s falta lo que %s une con lo anterior: lo que %s usa una noción que "
                   "nada de lo de delante menciona, y el hecho que %s une no quedó escrito en Lean."
                   % (_en_unidades(suel_p, suel_r),
                      "lo" if n_suel == 1 else "los",
                      "afirma" if n_suel == 1 else "afirman",
                      "lo" if n_suel == 1 else "los"))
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
        uno, u = res["enlaces"] == 1, res.get("usados")
        out.append("El sistema escribió desde el texto %s que las pruebas usan sin demostrar "
                   "(hechos del texto o estándar; %s). Lean %s toma como hipótesis: %s en el "
                   "informe de cada prueba y una persona tiene que comprobar que %s lo que el "
                   "texto quería.%s"
                   % (_n(res["enlaces"], "hecho", "hechos"),
                      "a veces, para unir un paso con lo anterior" if uno else
                      "algunos, para unir un paso con lo anterior",
                      "lo" if uno else "los", "está" if uno else "están",
                      "dice" if uno else "dicen",
                      "" if u is None or u >= res["enlaces"] else
                      " Ningún paso de los que se siguen lo usa." if not u and uno else
                      " Ningún paso de los que se siguen usa ninguno." if not u else
                      " De ellos, los pasos que se siguen usan %d: son los que hace falta "
                      "mirar." % u))
    if res.get("definiciones"):
        # con las definiciones del documento en Lean (28-12-2026): de ellas depende todo lo demás
        uno = res["definiciones"] == 1
        out.insert(1, "%sLean lo comprobó con %s de tu documento que escribió un modelo: que diga%s "
                      "lo mismo que tu texto no lo comprueba nadie. Compárala%s.%s"
                   % ("" if res["con_definiciones"] == res["miradas"] else
                      "En %s, " % _n(res["con_definiciones"], "prueba", "pruebas"),
                      "la definición" if uno else "las %d definiciones" % res["definiciones"],
                      "" if uno else "n", "" if uno else "s",
                      "" if not res["razones_sin_mirar"] else
                      " Con definiciones, las razones que das dentro de un paso (aquí, %d) no se "
                      "miran aparte: si alguna fuera falsa, no se vería."
                      % res["razones_sin_mirar"]))
    if res["con_abstractos"]:
        # EL ALCANCE, ARRIBA (20-12-2026): iba lo último, y cambia cómo se lee todo lo demás
        out.insert(1, "%s nociones que Mathlib no tiene y que entraron como abstractas: ahí "
                      "Lean comprueba cómo encajan los pasos, no lo que esas nociones son."
                      % ("La prueba usa" if res["n"] == 1 and res["con_abstractos"] == 1 else
                         "En %s hay" % _n(res["con_abstractos"], "prueba", "pruebas")))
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
                dep._y(k), "el paso no se sigue de lo que tiene delante" if uno(k)
                else "esos pasos no se siguen de lo que tienen delante")))
        if f["huecos_de_cita"]:
            k = f["huecos_de_cita"]
            out.append((t, "%s no se %s de lo que cita: falta una cita o una definición "
                           "que lo dé." % (dep._y(k), "sigue" if uno(k) else "siguen")))
        if f.get("vacuos"):
            k = f["vacuos"]
            out.append((t, "Lo que %s delante %s se contradice, y de ahí sale cualquier cosa. Si tu "
                           "texto no se contradice, una cita, un hecho o una definición no quedó en "
                           "Lean como la dices: en la tabla de esa prueba se ve con qué."
                           % ("tiene" if uno(k) else "tienen", dep._y(k))))
        if f["no_formalizados"]:
            k = f["no_formalizados"]
            out.append((t, "%s no se %s escribir en Lean: revisa la lectura de %s."
                           % (dep._y(k), "pudo" if uno(k) else "pudieron",
                              "ese paso" if uno(k) else "esos pasos")))
        dicho = f.get("segun_el_modelo") or {}
        for k, motivo in sorted(dicho.items(), key=lambda x: _orden(x[0])):
            # LO QUE EL MODELO VE QUE FALTA (28-12-2026): en el piloto era una condición que la
            # definición se había dejado, y solo se leía en la nota de cada paso
            out.append((t, "De %s, el modelo dice que con lo escrito en Lean no se puede demostrar%s. "
                           "Es su opinión; si tu texto sí lo da, mira cómo quedaron las definiciones y "
                           "las citas que usa." % (
                               "la conclusión" if k == "pegamento" else k,
                               ": «%s»" % motivo.rstrip(".") if motivo else "")))
        quedan = [k for k in f["sin_decidir"] if k not in dicho]
        if quedan:
            k = quedan
            out.append((t, "Lean no decidió %s: las tácticas automáticas no llegaron; no dice "
                           "que %s mal." % (dep._y(k), "el paso esté" if uno(k)
                                            else "los pasos estén")))
        if f.get("sueltos"):
            # sin «en la lectura», que es de la página (20-12-2026): qué escribir y dónde
            k = f["sueltos"]
            out.append((t, "%s %s una noción que nada de lo de delante menciona: escribe en la "
                           "razón %s lo que la une con lo anterior (una cita, un hecho del texto "
                           "o lo que dice su definición)."
                           % (dep._y(k), "usa" if uno(k) else "usan",
                              "del paso" if uno(k) else "de cada uno")))
        if f["dependen_de_falso"]:
            k = f["dependen_de_falso"]
            out.append((t, "%s se %s en un paso que no se sigue."
                           % (dep._y(k), "apoya" if uno(k) else "apoyan")))
        razones = f.get("razones") or {}

        def _con_razones(pasos, rs) -> str:
            # «p1, p4 y p9, y la razón p5.r2»: una razón no es un paso (20-12-2026)
            razon = ("la razón " if len(rs) == 1 else "las razones ") + dep._y(rs) if rs else ""
            if not pasos:
                return razon[:1].upper() + razon[1:]
            return dep._y(pasos) + (", y " + razon if rs else "")

        def _o(pasos, ks) -> str:
            """La terminación: «comprobado», «comprobada» (solo razones), «comprobados»…"""
            return ("o" if pasos else "a") + ("" if uno(ks) else "s")
        sin_p = (f.get("reparto") or {}).get(dep.NO_COMPROBADO) or []
        sin_r = razones.get(dep.NO_COMPROBADO) or []
        sin = sin_p + sin_r
        if sin:
            out.append((t, "%s no está%s comprobad%s: lo que dice%s lo dice ya un hecho que "
                           "escribió el sistema, no algo que Lean dedujera. Si es un resultado "
                           "conocido, cítalo por su nombre; si no, escribe por qué vale."
                           % (_con_razones(sin_p, sin_r), "" if uno(sin) else "n",
                              _o(sin_p, sin), "" if uno(sin) else "n")))
        vac_p = (f.get("reparto") or {}).get(dep.VACIO) or []
        vac_r = razones.get(dep.VACIO) or []
        vacios = vac_p + vac_r
        if vacios:
            out.append((t, "%s %s vací%s al %s a Lean: lo escrito es cierto por sí solo y no "
                           "dice lo que dice el texto. Compara las dos cosas."
                           % (_con_razones(vac_p, vac_r), "quedó" if uno(vacios) else "quedaron",
                              _o(vac_p, vacios), "pasarlo" if uno(vacios) and vac_p else
                              "pasarla" if uno(vacios) else "pasarlos" if vac_p else
                              "pasarlas")))
        if f.get("cambian"):
            from nucleo.revisor.cuantificadores import en_palabras as _dicho
            out += [(t, "En %s, %s." % ("la conclusión" if k == "conclusión" else k,
                                        _dicho(xs, "el texto", minuscula=True)))
                    for k, xs in f["cambian"].items()]
        # SOLO LO QUE SE USA, si Lean lo leyó: lo demás no sostiene nada (19-12-2026)
        hechos = [x for x in f.get("hechos") or [] if f.get("usados") is None
                  or x["id"] in f["usados"]]
        if hechos:
            # UNA LÍNEA POR HECHO, en el orden de los pasos (20-12-2026): iban todos en un
            # párrafo, «F1, …; F2, …; …», y no se veía cuál era de qué paso
            hechos = sorted(hechos, key=lambda x: (not x["paso"], _orden(x["paso"] or ""),
                                                   _orden(x["numero"] or "")))
            out += [(t, "Comprueba %s, que escribió el sistema%s y Lean toma sin comprobar: %s."
                        % (x["numero"] or "esta hipótesis",
                           " para unir %s con lo anterior" % (
                               "la conclusión" if x["paso"] == "pegamento" else x["paso"])
                           if x["paso"] else "", x["fuente"]))
                    for x in hechos]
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
                           % (dep._y(k), "cerró" if uno(k) else "cerraron",
                              "es cierto" if uno(k) else "son ciertos")))
    return out
