"""
Audita que TODA afirmacion categorica de Python tenga respaldo en Lean.

POR QUE
-------
`nucleo/graph/` y `nucleo/mes/` implementan teoria de categorias a mano: no hay
ninguna libreria detras, solo dataclasses, dicts y BFS. Eso significa que cada
propiedad categorica es una afirmacion nuestra hasta que Lean la respalda, y
esta sesion ya ha enseñado lo que cuesta:

  · reachable_from seguia TRANSLATION -> colimites espurios (= tactic-simp)
  · build_join_for_pattern FABRICABA vertices -> el punto fijo no convergia
  · patterns.py usaba ∃h donde la propiedad universal pide ∃!h

Los tres estaban en codigo que "funcionaba". Ninguno fallaba ruidosamente.

QUE HACE ESTE SCRIPT
--------------------
1. Extrae de los .lean todas las declaraciones formales realmente presentes.
2. Comprueba que cada entrada del mapeo apunta a un teorema que EXISTE (si se
   renombra en Lean, la auditoria falla en vez de mentir).
3. Reporta que operaciones de Python quedan SIN respaldo, que es el numero que
   importa.
4. Cuenta los `sorry` reales preguntandoselo al compilador, no al grep, y solo
   si la compilacion termina bien: un fichero que no compila no llega a avisar
   de sus `sorry`. Hasta el 10-12-2026 no se miraba el codigo de salida de
   `lake build`, y un build roto habria salido como «ningun sorry».

USO
---
    python scripts/auditar_respaldo_lean.py            # informe
    python scripts/auditar_respaldo_lean.py --sorry    # + consulta a lake

Sale con 1 si el mapeo esta roto, si nombra operaciones que no existen, o, con
--sorry, si `lake build` no termina bien o queda algun `sorry`.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import signal
import subprocess
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
LEAN = RAIZ / "MetamathProver" / "CategoryFoundations"
SALIDA = RAIZ / "data" / "respaldo_lean.json"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

#: EL MAPEO. Cada operacion categorica de Python -> el teorema de Lean que la
#: respalda, o None si no lo tiene.
#:
#: Una entrada con None no es una omision: es el resultado que este script
#: existe para reportar.
MAPEO: list[tuple[str, str, str | None, str]] = [
    # (modulo, operacion, teorema en Lean, que afirma)
    ("category.py", "identity", "preorder_is_thin",
     "id_a existe y es unico en Hom(a,a)"),
    ("category.py", "compose", "preorder_comp_trans",
     "la composicion existe y es asociativa por transitividad"),
    ("category.py", "hom", "thin_unique_hom",
     "Hom(a,b) tiene a lo sumo un elemento"),
    # Solo la reflexividad: en ColimitVerifier.lean no hay teorema de que la
    # alcanzabilidad sea transitiva (hasta el 10-12-2026 esta linea decia
    # «el cierre transitivo-reflexivo es el preorden»). Y la reflexividad no
    # es de `reachable_from`, que EXCLUYE al origen (category.py, «la
    # identidad no es ruta no-trivial»): la da `is_preorder_leq` con a == b.
    # Hasta el 11-12-2026 se le atribuia a reachable_from.
    ("category.py", "is_preorder_leq (reflexividad)", "reachable_refl",
     "a <= a: is_preorder_leq lo da por a == b; reachable_from excluye al "
     "propio origen"),
    ("category.py", "is_preorder_leq", "preorder_le_of_hom",
     "a<=b syss hay morfismo a->b"),
    ("category.py", "classify_link", "simple_of_cluster",
     "simple = INDUCIDO por un cluster entre descomposiciones (Ehresmann)."
     " La lectura por factorizacion, que es la que estuvo implementada, esta"
     " en composite_of_simple_is_simple y NO es la definicion"),
    # Hasta el 03-10-2026 apuntaba a `path_category_axioms`, que demostraba
    # `True`. Ahora el respaldo es la categoria del orden: un GrafoOrdenado es
    # un orden parcial y su categoria es delgada y esqueletica, instanciado
    # con el grafo real en Verdad/LasDosCategorias.lean.
    ("category.py", "verify_axioms", "categoriaDelOrden",
     "cada lectura del grafo es un orden parcial: identidad y composicion asociativa"),
    ("category.py", "apply_complexity_order", "hierarchy_well_founded",
     "la iteracion de cn alcanza punto fijo"),
    ("category.py", "verify_pillar_multiplicity", "MultiplicityPrinciple",
     "existen patrones homologos con el mismo colimite"),

    ("complexity.py", "find_cocones", "isCocone",
     "co-cono = cota superior de las componentes"),
    ("complexity.py", "find_colimit", "isColimitInFiniteCategory",
     "colimite = co-cono minimal, decidible en categoria finita"),
    ("complexity.py", "find_existing_join", "join_implies_colimit",
     "el join es el colimite"),
    ("complexity.py", "build_join_for_pattern", "colimit_is_least_upper_bound",
     "la universalidad es un TEST, no una construccion"),
    ("complexity.py", "build_hierarchy_to_fixpoint", "hierarchy_well_founded",
     "la iteracion termina"),
    ("complexity.py", "compute_complexity_order", "cn_join_gt_component",
     "cn(join) > cn de cada componente"),
    ("complexity.py", "_find_upper_bounds", "colimit_is_upper_bound",
     "las cotas superiores del patron"),
    ("complexity.py", "TrivialColimit", "join_propio_rompe_aciclicidad",
     "si el colimite es una componente el patron TIENE colimite pero romperia"
     " AciclicoMulti: no es hueco y no entra en la recursion de cn"),

    ("patterns.py", "verify_cocone", "isCocone",
     "el co-cono conmuta"),
    ("patterns.py", "is_join", "join_is_minimal_upper_bound",
     "minimalidad entre las cotas superiores"),
    # El teorema da la UNICIDAD (Subsingleton.elim, por delgadez); la
    # existencia es IsJoin.least (isJoin_categorical), y las dos juntas son el
    # IsColimit de Mathlib (isJoin_iff_nonempty_isColimit, en build_colimit).
    ("patterns.py", "verify_universal_property", "join_mediating_morphism_unique",
     "el mediador es UNICO (la mitad de ∃!h que ∃h no da)"),
    ("patterns.py", "build_colimit", "isJoin_iff_nonempty_isColimit",
     "IsJoin equivale a IsColimit de Mathlib"),
    ("complexificacion.py", "complexificar", "eta_es_colimite",
     "todo patron adquiere colimite en K': el hueco se cierra por construccion"),
    ("complexificacion.py", "_id_de_ligadura", "SC_homologos_mismo_colimite",
     "el id deriva del CONJUNTO DE COTAS: homologos comparten objeto (SC)"),
    ("complexificacion.py", "Ligadura", "hueco_iff_objeto_nuevo",
     "los huecos son exactamente los objetos que no vienen de K"),
    ("complexificacion.py", "ResultadoComplexificacion", "eta_eq_iota_of_isLUB",
     "lo que ya tenia colimite no recibe objeto nuevo: la preservacion"),
    ("complexificacion.py", "_minimales", "factorizacion_unica",
     "conectar solo con las cotas minimales da el mismo orden; la extension"
     " esta determinada de modo unico por K y la preservacion de colimites"),

    ("no_delgado.py", "multiplicidad", "hom_no_es_delgado",
     "donde |Hom(a,b)| > 1; con 0 pares lub_de_lubs se aplica a todo el grafo"),
    ("no_delgado.py", "caminos", "categoriaDeFirmas",
     "los caminos con su firma forman una categoria (componer = concatenar);"
     " firmas distintas son morfismos distintos (no_delgada_si_firmas_distintas)"),
    ("no_delgado.py", "es_cocono_libre", "cota_superior_no_implica_cocono",
     "co-cono = familia compatible bajo precomposicion, NO cota superior"),
    ("no_delgado.py", "comparar_cocono", "delgado_cocono_automatico",
     "con |Hom| <= 1 la conmutacion se cumple sola y las dos lecturas coinciden"),
    ("no_delgado.py", "congruencia_automatica", "delgado_cocono_automatico",
     "solo identifica aristas que difieren en el TIPO: la semantica que el"
     " propio sistema declara, no una decision nueva"),
    ("no_delgado.py", "pendientes_de_decidir", "cota_superior_no_implica_cocono",
     "las igualdades de caminos que la conmutacion exige y nadie ha declarado"),
    ("no_delgado.py", "registrar_morfismos_certificados", "no_hay_iso",
     "los tres morfismos group-theory -> ring-theory no son isomorfos entre si"),

    ("no_delgado.py", "Congruencia", "cocono_monotono_en_la_congruencia",
     "mas identificaciones, mas co-conos: el espectro esta ordenado"),
    ("no_delgado.py", "hay_cocono_cong", "esCoconoMod",
     "co-cono modulo una congruencia declarada"),
    ("no_delgado.py", "espectro", "el_espectro_no_es_trivial",
     "los dos extremos difieren, luego hay algo que elegir en medio"),
    ("no_delgado.py", "congruencia_respeta_certificados", "no_hay_iso",
     "la congruencia DELGADA identifica morfismos que Lean demostro distintos:"
     " no es una simplificacion, es una identificacion falsa"),

    ("patterns.py", "hay_cluster", "Conectados",
     "cluster dirigido P->Q: toda componente de P alcanza alguna de Q (todo-existe)"),
    ("patterns.py", "decomposiciones_de", "Descomposicion",
     "los patrones cuyo colimite es el objeto; que haya varios es el MP"),
    ("patterns.py", "campos_operativos_isomorfos", None,
     "heuristica estructural, NO la homologia de Ehresmann"),
    ("patterns.py", "verify_multiplicity_principle", "multiplicidad_necesaria_para_complejidad",
     "sin Principio de Multiplicidad todo compuesto de simples es simple: MP es"
     " condicion NECESARIA de la complejidad, no un adorno sobre robustez"),
    ("patterns.py", "detect_pattern_in_graph", "enlaces_complejos_existen",
     "modelo concreto: dos enlaces simples cuya composicion no es simple"),
    ("patterns.py", "_connected_by_cluster", "complex_needs_unconnected",
     "un enlace complejo exige descomposiciones intermedias NO conectadas"),
    ("complexity.py", "_detect_convergence_patterns", "MP_alcanzable_en_preorden",
     "emite tambien las descomposiciones por subconjunto: MP es alcanzable"),
    ("complexity.py", "compute_complexity_order (multi)", "hierarchy_well_founded_multi",
     "con varias descomposiciones, el MAXIMO converge; asignar oscilaba"),
    ("patterns.py", "son_homologos", "Homologos",
     "homologia de Ehresmann: mismo colimite"),
    ("patterns.py", "find_homologous_patterns", "colimite_unico",
     "el colimite de un patron es unico, luego la homologia esta bien definida"),

    ("functor.py", "construir_funtor", "proyeccion_es_funtor",
     "una proyeccion monotona es funtor en categorias thin"),
    ("functor.py", "verificar_functorialidad", "proyeccion_es_funtor",
     "las dos leyes de funtor"),
    ("functor.py", "verificar_preservacion_colimites", "functor_preserves_cocone",
     "los funtores preservan co-conos"),
    ("functor.py", "verificar_preservacion_colimites (minimalidad)",
     "functor_not_preserves_join",
     "y NO preservan la minimalidad: contraejemplo finito"),
    ("functor.py", "CategoriaAgentes.alcanzables_desde", "refleja_no_alcanzabilidad",
     "pi refleja la no-alcanzabilidad"),

    # La FIBRACION: una condicion ADEMAS de la funtorialidad. Que pi sea
    # funtor dice que esta bien definida; que sea fibracion dice que la base
    # SIRVE. Medido sobre el grafo real: NO lo es (0,26 % de los pares,
    # 11-12-2026), y no por falta de morfismos que crucen de area: la base
    # cerrada es un preorden con una clase de 21 de las 23 areas, y añadir
    # flechas solo puede agrandarla (`scripts/base_no_es_un_orden.py`).
    ("fibracion.py", "levantar", "cartesiano_unico",
     "el levantamiento cartesiano es unico salvo equivalencia"),
    ("fibracion.py", "verificar_fibracion", "EsFibracion",
     "todo b' <= pi(e) se levanta cartesianamente a e"),
    ("fibracion.py", "verificar_fibracion (lo que se ganaria)", "reindexado_monotono",
     "SI pi fuera fibracion, cada flecha de la base induciria una aplicacion"
     " MONOTONA fibra(b) -> fibra(b'); en este grafo no lo es y nada del"
     " sistema reindexa (los viajes de viaje.py no lo usan)"),
    ("fibracion.py", "verificar_fibracion (encadenar areas)",
     "reindexado_compuesto",
     "restringir por b' y luego por b'' es lo mismo que restringir por b''"),
    ("fibracion.py", "verificar_fibracion (pares mutuos)",
     "sin_cartesiano_en_un_par_mutuo",
     "si pi(e) <= b' y b' /= pi(e), no hay levantamiento cartesiano con un"
     " orden antisimetrico arriba: por eso el azar se compara solo en los"
     " pares NO mutuos"),
    ("fibracion.py", "verificar_fibracion (no es vacuo)",
     "no_toda_monotona_es_fibracion",
     "hay monotonas que NO son fibracion: contraejemplo finito, sin el"
     " comprobar la condicion no distinguiria nada"),

    # Los nombres reales. El mapeo decia `complexify`, `transition_functor` y
    # `detect_emergence`, que NO EXISTEN; la auditoria no lo detectaba porque
    # solo validaba el lado de Lean.
    ("evolution.py", "TransitionFunctor", "comp",
     "funtor parcial entre instantaneas: none = objeto eliminado"),
    ("evolution.py", "compose", "comp_assoc",
     "la composicion de transiciones es asociativa"),
    ("evolution.py", "verify_compatibility", "compatible_iff",
     "compatibilidad (Def 3.2) = ley de funtor sobre el orden del tiempo"),
    ("evolution.py", "apply_option", "eliminado_es_absorbente",
     "lo eliminado no vuelve: ninguna composicion posterior lo recupera"),
    ("evolution.py", "measure_complex_links", "soloCrece_cadena",
     "complex_ratio es comparable entre tiempos si nada se elimina"),
    ("evolution.py", "detect_complex_links", "complex_needs_unconnected",
     "un enlace complejo exige descomposiciones intermedias no conectadas"),
]


#: Una declaracion de Lean a principio de linea, con sus atributos (`@[simp]`)
#: y modificadores (`private`, `noncomputable`...) delante. Hasta el 10-12-2026
#: solo se veian las que empiezan por la palabra clave, sin `abbrev`,
#: `inductive` ni `class`: un teorema `private` o con `@[simp]` habria salido
#: como mapeo roto. Y hasta el 11-12-2026 el nombre era obligatorio y ASCII:
#: no se contaban las 13 `instance` sin nombre ni `def φ`, y
#: `join_estable_al_añadir` se leia `join_estable_al_a` (353 en vez de 367).
#: El nombre es opcional; una declaracion sin nombre cuenta en el inventario,
#: pero no se puede citar.
RX_DECLARACION = re.compile(
    r"^(?:@\[[^\]\n]*\][ \t]*\n?[ \t]*)?"
    r"(?:(?:private|protected|noncomputable|partial|unsafe|nonrec|scoped|local)[ \t]+)*"
    r"(theorem|lemma|def|abbrev|structure|class|instance|inductive|axiom|opaque)\b"
    r"(?:[ \t]+([^\s:({\[]+))?", re.M)

#: Como se lee cada tipo en el informe: un teorema demuestra; una instancia
#: demuestra las leyes al construirse; una definicion fija la nocion y no
#: demuestra nada de ella.
CLASE_DE_TIPO = {"theorem": "teorema", "lemma": "teorema",
                 "instance": "instancia",
                 "def": "definicion", "abbrev": "definicion",
                 "structure": "definicion", "class": "definicion",
                 "inductive": "definicion",
                 # un `opaque` es una constante con valor que el kernel no
                 # despliega: no añade axioma ni sale en `#print axioms`
                 # (hasta el 11-12-2026 contaba como axioma)
                 "opaque": "definicion",
                 "axiom": "axioma"}


def leer_declaraciones(texto: str) -> list[tuple[str, str]]:
    """Las (nombre, tipo) que declara el texto de un fichero .lean; el nombre es
    "" si la declaracion no lo lleva (`instance : Inhabited Nat := ...`)."""
    return [(m.group(2) or "", m.group(1)) for m in RX_DECLARACION.finditer(texto)]


def inventario_lean() -> list[tuple[str, str, str]]:
    """Cada declaracion formal presente: (nombre, tipo, fichero)."""
    return [(nombre, tipo, f.name)
            for f in sorted(LEAN.glob("*.lean"))
            for nombre, tipo in leer_declaraciones(f.read_text(encoding="utf-8"))]


def declaraciones_lean() -> dict[str, str]:
    """
    Nombre -> fichero donde se declara. Un nombre declarado en dos ficheros
    (en namespaces distintos) lleva los dos: hasta el 10-12-2026 se quedaba
    con el ultimo.
    """
    out: dict[str, str] = {}
    for nombre, _tipo, fichero in inventario_lean():
        if not nombre:                 # sin nombre: cuenta, pero no se cita
            continue
        if nombre not in out:
            out[nombre] = fichero
        elif fichero not in out[nombre].split(", "):
            out[nombre] += ", " + fichero
    return out


def tipos_lean() -> dict[str, str]:
    """Nombre -> clase de su declaracion (teorema, instancia, definicion...)."""
    out: dict[str, str] = {}
    for nombre, tipo, _fichero in inventario_lean():
        if nombre:
            out.setdefault(nombre, CLASE_DE_TIPO[tipo])
    return out


#: Donde vive cada modulo del mapeo.
UBICACION = {
    "category.py": "nucleo/graph/category.py",
    "complexity.py": "nucleo/graph/complexity.py",
    "functor.py": "nucleo/graph/functor.py",
    "patterns.py": "nucleo/mes/patterns.py",
    "evolution.py": "nucleo/graph/evolution.py",
    "complexificacion.py": "nucleo/graph/complexificacion.py",
    "no_delgado.py": "nucleo/graph/no_delgado.py",
    # hasta el 10-12-2026 faltaba, y sus cinco entradas no pasaban la
    # comprobacion de operaciones fantasma: un modulo sin ubicacion se saltaba
    "fibracion.py": "nucleo/graph/fibracion.py",
}


def operaciones_python() -> dict:
    """
    Las funciones, metodos y clases que existen de verdad en cada modulo.

    La auditoria validaba solo el lado de Lean, de modo que una entrada podia
    nombrar una funcion de Python INEXISTENTE y pasar como "sin respaldo" sin
    que nadie lo notara. Ocurrio: `complexify`, `transition_functor` y
    `detect_emergence` no existen; las reales se llaman `apply_option`,
    `TransitionFunctor` y `measure_complex_links` (hasta el 15-10-2026,
    `measure_emergence`: contaba enlaces complejos, no emergencia).
    """
    out = {}
    for modulo, ruta in UBICACION.items():
        f = RAIZ / ruta
        if not f.exists():
            out[modulo] = set()
            continue
        arbol = ast.parse(f.read_text(encoding="utf-8"))
        nombres = set()
        for nodo in ast.walk(arbol):
            if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef,
                                 ast.ClassDef)):
                nombres.add(nodo.name)
        out[modulo] = nombres
    return out


#: El aviso de Lean por cada declaracion con `sorry`. La 4.29 lo escribe con
#: comillas invertidas; versiones anteriores, con rectas. Se aceptan las dos
#: para que un cambio de comillas no deje la auditoria ciega.
RX_SORRY = re.compile(r"declaration uses ['`]sorry['`]")
RX_TRABAJOS = re.compile(r"Build completed successfully \((\d+) jobs?\)")

#: Una compilacion sin nada que rehacer tarda minutos; con Mathlib que
#: recompilar en el disco USB, mucho mas. Pasado este plazo no hay cifra.
ESPERA_MAX = 3600


def leer_compilacion(codigo: int | None, salida: str, motivo: str = "") -> dict:
    """
    Lo que la salida de `lake build` permite afirmar, y lo que no.

    `codigo` es el codigo de salida, o None si lake no llego a terminar. Los
    `sorry` solo se cuentan si la compilacion termino bien: si fallo, `sorries`
    es None —no hay cifra— en vez de una lista vacia que se leeria como cero.
    """
    lineas = [l.strip() for l in salida.splitlines()]
    errores = [l for l in lineas if l.startswith("error:")]
    m = RX_TRABAJOS.search(salida)
    ok = codigo == 0
    if not ok and not motivo:
        motivo = f"lake build termino con codigo {codigo}"
    return {
        "comando": "lake build",
        "ok": ok,
        "codigo": codigo,
        "trabajos": int(m.group(1)) if m else None,
        "n_errores": len(errores),
        "errores": errores[:20],
        "sorries": [l for l in lineas if RX_SORRY.search(l)] if ok else None,
        "motivo": motivo,
    }


def _matar_arbol(p: subprocess.Popen) -> None:
    """
    Lake lanza un `lean` por modulo: matar solo a lake los dejaria vivos, y
    con ellos la tuberia de la salida. En Windows, taskkill /T; fuera, el
    grupo de procesos entero (`compilar` lanza lake en una sesion propia).
    """
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"],
                       capture_output=True)
        return
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        p.kill()


def compilar(raiz: Path = RAIZ, lake: str | None = None,
             espera: float = ESPERA_MAX) -> dict:
    """Corre `lake build` en `raiz` y lee su salida con `leer_compilacion`."""
    exe = lake or str(Path.home() / ".elan" / "bin" / "lake")
    try:
        p = subprocess.Popen([exe, "build"], cwd=raiz, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True,
                             encoding="utf-8", errors="replace",
                             start_new_session=(os.name != "nt"))
    except OSError as e:
        return leer_compilacion(None, "", f"no pude ejecutar lake: {e}")
    try:
        salida, _ = p.communicate(timeout=espera)
    except subprocess.TimeoutExpired:
        _matar_arbol(p)
        try:
            # con plazo: si algo sobrevive y retiene la tuberia, no esperar
            # para siempre a una salida que ya no da cifra
            salida, _ = p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            p.kill()
            salida = ""
        return leer_compilacion(None, salida or "",
                                f"lake build no termino en {espera:g} s")
    return leer_compilacion(p.returncode, salida or "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sorry", action="store_true",
                    help="ejecuta lake build para contar los sorry reales")
    args = ap.parse_args()

    inventario = inventario_lean()
    decls = declaraciones_lean()
    tipos = tipos_lean()
    print(f"Declaraciones formales en CategoryFoundations: {len(inventario)}")
    print(f"Entradas auditadas: {len(MAPEO)}\n")

    ops = operaciones_python()
    fantasma = []
    for modulo, op, _, _ in MAPEO:
        base = op.split(".")[0].split(" ")[0]
        conocidas = ops.get(modulo)
        # un modulo sin ubicacion tambien es fantasma: hasta el 10-12-2026 se
        # saltaba en silencio (fibracion.py)
        if conocidas is None or base not in conocidas:
            fantasma.append((modulo, op))

    respaldadas, sin_respaldo, rotas = [], [], []
    for modulo, op, teorema, afirma in MAPEO:
        if teorema is None:
            sin_respaldo.append((modulo, op, afirma))
        elif teorema not in decls:
            rotas.append((modulo, op, teorema))
        else:
            respaldadas.append((modulo, op, teorema, decls[teorema],
                                tipos[teorema], afirma))
    por_tipo = Counter(tipo for *_, tipo, _ in respaldadas)

    print("== RESPALDADAS ==========================================")
    for modulo, op, t, fich, tipo, afirma in respaldadas:
        print(f"   {modulo:14s} {op:42s} -> {t} ({tipo})")
        print(f"   {'':14s} {'':42s}    {fich}: {afirma}")

    if rotas:
        print("\n== MAPEO ROTO (el teorema ya no existe) =================")
        for modulo, op, t in rotas:
            print(f"   {modulo:14s} {op:42s} -> {t}  NO ENCONTRADO")

    print("\n== SIN RESPALDO FORMAL ==================================")
    for modulo, op, afirma in sin_respaldo:
        print(f"   {modulo:14s} {op:42s}    {afirma}")

    n = len(MAPEO)
    print(f"\n{'':4s}respaldadas    {len(respaldadas):3d}/{n}  "
          f"({100*len(respaldadas)/n:.0f} %): "
          + " · ".join(f"{k} {v}" for k, v in sorted(por_tipo.items())))
    print(f"{'':4s}sin respaldo   {len(sin_respaldo):3d}/{n}")
    print(f"{'':4s}mapeo roto     {len(rotas):3d}/{n}")
    print(f"{'':4s}op. fantasma   {len(fantasma):3d}/{n}")

    informe = {
        "declaraciones_lean": len(inventario),
        "auditadas": n,
        # un teorema demuestra; una instancia demuestra las leyes al
        # construirse; una definicion fija la nocion y no demuestra nada
        "respaldo_por_tipo": dict(sorted(por_tipo.items())),
        "respaldadas": [{"modulo": m, "operacion": o, "teorema": t,
                         "fichero": f, "tipo": tp, "afirma": a}
                        for m, o, t, f, tp, a in respaldadas],
        "sin_respaldo": [{"modulo": m, "operacion": o, "afirma": a}
                         for m, o, a in sin_respaldo],
        "mapeo_roto": [{"modulo": m, "operacion": o, "teorema": t}
                       for m, o, t in rotas],
        "operaciones_fantasma": [{"modulo": m, "operacion": o}
                                 for m, o in fantasma],
    }

    falla_compilacion = hay_sorry = False
    if args.sorry:
        print("\n== COMPILACION Y SORRY REALES (segun el compilador) =====")
        c = compilar()
        informe["compilacion"] = c
        informe["sorries"] = c["sorries"]
        if not c["ok"]:
            falla_compilacion = True
            print(f"   lake build NO termino bien: {c['motivo']}")
            for l in c["errores"][:10]:
                print(f"   {l}")
            print("   sin cifra de sorry: un fichero que no compila no avisa"
                  " de los suyos")
        else:
            print(f"   lake build: {c['trabajos']} trabajos, sin errores")
            hay_sorry = bool(c["sorries"])
            for l in c["sorries"]:
                print(f"   {l}")
            if not hay_sorry:
                print("   sorry: ninguno")

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(informe, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print(f"\nInforme -> {SALIDA}")
    return 1 if (rotas or fantasma or falla_compilacion or hay_sorry) else 0


if __name__ == "__main__":
    raise SystemExit(main())
