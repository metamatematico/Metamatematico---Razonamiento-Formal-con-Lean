# -*- coding: utf-8 -*-
"""Que el informe del revisor se entienda (20-12-2026).

El usuario, con el PDF de una revisión: «Analiza el tipo de respuesta que me das, y mejora para
que la respuesta pueda entenderse». Aquí, lo que cambió en lo que se enseña, con casos de libro
(nada de ningún documento de nadie).
"""
from nucleo.revisor import presentar as pre


def _rev(decisiones, formal=None, lectura=None):
    return {"decisiones": decisiones, "formal": formal or {}, "lectura": lectura or {},
            "veredicto_prueba": "sin_decidir", "veredicto_enunciado": "no_decidido"}


class TestLaTablaDeLosPasos:

    def test_un_obtiene_se_ensena_con_su_existe(self):
        """Lean decide `∃ k, n = 2 * k`; la tabla enseñaba `n = 2 * k`, con k sin decir de
        dónde sale."""
        rev = _rev({"p1": {"estado": "no_decidido",
                           "declaracion": {"nombre": "paso_p1", "binders": [],
                                           "prop": "∃ k : ℤ, n = 2 * k"}}},
                   formal={"pasos": {"p1": {"prop": "n = 2 * k"}}},
                   lectura={"pasos": [{"id": "p1", "clase": "obtiene", "afirma": "n = 2k"}]})
        assert pre.pasos(rev)[0]["lean"] == "∃ k : ℤ, n = 2 * k"

    def test_sin_declaracion_queda_la_de_la_formalizacion(self):
        rev = _rev({"p1": {"estado": "no_formalizado"}},
                   formal={"pasos": {"p1": {"prop": "Even (n ^ 2)"}}})
        assert pre.pasos(rev)[0]["lean"] == "Even (n ^ 2)"

    def test_la_columna_paso_no_dice_pegamento(self):
        assert pre.nombre_de_fila("pegamento") == "conclusión"
        assert pre.nombre_de_fila("cierre:p3") == "cierre de p3"
        assert pre.nombre_de_fila("p2.r1") == "p2.r1"
        rev = _rev({"pegamento": {"estado": "no_decidido"}})
        assert pre.pasos(rev)[0]["paso"] == "conclusión"

    def test_lo_que_el_modelo_vio_en_el_texto_va_en_la_fila(self):
        formal = {"enlaces_rechazados": [
            ["p2", "el modelo: el texto no da razón alguna, solo lo afirma"],
            ["p3", "el modelo: cita un resultado numerado (Teorema 2.1), excluido por regla 4"],
            ["p3", "no es una implicación con hipótesis: (∀ x, P x)"],
            ["pegamento", "Lean demuestra lo contrario del paso con lo que tiene delante: …"]]}
        notas = pre.lo_que_apunto_el_modelo(formal)
        assert notas["p2"] == ["al buscar qué une el paso con lo anterior, el modelo apuntó: el "
                               "texto no da razón alguna, solo lo afirma"]
        assert notas["p3"] == ["su razón es un resultado numerado (Teorema 2.1): el sistema no "
                               "escribe nada en su lugar, así que el paso tiene que salir de esa "
                               "cita tal como quedó en Lean"], "sin «regla 4» ni lo técnico"
        assert notas["pegamento"] == ["Lean demuestra lo contrario de este paso con lo que tiene "
                                      "delante"]
        rev = _rev({"p2": {"estado": "no_decidido"}}, formal=formal)
        assert "el texto no da razón alguna" in pre.pasos(rev)[0]["por_que"]

    def test_las_notas_no_repiten_la_coletilla(self):
        """«No es un límite de las tácticas, y no quiere decir que tu paso esté mal» salía en
        cada fila: va una vez, en la leyenda."""
        vieja = ("Lo que afirma usa «Acotada», que no aparece en nada de lo que tiene delante (ni "
                 "en las hipótesis, ni en lo citado, ni en los pasos anteriores): lo que lo une con "
                 "lo anterior —una cita, un hecho del texto o lo que dice su definición— no quedó "
                 "escrito en Lean. No es un límite de las tácticas, y no quiere decir que tu paso "
                 "esté mal.")
        rev = _rev({"p1": {"estado": "no_decidido", "sueltas": ["Acotada"], "nota": vieja}})
        fila = pre.pasos(rev)[0]
        assert "No es un límite" not in fila["por_que"] and "«Acotada»" in fila["por_que"]
        assert fila["rotulo"] == "Falta lo que lo une con lo anterior"
        assert "Ninguna de las dos dice que el paso esté mal" in pre.leyenda(rev)
        antes = ("Este paso habla de nociones que Mathlib no tiene y que aquí son abstractas: Lean "
                 "comprueba si se sigue de lo anterior y de lo citado, pero no puede buscar "
                 "contraejemplos. No quiere decir que el paso esté mal.")
        rev = _rev({"p1": {"estado": "no_decidido", "nota": antes}})
        assert "no puede buscar" not in pre.pasos(rev)[0]["por_que"]


class TestLoQueSeVeSinLean:
    """Fallos de la TRADUCCIÓN que se ven en lo escrito, sin Lean (B3, B5, B6, B9)."""

    @staticmethod
    def _f(**kw):
        from nucleo.revisor.formal import Formal
        return Formal.de_dict(kw)

    def test_conclusion_que_no_nombra_ningun_objeto(self):
        avisos = pre.fallos_de_traduccion(self._f(
            variables=[{"nombre": "n", "tipo": "ℕ"}], conclusion="0 < 1"))
        assert any("no nombra ninguno de los objetos del enunciado (n)" in a for a in avisos)
        assert not pre.fallos_de_traduccion(self._f(
            variables=[{"nombre": "n", "tipo": "ℕ"}], conclusion="0 < n"))

    def test_hipotesis_que_esta_dos_veces(self):
        """El texto pone «si n es par» para una parte; Lean la tiene para todo el enunciado y
        además como premisa de la conclusión."""
        avisos = pre.fallos_de_traduccion(self._f(
            variables=[{"nombre": "n", "tipo": "ℤ"}], hipotesis=[["h1", "Even n"]],
            conclusion="Even n → Even (n ^ 2)"))
        assert any(a.startswith("La hipótesis h1 está dos veces en Lean") for a in avisos)
        assert not pre.fallos_de_traduccion(self._f(
            variables=[{"nombre": "n", "tipo": "ℤ"}], hipotesis=[["h1", "Even n"]],
            conclusion="Even (n ^ 2)"))

    def test_una_afirmacion_hecha_nombre(self):
        avisos = pre.fallos_de_traduccion(self._f(abstractos=[{"nombre": "EsBueno", "tipo": "Prop"}]))
        assert avisos == ["«EsBueno» entró en Lean como una afirmación entera hecha nombre (un "
                          "«Prop» sin nada más): Lean no puede ver lo que dice, solo si los "
                          "pasos la usan tal cual."]
        # una noción con argumentos no es eso: es un predicado sobre algo
        assert not pre.fallos_de_traduccion(self._f(
            abstractos=[{"nombre": "Acotada", "tipo": "(ℕ → ℝ) → Prop"}]))

    def test_partes_vacias(self):
        from nucleo.revisor.formal import partes_vacias
        assert partes_vacias("∀ x : ℝ, 0 ≤ x → (x = x ∧ 0 ≤ x ^ 2)") == ["x = x"]
        assert partes_vacias("0 ≤ x ^ 2 ∧ True") == ["True"]
        assert partes_vacias("x = x") == [], "el paso entero lo mira forma_vacia, con Lean"
        assert partes_vacias("(∃ k, n = 2 * k) ∧ 0 < n") == [], "un «existe» dice mucho"
        assert partes_vacias("a + b = b + a ∧ 0 < a") == []

    def test_la_parte_vacia_sale_en_la_fila(self):
        rev = _rev({"p1": {"estado": "se_sigue", "certificado": True, "tactica": "positivity",
                           "declaracion": {"prop": "0 ≤ x ^ 2 ∧ x = x"}}})
        assert ("Una parte quedó en Lean como «x = x», que es cierta sin decir nada"
                in pre.pasos(rev)[0]["por_que"])


class TestAvisosEnLlano:

    def test_los_grabados_se_dicen_en_llano(self):
        rev = _rev({}, formal={"avisos": [
            "La conclusión vuelve a ligar «n», que el enunciado ya tenía: lo que el enunciado "
            "supone de ella no le llega, así que no se buscan contraejemplos del enunciado.",
            "El paso p2 introduce k: se lee como «existe k con lo que dice».",
            "Otro aviso cualquiera."]})
        dichos = pre.avisos(rev)
        assert dichos[0].startswith("La conclusión vuelve a cuantificar «n» («para todo…»)")
        assert "ligar" not in dichos[0]
        assert dichos[1].startswith("El paso p2 introduce k: en Lean queda «existe k con lo que "
                                    "dice el paso»")
        assert "esa definición tiene que estar en lo que dice el paso" in dichos[1]
        assert dichos[2] == "Otro aviso cualquiera."

    def test_los_nuevos_salen_igual_que_los_grabados(self):
        """Una sola redacción: la escriben las mismas funciones."""
        from nucleo.revisor.formal import aviso_de_introduce, aviso_de_religadas
        rev = _rev({}, formal={"avisos": [
            "La conclusión vuelve a ligar «a, b», que el enunciado ya tenía: lo que el enunciado "
            "supone de ellas no le llega, así que no se buscan contraejemplos del enunciado.",
            "El paso p3 introduce u, v: se lee como «existe u, v con lo que dice»."]})
        assert pre.avisos(rev) == [aviso_de_religadas(["a", "b"]),
                                   aviso_de_introduce("p3", ["u", "v"])]
        assert "esas letras" in aviso_de_religadas(["a", "b"])
        assert "los define" in aviso_de_introduce("p3", ["u", "v"])


class TestFicheroCompacto:

    FICHERO = "\n".join([
        "import Mathlib",
        "theorem paso_p1 (n : ℕ) (h1 : 0 < n) (h2 : n < 5) (k : ℕ) : 0 < n + k := by omega",
        "theorem paso_p2 (n : ℕ) (h1 : 0 < n) (h2 : n < 5) : n ≠ 0 := by omega"])

    def test_lo_comun_va_una_vez(self):
        texto, n = pre.fichero_compacto(self.FICHERO)
        assert n == 3
        assert "-- «contexto común»: lo que TODAS las declaraciones tienen delante" in texto
        assert "theorem paso_p1 «contexto común» (k : ℕ) : 0 < n + k := by omega" in texto
        assert "theorem paso_p2 «contexto común» : n ≠ 0 := by omega" in texto
        assert texto.count("(h1 : 0 < n)") == 1
        assert texto.startswith("import Mathlib")

    def test_con_poco_en_comun_queda_tal_cual(self):
        fichero = self.FICHERO.replace("(h2 : n < 5) :", ":")
        assert pre.fichero_compacto(fichero) == (fichero, 0)


class TestCabeceraYLecturaYCitas:

    def test_como_leer_trae_solo_lo_que_sale(self):
        rev = _rev({"p1": {"estado": "no_se_sigue", "certificado": True,
                           "testigo": {"a": "-2"}}})
        leer = pre.como_leer([({"titulo": "Lema 1"}, rev)])
        assert "no lo comprueba nadie" in leer[0]
        assert any(x.startswith("«No se sigue» solo se dice") for x in leer)
        assert not any("Lean no lo decidió" in x for x in leer)
        assert not any("F1, F2" in x for x in leer), "sin hechos del sistema, no se explican"
        rev = _rev({"p1": {"estado": "no_decidido"}},
                   formal={"citados": [["enl_p1", "∀ n : ℕ, 0 ≤ n", "hecho del texto: p1"]]})
        leer = pre.como_leer([({"titulo": "Lema 1"}, rev)])
        assert any("Lean no lo decidió» no es un veredicto" in x for x in leer)
        assert any("(F1, F2…)" in x for x in leer)

    def test_la_cita_dice_quien_la_cita(self):
        """«Ningún paso de los que se siguen la usa» callaba que la cita un paso que no
        salió. Y tenerla delante no es citarla: todas las declaraciones tienen todas las
        citas delante; lo que cuenta es el texto del paso."""
        externo = {"nombre": "Teorema_2_1", "rol": "externo", "tipo": "∀ m : ℕ, 0 ≤ m"}
        rev = _rev({"p1": {"estado": "no_decidido",
                           "declaracion": {"prop": "0 < n", "binders": [externo]}},
                    "p2": {"estado": "no_decidido",
                           "declaracion": {"prop": "0 < n + 1", "binders": [externo]}}},
                   formal={"citados": [["Teorema_2_1", "∀ m : ℕ, 0 ≤ m", "Teorema 2.1"]]},
                   lectura={"pasos": [{"id": "p1", "afirma": "0 < n",
                                       "porque": "por el Teorema 2.1"},
                                      {"id": "p2", "afirma": "0 < n + 1",
                                       "porque": "sumando 1 a p1"}]})
        cita = [x for x in pre.de_fuera(rev) if x["clase"] == "cita"][0]
        assert cita["lo_citan"] == ["p1"], "p2 la tiene delante, pero no la cita"
        assert pre.quien_lo_usa(cita) == "lo cita p1, que Lean no confirmó"

    def test_menciona_un_resultado(self):
        assert pre.menciona("Apply (8.1) with k = 2", "Teorema 8.1")
        assert pre.menciona("Theorem 4.2 fixes its values", "Teorema 4.2")
        assert not pre.menciona("by 8.12 and 18.1", "Teorema 8.1")
        assert not pre.menciona("with k = 2", "Lema 2"), "un 2 suelto no es el Lema 2"
        assert pre.menciona("by Lemma 2 applied twice", "Lema 2")
        assert pre.menciona("por Bolzano-Weierstrass", "Teorema de Bolzano")

    def test_la_cabecera_cuenta_pruebas(self):
        from nucleo.revisor.informe import InformeDeRevision
        rev = _rev({"p1": {"estado": "no_decidido"}})
        tex = InformeDeRevision("libro.pdf", [({"titulo": "Lema 1"}, rev),
                                              ({"titulo": "Lema 2"}, rev)]).tex()
        assert "2 pruebas" in tex and "2 revisiones" not in tex


def test_premisas_de_una_conclusion():
    from nucleo.revisor import dependencias as dep
    assert dep.premisas("Even n → Even (n ^ 2)") == [dep._forma("Even n")]
    # la premisa de un «para todo» habla de su variable, no de la hipótesis de fuera
    assert dep.premisas("∀ m : ℤ, Even m → Even (m ^ 2)") == []
    assert dep.premisas("Even (n ^ 2)") == []


def test_la_leyenda_explica_solo_lo_que_sale():
    """El párrafo de «Se sigue si vale» y «No comprobado» salía entero aunque la tabla no
    trajera ninguno (20-12-2026)."""
    limpio = _rev({"p1": {"estado": "se_sigue", "certificado": True, "depende": "limpio"}})
    texto = pre.leyenda(limpio)
    assert "Se sigue si vale" not in texto and "No comprobado" not in texto
    assert texto == pre.CERTIFICADO
    con_hecho = _rev({"p1": {"estado": "se_sigue", "certificado": True, "depende": "si_vale"},
                      "p2": {"estado": "no_decidido", "depende": "no_se_sabe"}},
                     formal={"citados": [["enl_p1", "0 ≤ n", "hecho del texto: p1"]]})
    texto = pre.leyenda(con_hecho)
    # el ejemplo es un hecho de ESTA prueba (21-12-2026): con solo F1, «el hecho F2» no existía
    assert pre._LEYENDA_SI_VALE % "F1" in texto and pre.LEYENDA_HECHOS in texto
    assert "F2" not in texto
    assert "«No comprobado»" not in texto and pre.LEYENDA_SE_SIGUE not in texto
    assert pre.SIN_DECIDIR in texto


class TestExplicabilidad:
    """A17 (20-12-2026): cifras con su unidad, lo que confirmó el fichero contado sobre lo que
    halló la sesión, erratas, y lo general una vez."""

    @staticmethod
    def _decidir(decisiones):
        from nucleo.revisor.explicacion import explicar_revision
        rev = _rev(decisiones, formal={"conclusion": "0 < n"},
                   lectura={"hipotesis": [], "conclusion": "0 < n", "pasos": []})
        return {p["clave"]: p for p in explicar_revision(rev)["pasos"]}

    def test_una_linea_por_rotulo_con_su_unidad(self):
        por = self._decidir({
            "p1": {"estado": "no_decidido", "depende": "no_se_sabe"},
            "p2": {"estado": "no_decidido", "depende": "no_se_sabe"},
            "p2.r1": {"estado": "no_decidido", "depende": "no_se_sabe"},
            "pegamento": {"estado": "no_decidido", "depende": "no_se_sabe"},
            "p3": {"estado": "se_sigue", "certificado": True, "depende": "limpio"}})
        items = por["decidir"]["items"]
        assert items[0] == ("«Lean no lo decidió»: 2 pasos, 1 razón dentro de un paso y la "
                            "conclusión")
        assert "«Se sigue»: 1 paso" in items

    def test_lo_que_confirmo_el_fichero(self):
        nota = "La sesión lo encontró, pero el compilado final no lo confirmó: no cuenta."
        por = self._decidir({
            "p1": {"estado": "se_sigue", "certificado": True, "depende": "limpio"},
            "p2": {"estado": "no_decidido", "nota": nota, "depende": "no_se_sabe"},
            "p3": {"estado": "no_decidido", "depende": "no_se_sabe"}})
        assert por["certificar"]["items"][0] == ("El fichero confirmó 1 de los 2 hallazgos de la "
                                                 "sesión; el otro bajó a «Lean no lo decidió»")
        por = self._decidir({"p1": {"estado": "no_decidido", "depende": "no_se_sabe"}})
        assert por["certificar"]["items"][0] == "La sesión no halló nada que confirmar"

    def test_lo_general_va_una_vez(self):
        from nucleo.revisor.informe import _sin_lo_ya_dicho
        uno = [{"clave": "decidir", "titulo": "Lean decidió", "detalle": "Cómo se hace.",
                "items": ["«Se sigue»: 1 paso"], "respaldo": "Lo decide Lean"}]
        dos = [{"clave": "decidir", "titulo": "Lean decidió", "detalle": "Cómo se hace.",
                "items": ["«Se sigue»: 3 pasos"], "respaldo": "Lo decide Lean"}]
        dichos: set = set()
        p1, q1 = _sin_lo_ya_dicho(uno, dichos)
        p2, q2 = _sin_lo_ya_dicho(dos, dichos)
        assert q1 == 0 and p1 == uno
        assert q2 == 2 and p2[0]["detalle"] == "" and p2[0]["respaldo"] == ""
        assert p2[0]["items"] == ["«Se sigue»: 3 pasos"], "los datos de cada prueba se quedan"

    def test_con_dos_pruebas_el_pdf_lo_dice(self):
        from nucleo.revisor.informe import InformeDeRevision
        rev = _rev({"p1": {"estado": "se_sigue", "certificado": True, "depende": "limpio"}},
                   formal={"conclusion": "0 < n"},
                   lectura={"hipotesis": [], "conclusion": "0 < n", "pasos": []})
        tex = InformeDeRevision("libro.pdf", [({"titulo": "Lema 1"}, rev),
                                              ({"titulo": "Lema 2"}, rev)]).tex()
        assert "está explicado en «Lo que se hizo con Lema 1»" in tex
        assert tex.count("Cada paso se probó en su propio comando") == 1

    def test_erratas(self):
        dichos = pre.avisos(_rev({}, formal={"avisos": [
            "La prueba cita del propio documento Teorema 2.1, Lema 3: al modelo se le dio sus "
            "enunciados tal como los escribe el documento."]}))
        assert "se le dieron sus enunciados" in dichos[0]
        # «Por qué no: no se buscó: con nociones abstractas…»
        from nucleo.revisor.explicacion import explicar_revision
        rev = _rev({"p1": {"estado": "no_decidido", "depende": "no_se_sabe"}},
                   formal={"conclusion": "Bueno x", "abstractos": [{"nombre": "Bueno",
                                                                    "tipo": "ℕ → Prop"}]},
                   lectura={"hipotesis": [], "conclusion": "x es bueno", "pasos": []})
        buscar = [a for a in explicar_revision(rev)["apagadas"]
                  if a["nombre"] == "Buscar un contraejemplo del enunciado"]
        assert buscar and buscar[0]["por_que"] == ("con nociones abstractas no hay valores con "
                                                   "que probar")


def test_lo_que_conviene_mirar_separa_las_razones():
    """«p1, p4, p5, p6, p9 y p5.r2 no están comprobados»: una razón no es un paso."""
    from nucleo.revisor import documento as doc
    fila = {"titulo": "Lema 1", "no_se_siguen": [], "huecos_de_cita": [], "no_formalizados": [],
            "sin_decidir": [], "dependen_de_falso": [], "sueltos": [], "cambian": {},
            "hechos": [], "reparto": {"no_comprobado": ["p1", "p4"]},
            "razones": {"no_comprobado": ["p5.r2"]}}
    mirar = [m for _t, m in doc.para_revisar({"filas": [fila]})]
    assert mirar[0].startswith("p1 y p4, y la razón p5.r2 no están comprobados:")
    fila = dict(fila, reparto={}, razones={"no_comprobado": ["p5.r2"], "vacio": ["p2.r1"]})
    mirar = [m for _t, m in doc.para_revisar({"filas": [fila]})]
    assert mirar[0].startswith("La razón p5.r2 no está comprobada:")
    assert mirar[1].startswith("La razón p2.r1 quedó vacía al pasarla a Lean")


class TestCadaCuentaConSuUnidad:
    """21-12-2026, probando la app con un documento de libro: «se siguen 8 de los 10 pasos», «en
    1 encontró un contraejemplo» y «otros 2 pasos Lean no los decidió» sumaban 11, porque el total
    cuenta solo pasos y los otros llevaban también las razones de dentro de un paso. Y la tabla
    ponía «1 de 1» al lado de «Lean no decidió todos los pasos»."""

    @staticmethod
    def _documento():
        from nucleo.revisor import documento as doc

        def d(estado, cert=False):
            return {"estado": estado, "certificado": cert}

        # n par ⇒ n² par: el paso se sigue, la razón que da dentro de él no se decidió
        par = {"veredicto_prueba": "sin_decidir", "veredicto_enunciado": "no_decidido",
               "decisiones": {"p1": d("se_sigue", True), "p1.r1": d("no_decidido"),
                              "pegamento": d("se_sigue", True)}}
        # √2 irracional, por reducción al absurdo, con un paso y su razón refutados
        raiz = {"veredicto_prueba": "no_se_sigue", "veredicto_enunciado": "no_decidido",
                "decisiones": {"p1": d("supuesto"), "p2": d("se_sigue", True),
                               "p3": d("no_decidido"), "p4": d("no_se_sigue", True),
                               "p4.r1": d("no_se_sigue", True),
                               "contradiccion:p1": d("no_decidido"),
                               "pegamento": d("depende_de_falso")}}
        return doc, doc.resumen([({"titulo": "Proposición 1"}, par),
                                 ({"titulo": "Teorema 2"}, raiz)])

    def test_las_cuentas_del_veredicto_suman_el_total(self):
        doc, res = self._documento()
        assert (res["pasos"], res["se_siguen"]) == (4, 2)
        junto = " ".join(doc.frases(res))
        assert "se siguen 2 de los 4 pasos" in junto
        # 2 + 1 + 1 = 4: las razones, aparte y con su nombre
        assert ("En 1 paso y 1 razón dentro de un paso encontró un contraejemplo: no se siguen."
                in junto)
        assert "En 1 paso más Lean no lo decidió, ni en 1 razón dentro de un paso." in junto
        assert "Otros 2 pasos" not in junto

    def test_la_casilla_dice_lo_que_no_entra_en_la_cuenta(self):
        doc, res = self._documento()
        par, raiz = res["filas"]
        assert doc.en_palabras(par) == "1 de 1; sin decidir: la razón p1.r1"
        assert doc.en_palabras(raiz) == (
            "1 de 3; sin decidir: la contradicción de la reducción al absurdo p1; "
            "no se sigue: la razón p4.r1")

    def test_sin_razones_las_frases_no_cambian(self):
        from nucleo.revisor import documento as doc
        rev = {"veredicto_prueba": "sin_decidir", "veredicto_enunciado": "no_decidido",
               "decisiones": {"p1": {"estado": "no_decidido"}, "p2": {"estado": "no_decidido"},
                              "p3": {"estado": "no_se_sigue", "certificado": True}}}
        junto = " ".join(doc.frases(doc.resumen([({"titulo": "Lema 3"}, rev)])))
        assert "Otros 2 pasos Lean no los decidió." in junto
        assert "En 1 paso encontró un contraejemplo: no se sigue." in junto
        assert "razón" not in junto


def test_el_fichero_va_adjunto_aunque_no_se_compacte():
    """21-12-2026, probando la app: el adjunto solo iba con el fichero compacto, y un documento de 5
    pruebas salía con 3 adjuntos (las 2 de contexto corto se enseñaban enteras, sin adjunto)."""
    from nucleo.revisor.informe import InformeDeRevision
    corto = "import Mathlib\n\ntheorem paso_p1 : (1 : ℕ) + 1 = 2 := by\n  norm_num\n"
    assert not pre.fichero_compacto(corto)[1]                       # nada que compactar
    rev = {"veredicto_prueba": "bien_hecha", "veredicto_enunciado": "verdadero",
           "resumen": "", "lectura": {}, "formal": {}, "fichero": corto,
           "decisiones": {"p1": {"estado": "se_sigue", "certificado": True}}}
    inf = InformeDeRevision("libro.txt", [({"titulo": "Ejemplo 1"}, rev)])
    latex = inf.tex()                         # lo que compila `componer`
    assert "\\embedfile" in latex and "filespec=prueba_1.lean" in latex
    assert "va adjunto a este PDF como prueba\\_1.lean" in latex
