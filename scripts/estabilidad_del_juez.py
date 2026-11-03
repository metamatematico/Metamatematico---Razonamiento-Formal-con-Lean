# -*- coding: utf-8 -*-
"""¿Es estable el juez de fidelidad? (02-11-2026; aprobado por el usuario: ~$0,02.)

Lo propuso el revisor de medidas al cruzar el piloto de `enunciado_primero`.
Sobre los 14 infieles del 29-10 y 14 fieles de control (semilla fija), el
juez calibrado (`nucleo.fidelidad`) vuelve a juzgar el código FINAL:

- con cabecera: el mismo texto que juzgó el 29-10 → repetición pura;
- sin cabecera: sin las líneas `import …` → ¿la cabecera mueve el veredicto?

El orden se baraja para que el juez no vea grupos. Tope duro de $0,03. Gasta
API: sin `--ejecutar` no hace nada. Escribe data/estabilidad_del_juez_2026-11-02.json.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)
sys.stdout.reconfigure(encoding="utf-8")

SALIDA = RAIZ / "data" / "estabilidad_del_juez_2026-11-02.json"
TOPE = 0.03
RESERVA = 0.001
SEMILLA = 20261102
N_FIELES = 14


def sin_cabecera(codigo: str) -> str:
    return "\n".join(l for l in codigo.splitlines() if not l.lstrip().startswith("import ")).strip()


def casos():
    from scripts.comparacion_simetrica import huella
    J = json.load(io.open("data/juicios_de_fidelidad.json", encoding="utf-8"))
    filas = []
    for m in ("a", "b"):
        for f in json.load(io.open("data/campana_banco_curado_%s_2026-10-29.json" % m,
                                   encoding="utf-8"))["filas"]:
            if f.get("config") == "completo" and f.get("codigo"):
                j = J.get(huella(f["consulta"], f["codigo"]))
                if j and j.get("fiel") is not None:
                    filas.append((f, j))
    infieles = [(f, j) for f, j in filas if j["fiel"] is False]
    fieles = random.Random(SEMILLA).sample([(f, j) for f, j in filas if j["fiel"] is True], N_FIELES)
    return infieles, fieles


async def main():
    from nucleo import fidelidad
    from nucleo.llm.contador import Contador
    from scripts.banco_fidelidad import _cargar_clave
    if not _cargar_clave():
        print("sin clave")
        return 1
    antes = Contador.total()

    def gastado():
        return Contador.total() - antes

    infieles, fieles = casos()
    print("infieles: %d · fieles de control: %d" % (len(infieles), len(fieles)))
    if len(infieles) != 14:
        print("NO SON 14: se para sin gastar.")
        return 1
    trabajo = [(g, f, j, v) for g, xs in (("infiel", infieles), ("fiel", fieles))
               for f, j in xs for v in ("con", "sin")]
    random.Random(SEMILLA + 1).shuffle(trabajo)
    juez = fidelidad.cliente()
    filas = []
    for k, (g, f, j, v) in enumerate(trabajo, 1):
        if gastado() + RESERVA > TOPE:
            print("TOPE: se para en %d de %d" % (k - 1, len(trabajo)))
            break
        codigo = f["codigo"] if v == "con" else sin_cabecera(f["codigo"])
        try:
            fiel, motivo = await fidelidad.juzgar(juez, f["consulta"], codigo)
        except Exception as e:                                  # noqa: BLE001
            fiel, motivo = None, "fallo: %s" % type(e).__name__
        filas.append({"grupo": g, "id": f["id"], "variante": v, "antes": j["fiel"],
                      "ahora": fiel, "motivo": motivo})
        json.dump({"tope": TOPE, "gastado": round(gastado(), 5), "filas": filas},
                  io.open(SALIDA, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    # el resumen
    def cuenta(g, v, pred):
        return sum(1 for x in filas if x["grupo"] == g and x["variante"] == v and pred(x))
    for g in ("infiel", "fiel"):
        for v in ("con", "sin"):
            n = cuenta(g, v, lambda x: True)
            igual = cuenta(g, v, lambda x: x["ahora"] == x["antes"])
            nada = cuenta(g, v, lambda x: x["ahora"] is None)
            print("  %-6s %s cabecera: repite el veredicto del 29-10 en %d de %d (sin dictamen %d)"
                  % (g, v, igual, n, nada))
    pares = {}
    for x in filas:
        pares.setdefault((x["grupo"], x["id"]), {})[x["variante"]] = x["ahora"]
    cambia = [(g, i) for (g, i), d in pares.items() if len(d) == 2 and d["con"] != d["sin"]]
    print("  la cabecera cambia el veredicto en %d de %d pares: %s" % (
        len(cambia), sum(1 for d in pares.values() if len(d) == 2), cambia))
    print("  gastado: $%.4f de $%.2f -> %s" % (gastado(), TOPE, SALIDA))
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true",
                    help="gasta API, con tope de $%.2f" % TOPE)
    if not ap.parse_args().ejecutar:
        print("Gasta API (tope $%.2f). Sin --ejecutar no hace nada." % TOPE)
        sys.exit(0)
    sys.exit(asyncio.run(main()))
