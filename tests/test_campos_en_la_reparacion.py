# -*- coding: utf-8 -*-
"""Lo que la reparacion de imports ya sabia arreglar y no se daba por arreglado.

«Demuestra el teorema espectral» (23-10-2026). El modelo escribio
`(A : Matrix (Fin n) (Fin n) ℂ) (hA : A.IsHermitian)` y fallaron dos cosas en
cadena, las dos del sistema:

1. `repair_imports` puso `Mathlib.LinearAlgebra.Matrix.Hermitian` por el
   campo `IsHermitian`, pero `_mejora_de_la_reparacion` solo sabia leer
   identificadores: con el campo resuelto Lean siguio leyendo, dio tantos
   errores como antes y la ronda se tiro. Al alumno le llego «lo que falta es
   `import Mathlib.LinearAlgebra.Matrix.Hermitian`», el import que el sistema
   acababa de poner.
2. Detras estaba `ℂ`: sin `Mathlib.Data.Complex.Basic` no es notacion sino un
   nombre de una letra, el autoimplicit lo vuelve variable y Lean contesta
   «failed to synthesize Star ℂ», que no nombra nada que reparar.

Y midiendo `ℂ` salio la norma: sin su modulo `‖z‖` ni se parsea.
"""
import asyncio
import io
import json

import pytest

from nucleo.lean.client import LeanClient, LeanResult, LeanResultStatus
from nucleo.rutas import RAIZ, dato
from scripts.campos_en_la_reparacion import MOTIVO

#: los mensajes de Lean 4.29, tal cual
ERR_HERMITIAN = ("Invalid field `IsHermitian`: The environment does not contain "
                 "`Function.IsHermitian`, so it is not possible to project the "
                 "field `IsHermitian` from an expression\n  A\nof type "
                 "`Fin n → Fin n → ℂ`")
ERR_STAR = ("failed to synthesize instance of type class\n  Star ℂ\n\nHint: Type "
            "class instance resolution failures can be inspected with the "
            "`set_option trace.Meta.synthInstance true` command.")
ERR_SEMIANILLO = ("failed to synthesize instance of type class\n  "
                  "NonUnitalNonAssocSemiring ℂ")


#: con `Matrix.Hermitian` puesto, Lean sigue leyendo y no encuentra los campos
#: de `Mathlib.Analysis.Matrix.Spectrum`: despliega `A.IsHermitian` a `Aᴴ = A`
#: y los busca en `Eq`
ERR_ESPECTRO = [
    "Invalid field `%s`: The environment does not contain `Eq.%s`, so it is not "
    "possible to project the field `%s` from an expression\n  hA\nof type `Aᴴ = A`"
    % (c, c, c)
    for c in ("eigenvectorBasis", "eigenvalues", "eigenvectorBasis",
              "mulVec_eigenvectorBasis")]


def _error(*mensajes):
    return LeanResult(status=LeanResultStatus.ERROR, output="",
                      messages=[{"severity": "error", "data": m} for m in mensajes])


def _nucleo():
    from nucleo.core import Nucleo
    n = Nucleo.__new__(Nucleo)
    n._lean = LeanClient(project_path=".")
    return n


def _correr(corrutina):
    bucle = asyncio.new_event_loop()
    try:
        return bucle.run_until_complete(corrutina)
    finally:
        bucle.close()


class _LeanGuionizado(LeanClient):
    """Lean simulado con los mensajes reales del 23-10: el bucle de reparacion
    entero, con el indice de verdad y sin compilar nada."""

    async def check_code(self, code, *a, **k):
        if "Matrix.Hermitian" not in code:
            return _error(ERR_HERMITIAN)
        if "Matrix.Spectrum" not in code:
            return _error(*ERR_ESPECTRO)
        return LeanResult(status=LeanResultStatus.SUCCESS, output="", messages=[])


class TestElCampoResueltoEsAvance:

    def test_un_campo_se_apunta_con_su_punto(self):
        assert _nucleo()._nombres_desconocidos(_error(ERR_HERMITIAN)) == {".IsHermitian"}

    @pytest.mark.parametrize("mensaje", [
        "invalid field notation, type is not of the form (C ...) where C is a constant",
        "Invalid field notation: Type is not of the form `C ...` where `C` is a constant",
    ])
    def test_la_notacion_de_punto_sin_tipo_no_es_un_campo(self, mensaje):
        assert _nucleo()._nombres_desconocidos(_error(mensaje)) == set()

    def test_resolver_un_campo_es_mejora_aunque_salgan_tantos_errores(self):
        """Lo que paso en la app: 2 -> 2 errores, y el campo ya no esta."""
        antes = _error(ERR_HERMITIAN, ERR_SEMIANILLO)
        despues = _error(ERR_STAR, ERR_SEMIANILLO)
        motivo = _nucleo()._mejora_de_la_reparacion(antes, despues)
        assert "resuelve .IsHermitian" in motivo, motivo

    def test_un_campo_que_sigue_ahi_no_es_mejora(self):
        """Si el termino no es una matriz, el import no lo arregla."""
        antes = _error(ERR_HERMITIAN)
        despues = _error(ERR_HERMITIAN, ERR_STAR)
        assert _nucleo()._mejora_de_la_reparacion(antes, despues) == ""

    def test_con_el_interruptor_apagado_el_criterio_de_antes(self):
        """El control de scripts/campos_en_la_reparacion.py."""
        n = _nucleo()
        n._CAMPOS_SON_NOMBRES = False
        antes = _error(ERR_HERMITIAN, ERR_SEMIANILLO)
        despues = _error(ERR_STAR, ERR_SEMIANILLO)
        assert n._mejora_de_la_reparacion(antes, despues) == ""

    def test_el_bucle_entero_llega_a_compilar(self):
        """Dos rondas: el campo `IsHermitian` (1 -> 4 errores, que el
        criterio de antes tiraba) y despues los de `Spectrum`."""
        n = _nucleo()
        n._lean = _LeanGuionizado(project_path=".")
        codigo, r, hecho = _correr(n._reparar_imports(
            MOTIVO["codigo"], _error(ERR_HERMITIAN)))
        assert r.status == LeanResultStatus.SUCCESS, r.error_messages
        assert "import Mathlib.LinearAlgebra.Matrix.Hermitian" in codigo
        assert "import Mathlib.Analysis.Matrix.Spectrum" in codigo
        assert "resuelve .IsHermitian" in hecho, hecho

    def test_sin_el_interruptor_el_alumno_recibia_el_campo(self):
        n = _nucleo()
        n._lean = _LeanGuionizado(project_path=".")
        n._CAMPOS_SON_NOMBRES = False
        _codigo, r, hecho = _correr(n._reparar_imports(
            MOTIVO["codigo"], _error(ERR_HERMITIAN)))
        assert r.error_messages == [ERR_HERMITIAN] and not hecho

    def test_el_criterio_ve_lo_que_la_reparacion_repara(self):
        """«Resuelto» tiene que significar lo mismo a los dos lados: si
        `repair_imports` pone un modulo por un campo, el criterio tiene que
        poder ver que el campo desaparece."""
        codigo = ("theorem t {n : ℕ} (A : Matrix (Fin n) (Fin n) ℂ) "
                  "(hA : A.IsHermitian) : True := trivial\n")
        c = LeanClient(project_path=".")
        assert c._modulos_de_campos(codigo, [ERR_HERMITIAN]) == [
            "Mathlib.LinearAlgebra.Matrix.Hermitian"]
        assert ".IsHermitian" in _nucleo()._nombres_desconocidos(_error(ERR_HERMITIAN))


class TestLosComplejosTraenSuModulo:

    CODIGO = "theorem t (z : ℂ) : z * 1 = z := by simp\n"

    def test_c_solo_trae_el_modulo_de_los_complejos(self):
        visto = LeanClient(project_path=RAIZ)._normalize_code(self.CODIGO)
        assert "import Mathlib.Analysis.SpecialFunctions.Complex.Circle" in visto

    def test_sin_la_clave_es_la_cabecera_de_antes(self):
        """El control de scripts/complejos_en_la_cabecera.py."""
        from scripts.complejos_en_la_cabecera import tabla_sin_c
        c = LeanClient(project_path=RAIZ)
        c._TOPIC_IMPORTS = tabla_sin_c()
        assert "Complex" not in c._normalize_code(self.CODIGO)

    def test_la_auditoria_del_normalizador_lo_vigila(self):
        from scripts.audit_normalizer import NOTACION_RIESGO
        assert ("ℂ", "Complex") in NOTACION_RIESGO


class TestLaNormaTraeSuModulo:
    """Midiendo `ℂ` salio la norma: 12 de los 50 casos de LeanWorkbook morian
    en «expected token» porque `‖z‖` es notacion y la cabecera no la traia.
    Con `Normed.Group.Defs` se parsea pero falta `Norm ℝ`; con
    `Normed.Field.Basic` compila."""

    CODIGO = "theorem t (x : ℝ) : ‖x‖ = |x| := Real.norm_eq_abs x\n"

    def test_la_norma_trae_su_modulo(self):
        visto = LeanClient(project_path=RAIZ)._normalize_code(self.CODIGO)
        assert "import Mathlib.Analysis.Normed.Field.Basic" in visto

    def test_sin_la_clave_es_la_cabecera_de_antes(self):
        """El control de scripts/normas_en_la_cabecera.py."""
        from scripts.normas_en_la_cabecera import tabla_sin_norma
        c = LeanClient(project_path=RAIZ)
        c._TOPIC_IMPORTS = tabla_sin_norma()
        assert "Normed" not in c._normalize_code(self.CODIGO)

    def test_la_auditoria_del_normalizador_la_vigila(self):
        from scripts.audit_normalizer import NOTACION_RIESGO
        assert ("‖", "Normed") in NOTACION_RIESGO


def _hay_lean():
    import os
    import shutil
    lake = LeanClient(project_path=RAIZ).lean_path
    return bool(shutil.which(lake) or os.path.exists(lake))


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_lean_lee_c_como_los_complejos():
    """Cuesta un compilado (~13 s). Con la cabecera de antes `#check (ℂ)` daba
    «Unknown identifier `ℂ`», y en una firma `ℂ` era una variable."""
    bucle = asyncio.new_event_loop()
    try:
        r = bucle.run_until_complete(LeanClient(project_path=RAIZ).check_code(
            "#check (ℂ)\n" + TestLosComplejosTraenSuModulo.CODIGO))
    finally:
        bucle.close()
    assert r.status == LeanResultStatus.SUCCESS, r.get_first_error()


@pytest.mark.parametrize("fichero", ["campos_en_la_reparacion.json",
                                     "complejos_en_la_cabecera.json",
                                     "normas_en_la_cabecera.json"])
def test_la_medicion_dice_que_se_queda(fichero):
    """La guardia de las dos mediciones: si un cambio hace que el interruptor
    pierda lo que el control elaboraba, el script lo escribe y esto falla."""
    p = dato(fichero)
    if not p.exists():
        pytest.skip("falta data/" + fichero)
    d = json.load(io.open(p, encoding="utf-8"))
    assert d["decision"] == "se queda", d.get("resumen")
