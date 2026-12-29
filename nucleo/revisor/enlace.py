# -*- coding: utf-8 -*-
"""La pasada de enlace: el hecho que el texto usa para unir un paso con lo anterior
(28-11-2026).

POR QUÉ
-------
Con Haiku, la revisión de una prueba sobre nociones que Mathlib no tiene se quedaba
lejos de la hecha a mano. En la Proposición 4.1 del paper modelo,
la app decidió 11 de 39 pasos y la formalización a mano 10 de 10. De los 42 pasos
sin decidir de dos corridas, NINGUNO era un límite de las tácticas: el modelo
escribe cada paso con un predicado nuevo y no escribe el hecho que lo une con lo
anterior («Arzelà–Ascoli da…», «toda isometría es continua»). A mano,
cada una de esas razones se escribió como un hecho citado, y todo se siguió.

QUÉ HACE
--------
Después de decidir, UNA llamada más al modelo con los pasos que no se siguieron:
para cada uno, el hecho que el texto usa ahí (su «porque», o lo que la frase da por
sabido), escrito en Lean como una implicación universal sobre las nociones que ya
están declaradas. Lo aceptado entra en la base como un resultado citado más, y esos
pasos se deciden otra vez. Lo que se sigue así queda «se sigue con un hecho de
enlace», y el hecho sale en el informe para que una persona lo compruebe.

LO QUE NO PUEDE HACER (las guardas, en el orden en que se aplican)
-----------------------------------------------------------------
Al elegir los pasos (`huecos`):
  · tocar un paso sobre lo que Mathlib SÍ tiene (sin nociones abstractas ni objetos de
    tipo abstracto): ahí decide Lean, sin suponer nada;
  · tocar un paso cuya razón es un resultado NUMERADO (Teorema A, Lema 4.3, [AB, Prop.
    10.6]): ya se formalizó como cita, y si el paso no se sigue de él es un HUECO DE
    CITA que la persona tiene que ver (el Corolario 6.5 del paper, «el Teorema A da
    Γ0»). Una ecuación «(4.2)» o una «Definición 2.3» no cuentan como resultados: lo que
    dicen es texto del documento, y el hecho que se escriba de ellas se lista igual.
Al leer la respuesta (`leer_respuesta`), sin Lean: los objetos que introduce un PASO se
cuantifican con la propiedad que los define (`generalizar`), y las variables del enunciado
se quedan como están; se rechaza lo que no es «hipótesis → …», lo que no viene de «hecho
del texto» o «hecho estándar», lo que nombra un resultado numerado y lo que no relaciona
ninguna PROPIEDAD abstracta (aritmética disfrazada).
En Lean (`aplicar`), con un plazo: el paso cuya negación se sigue de lo que tiene
delante no recibe nada (`lo_contrario_se_sigue`); cada hecho tiene que tipar; y con
todos dentro, lo de delante no puede contradecirse (`se_contradice`): si no, no entra
ninguno.
Lo certificado es RELATIVO a esos hechos, y el veredicto lo dice con su número.
"""
from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import asdict
from typing import Optional

from nucleo.lean.filtro import se_ejecuta
from nucleo.revisor.formal import Formal, _sin_parentesis, normalizar_letras
from nucleo.revisor.lectura import Lectura, _objeto, _plano

logger = logging.getLogger(__name__)

#: el prefijo de los hechos de enlace entre los citados: así se reconocen en la
#: tabla, en el informe y en el veredicto del documento sin otro campo
PREFIJO = "enl_"
#: el tiempo de Lean de la segunda pasada, aparte del de la primera
TIEMPO_DEL_ENLACE = 300
#: como mucho, hechos por paso y en total
POR_PASO = 2
MAXIMO = 24

SISTEMA_ENLAZAR = ("Escribes hechos en Lean 4 con Mathlib. Respondes solo con JSON válido, "
                   "sin texto alrededor.")

PROMPT_ENLAZAR = """Lean revisó paso a paso esta demostración escrita en Lean 4. Los pasos de "huecos" NO se siguen de lo que tienen delante tal como está escrito: falta el hecho que los une con lo anterior. Escribe, para cada uno, EL HECHO QUE EL TEXTO USA en ese paso —su razón, o lo que la frase da por sabido— en Lean, para que Lean compruebe que con él el paso se sigue.

Devuelve SOLO un objeto JSON con esta forma:
{{"enlaces": [{{"paso": "p3", "id": "debil_y_acotada", "fuente": "hecho estándar: una solución débil acotada es continua", "cita": "being a bounded weak solution, u is continuous", "prop": "∀ v : Solucion, Debil v → Acotada v → Continua v"}}],
 "sin_enlace": [{{"paso": "p6", "motivo": "el texto no da ninguna razón"}}]}}

Reglas, todas obligatorias:
1. SIN ARREGLAR LA PRUEBA: solo el hecho que el texto usa en ese paso (su «porque», o lo que la frase da por sabido: una definición, un resultado clásico sin número). No inventes argumentos que el texto no da.
2. Cada hecho es una implicación CON SUS HIPÓTESIS: «A → B → C», o «∀ (x : T) …, A x → C x» si el texto lo da como ley general. Puede hablar de los objetos de esta prueba (G, X, u, f…) tal como el texto los usa: NO lo generalices a cualquier objeto si el texto no lo dice en general («f_n es acotada» vale para ESTA f_n, la que define el paso, no para cualquier función). Para un paso que OBTIENE objetos («existe H con…»), el hecho da su existencia con ∃: no hables en él de los objetos que el propio paso introduce. Sus hipótesis tienen que estar ya delante del paso (sus ids en "delante": hipótesis, pasos anteriores, citados), y su conclusión dar lo que el paso afirma ("en_lean"), con la misma forma. Nunca la conclusión del paso sin hipótesis: eso no comprueba nada.
3. Usa SOLO las nociones, variables y tipos declarados ("nociones", "variables", "objetos"), con el mismo nombre y el mismo número de argumentos, y lo que tenga Mathlib. No declares nociones nuevas.
4. Si la razón del paso es un resultado NUMERADO (Teorema 2.1, Lema 4.3, Proposición 3.2, Corolario 6.4, Theorem A, Fact 2, [Rud, Thm. 7.3]…), NO lo escribas: ya se formalizó como cita y, si el paso no se sigue de él, es un hueco que la persona tiene que ver. Va en "sin_enlace".
5. "fuente": «hecho del texto: …» si el texto lo dice en ese paso; «hecho estándar: …» si lo da por sabido (Arzelà–Ascoli, Heine–Borel, una definición, «la imagen continua de un compacto es compacta», «un subgrupo cerrado y discreto actúa propiamente»). "cita": el trozo del texto, copiado tal cual, donde está esa razón ("" si no está).
6. Como mucho dos hechos por paso (tres para "pegamento"). Si el texto AFIRMA el paso como consecuencia de lo anterior sin dar más razón (una construcción: «la unión de esas bolas cubre K»; o algo que da por sabido: «toda isometría es inyectiva»), el hecho es lo que afirma, unido a lo de delante que nombra, con "fuente" «hecho del texto (sin razón): …». Va en "sin_enlace" solo si la frase no afirma el paso o su razón es un resultado numerado (regla 4).
6b. "pegamento" es la conclusión del enunciado desde los pasos. Lo que la une con ellos suele ser lo que dice una DEFINICIÓN («S es finito y genera H» da «H es finitamente generado»; «toda sucesión de Cauchy converge en X» da «X es completo» si el texto lo usa así): eso es un hecho estándar y SÍ va. Si la conclusión es una conjunción, escribe el hecho de la pieza que no sale de los pasos.
7. Sé compacto: nada de comentarios dentro del JSON.

La demostración y lo que Lean tiene delante de cada hueco:
{datos}{otra_vez}"""

#: LA SEGUNDA VUELTA (28-11-2026): con Haiku, en el Lema 3.3, dos hechos no tiparon porque
#: cuantificó un tipo nuevo `I` en vez del `ι` declarado; en otra corrida los mismos pasos
#: salieron bien. Solo para los pasos cuyo hecho no tipó o no bastó, una llamada más con
#: lo que falló
OTRA_VEZ = """

OTRA VEZ, SOLO PARA ESTOS PASOS. Tu primer intento no sirvió; aquí va qué escribiste y por qué falló. Corrígelo con las mismas reglas: usa los nombres y los tipos declarados tal cual (no inventes tipos como `I` si ya está `ι`), y que la conclusión del hecho tenga la misma forma que "en_lean".
{fallos}"""

#: un resultado NUMERADO del documento o de otro: «Theorem A», «Lema 4.3», «Prop. 10.6»,
#: «Cor 6.5», «[AB, Thm 8.6]». Un nombre sin número («Arzelà–Ascoli», «el lema de
#: Selberg») no lo es: es un hecho estándar, y se lista para comprobarlo
_NUMERADO = re.compile(
    r"\b(?:teorema|theorem|thm|lema|lemma|lem|proposici[oó]n|proposition|prop|corolario|"
    r"corollary|cor|claim|afirmaci[oó]n|fact|observation|observaci[oó]n|remark|exercise|"
    r"ejercicio|satz|lemme|th[ée]or[èe]me)\.?[\s~]*\(?(?:\d+(?:\.\d+)*|[A-Z](?![a-z]))",
    re.IGNORECASE)
_IDENT = re.compile(r"[^\W\d][\w'.₀-₉]*")
_ESTADOS_HUECO = ("no_decidido", "no_se_sigue_de_lo_citado")


def es_enlace(c_id: str) -> bool:
    return str(c_id or "").startswith(PREFIJO)


#: la fuente de una cita que la formalización trae y el texto no nombra
PUESTO = "resultado que puso el sistema"


def es_hecho(c_id: str, fuente: str) -> bool:
    """¿Lo escribió el sistema desde el texto (un hecho de enlace, o un «hecho del texto» o
    «hecho estándar» de la formalización), y no es un resultado que la prueba cite?"""
    return es_enlace(c_id) or " ".join((fuente or "").split()).lower().startswith(
        ("hecho del texto", "hecho estándar", "hecho estandar", PUESTO))


_FAMILIA = (r"(?:teorema|theorem|thm|lema|lemma|lem|proposici[oó]n|proposition|prop|corolario|"
            r"corollary|cor|definici[oó]n|definition|def|observaci[oó]n|observation|remark|"
            r"nota|ejemplo|example|ejercicio|exercise|secci[oó]n|section|ecuaci[oó]n|equation|eq)")
#: lo que NO cambia al traducir el nombre de un resultado: «4.3», «[12», y el número o la
#: letra que lleva detrás de «Teorema»
_DECIMAL = re.compile(r"\d+(?:\.\d+)+")
_REFERENCIA = re.compile(r"\[\s*([A-Z]*\d+|[A-Z][A-Za-z+]*\d*)(?=[\],;:\s])")
#: el punto, solo detrás de una abreviatura («Thm. A»): en «a theorem. A set» no es «Teorema A»
_ETIQUETA = re.compile(r"\b(?i:(?:thm|lem|prop|cor|def|eq)s?\.|%ss?)[\s~]*\(?"
                       r"(\d+(?!\d|\.\d)|[A-Z](?!\w|\.\w))" % _FAMILIA)
#: «por el teorema anterior», «the lemma above»: cita sin número
_EL_DE_ANTES = re.compile(
    r"\b(?:previous|preceding|above|foregoing|last|anterior(?:es)?|previ[oa]s?|precedente)\W+"
    r"(?:\w+\W+){0,2}?(?:%(f)s|result|resultado)|\b(?:%(f)s|result|resultado)s?\W+"
    r"(?:\w+\W+){0,2}?(?:above|anterior(?:es)?|previ[oa]s?|precedente)" % {"f": _FAMILIA}, re.I)


def la_nombra(fuente: str, texto: str) -> Optional[bool]:
    """¿El texto nombra el resultado que la formalización dice que cita? Se mira lo que no
    cambia de un idioma a otro (el texto puede estar en inglés y la fuente en español): sus
    números, su referencia y la letra de «Teorema A». None si no hay con qué saberlo
    («teorema chino del resto») o si el texto dice «el lema anterior»: entonces no se acusa."""
    texto, hay = texto or "", []
    for x in _DECIMAL.findall(fuente or ""):
        hay.append(re.search(r"(?<![\d.])%s(?![\d])" % re.escape(x), texto) is not None)
    for x in _REFERENCIA.findall(fuente or ""):
        hay.append(re.search(r"\[[^\]]*(?<!\w)%s(?!\w)" % re.escape(x), texto) is not None)
    for x in _ETIQUETA.findall(fuente or ""):
        hay.append(any(y == x for y in _ETIQUETA.findall(texto)))
    if not hay or not texto.strip():
        return None
    if any(hay):
        return True
    return None if _EL_DE_ANTES.search(texto) else False


def citas_que_el_texto_no_nombra(f: Formal, texto: str) -> list:
    """UNA CITA QUE LA PERSONA NO HIZO (19-12-2026): la formalización trae un «Teorema 4.4»
    que el texto de la prueba no nombra. Es una hipótesis que puso el sistema, no un
    resultado citado: se dice en su fuente, y desde ahí cuenta como los demás hechos que
    escribió (`es_hecho`). Medido: 2 de las 158 citas grabadas. Devuelve los ids."""
    cambiadas = []
    for k, (c_id, prop, fuente) in enumerate(f.citados):
        if not es_hecho(c_id, fuente) and la_nombra(fuente, texto) is False:
            f.citados[k] = (c_id, prop, "%s: %s, que tu texto no nombra"
                            % (PUESTO, " ".join((fuente or "").split())))
            cambiadas.append(c_id)
    return cambiadas


def hechos_con_objetos_de_pasos(f: Formal) -> list:
    """Los «hechos» de la formalización que nombran un objeto que introduce un PASO no
    tipan en la base, que va delante de todo: con la Proposición 3.2, «cancelacion» nombraba
    la `u` que define p2 y se quedaba fuera. Se reescriben como `generalizar`, con la
    definición de esos objetos como hipótesis. Los resultados CITADOS no se tocan: tienen
    que ser generales, y si no tipan se dejan fuera con su aviso. Devuelve los ids."""
    cambiados = []
    for k, (c_id, prop, fuente) in enumerate(f.citados):
        if es_enlace(c_id) or not es_hecho(c_id, fuente):
            continue
        nuevo, objs = generalizar(f, prop)
        if objs:
            f.citados[k] = (c_id, nuevo, "%s [sobre %s tal como los definen sus pasos]"
                            % (fuente, ", ".join(objs)))
            cambiados.append(c_id)
    return cambiados


_PROFUNDIDAD = {"(": 1, "[": 1, "{": 1, "⟨": 1, "⦃": 1,
                ")": -1, "]": -1, "}": -1, "⟩": -1, "⦄": -1}


def _coma_de_primer_nivel(s: str) -> int:
    prof = 0
    for k, ch in enumerate(s):
        prof += _PROFUNDIDAD.get(ch, 0)
        if ch == "," and prof == 0:
            return k
    return -1


def conclusion_de(prop: str) -> str:
    """Lo que concluye `∀ …, A → B → C` (C), quitando ligaduras y premisas de primer nivel."""
    s = _sin_parentesis((prop or "").strip())
    while True:
        while s.startswith("∀"):
            k = _coma_de_primer_nivel(s)
            if k < 0:
                return s
            s = _sin_parentesis(s[k + 1:].strip())
        prof, corte = 0, -1
        for i, ch in enumerate(s):
            prof += _PROFUNDIDAD.get(ch, 0)
            if ch == "→" and prof == 0:
                corte = i
        if corte < 0:
            return s
        s = _sin_parentesis(s[corte + 1:].strip())


def es_comparacion(s: str) -> bool:
    """¿Es una relación entre números (≤ < ≥ > = ≠) y no una de conjuntos o de topología?"""
    if re.search(r"[⊆⊂∈∉∩∪]|\bclosure\b|\bIs[A-Z]\w*|\bSet\.", s or ""):
        return False
    return bool(re.search(r"[≤<≥>≠]|(?<![:≠<>=])=(?![>=])", s or ""))


def tiene_hipotesis(prop: str) -> bool:
    """¿Es `∀ …, A → B` con una hipótesis de verdad? (el guardián del camino, 28-11-2026:
    buscar «→» en cualquier sitio dejaba pasar `∀ (f : Punto → ℝ), Continuo f`, cuya
    flecha es del TIPO de f). Cuenta la flecha del cuerpo, fuera de paréntesis, y la
    ligadura con condición (`∀ x ∈ S, …`, `∀ ε > 0, …`), que es una hipótesis."""
    s = _sin_parentesis((prop or "").strip())
    while s.startswith("∀"):
        k = _coma_de_primer_nivel(s)
        if k < 0:
            return False
        cabeza, s = s[1:k], _sin_parentesis(s[k + 1:])
        sin_tipos = re.sub(r"\([^()]*\)|\{[^{}]*\}|\[[^\[\]]*\]|⦃[^⦃⦄]*⦄", " ", cabeza)
        if re.search(r"[∈∉⊆⊂<>≤≥≠]", sin_tipos):
            return True
    prof = 0
    for ch in s:
        prof += _PROFUNDIDAD.get(ch, 0)
        if ch == "→" and prof == 0:
            return True
    return False


def numerado(texto: str) -> bool:
    """¿`texto` nombra un resultado numerado?"""
    t = texto or ""
    return any(not m.group(0)[-1].isalpha() or m.group(0)[-1].isupper()
               for m in _NUMERADO.finditer(t))


def _abstractas(f: Formal) -> set:
    return {v.nombre for v in f.abstractos if not v.nombre.startswith("inst_nle_")}


#: lo que devuelve una función abstracta que hace de un hecho «aritmética disfrazada»
_NUMEROS = re.compile(r"(?:ℝ|ℕ|ℤ|ℚ|ℂ|ENNReal|NNReal|ℝ≥0∞?|Real|Nat|Int|Rat|Complex)\s*$")


def predicados(f: Formal) -> set:
    """Las nociones abstractas que NO devuelven un número —propiedades (`… → Prop`) o
    construcciones (`Set P → Set P`, una bola métrica)—: un hecho de enlace tiene que
    relacionar alguna. Con solo funciones abstractas a ℝ, `∀ Y, m Y ≥ 0 → m Y ^ 2 ≥ m Y`
    es aritmética real falsa (m Y = 1/2) disfrazada de hecho del texto. (28-11-2026,
    noche: solo con propiedades se rechazaba «toda bola métrica está en un compacto
    de U», que habla de `Bola` y `U`, construcciones y no números.)"""
    return {v.nombre for v in f.abstractos if not v.nombre.startswith("inst_nle_")
            and not re.match(r"^\s*(?:Type|Sort)\b", v.tipo or "")
            and not _NUMEROS.search(v.tipo or "")}



def objetos_desde(f: Formal, paso: str) -> set:
    """Los objetos que introduce `paso` (o el paso del que es razón, «p6.r1» → p6) y los
    pasos de detrás. Un hecho para ese paso no puede hablar de ellos: todavía no existen
    (29-11-2026, la Prop. 3.2: el hecho de «existe H0 con sup h(x0) ≤ H0» nombraba H0 y
    `generalizar` lo cuantificaba con la definición del propio paso como hipótesis: un
    hecho circular, que no podía unir nada)."""
    if paso == "pegamento":
        return set()
    ids = list(f.pasos)
    base = paso.partition(".r")[0]
    if base not in ids:
        return set()
    return {v.nombre for pid in ids[ids.index(base):] for v in f.pasos[pid].nuevas}


def _objetos(f: Formal) -> list:
    """Las variables del enunciado y los objetos que introducen los pasos, en el orden
    en que se declaran: [(nombre, tipo)]."""
    out, vistos = [], set()
    for v in list(f.variables) + [v for pf in f.pasos.values() for v in pf.nuevas]:
        if v.nombre not in vistos:
            vistos.add(v.nombre)
            out.append((v.nombre, v.tipo))
    return out


def habla_de_abstractos(f: Formal, prop: str) -> bool:
    """¿`prop` usa una noción abstracta, o habla de un objeto de tipo abstracto? (Con Haiku,
    «Ω es conexo» salió `IsConnected Ω`: ninguna noción abstracta, pero Ω : Set Punto y
    Punto lo es; lo que une el paso con «Ω es una componente» no lo sabe Mathlib.)"""
    abstractas = _abstractas(f)
    ids = set(_IDENT.findall(prop or ""))
    if ids & abstractas:
        return True
    tipos = dict(_objetos(f))
    return any(set(_IDENT.findall(tipos[i])) & abstractas for i in ids if i in tipos)


def ligadas(prop: str) -> set:
    """Los nombres que liga `prop` con ∀, ∃, ∃!, λ, fun o {x | …}, estén donde estén."""
    out = set()
    for m in re.finditer(r"(?:∀|∃!?|λ|\bfun\b)\s*(.*?)(?:,|=>|↦)", prop or ""):
        for trozo in re.split(r"[()\[\]{}⦃⦄]", m.group(1)):
            cabeza = re.split(r"[:∈∉<>≤≥≠⊆⊂]", trozo, maxsplit=1)[0]
            out |= set(re.findall(r"[^\W\d][\w'₀-₉]*", cabeza))
    for m in re.finditer(r"\{\s*([^\W\d][\w'₀-₉]*)\s*(?::[^|}]*)?\|", prop or ""):
        out.add(m.group(1))
    return out


def generalizar(f: Formal, prop: str) -> tuple:
    """LOS OBJETOS QUE INTRODUCE UN PASO, CON SU DEFINICIÓN (28-11-2026, corregido esa
    noche). Un hecho escrito para los objetos de la prueba no tipa en la base si nombra un
    objeto que introduce un PASO (la `u` que define p2 no existe todavía delante de todo).
    La primera versión cuantificaba esos objetos —y también las variables del enunciado— a
    secas, y eso fabricaba leyes FALSAS: con la Proposición 3.2 del paper, «para CUALQUIER
    u, h = 1 + M + u es armónica», cuando el texto lo dice de u = v (el
    usuario lo vio en el informe; el revisor matemático ya lo había avisado con el Lema
    3.3). Ahora:
      · las variables y las hipótesis del enunciado NO se cuantifican: van delante de las
        citas en la base, así que el hecho habla de ELLAS, como el texto;
      · los objetos de un paso se cuantifican JUNTO CON LA PROPIEDAD QUE LOS DEFINE, como
        hipótesis (`∀ (u …) (h …), u = v ∧ … → …`): el hecho dice lo mismo que dice el
        texto de esos objetos, ni más ni menos, y Lean lo particulariza con ellos.
    Devuelve (proposición, objetos cuantificados)."""
    # cada objeto de un paso, con el paso que lo introduce (en el orden de la prueba)
    de_paso, orden_pasos = {}, []
    for pid, pf in f.pasos.items():
        for v in pf.nuevas:
            if v.nombre not in de_paso and not re.match(r"^\s*(?:Type|Sort)\b", v.tipo or ""):
                de_paso[v.nombre] = pid
                if pid not in orden_pasos:
                    orden_pasos.append(pid)
    libres = (set(_IDENT.findall(prop or "")) & set(de_paso)) - ligadas(prop)
    pasos = {de_paso[n] for n in libres}
    cambio = True
    while cambio:   # lo que nombran sus tipos y sus definiciones también va (otro paso)
        cambio = False
        for pid in list(pasos):
            pf = f.pasos[pid]
            texto = " ".join([pf.prop or ""] + [v.tipo for v in pf.nuevas])
            for n in (set(_IDENT.findall(texto)) & set(de_paso)) - ligadas(pf.prop or ""):
                if de_paso[n] not in pasos:
                    pasos.add(de_paso[n])
                    cambio = True
    if not pasos:
        return prop, []
    cabeza, cuantificados = [], []
    for pid in orden_pasos:
        if pid not in pasos:
            continue
        pf = f.pasos[pid]
        vs = [v for v in pf.nuevas if de_paso.get(v.nombre) == pid]
        cabeza.append("∀ %s, %s" % (" ".join("(%s : %s)" % (v.nombre, v.tipo) for v in vs),
                                    "(%s) → " % pf.prop if (pf.prop or "").strip() else ""))
        cuantificados += [v.nombre for v in vs]
    return "".join(cabeza) + prop, cuantificados


def _prop_de(f: Formal, pid: str) -> str:
    if pid == "pegamento":
        return f.conclusion or ""
    pf = f.pasos.get(pid)
    return (pf.prop if pf else "") or ""


def huecos(lect: Lectura, f: Formal, decisiones: dict) -> list:
    """Los pasos (y los hechos de sus razones, y el pegamento) que no se siguieron, que
    hablan de alguna noción abstracta y cuya razón no es un resultado numerado."""
    abstractas = _abstractas(f)
    if not abstractas:
        return []
    por_id = {p.id: p for p in lect.pasos}
    out = []
    for pid, d in decisiones.items():
        if d.estado not in _ESTADOS_HUECO:
            continue
        padre = por_id.get(pid.partition(".r")[0])
        if pid != "pegamento":
            if padre is None or padre.clase not in ("afirma", "casos", "obtiene", "sea",
                                                    "define"):
                continue
            if numerado(" ".join([padre.porque or ""] + list(padre.hechos or []))):
                continue                    # un hueco de cita: lo ve la persona
        if not habla_de_abstractos(f, _prop_de(f, pid)):
            continue                        # sobre lo que Mathlib tiene decide Lean
        out.append(pid)
    return out


def _delante(lect: Lectura, f: Formal, pid: str) -> list:
    from nucleo.revisor.formal import contexto, pegamento
    bs = pegamento(lect, f).binders if pid == "pegamento" else contexto(lect, f, pid, "maximo")
    return [b.ref or b.nombre for b in bs if b.rol in ("hip", "citado", "razon", "supuesto",
                                                      "prop_objeto", "externo")]


def datos_para_el_prompt(lect: Lectura, f: Formal, ids: list, texto: str) -> str:
    por_id = {p.id: p for p in lect.pasos}
    hs = []
    for pid in ids:
        p = por_id.get(pid.partition(".r")[0])
        if pid == "pegamento":
            frase, porque = "la conclusión del enunciado, desde los pasos", ""
        elif ".r" in pid and p is not None:
            k = int(pid.partition(".r")[2] or 1) - 1
            frase = "razón del paso %s: %s" % (p.id, (p.hechos or [""])[k]
                                               if k < len(p.hechos or []) else "")
            porque = p.porque
        else:
            frase, porque = ((p.cita or p.afirma) if p else ""), (p.porque if p else "")
        hs.append({"paso": pid, "frase": frase, "porque": porque,
                   "en_lean": _prop_de(f, pid), "delante": _delante(lect, f, pid)})
    d = {"texto": (texto or "")[:12000],
         "nociones": [{"nombre": v.nombre, "tipo": v.tipo} for v in f.abstractos
                      if not v.nombre.startswith("inst_nle_")],
         "variables": [{"nombre": v.nombre, "tipo": v.tipo} for v in f.variables],
         "objetos": [{"nombre": v.nombre, "tipo": v.tipo, "de": k}
                     for k, pf in f.pasos.items() for v in pf.nuevas],
         "hipotesis": [{"id": h, "prop": p} for h, p in f.hipotesis],
         "citados": [{"id": c, "prop": p, "fuente": fu} for c, p, fu in f.citados],
         "pasos": {k: pf.prop for k, pf in f.pasos.items() if pf.prop},
         "huecos": hs}
    return json.dumps(d, ensure_ascii=False, indent=0)


class Respuesta:
    """Lo que devolvió el modelo, ya filtrado por las guardas que no piden Lean."""

    def __init__(self, error: str = ""):
        self.error = error
        #: [(paso, id, prop, fuente, cita, en_el_texto)]
        self.enlaces: list = []
        #: [(paso, motivo)]
        self.rechazados: list = []
        #: lo que `aplicar` vio fallar, para la segunda vuelta: [(paso, prop)]
        self.no_tipan: list = []
        self.no_bastaron: list = []
        #: hechos que hablaban de los objetos que introduce el propio paso (o uno de
        #: detrás): la segunda vuelta puede escribirlos con ∃ (29-11-2026)
        self.propios: list = []


def _normal(s: str) -> str:
    return " ".join((s or "").split()).lower()


def leer_respuesta(respuesta: str, f: Formal, ids: list, texto: str) -> Respuesta:
    respuesta, _ = normalizar_letras(respuesta)
    d = _objeto(respuesta)
    if d is None:
        return Respuesta("El modelo no devolvió los hechos de enlace en JSON.")
    r = Respuesta()
    usados = ({c for c, _p, _f in f.citados} | {h for h, _p in f.hipotesis}
              | {v.nombre for v in f.abstractos} | {v.nombre for v in f.variables})
    hipotesis = {h for h, _p in f.hipotesis}
    por_paso: dict = {}
    texto_n = re.sub(r"\s", "", (texto or "").lower())
    for x in d.get("sin_enlace") or []:
        if isinstance(x, dict) and _plano(x.get("paso")) in ids:
            r.rechazados.append((_plano(x["paso"]), "el modelo: " + (_plano(x.get("motivo"))
                                                                    or "sin razón en el texto")))
    for x in d.get("enlaces") or []:
        if not isinstance(x, dict):
            continue
        paso, prop = _plano(x.get("paso")), _plano(x.get("prop"))
        fuente, cita = _plano(x.get("fuente")), _plano(x.get("cita"))
        if paso not in ids or not prop:
            continue
        if se_ejecuta([prop]):              # 28-12-2026: no es un hecho, y correría aquí
            r.rechazados.append((paso, "trae código que se ejecuta, y no se compila: %s" % prop[:160]))
            continue
        propios = (set(_IDENT.findall(prop)) & objetos_desde(f, paso)) - ligadas(prop)
        if propios:
            # LOS OBJETOS DEL PROPIO PASO (29-11-2026): todavía no existen delante de él;
            # la segunda vuelta puede escribir el hecho con ∃ (`fallos`)
            r.rechazados.append((paso, "habla de %s, que %s el propio paso o uno de "
                                       "detrás: %s" % (", ".join(sorted(propios)),
                                                       "introduce" if len(propios) == 1
                                                       else "introducen", prop[:160])))
            r.propios.append((paso, prop))
            continue
        prop, cuantificados = generalizar(f, prop)
        motivo = ""
        if por_paso.get(paso, 0) >= POR_PASO + (paso == "pegamento") or len(r.enlaces) >= MAXIMO:
            motivo = "más hechos de los que se admiten por paso"
        elif not tiene_hipotesis(prop):
            motivo = "no es una implicación con hipótesis"
        elif not _normal(fuente).startswith(("hecho del texto", "hecho estándar",
                                             "hecho estandar")):
            motivo = "su fuente no es un hecho del texto ni un hecho estándar"
        elif numerado(fuente) or numerado(cita):
            motivo = "es un resultado numerado: se usa la cita tal como se formalizó"
        elif not habla_de_abstractos(f, prop):
            motivo = "no habla de ninguna noción abstracta: eso lo decide Lean"
        elif not set(_IDENT.findall(prop)) & predicados(f) and es_comparacion(conclusion_de(prop)):
            # ARITMÉTICA DISFRAZADA: sin ninguna noción abstracta que no sea un número, una
            # conclusión numérica (`m Y ^ 2 ≥ m Y`) es aritmética que puede ser falsa. Una de
            # conjuntos o de topología sobre tipos abstractos («y ∈ closure Ω → y ∈ Ω») no lo
            # es (28-11-2026, noche: se rechazaba «las componentes son cerradas en U»).
            # SE QUEDA ESTRICTA (29-11-2026): se probó a dejar pasar los que relacionan DOS
            # nociones numéricas («E(v) ≤ M → u ≥ −M»), y la revisión adversarial mostró que
            # una premisa decorativa sobre otra noción («E Y ≤ 1 → m Y ^ 2 ≥ m Y») cuela la
            # misma aritmética falsa. Esas relaciones las da el DOCUMENTO: entran como sus
            # supuestos (la lectura las toma del contexto, regla 9), que la persona ve como
            # tales, y no como un hecho escrito por el sistema
            motivo = ("es una desigualdad o igualdad numérica sin ninguna noción abstracta que "
                      "no sea un número: eso lo decide Lean con lo que tiene delante")
        elif (set(_IDENT.findall(prop)) & hipotesis) - ligadas(prop):
            motivo = "usa una hipótesis de esta prueba como si fuera un objeto"
        # (un hecho de enlace PUEDE hablar de los objetos de la prueba: es lo que el texto
        # afirma de ELLOS. `citas_que_no_valen` es para los resultados citados, que tienen
        # que ser generales; generalizar un hecho de enlace fabricaba leyes falsas)
        if motivo:
            r.rechazados.append((paso, "%s: %s" % (motivo, prop[:160])))
            continue
        base_id = re.sub(r"\W", "_", _plano(x.get("id")) or "hecho")[:40] or "hecho"
        ident, k = PREFIJO + base_id, 2
        while ident in usados:
            ident, k = "%s%s_%d" % (PREFIJO, base_id, k), k + 1
        usados.add(ident)
        # sin espacios: del PDF salen «Ωbe» y «∆acts», y la cita del modelo los separa
        en_el_texto = bool(cita) and re.sub(r"\s", "", cita.lower()) in texto_n
        if _normal(fuente).startswith("hecho del texto") and not en_el_texto:
            # lo que dice «del texto» y no se encuentra en él, se dice en su fuente
            fuente += " [su cita no está tal cual en el texto]"
        if cuantificados:
            # se dice que habla de esos objetos TAL COMO LOS DEFINEN sus pasos
            fuente += (" [sobre %s tal como los definen sus pasos]" % ", ".join(cuantificados))
        por_paso[paso] = por_paso.get(paso, 0) + 1
        r.enlaces.append((paso, ident, prop, fuente, cita, en_el_texto))
    return r


async def pedir_enlaces(nucleo, lect: Lectura, f: Formal, ids: list, texto: str,
                        fallos: Optional[list] = None) -> tuple:
    """(Respuesta, gasto): una llamada, sin historial y con el gasto medido. `fallos`:
    [(paso, lo que se escribió, por qué no sirvió)] para la segunda vuelta."""
    from nucleo.llm.contador import gasto_de_la_consulta
    from nucleo.revisor.lectura import pedir_json
    otra_vez = OTRA_VEZ.format(fallos=json.dumps(
        [{"paso": p_, "escribiste": e_, "fallo": m_} for p_, e_, m_ in fallos],
        ensure_ascii=False, indent=0)) if fallos else ""
    p = PROMPT_ENLAZAR.format(datos=datos_para_el_prompt(lect, f, ids, texto),
                              otra_vez=otra_vez)
    with gasto_de_la_consulta() as gasto:
        try:
            r = await pedir_json(nucleo, p, SISTEMA_ENLAZAR,
                                 lambda c: leer_respuesta(c, f, ids, texto))
        except Exception as e:                                  # noqa: BLE001
            r = Respuesta("No se pudieron pedir los hechos de enlace: %s"
                          % " ".join(str(e).split())[:200])
    return r, gasto.a_dict()


def hay_modelo(nucleo) -> bool:
    """¿Hay un modelo de verdad con el que pedir los hechos? (los bancos van sin él)."""
    llm = getattr(nucleo, "_llm", None)
    if llm is None or not hasattr(llm, "generate"):
        return False
    prov = getattr(getattr(llm, "config", None), "provider", None)
    return str(getattr(prov, "value", prov) or "").lower() != "demo"


def _frase_del_hecho(fuente: str, prop: str) -> str:
    return "«%s» (%s)" % (fuente, prop[:120])


def lo_contrario_se_sigue(sesion, env, lect: Lectura, f: Formal, pid: str) -> bool:
    """¿Demuestra Lean la NEGACIÓN del paso con todo lo que el paso tiene delante (sin los
    hechos de enlace)? Entonces el paso choca con su contexto y ningún hecho puede unirlo
    con lo anterior: con «Tenso X» y «m X = 2», «m X > 3» es falso, y «todo tenso tiene
    m > 3» solo lo «daría» volviendo contradictorio lo de delante. Las tácticas lógicas
    de `se_contradice` no hacen aritmética, y `linarith` no particulariza un «para
    todo»: esta comprobación no necesita ninguna de las dos cosas."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Declaracion, declaracion, lean_id, pegamento
    if pid == "pegamento":
        d = pegamento(lect, f)
    else:
        d = declaracion(lect, f, pid, "maximo")
    dn = Declaracion(id=pid, nombre=lean_id(pid) + "_lo_contrario", binders=d.binders,
                     prop="¬ (%s)" % d.prop, contexto="maximo")
    r = sesion.comando(dec._cmd(dn.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return False
    r = sesion.comando(dec._cmd(dn.texto(dec._en_un_first(CONTRARIO)), LATIDOS_CONTRARIO),
                       env=env)
    return dec._limpia(r)


#: las tácticas de `lo_contrario_se_sigue`: aritmética y lógica proposicional, en UN
#: comando con pocos latidos. Con todas las locales, catorce pasos se comían el plazo de
#: la segunda pasada (Lema 3.3); con `_prueba` y su presupuesto entero, en el Lema 2.2
#: con `⨆` y `Real.log` cada paso gastaba ~25 s (28-11-2026). Lo que de verdad choca
#: («m X = 2» y «m X > 3») cierra en décimas
CONTRARIO = ("tauto", "intro h\nlinarith", "push_neg\nlinarith", "norm_num at *")
LATIDOS_CONTRARIO = 20000
#: el plazo de las comprobaciones de `aplicar`, aparte del de volver a decidir
TIEMPO_DE_LAS_GUARDAS = 120


def cierra_rapido(sesion, env, lect: Lectura, f: Formal, pid: str) -> tuple:
    """(declaración, táctica) si el paso cierra con los hechos delante usando las tácticas
    RÁPIDAS (repetir, las locales y la lógica, sin las arriesgadas); (None, "") si no.

    MEDIDO (28-11-2026, tmp/enlace_28/tiempos_27.log): de los ~620 s de decidir el Lema
    2.2, las arriesgadas probadas una a una se llevaron ~545 y todas las demás juntas ~33.
    Volver a decidir con la batería entera dejaba la segunda pasada en unos cinco pasos
    dentro de su plazo; lo que se sigue gracias a su hecho cerró siempre con `tauto` o
    `solve_by_elim`. Primero con lo que el paso cita y luego con todo lo anterior."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import declaracion, pegamento
    if pid == "pegamento":
        ds = [pegamento(lect, f)]
    else:
        ds = [declaracion(lect, f, pid, "citado"), declaracion(lect, f, pid, "maximo")]
    for d in ds:
        tacticas = [t for t in tuple(dec.REPETICION) + tuple(dec.locales_para(d))
                    if t not in dec._ARRIESGADAS]
        t, _ = dec._prueba(sesion, env, d, tacticas)
        if t:
            return d, t
    return None, ""


def se_contradice(sesion, env, lect: Lectura, f: Formal) -> Optional[bool]:
    """¿Se contradice lo que la prueba tiene delante (la base, los pasos de primer nivel y
    los hechos de sus razones)? None si no se puede mirar.

    No basta `decidir._vacuidad_global`: sus tácticas (linarith, simp_all…) no
    particularizan un «para todo». Con «∀ Y, Tenso Y → m Y > 3» y las hipótesis «Tenso X»
    y «m X = 2», la contradicción pide usar el hecho en X; aquí van también las tácticas
    lógicas, que sí lo hacen."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Binder, Declaracion, lean_id, pegamento
    bs = list(pegamento(lect, f).binders)
    for p in lect.pasos:
        for i in range(1, len(p.hechos) + 1):
            hid = "%s.r%d" % (p.id, i)
            if f.pasos.get(hid) and f.pasos[hid].prop and hid not in f.no_tipan:
                bs.append(Binder(lean_id(hid, "c_"), f.pasos[hid].prop, "razon", hid))
    dv = Declaracion(id="todo", nombre="todo_vacuo_enlace", binders=bs, prop="False")
    r = sesion.comando(dec._cmd(dv.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return None
    t, _ = dec._prueba(sesion, env, dv, dec.VACUIDAD + dec.locales_para(dv))
    return bool(t)


def aplicar(sesion, env, lect: Lectura, f: Formal, decisiones: dict, r: Respuesta,
            ids: list, limite: Optional[float] = None) -> list:
    """Mete en la base lo aceptado que tipa, comprueba que no vuelve contradictorio lo
    de delante y decide otra vez los huecos. Devuelve los ids que pasaron a seguirse."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Declaracion, pegamento
    antes = list(f.citados)
    aceptados = []
    # LAS GUARDAS CON SU PLAZO (el guardián del camino, 28-11-2026): cada comprobación es
    # un comando de Lean, y en el disco USB cuesta segundos. Lo que no llega a mirarse no
    # entra. Volver a decidir tiene su plazo aparte, que empieza al acabar las guardas
    guardas = time.time() + TIEMPO_DE_LAS_GUARDAS
    chocan, mirados = set(), set()
    for paso in dict.fromkeys(e[0] for e in r.enlaces):
        if time.time() > guardas:
            break
        mirados.add(paso)
        if lo_contrario_se_sigue(sesion, env, lect, f, paso):
            chocan.add(paso)
    for paso, ident, prop, fuente, cita, en_el_texto in r.enlaces:
        if paso not in mirados or time.time() > guardas:
            r.rechazados.append((paso, "no hubo tiempo de comprobarlo en Lean: %s" % prop[:160]))
            continue
        if paso in chocan:
            r.rechazados.append((paso, "Lean demuestra lo contrario del paso con lo que tiene "
                                       "delante: ningún hecho puede unirlo, %s" % prop[:160]))
            continue
        f.citados.append((ident, prop, "enlace de %s · %s" % (paso, fuente)))
        if dec._base_tipa(sesion, env, f):
            aceptados.append((paso, ident, prop, fuente, cita, en_el_texto))
        else:
            f.citados.pop()
            r.rechazados.append((paso, "no se pudo escribir en Lean: %s" % prop[:160]))
            r.no_tipan.append((paso, prop))
    if not aceptados:
        return []
    # LO QUE ENTRA NO PUEDE CONTRADECIR LO DE DELANTE: con los hechos, Lean tiene que
    # poder mirarlo y no encontrar una contradicción (de ahí se seguiría cualquier paso,
    # y el enunciado saldría «verdadero» aunque fuera falso). Si no, no entra ninguno
    contradice = se_contradice(sesion, env, lect, f)
    if contradice is not False:
        f.citados = antes
        motivo = ("con los demás hechos, lo de delante se contradice" if contradice else
                  "no se pudo comprobar que no contradiga lo de delante")
        for paso, _i, prop, _fu, _c, _t in aceptados:
            r.rechazados.append((paso, "%s: %s" % (motivo, prop[:160])))
        return []
    f.enlaces = list(f.enlaces or []) + [
        {"paso": paso, "id": ident, "prop": prop, "fuente": fuente, "cita": cita,
         "en_el_texto": en_el_texto}
        for paso, ident, prop, fuente, cita, en_el_texto in aceptados]
    propios: dict = {}
    for e in f.enlaces:
        propios.setdefault(e["paso"], []).append(e["id"])
    por_id = {p.id: p for p in lect.pasos}
    ganados = []
    limite = limite or (time.time() + TIEMPO_DEL_ENLACE)
    # SOLO LO QUE PUEDE CAMBIAR: lo que tiene un hecho suyo, el pegamento, y lo refutado
    # «de lo citado» (su refutación tiene que valer con los hechos delante, que es el
    # contexto en que se compone la prueba). Lo que tiene un paso delante no depende de
    # cómo se decidió ese paso, así que lo demás daría lo mismo (y cada intento cuesta
    # segundos de Lean en el disco USB)
    ids = [pid for pid in ids if pid in propios or pid == "pegamento"
           or decisiones[pid].estado == "no_se_sigue_de_lo_citado"]
    for pid in ids:
        if time.time() > limite:
            break
        if por_id.get(pid) is not None and por_id[pid].clase in ("obtiene", "sea", "define"):
            nueva = (dec._decidir_define if por_id[pid].clase == "define" else
                     dec._decidir_obtiene)(sesion, env, lect, f, pid)
        else:
            d_rapida, t_rapida = cierra_rapido(sesion, env, lect, f, pid)
            if t_rapida:
                nueva = dec.Decision(id=pid, estado="se_sigue", tactica=t_rapida,
                                     declaracion=asdict(d_rapida))
            elif decisiones[pid].estado != "no_se_sigue_de_lo_citado":
                continue            # sin cerrar y sin nada que corregir: queda como estaba
            elif pid == "pegamento":
                pg = pegamento(lect, f)
                pg_max = Declaracion(id="pegamento", nombre="pegamento_max",
                                     binders=pg.binders, prop=pg.prop, contexto="maximo")
                nueva = dec.decidir_afirmacion(sesion, env, lect, f, "pegamento", pg, pg_max)
            else:
                nueva = dec.decidir_afirmacion(sesion, env, lect, f, pid)
        if nueva.estado in dec.BIEN + ("trivial",):
            suyos = propios.get(pid, [])
            nueva.estado = "se_sigue_con_enlace"
            # solo los suyos: Lean no dice cuáles de la base usó (el guardián del camino)
            nueva.extra = list(suyos)
            hechos = [e for e in f.enlaces if e["id"] in suyos]
            if hechos:
                nueva.nota = ("Se sigue con %s que el sistema escribió desde el texto para "
                              "unirlo con lo anterior: %s. Lean no comprueba ese hecho: "
                              "compruébalo tú."
                              % ("un hecho" if len(hechos) == 1 else "%d hechos" % len(hechos),
                                 "; ".join(_frase_del_hecho(e["fuente"], e["prop"])
                                           for e in hechos)))
            else:
                uno = len(f.enlaces) == 1
                nueva.nota = ("Se sigue con lo que tiene delante, que incluye %s que el "
                              "sistema escribió para unir otros pasos; Lean no dice si %s, "
                              "y no %s comprueba."
                              % ("un hecho" if uno else "%d hechos" % len(f.enlaces),
                                 "lo usó" if uno else "usó alguno", "lo" if uno else "los"))
            decisiones[pid] = nueva
            ganados.append(pid)
        elif nueva.estado != decisiones[pid].estado or nueva.estado == "no_se_sigue_de_lo_citado":
            # con los hechos delante ya no vale lo de antes: lo que cuenta es el contexto
            # con el que se compone la prueba entera
            decisiones[pid] = nueva
    nuevos = {ident for _p, ident, *_r in aceptados}
    r.no_bastaron = [(e["paso"], e["prop"]) for e in f.enlaces if e["id"] in nuevos
                     and e["paso"] in ids and e["paso"] not in ganados]
    return ganados


def fallos(r: Respuesta, decisiones: dict) -> list:
    """Lo que la segunda vuelta puede corregir: [(paso, lo escrito, por qué falló)], solo
    de los pasos que siguen sin seguirse. Lo rechazado por las demás guardas (numerado,
    contradictorio, lo contrario se sigue, sin razón según el modelo) NO vuelve."""
    from nucleo.revisor import decidir as dec
    vale = dec.BIEN + ("trivial",)
    out = [(p, prop, "no tipa en Lean: usa solo los nombres y los tipos declarados")
           for p, prop in r.no_tipan]
    out += [(p, prop, "Lean lo tuvo delante y no cerró el paso con él: su conclusión no da lo "
                      "que dice el paso tal como está en \"en_lean\", o pide una hipótesis que "
                      "no está delante") for p, prop in r.no_bastaron]
    out += [(p, prop, "habla de los objetos que el propio paso introduce, que todavía no "
                      "existen delante de él: escribe el hecho con ∃ para ellos («existe H "
                      "con …»), a partir de lo que sí está delante")
            for p, prop in getattr(r, "propios", [])]
    return [x for x in out if decisiones.get(x[0]) is not None
            and decisiones[x[0]].estado not in vale]
