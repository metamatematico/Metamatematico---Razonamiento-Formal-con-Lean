# -*- coding: utf-8 -*-
"""La teoría de cada concepto del carcaj: sus axiomas y sus teoremas, por Lean.

LA PREGUNTA (23-10-2026). «Quiero saber si cada concepto del carcaj, que
corresponde a ser Teoría, contiene los axiomas, lemas, teoremas, corolarios.»
No los contenía: un concepto era su denotación —las constantes de Lean que lo
definen— y un recuento, la fibra de `data/verdad.json`. Este script le pone a
cada concepto su teoría, y la decide Lean (`MetamathProver/Verdad/Teorias.lean`):

  AXIOMAS      los campos de la clase o estructura que lo denota que son
               PROPOSICIONES y que Mathlib no cierra por reflexividad. Lo que
               cierra con `rfl` —`npow_zero`, `zpow_neg'`, `sub_eq_add_neg`…—
               vale por la definición de una operación derivada: es
               especificación de implementación. Lo que cierra con otra táctica
               sigue siendo axioma: `id_comp := by cat_disch` es un axioma de
               categoría que Mathlib intenta probar solo. Para `Group` quedan
               `mul_assoc`, `one_mul`, `mul_one` e `inv_mul_cancel`, con la clase
               de la que viene cada uno (la regla, medida, en `Verdad/Teorias.lean`).
  OPERACIONES  los campos que son DATOS y no son derivados: la firma (`mul`,
               `one`, `inv`).
  ENUNCIADOS   si el ancla es un teorema, su enunciado: los axiomas de ZFC, en
               Mathlib, son teoremas sobre el modelo `ZFSet`.
  FIBRA        los teoremas cuyo ENUNCIADO menciona el ancla: la regla de
               `#volcar_verdad`, así que cada recuento tiene que coincidir con
               `data/verdad.json`. Se comprueba.
  DE LA TEORÍA los de la fibra que toman como hipótesis de instancia una clase
               del ancla, `[Group G]`: los que valen en todo modelo.

LEMA, TEOREMA, COROLARIO. Lean no los distingue: `lemma` es una macro de
Mathlib que se expande a `theorem`, y «corolario» no es una clase de
declaración. Lo que sí guarda es dónde se declaró cada teorema, y en el fuente
está la palabra que eligió el autor de Mathlib: `theorem`, `lemma` o `alias`.
Si el nombre que hay en esa posición no es el del teorema, lo produjo un
atributo a partir de otra declaración (`to_additive` hace `add_assoc` de
`mul_assoc`; las proyecciones de las estructuras salen de su `class`): es
«generado». Un corolario es, como mucho, lo que su autor llamó así en el
docstring. Todo eso es la etiqueta de Mathlib, no una decisión de este
sistema.

LO QUE ESCRIBE
    data/teorias.json                         por concepto: anclas, axiomas,
                                              operaciones, recuentos y los
                                              teoremas documentados de su teoría
    cache/teorias/teoremas.tsv.gz             la tabla entera: teorema, palabra,
                                              docstring, módulo, fibra, teoría
    MetamathProver/Verdad/AxiomasCertificados.lean
                                              `afirma_axiomas` por cada clase o
                                              estructura con axiomas: si Mathlib
                                              los cambia, `lake build` falla

Sin API. Una compilación con `import Mathlib` (~1-3 min en el USB).

    python -m scripts.teorias_en_lean
    python -m scripts.teorias_en_lean --reusar      # no vuelve a correr Lean
"""
from __future__ import annotations

import argparse
import collections
import gzip
import io
import json
import os
import re
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

RAIZ = str(RAIZ)
SALIDA = dato("teorias.json")
TABLA = os.path.join(RAIZ, "cache", "teorias", "teoremas.tsv.gz")
CERTIFICADO = os.path.join(RAIZ, "MetamathProver", "Verdad", "AxiomasCertificados.lean")
PROGRAMA = os.path.join(RAIZ, "tmp", "teorias_volcado.lean")
CRUDO = os.path.join(RAIZ, "tmp", "teorias_crudo.tsv")

#: Los teoremas documentados de una teoría que se guardan con nombre en
#: `data/teorias.json`; el resto está en la tabla.
DESTACADOS_MAX = 200

#: LO QUE `data/verdad.json` CUENTA DE MÁS. Los teoremas que Lean genera para
#: la estructura auxiliar `Vistos` de `Verdad/Relaciones.lean` —`mk.injEq`,
#: `mk.inj`, `mk.sizeOf_spec`— mencionan ℕ y caían en la fibra de
#: `elementary-number-theory` (comprobado el 23-10-2026). La teoría cuenta solo
#: los teoremas de Mathlib y del núcleo de Lean; el cotejo descuenta estos.
DE_MAS_EN_VERDAD = {"elementary-number-theory": 3}


# ── el carcaj y su denotación, la misma que juzga la verdad ─────────────────
def cargar():
    """(den, meta): id -> constantes que lo denotan, como `verdad_en_lean`, y
    id -> {nombre, sort, marca}."""
    from nucleo.graph import interpretacion as I
    from scripts.verdad_en_lean import cargar_grafo, denotaciones
    g = cargar_grafo()
    den = denotaciones(g)
    meta = {}
    for s in g.skills:
        et = I.VEREDICTO.get(s.id)
        meta[s.id] = {"nombre": s.name, "sort": (s.metadata or {}).get("sort"),
                      "marca": getattr(et, "marca", None)}
    return den, meta


def _s(texto: str) -> str:
    return json.dumps(texto, ensure_ascii=False)


def programa(den: dict) -> str:
    entradas = ", ".join(_s("%s=%s" % (c, ",".join(ns)))
                         for c, ns in sorted(den.items()) if ns)
    # los espacios con notación abiertos, para que los enunciados se lean como
    # en un libro: `𝟙 X ≫ f = f` y no `CategoryStruct.comp (CategoryStruct.id X) f`
    return ("import Mathlib\nimport MetamathProver.Verdad.Teorias\n\n"
            "open CategoryTheory MonoidalCategory Topology Filter Dist\n\n"
            "#volcar_teorias %s [%s]\n" % (_s(CRUDO.replace("\\", "/")), entradas))


def correr_lean() -> None:
    os.makedirs(os.path.dirname(PROGRAMA), exist_ok=True)
    r = subprocess.run(["lake", "build", "MetamathProver.Verdad.Teorias"], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise SystemExit("no compila Verdad/Teorias.lean:\n" + (r.stdout + r.stderr)[-2000:])
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", PROGRAMA], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=5400)
    salida = (r.stdout or "") + (r.stderr or "")
    print("lean: código %d en %.0f s · %s" % (r.returncode, time.time() - t0,
                                              " ".join(salida.split())[:300]))
    if r.returncode != 0:
        raise SystemExit("Lean no terminó el volcado")


def leer_crudo() -> dict:
    d = {"K": {}, "E": {}, "C": collections.defaultdict(list), "T": [], "N": 0}
    for linea in io.open(CRUDO, encoding="utf-8"):
        c = linea.rstrip("\n").split("\t")
        if c[0] == "K":
            d["K"][c[1]] = c[2]
        elif c[0] == "E":
            d["E"][c[1]] = c[2]
        elif c[0] == "C":
            ancla, campo, clase, origen, cierre, enunciado = c[1:7]
            d["C"][ancla].append({"campo": campo, "clase": clase, "viene_de": origen,
                                  "cierre": cierre, "enunciado": enunciado})
        elif c[0] == "T":
            n, fibra, teoria, mod, l0, c0, l1, c1, doc = c[1:10]
            d["T"].append((n, [x for x in fibra.split(",") if x],
                           [x for x in teoria.split(",") if x], mod,
                           int(l0), int(c0), int(l1), int(c1), int(doc)))
        elif c[0] == "N":
            d["N"] = int(c[1])
    return d


# ── la palabra del autor, leída en el fuente ────────────────────────────────
def _raices() -> list:
    toolchain = io.open(os.path.join(RAIZ, "lean-toolchain"), encoding="utf-8").read().strip()
    tc = os.path.expanduser("~/.elan/toolchains/" + toolchain.replace("/", "--").replace(":", "---"))
    paquetes = os.path.join(RAIZ, ".lake", "packages")
    raices = [os.path.join(paquetes, p) for p in sorted(os.listdir(paquetes))]
    return raices + [os.path.join(tc, "src", "lean")]


_PALABRA = re.compile(r"\b(theorem|lemma|alias|instance|def|abbrev|example|structure|"
                      r"class|inductive|opaque|axiom)\b")
_COMENTARIO = re.compile(r"/-[\s\S]*?-/|--[^\n]*")


class Fuentes:
    """El texto de cada módulo, leído una vez."""

    def __init__(self):
        self.raices = _raices()
        self.cache = {}

    def lineas(self, modulo: str):
        if modulo not in self.cache:
            rel = modulo.replace(".", os.sep) + ".lean"
            self.cache[modulo] = None
            for r in self.raices:
                p = os.path.join(r, rel)
                if os.path.exists(p):
                    self.cache[modulo] = io.open(p, encoding="utf-8").read().split("\n")
                    break
        return self.cache[modulo]


def palabra(fuentes: Fuentes, n: str, mod: str, l0: int, c0: int, l1: int, c1: int) -> str:
    """theorem | lemma | alias | generado | sin fuente."""
    if not l1:
        return "sin fuente"
    ls = fuentes.lineas(mod)
    if not ls or l1 > len(ls):
        return "sin fuente"
    if l0 == l1:
        texto = ls[l0 - 1][c0:c1]
    else:
        texto = "\n".join([ls[l0 - 1][c0:]] + ls[l0:l1 - 1] + [ls[l1 - 1][:c1]])
    claves = _PALABRA.findall(_COMENTARIO.sub(" ", texto))
    m = re.match(r"[^\s:({\[]+", ls[l1 - 1][c1:])
    escrito = (m.group(0) if m else "").replace("«", "").replace("»", "")
    propio = n.replace("«", "").replace("»", "").split(".")[-1]
    if not claves or claves[-1] not in ("theorem", "lemma", "alias"):
        return "generado"
    if escrito.split(".")[-1] != propio:
        return "generado"
    return claves[-1]


# ── el informe ──────────────────────────────────────────────────────────────
def resumir(den: dict, meta: dict, crudo: dict, fuentes: Fuentes):
    fibra_verdad = json.load(io.open(dato("verdad.json"), encoding="utf-8"))["fibra"]
    por = {}
    for cid, ns in sorted(den.items()):
        m = meta.get(cid, {})
        anclas = [{"nombre": a, "es": crudo["K"].get(a, "falta")} for a in ns]
        axiomas, operaciones, implementacion = [], [], {}
        for a in ns:
            campos = crudo["C"].get(a, [])
            if not campos:
                continue
            for c in campos:
                fila = {"ancla": a, "campo": c["campo"], "enunciado": c["enunciado"],
                        "viene_de": c["viene_de"]}
                if c["cierre"] and c["clase"] == "axioma":
                    # Mathlib intenta probarlo solo (`cat_disch`, `decide`…),
                    # pero sigue siendo un axioma
                    fila["se_intenta_con"] = c["cierre"]
                if c["clase"] == "axioma":
                    axiomas.append(fila)
                elif c["clase"] == "operacion":
                    operaciones.append(fila)
            implementacion[a] = sum(1 for c in campos
                                    if c["clase"] in ("especificacion", "derivada"))
        clases = [a for a in ns if crudo["K"].get(a) == "clase"]
        por[cid] = {
            "nombre": m.get("nombre"), "sort": m.get("sort"), "marca": m.get("marca"),
            "anclas": anclas,
            "teoria_de": clases[0] if clases else None,
            "axiomas": axiomas, "operaciones": operaciones,
            "de_implementacion": {a: k for a, k in implementacion.items() if k},
            "enunciados": [{"ancla": a, "enunciado": crudo["E"][a]} for a in ns if a in crudo["E"]],
            "teoremas": {"fibra": 0, "de_la_teoria": 0, "theorem": 0, "lemma": 0,
                         "alias": 0, "generado": 0, "sin fuente": 0,
                         "documentados": 0,
                         "fibra_en_verdad": fibra_verdad.get(cid, 0) - DE_MAS_EN_VERDAD.get(cid, 0)},
            "corolarios": [], "destacados": [], "destacados_total": 0,
        }
    filas = []
    for (n, fibra, teoria, mod, l0, c0, l1, c1, doc) in crudo["T"]:
        p = palabra(fuentes, n, mod, l0, c0, l1, c1)
        filas.append((n, p, doc, mod, fibra, teoria))
        for c in fibra:
            t = por[c]["teoremas"]
            t["fibra"] += 1
            t[p] += 1
            if doc:
                t["documentados"] += 1
            if doc == 2:
                por[c]["corolarios"].append(n)
        for c in teoria:
            por[c]["teoremas"]["de_la_teoria"] += 1
            # destacados: los de la teoría que su autor declaró `theorem` y
            # documentó, la señal de importancia que Mathlib da
            if p == "theorem" and doc:
                por[c]["destacados_total"] += 1
                por[c]["destacados"].append(n)
    for c, v in por.items():
        v["destacados"] = sorted(v["destacados"])[:DESTACADOS_MAX]
        v["corolarios"] = sorted(v["corolarios"])
    return por, filas


def certificado(crudo: dict, huella: dict) -> int:
    """Una línea `afirma_axiomas` por cada clase o estructura con axiomas."""
    lineas = []
    for a in sorted(crudo["C"]):
        ax = sorted(c["campo"] for c in crudo["C"][a] if c["clase"] == "axioma")
        if ax:
            lineas.append("afirma_axiomas %s [%s]" % (_s(a), ", ".join(_s(x) for x in ax)))
    cabeza = (
        "import Mathlib\nimport MetamathProver.Verdad.Teorias\n\n/-!\n"
        "# Los axiomas de cada concepto, certificados\n\n"
        "GENERADO por `scripts/teorias_en_lean.py`: no se edita a mano.\n\n"
        "Grafo %s nodos / %s morfismos (huella %s), %s.\n\n"
        "Cada `afirma_axiomas \"C\" [...]` dice cuáles son los axiomas de la clase o\n"
        "estructura `C` que denota a un concepto del carcaj: sus campos que son\n"
        "proposiciones y que Mathlib no cierra por reflexividad (los que cierra con\n"
        "`rfl` especifican una operación derivada, como `npow_zero`). Lean los vuelve\n"
        "a calcular en cada compilación; si Mathlib los cambia, la compilación falla\n"
        "con su nombre.\n-/\n\n"
        % (huella.get("nodos"), huella.get("morfismos"), huella.get("hash"),
           time.strftime("%Y-%m-%d")))
    io.open(CERTIFICADO, "w", encoding="utf-8", newline="\n").write(
        cabeza + "\n".join(lineas) + "\n")
    return len(lineas)


def main(reusar: bool) -> int:
    den, meta = cargar()
    if not reusar or not os.path.exists(CRUDO):
        os.makedirs(os.path.dirname(PROGRAMA), exist_ok=True)
        io.open(PROGRAMA, "w", encoding="utf-8", newline="\n").write(programa(den))
        correr_lean()
    crudo = leer_crudo()
    fuentes = Fuentes()
    por, filas = resumir(den, meta, crudo, fuentes)

    os.makedirs(os.path.dirname(TABLA), exist_ok=True)
    with gzip.open(TABLA, "wt", encoding="utf-8") as fh:
        fh.write("teorema\tpalabra\tdoc\tmodulo\tfibra\tteoria\n")
        for n, p, doc, mod, fibra, teoria in filas:
            fh.write("%s\t%s\t%d\t%s\t%s\t%s\n" % (n, p, doc, mod, ",".join(fibra), ",".join(teoria)))

    try:
        from nucleo.graph.huella import huella_viva
        huella = huella_viva()
    except Exception:                                          # noqa: BLE001
        huella = {}
    n_cert = certificado(crudo, huella)

    conceptos = {c: v for c, v in por.items() if v["sort"] == "CONCEPTO"}
    descuadres = {c: (v["teoremas"]["fibra"], v["teoremas"]["fibra_en_verdad"])
                  for c, v in por.items()
                  if v["teoremas"]["fibra"] != v["teoremas"]["fibra_en_verdad"]}
    palabras = collections.Counter(p for _, p, _, _, _, _ in filas)
    resumen = {
        "nodos_denotados": len(por),
        "conceptos": sum(1 for v in meta.values() if v["sort"] == "CONCEPTO"),
        "conceptos_denotados": len(conceptos),
        "conceptos_con_axiomas": sum(1 for v in conceptos.values() if v["axiomas"]),
        "conceptos_con_teoria": sum(1 for v in conceptos.values() if v["teoremas"]["de_la_teoria"]),
        "conceptos_con_fibra": sum(1 for v in conceptos.values() if v["teoremas"]["fibra"]),
        "con_axiomas_por_marca": dict(collections.Counter(
            v["marca"] for v in conceptos.values() if v["axiomas"])),
        "conceptos_por_marca": dict(collections.Counter(
            v["marca"] for v in meta.values() if v["sort"] == "CONCEPTO")),
        "clases_y_estructuras_certificadas": n_cert,
        "teoremas_recorridos": crudo["N"],
        "teoremas_en_alguna_fibra": len(filas),
        "palabra_de_mathlib": dict(palabras),
        "documentados": sum(1 for _, _, d, _, _, _ in filas if d),
        "corolarios_en_docstring": sum(1 for _, _, d, _, _, _ in filas if d == 2),
        "fibra_igual_que_verdad": not descuadres,
        "descuadres_con_verdad": descuadres,
    }
    salida = {
        "que_es": "la teoría de cada concepto del carcaj, decidida por Lean: axiomas "
                  "(campos Prop que hay que dar), operaciones (campos dato que hay que "
                  "dar), la fibra (teoremas cuyo enunciado menciona el ancla) y los de la "
                  "teoría (los que toman una instancia de una clase del ancla)",
        "palabra": "theorem, lemma o alias es la palabra del autor de Mathlib en el "
                   "fuente; generado, que lo produjo un atributo a partir de otra "
                   "declaración. Lean no distingue lema de teorema, y corolario no existe: "
                   "los corolarios son lo que su docstring llama así",
        "fecha": time.strftime("%Y-%m-%d"),
        "grafo": huella,
        "resumen": resumen,
        "por_concepto": por,
    }
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    r = resumen
    print("conceptos %d · denotados %d · con axiomas %d · con teoría %d · con fibra %d"
          % (r["conceptos"], r["conceptos_denotados"], r["conceptos_con_axiomas"],
             r["conceptos_con_teoria"], r["conceptos_con_fibra"]))
    print("con axiomas por marca: %s de %s" % (r["con_axiomas_por_marca"], r["conceptos_por_marca"]))
    print("teoremas: %d recorridos, %d en alguna fibra · palabra: %s · documentados %d · "
          "corolarios en docstring %d" % (r["teoremas_recorridos"], r["teoremas_en_alguna_fibra"],
                                         r["palabra_de_mathlib"], r["documentados"],
                                         r["corolarios_en_docstring"]))
    print("fibra igual que data/verdad.json: %s %s" % (r["fibra_igual_que_verdad"],
                                                    list(descuadres.items())[:5]))
    print("certificado: %d clases o estructuras -> %s" % (n_cert, CERTIFICADO))
    print("tabla: %.1f MB -> %s" % (os.path.getsize(TABLA) / 1e6, TABLA))
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reusar", action="store_true")
    raise SystemExit(main(ap.parse_args().reusar))
