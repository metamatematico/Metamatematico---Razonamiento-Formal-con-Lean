# -*- coding: utf-8 -*-
"""La cadena de la prueba, sin Lean: lo que el módulo hace con lo que el REPL
devuelve. Con Lean, `scripts/cadena_de_la_prueba.py`."""
from __future__ import annotations

from nucleo.lean import cadena as C


class _Resp:
    def __init__(self, clase="progresa", crudo=None, objetivos=None, mensajes=None, env=7):
        self.clase, self.crudo = clase, crudo or {}
        self.objetivos, self.mensajes, self.env = objetivos or [], mensajes or [], env
        self.error = ""

    @property
    def ok(self):
        return self.clase in ("cierra", "progresa")


class _SesionFalsa:
    """Devuelve una prueba de dos pasos: uno que usa una regla lógica y otro
    que usa el tercero excluido."""
    def __init__(self):
        self.pedido = None

    def pasos(self, codigo, env=None):
        self.pedido = codigo
        return _Resp(crudo={"tactics": [
            {"tactic": "by_cases h : p", "goals": "⊢ p ∨ ¬p", "proofState": 1,
             "usedConstants": ["Classical.propDecidable", "by_cases"], "pos": {"line": 2, "column": 2}},
            {"tactic": "exact Or.inl h", "goals": "h : p ⊢ p ∨ ¬p", "proofState": 2,
             "usedConstants": ["Or.inl"], "pos": {"line": 3, "column": 4}},
            {"tactic": "constructor\n  · rfl", "goals": "⊢ x", "proofState": 3,
             "usedConstants": [], "pos": {"line": 4, "column": 2}},
        ]})

    def tactica(self, tactica, proof_state):
        return _Resp(clase="cierra" if "exact" in tactica else "progresa",
                     objetivos=[] if "exact" in tactica else ["h : p ⊢ p ∨ ¬p"])

    def comando(self, codigo, env=None):
        if codigo.startswith("#metamat_enunciados"):
            return _Resp(mensajes=[
                {"data": "ENUNCIADO teorema by_cases : ∀ {p q : Prop}, (p → q) → (¬p → q) → q"},
                {"data": "ENUNCIADO regla Or.inl : ∀ {a b : Prop}, a → a ∨ b"}], env=9)
        return _Resp(env=8)


def test_cada_paso_dice_lo_que_tenia_lo_que_uso_y_si_fue_clasico():
    c = C.cadena(_SesionFalsa(), "theorem t ...", env=1)
    assert c["ok"] and c["clasica"]
    p1, p2 = c["pasos"]                       # el bloque con salto de línea no es un paso
    assert p1["clasico"] == ["Classical.propDecidable"]
    assert [l["nombre"] for l in p1["lemas"]] == ["by_cases"]
    assert p2["clasico"] == [] and p2["despues"] == []
    assert p2["lemas"][0]["clase"] == "regla"
    texto = C.explicar(c)
    assert "CLÁSICO" in texto and "Or.inl" in texto and "está demostrado" in texto


def test_los_nombres_viajan_como_cadenas():
    """`fun`, `only` y `exact` son palabras clave: como identificadores
    cortaban la lista de nombres y se perdía lo que venía detrás."""
    assert "ns:str*" in C.AYUDANTE
    assert C._citados("exact ⟨fun ha => h (Or.inl ha)⟩")[-2:] == ["Or.inl", "ha"] or \
        "Or.inl" in C._citados("exact ⟨fun ha => h (Or.inl ha)⟩")


def test_la_logica_de_la_igualdad_no_se_ensena_como_hecho():
    assert {"congrArg", "Eq.trans", "Eq.mpr"} <= C.TUBERIA


def test_la_sesion_pide_todas_las_tacticas():
    from nucleo.lean.sesion import SesionLean
    s = SesionLean.__new__(SesionLean)
    s.env = 3
    visto = {}
    s._pide = lambda obj, tope: visto.update(obj) or _Resp()
    s.pasos("theorem t : True := by trivial")
    assert visto.get("allTactics") is True and visto.get("env") == 3
