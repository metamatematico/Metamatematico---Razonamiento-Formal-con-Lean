# -*- coding: utf-8 -*-
"""Qué pide la consulta se lee en lo que escribió la persona, y eso es lo que se formaliza.

EL FALLO (19-12-2026). Desde que la consulta se traduce al entrar (03-09-2026), las listas
de palabras del chat —en español— se miraban sobre la traducción: «Enuncia el teorema…» y
«demostración visual» no casaban nunca, y el formalizador recibía la traducción como
enunciado. Es la misma clase que `test_traduccion_no_apaga_lean.py`.
"""
import asyncio
import json
import types

import pytest

from nucleo.peticion import lo_que_pregunta, que_pide
from nucleo.rutas import dato

CON_ARCHIVO = ("El usuario tiene cargado el archivo `a.tex`:\n\n```\nDemuestra que todo es "
               "uno\n```\n\nPregunta del usuario sobre ese archivo: %s")


@pytest.mark.parametrize("clase,texto", [
    ("enunciar", "Enuncia el teorema de Lagrange para grupos finitos"),
    ("enunciar", "¿Qué dice el teorema de Bolzano-Weierstrass?"),
    ("enunciar", "¿Cuál es el enunciado del lema de Urysohn?"),
    ("enunciar", "que es el teorema de pitagoras"),
    ("enunciar", "What does Zorn's lemma say?"),
    ("enunciar", "State the Bolzano-Weierstrass theorem"),
    ("visual", "Dame una demostración geométrica del teorema de Pitágoras"),
    ("visual", "¿Cómo lo haría Euclides?, la infinitud de los primos"),
    ("revisar", "Encuentra los errores en esta demostración"),
    ("revisar", "Señala los errores de mi prueba"),
    ("revisar", "revisa mi demostración: sea n par, entonces n^2 es par"),
    ("revisar", CON_ARCHIVO % "encuentra los errores"),
    ("definir", "¿Qué es un grupo abeliano?"),
    ("definir", "hola, que es un grupo?"),
    ("definir", "Explícame qué es un funtor adjunto"),
    ("definir", "explícame los grupos cociente"),
    ("definir", "¿Qué significa demostrar por inducción?"),
    ("definir", "What does uniformly continuous mean?"),
    ("definir", CON_ARCHIVO % "¿qué es un anillo?"),
    # una orden de demostrar manda sobre lo demás
    ("demostrar", "Enuncia y demuestra el teorema de Lagrange"),
    ("demostrar", "Define $f_n(x) = x^n$. Demuestra que la sucesión converge en $[0,1)$"),
    ("demostrar", "Define $f_n(x) = x^n$. Show that the sequence converges on $[0,1)$"),
    ("demostrar", "Demuestra el siguiente enunciado: todo primo mayor que 2 es impar"),
    ("demostrar", "¿Cómo demostrar que raíz de 2 es irracional?"),
    # «que es» en medio no pregunta nada
    ("demostrar", "Demuestra que es continua la función f(x)=x^2"),
    ("demostrar", "Todo espacio métrico que es compacto es completo"),
    # lo que no pide otra cosa se demuestra
    ("demostrar", "Explícame el lema de Zorn"),
    ("demostrar", "Encuentra la solución de los siguientes problemas: x^2=4"),
    ("demostrar", "2+2=4"),
    ("demostrar", ""),
])
def test_que_pide(clase, texto):
    assert que_pide(texto).clase == clase, (texto, que_pide(texto))


def test_el_banco_entero_pide_demostrar():
    """394 consultas en español y sus originales en inglés: ninguna pide otra cosa. Con las
    listas de antes, 5 iban por el camino de las definiciones, que prohíbe demostrar."""
    banco = json.load(open(dato("banco_de_la_transicion.json"), encoding="utf-8"))["consultas"]
    malas = [(x["id"], lado, que_pide(x[lado])) for x in banco for lado in ("es", "en")
             if x[lado] and que_pide(x[lado]).clase != "demostrar"]
    assert len(banco) > 300 and not malas, malas[:5]


def test_las_cuarenta_peticiones():
    """Leído en lo escrito, 40 de 40. Las listas de antes, miradas sobre la traducción, 21."""
    ps = json.load(open(dato("peticiones_de_alumno.json"), encoding="utf-8"))["peticiones"]
    assert len(ps) == 40 and sum(p["antes_bien"] for p in ps) == 21
    assert [p["es"] for p in ps if que_pide(p["es"]).clase != p["pide"]] == []


def test_dice_las_palabras_de_la_persona():
    assert que_pide("Dame una Demostración Geométrica de Pitágoras").por == "Demostración Geométrica"
    assert que_pide("¿Qué es un anillo?").por == "qué es"
    assert que_pide("Sea n un número par").por == ""


def test_el_archivo_no_pide_nada():
    assert lo_que_pregunta(CON_ARCHIVO % "¿qué es un anillo?") == "¿qué es un anillo?"


# ── el camino servido, con un modelo de mentira ───────────────────────────────
class _Basta(Exception):
    """Para el camino en cuanto se ve el prompt que interesa: sin Lean y sin API."""


class _Modelo:
    is_demo = False
    config = types.SimpleNamespace(model="modelo-de-prueba", provider=None)

    def __init__(self, traduccion="", falla=False, hasta=99):
        self.traduccion, self.falla, self.hasta, self.vistos = traduccion, falla, hasta, []

    def _get_client(self):
        return self

    async def generate(self, prompt, system=None, **k):
        from nucleo.graph.traductor import SISTEMA_TRADUCTOR
        if system == SISTEMA_TRADUCTOR:
            self.vistos.append(("traducir", prompt))
            if self.falla:
                raise RuntimeError("sin red")
            return types.SimpleNamespace(content=self.traduccion, model="", stop_reason="end_turn")
        self.vistos.append(("otra", prompt))
        if len([v for v in self.vistos if v[0] == "otra"]) >= self.hasta:
            raise _Basta()
        return types.SimpleNamespace(content="Respuesta del modelo.", model="modelo-de-prueba",
                                     stop_reason="end_turn")

    def prompts(self, cual):
        return [p for c, p in self.vistos if c == cual]


@pytest.fixture(scope="module")
def nucleo():
    from nucleo.core import Nucleo
    n = Nucleo()
    asyncio.run(n.initialize())
    return n


def _pregunta(nucleo, modelo, texto, como="process"):
    nucleo._llm = modelo
    nucleo.__dict__.pop("_traducciones", None)
    try:
        return asyncio.run(getattr(nucleo, como)(texto))
    except _Basta:
        return None


CUERPO = "Demuestra que todo cuerpo finito es conmutativo"


@pytest.mark.parametrize("como", ["process", "demostrar"])
def test_se_formaliza_lo_escrito_y_la_traduccion_va_rotulada(nucleo, como):
    m = _Modelo("Prove that every finite body is commutative", hasta=1)
    _pregunta(nucleo, m, CUERPO, como)
    assert len(m.prompts("traducir")) == 1 and CUERPO in m.prompts("traducir")[0]
    (prompt,) = m.prompts("otra")
    assert "Statement: %s\n" % CUERPO in prompt
    assert "Machine translation" in prompt and "finite body" in prompt
    assert prompt.index(CUERPO) < prompt.index("finite body")


def test_en_ingles_no_se_traduce_ni_se_habla_de_traduccion(nucleo):
    m = _Modelo(hasta=1)
    _pregunta(nucleo, m, "Prove that every finite division ring is commutative")
    assert not m.prompts("traducir") and "translation" not in m.prompts("otra")[0]


@pytest.mark.parametrize("texto,modo,aviso", [
    ("Dame una demostración visual de la infinitud de los primos", "educational_explanation", ""),
    ("Encuentra los errores: sea p primo; entonces p es impar", "conversation", "Verificador"),
])
def test_las_rutas_sin_lean_reciben_lo_escrito_y_lo_avisan(nucleo, texto, modo, aviso):
    """Recibían la traducción: «the infinitude of the cousins»."""
    m = _Modelo("How would Euclid do it, the infinitude of the cousins")
    r = _pregunta(nucleo, m, texto)
    (prompt,) = m.prompts("otra")
    assert texto in prompt and "cousins" not in prompt
    assert r.metadata["mode"] == modo and r.metadata["sin_verificacion_lean"]
    assert aviso in r.metadata.get("aviso_sin_lean", "")


def test_una_conversacion_no_paga_la_traduccion(nucleo):
    m = _Modelo("Hello")
    _pregunta(nucleo, m, "hola, buenos días, ¿cómo estás?")
    assert not m.prompts("traducir")


class TestQuienTraduce:

    def _ingles(self, nucleo, modelo, texto, **k):
        nucleo._llm = modelo

        async def una_consulta():       # `_traductor` es de la consulta: se mira dentro
            return await nucleo._leer_en_ingles(texto, **k), nucleo._traductor
        return asyncio.run(una_consulta())

    def test_el_modelo_elegido_una_sola_vez(self, nucleo):
        nucleo.__dict__.pop("_traducciones", None)
        m = _Modelo("Prove that every finite field is commutative")
        for _ in range(2):
            assert self._ingles(nucleo, m, CUERPO) == (
                "Prove that every finite field is commutative", "modelo-de-prueba")
        assert len(m.prompts("traducir")) == 1
        # la página de visualizaciones enseña esa misma, sin gastar
        t = nucleo.traza_de_la_busqueda(CUERPO)
        assert (t["leida"], t["traductor"]) == (
            "Prove that every finite field is commutative", "modelo-de-prueba")

    @pytest.mark.parametrize("modelo", [
        _Modelo(falla=True), _Modelo(""), _Modelo("La demostración es sencilla: sea K…"),
        _Modelo("```lean\ntheorem t : True := trivial\n```")])
    def test_si_falla_o_no_es_una_traduccion_el_local(self, nucleo, modelo, monkeypatch):
        from nucleo.graph import traductor as T
        monkeypatch.setattr(T, "al_ingles", lambda t: ("LOCAL", True))
        nucleo.__dict__.pop("_traducciones", None)
        assert self._ingles(nucleo, modelo, CUERPO) == ("LOCAL", "local")

    def test_sin_gastar_tambien_el_local(self, nucleo, monkeypatch):
        from nucleo.graph import traductor as T
        monkeypatch.setattr(T, "al_ingles", lambda t: ("LOCAL", True))
        nucleo.__dict__.pop("_traducciones", None)
        m = _Modelo("x")
        assert self._ingles(nucleo, m, CUERPO, con_modelo=False) == ("LOCAL", "local")
        assert not m.vistos

    def test_la_formula_que_no_vuelve_se_anade(self):
        from nucleo.graph.traductor import al_ingles_con
        m = _Modelo("Prove that it is nonnegative")
        texto, _ = asyncio.run(al_ingles_con(m, "Demuestra que $x^2 \\geq 0$"))
        assert texto == "Prove that it is nonnegative $x^2 \\geq 0$"

    def test_el_alumno_lee_quien_fue_y_para_que(self):
        from nucleo.explicabilidad import explicar
        for traductor, dice in (("claude-haiku-5-5", "claude-haiku-5-5, el modelo que elegiste"),
                                ("local", "un traductor local")):
            e = explicar(consulta="Prove it", consulta_original="Demuéstralo", traducida=True,
                         traductor=traductor, peticion=que_pide("Demuestra que 2 es primo"))
            idioma = next(p for p in e.pasos if p.clave == "idioma")
            assert dice in idioma.detalle and "es lo que tú escribiste" in idioma.detalle
            entendi = next(p for p in e.pasos if p.clave == "entendi")
            assert "pediste una demostración (lo dice tu «Demuestra»)" in entendi.detalle


    def test_si_nadie_la_tradujo_se_dice(self):
        """Sin clave y sin el traductor local, se busca en español. Decía «no se tradujo: entró
        ya en inglés» (19-12-2026, la revisión adversarial)."""
        from nucleo.explicabilidad import explicar

        def idioma(texto):
            e = explicar(consulta=texto, consulta_original=texto, traducida=False, traductor="")
            return next(p for p in e.pasos if p.clave == "idioma")
        es = idioma("Demuestra que todo grupo de orden primo es cíclico")
        assert es.titulo == "Tu pregunta no se pudo traducir para buscar"
        assert "en español" in es.detalle and "entró ya en inglés" not in es.detalle
        assert "entró ya en inglés" in idioma("Prove that every group is a group").detalle

    def test_con_un_archivo_el_modelo_traduce_la_pregunta(self, monkeypatch):
        """Iba el archivo entero en la llamada, y lo devuelto se tiraba siempre: traía ```."""
        from nucleo.graph import traductor as T
        monkeypatch.setattr(T, "al_ingles", lambda t: ("LOCAL(%s)" % t[:10], True))
        m = _Modelo("find the mistakes in this proof")
        texto, quien = asyncio.run(T.al_ingles_con(m, CON_ARCHIVO % "encuentra los errores"))
        assert quien == "modelo-de-prueba" and len(m.vistos) == 1
        assert texto.endswith("Pregunta del usuario sobre ese archivo: find the mistakes in this "
                              "proof") and texto.startswith("LOCAL(")
        assert "Demuestra que todo es uno" not in str(m.vistos[0]), "el archivo no se paga"

    def test_lo_que_va_delante_del_enunciado_no_se_busca(self, monkeypatch):
        """Son páginas de definiciones: el local tardaría, y no dicen qué se busca (28-12-2026)."""
        from nucleo.graph import traductor as T
        from nucleo.peticion import sobre_el_archivo
        locales = []
        monkeypatch.setattr(T, "al_ingles", lambda t: (locales.append(t), ("LOCAL", True))[1])
        orden = sobre_el_archivo("a.tex", "de él se nombra esto", "Teorema 3. ENUNCIADO", "demuestra el Teorema 3",
                                 "DEFINICIONES")
        texto, _ = asyncio.run(T.al_ingles_con(_Modelo("prove Theorem 3"), orden))
        assert "ENUNCIADO" in str(locales) and "DEFINICIONES" not in str(locales)
        assert texto.endswith("prove Theorem 3")


def test_dos_consultas_a_la_vez_no_se_pisan(nucleo):
    """El núcleo es uno para todas las pestañas. Con lo escrito en un atributo corriente, el
    Verificador y el chat a la vez podían formalizar cada uno el enunciado del otro."""
    import threading
    juntas, vistos = threading.Barrier(2, timeout=30), {}

    def consulta(texto):
        nucleo._consulta_original = texto
        juntas.wait()                           # las dos han escrito ya
        vistos[texto] = nucleo._consulta_original
    hilos = [threading.Thread(target=consulta, args=(t,)) for t in ("la mía", "la tuya")]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert vistos == {"la mía": "la mía", "la tuya": "la tuya"}

    async def por_tareas():                     # y en un mismo hilo, dos tareas
        async def una(texto):
            nucleo._consulta_original = texto
            await asyncio.sleep(0)
            return nucleo._consulta_original
        return await asyncio.gather(una("A"), una("B"))
    assert asyncio.run(por_tareas()) == ["A", "B"]
    # ni pasa de un núcleo a otro
    from nucleo.core import Nucleo
    nucleo._consulta_original = "X"
    assert Nucleo.__new__(Nucleo)._consulta_original == ""


class TestLosNombresQueCompartenDosTeoremas:

    def test_no_se_elige_uno_en_silencio(self):
        """«El teorema de Lagrange para grupos finitos» salía «the Mean value theorem for
        finite groups»: ganaba el código de Wikidata menor (19-12-2026)."""
        from nucleo.lean import mapas
        for nombre in ("teorema de Lagrange", "teorema de Euler", "teorema de Liouville",
                       "teorema de Cauchy"):
            assert mapas.titulo_en_ingles(nombre) == "", nombre
        assert mapas.titulo_en_ingles("teorema de Rolle") == "Rolle's theorem"

    def test_la_s_del_posesivo_no_es_una_palabra(self):
        from nucleo.lean import mapas
        assert mapas.palabras("Fatou's lemma") == {"fatou"}
        titulos = [t for t, _ in mapas.temas_para("Prove the lemma of Fatou", 2)]
        assert titulos and "Fatou" in titulos[0]
