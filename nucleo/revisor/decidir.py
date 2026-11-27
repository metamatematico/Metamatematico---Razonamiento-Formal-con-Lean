# -*- coding: utf-8 -*-
"""Decidir cada paso de la prueba de una persona: la sesión busca, el fichero dictamina.

EL ORDEN, PARA CADA AFIRMACIÓN
------------------------------
    0. ¿tipa?                         no → ⚙️ no se pudo escribir en Lean
    1. repetición (assumption, rfl)   → «la formalización repite lo que citas»
    2. tácticas LOCALES con lo citado → ✅ se sigue
    3. añadiendo un paso anterior     → ✅ se sigue, usando también el paso j
    4. ¿su contexto da `False`?       → ∅ vacuo (no cuenta; no se mira dentro de
                                        una reducción al absurdo, donde es lo esperado)
    5. búsqueda en la biblioteca      → ✅ cierto, tu razón no se comprobó
    6. contraejemplo del MÁXIMO       → 🔍 no se sigue
    7. contraejemplo del citado       → 🔍· no se sigue de lo que citas
    8. nada                           → ❔ Lean no lo decidió

CADA PASO EN SU PROPIO COMANDO, contra el entorno de la cabecera y SIN los demás
pasos: la sonda 2 vio a `exact?` cerrar un paso con otro paso falso declarado
con `sorry`. Un cierre vale si no hay error ni aviso de `sorry` (`plausible` que
no encuentra nada, `apply?` sin prueba: los dos cierran con `sorry`).

EL CONTRAEJEMPLO. `plausible` solo en un `example` aparte, para LEER «x := v»
(nunca dentro de la prueba de un paso: si no halla nada, cierra con `sorry`); en
ℝ y ℚ, una rejilla de valores pequeños. El candidato se comprueba instanciando
la NEGACIÓN DE LA PROPIA DECLARACIÓN, `¬ (type_of% @paso)` (sonda 2: compila), y
evitando los valores que Lean define por convenio (`formal.convenios`).

LA SESIÓN NO CERTIFICA (invariante I2 de `nucleo/lean/sesion.py`): todo lo que
encuentra se escribe en UN fichero que se compila al final, y cada veredicto se
lee de los axiomas de SU declaración. Lo que el fichero no confirma baja a ❔.
"""
from __future__ import annotations

import itertools
import logging
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Optional

from nucleo.revisor.formal import (Declaracion, Formal, convenios, declaracion,
                                   enunciado, excluidos_delante, lean_id, pegamento)
from nucleo.revisor.lectura import Lectura

logger = logging.getLogger(__name__)

#: Los módulos de la cabecera del revisor: la recortada del sistema y lo que
#: piden las pruebas cortas (paridad, primos, intervalos, `plausible`).
MODULOS_BASE = [
    "Mathlib.Tactic.Ring", "Mathlib.Tactic.Linarith", "Mathlib.Tactic.NormNum",
    "Mathlib.Tactic.Positivity", "Mathlib.Tactic.FieldSimp", "Mathlib.Tactic.Common",
    "Mathlib.Algebra.Order.Field.Basic", "Mathlib.Data.Real.Basic",
    "Mathlib.Algebra.Ring.Parity", "Mathlib.Algebra.Group.Int.Even",
    "Mathlib.Data.Nat.Prime.Basic", "Mathlib.Tactic.IntervalCases",
    # para que `norm_num` decida `Nat.Prime 2` y `Odd 3` sobre números concretos: sin
    # ellas, el contraejemplo p = 2 de «todo primo es impar» no se certificaba
    # (21-11-2026, el banco de verdad)
    "Mathlib.Tactic.NormNum.Prime", "Mathlib.Tactic.NormNum.Parity",
]
REPETICION = ("assumption", "rfl", "trivial")
#: locales: no buscan en la biblioteca; trabajan con lo que el paso tiene
#: delante (sustituir una igualdad citada y operar es local: caso A del 20-11,
#: «como n = 2k, n² = 2(2k²)», no cerraba con ninguna de las de una sola pieza)
#: la contradicción de paridad («n² es par» y «n² es impar»): ninguna de las demás
#: relaciona `Even` con `Odd` (21-11-2026, el banco de verdad: el `False` del absurdo
#: de «n² impar ⇒ n impar» no cerraba; con esta, sí, en Lean real)
PARIDAD = "simp_all [← Int.not_even_iff_odd, ← Nat.not_even_iff_odd]"
#: el paso de una inducción sobre una suma: sacar el último término de cada `∑`/`∏`
#: sobre `range (k + 1)` (también en la hipótesis de inducción) deja un cálculo
#: lineal. Termina siempre: solo reescribe `range (k + 1)`. Medido en Lean real
#: (21-11-2026): cierra el paso de «2·(0 + … + n) = n(n + 1)», que nada cerraba
SUMAS = ("simp only [Finset.sum_range_succ, Finset.prod_range_succ] at *\nlinarith",
         "simp only [Finset.sum_range_succ, Finset.prod_range_succ] at *\nnlinarith")
#: una CADENA de igualdades («n² = 4k² = 2(2k²)»), que Haiku escribe `A = B ∧ B = C`:
#: `ring` no parte conjunciones (21-11-2026, Haiku de punta a punta). SIN `try`:
#: en una rama del `first` las líneas van con «; », y Lean 4.29 lee `try a; b` como
#: `try (a; b)` —la rama no falla nunca y las de detrás no se prueban— (medido en
#: tmp/prueba_try.lean); `subst_vars` sin nada que sustituir no falla
CADENA = "subst_vars\n(repeat' apply And.intro) <;> ring"
LOCALES = ("ring", "norm_num", "linarith", "nlinarith", "positivity", "omega", "decide",
           "simp_all", "tauto", "norm_num [*] at *", "subst_vars\nring", CADENA,
           "simp only [*]\nring", "solve_by_elim", PARIDAD) + SUMAS
BIBLIOTECA = ("exact?", "aesop")
VACUIDAD = ("linarith", "nlinarith", "omega", "simp_all", "norm_num at *", "tauto")
MAX_EXTRAS = 6
_REJILLA = {
    "real": ["-2", "-1", "-1/2", "0", "1/2", "1", "2", "3"],
    "entero": ["-2", "-1", "0", "1", "2", "3"],
    "natural": ["0", "1", "2", "3", "4"],
}
_TIPO = {"ℝ": "real", "Real": "real", "ℚ": "real", "Rat": "real",
         "ℤ": "entero", "Int": "entero", "ℕ": "natural", "Nat": "natural"}
_USA_SORRY = re.compile(r"declaration uses ['`]sorry['`]")
_CONTRAEJEMPLO = re.compile(r"(?m)^\s*([^\s:]+)\s*:=\s*(-?\d+(?:/\d+)?)\s*$")

ESTADOS = {
    "se_sigue": ("✅", "Se sigue"),
    "se_sigue_usando": ("✅", "Se sigue, usando también otro paso"),
    "se_sigue_con_lema": ("✅", "Se sigue, con un lema de Mathlib"),
    "cierto_biblioteca": ("✅", "Cierto; tu razón no se comprobó"),
    "trivial": ("✅", "La formalización repite lo que citas"),
    "no_se_sigue": ("🔍", "No se sigue: hay un contraejemplo"),
    "no_se_sigue_de_lo_citado": ("🔍", "No se sigue de lo que citas"),
    "depende_de_falso": ("↳", "Se sigue de un paso que no se sigue"),
    "vacuo": ("∅", "Vacuo: lo que tiene delante se contradice"),
    "no_decidido": ("❔", "Lean no lo decidió"),
    "no_formalizado": ("⚙️", "No se pudo escribir en Lean"),
    "supuesto": ("◇", "Supuesto"),
    "objeto": ("◇", "Introduce un objeto"),
    "no_se_miro": ("⏸", "No se llegó a mirar"),
}


def frase_de_estructura(pid: str) -> str:
    """Lo que dice, en español, una decisión que NO es un paso de la persona (el
    pegamento, la base y el paso de una inducción, el cierre de un caso); "" si lo
    es. La tabla de la página y la del informe ponían su id y «Tu frase» vacía."""
    if pid == "pegamento":
        return "La conclusión, desde tus pasos"
    if pid == "induccion_base":
        return "La base de la inducción: vale para 0"
    if pid == "induccion_paso":
        return "El paso de la inducción: si vale para un número, vale para el siguiente"
    if pid.startswith("cierre:"):
        return "El caso %s llega a lo que dan todos los casos" % pid.partition(":")[2]
    if pid.startswith("contradiccion:"):
        return "La reducción al absurdo %s llega a una contradicción" % pid.partition(":")[2]
    return ""


#: lo que cuenta para «bien hecha»
#: «trivial» —la formalización repite lo que el paso cita— no cuenta: dice que el
#: paso, tal como quedó escrito en Lean, no afirma nada nuevo (crítico de solidez)
BIEN = ("se_sigue", "se_sigue_usando", "se_sigue_con_lema")


@dataclass
class Decision:
    id: str
    estado: str
    tactica: str = ""
    #: la declaración que se certifica (la del contexto con que cerró, o la citada)
    declaracion: Optional[dict] = None
    extra: list = field(default_factory=list)
    testigo: dict = field(default_factory=dict)
    #: la prueba de la negación, si hay contraejemplo
    falla: str = ""
    falla_contexto: str = ""
    nota: str = ""
    error: str = ""
    #: confirmado por el compilado final
    certificado: bool = False
    #: la aritmética de Lean que usa su enunciado («resta truncada», «división
    #: entera»): lo que se afirme del paso vale CON ella, y se dice en la nota
    convenios: list = field(default_factory=list)
    #: LA VUELTA DEL PASO (21-11-2026): los conceptos del grafo que Lean usó en él,
    #: si está certificado: {"enunciado": {nodo: [anclas]}, "prueba": {nodo: [lemas]}}
    conceptos: dict = field(default_factory=dict)


# ═══════════════════════════════════════════════════════════════════════════
# LA SESIÓN
# ═══════════════════════════════════════════════════════════════════════════
def _limpia(r) -> bool:
    """Cerró de verdad: sin error y sin aviso de `sorry`."""
    if r is None or r.clase == "error":
        return False
    for m in r.mensajes or []:
        if (m or {}).get("severity") == "error":
            return False
        if _USA_SORRY.search(" ".join(str((m or {}).get("data") or "").split())):
            return False
    return True


#: LATIDOS POR INTENTO (20-11-2026). Cortar un comando por tiempo deja la sesión
#: inservible (el hilo lector sigue vivo); el límite de Lean no: para la táctica
#: con un error limpio. Es EL MISMO del compilado final (el de siempre, 200 000):
#: así lo que cierra en la sesión cierra en el fichero, y al revés.
LATIDOS_POR_INTENTO = 200000
#: las tácticas que pueden entrar en bucle (la familia de `simp` ante una
#: igualdad que se contiene a sí misma) o agotar los latidos: nunca dentro del
#: `first` de las seguras, que tumbarían entero
#: PARTIR LAS CITAS (21-11-2026): una cita con la conclusión en conjunción detrás
#: de un ∀ (`∀ W H, CK W → EH W ∧ AP (S H W) W`, el Lema 3.3 del Teorema A con
#: Haiku) no la proyecta `solve_by_elim`, y `aesop` tampoco; con `imp_and` y
#: `forall_and` (equivalencias) se parte en una cita por pieza, y `subst_vars`
#: cambia `Δ` por `S Γ Ω`. Medido en p1: cierra con 100 000 latidos y no con
#: 50 000; con `solve_by_elim` en vez de `aesop` se agota a los 200 000.
PARTIR = "try simp only [imp_and, forall_and] at *\ntry subst_vars\naesop"
_ARRIESGADAS = frozenset({"simp_all", "norm_num [*] at *", "norm_num at *",
                          "simp only [*]\nring", "aesop", PARTIR, PARIDAD})
#: las arriesgadas que necesitan más que las demás (medido)
_LATIDOS_PROPIOS = {PARTIR: 100000}
#: lo que tumba un `first` entero en vez de pasar a la rama siguiente: Lean no
#: deja atrapar las excepciones de tiempo de ejecución (recursión, latidos)
_EXCEPCION_DE_EJECUCION = re.compile(r"maximum recursion depth|heartbeats|deterministic",
                                     re.I)


#: con el `first` caído, cada táctica suelta con un presupuesto pequeño: lo que
#: acierta es rápido (décimas, medido), lo que fracasa quemaba los 200 000 enteros
#: (~19 s cada uno; 404 comandos y 777 s en el Teorema A de Haiku). Lo que se
#: encuentra se certifica igual en el fichero, con el presupuesto normal.
LATIDOS_EN_CAIDA = 20000
LATIDOS_ARRIESGADAS = 50000
#: el tope de una revisión entera; lo que no se alcanza dice «no se llegó a mirar»
TIEMPO_MAXIMO_POR_PRUEBA = 600
_MARCA_GANA = "NLE-GANA "


def _cmd(texto: str, latidos: Optional[int] = None) -> str:
    return ("set_option autoImplicit false in\n"
            "set_option maxHeartbeats %d in\n" % (latidos or LATIDOS_POR_INTENTO) + texto)


def modulos_que_existen(modulos: list, raiz=None) -> list:
    import os
    from nucleo.rutas import RAIZ
    base = os.path.join(str(raiz or RAIZ), ".lake", "packages", "mathlib")
    out = []
    for m in modulos:
        ruta = os.path.join(base, *m.split(".")) + ".lean"
        if m.startswith("Mathlib.") and os.path.exists(ruta) and m not in out:
            out.append(m)
    return out


def abrir_cabecera(sesion, modulos: list) -> tuple:
    """(env, motivo). Carga la cabecera y corre un CONTROL TRIVIAL: si un import
    no existe, la sesión devuelve un env sin avisar y todo lo de detrás da
    «expected token» (visto el 19-11). Sin control, todos los pasos saldrían ❔."""
    r = sesion.comando("\n".join("import " + m for m in modulos), env=None)
    if r.env is None or r.clase == "error":
        return None, "la cabecera no cargó: %s" % (r.error or r.clase)
    c = sesion.comando("example : (2 : ℤ) + 2 = 4 := by norm_num", env=r.env)
    if not _limpia(c):
        return None, "el control trivial falló tras cargar la cabecera: %s" % (c.error or c.clase)
    return r.env, ""


_DESCONOCIDO = __import__("re").compile(r"Unknown (?:identifier|constant) `([^`]+)`")


#: «unexpected token 'GL'; expected '_' or identifier»: el nombre que eligió el
#: modelo es una palabra reservada en esta Mathlib (notación o palabra clave)
_RESERVADO = re.compile(r"unexpected token '([^'\s]+)'; expected [^.]*\bidentifier")
_PARECE_NOMBRE = re.compile(r"^[^\W\d][\w'!?]*$")
#: «failed to synthesize MeasurableSpace PV»: la prueba habla de medidas (o de
#: una topología…) sobre un tipo abstracto, que no trae ninguna estructura
#: Lean 4.29 dice «failed to synthesize instance of type class MeasurableSpace PV
#: Hint: …» (medido el 20-11-2026); las versiones anteriores, sin «instance of
#: type class»
_SIN_INSTANCIA = re.compile(r"failed to synthesize (?:instance of type class |instance )?"
                            r"(.+?)(?= Hint:| Additional diagnostic| \(deterministic|$)")
_CLASE_SOBRE = re.compile(r"^[A-Z][\w.]*((?:\s+(?:«[^»]+»|[^\s()«»]+))+)$")
_ES_TIPO = re.compile(r"^\s*(?:Type|Sort)\b")


#: ESTRUCTURAS QUE TODO TIPO ADMITE (la discreta, la trivial, la decidibilidad
#: clásica): suponer una no cambia lo que se demuestra —«para toda topología, Q»
#: da Q con la topología del paper—, así que se suponen aunque las pida un paso.
#: Las demás (`Group`, `Fintype`, `Nonempty`, `T2Space`…) DICEN algo del tipo:
#: «∀ X [Fintype X], P» es «X finito → P», otro teorema (21-11-2026, la revisión
#: adversarial: con `Fintype X` supuesta, «toda f : X → X inyectiva es
#: sobreyectiva», que es falso, podía salir «verdadero»). Esas solo se suponen si
#: las pide el ENUNCIADO mismo (sus variables, hipótesis y conclusión: `Γ :
#: Subgroup G` presupone `Group G`), nunca por lo que pida un paso o una cita.
_UNIVERSALES = frozenset({"TopologicalSpace", "MeasurableSpace", "UniformSpace", "Bornology",
                          "DecidableEq", "PseudoMetricSpace", "MetricSpace",
                          "PseudoEMetricSpace", "EMetricSpace"})


def instancia_sobre_abstractos(clase: str, f: Formal) -> bool:
    """¿`clase` es `C T₁ … Tₙ` con cada Tᵢ un TIPO ABSTRACTO de la prueba? Sobre
    un tipo concreto NUNCA se supone nada: `Fintype ℝ` es falsa y con ella se
    demuestra todo. Qué clases, además, lo dice `_UNIVERSALES`."""
    m = _CLASE_SOBRE.match((clase or "").strip())
    if not m:
        return False
    tipos = {v.nombre for v in list(f.abstractos) + list(f.variables)
             if _ES_TIPO.match(v.tipo or "")}
    args = m.group(1).split()
    return bool(args) and all(a in tipos for a in args)


def _cualificar(f: Formal, desconocidos) -> list:
    """Los nombres que Lean no conoce porque se escribieron SIN su espacio de
    nombres (`IsProbabilityMeasure` por `MeasureTheory.IsProbabilityMeasure`, el
    Teorema A con Haiku, 20-11-2026): si el índice de Mathlib da UNA sola lectura
    cualificada, se escribe esa en toda la formalización y se avisa. Un nombre
    que el índice tiene tal cual (`MulAut`) no se toca —le falta su módulo, y
    `Equiv.Perm.MulAut` sería otra cosa—, ni uno con varias lecturas: elegir
    entre ellas sería adivinar. Devuelve los nombres completos escritos."""
    from nucleo.lean.nombres import con_nombre_corto, nombre_completo
    from nucleo.revisor.formal import renombrar
    hechos = []
    for n in dict.fromkeys(desconocidos):
        if not n or nombre_completo(n) == n:
            continue
        largos = [x for x in con_nombre_corto(n.rsplit(".", 1)[-1]) if x.endswith("." + n)]
        if len(largos) == 1 and renombrar(f, n, largos[0]):
            hechos.append(largos[0])
            f.avisos.append("%s se escribió sin su espacio de nombres: en Lean, %s."
                            % (n, largos[0]))
    return hechos


def _supuestas(f: Formal) -> set:
    return {v.tipo for v in f.abstractos if v.nombre.startswith("inst_nle_")}


def _suponer_instancia(f: Formal, clase: str) -> None:
    """Una instancia más en la base, con su aviso (`inst_nle_1`, `inst_nle_2`…: la
    base las pone en cuanto sus tipos están declarados, `formal.en_orden`). El
    veredicto las nombra (`texto.veredictos`, `supuestas`)."""
    from nucleo.revisor.formal import Variable
    usados = [int(v.nombre[9:]) for v in f.abstractos
              if v.nombre.startswith("inst_nle_") and v.nombre[9:].isdigit()]
    f.abstractos.append(Variable("inst_nle_%d" % (max(usados, default=0) + 1), clase))
    if clase.split()[0] in _UNIVERSALES:
        f.avisos.append("La prueba usa una estructura de %s sobre un tipo abstracto, que "
                        "todo tipo admite: se supone una cualquiera, y lo que Lean "
                        "comprueba vale para todas." % clase)
    else:
        f.avisos.append("El enunciado presupone una estructura de %s sobre un tipo "
                        "abstracto (lo pide lo que dice): se supone, y lo que Lean "
                        "comprueba vale para los que la tienen." % clase)


def _deshacer_instancias(f: Formal, clases) -> None:
    """Quita las instancias supuestas de estas clases y sus avisos."""
    clases = set(clases)
    f.abstractos = [v for v in f.abstractos
                    if not (v.nombre.startswith("inst_nle_") and v.tipo in clases)]
    f.avisos = [a for a in f.avisos if not any("estructura de %s " % c in a for c in clases)]


def _base_tipa(sesion, env, f: Formal) -> bool:
    from nucleo.revisor.formal import base
    return _limpia(sesion.comando(
        _cmd(Declaracion("base", "_nle_base", base(f), "True").texto("trivial")), env=env))


def _instancias_que_faltan(error: str, f: Formal, del_enunciado: bool = False) -> list:
    """Las instancias que el error pide y que se pueden suponer: las de
    `_UNIVERSALES` siempre; las demás solo si el error es del ENUNCIADO."""
    ya = _supuestas(f)
    return list(dict.fromkeys(
        c.strip() for c in _SIN_INSTANCIA.findall(error)
        if instancia_sobre_abstractos(c, f) and c.strip() not in ya
        and (del_enunciado or c.strip().split()[0] in _UNIVERSALES)))


def _errores_de(r) -> str:
    """El texto de los errores de una respuesta (vacío si no los hay)."""
    if r.env is not None and r.clase != "error":
        return ""
    return " ".join(" ".join(str((m or {}).get("data") or "") for m in r.mensajes or []
                             if (m or {}).get("severity") == "error").split()) or (
        r.error or "error")


def _lo_que_presupone_el_enunciado(sesion, env, f: Formal) -> list:
    """Las instancias que pide el ENUNCIADO solo (nociones, variables, hipótesis
    y conclusión, sin lo citado): esas son de lo que dice, y se pueden suponer
    aunque digan algo del tipo (`Γ : Subgroup G` presupone `Group G`)."""
    from nucleo.revisor.formal import base
    solo = [b for b in base(f) if b.rol != "externo"]
    d = Declaracion("enunciado", "_nle_enunciado", solo, f.conclusion or "True")
    return _instancias_que_faltan(_errores_de(sesion.comando(_cmd(d.texto("sorry")),
                                                             env=env)), f, del_enunciado=True)


def _no_tipa(sesion, env, lect: Lectura, f: Formal, pid: str, con_prop: bool = True) -> str:
    """"" si la proposición de `pid` tipa en su contexto, con los objetos que el
    propio paso introduce (un «obtiene» habla de ellos); si no, el error. Con
    `con_prop=False`, solo sus objetos."""
    from nucleo.revisor.formal import Binder, contexto
    pf = f.pasos[pid]
    try:
        bs = list(contexto(lect, f, pid, "maximo"))
    except Exception as e:                  # noqa: BLE001 — un paso que no está en la lectura
        return "no se pudo montar su contexto (%s)" % e
    if ".r" not in pid:
        bs += [Binder(v.nombre, v.tipo, "objeto", pid) for v in pf.nuevas]
    if con_prop:
        bs.append(Binder("_nle_p", pf.prop, "citado", pid))
    r = sesion.comando(_cmd(Declaracion(pid, lean_id(pid) + "_tipa", bs, "True")
                            .texto("trivial")), env=env)
    if r.env is not None and r.clase != "error":
        return ""
    error = " ".join(" ".join(str((m or {}).get("data") or "")
                              for m in r.mensajes or []).split())
    return error or r.error or "no tipa"


def cosechar_instancias(sesion, env, lect: Lectura, f: Formal, maximo: int = 8,
                        limite: Optional[float] = None) -> list:
    """La pasada previa por los pasos, ANTES de decidir nada, para que todas las
    declaraciones —y el fichero final— lleven la misma base:

    · las instancias que piden sobre tipos abstractos (en el Teorema A, `IsCompact
      C` pide `TopologicalSpace PV`) se suponen en la base;
    · lo que no tipa por otra cosa se deja FUERA de lo que tienen delante los
      demás (`Formal.no_tipan`; sus objetos también, si no tipan): 20-11-2026, p8
      del Teorema A con Haiku no tipaba y los 17 pasos de detrás caían con él.

    Cada hecho de una razón, antes que su paso (el máximo de un paso lleva sus
    hechos). Devuelve las instancias supuestas."""
    nuevas, fuera = [], []
    for p in lect.pasos:
        if limite and time.time() > limite:
            break                           # `decidir` dirá «no se llegó a mirar»
        for pid in ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)] + [p.id]:
            if not (f.pasos.get(pid) and f.pasos[pid].prop):
                continue
            error, vueltas = _no_tipa(sesion, env, lect, f, pid), 0
            while error and vueltas < 3:    # un paso puede pedir más de una
                faltan = _instancias_que_faltan(error, f) if len(nuevas) < maximo else []
                if not faltan:
                    break
                for c in faltan:
                    _suponer_instancia(f, c)
                # ¿sigue tipando la base? (`Module R M` necesita `AddCommGroup M`
                # delante): si no, detrás de las de la persona; si tampoco, se
                # deshace y el paso queda fuera (la revisión adversarial, 21-11)
                if not _base_tipa(sesion, env, f):
                    antes = f.instancias_tarde
                    f.instancias_tarde = True
                    if antes or not _base_tipa(sesion, env, f):
                        f.instancias_tarde = antes
                        _deshacer_instancias(f, faltan)
                        break
                nuevas += faltan
                vueltas += 1
                error = _no_tipa(sesion, env, lect, f, pid)
            if error:
                f.no_tipan.append(pid)
                fuera.append(pid)
                if ".r" not in pid and f.pasos[pid].nuevas and _no_tipa(
                        sesion, env, lect, f, pid, con_prop=False):
                    f.objetos_fuera.append(pid)
    if fuera:
        f.avisos.append("No se pudo escribir en Lean lo que dice%s %s: se deja fuera de lo "
                        "que tienen delante los pasos siguientes, que se juzgan sin ello (y "
                        "ninguno puede salir «No se sigue» por esa falta)."
                        % ("n" if len(fuera) > 1 else "", ", ".join(fuera)))
    return nuevas


def reparar_cabecera(sesion, modulos: list, f: Formal, intentos: int = 6) -> tuple:
    """(env, módulos, motivo). Abre la cabecera y comprueba que la BASE COMÚN
    —nociones abstractas, variables, hipótesis y lo citado— tipa. Si un nombre
    no se conoce, añade el módulo que lo declara y vuelve a abrir. Si un nombre
    de la prueba es una palabra reservada, lo escapa (`«GL»`); si falta una
    instancia sobre un tipo abstracto (`MeasurableSpace PV`), la supone como una
    noción abstracta más. Las dos cosas, en los avisos de la formalización.
    Solo devuelve un `env` cuya base TIPÓ.

    POR QUÉ (20-11-2026): Haiku escribió la energía del Teorema A con `ENNReal`
    y no pidió su módulo; como la base va en todas las declaraciones, los 19
    pasos salieron «no se pudo escribir en Lean» por un solo import. En otra
    corrida llamó `GL` a un tipo, y `GL` es notación de Mathlib: lo mismo."""
    from nucleo.lean.nombres import modulo_de
    from nucleo.revisor.formal import base, escapar_nombre
    env, motivo = abrir_cabecera(sesion, modulos)
    escapados = set()
    for intento in range(intentos + 1):
        if env is None:
            return None, modulos, motivo
        prueba = Declaracion("base", "_nle_base", base(f), "True")
        r = sesion.comando(_cmd(prueba.texto("trivial")), env=env)
        if _limpia(r):
            return env, modulos, ""
        error = " ".join(" ".join(str((m or {}).get("data") or "")
                                  for m in r.mensajes or []).split())
        fallo = ("la base común de la prueba no se pudo escribir en Lean "
                 "(fallo nuestro, no de la prueba): %s" % error[:400])
        if intento == intentos:
            # antes salía del bucle con el `env` de la última vuelta SIN mirar si
            # su base tipaba: los pasos caían luego uno a uno por lo mismo
            return None, modulos, fallo
        reservados = [t for t in _RESERVADO.findall(error)
                      if _PARECE_NOMBRE.match(t) and t not in escapados]
        if reservados:
            for t in reservados:
                escapados.add(t)
                if escapar_nombre(f, t):
                    f.avisos.append("El nombre %s es una palabra reservada en Mathlib "
                                    "(notación o palabra clave): en Lean se escribió «%s»."
                                    % (t, t))
            continue                        # la misma cabecera: solo cambian los nombres
        # las universales, las pida quien las pida; las demás, solo si las pide
        # el enunciado mismo (no una cita: eso sería añadirle una hipótesis)
        instancias = (_instancias_que_faltan(error, f)
                      or _lo_que_presupone_el_enunciado(sesion, env, f))
        if instancias:
            for c in instancias:
                _suponer_instancia(f, c)
            continue                        # la misma cabecera: solo crece la base
        cualificados = _cualificar(f, _DESCONOCIDO.findall(error))
        if cualificados:
            nuevos = [m for m in modulos_que_existen([modulo_de(l) for l in cualificados])
                      if m not in modulos]
            if nuevos:
                modulos = modulos + nuevos
                env, motivo = abrir_cabecera(sesion, modulos)
            continue
        nuevos = modulos_que_existen([modulo_de(n) for n in _DESCONOCIDO.findall(error)])
        nuevos = [m for m in nuevos if m not in modulos]
        if not nuevos:
            if _supuestas(f) and not f.instancias_tarde:
                # las supuestas, detrás de las instancias de la persona (`Module R M`
                # necesita `AddCommGroup M` delante; la revisión adversarial, 21-11)
                f.instancias_tarde = True
                continue
            return None, modulos, fallo
        modulos = modulos + nuevos
        env, motivo = abrir_cabecera(sesion, modulos)
    return None, modulos, "la base común no se pudo comprobar"


def _en_un_first(tacticas) -> str:
    """`first | (t₁; done) | (t₂; done) …`. EL `done` NO SOBRA (20-11-2026):
    `first` se queda con la primera rama que no FALLA, aunque deje la meta
    abierta —`norm_num [*] at *` simplifica las hipótesis y «tiene éxito»—, y
    entonces el comando entero acababa en «unsolved goals» aunque `simp_all`,
    dos ramas más abajo, cerraba. Con `done`, una rama que no cierra falla."""
    # tras el `done`, la rama se nombra: si gana, su marca dice cuál fue, y no
    # hace falta volver a probarlas una a una para saberlo
    return "first\n" + "\n".join(
        "  | (%s; done; trace \"%s%d\")" % (t.replace("\n", "; "), _MARCA_GANA, k)
        for k, t in enumerate(tacticas))


def _ganadora(respuesta, tacticas) -> str:
    for m in respuesta.mensajes or []:
        txt = str((m or {}).get("data") or "").strip()
        if txt.startswith(_MARCA_GANA):
            try:
                return tacticas[int(txt[len(_MARCA_GANA):].split()[0])]
            except (ValueError, IndexError):
                return ""
    return ""


def _prueba(sesion, env, decl: Declaracion, tacticas) -> tuple:
    """(táctica que cerró, respuesta) o ("", None).

    TODAS DE UNA VEZ, Y LUEGO LA GANADORA: casi todos los intentos fallan, y
    con un `first | … | …` cada fallo cuesta un comando en vez de uno por
    táctica. Solo si cierra se busca cuál fue, en orden. Las búsquedas
    (`exact?`) van aparte: lo que cuenta de ellas es lo que encontraron."""
    tacticas = list(tacticas)
    busquedas = [t for t in tacticas if t in ("exact?",)]
    simples = [t for t in tacticas if t not in busquedas]
    # LAS ARRIESGADAS, APARTE (20-11-2026): con una hipótesis como
    # `Δ = S Γ Ω`, la familia de `simp` entra en bucle y su excepción de
    # recursión tumba el `first` ENTERO; entonces se probaban las veinticinco
    # una a una, también con cada paso anterior: 17 minutos para el Teorema A
    # de Haiku. Las seguras van juntas; las arriesgadas, pocas, una a una.
    seguras = [t for t in simples if t not in _ARRIESGADAS]
    arriesgadas = [t for t in simples if t in _ARRIESGADAS]
    if len(seguras) > 2:
        r = sesion.comando(_cmd(decl.texto(_en_un_first(seguras))), env=env)
        error = " ".join(" ".join(str((m or {}).get("data") or "")
                                  for m in r.mensajes or []).split())
        if _limpia(r):
            ganadora = _ganadora(r, seguras)
            if ganadora:
                return ganadora, r              # la rama que ganó se nombró sola
            orden, caida = seguras, False       # sin marca: cuál, en orden
        elif _EXCEPCION_DE_EJECUCION.search(error):
            orden, caida = seguras + arriesgadas, True   # una tumbó el `first`
        else:
            orden, caida = arriesgadas, False   # las seguras fallaron todas
    else:
        orden, caida = seguras + arriesgadas, False
    for t in orden + busquedas:
        latidos = (_LATIDOS_PROPIOS.get(t) or
                   (LATIDOS_EN_CAIDA if caida and t not in _ARRIESGADAS else
                    LATIDOS_ARRIESGADAS if t in _ARRIESGADAS else None))
        r = sesion.comando(_cmd(decl.texto(t), latidos), env=env)
        if _limpia(r):
            if t in ("exact?",):
                from nucleo.lean.cascada_sesion import sugerencia_de
                s = sugerencia_de(r.mensajes, t)
                if not s:
                    continue
                t = s
            return t, r
    return "", None


#: tope de candidatos por declaración: con 3 variables, la rejilla entera
MAX_CANDIDATOS = 120
_ENTEROS = ["-2", "-1", "0", "1", "2", "3"]


#: cada rama con su `done` (21-11-2026, el banco de verdad): `norm_num` reescribía
#: `Odd 3` sin cerrarlo, «tenía éxito», y `first` no probaba las ramas de detrás
_PRUEBA_CERRADA = ("first | (norm_num; done) | decide | (simp; done) | "
                   "(norm_num [Int.odd_iff, Int.even_iff, Nat.odd_iff, Nat.even_iff]; done)")


def piezas_entre_existenciales(meta: str) -> list:
    """Para cada nombre de `existenciales_con_cota` (en el mismo orden), cuántas
    piezas de conjunción hay que probar DETRÁS de su valor antes de llegar al
    siguiente `∃` de primer nivel: `∃ a b, Odd a ∧ Odd b ∧ ∃ k, …` → [0, 2, 0].

    POR QUÉ (21-11-2026, el banco de verdad): tras los valores de a y b la meta es
    `Odd 1 ∧ Odd 3 ∧ ∃ k, …`, y `refine ⟨0, ?_⟩` chocaba con la conjunción: el
    contraejemplo bueno (a = 1, b = 3, k = 0) no se certificaba."""
    meta = (meta or "").split("⊢", 1)[-1]
    grupos, prof, i = [], 0, 0
    while i < len(meta):
        ch = meta[i]
        if ch in "([{⟨":
            prof += 1
        elif ch in ")]}⟩":
            prof -= 1
        elif ch == "∃" and prof == 0:
            fin, p = i + 1, 0
            while fin < len(meta) and not (meta[fin] == "," and p == 0):
                p += meta[fin] in "([{⟨"
                p -= meta[fin] in ")]}⟩"
                fin += 1
            grupo = meta[i + 1:fin].replace("(", " ").replace(")", " ")
            partes = re.split(r"\s*(?::|<|>|≤|≥|∈|∉|≠|⊆)\s*", grupo, maxsplit=1)
            n = len([t for t in partes[0].split() if re.match(r"^[^\W\d][\w'₀-₉]*$", t)])
            grupos.append((i, fin, n))
            i = fin
        i += 1
    out = []
    for k, (_ini, fin, n) in enumerate(grupos):
        piezas = 0
        if k + 1 < len(grupos):
            p = 0
            for ch in meta[fin + 1:grupos[k + 1][0]]:
                p += ch in "([{⟨"
                p -= ch in ")]}⟩"
                piezas += ch == "∧" and p == 0
        out += [0] * (n - 1) + [piezas] if n else []
    return out


def tactica_de_negacion(valores: list, cotas: Optional[list] = None,
                        piezas: Optional[list] = None) -> str:
    """La prueba de `¬ (type_of% @decl)` con esos valores, en el orden de los
    `∃` que deja `push_neg`: Lean normaliza la negación (también la de un paso
    que dice «para todo a, b…») y cada valor entra con `refine ⟨v, ?_⟩`.

    LAS COTAS (sonda del 20-11): `push_neg` escribe `∃ x < 1, …`, que es
    `∃ x, x < 1 ∧ …`; detrás del valor de `x` va la PRUEBA de `x < 1`, no el
    valor siguiente (con `use` en bloque, Lean rechazaba el candidato bueno).
    El resto lo ven `norm_num` o `decide` sobre números concretos."""
    cotas = cotas or [False] * len(valores)
    piezas = piezas if piezas and len(piezas) == len(valores) else [0] * len(valores)
    lineas = ["push_neg"]
    for v, acotado, n in zip(valores, cotas, piezas):
        lineas.append("refine ⟨%s, ?_⟩" % v)
        if acotado:
            lineas.append("refine ⟨by %s, ?_⟩" % _PRUEBA_CERRADA)
        # las piezas de conjunción que hay antes del siguiente `∃`
        lineas += ["refine ⟨by %s, ?_⟩" % _PRUEBA_CERRADA] * n
    lineas.append("all_goals %s" % _PRUEBA_CERRADA)
    return "\n".join(lineas)


def _texto_de_negacion(decl: Declaracion, valores: list, nombre: str,
                       cotas: Optional[list] = None, piezas: Optional[list] = None) -> str:
    return ("theorem %s : ¬ (type_of%% @%s) := by\n  %s"
            % (nombre, decl.nombre,
               tactica_de_negacion(valores, cotas, piezas).replace("\n", "\n  ")))


def existenciales_con_cota(meta: str) -> list:
    """[(nombre, acotado)] de los `∃` de PRIMER NIVEL de la meta, en orden.
    Los que van dentro de un paréntesis —una hipótesis citada «(∃ k, n = 2k)»—
    no son variables del contraejemplo y no se cuentan. `acotado`: el grupo
    lleva su condición en el ligador (`∃ x < 1`, `∃ a b > 0`, `∃ x ∈ S`)."""
    meta = (meta or "").split("⊢", 1)[-1]
    out, prof, i = [], 0, 0
    while i < len(meta):
        ch = meta[i]
        if ch in "([{⟨":
            prof += 1
        elif ch in ")]}⟩":
            prof -= 1
        elif ch == "∃" and prof == 0:
            fin, p = i + 1, 0
            while fin < len(meta) and not (meta[fin] == "," and p == 0):
                p += meta[fin] in "([{⟨"
                p -= meta[fin] in ")]}⟩"
                fin += 1
            grupo = meta[i + 1:fin].replace("(", " ").replace(")", " ")
            partes = re.split(r"\s*(?::|<|>|≤|≥|∈|∉|≠|⊆)\s*", grupo, maxsplit=1)
            # `∃ (x : ℝ)` lleva tipo, no cota
            acotado = len(partes) > 1 and not re.search(r"^\s*[^:]*:(?!=)", grupo)
            out += [(t, acotado) for t in partes[0].split()
                    if re.match(r"^[^\W\d][\w'₀-₉]*$", t)]
            i = fin
        i += 1
    return out


def existenciales(meta: str) -> list:
    return [n for n, _ in existenciales_con_cota(meta)]


def candidatos(decl: Declaracion, nombres: list):
    """Valores para los `∃` de la negación, respetando los convenios de Lean.
    Las variables de la declaración, según su tipo; las que el paso liga por
    dentro («para todo a, b…»), con enteros pequeños."""
    if not nombres or len(nombres) > 3:
        return
    conv = convenios(decl)
    if conv["no_buscar"]:
        return
    tipo_de = {b.nombre: b.tipo.strip() for b in decl.variables()}
    listas = []
    for n in nombres:
        clase = _TIPO.get(tipo_de.get(n, ""))
        vals = list(_REJILLA[clase]) if clase else list(_ENTEROS)
        if conv["solo_positivos"]:
            vals = [x for x in vals if not x.startswith("-") and x != "0"]
        elif conv["sin_cero"]:
            vals = [x for x in vals if x != "0"]
        listas.append(vals)
    for k, combo in enumerate(itertools.product(*listas)):
        if k >= MAX_CANDIDATOS:
            return
        yield list(combo)


def _de_plausible(sesion, env, decl: Declaracion, nombres: list) -> list:
    """Lo que `plausible` propone (solo si todo es ℕ o ℤ), en el orden de los
    `∃`; sin certificar."""
    vs = decl.variables()
    if not vs or any(_TIPO.get(b.tipo.strip()) not in ("entero", "natural") for b in vs):
        return []
    r = sesion.comando(_cmd("example : type_of%% @%s := by plausible" % decl.nombre), env=env)
    texto = "\n".join(str((m or {}).get("data") or "") for m in r.mensajes or [])
    if "Found a counter-example" not in texto:
        return []
    vistos = dict(_CONTRAEJEMPLO.findall(texto))
    return [[vistos[n] for n in nombres]] if all(n in vistos for n in nombres) else []


#: LOS CONVENIOS, LEÍDOS DE LO QUE LEAN ELABORÓ (21-11-2026, el equipo rojo): el
#: texto no basta. En `∀ k ∈ Finset.range 3, … k - 1` nada dice «ℕ», pero la resta
#: es la de ℕ; en `x ^ (1/2)` el `1/2` es división ENTERA (vale 0). Las constantes
#: del enunciado ya elaborado sí lo dicen: `instSubNat`, `Nat.instDiv`, `zpow`…
_CONSTANTES_DE = ("#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
                  "  match (← Lean.getEnv).find? `%s with\n"
                  "  | some ci => Lean.logInfo m!\"NLE-CONST {ci.type.getUsedConstants.toList}\"\n"
                  "  | none => Lean.logInfo \"NLE-CONST []\"\n")
_RESTA_TRUNCADA = frozenset({"instSubNat", "Nat.sub", "NNReal", "ENNReal", "ENat", "PNat"})
_DIVISION_ENTERA = frozenset({"Nat.instDiv", "Nat.div", "Int.instDivInt", "Int.div",
                              "Int.ediv", "Int.instDiv", "Nat.instMod", "Nat.mod",
                              "Int.instModInt", "Int.instMod", "Int.emod"})
#: sin distinguir mayúsculas: la potencia entera es `DivInvMonoid.toZPow` (medido en
#: Lean real, 21-11-2026: con «zpow» en minúsculas se colaba x = 0, n = −1)
_VALOR_DE_CONVENIO = re.compile(
    r"(?:^|\.)(?:log|logb|sqrt|rpow|cpow|zpow|arcsin|arccos|tsum|integral|deriv|fderiv|"
    r"toNat|pred|sInf|sSup|iInf|iSup)$|zpow|rpow|cpow|^DivInvMonoid\.Pow$|^Real\.instPow$|"
    r"^NNReal\.instPow$|^Complex\.instPow$", re.IGNORECASE)
ARITMETICA = ("resta truncada", "división entera")


def constantes_del_enunciado(sesion, env, nombre: str) -> list:
    """Las constantes del ENUNCIADO de `nombre` (ya declarado en `env`), como
    Lean lo elaboró: con los tipos y las instancias que infirió."""
    r = sesion.comando(_CONSTANTES_DE % nombre, env=env)
    for m in r.mensajes or []:
        t = str((m or {}).get("data") or "").strip()
        if t.startswith("NLE-CONST"):
            return [x.strip() for x in t[len("NLE-CONST"):].strip().strip("[]").split(",")
                    if x.strip()]
    return []


def riesgos_de_convenio(constantes) -> list:
    """Lo que en Lean tiene un valor por convenio donde las matemáticas no lo tienen:
    «resta truncada» (ℕ, ℝ≥0…), «división entera» y «valores por convenio» (log 0,
    √ de un negativo, 0⁻¹ con exponente entero, rpow, ∑' y ∫ que no convergen…)."""
    cs = set(constantes or ())
    out = []
    if "HSub.hSub" in cs and cs & _RESTA_TRUNCADA:
        out.append("resta truncada")
    if cs & _DIVISION_ENTERA:
        out.append("división entera")
    if any(_VALOR_DE_CONVENIO.search(c) for c in cs):
        out.append("valores por convenio")
    return out


def buscar_contraejemplo(sesion, env, decl: Declaracion) -> tuple:
    """(valores {nombre: valor}, táctica de la negación) o ({}, "").

    Declara el paso con `sorry` en un entorno propio, pide a Lean la negación
    empujada (`push_neg`) para saber qué `∃` hay que llenar, y prueba
    candidatos: los de `plausible` primero, luego la rejilla.

    LOS CONVENIOS, ANTES DE CUALQUIER BÚSQUEDA (21-11-2026, el banco de verdad):
    la guarda estaba solo en la rejilla, y `plausible` propuso n = 0 para
    `n - 1 + 1 = n` en ℕ: «no se sigue» y «el enunciado es falso», certificados,
    por la resta truncada de Lean. Ahora no se busca nada si los convenios lo
    impiden, y lo que proponga `plausible` pasa el mismo filtro que la rejilla."""
    conv = convenios(decl)
    if conv["no_buscar"]:
        return {}, ""
    r = sesion.comando(_cmd(decl.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return {}, ""
    env_d = r.env
    # lo que Lean elaboró, no lo que dice el texto: un convenio en cualquier sitio
    # del enunciado (también inferido) y no se busca nada
    if riesgos_de_convenio(constantes_del_enunciado(sesion, env_d, decl.nombre)):
        return {}, ""
    m = sesion.comando(_cmd("example : ¬ (type_of%% @%s) := by\n  push_neg\n  sorry"
                            % decl.nombre), env=env_d)
    metas = [s.get("goal", "") for s in (m.sorries or m.crudo.get("sorries") or [])]
    ligados = existenciales_con_cota(metas[0]) if metas else []
    nombres, cotas = [n for n, _ in ligados], [a for _, a in ligados]
    piezas = piezas_entre_existenciales(metas[0]) if metas else []
    if not nombres:
        return {}, ""
    for valores in _de_plausible(sesion, env_d, decl, nombres) + list(candidatos(decl, nombres)):
        if (conv["solo_positivos"] and any(v.startswith("-") or v == "0" for v in valores)) or \
                (conv["sin_cero"] and "0" in valores):
            continue                        # el valor que fabrica el convenio
        c = sesion.comando(_cmd(_texto_de_negacion(decl, valores, "_nle_prueba", cotas,
                                                   piezas)), env=env_d)
        if _limpia(c):
            return dict(zip(nombres, valores)), tactica_de_negacion(valores, cotas, piezas)
    return {}, ""


def _dentro_de_absurdo(lect: Lectura, id_: str) -> bool:
    por_id = {p.id: p for p in lect.pasos}
    p = por_id.get(id_.partition(".r")[0])
    x, vistos = (p.dentro_de if p else ""), set()
    while x and x in por_id and x not in vistos:
        vistos.add(x)
        if por_id[x].clase == "supone" and por_id[x].subclase == "absurdo":
            return True
        x = por_id[x].dentro_de
    return False


def _nombra(termino: str, nombre: str) -> bool:
    return bool(re.search(r"(?<![\w.'])%s(?![\w'])" % re.escape(nombre), termino or ""))


def _por_la_biblioteca(id_: str, d: Declaracion, tactica: str, citados: set) -> Decision:
    """Un cierre que encontró una búsqueda. SI EL TÉRMINO USA LO QUE EL PASO
    TIENE DELANTE —«exact even_iff_two_dvd.mp h1»—, el paso se sigue de eso más
    un lema de Mathlib: cuenta. Si no usa nada —el «es evidente» que `exact?`
    cierra con el teorema entero—, es cierto, pero la razón no se comprobó.
    `aesop` no dice qué usó: no cuenta."""
    usados = [b for b in d.binders if b.rol not in ("var", "objeto")
              and _nombra(tactica, b.nombre)]
    if not usados:
        return Decision(id=id_, estado="cierto_biblioteca", tactica=tactica,
                        declaracion=asdict(d))
    extra = [b.ref for b in usados if b.rol in ("citado", "razon") and b.ref not in citados]
    if extra:
        return Decision(id=id_, estado="se_sigue_usando", tactica=tactica, extra=extra,
                        declaracion=asdict(d))
    return Decision(id=id_, estado="se_sigue_con_lema", tactica=tactica,
                    declaracion=asdict(d))


#: con nociones abstractas, encadenar lo citado: el Teorema A del paper modelo
#: (20-11-2026) necesitaba aplicar la Prop. 4.1 a los Lemas
#: 2.1 y 2.2 (profundidad > 6, la de `solve_by_elim` por defecto) y separar las
#: conjunciones de las hipótesis
_ELIM = "solve_by_elim (maxDepth := 12)"
LOGICA = (_ELIM,
          "casesm* _ ∧ _\n" + _ELIM,
          # `<;>` y no `all_goals`: `all_goals` RECUPERA los errores (los anota y
          # sigue), así que dentro de un `first` una rama que no cierra no falla, y
          # tapaba a las de detrás (p9 del Teorema A, 20-11-2026)
          "casesm* _ ∧ _\n(repeat' apply And.intro) <;> " + _ELIM,
          # `aesop` con las citas partidas: con sus `try`, si no hay nada que
          # partir es `aesop` sin más (y un solo intento caro por paso, no dos)
          PARTIR)


def locales_para(d: Declaracion) -> tuple:
    """Las tácticas LOCALES para esta declaración.

    CON NOCIONES ABSTRACTAS, LA LÓGICA ES LOCAL (20-11-2026): Mathlib no sabe
    nada de un predicado sin definición, así que lo que encuentren `aesop` o
    `solve_by_elim` sale de las hipótesis —lo citado, los pasos anteriores— y
    de la lógica, no de la biblioteca. Y una igualdad que se contiene a sí
    misma («Γ = S Γ Ω») hace entrar a `simp` en bucle: se prueba a
    reescribir con ella, en los dos sentidos, y después a encadenar."""
    if not any(b.rol == "abstracto" for b in d.binders):
        return LOCALES
    igualdades = [b.nombre for b in d.binders
                  if b.rol not in ("var", "objeto", "abstracto") and " = " in b.tipo
                  and "∀" not in b.tipo and "∃" not in b.tipo][:4]
    reescrituras = tuple("rw [%s%s]\ncasesm* _ ∧ _\n%s" % (s, h, _ELIM)
                         for h in igualdades for s in ("", "← "))
    return LOCALES + LOGICA + reescrituras


def decidir_afirmacion(sesion, env, lect: Lectura, f: Formal, id_: str,
                       decl0: Optional[Declaracion] = None,
                       decl_max: Optional[Declaracion] = None,
                       mirar_vacuidad: bool = True, refutar: bool = True) -> Decision:
    """El orden del docstring, para una afirmación (o un hecho «pX.rK», o el
    pegamento si se pasan sus declaraciones). Sin `refutar`, lo que no se deduce
    queda «no decidido» sin buscar contraejemplo (el cierre de un caso: su
    proposición la eligió el revisor, no la persona)."""
    d0 = decl0 or declaracion(lect, f, id_, "citado")
    dm = decl_max or declaracion(lect, f, id_, "maximo")
    r = sesion.comando(_cmd(d0.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return Decision(id=id_, estado="no_formalizado", declaracion=asdict(d0),
                        error=(r.error or r.clase))
    # el pegamento, la base y el paso de una inducción y el cierre de un caso:
    # cierres de la estructura
    es_pegamento = id_ in ("pegamento", "induccion_base", "induccion_paso") \
        or id_.startswith(("cierre:", "contradiccion:"))
    locales = locales_para(d0)
    citados = {b.ref for b in d0.binders if b.rol in ("citado", "razon")}
    extras = [b.ref for b in reversed(dm.binders)
              if b.rol in ("citado", "razon") and b.ref not in citados][:MAX_EXTRAS]
    # PRIMERO CON TODO LO ANTERIOR (el máximo contiene a lo citado): si así no
    # cierra, con lo citado tampoco, y se ahorra la pasada entera. Solo si
    # cierra se mira si bastaba lo citado y, si no, qué paso hacía falta.
    tm = ""
    if not es_pegamento and extras:
        tm, _ = _prueba(sesion, env, dm, REPETICION + locales_para(dm))
    if tm or es_pegamento or not extras:
        # la repetición va delante, en el mismo `first`: si gana ella, «trivial»
        t, _ = _prueba(sesion, env, d0, REPETICION + locales)
        if t:
            trivial = t in REPETICION and not es_pegamento
            return Decision(id=id_, estado="trivial" if trivial else "se_sigue",
                            tactica=t, declaracion=asdict(d0))
    if not es_pegamento and extras:
        if tm:
            for e in extras:
                de = declaracion(lect, f, id_, "citado", (e,))
                # la proposición de lo que se decide (un «obtiene» la lleva como `∃ k, P`;
                # sin esto, `k` quedaba suelto y ningún paso solo bastaba; code-review)
                de.prop = d0.prop
                t, _ = _prueba(sesion, env, de, locales)
                if t:
                    return Decision(id=id_, estado="se_sigue_usando", tactica=t, extra=[e],
                                    declaracion=asdict(de))
            todos = [b.ref for b in dm.binders
                     if b.rol in ("citado", "razon") and b.ref not in citados]
            return Decision(id=id_, estado="se_sigue_usando", tactica=tm, extra=todos,
                            declaracion=asdict(dm),
                            nota="Se sigue con todos los pasos anteriores juntos, pero no "
                                 "con ninguno de ellos solo añadido a lo que citas.")
    absurdo = _dentro_de_absurdo(lect, id_)
    if not absurdo and mirar_vacuidad:
        dv = Declaracion(id=id_, nombre=dm.nombre + "_vacuo", binders=dm.binders,
                         prop="False", contexto="maximo")
        t, _ = _prueba(sesion, env, dv, VACUIDAD)
        if t:
            return Decision(id=id_, estado="vacuo", tactica=t, declaracion=asdict(dv),
                            nota="Lo que este paso tiene delante se contradice: cualquier "
                                 "cosa se sigue de ahí, así que no cuenta.")
    # sobre nociones abstractas la biblioteca no sabe nada: `aesop` y
    # `solve_by_elim` ya se probaron como locales
    abstracto = any(b.rol == "abstracto" for b in d0.binders)
    for d in (() if abstracto else (d0, dm)):
        t, _ = _prueba(sesion, env, d, BIBLIOTECA)
        if t:
            return _por_la_biblioteca(id_, d, t, citados)
    if any(b.rol == "abstracto" for b in dm.binders):
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="Este paso habla de nociones que Mathlib no tiene y que "
                             "aquí son abstractas: Lean comprueba si se sigue de lo "
                             "anterior y de lo citado, pero no puede buscar "
                             "contraejemplos. No quiere decir que el paso esté mal.")
    if absurdo:
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="Dentro de una reducción al absurdo lo que el paso tiene delante "
                             "se contradice a propósito: Lean no puede dar contraejemplos ahí.")
    if not refutar:
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota=("Lean no dedujo una contradicción de lo que la reducción al "
                              "absurdo tiene delante al acabar"
                              if id_.startswith("contradiccion:") else
                              "Lean no dedujo que este caso llegue a lo que dan todos los "
                              "casos con lo que el caso tiene delante")
                        + "; aquí no se buscan contraejemplos. No quiere decir que esté mal.")
    faltan = excluidos_delante(lect, f, id_)
    if faltan:
        # sin lo que no tipó, un contraejemplo de lo que queda no prueba nada:
        # lo que falta podría descartarlo (y «No se sigue» sería mentira)
        return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0),
                        nota="Lo que dice%s %s no se pudo escribir en Lean y este paso se "
                             "juzgó sin ello: Lean no lo dedujo de lo que queda, y sin eso "
                             "delante no se buscan contraejemplos. No quiere decir que el "
                             "paso esté mal." % ("n" if len(faltan) > 1 else "",
                                                 ", ".join(faltan)))
    for d, estado in ((dm, "no_se_sigue"), (d0, "no_se_sigue_de_lo_citado")):
        if estado == "no_se_sigue_de_lo_citado" and d.binders == dm.binders:
            break
        valores, tac = buscar_contraejemplo(sesion, env, d)
        if valores:
            return Decision(id=id_, estado=estado, declaracion=asdict(d), testigo=valores,
                            falla=tac, falla_contexto=d.contexto)
    nota = ("Lean intentó deducirlo de lo que tiene delante con sus tácticas automáticas "
            "(%s) y buscó un contraejemplo, sin encontrar ninguno. No quiere decir que el "
            "paso esté mal." % ", ".join(LOCALES[:6]))
    if convenios(dm)["no_buscar"]:
        nota += (" Ojo: con división entera, resta en ℕ, derivadas, series o integrales no "
                 "se buscan contraejemplos, porque Lean define esos valores por convenio.")
    return Decision(id=id_, estado="no_decidido", declaracion=asdict(d0), nota=nota)


def _vacuidad_global(sesion, env, lect: Lectura, f: Formal) -> bool:
    """¿Se contradice TODO lo que la prueba afirma junto (las hipótesis, los
    pasos de primer nivel y los hechos de sus razones)? Si no, ningún paso de
    una prueba sin bloques tiene delante algo contradictorio: lo que cada uno
    tiene delante es una parte de eso. Una sola comprobación en vez de una por
    paso (20-11-2026)."""
    from nucleo.revisor.formal import Binder
    bs = list(pegamento(lect, f).binders)
    for p in lect.pasos:
        for i in range(1, len(p.hechos) + 1):
            hid = "%s.r%d" % (p.id, i)
            if f.pasos.get(hid) and f.pasos[hid].prop and hid not in f.no_tipan:
                bs.append(Binder(lean_id(hid, "c_"), f.pasos[hid].prop, "razon", hid))
    dv = Declaracion(id="todo", nombre="todo_vacuo", binders=bs, prop="False")
    r = sesion.comando(_cmd(dv.texto("sorry")), env=env)
    if r.env is None or r.clase == "error":
        return True                       # no se pudo mirar: se mira paso a paso
    t, _ = _prueba(sesion, env, dv, VACUIDAD)
    return bool(t)


def decidir(sesion, env, lect: Lectura, f: Formal, limite: Optional[float] = None) -> dict:
    """id → Decision para cada paso, cada hecho y el pegamento. `limite`: el
    instante (time.time()) tras el cual lo que queda dice «no se llegó a mirar»;
    sin él, `TIEMPO_MAXIMO_POR_PRUEBA` desde ahora."""
    out = {}
    limite = limite or (time.time() + TIEMPO_MAXIMO_POR_PRUEBA)
    agotado = ("Se acabó el tiempo de la revisión (%d min) antes de llegar a este "
               "paso: no se llegó a mirar." % (TIEMPO_MAXIMO_POR_PRUEBA // 60))
    con_bloques = any(p.clase == "supone" for p in lect.pasos)
    vacuidad = con_bloques or _vacuidad_global(sesion, env, lect, f)
    for p in lect.pasos:
        if time.time() > limite:
            for x in [p.id] + ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]:
                out[x] = Decision(id=x, estado="no_se_miro", nota=agotado)
            continue
        for i in range(1, len(p.hechos) + 1):
            hid = "%s.r%d" % (p.id, i)
            if hid in f.pasos:
                out[hid] = decidir_afirmacion(sesion, env, lect, f, hid,
                                              mirar_vacuidad=vacuidad)
        if p.clase == "supone":
            out[p.id] = Decision(id=p.id, estado="supuesto")
        elif p.clase == "define" or (p.clase == "sea" and _es_universal(f)):
            out[p.id] = Decision(id=p.id, estado="objeto")
        elif p.clase == "sea":
            # «elige un compacto C con ΔC = Ω» dentro de una prueba que no es de
            # un «para todo»: se afirma que existe, y eso se juzga (20-11-2026)
            out[p.id] = _decidir_obtiene(sesion, env, lect, f, p.id)
        elif p.clase == "obtiene":
            out[p.id] = _decidir_obtiene(sesion, env, lect, f, p.id)
        elif p.id in f.pasos:
            out[p.id] = decidir_afirmacion(sesion, env, lect, f, p.id,
                                           mirar_vacuidad=vacuidad)
    # LA INDUCCIÓN (21-11-2026, el banco de verdad): la base, C(0), y el paso,
    # C(n+1) desde C(n), se deciden como un pegamento; que encajen, la composición
    from nucleo.revisor.formal import declaraciones_de_induccion, induccion
    ind = induccion(lect, f)
    for d in (declaraciones_de_induccion(lect, f, ind) if ind else ()):
        if time.time() > limite:
            out[d.id] = Decision(id=d.id, estado="no_se_miro", nota=agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=vacuidad)
    # LOS CASOS QUE NO ACABAN EN LO MISMO (21-11-2026, Haiku de punta a punta): que
    # cada uno llegue a lo que da su reparto se decide como un pegamento, sin refutar
    from nucleo.revisor.formal import declaraciones_de_absurdos, declaraciones_de_casos
    for d in declaraciones_de_casos(lect, f):
        if time.time() > limite:
            out[d.id] = Decision(id=d.id, estado="no_se_miro", nota=agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=vacuidad, refutar=False)
    # y las reducciones al absurdo que no acaban en `False`: que lleguen a una
    # contradicción. Sin mirar la vacuidad: que se contradiga es lo que se busca
    for d in declaraciones_de_absurdos(lect, f):
        if time.time() > limite:
            out[d.id] = Decision(id=d.id, estado="no_se_miro", nota=agotado)
        else:
            out[d.id] = decidir_afirmacion(sesion, env, lect, f, d.id, d, d,
                                           mirar_vacuidad=False, refutar=False)
    pg = pegamento(lect, f)
    pg_max = Declaracion(id="pegamento", nombre="pegamento_max", binders=pg.binders,
                         prop=pg.prop, contexto="maximo")
    if time.time() > limite:
        out["pegamento"] = Decision(id="pegamento", estado="no_se_miro", nota=agotado)
    else:
        out["pegamento"] = decidir_afirmacion(sesion, env, lect, f, "pegamento", pg,
                                              pg_max, mirar_vacuidad=vacuidad)
    # `propagar` va DESPUÉS del compilado final (texto._revisar_con_lean), solo desde
    # las refutaciones certificadas: aquí aún no lo está ninguna
    return out


def _decidir_obtiene(sesion, env, lect, f, id_) -> Decision:
    """«Sea k con n = 2k» se juzga como `∃ k, n = 2 * k` con lo que cita."""
    pf = f.pasos[id_]
    if not pf.nuevas:
        clase = next((p.clase for p in lect.pasos if p.id == id_), "")
        if clase == "obtiene" and (pf.prop or "").strip():
            # NADA NUEVO QUE OBTENER (21-11-2026): sus letras ya existían —el «mismo k»,
            # `formal._mismos_objetos`—, y lo que dice es una afirmación sobre ellas
            return decidir_afirmacion(sesion, env, lect, f, id_)
        return Decision(id=id_, estado="objeto")
    d0 = declaracion(lect, f, id_, "citado")
    ligado = " ".join("(%s : %s)" % (v.nombre, v.tipo) for v in pf.nuevas)
    d0.prop = "∃ %s, %s" % (ligado, pf.prop)
    dm = declaracion(lect, f, id_, "maximo")
    dm.prop = d0.prop
    return decidir_afirmacion(sesion, env, lect, f, id_, d0, dm)


def propagar(lect: Lectura, decisiones: dict, solo_certificados: bool = False) -> None:
    """Un paso que se sigue de uno que no se sigue: ↳ (por las flechas «usa»). Con
    `solo_certificados`, solo desde las refutaciones que confirmó el compilado."""
    malos = {k for k, d in decisiones.items() if d.estado == "no_se_sigue"
             and (d.certificado or not solo_certificados)}
    if not malos:
        return
    usa_de = {p.id: set(p.usa) for p in lect.pasos} if lect is not None else {}
    cambio = True
    while cambio:
        cambio = False
        for k, d in decisiones.items():
            if d.estado not in BIEN + ("cierto_biblioteca", "trivial") or not d.declaracion:
                continue
            usados = {b["ref"] for b in d.declaracion["binders"]
                      if b["rol"] in ("citado", "razon")}
            # la propiedad de un objeto de un «obtiene» que no se sigue, si el
            # paso habla de ese objeto (todo paso de detrás la lleva delante: sin
            # mirar si la nombra, «↳» saldría en todos; la revisión adversarial)
            from nucleo.revisor.formal import menciona
            prop = d.declaracion.get("prop") or ""
            usados |= {b["ref"] for b in d.declaracion["binders"]
                       if b["rol"] == "objeto" and b["ref"] in malos
                       and menciona(prop, b["nombre"])}
            # la propiedad de un «obtiene» sin objetos nuevos (el «mismo k»): no hay
            # objeto que seguir; cuenta si el paso lo cita (lo que dijo que usaba)
            usados |= {b["ref"] for b in d.declaracion["binders"]
                       if b["rol"] == "prop_objeto" and b["ref"] in malos
                       and b["ref"] in usa_de.get(k.partition(".r")[0], ())}
            origen = sorted(usados & malos)
            if origen:
                d.nota = ("Se sigue de %s, que no se sigue: este paso vale solo si aquel "
                          "fuera cierto." % ", ".join(origen))
                d.estado = "depende_de_falso"
                malos.add(k)
                cambio = True


# ═══════════════════════════════════════════════════════════════════════════
# EL FICHERO QUE DICTAMINA
# ═══════════════════════════════════════════════════════════════════════════
def _decl(d: dict) -> Declaracion:
    from nucleo.revisor.formal import Binder
    return Declaracion(id=d["id"], nombre=d["nombre"], prop=d["prop"],
                       contexto=d.get("contexto", ""),
                       binders=[Binder(**b) for b in d["binders"]])


def _args(decl: Declaracion) -> str:
    """Los argumentos con que la composición aplica una declaración."""
    out = []
    for b in decl.binders:
        if b.rol in ("citado", "razon"):
            out.append(lean_id(b.ref, "s_"))
        else:
            out.append(b.nombre)
    return " ".join(out)


def _es_universal(f: Formal) -> bool:
    """¿El enunciado es un «para todo»? Entonces un «sea x» es su variable."""
    return (f.conclusion or "").lstrip().startswith("∀")


def composicion(lect: Lectura, f: Formal, decisiones: dict) -> tuple:
    """(texto del teorema compuesto, motivo si no se puede componer).

    Una plantilla, sin automatización: `have` por paso, `obtain` por objeto
    obtenido, un bloque de absurdo como `fun a => …` y, al final, el pegamento.
    Lo que no es lineal (casos, inducción) no se compone todavía, y se dice."""
    from nucleo.revisor.formal import (es_contradiccion, induccion, ref_de_casos,
                                       resultados_de_casos)
    resultados = resultados_de_casos(lect, f)
    ind = induccion(lect, f)
    if any(p.subclase == "induccion" for p in lect.pasos) and not ind:
        return "", ("la inducción no está en la forma que se sabe componer —una sola, sobre "
                    "la única variable natural, con la conclusión como hipótesis de "
                    "inducción y sin hipótesis sobre esa variable—: que los pasos encajen "
                    "no se comprueba")
    if any(p.clase == "casos" and p.id not in resultados for p in lect.pasos):
        return "", ("un reparto en casos no está bien formado —no hay un caso por disyunto, "
                    "o los casos no acaban en lo mismo—: que encajen no se comprueba")
    if any(p.clase == "sea" for p in lect.pasos) and _es_universal(f):
        return "", ("la prueba introduce objetos con «sea» en un enunciado «para todo»: "
                    "la composición no se comprueba todavía")
    lineas = []

    def _bloque(dentro: str, sangria: str) -> None:
        for p in lect.pasos:
            if p.dentro_de != dentro:
                continue
            for i in range(1, len(p.hechos) + 1):
                hid = "%s.r%d" % (p.id, i)
                if hid in decisiones and decisiones[hid].declaracion:
                    d = _decl(decisiones[hid].declaracion)
                    lineas.append("%shave %s : %s := %s %s" % (
                        sangria, lean_id(hid, "s_"), d.prop, d.nombre, _args(d)))
            dec = decisiones.get(p.id)
            if p.clase == "supone" and p.subclase == "caso":
                continue                    # cada caso va dentro de su reparto (abajo)
            if p.clase in ("afirma", "casos") and dec and dec.declaracion:
                d = _decl(dec.declaracion)
                lineas.append("%shave %s : %s := %s %s" % (
                    sangria, lean_id(p.id, "s_"), d.prop, d.nombre, _args(d)))
            if p.clase == "casos":
                # EL REPARTO (21-11-2026): `rcases` sobre la disyunción y, en cada
                # rama, los pasos de su caso hasta lo que todos dan. Que encajen
                # —cada caso con su disyunto, cada uno con su final— lo dice Lean
                if not (dec and dec.declaracion):
                    raise ValueError("el reparto en casos no se decidió")
                q, casos, ultimos = resultados[p.id]
                lineas.append("%shave %s : %s := by" % (
                    sangria, lean_id(ref_de_casos(p.id), "s_"), q))
                lineas.append("%s  rcases %s with %s" % (
                    sangria, lean_id(p.id, "s_"), " | ".join(lean_id(c, "a_") for c in casos)))
                for c, u in zip(casos, ultimos):
                    inicio = len(lineas)
                    _bloque(c, sangria + "    ")
                    cierre = decisiones.get("cierre:" + c)
                    if u:                   # el caso acaba en lo que da el reparto
                        lineas.append("%s    exact %s" % (sangria, lean_id(u, "s_")))
                    elif cierre and cierre.declaracion:
                        dc = _decl(cierre.declaracion)
                        lineas.append("%s    exact %s %s" % (sangria, dc.nombre, _args(dc)))
                    else:
                        raise ValueError("el caso %s no se cerró" % c)
                    lineas[inicio] = sangria + "  · " + lineas[inicio][len(sangria) + 4:]
                continue
            elif p.clase == "define" and f.pasos.get(p.id) and f.pasos[p.id].nuevas:
                pf = f.pasos[p.id]
                if len(pf.nuevas) != 1:
                    raise ValueError("una definición de varios objetos a la vez")
                v = pf.nuevas[0]
                lineas.append("%sobtain ⟨%s, %s⟩ : ∃ %s : %s, %s := ⟨_, rfl⟩" % (
                    sangria, v.nombre, lean_id(p.id, "o_"), v.nombre, v.tipo, pf.prop))
            elif p.clase in ("obtiene", "sea") and dec and dec.declaracion:
                d = _decl(dec.declaracion)
                nombres = ", ".join(v.nombre for v in f.pasos[p.id].nuevas)
                if not nombres:
                    # sin objetos nuevos (el «mismo k»): lo que afirma, con el nombre
                    # de la propiedad de un objeto, que es como lo llevan los de detrás
                    lineas.append("%shave %s : %s := %s %s" % (
                        sangria, lean_id(p.id, "o_"), d.prop, d.nombre, _args(d)))
                    continue
                lineas.append("%sobtain ⟨%s, %s⟩ := id (%s %s)" % (
                    sangria, nombres, lean_id(p.id, "o_"), d.nombre, _args(d)))
            elif p.clase == "supone" and p.subclase == "induccion":
                # LA INDUCCIÓN: la base antes; en la rama `succ`, los pasos del
                # bloque con el `n` de la rama y la hipótesis con su nombre
                db, dp = decisiones.get("induccion_base"), decisiones.get("induccion_paso")
                if not (ind and db and db.declaracion and dp and dp.declaracion):
                    raise ValueError("la base o el paso de la inducción no se decidieron")
                b, pa = _decl(db.declaracion), _decl(dp.declaracion)
                lineas.append("%shave %s : %s := %s %s" % (
                    sangria, lean_id(p.id + ":base", "s_"), b.prop, b.nombre, _args(b)))
                # universal, con un `n` nuevo: la del teorema queda intacta y nada
                # de lo de antes depende del que se induce
                lineas.append("%shave %s : %s := by" % (
                    sangria, lean_id(ref_de_casos(p.id), "s_"), ind["universal"]))
                lineas.append("%s  intro %s" % (sangria, ind["var"]))
                lineas.append("%s  induction %s with" % (sangria, ind["var"]))
                lineas.append("%s  | zero => exact %s" % (sangria, lean_id(p.id + ":base", "s_")))
                lineas.append("%s  | succ %s %s =>" % (sangria, ind["var"], lean_id(p.id, "a_")))
                _bloque(p.id, sangria + "    ")
                lineas.append("%s    exact %s %s" % (sangria, pa.nombre, _args(pa)))
            elif p.clase == "supone" and p.subclase == "absurdo":
                pf = f.pasos.get(p.id)
                ultimo = [q for q in lect.pasos if q.dentro_de == p.id and q.clase == "afirma"]
                if not pf or not ultimo:
                    raise ValueError("bloque de absurdo sin pasos")
                lineas.append("%shave %s : ¬ (%s) := fun %s => by" % (
                    sangria, lean_id(p.id, "s_"), pf.prop, lean_id(p.id, "a_")))
                _bloque(p.id, sangria + "  ")
                fin = f.pasos.get(ultimo[-1].id)
                contra = decisiones.get("contradiccion:" + p.id)
                if fin and es_contradiccion(fin.prop):
                    lineas.append("%s  exact %s" % (sangria, lean_id(ultimo[-1].id, "s_")))
                elif contra and contra.declaracion:     # no acaba en `False`: su cierre
                    dc = _decl(contra.declaracion)
                    lineas.append("%s  exact %s %s" % (sangria, dc.nombre, _args(dc)))
                else:
                    raise ValueError("la reducción al absurdo %s no llega a una contradicción"
                                     % p.id)

    try:
        _bloque("", "  ")
    except ValueError as e:
        return "", str(e)
    pg = _decl(decisiones["pegamento"].declaracion) if decisiones.get("pegamento") and \
        decisiones["pegamento"].declaracion else pegamento(lect, f)
    lineas.append("  exact %s %s" % (pg.nombre, _args(pg)))
    cab = enunciado(f, "por_tus_pasos")
    return cab.firma() + " := by\n" + "\n".join(lineas), ""


def fichero(modulos: list, decisiones: dict, compuesto: str, f: Formal,
            falla_del_enunciado: str = "", prueba_directa: str = "",
            extras: tuple = ()) -> str:
    """Todo lo encontrado, en un fichero: cada declaración con su táctica (o
    `sorry`), cada negación con su contraejemplo, la composición y el enunciado.
    Lo que no tipó (⚙️) no entra: ya se sabe que no compila."""
    partes = ["\n".join("import " + m for m in modulos), "set_option autoImplicit false"]
    vistos = set()
    for d in decisiones.values():
        if not d.declaracion or d.estado == "no_formalizado":
            continue
        decl = _decl(d.declaracion)
        if decl.nombre in vistos:
            continue
        vistos.add(decl.nombre)
        tac = d.tactica if (d.tactica and d.estado not in
                            ("no_se_sigue", "no_se_sigue_de_lo_citado")) else "sorry"
        partes.append(decl.texto(tac))
        if d.falla:
            partes.append("theorem %s_falla : ¬ (type_of%% @%s) := by\n  %s"
                          % (decl.nombre, decl.nombre, d.falla.replace("\n", "\n  ")))
    if compuesto:
        partes.append(compuesto)
    en = enunciado(f)
    partes.append(en.texto("sorry"))
    if prueba_directa:
        partes.append(enunciado(f, "enunciado_directo").texto(prueba_directa))
    if falla_del_enunciado:
        partes.append("theorem enunciado_falla : ¬ (type_of%% @enunciado) := by\n  %s"
                      % falla_del_enunciado.replace("\n", "\n  "))
    partes += [x for x in extras if x]
    return "\n\n".join(partes) + "\n"


def es_un_paso(constante: str) -> bool:
    """¿`constante` es la DECLARACIÓN de un paso (o el pegamento)? Una prueba que
    la usa se apoya en lo que ese paso concluye sin citarlo, y no cuenta.

    Un AUXILIAR no lo es (`paso_p1_max._simp_1_1`, `….proof_1`): `simp` y `aesop`
    los crean con el nombre de la declaración y son lemas cerrados y demostrados,
    que no suponen nada. 21-11-2026: la regla anterior («empieza por paso_»)
    rechazaba los de la propia declaración, y p1 y p2 del Teorema A con Haiku,
    que Lean demostró, salían «no decidido»."""
    # también la base y el paso de una inducción y el cierre de un caso: `exact?`
    # busca en todo el fichero y los encontraría (21-11-2026)
    return "." not in constante and (constante.startswith(("paso_", "induccion_", "cierre_",
                                                           "contradiccion_"))
                                     or constante == "pegamento")


def leer_fichero(result, decisiones: dict) -> dict:
    """Cada decisión, confirmada o rebajada por los axiomas de SU declaración.
    Devuelve lo que se certificó de la composición y del enunciado."""
    from nucleo.lean.client import AXIOMAS_DE_LEAN
    axiomas = getattr(result, "axiomas", {}) or {}
    usa = ((getattr(result, "constantes", {}) or {}).get("declaraciones") or {})
    completa = bool(getattr(result, "auditoria_completa", False))

    def _limpio(nombre: str) -> bool:
        if not completa or nombre not in axiomas:
            return False
        if set(axiomas[nombre]) - AXIOMAS_DE_LEAN:
            return False
        prueba = (usa.get(nombre) or {}).get("prueba") or []
        return not any(es_un_paso(c) and c != nombre for c in prueba)

    for d in decisiones.values():
        if not d.declaracion:
            continue
        nombre = d.declaracion["nombre"]
        if d.estado in ("no_se_sigue", "no_se_sigue_de_lo_citado"):
            d.certificado = _limpio(nombre + "_falla")
        elif d.estado in BIEN + ("cierto_biblioteca", "vacuo", "depende_de_falso", "trivial"):
            d.certificado = _limpio(nombre)
        if not d.certificado and d.estado not in ("no_decidido", "no_formalizado",
                                                   "supuesto", "objeto", "no_se_miro"):
            d.nota = ("La sesión lo encontró, pero el compilado final no lo confirmó: "
                      "no cuenta. " + d.nota).strip()
            d.estado = "no_decidido"
    compuesto = axiomas.get("por_tus_pasos")
    directo = axiomas.get("enunciado_directo")
    return {
        "composicion_certificada": bool(completa and compuesto is not None
                                        and not set(compuesto) - AXIOMAS_DE_LEAN),
        "enunciado_directo_certificado": bool(completa and directo is not None
                                              and not set(directo) - AXIOMAS_DE_LEAN),
        "enunciado_falso_certificado": bool(completa and "enunciado_falla" in axiomas
                                            and not set(axiomas["enunciado_falla"])
                                            - AXIOMAS_DE_LEAN),
        "auditoria_completa": completa,
    }
