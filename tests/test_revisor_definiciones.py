# -*- coding: utf-8 -*-
"""Las definiciones que además afirman algo, y dónde está el fallo de una prueba (19-12-2026).

«Sea k con n = 2k» dice que n es par; «sea n₀ el máximo de S», que lo hay. Se leían como
definiciones, salían «◇ Introduce un objeto», y los pasos de detrás usaban lo que afirman como
dado sin que nadie lo dijera. Ahora Lean mira si basta con dar nombre; si no, se juzgan.

Aquí no corre Lean: lo que contestaría se pone a mano. Que sus tácticas distinguen una cosa de
la otra lo comprueba `tests/test_hipotesis_usadas.py`, con Lean de verdad.
"""
import json
from dataclasses import asdict

import pytest

from nucleo.revisor import decidir as D
from nucleo.revisor import dependencias as dep
from nucleo.revisor import documento as doc
from nucleo.revisor import presentar as pre
from nucleo.revisor.decidir import Decision
from tests.test_revisor_dependencias import CASOS, _decididas, _leido, _resultado
from tests.test_revisor_texto import SesionFingida


def _una(prop, nuevas, clase="define", hips=(), variables=(("n", "ℤ"),), afirma="sea así",
         pasos=(), conclusion="Even (n ^ 2)"):
    """(lectura, formalización) con un paso p1 que introduce `nuevas`, y los `pasos` de detrás:
    [(id, prop, usa)]."""
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    lect = ll(json.dumps({
        "enunciado": {"hipotesis": [{"id": i, "dice": p} for i, p in hips], "conclusion": "fin"},
        "pasos": [{"id": "p1", "clase": clase, "afirma": afirma, "usa": [i for i, _p in hips]}]
        + [{"id": i, "clase": "afirma", "afirma": p, "usa": u} for i, p, u in pasos]}))
    f = lf(json.dumps({
        "variables": [{"nombre": n, "tipo": t} for n, t in variables],
        "hipotesis": [{"id": i, "prop": p} for i, p in hips], "conclusion": conclusion,
        "pasos": [{"id": "p1", "prop": prop, "nuevas": [
            {"nombre": n, "tipo": t} for n, t in nuevas]}]
        + [{"id": i, "prop": p} for i, p, _u in pasos]}), lect)
    return lect, f


class TestLoDecideLean:

    def test_si_basta_con_dar_nombre_es_un_objeto(self):
        lect, f = _una("u = n ∧ v = n + 1", [("u", "ℤ"), ("v", "ℤ")])
        s = SesionFingida(cierra={("paso_p1", D.dar_nombre(2))})
        d = D._decidir_define(s, 1, lect, f, "p1")
        assert (d.estado, d.tactica) == ("objeto", D.dar_nombre(2))
        assert d.declaracion["prop"] == "∃ (u : ℤ) (v : ℤ), u = n ∧ v = n + 1"
        assert not d.nota

    def test_si_afirma_algo_se_juzga(self):
        lect, f = _una("m = n ^ 2 + 1 ∧ 0 < m", [("m", "ℤ")])
        t = D.con_su_definicion(1)
        d = D._decidir_define(SesionFingida(cierra={("paso_p1", t)}), 1, lect, f, "p1")
        assert (d.estado, d.tactica) == ("se_sigue", t)
        assert d.nota == "Este paso no solo da nombre a m: también afirma algo de ello."

    def test_si_no_lo_deduce_queda_sin_decidir_y_no_se_refuta(self):
        """La condición de más suele ponerla la traducción: un «no se sigue» culparía a la
        persona. Y la nota es la suya, no la del cierre de un caso."""
        lect, f = _una("n = 2 * k", [("k", "ℤ")])
        s = SesionFingida()
        d = D._decidir_define(s, 1, lect, f, "p1")
        assert d.estado == "no_decidido" and not d.testigo
        assert not [x for x in s.pedidos if "push_neg" in x or "plausible" in x]
        assert "también afirma que existe algo así, y Lean no lo dedujo" in d.nota
        assert "casos" not in d.nota

    def test_sin_objetos_o_sin_condicion_no_hay_nada_que_juzgar(self):
        for prop, nuevas in (("", [("m", "ℤ")]), ("n = 3", [])):
            lect, f = _una(prop, nuevas)
            s = SesionFingida()
            assert D._decidir_define(s, 1, lect, f, "p1").estado == "objeto" and not s.pedidos

    def test_en_la_revision_entera_y_en_la_composicion(self):
        lect, f = _una("m = n ^ 2 + 1 ∧ 0 < m", [("m", "ℤ")], pasos=[("p2", "m ≠ 0", ["p1"])],
                       conclusion="n ^ 2 + 1 ≠ 0")
        dd = D.decidir(SesionFingida(cierra={
            ("paso_p1", D.con_su_definicion(1)), ("paso_p2", "linarith"),
            ("pegamento", "simp_all")}), 1, lect, f)
        assert {k: d.estado for k, d in dd.items()} == {
            "p1": "se_sigue", "p2": "se_sigue", "pegamento": "se_sigue"}
        texto, motivo = D.composicion(lect, f, dd)
        assert not motivo
        assert "  obtain ⟨m, o_p1⟩ := id (paso_p1 n)" in texto, (
            "la composición usa lo que se demostró, no `rfl`")

    def test_lo_no_decidido_entra_en_la_pasada_de_enlace(self):
        from nucleo.revisor.enlace import huecos
        from nucleo.revisor.formal import Variable
        lect, f = _una("Frondoso m", [("m", "ℤ")])
        f.abstractos.append(Variable("Frondoso", "ℤ → Prop"))
        assert huecos(lect, f, {"p1": Decision("p1", "no_decidido")}) == ["p1"]
        assert huecos(lect, f, {"p1": Decision("p1", "objeto")}) == []


class TestLaDefinicionDeTestigo:

    @pytest.mark.parametrize("prop,n", [
        ("∃ (m : ℤ), m = n ^ 2 + 1 ∧ 0 < m", 1), ("∃ a, ∃ b, a = b", 2),
        ("∃ (g : ℝ → ℝ) (c : ℝ), (∀ x, g x = f x ^ 2) ∧ c = 1", 2), ("∃ δ > 0, δ = e / 2", 1),
        ("∃ (S : Set ℝ), ∀ y, y ∈ S ↔ y ≤ x", 1),
        ("∃ C : ℝ, |x| ≤ C", 0), ("∃! x, x = 2", 0), ("x = 2", 0), ("", 0), (None, 0)])
    def test_cuantos_objetos(self, prop, n):
        from nucleo.revisor.formal import cuantos_existen
        assert cuantos_existen(prop) == n

    def test_solo_se_intenta_si_hay_ecuacion_y_va_aparte(self):
        """Dentro del `first` de las seguras, si agotara los latidos tumbaría a todas."""
        lect, f = _una("m = n + 1 ∧ n < m", [("m", "ℤ")])
        s = SesionFingida()
        D._decidir_define(s, 1, lect, f, "p1")
        suyas = [x for x in s.pedidos if "apply Exists.intro" in x]
        assert suyas and not [x for x in suyas if "first\n" in x]
        lect, f = _una("n ≤ m", [("m", "ℤ")])
        s = SesionFingida()
        D._decidir_define(s, 1, lect, f, "p1")
        assert not [x for x in s.pedidos if "apply Exists.intro" in x]

    def test_cada_pieza_entre_parentesis(self):
        """En una línea, `repeat' a; b` es `repeat' (a; b)`: la táctica dejaba de cerrar."""
        assert all(x.startswith(("(", "apply ")) for x in D.con_su_definicion(2).split("\n"))


class TestLasQueSeTomanComoDadas:
    """Las de antes del 19-12-2026 (nadie las juzgó) y las que hablan de lo ya declarado."""

    def _rev(self, prop, nuevas):
        from nucleo.revisor.texto import dictaminar
        lect, f = _una(prop, nuevas, pasos=[("p2", "Even (n ^ 2)", ["p1"])])
        dd = _decididas(lect, f)
        dd["p1"] = Decision("p1", "objeto")                     # como se grababa
        r = dictaminar(_resultado(dd, {"p2": ["o_p1"], "pegamento": ["c_p2"]}, calcula=("p2",)),
                       lect, f, dd)
        return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
                "decisiones": {k: asdict(d) for k, d in dd.items()}}

    def test_el_paso_que_sale_de_una_lo_dice(self):
        r = self._rev("n = 2 * k", [("k", "ℤ")])
        assert r["decisiones"]["p2"]["sin_confirmar"] == ["p1"]
        assert "Lean no confirmó p1" in next(
            x for x in pre.pasos(r) if x["id"] == "p2")["sale_de"]
        fila = next(x for x in pre.pasos(r) if x["id"] == "p1")
        assert fila["rotulo"] == "Se toma como dado: Lean no lo comprobó"
        assert "dice algo más que dar nombre" in fila["por_que"]

    def test_una_que_solo_nombra_no(self):
        r = self._rev("k = n ^ 2", [("k", "ℤ")])
        assert r["decisiones"]["p2"]["sin_confirmar"] == []
        assert next(x for x in pre.pasos(r) if x["id"] == "p1")["rotulo"] == "Introduce un objeto"

    def test_que_se_toma_por_dado(self):
        from nucleo.revisor.formal import toma_por_dado
        # sin objetos nuevos: da nombre si define algo declarado que nada de antes nombraba
        for prop, variables, si in (("M = n ^ 2", (("n", "ℤ"), ("M", "ℤ")), False),
                                    ("∀ x : ℤ, 0 ≤ x → x = n", (("n", "ℤ"),), True)):
            lect, f = _una(prop, [], variables=variables)
            assert toma_por_dado(lect, f, "p1") is si, prop
        lect, f = _una("M = n ^ 2", [], variables=(("n", "ℤ"), ("M", "ℤ")), hips=[("h1", "0 < M")])
        assert toma_por_dado(lect, f, "p1"), "de M ya se suponía algo: la ecuación lo afirma"
        # y lo que no es una definición no se mira
        lect, f = _una("n = 2 * k", [("k", "ℤ")], clase="obtiene")
        assert not toma_por_dado(lect, f, "p1")

    def test_un_objeto_que_lean_miro_dice_que_lo_miro(self):
        paso = {"id": "p1", "clase": "define"}
        d = {"estado": "objeto", "declaracion": {"prop": "∃ m, m = 2"}, "tactica": D.dar_nombre(1)}
        assert pre._introduce(paso, "m = 2", d, False)[1:] == (
            "Introduce un objeto", "Lean comprobó que solo da nombre a algo")

    def test_un_sea_con_condicion_dice_que_se_toma_como_dada(self):
        """«Sea x con x > 1» en un «para todo» es uno cualquiera; si la prueba necesita que lo
        haya, nadie lo comprobó."""
        nota = pre._introduce({"id": "p1", "clase": "sea"}, "1 < x", {"estado": "objeto"}, False)[2]
        assert "toma su condición como dada" in nota and "necesita que exista" in nota
        assert not pre._introduce({"id": "p1", "clase": "sea"}, "", {"estado": "objeto"}, False)[2]


class TestDondeEstaElFallo:
    """Lean refuta el enunciado y certifica todo menos p1: el fallo está en p1. Salía «Lean no
    decidió p1; esto no dice que tu prueba esté incompleta» y, aparte, «el enunciado es falso»."""

    def _rev(self, falla=True, refutado=True, usa=None):
        from nucleo.revisor.texto import dictaminar
        lect, f = _leido("definicion_que_pide_que_exista")
        dd = _decididas(lect, f)
        dd["p1"] = Decision("p1", "no_decidido", declaracion=dd["p1"].declaracion if
                            dd["p1"].declaracion else {"binders": [], "nombre": "paso_p1"})
        res = _resultado(dd, usa or {"p2": ["o_p1"], "p3": ["c_p2"], "pegamento": ["c_p3"]},
                         calcula=("p2", "p3"))
        if refutado:
            res.axiomas["enunciado_falla"] = ["propext"]
        r = dictaminar(res, lect, f, dd)
        return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
                "decisiones": {k: asdict(d) for k, d in dd.items()}}

    def test_se_dice_donde(self):
        r = self._rev()
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "falso")
        assert pre.frases_del_resumen(r)[-1] == (
            "Si ese es tu enunciado, tu prueba tiene un fallo; y como lo demás se sigue, está en "
            "p1.")
        assert "no dice que tu prueba esté incompleta" not in r["resumen"]
        filas = {x["id"]: x["por_que"] for x in pre.pasos(r)}
        assert "el fallo de la prueba está aquí" in filas["p1"]
        assert not [k for k, x in filas.items() if k != "p1" and "el fallo" in x]

    def test_si_el_enunciado_no_esta_refutado_no_se_dice(self):
        r = self._rev(refutado=False)
        assert r["veredicto_enunciado"] == "no_decidido"
        assert "tiene un fallo" not in r["resumen"]
        assert "no dice que tu prueba esté incompleta" in r["resumen"]

    def test_si_no_se_decidio_ningun_paso_no_hay_nada_mas_que_se_siga(self):
        """Con los tres pasos sin decidir, lo que se sigue es la pieza del sistema que junta los
        pasos: «lo demás se sigue» no hablaba de nada de la persona."""
        from nucleo.revisor.texto import veredictos
        dd = {k: Decision(k, "no_decidido") for k in ("p1", "p2", "p3")}
        dd["pegamento"] = Decision("pegamento", "se_sigue", certificado=True)
        resumen = veredictos(dd, {"auditoria_completa": True}, False)[2]
        assert "Lean no decidió 3 de tus 3 pasos (p1, p2, p3)." in resumen
        assert "lo demás se sigue" not in resumen

    def test_los_candidatos(self):
        vale = {"estado": "se_sigue", "certificado": True, "usa": []}
        no = {"estado": "no_decidido", "certificado": False, "usa": None}
        final = {**vale, "sin_confirmar": ["p4"]}
        # la conclusión solo sale de p4: p2 tampoco se decidió, pero no hace falta
        ds = {"p2": no, "p4": no, "p3": vale, "pegamento": final}
        assert dep.donde_falla(ds, "falso") == ["p4"]
        # la conclusión misma no se certificó: cualquiera de los que no
        assert dep.donde_falla({**ds, "pegamento": no}, "falso", {"p1"}) == [
            "p1", "p2", "p4", "pegamento"]
        # sin leer la prueba no se sabe de cuáles sale: todos
        assert dep.donde_falla({**ds, "p3": {**vale, "usa": None}}, "falso") == ["p2", "p4"]
        assert dep.donde_falla(ds, "no_decidido") == []
        # con un contraejemplo de un paso, ya está señalado
        assert dep.donde_falla({**ds, "p3": {"estado": "no_se_sigue", "certificado": True}},
                               "falso") == []


class TestLoQueDiceMenos:
    """El texto dice «C no depende de n» y en Lean C se elige después de n: lo escrito es cierto
    y dice menos. Salía «✅ Se sigue», y el enunciado, «verdadero»."""

    def _rev(self):
        from nucleo.revisor.texto import dictaminar
        lect, f = _leido("constante_que_cambia_con_n")
        dd = _decididas(lect, f)
        r = dictaminar(_resultado(dd, {"p1": ["h1"], "p2": ["c_p1"], "pegamento": ["c_p2"]},
                                  calcula=("p1", "p2")), lect, f, dd)
        return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
                "decisiones": {k: asdict(d) for k, d in dd.items()}, "fichero": "-- x"}

    def test_el_paso_la_prueba_y_el_enunciado(self):
        r = self._rev()
        assert {k: d["depende"] for k, d in r["decisiones"].items()} == {
            "p1": dep.LIMPIO, "p2": dep.MAS_DEBIL, "pegamento": dep.MAS_DEBIL}
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "no_decidido")
        fila = next(x for x in pre.pasos(r) if x["id"] == "p2")
        assert fila["dicho"] == "No comprobado: lo escrito en Lean dice menos que tu texto"
        assert "puede depender" in fila["por_que"]
        assert "dice menos que el tuyo" in r["resumen"]

    def test_los_recuentos_y_el_documento(self):
        r = self._rev()
        assert dep.recuento(r["decisiones"])[dep.MAS_DEBIL] == ["p2"]
        f = doc.fila({"titulo": "Lema"}, r)
        assert f["se_siguen"] == 1 and doc.en_palabras(f) == "1 de 2; 1, sin comprobar"
        res = doc.resumen([({"titulo": "Lema"}, r)])
        assert any("dice menos que el texto" in x for x in doc.frases(res))


class TestConQueCerro:

    def test_toda_tactica_del_revisor_tiene_sus_palabras(self):
        from nucleo.revisor.formal import Binder, Declaracion
        d = Declaracion(id="p", nombre="p", prop="∃ a, a = b", binders=[
            Binder("P", "Prop", "abstracto"), Binder("h1", "a = b", "hip"),
            Binder("h2", "P → P ∨ P", "externo"), Binder("h3", "P", "hip")])
        todas = D.REPETICION + D.LOCALES + D.LOGICA + D.VACUIDAD + D.locales_para(d) + (
            "aesop", D.PARTIR, "have inst_0 := h2\ntauto", "exact foo h1")
        sin = [t for t in todas if D.en_palabras(t).startswith("con (")]
        assert not sin, "una táctica nueva necesita su línea en TACTICAS_EN_PALABRAS"
        assert D.en_palabras("") == "" == D.en_palabras(None)

    def test_se_lee(self):
        assert D.en_palabras("tauto") == (
            "por pura lógica, encadenando lo que tiene delante (tauto)")
        # lo que tiró antes de empezar no es con lo que cerró
        assert D.en_palabras("clear F1\nlinarith").endswith("(linarith)")
        assert D.en_palabras(D.LOGICA[1]).endswith("(casesm* _ ∧ _ …)")
        assert D.en_palabras(D.PARTIR).endswith("(aesop)")

    def test_lo_dice_la_fila(self):
        r = TestLoQueDiceMenos()._rev()
        assert next(x for x in pre.pasos(r) if x["id"] == "p1")["por_que"].startswith(
            "Lean lo cerró por pura lógica, encadenando lo que tiene delante (tauto)")


def test_una_cita_no_se_esconde_detras_de_un_para_todo_entre_parentesis():
    """`(∀ g, …) ∧ Completo Ω`: la segunda pieza ya era el paso, y salía como una sola."""
    from nucleo.revisor.formal import Formal, Variable, _piezas, citas_que_no_valen
    assert _piezas("(∀ x, A x) ∧ B") == ["∀ x, A x", "B"]
    assert _piezas("A ∧ ∀ x, B ∧ C") == ["A", "∀ x, B ∧ C"]
    f = Formal(variables=[Variable("Ω", "T")],
               citados=[("lema_1", "(∀ g : G, Bueno g) ∧ Completo Ω", "Lema 1")])
    assert [c[0] for c in citas_que_no_valen(f)] == ["lema_1"]


@pytest.mark.parametrize("cid,usa,calcula", [
    ("constante_que_cambia_con_n", {"p1": ["h1"], "p2": ["c_p1"], "pegamento": ["c_p2"]}, ()),
    ("definicion_que_afirma_algo_falso", {"p2": ["o_p1"], "pegamento": ["c_p2"]}, ("p2",)),
    ("control_definicion_que_solo_nombra", {"p2": ["o_p1"], "pegamento": []}, ("p2", "pegamento"))])
def test_los_casos_plantados_pasan_y_el_banco_los_mira(cid, usa, calcula):
    """El banco (`scripts/banco_revisor_texto.py`) sobre lo que diría Lean; y si el sistema
    callara lo que tiene que decir, es una violación."""
    from types import SimpleNamespace
    from nucleo.revisor.texto import dictaminar
    from scripts.banco_revisor_texto import violaciones
    lect, f = _leido(cid)
    dd = _decididas(lect, f)
    if "p1" in (CASOS[cid]["verdad"].get("pasos_falsos") or []):
        dd["p1"] = Decision("p1", "no_decidido", declaracion={"binders": [], "nombre": "paso_p1"})
    elif cid.startswith("control"):
        dd["p1"] = Decision("p1", "objeto")
    r = dictaminar(_resultado(dd, usa, calcula), lect, f, dd)
    rev = {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
           "decisiones": {k: asdict(d) for k, d in dd.items()}}

    def mira(x):
        return violaciones(CASOS[cid], SimpleNamespace(a_dict=lambda: x, **x))
    assert mira(rev) == []
    callado = {k: {**d, "sin_confirmar": [], "depende": dep.LIMPIO if d["depende"] else ""}
               for k, d in rev["decisiones"].items()}
    assert bool(mira({**rev, "decisiones": callado})) is not cid.startswith("control")
