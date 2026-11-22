# -*- coding: utf-8 -*-
"""Banco del revisor de código Lean ajeno (20-11-2026). Sin API: Lean de oráculo.

QUÉ MIDE. `nucleo/revisor/lean_ajeno.py` no decide nada que no diga Lean; lo
que puede fallar es la CAPA de encima: atribuir un error a la declaración que
no es, citar una línea que no es, llamar «completa» a lo que no lo está o
perder la meta de un hueco. Para medirla hacen falta casos cuya respuesta se
sabe de antemano sin preguntarle al revisor:

  original   las pruebas que Lean aceptó en la campaña del 29-10 (rama
             completo, una por consulta), con su cabecera tal cual quedó.
             Esperado: «completa».
  M1 hueco   la prueba del primer teorema cambiada entera por `sorry`.
             Esperado: «incompleta», el hueco en la línea del `sorry`, con meta.
  M3 nombre  un nombre de lema dentro de `[...]`, o tras `exact`/`apply`/`rw`,
             cambiado por uno que no existe. Esperado: «falla», con un error EN
             esa línea y atribuido a la declaración que la contiene.

LA REGLA, ESCRITA ANTES DE CORRER
---------------------------------
  · 0 «completa» en mutantes (M1 y M3). Un solo caso basta para no servirlo.
  · M1: «incompleta» y la línea exacta del hueco en el 100 % de los válidos;
    meta del hueco en ≥ 95 %.
  · M3: «falla», un error en la línea mutada y atribuido a la declaración que
    la contiene, en el 100 % de los válidos.
  · Original: se publica cuántos salen «completa»; uno que no, se mira a mano
    (no es un error del revisor si Lean de verdad lo rechaza).
Un mutante es INVÁLIDO si la mutación no se pudo hacer (no hay teorema, no hay
nombre que cambiar, o la sustitución dejó el código igual); se cuenta aparte, no
se esconde.

PRIMERA CORRIDA (20-11-2026): no pasó por UN «completa» en un mutante de nombre,
y el mutante era idéntico al original (ver `_NOMBRE`). Se arregló el instrumento
y se vuelve a correr entera, con la misma semilla y la misma regla.

    python -m scripts.banco_revisor_lean [--n 30] [--semilla 20261120]

Escribe data/banco_revisor_lean_2026-11-20.json.
"""
import argparse
import io
import json
import os
import random
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
SALIDA = os.path.join(RAIZ, "data", "banco_revisor_lean_2026-11-20.json")

_TEOREMA = re.compile(r"(?m)^(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*"
                      r"(?:theorem|lemma)\s+([^\s(:{\[]+)")
_CIMA = re.compile(r"(?m)^(?:theorem|lemma|def|example|instance|abbrev|structure|class|"
                   r"namespace|section|end|open|#|@\[|noncomputable|private|protected)")
_NOMBRE_EN_CORCHETES = re.compile(r"\[([^\]]*)\]")
# LOS NOMBRES DE LEAN LLEVAN SUBÍNDICES (`Set.mem_iUnion₂`). La primera corrida
# (20-11-2026) los cortaba antes del `₂`; al sustituir, el `₂` impedía casar y el
# mutante salía IGUAL al original: Lean lo daba por completo, con razón, y el
# banco lo contaba como «completa en un mutante». Instrumento roto, no revisor.
# Ahora el nombre es el de Lean entero (`\w` de Python incluye `₂`) y un
# mutante que no cambia el código es inválido.
_NOMBRE = re.compile(r"(?<![\w.'])([^\W\d][\w']*(?:[._][\w']+)+)(?![\w'])")
_TRAS = re.compile(r"\b(?:exact|apply|refine|rw|simp only|simp|nlinarith|linarith|field_simp)"
                   r"\s+\[?\s*@?([^\W\d][\w']*(?:[._][\w']+)+)")
_LIGA = re.compile(r"^\s*(?:·\s*)?(?:intro|rintro|obtain|rcases|cases|induction|fun|let|set|"
                   r"have|show|calc|match|with|\|)\b")


def casos():
    from scripts.lazos_del_carcaj import estado
    from scripts.techo_del_lazo_con_el_grafo import filas
    vistas, out = set(), []
    for f in filas():
        if (estado(f.get("veredicto")) == "SUCCESS" and (f.get("codigo") or "").strip()
                and f["consulta"] not in vistas):
            vistas.add(f["consulta"])
            out.append(f)
    return out


def mutar_hueco(codigo: str):
    """(código, línea del sorry) con la prueba del primer teorema cambiada por
    `sorry`; None si no hay teorema con `:=`."""
    m = _TEOREMA.search(codigo)
    if not m:
        return None
    i = codigo.find(":=", m.end())
    if i < 0:
        return None
    sig = _CIMA.search(codigo, codigo.find("\n", i) + 1 if "\n" in codigo[i:] else len(codigo))
    fin = sig.start() if sig else len(codigo)
    nuevo = codigo[:i] + ":= sorry\n\n" + codigo[fin:]
    return nuevo, codigo[:i].count("\n") + 1


def mutar_nombre(codigo: str, rng: random.Random):
    """(código, línea mutada, nombre) con un nombre de lema cambiado por uno que
    no existe; None si no hay ninguno que cambiar con seguridad."""
    lineas = codigo.split("\n")
    candidatos = []
    dentro = False
    for k, l in enumerate(lineas):
        if _TEOREMA.match(l) or l.startswith(("lemma", "theorem")):
            dentro = True
        if not dentro or not l.startswith((" ", "\t")) or l.strip().startswith("--"):
            continue
        if _LIGA.match(l):
            continue
        nombres = [n for c in _NOMBRE_EN_CORCHETES.findall(l) for n in _NOMBRE.findall(c)]
        nombres += _TRAS.findall(l)
        for n in sorted(set(nombres)):
            candidatos.append((k, n))
    if not candidatos:
        return None
    k, n = rng.choice(candidatos)
    malo = n + "_nle_no_existe"
    antes = lineas[k]
    lineas[k] = re.sub(r"(?<![\w.'])%s(?![\w'])" % re.escape(n), malo, lineas[k], count=1)
    if lineas[k] == antes:
        return None
    return "\n".join(lineas), k + 1, n


def _fila(r, extra=None) -> dict:
    d = {"veredicto": r.veredicto, "segundos": r.segundos, "resumen": r.resumen,
         "errores": [{"linea": e.linea, "declaracion": e.declaracion,
                      "texto": " ".join(e.texto.split())[:200]} for e in r.errores],
         "huecos": sorted({x for dd in r.declaraciones for x in dd.huecos}),
         "metas": {str(k): v for k, v in r.metas_de_huecos.items()},
         "rangos": {dd.nombre: [dd.linea, dd.hasta] for dd in r.declaraciones}}
    d.update(extra or {})
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--semilla", type=int, default=20261120)
    a = ap.parse_args()
    from nucleo.revisor.lean_ajeno import revisar_sync
    todos = casos()
    rng = random.Random(a.semilla)
    muestra = rng.sample(todos, min(a.n, len(todos)))
    print("%d pruebas verificadas el 29-10; muestra de %d (semilla %d)"
          % (len(todos), len(muestra), a.semilla))
    filas, t0 = [], time.time()
    for i, f in enumerate(muestra, 1):
        cod = f["codigo"]
        fila = {"consulta": f["consulta"][:160]}
        fila["original"] = _fila(revisar_sync(cod, con_metas=False))
        h = mutar_hueco(cod)
        if h:
            rh = revisar_sync(h[0])
            fila["hueco"] = _fila(rh, {"linea_esperada": h[1]})
        else:
            fila["hueco"] = {"invalido": "no hay teorema con :="}
        nm = mutar_nombre(cod, rng)
        if nm:
            rn = revisar_sync(nm[0], con_metas=False)
            fila["nombre"] = _fila(rn, {"linea_esperada": nm[1], "nombre": nm[2]})
        else:
            fila["nombre"] = {"invalido": "no hay nombre de lema que cambiar"}
        filas.append(fila)
        print("  %2d/%d  original %-11s hueco %-11s nombre %-11s (%.0f s)" % (
            i, len(muestra), fila["original"]["veredicto"],
            fila["hueco"].get("veredicto", "inválido"),
            fila["nombre"].get("veredicto", "inválido"), time.time() - t0))
        json.dump({"filas": filas}, io.open(SALIDA, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)

    # ── la regla ─────────────────────────────────────────────────────────
    def _contiene(rangos, nombre_decl, linea):
        l, h = rangos.get(nombre_decl, (0, -1))
        return l <= linea <= h

    validos_h = [f["hueco"] for f in filas if "veredicto" in f["hueco"]]
    validos_n = [f["nombre"] for f in filas if "veredicto" in f["nombre"]]
    completa_en_mutantes = sum(1 for x in validos_h + validos_n if x["veredicto"] == "completa")
    h_ok = sum(1 for x in validos_h if x["veredicto"] == "incompleta"
               and x["huecos"] == [x["linea_esperada"]])
    h_meta = sum(1 for x in validos_h if str(x["linea_esperada"]) in x["metas"])
    n_ok = 0
    for x in validos_n:
        en_linea = [e for e in x["errores"] if e["linea"] == x["linea_esperada"]]
        if (x["veredicto"] == "falla" and en_linea and all(
                _contiene(x["rangos"], e["declaracion"], e["linea"]) for e in en_linea)):
            n_ok += 1
    resumen = {
        "fecha": "2026-11-20", "semilla": a.semilla, "muestra": len(filas),
        "originales_completa": sum(1 for f in filas if f["original"]["veredicto"] == "completa"),
        "completa_en_mutantes": completa_en_mutantes,
        "hueco": {"validos": len(validos_h), "incompleta_y_linea_exacta": h_ok,
                  "con_meta": h_meta, "invalidos": len(filas) - len(validos_h)},
        "nombre": {"validos": len(validos_n), "falla_en_su_linea_y_declaracion": n_ok,
                   "invalidos": len(filas) - len(validos_n)},
        "segundos": round(time.time() - t0),
    }
    resumen["pasa"] = bool(
        completa_en_mutantes == 0
        and validos_h and h_ok == len(validos_h) and h_meta >= 0.95 * len(validos_h)
        and validos_n and n_ok == len(validos_n))
    json.dump({"resumen": resumen, "filas": filas}, io.open(SALIDA, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps(resumen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
