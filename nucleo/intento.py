# -*- coding: utf-8 -*-
"""Más de un intento por consulta, y cuál se entrega.

POR QUÉ (27-12-2026)
--------------------
En 182 de los 191 «parciales» de la campaña del 29-10 el modelo había dejado la prueba
ENTERA en `sorry`: no se había equivocado, no lo había intentado. Las tácticas automáticas
cierran 7 de los 191, buscando en toda Mathlib (`nucleo/lean/busqueda_amplia.py`); volver a
pedírselo al modelo, muchas más.

DOS VÍAS, HASTA TRES INTENTOS: el prompt del sistema, el corto y otra vez el del sistema.
El del sistema avisa de lo que falla y pide `sorry` ante la duda; el corto son cinco
líneas. Fallan distinto —204 `sorry` y 17 errores contra 122 y 122— y los errores son lo
que el sistema sabe reparar. El corto cuesta menos de la mitad.

LO MEDIDO, sin gastar (`scripts/varios_intentos.py`), sobre las mismas 392 consultas:
verificadas y fieles, 153 con un intento y 192 con esto. De 0,0028 a 0,0051 $ por consulta.

Se repite si Lean no verificó, o si lo verificado no es lo preguntado a juicio del segundo
modelo. Un intento nuevo no ve los anteriores: es otra tirada, no una corrección. Y no
puede colar una prueba falsa: quien acepta sigue siendo Lean.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from nucleo.lean.client import LeanResultStatus
from nucleo.lean.forma import enunciado_vacuo, es_refutacion, prueba_algo

#: Pasado este tiempo no se empieza otro intento. La mediana de una consulta en las
#: campañas con Haiku es de 51 s y el máximo de 193: el tope solo corta lo atascado.
TOPE_PARA_REPETIR_S = 240

SISTEMA, CORTA = "sistema", "corta"
#: por qué vía va cada intento
VIAS = (SISTEMA, CORTA, SISTEMA)

#: LA VÍA CORTA es, letra por letra, el prompt del «modelo solo» con el que se midió: el
#: guion de la línea base lo importa de aquí, para que no acaben siendo dos.
VIA_CORTA_SISTEMA = (
    "You are a Lean 4 expert working with Mathlib. "
    "You formalize mathematical statements and prove them."
)
VIA_CORTA = (
    "Formalize and prove the following statement in Lean 4 with Mathlib.\n\n"
    "STATEMENT: %s\n\n"
    "Write ONLY ONE Lean 4 code block. Nothing else.\n"
    "The code must be self-contained, with the imports it needs.\n"
    "Write the claim as a `theorem` or `lemma`.\n"
    "If you do not know the full proof, use `sorry` as a placeholder."
)


@dataclass
class Intento:
    codigo: str
    result: Any
    numero: int = 1
    mathlib_entero: bool = False
    rondas: int = 0
    compuesta: Optional[str] = None
    por_la_cascada: bool = False
    #: las tácticas que la cerraron buscando en toda Mathlib, tras el último intento
    en_toda_mathlib: list = field(default_factory=list)
    #: (mensaje, confianza, valor) de la cascada cuando quedan `sorry`
    sorry: tuple = ("", 0.3, -0.3)
    reparacion: str = ""
    desconocidos: list = field(default_factory=list)
    actuaron: dict = field(default_factory=dict)
    #: "" lo escribió el modelo · "pregunta" la prueba guardada de esta pregunta ·
    #: "enunciado" el modelo lo enunció y la prueba salió de la memoria
    de_memoria: str = ""
    #: lo guardado, si `de_memoria`
    recordado: dict = field(default_factory=dict)
    #: el segundo modelo: ¿es lo preguntado? None si no lo dijo
    fiel: Optional[bool] = None
    motivo: str = ""

    @property
    def verifica(self) -> bool:
        """Lean lo aceptó y demuestra algo (lo preguntado o su negación)."""
        return bool(self.result.is_success and prueba_algo(self.codigo)
                    and not enunciado_vacuo(self.codigo))

    @property
    def rango(self) -> int:
        """Cuál se entrega si hay varios. A igual rango, el primero."""
        if self.verifica:
            return 3 if self.fiel is False else 4
        return {LeanResultStatus.SORRY: 2, LeanResultStatus.SUCCESS: 1,
                LeanResultStatus.ERROR: 1}.get(self.result.status, 0)

    @property
    def pide_otro(self) -> bool:
        """¿Se repite? Un `timeout` o un servidor sin Lean no se arreglan repitiendo."""
        if self.result.status in (LeanResultStatus.TIMEOUT, LeanResultStatus.NOT_AVAILABLE):
            return False
        return self.rango < 4

    @property
    def se_puede_juzgar(self) -> bool:
        """El juez compara el teorema con la pregunta: en una refutación dirían lo
        contrario a propósito, y sin prueba no hay sello que matizar."""
        return self.verifica and not es_refutacion(self.codigo)

    def en_breve(self) -> dict:
        """Para el panel del alumno y para la traza."""
        return {"numero": self.numero, "estado": self.result.status.name,
                "verifica": self.verifica, "fiel": self.fiel, "motivo": self.motivo,
                "rondas": self.rondas, "de_memoria": self.de_memoria,
                "en_toda_mathlib": list(self.en_toda_mathlib)}


def el_mejor(intentos: list) -> Intento:
    return max(intentos, key=lambda i: (i.rango, -i.numero))
