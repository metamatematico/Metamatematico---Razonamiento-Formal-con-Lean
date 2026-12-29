# -*- coding: utf-8 -*-
"""La opción «Revisar una demostración» del Verificador y su informe en PDF (20-11-2026).

Pedido del usuario: «pon la opción en la aplicación para cuando el usuario quiera
hacer una verificación de una prueba, para que cargue el pdf o LaTeX y se pueda
tomar la opción de prueba y se arroje el resultado del análisis y verificación
de la prueba en pdf». Lo que se fija aquí:

  · de un PDF o un LaTeX salen sus enunciados CON su prueba, sin modelo;
  · una referencia partida al final de una línea no es un encabezado;
  · «Proof of Corollary 1.1.» va a su enunciado, aunque esté lejos;
  · el informe dice qué se comprobó y qué no, y tiene la tabla paso a paso;
  · el modo es el primero, acepta .lean y descarga el PDF sin borrar resultados.
"""
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent

TEXTO = """Theorem A. Let K be compact. Then Omega is hyperbolic.
Some introduction mentioning Lemma 5.2 derives
proximality, and the plan: Section 5 constructs witnesses and proves
Theorem A. The remaining sections treat examples.
Lemma 2.1. For any probability nu, the function u is quasi-psh.
Proof. By Poincare-Lelong the identity holds. □
Corollary 1.1. Let Gamma be discrete. Then the conclusions of Theorem A hold.
Proof of Theorem A. Proposition 3.2 gives hyperbolicity. □
Proof of Corollary 1.1. Apply Lemma 5.1. □
"""

LATEX = r"""
\begin{theorem}[Teorema A]\label{thm:a} Sea $K$ compacto. \end{theorem}
\begin{lemma}\label{lem:uno} Para todo $x$, $x^2 \ge 0$. \end{lemma}
\begin{proof} Es un cuadrado. \end{proof}
% \begin{proof} esto está comentado \end{proof}
\begin{proof}[Proof of \ref{thm:a}] Por el lema. \end{proof}
"""


class TestEnunciadosYPruebas:

    def test_del_texto_de_un_pdf(self):
        from nucleo.revisor.pruebas_del_documento import de_texto
        ps = de_texto(TEXTO)
        assert [p.titulo for p in ps] == ["Teorema A", "Lema 2.1", "Corolario 1.1"]
        por = {p.titulo: p for p in ps}
        assert por["Lema 2.1"].prueba.startswith("Proof. By Poincare")
        assert por["Teorema A"].prueba.startswith("Proof of Theorem A.")
        assert por["Corolario 1.1"].prueba.startswith("Proof of Corollary 1.1."), (
            "«1.1» con su punto: antes se cortaba en «Corollary 1»")

    def test_una_prueba_sin_su_fin_no_se_traga_la_siguiente(self):
        """El □ perdido al extraer el PDF: la prueba de 2.1 llegaba hasta el □ de la
        de 2.2 y se tragaba su enunciado y su prueba (code-review, 21-11-2026)."""
        from nucleo.revisor.pruebas_del_documento import de_texto
        t = ("Lemma 2.1. Every x is x.\nProof. Obvious, and the symbol was lost.\n"
             "Lemma 2.2. Every y is y.\nProof. Also obvious. □\n")
        ps = {p.titulo: p for p in de_texto(t)}
        assert "Every y" not in ps["Lema 2.1"].prueba
        assert ps["Lema 2.2"].prueba.startswith("Proof. Also obvious")

    def test_una_prueba_latex_sin_nombre_no_salta_hacia_atras(self):
        """Iba al último enunciado sin prueba, por lejos que estuviera: el teorema
        de la introducción se quedaba con la de una observación."""
        from nucleo.revisor.pruebas_del_documento import de_latex
        tex = ("\\begin{theorem}[Main] Todo vale. \\end{theorem}\n"
               "\\begin{lemma} Uno. \\end{lemma}\n"
               "\\begin{proof} Prueba del lema. \\end{proof}\n"
               "\\begin{proof} Prueba de una observación. \\end{proof}\n")
        ps = de_latex(tex)
        assert next(p for p in ps if p.nombre == "Main").prueba == ""
        assert next(p for p in ps if p.tipo == "lema").prueba == "Prueba del lema."
        assert any(p.prueba == "Prueba de una observación." and not p.enunciado for p in ps)

    def test_una_referencia_partida_no_es_un_encabezado(self):
        from nucleo.revisor.pruebas_del_documento import de_texto
        assert not any(p.nombre == "5" for p in de_texto(TEXTO))

    def test_del_latex(self):
        from nucleo.revisor.pruebas_del_documento import de_latex
        ps = de_latex(LATEX)
        assert [p.tipo for p in ps] == ["teorema", "lema"]
        assert ps[0].prueba == "Por el lema." and ps[1].prueba == "Es un cuadrado."
        assert "comentado" not in " ".join(p.prueba for p in ps)

    def test_el_paper_modelo(self):
        """El paper modelo, del 20-11 (si está en disco): 22 enunciados, todos con prueba."""
        import pytest
        ruta = RAIZ / "tmp" / "paper_modelo" / "paper.txt"
        if not ruta.exists():
            pytest.skip("el texto del paper no está en este equipo")
        from nucleo.revisor.pruebas_del_documento import de_texto
        ps = de_texto(ruta.read_text(encoding="utf-8"))
        assert len(ps) == 22 and all(p.prueba and p.enunciado for p in ps)


class TestElInforme:

    def _rev(self):
        return {"veredicto_prueba": "no_se_sigue", "veredicto_enunciado": "falso",
                "resumen": "Un paso no se sigue: el p1.",
                "testigo_del_enunciado": {"x": "-2"},
                "lectura": {"pasos": [{"id": "p1", "cita": "si a < b, entonces a² < b²",
                                       "afirma": "a² < b²", "hechos": []}]},
                "formal": {"conclusion": "x ^ 2 < 1",
                           "pasos": {"p1": {"id": "p1", "prop": "∀ a b : ℝ, a < b → a ^ 2 < b ^ 2"}}},
                "decisiones": {"p1": {"estado": "no_se_sigue", "testigo": {"a": "-2", "b": "-1"},
                                      "certificado": True, "tactica": "", "nota": "", "extra": []}},
                "fichero": "theorem paso_p1 : True := trivial", "motivo_composicion": ""}

    def test_dice_que_se_comprobo_y_que_no_y_tiene_la_tabla(self):
        from nucleo.revisor.informe import InformeDeRevision
        tex = InformeDeRevision("paper.pdf", [({"titulo": "Lema 1", "enunciado": "x"},
                                               self._rev())]).tex()
        # «Cómo leer este informe» (20-12-2026): solo lo que sale, después del veredicto
        assert "Cómo leer este informe" in tex and "no lo comprueba nadie" in tex
        assert tex.index("Cómo leer este informe") < tex.index("Paso a paso")
        assert "solo se dice cuando Lean compiló un contraejemplo" in tex
        assert "Lean no lo decidió» no es un veredicto" not in tex      # no sale: no hay
        assert "Paso a paso" in tex and "a = -2, b = -1" in tex
        assert "No se sigue: hay un contraejemplo (certificado)" in tex
        assert "El fichero que comprobó Lean" in tex

    def test_las_piezas_de_la_estructura_dicen_lo_que_son(self):
        """El pegamento, la inducción y el cierre de un caso no son frases de la
        persona: salían con su id y «Tu frase» vacía (21-11-2026)."""
        from nucleo.revisor.informe import InformeDeRevision
        rev = self._rev()
        rev["decisiones"]["cierre:p4"] = {"estado": "se_sigue", "certificado": True,
                                         "tactica": "nlinarith", "nota": "", "extra": [],
                                         "declaracion": {"prop": "x ^ 2 ≥ 0"}}
        rev["decisiones"]["induccion_paso"] = {"estado": "no_decidido", "certificado": False,
                                              "tactica": "", "nota": "", "extra": [],
                                              "declaracion": {"prop": "C (n + 1)"}}
        tex = InformeDeRevision("p.pdf", [({"titulo": "Lema 1"}, rev)]).tex()
        assert "El caso p4 llega a lo que dan todos los casos" in tex
        assert "si vale para un número, vale para el siguiente" in tex
        # la página pinta las mismas filas que el PDF (19-12-2026, `revisor/presentar.py`)
        from nucleo.revisor import presentar as pre
        por = {x["id"]: x for x in pre.pasos(rev)}
        assert por["cierre:p4"]["frase"].startswith("El caso p4 llega")
        assert por["induccion_paso"]["lean"] == "C (n + 1)"
        fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert "_pre.pasos(rev)" in fuente

    def test_el_informe_dice_lo_que_uso_lean_paso_a_paso_y_lo_dibuja(self):
        """La vuelta por paso (21-11-2026): la tabla de conceptos de cada paso
        certificado y la prueba dentro del grafo, por el mismo `componer` que mide
        las figuras; si una figura no pasa, va en tabla con lo mismo."""
        from nucleo.graph import subcarcaj as sc
        from nucleo.revisor.informe import InformeDeRevision
        rev = self._rev()
        rev["decisiones"]["p1"]["conceptos"] = {
            "enunciado": {"elementary-number-theory": ["Nat.Prime"]},
            "prueba": {"finite-sums": ["Finset.sum"]}}
        deco = {"disponible": True, "declaraciones": ["paso_p1"],
                "enunciado": {"elementary-number-theory": ["Nat.Prime"]},
                "prueba": {"finite-sums": ["Finset.sum"]}}
        rev["en_el_grafo"] = sc.de_lean(sc.grafo_del_runtime(), deco)
        inf = InformeDeRevision("p.pdf", [({"titulo": "Lema 1"}, rev)])
        tex = inf.tex()
        assert "Lo que usó Lean, paso a paso, en el grafo de conceptos" in tex
        assert "Teoría elemental de números" in tex and "para probarlo: Sumas" in tex
        assert len(inf.figuras) == 1 and "Figura 1." in tex
        tex2 = inf.tex(sin_figura={"r1"})              # la figura no pasó: tabla
        assert len(inf.figuras) == 0 and "Figura 1." not in tex2
        assert "Concepto" in tex2 and "Teoría elemental de números" in tex2

    def test_la_pagina_ensena_los_conceptos_y_el_dibujo_en_los_dos_caminos(self):
        f = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert '"Conceptos del grafo": _conceptos_es(d.get("conceptos"))' in f
        assert '"Conceptos del grafo": _conceptos_es(x["conceptos"])' in f
        assert '_pinta_dibujo_de_lean(r.get("dibujo") or "")' in f
        assert '_pinta_dibujo_de_lean(rev.get("dibujo") or "")' in f

    def test_el_camino_lean_tiene_su_tabla_de_declaraciones(self):
        from nucleo.revisor.informe import InformeDeRevision
        lean = {"veredicto": "falla", "resumen": "Lean rechaza tu código: 1 error.",
                "declaraciones": [{"visible": "uno", "nombre": "uno", "linea": 3, "hasta": 4,
                                   "estado": "falla", "axiomas": ["sorryAx"]}],
                "errores": [{"linea": 4, "declaracion": "uno", "texto": "unsolved goals",
                             "meta": "n : ℤ\n⊢ Even n"}],
                "metas_de_huecos": {}, "avisos": []}
        tex = InformeDeRevision("p.lean", [], lean).tex()
        assert "Tu prueba en Lean" in tex and "Dónde falla, y con qué meta" in tex

    def test_sin_latex_sale_un_pdf_igual(self, monkeypatch):
        from nucleo.revisor import informe
        monkeypatch.setattr(informe, "lualatex", lambda: None)
        pdf = informe.pdf_de_la_revision("p.pdf", [({"titulo": "Lema 1"}, self._rev())])
        assert pdf[:4] == b"%PDF"


class TestLaPagina:

    def _fuente(self):
        return (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")

    def test_el_modo_es_el_primero_y_acepta_lean(self):
        f = self._fuente()
        assert "[_MODO_REVISAR, _MODO_DOCUMENTO," in f
        assert 'type=["txt", "tex", "latex", "pdf", "lean"]' in f
        assert "_pinta_modo_revisar(text_original, fname, ext, is_latex)" in f

    def test_los_modos_que_no_revisaban_tu_prueba_ya_no_estan(self):
        """«Verificar demostración» y «Detectar errores» pedían al modelo que
        opinara; se quitaron el 21-11-2026 (data/descartado.json)."""
        f = self._fuente()
        assert '"Verificar demostración"' not in f and '"Detectar errores"' not in f

    def test_el_pdf_se_descarga_sin_borrar_los_resultados(self):
        f = self._fuente()
        i = f.index("def _pinta_modo_revisar")
        cuerpo = f[i:f.index("\ndef _pinta_modo_documento")]
        assert "pdf_de_la_revision(" in cuerpo and 'on_click="ignore"' in cuerpo
        assert "revisar_sync(codigo_de(texto))" in cuerpo, "el camino Lean, sin modelo"
        assert "st.data_editor(" in cuerpo, "la persona corrige la lectura antes de Lean"


class TestLaTablaNoPierdeNada:
    """21-11-2026, la revisión adversarial: rehecha desde la tabla, cada paso perdía
    su subclase (un absurdo dejaba de serlo) y los hechos se partían por «;»."""

    LECT = {"pasos": [
        {"id": "p1", "clase": "supone", "subclase": "absurdo", "afirma": "√2 = p/q",
         "hechos": [], "usa": [], "dentro_de": "", "porque": ""},
        {"id": "p2", "clase": "afirma", "subclase": "", "afirma": "p² = 2q²",
         "hechos": ["como p/q; al cuadrado"], "usa": ["p1"], "dentro_de": "p1", "porque": "x"}]}

    def _filas(self, cambios=None):
        filas = [{"id": x["id"], "clase": x["clase"], "dentro_de": x["dentro_de"],
                  "afirma": x["afirma"], "porque": x["porque"],
                  "hechos": "; ".join(x["hechos"]), "usa": ", ".join(x["usa"])}
                 for x in self.LECT["pasos"]]
        for (k, col), v in (cambios or {}).items():
            filas[k][col] = v
        return filas

    def test_sin_tocar_nada_es_la_misma_lectura(self):
        from nucleo.revisor.lectura import corregida
        assert corregida(self.LECT, self._filas())["pasos"] == self.LECT["pasos"]

    def test_lo_que_se_toca_cambia_y_lo_demas_no(self):
        from nucleo.revisor.lectura import corregida
        d = corregida(self.LECT, self._filas({(1, "afirma"): "p² = 2 q²",
                                              (0, "clase"): "afirma"}))
        assert d["pasos"][1]["afirma"] == "p² = 2 q²"
        assert d["pasos"][1]["hechos"] == ["como p/q; al cuadrado"]   # no se partió
        assert d["pasos"][0]["subclase"] == ""      # cambió la clase: la subclase sobra
        assert corregida(self.LECT, self._filas())["pasos"][0]["subclase"] == "absurdo"

    def test_la_pagina_usa_la_correccion_y_no_aborta_el_lote(self):
        fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert "_lec.corregida(lect, editado.to_dict(\"records\")," in fuente
        assert "_hips.to_dict(\"records\"), _concl)" in fuente, "y el enunciado (19-12-2026)"
        assert "Sigo con las demás" in fuente


class TestLoRevisadoNoSePierde:
    """07-12-2026: un documento de 24 pruebas tardó 2 h 15 min; el navegador perdió la
    conexión antes del final y la página quedó en blanco, con las 24 revisiones
    grabadas en el disco. Lo que se fija aquí: lo grabado se recupera sin gastar, el
    informe dice qué modelo hizo cada revisión y un módulo vacío no tumba una prueba."""

    @staticmethod
    def _fila(ts, nombre, texto, veredicto, modelo="claude-opus-5"):
        import json
        return json.dumps({"ts": ts, "nombre": nombre, "texto": texto,
                           "veredicto_prueba": veredicto, "resumen": veredicto,
                           "gasto": [{"medido": True, "modelos": {modelo: 1}}]},
                          ensure_ascii=False) + "\n"

    def test_se_recupera_la_ultima_con_el_mismo_texto(self, tmp_path):
        from nucleo.revisor.texto import revisiones_grabadas
        ruta = tmp_path / "g.jsonl"
        ruta.write_text(
            self._fila("2026-12-07T13:10:25", "d.pdf · Lema 1", "uno", "sin_decidir")
            + self._fila("2026-12-07T14:03:19", "d.pdf · Lema 1", "uno", "bien_hecha")
            + self._fila("2026-12-07T15:00:00", "d.pdf · Lema 1", "uno CAMBIADO", "no_se_pudo")
            + self._fila("2026-12-07T15:00:00", "otro.pdf · Lema 1", "uno", "no_se_pudo")
            + '{"ts": "2026-12-07T16:00:00", "nombre": "d.pdf · Lema 1", "tex\n',
            encoding="utf-8")
        got = revisiones_grabadas({1: ("d.pdf · Lema 1", "uno"),
                                   2: ("d.pdf · Lema 2", "dos")}, ruta=str(ruta))
        assert set(got) == {1}, "solo lo grabado, y la línea a medio escribir no cuenta"
        ts, rev = got[1]
        assert ts == "2026-12-07T14:03:19" and rev["veredicto_prueba"] == "bien_hecha"
        assert not {"ts", "nombre", "texto"} & set(rev), "es una revisión, no la fila"

    @pytest.mark.parametrize("grabado,ahora,la_encuentra", [
        # el mismo documento, leído con el lector de antes del 28-12-2026 y con el de ahora
        ("Si x2 + y2 = z2, la suma\nes par. Demostraci´on. Dem.", "Si x^2 + y^2 = z^2, la suma es par. "
         "Demostración. Dem.\n□", True),
        ("El ﬁn de a1, a2.\n∎", "El fin de a_1, a_2.", True),
        # el documento cambió: la de antes no vale
        ("Si x < y, acaba.", "Si x ≤ y, acaba.", False), ("x = y", "x ≠ y", False),
        ("Sea G un grupo.", "Sea g un grupo.", False), ("a − b", "a b", False),
        # lo grabado ya distingue potencia y subíndice: cambiar uno por otro es otro texto
        ("Sea x^2 par.", "Sea x_2 par.", False), ("Sea x^2 par.", "Sea  x^2\npar.", True)])
    def test_el_mismo_texto_leido_de_otra_forma(self, tmp_path, grabado, ahora, la_encuentra):
        """Al mejorar el lector de PDF, la comparación letra por letra habría dejado sin
        recuperar 76 de 79 revisiones ya pagadas (28-12-2026)."""
        from nucleo.revisor.texto import revisiones_grabadas
        ruta = tmp_path / "g.jsonl"
        ruta.write_text(self._fila("2026-12-07T13:00:00", "d.pdf · Teorema 1 (Fermat)", grabado, "a"),
                        encoding="utf-8")
        got = revisiones_grabadas({1: ("d.pdf · Teorema 1 (Fermat)", ahora)}, ruta=str(ruta))
        assert bool(got) == la_encuentra

    def test_un_texto_largo_se_compara_por_lo_que_se_grabo(self, tmp_path):
        """Al grabar, el texto se corta en 20 000 caracteres."""
        from nucleo.revisor.texto import revisiones_grabadas
        largo = " ".join("palabra%d" % i for i in range(4000))
        ruta = tmp_path / "g.jsonl"
        ruta.write_text(self._fila("2026-12-07T13:00:00", "d.pdf", largo[:20000], "a"), encoding="utf-8")
        assert revisiones_grabadas({1: ("d.pdf", largo.replace(" ", "\n"))}, ruta=str(ruta))
        assert not revisiones_grabadas({1: ("d.pdf", "otra " + largo)}, ruta=str(ruta))

    def test_se_relee_si_el_fichero_cambia(self, tmp_path):
        from nucleo.revisor.texto import revisiones_grabadas
        ruta = tmp_path / "g.jsonl"
        ruta.write_text(self._fila("2026-12-07T13:00:00", "d.pdf · Lema 1", "uno", "a"),
                        encoding="utf-8")
        pedidas = {1: ("d.pdf · Lema 1", "uno")}
        assert revisiones_grabadas(pedidas, ruta=str(ruta))[1][1]["resumen"] == "a"
        with ruta.open("a", encoding="utf-8") as fh:
            fh.write(self._fila("2026-12-07T14:00:00", "d.pdf · Lema 1", "uno", "b"))
        assert revisiones_grabadas(pedidas, ruta=str(ruta))[1][1]["resumen"] == "b"
        assert revisiones_grabadas(pedidas, ruta=str(tmp_path / "no.jsonl")) == {}

    def test_la_pagina_ofrece_recuperar_sin_modelo_ni_clave(self):
        f = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        cuerpo = f[f.index("def _pinta_modo_revisar"):f.index("\ndef _pinta_modo_documento")]
        i_rec = cuerpo.index("revisiones_grabadas as _grabadas")
        i_demo = cuerpo.index('if v_provider == "Demo (sin API key)":')
        assert i_rec < i_demo, "recuperar va antes de pedir modelo o clave"
        tras = cuerpo[i_demo:cuerpo.index('st.button("📖 1 · Leer los pasos')]
        assert "return" not in tras, "sin modelo, lo ya revisado se enseña igual"
        assert "disabled=sin_modelo" in cuerpo
        assert 'estado["revisiones"][str(n)] = _r' in cuerpo

    def test_el_informe_firma_con_el_modelo_que_hizo_la_revision(self):
        from nucleo.revisor.informe import InformeDeRevision
        rev = TestElInforme()._rev()
        rev["gasto"] = [{"medido": True, "modelos": {"claude-opus-5": 1}}]
        tex = InformeDeRevision("p.pdf", [({"titulo": "Lema 1"}, rev)],
                                modelo="claude-haiku-5-5").tex()
        assert "modelo: claude-opus-5" in tex and "claude-haiku-5-5" not in tex
        sin_gasto = TestElInforme()._rev()
        assert InformeDeRevision("p.pdf", [({"titulo": "L"}, sin_gasto)],
                                 modelo="claude-haiku-5-5")._modelos() == "claude-haiku-5-5"

    def test_un_modulo_vacio_no_tumba_la_revision(self, tmp_path):
        """`modulo_exacto` da None si el nombre no es el completo: tumbaba la revisión
        entera con «'NoneType' object has no attribute 'split'»."""
        from nucleo.revisor.decidir import modulos_que_existen
        ring = tmp_path / ".lake" / "packages" / "mathlib" / "Mathlib" / "Tactic"
        ring.mkdir(parents=True)
        (ring / "Ring.lean").write_text("", encoding="utf-8")
        assert modulos_que_existen([None, "", "Mathlib.Tactic.Ring", None],
                                   raiz=tmp_path) == ["Mathlib.Tactic.Ring"]

    def test_dos_piezas_con_el_mismo_nombre_se_recuperan_las_dos(self, tmp_path):
        """El nombre «fname · título» se repite si dos pruebas no tienen título: la
        última pisaba a la primera, y lo grabado de esa no volvía nunca (10-12-2026)."""
        from nucleo.revisor.texto import revisiones_grabadas
        ruta = tmp_path / "g.jsonl"
        ruta.write_text(self._fila("2026-12-07T13:00:00", "d.pdf", "uno", "a")
                        + self._fila("2026-12-07T13:05:00", "d.pdf", "dos", "b"),
                        encoding="utf-8")
        got = revisiones_grabadas({1: ("d.pdf", "uno"), 2: ("d.pdf", "dos")},
                                  ruta=str(ruta))
        assert {k: r["resumen"] for k, (_ts, r) in got.items()} == {1: "a", 2: "b"}

    def test_una_linea_cortada_a_mitad_de_un_caracter_no_tumba_la_pagina(self, tmp_path):
        """Una escritura interrumpida puede dejar una línea cortada a mitad de un
        carácter de varios bytes: iterar el fichero lanzaba UnicodeDecodeError, fuera
        del `except ValueError`, y el modo «Revisar» caía con cualquier documento
        (11-12-2026). Solo se pierde esa línea."""
        from nucleo.revisor.texto import revisiones_grabadas
        rota = self._fila("2026-12-07T14:00:00", "d.pdf · Lema 1", "sea x ∈ ℝ", "b").encode()
        rota = rota[:rota.index("ℝ".encode()) + 1] + b"\n"
        ruta = tmp_path / "g.jsonl"
        ruta.write_bytes(self._fila("2026-12-07T13:00:00", "d.pdf · Lema 1", "uno", "a").encode()
                         + rota
                         + self._fila("2026-12-07T15:00:00", "d.pdf · Lema 1", "uno", "c").encode())
        got = revisiones_grabadas({1: ("d.pdf · Lema 1", "uno")}, ruta=str(ruta))
        assert got[1][0] == "2026-12-07T15:00:00" and got[1][1]["resumen"] == "c"

    def test_el_aviso_de_recuperar_nombra_tambien_el_modelo_de_la_lectura(self):
        """El aviso sacaba los modelos solo de «gasto», y la lectura hecha en la página
        va en «lectura»: podía nombrar menos modelos que el PDF (11-12-2026)."""
        f = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        cuerpo = f[f.index("def _pinta_modo_revisar"):f.index("\ndef _pinta_modo_documento")]
        i = cuerpo.index("_mods = sorted(")
        assert "_gasto_rev(_r)" in cuerpo[i:i + 200]

    def test_el_total_cuenta_la_lectura_de_lo_recuperado(self):
        """Tras «Recuperar» las lecturas no están en la sesión: «Lo que gastó todo»
        quedaba por debajo de la suma de «Lo que costó esta prueba» (10-12-2026)."""
        from nucleo.revisor.explicacion import _gasto, gasto_de_todo
        lect = {"medido": True, "llamadas": 1, "modelos": {"m": 1}}
        resto = {"medido": True, "llamadas": 2, "modelos": {"m": 2}}
        rev = {"lectura": {"gasto": lect}, "gasto": [resto]}
        hechas = [({"numero": 1}, rev)]
        assert gasto_de_todo({}, hechas)["llamadas"] == 3 == _gasto(rev)["llamadas"]
        # leída en esta sesión: la misma lectura no se cuenta dos veces
        assert gasto_de_todo({"1": {"gasto": lect}}, hechas)["llamadas"] == 3
        # y la lectura de una pieza leída y sin revisar también se pagó
        otra = {"medido": True, "llamadas": 1, "modelos": {"m": 1}}
        assert gasto_de_todo({"1": {"gasto": lect}, "2": {"gasto": otra}},
                             hechas)["llamadas"] == 4
        # la lectura ya dentro de `gasto` (revisada sin lectura previa): una vez
        rev2 = {"lectura": {"gasto": lect}, "gasto": [lect, resto]}
        assert gasto_de_todo({}, [({"numero": 1}, rev2)])["llamadas"] == 3

    def test_el_informe_nombra_tambien_el_modelo_de_la_lectura(self):
        from nucleo.revisor.informe import InformeDeRevision
        rev = TestElInforme()._rev()
        rev["lectura"]["gasto"] = {"medido": True, "modelos": {"claude-sonnet-5-5": 1}}
        rev["gasto"] = [{"medido": True, "modelos": {"claude-opus-5": 1}}]
        assert InformeDeRevision("p.pdf", [({"titulo": "L"}, rev)],
                                 modelo="x")._modelos() == "claude-opus-5, claude-sonnet-5-5"

    def test_la_pagina_suma_el_gasto_con_las_lecturas_recuperadas(self):
        f = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert 'gasto = gasto_de_todo(estado["lecturas"], hechas)' in f
