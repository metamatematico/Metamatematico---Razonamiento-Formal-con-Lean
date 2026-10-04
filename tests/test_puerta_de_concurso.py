# -*- coding: utf-8 -*-
"""La puerta de concurso tiene que poder dar voz a un concepto que calla.

`silenciar()` decide que conceptos de la tanda ofrecen nombres en cada rama.
Desde el 29-09-2026 hay DOS llaves —`nombres_de_trabajo` y `ofrece_nombres`,
esta ultima por `CALLAN_EN_EL_PROMPT`— y girando solo la primera la rama B_c
de un concepto callado salia identica a A' por construccion: la puerta no
podia volver a medir a los que callan, que es justo para lo que se vuelve a
correr.
"""
import pytest

import nucleo.graph.interpretacion as I


@pytest.fixture
def modulo_intacto(monkeypatch):
    """`silenciar` toca el modulo: se deja como estaba al salir."""
    monkeypatch.setattr(I, "nombres_de_trabajo", I.nombres_de_trabajo)
    monkeypatch.setattr(I, "ofrece_nombres", I.ofrece_nombres)
    for a in ("_nombres_de_trabajo_original", "_ofrece_nombres_original"):
        monkeypatch.delattr(I, a, raising=False)
    yield
    for a in ("_nombres_de_trabajo_original", "_ofrece_nombres_original"):
        if hasattr(I, a):
            delattr(I, a)


def test_un_concepto_callado_puede_hablar_en_su_rama(modulo_intacto):
    from scripts.puerta_de_concurso import silenciar
    # de la tanda 2: esta puerta solo silencia y da voz a los de esa tanda (la
    # 3 tambien calla, desde el 03-10-2026, pero no es suya)
    callado = sorted(I.CALLAN_EN_EL_PROMPT & I.TANDA_CURACION_2)[0]
    assert not I.ofrece_nombres(callado), "premisa: fuera de la puerta calla"
    silenciar({callado})
    assert I.ofrece_nombres(callado), (
        "la rama B_c de %s no le da voz: saldria igual que A'" % callado)
    assert I.nombres_de_trabajo(callado), "y tiene que tener nombres que ofrecer"


def test_los_demas_de_la_tanda_callan_y_los_de_fuera_no_cambian(modulo_intacto):
    from scripts.puerta_de_concurso import silenciar
    tanda = sorted(I.TANDA_CURACION_2)
    silenciar({tanda[0]})
    for c in tanda[1:]:
        assert not I.ofrece_nombres(c) and not I.nombres_de_trabajo(c), c
    # un concepto que no es de la tanda sigue como estaba
    assert I.ofrece_nombres("group-theory")
    assert I.nombres_de_trabajo("group-theory")


def test_con_toda_la_tanda_hablan_tambien_los_callados(modulo_intacto):
    from scripts.puerta_de_concurso import silenciar
    silenciar(set(I.TANDA_CURACION_2))
    assert all(I.ofrece_nombres(c) for c in I.TANDA_CURACION_2)
