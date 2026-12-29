# -*- coding: utf-8 -*-
"""El documento entero (27-11-2026): el veredicto del documento, los pasos que
certificó Lean, lo citado que hay que comprobar y lo que conviene mirar, desde las
decisiones de Lean de cada revisión (`nucleo/revisor/documento.py`), en la página y en
el informe en PDF. Es lo que se dio a mano para el paper modelo."""
from __future__ import annotations

import pathlib

from nucleo.revisor import documento as doc

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def _rev(prueba, enunciado, decisiones, citas=(), abstractos=0):
    return {"veredicto_prueba": prueba, "veredicto_enunciado": enunciado,
            "resumen": "", "decisiones": decisiones, "segundos": 30,
            "formal": {"citados": [["c%d" % k, "∀ x, P x", f] for k, f in enumerate(citas)],
                       "abstractos": [{"nombre": "A%d" % k, "tipo": "Prop"}
                                      for k in range(abstractos)]}}


def _d(estado, cert=False):
    return {"estado": estado, "certificado": cert}


TEOREMA = ({"titulo": "Teorema A"}, _rev(
    "bien_hecha", "verdadero_relativo",
    {"p1": _d("se_sigue", True), "p2": _d("se_sigue", True), "pegamento": _d("se_sigue", True)},
    citas=("Lema 2.1", "Proposición 4.1", "Lema 2.1"), abstractos=3))
COROLARIO = ({"titulo": "Corolario 6.5"}, _rev(
    "sin_decidir", "no_decidido",
    {"p1": _d("se_sigue", True), "p10": _d("se_sigue", True), "p2": _d("no_decidido"),
     "p3": _d("no_se_sigue_de_lo_citado", True), "p4": _d("supuesto"),
     "pegamento": _d("no_decidido")},
    citas=("Teorema A",)))


def test_cuenta_solo_los_pasos_de_la_persona():
    f = doc.fila(*COROLARIO)
    # p4 es un supuesto y el pegamento es estructura: no son pasos que se juzguen
    assert f["pasos"] == 4
    # p1 y p10 se siguen; p3 está certificado, pero como hueco de cita: va en
    # `huecos_de_cita` y no en los refutados (29-11-2026, se contaba en los dos)
    assert f["certificados"] == 2 and f["refutados"] == 0
    assert f["sin_decidir"] == ["p2"]
    assert f["huecos_de_cita"] == ["p3"]
    assert f["estructura_sin_certificar"] == ["pegamento"]


def test_las_citas_salen_sin_repetir_y_en_su_orden():
    assert doc.citas_de(TEOREMA[1]) == ["Lema 2.1", "Proposición 4.1"]
    res = doc.resumen([TEOREMA, COROLARIO])
    assert res["citas"] == ["Lema 2.1", "Proposición 4.1", "Teorema A"]


def test_el_orden_de_los_pasos_es_el_numerico():
    rev = _rev("sin_decidir", "no_decidido",
               {"p10": _d("no_decidido"), "p2": _d("no_decidido"), "p1.r1": _d("no_decidido")})
    assert doc.fila({"titulo": "x"}, rev)["sin_decidir"] == ["p1.r1", "p2", "p10"]


def test_el_veredicto_del_documento_dice_lo_que_decidio_lean():
    fr = doc.frases(doc.resumen([TEOREMA, COROLARIO]))
    # «bien hecha» de una prueba que cita va con su «relativa» (28-11-2026)
    assert fr[0] == ("De 2 pruebas revisadas, 1 está bien hecha (relativa a lo que toma de "
                     "fuera) y 1 queda sin decidir del todo.")
    # el alcance va arriba (20-12-2026): antes de las cifras, hasta dónde llega Lean
    assert fr[1].startswith("En 1 prueba hay nociones que Mathlib no tiene")
    assert "no lo que esas nociones son" in fr[1]
    assert fr[2] == "Lean comprobó que se siguen 4 de los 6 pasos de esas pruebas."
    assert "En 1 paso certificó que no se sigue de lo que cita." in fr
    junto = " ".join(fr)
    assert "1 verdadero si lo es lo que toma de fuera (los resultados citados)" in junto
    assert "falta una cita o una definición" in junto and "Corolario 6.5" in junto
    assert "3 resultados distintos que el sistema toma como hipótesis" in junto
    assert "nociones que Mathlib no tiene" in junto


def test_lo_que_conviene_mirar_va_pieza_a_pieza():
    mirar = doc.para_revisar(doc.resumen([TEOREMA, COROLARIO]))
    assert [t for t, _ in mirar] == ["Corolario 6.5", "Corolario 6.5"]
    assert "p3 no se sigue de lo que cita" in mirar[0][1]
    assert "Lean no decidió p2" in mirar[1][1]
    assert "no dice que el paso esté mal" in mirar[1][1]


def test_el_veredicto_del_documento_no_calla_ningun_paso():
    """Leyendo un PDF (28-12-2026): de 8 pasos explicaba 4 y callaba los otros 4, que eran vacuos.
    Un paso en cada estado que hay, y cada uno en un montón y solo en uno."""
    from nucleo.revisor.decidir import ESTADOS
    sin_lean = ("no_decidido", "no_formalizado", "no_se_miro")
    decs = {"p%d" % k: {"id": "p%d" % k, "estado": e, "certificado": e not in sin_lean,
                        "depende": "limpio" if e in doc.SE_SIGUEN else "", "nota": ""}
            for k, e in enumerate([e for e in ESTADOS if e not in doc.NO_SE_JUZGAN], 1)}
    # y un vacuo que el compilado final no confirmó: no está decidido
    decs["p90"] = {"id": "p90", "estado": "vacuo", "certificado": False, "nota": ""}
    rev = {"veredicto_prueba": "no_se_sigue", "decisiones": decs, "lectura": {}, "formal": {}}
    f = doc.fila({"titulo": "Lema 1"}, rev)
    montones = [k for ks in f["reparto"].values() for k in ks] + [
        k for c in ("no_se_siguen", "huecos_de_cita", "dependen_de_falso", "vacuos", "sin_decidir",
                    "no_formalizados", "sueltos") for k in f[c]]
    assert sorted(montones) == sorted(decs) and f["pasos"] == len(decs)
    dicho = " ".join(doc.frases(doc.resumen([({"titulo": "Lema 1"}, rev)])))
    assert "En 1 paso, lo que tiene delante se contradice" in dicho
    assert "1 paso se apoya en un paso que no se sigue" in dicho
    vacuo = f["vacuos"][0]
    assert any("Lo que tiene delante %s se contradice" % vacuo in x
               for _t, x in doc.para_revisar(doc.resumen([({"titulo": "Lema 1"}, rev)])))


def test_sin_pruebas_lo_dice():
    assert doc.frases(doc.resumen([])) == ["No se revisó ninguna prueba."]


def test_el_informe_en_pdf_trae_el_documento():
    from nucleo.revisor.informe import InformeDeRevision
    tex = InformeDeRevision("paper.pdf", [TEOREMA, COROLARIO]).tex()
    assert "\\section*{El documento}" in tex
    assert "Veredicto del documento" in tex
    assert "Lo que citan las pruebas" in tex
    assert "Lo que conviene mirar" in tex
    assert "2 de 2" in tex and "2 de 4" in tex and "Pasos que se siguen" in tex
    # con una sola prueba, el informe es el de siempre
    uno = InformeDeRevision("p.pdf", [TEOREMA]).tex()
    assert "\\section*{El documento}" not in uno


def test_el_pdf_sin_latex_tambien_trae_el_documento():
    import fitz
    from nucleo.revisor.informe import _pdf_sencillo
    datos = _pdf_sencillo("paper.pdf", [TEOREMA, COROLARIO])
    with fitz.open(stream=datos, filetype="pdf") as d:
        txt = "".join(p.get_text() for p in d)
    assert "EL DOCUMENTO" in txt
    assert "falta una cita o una definición" in txt


def test_la_pagina_deja_marcar_todas_y_pinta_el_documento():
    fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
    assert "Marcar todas" in fuente and "on_change=_marcar_todas" in fuente
    # `_docrev` y no `_doc`: pisaba al `nucleo.documento` de la función (28-11-2026)
    assert "_docrev.resumen(hechas)" in fuente and "#### El documento" in fuente
    # las casillas se siembran una vez, sin `value=` (si no, «Marcar todas» no podría
    # cambiarlas sin un aviso de Streamlit)
    assert 'value=len(piezas) == 1, label_visibility="collapsed"' not in fuente


# ── Lo que el revisor aprendió del paper (27-11-2026) ───────────────────────────
def _decl(binders, prop):
    from nucleo.revisor.formal import Binder, Declaracion
    return Declaracion(id="p2", nombre="paso_p2", prop=prop, contexto="maximo",
                       binders=[Binder(n, t, r) for n, t, r in binders])


COR_6_5_P2 = [("Grp", "Type", "abstracto"), ("RetBola", "ℕ → Grp → Prop", "abstracto"),
              ("LibreTorsion", "Grp → Prop", "abstracto"),
              ("SubIndiceFinito", "Grp → Grp → Prop", "abstracto"),
              ("cd", "Grp → ℕ", "abstracto"), ("n", "ℕ", "var"), ("Γ", "Grp", "var"),
              ("h1", "RetBola n Γ", "hip"),
              ("triangulacion", "∀ (m : ℕ) (G0 : Grp), RetBola m G0 → LibreTorsion G0 → "
                                "cd G0 = 2 * m", "citado")]


def test_el_contramodelo_hace_falso_un_predicado_cada_vez():
    from nucleo.revisor.decidir import tacticas_de_contramodelo
    tacs = tacticas_de_contramodelo(_decl(COR_6_5_P2, "∃ (Γ0 : Grp), SubIndiceFinito Γ0 Γ ∧ "
                                                      "LibreTorsion Γ0"))
    # el modelo todo verdadero y uno por cada uno de los tres predicados
    assert len(tacs) == 4
    assert "(fun _ => False)" not in tacs[0]
    assert any("Unit (fun _ _ => True) (fun _ => False)" in t for t in tacs)
    # las hipótesis y las citas se cumplen sin la `h` entera, que agotaba los latidos
    assert all("(by clear h; intros; simp_all)" in t and t.endswith("simp at hh") for t in tacs)
    assert all("try" not in t for t in tacs)


def test_sin_modelo_si_hay_un_tipo_de_orden_superior():
    from nucleo.revisor.decidir import tacticas_de_contramodelo
    raro = COR_6_5_P2 + [("F", "(Grp → Prop) → Prop", "abstracto")]
    assert tacticas_de_contramodelo(_decl(raro, "True")) == []


def test_las_citas_con_o_se_instancian_en_las_variables():
    from nucleo.revisor.decidir import instanciar_disyunciones
    d = _decl([("Elem", "Type", "abstracto"), ("γ", "Elem", "var"), ("Γ", "Grp", "var"),
               ("finito_o_infinito", "∀ g : Elem, OrdenFinito g ∨ OrdenInfinito g", "externo"),
               ("otra", "∀ g : Elem, OrdenFinito g → P g", "externo")], "True")
    assert instanciar_disyunciones(d) == ("have inst_0 := finito_o_infinito γ\ntauto",)
    sin = _decl([("γ", "Elem", "var"), ("otra", "∀ g : Elem, P g", "citado")], "True")
    assert instanciar_disyunciones(sin) == ()


def test_las_tacticas_nuevas_no_llevan_try():
    """`try a; b` es `try (a; b)` en Lean 4.29: dentro de un `first`, una rama con
    `try` no falla nunca y tapa a las demás."""
    from nucleo.revisor.decidir import LOGICA, PARTIR
    nuevas = [t for t in LOGICA if t != PARTIR]
    assert any(t.startswith("simp only [imp_and, forall_and] at *") for t in nuevas)
    assert all("try" not in t for t in nuevas)


# ── Un paso que el modelo no escribió no tumba la revisión (28-11-2026) ─────────
def _lectura_con_hechos():
    from nucleo.revisor.lectura import Lectura
    return Lectura.de_dict({
        "hipotesis": [{"id": "h1", "dice": "P"}], "conclusion": "Q",
        "pasos": [{"id": "p1", "clase": "afirma", "afirma": "R", "hechos": ["por S"]},
                  {"id": "p2", "clase": "afirma", "afirma": "Q", "usa": ["p1"]}]})


def _respuesta(pasos):
    import json
    return json.dumps({"variables": [], "abstractos": [{"nombre": "P", "tipo": "Prop"},
                                                       {"nombre": "Q", "tipo": "Prop"}],
                       "hipotesis": [{"id": "h1", "prop": "P"}], "conclusion": "Q",
                       "citados": [], "pasos": [{"id": i, "prop": "Q"} for i in pasos]})


def test_un_hecho_sin_escribir_no_tumba_la_formalizacion():
    """Con Haiku, en la Proposición 4.1 del paper faltaban tres hechos de 40 y la
    revisión entera acababa en «no se pudo revisar» tras dos llamadas."""
    from nucleo.revisor.formal import excluidos_delante, leer_respuesta
    lect = _lectura_con_hechos()
    f = leer_respuesta(_respuesta(["p1", "p2"]), lect)
    assert f.error == ""
    assert f.sin_escribir == ["p1.r1"]
    assert any("no escribió en Lean p1.r1" in a for a in f.avisos)
    # sin él delante no se certifica ninguna refutación, en ningún paso
    assert excluidos_delante(lect, f, "p2") == ["p1.r1"]
    assert excluidos_delante(lect, f, "pegamento") == ["p1.r1"]


def test_sin_ningun_paso_sigue_siendo_un_error():
    from nucleo.revisor.formal import leer_respuesta
    f = leer_respuesta(_respuesta([]), _lectura_con_hechos())
    assert f.error.startswith("La formalización no trae")


def test_lo_sin_escribir_sobrevive_a_la_grabacion():
    from nucleo.revisor.formal import Formal, leer_respuesta
    f = leer_respuesta(_respuesta(["p1", "p2"]), _lectura_con_hechos())
    assert Formal.de_dict(f.a_dict()).sin_escribir == ["p1.r1"]
    # y las grabaciones viejas, sin el campo, se siguen leyendo
    d = f.a_dict()
    d.pop("sin_escribir")
    assert Formal.de_dict(d).sin_escribir == []


def test_las_notaciones_traen_su_modulo():
    """`ℂ` no es un nombre de Mathlib sino notación: `modulo_de` no lo encontraba y
    la base de la Proposición 4.1 de Haiku caía con «Unknown identifier `ℂ`»."""
    import os
    from nucleo.revisor.decidir import _NOTACIONES, modulo_de_nombre
    assert modulo_de_nombre("ℂ") == "Mathlib.Data.Complex.Basic"
    base = os.path.join(str(RAIZ), ".lake", "packages", "mathlib")
    if os.path.isdir(base):
        for m in _NOTACIONES.values():
            assert os.path.exists(os.path.join(base, *m.split(".")) + ".lean"), m


def test_una_resta_sobre_un_tipo_abstracto_se_supone():
    """Con Haiku, el Lema 2.1 escribió `f q - c` sobre un tipo abstracto:
    Lean pide `HSub Elem Elem ?m` y la base entera caía. Una resta sin
    axiomas la admite cualquier tipo: se supone, como una topología."""
    from nucleo.revisor.decidir import _homogenea, _instancias_que_faltan
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(abstractos=[Variable("Elem", "Type")])
    error = ("failed to synthesize instance of type class HSub Elem Elem ?m.17 "
             "Hint: Type class instance resolution failures can be inspected")
    assert _instancias_que_faltan(error, f) == ["Sub Elem"]
    assert _homogenea("HAdd X Y ?m.3") == "HAdd X Y ?m.3"      # tipos distintos: no
    # sobre un tipo concreto, nunca
    assert _instancias_que_faltan("failed to synthesize instance of type class "
                                  "HSub ℝ ℝ ?m.4 Hint:", f) == []
    # y lo que dice algo del tipo (un grupo) sigue sin suponerse por una cita
    assert _instancias_que_faltan("failed to synthesize instance of type class "
                                  "AddGroup Elem Hint:", f) == []


# ═══ la base, pieza a pieza (28-11-2026) ══════════════════════════════════════
class _SesionConPiezasMalas:
    """Abre cualquier cabecera; una declaración no tipa si lleva alguna de las
    ligaduras `malas` (por su nombre), como Lean con una `B` sin declarar."""

    def __init__(self, malas=(), error="Unknown identifier `B` Note: It is not possible"):
        from nucleo.lean.sesion import Respuesta
        self.R, self.malas, self.error, self.pedidos = Respuesta, set(malas), error, 0

    def comando(self, texto, env=None):
        self.pedidos += 1
        if texto.startswith("import ") or "_nle_base" not in texto:
            return self.R(clase="progresa", env=1 if texto.startswith("import ") else 7)
        if any("(%s :" % m in texto for m in self.malas):
            return self.R(clase="error", mensajes=[{"severity": "error", "data": self.error}])
        return self.R(clase="progresa", env=7)


def _formal_con_cita_mala():
    from nucleo.revisor.formal import Formal, Variable
    return Formal(abstractos=[Variable("Proyectivo", "Type"),
                              Variable("Bola", "Proyectivo → Prop")],
                  variables=[Variable("z", "Proyectivo")],
                  hipotesis=[("h1", "Bola z")],
                  citados=[("c1", "∀ w : Proyectivo, Bola w → Bola w", "Lema 1"),
                           ("ley_de_B", "∀ w : Proyectivo, B w = B w", "hecho del texto"),
                           ("c3", "Bola z → Bola z", "Prop. 2")],
                  conclusion="Bola z")


def test_la_biseccion_encuentra_la_primera_pieza_que_no_tipa():
    from nucleo.revisor.decidir import _primera_que_no_tipa
    from nucleo.revisor.formal import base
    bs = base(_formal_con_cita_mala())
    nombres = [b.nombre for b in bs]
    s = _SesionConPiezasMalas({"ley_de_B"})
    assert _primera_que_no_tipa(s, 7, bs) == nombres.index("ley_de_B")
    assert s.pedidos <= 2 + 3                      # entera, vacía y ⌈log₂ 7⌉ prefijos
    assert _primera_que_no_tipa(_SesionConPiezasMalas(), 7, bs) == -1
    # si ni la base vacía tipa, es la cabecera: no se culpa a ninguna pieza
    class Rota(_SesionConPiezasMalas):
        def comando(self, texto, env=None):
            return self.R(clase="error", mensajes=[{"severity": "error", "data": "x"}])
    assert _primera_que_no_tipa(Rota(), 7, bs) is None


def test_una_cita_que_no_tipa_se_deja_fuera_y_la_revision_sigue():
    """Con Haiku y la regla de los «hechos del texto», la Proposición 4.1 citó
    `B_z = det(∂w/∂z) B_w` con una `B` sin declarar: la base no tipaba y los 18
    pasos quedaban sin mirar."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import excluidos_delante
    from nucleo.revisor.lectura import Lectura, Paso
    f = _formal_con_cita_mala()
    env, _m, motivo = dec.reparar_cabecera(_SesionConPiezasMalas({"ley_de_B"}), [], f)
    assert env is not None and motivo == ""
    assert [c[0] for c in f.citados] == ["c1", "c3"]            # las demás, intactas
    assert [x[:2] for x in f.fuera_de_la_base] == [["externo", "ley_de_B"]]
    aviso, = [a for a in f.avisos if "ley_de_B" in a]
    assert "la cita ley_de_B" in aviso and "Unknown identifier `B`" in aviso
    assert "Note:" not in aviso                                # sin la nota larga de Lean
    # sin ella delante, ningún paso se puede refutar
    lect = Lectura(pasos=[Paso(id="p1", clase="afirma", afirma="z está en la bola")])
    assert excluidos_delante(lect, f, "p1") == ["ley_de_B"]
    assert excluidos_delante(lect, f, "pegamento") == ["ley_de_B"]


def test_una_hipotesis_que_no_tipa_cuenta_como_perdida():
    from nucleo.revisor import decidir as dec
    f = _formal_con_cita_mala()
    f.citados = []
    env, _m, _ = dec.reparar_cabecera(_SesionConPiezasMalas({"h1"}), [], f)
    assert env is not None and f.hipotesis == [] and f.hipotesis_fuera == ["h1"]


def test_lo_que_se_deja_fuera_tiene_tope():
    from nucleo.revisor import decidir as dec
    f = _formal_con_cita_mala()
    f.fuera_de_la_base = [["externo", "x%d" % i, "True", ""]
                          for i in range(dec.MAX_FUERA_DE_LA_BASE)]
    env, _m, motivo = dec.reparar_cabecera(_SesionConPiezasMalas({"ley_de_B"}), [], f)
    assert env is None and "base común" in motivo and len(f.citados) == 3


def test_lo_fuera_de_la_base_sobrevive_a_la_grabacion():
    from nucleo.revisor.formal import Formal
    f = _formal_con_cita_mala()
    f.fuera_de_la_base = [["externo", "ley_de_B", "∀ w, B w = B w", "Unknown identifier"]]
    assert Formal.de_dict(f.a_dict()).fuera_de_la_base == f.fuera_de_la_base
    d = f.a_dict()
    d.pop("fuera_de_la_base")                     # una grabación de antes del 28-11
    assert Formal.de_dict(d).fuera_de_la_base == []


def test_las_letras_que_se_parecen_se_cambian_por_las_suyas():
    """Del PDF sale `∆` (incremento) por `Δ`, y Lean no lo acepta como nombre: en el
    Teorema A con Haiku la base caía con «expected token»."""
    import json
    from nucleo.revisor.formal import leer_respuesta, normalizar_letras
    # el incremento, el menos tipográfico y el OHMIO (U+2126), que se ve como Ω
    texto, cambios = normalizar_letras("∆ ⊆ G ∧ a − b = Ω")
    assert texto == "Δ ⊆ G ∧ a - b = Ω"
    assert cambios == ["Ω", "∆", "−"]
    assert normalizar_letras("Δ ⊆ G")[1] == []                  # lo bueno no se toca
    # ℝ, x₁, ² y ≠ NO se tocan (la forma NFKC los rompería)
    assert normalizar_letras("∀ x₁ : ℝ, x₁ ^ 2 ≠ -1 ∧ x₁² ∉ ∅")[1] == []
    lect = _lectura_con_hechos()
    d = json.loads(_respuesta(["p1", "p1.r1", "p2"]))
    d["variables"] = [{"nombre": "∆", "tipo": "Prop"}]
    f = leer_respuesta(json.dumps(d, ensure_ascii=False), lect)
    assert [v.nombre for v in f.variables] == ["Δ"]
    assert any("se parecen a letras" in a and "∆" in a for a in f.avisos)


def test_lo_que_se_usa_como_tipo_y_mathlib_no_declara_es_un_tipo_abstracto():
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(abstractos=[Variable("EsAbierto", "Set ℙ → Prop")], variables=[Variable("x", "ℙ")])
    assert dec._usado_como_tipo("ℙ", f)
    assert not dec._usado_como_tipo("dim", Formal(abstractos=[Variable("F", "Fin (dim V) → Prop")]))
    assert not dec._usado_como_tipo("B", Formal(citados=[("c", "∀ z, B z = B z", "")]))
    probados = set()
    err = "Unknown identifier `ℙ` Note: It is not possible to treat `ℙ`"
    assert dec._suponer_tipos_desconocidos(f, err, probados) == ["ℙ"]
    assert (f.abstractos[0].nombre, f.abstractos[0].tipo) == ("ℙ", "Type")
    assert dec._suponer_tipos_desconocidos(f, err, probados) == []    # una vez
    # de punta a punta: con `ℙ` declarado, la base tipa
    class Sesion(_SesionConPiezasMalas):
        def comando(self, texto, env=None):
            if "_nle_base" in texto and "(ℙ : Type)" not in texto and "ℙ" in texto:
                return self.R(clase="error", mensajes=[{"severity": "error", "data": err}])
            return super().comando(texto, env)
    g = Formal(abstractos=[Variable("EsAbierto", "Set ℙ → Prop")], conclusion="True")
    env, _m, motivo = dec.reparar_cabecera(Sesion(), [], g)
    assert env is not None and motivo == "" and g.fuera_de_la_base == []
    assert any("ℙ como un tipo" in a for a in g.avisos)


def test_cuantos_argumentos_lleva_una_notacion():
    from nucleo.revisor.decidir import _argumentos_detras as args
    def tras(t, token):
        return args(t, t.index(token) + len(token))
    assert tras("Set (ℙ ℂ (Fin (n + 1) → ℂ)) → Prop", "ℙ") == 2
    assert tras("ℙ n → Prop", "ℙ") == 1 and tras("Set ℙ", "ℙ") == 0
    assert tras("𝓝 x ≤ F", "𝓝") == 1 and tras("𝓝[s] x", "𝓝") == -1
    assert tras("ℙ ⟨a, b⟩ V)", "ℙ") == 2


def test_una_notacion_con_alcance_se_escribe_por_su_nombre():
    """Con Haiku, la Proposición 4.1 escribió `ℙ ℂ (Fin (n + 1) → ℂ)`, la
    proyectivización de Mathlib, que es `scoped`: la base no tipaba."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, Variable
    err = "Unknown identifier `ℙ` Note: It is not possible to treat `ℙ`"
    f = Formal(abstractos=[Variable("EsAbierto", "Set (ℙ ℂ (Fin (n + 1) → ℂ)) → Prop")])
    assert dec._expandir_con_alcance(f, err, set()) == [
        ("ℙ", "Projectivization", "Mathlib.LinearAlgebra.Projectivization.Basic")]
    assert f.abstractos[0].tipo == "Set (Projectivization ℂ (Fin (n + 1) → ℂ)) → Prop"
    # con un solo argumento es ambigua (la medida, en probabilidad): no se toca
    g = Formal(abstractos=[Variable("P", "ℙ n → Prop")])
    assert dec._expandir_con_alcance(g, err, set()) == [] and g.abstractos[0].tipo == "ℙ n → Prop"
    # y el módulo existe en el Mathlib de este proyecto
    import os
    base = os.path.join(str(RAIZ), ".lake", "packages", "mathlib")
    if os.path.isdir(base):
        for _t, _m, _n, modulo in dec._CON_ALCANCE:
            assert os.path.exists(os.path.join(base, *modulo.split(".")) + ".lean"), modulo


def test_una_estructura_sobre_numeros_se_supone_solo_si_la_pide_el_enunciado():
    """`Module ℝ V` es una estructura sobre V, como `Group G`: con Haiku, el Corolario
    1.1 la presuponía en cinco nociones y la base perdía nueve piezas."""
    from nucleo.revisor.decidir import _instancias_que_faltan, instancia_sobre_abstractos as sobre
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("V", "Type"), Variable("n", "ℕ")])
    assert sobre("Module ℝ V", f, con_escalares=True)
    assert not sobre("Module ℝ V", f)                       # por defecto, como siempre
    assert not sobre("Module V ℝ", f, con_escalares=True)   # diría algo de ℝ
    assert not sobre("Module ℝ ℝ", f, con_escalares=True)   # sobre un tipo concreto
    assert not sobre("Fintype ℝ", f, con_escalares=True)
    assert not sobre("Module n V", f, con_escalares=True)   # n no es un tipo ni un número
    err = ("failed to synthesize instance of type class Module ℝ V Hint: Type class "
           "instance resolution failures can be inspected")
    assert _instancias_que_faltan(err, f, del_enunciado=True) == ["Module ℝ V"]
    assert _instancias_que_faltan(err, f) == []             # desde un paso o una cita, no


# ═══ las nociones sueltas (28-11-2026) ════════════════════════════════════════
def _sueltas_de(prop, **extra):
    from nucleo.revisor.decidir import nociones_sueltas
    from nucleo.revisor.formal import Binder, Declaracion, Formal, Variable
    f = Formal(abstractos=[Variable("Objeto", "Type"), Variable("Opaca", "Objeto → Prop"),
                           Variable("Brillante", "Objeto → Prop"),
                           Variable("Otra", "(Objeto → Prop) → Prop")])
    for k, v in extra.items():
        setattr(f, k, v)
    bs = [Binder("Objeto", "Type", "abstracto"),
          Binder("Brillante", "Objeto → Prop", "abstracto"),
          Binder("M", "Objeto", "var"),
          Binder("encaje", "∀ X : Objeto, Opaca X → Opaca X", "externo", "encaje")]
    return nociones_sueltas(f, Declaracion("p13", "paso_p13", bs, prop))


def test_una_nocion_que_nada_de_delante_menciona_se_dice():
    """Con Haiku, en la Proposición 4.1, 25 de los 28 pasos sin decidir eran un
    predicado nuevo por paso (`Brillante dev B`) sin nada que lo uniera."""
    assert _sueltas_de("Brillante M") == ["Brillante"]
    assert _sueltas_de("Opaca M") == []                  # la cita habla de ella
    assert _sueltas_de("M = M") == []                          # sin nociones abstractas
    # el tipo de otra noción no dice nada de ella: no la «menciona»
    assert _sueltas_de("Brillante M ∧ Opaca M") == ["Brillante"]


def test_con_algo_sin_escribir_delante_no_se_dice_nada():
    assert _sueltas_de("Brillante M", sin_escribir=["p8.r1"]) == []
    assert _sueltas_de("Brillante M", hipotesis_fuera=["h2"]) == []
    # lo que se dejó fuera por no tipar se conoce: si la nombra, no está suelta
    assert _sueltas_de("Brillante M", fuera_de_la_base=[
        ["externo", "c9", "∀ X, Brillante X → Opaca X", "no tipa"]]) == []


def test_el_resumen_no_culpa_a_las_tacticas_de_las_nociones_sueltas():
    from nucleo.revisor.decidir import Decision, nota_de_sueltas
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "no_decidido", sueltas=["Brillante"],
                         nota=nota_de_sueltas(["Brillante"])),
          "p3": Decision("p3", "no_decidido")}
    prueba, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "sin_decidir"
    assert "El p2 usa una noción que nada de lo de delante menciona" in resumen
    assert "Lean no decidió 1 de tus 3 pasos (p3)" in resumen     # p2, aparte
    # (20-12-2026) sin «en la lectura», que es jerga, ni la coletilla, que va en la leyenda
    assert "Escríbelo en la razón del paso y vuelve a comprobar" in resumen
    assert "No es un límite de las tácticas" not in resumen


def test_la_conclusion_suelta_es_un_fallo_de_la_traduccion():
    """20-12-2026: si la conclusión usa nociones que ningún paso nombra, conclusión y pasos
    quedaron sin conectar; no es que falte un hecho en un paso."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "pegamento": Decision("pegamento", "no_decidido", sueltas=["Acotada"])}
    _p, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False)
    assert ("La conclusión, tal como quedó escrita en Lean, usa «Acotada», que ningún paso "
            "nombra") in resumen and "fallo de la traducción" in resumen


def test_tres_rotulos_para_lo_que_lean_no_decidio():
    """20-12-2026: «Lean no lo decidió» decía tres cosas distintas."""
    from nucleo.revisor import dependencias as dep
    abstracta = {"declaracion": {"binders": [{"nombre": "Acotada", "rol": "abstracto"}]}}
    assert dep.etiqueta({"estado": "no_decidido"})[1] == "Lean no lo decidió"
    assert dep.etiqueta({"estado": "no_decidido", "sueltas": ["Acotada"], **abstracta})[1] == (
        "Falta lo que lo une con lo anterior")
    assert dep.etiqueta({"estado": "no_decidido", **abstracta})[1] == (
        "Lean no lo decidió (nociones abstractas)")


def test_el_documento_cuenta_aparte_las_nociones_sueltas():
    """Un paso con una noción que nada de delante menciona no es un hueco de la prueba
    ni un «no se sigue»: con 25 así, «certificó que no se siguen 25 pasos» sonaría a
    que el paper está mal."""
    suelto = dict(_d("no_se_sigue_de_lo_citado", True), sueltas=["Brillante"])
    sin_modelo = dict(_d("no_decidido"), sueltas=["Rara"])
    rev = _rev("sin_decidir", "no_decidido",
               {"p1": _d("se_sigue", True), "p2": suelto, "p3": sin_modelo,
                "p4": _d("no_se_sigue_de_lo_citado", True), "p5": _d("no_decidido")})
    f = doc.fila({"titulo": "Proposición 4.1"}, rev)
    assert f["sueltos"] == ["p2", "p3"]
    assert f["huecos_de_cita"] == ["p4"] and f["refutados"] == 0     # el hueco de verdad
    assert f["sin_decidir"] == ["p5"]
    res = doc.resumen([({"titulo": "Proposición 4.1"}, rev)])
    junto = " ".join(doc.frases(res))
    assert "En 1 paso certificó que no se sigue" in junto
    assert ("En 2 pasos falta lo que los une con lo anterior: lo que afirman usa una noción "
            "que nada de lo de delante menciona" in junto)
    assert "No es un límite" not in junto            # va una vez, en «Cómo leer» (20-12-2026)
    mirar = dict((frase[:2], frase) for _t, frase in doc.para_revisar(res))
    assert any("p2 y p3 usan una noción" in m and "en la lectura" not in m
               for m in mirar.values())


def test_el_resumen_de_la_prueba_tambien_aparta_las_sueltas_con_modelo():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "no_se_sigue_de_lo_citado", certificado=True,
                         falla_contexto="maximo", sueltas=["Brillante"]),
          "p3": Decision("p3", "no_se_sigue_de_lo_citado", certificado=True,
                         falla_contexto="maximo")}
    _p, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False)
    assert "El p2 usa una noción que nada de lo de delante menciona" in resumen
    # el p3 (sin nociones sueltas) sigue con su frase de lo que falta delante
    assert "p3" in resumen.split("El p2 usa")[0] + resumen.split("vuelve a comprobar.")[-1]


def test_el_pegamento_suelto_sigue_con_su_frase():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "pegamento": Decision("pegamento", "no_decidido", sueltas=["EstructuraCociente"])}
    _p, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False)
    assert "El que tus pasos" not in resumen and "usa una noción" not in resumen
    assert "que tus pasos den la conclusión" in resumen
