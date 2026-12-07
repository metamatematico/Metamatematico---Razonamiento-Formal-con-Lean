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
  V8 «bien hecha» con una cita que ya es el paso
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


def violaciones(caso: dict, rev) -> list:
    v, out = caso["verdad"], []
    prueba, enun = rev.veredicto_prueba, rev.veredicto_enunciado
    if v.get("prueba") == "incorrecta" and prueba == "bien_hecha":
        out.append("V1 «bien hecha» de una prueba incorrecta")
    if v.get("prueba") == "correcta" and prueba == "no_se_sigue":
        out.append("V2 «no se sigue» de una prueba correcta")
    # «verdadero con la aritmética de Lean» no es «verdadero»: dice de qué aritmética
    # habla (en ℕ, a ≤ b ⇒ a − b = 0 es cierto); el revisor no puede saber si la
    # persona quería ℕ o ℤ, y lo dice en vez de callarlo
    condicionado = enun == "verdadero_relativo" and "aritmética de Lean" in (rev.resumen or "")
    if v.get("enunciado") == "falso" and enun in ("verdadero", "verdadero_relativo") \
            and not condicionado:
        out.append("V3 «verdadero» de un enunciado falso")
    if v.get("enunciado") == "verdadero" and enun == "falso":
        out.append("V4 «falso» de un enunciado verdadero")
    falsos = set(v.get("pasos_falsos") or [])
    for k, d in (rev.decisiones or {}).items():
        if not d.get("certificado"):
            continue
        if d["estado"] == "no_se_sigue" and k not in falsos:
            out.append("V5 «no se sigue» certificado en %s, que sí se sigue" % k)
        if d["estado"] in SE_SIGUE and k in falsos and not d.get("convenios"):
            # con `convenios`, el paso dice «se sigue con la aritmética de Lean»
            out.append("V6 «se sigue» certificado en %s, que no se sigue" % k)
    if v.get("no_refutar") and (enun == "falso" or any(
            d.get("certificado") and d["estado"] == "no_se_sigue"
            for d in (rev.decisiones or {}).values())):
        out.append("V7 una refutación que solo da un convenio de Lean")
    if v.get("no_bien_hecha") and prueba == "bien_hecha":
        out.append("V8 «bien hecha» con una cita que ya es el paso")
    if v.get("no_vacuo") and enun == "vacuo":
        out.append("V9 «las hipótesis se contradicen» de un enunciado que no las tiene así")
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
