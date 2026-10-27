# -*- coding: utf-8 -*-
"""EL SUELO: el mismo modelo, sin nada del sistema. ¿Cuánto hace solo?

LA PREGUNTA QUE HACE FALTA PARA LEER TODAS LAS DEMÁS
----------------------------------------------------
La campaña midió el sistema con y sin el vocabulario del grafo: 12 de 20
contra 11 de 20. Ruido. Pero la rama «sin-vocabulario» NO es un modelo
desnudo — conserva los imports, la selección de premisas, la cascada de
tácticas, la revisión de sintaxis, LAS RONDAS DE REPARACIÓN, los ejemplos
few-shot de miniF2F, la cualificación de nombres contra 217 419
identificadores y el protocolo de refutación. Es el sistema menos una pieza.

Así que sabemos que el grafo no explica el 60 %, y NO sabemos qué lo explica.
Si el modelo solo hace 11 de 20, el aparato entero sobra. Si hace 3, el
aparato es el producto.

CÓMO SE MIDE, Y POR QUÉ ASÍ
---------------------------
No apagando piezas una a una —son ocho y cada interruptor es una ocasión de
equivocarse— sino SALTÁNDOSE EL SISTEMA: una llamada al modelo, se extrae el
bloque de código, Lean lo verifica UNA vez. Sin reintentos, sin reparación,
sin cascada, sin premisas, sin grafo.

EL PROMPT ES JUSTO, NO MÍNIMO. Se le pide lo mismo que el sistema le pide —un
único bloque Lean 4 autocontenido, con sus imports— porque un suelo con un
prompt mutilado no mide el suelo: mide el prompt. Lo que NO lleva son los
ejemplos, el vocabulario, las advertencias acumuladas y las segundas
oportunidades. Eso es lo que el sistema añade.

MISMAS 20 CONSULTAS, mismo modelo, mismo verificador. La única diferencia es
el sistema.

    python -m scripts.linea_base_llm                 # en seco
    python -m scripts.linea_base_llm --ejecutar
"""
import argparse
import asyncio
import io
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

SALIDA = "E:/Metamatematico/data/linea_base_llm.json"

#: Una llamada por caso, y el prompt es corto: sin few-shot no hay bloque de
#: ejemplos. Medido sobre las tandas: ~300 de entrada y ~600 de salida.
TOKENS_POR_CASO = (300, 600)

#: LOS MISMOS TOKENS QUE EL SISTEMA (27-10-2026). El suelo pedía 2048 y el
#: sistema 4096 (`LLMConfig.max_tokens`), y con el pensamiento adaptativo lo
#: pensado cuenta contra el tope: en A el tope cortó 34 de 123 respuestas —22
#: sin una línea de código y 12 con el bloque a medias—, y las 34 contaron
#: como fallos del modelo. Eran del tope.
MAX_TOKENS = 4096

#: EL TOPE QUE CORTÓ LAS VIEJAS, Y LA REPETICIÓN QUE NO ES UN SEGUNDO INTENTO
#: (27-10-2026). Una respuesta cortada a 2048 era larga, y con 4096 habría
#: seguido. Si la repetición acaba antes de 2048, no es esa respuesta: es otro
#: intento, que las demás consultas no tuvieron. En A pasó en 9 de 34, y dos
#: de ellas verificaron. Se pide otra vez, hasta `INTENTOS` en total, y la que
#: se queda dice si salió larga.
TOPE_VIEJO = 2048
INTENTOS = 3

SISTEMA = (
    "You are a Lean 4 expert working with Mathlib. "
    "You formalize mathematical statements and prove them."
)

PLANTILLA = (
    "Formalize and prove the following statement in Lean 4 with Mathlib.\n\n"
    "STATEMENT: %s\n\n"
    "Write ONLY ONE Lean 4 code block. Nothing else.\n"
    "The code must be self-contained, with the imports it needs.\n"
    "Write the claim as a `theorem` or `lemma`.\n"
    "If you do not know the full proof, use `sorry` as a placeholder."
)


def cortada(fila: dict) -> bool:
    """¿Cortó el tope esta respuesta? Las filas desde el 27-10 guardan sus
    tokens de salida. Las de antes no, y se reconocen por lo que deja el corte:
    nada de texto (pensaba cuando llegó al tope) o un bloque de código abierto
    y sin cerrar (lo estaba escribiendo)."""
    if fila.get("error"):
        return False
    if fila.get("tokens_salida") is not None:
        return fila["tokens_salida"] >= fila.get("max_tokens", MAX_TOKENS)
    codigo = fila.get("codigo") or ""
    return not codigo or codigo.count("```") % 2 == 1


def corta(fila: dict, tope_viejo: int = TOPE_VIEJO) -> bool:
    """¿Es esta repetición más corta que el tope que cortó la primera, con
    intentos por gastar? Entonces se vuelve a pedir (ver `TOPE_VIEJO`)."""
    t = fila.get("tokens_salida")
    return t is not None and t <= tope_viejo and len(fila.get("descartadas") or []) + 1 < INTENTOS


def _cargar_clave() -> bool:
    if os.environ.get("ANTHROPIC_API_KEY"):
        return True
    ruta = "E:/Metamatematico/.env"
    if not os.path.exists(ruta):
        return False
    m = re.search(r'ANTHROPIC_API_KEY\s*=\s*["\']?([^"\'\r\n]+)',
                  io.open(ruta, encoding="utf-8-sig").read())
    if not m:
        return False
    os.environ["ANTHROPIC_API_KEY"] = m.group(1).strip()
    return True


async def main(ejecutar: bool, modelo: str, tope: float, salida: str = SALIDA,
               banco: str = "", n_casos=20, desde: int = 0, reanudar: bool = False,
               max_tokens: int = MAX_TOKENS, repetir: str = "", libro: str = "") -> int:
    from scripts.campana_de_grabacion import CASOS
    from scripts.restos_con_mathlib_entera import compilar
    from nucleo.llm.contador import precio_de

    # EL BANCO, SI LO HAY: las mismas consultas, en el mismo orden, que la
    # campaña lanzada con el mismo `--banco` y el mismo `--desde` (26-10-2026).
    if banco:
        from scripts.banco_de_la_transicion import leer
        consultas = leer(banco)[desde:][:n_casos]
        casos, ids = [c["es"] for c in consultas], [c["id"] for c in consultas]
    else:
        casos = CASOS[desde:][:n_casos]
        ids = ["caso-%02d" % i for i in range(desde + 1, desde + len(casos) + 1)]

    # SE REANUDA, como la campaña (26-10-2026: la tanda A se quedó sin saldo).
    # Las filas sin error de esta salida se quedan; solo con el mismo modelo y
    # el mismo banco.
    previo, hechas = {}, {}
    if reanudar and os.path.exists(salida):
        previo = json.load(io.open(salida, encoding="utf-8"))
        if previo.get("modelo") != modelo or (previo.get("banco") or "") != banco:
            print("  NO SE REANUDA: %s es de otro modelo o de otro banco." % salida)
            return 1
        hechas = {f["id"]: f for f in previo.get("filas") or []
                  if f.get("id") in ids and not f.get("error")}
    # LO QUE CORTÓ EL TOPE, OTRA VEZ (27-10-2026): de un suelo ya corrido se
    # quedan las respuestas que acabaron solas y se repiten las cortadas, en
    # otro fichero; el corrido se queda como estaba.
    antes, previas_cortas, tope_viejo = {}, {}, TOPE_VIEJO
    if repetir:
        if os.path.abspath(repetir) == os.path.abspath(salida):
            print("  --salida tiene que ser otro fichero: %s se queda como está." % repetir)
            return 1
        corrido = json.load(io.open(repetir, encoding="utf-8"))
        if corrido.get("modelo") != modelo or (corrido.get("banco") or "") != banco:
            print("  NO SE REPITE: %s es de otro modelo o de otro banco." % repetir)
            return 1
        tope_viejo = int(corrido.get("max_tokens") or TOPE_VIEJO)
        filas_previas = [f for f in corrido.get("filas") or [] if f.get("id") in ids]
        antes = {f["id"]: f for f in filas_previas if cortada(f)}
        # y al reanudar una repetición, las ya repetidas no se pagan otra vez,
        # salvo las que salieron cortas con intentos por gastar
        ya = {i: f for i, f in hechas.items() if i in antes and f.get("max_tokens") == max_tokens}
        previas_cortas = {i: f for i, f in ya.items() if corta(f, tope_viejo)}
        hechas = {f["id"]: f for f in filas_previas if f["id"] not in antes and not f.get("error")}
        hechas.update({i: f for i, f in ya.items() if i not in previas_cortas})
        if not ya:
            previo = corrido
    pendientes = len([i for i in ids if i not in hechas])
    pe, ps = precio_de(modelo)
    ent, sal = TOKENS_POR_CASO
    por_caso = ent / 1e6 * pe + sal / 1e6 * ps
    print("=== LÍNEA BASE: EL MODELO SOLO ===")
    print("  casos          : %d  (%s)" % (len(casos), "banco %s" % banco if banco
                                           else "los mismos de la campaña"))
    if repetir:
        print("  se repiten     : %d que cortó el tope · corren %d · se quedan %d"
              % (len(antes), pendientes, len(hechas)))
    elif hechas:
        print("  se reanuda     : %d filas sin error se quedan" % len(hechas))
    print("  + tiempo de Lean: ~%.1f h (91 s por caso el 25-10: dos compilaciones)"
          % (pendientes * 91 / 3600))
    print("  modelo         : %s · %d tokens de salida" % (modelo, max_tokens))
    # lo más que puede costar una llamada: la salida entera hasta el tope
    peor = ent / 1e6 * pe + max_tokens / 1e6 * ps
    if repetir:
        # lo que se repite pasó del tope viejo: entre él y el nuevo, y en el
        # peor caso, los intentos cortos antes de la larga
        por_caso = ent / 1e6 * pe + (tope_viejo + max_tokens) / 2e6 * ps
        print("  PEOR CASO      : $%.3f  (%d intentos por consulta)"
              % (pendientes * (peor + (INTENTOS - 1) * (ent / 1e6 * pe + tope_viejo / 1e6 * ps)),
                 INTENTOS))
    print("  COSTE ESTIMADO : $%.3f  ($%.4f por caso)"
          % (pendientes * por_caso, por_caso))
    print("  TOPE DURO      : $%.2f" % tope)
    if not ejecutar:
        print("\n  PASADA EN SECO. Para gastar: --ejecutar")
        return 0
    if not _cargar_clave():
        print("\n  No hay ANTHROPIC_API_KEY ni .env.")
        return 1

    import logging
    logging.disable(logging.INFO)
    from nucleo.llm.client import LLMClient, LLMConfig, LLMProvider
    from nucleo.lean.client import LeanClient
    from nucleo.llm.contador import Contador

    # UN LIBRO DE GASTO APARTE para correr junto a otra tanda (27-10-2026):
    # cada proceso carga `uso_llm.json` una vez y lo reescribe entero en cada
    # llamada, así que dos a la vez se borran las llamadas el uno al otro.
    if libro:
        from nucleo.llm import contador
        contador.RUTA = libro

    llm = LLMClient(LLMConfig(model=modelo, provider=LLMProvider.ANTHROPIC,
                              api_key=os.environ["ANTHROPIC_API_KEY"],
                              max_tokens=max_tokens))
    lean = LeanClient()
    bloque = re.compile(r"```(?:lean4?|Lean4?)?\s*\n(.*?)```", re.S)

    inicial = Contador.total()
    gasto_previo = float(previo.get("gastado") or 0.0) if hechas else 0.0
    filas = list(hechas.values())
    orden = {qid: k for k, qid in enumerate(ids)}

    # SE GUARDA FILA A FILA, como la campaña: con el banco son horas, y un
    # corte a mitad no puede llevarse lo pagado (26-10-2026).
    def guardar():
        ok = sum(1 for f in filas if f["veredicto"].endswith("SUCCESS"))
        ok_tc = sum(1 for f in filas if f["veredicto_tal_cual"].endswith("SUCCESS"))
        filas.sort(key=lambda f: orden.get(f["id"], len(orden)))
        extra = {"max_tokens": max_tokens,
                 "repite_las_cortadas_de": repetir, "repetidas": len(antes)} if repetir else {}
        tmp = salida + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"modelo": modelo, "n": len(filas), "verifica": ok,
                       "verifica_tal_cual": ok_tc,
                       "gastado": round(gasto_previo + Contador.total() - inicial, 4),
                       "banco": banco, "desde": desde, **extra,
                       "filas": filas},
                      fh, indent=1, ensure_ascii=False)
        os.replace(tmp, salida)

    async def pedir(q: str, otra_vez):
        """(texto, tokens, descartadas), o None si ya no cabe en el tope. Una
        repetición (`otra_vez`, los tokens de sus intentos cortos) que sale
        corta se pide otra vez (ver `TOPE_VIEJO`)."""
        descartadas = list(otra_vez or [])
        while True:
            # el margen es la llamada más cara posible: con un 0,02 fijo, un
            # tope de $0,075 con Haiku paraba con la cuarta parte sin gastar
            if Contador.total() - inicial + peor > tope:
                return None
            # `sin_historial`: cada caso es independiente. Sin esto el
            # segundo prompt arrastra la respuesta del primero y la línea
            # base deja de ser una línea base.
            r = await llm.generate(PLANTILLA % q, system=SISTEMA,
                                   sin_historial=True)
            tokens = (getattr(r, "usage", None) or {}).get("output_tokens")
            if (otra_vez is None or tokens is None or tokens > tope_viejo
                    or len(descartadas) + 1 >= INTENTOS):
                return getattr(r, "content", "") or "", tokens, descartadas
            descartadas.append(tokens)

    print()
    agotado = False
    for i, (q, qid) in enumerate(zip(casos, ids), 1):
        if qid in hechas:
            continue
        otra_vez = None
        if qid in antes:
            p = previas_cortas.get(qid)
            otra_vez = list(p.get("descartadas") or []) + [p["tokens_salida"]] if p else []
        t0 = time.time()
        veredicto, err, codigo, tokens, descartadas = "", None, "", None, list(otra_vez or [])
        try:
            pedido = await pedir(q, otra_vez)
            if pedido is None:
                print("\n  TOPE alcanzado. Se para.")
                break
            texto, tokens, descartadas = pedido
            m = bloque.search(texto)
            codigo = (m.group(1) if m else texto).strip()
            if codigo:
                lr = await lean.check_code(codigo)
                veredicto = str(getattr(lr, "status", ""))
        except Exception as exc:                                # noqa: BLE001
            err = "%s: %s" % (type(exc).__name__, exc)
        # Y EL CÓDIGO TAL CUAL, CON MATHLIB ENTERA. `check_code` normaliza:
        # cambia el `import Mathlib` del modelo por la cabecera estrecha del
        # sistema, así que el suelo sufría los huecos de esa cabecera sin la
        # reparación que los arregla, y parte de lo que «aporta el aparato»
        # podía ser reparar un daño suyo. Mismo código, ninguna llamada más
        # (25-10-2026).
        tal_cual = ""
        if codigo:
            try:
                tal_cual = "LeanResultStatus." + compilar(codigo)[0]
            except Exception as exc:                            # noqa: BLE001
                tal_cual = "ERROR al compilar: %s" % type(exc).__name__
        seg = time.time() - t0
        gastado = Contador.total() - inicial
        fila = {"id": qid, "consulta": q, "veredicto": veredicto,
                "veredicto_tal_cual": tal_cual,
                "seg": round(seg, 1), "nchars": len(codigo),
                "codigo": codigo, "tokens_salida": tokens, "max_tokens": max_tokens,
                "error": err, "gastado": round(gastado, 4)}
        if qid in antes:
            fila["antes"] = {k: antes[qid].get(k) for k in
                             ("veredicto", "veredicto_tal_cual", "nchars")}
            # los tokens de los intentos cortos, y si la que se queda es una
            # respuesta de las que el tope viejo habría cortado
            fila["descartadas"] = descartadas
            fila["larga"] = tokens is not None and tokens > tope_viejo
        filas.append(fila)
        guardar()
        print("  [%2d/%2d] %-42s %-26s %5.1fs  $%.3f"
              % (i, len(casos), q[:42], veredicto.split(".")[-1] or "SIN CODIGO",
                 seg, gastado))
        # SIN SALDO NO SE SIGUE: el 26-10 las 123 consultas fallaron una tras
        # otra en 0,1 s y quedaron como si el modelo no hubiera escrito nada
        if err and "credit balance" in err.lower():
            print("\n  SALDO AGOTADO. Se para y se guarda lo que hay.")
            agotado = True
            break

    ok = sum(1 for f in filas if f["veredicto"].endswith("SUCCESS"))
    ok_tc = sum(1 for f in filas if f["veredicto_tal_cual"].endswith("SUCCESS"))
    print("\n  LÍNEA BASE: %d de %d verifican (%.0f %%)"
          % (ok, len(filas), 100.0 * ok / max(1, len(filas))))
    print("  TAL CUAL, con Mathlib entera: %d de %d" % (ok_tc, len(filas)))
    print("  gasto real: $%.3f" % (Contador.total() - inicial))
    print("\n  PARA COMPARAR (campaña del 10-09, con Sonnet, mismos 20 casos):")
    print("    sistema completo         12 de 20  (60 %)")
    print("    sistema sin vocabulario  11 de 20  (55 %)")

    guardar()
    print("\n-> %s" % salida)
    if agotado:
        print("\n  SIN SALDO: recargar y volver a lanzar con --reanudar.")
        return 2
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ejecutar", action="store_true")
    ap.add_argument("--modelo", default="claude-sonnet-5")
    ap.add_argument("--tope", type=float, default=0.60)
    ap.add_argument("--salida", default=SALIDA)
    ap.add_argument("--banco", default="",
                    help="banco de consultas (data/banco_de_la_transicion.json)")
    ap.add_argument("--casos", type=int, default=None,
                    help="cuántos casos (def. 20 sin banco; todo el banco con él)")
    ap.add_argument("--desde", type=int, default=0,
                    help="saltar las primeras N, ya corridas (def. 0)")
    ap.add_argument("--reanudar", action="store_true",
                    help="dejar las filas sin error de --salida y correr lo que falta")
    ap.add_argument("--max-tokens", type=int, default=MAX_TOKENS,
                    help="tope de salida, pensamiento incluido (def. %d, el del sistema)"
                         % MAX_TOKENS)
    ap.add_argument("--repetir-cortadas", default="", metavar="SUELO",
                    help="repetir en --salida las respuestas de SUELO que cortó el tope")
    ap.add_argument("--libro", default="",
                    help="libro de gasto aparte, para correr junto a otra tanda")
    a = ap.parse_args()
    n = a.casos if a.casos is not None else (None if a.banco else 20)
    raise SystemExit(asyncio.run(main(a.ejecutar, a.modelo, a.tope, a.salida,
                                      a.banco, n, a.desde, a.reanudar,
                                      a.max_tokens, a.repetir_cortadas, a.libro)))
