# -*- coding: utf-8 -*-
"""Todo medido otra vez con el grafo curado del 29-10-2026 (el usuario: «volver a medir todo»).

Fase 1, gratis y rápida: lo que sale del grafo. Fase 2, con API (aprobada,
~$1,2 con Haiku): completo en las 392 (mitades X e Y) y su análisis, censo y
comparación con juez; si algo falla, se para. Fase 3, gratis y lenta: los
bancos de docstrings y Herald. Una cosa detrás de otra: dos Lean a la vez
llenan C: con la paginación. Fuera: las mediciones viejas que gastan API.
"""
import io
import os
import subprocess
import sys
import time

RAIZ = "E:/Metamatematico"
REG = os.path.join(RAIZ, "logs", "remedicion")
os.makedirs(REG, exist_ok=True)
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from scripts import tanda_de_la_transicion as T  # noqa: E402

RAPIDAS = [
    ("anclas-sondear", ["scripts.anclas", "--sondear"]),
    ("anclas", ["scripts.anclas"]),
    ("verdad", ["scripts.verdad_en_lean"]),
    ("dos-categorias", ["scripts.dos_categorias_en_lean"]),
    ("triangulo", ["scripts.triangulo_en_lean"]),
    ("jerarquia", ["scripts.jerarquia_de_mathlib"]),
    ("base-no-orden", ["scripts.base_no_es_un_orden"]),
    ("conexion", ["scripts.conexion_curados_generados"]),
    ("funtor", ["scripts.funtor_dag_mathlib"]),
    ("fibracion", ["scripts.fibracion_del_grafo"]),
    ("viajes", ["scripts.viajes_del_grafo"]),
    ("emparejamiento", ["scripts.medir_emparejamiento"]),
    ("entorno", ["scripts.entorno_del_alumno", "--pagina"]),
    ("teorias", ["scripts.teorias_en_lean"]),
    ("carcaj-en-cat", ["scripts.carcaj_en_cat"]),
    ("cabecera", ["scripts.cabecera_de_los_nombres"]),
    ("restos", ["scripts.restos_con_mathlib_entera"]),
    ("mapas-carcaj", ["scripts.mapas_de_mathlib_contra_el_carcaj"]),
    ("campos", ["scripts.campos_en_la_reparacion"]),
    ("complejos", ["scripts.complejos_en_la_cabecera"]),
    ("normas", ["scripts.normas_en_la_cabecera"]),
]
CAMPANAS = [(n, a + ["--ejecutar"]) for m in "XY" for n, a in T.comandos(m, ("completo",))]
XY = ["--campana", str(T.MITADES["X"]["campana"]), str(T.MITADES["Y"]["campana"]),
      "--suelo", str(T.SUELO_A), str(T.SUELO_B)]
DESPUES = [
    ("analisis-X", ["scripts.analisis_del_banco", "--mitades", "X"]),
    ("analisis-Y", ["scripts.analisis_del_banco", "--mitades", "Y"]),
    ("analisis-XY", ["scripts.analisis_del_banco", "--mitades", "XY"]),
    ("censo-XY", ["scripts.censo_de_la_transicion", "--banco", "--mitades", "XY"]),
    ("simetrica-XY", ["scripts.comparacion_simetrica", "--ejecutar", "--tope", "0.10", *XY,
                      "--salida", "data/comparacion_simetrica_banco_curado_2026-10-29.json"]),
]
LENTAS = [("docstrings", ["scripts.banco_docstrings"]), ("herald", ["scripts.banco_herald"])]


def correr(nombre, args) -> int:
    ruta = os.path.join(REG, nombre + ".log")
    t = time.time()
    with io.open(ruta, "w", encoding="utf-8") as fh:
        rc = subprocess.run([sys.executable, "-u", "-m", *args], cwd=RAIZ, stdout=fh,
                            stderr=subprocess.STDOUT).returncode
    print(time.strftime("%H:%M:%S"), nombre, "salió con", rc,
          "en %.0f min" % ((time.time() - t) / 60), flush=True)
    return rc


print(time.strftime("%H:%M:%S"), "sin suspender:", T.no_dormir(), flush=True)
for n, a in RAPIDAS:
    correr(n, a)
print(time.strftime("%H:%M:%S"), "FASE 1 HECHA", flush=True)
for n, a in CAMPANAS + DESPUES:
    if correr(n, a):
        print(time.strftime("%H:%M:%S"), "FASE 2 PARADA en", n, flush=True)
        raise SystemExit(1)
print(time.strftime("%H:%M:%S"), "FASE 2 HECHA", flush=True)
for n, a in LENTAS:
    correr(n, a)
print(time.strftime("%H:%M:%S"), "HECHO", flush=True)
