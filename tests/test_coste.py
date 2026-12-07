"""
El sistema tiene que saber lo que cuesta.

El cliente LLM capturaba `input_tokens` y `output_tokens` de cada llamada y los
tiraba: nada los sumaba, nada los persistía. Se notó cuando una tanda del banco
de fidelidad se comió el saldo de la API sin que nadie pudiera decir en qué.

Es el mismo patrón contra el que este repo ya tiene una suite entera
(`test_ui_coherencia`): una cifra que importa y que nadie mide. Aquí la cifra
son dólares.
"""
import io
import json
import os

import pytest

from nucleo.llm.contador import Contador, PRECIOS, precio_de, RUTA


@pytest.fixture(autouse=True)
def _limpio():
    """Cada test parte de cero y deja el disco como estaba."""
    previo = io.open(RUTA, encoding="utf-8").read() if os.path.exists(RUTA) else None
    Contador.reiniciar()
    yield
    Contador.reiniciar()
    if previo is not None:
        io.open(RUTA, "w", encoding="utf-8").write(previo)


class TestPrecios:

    def test_los_modelos_actuales_tienen_tarifa(self):
        for m in ("claude-opus-5", "claude-sonnet-5", "claude-haiku-4-5"):
            assert precio_de(m) != (0.0, 0.0), f"{m} sin tarifa"

    def test_la_salida_cuesta_mas_que_la_entrada(self):
        """Importa porque los tokens de PENSAMIENTO se facturan como salida, y
        los modelos actuales piensan por defecto."""
        for m, (entrada, salida) in PRECIOS.items():
            assert salida > entrada, m

    def test_un_id_con_sufijo_de_fecha_cae_al_prefijo(self):
        assert precio_de("claude-opus-5-20260101") == precio_de("claude-opus-5")

    def test_un_modelo_desconocido_no_inventa_precio(self):
        """Devolver 0 es honesto; inventar una tarifa sería peor que no medir."""
        assert precio_de("modelo-que-no-existe") == (0.0, 0.0)


class TestContador:

    def test_calcula_el_coste_de_una_llamada(self):
        # 1M de entrada y 1M de salida en Opus 5 = 5 + 25
        c = Contador.registrar("claude-opus-5", entrada=1_000_000,
                               salida=1_000_000)
        assert c == pytest.approx(30.0)
        assert Contador.total() == pytest.approx(30.0)

    def test_acumula_entre_llamadas_y_modelos(self):
        Contador.registrar("claude-opus-5", 1_000_000, 0)      # 5
        Contador.registrar("claude-sonnet-5", 1_000_000, 0)    # 2
        assert Contador.total() == pytest.approx(7.0)
        assert "claude-opus-5" in Contador.resumen()
        assert "claude-sonnet-5" in Contador.resumen()

    def test_persiste_en_disco(self):
        """De proceso, no de sesión: lo que importa es la factura, no una
        ejecución."""
        Contador.registrar("claude-opus-5", 1_000_000, 0)
        d = json.load(io.open(RUTA, encoding="utf-8"))
        assert d["por_modelo"]["claude-opus-5"]["dolares"] == pytest.approx(5.0)

    def test_dos_procesos_no_se_borran_las_llamadas(self):
        """27-10-2026: cada proceso cargaba el libro una vez y lo reescribía
        entero, y el juez de fidelidad, que corrió junto a la tanda B, se
        quedó sin sus llamadas. Ahora cada uno suma lo suyo a lo que hay."""
        Contador.registrar("claude-opus-5", 1_000_000, 0)                # $5
        d = json.load(io.open(RUTA, encoding="utf-8"))                  # otro proceso
        d["por_modelo"]["claude-sonnet-5"] = {"llamadas": 1, "entrada": 1_000_000,
                                              "salida": 0, "dolares": 2.0}
        io.open(RUTA, "w", encoding="utf-8").write(json.dumps(d))
        Contador.registrar("claude-opus-5", 1_000_000, 0)                # $5 más
        d = json.load(io.open(RUTA, encoding="utf-8"))
        assert d["por_modelo"]["claude-sonnet-5"]["dolares"] == pytest.approx(2.0)
        assert d["por_modelo"]["claude-opus-5"]["dolares"] == pytest.approx(10.0)
        # y los topes de este proceso cuentan solo lo suyo
        assert Contador.total() == pytest.approx(10.0)

    def test_el_resumen_cuadra_con_las_partes(self):
        Contador.registrar("claude-opus-5", 500_000, 200_000)
        Contador.registrar("claude-sonnet-5", 300_000, 100_000)
        lineas = Contador.resumen().splitlines()
        total = float(lineas[-1].split()[-1])
        assert total == pytest.approx(Contador.total())

    def test_un_contador_roto_no_tumba_el_sistema(self, monkeypatch):
        """La contabilidad es secundaria: si falla, la respuesta sale igual."""
        monkeypatch.setattr(Contador, "_guardar",
                            classmethod(lambda cls: (_ for _ in ()).throw(IOError)))
        with pytest.raises(IOError):
            Contador._guardar()
        # y el cliente lo envuelve en try/except
        import inspect
        from nucleo.llm import client
        fuente = inspect.getsource(client.LLMClient.generate)
        i = fuente.index("Contador.registrar")
        assert "except Exception" in fuente[i:i + 400]


class TestElGastoDeUnaConsulta:
    """15-11-2026: el informe del alumno decía «Lo que costó: 3 compilados de
    Lean, 8 pasos locales» en una consulta que hizo dos llamadas a Haiku y dos
    compilados. Era la suma del catálogo del decisor, no lo gastado, y callaba
    las llamadas al modelo. Ahora se cuenta mientras la consulta corre."""

    def test_cuenta_las_llamadas_y_los_compilados_de_su_consulta(self):
        from nucleo.llm.contador import apuntar_compilado, gasto_de_la_consulta
        with gasto_de_la_consulta() as g:
            Contador.registrar("claude-haiku-5-5", 1_000_000, 1_000_000)
            apuntar_compilado(12.0)
            apuntar_compilado(8.0)
        d = g.a_dict()
        assert d["medido"] and d["llamadas"] == 1 and d["compilados"] == 2
        assert d["dolares"] == pytest.approx(0.60)       # 0,10 + 0,50
        assert d["segundos_lean"] == pytest.approx(20.0)
        assert d["modelos"] == {"claude-haiku-5-5": 1}

    def test_dos_consultas_a_la_vez_no_se_mezclan(self):
        """La app atiende varias sesiones: cada consulta ve solo lo suyo."""
        import asyncio
        from nucleo.llm.contador import gasto_de_la_consulta

        async def una(n):
            with gasto_de_la_consulta() as g:
                for _ in range(n):
                    await asyncio.sleep(0)
                    Contador.registrar("claude-haiku-5-5", 10, 10)
            return g.llamadas

        async def dos():
            return await asyncio.gather(una(3), una(1))

        assert asyncio.run(dos()) == [3, 1]

    def test_fuera_de_una_consulta_no_cuenta_nada_ni_falla(self):
        from nucleo.llm.contador import apuntar_compilado, gasto_en_curso
        apuntar_compilado(1.0)
        Contador.registrar("claude-haiku-5-5", 10, 10)
        assert gasto_en_curso() is None

    def test_el_nucleo_mide_la_respuesta_y_aparte_lo_de_despues(self):
        """`process` cuenta la respuesta y, por separado, el llenado de huecos,
        que gasta DESPUÉS de responder; y el cliente de Lean apunta cada
        fichero que compila."""
        import inspect
        from nucleo.core import Nucleo
        from nucleo.lean.client import LeanClient
        fuente = inspect.getsource(Nucleo.process)
        assert fuente.count("gasto_de_la_consulta()") == 2
        assert "_apuntar_el_gasto" in fuente
        assert "apuntar_compilado" in inspect.getsource(LeanClient.check_code)

    def test_lo_medido_llega_al_rastro_del_alumno(self):
        import types
        from nucleo.core import Nucleo
        from nucleo.llm.contador import Gasto
        r = types.SimpleNamespace(metadata={"explicabilidad": {"pasos": [{"clave": "x"}],
                                                                "coste": {"local": 8}}})
        Nucleo._apuntar_el_gasto(r, Gasto(llamadas=2, compilados=2),
                                 Gasto(llamadas=1, compilados=1))
        coste = r.metadata["explicabilidad"]["coste"]
        assert coste["medido"] and coste["llamadas"] == 2 and "local" not in coste
        assert coste["despues"]["llamadas"] == 1
        assert r.metadata["gasto"] == coste


class TestElEsfuerzoEsUnaPalanca:
    """Los modelos actuales traen pensamiento adaptativo ACTIVO y esfuerzo
    `high` por defecto, y los tokens de pensamiento se facturan como salida.

    Sin fijar `effort`, cada formalización y cada traducción piensan al máximo
    — y ninguna de las dos es una tarea de razonamiento profundo: el trabajo
    duro lo hace Lean, que es gratis.
    """

    def test_hay_campo_effort_con_valor_barato(self):
        from nucleo.llm.client import LLMConfig
        assert hasattr(LLMConfig, "effort")
        assert LLMConfig().effort in ("low", "medium")

    def test_se_pasa_a_la_api(self):
        import inspect
        from nucleo.llm import client
        fuente = inspect.getsource(client.LLMClient.generate)
        assert '"output_config"' in fuente
        assert '"effort"' in fuente

    def test_va_dentro_de_output_config_no_al_nivel_de_arriba(self):
        """`effort` suelto en la llamada es un 400."""
        import inspect
        from nucleo.llm import client
        fuente = inspect.getsource(client.LLMClient.generate)
        assert '_kw["output_config"] = {"effort"' in fuente


def test_la_respuesta_dice_si_el_tope_la_corto():
    """Con el pensamiento adaptativo lo pensado cuenta contra `max_tokens`, y
    el 27-10-2026 el suelo perdió 34 de 123 respuestas por el tope sin que
    nada lo dijera. La API lo dice en `stop_reason`, y ahora llega."""
    import asyncio
    import types
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider

    class _Mensajes:
        def create(self, **kw):
            return types.SimpleNamespace(
                content=[], model="claude-haiku-5-5", stop_reason="max_tokens",
                # sin tokens: el contador no apunta nada en data/uso_llm.json
                usage=types.SimpleNamespace(input_tokens=0, output_tokens=0))

    llm = LLMClient(LLMConfig(provider=LLMProvider.ANTHROPIC, model="claude-haiku-5-5",
                              api_key="sk-ant-prueba"))
    llm._client = types.SimpleNamespace(messages=_Mensajes())
    r = asyncio.run(llm.generate("p", sin_historial=True))
    assert (r.content, r.stop_reason) == ("", "max_tokens")


def test_gemini_groq_y_deepseek_van_sin_historial_y_dicen_el_corte():
    """27-11-2026: fuera de Anthropic se mandaba la conversación entera aunque se
    pidiera `sin_historial` (el reintento del revisor llevaba dentro el primer
    intento, y la formalización N, las N-1 anteriores), y el corte por el tope no
    llegaba en `stop_reason`, así que el revisor reintentaba con el mismo tope."""
    import asyncio
    import types
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider

    vistas = []

    class _Completions:
        def create(self, **kw):
            vistas.append([m["content"] for m in kw["messages"]][1:])   # sin el system
            return types.SimpleNamespace(
                choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="hola"),
                                               finish_reason="length")],
                usage=None)                 # sin tokens: nada en data/uso_llm.json

    for proveedor, modelo in ((LLMProvider.GROQ, "llama-3.3-70b-versatile"),
                              (LLMProvider.DEEPSEEK, "deepseek-chat")):
        llm = LLMClient(LLMConfig(provider=proveedor, model=modelo, api_key="clave-de-prueba"))
        llm._client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=_Completions()))
        asyncio.run(llm.generate("primero"))
        r = asyncio.run(llm.generate("segundo", sin_historial=True))
        assert (r.stop_reason, vistas[-1]) == ("max_tokens", ["segundo"]), proveedor
        asyncio.run(llm.generate("tercero"))
        assert vistas[-1] == ["primero", "hola", "segundo", "hola", "tercero"], proveedor

    class _Modelos:
        def generate_content(self, model, contents, config):
            vistas.append([c["parts"][0]["text"] for c in contents])
            return types.SimpleNamespace(
                text="hola", usage_metadata=None,
                candidates=[types.SimpleNamespace(
                    finish_reason=types.SimpleNamespace(name="MAX_TOKENS"))])

    llm = LLMClient(LLMConfig(provider=LLMProvider.GOOGLE, model="gemini-2.5-flash",
                              api_key="clave-de-prueba"))
    llm._client = types.SimpleNamespace(models=_Modelos())
    asyncio.run(llm.generate("primero"))
    r = asyncio.run(llm.generate("segundo", sin_historial=True))
    assert (r.stop_reason, vistas[-1]) == ("max_tokens", ["segundo"])


def test_los_topes_grandes_van_por_streaming():
    """El SDK se niega a mandar sin streaming max_tokens > 21 333 (20-11-2026: el
    reintento del revisor con 32 000 murió así, sin salir). Por encima de
    `TOPE_SIN_STREAMING`, `messages.stream` y su `get_final_message()`; hasta él,
    `create`, como siempre. El esfuerzo viaja igual por los dos."""
    import asyncio
    import types
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider, TOPE_SIN_STREAMING

    vistas = []
    mensaje = types.SimpleNamespace(
        content=[types.SimpleNamespace(type="text", text="hola")], model="claude-haiku-5-5",
        stop_reason="end_turn", usage=types.SimpleNamespace(input_tokens=0, output_tokens=0))

    class _Flujo:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return mensaje

    class _Mensajes:
        def create(self, **kw):
            vistas.append(("create", kw["max_tokens"], kw.get("output_config")))
            return mensaje

        def stream(self, **kw):
            vistas.append(("stream", kw["max_tokens"], kw.get("output_config")))
            return _Flujo()

    llm = LLMClient(LLMConfig(provider=LLMProvider.ANTHROPIC, model="claude-haiku-5-5",
                              api_key="sk-ant-prueba", effort="low"))
    llm._client = types.SimpleNamespace(messages=_Mensajes())
    for tope in (TOPE_SIN_STREAMING, TOPE_SIN_STREAMING + 1, 64000):
        r = asyncio.run(llm.generate("p", sin_historial=True, max_tokens=tope))
        assert (r.content, r.stop_reason) == ("hola", "end_turn")
    esfuerzo = {"effort": "low"}
    assert vistas == [("create", TOPE_SIN_STREAMING, esfuerzo),
                      ("stream", TOPE_SIN_STREAMING + 1, esfuerzo), ("stream", 64000, esfuerzo)]


def test_el_respaldo_de_app_apunta_lo_que_gasta():
    """27-11-2026: `call_anthropic` de app.py —el camino cuando el Núcleo no
    responde— llamaba a Anthropic sin pasar por el contador, y su gasto no
    entraba en data/uso_llm.json."""
    fuente = io.open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                  "app.py"), encoding="utf-8").read()
    i = fuente.index("def call_anthropic(")
    bloque = fuente[i:fuente.index("\ndef ", i + 1)]
    assert "Contador.registrar(" in bloque, "el respaldo vuelve a gastar sin apuntarlo"
