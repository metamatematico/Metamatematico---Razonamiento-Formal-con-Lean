# -*- coding: utf-8 -*-
"""¿Existe este nombre en Mathlib? Y: ¿es verdad lo que la respuesta afirma?

DE DONDE SALE ESTE MODULO
-------------------------
El sistema respondio a «todo espacio vectorial tiene una base» con esta nota:

    «El error es claro: la constante `Module.Basis.exists_basis` no existe en
     Mathlib con ese nombre — es una invencion o un nombre desactualizado.»

Y es FALSO. `#check` sobre el Mathlib instalado devuelve:

    Module.Basis.exists_basis : ∀ (K V) [DivisionRing K] [AddCommGroup V]
      [Module K V], ∃ s, Nonempty (Module.Basis (↑s) K V)

El error de Lean tampoco decia eso. Decia:

    Application type mismatch: the argument `s` has type `Set V` … expected
    `Type u_3`  in the application  Exists.intro s

O sea: el lema existe, y lo que no encaja es el ENUNCIADO que se intento
probar con el. El traductor invento un diagnostico y lo presento como «el
error es claro».

POR QUE ESO ES GRAVE AQUI Y NO EN OTRO SISTEMA
----------------------------------------------
La tesis de este proyecto es que la verdad matematica la produce Lean y el
modelo es solo la boca. Una nota que contradice al verificador —y de paso
contradice a los 183 351 nombres que el propio repositorio tiene en
`data/lemas_mathlib.jsonl`— rompe esa tesis en el unico sitio donde el usuario
la puede comprobar.

Y manda a quien lea la nota a buscar el nombre correcto de un lema que ya
tenia el nombre correcto.

LO QUE HACE ESTE MODULO
-----------------------
    existe(nombre)            ¿esta en Mathlib? Sobre los 183 351, no sobre
                              los 34 084 sustantivos —`sustantivos.existe`
                              solo conoce tipos y clases, y para un LEMA
                              tambien diria que no—.
    parecidos(nombre)         los nombres reales mas cercanos, para cuando de
                              verdad falta
    revisar_afirmaciones(t)   busca en un texto las frases que niegan la
                              existencia de un nombre y comprueba cada una

LO QUE NO HACE. No corrige matematicas ni juzga si el lema es el adecuado:
solo comprueba si el NOMBRE existe. Una nota puede seguir estando equivocada
sobre todo lo demas.
"""
from __future__ import annotations

import difflib
import io
import json
import pathlib
import re
from typing import Iterable, Optional

RAIZ = pathlib.Path(__file__).resolve().parent.parent.parent
BANCO = RAIZ / "data" / "lemas_mathlib.jsonl"

_NOMBRES: Optional[frozenset] = None
_CORTOS: Optional[dict] = None
#: nombre cualificado -> modulo de Mathlib que lo define. El indice ya traia
#: el campo `modulo` y no lo miraba nadie; es lo que hace falta para saber que
#: `import` anadir cuando se cualifica un nombre.
_MODULO: Optional[dict] = None


#: Los sustantivos —tipos, clases, estructuras— viven en OTRO fichero.
#:
#: LOS DOS INDICES SON COMPLEMENTARIOS Y NINGUNO BASTA SOLO. Medido:
#:
#:     Module.Basis                lemas=NO   sustantivos=SI   (es una estructura)
#:     Module.Basis.exists_basis   lemas=SI   sustantivos=NO   (es un teorema)
#:
#: La primera version de este modulo leia solo los lemas, asi que habria dicho
#: que `Module.Basis` no existe — exactamente el error que existe para cazar.
_SUSTANTIVOS = RAIZ / "data" / "sustantivos_mathlib.jsonl"


def _cargar() -> None:
    """Carga los nombres una vez. ~1 s y ~7 MB sobre los dos ficheros."""
    global _NOMBRES, _CORTOS, _MODULO
    if _NOMBRES is not None:
        return
    nombres, cortos, modulos = set(), {}, {}

    def _mete(n: str, modulo: str = "") -> None:
        if n:
            nombres.add(n)
            cortos.setdefault(n.rsplit(".", 1)[-1], []).append(n)
            if modulo:
                modulos.setdefault(n, modulo)

    for ruta in (BANCO, _SUSTANTIVOS):
        try:
            with io.open(ruta, encoding="utf-8") as fh:
                for linea in fh:
                    try:
                        d = json.loads(linea)
                    except Exception:                          # noqa: BLE001
                        continue
                    # SOLO EL NOMBRE CUALIFICADO. `sustantivos.existe` acepta
                    # tambien el corto —legitimo para su uso, que es la puerta
                    # previa a Lean bajo un `open`— pero aqui se DESMIENTE a
                    # alguien, y para eso el corto es demasiado laxo: `Basis` a
                    # pelo da «unknown identifier», asi que quien diga que no
                    # existe tiene razon y corregirle seria mentir.
                    _mete(d.get("nombre") or d.get("name") or "",
                          d.get("modulo") or d.get("module") or "")
        except FileNotFoundError:
            continue
    _NOMBRES, _CORTOS, _MODULO = frozenset(nombres), cortos, modulos


def modulo_de(nombre: str) -> str:
    """El modulo de Mathlib que define este nombre. Cadena vacia si no consta.

    Hace falta porque `_normalize_code` BORRA `import Mathlib` —la estrecha
    compila en ~11 s frente a ~24 s, data/coste_de_mathlib.json— y lo
    sustituye por una cabecera estrecha. Bajo
    esa cabecera, un lema perfectamente real da «Unknown constant» si su modulo
    no esta. Cualificar el nombre sin traer su modulo no arregla nada.
    """
    _cargar()
    if not _MODULO:
        return ""
    n = nombre.strip().strip("`").lstrip("@")
    return _MODULO.get(n) or _MODULO.get(nombre_completo(n) or "") or ""


def modulos_del_namespace(ns: str, tope: int = 3) -> list:
    """Los modulos que definen algo dentro del namespace `ns`.

    POR QUE HACE FALTA, Y ES LA MISMA FAMILIA DE FALLO UNA CAPA MAS ABAJO.
    Lean distingue dos errores que el sistema trataba igual de mal:

        Unknown constant  intervalIntegral.integral_eq_sub_of_hasDerivAt
        unknown namespace intervalIntegral

    El primero ya se resuelve: se busca la DECLARACION y se importa su modulo.
    El segundo no se podia, porque `intervalIntegral` NO ES UNA DECLARACION
    —es un namespace— y quien busca modulos busca declaraciones por su nombre
    base. No encontraba nada, `repair_imports` no reparaba, y el diagnostico se
    caia al generico «revisa la sintaxis Lean 4 y los imports de Mathlib», que
    no es accionable.

    Un namespace existe si algo se declara dentro de el. Se devuelven los
    modulos mas frecuentes y no todos: un namespace grande vive repartido en
    decenas de ficheros, y traerlos todos costaria mas compilacion de la que
    ahorra.
    """
    _cargar()
    if not _MODULO:
        return []
    pref = (ns or "").strip().strip("`") + "."
    if len(pref) < 3:
        return []
    cuenta: dict = {}
    for nombre, modulo in _MODULO.items():
        if nombre.startswith(pref) and modulo:
            cuenta[modulo] = cuenta.get(modulo, 0) + 1
    return [m for m, _n in sorted(cuenta.items(), key=lambda kv: -kv[1])[:tope]]


def existe_namespace(ns: str) -> bool:
    """Se declara algo dentro de este namespace?"""
    _cargar()
    if not _NOMBRES:
        return False
    pref = (ns or "").strip().strip("`") + "."
    return len(pref) >= 3 and any(n.startswith(pref) for n in _NOMBRES)


def disponible() -> bool:
    _cargar()
    return bool(_NOMBRES)


def cuantos() -> int:
    _cargar()
    return len(_NOMBRES or ())


def existe(nombre: str) -> bool:
    """¿Este identificador es un nombre real de Mathlib?

    Se comprueba tal cual y tambien sin el prefijo de espacio de nombres, para
    que `Basis.exists_basis` no se declare inexistente cuando lo que hay es
    `Module.Basis.exists_basis` y un `open Module` delante.
    """
    _cargar()
    if not nombre or not _NOMBRES:
        return False
    n = nombre.strip().strip("`").lstrip("@")
    if n in _NOMBRES:
        return True
    # sufijo: `Basis.exists_basis` contra `Module.Basis.exists_basis`
    return any(x.endswith("." + n) for x in _CORTOS.get(n.rsplit(".", 1)[-1], ()))


def nombre_completo(nombre: str) -> str:
    """El nombre completo si lo que se dio era un sufijo. Cadena vacia si no."""
    _cargar()
    if not _NOMBRES:
        return ""
    n = nombre.strip().strip("`").lstrip("@")
    if n in _NOMBRES:
        return n
    for x in _CORTOS.get(n.rsplit(".", 1)[-1], ()):
        if x.endswith("." + n):
            return x
    return ""


def con_nombre_corto(corto: str) -> list:
    """Todos los nombres CUALIFICADOS cuyo ultimo componente es `corto`.

    Es lo que hace falta para un campo de notacion de punto: `A.IsSymm`
    solo puede resolverse como `<Espacio>.IsSymm`, asi que interesan todos
    los que hay —cinco para `IsSymm`, ocho para `det`—, no los primeros que
    devuelva una busqueda por parecido.
    """
    _cargar()
    if not corto or not _CORTOS:
        return []
    return sorted(x for x in _CORTOS.get(corto, ()) if "." in x)


#: Una flecha pegada a algo (`→ₗ[R]`, `→+*`, `→L[𝕜]`) es un morfismo
#: empaquetado, no un tipo de funciones: ahi no hay sinonimo que buscar.
_FLECHA_EMPAQUETADA = re.compile(r"→\S")


def _partes_de_la_flecha(tipo: str) -> list:
    """`X → Y → Z` en [X, Y, Z], sin partir lo que va entre parentesis."""
    partes, nivel, actual = [], 0, ""
    for ch in tipo.replace("->", "→"):
        if ch in "([{⟨":
            nivel += 1
        elif ch in ")]}⟩":
            nivel -= 1
        if ch == "→" and nivel == 0:
            partes.append(actual.strip())
            actual = ""
        else:
            actual += ch
    partes.append(actual.strip())
    return [p for p in partes if p]


def _entre_parentesis(s: str) -> str:
    return "(%s)" % s if " " in s else s


def ordenar_por_tipo(candidatos: list, tipo: str) -> tuple:
    """Los candidatos para un campo, con el que encaja con el TIPO delante.

    Devuelve `(candidatos, motivo, tipo_sugerido)`; `motivo` va vacio cuando
    el tipo no decide nada, y entonces el orden es solo alfabetico.

    Lo que decide es que en Mathlib algunos tipos SON, por definicion, tipos
    de funciones: `Matrix m n α` es `m → n → α` y `Set α` es `α → Prop`. Un
    termino escrito como funcion tiene sus campos en el espacio del sinonimo,
    y la notacion de punto, que busca en `Function`, no los encuentra.
    Hasta el 15-10-2026 se daba el primero del fichero del indice: para un
    termino `Fin n → Fin n → ℝ` salia `SetRel.IsSymm` y no `Matrix.IsSymm`.
    """
    candidatos = sorted(candidatos)
    if not tipo or _FLECHA_EMPAQUETADA.search(tipo):
        return candidatos, "", ""
    partes = _partes_de_la_flecha(tipo)
    espacio = motivo = sugerido = ""
    destino = partes[-1] if partes else ""
    if len(partes) == 3 and not destino.startswith(("Prop", "Type", "Sort")):
        espacio = "Matrix"
        sugerido = "Matrix %s %s %s" % tuple(_entre_parentesis(p) for p in partes)
        motivo = ("una función de dos argumentos con valores en `%s` es, en "
                  "Mathlib, una matriz: `Matrix m n α` es por definición "
                  "`m → n → α`" % destino)
    elif len(partes) == 2 and destino == "Prop":
        espacio = "Set"
        sugerido = "Set %s" % _entre_parentesis(partes[0])
        motivo = ("un predicado con valores en `Prop` es, en Mathlib, un "
                  "conjunto: `Set α` es por definición `α → Prop`")
    delante = [c for c in candidatos if c.rsplit(".", 1)[0] == espacio]
    if not delante:
        return candidatos, "", ""
    return delante + [c for c in candidatos if c not in delante], motivo, sugerido


def parecidos(nombre: str, k: int = 5) -> list:
    """Los nombres reales mas cercanos. Para cuando el nombre SI falta.

    PRIMERO LOS DE SU BARRIO. Para `Int.ModEq.comm` salian
    `QuaternionAlgebra.comm` y `Associated.comm` —el mismo nombre corto en
    cualquier rincon de Mathlib— cuando existen `Int.modEq_comm` y
    `Int.ModEq.symm` (consulta de Lagrange, 18-10-2026). Van delante, en este
    orden: la forma aplanada que usa Mathlib (`A.B.c` -> `A.b_c`) y los
    hermanos del mismo namespace con nombre corto parecido. Despues, lo de
    antes.
    """
    _cargar()
    if not _NOMBRES:
        return []
    n = nombre.strip().strip("`").lstrip("@")
    partes = n.split(".")
    corto = partes[-1]
    directos: list = []
    if len(partes) >= 3:
        medio = partes[-2]
        plano = ".".join(partes[:-2] + [medio[:1].lower() + medio[1:] + "_" + corto])
        if plano in _NOMBRES:
            directos.append(plano)
    if len(partes) >= 2:
        pref = ".".join(partes[:-1]) + "."
        hermanos = {x[len(pref):]: x for x in _NOMBRES
                    if x.startswith(pref) and "." not in x[len(pref):]}
        for c in difflib.get_close_matches(corto, list(hermanos), n=k, cutoff=0.5):
            if hermanos[c] not in directos:
                directos.append(hermanos[c])
    if len(directos) >= k:
        return directos[:k]
    # luego los que comparten el nombre corto en cualquier namespace
    for x in _CORTOS.get(corto, ()):
        if x not in directos and x != n:
            directos.append(x)
    directos = directos[:k]
    if len(directos) >= k:
        return directos
    resto = difflib.get_close_matches(n, list(_CORTOS.keys()), n=k, cutoff=0.72)
    for c in resto:
        for x in _CORTOS.get(c, ()):
            if x not in directos:
                directos.append(x)
            if len(directos) >= k:
                return directos
    return directos


# ═══════════════════════════════════════════════════════════════════════════
# COMPROBAR LO QUE UNA RESPUESTA AFIRMA
# ═══════════════════════════════════════════════════════════════════════════
#: Las maneras en que una explicacion niega que un nombre exista. Se buscan
#: por FRASE: dentro de la frase que lleva una de estas marcas se miran los
#: identificadores, y solo esos. Buscar en todo el texto marcaria nombres
#: citados en frases que no niegan nada.
_NIEGA = (
    "no existe", "no existen", "no esta en mathlib", "no está en mathlib",
    "no aparece en mathlib", "es una invencion", "es una invención",
    "inventado", "inventada", "nombre desactualizado", "no es un lema real",
    "does not exist", "doesn't exist", "unknown constant", "no such",
)

#: Un identificador de Lean: `Module.Basis.exists_basis`, `Nat.succ_le_iff`.
#: Se exige al menos un punto o una mayuscula inicial para no coger palabras
#: sueltas del castellano.
_IDENT = re.compile(
    r"`([A-Za-z_][A-Za-z0-9_'!?]*(?:\.[A-Za-z_][A-Za-z0-9_'!?]*)+)`"
    r"|\b([A-Z][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_'!?]*)+)\b")

#: Cuanto texto se mira alrededor de un identificador para decidir si la
#: frase lo esta negando.
#:
#: NO SE PARTE POR FRASES, y el motivo es que partir por `.` es exactamente el
#: error que este modulo persigue: `Module.Basis.exists_basis` LLEVA PUNTOS, y
#: cortar ahi deja «exists_basis no existe en Mathlib» sin identificador que
#: comprobar. La primera version de esta funcion hacia eso y detectaba cero
#: afirmaciones falsas sobre el texto que la motivo.
#: Se deja corta a proposito: el patron que se persigue es «`X` no existe» o
#: «no existe `X`», que caben de sobra en 80 caracteres. Con 180 se marcaba
#: como falsa una frase donde el nombre aparecia como PROPUESTA —«algo como
#: `Basis.exists_basis` en el namespace adecuado»— y la negacion estaba en la
#: frase anterior, hablando de otro nombre.
VENTANA = 80


def _sin_acentos_min(s: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def revisar_afirmaciones(texto: str) -> list:
    """Las afirmaciones FALSAS de no-existencia que hay en un texto.

    Devuelve una lista de `{"nombre", "completo", "frase"}`: identificadores
    que el texto declara inexistentes y que SI estan en Mathlib.

    Solo se informa de lo demostrablemente falso. Si el texto dice que
    `Basis.exists_basis` no existe y de verdad no existe, aqui no sale: eso es
    correcto y corregirlo seria peor.
    """
    _cargar()
    if not texto or not _NOMBRES:
        return []
    marcas = [_sin_acentos_min(x) for x in _NIEGA]
    fuera, vistos = [], set()
    for mi in _IDENT.finditer(texto):
        nombre = mi.group(1) or mi.group(2)
        if not nombre or nombre in vistos:
            continue
        vistos.add(nombre)
        a = max(0, mi.start() - VENTANA)
        b = min(len(texto), mi.end() + VENTANA)
        ventana = _sin_acentos_min(texto[a:b])
        if not any(m in ventana for m in marcas):
            continue
        # SOLO LA COINCIDENCIA EXACTA REFUTA.
        #
        # `existe` acepta tambien el sufijo, porque con `open Module` delante
        # `Basis.exists_basis` resuelve. Pero para DESMENTIR a alguien que
        # dice que un nombre no existe, el sufijo no basta: `#check
        # Basis.exists_basis` a pelo devuelve «Unknown identifier», asi que
        # ahi quien lo negaba tenia razon. Corregir eso seria cambiar un error
        # por otro.
        if nombre.strip().strip("`").lstrip("@") in _NOMBRES:
            fuera.append({"nombre": nombre,
                          "completo": nombre_completo(nombre),
                          "frase": texto[a:b].strip()})
    return fuera


def aviso_de_correccion(fallos: Iterable) -> str:
    """El aviso que se antepone a la respuesta cuando la nota se equivoca."""
    fallos = list(fallos)
    if not fallos:
        return ""
    if len(fallos) == 1:
        f = fallos[0]
        completo = f["completo"] or f["nombre"]
        return (
            "⚠ **Corrección automática.** La explicación de abajo dice que "
            "`%s` no existe en Mathlib, y sí existe (`%s`). El fallo de Lean "
            "no es de nombre: mira el error literal del verificador, que es lo "
            "único con respaldo formal." % (f["nombre"], completo))
    nombres = ", ".join("`%s`" % f["nombre"] for f in fallos)
    return (
        "⚠ **Corrección automática.** La explicación de abajo dice que estos "
        "nombres no existen en Mathlib, y sí existen: %s. El fallo de Lean no "
        "es de nombre: mira el error literal del verificador." % nombres)


# ═══════════════════════════════════════════════════════════════════════════
# REPARAR EL CODIGO ANTES DE COMPILARLO
# ═══════════════════════════════════════════════════════════════════════════
#
# POR QUE ESTO EXISTE. El modelo escribia `Basis.exists_basis`, que no resuelve
# —en Mathlib actual es `Module.Basis.exists_basis`— y el sistema lo descubria
# GASTANDO un compilado de Lean y, despues, una ronda de revision con el
# modelo. Tres veces seguidas sobre la misma consulta.
#
# El repositorio sabia la respuesta todo el rato: son 217 419 nombres en un
# `set`. Comprobarlo cuesta microsegundos y ahorra el compilado entero.
#
# LA PRECISION MANDA SOBRE LA COBERTURA. Reescribir mal un identificador
# ROMPE codigo que funcionaba, que es peor que no tocar nada. De ahi las tres
# reglas de abajo, todas conservadoras.

#: Palabras de Lean que parecen identificadores y no lo son. Sin esto, `by` o
#: `Type` entrarian como nombres desconocidos.
_PALABRAS_LEAN = frozenset("""
theorem lemma example def abbrev structure class instance inductive where
by at with from this fun let have show intro intros exact apply refine
rfl simp ring norm_num linarith nlinarith omega decide trivial sorry
constructor cases rcases obtain use exists forall induction rw rewrite
calc match do return if then else universe variable open import namespace
end section deriving attribute noncomputable private protected partial
Type Sort Prop True False Nat Int Real Set Finset List Option Bool
""".split())

#: Un identificador de Lean tal como aparece en el codigo.
_IDENT_CODIGO = re.compile(r"(?<![\w.])([A-Za-z_][A-Za-z0-9_']*(?:\.[A-Za-z_][A-Za-z0-9_'!?]*)*)")

#: Las lineas de `import`/`open` llevan RUTAS DE MODULO, no nombres de lemas:
#: `Mathlib.LinearAlgebra.Basis.VectorSpace` no esta en el indice y no es un
#: error. Sin excluirlas, cada import salia como identificador desconocido.
_LINEA_MODULO = re.compile(r"^[ \t]*(?:import|open|namespace|end)\b[^\n]*",
                           re.M)

#: Comentarios y cadenas: no se toca nada dentro.
_FUERA = re.compile(r'--[^\n]*|/-[\s\S]*?-/|"(?:[^"\\]|\\.)*"')


def _zonas_intocables(codigo: str) -> list:
    return ([(m.start(), m.end()) for m in _FUERA.finditer(codigo)]
            + [(m.start(), m.end()) for m in _LINEA_MODULO.finditer(codigo)])


def _dentro(pos: int, zonas: list) -> bool:
    return any(a <= pos < b for a, b in zonas)


def revisar_codigo(codigo: str) -> list:
    """Los identificadores del codigo que NO existen en Mathlib.

    Devuelve `[{"nombre", "sugerencia", "candidatos"}]`. `sugerencia` solo
    viene rellena cuando hay UNA sola opcion: con dos o mas, adivinar seria
    peor que avisar.

    SOLO MIRA LOS PUNTEADOS. Un identificador sin punto puede ser una variable
    local, un binder o una tactica, y no hay forma barata de distinguirlo del
    nombre de un lema. Los punteados casi nunca son locales, y son justo donde
    el modelo se inventa nombres: `Basis.exists_basis`, `Nat.succ_le_iff`.
    """
    _cargar()
    if not codigo or not _NOMBRES:
        return []
    zonas = _zonas_intocables(codigo)
    fuera, vistos = [], set()
    for m in _IDENT_CODIGO.finditer(codigo):
        nombre = m.group(1)
        if "." not in nombre or nombre in vistos or _dentro(m.start(), zonas):
            continue
        if nombre.split(".")[0] in _PALABRAS_LEAN:
            continue
        vistos.add(nombre)
        if nombre in _NOMBRES:
            continue
        cand = [x for x in _CORTOS.get(nombre.rsplit(".", 1)[-1], ())
                if x.endswith("." + nombre)]
        fuera.append({"nombre": nombre,
                      "sugerencia": cand[0] if len(cand) == 1 else "",
                      "candidatos": cand[:5]})
    return fuera


def reparar_codigo(codigo: str) -> tuple:
    """Cualifica los nombres que solo admiten una lectura. `(codigo, cambios)`.

    DOS REGLAS, Y LAS DOS CONSERVADORAS:

      1. Un punteado desconocido con UN SOLO nombre de Mathlib que acabe en
         el -> se cualifica. `Basis.exists_basis` no admite mas lectura que
         `Module.Basis.exists_basis`.

      2. Con los espacios de nombres que la regla 1 acaba de descubrir, se
         resuelven los identificadores SIN puntear que sigan sin existir.
         `Basis` a solas tiene cuatro candidatos y seria una apuesta; pero si
         el fichero ya menciona `Module.Basis.exists_basis`, el namespace
         `Module` esta puesto y `Module.Basis` deja de ser una apuesta.

    Lo ambiguo NO se toca: se devuelve en `cambios` para que lo vea quien
    tenga que verlo. Reescribir mal rompe codigo que funcionaba.
    """
    _cargar()
    if not codigo or not _NOMBRES:
        return codigo, []

    cambios = []
    nuevo = codigo

    # ── regla 1 · los punteados de lectura unica ────────────────────────
    for fallo in revisar_codigo(codigo):
        if not fallo["sugerencia"]:
            continue
        viejo, bueno = fallo["nombre"], fallo["sugerencia"]
        patron = re.compile(r"(?<![\w.])" + re.escape(viejo) + r"(?![\w'])")
        zonas = _zonas_intocables(nuevo)
        trozos, fin = [], 0
        for m in patron.finditer(nuevo):
            if _dentro(m.start(), zonas):
                continue
            trozos.append(nuevo[fin:m.start()] + bueno)
            fin = m.end()
        if trozos:
            nuevo = "".join(trozos) + nuevo[fin:]
            cambios.append((viejo, bueno))

    # ── regla 2 · los sueltos, con los namespaces ya establecidos ───────
    espacios = {b.rsplit(".", 1)[0].split(".")[0] for _a, b in cambios}
    if espacios:
        zonas = _zonas_intocables(nuevo)
        sueltos = set()
        for m in _IDENT_CODIGO.finditer(nuevo):
            n = m.group(1)
            if ("." in n or n in _PALABRAS_LEAN or not n[:1].isupper()
                    or _dentro(m.start(), zonas)):
                continue
            sueltos.add(n)
        for n in sorted(sueltos):
            if n in _NOMBRES:
                continue
            cand = [f"{e}.{n}" for e in espacios if f"{e}.{n}" in _NOMBRES]
            if len(cand) != 1:
                continue
            patron = re.compile(r"(?<![\w.])" + re.escape(n) + r"(?![\w'.])")
            zonas2 = _zonas_intocables(nuevo)
            trozos, fin = [], 0
            for m in patron.finditer(nuevo):
                if _dentro(m.start(), zonas2):
                    continue
                trozos.append(nuevo[fin:m.start()] + cand[0])
                fin = m.end()
            if trozos:
                nuevo = "".join(trozos) + nuevo[fin:]
                cambios.append((n, cand[0]))

    # ── regla 3 · traer el MODULO de lo que se ha cualificado ───────────
    #
    # Cualificar el nombre y no traer su modulo no arregla nada:
    # `_normalize_code` BORRA `import Mathlib` —la estrecha compila en ~11 s
    # frente a ~24 s, data/coste_de_mathlib.json— y deja una cabecera
    # estrecha. Bajo esa cabecera, un lema
    # perfectamente real da «Unknown constant».
    #
    # Ese es exactamente el fallo que se repitio cuatro veces:
    # `Module.Basis.exists_basis` existe, `#check` lo confirma con
    # `import Mathlib`, y el pipeline decia que no — porque compilaba SIN el.
    faltan = []
    for _viejo, bueno in cambios:
        mod = modulo_de(bueno)
        if mod and ("import " + mod) not in nuevo and mod not in faltan:
            faltan.append(mod)

    # ── regla 4 · traer tambien el modulo de lo que YA ESTABA BIEN ──────
    #
    # LA REGLA 3 SOLO MIRABA `cambios`, o sea los nombres que hubo que
    # REPARAR. Un nombre que el modelo escribio CORRECTAMENTE no entra ahi, y
    # por tanto su modulo no se importaba nunca. Ese medio arreglo dejaba
    # pasar justo el fallo que la regla 3 dice perseguir:
    #
    #     import Mathlib.Tactic.Ring        (y otros seis)
    #     obtain ... := Module.Basis.exists_basis K V
    #
    # El nombre es correcto, el indice sabe que vive en
    # `Mathlib.LinearAlgebra.Basis.VectorSpace`, y esa cabecera alcanzaba 773
    # de los 7 747 modulos de Mathlib — ninguno de ellos ese. Lean fallaba
    # sobre un lema real.
    #
    # DOS CAUTELAS, y las dos importan:
    #
    #   a) Solo se completa un FICHERO, nunca un fragmento. Si no hay ni una
    #      linea de `import`, esto no es un archivo que vaya a compilarse sino
    #      un ejemplo suelto, y anadirle una cabecera seria inventarle un
    #      fichero. Las 241 pruebas de referencia de `lean_examples.json` son
    #      exactamente eso, y el guardian exige que no se toquen.
    #
    #   b) No se anade lo que la cabecera YA alcanza por transitividad. Cada
    #      import cuesta elaboracion y la mayoria sobran: `Mathlib.Tactic`
    #      arrastra 2 972 modulos el solo. Quien lo sabe es `alcance`, que lee
    #      el DAG oficial de imports. Sin ese DAG no se anade nada: adivinar
    #      es peor que no hacer nada.
    #
    # Y NO ACTUA SI EL MODELO ESCRIBIO `import Mathlib`: contra esa cabecera
    # no falta nada, y `_normalize_code` la cambia despues por la estrecha. Se
    # midio completarla antes de compilar con el modulo donde se DECLARA cada
    # nombre, contra la cabecera que ve Lean, y pierde: ese modulo no trae las
    # instancias (`Countable ℚ`), el error pasa a «failed to synthesize», que
    # no nombra nada, y la reparacion de imports, que acertaba importando de
    # mas, ya no actua — 28 de 66 grabaciones elaboran frente a 32
    # (scripts/cabecera_de_los_nombres.py, 22-10-2026). Lo que si sirve es que
    # Lean NOMBRE lo que falta: `set_option relaxedAutoImplicit false`.
    cabecera = [l.split(None, 1)[1].strip()
                for l in nuevo.splitlines()
                if l.strip().startswith("import ") and len(l.split()) > 1]
    if cabecera:
        try:
            from nucleo.lean import alcance as _alc
            quiere = []
            zonas_ok = _zonas_intocables(nuevo)
            for m in _IDENT_CODIGO.finditer(nuevo):
                ident = m.group(1)
                if ("." not in ident or _dentro(m.start(), zonas_ok)
                        or ident.split(".")[0] in _PALABRAS_LEAN):
                    continue
                if ident in _NOMBRES:
                    mod = modulo_de(ident)
                    if mod and mod not in quiere:
                        quiere.append(mod)
            for m in _alc.faltan_para(cabecera + faltan, quiere):
                if m not in faltan:
                    faltan.append(m)
        except Exception:                                      # noqa: BLE001
            pass

    if faltan:
        lineas = nuevo.splitlines()
        # detras del ultimo import que ya haya, o al principio si no hay ninguno
        corte = 0
        for i, l in enumerate(lineas):
            if l.strip().startswith("import "):
                corte = i + 1
        nuevo = chr(10).join(lineas[:corte]
                             + ["import " + m for m in faltan]
                             + lineas[corte:])
        for m in faltan:
            cambios.append(("(import)", m))

    return nuevo, cambios


def enunciados_de(nombres) -> dict:
    """nombre cualificado -> su enunciado o firma REAL en Mathlib.

    POR QUE HACE FALTA, Y QUE FALLO CIERRA
    --------------------------------------
    Consulta del chat: «demuestra que todo espacio vectorial tiene una base».
    El modelo escribio

        ∃ (i : Type _), Nonempty (Module.Basis i K V) := by
          obtain ⟨s, hs⟩ := Module.Basis.exists_basis K V
          exact ⟨s, ⟨hs⟩⟩

    y fallo dos veces seguidas en el bucle de revision con el error delante.
    Los dos defectos salen de lo mismo: NO SABIA QUE FORMA TIENE el lema que
    estaba usando. Su enunciado real es

        Module.Basis.exists_basis : ∃ s : Set V, Nonempty (Basis s K V)

    o sea que el indice es `Set V` y no un `Type _` —de ahi el choque de
    universos— y que `hs` YA es un `Nonempty`, de ahi el doble envoltorio. Con
    esa linea delante los dos errores son evidentes; sin ella, el modelo
    adivina la forma y la revision solo le repite que se equivoco.

    Es el mismo patron que las dos correcciones anteriores de esta consulta:
    el sistema TENIA el dato —aqui, en `lemas_mathlib.jsonl`— y no lo pasaba.

    NO SE CACHEA EL FICHERO ENTERO. Son 217 419 enunciados y cargarlos costaria
    decenas de MB para leer tres. Se hace una pasada pidiendo los que hagan
    falta, que son un punado por ronda de revision: ~1 s frente a los 12-30 s
    que cuesta cada compilacion de Lean que esto evita.
    """
    pedidos = {n for n in (nombres or ()) if n}
    if not pedidos:
        return {}
    fuera = {}
    for ruta in (BANCO, _SUSTANTIVOS):
        try:
            with io.open(ruta, encoding="utf-8") as fh:
                for linea in fh:
                    if not any(n in linea for n in pedidos):
                        continue
                    try:
                        d = json.loads(linea)
                    except Exception:                          # noqa: BLE001
                        continue
                    n = d.get("nombre") or d.get("name") or ""
                    if n not in pedidos or n in fuera:
                        continue
                    texto = (d.get("enunciado") or d.get("firma") or "").strip()
                    if texto:
                        fuera[n] = texto
        except FileNotFoundError:
            continue
        if len(fuera) == len(pedidos):
            break
    return fuera


#: Lo que liga un nombre dentro de una firma: un binder `(x y : T)`, `{x : T}`,
#: `⦃x : T⦄`, `[inst : C]`, un conjunto `{ x : A | … }` o un cuantificador.
_LIGADOR = re.compile(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄|]+?)\s*:")
_CUANTIFICADO = re.compile(
    r"(?:∀|∃!?|fun|λ|∑|∏|⋃|⋂|⨆|⨅)\s*([^,:=>∈↦]+?)\s*(?:,|:|=>|∈|↦)")
#: Nombre corto en minuscula: `r`, `v`, `s`, `i`, `x₁`, `f'`. Los tipos (`F`,
#: `ι`) son casi siempre implicitos; los que importan aqui son los terminos.
_CORTO = re.compile(r"(?<![\w.'₀-₉])([a-z][₀-₉'0-9]?)(?![\w.'₀-₉])")


def variables_sin_ligar(firma: str) -> list:
    """Los nombres cortos que la firma USA y no LIGA: vienen de un `variable`
    de la seccion, y la firma del indice no los enseña.

    EL INDICE LEE LA FIRMA DEL FUENTE, y en Mathlib muchos argumentos los pone
    la seccion. `Lagrange.eval_interpolate_at_node` sale como

        (hvs : Set.InjOn v s) (hi : i ∈ s) : eval (v i) (interpolate s v r) = r i

    y su primer argumento EXPLICITO es `r`, de `variable … (r r' : ι → F)`, que
    esa linea no muestra. La revision se la daba al modelo como «la firma
    REAL», el modelo la creyo, pasó `(v := f)` y empeoro el codigo en vez de
    arreglarlo (18-10-2026). Con un argumento bien puesto la prueba compilaba.
    """
    ligados: set = set()
    for patron in (_LIGADOR, _CUANTIFICADO):
        for m in patron.finditer(firma or ""):
            ligados.update(m.group(1).split())
    fuera: list = []
    for m in _CORTO.finditer(firma or ""):
        n = m.group(1)
        if n not in ligados and n not in fuera:
            fuera.append(n)
    return fuera
