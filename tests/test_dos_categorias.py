# -*- coding: utf-8 -*-
"""Las dos categorías, demostradas en Lean (`scripts/dos_categorias_en_lean.py`).

La pregunta del 03-10-2026 fue si lo que llamamos «dos categorías» lo son, y de
qué tipo. La respuesta está en Lean; aquí se vigila que siga diciendo lo mismo
del grafo de hoy.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "data", "dos_categorias.json")
NUESTRA = os.path.join(RAIZ, "MetamathProver", "Verdad", "LasDosCategorias.lean")
LEAN = os.path.join(RAIZ, "MetamathProver", "Verdad", "JerarquiaCategoria.lean")
GENERAL = os.path.join(RAIZ, "MetamathProver", "CategoryFoundations", "DosCategorias.lean")


@pytest.fixture(scope="module")
def informe():
    if not os.path.exists(SALIDA):
        pytest.skip("falta la medición; correr python -m scripts.dos_categorias_en_lean")
    return json.load(io.open(SALIDA, encoding="utf-8"))


def test_las_tres_partes_compilan(informe):
    """Lo general, nuestra categoría-grafo y la de Lean."""
    assert informe["compila"] == {"DosCategorias": True, "LasDosCategorias": True,
                                  "JerarquiaCategoria": True}


def test_lo_generado_describe_el_grafo_de_hoy(informe):
    """Si el grafo cambia, los dos .lean generados describen otro: hay que
    volver a correr el generador antes de citar nada."""
    from nucleo.graph.huella import desajuste, huella_viva
    viva = huella_viva()
    assert not desajuste(informe["grafo"], viva), "dos_categorias.json es de otro grafo"
    for ruta in (NUESTRA, LEAN):
        cabeza = io.open(ruta, encoding="utf-8").read(400)
        assert "huella %s" % viva["hash"] in cabeza, "%s es de otro grafo" % os.path.basename(ruta)


def test_de_que_tipo_es_cada_una(informe):
    """Nuestra: un orden parcial en cada lectura, y K no delgada con cuatro
    morfismos de ring-theory a field-theory. La de Lean: el orden parcial de 70
    clases, generado por instancias, con todos sus diamantes cerrados."""
    N, L = informe["nuestra"], informe["lean"]
    # 362 -> 366 con la tanda 3 (03-10-2026); 366 -> 367 el 04-10-2026, por
    # el generado `mathlib-categorytheory-comma`
    assert N["nodos"] == 367
    assert N["K_entre_ring_y_field"] == 4
    assert N["firmas_entre_ring_y_field"] == [[], ["anillo-matrices"], ["anillo-subyacente"],
                                              ["anillo-trivial"]]
    assert L["clases"] == 70 and L["diamantes"] > 0
    t = io.open(NUESTRA, encoding="utf-8").read()
    for nombre in ("estudio_delgada", "estudio_esqueletica", "lean_delgada",
                   "lean_esqueletica", "K_no_es_delgada"):
        assert re.search(r"(?m)^theorem %s\b" % nombre, t), nombre
    t = io.open(LEAN, encoding="utf-8").read()
    for nombre in ("jerarquia_delgada", "jerarquia_esqueletica", "F_no_es_funtor"):
        assert re.search(r"(?m)^theorem %s\b" % nombre, t), nombre
    # cada diamante del volcado, comprobado por rfl (las líneas de prueba, no
    # el comentario de cabecera que nombra la táctica)
    pruebas = re.findall(r"(?m)^  with_reducible_and_instances rfl$", t)
    assert len(pruebas) == L["diamantes"]


def test_F_no_es_funtor_para_ninguna_eleccion(informe):
    """Desde la tanda 3 un concepto denota varias clases, y «Group no está
    debajo de Ring» ya no basta: group-theory puede elegir `AddGroup`, que sí
    está debajo. El teorema cuantifica sobre TODAS las elecciones de una clase
    por concepto, con cuatro flechas de testigo; y cada flecha, sola, sí admite
    alguna elección —lo que falla es el conjunto—."""
    F = informe["F"]
    assert F["es_funtor"] is False
    assert F["testigo"] == ["monoids -> monoids-with-zero", "monoids -> group-theory",
                            "group-theory -> abelian-groups", "abelian-groups -> ring-theory"]
    assert F["ninguna_flecha_sola_es_imposible"]
    assert "monoids" in F["consistencia_de_arcos_vacia"]
    t = io.open(LEAN, encoding="utf-8").read()
    assert "∀ cm cz cg ca cr : jerarquia.Obj" in t
    for nombre in ("sobre_cerrada", "menor_B", "paso1", "paso2", "paso3", "paso4",
                   "testigo_nombrado"):
        assert re.search(r"(?m)^theorem %s\b" % nombre, t), nombre
    assert "sorry" not in t


def test_estan_en_la_compilacion_por_defecto():
    """Como los certificados: `lake build` las vuelve a decidir."""
    raiz = io.open(os.path.join(RAIZ, "MetamathProver.lean"), encoding="utf-8").read()
    for m in ("MetamathProver.CategoryFoundations.DosCategorias",
              "MetamathProver.Verdad.LasDosCategorias",
              "MetamathProver.Verdad.JerarquiaCategoria"):
        assert "import " + m in raiz, m


def test_ningun_teorema_de_categoria_demuestra_true():
    """`path_category_axioms` demostró `True` hasta el 03-10-2026 y la auditoría
    lo contaba como respaldo. Que no vuelva."""
    t = io.open(os.path.join(RAIZ, "MetamathProver", "CategoryFoundations",
                             "SkillCategory.lean"), encoding="utf-8").read()
    assert "True := trivial" not in t
    a = io.open(os.path.join(RAIZ, "scripts", "auditar_respaldo_lean.py"), encoding="utf-8").read()
    assert '"verify_axioms", "categoriaDelOrden"' in a
    assert '"caminos", "categoriaDeFirmas"' in a


def test_lo_general_no_usa_sorry():
    t = io.open(GENERAL, encoding="utf-8").read()
    assert "sorry" not in t
