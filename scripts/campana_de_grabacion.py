# -*- coding: utf-8 -*-
"""La campaña que cierra la única pregunta que sigue abierta.

LA PREGUNTA
-----------
El grafo mete nombres de Mathlib verificados en el prompt de formalización, y
eso está medido contra ProofNet: 21,6 % de precisión y 18,3 % de cobertura
contra un nulo de 1,5 % / 3,3 %. Catorce veces mejor.

Pero eso mide PUNTERÍA, no RESULTADO. Que el grafo ofrezca los nombres que la
formalización de oro usa no demuestra que Lean verifique más. Y esa —¿el
núcleo mejora la respuesta?— es la pregunta que este repositorio lleva sin
contestar desde el principio.

POR QUÉ NO SE PUEDE CONTESTAR GRATIS
------------------------------------
`scripts/replay.py` reproduce las formalizaciones ya escritas contra todo lo
que el sistema hace DESPUÉS: imports, reparación, cascada, premisas. Coste
cero. Pero el vocabulario actúa ANTES del modelo, así que replay no lo alcanza
— su propio docstring lo dice: «Lo que NO puede medir es si otro prompt habría
hecho al modelo escribir mejor».

Y las 9 grabaciones que hay no sirven: TODAS tienen `skills=[]`. Son
aritmética y álgebra básica donde el emparejador no activa nada, así que las
dos ramas serían la misma ejecución. Es el mismo fallo que invalidó la primera
medición de imports, donde 14 de 20 casos eran idénticos entre ramas.

LO QUE HACE ESTA CAMPAÑA
------------------------
Graba los 23 casos DONDE EL GRAFO SÍ HABLA —verificado uno a uno: cada uno
recibe nombres de Mathlib— en varias configuraciones. A partir de ahí la
comparación queda hecha para siempre y `replay.py` la repite gratis.

    completo          el sistema como está
    sin-vocabulario   sin el bloque «VERIFIED Mathlib names». SÓLO eso: los
                      imports, las premisas y la cascada siguen igual. Es el
                      cuchillo fino que falta — `ablacion_nucleo.py` apagaba
                      `_find_relevant_context` ENTERO y con él se iban también
                      los imports, así que no aislaba el vocabulario
    con-estructura    completo MÁS el bloque estructural que hoy está apagado
                      (prerrequisitos, tácticas y concepto compuesto), que
                      es la otra capacidad sin evidencia
    sin-grafo         nada del carcaj llega a un modelo: ni los nombres ni sus
                      módulos, ni el contexto que va al prompt de sistema, ni
                      el grafo de la cascada. Es la única rama que mide el
                      carcaj entero; no está entre las que corren por defecto

Con tres configuraciones el mismo gasto contesta DOS preguntas: si el
vocabulario paga, y si las aristas pagan.

NO GASTA NADA SIN QUE SE LO PIDAN
---------------------------------
Por defecto hace una pasada EN SECO: dice qué va a correr y cuánto va a
costar, con el precio real leído de `nucleo/llm/contador.py`, y no llama a
nadie. Para gastar de verdad hay que escribir `--ejecutar`.

    python -m scripts.campana_de_grabacion                  # en seco
    python -m scripts.campana_de_grabacion --ejecutar
    python -m scripts.campana_de_grabacion --ejecutar --casos 6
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

SALIDA = "E:/Metamatematico/data/campana_de_grabacion.json"

#: LOS CASOS, Y POR QUÉ ESTOS.
#:
#: Verificado uno a uno con `_nombres_mathlib`: los 23 reciben vocabulario del
#: grafo. Eso es el requisito que las grabaciones que había no cumplían, y sin
#: él la medición no puede detectar una diferencia aunque exista.
#:
#: Cubren siete áreas a propósito —grupos, números, análisis, topología,
#: álgebra lineal, anillos, geometría algebraica— porque el vocabulario del
#: grafo es desigual por área y una muestra de una sola rama mediría esa rama.
CASOS = [
    # grupos
    "Demuestra que todo subgrupo de un grupo cíclico es cíclico",
    "Demuestra que un grupo de orden primo es cíclico",
    "Demuestra que la intersección de subgrupos es un subgrupo",
    "Demuestra que el orden de un elemento divide al orden del grupo",
    "Demuestra que un grupo abeliano finito es producto de cíclicos",
    # números
    "Demuestra que la raíz de 2 es irracional",
    "Demuestra que los números racionales son numerables",
    "Demuestra que todo entero se factoriza en primos de forma única",
    "Demuestra que el conjunto de partes de N no es numerable",
    # análisis
    "Demuestra que toda sucesión de Cauchy en R converge",
    "Demuestra que la serie armónica diverge",
    "Demuestra que la derivada de una constante es cero",
    "Demuestra que toda función derivable es continua",
    "Demuestra que toda función continua en un compacto alcanza su máximo",
    # topología
    "Demuestra que un espacio métrico compacto es completo",
    "Demuestra que la unión de dos conjuntos abierto es abierto",
    # álgebra lineal
    "Demuestra que todo espacio vectorial tiene una base",
    "Demuestra que dos matrices semejantes tienen el mismo determinante",
    # anillos
    "Demuestra que los polinomios irreducibles generan ideales maximales",
    "Demuestra que todo anillo finito sin divisores de cero es un cuerpo",
    # geometría algebraica y homológica
    "Demuestra que toda variedad afín es un esquema",
    "Demuestra que la cohomología de un complejo es un objeto graduado",
    "Demuestra que el anillo de enteros de un cuerpo de números es de Dedekind",
]

CONFIGS = ("completo", "sin-vocabulario", "con-estructura")

#: Llamadas al modelo por caso, medidas sobre las tandas anteriores:
#: formalizar + traducir, y una ronda de revisión en algo menos de la mitad.
#: Se redondea HACIA ARRIBA — un presupuesto que se queda corto es peor que
#: uno que sobra.
LLAMADAS_POR_CASO = 2.5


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


def _apagar(n, config):
    """Aplica una configuración. Devuelve cómo restaurarla.

    EL CUCHILLO ES FINO A PROPÓSITO. `sin-vocabulario` quita del contexto
    SÓLO la clave `mathlib_verificado`, que es la que alimenta el bloque
    «VERIFIED Mathlib names». Todo lo demás —`relevant_skills`, que elige los
    imports; el pilar; las skills que se graban— sigue igual, así que la
    diferencia entre ramas es el vocabulario y nada más.
    """
    if config == "completo":
        return lambda: None

    if config == "sin-vocabulario":
        orig = n._find_relevant_context

        def sin_nombres(*a, **k):
            ctx = orig(*a, **k)
            if isinstance(ctx, dict):
                ctx.pop("mathlib_verificado", None)
            return ctx

        n._find_relevant_context = sin_nombres
        return lambda: setattr(n, "_find_relevant_context", orig)

    if config == "sin-grafo":
        # NADA DEL CARCAJ LLEGA A UN MODELO (10-11-2026).
        #
        # `sin-vocabulario` quita los nombres y deja lo demás: los conceptos,
        # los prerrequisitos, las tácticas y las estrategias siguen yendo al
        # prompt de sistema (`contexto_del_grafo_en_el_sistema`), y los nombres
        # arrastran sus módulos a la cabecera. Así que ninguna rama de las que
        # había mide el carcaj ENTERO. Esta sí: fuera los nombres —y con ellos
        # sus módulos—, fuera el contexto de sistema, y la cascada sin grafo.
        # Los mapas de Mathlib se quedan: no son del carcaj.
        from nucleo import decisor as _d
        orig_ctx = n._find_relevant_context
        orig_dec = _d.decidir
        cascada = getattr(n, "_solver_cascade", None)
        grafo_cascada = getattr(cascada, "_graph", None)

        def sin_nombres(*a, **k):
            ctx = orig_ctx(*a, **k)
            if isinstance(ctx, dict):
                ctx.pop("mathlib_verificado", None)
            return ctx

        def sin_sistema(ctx, *a, **k):
            plan = orig_dec(ctx, *a, **k)
            for cap in list(plan.activas):
                if cap.nombre == "contexto_del_grafo_en_el_sistema":
                    plan.activas.remove(cap)
                    plan.apagadas.append(cap)
                    plan.motivos[cap.nombre] = "apagada por la campaña"
            return plan

        n._find_relevant_context = sin_nombres
        _d.decidir = sin_sistema
        if cascada is not None:
            cascada._graph = None

        def restaurar():
            n._find_relevant_context = orig_ctx
            _d.decidir = orig_dec
            if cascada is not None:
                cascada._graph = grafo_cascada

        return restaurar

    if config == "con-estructura":
        # La capacidad la gobierna el decisor y está apagada por falta de
        # evidencia. Aquí se enciende A MANO y sólo para esta rama: es
        # justamente la evidencia que falta la que se viene a producir.
        from nucleo import decisor as _d
        orig = _d.decidir

        def con_extra(ctx, *a, **k):
            plan = orig(ctx, *a, **k)
            for cap in list(plan.apagadas):
                if cap.nombre == "contexto_estructural_en_el_prompt":
                    plan.apagadas.remove(cap)
                    plan.activas.append(cap)
                    plan.motivos[cap.nombre] = "encendida por la campaña"
            return plan

        _d.decidir = con_extra
        return lambda: setattr(_d, "decidir", orig)

    if config == "sin-reparacion":
        # LA PIEZA QUE LA EVIDENCIA SEÑALA COMO LA QUE CARGA EL PESO.
        #
        # `replay.py` reproduce las formalizaciones ya escritas contra todo lo
        # que viene después —imports, premisas, cascada— y da 42 %. En vivo el
        # sistema llega al 60 %. La diferencia entre esas dos cifras es, casi
        # toda, el bucle de reparación: devolverle al modelo el error de Lean
        # y dejarle una segunda oportunidad.
        #
        # «Casi toda» no es una medición. Esta rama la convierte en una:
        # apaga SÓLO la reparación —los imports, las premisas, la cascada y el
        # vocabulario siguen— y se parea contra `completo`.
        orig = n._revisar_con_lean

        async def sin_revisar(lean_code, result, *a, **k):
            # Devuelve lo que ya había, con cero rondas: la firma que espera
            # el llamante es (codigo, resultado, rondas_usadas).
            return lean_code, result, 0

        n._revisar_con_lean = sin_revisar
        return lambda: setattr(n, "_revisar_con_lean", orig)

    if config in ("esqueleto", "esqueleto-sin-vocabulario"):
        # EL PILOTO DEL ESQUELETO (06-11-2026), la descomposición de
        # DeepSeek-Prover V2 sin entrenar nada. En 182 de los 191 SORRY de la
        # campaña del 29-10 la prueba ENTERA era `sorry`: con «If you do not
        # know the full proof, use `sorry`», el modelo no intentaba ni un paso.
        # Esta rama cambia SOLO esa frase por ESQUELETO: los pasos del
        # argumento como `have`, cada uno con su `sorry` si hace falta, que la
        # cascada intenta cerrar uno a uno. `-sin-vocabulario` además quita
        # los nombres del carcaj: mide si el carcaj aporta al esqueleto.
        from nucleo import core as _core
        deshacer = []
        ins = _core._INSTRUCCION_SORRY
        _core._INSTRUCCION_SORRY = ESQUELETO
        deshacer.append(lambda: setattr(_core, "_INSTRUCCION_SORRY", ins))
        if config == "esqueleto-sin-vocabulario":
            orig = n._find_relevant_context

            def sin_nombres(*a, **k):
                ctx = orig(*a, **k)
                if isinstance(ctx, dict):
                    ctx.pop("mathlib_verificado", None)
                return ctx

            n._find_relevant_context = sin_nombres
            deshacer.append(lambda: setattr(n, "_find_relevant_context", orig))
        return lambda: [f() for f in reversed(deshacer)]

    raise ValueError(config)


#: La instrucción de la rama `esqueleto`, en inglés como todo lo que va al
#: formalizador. Sustituye a `core._INSTRUCCION_SORRY`.
ESQUELETO = (
    "- Write the proof, not only the statement. Follow the textbook argument as a\n"
    "  chain of small steps: each step is a `have` with its own statement, with the\n"
    "  informal reason in a `--` comment above it, and the last line concludes from\n"
    "  them. If you cannot prove a step, close THAT step with `sorry` and go on;\n"
    "  never leave the whole proof as one `sorry`. If Mathlib already has the result\n"
    "  or a step, use its lemma.\n"
)


#: Tokens que consume UN caso completo. TERCERA CIFRA, Y LAS DOS ANTERIORES
#: ESTABAN MAL POR EL MISMO MOTIVO: muestra de uno.
#:
#:   1ª  supuesta      2,5 llamadas de 2100/550   ->  $0,020/caso
#:   2ª  de la prueba de humo (UN caso)           ->  $0,031/caso
#:   3ª  de la tanda real de 20 casos             ->  $0,088/caso
#:
#: La segunda salía de medir el caso 1, que resulta ser de los baratos. El
#: reparto es de COLA MUY PESADA —mínimo $0,017, mediana $0,026, máximo
#: $0,314— porque los casos difíciles gastan rondas de reparación. La media
#: es 3,4 veces la mediana, así que presupuestar con la mediana o con un caso
#: suelto se queda corto por un factor de tres.
#:
#: Es el mismo error que este repositorio documenta en otros sitios: medir n=1
#: y llamarlo medición. Aquí costó que la rama de control no llegara a correr.
TOKENS_POR_CASO = (18000, 3900)

#: Y TAMPOCO SON LOS MISMOS TOKENS EN TODAS LAS RAMAS. Los 18 000 de arriba
#: incluyen las rondas de reparacion, que arrastran el error de Lean y el
#: codigo anterior. `sin-reparacion` no las tiene: una formalizacion y una
#: traduccion. Medido en la prueba de humo: $0,025 el caso.
TOKENS_POR_CASO_POR_RAMA = {
    "sin-reparacion": (7000, 1500),
}

#: El caso más caro observado. El tope se comprueba ANTES de empezar cada
#: caso reservando esto: si no cabe el peor caso, se para. Comprobarlo sólo
#: después es cerrar la puerta con el gasto ya hecho — la tanda de 20 se pasó
#: $0,054 del tope justo así.
PEOR_CASO = 0.32

#: El peor caso NO es el mismo en todas las ramas, y usar el de la mas cara
#: para todas deja dinero sin gastar por prudencia mal calibrada.
#:
#: Los $0,32 son de `completo`, donde una consulta dificil encadena dos rondas
#: de reparacion. En `sin-reparacion` esa cola no existe por construccion: la
#: rama hace una formalizacion y una traduccion y se acabo. Medido en la
#: prueba de humo: $0,025.
PEOR_CASO_POR_RAMA = {
    "sin-reparacion": 0.08,
}

#: Y CON HAIKU 5.5 LA COLA ES OTRA. Los $0,32 son de Sonnet; con Haiku el peor
#: caso medido en 53 ejercicios de ProofNet fue $0,077 en `completo`
#: (26-10-2026). Reservar lo de Sonnet con un presupuesto casi nulo paraba la
#: tanda mucho antes de llegar al tope.
PEOR_CASO_POR_MODELO = {"claude-haiku-5-5": 0.10}

#: Y EL MODELO NO SE DEDUCE DEL YAML.
#:
#: `nucleo_config.yaml` dice `claude-sonnet-5`, pero ese fichero sólo lo lee
#: la interfaz: `Nucleo()` construido a pelo usa el defecto del dataclass, que
#: es `claude-opus-5` en LOS DOS `LLMConfig`. La prueba de humo se facturó a
#: Opus mientras la pasada en seco anunciaba Sonnet — o sea que el presupuesto
#: mentía por 2,5×. Aquí el modelo se pasa explícito y se fija en el Núcleo.
MODELO_POR_DEFECTO = "claude-sonnet-5"


#: Segundos por caso, medidos con Haiku 5.5 el 25-10-2026 (media de 20 casos;
#: la mediana es menor, la cola de `completo` llega a 385 s). El tiempo lo pone
#: Lean en el USB, no el modelo.
SEGUNDOS_POR_CASO = {"completo": 72, "sin-vocabulario": 48, "sin-reparacion": 48}


#: CUARTA CIFRA, Y OTRA VEZ POR LA MISMA RAZÓN. Las de arriba son de los casos
#: de la campaña, y ProofNet es más difícil: medido el 26-10-2026 con Haiku 5.5
#: sobre 53 ejercicios, `completo` costó $0,0146 de media por consulta
#: (mediana $0,0030, máximo $0,077), 3,9 veces lo que dan TOKENS_POR_CASO y el
#: precio. La cola es la de siempre, las rondas de reparación. Presupuestada
#: con los casos, la tanda A se quedó sin saldo en la consulta 77 de 123.
#:
#: Y NO ERA PROOFNET: ERA EL HISTORIAL (27-10-2026). Cada ronda de reparación
#: llevaba el chat entero de la sesión, así que una consulta costaba más cuanto
#: más tarde llegaba ($0,007 en la décima, $0,077 en la 62). Con el proceso
#: recién empezado, las 20 primeras de la parte reanudada costaron $0,0028 de
#: media, menos que los casos. Arreglada la reparación, sin factor.
FACTOR_PROOFNET = {"completo": 1.0}


def presupuesto(n_casos: int, configs, modelo: str, n_proofnet: int = 0) -> tuple:
    """Lo que va a costar, con el precio real. Ninguna llamada. De los casos,
    `n_proofnet` son ejercicios de ProofNet."""
    from nucleo.llm.contador import precio_de
    pe, ps = precio_de(modelo)
    entrada, salida = TOKENS_POR_CASO
    if len(configs) == 1:
        entrada, salida = TOKENS_POR_CASO_POR_RAMA.get(
            configs[0], TOKENS_POR_CASO)
    por_caso = entrada / 1e6 * pe + salida / 1e6 * ps
    n = n_casos * len(configs)
    extra = sum(FACTOR_PROOFNET.get(c, 1.0) - 1.0 for c in configs) * n_proofnet * por_caso
    return modelo, n, n * por_caso + extra, por_caso


async def main(n_casos, configs, ejecutar: bool, tope: float,
               modelo: str, salida: str = SALIDA, grabaciones: str = "",
               banco: str = "", desde: int = 0, reanudar: bool = False) -> int:
    # EL BANCO, SI LO HAY (26-10-2026): con 20 casos la potencia de McNemar
    # no llega a 0,20 ni para 20 puntos (`banco_de_la_transicion.py`). Y
    # `desde` salta las que ya se corrieron: el banco solo crece por el final,
    # así que ampliar una tanda es correr lo que falta.
    if banco:
        from scripts.banco_de_la_transicion import leer
        consultas = leer(banco)[desde:][:n_casos]
        casos, ids = [c["es"] for c in consultas], [c["id"] for c in consultas]
    else:
        casos = CASOS[desde:][:n_casos]
        ids = ["caso-%02d" % i for i in range(desde + 1, desde + len(casos) + 1)]

    # SE ACUMULA, NO SE SOBRESCRIBE.
    #
    # Esto hacía `json.dump` a pelo, y como las ramas se corren en tandas
    # separadas —la de control se lanzó después, en su propia ejecución— la
    # segunda tanda BORRABA la primera. O sea que el fichero habría perdido
    # los 20 casos de `completo` que ya estaban pagados, y con ellos la mitad
    # de la comparación. Se conservan las filas de las configuraciones que
    # esta tanda NO ha tocado.
    previo = {}
    try:
        previo = json.load(io.open(salida, encoding="utf-8"))
    except Exception:                                          # noqa: BLE001
        previo = {}
    # Y SE REANUDA (26-10-2026: la tanda A se quedó sin saldo en la consulta 77
    # de 123). Con `reanudar`, las filas sin error de esta salida se quedan y
    # sus consultas no se repiten. Solo con el mismo modelo y el mismo banco y,
    # más abajo, sobre el mismo grafo: si no, las filas no se pueden sumar.
    hechas = set()
    if reanudar and previo:
        if previo.get("modelo") != modelo or (previo.get("banco") or "") != banco:
            print("  NO SE REANUDA: %s es de otro modelo o de otro banco." % salida)
            return 1
        hechas = {(f.get("config"), f.get("id")) for f in previo.get("filas") or []
                  if f.get("config") in configs and f.get("id") and not f.get("error")}
    viejas = [f for f in (previo.get("filas") or [])
              if f.get("config") not in configs or (f.get("config"), f.get("id")) in hechas]
    gasto_previo = float(previo.get("gastado") or 0.0)
    pendientes = {c: [i for i in ids if (c, i) not in hechas] for c in configs}

    coste = ejecuciones = 0
    for c in configs:
        n_pn = sum(1 for i in pendientes[c] if not i.startswith("caso-"))
        modelo, e, k, _ = presupuesto(len(pendientes[c]), (c,), modelo, n_pn)
        ejecuciones, coste = ejecuciones + e, coste + k
    horas = sum(SEGUNDOS_POR_CASO.get(c, 72) * len(pendientes[c]) for c in configs) / 3600

    print("=== CAMPAÑA DE GRABACIÓN ===")
    print("  casos          : %d%s%s" % (len(casos), "  (banco %s)" % banco if banco else "",
                                         ", desde la %d" % (desde + 1) if desde else ""))
    print("  configuraciones: %s" % ", ".join(configs))
    print("  modelo         : %s" % modelo)
    print("  ejecuciones    : %d  (%s)" % (ejecuciones, ", ".join(
        "%s %d" % (c, len(pendientes[c])) for c in configs)))
    if hechas:
        print("  se reanuda     : %d filas sin error se quedan" % len(hechas))
    print("  COSTE ESTIMADO : $%.2f  (ProofNet en completo, x%.1f: medido el 27-10)"
          % (coste, FACTOR_PROOFNET["completo"]))
    print("  TOPE DURO      : $%.2f  (se para al pasarlo)" % tope)
    print("  + tiempo de Lean: ~%d verificaciones, ~%.1f h con lo medido el 25-10"
          % (ejecuciones, horas))
    if coste > tope:
        print("\n  AVISO: el estimado PASA del tope. El tope manda: la tanda")
        print("  se cortará a medias y quedará desequilibrada entre ramas.")
        print("  Baja --casos o quita una configuración.")

    if not ejecutar:
        print("\n  PASADA EN SECO: no se ha llamado a nadie.")
        print("  Para gastar de verdad: --ejecutar")
        return 0

    if not _cargar_clave():
        print("\n  No hay ANTHROPIC_API_KEY ni .env. No se ejecuta.")
        return 1

    import logging
    logging.disable(logging.INFO)
    os.environ["METAMAT_GRABAR"] = "1"
    from nucleo.core import Nucleo
    from nucleo import grabacion
    from nucleo.graph.huella import huella
    from nucleo.llm.contador import Contador

    # OTRA TANDA, OTRO CORPUS. Las 66 formalizaciones grabadas son el banco de
    # otras mediciones (`cabecera_de_los_nombres`, `campos_en_la_reparacion`);
    # una tanda nueva —otro modelo, otro día— se graba aparte para no cambiarlo.
    if grabaciones:
        import pathlib
        destino = pathlib.Path(grabaciones)
        destino.parent.mkdir(parents=True, exist_ok=True)
        grabacion._ruta = lambda: destino

    # CADA GRABACIÓN, CON EL ID DE SU CONSULTA. La grabación guarda la consulta
    # ya traducida y el análisis casaba por orden dentro de cada rama, así que
    # una consulta que fallara antes de grabarse desalineaba todas las de
    # detrás (26-10-2026). El Núcleo importa `grabar` al llamarla: basta con
    # cambiarla en el módulo.
    actual = {"id": ""}
    grabar = grabacion.grabar

    def grabar_con_id(*a, extra=None, **k):
        return grabar(*a, extra=dict(extra or {}, id=actual["id"]), **k)

    grabacion.grabar = grabar_con_id

    # EL TOPE NO SE FIA DE LA ESTIMACION.
    #
    # `presupuesto()` multiplica una media de llamadas por caso, y una media
    # se equivoca hacia arriba tanto como hacia abajo. El contador lleva el
    # gasto REAL —lo registra cada llamada—, asi que el tope se comprueba
    # contra eso: se toma el total al empezar y se para en cuanto lo gastado
    # en esta tanda pasa del limite. Es la diferencia entre un presupuesto y
    # una promesa.
    gasto_inicial = Contador.total()

    def gastado() -> float:
        return Contador.total() - gasto_inicial

    # lo que se reanuda se midió sobre su grafo, y lo nuevo tiene que ser el mismo
    filas, grafo = [], (previo.get("grafo") or {}) if hechas else {}

    # Y SE GUARDA FILA A FILA. Una tanda del banco son horas de Lean, y con un
    # solo volcado al final un corte a mitad perdía todo lo pagado
    # (26-10-2026). Se escribe aparte y se renombra: un corte en plena
    # escritura no deja el fichero a medias.
    def guardar():
        tmp = salida + ".tmp"
        with io.open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"modelo": modelo, "tope": tope,
                       "gastado": round(gasto_previo + gastado(), 4),
                       "gastado_esta_tanda": round(gastado(), 4),
                       "banco": banco, "desde": desde, "grafo": grafo,
                       "filas": viejas + filas},
                      fh, indent=1, ensure_ascii=False)
        os.replace(tmp, salida)

    agotado = False
    for config in configs:
        if agotado or not pendientes[config]:
            continue
        print("\n--- %s ---" % config)
        n = Nucleo()
        await n.initialize()
        # Y LAS RAMAS, SOBRE EL MISMO GRAFO EN DISCO. Si cambia a mitad de la
        # tanda —un nodo nuevo desde la interfaz—, no se pueden parear: se
        # aborta con lo que ya está guardado.
        h = huella(n._graph)
        if grafo and h != grafo:
            print("  EL GRAFO CAMBIÓ ENTRE RAMAS (%s -> %s). Se aborta."
                  % (grafo.get("hash"), h.get("hash")))
            return 1
        grafo = h
        # EL MODELO, EXPLÍCITO. Ver la nota de `MODELO_POR_DEFECTO`: sin esto
        # el Núcleo arranca en Opus por el defecto del dataclass y la tanda
        # cuesta 2,5 veces lo presupuestado.
        n.reconfigure_llm("anthropic", modelo,
                          os.environ["ANTHROPIC_API_KEY"], max_tokens=4096)
        if getattr(n._llm.config, "model", "") != modelo:
            print("  NO SE PUDO FIJAR EL MODELO (%s). Se aborta."
                  % getattr(n._llm.config, "model", "?"))
            return 1

        # EL GRAFO NO PUEDE CAMBIAR ENTRE RAMAS. Cada cinco consultas el Núcleo
        # intenta llenar un hueco conceptual —una llamada más y, si Lean lo
        # verifica, un nodo nuevo—, así que dos ramas podían medirse sobre
        # grafos distintos. La campaña de los mapas ya lo apagaba (23-10-2026).
        async def _nada():
            return None
        n._intentar_llenar_hueco = _nada
        restaurar = _apagar(n, config)
        try:
            grabacion.activar(config)
            for i, (q, qid) in enumerate(zip(casos, ids), 1):
                if (config, qid) in hechas:
                    continue
                # SE RESERVA EL PEOR CASO. Comprobar `gastado() >= tope`
                # deja pasar un caso que puede costar $0,31, y así la tanda
                # anterior acabó $0,054 por encima del tope.
                reserva = min(PEOR_CASO_POR_MODELO.get(modelo, PEOR_CASO),
                              PEOR_CASO_POR_RAMA.get(config, PEOR_CASO))
                if gastado() + reserva > tope:
                    print("\n  TOPE DE $%.2f: quedan $%.3f y el peor caso "
                          "cuesta $%.2f. Se para ($%.3f gastados)."
                          % (tope, tope - gastado(), reserva, gastado()))
                    break
                t0 = time.time()
                codigo = ""
                estado, compuesta = "", None
                actual["id"] = qid
                try:
                    r = await n.process(q)
                    # EL ESTADO FINAL, NO SOLO EL DE LEAN. `veredicto` es el de
                    # la formalización, ANTES de la cascada: un SORRY que la
                    # cascada cierra entero seguía grabándose como SORRY. La
                    # prueba compuesta es la que Lean compiló en modo estricto
                    # con los cierres de la cascada (06-11-2026).
                    _md = getattr(r, "metadata", None) or {}
                    estado = _md.get("verification_status", "") or ""
                    compuesta = _md.get("prueba_compuesta")
                    # EL VEREDICTO VIVE EN `lean_result.status`.
                    #
                    # Aqui ponia `getattr(r, "lean_status", "")`, que NO existe
                    # en `NucleoResponse` —tiene `lean_result`— y devolvia ""
                    # siempre. La tanda entera habria grabado veredictos vacios
                    # y el gasto se habria perdido sin que nada fallara. Es la
                    # familia de fallo contra la que este repositorio tiene una
                    # suite: el instrumento roto que no protesta.
                    lr = getattr(r, "lean_result", None)
                    veredicto = str(getattr(lr, "status", "")) if lr else ""
                    # `codigo_verificado` es el que Lean vio DE VERDAD, no el
                    # que se le pasó: `check_code` normaliza antes de compilar.
                    codigo = getattr(lr, "codigo_verificado", "") or ""
                    err = None
                except Exception as exc:                        # noqa: BLE001
                    veredicto, err = "", "%s: %s" % (type(exc).__name__, exc)
                seg = time.time() - t0
                # Y EL CÓDIGO MISMO. La grabación guarda la PRIMERA
                # formalización; sin este, de un «verifica» no se podía
                # comprobar si la revisión había debilitado el enunciado
                # (25-10-2026).
                filas.append({"id": qid, "consulta": q, "config": config,
                              "veredicto": str(veredicto), "seg": round(seg, 1),
                              "error": err, "gastado": round(gastado(), 4),
                              "nchars": len(codigo), "codigo": codigo,
                              "estado": estado, "compuesta": compuesta})
                guardar()
                print("  [%2d/%2d] %-42s %-10s %5.1fs  $%.3f%s"
                      % (i, len(casos), q[:42], veredicto, seg, gastado(),
                         "  ERROR" if err else ""))
                if err and "credit balance" in err.lower():
                    # y no se sigue con la rama siguiente, que fallaría igual
                    print("\n  SALDO AGOTADO. Se para y se guarda lo que hay.")
                    agotado = True
                    break
        finally:
            restaurar()

    # una reanudación sin nada que correr no reescribe: dejaba
    # `gastado_esta_tanda` en 0 sobre la tanda que sí gastó (A, 27-10-2026)
    if filas or not hechas:
        guardar()
    print("\n  GASTO REAL DE ESTA TANDA: $%.3f  (estimado $%.2f, tope $%.2f)"
          % (gastado(), coste, tope))
    print("\n-> %s" % salida)
    print("   y las formalizaciones en %s," % (grabaciones or
                                               "data/grabaciones/formalizaciones.jsonl"))
    print("   desde donde `python -m scripts.replay` las repite gratis.")
    if agotado:
        # otra salida, para que quien encadena tandas no siga como si nada
        print("\n  SIN SALDO: recargar y volver a lanzar con --reanudar.")
        return 2
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--casos", type=int, default=None,
                    help="cuántos casos, desde el principio (def. todos)")
    ap.add_argument("--desde", type=int, default=0,
                    help="saltar las primeras N, ya corridas (def. 0)")
    ap.add_argument("--banco", default="",
                    help="banco de consultas (data/banco_de_la_transicion.json); "
                         "sin él, los casos de siempre")
    ap.add_argument("--configs", default=",".join(CONFIGS))
    ap.add_argument("--ejecutar", action="store_true",
                    help="gastar de verdad; sin esto sólo dice cuánto costaría")
    ap.add_argument("--tope", type=float, default=1.70,
                    help="tope duro en dólares; se para al pasarlo (def. 1.70)")
    ap.add_argument("--modelo", default=MODELO_POR_DEFECTO,
                    help="se FIJA en el Núcleo; el defecto del dataclass es "
                         "opus-5 y cuesta 2,5x (def. %s)" % MODELO_POR_DEFECTO)
    ap.add_argument("--salida", default=SALIDA,
                    help="donde se acumulan las filas (def. %s)" % SALIDA)
    ap.add_argument("--grabaciones", default="",
                    help="grabar las formalizaciones aquí y no en el corpus de "
                         "las 66 (def. el corpus)")
    ap.add_argument("--reanudar", action="store_true",
                    help="dejar las filas sin error de --salida y correr lo que falta")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(
        main(a.casos, tuple(a.configs.split(",")), a.ejecutar, a.tope,
             a.modelo, a.salida, a.grabaciones, a.banco, a.desde, a.reanudar)))
