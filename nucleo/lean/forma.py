# -*- coding: utf-8 -*-
"""Qué forma tiene un código Lean, mirando el texto: si prueba algo, si refuta, si
es una tautología, y cuál es su enunciado.

Las tres primeras vivían dentro de `Nucleo._math_via_lean`; salieron de ahí el
27-12-2026, sin cambiar lo que hacen, al partir esa función.
"""
from __future__ import annotations

import re

_DECLARACION = re.compile(r"\b(theorem|lemma|example)\b")


def sin_comentarios(codigo: str) -> str:
    """Los comentarios, en blanco y con el mismo largo: las posiciones no se mueven."""
    def blanco(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    return re.sub(r"--[^\n]*", blanco, re.sub(r"/-[\s\S]*?-/", blanco, codigo or ""))


def prueba_algo(code: str) -> bool:
    """Un archivo sin proposiciones no puede estar «verificado».

    Lean procesa sin errores un archivo que solo tiene `import` y
    `#check`, y devuelve SUCCESS. El pipeline lo tomaba por bueno y
    estampaba la insignia. Medido en el banco de fidelidad, sobre
    «demuestra que la unión de dos abiertos es abierta»:

        import Mathlib
        #check @GrothendieckGroup
        #check @CategoryTheory.Limits.HasZeroMorphisms
        #check @Module.Projective
        #check @FredholmOperator

    Cero teoremas, cero relación con la pregunta, y respuesta con sello
    de verificada. `#check` consulta un tipo; no demuestra nada.

    Se exige una declaracion con CUERPO: `theorem`/`lemma`/`example`
    seguidos, mas adelante, de `:=`. Un `theorem ... := by sorry` sí
    cuenta aqui — que quede un `sorry` lo detecta el estado `parcial`,
    que es harina de otro costal.
    """
    # Fuera comentarios: un `-- theorem ...` o un docstring que hable
    # de teoremas no es un teorema. Y fuera la exigencia de inicio de
    # linea, que fallaba sobre codigo real por razones tontas
    # —indentacion, `namespace`, una declaracion partida—.
    limpio = re.sub(r"/-[\s\S]*?-/", " ", code)
    limpio = re.sub(r"--[^\n]*", " ", limpio)
    return bool(re.search(r"\b(theorem|lemma|example)\b[\s\S]*?:=", limpio))


def enunciado_vacuo(code: str) -> bool:
    """¿La conclusión del teorema es literalmente `True`?

    EL AGUJERO QUE TAPA. `_prueba_algo` exige una declaración con
    cuerpo, y `theorem t : True := trivial` la tiene. Lean lo compila
    con exit 0 y sin una sola línea de salida, así que el pipeline lo
    tomaba por SUCCESS y estampaba «prueba verificada formalmente»
    sobre un enunciado que no dice nada. Comprobado ejecutándolo.

    Con hipótesis es peor todavía: `theorem t (h : 2+2=5) : True` sale
    verificado y encima parece que habla del problema.

    LA REGLA ES ESTRECHA A PROPÓSITO: sólo cuando la conclusión es
    EXACTAMENTE `True`. `∃ (n : Nat), True` NO es vacuo —lo que afirma
    es la existencia de `n`, y el `True` es relleno del cuerpo—, y
    rechazarlo sería tumbar formalizaciones legítimas. Se prefiere
    dejar pasar un vacuo raro antes que rechazar una prueba buena.

    LO QUE NO CUBRE: `True ∧ True`, `P → True` y demás disfraces. Se
    dice para que nadie lea esto como una garantía de no-vacuidad.
    """
    limpio = re.sub(r"/-[\s\S]*?-/", " ", code)
    limpio = re.sub(r"--[^\n]*", " ", limpio)
    _ABRE, _CIERRA = "([{⟨", ")]}⟩"
    for m in re.finditer(r"\b(?:theorem|lemma|example)\b", limpio):
        # la cabecera va del nombre hasta el `:=` del cuerpo
        fin = limpio.find(":=", m.end())
        if fin == -1:
            continue
        cabecera = limpio[m.end():fin]
        # el ULTIMO `:` a profundidad cero separa hipótesis de tesis;
        # los `:` de `(n : Nat)` van a profundidad uno y no cuentan
        prof, corte = 0, -1
        for i, c in enumerate(cabecera):
            if c in _ABRE:
                prof += 1
            elif c in _CIERRA:
                prof -= 1
            elif c == ":" and prof == 0:
                corte = i
        if corte == -1:
            continue
        tesis = cabecera[corte + 1:].strip().strip("()").strip()
        if tesis == "True":
            return True
    return False


def pide_mathlib_entero(code: str) -> bool:
    """¿Se compiló con `import Mathlib` entero? Una prueba guardada así hay que
    comprobarla otra vez con la misma cabecera, no con la recortada."""
    return bool(re.search(r"^\s*import\s+Mathlib\s*$", code or "", re.M))


def es_refutacion(code: str) -> bool:
    """El formalizador marca los enunciados falsos con un comentario.

    Es un canal explicito para algo que el modelo ya hacia por su
    cuenta —escribir en un comentario que el enunciado propuesto era
    falso— y que el pipeline no leia: veia SUCCESS y estampaba la
    insignia de verificado sobre una respuesta a otra pregunta.

    SE ACEPTAN LAS DOS GRAFIAS. El prompt pide ahora `REFUTATION` en
    ingles —lo que va al elaborador va en ingles— pero el marcador
    castellano tiene que seguir valiendo: hay codigo grabado con el, y
    un detector que dejara de reconocerlo devolveria en silencio el
    fallo que este canal existe para evitar.
    """
    return bool(re.search(r"REFUTATION\s*:|REFUTACI[OÓ]N\s*:", code, re.I))


def es_trivial(code: str) -> bool:
    """
    Detecta la tautologia real: la conclusion se prueba DEVOLVIENDO una
    hipotesis.

    LA VERSION ANTERIOR SE DISPARABA CASI SIEMPRE. Uno de sus patrones
    casaba con la forma `:= by` al final de linea —
    el idioma normal de Lean para una prueba tactica multilinea. Medido:
    `theorem add_127_458 : 127 + 458 = 585 := by norm_num` salia
    marcado como trivial, y no tiene ni una sola hipotesis.

    Ahora se exige lo que la palabra significa: que exista una hipotesis
    con nombre y que el CUERPO de la prueba sea exactamente ese nombre
    (o `h.symm`, o `by exact h`). Una prueba por tacticas nunca lo es.
    """
    # nombres de hipotesis: los binders `(h : ...)` y `{h : ...}`
    hipotesis = set(re.findall(r"[({]\s*(\w+)\s*:", code))
    if not hipotesis:
        return False          # sin hipotesis no puede haber tautologia

    # el termino de prueba: lo que va tras el ULTIMO `:=`
    trozo = code.rsplit(":=", 1)
    if len(trozo) != 2:
        return False
    prueba = trozo[1].strip()

    # una prueba por tacticas no es una tautologia por devolver h
    if prueba.startswith("by"):
        m = re.fullmatch(r"exact\s+(\w+)(?:\.symm)?", prueba[2:].strip())
        return bool(m and m.group(1) in hipotesis)

    m = re.fullmatch(r"(\w+)(?:\.symm)?", prueba)
    return bool(m and m.group(1) in hipotesis)


def partes(codigo: str):
    """(lo de antes, el enunciado, la prueba) del ÚLTIMO teorema, o None.

    El corte es el `:=` que está fuera de todo paréntesis: un argumento con valor
    por defecto —`(n : ℕ := 3)`— también lleva `:=` y no acaba el enunciado."""
    limpio = sin_comentarios(codigo)
    decl = list(_DECLARACION.finditer(limpio))
    if not decl:
        return None
    ini, hondo = decl[-1].start(), 0
    for i in range(ini, len(limpio) - 1):
        c = limpio[i]
        if c in "([{⟨":
            hondo += 1
        elif c in ")]}⟩":
            hondo -= 1
        elif hondo <= 0 and limpio.startswith(":=", i):
            return codigo[:ini], codigo[ini:i].rstrip(), codigo[i + 2:]
    return None


def enunciado(codigo: str) -> str:
    """El último teorema del código sin su prueba, para enseñarlo; "" si no hay."""
    p = partes(codigo)
    return p[1].strip() if p else ""


def clave_del_enunciado(codigo: str) -> str:
    """El enunciado sin nombre, sin comentarios y con los espacios igualados: dos
    códigos con la misma clave enuncian lo mismo con las mismas palabras. "" si hay
    más de un teorema: entonces la prueba de uno puede apoyarse en el otro."""
    if len(_DECLARACION.findall(sin_comentarios(codigo))) != 1:
        return ""
    e = enunciado(sin_comentarios(codigo))
    e = re.sub(r"^\s*(?:theorem|lemma)\s+\S+", "theorem _", e)
    e = re.sub(r"^\s*example\b", "theorem _", e)
    return " ".join(e.split())


def con_la_prueba_de(codigo: str, otro: str) -> str:
    """El `codigo`, con la prueba de `otro` en el sitio de la suya y los imports que
    esa prueba traía. "" si no se puede. No afirma que valga: lo dice Lean."""
    a, b = partes(codigo), partes(otro)
    if not a or not b or not b[2].strip():
        return ""
    ya = {l.strip() for l in codigo.split("\n")}
    faltan = [l.strip() for l in otro.split("\n")
              if l.strip().startswith("import ") and l.strip() not in ya]
    return "\n".join(faltan + [""] if faltan else []) + a[0] + a[1] + " :=" + b[2]
