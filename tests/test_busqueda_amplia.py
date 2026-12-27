# -*- coding: utf-8 -*-
"""La última búsqueda, en toda Mathlib (27-12-2026). Con un Lean de mentira: lo que
cierra de verdad lo mide `scripts/busqueda_en_toda_mathlib.py`."""
import asyncio
import json
from pathlib import Path

from nucleo.core import Nucleo
from nucleo.intento import Intento
from nucleo.lean import busqueda_amplia as ba
from nucleo.lean.client import LeanResult, LeanResultStatus as E

RAIZ = Path(__file__).resolve().parent.parent
UNO = "import Mathlib.Data.Real.Basic\n\nopen Real\ntheorem uno : 1 + 1 = 2 := by\n  sorry"
DOS = "theorem dos : 2 + 2 = 4 ∧ 1 = 1 := by\n  -- sorry\n  exact ⟨sorry, by sorry⟩"


class _Lean:
    """Contesta lo que diga `mensajes(texto)`; sin nada, todo compila."""

    def __init__(self, mensajes=lambda t: [], solo=lambda t: True):
        self.mensajes, self.solo, self.vistos = mensajes, solo, []

    def _normalize_code(self, c):
        return c

    async def check_code(self, texto, exigir_teorema=True, fiel=False, mathlib_entero=False):
        self.vistos.append(texto)
        if fiel:
            return LeanResult(status=E.SORRY, messages=self.mensajes(texto))
        return LeanResult(status=E.SUCCESS if self.solo(texto) else E.ERROR,
                          codigo_verificado=texto)


def _m(texto, aguja, dato, gravedad="info"):
    return {"pos": {"line": texto[:texto.index(aguja)].count("\n") + 1, "column": 0},
            "severity": gravedad, "data": dato}


def _cierra(lean, *codigos):
    return asyncio.run(ba.cerrar(lean, list(codigos)))


def test_un_fichero_con_cada_enunciado_en_su_sitio():
    lean = _Lean()
    assert _cierra(lean, UNO, DOS) is None and len(lean.vistos) == 1, "una sola compilación"
    t = lean.vistos[0]
    assert t.count("import ") == 1 and t.startswith("import Mathlib\n")
    assert t.index("namespace CasoN0") < t.index("theorem uno") < t.index("end CasoN0") \
        < t.index("namespace CasoN1") < t.index("theorem dos")
    # el `sorry` del comentario no se toca; los otros tres, sí
    assert t.count("sorry") == 1 and t.count("exact?") == 3 * 2


def test_se_queda_con_lo_que_encontro_y_lo_compila_solo():
    lean = _Lean(lambda t: [_m(t, "theorem dos", "declaration uses `sorry`", "warning"),
                            _m(t, "theorem uno", "ELEGIDA:exact?"),
                            _m(t, "theorem uno", "Try this:\n  [apply] exact Nat.foo\n    bar")])
    k, r, tacticas = _cierra(lean, UNO, DOS)
    assert k == 0 and r.is_success and tacticas == ["exact Nat.foo bar"]
    assert "exact Nat.foo bar" in lean.vistos[1] and "theorem dos" not in lean.vistos[1]
    assert "sorry" not in lean.vistos[1]


def test_si_lo_sugerido_no_se_deja_releer_va_el_bloque():
    lean = _Lean(lambda t: [_m(t, "theorem uno", "ELEGIDA:exact?"),
                            _m(t, "theorem uno", "Try this: exact raro")],
                 solo=lambda t: "exact raro" not in t)
    k, r, _ = _cierra(lean, UNO)
    assert k == 0 and "first | " in r.codigo_verificado


def test_lo_que_no_cuenta():
    # se apoyó en el otro enunciado, que está en `sorry`
    trampa = _Lean(lambda t: [_m(t, "theorem dos", "ELEGIDA:exact?"),
                              _m(t, "theorem dos", "ELEGIDA:rfl"),
                              _m(t, "theorem dos", "Try this: exact CasoN0.uno")])
    assert _cierra(trampa, UNO, DOS) is None
    # cerró en el fichero común y no sola
    sola = _Lean(lambda t: [_m(t, "theorem uno", "ELEGIDA:simp")], solo=lambda t: False)
    assert _cierra(sola, UNO) is None
    # un error, o ninguna marca
    assert _cierra(_Lean(lambda t: [_m(t, "theorem uno", "ELEGIDA:simp"),
                                    _m(t, "theorem uno", "unsolved goals", "error")]), UNO) is None


# ── cuándo corre ─────────────────────────────────────────────────────────────
def _nucleo(lean, juicio=True):
    n = Nucleo.__new__(Nucleo)
    n._pruebas, n._lean, n._llm, n.juzgados = None, lean, None, []

    async def _dictamen(i, pregunta, _corre):
        if i.se_puede_juzgar:
            n.juzgados.append(i.codigo)
            i.fiel = juicio
    n._dictamen = _dictamen
    return n


def _intentar(n, *estados, corre=("varios_intentos", "busqueda_en_toda_mathlib")):
    async def uno(k):
        e, codigo = estados[k - 1]
        return Intento(codigo=codigo, result=LeanResult(status=e), numero=k)
    return asyncio.run(n._intentar("¿1+1=2?", set(corre), uno))


GANA_SIMP = dict(mensajes=lambda t: [_m(t, "theorem uno", "ELEGIDA:simp")])


def test_corre_una_vez_tras_el_ultimo_intento_y_se_juzga():
    lean = _Lean(**GANA_SIMP)
    n = _nucleo(lean)
    mejor, todos = _intentar(n, (E.SORRY, UNO), (E.ERROR, "roto"), (E.SORRY, UNO))
    assert mejor.verifica and mejor.numero == 1 and mejor.mathlib_entero and mejor.por_la_cascada
    assert mejor.en_toda_mathlib == ["simp"] and len(todos) == 3 and len(n.juzgados) == 1
    # los dos `sorry` dicen lo mismo: va uno
    assert lean.vistos[0].count("theorem uno") == 1 and "roto" not in lean.vistos[0]
    assert mejor.actuaron["en_toda_mathlib"] is True
    from nucleo.explicabilidad import _pasos_de_los_intentos
    p = {x.clave: x for x in _pasos_de_los_intentos([i.en_breve() for i in todos], mejor.en_breve())}
    assert p["en_toda_mathlib"].items == ["simp"]


def test_no_corre_si_no_hace_falta_o_si_el_decisor_la_apaga():
    for estados, corre in (([(E.SUCCESS, "theorem t : 1 = 1 := rfl")], ("busqueda_en_toda_mathlib",)),
                           ([(E.ERROR, "roto")], ("busqueda_en_toda_mathlib",)),
                           ([(E.SORRY, UNO)], ())):
        lean = _Lean(**GANA_SIMP)
        mejor, _ = _intentar(_nucleo(lean), *estados, corre=corre)
        assert lean.vistos == [] and mejor.numero == 1


def test_si_la_busqueda_falla_se_entrega_lo_que_habia():
    class Roto(_Lean):
        async def check_code(self, *a, **k):
            raise RuntimeError("sin memoria")
    mejor, _ = _intentar(_nucleo(Roto()), (E.SORRY, UNO), corre=("busqueda_en_toda_mathlib",))
    assert mejor.result.status == E.SORRY and mejor.actuaron["en_toda_mathlib"] is False


def test_lo_medido_es_lo_que_corre():
    """La regla escrita antes: cierra de más en las dos campañas, y lo dice el fichero."""
    d = json.loads((RAIZ / "data" / "busqueda_en_toda_mathlib_2026-12-27.json")
                   .read_text(encoding="utf-8"))
    for camp in ("29-10", "27-10"):
        assert any(f.get("con_toda_mathlib") for f in d["campanas"][camp]["filas"]), camp
    assert d["resumen"]["con_toda_mathlib"] > d["resumen"]["la_servida"]
    from scripts.busqueda_ampliada import FAMILIAS
    assert FAMILIAS["hoy"] == list(ba.RUTAS)
