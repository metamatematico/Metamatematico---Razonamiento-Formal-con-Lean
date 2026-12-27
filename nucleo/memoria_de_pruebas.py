# -*- coding: utf-8 -*-
"""Lo que el sistema recuerda de una consulta a otra: pruebas y opiniones.

POR QUÉ (27-12-2026)
--------------------
El sistema no aprendía nada con el uso. Los botones 👍/👎 cambiaban un número en
memoria que nadie leía ni guardaba, y una pregunta repetida pagaba otra vez al
modelo, con la posibilidad de que esta vez saliera peor. El usuario: «hagamos que
el sistema haga lo que aún no hace».

QUÉ SE RECUERDA, Y PARA QUÉ
---------------------------
  · Cada prueba que Lean verificó, con su pregunta. Si la pregunta se repite, no se
    vuelve a formalizar: Lean COMPRUEBA OTRA VEZ la prueba guardada, y si pasa, se
    entrega. Si otro intento llega al mismo enunciado y no sabe probarlo, se le da
    la prueba guardada, y también la decide Lean.
  · Lo que la persona contestó a «¿es lo que preguntaste?». Con un «no», esa prueba
    no se vuelve a servir, y la próxima vez al modelo se le dice qué enunciado no era.

LO QUE NO HACE
--------------
No entrena nada y no generaliza: una pregunta parecida no recibe la prueba de otra.
Se midió recordar por CONCEPTOS y no se distinguía del azar (p = 0,052, 11-2026).
Y no decide nada: todo lo que sale de aquí pasa por Lean antes de llegar al alumno.

PRIVADO. Vive en `data/grabaciones/`, que git ignora: son las preguntas de quien
usa la app. Solo la enciende la app (`Nucleo.recordar_pruebas`): si las campañas de
medición la leyeran, medirían la memoria y no el sistema.
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import time
import unicodedata
import uuid
from typing import Optional

from nucleo.lean.forma import clave_del_enunciado, enunciado

logger = logging.getLogger(__name__)


def ruta_por_defecto() -> str:
    from nucleo.rutas import RAIZ
    return str(RAIZ / "data" / "grabaciones" / "memoria_de_pruebas.jsonl")


def clave_de_la_pregunta(texto: str) -> str:
    """La pregunta con los espacios igualados y sin el saludo ni los signos de los
    extremos. NO se pasa a minúsculas: `G` y `g` son dos letras en matemáticas, y
    confundir dos preguntas serviría la prueba de otra con sello de verificada."""
    from nucleo.peticion import sin_cortesia
    t = unicodedata.normalize("NFC", sin_cortesia(texto or ""))
    t = " ".join(t.split()).strip(" .¿?¡!")
    return t[:1].lower() + t[1:]


class MemoriaDePruebas:
    """Un fichero al que solo se añade. La última opinión de cada prueba manda."""

    def __init__(self, ruta: Optional[str] = None):
        self.ruta = str(ruta or ruta_por_defecto())
        self._firma = None
        self._filas: dict = {}

    # ── leer ─────────────────────────────────────────────────────────────
    def filas(self) -> dict:
        """{id: prueba}, con su opinión puesta. Se relee solo si cambió el fichero."""
        try:
            st = os.stat(self.ruta)
        except OSError:
            self._firma, self._filas = None, {}
            return {}
        firma = (st.st_mtime_ns, st.st_size)
        if firma != self._firma:
            filas: dict = {}
            with io.open(self.ruta, encoding="utf-8") as fh:
                for linea in fh:
                    try:
                        d = json.loads(linea)
                    except ValueError:
                        continue            # una línea a medias no tumba las demás
                    if d.get("tipo") == "prueba":
                        filas[d["id"]] = d
                    elif d.get("tipo") == "opinion" and d.get("id") in filas:
                        filas[d["id"]]["es_lo_que_pregunte"] = d.get("vale")
            self._firma, self._filas = firma, filas
        return self._filas

    @staticmethod
    def _se_puede_servir(f: dict) -> bool:
        """Lo que la persona dijo manda sobre el segundo modelo."""
        vale = f.get("es_lo_que_pregunte")
        return bool(vale) if vale is not None else f.get("fiel") is not False

    def de_la_pregunta(self, pregunta: str) -> Optional[dict]:
        """La última prueba verificada de ESTA pregunta que se pueda servir."""
        k = clave_de_la_pregunta(pregunta)
        for f in reversed(list(self.filas().values())):
            if k and f.get("clave_pregunta") == k and self._se_puede_servir(f):
                return f
        return None

    def del_enunciado(self, codigo: str) -> Optional[dict]:
        """Una prueba guardada del mismo enunciado de Lean. Aquí la opinión no
        cuenta: si el enunciado es el mismo, su prueba vale para él."""
        k = clave_del_enunciado(codigo)
        for f in reversed(list(self.filas().values())):
            if k and f.get("clave_enunciado") == k:
                return f
        return None

    def rechazados(self, pregunta: str) -> list:
        """Los enunciados que la persona dijo que NO eran lo que preguntaba."""
        k, out = clave_de_la_pregunta(pregunta), []
        for f in self.filas().values():
            if k and f.get("clave_pregunta") == k and f.get("es_lo_que_pregunte") is False:
                e = enunciado(f.get("codigo", ""))
                if e and e not in out:
                    out.append(e)
        return out[-3:]

    # ── escribir ─────────────────────────────────────────────────────────
    def _apunta(self, fila: dict) -> bool:
        from nucleo.llm.contador import _cerrojo
        try:
            os.makedirs(os.path.dirname(self.ruta), exist_ok=True)
            with _cerrojo(self.ruta + ".cerrojo"):
                with io.open(self.ruta, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
            return True
        except Exception:                                       # noqa: BLE001
            # recordar no puede romper una respuesta ya verificada
            logger.warning("no se pudo guardar en la memoria de pruebas", exc_info=True)
            return False

    def guarda(self, *, pregunta: str, codigo: str, veredicto: str, explicacion: str = "",
               fiel: Optional[bool] = None, modelo: str = "", area: str = "") -> str:
        """Guarda una prueba verificada y devuelve su id; "" si no se guardó."""
        k = clave_de_la_pregunta(pregunta)
        if not k or not (codigo or "").strip():
            return ""
        fila = {"tipo": "prueba", "id": uuid.uuid4().hex[:12],
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "pregunta": (pregunta or "")[:4000], "clave_pregunta": k,
                "clave_enunciado": clave_del_enunciado(codigo), "codigo": codigo,
                "veredicto": veredicto, "explicacion": explicacion, "fiel": fiel,
                "modelo": modelo, "area": area}
        return fila["id"] if self._apunta(fila) else ""

    def opina(self, id_: str, vale: bool) -> bool:
        """Lo que la persona contesta a «¿es lo que preguntaste?»."""
        if id_ not in self.filas():
            return False
        return self._apunta({"tipo": "opinion", "id": id_, "vale": bool(vale),
                             "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})


#: la etiqueta de los enunciados rechazados en el prompt de formalización
def bloque_de_rechazados(enunciados: list) -> str:
    if not enunciados:
        return ""
    return ("- The author of this question already rejected these formalizations: they say\n"
            "  something else. Do NOT state any of them again; read the question afresh:\n"
            + "".join("```lean\n%s\n```\n" % re.sub(r"\s+$", "", e) for e in enunciados))
