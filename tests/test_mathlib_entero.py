# -*- coding: utf-8 -*-
"""El reintento con Mathlib entero y la prueba compuesta (07-11-2026).

Tres cosas que se cablearon juntas y que estos tests sujetan sin Lean:

1. EL MODO «MATHLIB ENTERO». La cabecera recortada no trae todo; si con ella
   sale ERROR, el camino servido compila otra vez con `import Mathlib` entero
   (`Nucleo._mathlib_entero_si_compila`) y, si así compila, la consulta sigue
   con Mathlib entero —cascada incluida— por una variable de contexto
   (`client.con_mathlib_entero`).
2. LA PRUEBA COMPUESTA CUENTA. Si la cascada cierra todos los `sorry`, la
   prueba compuesta se verifica entera y es el resultado. El mensaje decía que
   no se había verificado, y era falso.
3. LO QUE ENCONTRÓ `exact?`. La prueba compuesta escribe el lema sugerido, no
   la búsqueda literal.
"""
import asyncio

import pytest

from nucleo.lean import cascada_sesion
from nucleo.lean.client import (LeanClient, LeanResult, LeanResultStatus,
                                cabecera_entera, con_mathlib_entero,
                                mathlib_entero)
from nucleo.rutas import RAIZ

CODIGO = ("import Mathlib\n\ntheorem t (a b : ℝ) : a + b = b + a := by\n  sorry\n")


def _correr(c):
    bucle = asyncio.new_event_loop()
    try:
        return bucle.run_until_complete(c)
    finally:
        bucle.close()


# ── 1. el modo ──────────────────────────────────────────────────────────────
class TestElModo:

    def test_cabecera_entera_cambia_solo_los_import_del_principio(self):
        t = "import Mathlib.Tactic.Ring\nimport Mathlib.Data.Real.Basic\n\nopen Real\ntheorem x : 1 = 1 := rfl"
        assert cabecera_entera(t) == "import Mathlib\nopen Real\ntheorem x : 1 = 1 := rfl"

    def test_fuera_del_modo_la_cabecera_sigue_recortada(self):
        cl = LeanClient(project_path=RAIZ)
        lineas = cl._normalize_code(CODIGO).splitlines()
        assert "import Mathlib" not in lineas
        assert any(l.startswith("import Mathlib.") for l in lineas)

    def test_dentro_del_modo_queda_un_solo_import_mathlib(self):
        cl = LeanClient(project_path=RAIZ)
        with con_mathlib_entero():
            n = cl._normalize_code(CODIGO)
        lineas = n.splitlines()
        assert lineas[0] == "import Mathlib"
        assert sum(1 for l in lineas if l.startswith("import ")) == 1
        assert "theorem t" in n

    def test_el_modo_se_restaura_al_salir(self):
        assert mathlib_entero() is False
        with con_mathlib_entero():
            assert mathlib_entero() is True
            with con_mathlib_entero(False):
                assert mathlib_entero() is False
            assert mathlib_entero() is True
        assert mathlib_entero() is False

    def test_check_code_con_mathlib_entero_compila_con_la_cabecera_entera(self, monkeypatch):
        cl = LeanClient(project_path=RAIZ)
        vio = {}

        async def falso(ruta):
            vio["texto"] = open(ruta, encoding="utf-8").read()
            return LeanResult(status=LeanResultStatus.SORRY, messages=[])

        monkeypatch.setattr(cl, "_run_lean_check", falso)
        _correr(cl.check_code(CODIGO, mathlib_entero=True))
        assert vio["texto"].splitlines()[0] == "import Mathlib"
        assert mathlib_entero() is False, "el modo tiene que acabar con la llamada"


# ── 2. la sesión deja Mathlib entero al fichero ─────────────────────────────
def test_la_sesion_no_abre_mathlib_entero(monkeypatch):
    """Con Mathlib entero el REPL se comería la memoria: `resolver` devuelve
    None ANTES de tocar la sesión, y el llamante va al fichero."""
    tocada = []
    monkeypatch.setattr(cascada_sesion, "compartida", lambda: tocada.append(1))

    class Cliente:
        def _normalize_code(self, c):
            return "import Mathlib\n" + c

    r = _correr(cascada_sesion.resolver("theorem t : 1 = 1 := by\n  sorry", Cliente(), []))
    assert r is None and not tocada


# ── 3. lo que encontró `exact?` ─────────────────────────────────────────────
class TestLaSugerencia:

    def test_se_lee_el_try_this(self):
        m = [{"severity": "info", "data": "Try this:\n  [apply] exact complete_of_compact"}]
        assert cascada_sesion.sugerencia_de(m, "exact?") == "exact complete_of_compact"

    def test_un_termino_partido_se_junta_en_una_linea(self):
        m = [{"data": "Try this: exact\n  NumberField.RingOfIntegers.instIsDedekindDomain\n    K"}]
        assert (cascada_sesion.sugerencia_de(m, "exact?")
                == "exact NumberField.RingOfIntegers.instIsDedekindDomain K")

    def test_solo_para_las_busquedas(self):
        m = [{"data": "Try this: exact foo"}]
        assert cascada_sesion.sugerencia_de(m, "simp") == ""

    def test_ensamblar_escribe_la_sugerencia_y_si_no_la_busqueda(self):
        codigo = "theorem t : P := by\n  sorry"
        c = cascada_sesion.CierrePorEstado("cierra", ganadora="exact?", linea=2, columna=2,
                                           sugerencia="exact h_p")
        assert cascada_sesion.ensamblar(codigo, [c]).endswith("  exact h_p")
        assert cascada_sesion.ensamblar(codigo, [c], con_sugerencias=False).endswith("  exact?")


# ── 4. el reintento en el núcleo ────────────────────────────────────────────
def _nucleo_con(lean):
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    n._lean = lean
    return n


class LeanFalso:
    def __init__(self, estado, errores=False):
        self.estado, self.errores, self.llamadas = estado, errores, []

    async def check_code(self, code, exigir_teorema=True, mathlib_entero=False):
        self.llamadas.append(mathlib_entero)
        msgs = [{"severity": "error", "data": "boom"}] if self.errores else []
        return LeanResult(status=self.estado, messages=msgs,
                          codigo_verificado="import Mathlib\n" + code)


ERROR = LeanResult(status=LeanResultStatus.ERROR,
                   messages=[{"severity": "error", "data": "failed to synthesize UniformSpace ℝ"}])


class TestElReintento:

    def test_se_queda_con_mathlib_entero_si_compila(self):
        lean = LeanFalso(LeanResultStatus.SUCCESS)
        code, r, entero = _correr(_nucleo_con(lean)._mathlib_entero_si_compila("X", ERROR))
        assert entero and r.status == LeanResultStatus.SUCCESS
        assert code.startswith("import Mathlib") and lean.llamadas == [True]

    def test_un_sorry_sin_errores_tambien_vale(self):
        lean = LeanFalso(LeanResultStatus.SORRY)
        _c, r, entero = _correr(_nucleo_con(lean)._mathlib_entero_si_compila("X", ERROR))
        assert entero and r.status == LeanResultStatus.SORRY

    def test_si_sigue_fallando_se_queda_lo_que_habia(self):
        lean = LeanFalso(LeanResultStatus.ERROR, errores=True)
        code, r, entero = _correr(_nucleo_con(lean)._mathlib_entero_si_compila("X", ERROR))
        assert not entero and r is ERROR and code == "X"

    def test_lo_que_rechaza_el_verificador_no_se_reintenta(self):
        from nucleo.lean.client import SIN_TEOREMA
        rechazo = LeanResult(status=LeanResultStatus.ERROR,
                             messages=[{"severity": "error", "data": SIN_TEOREMA}])
        lean = LeanFalso(LeanResultStatus.SUCCESS)
        _c, _r, entero = _correr(_nucleo_con(lean)._mathlib_entero_si_compila("X", rechazo))
        assert not entero and lean.llamadas == []


# ── 5. el mensaje de la prueba compuesta ────────────────────────────────────
def test_el_mensaje_ya_no_dice_que_no_se_verifico(monkeypatch):
    """`resolver` compila la prueba compuesta en modo estricto: el mensaje
    decía «no se volvió a verificar» y era falso (error del 06-11-2026)."""

    async def resolver(codigo, cliente, orden_de):
        return {"cerrados": 1, "total": 1, "ganadoras": ["exact?"], "codigo": "COMPUESTA"}

    monkeypatch.setattr(cascada_sesion, "resolver", resolver)

    class Cascada:
        def orden_para(self, *a, **k):
            return []

    n = _nucleo_con(None)
    n._solver_cascade = Cascada()
    msg, _c, _v, comp = _correr(n._try_solve_sorries(
        "theorem t : 1 = 1 := by\n  sorry\n", ERROR, por_estado=True))
    assert comp == "COMPUESTA"
    assert "verificó la prueba completa" in msg and "no se volvió" not in msg


def test_el_decisor_conoce_el_reintento():
    from nucleo.core import _TODAS_LAS_GOBERNADAS
    from nucleo.decisor import CAPACIDADES
    cap = next(c for c in CAPACIDADES if c.nombre == "mathlib_entero_ante_error")
    assert cap.evidencia is not None and cap.evidencia.fichero.startswith("reintento_con_mathlib_entero")
    assert "mathlib_entero_ante_error" in _TODAS_LAS_GOBERNADAS
