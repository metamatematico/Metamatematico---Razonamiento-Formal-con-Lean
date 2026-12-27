# -*- coding: utf-8 -*-
"""Otro intento cuando el primero no vale, y el juez que avisa pero no decide.

Con campañas ya grabadas sobre las mismas 392 consultas, un intento da 153
verificadas y fieles y hasta tres, 192 (`scripts/varios_intentos.py`, sin gastar API). Aquí se comprueba el mecanismo, con un Lean y un modelo de mentira."""
import asyncio
import json
import types
from pathlib import Path

import pytest

from nucleo.core import _TODAS_LAS_GOBERNADAS, Nucleo
from nucleo.intento import Intento, el_mejor
from nucleo.lean.client import LeanResultStatus as E
from nucleo.memoria_de_pruebas import MemoriaDePruebas

RAIZ = Path(__file__).resolve().parent.parent
BIEN = "theorem t : 2 + 2 = 4 := by norm_num"
SORRY = "theorem t : 2 + 2 = 4 := by sorry"
TODO = {"varios_intentos", "aviso_de_fidelidad"}


def _r(estado):
    return types.SimpleNamespace(status=estado, is_success=estado == E.SUCCESS,
                                 codigo_verificado="")


def _i(estado, codigo=None, **kw):
    return Intento(codigo=codigo or (BIEN if estado == E.SUCCESS else SORRY), result=_r(estado), **kw)


class TestCualSeEntrega:

    def test_el_orden(self):
        fiel = _i(E.SUCCESS, numero=2)
        otra_cosa = _i(E.SUCCESS, numero=1, fiel=False)
        parcial, error = _i(E.SORRY), _i(E.ERROR)
        vacuo = _i(E.SUCCESS, codigo="theorem t : True := trivial")
        assert el_mejor([otra_cosa, fiel]) is fiel
        assert el_mejor([otra_cosa, parcial]) is otra_cosa, "lo verificado no se tira: se avisa"
        assert el_mejor([vacuo, parcial]) is parcial
        assert el_mejor([error, parcial]) is parcial

    def test_a_igual_rango_el_primero(self):
        a, b = _i(E.SORRY, numero=1), _i(E.SORRY, numero=2)
        assert el_mejor([a, b]) is a

    @pytest.mark.parametrize("estado,otro", [
        (E.SORRY, True), (E.ERROR, True), (E.SUCCESS, False),
        (E.TIMEOUT, False), (E.NOT_AVAILABLE, False)])
    def test_cuando_se_repite(self, estado, otro):
        """Un plazo agotado o un servidor sin Lean no se arreglan pagando otra vez."""
        assert _i(estado).pide_otro is otro

    def test_una_refutacion_no_se_manda_al_juez(self):
        """Diría lo contrario de lo preguntado A PROPÓSITO, y el juez la daría por infiel."""
        r = _i(E.SUCCESS, codigo="-- REFUTATION: es falso\ntheorem t : ¬ (2 + 2 = 5) := by norm_num")
        assert r.verifica and not r.se_puede_juzgar and not r.pide_otro


def _nucleo(juicios=(), memoria=None, lean=None):
    n = Nucleo.__new__(Nucleo)
    n._pruebas, n._lean, n._llm = memoria, lean, None
    juicios = list(juicios)

    async def _dictamen(i, pregunta, _corre):
        if i.se_puede_juzgar and juicios:
            i.fiel = juicios.pop(0)
    n._dictamen = _dictamen
    return n


def _corre(n, salidas, corre=TODO):
    hechos = []

    async def uno(k):
        hechos.append(k)
        s = salidas[k - 1]
        if isinstance(s, Exception):
            raise s
        if s is not None:
            s.numero = k
        return s
    mejor, todos = asyncio.run(n._intentar("¿2+2=4?", corre, uno))
    return mejor, todos, hechos


class TestCuantasVeces:

    def test_si_el_primero_vale_no_se_paga_otro(self):
        _, _, hechos = _corre(_nucleo([True]), [_i(E.SUCCESS), _i(E.SUCCESS)])
        assert hechos == [1]

    def test_si_queda_en_sorry_se_repite_y_se_entrega_el_mejor(self):
        mejor, todos, hechos = _corre(_nucleo(), [_i(E.SORRY), _i(E.SUCCESS)])
        assert hechos == [1, 2] and mejor.numero == 2 and len(todos) == 2

    def test_si_no_es_lo_preguntado_se_repite_y_si_no_mejora_se_entrega_con_aviso(self):
        mejor, _, hechos = _corre(_nucleo([False]), [_i(E.SUCCESS), _i(E.SORRY), _i(E.SORRY)])
        assert hechos == [1, 2, 3] and mejor.numero == 1 and mejor.fiel is False

    def test_nunca_mas_de_tres(self):
        _, _, hechos = _corre(_nucleo(), [_i(E.SORRY) for _ in range(9)])
        assert hechos == [1, 2, 3]

    def test_el_decisor_lo_apaga(self):
        _, _, hechos = _corre(_nucleo(), [_i(E.SORRY), _i(E.SUCCESS)], corre=set())
        assert hechos == [1]

    def test_que_falle_el_segundo_no_tira_el_primero(self):
        mejor, _, hechos = _corre(_nucleo(), [_i(E.SORRY), RuntimeError("sin saldo")])
        assert hechos == [1, 2] and mejor.numero == 1

    def test_que_falle_el_primero_se_dice(self):
        with pytest.raises(RuntimeError, match="sin saldo"):
            _corre(_nucleo(), [RuntimeError("sin saldo"), _i(E.SUCCESS)])

    def test_pasado_el_tope_no_se_empieza_otro(self, monkeypatch):
        from nucleo import core
        monkeypatch.setattr(core, "TOPE_PARA_REPETIR_S", -1)
        _, _, hechos = _corre(_nucleo(), [_i(E.SORRY), _i(E.SUCCESS)])
        assert hechos == [1]


class _Lean:
    """Acepta lo que no lleve `sorry`, y apunta qué se le pidió compilar."""

    def __init__(self, acepta=True):
        self.visto, self.acepta = [], acepta

    async def check_code(self, codigo, mathlib_entero=False, **kw):
        self.visto.append((codigo, mathlib_entero))
        bien = self.acepta and "sorry" not in codigo
        return _r(E.SUCCESS if bien else E.ERROR)


class TestLaMemoriaPasaPorLean:

    @pytest.fixture
    def memoria(self, tmp_path):
        return MemoriaDePruebas(str(tmp_path / "m.jsonl"))

    def test_la_misma_pregunta_no_paga_y_lean_vuelve_a_comprobar(self, memoria):
        memoria.guarda(pregunta="Hola, ¿2+2=4?", codigo=BIEN, veredicto="verificado", explicacion="e")
        lean = _Lean()
        mejor, _, hechos = _corre(_nucleo(memoria=memoria, lean=lean), [])
        assert hechos == [] and mejor.de_memoria == "pregunta" and mejor.verifica
        assert [c for c, _ in lean.visto] == [BIEN]

    def test_si_ya_no_compila_se_formaliza_como_siempre(self, memoria):
        memoria.guarda(pregunta="¿2+2=4?", codigo=BIEN, veredicto="verificado")
        mejor, _, hechos = _corre(_nucleo(memoria=memoria, lean=_Lean(acepta=False)), [_i(E.SUCCESS)])
        assert hechos == [1] and mejor.de_memoria == ""

    def test_se_comprueba_con_la_cabecera_con_que_se_verifico(self, memoria):
        """`check_code` recorta `import Mathlib`: sin decírselo, la prueba guardada fallaría."""
        memoria.guarda(pregunta="¿2+2=4?", codigo="import Mathlib\n" + BIEN, veredicto="verificado")
        lean = _Lean()
        mejor, _, _ = _corre(_nucleo(memoria=memoria, lean=lean), [])
        assert lean.visto[0][1] is True and mejor.mathlib_entero


class TestLoQueSeRecuerda:

    @pytest.fixture
    def m(self, tmp_path):
        return MemoriaDePruebas(str(tmp_path / "sub" / "m.jsonl"))

    def test_lo_que_la_persona_dijo_manda(self, m):
        i = m.guarda(pregunta="p", codigo=BIEN, veredicto="verificado", fiel=False)
        assert m.de_la_pregunta("p") is None, "el juez vio una diferencia: no se sirve solo"
        assert m.opina(i, True) and m.de_la_pregunta("p")["id"] == i
        assert m.opina(i, False) and m.de_la_pregunta("p") is None
        assert m.rechazados("p") == ["theorem t : 2 + 2 = 4"]

    def test_no_confunde_dos_preguntas(self, m):
        m.guarda(pregunta="Sea G un grupo", codigo=BIEN, veredicto="verificado")
        assert m.de_la_pregunta("  sea   G un grupo. ")
        assert m.de_la_pregunta("Sea g un grupo") is None, "G y g son dos letras"

    def test_del_mismo_enunciado_da_la_prueba(self, m):
        m.guarda(pregunta="p", codigo=BIEN, veredicto="verificado")
        assert m.del_enunciado(SORRY.replace("theorem t", "theorem otro"))["codigo"] == BIEN
        assert m.del_enunciado("theorem t : 2 + 2 = 5 := by sorry") is None

    def test_una_linea_rota_no_tumba_las_demas(self, m):
        m.guarda(pregunta="p", codigo=BIEN, veredicto="verificado")
        with open(m.ruta, "a", encoding="utf-8") as fh:
            fh.write('{"tipo": "prueba", "id": \n')
        m.guarda(pregunta="q", codigo=BIEN, veredicto="verificado")
        assert m.de_la_pregunta("p") and m.de_la_pregunta("q")

    def test_opinar_de_algo_que_no_existe_dice_que_no(self, m):
        assert m.opina("nada", True) is False

    def test_no_se_publica_y_solo_la_enciende_la_app(self):
        """Son las preguntas de quien usa la app; y una campaña que la leyera mediría la
        memoria y no el sistema."""
        assert "data/grabaciones/" in (RAIZ / ".gitignore").read_text(encoding="utf-8")
        quien = [str(p.relative_to(RAIZ)).replace("\\", "/")
                 for d in ("nucleo", "pages", "scripts") for p in (RAIZ / d).rglob("*.py")
                 if ".recordar_pruebas(" in p.read_text(encoding="utf-8")]
        assert quien == ["nucleo/arranque_de_la_app.py"]


class TestElJuez:

    def _juzga(self, monkeypatch, proveedor, respuesta):
        from nucleo import fidelidad
        llamadas = []

        async def juzgar(llm, pregunta, codigo):
            llamadas.append(pregunta)
            if isinstance(respuesta, Exception):
                raise respuesta
            return respuesta
        monkeypatch.setattr(fidelidad, "juzgar", juzgar)
        monkeypatch.setattr(fidelidad, "cliente", lambda **k: None)
        n = Nucleo.__new__(Nucleo)
        n._llm = types.SimpleNamespace(config=types.SimpleNamespace(provider=proveedor),
                                       _effective_api_key=lambda: "k")
        i = _i(E.SUCCESS)
        asyncio.run(n._dictamen(i, "p", TODO))
        return i, llamadas

    def test_apunta_lo_que_vio(self, monkeypatch):
        from nucleo.llm.client import LLMProvider
        i, _ = self._juzga(monkeypatch, LLMProvider.ANTHROPIC, (False, "otro grupo"))
        assert (i.fiel, i.motivo) == (False, "otro grupo") and i.verifica

    def test_si_falla_se_entrega_igual_la_prueba(self, monkeypatch):
        from nucleo.llm.client import LLMProvider
        i, _ = self._juzga(monkeypatch, LLMProvider.ANTHROPIC, RuntimeError("caído"))
        assert i.fiel is None and i.verifica and not i.pide_otro

    def test_solo_con_el_proveedor_con_que_se_calibro(self, monkeypatch):
        from nucleo.llm.client import LLMProvider
        _, llamadas = self._juzga(monkeypatch, LLMProvider.GROQ, (True, ""))
        assert llamadas == []


def test_las_dos_capacidades_leen_su_cifra_del_fichero():
    from nucleo.decisor import CAPACIDADES
    d = json.loads((RAIZ / "data" / "varios_intentos_2026-12-27.json").read_text(encoding="utf-8"))
    o = d["ordenes"]["29-10 primero"]
    for nombre, real, nulo in (("varios_intentos", o["tres"], o["uno"]),
                               ("aviso_de_fidelidad", o["tres_con_juez"], o["tres"])):
        c = next(c for c in CAPACIDADES if c.nombre == nombre)
        assert nombre in _TODAS_LAS_GOBERNADAS
        assert real["fieles"] > nulo["fieles"]
        assert c.evidencia.fichero == "varios_intentos_2026-12-27.json"


def test_el_panel_dice_cuantas_veces_y_si_es_lo_preguntado():
    from nucleo.explicabilidad import _pasos_de_los_intentos
    a, b = _i(E.SORRY, numero=1), _i(E.SUCCESS, numero=2, fiel=False, motivo="otro grupo.")
    pasos = {p.clave: p for p in _pasos_de_los_intentos([a.en_breve(), b.en_breve()], b.en_breve())}
    assert "Se entrega el intento 2" in pasos["intentos"].detalle and len(pasos["intentos"].items) == 2
    assert "«otro grupo»" in pasos["fidelidad"].detalle and "17 de 20" in pasos["fidelidad"].respaldo
    uno = _i(E.SUCCESS, numero=1)
    assert _pasos_de_los_intentos([uno.en_breve()], uno.en_breve()) == [], "sin nada que contar, nada"


def test_el_nucleo_no_usa_constantes_que_no_existen():
    """27-12-2026: al quitar 200 líneas se fue `_BLOQUE_LEAN` con ellas. Importar no
    fallaba: fallaba cada consulta, al sacar el código de la respuesta del modelo."""
    import re
    fuente = (RAIZ / "nucleo" / "core.py").read_text(encoding="utf-8")
    faltan = {u for u in re.findall(r"self\.(_[A-Z][A-Z_]+)\b", fuente) if not hasattr(Nucleo, u)}
    assert not faltan, faltan
