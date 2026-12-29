# -*- coding: utf-8 -*-
"""Las definiciones del documento, escritas en Lean, y los pasos dichos con ellas (28-12-2026).

POR QUÉ
-------
Lo que Mathlib no tiene se ABSTRAÍA: un nombre y un tipo, sin definición. Con eso Lean
comprueba la lógica de una prueba relativa a los hechos que escribe el sistema (F1, F2…), y en
un documento con nociones propias casi ningún paso queda demostrado sin alguno de esos hechos:
6 de 63 en los dos documentos en que se midió (`data/piloto_definiciones_2026-12-28.json`).

SOLO SI LA PERSONA LO PIDE
--------------------------
Con esto salieron 8 de esos 63, y con tan pocos no se puede decir que vaya mejor (5 pasos solo
sin definiciones, 7 solo con ellas; p = 0,77). Así que ni se gasta sin pedirlo ni se usa sin que
la persona diga que comparó las definiciones con su texto.

QUÉ HACE
--------
  1. `pedir`       una vez por documento, el modelo escribe sus definiciones, cada una con la
                   frase de la que sale. Lean las compila de una en una; las que no acepta, el
                   modelo las arregla (dos veces como mucho)
  2. `formalizar`  los pasos, con el JSON y el montaje de siempre (`formal.py`), usando esas
                   definiciones en vez de nociones abstractas y sin que el sistema ponga hechos
  3. la prueba de cada paso que las tácticas no cierran: `probar.py`

LO QUE NADIE COMPRUEBA
----------------------
Que una definición diga lo que dice el documento. Lean solo dice que está bien escrita. Por eso
cada una se enseña al lado de su frase y la persona la puede corregir: con una definición infiel,
lo que Lean demuestre no es del documento. Lo que sí se puede ver sin leerla se avisa (`anotar`):
que su frase no esté en el documento, que la condición se cumpla siempre o nunca, y que use algo
que Lean define por convenio (la resta de ℕ, el ínfimo de un conjunto vacío…).
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import logging
import os
import re
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import datetime
from typing import Optional

from nucleo.lean.filtro import mirar
from nucleo.revisor import decidir as dec
from nucleo.revisor import formal as fo
from nucleo.revisor.formal import Declaracion

logger = logging.getLogger(__name__)

#: Mathlib entera: las definiciones de un documento no se sabe qué módulos piden
MODULOS = ["Mathlib"]
#: lo que va detrás de los imports, en la sesión y en el fichero final
ORDENES = "set_option autoImplicit false\nopen scoped Topology\nnoncomputable section"
#: lo que se lee del documento para escribir sus definiciones (caracteres)
LIMITE_DEL_DOCUMENTO = 80_000
#: cuántas veces se arreglan las definiciones que Lean no acepta
RONDAS = 2
#: LO QUE SE MIDIÓ (28-12-2026, `data/piloto_definiciones_2026-12-28.json`): los pasos que Lean
#: demostró tal como los dice el texto, leídos uno a uno, con estas definiciones y con la ruta de
#: siempre. Por eso se usan solo si se piden
MEDIDA = {"documentos": 2, "pasos": 63, "con": 8, "sin": 6}

SISTEMA_HOJA = ("Escribes definiciones de Lean 4 con Mathlib, fieles a un texto matemático. "
                "Respondes solo con un bloque de código Lean, sin texto alrededor.")

PROMPT_HOJA = """Escribe en Lean 4 las DEFINICIONES del documento de abajo, para poder escribir y demostrar después sus resultados con ellas. `import Mathlib` ya está cargado.

Devuelve SOLO un bloque ```lean … ```. Reglas, todas obligatorias:
1. Una declaración por cada noción que el documento define (en una definición, una notación o de pasada, «se dice que…») y que sus enunciados o sus pruebas usan: `def`, `abbrev`, `structure`, `class` o `inductive`. Ningún teorema ni lema.
2. Lo que Mathlib ya tiene no se define otra vez: se usa (grupos, anillos, módulos y sus homomorfismos, retículos, conjuntos ordenados, espacios topológicos y métricos, filtros, límites, medidas, grafos, matrices…). Si el documento llama de otra forma a algo de Mathlib, una `abbrev` con el nombre del documento.
3. FIEL: cada una dice exactamente lo que dice el documento, con todas sus condiciones y ninguna más, aunque te parezca rara. Los supuestos generales del documento («los anillos tienen unidad») van en los argumentos de cada definición que los necesite.
4. Delante de cada declaración, un comentario `/-- … -/` con la frase del documento que la define, copiada.
5. Cada declaración se entiende sola: sus tipos y estructuras, como argumentos suyos, `{{X : Type}} [TopologicalSpace X]`. Los tipos, en `Type` (no `Type*`). Nada de `variable`, `open`, `namespace`, `section`, `notation`, `macro`, `instance` ni atributos.
6. Las propiedades, como predicados con su fórmula: `def Acotado … (s : Set X) : Prop := ∃ C, ∀ x ∈ s, …`. Una familia de aplicaciones o de elementos, como `Set`. Una estructura con datos y axiomas (un espacio nuevo), como `structure` con un campo por axioma. Los argumentos que no se deducen de los demás, explícitos.
7. En orden: cada una usa solo Mathlib y las de delante. Nada de `axiom`, `opaque`, `sorry` ni `Classical.choice`.
8. Lo que no se pueda definir con Mathlib, en una línea aparte: `-- SIN DEFINIR: nombre: por qué`.

Documento:
<<<
{texto}
>>>"""

PROMPT_ARREGLAR_HOJA = """Lean no acepta algunas de estas definiciones. Devuelve el bloque ```lean … ``` ENTERO, corregido: las que ya valen, igual; las que fallan, arregladas sin cambiar lo que dicen (siguen siendo las del documento). Mismas reglas: sin `variable`, `open`, `notation`, `instance`, `axiom` ni `sorry`; los tipos en `Type`; un comentario `/-- … -/` delante de cada una.

```lean
{hoja}
```

Errores de Lean:
{errores}"""

_ABRE_DECL = re.compile(r"^(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+|private\s+|protected\s+)*"
                        r"(?:def|abbrev|structure|class|inductive|theorem|lemma|instance|example)\b")
#: además de lo que se ejecuta (`lean/filtro.py`): lo que da algo por bueno sin definirlo y
#: lo que cambia lo que significa un símbolo de Mathlib
_VEDADO = re.compile(r"\b(?:axiom|opaque|sorry|admit|native_decide)\b|(?<![\w.'])(?:notation3?|"
                     r"infix[lr]?|prefix|postfix|instance)\b|^\s*#", re.M)
_COMENTARIO = re.compile(r"/-.*?-/|--[^\n]*", re.S)
#: los nombres que pone el revisor en el fichero: con uno de estos, una definición pasaría por
#: un paso de la prueba (`decidir.es_un_paso`)
_DEL_REVISOR = re.compile(r"^(?:paso_|induccion_|cierre_|contradiccion_|pegamento|enunciado|"
                          r"por_tus_pasos|hipotesis_contradictorias|inst_nle|_nle)")


def bloque_de_codigo(texto: str) -> str:
    """Lo de dentro de la valla de código (la más larga), o el texto si no hay ninguna."""
    vallas = re.findall(r"```(?:lean4?|Lean)?[ \t]*\n(.*?)```", texto or "", re.S)
    if vallas:
        return max(vallas, key=len).strip("\n")
    return re.sub(r"^```\w*\n?|```\s*$", "", (texto or "").strip())


def partir_hoja(codigo: str) -> tuple:
    """([declaraciones, cada una con su comentario], [líneas «SIN DEFINIR»])."""
    # un «SIN DEFINIR» puede seguir en la línea de abajo, también con `--` (28-12-2026: esas líneas
    # acababan pegadas a la última definición)
    sin, lineas, sigue = [], [], False
    for l in codigo.splitlines():
        s = l.strip()
        if s.startswith("-- SIN DEFINIR"):
            sin.append(s)
            sigue = True
        elif sigue and s.startswith("--"):
            sin[-1] += " " + s.lstrip("-").strip()
        else:
            lineas.append(l)
            sigue = False
    trozos, actual, tiene_decl, en_comentario = [], [], False, False
    for l in lineas:
        empieza = not en_comentario and (l.startswith("/--") or (_ABRE_DECL.match(l) and tiene_decl))
        if empieza and tiene_decl:
            trozos.append("\n".join(actual).strip())
            actual, tiene_decl = [], False
        elif empieza and l.startswith("/--"):
            actual = []                     # un comentario suelto, sin declaración detrás
        # también `/-- … -/ def X …`, en la misma línea que su comentario
        if not en_comentario and _ABRE_DECL.match(re.sub(r"^/-.*?-/\s*", "", l)):
            tiene_decl = True
        if "/-" in l and "-/" not in l.split("/-", 1)[1]:
            en_comentario = True
        elif en_comentario and "-/" in l:
            en_comentario = False
            # `-/ def X …` en la misma línea
            if _ABRE_DECL.match(l.split("-/", 1)[1].strip()):
                tiene_decl = True
        actual.append(l)
    if "\n".join(actual).strip():
        trozos.append("\n".join(actual).strip())
    return [t for t in trozos if _COMENTARIO.sub("", t).strip()], sin


def nombre_de(trozo: str) -> str:
    m = re.search(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:noncomputable\s+|private\s+|protected\s+)*"
                  r"(?:def|abbrev|structure|class|inductive|theorem|lemma|instance)\s+([^\s({\[:]+)",
                  _COMENTARIO.sub("", trozo))
    return m.group(1) if m else ""


def errores_de(r, maximo: int = 700) -> str:
    """Los errores de una respuesta de Lean, con la línea del fragmento en que caen."""
    out = []
    for m in (r.mensajes or []):
        if (m or {}).get("severity") == "error" or dec._USA_SORRY.search(str((m or {}).get("data"))):
            pos = (m or {}).get("pos") or {}
            out.append("línea %s: %s" % (pos.get("line", "?"), str(m.get("data") or "").strip()))
    if not out and r.error:
        out = [r.error]
    if not out and r.clase == "error":
        out = [str((r.crudo or {}).get("message") or "error")]
    return "\n".join(out)[:maximo]


def frase_de(trozo: str) -> str:
    """La frase del documento que lleva el comentario de una definición."""
    m = re.match(r"\s*/--(.*?)-/", trozo or "", re.S)
    return " ".join(m.group(1).split()) if m else ""


def sin_comentario(trozo: str) -> str:
    """Sin su frase, que va al lado, ni los comentarios sueltos que lleve detrás."""
    t = re.sub(r"^\s*/--.*?-/\s*", "", trozo or "", count=1, flags=re.S).rstrip()
    return re.sub(r"(?:\n[ \t]*--[^\n]*)+$", "", t).strip()


def lo_que_no_se_definio(sin_definir) -> list:
    """Cada «SIN DEFINIR: nombre: por qué», sin la marca ni el punto final."""
    return [(x.partition("SIN DEFINIR:")[2].strip() or x).rstrip(". ") for x in sin_definir or []]


@dataclass
class Hoja:
    """Las definiciones de UN documento, como quedaron en Lean."""
    #: las que Lean acepta, en orden, cada una con su comentario
    trozos: list = field(default_factory=list)
    #: [[declaración, error]]: las que no
    fuera: list = field(default_factory=list)
    #: lo que el modelo dejó sin definir: «-- SIN DEFINIR: nombre: por qué»
    sin_definir: list = field(default_factory=list)
    #: cuántas veces se arregló
    rondas: int = 0
    gasto: dict = field(default_factory=dict)
    modelo: str = ""
    segundos: float = 0.0
    #: la persona cambió algo de lo que escribió el modelo
    corregida: bool = False
    error: str = ""
    #: los nombres cuya frase no está en el documento
    frases_ajenas: list = field(default_factory=list)
    #: {nombre: [lo que conviene mirar en ella]}, de lo que Lean puede ver (`anotar`)
    avisos: dict = field(default_factory=dict)
    #: {nombre: [convenios de Lean que usa]} (`decidir.riesgos_de_convenio`)
    convenios: dict = field(default_factory=dict)
    #: {nombre: [los de las otras definiciones que usa]}: no se avisan otra vez, pero un paso que
    #: la nombre depende de ellos igual (`texto.dictaminar`)
    hereda: dict = field(default_factory=dict)

    def codigo(self) -> str:
        return "\n\n".join(self.trozos)

    def preambulo(self) -> str:
        """Lo que va detrás de los imports en el fichero que certifica."""
        return "%s\n\n%s" % (ORDENES, self.codigo()) if self.trozos else ORDENES

    def para_corregir(self) -> str:
        """Lo que se le da a la persona para que las cambie: también las que Lean no aceptó."""
        return "\n\n".join(self.trozos + [t for t, _e in self.fuera])

    def definiciones(self) -> list:
        """[{nombre, frase, lean, aceptada, error, avisos, convenios, hereda}]."""
        out = []
        for t, vale, e in [(t, True, "") for t in self.trozos] + [(t, False, e)
                                                                  for t, e in self.fuera]:
            n = nombre_de(t)
            out.append({"nombre": n, "frase": frase_de(t), "lean": sin_comentario(t),
                        "aceptada": vale, "error": e, "avisos":
                        ([FRASE_AJENA] if n in self.frases_ajenas else [])
                        + list(self.avisos.get(n) or []),
                        "convenios": list(self.convenios.get(n) or []),
                        "hereda": list(self.hereda.get(n) or [])})
        return out

    def a_dict(self) -> dict:
        return asdict(self)

    def para_la_revision(self) -> dict:
        """Lo que se guarda con cada prueba que se revisó con ellas."""
        return {"definiciones": self.definiciones(), "sin_definir": list(self.sin_definir),
                "corregida": self.corregida, "rondas": self.rondas, "modelo": self.modelo,
                "gasto": dict(self.gasto)}

    @classmethod
    def de_dict(cls, d: Optional[dict]) -> "Hoja":
        propios = {c.name for c in fields(cls)}
        h = cls(**{k: v for k, v in (d or {}).items() if k in propios})
        h.fuera = [list(x) for x in h.fuera]
        return h


def del_documento(texto: str) -> str:
    """Lo que se lee de un documento: del principio del cuerpo a la bibliografía."""
    k = texto.find("\\begin{document}")
    s = texto[k:] if k >= 0 else texto
    for corte in ("\\begin{thebibliography}", "\\bibliography{"):
        if corte in s:
            s = s[:s.index(corte)]
    return s[:LIMITE_DEL_DOCUMENTO]


FRASE_AJENA = "Esta frase no está en tu documento tal cual: compárala con lo que dice."

# ═══════════════════════════════════════════════════════════════════════════
# LEAN: LA SESIÓN CON MATHLIB ENTERA Y LAS DEFINICIONES
# ═══════════════════════════════════════════════════════════════════════════
def _recordado(sesion, que: str, clave: str):
    """El entorno que esta sesión ya tiene cargado, si su proceso sigue siendo el mismo."""
    antes = getattr(sesion, "_nle_" + que, None)
    if antes and antes[0] == clave and antes[1] is getattr(sesion, "p", None) \
            and getattr(sesion, "viva", True):
        return antes[2]
    return None


def _recordar(sesion, que: str, clave: str, env: int) -> int:
    setattr(sesion, "_nle_" + que, (clave, getattr(sesion, "p", None), env))
    return env


def abrir(sesion) -> int:
    """El entorno con Mathlib entera y las órdenes de la hoja; RuntimeError si no carga. Una vez
    por sesión: tarda de 29 a 166 s, y en el mismo proceso la segunda gasta 5 GB."""
    ya = _recordado(sesion, "mathlib", ORDENES)
    if ya is not None:
        return ya
    if not getattr(sesion, "viva", True):       # el proceso murió entre una prueba y otra
        sesion.cerrar()
        sesion.abrir()
        sesion._nle_importado = False
    env, motivo = dec.abrir_cabecera(sesion, MODULOS)
    if env is None:
        raise RuntimeError(motivo)
    r = sesion.comando(ORDENES, env=env)
    if r.env is None or r.clase == "error":
        raise RuntimeError("la cabecera de las definiciones no carga: %s" % errores_de(r))
    return _recordar(sesion, "mathlib", ORDENES, r.env)


def compilar(sesion, env, codigo: str) -> tuple:
    """(Hoja, entorno con sus definiciones): Lean las lee de una en una. La que no acepta queda
    fuera con su error, y las de detrás se compilan sin ella."""
    trozos, sin = partir_hoja(codigo)
    h = Hoja(sin_definir=sin)
    for t in trozos:
        t, malos = mirar(t, ((_VEDADO, "`axiom`, `sorry`, `notation`, `instance`…"),))
        if malos:
            h.fuera.append([t, "lleva una orden que no se admite (%s)" % " y ".join(malos)])
            continue
        if _DEL_REVISOR.match(nombre_de(t)):
            h.fuera.append([t, "ese nombre lo usa el revisor: tiene que llamarse de otra forma"])
            continue
        r = sesion.comando(t, env=env)
        if dec._limpia(r) and r.env is not None:
            h.trozos.append(t)
            env = r.env
        else:
            h.fuera.append([t, errores_de(r)])
    return h, env


def cargar(sesion, hoja: Hoja) -> int:
    """El entorno con Mathlib entera y las definiciones de una hoja ya aceptada."""
    codigo = hoja.codigo()
    ya = _recordado(sesion, "hoja", codigo)
    if ya is not None:
        return ya
    env = abrir(sesion)
    if hoja.trozos:
        r = sesion.comando(codigo, env=env)
        if not dec._limpia(r) or r.env is None:
            raise RuntimeError("Lean no acepta las definiciones del documento: %s" % errores_de(r))
        env = r.env
    return _recordar(sesion, "hoja", codigo, env)


@contextmanager
def lista(sesion, hoja: Hoja):
    """(sesión, entorno) con Mathlib entera y esas definiciones. Sin sesión, una propia que se
    cierra al salir; con una, se queda abierta para la prueba siguiente."""
    propia = sesion is None
    if propia:
        from nucleo.lean.sesion import SesionLean
        sesion = SesionLean().abrir()
    try:
        yield sesion, cargar(sesion, hoja)
    finally:
        if propia:
            sesion.cerrar()


#: las constantes de una definición: las de su tipo, las de su cuerpo y las de sus campos
_CONSTANTES = ("#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
               "  let e ← Lean.getEnv\n"
               "  let de : Lean.Name → Array Lean.Name := fun n => match e.find? n with\n"
               "    | some ci => ci.type.getUsedConstants ++ "
               "(ci.value?.map Lean.Expr.getUsedConstants).getD #[]\n"
               "    | none => #[]\n"
               "  let cs : Array Lean.Name := de `%s ++ de `%s.mk\n"
               "  Lean.logInfo m!\"NLE-CONST {cs.toList}\"\n")
_CONDICION = re.compile(r"^(?:noncomputable\s+)?(?:def|abbrev)\s+[^\s({\[:]+(.*?):\s*Prop\s*:=(.*)$",
                        re.S)


def _siempre_o_nunca(sesion, env, trozo: str) -> str:
    """El aviso de una condición que Lean ve que se cumple siempre, o nunca: así no dice nada."""
    m = _CONDICION.match(sin_comentario(trozo))
    if not m:
        return ""
    for prop, cuando in (("(%s)", "se cumple siempre"), ("¬ (%s)", "no se cumple nunca")):
        r = sesion.comando(dec._cmd("theorem _nle_vacia %s : %s := by\n  first | trivial | "
                                    "(simp; done) | tauto" % (
                                        " ".join(m.group(1).split()), prop % m.group(2).strip())),
                           env=env)
        if dec._limpia(r):
            return ("Lean ve que esta condición %s, para cualquier objeto: así no dice nada, y "
                    "seguramente no es la de tu documento." % cuando)
    return ""


def anotar(sesion, env, hoja: Hoja) -> Hoja:
    """Lo que Lean puede ver de cada definición sin saber qué dice el documento: si la condición
    se cumple siempre o nunca, y si usa algo que Lean define por convenio."""
    hoja.avisos, hoja.convenios, hoja.hereda = {}, {}, {}
    for t in hoja.trozos:                       # en orden: cada una usa solo las de delante
        n = nombre_de(t)
        a = _siempre_o_nunca(sesion, env, t)
        if a:
            hoja.avisos[n] = [a]
        r = sesion.comando(_CONSTANTES % (n, n), env=env)
        cs: Optional[list] = None
        for m in r.mensajes or []:
            dicho = str((m or {}).get("data") or "").strip()
            if dicho.startswith("NLE-CONST"):
                cs = [x.strip() for x in dicho[len("NLE-CONST"):].strip().strip("[]").split(",")]
        if cs is None:
            logger.warning("revisor: Lean no dijo de qué está hecha la definición %s", n)
            cs = []
        conv = dec.riesgos_de_convenio(cs)
        if conv:
            hoja.convenios[n] = conv
        de_otras = sorted({c for x in cs for c in (hoja.convenios.get(x) or [])
                           + (hoja.hereda.get(x) or []) if x != n} - set(conv))
        if de_otras:
            hoja.hereda[n] = de_otras
    return hoja


# ═══════════════════════════════════════════════════════════════════════════
# PEDIRLAS, UNA VEZ POR DOCUMENTO
# ═══════════════════════════════════════════════════════════════════════════
def _tope(nucleo, pedido: int) -> int:
    """Tokens de respuesta: lo pedido con Anthropic (va por streaming); con los demás
    proveedores, el tope del panel (`lectura.pedir_json`)."""
    config = getattr(getattr(nucleo, "_llm", None), "config", None)
    prov = getattr(config, "provider", None)
    prov = str(getattr(prov, "value", prov) or "").lower()
    del_panel = int(getattr(config, "max_tokens", 0) or 0)
    return max(pedido, del_panel) if prov in ("", "anthropic") else (del_panel or 8192)


class SinRespuesta(RuntimeError):
    """El modelo agotó su tope sin escribir nada."""


async def pide(nucleo, prompt: str, sistema: str, tope: int = 24000) -> str:
    """El texto que contesta el modelo, sin historial; ante un corte de red, una vez más.

    Una respuesta cortada en el tope y VACÍA no se pide otra vez: en el piloto (28-12-2026)
    pasó en 2 de 104 llamadas, la segunda por repetir la primera, y las dos se cobraron."""
    from nucleo.revisor.lectura import _generar
    r = await _generar(nucleo, prompt, sistema, _tope(nucleo, tope), [])
    dicho = getattr(r, "content", "") or ""
    if not dicho.strip() and getattr(r, "stop_reason", None) == "max_tokens":
        raise SinRespuesta("el modelo agotó su respuesta sin escribir nada, y no se le volvió a "
                           "preguntar lo mismo, porque se cobraría otra vez")
    return dicho


def _codigo(respuesta: str) -> str:
    return fo.normalizar_letras(bloque_de_codigo(respuesta))[0]


async def escribir(nucleo, sesion, env, texto: str, rondas: int = RONDAS) -> tuple:
    """(Hoja, entorno). Las llamadas y los arreglos, con la sesión ya abierta."""
    codigo = _codigo(await pide(nucleo, PROMPT_HOJA.format(texto=texto), SISTEMA_HOJA))
    mejor, su_env = compilar(sesion, env, codigo)
    for k in range(rondas):
        if not mejor.fuera:
            break
        errores = "\n\n".join("%s:\n%s" % (nombre_de(t) or t[:60], e) for t, e in mejor.fuera)
        try:
            codigo2 = _codigo(await pide(nucleo, PROMPT_ARREGLAR_HOJA.format(
                hoja=codigo, errores=errores), SISTEMA_HOJA))
        except Exception as e:                                  # noqa: BLE001
            # la primera versión ya está pagada y compilada: se queda
            logger.warning("revisor: no se arreglaron las definiciones (%s)", e)
            break
        otra, otro_env = compilar(sesion, env, codigo2)
        otra.sin_definir = otra.sin_definir or mejor.sin_definir
        otra.rondas = k + 1
        if len(otra.trozos) >= len(mejor.trozos):
            mejor, su_env, codigo = otra, otro_env, codigo2
    return mejor, su_env


async def pedir(nucleo, texto: str, sesion=None) -> Hoja:
    """Las definiciones de un documento: `texto`, ya limpio (`pruebas_del_documento`). Con el
    gasto medido. No lanza: lo que falle va en `error`."""
    from nucleo.llm.contador import gasto_de_la_consulta
    from nucleo.revisor.lectura import esta_en, paciencia
    if not getattr(nucleo, "_initialized", True):
        await nucleo.initialize()
    paciencia(nucleo)
    t0, propia, h = time.time(), sesion is None, Hoja()
    with gasto_de_la_consulta() as gasto:
        try:
            if propia:
                from nucleo.lean.sesion import SesionLean
                sesion = SesionLean().abrir()
            h, env = await escribir(nucleo, sesion, abrir(sesion), del_documento(texto))
            anotar(sesion, env, h)
        except Exception as e:                                  # noqa: BLE001
            logger.warning("revisor: no se escribieron las definiciones (%s)", e)
            h.error = "No se pudieron escribir las definiciones: %s" % " ".join(
                str(e).split())[:300]
        finally:
            if propia and sesion is not None:
                try:
                    sesion.cerrar()
                except Exception:                               # noqa: BLE001
                    pass
    h.gasto = gasto.a_dict()
    h.modelo = str(getattr(getattr(getattr(nucleo, "_llm", None), "config", None), "model", "")
                   or "")
    h.segundos = round(time.time() - t0, 1)
    h.frases_ajenas = [nombre_de(t) for t in h.trozos if not esta_en(frase_de(t), texto)]
    return h


def pedir_sync(nucleo, texto: str, sesion=None) -> Hoja:
    """`pedir` para la página, en su propio hilo (`nucleo/hilo.py`)."""
    from nucleo.hilo import en_su_hilo
    return en_su_hilo(lambda: pedir(nucleo, texto, sesion))


def medida() -> str:
    """Lo que se midió, en una frase, para quien decide si las pide."""
    return ("en los dos documentos en que se midió, de %(pasos)d pasos salieron demostrados %(con)d con "
            "ellas y %(sin)d sin ellas, y con tan pocos eso no dice nada" % MEDIDA)


def corregir(codigo: str, antes: Hoja, texto: str = "", sesion=None) -> Hoja:
    """Las definiciones como las dejó la PERSONA, comprobadas por Lean. Sin modelo."""
    from nucleo.revisor.lectura import esta_en
    propia = sesion is None
    if propia:
        from nucleo.lean.sesion import SesionLean
        sesion = SesionLean().abrir()
    try:
        h, env = compilar(sesion, abrir(sesion), codigo)
        anotar(sesion, env, h)
    finally:
        if propia:
            sesion.cerrar()
    h.gasto, h.modelo, h.rondas, h.corregida = antes.gasto, antes.modelo, antes.rondas, True
    h.sin_definir = h.sin_definir or antes.sin_definir
    h.frases_ajenas = [nombre_de(t) for t in h.trozos if texto and not esta_en(frase_de(t), texto)]
    return h


# ═══════════════════════════════════════════════════════════════════════════
# GUARDARLAS: UNA VEZ POR DOCUMENTO QUIERE DECIR UNA VEZ
# ═══════════════════════════════════════════════════════════════════════════
def _ruta() -> str:
    from nucleo.rutas import RAIZ
    return os.path.join(str(RAIZ), "data", "grabaciones", "hojas_de_definiciones.jsonl")


def huella(texto: str) -> str:
    """De qué documento son: su texto sin espacios."""
    return hashlib.sha1(re.sub(r"\s+", "", del_documento(texto)).encode("utf-8")).hexdigest()


def guardar(hoja: Hoja, texto: str, nombre: str = "") -> None:
    """Las apunta en `data/grabaciones/` (fuera de git: son del documento de la persona)."""
    if hoja.error:
        return
    try:
        ruta = _ruta()
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        fila = {"ts": datetime.now().isoformat(timespec="seconds"), "nombre": nombre,
                "huella": huella(texto), "hoja": hoja.a_dict()}
        with io.open(ruta, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    except Exception as e:                                      # noqa: BLE001
        logger.warning("revisor: no se guardaron las definiciones (%s)", e)


def guardada(texto: str) -> tuple:
    """(cuándo, Hoja) de la última que se guardó de ESTE texto, o ("", None)."""
    ruta, h = _ruta(), huella(texto)
    out = ("", None)
    if not os.path.exists(ruta):
        return out
    try:
        with io.open(ruta, encoding="utf-8", errors="replace") as fh:
            for linea in fh:
                if h not in linea:
                    continue
                try:
                    fila = json.loads(linea)
                except ValueError:
                    continue                    # una línea a medio escribir
                if fila.get("huella") == h:
                    out = (str(fila.get("ts") or ""), Hoja.de_dict(fila.get("hoja")))
    except OSError as e:
        logger.warning("revisor: no se leyeron las definiciones guardadas (%s)", e)
    return out


# ═══════════════════════════════════════════════════════════════════════════
# LOS PASOS, CON ESAS DEFINICIONES
# ═══════════════════════════════════════════════════════════════════════════
def _prompt_formalizar() -> str:
    """`formal.PROMPT_FORMALIZAR` con las reglas que cambian: las nociones ya están definidas,
    los hechos del «porque» no van aparte y el sistema no pone ningún hecho suyo."""
    p = fo.PROMPT_FORMALIZAR
    i4, i5 = p.index("4. Cada hecho del «porque»"), p.index("5. Escribe lo que el texto dice")
    p = p[:i4] + ("4. Solo los pasos: los \"hechos\" de cada razón NO se escriben (son una ayuda "
                  "para entender el paso).\n") + p[i5:]
    i6, i8 = p.index('6. "modulos"'), p.index("8. Sé compacto")
    p = p[:i6] + """6. "modulos" y "abstractos": siempre []. Mathlib está cargada entera.
7. LAS NOCIONES DEL DOCUMENTO YA ESTÁN DEFINIDAS en la hoja de abajo: úsalas por su nombre
   y con sus argumentos, en su orden. No las definas otra vez, no las cambies y no declares
   nociones sin definición. Lo que no esté en la hoja, escríbelo con Mathlib.
   Los tipos y sus estructuras van también en "variables", cada uno con su nombre y en orden:
   {{"nombre": "X", "tipo": "Type"}}, {{"nombre": "instX", "tipo": "TopologicalSpace X"}}.
   Usa `Type`, no `Type*`.
7b. "citados": SOLO los resultados del propio documento que la prueba cita por su nombre,
   enunciados como los enuncia el documento, con TODAS sus hipótesis y sobre variables
   propias (`∀ (Y : Type) [TopologicalSpace Y] …, hipótesis → conclusión`). Nunca un hecho
   que el texto afirma sin citar, ni uno «estándar»: esos hay que demostrarlos.
7c. Cada paso dice SOLO lo que dice el texto en ese paso, con las mismas expresiones que
   los pasos y las hipótesis de delante cuando hablen de lo mismo. Nada de `let` ni `where`.
7d. Un paso que solo presenta un objeto («sea g ∈ Hom(B, A)»): el objeto con su tipo en
   "nuevas" y "prop" vacío (""). Una abreviatura de un TIPO («T = End(A)») no se declara:
   se escribe lo que abrevia cada vez. Si el texto trae una errata que Lean no puede tipar
   (un dominio y un codominio cambiados), escribe lo que tiene que decir.
""" + p[i8:]
    return p.replace("La lectura de la demostración", """La hoja de definiciones del documento, ya cargada en Lean:
```lean
{hoja}
```

La lectura de la demostración""")


def sin_razones(lect):
    """La lectura como va a Lean: los hechos de cada «porque» no van aparte (la regla 4 de aquí
    arriba). Con ellos, «p2.r1» salía «no se pudo escribir en Lean», y nadie lo había intentado;
    lo que se dice es otra cosa: que no se miran (`texto.veredictos`). La que se guarda y la que
    lee el modelo es la entera."""
    return replace(lect, pasos=[replace(p, hechos=[]) for p in lect.pasos])


PROMPT_TIPOS = """

IMPORTANTE. Ya respondiste a esto con el JSON de abajo y Lean no acepta algunas de sus proposiciones. Devuelve el JSON ENTERO corregido: arregla la escritura, no lo que dice cada una.

Tu respuesta:
{antes}

Errores de Lean:
{errores}"""


def prompt_de_formalizar(lect, hoja: Hoja, citables=()) -> str:
    p = _prompt_formalizar().format(lectura=fo.lectura_para_el_prompt(lect),
                                    hoja=hoja.codigo() or "-- (el documento no define nada)")
    if citables:
        p += fo._CITADOS_DEL_DOCUMENTO.format(lista="\n".join(
            "- %s: %s" % (t, " ".join(str(e).split())) for t, e in citables))
    return p


def _error_de_la_base(sesion, env, f) -> tuple:
    """(índice, error) de la primera pieza de la base que no tipa; (-1, "") si tipa."""
    bs = fo.base(f)
    k = dec._primera_que_no_tipa(sesion, env, bs)
    if k == -1:
        return -1, ""
    if k is None:
        return -2, "ni la base vacía tipa"
    r = sesion.comando(dec._cmd(Declaracion("base", "_nle_base", bs[:k + 1], "True")
                                .texto("trivial")), env=env)
    return k, "%s : %s\n%s" % (bs[k].nombre, bs[k].tipo, errores_de(r, 400))


def errores_de_tipos(sesion, env, lect, f) -> list:
    """[(id, error)] de lo que Lean no acepta: primero la base; si tipa, cada paso."""
    k, e = _error_de_la_base(sesion, env, f)
    if k != -1:
        return [("base", e)]
    # lo que no tipa se aparta (en una copia) antes de mirar lo de detrás: si no, todos los
    # pasos siguientes caen con él y no se sabe cuál es el que está mal
    f, out = copy.deepcopy(f), []
    for p in lect.pasos:
        if f.pasos.get(p.id) and (f.pasos[p.id].prop or f.pasos[p.id].nuevas):
            con_prop = bool(f.pasos[p.id].prop)
            e = dec._no_tipa(sesion, env, lect, f, p.id, con_prop=con_prop)
            if e:
                objetos = " ".join("(%s : %s)" % (v.nombre, v.tipo) for v in f.pasos[p.id].nuevas)
                out.append((p.id, "%s %s\n%s" % (objetos, f.pasos[p.id].prop, e[:400])))
                f.no_tipan.append(p.id)
                if f.pasos[p.id].nuevas and dec._no_tipa(sesion, env, lect, f, p.id, con_prop=False):
                    f.objetos_fuera.append(p.id)
    return out


async def _formalizar(nucleo, sesion, env, lect, hoja: Hoja, citables, texto: str,
                      rondas: int):
    from nucleo.revisor.lectura import pedir_json
    prompt, crudo = prompt_de_formalizar(lect, hoja, citables), {}
    lect = sin_razones(lect)

    def lee(contenido):
        f = fo.leer_respuesta(contenido, lect)
        fo.normalizar_objetos(f, lect, texto)
        crudo["ultimo"] = contenido
        return f
    f = await pedir_json(nucleo, prompt, fo.SISTEMA_FORMALIZAR, lee)
    if f.error:
        return f
    contenido = crudo["ultimo"]
    mal = errores_de_tipos(sesion, env, lect, f)
    for _ in range(rondas):
        if not mal:
            break
        g = lee(await pide(nucleo, prompt + PROMPT_TIPOS.format(
            antes=contenido.strip()[:12000],
            errores="\n\n".join("%s: %s" % x for x in mal)), fo.SISTEMA_FORMALIZAR))
        if g.error:
            break
        mal2 = errores_de_tipos(sesion, env, lect, g)

        def peso(m):
            return any(i == "base" for i, _e in m), len(m)
        if peso(mal2) <= peso(mal):
            f, mal, contenido = g, mal2, crudo["ultimo"]
    # lo que siga sin tipar, fuera: la pieza de la base, o el paso
    while dec._primera_que_no_tipa(sesion, env, fo.base(f)) not in (-1, None):
        if not dec._dejar_fuera_de_la_base(sesion, env, f):
            break
    dec.cosechar_instancias(sesion, env, lect, f)
    return f


async def formalizar(nucleo, sesion, env, lect, hoja: Hoja, citables=(), texto: str = "",
                     rondas: int = 1):
    """El `Formal` de una prueba escrito con las definiciones del documento, ya cargadas en
    `env`. Lo que Lean no acepta vuelve al modelo con su error; lo que siga sin tipar, fuera."""
    from nucleo.llm.contador import gasto_de_la_consulta
    with gasto_de_la_consulta() as gasto:
        try:
            f = await _formalizar(nucleo, sesion, env, lect, hoja, citables, texto, rondas)
        except Exception as e:                                  # noqa: BLE001
            f = fo.Formal(error="No se pudo formalizar: %s" % e)
    f.gasto = gasto.a_dict()
    if getattr(f, "corte_superado", False):
        f.gasto["corte_de_red"] = True
    return f
