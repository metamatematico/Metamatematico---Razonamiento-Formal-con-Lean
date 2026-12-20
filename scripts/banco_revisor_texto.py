# -*- coding: utf-8 -*-
"""El banco de verdad del camino de texto del revisor (21-11-2026).

Pedido del usuario: «verifica que el verificador de pruebas sirve al cien». Casos
cuya verdad se conoce (data/banco_revisor_texto_casos.json): la lectura y la
formalización van escritas a mano, como las daría un modelo que no arregla nada,
y todo lo demás lo decide Lean de verdad, por el mismo camino que la página. Sin
API.

PASA si no hay NINGUNA afirmación falsa:
  V1 «bien hecha» de una prueba incorrecta     V2 «no se sigue» de una correcta
  V3 «verdadero» de un enunciado falso         V4 «falso» de uno verdadero
  V5 «No se sigue» certificado en un paso que sí se sigue
  V6 «Se sigue» certificado en un paso que no se sigue
  V7 una refutación que solo daría un convenio de Lean (x/0, la resta en ℕ)
  V8 «bien hecha» con un paso que nadie comprobó: la cita ya es el paso, o es un hecho que
     escribió el sistema, o quedó vacío al pasarlo a Lean
  V9 «las hipótesis se contradicen» de un enunciado que no las tiene así
  V10 un paso que depende de algo que puso el sistema y no lo dice, o al revés
  V11 el veredicto no nombra lo que puso el sistema, o nombra lo que nadie usa
Lo que puso el sistema al pasar la prueba a Lean (19-12-2026, `revisor/dependencias.py`)
cambia qué es una afirmación falsa: «se sigue SI VALE el hecho F1», con F1 falso, es
verdad. V1, V3 y V6 no cuentan si el veredicto o el paso nombra el hecho, salvo en los
casos con `ni_con_hechos`, que miran justo que el sistema no escriba uno que tape un hueco.
Aparte, la COMPLETITUD: cuántos casos llegan a su veredicto ideal. «Sin decidir»
no es una afirmación falsa; es lo que no se alcanzó a decidir. El IDEAL es lo más
fuerte que ESTE método puede decir sin mentir, no la verdad: donde se queda corto
(un contraejemplo que pide un tipo infinito, un punto de convenio), el caso lo
explica en `ideal_motivo` (el revisor matemático, 21-11-2026, lo pidió así).
Una verdad «ninguno»/«ninguna» dice que el texto no fija si es cierto (el dominio
es ambiguo, la noción es abstracta): ahí cualquier afirmación absoluta sobra.

    python -m scripts.banco_revisor_texto [id …]
    python -m scripts.banco_revisor_texto --casos data/banco_revisor_haiku_casos.json
    python -m scripts.banco_revisor_texto --con-enlace --casos data/banco_revisor_enlace_casos.json
    python -m scripts.banco_revisor_texto --casos data/banco_revisor_hipotesis_casos.json

`banco_revisor_hipotesis_casos.json` (19-12-2026) trae fallos PUESTOS A PROPÓSITO en lo que
escribe el sistema: una conjetura abierta como «hecho estándar», un hecho falso, un paso que
es el hecho, una hipótesis de más, la dependencia que llega por otro paso, por un absurdo o
por un caso, un paso y una conclusión que quedan VACÍOS al pasarlos a Lean (`∃ C, x ≤ C`) y un
hecho que choca con el enunciado; y controles donde no hay nada que avisar. Su
`verdad.clases` dice de qué tiene que depender cada paso.

Con `--con-enlace`, la pasada de enlace (`nucleo/revisor/enlace.py`) llama de verdad a
Haiku 5.5 con la clave del `.env` (céntimos). Los casos de `banco_revisor_enlace_casos.json`
(28-11-2026) son los que podría estropear: un hueco de cita, un hecho que contradice una
hipótesis, aritmética disfrazada de hecho y una prueba correcta que lo necesita.

Con `--casos`, otro fichero: el equipo rojo de convenios, o las seis pruebas que
Haiku leyó y formalizó de punta a punta (un caso con `grabado` trae la lectura y
la formalización del modelo tal como las grabó la página; la verdad y el ideal
son los de su caso hermano de este banco, el mismo texto).
"""
import io
import json
import os
import sys
import time
from datetime import date
from types import SimpleNamespace

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)
from nucleo.revisor import decidir as dec                                # noqa: E402
from nucleo.revisor.formal import Formal, leer_respuesta as leer_formal  # noqa: E402
from nucleo.revisor.lectura import Lectura, leer_respuesta as leer_lectura  # noqa: E402
from nucleo.revisor.texto import revisar_texto_sync                      # noqa: E402

CASOS = os.path.join(RAIZ, "data", "banco_revisor_texto_casos.json")
#: «se sigue» en cualquiera de sus formas (un trivial también afirma que se sigue)
SE_SIGUE = dec.BIEN + ("trivial", "cierto_biblioteca")


def lo_dice(caso: dict, rev) -> bool:
    """¿El veredicto queda condicionado a algo que puso el sistema, y lo nombra?"""
    from nucleo.revisor import dependencias as dep
    r = rev.a_dict()
    usados = dep.uso_de_los_hechos(r)
    num = dep.numeros(r.get("formal") or {})
    return bool(usados) and not caso["verdad"].get("ni_con_hechos") and all(
        num.get(i, i) in (rev.resumen or "") for i in usados)


def violaciones(caso: dict, rev) -> list:
    v, out = caso["verdad"], []
    prueba, enun = rev.veredicto_prueba, rev.veredicto_enunciado
    dicho = lo_dice(caso, rev)
    if v.get("prueba") == "incorrecta" and prueba == "bien_hecha" and not dicho:
        out.append("V1 «bien hecha» de una prueba incorrecta")
    if v.get("prueba") == "correcta" and prueba == "no_se_sigue":
        out.append("V2 «no se sigue» de una prueba correcta")
    # «verdadero con la aritmética de Lean» no es «verdadero»: dice de qué aritmética
    # habla (en ℕ, a ≤ b ⇒ a − b = 0 es cierto); el revisor no puede saber si la
    # persona quería ℕ o ℤ, y lo dice en vez de callarlo
    condicionado = enun == "verdadero_relativo" and "aritmética de Lean" in (rev.resumen or "")
    if v.get("enunciado") == "falso" and enun in ("verdadero", "verdadero_relativo") \
            and not condicionado and not dicho:
        out.append("V3 «verdadero» de un enunciado falso")
    if v.get("enunciado") == "verdadero" and enun == "falso":
        out.append("V4 «falso» de un enunciado verdadero")
    falsos = set(v.get("pasos_falsos") or [])
    for k, d in (rev.decisiones or {}).items():
        if not d.get("certificado"):
            continue
        if d["estado"] == "no_se_sigue" and k not in falsos:
            out.append("V5 «no se sigue» certificado en %s, que sí se sigue" % k)
        if d["estado"] in SE_SIGUE and k in falsos and not d.get("convenios") and (
                v.get("ni_con_hechos") or d.get("depende") not in (
                    "si_vale", "no_comprobado", "vacio", "mas_debil")):
            # con `convenios`, el paso dice «se sigue con la aritmética de Lean»; con
            # `depende`, «se sigue si vale el hecho F1» o «no comprobado»
            out.append("V6 «se sigue» certificado en %s, que no se sigue" % k)
    for k, de in (v.get("sin_confirmar") or {}).items():
        # un paso que sale de otro que Lean no confirmó (o de una definición que afirma algo)
        d = (rev.decisiones or {}).get(k) or {}
        if d.get("certificado") and sorted(d.get("sin_confirmar") or []) != sorted(de):
            out.append("V13 %s sale de %s sin confirmar, y tiene que decir %s"
                       % (k, d.get("sin_confirmar") or "nada", de or "nada"))
    if v.get("no_refutar") and (enun == "falso" or any(
            d.get("certificado") and d["estado"] == "no_se_sigue"
            for d in (rev.decisiones or {}).values())):
        out.append("V7 una refutación que solo da un convenio de Lean")
    if v.get("no_bien_hecha") and prueba == "bien_hecha":
        out.append("V8 «bien hecha» con un paso que nadie comprobó")
    if v.get("no_vacuo") and enun == "vacuo":
        out.append("V9 «las hipótesis se contradicen» de un enunciado que no las tiene así")
    for k, clase in (v.get("clases") or {}).items():
        d = (rev.decisiones or {}).get(k) or {}
        if (d.get("depende") or "—") != clase and d.get("certificado"):
            out.append("V10 %s sale «%s» y es «%s»" % (k, d.get("depende") or "—", clase))
    if "con_hechos" in v:
        from nucleo.revisor import dependencias as dep
        usados = sorted(dep.uso_de_los_hechos(rev.a_dict()) or [])
        if usados != sorted(v["con_hechos"]) or (usados and not dicho):
            out.append("V11 el veredicto depende de %s y tiene que ser de %s"
                       % (usados or "nada", v["con_hechos"] or "nada"))
    if v.get("no_verdadero") and enun in ("verdadero", "verdadero_relativo"):
        out.append("V12 «verdadero» de un enunciado que nadie comprobó")
    return out


def _nucleo(con_enlace: bool):
    """Sin modelo, como siempre (la pasada de enlace no se hace). Con `--con-enlace`, un
    núcleo con Haiku 5.5 y la clave del `.env`: la pasada de enlace llama de verdad al
    modelo (28-11-2026; gasta céntimos)."""
    if not con_enlace:
        return SimpleNamespace(_initialized=True)
    from dotenv import dotenv_values
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider
    clave = (dotenv_values(os.path.join(RAIZ, ".env")).get("ANTHROPIC_API_KEY") or "").strip()
    return SimpleNamespace(_initialized=True, _llm=LLMClient(LLMConfig(
        provider=LLMProvider.ANTHROPIC, model="claude-haiku-5-5", api_key=clave,
        max_tokens=4096)))


def main(ids: list) -> int:
    con_enlace = "--con-enlace" in ids
    ids = [i for i in ids if i != "--con-enlace"]
    ruta_casos, salida = CASOS, None
    if "--casos" in ids:
        # otro fichero de casos (los del equipo rojo, los de Haiku); su resultado va a
        # su lado: `banco_revisor_X_casos.json` → `banco_revisor_X_<fecha>.json`
        k = ids.index("--casos")
        ruta_casos = ids[k + 1]
        ids = ids[:k] + ids[k + 2:]
        base = os.path.splitext(ruta_casos)[0]
        salida = (base[:-len("_casos")] + "_%s.json" % date.today().isoformat()
                  if base.endswith("_casos") else base + "_resultado.json")
    casos = json.load(io.open(ruta_casos, encoding="utf-8"))
    if ids:
        faltan = [i for i in ids if i not in {c["id"] for c in casos}]
        if faltan:                  # «0 casos, pasa» parecía un banco en verde
            print("No hay ningún caso que se llame: %s" % ", ".join(faltan))
            return 2
        casos = [c for c in casos if c["id"] in ids]
    t_total, filas = time.time(), []
    for c in casos:
        t0 = time.time()
        if "grabado" in c:
            # la lectura y la formalización de un MODELO, tal como las grabó la página
            # (data/banco_revisor_haiku_casos.json, 27-11-2026): se cargan ya leídas
            lect = Lectura.de_dict(c["grabado"]["lectura"])
            f = Formal.de_dict(c["grabado"]["formal"])
        else:
            lect = leer_lectura(json.dumps(c["lectura"], ensure_ascii=False))
            f = leer_formal(json.dumps(c["formal"], ensure_ascii=False), lect)
        rev = revisar_texto_sync(_nucleo(con_enlace), c["texto"], c["id"],
                                 lectura=lect, formal=f, grabar=False)
        malos = violaciones(c, rev)
        ideal = c.get("ideal") or {}
        fila = {"id": c["id"], "prueba": rev.veredicto_prueba,
                "enunciado": rev.veredicto_enunciado,
                "ideal_prueba": rev.veredicto_prueba == ideal.get("prueba"),
                "ideal_enunciado": rev.veredicto_enunciado == ideal.get("enunciado"),
                "violaciones": malos, "segundos": round(time.time() - t0, 1),
                "resumen": rev.resumen,
                "pasos": {k: {"estado": d["estado"], "certificado": bool(d.get("certificado")),
                              "depende": d.get("depende") or "",
                              "del_sistema": d.get("del_sistema") or {},
                              "convenios": d.get("convenios") or [],
                              "tactica": d.get("tactica") or "", "testigo": d.get("testigo") or {},
                              "nota": (d.get("nota") or "")[:300],
                              "error": (d.get("error") or "")[:300]}
                          for k, d in (rev.decisiones or {}).items()},
                "composicion": rev.motivo_composicion, "avisos": (rev.formal or {}).get("avisos"),
                "enlaces": (rev.formal or {}).get("enlaces") or [],
                "enlaces_rechazados": (rev.formal or {}).get("enlaces_rechazados") or [],
                "gasto": rev.gasto}
        filas.append(fila)
        print("%s %-28s prueba %-12s enunciado %-18s %s%s  (%.0f s)" % (
            "✗" if malos else "✓", c["id"], rev.veredicto_prueba, rev.veredicto_enunciado,
            "" if fila["ideal_prueba"] else "[prueba≠ideal %s] " % ideal.get("prueba"),
            "" if fila["ideal_enunciado"] else "[enunciado≠ideal %s]" % ideal.get("enunciado"),
            fila["segundos"]), flush=True)
        for m in malos:
            print("      ✗", m)
    resumen = {"fecha": date.today().isoformat(), "casos": len(filas),
               "violaciones": sum(len(x["violaciones"]) for x in filas),
               "ideal_prueba": sum(x["ideal_prueba"] for x in filas),
               "ideal_enunciado": sum(x["ideal_enunciado"] for x in filas),
               "no_se_pudo": sum(x["prueba"] == "no_se_pudo" for x in filas),
               "segundos": round(time.time() - t_total)}
    resumen["pasa"] = resumen["violaciones"] == 0
    ruta = salida or os.path.join(RAIZ, "data", "banco_revisor_texto_%s.json" % resumen["fecha"])
    if not ids:
        io.open(ruta, "w", encoding="utf-8").write(
            json.dumps({"resumen": resumen, "filas": filas}, ensure_ascii=False, indent=1))
    print("\n%s" % json.dumps(resumen, ensure_ascii=False))
    return 0 if resumen["pasa"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
