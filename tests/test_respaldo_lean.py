"""
Guardian de la auditoria de respaldo formal.

`scripts/auditar_respaldo_lean.py` mapea cada operacion categorica de Python al
teorema de Lean que la respalda. Ese mapeo puede pudrirse de dos formas:

  1. alguien renombra un teorema en Lean y el mapeo apunta al vacio;
  2. el porcentaje de respaldo baja sin que nadie se entere.

Y la cuenta de `sorry` puede mentir de una tercera:

  3. `lake build` falla, el fichero roto no llega a avisar de sus `sorry`, y la
     auditoria dice «ninguno». Paso hasta el 10-12-2026.

Estos tests hacen que las tres fallen ruidosamente.
"""
import json
import sys
import time

import pytest

import scripts.auditar_respaldo_lean as auditoria
from scripts.auditar_respaldo_lean import (MAPEO, UBICACION, declaraciones_lean,
                                           leer_compilacion, leer_declaraciones)
from scripts.generar_reporte_respaldo import texto_sorry

#: Cota inferior. Subirla al cerrar huecos; NUNCA bajarla para que pase el test.
#: Fue 38 hasta el 10-12-2026, con 62 ya respaldadas: se podian borrar 24
#: entradas sin que nada fallara.
RESPALDO_MINIMO = 62


@pytest.fixture(scope="module")
def decls():
    return declaraciones_lean()


def test_ningun_mapeo_apunta_a_un_teorema_inexistente(decls):
    rotas = [(m, o, t) for m, o, t, _ in MAPEO if t is not None and t not in decls]
    assert not rotas, (
        "el mapeo apunta a teoremas que ya no existen en Lean: "
        + ", ".join(f"{m}::{o} -> {t}" for m, o, t in rotas)
    )


def test_el_respaldo_no_retrocede(decls):
    n = sum(1 for _, _, t, _ in MAPEO if t is not None and t in decls)
    assert n >= RESPALDO_MINIMO, (
        f"el respaldo formal bajo de {RESPALDO_MINIMO} a {n} operaciones"
    )


def test_lo_que_falta_esta_declarado():
    """
    Lo que no tiene respaldo debe estar registrado como tal, no ausente del
    mapeo. Un hueco sin anotar es indistinguible de un hueco olvidado.
    """
    sin = {o for _, o, t, _ in MAPEO if t is None}
    assert sin == {"campos_operativos_isomorfos"}, (
        f"cambio el conjunto de operaciones sin respaldo: {sorted(sin)}. "
        "Si cerraste un hueco, sube RESPALDO_MINIMO; si abriste uno, dilo aqui."
    )


def test_toda_operacion_auditada_es_unica():
    claves = [(m, o) for m, o, _, _ in MAPEO]
    assert len(claves) == len(set(claves)), "hay entradas duplicadas en el mapeo"


def test_ninguna_operacion_es_fantasma():
    """
    El MAPEO debe nombrar funciones que EXISTAN en Python. La auditoria validaba
    solo el lado de Lean, y por eso paso desapercibido que `complexify`,
    `transition_functor` y `detect_emergence` no existian: figuraban como "sin
    respaldo" mientras las reales no se auditaban.
    """
    from scripts.auditar_respaldo_lean import MAPEO, operaciones_python
    ops = operaciones_python()
    fantasma = [
        (m, o) for m, o, _, _ in MAPEO
        if ops.get(m) is None
        or o.split(".")[0].split(" ")[0] not in ops[m]
    ]
    assert not fantasma, (
        "el mapeo nombra operaciones inexistentes: "
        + ", ".join(f"{m}::{o}" for m, o in fantasma)
    )


def test_cada_modulo_del_mapeo_tiene_ubicacion():
    """Un modulo sin ubicacion no se comprobaba: las cinco entradas de
    fibracion.py se saltaron la busqueda de fantasmas hasta el 10-12-2026."""
    sin = {m for m, *_ in MAPEO} - set(UBICACION)
    assert not sin, f"modulos del mapeo sin ubicacion: {sorted(sin)}"


def test_las_declaraciones_se_ven_con_sus_modificadores():
    """La expresion regular solo veia la palabra clave en la columna 0: un
    teorema `private` o con `@[simp]` habria salido como mapeo roto."""
    texto = (
        "theorem a : True := trivial\n"
        "@[simp] theorem b : True := trivial\n"
        "@[simp]\ntheorem c : True := trivial\n"
        "private theorem d : True := trivial\n"
        "noncomputable def e : Nat := 0\n"
        "abbrev f := Nat\n"
        "inductive g | uno\n"
        "class h (α : Type) where\n"
        "instance i : Inhabited Nat := ⟨0⟩\n"
        "  theorem sangrado : True := trivial\n"
        "-- theorem comentado : True := trivial\n"
    )
    assert [n for n, _ in leer_declaraciones(texto)] == list("abcdefghi")


def test_las_declaraciones_sin_nombre_o_con_letras_no_ascii_tambien_cuentan():
    """Hasta el 11-12-2026 el nombre era obligatorio y ASCII: no se contaban las
    13 `instance` sin nombre ni `def φ`, y `join_estable_al_añadir` se leia
    truncado (353 declaraciones en vez de 367). Sin nombre cuentan en el
    inventario, pero no se pueden citar."""
    texto = ("instance : Inhabited Nat := ⟨0⟩\n"
             "def φ : Nat := 0\n"
             "theorem join_estable_al_añadir : True := trivial\n"
             "opaque o : Nat\n")
    assert leer_declaraciones(texto) == [("", "instance"), ("φ", "def"),
                                         ("join_estable_al_añadir", "theorem"),
                                         ("o", "opaque")]
    assert auditoria.CLASE_DE_TIPO["opaque"] == "definicion", \
        "un opaque no añade axioma: no sale en #print axioms"
    assert "" not in auditoria.declaraciones_lean()
    assert "" not in auditoria.tipos_lean()
    assert "join_estable_al_a" not in auditoria.declaraciones_lean()


def test_cada_respaldo_dice_su_tipo(decls):
    """Una definicion fija la nocion y no demuestra nada de ella: no puede
    contarse como un teorema (el informe decia «respaldadas por un teorema»
    con 10 definiciones dentro)."""
    tipos = auditoria.tipos_lean()
    clases = {tipos[t] for _, _, t, _ in MAPEO if t is not None and t in decls}
    assert clases <= {"teorema", "instancia", "definicion"}
    assert tipos["join_mediating_morphism_unique"] == "teorema"
    assert tipos["isCocone"] == "definicion"


# ── La compilacion: los sorry solo cuentan si `lake build` termina bien ─────
# Salidas reales de Lean 4.29 (lake build en proyectos de prueba, 10-12-2026).

SALIDA_LIMPIA = (
    "✔ [2/3] Built Prueba (1.7s)\n"
    "Build completed successfully (3 jobs).\n"
)
SALIDA_CON_SORRY = (
    "⚠ [2/3] Replayed Prueba\n"
    "warning: Prueba.lean:1:8: declaration uses `sorry`\n"
    "Build completed successfully (3 jobs).\n"
)
SALIDA_ROTA = (
    "✖ [2/3] Building Prueba (999ms)\n"
    "error: Prueba.lean:1:0: Not a definitional equality: the left-hand side\n"
    "  1\n"
    "is not definitionally equal to the right-hand side\n"
    "  2\n"
    "error: Lean exited with code 1\n"
    "Some required targets logged failures:\n"
    "- Prueba\n"
    "error: build failed\n"
)


def test_un_build_limpio_da_cero_sorry():
    c = leer_compilacion(0, SALIDA_LIMPIA)
    assert c["ok"] and c["sorries"] == [] and c["trabajos"] == 3
    assert c["n_errores"] == 0


@pytest.mark.parametrize("comillas", ["`sorry`", "'sorry'"])
def test_un_sorry_repetido_de_la_cache_se_cuenta(comillas):
    """Lake repite los avisos de lo ya compilado («Replayed»); la 4.29 escribe
    `sorry` con comillas invertidas y las anteriores con rectas."""
    c = leer_compilacion(0, SALIDA_CON_SORRY.replace("`sorry`", comillas))
    assert c["ok"] and len(c["sorries"]) == 1


def test_un_build_roto_no_da_cifra_de_sorry():
    c = leer_compilacion(1, SALIDA_ROTA)
    assert c["ok"] is False
    assert c["sorries"] is None, "un build roto no puede leerse como cero sorry"
    assert c["n_errores"] == 3 and "codigo 1" in c["motivo"]


def test_codigo_distinto_de_cero_basta_para_fallar():
    """Aunque la salida no traiga ninguna linea de error que leer."""
    c = leer_compilacion(1, "")
    assert c["ok"] is False and c["sorries"] is None


def test_si_lake_no_termina_no_hay_cifra():
    c = leer_compilacion(None, "", "lake build no termino en 3600 s")
    assert c["ok"] is False and c["sorries"] is None
    assert c["motivo"] == "lake build no termino en 3600 s"


# ── compilar() de verdad, con un «lake» falso ────────────────────────────────
# El fallo original vivia en la capa del subproceso (el codigo de salida no se
# miraba), y los tests de arriba la sustituyen. Aqui `lake` es el propio Python
# y `build` un guion en el directorio: `python build` lo ejecuta.

def _lake_falso(tmp_path, codigo):
    (tmp_path / "build").write_text(codigo, encoding="utf-8")
    return sys.executable


def test_compilar_lee_el_codigo_de_salida(tmp_path):
    exe = _lake_falso(tmp_path, 'import sys\nprint("error: X")\nsys.exit(1)\n')
    c = auditoria.compilar(tmp_path, lake=exe, espera=60)
    assert c["ok"] is False and c["codigo"] == 1 and c["sorries"] is None
    assert c["n_errores"] == 1


def test_compilar_limpio_da_cero_sorry(tmp_path):
    exe = _lake_falso(tmp_path, 'print("Build completed successfully (3 jobs).")\n')
    c = auditoria.compilar(tmp_path, lake=exe, espera=60)
    assert c["ok"] is True and c["codigo"] == 0
    assert c["sorries"] == [] and c["trabajos"] == 3


def test_compilar_con_plazo_vencido_no_da_cifra(tmp_path):
    exe = _lake_falso(tmp_path, "import time\ntime.sleep(60)\n")
    t0 = time.monotonic()
    c = auditoria.compilar(tmp_path, lake=exe, espera=2)
    assert c["codigo"] is None and c["sorries"] is None
    assert "no termino" in c["motivo"]
    assert time.monotonic() - t0 < 45, "el proceso colgado no se mato"


def test_compilar_sin_lake_no_da_cifra(tmp_path):
    c = auditoria.compilar(tmp_path, lake=str(tmp_path / "no_existe"), espera=5)
    assert c["ok"] is False and c["sorries"] is None
    assert "no pude ejecutar lake" in c["motivo"]


def _correr_main(monkeypatch, tmp_path, compilacion):
    monkeypatch.setattr(auditoria, "compilar", lambda: compilacion)
    monkeypatch.setattr(auditoria, "SALIDA", tmp_path / "respaldo_lean.json")
    monkeypatch.setattr(sys, "argv", ["auditar_respaldo_lean.py", "--sorry"])
    rc = auditoria.main()
    return rc, json.loads((tmp_path / "respaldo_lean.json").read_text(encoding="utf-8"))


def test_la_auditoria_falla_si_la_compilacion_falla(monkeypatch, tmp_path, capsys):
    rc, informe = _correr_main(monkeypatch, tmp_path, leer_compilacion(1, SALIDA_ROTA))
    assert rc == 1
    assert informe["sorries"] is None and informe["compilacion"]["ok"] is False
    assert "ninguno" not in capsys.readouterr().out.split("COMPILACION")[-1]


def test_la_auditoria_falla_si_queda_un_sorry(monkeypatch, tmp_path, capsys):
    rc, informe = _correr_main(monkeypatch, tmp_path, leer_compilacion(0, SALIDA_CON_SORRY))
    assert rc == 1 and len(informe["sorries"]) == 1


def test_la_auditoria_pasa_si_compila_limpio(monkeypatch, tmp_path, capsys):
    rc, informe = _correr_main(monkeypatch, tmp_path, leer_compilacion(0, SALIDA_LIMPIA))
    assert rc == 0 and informe["sorries"] == []
    assert informe["compilacion"]["trabajos"] == 3


def test_el_informe_solo_dice_ninguno_si_compilo():
    """generar_reporte_respaldo escribia «Ninguno» con el dato ausente."""
    roto = {"compilacion": leer_compilacion(1, SALIDA_ROTA), "sorries": None}
    assert "Sin cifra" in texto_sorry(roto)
    assert "Sin comprobar" in texto_sorry({})
    limpio = {"compilacion": leer_compilacion(0, SALIDA_LIMPIA), "sorries": []}
    assert texto_sorry(limpio) == r"\item Ninguno."
    con = leer_compilacion(0, SALIDA_CON_SORRY)
    assert "Prueba.lean" in texto_sorry({"compilacion": con, "sorries": con["sorries"]})
