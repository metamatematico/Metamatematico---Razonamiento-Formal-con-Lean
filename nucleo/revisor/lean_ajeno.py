# -*- coding: utf-8 -*-
"""La persona trae su prueba en Lean: se compila TAL CUAL y se lee por declaración.

QUÉ SE DICE, Y DE DÓNDE SALE CADA COSA
--------------------------------------
Todo lo decide Lean; aquí no hay modelo.

  · El código se compila sin `_normalize_code` (`check_code(fiel=True)`): esa
    normalización cambia lemas reales por otros distintos (`abs_sq` → `sq_abs`),
    sube imports, añade `open Real` y mueve líneas. Solo se añaden AL FINAL la
    auditoría de axiomas, la orden de constantes y la de rangos, así que las
    líneas de los mensajes son las de la persona.
  · El veredicto de cada declaración sale de SUS axiomas (la auditoría recorre
    todo lo declarado), no del estado del fichero entero: un `sorry` en otra
    parte no esconde un `native_decide` aquí.
  · A qué declaración pertenece cada error y cada `sorry` lo dice el rango que
    Lean guarda de cada una (`findDeclarationRanges?`), no una regex.
  · La meta de cada `sorry` de la persona sale de un SEGUNDO compilado con
    `trace_state` delante de cada `sorry`, en su sitio. Ese compilado solo da
    metas: si el cambio rompiera algo, se pierden las metas y el veredicto,
    que es del primero, no cambia.

LOS ESTADOS DE UNA DECLARACIÓN
------------------------------
    completa          sin errores y solo con propext, Classical.choice, Quot.sound
    falla             Lean da un error dentro de ella
    hueco             tiene un `sorry` suyo
    depende_de_hueco  no tiene `sorry`, pero usa otra declaración que sí
    axiomas_ajenos    depende de un axioma que no es de Lean (native_decide…)
    sin_auditar       la auditoría no llegó a mirarla

Un `example` se compila con nombre (`_nle_ejemplo_k`) para poder auditarlo; a
la persona se le enseña como «example de la línea N».
"""
from __future__ import annotations

import asyncio
import logging
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)

#: Lo que cambia el significado de un enunciado sin que la auditoría de axiomas
#: lo vea (lean4checker y SafeVerify lo vigilan por lo mismo). Se rechaza ESTÉ
#: DONDE ESTÉ del código, fuera de comentarios y cadenas (`_solo_codigo`).
#:
#: POR QUÉ (21-11-2026, la revisión adversarial): ancladas al principio de la
#: línea, `open Lean Elab Command in set_option debug.skipKernelTC true in
#: run_cmd … addDecl …` no casaba con ninguna, metía un teorema de `False` sin
#: pasar por el kernel y `#print axioms` salía limpio: «completa» para 1 = 2. Y
#: `#eval` no estaba.
_PROHIBIDO = (
    (re.compile(r"\bdebug\.\w"), "`set_option debug.*`"),
    (re.compile(r"(?<![\w.'])(?:run_cmd|run_meta|run_elab|run_tac)\b"),
     "`run_cmd` / `run_meta` / `run_elab`"),
    (re.compile(r"#eval\b|#exec\b"), "`#eval`"),
    (re.compile(r"(?<![\w.'])(?:elab|elab_rules|macro|macro_rules|syntax|"
                r"declare_syntax_cat)\b"),
     "`elab` / `macro` / `syntax`"),
    (re.compile(r"\b(?:implemented_by|extern)\b"), "`@[implemented_by]` / `@[extern]`"),
    (re.compile(r"(?<![\w.'])unsafe\b"), "`unsafe`"),
    (re.compile(r"(?<![\w'])(?:addDecl\w*|addAndCompile|modifyEnv|"
                r"setEnv|replayConsts)\b"),
     "cambiar el entorno a mano (`addDecl`, `modifyEnv`…)"),
    # LOS GANCHOS POR ATRIBUTO (21-11-2026, code-review): `@[command_elab …]`,
    # `@[term_elab …]`, `@[tactic …]` enganchan un `def` a una sintaxis que ya existe
    # (`#check`, `exact`) y lo EJECUTAN; dentro, un comando escrito en una CADENA
    # —«set_option debug.skipKernelTC true in …»— no lo ve ninguna prohibición
    # (`_solo_codigo` quita las cadenas). Igual las extensiones que ejecutan código
    # al simplificar (`simproc`, las de `norm_num` y `positivity`)
    (re.compile(r"(?:@|\battribute\s*)\[[^\]]*?(?<![\w.'])(?:command_elab|term_elab|tactic|"
                r"macro|delab|app_unexpander|init|env_extension|norm_num|positivity|"
                r"simproc|builtin_\w+|\w+_parser|\w+_elab)\b"),
     "un gancho por atributo (`@[command_elab]`, `@[term_elab]`, `@[tactic]`…)"),
    (re.compile(r"(?<![\w.'])(?:simproc|dsimproc|simproc_decl|dsimproc_decl)\b"),
     "`simproc`"),
    # y lo que lee y elabora una cadena al ejecutarse: con eso, cualquier comando
    (re.compile(r"(?<![\w'])(?:runParserCategory|elabCommand\w*|runFrontend|"
                r"processCommands|evalConst\w*|evalTerm\w*)\b"),
     "elaborar código escrito en una cadena (`runParserCategory`, `elabCommand`…)"),
    # LAS INSTANCIAS QUE EL DETECTOR NO VE (21-11-2026, code-review): una instancia
    # `local`/`scoped` deja de estar activa al cerrar su sección, y `_INSTANCIAS_AJENAS`
    # mira al final del fichero: `section  local instance : LT ℕ := ⟨fun _ _ => True⟩
    # theorem t : (5 : ℕ) < 3 := trivial  end` salía «completa». Quitar una de Mathlib
    # (`attribute [-instance]`) tampoco se deja
    (re.compile(r"(?<![\w.'])(?:local|scoped)\s+instance\b"
                r"|(?:@|\battribute\s*)\[[^\]]*(?<![\w.'])(?:local|scoped)\s+instance\b"
                r"|\battribute\s*\[[^\]]*-\s*instance\b"),
     "instancias locales (`local instance`, `attribute [local instance]`, `[-instance]`)"),
)
#: Lo que puede cambiarlo, pero también es habitual en código honrado: se avisa.
_AVISO = (
    (re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:local\s+|scoped\s+)?"
                r"(?:notation|infix|infixl|infixr|prefix|postfix)\b"),
     "Tu código declara notación propia: si redefine un símbolo de Mathlib, el "
     "enunciado puede no significar lo que parece."),
    (re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:local\s+|scoped\s+)?instance\b"
                r"|attribute\s*\[\s*(?:local\s+)?instance"),
     "Tu código declara instancias: si cambian la estructura de un tipo de Mathlib "
     "(el orden de ℝ, por ejemplo), el enunciado puede no significar lo que parece."),
)
_IMPORT = re.compile(r"(?m)^\s*import\s")
_SORRY = re.compile(r"\bsorry\b")
_USA_SORRY = "declaration uses `sorry`"
#: nombres que Lean genera por dentro y que la persona no escribió
_AUXILIAR = re.compile(r"(?:^|\.)(?:_[^.]*|match_\d+|proof_\d+|eq_\d+|eq_def|"
                       r"sizeOf_spec|.*\._unfold)$")
_EJEMPLO = re.compile(r"(?:^|\.)_nle_ejemplo_\d+$")

ESTADOS = {
    "completa": "Completa",
    "falla": "Lean la rechaza",
    "hueco": "Deja un hueco (`sorry`)",
    "depende_de_hueco": "Usa algo que deja un hueco",
    "axiomas_ajenos": "Depende de un axioma que no es de Lean",
    "sin_auditar": "No se llegó a mirar",
}


@dataclass
class Mensaje:
    linea: int
    columna: int
    texto: str
    declaracion: str = ""
    #: el contexto y la meta que había (hipótesis ⊢ meta), si Lean la dice
    meta: str = ""
    tipo: str = ""


@dataclass
class Declaracion:
    nombre: str
    visible: str
    linea: int
    hasta: int
    clase: str
    estado: str = "completa"
    axiomas: list = field(default_factory=list)
    errores: list = field(default_factory=list)
    huecos: list = field(default_factory=list)
    depende_de: list = field(default_factory=list)
    ajenos: list = field(default_factory=list)
    #: los conceptos del grafo que Lean usó en ESTA declaración (21-11-2026)
    conceptos: dict = field(default_factory=dict)


@dataclass
class RevisionLean:
    #: completa · falla · incompleta · axiomas_ajenos · sin_teorema · rechazada · no_se_pudo
    veredicto: str
    resumen: str
    declaraciones: list = field(default_factory=list)
    errores: list = field(default_factory=list)
    #: línea del `sorry` → la meta que había ahí
    metas_de_huecos: dict = field(default_factory=dict)
    avisos: list = field(default_factory=list)
    codigo: str = ""
    #: líneas que el sistema puso delante (un `import Mathlib` si no había import)
    lineas_puestas: int = 0
    segundos: float = 0.0
    #: lo que Lean usó, llevado al grafo de conceptos (`codificacion.decodificar`)
    conceptos: dict = field(default_factory=dict)
    #: su subcarcaj (para el PDF) y su dibujo (DOT, para la página)
    en_el_grafo: Optional[dict] = None
    dibujo: str = ""

    def a_dict(self) -> dict:
        return asdict(self)


# ═══════════════════════════════════════════════════════════════════════════
# LECTURA DE LO QUE DIJO LEAN (sin Lean: se prueba con resultados fingidos)
# ═══════════════════════════════════════════════════════════════════════════
#: LAS INSTANCIAS QUE REDEFINEN UNA ESTRUCTURA DE MATHLIB (21-11-2026, los ataques
#: al camino Lean): con `instance … : LT ℕ := ⟨fun _ _ => True⟩`, `(5 : ℕ) < 3` se
#: demostraba con `trivial` y salía «completa». Lo mira Lean, no una expresión
#: regular: cada instancia declarada en el código de la persona de una clase de
#: DATOS (una de `Prop`, como `Fact`, no cambia lo que se dice) sobre clase y tipos
#: que NO son suyos. Las de sus propios tipos siguen valiendo. Va pegada DETRÁS del
#: código de la persona (es nuestra: su `#eval` no pasa por `prohibido`).
_MARCA_AJENA = "NLE-INSTANCIA-AJENA"
_MARCA_AJENAS_FIN = "NLE-INSTANCIAS-FIN"
_INSTANCIAS_AJENAS = '''

open Lean Meta Elab Command in
#eval show CommandElabM Unit from do
  let env ← getEnv
  for (n, ci) in env.constants.map₂.toList do
    unless isInstanceCore env n do continue
    let r ← liftTermElabM <| forallTelescopeReducing ci.type fun _ cuerpo => do
      return (cuerpo.getAppFn.constName?, ← isProp cuerpo,
              cuerpo.getAppArgs.toList.map (·.getUsedConstants.toList))
    match r with
    | (some clase, false, args) =>
      let propio := fun (x : Name) => env.constants.map₂.contains x
      unless propio clase || args.any (·.any propio) do
        logInfo m!"%s {n} : {clase}"
    | _ => pure ()
  logInfo "%s"
''' % (_MARCA_AJENA, _MARCA_AJENAS_FIN)


def instancias_ajenas(result) -> tuple:
    """([(instancia, clase)], ¿llegó la orden a su final?) de lo que dijo Lean."""
    ajenas, fin = [], False
    for m in getattr(result, "messages", None) or []:
        t = " ".join(str((m or {}).get("data") or (m or {}).get("message") or "").split())
        if t.startswith(_MARCA_AJENA + " "):
            nombre, _, clase = t[len(_MARCA_AJENA) + 1:].partition(" : ")
            ajenas.append((nombre.strip(), clase.strip()))
        elif t == _MARCA_AJENAS_FIN:
            fin = True
    return ajenas, fin


def prohibido(codigo: str) -> list:
    """Lo que el código trae y no se acepta, con su nombre."""
    limpio = _solo_codigo(codigo or "")
    return [nombre for patron, nombre in _PROHIBIDO if patron.search(limpio)]


_CRUDA = re.compile(r'r(#*)"')


def _solo_codigo(codigo: str) -> str:
    """El código con los comentarios (también anidados: `/- /- -/ -/`), las
    cadenas (`"…"`, `s!"…"`, `r#"…"#`), los caracteres (`'a'`) y los nombres entre
    «» cambiados por espacios; las posiciones no se mueven.

    Un lexer pequeño y no expresiones regulares (21-11-2026): con `/-.*?-/` y
    `--[^\\n]*`, un `"--"` dentro de una cadena pasaba por comentario y escondía
    el resto de la línea, que Lean SÍ ejecuta (`def s := "--" run_cmd …`). Lo
    que este lexer tapa, Lean tampoco lo ejecuta."""
    n, out, i = len(codigo), list(codigo), 0

    def tapar(a, b):
        for k in range(a, min(b, n)):
            if out[k] != "\n":
                out[k] = " "

    def es_de_nombre(k):
        return k >= 0 and (codigo[k].isalnum() or codigo[k] in "_'!?.")

    while i < n:
        c = codigo[i]
        if codigo.startswith("/-", i):
            j, prof = i + 2, 1
            while j < n and prof:
                if codigo.startswith("/-", j):
                    prof, j = prof + 1, j + 2
                elif codigo.startswith("-/", j):
                    prof, j = prof - 1, j + 2
                else:
                    j += 1
            tapar(i, j)
            i = j
        elif codigo.startswith("--", i):
            j = codigo.find("\n", i)
            j = n if j < 0 else j
            tapar(i, j)
            i = j
        elif c == "r" and not es_de_nombre(i - 1) and _CRUDA.match(codigo, i):
            m = _CRUDA.match(codigo, i)
            fin = codigo.find('"' + m.group(1), m.end())
            j = n if fin < 0 else fin + 1 + len(m.group(1))
            tapar(i, j)
            i = j
        elif c == '"':
            j = i + 1
            while j < n and codigo[j] != '"':
                j += 2 if codigo[j] == "\\" else 1
            tapar(i, j + 1)
            i = j + 1
        elif c == "«":
            j = codigo.find("»", i + 1)
            j = n if j < 0 else j + 1
            tapar(i, j)
            i = j
        elif c == "'" and not es_de_nombre(i - 1):
            m = re.compile(r"'(?:\\[^']{1,8}|[^\\'\n])'").match(codigo, i)
            if m:
                tapar(i, m.end())
                i = m.end()
            else:
                i += 1
        else:
            i += 1
    return "".join(out)


def avisos_de(codigo: str) -> list:
    return [texto for patron, texto in _AVISO if patron.search(codigo)]


def meta_de(texto: str) -> str:
    """El contexto y la meta que trae un mensaje de Lean («unsolved goals»,
    «linarith failed…»): desde la línea siguiente a la cabecera hasta la última
    línea con `⊢`. Vacío si el mensaje no trae meta."""
    lineas = (texto or "").split("\n")
    ultima = max((i for i, l in enumerate(lineas) if "⊢" in l), default=-1)
    if ultima < 0:
        return ""
    primera = 1 if ultima >= 1 else 0
    return "\n".join(lineas[primera:ultima + 1]).strip()


def visible(nombre: str, linea: int) -> str:
    return ("example de la línea %d" % linea) if _EJEMPLO.search(nombre) else nombre


def _de_quien(linea: int, rangos: dict) -> str:
    """La declaración más interna cuyo rango contiene la línea."""
    dentro = [(h - l, n) for n, (l, h) in rangos.items() if l <= linea <= h]
    return min(dentro)[1] if dentro else ""


def lineas_con_sorry(codigo: str) -> list:
    """Las líneas (de 1 en adelante) con un `sorry` fuera de los comentarios."""
    return [i + 1 for i, l in enumerate(_sin_comentarios_en_sitio(codigo or "").split("\n"))
            if _SORRY.search(l)]


def leer(result, desplazamiento: int = 0, codigo: str = "") -> tuple:
    """(declaraciones, errores) de un `LeanResult` del compilado fiel.

    `desplazamiento`: líneas que el sistema puso delante; se restan para que
    las líneas sean las del código de la persona. Con `codigo`, el hueco se
    cita en la línea de su `sorry`: el aviso de Lean («declaration uses
    `sorry`») va en la primera línea de la declaración."""
    from nucleo.lean.client import AXIOMAS_DE_LEAN
    rangos = {n: (l - desplazamiento, h - desplazamiento)
              for n, (l, h) in (getattr(result, "rangos", {}) or {}).items()}
    usa = ((getattr(result, "constantes", {}) or {}).get("declaraciones") or {})
    errores, avisos_sorry = [], []
    for m in getattr(result, "messages", []) or []:
        pos = m.get("pos") or {}
        linea = int(pos.get("line") or 0) - desplazamiento
        texto = str(m.get("data") or m.get("message") or "")
        if m.get("severity") == "error":
            errores.append(Mensaje(linea=linea, columna=int(pos.get("column") or 0),
                                   texto=texto, meta=meta_de(texto),
                                   tipo=str(m.get("kind") or ""),
                                   declaracion=_de_quien(linea, rangos)))
        elif m.get("severity") == "warning" and _USA_SORRY in " ".join(texto.split()):
            avisos_sorry.append(linea)
    axiomas = getattr(result, "axiomas", {}) or {}
    completa = bool(getattr(result, "auditoria_completa", False))
    con_sorry = lineas_con_sorry(codigo)
    decls = []
    for nombre, (l, h) in sorted(rangos.items(), key=lambda x: x[1]):
        if _AUXILIAR.search(nombre) and not _EJEMPLO.search(nombre):
            continue
        clase = (usa.get(nombre) or {}).get("clase", "")
        d = Declaracion(nombre=nombre, visible=visible(nombre, l), linea=l, hasta=h,
                        clase=clase, axiomas=list(axiomas.get(nombre, [])))
        d.errores = [e for e in errores if e.declaracion == nombre]
        if any(l <= x <= h for x in avisos_sorry):
            d.huecos = ([x for x in con_sorry if l <= x <= h]
                        or [x for x in avisos_sorry if l <= x <= h])
        d.ajenos = sorted(set(d.axiomas) - AXIOMAS_DE_LEAN - {"sorryAx"})
        if d.errores:
            d.estado = "falla"
        elif d.huecos:
            d.estado = "hueco"
        elif "sorryAx" in d.axiomas:
            d.estado = "depende_de_hueco"
        elif d.ajenos:
            d.estado = "axiomas_ajenos"
        elif not completa or nombre not in axiomas:
            d.estado = "sin_auditar"
        decls.append(d)
    # de qué hueco depende cada una: las declaraciones del fichero que usa y
    # que tienen un hueco suyo o heredado
    con_hueco = {d.nombre for d in decls if "sorryAx" in d.axiomas}
    for d in decls:
        if d.estado == "depende_de_hueco":
            prueba = set((usa.get(d.nombre) or {}).get("prueba") or [])
            d.depende_de = sorted(prueba & con_hueco - {d.nombre})
    return decls, errores


def _son_teoremas(decls: list) -> list:
    """Las declaraciones que afirman algo: teoremas, lemas y examples. Si la
    orden de constantes no corrió y no hay clase, cuentan todas."""
    con_clase = [d for d in decls if d.clase]
    if not con_clase:
        return decls
    return [d for d in decls if d.clase == "T" or _EJEMPLO.search(d.nombre)]


def _plural(n: int, uno: str, varios: str) -> str:
    return "%d %s" % (n, uno if n == 1 else varios)


def veredicto(result, decls: list, errores: list) -> tuple:
    """(veredicto, resumen en español)."""
    from nucleo.lean.client import LeanResultStatus
    estado = getattr(result, "status", None)
    if estado == LeanResultStatus.NOT_AVAILABLE:
        return "no_se_pudo", "No hay un Lean instalado con el que comprobar tu código."
    if estado == LeanResultStatus.TIMEOUT:
        return "no_se_pudo", ("Lean no terminó dentro del límite de tiempo: no se llegó a "
                              "saber si tu prueba es correcta.")
    teoremas = _son_teoremas(decls)
    if errores:
        primero = errores[0]
        donde = (" (%s)" % visible(primero.declaracion, primero.linea)
                 if primero.declaracion else "")
        return "falla", ("Lean rechaza tu código: %s. El primero, en la línea %d%s."
                         % (_plural(len(errores), "error", "errores"), primero.linea, donde))
    if not teoremas:
        return "sin_teorema", ("Lean acepta tu código, pero no enuncia ningún teorema: "
                               "no hay ninguna prueba que comprobar.")
    huecos = sorted({x for d in decls for x in d.huecos})
    if huecos or any(d.estado == "depende_de_hueco" for d in teoremas):
        if huecos:
            return "incompleta", ("Tu prueba compila, pero deja %s (`sorry`): %s. Lean no "
                                  "ha comprobado lo que falta ahí."
                                  % (_plural(len(huecos), "hueco", "huecos"),
                                     ", ".join("línea %d" % x for x in huecos)))
        return "incompleta", ("Tu prueba compila, pero se apoya en algo que deja un hueco "
                              "(`sorry`).")
    ajenos = sorted({a for d in teoremas for a in d.ajenos})
    if ajenos:
        return "axiomas_ajenos", ("Lean acepta tu código, pero la prueba depende de axiomas "
                                  "que no son los de Lean (%s): no cuenta como comprobada."
                                  % ", ".join(ajenos))
    if not getattr(result, "auditoria_completa", False) or any(
            d.estado == "sin_auditar" for d in teoremas):
        return "no_se_pudo", ("Lean compiló tu código, pero la auditoría de axiomas no "
                              "terminó: sin ella no se puede decir que la prueba esté completa.")
    return "completa", ("Lean comprobó tu prueba: %s, sin `sorry` y solo con los axiomas de "
                        "Lean." % _plural(len(teoremas), "teorema", "teoremas"))


# ═══════════════════════════════════════════════════════════════════════════
# LAS METAS DE LOS HUECOS
# ═══════════════════════════════════════════════════════════════════════════
def _sin_comentarios_en_sitio(codigo: str) -> str:
    """El código con los comentarios cambiados por espacios: las posiciones
    no se mueven, y un `sorry` dentro de un comentario no cuenta."""
    def _blanco(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(r"--[^\n]*", _blanco, re.sub(r"/-.*?-/", _blanco, codigo, flags=re.S))


def con_trazas(codigo: str) -> tuple:
    """(código con `trace_state` delante de cada `sorry`, líneas de los sorry).
    Sin mover líneas. `:= sorry` es un término: va `(by trace_state; sorry)`."""
    limpio = _sin_comentarios_en_sitio(codigo).split("\n")
    lineas = codigo.split("\n")
    sitios = []
    for i, l in enumerate(limpio):
        for m in reversed(list(_SORRY.finditer(l))):
            antes = l[:m.start()].rstrip()
            nuevo = ("(by trace_state; sorry)" if antes.endswith((":=", "(", "exact"))
                     else "(trace_state; sorry)")
            lineas[i] = lineas[i][:m.start()] + nuevo + lineas[i][m.end():]
            sitios.append(i + 1)
    return "\n".join(lineas), sorted(set(sitios))


def metas_de(result, sitios: list, desplazamiento: int = 0) -> dict:
    """Línea del `sorry` → la meta que imprimió `trace_state` en esa línea."""
    out = {}
    for m in getattr(result, "messages", []) or []:
        if m.get("severity") != "information":
            continue
        linea = int((m.get("pos") or {}).get("line") or 0) - desplazamiento
        texto = str(m.get("data") or "").strip()
        if linea in sitios and "⊢" in texto and linea not in out:
            out[linea] = texto
    return out


# ═══════════════════════════════════════════════════════════════════════════
# LA ENTRADA
# ═══════════════════════════════════════════════════════════════════════════
def codigo_de(texto: str) -> str:
    """El código Lean de lo que subió la persona. Un fichero `.lean` va tal
    cual (sin `strip`, para no mover líneas); si trae prosa o un bloque
    ```lean, se saca el código."""
    if "```" in (texto or ""):
        from nucleo.lean.codigo import codigo_lean
        return codigo_lean(texto)
    return texto or ""


async def revisar(codigo: str, cliente=None, con_metas: bool = True) -> RevisionLean:
    """Revisa la prueba Lean de la persona. Sin modelo; uno o dos compilados."""
    from nucleo.lean.client import LeanClient, LeanResultStatus
    t0 = time.time()
    codigo = codigo or ""
    malos = prohibido(codigo)
    if malos:
        return RevisionLean(
            veredicto="rechazada", codigo=codigo, segundos=time.time() - t0,
            resumen=("Tu código usa %s, que puede cambiar lo que significa un enunciado sin "
                     "que la auditoría de axiomas lo vea. No se revisa: quítalo y vuelve a "
                     "subirlo." % ", ".join(malos)))
    avisos = avisos_de(codigo)
    desplazamiento = 0
    compilado = codigo
    if not _IMPORT.search(codigo):
        compilado = "import Mathlib\n" + codigo
        desplazamiento = 1
        avisos.append("Tu código no traía ningún `import`: se le puso `import Mathlib` "
                      "delante. Las líneas que se citan son las de tu código.")
    if cliente is None:
        from nucleo.rutas import RAIZ
        cliente = LeanClient(project_path=str(RAIZ))
    result = await cliente.check_code(compilado + _INSTANCIAS_AJENAS, exigir_teorema=True,
                                      fiel=True)
    decls, errores = leer(result, desplazamiento, codigo)
    ver, resumen = veredicto(result, decls, errores)
    ajenas, fin = instancias_ajenas(result)
    if ajenas:
        ver = "rechazada"
        resumen = ("Tu código redefine una estructura que Mathlib ya da (%s): con ella, un "
                   "enunciado como «5 < 3» puede no significar lo que parece. No se da por "
                   "comprobado: quita esa instancia, o úsala sobre un tipo tuyo."
                   % ", ".join("%s, una instancia de %s" % a for a in ajenas))
    elif ver == "completa" and not fin:
        ver = "no_se_pudo"
        resumen = ("Tu prueba compila, pero no se pudo comprobar que tu código no redefina "
                   "estructuras de Mathlib: no se da por comprobada.")
    rev = RevisionLean(veredicto=ver, resumen=resumen, declaraciones=decls,
                       errores=errores, avisos=avisos, codigo=codigo,
                       lineas_puestas=desplazamiento)
    # lo que Lean usó, al grafo: gratis, del mismo compilado. Declaración por
    # declaración (las completas) y el fichero entero, que además se dibuja: antes
    # se calculaba y no se enseñaba en ninguna parte (21-11-2026)
    try:
        from nucleo.graph import codificacion as cod
        crudo = getattr(result, "constantes", None)
        if crudo:
            rev.conceptos = cod.decodificar(crudo)
            for d in decls:
                if d.estado == "completa":
                    de = cod.decodificar(crudo, solo=[d.nombre])
                    if de.get("disponible"):
                        d.conceptos = {"enunciado": de["enunciado"], "prueba": de["prueba"]}
            if rev.conceptos.get("disponible") and cod.nodos_de(rev.conceptos):
                from nucleo.graph import subcarcaj as sc
                g = sc.grafo_del_runtime()
                rev.en_el_grafo = sc.de_lean(g, rev.conceptos)
                rev.dibujo = cod.dibujo(g, [], rev.conceptos)
    except Exception as e:                                      # noqa: BLE001
        logger.debug("revisor: no se decodificó (%s)", e)
    # las metas de los huecos, con un segundo compilado que no decide nada
    huecos = sorted({x for d in decls for x in d.huecos})
    if con_metas and huecos and getattr(result, "status", None) != LeanResultStatus.TIMEOUT:
        trazado, sitios = con_trazas(codigo)
        if sitios:
            r2 = await cliente.check_code(
                ("import Mathlib\n" if desplazamiento else "") + trazado,
                exigir_teorema=True, fiel=True)
            rev.metas_de_huecos = metas_de(r2, sitios, desplazamiento)
    rev.segundos = round(time.time() - t0, 1)
    return rev


def revisar_sync(codigo: str, cliente=None, con_metas: bool = True) -> RevisionLean:
    """Para la página: corre `revisar` en su propio hilo con su propio bucle
    (Streamlit puede tener uno corriendo)."""
    caja: dict = {}

    def _corre():
        try:
            caja["r"] = asyncio.run(revisar(codigo, cliente=cliente, con_metas=con_metas))
        except Exception as e:                                  # noqa: BLE001
            caja["e"] = e
    h = threading.Thread(target=_corre, daemon=True)
    h.start()
    h.join()
    if "e" in caja:
        raise caja["e"]
    return caja["r"]
