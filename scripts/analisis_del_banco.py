# -*- coding: utf-8 -*-
"""Lo que dice la tanda del banco: ¿le gana el sistema al modelo solo?

LA PREGUNTA (26-10-2026). Con Mathlib entera, el modelo solo hizo 12 de 20 y el
sistema completo 15 de 20 el 25-10: con 20 consultas, ruido. La tanda del banco
(`tanda_de_la_transicion.py`) repite las mismas tres ramas sobre 123 consultas
—después, 394— para que la respuesta tenga potencia.

QUÉ COMPARA, CASADO POR ID.

    completo frente al suelo tal cual     ¿aporta el sistema? El suelo es el
                                          código del modelo compilado tal cual
                                          con Mathlib entera: sin la cabecera
                                          estrecha, que le costaba siete de 20
    completo frente a sin reparación      ¿aporta la reparación?
    sin reparación frente al suelo        lo que aporta el resto del aparato
    el suelo, por el sistema y tal cual   lo que cuesta la cabecera estrecha

McNemar exacto sobre los pares discordantes, y cada tasa con su intervalo de
Wilson al 95 %. Si el censo del banco ya está hecho
(`censo_de_la_transicion.py --banco`), también la primera formalización de cada
rama compilada igual para todas: lo que cambia el PROMPT, con la compilación
igualada, y el ruido de muestreo entre dos ramas con el mismo prompt.

LA INTEGRIDAD, ANTES QUE LAS CIFRAS. Las tres ramas casan por id, las dos
mitades se midieron sobre el mismo grafo, y de cada éxito del sistema se mira
si la reparación cambió el enunciado: un «verifica» con el enunciado cambiado
puede ser otro teorema.

No gasta API ni compila.

    python -m scripts.analisis_del_banco               # A y B, lo que haya
    python -m scripts.analisis_del_banco --mitades A
    python -m scripts.analisis_del_banco --mitades R   # A con la reparación arreglada
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import math
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402
from scripts import censo_de_la_transicion as C                    # noqa: E402
from scripts import ramas_con_mathlib_entera as R                  # noqa: E402
from scripts import tanda_de_la_transicion as T                    # noqa: E402

#: Las cuatro lecturas de cada consulta, de la más desnuda a la más vestida.
LECTURAS = ("modelo-solo", "modelo-solo-tal-cual", "sin-reparacion", "completo")

#: (nombre, a, b): a frente a b, «rescata» es a sí y b no.
PARES = (
    ("completo_vs_suelo_tal_cual", "completo", "modelo-solo-tal-cual"),
    ("completo_vs_sin_reparacion", "completo", "sin-reparacion"),
    ("sin_reparacion_vs_suelo_tal_cual", "sin-reparacion", "modelo-solo-tal-cual"),
    ("suelo_tal_cual_vs_suelo_por_el_sistema", "modelo-solo-tal-cual", "modelo-solo"),
)


def salida_de(mitades: str):
    return dato("analisis_del_banco%s.json" % T.sufijo(mitades))


def wilson(k: int, n: int, z: float = 1.96) -> list:
    """El intervalo de Wilson al 95 %: con n pequeño y tasas lejos del 50 %
    el de Wald se sale de [0, 1]."""
    if not n:
        return [0.0, 0.0]
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    r = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((c - r) / d, 3), round((c + r) / d, 3)]


def exito(veredicto: str) -> bool:
    return (veredicto or "").endswith("SUCCESS")


_DECLARA = re.compile(r"(?m)^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)?"
                      r"(?:theorem|lemma|example)\b")


def tiene_teorema(codigo: str) -> bool:
    """Si el código enuncia algo que demostrar.

    UN FICHERO SIN TEOREMAS COMPILA SIN ERRORES (27-10-2026). Cuando el modelo
    agotaba sus tokens pensando y no escribía nada, el sistema le ponía su
    cabecera de imports, Lean lo aceptaba y el verificador decía SUCCESS: 3 de
    los 50 «verificados» de R, y 3 de los 47 de A, no enunciaban nada. El suelo
    tal cual ya lo exigía (`compilar_casos` pide teoremas con nombre)."""
    return bool(_DECLARA.search(C.sin_comentarios(codigo or "")))


def lecturas(d: dict) -> dict:
    """id -> lectura -> veredicto, de lo que `tanda_de_la_transicion.cargar` casó.
    Un SUCCESS sin teorema no es un éxito: se lee como «SIN TEOREMA»."""
    def leer(veredicto, codigo):
        return "SIN TEOREMA" if exito(veredicto) and not tiene_teorema(codigo) else veredicto
    out = {}
    for i in d["ids"]:
        s = d["suelo"][i]
        out[i] = {"modelo-solo": leer(s.get("veredicto") or "", s.get("codigo")),
                  "modelo-solo-tal-cual": s.get("veredicto_tal_cual") or ""}
        for r in d["corridas"]:
            f = d["ramas"][r][i]
            out[i][r] = leer(f.get("veredicto") or "", f.get("codigo"))
    return out


def presentes(d: dict) -> tuple:
    """Las lecturas que hay, en su orden: sin reparación puede no haberse
    corrido (27-10-2026, presupuesto casi nulo)."""
    return tuple(r for r in LECTURAS if r.startswith("modelo-solo") or r in d["corridas"])


def parear(ids: list, v: dict, a: str, b: str) -> dict:
    """a frente a b sobre `ids`, con la diferencia en puntos."""
    ga = [i for i in ids if exito(v[i][a]) and not exito(v[i][b])]
    pe = [i for i in ids if exito(v[i][b]) and not exito(v[i][a])]
    n = len(ids)
    # el error estándar de una diferencia de proporciones pareadas
    ee = math.sqrt(max(0.0, len(ga) + len(pe) - (len(ga) - len(pe)) ** 2 / n)) / n if n else 0.0
    dif = (len(ga) - len(pe)) / n if n else 0.0
    return {"rescata": len(ga), "rompe": len(pe), "p_mcnemar": R.mcnemar(len(ga), len(pe)),
            "diferencia_en_puntos": round(100 * dif, 1),
            "ic95_en_puntos": [round(100 * (dif - 1.96 * ee), 1), round(100 * (dif + 1.96 * ee), 1)],
            "ids_rescata": ga, "ids_rompe": pe}


_FIRMA = re.compile(r"(?ms)^\s*(?:theorem|lemma)\s+[^\s(:\[]+(.*?):=")


def enunciado(codigo: str) -> str:
    """La firma del primer teorema, sin comentarios, sin espacios de más y sin
    espacios de nombres: el sistema cualifica nombres antes de compilar
    (`Prime` → `Nat.Prime`), y eso no cambia el teorema. Lo que cambie la
    normalización sola lo dice la rama sin reparación."""
    m = _FIRMA.search(C.sin_comentarios(codigo or ""))
    if not m:
        return ""
    return re.sub(r"\b(?:[A-Z]\w*\.)+", "", " ".join(m.group(1).split()))


def integridad(d: dict, v: dict) -> dict:
    """Lo que tiene que cuadrar antes de leer una cifra."""
    from nucleo.graph.huella import desajuste, huella_viva
    viva = huella_viva()
    grafos = {m: g for m, g in d["grafos"].items()}
    cambiados, sin_teorema, vacias = {}, {}, {}
    for r in d["corridas"]:
        ids = []
        for i in d["ids"]:
            if not exito(v[i][r]):
                continue
            primera = (d["grabadas"][r].get(i) or {}).get("codigo", "")
            final = d["ramas"][r][i].get("codigo", "")
            if primera and enunciado(primera) != enunciado(final):
                ids.append(i)
        cambiados[r] = ids
        # lo que el verificador dio por bueno sin que hubiera teorema: ya no
        # cuenta como éxito (`lecturas`), pero se dice cuántos fueron
        sin_teorema[r] = [i for i in d["ids"] if v[i][r] == "SIN TEOREMA"]
        vacias[r] = [i for i in d["ids"] if i in d["grabadas"][r]
                     and not (d["grabadas"][r][i].get("codigo") or "").strip()]
    sin_grabar = {r: [i for i in d["ids"] if i not in d["grabadas"][r]] for r in d["corridas"]}
    return {
        "consultas_con_todas_las_ramas": len(d["ids"]),
        "ramas_corridas": list(d["corridas"]),
        "grafos": grafos,
        "mismo_grafo_en_las_mitades": len({g.get("hash") for g in grafos.values()}) <= 1,
        "grafo_de_hoy": {m: desajuste(g, viva) or "el mismo" for m, g in grafos.items()},
        "sin_primera_formalizacion_grabada": sin_grabar,
        "exito_con_el_enunciado_cambiado": cambiados,
        "verificado_sin_teorema": sin_teorema,
        "primera_formalizacion_vacia": vacias,
        # las filas con excepción no entran: el saldo, la API
        "filas_con_excepcion_fuera": d["descartadas"],
    }


def primera_formalizacion(mitades: str, ids: list):
    """Del censo del banco, si está y es de estas consultas: la primera
    formalización de cada rama, compilada igual para todas."""
    ruta = C.salida_del_banco(mitades)
    if not os.path.exists(ruta):
        return None
    c = json.load(io.open(ruta, encoding="utf-8"))
    det = c.get("detalle") or []
    if [x.get("id") for x in det] != ids:
        return {"aviso": "el censo es de otras consultas: rehacerlo con "
                         "`python -m scripts.censo_de_la_transicion --banco --mitades %s`" % mitades}
    ramas = list(det[0]["ramas"]) if det else []
    est = {x["id"]: {r: x["ramas"][r]["estado"] for r in ramas} for x in det}
    v = {i: {r: ("SUCCESS" if e == "SUCCESS" else e) for r, e in est[i].items()} for i in ids}
    out = {
        "por_rama": {r: {"verifica": sum(1 for i in ids if v[i][r] == "SUCCESS"),
                         "n": len(ids)} for r in ramas},
        "frente_al_suelo": {r: parear(ids, v, r, "modelo-solo") for r in ramas
                            if r != "modelo-solo"},
        "censo": str(ruta),
    }
    if {"completo", "sin-reparacion"} <= set(ramas):
        out["ruido_mismo_prompt"] = parear(ids, v, "completo", "sin-reparacion")
    return out


def analizar(mitades: str = "AB") -> dict:
    d = T.cargar(mitades)
    ids = d["ids"]
    if not ids:
        raise SystemExit("no hay consultas con las tres ramas en %s" % mitades)
    v = lecturas(d)
    fuente = {i: d["consultas"][i]["fuente"] for i in ids}
    grupo = {i: ("campaña" if fuente[i] == "campaña" else "ProofNet") for i in ids}

    hay = presentes(d)

    def por_rama(sub):
        return {r: {"verifica": sum(exito(v[i][r]) for i in sub), "n": len(sub),
                    "tasa": round(sum(exito(v[i][r]) for i in sub) / max(1, len(sub)), 3),
                    "ic95": wilson(sum(exito(v[i][r]) for i in sub), len(sub))}
                for r in hay}

    salida = {
        "que_mide": "lo que verifica cada rama de la tanda del banco, casado por id, "
                    "y los pares que deciden: el sistema frente al modelo solo con "
                    "Mathlib entera, y la reparacion",
        "nulo": "el modelo solo, con su codigo compilado tal cual con Mathlib entera; "
                "y, en la primera formalizacion, lo que discrepan completo y "
                "sin-reparacion, que reciben el mismo prompt",
        "fecha": time.strftime("%Y-%m-%d"),
        "mitades": mitades, "modelos": d["modelos"], "consultas": len(ids),
        "por_fuente": dict(collections.Counter(fuente[i] for i in ids)),
        "integridad": integridad(d, v),
        "por_rama": por_rama(ids),
        "pares": {k: parear(ids, v, a, b) for k, a, b in PARES if a in hay and b in hay},
        "por_grupo": {},
        "segundos_de_media": {r: round(sum(d["ramas"][r][i].get("seg", 0) for i in ids)
                                       / len(ids), 1) for r in d["corridas"]}
                             | {"suelo": round(sum(d["suelo"][i].get("seg", 0) for i in ids)
                                               / len(ids), 1)},
    }
    for g in ("campaña", "ProofNet"):
        sub = [i for i in ids if grupo[i] == g]
        if sub and "completo" in hay:
            salida["por_grupo"][g] = {"n": len(sub), "por_rama": por_rama(sub),
                                      "completo_vs_suelo_tal_cual":
                                          parear(sub, v, "completo", "modelo-solo-tal-cual")}
    pf = primera_formalizacion(mitades, ids)
    if pf:
        salida["primera_formalizacion"] = pf
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()
    except Exception:                                          # noqa: BLE001
        pass
    return salida


def informe(s: dict) -> None:
    print("=== LA TANDA DEL BANCO (%s): %d consultas · %s ===" % (
        s["mitades"], s["consultas"], ", ".join(s["modelos"])))
    print("  por fuente: %s" % ", ".join("%s %d" % kv for kv in sorted(s["por_fuente"].items())))
    ig = s["integridad"]
    print("\nINTEGRIDAD")
    print("  el mismo grafo en las mitades: %s · frente al de hoy: %s" % (
        "sí" if ig["mismo_grafo_en_las_mitades"] else "NO",
        ", ".join("%s %s" % kv for kv in ig["grafo_de_hoy"].items())))
    print("  ramas corridas: %s · filas con excepción, fuera: %s" % (
        ", ".join(ig["ramas_corridas"]),
        ", ".join("%s %d" % kv for kv in ig["filas_con_excepcion_fuera"].items())))
    for r, xs in ig["sin_primera_formalizacion_grabada"].items():
        if xs:
            print("  %s sin primera formalización grabada: %d" % (r, len(xs)))
    for r, xs in ig["exito_con_el_enunciado_cambiado"].items():
        print("  %s: verifica con el enunciado cambiado en %d%s" % (
            r, len(xs), (": " + ", ".join(xs[:8])) if xs else ""))
    for r, xs in ig.get("verificado_sin_teorema", {}).items():
        print("  %s: el sistema dio por verificado un código SIN TEOREMA en %d%s (no cuentan)" % (
            r, len(xs), (": " + ", ".join(xs[:8])) if xs else ""))
    for r, xs in ig.get("primera_formalizacion_vacia", {}).items():
        if xs:
            print("  %s: primera formalización vacía (el modelo no escribió nada) en %d" % (r, len(xs)))
    print("\nVERIFICAN, POR RAMA")
    for r, x in s["por_rama"].items():
        print("  %-22s %3d de %3d  (%4.1f %%)  IC95 [%4.1f, %4.1f]" % (
            r, x["verifica"], x["n"], 100 * x["tasa"], 100 * x["ic95"][0], 100 * x["ic95"][1]))
    print("\nPARES (McNemar exacto)")
    for k, x in s["pares"].items():
        print("  %-40s rescata %3d · rompe %3d · %+5.1f puntos [%+.1f, %+.1f] · p=%.4f" % (
            k, x["rescata"], x["rompe"], x["diferencia_en_puntos"], x["ic95_en_puntos"][0],
            x["ic95_en_puntos"][1], x["p_mcnemar"]))
    for g, x in s["por_grupo"].items():
        p = x["completo_vs_suelo_tal_cual"]
        print("  %-10s (%3d) completo %3d · suelo tal cual %3d · rescata %d · rompe %d · p=%.4f" % (
            g, x["n"], x["por_rama"]["completo"]["verifica"],
            x["por_rama"]["modelo-solo-tal-cual"]["verifica"], p["rescata"], p["rompe"],
            p["p_mcnemar"]))
    pf = s.get("primera_formalizacion")
    if pf and "aviso" in pf:
        print("\n  (primera formalización: %s)" % pf["aviso"])
    elif pf:
        print("\nLA PRIMERA FORMALIZACIÓN, CON LA COMPILACIÓN IGUALADA (del censo)")
        for r, x in pf["por_rama"].items():
            print("  %-22s %3d de %3d" % (r, x["verifica"], x["n"]))
        for r, x in pf["frente_al_suelo"].items():
            print("  %-22s frente al suelo: rescata %d · rompe %d · p=%.4f" % (
                r, x["rescata"], x["rompe"], x["p_mcnemar"]))
        x = pf.get("ruido_mismo_prompt")
        if x:
            print("  mismo prompt (completo vs sin-reparacion): %d contra %d · p=%.4f" % (
                x["rescata"], x["rompe"], x["p_mcnemar"]))


def main(mitades: str = "AB", salida=None) -> int:
    s = analizar(mitades)
    informe(s)
    salida = salida or salida_de(mitades)
    json.dump(s, io.open(salida, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("\n-> %s" % salida)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mitades", default="AB",
                    help="A, B, AB o R, la repetición de A (def. AB)")
    ap.add_argument("--salida", default=None, help="dónde escribir (def. la de las mitades)")
    a = ap.parse_args()
    raise SystemExit(main(a.mitades, a.salida))
