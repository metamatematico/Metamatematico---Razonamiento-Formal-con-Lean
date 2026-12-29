# -*- coding: utf-8 -*-
"""La prueba de un paso, escrita por el modelo y comprobada por Lean (28-12-2026).

POR QUÉ
-------
Las tácticas automáticas cierran lo que sale en una línea. Un paso normal de un artículo pide
abrir una definición, tomar un elemento y encadenar dos o tres cosas. De los 8 pasos que contaron
en la medida (`data/piloto_definiciones_2026-12-28.json`), las tácticas no cerraron ninguno.

EL ENUNCIADO NO LO TOCA EL MODELO
---------------------------------
Lo monta Python, como siempre (`formal.declaracion`): lo que dice el paso, con lo que la persona
tiene delante. El modelo entrega solo lo que va detrás de `:= by`, ve los errores de Lean y lo
corrige (dos veces como mucho). Nada de `sorry`, axiomas, búsquedas, código que se ejecuta ni otra
orden detrás de la prueba (`para_lean`); y lo que Lean acepta en la sesión se vuelve a compilar
en el fichero final, como todo.

QUÉ DICE Y QUÉ NO
-----------------
Que Lean lo acepte dice que el paso SALE de lo que tiene delante. No dice que salga por la razón
que da la persona, ni que sea inmediato: la prueba puede hacer un trabajo que el texto no hace.
Por eso el paso lleva su propio rótulo, se dice de cuántas líneas es y se enseña la prueba.

Si el modelo contesta que no se puede («IMPOSIBLE: falta…»), se dice como lo que es: su opinión.
"""
from __future__ import annotations

import logging
import re
import textwrap
import time
from dataclasses import asdict
from typing import Optional

from nucleo.lean.filtro import mirar
from nucleo.revisor import decidir as dec
from nucleo.revisor import formal as fo
from nucleo.revisor.formal import Declaracion, declaracion, existe
from nucleo.revisor.hoja import _COMENTARIO, bloque_de_codigo, errores_de, pide

logger = logging.getLogger(__name__)

ESTADO = "se_sigue_con_prueba"
#: cuántas veces corrige el modelo lo que Lean no aceptó
RONDAS = 2
#: el tope de esta pasada (segundos), aparte del de decidir: lo que no llega a mirarse se queda
#: como estaba
TIEMPO = 600

SISTEMA_PROBAR = ("Escribes demostraciones de Lean 4 con Mathlib. Respondes solo con el cuerpo de "
                  "cada prueba, en el formato que se te pide, sin texto alrededor.")

PROMPT_PROBAR = """Demuestra en Lean 4 (Mathlib de 2026, `import Mathlib` cargado) los teoremas de abajo. Son los pasos de una demostración de un documento: cada uno lleva, como hipótesis, todo lo que el paso tiene delante.

Las definiciones del documento, ya cargadas:
```lean
{hoja}
```

Para cada teorema devuelve SOLO el cuerpo de su prueba —las tácticas que van detrás de `:= by`—, así:

### p3
```lean
intro x hx
exact h x hx
```

Reglas:
- Los enunciados no se tocan y no se repiten. Las hipótesis se usan por su nombre.
- Una noción de la hoja no se abre sola: `unfold Nombre at *`, `simp only [Nombre] at *`, `obtain ⟨a, ha⟩ := h` o `show …`.
- Nada de `sorry`, `admit`, `axiom`, `native_decide`, `exact?` ni `apply?`. Si no recuerdas el nombre exacto de un lema de Mathlib, demuestra lo que dice con un `have`, o usa `simp`, `aesop`, `omega`, `linarith`, `nlinarith`, `positivity`, `gcongr`, `ring`, `abel`, `module`, `grind`.
- Pasos cortos con `have … := by …` antes que un término largo. Sangría de dos espacios.
- Si un teorema NO se puede demostrar con lo que tiene delante, pon `### p3` y en vez del bloque una línea `IMPOSIBLE: qué falta`.

{teoremas}"""

PROMPT_OTRA_VEZ = """

Ya lo intentaste y Lean no aceptó esto. Devuelve, en el mismo formato, SOLO los que siguen, corregidos (si el camino no va, prueba otro):

{fallos}"""

_SECCION = re.compile(r"(?m)^#{2,4}\s*`?([A-Za-z]\w*)`?[^\n]*\n")


def leer_pruebas(texto: str, ids) -> dict:
    """{id: ("cuerpo", código) | ("imposible", motivo)} de la respuesta del modelo."""
    out, cortes = {}, list(_SECCION.finditer(texto or ""))
    for k, m in enumerate(cortes):
        pid = m.group(1)
        if pid not in ids:
            continue
        cuerpo = texto[m.end():cortes[k + 1].start() if k + 1 < len(cortes) else len(texto)]
        imp = re.search(r"IMPOSIBLE\s*:?\s*([^\n]*)", cuerpo)
        if "```" not in cuerpo and imp:
            out[pid] = ("imposible", imp.group(1).strip())
            continue
        c = textwrap.dedent(bloque_de_codigo(cuerpo)).strip("\n")
        if re.match(r"\s*(?:theorem|lemma|example)\b", c) and ":= by" in c:
            c = textwrap.dedent(c.split(":= by", 1)[1].strip("\n"))
        c = re.sub(r"^\s*(?::=\s*)?by\b[ \t]*\n?", "", c) if re.match(r"\s*(?::=\s*)?by\b", c) else c
        if c.strip():
            out[pid] = ("cuerpo", textwrap.dedent(c).strip("\n"))
    return out


_NO_EN_PRUEBAS = re.compile(r"\b(?:sorry|admit|native_decide|sorryAx|ofReduceBool)\b|"
                            r"\b(?:exact|apply|rw|simp)\?")
#: LO QUE ABRE OTRA ORDEN (28-12-2026). En Lean una orden puede empezar en cualquier columna: detrás
#: de `exact h`, un `instance …` acaba la prueba y declara algo que cambia cómo se lee lo de detrás
#: en el fichero. Son palabras reservadas: ninguna puede ser un nombre. `open … in` y
#: `set_option … in` sí van dentro de una prueba
_OTRA_ORDEN = re.compile(
    r"(?<![\w.'])(?:axiom|theorem|lemma|example|def|abbrev|instance|opaque|structure|class|"
    r"inductive|attribute|notation3?|infix[lr]?|prefix|postfix|variable|universe|namespace|section|"
    r"end|export|mutual|initialize|deriving|noncomputable|private|protected|local)\b(?!')|@\[|"
    r"(?<![\w.'])(?:open|set_option)\b(?![^\n]*\bin\b)|^\s*#", re.M)


def para_lean(prueba: str) -> tuple:
    """(la prueba que va a Lean, lo que trae y no puede traer, o «»). Lo que se ejecuta, por la
    misma lista que todo lo demás (`lean/filtro.py`): el modelo ha leído un documento que puede ser
    de otro. En un comentario no cuenta, y ahí se tapa."""
    texto, malos = mirar(prueba, ((_NO_EN_PRUEBAS, ""), (_OTRA_ORDEN, "")))
    m = _NO_EN_PRUEBAS.search(texto) or _OTRA_ORDEN.search(texto)
    return texto, "`%s`" % m.group(0).strip() if m else " y ".join(malos)


_DESCONOCIDO = re.compile(r"(?:Unknown (?:identifier|constant)|does not contain) `([^`]+)`")


def pistas(sesion, env, error: str, cuantas: int = 4) -> str:
    """Los nombres de Mathlib que más se parecen a los que Lean no conoce, con su firma dicha
    por Lean. Sin esto, el modelo solo sabe que el nombre no existe y vuelve a adivinar."""
    from nucleo.lean.nombres import parecidos
    out = []
    for n in list(dict.fromkeys(_DESCONOCIDO.findall(error or "")))[:3]:
        if "." not in n and "_" not in n:
            continue                        # una variable suelta, no un lema
        for c in parecidos(n, cuantas):
            r = sesion.comando("#check @%s" % c, env=env)
            t = " ".join(str((r.mensajes or [{}])[0].get("data") or "").split()) if r.mensajes else ""
            if t and r.clase != "error":
                out.append(t[:260])
    return ("\nEn Mathlib existen:\n" + "\n".join(dict.fromkeys(out))) if out else ""


def lineas_de(prueba: str) -> int:
    """Cuántas líneas tiene, sin contar las vacías ni los comentarios."""
    return sum(1 for l in _COMENTARIO.sub("", prueba or "").splitlines() if l.strip())


def pendientes(lect, f, decisiones: dict) -> list:
    """[(id, nombre para el modelo, declaración, lo que dice el texto, su razón)] de lo que
    las tácticas no decidieron: los pasos, y que juntos den la conclusión o cierren un caso."""
    por_id, out = {p.id: p for p in lect.pasos}, []
    for k, d in decisiones.items():
        # lo que choca con algo que puso el sistema se demostraría de cualquier forma
        if d.estado != "no_decidido" or not d.declaracion \
                or (d.nota or "").startswith(dec.NOTA_CHOCA[:40]):
            continue
        p = por_id.get(k)
        if p is not None:
            decl = declaracion(lect, f, k, "maximo")
            if f.pasos[k].nuevas:               # también un «afirma» que saca un objeto
                decl.prop = existe(f.pasos[k])
            dice, porque = p.cita or p.afirma, p.porque
        else:
            decl = dec._decl(d.declaracion)
            dice, porque = dec.frase_de_estructura(k), ""
            if k == "pegamento":
                dice = "%s: %s" % (dice, lect.conclusion)
        out.append((k, re.sub(r"\W", "_", k), decl, " ".join((dice or "").split())[:600],
                    " ".join((porque or "").split())[:600]))
    return out


def _teorema(nombre: str, decl: Declaracion, dice: str, porque: str) -> str:
    return "### %s\nEl texto dice: «%s»%s\n```lean\n%s := by\n```" % (
        nombre, dice, (" — porque: «%s»" % porque) if porque else "", decl.firma())


def _demuestra_lo_contrario(sesion, env, decl: Declaracion, prueba: str) -> bool:
    """¿Demuestra la MISMA prueba `False`? Entonces no sale del paso: sale de que lo de delante
    se contradice, y no cuenta. Las tácticas de `decidir.VACUIDAD` ya lo miraron, pero el modelo
    puede ver una contradicción que ellas no ven."""
    d = Declaracion(decl.id, decl.nombre + "_nada", decl.binders, "False", decl.contexto)
    return dec._limpia(sesion.comando(dec._cmd(d.texto(prueba)), env=env))


def _se_contradice(k: str, decl: Declaracion, prueba: str, f) -> "dec.Decision":
    """El paso cuyo contexto da `False` con esa prueba, y con qué: lo que la prueba nombra es
    lo que falla. Casi siempre es una cita o una definición que no quedó en Lean como está en
    el documento, y saber cuál es más útil que un «no decidido»."""
    fuentes = {c[0]: c[2] for c in f.citados if len(c) > 2 and c[2]}
    con = [("«%s»" % fuentes[b.nombre]) if b.nombre in fuentes else b.nombre
           for b in decl.binders if b.rol not in ("var", "objeto", "abstracto")
           and dec._nombra(prueba, b.nombre)]
    return dec.Decision(
        id=k, estado="vacuo", tactica=prueba, declaracion=asdict(Declaracion(
            k, decl.nombre + "_nada", decl.binders, "False", decl.contexto)),
        nota="Lo que este paso tiene delante se contradice%s: cualquier cosa se sigue de ahí, "
             "así que no cuenta. Si tu texto no se contradice, una cita o una definición no "
             "quedó en Lean como está en tu documento."
             % ((" (%s)" % ", ".join(dict.fromkeys(con))) if con else ""))


def _mirar_en_los_demas(sesion, env, lect, f, decisiones: dict, pruebas: list,
                        limite: float) -> list:
    """LA CONTRADICCIÓN QUE EL MODELO VIO EN UN PASO, EN LOS DEMÁS QUE SE SIGUEN (28-12-2026).
    Una cita falsa está delante de todos: en el piloto, el modelo la usó en dos pasos y a los
    otros dos, con la misma cita, Lean los daba por buenos. Los ids que dejan de contar."""
    fuera = []
    for k, d in list(decisiones.items()):
        if d.estado not in dec.BIEN or not d.declaracion or time.time() > limite \
                or k.startswith("contradiccion:") or dec._dentro_de_absurdo(lect, k):
            continue
        decl = dec._decl(d.declaracion)
        for prueba in pruebas:
            if _demuestra_lo_contrario(sesion, env, decl, prueba):
                decisiones[k] = _se_contradice(k, decl, prueba, f)
                fuera.append(k)
                break
    return fuera


async def escribir(nucleo, sesion, env, lect, f, hoja, decisiones: dict,
                   limite: Optional[float] = None, rondas: int = RONDAS) -> tuple:
    """(lo que pasó, gasto). Cambia las `decisiones` de los pasos que cierra.

    Lo que pasó: {"pedidos": [ids], "cerrados": [ids], "imposibles": {id: motivo},
    "contradichos": [ids], "llamadas": n, "error": "…"}; `None` si no había nada que pedir."""
    from nucleo.llm.contador import gasto_de_la_consulta
    abiertos = pendientes(lect, f, decisiones)
    if not abiertos:
        return None, None
    limite = limite or (time.time() + TIEMPO)
    dicho = {"pedidos": [x[0] for x in abiertos], "cerrados": [], "imposibles": {},
             "contradichos": [], "llamadas": 0, "error": ""}
    fallos: dict = {}
    dan_falso: list = []                    # las pruebas de `False` que dio el modelo
    with gasto_de_la_consulta() as gasto:
        try:
            for ronda in range(rondas + 1):
                if not abiertos or time.time() > limite:
                    break
                prompt = PROMPT_PROBAR.format(
                    hoja=hoja.codigo() or "-- (ninguna)",
                    teoremas="\n\n".join(_teorema(n, d, dice, porque)
                                         for _k, n, d, dice, porque in abiertos))
                if ronda:
                    prompt += PROMPT_OTRA_VEZ.format(fallos="\n\n".join(
                        "### %s\n```lean\n%s\n```\nError de Lean:\n%s" % ((n,) + fallos[k])
                        if k in fallos else "### %s\n(no diste ninguna prueba)" % n
                        for k, n, _d, _di, _po in abiertos))
                dicho["llamadas"] += 1
                dichas = leer_pruebas(fo.normalizar_letras(await pide(
                    nucleo, prompt, SISTEMA_PROBAR, 20000))[0], {x[1] for x in abiertos})
                quedan = []
                for x in abiertos:
                    k, nombre, decl = x[0], x[1], x[2]
                    clase, que = dichas.get(nombre, ("nada", ""))
                    if clase == "imposible":
                        dicho["imposibles"][k] = que        # no se insiste
                        continue
                    quedan.append(x)
                    if clase == "nada" or time.time() > limite:
                        continue
                    que, malo = para_lean(que)
                    if malo:
                        fallos[k] = (que, "trae %s, que no se admite: aquí va solo la prueba, sin "
                                          "`sorry`, búsquedas ni otras órdenes" % malo)
                        continue
                    r = sesion.comando(dec._cmd(decl.texto(que)), env=env)
                    if not dec._limpia(r):
                        e = errores_de(r, 900)
                        fallos[k] = (que, e + pistas(sesion, env, e))
                        continue
                    quedan.pop()
                    if not dec._dentro_de_absurdo(lect, k) and not k.startswith("contradiccion:") \
                            and _demuestra_lo_contrario(sesion, env, decl, que):
                        decisiones[k] = _se_contradice(k, decl, que, f)
                        dicho["contradichos"].append(k)
                        dan_falso.append(que)
                        continue
                    decisiones[k] = dec.Decision(id=k, estado=ESTADO, tactica=que,
                                                 declaracion=asdict(decl))
                    dicho["cerrados"].append(k)
                abiertos = quedan
        except Exception as e:                                  # noqa: BLE001
            # lo que ya cerró se queda; lo demás sigue como estaba, y se dice por qué
            logger.warning("revisor: se paró la pasada de pruebas (%s)", e)
            dicho["error"] = " ".join(str(e).split())[:300]
        if dan_falso:
            try:
                tambien = _mirar_en_los_demas(sesion, env, lect, f, decisiones, dan_falso, limite)
            except Exception as e:                              # noqa: BLE001
                logger.warning("revisor: no se miró la contradicción en los demás (%s)", e)
                tambien = []
            dicho["contradichos"] += tambien
            dicho["cerrados"] = [k for k in dicho["cerrados"] if k not in tambien]
    for k in [x[0] for x in abiertos if x[0] in fallos]:
        # la nota del paso solo hablaba de las tácticas (28-12-2026, la revisión de punta a punta)
        decisiones[k].nota = ("%s El modelo escribió después una prueba y Lean no la aceptó."
                              % (decisiones[k].nota or "")).strip()
    for k, motivo in dicho["imposibles"].items():
        # el motivo, al final: en el PDF la casilla se recorta, y se perdía qué hacer con él
        decisiones[k].nota = ("El modelo contestó que no se puede demostrar con lo que el paso "
                              "tiene delante. Es su opinión: Lean no la comprobó. Si tu texto "
                              "sí da lo que falta, mira cómo quedaron en Lean las definiciones y "
                              "las citas que usa.%s"
                              % (" Lo que dijo: «%s»." % motivo.rstrip(".") if motivo else ""))
    return dicho, gasto.a_dict()
