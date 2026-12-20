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
                          "lo_usan": lo_usan(nombre)})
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
    return {"filas": filas, "avisos": avisos}


def pasos(rev: dict) -> list:
    """[{id, frase, lean, icono, rotulo, certificado, sale_de, por_que, conceptos}] de cada
    decisión, en su orden."""
    from nucleo.revisor.decidir import en_palabras, frase_de_estructura, tactica_de
    dec = dep.de_la_revision(rev)
    formal = (rev or {}).get("formal") or {}
    props = {k: (v.get("prop") if isinstance(v, dict) else "")
             for k, v in (formal.get("pasos") or {}).items()}
    leidos = {p.get("id"): p for p in ((rev or {}).get("lectura") or {}).get("pasos") or []}
    num = dep.numeros(formal)
    cambian = lo_que_puede_cambiar(rev)
    dados = _dados(rev, dec)
    fallo = dep.donde_falla(dec, (rev or {}).get("veredicto_enunciado") or "", dados)
    out = []
    for pid, d in dec.items():
        base = leidos.get(pid.partition(".r")[0]) or {}
        estructura = frase_de_estructura(pid)
        prop = props.get(pid) or ""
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
        if d.get("tactica") and d.get("estado") not in ("no_decidido", "objeto"):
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
        if d.get("nota"):
            por_que.append(d["nota"])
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
            por_que.append("el modelo, al leer, apuntó que esto queda sin decir: %s" % falta)
        # «No comprobado … (certificado)» se contradecía: de un paso que es un hecho del
        # sistema, lo que Lean compiló es esa hipótesis devuelta a sí misma
        cert = bool(d.get("certificado")) and d.get("estado") != "objeto" \
            and d.get("depende") not in dep.SIN_COMPROBAR
        out.append({"id": pid, "frase": frase, "lean": _plano(prop), "icono": icono,
                    "rotulo": rotulo, "certificado": cert,
                    "dicho": rotulo + (" (certificado)" if cert else ""),
                    "sale_de": dep.de_que_sale(d, num, dec), "por_que": _frases(por_que),
                    "conceptos": d.get("conceptos") or {}})
    return out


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


def frases_del_resumen(rev: dict) -> list:
    """Lo que se dice de la prueba, una frase por elemento: la primera es el veredicto. Las
    revisiones de antes del 19-12-2026 traen un solo párrafo."""
    return [x.strip() for x in ((rev or {}).get("resumen") or "").split("\n") if x.strip()]


def leyenda(rev: dict) -> str:
    """Lo que va debajo de la tabla de los pasos: qué quiere decir lo que ha salido en ella."""
    return " ".join(
        ([LEYENDA] if any(x["numero"] for x in de_fuera(rev)) else [])
        + ([SE_JUZGA_EL_PASO] if any(d.get("sin_confirmar")
                                     for d in dep.de_la_revision(rev).values()) else [])
        + [CERTIFICADO])


#: debajo de la tabla de los pasos: qué quiere decir cada cosa que puede salir
CERTIFICADO = ("«(certificado)»: con todo decidido, Lean volvió a compilar los pasos juntos en "
               "un fichero, y la prueba de ese no usa ningún axioma que no sea de Lean.")
#: si algún paso se apoya en otro que Lean no confirmó
SE_JUZGA_EL_PASO = (
    "Se juzga cada paso, no lo que lleva delante: uno que «se sigue» de otro que Lean no confirmó "
    "está bien deducido, pero el otro queda por comprobar. «De qué sale» dice cuál.")
#: y, si el sistema escribió algún hecho
LEYENDA = (
    "«Se sigue»: Lean lo comprobó con lo que dice tu texto y lo que cita. «Se sigue si vale el "
    "hecho F2»: Lean lo comprobó usando un hecho que escribió el sistema al pasar tu prueba a "
    "Lean, y ese hecho no lo ha comprobado nadie. «No comprobado»: el paso ES uno de esos "
    "hechos (o sale de él sin más), o al pasarlo a Lean quedó vacío o diciendo menos que tu "
    "texto; Lean no comprobó lo que afirma, y no quiere decir que esté mal. Los hechos, con su "
    "número, están en «Lo que la prueba toma de fuera».")
