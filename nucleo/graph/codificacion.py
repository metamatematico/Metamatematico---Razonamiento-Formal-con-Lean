# -*- coding: utf-8 -*-
"""La codificación del grafo hacia Lean y la decodificación de Lean hacia el grafo.

LAS DOS FLECHAS
---------------
    codificar     un nodo  →  las constantes de Lean que lo denotan (sus anclas)
    decodificar   lo que Lean dice que usó un fichero  →  nodos del grafo

La primera ya existía: cada concepto con denotación lleva sus anclas en
`data/teorias.json`, y `lake build` las certifica. La segunda no. Lo que el
alumno veía del grafo —el paso «qué activó el grafo»— salía de las PALABRAS de
su consulta, antes de que Lean corriera, y nadie lo corregía con lo que Lean
aceptó después. Medido el 10-11-2026 leyendo el texto de 162 pruebas
verificadas: de 463 conceptos enseñados, el código verificado confirmaba 129,
y en 50 de 141 no había ninguno en común.

QUIÉN LEE EL LEAN: LEAN
-----------------------
No se lee el texto del código. Una orden al final del fichero
(`nucleo/lean/constantes_usadas.py`) le pide a Lean, de cada declaración que
el fichero dejó en el entorno, las constantes de su enunciado y las de su
prueba ya elaborada; y de cada teorema de Mathlib que la prueba usa, las
constantes de SU enunciado. Así entra lo que la notación esconde y lo que
`simp` o `exact?` usaron por dentro.

LAS DOS REGLAS, Y LAS DOS SON EXACTAS
-------------------------------------
  1. Una constante que es ancla de un nodo enciende ese nodo.
  2. Un teorema de Mathlib usado en la prueba enciende los nodos cuyas anclas
     aparecen en su enunciado. Es la definición de fibra de `teorias.json`
     —«teoremas cuyo enunciado menciona el ancla»—, calculada por Lean en el
     momento y no leída de una tabla.

No hay tercera regla: no se expande al espacio de nombres (`Subgroup.index` no
enciende nada por llamarse así) ni se adivina por palabras. Lo que ningún nodo
nombra se dice —«fuera del grafo»— y es la cola de curación.

LO QUE NO ENCIENDE NADA, Y POR QUÉ
----------------------------------
  · Los tipos portadores (`Real`, `Nat`…): dicen dónde viven los números y
    salen en casi todo. Con ellos, 145 de 150 estados se etiquetaban solo con
    el tipo de número (`nucleo/lazo/phi.py`). Se enseñan aparte: «vive en».
  · La maquinaria: instancias de clases, proyecciones de notación (`+`, `≤`),
    lógica (`Eq`, `And`) y los lemas internos de las tácticas
    (`Mathlib.Tactic.Ring.*`). Un `ring` sobre ℕ usa lemas que mencionan
    `CommSemiring`; decir por eso que la prueba «habla de anillos» sería
    contarle al alumno cómo está hecha la táctica, no su prueba.

LA GARANTÍA
-----------
`decodificar(codificar(c))` contiene a `c` para todo nodo con denotación
(`ida_y_vuelta`, en pytest). Y pasando por Lean:
`python -m scripts.lo_que_lean_uso --ida-y-vuelta` declara cada ancla en un
fichero, lo compila, y comprueba que lo que Lean devuelve decodifica al nodo.
Los nodos sin denotación no pueden encenderse desde Lean, y se dice.
"""
from __future__ import annotations

import collections
import functools
import io
import json
import os
import re
import time
from typing import Iterable, Optional

from nucleo.lazo.phi import PORTADORES

#: Lógica y contenedores: de qué está hecho cualquier enunciado, no de qué habla.
LOGICA = frozenset({
    "Eq", "HEq", "Ne", "True", "False", "And", "Or", "Not", "Iff", "Exists",
    "id", "Function.comp", "Subtype", "Sigma", "PSigma", "Prod", "PProd",
    "Unit", "PUnit", "Bool", "Decidable", "DecidableEq", "DecidablePred",
    "ite", "dite", "cond", "Nonempty", "Inhabited", "Option", "outParam",
    "optParam", "autoParam", "Sort", "Type", "letFun", "sorryAx", "Coe",
    "CoeTC", "CoeFun", "CoeSort", "Fin", "Nat.succ", "Nat.zero", "Nat.cast",
    "Int.cast", "Rat.cast", "Nat.rawCast", "Int.rawCast", "NatCast",
    "IntCast", "OfNat", "OfScientific", "Function.const", "Nat.add",
    "Nat.mul", "Nat.sub", "Nat.pow", "Nat.ble", "Nat.blt", "Nat.beq",
    "Nat.decEq", "Nat.decLe", "Nat.decLt", "Int.ofNat", "Int.negSucc",
    "instDecidableEqNat", "List", "Array", "String", "Char",
})

#: Dónde viven los lemas internos de las tácticas y del propio Lean.
_DE_TACTICAS = ("Mathlib.Tactic.", "Mathlib.Meta.", "Mathlib.Util.", "Lean.",
                "Std.", "Aesop.", "Linarith.", "Polyrith.", "Omega.", "Qq.",
                "Int.Linear.", "Nat.Linear.", "Nat.Simproc.", "Batteries.Tactic.",
                "Nat.Linarith.", "Int.Linarith.", "Mathlib.Order.Interval.",
                "Simp.", "Bool.", "Decidable.", "Classical.")

#: Cómo escribe Lean los símbolos: `a + b` es `HAdd.hAdd a b`.
NOTACION = frozenset({
    "HAdd.hAdd", "HSub.hSub", "HMul.hMul", "HDiv.hDiv", "HPow.hPow", "HMod.hMod",
    "HSMul.hSMul", "HVAdd.hVAdd", "Add.add", "Sub.sub", "Mul.mul", "Div.div",
    "Pow.pow", "SMul.smul", "Neg.neg", "Inv.inv", "Zero.zero", "One.one",
    "LE.le", "LT.lt", "GE.ge", "GT.gt", "OfNat.ofNat", "Membership.mem",
    "Dvd.dvd", "Max.max", "Min.min", "Abs.abs", "HasSubset.Subset",
    "Union.union", "Inter.inter", "SDiff.sdiff", "Insert.insert",
    "Singleton.singleton", "EmptyCollection.emptyCollection", "Top.top",
    "Bot.bot", "Sup.sup", "Inf.inf", "DFunLike.coe", "Subtype.val",
    "Exists.intro", "Eq.refl", "Eq.mpr", "Eq.mp", "Eq.symm", "Eq.trans",
})

#: Las clases de esa notación, y las que solo dan forma (`Coe`, `SetLike`).
CLASES_DE_NOTACION = frozenset({
    "Add", "Sub", "Mul", "Div", "Neg", "Inv", "Pow", "Mod", "HAdd", "HSub", "HMul",
    "HDiv", "HPow", "HMod", "SMul", "HSMul", "VAdd", "HVAdd", "Zero", "One", "LE",
    "LT", "Dvd", "Membership", "HasSubset", "HasSSubset", "Union", "Inter", "SDiff",
    "Insert", "Singleton", "EmptyCollection", "Max", "Min", "Top", "Bot", "Sup",
    "Inf", "FunLike", "DFunLike", "SetLike", "NeZero", "Nontrivial", "Unique",
    "Subsingleton", "IsEmpty",
})

#: Espacios de nombres de la lógica y de los contenedores.
_DE_LOGICA_NS = ("Eq.", "HEq.", "Ne.", "And.", "Or.", "Not.", "Iff.", "Exists.",
                 "True.", "False.", "Subtype.", "Sigma.", "PSigma.", "Prod.",
                 "PProd.", "Unit.", "PUnit.", "Option.", "Nonempty.", "Inhabited.",
                 "Acc.", "WellFounded.", "Quot.", "Squash.", "Function.const",
                 "OfNat.", "NatCast.", "IntCast.", "Fin.", "List.", "Array.")
#: Lo que Lean genera con cada tipo, y sueltos que no dicen nada.
_GENERADAS = frozenset({"casesOn", "recOn", "rec", "brecOn", "binductionOn", "below",
                        "noConfusion", "noConfusionType", "ndrec", "ndrecOn"})
_SUELTOS = frozenset({"rfl", "inferInstance", "cast", "absurd", "trivial", "flip",
                      "Int.negOfNat", "Int.subNatNat", "Int.toNat", "Nat.pred",
                      "instOfNat", "instOfNatNat", "GE.ge", "GT.gt", "Membership.mem",
                      "Set.Mem", "Set.instMembership", "Function.comp", "Function.id"})
#: `Nat.cast_zero`, `Int.cast_add`: cómo pasa `norm_num` de un tipo de número
#: a otro, no un paso de la prueba.
_DE_CONVERSION = re.compile(r"^(?:Nat|Int|Rat|Real|Complex|NNReal|ENNReal)\.cast_\w+$")

_PRIVADO = re.compile(r"^_private\..*?\.0\.")
_EJEMPLO = re.compile(r"^_nle_ejemplo_(\d+)$")
_GENERADO = re.compile(r"^(?:match|proof|eq|unsafe|sunfold|unary|mutual)_?\d*$")
#: una instancia o una coerción a la clase madre, por su nombre
_DE_INSTANCIA = re.compile(r"(?:^|\.)(?:inst[A-Z_]\w*|to[A-Z]\w*)$")


# ═══════════════════════════════════════════════════════════════════════════
# CODIFICAR: el nodo y sus anclas
# ═══════════════════════════════════════════════════════════════════════════
@functools.lru_cache(maxsize=1)
def _anclas() -> dict:
    from nucleo.graph.teorias import _datos
    fuera = {}
    for c, v in ((_datos().get("por_concepto") or {}).items()):
        # `es: falta` es un ancla que el Mathlib fijado todavía no trae
        # (`ProbabilityTheory.IsBrownianReal`): con ella Lean no puede decir
        # nada, así que no cuenta como denotación.
        nombres = [a.get("nombre", "") for a in v.get("anclas", [])
                   if a.get("nombre") and a.get("es") != "falta"]
        if nombres:
            fuera[c] = nombres
    return fuera


def anclas_que_faltan() -> dict:
    """nodo → anclas declaradas que el Mathlib fijado no trae todavía."""
    from nucleo.graph.teorias import _datos
    fuera = {}
    for c, v in ((_datos().get("por_concepto") or {}).items()):
        faltan = [a.get("nombre", "") for a in v.get("anclas", [])
                  if a.get("nombre") and a.get("es") == "falta"]
        if faltan:
            fuera[c] = faltan
    return fuera


def codificar(concepto: str) -> list:
    """Las constantes de Lean que denotan `concepto`; [] si no tiene denotación."""
    return list(_anclas().get(concepto, []))


def conceptos_denotados() -> list:
    """Los nodos que tienen al menos un ancla: los únicos que Lean puede encender."""
    return sorted(_anclas())


@functools.lru_cache(maxsize=1)
def tabla() -> dict:
    """ancla → los nodos que denota. Es `codificar` leída al revés."""
    inversa = collections.defaultdict(set)
    for c, nombres in _anclas().items():
        for n in nombres:
            inversa[n].add(c)
    return {n: frozenset(cs) for n, cs in inversa.items()}


def anclas_compartidas() -> dict:
    """Las anclas que denotan más de un nodo: ahí Lean no distingue entre ellos."""
    return {n: sorted(cs) for n, cs in tabla().items() if len(cs) > 1}


def ida_y_vuelta() -> list:
    """Los nodos para los que decodificar(codificar(nodo)) NO devuelve el nodo.
    Tiene que salir vacía."""
    t = tabla()
    return [c for c in conceptos_denotados()
            if not all(c in t.get(a, ()) for a in codificar(c))]


# ═══════════════════════════════════════════════════════════════════════════
# DECODIFICAR: de lo que Lean dijo a los nodos
# ═══════════════════════════════════════════════════════════════════════════
def nombre_visible(declaracion: str) -> str:
    """El nombre que el alumno escribió: sin el prefijo de `private` y con los
    `example` dichos como tales."""
    n = _PRIVADO.sub("", declaracion or "")
    m = _EJEMPLO.match(n)
    return "ejemplo %s" % m.group(1) if m else n


def _auxiliar(declaracion: str) -> bool:
    """¿La generó Lean (un `_proof_1`, un `match_1`) y no quien escribió?"""
    n = _PRIVADO.sub("", declaracion or "")
    if _EJEMPLO.match(n):
        return False
    return any(p.startswith("_") or _GENERADO.match(p) for p in n.split("."))


def _de_tacticas(nombre: str) -> bool:
    return nombre.startswith(_DE_TACTICAS)


def _de_logica(nombre: str) -> bool:
    """Lógica, notación o interior de una táctica: no es de qué habla nada."""
    return (nombre in LOGICA or nombre in NOTACION or nombre in CLASES_DE_NOTACION
            or nombre in _SUELTOS or nombre.startswith(_DE_LOGICA_NS)
            or nombre.rsplit(".", 1)[-1] in _GENERADAS
            or bool(_DE_CONVERSION.match(nombre)) or _de_tacticas(nombre))


def _lema_de_pura_logica(enunciado: Iterable) -> bool:
    """`congrArg`, `eq_self`, `and_true`: su enunciado solo menciona lógica,
    notación e instancias. Un tipo de número lo saca de aquí: `Nat.add_comm`
    es aritmética, y se le dice al alumno aunque ningún nodo lo nombre."""
    return all(_de_logica(x) or bool(_DE_INSTANCIA.search(x)) for x in enunciado)


def _cierre(semillas: Iterable, declaraciones: dict, de_la_prueba: bool) -> set:
    """Las constantes a las que se llega desde `semillas` desplegando las
    declaraciones del propio fichero: un `def` local del enunciado cuenta por
    lo que dice, y un `_proof_1` de la prueba por lo que usa."""
    vistas, fuera, cola = set(), set(), list(semillas)
    while cola:
        c = cola.pop()
        if c in vistas:
            continue
        vistas.add(c)
        d = declaraciones.get(c)
        if d is None:
            fuera.add(c)
            continue
        cola.extend(d.get("enunciado", []))
        if de_la_prueba or d.get("clase") != "T":
            cola.extend(d.get("prueba", []))
    return fuera


def decodificar(crudo: Optional[dict], solo: Optional[Iterable[str]] = None) -> dict:
    """De lo que Lean dijo (`constantes_usadas.leer`) a los nodos del grafo.

    `solo`, si se da, son los nombres de las declaraciones que SIEMBRAN: las
    demás del fichero no aportan nada propio, pero se siguen desplegando (sus
    auxiliares `_proof_1`, un `def` local, los pasos que cita una composición).
    Es la vuelta POR PASO del revisor de pruebas (21-11-2026): qué conceptos usó
    Lean en un paso, con las mismas dos reglas exactas que la consulta entera.

    Devuelve un dict listo para guardar:

        disponible     si hay algo que enseñar; si no, `motivo` dice por qué
        declaraciones  los teoremas del fichero, con el nombre que se escribió
        enunciado      nodo → anclas que aparecen en el enunciado        (regla 1)
        prueba         nodo → lemas de Mathlib por los que la prueba
                       llega a él, o anclas que solo salen en la prueba   (regla 2)
        lemas          los teoremas de Mathlib que la prueba usa, cada uno con
                       sus nodos (vacío si ningún nodo lo nombra)
        portadores     los tipos de número: dónde vive, sin encender nada
        fuera          definiciones y lemas que ningún nodo nombra
        maquinaria     cuántas constantes eran instancias, notación, lógica o
                       lemas internos de tácticas
        con_sorry      si alguna prueba quedó con un hueco
    """
    crudo = crudo or {}
    decl = crudo.get("declaraciones") or {}
    if not crudo.get("completa"):
        return {"disponible": False,
                "motivo": "Lean no llegó a decir qué usó: la lectura no terminó"}
    visibles = [n for n, d in decl.items() if d.get("clase") == "T" and not _auxiliar(n)]
    if solo is not None:
        quiero = set(solo)
        visibles = [n for n in visibles if n in quiero]
    if not visibles:
        return {"disponible": False,
                "motivo": "Lean no llegó a aceptar ningún enunciado"}
    t = tabla()
    lemas_de_lean = crudo.get("lemas") or {}
    clases = crudo.get("clases") or {}

    del_enunciado = _cierre((c for n in visibles for c in decl[n].get("enunciado", [])),
                            decl, de_la_prueba=False)
    de_la_prueba = _cierre((c for n in visibles for c in decl[n].get("prueba", [])),
                           decl, de_la_prueba=True)

    enunciado = collections.defaultdict(list)
    prueba = collections.defaultdict(list)
    portadores, definiciones, lemas, lemas_fuera = [], [], [], []
    maquinaria = 0

    def _definicion(c: str) -> bool:
        """¿Es una definición o un tipo de Mathlib que merece decirse?"""
        return clases.get(c) in ("D", "I") and not _de_logica(c)

    for c in sorted(del_enunciado):
        if c in PORTADORES:
            portadores.append(c)
        elif c in t:
            for nodo in t[c]:
                enunciado[nodo].append(c)
        elif _definicion(c):
            definiciones.append(c)
        else:
            maquinaria += 1

    for c in sorted(de_la_prueba - del_enunciado):
        if c in PORTADORES:
            if c not in portadores:
                portadores.append(c)
        elif c in t:
            for nodo in t[c]:
                prueba[nodo].append(c)
        elif c in lemas_de_lean:
            if _de_logica(c):
                maquinaria += 1
                continue
            suyas = [x for x in lemas_de_lean[c] if x not in PORTADORES]
            nodos = sorted({nodo for x in suyas for nodo in t.get(x, ())})
            if nodos:
                lemas.append({"nombre": c, "nodos": nodos})
                for nodo in nodos:
                    prueba[nodo].append(c)
            elif _lema_de_pura_logica(lemas_de_lean[c]):
                maquinaria += 1
            else:
                lemas.append({"nombre": c, "nodos": []})
                lemas_fuera.append(c)
        elif _definicion(c):
            definiciones.append(c)
        else:
            maquinaria += 1

    # EL MÓDULO DE CADA COSA QUE SE ENSEÑA (14-11-2026). Lo dice Lean
    # (`NLE-MODULO`), solo de lo que este dict nombra: las anclas que
    # encendieron nodos, los lemas y lo que quedó fuera del grafo. La
    # maquinaria no se lista, así que su módulo tampoco.
    del_fichero = crudo.get("modulos") or {}
    nombrados = ({c for v in enunciado.values() for c in v}
                 | {c for v in prueba.values() for c in v}
                 | {l["nombre"] for l in lemas} | set(definiciones) | set(lemas_fuera))
    modulos = {c: del_fichero[c] for c in sorted(nombrados) if c in del_fichero}

    return {
        "disponible": True,
        "declaraciones": sorted(nombre_visible(n) for n in visibles),
        "enunciado": {k: sorted(set(v)) for k, v in sorted(enunciado.items())},
        "prueba": {k: sorted(set(v)) for k, v in sorted(prueba.items())},
        "lemas": lemas,
        "portadores": portadores,
        "fuera": {"definiciones": definiciones, "lemas": lemas_fuera},
        "maquinaria": maquinaria,
        "con_sorry": "sorryAx" in de_la_prueba,
        "modulos": modulos,
    }


def nodos_de(deco: Optional[dict]) -> set:
    """Todos los nodos que Lean encendió, por el enunciado o por la prueba."""
    d = deco or {}
    return set(d.get("enunciado") or {}) | set(d.get("prueba") or {})


def comparar(mostrado: Iterable, deco: Optional[dict]) -> dict:
    """Lo que activaron las palabras de la consulta, contra lo que Lean usó.

        confirmados      los activó la consulta y Lean los usó
        solo_palabras    los activó la consulta y Lean no los usó
        sin_denotacion   de esos, los que no tienen ancla: Lean no PUEDE
                         confirmarlos, que es distinto de desmentirlos
        solo_lean        Lean los usó y la consulta no los había activado; de
                         ellos, `solo_lean_enunciado` salen del enunciado y
                         `solo_lean_prueba` solo de los lemas de la prueba
    """
    mostrado = list(dict.fromkeys(mostrado or []))
    usados = nodos_de(deco)
    del_enunciado = set((deco or {}).get("enunciado") or {})
    denotados = set(_anclas())
    return {
        "confirmados": [c for c in mostrado if c in usados],
        "solo_palabras": [c for c in mostrado if c not in usados and c in denotados],
        "sin_denotacion": [c for c in mostrado if c not in usados and c not in denotados],
        "solo_lean": sorted(usados - set(mostrado)),
        "solo_lean_enunciado": sorted(del_enunciado - set(mostrado)),
        "solo_lean_prueba": sorted(usados - del_enunciado - set(mostrado)),
    }


# ═══════════════════════════════════════════════════════════════════════════
# EL DIBUJO: los nodos, en el grafo
# ═══════════════════════════════════════════════════════════════════════════
#: verde: lo dijeron tus palabras y Lean lo usó · azul: lo dice el enunciado
#: que Lean aceptó · azul apagado: solo llega la prueba, por un lema · gris:
#: solo tus palabras. Los cuatro se leen sobre fondo claro y oscuro.
_COLOR = {"confirmado": "#2e9e6b", "lean": "#2f6fd0", "prueba": "#6f84ad",
          "palabras": "#8a9099"}
TOPE_DEL_DIBUJO = 16


def dibujo(grafo, mostrado: Iterable, deco: Optional[dict]) -> str:
    """El trozo del grafo que tocó esta consulta, en DOT: los nodos que
    activaron las palabras y los que usó Lean, con las flechas curadas que hay
    entre ellos. Cadena vacía si no hay nada que dibujar."""
    cmp_ = comparar(mostrado, deco)
    papel = {}
    for c in cmp_["confirmados"]:
        papel[c] = "confirmado"
    for c in cmp_["solo_lean_enunciado"]:
        papel.setdefault(c, "lean")
    for c in cmp_["solo_palabras"] + cmp_["sin_denotacion"]:
        papel.setdefault(c, "palabras")
    for c in cmp_["solo_lean_prueba"]:
        papel.setdefault(c, "prueba")
    if not papel:
        return ""
    # si no caben todos, los de la prueba son los primeros en quedarse fuera
    orden = {"confirmado": 0, "lean": 1, "palabras": 2, "prueba": 3}
    nodos = sorted(papel, key=lambda c: (orden[papel[c]], c))[:TOPE_DEL_DIBUJO]
    dentro = set(nodos)
    lineas = ["digraph lo_que_lean_uso {", "  rankdir=LR; bgcolor=transparent;",
              '  node [shape=box, style="rounded,filled", fontname="Helvetica",'
              ' fontsize=11, fontcolor=white, penwidth=0];',
              '  edge [color="#8a8f98", arrowsize=0.7];']
    try:
        from nucleo.graph.nombres_es import nombre_es as _es
    except Exception:                                           # noqa: BLE001
        _es = None
    for c in nodos:
        # EL BORDE A RAYAS TIENE QUE VERSE: con `penwidth=0` el estilo `dashed`
        # no pintaba nada, y la leyenda prometía un borde que no estaba.
        estilo = (', style="rounded,filled,dashed", penwidth=1.6, color="#d0d4da"'
                  if c in cmp_["sin_denotacion"] else "")
        # el nombre en español, como lo lee el alumno (`nombres_es.py`)
        rotulo = _es(c) if _es is not None else c.replace("-", " ")
        lineas.append('  "%s" [label="%s", fillcolor="%s"%s];'
                      % (c, rotulo.replace('"', "'"), _COLOR[papel[c]], estilo))
    vistas = set()
    try:
        for m in grafo.morphisms:
            a, b = m.source_id, m.target_id
            if a != b and a in dentro and b in dentro and (a, b) not in vistas:
                vistas.add((a, b))
                lineas.append('  "%s" -> "%s";' % (a, b))
    except Exception:                                           # noqa: BLE001
        pass
    lineas.append("}")
    return "\n".join(lineas)


# ═══════════════════════════════════════════════════════════════════════════
# LA TRAZA: lo decodificado de cada consulta, en disco
# ═══════════════════════════════════════════════════════════════════════════
#
# QUIÉN LA LEE, que es lo primero que hay que decir de algo que se escribe: el
# informe `python -m scripts.lo_que_lean_uso --traza` (cuántas veces enciende
# Lean cada nodo, y qué constantes usa que ningún nodo nombra: la cola de
# curación). NINGÚN MODELO LA LEE TODAVÍA. Es el sustrato de la memoria por
# concepto, que no está construida; decir otra cosa sería repetir la memoria
# que se escribía y nadie leía (`data/lazos_del_carcaj_2026-11-10.json`).
def ruta_de_la_traza():
    from nucleo.rutas import dato
    return dato("grabaciones") / "lo_que_lean_uso.jsonl"


def apuntar(consulta: str, veredicto: str, mostrado: Iterable, deco: Optional[dict],
            extra: Optional[dict] = None, ruta=None) -> bool:
    """Añade una línea a la traza. Nunca lanza: apuntar no puede romper una
    respuesta. No apunta dentro de pytest salvo que se le dé la ruta, ni con
    METAMAT_SIN_TRAZA=1."""
    if not (deco or {}).get("disponible"):
        return False
    if ruta is None and (os.environ.get("PYTEST_CURRENT_TEST")
                         or os.environ.get("METAMAT_SIN_TRAZA", "").strip() in ("1", "true", "si")):
        return False
    try:
        from nucleo.llm.contador import _cerrojo
        p = str(ruta or ruta_de_la_traza())
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fila = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "consulta": (consulta or "")[:1000],
                "veredicto": veredicto,
                "mostrado": list(mostrado or []),
                "lo_que_lean_uso": deco}
        if extra:
            fila.update(extra)
        with _cerrojo(p + ".cerrojo"):
            with io.open(p, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
        return True
    except Exception:                                           # noqa: BLE001
        return False


def traza(ruta=None) -> list:
    """Las filas apuntadas; lista vacía si no hay ninguna."""
    p = str(ruta or ruta_de_la_traza())
    if not os.path.exists(p):
        return []
    fuera = []
    with io.open(p, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if linea:
                try:
                    fuera.append(json.loads(linea))
                except ValueError:
                    continue
    return fuera
