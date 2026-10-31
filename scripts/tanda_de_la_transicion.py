# -*- coding: utf-8 -*-
"""La tanda sobre el banco de la transición: primero A, después B.

POR QUÉ (26-10-2026). Con 20 consultas, dos ramas con el mismo prompt
discrepan en 7 y la potencia de McNemar no llega a 0,20
(`banco_de_la_transicion.py`). El usuario eligió «primero A y después B»:

    A  las 123 consultas que ya estaban en español
    B  traducir los ejercicios de ProofNet que faltan, con el mismo método del
       18-10, y correr lo nuevo. El banco solo crece por el final, así que B no
       repite nada de A y las dos juntas son el banco entero

En las dos, las mismas tres ramas: el modelo solo (el suelo, cuyo código se
compila también tal cual con Mathlib entera), el sistema completo y el sistema
sin reparación, que mide la reparación y repite el ruido de muestreo con el
mismo prompt. Sin la rama sin vocabulario: el censo del 25-10 dice que no
cambia nada, y serían 5 h más.

ENTRE A Y B, UNA PUERTA. B solo vale si se puede sumar a A: si A no está
entera, si sus filas son excepciones o veredictos vacíos, o si el grafo ya no
es el de A, B no se lanza y el estado dice por qué. «Si algún paso falla,
detente y reporta qué falló y por qué; no lo fuerces.»

UN DÍA DE MÁQUINA. Se lanza con `Start-Process`, no como tarea de fondo
(las de fondo mueren a las 2 h), y le pide a Windows que no suspenda el equipo
mientras corre; la petición se va con el proceso. El progreso queda en
`logs/tanda_de_la_transicion/`: un registro por paso y `estado.json`.

    python -m scripts.tanda_de_la_transicion             # en seco
    python -m scripts.tanda_de_la_transicion --ejecutar  # gasta API

CON EL PRESUPUESTO CASI NULO (27-10-2026), solo A y solo lo que contesta la
pregunta de fondo —el suelo y completo—, reanudando lo que el saldo cortó:

    python -m scripts.tanda_de_la_transicion --ejecutar --mitades A --ramas completo

Y A OTRA VEZ, CON LA REPARACIÓN ARREGLADA (27-10-2026): la de A mandaba en cada
ronda el historial de la sesión. Completo se repite entero en sus ficheros, `R`,
contra el suelo de A, que ya está pagado:

    python -m scripts.tanda_de_la_transicion --ejecutar --mitades R --ramas completo
"""
from __future__ import annotations

import argparse
import io
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import RAIZ, dato                                # noqa: E402

BANCO = dato("banco_de_la_transicion.json")
MODELO = "claude-haiku-5-5"
RAMAS = ("completo", "sin-reparacion")
#: Las consultas que había en español el 26-10: la mitad A.
EN_A = 123

#: EL SUELO DE A, SIN LO QUE CORTÓ EL TOPE (27-10-2026). Pensaba con 2048
#: tokens y el sistema con 4096, y el tope le cortó 34 de 123 respuestas:
#: se repitieron con 4096 (`linea_base_llm --repetir-cortadas`). El corrido
#: se queda como estaba, en `linea_base_banco_a_2026-10-26.json`.
SUELO_A = dato("linea_base_banco_a_sin_cortar_2026-10-27.json")
#: Y EL DE B, igual (27-10-2026): 86 de 271 cortadas, repetidas con 4096, y
#: la repetición que salía más corta que 2048 se volvía a pedir (ver
#: `linea_base_llm.TOPE_VIEJO`).
SUELO_B = dato("linea_base_banco_b_sin_cortar_2026-10-27.json")

#: Cada mitad en sus propios ficheros, y topes duros por invocación.
#:
#: LOS PRIMEROS ESTABAN HECHOS CON LOS CASOS DE LA CAMPAÑA (~$0,005 la consulta
#: en las tres ramas), y ProofNet es más difícil: `completo` costó $0,0146 de
#: media en 53 ejercicios (mediana $0,0030, máximo $0,077). El 26-10 el saldo
#: de la API se acabó en la consulta 77 de A, con $0,86 gastados. Los de ahora
#: están por encima de lo medido: A, lo que falta (47 de completo y las 123 de
#: sin reparación, ~$1,1); B, 271 ejercicios (~$4,9 más ~$0,69 de traducción).
#:
#: Y EL PRESUPUESTO ES CASI NULO (el usuario, 27-10-2026): A se termina con el
#: suelo y con lo que falta de completo (47 consultas, ~$0,69), sin la rama sin
#: reparación; el tope de A es ese y poco más.
MITADES = {
    "A": {"desde": 0, "casos": EN_A,
          "campana": dato("campana_banco_a_2026-10-26.json"),
          "grabaciones": dato("grabaciones") / "formalizaciones_banco_a_2026-10-26.jsonl",
          "suelo": SUELO_A,
          "tope_campana": 0.90, "tope_suelo": 0.10},
    # B, CON LA REPARACIÓN ARREGLADA (27-10-2026): sin el historial, completo
    # costó en R $0,0028 la consulta; las 271 de B son ~$0,75. El tope, con
    # holgura y lejos de los $7 de cuando la reparación arrastraba el chat.
    "B": {"desde": EN_A, "casos": None,
          "campana": dato("campana_banco_b_2026-10-26.json"),
          "grabaciones": dato("grabaciones") / "formalizaciones_banco_b_2026-10-26.jsonl",
          "suelo": SUELO_B,
          "tope_campana": 1.20, "tope_suelo": 0.30},
    # A OTRA VEZ, CON LA REPARACIÓN ARREGLADA (27-10-2026). La revisión de A
    # llevaba en cada ronda el historial de la sesión (`_revisar_con_lean`): se
    # repite completo entero, en sus ficheros, contra el suelo de A, que ya está
    # pagado y no se vuelve a correr. Sin el historial, ProofNet cuesta lo de
    # los casos: ~$0,45 las 123.
    "R": {"desde": 0, "casos": EN_A,
          "campana": dato("campana_banco_a_2026-10-27.json"),
          "grabaciones": dato("grabaciones") / "formalizaciones_banco_a_2026-10-27.jsonl",
          "suelo": SUELO_A, "suelo_corrido": True,
          "tope_campana": 0.70, "tope_suelo": 0.0,
          "sufijo": "_a_reparacion_arreglada_2026-10-27"},
    # LA CURACION DEL 29-10-2026, MEDIDA ENTERA OTRA VEZ (el usuario: «volver
    # a medir todo»). Completo en las 392 con el grafo nuevo —`Complex`,
    # `orderOf`/`IsCyclic` y `Submodule` en sus nodos, y los cuatro nombres
    # corregidos—, en sus ficheros, contra los suelos sin cortar: el modelo
    # solo no ve el grafo, y no se repite. X es la parte de A; Y, la de B.
    "X": {"desde": 0, "casos": EN_A,
          "campana": dato("campana_banco_curado_a_2026-10-29.json"),
          "grabaciones": dato("grabaciones") / "formalizaciones_banco_curado_a_2026-10-29.jsonl",
          "suelo": SUELO_A, "suelo_corrido": True,
          "tope_campana": 0.70, "tope_suelo": 0.0,
          "sufijo": "_curado_a_2026-10-29"},
    "Y": {"desde": EN_A, "casos": None,
          "campana": dato("campana_banco_curado_b_2026-10-29.json"),
          "grabaciones": dato("grabaciones") / "formalizaciones_banco_curado_b_2026-10-29.jsonl",
          "suelo": SUELO_B, "suelo_corrido": True,
          "tope_campana": 1.20, "tope_suelo": 0.0,
          "sufijo": "_curado_b_2026-10-29"},
}


def sufijo(mitades: str) -> str:
    """Con qué nombre salen el censo y el análisis de estas mitades."""
    if "sufijo" in MITADES.get(mitades, {}):
        return MITADES[mitades]["sufijo"]
    if mitades == "XY":
        return "_curado_2026-10-29"
    # R lleva la fecha de la repetición, y con ella lo que la junta con B
    fecha = "2026-10-27" if "R" in mitades else "2026-10-26"
    return ("" if mitades == "AB" else "_" + mitades.lower()) + "_" + fecha


#: La traducción de lo que falta para B. Con el presupuesto casi nulo, con el
#: modelo de la tanda y no con el Opus del 18-10: ~$0,02 en vez de $0,69. Cada
#: consulta del banco apunta quién la tradujo.
TRADUCIR_B = ["scripts.banco_de_la_transicion", "--traducir", "--modelo", MODELO]

#: La salida de un paso que se quedó sin saldo de API.
SIN_SALDO = 2

REGISTRO = RAIZ / "logs" / "tanda_de_la_transicion"
ESTADO = REGISTRO / "estado.json"

#: Una fila de cada veinte puede ser un fallo pasajero de la API; más, no.
EXCEPCIONES_TOLERADAS = 0.05


def comandos(mitad: str, ramas=RAMAS) -> list:
    """(nombre, módulo y argumentos) del suelo y de la campaña de una mitad,
    sin `--ejecutar`: así se corren también en seco. Siempre con `--reanudar`:
    volver a lanzar la tanda corre solo lo que falta.

    EL SUELO, PRIMERO (27-10-2026). Cuesta $0,0003 la consulta, y si el saldo
    se acaba en la campaña, lo que haya de ella ya tiene con qué parearse; al
    revés, el 26-10 se quedaron 76 filas de completo sin suelo. Un suelo ya
    corrido, como el de A en `R`, no se repite."""
    m = MITADES[mitad]
    banco = ["--banco", str(BANCO), "--desde", str(m["desde"]), "--reanudar"]
    if m["casos"] is not None:
        banco += ["--casos", str(m["casos"])]
    suelo = [] if m.get("suelo_corrido") else [
        ("%s-suelo" % mitad,
         ["scripts.linea_base_llm", *banco, "--modelo", MODELO,
          "--tope", "%.2f" % m["tope_suelo"], "--salida", str(m["suelo"])])]
    return suelo + [
        ("%s-campana" % mitad,
         ["scripts.campana_de_grabacion", *banco, "--configs", ",".join(ramas),
          "--modelo", MODELO, "--tope", "%.2f" % m["tope_campana"],
          "--salida", str(m["campana"]), "--grabaciones", str(m["grabaciones"])]),
    ]


def puerta_de_la_mitad(ids: list, campana: dict, suelo: dict, ramas=RAMAS) -> list:
    """Lo que impide sumarle otra mitad a esta; vacío si nada."""
    fallos, todas = [], []
    for rama in ramas:
        filas = [f for f in campana.get("filas") or [] if f.get("config") == rama]
        todas += filas
        # sin orden: una tanda reanudada pone lo que faltaba al final
        if sorted(f.get("id") for f in filas) != sorted(ids):
            fallos.append("%s: %d de %d consultas" % (rama, len(filas), len(ids)))
        # todas vacías fue el instrumento roto que no protestaba (`lean_status`)
        vacias = sum(1 for f in filas if not f.get("veredicto"))
        if filas and 2 * vacias > len(filas):
            fallos.append("%s: %d de %d sin veredicto" % (rama, vacias, len(filas)))
    filas = suelo.get("filas") or []
    todas += filas
    if sorted(f.get("id") for f in filas) != sorted(ids):
        fallos.append("suelo: %d de %d consultas" % (len(filas), len(ids)))
    sin_codigo = sum(1 for f in filas if not f.get("codigo"))
    if filas and 2 * sin_codigo > len(filas):
        fallos.append("suelo: %d de %d sin código" % (sin_codigo, len(filas)))
    exc = sum(1 for f in todas if f.get("error"))
    if exc > EXCEPCIONES_TOLERADAS * len(todas):
        fallos.append("%d de %d filas son excepciones" % (exc, len(todas)))
    return fallos


def puerta_del_banco(ids_a: list, banco: list) -> list:
    """El banco traducido tiene que empezar por A y traer algo más."""
    fallos = []
    if [c["id"] for c in banco[:len(ids_a)]] != ids_a:
        fallos.append("el banco ya no empieza por las %d consultas de A" % len(ids_a))
    if len(banco) <= len(ids_a):
        fallos.append("la traducción no añadió ninguna consulta")
    return fallos


def _leer(ruta) -> dict:
    try:
        return json.load(io.open(ruta, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        return {}


def cargar(mitades: str = "AB") -> dict:
    """Lo corrido, casado por id: {ids, consultas, ramas, suelo, grabadas, grafos}.

    Las filas de la campaña y del suelo llevan el id de su consulta, y desde el
    26-10 también cada grabación, así que ya no se casa por orden. `ids` son las
    consultas que tienen las tres ramas, en el orden del banco; de cada
    consulta y rama vale la PRIMERA grabación. Una mitad sin correr no entra."""
    from scripts.banco_de_la_transicion import ROTAS, leer
    # las rotas en la fuente no entran (ver `banco_de_la_transicion.ROTAS`)
    banco = {c["id"]: c for c in leer(BANCO) if c["id"] not in ROTAS}
    ramas = {r: {} for r in RAMAS}
    grabadas = {r: {} for r in RAMAS}
    suelo, grafos, modelos = {}, {}, set()
    descartadas = dict.fromkeys(RAMAS + ("suelo",), 0)
    for mitad in mitades:
        m = MITADES[mitad]
        camp = _leer(m["campana"])
        if not camp:
            continue
        grafos[mitad] = camp.get("grafo") or {}
        modelos.add(camp.get("modelo"))
        # una fila con excepción (el saldo, la API) no es una medición; se
        # cuenta, para que el análisis diga cuántas quedaron fuera
        for f in camp.get("filas") or []:
            if f.get("config") in ramas and not f.get("error"):
                ramas[f["config"]][f["id"]] = f
            elif f.get("config") in ramas:
                descartadas[f["config"]] += 1
        base = _leer(m["suelo"])
        modelos.add(base.get("modelo"))
        for f in base.get("filas") or []:
            if not f.get("error"):
                suelo[f["id"]] = f
            else:
                descartadas["suelo"] += 1
        if os.path.exists(m["grabaciones"]):
            for linea in io.open(m["grabaciones"], encoding="utf-8"):
                try:
                    g = json.loads(linea)
                except ValueError:                  # la última, a medio escribir
                    continue
                if g.get("config") in grabadas and g.get("id"):
                    grabadas[g["config"]].setdefault(g["id"], g)
    # las ramas que se corrieron: sin reparación puede no estar (27-10-2026)
    corridas = tuple(r for r in RAMAS if ramas[r])
    ids = [i for i in banco if corridas and i in suelo and all(i in ramas[r] for r in corridas)]
    return {"ids": ids, "consultas": {i: banco[i] for i in ids}, "ramas": ramas,
            "corridas": corridas, "suelo": suelo, "grabadas": grabadas, "grafos": grafos,
            "descartadas": descartadas, "modelos": sorted(x for x in modelos if x)}


def no_dormir() -> bool:
    """Pide a Windows que no suspenda el equipo mientras viva este proceso.
    No cambia ningún ajuste: la petición muere con el proceso. La tapa cerrada
    sí lo suspende."""
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED))
    except Exception:                                          # noqa: BLE001
        return False


def correr(nombre: str, args: list) -> tuple:
    """Un paso, con su registro aparte. Devuelve (código de salida, registro)."""
    registro = REGISTRO / ("%s.log" % nombre)
    entorno = dict(os.environ, PYTHONIOENCODING="utf-8")
    with io.open(registro, "wb") as fh:
        p = subprocess.run([sys.executable, "-u", "-m", *args], cwd=str(RAIZ),
                           stdout=fh, stderr=subprocess.STDOUT, env=entorno)
    return p.returncode, registro


def main(ejecutar: bool, mitades: str = "AB", ramas=RAMAS) -> int:
    from scripts.banco_de_la_transicion import leer
    REGISTRO.mkdir(parents=True, exist_ok=True)
    ids_a = [c["id"] for c in leer(BANCO)[:EN_A]]
    # la primera mitad es A, o su repetición con la reparación arreglada
    primera = "R" if mitades == "R" else "A"
    print("=== LA TANDA DE LA TRANSICIÓN: %s ===" % {
        "AB": "PRIMERO A, DESPUÉS B", "A": "SOLO A",
        "R": "A OTRA VEZ, CON LA REPARACIÓN ARREGLADA"}[mitades])
    print("  ramas: el suelo, %s · modelo %s" % (", ".join(ramas), MODELO))
    m = MITADES[primera]
    print("  %s: %d consultas · topes $%.2f la campaña + $%.2f el suelo"
          % (primera, len(ids_a), m["tope_campana"], m["tope_suelo"]))
    if m.get("suelo_corrido"):
        print("  el suelo ya está corrido: %s" % m["suelo"])
    if "B" in mitades:
        print("  B: traducir lo que falta con %s (~$0,02) y correr lo nuevo · topes $%.2f + $%.2f"
              % (MODELO, MITADES["B"]["tope_campana"], MITADES["B"]["tope_suelo"]))
    if not ejecutar:
        for nombre, args in comandos(primera, ramas):
            print("\n--- %s, en seco ---" % nombre, flush=True)
            subprocess.run([sys.executable, "-m", *args], cwd=str(RAIZ))
        print("\n  PASADA EN SECO. Para gastar: --ejecutar")
        return 0

    # LO DE LA TANDA ANTERIOR SE GUARDA APARTE: reanudar reescribe los registros
    if ESTADO.exists():
        viejo = REGISTRO / ("hasta-%s" % time.strftime("%Y%m%d-%H%M%S"))
        viejo.mkdir()
        for f in list(REGISTRO.glob("*.log")) + [ESTADO]:
            f.rename(viejo / f.name)
    estado = {"pid": os.getpid(), "empezo": time.strftime("%Y-%m-%d %H:%M:%S"),
              "sin_suspender": no_dormir(), "ids_a": len(ids_a), "pasos": []}

    def anotar(**k):
        estado.update(k)
        with io.open(ESTADO, "w", encoding="utf-8") as fh:
            json.dump(estado, fh, indent=1, ensure_ascii=False)

    def paso(nombre, args) -> bool:
        anotar(en_curso=nombre)
        t0 = time.time()
        rc, registro = correr(nombre, args)
        estado["pasos"].append({"paso": nombre, "salida": rc, "registro": str(registro),
                                "horas": round((time.time() - t0) / 3600, 2)})
        if rc == SIN_SALDO:
            anotar(en_curso="", fallo="%s: sin saldo en la API. Recargar y volver a "
                   "lanzar la tanda, que reanuda; ver %s" % (nombre, registro))
        elif rc:
            anotar(en_curso="", fallo="%s salió con %d; ver %s" % (nombre, rc, registro))
        return not rc

    def puerta(nombre, fallos) -> bool:
        estado["pasos"].append({"puerta": nombre, "fallos": fallos})
        if fallos:
            anotar(en_curso="", fallo="la puerta %s no deja pasar: %s"
                   % (nombre, "; ".join(fallos)))
        return not fallos

    for nombre, args in comandos(primera, ramas):
        if not paso(nombre, args + ["--ejecutar"]):
            return 1
    from nucleo.graph.huella import desajuste
    campana_a = _leer(m["campana"])
    fallos = puerta_de_la_mitad(ids_a, campana_a, _leer(m["suelo"]), ramas)
    cambio = desajuste(campana_a.get("grafo"))
    if not puerta(primera, fallos + (["el grafo cambió: %s" % cambio] if cambio else [])):
        return 1
    if "B" not in mitades:
        anotar(en_curso="", acabo=time.strftime("%Y-%m-%d %H:%M:%S"))
        return 0

    if not paso("B-traduccion", TRADUCIR_B):
        return 1
    if not puerta("del banco", puerta_del_banco(ids_a, leer(BANCO))):
        return 1
    for nombre, args in comandos("B", ramas):
        if not paso(nombre, args + ["--ejecutar"]):
            return 1
    anotar(en_curso="", acabo=time.strftime("%Y-%m-%d %H:%M:%S"))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true",
                    help="gastar de verdad; sin esto solo dice qué correría")
    ap.add_argument("--mitades", default="AB", choices=("A", "AB", "R"),
                    help="solo A, A y después B, o R: A otra vez con la "
                         "reparación arreglada (def. AB)")
    ap.add_argument("--ramas", default=",".join(RAMAS),
                    help="las ramas del sistema (def. %s)" % ",".join(RAMAS))
    a = ap.parse_args()
    raise SystemExit(main(a.ejecutar, a.mitades, tuple(a.ramas.split(","))))
