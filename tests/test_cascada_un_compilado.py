# -*- coding: utf-8 -*-
"""La cascada en un compilado, y los dos fallos que casi la dan por buena.

QUE CAMBIO
----------
Cada tactica costaba un proceso de Lean entero. El coste no esta en la
tactica: esta en arrancar Lean y elaborar los imports, ~15 s cada vez. Con
`first | t1 | t2 | ...` las doce caben en un compilado.

Medido de punta a punta contra Lean, mismos casos por las dos vias:

    posicion de la ganadora    bucle      un compilado
    1a  (rfl)                   15,8 s        15,9 s     sin ganancia
    4a  (ring)                  63,6 s        15,9 s     4,0x
    7a  (linarith)             111,4 s        16,5 s     6,8x
    agotada (12)               203,3 s        29,1 s     7,0x

y con VEREDICTO IDENTICO en los cuatro: mismo solver, mismo `solvers_tried`.

LOS DOS FALLOS QUE ESTE FICHERO VIGILA
--------------------------------------
Los dos producian resultados creibles, que es lo que los hacia peligrosos.

1. `first` NO se queda con la primera que cierra: se queda con la primera que
   no lanza excepcion. `norm_num` sobre `a + b = b + a` progresa sin cerrar,
   `first` la acepta y el fichero queda con `unsolved goals`. La cascada
   declaraba agotados casos que el bucle cerraba. `done` lo arregla.

2. `LeanClient._normalize_code` reescribe `"ring_nf;"` metiendo un salto de
   linea. Con `(ring_nf; trace ...)` partia el bloque en dos y Lean daba
   «unexpected identifier». Solo aparecia con la cascada entera, porque
   `ring_nf` es la quinta: probar tactica a tactica no lo delataba.
"""
import pytest

from nucleo.lean.solver_cascade import (
    SOLVER_CASCADE, _MARCA, _bloque_first, CASCADA_EN_UN_COMPILADO)


class TestElBloque:

    def test_esta_activa(self):
        """Si alguien la apaga, que sea a proposito y se vea en el diff."""
        assert CASCADA_EN_UN_COMPILADO is True

    def test_una_rama_por_solver(self):
        b = _bloque_first(SOLVER_CASCADE)
        assert b.count(_MARCA) == len(SOLVER_CASCADE)
        for t, _ in SOLVER_CASCADE:
            assert _MARCA + t in b, "falta la marca de %s" % t

    def test_va_en_una_sola_linea(self):
        """El `sorry` que se sustituye vive dentro de un `by` indentado.

        Un reemplazo de una linea por otra no puede romper la estructura;
        uno multilinea si, y Lean es sensible al espaciado.
        """
        assert "\n" not in _bloque_first(SOLVER_CASCADE)

    def test_toda_rama_exige_cerrar(self):
        """EL FALLO 1. Sin `done`, `first` acepta la primera que no falla.

        `norm_num` sobre `a + b = b + a` progresa sin cerrar el objetivo.
        Sin `done`, `first` se queda con ella y el teorema sale con
        `unsolved goals` — o sea, la cascada declara agotado un caso que el
        bucle cerraba con `ring`. Mismo tiempo, mismo formato, veredicto
        distinto.
        """
        b = _bloque_first(SOLVER_CASCADE)
        for rama in b.replace("first | ", "").split(" | "):
            assert " done ; " in rama, (
                "rama sin `done`, aceptara tacticas que no cierran: %s" % rama)

    def test_sobrevive_a_la_normalizacion_del_cliente(self):
        """EL FALLO 2. `_normalize_code` reescribe `ring_nf;` con un salto.

        Si este test falla es porque alguien añadio una regla a
        `_DEPRECATED_LEMMAS` que vuelve a partir el bloque. El sintoma en
        produccion seria «unexpected identifier» solo cuando la cascada corre
        entera, que es dificil de atribuir.
        """
        from nucleo.lean.client import LeanClient
        bloque = _bloque_first(SOLVER_CASCADE)
        code = ("import Mathlib.Tactic\n\n"
                "theorem _t : (2 : Nat) + 2 = 4 := by\n  %s\n" % bloque)
        salida = LeanClient()._normalize_code(code)
        conas = [l for l in salida.splitlines() if "first |" in l]
        assert len(conas) == 1, (
            "el bloque quedo partido en %d lineas por _normalize_code"
            % len(conas))
        assert conas[0].count(_MARCA) == len(SOLVER_CASCADE), (
            "se perdieron ramas al normalizar: %d de %d"
            % (conas[0].count(_MARCA), len(SOLVER_CASCADE)))

    def test_ninguna_rama_choca_con_las_reescrituras(self):
        """Generaliza el fallo 2 a toda la tabla, no solo a `ring_nf;`."""
        from nucleo.lean.client import LeanClient
        bloque = _bloque_first(SOLVER_CASCADE)
        for viejo, nuevo in LeanClient._DEPRECATED_LEMMAS:
            if "\n" not in nuevo:
                continue
            assert viejo not in bloque, (
                "la rama contiene %r, que _normalize_code parte en lineas"
                % viejo)


class TestElParseoDelGanador:

    def test_se_lee_del_mensaje_y_no_del_json(self):
        """`output` son lineas JSON: partirlas por la marca daba basura.

        El nombre de la tactica salia como `rfl","endPos":{"column":22,...`.
        El mensaje trae el texto limpio en `data`.
        """
        import asyncio
        from nucleo.lean.client import LeanResult, LeanResultStatus
        from nucleo.lean.solver_cascade import SolverCascade

        class _Falso:
            async def check_code(self, code):
                return LeanResult(
                    status=LeanResultStatus.SUCCESS,
                    messages=[{"severity": "information",
                               "data": _MARCA + "linarith"}],
                    output='{"data":"%slinarith","endPos":{"column":22}}'
                           % _MARCA)

        casc = SolverCascade(_Falso())
        code = "theorem _t : True := by\n  sorry\n"
        r = asyncio.run(casc.try_fill_sorry(code, 2))
        assert r.success
        assert r.solver == "linarith", "solver mal parseado: %r" % r.solver
        assert r.solvers_tried == [t for t, _ in SOLVER_CASCADE].index(
            "linarith") + 1


def _hay_lean():
    from nucleo.lean.client import LeanClient
    from nucleo.rutas import RAIZ
    import shutil
    lake = LeanClient(project_path=RAIZ).lean_path
    return bool(shutil.which(lake) or __import__("os").path.exists(lake))


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_el_bloque_compila_contra_lean():
    """EL GUARDIAN QUE FALTABA: la cascada entera, compilada de verdad.

    Todos los tests de arriba usan un Lean de mentira, y ninguno podia ver
    lo que paso: `field_simp` no existe bajo la cabecera estrecha, un `first`
    es UNA pieza de sintaxis, y Lean rechazaba el bloque entero con «unknown
    tactic» sin probar ninguna rama. La cascada servida no cerraba ni
    `a + b = b + a`, y el sintoma era identico a «ninguna tactica cierra».

    Cuesta un compilado (~11 s). Si alguien anade a `SOLVER_CASCADE` una
    tactica cuyo modulo no esta en `_SAFE_HEADER`, esto se pone rojo.
    """
    import asyncio
    from nucleo.lean.client import LeanClient
    from nucleo.lean.solver_cascade import SolverCascade
    from nucleo.rutas import RAIZ

    casc = SolverCascade(LeanClient(project_path=RAIZ),
                         solvers=list(SOLVER_CASCADE))
    bucle = asyncio.new_event_loop()
    try:
        r = bucle.run_until_complete(casc.try_fill_sorry(
            "theorem _t (a b : ℝ) : a + b = b + a := by\n  sorry\n", 2))
    finally:
        bucle.close()
    assert r.success, ("la cascada no cierra a + b = b + a: casi seguro una "
                       "tactica de SOLVER_CASCADE no existe bajo _SAFE_HEADER")


def test_las_que_admiten_con_sorry_van_al_final():
    """`apply?` admite el objetivo con `sorry` cuando no encuentra prueba.

    Dentro de un `first` eso es una rama que no falla: todo lo que va detrás
    no se prueba nunca. Medido sobre `n * n ≠ 2`: el bloque «cerraba» con
    `apply?` y `aesop`, que iba detrás, no llegaba a correr.
    """
    from nucleo.lean.solver_cascade import _ADMITEN_CON_SORRY
    orden = [("apply?", 5), ("aesop", 8), ("ring", 2)]
    b = _bloque_first(orden)
    assert b.index(_MARCA + "aesop") < b.index(_MARCA + "apply?")
    assert b.index(_MARCA + "ring") < b.index(_MARCA + "apply?")
    ramas = b.replace("first | ", "").split(" | ")
    assert all(t in ramas[-1] for t in _ADMITEN_CON_SORRY)


def test_aesop_no_recibe_premisas():
    """`aesop [x, y]` no es sintaxis de Aesop, y dentro del `first` tumbaba el
    bloque ENTERO: estuvo en la cascada servida del 02-09 al 07-11-2026."""
    from nucleo.lean.premisas import _ADMITEN_PREMISAS
    assert "aesop" not in _ADMITEN_PREMISAS


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_el_bloque_con_premisas_compila_contra_lean():
    """El mismo guardián, con las tácticas que llevan lemas entre corchetes.

    Un error de LECTURA en una rama tumba el `first` entero, así que basta con
    que el bloque cierre `a + b = b + a` para saber que todas se leen.
    """
    import asyncio
    from nucleo.lean.client import LeanClient
    from nucleo.lean.premisas import _ADMITEN_PREMISAS
    from nucleo.lean.solver_cascade import SolverCascade
    from nucleo.rutas import RAIZ

    con = [("%s [add_comm, mul_comm]" % t, 4) for t in _ADMITEN_PREMISAS]
    casc = SolverCascade(LeanClient(project_path=RAIZ),
                         solvers=list(SOLVER_CASCADE) + con)
    bucle = asyncio.new_event_loop()
    try:
        r = bucle.run_until_complete(casc.try_fill_sorry(
            "theorem _t (a b : ℝ) : a + b = b + a := by\n  sorry\n", 2))
    finally:
        bucle.close()
    assert r.success, "una táctica con premisas no se lee y tumba el bloque"
