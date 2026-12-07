# -*- coding: utf-8 -*-
"""Ningún alias de import se pisa dentro de una función de las páginas (28-11-2026).

En el Verificador, `from nucleo import documento as _doc` al principio de la función y,
más abajo, `from nucleo.revisor import documento as _doc` dentro de un `if`: Python los
toma como la MISMA variable local, y con dos pruebas o más la página caía al final con
«module 'nucleo.revisor.documento' has no attribute 'gasto_total'». Lo destapó el
agente probador revisando cuatro piezas del paper desde la app.
"""
import ast
import pathlib

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PAGINAS = sorted((RAIZ / "pages").glob("*.py")) + [RAIZ / "app.py"]


@pytest.mark.parametrize("ruta", PAGINAS, ids=lambda p: p.name)
def test_un_alias_no_nombra_dos_modulos_en_la_misma_funcion(ruta):
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    for f in ast.walk(arbol):
        if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        vistos = {}
        for nodo in ast.walk(f):
            if isinstance(nodo, ast.ImportFrom):
                for a in nodo.names:
                    alias, origen = a.asname or a.name, "%s.%s" % (nodo.module, a.name)
                    assert vistos.setdefault(alias, origen) == origen, (
                        "%s, función %s: «%s» es %s y %s" % (ruta.name, f.name, alias,
                                                            vistos[alias], origen))
            elif isinstance(nodo, ast.Import):
                for a in nodo.names:
                    alias, origen = a.asname or a.name, a.name
                    assert vistos.setdefault(alias, origen) == origen, (
                        "%s, función %s: «%s» es %s y %s" % (ruta.name, f.name, alias,
                                                            vistos[alias], origen))
