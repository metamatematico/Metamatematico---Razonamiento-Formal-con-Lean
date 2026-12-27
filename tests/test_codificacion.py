# -*- coding: utf-8 -*-
"""La codificación del grafo hacia Lean y la decodificación de Lean hacia el grafo.

Sin Lean: lo que Lean diría se escribe a mano, con la forma exacta de los
mensajes de `nucleo/lean/constantes_usadas.py::ORDEN`. Lo que pasa por Lean de
verdad lo corre `scripts/lo_que_lean_uso.py`, y aquí se vigila que lo publicado
en `data/lo_que_lean_uso_2026-11-10.json` siga diciendo lo que dice.
"""
import asyncio
import io
import json
import os
import pathlib

import pytest

from nucleo.graph import codificacion as cod
from nucleo.lean import constantes_usadas as cu

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MEDIDA = RAIZ / "data" / "lo_que_lean_uso_2026-11-10.json"


def _crudo(declaraciones, lemas=None, clases=None, completa=True):
    return {"declaraciones": declaraciones, "lemas": lemas or {},
            "clases": clases or {}, "completa": completa}


def _teorema(enunciado=(), prueba=()):
    return {"clase": "T", "enunciado": list(enunciado), "prueba": list(prueba)}


# ── codificar y la tabla ────────────────────────────────────────────────────
class TestCodificar:
    def test_un_nodo_con_denotacion_da_sus_anclas(self):
        assert "Group" in cod.codificar("group-theory")
        assert cod.codificar("este-nodo-no-existe") == []

    def test_la_tabla_es_codificar_al_reves(self):
        t = cod.tabla()
        for c in cod.conceptos_denotados():
            for a in cod.codificar(c):
                assert c in t[a]
        assert cod.ida_y_vuelta() == []

    def test_un_ancla_que_el_mathlib_fijado_no_trae_no_es_denotacion(self):
        """`es: falta` en teorias.json: Lean no la conoce, así que con ella no
        puede encender nada. El nodo queda entre los que no tienen denotación."""
        for nodo, faltan in cod.anclas_que_faltan().items():
            for a in faltan:
                assert a not in cod.codificar(nodo) and a not in cod.tabla()


# ── las dos reglas ──────────────────────────────────────────────────────────
class TestDecodificar:
    def test_regla_1_cada_ancla_vuelve_a_su_nodo(self):
        """decodificar(codificar(nodo)) contiene al nodo, por el decodificador
        de verdad y ancla por ancla. Los tipos de número son la excepción
        declarada: no encienden nada."""
        for c in cod.conceptos_denotados():
            for a in cod.codificar(c):
                d = cod.decodificar(_crudo({"t": _teorema([a])}, clases={a: "I"}))
                if a in cod.PORTADORES:
                    assert c not in cod.nodos_de(d) and a in d["portadores"]
                else:
                    assert c in cod.nodos_de(d), (c, a)

    def test_ningun_nodo_vive_solo_de_tipos_de_numero(self):
        """Si un nodo no tuviera más anclas que ℝ o ℕ, no podría encenderse."""
        assert [c for c in cod.conceptos_denotados()
                if all(a in cod.PORTADORES for a in cod.codificar(c))] == []

    def test_regla_2_un_lema_enciende_los_nodos_de_su_enunciado(self):
        d = cod.decodificar(_crudo(
            {"lagrange": _teorema(["Nat", "Dvd.dvd"], ["Subgroup.card_subgroup_dvd_card"])},
            lemas={"Subgroup.card_subgroup_dvd_card": ["Group", "Subgroup", "Nat", "Dvd.dvd"]},
            clases={"Nat": "I", "Dvd.dvd": "P"}))
        assert d["enunciado"] == {} and d["portadores"] == ["Nat"]
        assert "group-theory" in d["prueba"]
        assert d["prueba"]["group-theory"] == ["Subgroup.card_subgroup_dvd_card"]
        assert d["lemas"][0]["nombre"] == "Subgroup.card_subgroup_dvd_card"
        assert "group-theory" in d["lemas"][0]["nodos"]

    def test_no_se_expande_al_espacio_de_nombres(self):
        """`Subgroup.index` no enciende nada por llamarse así: no es ancla. Se
        dice fuera del grafo."""
        assert "Subgroup.index" not in cod.tabla()
        d = cod.decodificar(_crudo({"t": _teorema(["Subgroup.index"])},
                                   clases={"Subgroup.index": "D"}))
        assert cod.nodos_de(d) == set()
        assert d["fuera"]["definiciones"] == ["Subgroup.index"]

    def test_los_lemas_internos_de_las_tacticas_no_encienden(self):
        """Un `ring` sobre ℕ usa lemas que mencionan `CommSemiring`. Decir por
        eso que la prueba habla de anillos sería contar cómo está hecha la
        táctica."""
        assert "CommSemiring" in cod.tabla()
        d = cod.decodificar(_crudo(
            {"t": _teorema(["Nat"], ["Mathlib.Tactic.Ring.mul_congr",
                                     "Mathlib.Meta.NormNum.isNat_add"])},
            lemas={"Mathlib.Tactic.Ring.mul_congr": ["CommSemiring", "Eq"],
                   "Mathlib.Meta.NormNum.isNat_add": ["AddMonoidWithOne", "Nat"]},
            clases={"Nat": "I"}))
        assert cod.nodos_de(d) == set() and d["lemas"] == [] and d["maquinaria"] == 2

    def test_un_lema_de_pura_logica_es_maquinaria_y_uno_de_aritmetica_se_dice(self):
        d = cod.decodificar(_crudo(
            {"t": _teorema(["Nat"], ["congrArg", "eq_self", "Nat.add_comm"])},
            lemas={"congrArg": ["Eq"], "eq_self": ["Eq", "True"],
                   "Nat.add_comm": ["Nat", "Eq", "HAdd.hAdd", "instHAdd", "instAddNat"]},
            clases={"Nat": "I"}))
        assert d["fuera"]["lemas"] == ["Nat.add_comm"]
        assert [l["nombre"] for l in d["lemas"]] == ["Nat.add_comm"]

    def test_lo_que_lean_genera_cuenta_para_la_prueba_y_no_es_un_enunciado(self):
        d = cod.decodificar(_crudo(
            {"t": _teorema(["Nat"], ["t._proof_1"]),
             "t._proof_1": _teorema(["Nat"], ["continuous_id'"])},
            lemas={"continuous_id'": ["TopologicalSpace", "Continuous"]},
            clases={"Nat": "I"}))
        assert d["declaraciones"] == ["t"]
        assert any("continuous_id'" in v for v in d["prueba"].values())

    def test_una_definicion_del_propio_fichero_se_despliega_en_el_enunciado(self):
        d = cod.decodificar(_crudo(
            {"mi_def": {"clase": "D", "enunciado": ["Nat"], "prueba": ["Subgroup"]},
             "t": _teorema(["mi_def"], [])},
            clases={"Nat": "I", "Subgroup": "I"}))
        assert "group-theory" in d["enunciado"] and d["declaraciones"] == ["t"]

    def test_un_example_y_un_private_salen_con_el_nombre_que_se_escribio(self):
        d = cod.decodificar(_crudo({
            "_nle_ejemplo_1": _teorema(["Group"]),
            "_private.tmpab12.0.mio": _teorema(["Group"])}, clases={"Group": "I"}))
        assert d["declaraciones"] == ["ejemplo 1", "mio"]

    def test_el_hueco_se_dice(self):
        d = cod.decodificar(_crudo({"t": _teorema(["Group"], ["sorryAx"])},
                                   clases={"Group": "I", "sorryAx": "A"}))
        assert d["con_sorry"] is True and "group-theory" in d["enunciado"]

    def test_sin_marca_final_o_sin_enunciado_no_hay_lectura_y_se_dice_por_que(self):
        a = cod.decodificar(_crudo({"t": _teorema(["Group"])}, completa=False))
        b = cod.decodificar(_crudo({}))
        c = cod.decodificar(None)
        assert not a["disponible"] and "no terminó" in a["motivo"]
        assert not b["disponible"] and "ningún enunciado" in b["motivo"]
        assert not c["disponible"]


# ── leer lo que Lean escribe ────────────────────────────────────────────────
class TestLeerLaOrden:
    MENSAJES = [
        {"data": "NLE-USA lagrange := T | [Group, Subgroup,\n  Nat] | [Group,\n Subgroup.card_subgroup_dvd_card]"},
        {"data": "NLE-USA doble := D | [Nat] | []"},
        {"data": "NLE-LEMA Subgroup.card_subgroup_dvd_card := [Group, Subgroup, Nat]"},
        {"data": "NLE-CLASE Group := I"},
        {"data": "NLE-DECODIFICACION-FIN"},
    ]

    def test_lee_declaraciones_lemas_y_clases_aunque_lean_parta_las_lineas(self):
        c = cu.leer(self.MENSAJES)
        assert c["completa"] is True
        assert c["declaraciones"]["lagrange"] == {
            "clase": "T", "enunciado": ["Group", "Subgroup", "Nat"],
            "prueba": ["Group", "Subgroup.card_subgroup_dvd_card"]}
        assert c["declaraciones"]["doble"]["prueba"] == []
        assert c["lemas"] == {"Subgroup.card_subgroup_dvd_card": ["Group", "Subgroup", "Nat"]}
        assert c["clases"] == {"Group": "I"}

    def test_el_lema_que_simp_guarda_con_otro_nombre(self):
        """`simp` usa `Nat.cast_nonneg` y en la prueba queda `Nat.cast_nonneg._simp_1`, un
        nombre interno: se descartaba, y la prueba parecía no usar ningún teorema. La orden lo
        pasa a su lema; lo auxiliar del propio fichero conserva su nombre, para mirarlo por
        dentro."""
        c = cu.leer([
            {"data": "NLE-USA t := T | [Nat] | [Nat.cast_nonneg._simp_1, Nat.cast_nonneg,\n t._simp_1]"},
            {"data": "NLE-USA t._simp_1 := T | [Nat] | [le_refl]"},
            {"data": "NLE-LEMA Nat.cast_nonneg := [Nat]"},
            {"data": "NLE-DECODIFICACION-FIN"}])
        assert c["declaraciones"]["t"]["prueba"] == ["Nat.cast_nonneg", "t._simp_1"]
        assert "_simp_" in cu.ORDEN

    def test_de_los_mensajes_al_grafo(self):
        d = cod.decodificar(cu.leer(self.MENSAJES))
        assert set(d["enunciado"]) >= {"group-theory"} and d["portadores"] == ["Nat"]
        assert d["declaraciones"] == ["lagrange"]

    def test_la_orden_pide_las_tres_cosas_y_cierra_con_su_marca(self):
        for trozo in ("env.constants.map₂", "ci.type.getUsedConstants",
                      "v.getUsedConstants", "t.type.getUsedConstants",
                      cu.MARCA_USA, cu.MARCA_LEMA, cu.MARCA_CLASE, cu.MARCA_FIN):
            assert trozo in cu.ORDEN


# ── el verificador: la orden va detrás de la auditoría y no toca el veredicto ─
class TestEnElVerificador:
    @staticmethod
    def _verificar(monkeypatch, codigo, mensajes):
        """`check_code` con un Lean falso: (severidad, texto), todos en la
        línea de la auditoría añadida."""
        from nucleo.lean.client import LeanClient
        visto = []

        async def lean(self, ruta):
            texto = pathlib.Path(ruta).read_text(encoding="utf-8")
            visto.append(texto)
            desde = next(n for n, l in enumerate(texto.splitlines(), 1)
                         if l.startswith("#eval show Lean.Elab.Command"))
            salida = "\n".join(json.dumps({"severity": s, "data": d,
                                           "pos": {"line": desde, "column": 0}})
                               for s, d in mensajes)
            return self._parse_lean_output(salida, "", 0, codigo_verificado=texto)

        monkeypatch.setattr(LeanClient, "_run_lean_check", lean)
        monkeypatch.setattr(LeanClient, "_normalize_code", lambda self, c: c)
        return asyncio.run(LeanClient(project_path=RAIZ).check_code(codigo)), visto[0]

    FIN = ("information", "NLE-AUDITORIA-FIN")

    def test_lo_que_lean_uso_viaja_en_el_resultado_y_no_en_los_mensajes(self, monkeypatch):
        from nucleo.lean.client import _AUDITORIA, LeanResultStatus
        r, visto = self._verificar(monkeypatch, "theorem t : True := trivial", [
            self.FIN,
            ("information", "NLE-USA t := T | [True] | [True.intro]"),
            ("information", "NLE-CLASE True := I"),
            ("information", "NLE-DECODIFICACION-FIN")])
        assert visto.index(_AUDITORIA) < visto.index(cu.ORDEN)
        assert r.status == LeanResultStatus.SUCCESS
        assert r.constantes["completa"] and "t" in r.constantes["declaraciones"]
        assert not any("NLE-" in (m.get("data") or "") for m in r.messages)
        assert r.codigo_verificado == "theorem t : True := trivial"

    def test_si_la_orden_falla_el_veredicto_no_cambia(self, monkeypatch):
        """La auditoría ya dejó su marca: un error de la orden de las
        constantes cuesta un paso del panel, no un verificado."""
        from nucleo.lean.client import LeanResultStatus
        r, _ = self._verificar(monkeypatch, "theorem t : True := trivial", [
            self.FIN, ("error", "unknown constant 'Lean.Meta.isInstanceCore'")])
        assert r.status == LeanResultStatus.SUCCESS
        assert not cod.decodificar(r.constantes)["disponible"]


# ── lo que ve el alumno ─────────────────────────────────────────────────────
class TestElPanel:
    DECO = {"disponible": True, "declaraciones": ["lagrange"],
            "enunciado": {"group-theory": ["Group", "Subgroup"],
                          "subgroups-cosets": ["Subgroup"]},
            "prueba": {"group-theory": ["Subgroup.card_subgroup_dvd_card"]},
            "lemas": [{"nombre": "Subgroup.card_subgroup_dvd_card",
                       "nodos": ["group-theory", "subgroups-cosets"]}],
            "portadores": ["Nat"], "fuera": {"definiciones": ["Nat.card"], "lemas": []},
            "maquinaria": 6, "con_sorry": False}
    MOSTRADO = ["subgroups-cosets", "cardinals", "area-algebra"]

    def test_comparar_separa_confirmado_no_usado_y_sin_denotacion(self):
        assert "area-algebra" not in cod.conceptos_denotados()
        c = cod.comparar(self.MOSTRADO, self.DECO)
        assert c["confirmados"] == ["subgroups-cosets"]
        assert c["solo_lean"] == ["group-theory"]
        assert c["solo_lean_enunciado"] == ["group-theory"] and c["solo_lean_prueba"] == []
        # un nodo al que solo llega la prueba, por un lema, se dice aparte
        con_lema = dict(self.DECO, prueba={"monoids": ["mul_one"]})
        assert cod.comparar(self.MOSTRADO, con_lema)["solo_lean_prueba"] == ["monoids"]
        assert "area-algebra" in c["sin_denotacion"]
        assert set(c["solo_palabras"]) | set(c["sin_denotacion"]) == {"cardinals", "area-algebra"}

    def test_el_paso_dice_lo_que_lean_uso_y_lo_compara_con_las_palabras(self):
        from nucleo.explicabilidad import en_markdown, explicar
        e = explicar(contexto={"relevant_skills": self.MOSTRADO},
                     veredicto="verificado", estado_lean="SUCCESS",
                     lo_que_lean_uso=self.DECO, dibujo="digraph x {}")
        claves = [p.clave for p in e.pasos]
        assert claves.index("grafo") < claves.index("lean") < claves.index("decodificado")
        p = next(p for p in e.pasos if p.clave == "decodificado")
        texto = p.detalle + " ".join(p.items)
        # los nodos se dicen en español desde el 14-11-2026 (`nombres_es.py`)
        assert "Teoría de grupos" in p.detalle and "no sale de tus palabras" in p.detalle
        assert "Lean confirmó: Subgrupos y clases laterales" in texto
        assert "`Subgroup.card_subgroup_dvd_card`" in texto and "`Nat.card`" in texto
        assert "ℕ" in texto and "denotación" in p.respaldo
        # el paso de antes dice que es ANTES de Lean, y ya no lleva una cifra a mano
        g = next(p for p in e.pasos if p.clave == "grafo")
        assert "tus palabras" in g.titulo and "353" not in g.detalle
        assert e.a_dict()["dibujo"] == "digraph x {}"
        assert "Qué usó Lean de verdad" in en_markdown(e)

    def test_lo_primero_que_se_lee_es_la_comparacion(self):
        """El panel breve corta en cinco: la comparación con lo que se creyó
        va antes que el detalle."""
        from nucleo.explicabilidad import explicar
        e = explicar(contexto={"relevant_skills": self.MOSTRADO},
                     lo_que_lean_uso=self.DECO)
        p = next(p for p in e.pasos if p.clave == "decodificado")
        assert p.items[0].startswith("de lo que activaron tus palabras")

    def test_si_lean_no_lo_dijo_el_paso_dice_que_no_consta(self):
        from nucleo.explicabilidad import explicar
        e = explicar(lo_que_lean_uso={"disponible": False,
                                      "motivo": "Lean no llegó a aceptar ningún enunciado"})
        p = next(p for p in e.pasos if p.clave == "decodificado")
        assert "no consta" in p.detalle and "ningún enunciado" in p.detalle
        # y sin decodificación —Lean no corrió— el paso no aparece
        assert not [p for p in explicar().pasos if p.clave == "decodificado"]

    def test_el_dibujo_pinta_los_tres_papeles_y_las_flechas_curadas(self):
        class M:
            def __init__(self, a, b):
                self.source_id, self.target_id = a, b

        class G:
            morphisms = [M("group-theory", "subgroups-cosets"), M("group-theory", "group-theory"),
                         M("cardinals", "otro-nodo")]

        deco = dict(self.DECO, prueba=dict(self.DECO["prueba"], monoids=["mul_one"]))
        dot = cod.dibujo(G(), self.MOSTRADO, deco)
        assert '"group-theory" -> "subgroups-cosets"' in dot and "otro-nodo" not in dot
        assert dot.count("->") == 1
        for nodo, papel in (("subgroups-cosets", "confirmado"), ("group-theory", "lean"),
                            ("monoids", "prueba"), ("cardinals", "palabras")):
            linea = next(l for l in dot.splitlines() if l.strip().startswith('"%s" [' % nodo))
            assert cod._COLOR[papel] in linea
        assert "dashed" in next(l for l in dot.splitlines() if '"area-algebra" [' in l)
        assert cod.dibujo(G(), [], {"disponible": False}) == ""


# ── la traza ────────────────────────────────────────────────────────────────
class TestLaTraza:
    def test_apunta_y_se_lee(self, tmp_path):
        ruta = tmp_path / "traza.jsonl"
        assert cod.apuntar("consulta", "verificado", ["cardinals"], TestElPanel.DECO,
                           extra={"area": "algebra"}, ruta=ruta)
        filas = cod.traza(ruta)
        assert len(filas) == 1 and filas[0]["area"] == "algebra"
        assert filas[0]["lo_que_lean_uso"]["enunciado"]["group-theory"] == ["Group", "Subgroup"]

    def test_no_apunta_lo_que_lean_no_dijo_ni_dentro_de_pytest_sin_ruta(self, tmp_path):
        assert not cod.apuntar("c", "v", [], {"disponible": False}, ruta=tmp_path / "t.jsonl")
        assert not cod.apuntar("c", "v", [], TestElPanel.DECO)
        assert cod.traza(tmp_path / "no_existe.jsonl") == []

    def test_el_informe_de_la_traza_da_la_cola_de_curacion(self):
        from scripts.lo_que_lean_uso import informe_de_la_traza
        inf = informe_de_la_traza([{"mostrado": TestElPanel.MOSTRADO,
                                    "lo_que_lean_uso": TestElPanel.DECO}] * 2)
        assert inf["consultas"] == 2 and inf["mostrados_que_lean_confirma"] == 2
        assert inf["cola_de_curacion"]["definiciones_que_ningun_nodo_nombra"] == [["Nat.card", 2]] \
            or inf["cola_de_curacion"]["definiciones_que_ningun_nodo_nombra"] == [("Nat.card", 2)]


# ── el catálogo y el camino servido ─────────────────────────────────────────
class TestGobernada:
    def test_esta_en_el_catalogo_es_gratis_y_corre(self):
        from nucleo.decisor import CAPACIDADES, LOCAL, Contexto, decidir
        c = next(c for c in CAPACIDADES if c.nombre == "lo_que_lean_uso_en_el_grafo")
        assert c.coste == LOCAL and c.donde == "nucleo/graph/codificacion.py::decodificar"
        assert "ningún" not in c.que_hace and "nulo" in c.sin_evidencia_porque
        assert c in decidir(Contexto(consulta="x", es_matematica=True)).activas

    def test_el_camino_servido_decodifica_apunta_y_lo_pasa_al_panel(self):
        fuente = io.open(RAIZ / "nucleo" / "core.py", encoding="utf-8").read()
        assert '"lo_que_lean_uso_en_el_grafo" in _corre' in fuente
        for trozo in ("_cod.decodificar(getattr(result, \"constantes\", None))",
                      "_cod.dibujo(self._graph", "_cod.apuntar(input_text",
                      "lo_que_lean_uso=_lo_que_lean_uso", "dibujo=_dibujo"):
            assert trozo in fuente, trozo
        # el panel de las páginas (desde el 15-11-2026, uno para las tres)
        # dibuja lo que Lean usó, y el chat lo llama
        panel = io.open(RAIZ / "nucleo" / "utils" / "panel_app.py", encoding="utf-8").read()
        assert 'grafos.get("comparacion")' in panel and "st.graphviz_chart(" in panel
        assert 'ex["dibujo"]' in panel, "las respuestas viejas solo traen el DOT"
        # el chat pinta cada respuesta en un solo sitio desde el 27-12-2026
        assert "pinta_respuesta(" in io.open(RAIZ / "app.py", encoding="utf-8").read()
        assert "pinta_explicacion(" in io.open(RAIZ / "nucleo" / "utils" / "chat_app.py",
                                               encoding="utf-8").read()


# ── lo publicado ────────────────────────────────────────────────────────────
@pytest.mark.skipif(not MEDIDA.exists(), reason="la medida con Lean no se ha corrido")
class TestLaMedidaPublicada:
    @pytest.fixture(scope="class")
    def medida(self):
        return json.load(io.open(MEDIDA, encoding="utf-8"))

    def test_lleva_la_huella_del_grafo_de_hoy(self, medida):
        from nucleo.graph.huella import desajuste
        assert not desajuste(medida.get("grafo"))

    def test_la_ida_y_vuelta_por_lean_no_pierde_ninguna_ancla(self, medida):
        iv = medida["ida_y_vuelta"]
        assert iv["completa"] and iv["no_vuelven"] == [] and iv["lean_no_las_acepta"] == []
        assert iv["anclas"] == len(cod.tabla())
        assert iv["nodos_con_denotacion"] == len(cod.conceptos_denotados())
        assert iv["vuelven_a_su_nodo"] + len(iv["son_tipos_de_numero"]) == iv["anclas"]
        assert set(iv["son_tipos_de_numero"]) <= set(cod.PORTADORES)
        assert iv["nodos_que_vuelven_por_alguna_ancla"] == iv["nodos_con_denotacion"]
