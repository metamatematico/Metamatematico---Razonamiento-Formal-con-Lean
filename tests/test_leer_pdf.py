# -*- coding: utf-8 -*-
"""El texto de un PDF sale en su orden y sin lo que no es texto (28-12-2026).

Cada caso fabrica su PDF: lo que se fija es la CLASE (dónde va un «∎» dibujado aparte, qué
es un rótulo de figura y qué una tabla, qué es un exponente), no un documento.
"""
import pathlib

import pytest

fitz = pytest.importorskip("fitz")

from nucleo import leer_pdf as L                                # noqa: E402
from nucleo.revisor.pruebas_del_documento import extraer        # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def _fuente():
    """Una letra con □ y ∎, que no están en las de base de un PDF."""
    m = pytest.importorskip("matplotlib")
    return str(pathlib.Path(m.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")


def _hoja(d=None):
    d = d or fitz.open()
    return d, d.new_page(width=595, height=842)


def _lineas(p, lineas, x=72, y=90, salto=16, letra=11):
    for i, l in enumerate(lineas):
        p.insert_text((x, y + i * salto), l, fontsize=letra)


RELLENO = ["Este parrafo ocupa toda la anchura de la linea para dar el margen del texto.",
           "Una segunda linea igual de larga, que llega tambien hasta el margen derecho."]


def test_las_marcas_dibujadas_antes_que_el_texto_van_a_su_sitio():
    d, p = _hoja()
    for y in (138, 218):                    # el programa dibuja primero los dos cuadrados
        p.insert_text((515, y), "∎", fontsize=11, fontname="dj", fontfile=_fuente())
    _lineas(p, ["Teorema 1. La suma de dos pares es par.", *RELLENO[:1],
                "Dem. Sean 2a y 2b: su suma es 2(a + b).", "", "Otra cosa que va detras de la prueba.",
                "Teorema 2. La suma de dos impares es par.", "", "",
                "Dem. Sean 2a + 1 y 2b + 1: su suma es 2(a + b + 1)."])
    r = L.leer(d.tobytes())
    assert r.marcas == 2 and not r.texto.lstrip().startswith("∎")
    ps = extraer(r.texto)
    assert [x.nombre for x in ps] == ["1", "2"]
    assert "Otra cosa" not in ps[0].prueba and "2(a + b)" in ps[0].prueba


def test_el_cuadrado_de_cuatro_rayas_acaba_la_prueba():
    d, p = _hoja()
    p.insert_text((72, 90), ["Theorem 1. Every finite set is closed.", RELLENO[0],
                             "Proof. Points are closed, and a finite union is closed.",
                             RELLENO[1], "This remark is not part of the proof."], fontsize=11)
    y = next(r for r in p.search_for("Proof. Points"))
    x, y, a = 72 + max(fitz.get_text_length(l, fontsize=11) for l in RELLENO) - 8, y.y0 + 3, 8
    for q, r in (((x, y), (x + a, y)), ((x, y + a), (x + a, y + a)), ((x, y), (x, y + a)), ((x + a, y), (x + a, y + a))):
        p.draw_line(q, r, width=0.4)
    ps = extraer(L.texto_de_pdf(d.tobytes()))
    assert len(ps) == 1 and "finite union" in ps[0].prueba and "remark" not in ps[0].prueba


def test_los_rotulos_de_una_figura_se_apartan_y_su_pie_no():
    d, p = _hoja()
    _lineas(p, ["Teorema 1. El cuadrado tiene cuatro vertices.", *RELLENO])
    for (x, y), t in (((150, 200), "norte"), ((300, 200), "lado a"), ((150, 290), "sur"), ((300, 290), "este")):
        p.draw_circle((x, y), 26); p.insert_text((x - 14, y + 3), t, fontsize=7)
    p.draw_line((176, 200), (274, 200)); p.draw_line((150, 226), (150, 264)); p.draw_line((300, 226), (300, 264))
    p.insert_text((72, 345), "Figura 1. Un cuadrado con sus cuatro vertices.", fontsize=9)
    _lineas(p, ["Dem. Se cuentan los vertices de la figura.", *RELLENO], y=380)
    r = L.leer(d.tobytes())
    assert {t for _p, t in r.rotulos} == {"norte", "lado a", "sur", "este"}
    for t in ("norte", "lado a"):
        assert t not in r.texto
    assert "Figura 1. Un cuadrado" in r.texto and "Se cuentan los vertices" in r.texto
    assert "figuras (4 rótulos, página 1)" in " ".join(r.avisos())


def test_una_tabla_y_un_recuadro_no_son_figuras():
    """Las definiciones de un documento pueden ir en tablas, y un teorema en su recuadro."""
    d, p = _hoja()
    _lineas(p, RELLENO)
    for i in range(4):                      # una tabla de tres filas y dos columnas
        p.draw_line((72, 150 + 22 * i), (500, 150 + 22 * i))
    for x in (72, 200, 500):
        p.draw_line((x, 150), (x, 216))
    for i, (a, b) in enumerate((("Termino", "Definicion"), ("par", "un entero 2k"), ("impar", "un entero 2k + 1"))):
        p.insert_text((78, 165 + 22 * i), a, fontsize=10); p.insert_text((206, 165 + 22 * i), b, fontsize=10)
    p.insert_text((72, 232), "Figura 1. Los terminos del texto.", fontsize=9)
    p.draw_rect(fitz.Rect(66, 270, 510, 310), fill=(0.93, 0.95, 1))
    _lineas(p, ["Teorema 1. Todo entero es par o impar.", "Es decir, no hay otro caso."], y=286)
    r = L.leer(d.tobytes())
    assert r.rotulos == []
    for t in ("un entero 2k + 1", "impar", "Todo entero es par", "no hay otro caso"):
        assert t in r.texto


def test_los_exponentes_y_los_subindices():
    d, p = _hoja()
    _lineas(p, RELLENO)
    y = 140
    p.insert_text((72, y), "Sea x", fontsize=11); p.insert_text((101, y - 4), "2", fontsize=7)
    p.insert_text((108, y), "+ a", fontsize=11); p.insert_text((124, y + 2), "n", fontsize=7)
    p.insert_text((132, y), "un entero de los de arriba.", fontsize=11)
    r = L.leer(d.tobytes())
    assert "x^2" in r.texto and "a_n" in r.texto and r.exponentes == 2, r.texto


def test_en_dos_columnas_cada_marca_va_a_la_suya():
    d, p = _hoja()
    for x, y in ((262, 90 + 16 * 5), (522, 90 + 16 * 9)):
        p.insert_text((x, y), "∎", fontsize=10, fontname="dj", fontfile=_fuente())
    for x, lado in ((60, "izquierda"), (320, "derecha")):
        _lineas(p, ["Linea %d de la columna %s, aqui." % (i, lado) for i in range(14)], x=x, letra=10)
    t = L.texto_de_pdf(d.tobytes()).split("\n")
    assert [t[k - 1] for k, l in enumerate(t) if "∎" in l] == [
        "Linea 5 de la columna izquierda, aqui.", "Linea 9 de la columna derecha, aqui."]


def test_una_pagina_sin_texto_se_dice():
    d, p = _hoja()
    _lineas(p, RELLENO)
    _hoja(d)[1].draw_circle((200, 200), 50)
    r = L.leer(d.tobytes())
    assert r.sin_texto == [2] and "La página 2 no tiene texto" in r.avisos()[0]


# ── la puerta única ──────────────────────────────────────────────────────────

@pytest.mark.parametrize("cod", ["utf-8", "utf-8-sig", "cp1252", "latin-1", "utf-16"])
def test_un_tex_en_cualquier_codificacion(cod):
    t = "\\section{Introducción} Sea ñ una señal; el núcleo es único."
    assert L.leer_archivo("a.tex", t.encode(cod)) == (t, ())


@pytest.mark.parametrize("datos,dice", [
    (b"hola", "dañado"), (b"", "dañado"), ("clave", "contraseña"), ("vacio", "imágenes")])
def test_lo_que_no_se_puede_leer_se_dice_y_no_se_revisa(datos, dice):
    """El Verificador pasaba el mensaje de error como si fuera el documento."""
    if isinstance(datos, str):
        d, p = _hoja()
        if datos == "clave":
            p.insert_text((72, 72), "Teorema 1.")
        datos = (d.tobytes(encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="a", owner_pw="b")
                 if datos == "clave" else d.tobytes())
    with pytest.raises(L.NoSePudoLeer, match=dice):
        L.leer_archivo("a.pdf", datos)


@pytest.mark.parametrize("pagina", ["app.py", "pages/2_Verificador.py"])
def test_las_dos_paginas_leen_por_la_misma_puerta(pagina):
    f = (RAIZ / pagina).read_text(encoding="utf-8")
    assert "leer_archivo(" in f and "fitz" not in f and "se pierden" not in f
