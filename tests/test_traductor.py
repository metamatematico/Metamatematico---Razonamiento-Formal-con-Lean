# -*- coding: utf-8 -*-
r"""El traductor es→en: lo que NO puede romper.

Los alumnos preguntan en español y todo lo que el grafo compara está en inglés.
La traducción es la lente para consultarlo, y tiene dos formas de estropear más
de lo que arregla:

  · traducir un texto que ya venía en inglés
  · destrozar la notación

Lo segundo está medido sobre el modelo desnudo, sin protección:

    $x^2 - 5x + 6$          ->  $x^2 - 5x + $6
    \mathbb{R}$             ->  \mathbb{R$
    \int_0^\infty ... dx$   ->  int_0=infty ... dx$   (destruido)
    \sin x                  ->  \without x

El último es el que lo explica: `\sin` es el seno, y «sin» en español es una
preposición. Estas guardias no necesitan el modelo —van sobre la protección y
la detección, que es donde estuvieron los fallos— así que corren siempre.
"""
import pytest

from nucleo.graph.traductor import (NOTACION, apellido, es_espanol, proteger,
                                    restaurar)


class TestDeteccion:

    @pytest.mark.parametrize("texto", [
        "¿Es 17 un número primo?",
        "Demuestra que un grupo de orden primo es cíclico",
        r"Calcula $\int_0^\infty \frac{\sin x}{x}\,dx$.",
        "Sea G un grupo finito",
    ])
    def test_reconoce_el_castellano(self, texto):
        assert es_espanol(texto)

    @pytest.mark.parametrize("texto", [
        "Prove that if $r$ is rational and $x$ is irrational then $r+x$ is irrational.",
        "Let $G$ be a group of order $p$ with $p$ prime. Show that $G$ is cyclic.",
        "Compute the sum of the first 100 positive integers.",
        r"Show that $\sin x < x$ for all $x > 0$.",
    ])
    def test_el_ingles_pasa_directo(self, texto):
        r"""Traducir de inglés a inglés sólo mete ruido.

        El último caso es el que importa: `\sin` trae dentro la palabra «sin»,
        que en español es una preposición. Si la detección mirase el texto CON
        la notación, ese enunciado inglés se marcaría como español.
        """
        assert not es_espanol(texto)

    @pytest.mark.parametrize("texto", [
        "Prove Szemerédi's regularity lemma",
        "Prove the Carathéodory extension theorem for measures",
        "State the Fréchet–Riesz theorem",
    ])
    def test_la_tilde_de_un_nombre_propio_no_es_castellano(self, texto):
        """Se «traducían» de inglés a inglés, y una buena traducción del modelo con uno de
        estos nombres se habría rechazado por «seguir en español» (19-12-2026)."""
        assert not es_espanol(texto)

    @pytest.mark.parametrize("texto", [
        "Enuncia el lema de regularidad de Szemerédi", "Índice de un subgrupo",
        "Álgebra de Boole", "¿Qué es un funtor?", "grupo abeliano", "límite de una sucesión",
        "lema de Urysohn para el espacio X",
    ])
    def test_y_el_castellano_se_sigue_reconociendo(self, texto):
        assert es_espanol(texto)

    def test_una_senal_fuerte_basta(self):
        r"""`Calcula $\int...$` se quedaba sin traducir.

        Al quitar la notación sólo sobrevivía una palabra española, y el umbral
        pedía dos señales. Por eso las señales van en dos pesos.
        """
        assert es_espanol(r"Calcula $\int_0^\infty f(x)\,dx$.")


class TestProteccion:

    @pytest.mark.parametrize("texto", [
        r"Sea $f(x) = x^2 - 5x + 6$. Encuentra las raíces.",
        r"Demuestra que $(a+b)^2 = a^2 + 2ab + b^2$ para todo $a,b \in \mathbb{R}$.",
        r"Calcula $\int_0^\infty \frac{\sin x}{x}\,dx$.",
        r"Si $G$ es un grupo de orden $p$ primo, entonces $G$ es cíclico.",
    ])
    def test_la_notacion_vuelve_intacta(self, texto):
        """Proteger y restaurar sin traducir por medio tiene que ser la identidad."""
        protegido, piezas = proteger(texto)
        assert piezas, "no se detectó notación en %r" % texto
        vuelto = restaurar(protegido, piezas)
        for p in piezas:
            assert p in vuelto, "se perdió %r" % p

    def test_lo_que_el_traductor_pierda_se_pega_detras(self):
        """Perder notación EN SILENCIO sería peor que no traducir."""
        _, piezas = proteger(r"Calcula $\int_0^1 x\,dx$ y $\sum_{n=1}^5 n$.")
        assert len(piezas) >= 2
        # el traductor devuelve una frase sin ninguna marca
        vuelto = restaurar("Calculate and .", piezas)
        for p in piezas:
            assert p in vuelto

    def test_no_quedan_restos_de_marca_en_el_texto(self):
        """Con `QQ%dQQ` salía `$p$Q order group`: una Q suelta metida dentro.

        El modelo duplica letras en los bordes de la marca, así que el patrón
        es tolerante y lo que sobre se borra.
        """
        _, piezas = proteger("Sea $G$ un grupo de orden $p$.")
        vuelto = restaurar("Let MTHH0MTH be a group of order MTH1MTHH.", piezas)
        assert "$G$" in vuelto and "$p$" in vuelto
        assert "MTH" not in vuelto and not any(
            c in vuelto.replace("$G$", "").replace("$p$", "")
            for c in ("MTHH", "MTHH"))

    def test_la_notacion_suelta_tambien_se_protege(self):
        r"""Los alumnos escriben `\sin x < x` sin dólares, y `\sin` se traducía."""
        assert NOTACION.search(r"demuestra que \sin x < x")


def _con_vocabulario():
    from nucleo.graph.traductor import _vocabulario
    if not _vocabulario():
        pytest.skip("sin el vocabulario del traductor (scripts/preparar_traductor.py)")


class TestApellidos:
    """«Demiuestra el teorema de interpolación de lagranje» llegó al modelo
    como «Demiisters the interpolation theorem of the farm», y el modelo
    contestó el teorema chino del resto (18-10-2026). El traductor destroza
    los apellidos en minúscula o mal escritos —«rolle» -> «role», «bolsano» ->
    «bagan»—; ahora los protege como a la notación, con la lista que
    `scripts/eponimos_de_mathlib.py` saca del propio Mathlib.
    """

    @pytest.mark.parametrize("palabra,anterior,esperado", [
        ("rolle", "de", "Rolle"),
        ("schwarz", "-", "Schwarz"),
        ("Fermat", "", "Fermat"),
        ("catalán", "de", "Catalan"),
    ])
    def test_el_apellido_vuelve_escrito_como_en_mathlib(self, palabra, anterior, esperado):
        assert apellido(palabra, anterior) == esperado

    @pytest.mark.parametrize("palabra,esperado", [
        ("lagranje", "Lagrange"), ("bolsano", "Bolzano"), ("silow", "Sylow"),
    ])
    def test_con_una_errata_tambien(self, palabra, esperado):
        _con_vocabulario()
        assert apellido(palabra, "de") == esperado

    @pytest.mark.parametrize("palabra,anterior", [
        ("descartes", "si"),   # «si descartes un caso»: sin contexto no es Descartes
        ("granja", "la"),
    ])
    def test_sin_contexto_no_hay_apellido(self, palabra, anterior):
        assert apellido(palabra, anterior) == ""

    @pytest.mark.parametrize("palabra", ["bases", "nivel", "haces", "razón", "cartas"])
    def test_una_palabra_que_el_traductor_conoce_no_se_corrige(self, palabra):
        """Medido sobre las 28 819 palabras enteras del vocabulario: sin esta
        guardia, «cambio de bases» salía Bayes y «curvas de nivel», Niven."""
        _con_vocabulario()
        assert apellido(palabra, "de") == ""

    def test_proteger_y_restaurar_lo_devuelve_bien_escrito(self):
        _con_vocabulario()
        protegido, piezas = proteger("Demiuestra el teorema de interpolación de lagranje")
        assert piezas == ["Lagrange"] and "lagranje" not in protegido
        assert restaurar(protegido, piezas).endswith("Lagrange")


# ---------------------------------------------------------------------------
# La frontera: el sistema trabaja en inglés, el alumno lee español
# ---------------------------------------------------------------------------

class TestFronteraDelIdioma:
    """La pregunta se traduce para el pipeline; la respuesta vuelve en español.

    Traducir la consulta entera es lo que hace que el sistema funcione —el
    grafo, los ejemplos few-shot y Lean son todos ingleses— pero abre dos
    formas de estropearlo, y las dos son invisibles hasta que un alumno las
    sufre:

      · que se le enseñe como «pregunta original» una traducción que no escribió
      · que se le conteste en inglés

    Ninguna se puede comprobar llamando al modelo —haría falta API— así que se
    comprueban sobre el código y sobre el estado que deja la frontera.
    """

    def test_lo_que_se_formaliza_es_lo_que_escribio_el_alumno(self):
        """El formalizador solo veía la traducción, y cuando esta se rompe no
        tenía de dónde recuperarla: «…of the farm» acabó en el teorema chino
        del resto. Desde el 19-12-2026 el enunciado es el del alumno y la traducción
        va detrás, rotulada (el prompt entero, en tests/test_peticion.py)."""
        import inspect
        from nucleo.core import Nucleo
        fuente = inspect.getsource(Nucleo._math_via_lean)
        assert 'f"Statement: {_escrito}\\n\\n"' in fuente
        assert 'f"Query: {_escrito}\\n\\n"' in fuente
        assert "Statement: {input_text}" not in fuente
        assert fuente.count("+ _linea_traduccion") == 2

    def test_la_respuesta_se_fija_en_espanol_si_se_tradujo(self):
        """`edu_prompt` decía «Responde en el mismo idioma que el usuario».

        Con la pregunta ya traducida al inglés, esa instrucción hace que el
        modelo conteste en INGLES a un alumno que escribió en español. Es el
        único sitio donde traducir la pregunta rompía el idioma de salida.
        """
        from nucleo.core import Nucleo
        n = Nucleo.__new__(Nucleo)

        n._respuesta_en_espanol = True
        assert "español" in Nucleo._idioma_de_salida(n).lower()

        n._respuesta_en_espanol = False
        assert "mismo idioma" in Nucleo._idioma_de_salida(n).lower()

    def test_sin_frontera_el_metodo_no_revienta(self):
        """`_idioma_de_salida` se llama desde caminos que no pasan por process."""
        from nucleo.core import Nucleo
        assert Nucleo._idioma_de_salida(Nucleo.__new__(Nucleo))

    def test_al_alumno_se_le_ensena_SU_pregunta(self):
        """Si ahí apareciera la traducción, leería algo que no escribió.

        Se comprueba sobre el fuente porque el prompt sólo se arma con una
        llamada al modelo, y eso cuesta API. Lo que se exige es concreto: las
        líneas que rotulan «Pregunta original» tienen que usar
        `_consulta_original`, nunca `input_text`, que a esa altura ya viene
        traducido.
        """
        import io
        import re
        from nucleo.rutas import RAIZ
        fuente = io.open(RAIZ / "nucleo" / "core.py", encoding="utf-8").read()
        lineas = [l.strip() for l in fuente.split("\n")
                  if "Pregunta original" in l and "{" in l]
        assert lineas, "ya no se le enseña al alumno su pregunta"
        malas = [l for l in lineas if "_consulta_original" not in l]
        assert not malas, (
            "estas líneas enseñan la pregunta TRADUCIDA como si fuera la del "
            "alumno: %s" % malas)

    def test_el_historial_guarda_lo_que_el_alumno_escribio(self):
        """El historial es lo que se le muestra y lo que se guarda de él."""
        import io
        from nucleo.rutas import RAIZ
        fuente = io.open(RAIZ / "nucleo" / "core.py", encoding="utf-8").read()
        i = fuente.find('self._state.history.append({')
        assert i > 0, "ya no hay historial"
        bloque = fuente[i:i + 320]
        assert "_consulta_original" in bloque, (
            "el historial guarda la traducción en vez de lo que el alumno "
            "escribió")
