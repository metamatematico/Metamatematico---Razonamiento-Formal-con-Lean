# -*- coding: utf-8 -*-
"""Lo que la cabecera estrecha le escondia a la reparacion de imports.

EL FALLO. `_normalize_code` cambia el `import Mathlib` del modelo por una
cabecera estrecha (~11 s frente a ~24-60 s en este disco). Lo que falta en
ella debia avisarse con «Unknown identifier `X`» para que la reparacion de
imports pusiera el modulo. Pero con `autoImplicit` relajado —el de Lean por
defecto— un nombre largo desconocido en la firma se vuelve VARIABLE, y Lean
contesta con algo que no nombra nada:

    [MetricSpace X]  ->  invalid binder annotation, type is not a class
                         instance ?m.2

«Demuestra el teorema del punto fijo» (22-10-2026): el modelo escribio un
Banach que Lean verifica; con la cabecera estrecha fallo, la reparacion no
encontro nada que reparar, y la revision tampoco, porque el sistema le vuelve
a quitar el `import Mathlib`.

EL TRATAMIENTO, tres interruptores:
    LeanClient._AUTOIMPLICIT_SOLO_CORTOS
                                `set_option relaxedAutoImplicit false`: el
                                nombre que falta se NOMBRA, y la reparacion
                                de siempre lo busca
    LeanClient._SUBIR_LOS_IMPORT
                                los `import` que el modelo puso detras de un
                                comentario suben al principio: la cabecera
                                caia encima de ellos y Lean rechazaba el
                                fichero entero («invalid 'import' command»)
    Nucleo._NOMBRES_NUEVOS_SON_AVANCE
                                una ronda de reparacion que resuelve un nombre
                                cuenta como avance aunque Lean encuentre otros
                                detras: con el primero los nombres salen de uno
                                en uno, y el criterio de antes tiraba la ronda

LO QUE SE MIDIO Y SE QUITO, el mismo dia y con este banco: completar la
cabecera ANTES de compilar con el modulo donde se declara cada nombre de
Mathlib que usa el codigo. Con el autoimplicit apagado elaboraban 28 de 66
frente a 32 —gana 2, pierde 6, p = 0,29—: el modulo donde se DECLARA
`Countable` no trae la instancia `Countable ℚ`, el error pasa a «failed to
synthesize», que no nombra nada, y la reparacion, que acertaba importando de
mas, ya no actua. El autoimplicit solo, sin completar: 34 de 66, gana 2,
pierde 0.

EL NULO es el sistema sin ellos, sobre el mismo codigo: las 66 formalizaciones
grabadas (`data/grabaciones/`), que son salida real del modelo y no se
eligieron para esto. Ninguna usa `ℝ≥0`, asi que el control es exactamente el
comportamiento anterior. Cada una pasa por los pasos de produccion 2a-2b de
`_math_via_lean`: el reparador de nombres, los modulos de los nombres
ofrecidos, la compilacion y hasta tres rondas de `repair_imports` con el
criterio `_mejora_de_la_reparacion`. Sin revision (eso cuesta API) y sin
cascada: se mide si el codigo ELABORA, no si el modelo acerto la prueba.

    python -m scripts.cabecera_de_los_nombres            # ~1 h en el USB
    python -m scripts.cabecera_de_los_nombres --limite 5
"""
import argparse
import asyncio
import collections
import io
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nucleo.rutas import dato                                      # noqa: E402

SALIDA = dato("cabecera_de_los_nombres.json")
#: brazo -> (_AUTOIMPLICIT_SOLO_CORTOS, _SUBIR_LOS_IMPORT, _NOMBRES_NUEVOS_SON_AVANCE)
BRAZOS = {"control": (False, False, False), "tratamiento": (True, True, True)}


def clase_de_error(texto: str, tipo: str) -> str:
    """El tipo de fallo del primer error, para ver de que se muere el codigo."""
    t = (texto or "").lower()
    if "invalid binder annotation" in t:
        return "aglutinador sin clase (nombre convertido en variable)"
    if ("unknownidentifier" in (tipo or "").lower() or "unknownconstant" in (tipo or "").lower()
            or "unknown identifier" in t or "unknown constant" in t or "is unknown" in t):
        return "nombre desconocido"
    if "unknown namespace" in t:
        return "namespace desconocido"
    if "failed to synthesize" in t:
        return "instancia que falta"
    if "unexpected token" in t or "expected" in t[:60]:
        return "sintaxis"
    if "type mismatch" in t:
        return "tipos que no casan"
    if "unsolved goals" in t:
        return "metas sin cerrar"
    if "failed" in t:
        return "tactica que falla"
    return "otro"


async def pasar(nucleo, fila, interruptores) -> dict:
    """Los pasos 2a-2b de produccion sobre una grabacion."""
    from nucleo.core import Nucleo
    from nucleo.lean import nombres as _nom
    from nucleo.lean.client import LeanResultStatus

    lean = nucleo._lean
    (lean._AUTOIMPLICIT_SOLO_CORTOS, lean._SUBIR_LOS_IMPORT,
     nucleo._NOMBRES_NUEVOS_SON_AVANCE) = interruptores
    t0 = time.time()
    codigo = fila["codigo"]
    try:
        codigo, _ = _nom.reparar_codigo(codigo)
    except Exception:                                          # noqa: BLE001
        pass
    try:
        skills = fila.get("skills") or Nucleo._match_skills_to_query(
            nucleo, fila["consulta"], nucleo._graph)
        lean.sugerir_imports(Nucleo._modulos_de_los_nombres(
            nucleo, {"relevant_skills": skills}))
    except Exception:                                          # noqa: BLE001
        lean.sugerir_imports([])
    r = await lean.check_code(codigo)
    compilados, rondas = 1, 0
    for _ in range(3):
        if r.status != LeanResultStatus.ERROR:
            break
        rep = lean.repair_imports(codigo, r.error_messages)
        if not rep:
            break
        r2 = await lean.check_code(rep)
        compilados += 1
        if not Nucleo._mejora_de_la_reparacion(nucleo, r, r2):
            break
        codigo, r, rondas = rep, r2, rondas + 1
    primero = (r.error_messages or [""])[0]
    tipo = (getattr(r, "error_kinds", None) or [""])[0]
    return {"estado": r.status.name, "errores": len(r.error_messages or []),
            "primer_error": " ".join(primero.split())[:240],
            "clase": clase_de_error(primero, tipo) if r.status == LeanResultStatus.ERROR else "",
            "rondas_de_imports": rondas, "compilados": compilados,
            "segundos": round(time.time() - t0, 1)}


async def main(limite: int) -> int:
    from nucleo.core import Nucleo, NucleoConfig
    from nucleo.grabacion import cargar

    filas = cargar()
    if limite:
        filas = filas[:limite]
    nucleo = Nucleo(NucleoConfig())
    await nucleo.initialize()
    if getattr(nucleo, "_lean", None) is None:
        print("sin cliente de Lean: no hay juez, no se mide")
        return 1
    print("grabaciones: %d · brazos: %s" % (len(filas), ", ".join(BRAZOS)))
    detalle = []
    for i, f in enumerate(filas, 1):
        fila = {"consulta": f["consulta"][:80]}
        for brazo, interruptores in BRAZOS.items():
            fila[brazo] = await pasar(nucleo, f, interruptores)
        detalle.append(fila)
        print("  %2d/%d  %-40s %s" % (
            i, len(filas), f["consulta"][:38],
            "  ".join("%s:%s" % (b, fila[b]["estado"]) for b in BRAZOS)), flush=True)

    elabora = lambda d: d["estado"] in ("SUCCESS", "SORRY")          # noqa: E731
    resumen = {}
    for brazo in BRAZOS:
        xs = [d[brazo] for d in detalle]
        resumen[brazo] = {
            "n": len(xs),
            "estados": dict(collections.Counter(x["estado"] for x in xs)),
            "elaboran": sum(elabora(x) for x in xs),
            "clases_de_error": dict(collections.Counter(
                x["clase"] for x in xs if x["clase"]).most_common()),
            "segundos_medios": round(sum(x["segundos"] for x in xs) / max(1, len(xs)), 1),
            "compilados_medios": round(sum(x["compilados"] for x in xs) / max(1, len(xs)), 2),
        }
    # cada brazo contra el control: prueba de signos exacta, dos colas, sobre
    # los discordantes
    from math import comb
    contra_el_control = {}
    for brazo in list(BRAZOS)[1:]:
        gana = [d["consulta"] for d in detalle
                if elabora(d[brazo]) and not elabora(d["control"])]
        pierde = [d["consulta"] for d in detalle
                  if elabora(d["control"]) and not elabora(d[brazo])]
        n_disc, k = len(gana) + len(pierde), min(len(gana), len(pierde))
        p = (min(1.0, 2 * sum(comb(n_disc, j) for j in range(k + 1)) / 2 ** n_disc)
             if n_disc else 1.0)
        contra_el_control[brazo] = {"gana": gana, "pierde": pierde,
                                    "p_signos": round(p, 4)}
    salida = {
        "que_mide": "cuantas formalizaciones grabadas ELABORAN (SUCCESS o SORRY) "
                    "tras los pasos 2a-2b de produccion, con relaxedAutoImplicit "
                    "apagado y los import del modelo subidos al principio",
        "nulo": "el mismo sistema sin los interruptores (control)",
        "brazos": {b: {"autoimplicit_solo_cortos": a, "subir_los_import": s,
                       "nombres_nuevos_son_avance": v}
                   for b, (a, s, v) in BRAZOS.items()},
        "medido_y_quitado": {
            "completar_la_cabecera_y_autoimplicit": {
                "elaboran": 28, "de": 66, "gana": 2, "pierde": 6, "p_signos": 0.2891,
                "por_que": "el modulo donde se declara un nombre no trae sus "
                           "instancias (Countable ℚ, UniformSpace ℝ): el error "
                           "pasa a «failed to synthesize» y la reparacion ya no "
                           "actua"},
            "solo_autoimplicit": {"elaboran": 34, "de": 66, "gana": 2, "pierde": 0,
                                  "p_signos": 0.5}},
        "fecha": time.strftime("%Y-%m-%d"),
        "n": len(detalle), "resumen": resumen,
        "contra_el_control": contra_el_control,
        "detalle": detalle,
    }
    try:
        from nucleo.graph.huella import huella_viva
        salida["grafo"] = huella_viva()      # la clave que lee scripts/alineacion.py
    except Exception:                                          # noqa: BLE001
        pass
    json.dump(salida, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n" + "=" * 64)
    for brazo in BRAZOS:
        r = resumen[brazo]
        print("  %-12s elaboran %2d/%d  %s  %.1f s, %.2f compilados"
              % (brazo, r["elaboran"], r["n"], r["estados"], r["segundos_medios"],
                 r["compilados_medios"]))
    for brazo, c in contra_el_control.items():
        print("  %-26s gana %d · pierde %d · p = %.4f"
              % (brazo, len(c["gana"]), len(c["pierde"]), c["p_signos"]))
    print("  clases de error del control: %s" % resumen["control"]["clases_de_error"])
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limite", type=int, default=0)
    raise SystemExit(asyncio.run(main(ap.parse_args().limite)))
