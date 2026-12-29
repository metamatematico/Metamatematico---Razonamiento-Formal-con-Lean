# -*- coding: utf-8 -*-
"""Lo que el sistema hizo con tu consulta, y por qué. Para el alumno.

EL HUECO QUE CIERRA
-------------------
Este repositorio calcula una cantidad enorme de rastro y no le enseña casi
nada a quien pregunta. `decisor.py` decide POR CONSULTA qué capacidades
corren, con la evidencia de cada una contra su modelo nulo y el coste en
llamadas al modelo y compilaciones de Lean. El emparejador sabe si los skills
vinieron del chat, del emparejador o de las palabras. `Viaje` y
`Levantamiento` devuelven su motivo cuando no hay respuesta. La revisión de
notación guarda qué tramos reconoció.

Todo eso existe, se calcula en cada consulta, y termina en la página de
ANÁLISIS o en un script de informe. Al alumno le llega un veredicto y una
explicación en prosa. Es la misma forma de los tres fallos que este sistema ya
se comió: el dato estaba y no se pasaba.

QUE ESTE MODULO NO HACE
-----------------------
No calcula nada nuevo y no explica la MATEMÁTICA —de eso se encarga la
respuesta—. Explica el PROCESO: qué se entendió, qué se activó, qué se ofreció
al modelo, qué se decidió y qué contestó Lean.

LA REGLA: CADA AFIRMACION CON SU RESPALDO, Y EL SILENCIO TAMBIEN SE CUENTA
--------------------------------------------------------------------------
Dos cosas que un panel de explicabilidad hace mal por omisión y aquí no:

  · Una capacidad APAGADA se enseña igual que una encendida, con su motivo.
    «El lazo por pasos no corrió porque su puerta con modelo no se ha corrido»
    le dice al alumno más sobre este sistema que cualquier lista de lo que sí
    corrió. Y lo que se midió PEOR que su nulo ya no está en el código: se
    quitó, con su cifra guardada (`data/descartado.json`).

  · Una cifra va con su modelo nulo o no va. Decir «el vocabulario acierta el
    21,5 %» sin decir que el azar acierta el 1,45 % no explica nada: no se
    sabe si 21,5 es mucho o poco. Y las dos se leen de su medición
    (`nucleo/cifras.py::medida`), no se escriben a mano.

Si una parte del rastro no está disponible, el paso lo dice —«no consta»— en
vez de desaparecer. Un panel que oculta sus huecos enseña un sistema que no
existe.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


#: Las tres procedencias que puede tener un skill activado, en castellano.
PROCEDENCIA = {
    "chat": "de tu consulta, por el camino real del chat",
    "emparejador": "del emparejador de palabras sobre el grafo",
    "palabras": "de las palabras sueltas, sin emparejador",
}


@dataclass
class Paso:
    """Un tramo del proceso, tal y como se le cuenta al alumno."""
    clave: str
    titulo: str
    #: qué pasó, en una o dos frases
    detalle: str = ""
    #: la lista concreta —skills, nombres, tácticas—, si la hay
    items: list = field(default_factory=list)
    #: la cifra que respalda este paso, SIEMPRE con su nulo cuando existe
    respaldo: str = ""

    def __bool__(self) -> bool:
        return bool(self.detalle or self.items)


@dataclass
class Explicacion:
    pasos: list = field(default_factory=list)
    #: capacidades que NO corrieron, con su motivo
    apagadas: list = field(default_factory=list)
    #: llamadas al modelo y compilaciones de Lean que costó esta consulta
    coste: dict = field(default_factory=dict)
    #: el trozo del grafo que tocó la consulta, en DOT: lo que activaron las
    #: palabras y lo que usó Lean (`nucleo/graph/codificacion.py::dibujo`)
    dibujo: str = ""
    #: los subcarcajes de la consulta COMO DATOS (`nucleo/graph/subcarcaj.py`):
    #: el de la búsqueda, el de las tácticas, el que salió de Lean y los dos
    #: comparados. El informe en PDF los dibuja con LaTeX y los cuenta en tablas
    #: (`nucleo/utils/informe_pdf.py`); la pantalla sigue pintando `dibujo`.
    grafos: dict = field(default_factory=dict)
    #: la pregunta tal como se escribió y tal como el sistema la leyó, ENTERAS.
    #: El paso «idioma» las recorta a 160 caracteres para que quepan en el
    #: panel; en el informe el alumno tiene que poder leer su propia pregunta.
    entrada: dict = field(default_factory=dict)

    def a_dict(self) -> dict:
        return {
            "pasos": [{"clave": p.clave, "titulo": p.titulo,
                       "detalle": p.detalle, "items": p.items,
                       "respaldo": p.respaldo}
                      for p in self.pasos if p],
            "apagadas": self.apagadas,
            "coste": self.coste,
            "dibujo": self.dibujo,
            "grafos": self.grafos,
            "entrada": self.entrada,
        }


def _nombre_legible(sid: str) -> str:
    """El nombre de un nodo como lo lee el alumno: en español.

    El grafo guarda los nombres en inglés («Triangle Geometry»), que es el
    idioma del aparato, y hasta el 14-11-2026 el panel enseñaba el
    identificador sin guiones: «triangle geometry» en medio de una frase en
    español. Los rótulos están en `nucleo/graph/nombres_es.py`; un nodo que no
    esté allí —un módulo de Mathlib— se sigue diciendo por su identificador.
    """
    try:
        from nucleo.graph.nombres_es import NOMBRES
        if sid in NOMBRES:
            return NOMBRES[sid]
    except Exception:                                           # noqa: BLE001
        pass
    return (sid or "").replace("-", " ")


#: las áreas del clasificador de consultas, dichas en español
AREA_ES = {
    "algebra": "álgebra", "analysis": "análisis", "category-theory": "teoría de categorías",
    "combinatorics": "combinatoria", "computation": "computación", "geometry": "geometría",
    "lean-tactics": "tácticas de Lean", "logic": "lógica", "number-theory": "teoría de números",
    "optimization": "optimización", "probability": "probabilidad",
    "proof-strategies": "estrategias de prueba", "set-theory": "teoría de conjuntos",
    "topology": "topología",
}


def partes_de_la_lectura(lectura: str) -> tuple:
    """`"X | also: Y"` -> `("X", "Y")`.

    El formalizador declara la lectura que tomó en un comentario con ese
    formato, que es para la máquina. Al alumno se le dice con palabras.
    """
    import re
    tomada, _, otras = (lectura or "").partition("|")
    otras = re.sub(r"^\s*also\s*:\s*", "", otras.strip(), flags=re.I)
    return tomada.strip().rstrip("."), otras.strip().rstrip(".")


def lectura_legible(lectura: str) -> str:
    """La lectura declarada, en una frase: «X. Otras lecturas posibles: Y»."""
    tomada, otras = partes_de_la_lectura(lectura)
    if not otras:
        return tomada
    return "%s. Otras lecturas posibles: %s" % (tomada, otras)


def _lineas_que_importan(codigo: str, tope: int = 6) -> list:
    """Las líneas del código que dicen algo, sin el encabezado.

    Un `import` le dice al alumno dónde vive una definición, no qué se
    demostró. Si al quitarlos no queda nada —que puede pasar—, se devuelve
    lo que había: enseñar el encabezado es peor que enseñarlo todo, pero
    mucho mejor que dejar el hueco en blanco sin explicar por qué.
    """
    lineas = [l for l in (codigo or "").strip().split("\n") if l.strip()]
    cuerpo = [l for l in lineas
              if not l.lstrip().startswith(("import ", "open ", "set_option",
                                            "namespace ", "end "))]
    return (cuerpo or lineas)[:tope]


def _imports_por_origen(codigo: str, del_grafo: list, reparados: list) -> list:
    """De dónde salió cada `import` del fichero que Lean compiló.

    [(origen, [(módulo, por qué)])], en el orden en que se cuentan. Hasta el
    15-11-2026 el paso enseñaba solo los del grafo: 5 de los 20 que Lean vio
    en la consulta del teorema espectral. Los demás los ponen la cabecera
    fija, la reparación y las palabras del código (`LeanClient._normalize_code`),
    y se leen de las mismas tablas que usa el cliente para que no puedan
    decir otra cosa.
    """
    imports = list(dict.fromkeys(
        l.strip()[len("import "):].strip() for l in (codigo or "").splitlines()
        if l.strip().startswith("import ")))
    if not imports:
        return []
    try:
        from nucleo.lean.client import LeanClient
        fija = [l[len("import "):].strip() for l in LeanClient._SAFE_HEADER.splitlines()
                if l.startswith("import ")]
        temas: dict = {}
        for claves, imp in LeanClient._TOPIC_IMPORTS:
            temas.setdefault(imp[len("import "):].strip(), []).extend(claves)
    except Exception:                                           # noqa: BLE001
        fija, temas = [], {}
    grafo, reparados = set(del_grafo or []), set(reparados or [])
    # las palabras clave se buscan donde las buscó el cliente: en el código
    # ANTES de ponerle la cabecera fija y la de temas
    sin_cabecera = "\n".join(
        l for l in (codigo or "").splitlines()
        if not (l.strip().startswith("import ")
                and l.strip()[len("import "):].strip() in set(fija) | set(temas)
                and l.strip()[len("import "):].strip() not in grafo | reparados))

    def _de_palabra(c: str) -> bool:
        return c.isalnum() or c == "_"

    def _linea_de(i: int) -> str:
        ini = sin_cabecera.rfind("\n", 0, i) + 1
        fin = sin_cabecera.find("\n", i)
        return sin_cabecera[ini:fin if fin >= 0 else len(sin_cabecera)].strip()

    def _por_que(m: str) -> str:
        """La palabra clave que lo trajo, y dónde estaba: «Group» llega dentro
        de «NormedAddCommGroup», y «Matrix» dentro de un `import` que puso el
        grafo, no del teorema. Eso el alumno no lo adivinaría."""
        vistas = []
        for k in temas.get(m, []):
            nucleo = k.strip()
            if not nucleo:
                continue
            sitios, i = [], sin_cabecera.find(k)
            while i >= 0:
                sitios.append(i)
                i = sin_cabecera.find(k, i + 1)
            if not sitios:
                continue
            # mejor donde lo dice el código que donde lo dice un `import`
            i = next((x for x in sitios if not _linea_de(x).startswith("import ")),
                     sitios[0])
            linea = _linea_de(i)
            if linea.startswith("import "):
                vistas.append("«%s», en el `import %s`" % (nucleo, linea[len("import "):].strip()))
            else:
                j = i + k.index(nucleo)
                ini, fin = j, j + len(nucleo)
                while ini > 0 and _de_palabra(sin_cabecera[ini - 1]):
                    ini -= 1
                while fin < len(sin_cabecera) and _de_palabra(sin_cabecera[fin]):
                    fin += 1
                palabra = sin_cabecera[ini:fin]
                vistas.append("«%s»" % nucleo if palabra == nucleo
                              else "«%s», dentro de «%s»" % (nucleo, palabra))
            if len(vistas) == 2:
                break
        return ", y por ".join(vistas)

    grupos = {"grafo": [], "reparacion": [], "fija": [], "temas": [], "modelo": []}
    for m in imports:
        if m == "Mathlib":
            grupos["modelo"].append((m, ""))
        elif m in grafo:
            grupos["grafo"].append((m, ""))
        elif m in reparados:
            grupos["reparacion"].append((m, ""))
        elif m in fija:
            grupos["fija"].append((m, ""))
        elif m in temas:
            grupos["temas"].append((m, _por_que(m)))
        else:
            grupos["modelo"].append((m, ""))
    return [(k, v) for k, v in grupos.items() if v]


#: cómo se dice cada origen de un `import`
_ORIGEN_DEL_IMPORT = {
    "grafo": "por los nombres que ofreció el grafo",
    "reparacion": "los añadió la reparación, porque Lean no encontraba un nombre",
    "fija": "la cabecera fija, que va siempre: tácticas básicas y los reales",
    "temas": "por palabras que aparecen en el código",
    "modelo": "los escribió el modelo",
}

#: lo que dijo Lean, en palabras
_ESTADO_ES = {"ERROR": "lo rechazaba", "SUCCESS": "lo aceptó",
              "SORRY": "lo aceptó con huecos (`sorry`)", "TIMEOUT": "no terminó"}


def _enumera(xs: list, conj: str = "y", codigo: bool = False) -> str:
    """«a, b y c» —o «a, b ni c»—, con los nombres de Lean como código."""
    xs = ["`%s`" % x if codigo else str(x) for x in xs]
    if len(xs) <= 1:
        return "".join(xs)
    return "%s %s %s" % (", ".join(xs[:-1]), conj, xs[-1])


def _reparacion_en_palabras(rondas: list) -> tuple:
    """(frase, módulos añadidos) de lo que hizo la reparación de imports."""
    frases, modulos = [], []
    for r in rondas or []:
        faltaban = [n for n in r.get("faltaban") or [] if n]
        mods = [m for m in r.get("modulos") or [] if m]
        modulos += [m for m in mods if m not in modulos]
        f = ("Lean no encontraba %s con la cabecera recortada"
             % _enumera(faltaban[:6], "ni", codigo=True) if faltaban
             else "Lean no encontraba un nombre con la cabecera recortada")
        f += ("; se buscó en Mathlib dónde se %s y se %s %s"
              % (_plural(len(faltaban), "declara", "declaran"),
                 _plural(len(mods), "añadió su módulo,", "añadieron sus módulos,"),
                 _enumera(mods, "y", codigo=True)) if mods else "")
        antes = _ESTADO_ES.get(r.get("antes", ""), r.get("antes", ""))
        despues = _ESTADO_ES.get(r.get("despues", ""), r.get("despues", ""))
        f += ". Antes Lean %s; con %s, %s" % (antes, _plural(len(mods), "él", "ellos"),
                                               despues)
        frases.append(f)
    return ". ".join(frases), modulos


def _si_actuo(nombre: str, *, hechos: dict, contexto: dict, con_notacion,
              area: str, estado_lean: str, lo_que_lean_uso) -> tuple:
    """(«actuo» | «sin_trabajo» | None, por qué) de una capacidad ENCENDIDA.

    Cada regla mira el rastro de lo que pasó en la consulta, no el catálogo.
    None quiere decir que el rastro no lo dice: se nombra sin acreditarle
    nada (ver el paso «decisor» de `explicar`).
    """
    ofrecidos = (contexto or {}).get("mathlib_verificado") or {}
    cascada = bool(hechos.get("cascada"))
    sin_sorry = "la prueba no dejó ningún `sorry` que cerrar"
    if nombre == "revision_de_sintaxis":
        if con_notacion is False:
            return "sin_trabajo", "tu pregunta no traía notación que revisar"
        return ("actuo", "") if con_notacion else (None, "")
    if nombre == "clasificacion_por_palabras_clave":
        return ("actuo", "") if area else (None, "")
    if nombre == "nombres_de_mathlib_en_el_prompt":
        if any(not str(k).startswith("Mathlib · ") for k in ofrecidos):
            return "actuo", ""
        return "sin_trabajo", "el grafo no tenía nombres comprobados para lo que activaste"
    if nombre == "mapas_de_mathlib_en_el_prompt":
        if any(str(k).startswith("Mathlib · ") for k in ofrecidos):
            return "actuo", ""
        return "sin_trabajo", "ningún tema de los mapas de Mathlib coincidió con tu pregunta"
    if nombre == "contexto_del_grafo_en_el_sistema":
        if (contexto or {}).get("relevant_skills"):
            return "actuo", ""
        return "sin_trabajo", "tus palabras no activaron ningún nodo"
    if nombre in ("cascada_por_estado", "modelo_de_orden_de_cascada", "premisas_hibridas"):
        if cascada:
            return "actuo", ""
        if "cascada" not in hechos:
            return None, ""
        return "sin_trabajo", {
            "SUCCESS": sin_sorry,
            "ERROR": "el código no compiló, así que no hubo `sorry` que cerrar",
        }.get(estado_lean, "la cascada no llegó a correr")
    if nombre == "mathlib_entero_ante_error":
        if hechos.get("entero_probado"):
            return "actuo", ""
        if "entero_probado" not in hechos:
            return None, ""
        if hechos.get("reparacion"):
            return "sin_trabajo", ("la reparación de imports ya había resuelto el "
                                   "error de la cabecera recortada")
        return "sin_trabajo", "Lean no dio ningún error con la cabecera recortada"
    if nombre == "lo_que_lean_uso_en_el_grafo":
        if (lo_que_lean_uso or {}).get("disponible"):
            return "actuo", ""
        return ("sin_trabajo", "Lean no llegó a decir qué usó") if estado_lean else (None, "")
    if nombre == "verificacion_con_lean":
        return ("actuo", "") if estado_lean else (None, "")
    if nombre == "varios_intentos":
        n = hechos.get("intentos")
        if n is None:
            return None, ""
        return ("actuo", "") if n > 1 else (
            "sin_trabajo", "el primer intento ya valía" if n else
            "la prueba ya estaba guardada")
    if nombre == "busqueda_en_toda_mathlib":
        if hechos.get("en_toda_mathlib") is not None:
            return "actuo", ""
        return (None, "") if hechos.get("intentos") is None else (
            "sin_trabajo", "no quedó ningún enunciado con la prueba sin hacer")
    if nombre == "aviso_de_fidelidad":
        if "dictamen" not in hechos:
            return None, ""
        return ("actuo", "") if hechos["dictamen"] else (
            "sin_trabajo", "no quedó ninguna prueba verificada que comparar con tu "
            "pregunta, o tu proveedor no es con el que se calibró")
    return None, ""


def _pasos_de_los_intentos(intentos: list, entregado: dict) -> list:
    """Cuántas veces se intentó y si el teorema es lo preguntado (27-12-2026)."""
    from nucleo.intento import CORTA, VIAS
    pasos = []
    if (entregado or {}).get("de_memoria") == "pregunta":
        return [Paso(
            "intentos", "De dónde salió la prueba",
            detalle="esta misma pregunta ya se había demostrado aquí, así que no se "
                    "preguntó al modelo: Lean comprobó otra vez la prueba guardada.")]
    if len(intentos) > 1:
        como = []
        for i in intentos:
            fue = ("verificado" + (", pero no era lo preguntado" if i.get("fiel") is False else "")
                   if i.get("verifica") else
                   _ESTADO_ES.get(i.get("estado", ""), i.get("estado", "")))
            n = i.get("numero", 0)
            via = " (con otro prompt, más corto)" if VIAS[n - 1:n] == (CORTA,) else ""
            como.append("intento %d%s: %s" % (n, via, fue))
        pasos.append(Paso(
            "intentos", "Cuántas veces se intentó",
            detalle="el primer intento no bastó y el modelo lo escribió otra vez desde "
                    "cero. Se entrega el intento %d de %d." % (
                        (entregado or {}).get("numero", 1), len(intentos)),
            items=como, respaldo=_respaldo_de_los_intentos()))
    if (entregado or {}).get("de_memoria") == "enunciado":
        pasos.append(Paso(
            "memoria", "De dónde salió la prueba",
            detalle="el modelo escribió el enunciado y dejó la prueba sin hacer; ese "
                    "enunciado ya se había demostrado aquí, se le puso aquella prueba y "
                    "Lean la aceptó."))
    halladas = (entregado or {}).get("en_toda_mathlib")
    if halladas:
        pasos.append(Paso(
            "en_toda_mathlib", "Quién encontró la prueba",
            detalle="el modelo escribió el enunciado y no la prueba. Tras el último intento, "
                    "el sistema probó sus tácticas con toda Mathlib delante, y no solo con "
                    "los módulos que la consulta necesitaba. Cerró con esto, y Lean lo "
                    "volvió a comprobar:",
            items=list(halladas)))
    fiel = (entregado or {}).get("fiel")
    if (entregado or {}).get("verifica") and fiel is not None:
        from nucleo.respuesta import acierto_del_juez
        a = acierto_del_juez()
        motivo = ((entregado or {}).get("motivo") or "").strip().rstrip(".")
        pasos.append(Paso(
            "fidelidad", "¿Es lo que preguntaste?",
            detalle=("un segundo modelo leyó tu pregunta y el teorema, sin saber qué "
                     "había dicho Lean, y %s. Esto Lean no lo puede comprobar."
                     % ("no vio diferencia" if fiel else
                        "vio una diferencia" + (": «%s»" % motivo if motivo else ""))),
            respaldo=("frente a una revisión a mano, ese segundo modelo acertó en %d de "
                      "%d: es un aviso, no un veredicto" % a if a else "")))
    return pasos


def _respaldo_de_los_intentos() -> str:
    """Las cifras, leídas de su fichero (`scripts/varios_intentos.py`)."""
    import json
    from nucleo.rutas import RAIZ
    try:
        d = json.loads((RAIZ / "data" / "varios_intentos_2026-12-27.json")
                       .read_text(encoding="utf-8"))
        o = d["ordenes"]["29-10 primero"]
        return ("sobre %d consultas grabadas, con un intento salen %d verificadas y fieles, "
                "y con hasta tres, %d. Repetir no cuela una prueba falsa: quien "
                "acepta es siempre Lean"
                % (d["consultas"], o["uno"]["fieles"], o["tres_con_juez"]["fieles"]))
    except Exception:                                           # noqa: BLE001
        return ""


def _motivo_medido(cap, veredicto) -> str:
    """«precisión de los nombres: 21,5 %, frente a 1,45 % de ofrecer los
    nombres más frecuentes de Mathlib», con las cifras que leyó el decisor.

    El motivo que el decisor escribe para sí —«precisión de los nombres (%)
    21,531 contra 1,452 (…)»— llegaba así al alumno, con tres decimales y el
    «(%)» suelto (15-11-2026)."""
    ev = getattr(cap, "evidencia", None)
    real = getattr(veredicto, "real", None)
    nulo = getattr(veredicto, "nulo", None)
    if ev is None or real is None or nulo is None:
        return ""
    from nucleo.cifras import porcentaje
    from nucleo.decisor import _cifra
    es_pct = "(%)" in ev.metrica
    metrica = ev.metrica.replace("(%)", "").strip().rstrip(",")
    fmt = porcentaje if es_pct else _cifra
    return "%s: %s, frente a %s de %s" % (metrica, fmt(real), fmt(nulo), ev.contra)


def _motivo_legible(motivo: str) -> str:
    """El motivo del decisor, dicho para el alumno."""
    m = (motivo or "").strip()
    if not m:
        return ""
    if m.startswith(("gratis y sin contraindicaci", "gratis y sin contra")):
        return "no se ha medido contra no hacerlo; corre porque es gratis"
    if m.startswith(("es el proposito", "es el propósito")):
        return "es el propósito del sistema, no un extra"
    return m


#: los tipos de número, como los escribe quien pregunta
_PORTADOR = {"Real": "ℝ", "Nat": "ℕ", "Int": "ℤ", "Rat": "ℚ", "Complex": "ℂ",
             "NNReal": "ℝ≥0", "ENNReal": "ℝ≥0∞", "EReal": "ℝ ∪ {±∞}", "PNat": "ℕ⁺"}


def _lista(nombres, tope: int = 6, codigo: bool = False) -> str:
    """«a, b, c y 3 más», con los nombres de Lean entre acentos graves.

    Nunca «y 1 más»: el que sobra cabe en el sitio de la frase que lo cuenta,
    y en el informe en PDF el alumno se quedaba sin saber cuál era."""
    nombres = list(nombres)
    pinta = (lambda n: "`%s`" % n) if codigo else _nombre_legible
    if len(nombres) == tope + 1:
        tope += 1
    texto = ", ".join(pinta(n) for n in nombres[:tope])
    if len(nombres) > tope:
        texto += " y %d más" % (len(nombres) - tope)
    return texto


def _plural(n: int, uno: str, varios: str) -> str:
    return uno if n == 1 else varios


def _miles(n) -> str:
    """12345 -> «12 345», con espacio duro: así se escriben los millares."""
    try:
        return "{:,}".format(int(n)).replace(",", "\u00a0")
    except Exception:                                           # noqa: BLE001
        return str(n)


#: la clase de un nodo, en singular y en plural
_CLASE_ES = {"CONCEPTO": ("concepto", "conceptos"), "TACTICA": ("táctica", "tácticas"),
             "ESTRATEGIA": ("estrategia", "estrategias"), "AREA": ("área", "áreas"),
             "MODULO": ("módulo de Mathlib", "módulos de Mathlib")}


def _por_clases(nodos: list) -> str:
    """«4 conceptos y 1 táctica»: cuántos nodos hay de cada clase."""
    cuenta: dict = {}
    for n in nodos:
        c = (n or {}).get("clase") or "CONCEPTO"
        cuenta[c] = cuenta.get(c, 0) + 1
    partes = ["%d %s" % (k, _plural(k, *_CLASE_ES.get(c, (c.lower(), c.lower()))))
              for c, k in cuenta.items()]
    if len(partes) <= 1:
        return partes[0] if partes else ""
    return ", ".join(partes[:-1]) + " y " + partes[-1]


_IDA_Y_VUELTA: Optional[dict] = None


def _ida_y_vuelta() -> dict:
    """La comprobación de la ida y vuelta que se hizo con Lean
    (`scripts/lo_que_lean_uso.py`), leída de su fichero. Vacía si no está."""
    global _IDA_Y_VUELTA
    if _IDA_Y_VUELTA is None:
        _IDA_Y_VUELTA = {}
        try:
            import io
            import json
            import pathlib
            from nucleo.rutas import dato
            rutas = sorted(pathlib.Path(dato("lo_que_lean_uso.json")).parent
                           .glob("lo_que_lean_uso_*.json"))
            if rutas:
                with io.open(rutas[-1], encoding="utf-8") as f:
                    _IDA_Y_VUELTA = json.load(f).get("ida_y_vuelta") or {}
        except Exception:                                       # noqa: BLE001
            _IDA_Y_VUELTA = {}
    return _IDA_Y_VUELTA


def _paso_decodificado(deco: dict, mostrado: list) -> Paso:
    """El paso «qué usó Lean de verdad», con lo que `decodificar` devolvió.

    Todo lo que dice sale de Lean o de la tabla de anclas; aquí solo se
    redacta. Las cifras del respaldo se calculan al vuelo —cuántos nodos
    tienen denotación— para que no se queden viejas escritas a mano."""
    titulo = "Qué usó Lean de verdad, en el grafo"
    if not deco.get("disponible"):
        return Paso("decodificado", titulo,
                    detalle="no consta: %s. Lo de arriba sigue siendo solo lo "
                            "que activaron tus palabras."
                            % (deco.get("motivo") or "Lean no lo dijo"))
    from nucleo.graph import codificacion as _cod
    cmp_ = _cod.comparar(mostrado, deco)
    del_enunciado = deco.get("enunciado") or {}
    de_la_prueba = {k: v for k, v in (deco.get("prueba") or {}).items()
                    if k not in del_enunciado}
    partes = ["esto no sale de tus palabras: se le preguntó a Lean qué "
              "constantes usa el enunciado que aceptó y en qué lemas de "
              "Mathlib se apoya la prueba, y eso se llevó a los nodos del "
              "grafo que esas constantes denotan"]
    if del_enunciado:
        partes.append("El enunciado habla de **%s**" % _lista(del_enunciado))
    else:
        partes.append("Ningún nodo del grafo nombra lo que dice el enunciado")
    if de_la_prueba:
        partes.append("La prueba se apoya además en lemas de **%s**"
                      % _lista(de_la_prueba))
    # EL ORDEN ES EL DE LO QUE MÁS IMPORTA, porque el panel breve corta en
    # cinco: primero la comparación con lo que se creyó, luego los lemas, y
    # al final el detalle de qué constante encendió qué nodo.
    items = []
    if mostrado:
        if cmp_["confirmados"]:
            items.append("de lo que activaron tus palabras, Lean confirmó: %s"
                         % _lista(cmp_["confirmados"]))
        else:
            items.append("de lo que activaron tus palabras, Lean no usó nada")
        if cmp_["solo_palabras"]:
            items.append("lo activaron tus palabras y Lean no lo usó: %s"
                         % _lista(cmp_["solo_palabras"]))
    if cmp_["solo_lean_enunciado"]:
        items.append("el enunciado que Lean aceptó habla de esto, y tus palabras "
                     "no lo habían activado: %s" % _lista(cmp_["solo_lean_enunciado"]))
    con_nodo = [l for l in (deco.get("lemas") or []) if l.get("nodos")]
    if con_nodo:
        texto = "; ".join("`%s` (habla de %s)" % (l["nombre"], _lista(l["nodos"], 3))
                          for l in con_nodo[:4])
        if len(con_nodo) > 4:
            texto += "; y %d más" % (len(con_nodo) - 4)
        items.append("la prueba se apoya en los lemas de Mathlib %s" % texto)
    fuera = deco.get("fuera") or {}
    ajenos = list(fuera.get("definiciones") or []) + list(fuera.get("lemas") or [])
    if ajenos:
        items.append("fuera del grafo —Lean lo usó y ningún nodo lo nombra "
                     "todavía—: %s" % _lista(ajenos, 10, codigo=True))
    if del_enunciado:
        items.append("qué constante del enunciado encendió cada nodo: %s"
                     % "; ".join("%s por %s" % (_nombre_legible(n),
                                                _lista(a, 3, codigo=True))
                                 for n, a in list(del_enunciado.items())[:6]))
    if cmp_["sin_denotacion"]:
        sin = cmp_["sin_denotacion"]
        items.append("%s, así que no %s confirmarse ni desmentirse: %s"
                     % (_plural(len(sin), "no tiene denotación en Lean",
                                "no tienen denotación en Lean"),
                        _plural(len(sin), "puede", "pueden"), _lista(sin)))
    if deco.get("portadores"):
        items.append("vive en: %s" % ", ".join(
            _PORTADOR.get(p, p) for p in deco["portadores"]))
    if deco.get("con_sorry"):
        items.append("la prueba quedó con un hueco (`sorry`): lo de arriba es "
                     "del enunciado y de lo que sí se llegó a escribir")
    return Paso("decodificado", titulo, detalle=". ".join(partes) + ".",
                items=items, respaldo=_respaldo_de_la_ida_y_vuelta(_cod))


def _respaldo_de_la_ida_y_vuelta(_cod) -> str:
    """La cifra de la ida y vuelta, tal como se midió con Lean.

    Decía «vale para los 172 nodos con denotación (368 constantes)», y de
    esas 368 vuelven 363: las otras cinco son los tipos de número, que a
    propósito no encienden nada. Ahora se lee del fichero de la medición
    (`data/lo_que_lean_uso_*.json`) y se dice entera."""
    iv = _ida_y_vuelta()
    try:
        nodos = int(iv.get("nodos_con_denotacion") or len(_cod.conceptos_denotados()))
        anclas = int(iv.get("anclas") or len(_cod.tabla()))
    except Exception:                                           # noqa: BLE001
        return ""
    vuelven = iv.get("vuelven_a_su_nodo")
    tipos = list(iv.get("son_tipos_de_numero") or [])
    if vuelven is None:
        return ("cada uno de los %d nodos con denotación en Lean tiene sus "
                "constantes (%d en total); los demás nodos del grafo no pueden "
                "encenderse desde Lean, y un tipo de número suelto (ℝ, ℕ) no "
                "enciende ninguno" % (nodos, anclas))
    nodos_vuelven = iv.get("nodos_que_vuelven_por_alguna_ancla")
    if nodos_vuelven is None or int(nodos_vuelven) == nodos:
        de_los_nodos = "los %d nodos con denotación vuelven a sí mismos" % nodos
    else:
        de_los_nodos = ("de los %d nodos con denotación vuelven a sí mismos %d"
                        % (nodos, int(nodos_vuelven)))
    frase = ("la ida y vuelta —de cada nodo a sus constantes de Lean y de ellas "
             "otra vez al nodo— se comprobó pasando por Lean: %s, y de sus %d "
             "constantes vuelven %d" % (de_los_nodos, anclas, int(vuelven)))
    if tipos and anclas - int(vuelven) == len(tipos):
        frase += ("; las %d que no vuelven son los tipos de número (%s), que a "
                  "propósito no encienden ningún nodo"
                  % (len(tipos), ", ".join(_PORTADOR.get(t, t) for t in tipos)))
    return frase + ". Los demás nodos del grafo no pueden encenderse desde Lean"


#: los ocho veredictos, dichos para quien pregunta y no para quien programa
#:
#: LO QUE SE COMPRUEBA Y LO QUE NO (15-11-2026). «Verificado» decía que el
#: enunciado «no era la negación de lo que preguntaste» y que por eso «la
#: respuesta no es una opinión». Lo primero solo se sabe si el formalizador
#: marca su enunciado como refutación (`-- REFUTATION:`), y lo segundo no lo
#: comprueba nadie: que el teorema de Lean sea la pregunta del alumno lo
#: decide el modelo al formalizar. Desde el 27-12-2026 un segundo modelo lo
#: compara y avisa (paso «fidelidad»), pero tampoco lo garantiza. Se dice lo que
#: Lean garantiza y lo que deja en manos del modelo.
VEREDICTO = {
    "verificado": ("Lean compiló la formalización contra Mathlib y la aceptó: "
                   "el teorema del código está demostrado, sin `sorry` y sin "
                   "axiomas propios. Además su conclusión no es `True` y el "
                   "formalizador no lo marcó como la negación de lo que "
                   "preguntaste. Lo que Lean no puede comprobar es que ese "
                   "teorema diga exactamente lo que preguntaste: eso lo "
                   "decidió el modelo al formalizar, y por eso el enunciado "
                   "está a la vista para que lo leas."),
    "parcial": ("la estructura de la prueba compila, pero quedó un `sorry` "
                "—un hueco— que la cascada de tácticas no pudo cerrar. Lo que "
                "se demostró es menos de lo que se enunció."),
    "refutado": ("el formalizador juzgó que lo que preguntaste es falso, "
                 "escribió su NEGACIÓN y Lean la verificó: la negación del "
                 "enunciado tal como quedó formalizado está demostrada. Que "
                 "ese enunciado sea tu pregunta lo decidió el modelo; léelo "
                 "en el código."),
    "sin_teorema": ("Lean aceptó el archivo, pero el archivo no contiene "
                    "ningún teorema. Compilar no es demostrar: un fichero que "
                    "sólo comprueba tipos también compila."),
    "vacuo": ("hay teorema y compila, pero su conclusión es exactamente "
              "`True`. No afirma nada, así que no vale como respuesta."),
    "no_verificado": ("Lean rechazó el código y los reintentos no lo "
                      "arreglaron. Lo que sigue abajo es una explicación, no "
                      "algo comprobado."),
    "timeout": ("Lean no terminó dentro del límite de tiempo. No es que el "
                "enunciado sea falso: es que no se llegó a saber."),
    "sin_entorno": ("no hay un Lean instalado con el que comprobar, así que "
                    "nada de esto pasó por el verificador. No es un fallo de "
                    "la matemática."),
}

#: En el modo documento del Verificador nadie pregunta: cada enunciado lo sacó
#: el modelo del documento (17-11-2026). Los veredictos dicen lo mismo, con
#: «el enunciado» donde dicen «lo que preguntaste».
_DEL_ENUNCIADO = (
    ("la negación de lo que preguntaste", "la negación del enunciado"),
    ("diga exactamente lo que preguntaste", "diga exactamente lo que dice el enunciado"),
    ("que lo que preguntaste es falso", "que el enunciado es falso"),
    ("Que ese enunciado sea tu pregunta", "Que ese enunciado sea el del documento"),
)


def veredicto_de_un_enunciado(veredicto: str) -> str:
    """El texto de `VEREDICTO` para un enunciado sacado de un documento."""
    t = VEREDICTO.get(veredicto, "")
    for a, b in _DEL_ENUNCIADO:
        t = t.replace(a, b)
    return t


def quien_traduce(traductor: str) -> str:
    """Quién tradujo la consulta, dicho para el alumno (el chat, el PDF y la página)."""
    return ("un traductor local, que no cuesta nada y se equivoca más"
            if traductor in ("", "local") else
            "%s, el modelo que elegiste, en una llamada corta que va en el coste"
            % traductor)


#: lo que se pide, dicho para el alumno, y lo que cambia en el camino
_PEDISTE = {
    "demostrar": "pediste una demostración",
    "enunciar": "pediste un enunciado: se formaliza y se comprueba igual, y la respuesta "
                "empieza por él",
    "definir": "pediste una definición: Lean comprueba que el concepto existe, y no se "
               "demuestra nada",
}


def explicar(*, consulta: str = "", area: str = "", lectura: str = "",
             contexto: Optional[dict] = None, plan: Any = None,
             revision: Any = None, rondas: int = 0,
             estado_lean: str = "", error_lean: str = "",
             veredicto: str = "",
             consulta_original: str = "", traducida: bool = False,
             traductor: str = "", peticion: Any = None,
             modulos: Optional[list] = None,
             reparacion: str = "", nombres_dudosos: Optional[list] = None,
             nombres_desmentidos: Optional[list] = None,
             codigo: str = "", nota_veredicto: str = "",
             lo_que_lean_uso: Optional[dict] = None,
             dibujo: str = "", grafos: Optional[dict] = None,
             actuaron: Optional[dict] = None,
             mathlib_entero: bool = False,
             intentos: Optional[list] = None,
             entregado: Optional[dict] = None) -> Explicacion:
    """Monta la explicación del proceso con lo que el pipeline ya tiene.

    Todos los argumentos son opcionales a propósito: este módulo se llama
    desde varios puntos del camino y ninguno tiene todo el rastro. Lo que
    falta no se inventa ni se omite — el paso dice que no consta.

    EL ORDEN ES EL DEL RECORRIDO, NO EL DE LA IMPORTANCIA
    -----------------------------------------------------
    Los pasos van como le pasaron a la consulta: entra, se traduce, se lee,
    se busca, se formaliza, se compila, se repara, se vuelve a compilar y
    sale. Ordenarlos por interés —primero lo que mejor mide— produciría un
    panel más lucido y le quitaría lo único que lo hace útil, que es poder
    seguir el hilo de la propia pregunta de principio a fin.
    """
    ctx = contexto or {}
    hechos = dict(actuaron or {})
    if intentos is not None:
        hechos["intentos"] = (0 if (entregado or {}).get("de_memoria") == "pregunta"
                              else len(intentos))
        hechos["dictamen"] = any(i.get("fiel") is not None for i in intentos)
    rasgos = getattr(revision, "rasgos", None) or {}
    #: ¿traía notación la pregunta? None si no se sabe (no hubo revisión)
    con_notacion = (None if revision is None else
                    bool(getattr(revision, "tramos", None)) or not rasgos.get("sin_notacion", 1))
    e = Explicacion()
    # Lo que no cabe en los pasos y el informe en PDF necesita entero.
    e.grafos = grafos or {}
    # UNA ORDEN SOBRE UN ARCHIVO (28-12-2026): lo que escribió la persona es su frase; lo
    # que se tomó del archivo se cuenta aparte, y qué no se miró de él también
    from nucleo.peticion import del_archivo, lo_que_pregunta
    suyo = del_archivo(consulta_original or consulta)
    if suyo:
        consulta_original, consulta = suyo["pregunta"], lo_que_pregunta(consulta)
        nombra = suyo["que"] == "de él se nombra esto"
        e.pasos.append(Paso(
            "documento", "Qué se tomó de tu archivo",
            detalle="de «%s», %s%s. **La demostración que traiga el archivo no se miró**: se busca "
                    "una nueva y la comprueba Lean. Para revisar la tuya, la página "
                    "**Verificador**." % (
                        suyo["nombre"],
                        "el enunciado que nombraste, copiado tal cual" if nombra else
                        "todo, porque es corto" if suyo["que"] == "dice esto" else
                        "todos sus enunciados, porque tu frase no nombra ninguno"
                        if suyo["que"] == "estos son sus enunciados" else
                        "su principio: ni tu frase nombra un enunciado ni se reconoció ninguno en él",
                        ", y lo que va delante, por si usa sus definiciones o su notación"
                        if suyo["antes"] else ""),
            items=[" ".join(suyo["tomado"].split())[:300]]))
    e.entrada = {
        "original": (consulta_original or consulta or "").strip(),
        "leida": (consulta or "").strip(),
        "traducida": bool(traducida and consulta_original),
        "traductor": traductor,
        "lectura": lectura or "",
        "area": area or "",
    }

    # ── 0 · la frontera del idioma, a la entrada ────────────────────────
    #
    # ES EL PRIMER PASO Y EL MAS INVISIBLE. Si preguntaste en castellano, la
    # busqueda NO lee tu frase: lee una traduccion. Un panel que empieza en
    # «que entendi» se salta un punto donde se pudo perder algo.
    #
    # QUIEN TRADUJO Y PARA QUE (19-12-2026): la hace el modelo que eligio el
    # alumno, o el local si no hay clave o falla, y solo sirve para buscar. Lo
    # que se formaliza son sus palabras (`core._math_via_lean`).
    if traducida and consulta_original:
        from nucleo.cifras import busqueda_segun_quien_traduce
        local = traductor in ("", "local")
        e.pasos.append(Paso(
            "idioma", "Lo primero: tu pregunta se tradujo al inglés, para buscar",
            detalle=("los 183 433 hechos de Mathlib, sus mapas y los ejemplos están en "
                     "inglés, así que para buscar en ellos la consulta se traduce **una "
                     "sola vez, al entrar**. La tradujo %s. **Lo que se formaliza no es la "
                     "traducción: es lo que tú escribiste**, con ella al lado.%s"
                     % (quien_traduce(traductor),
                        " La notación matemática se extrae antes y se vuelve a poner "
                        "después, porque un traductor general convierte `\\sin x` en "
                        "`\\without x`." if local else "")),
            items=(["escribiste: %s" % consulta_original.strip()[:160],
                    "para buscar se leyó: %s" % (consulta or "").strip()[:160]]
                   + (["tu pregunta no traía notación, así que no hubo nada que "
                       "proteger"] if local and con_notacion is False else [])),
            # LA CIFRA DE LA PROTECCIÓN, SOLO SI HUBO QUÉ PROTEGER. Salía en
            # una pregunta sin una sola fórmula, dos veces en el mismo
            # informe, respaldando un paso que no había ocurrido (15-11-2026).
            respaldo=(("sobre 200 enunciados con notación se protegieron 15 014 "
                       "caracteres y se expusieron 653, con hueco en 21 de los "
                       "200: la protección no es perfecta y por eso se dice"
                       if con_notacion is not False else "") if local else
                      busqueda_segun_quien_traduce()),
        ))
    elif consulta_original:
        from nucleo.graph.traductor import es_espanol
        if es_espanol(consulta_original):
            # sin clave y sin el traductor local no hay con qué: decía «entró ya en inglés»
            # (19-12-2026, la revisión adversarial)
            from nucleo.cifras import busqueda_segun_quien_traduce
            e.pasos.append(Paso(
                "idioma", "Tu pregunta no se pudo traducir para buscar",
                detalle=("Mathlib y sus mapas están en inglés, y en esta instalación no hubo "
                         "con qué traducir tu pregunta: ni un modelo con clave ni el "
                         "traductor local. **Se buscó con tus palabras en español, y así se "
                         "encuentra mucho menos.** Lo que se formaliza es, como siempre, lo "
                         "que tú escribiste."),
                respaldo=busqueda_segun_quien_traduce()))
        else:
            e.pasos.append(Paso(
                "idioma", "Tu pregunta no se tradujo",
                detalle=("entró ya en inglés, que es el idioma en el que trabajan "
                         "el grafo, Mathlib y Lean, así que pasó directa."),
            ))

    # ── 1 · qué entendí de tu consulta ──────────────────────────────────
    partes = []
    clase = getattr(peticion, "clase", "")
    if clase in _PEDISTE:
        por = getattr(peticion, "por", "")
        partes.append("%s%s" % (_PEDISTE[clase],
                                " (lo dice tu «%s»)" % por if por else
                                " (nada en tu texto pide otra cosa)"))
    if area:
        partes.append("la coloqué en **%s**" % AREA_ES.get(area, area))
    if lectura:
        _tomada, _otras = partes_de_la_lectura(lectura)
        partes.append("y de las lecturas posibles el formalizador declaró "
                      "«%s»%s" % (_tomada, " (también cabía: %s)" % _otras
                                  if _otras else ""))
    if rasgos.get("relacion"):
        partes.append("la relación principal del enunciado es `%s`"
                      % rasgos["relacion"])
    # LAS CIFRAS DE LOS RESPALDOS SE LEEN DE SU MEDICIÓN (15-11-2026): el
    # del vocabulario decía «23,9 %» escrito a mano y el fichero dice 21,5.
    from nucleo.cifras import medida, porcentaje
    a_real, a_nulo = medida("clasificacion_por_palabras_clave") if area else (None, None)
    e.pasos.append(Paso(
        "entendi", "Qué entendí de tu consulta",
        detalle=("; ".join(partes) + "." if partes
                 else "no consta el área ni la lectura: la consulta entró "
                      "por un camino que no las calcula."),
        respaldo=("el área se acierta el %s de las veces con exactitud "
                  "equilibrada, frente al %s de responder siempre la clase "
                  "mayoritaria" % (porcentaje(a_real), porcentaje(a_nulo))
                  if area and a_real is not None else ""),
    ))

    # ── 1b · si la notación estaba mal escrita, se avisa ────────────────
    #
    # Sólo el delimitador descasado, y el motivo es de medida: avisar de los
    # cinco motivos daría 3,6 % de falsos positivos sobre enunciados
    # correctos, o sea uno de cada veintiocho alumnos aprendiendo a ignorar
    # los avisos. Un guardián que salta con el codigo bueno se desactiva solo.
    avisos = [a for a in (getattr(revision, "avisos", None) or []) if a]
    if avisos:
        e.pasos.append(Paso(
            "notacion", "Algo de la notación no cuadra",
            detalle=("un delimitador sin cerrar hace que se formalice OTRA "
                     "fórmula, y Lean verifica esa otra tan contento: el sello "
                     "saldría puesto sobre un enunciado que no preguntaste."),
            items=[str(a)[:160] for a in avisos[:4]],
            respaldo=("este aviso tiene 0,6 % de falsos positivos sobre 23 243 "
                      "enunciados correctos y caza el 99 % de las roturas "
                      "reales; los otros cuatro motivos no se avisan porque "
                      "fallan el 2,3 % y sólo cazan la mitad"),
        ))

    # ── 2 · qué activaron las palabras de la consulta en el grafo ───────
    #
    # ESTO ES ANTES DE LEAN, y el título lo dice. Son los conceptos que el
    # emparejador sacó de las palabras; lo que Lean usó de verdad va en el
    # paso «decodificado», más abajo, y los dos se comparan allí.
    skills = list(ctx.get("relevant_skills") or [])
    proc = ctx.get("procedencia") or ""
    # NODOS, NO «CONCEPTOS»: una táctica activada no es un concepto. El
    # informe decía «5 conceptos» y el quinto era la táctica `ring`.
    clases = {n.get("id"): n for n in
              ((e.grafos.get("busqueda") or {}).get("nodos") or [])}
    de_clase = [clases[s] for s in skills if s in clases]
    if skills and len(de_clase) == len(skills) and any(
            (n.get("clase") or "CONCEPTO") != "CONCEPTO" for n in de_clase):
        cuantos = "%d %s (%s)" % (len(skills), _plural(len(skills), "nodo", "nodos"),
                                  _por_clases(de_clase))
    else:
        cuantos = "%d %s" % (len(skills), _plural(len(skills), "concepto", "conceptos"))
    e.pasos.append(Paso(
        "grafo", "Qué activaron tus palabras en el grafo de conceptos",
        detalle=("%s, %s. Es lo que se le pasó al modelo antes de que "
                 "Lean dijera nada."
                 % (cuantos,
                    PROCEDENCIA.get(proc, "por coincidencia de "
                                    "palabras sobre los nodos del grafo"))
                 if skills else
                 "ningún concepto se activó: el emparejador no encontró "
                 "coincidencia, y el modelo trabajó sin vocabulario del grafo."),
        items=[_nombre_legible(s) for s in skills[:8]],
    ))

    # ── 3 · qué vocabulario se le ofreció al modelo ─────────────────────
    #
    # ES LA CAPACIDAD QUE MEJOR MIDE DE TODO EL SISTEMA, y por eso lleva su
    # respaldo pegado: sin el nulo, su precisión no significa nada.
    ofrecidos = ctx.get("mathlib_verificado") or {}
    planos = []
    for _sid, v in ofrecidos.items():
        planos.extend(v if isinstance(v, (list, tuple)) else [v])
    v_real, v_nulo = medida("nombres_de_mathlib_en_el_prompt") if planos else (None, None)
    e.pasos.append(Paso(
        "vocabulario", "Qué nombres de Mathlib se le pasaron al modelo",
        detalle=("comprobados uno a uno con `#check` antes de ofrecerlos."
                 if planos else
                 "ninguno: el prompt salió sin vocabulario del grafo."),
        items=[str(x) for x in planos[:8]],
        respaldo=("de los nombres que el grafo ofrece contra ProofNet, la "
                  "formalización de referencia usa de verdad el %s, frente al "
                  "%s de ofrecer los identificadores más frecuentes sin mirar "
                  "la consulta" % (porcentaje(v_real), porcentaje(v_nulo))
                  if planos and v_real is not None else ""),
    ))

    # ── 3b · qué módulos de Mathlib vio Lean ────────────────────────────
    #
    # LO QUE VA AQUI ES EL MODULO DE CADA NOMBRE OFRECIDO, que es
    # imprescindible: sin el, 282 de 284 consultas reciben un nombre que Lean
    # no puede resolver. Proponer ADEMAS modulos vecinos del grafo se midio
    # —18 de 20, los mismos que un conjunto fijo de tres— y se quito.
    mods = [m for m in (modulos or []) if m]
    frase_rep, reparados = _reparacion_en_palabras(hechos.get("reparacion"))
    por_origen = _imports_por_origen(codigo, mods, reparados)
    if mods or por_origen:
        # TODO LO QUE VIO LEAN, Y DE DÓNDE SALIÓ CADA COSA (15-11-2026). El
        # paso enseñaba los módulos del grafo y nada más: en la consulta del
        # teorema espectral, 5 de los 20 `import` del fichero. Los demás los
        # ponen la cabecera fija, la reparación y las palabras del código.
        total = sum(len(v) for _, v in por_origen)
        if mathlib_entero:
            detalle = ("la cabecera recortada no bastó: con ella Lean daba un "
                       "error que no nombra nada que importar, y se compiló con "
                       "`import Mathlib` entero, que cuesta unos 24 segundos por "
                       "prueba en vez de unos 11.")
        else:
            detalle = ("`import Mathlib` entero cuesta unos 24 segundos por "
                       "prueba; importando sólo lo que hace falta baja a unos "
                       "11. Por eso Lean no ve Mathlib entera%s."
                       % (": ve %d %s, con lo que cada uno importa a su vez, y "
                          "esto es de dónde salió cada uno"
                          % (total, _plural(total, "módulo", "módulos"))
                          if por_origen else ""))
        items = []
        for origen, lista in por_origen:
            if origen == "modelo" and [m for m, _ in lista] == ["Mathlib"]:
                continue
            nombres = ", ".join("`%s`%s" % (m, " (por %s)" % pq if pq else "")
                                for m, pq in lista)
            items.append("**%s** (%d): %s" % (_ORIGEN_DEL_IMPORT[origen], len(lista), nombres))
        if not por_origen:
            items = ["`%s`" % m for m in mods]
        e.pasos.append(Paso(
            "modulos", "Qué trozos de Mathlib se le dieron a Lean",
            detalle=detalle,
            items=items,
            respaldo=("los del grafo son los módulos de los nombres que el grafo "
                      "ofreció, y van siempre: sin ellos, 282 de las 284 consultas "
                      "que reciben un nombre reciben alguno que Lean no puede "
                      "resolver. Proponer además módulos vecinos del grafo se "
                      "midió —18 de 20, los mismos que un conjunto fijo de "
                      "tres— y se quitó" if mods else ""),
        ))

    # ── 3c · qué se arregló antes de compilar ───────────────────────────
    dudosos = [n for n in (nombres_dudosos or []) if n]
    if reparacion or dudosos or frase_rep:
        det = []
        if frase_rep:
            det.append(frase_rep)
        elif reparacion:
            # un rastro de antes del 15-11-2026: solo trae los estados
            import re as _re
            m = _re.fullmatch(r"\s*(\w+)\s*->\s*(\w+)\s*", reparacion)
            det.append("Lean %s; se corrigió el encabezado y, al volver a "
                       "compilar, %s" % (_ESTADO_ES.get(m.group(1), m.group(1)),
                                         _ESTADO_ES.get(m.group(2), m.group(2)))
                       if m else
                       "se corrigió el encabezado y se volvió a compilar: %s"
                       % reparacion)
        if dudosos:
            det.append("estos identificadores no aparecen en el índice de "
                       "217 419 nombres reales de Mathlib, así que o no "
                       "existen o están mal cualificados")
        e.pasos.append(Paso(
            "reparacion", "Qué se arregló antes de darlo por malo",
            detalle="; ".join(det) + ".",
            items=[str(n) for n in dudosos[:6]],
            respaldo=("el reparador es deliberadamente conservador: sobre las "
                      "241 pruebas de miniF2F que ya compilaban no modifica "
                      "ninguna. Sólo actúa donde hay algo roto"),
        ))

    # ── 4 · qué decidió el sistema, y qué dejó fuera ────────────────────
    #
    # ENCENDIDA NO ES LO MISMO QUE «ACTUÓ» (15-11-2026). El paso se llamaba
    # «Qué capacidades corrieron» y listaba todo lo encendido: en una prueba
    # sin un solo `sorry` decía que corrieron la cascada, el orden de sus
    # tácticas y sus premisas, que ni empezaron. Y la regla que lo encabezaba
    # —«cada una corre sólo si su evidencia gana a su modelo nulo»— no es la
    # del decisor: lo que no tiene medida también corre si es gratis, y
    # verificar con Lean corre siempre. Ahora se dice la regla entera, el
    # motivo de cada una y cuáles hicieron algo en esta consulta.
    if plan is not None:
        activas = getattr(plan, "activas", []) or []
        apagadas = getattr(plan, "apagadas", []) or []
        motivos = getattr(plan, "motivos", {}) or {}
        actuaron_, sin_trabajo, sin_dato = [], [], []
        for c in activas:
            nombre = getattr(c, "nombre", "?")
            estado, porque = _si_actuo(nombre, hechos=hechos, contexto=ctx,
                                       con_notacion=con_notacion, area=area,
                                       estado_lean=estado_lean,
                                       lo_que_lean_uso=lo_que_lean_uso)
            motivo = (_motivo_medido(c, (getattr(plan, "veredictos", {}) or {}).get(nombre))
                      or _motivo_legible(motivos.get(nombre, "")))
            linea = "%s — %s" % (nombre, getattr(c, "que_hace", ""))
            if estado == "actuo":
                actuaron_.append(linea + (". *Por qué corre:* %s" % motivo if motivo else ""))
            elif estado == "sin_trabajo":
                sin_trabajo.append("`%s` (%s)" % (nombre, porque))
            else:
                sin_dato.append("`%s`" % nombre)
        detalle = ("corre lo que aplica a tu consulta y mide mejor que no "
                   "hacerlo; lo que nunca se ha medido solo corre si es gratis, "
                   "y verificar con Lean corre siempre, porque es el propósito "
                   "del sistema. Lo que se midió peor que no hacer nada ya no "
                   "está en el código: se quitó, y queda su cifra.")
        if sin_trabajo:
            detalle += (" Encendidas, pero tu consulta no les dio trabajo: %s."
                        % "; ".join(sin_trabajo))
        if sin_dato:
            # una capacidad nueva cuyo rastro aún no dice si hizo algo: se
            # nombra, sin acreditarle nada
            detalle += (" Encendidas, sin registro de si hicieron algo: %s."
                        % ", ".join(sin_dato))
        e.pasos.append(Paso(
            "decisor", "Qué capacidades actuaron",
            detalle=detalle,
            items=actuaron_,
        ))
        # LAS APAGADAS SE ENSEÑAN. Es la parte que más dice de este sistema:
        # que una capacidad exista y NO se use porque se midió y perdió.
        e.apagadas = [
            {"nombre": getattr(c, "nombre", "?"),
             "que_hace": getattr(c, "que_hace", ""),
             "por_que": motivos.get(getattr(c, "nombre", ""), "")}
            for c in apagadas
        ]
        # LO QUE COSTÓ NO SALE DEL PLAN. `plan.coste` suma lo que el catálogo
        # dice que cuesta cada capacidad encendida, y el informe lo daba como
        # gasto: «3 compilados de Lean, 8 pasos locales» en una consulta de
        # dos llamadas al modelo y dos compilados. Lo medido lo pone el núcleo
        # al terminar (`Nucleo._apuntar_el_gasto`, `nucleo/llm/contador.py`).

    # ── 5 · qué dijo Lean, y cuál de los ocho veredictos salió ──────────
    #
    # EL VEREDICTO SE NOMBRA Y SE EXPLICA, los dos. «no_verificado» a secas
    # no le dice nada a nadie, y es justo el caso en el que el alumno mas
    # necesita saber que lo que va a leer debajo no esta comprobado.
    if estado_lean or veredicto:
        det = VEREDICTO.get(veredicto, "")
        if det:
            det = "el veredicto es **%s**: %s" % (veredicto, det)
        elif error_lean:
            det = "Lean 4 la rechazó: %s" % error_lean[:220]
        else:
            det = "Lean devolvió `%s`." % (estado_lean or "sin estado")
        from nucleo.lean.client import RECHAZOS_DEL_VERIFICADOR, SIN_LLEGAR_A_LEAN
        if error_lean.startswith(RECHAZOS_DEL_VERIFICADOR):
            # decía «Lean rechazó el código» de lo que Lean no leyó, o de lo que aceptó (29-12-2026)
            det = ("el veredicto es **%s**: %s. Lo que sigue abajo es una explicación, no algo "
                   "comprobado. El motivo: «%s»."
                   % (veredicto or "no_verificado",
                      "el sistema no llegó a mandar el código a Lean"
                      if error_lean.startswith(SIN_LLEGAR_A_LEAN) else
                      "Lean compiló el código, pero no pasó las comprobaciones que el sistema hace "
                      "después", error_lean.rstrip(".")))
        elif error_lean and veredicto not in ("verificado", "refutado"):
            det += " Lo que dijo exactamente: «%s»." % error_lean[:200]
        if rondas:
            det += (" Antes de darlo por bueno o por malo, el sistema cerró "
                    "el lazo %d %s: le devolvió a quien escribió el "
                    "código el error de Lean, y sólo aceptó el reintento si "
                    "**mejoraba** el resultado anterior."
                    % (rondas, _plural(rondas, "vez", "veces")))
        e.pasos.append(Paso(
            "lean", "Qué dijo el verificador",
            detalle=det,
            # EL TEOREMA, NO LOS IMPORTS. Cortando por las seis primeras
            # lineas el alumno veia seis `import Mathlib.…` y ni una linea de
            # matematicas: justo lo unico que no le dice nada de su pregunta.
            items=(_lineas_que_importan(codigo)
                   if veredicto == "verificado" else []),
            respaldo=("hay ocho veredictos y no dos porque compilar no es "
                      "demostrar: tres de ellos —`vacuo`, `sin_teorema` y "
                      "`refutado`— nombran casos en que Lean acepta el archivo "
                      "y aun así no se demostró lo que preguntaste. Y a Lean no se le "
                      "manda un código que ejecutaría algo en este ordenador"),
        ))

    # ── 5a · cuántos intentos, y si el teorema es lo preguntado ─────────
    e.pasos += _pasos_de_los_intentos(intentos or [], entregado or {})

    # ── 5b · qué usó Lean de verdad, decodificado al grafo ──────────────
    #
    # EL PASO 2 ES LO QUE SE CREYÓ; ESTE ES LO QUE PASÓ. Los conceptos de
    # arriba salen de las palabras de la consulta. Estos salen de Lean: las
    # constantes del enunciado que aceptó y de la prueba ya elaborada,
    # llevadas a los nodos que denotan. Y se dice la diferencia entre los
    # dos, que es justo lo que el panel no podía decir.
    if lo_que_lean_uso is not None:
        e.pasos.append(_paso_decodificado(lo_que_lean_uso, skills))
        e.dibujo = dibujo or ""

    # ── 6 · la frontera del idioma, a la salida ─────────────────────────
    #
    # Cierra el recorrido por donde lo abrio. Y hay una razon para decirlo
    # en vez de darlo por hecho: el enunciado que el modelo tiene delante ya
    # esta en ingles, asi que «responde en el idioma del usuario» le haria
    # contestar en ingles. Que salga en castellano es una decision, no una
    # consecuencia.
    desmentidos = [n for n in (nombres_desmentidos or []) if n]
    if traducida or desmentidos:
        det = []
        if traducida:
            # NO SE TRADUCE DE VUELTA: el modelo escribe la explicación en
            # castellano desde el principio, con el código que Lean aceptó y
            # la pregunta tal como la escribió el alumno delante.
            det.append("la explicación la escribe el modelo directamente en tu "
                       "idioma, a partir del código que Lean aceptó, y la "
                       "pregunta que tiene delante es la tuya, no la traducción")
        if desmentidos:
            det.append("además se desmintió al traductor en %d nombre(s): "
                       "dijo que no existían y el índice dice que sí"
                       % len(desmentidos))
        e.pasos.append(Paso(
            "salida", "Cómo sale la respuesta",
            detalle="; ".join(det) + ".",
            items=[str(n) for n in desmentidos[:5]],
        ))

    return e


#: cuántas apagadas y cuánto motivo caben en el panel del alumno
TOPE_APAGADAS = 4
TOPE_MOTIVO = 180


def _recorta(texto: str, tope: int) -> str:
    """Corta por la primera frase que quepa, no a mitad de palabra."""
    t = " ".join((texto or "").split())
    if len(t) <= tope:
        return t
    corte = t[:tope]
    punto = max(corte.rfind(". "), corte.rfind("; "))
    return (corte[:punto + 1] if punto > tope // 2
            else corte.rsplit(" ", 1)[0] + "…")


def en_markdown(exp: Explicacion, breve: bool = True) -> str:
    """El panel, listo para pintar en el chat.

    `breve` es el valor por defecto Y ESO IMPORTA. El rastro entero son las
    capacidades apagadas con motivos de párrafo —ahí está escrito por qué el
    lazo por pasos no corre, o por qué una guarda no aplicaba—, y eso es
    material para quien audita el sistema, no para quien acaba de preguntar
    por la irracionalidad de raíz de 2. Enterrar la explicación en un muro es
    otra forma de no explicar.

    El dict completo viaja igual en los metadatos: la página de análisis lo
    pinta entero, y aquí se enseña lo que cabe leer.
    """
    if not exp.pasos:
        return ""
    out = []
    for p in exp.pasos:
        if not p:
            continue
        out.append("**%s** — %s" % (p.titulo, p.detalle))
        if p.items:
            tope = 5 if breve else len(p.items)
            out.append("".join("\n  - %s" % i for i in p.items[:tope]))
            if len(p.items) > tope:
                out.append("\n  - …y %d más" % (len(p.items) - tope))
        if p.respaldo:
            out.append("\n  <sub>%s</sub>" % p.respaldo)
        out.append("\n\n")

    if exp.apagadas:
        # LAS APAGADAS PRIMERO LAS MEDIDAS. Una capacidad que existe y no se
        # usa PORQUE SE MIDIO Y PERDIO dice mas del sistema que una cuya
        # guarda simplemente no aplicaba a esta consulta.
        def _peso(a):
            return 0 if "nulo" in (a.get("por_que") or "").lower() else 1
        orden = sorted(exp.apagadas, key=_peso)
        tope = TOPE_APAGADAS if breve else len(orden)
        out.append("**Qué NO se usó, y por qué**\n")
        for a in orden[:tope]:
            motivo = (_recorta(a["por_que"], TOPE_MOTIVO) if breve
                      else a["por_que"])
            out.append("  - `%s` — %s\n" % (a["nombre"], motivo))
        if len(orden) > tope:
            faltan = len(orden) - tope
            out.append("  - …y %d %s\n"
                       % (faltan, "capacidad más apagada" if faltan == 1
                          else "capacidades más apagadas"))
        out.append("\n")

    if exp.coste:
        out.append("**Lo que costó**: " + coste_en_palabras(exp.coste) + "\n")
    return "".join(out)


#: singular y plural de cada clase de coste, porque «6 local» no es castellano
#: y «local» a secas no le dice al alumno lo que importa: que fue gratis.
COSTE = {
    "llamada al modelo": ("1 llamada al modelo", "%d llamadas al modelo"),
    "compilado de Lean": ("1 compilado de Lean", "%d compilados de Lean"),
    "local": ("1 paso local, que no cuesta nada",
              "%d pasos locales, que no cuestan nada"),
}


def _dolares(x: float) -> str:
    """0.002463 -> «0,0025»: con coma, y sin redondear a cero lo que no es cero."""
    x = float(x or 0.0)
    if x <= 0:
        return "0"
    if x < 0.0001:
        return "menos de 0,0001"
    return (("%.4f" % x) if x < 0.1 else ("%.2f" % x)).replace(".", ",")


def _gasto_medido(g: dict) -> str:
    """Lo medido de un tramo: llamadas con sus tokens y su precio, y compilados.

    «2 llamadas al modelo claude-haiku-5-5, con 9 812 tokens de entrada y
    3 140 de salida, que costaron 0,0026 dólares, y 2 compilados de Lean, que
    tardaron 61 s»."""
    partes = []
    n = int(g.get("llamadas") or 0)
    if n:
        modelos = _enumera(sorted(g.get("modelos") or {}))
        t = "%d %s al modelo%s" % (n, _plural(n, "llamada", "llamadas"),
                                   " %s" % modelos if modelos else "")
        t += (", con %s tokens de entrada y %s de salida"
              % (_miles(g.get("entrada") or 0), _miles(g.get("salida") or 0)))
        if g.get("dolares"):
            t += ", que %s %s dólares" % (_plural(n, "costó", "costaron"),
                                         _dolares(g["dolares"]))
        partes.append(t)
    c = int(g.get("compilados") or 0)
    if c:
        s = float(g.get("segundos_lean") or 0.0)
        partes.append("%d %s de Lean%s" % (c, _plural(c, "compilado", "compilados"),
                                           ", que %s %.0f s" % (_plural(c, "tardó", "tardaron"), s)
                                           if s >= 1 else ""))
    return ", y ".join(partes)


def coste_en_palabras(coste: dict) -> str:
    """Lo que costó la consulta, en una frase.

    Con el gasto MEDIDO (`"medido": True`, de `nucleo/llm/contador.py::Gasto`):
    «2 llamadas al modelo (claude-haiku-5-5), con 9 812 tokens de entrada y
    3 140 de salida: 0,0025 dólares y 2 compilados de Lean (61 s en total)».

    Un rastro de antes del 15-11-2026 trae la suma del catálogo
    («1 compilado de Lean, 6 pasos locales, que no cuestan nada»), y se sigue
    diciendo así para que una respuesta guardada no pierda su panel.
    """
    coste = coste or {}
    if coste.get("medido"):
        texto = _gasto_medido(coste)
        if not texto:
            texto = "nada que se pague: ni llamadas al modelo ni compilados de Lean"
        elif not int(coste.get("llamadas") or 0):
            texto += ", y ninguna llamada al modelo"
        despues = coste.get("despues") or {}
        if despues.get("llamadas") or despues.get("compilados"):
            texto += (". Después de responder, el sistema aprovechó para intentar "
                      "llenar un hueco del grafo de conceptos, y eso gastó además %s"
                      % _gasto_medido(despues))
        return texto
    partes = []
    for clave, n in coste.items():
        if not n or not isinstance(n, (int, float)):
            continue
        uno, varios = COSTE.get(clave, ("1 %s" % clave, "%%d %s" % clave))
        partes.append(uno if n == 1 else varios % n)
    return ", ".join(partes)


def _sin_marcas(s: str) -> str:
    """El markdown de una frase, fuera: los PDF sin LaTeX lo pintarían tal cual."""
    return " ".join(str(s or "").replace("**", "").replace("`", "").split())


def en_texto_plano(explic: Optional[dict], ancho: int = 96) -> list:
    """La explicación —de una consulta o de una revisión— en líneas de texto, para los
    PDF que salen sin LaTeX (06-12-2026): sin LaTeX también hay explicabilidad, y dice lo
    mismo que la sección del PDF compuesto, porque sale del mismo rastro."""
    import textwrap
    ex = explic or {}
    out = []
    pasos = [p for p in ex.get("pasos") or [] if p.get("detalle") or p.get("items")]
    for i, p in enumerate(pasos, 1):
        out += textwrap.wrap("%d · %s" % (i, _sin_marcas(p.get("titulo"))), ancho)
        out += textwrap.wrap(_sin_marcas(p.get("detalle")), ancho, initial_indent="   ",
                             subsequent_indent="   ")
        for x in p.get("items") or []:
            out += textwrap.wrap(_sin_marcas(x), ancho, initial_indent="   · ",
                                 subsequent_indent="     ")
        if p.get("respaldo"):
            out += textwrap.wrap("En qué se apoya: %s" % _sin_marcas(p["respaldo"]), ancho,
                                 initial_indent="   ", subsequent_indent="   ")
        out.append("")
    if ex.get("apagadas"):
        out.append("Qué no se hizo, y por qué")
        for a in ex["apagadas"]:
            out += textwrap.wrap("%s — %s. Por qué no: %s." % (
                _sin_marcas(a.get("nombre")), _sin_marcas(a.get("que_hace")).rstrip("."),
                _sin_marcas(a.get("por_que")).rstrip(".")), ancho,
                initial_indent="   · ", subsequent_indent="     ")
        out.append("")
    if ex.get("coste"):
        out += textwrap.wrap("Lo que costó: %s." % coste_en_palabras(ex["coste"]), ancho)
    return out
