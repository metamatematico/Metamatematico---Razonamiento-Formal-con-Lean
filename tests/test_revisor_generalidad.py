# -*- coding: utf-8 -*-
"""Lo que el paper modelo enseñó, como CLASE general y probado en otras áreas (29-11-2026).

Pedido del usuario: «que este paper sirva de modelo para reparar, mejorar, integrar
soluciones al sistema, cuando se haga cualquier otra consulta de cualquier otro paper».
Cada test es de un área distinta de la del paper modelo: un absurdo de
teoría de números, un contraejemplo con fracciones, un documento de grupos, cabeceras de
otra revista. Sin API ni Lean.
"""
import re
from pathlib import Path

import pytest


# ═══ el extractor de enunciados: estilos de otras revistas ═════════════════════
OTRA_REVISTA = """Some intro text.
THEOREM 1. Every finite group of prime order is cyclic.
Proof. Take g ≠ e; its order divides p. ■
Theorem 3.2 (Hölder). For f, g we have ‖fg‖₁ ≤ ‖f‖_p ‖g‖_q.
Proof of Theorem 3.2. By Young's inequality. □
Definition 3.3. A group is tame if it is finite.
Lemma A.1: Every tame group is finite.
Proof of Lemma A.1 (a). Immediate from the definition. Q.E.D.
Lemma 5.2 derives from the above.
Lemma 4
Let n be odd. Then n² is odd.
Proof: n = 2k+1. ∎
"""


def test_el_extractor_lee_los_estilos_de_otras_revistas():
    from nucleo.revisor.pruebas_del_documento import de_texto
    ps = {p.titulo: p for p in de_texto(OTRA_REVISTA)}
    assert set(ps) == {"Teorema 1", "Teorema 3.2", "Lema A.1", "Lema 4"}
    # cada prueba con su enunciado: también «Proof of Lemma A.1 (a).» y la caja ■
    assert "Take g" in ps["Teorema 1"].prueba
    assert "Young" in ps["Teorema 3.2"].prueba
    assert "Immediate" in ps["Lema A.1"].prueba
    assert "2k+1" in ps["Lema 4"].prueba


def test_una_definicion_corta_el_enunciado_de_delante():
    from nucleo.revisor.pruebas_del_documento import de_texto
    t = ("Theorem 2. Every compact metric space is complete.\n"
         "Definition 2.1. A space is tame if it is compact.\n"
         "Proof. Cauchy sequences have convergent subsequences. □\n")
    ps = de_texto(t)
    assert len(ps) == 1
    assert "tame" not in ps[0].enunciado
    assert "Cauchy" in ps[0].prueba


def test_una_mencion_en_medio_de_la_frase_no_es_un_encabezado():
    from nucleo.revisor.pruebas_del_documento import de_texto
    assert not any(p.nombre == "5.2" for p in de_texto(OTRA_REVISTA))


def test_latex_lee_los_entornos_de_newtheorem():
    from nucleo.revisor.pruebas_del_documento import de_latex
    tex = (r"\newtheorem{thmmain}{Main Theorem}" "\n"
           r"\newtheorem{defn}{Definition}" "\n"
           r"\begin{thmmain}\label{main} Every X is Y. \end{thmmain}" "\n"
           r"\begin{proof} Trivial. \end{proof}" "\n"
           r"\begin{defn} A thing. \end{defn}")
    ps = de_latex(tex)
    assert [(p.tipo, p.enunciado, p.prueba) for p in ps] == [
        ("teorema", "Every X is Y.", "Trivial.")]


def test_las_cabeceras_de_caja_mixta_se_quitan_por_pagina():
    from nucleo.revisor.pruebas_del_documento import sin_cabeceras_de_paginas
    paginas = ["On finite groups\nTheorem 1. Every group is a group.\ntexto\n12",
               "On finite groups 13\nmás texto\nProof. Obvio.\n13",
               "On finite groups 14\nLemma 2. Algo.\nfin\n14"]
    out = sin_cabeceras_de_paginas(paginas)
    assert not any("On finite groups" in p for p in out)
    assert not any(re.search(r"(?m)^\s*1[234]\s*$", p) for p in out)
    assert "Theorem 1. Every group is a group." in out[0]


def test_una_frase_repetida_en_medio_de_la_pagina_no_se_toca():
    """Lo seguro: solo arriba y abajo de cada página. Una hipótesis que se repite en el
    texto nunca puede desaparecer de un enunciado."""
    from nucleo.revisor.pruebas_del_documento import sin_cabeceras_de_paginas
    frase = "Let G be a finite group of odd order."
    paginas = ["Cabecera A\n%s\nalgo\nmás\npie" % frase,
               "Cabecera B\nuno\n%s\ndos\npie 2" % frase,
               "Cabecera C\ntres\n%s\ncuatro\npie 3" % frase]
    out = sin_cabeceras_de_paginas(paginas)
    assert all(frase in p for p in out)


# ═══ las citas al propio documento ══════════════════════════════════════════════
DOCUMENTO_CON_CITAS = """Theorem A. Every tame group is finite.
Proof. Omitted. □
Lemma 3.3. If G is tame and abelian, then G is cyclic.
Proof. By Theorem A, G is finite. □
Corollary 6.5. Every tame group is cyclic.
Proof. By Lemma 3.3 and Thm. A, every tame group is cyclic. □
"""


def test_los_enunciados_que_una_prueba_cita_del_propio_documento():
    from nucleo.revisor.pruebas_del_documento import de_texto, enunciados_citados
    ps = [p.a_dict() for p in de_texto(DOCUMENTO_CON_CITAS)]
    por = {p["titulo"]: p for p in ps}
    assert enunciados_citados(por["Teorema A"]["prueba"], ps, por["Teorema A"]) == []
    cor = enunciados_citados(por["Corolario 6.5"]["prueba"], ps, por["Corolario 6.5"])
    # el lema con su hipótesis «abelian», tal como lo dice el documento; «Thm. A» abreviado
    assert [t for t, _e in cor] == ["Lema 3.3", "Teorema A"]
    assert "tame and abelian" in cor[0][1]


def test_la_formalizacion_recibe_las_citas_como_las_dice_el_documento():
    from nucleo.revisor.formal import prompt_de_formalizar
    from nucleo.revisor.lectura import Lectura, Paso
    lect = Lectura(conclusion="todo grupo dócil es cíclico",
                   pasos=[Paso("p1", "afirma", "es cíclico", porque="por el Lema 3.3")])
    sin = prompt_de_formalizar(lect)
    con = prompt_de_formalizar(lect, [("Lema 3.3", "If G is tame and abelian, then G is "
                                                   "cyclic.")])
    assert "PROPIO DOCUMENTO" not in sin
    assert "TAL COMO LOS ENUNCIA EL DOCUMENTO" in con
    assert "- Lema 3.3: If G is tame and abelian, then G is cyclic." in con


def test_con_supuestos_del_documento_el_enunciado_es_verdadero_con_ellos():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", "t", certificado=True)}
    cert = {"composicion_certificada": True, "auditoria_completa": True}
    prueba, enun, resumen = veredictos(dd, cert, False,
                                       del_documento=("todos los grupos son finitos",))
    assert (prueba, enun) == ("bien_hecha", "verdadero_relativo")
    assert "RELATIVA A LO QUE TOMA DE FUERA" in resumen
    assert "un supuesto general que toma del resto del documento" in resumen
    assert veredictos(dd, cert, False)[1] == "verdadero"


def test_una_mencion_partida_por_el_pdf_no_se_queda_con_la_prueba():
    """La revisión adversarial (29-11-2026): «…se prueba en\\nTheorem 5.2\\nque es…» casaba
    como encabezado y el enunciado de verdad se descartaba por repetido."""
    from nucleo.revisor.pruebas_del_documento import de_texto
    t = ("Introducción. El resultado principal se prueba en\nTheorem 5.2\nque es el corazón "
         "del artículo.\nTheorem 5.2. Every tame group is finite.\nProof. Omitted. □\n")
    [p] = de_texto(t)
    assert p.enunciado.startswith("Theorem 5.2. Every tame group is finite.")
    assert "Omitted" in p.prueba


def test_una_cita_externa_no_se_empareja_con_el_documento():
    """«[AB, Prop. 10.6]» o «Theorem 1.2 of [CD]» son de otro texto aunque el documento
    tenga una Proposición 10.6 propia."""
    from nucleo.revisor.pruebas_del_documento import enunciados_citados
    piezas = [{"tipo": "proposición", "nombre": "10.6", "enunciado": "Algo propio.",
               "titulo": "Proposición 10.6", "inicio": 0},
              {"tipo": "teorema", "nombre": "1.2", "enunciado": "Otra cosa propia.",
               "titulo": "Teorema 1.2", "inicio": 50}]
    prueba = "By [AB, Prop. 10.6] and Theorem 1.2 of [CD], we conclude. Proposition 10.6 too."
    assert enunciados_citados(prueba, piezas) == [("Proposición 10.6", "Algo propio.")]


def test_latex_cita_por_etiqueta():
    from nucleo.revisor.pruebas_del_documento import de_latex, enunciados_citados
    tex = (r"\begin{lemma}\label{lem:cota} Every X is Y. \end{lemma}" "\n"
           r"\begin{theorem} Every Z is Y. \end{theorem}" "\n"
           r"\begin{proof} By Lemma~\ref{lem:cota}, done. \end{proof}")
    ps = [p.a_dict() for p in de_latex(tex)]
    teo = [p for p in ps if p["tipo"] == "teorema"][0]
    assert enunciados_citados(teo["prueba"], ps, teo) == [("Lema lem:cota", "Every X is Y.")]


def test_la_cabecera_nunca_se_lleva_el_final_de_una_prueba():
    from nucleo.revisor.pruebas_del_documento import sin_cabeceras_de_paginas
    paginas = ["Lemma 1. A.\nProof. B.\n□", "Lemma 2. C.\nProof. D.\n□",
               "Lemma 3. E.\nProof. F.\n□"]
    assert all(p.rstrip().endswith("□") for p in sin_cabeceras_de_paginas(paginas))


def test_el_contexto_en_latex_empieza_en_el_documento():
    from nucleo.revisor.lectura import contexto_de
    tex = r"\usepackage{amsmath}\newcommand{\R}{\mathbb R}" "\n" r"\begin{document} Sea p primo. "
    assert contexto_de(tex + "PIEZA", len(tex)).startswith(r"\begin{document}")


def test_una_estructura_con_parametros_no_se_vuelve_tipo():
    from nucleo.revisor.formal import Formal, Variable, clase_como_tipo
    f = Formal(variables=[Variable("G", "SimpleGraph")], conclusion="True")
    assert not clase_como_tipo(f, "SimpleGraph") and f.variables[0].tipo == "SimpleGraph"


def test_el_titulo_ambar_tambien_dice_lo_que_cita():
    from nucleo.revisor.informe import titulo_de_la_prueba
    rev = {"veredicto_prueba": "bien_hecha",
           "formal": {"enlaces": [{"id": "enl_a", "paso": "p2", "fuente": "hecho del texto: x"}],
                      "citados": [["lema_1", "∀ X, P X", "Lema 1"]]}}
    assert titulo_de_la_prueba(rev) == (
        "La prueba se sigue, si vale el hecho que escribió el sistema (y es relativa a lo que "
        "cita)", "ambar")


def test_una_hipotesis_sobre_todos_los_tipos_se_queda_fuera():
    """La app con el documento de grupos (29-11-2026): «en todo el texto los grupos son
    finitos» salió `∀ (H : Type) [Group H], Finite H`, falso en Lean (ℤ)."""
    import json
    from nucleo.revisor.formal import leer_respuesta
    from nucleo.revisor.lectura import Lectura, Hipotesis, Paso
    lect = Lectura(hipotesis=[Hipotesis("h1", "G es dócil"),
                              Hipotesis("h2", "todos los grupos son finitos", True)],
                   conclusion="G tiene orden impar", pasos=[Paso("p1", "afirma", "x")])
    f = leer_respuesta(json.dumps({
        "variables": [{"nombre": "G", "tipo": "Type"}, {"nombre": "inst", "tipo": "Group G"}],
        "hipotesis": [{"id": "h1", "prop": "True"},
                      {"id": "h2", "prop": "∀ (H : Type) [Group H], Finite H"}],
        "conclusion": "True", "pasos": [{"id": "p1", "prop": "True"}]}), lect)
    assert [h for h, _p in f.hipotesis] == ["h1"] and "h2" in f.hipotesis_fuera
    assert any("TODOS los tipos" in a for a in f.avisos)


def test_el_titulo_de_bien_hecha_dice_de_que_es_relativa():
    from nucleo.revisor.documento import relativa_a
    from nucleo.revisor.informe import titulo_de_la_prueba
    rev = {"veredicto_prueba": "bien_hecha",
           "lectura": {"hipotesis": [{"id": "h2", "dice": "G finito", "del_contexto": True}]},
           "formal": {"citados": [["lema_2_2", "∀ G, P G", "Lema 2.2"]]}}
    assert titulo_de_la_prueba(rev) == (
        "La prueba está bien hecha, relativa a lo que cita y los supuestos del documento",
        "verde")
    assert titulo_de_la_prueba({"veredicto_prueba": "bien_hecha", "formal": {}})[0] == \
        "La prueba está bien hecha"
    assert relativa_a({"citas": ["Lema 2.2"], "del_documento": ["G finito"]}) == \
        "lo que cita y los supuestos del documento"


# ═══ el contexto del documento: el principio y lo de delante ═══════════════════
def test_el_contexto_trae_el_principio_del_documento_y_lo_de_delante():
    from nucleo.revisor.lectura import CONTEXTO_MAXIMO, contexto_de
    principio = "Throughout, all spaces are Hausdorff. " * 10
    medio = "x" * 20000
    cerca = " Lemma 9 uses compactness."
    texto = principio + medio + cerca + "PIEZA"
    ctx = contexto_de(texto, texto.index("PIEZA"))
    assert ctx.startswith("Throughout, all spaces are Hausdorff.")
    assert ctx.endswith("Lemma 9 uses compactness.")
    assert len(ctx) <= CONTEXTO_MAXIMO + 10
    corto = "Notación. Sea p un primo impar. PIEZA"
    assert contexto_de(corto, corto.index("PIEZA")) == "Notación. Sea p un primo impar. "


# ═══ la rejilla de contraejemplos: fracciones y varias variables ════════════════
def _decl(binders, prop="True"):
    from nucleo.revisor.formal import Binder, Declaracion
    return Declaracion(id="p", nombre="p",
                       binders=[Binder(n, t, "var") for n, t in binders], prop=prop)


def test_la_rejilla_llega_a_tres_medios():
    """El documento ajeno del 28-11: «x > 1 ⇒ x² > x + 1» es falso en x = 3/2."""
    from nucleo.revisor.decidir import candidatos
    vals = [c[0] for c in candidatos(_decl([("x", "ℝ")]), ["x"])]
    assert "3/2" in vals and "1/3" in vals


def test_con_dos_variables_cada_una_prueba_sus_valores_sencillos():
    from nucleo.revisor.decidir import MAX_CANDIDATOS, candidatos
    combos = list(candidatos(_decl([("x", "ℝ"), ("y", "ℝ")]), ["x", "y"]))
    assert len(combos) == MAX_CANDIDATOS
    assert combos[0] == ["0", "0"]
    # la segunda variable no se queda en su primer valor
    assert len({c[1] for c in combos}) >= 8 and len({c[0] for c in combos}) >= 8


def test_un_tipo_sin_rejilla_no_se_rellena_con_numeros():
    from nucleo.revisor.decidir import candidatos
    assert list(candidatos(_decl([("G", "Type"), ("g", "G")]), ["g"])) == []


@pytest.mark.parametrize("constante", ["Set.ncard", "Nat.card", "padicValNat",
                                       "Matrix.inv", "Ring.inverse", "List.head!"])
def test_los_convenios_de_otras_areas_impiden_buscar(constante):
    from nucleo.revisor.decidir import riesgos_de_convenio
    assert "valores por convenio" in riesgos_de_convenio([constante])


def test_finset_card_no_es_un_convenio():
    from nucleo.revisor.decidir import riesgos_de_convenio
    assert riesgos_de_convenio(["Finset.card", "Nat.choose"]) == []


# ═══ una suposición que introduce objetos (Rudin 1.2) ═══════════════════════════
def _absurdo_con_objeto():
    from nucleo.revisor.formal import Formal, PasoFormal, Variable
    from nucleo.revisor.lectura import Lectura, Paso
    lect = Lectura(conclusion="no hay n con 2n = 1", pasos=[
        Paso("p1", "supone", "hay un entero n con 2n = 1", subclase="absurdo"),
        Paso("p2", "obtiene", "sea r con n = 2r", dentro_de="p1", usa=["p1"]),
        Paso("p3", "afirma", "1 es par", dentro_de="p1", usa=["p1"]),
        Paso("p4", "afirma", "contradicción", dentro_de="p1", usa=["p3"]),
        Paso("p5", "afirma", "no hay tal n", usa=["p1"])])
    f = Formal(conclusion="¬ ∃ n : ℤ, 2 * n = 1", pasos={
        "p1": PasoFormal("p1", "2 * n = 1", [Variable("n", "ℤ")]),
        "p2": PasoFormal("p2", "n = 2 * r", [Variable("r", "ℤ")]),
        "p3": PasoFormal("p3", "Even (1 : ℤ)"),
        "p4": PasoFormal("p4", "False"),
        "p5": PasoFormal("p5", "¬ ∃ n : ℤ, 2 * n = 1")})
    return lect, f


def test_los_objetos_de_una_suposicion_llegan_a_su_bloque_y_en_orden():
    from nucleo.revisor.formal import contexto
    lect, f = _absurdo_con_objeto()
    nombres = [b.nombre for b in contexto(lect, f, "p3", "maximo")]
    # n (de la suposición) antes que su supuesto, y los dos antes que r, que habla de n
    assert nombres.index("n") < nombres.index("a_p1") < nombres.index("r")


def test_fuera_del_bloque_la_suposicion_da_que_no_hay_tales_objetos():
    from nucleo.revisor.formal import contexto, lo_que_da_el_absurdo, pegamento
    lect, f = _absurdo_con_objeto()
    assert lo_que_da_el_absurdo(f.pasos["p1"]) == "¬ (∃ (n : ℤ), 2 * n = 1)"
    de_p5 = {b.nombre: b.tipo for b in contexto(lect, f, "p5", "maximo")}
    assert de_p5.get("c_p1") == "¬ (∃ (n : ℤ), 2 * n = 1)"
    assert "n" not in de_p5                      # fuera del bloque no hay n suelta
    pg = {b.nombre: b.tipo for b in pegamento(lect, f).binders}
    assert pg.get("c_p1") == "¬ (∃ (n : ℤ), 2 * n = 1)"


def test_la_composicion_saca_los_objetos_de_la_suposicion_con_su_nombre():
    from nucleo.revisor.decidir import Decision, composicion
    from nucleo.revisor.formal import declaracion, pegamento
    from dataclasses import asdict
    lect, f = _absurdo_con_objeto()
    dd = {}
    for pid in ("p2", "p3", "p4", "p5"):
        dd[pid] = Decision(pid, "se_sigue",
                           declaracion=asdict(declaracion(lect, f, pid, "maximo")))
    dd["pegamento"] = Decision("pegamento", "se_sigue", declaracion=asdict(pegamento(lect, f)))
    texto, motivo = composicion(lect, f, dd)
    assert not motivo, motivo
    assert "have s_p1 : ¬ (∃ (n : ℤ), 2 * n = 1) := fun ⟨n, a_p1⟩ => by" in texto


# ═══ la pasada de enlace: lo que no era aritmética y lo circular ════════════════
def _formal_numerico():
    from nucleo.revisor.formal import Formal, PasoFormal, Variable
    return Formal(
        variables=[Variable("ν", "Medida"), Variable("M", "ℝ")],
        abstractos=[Variable("Medida", "Type"), Variable("Punto", "Type"),
                    Variable("E", "Medida → ℝ"), Variable("u", "Medida → Punto → ℝ"),
                    Variable("m", "Medida → ℝ")],
        hipotesis=[("h1", "E ν ≤ M")], conclusion="∀ x : Punto, u ν x ≥ -M",
        pasos={"p1": PasoFormal("p1", "∀ x : Punto, u ν x ≥ -M"),
               "p2": PasoFormal("p2", "∀ l : Punto, u ν l ≤ H0",
                                [Variable("H0", "ℝ")])})


def _respuesta(prop, paso="p1", fuente="hecho del texto: la energía acota a u"):
    import json
    return json.dumps({"enlaces": [{"paso": paso, "id": "h", "fuente": fuente, "cita": "",
                                    "prop": prop}]}, ensure_ascii=False)


@pytest.mark.parametrize("prop", [
    "∀ μ : Medida, m μ ≥ 0 → m μ ^ 2 ≥ m μ",
    # la revisión adversarial del 29-11: con una premisa DECORATIVA sobre otra noción, la
    # misma aritmética falsa (m μ = 1/2) pasaba por «relación entre dos nociones»
    "∀ μ : Medida, E μ ≤ 1 → 0 ≤ m μ → m μ ^ 2 ≥ m μ",
    "∀ μ : Medida, E μ ≤ 1 → m μ ^ 2 ≥ m μ",
    # y la relación legítima también se queda fuera: la da el documento, y entra como su
    # supuesto (regla 9 de la lectura), no como un hecho que escribe el sistema
    "∀ (μ : Medida) (K : ℝ), E μ ≤ K → ∀ x : Punto, u μ x ≥ -K"])
def test_un_hecho_numerico_sin_predicado_no_entra(prop):
    from nucleo.revisor.enlace import leer_respuesta
    f = _formal_numerico()
    r = leer_respuesta(_respuesta(prop), f, ["p1"], "")
    assert not r.enlaces and "numérica" in r.rechazados[0][1]


def test_un_hecho_con_los_objetos_del_propio_paso_vuelve_a_la_segunda_vuelta():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.enlace import fallos, leer_respuesta
    f = _formal_numerico()
    r = leer_respuesta(_respuesta("E ν ≤ M → ∀ l : Punto, u ν l ≤ H0", paso="p2"),
                       f, ["p2"], "")
    assert not r.enlaces and "H0" in r.rechazados[0][1]
    otra = fallos(r, {"p2": Decision("p2", "no_decidido")})
    assert otra and otra[0][0] == "p2" and "∃" in otra[0][2]


# ═══ la base: clases como tipos, nombres propios, módulos de los pasos ══════════
def test_una_clase_como_tipo_pasa_a_ser_un_tipo_con_su_estructura():
    """Artin 2.2.9 con Haiku: `G : Group`."""
    from nucleo.revisor.formal import Formal, Variable, base, clase_como_tipo
    f = Formal(variables=[Variable("G", "Group"), Variable("a", "G")], conclusion="a = a")
    assert clase_como_tipo(f, "Group")
    assert [(b.nombre, b.tipo) for b in base(f)] == [
        ("G", "Type*"), ("inst_G", "Group G"), ("a", "G")]
    assert "estructura Group" in f.avisos[-1]
    assert not clase_como_tipo(f, "Ring")          # nada que cambiar


def test_un_nombre_de_la_prueba_nunca_se_cualifica_como_de_mathlib():
    """Artin 2.2.9: «Unknown identifier `a`» se había escrito `PNat.XgcdType.a`."""
    from nucleo.revisor.decidir import _cualificar
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("a", "G")], conclusion="a = a")
    assert _cualificar(f, ["a"]) == []
    assert f.conclusion == "a = a" and not f.avisos


def test_univ_y_atTop_sin_espacio_de_nombres_se_cualifican():
    """Munkres 13.1 con Haiku: `(univ : Set X)`; Pugh 2.12: `atTop`."""
    from nucleo.revisor.decidir import _cualificar
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("X", "Type*"), Variable("A", "Set X")],
               hipotesis=[("h2", "A ⊆ (univ : Set X)")], conclusion="True")
    assert _cualificar(f, ["univ"]) == ["Set.univ"]
    assert f.hipotesis == [("h2", "A ⊆ (Set.univ : Set X)")]


def test_las_tacticas_de_algebra_estan_en_las_locales_con_su_modulo():
    from nucleo.revisor.decidir import ALGEBRA, LOCALES, MODULOS_BASE, modulos_que_existen
    assert set(ALGEBRA) <= set(LOCALES)
    assert {"Mathlib.Tactic.Group", "Mathlib.Tactic.Abel"} <= set(
        modulos_que_existen(MODULOS_BASE))
    assert not any(t.startswith("try") for t in ALGEBRA)   # `try a; b` es `try (a; b)`


def test_el_modulo_de_un_paso_solo_si_el_nombre_es_exacto():
    from nucleo.revisor.decidir import modulo_exacto
    assert modulo_exacto("ZMod") and modulo_exacto("Filter.atTop")
    assert modulo_exacto("dist") == "Mathlib.Topology.MetricSpace.Pseudo.Defs"
    assert modulo_exacto("univ") is None           # el índice daba Mathlib.Algebra.Quandle


def test_los_nombres_que_faltan_en_los_pasos_sin_los_de_la_prueba():
    from types import SimpleNamespace
    from nucleo.revisor.decidir import _nombres_que_faltan_en_los_pasos
    from nucleo.revisor.formal import Formal, PasoFormal, Variable
    f = Formal(variables=[Variable("n", "ℕ")], conclusion="(1 : ZMod n) = 1",
               pasos={"p1": PasoFormal("p1", "k = k", [Variable("k", "ℕ")])})
    vistos = []

    class Sesion:
        def comando(self, texto, env=None):
            vistos.append(texto)
            return SimpleNamespace(env=1, clase="error", sorries=[], crudo={}, mensajes=[
                {"severity": "error", "data": "Unknown identifier `ZMod`"},
                {"severity": "error", "data": "Unknown identifier `k`"}],
                error="Unknown identifier `ZMod`\nUnknown identifier `k`")
    faltan = _nombres_que_faltan_en_los_pasos(Sesion(), 1, f)
    assert "ZMod" in faltan and "k" not in faltan
    assert "(k : ℕ)" in vistos[0] and "(1 : ZMod n) = 1" in vistos[0]


# ═══ los prompts: ejemplos de varias áreas, ninguno atado al paper modelo ═══════
#: el vocabulario del paper modelo, que es privado: vive fuera del repositorio, una
#: palabra o expresión regular por línea (sin el fichero, el test se salta)
_VOCABULARIO = Path(__file__).resolve().parent.parent / "tmp" / "paper_modelo" / "vocabulario.txt"


def _del_paper():
    if not _VOCABULARIO.exists():
        pytest.skip("el vocabulario del paper modelo no está en este equipo")
    palabras = [l.strip() for l in _VOCABULARIO.read_text(encoding="utf-8").splitlines()
                if l.strip() and not l.startswith("#")]
    return re.compile("|".join(palabras), re.I)


@pytest.mark.parametrize("modulo, nombre", [("nucleo.revisor.lectura", "PROMPT_LEER"),
                                            ("nucleo.revisor.formal", "PROMPT_FORMALIZAR"),
                                            ("nucleo.revisor.enlace", "PROMPT_ENLAZAR")])
def test_los_prompts_no_se_atan_al_paper_modelo(modulo, nombre):
    import importlib
    texto = getattr(importlib.import_module(modulo), nombre)
    del_paper = _del_paper()
    assert not del_paper.findall(texto), del_paper.findall(texto)


def test_los_ejemplos_de_formalizar_cubren_varias_areas():
    from nucleo.revisor.formal import PROMPT_FORMALIZAR as P
    areas = {"grupos": r"Grupo|grupo", "análisis": r"Banach|límite|continuidad",
             "topología": r"topológic|compact", "números": r"entero|primo",
             "geometría": r"variedad|métrica"}
    assert sum(bool(re.search(v, P)) for v in areas.values()) >= 4
