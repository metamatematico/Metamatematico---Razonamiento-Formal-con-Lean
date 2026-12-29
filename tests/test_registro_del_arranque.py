# -*- coding: utf-8 -*-
"""Arrancar la app no borra el registro del arranque anterior (28-12-2026).

`Start-Process -RedirectStandardError` abre su fichero desde cero: tras una sesión con
fallos, el reinicio dejaba `logs/streamlit_error.log` vacío y no se podía saber qué había
pasado. La función vive en `env_local.ps1` y la llaman los dos lanzadores.
"""
import os
import shutil
import subprocess
import time

import pytest

from nucleo.rutas import RAIZ

_PS = shutil.which("pwsh") or shutil.which("powershell")
_sin_ps = pytest.mark.skipif(_PS is None, reason="sin PowerShell")


def _aparta(ruta, carpeta, conserva=20):
    """Llama a la función de verdad, con sus rutas en una carpeta de prueba."""
    orden = (". '%s'; Save-PreviousLog -Paths '%s' -Folder '%s' -Keep %d"
             % (RAIZ / "env_local.ps1", ruta, carpeta, conserva))
    r = subprocess.run([_PS, "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", orden],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr


@_sin_ps
def test_el_registro_anterior_se_aparta_con_su_fecha(tmp_path):
    reg, viejos = tmp_path / "streamlit_error.log", tmp_path / "anteriores"
    reg.write_text("Traceback: lo que falló\n", encoding="utf-8")
    _aparta(reg, viejos)
    (guardado,) = viejos.iterdir()
    assert guardado.name.startswith("streamlit_error_20") and guardado.suffix == ".log"
    assert "lo que falló" in guardado.read_text(encoding="utf-8")
    assert not reg.exists()


@_sin_ps
def test_se_conservan_los_ultimos_y_no_se_tocan_los_de_otro_registro(tmp_path):
    reg, viejos = tmp_path / "streamlit_error.log", tmp_path / "anteriores"
    viejos.mkdir()
    for k in range(5):
        (viejos / ("streamlit_error_2026-12-0%d_100000.log" % (k + 1))).write_text("x")
    (viejos / "streamlit_local_2026-12-01_100000.log").write_text("otro registro")
    reg.write_text("el de hoy")
    os.utime(reg, (time.time(), time.time()))
    _aparta(reg, viejos, conserva=3)
    errores = sorted(p.name for p in viejos.glob("streamlit_error_*.log"))
    assert len(errores) == 3 and errores[0] == "streamlit_error_2026-12-04_100000.log"
    assert (viejos / "streamlit_local_2026-12-01_100000.log").exists()


@_sin_ps
def test_uno_vacio_o_que_no_existe_no_deja_nada(tmp_path):
    reg = tmp_path / "streamlit_error.log"
    reg.write_text("")
    _aparta(reg, tmp_path / "anteriores")
    _aparta(tmp_path / "no_existe.log", tmp_path / "anteriores")
    assert list((tmp_path / "anteriores").iterdir()) == []


def test_los_dos_lanzadores_lo_apartan_antes_de_arrancar():
    for nombre in ("launch_local.ps1", "Metamatematico.ps1"):
        s = (RAIZ / nombre).read_text(encoding="utf-8")
        assert "env_local.ps1" in s, nombre
        assert 0 < s.find("Save-PreviousLog") < s.find("Start-Process -FilePath $python"), nombre
