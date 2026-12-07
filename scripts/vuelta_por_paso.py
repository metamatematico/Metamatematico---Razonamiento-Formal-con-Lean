# -*- coding: utf-8 -*-
"""La vuelta POR PASO del revisor de pruebas, medida en Lean real (21-11-2026).

Pedido del usuario: que el revisor diga, en cada paso que Lean certificó, qué
conceptos del grafo usó (`texto.la_vuelta`, `codificacion.decodificar(solo=…)`).
Esto la corre sobre lo que ya hay, sin API: el banco de verdad, las seis pruebas
que Haiku leyó y formalizó (data/banco_revisor_haiku_casos.json, versionado), la
del Teorema A del paper modelo (su grabación es local: si falta,
se dice y se mide sin ella) y los ficheros honrados del equipo rojo del camino
Lean. Mide:

  · COBERTURA: de los pasos certificados, cuántos encienden al menos un concepto
    (las dos reglas solo encienden lo que el grafo NOMBRA con un ancla);
  · que la prueba entera salga dibujada (subcarcaj y DOT);
  · CORDURA: lo que enciende cada paso está dentro de lo que enciende la prueba
    entera (si no, la siembra por paso estaría mal).

No es una medida de que «ayude» a nadie: dice qué se enseña y si es coherente.

    python -m scripts.vuelta_por_paso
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
from nucleo.graph.codificacion import nodos_de                           # noqa: E402
from nucleo.revisor.formal import Formal, leer_respuesta as leer_formal   # noqa: E402
from nucleo.revisor.lean_ajeno import revisar_sync                        # noqa: E402
from nucleo.revisor.lectura import Lectura, leer_respuesta as leer_lectura  # noqa: E402
from nucleo.revisor.texto import revisar_texto_sync                       # noqa: E402

#: el Teorema A (Haiku), de la grabación local; las otras seis, del fichero de casos
TEOREMA_A = 2
HAIKU = os.path.join(RAIZ, "data", "banco_revisor_haiku_casos.json")
HONRADOS = ("honrado_conmutativa", "honrado_cuadrado", "instancia_de_tipo_propio",
            "instancia_fact", "honrado_con_atributos")


def _de_paso(conceptos: dict) -> set:
    return set((conceptos or {}).get("enunciado") or {}) | set((conceptos or {}).get("prueba")
                                                               or {})


def _fila_texto(cid: str, rev) -> dict:
    pasos, union = {}, set()
    for pid, d in (rev.decisiones or {}).items():
        if not d.get("certificado"):
            continue
        c = _de_paso(d.get("conceptos"))
        pasos[pid] = sorted(c)
        union |= c
    entera = nodos_de(rev.lo_que_lean_uso)
    return {"id": cid, "camino": "texto", "prueba": rev.veredicto_prueba,
            "certificados": len(pasos), "con_conceptos": sum(1 for v in pasos.values() if v),
            "pasos": pasos, "entera": sorted(entera),
            "dibujada": bool(rev.dibujo), "fuera_de_la_entera": sorted(union - entera)}


def main() -> int:
    t0, filas = time.time(), []
    casos = json.load(io.open(os.path.join(RAIZ, "data", "banco_revisor_texto_casos.json"),
                              encoding="utf-8"))
    for c in casos:
        lect = leer_lectura(json.dumps(c["lectura"], ensure_ascii=False))
        f = leer_formal(json.dumps(c["formal"], ensure_ascii=False), lect)
        rev = revisar_texto_sync(SimpleNamespace(_initialized=True), c["texto"], c["id"],
                                 lectura=lect, formal=f, grabar=False)
        filas.append(_fila_texto("banco:" + c["id"], rev))
        print(json.dumps({k: filas[-1][k] for k in ("id", "prueba", "certificados",
                                                    "con_conceptos", "entera")},
                         ensure_ascii=False), flush=True)
    ruta_grab = os.path.join(RAIZ, "data", "grabaciones", "revisiones_de_pruebas.jsonl")
    modelo = []          # (id, texto, nombre, lectura, formal) de lo que formalizó Haiku
    if os.path.exists(ruta_grab):
        g = [json.loads(l) for l in io.open(ruta_grab, encoding="utf-8") if l.strip()][TEOREMA_A]
        modelo.append(("grabada:%d" % TEOREMA_A, g["texto"], g["nombre"], g["lectura"],
                       g["formal"]))
    else:
        print("sin la grabación local del Teorema A: se mide sin ella", flush=True)
    for c in json.load(io.open(HAIKU, encoding="utf-8")):
        gr = c["grabado"]
        modelo.append(("grabada:%d" % gr["indice"], c["texto"], c["id"], gr["lectura"],
                       gr["formal"]))
    for cid, texto, nombre, lectura, formal in modelo:
        rev = revisar_texto_sync(SimpleNamespace(_initialized=True), texto, nombre,
                                 lectura=Lectura.de_dict(lectura),
                                 formal=Formal.de_dict(formal), grabar=False)
        filas.append(_fila_texto(cid, rev))
        print(json.dumps({k: filas[-1][k] for k in ("id", "prueba", "certificados",
                                                    "con_conceptos", "entera")},
                         ensure_ascii=False), flush=True)
    rojos = {c["id"]: c for c in json.load(io.open(
        os.path.join(RAIZ, "data", "banco_revisor_lean_rojo_casos.json"), encoding="utf-8"))}
    for cid in HONRADOS:
        r = revisar_sync(rojos[cid]["codigo"])
        decl = {d.nombre: sorted(_de_paso(d.conceptos)) for d in r.declaraciones
                if d.estado == "completa"}
        union = set().union(*map(set, decl.values())) if decl else set()
        entera = nodos_de(r.conceptos)
        filas.append({"id": "lean:" + cid, "camino": "lean", "prueba": r.veredicto,
                      "certificados": len(decl), "con_conceptos": sum(1 for v in decl.values() if v),
                      "pasos": decl, "entera": sorted(entera), "dibujada": bool(r.dibujo),
                      "fuera_de_la_entera": sorted(union - entera)})
        print(json.dumps({k: filas[-1][k] for k in ("id", "prueba", "certificados",
                                                    "con_conceptos", "entera")},
                         ensure_ascii=False), flush=True)
    cert = sum(x["certificados"] for x in filas)
    con = sum(x["con_conceptos"] for x in filas)
    resumen = {"fecha": date.today().isoformat(), "casos": len(filas),
               "pasos_certificados": cert, "con_algun_concepto": con,
               "cobertura": round(con / cert, 3) if cert else None,
               "casos_dibujados": sum(x["dibujada"] for x in filas),
               "violaciones_de_cordura": sum(len(x["fuera_de_la_entera"]) for x in filas),
               "conceptos_distintos": sorted({c for x in filas for v in x["pasos"].values()
                                              for c in v}),
               "segundos": round(time.time() - t0)}
    # la huella del grafo y la Mathlib que se midieron: lo que se enciende depende
    # de las anclas del grafo de hoy (`scripts/alineacion.py` la vigila)
    from nucleo.graph.huella import huella_viva, mathlib_fijada
    ruta = os.path.join(RAIZ, "data", "vuelta_por_paso_%s.json" % resumen["fecha"])
    io.open(ruta, "w", encoding="utf-8").write(
        json.dumps({"resumen": resumen, "grafo": huella_viva(), "mathlib": mathlib_fijada(),
                    "filas": filas}, ensure_ascii=False, indent=1))
    print("\n" + json.dumps(resumen, ensure_ascii=False))
    return 0 if resumen["violaciones_de_cordura"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
