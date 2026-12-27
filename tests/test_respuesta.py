# -*- coding: utf-8 -*-
"""Lo primero de la respuesta: qué se preguntó y qué comprobó Lean (27-12-2026)."""
import re

from nucleo.lean import forma
from nucleo.respuesta import (acierto_del_juez, aviso_de_fidelidad,
                              lo_preguntado_y_lo_comprobado, separa_seccion)

COD = "import Mathlib\n\ntheorem t (n : ℕ := 3) (h : 0 < n) : n ≠ 0 := by\n  omega"


def test_la_seccion_del_modelo_se_sube_y_no_se_repite():
    texto = ("## La demostración\nPor omega.\n\n## Qué queda demostrado, exactamente\n"
             "Todo $n>0$ es distinto de cero.\n\n## Cómo lo comprueba Lean\nCon `omega`.")
    dicho, resto = separa_seccion(texto)
    assert dicho == "Todo $n>0$ es distinto de cero."
    assert "Qué queda demostrado" not in resto and "La demostración" in resto and "omega`." in resto
    assert separa_seccion("sin secciones") == ("", "sin secciones")


def test_se_ve_la_pregunta_y_el_enunciado_sin_la_prueba():
    b = lo_preguntado_y_lo_comprobado("¿n > 0 implica n ≠ 0?", COD, "verificado", "En palabras.", "Aviso.")
    assert b.index("¿n > 0 implica") < b.index("En palabras.") < b.index("theorem t") < b.index("Aviso.")
    assert "omega" not in b and ":= 3" in b, "se enseña el enunciado entero y no su prueba"


def test_el_bloque_de_arriba_no_se_confunde_con_el_codigo_completo():
    """La app y el PDF cogen el primer bloque `lean`: tiene que seguir siendo el entero."""
    todo = lo_preguntado_y_lo_comprobado("p", COD, "verificado") + "\n\n```lean\n%s\n```" % COD
    primero = re.search(r"```[ \t]*lean[ \t]*[0-9]*[^\n]*\n(.*?)```", todo, re.S | re.I).group(1)
    assert primero.strip() == COD


def test_con_un_archivo_adjunto_se_ensena_solo_lo_pedido():
    q = ("El usuario tiene cargado el archivo `a.tex`:\n\n```\n\\begin{teorema} largo\n```\n\n"
         "Pregunta del usuario sobre ese archivo: demuestra el teorema 1")
    b = lo_preguntado_y_lo_comprobado(q, COD, "verificado")
    assert "> demuestra el teorema 1" in b and "begin{teorema}" not in b


def test_sin_teorema_o_sin_veredicto_no_hay_bloque():
    assert lo_preguntado_y_lo_comprobado("p", "#check Nat", "verificado") == ""
    assert lo_preguntado_y_lo_comprobado("p", COD, "no_verificado") == ""


def test_el_aviso_nunca_promete():
    """El segundo modelo acertó 17 de 20 frente a la revisión a mano: es un aviso."""
    si, no, nada = (aviso_de_fidelidad(x, "es otro grupo") for x in (True, False, None))
    assert "No es una garantía" in si and "%d de %d" % acierto_del_juez() in si
    assert "«es otro grupo»" in no and "Puede que no sea lo mismo" in no
    assert "Lean comprueba el teorema, no que sea" in nada
    assert "Ya habías dicho" in aviso_de_fidelidad(False, "x", dijo_que_si=True), (
        "lo que dijo la persona manda sobre el segundo modelo")


class TestLaForma:

    def test_el_mismo_enunciado_con_otro_nombre_es_el_mismo(self):
        a = "theorem uno (n : ℕ) :\n    n + 0 = n := by sorry"
        b = "import Mathlib\n-- nota\nlemma dos (n : ℕ) : n + 0 = n := by simp"
        assert forma.clave_del_enunciado(a) == forma.clave_del_enunciado(b) != ""
        assert forma.clave_del_enunciado(b.replace("n + 0", "0 + n")) != forma.clave_del_enunciado(b)

    def test_con_dos_teoremas_no_hay_clave(self):
        """La prueba del segundo puede apoyarse en el primero, que no viajaría con ella."""
        assert forma.clave_del_enunciado("theorem a : 1 = 1 := rfl\ntheorem b : 1 = 1 := a") == ""

    def test_se_cambia_la_prueba_y_viajan_sus_imports(self):
        a = "import Mathlib.A\ntheorem uno : 1 = 1 := by sorry"
        b = "import Mathlib.A\nimport Mathlib.B\ntheorem dos : 1 = 1 := by\n  rfl"
        nuevo = forma.con_la_prueba_de(a, b)
        assert "import Mathlib.B" in nuevo and "theorem uno" in nuevo
        assert nuevo.rstrip().endswith("rfl") and "sorry" not in nuevo

    def test_sabe_si_se_compilo_con_mathlib_entero(self):
        assert forma.pide_mathlib_entero("import Mathlib\ntheorem t : 1 = 1 := rfl")
        assert not forma.pide_mathlib_entero("import Mathlib.Tactic.Ring\ntheorem t : 1 = 1 := rfl")
