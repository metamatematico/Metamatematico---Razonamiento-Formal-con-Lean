# -*- coding: utf-8 -*-
"""¿Traduciría mejor la consulta Claude que el traductor local? Con la vara de L1.

LA PREGUNTA (18-10-2026). La consulta del alumno la traduce al inglés un
modelo local —`opus-mt-es-en`, 74 M—, no Claude: Claude formaliza, revisa y
explica. El local destrozó «lagranje» («the farm») y «lema» («motto»). ¿Le
convendría a la consulta que la tradujera Claude?

LA VARA ES LA DE L1, que el decisor lee (`scripts/recuperacion_contra_proofnet
.py`): de los nombres de Mathlib que el grafo ofrece para un enunciado, cuantos
usa su formalizacion de oro de ProofNet. La traduccion importa justo ahi:
decide que conceptos se activan y que nombres se le ofrecen al modelo. Se usan
las MISMAS funciones (`ofrecidos_de`, `nombres_de_oro`), no una copia.

EL BANCO EN ESPAÑOL. ProofNet esta en ingles. Se traduce al español UNA VEZ
con claude-opus-5 —otro modelo que el candidato, para no regalarle a Sonnet la
vuelta de su propio estilo— y se guarda en `data/proofnet_es.json`. Mas una
segunda version sin mayusculas ni tildes fuera de la notacion, como escriben
los alumnos («teorema de lagrange»), hecha por regla y sin modelo.

LAS RAMAS, definidas aqui y no por el estado del codigo:

    ingles        el enunciado original de ProofNet: el techo
    sin_traducir  el español tal cual: lo que habia antes del traductor
    local_antes   opus-mt-es-en sin proteger apellidos (hasta el 18-10-2026)
    local         opus-mt-es-en protegiendo apellidos (hoy)
    claude        claude-sonnet-5 con un prompt de traduccion
    nulo          los nombres mas frecuentes del grafo, sin mirar la consulta

    python -m scripts.traductor_local_contra_claude [--n 100]

Gasta API: ~5 llamadas de Opus la primera vez (el banco) y 2·n de Sonnet.
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import math
import os
import random
import re
import sys
import unicodedata

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from nucleo.rutas import dato                                      # noqa: E402

BANCO_ES = dato("proofnet_es.json")
SALIDA = dato("traductor_local_contra_claude.json")
SEMILLA = 20261018
MODELO_BANCO = "claude-opus-5"
MODELO_CANDIDATO = "claude-sonnet-5"

#: El prompt que usaria la consulta en produccion si tradujera Claude.
SISTEMA_TRADUCTOR = ("You translate mathematics questions from Spanish to "
                     "English for a formalization pipeline.")
PEDIR_TRADUCCION = (
    "Translate this question into English. Keep every piece of LaTeX or "
    "mathematical notation exactly as written. Write mathematicians' names "
    "with their correct spelling, even if the student misspelled them. "
    "Output only the translation.\n\n{texto}")

PEDIR_BANCO = (
    "Translate each mathematics statement below into Spanish, the way a "
    "Spanish-speaking university student would write it when asking for a "
    "proof («Demuestra que…», «Sea G un grupo…»). Keep every piece of LaTeX or "
    "notation between dollar signs exactly as written. Return ONLY a JSON array "
    "of strings, one per statement, in the same order.\n\n{lista}")


def alumno(texto: str) -> str:
    """Sin mayusculas ni tildes fuera de la notacion: «teorema de lagrange».
    La eñe se queda: los alumnos la escriben."""
    trozos = re.split(r"(\$[^$]*\$)", texto)
    fuera = []
    for i, t in enumerate(trozos):
        if i % 2:                                   # notacion: intacta
            fuera.append(t)
            continue
        t = t.lower().replace("ñ", "\0")
        t = "".join(c for c in unicodedata.normalize("NFKD", t)
                    if not unicodedata.combining(c))
        fuera.append(t.replace("\0", "ñ"))
    return "".join(fuera)


def _cliente(modelo: str):
    from nucleo.llm.client import LLMClient, LLMConfig
    return LLMClient(LLMConfig(model=modelo, temperature=0.0, effort="low",
                               max_tokens=4096))


async def _banco_es(filas: list, modelo: str = MODELO_BANCO) -> dict:
    """id -> enunciado en español. Se genera una vez y se guarda; lo que falta,
    con `modelo` (el del 18-10 por defecto)."""
    hecho = {}
    if os.path.exists(BANCO_ES):
        hecho = json.load(io.open(BANCO_ES, encoding="utf-8"))
    faltan = [f for f in filas if f[0] not in hecho]
    if faltan:
        cli = _cliente(modelo)
        for i in range(0, len(faltan), 20):
            lote = faltan[i:i + 20]
            lista = "\n".join("%d. %s" % (j + 1, nl) for j, (_id, nl, _f) in enumerate(lote))
            # UN REINTENTO si el lote vuelve mal formado: es la misma petición,
            # no otro método (26-10-2026).
            for _intento in range(2):
                r = await cli.generate(PEDIR_BANCO.format(lista=lista),
                                       system="You are a careful mathematical translator.",
                                       sin_historial=True)
                m = re.search(r"\[[\s\S]*\]", r.content or "")
                try:
                    textos = json.loads(m.group(0)) if m else []
                except ValueError:
                    textos = []
                if len(textos) == len(lote):
                    break
            if len(textos) != len(lote):
                raise SystemExit("el lote %d volvio con %d textos para %d enunciados"
                                 % (i // 20, len(textos), len(lote)))
            for (_id, _nl, _f), es in zip(lote, textos):
                hecho[_id] = es
            # Y SE GUARDA CADA LOTE: uno malo ya no se lleva los buenos.
            io.open(BANCO_ES, "w", encoding="utf-8").write(
                json.dumps(hecho, ensure_ascii=False, indent=1))
            print("  banco en español: %d de %d" % (len(hecho), len(filas)))
    return hecho


async def _claude(textos: list) -> list:
    """Una llamada por consulta, como seria en produccion. En serie: el cliente
    llama a la API de forma sincrona y comparte su historial entre llamadas."""
    cli = _cliente(MODELO_CANDIDATO)
    fuera = []
    for i, t in enumerate(textos, 1):
        r = await cli.generate(PEDIR_TRADUCCION.format(texto=t),
                               system=SISTEMA_TRADUCTOR, sin_historial=True)
        fuera.append((r.content or "").strip())
        if i % 25 == 0:
            print("    claude: %d de %d" % (i, len(textos)))
    return fuera


def _local(textos: list, con_apellidos: bool) -> list:
    import nucleo.graph.traductor as T
    original = T.apellido
    if not con_apellidos:
        T.apellido = lambda *a, **k: ""
    try:
        return [T.traducir(t) or t for t in textos]
    finally:
        T.apellido = original


def _signo(gana: int, pierde: int) -> float:
    """p de la prueba de signos, a dos colas."""
    n = gana + pierde
    if not n:
        return 1.0
    k = min(gana, pierde)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def _dolares() -> float:
    try:
        d = json.load(io.open(dato("uso_llm.json"), encoding="utf-8"))
        return sum(v.get("dolares", 0) for v in d.get("por_modelo", {}).values())
    except Exception:                                   # noqa: BLE001
        return 0.0


def main(n_muestra: int) -> int:
    from scripts.recuperacion_contra_proofnet import cargar, nombres_de_oro, ofrecidos_de
    from nucleo.core import Nucleo, PLAZAS_CON_NOMBRES
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import huella

    from dotenv import load_dotenv
    load_dotenv(os.path.join(RAIZ, ".env"))
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("sin ANTHROPIC_API_KEY: no se puede medir la rama de Claude")
        return 2
    gasto_antes = _dolares()
    todas = cargar()
    filas = random.Random(SEMILLA).sample(todas, min(n_muestra, len(todas)))
    print("ProofNet: %d enunciados, muestra de %d (semilla %d)"
          % (len(todas), len(filas), SEMILLA))
    es = asyncio.run(_banco_es(filas))

    ramas = {"ingles": [nl for _id, nl, _f in filas]}
    for estilo, transformar in (("", lambda s: s), ("_alumno", alumno)):
        textos = [transformar(es[_id]) for _id, _nl, _f in filas]
        ramas["sin_traducir" + estilo] = textos
        ramas["local_antes" + estilo] = _local(textos, con_apellidos=False)
        ramas["local" + estilo] = _local(textos, con_apellidos=True)
        ramas["claude" + estilo] = asyncio.run(_claude(textos))
        print("  traducidas las ramas%s" % (estilo or " de español limpio"))

    nuc = Nucleo.__new__(Nucleo)
    nuc._graph = SkillCategory()
    Nucleo._load_foundational_skills(nuc)
    g, k = nuc._graph, PLAZAS_CON_NOMBRES

    def ofrecidos(texto):
        return ofrecidos_de(nuc, Nucleo._match_skills_to_query(nuc, texto, g), k, texto)

    oros = [nombres_de_oro(f) for _id, _nl, f in filas]
    por_rama = {r: [ofrecidos(t) for t in ts] for r, ts in ramas.items()}
    import collections
    from nucleo.graph.interpretacion import nombres_de_trabajo
    from scripts.recuperacion_contra_proofnet import _norm
    frec = collections.Counter(p.strip() for s in g.skill_ids
                               for p in re.split(r"[,+]", nombres_de_trabajo(s) or "")
                               if p.strip())
    nulo = ({_norm(p) for p, _ in frec.most_common(3 * k)}
            | {_norm(p.split(".")[0]) for p, _ in frec.most_common(3 * k)})
    por_rama["nulo"] = [set(nulo) for _ in filas]

    res = {}
    for rama, ofrs in por_rama.items():
        tp = fp = fn = con_algo = 0
        iguales = 0.0
        for ofr, oro, ref in zip(ofrs, oros, por_rama["ingles"]):
            if not oro:
                continue
            con_algo += bool(ofr)
            tp += len(ofr & oro)
            fp += len(ofr - oro)
            fn += len(oro - ofr)
            iguales += 1.0 if ofr == ref else 0.0
        res[rama] = {"precision": 100.0 * tp / max(1, tp + fp),
                     "cobertura": 100.0 * tp / max(1, tp + fn),
                     "con_algo": con_algo, "tp": tp, "fp": fp, "fn": fn,
                     "igual_que_en_ingles": iguales}

    comparaciones = {}
    for estilo in ("", "_alumno"):
        a, b = por_rama["claude" + estilo], por_rama["local" + estilo]
        gana = sum(1 for x, y, o in zip(a, b, oros) if len(x & o) > len(y & o))
        pierde = sum(1 for x, y, o in zip(a, b, oros) if len(x & o) < len(y & o))
        comparaciones["claude_contra_local" + estilo] = {
            "aciertos_claude_mas": gana, "aciertos_local_mas": pierde,
            "p_signos": _signo(gana, pierde)}

    print("\n  %-20s %9s %9s %9s %12s" % ("rama", "precision", "cobertura",
                                         "ofrece", "= ingles"))
    for rama in ("ingles", "sin_traducir", "local_antes", "local", "claude",
                 "sin_traducir_alumno", "local_antes_alumno", "local_alumno",
                 "claude_alumno", "nulo"):
        d = res[rama]
        print("  %-20s %8.1f%% %8.1f%% %9d %12d" % (rama, d["precision"], d["cobertura"],
                                                 d["con_algo"], d["igual_que_en_ingles"]))
    for nombre, c in comparaciones.items():
        print("  %s: Claude acierta mas en %d, el local en %d · p = %.3f"
              % (nombre, c["aciertos_claude_mas"], c["aciertos_local_mas"], c["p_signos"]))
    gasto = _dolares() - gasto_antes
    print("  gasto de API de esta corrida: $%.3f" % gasto)

    json.dump({"n": len(filas), "semilla": SEMILLA, "k": k, "grafo": huella(g),
               "modelo_banco": MODELO_BANCO, "modelo_candidato": MODELO_CANDIDATO,
               "resultados": res, "comparaciones": comparaciones,
               "gasto_dolares": round(gasto, 4),
               "ejemplos": [{"id": _id, "ingles": nl, "es": ramas["sin_traducir"][i],
                             "local": ramas["local"][i], "claude": ramas["claude"][i],
                             "local_alumno": ramas["local_alumno"][i],
                             "claude_alumno": ramas["claude_alumno"][i]}
                            for i, (_id, nl, _f) in enumerate(filas)]},
              io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=100)
    sys.exit(main(ap.parse_args().n))
