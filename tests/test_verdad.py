# -*- coding: utf-8 -*-
"""La verdad del grafo la decide Lean; estos tests vigilan que siga así.

`scripts/verdad_en_lean.py` pregunta a Lean, flecha por flecha, si el modelo
dice la verdad: cada concepto denotado por constantes, cada dependencia como
«alguna constante de b extiende o usa a alguna de a», cada arista de un área
como «el concepto se declara en un módulo del área». Lo que Lean da por
verdadero queda en `MetamathProver/Verdad/Certificados.lean`, que `lake build`
vuelve a decidir en cada compilación.

Aquí no corre Lean —tarda minutos—. Se comprueba lo que se puede sin él: que el
informe describe el grafo de hoy, que la relación discriminó contra su nulo
(la puerta, escrita antes de medir), y que los certificados son exactamente
las flechas que Lean dio por verdaderas: ni una de más, ni una de menos, ni una
que el grafo no tenga.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFORME = os.path.join(RAIZ, "data", "verdad.json")
CERT = os.path.join(RAIZ, "MetamathProver", "Verdad", "Certificados.lean")


def _informe():
    if not os.path.exists(INFORME):
        pytest.skip("falta la medicion; correr scripts/verdad_en_lean.py")
    return json.load(io.open(INFORME, encoding="utf-8"))


def _grafo():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    return n._graph


def test_el_informe_describe_el_grafo_de_hoy():
    from nucleo.graph.huella import desajuste, huella
    d = desajuste(_informe().get("grafo"), huella(_grafo()))
    assert not d, "data/verdad.json es de otro grafo (%s): volver a correr el script" % d


def test_la_relacion_discrimina_contra_su_nulo():
    """LA PUERTA. Si los pares que el grafo no une salen «verdaderos» casi tan a
    menudo como sus flechas, la relación mide que los nombres viven en la misma
    biblioteca, no que uno necesite al otro, y certificar con ella no dice nada."""
    p = _informe()["puerta"]
    assert p["tasa_nulo"] <= p["nulo_maximo"], (
        "el nulo sale verdadero el %.1f %% de las veces" % (100 * p["tasa_nulo"]))
    assert p["tasa_flechas"] >= p["factor_minimo"] * p["tasa_nulo"], (
        "las flechas (%.1f %%) no superan %s veces al nulo (%.1f %%)"
        % (100 * p["tasa_flechas"], p["factor_minimo"], 100 * p["tasa_nulo"]))
    assert p["pasa"]


def _certificados():
    if not os.path.exists(CERT):
        pytest.skip("aun no hay certificados")
    t = io.open(CERT, encoding="utf-8").read()
    afirma = set(re.findall(r'^afirma "([^"]+)" "([^"]+)"$', t, re.M))
    pertenece = set(re.findall(r'^pertenece "([^"]+)" "([^"]+)"$', t, re.M))
    return afirma, pertenece


def test_los_certificados_son_exactamente_las_verdaderas():
    inf = _informe()
    afirma, pertenece = _certificados()
    verdaderas = {(f["de"], f["a"]) for f in inf["flechas"] if f["veredicto"] == "verdadera"}
    assert afirma == verdaderas, (
        "certificados que Lean no dio por verdaderos: %s · verdaderas sin certificado: %s"
        % (sorted(afirma - verdaderas)[:5], sorted(verdaderas - afirma)[:5]))
    pert = {(f["de"], f["a"]) for f in inf["flechas"]
            if f.get("pertenencia", {}).get("veredicto") == "verdadera"}
    assert pertenece == pert


def test_ningun_certificado_habla_de_una_arista_que_no_existe():
    afirma, pertenece = _certificados()
    aristas = {(m.source_id, m.target_id) for m in _grafo().morphisms
               if m.morphism_type.name != "IDENTITY"}
    assert not (afirma | pertenece) - aristas, sorted((afirma | pertenece) - aristas)[:5]


def test_la_compilacion_por_defecto_decide_los_certificados():
    """Si los certificados no están en la raíz de la biblioteca, `lake build`
    no los decide, y una flecha que dejara de ser verdad no rompería nada."""
    if not os.path.exists(CERT):
        pytest.skip("aun no hay certificados")
    raiz = io.open(os.path.join(RAIZ, "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.Verdad.Certificados" in raiz


def test_el_readme_dice_lo_que_lean_decidio():
    """Las cifras de la sección «La verdad del grafo, decidida por Lean» salen
    de `data/verdad.json`: si se vuelve a correr y cambian, el README tiene
    que cambiar con ellas —la cifra coherente con su párrafo y rancia contra
    su fuente es la que ya se ha colado dos veces—."""
    inf = _informe()
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    r = inf["resumen"]["dependencia a mano"]
    for etiqueta, clave in (("verdaderas", "verdadera"), ("al revés", "al revés"),
                            ("sin relación", "sin relación"),
                            ("sin denotación", "sin denotación")):
        m = re.search(r"^  " + etiqueta + r"\s+(\d+)", t, re.M)
        assert m, "el README no da la cifra de «%s»" % etiqueta
        assert int(m.group(1)) == r.get(clave, 0), (
            "README: %s %s; Lean dijo %d" % (etiqueta, m.group(1), r.get(clave, 0)))
    cs = inf["colimites_sobre_verdad"]
    m = re.search(r"de los (\d+) colímites que el grafo registra, sólo\s+(\d+) lo siguen", t)
    assert m and (int(m.group(1)), int(m.group(2))) == (cs["registrados"], cs["siguen"])
    f = ("%.1f" % inf["puerta"]["factor"]).replace(".", ",")
    assert re.search(r"factor\s+" + re.escape(f), t), "el README no da el factor %s" % f
