# -*- coding: utf-8 -*-
"""Lo que se enseña de una revisión, montado una sola vez (19-12-2026).

La página y el PDF hacían cada uno sus tablas desde las mismas decisiones, y no decían lo
mismo: el PDF cortaba a 160 caracteres el Lean de lo que la prueba toma de fuera (175 de
los 479 hechos grabados no cabían), y ninguno enseñaba las hipótesis que leyó el modelo ni
la frase del texto de la que salió cada hecho. Aquí están las tres tablas; la página, el PDF
y el PDF sin LaTeX solo las pintan:

  enunciado(rev)  lo que leyó el modelo, junto a lo que está escrito en Lean
  de_fuera(rev)   lo que la prueba toma sin comprobar: quién lo puso, de dónde y quién lo usa
  pasos(rev)      cada paso: tu frase, en Lean, qué dijo Lean y de qué sale
"""
from __future__ import annotations

import re

from nucleo.revisor import cuantificadores
from nucleo.revisor import dependencias as dep
from nucleo.revisor.formal import es_estructura
from nucleo.revisor.lectura import de_donde_sale

#: «enlace de p8 · hecho del texto (sin razón en la prueba): …»
_FUENTE = re.compile(r"^(?:enlace de (\S+)\s*·\s*)?"
                     r"(hecho del texto|hecho est[aá]ndar|resultado que puso el sistema)?"
                     r"\s*(\([^)]*\))?\s*:?\s*(.*)$", re.I | re.S)
_DE_DONDE = {"hecho del texto": "el sistema lo sacó de tu texto",
             "hecho estándar": "el sistema lo da por conocido",
             "hecho estandar": "el sistema lo da por conocido",
             "resultado que puso el sistema": "el sistema lo añadió"}


def _plano(s) -> str:
    return " ".join(str(s or "").split())


def _usos(dec: dict) -> tuple:
    """({nombre: [pasos que lo usan ellos mismos]}, ¿se leyó la prueba de todos?)"""
    from nucleo.revisor.documento import SE_SIGUEN, _orden
    usos, todo = {}, True
    for k, d in dec.items():
        if not d.get("certificado") or d.get("estado") not in SE_SIGUEN:
            continue
        if d.get("usa") is None:
            todo = False
            continue
        for nombre, _quien, _de in d["usa"]:
            usos.setdefault(nombre, []).append(k)
    return {n: sorted(set(ks), key=_orden) for n, ks in usos.items()}, todo


def _nombre_del_paso(k: str) -> str:
    return "la conclusión" if k == "pegamento" else k


#: las palabras con que un texto nombra un resultado numerado
_FAMILIA_CITA = (r"(?:teorema|theorem|thm|lema|lemma|proposici[oó]n|proposition|prop|corolario|"
                 r"corollary|cor|definici[oó]n|definition|def|observaci[oó]n|remark|"
                 r"ecuaci[oó]n|equation|eq|secci[oó]n|section)\.?")


def menciona(texto: str, fuente: str) -> bool:
    """¿Nombra `texto` el resultado `fuente` («Teorema 8.1»)? Por su número con punto («8.1»,
    también «(8.1)» o «Theorem 8.1»); un número sin punto, solo junto a su palabra («Lema 2»:
    un «2» suelto sale en cualquier cuenta); sin número, por su nombre propio («Bolzano»)."""
    t = " ".join(str(texto or "").split())
    fuente = " ".join(str(fuente or "").split())
    num = re.search(r"\d+(?:\.\d+)+", fuente)
    if num:
        return re.search(r"(?<![\d.])%s(?!\d|\.\d)" % re.escape(num.group(0)), t) is not None
    num = re.search(r"\b\d+\b", fuente)
    if num:
        return re.search(r"%s\s+%s\b" % (_FAMILIA_CITA, num.group(0)), t, re.I) is not None
    propios = [w for w in re.findall(r"\b[A-ZÁÉÍÓÚÑ][\wáéíóúñü'-]{3,}", fuente)
               if not re.fullmatch(_FAMILIA_CITA, w, re.I)]
    return any(re.search(r"\b%s\b" % re.escape(w), t) for w in propios)


def _lo_citan(dec: dict, rev: dict, fuente: str) -> list:
    """Los pasos cuyo TEXTO cita `fuente` y que Lean no confirmó. «Ningún paso de los que se
    siguen la usa» callaba que la citan p6 y p7 y que esos no salieron (20-12-2026). Todas las
    declaraciones tienen delante todas las citas: tenerla delante no es citarla; lo que dice
    que un paso la usa es lo que escribió quien la cita."""
    from nucleo.revisor.documento import SE_SIGUEN, _orden
    citan = set()
    for p in ((rev or {}).get("lectura") or {}).get("pasos") or []:
        if not isinstance(p, dict):
            continue
        dice = " ".join([str(p.get(c) or "") for c in ("porque", "cita", "afirma")]
                        + [str(h) for h in p.get("hechos") or []])
        if menciona(dice, fuente):
            citan.add(p.get("id"))
    return sorted((k for k, d in dec.items() if k in citan
                   and not (d.get("certificado") and d.get("estado") in SE_SIGUEN)
                   and d.get("estado") not in ("supuesto", "objeto")), key=_orden)


def de_fuera(rev: dict) -> list:
    """[{numero, clase, nombre, que, dice, lean, lo_usan}] de lo que la prueba toma sin que
    Lean lo compruebe. `clase`: «hecho» (lo escribió el sistema), «de_mas» (una hipótesis que
    tu enunciado no trae), «cita», «estructura» (la supuso el sistema sobre un tipo para poder
    escribir la prueba) o «abstracta». `lo_usan`: los pasos que lo usan, o None si de alguno no
    se leyó."""
    from nucleo.revisor.enlace import es_hecho
    from nucleo.revisor.formal import Formal
    from nucleo.revisor.lectura import Lectura
    formal = (rev or {}).get("formal") or {}
    num = dep.numeros(formal)
    decisiones = dep.de_la_revision(rev)
    usos, todo = _usos(decisiones)

    def lo_usan(nombre):
        return usos.get(nombre, []) if todo or nombre in usos else None
    frases = {e.get("id"): e for e in formal.get("enlaces") or [] if isinstance(e, dict)}
    hechos, citas = [], []
    for c in formal.get("citados") or []:
        c = [c.get("id"), c.get("prop"), c.get("fuente")] if isinstance(c, dict) else list(c)
        nombre, prop, fuente = c[0], c[1] if len(c) > 1 else "", _plano(c[2] if len(c) > 2 else "")
        if not es_hecho(nombre, fuente):
            citas.append({"numero": "", "clase": "cita", "nombre": nombre, "lean": _plano(prop),
                          "que": "lo cita la prueba", "dice": fuente or "citado",
                          "lo_usan": lo_usan(nombre),
                          "lo_citan": _lo_citan(decisiones, rev, fuente or nombre)})
            continue
        m = _FUENTE.match(fuente)
        paso, tipo, matiz, dice = m.groups() if m else ("", "", "", fuente)
        que = [_DE_DONDE.get((tipo or "").lower(), "lo escribió el sistema")]
        if paso:
            que.append("para unir %s con lo anterior" % _nombre_del_paso(paso))
        if matiz:
            que.append(matiz.strip("()"))
        e = frases.get(nombre) or {}
        if e.get("cita"):
            que.append("la frase de tu texto: «%s»" % _plano(e["cita"]) if e.get("en_el_texto")
                       else "dice citar «%s», y esa frase no está en tu texto" % _plano(e["cita"]))
        hechos.append({"numero": num.get(nombre, ""), "clase": "hecho", "nombre": nombre,
                       "que": "; ".join(que), "dice": dice or _plano(fuente),
                       "lean": _plano(prop), "lo_usan": lo_usan(nombre)})
    try:
        lect = Lectura.de_dict((rev or {}).get("lectura") or {})
        demas = dep.hipotesis_de_mas(lect, Formal.de_dict(formal))
    except Exception:                                           # noqa: BLE001
        lect, demas = None, []
    # las coladas entre los objetos: Lean dijo que son proposiciones y que se usan
    tipos = {v.get("nombre"): v.get("tipo") for c in ("variables", "abstractos")
             for v in formal.get(c) or [] if isinstance(v, dict)}
    ya = {h_id for h_id, _p in demas}
    demas += [(n, tipos.get(n)) for n in dict.fromkeys(
        n for d in decisiones.values() for n, quien, _de in d.get("usa") or []
        if quien == dep.DE_MAS) if n not in ya]

    def que_dice(h_id):
        h = dep._la_de_la_lectura(h_id, lect)
        return ("una hipótesis que la lectura de tu enunciado no trae" if h is None else
                "%s (%s)" % (h.dice, de_donde_sale(vars(h))))
    puestas = [{"numero": h_id, "clase": "de_mas", "nombre": h_id, "lean": _plano(prop),
                "que": "la puso el sistema al escribir el enunciado", "dice": que_dice(h_id),
                "lo_usan": lo_usan(h_id)} for h_id, prop in demas]
    ya = {h_id for h_id, _p in demas}
    nociones = [a for a in formal.get("abstractos") or []
                if isinstance(a, dict) and a.get("nombre") not in ya]
    # NO ES UNA NOCIÓN QUE FALTE EN MATHLIB (19-12-2026, la revisión adversarial): `Group D` sí
    # está; lo que el texto no dice es que D lo sea, y lo supuso el sistema
    estructuras = [{"numero": "", "clase": "estructura", "nombre": a["nombre"],
                    "que": "la supuso el sistema para poder escribir la prueba en Lean",
                    "dice": "una estructura que tu texto no nombra: lo comprobado vale si la hay",
                    "lean": _plano(a.get("tipo")), "lo_usan": []}
                   for a in nociones if es_estructura(a.get("nombre"))]
    abstractas = [{"numero": "", "clase": "abstracta", "nombre": a.get("nombre", ""),
                   "que": "noción abstracta", "dice": "Mathlib no la tiene: un nombre y un tipo, "
                   "sin definición", "lean": _plano(a.get("tipo")), "lo_usan": []}
                  for a in nociones if not es_estructura(a.get("nombre"))]
    return hechos + puestas + citas + estructuras + abstractas


def quien_lo_usa(x: dict) -> str:
    """La columna «Lo usan» de una fila de `de_fuera`."""
    if x["clase"] == "abstracta":
        return ""
    if x["clase"] == "estructura":
        return "hace falta para escribir los pasos"
    if x["lo_usan"] is None:
        return "no se leyó"
    if not x["lo_usan"] and x.get("lo_citan"):
        return "lo cita%s %s, que Lean no confirmó" % (
            "" if len(x["lo_citan"]) == 1 else "n",
            dep._y(_nombre_del_paso(k) for k in x["lo_citan"]))
    if not x["lo_usan"]:
        return ("ningún paso de los que se siguen: no hace falta comprobarlo"
                if x["clase"] != "cita" else "ningún paso de los que se siguen")
    return ", ".join(_nombre_del_paso(k) for k in x["lo_usan"])


def enunciado(rev: dict) -> dict:
    """El enunciado, lado a lado: {"filas": [{id, tuyo, lean, aviso}], "avisos": [...]}.

    POR QUÉ. El modelo lee el enunciado y lo escribe en Lean, y lo que se demuestra es ESO.
    En dos de las revisiones grabadas, «verdadero» era de un enunciado con menos de lo que
    decía el texto. Ninguna regla lo caza bien por su forma (medido el 19-12: 1 acierto, 1
    falsa alarma y 1 que se escapa), así que se enseña entero para que lo compare quien lo
    escribió; lo que sí se ve sin leer —una hipótesis de más, una que falta— se avisa."""
    from nucleo.revisor.formal import Formal
    from nucleo.revisor.lectura import Lectura
    try:
        lect = Lectura.de_dict((rev or {}).get("lectura") or {})
        f = Formal.de_dict((rev or {}).get("formal") or {})
    except Exception:                                           # noqa: BLE001
        return {"filas": [], "avisos": []}
    if not (lect.hipotesis or lect.conclusion) or not (f.hipotesis or f.conclusion):
        return {"filas": [], "avisos": []}
    usos, todo = _usos(dep.de_la_revision(rev))
    de: dict = {}
    for h_id, prop in f.hipotesis:
        h = dep._la_de_la_lectura(h_id, lect)
        de.setdefault(h.id if h is not None else "", []).append((h_id, _plano(prop)))
    filas, avisos = [], []
    if f.variables:
        filas.append({"id": "objetos", "tuyo": "los que nombra tu enunciado",
                      "lean": " ".join("(%s : %s)" % (v.nombre, _plano(v.tipo))
                                       for v in f.variables), "aviso": ""})
    for h in lect.hipotesis:
        suyas = de.get(h.id) or []
        filas.append({"id": h.id, "tuyo": h.dice + (" (%s)" % de_donde_sale(vars(h))
                                                    if h.del_contexto else ""),
                      "lean": " ∧ ".join(p for _i, p in suyas), "aviso":
                      "" if suyas else "no está en Lean"})
        if not suyas:
            avisos.append("La hipótesis %s («%s») no está en el enunciado que se comprobó en "
                          "Lean." % (h.id, _plano(h.dice)[:160]))
        elif len(suyas) > 1:
            avisos.append("La hipótesis %s quedó en Lean partida en %d (%s): comprueba que tu "
                          "texto dice cada una." % (h.id, len(suyas),
                                                    dep._y(i for i, _p in suyas)))
        if h.del_contexto and h.en_el_documento is False:
            avisos.append("La hipótesis %s («%s») no la dice tu enunciado. El modelo dice que sale "
                          "del resto del documento, pero la frase que da («%s») no está allí."
                          % (h.id, _plano(h.dice)[:160], h.cita[:160]))
    for h_id, prop in de.get("") or []:
        usan = usos.get(h_id) or []
        filas.append({"id": h_id, "tuyo": "", "lean": prop,
                      "aviso": "la puso el sistema: tu enunciado no la dice"})
        avisos.append("En Lean hay una hipótesis que la lectura de tu enunciado no trae: %s "
                      "(%s). %s" % (h_id, prop[:160], (
                          "La %s %s: eso vale solo si la tuya también la supone."
                          % ("usa" if len(usan) == 1 else "usan",
                             ", ".join(_nombre_del_paso(k) for k in usan)) if usan else
                          "Ninguno de los pasos que se siguen la usa." if todo else
                          "No se leyó si algún paso la usa.")))
    filas.append({"id": "conclusión", "tuyo": lect.conclusion, "lean": _plano(f.conclusion),
                  "aviso": ""})
    cambia = cuantificadores.de_la_prueba(lect, f).get("conclusión")
    if cambia:
        avisos.append("En la conclusión: %s."
                      % cuantificadores.en_palabras(cambia, "tu enunciado"))
    avisos += fallos_de_traduccion(f)
    return {"filas": filas, "avisos": avisos}


def fallos_de_traduccion(f) -> list:
    """LO QUE SE VE SIN LEAN EN EL ENUNCIADO ESCRITO (20-12-2026, con el PDF de una revisión
    que no los decía): una conclusión que no nombra ningún objeto del enunciado, una hipótesis
    que está también como premisa de la conclusión, y una noción abstracta que es una
    afirmación entera hecha nombre (`P : Prop`). `f`: un `Formal`."""
    out = []
    objetos = [v.nombre for v in f.variables or []]
    if objetos and (f.conclusion or "").strip() \
            and not any(dep._nombra(f.conclusion, o) for o in objetos):
        out.append("La conclusión, tal como quedó en Lean, no nombra ninguno de los objetos del "
                   "enunciado (%s): así no dice nada de ellos. Compárala con la tuya."
                   % dep._y(objetos[:8] + (["…"] if len(objetos) > 8 else [])))
    premisas = set(dep.premisas(f.conclusion))
    for h_id, prop in f.hipotesis or []:
        if dep._forma(prop) in premisas:
            out.append("La hipótesis %s está dos veces en Lean: como hipótesis de todo el "
                       "enunciado y como premisa de la conclusión. Si tu texto la pone solo para "
                       "una parte, en Lean vale para todo: compáralo." % h_id)
    afirmaciones = [v.nombre for v in f.abstractos or []
                    if " ".join(str(v.tipo or "").split()) == "Prop"]
    if afirmaciones:
        out.append("%s entr%s en Lean como una afirmación entera hecha nombre (un «Prop» sin nada "
                   "más): Lean no puede ver lo que dice%s, solo si los pasos %s usan tal cual."
                   % (dep._y("«%s»" % a for a in afirmaciones),
                      "ó" if len(afirmaciones) == 1 else "aron",
                      "" if len(afirmaciones) == 1 else "n",
                      "la" if len(afirmaciones) == 1 else "las"))
    return out


def _en_llano_religa(m) -> str:
    from nucleo.revisor.formal import aviso_de_religadas
    return aviso_de_religadas([x.strip() for x in m.group(1).split(",")])


def _en_llano_introduce(m) -> str:
    from nucleo.revisor.formal import aviso_de_introduce
    return aviso_de_introduce(m.group(1), [x.strip() for x in m.group(2).split(",")])


#: los avisos grabados con jerga («vuelve a ligar»), a la redacción de hoy (la escriben las
#: mismas funciones que escriben los nuevos, así no hay dos redacciones)
_AVISOS_EN_LLANO = (
    (re.compile(r"La conclusión vuelve a ligar «([^»]+)», que el enunciado ya tenía: lo que el "
                r"enunciado supone de (?:ella|ellas) no le llega, así que no se buscan "
                r"contraejemplos del enunciado\."), _en_llano_religa),
    (re.compile(r"El paso (\S+) introduce ([^:]+): se lee como «existe [^»]+ con lo que dice»\."),
     _en_llano_introduce),
    (re.compile(r"al modelo se le dio sus enunciados"),
     lambda _m: "al modelo se le dieron sus enunciados"),
)


def avisos(rev: dict) -> list:
    """Los avisos de la formalización, dichos en llano (20-12-2026)."""
    out = []
    for a in ((rev or {}).get("formal") or {}).get("avisos") or []:
        a = " ".join(str(a).split())
        for patron, en_llano in _AVISOS_EN_LLANO:
            a = patron.sub(en_llano, a)
        out.append(a)
    return out


def nombre_de_fila(pid: str) -> str:
    """Cómo se llama una fila en la columna «Paso»: el id de Lean («pegamento») no le dice
    nada a quien lee (20-12-2026)."""
    if pid == "pegamento":
        return "conclusión"
    if pid in ("induccion_base", "induccion_paso"):
        return "base" if pid == "induccion_base" else "inducción"
    for prefijo, nombre in (("cierre:", "cierre de %s"), ("contradiccion:", "absurdo de %s")):
        if pid.startswith(prefijo):
            return nombre % pid[len(prefijo):]
    return pid


def _sin_reglas(s: str) -> str:
    """Sin las «reglas» del prompt («excluido por regla 4»), que quien lee no ha visto."""
    s = re.sub(r"[,;]?\s*(excluid[oa]s?\s+)?(por|según)\s+(la\s+)?regla\s+\d+", "", s)
    return " ".join(re.sub(r"\s*\((la\s+)?regla\s+\d+\)", "", s).split())


def motivo_en_llano(motivo, tecnico: bool = False):
    """Lo que la pasada de enlace dejó dicho de un paso, en llano: «el modelo apuntó: el texto
    no da razón alguna», «su razón es un resultado numerado (…)», «Lean demuestra lo contrario
    de este paso». Lo demás es de cómo trabaja el sistema: None, o sin las «reglas» si
    `tecnico` (para la explicabilidad)."""
    motivo = " ".join(str(motivo or "").split())
    if motivo.startswith("el modelo: "):
        m = _sin_reglas(motivo[len("el modelo: "):]).rstrip(".")
        numerado = re.search(r"resultado numerado\s*(\([^)]*\))?", m)
        if numerado:
            return ("su razón es un resultado numerado%s: el sistema no escribe nada en su "
                    "lugar, así que el paso tiene que salir de esa cita tal como quedó en Lean"
                    % (" " + numerado.group(1) if numerado.group(1) else ""))
        return "el modelo apuntó: %s" % m
    if motivo.startswith("Lean demuestra lo contrario del paso"):
        return "Lean demuestra lo contrario de este paso con lo que tiene delante"
    return _sin_reglas(motivo).rstrip(".") if tecnico else None


def lo_que_apunto_el_modelo(formal: dict) -> dict:
    """{paso: [notas]}: lo que el modelo vio en el texto al buscar qué une cada paso con lo
    anterior («el texto no da razón alguna»), y si Lean demuestra lo contrario del paso. Lo
    demás que la pasada de enlace descartó es de cómo trabaja el sistema: va en la
    explicabilidad."""
    out: dict = {}
    for x in (formal or {}).get("enlaces_rechazados") or []:
        if not isinstance(x, (list, tuple)) or len(x) < 2:
            continue
        nota = motivo_en_llano(x[1])
        if not nota:
            continue
        if nota.startswith("el modelo apuntó: "):
            nota = "al buscar qué une el paso con lo anterior, " + nota
        if nota not in out.setdefault(str(x[0]), []):
            out[str(x[0])].append(nota)
    return out


def pasos(rev: dict) -> list:
    """[{id, frase, lean, icono, rotulo, certificado, sale_de, por_que, conceptos}] de cada
    decisión, en su orden."""
    from nucleo.revisor.decidir import en_palabras, frase_de_estructura, tactica_de
    from nucleo.revisor.formal import partes_vacias
    dec = dep.de_la_revision(rev)
    formal = (rev or {}).get("formal") or {}
    props = {k: (v.get("prop") if isinstance(v, dict) else "")
             for k, v in (formal.get("pasos") or {}).items()}
    leidos = {p.get("id"): p for p in ((rev or {}).get("lectura") or {}).get("pasos") or []}
    num = dep.numeros(formal)
    cambian = lo_que_puede_cambiar(rev)
    dados = _dados(rev, dec)
    fallo = dep.donde_falla(dec, (rev or {}).get("veredicto_enunciado") or "", dados)
    del_texto = lo_que_apunto_el_modelo(formal)
    out = []
    for pid, d in dec.items():
        base = leidos.get(pid.partition(".r")[0]) or {}
        estructura = frase_de_estructura(pid)
        # LO QUE DECIDIÓ LEAN (20-12-2026): un «obtiene» se decide como `∃ k0 φ, P` y la tabla
        # enseñaba `P` sola, con k0 y φ sin decir de dónde salen
        # (y uno vacuo, como `False`: la tabla enseñaba eso y no lo que se escribió; 28-12-2026)
        prop = ((d.get("declaracion") or {}).get("prop") if d.get("estado") not in ("objeto", "vacuo")
                else "") or props.get(pid) or ""
        if estructura:
            # el pegamento, la inducción, el cierre de un caso: no son frases tuyas
            frase = estructura
            prop = (formal.get("conclusion") or "") if pid == "pegamento" else (
                prop or (d.get("declaracion") or {}).get("prop") or "")
        elif ".r" in pid:
            hechos, i = base.get("hechos") or [], pid.partition(".r")[2]
            i = int(i) - 1 if i.isascii() and i.isdecimal() else -1
            frase = "Razón del paso %s: %s" % (base.get("id", ""),
                                               hechos[i] if 0 <= i < len(hechos) else "")
        else:
            frase = base.get("cita") or base.get("afirma") or ""
        icono, rotulo = dep.etiqueta(d, num)
        por_que = []
        if d.get("estado") == "objeto" and not estructura:
            icono, rotulo, nota = _introduce(base, prop, d, pid in dados)
            por_que += [nota] if nota else []
        if d.get("testigo"):
            por_que.append("contraejemplo: %s" % ", ".join("%s = %s" % x
                                                           for x in d["testigo"].items()))
        del_modelo = d.get("estado") == "se_sigue_con_prueba" and bool(d.get("tactica"))
        if del_modelo:
            # LA PRUEBA LA ESCRIBIÓ EL MODELO (28-12-2026): se dice quién, cuánto ocupa y dónde está
            from nucleo.revisor.probar import lineas_de
            n = lineas_de(d["tactica"])
            por_que.append("las tácticas automáticas no llegaban: la prueba, de %d línea%s, la "
                           "escribió el modelo, y Lean la aceptó" % (n, "" if n == 1 else "s"))
        elif d.get("tactica") and d.get("estado") not in ("no_decidido", "objeto", "vacuo"):
            por_que.append("Lean lo cerró %s%s" % (en_palabras(d["tactica"]), (
                ", con lo que puso el sistema borrado" if tactica_de(d["tactica"])[1] else "")))
        if d.get("depende") in (dep.SI_VALE, dep.NO_COMPROBADO) \
                and "" in (d.get("del_sistema") or {}).values():
            # lo usa él mismo (no le llega por otro paso): ¿se intentó sin ello?
            if d.get("sin_ello") == "no" or d.get("estado") == "se_sigue_con_enlace":
                por_que.append("sin lo que puso el sistema, sus tácticas no lo cierran")
            elif d.get("sin_ello") == "tiempo":
                por_que.append("no dio tiempo a intentarlo sin lo que puso el sistema")
        if d.get("extra") and d.get("usa") is None:
            por_que.append("usando también %s" % ", ".join(num.get(x, x) for x in d["extra"]))
        nota = _nota_corta(d)
        if nota:
            por_que.append(nota)
        vacias = partes_vacias(prop) if d.get("estado") != "objeto" else []
        if vacias:
            # B5 (20-12-2026): «φ = φ» dentro de un paso es lo que se perdió al pasarlo a Lean
            por_que.append(
                "%s en Lean como %s, que %s sin decir nada: lo que tu texto dice ahí se "
                "perdió al pasarlo a Lean" % (
                    "una parte quedó" if len(vacias) == 1 else "%d partes quedaron" % len(vacias),
                    dep._y("«%s»" % v for v in vacias),
                    "es cierta" if len(vacias) == 1 else "son ciertas"))
        if pid in fallo:
            por_que.append("el enunciado es falso y lo demás se sigue: el fallo de la prueba está "
                           "aquí%s" % (" o en %s" % ", ".join(
                               "la conclusión" if x == "pegamento" else x
                               for x in fallo if x != pid) if len(fallo) > 1 else ""))
        if pid in cambian:                      # también si quedó vacío: es la causa
            por_que.append(cuantificadores.en_palabras(cambian[pid]))
        falta = _plano(base.get("implicito")) if ".r" not in pid else ""
        if falta and d.get("estado") not in ("supuesto", "objeto") \
                and not (d.get("certificado") and d.get("depende") in ("", None, dep.LIMPIO)):
            # solo donde hace falta: sale en uno de cada cuatro pasos, y donde Lean cerró el
            # paso sin nada del sistema ya se sabe que no faltaba
            por_que.append("al leer, el modelo apuntó que el texto no dice: %s" % falta)
        # lo que el modelo vio en el TEXTO al buscar qué une el paso con lo anterior: iba en
        # letra gris debajo de otra tabla, con «regla 4» y «pegamento» (20-12-2026)
        por_que += del_texto.get(pid, [])
        # «No comprobado … (certificado)» se contradecía: de un paso que es un hecho del
        # sistema, lo que Lean compiló es esa hipótesis devuelta a sí misma
        cert = bool(d.get("certificado")) and d.get("estado") != "objeto" \
            and d.get("depende") not in dep.SIN_COMPROBAR
        out.append({"id": pid, "paso": nombre_de_fila(pid), "frase": frase,
                    "lean": _plano(prop), "icono": icono,
                    "rotulo": rotulo, "certificado": cert,
                    "dicho": rotulo + (" (certificado)" if cert else ""),
                    "sale_de": dep.de_que_sale(d, num, dec), "por_que": _frases(por_que),
                    # la prueba, solo si la escribió el modelo: se enseña al lado de su paso
                    "prueba": d["tactica"] if del_modelo and cert else "",
                    "conceptos": d.get("conceptos") or {}})
    return out


# ── las definiciones del documento, en Lean (28-12-2026, `hoja.py`) ─────────
#: lo que Lean define también donde las matemáticas no, dicho de una definición
_CONVENIOS = {
    "resta truncada": "Resta números naturales, y en Lean 0 − 1 = 0: mira que tu definición no "
                      "cuente con otra cosa.",
    "división entera": "Divide naturales o enteros, y en Lean 7 / 2 = 3: mira que tu definición "
                       "quiera decir eso.",
    "valores por convenio": "Usa algo que Lean define también donde las matemáticas no (el ínfimo "
                            "de un conjunto vacío, log 0, una integral que no converge…): mira "
                            "que tu definición no pase por ahí.",
}


def avisos_de_definicion(d: dict) -> list:
    """Lo que conviene mirar en una definición, de lo que se puede ver sin saber qué dice."""
    return list((d or {}).get("avisos") or []) + [
        _CONVENIOS[c] for c in (d or {}).get("convenios") or [] if c in _CONVENIOS]


def hojas(revisiones: list) -> list:
    """[(las definiciones del documento, [títulos de las pruebas revisadas con ellas])]. Una,
    salvo que se cambiaran entre una prueba y otra. `revisiones`: [(pieza, revisión)]."""
    out: list = []
    for pieza, rev in revisiones or []:
        h = (rev or {}).get("hoja") or {}
        codigo = [d.get("lean") for d in h.get("definiciones") or [] if d.get("aceptada")]
        if not codigo:
            continue
        titulo = (pieza or {}).get("titulo") or "Prueba"
        for x in out:
            if x[2] == codigo:
                x[1].append(titulo)
                break
        else:
            out.append((h, [titulo], codigo))
    return [(h, titulos) for h, titulos, _c in out]


def sin_las_definiciones(fichero: str) -> str:
    """El fichero de Lean sin las definiciones del documento, que el informe trae una vez."""
    from nucleo.revisor.hoja import ORDENES
    i = (fichero or "").find(ORDENES)
    if i < 0:
        return fichero
    i += len(ORDENES)
    m = re.search(r"(?m)^(?:private\s+)?(?:theorem|lemma)\s", fichero[i:])
    if not m or not fichero[i:i + m.start()].strip():
        return fichero
    return "%s\n\n-- aquí van las definiciones de tu documento\n\n%s" % (
        fichero[:i], fichero[i + m.start():])


def _introduce(paso: dict, prop: str, d: dict, dado: bool) -> tuple:
    """(icono, rótulo, nota) de un paso que introduce algo y no se juzga. Decía siempre
    «Introduce un objeto», también cuando traía una condición que nadie comprobó (19-12-2026)."""
    from nucleo.revisor.decidir import ESTADOS
    icono, rotulo = ESTADOS["objeto"]
    if dado:
        return icono, "Se toma como dado: Lean no lo comprobó", (
            "lo lee como una definición, y dice algo más que dar nombre: compara si tu texto aquí "
            "solo define o también afirma. Lo que se apoya en este paso vale si esto vale")
    if d.get("nota"):
        return icono, rotulo, ""                # ya lleva la suya
    if d.get("declaracion") and d.get("tactica"):
        return icono, rotulo, "Lean comprobó que solo da nombre a algo"
    if paso.get("clase") == "sea" and _plano(prop) not in ("", "True"):
        return icono, rotulo, (
            "Lean toma su condición como dada. Si es uno cualquiera, así tiene que ser; si tu "
            "prueba necesita que exista uno así, eso no está comprobado")
    return icono, rotulo, ""


def _leido(rev: dict) -> tuple:
    """(lectura, formalización) de una revisión grabada."""
    from nucleo.revisor.formal import Formal
    from nucleo.revisor.lectura import Lectura
    return (Lectura.de_dict((rev or {}).get("lectura") or {}),
            Formal.de_dict((rev or {}).get("formal") or {}))


def _dados(rev: dict, dec: dict) -> set:
    """`dependencias.dados` de una revisión grabada, o nada si no se puede leer."""
    try:
        return dep.dados(dec, *_leido(rev))
    except Exception:                                           # noqa: BLE001
        return set()


def lo_que_puede_cambiar(rev: dict) -> dict:
    """`cuantificadores.de_la_prueba` de una revisión grabada, o {} si no se puede leer."""
    try:
        return cuantificadores.de_la_prueba(*_leido(rev))
    except Exception:                                           # noqa: BLE001
        return {}


def _frases(xs) -> str:
    """Varias notas seguidas, cada una como su frase."""
    return " ".join(x[:1].upper() + x[1:] + ("" if x.endswith((".", "»", "…")) else ".")
                    for x in (_plano(y) for y in xs) if x)


_DECLARACION = re.compile(r"^((?:private\s+)?(?:theorem|lemma)\s+\S+)\s*")


def _declaracion_en_partes(linea: str):
    """(«theorem paso_p1», [grupos de ligaduras], lo que sigue) de una declaración escrita en
    una línea, o None."""
    m = _DECLARACION.match(linea)
    if not m:
        return None
    i, grupos = m.end(), []
    while i < len(linea) and linea[i] in "({[⦃":
        prof, j = 0, i
        while j < len(linea):
            if linea[j] in "({[⦃⟨":
                prof += 1
            elif linea[j] in ")}]⦄⟩":
                prof -= 1
                if prof == 0:
                    break
            j += 1
        grupos.append(linea[i:j + 1])
        i = j + 1
        while i < len(linea) and linea[i] == " ":
            i += 1
    return m.group(1), grupos, linea[i:]


#: lo que ocupa el contexto común en cada declaración del listado compacto
CONTEXTO_COMUN = "«contexto común»"


def fichero_compacto(fichero: str, ancho: int = 92) -> tuple:
    """(el fichero con lo que TODAS sus declaraciones tienen delante escrito una vez arriba,
    cuántas ligaduras se quitaron de cada una). EN EL PDF ERAN 16 DE 35 PÁGINAS (20-12-2026):
    las mismas 29 nociones, hipótesis y citas, repetidas en cada declaración. Así no compila:
    el exacto va adjunto. Con menos de tres ligaduras comunes, el fichero tal cual y 0."""
    lineas = (fichero or "").split("\n")
    partes = {i: p for i, p in ((i, _declaracion_en_partes(x)) for i, x in enumerate(lineas)) if p}
    if len(partes) < 2:
        return fichero, 0
    comun: list = []
    for grupos in zip(*(p[1] for p in partes.values())):
        if len(set(grupos)) != 1:
            break
        comun.append(grupos[0])
    if len(comun) < 3:
        return fichero, 0
    cabecera, linea = ["-- %s: lo que TODAS las declaraciones tienen delante" % CONTEXTO_COMUN,
                       "-- (en el fichero exacto va escrito en cada una):"], "--  "
    for g in comun:
        if len(linea) + len(g) + 1 > ancho and linea.strip() != "--":
            cabecera.append(linea)
            linea = "--  "
        linea += " " + g
    cabecera.append(linea)
    out, puesta = [], False
    for i, x in enumerate(lineas):
        if i in partes:
            if not puesta:
                out += cabecera + [""]
                puesta = True
            cabeza, grupos, resto = partes[i]
            out.append(" ".join([cabeza, CONTEXTO_COMUN] + grupos[len(comun):] + [resto]))
        else:
            out.append(x)
    return "\n".join(out), len(comun)


def como_leer(revisiones: list) -> list:
    """«Cómo leer este informe», con SOLO lo que sale en él (20-12-2026). Antes era un párrafo
    de doce líneas al principio, con rótulos que el informe ni traía. `revisiones`: [(pieza,
    revisión)]."""
    revs = [r for _p, r in revisiones or []]
    decs = [d for r in revs for d in dep.de_la_revision(r).values()]
    estados = {d.get("estado") for d in decs}
    fuera = [x for r in revs for x in de_fuera(r)]
    out = ["Lean comprueba lo que está escrito en Lean. Cada paso lo pasó a Lean un modelo de "
           "lenguaje: que diga lo mismo que tu frase no lo comprueba nadie, lo tienes que mirar "
           "tú, y por eso van juntos en la tabla «Paso a paso»."]
    if any(x["clase"] in ("hecho", "de_mas") for x in fuera):
        out.append("Al pasar la prueba a Lean, el sistema escribe hechos que el texto usa o da por "
                   "sabidos (F1, F2…), y Lean no los comprueba. «Se sigue si vale F2»: el paso "
                   "depende de uno de ellos. «No comprobado»: el paso es uno de ellos, o uno de "
                   "ellos ya lo dice.")
    if any(x["clase"] == "abstracta" for x in fuera):
        out.append("Las nociones que Mathlib no tiene entran como abstractas, un nombre sin "
                   "definición: con ellas, Lean comprueba cómo encajan los pasos, no lo que esas "
                   "nociones son.")
    if any(x["clase"] == "cita" for x in fuera):
        out.append("Lo que la prueba cita, Lean lo toma como hipótesis: que diga lo que la prueba "
                   "le atribuye lo tiene que mirar una persona contra su fuente.")
    if hojas(revisiones):
        out.append("Las definiciones de tu documento las escribió en Lean un modelo, cada una al "
                   "lado de su frase. Lean comprueba que están bien escritas, no que digan lo "
                   "mismo: lo que se comprobó con una que no lo diga no es de tu documento.")
    if "se_sigue_con_prueba" in estados:
        out.append("«Se sigue, con una prueba que escribió el modelo»: las tácticas automáticas no "
                   "llegaban. Lean aceptó la prueba, así que el paso sale de lo que tiene delante, "
                   "pero no dice que salga por la razón que da tu texto.")
    if "no_se_sigue" in estados:
        out.append("«No se sigue» solo se dice cuando Lean compiló un contraejemplo.")
    if "no_se_sigue_de_lo_citado" in estados:
        out.append("«No se sigue de lo que citas»: Lean compiló un caso en que lo citado vale y el "
                   "paso no. Falta una cita o una definición; no es un contraejemplo al resultado.")
    if "no_decidido" in estados:
        out.append("«Lean no lo decidió» no es un veredicto contra la prueba: dice hasta dónde "
                   "llegaron sus tácticas con lo que quedó escrito.")
    lect = [(r.get("lectura") or {}) for r in revs]
    if any(h.get("del_contexto") for x in lect for h in x.get("hipotesis") or []
           if isinstance(h, dict)) or any(x["clase"] == "estructura" for x in fuera):
        out.append("Lo comprobado vale también con los supuestos que se tomaron del resto del "
                   "documento y con las estructuras que se supusieron: el veredicto de cada prueba "
                   "los nombra.")
    return out


#: lo que se repetía en cada fila (20-12-2026: siete veces en una prueba): va una vez, en la
#: leyenda (`SIN_DECIDIR`)
_COLETILLAS = ("No es un límite de las tácticas, y no quiere decir que tu paso esté mal.",
               "No es un límite de las tácticas ni dice que tu prueba esté mal.",
               "No quiere decir que el paso esté mal.", "No quiere decir que esté mal.")
#: la nota de antes del 20-12-2026 para un paso sobre nociones abstractas: decía «no puede buscar
#: contraejemplos» y lo acababa de buscar
_ABSTRACTAS_DE_ANTES = "Este paso habla de nociones que Mathlib no tiene"
_ABSTRACTAS_CORTA = ("Habla de nociones que aquí son abstractas (Mathlib no las tiene): Lean no "
                     "lo dedujo de lo que tiene delante. Para decidirlo hace falta lo que dicen "
                     "sus definiciones.")


def _nota_corta(d: dict) -> str:
    """La nota de una fila, sin lo que se repetía en todas. Las grabadas antes traen la larga:
    la de las nociones sueltas se vuelve a escribir desde `sueltas`."""
    from nucleo.revisor.decidir import nota_de_sueltas
    nota = d.get("nota") or ""
    if d.get("estado") == "no_decidido" and d.get("sueltas"):
        return nota_de_sueltas(d["sueltas"])
    if nota.startswith(_ABSTRACTAS_DE_ANTES):
        return _ABSTRACTAS_CORTA
    for c in _COLETILLAS:
        nota = nota.replace(c, "")
    return " ".join(nota.split())


def frases_del_resumen(rev: dict) -> list:
    """Lo que se dice de la prueba, una frase por elemento: la primera es el veredicto. Las
    revisiones de antes del 19-12-2026 traen un solo párrafo."""
    return [x.strip() for x in ((rev or {}).get("resumen") or "").split("\n") if x.strip()]


def leyenda(rev: dict) -> str:
    """Lo que va debajo de la tabla de los pasos: qué quiere decir lo que ha salido en ella, y
    SOLO eso (20-12-2026: el párrafo de los hechos salía entero aunque la tabla no trajera ni un
    «No comprobado»)."""
    from nucleo.revisor.documento import SE_SIGUEN
    dec = dep.de_la_revision(rev)
    depende = {d.get("depende") for d in dec.values()
               if d.get("estado") in SE_SIGUEN or d.get("depende") in dep.SIN_COMPROBAR}
    numeros = [x["numero"] for x in de_fuera(rev) if x["numero"]]
    hechos = bool(numeros)
    # EL EJEMPLO, UNO DE ESTA PRUEBA (21-12-2026, probando la app): «el hecho F2» debajo de una
    # tabla que solo tiene F1 hacía buscar un F2 que no existe
    ej = numeros[0] if numeros else "F1"
    return " ".join(
        ([LEYENDA_SE_SIGUE] if hechos and depende & {dep.LIMPIO, "", None} else [])
        + ([LEYENDA_CON_PRUEBA] if any(d.get("estado") == "se_sigue_con_prueba"
                                       for d in dec.values()) else [])
        + ([_LEYENDA_SI_VALE % ej] if dep.SI_VALE in depende else [])
        + ([_LEYENDA_NO_COMPROBADO % ej] if depende & set(dep.SIN_COMPROBAR) else [])
        + ([LEYENDA_HECHOS] if hechos else [])
        + ([SIN_DECIDIR] if any(d.get("estado") == "no_decidido" for d in dec.values()) else [])
        + ([SE_JUZGA_EL_PASO] if any(d.get("sin_confirmar") for d in dec.values()) else [])
        + ([CERTIFICADO] if any(d.get("certificado") for d in dec.values()) else []))


#: si algún paso quedó sin decidir: lo que antes se repetía en cada fila, una vez (20-12-2026)
SIN_DECIDIR = (
    "«Lean no lo decidió»: sus tácticas no llegaron a deducirlo de lo que tiene delante; con "
    "«(nociones abstractas)», Lean solo puede usar la lógica, porque de esas nociones no sabe "
    "nada. «Falta lo que lo une con lo anterior»: el paso usa una noción que nada de lo de delante "
    "menciona, así que lo escrito no puede darlo. Ninguna de las dos dice que el paso esté mal: "
    "dicen hasta dónde llegó Lean con lo que quedó escrito.")


#: debajo de la tabla de los pasos: qué quiere decir cada cosa que puede salir
CERTIFICADO = ("«(certificado)»: con todo decidido, Lean volvió a compilar los pasos juntos en "
               "un fichero, y la prueba de ese no usa ningún axioma que no sea de Lean.")
#: si algún paso se apoya en otro que Lean no confirmó
SE_JUZGA_EL_PASO = (
    "Se juzga cada paso, no lo que lleva delante: uno que «se sigue» de otro que Lean no confirmó "
    "está bien deducido, pero el otro queda por comprobar. «De qué sale» dice cuál.")
#: cada rótulo de la tabla, solo si sale en ella (`leyenda`)
LEYENDA_SE_SIGUE = "«Se sigue»: Lean lo comprobó con lo que dice tu texto y lo que cita."
#: la prueba del paso la escribió el modelo (28-12-2026, `probar.py`)
LEYENDA_CON_PRUEBA = (
    "«Con una prueba que escribió el modelo»: las tácticas automáticas no llegaban, y Lean aceptó "
    "la que escribió el modelo. El paso sale de lo que tiene delante; que salga por tu razón, no "
    "lo dice.")
#: con el número de un hecho de la prueba (`leyenda`)
_LEYENDA_SI_VALE = (
    "«Se sigue si vale el hecho %s»: Lean lo comprobó usando un hecho que escribió el sistema al "
    "pasar tu prueba a Lean, y ese hecho no lo ha comprobado nadie.")
_LEYENDA_NO_COMPROBADO = (
    "«No comprobado»: el paso ES uno de los hechos que escribió el sistema (o sale de él sin "
    "más), «lo afirma %s» (el hecho dice ya el paso, con lo de delante como premisas), o al "
    "pasarlo a Lean quedó vacío o diciendo menos que tu texto; Lean no comprobó lo que afirma, y "
    "no quiere decir que esté mal.")
LEYENDA_SI_VALE = _LEYENDA_SI_VALE % "F2"
LEYENDA_NO_COMPROBADO = _LEYENDA_NO_COMPROBADO % "F2"
LEYENDA_HECHOS = "Los hechos, con su número, están en «Lo que la prueba toma de fuera»."
LEYENDA = " ".join((LEYENDA_SE_SIGUE, LEYENDA_SI_VALE, LEYENDA_NO_COMPROBADO, LEYENDA_HECHOS))
