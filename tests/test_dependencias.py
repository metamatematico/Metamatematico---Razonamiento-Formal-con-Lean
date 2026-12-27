# -*- coding: utf-8 -*-
"""Lo que se pide instalar es lo que el código importa.

Hasta el 27-12-2026 `pyproject.toml` pedía torch, torch-geometric, gymnasium y
stable-baselines3 —la red neuronal que se quitó el 21-09-2026— y no pedía
Streamlit; y `requirements.txt` pedía dos librerías que nadie importaba."""
import ast
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

#: cómo se llama el paquete cuando no se llama como el módulo
PAQUETE = {"fitz": "pymupdf", "dotenv": "python-dotenv", "yaml": "pyyaml",
           "sklearn": "scikit-learn", "fpdf": "fpdf2", "fontTools": "fonttools",
           "google": "google-genai"}
#: se usan si están, y el código sigue sin ellas
OPTATIVAS = {"torch", "transformers", "sentencepiece"}


def _nombre(linea: str) -> str:
    return re.split(r"[><=~!\[; ]", linea.strip(), maxsplit=1)[0].lower()


def _de_requirements() -> set:
    lineas = (RAIZ / "requirements.txt").read_text(encoding="utf-8").splitlines()
    return {_nombre(x) for x in lineas if x.strip() and not x.lstrip().startswith("#")}


def _de_pyproject() -> set:
    texto = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
    bloque = re.search(r"^dependencies = \[(.*?)^\]", texto, re.S | re.M).group(1)
    return {_nombre(x) for x in re.findall(r'"([^"]+)"', bloque)}


def _importadas() -> set:
    """Los paquetes de fuera que importa lo servido: `nucleo/`, la app y sus páginas."""
    fuera = set()
    for f in [RAIZ / "app.py", *(RAIZ / "pages").glob("*.py"),
              *(RAIZ / "nucleo").rglob("*.py")]:
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            nombres = ([a.name for a in n.names] if isinstance(n, ast.Import) else
                       [n.module] if isinstance(n, ast.ImportFrom) and n.module
                       and not n.level else [])
            fuera |= {x.split(".")[0] for x in nombres}
    propios = {"nucleo", "scripts", "pages", "app"}
    return {PAQUETE.get(m, m).lower() for m in fuera
            if m not in sys.stdlib_module_names and m not in propios}


def test_las_dos_listas_dicen_lo_mismo():
    assert _de_requirements() == _de_pyproject()


def test_se_pide_lo_que_se_importa_y_nada_mas():
    assert _importadas() - OPTATIVAS == _de_requirements()


def test_mathlib_va_fijada_a_la_version_del_manifiesto():
    """Sin `rev`, `lake update` se lleva la última Mathlib, que no es con la que
    se construyeron el índice de lemas ni los certificados."""
    import json
    manifiesto = json.loads((RAIZ / "lake-manifest.json").read_text(encoding="utf-8"))
    mathlib = next(p for p in manifiesto["packages"] if p["name"] == "mathlib")
    lake = (RAIZ / "lakefile.toml").read_text(encoding="utf-8")
    assert 'rev = "%s"' % mathlib["rev"] in lake
    assert mathlib["inputRev"] == mathlib["rev"]


def test_ninguna_instruccion_manda_actualizar_mathlib():
    for f in ("README.md", "pages/3_Instalar_Lean.py", "nucleo/core.py"):
        assert "lake update" not in (RAIZ / f).read_text(encoding="utf-8"), f
