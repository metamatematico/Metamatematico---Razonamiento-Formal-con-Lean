# -*- coding: utf-8 -*-
"""Un documento se lee como está escrito: dónde empieza y acaba cada prueba (28-12-2026).

De 21 pruebas de un documento de verdad no se reconoció ninguna («Dem.»), y un banco de
artículos de arXiv con su LaTeX enseñó que era general: en los que no están en inglés salían
0 pruebas (acentos sueltos), y en los demás cada prueba se tragaba lo de detrás (el cuadrado
del final está dibujado, no escrito). Aquí van las CLASES, con textos de otras áreas.
"""
import pytest

from nucleo.leer_pdf import letras_enteras
from nucleo.revisor.pruebas_del_documento import (enunciados_citados, extraer, texto_limpio)

TEXTO = """1 Paridad

Definición 1. Un entero n es par si n = 2k para algún entero k.

Teorema 1 (suma). La suma de dos pares es par.
%s Sean n = 2a y m = 2b. Entonces n + m = 2(a + b).
∎
2 Impares
Un impar es un par más uno.

Teorema 2. La suma de dos impares es par.
%s Por el Teorema 1, basta ver que 1 + 1 es par.
∎
"""


@pytest.mark.parametrize("inicio", [
    "Demostración.", "Dem.", "Dem:", "DEM.", "Dem.-", "Demostración.-", "Demostración. —", "Prueba.",
    "Demostración:", "Demostración (esbozo).", "Idea de la demostración.", "Solución.",
    "Proof.", "Pf.", "PROOF.", "Proof sketch.", "Sketch of proof.", "Solution.",
    "Démonstration.", "Démonstration. —", "Preuve.", "Beweis.", "Demonstração.", "Prova.",
    "Dimostrazione.", "Demostración del Teorema.",
    "Sketch.", "Esbozo.", "Bosquejo.", "Esquisse.", "Beweisskizze.", "Esquisse de preuve."])
def test_los_inicios_de_prueba(inicio):
    ps = extraer(TEXTO % (inicio, inicio))
    assert [(p.tipo, p.nombre) for p in ps] == [("teorema", "1"), ("teorema", "2")], inicio
    assert "2(a + b)" in ps[0].prueba and "Impares" not in ps[0].prueba
    assert ps[0].enunciado.endswith("es par.") and "2a" not in ps[0].enunciado


def test_demostracion_sola_en_su_linea():
    ps = extraer(TEXTO % ("Demostración\n", "Demostración\n"))
    assert all(p.prueba for p in ps) and len(ps) == 2


@pytest.mark.parametrize("frase", [
    "Esto completa la\ndemostración. Falta el otro caso.",       # minúscula: sigue la frase
    "Como en la\nprueba\nanterior, n es par.",
    "Usamos la\nDemostración que dimos antes para n = 2.",       # sin punto detrás
    "La\nsolución. Sigue otra frase."])
def test_una_mencion_no_empieza_una_prueba(frase):
    ps = extraer("Teorema 3. Todo primo mayor que 2 es impar.\nDemostración. Si fuera par, "
                 "2 lo dividiría.\n%s\n∎\n" % frase)
    assert len(ps) == 1 and ps[0].prueba.count("∎") == 1 and frase.split("\n")[-1] in ps[0].prueba


@pytest.mark.parametrize("encabezado,tipo,nombre", [
    ("Teorema 1.1 (Ramsey [Ram29, Theorem B]).", "teorema", "1.1"),
    ("Teorema 4.17 ([Sag95]).", "teorema", "4.17"),
    ("Teorema 2 (Bolzano (caso real)).", "teorema", "2"),
    ("Teorema 1.-", "teorema", "1"), ("Lema 2.3.-", "lema", "2.3"), ("Teorema 4 —", "teorema", "4"),
    ("Lemme 4. —", "lema", "4"), ("Proposition 2 (Gutman-Ivić [20]). —", "proposición", "2"),
    ("Théorème 3.", "teorema", "3"), ("Corollaire 1.", "corolario", "1"),
    ("Satz 4 (Basisergänzungssatz).", "teorema", "4"), ("Hilfssatz 2.", "lema", "2"),
    ("Folgerung 5.", "corolario", "5"), ("Behauptung 1.", "afirmación", "1"),
    ("Proposição 7.", "proposición", "7"), ("Corolário 2.", "corolario", "2"),
    ("Proposizione 3.1.", "proposición", "3.1"), ("Teorema IV.", "teorema", "IV"),
    ("Hecho 12.", "hecho", "12"),
])
def test_los_encabezados_de_otros_textos(encabezado, tipo, nombre):
    ps = extraer("Introducción.\n\n%s Sea G un grupo finito. Entonces G es numerable.\n"
                 "Proof. Todo conjunto finito lo es. □\n" % encabezado)
    assert [(p.tipo, p.nombre) for p in ps] == [(tipo, nombre)], ps
    assert ps[0].prueba and "Proof" not in ps[0].enunciado


def test_los_enunciados_sin_numero():
    """Lo corriente en un trabajo de alumno: «Teorema. …», «Lema (Zorn). …»."""
    ps = extraer("Teorema. La suma de dos pares es par.\nDemostración. 2a + 2b = 2(a + b). ∎\n\n"
                 "Lema (Euclides). Si p divide a ab, divide a uno.\nDem. Bézout. ∎\n\n"
                 "Teorema. El producto de dos pares es par.\nDem. 2a · 2b = 2(2ab). ∎\n")
    assert [p.tipo for p in ps] == ["teorema", "lema", "teorema"]
    assert all(p.enunciado and p.prueba for p in ps) and "producto" in ps[2].enunciado


def test_un_teorema_sin_numero_en_medio_de_una_frase_no_es_un_encabezado():
    ps = extraer("Lema 1. Todo grupo cíclico es abeliano.\nDemostración. Se sigue del\nteorema. "
                 "Además, el\nTeorema de Lagrange da el orden. ∎\n")
    assert len(ps) == 1 and "Lagrange" in ps[0].prueba


@pytest.mark.parametrize("fin", ["□", "∎", "QED", "Q.E.D.", "L.Q.Q.D.", "l.q.q.d.", "c.q.d.", "C.Q.F.D.",
                                 "w.z.b.w.", "⊓⊔"])
def test_los_fines_de_prueba(fin):
    ps = extraer("Teorema 1. 2 es par.\nDemostración. 2 = 2 · 1. %s\nAhora, otra sección.\n" % fin)
    assert "otra sección" not in ps[0].prueba, fin


def test_se_citan_los_teoremas_del_documento_aunque_la_prueba_vaya_pegada():
    ps = [p.a_dict() for p in extraer(TEXTO % ("Dem.", "Dem."))]
    assert [t for t, _e in enunciados_citados(ps[1]["prueba"], ps, ps[1])] == ["Teorema 1"]


# ── lo que se copia de un PDF ────────────────────────────────────────────────
@pytest.mark.parametrize("mencion,citados", [
    ("Por los Teoremas 1 y 2.", ["1", "2"]), ("By Theorems 1, 2 and 3.", ["1", "2", "3"]),
    ("Voir les Théorèmes 1 et 3.", ["1", "3"]), ("Nach den Sätzen 2 und 3.", ["2", "3"]),
    ("Por el Teorema 1 y 2 elementos.", ["1"]), ("By Theorems 1 and 2 of [AB].", [])])
def test_las_menciones_en_plural(mencion, citados):
    ps = extraer("".join("Teorema %d. Enunciado %d.\nDemostración. Trivial. □\n" % (i, i) for i in (1, 2, 3))
                 + "Lema 4. Algo.\nDemostración. %s □\n" % mencion)
    assert [t for t, _e in enunciados_citados(ps[3].prueba, ps, ps[3])] == ["Teorema " + c for c in citados]


def test_los_acentos_sueltos_van_a_su_letra():
    assert letras_enteras("Demostraci´on. Un n´umero, caracter´ıstica, espa˜nol, f¨ur, d`es, ¸c˜ao") == (
        "Demostración. Un número, característica, español, für, dès, ção")
    assert letras_enteras("deﬁnición inﬁnita, eﬃcient, ﬂujo") == "definición infinita, efficient, flujo"


@pytest.mark.parametrize("igual", [
    "Demostración. Sea f′(x) = x^2.", "usa `exact?` y `aesop`", "f´(x) y g´ también", "x² + y² = z²",
    "", "¿Qué es un grupo?"])
def test_lo_que_esta_bien_no_cambia(igual):
    assert letras_enteras(igual) == igual


def test_un_texto_pegado_con_acentos_sueltos_se_parte_igual():
    roto = (TEXTO % ("Demostraci´on.", "Demostraci´on.")).replace("ó", "´o").replace("ú", "´u")
    ps = extraer(roto)
    assert len(ps) == 2 and all(p.prueba for p in ps)
    # los `inicio` se miden sobre el texto limpio, y el contexto se corta de ese mismo
    assert texto_limpio(roto)[ps[1].inicio:].lstrip().startswith("Teorema 2")


# ── el fuente LaTeX ──────────────────────────────────────────────────────────
_PREAMBULO = r"""\documentclass{article}
\newtheorem{prop}{Proposici\'on}
\newtheorem{theo}{Th\'eor\`eme}
%s
\begin{document}
"""
_CUERPO = r"""\begin{prop}\label{suma} La suma de dos pares es par.\end{prop}
%s Sean $n=2a$ y $m=2b$. Entonces $n+m=2(a+b)$. %s
Ahora, otra cosa que no es de la prueba.
\begin{prop} El producto de dos pares es par.\end{prop}
%s Por la Proposici\'on~\ref{suma}. %s
\end{document}
"""


@pytest.mark.parametrize("declara,abre,cierra", [
    ("", r"\begin{proof}", r"\end{proof}"),
    ("", r"\begin{proof}[Demostraci\'on]", r"\end{proof}"),
    (r"\newenvironment{dem}{\noindent\textbf{Demostraci\'on.} }{\hfill$\square$}",
     r"\begin{dem}", r"\end{dem}"),
    (r"\newtheorem*{sol}{Soluci\'on}", r"\begin{sol}", r"\end{sol}"),
    (r"\newcommand{\dem}{\noindent  {\it Demostraci\'on. }}", r"\dem", r"\hfill $\Box$"),
    (r"\def\dem{\noindent{\bf Dem.} }\newcommand{\fin}{\hfill$\blacksquare$}", r"\dem ", r"\fin"),
    ("", r"\noindent\textbf{Demostraci\'on.}", r"\qed"),
    ("", r"{\it Prueba.}", r"$\square$"),
    ("", r"\textit{Proof}.", r"\rule{2mm}{2mm}"),
])
def test_las_pruebas_de_un_latex(declara, abre, cierra):
    ps = extraer(_PREAMBULO % declara + _CUERPO % (abre, cierra, abre, cierra), es_latex=True)
    assert [p.tipo for p in ps] == ["proposición"] * 2, ps
    assert "2(a+b)" in ps[0].prueba and "otra cosa" not in ps[0].prueba
    assert "Proposición" in ps[1].prueba and "otra cosa" not in ps[1].prueba
    assert [t for t, _e in enunciados_citados(ps[1].prueba, ps, ps[1])]


def test_una_orden_que_no_abre_una_prueba():
    r"""`\dim` lleva «dim» en su definición y no empieza ninguna demostración."""
    ps = extraer(_PREAMBULO % r"\newcommand{\dimk}{\operatorname{dim}_k}"
                 + r"\begin{prop} $\dimk V = 2$.\end{prop} Como $\dimk V$ es finita, sigue."
                 + r"\end{document}", es_latex=True)
    assert len(ps) == 1 and not ps[0].prueba


def test_un_latex_sin_entornos_se_lee_como_texto():
    ps = extraer(r"""\documentclass{article}\begin{document}
{\bf Teorema 1.} La suma de dos pares es par.

{\it Demostraci\'on.} $2a+2b=2(a+b)$. $\Box$

\textbf{Lema 2 (Euclides).} Si $p$ divide a $ab$, divide a uno.

\noindent\emph{Dem.} B\'ezout. \qed
\end{document}""", es_latex=True)
    assert [(p.tipo, p.nombre) for p in ps] == [("teorema", "1"), ("lema", "2")]
    assert "2(a+b)" in ps[0].prueba and "Bézout" in ps[1].prueba


def test_los_inicio_de_un_latex_son_del_texto_limpio():
    tex = _PREAMBULO % "" + _CUERPO % ((r"\begin{proof}", r"\end{proof}") * 2)
    for p in extraer(tex, es_latex=True):
        assert texto_limpio(tex, True)[p.inicio:].startswith(r"\begin{prop}")


def test_lo_que_no_se_imprime_no_se_lee():
    r"""28-12-2026, un artículo de álgebra: la versión vieja de la prueba seguía en el fuente,
    dentro de `\begin{comment}`, y se leía junto a la buena."""
    ps = extraer(_PREAMBULO % "" + r"""\begin{prop} $n^2$ es par.\end{prop}
\begin{proof}\begin{comment} Versión vieja: obvio. \end{comment}
Como $n = 2k$, $n^2 = 2(2k^2)$. \iffalse ¿seguro? \fi Ya está. \end{proof}
\iffalse \begin{prop} Descartada.\end{prop} \fi
\end{document}
\begin{prop} Detrás del final.\end{prop}""", es_latex=True)
    assert len(ps) == 1
    assert "2(2k^2)" in ps[0].prueba and "Ya está" in ps[0].prueba
    assert "vieja" not in ps[0].prueba and "seguro" not in ps[0].prueba
