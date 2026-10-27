# -*- coding: utf-8 -*-
"""El censo del paso consulta → Lean: lo que usan las formalizaciones y lo que el grafo tenía.

«La que decide es mi curación, pero recuerda que esta va expandiéndose y
mejorándose en función del grafo de Mathlib, porque lo que queremos es hacer
una transición óptima entre la consulta del usuario de Metamatemático y Lean»
(26-10-2026). Las propuestas de curación salen de este censo, así que tiene que
contar bien qué es enunciado y qué es prueba, qué nombró el modelo y qué metió
la elaboración, y cuándo un nodo tiene que ver con la consulta.
"""
import io
import json
import os
import re

import pytest

from nucleo.rutas import RAIZ, dato
from scripts import censo_de_la_transicion as C
from scripts import ramas_con_mathlib_entera as R

DATOS = dato("censo_de_la_transicion_haiku_2026-10-25.json")
COMANDO = os.path.join(str(RAIZ), "MetamathProver", "Verdad", "Comprension.lean")

hay_datos = pytest.mark.skipif(not DATOS.exists(),
                               reason="falta data/censo_de_la_transicion_haiku_2026-10-25.json")

INFO = {
    "CauchySeq": {"modulo": "Mathlib.Topology.UniformSpace.Cauchy", "clase": "def",
                  "instancia": False, "proyeccion": False},
    "Real.pseudoMetricSpace": {"modulo": "Mathlib.Topology.MetricSpace.Pseudo.Defs",
                               "clase": "def", "instancia": True, "proyeccion": False},
    "Exists": {"modulo": "Init.Core", "clase": "inductivo", "instancia": False,
               "proyeccion": False},
    "Nat": {"modulo": "Init.Prelude", "clase": "inductivo", "instancia": False,
            "proyeccion": False},
    "Module.Basis.ofVectorSpace": {"modulo": "Mathlib.LinearAlgebra.Basis.VectorSpace",
                                   "clase": "def", "instancia": False, "proyeccion": False},
}


# ── las piezas, sin Lean ────────────────────────────────────────────────────
def test_el_enunciado_es_el_tipo_y_la_prueba_el_valor_de_los_teoremas():
    decls = {("Caso0", "Caso0.t"): "teorema", ("Caso0", "Caso0.S"): "def",
             ("Caso0", "Caso0.t.proof_1"): "teorema", ("Caso1", "Caso1.u"): "teorema"}
    usos = {("Caso0", "Caso0.t", "T"): {"CauchySeq"}, ("Caso0", "Caso0.t", "V"): {"lema"},
            ("Caso0", "Caso0.S", "V"): {"Set"}, ("Caso0", "Caso0.t.proof_1", "T"): {"aux"},
            ("Caso1", "Caso1.u", "T"): {"Otro"}}
    enunciado, prueba = C.partir("Caso0", decls, usos)
    # el cuerpo de una def del modelo es vocabulario; lo auxiliar, prueba
    assert enunciado == {"CauchySeq", "Set"} and prueba == {"lema", "aux"}
    # lo del caso siguiente, atrapado en una sección sin cerrar, no es de este
    decls[("Caso0", "Caso0.Caso1.u")] = "teorema"
    usos[("Caso0", "Caso0.Caso1.u", "T")] = {"Ajeno"}
    assert C.partir("Caso0", decls, usos)[0] == {"CauchySeq", "Set"}


def test_la_fontaneria_no_es_una_propuesta_de_curacion():
    """La coerción de lo empaquetado, las clases de notación, los mixins y el
    empaquetado en una categoría salen aparte; los conceptos se quedan."""
    assert C.fontaneria("DFunLike.coe") == "coerción"
    assert C.fontaneria("SetLike.coe") == "coerción"
    assert C.fontaneria("Norm.norm") == "notación"
    assert C.fontaneria("Fact") == "mixin"
    assert C.fontaneria("CommRingCat.of") == "empaquetado"
    for concepto in ("Subgroup.Normal", "nhds", "Fintype.card", "Real.sqrt",
                     "CategoryTheory.Iso", "abs"):
        assert C.fontaneria(concepto) == ""


def test_el_vocabulario_aparta_instancias_y_lo_de_fuera_de_mathlib():
    ks = {"CauchySeq", "Real.pseudoMetricSpace", "Exists", "Nat"}
    assert C.vocabulario(ks, INFO, set()) == {"CauchySeq"}
    # lo de fuera de Mathlib entra si un concepto lo denota
    assert C.vocabulario(ks, INFO, {"Nat"}) == {"CauchySeq", "Nat"}


def test_un_nombre_se_usa_tal_cual_o_como_espacio_de_nombres():
    usadas = {"Module.Basis.ofVectorSpace", "ModuleCat"}
    assert C.usa("Module.Basis", usadas)
    assert C.usa("ModuleCat", usadas)
    assert not C.usa("Module", {"ModuleCat"})          # prefijo sin punto: otro nombre


def test_una_tactica_no_cuenta_en_un_comentario():
    assert C.aparece_tactica("simp", "by\n  simp only [h]")
    assert C.aparece_tactica("simp", "by simp_all")
    assert not C.aparece_tactica("induction", "-- READING: by induction on n\nexact h")
    assert not C.aparece_tactica("induction", "/- induction -/ exact h")
    assert not C.aparece_tactica("ring", "exact Finset.ring_x")
    assert C.tacticas_de("tactic-rewrite") == ("rw", "rwa", "rewrite")
    assert C.tacticas_de("tactic-omega") == ("omega",)


def test_la_pertinencia_de_cada_clase_de_nodo():
    den = {"sequences-series": ["Filter.Tendsto", "CauchySeq"], "contour-integration":
           ["circleIntegral"]}
    prefijos = {"area-topology": ["Mathlib.Topology"]}
    usadas = {"CauchySeq"}

    def p(nodo, sort, modulo=""):
        return C.pertinencia(nodo, sort, den, prefijos, modulo, usadas, INFO, "exact h")[0]

    assert p("sequences-series", "CONCEPTO") is True
    assert p("contour-integration", "CONCEPTO") is False
    assert p("sin-denotar", "CONCEPTO") is None
    assert p("mathlib-topology-uniformspace", "MODULO", "Mathlib.Topology.UniformSpace") is True
    assert p("mathlib-geometry-ringedspace", "MODULO", "Mathlib.Geometry.RingedSpace") is False
    assert p("area-topology", "AREA") is True
    assert p("strategy-backward", "ESTRATEGIA") is None
    assert p("tactic-exact", "TACTICA") is True


def test_el_juicio_laxo_solo_mira_el_modulo_de_lo_denotado():
    info = dict(INFO, Ring={"modulo": "Mathlib.Algebra.Ring.Defs", "clase": "clase",
                            "instancia": False, "proyeccion": False},
                CommRing={"modulo": "Mathlib.Algebra.Ring.Defs", "clase": "clase",
                          "instancia": False, "proyeccion": False})
    den = {"ring-theory": ["Ring"]}
    assert C.pertinencia("ring-theory", "CONCEPTO", den, {}, "", {"CommRing"}, info, "")[0] is False
    assert C.cercania("ring-theory", "CONCEPTO", den, {"CommRing"}, info) is True
    assert C.cercania("ring-theory", "CONCEPTO", den, {"CauchySeq"}, info) is False
    assert C.cercania("mathlib-x", "MODULO", den, {"CommRing"}, info) is None


def test_cada_fallo_tiene_su_clase():
    assert C.clasificar_fallo("ERROR", "Unknown identifier `foo_bar`") == "nombre que no existe"
    assert C.nombre_inexistente("Unknown constant `IsDomain.of_x`") == "IsDomain.of_x"
    assert C.clasificar_fallo("ERROR", "unknown tactic") == "táctica que no existe"
    assert C.clasificar_fallo("ERROR", "failed to synthesize instance of type class "
                                       "DecidableEq R") == "instancia que no se sintetiza"
    assert C.clasificar_fallo("ERROR", "expected token") == "sintaxis"
    assert C.clasificar_fallo("SORRY", "") == "sorry"
    assert C.clasificar_fallo("SUCCESS", "") == ""


def test_afinidad_cuenta_componentes_comunes():
    assert C.afinidad("Mathlib.Topology.UniformSpace.Cauchy", "Mathlib.Topology.UniformSpace.Basic") == 3
    assert C.afinidad("Mathlib.Topology.Basic", "Mathlib.Algebra.Group") == 1
    cercanos = C.afines("Mathlib.Topology.UniformSpace.Cauchy",
                        {"a": {"Mathlib.Topology.UniformSpace.Cauchy"},
                         "b": {"Mathlib.Topology.UniformSpace.Basic"},
                         "c": {"Mathlib.Algebra.Group.Defs"}})
    assert [x["concepto"] for x in cercanos] == ["a", "b"]


def test_los_volcados_de_los_casos_compilados_solos_se_suman(tmp_path):
    """El que no elabora junto a los demás se compila solo con su número
    (26-10-2026); su volcado se suma al de la rama y no al de otra."""
    (tmp_path / "completo.tsv").write_text(
        "D\tCaso0\tCaso0.t\tteorema\nU\tCaso0\tCaso0.t\tT\tNat\n", encoding="utf-8")
    (tmp_path / "completo-2.tsv").write_text(
        "D\tCaso2\tCaso2.t\tteorema\nU\tCaso2\tCaso2.t\tT\tInt\n", encoding="utf-8")
    (tmp_path / "completo-x.tsv").write_text("D\tCaso9\tCaso9.t\tteorema\n", encoding="utf-8")
    (tmp_path / "sin-reparacion.tsv").write_text("D\tCaso0\tCaso0.u\tteorema\n", encoding="utf-8")
    decls, usos, _ = C.leer_volcados("completo", str(tmp_path))
    assert set(decls) == {("Caso0", "Caso0.t"), ("Caso2", "Caso2.t")}
    assert usos[("Caso2", "Caso2.t", "T")] == {"Int"}


def test_la_compilacion_de_las_ramas_no_cambia_para_quien_no_la_reutiliza():
    assert R.compilar_casos.__defaults__ == (R.CABECERA, (), 0)


def test_el_lector_lee_los_campos_que_escribe_el_comando_de_lean():
    """Si `#volcar_usadas` cambia sus líneas y el lector no, el censo contaría
    columnas equivocadas sin fallar."""
    fuente = io.open(COMANDO, encoding="utf-8").read()
    assert "syntax (name := volcarUsadasCmd)" in fuente
    # la letra y su tabulador quedan fuera del grupo: campos = tabuladores + 2
    campos = {m.group(1): m.group(2).count("\\t") + 2
              for m in re.finditer(r's!"([DUI])\\t([^"]*)"', fuente)}
    assert campos == {"D": 4, "U": 5, "I": 6}


def test_el_banco_pone_los_casos_primero_y_deja_fuera_lo_que_no_esta_en_espanol():
    from scripts import banco_de_la_transicion as B
    proofnet = [("Rudin|1", "Prove A.", "f"), ("Artin|2", "Prove B.", "f"), ("Pugh|3", "Prove C.", "f")]
    banco = B.armar(["Demuestra X", "Demuestra Y"], proofnet, {"Rudin|1": "A", "Pugh|3": "C"})
    assert [c["id"] for c in banco[:2]] == ["caso-01", "caso-02"]
    assert sorted(c["id"] for c in banco[2:]) == ["Pugh|3", "Rudin|1"]
    assert banco == B.armar(["Demuestra X", "Demuestra Y"], proofnet,
                            {"Rudin|1": "A", "Pugh|3": "C"})       # con semilla


def test_el_banco_solo_crece_por_el_final():
    """Traducir más no reordena lo que ya estaba: una tanda corrida sobre las
    primeras N sigue siendo el principio del banco."""
    from scripts import banco_de_la_transicion as B
    proofnet = [("L|%d" % i, "Prove %d." % i, "f") for i in range(30)]
    pocos = {"L|%d" % i: "es" for i in range(0, 30, 3)}
    antes = [c["id"] for c in B.armar(["Demuestra X"], proofnet, pocos)]
    todos = {"L|%d" % i: "es" for i in range(30)}
    despues = [c["id"] for c in B.armar(["Demuestra X"], proofnet, todos, previo=antes)]
    assert despues[:len(antes)] == antes and len(despues) == 31


# ── lo que midió ────────────────────────────────────────────────────────────
def _todo():
    return json.load(io.open(DATOS, encoding="utf-8"))


@hay_datos
def test_dice_sobre_que_grafo():
    assert _todo().get("grafo", {}).get("hash")


@hay_datos
def test_son_las_ochenta_y_con_los_veredictos_de_las_ramas():
    f = _todo()["formalizaciones"]
    assert f["total"] == 80
    assert f["como_ramas_con_mathlib_entera"], f["discrepancias"]


@hay_datos
def test_el_emparejamiento_grabado_se_reproduce():
    """Los nombres ofrecidos se reconstruyen; solo valen si el emparejamiento
    de hoy es el que se grabó."""
    p = _todo()["primer_tramo"]
    assert p["emparejamiento_reproducido"] == p["consultas"]


@hay_datos
def test_los_juzgados_por_clase_suman_el_total():
    p = _todo()["primer_tramo"]
    assert sum(v["juzgados"] for v in p["por_clase"].values()) == p["juzgados"]
    assert sum(v["pertinentes"] for v in p["por_clase"].values()) == p["pertinentes"]


@hay_datos
def test_cada_propuesta_sale_de_un_hueco_de_alguna_consulta():
    d = _todo()
    huecos = {k for q in d["detalle"] for k in q["huecos"]}
    assert {x["constante"] for x in d["huecos"]["propuestas"]} == huecos
    for x in d["huecos"]["propuestas"]:
        assert x["n_consultas"] == len(x["consultas"]) >= 1
