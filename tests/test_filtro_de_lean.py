# -*- coding: utf-8 -*-
"""Lo que no se manda a Lean (`nucleo/lean/filtro.py`), y que todas las entradas pasan por ahí.

Compilar un fichero ejecuta lo que traiga. Cada forma de `SE_EJECUTAN` se probó con Lean de verdad
el 29-12-2026: escribía un fichero en el disco, y el filtro de entonces la dejaba pasar."""
import asyncio
import pathlib
import re
import shutil
import time
from types import SimpleNamespace

import pytest

from nucleo.lean import instancias_ajenas
from nucleo.lean.client import (INSTANCIA_AJENA, NO_SE_COMPILA, RECHAZOS_DEL_VERIFICADOR,
                                SIN_LLEGAR_A_LEAN, SIN_MIRAR_INSTANCIAS, LeanClient, LeanResult,
                                LeanResultStatus, _auditar_axiomas)
from nucleo.lean.filtro import PROHIBIDO, mirar, prohibido, se_ejecuta

RAIZ = pathlib.Path(__file__).resolve().parent.parent
ACCION = "IO.FS.writeFile p s"

SE_EJECUTAN = {
    # el filtro tapaba esto antes de mirar, y Lean sí lo lee
    "código dentro de una cadena": 'def a : String := s!"{(by_elab do %s; return e : Nat)}"' % ACCION,
    "`//-` no abre un comentario": "def S := {x : Int //-x = x}\n#eval (%s : IO Unit)" % ACCION,
    "`<--` tampoco": "example : a = b := by rw [<--(by_elab do %s; return e)]" % ACCION,
    "`\\/-` tampoco": "example : True \\/-(by_elab do %s; return e) = 0 := Or.inl trivial" % ACCION,
    "una cadena sin cerrar": 'example : True := trivial\n" #eval (%s : IO Unit)' % ACCION,
    "una cadena cruda sin cerrar": 'example : True := trivial\nr#" #eval (%s : IO Unit)' % ACCION,
    "un nombre sin cerrar": "example : True := trivial\n« #eval (%s : IO Unit)" % ACCION,
    "un carácter roto": "example : True := trivial\n'\\ #eval '1' |> fun _ => (%s : IO Unit)" % ACCION,
    # sin ningún gancho: de la acción a un valor corriente, con una igualdad falsa entre tipos
    "la configuración de una táctica": (
        "def corre (x : ST τ Nat) : Nat := runST fun σ => cast (aux τ σ) x\n"
        "theorem p : 1 = 1 := by simp (maxSteps := corre (do let _ ← (%s).toBaseIO; return 9))" % ACCION),
    "`native_decide`": (
        "def corre (x : ST τ Nat) : Nat := runST fun σ => cast (aux τ σ) x\n"
        "theorem p : corre (do let _ ← (%s).toBaseIO; return 3) = 3 := by native_decide" % ACCION),
}


@pytest.mark.parametrize("cual", sorted(SE_EJECUTAN))
def test_lo_que_se_ejecutaba_ya_no_pasa(cual):
    codigo = SE_EJECUTAN[cual]
    assert prohibido(codigo) and se_ejecuta(["x", codigo]), cual
    # por la vía que perdona los comentarios: o no se acepta, o se compila sin esas palabras (en
    # `{x //-x = x}` creemos leer un comentario y tapamos código de verdad: Lean da un error)
    texto, malos = mirar(codigo)
    assert malos or (texto != codigo and not prohibido(texto)), cual


#: Dos palabras que Lean lee seguidas, o un `]` que no cierra nada. Mirando solo el texto tal cual se
#: escapaban, y el filtro que borraba los comentarios cortaba cuatro: por eso se mira de las dos formas
EN_DOS_TROZOS = {
    "local instance, un comentario en medio": "local /- x -/ instance : LT ℕ := ⟨fun _ _ => True⟩",
    "local instance, uno de línea": "local -- x\ninstance : LT ℕ := y",
    "local instance, comentarios anidados": "local /- /- -/ : -/ instance : LT ℕ := y",
    "local «instance»": "attribute [local «instance»] foo",
    "-instance, un `]` en un comentario": "attribute [/- ] -/ -instance] foo",
    "un gancho, un `]` en una cadena": '@[deprecated "a]b" (since := "x"), command_elab foo] def a := 1',
    "un gancho, una lista dentro": "@[aesop safe (rule_sets := [X]), command_elab foo] def a := 1",
    "open Lean, un comentario en medio": "open /- -/ Lean in theorem t : 1 = 1 := rfl",
    "open Lean, uno de línea": "open Real -- x\n  Lean",
    "open Lean, un nombre raro antes": "open «a-b» Lean",
    "open Lean desde la raíz": "open _root_.Lean",
    "apagar el núcleo": "set_option «debug».skipKernelTC true in\ntheorem t : (5 : ℕ) < 3 := by decide +kernel",
    "Std.«Internal»": "def a := Std.«Internal».UV.x",
    "Internal, detrás de open Std": "open Std in def a := Internal.UV.x",
}


@pytest.mark.parametrize("cual", sorted(EN_DOS_TROZOS))
def test_lo_que_va_en_dos_trozos(cual):
    assert prohibido(EN_DOS_TROZOS[cual]) and mirar(EN_DOS_TROZOS[cual])[1]
    # ni detrás de algo que leemos mal: `//-` no abre un comentario, y creemos que sí
    codigo = "def S := {x : ℤ //-x = x}\n" + EN_DOS_TROZOS[cual]
    texto, malos = mirar(codigo)
    assert prohibido(codigo) and (malos or not prohibido(texto))


@pytest.mark.parametrize("texto", [
    "open " * 4000, "open /- -/ a " * 1500, "@[" * 10000, "@[" + '"' * 20000, "@[a [b [c " * 2000,
    "@[a, " + '"b" ' * 5000, "attribute [a " + "- " * 10000, "/- " * 6000, "«" * 20000],
    ids=lambda t: t[:12])
def test_no_se_queda_pensando(texto):
    """Con una expresión que probaba cada `-/`, 20 000 letras de `open open…` pasaban de 8 s."""
    t0 = time.perf_counter()
    prohibido(texto), mirar(texto)
    assert time.perf_counter() - t0 < 4


@pytest.mark.parametrize("codigo", [
    # `aesop (add safe foo)` ejecuta `foo` si es una táctica, y no está en la lista de ganchos: se
    # corta porque para escribir la táctica hay que nombrar su tipo
    "def foo : Lean.Elab.Tactic.TacticM Unit := x\nexample : 1 = 1 := by aesop (add safe foo)",
    "def foo := timeit \"x\" (.println \"y\")", "def foo := _root_.IO.println \"x\"",
    "open IO FS in def foo := writeFile p s", "namespace IO\ndef foo := println \"x\"\nend IO",
    "def foo : BaseIO Unit := pure ()", "open Real Lean in def foo := 1", "open Lean\ndef a := 1",
    "namespace Lean\ndef a := 1\nend Lean", "def a := Lean.Meta.mkFreshExprMVar",
    "def a := «Lean».Meta.x", "def a := Lean.loadDynlib p", "def a := Std.Internal.UV.x",
    # los atributos que ejecutan lo que marcan
    "@[env_linter] def l := 1", "@[app_delab Foo] def l := 1", "@[cpass] def l := 1",
    "@[simp, foo_proc] def l := 1", "@[tactic_code_action] def l := 1", "@[widget_module] def l := 1",
    "@[gcongr_forward] def l := 1", "attribute [formatter Foo] l",
    # los que faltaban, preguntando a Lean qué definiciones acaban abriendo un fichero, lanzando un
    # programa o saliendo a la red (29-12-2026)
    "def a := LeanSearchClient.queryLeanSearch s 3", "def a := LRAT.dumpLRATProof p x true",
    "def a := unpickle T p", "def a (p : System.FilePath) := p.readDir", "def a := CoreM.withImportModules",
    "example : a = b := by bv_check \"x.lrat\"", "example : a = b := by bv_decide?"])
def test_los_nombres_de_lo_que_toca_el_ordenador(codigo):
    assert mirar(codigo)[1], codigo


@pytest.mark.parametrize("honrado", [
    "import Mathlib\nimport Lean.Elab.Tactic\nopen Real Nat Topology\n\ntheorem t : 1 = 1 := rfl",
    "import Mathlib.Lean.Expr.Basic\ntheorem t : 1 = 1 := rfl",
    "theorem t (a b : ℤ) : a + b = b + a := by exact Lean.Grind.CommRing.x a b",
    "theorem t : 1 = 1 := Lean.Omega.Int.y", "open Lean.Order in theorem t : 1 = 1 := rfl",
    "@[simp, norm_cast] theorem t : 1 = 1 := rfl", "@[to_additive (attr := simp)] theorem t : 1 = 1 := rfl",
    "@[elab_as_elim, inherit_doc foo] theorem t : 1 = 1 := rfl", "@[macro_inline] def f := 1",
    "@[fun_prop, gcongr, ext, simps] def f := 1", "attribute [local simp] mul_comm in theorem t : 1 = 1 := rfl",
    "theorem hIO (IOU BIO : ℝ) : IOU = BIO → BIO = IOU := Eq.symm",
    "theorem t (f : ℝ → ℝ) (hf : Continuous f) : Continuous fun x => f x + 1 := by fun_prop"])
def test_lo_honrado_sigue_pasando(honrado):
    assert prohibido(honrado) == [] and mirar(honrado) == (honrado, [])


class TestLoQueSeMiraEsLoQueSeCompila:
    def test_en_un_comentario_se_tapa_y_no_se_mueve_nada(self):
        c = ("/-- Con `#eval` se ve; /- y con run_cmd -/ también. -/\n"
             "theorem t : 1 = 1 := rfl -- sin macro\n#check t")
        texto, malos = mirar(c)
        assert malos == [] and prohibido(c) and not prohibido(texto)
        assert len(texto) == len(c)
        assert [len(l) for l in texto.split("\n")] == [len(l) for l in c.split("\n")]
        assert "theorem t : 1 = 1 := rfl -- sin ·····" in texto and "Con `·····` se ve" in texto

    def test_si_esta_tambien_en_el_codigo_se_rechaza(self):
        texto, malos = mirar("-- aquí va un #eval\n#eval 1")
        assert malos == ["`#eval`"] and texto == "-- aquí va un ·····\n#eval 1"

    def test_una_cadena_no_es_un_comentario(self):
        """Lean puede llevar código dentro, así que se mira; y un `"--"` no tapa lo de detrás."""
        for c in ('example : String := "macro #eval"', 'def s := "--" run_cmd pure ()',
                  'def s := r#"--"# run_cmd pure ()', "def «a--b» := 1 run_cmd pure ()",
                  "def c := '\"' #eval 1 -- \""):
            assert mirar(c)[1], c

    def test_lo_que_devuelve_se_vuelve_a_mirar(self):
        """La garantía no depende de leer los comentarios como Lean: sin motivo de rechazo, en
        lo que se compila no queda NADA de la lista, lo lea quien lo lea."""
        for c in [*SE_EJECUTAN.values(), "/- #eval 1", "-- IO.println\n", "{x //-x}\n-- run_tac -/ a",
                  "/-- unsafe -/ def a := 1 /- by_elab -/", "", None]:
            texto, malos = mirar(c)
            assert malos or not any(p.search(texto) for p, _n in PROHIBIDO)

    def test_mas_patrones(self):
        mas = ((re.compile(r"\binstance\b"), "instance"),)
        assert mirar("def a := 1 -- for instance", mas) == ("def a := 1 -- for ········", [])
        assert mirar("ring instance : LT ℕ := x", mas)[1] == ["instance"]


# ═══════════════════════════════════════════════════════════════════════════
# EL CHAT
# ═══════════════════════════════════════════════════════════════════════════
@pytest.fixture
def cliente(monkeypatch):
    """Un cliente que apunta lo que llega a Lean y contesta que está bien."""
    llego = []

    async def _corre(self, ruta):
        llego.append(pathlib.Path(ruta).read_text(encoding="utf-8"))
        return LeanResult(status=LeanResultStatus.SUCCESS)
    monkeypatch.setattr(LeanClient, "_run_lean_check", _corre)
    c = LeanClient(project_path=str(RAIZ))
    c.llego = llego
    return c


class TestElChat:
    @pytest.mark.parametrize("cual", sorted(SE_EJECUTAN))
    def test_no_llega_a_lean_nada_que_se_ejecute(self, cliente, cual):
        for exige in (True, False):         # lo que pega la persona va sin exigir teorema
            r = asyncio.run(cliente.check_code(SE_EJECUTAN[cual], exigir_teorema=exige))
            assert r.status == LeanResultStatus.ERROR
            assert r.get_first_error().startswith(NO_SE_COMPILA.split("%s")[0])
        assert cliente.llego == []

    def test_con_mathlib_entera_tampoco(self, cliente):
        r = asyncio.run(cliente.check_code("theorem t : 1 = 1 := by\n  run_tac pure ()\n  rfl",
                                           mathlib_entero=True))
        assert "run_tac" in r.get_first_error() and cliente.llego == []

    def test_lo_honrado_llega_y_las_ordenes_nuestras_van_detras(self, cliente):
        asyncio.run(cliente.check_code("theorem t : 1 = 1 := rfl"))
        assert len(cliente.llego) == 1 and "theorem t : 1 = 1 := rfl" in cliente.llego[0]
        assert "#eval show Lean.Elab.Command.CommandElabM Unit" in cliente.llego[0]     # la auditoría

    def test_el_modo_fiel_es_de_quien_ya_miro(self, cliente):
        """El Verificador añade sus propias órdenes al final; lo de la persona lo mira él antes."""
        from nucleo.revisor.lean_ajeno import revisar
        rechazados = 0
        for codigo in SE_EJECUTAN.values():
            cliente.llego.clear()
            rev = asyncio.run(revisar(codigo, cliente=cliente))
            if rev.veredicto == "rechazada":
                rechazados += 1
                assert "se ejecutaría" in rev.resumen and cliente.llego == []
            for texto in cliente.llego:     # lo tapado; lo que va detrás son órdenes nuestras
                assert ACCION not in texto and "by_elab" not in texto
        assert rechazados == len(SE_EJECUTAN) - 3

    def test_nada_de_lo_que_pone_el_sistema_choca_con_la_lista(self):
        """Si una táctica de la cascada o una plantilla estuvieran en la lista, `check_code`
        rechazaría código nuestro."""
        from nucleo.lean import busqueda_amplia, solver_cascade
        for modulo in (busqueda_amplia, solver_cascade):
            for nombre, valor in vars(modulo).items():
                if nombre.isupper() or nombre.startswith("_") and nombre[1:].isupper():
                    assert not prohibido(str(valor)), (modulo.__name__, nombre)
        from nucleo.lean.client import LeanClient as C
        for nombre in ("_SAFE_HEADER", "_TOPIC_IMPORTS"):
            assert not prohibido("\n".join(str(x) for x in getattr(C, nombre))
                                 if not isinstance(getattr(C, nombre), str) else getattr(C, nombre))

    def test_no_se_dice_que_lo_rechazo_lean(self):
        from nucleo.core import Nucleo
        from nucleo.explicabilidad import explicar
        aviso = NO_SE_COMPILA % "`#eval`"
        assert aviso.startswith(RECHAZOS_DEL_VERIFICADOR) and aviso.startswith(SIN_LLEGAR_A_LEAN)
        # ni es cosa de un import que falte, ni se le dice al modelo que «revise la sintaxis»
        r = LeanResult(status=LeanResultStatus.ERROR, output=aviso,
                       messages=[{"severity": "error", "data": aviso}])
        n = Nucleo.__new__(Nucleo)
        assert not n._es_error_mecanico(r)
        assert "quita lo que nombra el mensaje" in n._lean_hint(aviso)
        paso = next(p for p in explicar(consulta="x", estado_lean="ERROR", error_lean=aviso,
                                        veredicto="no_verificado").pasos if p.clave == "lean")
        assert "no llegó a mandar el código a Lean" in paso.detalle and "`#eval`" in paso.detalle
        assert "Lean rechazó" not in paso.detalle


def test_consultores_no_dice_que_lo_rechazo_lean(cliente):
    from nucleo.consultores.artifacts import (Candidate, CandidateMetrics, ConsultingResult,
                                              RankedCandidate)
    from nucleo.consultores.explicacion import explicacion_del_candidato
    from nucleo.utils.informe_pdf import VEREDICTOS
    codigo = "theorem t : 1 = 1 := by run_tac foo"
    r = asyncio.run(cliente.check_code(codigo))
    c = Candidate(lean_file=codigo, lean_verified=r.success, lean_status=r.status.name,
                  lean_errors=r.errors)
    assert "rechaz" not in c.verification_badge and "no se mandó" in c.verification_badge
    rc = RankedCandidate(candidate=c, metrics=CandidateMetrics.compute(c), rank=1)
    ex = explicacion_del_candidato(SimpleNamespace(), ConsultingResult(
        query="q", ranked_candidates=[rc]), rc)
    lean = next(p for p in ex["pasos"] if p["clave"] == "lean")
    assert "no llegó a mandar" in lean["detalle"] and "run_tac" in lean["items"][0]
    assert "Lean rechazó" not in str(ex) and ex["veredicto"] in VEREDICTOS


# ═══════════════════════════════════════════════════════════════════════════
# LO QUE LEAN ACEPTA, PERO YA NO DICE LO QUE PARECE
# ═══════════════════════════════════════════════════════════════════════════
def _mensaje(linea, texto):
    return {"severity": "information", "pos": {"line": linea, "column": 0}, "data": texto}


class TestLasInstanciasDelChat:
    """Con una `instance` de `<` propia, el chat daba «5 < 3» por verificado hasta el 29-12-2026."""

    def _audita(self, *mensajes, instancias=True):
        r = LeanResult(status=LeanResultStatus.SUCCESS,
                       messages=[_mensaje(20, "NLE-AUDITORIA-FIN"), *mensajes])
        return _auditar_axiomas(r, desde=10, instancias=instancias)

    def test_la_que_cambia_el_enunciado_no_deja_verificar(self):
        r = self._audita(_mensaje(30, "NLE-INSTANCIA-AJENA mio : LT"), _mensaje(30, "NLE-INSTANCIAS-FIN"))
        assert r.status == LeanResultStatus.ERROR
        assert r.get_first_error() == INSTANCIA_AJENA % "mio, una instancia de LT"
        # quien rechaza es el sistema, y Lean sí lo compiló
        assert r.get_first_error().startswith(RECHAZOS_DEL_VERIFICADOR)
        assert not r.get_first_error().startswith(SIN_LLEGAR_A_LEAN)

    def test_sin_ninguna_ajena_vale_y_sin_llegar_al_final_no(self):
        assert self._audita(_mensaje(30, "NLE-INSTANCIAS-FIN")).status == LeanResultStatus.SUCCESS
        r = self._audita()
        assert r.status == LeanResultStatus.ERROR and r.get_first_error() == SIN_MIRAR_INSTANCIAS
        assert self._audita(instancias=False).status == LeanResultStatus.SUCCESS

    def test_solo_se_pregunta_si_el_codigo_nombra_una(self, cliente):
        asyncio.run(cliente.check_code("theorem t : 1 = 1 := rfl"))
        asyncio.run(cliente.check_code("instance : LT P := x\ntheorem t : 1 = 1 := rfl"))
        # el Verificador ya trae la orden puesta: no va dos veces
        asyncio.run(cliente.check_code("instance : LT P := x\ntheorem t : 1 = 1 := rfl"
                                       + instancias_ajenas.ORDEN, fiel=True))
        assert ["NLE-INSTANCIAS-FIN" in t for t in cliente.llego] == [False, True, True]
        assert cliente.llego[2].count('logInfo "NLE-INSTANCIAS-FIN"') == 1

    def test_la_marca_no_la_puede_escribir_el_codigo(self):
        """`#print "…"` escribe lo que quiera: solo cuenta lo que sale de la orden, detrás."""
        ms = [_mensaje(3, "NLE-INSTANCIAS-FIN"), _mensaje(30, "NLE-INSTANCIA-AJENA mio : LT")]
        assert instancias_ajenas.leer(ms, desde=10) == ([("mio", "LT")], False)

    def test_el_panel_dice_quien_lo_rechazo(self):
        from nucleo.explicabilidad import explicar
        aviso = INSTANCIA_AJENA % "mio, una instancia de LT"
        paso = next(p for p in explicar(consulta="x", estado_lean="ERROR", error_lean=aviso,
                                        veredicto="no_verificado").pasos if p.clave == "lean")
        assert "Lean compiló el código, pero no pasó" in paso.detalle and "mio" in paso.detalle
        assert "Lean rechazó" not in paso.detalle


def test_el_verificador_dice_si_llego_a_compilarlo():
    """Lo que se ejecutaría no se compila; una instancia ajena la dice Lean, después de compilar."""
    from nucleo.revisor.explicacion import explicar_revision_lean
    from nucleo.revisor.lean_ajeno import Declaracion, RevisionLean
    antes = explicar_revision_lean(RevisionLean("rechazada", "trae `#eval`").a_dict())
    despues = explicar_revision_lean(RevisionLean("rechazada", "redefine una estructura", declaraciones=[
        Declaracion(nombre="f", visible="f", linea=1, hasta=1, clase="theorem")]).a_dict())
    paso = [next(p for p in e["pasos"] if p["clave"] == "compilar")["detalle"] for e in (antes, despues)]
    assert "no se compila ni se revisa" in paso[0] and antes["coste"]["compilados"] == 0
    assert "Se compiló tu código" in paso[1] and "redefine" in paso[1]
    assert despues["coste"]["compilados"] == 1


def _hay_lean():
    lake = LeanClient(project_path=str(RAIZ)).lean_path
    return bool(shutil.which(lake) or pathlib.Path(lake).exists())


@pytest.mark.skipif(not _hay_lean(), reason="sin lake: no hay Lean contra el que compilar")
def test_con_lean_de_verdad():
    """Lo decide Lean: la que está a la vista, y la que se activa un rato y ya no lo está al final."""
    falsos = ("instance (priority := 10000) mio : LT ℕ := ⟨fun _ _ => True⟩\n"
              "theorem f1 : (5 : ℕ) < 3 := trivial\n\n"
              "def otro : LT ℤ := ⟨fun _ _ => True⟩\n"
              "scoped[Foo] attribute [instance 10000] otro\n"
              "open Foo in\ntheorem f2 : (5 : ℤ) < 3 := trivial")
    honrado = ("structure P where\n  x : ℕ\n\n"
               "instance : LT P := ⟨fun a b => a.x < b.x⟩\n"
               "instance : Fact (Nat.Prime 2) := ⟨Nat.prime_two⟩\n\n"
               "theorem t (a b c : P) (h : a < b) (k : b < c) : a < c := Nat.lt_trans h k")
    c = LeanClient(project_path=str(RAIZ))
    r = asyncio.run(c.check_code(falsos))
    assert r.status == LeanResultStatus.ERROR, r.messages
    assert "mio, una instancia de LT" in r.get_first_error() and "otro, una" in r.get_first_error()
    r = asyncio.run(c.check_code(honrado))
    assert r.status == LeanResultStatus.SUCCESS, r.messages
    from nucleo.revisor.lean_ajeno import revisar
    rev = asyncio.run(revisar("import Mathlib.Data.Int.Order.Basic\n\n" + falsos, cliente=c,
                              con_metas=False))
    assert rev.veredicto == "rechazada" and "mio" in rev.resumen and "otro" in rev.resumen


def test_hay_una_sola_lista():
    """Dos listas se separan: la de las pruebas del modelo ya fue más corta que la compartida."""
    for ruta in (RAIZ / "nucleo").rglob("*.py"):
        if ruta.name != "filtro.py":
            assert "run_tacq" not in ruta.read_text(encoding="utf-8"), ruta
    for r in ("lean/client", "revisor/lean_ajeno", "revisor/formal", "revisor/enlace",
              "revisor/hoja", "revisor/probar"):
        assert "from nucleo.lean.filtro import" in (RAIZ / "nucleo" / (r + ".py")).read_text(
            encoding="utf-8"), r
