# -*- coding: utf-8 -*-
"""Lo que la cabecera recortada no trae, preguntado a Lean, y los cierres a deshora (20-12-2026).

El «visor» sobre las revisiones grabadas encontró dos cosas:

- de los 110 pasos que salieron «no se pudo escribir en Lean» desde el 28-11, 36 se escribían
  con Mathlib entera: faltaba un import NUESTRO (una instancia, un campo o una notación, que el
  error de Lean no nombra), y la persona leía que su paso no se pudo escribir;
- de las 7 revisiones que agotaron los 10 minutos, en 3 lo único sin mirar era que los pasos den
  la conclusión, la pieza más barata y la que decide el veredicto.

Aquí no corre Lean: lo que contestaría se pone a mano. La orden que pregunta los módulos se
probó con Lean de verdad (tmp/hipotesis_19_12/pruebas/QueModulos.lean).
"""
import asyncio
import json
import re
import time
from types import SimpleNamespace

from nucleo.lean.sesion import Respuesta
from nucleo.revisor import decidir as D
from tests.test_revisor_texto import SesionFingida

POT = "Mathlib.Analysis.SpecialFunctions.Pow.Real"
REAL = "Mathlib.Data.Real.Basic"
ENTERA = 100
_FALTA = ("failed to synthesize instance of type class HPow ℝ ℝ ?m.5 Hint: Type class instance "
          "resolution failures can be inspected")


class SesionDeModulos:
    """Un Lean fingido con cabeceras. Lo que lleva «x ^ y» solo tipa si la cabecera trae `POT` o
    es Mathlib entera; lo que lleva «Dirigido Inclusion» no tipa nunca. La orden de los módulos
    contesta `POT` y `REAL`; la de los que faltan, los pedidos que la cabecera no trae."""

    def __init__(self, orden_rota=False, responde=(POT, REAL), rompe_con_pot=False, tarda=False):
        self.envs, self.pedidos, self.orden_rota, self.responde = {}, [], orden_rota, responde
        self.rompe_con_pot, self.tarda = rompe_con_pot, tarda

    def comando(self, texto, env=None):
        self.pedidos.append((texto, env))
        if texto.startswith("import "):
            mods = [l.split(" ", 1)[1] for l in texto.splitlines()]
            nuevo = ENTERA if mods == ["Mathlib"] else 200 + len(self.envs)
            self.envs[nuevo] = set(mods)
            return Respuesta(clase="progresa", env=nuevo)
        ok = Respuesta(clase="progresa", env=env)
        if texto.startswith("example : (2 : ℤ)"):
            return ok
        mods = self.envs.get(env, set())
        entera = env == ENTERA or "Mathlib" in mods
        if "moduleNames.contains" in texto:
            return Respuesta(clase="progresa", env=env, mensajes=[
                {"severity": "information", "data": "%s %s" % (D.MARCA_CABECERA, m)}
                for m in re.findall(r"`(Mathlib\.[\w.]+)", texto) if m not in mods])
        if "getUsedConstants" in texto:
            marcas = [{"severity": "information", "data": "%s %s" % (D.MARCA_CABECERA, m)}
                      for m in self.responde]
            if self.orden_rota:             # escribió algo y luego falló: no vale nada de ello
                return Respuesta(clase="error", mensajes=marcas[:1] + [
                    {"severity": "error", "data": "unknown constant 'Lean.Syntax.topDown'"}])
            return Respuesta(clase="progresa", env=env, mensajes=marcas)
        if ": False :=" in texto or "plausible" in texto or "push_neg" in texto:
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": "failed"}])
        if "Dirigido Inclusion" in texto:
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                "Function expected at Dirigido but this term has type Prop")}])
        if self.rompe_con_pot and "theorem _nle_base " in texto and POT in mods:
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                "unexpected token '∑'; expected term")}])
        if self.tarda and entera:
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                "TIMEOUT tras 600 s")}])
        if "x ^ y" in texto and not entera and POT not in mods:
            return Respuesta(clase="error", mensajes=[{"severity": "error", "data": _FALTA}])
        if texto.rstrip().endswith(":= by sorry"):
            return Respuesta(clase="progresa", env=env, mensajes=[
                {"severity": "warning", "data": "declaration uses `sorry`"}])
        return ok

    def importados(self):
        return [t for t, _e in self.pedidos if t.startswith("import ")]


def _prueba(pasos=(("p1", "afirma", "x ^ y ≤ 2"),), hips=(), conclusion="0 ≤ 1",
            variables=(("x", "ℝ"), ("y", "ℝ"))):
    """(lectura, formalización): `pasos` = [(id, clase, proposición[, lo que usa])]."""
    from nucleo.revisor.formal import leer_respuesta as lf
    from nucleo.revisor.lectura import leer_respuesta as ll
    lect = ll(json.dumps({
        "enunciado": {"hipotesis": [{"id": i, "dice": p} for i, p in hips], "conclusion": "fin"},
        "pasos": [{"id": x[0], "clase": x[1], "afirma": x[2], "usa": list(x[3:4] and x[3])}
                  for x in pasos]}))
    f = lf(json.dumps({
        "variables": [{"nombre": n, "tipo": t} for n, t in variables],
        "hipotesis": [{"id": i, "prop": p} for i, p in hips], "conclusion": conclusion,
        "pasos": [{"id": x[0], "prop": x[2]} for x in pasos]}), lect)
    return lect, f


def _recortada(s):
    return s.comando("\n".join("import " + m for m in D.MODULOS_BASE)).env


class TestLaOrden:

    def test_el_texto_va_como_cadena_de_lean(self):
        assert D._cadena_lean('a "b" \\ c\nd') == '"a \\"b\\" \\\\ c\\nd"'
        o = D.orden_de_modulos("paso_p1_tipa", 'theorem a : "x" = "x" := by\n  rfl')
        assert "env.find? `«paso_p1_tipa»" in o
        assert '"theorem a : \\"x\\" = \\"x\\" := by\\n  rfl"' in o
        assert "getUsedConstants" in o and "topDown" in o, "las constantes y la notación"

    def test_los_que_faltan_van_como_nombres(self):
        o = D.orden_de_los_que_faltan([POT, REAL])
        assert "[`%s, `%s]" % (POT, REAL) in o and "moduleNames.contains" in o


class TestModulosQuePideLean:

    def test_se_pide_solo_lo_que_la_cabecera_no_tiene(self):
        s = SesionDeModulos()
        lect, f = _prueba()
        nuevos, ni_asi, _seg = D.modulos_que_pide_lean(s, _recortada(s), list(D.MODULOS_BASE),
                                                       [D._decl_de_tipado(lect, f, "p1")])
        assert (nuevos, ni_asi) == ([POT], {}), "Data.Real.Basic ya está en la cabecera"

    def test_lo_que_ni_con_mathlib_tipa_no_es_un_modulo_que_falte(self):
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "Dirigido Inclusion x"),))
        nuevos, ni_asi, _seg = D.modulos_que_pide_lean(s, _recortada(s), list(D.MODULOS_BASE),
                                                       [D._decl_de_tipado(lect, f, "p1")])
        assert nuevos == [] and list(ni_asi) == ["paso_p1_tipa"]
        assert "Function expected" in ni_asi["paso_p1_tipa"]

    def test_si_falla_nuestra_orden_no_se_dice_nada(self):
        """Un fallo nuestro no puede acabar en «ni con Mathlib entera»: eso culparía a la
        escritura del paso."""
        s = SesionDeModulos(orden_rota=True)
        lect, f = _prueba()
        assert D.modulos_que_pide_lean(s, _recortada(s), list(D.MODULOS_BASE),
                                       [D._decl_de_tipado(lect, f, "p1")])[:2] == ([], {})

    def test_mathlib_entera_se_carga_una_vez_por_sesion(self):
        s = SesionDeModulos()
        lect, f = _prueba()
        env = _recortada(s)
        for _ in range(2):
            D.modulos_que_pide_lean(s, env, list(D.MODULOS_BASE), [D._decl_de_tipado(lect, f, "p1")])
        assert s.importados().count("import Mathlib") == 1


class TestCompletarCabecera:

    def test_lo_que_no_tipaba_por_un_modulo_tipa_y_se_dice(self):
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ^ y ≤ 2"), ("p2", "afirma", "x ≤ x")))
        env = _recortada(s)
        f.no_tipan = ["p1"]
        f.avisos.append("No se pudo escribir en Lean lo que dice p1: se deja fuera …")
        env2, modulos, _seg = D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f)
        assert env2 != env and modulos == list(D.MODULOS_BASE) + [POT]
        assert f.no_tipan == [] and f.objetos_fuera == []
        assert not [a for a in f.avisos if a.startswith("No se pudo escribir en Lean lo que dice")]
        aviso = [a for a in f.avisos if "Mathlib entera" in a]
        assert len(aviso) == 1 and "lo que dice p1" in aviso[0] and POT in aviso[0]
        assert "Fallo nuestro, no de la prueba" in aviso[0]

    def test_tambien_la_conclusion(self):
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ≤ x"),), conclusion="x ^ y ≤ 2")
        env2, modulos, _seg = D.completar_cabecera(s, _recortada(s), list(D.MODULOS_BASE), lect, f)
        assert POT in modulos and "lo que dice la conclusión" in f.avisos[-1]

    def test_lo_que_ni_asi_tipa_se_dice_y_no_cambia_la_cabecera(self):
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "Dirigido Inclusion x"),))
        env = _recortada(s)
        f.no_tipan = ["p1"]
        env2, modulos, _seg = D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f)
        assert env2 == env and modulos == list(D.MODULOS_BASE) and f.no_tipan == ["p1"]
        assert ("Ni con Mathlib entera se pudo escribir en Lean lo que dice p1: no es un módulo "
                "que faltara, sino cómo se escribió en Lean") in f.avisos[-1]

    def test_si_el_modulo_no_lo_arregla_la_cabecera_no_cambia(self):
        s = SesionDeModulos(responde=("Mathlib.Data.Complex.Basic",))
        lect, f = _prueba()
        env = _recortada(s)
        f.no_tipan = ["p1"]
        env2, modulos, _seg = D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f)
        assert (env2, modulos, f.no_tipan) == (env, list(D.MODULOS_BASE), ["p1"])
        assert not [a for a in f.avisos if "Mathlib entera" in a]

    def test_en_la_revision_entera(self):
        """El enganche en `texto._revisar_con_lean`: la pasada previa se repite con la cabecera
        nueva, el paso se decide y el fichero final lleva el módulo."""
        from nucleo.revisor import texto as T

        class Cliente:
            codigo = ""

            async def check_code(self, codigo, **k):
                Cliente.codigo = codigo
                return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={})

        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ^ y ≤ 2"),), conclusion="x ^ y ≤ 2")
        rev = asyncio.run(T.revisar_texto(SimpleNamespace(), "x ^ y ≤ 2", "t", lectura=lect,
                                          formal=f, cliente=Cliente(), sesion=s, grabar=False,
                                          enlazar=False))
        assert POT in rev.modulos and ("import " + POT) in Cliente.codigo
        assert rev.decisiones["p1"]["estado"] != "no_formalizado"
        assert rev.decisiones["pegamento"]["estado"] != "no_formalizado"
        assert rev.formal["no_tipan"] == []
        assert not hasattr(s, "_nle_mathlib_entera"), "el proceso de Mathlib entera, cerrado"

    def test_si_todo_tipa_no_se_carga_mathlib(self):
        """Cargar Mathlib entera cuesta más de un minuto en el disco USB: solo si hace falta."""
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ≤ x"),))
        env = _recortada(s)
        assert D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f) == (
            env, list(D.MODULOS_BASE), 0.0)
        assert "import Mathlib" not in s.importados()


class _Proceso:
    def __init__(self, nombre):
        self.nombre, self.pid = nombre, 0


class SesionDeVerdad(SesionDeModulos):
    """Como una SesionLean: tiene su proceso `p` y se cierra."""

    def __init__(self, nombre="vieja", **k):
        super().__init__(**k)
        self.p, self.env, self.cerradas = _Proceso(nombre), None, 0

    def cerrar(self):
        self.cerradas += 1
        self.p = None


class TestProcesos:
    """Lean proyecta Mathlib desde el disco la primera vez que un proceso la importa; la segunda
    la copia a su memoria: volver a abrir la cabecera en el mismo REPL lo subía de 0,22 a 3,11 GB,
    e `import Mathlib` detrás, a más de 5 GB en 4 s (medido el 20-12-2026)."""

    def _con_procesos(self, monkeypatch):
        s, nueva, matados = SesionDeVerdad("vieja"), SesionDeVerdad("nueva"), []
        monkeypatch.setattr(D, "_proceso_nuevo",
                            lambda ses: nueva if getattr(ses, "_nle_importado", False) else None)
        monkeypatch.setattr(D, "_matar", lambda pr: matados.append(pr.nombre))
        return s, nueva, matados

    def test_una_cabecera_nueva_va_en_un_proceso_nuevo(self, monkeypatch):
        s, nueva, matados = self._con_procesos(monkeypatch)
        assert D.abrir_cabecera(s, list(D.MODULOS_BASE))[0] is not None
        assert s.p.nombre == "vieja" and not matados, "la primera, en el mismo proceso"
        env2, _m = D.abrir_cabecera(s, list(D.MODULOS_BASE) + [POT])
        assert env2 is not None and s.p.nombre == "nueva" and matados == ["vieja"]
        assert [x for x, _e in nueva.pedidos if x.startswith("import ")]

    def test_si_no_sirve_el_proceso_de_antes_sigue(self, monkeypatch):
        s, nueva, matados = self._con_procesos(monkeypatch)
        env, _m = D.abrir_cabecera(s, list(D.MODULOS_BASE))
        env2, motivo = D.abrir_cabecera(s, list(D.MODULOS_BASE) + [POT],
                                        aceptar=lambda donde, e: False)
        assert env2 is None and "tampoco tipa" in motivo
        assert s.p.nombre == "vieja" and nueva.cerradas == 1 and not matados

    def test_mathlib_entera_va_aparte_y_se_cierra(self, monkeypatch):
        s, aparte = SesionDeVerdad("principal"), SesionDeVerdad("aparte")
        monkeypatch.setattr(D, "_abrir_aparte", lambda ses: aparte)
        lect, f = _prueba()
        env = _recortada(s)
        f.no_tipan = ["p1"]
        env2, modulos, _seg = D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f)
        assert POT in modulos
        assert "import Mathlib" in aparte.importados() and "import Mathlib" not in s.importados()
        assert aparte.cerradas == 1 and not hasattr(s, "_nle_mathlib_entera")


class Proceso(SesionDeModulos):
    """Un REPL fingido: cada proceso numera sus entornos desde 0, como el de verdad."""

    def comando(self, texto, env=None):
        if texto.startswith("import "):
            self.pedidos.append((texto, env))
            nuevo = len(self.envs)
            self.envs[nuevo] = {l.split(" ", 1)[1] for l in texto.splitlines()}
            return Respuesta(clase="progresa", env=nuevo)
        return super().comando(texto, env)


class SesionPorProcesos:
    """Como una SesionLean: habla con su proceso `p`, que cambia cuando se adopta otro."""

    def __init__(self, **k):
        self.p, self.env, self.k = Proceso(**k), None, k

    def comando(self, texto, env=None):
        return self.p.comando(texto, env)

    def cerrar(self):
        self.p = None


class TestLosRevisores:
    """Lo que encontraron los dos revisores adversariales en lo del 20-12-2026."""

    def _por_procesos(self, monkeypatch, **k):
        monkeypatch.setattr(D, "_proceso_nuevo", lambda s: SesionPorProcesos(**k)
                            if getattr(s, "_nle_importado", False) else None)
        monkeypatch.setattr(D, "_abrir_aparte", lambda s: SesionPorProcesos(**k))
        monkeypatch.setattr(D, "_matar", lambda p: None)
        return SesionPorProcesos(**k)

    def test_la_pasada_previa_se_repite_en_el_proceso_nuevo(self, monkeypatch):
        """G1: el proceso nuevo numera desde 0 y `env2 != env` no se cumplía: p2, que no tipa ni con
        Mathlib entera, volvía al contexto de p3, y p3 caía con él."""
        from nucleo.revisor import texto as T

        class Cliente:
            async def check_code(self, codigo, **k):
                return SimpleNamespace(auditoria_completa=True, constantes={}, axiomas={})

        s = self._por_procesos(monkeypatch)
        lect, f = _prueba(pasos=(("p1", "afirma", "x ^ y ≤ 2"),
                                 ("p2", "afirma", "Dirigido Inclusion x"),
                                 ("p3", "afirma", "x ≤ x", ["p2"])))
        rev = asyncio.run(T.revisar_texto(SimpleNamespace(), "t", "t", lectura=lect, formal=f,
                                          cliente=Cliente(), sesion=s, grabar=False,
                                          enlazar=False))
        assert POT in rev.modulos and rev.formal["no_tipan"] == ["p2"]
        assert rev.decisiones["p1"]["estado"] != "no_formalizado"
        assert rev.decisiones["p3"]["estado"] != "no_formalizado", "p2 ya no está en su contexto"
        assert any(a.startswith("No se pudo escribir en Lean lo que dice p2")
                   for a in rev.formal["avisos"])

    def test_si_la_base_se_rompe_con_la_cabecera_nueva_no_se_cambia(self):
        """G8: un módulo nuevo que rompe la base no se acepta."""
        s = SesionDeModulos(rompe_con_pot=True)
        lect, f = _prueba()
        env = _recortada(s)
        f.no_tipan = ["p1"]
        env2, modulos, _seg = D.completar_cabecera(s, env, list(D.MODULOS_BASE), lect, f)
        assert (env2, modulos, f.no_tipan) == (env, list(D.MODULOS_BASE), ["p1"])

    def test_un_fallo_de_mathlib_entera_no_tumba_la_revision(self, monkeypatch):
        """G7: el proceso aparte murió: no hay módulos ni avisos, y nada sube."""
        class Muerta:
            viva = True

            def comando(self, texto, env=None):
                raise RuntimeError("la sesión no está abierta")

            def cerrar(self):
                pass

        s = SesionDeModulos()
        monkeypatch.setattr(D, "_abrir_aparte", lambda ses: Muerta())
        lect, f = _prueba()
        assert D.modulos_que_pide_lean(s, _recortada(s), list(D.MODULOS_BASE),
                                       [D._decl_de_tipado(lect, f, "p1")])[:2] == ([], {})
        assert not hasattr(s, "_nle_mathlib_entera")

    def test_un_fallo_nuestro_no_se_dice_como_cosa_de_la_escritura(self):
        """G7b: un TIMEOUT con Mathlib entera no es «cómo se escribió en Lean»."""
        s = SesionDeModulos(tarda=True)
        lect, f = _prueba()
        assert D.modulos_que_pide_lean(s, _recortada(s), list(D.MODULOS_BASE),
                                       [D._decl_de_tipado(lect, f, "p1")])[:2] == ([], {})

    def test_mathlib_entera_se_cierra_aunque_no_haya_nada_que_preguntar(self):
        """G7: la abrió la base (`reparar_cabecera`) y luego todo tipaba."""
        s = SesionDeVerdad("principal")
        aparte = SesionDeVerdad("aparte")
        s._nle_mathlib_entera = (aparte, 0, "", 1.0)
        lect, f = _prueba(pasos=(("p1", "afirma", "x ≤ x"),))
        D.completar_cabecera(s, _recortada(s), list(D.MODULOS_BASE), lect, f)
        assert aparte.cerradas == 1 and not hasattr(s, "_nle_mathlib_entera")

    def test_los_modulos_mas_pedidos_primero(self, monkeypatch):
        """G9: con el tope, se queda el que piden más piezas, no el primero por orden alfabético."""
        A, B = "Mathlib.Algebra.Order.Floor.Defs", "Mathlib.Data.Set.Card"

        class Pide(SesionDeModulos):
            def comando(self, texto, env=None):
                if "getUsedConstants" in texto:
                    mods = (A, B) if "«paso_p1_tipa»" in texto else (B,)   # por el nombre: el
                    # contexto de p2 lleva la proposición de p1
                    return Respuesta(clase="progresa", env=env, mensajes=[
                        {"severity": "information", "data": "%s %s" % (D.MARCA_CABECERA, m)}
                        for m in mods])
                return super().comando(texto, env)

        monkeypatch.setattr(D, "MAX_MODULOS_PEDIDOS", 1)
        s = Pide()
        lect, f = _prueba(pasos=(("p1", "afirma", "uno x"), ("p2", "afirma", "dos x")))
        nuevos, _ni, _seg = D.modulos_que_pide_lean(
            s, _recortada(s), list(D.MODULOS_BASE),
            [D._decl_de_tipado(lect, f, "p1"), D._decl_de_tipado(lect, f, "p2")])
        assert nuevos == [B]


class TestLaBase:

    def test_antes_de_dejar_fuera_una_pieza_se_pregunta_a_lean(self):
        """Una hipótesis con `x ^ y` real: antes se dejaba fuera de la base, y ningún paso podía
        usarla ni salir «no se sigue»."""
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ≤ x"),), hips=(("h1", "x ^ y ≤ 2"),))
        env, modulos, motivo = D.reparar_cabecera(s, list(D.MODULOS_BASE), f)
        assert env is not None and not motivo
        assert POT in modulos and f.fuera_de_la_base == []
        assert [h for h, _p in f.hipotesis] == ["h1"]
        assert any("una pieza del enunciado (h1)" in a for a in f.avisos)

    def test_si_ni_asi_tipa_se_deja_fuera_como_antes(self):
        s = SesionDeModulos()
        lect, f = _prueba(pasos=(("p1", "afirma", "x ≤ x"),),
                          hips=(("h1", "Dirigido Inclusion x"),))
        env, modulos, motivo = D.reparar_cabecera(s, list(D.MODULOS_BASE), f)
        assert env is not None and POT not in modulos
        assert [b[1] for b in f.fuera_de_la_base] == ["h1"]


class TestCierresADeshora:

    def _lo_de(self, s, limite):
        lect, f = _prueba(pasos=(("p1", "afirma", "x = 1"),), hips=(("h1", "x = 1"),),
                          conclusion="x = 1", variables=(("x", "ℤ"),))
        return D.decidir(s, 1, lect, f, limite=limite)

    def test_el_pegamento_se_prueba_con_las_rapidas_aunque_se_acabara_el_plazo(self):
        dd = self._lo_de(SesionFingida(cierra={("pegamento", "tauto")}), time.time() - 1)
        assert dd["p1"].estado == "no_se_miro", "los pasos siguen sin mirar"
        assert (dd["pegamento"].estado, dd["pegamento"].tactica) == ("se_sigue", "tauto")
        assert "se probó igual con las tácticas rápidas, y cerró" in dd["pegamento"].nota

    def test_si_no_cierra_queda_sin_mirar_y_no_se_dice_que_no_se_siga(self):
        s = SesionFingida()
        dd = self._lo_de(s, time.time() - 1)
        assert dd["pegamento"].estado == "no_se_miro" and not dd["pegamento"].declaracion
        assert "solo con las tácticas rápidas" in dd["pegamento"].nota
        assert "no dice que no se siga" in dd["pegamento"].nota
        assert not [x for x in s.pedidos if "plausible" in x or "push_neg" in x], "sin refutar"

    def test_las_arriesgadas_no_se_prueban_a_deshora(self):
        dd = self._lo_de(SesionFingida(cierra={("pegamento", "simp_all")}), time.time() - 1)
        assert dd["pegamento"].estado == "no_se_miro"

    def test_a_deshora_un_solo_intento_aunque_caiga(self):
        """G10: si el `first` cae por una excepción de ejecución, no se prueban una tras otra."""
        class Cae(SesionFingida):
            def comando(self, texto, env=None):
                if "theorem pegamento " in texto and "first\n" in texto:
                    self.pedidos.append(texto)
                    return Respuesta(clase="error", mensajes=[{"severity": "error", "data": (
                        "maximum recursion depth has been reached")}])
                return super().comando(texto, env)

        s = Cae()
        dd = self._lo_de(s, time.time() - 1)
        assert dd["pegamento"].estado == "no_se_miro"
        assert len([x for x in s.pedidos if "theorem pegamento " in x]) == 2, "sorry y un first"

    def test_pasado_el_margen_ya_no_se_prueba(self):
        s = SesionFingida(cierra={("pegamento", "tauto")})
        dd = self._lo_de(s, time.time() - D.GRACIA_PARA_LOS_CIERRES - 5)
        assert dd["pegamento"].estado == "no_se_miro"
        assert "no se llegó a mirar" in dd["pegamento"].nota
        assert not [x for x in s.pedidos if "theorem pegamento " in x]
