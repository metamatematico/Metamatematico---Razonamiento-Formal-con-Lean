# -*- coding: utf-8 -*-
"""El banco de GENERALIDAD del revisor (29-11-2026): ¿sirve fuera del paper modelo?

Pedido del usuario: «que este paper sirva de modelo para reparar, mejorar, integrar
soluciones al sistema, cuando se haga cualquier otra consulta de cualquier otro paper».
Los bancos de verdad (`banco_revisor_texto.py`) son de aritmética de paridad y de
nociones inventadas; el paper modelo es de otra área. Este banco corre, POR EL
MISMO CAMINO QUE LA PÁGINA y con el modelo de verdad, pruebas humanas de libros de texto
de diez áreas (ProofNet: Rudin, Munkres, Axler, Ireland-Rosen, Shakarchi, Putnam, Pugh,
Herstein, Artin, Dummit-Foote), elegidas con una regla fija antes de ver resultados
(`tmp/generalizar_29/seleccion_proofnet.py`):

    data/banco_revisor_generalidad_desarrollo_casos.json   para buscar fallos y arreglarlos
    data/banco_revisor_generalidad_prueba_casos.json       se corre UNA vez al final

EN VIVO Y GRABADO. La primera corrida llama a Haiku 5.5 (clave del `.env`) para leer y
formalizar cada prueba, como la página, y GRABA la lectura y la formalización tal como
salieron del modelo (antes de que Lean las toque). `--repetir <resultado.json>` vuelve a
correr Lean sobre lo grabado SIN volver a leer ni formalizar: así un cambio del código se
mide sobre las MISMAS salidas del modelo, sin el ruido de que Haiku varíe de corrida a
corrida. La pasada de enlace sí vuelve a llamar al modelo (céntimos), salvo con
`--sin-enlace`.

LA VERDAD ES PRESUNTA. Son ejercicios resueltos de libro, pero ProofNet trae pruebas con
erratas (Ireland-Rosen 1.27 dice «uno de dos impares consecutivos es divisible por 4»).
Por eso un «no se sigue» certificado o un «falso» NO se cuentan solos como violación: van
a «a_revisar», y una persona (o el revisor matemático) decide si es una afirmación falsa
del sistema o un error real del texto. La completitud: pasos que se siguen, pasos con
enlace, sin decidir, y cuántas pruebas llegan a «bien hecha».

    python -m scripts.banco_revisor_generalidad --casos data/banco_revisor_generalidad_desarrollo_casos.json
    python -m scripts.banco_revisor_generalidad --casos … --repetir data/banco_revisor_generalidad_desarrollo_2026-11-29.json
    python -m scripts.banco_revisor_generalidad --casos … --sin-enlace [id …]
    python -m scripts.banco_revisor_generalidad --casos … --repetir … --mas-tacticas "grind|field_simp; ring"

`--mas-tacticas` (27-12-2026) añade tácticas a las locales del revisor, solo en esa
corrida: con `--repetir`, lo que cierren de más es suyo.
"""
import copy
import io
import json
import os
import sys
import time
from datetime import datetime

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from nucleo.revisor import decidir as dec                                 # noqa: E402
from nucleo.revisor.formal import Formal, formalizar                      # noqa: E402
from nucleo.revisor.lectura import Lectura, leer                          # noqa: E402
from nucleo.revisor.texto import revisar_texto_sync                       # noqa: E402

#: «se sigue» en cualquiera de sus formas
SE_SIGUE = dec.BIEN + ("trivial", "cierto_biblioteca")
#: los que se siguen con una prueba PROPIA de Lean: sin los que solo repiten lo que tienen
#: delante (`trivial`) ni los que cerró un lema de Mathlib sin usar la razón de la persona
#: (`cierto_biblioteca`). El revisor de medidas (29-11-2026) pidió dar las dos cifras
CON_PRUEBA_PROPIA = tuple(e for e in SE_SIGUE if e not in ("trivial", "cierto_biblioteca"))
#: lo que en una prueba de libro hay que mirar a mano antes de llamarlo violación: los
#: pasos certificados como que no se siguen, también de lo que citan
REFUTA = ("no_se_sigue", "no_se_sigue_de_lo_citado")


def _nucleo():
    from dotenv import dotenv_values
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider
    clave = (dotenv_values(os.path.join(RAIZ, ".env")).get("ANTHROPIC_API_KEY") or "").strip()
    if not clave:
        raise SystemExit("Falta ANTHROPIC_API_KEY en el .env")
    from types import SimpleNamespace
    return SimpleNamespace(_initialized=True, _llm=LLMClient(LLMConfig(
        provider=LLMProvider.ANTHROPIC, model="claude-haiku-5-5", api_key=clave,
        max_tokens=4096)))


def _en_hilo(corrutina):
    """Las llamadas asíncronas del revisor, desde un script: en su propio bucle."""
    import asyncio
    return asyncio.run(corrutina)


def _dolares(gastos) -> float:
    total = 0.0
    for g in gastos or []:
        if isinstance(g, dict):
            total += float(g.get("dolares") or 0.0)
    return round(total, 6)


def a_revisar(caso: dict, rev) -> list:
    """Lo que en una prueba de libro (presunta correcta) hay que mirar a mano: UNA entrada
    por paso refutado (el «no se sigue» de la prueba es el de ese paso: antes salía dos
    veces) y el «falso» del enunciado."""
    out = []
    if rev.veredicto_enunciado == "falso":
        out.append("«falso» del enunciado")
    for k, d in (rev.decisiones or {}).items():
        if d.get("certificado") and d.get("estado") in REFUTA:
            out.append("«%s» certificado en %s" % (
                "no se sigue" if d["estado"] == "no_se_sigue" else "no se sigue de lo que cita",
                k))
    return out


def completitud(rev) -> dict:
    """Cuántos pasos de la persona se siguen, con enlace, sin decidir…"""
    dec_ = rev.decisiones or {}
    suyos = {k: d for k, d in dec_.items() if not str(k).startswith(("cierre:", "contradiccion:",
                                                                      "pegamento"))}
    cuenta = {}
    for d in suyos.values():
        cuenta[d.get("estado", "?")] = cuenta.get(d.get("estado", "?"), 0) + 1
    se_siguen = sum(1 for d in suyos.values() if d.get("estado") in SE_SIGUE)
    # DE QUÉ DEPENDEN (19-12-2026): «se siguen» juntaba los que salen del texto con los que
    # solo valen si vale un hecho que escribió el sistema, y con los que SON ese hecho
    from nucleo.revisor import dependencias as dep
    por_clase = {c: len(ks) for c, ks in dep.recuento(dec_).items()}
    return {"pasos": len(suyos), "se_siguen": se_siguen, "por_clase": por_clase,
            "con_prueba_propia": sum(1 for d in suyos.values()
                                     if d.get("estado") in CON_PRUEBA_PROPIA),
            "con_enlace": cuenta.get("se_sigue_con_enlace", 0),
            "estados": cuenta}


def main(argv: list) -> int:
    ids = list(argv)
    sin_enlace = "--sin-enlace" in ids
    ids = [i for i in ids if i != "--sin-enlace"]
    if "--casos" not in ids:
        raise SystemExit(__doc__)
    k = ids.index("--casos")
    ruta_casos = ids[k + 1]
    ids = ids[:k] + ids[k + 2:]
    grabado = {}
    if "--repetir" in ids:
        k = ids.index("--repetir")
        previo = json.load(io.open(ids[k + 1], encoding="utf-8"))
        grabado = {f["id"]: f["grabado"] for f in previo["filas"] if f.get("grabado")}
        ids = ids[:k] + ids[k + 2:]
    mas = ()
    if "--mas-tacticas" in ids:
        k = ids.index("--mas-tacticas")
        mas = tuple(t.strip().replace("; ", "\n") for t in ids[k + 1].split("|"))
        ids = ids[:k] + ids[k + 2:]
        # `grind` puede gastar los latidos de todas: aparte, con las arriesgadas
        dec.LOCALES = dec.LOCALES + mas
        dec._ARRIESGADAS = dec._ARRIESGADAS | {t for t in mas if "grind" in t}
    casos = json.load(io.open(ruta_casos, encoding="utf-8"))
    if ids:
        casos = [c for c in casos if c["id"] in ids]
    base = os.path.splitext(ruta_casos)[0]
    base = base[:-len("_casos")] if base.endswith("_casos") else base
    sello = datetime.now().strftime("%Y-%m-%d_%H%M")
    salida = "%s_%s%s%s.json" % (base, sello, "_repetido" if grabado else "",
                                 "_mas_tacticas" if mas else "")
    nucleo = _nucleo()
    t_total, filas = time.time(), []
    for c in casos:
        t0 = time.time()
        if c["id"] in grabado:
            lect = Lectura.de_dict(grabado[c["id"]]["lectura"])
            f = Formal.de_dict(grabado[c["id"]]["formal"])
            gastos_modelo = []
        else:
            lect = _en_hilo(leer(nucleo, c["texto"], c["id"]))
            gastos_modelo = [lect.gasto]
            f = None
            if not lect.error:
                f = _en_hilo(formalizar(nucleo, lect))
                gastos_modelo.append(f.gasto)
        # LO QUE DIJO EL MODELO, ANTES DE QUE LEAN LO TOQUE: con esto se repite gratis
        g = {"lectura": copy.deepcopy(lect.a_dict()),
             "formal": copy.deepcopy(f.a_dict()) if f is not None else None}
        # con la lectura fallida, `revisar_texto` vuelve en su primer control, sin formalizar
        rev = None if (lect.error and f is None) else revisar_texto_sync(
            nucleo, c["texto"], c["id"], lectura=lect, formal=f, grabar=False,
            enlazar=not sin_enlace)
        if rev is None:
            fila = {"id": c["id"], "area": c.get("area", ""), "prueba": "no_se_pudo",
                    "enunciado": "no_decidido", "resumen": lect.error, "a_revisar": [],
                    "completitud": {"pasos": 0, "se_siguen": 0, "con_enlace": 0, "estados": {}},
                    "grabado": g, "dolares": _dolares(gastos_modelo),
                    "segundos": round(time.time() - t0, 1)}
        else:
            gastos = gastos_modelo + [x for x in (rev.gasto or [])
                                      if x not in gastos_modelo]
            fila = {"id": c["id"], "area": c.get("area", ""),
                    "prueba": rev.veredicto_prueba, "enunciado": rev.veredicto_enunciado,
                    "ideal_prueba": rev.veredicto_prueba == (c.get("ideal") or {}).get("prueba"),
                    "ideal_enunciado": rev.veredicto_enunciado ==
                    (c.get("ideal") or {}).get("enunciado"),
                    "a_revisar": a_revisar(c, rev), "completitud": completitud(rev),
                    "resumen": rev.resumen,
                    "pasos": {k2: {"estado": d["estado"],
                                   "certificado": bool(d.get("certificado")),
                                   "tactica": d.get("tactica") or "",
                                   "testigo": d.get("testigo") or {},
                                   "nota": (d.get("nota") or "")[:300],
                                   "error": (d.get("error") or "")[:300]}
                              for k2, d in (rev.decisiones or {}).items()},
                    "composicion": rev.motivo_composicion,
                    "avisos": (rev.formal or {}).get("avisos"),
                    "enlaces": (rev.formal or {}).get("enlaces") or [],
                    "enlaces_rechazados": (rev.formal or {}).get("enlaces_rechazados") or [],
                    "grabado": g, "dolares": _dolares(gastos),
                    "segundos": round(time.time() - t0, 1)}
        filas.append(fila)
        cp = fila["completitud"]
        print("%s %-34s %-16s prueba %-12s enunciado %-18s pasos %d/%d (enlace %d) %.4f $ %.0f s"
              % ("?" if fila["a_revisar"] else "·", c["id"], fila["area"], fila["prueba"],
                 fila["enunciado"], cp["se_siguen"], cp["pasos"], cp["con_enlace"],
                 fila["dolares"], fila["segundos"]), flush=True)
        for m in fila["a_revisar"]:
            print("      ? a revisar:", m)
        # se escribe tras cada caso: si la corrida se corta, lo hecho queda
        _escribir(salida, filas, t_total, ruta_casos, bool(grabado), sin_enlace)
    resumen = _escribir(salida, filas, t_total, ruta_casos, bool(grabado), sin_enlace)
    print("\n%s\n→ %s" % (json.dumps(resumen, ensure_ascii=False), salida))
    return 0


def _escribir(salida, filas, t_total, ruta_casos, repetido, sin_enlace) -> dict:
    pasos = sum(f["completitud"]["pasos"] for f in filas)
    resumen = {"fecha": datetime.now().isoformat(timespec="minutes"), "casos": len(filas),
               "fichero_de_casos": ruta_casos, "repetido_de_lo_grabado": repetido,
               "con_enlace": not sin_enlace,
               "bien_hecha": sum(f["prueba"] == "bien_hecha" for f in filas),
               "no_se_pudo": sum(f["prueba"] == "no_se_pudo" for f in filas),
               "pasos": pasos,
               "pasos_que_se_siguen": sum(f["completitud"]["se_siguen"] for f in filas),
               "pasos_con_prueba_propia": sum(f["completitud"].get("con_prueba_propia", 0)
                                              for f in filas),
               "pasos_con_enlace": sum(f["completitud"]["con_enlace"] for f in filas),
               "a_revisar": sum(len(f["a_revisar"]) for f in filas),
               "dolares": round(sum(f["dolares"] for f in filas), 4),
               "segundos": round(time.time() - t_total)}
    io.open(salida, "w", encoding="utf-8").write(
        json.dumps({"resumen": resumen, "filas": filas}, ensure_ascii=False, indent=1))
    return resumen


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
