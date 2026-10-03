# -*- coding: utf-8 -*-
"""La cadena de una prueba, paso a paso, para el alumno.

UNA PRUEBA ES UNA CADENA
------------------------
En Lean un teorema es un término cuyo tipo es la proposición que afirma, y el
kernel comprueba que el término tiene ese tipo. Una prueba por tácticas
construye ese término paso a paso: cada táctica toma los objetivos que hay
—hipótesis ⊢ meta— y deja otros, y la prueba termina cuando no queda ninguno.
Esa sucesión ES la cadena lógica que el alumno tiene que ver: de dónde se
partió, qué se hizo en cada paso, con qué hecho de la biblioteca —y qué dice
ese hecho—, y qué quedó por demostrar. Que cada eslabón lo comprobó Lean es lo
que la hace consistente.

Este módulo pide esa cadena a la sesión de Lean (`SesionLean.pasos`, el
`allTactics` del REPL) sobre una prueba ya verificada. No certifica nada: el
sello de verificado sigue saliendo del fichero, como en todo el sistema.

LA NARRATIVA CONJUNTISTA, Y EL TERCERO EXCLUIDO
-----------------------------------------------
Lean imprime los objetivos con la notación de conjuntos —∈, ∪, ∩, ᶜ, ⊆—, así
que la cadena se lee en la narrativa del estudiante aunque Lean construya
sobre tipos. Y cada paso dice si razonó CLÁSICAMENTE: si alguna constante que
usó es de `Classical` —el tercero excluido, la reducción al absurdo, la doble
negación—. Se mira el paso y no la lista de axiomas de los lemas de Mathlib,
que dicen «clásico» casi siempre porque sus pruebas pasan por estructuras
clásicas (`Set.inter_compl_self` depende de `Classical.choice` y su
enunciado no lo necesita: ver `MetamathProver/Verdad/Narrativa.lean`).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Optional

#: el comando que pide a Lean el enunciado de cada hecho usado: de un TEOREMA,
#: la proposición que afirma; de un constructor de la lógica —`Or.inl`,
#: `And.intro`—, la regla que es. `ci.type` impreso es exactamente eso.
AYUDANTE = """open Lean Elab Command in
elab "#metamat_enunciados " ns:str* : command => do
  for n in ns do
    let some ci := (← getEnv).find? n.getString.toName | continue
    match ci with
    | .thmInfo _ => logInfo m!"ENUNCIADO teorema {n.getString} : {ci.type}"
    | .ctorInfo _ => logInfo m!"ENUNCIADO regla {n.getString} : {ci.type}"
    | _ => pure ()
"""

#: lo que una prueba por reescritura usa POR DEBAJO —congruencia, transitividad
#: e igualdad trivial—. Es la lógica de la igualdad, no un hecho que el alumno
#: tenga que ver en cada paso.
TUBERIA = frozenset({
    "congrArg", "congr", "congrFun", "Eq.trans", "Eq.symm", "Eq.mpr", "Eq.mp",
    "Eq.refl", "rfl", "id", "of_eq_true", "eq_self", "eq_true", "propext",
    "Iff.rfl", "Iff.refl", "implies_congr", "forall_congr", "iff_self",
})

_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_'.₀-₉]*")


def _citados(tactica: str) -> list:
    """Los nombres que la táctica escribe: `simp only [Set.mem_union]`,
    `exact Or.inl ha`. Los que no son constantes —`ha`, `exact`— se caen solos
    al preguntar a Lean."""
    vistos = []
    for x in _IDENT.findall(tactica):
        if x not in vistos:
            vistos.append(x)
    return vistos


@dataclass
class Paso:
    numero: int
    tactica: str
    antes: str
    despues: list = field(default_factory=list)
    lemas: list = field(default_factory=list)
    clasico: list = field(default_factory=list)
    linea: int = 0
    columna: int = 0


def _es_atomica(t: dict) -> bool:
    """Una táctica con salto de línea es un bloque —`constructor` con sus
    viñetas, un `·`—: sus pasos ya vienen sueltos en la lista."""
    return "\n" not in (t.get("tactic") or "")


def cadena(sesion, codigo: str, env=None) -> dict:
    """La cadena de `codigo`, que tiene que compilar. `env`: el entorno con
    la cabecera cargada (`sesion.cabecera()`)."""
    r = sesion.pasos(codigo, env=env)
    if r.clase == "error":
        return {"ok": False, "error": r.error or "la prueba no elabora", "pasos": []}
    tacticas = [t for t in (r.crudo.get("tactics") or []) if _es_atomica(t)]
    pasos, usados = [], []
    for i, t in enumerate(tacticas, 1):
        p = Paso(numero=i, tactica=t.get("tactic", "").strip(),
                 antes=(t.get("goals") or "").strip(),
                 linea=(t.get("pos") or {}).get("line", 0),
                 columna=(t.get("pos") or {}).get("column", 0))
        cs = [str(c) for c in (t.get("usedConstants") or [])]
        p.clasico = sorted({c for c in cs if c.startswith("Classical.")})
        # primero lo que el paso CITA, después lo que usó por debajo
        p.lemas = _citados(p.tactica) + [c for c in cs if c not in TUBERIA]
        for c in p.lemas:
            if c not in usados:
                usados.append(c)
        ps = t.get("proofState")
        if ps is not None:
            ra = sesion.tactica(p.tactica, ps)
            p.despues = list(ra.objetivos) if ra.ok else []
        pasos.append(p)
    # los enunciados: solo de lo que es TEOREMA —un lema, con la proposición
    # que afirma—; las definiciones e instancias que usó la táctica no se
    # enseñan como «hechos usados»
    enunciados = {}
    if usados:
        # cada comando del REPL deja un entorno NUEVO: el ayudante solo existe
        # en el que devuelve su propia definición
        ra = sesion.comando(AYUDANTE, env=env)
        # como CADENAS: `fun`, `only` o `exact` son palabras clave de Lean, y
        # como identificadores cortaban la lista y se perdía lo que venía detrás
        re_ = sesion.comando("#metamat_enunciados " + " ".join(json.dumps(u) for u in usados),
                             env=ra.env if ra.env is not None else env)
        for m in re_.mensajes:
            d = str((m or {}).get("data") or "")
            if d.startswith("ENUNCIADO "):
                clase, _, resto = d[len("ENUNCIADO "):].partition(" ")
                nombre, _, tipo = resto.partition(" : ")
                enunciados[nombre.strip()] = (clase, " ".join(tipo.split()))
    for p in pasos:
        vistos, lemas = set(), []
        for c in p.lemas:
            if c in enunciados and c not in vistos and c not in TUBERIA:
                vistos.add(c)
                lemas.append({"nombre": c, "clase": enunciados[c][0],
                              "enuncia": enunciados[c][1]})
        p.lemas = lemas
    return {"ok": True, "pasos": [asdict(p) for p in pasos],
            "clasica": any(p.clasico for p in pasos)}


def explicar(c: dict) -> str:
    """La cadena en castellano, paso por paso, para el alumno."""
    if not c.get("ok"):
        return "No se pudo obtener la cadena: %s" % c.get("error")
    out = []
    for p in c["pasos"]:
        out.append("Paso %d · `%s`" % (p["numero"], p["tactica"]))
        out.append("  se tenía:  %s" % (p["antes"].replace("\n", "\n             ") or "—"))
        if p["despues"]:
            out.append("  queda:     %s" % "\n             ".join(
                g.replace("\n", "\n             ") for g in p["despues"]))
        else:
            out.append("  queda:     nada: este objetivo está demostrado")
        for l in p["lemas"]:
            out.append("  %s %s — %s" % ("regla:    " if l.get("clase") == "regla" else "usa:      ",
                                         l["nombre"], l["enuncia"]))
        if p["clasico"]:
            out.append("  CLÁSICO:   este paso usa %s (tercero excluido / absurdo)"
                       % ", ".join(p["clasico"]))
        out.append("")
    out.append("La prueba %s razonamiento clásico." % (
        "usa" if c.get("clasica") else "no usa"))
    return "\n".join(out)
