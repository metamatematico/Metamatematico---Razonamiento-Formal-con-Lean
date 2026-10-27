# -*- coding: utf-8 -*-
"""El censo del paso consulta → Lean: qué usan las formalizaciones y qué tenía el grafo.

LA PREGUNTA (26-10-2026). El usuario: en la metacategoría decide su curación,
«pero recuerda que esta va expandiéndose y mejorándose en función del grafo de
Mathlib, porque lo que queremos es hacer una transición óptima entre la
consulta del usuario de Metamatemático y Lean». Para que la curación crezca por
donde lo piden las consultas hay que saber, consulta por consulta, qué nombró
la formalización y qué tenía el grafo para nombrarlo.

QUÉ MIRA. Las 80 primeras formalizaciones grabadas el 25-10 (Haiku 5.5): las
20 consultas de la campaña en sus cuatro ramas —el modelo solo, completo, sin
vocabulario y sin reparación—. Cada código se compila como en
`ramas_con_mathlib_entera.py` (`import Mathlib`, `relaxedAutoImplicit false`,
sin reparación ni cascada), y `#volcar_usadas` (`Verdad/Comprension.lean`)
escribe qué constantes usa cada declaración, en su enunciado y en su prueba.

TRES PREGUNTAS.

1. LOS HUECOS. Constantes que aparecen en el ENUNCIADO de una formalización que
   verifica y que ningún concepto denota (`verdad_en_lean.denotaciones`). Son
   las propuestas de curación, ordenadas por cuántas consultas las piden, con
   los conceptos que ya denotan algo de un módulo cercano. Decidir qué se hace
   con cada una es del usuario.
2. EL PRIMER TRAMO. De los cinco nodos que el emparejador eligió para cada
   consulta (los que graba el sistema), cuáles tienen que ver con lo que usó
   una formalización que verifica: un concepto si denota una constante usada,
   un módulo si una constante usada vive en él, un área si cae bajo sus
   prefijos, una táctica si aparece en el código. Las estrategias y los
   conceptos sin denotación no se juzgan. NULO: el mismo juicio sobre nodos al
   azar de la misma clase, con semilla.
3. EL VOCABULARIO. Los nombres que el sistema ofreció en el prompt
   (`_nombres_mathlib`; se reconstruyen porque el emparejamiento grabado se
   reproduce, y se comprueba) y si la formalización los usó. NULO: la rama sin
   vocabulario, donde no se ofrecieron. Y como `completo` y `sin-reparacion`
   reciben el MISMO prompt en la primera formalización, lo que discrepan entre
   ellas es el ruido de muestreo: la vara para juzgar lo que discrepa el
   vocabulario.

QUÉ CUENTA COMO VOCABULARIO. Lo que el modelo nombró, no la fontanería que mete
la elaboración: constantes declaradas en `Mathlib.*` que no son instancias, más
las de fuera de Mathlib que denota algún concepto. Un nombre se usa si aparece
tal cual o como espacio de nombres de una constante usada (`Module.Basis` en
`Module.Basis.ofVectorSpace`).

LO QUE NO MIDE. Si una curación nueva mejora la transición: eso lo decide una
campaña contra el suelo honesto, y cuesta API. Aquí no se gasta.

    python -m scripts.censo_de_la_transicion            # ~6 min en el USB
    python -m scripts.censo_de_la_transicion --reusar   # sin volver a compilar

LA TANDA DEL BANCO (26-10-2026). Con `--banco`, lo mismo sobre la tanda de
`tanda_de_la_transicion.py`: el suelo, completo y sin reparación, casados por
id. No tiene rama sin vocabulario, así que la vara del vocabulario es lo que
discrepan completo y sin reparación; y el que no elabora junto a los demás se
compila solo.

    python -m scripts.censo_de_la_transicion --banco --mitades A
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import logging
import os
import random
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402
from scripts import ramas_con_mathlib_entera as R                  # noqa: E402

SALIDA = dato("censo_de_la_transicion_haiku_2026-10-25.json")
CACHE = os.path.join(str(RAIZ), "cache", "censo_de_la_transicion")
#: La tanda del banco (26-10-2026): tres ramas casadas por id; ver `fuente_del_banco`.
CACHE_BANCO = os.path.join(str(RAIZ), "cache", "censo_del_banco")
RAMAS = ("modelo-solo", "completo", "sin-reparacion", "sin-vocabulario")
#: Las ramas que recibieron el bloque «VERIFIED Mathlib names».
CON_VOCABULARIO = ("completo", "sin-reparacion")
CABECERA = ["import Mathlib", "import MetamathProver.Verdad.Comprension",
            "set_option relaxedAutoImplicit false", ""]
#: Los nodos que graba el sistema por consulta (`relevant_skills = matched[:5]`).
ELEGIDOS = 5
SORTEOS = 200
SEMILLA = 0
#: Una declaración auxiliar que genera la elaboración, no el modelo.
_AUXILIAR = re.compile(r"^(proof_\d+|match_\d+|eq_\d+|eq_def|_.*)$")
#: Las tácticas de cada nodo TACTICA; las demás se llaman como su id.
TACTICAS = {"tactic-rewrite": ("rw", "rwa", "rewrite")}


# ── las piezas, sin Lean ────────────────────────────────────────────────────
def leer_usadas(ruta: str):
    """(decls, usos, info) del volcado de `#volcar_usadas`."""
    decls, usos, info = {}, collections.defaultdict(set), {}
    for linea in io.open(ruta, encoding="utf-8"):
        p = linea.rstrip("\n").split("\t")
        if p[0] == "D":
            decls[(p[1], p[2])] = p[3]
        elif p[0] == "U":
            usos[(p[1], p[2], p[3])].add(p[4])
        elif p[0] == "I":
            info[p[1]] = {"modulo": p[2], "clase": p[3], "instancia": p[4] == "1",
                          "proyeccion": p[5] == "1"}
    return decls, usos, info


def partir(caso: str, decls: dict, usos: dict):
    """(enunciado, prueba) de un caso. El enunciado es el tipo de cada
    declaración y el cuerpo de las que no son teoremas (una `def` del modelo es
    vocabulario); la prueba, el valor de los teoremas y todo lo auxiliar."""
    enunciado, prueba = set(), set()
    for (c, d), clase in decls.items():
        # `Caso6.Caso7.t` es el código del caso 7 atrapado en una sección que
        # el 6 no cerró: no es del 6 (el 7 se compila solo y trae lo suyo)
        if c != caso or re.match(r"Caso\d+\.", d[len(c) + 1:]):
            continue
        aux = bool(_AUXILIAR.match(d.split(".")[-1]))
        for rol in ("T", "V"):
            ks = usos.get((c, d, rol), set())
            if aux or (clase == "teorema" and rol == "V"):
                prueba |= ks
            else:
                enunciado |= ks
    return enunciado, prueba


def es_vocabulario(k: str, info: dict, denotadas) -> bool:
    if k in denotadas:
        return True
    i = info.get(k)
    return bool(i) and i["modulo"].startswith("Mathlib.") and not i["instancia"]


def vocabulario(ks, info, denotadas) -> set:
    return {k for k in ks if es_vocabulario(k, info, denotadas)}


def usa(nombre: str, usadas) -> bool:
    return nombre in usadas or any(u.startswith(nombre + ".") for u in usadas)


def tacticas_de(nodo: str) -> tuple:
    return TACTICAS.get(nodo) or (nodo.split("-", 1)[1].replace("-", "_"),)


def sin_comentarios(codigo: str) -> str:
    """El código sin `/- … -/` ni `-- …`: el modelo escribe su lectura de la
    consulta en comentarios, y «induction» ahí no es la táctica."""
    codigo = re.sub(r"/-.*?-/", " ", codigo, flags=re.S)
    return re.sub(r"--[^\n]*", " ", codigo)


def aparece_tactica(t: str, codigo: str) -> bool:
    """`simp` cuenta en `simp only` y en `simp_all`; no en `Finset.simp_x` ni
    en un comentario."""
    return re.search(r"(?<![\w.])%s(?:_\w+)?(?![\w'.])" % re.escape(t),
                     sin_comentarios(codigo)) is not None


def pertinencia(nodo: str, sort: str, den: dict, prefijos: dict, modulo_nodo: str,
                usadas, info: dict, codigo: str):
    """(True|False|None, por qué). None: no se puede juzgar."""
    if sort == "ESTRATEGIA":
        return None, "estrategia"
    if sort == "TACTICA":
        ts = tacticas_de(nodo)
        hit = [t for t in ts if aparece_tactica(t, codigo)]
        return bool(hit), ("táctica " + ", ".join(hit or ts))
    modulos = {info[k]["modulo"] for k in usadas if k in info}
    if sort == "MODULO":
        if not modulo_nodo:
            return None, "módulo sin ruta"
        hit = sorted(m for m in modulos if m == modulo_nodo or m.startswith(modulo_nodo + "."))
        return bool(hit), (hit[0] if hit else "nada usado en " + modulo_nodo)
    ds = den.get(nodo) or []
    if ds:
        hit = [d for d in ds if usa(d, usadas)]
        return bool(hit), (", ".join(hit) if hit else "no usa " + ", ".join(ds[:3]))
    if sort == "AREA" and prefijos.get(nodo):
        hit = sorted(m for m in modulos for p in prefijos[nodo]
                     if m == p or m.startswith(p + "."))
        return bool(hit), (hit[0] if hit else "nada bajo " + prefijos[nodo][0])
    return None, "sin denotación"


def cercania(nodo: str, sort: str, den: dict, usadas, info: dict):
    """El juicio laxo de un concepto: ¿denota algo del MISMO módulo que una
    constante usada? `ring-theory` denota `Ring` y la formalización usó
    `CommRing`, que vive en `Mathlib.Algebra.Ring.Defs` como `Ring`: por
    denotación no tiene que ver; por módulo, sí. None si no se juzga así."""
    ds = den.get(nodo) or []
    if sort not in ("CONCEPTO", "AREA") or not ds:
        return None
    suyos = {info[d]["modulo"] for d in ds if d in info and info[d]["modulo"] != "?"}
    return any(info[k]["modulo"] in suyos for k in usadas if k in info)


#: Cómo falla una primera formalización, por su primer error; el orden importa.
FALLOS = (
    ("nombre que no existe", re.compile(r"Unknown (identifier|constant)")),
    ("táctica que no existe", re.compile(r"unknown tactic")),
    ("instancia que no se sintetiza", re.compile(r"failed to synthesize")),
    ("sintaxis", re.compile(r"expected token|unexpected token|expected term")),
    ("tipos o uso de la API", re.compile(r"type mismatch|Invalid field|invalid field|calc|"
                                         r"has type|expected to have type")),
)


def clasificar_fallo(estado: str, primer_error: str) -> str:
    if estado == "SUCCESS":
        return ""
    if estado == "SORRY":
        return "sorry"
    for nombre, patron in FALLOS:
        if patron.search(primer_error or ""):
            return nombre
    return "otro"


def nombre_inexistente(primer_error: str) -> str:
    m = re.search(r"Unknown (?:identifier|constant) `([^`]+)`", primer_error or "")
    return m.group(1) if m else ""


def afinidad(a: str, b: str) -> int:
    """Componentes iniciales comunes de dos módulos."""
    n = 0
    for x, y in zip(a.split("."), b.split(".")):
        if x != y:
            break
        n += 1
    return n


#: LO QUE NO SE CURA (27-10-2026). Entre los huecos salían `DFunLike.coe` y
#: `SetLike.coe`, que no son conceptos: son la coerción con la que una
#: estructura empaquetada se usa como función o como conjunto (Mathematics in
#: Lean, 8.2 y 8.3; el paper de mathlib, §4.1.2). El paper separa también las
#: clases de notación y los mixins, que «existen solo» para que otras clases
#: los usen (§4.1). Se listan aparte —no se borran: decidir es del usuario—.
FONTANERIA_POR_NOMBRE = {
    # la proyección de una clase de notación: ‖x‖, ⊥, ⊤, sInf, sSup, dist, {x | p x}
    "Norm.norm": "notación", "Bot.bot": "notación", "Top.top": "notación",
    "InfSet.sInf": "notación", "SupSet.sSup": "notación", "Dist.dist": "notación",
    "setOf": "notación",
    # el envoltorio de una hipótesis para la búsqueda de instancias: [Fact p.Prime]
    "Fact": "mixin",
    # lo que el elaborador mete con ↑: ℝ → ℂ, ℕ → R, un subtipo en su tipo
    "Complex.ofReal": "coerción", "Nat.cast": "coerción", "Int.cast": "coerción",
    "Rat.cast": "coerción", "Subtype.val": "coerción", "Set.Elem": "coerción",
}


def fontaneria(nombre: str) -> str:
    """Qué clase de fontanería es `nombre`, o "" si es un candidato a concepto.
    La coerción de lo empaquetado (`*.coe`) y meter un tipo en su categoría
    (`*Cat.of`) se reconocen por el nombre; lo demás va en la lista."""
    if nombre.endswith(".coe"):
        return "coerción"
    if re.search(r"Cat\.of$", nombre):
        return "empaquetado"
    return FONTANERIA_POR_NOMBRE.get(nombre, "")


def afines(modulo: str, modulos_por_concepto: dict, minimo: int = 3, cuantos: int = 3) -> list:
    """Los conceptos que ya denotan algo de un módulo cercano a `modulo`."""
    mejores = []
    for c, ms in modulos_por_concepto.items():
        a = max((afinidad(modulo, m) for m in ms), default=0)
        if a >= minimo:
            mejores.append((-a, c))
    return [{"concepto": c, "afinidad": -a} for a, c in sorted(mejores)[:cuantos]]


def parear(a: list, b: list) -> dict:
    return R.parear(a, b)


# ── lo grabado ──────────────────────────────────────────────────────────────
def cargar_ramas():
    """rama -> (códigos, consultas en español); y las consultas traducidas."""
    from scripts.campana_de_grabacion import CASOS
    casos = CASOS[:20]
    camp = json.load(io.open(R.CAMPANA, encoding="utf-8"))
    base = json.load(io.open(R.LINEA_BASE, encoding="utf-8"))
    grab = [json.loads(l) for l in io.open(R.GRABACIONES, encoding="utf-8")]
    ramas = {"modelo-solo": ([f["codigo"] for f in base["filas"]],
                             [f["consulta"] for f in base["filas"]])}
    grabadas = {}
    for cfg in ("completo", "sin-reparacion", "sin-vocabulario"):
        gs = [x for x in grab if x["config"] == cfg]
        cs = [f for f in camp["filas"] if f["config"] == cfg]
        if len(gs) != len(cs):
            raise SystemExit("%s: %d grabaciones y %d filas; no casan por orden"
                             % (cfg, len(gs), len(cs)))
        ramas[cfg] = ([x["codigo"] for x in gs], [f["consulta"] for f in cs])
        grabadas[cfg] = gs
    for cfg, (_, qs) in ramas.items():
        if qs != casos:
            raise SystemExit("%s no sigue el orden de CASOS" % cfg)
    return casos, ramas, grabadas, camp.get("modelo")


def fuente_del_25_10() -> dict:
    """Las cuatro ramas de la tanda del 25-10, casadas por orden, con los
    veredictos de `ramas_con_mathlib_entera` para comprobar que salen iguales."""
    casos, ramas, grabadas, modelo = cargar_ramas()
    previos = json.load(io.open(R.SALIDA, encoding="utf-8"))["ramas"]
    return {"casos": casos, "ramas": ramas, "grabadas": grabadas, "censadas": RAMAS,
            "cache": CACHE,
            "previos": {r: [x["estado"] for x in previos[r]["detalle"]] for r in RAMAS},
            "que_mide": "lo que usan las primeras formalizaciones grabadas el 25-10 "
                        "(compiladas con import Mathlib) frente a lo que el grafo "
                        "denota, elige y ofrece",
            "fuentes": {"campana": str(R.CAMPANA), "linea_base": str(R.LINEA_BASE),
                        "grabaciones": str(R.GRABACIONES), "modelo": modelo}}


def fuente_del_banco(mitades: str = "AB") -> dict:
    """La tanda del banco (26-10-2026, `tanda_de_la_transicion.py`): el suelo,
    completo y sin reparación, casados por id. De las ramas del sistema, su
    primera formalización grabada; del suelo, su único código. Sin rama sin
    vocabulario: el nulo del vocabulario es el ruido entre completo y sin
    reparación, que reciben el mismo prompt."""
    from scripts import tanda_de_la_transicion as T
    d = T.cargar(mitades)
    ids = d["ids"]
    casos = [d["consultas"][i]["es"] for i in ids]
    ramas = {"modelo-solo": ([d["suelo"][i].get("codigo") or "" for i in ids], casos)}
    grabadas = {}
    for cfg in d["corridas"]:
        grabadas[cfg] = [d["grabadas"][cfg].get(i) for i in ids]
        ramas[cfg] = ([(x or {}).get("codigo") or "" for x in grabadas[cfg]], casos)
    # la repetición de A (`R`) no pisa la caché de A
    cache = CACHE_BANCO + ("" if mitades in ("A", "B", "AB") else T.sufijo(mitades))
    return {"casos": casos, "ids": ids, "ramas": ramas, "grabadas": grabadas,
            "censadas": ("modelo-solo",) + d["corridas"], "cache": cache, "previos": None,
            "suelo_tal_cual": [d["suelo"][i].get("veredicto_tal_cual") or "" for i in ids],
            "que_mide": "lo que usan las primeras formalizaciones de la tanda del banco "
                        "(compiladas con import Mathlib) frente a lo que el grafo "
                        "denota, elige y ofrece",
            "fuentes": {"mitades": {m: {k: str(T.MITADES[m][k])
                                        for k in ("campana", "suelo", "grabaciones")}
                                    for m in mitades if m in d["grafos"]},
                        "grafos": d["grafos"], "modelo": ", ".join(d["modelos"])}}


# ── Lean ────────────────────────────────────────────────────────────────────
def _s(texto: str) -> str:
    return json.dumps(texto, ensure_ascii=False)


def _volcados_de(rama: str, cache: str) -> list:
    """El volcado de la rama y los de sus casos compilados solos."""
    if not os.path.isdir(cache):
        return []
    patron = re.compile(r"^%s(-\d+)?\.tsv$" % re.escape(rama))
    return sorted(os.path.join(cache, f) for f in os.listdir(cache) if patron.match(f))


def compilar(rama: str, codigos: list, describir: list, cache: str = CACHE) -> list:
    """Veredictos de la rama, y su volcado en `<cache>/<rama>.tsv`.

    EL QUE NO ELABORA JUNTO A LOS DEMÁS, SOLO, como en `ramas_con_mathlib_entera`:
    con más de cien formalizaciones por rama ya no se puede exigir que elaboren
    todas juntas (26-10-2026). Se compila con su número de caso y deja su
    volcado al lado, en `<rama>-<n>.tsv`."""
    os.makedirs(cache, exist_ok=True)
    for viejo in _volcados_de(rama, cache):
        os.remove(viejo)
    tsv = os.path.join(cache, rama + ".tsv")
    casos = ", ".join(_s("Caso%d" % i) for i in range(len(codigos)))
    describe = ", ".join(_s(x) for x in describir)
    cola = ["#volcar_usadas %s [%s] [%s]" % (_s(tsv.replace("\\", "/")), casos, describe)]
    veredictos = R.compilar_casos(codigos, cabecera=CABECERA, cola=cola)
    if not os.path.exists(tsv):
        raise SystemExit("%s: Lean no escribió el volcado (¿falla #volcar_usadas?)" % rama)
    for i, v in enumerate(veredictos):
        if v["estado"] != "SIN ELABORAR" or not codigos[i].strip():
            continue
        solo = os.path.join(cache, "%s-%d.tsv" % (rama, i))
        cola = ["#volcar_usadas %s [%s] [%s]" % (_s(solo.replace("\\", "/")),
                                                 _s("Caso%d" % i), describe)]
        veredictos[i] = dict(R.compilar_casos([codigos[i]], cabecera=CABECERA, cola=cola,
                                              primero=i)[0], solo=True)
    return veredictos


def leer_volcados(rama: str, cache: str = CACHE):
    """(decls, usos, info) de la rama, con los de sus casos compilados solos."""
    decls, usos, info = {}, collections.defaultdict(set), {}
    for ruta in _volcados_de(rama, cache):
        d, u, i = leer_usadas(ruta)
        decls.update(d)
        for k, v in u.items():
            usos[k] |= v
        info.update(i)
    return decls, usos, info


def construir_comandos() -> None:
    r = subprocess.run(["lake", "build", "MetamathProver.Verdad.Comprension"], cwd=str(RAIZ),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("no compila Verdad/Comprension.lean:\n" + (r.stdout + r.stderr)[-2000:])


# ── el censo ────────────────────────────────────────────────────────────────
def censar(reusar: bool = False, fuente: dict = None) -> dict:
    logging.disable(logging.WARNING)
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from scripts.verdad_en_lean import area_de_modulo, denotaciones, prefijos_de_area

    fuente = fuente or fuente_del_25_10()
    casos, ramas, grabadas = fuente["casos"], fuente["ramas"], fuente["grabadas"]
    censadas, cache = fuente["censadas"], fuente["cache"]
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    nodos = {s.id: s for s in g.skills}
    sort = {i: (s.metadata or {}).get("sort") for i, s in nodos.items()}
    modulo_nodo = {i: (s.metadata or {}).get("modulo") or "" for i, s in nodos.items()}
    den = denotaciones(g)
    denotadas = {d for ds in den.values() for d in ds}
    quien_denota = collections.defaultdict(list)
    for c, ds in sorted(den.items()):
        for d in ds:
            quien_denota[d].append(c)
    prefijos = prefijos_de_area()

    # ── Lean: veredictos y volcados ────────────────────────────────────────
    ruta_v = os.path.join(cache, "veredictos.json")
    veredictos = {}
    if reusar and os.path.exists(ruta_v):
        veredictos = json.load(io.open(ruta_v, encoding="utf-8"))
        # una caché de otra tanda (A sola, y ya está B) no vale
        if any(len(veredictos.get(r, ())) != len(casos) for r in censadas):
            print("  la caché no es de estas %d consultas: se compila" % len(casos))
            veredictos = {}
    if not veredictos:
        construir_comandos()
        for rama in censadas:
            t0 = time.time()
            veredictos[rama] = compilar(rama, ramas[rama][0], sorted(denotadas), cache)
            print("  %-16s %s  (%.0f s)" % (rama, dict(collections.Counter(
                v["estado"] for v in veredictos[rama])), time.time() - t0), flush=True)
        json.dump(veredictos, io.open(ruta_v, "w", encoding="utf-8"), indent=1,
                  ensure_ascii=False)
    volcados = {rama: leer_volcados(rama, cache) for rama in censadas}
    info = {}
    for _, _, inf in volcados.values():
        info.update(inf)

    # los mismos veredictos que la medición de la que sale el suelo, si la hay
    previos = fuente.get("previos")
    discrepancias = [(rama, i, previos[rama][i], v["estado"])
                     for rama in censadas for i, v in enumerate(veredictos[rama])
                     if previos and previos[rama][i] != v["estado"]]

    modulos_por_concepto = {c: {info[d]["modulo"] for d in ds
                                if d in info and info[d]["modulo"] != "?"}
                            for c, ds in den.items()}
    faltan = sorted(d for d in denotadas if info.get(d, {}).get("clase") == "falta")

    rng = random.Random(SEMILLA)
    por_sort = collections.defaultdict(list)
    for i in sorted(nodos):
        por_sort[sort[i]].append(i)

    detalle, huecos = [], collections.defaultdict(lambda: {"consultas": [], "ramas": set()})
    juicios, nulos, ajenos = [], [], collections.Counter()
    pareo_nombres = collections.Counter()
    emparejamiento_ok = 0
    for q, consulta in enumerate(casos):
        # la consulta que le llegó al Núcleo, ya traducida. En el banco puede
        # faltar la grabación de una rama: la consulta que no llegó a formalizar
        grabs = [grabadas[c][q] for c in grabadas if grabadas[c][q]]
        consulta_en = grabs[0]["consulta"] if grabs else ""
        matched = n._match_skills_to_query(consulta_en, g) if consulta_en else []
        elegidos = matched[:ELEGIDOS]
        reproduce = bool(grabs) and all(x["skills"] == elegidos for x in grabs)
        emparejamiento_ok += reproduce
        ofrecidos = n._nombres_mathlib(matched, consulta_en, g) if consulta_en else {}
        nombres = []
        for v in ofrecidos.values():
            for x in v.split(","):
                if x.strip() and x.strip() not in nombres:
                    nombres.append(x.strip())

        porrama = {}
        for rama in censadas:
            decls, usos, inf = volcados[rama]
            enun, prueba = partir("Caso%d" % q, decls, usos)
            ve, vp = vocabulario(enun, info, denotadas), vocabulario(prueba, info, denotadas)
            porrama[rama] = {"estado": veredictos[rama][q]["estado"],
                             "enunciado": sorted(ve), "prueba": sorted(vp - ve),
                             "elabora": bool(enun),
                             "nombres_usados": [x for x in nombres if usa(x, ve | vp)]}

        verifican = [r for r in censadas if porrama[r]["estado"] == "SUCCESS"]
        elaboran = [r for r in censadas if porrama[r]["elabora"]]
        if verifican:
            ref = "verifican: " + ", ".join(verifican)
            usadas = set().union(*(set(porrama[r]["enunciado"]) | set(porrama[r]["prueba"])
                                   for r in verifican))
            enunciados = set().union(*(set(porrama[r]["enunciado"]) for r in verifican))
            codigo = "\n".join(ramas[r][0][q] for r in verifican)
        elif elaboran:
            ref = "ninguna verifica; elaboran: " + ", ".join(elaboran)
            usadas = set().union(*(set(porrama[r]["enunciado"]) for r in elaboran))
            enunciados = usadas
            codigo = "\n".join(ramas[r][0][q] for r in elaboran)
        else:
            ref, usadas, enunciados, codigo = "ninguna elabora", set(), set(), ""

        # el primer tramo, y su nulo
        juzgados = []
        for nodo in elegidos:
            p, por = (pertinencia(nodo, sort.get(nodo), den, prefijos, modulo_nodo.get(nodo),
                                  usadas, info, codigo) if usadas else (None, "sin referencia"))
            # el juicio laxo solo cambia a los conceptos; a los demás los deja
            laxo = cercania(nodo, sort.get(nodo), den, usadas, info) if usadas else None
            laxo = p if laxo is None else (bool(p) or laxo)
            juzgados.append({"id": nodo, "clase": sort.get(nodo), "pertinente": p, "por": por,
                             "mismo_modulo": laxo})
            if p is None:
                continue
            juicios.append((sort.get(nodo), p, laxo))
            if not p:
                ajenos[nodo] += 1
            acierto = acierto_laxo = 0
            for _ in range(SORTEOS):
                otro = rng.choice(por_sort[sort[nodo]])
                po, _ = pertinencia(otro, sort[otro], den, prefijos, modulo_nodo.get(otro),
                                    usadas, info, codigo)
                lo = cercania(otro, sort[otro], den, usadas, info)
                acierto += bool(po)
                acierto_laxo += bool(po) or bool(lo)
            nulos.append((sort.get(nodo), acierto / SORTEOS, acierto_laxo / SORTEOS))

        # el vocabulario, pareado nombre a nombre
        for x in nombres:
            con = x in porrama["completo"]["nombres_usados"]
            solo = x in porrama["modelo-solo"]["nombres_usados"]
            pareo_nombres["ofrecidos"] += 1
            pareo_nombres["usado_en_completo"] += con
            pareo_nombres["usado_por_el_modelo_solo"] += solo
            # la vara del ruido: sin reparación recibe el mismo prompt, si se corrió
            if "sin-reparacion" in porrama:
                con2 = x in porrama["sin-reparacion"]["nombres_usados"]
                pareo_nombres["usado_en_sin_reparacion"] += con2
                pareo_nombres["mismo_prompt_discrepan"] += con != con2
            # el nulo de la rama sin vocabulario, si se corrió: el banco no la tiene
            if "sin-vocabulario" in porrama:
                sin = x in porrama["sin-vocabulario"]["nombres_usados"]
                pareo_nombres["usado_sin_ofrecer"] += sin
                pareo_nombres["completo_si_sin_vocabulario_no"] += con and not sin
                pareo_nombres["sin_vocabulario_si_completo_no"] += sin and not con

        faltantes = sorted(k for k in enunciados if k not in denotadas)
        if verifican:
            for k in faltantes:
                huecos[k]["consultas"].append(q)
                huecos[k]["ramas"].update(r for r in verifican if k in porrama[r]["enunciado"])
        detalle.append({
            **({"id": fuente["ids"][q]} if fuente.get("ids") else {}),
            "consulta": consulta, "consulta_en": consulta_en,
            "emparejamiento": {"elegidos": elegidos, "todos": matched,
                               "como_se_grabo": reproduce},
            "nombres_ofrecidos": {k: [x.strip() for x in v.split(",")]
                                  for k, v in ofrecidos.items()},
            "referencia": ref, "nodos": juzgados, "ramas": porrama,
            "huecos": faltantes if verifican else [],
            "sin_verificar_pide": faltantes if not verifican else [],
        })

    # ── los números ────────────────────────────────────────────────────────
    estados = {r: [v["estado"] for v in veredictos[r]] for r in censadas}
    fallos = collections.Counter()
    inexistentes = []
    for r in censadas:
        for q, v in enumerate(veredictos[r]):
            t = clasificar_fallo(v["estado"], v["primer_error"])
            detalle[q]["ramas"][r]["fallo"] = t
            if t:
                fallos[t] += 1
            if nombre_inexistente(v["primer_error"]):
                inexistentes.append({"rama": r, "consulta": casos[q],
                                     "nombre": nombre_inexistente(v["primer_error"])})
    por_clase = {}
    for s in sorted({j[0] for j in juicios}):
        js = [j for j in juicios if j[0] == s]
        ns = [x for x in nulos if x[0] == s]
        por_clase[s] = {"juzgados": len(js), "pertinentes": sum(j[1] for j in js),
                        "tasa": round(sum(j[1] for j in js) / len(js), 3),
                        "nulo": round(sum(x[1] for x in ns) / len(ns), 3),
                        "mismo_modulo": sum(bool(j[2]) for j in js),
                        "tasa_mismo_modulo": round(sum(bool(j[2]) for j in js) / len(js), 3),
                        "nulo_mismo_modulo": round(sum(x[2] for x in ns) / len(ns), 3)}
    propuestas = []
    for k, h in huecos.items():
        i = info.get(k, {})
        propuestas.append({
            "constante": k, "modulo": i.get("modulo", "?"), "clase": i.get("clase", "?"),
            "area": area_de_modulo(i.get("modulo", "")),
            "consultas": [casos[q] for q in h["consultas"]],
            "n_consultas": len(h["consultas"]), "ramas": sorted(h["ramas"]),
            "conceptos_afines": afines(i.get("modulo", ""), modulos_por_concepto),
            "elegidos_por_la_consulta": sorted({e for q in h["consultas"]
                                                for e in detalle[q]["emparejamiento"]["elegidos"]
                                                if sort.get(e) == "CONCEPTO"}),
        })
    propuestas.sort(key=lambda p: (-p["n_consultas"], -len(p["ramas"]), p["constante"]))
    # la fontanería sale de las propuestas, a su propia lista
    fontaneria_vista = [dict(p, tipo=fontaneria(p["constante"])) for p in propuestas
                        if fontaneria(p["constante"])]
    propuestas = [p for p in propuestas if not fontaneria(p["constante"])]

    ruido = {}
    if "sin-reparacion" in estados:
        ruido["completo_vs_sin_reparacion"] = parear(estados["completo"],
                                                     estados["sin-reparacion"])
    if "sin-vocabulario" in estados:
        ruido["completo_vs_sin_vocabulario"] = parear(estados["completo"],
                                                      estados["sin-vocabulario"])
        ruido["sin_reparacion_vs_sin_vocabulario"] = parear(estados["sin-reparacion"],
                                                            estados["sin-vocabulario"])
    if "sin-reparacion" in estados:
        # dos grabaciones que faltan no son dos códigos idénticos
        ruido["codigo_identico_completo_y_sin_reparacion"] = sum(
            bool(a.strip()) and a.strip() == b.strip()
            for a, b in zip(ramas["completo"][0], ramas["sin-reparacion"][0]))

    salida = {
        "que_mide": fuente["que_mide"],
        "nulo": {"primer_tramo": "el mismo juicio sobre nodos al azar de la misma "
                                 "clase (%d sorteos por nodo, semilla %d)" % (SORTEOS, SEMILLA),
                 "vocabulario": ("los mismos nombres en la rama sin vocabulario, "
                                 "donde no se ofrecieron" if "sin-vocabulario" in censadas
                                 else "no hay rama sin vocabulario: la vara es lo que "
                                      "discrepan completo y sin-reparacion"
                                 if "sin-reparacion" in censadas
                                 else "sin vara: no se corrieron ni la rama sin "
                                      "vocabulario ni la sin reparacion"),
                 "ruido": "completo y sin-reparacion reciben el mismo prompt en la "
                          "primera formalizacion"},
        "fecha": time.strftime("%Y-%m-%d"),
        "fuentes": fuente["fuentes"],
        "reglas": {
            "vocabulario": "constantes de Mathlib.* que no son instancias, mas las "
                           "de fuera que denota algun concepto",
            "uso_de_un_nombre": "tal cual o como espacio de nombres de una constante usada",
            "referencia": "las ramas cuya primera formalizacion verifica; si ninguna, "
                          "los enunciados de las que elaboran",
            "hueco": "constante del enunciado de una formalizacion que verifica que "
                     "ningun concepto denota",
            "fontaneria": "coerciones (*.coe, ↑), proyecciones de clases de notacion, "
                          "mixins y empaquetado (*Cat.of): aparte de las propuestas",
        },
        "formalizaciones": {
            "total": sum(len(v) for v in estados.values()),
            "por_rama": {r: dict(collections.Counter(estados[r])) for r in censadas},
            # None: no hay medición previa con la que comparar (el banco)
            "como_ramas_con_mathlib_entera": not discrepancias if previos else None,
            "discrepancias": [{"rama": r, "consulta": casos[i], "antes": a, "ahora": b}
                              for r, i, a, b in discrepancias],
            "fallos": dict(fallos.most_common()),
            "nombres_que_no_existen": inexistentes,
        },
        "ruido_de_muestreo": ruido,
        "primer_tramo": {
            "emparejamiento_reproducido": emparejamiento_ok, "consultas": len(casos),
            "elegidos": len(casos) * ELEGIDOS, "juzgados": len(juicios),
            "pertinentes": sum(j[1] for j in juicios),
            "tasa": round(sum(j[1] for j in juicios) / max(1, len(juicios)), 3),
            "nulo": round(sum(x[1] for x in nulos) / max(1, len(nulos)), 3),
            "mismo_modulo": sum(bool(j[2]) for j in juicios),
            "tasa_mismo_modulo": round(sum(bool(j[2]) for j in juicios) / max(1, len(juicios)), 3),
            "nulo_mismo_modulo": round(sum(x[2] for x in nulos) / max(1, len(nulos)), 3),
            "por_clase": por_clase,
            "ajenos": [{"id": k, "veces": v, "clase": sort.get(k)}
                       for k, v in sorted(ajenos.items(), key=lambda kv: (-kv[1], kv[0]))],
        },
        "vocabulario": dict(pareo_nombres, consultas_con_nombres=sum(
            1 for d in detalle if d["nombres_ofrecidos"])),
        "huecos": {"constantes": len(propuestas),
                   "consultas_con_hueco": sum(1 for d in detalle
                                              if any(not fontaneria(k) for k in d["huecos"])),
                   "consultas_que_verifican": sum(1 for d in detalle
                                                  if d["referencia"].startswith("verifican")),
                   "propuestas": propuestas,
                   "fontaneria": [{"constante": p["constante"], "tipo": p["tipo"],
                                   "n_consultas": p["n_consultas"]} for p in fontaneria_vista]},
        "denotacion": {"nombres": len(denotadas), "no_existen_en_este_mathlib": faltan},
        "detalle": detalle,
    }
    # EL SUELO, DOS VECES. La línea base ya compiló el código del modelo tal
    # cual; aquí se compila con `relaxedAutoImplicit false`. Si no coinciden,
    # algún éxito del suelo se apoyaba en un nombre ligado como variable.
    if fuente.get("suelo_tal_cual"):
        distintos = [{"id": fuente["ids"][i], "linea_base": tc.split(".")[-1], "censo": e}
                     for i, (tc, e) in enumerate(zip(fuente["suelo_tal_cual"],
                                                     estados["modelo-solo"]))
                     if tc.endswith("SUCCESS") != (e == "SUCCESS")]
        salida["formalizaciones"]["suelo_como_la_linea_base"] = {
            "iguales": len(casos) - len(distintos), "distintos": distintos}
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()
    except Exception:                                          # noqa: BLE001
        pass
    return salida


def informe(s: dict) -> None:
    f = s["formalizaciones"]
    print("\n=== %d formalizaciones (primera de cada rama, con Mathlib entera) ===" % f["total"])
    for r, c in f["por_rama"].items():
        print("  %-16s %s" % (r, c))
    if f["como_ramas_con_mathlib_entera"] is not None:
        print("  los mismos veredictos que ramas_con_mathlib_entera: %s"
              % ("sí" if f["como_ramas_con_mathlib_entera"] else "NO: %s" % f["discrepancias"]))
    if "suelo_como_la_linea_base" in f:
        x = f["suelo_como_la_linea_base"]
        print("  el suelo, como lo compiló la línea base: %d iguales%s" % (
            x["iguales"], "; distintos: %s" % ", ".join(d["id"] for d in x["distintos"])
            if x["distintos"] else ""))
    print("  cómo fallan: %s" % ", ".join("%s %d" % kv for kv in f["fallos"].items()))
    for x in f["nombres_que_no_existen"]:
        print("    %-16s %-44s %s" % (x["rama"], x["nombre"], x["consulta"][12:70]))
    rd = s["ruido_de_muestreo"]
    print("\n=== el ruido de muestreo frente al vocabulario ===")
    for k, v in rd.items():
        if isinstance(v, dict):
            print("  %-36s %d contra %d · p=%.3f" % (k, v["rescata"], v["rompe"], v["p_mcnemar"]))
    if "codigo_identico_completo_y_sin_reparacion" in rd:
        print("  código idéntico entre completo y sin-reparacion: %d de %d"
              % (rd["codigo_identico_completo_y_sin_reparacion"], s["primer_tramo"]["consultas"]))
    elif not rd:
        print("  (sin rama con el mismo prompt: no se mide)")
    p = s["primer_tramo"]
    print("\n=== el primer tramo: los nodos que elige la consulta ===")
    print("  emparejamiento reproducido en %d de %d consultas" % (
        p["emparejamiento_reproducido"], p["consultas"]))
    print("  %d elegidos · %d juzgables · %d pertinentes (%.1f %%) · nulo %.1f %%" % (
        p["elegidos"], p["juzgados"], p["pertinentes"], 100 * p["tasa"], 100 * p["nulo"]))
    print("  con el juicio laxo (un concepto que denota algo del mismo módulo): "
          "%d (%.1f %%) · nulo %.1f %%" % (p["mismo_modulo"], 100 * p["tasa_mismo_modulo"],
                                         100 * p["nulo_mismo_modulo"]))
    for c, v in p["por_clase"].items():
        print("    %-10s %2d de %2d (%.0f %%) · nulo %.0f %%   laxo %2d (%.0f %%) · nulo %.0f %%" % (
            c, v["pertinentes"], v["juzgados"], 100 * v["tasa"], 100 * v["nulo"],
            v["mismo_modulo"], 100 * v["tasa_mismo_modulo"], 100 * v["nulo_mismo_modulo"]))
    print("  ajenos que más se repiten:", ", ".join(
        "%s ×%d" % (a["id"], a["veces"]) for a in p["ajenos"][:8]))
    v = s["vocabulario"]
    print("\n=== el vocabulario ofrecido ===")
    print("  %d nombres en %d consultas · usados: completo %d · sin-reparacion %s · "
          "sin ofrecerlos %s · modelo solo %d" % (
              v.get("ofrecidos", 0), v["consultas_con_nombres"], v.get("usado_en_completo", 0),
              v.get("usado_en_sin_reparacion", "—"), v.get("usado_sin_ofrecer", "—"),
              v.get("usado_por_el_modelo_solo", 0)))
    print("  con vocabulario sí y sin él no: %s · al revés: %s · mismo prompt, discrepan: %s" % (
        v.get("completo_si_sin_vocabulario_no", "—"), v.get("sin_vocabulario_si_completo_no", "—"),
        v.get("mismo_prompt_discrepan", "—")))
    h = s["huecos"]
    print("\n=== los huecos: lo que piden los enunciados y ningún concepto denota ===")
    print("  %d constantes en %d de las %d consultas que verifican" % (
        h["constantes"], h["consultas_con_hueco"], h["consultas_que_verifican"]))
    for x in h["propuestas"][:25]:
        print("  %2d  %-34s %-44s %s" % (
            x["n_consultas"], x["constante"], x["modulo"],
            ", ".join(a["concepto"] for a in x["conceptos_afines"]) or "—"))
    if h.get("fontaneria"):
        print("  aparte, fontanería (no se cura): %s" % ", ".join(
            "%s (%s)" % (x["constante"], x["tipo"]) for x in h["fontaneria"]))
    if s["denotacion"]["no_existen_en_este_mathlib"]:
        print("\n  nombres denotados que no existen en este Mathlib:",
              ", ".join(s["denotacion"]["no_existen_en_este_mathlib"]))


def salida_del_banco(mitades: str = "AB"):
    """El censo de la tanda del banco; el de una mitad sola, aparte."""
    from scripts import tanda_de_la_transicion as T
    return dato("censo_del_banco%s.json" % T.sufijo(mitades))


def main(reusar: bool, banco: bool = False, mitades: str = "AB", salida=None) -> int:
    s = censar(reusar, fuente_del_banco(mitades) if banco else None)
    informe(s)
    salida = salida or (salida_del_banco(mitades) if banco else SALIDA)
    json.dump(s, io.open(salida, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n-> %s" % salida)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reusar", action="store_true", help="no vuelve a compilar")
    ap.add_argument("--banco", action="store_true",
                    help="la tanda del banco (26-10-2026) en lugar de la del 25-10")
    ap.add_argument("--mitades", default="AB",
                    help="del banco, A, B, AB o R, la repetición de A (def. AB)")
    ap.add_argument("--salida", default=None, help="dónde escribir (def. la de cada tanda)")
    a = ap.parse_args()
    raise SystemExit(main(a.reusar, a.banco, a.mitades, a.salida))
