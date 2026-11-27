# -*- coding: utf-8 -*-
"""Los trozos del grafo de conceptos que toca una consulta, como DATOS.

QUÉ DEVUELVE
------------
Cuatro subcarcajes. Un subcarcaj son unos nodos del grafo y TODAS las flechas
del grafo que hay entre ellos; nada se inventa y nada se quita:

    busqueda     lo que activaron las palabras de la consulta, con los
                 conceptos que el grafo pone como requisito de esos
    tacticas     de los conceptos activados a las tácticas vecinas, y de las
                 tácticas a las estrategias
    lean         lo que Lean usó: los nodos que encendió el enunciado que
                 aceptó y los que encendió la prueba (`codificacion.decodificar`)
    comparacion  los dos juntos: qué confirmó Lean de lo que activaron las
                 palabras, qué no usó y qué añadió

y, aparte, `mathlib`: en qué módulo de Mathlib vive cada cosa que usó Lean
—el módulo lo dice Lean— y qué nodos del grafo cubren esos módulos.

POR QUÉ DATOS Y NO UN DIBUJO
----------------------------
`codificacion.dibujo` ya da el cuarto en DOT, para la pantalla. El informe en
PDF los dibuja con LaTeX y además los cuenta en tablas, y para eso hace falta
saber de cada nodo qué papel tiene y por qué entró —qué constante lo encendió,
por qué lema llegó la prueba a él—, no una cadena ya pintada. Aquí está eso, en
diccionarios que se guardan tal cual con la respuesta.

LO QUE NO HACE
--------------
No busca ni decide: lee el contexto que el camino servido ya calculó
(`Nucleo._find_relevant_context`) y lo que Lean ya dijo. Si el camino cambia
lo que activa, esto lo refleja sin tocar una línea.

`comparacion` tiene los mismos nodos y las mismas flechas que
`codificacion.dibujo`; `tests/test_informe_pdf.py` lo comprueba, para que la
pantalla y el PDF no enseñen grafos distintos de la misma consulta.
"""
from __future__ import annotations

import collections
import functools
from typing import Iterable, Optional

from nucleo.graph.nombres_es import nombre_es


@functools.lru_cache(maxsize=1)
def grafo_del_runtime():
    """El grafo de conceptos del runtime, sin modelo ni Núcleo entero (0,6 s, una
    vez por proceso): como lo lee `cifras.cifras_del_grafo`. Para dibujar lo que
    usó Lean donde no hay un Núcleo a mano (el camino Lean del revisor, los
    bancos)."""
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    return n._graph

#: cuántos nodos caben en una figura sin que deje de leerse. Los que no caben
#: se cuentan en `omitidos` y el informe los lista con palabras.
TOPE = 14

#: el orden en que se colocan los papeles cuando hay que recortar
_ORDEN_COMPARACION = {"confirmado": 0, "lean": 1, "palabras": 2, "prueba": 3}


def _unicos(xs: Optional[Iterable]) -> list:
    return list(dict.fromkeys(x for x in (xs or []) if x))


def _parte(valor) -> list:
    """`"IsCompact, CompactSpace"` -> `["IsCompact", "CompactSpace"]`."""
    if not valor:
        return []
    if isinstance(valor, (list, tuple)):
        return [str(v).strip() for v in valor if str(v).strip()]
    return [p.strip() for p in str(valor).replace("+", ",").split(",") if p.strip()]


def _nodo(grafo, sid: str, papel: str, **extra) -> dict:
    s = None
    try:
        s = grafo.get_skill(sid) if grafo is not None else None
    except Exception:                                           # noqa: BLE001
        s = None
    md = (getattr(s, "metadata", None) or {}) if s is not None else {}
    nombre = (getattr(s, "name", "") or "") if s is not None else ""
    clase = md.get("sort") or "CONCEPTO"
    d = {"id": sid, "nombre": nombre or sid.replace("-", " "),
         "es": nombre_es(sid, nombre, clase), "clase": clase,
         "area": md.get("area") or "", "papel": papel}
    d.update(extra)
    return d


def flechas_entre(grafo, ids: Iterable, solo=None) -> list:
    """Todas las flechas del grafo entre estos nodos, sin las identidades.

    En el orden del grafo, que es determinista. `solo`, si se da, es un
    predicado (origen, destino) que deja pasar solo algunas.
    """
    dentro = set(ids)
    vistas, fuera = set(), []
    try:
        morfismos = grafo.morphisms
    except Exception:                                           # noqa: BLE001
        return []
    for m in morfismos:
        a, b = m.source_id, m.target_id
        if a == b or a not in dentro or b not in dentro:
            continue
        tipo = getattr(m.morphism_type, "name", None) or str(m.morphism_type).split(".")[-1]
        if (a, b, tipo) in vistas or (solo is not None and not solo(a, b)):
            continue
        vistas.add((a, b, tipo))
        fuera.append({"de": a, "a": b, "tipo": tipo})
    return fuera


def de_la_busqueda(grafo, contexto: Optional[dict]) -> dict:
    """Lo que activaron las palabras y lo que el grafo les pone como requisito."""
    ctx = contexto or {}
    activados = _unicos(ctx.get("relevant_skills"))
    requisitos = [r for r in _unicos(ctx.get("prerequisites")) if r not in activados]
    ofrecidos = ctx.get("mathlib_verificado") or {}
    nodos = ([_nodo(grafo, s, "activado", nombres=_parte(ofrecidos.get(s)))
              for s in activados]
             + [_nodo(grafo, s, "requisito") for s in requisitos])
    omitidos = [n["id"] for n in nodos[TOPE:]]
    nodos = nodos[:TOPE]
    return {
        "nodos": nodos,
        "flechas": flechas_entre(grafo, [n["id"] for n in nodos]),
        "omitidos": omitidos,
        # los temas de los mapas de Mathlib no son nodos del grafo: se cuentan
        # aparte, con sus nombres, y no se dibujan
        "temas": {k: _parte(v) for k, v in ofrecidos.items()
                  if str(k).startswith("Mathlib · ")},
        "procedencia": ctx.get("procedencia") or "",
    }


def de_las_tacticas(grafo, contexto: Optional[dict]) -> dict:
    """De los conceptos activados a sus tácticas, y de ellas a las estrategias.

    Solo entran las flechas que tocan una táctica o una estrategia: las que
    van de concepto a concepto ya están en `de_la_busqueda`, y repetirlas aquí
    solo ensucia el dibujo.
    """
    ctx = contexto or {}
    activados = _unicos(ctx.get("relevant_skills"))
    tacticas = _unicos(ctx.get("suggested_tactics"))
    estrategias = _unicos(ctx.get("proof_strategies"))
    if not tacticas and not estrategias:
        return {"nodos": [], "flechas": [], "omitidos": []}
    herramientas = set(tacticas) | set(estrategias)
    todos = activados + tacticas + estrategias
    flechas = flechas_entre(grafo, todos,
                            solo=lambda a, b: a in herramientas or b in herramientas)
    tocados = {f["de"] for f in flechas} | {f["a"] for f in flechas}
    nodos = ([_nodo(grafo, s, "activado") for s in activados if s in tocados]
             + [_nodo(grafo, s, "tactica") for s in tacticas]
             + [_nodo(grafo, s, "estrategia") for s in estrategias])
    return {"nodos": nodos, "flechas": flechas, "omitidos": [],
            "comunes": _tacticas_comunes(grafo, activados)}


def _tacticas_comunes(grafo, activados: list) -> list:
    """Cuántos conceptos del grafo entero van a las mismas tácticas que cada
    concepto activado. `[{"tacticas": [...], "conceptos": n, "de": N, "activados": [...]}]`.

    POR QUÉ (15-11-2026). En la consulta del teorema espectral los cuatro
    conceptos activados iban a simp, rw y aesop, y el informe lo daba como
    «las tácticas con las que se suele trabajar» con cada uno. En el grafo,
    144 de los 204 conceptos van exactamente a esas tres: es lo que el grafo
    dice de casi todo, no algo de esta pregunta, y el alumno tiene que poder
    saberlo.
    """
    try:
        por_concepto = {}
        for s in grafo.skills:
            if ((s.metadata or {}).get("sort") or "CONCEPTO") != "CONCEPTO":
                continue
            # con `neighbors`, como las busca el camino servido
            # (`Nucleo._find_relevant_context`)
            por_concepto[s.id] = tuple(sorted({
                x for x in grafo.neighbors(s.id) if x.startswith("tactic-")}))
    except Exception:                                           # noqa: BLE001
        return []
    cuenta = collections.Counter(por_concepto.values())
    fuera: dict = {}
    for a in activados:
        ts = por_concepto.get(a)
        if not ts:
            continue
        g = fuera.setdefault(ts, {"tacticas": list(ts), "conceptos": cuenta[ts],
                                  "de": len(por_concepto), "activados": []})
        g["activados"].append(a)
    return list(fuera.values())


def de_lean(grafo, deco: Optional[dict]) -> Optional[dict]:
    """Los nodos que encendió Lean, con el motivo de cada uno. None si Lean no
    llegó a decir nada."""
    d = deco or {}
    if not d.get("disponible"):
        return None
    enunciado = d.get("enunciado") or {}
    prueba = d.get("prueba") or {}
    nodos = [_nodo(grafo, s, "enunciado", por=list(enunciado[s]),
                   tambien=list(prueba.get(s) or []))
             for s in enunciado]
    nodos += [_nodo(grafo, s, "prueba", por=list(prueba[s]), tambien=[])
              for s in prueba if s not in enunciado]
    omitidos = [n["id"] for n in nodos[TOPE:]]
    nodos = nodos[:TOPE]
    return {
        "nodos": nodos,
        "flechas": flechas_entre(grafo, [n["id"] for n in nodos]),
        "omitidos": omitidos,
        "declaraciones": list(d.get("declaraciones") or []),
        "lemas": [{"nombre": l.get("nombre", ""), "nodos": list(l.get("nodos") or [])}
                  for l in (d.get("lemas") or [])],
        "portadores": list(d.get("portadores") or []),
        "fuera": {"definiciones": list((d.get("fuera") or {}).get("definiciones") or []),
                  "lemas": list((d.get("fuera") or {}).get("lemas") or [])},
        "maquinaria": int(d.get("maquinaria") or 0),
        "con_sorry": bool(d.get("con_sorry")),
    }


def _nodos_de_mathlib(grafo) -> tuple:
    """(carpeta de Mathlib -> nodo MODULO del grafo, ids de los nodos del grafo)."""
    carpetas, ids = {}, set()
    try:
        for s in grafo.skills:
            ids.add(s.id)
            md = s.metadata or {}
            if (md.get("sort") or "") == "MODULO" and md.get("modulo"):
                carpetas[md["modulo"]] = s.id
    except Exception:                                           # noqa: BLE001
        pass
    return carpetas, ids


def de_mathlib(grafo, deco: Optional[dict]) -> Optional[dict]:
    """Dónde vive en Mathlib cada cosa que usó Lean, y qué nodos del grafo
    cubren esos sitios. None si Lean no dijo los módulos.

    El MÓDULO lo dice Lean (`NLE-MODULO`, ver `nucleo/lean/constantes_usadas.py`),
    no un índice: el índice adivina con los nombres cortos. Del módulo salen
    dos nodos del grafo, por las mismas reglas con que el grafo los creó
    (`nucleo/pillars/math_domains.py`):

        área     `Mathlib.Topology.…` es del área Topología (`_area_de`, con
                 sus dos excepciones curadas: `Data.X` y `Order`)
        módulo   el nodo cuya carpeta (`Mathlib.X.Y`) contiene al módulo, si
                 el grafo la tiene como nodo; 124 carpetas lo son

    Devuelve `constantes` —una fila por constante— y `arbol`, las carpetas de
    Mathlib que tocó la prueba, para dibujarlas como un árbol de carpetas.
    """
    d = deco or {}
    modulos = d.get("modulos") or {}
    if not d.get("disponible") or not modulos:
        return None
    try:
        from nucleo.pillars.math_domains import _area_de
    except Exception:                                           # noqa: BLE001
        _area_de = None
    carpetas, ids = _nodos_de_mathlib(grafo)

    def _area(modulo: str) -> str:
        if _area_de is None or not modulo.startswith("Mathlib."):
            return ""
        a = _area_de(modulo)
        sid = ("area-" + a.lower()) if a else ""
        return sid if sid in ids else ""

    def _carpeta(modulo: str) -> str:
        partes = modulo.split(".")
        for k in range(len(partes) - 1, 1, -1):
            sid = carpetas.get(".".join(partes[:k]))
            if sid:
                return sid
        return ""

    tipo = {}
    for v in (d.get("enunciado") or {}).values():
        for c in v:
            tipo.setdefault(c, "ancla del enunciado")
    for l in d.get("lemas") or []:
        tipo[l.get("nombre", "")] = "lema de la prueba"
    for v in (d.get("prueba") or {}).values():
        for c in v:
            tipo.setdefault(c, "constante de la prueba")
    for c in (d.get("fuera") or {}).get("definiciones") or []:
        tipo.setdefault(c, "definición")
    nodos_de = collections.defaultdict(list)
    for parte in ("enunciado", "prueba"):
        for nodo, cs in (d.get(parte) or {}).items():
            for c in cs:
                if nodo not in nodos_de[c]:
                    nodos_de[c].append(nodo)

    filas = []
    for c, m in sorted(modulos.items(), key=lambda x: (x[1], x[0])):
        filas.append({"nombre": c, "modulo": m, "tipo": tipo.get(c, "constante"),
                      "area": _area(m), "carpeta": _carpeta(m),
                      "nodos": list(nodos_de.get(c, []))})

    return {"constantes": filas, "arbol": arbol_de_carpetas(filas, carpetas, _area),
            "areas": sorted({f["area"] for f in filas if f["area"]}),
            "carpetas": sorted({f["carpeta"] for f in filas if f["carpeta"]})}


def arbol_de_carpetas(filas: list, carpetas: dict, area_de) -> list:
    """Las carpetas de Mathlib que tocó la prueba, como árbol, en preorden.

    Cada elemento es `{ruta, rotulo, hondura, constantes, nodo, area}`:

        ruta        `Mathlib.Topology.UniformSpace`
        rotulo      lo que se escribe en el dibujo: el último tramo, o varios
                    juntos (`UniformSpace.Cauchy`) si una carpeta solo tiene
                    una cosa dentro —así el árbol no se alarga sin decir nada—
        constantes  lo que se usó de ese módulo, si es un módulo
        nodo        el nodo del grafo que ES esa carpeta, si lo hay
        area        en la primera carpeta de Mathlib, el nodo de área

    Un árbol de carpetas no tiene cruces ni flechas largas: es la forma más
    clara de enseñar «en qué parte de Mathlib estuvo la prueba».
    """
    raiz: dict = {}
    for f in filas:
        nodo = raiz
        for parte in f["modulo"].split("."):
            nodo = nodo.setdefault("hijos", {}).setdefault(parte, {})
        nodo.setdefault("constantes", []).append(f["nombre"])

    fuera: list = []

    def _baja(nodo: dict, ruta: list, hondura: int) -> None:
        for parte in sorted(nodo.get("hijos", {})):
            hijo, tramo = nodo["hijos"][parte], [parte]
            # una carpeta con una sola cosa dentro y nada propio se junta
            # con lo que tiene dentro, salvo si es un nodo del grafo: esa
            # tiene que verse sola, porque es la que une Mathlib con el grafo.
            # La raíz (`Mathlib`, `Init`) tampoco: es de dónde cuelga todo.
            while (ruta and not hijo.get("constantes") and len(hijo.get("hijos", {})) == 1
                   and ".".join(ruta + tramo) not in carpetas
                   and not (len(ruta + tramo) == 2 and area_de(".".join(ruta + tramo) + ".x"))):
                (siguiente, nieto), = hijo["hijos"].items()
                tramo.append(siguiente)
                hijo = nieto
            camino = ruta + tramo
            r = ".".join(camino)
            fuera.append({
                "ruta": r, "rotulo": ".".join(tramo), "hondura": hondura,
                "constantes": list(hijo.get("constantes") or []),
                "nodo": carpetas.get(r, ""),
                "area": area_de(r + ".x") if len(camino) == 2 else "",
            })
            _baja(hijo, camino, hondura + 1)

    _baja(raiz, [], 0)
    return fuera


def comparacion(grafo, mostrado: Optional[Iterable], deco: Optional[dict]) -> Optional[dict]:
    """Lo que activaron las palabras y lo que Lean usó, en un solo subcarcaj.

    Los papeles son los de `codificacion.dibujo`:

        confirmado  lo activaron tus palabras y Lean lo usó
        lean        lo dice el enunciado que Lean aceptó, y tus palabras no
        palabras    solo tus palabras (`sin_denotacion` si Lean no puede
                    confirmarlo porque el nodo no tiene constantes de Lean)
        prueba      solo llega la prueba, por un lema
    """
    from nucleo.graph import codificacion as _cod
    if not (deco or {}).get("disponible"):
        return None
    cmp_ = _cod.comparar(mostrado, deco)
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
        return None
    orden = sorted(papel, key=lambda c: (_ORDEN_COMPARACION[papel[c]], c))
    dentro = orden[:_cod.TOPE_DEL_DIBUJO]
    sin = set(cmp_["sin_denotacion"])
    nodos = [_nodo(grafo, c, papel[c], sin_denotacion=c in sin) for c in dentro]
    return {
        "nodos": nodos,
        "flechas": flechas_entre(grafo, dentro),
        "omitidos": orden[_cod.TOPE_DEL_DIBUJO:],
        "cuenta": {k: len(v) for k, v in cmp_.items()},
    }


def subcarcajes(grafo, contexto: Optional[dict], deco: Optional[dict]) -> dict:
    """Los cuatro, listos para guardar con la respuesta."""
    mostrado = _unicos((contexto or {}).get("relevant_skills"))
    return {
        "busqueda": de_la_busqueda(grafo, contexto),
        "tacticas": de_las_tacticas(grafo, contexto),
        "lean": de_lean(grafo, deco),
        "comparacion": comparacion(grafo, mostrado, deco),
        "mathlib": de_mathlib(grafo, deco),
    }
