# -*- coding: utf-8 -*-
"""Revisar una prueba escrita en texto (20-11-2026): lectura, montaje, decisión y veredicto.

Lo que se fija aquí, sin modelo y sin Lean (una sesión fingida que contesta por
reglas; lo de Lean de verdad está en tmp/probar_revisor_texto.py):

  · la lectura no esconde nada: marca lo que no cuadra, no deduplica;
  · los pasos tienen ámbito: un caso hermano no está al alcance;
  · Python monta las declaraciones: mismos binders, objetos con su propiedad,
    citar un paso no trae los hechos de su razón, `autoImplicit false`;
  · «no se sigue» exige un contraejemplo del contexto MÁXIMO, y dentro de un
    absurdo no se busca;
  · un cierre con aviso de `sorry` (con comillas o con acentos graves) no vale;
  · lo que el fichero final no confirma baja a «Lean no lo decidió»;
  · el veredicto global nunca dice «incompleta» en el camino de texto.
"""
import asyncio
import json
import re
from types import SimpleNamespace

import pytest

from nucleo.lean.sesion import Respuesta

TEXTO_B = "n^2+n = n(n+1). Como n es par, n(n+1) es par. Luego n^2+n es par."
LECTURA_B = {
    "enunciado": {"hipotesis": [], "conclusion": "para todo entero n, n^2+n es par"},
    "pasos": [
        {"id": "p1", "clase": "afirma", "afirma": "n^2+n = n(n+1)", "usa": [],
         "cita": "n^2+n = n(n+1)"},
        {"id": "p2", "clase": "afirma", "afirma": "n(n+1) es par", "porque": "como n es par",
         "hechos": ["n es par"], "usa": ["p1"], "cita": "Como n es par, n(n+1) es par"},
        {"id": "p3", "clase": "afirma", "afirma": "n^2+n es par", "usa": ["p1", "p2"],
         "cita": "Luego n^2+n es par"}]}
FORMAL_B = {"variables": [{"nombre": "n", "tipo": "ℤ"}], "hipotesis": [],
            "conclusion": "Even (n ^ 2 + n)",
            "pasos": [{"id": "p1", "prop": "n ^ 2 + n = n * (n + 1)"},
                      {"id": "p2", "prop": "Even (n * (n + 1))"},
                      {"id": "p2.r1", "prop": "Even n"},
                      {"id": "p3", "prop": "Even (n ^ 2 + n)"}]}


def _b():
    from nucleo.revisor import formal as F, lectura as L
    lect = L.leer_respuesta(json.dumps(LECTURA_B), TEXTO_B)
    return lect, F.leer_respuesta(json.dumps(FORMAL_B), lect)


class SesionFingida:
    """Contesta por reglas. `cierra` = {(nombre, táctica)}; `negaciones` =
    {(nombre, texto de los valores)} que se refutan; `no_tipa` = nombres."""

    def __init__(self, cierra=(), negaciones=(), no_tipa=(), vacuos=(), control_ok=True,
                 meta="⊢ ∃ n, ¬Even n", constantes="[]"):
        self.cierra, self.negaciones = set(cierra), set(negaciones)
        self.no_tipa, self.vacuos, self.control_ok = set(no_tipa), set(vacuos), control_ok
        self.meta, self.constantes = meta, constantes
        self.pedidos = []

    def comando(self, texto, env=None):
        self.pedidos.append(texto)
        ok = Respuesta(clase="progresa", env=7)
        mal = Respuesta(clase="error", mensajes=[{"severity": "error", "data": "no"}])
        if texto.startswith("import "):
            return Respuesta(clase="progresa", env=1)
        if texto.startswith("example : (2 : ℤ)"):
            return ok if self.control_ok else mal
        if texto.startswith("#eval"):           # las constantes de un enunciado
            return Respuesta(clase="progresa", env=7, mensajes=[
                {"severity": "information", "data": "NLE-CONST %s" % self.constantes}])
        # las opciones que el revisor pone delante de cada orden
        cuerpo = "\n".join(l for l in texto.split("\n") if not l.startswith("set_option "))
        if "by plausible" in cuerpo:
            return mal
        if "push_neg\n  sorry" in cuerpo:
            return Respuesta(clase="progresa", env=8, sorries=[{"goal": self.meta}])
        if "_nle_prueba" in cuerpo:
            return ok if any(n in cuerpo and v in cuerpo for n, v in self.negaciones) else mal
        nombre = cuerpo.split()[1]
        if nombre == "_nle_base":
            return mal if "_nle_base" in self.no_tipa else ok
        if nombre.endswith("_tipa"):        # la pasada previa: ¿tipa el paso?
            return mal if nombre[:-len("_tipa")] in self.no_tipa else ok
        if nombre in self.no_tipa:
            return mal
        if cuerpo.endswith(":= by sorry"):
            return Respuesta(clase="progresa", env=9, mensajes=[
                {"severity": "warning", "data": "declaration uses `sorry`"}])
        tac = cuerpo.split(":= by\n  ", 1)[1]
        antes = ""                  # «clear F1 h2» delante del intento
        if tac.startswith("clear "):
            antes, _, tac = tac.partition("\n  ")
            antes += "\n"
        # `first | (t1; done; trace "NLE-GANA 0") | …`: cierra si cierra alguna de
        # sus ramas, y la que gana se nombra con su marca, como en Lean
        if tac.startswith("first\n"):
            ramas = [re.sub(r'; done; trace "NLE-GANA \d+"$', "", r.strip()[3:-1]).replace("; ", "\n")
                     for r in tac.split("\n")[1:] if r.strip().startswith("| (")]
        else:
            ramas = [tac.replace("\n  ", "\n")]     # sin la sangría con que se escribió
        cierran = self.vacuos if nombre.endswith("_vacuo") else self.cierra
        # MONOTONÍA, como en Lean: más hipótesis no impiden cerrar; lo que cierra
        # con lo citado también cierra con todo lo anterior (`_max`)
        bases = [nombre] + ([nombre[:-len("_max")]] if nombre.endswith("_max") else [])
        for k, r in enumerate(ramas):
            if any((b, antes + r) in cierran for b in bases):
                if len(ramas) > 1 or tac.startswith("first\n"):
                    return Respuesta(clase="progresa", env=7, mensajes=[
                        {"severity": "information", "data": "NLE-GANA %d" % k}])
                return ok
        return mal


class TestLectura:

    def test_no_esconde_lo_que_no_cuadra(self):
        from nucleo.revisor.lectura import leer_respuesta
        d = {"enunciado": {"hipotesis": [{"id": "h1", "dice": "x > 0"}], "conclusion": "c"},
             "pasos": [
                 {"id": "p1", "clase": "afirma", "afirma": "a", "usa": ["p2"], "cita": "no está"},
                 {"id": "p2", "clase": "rara", "afirma": "a", "dentro_de": "p1"},
                 {"id": "p3", "clase": "afirma", "afirma": "a"}]}
        lect = leer_respuesta(json.dumps(d), "el texto de verdad")
        problemas = {p.id: " | ".join(p.problemas) for p in lect.pasos}
        assert "usa «p2»" in problemas["p1"] and "cita no está" in problemas["p1"]
        assert "clase desconocida" in problemas["p2"] and "no es un «supone»" in problemas["p2"]
        assert [p.id for p in lect.pasos] == ["p1", "p2", "p3"], "ni renumera ni deduplica"

    def test_un_caso_hermano_no_esta_al_alcance(self):
        from nucleo.revisor.lectura import Paso, en_su_ambito
        pasos = [Paso("c", "casos", "par o impar"),
                 Paso("s1", "supone", "par", subclase="caso"),
                 Paso("a1", "afirma", "x", dentro_de="s1"),
                 Paso("s2", "supone", "impar", subclase="caso"),
                 Paso("a2", "afirma", "y", dentro_de="s2")]
        assert [p.id for p in en_su_ambito(pasos, "a2")] == ["c", "s1", "s2"]


class TestMontaje:

    def test_citar_un_paso_no_trae_los_hechos_de_su_razon(self):
        from nucleo.revisor.formal import declaracion
        lect, f = _b()
        assert declaracion(lect, f, "p2").firma() == (
            "theorem paso_p2 (n : ℤ) (c_p1 : n ^ 2 + n = n * (n + 1)) (c_p2_r1 : Even n) : "
            "Even (n * (n + 1))")
        assert declaracion(lect, f, "p3").firma() == (
            "theorem paso_p3 (n : ℤ) (c_p1 : n ^ 2 + n = n * (n + 1)) "
            "(c_p2 : Even (n * (n + 1))) : Even (n ^ 2 + n)")
        assert "(c_p2_r1 : Even n)" in declaracion(lect, f, "p3", "maximo").firma()

    def test_un_objeto_obtenido_va_con_su_propiedad_y_el_supuesto_dentro(self):
        from nucleo.revisor.formal import declaracion, leer_respuesta as lf
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [{"id": "h1", "dice": "n par"}],
                                            "conclusion": "n² par"},
                              "pasos": [
                                  {"id": "p1", "clase": "obtiene", "afirma": "n = 2k", "usa": ["h1"]},
                                  {"id": "p2", "clase": "supone", "subclase": "absurdo",
                                   "afirma": "n² impar"},
                                  {"id": "p3", "clase": "afirma", "afirma": "n² = 4k²",
                                   "dentro_de": "p2", "usa": ["p1"]}]}))
        f = lf(json.dumps({"variables": [{"nombre": "n", "tipo": "ℤ"}],
                           "hipotesis": [{"id": "h1", "prop": "Even n"}],
                           "conclusion": "Even (n ^ 2)",
                           "pasos": [{"id": "p1", "prop": "n = 2 * k",
                                      "nuevas": [{"nombre": "k", "tipo": "ℤ"}]},
                                     {"id": "p2", "prop": "¬ Even (n ^ 2)"},
                                     {"id": "p3", "prop": "n ^ 2 = 4 * k ^ 2"}]}), lect)
        assert declaracion(lect, f, "p3").firma() == (
            "theorem paso_p3 (n : ℤ) (h1 : Even n) (k : ℤ) (o_p1 : n = 2 * k) "
            "(a_p2 : ¬ Even (n ^ 2)) : n ^ 2 = 4 * k ^ 2")

    def test_el_pegamento_lleva_los_objetos_de_los_pasos(self):
        """Caso A del 20-11 con Lean: «n = 2k» introduce `k`, el paso siguiente
        habla de `k`, y el pegamento sin `k` no tipaba (salía ⚙️)."""
        from nucleo.revisor.formal import leer_respuesta as lf, pegamento
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [{"id": "h1", "dice": "n par"}],
                                            "conclusion": "n² par"},
                              "pasos": [{"id": "p1", "clase": "obtiene", "afirma": "n = 2k",
                                         "usa": ["h1"]},
                                        {"id": "p2", "clase": "afirma", "afirma": "n² = 2(2k²)",
                                         "usa": ["p1"]}]}))
        f = lf(json.dumps({"variables": [{"nombre": "n", "tipo": "ℤ"}],
                           "hipotesis": [{"id": "h1", "prop": "Even n"}],
                           "conclusion": "Even (n ^ 2)",
                           "pasos": [{"id": "p1", "prop": "n = 2 * k",
                                      "nuevas": [{"nombre": "k", "tipo": "ℤ"}]},
                                     {"id": "p2", "prop": "n ^ 2 = 2 * (2 * k ^ 2)"}]}), lect)
        assert pegamento(lect, f).firma() == (
            "theorem pegamento (n : ℤ) (h1 : Even n) (k : ℤ) (o_p1 : n = 2 * k) "
            "(c_p2 : n ^ 2 = 2 * (2 * k ^ 2)) : Even (n ^ 2)")

    def test_una_cita_especializada_no_vale(self):
        """Teorema A con Haiku (20-11-2026): «Prop. 3.2: Completo Ω» y
        «Lema 4.3: OK = Ω» eran la conclusión del paso, no el resultado citado."""
        from nucleo.revisor.formal import Formal, Variable, citas_que_no_valen
        f = Formal(variables=[Variable("Ω", "Dom"), Variable("OK", "Dom")],
                   hipotesis=[("h1", "Finita Ω")],
                   citados=[("prop_3_2", "Completo Ω", "Proposición 3.2"),
                            ("lema_4_3", "OK = Ω", "Lema 4.3"),
                            ("lema_2_2", "∀ W : Dom, EsComp W OK → EsAbierto W", "Lema 2.2"),
                            ("cuadrados", "∀ x : ℝ, x ^ 2 ≥ 0", "hecho"),
                            ("adjunta", "Firme", "hecho")])
        malas = [c[0] for c in citas_que_no_valen(f)]
        assert malas == ["prop_3_2", "lema_4_3"], (
            "lo cuantificado vale aunque nombre a OK; una constante sin objetos, también")

    def test_una_definicion_se_compone_con_rfl(self):
        from nucleo.revisor.decidir import Decision, composicion
        from nucleo.revisor.formal import leer_respuesta as lf
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [], "conclusion": "c"},
                              "pasos": [{"id": "p1", "clase": "define", "afirma": "B = Ω"},
                                        {"id": "p2", "clase": "afirma", "afirma": "P B",
                                         "usa": ["p1"]}]}))
        f = lf(json.dumps({"variables": [{"nombre": "Ω", "tipo": "ℕ"}], "hipotesis": [],
                           "conclusion": "P Ω",
                           "pasos": [{"id": "p1", "prop": "B = Ω",
                                      "nuevas": [{"nombre": "B", "tipo": "ℕ"}]},
                                     {"id": "p2", "prop": "P B"}]}), lect)
        texto, motivo = composicion(lect, f, {"p1": Decision("p1", "objeto")})
        assert motivo == "" and "  obtain ⟨B, o_p1⟩ : ∃ B : ℕ, B = Ω := ⟨_, rfl⟩" in texto

    def test_cada_orden_lleva_autoimplicit_apagado(self):
        from nucleo.revisor.decidir import _cmd
        assert _cmd("theorem t : True := by trivial").startswith(
            "set_option autoImplicit false in\n")

    def test_los_convenios_de_lean(self):
        from nucleo.revisor.formal import Binder, Declaracion, convenios
        def d(prop, tipo="ℝ"):
            return Declaracion("x", "x", [Binder("x", tipo, "var")], prop)
        assert convenios(d("x / x = 1"))["sin_cero"]
        assert convenios(d("Real.log (x * x) = 2 * Real.log x"))["solo_positivos"]
        assert convenios(d("x - 1 < x", "ℕ"))["no_buscar"]
        assert convenios(d("x / 2 * 2 = x", "ℤ"))["no_buscar"]
        assert not any(convenios(d("x ^ 2 ≥ 0")).values())

    def test_la_rejilla_evita_los_valores_por_convenio(self):
        from nucleo.revisor.decidir import MAX_CANDIDATOS, candidatos
        from nucleo.revisor.formal import Binder, Declaracion
        d = Declaracion("x", "x", [Binder("x", "ℝ", "var")], "x / x = 1")
        assert "0" not in [c[0] for c in candidatos(d, ["x"])]
        assert "1/2" in [c[0] for c in candidatos(d, ["x"])], "en ℝ, también fracciones"
        # una variable que el paso liga por dentro («para todo a…»): enteros
        g = Declaracion("g", "g", [Binder("x", "ℝ", "var")], "∀ a b : ℝ, a < b → a ^ 2 < b ^ 2")
        assert all("/" not in v for c in candidatos(g, ["x", "a", "b"]) for v in c[1:])
        assert len(list(candidatos(g, ["x", "a", "b"]))) == MAX_CANDIDATOS
        assert list(candidatos(g, list("abcd"))) == [], "más de 3 no se buscan"

    def test_los_existenciales_de_primer_nivel(self):
        from nucleo.revisor.decidir import existenciales
        assert existenciales("⊢ ∃ x, x < 1 ∧ ∃ a b, a < b ∧ b ^ 2 ≤ a ^ 2") == ["x", "a", "b"]
        assert existenciales("⊢ ∃ x < 1, (∃ k, x = 2 * k) ∧ ¬P x") == ["x"]
        assert existenciales("n : ℤ\n⊢ ∃ (n : ℤ), ¬Even n") == ["n"]
        assert existenciales("⊢ ¬Even 1") == []


class TestDecidir:

    def test_el_porque_falso_se_refuta_y_lo_de_detras_se_marca(self):
        from nucleo.revisor.decidir import decidir, propagar
        lect, f = _b()
        s = SesionFingida(
            cierra={("paso_p1", "ring"), ("paso_p2", "simp_all"), ("paso_p3", "assumption"),
                    ("pegamento", "assumption")},
            negaciones={("paso_p2_r1_max", "refine ⟨1, ?_⟩")})
        dd = decidir(s, 1, lect, f)
        # `decidir` ya no arrastra (code-review, 21-11-2026): lo hace la revisión tras el
        # compilado, desde lo certificado; aquí, sin compilado, a mano
        assert dd["p2"].estado == "se_sigue"
        propagar(lect, dd)
        assert dd["p1"].estado == "se_sigue" and dd["p1"].tactica == "ring"
        assert dd["p2.r1"].estado == "no_se_sigue" and dd["p2.r1"].testigo == {"n": "1"}
        assert dd["p2"].estado == "depende_de_falso" and "p2.r1" in dd["p2"].nota
        assert dd["p3"].estado == "depende_de_falso"
        assert dd["pegamento"].estado == "depende_de_falso"

    def test_se_sigue_usando_un_paso_que_no_citaba(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        lect, f = _b()
        # en Lean, más hipótesis no impiden cerrar: si cierra con el paso que no
        # citaba, también cierra con todo lo anterior (que es lo que se prueba antes)
        s = SesionFingida(cierra={("paso_p3_max", "omega"), ("paso_p3_con_p2_r1", "omega")})
        d = decidir_afirmacion(s, 1, lect, f, "p3")
        assert d.estado == "se_sigue_usando" and d.extra == ["p2.r1"]

    def test_si_ni_con_todo_lo_anterior_cierra_no_se_busca_paso_a_paso(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        lect, f = _b()
        s = SesionFingida()
        decidir_afirmacion(s, 1, lect, f, "p3")
        assert not any("paso_p3_con_" in p for p in s.pedidos), (
            "20-11-2026: seis intentos por paso sin decidir hacían 17 minutos")

    def test_un_lema_cuenta_solo_si_usa_lo_que_el_paso_tiene_delante(self):
        from nucleo.revisor.decidir import _por_la_biblioteca
        from nucleo.revisor.formal import declaracion
        lect, f = _b()
        d = declaracion(lect, f, "p2")
        usa = _por_la_biblioteca("p2", d, "exact Even.mul_right c_p2_r1 (n + 1)", {"p1", "p2.r1"})
        assert usa.estado == "se_sigue_con_lema"
        nada = _por_la_biblioteca("p2", d, "exact Int.even_mul_succ_self n", {"p1", "p2.r1"})
        assert nada.estado == "cierto_biblioteca", "«es evidente» no es una razón"
        dm = declaracion(lect, f, "p3", "maximo")
        otro = _por_la_biblioteca("p3", dm, "exact c_p2_r1.pow", {"p1", "p2"})
        assert otro.estado == "se_sigue_usando" and otro.extra == ["p2.r1"]

    def test_cada_rama_del_first_tiene_que_cerrar(self):
        """20-11-2026, Teorema A con Haiku: `norm_num [*] at *` «tenía éxito» sin
        cerrar, `first` se quedaba con él y `simp_all`, que cerraba, no llegaba."""
        from nucleo.revisor.decidir import _en_un_first
        t = _en_un_first(["norm_num [*] at *", "subst_vars\nring", "simp_all"])
        assert t.split("\n") == ["first",
                                 '  | (norm_num [*] at *; done; trace "NLE-GANA 0")',
                                 '  | (subst_vars; ring; done; trace "NLE-GANA 1")',
                                 '  | (simp_all; done; trace "NLE-GANA 2")']

    def test_la_rama_que_gana_se_nombra_sola(self):
        """Un comando y no una búsqueda de la ganadora: probarlas una a una para
        saber cuál ganó quemaba el presupuesto de las que fallan (perfil del
        Teorema A de Haiku, 20-11-2026: 404 comandos, 777 s)."""
        from nucleo.revisor.decidir import _ganadora
        r = Respuesta(clase="progresa", env=3, mensajes=[
            {"severity": "information", "data": "NLE-GANA 1"}])
        assert _ganadora(r, ["ring", "tauto", "simp_all"]) == "tauto"
        assert _ganadora(Respuesta(clase="progresa", env=3), ["ring"]) == ""

    def test_el_maximo_contiene_la_razon_del_propio_paso(self):
        from nucleo.revisor.formal import declaracion
        lect, f = _b()
        assert "(c_p2_r1 : Even n)" in declaracion(lect, f, "p2", "maximo").firma()
        # `all_goals` recupera los errores: una rama con él no falla dentro de un
        # `first` y tapa a las de detrás (p9 del Teorema A, 20-11-2026)
        from nucleo.revisor.decidir import LOCALES, LOGICA
        assert not any("all_goals" in x for x in LOCALES + LOGICA)

    def test_si_una_rama_tumba_el_first_se_prueban_una_a_una(self):
        from nucleo.revisor.decidir import _prueba
        from nucleo.revisor.formal import declaracion
        lect, f = _b()

        class Sesion(SesionFingida):
            def comando(self, texto, env=None):
                if "| (" in texto:
                    self.pedidos.append(texto)
                    return Respuesta(clase="error", mensajes=[{
                        "severity": "error", "data": "maximum recursion depth has been reached"}])
                return super().comando(texto, env)
        tacticas = ["simp_all", "norm_num", "linarith", "ring"]
        s = Sesion(cierra={("paso_p1", "ring")})
        t, _ = _prueba(s, 1, declaracion(lect, f, "p1"), tacticas)
        assert t == "ring", "tras la excepción, una a una"
        s2 = SesionFingida(cierra=set())
        t2, _ = _prueba(s2, 1, declaracion(lect, f, "p1"), tacticas)
        assert t2 == "" and len(s2.pedidos) == 2, (
            "si las seguras fallan de verdad: un comando para todas y uno por arriesgada")
        assert "simp_all" not in s2.pedidos[0], "una arriesgada nunca va en el `first`"

    def test_un_cierre_con_sorry_no_vale(self):
        from nucleo.revisor.decidir import _limpia
        for comillas in ("`sorry`", "'sorry'"):
            r = Respuesta(clase="progresa", env=3, mensajes=[
                {"severity": "warning", "data": "declaration uses %s" % comillas}])
            assert not _limpia(r)
        assert _limpia(Respuesta(clase="progresa", env=3))

    def test_si_no_tipa_es_fallo_nuestro(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        lect, f = _b()
        d = decidir_afirmacion(SesionFingida(no_tipa={"paso_p1"}), 1, lect, f, "p1")
        assert d.estado == "no_formalizado"

    def test_un_contexto_contradictorio_es_vacuo(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        lect, f = _b()
        s = SesionFingida(vacuos={("paso_p3_max_vacuo", "omega")})
        assert decidir_afirmacion(s, 1, lect, f, "p3").estado == "vacuo"

    def test_dentro_de_un_absurdo_no_se_buscan_contraejemplos(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        from nucleo.revisor.formal import leer_respuesta as lf
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [], "conclusion": "c"},
                              "pasos": [{"id": "p1", "clase": "supone", "subclase": "absurdo",
                                         "afirma": "x > 1"},
                                        {"id": "p2", "clase": "afirma", "afirma": "x > 0",
                                         "dentro_de": "p1"}]}))
        f = lf(json.dumps({"variables": [{"nombre": "x", "tipo": "ℝ"}], "hipotesis": [],
                           "conclusion": "x ≤ 1", "pasos": [{"id": "p1", "prop": "x > 1"},
                                                            {"id": "p2", "prop": "x > 5"}]}),
               lect)
        s = SesionFingida(negaciones={("paso_p2", "refine ⟨2, ?_⟩")}, meta="⊢ ∃ x, x > 1 ∧ ¬x > 5")
        d = decidir_afirmacion(s, 1, lect, f, "p2")
        assert d.estado == "no_decidido" and "absurdo" in d.nota
        assert not any("_nle_prueba" in p for p in s.pedidos)

    def test_la_negacion_es_la_de_la_propia_declaracion(self):
        from nucleo.revisor.decidir import _PRUEBA_CERRADA as P, _texto_de_negacion
        from nucleo.revisor.formal import declaracion
        lect, f = _b()
        t = _texto_de_negacion(declaracion(lect, f, "p2"), ["1"], "x")
        assert t == ("theorem x : ¬ (type_of% @paso_p2) := by\n  push_neg\n"
                     "  refine ⟨1, ?_⟩\n  all_goals " + P)

    def test_detras_de_una_variable_acotada_va_la_prueba_de_su_cota(self):
        """`∃ x < 1, ∃ a b, …` es `∃ x, x < 1 ∧ ∃ a b, …`: con `use` en bloque,
        Lean rechazó el candidato bueno de «si a < b entonces a² < b²»."""
        from nucleo.revisor.decidir import (_PRUEBA_CERRADA as P, existenciales_con_cota,
                                            tactica_de_negacion)
        cotas = existenciales_con_cota("⊢ ∃ x < 1, ∃ a b, a < b ∧ b ^ 2 ≤ a ^ 2")
        assert cotas == [("x", True), ("a", False), ("b", False)]
        assert existenciales_con_cota("⊢ ∃ (n : ℤ), ¬Even n") == [("n", False)]
        t = tactica_de_negacion(["-2", "-2", "-1"], [c for _, c in cotas])
        assert t.split("\n") == [
            "push_neg", "refine ⟨-2, ?_⟩", "refine ⟨by %s, ?_⟩" % P,
            "refine ⟨-2, ?_⟩", "refine ⟨-1, ?_⟩", "all_goals %s" % P]

    def test_un_existencial_detras_de_una_conjuncion(self):
        """`∃ a b, Odd a ∧ Odd b ∧ ∃ k, …`: tras b van dos piezas antes del valor de
        k (21-11-2026, el banco de verdad: el contraejemplo bueno no se certificaba)."""
        from nucleo.revisor.decidir import (_PRUEBA_CERRADA as P, piezas_entre_existenciales,
                                            tactica_de_negacion)
        meta = "⊢ ∃ a b, Odd a ∧ Odd b ∧ ∃ k, a = 2 * k + 1 ∧ b ≠ 2 * k + 1"
        assert piezas_entre_existenciales(meta) == [0, 2, 0]
        assert piezas_entre_existenciales("⊢ ∃ x < 1, ∃ a b, a < b ∧ b ^ 2 ≤ a ^ 2") == [0, 0, 0]
        assert piezas_entre_existenciales("⊢ ∃ x, (x > 0 ∧ x < 1) ∧ ∃ y, y = x") == [1, 0]
        t = tactica_de_negacion(["1", "3", "0"], [False] * 3, [0, 2, 0])
        assert t.split("\n") == ["push_neg", "refine ⟨1, ?_⟩", "refine ⟨3, ?_⟩",
                                 "refine ⟨by %s, ?_⟩" % P, "refine ⟨by %s, ?_⟩" % P,
                                 "refine ⟨0, ?_⟩", "all_goals %s" % P]

    def test_sin_control_no_se_mira_nada(self):
        from nucleo.revisor.decidir import abrir_cabecera
        env, motivo = abrir_cabecera(SesionFingida(control_ok=False), ["Mathlib.Tactic.Ring"])
        assert env is None and "control trivial" in motivo


class TestComposicionYFichero:

    def test_la_composicion_es_una_plantilla_sin_automatizacion(self):
        from nucleo.revisor.decidir import composicion, decidir
        lect, f = _b()
        s = SesionFingida(cierra={("paso_p1", "ring"), ("paso_p2", "simp_all"),
                                  ("paso_p2_r1", "decide"), ("paso_p3", "assumption"),
                                  ("pegamento", "assumption")})
        dd = decidir(s, 1, lect, f)
        texto, motivo = composicion(lect, f, dd)
        assert motivo == ""
        assert texto.startswith("theorem por_tus_pasos (n : ℤ) : Even (n ^ 2 + n) := by")
        assert "  have s_p2_r1 : Even n := paso_p2_r1 n s_p1" in texto
        assert "  have s_p2 : Even (n * (n + 1)) := paso_p2 n s_p1 s_p2_r1" in texto
        assert texto.rstrip().endswith("exact pegamento n s_p1 s_p2 s_p3")
        for t in ("simp", "aesop", "exact?", "omega"):
            assert t not in texto.split(":= by", 1)[1]

    def test_con_un_paso_vacuo_no_se_monta_y_se_dice(self):
        """Su declaración dice `False`: el teorema no tipaba y el fichero que se descarga daba error."""
        from nucleo.revisor.decidir import Decision, composicion
        lect, f = _b()
        assert composicion(lect, f, {"p1": Decision("p1", "vacuo")}) == (
            "", "lo que tiene delante p1 se contradice")
        dos = {"p1": Decision("p1", "vacuo"), "p2": Decision("p2", "vacuo")}
        assert composicion(lect, f, dos)[1] == "lo que tienen delante p1 y p2 se contradice"

    def test_casos_e_induccion_se_dicen_no_se_inventan(self):
        from nucleo.revisor.decidir import composicion
        from nucleo.revisor.lectura import Paso
        lect, f = _b()
        lect.pasos.append(Paso("p9", "casos", "par o impar"))
        texto, motivo = composicion(lect, f, {})
        assert texto == "" and "casos" in motivo

    def test_el_fichero_lleva_la_negacion_del_enunciado_y_su_prueba_directa(self):
        from nucleo.revisor.decidir import fichero
        _, f = _b()
        t = fichero(["Mathlib.Tactic.Ring"], {}, "", f, falla_del_enunciado="intro h\nsimp",
                    prueba_directa="omega", extras=("theorem x : True := trivial",))
        assert "theorem enunciado_falla : ¬ (type_of% @enunciado) := by\n  intro h\n  simp" in t
        assert "theorem enunciado_directo (n : ℤ) : Even (n ^ 2 + n) := by\n  omega" in t
        assert t.startswith("import Mathlib.Tactic.Ring\n\nset_option autoImplicit false")
        assert "theorem x : True := trivial" in t

    def test_lo_que_el_fichero_no_confirma_no_cuenta(self):
        from nucleo.revisor.decidir import Decision, leer_fichero
        decl = {"id": "p1", "nombre": "paso_p1", "prop": "P", "contexto": "citado",
                "binders": []}
        decl2 = dict(decl, id="p2", nombre="paso_p2")
        dd = {"p1": Decision("p1", "se_sigue", "ring", declaracion=decl),
              "p2": Decision("p2", "se_sigue", "exact paso_p1", declaracion=decl2)}
        r = SimpleNamespace(auditoria_completa=True,
                            axiomas={"paso_p1": ["propext", "sorryAx"], "paso_p2": ["propext"]},
                            constantes={"declaraciones": {"paso_p2": {"prueba": ["paso_p1"]}}})
        leer_fichero(r, dd)
        assert dd["p1"].estado == "no_decidido" and "no lo confirmó" in dd["p1"].nota
        assert dd["p2"].estado == "no_decidido", "una prueba que usa otro paso no vale"

    def test_los_auxiliares_de_simp_no_son_otro_paso(self):
        """21-11-2026: `simp … at *` crea `paso_p1_max._simp_1_1` y la regla
        «empieza por paso_» rechazaba p1, que Lean había demostrado."""
        from nucleo.revisor.decidir import Decision, es_un_paso, leer_fichero
        assert es_un_paso("paso_p1") and es_un_paso("pegamento")
        assert not es_un_paso("paso_p1_max._simp_1_1") and not es_un_paso("paso_p3.proof_1")
        decl = {"id": "p1", "nombre": "paso_p1_max", "prop": "P", "contexto": "maximo",
                "binders": []}
        decl3 = dict(decl, id="p3", nombre="paso_p3")
        dd = {"p1": Decision("p1", "se_sigue_usando", "aesop", declaracion=decl),
              "p3": Decision("p3", "se_sigue", "aesop", declaracion=decl3)}
        r = SimpleNamespace(auditoria_completa=True,
                            axiomas={"paso_p1_max": ["propext"], "paso_p3": ["propext"]},
                            constantes={"declaraciones": {
                                "paso_p1_max": {"prueba": ["And.intro", "paso_p1_max._simp_1_1"]},
                                # un auxiliar de OTRO paso es un lema cerrado: tampoco supone nada
                                "paso_p3": {"prueba": ["paso_p1_max._simp_1_2"]}}})
        leer_fichero(r, dd)
        assert dd["p1"].certificado and dd["p1"].estado == "se_sigue_usando"
        assert dd["p3"].certificado


class TestVeredictos:

    def test_sin_decidir_no_acusa_a_la_persona(self):
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.texto import veredictos
        dd = {"p1": Decision("p1", "se_sigue", certificado=True),
              "p2": Decision("p2", "no_decidido")}
        prueba, enun, frase = veredictos(dd, {"auditoria_completa": True}, False)
        assert (prueba, enun) == ("sin_decidir", "no_decidido")
        assert "Lean no decidió 1 de tus 2 pasos" in frase
        assert "no dice que tu prueba esté incompleta" in frase

    def test_no_se_sigue_solo_con_contraejemplo_certificado(self):
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.texto import veredictos
        dd = {"p1": Decision("p1", "no_se_sigue", certificado=False)}
        assert veredictos(dd, {"auditoria_completa": True}, False)[0] == "sin_decidir"
        dd["p1"].certificado = True
        assert veredictos(dd, {"auditoria_completa": True}, False)[0] == "no_se_sigue"

    def test_bien_hecha_exige_la_composicion(self):
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.texto import veredictos
        dd = {"p1": Decision("p1", "se_sigue", certificado=True)}
        assert veredictos(dd, {"auditoria_completa": True}, False)[0] == "sin_decidir"
        v = veredictos(dd, {"auditoria_completa": True, "composicion_certificada": True}, False)
        assert v[:2] == ("bien_hecha", "verdadero")
        assert veredictos(dd, {"auditoria_completa": True, "composicion_certificada": True},
                          True)[:2] == ("sin_decidir", "vacuo")


def test_de_punta_a_punta_con_modelo_y_lean_fingidos(tmp_path):
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    nucleo = SimpleNamespace(_initialized=True, _llm=Modelo())
    s = SesionFingida(cierra={("paso_p1", "ring"), ("paso_p2", "simp_all"),
                              ("paso_p3", "assumption"), ("pegamento", "assumption")},
                      negaciones={("paso_p2_r1_max", "refine ⟨1, ?_⟩")})
    compilados = []

    class Cliente:
        async def check_code(self, codigo, **k):
            compilados.append((codigo, k))
            return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={
                "paso_p1": ["propext"], "paso_p2_r1_max_falla": ["propext"],
                "paso_p2": ["sorryAx"], "paso_p3": ["propext"]})

    rev = asyncio.run(T.revisar_texto(nucleo, TEXTO_B, "b.txt", cliente=Cliente(), sesion=s,
                                      grabar=False))
    # una razón de dentro de un paso no es un paso (20-12-2026)
    assert rev.veredicto_prueba == "no_se_sigue" and (
        "Una razón que das no se sigue: la p2.r1, dentro de p2" in rev.resumen)
    assert rev.decisiones["p2.r1"]["testigo"] == {"n": "1"}
    (codigo, k), = compilados
    assert k == {"exigir_teorema": True, "fiel": True, "hipotesis": True}
    assert "set_option autoImplicit false" in codigo
    assert "theorem paso_p2_r1_max_falla : ¬ (type_of% @paso_p2_r1_max)" in codigo


# ═══ pedir_json: el tope, el reintento y el crudo (20-11-2026) ═══════════════
class _LectorJSON:
    """Lo mínimo de un lector: `.error` vacío si el texto es JSON."""

    def __init__(self, texto):
        try:
            json.loads(texto)
            self.error = ""
        except ValueError:
            self.error = "no es JSON"


def _modelo_que(*respuestas):
    """Un modelo fingido que contesta en orden; una excepción se lanza."""
    topes = []

    class Modelo:
        config = SimpleNamespace(max_tokens=8192)

        async def generate(self, prompt, **k):
            topes.append(k.get("max_tokens"))
            r = respuestas[len(topes) - 1]
            if isinstance(r, Exception):
                raise r
            return r

    return SimpleNamespace(_llm=Modelo()), topes


def test_pedir_json_dobla_el_tope_si_la_respuesta_se_corto():
    from nucleo.revisor.lectura import TOPE_DEL_REVISOR, TOPE_MAXIMO, pedir_json
    nucleo, topes = _modelo_que(SimpleNamespace(content='{"a', stop_reason="max_tokens"),
                                SimpleNamespace(content='{"a": 1}', stop_reason="end_turn"))
    res = asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON))
    assert not res.error
    assert topes == [TOPE_DEL_REVISOR, min(2 * TOPE_DEL_REVISOR, TOPE_MAXIMO)]


def test_el_tope_del_revisor_pasa_del_de_sin_streaming():
    """La formalización del Teorema A con Haiku pasó de 16 000 tokens: el tope
    del revisor va por encima, y por eso por streaming."""
    from nucleo.llm.client import TOPE_SIN_STREAMING
    from nucleo.revisor.lectura import TOPE_DEL_REVISOR, TOPE_MAXIMO
    assert TOPE_SIN_STREAMING < TOPE_DEL_REVISOR < TOPE_MAXIMO


def test_pedir_json_si_el_reintento_muere_queda_el_primero_con_su_crudo():
    """20-11-2026: el reintento murió en el SDK («Streaming is required…») y se
    llevó el crudo del primer intento: no se supo en qué se fueron los tokens."""
    from nucleo.revisor.lectura import pedir_json
    nucleo, topes = _modelo_que(
        SimpleNamespace(content='{"pasos": [', stop_reason="max_tokens"),
        ValueError("Streaming is required for operations that may take longer "
                   "than 10 minutes."))
    res = asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON))
    assert len(topes) == 2 and res.crudo == '{"pasos": ['
    assert "se cortó" in res.error and "el reintento falló: Streaming is required" in res.error
    assert "en 1 intento)" in res.error


def test_pedir_json_si_muere_el_primero_lo_dice_el_llamante():
    from nucleo.revisor.lectura import pedir_json
    nucleo, _ = _modelo_que(RuntimeError("sin red"))
    with pytest.raises(RuntimeError):
        asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON))


# ═══ nombres reservados en la base y la grabación de su fallo (20-11-2026) ════
def test_escapar_nombre_cambia_el_nombre_en_todo_y_no_dentro_de_otros():
    from nucleo.revisor.formal import Formal, PasoFormal, Variable, escapar_nombre
    f = Formal(variables=[Variable("GL", "Type"), Variable("Ad", "PGL → GL")],
               hipotesis=[("h1", "Function.Injective Ad")],
               conclusion="∀ g : GL, g = g",
               pasos={"p1": PasoFormal("p1", "∃ x : GL, x = x ∧ GL₂ = GL' ∧ Matrix.GL = 0",
                                       [Variable("y", "GL")])},
               abstractos=[Variable("Lineal", "Set GL → Prop")],
               citados=[("c1", "∀ H : Set GL, Lineal H", "Lema 1")])
    assert escapar_nombre(f, "GL") == 7
    assert (f.variables[0].nombre, f.variables[1].tipo) == ("«GL»", "PGL → «GL»")
    assert f.conclusion == "∀ g : «GL», g = g"
    assert f.pasos["p1"].prop == "∃ x : «GL», x = x ∧ GL₂ = GL' ∧ Matrix.GL = 0"
    assert f.pasos["p1"].nuevas[0].tipo == "«GL»"
    assert f.abstractos[0].tipo == "Set «GL» → Prop"
    assert f.citados[0] == ("c1", "∀ H : Set «GL», Lineal H", "Lema 1")
    assert escapar_nombre(f, "GL") == 0          # ya escapado: no se vuelve a tocar


class _SesionDeLaBase:
    """Abre cualquier cabecera; la base no tipa mientras diga `(GL : Type)`."""

    def __init__(self, error="unexpected token 'GL'; expected '_' or identifier"):
        self.error, self.bases = error, []

    def comando(self, texto, env=None):
        if texto.startswith("import "):
            return Respuesta(clase="progresa", env=1)
        if "_nle_base" not in texto:
            return Respuesta(clase="progresa", env=7)           # el control de la cabecera
        self.bases.append(texto)
        if "(GL : Type)" in texto or not self.error.startswith("unexpected"):
            return Respuesta(clase="error", mensajes=[{"severity": "error",
                                                       "data": self.error}])
        return Respuesta(clase="progresa", env=7)


def test_reparar_cabecera_escapa_un_nombre_reservado():
    """`GL` es notación de Mathlib: la base no tipaba y los 16 pasos del Teorema A
    con Haiku salieron sin mirar."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("GL", "Type")], conclusion="True")
    s = _SesionDeLaBase()
    env, _m, motivo = dec.reparar_cabecera(s, ["Mathlib.Order.Basic"], f)
    assert env is not None and motivo == ""
    assert f.variables[0].nombre == "«GL»" and len(s.bases) == 2
    assert any("se escribió «GL»" in a for a in f.avisos)


def test_reparar_cabecera_sin_arreglo_no_devuelve_cabecera():
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal
    env, _m, motivo = dec.reparar_cabecera(_SesionDeLaBase("type mismatch"), [],
                                           Formal(conclusion="True"))
    assert env is None and "no se pudo escribir en Lean" in motivo and "type mismatch" in motivo


def test_si_la_base_no_tipa_la_revision_se_graba_con_su_formalizacion(monkeypatch, tmp_path):
    """20-11-2026: este camino no grababa y se perdieron dos llamadas pagadas."""
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    ruta = tmp_path / "grabaciones.jsonl"
    monkeypatch.setattr(T, "_ruta_grabacion", lambda: str(ruta))
    rev = asyncio.run(T.revisar_texto(SimpleNamespace(_initialized=True, _llm=Modelo()),
                                      TEXTO_B, "b.txt", sesion=SesionFingida(
                                          no_tipa={"_nle_base"})))
    assert rev.veredicto_prueba == "no_se_pudo" and "base común" in rev.resumen
    fila, = [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()]
    assert fila["formal"]["pasos"] and fila["lectura"]["pasos"]


# ═══ el orden de la base y las instancias sobre tipos abstractos (20-11-2026) ═
def test_la_base_pone_cada_nombre_detras_de_los_que_nombra():
    """Haiku declaró los tipos G y PV como variables y los predicados sobre ellos
    como nociones abstractas, que iban delante: el primero ya no tipaba."""
    from nucleo.revisor.formal import Formal, Variable, base
    f = Formal(variables=[Variable("G", "Type"), Variable("PV", "Type"), Variable("x", "PV")],
               abstractos=[Variable("Discreto", "Set G → Prop"), Variable("Bola", "Set PV → Prop"),
                           Variable("inst_nle_1", "MeasurableSpace PV")],
               conclusion="True")
    assert [b.nombre for b in base(f)] == ["G", "Discreto", "PV", "inst_nle_1", "Bola", "x"]
    assert [b.rol for b in base(f)][:3] == ["var", "abstracto", "var"]


def test_solo_se_suponen_instancias_sobre_tipos_abstractos():
    from nucleo.revisor.decidir import instancia_sobre_abstractos as sobre
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("PV", "Type"), Variable("«GL»", "Type*"), Variable("n", "ℕ")])
    assert sobre("MeasurableSpace PV", f) and sobre("MulAction «GL» PV", f)
    assert not sobre("Fintype ℝ", f)                  # falsa: con ella se demuestra todo
    assert not sobre("Fintype n", f)                  # n no es un tipo
    assert not sobre("TopologicalSpace (Set PV)", f)  # no es la forma C T₁ … Tₙ
    assert not sobre("of type class MeasurableSpace PV", f)


def test_reparar_cabecera_supone_la_instancia_que_falta():
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, Variable

    class Sesion:
        def comando(self, texto, env=None):
            if texto.startswith("import "):
                return Respuesta(clase="progresa", env=1)
            if "_nle_base" not in texto or "(inst_nle_1 : MeasurableSpace PV)" in texto:
                return Respuesta(clase="progresa", env=7)
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                "failed to synthesize instance of type class\n  MeasurableSpace PV\n\nHint: "
                "Type class instance resolution failures can be inspected")}])

    f = Formal(variables=[Variable("PV", "Type")],
               abstractos=[Variable("E", "MeasureTheory.ProbabilityMeasure PV → Prop")],
               conclusion="True")
    env, _m, motivo = dec.reparar_cabecera(Sesion(), [], f)
    assert env is not None and motivo == ""
    assert [v.tipo for v in f.abstractos][-1] == "MeasurableSpace PV"
    assert any("MeasurableSpace PV sobre un tipo abstracto" in a for a in f.avisos)


def test_cosechar_instancias_las_que_piden_los_pasos():
    """En el Teorema A, `IsCompact C` (un paso) pide `TopologicalSpace PV`."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, PasoFormal, Variable
    from nucleo.revisor.lectura import Lectura, Paso

    class Sesion:
        def __init__(self):
            self.vistos = 0

        def comando(self, texto, env=None):
            self.vistos += 1
            if "IsCompact" in texto and "(inst_nle_1 : TopologicalSpace PV)" not in texto:
                return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                    "failed to synthesize instance of type class TopologicalSpace PV "
                    "Hint: Type class instance resolution failures")}])
            return Respuesta(clase="progresa", env=9)

    lect = Lectura(pasos=[Paso(id="p1", clase="afirma", afirma="C es compacto"),
                          Paso(id="p2", clase="afirma", afirma="C = C")])
    f = Formal(variables=[Variable("PV", "Type"), Variable("C", "Set PV")],
               pasos={"p1": PasoFormal("p1", "IsCompact C"), "p2": PasoFormal("p2", "C = C")},
               conclusion="True")
    assert dec.cosechar_instancias(Sesion(), 7, lect, f) == ["TopologicalSpace PV"]
    assert [v.nombre for v in f.abstractos] == ["inst_nle_1"]
    assert dec.cosechar_instancias(Sesion(), 7, lect, f) == []      # ya está: no se repite


def test_cualificar_solo_con_una_lectura_y_si_el_nombre_no_existe_tal_cual(monkeypatch):
    """`IsProbabilityMeasure` a pelo (Teorema A con Haiku, 20-11-2026) → su única
    lectura; `MulAut` existe tal cual (le falta su módulo); `det`, dos lecturas."""
    from nucleo.lean import nombres
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal
    indice = {"IsProbabilityMeasure": ["MeasureTheory.IsProbabilityMeasure"],
              "MulAut": ["Equiv.Perm.MulAut"], "det": ["LinearMap.det", "Matrix.det"]}
    monkeypatch.setattr(nombres, "con_nombre_corto", lambda c: indice.get(c, []))
    monkeypatch.setattr(nombres, "nombre_completo", lambda n: n if n == "MulAut" else "")
    f = Formal(hipotesis=[("h", "IsProbabilityMeasure ν ∧ MulAut G = MulAut G ∧ det A = 1")],
               conclusion="True")
    assert dec._cualificar(f, ["IsProbabilityMeasure", "MulAut", "det"]) == [
        "MeasureTheory.IsProbabilityMeasure"]
    assert f.hipotesis[0][1] == ("MeasureTheory.IsProbabilityMeasure ν ∧ MulAut G = MulAut G"
                                 " ∧ det A = 1")
    assert any("sin su espacio de nombres" in a for a in f.avisos)
    assert dec._cualificar(f, ["IsProbabilityMeasure"]) == []      # ya cualificado


# ═══ lo que no tipa no arrastra a los de detrás (20-11-2026) ═════════════════
def test_un_paso_que_no_tipa_sale_del_contexto_de_los_de_detras():
    """p8 del Teorema A con Haiku no tipaba y era hipótesis de los 17 siguientes."""
    from nucleo.revisor.formal import (Formal, PasoFormal, Variable, contexto,
                                       excluidos_delante, pegamento)
    from nucleo.revisor.lectura import Lectura, Paso
    lect = Lectura(pasos=[Paso(id="p1", clase="obtiene", afirma="sea r"),
                          Paso(id="p2", clase="afirma", afirma="Δ0 r = Δ0"),
                          Paso(id="p3", clase="afirma", afirma="r = r", usa=["p2"])])
    f = Formal(variables=[Variable("G", "Type")],
               pasos={"p1": PasoFormal("p1", "r = r", [Variable("r", "G")]),
                      "p2": PasoFormal("p2", "Δ0 * {r} = Δ0"), "p3": PasoFormal("p3", "r = r")},
               conclusion="True")
    assert excluidos_delante(lect, f, "p3") == []
    f.no_tipan = ["p1", "p2"]
    refs = {(b.ref, b.rol) for b in contexto(lect, f, "p3", "maximo")}
    assert ("p1", "objeto") in refs and ("p1", "prop_objeto") not in refs   # el objeto sigue
    assert ("p2", "citado") not in refs
    assert excluidos_delante(lect, f, "p3") == ["p1", "p2"]
    assert excluidos_delante(lect, f, "pegamento") == ["p1", "p2"]
    assert "p2" not in {b.ref for b in pegamento(lect, f).binders}
    f.objetos_fuera = ["p1"]
    assert ("p1", "objeto") not in {(b.ref, b.rol) for b in contexto(lect, f, "p3", "maximo")}


def test_sin_un_paso_anterior_no_se_certifica_que_otro_no_se_siga():
    """Quitar una hipótesis no da un «Se sigue» falso, pero sí un «No se sigue»
    falso: el contraejemplo podría no cumplir lo que falta."""
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    class Cliente:
        async def check_code(self, codigo, **k):
            return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={})

    s = SesionFingida(cierra={("paso_p2", "simp_all"), ("paso_p3", "assumption")},
                      negaciones={("paso_p2_r1_max", "refine ⟨1, ?_⟩")}, no_tipa={"paso_p1"})
    rev = asyncio.run(T.revisar_texto(SimpleNamespace(_initialized=True, _llm=Modelo()),
                                      TEXTO_B, "b.txt", cliente=Cliente(), sesion=s,
                                      grabar=False))
    assert rev.decisiones["p1"]["estado"] == "no_formalizado"
    d = rev.decisiones["p2.r1"]
    assert d["estado"] == "no_decidido" and "p1" in d["nota"] and not d.get("testigo")
    assert any("se deja fuera" in a for a in rev.formal["avisos"])
    assert rev.veredicto_prueba == "sin_decidir"


def test_partir_las_citas_va_sola_con_su_presupuesto_y_solo_con_abstractos():
    """p1 del Teorema A con Haiku: la cita da una conjunción detrás de un ∀ y
    `solve_by_elim` no la proyecta; partida, `aesop` cierra con 100 000 latidos."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Binder, Declaracion
    abstracta = Declaracion("p1", "paso_p1", [Binder("CK", "Set ℕ → Prop", "abstracto")], "True")
    concreta = Declaracion("p1", "paso_p1", [Binder("n", "ℕ", "var")], "n = n")
    assert dec.PARTIR in dec._ARRIESGADAS and dec._LATIDOS_PROPIOS[dec.PARTIR] == 100000
    assert dec.PARTIR in dec.locales_para(abstracta) and "aesop" not in dec.LOGICA
    assert dec.PARTIR not in dec.locales_para(concreta)


# ═══ la revisión adversarial del 21-11-2026 ═══════════════════════════════════
def test_solo_se_suponen_estructuras_que_todo_tipo_admite_o_que_pide_el_enunciado():
    """`Fintype X` dice algo de X: «∀ X [Fintype X], P» es otro teorema. Con ella
    supuesta, «toda f : X → X inyectiva es sobreyectiva» (falso) podía salir
    «verdadero»."""
    from nucleo.revisor import decidir as dec
    from nucleo.revisor.formal import Formal, Variable
    f = Formal(variables=[Variable("X", "Type"), Variable("P", "Type")])
    err = ("failed to synthesize instance of type class Fintype X Hint: x "
           "failed to synthesize instance of type class TopologicalSpace P Hint: y")
    assert dec._instancias_que_faltan(err, f) == ["TopologicalSpace P"]      # de un paso
    assert dec._instancias_que_faltan(err, f, del_enunciado=True) == [
        "Fintype X", "TopologicalSpace P"]                                   # del enunciado


def test_el_veredicto_nombra_lo_supuesto():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True)}
    cert = {"auditoria_completa": True, "composicion_certificada": True}
    prueba, enun, resumen = veredictos(dd, cert, False, supuestas=("Group G",))
    assert (prueba, enun) == ("bien_hecha", "verdadero_relativo")
    assert "se supuso Group G" in resumen and "con las estructuras supuestas" in resumen
    assert veredictos(dd, cert, False)[1] == "verdadero"


def test_si_lean_falla_a_mitad_la_revision_se_graba_y_se_devuelve(monkeypatch, tmp_path):
    """La sesión muerta a mitad lanzaba, no se grababa nada y la página abortaba."""
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    class SesionQueMuere(SesionFingida):
        def comando(self, texto, env=None):
            if "_tipa" in texto:
                raise RuntimeError("la sesión no está abierta")
            return SesionFingida.comando(self, texto, env)

    ruta = tmp_path / "g.jsonl"
    monkeypatch.setattr(T, "_ruta_grabacion", lambda: str(ruta))
    rev = asyncio.run(T.revisar_texto(SimpleNamespace(_initialized=True, _llm=Modelo()),
                                      TEXTO_B, "b.txt", sesion=SesionQueMuere()))
    assert rev.veredicto_prueba == "no_se_pudo" and "la sesión no está abierta" in rev.resumen
    fila, = [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines()]
    assert fila["formal"]["pasos"] and fila["lectura"]["pasos"]


def test_el_tope_del_revisor_solo_con_anthropic():
    """DeepSeek, Groq y Gemini rechazan más de 8 192: con ellos, el del panel."""
    from nucleo.llm.client import LLMProvider
    from nucleo.revisor.lectura import TOPE_DEL_REVISOR, pedir_json
    nucleo, topes = _modelo_que(SimpleNamespace(content='{"a": 1}', stop_reason="end_turn"))
    nucleo._llm.config = SimpleNamespace(max_tokens=8192, provider=LLMProvider.DEEPSEEK)
    assert not asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON)).error
    assert topes == [8192]
    nucleo, topes = _modelo_que(SimpleNamespace(content='{"a": 1}', stop_reason="end_turn"))
    nucleo._llm.config = SimpleNamespace(max_tokens=8192, provider=LLMProvider.ANTHROPIC)
    asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON))
    assert topes == [TOPE_DEL_REVISOR]


def test_un_lector_que_lanza_no_se_salta_el_reintento():
    from nucleo.revisor.lectura import leer_respuesta, pedir_json

    class Lector(_LectorJSON):
        def __init__(self, texto):
            if texto.startswith("{\"raro"):
                raise AttributeError("'str' object has no attribute 'get'")
            _LectorJSON.__init__(self, texto)

    nucleo, topes = _modelo_que(SimpleNamespace(content='{"raro": 1}', stop_reason="end_turn"),
                                SimpleNamespace(content='{"a": 1}', stop_reason="end_turn"))
    assert not asyncio.run(pedir_json(nucleo, "p", "s", Lector)).error and len(topes) == 2
    # y un «enunciado» que es una cadena ya no lanza
    lect = leer_respuesta(json.dumps({"enunciado": "Sea G un grupo", "pasos": []}))
    assert lect.conclusion == "Sea G un grupo"


def test_el_pdf_sin_latex_no_sale_en_blanco_con_muchas_pruebas():
    """Un solo cuadro de texto que no cabía: PyMuPDF no escribía NADA."""
    import fitz
    from nucleo.revisor.informe import _pdf_sencillo
    revs = [({"titulo": "Teorema %d" % k},
             {"veredicto_prueba": "sin_decidir", "resumen": "∀ x ∈ ℝ, ‖x‖ ≥ 0. " * 12})
            for k in range(30)]
    d = fitz.open(stream=_pdf_sencillo("paper.pdf", revs), filetype="pdf")
    texto = "".join(p.get_text() for p in d)
    assert d.page_count >= 2 and "Teorema 29" in texto and "Teorema 0" in texto


def test_los_convenios_de_lean_tambien_dentro_de_la_proposicion():
    """`∀ n : ℕ, n - 1 + 1 = n` salía «falso» con n = 0 (la resta truncada)."""
    from nucleo.revisor.formal import Binder, Declaracion, convenios
    def nb(prop, binders=()):
        return convenios(Declaracion("e", "e", list(binders), prop))["no_buscar"]
    assert nb("∀ n : ℕ, n - 1 + 1 = n") and nb("∀ n : ℕ, n-1 < n")
    assert nb("(x ^ 2 - 1) / (x - 1) = x + 1", [Binder("x", "ℝ", "var")])
    assert nb("Real.log (x - 1) ≤ x", [Binder("x", "ℝ", "var")])
    assert not nb("x / 2 < x", [Binder("x", "ℝ", "var")])          # denominador simple
    assert not nb("x - 1 < x", [Binder("x", "ℝ", "var")])          # ℝ: la resta no se trunca


def test_una_hipotesis_perdida_apaga_las_refutaciones():
    from nucleo.revisor.formal import excluidos_delante, leer_respuesta
    from nucleo.revisor.lectura import Hipotesis, Lectura, Paso
    lect = Lectura(hipotesis=[Hipotesis("h1", "x > 0"), Hipotesis("h2", "x ≠ 1")],
                   conclusion="c", pasos=[Paso(id="p1", clase="afirma", afirma="x = x")])
    f = leer_respuesta(json.dumps({"variables": [{"nombre": "x", "tipo": "ℝ"}],
                                   "hipotesis": [{"id": "h1", "prop": "x > 0"},
                                                 {"id": "h2", "prop": ""}],
                                   "conclusion": "x = x",
                                   "pasos": [{"id": "p1", "prop": "x = x"}]}), lect)
    assert f.hipotesis_fuera == ["h2"] and any("h2" in a for a in f.avisos)
    assert excluidos_delante(lect, f, "p1") == ["h2"]


def test_una_cita_especializada_con_un_para_todo_dentro_tambien_se_ve():
    from nucleo.revisor.formal import Formal, Variable, citas_que_no_valen
    f = Formal(variables=[Variable("Ω", "Set P"), Variable("Γ", "Set G")],
               citados=[("c1", "Completo Ω ∧ ∀ g ∈ Γ, g = g", "Prop. 3.2"),
                        ("c2", "∀ W : Set P, A W → B W ∧ C Ω", "Lema 1"),
                        ("c3", "(∀ W, A W) ∧ (∀ W, B W)", "Lema 2")])
    marcadas = [c for c, _f, _m in citas_que_no_valen(f)]
    assert marcadas == ["c1"]      # c2 cuantificada entera; c3, todas sus piezas


def test_la_instancia_supuesta_puede_ir_detras_de_las_de_la_persona():
    """`Module R M` necesita `AddCommGroup M` delante."""
    from nucleo.revisor.formal import Formal, Variable, base
    f = Formal(variables=[Variable("R", "Type"), Variable("inst", "CommRing R"),
                          Variable("M", "Type"), Variable("inst2", "AddCommGroup M")],
               abstractos=[Variable("inst_nle_1", "Module R M")], conclusion="True")
    assert [b.nombre for b in base(f)] == ["R", "inst", "M", "inst_nle_1", "inst2"]
    f.instancias_tarde = True
    assert [b.nombre for b in base(f)] == ["R", "inst", "M", "inst2", "inst_nle_1"]


def test_propagar_sigue_al_objeto_de_un_obtiene_que_no_se_sigue():
    from nucleo.revisor.decidir import Decision, propagar
    def decl(prop, binders):
        return {"id": "x", "nombre": "x", "prop": prop, "contexto": "maximo",
                "binders": [{"nombre": n, "tipo": t, "rol": r, "ref": ref}
                            for n, t, r, ref in binders]}
    ctx = [("k", "ℤ", "objeto", "p2"), ("o_p2", "n = 2 * k + 1", "prop_objeto", "p2")]
    dd = {"p2": Decision("p2", "no_se_sigue"),
          "p3": Decision("p3", "se_sigue", declaracion=decl("n ^ 2 = 4 * k ^ 2 + 1", ctx)),
          "p4": Decision("p4", "se_sigue", declaracion=decl("n = n", ctx))}
    propagar(None, dd)
    assert dd["p3"].estado == "depende_de_falso"       # habla de k
    assert dd["p4"].estado == "se_sigue"               # no habla de k: no se arrastra


def test_un_paso_trivial_certificado_no_sale_como_no_decidido():
    """21-11-2026, el revisor de cifras: «Lean no decidió 19 de tus 26» metía
    dentro cinco pasos certificados que solo repetían lo que tenían delante."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "trivial", certificado=True),
          "p3": Decision("p3", "no_decidido")}
    prueba, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "sin_decidir"
    assert "no decidió 1 de tus 3 pasos (p3)" in resumen


def test_repetir_lo_comprobado_y_un_teorema_de_mathlib_valen_para_bien_hecha():
    """21-11-2026, el banco de verdad: «en ambos casos x² ≥ 0» repite el resultado
    del reparto y «x ≥ 0 o x < 0» lo cierra `le_or_gt`; la prueba por casos no
    salía nunca «bien hecha». La razón no comprobada se dice, sin bloquear."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "cierto_biblioteca", certificado=True),
          "p2": Decision("p2", "se_sigue", certificado=True),
          "p3": Decision("p3", "trivial", certificado=True)}
    cert = {"auditoria_completa": True, "composicion_certificada": True}
    prueba, _e, resumen = veredictos(dd, cert, False)
    assert prueba == "bien_hecha" and "El p1 es cierto" in resumen
    # sin composición, la frase dice por qué, y no lista pasos como no decididos
    prueba, _e, resumen = veredictos(dd, {"auditoria_completa": True}, False,
                                     motivo_sin_composicion="la prueba va por inducción")
    assert prueba == "sin_decidir" and "no que juntos den la conclusión" in resumen
    # (lo del enunciado se dice aparte: «Lean no decidió si el enunciado es verdadero»)
    assert "no decidió" not in resumen.replace("no decidió si el enunciado", "")
    # una cita que ya es el paso sigue bloqueando
    assert veredictos(dd, cert, False, citas_sin_hipotesis=("Prop. 1",))[0] == "sin_decidir"


# ═══ el banco de verdad del 21-11-2026 ═════════════════════════════════════════
def test_con_un_convenio_delante_no_se_busca_nada_ni_con_plausible():
    """`plausible` propuso n = 0 para `n - 1 + 1 = n` en ℕ y salió «falso»
    certificado: la guarda estaba solo en la rejilla."""
    from nucleo.revisor.decidir import buscar_contraejemplo
    from nucleo.revisor.formal import Binder, Declaracion

    class Sesion:
        def __init__(self):
            self.pedidos = []

        def comando(self, texto, env=None):
            self.pedidos.append(texto)
            return Respuesta(clase="progresa", env=9)

    s = Sesion()
    d = Declaracion("p1", "paso_p1", [Binder("n", "ℕ", "var")], "n - 1 + 1 = n")
    assert buscar_contraejemplo(s, 1, d) == ({}, "") and s.pedidos == []


def _caso_del_banco(cid):
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    import io as _io
    c = next(x for x in json.load(_io.open("data/banco_revisor_texto_casos.json",
                                           encoding="utf-8")) if x["id"] == cid)
    lect = ll(json.dumps(c["lectura"], ensure_ascii=False))
    return lect, lf(json.dumps(c["formal"], ensure_ascii=False), lect)


def test_un_reparto_en_casos_da_su_resultado_y_se_compone_con_rcases():
    from dataclasses import asdict
    from nucleo.revisor.decidir import Decision, composicion
    from nucleo.revisor.formal import declaracion, pegamento, resultados_de_casos
    lect, f = _caso_del_banco("casos_cuadrado")
    assert resultados_de_casos(lect, f) == {"p1": ("0 ≤ x ^ 2", ["p2", "p4"], ["p3", "p6"])}
    assert "(c_p1_res : 0 ≤ x ^ 2)" in declaracion(lect, f, "p7").firma()
    assert "(c_p1_res : 0 ≤ x ^ 2)" not in declaracion(lect, f, "p3").firma()   # dentro, no
    dd = {}
    for p in lect.pasos:
        ids = ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]
        ids += [p.id] if p.clase in ("afirma", "casos") else []
        for x in ids:
            dd[x] = Decision(x, "se_sigue", "t", declaracion=asdict(declaracion(lect, f, x)))
    dd["pegamento"] = Decision("pegamento", "se_sigue", "t",
                               declaracion=asdict(pegamento(lect, f)))
    texto, motivo = composicion(lect, f, dd)
    assert motivo == "" and "rcases s_p1 with a_p2 | a_p4" in texto
    assert "    · have s_p3 : 0 ≤ x ^ 2 := paso_p3 x a_p2\n      exact s_p3" in texto


def test_detras_de_un_absurdo_cerrado_esta_lo_que_concluye():
    """«Luego n es impar» no tenía delante ¬(n par); el pegamento sí."""
    from nucleo.revisor.formal import declaracion
    lect, f = _caso_del_banco("absurdo_impar")
    assert "(c_p1 : ¬ (Even n))" in declaracion(lect, f, "p6").firma()
    assert "¬ (Even n)" not in declaracion(lect, f, "p5", "maximo").firma()   # dentro, no


def test_los_convenios_se_leen_de_lo_que_lean_elaboro():
    """El equipo rojo: `∀ k ∈ Finset.range 3, … k - 1` (k es ℕ sin decirlo), `x ^ (1/2)`
    (división entera), `zpow`, `Complex.log`, NNReal: el texto no lo ve; Lean, sí."""
    from nucleo.revisor.decidir import riesgos_de_convenio as r
    assert r(["HSub.hSub", "instHSub", "instSubNat", "Nat"]) == ["resta truncada"]
    assert r(["HSub.hSub", "Real.instSub", "Nat", "Monoid.npow"]) == []      # ℝ − y ^ 2
    assert r(["HSub.hSub", "NNReal"]) == ["resta truncada"]
    assert r(["HDiv.hDiv", "instHDiv", "Nat.instDiv"]) == ["división entera"]
    assert r(["HPow.hPow", "DivInvMonoid.Pow"]) == ["valores por convenio"]
    assert r(["Complex.exp", "Complex.log"]) == ["valores por convenio"]
    assert r(["Real.sqrt"]) == ["valores por convenio"]


def test_con_un_convenio_en_lo_elaborado_no_se_busca_contraejemplo():
    from nucleo.revisor.decidir import buscar_contraejemplo
    from nucleo.revisor.formal import Binder, Declaracion
    s = SesionFingida(constantes="[HSub.hSub, instHSub, instSubNat]",
                      negaciones={("paso_p1", "refine ⟨0, ?_⟩")}, meta="⊢ ∃ k, k - 1 + 1 ≠ k")
    d = Declaracion("p1", "paso_p1", [Binder("x", "ℝ", "var")], "∀ k ∈ Finset.range 3, k - 1 + 1 = k")
    assert buscar_contraejemplo(s, 1, d) == ({}, "")
    assert not any("_nle_prueba" in p for p in s.pedidos)


def test_con_la_aritmetica_de_lean_nada_positivo_sale_sin_condicion():
    """«a ≤ b ⇒ (a − b)² = 0» es verdad en ℕ y falso en ℤ; «n² − 2n + 1 = 0» es
    imposible en ℕ y no en ℤ: el revisor no sabe qué quería decir la persona."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True)}
    cert = {"auditoria_completa": True, "composicion_certificada": True}
    prueba, enun, resumen = veredictos(dd, cert, False, riesgos=("resta truncada",))
    assert (prueba, enun) == ("sin_decidir", "verdadero_relativo")
    assert "aritmética de Lean (resta truncada)" in resumen and "0 − 1 = 0" in resumen
    assert veredictos(dd, {"auditoria_completa": True}, True,
                      riesgos=("resta truncada",))[1] != "vacuo"
    # sin aritmética, lo de siempre; con funciones de convenio, una nota y nada más
    assert veredictos(dd, cert, False)[:2] == ("bien_hecha", "verdadero")
    p, e, r = veredictos(dd, cert, False, riesgos=("valores por convenio",))
    assert (p, e) == ("bien_hecha", "verdadero") and "log 0 = 0" in r


def test_la_potencia_entera_se_ve_aunque_lean_la_llame_toZPow():
    """Medido en Lean real: `x ^ (n : ℤ)` da `DivInvMonoid.toZPow`; con «zpow» en
    minúsculas se colaba el contraejemplo x = 0, n = −1."""
    from nucleo.revisor.decidir import riesgos_de_convenio as r
    assert r(["HPow.hPow", "instHPow", "DivInvMonoid.toZPow"]) == ["valores por convenio"]
    assert r(["HDiv.hDiv", "DivInvMonoid.toDiv", "Real.instDivInvMonoid"]) == []  # x / y: el texto


def test_un_paso_con_la_aritmetica_de_lean_lo_dice(monkeypatch, tmp_path):
    """«a ≤ b ⇒ a − b = 0» se sigue en ℕ y no en ℤ: el paso no puede decir «se sigue»
    a secas (el equipo rojo, 21-11-2026)."""
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    class Cliente:
        async def check_code(self, codigo, **k):
            return SimpleNamespace(auditoria_completa=True, axiomas={"paso_p1": ["propext"]},
                                   constantes={"declaraciones": {"paso_p1": {
                                       "enunciado": ["HSub.hSub", "instSubNat"], "prueba": []}}})

    s = SesionFingida(cierra={("paso_p1", "ring")})
    rev = asyncio.run(T.revisar_texto(SimpleNamespace(_initialized=True, _llm=Modelo()),
                                      TEXTO_B, "b.txt", cliente=Cliente(), sesion=s, grabar=False))
    d = rev.decisiones["p1"]
    assert d["convenios"] == ["resta truncada"] and "aritmética de Lean" in d["nota"]


def test_la_induccion_bien_formada_se_reconoce_y_se_compone():
    from dataclasses import asdict
    from nucleo.revisor.decidir import Decision, composicion
    from nucleo.revisor.formal import (declaracion, declaraciones_de_induccion, induccion,
                                       pegamento)
    lect, f = _caso_del_banco("induccion_suma")
    ind = induccion(lect, f)
    assert ind["var"] == "n" and ind["antes"] == ["p1"] and ind["dentro"] == ["p3", "p4"]
    assert ind["paso"].endswith("= (n + 1) * ((n + 1) + 1)")
    assert "(c_p2_res : " in declaracion(lect, f, "p5").firma()        # detrás del bloque
    assert "c_p2_res" not in declaracion(lect, f, "p3", "maximo").firma()   # dentro, no
    b, p = declaraciones_de_induccion(lect, f, ind)
    dd = {q.id: Decision(q.id, "se_sigue", "t", declaracion=asdict(declaracion(lect, f, q.id)))
          for q in lect.pasos if q.clase == "afirma"}
    dd.update({"induccion_base": Decision("induccion_base", "se_sigue", "t", declaracion=asdict(b)),
               "induccion_paso": Decision("induccion_paso", "se_sigue", "t", declaracion=asdict(p)),
               "pegamento": Decision("pegamento", "se_sigue", "t",
                                     declaracion=asdict(pegamento(lect, f)))})
    texto, motivo = composicion(lect, f, dd)
    assert motivo == "" and "    induction n with\n    | zero => exact s_p2_base\n" in texto
    assert "    | succ n a_p2 =>\n      have s_p3" in texto
    assert "      exact induccion_paso n a_p2 s_p3 s_p4" in texto
    # lo que da es universal, con un `n` nuevo: el del teorema queda intacto
    assert ("  have s_p2_res : ∀ n : ℕ, %s := by\n    intro n\n    induction n with"
            % f.conclusion) in texto


# ═══ Haiku de punta a punta (21-11-2026): cómo escribió los casos y la inducción ══
LECTURA_CASOS_HAIKU = {
    "enunciado": {"hipotesis": [{"id": "h1", "dice": "x es real"}], "conclusion": "x² ≥ 0"},
    "pasos": [
        {"id": "p1", "clase": "supone", "subclase": "caso", "afirma": "x ≥ 0", "usa": ["h1"]},
        {"id": "p2", "clase": "afirma", "dentro_de": "p1",
         "afirma": "x² es el producto de dos no negativos", "usa": []},
        {"id": "p3", "clase": "afirma", "dentro_de": "p1", "afirma": "x² ≥ 0", "usa": []},
        {"id": "p4", "clase": "supone", "subclase": "caso", "afirma": "x < 0", "usa": ["h1"]},
        {"id": "p5", "clase": "afirma", "dentro_de": "p4", "afirma": "x² = (−x)(−x)", "usa": []},
        {"id": "p6", "clase": "afirma", "dentro_de": "p4", "afirma": "(−x)(−x) ≥ 0",
         "hechos": ["−x > 0"], "usa": []},
        {"id": "p7", "clase": "casos", "afirma": "x² ≥ 0", "usa": ["p3", "p6"]}]}
FORMAL_CASOS_HAIKU = {
    "variables": [{"nombre": "x", "tipo": "ℝ"}], "hipotesis": [{"id": "h1", "prop": "True"}],
    "conclusion": "x ^ 2 ≥ 0",
    "pasos": [{"id": "p1", "prop": "x ≥ 0"},
              {"id": "p2", "prop": "∃ a b : ℝ, 0 ≤ a ∧ 0 ≤ b ∧ x ^ 2 = a * b"},
              {"id": "p3", "prop": "x ^ 2 ≥ 0"}, {"id": "p4", "prop": "x < 0"},
              {"id": "p5", "prop": "x ^ 2 = (-x) * (-x)"}, {"id": "p6.r1", "prop": "-x > 0"},
              {"id": "p6", "prop": "(-x) * (-x) ≥ 0"}, {"id": "p7", "prop": "x ≥ 0 ∨ x < 0"}]}
LECTURA_INDUCCION_HAIKU = {
    "enunciado": {"hipotesis": [], "conclusion": "2·(0 + 1 + … + n) = n(n + 1)"},
    "pasos": [
        {"id": "p1", "clase": "afirma", "afirma": "Para n = 0 ambos lados valen 0.", "usa": []},
        {"id": "p2", "clase": "supone", "subclase": "induccion",
         "afirma": "Vale para un natural n.", "usa": []},
        {"id": "p3", "clase": "afirma", "dentro_de": "p2",
         "afirma": "2·(0 + … + n + (n + 1)) = n(n + 1) + 2(n + 1).", "usa": []},
        {"id": "p4", "clase": "afirma", "dentro_de": "p2",
         "afirma": "n(n + 1) + 2(n + 1) = (n + 1)(n + 2).", "usa": ["p3"]},
        {"id": "p5", "clase": "afirma", "afirma": "La igualdad vale para todo natural n.",
         "usa": []}]}
FORMAL_INDUCCION_HAIKU = {
    "variables": [{"nombre": "n", "tipo": "ℕ"}], "hipotesis": [],
    "conclusion": "2 * ∑ i ∈ Finset.range (n + 1), i = n * (n + 1)",
    "pasos": [{"id": "p1", "prop": "2 * ∑ i ∈ Finset.range (0 + 1), i = 0 * (0 + 1)"},
              {"id": "p2", "prop": "2 * ∑ i ∈ Finset.range (n + 1), i = n * (n + 1)"},
              {"id": "p3", "prop": "2 * ∑ i ∈ Finset.range (n + 1 + 1), i = n * (n + 1) + 2 * (n + 1)"},
              {"id": "p4", "prop": "n * (n + 1) + 2 * (n + 1) = (n + 1) * (n + 2)"},
              {"id": "p5", "prop": "∀ n : ℕ, 2 * ∑ i ∈ Finset.range (n + 1), i = n * (n + 1)"}]}
#: la grabación 5 (Haiku, 21-11-2026): «todo primo es impar», con «sea p primo»
LECTURA_PRIMOS_HAIKU = {
    "enunciado": {"hipotesis": [], "conclusion": "Todo número primo es impar."},
    "pasos": [
        {"id": "p1", "clase": "sea", "afirma": "p es un número primo", "usa": []},
        {"id": "p2", "clase": "afirma", "afirma": "2 no divide a p", "usa": ["p1"],
         "hechos": ["un primo solo es divisible por 1 y por sí mismo"]},
        {"id": "p3", "clase": "afirma", "afirma": "p es impar", "usa": ["p2"]}]}
FORMAL_PRIMOS_HAIKU = {
    "variables": [], "hipotesis": [], "conclusion": "∀ p : ℕ, Nat.Prime p → Odd p",
    "pasos": [{"id": "p1", "prop": "Nat.Prime p", "nuevas": [{"nombre": "p", "tipo": "ℕ"}]},
              {"id": "p2.r1", "prop": "∀ q : ℕ, Nat.Prime q → ∀ d : ℕ, d ∣ q → d = 1 ∨ d = q"},
              {"id": "p2", "prop": "¬ 2 ∣ p"},
              {"id": "p3", "prop": "Odd p"}]}


def _de_haiku(lectura, formal):
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    lect = ll(json.dumps(lectura, ensure_ascii=False))
    return lect, lf(json.dumps(formal, ensure_ascii=False), lect)


def test_casos_detras_de_sus_bloques_y_que_acaban_distinto_se_componen():
    """Haiku escribió el «casos» DETRÁS de sus casos y el segundo acabó en
    «(−x)(−x) ≥ 0»: el reparto salía «mal formado» y la prueba, sin componer."""
    from dataclasses import asdict
    from nucleo.revisor.decidir import Decision, composicion
    from nucleo.revisor.formal import (declaracion, declaraciones_de_casos, pegamento,
                                       resultados_de_casos)
    lect, f = _de_haiku(LECTURA_CASOS_HAIKU, FORMAL_CASOS_HAIKU)
    assert resultados_de_casos(lect, f) == {"p7": ("x ^ 2 ≥ 0", ["p1", "p4"], ["p3", ""])}
    [c] = declaraciones_de_casos(lect, f)
    assert (c.id, c.nombre, c.prop) == ("cierre:p4", "cierre_p4", "x ^ 2 ≥ 0")
    firma = c.firma()
    for b in ("(a_p4 : x < 0)", "(c_p5 : x ^ 2 = (-x) * (-x))", "(c_p6_r1 : -x > 0)",
              "(c_p6 : (-x) * (-x) ≥ 0)"):
        assert b in firma
    assert "a_p1" not in firma and "c_p3" not in firma          # el caso hermano, no
    assert "c_p7_res" not in declaracion(lect, f, "p7", "maximo").firma()  # ni a sí mismo
    assert "(c_p7_res : x ^ 2 ≥ 0)" in pegamento(lect, f).firma()
    dd = {}
    for p in lect.pasos:
        ids = ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)]
        ids += [p.id] if p.clase in ("afirma", "casos") else []
        for x in ids:
            dd[x] = Decision(x, "se_sigue", "t", declaracion=asdict(declaracion(lect, f, x)))
    dd["cierre:p4"] = Decision("cierre:p4", "se_sigue", "t", declaracion=asdict(c))
    dd["pegamento"] = Decision("pegamento", "se_sigue", "t",
                               declaracion=asdict(pegamento(lect, f)))
    texto, motivo = composicion(lect, f, dd)
    assert motivo == "" and "rcases s_p7 with a_p1 | a_p4" in texto
    assert "      exact s_p3\n" in texto
    assert "      exact cierre_p4 x h1 a_p4 s_p5 s_p6_r1 s_p6\n" in texto
    del dd["cierre:p4"]                     # sin el cierre, no se compone, y se dice
    assert composicion(lect, f, dd) == ("", "el caso p4 no se cerró")


def test_un_casos_sin_casos_detras_no_le_quita_los_suyos_a_otro():
    from nucleo.revisor.formal import resultados_de_casos
    lect, f = _caso_del_banco("casos_cuadrado")
    # justo detrás de los casos del reparto p1, otro «casos» sin casos detrás: los
    # que tiene delante son de p1, y no se los queda
    pasos = [{"id": p.id, "clase": p.clase, "subclase": p.subclase, "afirma": p.afirma,
              "dentro_de": p.dentro_de, "usa": p.usa, "hechos": p.hechos} for p in lect.pasos]
    k7 = [p["id"] for p in pasos].index("p7")
    pasos.insert(k7, {"id": "p8", "clase": "casos", "afirma": "x ≤ 1 o x > 1", "usa": []})
    formal = {"variables": [{"nombre": "x", "tipo": "ℝ"}], "hipotesis": [],
              "conclusion": f.conclusion,
              "pasos": [{"id": k, "prop": v.prop} for k, v in f.pasos.items()]
              + [{"id": "p8", "prop": "x ≤ 1 ∨ 1 < x"}]}
    lect2, f2 = _de_haiku({"enunciado": {"hipotesis": [], "conclusion": "x² ≥ 0"},
                           "pasos": pasos}, formal)
    r = resultados_de_casos(lect2, f2)
    assert r["p1"][1] == ["p2", "p4"] and "p8" not in r


def test_lo_que_da_la_induccion_es_universal_y_sirve_para_todo_n():
    """Haiku cerró con `∀ n : ℕ, C n`; con solo `C n` delante (la del `n` del
    teorema), p5 quedaba sin decidir aunque la base y el paso estaban certificados."""
    from nucleo.revisor.formal import declaracion, induccion, pegamento
    lect, f = _de_haiku(LECTURA_INDUCCION_HAIKU, FORMAL_INDUCCION_HAIKU)
    ind = induccion(lect, f)
    assert ind["universal"] == "∀ n : ℕ, " + f.conclusion
    univ = "(c_p2_res : ∀ n : ℕ, %s)" % f.conclusion
    assert univ in declaracion(lect, f, "p5", "maximo").firma()
    assert univ in declaracion(lect, f, "p5", "citado", ("p2:res",)).firma()
    assert univ in pegamento(lect, f).firma()


def test_las_piezas_de_la_estructura_son_pasos_para_la_auditoria():
    """`exact?` busca en todo el fichero: si usa `induccion_paso` o un cierre,
    la prueba se apoya en lo que dice esa pieza sin citarla."""
    from nucleo.revisor.decidir import es_un_paso
    assert all(es_un_paso(c) for c in ("induccion_base", "induccion_paso", "cierre_p4",
                                       "paso_p1", "pegamento"))
    assert not any(es_un_paso(c) for c in ("cierre_p4._simp_1_1", "Nat.rec", "pegamento_max.proof_1"))


def test_lo_excluido_con_una_pieza_de_la_estructura_no_revienta():
    """`excluidos_delante('induccion_paso')` buscaba ese id entre los pasos: KeyError."""
    from nucleo.revisor.formal import excluidos_delante
    lect, f = _de_haiku(LECTURA_INDUCCION_HAIKU, FORMAL_INDUCCION_HAIKU)
    f.no_tipan = ["p3"]
    assert excluidos_delante(lect, f, "induccion_paso") == ["p3"]
    assert excluidos_delante(lect, f, "cierre:p4") == ["p3"]


def test_el_cierre_de_un_caso_no_se_refuta():
    """Su proposición la eligió el revisor (la conclusión), no la persona."""
    from nucleo.revisor.decidir import decidir_afirmacion
    from nucleo.revisor.formal import declaraciones_de_casos
    lect, f = _de_haiku(LECTURA_CASOS_HAIKU, FORMAL_CASOS_HAIKU)
    [c] = declaraciones_de_casos(lect, f)
    s = SesionFingida(negaciones={("cierre_p4", "")})
    d = decidir_afirmacion(s, 1, lect, f, c.id, c, c, refutar=False)
    assert d.estado == "no_decidido" and "no se buscan contraejemplos" in d.nota
    assert not any("_nle_prueba" in p or "push_neg" in p for p in s.pedidos)


def test_los_nombres_que_liga_un_para_todo():
    from nucleo.revisor.formal import ligadas_por_para_todo as lig
    assert lig("∀ p : ℕ, Nat.Prime p → Odd p") == {"p"}
    assert lig("∀ (x y : ℝ), x + y = y + x") == {"x", "y"}
    assert lig("∀ ε > 0, ∃ δ > 0, δ < ε") == {"ε"}
    assert lig("∀ x ∈ S, 0 ≤ x") == {"x"}
    assert lig("0 < n → ∀ m : ℕ, m + n = n + m") == {"m"}
    # un sumatorio no liga con «para todo»
    assert lig("2 * ∑ i ∈ Finset.range (n + 1), i = n * (n + 1)") == set()
    assert lig("") == set()


def test_el_pegamento_de_un_para_todo_no_se_refuta_desde_un_objeto_concreto():
    """La grabación 5 de Haiku: el pegamento pedía `∀ p, Nat.Prime p → Odd p` desde
    lo que los pasos dicen de UN p, y p = 2 se certificaba como «tus pasos no dan
    la conclusión». La estructura estaba bien; lo falso era «2 no divide a p»."""
    from nucleo.revisor.decidir import decidir_afirmacion
    from nucleo.revisor.formal import pegamento, religadas_en_el_pegamento
    lect, f = _de_haiku(LECTURA_PRIMOS_HAIKU, FORMAL_PRIMOS_HAIKU)
    assert religadas_en_el_pegamento(lect, f) == ["p"]
    pg = pegamento(lect, f)
    s = SesionFingida(negaciones={("pegamento", "")})       # se dejaría refutar
    d = decidir_afirmacion(s, 1, lect, f, "pegamento", pg, pg)
    assert d.estado == "no_decidido" and "para todo p" in d.nota
    assert "no se buscan contraejemplos" in d.nota
    assert not any("_nle_prueba" in p or "push_neg" in p for p in s.pedidos)
    # un «para todo» que la prueba no toma con «sea», ni ensombrece: se refuta como siempre
    for lectura, formal in ((LECTURA_CASOS_HAIKU, FORMAL_CASOS_HAIKU),
                            (LECTURA_INDUCCION_HAIKU, FORMAL_INDUCCION_HAIKU)):
        lect, f = _de_haiku(lectura, formal)
        assert religadas_en_el_pegamento(lect, f) == []


def test_el_enunciado_que_vuelve_a_ligar_su_variable_no_se_refuta():
    from nucleo.revisor.formal import religadas_en_el_enunciado
    lect, f = _de_haiku(LECTURA_PRIMOS_HAIKU, FORMAL_PRIMOS_HAIKU)
    assert religadas_en_el_enunciado(f) == []               # sin variables: nada que perder
    f.variables = [type(v)("p", "ℕ") for v in f.pasos["p1"].nuevas]
    f.hipotesis = [("h1", "2 < p")]
    assert religadas_en_el_enunciado(f) == ["p"]            # «2 < p» no le llega al ∀ p


def test_el_resumen_dice_lo_que_lean_decidio_y_no_lo_llama_no_decidido():
    """27-11-2026: «Lean no decidió 3 de tus 3 pasos (…); lo demás se sigue» sin nada
    más que se siguiera, y «no se sigue de lo que citas», «vacuo» y «no se pudo
    escribir en Lean» entraban en «Lean no decidió» aunque la tabla los nombra."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    todo_sin_decidir = {"p2": Decision("p2", "no_decidido"), "p3": Decision("p3", "no_decidido"),
                        "pegamento": Decision("pegamento", "no_decidido")}
    prueba, _e, r = veredictos(todo_sin_decidir, {"auditoria_completa": True}, False)
    assert prueba == "sin_decidir" and "Lean no decidió 2 de tus 2 pasos" in r
    assert "lo demás se sigue" not in r
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "no_se_sigue_de_lo_citado", certificado=True),
          "p3": Decision("p3", "vacuo", certificado=True),
          "p4": Decision("p4", "no_formalizado"),
          "pegamento": Decision("pegamento", "no_decidido")}
    prueba, _e, r = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "sin_decidir"
    assert "Lean no decidió que tus pasos den la conclusión." in r
    assert "El p2 no se sigue solo de lo que citas" in r
    assert "En p3, lo que tiene delante se contradice" in r
    assert "El p4 no se pudo escribir en Lean" in r
    assert "lo demás se sigue" not in r and "p2, p3" not in r


def test_el_veredicto_cuenta_tus_pasos_y_nombra_las_piezas_de_la_estructura():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "se_sigue", certificado=True),
          "p2": Decision("p2", "se_sigue", certificado=True),
          "pegamento": Decision("pegamento", "se_sigue", certificado=True),
          "cierre:p4": Decision("cierre:p4", "no_decidido")}
    prueba, _e, r = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "sin_decidir"
    assert "Lean no decidió el cierre del caso p4; lo demás se sigue" in r
    dd["cierre:p4"] = Decision("cierre:p4", "se_sigue", certificado=True)
    prueba, _e, r = veredictos(dd, {"auditoria_completa": True,
                                    "composicion_certificada": True}, False)
    assert prueba == "bien_hecha" and "cada uno de tus 2 pasos" in r
    dd["induccion_paso"] = Decision("induccion_paso", "no_se_sigue", certificado=True)
    prueba, _e, r = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "no_se_sigue"
    assert r.startswith("Algo de la estructura no se sigue: el paso de la inducción.")


LECTURA_ABSURDO_HAIKU = {
    "enunciado": {"hipotesis": [{"id": "h1", "dice": "n² es impar"}], "conclusion": "n es impar"},
    "pasos": [
        {"id": "p1", "clase": "supone", "subclase": "absurdo", "afirma": "n es par", "usa": []},
        {"id": "p2", "clase": "obtiene", "dentro_de": "p1",
         "afirma": "n = 2k para algún entero k", "usa": ["p1"]},
        {"id": "p3", "clase": "afirma", "dentro_de": "p1", "afirma": "n² = 4k²", "usa": ["p2"]},
        {"id": "p4", "clase": "afirma", "dentro_de": "p1", "afirma": "n² = 2(2k²)", "usa": ["p3"]},
        {"id": "p5", "clase": "afirma", "dentro_de": "p1", "afirma": "n² es par", "usa": ["p4"]},
        {"id": "p6", "clase": "afirma", "dentro_de": "p1",
         "afirma": "n² es par contradice que n² es impar", "usa": ["h1", "p5"]},
        {"id": "p7", "clase": "afirma", "afirma": "n es impar", "usa": ["p6"]}]}
FORMAL_ABSURDO_HAIKU = {
    "variables": [{"nombre": "n", "tipo": "ℤ"}], "hipotesis": [{"id": "h1", "prop": "Odd (n ^ 2)"}],
    "conclusion": "Odd n",
    "pasos": [{"id": "p1", "prop": "Even n"},
              {"id": "p2", "prop": "∃ k : ℤ, n = 2 * k", "nuevas": [{"nombre": "k", "tipo": "ℤ"}]},
              {"id": "p3", "prop": "n ^ 2 = 4 * k ^ 2"},
              {"id": "p4", "prop": "n ^ 2 = 2 * (2 * k ^ 2)"},
              {"id": "p5", "prop": "Even (n ^ 2)"},
              {"id": "p6", "prop": "¬ (Even (n ^ 2) ∧ Odd (n ^ 2))"},
              {"id": "p7", "prop": "Odd n"}]}


def test_un_objeto_en_nuevas_y_en_el_existencial_se_declara_una_vez():
    """Haiku dio `k` en "nuevas" Y `∃ k : ℤ, n = 2 * k`: `k` se declaraba dos veces y
    p3 («n² = 4k²») tenía delante `∃ k, …`, nunca `n = 2 * k`."""
    from nucleo.revisor.formal import declaracion
    lect, f = _de_haiku(LECTURA_ABSURDO_HAIKU, FORMAL_ABSURDO_HAIKU)
    assert f.pasos["p2"].prop == "n = 2 * k" and [v.nombre for v in f.pasos["p2"].nuevas] == ["k"]
    assert "(o_p2 : n = 2 * k)" in declaracion(lect, f, "p3").firma()
    # con otro nombre en el ∃, no se toca: no se sabe cuál es cuál
    otra = json.loads(json.dumps(FORMAL_ABSURDO_HAIKU))
    otra["pasos"][1]["prop"] = "∃ m : ℤ, n = 2 * m"
    _l, f2 = _de_haiku(LECTURA_ABSURDO_HAIKU, otra)
    assert f2.pasos["p2"].prop == "∃ m : ℤ, n = 2 * m"


def test_un_absurdo_que_no_acaba_en_false_lleva_su_contradiccion():
    """Haiku cerró «eso contradice que n² es impar» con `¬ (Even (n ^ 2) ∧ Odd (n ^ 2))`:
    `exact s_p6` no es `False` y la composición no tipaba."""
    from dataclasses import asdict
    from nucleo.revisor.decidir import Decision, composicion, frase_de_estructura
    from nucleo.revisor.formal import declaracion, declaraciones_de_absurdos, pegamento
    lect, f = _de_haiku(LECTURA_ABSURDO_HAIKU, FORMAL_ABSURDO_HAIKU)
    [c] = declaraciones_de_absurdos(lect, f)
    assert (c.id, c.nombre, c.prop) == ("contradiccion:p1", "contradiccion_p1", "False")
    firma = c.firma()
    for b in ("(a_p1 : Even n)", "(h1 : Odd (n ^ 2))", "(c_p5 : Even (n ^ 2))",
              "(c_p6 : ¬ (Even (n ^ 2) ∧ Odd (n ^ 2)))"):
        assert b in firma
    assert frase_de_estructura(c.id) == "La reducción al absurdo p1 llega a una contradicción"
    # el del banco acaba en `False`: no lleva nada
    assert declaraciones_de_absurdos(*_caso_del_banco("absurdo_impar")) == []
    dd = {}
    for p in lect.pasos:
        if p.clase in ("afirma", "obtiene"):
            d = declaracion(lect, f, p.id)
            if p.clase == "obtiene":
                d.prop = "∃ (k : ℤ), %s" % f.pasos[p.id].prop
            dd[p.id] = Decision(p.id, "se_sigue", "t", declaracion=asdict(d))
    dd["contradiccion:p1"] = Decision(c.id, "se_sigue", "t", declaracion=asdict(c))
    dd["pegamento"] = Decision("pegamento", "se_sigue", "t",
                               declaracion=asdict(pegamento(lect, f)))
    texto, motivo = composicion(lect, f, dd)
    assert motivo == "" and "  have s_p1 : ¬ (Even n) := fun a_p1 => by\n" in texto
    # objetos y supuestos en el orden de la prueba (el supuesto p1 antes que el objeto k
    # de p2, dentro de su bloque: desde el 29-11-2026, un supuesto puede introducir
    # objetos de los que habla un «obtiene» de su bloque), igual en los binders y en los
    # argumentos
    assert "    exact contradiccion_p1 n h1 a_p1 k o_p2 s_p3 s_p4 s_p5 s_p6\n" in texto
    del dd["contradiccion:p1"]
    assert composicion(lect, f, dd) == (
        "", "la reducción al absurdo p1 no llega a una contradicción")


def test_una_cadena_de_igualdades_tiene_su_tactica_y_ninguna_del_first_lleva_try():
    """`ring` no parte `A = B ∧ B = C`. Y en una rama del `first` las líneas van con
    «; »: Lean 4.29 lee `try a; b` como `try (a; b)` (medido en tmp/prueba_try.lean),
    la rama no falla nunca y las de detrás no se prueban. PARTIR lleva `try`: solo
    vale suelta, una táctica por línea, y por eso es «arriesgada»."""
    from nucleo.revisor import decidir as D
    assert D.CADENA in D.LOCALES and "try " not in D.CADENA
    todas = set(D.LOCALES) | set(D.LOGICA) | set(D.VACUIDAD) | set(D.BIBLIOTECA)
    for t in todas - D._ARRIESGADAS:
        assert "try " not in t, t
    assert "try " in D.PARTIR and D.PARTIR in D._ARRIESGADAS
    assert D.es_un_paso("contradiccion_p1") and not D.es_un_paso("contradiccion_p1._simp_1")


# ═══ code-review del 21-11-2026 ═══════════════════════════════════════════════
def test_lo_que_se_arrastra_sale_solo_de_lo_certificado():
    """`propagar` corría con refutaciones de la sesión; si el compilado no confirmaba
    la de p1, p2 quedaba «se sigue de p1, que no se sigue» con p1 ya «no decidido»."""
    from nucleo.revisor.decidir import Decision, propagar
    dd = {"p1": Decision("p1", "no_se_sigue", certificado=False),
          "p2": Decision("p2", "se_sigue", certificado=True,
                         declaracion={"prop": "Even n", "binders": [
                             {"ref": "p1", "rol": "citado", "nombre": "c_p1"}]})}
    propagar(None, dd, solo_certificados=True)
    assert dd["p2"].estado == "se_sigue"
    dd["p1"].certificado = True
    propagar(None, dd, solo_certificados=True)
    assert dd["p2"].estado == "depende_de_falso" and dd["p2"].certificado


def test_se_contradicen_solo_si_el_compilado_lo_confirma():
    """Una declaración que falla en el fichero entra con `sorryAx` y sigue en la lista
    de axiomas: con estar en la lista bastaba para «las hipótesis se contradicen»."""
    from nucleo.revisor import texto as T

    class Modelo:
        def __init__(self):
            self.respuestas = [json.dumps(LECTURA_B), json.dumps(FORMAL_B)]

        async def generate(self, *a, **k):
            return SimpleNamespace(content=self.respuestas.pop(0))

    def cliente(ax):
        class Cliente:
            async def check_code(self, codigo, **k):
                return SimpleNamespace(auditoria_completa=True,
                                       axiomas={"hipotesis_contradictorias": ax},
                                       constantes={"declaraciones": {}})
        return Cliente()

    for ax, vacuo in ((["sorryAx"], False), (["propext"], True)):
        s = SesionFingida(cierra={("hipotesis_contradictorias", "linarith")})
        rev = asyncio.run(T.revisar_texto(SimpleNamespace(_initialized=True, _llm=Modelo()),
                                          TEXTO_B, "b.txt", cliente=cliente(ax), sesion=s,
                                          grabar=False))
        assert (rev.veredicto_enunciado == "vacuo") is vacuo, (ax, rev.veredicto_enunciado)


def test_un_contraejemplo_certificado_manda_aunque_no_se_mirara_todo():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "no_se_sigue", certificado=True),
          "p2": Decision("p2", "no_se_miro")}
    prueba, _e, r = veredictos(dd, {"auditoria_completa": True}, False)
    assert prueba == "no_se_sigue" and r.startswith("Un paso no se sigue: el p1.")
    assert "No se llegó a mirar todo (p2): puede haber más." in r


def test_lo_que_cerro_aesop_no_se_atribuye_a_un_teorema():
    """`aesop` no dice qué usó: pudo usar justo lo que citas, y ningún teorema."""
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import veredictos
    dd = {"p1": Decision("p1", "cierto_biblioteca", tactica="aesop", certificado=True),
          "p2": Decision("p2", "cierto_biblioteca", tactica="exact Nat.le_refl n",
                         certificado=True)}
    _p, _e, r = veredictos(dd, {"auditoria_completa": True}, False)
    assert "El p2 es cierto (lo demuestra un teorema de Mathlib)" in r
    assert ("El p1 es cierto, pero tu razón no se comprobó: Lean lo cerró con una búsqueda "
            "automática (aesop) que no dice qué usó.") in r
    assert "p1, p2" not in r


def test_un_obtiene_se_prueba_con_cada_paso_con_su_existencial():
    """Con `k` suelto, `paso_p2_con_p1 : n = 2 * k` no tipaba y ningún paso solo
    bastaba nunca: la nota decía «con todos juntos, pero con ninguno solo»."""
    from nucleo.revisor.decidir import _decidir_obtiene
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    lect = ll(json.dumps({"enunciado": {"hipotesis": [{"id": "h1", "dice": "n es par"}],
                                        "conclusion": "n es par"},
                          "pasos": [{"id": "p1", "clase": "afirma", "afirma": "n + 0 = n",
                                     "usa": []},
                                    {"id": "p2", "clase": "obtiene", "afirma": "n = 2k",
                                     "usa": ["h1"]}]}))
    f = lf(json.dumps({"variables": [{"nombre": "n", "tipo": "ℤ"}],
                       "hipotesis": [{"id": "h1", "prop": "Even n"}], "conclusion": "Even n",
                       "pasos": [{"id": "p1", "prop": "n + 0 = n"},
                                 {"id": "p2", "prop": "n = 2 * k",
                                  "nuevas": [{"nombre": "k", "tipo": "ℤ"}]}]}), lect)
    s = SesionFingida(cierra={("paso_p2_max", "omega")})
    _decidir_obtiene(s, 1, lect, f, "p2")
    con = [p for p in s.pedidos if "theorem paso_p2_con_p1 " in p]
    assert con and all("∃ (k : ℤ), n = 2 * k" in p for p in con)


def test_pedir_json_no_repite_lo_que_se_cortara_igual():
    """En el tope del proveedor, el mismo pedido se vuelve a cortar: una llamada
    pagada para nada."""
    from nucleo.llm.client import LLMProvider
    from nucleo.revisor.lectura import pedir_json
    nucleo, topes = _modelo_que(SimpleNamespace(content='{"a', stop_reason="max_tokens"),
                                SimpleNamespace(content='{"a": 1}', stop_reason="end_turn"))
    nucleo._llm.config = SimpleNamespace(max_tokens=8192, provider=LLMProvider.DEEPSEEK)
    res = asyncio.run(pedir_json(nucleo, "p", "s", _LectorJSON))
    assert topes == [8192] and "el máximo de este proveedor" in res.error
    assert "en 1 intento)" in res.error


# ═══ el «mismo k» con Haiku (21-11-2026): un obtiene que repite un nombre ══════
LECTURA_MISMO_K_HAIKU = {
    "enunciado": {"hipotesis": [{"id": "h1", "dice": "a es impar"},
                                {"id": "h2", "dice": "b es impar"}],
                  "conclusion": "a + b es par"},
    "pasos": [
        {"id": "p1", "clase": "obtiene", "afirma": "a = 2k + 1 para algún entero k",
         "usa": ["h1"], "hechos": ["a es impar"], "porque": "como a es impar"},
        {"id": "p2", "clase": "obtiene", "afirma": "b = 2k + 1", "usa": ["h2"],
         "hechos": ["b es impar"], "porque": "como b es impar"},
        {"id": "p3", "clase": "afirma", "afirma": "a + b = 2(2k + 1)", "usa": ["p1", "p2"]},
        {"id": "p4", "clase": "afirma", "afirma": "a + b es par", "usa": ["p3"]}]}
FORMAL_MISMO_K_HAIKU = {
    "variables": [{"nombre": "a", "tipo": "ℤ"}, {"nombre": "b", "tipo": "ℤ"}],
    "hipotesis": [{"id": "h1", "prop": "Odd a"}, {"id": "h2", "prop": "Odd b"}],
    "conclusion": "Even (a + b)",
    "pasos": [{"id": "p1.r1", "prop": "Odd a"},
              {"id": "p1", "prop": "a = 2 * k + 1", "nuevas": [{"nombre": "k", "tipo": "ℤ"}]},
              {"id": "p2.r1", "prop": "Odd b"},
              {"id": "p2", "prop": "b = 2 * k + 1", "nuevas": [{"nombre": "k", "tipo": "ℤ"}]},
              {"id": "p3", "prop": "a + b = 2 * (2 * k + 1)"},
              {"id": "p4", "prop": "Even (a + b)"}]}


TEXTO_MISMO_K = ("Si a y b son enteros impares, a + b es par. Prueba: como a es impar, "
                 "a = 2k + 1 para algún entero k. Como b es impar, b = 2k + 1. Entonces "
                 "a + b = 2(2k + 1), que es par.")


def _mismo_k(texto=TEXTO_MISMO_K, lectura=None):
    from nucleo.revisor.formal import normalizar_objetos
    lect, f = _de_haiku(lectura or LECTURA_MISMO_K_HAIKU, FORMAL_MISMO_K_HAIKU)
    normalizar_objetos(f, lect, texto)
    return lect, f


def test_un_obtiene_que_repite_un_nombre_habla_del_mismo_objeto():
    """Haiku puso `k` en "nuevas" de p2 («b = 2k + 1») con `k` ya obtenido en p1: un
    `k` nuevo tapaba al primero, p2 salía «trivial» y el error clásico —el mismo k
    para los dos impares— desaparecía en la formalización. La persona no escribió
    «para algún k»: la letra ya existía, y es la misma."""
    from nucleo.revisor.formal import declaracion
    lect, f = _mismo_k()
    assert [v.nombre for v in f.pasos["p1"].nuevas] == ["k"] and f.pasos["p2"].nuevas == []
    assert any("vuelve a introducir «k»" in a for a in f.avisos)
    firma = declaracion(lect, f, "p3", "maximo").firma()
    assert firma.count("(k : ℤ)") == 1 and "(o_p2 : b = 2 * k + 1)" in firma
    d2 = declaracion(lect, f, "p2", "maximo")
    assert d2.prop == "b = 2 * k + 1" and "(o_p1 : a = 2 * k + 1)" in d2.firma()
    # sin el texto de la persona (al leer la respuesta del modelo), no se toca
    _l, f0 = _de_haiku(LECTURA_MISMO_K_HAIKU, FORMAL_MISMO_K_HAIKU)
    assert [v.nombre for v in f0.pasos["p2"].nuevas] == ["k"]


def test_si_la_persona_lo_introduce_dos_veces_es_otro_objeto():
    """«b = 2k + 1 PARA ALGÚN k» tras haber usado k para a: descuidado, pero no
    confunde nada si luego se usa bien. Leerlo como el mismo k refutaría un paso que
    la persona escribió bien: se deja como objeto nuevo."""
    for otra_vez in ("b = 2k + 1 para algún entero k.", "b = 2k + 1 con k entero.",
                     "b = 2k + 1, donde k es un entero.", "b = 2k + 1 con $k \\in$ algo, k ∈ ℤ."):
        _l, f = _mismo_k(TEXTO_MISMO_K.replace("b = 2k + 1.", otra_vez))
        assert [v.nombre for v in f.pasos["p2"].nuevas] == ["k"], otra_vez
        assert not any("vuelve a introducir" in a for a in f.avisos), otra_vez
    # «para algún entero k ∈ ℤ» es UNA introducción, no dos
    from nucleo.revisor.formal import _veces_que_se_introduce
    assert _veces_que_se_introduce("a = 2k + 1 para algún entero k ∈ ℤ.", "k") == 1
    # y si el paso no nombra la letra (Haiku la cambió), tampoco
    otra = json.loads(json.dumps(LECTURA_MISMO_K_HAIKU))
    otra["pasos"][1]["afirma"] = "b = 2j + 1"
    _l, f = _mismo_k(TEXTO_MISMO_K.replace("b = 2k + 1.", "b = 2j + 1."), otra)
    assert [v.nombre for v in f.pasos["p2"].nuevas] == ["k"]


def test_un_obtiene_sin_objetos_nuevos_se_juzga_como_una_afirmacion():
    from nucleo.revisor.decidir import _decidir_obtiene
    lect, f = _mismo_k()
    d = _decidir_obtiene(SesionFingida(), 1, lect, f, "p2")
    assert d.estado != "objeto" and d.declaracion["prop"] == "b = 2 * k + 1"


def test_un_obtiene_sin_objetos_nuevos_se_compone_con_have():
    from dataclasses import asdict
    from nucleo.revisor.decidir import Decision, composicion
    from nucleo.revisor.formal import declaracion, pegamento
    lect, f = _mismo_k()
    dd = {}
    for p in lect.pasos:
        for x in ["%s.r%d" % (p.id, i) for i in range(1, len(p.hechos) + 1)] + [p.id]:
            d = declaracion(lect, f, x)
            if x == "p1":
                d.prop = "∃ (k : ℤ), a = 2 * k + 1"
            dd[x] = Decision(x, "se_sigue", "t", declaracion=asdict(d))
    dd["pegamento"] = Decision("pegamento", "se_sigue", "t",
                               declaracion=asdict(pegamento(lect, f)))
    texto, motivo = composicion(lect, f, dd)
    assert motivo == "" and "  obtain ⟨k, o_p1⟩ := id (paso_p1 " in texto
    assert "  have o_p2 : b = 2 * k + 1 := paso_p2 " in texto


def test_lo_que_cita_un_obtiene_que_no_se_sigue_se_arrastra():
    """Sin objetos nuevos no hay binder `objeto` que seguir: se mira lo que el paso
    cita («usa»), que es lo que la persona dijo que usaba."""
    from nucleo.revisor.decidir import Decision, propagar
    lect, f = _mismo_k()
    dd = {"p2": Decision("p2", "no_se_sigue", certificado=True),
          "p3": Decision("p3", "se_sigue", certificado=True, declaracion={
              "prop": "a + b = 2 * (2 * k + 1)", "binders": [
                  {"ref": "p2", "rol": "prop_objeto", "nombre": "o_p2"}]}),
          "p4": Decision("p4", "se_sigue", certificado=True, declaracion={
              "prop": "Even (a + b)", "binders": [
                  {"ref": "p2", "rol": "prop_objeto", "nombre": "o_p2"},
                  {"ref": "p3", "rol": "citado", "nombre": "c_p3"}]})}
    propagar(lect, dd, solo_certificados=True)
    assert dd["p3"].estado == "depende_de_falso"           # cita p2
    assert dd["p4"].estado == "depende_de_falso" and "p3" in dd["p4"].nota   # cita p3


# ═══ la vuelta por paso (21-11-2026, a petición del usuario) ═══════════════════
#: lo que Lean diría de un fichero con dos pasos y su composición; las anclas son
#: de verdad: `Nat.Prime` enciende la teoría elemental de números y `Finset.sum`,
#: las sumas finitas. El `_proof_1` es una auxiliar: no siembra, pero se despliega
CRUDO_VUELTA = {
    "completa": True, "lemas": {}, "clases": {}, "modulos": {},
    "declaraciones": {
        "paso_p1": {"clase": "T", "enunciado": ["Nat.Prime"], "prueba": ["paso_p1._proof_1"]},
        "paso_p1._proof_1": {"clase": "T", "enunciado": [], "prueba": ["Finset.sum"]},
        "paso_p2": {"clase": "T", "enunciado": ["Finset.sum"], "prueba": ["sorryAx"]},
        "por_tus_pasos": {"clase": "T", "enunciado": ["Nat.Prime"],
                          "prueba": ["paso_p1", "paso_p2"]}}}


def test_decodificar_por_paso_siembra_solo_desde_su_declaracion():
    from nucleo.graph.codificacion import decodificar
    uno = decodificar(CRUDO_VUELTA, solo=["paso_p1"])
    assert uno["enunciado"] == {"elementary-number-theory": ["Nat.Prime"]}
    assert uno["prueba"] == {"finite-sums": ["Finset.sum"]}       # por su auxiliar
    dos = decodificar(CRUDO_VUELTA, solo=["paso_p2"])
    assert dos["enunciado"] == {"finite-sums": ["Finset.sum"]} and dos["con_sorry"]
    # la composición llega a lo de sus pasos; sin `solo`, lo de siempre
    toda = decodificar(CRUDO_VUELTA, solo=["por_tus_pasos"])
    assert set(toda["enunciado"]) | set(toda["prueba"]) == {"elementary-number-theory",
                                                            "finite-sums"}
    assert decodificar(CRUDO_VUELTA, solo=["no_existe"])["disponible"] is False
    assert decodificar(CRUDO_VUELTA)["declaraciones"] == sorted(
        ["paso_p1", "paso_p2", "por_tus_pasos"])


def test_la_vuelta_pone_los_conceptos_de_cada_paso_certificado():
    from nucleo.revisor.decidir import Decision
    from nucleo.revisor.texto import la_vuelta
    dd = {"p1": Decision("p1", "se_sigue", certificado=True,
                         declaracion={"nombre": "paso_p1"}),
          "p2": Decision("p2", "no_decidido", declaracion={"nombre": "paso_p2"})}
    toda, sub, dibujo = la_vuelta(dd, CRUDO_VUELTA, [])
    assert dd["p1"].conceptos == {"enunciado": {"elementary-number-theory": ["Nat.Prime"]},
                                  "prueba": {"finite-sums": ["Finset.sum"]}}
    assert dd["p2"].conceptos == {}                    # sin certificar, nada
    assert {n["id"] for n in sub["nodos"]} == {"elementary-number-theory", "finite-sums"}
    assert dibujo.startswith("digraph lo_que_lean_uso")
    # con la composición certificada, la prueba entera sale de ella
    toda2, _s, _d = la_vuelta(dd, CRUDO_VUELTA, ["por_tus_pasos"])
    assert toda2["declaraciones"] == ["por_tus_pasos"]
    # sin la lectura entera de Lean, nada (no se inventa)
    assert la_vuelta(dd, dict(CRUDO_VUELTA, completa=False), []) == ({}, None, "")


def test_con_una_cita_fuera_de_la_base_no_se_refuta_nada(monkeypatch):
    """28-11-2026: una cita que no tipa ya no tumba la revisión; se deja fuera.
    Sin ella delante, un contraejemplo de lo que queda no prueba nada: ni de un
    paso ni del enunciado. El control (la misma cita, bien escrita) sí refuta."""
    from nucleo.revisor import decidir as dec, texto as T
    llamadas = []
    original = dec.buscar_contraejemplo

    def espia(*a, **k):
        llamadas.append(a)
        return original(*a, **k)
    monkeypatch.setattr(dec, "buscar_contraejemplo", espia)

    class Sesion(SesionFingida):
        def comando(self, texto, env=None):
            if "B z = B z" in texto:              # solo la cita con la `B` sin declarar
                return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                    "Unknown identifier `B` Note: It is not possible to treat `B`")}])
            return super().comando(texto, env)

    class Cliente:                              # sin él compilaba con Lean de verdad (35 s)
        async def check_code(self, codigo, **k):
            return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={
                "paso_p1": ["propext"], "paso_p2_r1_max_falla": ["propext"],
                "paso_p2": ["sorryAx"], "paso_p3": ["propext"]})

    def revisar(prop_de_la_cita):
        lect, f = _b()
        f.citados.append(("ley_de_B", prop_de_la_cita, "hecho del texto"))
        llamadas.clear()
        rev = asyncio.run(T.revisar_texto(
            SimpleNamespace(_initialized=True), TEXTO_B, "b.txt", lectura=lect, formal=f,
            cliente=Cliente(),
            sesion=Sesion(cierra={("paso_p1", "ring"), ("paso_p2", "simp_all"),
                                  ("paso_p3", "assumption"), ("pegamento", "assumption")},
                          negaciones={("paso_p2_r1_max", "refine ⟨1, ?_⟩")}), grabar=False))
        refutados = [k for k, d in rev.decisiones.items()
                     if d["estado"] in ("no_se_sigue", "no_se_sigue_de_lo_citado")]
        return rev, refutados, len(llamadas)

    rev, refutados, buscadas = revisar("∀ z : ℤ, z = z")          # el control
    assert refutados and buscadas, (rev.resumen, refutados, buscadas)
    rev, refutados, buscadas = revisar("∀ z : ℤ, B z = B z")      # con la `B` sin declarar
    assert rev.veredicto_prueba != "no_se_pudo", rev.resumen
    assert [x[:2] for x in rev.formal["fuera_de_la_base"]] == [["externo", "ley_de_B"]]
    assert refutados == [] and buscadas == 0
    assert rev.veredicto_enunciado != "falso"


class TestSinLoQuePusoElSistema:
    """Lean dice qué USA la prueba que encontró, no qué hace falta: lo que cierra se vuelve a
    intentar con lo del sistema borrado (19-12-2026, `decidir.sin_lo_del_sistema`)."""

    def _caso(self, citados=(), de_mas=()):
        from nucleo.revisor.formal import leer_respuesta as lf
        from nucleo.revisor.lectura import leer_respuesta as ll
        lect = ll(json.dumps({"enunciado": {"hipotesis": [{"id": "h1", "dice": "1 ≤ x"}],
                                            "conclusion": "x ≤ x²"},
                              "pasos": [{"id": "p1", "clase": "afirma", "afirma": "x ≤ x²",
                                         "usa": ["h1"]}]}))
        f = lf(json.dumps({"variables": [{"nombre": "x", "tipo": "ℝ"}],
                           "hipotesis": [{"id": "h1", "prop": "1 ≤ x"}]
                           + [{"id": i, "prop": p} for i, p in de_mas],
                           "conclusion": "x ≤ x ^ 2",
                           "citados": [{"id": i, "prop": p, "fuente": "hecho del texto: " + i}
                                       for i, p in citados],
                           "pasos": [{"id": "p1", "prop": "x ≤ x ^ 2"}]}), lect)
        return lect, f

    def _p1(self, lect, f, tactica="nlinarith", estado="se_sigue"):
        from dataclasses import asdict
        from nucleo.revisor.decidir import Decision
        from nucleo.revisor.formal import declaracion
        return {"p1": Decision("p1", estado, tactica, declaracion=asdict(declaracion(lect, f, "p1")))}

    def test_si_cierra_sin_ello_se_guarda_esa_prueba(self):
        from nucleo.revisor.decidir import sin_lo_del_sistema, tactica_de
        lect, f = self._caso(citados=[("algo", "0 < x")], de_mas=[("h2", "0 < x")])
        dd = self._p1(lect, f)
        antes = dict(dd["p1"].declaracion)
        s = SesionFingida(cierra={("paso_p1", "clear h2 algo\nnlinarith")})
        assert sin_lo_del_sistema(s, 1, lect, f, dd) == ["p1"]
        assert dd["p1"].tactica == "clear h2 algo\nnlinarith"
        assert tactica_de(dd["p1"].tactica) == ("nlinarith", ["h2", "algo"])
        assert dd["p1"].declaracion == antes, "el enunciado del paso no cambia"
        assert len(s.pedidos) == 1, "la táctica con que cerró va la primera"

    def test_si_no_cierra_se_queda_como_estaba(self):
        from nucleo.revisor.decidir import sin_lo_del_sistema
        lect, f = self._caso(citados=[("algo", "0 < x")])
        dd = self._p1(lect, f)
        assert sin_lo_del_sistema(SesionFingida(), 1, lect, f, dd) == []
        assert (dd["p1"].tactica, dd["p1"].estado) == ("nlinarith", "se_sigue")
        assert dd["p1"].sin_ello == "no", "y se dice que se intentó"

    def test_no_se_mira_lo_que_no_hace_falta(self):
        """Sin nada del sistema delante, o si el paso no se seguía sin su hecho de enlace, ni un
        comando; y con el plazo agotado, tampoco."""
        from nucleo.revisor.decidir import sin_lo_del_sistema
        lect, f = self._caso()
        s = SesionFingida()
        assert sin_lo_del_sistema(s, 1, lect, f, self._p1(lect, f)) == [] and not s.pedidos
        lect, f = self._caso(citados=[("algo", "0 < x")])
        assert sin_lo_del_sistema(s, 1, lect, f, self._p1(
            lect, f, estado="se_sigue_con_enlace")) == [] and not s.pedidos
        dd = self._p1(lect, f)
        assert sin_lo_del_sistema(s, 1, lect, f, dd, limite=1) == [] and not s.pedidos
        assert dd["p1"].sin_ello == "tiempo", "lo que no dio tiempo a intentar queda dicho"

    def test_lo_que_cerro_la_biblioteca_se_busca_otra_vez_en_ella(self):
        """Antes no se reintentaba, y la explicación decía que todo sí."""
        from nucleo.revisor.decidir import sin_lo_del_sistema
        lect, f = self._caso(citados=[("algo", "0 < x")])
        dd = self._p1(lect, f, "exact foo h1 algo", "se_sigue_con_lema")
        s = SesionFingida(cierra={("paso_p1", "clear algo\naesop")})
        assert sin_lo_del_sistema(s, 1, lect, f, dd) == ["p1"]
        assert dd["p1"].tactica == "clear algo\naesop" and not dd["p1"].sin_ello
        assert dd["p1"].estado == "cierto_biblioteca", "aesop no dice que usara lo tuyo"
        # un término a la vista que no nombra el hecho no lo usa: ni un comando
        dd, s = self._p1(lect, f, "exact foo h1", "se_sigue_con_lema"), SesionFingida()
        assert sin_lo_del_sistema(s, 1, lect, f, dd) == [] and not s.pedidos
        assert dd["p1"].sin_ello == ""

    def test_una_arriesgada_va_sola_y_no_tumba_a_las_demas(self):
        from nucleo.revisor.decidir import sin_lo_del_sistema
        lect, f = self._caso(citados=[("algo", "0 < x")])
        dd = self._p1(lect, f, "simp_all")
        s = SesionFingida(cierra={("paso_p1", "clear algo\nlinarith")})
        assert sin_lo_del_sistema(s, 1, lect, f, dd) == ["p1"]
        assert "simp_all" in s.pedidos[0] and "first" not in s.pedidos[0]
        assert not any("simp_all" in x for x in s.pedidos[1:])

    def test_repetir_un_hecho_y_seguirse_sin_el_no_es_trivial(self):
        from nucleo.revisor.decidir import sin_lo_del_sistema
        lect, f = self._caso(citados=[("algo", "x ≤ x ^ 2")])
        dd = self._p1(lect, f, "assumption", "trivial")
        s = SesionFingida(cierra={("paso_p1", "clear algo\nnlinarith")})
        assert sin_lo_del_sistema(s, 1, lect, f, dd) == ["p1"] and dd["p1"].estado == "se_sigue"


class TestLaGuardaTermina:

    def test_si_lean_no_dice_quien_choca_no_se_toca_nada(self, monkeypatch):
        """Con topes de tiempo, Lean puede contestar dos cosas: sin culpable, el bucle no
        acababa nunca."""
        from nucleo.revisor import decidir as dec
        lect, f = TestSinLoQuePusoElSistema()._caso(citados=[("algo", "x < 0")])
        monkeypatch.setattr(dec, "_prueba", lambda *a, **k: ("linarith", None))
        monkeypatch.setattr(dec, "sin_ellas", lambda *a, **k: "")
        monkeypatch.setattr(dec, "culpables", lambda *a, **k: [])
        dec.quitar_lo_que_choca(SesionFingida(), 1, lect, f)
        assert [c[0] for c in f.citados] == ["algo"]


class TestLoQueChocaLoPusoElSistema:
    """«Las hipótesis de tu enunciado se contradicen» no puede culpar a la persona de un hecho
    que escribió el sistema."""

    _caso = TestSinLoQuePusoElSistema._caso

    def test_el_hecho_que_choca_se_quita_antes_de_decidir(self):
        from nucleo.revisor.decidir import quitar_lo_que_choca
        lect, f = self._caso(citados=[("bueno", "0 < x"), ("malo", "x < 1")])
        # se contradice con todo y sin «bueno»; sin «malo», no
        s = SesionFingida(cierra={("base_contradictoria", "linarith"),
                                  ("base_contradictoria", "clear bueno\nlinarith")})
        s_malo = s.comando

        def comando(texto, env=None):
            # quitado «malo» de la base, ya no hay contradicción
            return s_malo(texto, env) if "x < 1" in texto or "theorem" not in texto \
                else Respuesta(clase="error", mensajes=[{"severity": "error", "data": "no"}])
        s.comando = comando
        assert quitar_lo_que_choca(s, 1, lect, f) == ["malo"]
        assert [c[0] for c in f.citados] == ["bueno"]
        assert "«x < 1»" in f.avisos[-1] and "No es un fallo de tu prueba" in f.avisos[-1]
        # y no queda el aviso de una cita que ya no está: el de «bueno», sí
        citas = [a for a in f.avisos if a.startswith("El resultado citado")]
        assert len(citas) == 1 and "«bueno»" in citas[0]

    def test_si_se_contradice_lo_de_la_persona_no_se_toca_nada(self):
        from nucleo.revisor.decidir import quitar_lo_que_choca
        lect, f = self._caso(citados=[("bueno", "0 < x")])
        s = SesionFingida(cierra={("base_contradictoria", "linarith"),
                                  ("base_contradictoria", "clear bueno\nlinarith")})
        antes = list(f.avisos)
        assert quitar_lo_que_choca(s, 1, lect, f) == []
        assert len(f.citados) == 1 and f.avisos == antes

    def test_un_paso_con_un_hecho_que_choca_no_sale_vacuo(self):
        from nucleo.revisor.decidir import decidir_afirmacion
        lect, f = self._caso(citados=[("malo", "x < 1")])
        s = SesionFingida(vacuos={("paso_p1_max_vacuo", "linarith")})
        d = decidir_afirmacion(s, 1, lect, f, "p1")
        assert d.estado == "no_decidido" and "el hecho F1, que escribió el sistema" in d.nota
        s = SesionFingida(vacuos={("paso_p1_max_vacuo", "linarith"),
                                  ("paso_p1_max_vacuo", "clear malo\nlinarith")})
        assert decidir_afirmacion(s, 1, lect, f, "p1").estado == "vacuo"


@pytest.mark.parametrize("cambio", [
    {"conclusion": "True := trivial\n#eval 1\ntheorem x : True"},
    {"variables": [{"nombre": "n", "tipo": "ℕ := by_elab do return x"}]},
    {"hipotesis": [{"id": "h1", "prop": "(by run_tac pure ())"}]},
    {"pasos": [{"id": "p1", "prop": "1 = 1 := rfl run_cmd pure ()"}]},
    # abiertas en un trozo y cerradas en otro: lo de en medio sí lo ejecutaría Lean
    {"pasos": [{"id": "p1", "prop": "\" #eval 1"}]}])
def test_lo_que_se_ejecuta_no_llega_a_lean(cambio):
    """28-12-2026. El modelo ha leído un documento que puede ser de otra persona, y Lean corre en
    el ordenador de quien lo sube. Se dice, y no se pide otra vez: ya se leyó."""
    from nucleo.revisor.formal import formalizar
    pedidos = []

    async def generate(prompt, **_k):
        pedidos.append(prompt)
        return SimpleNamespace(content=json.dumps({**FORMAL_B, **cambio}), stop_reason="end_turn")
    nucleo = SimpleNamespace(_initialized=True, _llm=SimpleNamespace(
        generate=generate, config=SimpleNamespace(provider="anthropic", max_tokens=8192, model="m")))
    f = asyncio.run(formalizar(nucleo, _b()[0]))
    assert "código que se ejecuta" in f.error and "no era el JSON" not in f.error
    assert len(pedidos) == 1 and not f.pasos
