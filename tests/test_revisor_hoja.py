# -*- coding: utf-8 -*-
"""Las definiciones del documento en Lean y las pruebas que escribe el modelo (28-12-2026).

Lo que se fija aquí, sin Lean y sin modelo (los dos, de mentira):

  · `hoja.py`: la hoja se parte en declaraciones; la que Lean no acepta queda fuera y no arrastra
    a las de detrás; lo vedado no llega ni a Lean; Mathlib se carga una vez por sesión;
  · `probar.py`: el modelo entrega el cuerpo y NUNCA el enunciado; `sorry` no cuenta; una prueba
    que también demuestra `False` es «vacuo», no «se sigue»; «IMPOSIBLE» es su opinión;
  · la revisión entera: sin hechos del sistema, con las definiciones en el fichero que certifica;
  · lo que ve la persona: cada definición al lado de su frase, y quién escribió cada prueba.
"""
import asyncio
import hashlib
import json
import os
import re
import shutil
from types import SimpleNamespace

import pytest

from nucleo.lean.sesion import Respuesta, _ruta_repl
from tests.test_revisor_texto import TEXTO_B, _b


def _corre(corrutina):
    return asyncio.run(corrutina)


class Modelo:
    """Da las respuestas en orden y guarda lo que se le pidió."""

    def __init__(self, *respuestas):
        self.respuestas, self.pedidos = list(respuestas), []

    async def generate(self, prompt, system="", **k):
        self.pedidos.append(prompt)
        r = self.respuestas.pop(0)
        if isinstance(r, Exception):
            raise r
        return r if isinstance(r, SimpleNamespace) else SimpleNamespace(content=r)


#: el modelo agotó su tope pensando y no escribió nada (2 de las 104 llamadas del piloto)
CORTADA = SimpleNamespace(content="", stop_reason="max_tokens")


def _nucleo(*respuestas):
    return SimpleNamespace(_initialized=True, _llm=Modelo(*respuestas))


class Lean:
    """Una sesión que contesta por reglas: lo que contiene un texto de `mal` da ese error; una
    declaración cuyo nombre está en `cierra` compila; lo demás depende de lo que sea."""

    def __init__(self, mal=None, cierra=(), vacias=(), absurdas=(), constantes=None):
        self.mal, self.cierra = dict(mal or {}), set(cierra)
        self.vacias, self.absurdas = set(vacias), set(absurdas)
        self.constantes = dict(constantes or {})
        self.pedidos, self.abiertas, self.p, self.env = [], 0, None, None

    @property
    def viva(self):
        return self.p is not None

    def abrir(self):
        self.abiertas += 1
        self.p = object()
        return self

    def cerrar(self):
        self.p = None

    def comando(self, texto, env=None):
        self.pedidos.append((texto, env))
        bien = Respuesta(clase="progresa", env=len(self.pedidos))
        no = Respuesta(clase="error", mensajes=[{"severity": "error", "data": "no",
                                                 "pos": {"line": 1}}])
        for trozo, error in self.mal.items():
            if trozo in texto:
                return Respuesta(clase="error", mensajes=[{"severity": "error", "data": error,
                                                           "pos": {"line": 2}}])
        if texto.startswith("#eval"):           # las constantes de una declaración
            n = re.search(r"de `(\S+) ", texto)
            return Respuesta(clase="progresa", env=1, mensajes=[
                {"severity": "information",
                 "data": "NLE-CONST [%s]" % self.constantes.get(n and n.group(1), "")}])
        if "_nle_vacia" in texto:
            return bien if any(v in texto for v in self.vacias) else no
        m = re.search(r"theorem (\w+)", texto)
        if not m or m.group(1).startswith("_nle") or m.group(1).endswith("_tipa") \
                or ":= by sorry" in texto:
            return bien                     # definiciones, la base y la pasada previa
        if m.group(1).endswith("_nada"):        # `absurdas`: un nombre, o (nombre, su prueba)
            n = m.group(1)[:-len("_nada")]
            return bien if n in self.absurdas or any(
                a[0] == n and a[1] in texto for a in self.absurdas
                if isinstance(a, tuple)) else no
        return bien if any(m.group(1) == n and t in texto for n, t in self.cierra) else no


DOS = """/-- Un conjunto es *gordo* si tiene más de un punto. -/
def Gordo {X : Type} (s : Set X) : Prop := ∃ x ∈ s, ∃ y ∈ s, x ≠ y

/-- Un conjunto es *flaco* si no es gordo. -/
def Flaco {X : Type} (s : Set X) : Prop := ¬ Gordo s"""


def _hoja(codigo=DOS, **k):
    from nucleo.revisor.hoja import Hoja, partir_hoja
    return Hoja(trozos=partir_hoja(codigo)[0], **k)


# ═══════════════════════════════════════════════════════════════════════════
# LA HOJA
# ═══════════════════════════════════════════════════════════════════════════
class TestPartirLaHoja:

    def test_cada_declaracion_con_su_comentario(self):
        from nucleo.revisor.hoja import frase_de, nombre_de, partir_hoja, sin_comentario
        trozos, sin = partir_hoja(DOS + "\n\n-- SIN DEFINIR: Raro: Mathlib no lo tiene")
        assert [nombre_de(t) for t in trozos] == ["Gordo", "Flaco"]
        assert frase_de(trozos[1]) == "Un conjunto es *flaco* si no es gordo."
        assert sin_comentario(trozos[1]).startswith("def Flaco")
        assert sin == ["-- SIN DEFINIR: Raro: Mathlib no lo tiene"]

    def test_un_sin_definir_en_varias_lineas_no_se_pega_a_la_definicion(self):
        """En un PDF, la última definición traía detrás la explicación de otra que no lo era."""
        from nucleo.revisor.hoja import (lo_que_no_se_definio, partir_hoja, sin_comentario)
        trozos, sin = partir_hoja(DOS + "\n-- SIN DEFINIR: Raro: hace falta un producto\n"
                                        "-- infinito que Mathlib no fija.\n-- SIN DEFINIR: Otro: no sé.")
        assert trozos[1].endswith("¬ Gordo s")
        assert lo_que_no_se_definio(sin) == [
            "Raro: hace falta un producto infinito que Mathlib no fija", "Otro: no sé"]
        # y un comentario suelto detrás tampoco se enseña como si fuera la definición
        assert sin_comentario("/-- a -/\ndef A : ℕ := 0 -- cero\n-- suelto\n  -- otro") == (
            "def A : ℕ := 0 -- cero")

    @pytest.mark.parametrize("codigo, nombres", [
        ("/-- a -/ def A : Prop := True\n/-- b -/ def B : Prop := True", ["A", "B"]),
        ("/-- a\nen dos líneas -/\nstructure A where\n  x : ℕ\n\n  y : ℕ\n\ndef B : ℕ := 1",
         ["A", "B"]),
        ("/-- suelto, sin nada detrás -/\n\n/-- a -/\nabbrev A := ℕ", ["A"]),
        ("/-- a\nb -/ def A : ℕ := 0\nnoncomputable def B : ℕ := 1", ["A", "B"]),
        ("/-- habla de un\ndef que no lo es -/\ndef A : ℕ := 0", ["A"]),
        ("", []),
    ])
    def test_escritas_de_otras_formas(self, codigo, nombres):
        from nucleo.revisor.hoja import nombre_de, partir_hoja
        assert [nombre_de(t) for t in partir_hoja(codigo)[0]] == nombres

    def test_del_bloque_de_codigo_la_valla_mas_larga(self):
        from nucleo.revisor.hoja import bloque_de_codigo
        assert bloque_de_codigo("Aquí va:\n```lean\ndef A := 1\n```\ny ```\nx\n```") == "def A := 1"
        assert bloque_de_codigo("def A := 1") == "def A := 1"


class TestCompilarLaHoja:

    def test_la_que_no_vale_no_arrastra_a_las_de_detras(self):
        from nucleo.revisor.hoja import compilar, nombre_de
        s = Lean(mal={"def Mala": "unknown identifier"}).abrir()
        codigo = "def Uno : ℕ := 1\n\ndef Mala : ℕ := zz\n\ndef Dos : ℕ := 2"
        h, env = compilar(s, 40, codigo)
        assert [nombre_de(t) for t in h.trozos] == ["Uno", "Dos"]
        assert [(nombre_de(t), e) for t, e in h.fuera] == [
            ("Mala", "línea 2: unknown identifier")]
        # «Dos» se compila sobre «Uno», no sobre el entorno que dejó la que falló
        assert [e for _t, e in s.pedidos] == [40, 1, 1] and env == 3

    @pytest.mark.parametrize("mala", [
        "axiom hecho : False", "def A : ℕ := sorry", "notation \"π\" => 3",
        "instance : Inhabited ℕ := ⟨0⟩\nopaque x : ℕ", "#eval 1\ndef A : ℕ := 1",
        "instance : LT ℕ := ⟨fun _ _ => True⟩", "@[instance] def orden : LT ℕ := ⟨fun _ _ => True⟩",
        "def A : ℕ := by run_tac pure ()\n                exact 1", "def A : ℕ := by_elab do return x",
        "def s := \"--\" run_cmd pure ()", "@[command_elab foo] def A := 1"])
    def test_lo_vedado_no_llega_a_lean(self, mala):
        from nucleo.revisor.hoja import compilar
        s = Lean().abrir()
        h, _env = compilar(s, 0, mala)
        assert h.trozos == [] and s.pedidos == []

    def test_en_el_comentario_si_se_puede_decir_axioma(self):
        from nucleo.revisor.hoja import compilar
        h, _ = compilar(Lean().abrir(), 0, "/-- El axiom de elección, notation -/\ndef A : ℕ := 1")
        assert len(h.trozos) == 1 and h.fuera == []

    @pytest.mark.parametrize("nombre", ["paso_p1", "pegamento", "enunciado", "_nle_base"])
    def test_ni_un_nombre_de_los_del_revisor(self, nombre):
        """Una definición que se llamara `paso_p1` pasaría por un paso de la prueba."""
        from nucleo.revisor.hoja import compilar
        h, _ = compilar(Lean().abrir(), 0, "def %s : ℕ := 1" % nombre)
        assert h.trozos == [] and "lo usa el revisor" in h.fuera[0][1]


class TestEscribirLaHoja:

    def test_lo_que_lean_no_acepta_vuelve_al_modelo_con_su_error(self):
        from nucleo.revisor.hoja import escribir
        n = _nucleo("```lean\ndef Mala : ℕ := zz\n```", "```lean\n%s\n```" % DOS)
        h, _env = _corre(escribir(n, Lean(mal={"zz": "Unknown identifier `zz`"}).abrir(), 0, "doc"))
        assert len(h.trozos) == 2 and h.rondas == 1 and h.fuera == []
        assert "Unknown identifier `zz`" in n._llm.pedidos[1] and "doc" in n._llm.pedidos[0]

    @pytest.mark.parametrize("fallo", [CORTADA, RuntimeError("sin red")])
    def test_si_el_arreglo_falla_se_queda_la_primera_version(self, fallo):
        """Ya está pagada y compilada: no se pierde por no poder mejorarla."""
        from nucleo.revisor.hoja import pedir
        n = _nucleo("/-- a -/\ndef A (n : ℕ) : ℕ := n\n\n/-- b -/\ndef B : ℕ := zz", fallo)
        h = _corre(pedir(n, "un documento", Lean(mal={"zz": "Unknown identifier `zz`"}).abrir()))
        assert not h.error and "def A" in h.codigo() and len(h.fuera) == 1
        assert len(n._llm.pedidos) == 2

    def test_un_arreglo_peor_no_pisa_lo_que_ya_valia(self):
        from nucleo.revisor.hoja import escribir, nombre_de
        buena = "def Uno : ℕ := 1\n\ndef Mala : ℕ := zz"
        n = _nucleo(buena, "def Otra : ℕ := zz", "def Otra : ℕ := zz")
        h, _env = _corre(escribir(n, Lean(mal={"zz": "no"}).abrir(), 0, "doc"))
        assert [nombre_de(t) for t in h.trozos] == ["Uno"] and len(n._llm.pedidos) == 3

    def test_pedirla_no_lanza_y_dice_que_fallo(self):
        from nucleo.revisor.hoja import pedir
        h = _corre(pedir(_nucleo(RuntimeError("sin red")), "un documento", Lean().abrir()))
        assert "sin red" in h.error and h.trozos == []

    def test_la_frase_que_no_esta_en_el_documento_se_avisa(self):
        from nucleo.revisor.hoja import FRASE_AJENA, pedir
        texto = "Un conjunto es gordo si tiene más de un punto. Lo demás no se define aquí."
        h = _corre(pedir(_nucleo(DOS), texto, Lean().abrir()))
        por = {d["nombre"]: d["avisos"] for d in h.definiciones()}
        assert por == {"Gordo": [], "Flaco": [FRASE_AJENA]}

    def test_una_condicion_que_se_cumple_siempre_se_avisa(self):
        from nucleo.revisor.hoja import pedir
        h = _corre(pedir(_nucleo("/-- a -/\ndef A (n : ℕ) : Prop := n = n\n\n/-- b -/\n"
                                 "def B (n : ℕ) : Prop := n = 1"), "x",
                         Lean(vacias={"(n = n)"}).abrir()))
        assert "se cumple siempre" in h.avisos["A"][0] and "B" not in h.avisos

    def test_los_convenios_de_lean_se_avisan(self):
        """0 − 1 = 0 en ℕ: la definición compila y no dice lo que parece."""
        from nucleo.revisor.hoja import pedir
        from nucleo.revisor.presentar import avisos_de_definicion
        h = _corre(pedir(_nucleo("/-- a -/\ndef A (n : ℕ) : ℕ := n - 1"), "x",
                         Lean(constantes={"A": "HSub.hSub, instSubNat"}).abrir()))
        assert h.convenios == {"A": ["resta truncada"]}
        assert "0 − 1 = 0" in " ".join(avisos_de_definicion(h.definiciones()[0]))

    def test_la_que_usa_a_otra_arrastra_sus_convenios(self):
        """`B` no resta, pero nombra a `A`, que sí: un paso que hable de `B` depende igual."""
        from nucleo.revisor.hoja import pedir
        h = _corre(pedir(_nucleo("/-- a -/\ndef A (n : ℕ) : ℕ := n - 1\n\n/-- b -/\n"
                                 "def B (n : ℕ) : ℕ := A n\n\n/-- c -/\ndef C (n : ℕ) : ℕ := B n"),
                         "x", Lean(constantes={"A": "HSub.hSub, instSubNat", "B": "A",
                                               "C": "B"}).abrir()))
        assert h.convenios == {"A": ["resta truncada"]}
        assert h.hereda == {"B": ["resta truncada"], "C": ["resta truncada"]}

    def test_del_documento_se_lee_el_cuerpo_sin_la_bibliografia(self):
        from nucleo.revisor.hoja import del_documento
        t = "\\usepackage{x}\\begin{document}Cuerpo\\begin{thebibliography}{9}Citas"
        assert del_documento(t) == "\\begin{document}Cuerpo"


class TestUnaVezPorSesionYPorDocumento:

    def test_mathlib_y_las_definiciones_se_cargan_una_vez(self):
        """Medido el 28-12-2026: la segunda carga en el mismo proceso gasta más de 5 GB."""
        from nucleo.revisor.hoja import cargar
        s, h = Lean().abrir(), _hoja()
        envs = [cargar(s, h) for _ in range(3)]
        assert len(set(envs)) == 1
        assert sum(t.startswith("import ") for t, _e in s.pedidos) == 1
        assert sum("def Gordo" in t for t, _e in s.pedidos) == 1

    def test_otras_definiciones_van_sobre_la_misma_mathlib(self):
        from nucleo.revisor.hoja import cargar
        s = Lean().abrir()
        a, b = cargar(s, _hoja()), cargar(s, _hoja("def Otra : ℕ := 1"))
        assert a != b and sum(t.startswith("import ") for t, _e in s.pedidos) == 1

    def test_si_el_proceso_murio_se_vuelve_a_cargar(self):
        from nucleo.revisor.hoja import cargar
        s = Lean().abrir()
        cargar(s, _hoja())
        s.p = None
        cargar(s, _hoja())
        assert s.abiertas == 2 and sum(t.startswith("import ") for t, _e in s.pedidos) == 2

    def test_guardada_no_se_paga_otra_vez(self, tmp_path, monkeypatch):
        from nucleo.revisor import hoja as H
        ruta = tmp_path / "hojas.jsonl"
        monkeypatch.setattr(H, "_ruta", lambda: str(ruta))
        assert H.guardada("un  documento") == ("", None)
        H.guardar(_hoja(gasto={"llamadas": 1}), "un  documento", "d.tex")
        H.guardar(H.Hoja(error="se cortó"), "otro", "d.tex")
        with ruta.open("a", encoding="utf-8") as fh:
            fh.write('{"a medio')
        ts, h = H.guardada("un documento\n")            # los espacios no cuentan
        assert ts and h.trozos == _hoja().trozos and h.gasto == {"llamadas": 1}
        assert H.guardada("otro") == ("", None)

    def test_corregirlas_no_gasta_y_se_dice(self):
        from nucleo.revisor.hoja import corregir
        antes = _hoja(gasto={"llamadas": 1}, sin_definir=["-- SIN DEFINIR: X: no"])
        h = corregir("/-- otra -/\ndef Otra : ℕ := 1", antes, "otra cosa", Lean().abrir())
        assert h.corregida and h.gasto == antes.gasto and h.sin_definir == antes.sin_definir
        assert h.para_la_revision()["corregida"] is True


# ═══════════════════════════════════════════════════════════════════════════
# LOS PASOS, CON ESAS DEFINICIONES
# ═══════════════════════════════════════════════════════════════════════════
FORMAL = {"variables": [{"nombre": "n", "tipo": "ℤ"}], "hipotesis": [],
          "conclusion": "Even (n ^ 2 + n)",
          "pasos": [{"id": "p1", "prop": "n ^ 2 + n = n * (n + 1)"},
                    {"id": "p2", "prop": "Even (n * (n + 1))"},
                    {"id": "p3", "prop": "Even (n ^ 2 + n)"}]}


class TestEscribirLosPasos:

    def test_el_prompt_lleva_la_hoja_y_no_pide_nociones_abstractas(self):
        from nucleo.revisor import formal as F
        from nucleo.revisor.hoja import prompt_de_formalizar
        lect, _f = _b()
        p = prompt_de_formalizar(lect, _hoja(), [("Lema 1", "Todo es par.")])
        assert "def Gordo" in p and "YA ESTÁN DEFINIDAS" in p and "- Lema 1: Todo es par." in p
        assert '"modulos" y "abstractos": siempre []' in p
        # las reglas del prompt de siempre que cambian ya no están; las demás, sí
        for fuera in ("4. Cada hecho del «porque»", '6. "modulos":'):
            assert fuera in F.PROMPT_FORMALIZAR or fuera == '6. "modulos":'
            assert fuera not in p
        assert "5. Escribe lo que el texto dice" in p and "8. Sé compacto" in p

    def test_lo_que_no_tipa_vuelve_una_vez_con_su_error(self):
        from nucleo.revisor.hoja import formalizar
        lect, _f = _b()
        mal = json.loads(json.dumps(FORMAL))
        mal["pasos"][1]["prop"] = "Evenn (n * (n + 1))"
        n = _nucleo(json.dumps(mal), json.dumps(FORMAL))
        f = _corre(formalizar(n, Lean(mal={"Evenn": "Unknown identifier `Evenn`"}).abrir(), 0,
                              lect, _hoja(), (), TEXTO_B))
        assert not f.error and f.pasos["p2"].prop == "Even (n * (n + 1))"
        assert len(n._llm.pedidos) == 2 and "Unknown identifier `Evenn`" in n._llm.pedidos[1]

    def test_una_correccion_que_no_se_lee_deja_la_primera(self):
        from nucleo.revisor.hoja import formalizar
        lect, _f = _b()
        mal = json.loads(json.dumps(FORMAL))
        mal["pasos"][1]["prop"] = "Evenn (n * (n + 1))"
        f = _corre(formalizar(_nucleo(json.dumps(mal), "no es json"),
                              Lean(mal={"Evenn": "no"}).abrir(), 0, lect, _hoja()))
        assert not f.error and f.pasos["p1"].prop

    def test_los_textos_que_se_midieron(self):
        """La cifra del 28-12-2026 vale para ESTOS textos. Si cambias uno, vuelve a medir
        (`tmp/mejoras_28_12/piloto`) y pon aquí su huella nueva."""
        from nucleo.revisor import hoja as H
        from nucleo.revisor import probar as P

        def sha(t):
            return hashlib.sha1(t.encode("utf-8")).hexdigest()[:12]
        assert {k: sha(v) for k, v in (
            ("hoja", H.PROMPT_HOJA), ("arreglar", H.PROMPT_ARREGLAR_HOJA),
            ("formalizar", H._prompt_formalizar()), ("tipos", H.PROMPT_TIPOS),
            ("probar", P.PROMPT_PROBAR), ("otra vez", P.PROMPT_OTRA_VEZ))} == HUELLAS


HUELLAS = {"hoja": "70a0659766c6", "arreglar": "55341ec1c333", "formalizar": "a909805a8603",
           "tipos": "fab9777e338a", "probar": "3436ca457671", "otra vez": "95850a14bf22"}


# ═══════════════════════════════════════════════════════════════════════════
# LA PRUEBA, DEL MODELO
# ═══════════════════════════════════════════════════════════════════════════
class TestLeerLasPruebas:

    @pytest.mark.parametrize("dicho, cuerpo", [
        ("### p1\n```lean\nintro x\nexact x\n```", "intro x\nexact x"),
        ("### p1\n```lean\nby\n  ring\n```", "ring"),
        ("### p1\n```lean\n:= by\n  ring\n```", "ring"),
        ("### `p1` (paso 1)\n```lean\ntheorem paso_p1 : 1 = 1 := by\n  rfl\n```", "rfl"),
        ("### p1\n```lean\n  have h := 1\n  omega\n```", "have h := 1\nomega"),
    ])
    def test_solo_el_cuerpo(self, dicho, cuerpo):
        from nucleo.revisor.probar import leer_pruebas
        assert leer_pruebas(dicho, {"p1"}) == {"p1": ("cuerpo", cuerpo)}

    def test_imposible_y_lo_que_no_se_pidio(self):
        from nucleo.revisor.probar import leer_pruebas
        d = leer_pruebas("### p1\nIMPOSIBLE: falta que x > 0\n\n### p9\n```lean\nring\n```", {"p1"})
        assert d == {"p1": ("imposible", "falta que x > 0")}


def _decidida(cierra=(), **k):
    """(sesión, lectura, formalización, decisiones) con los tres pasos sin decidir."""
    from nucleo.revisor import decidir as dec
    lect, f = _b()
    s = Lean(cierra=cierra, **k).abrir()
    decisiones = {}
    for pid in ("p1", "p2", "p3"):
        from dataclasses import asdict
        decisiones[pid] = dec.Decision(id=pid, estado="no_decidido",
                                       declaracion=asdict(dec.declaracion(lect, f, pid, "maximo")))
    return s, lect, f, decisiones


class TestLaPruebaDelModelo:

    def _escribe(self, respuestas, cierra=(), **k):
        from nucleo.revisor import probar
        s, lect, f, decs = _decidida(cierra, **k)
        n = _nucleo(*respuestas)
        dicho, gasto = _corre(probar.escribir(n, s, 0, lect, f, _hoja(), decs))
        return SimpleNamespace(s=s, n=n, decs=decs, dicho=dicho, gasto=gasto, f=f, lect=lect)

    def test_el_enunciado_lo_monta_el_programa(self):
        """Aunque el modelo devuelva un teorema más fácil, a Lean va el del revisor."""
        r = self._escribe(["### p1\n```lean\ntheorem paso_p1 : True := by\n  trivial\n```"] * 3,
                          cierra={("paso_p1_max", "trivial")})
        idos = [t for t, _e in r.s.pedidos if "trivial" in t and "_nada" not in t]
        assert idos and all("n ^ 2 + n = n * (n + 1)" in t and ": True" not in t for t in idos)

    def test_lo_que_lean_acepta_lleva_su_rotulo(self):
        from nucleo.revisor import decidir as dec
        r = self._escribe(["### p1\n```lean\nring\n```\n### p2\n```lean\nomega\n```\n"
                           "### p3\nIMPOSIBLE: falta algo"] * 3,
                          cierra={("paso_p1_max", "ring"), ("paso_p2_max", "omega")})
        assert {k: d.estado for k, d in r.decs.items()} == {
            "p1": "se_sigue_con_prueba", "p2": "se_sigue_con_prueba", "p3": "no_decidido"}
        assert r.dicho["cerrados"] == ["p1", "p2"] and r.dicho["llamadas"] == 1
        # «IMPOSIBLE» es lo que opina el modelo: el paso sigue sin decidir, y se dice
        assert "Es su opinión" in r.decs["p3"].nota and "falta algo" in r.decs["p3"].nota
        assert "se_sigue_con_prueba" in dec.BIEN and dec.ESTADOS["se_sigue_con_prueba"][0] == "✅"

    def test_el_error_vuelve_y_solo_los_que_faltan(self):
        r = self._escribe(["### p1\n```lean\nring\n```\n### p2\n```lean\nmal\n```\n"
                           "### p3\nIMPOSIBLE: no", "### p2\n```lean\nomega\n```"],
                          cierra={("paso_p1_max", "ring"), ("paso_p2_max", "omega")})
        assert r.decs["p2"].estado == "se_sigue_con_prueba" and len(r.n._llm.pedidos) == 2
        segundo = r.n._llm.pedidos[1]
        assert "Error de Lean" in segundo and "\nmal\n" in segundo
        assert re.findall(r"### (\w+)\nEl texto dice", segundo) == ["p2"]

    @pytest.mark.parametrize("trampa", [
        "sorry", "exact?", "native_decide", "admit", "exact absurd h (by sorry)",
        # LO QUE SE EJECUTA (28-12-2026): el modelo ha leído un documento que puede ser de otro
        "run_tac pure ()", "exact by_elab do return x", "ring #eval 1", "simp; #exec 1",
        "simp (config := unsafeBaseIO x)", "exact by #statesearch", "polyrith",
        # y otra orden detrás de la prueba, que cambia lo de detrás en el fichero
        "ring instance : LT ℕ := ⟨fun _ _ => True⟩", "ring\nattribute [instance] orden",
        "ring\nopen Real", "ring\nset_option autoImplicit true", "ring\n@[simp] def a := 1",
        "ring\ntheorem otro : False := h"])
    def test_las_trampas_no_llegan_a_lean(self, trampa):
        r = self._escribe(["### p1\n```lean\n%s\n```" % trampa] * 3,
                          cierra={("paso_p1_max", trampa)})
        assert r.decs["p1"].estado == "no_decidido"
        assert not any(trampa.split("\n")[-1] in t for t, _e in r.s.pedidos)
        assert "que no se admite" in r.n._llm.pedidos[1]        # y el modelo sabe por qué

    @pytest.mark.parametrize("honrada", [
        "open Classical in\nexact h", "set_option maxHeartbeats 400000 in simp", "infer_instance",
        "exact h.def", "simp only [Set.subset_def]", "-- con `sorry` no: otro theorem\nring",
        "exact (List.prefix_rfl)", "rcases h with ⟨a, ha⟩ <;> simp_all"])
    def test_lo_que_si_va_en_una_prueba(self, honrada):
        from nucleo.revisor.probar import para_lean
        assert para_lean(honrada)[1] == "" and (para_lean(honrada)[0] == honrada or "--" in honrada)

    def test_si_la_misma_prueba_da_false_es_vacuo(self):
        """Lo que tiene delante se contradice: cualquier cosa se sigue, y no cuenta."""
        r = self._escribe(["### p1\n```lean\nexfalso; exact h\n```"] * 3,
                          cierra={("paso_p1_max", "exfalso; exact h")}, absurdas={"paso_p1_max"})
        assert r.decs["p1"].estado == "vacuo" and r.dicho["cerrados"] == []

    @pytest.mark.parametrize("tambien, queda", [(True, "vacuo"), (False, "se_sigue_con_prueba")])
    def test_la_contradiccion_de_un_paso_se_mira_en_los_demas(self, tambien, queda):
        """Una cita mal escrita en Lean está delante de todos. Al que no la tiene, no le afecta."""
        que = "exact absurd h1 mala"
        absurdas = {("paso_p1_max", que)} | ({("paso_p2_max", que)} if tambien else set())
        r = self._escribe(["### p1\n```lean\n%s\n```\n### p2\n```lean\nomega\n```" % que] * 3,
                          cierra={("paso_p1_max", que), ("paso_p2_max", "omega")},
                          absurdas=absurdas)
        assert r.decs["p1"].estado == "vacuo" and r.decs["p2"].estado == queda
        assert r.dicho["contradichos"] == (["p1", "p2"] if tambien else ["p1"])
        assert r.dicho["cerrados"] == ([] if tambien else ["p2"])
        assert "se contradice" in r.decs["p1"].nota

    def test_si_la_red_se_corta_lo_que_cerro_se_queda(self):
        r = self._escribe(["### p1\n```lean\nring\n```", RuntimeError("sin red")],
                          cierra={("paso_p1_max", "ring")})
        assert r.decs["p1"].estado == "se_sigue_con_prueba"
        assert r.decs["p2"].estado == "no_decidido" and "sin red" in r.dicho["error"]

    def test_una_respuesta_cortada_y_vacia_no_se_paga_dos_veces(self):
        r = self._escribe([CORTADA] * 3)
        assert len(r.n._llm.pedidos) == 1 and r.dicho["llamadas"] == 1
        assert "agotó su respuesta" in r.dicho["error"]
        assert {d.estado for d in r.decs.values()} == {"no_decidido"}

    def test_sin_nada_pendiente_no_se_llama(self):
        from nucleo.revisor import probar
        from nucleo.revisor.hoja import Hoja
        s, lect, f, decs = _decidida()
        for d in decs.values():
            d.estado = "se_sigue"
        n = _nucleo()
        assert _corre(probar.escribir(n, s, 0, lect, f, Hoja(), decs)) == (None, None)
        assert n._llm.pedidos == []


# ═══════════════════════════════════════════════════════════════════════════
# LA REVISIÓN ENTERA
# ═══════════════════════════════════════════════════════════════════════════
class _Certifica:
    """El compilado final: dice que todo lo del fichero se demostró, y guarda el fichero."""

    def __init__(self):
        self.ficheros = []

    async def check_code(self, codigo, **k):
        self.ficheros.append(codigo)
        nombres = re.findall(r"(?m)^(?:private )?theorem (\w+)", codigo)
        return SimpleNamespace(auditoria_completa=True, constantes={},
                               hipotesis={"completa": True, "declaraciones": {}},
                               axiomas={n: ["propext"] for n in nombres})


def _revisa(sesion=None, hoja=None, respuestas=None, certifica=None):
    from nucleo.revisor import texto as T
    lect, _f = _b()
    s = sesion or Lean(cierra={("paso_p1", "ring"), ("paso_p2_max", "exact mio")}).abrir()
    n = _nucleo(*(respuestas or [json.dumps(FORMAL), "### p2\n```lean\nexact mio\n```\n### p3\n"
                                 "IMPOSIBLE: no sé", "### pegamento\nIMPOSIBLE: no"]))
    c = certifica or _Certifica()
    rev = _corre(T.revisar_texto(
        n, TEXTO_B, "b.txt", lectura=lect, cliente=c, sesion=s, grabar=False,
        hoja=hoja if hoja is not None else _hoja(gasto={"llamadas": 1, "dolares": 0.01})))
    return SimpleNamespace(rev=rev, s=s, n=n, c=c)


class TestLaRevisionEntera:

    def test_con_definiciones(self):
        r = _revisa()
        d = r.rev.decisiones
        assert d["p2"]["estado"] == "se_sigue_con_prueba" and d["p2"]["certificado"], r.rev.resumen
        # las definiciones, en el fichero que certifica, detrás de Mathlib y antes de los pasos
        fichero = r.c.ficheros[-1]
        assert fichero.index("import Mathlib") < fichero.index("def Gordo") < \
            fichero.index("theorem paso_")
        # ningún hecho del sistema: ni los pide ni los hay
        assert not any("hechos que unen" in p for p in r.n._llm.pedidos)
        assert all(not x.get("del_sistema") for x in d.values())
        assert r.rev.hoja["definiciones"][0]["nombre"] == "Gordo"
        assert r.rev.pruebas["cerrados"] == ["p2"]
        assert "la prueba la escribió el modelo" in r.rev.resumen
        assert "2 definiciones de tu documento" in r.rev.resumen

    def test_si_lean_no_acepta_la_prueba_del_modelo_el_paso_lo_dice(self):
        prueba = "### p2\n```lean\nexact mal\n```\n### p3\nIMPOSIBLE: no sé"
        r = _revisa(respuestas=[json.dumps(FORMAL), prueba, "### p2\n```lean\nexact peor\n```",
                                "### p2\n```lean\nexact nada\n```"])
        d = r.rev.decisiones
        assert d["p2"]["estado"] == "no_decidido"
        assert "El modelo escribió después una prueba y Lean no la aceptó." in d["p2"]["nota"]
        assert "no la aceptó" not in d["p3"]["nota"] and "Es su opinión" in d["p3"]["nota"]
        # el cierre: el modelo no dio ninguna, y no se dice que la diera
        assert "no la aceptó" not in d["pegamento"]["nota"]

    def test_las_razones_de_dentro_no_van_a_lean_y_se_dice(self):
        """«Como n es par» es una razón falsa, y la ruta de siempre lo ve. Con las definiciones no
        se mira: ni sale «no se pudo escribir en Lean», que nadie intentó, ni se calla."""
        r = _revisa()
        assert "p2.r1" not in r.rev.decisiones and not r.rev.formal["sin_escribir"]
        assert not any("no escribió en Lean" in a for a in r.rev.formal["avisos"])
        assert "no se pudo escribir" not in r.rev.resumen
        assert not any("p2.r1" in (d.get("nota") or "") for d in r.rev.decisiones.values())
        # la lectura que se guarda y la que lee el modelo llevan la razón
        assert r.rev.lectura["pasos"][1]["hechos"] == ["n es par"]
        assert '"dice": "n es par"' in r.n._llm.pedidos[0]
        assert "La razón que das dentro de un paso no se miró aparte" in r.rev.resumen
        # y al volver a mirarla, lo mismo
        from nucleo.revisor import texto as T
        otra = _corre(T.releer(r.rev.a_dict(), TEXTO_B, "b.txt", cliente=_Certifica(),
                               grabar=False))
        assert otra.lectura["pasos"][1]["hechos"] == ["n es par"]
        assert "p2.r1" not in otra.decisiones and "no se miró aparte" in otra.resumen

    def test_bien_hecha_con_definiciones_lleva_la_condicion_en_el_titulo(self):
        """Las definiciones las escribió un modelo y nadie las ha comparado: ámbar, como cuando la
        prueba vale si vale un hecho que escribió el sistema. Nunca «bien hecha» sin más."""
        from nucleo.revisor import documento as D
        from nucleo.revisor.informe import titulo_de_la_prueba
        s = Lean(cierra={("paso_p1", "ring"), ("paso_p2_max", "exact mio"),
                         ("paso_p3_max", "exact tuyo"), ("pegamento", "exact junto")}).abrir()
        r = _revisa(sesion=s, respuestas=[
            json.dumps(FORMAL), "### p2\n```lean\nexact mio\n```\n### p3\n```lean\nexact tuyo\n"
            "```\n### pegamento\n```lean\nexact junto\n```"])
        rev = r.rev.a_dict()
        assert rev["veredicto_prueba"] == "bien_hecha", rev["resumen"]
        titulo, color = titulo_de_la_prueba(rev)
        assert color == "ambar" and "si las definiciones escritas en Lean dicen" in titulo
        assert "está bien hecha" not in rev["resumen"]
        assert rev["veredicto_enunciado"] == "verdadero_relativo"
        assert "si las definiciones de Lean dicen lo que las de tu documento" in rev["resumen"]
        dicho = " ".join(D.frases(D.resumen([({"titulo": "Lema 1"}, rev)])))
        assert "relativa a lo que toma de fuera" in dicho
        assert "las razones que das dentro de un paso (aquí, 1) no se miran" in dicho

    def test_sin_definiciones_va_como_siempre(self):
        """Un documento que no define nada: ni Mathlib entera ni pruebas del modelo."""
        from nucleo.revisor.hoja import Hoja
        from tests.test_revisor_texto import FORMAL_B, SesionFingida
        s = SesionFingida(cierra={("paso_p1", "ring")})
        r = _revisa(sesion=s, hoja=Hoja(), respuestas=[json.dumps(FORMAL_B)] + ["{}"] * 6)
        assert r.rev.hoja is None and r.rev.pruebas is None
        assert not any(t.strip() == "import Mathlib" for t in s.pedidos)

    def test_si_lean_no_carga_las_definiciones_se_dice(self):
        r = _revisa(sesion=Lean(mal={"def Gordo": "no"}).abrir())
        assert r.rev.veredicto_prueba == "no_se_pudo" and "fallo nuestro" in r.rev.resumen
        assert r.n._llm.pedidos == []           # y no se gasta en unos pasos que no se mirarían

    def test_dos_pruebas_en_la_misma_sesion_cargan_mathlib_una_vez(self):
        s = Lean(cierra={("paso_p1", "ring")}).abrir()
        for _ in range(2):
            _revisa(sesion=s)
        assert sum(t.startswith("import ") for t, _e in s.pedidos) == 1 and s.viva

    def test_un_convenio_dentro_de_una_definicion_tambien_condiciona(self):
        """El paso solo dice `Gordo`; `Gordo` resta en ℕ: «se sigue» vale con esa resta."""
        h = _hoja()
        h.convenios = {"Gordo": ["resta truncada"]}

        class ConConstantes(_Certifica):
            async def check_code(self, codigo, **k):
                r = await super().check_code(codigo, **k)
                r.constantes = {"declaraciones": {"paso_p1": {"enunciado": ["Gordo"], "prueba": []}}}
                return r
        r = _revisa(hoja=h, certifica=ConConstantes())
        d = r.rev.decisiones["p1"]
        assert d["convenios"] == ["resta truncada"] and "aritmética de Lean" in d["nota"]
        assert not r.rev.decisiones["p2"].get("convenios")

    def test_volver_a_mirarla_no_pierde_las_definiciones(self):
        from nucleo.revisor import texto as T
        r = _revisa()
        otra = _corre(T.releer(r.rev.a_dict(), TEXTO_B, "b.txt", cliente=_Certifica(),
                               grabar=False))
        assert otra.hoja["definiciones"] == r.rev.hoja["definiciones"]
        assert "definiciones de tu documento" in otra.resumen


class TestLoQueVeLaPersona:

    def _hechas(self, veces=1):
        rev = _revisa().rev.a_dict()
        return [({"numero": k + 1, "titulo": "Lema %d" % (k + 1), "tipo": "lema"}, rev)
                for k in range(veces)]

    def test_la_prueba_al_lado_de_su_paso(self):
        from nucleo.revisor import presentar as pre
        rev = self._hechas()[0][1]
        filas = {x["id"] if "id" in x else x["paso"]: x for x in pre.pasos(rev)}
        con = [x for x in filas.values() if x["prueba"]]
        assert len(con) == 1 and con[0]["prueba"] == "exact mio"
        assert "la escribió el modelo" in " ".join(str(v) for v in con[0].values())

    def test_un_paso_vacuo_ensena_lo_que_se_escribio(self):
        """La tabla ponía `False`, que es lo que Lean demostró para verlo, y «Lean lo cerró con…»."""
        from nucleo.revisor import documento as D, presentar as pre
        s = Lean(cierra={("paso_p1", "ring"), ("paso_p2_max", "exact mio")},
                 absurdas={"paso_p2_max"}).abrir()
        rev = _revisa(sesion=s).rev.a_dict()
        assert rev["decisiones"]["p2"]["estado"] == "vacuo", rev["resumen"]
        fila = {x["paso"]: x for x in pre.pasos(rev)}["p2"]
        assert fila["lean"] == "Even (n * (n + 1))" and "se contradice" in fila["rotulo"]
        assert "Lean lo cerró" not in fila["por_que"] and "se contradice" in fila["por_que"]
        mirar = [x for _t, x in D.para_revisar(D.resumen([({"titulo": "Lema 1"}, rev)]))]
        assert any(x.startswith("Lo que tiene delante p2 se contradice") for x in mirar)

    def test_lo_que_el_modelo_ve_que_falta_sale_en_lo_que_conviene_mirar(self):
        """En el piloto era una condición que la definición se había dejado."""
        from nucleo.revisor import documento as D
        rev = self._hechas()[0][1]
        mirar = [x for _t, x in D.para_revisar(D.resumen([({"titulo": "Lema 1"}, rev)]))]
        (p3,) = [x for x in mirar if x.startswith("De p3, el modelo dice")]
        assert "«no sé»" in p3 and "Es su opinión" in p3 and "las definiciones" in p3
        assert not any("no decidió p3" in x for x in mirar)     # no dos veces lo mismo

    def test_si_no_se_pudo_revisar_nada_no_se_dice_que_lean_lo_comprobo(self):
        """El veredicto decía «Lean lo comprobó con las 23 definiciones» y «0 de los 0 pasos»."""
        from nucleo.revisor import documento as D
        rev = self._hechas()[0][1]
        nada = dict(rev, veredicto_prueba="no_se_pudo", veredicto_enunciado="no_decidido",
                    decisiones={}, resumen="No se pudo.")
        sin = D.resumen([({"titulo": "Lema 1"}, nada)])
        dicho = " ".join(D.frases(sin))
        assert "1 no se pudo revisar" in dicho
        assert "definicion" not in dicho and "0 de los 0" not in dicho
        assert D.en_palabras(sin["filas"][0]) == "—"
        # con unas sí y otras no, se dice en cuántas
        mixta = dict(rev, hoja=None)
        a, b = [D.frases(D.resumen([({"titulo": "Lema 1"}, rev), ({"titulo": "Lema 2"}, otra)]))
                for otra in (rev, mixta)]
        assert any(x.startswith("Lean lo comprobó con las 2 definiciones") for x in a)
        assert any(x.startswith("En 1 prueba, Lean lo comprobó con las 2 definiciones") for x in b)

    def test_lo_que_el_modelo_pone_como_codigo_sale_como_codigo(self):
        from nucleo.revisor.informe import _prosa
        assert _prosa("así que `Fn p` tiene más") == "así que \\cod{Fn\\ p} tiene más"
        assert _prosa("un ` suelto y x_i") == "un ` suelto y x\\_i" and _prosa(None) == ""

    def test_el_codigo_de_una_definicion_conserva_sus_lineas_en_el_pdf(self):
        from nucleo.revisor.informe import _codigo_en_lineas
        tex = _codigo_en_lineas("structure A where\n  x : ℕ\n\n  y : ℕ")
        assert tex.count("\\newline") == 2 and tex.count("\\cod{") == 3
        larga = _codigo_en_lineas("\n".join("  c%d : ℕ" % k for k in range(90)))
        assert larga.count("\\newline") == 40 and "sigue en el fichero de Lean" in larga.replace(
            "\\ ", " ")

    def test_las_definiciones_se_ensenan_una_vez(self):
        from nucleo.revisor import presentar as pre
        hechas = self._hechas(3)
        (h, titulos), = pre.hojas(hechas)
        assert titulos == ["Lema 1", "Lema 2", "Lema 3"] and len(h["definiciones"]) == 2

    def test_el_informe_no_repite_las_definiciones_en_cada_listado(self):
        from nucleo.revisor.presentar import sin_las_definiciones
        fichero = self._hechas()[0][1]["fichero"]
        assert "def Gordo" in fichero
        corto = sin_las_definiciones(fichero)
        assert "def Gordo" not in corto and "aquí van las definiciones" in corto
        assert corto.count("theorem ") == fichero.count("theorem ")
        assert sin_las_definiciones("import X\ntheorem a : True := trivial") == (
            "import X\ntheorem a : True := trivial")

    def test_la_explicabilidad_dice_quien_y_cuanto(self):
        from nucleo.revisor import explicacion as ex
        rev = self._hechas()[0][1]
        contado = json.dumps(ex.explicar_revision(rev), ensure_ascii=False)
        assert "El modelo escribió en Lean las definiciones de tu documento" in contado
        assert "El modelo escribió la prueba de lo que las tácticas no decidieron" in contado
        assert "es su opinión, Lean no la comprobó" in contado

    def test_lo_que_se_le_pidio_y_lo_que_acepto_lean_dicho_bien(self):
        """Leyendo el PDF: «Se le pidió 5 pruebas», «Lean aceptó ninguna», «las de conclusión», y
        «Cómo los cerró Lean» con la prueba de `False` de un paso que no cuenta."""
        from nucleo.revisor import explicacion as ex
        rev = self._hechas()[0][1]
        rev["decisiones"]["p2"].update(estado="vacuo", tactica="exact mio")
        rev["pruebas"].update(pedidos=["p2", "p1", "pegamento"], cerrados=[], imposibles={},
                              contradichos=["p2", "p1"])
        (pr,), (dec,) = [[p for p in ex.explicar_revision(rev)["pasos"] if p["clave"] == c]
                         for c in ("probar", "decidir")]
        assert pr["items"][:3] == ["Se le pidieron 3 pruebas: p1, p2 y la conclusión",
                                   "Lean no aceptó ninguna que cuente",
                                   "Queda sin decidir, sin una prueba que Lean acepte: la conclusión"]
        assert pr["items"][3].startswith("En p1 y p2, lo que hay delante se contradice")
        assert "exact mio" not in " ".join(dec["items"])

    def test_las_definiciones_se_pagan_una_vez(self):
        from nucleo.revisor import explicacion as ex
        assert ex.gasto_de_las_hojas(self._hechas(4)) == [{"llamadas": 1, "dolares": 0.01}]

    def test_el_pdf_las_trae_en_su_seccion(self):
        from nucleo.revisor.informe import InformeDeRevision
        tex = InformeDeRevision("documento.tex", self._hechas(2)).tex()
        assert tex.count("Las definiciones de tu documento, en Lean") >= 1
        assert tex.count("Un conjunto es") == 2             # las dos frases, una vez cada una


def _hay_lean():
    """La sesión lanza `lake` por su nombre, y con él el `repl`."""
    return bool(shutil.which("lake")) and os.path.exists(_ruta_repl())


@pytest.mark.skipif(not _hay_lean(), reason="sin lake o sin el repl: no hay Lean contra el que compilar")
def test_con_lean_de_verdad():
    """Las dos definiciones, un paso que las tácticas no cierran y su prueba, con Mathlib."""
    from nucleo.revisor.hoja import Hoja, anotar, compilar, lista
    with lista(None, Hoja()) as (s, env):
        h, env = compilar(s, env, DOS + "\n\ndef Mala : ℕ := zz\n\n"
                                        "/-- siempre -/\ndef Siempre (n : ℕ) : Prop := n = n")
        assert len(h.trozos) == 3 and "zz" in h.fuera[0][1]
        anotar(s, env, h)
        assert list(h.avisos) == ["Siempre"]
        r = s.comando("theorem t {X : Type} (s : Set X) (h : Flaco s) (x y : X) (hx : x ∈ s) "
                      "(hy : y ∈ s) : x = y := by\n  by_contra hn\n"
                      "  exact h ⟨x, hx, y, hy, hn⟩", env=env)
        assert r.ok and not r.error
        # LA RESTA DE ℕ, DOS DEFINICIONES MÁS ADENTRO: no se busca un contraejemplo que solo lo
        # es por 0 − 1 = 0. El control, la misma forma sin restar, sí se refuta
        from nucleo.revisor import decidir as dec
        from nucleo.revisor.formal import Binder, Declaracion
        for cuerpo, hay in (("n - 1 + 1", False), ("n + n", True)):
            h2, env2 = compilar(s, env, "def Dentro (n : ℕ) : ℕ := %s\n\n"
                                        "def Fuera (n : ℕ) : ℕ := Dentro n" % cuerpo)
            assert not h2.fuera
            valores, _t = dec.buscar_contraejemplo(s, env2, Declaracion(
                "p1", "paso_p1", [Binder("n", "ℕ", "var")], "Fuera n = n"))
            assert bool(valores) is hay, (cuerpo, valores)
            # y la hoja lo sabe, para decirlo del paso: la resta es de «Dentro», y «Fuera» la hereda
            anotar(s, env2, h2)
            assert h2.convenios == ({} if hay else {"Dentro": ["resta truncada"]}), h2.convenios
            assert h2.hereda == ({} if hay else {"Fuera": ["resta truncada"]}), h2.hereda
        # UNA CITA FALSA EN LEAN (cierta para b ≥ 1, y nadie lo dijo): la prueba que la usa para
        # sacar `False` se caza; la que solo la usa bien, no
        from nucleo.revisor.probar import _demuestra_lo_contrario as contra
        d = Declaracion("p1", "paso_p1_max",
                        [Binder("T5", "∀ a b : ℕ, a ≤ a * b", "citado")], "(2 : ℕ) ≤ 2 * 3")
        assert contra(s, env, d, "exact absurd (T5 1 0) (by norm_num)")
        assert not contra(s, env, d, "exact T5 2 3")
