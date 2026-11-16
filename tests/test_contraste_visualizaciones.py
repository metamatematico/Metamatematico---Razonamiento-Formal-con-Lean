# -*- coding: utf-8 -*-
"""Que los grafos de la pantalla se VEAN, sobre el fondo oscuro y sobre blanco.

POR QUE ESTO ES UN TEST Y NO UNA NOTA DE ESTILO
-----------------------------------------------
La app dibuja sobre `#080c12`, casi negro. Un color oscuro ahí no queda feo:
DESAPARECE. Ya pasó: las aristas de dependencia de la subred iban en
`#4a5568`, que da 2,51:1 contra el fondo, y eran las más numerosas.

Desde el 15-11-2026 los grafos de la pantalla —el grafo de conceptos por
partes, la traza de la consulta y el panel del chat— salen de
`nucleo/utils/grafo_dot.py`, con la misma paleta que el informe en PDF:
rellenos claros, texto oscuro y bordes saturados. Este fichero comprueba esa
paleta, que es la que se dibuja; antes comprobaba la de una figura de
matplotlib que ya no existe.

LOS UMBRALES. 3,0:1 es el mínimo de WCAG 2.1 para elementos gráficos
—criterio 1.4.11— y se aplica a bordes y flechas. Para texto pide 4,5:1, y se
aplica al texto de los nodos sobre su relleno.
"""
import re

import pytest

from nucleo.utils import grafo_dot as gd

#: el fondo de la app (`.streamlit/config.toml`) y el de un tema claro
FONDOS = {"oscuro": "#080c12", "claro": "#ffffff"}
GRAFICO = 3.0
TEXTO = 4.5


def _luminancia(hexcol: str) -> float:
    h = hexcol.lstrip("#")
    canales = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lineal = [(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
              for c in canales]
    return 0.2126 * lineal[0] + 0.7152 * lineal[1] + 0.0722 * lineal[2]


def contraste(a: str, b: str) -> float:
    la, lb = _luminancia(a), _luminancia(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _color_de(atributos: str) -> str:
    m = re.search(r'color="(#[0-9A-Fa-f]{6})"', atributos)
    assert m, "la flecha no declara su color: %s" % atributos
    return m.group(1)


def test_el_calculo_de_contraste_es_el_de_wcag():
    """Que el instrumento sepa medir antes de creerle."""
    assert contraste("#ffffff", "#000000") == pytest.approx(21.0, abs=0.01)
    assert contraste("#000000", "#000000") == pytest.approx(1.0, abs=0.01)


def test_la_app_dibuja_sobre_el_fondo_que_se_comprueba():
    """Si alguien cambia el fondo de la app, este test tiene que enterarse."""
    import pathlib
    cfg = (pathlib.Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml")
    if not cfg.exists():
        pytest.skip("sin .streamlit/config.toml")
    m = re.search(r'backgroundColor\s*=\s*"(#[0-9A-Fa-f]{6})"', cfg.read_text(encoding="utf-8"))
    assert m and m.group(1).lower() == FONDOS["oscuro"], (
        "el fondo de la app es %s y aquí se comprueba %s" % (m and m.group(1), FONDOS["oscuro"]))


@pytest.mark.parametrize("papel", sorted(gd.PAPELES))
@pytest.mark.parametrize("fondo", sorted(FONDOS))
def test_el_borde_de_cada_nodo_se_ve(papel, fondo):
    _, borde, _ = gd.PAPELES[papel]
    r = contraste(borde, FONDOS[fondo])
    assert r >= GRAFICO or contraste(gd.PAPELES[papel][0], FONDOS[fondo]) >= GRAFICO, (
        "el nodo `%s` no se distingue del fondo %s: borde %s a %.2f:1"
        % (papel, fondo, borde, r))


@pytest.mark.parametrize("papel", sorted(gd.PAPELES))
def test_el_texto_de_cada_nodo_se_lee(papel):
    relleno = gd.PAPELES[papel][0]
    r = contraste(gd._TEXTO, relleno)
    assert r >= TEXTO, "texto %s sobre %s: %.2f:1" % (gd._TEXTO, relleno, r)
    r2 = contraste(gd._TENUE, relleno)
    assert r2 >= TEXTO, "identificador %s sobre %s: %.2f:1" % (gd._TENUE, relleno, r2)


@pytest.mark.parametrize("tipo", sorted(gd.FLECHAS))
@pytest.mark.parametrize("fondo", sorted(FONDOS))
def test_cada_flecha_se_ve(tipo, fondo):
    color = _color_de(gd.FLECHAS[tipo][0])
    r = contraste(color, FONDOS[fondo])
    assert r >= GRAFICO, "flecha %s %s sobre %s: %.2f:1" % (tipo, color, fondo, r)


def test_flechas_distintas_se_dibujan_distinto():
    """Dos tipos de flecha con el mismo trazo dicen que son la misma relación.

    Es el fallo que tuvo la figura vieja: las analogías iban en el mismo verde
    que los nodos de táctica. Aquí se exige que cada tipo con un significado
    distinto tenga un trazo distinto (el caso particular se dibuja como el
    requisito a propósito: es un requisito)."""
    trazos = {t: a for t, a in gd.FLECHAS.items() if t != "SPECIALIZATION"}
    vistos = {}
    for t, a in trazos.items():
        assert a not in vistos, "%s y %s se dibujan igual: %s" % (t, vistos.get(a), a)
        vistos[a] = t


def test_la_leyenda_nombra_lo_que_se_dibuja():
    sub = {"nodos": [{"id": "a", "es": "A", "papel": "activado"},
                     {"id": "b", "es": "B", "papel": "requisito", "sin_denotacion": True}],
           "flechas": [{"de": "b", "a": "a", "tipo": "DEPENDENCY"}]}
    ley = gd.leyenda(sub)
    assert "lo activaron tus palabras" in ley and "requisito" in ley
    assert "borde a rayas" in ley
    assert "flecha continua" in ley
    dot = gd.dot_de_subcarcaj(sub)
    assert '"b" -> "a"' in dot and "dashed" in dot
