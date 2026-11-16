# -*- coding: utf-8 -*-
"""El panel que le dice al alumno qué hizo el sistema con su consulta.

QUE SE VIGILA
-------------
No la redacción, que cambiará. Las cuatro reglas que hacen que un panel de
explicabilidad explique algo en vez de decorar:

  1. lo que NO se usó se enseña igual que lo que sí, con su motivo;
  2. una cifra va con su modelo nulo o no va;
  3. lo que falta se dice, no desaparece;
  4. el panel breve cabe en una pantalla, y el completo no se pierde.

Y el ida y vuelta por el diccionario, que es el camino real: el núcleo mete
`a_dict()` en los metadatos y `app.py` lo reconstruye para pintarlo. Si las
claves dejan de encajar, el alumno deja de ver el panel y nada más falla.
"""
import pytest

from nucleo.explicabilidad import (Explicacion, Paso, en_markdown, explicar)


class _Cap:
    def __init__(self, nombre, que_hace):
        self.nombre = nombre
        self.que_hace = que_hace


class _Plan:
    """Un plan del decisor, con lo justo que `explicar` le pide."""
    def __init__(self):
        self.activas = [_Cap("nombres_de_mathlib_en_el_prompt",
                             "inyecta nombres verificados")]
        self.apagadas = [_Cap("emparejador_semantico",
                              "empareja por embeddings")]
        self.motivos = {"emparejador_semantico":
                        "NO bate a su nulo: 13,2 % contra 23,9 % del lexico"}
        self.veredictos = {}
        self.coste = {"llamada": 1, "compilado": 1}


@pytest.fixture
def exp():
    return explicar(
        area="LinearAlgebra", lectura="",
        contexto={"relevant_skills": ["linear-algebra"],
                  "mathlib_verificado": {"linear-algebra": ["Module.Basis"]},
                  "procedencia": "emparejador"},
        plan=_Plan(), rondas=2, estado_lean="ERROR",
        error_lean="type mismatch", veredicto="no_verificado")


class TestLoQueNoSeUsaTambienSeCuenta:
    """La regla que más dice de este sistema."""

    def test_una_capacidad_apagada_aparece_con_su_motivo(self, exp):
        nombres = [a["nombre"] for a in exp.apagadas]
        assert "emparejador_semantico" in nombres
        a = next(x for x in exp.apagadas if x["nombre"] == "emparejador_semantico")
        assert "nulo" in a["por_que"], (
            "una capacidad apagada sin decir por qué es ruido: lo que explica "
            "es que se midió y perdió")

    def test_el_panel_las_pinta(self, exp):
        md = en_markdown(exp)
        assert "Qué NO se usó" in md
        assert "emparejador_semantico" in md

    def test_las_medidas_van_antes_que_las_que_no_aplicaban(self):
        """«Se midió y perdió» enseña más que «su guarda no aplicaba»."""
        e = Explicacion(
            pasos=[Paso("x", "X", detalle="d")],
            apagadas=[{"nombre": "guarda", "que_hace": "", "por_que":
                       "su guarda no aplica a esta consulta"},
                      {"nombre": "medida", "que_hace": "", "por_que":
                       "NO bate a su nulo: 0,4 contra 0,9"}])
        md = en_markdown(e)
        assert md.index("medida") < md.index("guarda")


class TestCadaCifraConSuNulo:

    def test_el_vocabulario_no_se_publica_sin_su_nulo(self, exp):
        """Y las dos cifras son las de la medición, no unas escritas a mano: el
        panel decía «23,9 %» cuando el fichero dice 21,5 (15-11-2026)."""
        from nucleo.cifras import medida, porcentaje
        real, nulo = medida("nombres_de_mathlib_en_el_prompt")
        assert real is not None, "falta data/recuperacion_proofnet.json"
        p = next(p for p in exp.pasos if p.clave == "vocabulario")
        assert p.items, "la fixture ofrece un nombre"
        assert porcentaje(real) in p.respaldo and porcentaje(nulo) in p.respaldo, (
            "una precisión sin decir lo que da el azar no explica nada: no se "
            "sabe si es mucho o poco")
        assert "23,9" not in p.respaldo

    def test_sin_nombres_no_se_inventa_respaldo(self):
        e = explicar(contexto={})
        p = next(p for p in e.pasos if p.clave == "vocabulario")
        assert not p.respaldo, (
            "si no se ofreció ningún nombre, citar la precisión del "
            "vocabulario es citar una cifra que no se usó aquí")


class TestLoQueFaltaSeDice:

    def test_sin_area_ni_lectura_lo_dice(self):
        p = next(p for p in explicar().pasos if p.clave == "entendi")
        assert "no consta" in p.detalle

    def test_sin_skills_lo_dice(self):
        p = next(p for p in explicar(contexto={}).pasos if p.clave == "grafo")
        assert "ningún concepto" in p.detalle

    def test_sin_plan_no_hay_paso_de_decisor_pero_no_revienta(self):
        e = explicar(contexto={"relevant_skills": ["x"]}, plan=None)
        assert [p.clave for p in e.pasos]
        assert not e.apagadas and not e.coste


class TestElPanelBreve:

    def test_el_breve_es_mas_corto_que_el_completo(self):
        e = Explicacion(
            pasos=[Paso("x", "X", detalle="d", items=["i%d" % i
                                                      for i in range(12)])],
            apagadas=[{"nombre": "c%d" % i, "que_hace": "",
                       "por_que": "NO bate a su nulo. " + "y " * 200}
                      for i in range(9)])
        breve, largo = en_markdown(e), en_markdown(e, breve=False)
        assert len(breve) < len(largo) / 2

    def test_el_breve_dice_cuantas_se_deja(self):
        e = Explicacion(
            pasos=[Paso("x", "X", detalle="d")],
            apagadas=[{"nombre": "c%d" % i, "que_hace": "", "por_que": "m"}
                      for i in range(9)])
        assert "5 capacidades más apagadas" in en_markdown(e)

    def test_no_corta_a_mitad_de_palabra(self):
        e = Explicacion(
            pasos=[Paso("x", "X", detalle="d")],
            apagadas=[{"nombre": "c", "que_hace": "",
                       "por_que": "palabra " * 80}])
        md = en_markdown(e)
        assert "palabr\n" not in md and "palabr —" not in md


class TestElCaminoReal:
    """Núcleo -> metadatos -> app.py. Si esto se rompe, el panel desaparece."""

    def test_el_dict_reconstruye_la_explicacion(self, exp):
        d = exp.a_dict()
        rehecha = Explicacion(pasos=[Paso(**p) for p in d["pasos"]],
                              apagadas=d["apagadas"], coste=d["coste"])
        assert en_markdown(rehecha) == en_markdown(exp), (
            "`app.py` reconstruye el panel con `Paso(**d)` desde los "
            "metadatos; si las claves de `a_dict` dejan de encajar con el "
            "constructor, el alumno deja de ver el panel y nada mas falla")

    def test_el_nucleo_mete_la_clave_en_los_metadatos(self):
        """Que nadie quite el cable sin enterarse."""
        import ast
        import io
        import os
        ruta = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "nucleo", "core.py")
        arbol = ast.parse(io.open(ruta, encoding="utf-8").read())
        claves = {n.value for n in ast.walk(arbol)
                  if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        assert "explicabilidad" in claves, (
            "core.py ya no mete `explicabilidad` en los metadatos de la "
            "respuesta: el panel del chat se queda vacio")


class TestElRecorridoEntero:
    """Desde el input hasta el output, y en ese orden.

    El panel existe para que el alumno pueda SEGUIR SU PROPIA CONSULTA. Si
    empieza en «que entendi» se salta la traduccion, que es justo el punto
    donde mas facil es perder algo y el mas invisible de todos; si termina en
    «que dijo Lean» se salta que la respuesta vuelve a su idioma por una
    decision explicita y no por inercia.
    """

    @pytest.fixture
    def completo(self):
        return explicar(
            consulta="Is 17 prime?",
            consulta_original="¿Es 17 un numero primo?",
            traducida=True,
            area="number-theory",
            contexto={"relevant_skills": ["prime-numbers"],
                      "mathlib_verificado": {"prime-numbers": ["Nat.Prime"]},
                      "procedencia": "chat"},
            plan=_Plan(), rondas=1,
            modulos=["Mathlib.Data.Nat.Prime"],
            reparacion="ERROR -> SUCCESS",
            nombres_dudosos=["Nat.isPrimo"],
            nombres_desmentidos=["Nat.Prime.two_le"],
            veredicto="verificado", estado_lean="SUCCESS",
            codigo="theorem t : Nat.Prime 17 := by decide")

    def test_el_primer_paso_es_la_traduccion(self, completo):
        assert completo.pasos[0].clave == "idioma", (
            "la traduccion es lo primero que le pasa a la consulta y lo mas "
            "invisible: un panel que empieza despues esconde el punto donde "
            "mas facil es perder el sentido de la pregunta")

    def test_la_traduccion_ensena_las_dos_frases(self, completo):
        items = " ".join(completo.pasos[0].items)
        assert "¿Es 17 un numero primo?" in items and "Is 17 prime?" in items, (
            "decir «se tradujo» sin ensenar a que no permite al alumno "
            "detectar que se tradujo mal, que es para lo que sirve decirlo")

    def test_el_ultimo_paso_es_la_salida(self, completo):
        assert completo.pasos[-1].clave == "salida"

    def test_el_orden_es_el_del_recorrido(self, completo):
        claves = [p.clave for p in completo.pasos]
        esperado = ["idioma", "entendi", "grafo", "vocabulario", "modulos",
                    "reparacion", "decisor", "lean", "salida"]
        assert claves == esperado, (
            "los pasos se ordenan como le pasaron a la consulta, no por "
            "interes: ordenarlos por lo que mejor mide da un panel mas lucido "
            "y le quita lo unico que lo hace util, seguir el hilo")

    def test_sin_traduccion_el_panel_lo_dice_igual(self):
        e = explicar(consulta="Is 17 prime?",
                     consulta_original="Is 17 prime?", traducida=False)
        assert e.pasos[0].clave == "idioma"
        assert "no se tradujo" in e.pasos[0].titulo.lower()


class TestElVeredictoSeNombraYSeExplica:
    """`no_verificado` a secas no le dice nada a nadie."""

    @pytest.mark.parametrize("v", ["verificado", "parcial", "refutado",
                                   "sin_teorema", "vacuo", "no_verificado",
                                   "timeout", "sin_entorno"])
    def test_los_ocho_veredictos_se_explican(self, v):
        from nucleo.explicabilidad import VEREDICTO
        e = explicar(veredicto=v, estado_lean="X")
        paso = [p for p in e.pasos if p.clave == "lean"][0]
        assert v in paso.detalle, "el veredicto se nombra"
        assert VEREDICTO[v][:30] in paso.detalle, (
            "y se explica: un alumno no sabe que significa `%s`" % v)

    def test_el_rechazo_ensena_lo_que_dijo_lean(self):
        e = explicar(veredicto="no_verificado", estado_lean="ERROR",
                     error_lean="unknown identifier 'Nat.isPrimo'")
        paso = [p for p in e.pasos if p.clave == "lean"][0]
        assert "Nat.isPrimo" in paso.detalle, (
            "cuando Lean rechaza, el error literal es lo mas util que hay: "
            "es lo unico que le dice al alumno DONDE mirar")

    def test_el_verificado_no_repite_el_error(self):
        e = explicar(veredicto="verificado", estado_lean="SUCCESS",
                     error_lean="ruido que sobrevivio de un intento anterior")
        paso = [p for p in e.pasos if p.clave == "lean"][0]
        assert "ruido que sobrevivio" not in paso.detalle

    def test_las_rondas_dicen_que_solo_se_acepta_si_mejora(self):
        e = explicar(veredicto="verificado", estado_lean="SUCCESS", rondas=2)
        paso = [p for p in e.pasos if p.clave == "lean"][0]
        assert "mejoraba" in paso.detalle, (
            "es la condicion que separa un lazo de una deriva, y sin ella "
            "«reintento 2 veces» suena a que el sistema insiste hasta que "
            "sale, que es lo contrario de lo que hace")


class TestLosModulosVanConSuEvidencia:
    """El paso 3 lleva su cifra, y tambien lo que se quito de el.

    El modulo de cada nombre ofrecido va siempre: sin el, 282 de las 284
    consultas de ProofNet que reciben un nombre reciben alguno que Lean no
    puede resolver. Proponer ADEMAS modulos vecinos del grafo se midio —18
    de 20 enunciados elaboran, los mismos que un conjunto fijo de tres— y se
    quito del codigo el 2026-09-21. Ensenar solo lo que gana seria
    publicidad; callar lo que se quito, otra forma de lo mismo.
    """

    def test_los_modulos_van_con_su_cifra(self):
        e = explicar(modulos=["Mathlib.Data.Nat.Prime"])
        paso = [p for p in e.pasos if p.clave == "modulos"][0]
        assert "282" in paso.respaldo, (
            "el paso 3 tiene que decir por que va siempre: sin el, 282 de 284")
        assert "quit" in paso.respaldo.lower(), (
            "y que proponer modulos vecinos se midio y se quito")

    def test_sin_modulos_no_hay_paso(self):
        assert not [p for p in explicar().pasos if p.clave == "modulos"]

    def test_el_area_va_con_su_nulo(self):
        e = explicar(area="number-theory")
        paso = [p for p in e.pasos if p.clave == "entendi"][0]
        assert "33,3" in paso.respaldo, (
            "62,1 % suena bien hasta que se sabe contra que: la clase "
            "mayoritaria acierta el 33,3 %")


class TestLoQueLeeUnAlumnoEstaEnCastellano:
    """Tres fallos que la primera consulta real destapó.

    Ninguno de los tres rompía nada: la cifra era correcta, el panel se
    pintaba y el codigo estaba. Lo que fallaba era que el alumno entendia
    otra cosa, que es el fallo que ningun test normal ve.
    """

    def test_el_punto_decimal_no_se_lee_como_millares(self):
        """«18.000 contra 18.000» se lee «dieciocho mil». Y son 18."""
        from nucleo.decisor import _cifra
        assert _cifra(18.0) == "18"
        assert _cifra(1.262) == "1,262"
        assert _cifra(7.78) == "7,78"
        assert _cifra(0.065) == "0,065"
        assert "." not in _cifra(1.091), (
            "en castellano el punto son los millares: una cifra con punto "
            "decimal en un texto para el alumno dice otro numero")

    def test_el_coste_local_se_dice_en_castellano(self):
        """«6 local» no es castellano, y calla lo que importa: que fue gratis."""
        from nucleo.explicabilidad import coste_en_palabras
        t = coste_en_palabras({"compilado de Lean": 1, "local": 6})
        assert "1 compilado de Lean" in t
        assert "6 pasos locales" in t and "no cuestan nada" in t
        assert "6 local," not in t

    def test_el_coste_en_singular_no_dice_1_pasos(self):
        from nucleo.explicabilidad import coste_en_palabras
        assert coste_en_palabras({"local": 1}).startswith("1 paso local")

    def test_el_coste_de_cero_no_se_enumera(self):
        from nucleo.explicabilidad import coste_en_palabras
        assert "llamada" not in coste_en_palabras(
            {"llamada al modelo": 0, "local": 3})

    def test_el_codigo_ensena_el_teorema_y_no_los_imports(self):
        """Seis `import Mathlib.…` es lo unico que no habla de su pregunta."""
        codigo = ("import Mathlib.Data.Real.Basic\n"
                  "import Mathlib.NumberTheory.Real.Irrational\n"
                  "import Mathlib.Tactic.Ring\n"
                  "import Mathlib.Tactic.Linarith\n"
                  "import Mathlib.Tactic.NormNum\n"
                  "import Mathlib.Tactic.Positivity\n"
                  "theorem sqrt2 : Irrational (Real.sqrt 2) :=\n"
                  "  irrational_sqrt_two")
        e = explicar(veredicto="verificado", estado_lean="SUCCESS",
                     codigo=codigo)
        items = [p for p in e.pasos if p.clave == "lean"][0].items
        assert any("theorem" in i for i in items), (
            "cortando por las seis primeras lineas salian seis imports y ni "
            "una linea de matematicas")
        assert not any(i.startswith("import ") for i in items)

    def test_si_solo_hay_encabezado_se_ensena_el_encabezado(self):
        """Mejor el import que un hueco en blanco sin explicar."""
        e = explicar(veredicto="verificado", estado_lean="SUCCESS",
                     codigo="import Mathlib.Data.Real.Basic")
        items = [p for p in e.pasos if p.clave == "lean"][0].items
        assert items == ["import Mathlib.Data.Real.Basic"]


# ── el informe del teorema espectral (15-11-2026) ───────────────────────────
class _CapReal:
    def __init__(self, nombre):
        from nucleo.decisor import CAPACIDADES
        c = next(x for x in CAPACIDADES if x.nombre == nombre)
        self.nombre, self.que_hace = c.nombre, c.que_hace


class _PlanServido:
    """Las capacidades que corrieron en la consulta del teorema espectral."""
    def __init__(self):
        nombres = ["revision_de_sintaxis", "clasificacion_por_palabras_clave",
                   "nombres_de_mathlib_en_el_prompt", "mapas_de_mathlib_en_el_prompt",
                   "contexto_del_grafo_en_el_sistema", "premisas_hibridas",
                   "cascada_por_estado", "mathlib_entero_ante_error",
                   "modelo_de_orden_de_cascada", "lo_que_lean_uso_en_el_grafo",
                   "verificacion_con_lean"]
        self.activas = [_CapReal(n) for n in nombres]
        self.apagadas = []
        self.motivos = {"nombres_de_mathlib_en_el_prompt": "precisión 21,5 contra 1,45",
                        "contexto_del_grafo_en_el_sistema": "gratis y sin contraindicación",
                        "verificacion_con_lean": "es el propósito del sistema, no un extra"}
        self.veredictos = {}


class TestLoQueSeDiceEsLoQuePaso:
    """Lo que el informe del teorema espectral decía de más o de menos."""

    @pytest.fixture
    def espectral(self):
        import types
        return explicar(
            consulta="Prove the Spectral theorem of linear algebra",
            consulta_original="Demuestra el teorema espectral del álgebra lineal",
            traducida=True, area="algebra",
            revision=types.SimpleNamespace(rasgos={"sin_notacion": 1}, tramos=[], avisos=[]),
            contexto={"relevant_skills": ["linear-algebra", "tactic-ring"],
                      "mathlib_verificado": {"linear-algebra": "Module, LinearMap"}},
            plan=_PlanServido(), estado_lean="SUCCESS", veredicto="verificado",
            modulos=["Mathlib.Algebra.Module.Defs"],
            codigo=("import Mathlib.Algebra.Module.Defs\n"
                    "import Mathlib.Analysis.InnerProductSpace.Spectrum\n"
                    "import Mathlib.Tactic.Ring\n"
                    "import Mathlib.Analysis.InnerProductSpace.Basic\n"
                    "open Real\n"
                    "theorem t {E : Type*} [NormedAddCommGroup E] "
                    "[InnerProductSpace ℝ E] : True := trivial\n"),
            lo_que_lean_uso={"disponible": True, "enunciado": {}, "prueba": {}},
            actuaron={"reparacion": [{"faltaban": ["eigenvectorBasis"],
                                      "modulos": ["Mathlib.Analysis.InnerProductSpace.Spectrum"],
                                      "antes": "ERROR", "despues": "SUCCESS"}],
                      "entero_probado": False, "cascada": False},
            grafos={"busqueda": {"nodos": [{"id": "linear-algebra", "clase": "CONCEPTO"},
                                           {"id": "tactic-ring", "clase": "TACTICA"}]}})

    def _paso(self, e, clave):
        return next(p for p in e.pasos if p.clave == clave)

    def test_verificado_no_promete_que_el_teorema_sea_tu_pregunta(self):
        """Que el teorema de Lean sea la pregunta lo decide el modelo: en el
        camino servido no hay juez de fidelidad."""
        from nucleo.explicabilidad import VEREDICTO
        assert "no es una opinión" not in VEREDICTO["verificado"]
        assert "no puede comprobar" in VEREDICTO["verificado"]
        assert "lo decidió el modelo" in VEREDICTO["refutado"]

    def test_encendida_no_es_actuo(self, espectral):
        """Sin un `sorry`, la cascada y lo suyo no corren aunque estén
        encendidos, y el panel no puede decir que corrieron."""
        p = self._paso(espectral, "decisor")
        actuaron = [i.split(" — ")[0] for i in p.items]
        for idle in ("cascada_por_estado", "modelo_de_orden_de_cascada",
                     "premisas_hibridas", "mathlib_entero_ante_error",
                     "revision_de_sintaxis", "mapas_de_mathlib_en_el_prompt"):
            assert idle not in actuaron, idle
            assert idle in p.detalle, idle
        for hizo in ("verificacion_con_lean", "nombres_de_mathlib_en_el_prompt",
                     "clasificacion_por_palabras_clave", "lo_que_lean_uso_en_el_grafo"):
            assert hizo in actuaron, hizo
        assert "ningún `sorry`" in p.detalle

    def test_la_regla_del_decisor_se_dice_entera(self, espectral):
        p = self._paso(espectral, "decisor")
        assert "gratis" in p.detalle and "propósito" in p.detalle
        assert "cada una corre sólo si su evidencia gana" not in p.detalle

    def test_lo_que_costo_no_sale_del_catalogo(self, espectral):
        from nucleo.explicabilidad import coste_en_palabras
        assert espectral.coste == {}, "el núcleo pone lo medido al terminar"
        t = coste_en_palabras({"medido": True, "llamadas": 2, "entrada": 9812,
                               "salida": 3140, "dolares": 0.0026,
                               "modelos": {"claude-haiku-5-5": 2},
                               "compilados": 2, "segundos_lean": 61})
        # los millares, con espacio duro: «9 812» no se parte al final de línea
        assert "2 llamadas al modelo claude-haiku-5-5" in t and "9\u00a0812" in t
        assert "2 compilados de Lean" in t and "pasos locales" not in t

    def test_cada_import_dice_de_donde_salio(self, espectral):
        items = " ".join(self._paso(espectral, "modulos").items)
        assert "por los nombres que ofreció el grafo" in items
        assert "los añadió la reparación" in items and "InnerProductSpace.Spectrum" in items
        assert "la cabecera fija" in items and "Mathlib.Tactic.Ring" in items
        assert "por palabras que aparecen en el código" in items
        assert "«InnerProductSpace»" in items

    def test_la_reparacion_dice_que_faltaba_y_que_se_puso(self, espectral):
        d = self._paso(espectral, "reparacion").detalle
        assert "`eigenvectorBasis`" in d and "InnerProductSpace.Spectrum" in d
        assert "->" not in d and "SUCCESS" not in d

    def test_sin_notacion_no_se_cita_la_proteccion_de_la_notacion(self, espectral):
        idioma = self._paso(espectral, "idioma")
        assert not idioma.respaldo
        assert any("no traía notación" in i for i in idioma.items)
        import types
        con = explicar(consulta="Prove x^2 >= 0", consulta_original="Demuestra x^2 >= 0",
                       traducida=True,
                       revision=types.SimpleNamespace(rasgos={"sin_notacion": 0},
                                                      tramos=["x^2 >= 0"], avisos=[]))
        assert "15 014" in self._paso(con, "idioma").respaldo

    def test_una_tactica_activada_no_se_cuenta_como_concepto(self, espectral):
        d = self._paso(espectral, "grafo").detalle
        assert d.startswith("2 nodos (1 concepto y 1 táctica)"), d

    def test_nunca_y_1_mas(self):
        from nucleo.explicabilidad import _lista
        assert "y 1 más" not in _lista(list("abcdefg"), 6)
        assert _lista(list("abcdefgh"), 6).endswith("y 2 más")

    def test_el_motivo_de_cada_capacidad_se_dice_con_sus_cifras(self):
        """Con el plan de verdad del decisor: «precisión de los nombres: 21,5 %,
        frente a 1,45 % de …», y no el «(%) 21,531 contra 1,452» interno."""
        from nucleo.cifras import medida, porcentaje
        from nucleo.decisor import Contexto, decidir
        real, nulo = medida("nombres_de_mathlib_en_el_prompt")
        e = explicar(plan=decidir(Contexto(consulta="x", area="algebra")), area="algebra",
                     estado_lean="SUCCESS", veredicto="verificado",
                     contexto={"relevant_skills": ["linear-algebra"],
                               "mathlib_verificado": {"linear-algebra": "Module"}},
                     actuaron={"reparacion": [], "entero_probado": False, "cascada": False})
        items = " ".join(self._paso(e, "decisor").items)
        assert "%s, frente a %s" % (porcentaje(real), porcentaje(nulo)) in items
        assert "(%)" not in items and "%.3f" % real not in items.replace(",", ".")

    def test_la_salida_no_dice_que_se_traduce_de_vuelta(self):
        e = explicar(consulta="Is 17 prime?", consulta_original="¿Es 17 primo?",
                     traducida=True)
        d = self._paso(e, "salida").detalle
        assert "vuelve a tu idioma" not in d and "directamente en tu idioma" in d
