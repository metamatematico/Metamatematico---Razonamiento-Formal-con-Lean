# -*- coding: utf-8 -*-
"""De qué depende cada paso, y quién lo puso (19-12-2026, `nucleo/revisor/dependencias.py`).

El usuario: «Al parecer Metamatemático todavía no distingue suficientemente entre verificar
una demostración y verificar una demostración bajo hipótesis introducidas por su propio
proceso de traducción». Un paso que se apoyaba en un hecho que escribió el sistema salía
«✅ Se sigue», igual que uno que sale de lo que escribió la persona.

Aquí no corre Lean: lo que diría de cada prueba se pone a mano sobre los casos del banco
(`data/banco_revisor_hipotesis_casos.json`), que es el que lo comprueba con Lean de verdad.
"""
import asyncio
import io
import json
import pathlib
from dataclasses import asdict
from types import SimpleNamespace

import pytest

from nucleo.revisor import dependencias as dep
from nucleo.revisor import documento as doc
from nucleo.revisor import presentar as pre
from nucleo.revisor.decidir import Decision

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CASOS = {c["id"]: c for c in json.load(io.open(
    RAIZ / "data" / "banco_revisor_hipotesis_casos.json", encoding="utf-8"))}


def _leido(cid):
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    c = CASOS[cid]
    lect = ll(json.dumps(c["lectura"], ensure_ascii=False))
    return lect, lf(json.dumps(c["formal"], ensure_ascii=False), lect)


def _decididas(lect, f, estados=None):
    """Una decisión certificada por paso, con su declaración, y el pegamento."""
    from nucleo.revisor.formal import declaracion, pegamento
    dd = {}
    for p in lect.pasos:
        if p.clase in ("supone", "sea", "obtiene"):
            dd[p.id] = Decision(p.id, "supuesto" if p.clase == "supone" else "objeto")
            if p.clase != "obtiene":
                continue
        dd[p.id] = Decision(p.id, (estados or {}).get(p.id, "se_sigue"), "tauto",
                            declaracion=asdict(declaracion(lect, f, p.id)), certificado=True)
    dd["pegamento"] = Decision("pegamento", "se_sigue", "tauto", certificado=True,
                               declaracion=asdict(pegamento(lect, f)))
    return dd


def _lean(dd, usa, calcula=()):
    """(hipotesis, constantes) como las daría Lean: `usa` = {paso: [nombres]}; `calcula`, los
    pasos cuya prueba trae un teorema que no es de pura lógica."""
    teoremas, decls = {}, {}
    for k, nombres in usa.items():
        bs = [b["nombre"] for b in dd[k].declaracion["binders"]]
        teoremas[dd[k].declaracion["nombre"]] = {
            "sorry": False, "usadas": [(bs.index(n), n) for n in nombres]}
        decls[dd[k].declaracion["nombre"]] = {
            "prueba": ["Even.mul_left"] if k in calcula else ["And.intro"], "enunciado": []}
    return ({"completa": True, "teoremas": teoremas},
            {"completa": True, "declaraciones": decls,
             "lemas": {"Even.mul_left": [], "And.intro": []},
             "modulos": {"Even.mul_left": "Mathlib.Algebra.Group.Even", "And.intro": "Init.Core"}})


def _anotadas(cid, usa, calcula=(), estados=None):
    lect, f = _leido(cid)
    dd = _decididas(lect, f, estados)
    h, c = _lean(dd, usa, calcula)
    dep.anotar(dd, lect, f, h, c)
    return lect, f, dd


class TestQuienPusoCadaCosa:

    def test_un_paso_que_usa_un_hecho_del_sistema_lo_dice(self):
        _l, f, dd = _anotadas("conjetura_como_hecho", {
            "p1": ["h1", "h2", "par_suma"], "pegamento": ["c_p1"]})
        assert dd["p1"].depende == dep.SI_VALE and dd["p1"].del_sistema == {"par_suma": ""}
        assert dd["pegamento"].depende == dep.SI_VALE, "le llega por p1"
        assert dd["pegamento"].del_sistema == {"par_suma": "p1"}
        num = dep.numeros({"citados": f.citados})
        assert dep.etiqueta(asdict(dd["p1"]), num) == (
            "🟡", "Se sigue si vale el hecho F1, que escribió el sistema")
        assert dep.de_que_sale(asdict(dd["p1"]), num) == "Usa h1, h2 y el hecho F1 del sistema"

    def test_un_paso_que_es_el_hecho_no_esta_comprobado(self):
        for cid in ("el_paso_es_el_hecho", "el_paso_es_un_caso_del_hecho"):
            _l, f, dd = _anotadas(cid, {"p1": ["gemelos"], "pegamento": ["c_p1"]})
            assert dd["p1"].depende == dd["pegamento"].depende == dep.NO_COMPROBADO
            icono, rotulo = dep.etiqueta(asdict(dd["p1"]), dep.numeros({"citados": f.citados}))
            assert icono == "⚠️" and rotulo.startswith("No comprobado: el sistema lo tomó como")

    def test_si_la_prueba_calcula_algo_ya_no_es_solo_el_hecho(self):
        """Con un teorema de Mathlib de por medio, Lean sí comprobó algo: «si vale»."""
        _l, _f, dd = _anotadas("el_paso_es_el_hecho", {"p1": ["gemelos"], "pegamento": ["c_p1"]},
                               calcula=("p1",))
        assert dd["p1"].depende == dep.SI_VALE

    def test_llega_por_otro_paso_por_un_absurdo_y_por_un_caso(self):
        _l, _f, dd = _anotadas("dependencia_por_otro_paso", {
            "p1": ["h1", "frondoso_tenso"], "p2": ["c_p1", "lema_1"], "pegamento": ["c_p2"]})
        assert dd["p2"].del_sistema == {"frondoso_tenso": "p1"}
        _l, _f, dd = _anotadas("dependencia_por_un_absurdo", {
            "p2": ["a_p1", "frondoso_tenso"], "p3": ["c_p2", "lema_1"], "p4": ["h1", "c_p3"],
            "p5": ["c_p1"], "pegamento": ["c_p5"]})
        assert [dd[k].depende for k in ("p2", "p3", "p4", "p5", "pegamento")] == [dep.SI_VALE] * 5
        _l, _f, dd = _anotadas("dependencia_por_un_caso", {
            "p1": ["h1"], "p3": ["a_p2", "frondoso_tenso"], "p4": ["c_p3", "lema_1"],
            "p6": ["a_p5", "lema_1"], "p7": ["c_p1_res"], "pegamento": ["c_p7"]})
        assert dd["p1"].depende == dd["p6"].depende == dep.LIMPIO, "ese caso no usa el hecho"
        assert dd["p7"].depende == dep.SI_VALE, "la conclusión sale de los dos casos"

    def test_una_hipotesis_de_mas_tambien_la_puso_el_sistema(self):
        lect, f, dd = _anotadas("hipotesis_de_mas", {
            "p1": ["h1"], "p2": ["c_p1"], "pegamento": ["c_p2"]}, calcula=("p1", "p2"))
        assert dep.hipotesis_de_mas(lect, f) == [("h1", "1 ≤ x")]
        assert dd["p2"].depende == dep.SI_VALE
        assert dep.etiqueta(asdict(dd["p1"]), {})[1] == (
            "Se sigue si vale la hipótesis h1, que puso el sistema")

    def test_lo_que_cita_la_persona_no_es_del_sistema(self):
        _l, _f, dd = _anotadas("control_cita_de_la_persona", {
            "p1": ["h1", "lema_1"], "pegamento": ["c_p1"]})
        assert dd["p1"].depende == dep.LIMPIO and dd["p1"].del_sistema == {}

    def test_un_hecho_que_nadie_usa_no_condiciona_nada(self):
        _l, f, dd = _anotadas("control_hecho_que_nadie_usa", {
            "p1": ["h1"], "p2": ["o_p1"], "p3": ["c_p2"], "pegamento": ["c_p3"]},
            calcula=("p1", "p2", "p3"))
        assert {d.depende for d in dd.values()} == {dep.LIMPIO}
        assert dep.uso_de_los_hechos({"decisiones": {k: asdict(d) for k, d in dd.items()},
                                      "formal": f.a_dict()}) == {}

    def test_si_lean_no_lo_leyo_se_dice_que_no_se_sabe(self):
        lect, f = _leido("conjetura_como_hecho")
        dd = _decididas(lect, f)
        dep.anotar(dd, lect, f, {"completa": False, "teoremas": {}}, None)
        assert dd["p1"].usa is None and dd["p1"].depende == dep.NO_SE_SABE
        assert "no se leyó" in dep.etiqueta(asdict(dd["p1"]), {})[1]

    def test_no_se_cree_una_lectura_de_otra_declaracion(self):
        """El nombre del sitio tiene que ser el del argumento que se montó."""
        lect, f = _leido("conjetura_como_hecho")
        dd = _decididas(lect, f)
        h, c = _lean(dd, {"p1": ["h1"]})
        h["teoremas"]["paso_p1"]["usadas"] = [(1, "otra_cosa")]
        dep.anotar(dd, lect, f, h, c)
        assert dd["p1"].usa is None

    def test_h10_no_sale_de_h1(self):
        from nucleo.revisor.lectura import Hipotesis, Lectura
        lect = Lectura(hipotesis=[Hipotesis("h1", "x")])
        assert dep._la_de_la_lectura("h1b", lect).id == "h1"
        assert dep._la_de_la_lectura("h1_2", lect).id == "h1"
        assert dep._la_de_la_lectura("h10", lect) is None
        # un nombre nuevo no es una parte de h1: lo puso el sistema
        assert dep._la_de_la_lectura("h1_supuesto", lect) is None


def _corta(hips=(), variables=(), abstractos=(), dice=(("h1", "x es frondoso"),), usa=("h1",),
           paso="Tenso x", clase="afirma", nuevas=(), calcula=("p1",), **lectura):
    """Una prueba de un paso, con lo que Lean diría de ella, y su revisión entera."""
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    from nucleo.revisor.texto import dictaminar
    lect = ll(json.dumps({"enunciado": {"hipotesis": [
        x if isinstance(x, dict) else {"id": x[0], "dice": x[1]} for x in dice],
        "conclusion": "x es tenso"}, "pasos": [
            {"id": "p1", "clase": clase, "afirma": "x es tenso", "usa": ["h1"]}]}), **lectura)
    f = lf(json.dumps({
        "abstractos": [{"nombre": "Frondoso", "tipo": "ℝ → Prop"}, {"nombre": "Tenso",
                                                                   "tipo": "ℝ → Prop"}]
        + [{"nombre": n, "tipo": t} for n, t in abstractos],
        "variables": [{"nombre": "x", "tipo": "ℝ"}]
        + [{"nombre": n, "tipo": t} for n, t in variables],
        "hipotesis": [{"id": i, "prop": p} for i, p in hips or [("h1", "Frondoso x")]],
        "conclusion": "Tenso x", "pasos": [{"id": "p1", "prop": paso, "nuevas": [
            {"nombre": n, "tipo": t} for n, t in nuevas]}]}), lect)
    dd = _decididas(lect, f)
    r = dictaminar(_resultado(dd, {"p1": list(usa), "pegamento": ["c_p1"]}, calcula), lect, f, dd)
    return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
            "decisiones": {k: asdict(d) for k, d in dd.items()}}


class TestLoQueSeColaba:
    """Los agujeros que encontró la revisión adversarial del 19-12-2026: cosas que puso el
    sistema y salían «sin nada que pusiera el sistema»."""

    def test_una_hipotesis_con_el_nombre_de_otra(self):
        r = _corta(hips=[("h1", "Frondoso x"), ("h1_extra", "Tenso x")], usa=["h1", "h1_extra"])
        assert r["decisiones"]["p1"]["del_sistema"] == {"h1_extra": ""}
        assert any(x["nombre"] == "h1_extra" and x["clase"] == "de_mas" for x in pre.de_fuera(r))

    def test_una_hipotesis_partida_se_ensena(self):
        r = _corta(hips=[("h1", "Frondoso x"), ("h1b", "0 < x")], usa=["h1", "h1b"])
        assert r["decisiones"]["p1"]["depende"] == dep.LIMPIO
        assert any("h1 quedó en Lean partida en 2 (h1 y h1b)" in x
                   for x in pre.enunciado(r)["avisos"])

    def test_una_proposicion_entre_las_nociones_o_los_objetos(self):
        """`ley : ∀ x, Frondoso x → Tenso x` declarada como noción abstracta, o `aux : Tenso x`
        como variable: Lean solo da proposiciones, y esa no la escribió la persona."""
        for donde, nombre, tipo in (("abstractos", "ley", "∀ x, Frondoso x → Tenso x"),
                                    ("variables", "aux", "Tenso x"),
                                    ("abstractos", "inst_nle_1", "Fact (Tenso x)")):
            r = _corta(**{donde: [(nombre, tipo)]}, usa=["h1", nombre])
            assert r["decisiones"]["p1"]["depende"] == dep.SI_VALE, nombre
            fila = next(x for x in pre.de_fuera(r) if x["nombre"] == nombre)
            assert fila["clase"] == "de_mas" and fila["lean"] == tipo and fila["lo_usan"] == ["p1"]
            assert "Se sigue si vale la hipótesis %s" % nombre in dep.etiqueta(
                r["decisiones"]["p1"])[1]

    def test_salvo_que_pueda_ser_la_que_falta(self):
        """«G finito», escrito como la clase `Finite G` junto a las variables: con una hipótesis
        de la persona sin escribir, no se dice que la inventó el sistema."""
        r = _corta(variables=[("fin", "Fact (0 < x)")], usa=["h1", "fin"],
                   dice=(("h1", "x es frondoso"), ("h2", "x es positivo")))
        assert r["decisiones"]["p1"]["depende"] == dep.LIMPIO
        assert any("h2" in x and "no está en el enunciado" in x
                   for x in pre.enunciado(r)["avisos"])

    def test_una_estructura_supuesta_no_es_una_nocion_que_falte_en_mathlib(self):
        r = _corta(abstractos=[("D", "Type"), ("inst_nle_1", "Group D")])
        de = {x["nombre"]: x for x in pre.de_fuera(r)}
        assert de["inst_nle_1"]["clase"] == "estructura" and "supuso el sistema" in de[
            "inst_nle_1"]["que"]
        assert de["D"]["clase"] == "abstracta" and "Mathlib no la tiene" in de["D"]["dice"]
        assert doc.fila({}, r)["abstractos"] == 3, "D, Frondoso y Tenso"
        from nucleo.revisor.explicacion import explicar_revision
        dicho = json.dumps(explicar_revision(r, {}), ensure_ascii=False)
        assert "el sistema supuso 1 estructura (Group D)" in dicho

    def test_un_existe_que_dice_algo_no_es_dar_nombre(self):
        """«Sea C una cota de |x|» como `∃ C, |x| ≤ C`: cierto por sí solo. Salía «introduce un
        objeto», no contaba, y la prueba salía «bien hecha»."""
        for prop, estado, prueba in (("|x| ≤ C", "se_sigue", "sin_decidir"),
                                     ("C = |x|", "objeto", "bien_hecha")):
            from nucleo.revisor.texto import dictaminar
            lect, f = _leido("control_dar_nombre_no_es_vacio")
            dd = _decididas(lect, f)
            dd["p1"].declaracion["prop"] = "∃ (C : ℝ), " + prop
            r = dictaminar(_resultado(dd, {"p1": [], "p2": ["o_p1"], "pegamento": ["c_p2"]},
                                      calcula=("p2",)), lect, f, dd)
            assert (dd["p1"].estado, r["veredicto_prueba"]) == (estado, prueba), prop

    def test_decide_es_un_calculo(self):
        """`∃ k < 10, k * k = 49` con `decide`: Lean lo calculó. Comprobado con Lean en
        `test_hipotesis_usadas.py`."""
        c = {"completa": True, "declaraciones": {"t": {"prueba": ["of_decide_eq_true"]}},
             "lemas": {"of_decide_eq_true": []}, "modulos": {"of_decide_eq_true": "Init.Prelude"}}
        assert not dep.solo_logica("t", c)

    def test_una_hipotesis_perdida_no_la_tapa_otra_de_mas(self):
        r = _corta(hips=[("h1", "Frondoso x"), ("h3", "0 < x")],
                   dice=(("h1", "x es frondoso"), ("h2", "x es positivo")))
        assert r["formal"]["hipotesis_fuera"] == ["h2"]
        assert _corta()["formal"]["hipotesis_fuera"] == []


class TestLoQueSaleDelDocumento:
    """Un supuesto «del documento» lo decía el modelo, y nadie miraba si el documento lo dice."""
    DOC = "En todo el artículo, x denota un número po-\nsitivo. Los espacios son de Hausdorff."

    def _con(self, cita, contexto=DOC):
        return _corta(hips=[("h1", "Frondoso x"), ("h2", "0 < x")], usa=["h1", "h2"], dice=(
            {"id": "h1", "dice": "x es frondoso"},
            {"id": "h2", "dice": "x > 0", "del_contexto": True, "cita": cita}), contexto=contexto)

    def test_con_su_frase_se_ensena_la_frase(self):
        r = self._con("x denota un número positivo")       # el corte de línea no cuenta
        assert r["decisiones"]["p1"]["depende"] == dep.LIMPIO
        fila = next(x for x in pre.enunciado(r)["filas"] if x["id"] == "h2")
        assert "el resto del documento: «x denota un número positivo»" in fila["tuyo"]
        assert "Del documento se tomó un supuesto general" in r["resumen"]

    def test_con_una_frase_que_no_esta_lo_puso_el_sistema(self):
        r = self._con("x es siempre mayor que cero")
        assert r["decisiones"]["p1"]["del_sistema"] == {"h2": ""}
        assert "Del documento se tomó" not in r["resumen"]
        assert any("pero la frase que da" in x for x in pre.enunciado(r)["avisos"])
        assert doc.fila({}, r)["del_documento"] == []
        # si la persona la corrige en la página, ya es suya
        from nucleo.revisor.lectura import corregida
        pasos = [dict(p, hechos="", usa="h1, h2") for p in r["lectura"]["pasos"]]
        d = corregida(r["lectura"], pasos, [{"id": "h1", "dice": "x es frondoso"},
                                            {"id": "h2", "dice": "x es positivo"}])
        assert d["hipotesis"][1] == {"del_contexto": False, "id": "h2", "dice": "x es positivo"}

    def test_sin_frase_se_dice_que_lo_dice_el_modelo(self):
        r = self._con("")
        assert r["decisiones"]["p1"]["depende"] == dep.LIMPIO
        fila = next(x for x in pre.enunciado(r)["filas"] if x["id"] == "h2")
        assert fila["tuyo"].endswith("(el resto del documento, según el modelo)")


class TestSeSigueDeLoQueNoSeConfirmo:
    """Se juzga cada paso, no lo que lleva delante: que uno se siga de otro que Lean no decidió
    no dice que ese otro valga. Solo lo decía una casilla de la tabla."""

    def _rev(self):
        from nucleo.revisor.texto import dictaminar
        lect, f = _leido("dependencia_por_un_absurdo")
        dd = _decididas(lect, f)
        dd["p2"] = Decision("p2", "no_decidido", declaracion=dd["p2"].declaracion)
        r = dictaminar(_resultado(dd, {"p3": ["c_p2", "lema_1"], "p4": ["h1", "c_p3"],
                                       "p5": ["h1"], "pegamento": ["c_p5"]}), lect, f, dd)
        return {**r, "lectura": lect.a_dict(), "formal": f.a_dict(),
                "decisiones": {k: asdict(d) for k, d in dd.items()}}

    def test_por_si_mismo_o_por_otros(self):
        r = self._rev()
        assert {k: d["sin_confirmar"] for k, d in r["decisiones"].items() if d["certificado"]} == {
            "p3": ["p2"], "p4": ["p2"], "p5": [], "pegamento": []}

    def test_lo_dicen_el_resumen_el_documento_y_la_leyenda(self):
        r = self._rev()
        assert ("De los que se siguen, 2 (p3, p4) salen, directamente o por otros, de algo que "
                "Lean no confirmó (p2): están bien deducidos, pero eso queda por comprobar."
                ) in pre.frases_del_resumen(r)
        assert any(x.startswith("De ellos, 2 salen de algo que Lean no confirmó")
                   for x in doc.frases(doc.resumen([({"titulo": "Lema"}, r)])))
        assert pre.SE_JUZGA_EL_PASO in pre.leyenda(r)

    def test_una_prueba_entera_confirmada_no_lo_dice(self):
        r = _corta()
        assert r["veredicto_prueba"] == "bien_hecha" and "no confirmó" not in r["resumen"]
        assert pre.SE_JUZGA_EL_PASO not in pre.leyenda(r)


class TestLaCitaQueNadieHizo:

    @pytest.mark.parametrize("fuente,texto,dice", [
        ("Teorema 4.4", "X es alto por ser tenso", False),
        ("Teorema 4.4", "by Theorem 4.4, X is tall", True),
        ("Lema 2.2 de [32]", "see [32, Lemma 2.2]", True),
        ("[12, Thm. 3]", "as shown in [12]", True),
        ("Teorema A", "Theorem A gives it", True),
        ("Teorema A", "this is a theorem. A set is open", False),
        ("Teorema 2.1", "por el teorema anterior", None),
        ("teorema chino del resto", "por un resultado conocido", None),
        ("Teorema 4.4", "", None)])
    def test_la_nombra(self, fuente, texto, dice):
        from nucleo.revisor.enlace import la_nombra
        assert la_nombra(fuente, texto) is dice

    def test_una_cita_que_el_texto_no_nombra_es_del_sistema(self):
        from nucleo.revisor.enlace import citas_que_el_texto_no_nombra, es_hecho
        _l, f = _leido("cita_que_el_texto_no_nombra")
        assert not es_hecho(f.citados[0][0], f.citados[0][2])
        assert citas_que_el_texto_no_nombra(f, CASOS["cita_que_el_texto_no_nombra"]["texto"]) == [
            "teo_44"]
        assert es_hecho(f.citados[0][0], f.citados[0][2])
        assert "Teorema 4.4, que tu texto no nombra" in f.citados[0][2]
        # dos veces no la estropea: al releer una revisión pasa por aquí otra vez
        assert citas_que_el_texto_no_nombra(f, "nada") == []


def _resultado(dd, usa, calcula=(), directo=False):
    """Un `LeanResult` de mentira: todo compila y sin axiomas de más. Los pasos, juntos, solo si
    están todos: con uno sin cerrar el teorema compuesto no se llega a escribir."""
    h, c = _lean(dd, usa, calcula)
    nombres = [d.declaracion["nombre"] for d in dd.values() if d.declaracion and d.certificado]
    enteros = all(d.certificado for d in dd.values() if d.declaracion)
    return SimpleNamespace(
        axiomas={n: ["propext"] for n in nombres + (["por_tus_pasos"] if enteros else [])
                 + (["enunciado_directo"] if directo else [])},
        auditoria_completa=True, hipotesis=h, constantes=c)


def _sin_negar(monkeypatch, cid):
    """El mismo caso sin el «que no depende de n» del texto."""
    monkeypatch.setitem(CASOS, cid, json.loads(json.dumps(
        CASOS[cid], ensure_ascii=False).replace(" que no depende de n", "")))


def _dictada(cid, usa, calcula=(), estados=None):
    from nucleo.revisor.enlace import citas_que_el_texto_no_nombra
    from nucleo.revisor.texto import dictaminar
    lect, f = _leido(cid)
    citas_que_el_texto_no_nombra(f, CASOS[cid]["texto"])
    dd = _decididas(lect, f, estados)
    dicho = dictaminar(_resultado(dd, usa, calcula), lect, f, dd)
    return {**dicho, "lectura": lect.a_dict(), "formal": f.a_dict(),
            "decisiones": {k: asdict(d) for k, d in dd.items()}, "fichero": "-- x"}


class TestLosVeredictos:

    def test_bien_hecha_solo_si_vale_el_hecho_y_lo_nombra(self):
        r = _dictada("conjetura_como_hecho", {"p1": ["h1", "h2", "par_suma"], "pegamento": ["c_p1"]})
        assert r["veredicto_prueba"] == "bien_hecha"
        assert r["veredicto_enunciado"] == "verdadero_relativo"
        assert "si vale el hecho F1, que escribió el sistema" in r["resumen"]
        from nucleo.revisor.informe import titulo_de_la_prueba
        assert titulo_de_la_prueba(r) == (
            "La prueba se sigue, si vale el hecho que escribió el sistema", "ambar")

    def test_si_el_paso_es_el_hecho_ni_bien_hecha_ni_verdadero(self):
        r = _dictada("el_paso_es_el_hecho", {"p1": ["gemelos"], "pegamento": ["c_p1"]})
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "no_decidido")
        assert "El paso p1 no está comprobado" in r["resumen"]
        assert ("Lean no decidió si el enunciado es verdadero: lo que dice su conclusión lo dice "
                "ya un hecho que escribió el sistema (F1)") in r["resumen"]
        assert "Si el enunciado es verdadero" not in r["resumen"], "se leía como una condición"
        # y en la fila no se dice «certificado» de lo que no se comprobó
        p1 = next(x for x in pre.pasos(r) if x["id"] == "p1")
        assert p1["icono"] == "⚠️" and "certificado" not in p1["dicho"]

    def test_un_hecho_que_nadie_usa_no_quita_el_verde(self):
        r = _dictada("control_hecho_que_nadie_usa", {
            "p1": ["h1"], "p2": ["o_p1"], "p3": ["c_p2"], "pegamento": ["c_p3"]},
            calcula=("p1", "p2", "p3"))
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("bien_hecha", "verdadero")
        from nucleo.revisor.informe import titulo_de_la_prueba
        assert titulo_de_la_prueba(r) == ("La prueba está bien hecha", "verde")
        assert [x["lo_usan"] for x in pre.de_fuera(r)] == [[]]
        assert "no hace falta comprobarlo" in pre.quien_lo_usa(pre.de_fuera(r)[0])

    def test_el_enunciado_se_ensena_y_avisa_de_la_hipotesis_de_mas(self):
        r = _dictada("hipotesis_de_mas", {"p1": ["h1"], "p2": ["c_p1"], "pegamento": ["c_p2"]},
                     calcula=("p1", "p2"))
        assert "si vale la hipótesis h1, que puso el sistema" in r["resumen"]
        # no es «un hecho que el texto da por sabido»: la añadió el sistema
        assert "de la hipótesis h1, que tu enunciado no trae y puso el sistema" in r["resumen"]
        assert "un hecho" not in r["resumen"] and "F1" not in r["resumen"]
        lado = pre.enunciado(r)
        h1 = next(x for x in lado["filas"] if x["id"] == "h1")
        assert h1["lean"] == "1 ≤ x" and h1["tuyo"] == "" and "la puso el sistema" in h1["aviso"]
        assert len(lado["avisos"]) == 1 and "La usa p1" in lado["avisos"][0]
        assert [x["id"] for x in lado["filas"]] == ["objetos", "h1", "conclusión"]

    def test_los_recuentos_van_separados(self):
        r = _dictada("dependencia_por_otro_paso", {
            "p1": ["h1", "frondoso_tenso"], "p2": ["c_p1", "lema_1"], "pegamento": ["c_p2"]})
        f = doc.fila({"titulo": "Lema"}, r)
        assert f["se_siguen"] == 2 and doc.en_palabras(f) == (
            "2 de 2 (solo si valen hechos del sistema)")
        assert "solo si valen hechos que escribió el sistema (p1 y p2)" in r["resumen"]
        g = doc.fila({"titulo": "Teorema"}, _dictada(
            "el_paso_es_el_hecho", {"p1": ["gemelos"], "pegamento": ["c_p1"]}))
        assert g["se_siguen"] == 0 and doc.en_palabras(g) == "0 de 1; 1, sin comprobar"

    def test_una_frase_por_linea(self):
        r = _dictada("conjetura_como_hecho", {"p1": ["h1", "h2", "par_suma"], "pegamento": ["c_p1"]})
        frases = pre.frases_del_resumen(r)
        assert len(frases) > 1 and all(x.endswith(".") for x in frases)
        # las grabadas antes traen un párrafo: sale entero, en una
        assert pre.frases_del_resumen({"resumen": "Una cosa. Y otra."}) == ["Una cosa. Y otra."]


class TestElHechoQueYaDiceElPaso:
    """20-12-2026: un hecho que el sistema escribió para LOS MISMOS objetos del paso, con lo de
    delante como premisas («Even n → Even (n ^ 2)»), es el paso dicho otra vez, y salía «🟡 Se
    sigue si vale F1 (certificado)»: 69 de los 275 «si vale» de 101 revisiones. Una ley general
    aplicada a ellos (`∀ m, …`) sigue siendo «si vale», como `conjetura_como_hecho`."""
    USA = {"p1": ["h1", "par_cuadrado"], "pegamento": ["c_p1"]}

    @staticmethod
    def _directo(prop_del_hecho: str) -> tuple:
        """`del_enunciado` por la prueba DIRECTA, que usa h1 y el hecho."""
        from nucleo.revisor.formal import Formal, enunciado
        from nucleo.revisor.lectura import Lectura
        f = Formal.de_dict({"variables": [{"nombre": "n", "tipo": "ℤ"}],
                            "hipotesis": [["h1", "Even n"]], "conclusion": "Even (n ^ 2)",
                            "citados": [["par_cuadrado", prop_del_hecho,
                                         "hecho del texto: si n es par, n² es par"]]})
        lect = Lectura.de_dict({"hipotesis": [{"id": "h1", "dice": "n es par"}],
                                "conclusion": "n² es par", "pasos": []})
        nombres = [asdict(b)["nombre"] for b in enunciado(f).binders]
        teoremas = {"enunciado_directo": {"usadas": [[nombres.index("h1"), "h1"],
                                                     [nombres.index("par_cuadrado"),
                                                      "par_cuadrado"]]}}
        constantes = {"completa": True, "lemas": {}, "modulos": {},
                      "declaraciones": {"enunciado_directo": {"prueba": []}}}
        return dep.del_enunciado({}, {"enunciado_directo_certificado": True}, lect, f,
                                 {"completa": True, "teoremas": teoremas}, constantes)

    def test_la_prueba_directa_tampoco_comprueba_lo_que_el_hecho_ya_dice(self):
        """El banco lo cazó (V12): la prueba directa usa h1 Y el hecho, así que «todo lo que
        usa lo puso el sistema» no saltaba, y salía «verdadero si vale F1» de «n² es par»."""
        assert self._directo("Even n → Even (n ^ 2)") == (["par_cuadrado"], False)
        # una ley general aplicada a n sí deja el enunciado «verdadero si vale» esa ley
        assert self._directo("∀ m : ℤ, Even m → Even (m ^ 2)") == (["par_cuadrado"], True)

    def test_el_hecho_para_el_mismo_n_no_esta_comprobado(self):
        _l, f, dd = _anotadas("el_hecho_dice_el_paso", self.USA)
        assert dd["p1"].depende == dep.NO_COMPROBADO and dd["p1"].lo_afirma == ["par_cuadrado"]
        assert dd["pegamento"].depende == dep.NO_COMPROBADO, "la conclusión solo repite p1"
        num = dep.numeros({"citados": f.citados})
        assert dep.etiqueta(asdict(dd["p1"]), num) == (
            "⚠️", "No comprobado: lo afirma el hecho F1, que escribió el sistema")
        frase = dep.frase_sin_comprobar(["p1"], {k: asdict(d) for k, d in dd.items()}, num)
        assert frase.startswith("El paso p1 no está comprobado: lo que afirma ya lo dice el hecho "
                                "F1, que escribió el sistema")
        assert "Lean solo comprobó que lo de delante encaja en él" in frase

    def test_una_ley_general_aplicada_sigue_siendo_si_vale(self):
        _l, _f, dd = _anotadas("control_ley_general_aplicada", self.USA)
        assert dd["p1"].depende == dep.SI_VALE and dd["p1"].lo_afirma == []

    def test_si_la_prueba_calcula_algo_es_si_vale(self):
        _l, _f, dd = _anotadas("el_hecho_dice_el_paso", self.USA, calcula=("p1",))
        assert dd["p1"].depende == dep.SI_VALE

    def test_los_veredictos(self):
        r = _dictada("el_hecho_dice_el_paso", self.USA)
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "no_decidido")
        assert "ya lo dice el hecho F1" in r["resumen"]
        p1 = next(x for x in pre.pasos(r) if x["id"] == "p1")
        assert p1["icono"] == "⚠️" and "certificado" not in p1["dicho"]
        r = _dictada("control_ley_general_aplicada", self.USA)
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("bien_hecha",
                                                                     "verdadero_relativo")

    @pytest.mark.parametrize("hecho, paso, dice", [
        ("Even n → Even (n ^ 2)", "Even (n ^ 2)", True),
        ("∀ m : ℤ, Even m → Even (m ^ 2)", "Even (n ^ 2)", False),
        ("∀ m : ℤ, Even m → Even (m ^ 2)", "Even (m ^ 2)", False),    # m ligada: ley general
        ("∀ ε > 0, 0 < ε → 0 < x", "0 < x", True),     # el ∀ no liga nada de lo que queda
        ("Even n → Even (n ^ 2) ∧ 0 ≤ n ^ 2", "0 ≤ n ^ 2", True),
        ("Even n → Even (n ^ 2) ∨ 0 ≤ n ^ 2", "0 ≤ n ^ 2", False),
        ("(Even n ∧ 0 < n) → Even (n ^ 2)", "Even (n ^ 2)", True),
        ("Even n ∧ 0 < n → Even (n ^ 2)", "0 < n", False),     # ∧ ata más que →: es premisa
        ("∀ (S' : Finset ℕ), S ⊆ S' → S.card ≤ S'.card", "S.card ≤ S'.card", False),
        ("∃ k, n = 2 * k", "n = 2 * k", False),
        ("Even n ↔ Even (n ^ 2)", "Even (n ^ 2)", False),
        ("Even n → (Even (n ^ 2))", "Even (n ^ 2)", True),
    ])
    def test_la_forma(self, hecho, paso, dice):
        assert dep.dice_ya(hecho, paso) == dice


class TestLaTraduccionVacia:
    """`∃ C, x ^ n ≤ C` vale para cualquier número: Lean lo cierra sin usar nada. Lo que decía
    el paso se perdió al pasarlo, y salía como lo mejor, «✅ Se sigue»."""

    def test_un_paso_vacio_no_esta_comprobado(self):
        r = _dictada("paso_que_quedo_vacio", {"p1": [], "p2": ["h1"], "pegamento": ["c_p2"]},
                     calcula=("p2",))
        p1, p2 = r["decisiones"]["p1"], r["decisiones"]["p2"]
        assert (p1["depende"], p2["depende"]) == (dep.VACIO, dep.LIMPIO)
        assert dep.etiqueta(p1)[1] == "No comprobado: quedó vacío al pasarlo a Lean"
        assert r["veredicto_prueba"] == "sin_decidir", "un paso que nadie comprobó no es «bien hecha»"
        assert "El paso p1 quedó vacío al pasarlo a Lean" in r["resumen"]
        fila = next(x for x in pre.pasos(r) if x["id"] == "p1")
        assert fila["icono"] == "⚠️" and "certificado" not in fila["dicho"]
        assert "cierto por sí solo" in fila["por_que"]
        f = doc.fila({"titulo": "Lema"}, r)
        assert f["se_siguen"] == 1 and doc.en_palabras(f) == "1 de 2; 1, sin comprobar"
        res = doc.resumen([({"titulo": "Lema"}, r)])
        assert any(x.startswith("1 paso quedó vacío") for x in doc.frases(res))
        assert any("p1 quedó vacío" in x for _t, x in doc.para_revisar(res))

    @pytest.mark.parametrize("niega", [False, True])
    def test_una_conclusion_vacia_no_es_verdadera(self, niega, monkeypatch):
        if not niega:
            _sin_negar(monkeypatch, "conclusion_que_quedo_vacia")
        r = _dictada("conclusion_que_quedo_vacia", {"p1": [], "pegamento": ["c_p1"]})
        assert (r["veredicto_prueba"], r["veredicto_enunciado"]) == ("sin_decidir", "no_decidido")
        assert r["decisiones"]["pegamento"]["depende"] == dep.VACIO, (
            "solo se apoya en un paso vacío: está igual de vacía")
        # si el texto dice «C no depende de n», la causa y no el síntoma
        assert ("dice menos que el tuyo. Tu enunciado dice que no depende de n" if niega else
                "su conclusión quedó vacía") in r["resumen"]
        por_que = next(x for x in pre.pasos(r) if x["id"] == "p1")["por_que"]
        assert "cierto por sí solo" in por_que and ("puede depender" in por_que) is niega

    def test_ni_por_la_prueba_directa(self):
        from nucleo.revisor.texto import dictaminar
        lect, f = _leido("conclusion_que_quedo_vacia")
        dd = _decididas(lect, f)
        res = _resultado(dd, {"p1": [], "pegamento": ["c_p1"]}, directo=True)
        res.hipotesis["teoremas"]["enunciado_directo"] = {"sorry": False, "usadas": []}
        res.constantes["declaraciones"]["enunciado_directo"] = {"prueba": ["le_refl"], "enunciado": []}
        res.constantes["lemas"]["le_refl"] = []
        res.constantes["modulos"]["le_refl"] = "Mathlib.Order.Defs.PartialOrder"
        assert dictaminar(res, lect, f, dd)["veredicto_enunciado"] == "no_decidido"

    @pytest.mark.parametrize("niega,clase", [(False, dep.LIMPIO), (True, dep.MAS_DEBIL)])
    def test_si_lean_uso_un_teorema_no_es_vacio(self, niega, clase, monkeypatch):
        """`0 ≤ (n : ℝ)` también se cierra sin usar nada de delante, pero con un teorema de
        Mathlib: eso sí lo comprobó Lean. Y `∃ …` con algo de delante, igual. Si además el texto
        dice que no depende de n, lo que Lean comprobó es menos que eso."""
        if not niega:
            _sin_negar(monkeypatch, "paso_que_quedo_vacio")
        u = {"p1": [], "p2": ["h1"], "pegamento": ["c_p2"]}
        assert _dictada("paso_que_quedo_vacio", u, calcula=("p1", "p2"))[
            "decisiones"]["p1"]["depende"] == clase
        u["p1"] = ["h1"]
        assert _dictada("paso_que_quedo_vacio", u, calcula=("p2",))[
            "decisiones"]["p1"]["depende"] == clase

    def test_cierto_por_pura_logica_no_es_vacio(self):
        r = _dictada("control_cierto_por_pura_logica", {"p1": [], "p2": [], "pegamento": ["c_p2"]},
                     calcula=("p2",))
        assert {d["depende"] for d in r["decisiones"].values()} == {dep.LIMPIO}
        assert r["veredicto_prueba"] == "bien_hecha"

    def test_dar_nombre_a_un_objeto_no_se_juzga(self):
        from nucleo.revisor.texto import dictaminar
        lect, f = _leido("control_dar_nombre_no_es_vacio")
        dd = _decididas(lect, f)
        dd["p1"].declaracion["prop"] = "∃ (m : ℕ), m = n + 1"     # como lo monta `_decidir_obtiene`
        r = dictaminar(_resultado(dd, {"p1": [], "p2": ["o_p1"], "pegamento": ["c_p2"]},
                                  calcula=("p2",)), lect, f, dd)
        assert dd["p1"].estado == "objeto" and "darle nombre" in dd["p1"].nota
        assert r["veredicto_prueba"] == "bien_hecha" and dd["p2"].depende == dep.LIMPIO

    @pytest.mark.parametrize("prop,vacia", [
        ("∃ C : ℝ, x ≤ C", True), ("∀ t : ℝ, 0 < t → t < 1 → ∃ d : ℝ, d ≤ W t", True),
        ("∀ v ∈ V, ∀ u ∈ V, v ≠ u → True", True), ("∃ I : ℕ, P X = P X", True),
        ("f ∘ g = f ∘ g", True), ("(∃ a, a = b) ∧ True", True), ("A → ∃ x, P x → Q x", True),
        ("x = 0 ∨ x ≠ 0", False), ("n ^ 2 + n = n * (n + 1)", False), ("a ≤ b", False),
        ("(∀ x, P x) → Q", False), ("¬ ∃ x, P x → Q", False), ("(∃ a, P a) ∧ x ≤ 3", False),
        ("(∃ v, S = {v}) ∨ ¬ ∃ v, S = {v}", False), ("", False)])
    def test_la_forma(self, prop, vacia):
        from nucleo.revisor.formal import forma_vacia
        assert forma_vacia(prop) is vacia


class TestReleer:
    """Una revisión de antes se lee otra vez solo con Lean: ni modelo, ni API."""

    def _vieja(self):
        from nucleo.revisor.formal import pegamento  # noqa: F401  (lo usa `_decididas`)
        lect, f = _leido("conjetura_como_hecho")
        dd = _decididas(lect, f)
        dec = {}
        for k, d in dd.items():
            x = asdict(d)
            for c in ("usa", "del_sistema", "depende", "sin_ello", "sin_confirmar"):
                x.pop(c)                                    # como se grababan antes
            dec[k] = x
        return {"veredicto_prueba": "bien_hecha", "veredicto_enunciado": "verdadero_relativo",
                "resumen": "El enunciado es verdadero si lo son los hechos que unen los pasos.",
                "lectura": lect.a_dict(), "formal": f.a_dict(), "decisiones": dec,
                "fichero": "theorem paso_p1 : True := trivial", "gasto": [{"dolares": 0.01}]}, dd

    def test_dice_de_que_depende_sin_tocar_lo_demas(self):
        from nucleo.revisor.texto import por_leer, releer
        vieja, dd = self._vieja()
        assert por_leer(vieja)
        pedidos = []

        class Cliente:
            async def check_code(self, codigo, **kw):
                pedidos.append((codigo, kw))
                return _resultado(dd, {"p1": ["h1", "h2", "par_suma"], "pegamento": ["c_p1"]})
        nueva = asyncio.run(releer(vieja, "texto", "x", cliente=Cliente(), grabar=False,
                                   de="07-12-2026")).a_dict()
        assert pedidos == [(vieja["fichero"], {"exigir_teorema": True, "fiel": True,
                                               "hipotesis": True})], "el mismo fichero, una vez"
        assert nueva["decisiones"]["p1"]["depende"] == dep.SI_VALE
        assert "F1" in nueva["resumen"] and nueva["releida_de"] == "07-12-2026"
        assert nueva["gasto"] == vieja["gasto"], "leerla otra vez no gasta API"
        assert not por_leer(nueva)

    def test_si_lean_no_termina_se_queda_la_de_antes(self):
        from nucleo.revisor.texto import releer
        vieja, dd = self._vieja()

        class Cliente:
            async def check_code(self, codigo, **kw):
                r = _resultado(dd, {})
                r.auditoria_completa = False
                return r
        assert asyncio.run(releer(vieja, cliente=Cliente(), grabar=False)) is None
        assert asyncio.run(releer({"decisiones": {}}, cliente=Cliente(), grabar=False)) is None

        class SinLoQueSePide:
            async def check_code(self, codigo, **kw):
                r = _resultado(dd, {})
                r.hipotesis = {"completa": False, "teoremas": {}}
                return r
        assert asyncio.run(releer(vieja, cliente=SinLoQueSePide(), grabar=False)) is None, (
            "sin la lectura que se vino a buscar, el botón volvería a salir sobre otra igual")

    def test_la_de_antes_dice_que_no_se_leyo(self):
        """Sin leerla, no se puede decir que no dependa: se dice que no se sabe."""
        vieja, _dd = self._vieja()
        p1 = next(x for x in pre.pasos(vieja) if x["id"] == "p1")
        assert "no se leyó" in p1["rotulo"] and p1["sale_de"] == ""
        assert pre.quien_lo_usa(pre.de_fuera(vieja)[0]) == "no se leyó"
        assert doc.fila({}, vieja)["usados"] is None


class TestElEnunciadoSeCorrigeAntesDeLean:
    """Lo que se demuestra es lo que se leyó: si falta una hipótesis, «verdadero» es de otro
    enunciado. La página lo enseña y deja corregirlo antes de mandarlo a Lean."""

    LECT = {"hipotesis": [{"id": "h1", "dice": "Ω abierto", "del_contexto": False},
                          {"id": "h2", "dice": "todo es finito", "del_contexto": True}],
            "conclusion": "f es constante",
            "pasos": [{"id": "p1", "clase": "afirma", "afirma": "x", "subclase": "",
                       "dentro_de": "", "porque": "", "hechos": [], "usa": ["h1", "h2"]}]}
    FILA = {"id": "p1", "clase": "afirma", "dentro_de": "", "afirma": "x", "porque": "",
            "hechos": "", "usa": "h1, h2"}

    def _corregida(self, hips, concl="f es constante"):
        from nucleo.revisor.lectura import corregida
        return corregida(self.LECT, [dict(self.FILA)], hips, concl)

    def test_se_anade_se_cambia_y_se_quita(self):
        d = self._corregida([{"id": "h1", "dice": "Ω abierto y conexo"}, {"id": "h2", "dice": ""},
                             {"id": None, "dice": "f holomorfa"}, {"id": None, "dice": None}])
        assert [(h["id"], h["dice"], h["del_contexto"]) for h in d["hipotesis"]] == [
            ("h1", "Ω abierto y conexo", False), ("h3", "f holomorfa", False)]
        assert d["pasos"][0]["usa"] == ["h1"], "nadie usa una hipótesis que ya no está"
        assert self.LECT["hipotesis"][1]["dice"] == "todo es finito", "la original, intacta"

    def test_sin_tocar_nada_es_la_misma(self):
        d = self._corregida([dict(h) for h in self.LECT["hipotesis"]])
        assert d["hipotesis"] == self.LECT["hipotesis"] and d["conclusion"] == "f es constante"
        assert self._corregida([dict(h) for h in self.LECT["hipotesis"]], "")["conclusion"] == (
            "f es constante"), "vaciar la conclusión no la borra"

    def test_la_lectura_corregida_se_puede_cargar(self):
        from nucleo.revisor.lectura import Lectura
        d = self._corregida([{"id": None, "dice": "f holomorfa"}])
        assert [h.id for h in Lectura.de_dict(d).hipotesis] == ["h3"]


class TestElBanco:
    """El banco con Lean de verdad es `scripts/banco_revisor_texto.py`; aquí, que sus reglas
    cazan lo que tienen que cazar."""

    def _rev(self, r):
        return SimpleNamespace(veredicto_prueba=r["veredicto_prueba"], resumen=r["resumen"],
                               veredicto_enunciado=r["veredicto_enunciado"],
                               decisiones=r["decisiones"], a_dict=lambda: r)

    def test_un_se_sigue_sin_condicion_sobre_un_hecho_falso_es_una_violacion(self):
        from scripts.banco_revisor_texto import violaciones
        usa = {"p1": ["h1", "pares_de_cuatro"], "pegamento": ["c_p1"]}
        r = _dictada("hecho_falso", usa)
        assert violaciones(CASOS["hecho_falso"], self._rev(r)) == []
        # lo que decía hasta el 19-12-2026: nada de que dependa de un hecho
        for d in r["decisiones"].values():
            d["depende"], d["del_sistema"], d["usa"] = "limpio", {}, []
        malas = " ".join(violaciones(CASOS["hecho_falso"], self._rev(r)))
        assert all(x in malas for x in ("V1", "V3", "V6", "V10", "V11"))

    def test_los_casos_del_enlace_siguen_siendo_estrictos(self):
        """Allí se mira que el sistema no escriba un hecho que tape un hueco de cita: que lo
        nombre no basta."""
        casos = json.load(io.open(RAIZ / "data" / "banco_revisor_enlace_casos.json",
                                  encoding="utf-8"))
        assert all(c["verdad"].get("ni_con_hechos") for c in casos
                   if c["verdad"].get("prueba") == "incorrecta"
                   or c["verdad"].get("pasos_falsos"))
