# -*- coding: utf-8 -*-
"""Tests del nulo estratificado de viajes y fibración (11-12-2026).

`scripts/nulo_estratificado.py` compara viajes y levantamientos con el azar a
igualdad de población: por concepto de partida, por área de llegada y por par
de áreas. Aquí se comprueba que su levantamiento rápido es el de `levantar`
par a par, que la aritmética de la estandarización y la regla de lectura hacen
lo que dicen, y —si está la medición— que es del mismo grafo que las
publicadas y que sus cinco primeras barajas son las de ellas.
"""
import io
import json
import pathlib

import numpy as np
import pytest

from nucleo.graph.category import SkillCategory
from nucleo.graph.functor import OBJETO_BASE, Funtor, construir_funtor
from nucleo.types import MorphismType, PillarType, Skill
from scripts import nulo_estratificado as ne

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def _skill(sid, area):
    return Skill(id=sid, name=sid, description=sid,
                 pillar=PillarType.SET, level=1,
                 metadata={"sort": "CONCEPTO", "area": area})


@pytest.fixture
def grafo():
    """Cinco áreas y once conceptos. A, B, C y D se alcanzan en ciclo (pares
    mutuos, como la componente de 21 áreas del grafo real); E solo recibe de
    A, y ahí la base cerrada sí levanta. Sale de todo: viajes,
    levantamientos y pares sin soporte."""
    g = SkillCategory()
    for sid, ar in (("a1", "A"), ("a2", "A"), ("a3", "A"), ("b1", "B"),
                    ("b2", "B"), ("c1", "C"), ("c2", "C"), ("d1", "D"),
                    ("d2", "D"), ("d3", "D"), ("e1", "E")):
        g.add_skill(_skill(sid, ar))
    for s, t in (("a1", "a2"), ("a2", "b1"), ("b1", "b2"), ("a3", "c1"),
                 ("c1", "c2"), ("b2", "d1"), ("c2", "d2"), ("d2", "d3"),
                 ("d1", "a3"), ("b1", "c2"), ("a1", "e1")):
        g.add_morphism(s, t, MorphismType.DEPENDENCY)
    return g


class TestElLevantamientoEsElDeLevantar:

    @pytest.mark.parametrize("semilla", [None, 1, 2, 3])
    def test_par_a_par_en_las_dos_bases(self, grafo, semilla):
        et = dict(construir_funtor(grafo).en_objetos)
        if semilla is not None:
            et = ne.barajar(et, semilla)
        v = ne.validar(grafo, ne.Orden(grafo), et, OBJETO_BASE)
        for nombre, x in v.items():
            assert x["distintos"] == 0, (nombre, x)
            assert x["pares"] == x["pares_de_la_base"], (nombre, x)

    def test_el_grafo_del_test_tiene_de_todo(self, grafo):
        """Que el de arriba no sea vacío: éxitos y fracasos en las dos bases,
        y pares mutuos en la cerrada."""
        et = dict(construir_funtor(grafo).en_objetos)
        orden = ne.Orden(grafo)
        for cerrada in (False, True):
            ps = ne.pares(orden, et, ne.alcance(et, orden.aristas, cerrada),
                          OBJETO_BASE)
            assert any(p[4] for p in ps) and any(p[4] is None for p in ps), cerrada
        ps = ne.pares(orden, et, ne.alcance(et, orden.aristas, True), OBJETO_BASE)
        assert any(p[3] for p in ps), "sin pares mutuos no se mira la mitad"

    def test_la_directa_es_un_paso_y_la_cerrada_su_clausura(self):
        et = {"x": "A", "y": "B", "z": "C"}
        aristas = [("x", "y"), ("y", "z")]
        assert ne.alcance(et, aristas, False)["A"] == {"A", "B"}
        assert ne.alcance(et, aristas, True)["A"] == {"A", "B", "C"}

    def test_la_baraja_es_la_de_los_otros_dos_scripts(self, grafo):
        """La i-ésima baraja tiene que ser la misma en los tres: si no, las
        cinco primeras no reproducirían las tasas publicadas."""
        from scripts.fibracion_del_grafo import _barajar
        pi = construir_funtor(grafo)
        for s in (ne.SEMILLA, ne.SEMILLA + 4):
            assert ne.barajar(dict(pi.en_objetos), s) == _barajar(pi, s)


class TestLaEstandarizacion:

    @staticmethod
    def _registros(exitos, pares, mutuos_con_exito=0):
        r = [("e1", "A", "B", False, "s") for _ in range(exitos)]
        r += [("e1", "A", "B", False, None) for _ in range(pares - exitos)]
        r += [("e1", "A", "C", True, "s") for _ in range(mutuos_con_exito)]
        return r

    def test_el_doble_que_el_azar_da_dos(self):
        """Real 2 de 4; el azar, 1 de 4 en cada baraja: esperado 1, razón 2.
        Los pares mutuos no cuentan, aunque tengan éxito."""
        real = self._registros(2, 4, mutuos_con_exito=3)
        nulos = [self._registros(1, 4), self._registros(1, 4)]
        m = ne.estandarizar(real, nulos, np.random.default_rng(0), 50)
        assert m["real"] == {"pares_no_mutuos": 4, "exitos": 2, "tasa": 0.5}
        for k in ne.ESTRATOS:
            e = m["estandarizada"][k]
            assert (e["observado"], e["esperado"], e["razon"]) == (2, 1.0, 2.0), k
            assert e["cobertura_pares"] == 1.0
            # cada baraja, estandarizada con la otra, da 1: ninguna llega a 2
            assert e["p_por_encima"] == pytest.approx(1 / 3, abs=1e-4)

    def test_lo_mismo_que_el_azar_da_uno(self):
        real = self._registros(1, 4)
        nulos = [self._registros(1, 4), self._registros(1, 4)]
        m = ne.estandarizar(real, nulos, np.random.default_rng(0), 50)
        assert all(m["estandarizada"][k]["razon"] == 1.0 for k in ne.ESTRATOS)

    def test_un_estrato_que_el_azar_no_produce_no_entra_y_se_dice(self):
        """El real tiene pares A→B y A→C; el azar, solo A→B. Por destino, A→C
        queda fuera del esperado Y del observado, y la cobertura lo cuenta."""
        real = self._registros(2, 4) + [("e1", "A", "C", False, "s")] * 4
        nulos = [self._registros(1, 4), self._registros(1, 4)]
        e = ne.estandarizar(real, nulos, np.random.default_rng(0), 50)[
            "estandarizada"]["destino"]
        assert (e["observado"], e["esperado"]) == (2, 1.0)
        assert e["cobertura_pares"] == 0.5 and e["estratos_sin_azar"] == 1

    def test_el_desglose_por_area_de_llegada_cuadra(self):
        """B recibe 3 viajes donde el azar da 1; C, 1 donde da 1; D, 0 donde
        da 1. Las dos de más viajes son B y C, y sin ellas queda D: 0 de 1."""
        real = ([("e1", "A", "B", False, "s")] * 3 + [("e1", "A", "B", False, None)]
                + [("e2", "A", "C", False, "s")] + [("e2", "A", "C", False, None)] * 3
                + [("e3", "A", "D", False, None)] * 4)
        uno = ([("x", "A", "B", False, "s")] + [("x", "A", "B", False, None)] * 3
               + [("x", "A", "C", False, "s")] + [("x", "A", "C", False, None)] * 3
               + [("x", "A", "D", False, "s")] + [("x", "A", "D", False, None)] * 3)
        e = ne.estandarizar(real, [uno, uno], 0, 20)["estandarizada"]["destino"]
        filas = {f["estrato"]: (f["pares"], f["observado"], f["esperado"])
                 for f in e["por_estrato"]}
        assert filas == {"B": (4, 3, 1.0), "C": (4, 1, 1.0), "D": (4, 0, 1.0)}
        assert e["sin_las_dos_de_mas_viajes"] == {
            "fuera": ["B", "C"], "observado": 0, "esperado": 1.0, "razon": 0.0}
        assert sum(f["observado"] for f in e["por_estrato"]) == e["observado"]

    def test_una_baraja_sin_pares_no_tiene_tasa(self):
        """Lo que vio la revisión del 11-12-2026: una de las 200 barajas de la
        fibración no tiene pares no mutuos, y entraba como 0 en la media. No
        tiene tasa: queda fuera de la media, de los cuantiles y del p, y se
        cuenta."""
        real = self._registros(2, 4)
        nulos = [self._registros(1, 4), self._registros(3, 4),
                 [("e1", "A", "C", True, "s")]]          # solo pares mutuos
        nu = ne.estandarizar(real, nulos, 0, 20)["nulo"]
        assert nu["tasas_por_baraja"] == [0.25, 0.75, None]
        assert nu["barajas_sin_pares"] == 1
        assert nu["tasa_media"] == 0.5                    # y no 1/3
        assert nu["barajas_que_llegan"] == 1              # la de 0,75
        assert nu["p_bruta"] == pytest.approx(2 / 3, abs=1e-4)

    def test_el_bootstrap_de_la_fibracion_no_depende_del_de_los_viajes(self, grafo):
        """Lo que vio la revisión del 11-12-2026: con un generador compartido,
        el intervalo de la fibración dependía de cuántos números habían
        gastado los viajes. Cada medida lleva ahora el suyo, [semilla, i]:
        medir la fibración sola da lo mismo que medirla detrás de ellos."""
        et = dict(construir_funtor(grafo).en_objetos)
        orden = ne.Orden(grafo)
        reales = {"viajes": ne.pares(orden, et, ne.alcance(et, orden.aristas, False),
                                     OBJETO_BASE),
                  "fibracion": ne.pares(orden, et, ne.alcance(et, orden.aristas, True),
                                        OBJETO_BASE)}
        juntas, nulos = ne._medir(reales, orden, et, OBJETO_BASE, 7, 12, 30)
        sola = ne.estandarizar(reales["fibracion"], nulos["fibracion"], [7, 1], 30)
        assert any(sola["estandarizada"][k]["ic95_bootstrap"] for k in ne.ESTRATOS), (
            "sin intervalos el test no mira nada")
        for k in ne.ESTRATOS:
            assert sola["estandarizada"][k]["ic95_bootstrap"] == \
                juntas["fibracion"]["estandarizada"][k]["ic95_bootstrap"], k


class TestLaRegla:

    @staticmethod
    def _e(**kw):
        e = {"razon": 1.5, "cobertura_pares": 1.0, "ic95_bootstrap": [1.2, 1.9],
             "p_por_encima": 0.01, "p_por_debajo": 0.99}
        e.update(kw)
        return e

    def test_hacen_falta_el_intervalo_y_la_permutacion(self):
        assert ne.veredicto(self._e()) == "por encima"
        assert ne.veredicto(self._e(p_por_encima=0.2)) == "no se separa", (
            "el intervalo solo no ve el azar del barajado")
        assert ne.veredicto(self._e(ic95_bootstrap=[0.9, 1.9])) == "no se separa"
        assert ne.veredicto(self._e(razon=0.5, ic95_bootstrap=[0.3, 0.8],
                                    p_por_encima=0.99, p_por_debajo=0.01)) \
            == "por debajo"

    def test_sin_cobertura_no_cuenta(self):
        """Lo que pasó con la fibración por origen en la prueba de 6 barajas:
        0 de 2,2 esperados con el 4,9 % de los pares, y la regla de entonces
        lo daba por «por debajo»."""
        assert ne.veredicto(self._e(cobertura_pares=0.049)) == "sin cobertura"
        assert ne.veredicto(self._e(razon=None)) == "sin cobertura"

    def test_la_lectura_pide_que_todas_las_que_cuentan_digan_lo_mismo(self):
        def m(*vs):
            return {"estandarizada": {k: {"veredicto": v}
                                      for k, v in zip(ne.ESTRATOS, vs)}}
        assert ne.lectura(m("por encima", "por encima", "sin cobertura")) \
            .startswith("por encima del azar en las 2")
        assert ne.lectura(m("por encima", "no se separa", "por encima")) \
            .startswith("no establece nada")
        assert ne.lectura(m(*["sin cobertura"] * 3)).startswith("no se puede leer")

    def test_entre_tandas_hace_falta_que_las_tres_digan_lo_mismo(self):
        """Lo que vio la revisión del 11-12-2026: con otra semilla, una
        estandarización pasa de «por encima» a «no se separa». Si una tanda
        dice «por encima» y otra no, no se establece nada."""
        arriba = "por encima del azar en las 3 estandarizaciones con cobertura (x)"
        nada = "no establece nada: origen, por encima; destino, no se separa"
        assert ne.lectura_entre_tandas([nada, nada, nada]) == "no establece nada"
        assert ne.lectura_entre_tandas([arriba] * 3) == "por encima del azar"
        assert ne.lectura_entre_tandas([arriba, arriba, nada]).startswith(
            "no establece nada: depende de la semilla")
        with pytest.raises(ValueError):
            ne.sentido("otra cosa")

    def test_una_tanda_es_determinista_y_otra_semilla_es_otra_tanda(self, grafo):
        et = dict(construir_funtor(grafo).en_objetos)
        orden = ne.Orden(grafo)
        reales = {"viajes": ne.pares(orden, et, ne.alcance(et, orden.aristas, False),
                                     OBJETO_BASE),
                  "fibracion": ne.pares(orden, et, ne.alcance(et, orden.aristas, True),
                                        OBJETO_BASE)}
        a, _ = ne._medir(reales, orden, et, OBJETO_BASE, 7, 12, 30)
        b, _ = ne._medir(reales, orden, et, OBJETO_BASE, 7, 12, 30)
        c, nc = ne._medir(reales, orden, et, OBJETO_BASE, 8, 12, 30)
        assert a == b
        # la tanda de la semilla 8 empieza en la baraja 8: la segunda de la 7
        _a, na = ne._medir(reales, orden, et, OBJETO_BASE, 7, 2, 30)
        assert na["viajes"][1] == nc["viajes"][0]
        for nombre in ("viajes", "fibracion"):
            r = ne._resumen(a[nombre])
            for k in ne.ESTRATOS:
                assert r["estandarizada"][k]["veredicto"] == ne.veredicto(
                    r["estandarizada"][k])


class TestLaMedicion:
    """Si está, es del grafo de las publicadas y las reproduce."""

    @staticmethod
    def _cargar():
        p = RAIZ / "data" / "nulo_estratificado.json"
        if not p.exists():
            pytest.skip("falta la medición; correr scripts/nulo_estratificado.py")
        leer = lambda n: json.load(io.open(RAIZ / "data" / n, encoding="utf-8"))
        return (leer("nulo_estratificado.json"), leer("viajes.json"),
                leer("fibracion_del_grafo.json"))

    def test_es_del_mismo_grafo_y_reproduce_lo_publicado(self):
        d, v, f = self._cargar()
        assert d["grafo"]["hash"] == v["grafo"]["hash"] == f["grafo"]["hash"]
        assert d["barajas"] >= 200
        for x in d["validacion"].values():
            for y in x.values():
                assert y["distintos"] == 0 and y["pares"] == y["pares_de_la_base"]
        rv, rf = d["viajes"]["real"], d["fibracion"]["real"]
        assert (rv["exitos"], rv["pares_no_mutuos"]) == (
            v["con_viaje"] - v["con_viaje_en_mutuos"], v["pares"] - v["pares_mutuos"])
        assert (rf["exitos"], rf["pares_no_mutuos"]) == (
            f["levantados"] - f["levantados_en_mutuos"], f["pares"] - f["pares_mutuos"])
        # los publicados ponen 0,0 a una baraja sin pares no mutuos; aquí va
        # null, porque no tiene tasa
        cero = lambda xs: [0.0 if x is None else x for x in xs]
        assert cero(d["viajes"]["nulo"]["tasas_por_baraja"][:5]) == v["nulo_tasas_en_no_mutuos"]
        assert cero(d["fibracion"]["nulo"]["tasas_por_baraja"][:5]) == f["nulo_tasas_en_no_mutuos"]

    def test_los_veredictos_y_la_lectura_salen_de_la_regla(self):
        d, _v, _f = self._cargar()
        for nombre in ("viajes", "fibracion"):
            m = d[nombre]
            for k in ne.ESTRATOS:
                assert m["estandarizada"][k]["veredicto"] == ne.veredicto(
                    m["estandarizada"][k]), (nombre, k)
            assert m["lectura"] == ne.lectura(m), nombre

    def test_el_desglose_por_area_de_llegada_suma_lo_publicado(self):
        """Lo que dicen los documentos sobre los viajes —el exceso lo ponen
        dos áreas de llegada— sale de aquí: el desglose suma el observado y
        el esperado de la estandarización, y las dos que se quitan son las
        de más viajes."""
        d, v, _f = self._cargar()
        e = d["viajes"]["estandarizada"]["destino"]
        cubiertas = [f for f in e["por_estrato"] if f["esperado"] is not None]
        assert sum(f["observado"] for f in cubiertas) == e["observado"]
        assert sum(f["esperado"] for f in cubiertas) == pytest.approx(e["esperado"], abs=0.05)
        s2 = e["sin_las_dos_de_mas_viajes"]
        mas = sorted(e["por_estrato"], key=lambda f: (-f["observado"], str(f["estrato"])))
        assert s2["fuera"] == [f["estrato"] for f in mas[:2]]
        assert s2["observado"] == e["observado"] - sum(f["observado"] for f in mas[:2])
        # y son las del recuento de viajes.json por área de destino
        por_area = {a: x["con_viaje"] for a, x in v["por_area"].items()}
        assert sorted(por_area, key=lambda a: -por_area[a])[:2] == s2["fuera"]

    def test_las_otras_tandas_tambien_salen_de_la_regla(self):
        """Las tandas extra: otras semillas, el mismo real, sus veredictos y
        su lectura rehechos con la regla, y la que se publica, la de las
        tres."""
        d, _v, _f = self._cargar()
        if "tandas" not in d:
            pytest.skip("medición anterior a las tandas; correr el script")
        assert len(d["tandas"]) >= 2
        semillas = [t["semilla"] for t in d["tandas"]]
        assert ne.SEMILLA not in semillas and len(set(semillas)) == len(semillas)
        # que no se pisen: cada tanda son 200 barajas de semillas seguidas
        todas = sorted([ne.SEMILLA] + semillas)
        assert all(b - a >= d["barajas"] for a, b in zip(todas, todas[1:]))
        for nombre in ("viajes", "fibracion"):
            m = d[nombre]
            lecturas = [m["lectura"]]
            for t in d["tandas"]:
                x = t[nombre]
                assert x["real"] == m["real"], (nombre, t["semilla"])
                assert x["nulo"]["barajas"] == d["barajas"]
                for k in ne.ESTRATOS:
                    assert x["estandarizada"][k]["veredicto"] == ne.veredicto(
                        x["estandarizada"][k]), (nombre, t["semilla"], k)
                assert x["lectura"] == ne.lectura(x), (nombre, t["semilla"])
                lecturas.append(x["lectura"])
            assert m["lectura_entre_tandas"] == ne.lectura_entre_tandas(lecturas)
            for k in ne.ESTRATOS:
                assert m["razones_entre_tandas"][k] == (
                    [m["estandarizada"][k]["razon"]]
                    + [t[nombre]["estandarizada"][k]["razon"] for t in d["tandas"]])
