# -*- coding: utf-8 -*-
"""El bloque «Las definiciones de tu documento, en Lean» del Verificador (28-12-2026).

La página entera, en memoria, sin Lean y sin modelo. Lo que se fija: que no se escriben solas, y
que no se usan sin que la persona diga que las comparó; que cada una sale al lado de su frase; que
lo que la persona cambia se comprueba aunque se le olvide el botón, y si Lean no lo acepta se para
antes de gastar; que Mathlib se carga una vez para todas las pruebas y la sesión se cierra; y que
lo que se dice de la medida es lo que hay en su fichero.
"""
import json
import os

import pytest

pytest.importorskip("streamlit")

from tests.test_pagina_del_chat import _boton, _todo, abre, el_nucleo      # noqa: E402,F401
from tests.test_revisor_hoja import _hoja                                  # noqa: E402

LECTURA = {"enunciado": {"hipotesis": [], "conclusion": "toda señal constante es plana"},
           "pasos": [{"id": "p1", "clase": "afirma", "afirma": "es plana", "cita": "Por definición"}]}


class _Sesion:
    """Una `SesionLean` que solo cuenta cuántas se abren y se cierran."""
    todas: list = []

    def __init__(self, *a, **k):
        self.abierta = False
        _Sesion.todas.append(self)

    def abrir(self):
        self.abierta = True
        return self

    def cerrar(self):
        self.abierta = False


@pytest.fixture
def pagina(abre, monkeypatch, tmp_path):                                   # noqa: F811
    """(la página con los pasos ya leídos, lo que se fue llamando)."""
    from nucleo.lean import sesion as S
    from nucleo.revisor import hoja as H, lectura as L, texto as T
    visto = {"pedidas": [], "corregidas": [], "revisadas": [], "da": _hoja(gasto={"llamadas": 1})}
    _Sesion.todas = []
    monkeypatch.setattr(S, "SesionLean", _Sesion)
    monkeypatch.setattr(H, "_ruta", lambda: str(tmp_path / "hojas.jsonl"))
    monkeypatch.setattr(L, "leer_sync", lambda n, t, *a, **k: L.leer_respuesta(json.dumps(LECTURA), t))

    def pide(nucleo, texto, sesion=None):
        visto["pedidas"].append((texto, sesion))
        return visto["da"]

    def corrige(codigo, antes, texto="", sesion=None):
        visto["corregidas"].append((codigo, sesion))
        return _hoja(codigo, corregida=True)

    def revisa(nucleo, texto, nombre="", **k):
        visto["revisadas"].append((nombre, k.get("hoja"), k.get("sesion"),
                                   getattr(k.get("sesion"), "abierta", None)))
        h = k.get("hoja")
        return T.RevisionTexto("sin_decidir", "no_decidido", "Lean no decidió nada.",
                               lectura=k["lectura"].a_dict(), formal={"pasos": {}},
                               hoja=h.para_la_revision() if h is not None and h.trozos else None)
    monkeypatch.setattr(H, "pedir_sync", pide)
    monkeypatch.setattr(H, "corregir", corrige)
    monkeypatch.setattr(T, "revisar_texto_sync", revisa)

    def _abre():
        at, _m = abre(pagina="pages/2_Verificador.py")
        next(c for c in at.checkbox if c.label.startswith("Marcar todas")).check().run()
        _boton(at, "_rev_leer").click().run()
        assert not at.exception, at.exception
        return at, visto
    return _abre


def _con_etiqueta(at, trozo):
    return next(b for b in at.button if trozo in b.label)


def _escribelas(at):
    _con_etiqueta(at, "Escribir las definiciones de mi documento").click().run()
    assert not at.exception, at.exception


def _casilla(at):
    return [c for c in at.checkbox if "comparado con mi texto" in c.label]


def _comprueba(at):
    _boton(at, "_rev_comprobar").click().run()
    assert not at.exception, at.exception


def test_no_se_escriben_solas(pagina):
    """Sin pedirlas, «2 ·» va como siempre: ni una llamada ni una sesión de Lean de más."""
    at, visto = pagina()
    assert "Las definiciones de tu documento, en Lean" in _todo(at)
    assert "Es opcional" in _todo(at) and not _casilla(at)
    _comprueba(at)
    assert not visto["pedidas"] and not _Sesion.todas
    assert [(h, s) for _n, h, s, _a in visto["revisadas"]] == [(None, None), (None, None)]


def test_no_se_usan_sin_decir_que_se_compararon(pagina):
    at, visto = pagina()
    _escribelas(at)
    assert len(visto["pedidas"]) == 1 and not visto["revisadas"]
    assert "Un conjunto es *gordo* si tiene más de un punto." in [t.value for t in at.text]
    assert any(c.value.startswith("def Gordo") for c in at.code)
    assert "no lo comprueba nadie" in _todo(at)
    (c,) = _casilla(at)
    assert not c.value
    _comprueba(at)
    assert [h for _n, h, _s, _a in visto["revisadas"]] == [None, None]


def test_comparadas_se_usan_y_mathlib_se_carga_una_vez(pagina):
    at, visto = pagina()
    _escribelas(at)
    _casilla(at)[0].check().run()
    _comprueba(at)
    assert len(visto["pedidas"]) == 1 and len(visto["revisadas"]) == 2      # no se piden otra vez
    (sesion,) = _Sesion.todas                       # una para las dos pruebas
    assert all(s is sesion and abierta for _n, _h, s, abierta in visto["revisadas"])
    assert all(len(h.trozos) == 2 for _n, h, _s, _a in visto["revisadas"])
    assert not sesion.abierta, "la sesión se cierra al acabar: es Mathlib entera en memoria"
    # la marca no se pierde al volver a pintar la página, y se puede quitar
    assert _casilla(at)[0].value
    _casilla(at)[0].uncheck().run()
    _comprueba(at)
    assert [h for _n, h, _s, _a in visto["revisadas"][2:]] == [None, None]


@pytest.mark.parametrize("con_su_boton", [True, False])
def test_lo_que_cambia_la_persona_se_comprueba(pagina, con_su_boton):
    """También si cambia el recuadro y pulsa «2 ·» sin haber pulsado «Comprobar»."""
    at, visto = pagina()
    _escribelas(at)
    _casilla(at)[0].check().run()
    suya = "/-- la mía -/\ndef Mia : ℕ := 1"
    next(t for t in at.text_area if t.key.startswith("_rev_hoja_texto_")).set_value(suya)
    if con_su_boton:
        _con_etiqueta(at, "Comprobar en Lean lo que he cambiado").click().run()
        assert not visto["revisadas"] and any("def Mia" in c.value for c in at.code)
    _comprueba(at)
    assert [c for c, _s in visto["corregidas"]] == [suya]
    assert all(h.trozos == [suya] and h.corregida for _n, h, _s, _a in visto["revisadas"])
    assert len(visto["revisadas"]) == 2


@pytest.mark.parametrize("como", ["no la acepta", "no contesta"])
def test_si_lean_no_acepta_lo_cambiado_se_para_antes_de_gastar(pagina, monkeypatch, como):
    from nucleo.revisor import hoja as H
    at, visto = pagina()
    _escribelas(at)
    _casilla(at)[0].check().run()
    next(t for t in at.text_area if t.key.startswith("_rev_hoja_texto_")).set_value("def Mia := zz")

    def corrige(codigo, antes, texto="", sesion=None):
        if como == "no contesta":
            raise RuntimeError("se murió el proceso")
        return _hoja(fuera=[["def Mia := zz", "Unknown identifier `zz`"]])
    monkeypatch.setattr(H, "corregir", corrige)
    _comprueba(at)
    assert not visto["revisadas"] and not any(s.abierta for s in _Sesion.todas)
    assert any("ni se ha gastado nada" in e.value for e in at.error)
    if como == "no la acepta":                      # está arriba, con su error
        assert any("Unknown identifier" in c.value for c in at.caption)
        _comprueba(at)                              # visto y dicho: ahora sí, con las que valen
        assert len(visto["revisadas"]) == 2


def test_un_documento_que_no_define_nada(pagina):
    from nucleo.revisor.hoja import Hoja
    at, visto = pagina()
    visto["da"] = Hoja(gasto={"llamadas": 1})
    _escribelas(at)
    assert "no encontró en tu documento nada que Mathlib no tenga" in _todo(at) and not _casilla(at)
    _comprueba(at)
    assert [(h, s) for _n, h, s, _a in visto["revisadas"]] == [(None, None), (None, None)]


def test_si_no_se_pudieron_escribir_se_dice_y_se_puede_repetir(pagina):
    from nucleo.revisor.hoja import Hoja
    at, visto = pagina()
    visto["da"] = Hoja(error="No se pudieron escribir las definiciones: Connection error.")
    _escribelas(at)
    assert any("Connection error" in w.value for w in at.warning) and not _casilla(at)
    visto["da"] = _hoja()
    _escribelas(at)
    assert _casilla(at) and not any("Connection error" in w.value for w in at.warning)


def test_las_que_ya_se_escribieron_no_se_pagan(pagina):
    from nucleo.revisor import hoja as H
    from nucleo.revisor.pruebas_del_documento import texto_limpio
    from tests.test_pagina_del_chat import TEXTO
    H.guardar(_hoja(), texto_limpio(TEXTO, False), "senales.txt")
    at, visto = pagina()
    assert "no se ha gastado nada" in _todo(at)
    assert not _casilla(at)[0].value                # ni se usan sin que la persona lo diga
    _casilla(at)[0].check().run()
    _comprueba(at)
    assert not visto["pedidas"] and all(len(h.trozos) == 2 for _n, h, _s, _a in visto["revisadas"])


def test_en_el_resultado_se_ve_con_cuales_se_comprobo(pagina):
    at, _visto = pagina()
    _escribelas(at)
    _casilla(at)[0].check().run()
    _comprueba(at)
    assert any("con que se comprobó Lema 1, Teorema 2" in e.label for e in at.expander)


def test_lo_que_se_dice_de_la_medida_es_lo_que_hay_en_su_fichero(pagina):
    from nucleo.revisor.hoja import MEDIDA, medida
    from nucleo.rutas import RAIZ
    with open(os.path.join(str(RAIZ), "data", "piloto_definiciones_2026-12-28.json"),
              encoding="utf-8") as fh:
        d = json.load(fh)
    docs = d["documentos"]
    assert MEDIDA == {"documentos": len(docs), "pasos": sum(x["pasos"] for x in docs),
                      "con": sum(x["con_definiciones"]["cuentan"] for x in docs),
                      "sin": sum(x["sin_definiciones"]["cuentan"] for x in docs)}
    at, _visto = pagina()
    assert medida() in _todo(at)
