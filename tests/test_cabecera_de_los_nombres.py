# -*- coding: utf-8 -*-
"""Lo que la cabecera estrecha le escondia a la reparacion de imports.

«Demuestra el teorema del punto fijo» (22-10-2026). El modelo escribio un
Banach que Lean verifica, con `import Mathlib`. `_normalize_code` cambio ese
import por la cabecera estrecha, donde no hay espacios metricos, y con
`autoImplicit` relajado `MetricSpace` se volvio una variable: Lean contesto
«invalid binder annotation, type is not a class instance ?m.2», que no nombra
nada, asi que la reparacion de imports no pudo actuar. Con
`relaxedAutoImplicit` apagado Lean dice «Unknown identifier `MetricSpace`», y
la reparacion de siempre lo resuelve en dos rondas.
"""
import asyncio
import io
import json

import pytest

from nucleo.lean.client import LeanClient
from nucleo.rutas import RAIZ, dato

#: lo que escribio el modelo, tal cual
BANACH = """import Mathlib
-- READING: Teorema del punto fijo de Banach (ContractingWith.fixedPoint).
theorem banach_fixed_point
    {X : Type} [MetricSpace X] [CompleteSpace X] [Nonempty X]
    (f : X → X) (K : ℝ≥0) (hK : K < 1) (hf : LipschitzWith K f) :
    ∃! x : X, f x = x := by
  have hcontr : ContractingWith K f := ⟨hK, hf⟩
  refine ⟨hcontr.fixedPoint f, hcontr.fixedPoint_isFixedPt, ?_⟩
  intro y hy
  exact hcontr.fixedPoint_unique hy
"""


def test_ningun_nombre_largo_se_vuelve_variable():
    visto = LeanClient(project_path=RAIZ)._normalize_code(BANACH)
    assert "set_option relaxedAutoImplicit false" in visto
    assert "import Mathlib\n" not in visto


def test_la_notacion_de_los_reales_no_negativos_lleva_su_ambito():
    """Sin su modulo y su `open scoped`, `(K : ℝ≥0)` se lee `K : ℝ ≥ 0` y
    Lean contesta «failed to synthesize LE Type»: no nombra nada."""
    visto = LeanClient(project_path=RAIZ)._normalize_code(BANACH)
    assert "import Mathlib.Data.NNReal.Defs" in visto
    assert "open scoped NNReal" in visto
    assert "open scoped ENNReal" not in visto
    extendido = LeanClient(project_path=RAIZ)._normalize_code(
        "theorem t (x : ℝ≥0∞) : x = x := rfl")
    assert "open scoped ENNReal" in extendido
    assert "open scoped NNReal" not in extendido


def test_sin_los_interruptores_es_la_cabecera_de_antes():
    """El control de scripts/cabecera_de_los_nombres.py."""
    c = LeanClient(project_path=RAIZ)
    c._AUTOIMPLICIT_SOLO_CORTOS = False
    c._SUBIR_LOS_IMPORT = False
    assert "relaxedAutoImplicit" not in c._normalize_code(BANACH)


def test_los_import_suben_aunque_el_modelo_los_ponga_detras():
    """El prompt pide `-- READING:` como primera linea; si el modelo pone
    detras sus imports, la cabecera caia encima y Lean rechazaba el fichero
    entero («invalid 'import' command»): 4 de las 66 grabaciones."""
    codigo = ("-- READING: grupos abelianos finitos\n"
              "import Mathlib.GroupTheory.FiniteAbelian.Basic\n\n"
              "theorem t : True := trivial\n")
    lineas = LeanClient(project_path=RAIZ)._normalize_code(codigo).splitlines()
    ultimo_import = max(i for i, l in enumerate(lineas) if l.startswith("import "))
    primero_otro = min(i for i, l in enumerate(lineas)
                       if l.strip() and not l.startswith("import "))
    assert ultimo_import < primero_otro
    assert "import Mathlib.GroupTheory.FiniteAbelian.Basic" in lineas


def test_un_import_dentro_de_un_comentario_no_se_mueve():
    codigo = "/-\nimport Algo\n-/\ntheorem t : True := trivial\n"
    visto = LeanClient(project_path=RAIZ)._normalize_code(codigo)
    assert "/-\nimport Algo\n-/" in visto


def test_la_reparacion_sabe_buscar_lo_que_ahora_se_nombra():
    """Lo que Lean dice ahora es lo que `repair_imports` ya sabia leer."""
    c = LeanClient(project_path=RAIZ)
    if c._mathlib_src_root() is None:
        pytest.skip("sin fuentes de Mathlib")
    rep = c.repair_imports(BANACH, [
        "Unknown identifier `MetricSpace`\n\nNote: It is not possible to treat "
        "`MetricSpace` as an implicitly bound variable here because it has "
        "multiple characters while the `relaxedAutoImplicit` option is set to "
        "`false`."])
    assert rep and "import Mathlib.Topology.MetricSpace.Defs" in rep


def test_la_medicion_no_pierde_lo_que_el_control_elaboraba():
    """La guardia de la medicion: si alguien cambia la cabecera y el sistema
    deja de elaborar algo que antes elaboraba, `python -m
    scripts.cabecera_de_los_nombres` lo escribe y esto falla."""
    p = dato("cabecera_de_los_nombres.json")
    if not p.exists():
        pytest.skip("falta data/cabecera_de_los_nombres.json")
    d = json.load(io.open(p, encoding="utf-8"))
    assert not d["contra_el_control"]["tratamiento"]["pierde"]


def test_lo_que_el_ajuste_rechaza_esta_escrito():
    """Cada enunciado real que deja de compilar con el ajuste queda con el
    nombre que Lean ya no convierte en variable."""
    p = dato("autoimplicit_relajado.json")
    if not p.exists():
        pytest.skip("falta data/autoimplicit_relajado.json")
    d = json.load(io.open(p, encoding="utf-8"))
    assert len(d["regresiones"]) <= 3, d["regresiones"]
    assert all(r["error"] for r in d["regresiones"])


def _hay_lean():
    import os
    import shutil
    lake = LeanClient(project_path=RAIZ).lean_path
    return bool(shutil.which(lake) or os.path.exists(lake))


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_lean_nombra_lo_que_falta_en_vez_de_inventarse_una_variable():
    """Cuesta un compilado (~11 s). Con la cabecera de antes, este mismo
    codigo daba «invalid binder annotation … ?m.2»."""
    bucle = asyncio.new_event_loop()
    try:
        r = bucle.run_until_complete(LeanClient(project_path=RAIZ).check_code(BANACH))
    finally:
        bucle.close()
    primero = r.get_first_error() or ""
    assert "Unknown identifier `MetricSpace`" in primero, primero
    assert "invalid binder annotation" not in primero
