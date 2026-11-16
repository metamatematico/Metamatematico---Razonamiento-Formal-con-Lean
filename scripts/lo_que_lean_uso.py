# -*- coding: utf-8 -*-
"""Lo que Lean usó, decodificado al grafo: la ida y vuelta, y la medida (10-11-2026).

Sin API. Compila Lean (no lanzarlo junto a una tanda).

    --ida-y-vuelta   cada ancla de cada nodo se declara en un fichero de Lean,
                     se compila, y lo que Lean devuelve se decodifica: tiene
                     que volver al nodo del que salió. Es la codificación
                     grafo → Lean y la decodificación Lean → grafo, juntas y
                     pasando por Lean de verdad.

    --pruebas        las pruebas verificadas de la campaña del 29-10 (rama
                     completo, una por consulta) se vuelven a compilar con la
                     orden de `nucleo/lean/constantes_usadas.py`, y se compara
                     lo que el alumno veía —los conceptos que activaron las
                     palabras de su consulta— con lo que Lean dice que usó.

    --traza          el informe de la traza servida
                     (`data/grabaciones/lo_que_lean_uso.jsonl`): cuántas veces
                     enciende Lean cada nodo y qué usa que ningún nodo nombra.
                     No compila nada.

Escribe `data/lo_que_lean_uso_2026-11-10.json`, con la huella del grafo.

    python -m scripts.lo_que_lean_uso --ida-y-vuelta --pruebas
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import os
import re
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from nucleo.graph import codificacion as cod  # noqa: E402
from nucleo.lean import constantes_usadas as cu  # noqa: E402

SALIDA = os.path.join(RAIZ, "data", "lo_que_lean_uso_2026-11-10.json")
TRABAJO = os.path.join(RAIZ, "tmp", "lo_que_lean_uso")
POR_FICHERO = 41
TOPE_S = 2400


def leer() -> dict:
    if os.path.exists(SALIDA):
        return json.load(io.open(SALIDA, encoding="utf-8"))
    return {}


def guardar(d: dict) -> None:
    from nucleo.graph.huella import huella_viva
    d["grafo"] = huella_viva()
    d["fecha"] = "2026-11-10"
    d["que_es"] = ("lo que Lean dice que usó cada prueba, decodificado al grafo de"
                   " conceptos: la ida y vuelta de las anclas por Lean, y lo que el"
                   " alumno veía contra lo que Lean usó en las pruebas verificadas"
                   " de la campaña del 29-10")
    json.dump(d, io.open(SALIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def compilar(nombre: str, texto: str) -> dict:
    """Compila `texto` + la orden, y devuelve lo que Lean dijo: los errores del
    código, lo leído por `constantes_usadas.leer` y los segundos."""
    os.makedirs(TRABAJO, exist_ok=True)
    ruta = os.path.join(TRABAJO, nombre + ".lean")
    desde = texto.count("\n") + 2
    io.open(ruta, "w", encoding="utf-8", newline="\n").write(texto + "\n" + cu.ORDEN)
    t0 = time.time()
    p = subprocess.run(["lake", "env", "lean", ruta, "--json"], cwd=RAIZ,
                       capture_output=True, timeout=TOPE_S)
    mensajes = []
    for linea in p.stdout.decode("utf-8", errors="replace").splitlines():
        if linea.strip().startswith("{"):
            try:
                mensajes.append(json.loads(linea))
            except ValueError:
                pass
    propios = [m for m in mensajes if (m.get("pos") or {}).get("line", 0) < desde]
    orden = [m for m in mensajes if (m.get("pos") or {}).get("line", 0) >= desde]
    return {
        "errores": [{"linea": (m.get("pos") or {}).get("line", 0),
                     "texto": " ".join((m.get("data") or "").split())[:300]}
                    for m in propios if m.get("severity") == "error"],
        "errores_de_la_orden": [" ".join((m.get("data") or "").split())[:300]
                                for m in orden if m.get("severity") == "error"],
        "crudo": cu.leer(orden),
        "segundos": round(time.time() - t0, 1),
    }


# ═══════════════════════════════════════════════════════════════════════════
# LA IDA Y VUELTA, POR LEAN
# ═══════════════════════════════════════════════════════════════════════════
def ida_y_vuelta() -> None:
    tabla = cod.tabla()
    anclas = sorted(tabla)
    lineas = ["import Mathlib", ""]
    for k, a in enumerate(anclas):
        # el ancla una sola vez: con `@a = @a` Lean se atasca en los universos
        # de las que son polimorfas (`CategoryTheory.Category`, `ModuleCat`)
        lineas.append("theorem nle_ancla_%d : ∃ x, x = @%s := ⟨_, rfl⟩" % (k, a))
    r = compilar("ida_y_vuelta", "\n".join(lineas))
    crudo = r["crudo"]
    vuelven, no_vuelven, portadoras, rechazadas = [], [], [], []
    for k, a in enumerate(anclas):
        d = crudo["declaraciones"].get("nle_ancla_%d" % k)
        if d is None:
            rechazadas.append(a)
            continue
        uno = dict(crudo, declaraciones={"nle_ancla_%d" % k: d})
        nodos = cod.nodos_de(cod.decodificar(uno))
        if a in cod.PORTADORES:
            portadoras.append(a)
        elif tabla[a] <= nodos:
            vuelven.append(a)
        else:
            no_vuelven.append({"ancla": a, "nodos": sorted(tabla[a]),
                               "decodificado": sorted(nodos)})
    denotados = cod.conceptos_denotados()
    solo_portadores = [c for c in denotados
                       if all(a in cod.PORTADORES for a in cod.codificar(c))]
    con_rechazo = sorted({c for a in rechazadas for c in tabla[a]})
    out = {
        "nodos_con_denotacion": len(denotados),
        "anclas": len(anclas),
        "anclas_de_mas_de_un_nodo": len(cod.anclas_compartidas()),
        "lean_las_acepta": len(anclas) - len(rechazadas),
        "vuelven_a_su_nodo": len(vuelven),
        "son_tipos_de_numero": portadoras,
        "no_vuelven": no_vuelven,
        "lean_no_las_acepta": rechazadas,
        "nodos_que_solo_tienen_tipos_de_numero": solo_portadores,
        "anclas_que_el_mathlib_fijado_no_trae": cod.anclas_que_faltan(),
        "nodos_con_alguna_ancla_rechazada": con_rechazo,
        "nodos_que_vuelven_por_alguna_ancla": sum(
            1 for c in denotados if any(a in vuelven for a in cod.codificar(c))),
        "completa": crudo["completa"],
        "errores": r["errores"][:40],
        "errores_de_la_orden": r["errores_de_la_orden"][:5],
        "segundos": r["segundos"],
        "como": "una declaración `theorem … : ∃ x, x = @ancla := ⟨_, rfl⟩` por ancla, con"
                " Mathlib entero; de cada una, lo que Lean dice que usa su enunciado se"
                " decodifica con `codificacion.decodificar`",
    }
    d = leer()
    d["ida_y_vuelta"] = out
    guardar(d)
    print(json.dumps({k: v for k, v in out.items() if k != "errores"},
                     ensure_ascii=False, indent=1))


# ═══════════════════════════════════════════════════════════════════════════
# LAS PRUEBAS VERIFICADAS DE LA CAMPAÑA, POR LEAN
# ═══════════════════════════════════════════════════════════════════════════
_IMPORT = re.compile(r"(?m)^[ \t]*import[ \t]+[^\n]*\n?")
_ABRE = re.compile(r"^[ \t]*(?:noncomputable[ \t]+)?(?:(namespace)[ \t]+(\S+)|(section)(?:[ \t]+(\S+))?)[ \t]*$")
_CIERRA = re.compile(r"^[ \t]*end(?:[ \t]+(\S+))?[ \t]*$")


def _cerrado(codigo: str) -> str:
    """El código con los `namespace` y `section` que dejó abiertos, cerrados:
    en un fichero suelto Lean los cierra al final, y aquí van varios seguidos."""
    pila = []
    for linea in codigo.split("\n"):
        a = _ABRE.match(linea)
        if a:
            pila.append(a.group(2) or a.group(4) or "")
        elif _CIERRA.match(linea) and pila:
            pila.pop()
    return codigo + "".join("\nend %s" % n if n else "\nend" for n in reversed(pila))


def _envuelto(i: int, codigo: str) -> str:
    from nucleo.lean.client import _EJEMPLO
    k = [0]

    def con_nombre(m):
        k[0] += 1
        return "%stheorem _nle_ejemplo_%d" % (m.group(1), k[0])
    cuerpo = _cerrado(_EJEMPLO.sub(con_nombre, _IMPORT.sub("", codigo)).strip("\n"))
    return "namespace nle_p%d\nsection\n%s\nend\nend nle_p%d\n" % (i, cuerpo, i)


_DE_PRUEBA = re.compile(r"^nle_p(\d+)\.(.+)$")


def _por_prueba(crudo: dict) -> dict:
    """i -> lo que Lean dijo de la prueba i, con los nombres como en su fichero."""
    nuevo, de = {}, {}
    for n in crudo["declaraciones"]:
        m = _DE_PRUEBA.match(cod._PRIVADO.sub("", n))
        if m:
            nuevo[n], de[n] = m.group(2), int(m.group(1))
    fuera = collections.defaultdict(dict)
    for n, d in crudo["declaraciones"].items():
        if n in nuevo:
            fuera[de[n]][nuevo[n]] = {
                "clase": d["clase"],
                "enunciado": [nuevo.get(c, c) for c in d["enunciado"]],
                "prueba": [nuevo.get(c, c) for c in d["prueba"]],
            }
    return {i: dict(crudo, declaraciones=ds) for i, ds in fuera.items()}


def pruebas() -> None:
    from scripts.lazos_del_carcaj import estado
    from scripts.techo_del_lazo_con_el_grafo import (
        Grafo, abiertos, enunciados_y_pruebas, filas)
    ctxs = json.load(io.open(os.path.join(RAIZ, "data", "lazos_del_carcaj_2026-11-10.json"),
                             encoding="utf-8"))["contextos"]
    vistas, casos = set(), []
    for f in filas():
        if (estado(f.get("veredicto")) == "SUCCESS" and (f.get("codigo") or "").strip()
                and f["consulta"] not in vistas):
            vistas.add(f["consulta"])
            casos.append(f)

    # la lectura del texto, la del 10-11 por la mañana, sobre las mismas pruebas
    g = Grafo()
    por_texto = {}
    for i, f in enumerate(casos):
        abi = abiertos(f["codigo"])
        en, pr = enunciados_y_pruebas(f["codigo"])
        por_texto[i] = set(g.conceptos_de(en, abi)) | set(g.conceptos_de(pr, abi))

    decos, segundos, errores = {}, 0.0, 0
    for a in range(0, len(casos), POR_FICHERO):
        texto = "import Mathlib\n\n" + "\n".join(
            _envuelto(i, casos[i]["codigo"]) for i in range(a, min(a + POR_FICHERO, len(casos))))
        r = compilar("pruebas_%03d" % a, texto)
        segundos += r["segundos"]
        errores += len(r["errores"])
        print("  fichero %d: %.0f s, %d errores, completa=%s"
              % (a, r["segundos"], len(r["errores"]), r["crudo"]["completa"]), flush=True)
        for i, sub in _por_prueba(r["crudo"]).items():
            decos[i] = cod.decodificar(sub)

    filas_out, con = [], []
    for i, f in enumerate(casos):
        mostrado = list((ctxs.get(f["id"]) or {}).get("conceptos") or [])
        deco = decos.get(i) or {"disponible": False, "motivo": "no compiló en el lote"}
        fila = {"id": f["id"], "mostrado": mostrado, "por_texto": sorted(por_texto[i]),
                "disponible": bool(deco.get("disponible"))}
        if deco.get("disponible"):
            fila.update({
                "enunciado": sorted(deco["enunciado"]), "prueba": sorted(deco["prueba"]),
                "lemas": deco["lemas"], "fuera": deco["fuera"],
                "portadores": deco["portadores"], "con_sorry": deco["con_sorry"],
                "comparacion": cod.comparar(mostrado, deco),
            })
            con.append((f, mostrado, deco))
        filas_out.append(fila)

    def cuenta(lado) -> dict:
        """La misma tabla que la lectura del texto, con `lado(caso)` = nodos."""
        los = [(m, lado(f, m, d)) for f, m, d in con]
        ambos = [(m, u) for m, u in los if m and u]
        return collections.OrderedDict([
            ("pruebas", len(los)),
            ("con_algo_mostrado", sum(1 for m, _ in los if m)),
            ("con_algun_nodo_de_lean", sum(1 for _, u in los if u)),
            ("con_las_dos_cosas", len(ambos)),
            ("las_dos_y_coinciden_en_alguno", sum(1 for m, u in ambos if set(m) & u)),
            ("las_dos_y_ninguno_en_comun", sum(1 for m, u in ambos if not set(m) & u)),
            ("mostrado_y_ningun_nodo_de_lean", sum(1 for m, u in los if m and not u)),
            ("nodo_de_lean_y_nada_mostrado", sum(1 for m, u in los if u and not m)),
            ("conceptos_mostrados", sum(len(m) for m, _ in los)),
            ("mostrados_que_lean_confirma", sum(len(set(m) & u) for m, u in los)),
            ("nodos_de_lean", sum(len(u) for _, u in los)),
            ("nodos_de_lean_que_no_se_mostraron", sum(len(u - set(m)) for m, u in los)),
            ("pruebas_donde_coinciden_exactamente",
             sum(1 for m, u in los if m and set(m) == u)),
        ])

    denotados = set(cod.conceptos_denotados())
    tabla = cod.tabla()

    def sin_lemas(f, m, d) -> set:
        """Los nodos sin la regla 2: los del enunciado y los que la prueba
        enciende por un ancla suya, no por el enunciado de un lema."""
        return set(d["enunciado"]) | {n for n, por in d["prueba"].items()
                                      if any(x in tabla for x in por)}

    # ¿lo «mostrado», que sale del emparejador de HOY, es lo que se grabó el 29-10?
    grabado = {}
    for s in ("a", "b"):
        ruta = os.path.join(RAIZ, "data", "grabaciones",
                            "formalizaciones_banco_curado_%s_2026-10-29.jsonl" % s)
        if os.path.exists(ruta):
            for linea in io.open(ruta, encoding="utf-8"):
                if linea.strip():
                    g_ = json.loads(linea)
                    if g_.get("id"):
                        grabado.setdefault(g_["id"], set(g_.get("skills") or []))
    con_grabacion = [(f, m) for f, m, _ in con if f["id"] in grabado]
    igual_que_lo_grabado = sum(1 for f, m in con_grabacion if set(m) == grabado[f["id"]])

    fuera_def = collections.Counter(c for _, _, d in con for c in d["fuera"]["definiciones"])
    fuera_lem = collections.Counter(c for _, _, d in con for c in d["fuera"]["lemas"])
    encendidos = collections.Counter(n for _, _, d in con for n in cod.nodos_de(d))
    indice = {f["id"]: i for i, f in enumerate(casos)}
    out = {
        "pruebas_verificadas_unicas": len(casos),
        "lean_las_decodifica": len(con),
        "no_compilaron_en_el_lote": [f["id"] for i, f in enumerate(casos)
                                     if not (decos.get(i) or {}).get("disponible")],
        "con_sorry_en_el_lote": [f["id"] for f, _, d in con if d["con_sorry"]],
        "segundos_de_lean": round(segundos, 1),
        "errores_en_el_lote": errores,
        "lo_que_lean_uso": cuenta(lambda f, m, d: cod.nodos_de(d)),
        "solo_el_enunciado": cuenta(lambda f, m, d: set(d["enunciado"])),
        "leyendo_el_texto": cuenta(lambda f, m, d: por_texto[indice[f["id"]]]),
        "sin_la_regla_de_los_lemas": cuenta(sin_lemas),
        "mostrados_sin_denotacion": sum(1 for _, m, _d in con for c in m if c not in denotados),
        "mostrados_sin_denotacion_que_son_areas": sum(
            1 for _, m, _d in con for c in m if c not in denotados and c.startswith("area-")),
        "mostrados_con_denotacion": sum(1 for _, m, _d in con for c in m if c in denotados),
        "nodos_que_la_prueba_anade_por_un_lema": sum(
            1 for _, _, d in con for n, por in d["prueba"].items()
            if n not in d["enunciado"] and not any(x in tabla for x in por)),
        "lo_mostrado_contra_lo_grabado_el_29_10": {
            "pruebas_con_grabacion": len(con_grabacion),
            "mismos_conceptos": igual_que_lo_grabado,
            "nota": "`mostrado` sale del emparejador de hoy; esto dice en cuántas"
                    " pruebas coincide con los conceptos grabados aquel día"},
        "con_algun_lema_de_mathlib_con_nodo": sum(
            1 for _, _, d in con if any(l["nodos"] for l in d["lemas"])),
        "lemas_de_mathlib_usados": sum(len(d["lemas"]) for _, _, d in con),
        "lemas_con_nodo": sum(1 for _, _, d in con for l in d["lemas"] if l["nodos"]),
        "nodos_que_la_prueba_anade_al_enunciado": sum(
            len(set(d["prueba"]) - set(d["enunciado"])) for _, _, d in con),
        "nodos_mas_encendidos": encendidos.most_common(15),
        "nodos_distintos_encendidos": len(encendidos),
        "fuera_del_grafo": {
            "definiciones_distintas": len(fuera_def),
            "lemas_distintos": len(fuera_lem),
            "definiciones_mas_usadas": fuera_def.most_common(25),
            "lemas_mas_usados": fuera_lem.most_common(15),
        },
        "como": "cada prueba, sin sus `import`, en su propio `namespace` dentro de un"
                " fichero con Mathlib entero (%d por fichero); la orden de"
                " `constantes_usadas` al final. `mostrado` son los conceptos que el"
                " emparejador saca de las palabras de la consulta; `leyendo_el_texto`"
                " es la lectura de la mañana del 10-11 sobre las mismas pruebas"
                % POR_FICHERO,
        "filas": filas_out,
    }
    d = leer()
    d["pruebas"] = out
    guardar(d)
    print(json.dumps({k: v for k, v in out.items() if k != "filas"},
                     ensure_ascii=False, indent=1))


# ═══════════════════════════════════════════════════════════════════════════
# EL INFORME DE LA TRAZA SERVIDA
# ═══════════════════════════════════════════════════════════════════════════
def informe_de_la_traza(filas: list) -> dict:
    """Lo que dice la traza: quién enciende qué, y la cola de curación."""
    nodos = collections.Counter()
    palabras = collections.Counter()
    confirmados = collections.Counter()
    definiciones, lemas = collections.Counter(), collections.Counter()
    for f in filas:
        d = f.get("lo_que_lean_uso") or {}
        for n in cod.nodos_de(d):
            nodos[n] += 1
        cmp_ = cod.comparar(f.get("mostrado") or [], d)
        for n in f.get("mostrado") or []:
            palabras[n] += 1
        for n in cmp_["confirmados"]:
            confirmados[n] += 1
        fuera = d.get("fuera") or {}
        definiciones.update(fuera.get("definiciones") or [])
        lemas.update(fuera.get("lemas") or [])
    return {
        "consultas": len(filas),
        "nodos_que_enciende_lean": nodos.most_common(20),
        "nodos_que_activan_las_palabras": palabras.most_common(20),
        "conceptos_mostrados": sum(palabras.values()),
        "mostrados_que_lean_confirma": sum(confirmados.values()),
        "cola_de_curacion": {
            "definiciones_que_ningun_nodo_nombra": definiciones.most_common(25),
            "lemas_que_ningun_nodo_nombra": lemas.most_common(25),
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ida-y-vuelta", action="store_true")
    ap.add_argument("--pruebas", action="store_true")
    ap.add_argument("--traza", action="store_true")
    a = ap.parse_args()
    if a.ida_y_vuelta:
        ida_y_vuelta()
    if a.pruebas:
        pruebas()
    if a.traza:
        print(json.dumps(informe_de_la_traza(cod.traza()), ensure_ascii=False, indent=1))
    if not (a.ida_y_vuelta or a.pruebas or a.traza):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
