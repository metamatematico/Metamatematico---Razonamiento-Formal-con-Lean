# -*- coding: utf-8 -*-
"""El arranque del Núcleo vive en un módulo sin interfaz (28-11-2026).

Importar `app.py` lo ejecuta entero, chat incluido: desde una página, la primera vez
por proceso, eso acababa en StreamlitDuplicateElementId y cortaba la ejecución (el
Verificador se quedaba sin el botón «2 · Escribir en Lean»), y dejaba dos Núcleos en
memoria. Ninguna página puede volver a importarlo.
"""
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def test_ninguna_pagina_importa_app():
    for p in sorted((RAIZ / "pages").glob("*.py")):
        fuente = p.read_text(encoding="utf-8")
        assert not re.search(r"import_module\(\s*[\"']app[\"']\s*\)", fuente), p.name
        assert not re.search(r"^\s*(?:from app import|import app\b)", fuente, re.M), p.name


def test_app_y_las_paginas_comparten_el_mismo_arranque():
    import nucleo.arranque_de_la_app as A
    for nombre in ("_get_nucleo", "_get_nucleo_error", "_init_nucleo", "_nucleo_arrancando",
                   "_nucleo_holder"):
        assert callable(getattr(A, nombre))
    app = (RAIZ / "app.py").read_text(encoding="utf-8")
    assert "from nucleo.arranque_de_la_app import" in app
    assert "def _init_nucleo" not in app and "def _nucleo_holder" not in app


def test_las_paginas_cargan_el_env():
    # entrar directamente en una página no ejecuta app.py, que era quien lo cargaba
    for nombre in ("2_Verificador.py", "4_Consultores_Avanzados.py"):
        fuente = (RAIZ / "pages" / nombre).read_text(encoding="utf-8")
        assert "load_dotenv" in fuente, nombre
