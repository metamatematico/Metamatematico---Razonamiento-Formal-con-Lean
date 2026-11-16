# -*- coding: utf-8 -*-
"""
Cuanto cuesta el sistema, medido — no estimado.

El cliente LLM ya capturaba `input_tokens` y `output_tokens` de cada llamada y
los tiraba: nada los sumaba, nada los persistia. El sistema no sabia lo que
costaba, y eso se noto cuando una tanda del banco de fidelidad se comio el
saldo sin que nadie pudiera decir en que.

Es el mismo patron contra el que este repo ya tiene una suite entera: una cifra
que importa y que nadie mide. Aqui la cifra son dolares.

QUE HACE FALTA SABER, y por que no basta con contar llamadas

Los modelos actuales traen PENSAMIENTO ADAPTATIVO activo por defecto, y sus
tokens se facturan como SALIDA. Una llamada corta puede costar diez veces mas
que otra igual de corta si penso mas. Contar llamadas no dice nada; hay que
contar tokens.

    from nucleo.llm.contador import Contador
    Contador.registrar("claude-opus-5", entrada=3200, salida=1800)
    print(Contador.resumen())
"""
from __future__ import annotations

import contextlib
import contextvars
import io
import json
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Optional

#: Precio por millon de tokens, (entrada, salida). Los de pensamiento van en
#: salida. Fuente: tarifas de la API de Anthropic.
#:
#: LOS DE LA GENERACION 5.5 VAN CON SU CLAVE EXACTA. Faltaban, y `precio_de`
#: cae al prefijo: `claude-opus-5-5` se cobraba como `claude-opus-5` —$5/$25
#: en vez de $4/$20— y `claude-haiku-5-5` no casaba con nada y contaba $0, con
#: lo que un tope de gasto no habria parado nunca (23-10-2026).
PRECIOS: dict[str, tuple[float, float]] = {
    "claude-fable-5-1":  (10.0, 50.0),
    "claude-opus-5-5":   (4.0,  20.0),
    "claude-sonnet-5-5": (2.0,  10.0),
    "claude-haiku-5-5":  (0.10, 0.50),
    "claude-fable-5":    (10.0, 50.0),
    "claude-opus-5":     (5.0,  25.0),
    "claude-opus-4-8":   (5.0,  25.0),
    "claude-opus-4-7":   (5.0,  25.0),
    "claude-opus-4-6":   (5.0,  25.0),
    "claude-sonnet-5":   (2.0,  10.0),
    "claude-sonnet-4-6": (3.0,  15.0),
    "claude-haiku-4-5":  (1.0,   5.0),
}

# Ruta relativa al paquete: era absoluta a E:/Metamatematico, y si el proyecto
# se mueve —ya paso una vez— la contabilidad del gasto deja de escribirse sin
# que nadie se entere. Saber lo que cuesta cada consulta fue lo que permitio
# bajarla de $0,59 a $0,096; perderlo en silencio seria caro en los dos
# sentidos.
from nucleo.rutas import dato as _dato

RUTA = str(_dato("uso_llm.json"))


def precio_de(modelo: str) -> tuple[float, float]:
    """Tarifa del modelo. Los IDs con sufijo de fecha caen al prefijo."""
    if modelo in PRECIOS:
        return PRECIOS[modelo]
    for k, v in PRECIOS.items():
        if modelo.startswith(k):
            return v
    return (0.0, 0.0)          # desconocido: no se inventa un precio


@dataclass
class _Uso:
    llamadas: int = 0
    entrada: int = 0
    salida: int = 0
    dolares: float = 0.0


# ═══════════════════════════════════════════════════════════════════════════
# LO QUE GASTA UNA CONSULTA
# ═══════════════════════════════════════════════════════════════════════════
@dataclass
class Gasto:
    """Lo que gastó UNA consulta, medido mientras corría.

    POR QUÉ EXISTE (15-11-2026). El informe del alumno decía «Lo que costó: 3
    compilados de Lean, 8 pasos locales» en una consulta que hizo DOS llamadas
    a Haiku y dos compilados: la cifra era la suma del catálogo del decisor
    —cuánto cuesta en teoría cada capacidad encendida—, no lo que se gastó. Las
    llamadas al modelo no salían nunca, porque ninguna capacidad encendida
    está catalogada como llamada: formalizar y explicar son el camino mismo.

    Aquí se cuenta lo que pasa: cada llamada que el cliente del modelo
    registra (`Contador.registrar`) y cada fichero que se le da a Lean
    (`LeanClient.check_code`).
    """
    llamadas: int = 0
    entrada: int = 0
    salida: int = 0
    dolares: float = 0.0
    #: modelo -> llamadas
    modelos: dict = field(default_factory=dict)
    compilados: int = 0
    segundos_lean: float = 0.0

    def a_dict(self) -> dict:
        return {"medido": True, "llamadas": self.llamadas, "entrada": self.entrada,
                "salida": self.salida, "dolares": round(self.dolares, 6),
                "modelos": dict(self.modelos), "compilados": self.compilados,
                "segundos_lean": round(self.segundos_lean, 1)}


#: Lo que gasta la consulta en curso. Una variable de contexto y no un contador
#: del proceso: la app atiende a varias sesiones a la vez, y cada consulta
#: corre en su propia tarea, que ve solo su valor. Una consulta que corre sin
#: `gasto_de_la_consulta` (un script, un test) no cuenta nada aquí: el libro
#: de gasto del proceso (`Contador`) sigue sumando igual.
_DE_LA_CONSULTA: contextvars.ContextVar = contextvars.ContextVar(
    "gasto_de_la_consulta", default=None)


@contextlib.contextmanager
def gasto_de_la_consulta():
    """Cuenta lo que se gasta dentro del bloque:

        with gasto_de_la_consulta() as g:
            respuesta = await nucleo._execute_action(...)
        g.llamadas, g.compilados
    """
    g = Gasto()
    marca = _DE_LA_CONSULTA.set(g)
    try:
        yield g
    finally:
        _DE_LA_CONSULTA.reset(marca)


def gasto_en_curso() -> Optional[Gasto]:
    """El gasto de la consulta en curso, o None si nadie lo está contando."""
    return _DE_LA_CONSULTA.get()


def apuntar_compilado(segundos: float = 0.0) -> None:
    """Un fichero que Lean compiló, en la cuenta de la consulta en curso."""
    g = _DE_LA_CONSULTA.get()
    if g is not None:
        g.compilados += 1
        g.segundos_lean += max(0.0, float(segundos or 0.0))


@contextlib.contextmanager
def _cerrojo(ruta: str, espera: float = 5.0, caduca: float = 30.0):
    """Un fichero que solo un proceso puede crear a la vez. Uno de más de
    `caduca` segundos es de un proceso que murió con él puesto, y se quita."""
    t0 = time.time()
    while True:
        try:
            fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(ruta) > caduca:
                    os.remove(ruta)
                    continue
            except OSError:
                pass
            if time.time() - t0 > espera:
                raise TimeoutError(ruta)
            time.sleep(0.05)
    try:
        yield
    finally:
        os.close(fd)
        with contextlib.suppress(OSError):
            os.remove(ruta)


class Contador:
    """Acumulador de gasto, con persistencia y por modelo.

    Es de proceso, no de sesion: los totales se guardan en disco y se suman
    entre arranques, porque lo que importa es la factura, no una ejecucion.
    """

    _lock = threading.Lock()
    _por_modelo: dict[str, _Uso] = {}
    #: lo de este proceso que aún no está en disco (ver `_guardar`)
    _pendiente: dict[str, _Uso] = {}
    _cargado = False

    # ── persistencia ──────────────────────────────────────────────────────

    @classmethod
    def _cargar(cls) -> None:
        if cls._cargado:
            return
        cls._cargado = True
        if not os.path.exists(RUTA):
            return
        try:
            d = json.load(io.open(RUTA, encoding="utf-8"))
            for m, u in d.get("por_modelo", {}).items():
                cls._por_modelo[m] = _Uso(**u)
        except Exception:
            pass                # un contador roto no puede tumbar el sistema

    @classmethod
    def _guardar(cls) -> None:
        """SUMA lo pendiente a lo que haya en disco, con cerrojo (27-10-2026).

        Antes reescribía el fichero entero con lo que el proceso tenía en
        memoria, y con dos procesos gastando a la vez cada uno borraba las
        llamadas del otro: así se perdieron las del juez de fidelidad, que
        corrió junto a la tanda B. Los topes no cambian: `total()` sigue siendo
        lo que este proceso cargó más lo suyo. Si no se puede escribir, lo
        pendiente se queda para la próxima."""
        if not cls._pendiente:
            return
        try:
            os.makedirs(os.path.dirname(RUTA), exist_ok=True)
            with _cerrojo(RUTA + ".cerrojo"):
                en_disco = {}
                if os.path.exists(RUTA):
                    en_disco = json.load(io.open(RUTA, encoding="utf-8")).get("por_modelo", {})
                for m, p in cls._pendiente.items():
                    u = en_disco.setdefault(m, vars(_Uso()))
                    for k, v in vars(p).items():
                        u[k] = u.get(k, 0) + v
                tmp = RUTA + ".tmp"
                io.open(tmp, "w", encoding="utf-8").write(json.dumps(
                    {"por_modelo": en_disco}, ensure_ascii=False, indent=2))
                os.replace(tmp, RUTA)
            cls._pendiente = {}
        except Exception:
            pass

    # ── API ───────────────────────────────────────────────────────────────

    @classmethod
    def registrar(cls, modelo: str, entrada: int, salida: int) -> float:
        """Suma una llamada. Devuelve lo que costo, en dolares."""
        pe, ps = precio_de(modelo)
        coste = entrada / 1e6 * pe + salida / 1e6 * ps
        # y en la cuenta de la consulta en curso, si alguien la lleva
        g = _DE_LA_CONSULTA.get()
        if g is not None:
            g.llamadas += 1
            g.entrada += int(entrada or 0)
            g.salida += int(salida or 0)
            g.dolares += coste
            g.modelos[modelo] = g.modelos.get(modelo, 0) + 1
        with cls._lock:
            cls._cargar()
            for u in (cls._por_modelo.setdefault(modelo, _Uso()),
                      cls._pendiente.setdefault(modelo, _Uso())):
                u.llamadas += 1
                u.entrada += entrada
                u.salida += salida
                u.dolares += coste
            cls._guardar()
        return coste

    @classmethod
    def total(cls) -> float:
        with cls._lock:
            cls._cargar()
            return sum(u.dolares for u in cls._por_modelo.values())

    @classmethod
    def resumen(cls) -> str:
        with cls._lock:
            cls._cargar()
            if not cls._por_modelo:
                return "sin llamadas registradas"
            lineas = ["%-20s %7s %10s %10s %9s"
                      % ("modelo", "llamadas", "entrada", "salida", "USD")]
            for m, u in sorted(cls._por_modelo.items()):
                lineas.append("%-20s %7d %10d %10d %9.4f"
                              % (m, u.llamadas, u.entrada, u.salida, u.dolares))
            lineas.append("%-20s %7d %10d %10d %9.4f" % (
                "TOTAL",
                sum(u.llamadas for u in cls._por_modelo.values()),
                sum(u.entrada for u in cls._por_modelo.values()),
                sum(u.salida for u in cls._por_modelo.values()),
                sum(u.dolares for u in cls._por_modelo.values())))
            return "\n".join(lineas)

    @classmethod
    def reiniciar(cls) -> None:
        """Pone el contador a cero. Solo a peticion explicita."""
        with cls._lock:
            cls._por_modelo = {}
            cls._pendiente = {}
            cls._cargado = True
            try:
                os.makedirs(os.path.dirname(RUTA), exist_ok=True)
                io.open(RUTA, "w", encoding="utf-8").write(json.dumps(
                    {"por_modelo": {}}, ensure_ascii=False, indent=2))
            except Exception:
                pass
