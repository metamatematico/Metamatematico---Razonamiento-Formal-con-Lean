# -*- coding: utf-8 -*-
"""Guardian de la capa generada desde Mathlib (`mathlib_taxonomy.py`).

EL FALLO QUE CIERRA
-------------------
El 28 de septiembre de 2026 `python scripts/generar_nodos_mathlib.py
--escribir` habria vaciado el fichero: los 125 nodos fuera. El generador
leia como «ramas ya cubiertas» un mapa que desde el 6 de septiembre trae
tambien los propios generados, asi que cada nodo excluia su rama; y su
umbral decia 500 cuando el fichero se genero con 200. Nada fallaba, porque
nadie regeneraba: la trampa estaba montada y esperando.

Una capa generada solo es fiable si regenerarla da lo mismo. Estos tests lo
comprueban de dos maneras:

  * BARATA, sin Mathlib: las entradas escritas en `GENERACION` son las del
    generador; ningun curado nuevo ha caido sobre una rama generada sin que
    se decidiera; ningun nodo queda bajo el umbral.
  * ENTERA, si Mathlib esta descargado (~15 s): regenerar en seco da el
    fichero de hoy byte a byte.
"""
import io
import json
import os

import pytest

from scripts import generar_nodos_mathlib as G
from nucleo.pillars import mathlib_taxonomy as T


def _cubiertas():
    por_skill = json.load(io.open(G.MAPA, encoding="utf-8"))["por_skill"]
    return G.ramas_cubiertas(por_skill)


def _ramas_generadas():
    return {n.modulo.replace("Mathlib.", "", 1) for n in T.NODOS_MATHLIB}


def test_el_fichero_lleva_las_entradas_del_generador():
    gen = T.GENERACION
    assert (gen["umbral"], gen["nivel"], gen["max_kw"]) == (
        G.UMBRAL, G.NIVEL, G.MAX_KW), (
        "el generador cambio sus parametros y el fichero no se regenero: "
        "correr `python scripts/generar_nodos_mathlib.py` y mirar las bajas")
    assert sorted(gen["conservadas"]) == sorted(G.CONSERVAR)
    assert gen["cobertura_que_basta"] == G.COBERTURA_QUE_BASTA
    assert gen["sustantivos"] == G.huella_de_sustantivos(), (
        "cambio data/sustantivos_mathlib.jsonl y los nombres de los nodos "
        "generados salen de ahi: regenerar")


def test_las_retiradas_no_vuelven():
    ramas = {n.modulo.replace("Mathlib.", "", 1) for n in T.NODOS_MATHLIB}
    assert not ramas & set(G.RETIRADAS_POR_COBERTURA)
    assert not set(G.CONSERVAR) & set(G.RETIRADAS_POR_COBERTURA)


def test_la_version_de_mathlib_es_la_del_fichero():
    fijada = G.version_de_mathlib()
    if not fijada:
        pytest.skip("sin lake-manifest.json legible")
    assert T.GENERACION["mathlib"] == fijada, (
        "Mathlib cambio de version (%s -> %s): los nodos generados describen "
        "la anterior. Regenerar y revisar lo que cambia."
        % (T.GENERACION["mathlib"][:10], fijada[:10]))


def test_ningun_nodo_por_debajo_del_umbral():
    bajos = [n.id for n in T.NODOS_MATHLIB if n.teoremas < T.GENERACION["umbral"]]
    assert not bajos, bajos


def test_ningun_generado_se_excluye_a_si_mismo():
    """El fallo del 28-09, directamente: las ramas cubiertas son de curados."""
    cub = _cubiertas()
    autos = [n.id for n in T.NODOS_MATHLIB
             if n.id in cub.get(n.modulo.replace("Mathlib.", "", 1), [])]
    assert not autos, autos
    assert all(G.es_curado(s) for v in cub.values() for s in v)


def test_ningun_curado_nuevo_cae_sobre_una_rama_generada_sin_decidirlo():
    """Si un concepto curado cubre una rama que tambien tiene nodo generado,
    alguien tiene que decidir: o el generado sobra (regenerar aceptando la
    baja), o cubre mas que el curado (añadir la rama a CONSERVAR)."""
    cub = _cubiertas()
    nuevas = sorted(r for r in _ramas_generadas()
                    if r in cub and r not in G.CONSERVAR)
    assert not nuevas, ["%s (lo cubre %s)" % (r, ", ".join(cub[r]))
                        for r in nuevas]


def test_conservar_no_guarda_ramas_que_ya_no_hacen_falta():
    cub = _cubiertas()
    sobran = sorted(r for r in G.CONSERVAR
                    if r not in cub or r not in _ramas_generadas())
    assert not sobran, (
        "estas ramas ya no las cubre ningun curado, o ya no tienen nodo: "
        "quitarlas de CONSERVAR", sobran)


@pytest.fixture(scope="module")
def datos():
    if not os.path.isdir(G.MATH):
        pytest.skip("Mathlib no esta descargado en esta maquina")
    if G.version_de_mathlib() != T.GENERACION["mathlib"]:
        pytest.skip("otra version de Mathlib: lo dice el test de la version")
    return G.recorrer()


def test_cada_rama_conservada_cumple_el_criterio(datos):
    """El criterio escrito el 28-09-2026: se conserva un nodo generado solo si
    sus curados cubren MENOS de la mitad de los teoremas de la rama. Y la
    cifra anotada en CONSERVAR es la de hoy."""
    por_skill = json.load(io.open(G.MAPA, encoding="utf-8"))["por_skill"]
    cub = _cubiertas()
    malas = []
    for r, anotada in G.CONSERVAR.items():
        c = G.cobertura_fina(r, datos, por_skill, cub)
        if c >= G.COBERTURA_QUE_BASTA or abs(c - anotada) > 0.05:
            malas.append((r, anotada, c))
    assert not malas, ("rama, anotada, medida hoy", malas)
    for r, anotada in G.RETIRADAS_POR_COBERTURA.items():
        assert G.cobertura_fina(r, datos, por_skill, cub) >= G.COBERTURA_QUE_BASTA


def test_regenerar_en_seco_da_el_mismo_fichero(datos):
    fichas = G.generar(datos, _cubiertas())
    dif = G.comparar(fichas, T.NODOS_MATHLIB)
    assert not (dif["bajas"] or dif["altas"] or dif["cambian"]), dif
    actual = io.open(G.DESTINO, encoding="utf-8").read()
    assert G.texto(fichas, T.GENERACION["mathlib"]) == actual, (
        "mismos nodos pero otro texto: la cabecera del generador cambio sin "
        "regenerar")
