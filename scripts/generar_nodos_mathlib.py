# -*- coding: utf-8 -*-
"""Genera los nodos de COBERTURA que faltan, leyendo la taxonomía de Mathlib.

POR QUE (situacion ANTES de correr esto, no la de ahora). El grafo cubria el
32,7 % de los teoremas de Mathlib, y lo que faltaba no estaba repartido al
azar: `Order` estaba a cero con 12 128 teoremas y `Data` al 3,4 % con 19 303
— o sea, orden, desigualdades, y la matematica elemental (Nat, Set, Finset,
List).

DESPUES. Con los nodos que genera esto, la cobertura es del 79,2 % (137 476 de
173 636): `Order` 62,5 %, `Data` 85,7 %, `Algebra` 92,2 %. Sigue habiendo
ramas a cero —`Condensed` 0 de 75, `Control` 0 de 189—. La cifra viva esta en
`data/cobertura_taxonomia.json`; si se lee el 32,7 % de aqui como si fuera la
actual, se subestima el grafo a la mitad. Medido: ante `(a+b)^2 = a^2+2ab+b^2` NO HAY NODO que
recuperar, y por eso tres emparejadores distintos fallaron en algebra (7 %)
mientras acertaban en geometria (53-66 %), donde el nodo si existe.

Mathlib trae la ruta de construccion entera:

    id, name      la ruta del modulo
    description   el docstring `/-! # ... -/`
    keywords      los nombres de declaracion de debajo
    dependencies  EL DAG DE IMPORTS — dependencias reales, no curadas
    level         la profundidad en la jerarquia

QUE SE GENERA Y QUE NO. Solo modulos con >= UMBRAL teoremas debajo, para no
ahogar los conceptos curados con mil conceptos de relleno: el trabajo
categorico —colimites, delgadez, orden de complejidad— esta probado en Lean
sobre un grafo pequeño y no debe diluirse.

Y LOS GENERADOS VAN MARCADOS. Llevan `origen="mathlib"` e `interpretado=False`
porque NADIE los ha leido categoricamente. Los de math_domains.py dicen «un
objeto es un grupo, las flechas son homomorfismos»; estos solo dicen donde
vive algo en Mathlib. Mezclarlos sin distinguir haria que interpretacion.py
afirmara sobre ellos lo que nadie ha decidido.

Escribe `nucleo/pillars/mathlib_taxonomy.py`, que es codigo revisable — no un
JSON opaco — para que se pueda leer, corregir a mano y versionar.

REPRODUCIBLE, Y NO SE BORRA NADA EN SILENCIO
--------------------------------------------
El 28 de septiembre de 2026 una corrida en seco dio CERO nodos. Correrla con
`--escribir` habria vaciado el fichero: los 125 nodos fuera. Dos fallos, uno
encima del otro:

  * `UMBRAL` decia 500 y el fichero se genero con 200 (lo dice su cabecera).
    Con el valor por defecto se habrian perdido 81 de los 125.
  * Las ramas «ya cubiertas» se leian de `data/mathlib_modulos.json` sin
    distinguir quien las cubre. Desde el 6 de septiembre ese mapa trae
    tambien los 125 generados —y las 22 areas—, asi que cada nodo excluia su
    propia rama. Es el mismo fallo que ya se habia arreglado para los ids
    («los ya generados no cuentan como existentes»), vuelto a entrar por la
    otra puerta.

Lo que lo impide ahora:

  * la salida es una funcion PURA de sus entradas —el fuente de Mathlib, los
    parametros de abajo, las ramas que cubren los CURADOS y `CONSERVAR`—, y
    el fichero generado lleva escritas esas entradas en `GENERACION`;
  * la corrida en seco compara con el fichero actual y dice que nodos
    desaparecerian, cuales apareceran y cuales cambian;
  * `--escribir` se niega a quitar nodos sin `--aceptar-bajas`;
  * `tests/test_generador_mathlib.py` falla si los parametros o la version de
    Mathlib ya no son los del fichero, o si un curado nuevo cae sobre una
    rama generada sin que nadie lo haya decidido.

    python scripts/generar_nodos_mathlib.py            # muestra lo que haria
    python scripts/generar_nodos_mathlib.py --escribir # lo escribe
"""
import argparse
import collections
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
MATH = RAIZ + "/.lake/packages/mathlib/Mathlib"
DESTINO = RAIZ + "/nucleo/pillars/mathlib_taxonomy.py"
MAPA = RAIZ + "/data/mathlib_modulos.json"

#: Con 200 se genero el fichero que carga el sistema. Estuvo a 500 sin que
#: nadie regenerara, y era una trampa: el valor por defecto borraba 81 nodos.
UMBRAL = 200
NIVEL = 2
MAX_KW = 24

#: EL CRITERIO PARA CONSERVAR UNA RAMA QUE YA TOCA UN CURADO.
#:
#: La regla de siempre es no generar lo que un curado ya cubre. Pero la tanda
#: de curacion del 12 de septiembre cayo sobre 26 ramas que ya tenian nodo
#: generado, y «cubre» decia demasiado poco: bastaba con que UN modulo del
#: curado estuviera dentro. `elementary-number-theory` se ancla en
#: `Data.Nat.Prime.Defs` y eso daba por cubierta `Data.Nat` entera, 1916
#: teoremas.
#:
#: Asi que se mide, y la regla se escribio ANTES de medir (28-09-2026): que
#: parte de los teoremas de la rama cae bajo los modulos ancla de sus curados
#: (cada modulo con su subarbol, `cobertura_fina`).
#:
#:   >= COBERTURA_QUE_BASTA   el curado ya es la rama: el generado sobra.
#:   <  COBERTURA_QUE_BASTA   el generado es el unico que representa el resto
#:                            del territorio: se queda.
#:
#: El numero de cada rama es esa cobertura, en %. El test lo recalcula.
COBERTURA_QUE_BASTA = 50.0
CONSERVAR = {
    "SetTheory.ZFC": 46.2, "LinearAlgebra.LinearIndependent": 43.8,
    "LinearAlgebra.Basis": 36.7, "LinearAlgebra.Dual": 30.8,
    "RingTheory.PowerSeries": 23.8, "RingTheory.Localization": 23.0,
    "Algebra.MvPolynomial": 21.1, "CategoryTheory.Adjunction": 16.7,
    "RingTheory.DedekindDomain": 16.6, "MeasureTheory.Integral": 16.5,
    "Analysis.BoxIntegral": 14.5, "NumberTheory.ModularForms": 14.4,
    "NumberTheory.LSeries": 13.4, "Data.Real": 12.5, "Algebra.Lie": 9.5,
    "Geometry.RingedSpace": 9.4, "Algebra.Polynomial": 8.4,
    # 5,5 -> 25,4 el 04-10-2026: con el mapa de modulos al dia,
    # `trigonometric-functions` (`Real.sin`) y `exponential-logarithm`
    # (`Real.exp`) se anclan en `Analysis.Complex`. Sigue bajo el 50 %.
    "Analysis.Complex": 25.4, "LinearAlgebra.TensorProduct": 5.1,
    "Algebra.Category": 4.7, "Order.Filter": 4.5,
    "LinearAlgebra.Dimension": 4.3, "CategoryTheory.Limits": 4.1,
    "Data.Nat": 3.1,
    # la tanda 2 (29-09-2026) cayo sobre ocho ramas generadas; su concepto
    # se ancla en unos pocos ficheros de cada una, y el generado se queda
    "CategoryTheory.Monoidal": 18.5, "Analysis.Convex": 13.5,
    "Data.Finset": 8.2, "Analysis.SpecialFunctions": 7.9,
    "Algebra.BigOperators": 7.0, "Data.Set": 1.5, "Order.Interval": 0.6,
    "Algebra.Order": 0.1,
}

#: Las que el criterio retiro, con su cobertura. Se quedan escritas para que
#: nadie las vuelva a generar sin ver por que salieron.
RETIRADAS_POR_COBERTURA = {
    "Computability.Primrec": 62.0,       # primitive-recursive-functions
    "RingTheory.GradedAlgebra": 50.7,    # homogeneous-ideals, -localization
}

#: De donde salen los nombres de cada nodo: los sustantivos de Mathlib leidos
#: de la declaracion (cualificados, con cuantas veces se citan).
SUSTANTIVOS = RAIZ + "/data/sustantivos_mathlib.jsonl"
MAX_NOMBRES = 5
TIPOS_SUSTANTIVO = ("structure", "class", "inductive", "abbrev", "def")

TEO = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+)?"
                 r"(?:theorem|lemma)\s+")
DECL = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+"
                  r"|noncomputable\s+)*"
                  r"(?:theorem|lemma|def|structure|class|abbrev)\s+"
                  r"([A-Za-z_][\w.']*)")
DOC = re.compile(r"/-!(.*?)-/", re.S)
IMP = re.compile(r"^(?:public\s+|meta\s+|private\s+|protected\s+)*import\s+"
                 r"([A-Za-z_][\w.]*)", re.M)
IGNORAR = {"Tactic", "Util", "Testing", "Deprecated", "Mathport", "Init", "Lean"}

#: Area de primer nivel -> pilar. ES UNA ASIGNACION DE COBERTURA, no una
#: lectura categorica: dice «esto vive sobre conjuntos», no «un objeto de este
#: nodo es tal cosa y sus flechas son tales otras». Hace falta porque el codigo
#: del runtime accede a `skill.pillar.name` y no admite None.
PILAR = {
    "CategoryTheory": "CAT", "Logic": "LOG", "ModelTheory": "LOG",
    "Computability": "TYPE", "Data": "SET", "Order": "SET",
}

#: Area -> categoria del grafo, para que las tacticas medidas les apliquen.
CATEGORIA = {
    "Algebra": "algebra", "RingTheory": "algebra", "GroupTheory": "algebra",
    "LinearAlgebra": "algebra", "FieldTheory": "algebra",
    "RepresentationTheory": "algebra",
    "Analysis": "analysis", "CategoryTheory": "category-theory",
    "Combinatorics": "combinatorics", "Computability": "computation",
    "Geometry": "geometry", "Logic": "logic", "ModelTheory": "logic",
    "NumberTheory": "number-theory", "Probability": "probability",
    "MeasureTheory": "probability", "Dynamics": "probability",
    "SetTheory": "set-theory", "Order": "set-theory", "Topology": "topology",
    "Data": "algebra", "AlgebraicGeometry": "geometry",
    "AlgebraicTopology": "topology", "NumberField": "number-theory",
}


def _palabras(nombre):
    n = nombre.split(".")[-1]
    n = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", n)
    return n.replace("_", " ").lower()


def recorrer():
    """clave de profundidad NIVEL -> datos crudos del subarbol."""
    datos = collections.defaultdict(
        lambda: {"teoremas": 0, "docs": [], "titulos": [], "decls": [],
                 "imports": set(), "modulos": [], "por_fichero": {}})
    for raiz, dirs, fs in os.walk(MATH):
        # EL ORDEN DEL RECORRIDO DECIDE LA SALIDA: los docstrings, los titulos
        # y las 400 declaraciones de cada rama son las PRIMERAS que se
        # encuentran. `os.walk` da las carpetas en el orden del sistema de
        # ficheros —alfabetico sin mayusculas en NTFS, cualquiera en ext4—, y
        # en otra maquina el mismo Mathlib daba otras keywords. Se fija el de
        # NTFS, que es con el que se genero el fichero.
        dirs.sort(key=str.upper)
        for f in sorted(fs):
            if not f.endswith(".lean"):
                continue
            rel = os.path.relpath(os.path.join(raiz, f), MATH)
            partes = rel[:-5].replace("\\", "/").split("/")
            if partes[0] in IGNORAR or len(partes) < NIVEL:
                continue
            clave = ".".join(partes[:NIVEL])
            try:
                txt = io.open(os.path.join(raiz, f), encoding="utf-8",
                              errors="replace").read()
            except Exception:
                continue
            d = datos[clave]
            n_teo = sum(1 for l in txt.splitlines() if TEO.match(l))
            d["teoremas"] += n_teo
            d["modulos"].append("Mathlib." + ".".join(partes))
            d["por_fichero"]["Mathlib." + ".".join(partes)] = n_teo
            # SOLO el docstring del fichero RAIZ del concepto, o de su Basic /
            # Defs. La primera version cogia el primer docstring alfabetico del
            # subarbol y salian descripciones falsas: `Analysis.SpecialFunctions`
            # quedaba como «Inverse of the cosh function» y `Topology.Instances`
            # como «Ternary Cantor Set». Una descripcion equivocada es peor que
            # una generica, y mas cuando es justo el texto que el emparejador
            # semantico compara.
            hoja = partes[NIVEL - 1] if len(partes) == NIVEL else None
            raiz_concepto = (len(partes) == NIVEL or
                             (len(partes) == NIVEL + 1
                              and partes[NIVEL] in ("Basic", "Defs")))
            if raiz_concepto:
                m = DOC.search(txt)
                if m:
                    cuerpo = re.sub(r"[#*`]", " ", m.group(1)).strip()
                    cuerpo = " ".join(cuerpo.split())
                    if len(cuerpo) > 30:
                        # el del propio modulo manda sobre el de Basic/Defs
                        d["docs"].insert(0 if hoja else len(d["docs"]),
                                         cuerpo[:300])
            # Los TITULOS de los docstrings del subarbol, como respaldo. El
            # nodo mas grande, `Algebra.Order` con 5140 teoremas, no tiene
            # fichero raiz ni Basic, y sin esto se quedaba descrito con una
            # sopa de identificadores: «algebra order. smul, comp, perm». Los
            # titulos siguen siendo palabras de Mathlib y dicen de que va.
            if len(d["titulos"]) < 12:
                mt = DOC.search(txt)
                if mt:
                    prim = mt.group(1).strip().splitlines()
                    for l in prim[:2]:
                        l = l.strip().lstrip("#").strip()
                        if 8 < len(l) < 70 and l not in d["titulos"]:
                            d["titulos"].append(l)
                            break
            if len(d["decls"]) < 400:
                for l in txt.splitlines():
                    mm = DECL.match(l)
                    if mm:
                        d["decls"].append(mm.group(1))
            for imp in IMP.findall(txt[:8000]):
                if imp.startswith("Mathlib."):
                    p = imp.split(".")
                    if len(p) > NIVEL and p[1] not in IGNORAR:
                        otro = ".".join(p[1:NIVEL + 1])
                        if otro != clave:
                            d["imports"].add(otro)
    return datos


def _id(clave):
    return "mathlib-" + clave.replace(".", "-").lower()


def es_curado(sid: str) -> bool:
    """¿Lo escribio una persona? Ni generado aqui ni puerta de area."""
    return not sid.startswith("mathlib-") and not sid.startswith("area-")


def ramas_cubiertas(por_skill: dict) -> dict:
    """rama de profundidad NIVEL -> los CURADOS que viven en ella.

    Solo cuentan los curados. Contar los generados hace que cada uno excluya
    su propia rama —el fallo del 28-09—, y contar las areas excluiria
    `Algebra.Order` porque `area-algebra` apunta a un modulo de debajo.
    """
    cub = collections.defaultdict(list)
    for sid, mods in por_skill.items():
        if not es_curado(sid):
            continue
        for m in mods:
            p = m.replace("Mathlib.", "", 1).split(".")
            rama = ".".join(p[:NIVEL])
            if sid not in cub[rama]:
                cub[rama].append(sid)
    return dict(cub)


def rama_de(modulo: str) -> str:
    """`Mathlib.Data.Real.Basic` -> `Data.Real`."""
    return ".".join(modulo.replace("Mathlib.", "", 1).split(".")[:NIVEL])


def cobertura_fina(rama: str, datos, por_skill: dict, cubiertas: dict) -> float:
    """% de los teoremas de la rama que caen bajo los modulos ancla de sus
    curados, cada modulo con su subarbol."""
    d = datos.get(rama)
    if not d or not d["teoremas"]:
        return 0.0
    pref = "Mathlib." + rama
    anclas = {m for s in cubiertas.get(rama, ()) for m in por_skill.get(s, ())
              if m == pref or m.startswith(pref + ".")}
    dentro = sum(t for m, t in d["por_fichero"].items()
                 if any(m == a or m.startswith(a + ".") for a in anclas))
    return round(100.0 * dentro / d["teoremas"], 1)


def sustantivos_por_rama(ruta: str = None) -> dict:
    """rama -> los MAX_NOMBRES sustantivos mas citados de la rama.

    Cualificados, porque se leen de la declaracion y no del fichero: el
    generador sacaba `IsGaussian` de un `class IsGaussian` escrito dentro de
    `namespace ProbabilityTheory`, y en la raiz ese nombre no existe. Asi
    salieron 206 de 447 nombres que no existian.
    """
    por = collections.defaultdict(list)
    for l in io.open(ruta or SUSTANTIVOS, encoding="utf-8"):
        d = json.loads(l)
        corto = d.get("corto") or ""
        # `AlgebraicGeometry.PresheafedSpace.` sale asi de la lista: la
        # declaracion lleva universos (`structure PresheafedSpace.{u}`) y el
        # lector corta en la llave. Un nombre que acaba en punto no es nombre.
        if d["nombre"].endswith(".") or ".." in d["nombre"]:
            continue
        if (d.get("tipo") in TIPOS_SUSTANTIVO and corto[:1].isupper()
                and "_" not in corto):
            # a igualdad de citas, el nombre MAS CORTO: es el canonico.
            # `CategoryTheory.Limits.IsColimit` y no
            # `CategoryTheory.Functor.CoconeTypes.IsColimit`
            por[rama_de(d["modulo"])].append(
                (-(d.get("citas") or 0), len(d["nombre"]), d["nombre"], corto))
    out = {}
    for r, xs in por.items():
        xs.sort()
        vistos, sel = set(), []
        for _, _, nombre, corto in xs:
            # las citas se cuentan por nombre CORTO: `Filter.Tendsto` y
            # `Filter.Germ.Tendsto` traen la misma cifra; vale el primero
            if corto in vistos:
                continue
            vistos.add(corto)
            sel.append(nombre)
            if len(sel) >= MAX_NOMBRES:
                break
        out[r] = sel
    return out


def huella_de_sustantivos(ruta: str = None) -> str:
    """Del CONTENIDO, sin finales de linea: git los cambia segun la maquina."""
    import hashlib
    txt = io.open(ruta or SUSTANTIVOS, encoding="utf-8").read().replace("\r\n", "\n")
    return hashlib.sha256(txt.encode("utf-8")).hexdigest()[:12]


def version_de_mathlib() -> str:
    """El commit de Mathlib que fija `lake-manifest.json`."""
    from nucleo.graph.huella import mathlib_fijada
    return mathlib_fijada()


def generar(datos, cubiertas, umbral=UMBRAL, conservar=CONSERVAR,
            sustantivos=None):
    """Las fichas que tocan, a partir SOLO de sus argumentos."""
    if sustantivos is None:
        sustantivos = sustantivos_por_rama()
    candidatos = {k: v for k, v in datos.items()
                  if v["teoremas"] >= umbral
                  and (k not in cubiertas or k in conservar)}
    fichas = []
    for clave in sorted(candidatos, key=lambda k: -candidatos[k]["teoremas"]):
        d = candidatos[clave]
        area = clave.split(".")[0]
        sid = _id(clave)
        # keywords: vocabulario de las declaraciones, lo mas frecuente primero
        cnt = collections.Counter()
        for x in d["decls"]:
            for w in _palabras(x).split():
                if len(w) > 3:
                    cnt[w] += 1
        kws = [w for w, _ in cnt.most_common(MAX_KW)]

        # LOS NOMBRES QUE EL NODO APORTA AL PROMPT.
        #
        # Sin esto un nodo de cobertura gana sitio en el top-k del emparejador
        # y NO APORTA NI UN NOMBRE, porque `nombres_de_trabajo` solo lee el
        # veredicto y estos no lo tienen. Medido al pasar de 44 a 125 nodos: la
        # cobertura contra ProofNet BAJO de 14,2 % a 12,6 % y los enunciados
        # con algo que ofrecer de 280 a 258. Ocupaban y no daban.
        #
        # `keywords` no sirve para esto: son fragmentos en minuscula —`smul`,
        # `coeff`— y no identificadores. Solo TIPOS, no lemas: «empieza por
        # mayuscula» colaba `C_eq_algebraMap`, que inundaba lo ofrecido y hundio
        # la precision contra ProofNet de 13,5 % a 3,1 %, por debajo del nulo.
        #
        # Y SE LEEN DE LA DECLARACION, NO DEL FICHERO (28-09-2026). Hasta aqui
        # se tomaba el ultimo componente del modulo —`Order`, `SpecialFunctions`,
        # que muchas veces no son nada— y el nombre corto de las declaraciones
        # sin su namespace: `class IsGaussian` dentro de `namespace
        # ProbabilityTheory` salia como `IsGaussian`, que en la raiz no existe.
        # 226 de 447 no eran un termino. Ahora son los sustantivos mas citados
        # de la rama, cualificados, de `data/sustantivos_mathlib.jsonl`.
        nombres = list(sustantivos.get(clave, ()))
        # Sin docstring propio no se inventa: se describe con las palabras
        # del modulo y su vocabulario, que es verdad aunque sea pobre.
        if d["docs"]:
            desc = d["docs"][0]
        elif d["titulos"]:
            desc = "%s: %s" % (" ".join(_palabras(p) for p in clave.split(".")),
                               "; ".join(d["titulos"][:6]))
        else:
            desc = "%s. %s" % (" ".join(_palabras(p) for p in clave.split(".")),
                               ", ".join(kws[:10]))
        # dependencias: solo hacia conceptos que TAMBIEN se generan
        deps = sorted(_id(o) for o in d["imports"]
                      if o in candidatos and _id(o) != sid)
        fichas.append({
            "id": sid,
            "name": clave.replace(".", " · "),
            "description": desc[:280],
            "pillar": PILAR.get(area, "SET"),
            "level": 2,
            "dependencies": deps[:6],
            "category": CATEGORIA.get(area, "algebra"),
            "keywords": kws,
            "nombres": nombres,
            "modulo": "Mathlib." + clave,
            "teoremas": d["teoremas"],
        })
    return fichas


CAMPOS = ("name", "description", "pillar", "level", "category", "modulo",
          "teoremas", "dependencies", "keywords", "nombres")


def comparar(fichas, actuales) -> dict:
    """Lo que cambiaria respecto a los nodos que carga el sistema hoy."""
    nuevo = {f["id"]: f for f in fichas}
    viejo = {n.id: n for n in actuales}
    cambian = {}
    for sid in sorted(set(nuevo) & set(viejo)):
        dif = [c for c in CAMPOS if nuevo[sid][c] != getattr(viejo[sid], c)]
        if dif:
            cambian[sid] = dif
    return {"bajas": sorted(set(viejo) - set(nuevo)),
            "altas": sorted(set(nuevo) - set(viejo)),
            "cambian": cambian}


def texto(fichas, mathlib: str, sustantivos: str = None) -> str:
    gen = {"umbral": UMBRAL, "nivel": NIVEL, "max_kw": MAX_KW,
           "mathlib": mathlib, "conservadas": sorted(CONSERVAR),
           "sustantivos": sustantivos or huella_de_sustantivos()}
    lineas = ['# -*- coding: utf-8 -*-',
              '"""Nodos de COBERTURA generados desde la taxonomia de Mathlib.',
              '',
              'GENERADO por scripts/generar_nodos_mathlib.py — no editar a mano sin',
              'anotarlo: una regeneracion lo pisa. Se versiona como codigo, y no como',
              'JSON, para que se pueda leer y corregir en la revision.',
              '',
              'ESTOS NODOS NO ESTAN INTERPRETADOS. Los de math_domains.py llevan un',
              'veredicto categorico —«un objeto es un grupo, las flechas son',
              'homomorfismos»— decidido a mano. Estos solo dicen DONDE VIVE algo en',
              'Mathlib y con que vocabulario se habla de ello. Por eso llevan',
              '`interpretado=False`: para que nada afirme sobre ellos lo que nadie ha',
              'decidido.',
              '',
              '`dependencies` sale de los imports de Mathlib agregados por rama, y el',
              'cargador NO la usa: agregados, los imports forman ciclos (el mayor de 80',
              'ramas). Ver `load_mathlib_coverage` en math_domains.py.',
              '',
              'Umbral: %d teoremas. Profundidad: %d.' % (UMBRAL, NIVEL),
              '"""',
              'from dataclasses import dataclass, field',
              '',
              '#: Las entradas con que se genero este fichero. Si el generador cambia',
              '#: alguna, o Mathlib cambia de version, tests/test_generador_mathlib.py',
              '#: falla hasta que se regenere.',
              'GENERACION = {',
              '    "umbral": %d, "nivel": %d, "max_kw": %d,'
              % (gen["umbral"], gen["nivel"], gen["max_kw"]),
              '    "mathlib": %r,' % gen["mathlib"],
              '    "sustantivos": %r,' % gen["sustantivos"],
              '    "cobertura_que_basta": %r,' % COBERTURA_QUE_BASTA,
              '    "conservadas": [']
    for r in gen["conservadas"]:
        lineas.append('        %r,' % r)
    lineas += ['    ],',
               '}',
               '',
               '',
               '@dataclass',
               'class NodoCobertura:',
               '    """Un concepto de Mathlib que el grafo no tenia."""',
               '    id: str',
               '    name: str',
               '    description: str',
               '    pillar: str',
               '    level: int',
               '    category: str',
               '    modulo: str',
               '    teoremas: int',
               '    dependencies: list = field(default_factory=list)',
               '    keywords: list = field(default_factory=list)',
               '    #: Los sustantivos mas citados de la rama, cualificados, leidos de la',
               '    #: declaracion (`data/sustantivos_mathlib.jsonl`). Que existen lo',
               '    #: comprueba Lean en la ficha (`python -m scripts.anclas --sondear`).',
               '    nombres: list = field(default_factory=list)',
               '',
               '',
               'NODOS_MATHLIB = [']
    for f in fichas:
        lineas.append('    NodoCobertura(')
        lineas.append('        id=%r,' % f["id"])
        lineas.append('        name=%r,' % f["name"])
        lineas.append('        description=%r,' % f["description"])
        lineas.append('        pillar=%r, level=%d, category=%r,'
                      % (f["pillar"], f["level"], f["category"]))
        lineas.append('        modulo=%r, teoremas=%d,' % (f["modulo"], f["teoremas"]))
        lineas.append('        dependencies=%r,' % (f["dependencies"],))
        lineas.append('        keywords=%r,' % (f["keywords"],))
        lineas.append('        nombres=%r,' % (f["nombres"],))
        lineas.append('    ),')
    lineas.append(']')
    lineas.append('')
    return "\n".join(lineas)


def main(escribir, aceptar_bajas):
    print("recorriendo Mathlib...")
    datos = recorrer()
    print("  %d ramas a profundidad %d" % (len(datos), NIVEL))

    por_skill = json.load(io.open(MAPA, encoding="utf-8"))["por_skill"]
    cubiertas = ramas_cubiertas(por_skill)
    fichas = generar(datos, cubiertas)
    grandes = [k for k, v in datos.items() if v["teoremas"] >= UMBRAL]
    print("  con >= %d teoremas: %d · cubiertas por un curado: %d · "
          "conservadas aun asi: %d · se generan: %d"
          % (UMBRAL, len(grandes), sum(k in cubiertas for k in grandes),
             sum(k in cubiertas and k in CONSERVAR for k in grandes),
             len(fichas)))
    sobra = sorted(r for r in CONSERVAR if r not in cubiertas)
    if sobra:
        print("  en CONSERVAR sin curado que las cubra (sobran): %s" % sobra)
    # el criterio, recalculado: una conservada no puede estar ya cubierta
    for r in sorted(CONSERVAR):
        c = cobertura_fina(r, datos, por_skill, cubiertas)
        if c >= COBERTURA_QUE_BASTA or abs(c - CONSERVAR[r]) > 0.05:
            print("  AVISO %-32s cobertura %.1f %% (anotada %.1f %%)"
                  % (r, c, CONSERVAR[r]))

    try:
        from nucleo.pillars.mathlib_taxonomy import NODOS_MATHLIB as actuales
    except ImportError:
        actuales = []
    dif = comparar(fichas, actuales)
    print("\n  frente al fichero actual (%d nodos):" % len(actuales))
    print("    desaparecerian: %d %s" % (len(dif["bajas"]), dif["bajas"][:12]))
    print("    aparecerian:    %d %s" % (len(dif["altas"]), dif["altas"][:12]))
    print("    cambian:        %d" % len(dif["cambian"]))
    for sid, campos in list(dif["cambian"].items())[:12]:
        print("      %-44s %s" % (sid, ", ".join(campos)))
    for sid in dif["bajas"]:
        rama = next(n.modulo for n in actuales if n.id == sid).replace(
            "Mathlib.", "", 1)
        print("    baja %-40s %s" % (sid, (
            "la cubren %s al %.1f %%" % (", ".join(cubiertas[rama]),
                                         cobertura_fina(rama, datos, por_skill,
                                                        cubiertas))
            if rama in cubiertas
            else "menos de %d teoremas" % UMBRAL if datos[rama]["teoremas"] < UMBRAL
            else "?")))

    if not escribir:
        print("\n  (sin --escribir no se toca nada)")
        return 0
    if dif["bajas"] and not aceptar_bajas:
        print("\n  NO SE ESCRIBE: se perderian %d nodos. Si es lo que se quiere, "
              "--aceptar-bajas." % len(dif["bajas"]))
        return 1
    io.open(DESTINO, "w", encoding="utf-8", newline="\n").write(
        texto(fichas, version_de_mathlib()))
    print("\n  -> %s" % DESTINO)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--escribir", action="store_true")
    ap.add_argument("--aceptar-bajas", action="store_true",
                    help="permite que la regeneracion quite nodos")
    a = ap.parse_args()
    sys.exit(main(a.escribir, a.aceptar_bajas))
