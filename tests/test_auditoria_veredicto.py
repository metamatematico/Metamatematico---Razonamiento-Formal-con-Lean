# -*- coding: utf-8 -*-
"""Dos agujeros encontrados auditando el camino del veredicto.

Los dos son de la misma familia que los de esta semana: nadie daba error, y el
resultado salía con más autoridad de la que tenía.

1 · EL SELLO SOBRE UN ENUNCIADO VACÍO. `theorem t : True := trivial` compila
    con exit 0 y sin una sola línea de salida. `_prueba_algo` lo daba por
    bueno —tiene `theorem` y tiene cuerpo— y la respuesta salía con «Lean 4 ✓
    prueba verificada formalmente» sobre algo que no dice nada. Comprobado
    ejecutándolo, no razonándolo.

2 · EL TRIAJE POR SUBCADENA. `core.py` decidía si un error era mecánico
    buscando «unknown identifier» en el texto. Lean escribe ESE MISMO fallo de
    dos maneras:

        «Unknown identifier `Basis.exists_basis`»              (coincide)
        «The identifier `Basis` is unknown, y autoImplicit…»    (NO coincide)

    La segunda es la que aparece cuando `autoImplicit` convierte el nombre
    desconocido en una variable implícita — el caso real que se coló. Lean
    emite además un campo `kind` estructurado que llegaba entero en
    `messages` y no miraba nadie.
"""
from __future__ import annotations

import pathlib

import pytest

from nucleo.core import Nucleo, enunciado_vacuo
from nucleo.lean.client import LeanResult, LeanResultStatus

RAIZ = pathlib.Path(__file__).resolve().parent.parent


class TestEnunciadoVacuo:

    @pytest.mark.parametrize("code", [
        "import Mathlib\ntheorem t : True := trivial",
        "import Mathlib\ntheorem t (h : 2+2=5) : True := trivial",
        "import Mathlib\nlemma l : True := by trivial",
        "example : True := trivial",
        "theorem t : (True) := trivial",
    ])
    def test_caza_lo_que_no_dice_nada(self, code):
        assert enunciado_vacuo(code), code

    @pytest.mark.parametrize("code", [
        # LO QUE NO SE PUEDE ROMPER: `True` de relleno en el cuerpo de un ∃ es
        # legítimo — lo que se afirma es la existencia, no el True.
        "theorem t : ∃ (n : Nat), True := ⟨0, trivial⟩",
        "theorem t (K : Type*) : ∃ (i : Type _) (b : Module.Basis i K K), True := by sorry",
        "theorem t : 2 + 2 = 4 := by norm_num",
        "theorem t (h : p) : p := h",
        "import Mathlib\n#check @Nat.succ",
        "",
    ])
    def test_no_toca_lo_legitimo(self, code):
        assert not enunciado_vacuo(code), code

    def test_los_comentarios_no_cuentan(self):
        assert not enunciado_vacuo("-- theorem t : True := trivial\ntheorem u : 1=1 := rfl")
        assert not enunciado_vacuo("/- theorem t : True := trivial -/\ntheorem u : 1=1 := rfl")

    def test_la_regla_es_estrecha_y_se_dice(self):
        """No cubre `True ∧ True` ni `P → True`. Está escrito en el docstring
        para que nadie lo lea como garantía de no-vacuidad."""
        doc = enunciado_vacuo.__doc__ or ""
        assert "LO QUE NO CUBRE" in doc


class TestTriajeDeErrores:

    def _res(self, kind, data):
        return LeanResult(status=LeanResultStatus.ERROR,
                          messages=[{"severity": "error", "kind": kind,
                                     "data": data}])

    def test_error_kinds_expone_el_campo_de_lean(self):
        r = self._res("lean.unknownIdentifier._namedError", "Unknown identifier `X`")
        assert r.error_kinds == ["lean.unknownIdentifier._namedError"]

    def test_caza_la_redaccion_que_la_subcadena_perdia(self):
        """La forma de `autoImplicit`: el texto no lleva «unknown identifier»
        pero el `kind` sí lo dice."""
        n = Nucleo.__new__(Nucleo)
        r = self._res(
            "lean.unknownIdentifier._namedError",
            "Function expected at Basis. Hint: The identifier `Basis` is "
            "unknown, and Lean's autoImplicit option causes...")
        # la regla vieja, por subcadena, falla
        assert not any(m in (r.get_first_error() or "").lower()
                       for m in Nucleo._ERRORES_MECANICOS)
        # la nueva, por kind, acierta
        assert Nucleo._es_error_mecanico(n, r)

    def test_sigue_valiendo_la_subcadena_cuando_no_hay_kind(self):
        """Sin `kind`, la clasificacion por subcadena sigue funcionando.

        EL NOMBRE DEL EJEMPLO IMPORTA, y antes no. Esto usaba `Foo.bar`, un
        relleno, porque lo unico que se comprobaba era que la subcadena
        «unknown constant» disparase el triaje. Desde que «mecanico» significa
        «`repair_imports` puede arreglarlo solo» —y eso exige que el nombre
        EXISTA y solo le falte el modulo— un nombre inventado se clasifica, con
        razon, como semantico: ningun import arregla un lema que no existe.

        Asi que el ejemplo pasa a ser un lema REAL de Mathlib. El test sigue
        comprobando lo suyo —la via de la subcadena cuando no hay `kind`— sin
        depender de un nombre que la regla nueva tiene que rechazar.
        """
        n = Nucleo.__new__(Nucleo)
        r = self._res("", "Unknown constant `RingHom`")
        assert Nucleo._es_error_mecanico(n, r)

    def test_un_nombre_inventado_no_es_mecanico_aunque_lo_parezca(self):
        """La otra cara, y es la que costo una consulta real.

        `Unknown constant Bool.RingHom` tiene la misma forma que el de arriba
        y es un fallo distinto: el nombre no existe. Darlo por mecanico saltaba
        el bucle de revision —el unico camino capaz de cambiar el lema— y
        dejaba el arreglo en manos de `repair_imports`, que no encuentra modulo
        porque no hay tal declaracion.
        """
        n = Nucleo.__new__(Nucleo)
        r = self._res("", "Unknown constant `Bool.RingHom`")
        assert not Nucleo._es_error_mecanico(n, r)

    def test_un_error_semantico_no_es_mecanico(self):
        """Si se marcara como mecánico, el sistema NO haría la ronda de
        revisión con el LLM y se quedaría sin arreglarlo."""
        n = Nucleo.__new__(Nucleo)
        r = self._res("", "Application type mismatch: the argument s has type Set V")
        assert not Nucleo._es_error_mecanico(n, r)


def test_el_vacuo_se_comprueba_antes_que_sin_teorema():
    """Un enunciado vacuo SÍ tiene teorema: lo que no tiene es contenido. Si
    `sin_teorema` fuera primero, nunca se llegaría a la rama del vacuo."""
    fuente = (RAIZ / "nucleo" / "core.py").read_text(encoding="utf-8")
    i_vacuo = fuente.index("enunciado_vacuo(lean_code)")
    i_sin = fuente.index("not _prueba_algo(lean_code)")
    assert i_vacuo < i_sin
    assert '"vacuo"' in fuente


class TestSeEnsenaElCodigoQueLeanVio:
    """`check_code` NORMALIZA antes de compilar, y lo que se enseñaba era el
    original.

    Medido: se le pasa

        import Mathlib
        theorem t : 1 = 1 := rfl

    y Lean ve seis imports estrechos, un `open Real` y el teorema. `import
    Mathlib` se BORRA: la cabecera estrecha compila en ~11 s frente a ~24 s
    (data/coste_de_mathlib.json).

    Consecuencia: se podia leer `import Mathlib` junto a un error diciendo que
    un lema no existe —cuando con ese import SI existe—. Cuatro intentos
    seguidos del usuario chocaron con esto sin que nada lo dijera.
    """

    def test_el_resultado_lleva_el_codigo_compilado(self):
        from nucleo.lean.client import LeanResult, LeanResultStatus
        r = LeanResult(status=LeanResultStatus.SUCCESS,
                       codigo_verificado="import Mathlib.Tactic.Ring\ntheorem t : 1 = 1 := rfl")
        assert r.codigo_verificado.startswith("import Mathlib.Tactic.Ring")

    def test_core_muestra_ese_y_no_el_original(self):
        fuente = (RAIZ / "nucleo" / "core.py").read_text(encoding="utf-8")
        i_asig = fuente.index('_codigo_mostrado = (getattr(result, "codigo_verificado"')
        # TODAS las apariciones: la del bloque que se enseña y —tan
        # importante— las de los prompts del traductor, que si reciben el
        # codigo sin normalizar hacen que el modelo explique un codigo que
        # Lean no vio.
        marca = "lean" + chr(92) + "n{lean_code}"
        posiciones = []
        desde = 0
        while True:
            j = fuente.find(marca, desde)
            if j == -1:
                break
            posiciones.append(j)
            desde = j + 1
        assert posiciones, "no se encuentra el bloque de codigo"
        assert i_asig < min(posiciones), (
            "el codigo verificado se asigna DESPUES de usarse en %d sitio(s)"
            % sum(1 for x in posiciones if x < i_asig))
        assert "lean_code = _codigo_mostrado" in fuente

    def test_si_no_hay_codigo_verificado_se_cae_al_original(self):
        """Un `LeanResult` viejo o de otra ruta no puede dejar la respuesta sin
        codigo."""
        fuente = (RAIZ / "nucleo" / "core.py").read_text(encoding="utf-8")
        assert "if not _codigo_mostrado:" in fuente
        assert "_codigo_mostrado = lean_code" in fuente


class TestLoQueNoPuedeSerVerificado:
    """27-10-2026: 3 de los 50 verificados de la repetición de A del banco eran
    la cabecera sola (el modelo agotó sus tokens pensando), y Lean acepta un
    `axiom` declarado en el propio fichero. Un verificado enuncia algo y su
    prueba solo se apoya en los tres axiomas de Lean."""

    @staticmethod
    def _verificar(monkeypatch, codigo, mensajes=(), rc=0, **k):
        """`check_code` con un Lean falso que contesta `mensajes`: (línea, o la
        palabra "auditoria" para la línea de la auditoría añadida, severidad,
        texto). Devuelve (resultado, fichero que vio Lean)."""
        import asyncio
        import json
        from nucleo.lean.client import LeanClient
        visto = []

        async def lean(self, ruta):
            texto = pathlib.Path(ruta).read_text(encoding="utf-8")
            visto.append(texto)
            desde = next((n for n, l in enumerate(texto.splitlines(), 1)
                          if l.startswith("#eval show Lean.Elab.Command")), 0)
            salida = "\n".join(json.dumps({"severity": s, "data": d, "pos": {
                "line": desde if linea == "auditoria" else linea, "column": 0}})
                for linea, s, d in mensajes)
            return self._parse_lean_output(salida, "", rc, codigo_verificado=texto)

        monkeypatch.setattr(LeanClient, "_run_lean_check", lean)
        monkeypatch.setattr(LeanClient, "_normalize_code", lambda self, c: c)
        r = asyncio.run(LeanClient(project_path=RAIZ).check_code(codigo, **k))
        return r, (visto[0] if visto else None)

    def test_sin_teorema_no_llega_a_lean(self, monkeypatch):
        r, visto = self._verificar(monkeypatch, "import Mathlib\nopen Real\n")
        assert r.status == LeanResultStatus.ERROR and visto is None
        assert "no hay nada que verificar" in r.error_messages[0]
        # quien compila definiciones lo apaga, y entonces decide Lean
        r, visto = self._verificar(monkeypatch, "def f : Nat := 3", exigir_teorema=False)
        assert r.status == LeanResultStatus.SUCCESS and visto

    def test_un_axioma_propio_no_llega_a_lean(self, monkeypatch):
        r, visto = self._verificar(monkeypatch,
                                   "axiom trampa : False\ntheorem t : 1 = 2 := trampa.elim")
        assert r.status == LeanResultStatus.ERROR and visto is None
        assert "axiom" in r.error_messages[0]

    FIN = ("auditoria", "information", "NLE-AUDITORIA-FIN")

    def test_la_auditoria_recorre_todo_lo_declarado(self, monkeypatch):
        """02-11-2026: se auditaban solo los `theorem`/`lemma` con nombre y no
        privados. Ahora una orden recorre todo lo declarado en el fichero, y los
        `example`, que no dejan nada en el entorno, se compilan con nombre."""
        from nucleo.lean.client import _AUDITORIA
        from nucleo.lean.constantes_usadas import ORDEN
        codigo = ("namespace Foo\nprivate theorem p : True := trivial\nend Foo\n"
                  "example : True := trivial\n@[simp] example : 1 = 1 := rfl")
        r, visto = self._verificar(monkeypatch, codigo, [self.FIN])
        # la auditoría, y DETRÁS la orden que dice qué usó cada declaración
        # (10-11-2026): si esa fallara, la marca de la auditoría ya ha llegado
        assert visto.endswith(_AUDITORIA + "\n" + ORDEN) and "#print axioms" not in visto
        assert "\ntheorem _nle_ejemplo_1 : True" in visto
        assert "@[simp] theorem _nle_ejemplo_2 : 1 = 1" in visto
        # el alumno ve su código, sin la auditoría ni los nombres puestos
        assert r.codigo_verificado == codigo and r.status == LeanResultStatus.SUCCESS

    def test_un_axioma_ajeno_tumba_el_success(self, monkeypatch):
        r, _ = self._verificar(monkeypatch, "theorem t : True := by native_decide", [
            ("auditoria", "information", "NLE-AXIOMAS t := [propext, Lean.ofReduceBool]"),
            self.FIN])
        assert r.status == LeanResultStatus.ERROR
        assert "Lean.ofReduceBool" in r.error_messages[0]
        assert r.axiomas == {"t": ["propext", "Lean.ofReduceBool"]}
        r, _ = self._verificar(monkeypatch, "theorem t : True := trivial", [
            ("auditoria", "information",
             "NLE-AXIOMAS t := [propext, Classical.choice, Quot.sound]"), self.FIN])
        assert r.status == LeanResultStatus.SUCCESS

    def test_un_example_o_un_private_con_native_decide_ya_no_pasan(self, monkeypatch):
        """Lo que contestó Lean v4.29 de verdad (tmp/auditoria_verificador/)."""
        for codigo, nombre in (
                ("example : (1 : Nat) + 1 = 2 := by native_decide", "_nle_ejemplo_1"),
                ("private theorem p : (3 : Nat) < 5 := by native_decide",
                 "_private.tmp.0.p")):
            r, _ = self._verificar(monkeypatch, codigo, [
                ("auditoria", "information", "NLE-AXIOMAS %s := [%s._native.native_decide.ax_1_1]"
                 % (nombre, nombre)), self.FIN])
            assert r.status == LeanResultStatus.ERROR, codigo
            assert "native_decide" in r.error_messages[0]

    def test_una_auditoria_que_no_llega_al_final_tumba_el_success(self, monkeypatch):
        """Antes un `#print axioms` que no encontraba su teorema se callaba, y
        así pasaban el `example`, el `private` y lo que hubiera tras un `#exit`.
        Sin la marca final no hay verificado."""
        from nucleo.lean.client import SIN_AUDITAR
        r, _ = self._verificar(monkeypatch, "theorem t : True := trivial\n#exit")
        assert r.status == LeanResultStatus.ERROR and r.error_messages == [SIN_AUDITAR]
        r, _ = self._verificar(monkeypatch, "theorem t : True := trivial", [
            ("auditoria", "error", "unknown identifier 'Lean.collectAxioms'")], rc=1)
        assert r.status == LeanResultStatus.ERROR and r.error_messages == [SIN_AUDITAR]
        # quien compila definiciones no la exige
        r, _ = self._verificar(monkeypatch, "def f : Nat := 3", exigir_teorema=False)
        assert r.status == LeanResultStatus.SUCCESS
        # y un error del código sigue siendo error, sin el de la auditoría
        r, _ = self._verificar(monkeypatch, "theorem t : 1 = 2 := rfl", [
            (1, "error", "type mismatch"), ("auditoria", "error", "x")], rc=1)
        assert r.status == LeanResultStatus.ERROR and r.error_messages == ["type mismatch"]


def test_los_rechazos_del_verificador_no_se_atribuyen_a_lean():
    """Sin teorema o con un `axiom` propio, Lean ni corre: el alumno no debe
    leer «Lean 4 rechazó la prueba» (02-11-2026)."""
    from nucleo.lean.client import (AXIOMA_PROPIO, NO_SE_COMPILA, RECHAZOS_DEL_VERIFICADOR,
                                    SIN_AUDITAR, SIN_TEOREMA)
    for aviso in (SIN_TEOREMA, AXIOMA_PROPIO, SIN_AUDITAR, NO_SE_COMPILA % "x",
                  "La prueba depende de axiomas que no son los de Lean: x"):
        assert any(aviso.startswith(p) for p in RECHAZOS_DEL_VERIFICADOR), aviso
    src = pathlib.Path(RAIZ, "nucleo", "core.py").read_text(encoding="utf-8")
    assert "El verificador rechazó la prueba" in src
