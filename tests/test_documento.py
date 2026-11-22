# -*- coding: utf-8 -*-
"""El Verificador con un documento entero: sacar sus enunciados y demostrarlos uno a uno.

17-11-2026: el usuario subió un paper y el Verificador mandaba sus primeros 3 000
caracteres —título, resumen e índice— y pedía «el enunciado principal», que el
camino del chat formaliza en UN bloque de Lean. Lo que se fija aquí:

  · se lee el documento entero, no los primeros 3 000 caracteres;
  · la respuesta del modelo se lee aunque venga con adornos, y lo roto se dice;
  · cada enunciado va por `Nucleo.demostrar`, que formaliza y demuestra siempre,
    sin historial ni llenado de huecos;
  · el Verificador tiene el modo, el primero de la lista.
"""
import asyncio
import json
import pathlib
import types

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestLeerElDocumento:

    def test_se_lee_entero_y_no_los_primeros_3000(self):
        from nucleo import documento as doc
        texto = "x" * 2_000 + "Definición 3.1 de la categoría P." + "y" * 20_000
        prompt, leidos = doc.prompt_de_extraccion(texto, "paper.pdf")
        assert leidos == len(texto) and "Definición 3.1" in prompt
        _, leidos = doc.prompt_de_extraccion("z" * (doc.LIMITE_DE_CARACTERES + 10))
        assert leidos == doc.LIMITE_DE_CARACTERES

    def test_un_documento_con_llaves_no_rompe_el_prompt(self):
        from nucleo import documento as doc
        prompt, _ = doc.prompt_de_extraccion(r"Sea \{x\} y f: {a} → {b}.", "a.tex")
        assert r"\{x\}" in prompt

    def test_la_respuesta_se_lee_con_o_sin_valla(self):
        from nucleo import documento as doc
        lista = [{"tipo": "Teorema", "donde": "T 1", "cita": "c", "enunciado": "Todo  x es x.",
                  "formalizable": "false", "nota": "n"}]
        for r in ("```json\n%s\n```" % json.dumps(lista), "Aquí van:\n%s\nfin" % json.dumps(lista),
                  json.dumps({"enunciados": lista})):
            e = doc.leer_respuesta(r)[0]
            assert (e.tipo, e.enunciado, e.formalizable, e.numero) == ("teorema", "Todo x es x.",
                                                                       False, 1)

    def test_sin_enunciado_o_repetido_no_entra_y_hay_tope(self):
        from nucleo import documento as doc
        lista = [{"enunciado": ""}, {"enunciado": "A"}, {"enunciado": "a"}, {"tipo": "raro",
                                                                             "enunciado": "B"}]
        es = doc.leer_respuesta(json.dumps(lista))
        assert [e.enunciado for e in es] == ["A", "B"] and es[1].tipo == "afirmación"
        muchos = [{"enunciado": "E%d" % i} for i in range(40)]
        assert len(doc.leer_respuesta(json.dumps(muchos))) == doc.MAXIMO_DE_ENUNCIADOS

    def test_una_respuesta_rota_se_dice_y_no_revienta(self):
        from nucleo import documento as doc

        class _N:
            _initialized = True
            _llm = types.SimpleNamespace(generate=None)

        async def _gen(*a, **k):
            return types.SimpleNamespace(content="No encontré nada que formalizar.")
        n = _N()
        n._llm = types.SimpleNamespace(generate=_gen)
        lectura = asyncio.run(doc.extraer(n, "texto", "d.pdf"))
        assert lectura.error and not lectura.enunciados

    def test_el_gasto_de_todo_suma_cada_tramo(self):
        from nucleo import documento as doc
        g = doc.gasto_total([{"llamadas": 1, "entrada": 10, "modelos": {"m": 1}},
                             {"llamadas": 2, "compilados": 3, "dolares": 0.5,
                              "modelos": {"m": 2},
                              "despues": {"llamadas": 1, "compilados": 1}}, None])
        assert (g["llamadas"], g["compilados"], g["modelos"], g["medido"]) == (4, 4, {"m": 3}, True)


class TestCadaEnunciadoPorSuCuenta:

    def test_demostrar_no_toca_historial_ni_huecos_y_siempre_prueba(self):
        import inspect
        from nucleo.core import Nucleo
        fuente = inspect.getsource(Nucleo.demostrar)
        assert "_math_via_lean(texto, solo_prueba=True)" in fuente
        assert "_intentar_llenar_hueco" not in fuente and "history" not in fuente
        assert "gasto_de_la_consulta" in fuente

    def test_solo_prueba_apaga_los_desvios(self):
        import inspect
        from nucleo.core import Nucleo
        fuente = inspect.getsource(Nucleo._math_via_lean)
        assert "if not solo_prueba and any(m in q_lower for m in _visual_only)" in fuente
        assert "if not solo_prueba and any(m in q_lower for m in _review_markers)" in fuente
        assert ("_is_definitional = (not solo_prueba\n"
                "                            and any(m in q_lower for m in _definitional_markers))"
                ) in fuente


def test_con_el_codigo_aceptado_no_se_dice_que_un_nombre_no_existe():
    """`Function.const` no está en el índice (solo trae Mathlib) y el panel decía
    «o no existen o están mal cualificados» al lado de «verificado»."""
    fuente = (RAIZ / "nucleo" / "core.py").read_text(encoding="utf-8")
    i = fuente.index("nombres_dudosos=(")
    assert "LeanResultStatus.SUCCESS" in fuente[i:i + 200]


class TestElVerificador:

    def test_el_modo_documento_va_tras_revisar_y_no_recorta(self):
        """Desde el 20-11 el primero es «Revisar una demostración» (revisa TU
        prueba); el modo documento, que escribe pruebas nuevas, va detrás."""
        fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert '[_MODO_REVISAR, _MODO_DOCUMENTO, "Evaluar conjetura"' in fuente
        # los modos que pedían al modelo que opinara de TU prueba ya no están (21-11)
        assert '"Verificar demostración",' not in fuente and '"Detectar errores"' not in fuente
        assert "_pinta_modo_documento(text_original, fname)" in fuente, (
            "el modo documento tiene que recibir el texto entero, no los max_chars")
        assert "demostrar_sync(e[\"enunciado\"])" in fuente


class TestTodasLasPruebasEnUnPDF:
    """«Además de que salgan PDFs para cada prueba, quiero que también se tenga
    la opción de imprimir/descargar todas las pruebas en un solo PDF» (17-11)."""

    @staticmethod
    def _resultado(num, veredicto="verificado", error=""):
        e = {"numero": num, "tipo": "lema", "donde": "Lema %d" % num,
             "cita": "para todo x, x + 0 = x", "enunciado": "Sea x real. Entonces x + 0 = x.",
             "formalizable": True, "nota": ""}
        r = {"enunciado": e, "veredicto": veredicto, "contenido": "La prueba.",
             "explic": {}, "gasto": None, "area": ""}
        if error:
            r = {"enunciado": e, "veredicto": "", "error": error}
        return r

    def test_cada_informe_lleva_la_cita_y_no_las_instrucciones_de_la_pagina(self):
        from nucleo.utils import informe_pdf as ip
        inf = ip.Informe("Sea x real. Entonces x + 0 = x.", "La prueba.",
                         explic={"entrada": {"traducida": True,
                                             "leida": "Let x be real. Then x + 0 = x."}},
                         veredicto="verificado", origen="documento",
                         encargo="Enunciado 2 de 3 (Lema 1)", adjunto="paper.pdf",
                         cita="para todo x, x + 0 = x", donde="Lema 1")
        tex = inf.tex()
        assert "\\begin{cita}\npara todo x" in tex and "(Lema 1), con sus palabras" in tex
        assert "instrucciones que la página" not in tex, (
            "en el modo documento la página no le pone instrucciones delante")
        assert "lo que preguntaste" not in tex and "Enunciado 2 de 3" in tex
        assert "\\setcounter{page}" not in tex

    def test_ningun_veredicto_de_un_enunciado_habla_de_una_pregunta(self):
        from nucleo.explicabilidad import VEREDICTO, veredicto_de_un_enunciado
        for v in VEREDICTO:
            dicho = veredicto_de_un_enunciado(v)
            assert dicho and "pregunt" not in dicho, (v, dicho)
        assert "la negación del enunciado" in veredicto_de_un_enunciado("verificado")

    def test_un_informe_puede_empezar_en_la_pagina_que_le_toca(self):
        from nucleo.utils import informe_pdf as ip
        tex = ip.Informe("x", "y", primera_pagina=13).tex()
        assert tex.index("\\begin{document}") < tex.index("\\setcounter{page}{13}")

    def test_la_cuenta_del_resumen_no_pasa_lean_a_minusculas(self):
        from datetime import datetime
        from nucleo.utils import informe_pdf as ip
        res = [self._resultado(1), self._resultado(2), self._resultado(3, error="se cayó")]
        tex = ip.ResumenDelDocumento("paper.pdf", res, [], "m", datetime.now(), None,
                                     {"1": 2, "2": 9}).tex()
        assert "Verificado por Lean 4: 2" in tex and "lean 4" not in tex
        assert "el 3 (se cayó)" in tex, "lo que falló sin informe se dice"

    def test_numera_seguido_y_un_fallo_no_lleva_informe(self, monkeypatch):
        """El resumen dice en qué página empieza cada prueba y el pie impreso
        tiene que decir lo mismo: cada informe empieza en la hoja en que cae."""
        import fitz
        from nucleo.utils import informe_pdf as ip
        pedidos = []

        def _informe(consulta, respuesta, **kw):
            pedidos.append(kw)
            d = fitz.open()
            for _ in range(3 if len(pedidos) % 2 else 2):
                d.new_page()
            return d.tobytes()

        monkeypatch.setattr(ip, "pdf_de_la_respuesta", _informe)
        monkeypatch.setattr(ip, "lualatex", lambda: None)   # resumen de una hoja
        res = [self._resultado(2), self._resultado(1), self._resultado(3, error="se cayó")]
        pdf = ip.pdf_del_documento("paper.pdf", res, aparte=[], modelo="m")
        assert len(pedidos) == 2, "el que falló no lleva informe"
        assert [p["primera_pagina"] for p in pedidos] == [2, 5]
        assert all(p["origen"] == "documento" and p["cita"] for p in pedidos)
        d = fitz.open(stream=pdf, filetype="pdf")
        assert d.page_count == 1 + 3 + 2
        assert [(t.split(" ·")[0], p) for _n, t, p in d.get_toc()] == [
            ("Resumen del documento", 1), ("Enunciado 1", 2), ("Enunciado 2", 5)]

    def test_el_verificador_tiene_el_boton_de_todas(self):
        fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        import re
        i = fuente.index("def _pinta_modo_documento")
        fin = re.search(r"\n(?=[^\s#])", fuente[i + 10:])     # la siguiente línea sin sangría
        cuerpo = fuente[i:i + 10 + fin.start()] if fin else fuente[i:]
        assert "Todas las pruebas en un PDF" in cuerpo and "pdf_del_documento(" in cuerpo
        assert 'on_click="ignore"' in cuerpo, "descargar no puede borrar los resultados"
        assert "_veredicto_de_un_enunciado(v)" in cuerpo
        assert 'origen="documento"' in cuerpo and "cita=" in cuerpo
