# -*- coding: utf-8 -*-
"""Qué constantes usó de verdad un fichero de Lean: se lo dice Lean.

POR QUÉ NO SE LEE EL TEXTO
--------------------------
Buscar identificadores en el código pierde lo que la notación esconde —`ℝ`,
`∑`, `‖x‖` no son `Real`, `Finset.sum`, `Norm.norm`— y todo lo que una táctica
usó por dentro: de un `simp` o un `exact?` el texto no dice qué lemas cerraron
la prueba. La prueba ELABORADA sí lo dice, y esa solo la tiene Lean.

LA ORDEN
--------
`ORDEN` va al final del fichero, detrás de la auditoría de axiomas
(`nucleo/lean/client.py::_AUDITORIA`), y recorre lo mismo que ella: todo lo
que el fichero dejó declarado en el entorno (`map₂`: lo de aquí, no lo
importado). De cada declaración dice las constantes de su enunciado y las de
su prueba; y de cada constante usada que no es del fichero, qué es: si es un
teorema de Mathlib, las constantes de SU enunciado, y si no, su clase.

    NLE-USA   declaración := T|D|O | [constantes del enunciado] | [constantes de la prueba]
    NLE-LEMA  teorema de Mathlib := [constantes de su enunciado]
    NLE-CLASE constante := D definición · P proyección de una clase o estructura
                           I tipo inductivo o estructura · C constructor
                           R recursor · A axioma · O otra cosa
    NLE-MODULO constante := el módulo que la declara
    NLE-DECODIFICACION-FIN

EL MÓDULO LO DICE LEAN (14-11-2026). Para enseñar al alumno en qué parte de
Mathlib vive lo que usó su prueba hace falta el módulo de cada constante. El
índice de nombres del repositorio lo sabe para los nombres cualificados, pero
con uno corto adivina —decía que `nhds` vive en
`Mathlib.Analysis.Normed.Operator.BoundedLinearMaps`—, y un informe que se
equivoca de sitio enseña un mapa falso. El entorno de Lean sabe de qué módulo
importado sale cada constante (`getModuleIdxFor?`), y no adivina.

Las instancias de clases y los nombres internos no se listan: son cómo Lean
resuelve la notación, no de qué habla el enunciado.

MENOS UNO (19-12-2026): cuando `simp` reescribe con un teorema de Mathlib, lo que
queda en la prueba es un auxiliar suyo, `Nat.cast_nonneg._simp_1`. Como su nombre es
interno no se listaba, y una prueba que usaba ese teorema parecía no usar ninguno:
61 veces en las 101 revisiones grabadas. Ahora se dice el teorema del que sale.

Si la marca final no llega, la lectura no se hizo y `leer` lo dice: quien
decodifica no enseña entonces una lectura a medias. A diferencia de la
auditoría, que esto falle NO cambia el veredicto: decide qué se enseña, no
qué está verificado.

Probado en Lean v4.29.0-rc4 (tmp/decod/prueba_1.lean, 10-11-2026).
"""
from __future__ import annotations

import re

MARCA_USA = "NLE-USA"
MARCA_LEMA = "NLE-LEMA"
MARCA_CLASE = "NLE-CLASE"
MARCA_MODULO = "NLE-MODULO"
MARCA_FIN = "NLE-DECODIFICACION-FIN"

ORDEN = (
    "#eval show Lean.Elab.Command.CommandElabM Unit from do\n"
    "  let env ← Lean.getEnv\n"
    "  let mut usados : Lean.NameSet := {}\n"
    "  for (n, ci) in env.constants.map₂.toList do\n"
    "    let en : Array Lean.Name := ci.type.getUsedConstants\n"
    "    let pr : Array Lean.Name := match ci.value? with\n"
    "      | some v => v.getUsedConstants\n"
    "      | none => #[]\n"
    "    for c in en do usados := usados.insert c\n"
    "    for c in pr do usados := usados.insert c\n"
    "    let clase := match ci with\n"
    '      | .thmInfo _ => "T"\n'
    '      | .defnInfo _ => "D"\n'
    '      | _ => "O"\n'
    '    Lean.logInfo m!"' + MARCA_USA + ' {n} := {clase} | {en.toList} | {pr.toList}"\n'
    "  for c in usados.toList do\n"
    "    if env.constants.map₂.contains c then continue\n"
    "    let c := match c with\n"
    '      | .str p s => if s.startsWith "_simp_" then p else c\n'
    "      | _ => c\n"
    "    if c.isInternal then continue\n"
    "    if Lean.Meta.isInstanceCore env c then continue\n"
    "    match env.getModuleIdxFor? c with\n"
    "    | some i => match env.header.moduleNames[i.toNat]? with\n"
    '      | some m => Lean.logInfo m!"' + MARCA_MODULO + ' {c} := {m}"\n'
    "      | none => pure ()\n"
    "    | none => pure ()\n"
    "    match env.find? c with\n"
    '    | some (.thmInfo t) => Lean.logInfo m!"' + MARCA_LEMA
    + ' {c} := {t.type.getUsedConstants.toList}"\n'
    "    | some (.defnInfo _) =>\n"
    '      if (env.getProjectionFnInfo? c).isSome then Lean.logInfo m!"' + MARCA_CLASE
    + ' {c} := P"\n'
    '      else Lean.logInfo m!"' + MARCA_CLASE + ' {c} := D"\n'
    '    | some (.inductInfo _) => Lean.logInfo m!"' + MARCA_CLASE + ' {c} := I"\n'
    '    | some (.ctorInfo _) => Lean.logInfo m!"' + MARCA_CLASE + ' {c} := C"\n'
    '    | some (.recInfo _) => Lean.logInfo m!"' + MARCA_CLASE + ' {c} := R"\n'
    '    | some (.axiomInfo _) => Lean.logInfo m!"' + MARCA_CLASE + ' {c} := A"\n'
    '    | _ => Lean.logInfo m!"' + MARCA_CLASE + ' {c} := O"\n'
    '  Lean.logInfo "' + MARCA_FIN + '"\n'
)

_USA = re.compile(r"^" + MARCA_USA + r" (.+?) := ([TDO]) \| \[(.*?)\] \| \[(.*)\]$")
_LEMA = re.compile(r"^" + MARCA_LEMA + r" (.+?) := \[(.*)\]$")
_CLASE = re.compile(r"^" + MARCA_CLASE + r" (.+?) := ([A-Z])$")
_MODULO = re.compile(r"^" + MARCA_MODULO + r" (.+?) := (\S+)$")


#: el auxiliar que deja `simp` al reescribir con un teorema: `X._simp_1` es `X`
_DE_SIMP = re.compile(r"^(.+)\._simp_\d+$")


def _de_origen(nombre: str, del_fichero: dict) -> str:
    """El teorema del que sale un auxiliar de `simp`; lo del propio fichero, tal cual."""
    m = _DE_SIMP.match(nombre)
    return m.group(1) if m and nombre not in del_fichero and m.group(1) not in del_fichero \
        else nombre


def _lista(texto: str) -> list:
    return [x.strip() for x in (texto or "").split(",") if x.strip()]


def es_de_la_orden(texto: str) -> bool:
    """¿Es este mensaje uno de los que escribe `ORDEN`?"""
    t = (texto or "").lstrip()
    return t.startswith((MARCA_USA, MARCA_LEMA, MARCA_CLASE, MARCA_MODULO, MARCA_FIN))


def leer(mensajes) -> dict:
    """Los mensajes de `ORDEN` → lo que Lean dijo, sin interpretar.

    `mensajes` son textos, o los dict de Lean con su `data`. Devuelve

        declaraciones  nombre -> {clase, enunciado: [...], prueba: [...]}
        lemas          teorema de Mathlib -> constantes de su enunciado
        clases         constante que no es teorema -> D, P, I, C, R, A u O
        modulos        constante usada -> el módulo que la declara
        completa       si llegó la marca final
    """
    crudo = {"declaraciones": {}, "lemas": {}, "clases": {}, "modulos": {},
             "completa": False}
    for m in mensajes or []:
        dato = m if isinstance(m, str) else (m or {}).get("data")
        texto = " ".join(str(dato or "").split())
        if texto == MARCA_FIN:
            crudo["completa"] = True
            continue
        a = _USA.match(texto)
        if a:
            crudo["declaraciones"][a.group(1)] = {
                "clase": a.group(2),
                "enunciado": _lista(a.group(3)),
                "prueba": _lista(a.group(4)),
            }
            continue
        a = _LEMA.match(texto)
        if a:
            crudo["lemas"][a.group(1)] = _lista(a.group(2))
            continue
        a = _CLASE.match(texto)
        if a:
            crudo["clases"][a.group(1)] = a.group(2)
            continue
        a = _MODULO.match(texto)
        if a:
            crudo["modulos"][a.group(1)] = a.group(2)
    suyas = crudo["declaraciones"]
    for d in suyas.values():
        for parte in ("enunciado", "prueba"):
            d[parte] = list(dict.fromkeys(_de_origen(n, suyas) for n in d[parte]))
    return crudo
