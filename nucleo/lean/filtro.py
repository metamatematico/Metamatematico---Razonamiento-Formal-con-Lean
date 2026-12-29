# -*- coding: utf-8 -*-
"""Lo que no se manda a Lean: compilar un fichero es ejecutar lo que traiga.

El código viene de fuera —lo pega una persona, o lo escribe un modelo que ha leído un documento
que puede ser de otro— y se compila en el ordenador de quien usa el sistema. Una sola lista para
todas las entradas:

  · el chat y el modo Consultores: `client.check_code` (`prohibido`)
  · el Lean que se pega en el Verificador: `revisor/lean_ajeno.py` (`mirar`)
  · los pasos y los hechos de un documento: `revisor/formal.py`, `revisor/enlace.py` (`se_ejecuta`)
  · sus definiciones y las pruebas que da el modelo: `revisor/hoja.py`, `revisor/probar.py` (`mirar`)

DOS BARRERAS. La primera son los GANCHOS: lo que hace correr algo mientras Lean compila (`#eval`,
`run_tac`, un atributo…). Siempre puede faltar uno: `aesop (add safe foo)` ejecuta `foo` si es una
táctica. La segunda son los NOMBRES de lo que toca el ordenador (`IO`, `Lean.Elab…`): sin
nombrarlo, un gancho que no esté en la lista no tiene con qué hacer daño.

LO QUE SE MIRA ES LO QUE SE COMPILA (29-12-2026). Antes se tapaban las cadenas y los comentarios, y
Lean no los lee igual que nosotros: elabora el código de `s!"{…}"`; en `{x //-x = x}` y en
`rw [<--h]` no empieza ningún comentario; y una comilla sin cerrar es un error tras el que sigue
leyendo órdenes ahí dentro. Las ocho formas probadas se ejecutaban. Ahora se mira el texto tal
cual, y ADEMÁS como creemos que lo lee Lean (`_leido`): solo así se ve `local /- -/ instance`, o lo
que va detrás de un `]` escrito en una cadena. Con que case una de las dos, no se acepta.

ES UNA LISTA DE LO CONOCIDO, NO UN RECINTO CERRADO: para eso, Lean tendría que correr sin permiso
para escribir ni para salir a la red. Falsos positivos medidos el 29-12-2026: 0 en los 2 950
códigos distintos que el modelo ha escrito en el chat.
"""
from __future__ import annotations

import re

_ABRE_O_CIERRA = re.compile(r"/-|-/")
_NOMBRE = re.compile(r"(?:«[^»]*»|[^\W\d][\w'!?]*)(?:\.(?:«[^»]*»|[\w'!?]+))*")


def _cierra(codigo: str, i: int) -> int:
    """Dónde acaba el comentario de bloque que se abre en `i` (van unos dentro de otros)."""
    prof = 0
    for m in _ABRE_O_CIERRA.finditer(codigo, i):
        prof += 1 if m.group(0) == "/-" else -1
        if not prof:
            return m.end()
    return len(codigo)


class _Seguidas:
    """Dos palabras que Lean lee una detrás de otra, con espacios y comentarios en medio: `open …
    Lean` (lejos: con otros nombres antes), `local … instance`. Arranca justo detrás de la primera, y
    ahí no hay que adivinar si un `/-` abre un comentario. Se usa como una expresión regular."""

    def __init__(self, primera: str, segunda: str, lejos: bool = False):
        self.primera, self.segunda, self.lejos = re.compile(primera), segunda, lejos

    def finditer(self, codigo: str):
        """Los tramos (desde, hasta)."""
        i = 0
        while m := self.primera.search(codigo, i):
            i = j = m.end()
            while j < len(codigo):
                if codigo[j].isspace():
                    j += 1
                elif codigo.startswith("--", j):
                    j = codigo.find("\n", j) + 1 or len(codigo)
                elif codigo.startswith("/-", j):
                    j = _cierra(codigo, j)
                elif nombre := _NOMBRE.match(codigo, j):
                    j = nombre.end()
                    i = j if self.lejos else i      # lo ya leído no se vuelve a leer
                    if re.sub(r"[«»]|^_root_\.", "", nombre.group(0)) == self.segunda:
                        yield m.start(), j
                    elif self.lejos:
                        continue
                    break
                else:
                    break

    def search(self, codigo: str):
        return next(self.finditer(codigo), None)


#: Lo que va en `@[…]`: con otras listas dentro (`rule_sets := [X]`), y sin que lo cierre un `]`
#: escrito en una cadena o en un comentario.
_LISTA = (r'(?:[^\[\]"/]|/(?!-)|"(?:[^"\\]|\\.)*"|/-(?:(?!-/)[\s\S])*-/'
          r'|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*?')

#: Se busca ESTÉ DONDE ESTÉ (21-11-2026, la revisión adversarial): ancladas al principio de la
#: línea, `open Lean Elab Command in set_option debug.skipKernelTC true in run_cmd … addDecl …` no
#: casaba con ninguna, metía un teorema de `False` sin pasar por el kernel y `#print axioms` salía
#: limpio: «completa» para 1 = 2.
PROHIBIDO = (
    (re.compile(r"\bdebug»?\.[\w«]"), "`set_option debug.*`"),
    # las tres últimas van DENTRO de una prueba o de un término (28-12-2026; salen de recorrer la
    # fuente de esta versión de Lean y de Mathlib)
    (re.compile(r"(?<![\w.'])(?:run_cmd|run_meta|run_elab|run_conv|run_tacq?|by_elabq?)\b"),
     "`run_cmd` / `run_meta` / `run_elab` / `run_tac` / `by_elab`"),
    (re.compile(r"#eval\b|#exec\b"), "`#eval`"),
    (re.compile(r"(?<![\w.'])(?:elab|elab_rules|macro|macro_rules|syntax|"
                r"declare_syntax_cat)\b"),
     "`elab` / `macro` / `syntax`"),
    (re.compile(r"\b(?:implemented_by|extern)\b"), "`@[implemented_by]` / `@[extern]`"),
    # con lo que empieza así (28-12-2026): una táctica evalúa su configuración con lo inseguro
    # permitido (`Lean/Elab/Tactic/Config.lean`), y `simp (config := unsafeBaseIO …)` se ejecuta
    (re.compile(r"(?<![\w'])unsafe\w*"), "`unsafe`, `unsafeIO`…"),
    # LO QUE TOCA EL DISCO O SALE A LA RED (28-12-2026): lo que lee `include_str` saldría en un
    # mensaje de error, que se enseña y vuelve al modelo; las búsquedas mandan fuera lo que se les
    # escribe, o la meta entera, también desde dentro de una prueba; `#clear_deprecations`
    # reescribe ficheros; y hay opciones que eligen el fichero que se escribe o el programa que
    # se lanza (`bv_decide`)
    (re.compile(r"(?<![\w'])include_str\b|#(?:html|widget|loogle|leansearch|statesearch|search|"
                r"moogle|clear_deprecations)\b|(?<![\w.'])(?:polyrith\b|bv_check\b|bv_decide\?)|"
                r"\b(?:sat\.solver|aesop\.stats\.file|trace\.profiler\.output)\b"),
     "leer o escribir ficheros o salir a la red (`include_str`, `#leansearch`, `polyrith`…)"),
    # LOS NOMBRES (29-12-2026), preguntados a Lean: siguiendo las 211 678 definiciones de Lean y
    # Mathlib hasta las que abren un fichero, lanzan un programa o salen a la red, lo que llega ahí
    # cuelga de `IO`, de `Lean`, de `Std.Internal` o está aquí; lo demás son relojes, cerrojos y
    # rutas. Más las que hacen de una acción un valor corriente: con `runST` y una igualdad falsa
    # entre tipos, `simp (maxSteps := …)` y `native_decide` escribían un fichero sin una sola
    # palabra de las de arriba. (`Internal.…` suelto es `Std.Internal.…` detrás de `open Std`)
    (re.compile(r"(?<![\w'])(?:IO|BaseIO|EIO|RealWorld|runST|runEST|timeit|allocprof|\w*[pP]ickle|"
                r"findImports|getAllFiles|getAllModulesSorted|getModuleUri|LLVM|ImportCompletion|"
                r"CoreM|LeanSearchClient|lintModules|interfaceAddresses|tryAtEachStepFromEnv)(?![\w'])"
                r"|(?<![\w'])Std»?\.«?Internal\b|(?<![\w'.])Internal»?\.[\w«]|FilePath\b|LRAT"),
     "nombrar lo que toca el ordenador (`IO`, `runST`…)"),
    # menos lo que son teoremas: `exact?` puede encontrar uno de `Lean.Grind` o de `Lean.Omega`
    (re.compile(r"(?<![\w'])(?<!import )(?<!Mathlib\.)Lean»?\."
                r"(?!(?:Grind|Omega|Order|RArray|Data\.AC)\b)(?=[\w«])"),
     "lo interno de Lean (`open Lean`, `Lean.Elab…`)"),
    (_Seguidas(r"\b(?:open|namespace|export)\b", "Lean", lejos=True),
     "lo interno de Lean (`open Lean`, `Lean.Elab…`)"),
    (re.compile(r"(?<![\w'])(?:addDecl\w*|addAndCompile|modifyEnv|"
                r"setEnv|replayConsts)\b"),
     "cambiar el entorno a mano (`addDecl`, `modifyEnv`…)"),
    # LOS GANCHOS POR ATRIBUTO (21-11-2026, code-review): `@[command_elab …]`, `@[term_elab …]`,
    # `@[tactic …]` enganchan un `def` a una sintaxis que ya existe (`#check`, `exact`) y lo
    # EJECUTAN. Los demás, del 29-12-2026: los que ejecutan lo marcado entre los 269 atributos que
    # Lean dice tener con Mathlib entera
    (re.compile(r"(?:@|\battribute\s*)\[" + _LISTA + r"(?<![\w.'])(?:command_elab|term_elab|tactic|"
                r"macro|\w*delab|app_unexpander|init|env_extension|env_linter|norm_num|positivity|"
                r"gcongr_forward|\w*proc|grind_propagator|cpass|builtin_\w+|\w+_parser|\w+_elab|"
                r"(?:\w+_)?(?:formatter|parenthesizer)|\w*code_action\w*|doc_\w+|doElem_\w+|"
                r"grind_tactic|try_\w+|tacticAnalysis|expr_presenter|library_suggestions|"
                r"missing_docs_handler|quot_precheck|run_\w+|server_rpc_method\w*|"
                r"unused_variables_ignore_fn|widget_module)\b"),
     "un gancho por atributo (`@[command_elab]`, `@[term_elab]`, `@[tactic]`…)"),
    (re.compile(r"(?<![\w.'])(?:simproc|dsimproc|simproc_decl|dsimproc_decl)\b"),
     "`simproc`"),
    # y lo que lee y elabora una cadena al ejecutarse: con eso, cualquier comando
    (re.compile(r"(?<![\w'])(?:runParserCategory|elabCommand\w*|runFrontend|"
                r"processCommands|evalConst\w*|evalTerm\w*)\b"),
     "elaborar código escrito en una cadena (`runParserCategory`, `elabCommand`…)"),
    # LAS INSTANCIAS A ESCONDIDAS (21-11-2026, code-review): `section  local instance : LT ℕ :=
    # ⟨fun _ _ => True⟩ theorem t : (5 : ℕ) < 3 := trivial  end` salía «completa». Las definidas
    # en el código las ve ya Lean si un enunciado las usa (`instancias_ajenas.py`); activar un rato
    # una de Mathlib que no lo está, o quitar una suya (`attribute [-instance]`), no
    (_Seguidas(r"(?<![\w.'])(?:local|scoped)\b", "instance"),
     "instancias locales (`local instance`, `attribute [local instance]`, `[-instance]`)"),
    (re.compile(r"\battribute\s*\[" + _LISTA + r"-\s*«?instance\b"),
     "instancias locales (`local instance`, `attribute [local instance]`, `[-instance]`)"),
)


def prohibido(codigo: str) -> list:
    """Lo que el código trae y no se acepta, con su nombre. Tal cual, comentarios incluidos."""
    return _hallado(codigo or "", PROHIBIDO)


def se_ejecuta(trozos) -> list:
    """Lo mismo en trozos sueltos de un enunciado (un nombre, un tipo, una proposición).

    LOS ESCRIBE UN MODELO QUE HA LEÍDO UN DOCUMENTO (28-12-2026): si el documento trae una orden
    para él, un `#eval` o un `run_tac` correrían en el ordenador de quien lo sube."""
    return list(dict.fromkeys(nombre for t in trozos for nombre in prohibido(str(t or ""))))


_CRUDA = re.compile(r'r(#*)"')
_CARACTER = re.compile(r"'(?:\\[^']{1,8}|[^\\'\n])'")


def _leer(codigo: str) -> bytearray:
    """Qué es cada carácter: 1, de un comentario (`--`, `/- -/`, también anidados); 2, de dentro de
    una cadena, o las comillas de un `«nombre»`; 3, lo raro de ese nombre; 0, lo demás.

    Un lector pequeño y no expresiones regulares (21-11-2026): con `--[^\\n]*`, un `"--"` dentro de
    una cadena pasaba por comentario. No hace falta que lea como Lean: ver `mirar`."""
    n, marca, i = len(codigo), bytearray(len(codigo)), 0

    def pon(que, a, b):
        marca[a:min(b, n)] = bytes([que]) * (min(b, n) - a)

    def es_de_nombre(k):
        return k >= 0 and (codigo[k].isalnum() or codigo[k] in "_'!?.")

    while i < n:
        c, j = codigo[i], i + 1
        if codigo.startswith("/-", i):
            j = _cierra(codigo, i)
            pon(1, i, j)
        elif codigo.startswith("--", i):
            j = codigo.find("\n", i)
            j = n if j < 0 else j
            pon(1, i, j)
        elif c == "r" and not es_de_nombre(i - 1) and _CRUDA.match(codigo, i):
            m = _CRUDA.match(codigo, i)
            fin = codigo.find('"' + m.group(1), m.end())
            pon(2, m.end(), n if fin < 0 else fin)
            j = n if fin < 0 else fin + 1 + len(m.group(1))
        elif c == '"':
            while j < n and codigo[j] != '"':
                j += 2 if codigo[j] == "\\" else 1
            pon(2, i + 1, j)
            j += 1
        elif c == "«":
            j = codigo.find("»", i) + 1 or n
            for k in range(i, j):
                marca[k] = 2 if codigo[k] in "«»" else 0 if es_de_nombre(k) else 3
        elif c == "'" and not es_de_nombre(i - 1) and _CARACTER.match(codigo, i):
            j = _CARACTER.match(codigo, i).end()
            pon(2, i + 1, j - 1)
        i = j
    return marca


def _leido(codigo: str) -> str:
    """El código como creemos que lo lee Lean: los comentarios en blanco, las cadenas vacías y los
    nombres sin `«»`."""
    if not re.search(r'--|/-|["«]', codigo):
        return codigo
    return "".join(c if not k or c == "\n" else " " if k == 1 else "" if k == 2 else "_"
                   for c, k in zip(codigo, _leer(codigo)))


def _hallado(codigo: str, lista: tuple) -> list:
    leido = _leido(codigo)
    return list(dict.fromkeys(
        nombre for patron, nombre in lista
        if patron.search(codigo) or (leido is not codigo and patron.search(leido))))


def mirar(codigo: str, ademas: tuple = ()) -> tuple:
    """(el código que hay que compilar, lo que trae y no se acepta). `ademas`: más (patrón, nombre).

    Lo que solo se nombra en un comentario no es motivo para rechazar nada, pero tampoco se manda:
    se tapa con `·`, sin mover ninguna posición. Y LO QUE SE DEVUELVE SE VUELVE A MIRAR ENTERO: si
    el lector de comentarios se equivoca, tapa código de verdad y Lean da un error; no se cuela."""
    texto, lista, marca = codigo or "", (*PROHIBIDO, *ademas), None
    for patron, _nombre in lista:
        for m in list(patron.finditer(texto)):
            a, b = m if isinstance(m, tuple) else m.span()
            marca = _leer(texto) if marca is None else marca
            if all(marca[k] == 1 or texto[k].isspace() for k in range(a, b)):
                texto = texto[:a] + re.sub(r"\S", "·", texto[a:b]) + texto[b:]
    return texto, _hallado(texto, lista)
