# -*- coding: utf-8 -*-
"""La explicabilidad, en su propia sección de cada PDF (06-12-2026).

Petición del usuario: «Para mí esa parte es primordial que exista, porque la
herramienta es para los alumnos, y necesitan tener explicabilidad de qué es lo que se
hace. Me gustaría que esa explicabilidad tuviera su sección especial, cuando se arroje
el PDF, ya sea para la tarea de verificación de demostraciones, o para todas las otras
tareas». Estos tests fijan las dos cosas: que la sección está en cada PDF, y que lo que
dice sale del rastro y no se inventa.
"""
import re

import pytest

TITULO = "Explicabilidad"


def _rev(**cambios) -> dict:
    """Una revisión de texto pequeña, con la forma de `RevisionTexto.a_dict()`."""
    gasto_lectura = {"medido": True, "llamadas": 1, "entrada": 100, "salida": 50,
                     "dolares": 0.001, "modelos": {"claude-haiku-5-5": 1}, "compilados": 0,
                     "segundos_lean": 0.0}
    gasto_formal = dict(gasto_lectura, entrada=200, salida=80)
    rev = {
        "veredicto_prueba": "no_se_sigue", "veredicto_enunciado": "no_decidido",
        "resumen": "Un paso no se sigue: el p2.",
        "lectura": {"hipotesis": [{"id": "h1", "dice": "n es impar"}], "conclusion": "n² impar",
                    "pasos": [{"id": "p1", "clase": "obtiene", "afirma": "n = 2k + 1",
                               "cita": "sea n = 2k+1", "problemas": []},
                              {"id": "p2", "clase": "afirma", "afirma": "n² = 4k",
                               "cita": "luego n² = 4k", "problemas": ["la cita no está tal cual"]}],
                    "leidos": 300, "total": 300, "gasto": gasto_lectura},
        "formal": {"conclusion": "Odd (n ^ 2)",
                   "pasos": {"p2": {"id": "p2", "prop": "n ^ 2 = 4 * k"}},
                   "abstractos": [], "citados": [], "avisos": []},
        "decisiones": {
            "p1": {"id": "p1", "estado": "objeto", "certificado": False, "tactica": "",
                   "testigo": {}, "nota": "", "extra": []},
            "p2": {"id": "p2", "estado": "no_se_sigue", "certificado": True, "tactica": "",
                   "testigo": {"k": "1"}, "nota": "", "extra": []},
            "pegamento": {"id": "pegamento", "estado": "se_sigue", "certificado": True,
                          "tactica": "tauto", "testigo": {}, "nota": "", "extra": []}},
        "modulos": ["Mathlib.Tactic.Ring"], "fichero": "theorem paso_p2 : True := trivial",
        "composicion": "theorem por_tus_pasos : True := trivial", "motivo_composicion": "",
        "gasto": [gasto_formal], "segundos": 42.0, "avisos": [],
    }
    rev.update(cambios)
    return rev


_LEAN = {"veredicto": "incompleta", "resumen": "Tu prueba compila, pero deja 1 hueco.",
         "declaraciones": [{"visible": "uno", "nombre": "uno", "linea": 3, "hasta": 4,
                            "estado": "hueco", "axiomas": ["sorryAx"]}],
         "errores": [], "metas_de_huecos": {"4": "⊢ Even 2"}, "avisos": [],
         "lineas_puestas": 1, "segundos": 130.0}


# ── el rastro de una revisión, contado ──────────────────────────────────────
class TestLaExplicacionDeUnaRevision:

    def test_cuenta_el_proceso_en_su_orden(self):
        from nucleo.revisor.explicacion import explicar_revision
        e = explicar_revision(_rev(), {"titulo": "Lema 1", "tipo": "lema", "nombre": "1"})
        assert [p["clave"] for p in e["pasos"]] == [
            "extraer", "lectura", "formalizacion", "decidir", "certificar", "veredicto"]
        # sin números a mano en los títulos: los pone quien pinta (salían «2 · 1 · …»)
        assert not any(re.match(r"\d", p["titulo"]) for p in e["pasos"])

    def test_dice_lo_que_consta_y_nada_mas(self):
        from nucleo.revisor.explicacion import explicar_revision
        e = explicar_revision(_rev())
        por = {p["clave"]: p for p in e["pasos"]}
        assert "extraer" not in por                      # sin pieza, no se dice de dónde
        assert "1 hipótesis" in por["lectura"]["detalle"] and "2 pasos" in por["lectura"]["detalle"]
        assert any("la cita no está tal cual" in x for x in por["lectura"]["items"])
        assert any("Contraejemplo en p2: k = 1" == x for x in por["decidir"]["items"])
        # una línea por rótulo, con su unidad: «8 · Lean no lo decidió» parecía el paso 8
        # (20-12-2026)
        assert "«No se sigue: hay un contraejemplo»: 1 paso" in por["decidir"]["items"]
        assert not any(re.match(r"\d+ · ", x) for x in por["decidir"]["items"])
        assert any("que no se juzgan" in x for x in por["decidir"]["items"])
        # de lo que halló la sesión, no de todo (20-12-2026)
        assert por["certificar"]["items"][0] == ("El fichero confirmó los 2 hallazgos de la "
                                                 "sesión")
        assert "42 s" in por["decidir"]["respaldo"]

    def test_lo_que_no_se_hizo_va_con_su_motivo(self):
        from nucleo.revisor.explicacion import GENERALES, explicar_revision
        e = explicar_revision(_rev())
        nombres = [a["nombre"] for a in e["apagadas"]]
        for g in ("Que un modelo juzgue tu prueba", "La reparación y la cascada del chat"):
            assert g in nombres and g in GENERALES
        enlace = next(a for a in e["apagadas"] if a["nombre"] == "La pasada de enlace")
        assert "no usa nociones que Mathlib no tenga" in enlace["por_que"]
        assert all(a.get("por_que") for a in e["apagadas"])

    def test_la_pasada_de_enlace_se_cuenta_cuando_corrio(self):
        from nucleo.revisor.explicacion import explicar_revision
        f = dict(_rev()["formal"], abstractos=[{"nombre": "Compacto", "tipo": "Prop"}],
                 enlaces=[{"paso": "p2", "id": "enl_p2", "prop": "A → B",
                           "cita": "por compacidad"}] * 2,
                 enlaces_rechazados=[["p3", "no tipa"]])
        e = explicar_revision(_rev(formal=f))
        enl = next(p for p in e["pasos"] if p["clave"] == "enlace")
        assert enl["items"].count("Entró, para p2: por compacidad") == 1   # sin repetidos
        assert "No entró, para p3: no tipa" in enl["items"]
        assert not any(a["nombre"] == "La pasada de enlace" for a in e["apagadas"])

    def test_el_gasto_no_cuenta_dos_veces_la_lectura(self):
        """Por la página la lectura se paga aparte y no está en `gasto`; por
        `revisar_texto` sin lectura, sí está: en los dos casos se cuenta una vez."""
        from nucleo.revisor.explicacion import explicar_revision
        aparte = explicar_revision(_rev())["coste"]
        rev = _rev()
        rev["gasto"] = [rev["lectura"]["gasto"]] + rev["gasto"]
        dentro = explicar_revision(rev)["coste"]
        assert aparte["llamadas"] == dentro["llamadas"] == 2
        assert aparte["entrada"] == dentro["entrada"] == 300

    def test_una_lectura_que_fallo_lo_dice_y_no_sigue(self):
        from nucleo.revisor.explicacion import explicar_revision
        e = explicar_revision({"veredicto_prueba": "no_se_pudo", "veredicto_enunciado":
                               "no_decidido", "lectura": {"error": "JSON roto"}, "formal": {},
                               "decisiones": {}})
        assert [p["clave"] for p in e["pasos"]] == ["lectura"]
        assert "JSON roto" in e["pasos"][0]["detalle"]

    def test_el_camino_lean_no_usa_modelo_y_cuenta_sus_compilados(self):
        from nucleo.revisor.explicacion import explicar_revision_lean
        e = explicar_revision_lean(_LEAN)
        assert e["coste"]["llamadas"] == 0 and e["coste"]["compilados"] == 2
        assert "import Mathlib" in e["pasos"][0]["detalle"]
        assert any("Ningún modelo" in a["nombre"] for a in e["apagadas"])
        # la que se rechaza antes de compilar no trae declaraciones
        r = dict(_LEAN, veredicto="rechazada", metas_de_huecos={}, declaraciones=[])
        e = explicar_revision_lean(r)
        assert e["coste"]["compilados"] == 0
        assert "no se compila ni se revisa" in e["pasos"][0]["detalle"]

    def test_el_orden_que_se_cuenta_esta_junto_al_que_se_sigue(self):
        """El orden para el alumno vive en `decidir.py`, al lado del docstring que dice
        el orden de verdad: nueve intentos, del ¿tipa? al «Lean no lo decidió», tres filas
        que no son intentos (lo que se hace después, las definiciones, el tiempo) y la prueba que
        escribe el modelo (28-12-2026), que solo se pide con las definiciones en Lean."""
        from nucleo.revisor import decidir
        from nucleo.revisor.explicacion import INTRO_ORDEN
        orden = decidir.ORDEN_EN_PALABRAS
        assert len(orden) == 13
        assert "el modelo escribe una prueba" in orden[12][0] and "La 13 solo se hace" in INTRO_ORDEN
        assert "«%s»" % decidir.ESTADOS["se_sigue_con_prueba"][1] in orden[12][1]
        assert "tipa" in orden[0][0] and "no lo decidió" in orden[8][1]
        assert "8. nada" in decidir.__doc__ and "0. ¿tipa?" in decidir.__doc__
        assert "10 a 12 no son intentos" in INTRO_ORDEN

    def test_el_orden_cuenta_lo_que_no_es_culpa_del_paso(self):
        """20-12-2026: el módulo que faltaba se busca antes de decir «No se pudo escribir»; una
        definición que además afirma no sale nunca «No se sigue»; a deshora, tampoco."""
        from nucleo.revisor import decidir
        orden = decidir.ORDEN_EN_PALABRAS
        assert "Mathlib entera" in orden[0][1] and "si ni así" in orden[0][1]
        assert "define" in orden[10][0] and "nunca «No se sigue»" in orden[10][1]
        assert "tiempo" in orden[11][0] and "nunca «No se sigue»" in orden[11][1]
        # las etiquetas, las mismas que ve el alumno en la fila del paso
        for fila, estado in ((10, "objeto"), (10, "no_decidido"), (11, "no_se_miro")):
            assert "«%s»" % decidir.ESTADOS[estado][1] in orden[fila][1], estado


# ── el PDF de una revisión ──────────────────────────────────────────────────
class TestElPdfDeUnaRevision:

    def test_tiene_su_seccion_de_explicabilidad(self):
        from nucleo.revisor.informe import InformeDeRevision
        tex = InformeDeRevision("p.pdf", [({"titulo": "Lema 1", "tipo": "lema", "nombre": "1"},
                                           _rev())], gasto="Lo que gastó todo: poco.").tex()
        assert len(re.findall(r"(?m)^\\section\{Explicabilidad", tex)) == 1
        for frase in ("Quién hace qué con una prueba escrita", "Cómo decide Lean un paso",
                      "Lo que se hizo con tu prueba", "Lo que no se hace en ninguna revisión",
                      "Lo que costó", "Palabras de este informe", "Lo que gastó todo: poco."):
            assert frase in tex, frase
        # la explicabilidad va al final, detrás de la prueba
        assert tex.index("Explicabilidad") > tex.index("Paso a paso")

    def test_con_varias_pruebas_lo_general_va_una_vez(self):
        from nucleo.revisor.informe import InformeDeRevision
        tex = InformeDeRevision("p.pdf", [({"titulo": "Lema 1"}, _rev()),
                                          ({"titulo": "Lema 2"}, _rev())]).tex()
        assert tex.count("Que un modelo juzgue tu prueba") == 1
        assert "Lo que se hizo con Lema 1" in tex and "Lo que se hizo con Lema 2" in tex
        assert tex.count("Lo que costó esta prueba") == 2

    def test_el_camino_lean_tambien(self):
        from nucleo.revisor.informe import InformeDeRevision
        tex = InformeDeRevision("p.lean", [], _LEAN).tex()
        assert "Quién hace qué con una prueba en Lean" in tex
        assert "Lo que se hizo con tu código" in tex
        assert "ninguna llamada al modelo" in tex

    def test_el_camino_lean_no_firma_con_ningun_modelo(self):
        """Una prueba que ya viene en Lean no usa modelo: la cabecera decía «modelo:
        <el elegido en el panel>» y la explicabilidad, «Ningún modelo» (10-12-2026)."""
        from nucleo.revisor.informe import InformeDeRevision
        inf = InformeDeRevision("p.lean", [], _LEAN, modelo="claude-haiku-5-5")
        assert inf._modelos() == ""
        assert "claude-haiku-5-5" not in inf.tex()

    def test_la_fila_de_la_biblioteca_dice_sus_tres_resultados(self):
        """`_por_la_biblioteca` da tres estados según lo que use el término que
        encontró la búsqueda; la fila del orden solo anunciaba uno (10-12-2026)."""
        from nucleo.revisor import decidir
        pregunta, dice = decidir.ORDEN_EN_PALABRAS[5]
        assert "Mathlib" in pregunta
        for estado in ("se_sigue_con_lema", "se_sigue_usando", "cierto_biblioteca"):
            assert decidir.ESTADOS[estado][1] in dice, estado

    def test_el_orden_cuenta_lo_que_cambia_con_nociones_abstractas(self):
        """Con nociones abstractas `decidir_afirmacion` no busca en Mathlib ni prueba
        valores: busca un contramodelo y da «No se sigue de lo que citas». La tabla
        contaba el mismo orden para todos los pasos (11-12-2026)."""
        from nucleo.revisor import decidir
        assert "abstracta" in decidir.ORDEN_EN_PALABRAS[5][0]
        pregunta, dice = decidir.ORDEN_EN_PALABRAS[6]
        assert "contramodelo" in pregunta
        assert decidir.ESTADOS["no_se_sigue_de_lo_citado"][1] in dice
        assert "abstracta" in decidir.ORDEN_EN_PALABRAS[7][0]
        assert "CONTRAMODELO" in decidir.__doc__
        # y la frase de encima de la tabla no lo contradice
        from nucleo.revisor.explicacion import INTRO_ORDEN
        assert "todos los pasos" not in INTRO_ORDEN and "abstractas" in INTRO_ORDEN

    def test_la_pasada_de_enlace_dice_cuantas_llamadas_puede_hacer(self):
        """Dos vueltas de `pedir_enlaces`, cada una con el reintento de `pedir_json`:
        hasta 4 llamadas. La fila decía «1 llamada más (y otra si no sirvió)»
        (11-12-2026)."""
        from nucleo.revisor.explicacion import ETAPAS_TEXTO
        fila = [e for e in ETAPAS_TEXTO if e[0].startswith("Unir pasos")]
        assert len(fila) == 1
        # «no sirve» se confundía con «lo que no sirvió», que va justo antes, y
        # `pedir_json` solo reintenta si la respuesta no se puede leer
        assert "otra" in fila[0][3] and "2 si la respuesta no se puede leer" in fila[0][3]

    def test_sin_latex_tambien_lleva_la_explicabilidad(self, monkeypatch):
        fitz = pytest.importorskip("fitz")
        from nucleo.revisor import informe
        monkeypatch.setattr(informe, "lualatex", lambda: None)
        pdf = informe.pdf_de_la_revision("p.pdf", [({"titulo": "Lema 1"}, _rev())])
        t = " ".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))
        assert "EXPLICABILIDAD" in t and "Lean decidió cada paso" in t

    def test_la_pagina_ensena_la_misma_explicacion(self):
        from pathlib import Path
        f = (Path(__file__).resolve().parents[1] / "pages" / "2_Verificador.py").read_text(
            encoding="utf-8")
        assert '_pinta_explicabilidad(explicar_revision(rev, p), "esta prueba")' in f
        assert '_pinta_explicabilidad(explicar_revision_lean(r), "tu código")' in f


# ── el PDF de una consulta y el del documento ───────────────────────────────
class TestLosDemasPdf:

    def test_la_consulta_junta_su_explicabilidad_en_una_seccion(self):
        from nucleo.utils import informe_pdf as ip
        explic = {"pasos": [{"clave": "idioma", "titulo": "Tu pregunta", "detalle": "Se tradujo.",
                             "items": [], "respaldo": ""}],
                  "apagadas": [{"nombre": "lazo", "que_hace": "x", "por_que": "y"}],
                  "coste": {"medido": True, "llamadas": 1, "entrada": 1, "salida": 1}}
        tex = ip.Informe("¿2 + 2 = 4?", "Sí.", explic=explic).tex()
        assert len(re.findall(r"(?m)^\\section\{Explicabilidad", tex)) == 1
        # lo de antes, dentro y un nivel más abajo
        for sub in ("Cómo se llegó a esta respuesta, paso a paso", "Qué no se usó, y por qué",
                    "Lo que costó", "Palabras de este informe"):
            assert "\\subsection{%s}" % sub in tex, sub
            assert "\\section{%s}" % sub not in tex, sub
        assert tex.index("\\section{Explicabilidad") > tex.index("\\section{La respuesta}")

    def test_consultores_no_dice_que_busco_en_el_grafo(self):
        from nucleo.utils import informe_pdf as ip
        explic = {"pasos": [{"clave": "x", "titulo": "t", "detalle": "d", "items": [],
                             "respaldo": ""}]}
        tex = ip.Informe("q", "r", explic=explic, origen="consultores").tex()
        assert "qué buscó en su grafo" not in tex and "Qué escribió el modelo" in tex

    def test_bajar_un_nivel_solo_toca_las_ordenes_de_seccion(self):
        from nucleo.utils.informe_pdf import bajar_un_nivel
        t = "\\section{A}\ntexto con \\section{dentro}\n\\subsection*{B}"
        assert bajar_un_nivel(t) == "\\subsection{A}\ntexto con \\section{dentro}\n\\subsubsection*{B}"

    def test_el_resumen_del_documento_tiene_su_explicabilidad(self):
        from datetime import datetime
        from nucleo.utils.informe_pdf import ResumenDelDocumento
        r = ResumenDelDocumento("paper.pdf", [{"enunciado": {"numero": 1, "enunciado": "x"},
                                               "veredicto": "verificado"}],
                                [{"donde": "Def. 1", "enunciado": "y", "nota": "sin definir"}],
                                "claude-haiku-5-5", datetime(2026, 12, 6),
                                {"medido": True, "llamadas": 2}, {"1": 2})
        tex = r.tex()
        assert "\\section*{Explicabilidad" in tex and "Quién hace qué" in tex
        assert "Sacar los enunciados del documento" in tex
        assert tex.index("Explicabilidad") < tex.index("Lo que no se formalizó, y por qué")

    def test_el_pdf_sin_latex_de_una_consulta_lleva_la_explicabilidad(self):
        fitz = pytest.importorskip("fitz")
        pytest.importorskip("fpdf")
        from nucleo.explicabilidad import en_texto_plano
        from nucleo.utils.pdf_export import generate_pdf
        explic = {"pasos": [{"clave": "x", "titulo": "Lo que se buscó", "detalle": "Nada.",
                             "items": ["uno"], "respaldo": ""}]}
        pdf = generate_pdf("q", "r", explicabilidad=en_texto_plano(explic))
        t = " ".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))
        assert "Explicabilidad" in t and "Lo que se buscó" in t
