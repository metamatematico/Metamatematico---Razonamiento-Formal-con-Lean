# -*- coding: utf-8 -*-
"""Los lazos del carcaj (10-11-2026): ¿está el grafo de conceptos dentro de una
arquitectura de retroalimentación que apoye a los modelos, o solo explica?

LA PREGUNTA
-----------
El usuario pidió comprobar que el carcaj curado a mano no sirva solo para la
explicación al alumno, sino que apoye a los modelos que el sistema lleva dentro
—el formalizador, el que repara, el que ordena la cascada— y que lo haga dentro
de un lazo: lo que Lean decide vuelve y cambia la consulta siguiente.

Un lazo tiene ida y vuelta. Aquí se miran las dos, con el código servido y con
lo que ya está grabado. No gasta API ni compila Lean.

PARTE A — LA IDA: qué entrega el carcaj a cada modelo
-----------------------------------------------------
Sobre las consultas del banco de la transición, con el código de verdad
(`Nucleo._find_relevant_context`):

    A1  nombres en el prompt del formalizador   ¿en cuántas consultas habla?
    A2  módulos de esos nombres en la cabecera  ¿cuántos añade?
    A3  las aristas en el prompt                (apagado: se dice qué llevaría)
    A4  el modelo, ¿usa los nombres?            con ellos y sin ellos, sobre
                                                los códigos grabados el 29-10
    A5  los veredictos servidos, con y sin el vocabulario, emparejados

PARTE B — LA IDA A LA CASCADA
-----------------------------
Sobre los enunciados de los 191 SORRY grabados: el orden de tácticas con el
grafo y sin él, y con la «táctica aprendida» y sin ella, tal como lo arma
`SolverCascade.orden_para` con el rankeador de producción.

PARTE C — LA VUELTA: qué escribe el sistema tras el veredicto, y quién lo lee
-----------------------------------------------------------------------------
Se comprueba leyendo el código (con `ast` y el texto de las funciones, para que
la afirmación caduque sola si el código cambia) y ejecutando el lazo de la
táctica aprendida con el orquestador de verdad.

PARTE D — EL TECHO DE UNA MEMORIA POR CONCEPTO
----------------------------------------------
El lazo que sí pasaría por el carcaj: lo que Lean verificó se guarda bajo los
conceptos de su enunciado, y a una consulta nueva se le ofrece lo que usaron
las pruebas verificadas de sus mismos conceptos. Se mide su techo con las
pruebas que Lean verificó el 29-10, dejando fuera cada vez la que se evalúa:

    control        los 20 teoremas más usados por las OTRAS pruebas
                   (una memoria sin llave; es el control del 07-11)
    por concepto   los 20 más usados por las otras pruebas, pesada cada una
                   por cuántos conceptos del grafo comparte con el enunciado
    llave barajada lo mismo, con los conceptos de las otras pruebas repartidos
                   al azar entre ellas (200 veces): lo que da tener UNA llave
                   cualquiera
    por libro      lo mismo con el libro como llave: no es del grafo, y en el
                   uso real no existe (el alumno no dice de qué libro es)

Dos llaves del grafo: los conceptos que el emparejador saca de la CONSULTA (lo
que hay al escribir el prompt) y los que anclan el ENUNCIADO formal (lo que hay
cuando queda un `sorry`).

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
La memoria por concepto merece un piloto con API solo si, con alguna de las dos
llaves, acierta (al menos un teorema usado entre los 20) en MÁS pruebas que el
control, con McNemar exacto p < 0,05, y por encima de la llave barajada. Si no,
el carcaj como llave no añade nada a una memoria sin llave, y no se construye.

    python -m scripts.lazos_del_carcaj            # todo
    python -m scripts.lazos_del_carcaj --parte D  # una parte
"""
from __future__ import annotations

import argparse
import ast
import collections
import io
import json
import os
import random
import re
import statistics
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

SALIDA = os.path.join(RAIZ, "data", "lazos_del_carcaj_2026-11-10.json")
BANCO = os.path.join(RAIZ, "data", "banco_de_la_transicion.json")
CAMPANA = {s: os.path.join(RAIZ, "data", "campana_banco_curado_%s_2026-10-29.json" % s)
           for s in ("a", "b")}
SIN_VOCABULARIO = os.path.join(
    RAIZ, "data", "campana_banco_curado_sin_vocabulario_2026-10-30.json")
K = 20
BARAJAS = 200
SEMILLA = 20261110


def leer() -> dict:
    if os.path.exists(SALIDA):
        return json.load(io.open(SALIDA, encoding="utf-8"))
    return {}


def guardar(d: dict) -> None:
    from nucleo.graph.huella import huella_viva
    d["que_mide"] = ("la ida y la vuelta entre el carcaj de conceptos y los modelos"
                     " del camino servido; sin API y sin Lean")
    d["fecha"] = "2026-11-10"
    d["grafo"] = huella_viva()
    with io.open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


def mcnemar(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def nucleo_sin_modelo():
    """El núcleo con su grafo, sin modelo ni Lean: lo que hace falta para la ida."""
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    n._set_theory_pillar = None
    Nucleo._load_foundational_skills(n)
    return n


def estado(v) -> str:
    return str(v or "").split(".")[-1] or "VACIO"


def filas_completo() -> dict:
    out = {}
    for s, p in CAMPANA.items():
        for f in json.load(io.open(p, encoding="utf-8"))["filas"]:
            out.setdefault(f["id"], f)
    return out


def filas_sin_vocabulario() -> dict:
    return {f["id"]: f for f in
            json.load(io.open(SIN_VOCABULARIO, encoding="utf-8"))["filas"]}


def contextos(n) -> dict:
    """id -> lo que el carcaj entrega a esa consulta. Se guarda en disco: la
    traducción local tarda, y las partes A y D leen lo mismo."""
    d = leer()
    if d.get("contextos"):
        return d["contextos"]
    from nucleo.core import Nucleo
    banco = json.load(io.open(BANCO, encoding="utf-8"))["consultas"]
    out = {}
    for i, c in enumerate(banco):
        texto = c.get("es") or c.get("en") or ""
        ctx = Nucleo._find_relevant_context(n, texto, n._graph)
        nombres = ctx.get("mathlib_verificado") or {}
        mods = Nucleo._modulos_de_los_nombres(n, ctx)
        out[c["id"]] = {
            "conceptos": list(ctx.get("relevant_skills") or []),
            "nombres": {k: [p.strip() for p in v.split(",") if p.strip()]
                        for k, v in nombres.items()},
            "modulos": list(mods),
            "prerrequisitos": list(ctx.get("prerequisites") or []),
            "tacticas": list(ctx.get("suggested_tactics") or []),
            "estrategias": list(ctx.get("proof_strategies") or []),
            "compuesto": list(ctx.get("concepto_compuesto") or []),
            "fuente": c.get("fuente", ""),
        }
        if (i + 1) % 50 == 0:
            print("  contextos: %d de %d" % (i + 1, len(banco)), flush=True)
    d["contextos"] = out
    guardar(d)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# PARTE A — la ida al formalizador
# ═══════════════════════════════════════════════════════════════════════════
def _aparece(nombre: str, codigo: str) -> bool:
    """¿Está el nombre en el código? Entero, o su último tramo como palabra."""
    if nombre in codigo:
        return True
    corto = nombre.rsplit(".", 1)[-1]
    return bool(re.search(r"(?<![\w.])%s(?![\w])" % re.escape(corto), codigo))


def _cuerpo(codigo: str) -> str:
    """El código sin la cabecera de imports: un nombre en un `import` no es uso."""
    return "\n".join(l for l in (codigo or "").splitlines()
                     if not l.startswith(("import ", "open ", "set_option ")))


def parte_a(n) -> None:
    from nucleo.lean import client as _cl
    ctxs = contextos(n)
    comp, sinv = filas_completo(), filas_sin_vocabulario()
    N = len(ctxs)
    habla = [i for i, c in ctxs.items() if c["nombres"]]
    con_mod = [i for i, c in ctxs.items() if c["modulos"]]
    con_aristas = [i for i, c in ctxs.items()
                   if c["prerrequisitos"] or c["tacticas"] or c["estrategias"] or c["compuesto"]]
    mudo = [i for i, c in ctxs.items() if not c["conceptos"]]

    # A2: ¿cuántos de esos módulos NO trae ya la cabecera fija?
    fija = set(re.findall(r"^import (\S+)", getattr(_cl, "CABECERA_ESTRECHA", "") or "", re.M))
    if not fija:
        # la cabecera se lee del propio código grabado: los imports comunes a todos
        cab = [set(re.findall(r"^import (\S+)", f.get("codigo") or "", re.M))
               for f in comp.values() if f.get("codigo")]
        fija = set.intersection(*cab) if cab else set()
    # «No lo trae» es por transitividad: un módulo que la cabecera fija ya
    # importa de rebote no es nuevo aunque no lo nombre. Se cierra con el grafo
    # de imports de Mathlib (`A -> B` es «B importa A»).
    padres = collections.defaultdict(set)
    dot = os.path.join(RAIZ, "data", "mathlib_imports.dot")
    for a, b in re.findall(r'"([^"]+)" -> "([^"]+)"', io.open(dot, encoding="utf-8").read()):
        padres[b].add(a)
    alcanza, pila = set(fija), list(fija)
    while pila:
        for p in padres.get(pila.pop(), ()):
            if p not in alcanza:
                alcanza.add(p)
                pila.append(p)
    nuevos = {i: [m for m in ctxs[i]["modulos"] if m not in alcanza] for i in con_mod}
    con_nuevos = [i for i, v in nuevos.items() if v]

    # A4: el modelo, ¿usa los nombres que el carcaj ofrece? Con y sin ofrecerlos.
    pares = [i for i in sinv if i in comp and i in ctxs and ctxs[i]["nombres"]
             and (comp[i].get("codigo") or "").strip() and (sinv[i].get("codigo") or "").strip()]
    ofrecidos = usados_con = usados_sin = 0
    cons_con = cons_sin = 0
    for i in pares:
        noms = sorted({x for v in ctxs[i]["nombres"].values() for x in v})
        c1, c0 = _cuerpo(comp[i]["codigo"]), _cuerpo(sinv[i]["codigo"])
        u1 = sum(_aparece(x, c1) for x in noms)
        u0 = sum(_aparece(x, c0) for x in noms)
        ofrecidos += len(noms)
        usados_con += u1
        usados_sin += u0
        cons_con += bool(u1)
        cons_sin += bool(u0)

    # A5: los veredictos SERVIDOS (cabecera recortada), emparejados.
    comunes = [i for i in sinv if i in comp]
    trans = collections.Counter((estado(comp[i]["veredicto"]), estado(sinv[i]["veredicto"]))
                                for i in comunes)

    def cuenta(rama, e):
        return sum(1 for i in comunes if estado(rama[i]["veredicto"]) == e)

    err_solo_sin = sum(v for (a, b), v in trans.items() if b == "ERROR" and a != "ERROR")
    err_solo_con = sum(v for (a, b), v in trans.items() if a == "ERROR" and b != "ERROR")
    exi_solo_con = sum(v for (a, b), v in trans.items() if a == "SUCCESS" and b != "SUCCESS")
    exi_solo_sin = sum(v for (a, b), v in trans.items() if b == "SUCCESS" and a != "SUCCESS")

    # LA MISMA LECTURA DONDE LA CABECERA NO INTERVIENE. En lo servido las dos
    # ramas difieren en dos cosas a la vez: los nombres y sus módulos en la
    # cabecera. La comparación simétrica del 30-10 compiló las dos con Mathlib
    # entero; ahí solo queda el efecto de los nombres.
    sim = json.load(io.open(os.path.join(
        RAIZ, "data", "comparacion_simetrica_sin_vocabulario_2026-10-30.json"),
        encoding="utf-8"))["detalle"]
    ts = collections.Counter((v["completo"], v["sin-vocabulario"]) for v in sim.values())
    ent_solo_sin = sum(v for (a, b), v in ts.items() if b == "ERROR" and a != "ERROR")
    ent_solo_con = sum(v for (a, b), v in ts.items() if a == "ERROR" and b != "ERROR")

    res = {
        "consultas": N,
        "A1_nombres_en_el_prompt": {
            "habla": len(habla), "calla": N - len(habla),
            "sin_ningun_concepto": len(mudo),
            "nombres_por_consulta_mediana": statistics.median(
                [sum(len(v) for v in ctxs[i]["nombres"].values()) for i in habla]) if habla else 0},
        "A2_modulos_en_la_cabecera": {
            "consultas_con_modulos": len(con_mod),
            "consultas_con_modulos_que_la_cabecera_fija_no_trae": len(con_nuevos),
            "modulos_nuevos_mediana": statistics.median(
                [len(nuevos[i]) for i in con_nuevos]) if con_nuevos else 0,
            "cabecera_fija": sorted(fija),
            "modulos_que_la_cabecera_fija_alcanza": len(alcanza)},
        "A3_aristas_en_el_prompt_de_sistema": {
            "estado": ("corre y no está medido: `LLMClient.generate` pone el contexto"
                       " entero en el prompt de sistema de cada llamada"
                       " (contexto_del_grafo_en_el_sistema); el bloque rotulado del"
                       " prompt de formalización sí está apagado"),
            "consultas_con_algun_concepto": N - len(mudo),
            "consultas_con_prerrequisitos_tacticas_o_estrategias": len(con_aristas),
            "conjuntos_distintos": {
                k: len({tuple(c[k]) for c in ctxs.values()})
                for k in ("prerrequisitos", "tacticas", "estrategias")},
            "el_conjunto_mas_repetido": {
                k: collections.Counter(tuple(c[k]) for c in ctxs.values()).most_common(1)[0][1]
                for k in ("prerrequisitos", "tacticas", "estrategias")}},
        "A4_uso_de_los_nombres": {
            "consultas_emparejadas_donde_el_carcaj_habla": len(pares),
            "nombres_ofrecidos": ofrecidos,
            "aparecen_en_el_codigo_con_ofrecerlos": usados_con,
            "aparecen_en_el_codigo_sin_ofrecerlos": usados_sin,
            "consultas_que_usan_alguno_con": cons_con,
            "consultas_que_usan_alguno_sin": cons_sin},
        "A5_veredictos_servidos_emparejados": {
            "n": len(comunes),
            "completo": {e: cuenta(comp, e) for e in ("SUCCESS", "SORRY", "ERROR")},
            "sin_vocabulario": {e: cuenta(sinv, e) for e in ("SUCCESS", "SORRY", "ERROR")},
            "ERROR_solo_sin_vocabulario": err_solo_sin,
            "ERROR_solo_con_vocabulario": err_solo_con,
            "p_ERROR": round(mcnemar(err_solo_con, err_solo_sin), 4),
            "SUCCESS_solo_con_vocabulario": exi_solo_con,
            "SUCCESS_solo_sin_vocabulario": exi_solo_sin,
            "p_SUCCESS": round(mcnemar(exi_solo_con, exi_solo_sin), 4),
            "los_ERROR_solo_sin_vocabulario_acaban_con_el_en": dict(collections.Counter(
                a for (a, b), v in trans.items() if b == "ERROR" and a != "ERROR"
                for _ in range(v))),
            "los_ERROR_solo_con_vocabulario_acaban_sin_el_en": dict(collections.Counter(
                b for (a, b), v in trans.items() if a == "ERROR" and b != "ERROR"
                for _ in range(v))),
            "con_mathlib_entero_en_las_dos_ramas": {
                "n": len(sim),
                "completo_ERROR": sum(v for (a, b), v in ts.items() if a == "ERROR"),
                "sin_vocabulario_ERROR": sum(v for (a, b), v in ts.items() if b == "ERROR"),
                "ERROR_solo_sin_vocabulario": ent_solo_sin,
                "ERROR_solo_con_vocabulario": ent_solo_con,
                "p_ERROR": round(mcnemar(ent_solo_con, ent_solo_sin), 4)},
            "nota": ("lectura hecha después, no la regla de la campaña, y una entre"
                     " varias. Lo servido son los estados que Lean dio con la cabecera"
                     " recortada, antes del reintento con Mathlib entero del 07-11 y sin"
                     " el juez; ahí las ramas difieren en los nombres Y en sus módulos."
                     " Con Mathlib entero en las dos solo difieren en los nombres. La"
                     " cifra que decide (107 contra 107) es esa segunda, con el juez")},
    }
    d = leer()
    d["parte_a"] = res
    guardar(d)
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ═══════════════════════════════════════════════════════════════════════════
# PARTE B — la ida a la cascada
# ═══════════════════════════════════════════════════════════════════════════
def parte_b(n) -> None:
    from nucleo.lean.solver_cascade import SolverCascade, TacticRanker
    from scripts.cerrar_los_sorry_grabados import casos as casos_sorry
    from scripts.techo_del_lazo_con_el_grafo import enunciados_y_pruebas
    from nucleo.multi_agent.colimit_agents import domain_default_tactic
    from nucleo.multi_agent.specialized_agent import classify_query

    ranker = TacticRanker()
    con = SolverCascade.__new__(SolverCascade)
    sin = SolverCascade.__new__(SolverCascade)
    for c, g in ((con, n._graph), (sin, None)):
        SolverCascade.__init__(c, None, graph=g)
        c.set_tactic_ranker(ranker if ranker.disponible else None)

    casos = casos_sorry()
    dif_grafo = dif_grafo_primera = dif_aprendida = dif_aprendida_primera = 0
    grafo_propone = 0
    dif_sin_ranker = 0
    con.set_tactic_ranker(None)
    sin.set_tactic_ranker(None)
    crudo = {}
    for c in casos:
        en, _ = enunciados_y_pruebas(c["codigo"])
        o1 = [t for t, _ in con.orden_para(en)]
        o0 = [t for t, _ in sin.orden_para(en)]
        crudo[c["clave"]] = (o1, o0)
        dif_sin_ranker += o1 != o0
        grafo_propone += bool(con._goal_analyzer._tactics_from_graph(en, n._graph))
    con.set_tactic_ranker(ranker if ranker.disponible else None)
    sin.set_tactic_ranker(ranker if ranker.disponible else None)
    conjuntos_distintos = 0
    # EL OBJETIVO NO ES EL MISMO EN LOS DOS CANALES. En fichero la cascada
    # recibe la declaración («theorem nombre …»); en la sesión, el estado que
    # imprime Lean, que no se grabó. Se mide con las dos lecturas: el enunciado
    # tal cual, y sin `theorem nombre`, que es lo más parecido a ese estado.
    cuerpo_propone = cuerpo_orden = cuerpo_primera = 0
    for c in casos:
        en, _ = enunciados_y_pruebas(c["codigo"])
        o1 = [t for t, _ in con.orden_para(en)]
        o0 = [t for t, _ in sin.orden_para(en)]
        dif_grafo += o1 != o0
        dif_grafo_primera += o1[:1] != o0[:1]
        conjuntos_distintos += set(o1) != set(o0)
        apr = domain_default_tactic(classify_query(c["consulta"]))
        oa = [t for t, _ in con.orden_para(en, domain_tactic=apr)]
        dif_aprendida += oa != o1
        dif_aprendida_primera += oa[:1] != o1[:1]
        m = re.search(r"\b(?:theorem|lemma|example)\b\s*[\w'.]*\s*", en)
        cuerpo = en[m.end():] if m else en
        cuerpo_propone += bool(con._goal_analyzer._tactics_from_graph(cuerpo, n._graph))
        c1 = [t for t, _ in con.orden_para(cuerpo)]
        c0 = [t for t, _ in sin.orden_para(cuerpo)]
        cuerpo_orden += c1 != c0
        cuerpo_primera += c1[:1] != c0[:1]
    res = {
        "enunciados": len(casos),
        "rankeador_disponible": bool(ranker.disponible),
        "el_grafo_propone_alguna_tactica": grafo_propone,
        "sin_rankeador_el_orden_cambia_con_el_grafo": dif_sin_ranker,
        "con_rankeador_el_orden_cambia_con_el_grafo": dif_grafo,
        "con_rankeador_cambia_la_primera_tactica": dif_grafo_primera,
        "el_conjunto_de_tacticas_cambia": conjuntos_distintos,
        "con_la_tactica_aprendida_el_orden_cambia": dif_aprendida,
        "con_la_tactica_aprendida_cambia_la_primera": dif_aprendida_primera,
        "sin_la_palabra_theorem": {
            "el_grafo_propone_alguna_tactica": cuerpo_propone,
            "con_rankeador_el_orden_cambia_con_el_grafo": cuerpo_orden,
            "con_rankeador_cambia_la_primera_tactica": cuerpo_primera},
        "nota": ("la cascada por estado prueba el bloque `first | …` entero en una"
                 " elaboración: el orden decide cuál gana si varias cierran, no si se"
                 " cierra. El estado que Lean imprime en la sesión no se grabó: se mide"
                 " con el enunciado tal cual (lo que ve la cascada en fichero) y sin"
                 " `theorem nombre` (lo más parecido al estado)."),
    }
    d = leer()
    d["parte_b"] = res
    guardar(d)
    print(json.dumps(res, ensure_ascii=False, indent=1))


# ═══════════════════════════════════════════════════════════════════════════
# PARTE C — la vuelta
# ═══════════════════════════════════════════════════════════════════════════
def _fuente(ruta: str) -> str:
    return io.open(os.path.join(RAIZ, ruta), encoding="utf-8").read()


def _funcion(texto: str, nombre: str) -> str:
    arbol = ast.parse(texto)
    for nodo in ast.walk(arbol):
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name == nombre:
            return ast.get_source_segment(texto, nodo) or ""
    return ""


def _llamadas(nombre: str, carpetas=("nucleo", "pages", "scripts"), sueltos=("app.py",)) -> list:
    """Dónde se LLAMA a `nombre` (no dónde se define), con `ast`."""
    out = []
    rutas = [os.path.join(RAIZ, s) for s in sueltos]
    for c in carpetas:
        for base, _dirs, fs in os.walk(os.path.join(RAIZ, c)):
            rutas += [os.path.join(base, f) for f in fs if f.endswith(".py")]
    for r in rutas:
        try:
            arbol = ast.parse(io.open(r, encoding="utf-8").read())
        except Exception:                                       # noqa: BLE001
            continue
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call):
                f = nodo.func
                if (isinstance(f, ast.Attribute) and f.attr == nombre) or \
                        (isinstance(f, ast.Name) and f.id == nombre):
                    out.append("%s:%d" % (os.path.relpath(r, RAIZ).replace(os.sep, "/"),
                                          nodo.lineno))
    return sorted(out)


def parte_c(n) -> None:
    res = vuelta()
    d = leer()
    d["parte_c"] = res
    guardar(d)
    print(json.dumps(res, ensure_ascii=False, indent=1))


def vuelta() -> dict:
    """La parte C, sin escribir nada: la relee `tests/test_lazos_del_carcaj.py`
    para que lo publicado caduque en cuanto el código deje de ser así."""
    core = _fuente("nucleo/core.py")
    via = _funcion(core, "_math_via_lean")

    # C1 · la memoria de experiencias: se escribe; ¿se guarda?, ¿se lee?
    guarda = [x for x in _llamadas("_save_memory")]
    lee = [x for x in _llamadas("get_best_for_query") if x.startswith(("nucleo/core", "app", "pages"))]
    escribe = [x for x in _llamadas("_record_lean_experience") + _llamadas("_record_experience")
               if x.startswith("nucleo/core")]

    # C2 · la «táctica aprendida»: ¿qué se apunta como táctica que funcionó?
    m = re.search(r"self\.report_lean_result\(\s*input_text\s*,\s*(\w+)", via)
    apuntada = m.group(1) if m else None
    es_la_del_area = bool(re.search(r"_domain_tactic\s*=\s*domain_default_tactic\(_area\)", via))

    # …y se ejecuta, con el orquestador de verdad
    from nucleo.multi_agent.orchestrator import MultiAgentOrchestrator
    from nucleo.multi_agent.colimit_agents import domain_default_tactic
    from nucleo.multi_agent.specialized_agent import classify_query
    try:
        orq = MultiAgentOrchestrator()
    except TypeError:
        orq = MultiAgentOrchestrator(None)
    q1 = "Demuestra que todo subgrupo de un grupo cíclico es cíclico"
    q2 = "Demuestra que un grupo de orden primo es cíclico"
    area = classify_query(q1)
    por_defecto = domain_default_tactic(area)
    antes = orq.mes_bridge.query_best_tactic(area, q2)
    # lo que hace `_math_via_lean` tras un VERIFICADO: apunta la táctica del área
    orq.record_solution(query=q1, tactic=por_defecto, lean_result="success", reward=1.0)
    despues = orq.mes_bridge.query_best_tactic(classify_query(q2), q2)
    persiste = any("mes_bridge" in x or "orchestrator" in x
                   for x in _llamadas("save") if x.startswith("nucleo/multi_agent"))

    # C3 · el pulgar del alumno
    pulgar = _funcion(core, "apply_feedback")
    pulgar_lee = "record.success_value = score" in pulgar

    # C4 · ¿algo vuelve a escribir en el grafo curado tras un veredicto?
    escribe_grafo = sorted(set(re.findall(r"self\._graph\.(add_\w+|remove_\w+)", via)))

    # C5 · el lazo que sí se cierra: medición -> decisor -> qué corre
    from nucleo.decisor import CAPACIDADES, Contexto, decidir
    plan = decidir(Contexto(consulta=q1, es_matematica=True))
    # `clasificacion_por_palabras_clave` no entra: el área la saca
    # `classify_query` de su propia tabla de palabras, no del carcaj
    del_grafo = ("nombres_de_mathlib_en_el_prompt", "contexto_del_grafo_en_el_sistema",
                 "contexto_estructural_en_el_prompt", "lo_que_lean_uso_en_el_grafo",
                 "etiquetado_phi")

    # C6 · lo que Lean usó, decodificado al grafo (10-11-2026, por la tarde):
    # ¿se decodifica en el camino servido?, ¿se apunta?, ¿y quién lee la traza?
    decodifica = "_cod.decodificar(" in via
    apunta = "_cod.apuntar(" in via
    lectores = [x for x in _llamadas("traza") if not x.startswith("nucleo/graph/codificacion")]
    lectores_servidos = [x for x in lectores if x.startswith(("nucleo/", "app", "pages"))]
    res = {
        "C1_memoria_de_experiencias": {
            "se_escribe_en": escribe,
            "se_guarda_en_disco_desde": guarda,
            "la_lee_el_camino_servido_desde": lee,
            "veredicto": ("se escribe en memoria, no se guarda y nada del camino servido"
                          " la lee" if not guarda and not lee else "revisar")},
        "C2_tactica_aprendida": {
            "variable_que_se_apunta_como_la_que_funciono": apuntada,
            "esa_variable_es_la_tactica_por_defecto_del_area": es_la_del_area,
            "ejecutado": {"area": area, "por_defecto_del_area": por_defecto,
                          "antes_de_apuntar": antes, "despues_de_apuntar": despues},
            "sobrevive_al_reinicio": persiste,
            "veredicto": ("apunta la táctica por defecto del área, no la que cerró; lo"
                          " «aprendido» es esa misma constante, y se pierde al reiniciar")},
        "C3_pulgar_del_alumno": {
            "cambia_un_registro_de_la_memoria": pulgar_lee,
            "veredicto": "cambia un registro de la memoria de C1, que nadie lee"},
        "C4_escrituras_en_el_grafo_tras_el_veredicto": escribe_grafo,
        "C5_medicion_decisor": {
            "capacidades": len(CAPACIDADES),
            "con_evidencia_leida_de_fichero": sum(1 for c in CAPACIDADES if c.evidencia),
            "del_grafo": {c.nombre: ("corre" if c in plan.activas else "no corre")
                          for c in CAPACIDADES if c.nombre in del_grafo},
            "veredicto": ("es el único lazo cerrado que alcanza al grafo: se mide, el"
                          " decisor lee la cifra y enciende o apaga. Lo cierra una"
                          " persona al lanzar la medición, no el sistema solo")},
        "C6_lo_que_lean_uso": {
            "se_decodifica_en_el_camino_servido": decodifica,
            "se_apunta_en_la_traza": apunta,
            "la_traza_la_lee": lectores,
            "la_lee_el_camino_servido_desde": lectores_servidos,
            "veredicto": ("vuelve de Lean al grafo para el alumno: lo que se enseña y se"
                          " dibuja sale de lo que Lean dice que usó. La traza la lee el"
                          " informe de curación; ningún modelo la lee, así que hacia los"
                          " modelos sigue sin haber vuelta"
                          if decodifica and apunta and lectores and not lectores_servidos
                          else "revisar")},
    }
    return res


# ═══════════════════════════════════════════════════════════════════════════
# PARTE D — el techo de una memoria por concepto
# ═══════════════════════════════════════════════════════════════════════════
def _top(pesos: dict, cuenta: collections.Counter, k: int) -> list:
    """Los k de más peso; a igual peso, el más usado por las otras, y el nombre."""
    return [u for u, _ in sorted(pesos.items(),
                                 key=lambda kv: (-kv[1], -cuenta[kv[0]], kv[0]))[:k]]


def parte_d(n) -> None:
    from scripts.techo_del_lazo_con_el_grafo import (
        Grafo, abiertos, enunciados_y_pruebas, fontaneria, filas)
    ctxs = contextos(n)
    g = Grafo()
    g.cargar_teoremas()
    vistas, casos = set(), []
    for f in filas():
        if (estado(f.get("veredicto")) == "SUCCESS" and (f.get("codigo") or "").strip()
                and f["consulta"] not in vistas):
            vistas.add(f["consulta"])
            cod = f["codigo"]
            abi = abiertos(cod)
            en, pr = enunciados_y_pruebas(cod)
            usados = {u for u in g.usados(pr, abi) if not fontaneria(u)}
            casos.append({
                "clave": f["clave"], "id": f["id"], "usados": usados,
                "enunciado": set(g.conceptos_de(en, abi)),
                "consulta": set((ctxs.get(f["id"]) or {}).get("conceptos") or []),
                "libro": {f["id"].split("|")[0]} if "|" in f["id"] else {"campaña"},
            })
    con = [c for c in casos if c["usados"]]
    total = collections.Counter(u for c in con for u in c["usados"])

    def acierta(c, llaves_de_las_otras, propia, cuenta) -> bool:
        pesos = collections.Counter()
        for o, ll in llaves_de_las_otras:
            w = len(propia & ll)
            if w:
                for u in o["usados"]:
                    pesos[u] += w
        return bool(c["usados"] & set(_top(pesos, cuenta, K)))

    filas_d, res = [], {}
    azar = random.Random(SEMILLA)
    for llave in ("consulta", "enunciado", "libro"):
        hits = hits_ctrl = 0
        solo_llave = solo_ctrl = 0
        baraja = 0.0
        con_llave = 0
        for c in con:
            otras = [o for o in con if o is not c]
            cuenta = collections.Counter(total)
            cuenta.subtract(c["usados"])
            ctrl = [u for u, k in sorted(cuenta.items(), key=lambda kv: (-kv[1], kv[0])) if k > 0][:K]
            a_ctrl = bool(c["usados"] & set(ctrl))
            propia = c[llave]
            a = acierta(c, [(o, o[llave]) for o in otras], propia, cuenta)
            con_llave += any(propia & o[llave] for o in otras)
            hits += a
            hits_ctrl += a_ctrl
            solo_llave += a and not a_ctrl
            solo_ctrl += a_ctrl and not a
            if llave != "libro":
                ll = [o[llave] for o in otras]
                s = 0
                for _ in range(BARAJAS):
                    azar.shuffle(ll)
                    s += acierta(c, list(zip(otras, ll)), propia, cuenta)
                baraja += s / BARAJAS
            filas_d.append({"clave": c["clave"], "llave": llave, "acierta": a, "control": a_ctrl})
        res[llave] = {
            "pruebas": len(con), "con_alguna_vecina_por_la_llave": con_llave,
            "acierta": hits, "control": hits_ctrl,
            "solo_la_llave": solo_llave, "solo_el_control": solo_ctrl,
            "p_mcnemar": round(mcnemar(solo_llave, solo_ctrl), 4),
            "llave_barajada": round(baraja, 1) if llave != "libro" else None,
        }
    gana = [ll for ll in ("consulta", "enunciado")
            if res[ll]["acierta"] > res[ll]["control"] and res[ll]["p_mcnemar"] < 0.05
            and res[ll]["acierta"] > (res[ll]["llave_barajada"] or 0)]
    out = {
        "pruebas_verificadas_unicas": len(casos),
        "con_al_menos_un_teorema_usado": len(con),
        "K": K, "barajas": BARAJAS, "semilla": SEMILLA,
        "por_llave": res,
        "regla": ("piloto con API solo si alguna llave del grafo acierta en más pruebas"
                  " que el control (McNemar exacto p < 0,05) y más que la llave barajada"),
        "veredicto": ("merece piloto: " + ", ".join(gana)) if gana else
                     "no merece piloto: el carcaj como llave no añade a una memoria sin llave",
        "filas": filas_d,
    }
    d = leer()
    d["parte_d"] = out
    guardar(d)
    print(json.dumps({k: v for k, v in out.items() if k != "filas"}, ensure_ascii=False, indent=1))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parte", default="A,B,C,D")
    a = ap.parse_args()
    n = nucleo_sin_modelo()
    partes = {"A": parte_a, "B": parte_b, "C": parte_c, "D": parte_d}
    for p in a.parte.upper().split(","):
        print("\n══ PARTE %s ══" % p, flush=True)
        partes[p.strip()](n)
    print("\nescrito -> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    sys.exit(main())
