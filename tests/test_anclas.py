# -*- coding: utf-8 -*-
"""Guardian de la ficha de anclas (`data/anclas.json`): lo que Lean dice de
cada concepto y de cada flecha del grafo.

POR QUE
-------
Lo que Lean sabe del grafo —que nombres existen, que flechas tienen
contraparte, que conceptos son una categoria en Mathlib— estaba en dos sondas
sueltas que nadie volvia a correr. Y el 28 de septiembre de 2026, al
juntarlas, salio un fallo de los que este repositorio existe para no tener:
`brownian-motion` ofrecia al prompt `ProbabilityTheory.IsBrownianReal` como
«verificado». Estaba anotado aparte en `SIN_VERIFICAR_EN_ESTE_ARBOL`
precisamente para que no se ofreciera, pero nada leia esa tabla.

Estos tests leen la ficha SIN Lean. Si fallan porque el grafo cambio, la
ficha se rehace:

    python -m scripts.anclas --reusar    # cambiaron flechas (segundos)
    python -m scripts.anclas --sondear   # cambiaron nombres o Mathlib (Lean)

LAS DOS LISTAS DE ABAJO SON DECISIONES YA TOMADAS, cada una con su motivo. Una
flecha al reves o una categoria perdida no se arreglan solas: las decide una
persona. Lo que falla es lo que aparece NUEVO, y tambien lo que sigue en la
lista cuando ya no hace falta.
"""
import collections
import io
import json
import os
import re

import pytest

from nucleo.graph.huella import mathlib_fijada
from scripts.contrapartes_formales import cargar_grafo, nombres_por_concepto, _fichas

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FICHA = os.path.join(RAIZ, "data", "anclas.json")
NO_CONSTANTE = ("falta", "namespace", "error", "sin sondear")

#: Flechas que la sonda marca al reves y que SON CORRECTAS, revisadas una a una
#: el 28-09-2026. La sonda mide el orden de DEFINICION; el grafo sigue la
#: convencion (A) de `no_delgado.py` —a -> b pide un funtor I(b) -> I(a)—, y
#: en las inclusiones las dos cosas no coinciden.
#:
#: De las siete que marcaba el 27-09: dos eran analogia y traduccion, que no
#: son morfismos de orden (la sonda ya no las juzga); una salia por un nombre
#: que ofrecen los dos extremos (ya no cuenta); dos estaban al reves de verdad
#: y se invirtieron (`sheafed-space-complexes -> arithmetic-geometry`,
#: `homological-algebra-cat -> homological-algebra`). Quedaron estas dos.
#:
#: Y una tercera el 03-10-2026, que se ve desde que la sonda juzga tambien las
#: flechas de estudio: la de ensenanza que volvio el 02-10-2026 por decision
#: del usuario. Va al reves de la definicion a proposito.
INVERTIDAS_ACEPTADAS = {
    ("homological-algebra", "homological-algebra-cat"):
        "es la flecha de ensenanza restaurada el 02-10-2026, de tipo STUDY: en "
        "el orden de estudio el algebra homologica de modulos va antes que la "
        "categorica; Lean, que lee definiciones, la ve al reves porque "
        "`DerivedCategory` pide `[Abelian C]`, y por eso es de estudio y no de "
        "dependencia",
    ("zfc-classes", "zfc-sets"):
        "Mathlib define `Class := Set ZFSet`, de ahi «Class usa ZFSet»; pero "
        "el funtor que (A) pide existe: la inclusion `Class.ofSet`",
    ("field-extensions", "finite-fields"):
        "la evidencia pasa por `Field`, que finite-fields ofrece en conjuncion "
        "con `Fintype`; el funtor que (A) pide existe: un cuerpo finito es "
        "extension de su cuerpo primo (`FiniteField.instAlgebraExtension`), y "
        "`GaloisField` se define como cuerpo de descomposicion",
}

#: Conceptos cuya categoria TIENE Mathlib (con nombre propio, delgada de su
#: orden como dice el veredicto, o empaquetada con otro nombre). Una Mathlib
#: nueva que se la quite a alguno debe verse.
CON_CATEGORIA = frozenset({
    "abelian-groups", "affine-varieties", "algebraic-geometry",
    "algebraic-topology", "arithmetic-geometry", "cardinals", "cat-basics",
    "commutative-algebra", "derived-category", "field-extensions",
    "fol-metatheory", "formal-languages", "functors", "group-actions",
    "group-theory", "homological-algebra", "linear-algebra", "measure-theory",
    "module-theory", "monads", "ordinals", "partitions", "point-set-topology",
    "representation-theory", "ring-theory", "schemes",
    "sheafed-space-complexes", "simplex-category", "subgroups-cosets",
    "topos-theory", "turing-degrees",
})

_REHACER = "rehacer la ficha: python -m scripts.anclas --sondear"


@pytest.fixture(scope="module")
def ficha():
    assert os.path.exists(FICHA), "falta data/anclas.json; " + _REHACER
    return json.load(io.open(FICHA, encoding="utf-8"))


@pytest.fixture(scope="module")
def grafo():
    return cargar_grafo()


def _clase_por_nombre(ficha) -> dict:
    out = {}
    for c in ficha["conceptos"].values():
        out.update(c["nombres"])
    return out


# ── la ficha es la del sistema de hoy ──────────────────────────────────────
def test_la_ficha_es_de_la_mathlib_fijada(ficha):
    fijada = mathlib_fijada()
    if not fijada:
        pytest.skip("sin lake-manifest.json legible")
    assert ficha["mathlib"] == fijada, (
        "Mathlib cambio (%s -> %s): lo que la ficha dice de cada nombre es de "
        "la anterior; %s" % (ficha["mathlib"][:10], fijada[:10], _REHACER))


def test_la_ficha_ve_todos_los_nodos_de_hoy(ficha, grafo):
    vivos, vistos = set(grafo.skill_ids), set(ficha["conceptos"])
    assert vivos == vistos, {"sin ficha": sorted(vivos - vistos)[:10],
                             "retirados": sorted(vistos - vivos)[:10]}


def test_la_ficha_ve_todas_las_flechas_de_hoy(ficha, grafo):
    """Una flecha nueva sin ficha es una flecha que nadie ha comprobado que
    no este al reves."""
    vivas = collections.Counter(
        (m.source_id, m.target_id, m.morphism_type.name)
        for m in grafo.morphisms if m.morphism_type.name != "IDENTITY")
    vistas = collections.Counter((f["de"], f["a"], f["tipo"])
                                 for f in ficha["flechas"])
    faltan, sobran = vivas - vistas, vistas - vivas
    assert not faltan and not sobran, (
        "flechas sin ficha: %s · ya no estan: %s — python -m scripts.anclas "
        "--reusar" % (sorted(faltan)[:6], sorted(sobran)[:6]))


def test_cada_nombre_que_el_grafo_ofrece_esta_comprobado(ficha, grafo):
    from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB
    esperados = {sid: [n for n, _ in lista]
                 for sid, lista in nombres_por_concepto(grafo).items()}
    for nodo in NODOS_MATHLIB:
        esperados.setdefault(nodo.id, [x for x in nodo.nombres if x])
    sin = []
    for sid, noms in esperados.items():
        vistos = ficha["conceptos"].get(sid, {}).get("nombres", {})
        sin += ["%s: %s" % (sid, n) for n in noms
                if vistos.get(n, "sin sondear") == "sin sondear"]
    assert not sin, ("nombres que Lean no ha visto", sin[:10], _REHACER)


# ── lo que llega al prompt existe ──────────────────────────────────────────
def test_ningun_nombre_que_no_existe_llega_al_prompt(ficha, grafo):
    """El test de comportamiento: lo que `_nombres_mathlib` le da al modelo
    como verificado es, segun Lean, una constante de ESTA Mathlib."""
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    clases = _clase_por_nombre(ficha)
    malos = []
    for sid in sorted(grafo.skill_ids):
        ofrecido = Nucleo._nombres_mathlib(n, [sid]).get(sid, "")
        for pieza in re.split(r"[,+]", ofrecido):
            for nom in _fichas(pieza):
                if clases.get(nom, "sin sondear") in NO_CONSTANTE:
                    malos.append("%s ofrece %s (%s)"
                                 % (sid, nom, clases.get(nom, "sin sondear")))
    assert not malos, malos


def test_brownian_motion_ya_no_ofrece_un_nombre_de_otra_mathlib():
    """El caso concreto que destapo la ficha, por si la tabla se vacia."""
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    ofrecido = Nucleo._nombres_mathlib(n, ["brownian-motion"])
    assert "IsBrownianReal" not in json.dumps(ofrecido)


def test_los_filtros_no_tapan_nombres_que_si_existen(ficha):
    """Al reves: si una Mathlib nueva trae un nombre filtrado, el filtro lo
    esta escondiendo. `SIN_VERIFICAR_EN_ESTE_ARBOL` «deberia quedarse vacia
    sola» al actualizar; esto es lo que lo hace notar."""
    from nucleo.core import Nucleo
    from nucleo.graph.interpretacion import SIN_VERIFICAR_EN_ESTE_ARBOL
    clases = _clase_por_nombre(ficha)
    filtro = set(Nucleo._MATHLIB_INVALIDOS) | set(SIN_VERIFICAR_EN_ESTE_ARBOL)
    tapados = sorted(x for x in filtro
                     if clases.get(x, "sin sondear") not in NO_CONSTANTE)
    assert not tapados, ("existen y se filtran; quitarlos del filtro", tapados)


def test_ningun_verificador_por_lotes_se_satura():
    """Un fichero con un `#check @` por nombre, compilado con `lake env lean`
    sin `-DmaxErrors`, se para a los 100 errores, y lo de detras cuenta como
    valido. Asi dijo `verificar_nombres_generados.py` durante un mes «95 de
    447 no existen» cuando eran 226. `set_option maxErrors` dentro del
    fichero NO sirve: solo la opcion de linea de comandos."""
    malos = []
    carpeta = os.path.join(RAIZ, "scripts")
    for f in sorted(os.listdir(carpeta)):
        if not f.endswith(".py"):
            continue
        txt = io.open(os.path.join(carpeta, f), encoding="utf-8").read()
        if ('"#check @"' in txt and '"env", "lean"' in txt
                and "-DmaxErrors" not in txt):
            malos.append(f)
    assert not malos, malos


# ── decisiones pendientes: que no crezcan sin que nadie lo vea ─────────────
def test_ninguna_flecha_al_reves_sin_decidir(ficha):
    hoy = {tuple(p) for p in ficha["resumen"]["invertidas"]}
    nuevas = sorted(hoy - set(INVERTIDAS_ACEPTADAS))
    resueltas = sorted(set(INVERTIDAS_ACEPTADAS) - hoy)
    assert not nuevas, ("flechas que Lean ve al reves y nadie ha revisado",
                        nuevas)
    assert not resueltas, ("ya no salen al reves: quitarlas de "
                           "INVERTIDAS_ACEPTADAS", resueltas)


def test_las_dos_flechas_corregidas_siguen_corregidas(grafo):
    """Las dos que estaban al reves de verdad (28-09-2026)."""
    dep = {(m.source_id, m.target_id) for m in grafo.morphisms
           if m.morphism_type.name == "DEPENDENCY"}
    assert ("sheafed-space-complexes", "arithmetic-geometry") in dep
    assert ("arithmetic-geometry", "sheafed-space-complexes") not in dep
    assert ("homological-algebra-cat", "homological-algebra") in dep
    assert ("homological-algebra", "homological-algebra-cat") not in dep


def test_ningun_concepto_pierde_su_categoria(ficha):
    hoy = set(ficha["resumen"]["con_categoria_en_mathlib"])
    perdidas = sorted(CON_CATEGORIA - hoy)
    assert not perdidas, ("Mathlib ya no les da categoria", perdidas)
