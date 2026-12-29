# -*- coding: utf-8 -*-
"""Revisar la prueba que la persona trae en Lean (20-11-2026).

Hasta hoy el código Lean pegado se compilaba REESCRITO (`_normalize_code`
cambia `abs_sq` por `sq_abs`, que es otro lema), sin veredicto en metadata,
y la cascada rellenaba los `sorry` de la persona y lo anunciaba como
«Verificado». Lo que se fija aquí:

  · el compilado fiel no reescribe nada y Lean dice el rango de cada declaración;
  · el veredicto de cada declaración sale de SUS axiomas;
  · cada error va a su declaración y a la línea de la persona, con su meta;
  · un hueco se cita en la línea de su `sorry`;
  · lo que cambia el significado sin que la auditoría lo vea se rechaza;
  · ASSIST dice quién cerró los huecos y deja su veredicto.

Los resultados de Lean son los de tmp/probar_revisor_lean.py (Lean v4.29, 20-11-2026),
copiados: estos tests no compilan.
"""
import inspect
import pathlib
from types import SimpleNamespace

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent

CODIGO = """import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Algebra.Group.Even
import Mathlib.Algebra.Ring.Parity

namespace Prueba

theorem uno (n : ℤ) : n + 0 = n := by
  ring

theorem dos (n : ℤ) : Even n := by
  sorry

theorem tres (a b : ℤ) (h : a < b) : a ^ 2 < b ^ 2 := by
  nlinarith

example : (2 : ℤ) + 2 = 4 := by norm_num

theorem cuatro (n : ℤ) : Even (n + 2) := by
  exact dos (n + 2)

end Prueba
"""


def _resultado(estado="ERROR", **cambios):
    from nucleo.lean.client import LeanResultStatus
    r = SimpleNamespace(
        status=getattr(LeanResultStatus, estado),
        auditoria_completa=True,
        rangos={"Prueba.tres": (14, 15), "Prueba._nle_ejemplo_1": (17, 17),
                "Prueba.cuatro": (19, 20), "Prueba.dos": (11, 12), "Prueba.uno": (8, 9)},
        axiomas={"Prueba.tres": ["propext", "sorryAx"], "Prueba.cuatro": ["sorryAx"],
                 "Prueba.dos": ["sorryAx"], "Prueba.uno": ["propext"],
                 "Prueba._nle_ejemplo_1": ["propext"]},
        constantes={"declaraciones": {
            "Prueba.uno": {"clase": "T", "enunciado": [], "prueba": []},
            "Prueba.dos": {"clase": "T", "enunciado": ["Even"], "prueba": ["sorryAx"]},
            "Prueba.tres": {"clase": "T", "enunciado": [], "prueba": []},
            "Prueba.cuatro": {"clase": "T", "enunciado": ["Even"], "prueba": ["Prueba.dos"]},
            "Prueba._nle_ejemplo_1": {"clase": "T", "enunciado": [], "prueba": []}}},
        messages=[
            {"severity": "warning", "pos": {"line": 11, "column": 8},
             "data": "declaration uses `sorry`"},
            {"severity": "error", "pos": {"line": 15, "column": 2},
             "kind": "lean.tacticFailed",
             "data": "linarith failed to find a contradiction\ncase h\na b : ℤ\nh : a < b\n"
                     "a✝ : b ^ 2 ≤ a ^ 2\n⊢ False failed"}])
    for k, v in cambios.items():
        setattr(r, k, v)
    return r


class TestCompiladoFiel:

    def test_el_modo_fiel_no_reescribe_y_pide_los_rangos(self):
        from nucleo.lean import client
        fuente = inspect.getsource(client.LeanClient.check_code)
        assert "if not fiel:\n            code = self._normalize_code(code)" in fuente
        assert "texto += \"\\n\" + _RANGOS" in fuente
        assert "findDeclarationRanges?" in client._RANGOS

    def test_un_lean_guardado_en_windows_llega_a_lean_sin_cr_sueltos(self):
        """La prueba por la app (21-11-2026): un `.lean` correcto con CRLF salió «Lean
        rechaza tu código… isolated carriage returns are not allowed», porque el modo
        texto de Windows convertía cada CRLF en CR CR LF."""
        from nucleo.lean import client
        assert client.con_saltos_lf("a\r\nb\rc\n") == "a\nb\nc\n"
        assert client.con_saltos_lf("x\r\ny").count("\n") == "x\ny".count("\n")  # mismas líneas
        fuente = inspect.getsource(client.LeanClient.check_code)
        assert 'newline="\\n"' in fuente and "f.write(con_saltos_lf(texto))" in fuente

    def test_lean_no_se_calla_a_los_100_errores(self):
        from nucleo.lean import client
        fuente = inspect.getsource(client.LeanClient._run_lean_check_sync)
        assert '"-DmaxErrors=%d" % MAX_ERRORES' in fuente and client.MAX_ERRORES >= 10000

    def test_la_auditoria_lee_los_rangos_y_dice_si_termino(self):
        from nucleo.lean.client import LeanResult, LeanResultStatus, _auditar_axiomas
        r = LeanResult(status=LeanResultStatus.SUCCESS, messages=[
            {"severity": "information", "pos": {"line": 30}, "data": "NLE-AXIOMAS t := [propext]"},
            {"severity": "information", "pos": {"line": 30}, "data": "NLE-AUDITORIA-FIN"},
            {"severity": "information", "pos": {"line": 40}, "data": "NLE-RANGO t := 3 5"}])
        r = _auditar_axiomas(r, desde=20)
        assert r.auditoria_completa and r.rangos == {"t": (3, 5)}
        assert r.status == LeanResultStatus.SUCCESS and r.messages == []


class TestLeerPorDeclaracion:

    def test_cada_declaracion_tiene_su_estado(self):
        from nucleo.revisor.lean_ajeno import leer
        decls, errores = leer(_resultado(), codigo=CODIGO)
        estado = {d.visible: d.estado for d in decls}
        assert estado == {"Prueba.uno": "completa", "Prueba.dos": "hueco",
                          "Prueba.tres": "falla", "example de la línea 17": "completa",
                          "Prueba.cuatro": "depende_de_hueco"}
        cuatro = next(d for d in decls if d.nombre == "Prueba.cuatro")
        assert cuatro.depende_de == ["Prueba.dos"]

    def test_el_error_va_a_su_declaracion_con_su_meta(self):
        from nucleo.revisor.lean_ajeno import leer
        _, errores = leer(_resultado(), codigo=CODIGO)
        (e,) = errores
        assert (e.linea, e.declaracion) == (15, "Prueba.tres")
        assert e.meta.startswith("case h") and e.meta.endswith("⊢ False failed")

    def test_el_hueco_se_cita_en_la_linea_de_su_sorry(self):
        """Lean pone el aviso en la primera línea de la declaración (11); el
        `sorry` está en la 12, y ahí es donde `trace_state` da la meta."""
        from nucleo.revisor.lean_ajeno import leer
        decls, _ = leer(_resultado(), codigo=CODIGO)
        assert next(d for d in decls if d.nombre == "Prueba.dos").huecos == [12]

    def test_las_lineas_son_las_de_la_persona(self):
        from nucleo.revisor.lean_ajeno import leer
        r = _resultado(rangos={"t": (2, 3)}, axiomas={"t": ["propext"]},
                       constantes={"declaraciones": {"t": {"clase": "T"}}},
                       messages=[{"severity": "error", "pos": {"line": 3}, "data": "x"}])
        decls, errores = leer(r, desplazamiento=1)
        assert (decls[0].linea, decls[0].hasta, errores[0].linea) == (1, 2, 2)


class TestVeredicto:

    def test_un_error_es_falla_y_se_dice_donde(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        r = _resultado()
        v, frase = veredicto(r, *leer(r, codigo=CODIGO))
        assert v == "falla" and "línea 15 (Prueba.tres)" in frase

    def test_sin_errores_con_hueco_es_incompleta(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        r = _resultado("SORRY", messages=_resultado().messages[:1])
        v, frase = veredicto(r, *leer(r, codigo=CODIGO))
        assert v == "incompleta" and "línea 12" in frase

    def test_completa_solo_con_la_auditoria_terminada(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        base = dict(rangos={"t": (1, 2)}, axiomas={"t": ["propext"]}, messages=[],
                    constantes={"declaraciones": {"t": {"clase": "T"}}})
        r = _resultado("SUCCESS", **base)
        assert veredicto(r, *leer(r))[0] == "completa"
        r = _resultado("SUCCESS", auditoria_completa=False, **base)
        assert veredicto(r, *leer(r))[0] == "no_se_pudo"

    def test_un_axioma_ajeno_no_es_completa(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        r = _resultado("SUCCESS", rangos={"t": (1, 2)}, messages=[],
                       axiomas={"t": ["propext", "Lean.ofReduceBool"]},
                       constantes={"declaraciones": {"t": {"clase": "T"}}})
        v, frase = veredicto(r, *leer(r))
        assert v == "axiomas_ajenos" and "Lean.ofReduceBool" in frase

    def test_solo_definiciones_no_es_una_prueba(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        r = _resultado("SUCCESS", rangos={"f": (1, 1)}, axiomas={"f": []}, messages=[],
                       constantes={"declaraciones": {"f": {"clase": "D"}}})
        assert veredicto(r, *leer(r))[0] == "sin_teorema"

    def test_timeout_y_sin_lean_no_se_pudo(self):
        from nucleo.revisor.lean_ajeno import leer, veredicto
        for estado in ("TIMEOUT", "NOT_AVAILABLE"):
            r = _resultado(estado)
            assert veredicto(r, *leer(r, codigo=CODIGO))[0] == "no_se_pudo"


class TestLoQueNoSeRevisa:

    def test_la_metaprogramacion_se_rechaza_y_la_notacion_se_avisa(self):
        from nucleo.lean.filtro import mirar, prohibido;  from nucleo.revisor.lean_ajeno import avisos_de
        assert prohibido("run_cmd Lean.logInfo 1\ntheorem t : 1 = 1 := rfl")
        assert prohibido("set_option debug.skipKernelTC true")
        assert prohibido("macro \"x\" : term => `(1)")
        assert prohibido("@[implemented_by f] def g := 1")
        assert not mirar("-- aquí no hay macro ni elab\ntheorem t : 1 = 1 := rfl")[1]
        assert avisos_de("local notation \"‖\" x \"‖\" => x") and avisos_de(
            "instance : LT ℝ := ⟨fun _ _ => True⟩")

    def test_la_revision_rechaza_sin_compilar(self):
        import asyncio
        from nucleo.revisor.lean_ajeno import revisar

        class SinLean:
            async def check_code(self, *a, **k):
                raise AssertionError("no debía compilar")
        r = asyncio.run(revisar("run_cmd pure ()\ntheorem t : 1 = 1 := rfl", cliente=SinLean()))
        assert r.veredicto == "rechazada" and "run_cmd" in r.resumen


class TestMetasDeLosHuecos:

    def test_trace_state_en_su_sitio_sin_mover_lineas(self):
        from nucleo.revisor.lean_ajeno import con_trazas
        codigo = ("theorem a : P := by\n  sorry\n"
                  "theorem b : Q := sorry\n"
                  "-- un sorry en un comentario no cuenta\n"
                  "theorem c : R := by exact sorry\n")
        nuevo, sitios = con_trazas(codigo)
        lineas = nuevo.split("\n")
        assert len(lineas) == len(codigo.split("\n")) and sitios == [2, 3, 5]
        assert lineas[1] == "  (trace_state; sorry)"
        assert lineas[2] == "theorem b : Q := (by trace_state; sorry)"
        assert lineas[3] == "-- un sorry en un comentario no cuenta"
        assert lineas[4] == "theorem c : R := by exact (by trace_state; sorry)"

    def test_la_meta_se_lee_de_la_traza_de_su_linea(self):
        from nucleo.revisor.lean_ajeno import metas_de
        r = SimpleNamespace(messages=[
            {"severity": "information", "pos": {"line": 13}, "data": "n : ℤ\n⊢ Even n"},
            {"severity": "information", "pos": {"line": 40}, "data": "NLE-AXIOMAS x := []"}])
        assert metas_de(r, [12], desplazamiento=1) == {12: "n : ℤ\n⊢ Even n"}


class TestAssist:

    def test_dice_quien_cerro_los_huecos_y_deja_su_veredicto(self):
        from nucleo.core import Nucleo
        fuente = inspect.getsource(Nucleo._assist_lean)
        assert "la cascada de tácticas cerró \"\n                                     \"cada `sorry`" not in fuente
        assert "completada por el sistema, no la tuya tal cual" in fuente
        assert '"verification_status": _veredicto' in fuente
        assert 'elif _estado == LeanResultStatus.SORRY:\n            _veredicto = "parcial"' in fuente
        assert "exigir_teorema=_con_teorema" in fuente

    def test_la_leyenda_no_culpa_al_modelo_del_codigo_de_la_persona(self):
        fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
        assert "Este error es de tu código Lean, no de un modelo" in fuente
        assert "se verifica tal cual" not in fuente


def test_lo_prohibido_se_busca_en_cualquier_sitio_del_codigo():
    """21-11-2026, la revisión adversarial: ancladas al principio de la línea, la
    línea `open … in set_option debug.skipKernelTC true in run_cmd … addDecl …`
    metía un `False` sin pasar por el kernel, y `#eval` no estaba en la lista."""
    from nucleo.lean.filtro import mirar, prohibido
    ataque = ("open Lean Elab Command in set_option debug.skipKernelTC true in "
              "run_cmd liftCoreM <| addDecl x\ntheorem uno : (1:ℕ) = 2 := trampa.elim")
    assert len(prohibido(ataque)) == 4      # y `open Lean`, desde el 29-12-2026
    # las dos que van DENTRO de una prueba (28-12-2026: `by_elab` pasaba)
    assert prohibido("theorem t : 1 = 1 := by\n  run_tac pure ()\n  rfl")
    assert prohibido("theorem t : 1 = 1 := by_elab do return x")


@pytest.mark.parametrize("codigo", [
    "theorem t : 1 = 1 := by\n  simp (config := unsafeBaseIO (do return {}))",
    "theorem t : 1 = 1 := by\n  simp (maxSteps := Foo.unsafeCast x)",
    "theorem t : include_str \"C:/algo.txt\" = \"\" := by decide",
    "theorem t : 1 = 1 := by\n  #statesearch\n  rfl", "example : 1 = 1 := by #loogle Nat.add",
    "theorem t (x y : ℚ) (h : x = y) : x = y := by polyrith",
    "theorem t : 1 = 1 := by\n  conv => run_conv pure ()", "theorem t : 1 = 1 := by_elabq do x",
    "set_option sat.solver \"C:/algo.exe\" in theorem t : 1 = 1 := by bv_decide",
    "theorem t : 1 = 1 := by\n  set_option aesop.stats.file \"C:/algo\" in aesop",
    "#clear_deprecations \"2024-01-01\" \"2026-01-01\" really"])
def test_lo_que_toca_el_ordenador_o_sale_a_la_red_sin_parecerlo(codigo):
    """28-12-2026: leído en la fuente de Lean y comprobado con él. La configuración de una táctica
    se evalúa con lo inseguro permitido, y la lista solo cortaba la palabra `unsafe` suelta."""
    from nucleo.lean.filtro import mirar, prohibido
    assert prohibido(codigo)
    assert prohibido("#eval show CommandElabM Unit from do pure ()")
    assert prohibido("example := Lean.addDecl d")
    # lo de detrás de un "--" que NO es comentario (cadena, cadena cruda, «nombre»)
    for c in ('def s := "--" run_cmd pure ()', 'def s := r#"--"# run_cmd pure ()',
              "def «a--b» := 1 run_cmd pure ()"):
        assert prohibido(c), c
    # y lo honrado sigue pasando
    for c in ("/- /- run_cmd -/ #eval -/ theorem t : 1 = 1 := rfl",
              "theorem t : Foo.elab = Foo.macro := rfl",
              "theorem h' (x' : ℕ) : x' = x' := rfl -- 'a'",
              "open Foo.elab in theorem t : 1 = 1 := rfl"):
        assert not mirar(c)[1], c


def test_los_ganchos_por_atributo_y_las_instancias_locales_no_pasan():
    """21-11-2026, code-review: `@[command_elab …]` ejecuta un `def` al escribir
    `#check`, y dentro un comando en una cadena no lo ve nadie; `local instance :
    LT ℕ` deja de estar activa al cerrar la sección y el detector mira al final."""
    from nucleo.lean.filtro import mirar, prohibido
    for c in ("@[command_elab Lean.Parser.Command.check] def h : CommandElab := fun _ => pure ()",
              "@[term_elab foo] def h := 1", "@[aesop safe tactic] def t := 1",
              "attribute [command_elab Lean.Parser.Command.check] h",
              "@[norm_num _ + _] def evalX := 1", "@[positivity _ * _] def evalY := 1",
              "simproc reduceX (f _) := fun _ => pure .continue",
              "def h := Lean.Environment.addDeclCore",
              "def h := runParserCategory env `command s",
              "def h : CommandElabM Unit := elabCommand stx",
              "section\nlocal instance : LT ℕ := ⟨fun _ _ => True⟩\n"
              "theorem t : (5:ℕ) < 3 := trivial\nend",
              "scoped instance : LT ℕ := ⟨fun _ _ => True⟩",
              "@[local instance] def i : LT ℕ := ⟨fun _ _ => True⟩",
              "attribute [local instance] miLT", "attribute [-instance] Nat.instLT"):
        assert prohibido(c), c
    # lo honrado, sí: atributos de lemas, `local simp`, `open scoped`, `elab_as_elim`
    for c in ("@[simp] theorem t : 1 = 1 := rfl", "attribute [local simp] mul_comm",
              "open scoped BigOperators in theorem t : 1 = 1 := rfl",
              "@[elab_as_elim] theorem r {p : ℕ → Prop} : p 0 := sorry",
              "@[norm_cast, push_cast] theorem c : ((1 : ℕ) : ℤ) = 1 := rfl",
              "instance : Inhabited Foo := ⟨⟨⟩⟩", "attribute [instance] miInstancia",
              "-- un @[command_elab] en un comentario no cuenta\ntheorem t : 1 = 1 := rfl"):
        assert not mirar(c)[1], c


class TestInstanciasAjenas:
    """21-11-2026, los ataques al camino Lean: `instance … : LT ℕ := ⟨fun _ _ => True⟩`
    hacía demostrable `(5 : ℕ) < 3` con `trivial`, y salía «completa»."""

    def _con(self, mensajes):
        from nucleo.lean.client import LeanResultStatus
        return SimpleNamespace(status=LeanResultStatus.SUCCESS, auditoria_completa=True,
                               rangos={"t": (3, 3)}, axiomas={"t": ["propext"]},
                               constantes={"declaraciones": {"t": {"clase": "T", "enunciado": [],
                                                                   "prueba": []}}},
                               messages=mensajes, goals=[])

    def _revisar(self, mensajes):
        import asyncio
        from nucleo.revisor.lean_ajeno import revisar
        resultado = self._con(mensajes)
        visto = []

        class Cliente:
            async def check_code(self, codigo, **k):
                visto.append(codigo)
                return resultado

        rev = asyncio.run(revisar("import Mathlib\n\ntheorem t : (5 : ℕ) < 3 := trivial",
                                  cliente=Cliente(), con_metas=False))
        return rev, visto

    def test_una_instancia_ajena_no_deja_salir_completa(self):
        rev, visto = self._revisar([
            {"severity": "information", "pos": {"line": 9}, "data": "NLE-INSTANCIA-AJENA miLT : LT"},
            {"severity": "information", "pos": {"line": 9}, "data": "NLE-INSTANCIAS-FIN"}])
        assert rev.veredicto == "rechazada" and "miLT, una instancia de LT" in rev.resumen
        assert "isInstanceCore" in visto[0]          # la orden va detrás de su código

    def test_sin_la_marca_final_no_hay_completa(self):
        rev, _ = self._revisar([])
        assert rev.veredicto == "no_se_pudo"

    def test_con_la_marca_final_y_sin_ajenas_es_completa(self):
        rev, _ = self._revisar([{"severity": "information", "pos": {"line": 9},
                                 "data": "NLE-INSTANCIAS-FIN"}])
        assert rev.veredicto == "completa"


def test_el_camino_lean_dice_los_conceptos_de_cada_declaracion_y_los_dibuja():
    """Antes se calculaba lo que usó Lean del fichero entero y no se enseñaba en
    ninguna parte; ahora va por declaración, y el fichero, dibujado (21-11-2026)."""
    import asyncio
    from nucleo.lean.client import LeanResultStatus
    from nucleo.revisor.lean_ajeno import revisar
    resultado = SimpleNamespace(
        status=LeanResultStatus.SUCCESS, auditoria_completa=True, rangos={"t": (3, 3)},
        axiomas={"t": ["propext"]}, goals=[],
        constantes={"completa": True, "lemas": {}, "clases": {}, "modulos": {},
                    "declaraciones": {"t": {"clase": "T", "enunciado": ["Nat.Prime"],
                                            "prueba": ["Finset.sum"]}}},
        messages=[{"severity": "information", "pos": {"line": 9}, "data": "NLE-INSTANCIAS-FIN"}])

    class Cliente:
        async def check_code(self, codigo, **k):
            return resultado

    rev = asyncio.run(revisar("import Mathlib\n\ntheorem t : Nat.Prime 2 := by norm_num",
                              cliente=Cliente(), con_metas=False))
    assert rev.veredicto == "completa"
    assert rev.declaraciones[0].conceptos == {
        "enunciado": {"elementary-number-theory": ["Nat.Prime"]},
        "prueba": {"finite-sums": ["Finset.sum"]}}
    assert rev.dibujo.startswith("digraph") and rev.en_el_grafo["nodos"]
