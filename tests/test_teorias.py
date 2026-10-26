# -*- coding: utf-8 -*-
"""La teoría de cada concepto del carcaj, decidida por Lean.

«Quiero saber si cada concepto del carcaj, que corresponde a ser Teoría,
contiene los axiomas, lemas, teoremas, corolarios» (23-10-2026). No los
contenía: era su denotación y un recuento. Ahora cada concepto denotado por una
clase o una estructura trae sus axiomas, su firma y sus teoremas, leídos de
Mathlib por `Verdad/Teorias.lean`, y `AxiomasCertificados.lean` vuelve a
comprobar los axiomas en cada compilación.

Los casos que fijan la regla de los axiomas son los que la tumbaron dos veces
el mismo día: los de categoría, que Mathlib cierra con `cat_disch` y siguen
siendo axiomas, y los invariantes de `Rat`, que dependen de un dato con valor
por defecto y también lo son.
"""
import io
import json
import os
import re

import pytest

from nucleo.rutas import RAIZ, dato

DATOS = dato("teorias.json")
CERTIFICADO = os.path.join(str(RAIZ), "MetamathProver", "Verdad", "AxiomasCertificados.lean")

pytestmark = pytest.mark.skipif(not DATOS.exists(), reason="falta data/teorias.json")


def _todo():
    return json.load(io.open(DATOS, encoding="utf-8"))


def _axiomas_de(ancla):
    """Los axiomas de una clase o estructura, en cualquier concepto que la use."""
    for v in _todo()["por_concepto"].values():
        ax = {a["campo"] for a in v["axiomas"] if a["ancla"] == ancla}
        if ax:
            return ax
    return set()


def test_el_grupo_tiene_los_axiomas_de_un_libro():
    assert _axiomas_de("Group") == {"mul_assoc", "one_mul", "mul_one", "inv_mul_cancel"}


def test_la_implementacion_no_cuenta_como_axioma():
    """`npow_zero` vale por la definición de `npow`: especificación, no axioma."""
    t = _todo()["por_concepto"]["group-theory"]
    campos = {a["campo"] for a in t["axiomas"]}
    assert not campos & {"npow_zero", "npow_succ", "div_eq_mul_inv", "zpow_zero'"}
    ops = {o["campo"] for o in t["operaciones"] if o["ancla"] == "Group"}
    assert {"mul", "one", "inv"} <= ops and "npow" not in ops


def test_cada_axioma_dice_de_que_clase_viene():
    t = _todo()["por_concepto"]["group-theory"]
    origen = {a["campo"]: a["viene_de"] for a in t["axiomas"] if a["ancla"] == "Group"}
    assert origen["mul_assoc"] == "Semigroup" and origen["inv_mul_cancel"] == "Group"


def test_la_topologia_tiene_sus_tres_axiomas():
    assert _axiomas_de("TopologicalSpace") == {"isOpen_univ", "isOpen_inter", "isOpen_sUnion"}


def test_las_categorias_conservan_sus_axiomas():
    """Mathlib los cierra con `cat_disch`: intenta probarlos solo, pero son los
    axiomas de categoría. Con «lo que se cierra solo es implementación» se
    perdían."""
    t = _todo()["por_concepto"]["cat-basics"]
    ax = {a["campo"]: a.get("se_intenta_con") for a in t["axiomas"]
          if a["ancla"] == "CategoryTheory.Category"}
    assert set(ax) == {"id_comp", "comp_id", "assoc"}
    assert set(ax.values()) == {"cat_disch"}


def test_los_invariantes_de_rat_son_axiomas():
    """`den` tiene valor por defecto (1), y aun así `den_nz` y `reduced` son lo
    que hace de un par un racional. Con «depende de un dato con valor por
    defecto» se perdían."""
    assert _axiomas_de("Rat") == {"den_nz", "reduced"}


def test_zfc_son_enunciados_sobre_su_modelo():
    t = _todo()["por_concepto"]["zfc-axioms"]
    anclas = {e["ancla"] for e in t["enunciados"]}
    assert {"ZFSet.ext", "ZFSet.regularity"} <= anclas


def test_la_fibra_es_la_de_la_verdad():
    """La misma regla que `#volcar_verdad`: cada recuento tiene que coincidir,
    descontados los tres teoremas de su propio instrumento."""
    r = _todo()["resumen"]
    assert r["fibra_igual_que_verdad"], r["descuadres_con_verdad"]


def test_las_palabras_de_mathlib_cubren_la_fibra():
    """Lema, teorema, alias, generado o sin fuente: cada teorema de la fibra
    tiene exactamente una, porque Lean no los distingue y la palabra es la que
    escribió el autor."""
    for cid, v in _todo()["por_concepto"].items():
        t = v["teoremas"]
        partes = t["theorem"] + t["lemma"] + t["alias"] + t["generado"] + t["sin fuente"]
        assert partes == t["fibra"], cid


def test_la_teoria_esta_dentro_de_la_fibra():
    for cid, v in _todo()["por_concepto"].items():
        assert v["teoremas"]["de_la_teoria"] <= v["teoremas"]["fibra"], cid


def test_sin_denotacion_no_hay_teoria():
    """Los conceptos T sin denotación —`ramsey-theory`, `forcing`…— no tienen
    teoría en Lean: decidir qué los denota es curación."""
    from nucleo.graph import teorias
    assert teorias.teoria("ramsey-theory") is None
    assert teorias.axiomas("group-theory")


def test_el_certificado_cubre_cada_clase_con_axiomas():
    texto = io.open(CERTIFICADO, encoding="utf-8").read()
    lineas = re.findall(r'^afirma_axiomas "([^"]+)" \[(.*)\]$', texto, re.M)
    assert len(lineas) == _todo()["resumen"]["clases_y_estructuras_certificadas"]
    grupo = dict(lineas)["Group"]
    assert set(re.findall(r'"([^"]+)"', grupo)) == {"mul_assoc", "one_mul", "mul_one",
                                                    "inv_mul_cancel"}


def test_el_certificado_entra_en_la_compilacion():
    raiz = io.open(os.path.join(str(RAIZ), "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.Verdad.AxiomasCertificados" in raiz


def test_la_medicion_lleva_la_huella_del_grafo():
    assert _todo().get("grafo", {}).get("hash")
