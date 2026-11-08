# -*- coding: utf-8 -*-
"""El techo del lazo con el grafo (07-11-2026): ¿hasta dónde podría ayudar?

LA PROPUESTA
------------
El usuario propuso que, cuando Lean da ERROR o SORRY (paso 5 del camino
servido), el resultado vuelva al grafo de conceptos y que éste ayude a hacer
una consulta mejor. Antes de construir nada se mide su techo, gratis.

LO QUE YA EXISTE, Y NO SE MIDE AQUÍ
-----------------------------------
La reparación (`core._lean_hint`) ya busca en el índice de Mathlib el nombre
real, los parecidos y el import cuando Lean dice «nombre inexistente» o
«campo inválido». No cubre «no encuentra la instancia» (solo una pista
genérica) ni las pruebas que fallan.

PARTE A — LOS 40 ERROR DEL 29-10 (Lean, en la sesión)
-----------------------------------------------------
El código que Lean vio al final, tras la reparación, se vuelve a elaborar y se
clasifica cada error. Además se elabora una variante con cada prueba cambiada
por `sorry`. Si la variante elabora, el enunciado está bien y lo que falla es
la prueba: es el mismo hueco que un SORRY. Y se piden a Lean los lemas con
que `exact?` cerró las 3 consultas que cerró la cascada tras el arreglo de
`aesop [ … ]`.

PARTE B — LOS TEOREMAS DEL GRAFO (sin Lean)
-------------------------------------------
El grafo liga a sus conceptos 249 996 teoremas de Mathlib: las fibras de
data/teorias.json, con la lista en cache/teorias/teoremas.tsv.gz. Con tantos,
que un enunciado toque conceptos con teoremas no dice nada. Lo que decide es
si se pueden ELEGIR los pocos que sirven. Se mide con las pruebas que Lean ya
verificó el 29-10, una por consulta: los teoremas de Mathlib que usaron,
¿están en las fibras de los conceptos de su enunciado, y entre los K primeros
que el grafo elegiría?

    elección del grafo   los teoremas de las fibras de los conceptos del
                         enunciado, ordenados por cuántos de esos conceptos
                         tocan, después los destacados, los documentados y el
                         nombre más corto
    control              los K teoremas más usados por las OTRAS consultas

Se quita la fontanería lógica (`Eq.`, `And.`, `Or.`, `Iff.`, `Exists.`,
`False.`, `True.`, `Classical.`, `Decidable.`, `Not.`, y `rfl`, `trivial`,
`absurd`, `le_refl`, `congrArg`…): ninguna elección por conceptos la ofrecería
y el modelo ya la sabe.

Y para los 191 SORRY: cuántos enunciados tocan algún concepto del grafo, y de
qué tamaño es el montón del que habría que elegir.

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
- Parte A: el lazo para ERROR tiene techo en los casos cuyo enunciado elabora
  (les sirven los teoremas, como a un SORRY) y en los de instancia con la
  clase en el grafo. Los errores de sintaxis o de tipos en el enunciado no los
  alcanza.
- Parte B: elegir teoremas con el grafo merece un piloto con API solo si su
  top-20 acierta (al menos un teorema usado) en MÁS pruebas que el control,
  con el McNemar exacto de los discordantes a la vista. Si no, el grafo no
  sabe elegir, y ofrecerle sus teoremas al modelo sería ofrecerle ruido.

RESULTADO (07-11-2026)
----------------------
- Parte A: de los 34 ERROR que lo son de Lean, 18 compilan sin errores con
  Mathlib entero: era la cabecera, no el grafo. Una de las 18 es una `def` sin
  teorema, que el verificador rechaza; el camino servido lo mide
  scripts/reintento_con_mathlib_entero.py.
- Parte B: top-20, grafo 1 contra control 29 de 133 (0 contra 28
  discordantes). No hay piloto. El revisor de medidas señaló que los dos
  eligen en universos distintos —el control entre ~370 teoremas usados por las
  otras consultas, el grafo entre ~63 500—; dentro del mismo montón, el grafo
  acierta en 20, el control en 29 y el azar en unos 8: ordena mejor que el
  azar y peor que contar. La regla no cambia de signo.
- Parte J (juez, API): de las 6 que Mathlib entero completa, 5 fieles; una de
  ellas es la `def` de arriba, así que por el camino servido son 4 de 5.

Gratis: la parte A solo usa Lean (nunca junto a otra tanda); la B, nada; la
J gasta unos céntimos.

    python -m scripts.techo_del_lazo_con_el_grafo --parte A
    python -m scripts.techo_del_lazo_con_el_grafo --parte B
    python -m scripts.techo_del_lazo_con_el_grafo --parte J --tope 0.03
"""
from __future__ import annotations

import argparse
import collections
import gzip
import io
import json
import os
import random
import re
import statistics
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

CAMPANA = {s: os.path.join(RAIZ, "data", "campana_banco_curado_%s_2026-10-29.json" % s)
           for s in ("a", "b")}
TRAS_AESOP = os.path.join(RAIZ, "data", "cerrar_los_sorry_grabados_tras_aesop_2026-11-07.json")
TEORIAS = os.path.join(RAIZ, "data", "teorias.json")
TABLA = os.path.join(RAIZ, "cache", "teorias", "teoremas.tsv.gz")
SALIDA = os.path.join(RAIZ, "data", "techo_del_lazo_con_el_grafo_2026-11-07.json")
KS = (10, 20, 50)
K_DECIDE = 20
SEMILLA_AZAR = 20261107


# ═══════════════════════════════════════════════════════════════════════════
# LOS DATOS
# ═══════════════════════════════════════════════════════════════════════════
def filas() -> list:
    out = []
    for s, p in CAMPANA.items():
        for f in json.load(io.open(p, encoding="utf-8"))["filas"]:
            f = dict(f)
            f["clave"] = "%s:%s" % (s, f["id"])
            out.append(f)
    return out


def leer() -> dict:
    return json.load(io.open(SALIDA, encoding="utf-8")) if os.path.exists(SALIDA) else {}


def guardar(d: dict) -> None:
    tmp = SALIDA + ".tmp"
    json.dump(d, io.open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, SALIDA)


# ═══════════════════════════════════════════════════════════════════════════
# EL TEXTO: declaraciones, enunciados, pruebas, identificadores
# ═══════════════════════════════════════════════════════════════════════════
_DECL = re.compile(r"^(?:@\[[^\]\n]*\]\s*)?(?:(?:private|protected|noncomputable|nonrec)\s+)*"
                   r"(?:theorem|lemma|example)\b", re.M)
_ABRE, _CIERRA = "([{⟨", ")]}⟩"


def declaraciones(texto: str) -> list:
    """[(inicio, posición del `:=` que cierra la firma, fin de la prueba)]."""
    out = []
    n = len(texto)
    for m in _DECL.finditer(texto):
        j, prof, firma = m.end(), 0, -1
        while j < n:
            c = texto[j]
            if c == "-" and texto.startswith("--", j):
                k = texto.find("\n", j)
                j = n if k < 0 else k
                continue
            if c == "\n":
                resto = texto[j + 1:j + 60]
                if resto[:1] not in (" ", "\t", "\n", ""):
                    break                          # otro comando sin `:=`
                if re.match(r"[ \t]*\|", resto):
                    break                          # ecuaciones con `|`: no se tocan
            if c in _ABRE:
                prof += 1
            elif c in _CIERRA:
                prof = max(0, prof - 1)
            elif c == ":" and texto.startswith(":=", j) and prof == 0:
                firma = j
                break
            j += 1
        if firma < 0:
            continue
        fin = n
        for mm in re.finditer(r"\n(?=\S)", texto[firma + 2:]):
            if re.match(r"(by|fun|⟨)\b", texto[firma + 2 + mm.end():firma + 2 + mm.end() + 4]):
                continue                           # la prueba sigue en columna 0
            fin = firma + 2 + mm.start() + 1
            break
        out.append((m.start(), firma, fin))
    return out


def con_pruebas_en_sorry(texto: str):
    ds = declaraciones(texto)
    if not ds:
        return None
    t = texto
    for _i, firma, fin in reversed(ds):
        t = t[:firma] + ":= sorry\n" + t[fin:]
    return t


def sin_comentarios(t: str) -> str:
    return re.sub(r"--[^\n]*", " ", re.sub(r"/-.*?-/", " ", t, flags=re.S))


def enunciados_y_pruebas(texto: str) -> tuple:
    ds = declaraciones(texto)
    return (sin_comentarios("\n".join(texto[i:f] for i, f, _ in ds)),
            sin_comentarios("\n".join(texto[f + 2:e] for _, f, e in ds)))


_IDENT = re.compile(r"[A-Za-z_][\w'!?₀-₉]*(?:\.[A-Za-z_][\w'!?₀-₉]*)*")
_NOTACION = {"ℝ": "Real", "ℕ": "Nat", "ℤ": "Int", "ℚ": "Rat", "ℂ": "Complex",
             "∑": "Finset.sum", "∏": "Finset.prod", "∫": "MeasureTheory.integral"}


def abiertos(texto: str) -> list:
    out = []
    for m in re.finditer(r"^[ \t]*open[ \t]+(?:scoped[ \t]+)?([^\n]+?)(?:[ \t]+in)?[ \t]*$", texto, re.M):
        out += [x for x in m.group(1).split() if x not in ("scoped", "in")]
    return out


def identificadores(texto: str) -> set:
    return set(_IDENT.findall(texto)) | {v for k, v in _NOTACION.items() if k in texto}


_FONTANERIA_NS = ("Eq.", "And.", "Or.", "Iff.", "Exists.", "False.", "True.",
                  "Classical.", "Decidable.", "Not.")
_FONTANERIA = {"rfl", "trivial", "id", "absurd", "le_refl", "le_rfl", "congrArg",
               "congr_arg", "congrFun", "congr_fun", "of_eq_true", "eq_self_iff_true",
               "not_not", "em", "mt", "Ne"}


def fontaneria(u: str) -> bool:
    return u in _FONTANERIA or u.startswith(_FONTANERIA_NS)


# ═══════════════════════════════════════════════════════════════════════════
# EL GRAFO: anclas de los conceptos y teoremas de sus fibras
# ═══════════════════════════════════════════════════════════════════════════
class Grafo:
    def __init__(self):
        pc = json.load(io.open(TEORIAS, encoding="utf-8"))["por_concepto"]
        self.conceptos = sorted(pc)
        self.idx = {c: i for i, c in enumerate(self.conceptos)}
        self.completo = collections.defaultdict(set)
        self.ultimo = collections.defaultdict(set)
        for c, v in pc.items():
            for a in v.get("anclas", []):
                nom = a.get("nombre", "")
                if nom:
                    self.completo[nom].add(c)
                    u = nom.rsplit(".", 1)[-1]
                    if u[:1].isupper():
                        self.ultimo[u].add(c)
        self.destacados = {x for v in pc.values() for x in v.get("destacados", [])}
        self.nombres = None

    def cargar_teoremas(self) -> None:
        import numpy as np
        from scipy.sparse import csr_matrix
        nombres, doc, fil, col = [], [], [], []
        with gzip.open(TABLA, "rt", encoding="utf-8") as fh:
            next(fh)
            for linea in fh:
                n, _p, d, _m, fibra, _t = linea.rstrip("\n").split("\t")
                k = len(nombres)
                nombres.append(n)
                doc.append(1 if int(d) > 0 else 0)
                for c in fibra.split(","):
                    if c in self.idx:
                        fil.append(k)
                        col.append(self.idx[c])
        self.np = np
        self.nombres = nombres
        self.pos = {n: i for i, n in enumerate(nombres)}
        self.M = csr_matrix((np.ones(len(fil), dtype=np.int32), (fil, col)),
                            shape=(len(nombres), len(self.conceptos)))
        self.doc = np.array(doc, dtype=np.int32)
        self.dest = np.array([1 if n in self.destacados else 0 for n in nombres], dtype=np.int32)
        self.largo = np.array([len(n) for n in nombres], dtype=np.int32)

    def es_clase(self, nombre: str) -> bool:
        return nombre in self.completo or nombre.rsplit(".", 1)[-1] in self.ultimo

    def conceptos_de(self, texto: str, abi: list) -> set:
        out = set()
        for t in identificadores(texto):
            partes = t.split(".")
            cands = {t} | {".".join(partes[:i]) for i in range(1, len(partes))}
            cands |= {a + "." + x for a in abi for x in list(cands)}
            for x in cands:
                out |= self.completo.get(x, set())
            if partes[-1][:1].isupper():
                out |= self.ultimo.get(partes[-1], set())
        return out

    def solape(self, conc):
        v = self.np.zeros(len(self.conceptos), dtype=self.np.int32)
        for c in conc:
            v[self.idx[c]] = 1
        return self.M @ v

    def orden(self, conc) -> tuple:
        """(índices de los candidatos en el orden del grafo, solape)."""
        np = self.np
        if not conc:
            return np.array([], dtype=np.int64), None
        ov = self.solape(conc)
        cand = np.nonzero(ov)[0]
        o = np.lexsort((self.largo[cand], -self.doc[cand], -self.dest[cand], -ov[cand]))
        return cand[o], ov

    def usados(self, prueba: str, abi: list) -> set:
        out = set()
        for t in set(_IDENT.findall(prueba)):
            partes = t.split(".")
            for i in range(len(partes), 0, -1):
                x = ".".join(partes[:i])
                hit = x if x in self.pos else next(
                    (a + "." + x for a in abi if a + "." + x in self.pos), None)
                if hit:
                    out.add(hit)
                    break
        return out


def mcnemar(b: int, c: int) -> float:
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


# ═══════════════════════════════════════════════════════════════════════════
# PARTE A — los ERROR, con Lean
# ═══════════════════════════════════════════════════════════════════════════
_CATEGORIAS = (
    ("choque", r"already been declared|already declared"),
    ("nombre", r"unknown (identifier|constant|namespace|declaration)|invalid field|is unknown|does not contain"),
    ("instancia", r"failed to synthesize"),
    ("tiempo", r"maximum recursion|deterministic|heartbeat|timeout"),
    ("sintaxis", r"unexpected token|unexpected identifier|unknown tactic|expected term|expected '|expected token|"
                 r"unexpected end of input|unterminated"),
    ("prueba", r"unsolved goals|linarith failed|nlinarith|simp`? made no progress|failed to elaborate eliminator|omega could not|"
               r"ring failed|ring_nf failed|norm_num failed|decide failed|the rfl tactic|"
               r"positivity failed|no goals|failed to prove|aesop: failed|tactic '[^']*' failed|"
               r"could not close|did not find|motive is not type correct"),
    ("tipos", r"type mismatch|has type|cannot unify|function expected|invalid argument|"
              r"instance problem is stuck|could not be determined"),
)
_NOMBRE = re.compile(r"unknown (?:identifier|constant|namespace|declaration)\s*[`'‘«]?([^\s`'’»]+)", re.I)
_NO_CONTIENE = re.compile(r"does not contain\s*[`'‘«]?([^\s`'’»]+)", re.I)
_CLASE = re.compile(r"failed to synthesize(?: instance)?(?: of type class)?\s+([^\s]+)", re.I)


def categoria(msg: str) -> str:
    low = msg.lower()
    for nombre, pat in _CATEGORIAS:
        if re.search(pat, low):
            return nombre
    return "otro"


def _elaborar(comp, cab: str, cuerpo: str):
    if comp.necesita_abrir():
        comp.abrir()
    env = comp.entorno(cab)
    if env is None:
        return None, None
    r = comp.sesion.comando(cuerpo, env=env)
    if "TIMEOUT" in (r.error or ""):
        comp.abrir()
    errores = [str(m.get("data", "")) for m in r.mensajes
               if m.get("severity") == "error" and not str(m.get("data", "")).startswith("proofStatus")]
    return r, errores


async def _con_mathlib_entero(cl, cuerpo: str) -> tuple:
    """(errores, si quedó algún sorry, estado de Lean) con `import Mathlib` entero."""
    import tempfile
    from pathlib import Path
    with tempfile.NamedTemporaryFile(mode="w", suffix=".lean", delete=False,
                                     dir=cl.project_path, encoding="utf-8") as fh:
        fh.write("import Mathlib\n" + cuerpo)
        p = Path(fh.name)
    try:
        r = await cl._run_lean_check(p)
    finally:
        p.unlink(missing_ok=True)
    errs = [str(m.get("data", "")) for m in r.messages if m.get("severity") == "error"]
    sorry = any("sorry" in str(m.get("data", "")) for m in r.messages if m.get("severity") == "warning")
    return errs, sorry, str(r.status)


def parte_a() -> int:
    for k in ("ANTHROPIC_API_KEY", "CLAUDE_API_KEY"):
        os.environ.pop(k, None)
    from nucleo.lean import cascada_sesion
    from nucleo.lean import nombres as nom
    from nucleo.lean.client import LeanClient
    from nucleo.rutas import RAIZ as R

    cl = LeanClient(project_path=R)
    g = Grafo()
    d = leer()
    d.setdefault("error", {})
    d.setdefault("exact", {})
    err = [f for f in filas() if str(f.get("veredicto", "")).endswith("ERROR") and (f.get("codigo") or "").strip()]
    print("ERROR con código: %d" % len(err), flush=True)
    comp = cascada_sesion.compartida()
    comp.abrir()
    for i, f in enumerate(err, 1):
        if f["clave"] in d["error"]:
            continue
        t0 = time.time()
        cab, cuerpo, _ = cascada_sesion.partir(cl._normalize_code(f["codigo"]))
        r, errs = _elaborar(comp, cab, cuerpo)
        x = {"consulta": f["consulta"][:120]}
        if r is None:
            x["fallo"] = "la cabecera no elabora en la sesión"
        else:
            x.update(reproduce=bool(errs), n_errores=len(errs),
                     primera=categoria(errs[0]) if errs else None,
                     categorias=sorted({categoria(e) for e in errs}),
                     primer_error=(errs[0][:240] if errs else ""))
            nombres = sorted({m.group(1).rstrip(".,:") for e in errs
                              for m in list(_NOMBRE.finditer(e)) + list(_NO_CONTIENE.finditer(e))})
            x["nombres"] = [{"nombre": n, "existe": bool(nom.existe(n))} for n in nombres]
            clases = sorted({m.group(1) for e in errs for m in _CLASE.finditer(e)})
            x["clases"] = [{"clase": c, "en_grafo": g.es_clase(c)} for c in clases]
            var = con_pruebas_en_sorry(cuerpo)
            if var is None:
                x["enunciado_elabora"] = None
            else:
                rv, ev = _elaborar(comp, cab, var)
                x["enunciado_elabora"] = (None if rv is None else not ev)
                if ev:
                    x["error_del_enunciado"] = categoria(ev[0])
                    x["primer_error_del_enunciado"] = ev[0][:240]
        x["seg"] = round(time.time() - t0, 1)
        d["error"][f["clave"]] = x
        guardar(d)
        print("  %2d/%d %-34s %-9s elabora=%s %5.1f s" % (
            i, len(err), f["clave"][:34], x.get("primera"), x.get("enunciado_elabora"), x["seg"]), flush=True)

    # los lemas con que `exact?` cerró las consultas que cerró la cascada
    if os.path.exists(TRAS_AESOP):
        for k, v in json.load(io.open(TRAS_AESOP, encoding="utf-8"))["A"].items():
            if not (v.get("cierra") and v.get("compuesta")) or k in d["exact"]:
                continue
            cab, cuerpo, _ = cascada_sesion.partir(cl._normalize_code(v["compuesta"]))
            r, errs = _elaborar(comp, cab, cuerpo)
            info = [str(m.get("data", "")) for m in (r.mensajes if r else []) if "Try this" in str(m.get("data", ""))]
            mm = re.search(r"Try this:\s*(?:\[\w+\]\s*)?(?:exact|refine|apply)\s+([^\s()]+)", info[0]) if info else None
            d["exact"][k] = {"try_this": info[:2], "lema": mm.group(1) if mm else None,
                             "errores": errs or [], "enunciado": enunciados_y_pruebas(cuerpo)[0][:400],
                             "abiertos": abiertos(cuerpo)}
            guardar(d)
            print("  exact? %-30s -> %s" % (k, d["exact"][k]["lema"]), flush=True)
    comp.cerrar()

    # CON MATHLIB ENTERO: ¿cuánto es de la cabecera estrecha y no del modelo?
    # En fichero y sin normalizar, porque `check_code` quitaría `import Mathlib`.
    # Con la sesión ya cerrada: dos Lean con Mathlib a la vez no caben en memoria.
    import asyncio
    for i, f in enumerate(err, 1):
        x = d["error"].get(f["clave"])
        if not x or "fallo" in x or not x.get("reproduce") or "con_mathlib" in x:
            continue
        t0 = time.time()
        _cab, cuerpo, _ = cascada_sesion.partir(cl._normalize_code(f["codigo"]))
        errs, sorry, estado = asyncio.run(_con_mathlib_entero(cl, cuerpo))
        cm = {"errores": len(errs), "sorry": sorry, "estado": estado,
              "primera": categoria(errs[0]) if errs else None,
              "primer_error": errs[0][:240] if errs else ""}
        var = con_pruebas_en_sorry(cuerpo)
        if var is not None and x.get("enunciado_elabora") is False:
            ev, _s, _e = asyncio.run(_con_mathlib_entero(cl, var))
            cm["enunciado_elabora"] = not ev
            if ev:
                cm["error_del_enunciado"] = categoria(ev[0])
        cm["seg"] = round(time.time() - t0, 1)
        x["con_mathlib"] = cm
        guardar(d)
        print("  Mathlib entero %2d/%d %-30s errores=%d enunciado=%s %5.1f s" % (
            i, len(err), f["clave"][:30], cm["errores"], cm.get("enunciado_elabora"), cm["seg"]), flush=True)

    # Los que no se reproducen: ¿qué dijo el verificador? (exige teorema, etc.)
    for f in err:
        x = d["error"].get(f["clave"])
        if x and x.get("reproduce") is False and "verificador" not in x:
            r = asyncio.run(cl.check_code(f["codigo"]))
            x["verificador"] = {"estado": str(r.status),
                                "mensajes": [str(m.get("data", ""))[:200] for m in r.messages
                                             if m.get("severity") == "error"][:2]}
            guardar(d)
            print("  verificador %-30s %s" % (f["clave"][:30], x["verificador"]["estado"]), flush=True)

    xs = [x for x in d["error"].values() if "fallo" not in x]
    res = {"n": len(d["error"]), "fallos_del_instrumento": len(d["error"]) - len(xs),
           "no_reproduce": sum(1 for x in xs if not x["reproduce"]),
           "enunciado_elabora": sum(1 for x in xs if x.get("enunciado_elabora") is True),
           "enunciado_no_elabora": sum(1 for x in xs if x.get("enunciado_elabora") is False),
           "sin_variante": sum(1 for x in xs if x.get("enunciado_elabora") is None),
           "si_elabora_primer_error": dict(collections.Counter(
               x["primera"] for x in xs if x.get("enunciado_elabora") is True)),
           "si_no_elabora_error_del_enunciado": dict(collections.Counter(
               x.get("error_del_enunciado") for x in xs if x.get("enunciado_elabora") is False)),
           "con_error_de_nombre": sum(1 for x in xs if x.get("nombres")),
           "nombres_que_existen": sum(1 for x in xs for n in x.get("nombres", []) if n["existe"]),
           "nombres_que_no_existen": sum(1 for x in xs for n in x.get("nombres", []) if not n["existe"]),
           "con_error_de_instancia": sum(1 for x in xs if x.get("clases")),
           "clases_en_el_grafo": sum(1 for x in xs for c in x.get("clases", []) if c["en_grafo"]),
           "clases": sorted({c["clase"] for x in xs for c in x.get("clases", [])}),
           "con_mathlib_entero": {
               "medidos": sum(1 for x in xs if "con_mathlib" in x),
               "sin_errores": sum(1 for x in xs if x.get("con_mathlib", {}).get("errores") == 0),
               "sin_errores_y_sin_sorry": sum(1 for x in xs if x.get("con_mathlib", {}).get("errores") == 0
                                              and not x["con_mathlib"].get("sorry")),
               "estados": dict(collections.Counter(x["con_mathlib"].get("estado") for x in xs if "con_mathlib" in x)),
               "enunciado_que_pasa_a_elaborar": sum(1 for x in xs if x.get("con_mathlib", {}).get("enunciado_elabora") is True),
               "enunciado_que_sigue_sin_elaborar": dict(collections.Counter(
                   x["con_mathlib"].get("error_del_enunciado") for x in xs
                   if x.get("con_mathlib", {}).get("enunciado_elabora") is False)),
               "primer_error_que_queda": dict(collections.Counter(
                   x["con_mathlib"]["primera"] for x in xs
                   if x.get("con_mathlib", {}).get("errores")))},
           "verificador": {k: x["verificador"]["estado"] for k, x in d["error"].items() if "verificador" in x}}
    d["resumen_a"] = res
    guardar(d)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


# ═══════════════════════════════════════════════════════════════════════════
# PARTE B — los teoremas del grafo, sin Lean
# ═══════════════════════════════════════════════════════════════════════════
def parte_b() -> int:
    g = Grafo()
    t0 = time.time()
    g.cargar_teoremas()
    np = g.np
    print("teoremas en la tabla: %d · conceptos con anclas: %d · %.0f s"
          % (len(g.nombres), len(g.conceptos), time.time() - t0), flush=True)
    d = leer()

    # 1) las pruebas verificadas, una por consulta
    vistas, pruebas = set(), []
    for f in filas():
        if (str(f.get("veredicto", "")).endswith("SUCCESS") and (f.get("codigo") or "").strip()
                and f["consulta"] not in vistas):
            vistas.add(f["consulta"])
            pruebas.append(f)
    casos = []
    for f in pruebas:
        cod = f["codigo"]
        abi = abiertos(cod)
        en, pr = enunciados_y_pruebas(cod)
        usados = sorted(u for u in g.usados(pr, abi) if not fontaneria(u))
        casos.append({"clave": f["clave"], "conceptos": sorted(g.conceptos_de(en, abi)), "usados": usados})
    con = [c for c in casos if c["usados"]]
    cuenta = collections.Counter(u for c in con for u in set(c["usados"]))
    filas_b = []
    for c in con:
        propios = set(c["usados"])
        orden, ov = g.orden(c["conceptos"])
        top = [g.nombres[i] for i in orden[:max(KS)]]
        en_fibras = (sum(1 for u in propios if ov is not None and ov[g.pos[u]] > 0) if ov is not None else 0)
        rangos = []
        if len(orden):
            rk = {int(i): r for r, i in enumerate(orden)}
            rangos = sorted(rk.get(g.pos[u], -1) for u in propios)
        cnt = collections.Counter(cuenta)
        cnt.subtract(propios)
        pop = [n for n, k in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0])) if k > 0][:max(KS)]
        # EL MISMO MONTÓN (revisión del 07-11-2026). El control elige entre los
        # teoremas que usan las OTRAS consultas (~370); el grafo, entre los de
        # sus fibras (~63 500). Para no comparar universos distintos, el grafo
        # también elige dentro de ese montón, con su propio orden; y el azar,
        # 200 veces, con semilla fija.
        monton = sorted(n for n, k in cnt.items() if k > 0)
        rk_nombre = ({g.nombres[int(i)]: r for r, i in enumerate(orden)} if len(orden) else {})
        dentro = sorted(monton, key=lambda n: (rk_nombre.get(n, 10 ** 9), n))[:K_DECIDE]
        azar = random.Random(SEMILLA_AZAR + len(filas_b))
        p_azar = (sum(bool(propios & set(azar.sample(monton, min(K_DECIDE, len(monton)))))
                      for _ in range(200)) / 200) if monton else 0.0
        fila = {"clave": c["clave"], "n_conceptos": len(c["conceptos"]), "n_usados": len(propios),
                "en_fibras": en_fibras, "monton": int(len(orden)), "rangos_en_el_grafo": rangos,
                "monton_del_control": len(monton),
                "grafo_en_el_mismo_monton_acierta@%d" % K_DECIDE: bool(propios & set(dentro)),
                "azar_en_el_mismo_monton@%d" % K_DECIDE: p_azar}
        for K in KS:
            fila["grafo_acierta@%d" % K] = bool(propios & set(top[:K]))
            fila["grafo_recall@%d" % K] = len(propios & set(top[:K])) / len(propios)
            fila["control_acierta@%d" % K] = bool(propios & set(pop[:K]))
            fila["control_recall@%d" % K] = len(propios & set(pop[:K])) / len(propios)
        filas_b.append(fila)

    def media(k):
        return round(sum(f[k] for f in filas_b) / max(1, len(filas_b)), 3)

    b = sum(1 for f in filas_b if f["grafo_acierta@%d" % K_DECIDE] and not f["control_acierta@%d" % K_DECIDE])
    cc = sum(1 for f in filas_b if f["control_acierta@%d" % K_DECIDE] and not f["grafo_acierta@%d" % K_DECIDE])
    usados_tot = sum(f["n_usados"] for f in filas_b)
    res_b = {
        "pruebas_verificadas_unicas": len(casos),
        "con_al_menos_un_teorema_usado": len(con),
        "teoremas_usados": usados_tot,
        "teoremas_usados_en_las_fibras": sum(f["en_fibras"] for f in filas_b),
        "pruebas_con_conceptos": sum(1 for c in casos if c["conceptos"]),
        "monton_mediana": statistics.median([f["monton"] for f in filas_b]) if filas_b else 0,
        "rango_mediano_de_lo_usado": (statistics.median([r for f in filas_b for r in f["rangos_en_el_grafo"] if r >= 0])
                                      if any(r >= 0 for f in filas_b for r in f["rangos_en_el_grafo"]) else None),
        "por_K": {K: {"grafo_acierta": sum(f["grafo_acierta@%d" % K] for f in filas_b),
                      "control_acierta": sum(f["control_acierta@%d" % K] for f in filas_b),
                      "grafo_recall": media("grafo_recall@%d" % K),
                      "control_recall": media("control_recall@%d" % K)} for K in KS},
        "decision_K20": {"solo_grafo": b, "solo_control": cc, "p": round(mcnemar(b, cc), 4)},
        "en_el_mismo_monton_K20": {
            "grafo": sum(f["grafo_en_el_mismo_monton_acierta@%d" % K_DECIDE] for f in filas_b),
            "control": sum(f["control_acierta@%d" % K_DECIDE] for f in filas_b),
            "azar": round(sum(f["azar_en_el_mismo_monton@%d" % K_DECIDE] for f in filas_b), 1),
            "monton_mediana": (statistics.median([f["monton_del_control"] for f in filas_b])
                               if filas_b else 0)},
        "mas_usados": cuenta.most_common(15),
    }

    # 2) los 191 SORRY: ¿tocan conceptos?, ¿de qué tamaño es el montón?
    from scripts.cerrar_los_sorry_grabados import casos as casos_sorry
    sor = []
    for c in casos_sorry():
        abi = abiertos(c["codigo"])
        en, _ = enunciados_y_pruebas(c["codigo"])
        conc = g.conceptos_de(en, abi)
        orden, _ov = g.orden(conc)
        sor.append({"clave": c["clave"], "entera": c["entera"], "n_conceptos": len(conc),
                    "monton": int(len(orden)),
                    "destacados_en_el_monton": int(g.dest[orden].sum()) if len(orden) else 0})
    montones = sorted(s["monton"] for s in sor)

    def cuartil(q):
        return montones[int(q * (len(montones) - 1))] if montones else 0

    res_s = {"n": len(sor), "con_algun_concepto": sum(1 for s in sor if s["n_conceptos"]),
             "conceptos_mediana": statistics.median([s["n_conceptos"] for s in sor]) if sor else 0,
             "monton_cuartiles": [cuartil(0.25), cuartil(0.5), cuartil(0.75)],
             "monton_de_mas_de_1000": sum(1 for m in montones if m > 1000)}

    # 3) los lemas de `exact?` (de la parte A, si ya corrió)
    ex = {}
    for k, v in d.get("exact", {}).items():
        lema = v.get("lema")
        conc = g.conceptos_de(v.get("enunciado", ""), v.get("abiertos", []))
        orden, ov = g.orden(conc)
        r = None
        if lema in g.pos and len(orden):
            hit = np.nonzero(orden == g.pos[lema])[0]
            r = int(hit[0]) if len(hit) else None
        ex[k] = {"lema": lema, "conceptos": sorted(conc), "monton": int(len(orden)),
                 "en_fibras": bool(lema in g.pos and ov is not None and ov[g.pos[lema]] > 0),
                 "posicion_en_el_grafo": r}

    d["parte_b"] = {"pruebas": res_b, "filas_pruebas": filas_b, "sorry": res_s, "filas_sorry": sor,
                    "exact": ex}
    guardar(d)
    print(json.dumps({"pruebas": res_b, "sorry": res_s, "exact": ex}, ensure_ascii=False, indent=1))
    return 0


# ═══════════════════════════════════════════════════════════════════════════
# PARTE J — el juez sobre las pruebas que Mathlib entero completa (API)
# ═══════════════════════════════════════════════════════════════════════════
def parte_j(tope: float) -> int:
    """El juez calibrado (nucleo/fidelidad.py) sobre los ERROR que con Mathlib
    entero compilan sin errores ni sorry: ¿dicen lo que se preguntó?"""
    import asyncio
    from nucleo import fidelidad
    from nucleo.lean.cascada_sesion import partir
    from nucleo.lean.client import LeanClient
    from nucleo.rutas import RAIZ as R
    from scripts.campana_de_grabacion import _cargar_clave

    d = leer()
    d.setdefault("juez", {})
    cl = LeanClient(project_path=R)
    por = {f["clave"]: f for f in filas()}
    pend = [k for k, x in d.get("error", {}).items()
            if (x.get("con_mathlib") or {}).get("errores") == 0
            and not x["con_mathlib"].get("sorry") and k not in d["juez"]]
    print("por juzgar: %d" % len(pend))
    if not pend:
        return 0
    if not _cargar_clave():
        print("sin clave de API")
        return 1
    libro = os.path.join(RAIZ, "data", "uso_llm.json")

    def gastado():
        return float(sum(v.get("dolares", 0.0) for v in
                         json.load(io.open(libro, encoding="utf-8")).get("por_modelo", {}).values()))

    llm = fidelidad.cliente(api_key=os.environ["ANTHROPIC_API_KEY"])
    g0 = gastado()
    for k in pend:
        if gastado() - g0 + 0.006 > tope:
            print("TOPE de %.2f $: se para" % tope)
            break
        _cab, cuerpo, _ = partir(cl._normalize_code(por[k]["codigo"]))
        fiel, motivo = asyncio.run(fidelidad.juzgar(llm, por[k]["consulta"], "import Mathlib\n" + cuerpo))
        d["juez"][k] = {"fiel": fiel, "motivo": motivo}
        guardar(d)
        print("  %-32s %s · %s" % (k[:32], {True: "FIEL", False: "INFIEL", None: "sin dictamen"}[fiel], motivo[:90]))
    print("gasto del juez: %.4f $" % (gastado() - g0))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parte", choices=("A", "B", "J"), required=True)
    ap.add_argument("--tope", type=float, default=0.03, help="tope duro del juez (parte J)")
    a = ap.parse_args()
    if a.parte == "J":
        return parte_j(a.tope)
    return parte_a() if a.parte == "A" else parte_b()


if __name__ == "__main__":
    sys.exit(main())
