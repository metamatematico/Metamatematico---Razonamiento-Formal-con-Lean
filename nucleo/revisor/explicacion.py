# -*- coding: utf-8 -*-
"""Lo que el sistema hizo con TU prueba, y por qué: la explicabilidad del revisor
(06-12-2026).

POR QUÉ EXISTE
--------------
Petición del usuario: «Para mí esa parte es primordial que exista, porque la
herramienta es para los alumnos, y necesitan tener explicabilidad de qué es lo que
se hace. Me gustaría que esa explicabilidad tuviera su sección especial, cuando se
arroje el PDF». El informe de una consulta la tenía (`nucleo/explicabilidad.py`);
el de una revisión de pruebas, no: decía QUÉ contestó Lean de cada paso, pero no
QUIÉN hizo cada cosa —el modelo, Python o Lean—, en qué orden, ni qué no se hizo
y por qué.

QUE ESTE MÓDULO NO HACE
-----------------------
No calcula nada nuevo y no juzga la prueba: lee el rastro que la revisión ya
guarda (`RevisionTexto.a_dict()`, `RevisionLean.a_dict()`) y lo cuenta. Devuelve
la misma forma que el rastro de una consulta (`Explicacion.a_dict()`: pasos,
apagadas, coste), para que la página y el PDF lo pinten igual.

LA REGLA ES LA DE `nucleo/explicabilidad.py`: cada afirmación con aquello en que
se apoya, y lo que no se hizo también se cuenta, con su motivo. Lo que el rastro
no guarda no se afirma.
"""
from __future__ import annotations

from collections import Counter
from typing import Optional

TITULO = "Explicabilidad: qué hizo el sistema con tu prueba, y por qué"

INTRO = ("Esta sección no juzga tu prueba: eso lo hace Lean, y está arriba. Aquí se "
         "explica el proceso: quién hizo cada cosa —un modelo de lenguaje, el programa o "
         "Lean—, en qué orden y con qué reglas, qué no se hizo y por qué, y lo que costó. "
         "Cada afirmación va con aquello en que se apoya.")

#: (qué, quién, cómo, si gasta modelo) — el camino de una prueba escrita en texto,
#: LaTeX o PDF (`revisor/texto.py`). Las llamadas, las de `lectura.pedir_json`
ETAPAS_TEXTO = (
    ("Encontrar cada enunciado y su prueba", "el programa",
     "por los entornos de LaTeX o los encabezados del PDF («Lemma 2.1.», «Proof.»)",
     "no"),
    ("Leer los pasos de tu prueba", "el modelo",
     "separa hipótesis, conclusión y pasos, cada uno con lo que afirma y su razón; se le "
     "pide no añadir hipótesis ni arreglar nada",
     "1 llamada (2 si la primera respuesta no sirve)"),
    ("Corregir esa lectura", "tú", "en la página, antes de mandarla a Lean", "no"),
    # 28-12-2026 (`revisor/hoja.py`)
    ("Escribir en Lean las definiciones de tu documento", "el modelo, y Lean las comprueba",
     "solo si lo pides en la página, y una vez para todas sus pruebas: cada una al lado de la "
     "frase de la que sale. Lean dice si están bien escritas, no si dicen lo mismo que tu texto: "
     "eso lo miras tú, las puedes corregir, y no se usan hasta que digas que las has comparado",
     "1 llamada por documento (y hasta 2 para arreglar las que Lean no acepta)"),
    ("Escribir cada paso en Lean", "el modelo",
     "la proposición de cada paso y los resultados que citas. Sin las definiciones de tu "
     "documento, también los hechos que tu texto usa o da por sabidos (F1, F2…)",
     "1 llamada (2 si la primera respuesta no sirve)"),
    ("Montar cada declaración", "el programa",
     "el paso con lo que tiene delante: las hipótesis, lo citado y los pasos que usa. Si lo "
     "que escribió el modelo ejecutara algo en tu ordenador, leyera un fichero o saliera a la "
     "red (`#eval`, `run_tac`…), no llega a Lean", "no"),
    ("Decidir cada paso", "Lean (una sesión abierta)",
     "prueba tácticas en un orden fijo y busca contraejemplos (con nociones abstractas, "
     "un contramodelo)", "no"),
    # 11-12-2026: decía «1 llamada más (y otra si no sirvió)», y pueden ser 4: dos
    # vueltas de `enlace.pedir_enlaces`, cada una por `lectura.pedir_json`, que
    # reintenta si la respuesta no se lee
    ("Unir pasos sobre nociones que Mathlib no tiene", "el modelo",
     "escribe el hecho que tu texto usa ahí; Lean vuelve a decidir con él. Solo si hace "
     "falta", "1 llamada más para todos esos pasos a la vez, y otra con lo que no "
     "sirvió (cada una, 2 si la respuesta no se puede leer)"),
    # 28-12-2026 (`revisor/probar.py`)
    ("Demostrar lo que las tácticas no deciden", "el modelo, y Lean lo acepta o no",
     "solo si pediste las definiciones de tu documento y dijiste que las habías comparado: el "
     "modelo escribe la prueba del paso; lo que el paso dice lo monta el programa, y el modelo no "
     "lo puede cambiar. Ahí, las razones que das dentro de un paso no se miran aparte",
     "1 llamada para todos esos pasos a la vez, y hasta 2 con lo que Lean no aceptó"),
    ("Confirmarlo todo", "Lean (un fichero)",
     "compila desde cero todo lo encontrado y audita los axiomas de cada declaración",
     "no"),
    ("Decir de qué sale cada paso", "Lean y reglas fijas",
     "Lean recorre la prueba de cada paso y dice qué hipótesis usa; el programa mira quién "
     "puso cada una: tú, el documento, un resultado que citas, otro paso o el sistema", "no"),
    ("Dar los dos veredictos", "reglas fijas", "la prueba y el enunciado, por separado",
     "no"),
    ("Llevar lo que usó Lean al grafo de conceptos", "reglas fijas",
     "dos reglas exactas, solo con lo confirmado", "no"),
)

#: el camino de una prueba que ya viene en Lean (`revisor/lean_ajeno.py`): sin modelo
ETAPAS_LEAN = (
    ("Mirar si el código cambia el significado", "el programa",
     "rechaza lo que ejecutaría algo en tu ordenador o nombra lo que lo toca (`#eval`, "
     "`run_cmd`, `IO`…), y lo que la auditoría de axiomas no ve (`set_option debug.*`, "
     "instancias locales…)", "no"),
    ("Compilar tu código tal cual", "Lean",
     "sin reescribir nada: solo se añaden, al final, las órdenes que preguntan por los "
     "axiomas, las constantes y los rangos", "no"),
    ("Saber de qué declaración es cada mensaje", "Lean",
     "por el rango que Lean guarda de cada declaración, no adivinándolo", "no"),
    ("Auditar los axiomas", "Lean", "de qué axiomas depende cada declaración", "no"),
    ("Leer qué falta en cada hueco", "Lean (un segundo compilado)",
     "con `trace_state` delante de cada `sorry`", "no"),
    ("Dar el veredicto", "reglas fijas", "por declaración y para el fichero entero", "no"),
    ("Llevar lo que usó Lean al grafo de conceptos", "reglas fijas",
     "dos reglas exactas", "no"),
)

#: palabras de un informe de revisión (término, qué es), para quien no las conoce
GLOSARIO = (
    ("Lean 4", "un programa que comprueba demostraciones. Solo acepta una prueba si cada "
               "paso está justificado: no opina, comprueba."),
    ("Mathlib", "la biblioteca de matemáticas ya demostradas en Lean."),
    ("Paso", "una afirmación de tu prueba, con su razón. «Supone» abre un caso, una "
             "reducción al absurdo o la hipótesis de inducción, y no se juzga."),
    ("Declaración", "un enunciado de Lean con nombre: lo que tiene delante (hipótesis) y "
                    "lo que afirma. Aquí, cada paso con lo que tiene delante."),
    ("Táctica", "una orden de Lean que da un paso de una prueba, como `ring` o "
                "`linarith`."),
    ("Confirmado", "lo que el fichero final, compilado desde cero, aceptó con solo los "
                   "axiomas de Lean. La sesión busca; el fichero confirma."),
    ("Contraejemplo", "unos valores con los que lo que el paso tiene delante se cumple y "
                      "el paso no. Lean comprueba que lo son."),
    ("Definición de tu documento, en Lean",
     "lo que tu documento define y Mathlib no tiene, escrito en Lean por un modelo. Lean "
     "comprueba que está bien escrito, no que diga lo mismo que tu texto: compáralas."),
    ("Se sigue, con una prueba que escribió el modelo",
     "las tácticas automáticas no llegaban; el modelo escribió la prueba de ese paso y Lean la "
     "aceptó. El paso sale de lo que tiene delante, pero no dice que salga por tu razón."),
    ("Noción abstracta", "una noción que Mathlib no tiene: entra con un nombre y un tipo, "
                         "sin definición."),
    ("Estructura supuesta", "una suma, una topología… que el sistema supone sobre una de esas "
                            "nociones porque sin ella la prueba no se puede ni escribir en Lean. "
                            "Lo comprobado vale si la hay."),
    ("Resultado citado", "un resultado que tu prueba usa sin demostrarlo: Lean lo toma "
                         "como hipótesis y no lo comprueba."),
    ("Hecho que escribió el sistema (F1, F2…)",
     "al pasar tu prueba a Lean, el sistema escribe hechos que tu texto usa o da por sabidos. "
     "Lean los toma como hipótesis y no los comprueba: compruébalos tú."),
    ("Hecho de enlace", "uno de esos hechos, escrito para unir un paso con lo anterior cuando "
                        "el paso no se seguía."),
    ("Se sigue si vale F2", "Lean comprobó el paso, pero usando el hecho F2, que escribió el "
                            "sistema. Si F2 no es verdad, el paso no está comprobado."),
    ("No comprobado", "el paso es uno de esos hechos, o sale de él sin más: Lean lo tomó como "
                      "hipótesis y se lo devolvió. No dice que esté mal."),
    ("Quedó vacío al pasarlo a Lean",
     "lo que se escribió en Lean de ese paso es cierto por sí solo, como «hay un número mayor o "
     "igual que x». Lean lo acepta, pero no comprueba lo que dice tu frase. Es un fallo de la "
     "traducción, no tuyo."),
    ("Vacuo", "lo que tiene delante se contradice; de ahí se sigue cualquier cosa, así que "
              "no cuenta."),
    ("sorry", "la marca de un hueco: un paso que se da por bueno sin demostrarlo."),
    ("Axioma", "lo que Lean acepta sin prueba. Los de Lean son propext, Classical.choice "
               "y Quot.sound; cualquier otro hace que la prueba no cuente."),
    ("Grafo de conceptos", "el mapa de las matemáticas que guarda el sistema: conceptos "
                           "y flechas entre ellos."),
)

#: lo que se quitó del Verificador y por qué: se cuenta en cada revisión, porque explica
#: lo que este camino NO hace (data/descartado.json, 21-11-2026)
_QUITADO = {
    "nombre": "Que un modelo juzgue tu prueba",
    "que_hace": "los modos «Verificar demostración» y «Detectar errores» le pedían al "
                "modelo su opinión sobre la prueba",
    "por_que": "se quitaron el 21-11-2026: Lean comprobaba la prueba que escribía el "
               "modelo, nunca la tuya. Aquí el modelo solo lee tu prueba y la escribe en "
               "Lean; lo que vale cada paso lo dice Lean",
}
_SIN_REPARAR = {
    "nombre": "La reparación y la cascada del chat",
    "que_hace": "en el chat, si Lean rechaza una prueba, el modelo la corrige y unas "
                "tácticas automáticas cierran sus huecos",
    "por_que": "aquí no se usan: cambiarían tu prueba por otra, y lo comprobado ya no "
               "sería lo que escribiste",
}
#: con las definiciones del documento, el modelo sí escribe pruebas: las de dentro de un paso
_SIN_REPARAR_CON_HOJA = dict(
    _SIN_REPARAR, por_que="aquí no se usan: tus pasos, lo que dice cada uno y su orden no se "
                          "cambian. Donde las tácticas no llegan, el modelo escribe la prueba de "
                          "ese paso, no otro paso")
_SIN_MODELO = {
    "nombre": "Ningún modelo de lenguaje",
    "que_hace": "leer, escribir o corregir tu código",
    "por_que": "con una prueba en Lean no hace falta: todo lo dice Lean",
}
#: lo que no se hace en NINGUNA revisión: el PDF lo dice una vez, no con cada prueba
GENERALES = (_QUITADO["nombre"], _SIN_REPARAR["nombre"], _SIN_MODELO["nombre"])

#: cómo se lee la tabla del orden de decisión. Hasta el 11-12-2026 decía «el mismo para
#: todos los pasos», y con nociones abstractas 6, 7 y 8 cambian (`decidir`, docstring)
INTRO_ORDEN = ("Para cada paso, Lean intenta esto en este orden y se queda con lo primero "
               "que basta. El orden es fijo: no lo elige ningún modelo, y es el mismo en "
               "todas las pruebas. Solo cambia en los pasos que hablan de nociones "
               "abstractas, y sus filas (6 a 8) dicen cómo. Las filas 10 a 12 no son "
               "intentos de ese orden: dicen qué se hace después con lo que se siguió, con "
               "las definiciones y cuando se acaba el tiempo. La 13 solo se hace si "
               "pediste comprobar los pasos con las definiciones de tu documento: ahí la prueba la "
               "escribe el modelo, y quien la acepta o no sigue siendo Lean.")

_CLASES = {
    "afirma": ("afirmación", "afirmaciones"),
    "supone": ("suposición (abre un caso, un absurdo o una inducción)",
               "suposiciones (abren un caso, un absurdo o una inducción)"),
    "sea": ("objeto que se introduce", "objetos que se introducen"),
    "obtiene": ("objeto que se obtiene", "objetos que se obtienen"),
    "define": ("definición", "definiciones"),
    "casos": ("separación en casos", "separaciones en casos"),
}
#: los estados que no se juzgan: abren algo o introducen un objeto
_SIN_JUZGAR = ("supuesto", "objeto")


def _paso(clave: str, titulo: str, detalle: str = "", items=None, respaldo: str = "") -> dict:
    # sin repetidos: el mismo hecho de enlace puede entrar para dos ids del mismo paso
    vistos, limpios = set(), []
    for x in items or []:
        if x and str(x) not in vistos:
            vistos.add(str(x))
            limpios.append(str(x))
    return {"clave": clave, "titulo": titulo, "detalle": detalle, "items": limpios,
            "respaldo": respaldo}


def _n(k: int, uno: str, varios: str) -> str:
    return "%d %s" % (k, uno if k == 1 else varios)


#: cómo empieza la nota de lo que la sesión halló y el fichero no confirmó (`decidir`)
_NO_CONFIRMADO = "La sesión lo encontró, pero el compilado final no lo confirmó"


def _pieza(k: str) -> str:
    """Una pieza de la estructura de la prueba, dicha con su artículo: «la conclusión»."""
    fijas = {"pegamento": "la conclusión", "induccion_base": "la base de la inducción",
             "induccion_paso": "el paso de inducción"}
    if k in fijas:
        return fijas[k]
    for prefijo, nombre in (("cierre:", "el cierre de %s"), ("contradiccion:", "el absurdo de %s")):
        if k.startswith(prefijo):
            return nombre % k[len(prefijo):]
    return k


def _corta(s: str, n: int = 160) -> str:
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " …"


def _lista(xs, tope: int = 6) -> str:
    xs = [str(x) for x in xs if x]
    if len(xs) <= tope:
        # «p1, p4 y p9», como se escribe una lista (20-12-2026)
        return " y ".join([", ".join(xs[:-1]), xs[-1]]) if len(xs) > 1 else "".join(xs)
    return "%s y %d más" % (", ".join(xs[:tope]), len(xs) - tope)


def _segundos(s) -> str:
    s = float(s or 0)
    if s < 90:
        return "%.0f s" % s
    return "%.0f min %02.0f s" % (s // 60, s % 60)


def _gasto(rev: dict) -> dict:
    """El gasto medido de la prueba: el de la lectura y el de lo demás, sin contar dos
    veces la lectura (por la página, la lectura se paga aparte y no está en `gasto`)."""
    from nucleo.documento import gasto_total
    lect = (rev.get("lectura") or {}).get("gasto")
    tramos = list(rev.get("gasto") or [])
    if lect and lect not in tramos:
        tramos.insert(0, lect)
    return gasto_total(tramos) if tramos else {}


def gasto_de_todo(lecturas: dict, hechas) -> dict:
    """Lo que gastó todo lo revisado de un documento: las lecturas de la sesión, que
    la página paga aparte y antes de revisar, y cada revisión hecha con su lectura
    cuando no es una de esas —la de una revisión recuperada del disco—, sin contar
    dos veces la que ya va en su `gasto`. `lecturas` es {número de la pieza: lectura}
    y `hechas`, [(pieza, revisión)]. POR QUÉ (10-12-2026): tras «Recuperar» las
    lecturas no estaban en la sesión, y «Lo que gastó todo» quedaba por debajo de la
    suma de «Lo que costó esta prueba»."""
    from nucleo.documento import gasto_total
    tramos = [(l or {}).get("gasto") for l in lecturas.values()]
    for pieza, rev in hechas:
        propio = list((rev or {}).get("gasto") or [])
        lect = ((rev or {}).get("lectura") or {}).get("gasto")
        de_la_sesion = (lecturas.get(str((pieza or {}).get("numero"))) or {}).get("gasto")
        if lect and lect != de_la_sesion and lect not in propio:
            tramos.append(lect)
        tramos += propio
    return gasto_total(tramos + gasto_de_las_hojas(hechas))


def gasto_de_las_hojas(hechas) -> list:
    """Lo que costó escribir en Lean las definiciones del documento, UNA vez: cada prueba lleva
    las suyas con su gasto, y se pagaron una sola vez para todas (28-12-2026)."""
    from nucleo.revisor.presentar import hojas
    out: list = []
    for h, _titulos in hojas(hechas):
        if h.get("gasto") and h["gasto"] not in out:
            out.append(h["gasto"])
    return out


def _enlace_corrio(f: dict) -> bool:
    return bool(f.get("enlaces") or f.get("enlaces_rechazados") or any(
        str(a).startswith("No se escribieron los hechos que unen") for a in f.get("avisos") or []))


def _huecos_de_enlace(rev: dict) -> Optional[list]:
    """Los pasos que habrían pedido la pasada de enlace, con la regla exacta de
    `enlace.huecos`; None si el rastro no deja reconstruirlo."""
    try:
        from dataclasses import fields
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.enlace import huecos
        from nucleo.revisor.formal import Formal
        from nucleo.revisor.lectura import Lectura
        campos = {c.name for c in fields(Decision)}     # una clave de otra versión no cuenta
        decs = {k: Decision(**{"id": k, **{c: x for c, x in v.items() if c in campos}})
                for k, v in (rev.get("decisiones") or {}).items()}
        return huecos(Lectura.de_dict(rev.get("lectura") or {}),
                      Formal.de_dict(rev.get("formal") or {}), decs)
    except Exception:                                           # noqa: BLE001
        return None


def explicar_revision(rev: dict, pieza: Optional[dict] = None) -> dict:
    """El proceso de UNA prueba escrita en texto, con lo que dice su rastro.

    `rev`: un `RevisionTexto.a_dict()`; `pieza`: el `PruebaDelDocumento.a_dict()` de
    donde salió (o None). Devuelve {pasos, apagadas, coste} como `Explicacion.a_dict()`."""
    from nucleo.revisor import dependencias as dep
    from nucleo.revisor.enlace import es_hecho
    rev = rev or {}
    lect, f = rev.get("lectura") or {}, rev.get("formal") or {}
    decs = dep.de_la_revision(rev)
    num = dep.numeros(f)
    hoja = rev.get("hoja") or {}
    pasos, apagadas = [], [dict(_QUITADO), dict(_SIN_REPARAR_CON_HOJA if hoja else _SIN_REPARAR)]

    # ── de dónde salió ────────────────────────────────────────────────────
    if pieza is not None:
        if pieza.get("tipo") or pieza.get("nombre"):
            pasos.append(_paso(
                "extraer", "De dónde salió tu prueba",
                "El programa encontró «%s» y su prueba en el documento, sin ningún modelo: "
                "por su entorno de LaTeX o por su encabezado en el PDF."
                % (pieza.get("titulo") or "el enunciado")))
        else:
            pasos.append(_paso(
                "extraer", "De dónde salió tu prueba",
                "En el documento no había enunciados marcados con su prueba, así que se "
                "revisó %s como una sola prueba."
                % ("el texto entero" if pieza.get("titulo") == "El texto entero"
                   else "el principio del texto (sus primeros 12 000 caracteres)")))

    # ── 1 · la lectura ────────────────────────────────────────────────────
    lp = lect.get("pasos") or []
    if lect.get("error"):
        pasos.append(_paso("lectura", "El modelo leyó tu prueba",
                           "La lectura falló, y sin ella no se puede seguir: %s"
                           % _corta(lect["error"], 300)))
    elif lp:
        hip = lect.get("hipotesis") or []
        detalle = ("Una llamada al modelo separó el enunciado —%s y la conclusión— y %s, "
                   "cada uno con lo que afirma, su razón y lo que usa. Se le pide no añadir "
                   "hipótesis ni arreglar nada: una hipótesis añadida podría volver cierto lo "
                   "falso antes de llegar a Lean. En la página la lectura se puede corregir "
                   "antes de mandarla a Lean; lo comprobado es la lectura que se mandó."
                   % (_n(len(hip), "hipótesis", "hipótesis"), _n(len(lp), "paso", "pasos")))
        leidos, total = int(lect.get("leidos") or 0), int(lect.get("total") or 0)
        if total and leidos and leidos < total:
            detalle += (" Se leyeron los primeros %d de %d caracteres; el resto, no."
                        % (leidos, total))
        cuenta = Counter(p.get("clase") for p in lp)
        items = [_n(k, *_CLASES.get(c, (c or "?", c or "?"))) for c, k in cuenta.most_common()]
        from nucleo.revisor.lectura import de_donde_sale
        for h in hip:
            # cada uno, con la frase del documento de la que sale, si está allí (19-12-2026)
            if h.get("del_contexto"):
                items.append("%s no la dice el enunciado, y la prueba la usa: «%s». Sale de: %s"
                             % (h.get("id"), _corta(h.get("dice"), 120), de_donde_sale(h)))
        # el mismo aviso en varios pasos, una vez y con todos sus pasos
        por_aviso: dict = {}
        for p in lp:
            for x in p.get("problemas") or []:
                por_aviso.setdefault(_corta(x, 160), []).append(p.get("id"))
        for x, ids in list(por_aviso.items())[:4]:
            items.append("La lectura avisó en %s: %s" % (_lista(ids), x))
        if len(por_aviso) > 4:
            items.append("…y %d avisos más de la lectura" % (len(por_aviso) - 4))
        pasos.append(_paso("lectura", "El modelo leyó tu prueba", detalle, items,
                           "cada paso lleva la frase de tu texto de la que sale (columna «Tu "
                           "frase» de la tabla), para que compares"))

    # ── las definiciones del documento ────────────────────────────────────
    if hoja:
        pasos.append(_de_la_hoja(hoja))

    # ── 2 · la formalización ──────────────────────────────────────────────
    if f.get("error"):
        pasos.append(_paso("formalizacion", "El modelo escribió cada paso en Lean",
                           "La formalización falló, y sin ella Lean no puede decidir nada: %s"
                           % _corta(f["error"], 300)))
    elif f.get("pasos") or f.get("conclusion"):
        citados = f.get("citados") or []
        de_fuera = [c for c in citados if not es_hecho(c[0], c[2] if len(c) > 2 else "")]
        escritos = [c for c in citados if es_hecho(c[0], c[2] if len(c) > 2 else "")]
        items = [_n(len(f.get("pasos") or {}), "paso con su proposición en Lean",
                    "pasos con su proposición en Lean")]
        from nucleo.revisor.formal import es_estructura
        supuestas = [a for a in f.get("abstractos") or [] if es_estructura(a.get("nombre"))]
        abst = [a for a in f.get("abstractos") or [] if a not in supuestas]
        if supuestas:
            items.append("Para poder escribir la prueba, el sistema supuso %s (%s): tu texto no "
                         "lo dice, y lo comprobado vale si se cumple%s"
                         % (_n(len(supuestas), "estructura", "estructuras"),
                            _lista([a.get("tipo") for a in supuestas]),
                            "" if len(supuestas) == 1 else "n"))
        if abst:
            items.append("%s que Mathlib no tiene, escritas como abstractas (un nombre y un "
                         "tipo, sin definición): %s"
                         % (_n(len(abst), "noción", "nociones"),
                            _lista([a.get("nombre") for a in abst])))
        if de_fuera:
            items.append("%s, que Lean toma como hipótesis sin comprobarl%s: %s"
                         % (_n(len(de_fuera), "resultado citado", "resultados citados"),
                            "o" if len(de_fuera) == 1 else "os",
                            _lista([(c[2] if len(c) > 2 and c[2] else c[0]) for c in de_fuera])))
        if escritos:
            # con su número y lo que dicen: es lo que hay que comprobar (19-12-2026)
            items.append("%s desde tu texto (%s): Lean tampoco los comprueba"
                         % (_n(len(escritos), "hecho que escribió el sistema",
                               "hechos que escribió el sistema"),
                            "%s a %s" % (num[escritos[0][0]], num[escritos[-1][0]])
                            if len(escritos) > 1 and escritos[0][0] in num
                            and escritos[-1][0] in num else num.get(escritos[0][0], "")))
        try:
            from nucleo.revisor.formal import Formal
            from nucleo.revisor.lectura import Lectura
            demas = dep.hipotesis_de_mas(Lectura.de_dict(lect), Formal.de_dict(f))
        except Exception:                                       # noqa: BLE001
            demas = []
        if demas:
            items.append("Añadió %s que la lectura de tu enunciado no trae: %s"
                         % (_n(len(demas), "hipótesis", "hipótesis"),
                            "; ".join("%s (%s)" % (i, _corta(p, 80)) for i, p in demas)))
        if f.get("no_tipan"):
            items.append("%s en Lean (%s): quedan fuera de lo que tienen delante los pasos "
                         "siguientes" % (_n(len(f["no_tipan"]), "proposición que no tipa",
                                            "proposiciones que no tipan"),
                                         _lista(f["no_tipan"])))
        if f.get("sin_escribir"):
            items.append("%s (%s)" % (_n(len(f["sin_escribir"]), "paso que el modelo no escribió",
                                         "pasos que el modelo no escribió"),
                                      _lista(f["sin_escribir"])))
        if f.get("fuera_de_la_base"):
            items.append("%s y se dejaron fuera"
                         % _n(len(f["fuera_de_la_base"]), "pieza de lo común a todos los pasos no tipaba",
                              "piezas de lo común a todos los pasos no tipaban"))
        if f.get("hipotesis_fuera"):
            items.append("La formalización no trae %s del enunciado (%s): sin %s no se "
                         "certifica ninguna refutación"
                         % (_n(len(f["hipotesis_fuera"]), "hipótesis", "hipótesis"),
                            _lista(f["hipotesis_fuera"]),
                            "ella" if len(f["hipotesis_fuera"]) == 1 else "ellas"))
        if rev.get("modulos"):
            items.append("%s de Mathlib delante de cada declaración"
                         % _n(len(rev["modulos"]), "módulo", "módulos"))
        items += [a for a in rev.get("avisos") or []]
        pasos.append(_paso(
            "formalizacion", "El modelo escribió cada paso en Lean; el programa montó "
                             "las declaraciones",
            "Otra llamada al modelo dio la proposición en Lean de cada paso, del enunciado y "
            "de lo que la prueba toma de fuera: los resultados que citas%s. Cada "
            "declaración —el paso con lo que tiene delante: las hipótesis, lo citado y los "
            "pasos anteriores que usa— la monta el programa, no el modelo: así el modelo no "
            "puede soltar una hipótesis de un paso, cambiar ℝ por ℕ entre uno y otro ni dejar "
            "una variable sin declarar (que Lean tomaría como «cualquier valor»). Lo que sí "
            "puede es añadir: por eso lo que pone se cuenta aparte, y cada paso dice si lo usa."
            % (", con las definiciones de tu documento y sin añadir hechos suyos. Lo que Lean no "
               "aceptó volvió una vez al modelo con su error. Las razones que das dentro de un "
               "paso («como n es par») no van aparte: si una fuera falsa, aquí no se vería" if hoja else
               " y los hechos que tu texto usa o da por sabidos"),
            items,
            "cada paso escrito en Lean va al lado de tu frase en la tabla (columna «En "
            "Lean»): que digan lo mismo no lo comprueba nadie, por eso van juntos"))

    # ── la pasada de enlace ───────────────────────────────────────────────
    if _enlace_corrio(f):
        items = ["Entró, para %s: %s" % (e.get("paso", "?"),
                                         _corta(e.get("cita") or e.get("prop"), 160))
                 for e in f.get("enlaces") or []]
        # sin «pegamento» ni «regla 4» (20-12-2026): lo mismo que dice la tabla de los pasos
        from nucleo.revisor.presentar import motivo_en_llano, nombre_de_fila
        items += ["No entró, para %s: %s" % (
                      _pieza(str(x[0])) if str(x[0]) == "pegamento" else nombre_de_fila(str(x[0])),
                      _corta(motivo_en_llano(x[1], tecnico=True), 160))
                  for x in (f.get("enlaces_rechazados") or [])[:8]
                  if isinstance(x, (list, tuple)) and len(x) > 1]
        items += [a for a in f.get("avisos") or []
                  if str(a).startswith("No se escribieron los hechos que unen")]
        pasos.append(_paso(
            "enlace", "La pasada de enlace: el hecho que une un paso con lo anterior",
            "Algunos pasos sobre nociones que Mathlib no tiene no se seguían. Una llamada más "
            "al modelo (y otra solo si ese hecho no sirvió) escribió el hecho que tu texto usa "
            "ahí para unir el paso con lo anterior, y Lean volvió a decidir esos pasos con él "
            "delante.", items,
            "estos hechos los escribió el sistema: Lean los toma como hipótesis y no los "
            "comprueba. Un paso que usa uno lo dice en su rótulo («se sigue si vale el hecho "
            "F2»), y la tabla «Lo que la prueba toma de fuera» trae cada uno con la frase de "
            "tu texto de la que salió, si la hay"))
    elif f and not f.get("error"):
        if hoja:
            motivo = ("las nociones de tu documento están definidas en Lean: lo que une un paso "
                      "con lo anterior se demuestra, no se supone")
        elif not f.get("abstractos"):
            motivo = ("tu prueba no usa nociones que Mathlib no tenga: sobre lo que Mathlib "
                      "tiene, decide Lean solo")
        else:
            h = _huecos_de_enlace(rev)
            if h == []:
                motivo = ("ningún paso sobre esas nociones se quedó sin seguirse por falta de "
                          "un hecho que lo uniera con lo anterior")
            elif h:
                motivo = ("hacía falta para %s, pero se necesita un modelo de verdad (en el "
                          "modo demo no se pide)" % _lista(h))
            else:
                motivo = "el rastro de esta revisión no dice por qué"
        apagadas.append({"nombre": "La pasada de enlace",
                         "que_hace": "escribe el hecho que une un paso sobre nociones que "
                                     "Mathlib no tiene con lo anterior",
                         "por_que": motivo})

    # ── 3 · decidir ───────────────────────────────────────────────────────
    if decs:
        juzgados = {k: d for k, d in decs.items() if d.get("estado") not in _SIN_JUZGAR}
        # por RÓTULO y no por estado: «Se sigue» juntaba lo que sale de tu texto con lo que
        # solo vale si vale un hecho del sistema (19-12-2026)
        # «8 · Lean no lo decidió» se leía como el paso 8 de la lista numerada, y contaba juntos
        # los pasos, las razones y la conclusión (20-12-2026): una línea por rótulo, con su unidad
        from nucleo.revisor.decidir import es_razon, frase_de_estructura
        por_rotulo: dict = {}
        for k, d in juzgados.items():
            g = por_rotulo.setdefault(dep.rotulo_general(d), {"pasos": 0, "razones": 0,
                                                              "piezas": []})
            if es_razon(k):
                g["razones"] += 1
            elif frase_de_estructura(k):
                g["piezas"].append(_pieza(k))
            else:
                g["pasos"] += 1
        items = []
        for r, g in sorted(por_rotulo.items(),
                           key=lambda x: -(x[1]["pasos"] + x[1]["razones"] + len(x[1]["piezas"]))):
            partes = (([_n(g["pasos"], "paso", "pasos")] if g["pasos"] else [])
                      + ([_n(g["razones"], "razón dentro de un paso", "razones dentro de los pasos")]
                         if g["razones"] else []) + g["piezas"])
            items.append("«%s»: %s" % (r, dep._y(partes)))
        sin = len(decs) - len(juzgados)
        if sin:
            items.append("%s, que no se juzgan" % _n(sin, "suposición u objeto",
                                                     "suposiciones u objetos"))
        from nucleo.revisor.decidir import en_palabras
        tacticas = Counter(en_palabras(d["tactica"]) for d in juzgados.values()
                           if (d.get("tactica") or "").strip()
                           # un vacuo no se cerró: lo que hay ahí es la prueba de `False`
                           and d.get("estado") not in ("no_decidido", "se_sigue_con_prueba",
                                                       "vacuo"))
        if tacticas:
            items.append("Cómo los cerró Lean: %s" % "; ".join(
                "%d, %s" % (k, t) for t, k in tacticas.most_common(6)))
        contra = [(k, d["testigo"]) for k, d in juzgados.items() if d.get("testigo")]
        for k, t in contra[:4]:
            items.append("Contraejemplo en %s: %s" % (k, ", ".join("%s = %s" % kv for kv in t.items())))
        if rev.get("testigo_del_enunciado"):
            items.append("Contraejemplo del enunciado: %s" % ", ".join(
                "%s = %s" % kv for kv in rev["testigo_del_enunciado"].items()))
        detalle = ("Cada paso se probó en su propio comando, solo con lo que tiene delante y "
                   "sin los demás pasos, en una sesión de Lean que se queda abierta: así un "
                   "intento tarda décimas de segundo y no lo que tarda compilar un fichero. Lo "
                   "que se intenta, y en qué orden, es fijo y no lo elige ningún modelo (en el "
                   "PDF, la tabla «Cómo decide Lean un paso»). De lo que se juzga en esta "
                   "prueba:")
        respaldo = ("lo decide Lean con un orden escrito de antemano; ningún modelo opina "
                    "sobre si un paso vale. Pero parte de lo que Lean toma como hipótesis lo "
                    "escribió un modelo, y por eso cada paso dice de qué sale")
        if rev.get("segundos"):
            respaldo += ". Escribir en Lean y comprobarlo todo tardó %s" % _segundos(rev["segundos"])
        pasos.append(_paso("decidir", "Lean decidió cada paso%s" % (
            "" if rev.get("pruebas") else ", sin ningún modelo"), detalle, items, respaldo))
        if rev.get("pruebas"):
            pasos.append(_de_las_pruebas(rev["pruebas"], decs, dep))
        elif hoja and any(d.get("estado") == "no_decidido" for d in decs.values()):
            apagadas.append({"nombre": "Escribir la prueba de lo que quedó sin decidir",
                             "que_hace": "el modelo escribe la prueba de un paso y Lean la acepta "
                                         "o no",
                             "por_que": "hace falta un modelo de verdad (en el modo demo no se "
                                        "pide)"})

        # ── 4 · certificar ────────────────────────────────────────────────
        # «1 de 9 decisiones confirmadas» contaba en el total lo que la sesión ni halló
        # (20-12-2026): lo que el fichero no confirmó lleva esa nota (`decidir.certificar`)
        conf = sum(1 for d in juzgados.values() if d.get("certificado"))
        bajados = sum(1 for d in juzgados.values()
                      if (d.get("nota") or "").startswith(_NO_CONFIRMADO))
        if not conf + bajados:
            items = ["La sesión no halló nada que confirmar"]
        elif not bajados:
            items = ["El fichero confirmó %s de la sesión" % (
                "el único hallazgo" if conf == 1 else "los %d hallazgos" % conf)]
        else:
            items = ["El fichero confirmó %d de los %d hallazgos de la sesión; %s a «Lean no lo "
                     "decidió»" % (conf, conf + bajados, "el otro bajó" if bajados == 1 else
                                   "los otros %d bajaron" % bajados)]
        if rev.get("motivo_composicion"):
            items.append("La prueba entera no se pudo montar en Lean: %s"
                         % _corta(rev["motivo_composicion"], 200))
        elif rev.get("composicion"):
            items.append("La prueba entera, montada con tus pasos, va en el fichero%s"
                         % (" y Lean la aceptó" if rev.get("veredicto_prueba") == "bien_hecha"
                            else ""))
        pasos.append(_paso(
            "certificar", "Todo, otra vez, en un solo fichero",
            "La sesión busca, pero no confirma. Todo lo que encontró se escribió en un único "
            "fichero que Lean compiló desde cero, y cada veredicto se leyó de los axiomas de "
            "su propia declaración: solo cuentan los de Lean (propext, Classical.choice, "
            "Quot.sound). Lo que el fichero no confirmó bajó a «Lean no lo decidió».",
            items, "el fichero que comprobó Lean va con la prueba, tal cual: puedes "
                   "compilarlo tú" if rev.get("fichero") else ""))

        # ── de qué sale cada paso ─────────────────────────────────────────
        _de_que_sale(pasos, apagadas, rev, decs, f, dep)

        # ── 5 · los veredictos ────────────────────────────────────────────
        from nucleo.revisor.informe import VEREDICTO_ENUNCIADO, titulo_de_la_prueba
        pasos.append(_paso(
            "veredicto", "Los dos veredictos, con reglas fijas",
            "La prueba y el enunciado se juzgan por separado, con reglas escritas de antemano "
            "y sin modelo. La prueba está bien hecha si cada paso que se juzga está confirmado, "
            "ninguno es un hecho que escribió el sistema y la prueba entera compila; si se apoya "
            "en alguno de esos hechos, el título lo dice; «un paso no se sigue» si hay un contraejemplo "
            "confirmado; si no, «Lean no decidió todos los pasos», que no es un juicio contra "
            "ella. El enunciado es verdadero si Lean lo demostró, falso si comprobó un "
            "contraejemplo, vacuo si sus hipótesis se contradicen; si lo demostrado depende de "
            "algo tomado de fuera, es verdadero con esa condición.",
            ["La prueba: %s" % titulo_de_la_prueba(rev)[0],
             "El enunciado: %s" % VEREDICTO_ENUNCIADO.get(rev.get("veredicto_enunciado"), "—")]))

        # ── lo que usó Lean, al grafo ─────────────────────────────────────
        con = [d for d in juzgados.values() if d.get("conceptos")]
        nodos = set()
        for d in con:
            for parte in ("enunciado", "prueba"):
                nodos |= set((d.get("conceptos") or {}).get(parte) or {})
        if nodos:
            try:
                from nucleo.graph.nombres_es import nombre_es
                nombres = sorted(nombre_es(x) for x in nodos)
            except Exception:                                   # noqa: BLE001
                nombres = sorted(nodos)
            pasos.append(_paso(
                "vuelta", "Lo que usó Lean, llevado al grafo de conceptos",
                "De lo confirmado, cada constante de Mathlib que usó Lean se llevó al concepto "
                "del grafo que la nombra, con dos reglas exactas: el nombre en Lean de un "
                "concepto lo enciende, y un lema usado enciende los conceptos de su enunciado. "
                "Ningún modelo interviene. %s %s %s del grafo."
                % (_n(len(con), "paso confirmado", "pasos confirmados").capitalize(),
                   "toca" if len(con) == 1 else "tocan",
                   _n(len(nodos), "concepto", "conceptos")),
                [_lista(nombres, 10)]))
        elif conf:
            apagadas.append({"nombre": "Lo que usó Lean, en el grafo",
                             "que_hace": "lleva al grafo de conceptos las constantes de Mathlib "
                                         "que usó Lean en lo confirmado",
                             "por_que": "lo confirmado no usa ninguna constante que nombre un "
                                        "concepto del grafo"})

        # lo que se dejó de buscar, con su motivo (`texto._revisar_con_lean`)
        if rev.get("veredicto_enunciado") not in ("verdadero", "verdadero_relativo", "falso"):
            if f.get("abstractos"):
                motivo = "con nociones abstractas no hay valores con que probar"
            elif f.get("hipotesis_fuera"):
                motivo = ("a la formalización le falta una hipótesis del enunciado: un "
                          "contraejemplo podría no cumplirla")
            elif f.get("fuera_de_la_base"):
                motivo = ("una pieza común a todos los pasos no tipaba: sin ella, un "
                          "contraejemplo no lo sería")
            elif any("vuelve a ligar" in str(a) or "vuelve a cuantificar" in str(a)
                     for a in f.get("avisos") or []):
                motivo = "la conclusión vuelve a cuantificar una letra que el enunciado ya tenía"
            else:
                motivo = ""
            if motivo:
                apagadas.append({"nombre": "Buscar un contraejemplo del enunciado",
                                 "que_hace": "prueba valores pequeños y comprueba en Lean si "
                                             "el enunciado falla",
                                 "por_que": motivo})
        tarde = [k for k, d in juzgados.items() if d.get("estado") == "no_se_miro"]
        if tarde:
            apagadas.append({"nombre": "Mirar %s" % _lista(tarde),
                             "que_hace": "decidir esos pasos",
                             "por_que": "no se llegó a mirarlos: %s"
                                        % _corta(juzgados[tarde[0]].get("nota")
                                                 or "se acabó el tiempo de la revisión", 200)})
    return {"pasos": pasos, "apagadas": apagadas, "coste": _gasto(rev)}


def _de_la_hoja(hoja: dict) -> dict:
    """LAS DEFINICIONES DEL DOCUMENTO (28-12-2026, `hoja.py`): quién las escribió, cuántas
    aceptó Lean, cuáles no y qué queda por comparar."""
    from nucleo.revisor.hoja import lo_que_no_se_definio
    ds = hoja.get("definiciones") or []
    bien, mal = [d for d in ds if d.get("aceptada")], [d for d in ds if not d.get("aceptada")]
    items = ["%s: %s" % (_n(len(bien), "definición que Lean acepta", "definiciones que Lean "
                                                                     "acepta"),
                         _lista([d.get("nombre") for d in bien], 30))]
    if mal:
        items.append("%s, y no se %s: %s" % (
            _n(len(mal), "que Lean no acepta", "que Lean no acepta"),
            "usó" if len(mal) == 1 else "usaron", _lista([d.get("nombre") for d in mal], 12)))
    if hoja.get("sin_definir"):
        items.append("Sin definir, porque el modelo contestó que con Mathlib no se puede: %s"
                     % "; ".join(_corta(x, 120)
                                 for x in lo_que_no_se_definio(hoja["sin_definir"][:8])))
    con_aviso = [d for d in bien if d.get("avisos") or d.get("convenios")]
    if con_aviso:
        items.append("Conviene mirar %s: el informe dice por qué al lado de cada una"
                     % _lista([d.get("nombre") for d in con_aviso], 12))
    if hoja.get("corregida"):
        items.append("Las corregiste tú en la página, y Lean las volvió a comprobar")
    if (hoja.get("gasto") or {}).get("llamadas"):
        from nucleo.explicabilidad import coste_en_palabras
        items.append("Costó, una vez para todo el documento: %s" % coste_en_palabras(hoja["gasto"]))
    veces = int(hoja.get("rondas") or 0)
    return _paso(
        "definiciones", "El modelo escribió en Lean las definiciones de tu documento",
        "Mathlib no tiene las nociones que define tu documento. Una llamada al modelo —una para "
        "todas sus pruebas— las escribió en Lean, cada una con la frase de la que sale%s. Lean las "
        "compiló de una en una. Así los pasos hablan de esas nociones de verdad: sin ellas, serían "
        "un nombre sin definición, y Lean solo podría comprobar cómo encajan." % (
            "" if not veces else "; las que Lean no aceptó las corrigió %s"
            % ("una vez" if veces == 1 else "%d veces" % veces)),
        items,
        "Lean dice que cada una está bien escrita. Que diga lo mismo que tu texto no lo comprueba "
        "nadie: por eso van al lado de su frase")


def _de_las_pruebas(pr: dict, decs: dict, dep) -> dict:
    """LO QUE DEMOSTRÓ EL MODELO (28-12-2026, `probar.py`): qué se le pidió, qué aceptó Lean y
    qué contestó que no se puede, que es su opinión."""
    orden = {k: i for i, k in enumerate(decs)}

    def _de(ks):                                    # en el orden de la prueba
        return _lista([_pieza(k) for k in sorted(ks, key=lambda k: orden.get(k, len(orden)))], 12)
    bien = [k for k in pr.get("cerrados") or []
            if (decs.get(k) or {}).get("certificado")]
    chocan = pr.get("contradichos") or []
    no = [k for k in pr.get("pedidos") or [] if k not in bien and k not in chocan and k not in (
        pr.get("imposibles") or {})]
    pedidos = pr.get("pedidos") or []
    items = ["Se le pidi%s %s: %s" % ("ó" if len(pedidos) == 1 else "eron",
                                      _n(len(pedidos), "prueba", "pruebas"), _de(pedidos))]
    items.append("Lean aceptó %d: %s" % (len(bien), _de(bien)) if bien else
                 "Lean no aceptó ninguna que cuente" if chocan else "Lean no aceptó ninguna")
    if no:
        items.append("Queda%s sin decidir, sin una prueba que Lean acepte: %s"
                     % ("" if len(no) == 1 else "n", _de(no)))
    if chocan:
        items.append("En %s, lo que hay delante se contradice: el modelo sacó de ahí `False`, y de "
                     "ahí sale cualquier cosa, así que no cuenta%s. Si tu texto no se contradice, "
                     "mira cómo quedaron en Lean sus citas y tus definiciones"
                     % (_de(chocan), "" if len(chocan) == 1 else "n"))
    for k, motivo in list((pr.get("imposibles") or {}).items())[:6]:
        items.append("De %s, el modelo contestó que no se puede con lo que tiene delante%s: es su "
                     "opinión, Lean no la comprobó"
                     % (_pieza(k), ": «%s»" % _corta(motivo.rstrip("."), 200) if motivo else ""))
    if pr.get("error"):
        items.append("Se paró antes de acabar: %s" % _corta(pr["error"], 200))
    return _paso(
        "probar", "El modelo escribió la prueba de lo que las tácticas no decidieron",
        "Las tácticas automáticas cierran lo que sale en una línea. Para lo demás se le pidió al "
        "modelo la prueba de cada paso (%s). Lo que el paso dice y lo que tiene delante lo monta "
        "el programa: el modelo entrega solo la prueba, y Lean la acepta o no."
        % _n(int(pr.get("llamadas") or 0), "llamada", "llamadas"), items,
        "que Lean la acepte dice que el paso sale de lo que tiene delante. No dice que salga por la "
        "razón que da tu texto, ni que sea inmediato: la prueba está en el fichero de Lean")


def _de_que_sale(pasos: list, apagadas: list, rev: dict, decs: dict, f: dict, dep) -> None:
    """DE QUÉ SALE CADA PASO, Y QUIÉN LO PUSO (19-12-2026, el usuario: «no distingue
    suficientemente entre verificar una demostración y verificar una demostración bajo
    hipótesis introducidas por su propio proceso de traducción»)."""
    seguidos = [d for d in decs.values() if d.get("certificado") and d.get("depende")]
    if not seguidos:
        return
    if all(d.get("usa") is None for d in seguidos):
        if any(d["depende"] != dep.LIMPIO for d in seguidos):
            apagadas.append({
                "nombre": "Decir de qué sale cada paso",
                "que_hace": "Lean recorre la prueba de cada paso y dice qué hipótesis usa, para "
                            "saber cuáles puso el sistema",
                "por_que": "no se leyó: esta revisión es de antes del 19-12-2026, o Lean no "
                           "terminó esa lectura. Se puede hacer ahora en la página, solo con "
                           "Lean y sin gastar API"})
        return
    rec = dep.recuento(decs)
    items = []
    for clase, uno, varios in (
            (dep.LIMPIO, "no usa nada que pusiera el sistema",
             "no usan nada que pusiera el sistema"),
            (dep.SI_VALE, "vale solo si vale algo que escribió el sistema",
             "valen solo si vale algo que escribió el sistema"),
            # sin «…: no están comprobados: p1…», con dos «:» seguidos (20-12-2026)
            (dep.NO_COMPROBADO, "no está comprobado (lo que afirma lo escribió el sistema)",
             "no están comprobados (lo que afirman lo escribió el sistema)"),
            (dep.VACIO, "no está comprobado (quedó vacío al pasarlo a Lean: lo escrito es "
                        "cierto por sí solo)",
             "no están comprobados (quedaron vacíos al pasarlos a Lean: lo escrito es cierto "
             "por sí solo)"),
            (dep.MAS_DEBIL, "no está comprobado (dice en Lean menos que en tu texto)",
             "no están comprobados (dicen en Lean menos que en tu texto)"),
            (dep.NO_SE_SABE, "queda sin leer", "quedan sin leer")):
        ks = rec[clase]
        if ks:
            items.append("%s %s: %s" % (_n(len(ks), "paso", "pasos"),
                                        uno if len(ks) == 1 else varios, _lista(ks, 12)))
    usados, escritos = dep.uso_de_los_hechos(dict(rev, decisiones=decs)), dep.numeros(f)
    if usados is not None and escritos:
        sobran = [n for i, n in escritos.items() if i not in usados]
        items.append("De %s, %s" % (
            _n(len(escritos), "hecho que escribió el sistema", "hechos que escribió el sistema"),
            "todos se usan en algún paso que se sigue" if not sobran else
            "no lo usa ningún paso que se siga" if len(escritos) == 1 else
            "%d no los usa ningún paso que se siga (%s): no hace falta comprobarlos"
            % (len(sobran), _lista(sobran, 12)) if len(sobran) > 1 else
            "1 no lo usa ningún paso que se siga (%s): no hace falta comprobarlo" % sobran[0]))
    pasos.append(_paso(
        "dependencias", "Lean dijo de qué sale cada paso, y el programa, quién lo puso",
        "Con todo confirmado, Lean recorrió la prueba de cada paso y dijo qué hipótesis usa de "
        "verdad, que no son todas las que tenía delante. El programa miró quién puso cada una: "
        "tú, el resto del documento, un resultado que citas, otro paso o el sistema al pasar tu "
        "texto a Lean. Se sigue por los pasos: si p5 usa p3 y p3 se apoya en un hecho del "
        "sistema, p5 también.%s" % (
            " Esta lectura se hizo después de la revisión, con el mismo fichero y sin modelo."
            if rev.get("releida_de") else ""), items,
        "lo dice Lean de la prueba que encontró%s" % _y_sin_ello(rev, decs, rec, dep)))


def _y_sin_ello(rev: dict, decs: dict, rec: dict, dep) -> str:
    """Si los pasos con condición se intentaron también sin lo que puso el sistema: lo que de
    verdad se hizo en ESTA revisión, no lo que se suele hacer."""
    if not (rec[dep.SI_VALE] or rec[dep.NO_COMPROBADO]):
        return ""
    if rev.get("releida_de"):
        return ": si un paso se pudiera probar también sin ese hecho, aquí no se sabría"
    tarde = [k for k in rec[dep.SI_VALE] + rec[dep.NO_COMPROBADO]
             if (decs.get(k) or {}).get("sin_ello") == "tiempo"]
    return (". Lo que se siguió con algo del sistema delante se volvió a intentar con eso "
            "borrado: lo que sale con condición es lo que sus tácticas no supieron cerrar sin "
            "ello%s" % ("" if not tarde else
                        ", menos %s, que no dio tiempo a intentar" % _lista(tarde, 12)))


def explicar_revision_lean(r: dict) -> dict:
    """El proceso de una prueba que ya venía en Lean (`RevisionLean.a_dict()`): sin modelo."""
    from nucleo.revisor.lean_ajeno import ESTADOS
    r = r or {}
    decl = r.get("declaraciones") or []
    pasos = []
    detalle = ("Se compiló tu código sin reescribir nada. El sistema no lo «normaliza»: "
               "esa normalización, que el chat usa con el código del modelo, cambia lemas por "
               "otros, sube imports y mueve líneas, y lo comprobado ya no sería tu código. Al "
               "final se añadieron solo las órdenes que le preguntan a Lean de qué axiomas "
               "depende cada declaración, qué constantes usa y dónde empieza y acaba; así las "
               "líneas de los mensajes son las tuyas.")
    if r.get("lineas_puestas"):
        detalle += (" Como tu fichero no traía ningún import, se puso delante "
                    "`import Mathlib` (%s)." % _n(int(r["lineas_puestas"]), "línea", "líneas"))
    if r.get("veredicto") == "rechazada" and not decl:
        detalle = ("Antes de compilar, el programa miró si tu código ejecutaría algo en este "
                   "ordenador, o cambia el significado de un enunciado sin que la auditoría de "
                   "axiomas lo vea (`#eval`, `run_cmd`, `IO`, `set_option debug.*`, instancias "
                   "locales…). Lo hace, y por eso no se compila ni se revisa.")
    elif r.get("veredicto") == "rechazada":
        detalle += (" Y se le preguntó a Lean qué estructuras de Mathlib redefine: con esas, "
                    "«completa» no significaría nada.")
    pasos.append(_paso("compilar", "Tu código, tal cual", detalle,
                       list(r.get("avisos") or [])))
    if decl:
        cuenta = Counter(d.get("estado") for d in decl)
        items = ["«%s»: %s" % (ESTADOS.get(e, e or "?"), _n(k, "declaración", "declaraciones"))
                 for e, k in cuenta.most_common()]
        if r.get("errores"):
            items.append(_n(len(r["errores"]), "error de Lean, con su línea y su meta",
                            "errores de Lean, con su línea y su meta"))
        if r.get("metas_de_huecos"):
            items.append("%s: un segundo compilado, con `trace_state` delante de cada `sorry`, "
                         "leyó lo que falta en cada uno" % _n(len(r["metas_de_huecos"]),
                                                             "hueco", "huecos"))
        ajenos = sorted({a for d in decl for a in (d.get("axiomas") or [])}
                        - {"propext", "Classical.choice", "Quot.sound", "sorryAx"})
        if ajenos:
            items.append("Axiomas que no son de Lean: %s" % ", ".join(ajenos))
        pasos.append(_paso(
            "declaraciones", "Lean leyó cada declaración",
            "A qué declaración pertenece cada error y cada `sorry` lo dice el rango que Lean "
            "guarda de cada una, no una regla que lo adivine. El estado de cada declaración "
            "sale de sus propios axiomas: un `sorry` en otra parte no esconde aquí un axioma "
            "ajeno.", items,
            "compilado en %s" % _segundos(r["segundos"]) if r.get("segundos") else ""))
    from nucleo.revisor.informe import VEREDICTO_LEAN
    pasos.append(_paso(
        "veredicto", "El veredicto, con reglas fijas",
        "Tu prueba está comprobada si Lean no da ningún error, hay al menos un teorema, "
        "ninguno deja ni usa un `sorry`, ninguno depende de axiomas que no son de Lean y la "
        "auditoría de axiomas terminó. Con un error, Lean la rechaza; con un hueco, compila "
        "pero deja huecos.",
        ["%s" % VEREDICTO_LEAN.get(r.get("veredicto"), ("—",))[0]]))
    nodos = set()
    for d in decl:
        for parte in ("enunciado", "prueba"):
            nodos |= set((d.get("conceptos") or {}).get(parte) or {})
    if nodos:
        try:
            from nucleo.graph.nombres_es import nombre_es
            nombres = sorted(nombre_es(x) for x in nodos)
        except Exception:                                       # noqa: BLE001
            nombres = sorted(nodos)
        pasos.append(_paso(
            "vuelta", "Lo que usó Lean, llevado al grafo de conceptos",
            "Cada constante de Mathlib que usó Lean se llevó al concepto del grafo que la "
            "nombra, con dos reglas exactas; ningún modelo interviene. Tu código toca %s."
            % _n(len(nodos), "concepto del grafo", "conceptos del grafo"),
            [_lista(nombres, 10)]))
    apagadas = [dict(_SIN_MODELO), dict(_SIN_REPARAR)]
    compilados = (0 if r.get("veredicto") == "rechazada" and not decl else 1) + (
        1 if r.get("metas_de_huecos") else 0)
    coste = {"medido": True, "llamadas": 0, "compilados": compilados,
             "segundos_lean": float(r.get("segundos") or 0.0)}
    return {"pasos": pasos, "apagadas": apagadas, "coste": coste}
