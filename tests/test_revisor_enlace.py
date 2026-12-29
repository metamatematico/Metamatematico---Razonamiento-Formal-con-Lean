# -*- coding: utf-8 -*-
"""La pasada de enlace del revisor (28-11-2026), sin modelo y sin Lean.

Lo que se fija aquí:
  · un resultado NUMERADO nunca se escribe como hecho de enlace: el hueco de cita
    (el Corolario 6.5 del paper modelo) lo tiene que ver la persona;
  · un hecho de enlace es una implicación con hipótesis sobre alguna propiedad abstracta;
    habla de los objetos de la prueba como el texto, y los que define un paso van con su
    definición (generalizarlos a secas fabricaba leyes falsas: la Proposición 3.2);
  · solo se piden enlaces para pasos sobre nociones abstractas que no se siguieron;
  · lo que no tipa o vuelve contradictorio lo de delante no entra;
  · lo que se sigue así sale «con enlace», con su hecho, y el veredicto lo cuenta.
"""
import json
from types import SimpleNamespace

import pytest

from nucleo.revisor import decidir as dec
from nucleo.revisor import enlace as E
from nucleo.revisor.decidir import Decision
from nucleo.revisor.formal import Declaracion, Formal, PasoFormal, Variable
from nucleo.revisor.lectura import Lectura


def _formal():
    return Formal(
        variables=[Variable("Ω", "Set Punto")],
        hipotesis=[("h1", "Componente Ω")],
        conclusion="Biholo Ω",
        abstractos=[Variable("Punto", "Type"), Variable("Componente", "Set Punto → Prop"),
                    Variable("Biholo", "Set Punto → Prop"), Variable("Metrico", "Set Punto → Prop"),
                    Variable("m", "Set Punto → ℝ")],
        citados=[("prop_3_2", "∀ W : Set Punto, Componente W → Metrico W", "Proposición 3.2")],
        pasos={"p1": PasoFormal("p1", "Metrico Ω"), "p2": PasoFormal("p2", "Biholo Ω")})


def _lectura():
    return Lectura.de_dict({
        "hipotesis": [{"id": "h1", "dice": "Ω es una componente"}],
        "conclusion": "Ω es biholo",
        "pasos": [
            {"id": "p1", "clase": "afirma", "afirma": "Ω es métrico",
             "porque": "By Proposition 3.2", "usa": ["h1"], "cita": "By Proposition 3.2"},
            {"id": "p2", "clase": "afirma", "afirma": "Ω es biholo",
             "porque": "every metric component is biholo", "usa": ["p1"],
             "cita": "every metric component is biholo"}]})


@pytest.mark.parametrize("texto,es", [
    ("By Proposition 3.2", True), ("Theorem A gives Γ0", True), ("[AB, Prop. 10.6]", True),
    ("Cor 6.5", True), ("por el Lema 2", True), ("Claim 1", True), ("Theorem B.", True),
    ("Arzelà–Ascoli applied to isometries", False), ("Selberg's lemma", False),
    ("Properness makes S finite", False), ("a proper metric space", False),
    ("the lemma above", False), ("proposition is", False), ("teorema a", False)])
def test_numerado(texto, es):
    assert E.numerado(texto) is es


def _respuesta(*enlaces, sin=()):
    return json.dumps({"enlaces": list(enlaces),
                       "sin_enlace": [{"paso": p, "motivo": "no hay razón"} for p in sin]},
                      ensure_ascii=False)


@pytest.mark.parametrize("prop", [
    "∀ W : Set Punto, Metrico W → Biholo W := trivial #eval 1 theorem x : True",
    "∀ W : Set Punto, Metrico W → (by run_tac pure ())"])
def test_un_hecho_que_ejecuta_codigo_no_llega_a_lean(prop):
    """28-12-2026: el modelo lee un documento que puede ser de otra persona."""
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "bi", "fuente": "hecho del texto: todo métrico es biholo",
        "cita": "every metric component", "prop": prop}), _formal(), ["p2"], "texto")
    assert r.enlaces == [] and "código que se ejecuta" in r.rechazados[0][1]


def test_un_hecho_bien_escrito_entra_y_se_marca_si_esta_en_el_texto():
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "bi", "fuente": "hecho del texto: todo métrico es biholo",
        "cita": "every metric component", "prop": "∀ W : Set Punto, Metrico W → Biholo W"}),
        _formal(), ["p2"], "Proof. ... every metric   component is biholo.")
    assert r.error == "" and r.rechazados == []
    (paso, ident, prop, fuente, cita, en_el_texto), = r.enlaces
    assert (paso, ident, en_el_texto) == ("p2", "enl_bi", True)


@pytest.mark.parametrize("enlace,motivo", [
    ({"fuente": "hecho del texto", "prop": "Biholo Ω"}, "implicación con hipótesis"),
    ({"fuente": "Teorema A", "prop": "∀ W : Set Punto, Metrico W → Biholo W"},
     "su fuente no es"),
    ({"fuente": "hecho del texto: por el Teorema A",
      "prop": "∀ W : Set Punto, Metrico W → Biholo W"}, "numerado"),
    ({"fuente": "hecho estándar", "cita": "by Lemma 4.3",
      "prop": "∀ W : Set Punto, Metrico W → Biholo W"}, "numerado"),
    ({"fuente": "hecho estándar", "prop": "∀ n : ℕ, n > 0 → n ≥ 1"}, "noción abstracta"),
    # aritmética real falsa (m Y = 1/2) sobre una función abstracta: no es un hecho
    ({"fuente": "hecho del texto: m no negativa",
      "prop": "∀ Y : Set Punto, m Y ≥ 0 → m Y ^ 2 ≥ m Y"}, "noción abstracta"),
    ({"fuente": "hecho estándar", "prop": "Biholo Ω"}, "implicación con hipótesis"),
    ({"fuente": "hecho estándar", "prop": "∀ W : Set Punto, h1 = h1 → Biholo W"},
     "hipótesis de esta prueba"),
])
def test_lo_que_no_vale_como_enlace_se_rechaza_con_su_motivo(enlace, motivo):
    e = {"paso": "p2", "id": "x", "cita": "", **enlace}
    r = E.leer_respuesta(_respuesta(e), _formal(), ["p2"], "texto")
    assert r.enlaces == []
    (paso, por_que), = r.rechazados
    assert paso == "p2" and motivo in por_que


def test_un_hecho_sobre_las_variables_del_enunciado_habla_de_ellas():
    # las variables del enunciado van en la base delante de las citas: el hecho habla de
    # ESTA Ω, como el texto (generalizarla a cualquier Ω podía hacerlo falso)
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "x", "fuente": "hecho del texto: y",
        "prop": "Metrico Ω → Biholo Ω"}), _formal(), ["p2"], "")
    (_paso, _i, prop, fuente, _c, _t), = r.enlaces
    assert prop == "Metrico Ω → Biholo Ω" and "sobre" not in fuente


def test_los_objetos_de_un_paso_van_con_su_definicion():
    # la Proposición 3.2 (el usuario, 28-11 noche): «h es armónica» vale para la h que
    # define p2 con u = v; generalizada a cualquier u y h era FALSA
    f = Formal(variables=[Variable("Ω", "Set Pv"), Variable("K", "Set Pv"),
                          Variable("uν", "Pv → ℝ"), Variable("M", "ℝ")],
               abstractos=[Variable("Pv", "Type"),
                           Variable("Pluri", "Set Pv → (Pv → ℝ) → Prop")],
               pasos={"p2": PasoFormal("p2", "u = uν ∧ ∀ ℓ ∈ K, ∀ x ∈ Ω, h ℓ x = M + u x",
                                       [Variable("u", "Pv → ℝ"), Variable("h", "Pv → Pv → ℝ")]),
                      "p3": PasoFormal("p3", "∀ ℓ ∈ K, Pluri Ω (h ℓ)")})
    prop, objs = E.generalizar(f, "∀ ℓ ∈ K, (∀ x ∈ Ω, h ℓ x = M + u x) → Pluri Ω (h ℓ)")
    assert objs == ["u", "h"]
    assert prop == ("∀ (u : Pv → ℝ) (h : Pv → Pv → ℝ), (u = uν ∧ ∀ ℓ ∈ K, ∀ x ∈ Ω, h ℓ x = "
                    "M + u x) → ∀ ℓ ∈ K, (∀ x ∈ Ω, h ℓ x = M + u x) → Pluri Ω (h ℓ)")
    # y lo que ya está ligado no se toca
    assert E.generalizar(f, "∀ u : Pv → ℝ, Pluri Ω u → Pluri Ω u") == (
        "∀ u : Pv → ℝ, Pluri Ω u → Pluri Ω u", [])


def test_los_objetos_de_los_que_depende_una_definicion_tambien_van():
    f = _formal()
    f.pasos["p3"] = PasoFormal("p3", "x ∈ Ω", nuevas=[Variable("x", "Punto")])
    f.pasos["p4"] = PasoFormal("p4", "y = x", nuevas=[Variable("y", "Punto")])
    prop, objs = E.generalizar(f, "Biholo Ω → y = y")
    assert objs == ["x", "y"]
    assert prop == "∀ (x : Punto), (x ∈ Ω) → ∀ (y : Punto), (y = x) → Biholo Ω → y = y"


def test_los_hechos_de_la_formalizacion_con_objetos_de_pasos_se_reescriben():
    # «cancelacion» nombraba la u de p2 y no tipaba en la base: se quedaba fuera
    f = Formal(variables=[Variable("uν", "Pv → ℝ")],
               abstractos=[Variable("Pv", "Type"), Variable("Pluri", "(Pv → ℝ) → Prop")],
               citados=[("cancelacion", "Pluri u", "hecho del texto: se cancela"),
                        ("prop_3_1", "Pluri u", "Proposición 3.1")],
               pasos={"p2": PasoFormal("p2", "u = uν", [Variable("u", "Pv → ℝ")])})
    assert E.hechos_con_objetos_de_pasos(f) == ["cancelacion"]
    assert f.citados[0][1] == "∀ (u : Pv → ℝ), (u = uν) → Pluri u"
    assert f.citados[1][1] == "Pluri u"         # un resultado citado no se toca


def test_ligadas_ve_los_existenciales_y_los_conjuntos():
    assert {"W", "x", "g", "t"} <= E.ligadas(
        "∀ D, P D → ∃ W : ι → Set Punto, Q W ∧ ∀ x ∈ Ω, ∃ g ∈ D, {t | t ∈ D} = ∅")
    assert "Ω" not in E.ligadas("∀ x ∈ Ω, P x")


def test_habla_de_abstractos_tambien_por_el_tipo_de_sus_objetos():
    f = _formal()
    assert E.habla_de_abstractos(f, "Biholo Ω")
    assert E.habla_de_abstractos(f, "IsConnected Ω")          # Ω : Set Punto, abstracto
    f.variables.append(Variable("n", "ℤ"))
    assert not E.habla_de_abstractos(f, "Even (n ^ 2)")


def test_un_supone_que_repite_una_hipotesis_no_abre_un_caso():
    from nucleo.revisor.formal import supuestos_que_repiten_hipotesis
    f = _formal()
    f.hipotesis.append(("h2", "Metrico Ω"))
    f.pasos["p3"] = PasoFormal("p3", "Metrico  Ω")
    f.pasos["p4"] = PasoFormal("p4", "Biholo Ω")
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p3", "clase": "supone", "subclase": "caso", "afirma": "Ω métrico"},
        {"id": "p4", "clase": "afirma", "afirma": "Ω biholo", "dentro_de": "p3"}]})
    assert supuestos_que_repiten_hipotesis(lect, f) == [("p3", "h2")]
    assert [(p.clase, p.dentro_de) for p in lect.pasos] == [("afirma", ""), ("afirma", "")]
    # un caso de un reparto sí es un caso; un absurdo, también se queda
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p2", "clase": "casos", "afirma": "a o b"},
        {"id": "p3", "clase": "supone", "subclase": "caso", "afirma": "Ω métrico"}]})
    assert supuestos_que_repiten_hipotesis(lect, f) == []
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p3", "clase": "supone", "subclase": "absurdo", "afirma": "Ω métrico"}]})
    assert supuestos_que_repiten_hipotesis(lect, f) == []


def test_ligar_el_mismo_nombre_que_un_objeto_no_es_nombrar_el_objeto():
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "x", "fuente": "hecho estándar: definición",
        "prop": "∀ Ω : Set Punto, Metrico Ω → Biholo Ω"}), _formal(), ["p2"], "")
    assert len(r.enlaces) == 1 and r.rechazados == []


def test_ni_pasos_que_no_son_huecos_ni_mas_de_dos_por_paso():
    hecho = {"fuente": "hecho estándar: x", "prop": "∀ W : Set Punto, Metrico W → Biholo W"}
    r = E.leer_respuesta(_respuesta(*([{"paso": "p2", "id": "a", **hecho}] * 3),
                                    {"paso": "p9", "id": "b", **hecho}, sin=["p2"]),
                         _formal(), ["p2"], "")
    assert [e[1] for e in r.enlaces] == ["enl_a", "enl_a_2"]
    assert any("más hechos" in m for _p, m in r.rechazados)
    assert ("p2", "el modelo: no hay razón") in r.rechazados
    assert all(p != "p9" for p, _m in r.rechazados)


def test_una_respuesta_que_no_es_json_es_un_error():
    assert E.leer_respuesta("no", _formal(), ["p2"], "").error


def test_los_huecos_son_los_pasos_abstractos_sin_seguir_y_sin_cita_numerada():
    f, lect = _formal(), _lectura()
    dd = {"p1": Decision("p1", "no_decidido"), "p2": Decision("p2", "no_decidido"),
          "pegamento": Decision("pegamento", "se_sigue")}
    # p1 cita la Proposición 3.2: si no se sigue, es un hueco de cita, no un enlace
    assert E.huecos(lect, f, dd) == ["p2"]
    dd["pegamento"] = Decision("pegamento", "no_se_sigue_de_lo_citado")
    assert E.huecos(lect, f, dd) == ["p2", "pegamento"]
    dd["p2"] = Decision("p2", "no_se_sigue")          # un contraejemplo: no se toca
    assert E.huecos(lect, f, dd) == ["pegamento"]
    # sobre nociones que Mathlib tiene, decide Lean: ninguna pasada de enlace
    f.abstractos = []
    assert E.huecos(lect, f, dd) == []


def test_hay_modelo():
    assert not E.hay_modelo(SimpleNamespace(_initialized=True))
    demo = SimpleNamespace(generate=lambda *a: "", config=SimpleNamespace(
        provider=SimpleNamespace(value="demo")))
    assert not E.hay_modelo(SimpleNamespace(_llm=demo))
    assert E.hay_modelo(SimpleNamespace(_llm=SimpleNamespace(generate=lambda *a: "")))


def _respuesta_con(*enlaces):
    r = E.Respuesta()
    r.enlaces = list(enlaces)
    return r


_BUENO = ("p2", "enl_bi", "∀ W : Set Punto, Metrico W → Biholo W", "hecho del texto: x",
          "x", True)


def test_aplicar_mete_el_hecho_y_el_paso_sale_con_enlace(monkeypatch):
    f, lect = _formal(), _lectura()
    dd = {"p1": Decision("p1", "se_sigue"), "p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: True)
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: False)
    vistos = []

    def rapido(s, e, l, ff, pid):
        vistos.append([c[0] for c in ff.citados])
        return Declaracion(pid, "paso_" + pid, [], "Biholo Ω"), "tauto"
    monkeypatch.setattr(E, "cierra_rapido", rapido)
    ganados = E.aplicar(None, 1, lect, f, dd, _respuesta_con(_BUENO), ["p2"])
    assert ganados == ["p2"]
    assert vistos == [["prop_3_2", "enl_bi"]]            # se decidió con el hecho delante
    d = dd["p2"]
    assert d.estado == "se_sigue_con_enlace" and d.extra == ["enl_bi"]
    assert "compruébalo" in d.nota and "hecho del texto: x" in d.nota
    assert f.enlaces[0]["id"] == "enl_bi" and f.citados[-1][2].startswith("enlace de p2 · ")
    assert "se_sigue_con_enlace" in dec.BIEN and "se_sigue_con_enlace" in dec.ESTADOS
    assert d.tactica == "tauto" and d.declaracion["nombre"] == "paso_p2"


def test_lo_que_no_cierra_rapido_solo_se_rehace_si_tenia_una_refutacion(monkeypatch):
    # sin cerrar y sin refutación que corregir, el paso queda como estaba (sin gastar Lean)
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido", nota="antes")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: True)
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: False)
    monkeypatch.setattr(E, "cierra_rapido", lambda s, e, l, ff, pid: (None, ""))
    llamadas = []
    monkeypatch.setattr(dec, "decidir_afirmacion", lambda *a, **k: llamadas.append(a[4]) or
                        Decision(a[4], "no_decidido", nota="despues"))
    E.aplicar(None, 1, lect, f, dd, _respuesta_con(_BUENO), ["p2"])
    assert llamadas == [] and dd["p2"].nota == "antes"
    # con una refutación «de lo citado», se rehace entero: tiene que valer con el hecho
    f, dd = _formal(), {"p2": Decision("p2", "no_se_sigue_de_lo_citado")}
    E.aplicar(None, 1, lect, f, dd, _respuesta_con(_BUENO), ["p2"])
    assert llamadas == ["p2"] and dd["p2"].nota == "despues"


def test_la_segunda_vuelta_solo_vuelve_con_lo_que_no_tipo_o_no_basto(monkeypatch):
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: ff.citados[-1][0] != "enl_mal")
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: False)
    monkeypatch.setattr(E, "cierra_rapido", lambda s, e, l, ff, pid: (None, ""))
    mal = ("p2", "enl_mal", "∀ (I : Type) (W : I), Raro W → Biholo Ω", "hecho estándar: y",
           "", False)
    r = _respuesta_con(mal, _BUENO)
    r.rechazados.append(("p2", "el modelo: sin razón"))
    assert E.aplicar(None, 1, lect, f, dd, r, ["p2"]) == []
    assert r.no_tipan == [("p2", mal[2])] and r.no_bastaron == [("p2", _BUENO[2])]
    fallos = E.fallos(r, dd)
    assert [(p, e) for p, e, _m in fallos] == [("p2", mal[2]), ("p2", _BUENO[2])]
    assert "no tipa" in fallos[0][2] and "no cerró el paso" in fallos[1][2]
    # lo que ya se sigue no vuelve; y los hechos de las dos vueltas se suman
    dd["p2"] = Decision("p2", "se_sigue_con_enlace")
    assert E.fallos(r, dd) == []
    f.enlaces.append({"paso": "p9", "id": "enl_otro", "prop": "∀ x, A x → B x"})
    monkeypatch.setattr(E, "cierra_rapido", lambda s, e, l, ff, pid: (
        Declaracion(pid, "paso_" + pid, [], "Biholo Ω"), "tauto"))
    dd["p2"] = Decision("p2", "no_decidido")
    E.aplicar(None, 1, lect, f, dd, _respuesta_con(
        ("p2", "enl_bi_2", "∀ W : Set Punto, Metrico W → Biholo W", "hecho del texto: x",
         "x", True)), ["p2"])
    assert [e["id"] for e in f.enlaces] == ["enl_bi", "enl_otro", "enl_bi_2"]


def test_aplicar_deja_fuera_lo_que_no_tipa(monkeypatch):
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: ff.citados[-1][0] != "enl_mal")
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: False)
    monkeypatch.setattr(E, "cierra_rapido", lambda s, e, l, ff, pid: (None, ""))
    r = _respuesta_con(("p2", "enl_mal", "∀ W : Set Punto, Raro W → Biholo W", "hecho estándar: y",
                        "", False), _BUENO)
    assert E.aplicar(None, 1, lect, f, dd, r, ["p2"]) == []
    assert [c[0] for c in f.citados] == ["prop_3_2", "enl_bi"]
    assert any("no se pudo escribir en Lean" in m for _p, m in r.rechazados)
    assert dd["p2"].estado == "no_decidido"


def test_si_los_hechos_contradicen_lo_de_delante_no_entra_ninguno(monkeypatch):
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: True)
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    # con el hecho se contradice; sin él, no
    monkeypatch.setattr(E, "se_contradice",
                        lambda s, e, l, ff: any(c[0] == "enl_bi" for c in ff.citados))

    def no_debe(*a, **k):
        raise AssertionError("no se decide nada con una base contradictoria")
    monkeypatch.setattr(dec, "decidir_afirmacion", no_debe)
    monkeypatch.setattr(E, "cierra_rapido", no_debe)
    r = _respuesta_con(_BUENO)
    assert E.aplicar(None, 1, lect, f, dd, r, ["p2"]) == []
    assert [c[0] for c in f.citados] == ["prop_3_2"] and f.enlaces == []
    assert any("se contradice" in m for _p, m in r.rechazados)


def test_un_paso_cuya_negacion_se_sigue_no_recibe_hechos(monkeypatch):
    # «Tenso X», «m X = 2» ⊢ ¬ (m X > 3): ningún hecho puede «dar» m X > 3
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: True)
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: pid == "p2")
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: False)
    r = _respuesta_con(_BUENO)
    assert E.aplicar(None, 1, lect, f, dd, r, ["p2"]) == []
    assert [c[0] for c in f.citados] == ["prop_3_2"]
    assert any("lo contrario del paso" in m for _p, m in r.rechazados)


def test_si_lean_no_puede_mirar_la_contradiccion_no_entra_nada(monkeypatch):
    f, lect = _formal(), _lectura()
    dd = {"p2": Decision("p2", "no_decidido")}
    monkeypatch.setattr(dec, "_base_tipa", lambda s, e, ff: True)
    monkeypatch.setattr(E, "lo_contrario_se_sigue", lambda s, e, l, ff, pid: False)
    monkeypatch.setattr(E, "se_contradice", lambda s, e, l, ff: None)
    r = _respuesta_con(_BUENO)
    assert E.aplicar(None, 1, lect, f, dd, r, ["p2"]) == []
    assert [c[0] for c in f.citados] == ["prop_3_2"]
    assert any("no se pudo comprobar" in m for _p, m in r.rechazados)


def test_el_veredicto_cuenta_los_hechos_de_enlace_y_pide_comprobarlos():
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "se_sigue_con_enlace", certificado=True)}
    cert = {"auditoria_completa": True, "composicion_certificada": True}
    prueba, enun, frase = veredictos(dd, cert, False, ("Proposición 3.2",), enlaces=(
        "hecho del texto: x", "hecho estándar: y"))
    assert (prueba, enun) == ("bien_hecha", "verdadero_relativo")
    assert "RELATIVA A LO QUE TOMA DE FUERA" in frase and "(Proposición 3.2)" in frase
    assert "2 hechos que el texto usa o da por sabidos sin demostrarlos" in frase
    assert "compruébalos" in frase and "si lo son los hechos que unen los pasos" in frase
    # solo con hechos de enlace, el enunciado tampoco es «verdadero» a secas
    assert veredictos(dd, cert, False, enlaces=("hecho estándar: y",))[:2] == (
        "bien_hecha", "verdadero_relativo")


def test_el_documento_separa_los_hechos_de_enlace_de_lo_citado():
    from nucleo.revisor import documento as D
    rev = {"veredicto_prueba": "bien_hecha", "veredicto_enunciado": "verdadero_relativo",
           "decisiones": {"p1": {"estado": "se_sigue", "certificado": True},
                          "p2": {"estado": "se_sigue_con_enlace", "certificado": True}},
           "formal": {"citados": [["prop_3_2", "∀ …", "Proposición 3.2"],
                                  ["enl_bi", "∀ …", "enlace de p2 · hecho del texto: x"]],
                      "enlaces": [{"paso": "p2", "id": "enl_bi",
                                   "fuente": "hecho del texto: x"}]}}
    assert D.citas_de(rev) == ["Proposición 3.2"]
    f = D.fila({"titulo": "Lema"}, rev)
    assert f["certificados"] == 2 and f["con_enlace"] == ["p2"]
    assert f["enlaces"] == [("p2", "hecho del texto: x")]
    res = D.resumen([({"titulo": "Lema"}, rev)])
    assert res["enlaces"] == 1 and res["con_enlace"] == 1
    fr = D.frases(res)
    assert any("escribió desde el texto 1 hecho" in x for x in fr)
    # el paso que solo se sigue con un hecho del sistema se cuenta aparte (19-12-2026)
    assert any("se siguen 2 de los 2 pasos de esas pruebas: 1, sin nada que pusiera el "
               "sistema; y 1, solo si vale algún hecho que escribió el sistema." in x for x in fr)
    assert fr[0] == "De 1 prueba revisada, 1 está bien hecha (relativa a lo que toma de fuera)."
    # lo que toma de fuera, nombrado (29-11-2026: también supuestos y estructuras)
    assert any("y los hechos que escribió el sistema" in x for x in fr)
    # una línea por hecho, con su número y su paso (20-12-2026)
    assert ("Lema", "Comprueba F1, que escribió el sistema para unir p2 con lo anterior y Lean "
                    "toma sin comprobar: x.") in D.para_revisar(res)


def test_tiene_hipotesis_mira_el_cuerpo_y_no_los_tipos():
    # el guardián del camino: la flecha del TIPO de f no es una hipótesis
    assert not E.tiene_hipotesis("∀ (f : Punto → ℝ), Continuo f")
    assert not E.tiene_hipotesis("∀ x : Punto → ℝ, Continuo x")
    assert E.tiene_hipotesis("∀ (f : Punto → ℝ), Continuo f → Acotada f")
    assert E.tiene_hipotesis("∀ x ∈ S, P x")                 # la ligadura con condición
    assert E.tiene_hipotesis("∀ (D S : Set G), (∀ g ∈ D, Q g) → R D S")
    assert E.tiene_hipotesis("∀ (W : Set P), (A W → B W)")
    assert E.tiene_hipotesis("A → B")                        # sin «para todo», también
    assert not E.tiene_hipotesis("Biholo Ω")


def test_una_cita_del_texto_que_no_esta_en_el_texto_se_dice():
    r = E.leer_respuesta(_respuesta(
        {"paso": "p2", "id": "a", "fuente": "hecho del texto: x", "cita": "Ωbe a component",
         "prop": "∀ W : Set Punto, Metrico W → Biholo W"},
        {"paso": "p2", "id": "b", "fuente": "hecho del texto: y", "cita": "algo inventado",
         "prop": "∀ W : Set Punto, Componente W → Biholo W"}),
        _formal(), ["p2"], "let Ω be a  component")
    (_p, _i, _pr, fa, _c, ta), (_p2, _i2, _pr2, fb, _c2, tb) = r.enlaces
    assert ta and "no está tal cual" not in fa          # sin espacios, sí está
    assert not tb and fb.endswith("[su cita no está tal cual en el texto]")


# ═══ el ∃ sin tipo sobre un objeto ya declarado (28-11-2026, el agente probador) ═══
def test_un_existencial_sin_tipo_sobre_el_objeto_declarado_se_quita():
    from nucleo.revisor.formal import normalizar_objetos, objeto_religado
    lect = Lectura.de_dict({"hipotesis": [{"id": "h1", "dice": "n impar"}],
                            "conclusion": "n² impar", "pasos": [
        {"id": "p1", "clase": "obtiene", "afirma": "existe k con n = 2k + 1"},
        {"id": "p2", "clase": "afirma", "afirma": "n² = 2(2k² + 2k) + 1", "usa": ["p1"]}]})
    f = Formal(variables=[Variable("n", "ℤ")], hipotesis=[("h1", "Odd n")],
               conclusion="Odd (n ^ 2)",
               pasos={"p1": PasoFormal("p1", "∃ k, n = 2 * k + 1", [Variable("k", "ℤ")]),
                      "p2": PasoFormal("p2", "n ^ 2 = 2 * (2 * k ^ 2 + 2 * k) + 1")})
    assert objeto_religado(f.pasos["p1"]) == ["k"]          # la k declarada, libre
    normalizar_objetos(f, lect)
    assert f.pasos["p1"].prop == "n = 2 * k + 1" and objeto_religado(f.pasos["p1"]) == []
    # si el ∃ liga otra letra que la declarada, no se toca
    f.pasos["p1"] = PasoFormal("p1", "∃ m, n = 2 * m + 1", [Variable("k", "ℤ")])
    normalizar_objetos(f, lect)
    assert f.pasos["p1"].prop == "∃ m, n = 2 * m + 1"


def test_con_un_objeto_libre_delante_no_se_buscan_contraejemplos():
    # la red de seguridad: si otro ∃ se escapa, el paso queda «no decidido», nunca refutado
    from nucleo.revisor import decidir as D
    from nucleo.revisor.formal import Binder
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p1", "clase": "obtiene", "afirma": "existe k"},
        {"id": "p2", "clase": "afirma", "afirma": "algo de k", "usa": ["p1"]}]})
    f = Formal(variables=[Variable("n", "ℤ")], conclusion="True",
               pasos={"p1": PasoFormal("p1", "∃ k, n = 2 * k + 1", [Variable("k", "ℤ")]),
                      "p2": PasoFormal("p2", "n = 2 * k + 1")})
    d = Declaracion("p2", "paso_p2", [Binder("n", "ℤ", "var"), Binder("k", "ℤ", "objeto", "p1"),
                                     Binder("o_p1", "∃ k, n = 2 * k + 1", "prop_objeto", "p1")],
                    "n = 2 * k + 1")

    class Sesion:
        def comando(self, texto, env=None):
            from nucleo.lean.sesion import Respuesta
            if ":= by sorry" in texto:
                return Respuesta(clase="progresa", env=9, mensajes=[
                    {"severity": "warning", "data": "declaration uses `sorry`"}])
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": "no"}])
    dec_ = D.decidir_afirmacion(Sesion(), 1, lect, f, "p2", d, d)
    assert dec_.estado == "no_decidido" and "k" in dec_.nota and not dec_.testigo


def test_los_objetos_de_pasos_se_dicen_en_la_fuente():
    f = _formal()
    # el objeto x lo introduce un paso ANTERIOR (p1); desde el 29-11-2026 uno de un paso
    # de detrás no puede salir en el hecho (`objetos_desde`, abajo)
    f.pasos = {"p1": PasoFormal("p1", "Metrico Ω", nuevas=[Variable("x", "Punto")]),
               "p2": PasoFormal("p2", "Biholo Ω")}
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "x", "fuente": "hecho del texto: y", "cita": "",
        "prop": "Metrico Ω → x = x → Biholo Ω"}), f, ["p2"], "")
    (_p, _i, prop, fuente, _c, _t), = r.enlaces
    assert prop.startswith("∀ (x : Punto), (Metrico Ω) → ")
    assert "[sobre x tal como los definen sus pasos]" in fuente


def test_un_hecho_no_habla_de_los_objetos_de_un_paso_de_detras():
    f = _formal()
    f.pasos["p3"] = PasoFormal("p3", "Metrico Ω", nuevas=[Variable("x", "Punto")])
    r = E.leer_respuesta(_respuesta({
        "paso": "p2", "id": "x", "fuente": "hecho del texto: y", "cita": "",
        "prop": "Metrico Ω → x = x → Biholo Ω"}), f, ["p2"], "")
    assert not r.enlaces and r.propios == [("p2", "Metrico Ω → x = x → Biholo Ω")]


def test_bien_hecha_solo_con_hechos_de_enlace_lleva_la_condicion_en_el_titulo():
    from nucleo.revisor.informe import titulo_de_la_prueba
    rev = {"veredicto_prueba": "bien_hecha", "formal": {"enlaces": [{"id": "a"}, {"id": "b"}]}}
    assert titulo_de_la_prueba(rev) == (
        "La prueba se sigue, si valen los 2 hechos que escribió el sistema", "ambar")
    assert titulo_de_la_prueba({"veredicto_prueba": "bien_hecha", "formal": {}})[0] == \
        "La prueba está bien hecha"


# ═══ el contexto del documento (28-11-2026, la Proposición 3.2 del usuario) ═══
def test_la_lectura_lleva_el_contexto_y_lee_los_supuestos_del_documento():
    from nucleo.revisor import lectura as L
    p, _ = L.prompt("Prop. Ω es completa. Proof. K es compacto, luego …", "paper",
                    contexto="Sea K ⊂ X un compacto y Ω una componente de U.")
    assert "lo que va ANTES del enunciado" in p and "Sea K ⊂ X un compacto" in p
    assert "lo que va ANTES del enunciado" not in L.prompt("Prop. x. Proof. y.", "paper")[0]
    lect = L.leer_respuesta(json.dumps({
        "enunciado": {"hipotesis": [{"id": "h1", "dice": "E < ∞"},
                                    {"id": "h2", "dice": "K es compacto", "del_contexto": True}],
                      "conclusion": "Ω es completa"},
        "pasos": [{"id": "p1", "clase": "afirma", "afirma": "Ω es completa"}]},
        ensure_ascii=False), "K es compacto, luego Ω es completa")
    assert [(h.id, h.del_contexto) for h in lect.hipotesis] == [("h1", False), ("h2", True)]
    assert L.Lectura.de_dict(lect.a_dict()).hipotesis[1].del_contexto is True


def test_el_veredicto_dice_los_supuestos_tomados_del_documento():
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True)}
    cert = {"auditoria_completa": True, "composicion_certificada": True}
    _p, _e, frase = veredictos(dd, cert, False, del_documento=("K es compacto",))
    # en singular (la revisión de los mensajes, 29-11-2026: «se tomaron un supuesto»)
    assert "Del documento se tomó un supuesto general" in frase and "«K es compacto»" in frase
    # y el enunciado dice con qué es verdadero (antes: «verdadero : Lean lo demostró así»)
    assert "El enunciado, tal como está escrito en Lean, es verdadero con los supuestos del documento" in frase


def test_un_afirma_que_introduce_objetos_se_lee_como_obtiene():
    # la Proposición 3.2 desde la app: «H0 = sup h(x0) < ∞» como «afirma» con H0 en
    # "nuevas"; nadie veía H0 y siete pasos no se podían escribir
    from nucleo.revisor.formal import normalizar_objetos
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p6", "clase": "afirma", "afirma": "H0 = sup h(x0) < ∞"},
        {"id": "p7", "clase": "afirma", "afirma": "algo con H0"}]})
    f = Formal(variables=[Variable("x0", "ℝ")], conclusion="True",
               pasos={"p6": PasoFormal("p6", "x0 ≤ H0", [Variable("H0", "ℝ")]),
                      "p7": PasoFormal("p7", "H0 ≥ x0")})
    normalizar_objetos(f, lect)
    assert [p.clase for p in lect.pasos] == ["obtiene", "afirma"]
    assert any("introduce H0" in a for a in f.avisos)


def test_una_definicion_de_varios_objetos_se_compone():
    from nucleo.revisor import decidir as D
    from nucleo.revisor.formal import declaracion, pegamento
    lect = Lectura.de_dict({"hipotesis": [], "conclusion": "", "pasos": [
        {"id": "p1", "clase": "define", "afirma": "u = a y w = u * 2"},
        {"id": "p2", "clase": "afirma", "afirma": "w = a * 2", "usa": ["p1"]}]})
    f = Formal(variables=[Variable("a", "ℝ")], conclusion="True",
               pasos={"p1": PasoFormal("p1", "u = a ∧ w = u * 2",
                                       [Variable("u", "ℝ"), Variable("w", "ℝ")]),
                      "p2": PasoFormal("p2", "w = a * 2")})
    from dataclasses import asdict
    dd = {"p1": Decision("p1", "objeto"),
          "p2": Decision("p2", "se_sigue", declaracion=asdict(declaracion(lect, f, "p2"))),
          "pegamento": Decision("pegamento", "se_sigue",
                                declaracion=asdict(pegamento(lect, f)))}
    texto, motivo = D.composicion(lect, f, dd)
    assert motivo == ""
    assert ("obtain ⟨u, w, o_p1⟩ : ∃ (u : ℝ) (w : ℝ), u = a ∧ w = u * 2 := ⟨_, _, by "
            "repeat' (first | rfl | intro _ | constructor)⟩") in texto


def test_un_hecho_de_enlace_sobre_la_prueba_no_es_una_cita_que_no_vale():
    from nucleo.revisor.formal import citas_que_no_valen
    f = _formal()
    f.citados.append(("enl_x", "Metrico Ω → Biholo Ω", "enlace de p2 · hecho del texto: y"))
    f.citados.append(("lema_9", "Biholo Ω", "Lema 9"))
    assert [c[0] for c in citas_que_no_valen(f)] == ["lema_9"]
