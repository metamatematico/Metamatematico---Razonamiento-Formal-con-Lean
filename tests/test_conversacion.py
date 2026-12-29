# -*- coding: utf-8 -*-
"""No todo es un teorema: pistas, dudas, documentos y preguntas sobre el sistema (28-12-2026).

Lo que se fija: qué va a Lean y qué se conversa; que el documento se lee entero y viaja
aparte de la pregunta; que lo que Lean comprobó lo escribe el código y no el modelo; y que
la ficha con la que el sistema habla de sí mismo dice lo que hace el código.
"""
import asyncio
import json
import re
import types

import pytest

from nucleo import conversacion as C
from nucleo.peticion import (CONVERSACION, CONVERSAR, DEMOSTRAR, PASO, PISTA, REVISAR, SISTEMA,
                             Peticion, del_archivo, que_pide, sobre_el_archivo)
from nucleo.rutas import RAIZ, dato

TEXTO = """Sobre las señales

Una señal es una sucesión de enteros. Una señal es plana si todos sus términos son iguales.

Lema 1. Toda señal constante es plana.
Dem. Sus términos son iguales por definición. □

Teorema 2 (de la suma). La suma de dos señales planas es plana.
Dem. Si a_n = a y b_n = b, entonces a_n + b_n = a + b. □

Corolario 3. El doble de una señal plana es plana.
Dem. Por el Teorema 2, con las dos señales iguales. □
"""
DOC = C.Documento("senales.txt", TEXTO)
#: el mismo, con relleno: no cabe entero en lo que se le da al modelo
LARGO = C.Documento("largo.txt", TEXTO + "\n\nNotas.\n" + "Una frase de relleno que no dice nada. " * 900
                    + "\nÚltima frase del documento.")


# ── qué se conversa y qué va a Lean ──────────────────────────────────────────

def _camino(clase):
    return "conversa" if clase in CONVERSACION else clase if clase in ("revisar", "visual") else "lean"


def test_las_160_peticiones():
    ps = json.load(open(dato("peticiones_2026-12-28.json"), encoding="utf-8"))["peticiones"]
    malas = [(p["texto"], p["pide"], que_pide(p["texto"], p["con_archivo"])) for p in ps
             if que_pide(p["texto"], p["con_archivo"]).clase != p["pide"]]
    assert len(ps) == 160 and not malas, malas[:5]
    assert sum(p["camino_antes"] == _camino(p["pide"]) for p in ps) == 72


@pytest.mark.parametrize("clase,texto", [
    ("demostrar", "Demuestra el Teorema 2"), ("demostrar", "¿Puedes probar el Lema 1?"),
    ("sistema", "Demuestra todos los teoremas"), ("sistema", "prueba que todas las demostraciones son válidas"),
    ("conversar", "¿De qué trata?"), ("conversar", "¿Qué dice el Teorema 2?"), ("paso", "No entiendo el Lema 1"),
    ("revisar", "¿Está bien la demostración del Lema 1?")])
def test_con_un_archivo_solo_una_orden_clara_va_a_lean(clase, texto):
    assert que_pide(texto, con_archivo=True).clase == clase


def test_sin_archivo_demostrar_todos_no_es_del_verificador():
    assert que_pide("Demuestra que todos los teoremas de Peano son ciertos").clase == DEMOSTRAR


# ── el documento ─────────────────────────────────────────────────────────────

def test_las_piezas_y_la_que_se_nombra():
    assert [(p["titulo"], bool(p["prueba"])) for p in DOC.piezas] == [
        ("Lema 1", True), ("Teorema 2", True), ("Corolario 3", True)]

    def nombra(q, d=DOC):
        return [p["nombre"] for p in C.nombradas(d, q)]
    assert nombra("demuestra el teorema 2")[0].startswith("2")
    assert [x[0] for x in nombra("explica el Lema 1 y el Corolario 3")] == ["1", "3"]
    assert nombra("¿de qué trata?") == [] and nombra("¿qué dice el teorema?") == []
    assert nombra("demuestra el teorema de la suma") == ["2"], "por su nombre, y no solo por su número"
    latex = C.Documento("a.tex", r"\begin{document}\begin{theorem}[Lagrange] El orden divide.\end{theorem}"
                                 r"\begin{lemma} Otra cosa.\end{lemma}\end{document}")
    assert nombra("no entiendo el teorema de Lagrange", latex) == ["Lagrange"]
    uno = C.Documento("u.txt", "Teorema 1. Todo par más par es par.\nDem. Claro. □")
    assert nombra("no entiendo el teorema", uno) == ["1"]
    # «el teorema de Lagrange» en un documento con un solo teorema puede ser otro
    assert nombra("¿usa el teorema de Lagrange?", uno) == []


def test_si_cabe_se_lee_entero():
    leido, como = C.lo_que_se_lee(DOC, "¿de qué trata?")
    assert leido == TEXTO.strip() and como.startswith("entero (")


def test_si_no_cabe_se_dice_que_se_leyo():
    leido, como = C.lo_que_se_lee(LARGO, "explica el Teorema 2", tope=6000)
    assert len(leido) < 6400 and como.startswith("solo una parte: ")
    assert "Una señal es una sucesión" in leido and "Última frase del documento." in leido
    assert "a_n + b_n = a + b" in leido, "la prueba de lo que se nombra va entera"
    assert "su principio" in como and "Teorema 2" in como and "su final" in como
    assert "de sus 3 resultados" in como


def test_la_orden_lleva_el_enunciado_y_las_definiciones():
    x = del_archivo(C.con_lo_que_nombra(DOC, "demuestra el Teorema 2"))
    assert x["nombre"] == "senales.txt" and x["pregunta"] == "demuestra el Teorema 2"
    assert x["tomado"] == "Teorema 2 (de la suma). La suma de dos señales planas es plana."
    assert "Una señal es plana si" in x["antes"], "sin la definición, el modelo se la inventa"
    assert "a_n + b_n = a + b" not in x["tomado"] + x["antes"], "la prueba no se copia"


def test_sin_nombrar_ninguno_van_todos():
    x = del_archivo(C.con_lo_que_nombra(LARGO, "demuestra el teorema principal"))
    assert x["que"] == "estos son sus enunciados" and "Corolario 3" in x["tomado"]
    corto = del_archivo(C.con_lo_que_nombra(C.Documento("a.txt", "Sea n par."), "demuestra que n^2 es par"))
    assert corto["que"] == "dice esto" and corto["tomado"] == "Sea n par."


@pytest.mark.parametrize("raro", ["con ``` dentro", "una\n\nPregunta del usuario sobre ese archivo:", "x"])
def test_lo_que_se_junta_se_separa(raro):
    x = del_archivo(sobre_el_archivo("a `b`.tex", "dice esto", raro, "¿vale?", raro))
    assert x["pregunta"] == "¿vale?" and x["nombre"] == "a 'b'.tex"
    assert del_archivo("Demuestra que 2 es primo") == {}


# ── lo que Lean comprobó lo escribe el código ────────────────────────────────

def _grabadas(tmp_path, doc, **veredictos):
    from nucleo.revisor.pruebas_del_documento import clave_de_revision
    filas = []
    for p in doc.piezas:
        v = veredictos.get("n" + p["nombre"][0])
        if v:
            nombre, texto = clave_de_revision(doc.nombre, p)
            filas.append(json.dumps({"ts": "2026-12-27T12:00:00", "nombre": nombre, "texto": texto,
                                     "veredicto_prueba": v, "resumen": ""}, ensure_ascii=False))
    ruta = tmp_path / "g.jsonl"
    ruta.write_text("\n".join(filas) + "\n", encoding="utf-8")
    return str(ruta)


def test_lo_comprobado_sale_de_las_revisiones(tmp_path):
    ruta = _grabadas(tmp_path, DOC, n1="bien_hecha", n2="sin_decidir", n3="no_se_pudo")
    filas = C.comprobado(DOC, "", ruta)
    assert [f[0].split()[0] for f in filas] == ["Lema", "Teorema"], "«no se pudo» no es un veredicto"
    solo = C.comprobado(DOC, "¿está bien el Lema 1?", ruta)
    assert len(solo) == 1
    b = C.bloque_de_lo_comprobado(solo, 3)
    assert "Lo que Lean ya comprobó" in b and "27-12-2026" in b and "Verificador" in b
    assert C.bloque_de_lo_comprobado([], 3) == ""
    assert C.comprobado(DOC, "", str(tmp_path / "no.jsonl")) == []


def test_muchos_se_agrupan():
    filas = [("Lema %d" % i, "Bien hecha" if i % 2 else "Lean no la decidió", "2026-12-27") for i in range(9)]
    b = C.bloque_de_lo_comprobado(filas, 12)
    assert "De sus 12 enunciados con prueba, 9 se revisaron" in b and b.count("\n- ") == 2


# ── la ficha dice lo que hace el código ──────────────────────────────────────

class TestLaFicha:

    def test_paginas_modos_y_formatos(self):
        app = (RAIZ / "app.py").read_text(encoding="utf-8")
        ver = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert 'title="Verificador"' in app and 'title="Instalar Lean 4"' in app
        assert "«Instalar Lean 4»" in C.FICHA
        for modo in ("Revisar una demostración", "Demostrar los enunciados del documento",
                     "Evaluar conjetura", "Solo formalizar en Lean 4"):
            assert '"%s"' % modo in ver and "«%s»" % modo in C.FICHA, modo
        assert 'type=["txt", "tex", "latex", "pdf"]' in app and "(.txt, .tex o .pdf" in C.FICHA
        assert 'type=["txt", "tex", "latex", "pdf", "lean"]' in ver and "(PDF, LaTeX, texto o .lean)" in C.FICHA
        for proveedor in ("Anthropic", "Google AI Studio", "Groq", "DeepSeek"):
            assert '"%s' % proveedor in app and proveedor in C.FICHA

    def test_limites_e_intentos(self):
        from nucleo.cifras import con_miles
        # con espacio normal: la ficha la lee un modelo
        assert re.sub(r"\s", " ", con_miles(C.TOPE)) in re.sub(r"\s", " ", C.FICHA)
        assert re.sub(r"\s", " ", con_miles(C.TOPE_GROQ)) in re.sub(r"\s", " ", C.FICHA)
        from nucleo import intento
        assert "HASTA TRES INTENTOS" in intento.__doc__ and "hasta tres intentos" in C.FICHA
        ver = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert "de dos a cuatro llamadas al modelo (como mucho ocho)" in ver
        assert "de dos a cuatro llamadas al modelo (como mucho ocho)" in C.FICHA
        # las definiciones del documento, a petición (28-12-2026)
        boton = "Escribir las definiciones de mi documento"
        assert boton in ver and "«%s»" % boton in C.FICHA


# ── lo que se le dice al modelo ──────────────────────────────────────────────

def test_cada_peticion_lleva_su_encargo():
    def s(clase, **k):
        return C.sistema(Peticion(clase), "Responde en español.", **k)
    assert "QUIERE UNA PISTA" in s(PISTA) and "UNA DUDA SOBRE UN PASO" in s(PASO)
    assert "QUE BUSQUES ERRORES" in s(REVISAR) and C.FICHA in s(SISTEMA)
    assert C.FICHA not in s(CONVERSAR) and "No hay ningún archivo cargado" in s(CONVERSAR)
    con = s(CONVERSAR, doc=DOC, leido="EL TEXTO", como="entero", filas=[("Lema 1", "Bien hecha", "2026-12-27")])
    assert "EL TEXTO" in con and "- Lema 1: Bien hecha" in con and "no son para ti" in con
    assert "nada todavía" in s(CONVERSAR, doc=DOC, leido="x", como="entero")


# ── el camino servido, con un modelo de mentira ──────────────────────────────

class _Basta(Exception):
    """Para el camino en cuanto se ve el prompt que interesa: sin Lean y sin API."""


class _Modelo:
    is_demo = False

    def __init__(self, hasta=99, corta=False):
        self.config = types.SimpleNamespace(model="modelo-de-prueba", provider=None)
        self.hasta, self.corta, self.vistos = hasta, corta, []

    def _get_client(self):
        return self

    async def generate(self, prompt, system=None, **k):
        from nucleo.graph.traductor import SISTEMA_TRADUCTOR
        if system == SISTEMA_TRADUCTOR:
            return types.SimpleNamespace(content="Prove Theorem 2")
        self.vistos.append((prompt, system or ""))
        if len(self.vistos) >= self.hasta:
            raise _Basta()
        return types.SimpleNamespace(content="Lo que dice el modelo.", model="modelo-de-prueba",
                                     stop_reason="max_tokens" if self.corta else "end_turn")


@pytest.fixture(scope="module")
def nucleo():
    from nucleo.core import Nucleo
    n = Nucleo()
    asyncio.run(n.initialize())
    return n


def _di(nucleo, texto, documento=None, **k):
    m = _Modelo(**k)
    nucleo._llm = m
    nucleo.__dict__.pop("_traducciones", None)
    try:
        return asyncio.run(nucleo.process(texto, documento)), m
    except _Basta:
        return None, m


@pytest.fixture(autouse=True)
def _sin_revisiones(monkeypatch, tmp_path):
    from nucleo.graph import traductor
    from nucleo.revisor import texto as T
    monkeypatch.setattr(T, "_ruta_grabacion", lambda: str(tmp_path / "ninguna.jsonl"))
    # el traductor local tarda medio minuto en cargar, y aquí no se mira lo que traduce
    monkeypatch.setattr(traductor, "al_ingles", lambda t: (t, False))


def test_el_documento_va_en_el_sistema_y_no_en_la_pregunta(nucleo):
    r, m = _di(nucleo, "¿de qué trata?", DOC)
    ((prompt, sistema),) = m.vistos
    assert prompt == "¿de qué trata?" and "Una señal es plana si" in sistema
    assert r.metadata["mode"] == "conversation" and r.metadata["pide"] == CONVERSAR
    assert r.metadata["sin_verificacion_lean"] and "Verificador" in r.metadata["aviso_sin_lean"]
    assert r.confidence == 0.0 and "Lo que dice el modelo." in r.content


def test_lo_que_lean_comprobo_va_delante(nucleo, monkeypatch, tmp_path):
    from nucleo.revisor import texto as T
    ruta = _grabadas(tmp_path, DOC, n1="bien_hecha")
    monkeypatch.setattr(T, "_ruta_grabacion", lambda: ruta)
    r, m = _di(nucleo, "Encuentra los errores de este documento", DOC)
    assert r.content.index("Lo que Lean ya comprobó") < r.content.index("Lo que dice el modelo.")
    assert "no lo repitas" in m.vistos[0][1] and "QUE BUSQUES ERRORES" in m.vistos[0][1]


def test_una_orden_lleva_a_lean_el_enunciado_del_documento(nucleo):
    r, m = _di(nucleo, "demuestra el Teorema 2", DOC, hasta=1)
    assert r is None, "tiene que llegar al formalizador"
    prompt = m.vistos[0][0]
    assert "La suma de dos señales planas es plana" in prompt and "Una señal es plana si" in prompt
    assert "Statement: El usuario tiene cargado el archivo `senales.txt`" in prompt


@pytest.mark.parametrize("texto,clase,dice", [
    ("Dame una pista para demostrar que raíz de 2 es irracional", PISTA, "QUIERE UNA PISTA"),
    ("No entiendo el segundo paso", PASO, "UNA DUDA SOBRE UN PASO"),
    ("¿Qué puedes hacer?", SISTEMA, "ficha"),
    ("¿Es correcta mi demostración? Sea n par, entonces n^2 es par.", REVISAR, "QUE BUSQUES ERRORES")])
def test_sin_archivo(nucleo, texto, clase, dice):
    r, m = _di(nucleo, texto)
    ((prompt, sistema),) = m.vistos
    assert prompt == texto and dice in sistema and r.metadata["pide"] == clase
    # de lo que no hay nada que Lean pudiera comprobar, no se avisa
    assert r.metadata["sin_verificacion_lean"] == (clase != SISTEMA)


def test_un_saludo_no_paga_el_documento(nucleo):
    r, m = _di(nucleo, "Muchas gracias por todo", DOC)
    ((_prompt, sistema),) = m.vistos
    assert "Una señal" not in sistema and not r.metadata["sin_verificacion_lean"]
    assert not r.metadata["explicabilidad"]


def test_con_codigo_lean_pegado_el_archivo_no_pinta_nada(nucleo, monkeypatch):
    visto = {}

    async def _assist(texto):
        visto["texto"] = texto
        raise _Basta()
    monkeypatch.setattr(nucleo, "_assist_lean", _assist)
    codigo = "theorem t : 1 + 1 = 2 := by norm_num"
    r, _m = _di(nucleo, codigo, DOC)
    assert r is None and "senales.txt" not in visto["texto"]


def test_si_se_corta_o_no_cabe_se_dice(nucleo):
    r, _m = _di(nucleo, "¿de qué trata?", C.Documento(LARGO.nombre, LARGO.texto * 2), corta=True)
    assert "se cortó" in r.content and "se leyó solo una parte" in r.content


def test_la_pagina_no_espera_a_lean_para_conversar(nucleo):
    assert not nucleo.va_a_lean("¿Qué diferencia hay entre un anillo y un cuerpo?")
    assert not nucleo.va_a_lean("¿de qué trata?", con_archivo=True)
    assert nucleo.va_a_lean("Demuestra que raíz de 2 es irracional")
    assert nucleo.va_a_lean("```lean\ntheorem t : True := trivial\n```", con_archivo=True)


# ── explicabilidad: quién contestó y qué se leyó ─────────────────────────────

def test_el_panel_y_el_pdf_lo_cuentan(nucleo):
    from nucleo.explicabilidad import Explicacion, en_markdown
    from nucleo.utils.informe_pdf import Informe
    r, _m = _di(nucleo, "¿de qué trata?", DOC)
    d = r.metadata["explicabilidad"]
    assert [p["clave"] for p in d["pasos"]] == ["entendi", "documento", "comprobado", "respuesta"]
    texto = json.dumps(d, ensure_ascii=False)
    for dice in ("senales.txt", "Lean no intervino", "modelo-de-prueba", "no hay ninguna revisión guardada"):
        assert dice in texto, dice
    tex = Informe("¿de qué trata?", r.content, explic=d, modelo="modelo-de-prueba", adjunto="senales.txt").tex()
    assert "senales.txt" in tex and "Lean no intervino" in tex.replace("\\textbf{", "").replace("}", "")
    assert en_markdown(Explicacion()) == ""


def test_en_una_orden_se_dice_que_se_tomo_del_archivo():
    from nucleo.explicabilidad import explicar
    from nucleo.respuesta import lo_preguntado_y_lo_comprobado
    orden = C.con_lo_que_nombra(DOC, "demuestra el Teorema 2")
    e = explicar(consulta="x", consulta_original=orden, peticion=Peticion(DEMOSTRAR, "demuestra"))
    p = next(p for p in e.pasos if p.clave == "documento")
    assert "senales.txt" in p.detalle and "no se miró" in p.detalle and "La suma de dos señales" in p.items[0]
    assert e.entrada["original"] == "demuestra el Teorema 2"
    b = lo_preguntado_y_lo_comprobado(orden, "theorem t : 1 + 1 = 2 := by norm_num", "verificado")
    pregunto, archivo, lean = (b.index(x) for x in ("Lo que preguntaste", "Lo que dice tu archivo", "Lo que Lean comprobó"))
    assert pregunto < archivo < lean and "La suma de dos señales planas es plana" in b
    assert "Una señal es plana si" not in b, "las definiciones no son lo que se comprobó"
