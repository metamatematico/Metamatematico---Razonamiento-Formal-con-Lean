# -*- coding: utf-8 -*-
"""Cada cifra del artefacto contra su fuente: el grafo del runtime o su JSON.

No compara el documento consigo mismo —eso ya lo hace el auditor de
alineacion— sino con lo que MIDE cada cosa. Es la familia de error que el
auditor no ve: la cifra que cuadra con su propio parrafo y lleva meses sin
releerse.
"""
import collections
import io
import json
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, "E:/Metamatematico")
R = "E:/Metamatematico/"


def J(n):
    try:
        return json.load(io.open(R + "data/" + n, encoding="utf-8"))
    except Exception:
        return {}


# ── la verdad ───────────────────────────────────────────────────────────────
from nucleo.core import Nucleo                       # noqa: E402
from nucleo.graph.category import SkillCategory      # noqa: E402

n = Nucleo.__new__(Nucleo)
n._graph = SkillCategory()
Nucleo._load_foundational_skills(n)
g = n._graph
meta = {s.id: (s.metadata or {}) for s in g.skills}
tipo = collections.Counter(m.morphism_type.name for m in g.morphisms)
sort = collections.Counter(meta[s.id].get("sort") or "CONCEPTO" for s in g.skills)

pn, fu, do, he = (J("recuperacion_proofnet.json"), J("funtor_mathlib.json"),
                  J("banco_docstrings.json"), J("banco_herald.json"))
fi, em, ra = (J("fibracion_del_grafo.json"), J("emparejamiento.json"),
              J("ranker_en_la_cascada.json"))
vi, es, tr = (J("viajes.json"), J("categoria_de_estados.json"),
              J("tactic_ranker_report.json"))
#: el azar con 200 barajas por tanda y a igualdad de población (11-12-2026)
nes = J("nulo_estratificado.json")


def _rango_estratificado(medida, estratos):
    """(mínima, máxima) de las razones a igualdad de población, en todas las
    tandas, de las estandarizaciones que cuentan."""
    m = nes[medida]
    xs = [x for k in estratos for x in m["razones_entre_tandas"][k] if x is not None]
    return min(xs), max(xs)

lx, nu = pn["resultados"]["lexico"], pn["resultados"]["nulo"]
cur = fu["por_clase"]["curada"]
dg, dn = do["resultados"]["grafo"], do["resultados"]["nulo"]
hg, hn = he["resultados"]["grafo"], he["resultados"]["nulo"]
rk = ra["resultados"]

VERDAD = {
    "nodos": len(list(g.skills)),
    "morfismos": sum(tipo.values()),
    "DEPENDENCY": tipo["DEPENDENCY"], "TRANSLATION": tipo["TRANSLATION"],
    "IDENTITY": tipo["IDENTITY"], "ANALOGY": tipo["ANALOGY"],
    # el orden de estudio, separado de la lectura de Lean el 02-10-2026
    "STUDY": tipo["STUDY"],
    "CONCEPTO": sort["CONCEPTO"], "MODULO": sort["MODULO"], "AREA": sort["AREA"],
    "ProofNet precision": lx["precision"], "ProofNet cobertura": lx["cobertura"],
    "ProofNet nulo prec": nu["precision"], "ProofNet nulo cob": nu["cobertura"],
    "ProofNet factor": lx["precision"] / nu["precision"],
    "ProofNet con_algo": lx["con_algo"],
    "DAG medibles": cur["medibles"], "DAG confirmadas": cur["confirmadas"],
    "DAG tasa": cur["tasa_pct"], "DAG nulo": cur["nulo_pct"],
    "DAG factor": cur["factor"],
    "docstrings prec": dg["precision"], "docstrings cob": dg["cobertura"],
    "docstrings nulo p": dn["precision"], "docstrings nulo c": dn["cobertura"],
    "docstrings factor": dg["precision"] / dn["precision"],
    "Herald prec": hg["precision"], "Herald cob": hg["cobertura"],
    "Herald nulo p": hn["precision"], "Herald factor": hg["precision"] / hn["precision"],
    "fibracion pares": fi["pares"], "fibracion levantados": fi["levantados"],
    # de la cuenta, no de `tasa`: el JSON la redondea a 4 decimales y 24/6937
    # (0,346 %) se guarda 0,0035, que al imprimirse con un decimal da 0,4
    "fibracion tasa%": 100 * fi["levantados"] / fi["pares"],
    "fibracion nulo%": 100 * fi["nulo_media"],
    "morf de orden": fi["morfismos_de_orden"],
    "cruzan de area": fi["morfismos_que_cruzan"],
    "dentro de area": fi["morfismos_dentro_de_area"],
    "al fundacional": fi["morfismos_al_fundacional"],
    "area equilibrada": em["area_equilibrada"],
    "area nulo": em["nulo_mayoria_equilibrada"],
    "skill area": em["skill_area_equilibrada"],
    "sin skill": em["sin_skill"],
    "skills por consulta": em["skills_por_consulta"],
    "ranker posicion": rk["RANKEADOR"]["posicion_media"],
    "ranker nulo pos": rk["NULO: por frecuencia"]["posicion_media"],
    "ranker fijo pos": rk["fijo (SOLVER_CASCADE)"]["posicion_media"],
    "ranker 1er": rk["RANKEADOR"]["primer_intento"],
    "ranker acc": 100 * tr["accuracy"], "ranker base": 100 * tr["baseline_mayoritaria"],
    "viajes pares": vi["pares"], "viajes con": vi["con_viaje"],
    "viajes tasa%": 100 * vi["tasa"], "viajes nulo%": 100 * vi["nulo_base_directa"],
    # LO QUE SE COMPARA CON EL AZAR desde el 11-12-2026: los pares no mutuos.
    # El nulo bruto es bajo porque al barajar casi todos los pares son mutuos,
    # y la fila de la fibración llegó a dibujarse 3,4x cuando es 0,53x.
    "fibracion nm%": 100 * fi.get("tasa_en_no_mutuos", 0),
    "viajes nm%": 100 * vi.get("tasa_en_no_mutuos", 0),
    # Y EL AZAR, CON 200 BARAJAS desde el 11-12-2026: con las cinco de
    # `viajes.json` y `fibracion_del_grafo.json` la media salía 9,2 % y 4,2 %,
    # y las razones 1,46× y 0,53×; con 200, 7,6 % y 4,3 %, 1,77× y 0,51× (la
    # revisión vio que el 1,46× era cosa de las cinco barajas)
    "fibracion nulo nm%": 100 * nes["fibracion"]["nulo"]["tasa_media"],
    "fibracion ventaja nm": nes["fibracion"]["razon_bruta_media"],
    "viajes nulo nm%": 100 * nes["viajes"]["nulo"]["tasa_media"],
    "viajes ventaja nm": nes["viajes"]["razon_bruta_media"],
    "viajes estratificada": _rango_estratificado(
        "viajes", ("origen", "destino", "origen_destino")),
    "fibracion estratificada": _rango_estratificado("fibracion", ("origen", "destino")),
    "viajes sin las dos": (
        nes["viajes"]["estandarizada"]["destino"]["sin_las_dos_de_mas_viajes"]["observado"],
        nes["viajes"]["estandarizada"]["destino"]["sin_las_dos_de_mas_viajes"]["esperado"]),
    # de los viajes de la base directa, los que la base cerrada da como el
    # `EsCartesiano` de Lean (11-12-2026): el documento decía «los
    # levantamientos que existen» sin decir que solo estos lo son
    "viajes cartesianos": vi.get("cartesianos_en_la_cerrada", 0),
    "estados objetos": es["objetos"], "estados flechas": es["flechas"],
    "estados paralelas": es["paralelas"], "estados ramifican": es["estados_que_ramifican"],
    "estados al terminal": es["flechas_al_terminal"],
}

print("LA VERDAD, DE SU FUENTE")
for k, v in VERDAD.items():
    print("   %-24s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v))

# ── el documento ────────────────────────────────────────────────────────────
#: Por defecto la FUENTE en disco. Pasar otra ruta —la copia que devuelve
#: `Artifact read` de lo publicado— audita lo que ve el lector: el 2026-09-24
#: la fuente decía 1312 tests y lo publicado 1300, y este script daba 57/57.
DOC = sys.argv[1] if len(sys.argv) > 1 else R + "docs/arquitectura_nle.html"
print("\nDOCUMENTO:", DOC)
s = io.open(DOC, encoding="utf-8").read()
svg = " ".join(re.sub(r"<[^>]+>", " ", m.group(0))
               for m in re.finditer(r"<svg[\s\S]*?</svg>", s))
#: las descripciones accesibles de las figuras también son texto publicado, y
#: al quitar etiquetas se perdían: ahí vivían «doscientos treinta» teoremas y
#: una base «poset por construcción» que la prosa ya desmentía
svg += " " + " ".join(re.findall(r'aria-label="([^"]*)"', s))
prosa = re.sub(r"<svg[\s\S]*?</svg>", " ", s)
prosa = re.sub(r"<[^>]+>", " ", prosa)
import html as _html                                         # noqa: E402
#: `&nbsp;` es una ENTIDAD en la fuente, no el caracter: sin decodificarla,
#: \u00ab25&nbsp;s\u00bb no casa con \u00ab25 s\u00bb y la cifra parece ausente estando.
todo = re.sub(r"[\s\u00a0\u202f]+", " ", _html.unescape(prosa + " " + svg))

def hay(*formas):
    return [f for f in formas if f in todo]

print("\nCOMPROBACIONES")


def _c(x, d=1):
    """12.345 -> '12,3': el decimal como lo escribe el documento."""
    return (("%." + str(d) + "f") % x).replace(".", ",")


def _mil(n):
    """1580 -> '1 580'."""
    return "{:,}".format(int(n)).replace(",", " ")


V = VERDAD
# LAS CIFRAS ESTRUCTURALES SALEN DEL GRAFO, NO DE ESTA LISTA. Iban escritas a
# mano —«353 nodos», «DEPENDENCY 688», «73,7 %»— y el 28-09-2026, con el grafo
# ya en 351, el auditor seguia encontrandolas en el documento y daba 62 de 63:
# la cifra coherente con su documento y rancia contra el grafo, que es justo
# la familia que este script existe para cazar.
PARES = [
    ("nodos/objetos", ("%d nodos" % V["nodos"], "%d objetos" % V["nodos"])),
    ("morfismos", ("%s morfismos" % _mil(V["morfismos"]), "%d morfismos" % V["morfismos"])),
    ("DEPENDENCY", ("DEPENDENCY · %d" % V["DEPENDENCY"], "%d dependencias" % V["DEPENDENCY"])),
    ("STUDY", ("STUDY · %d" % V["STUDY"], "%d flechas de estudio" % V["STUDY"])),
    ("TRANSLATION", ("TRANSLATION · %d" % V["TRANSLATION"], "%d traducciones" % V["TRANSLATION"])),
    ("ProofNet precision", ("%s %%" % _c(V["ProofNet precision"]),)),
    ("ProofNet nulo", ("%s %%" % _c(V["ProofNet nulo prec"], 2),)),
    ("ProofNet factor", ("%s×" % _c(V["ProofNet factor"]),)),
    ("DAG tasa", ("%s %%" % _c(V["DAG tasa"]),)),
    ("DAG nulo", ("%s %%" % _c(V["DAG nulo"]),)),
    ("DAG factor", ("%s×" % _c(V["DAG factor"], 2),)),
    ("docstrings factor", ("%s×" % _c(V["docstrings factor"]),)),
    ("Herald factor", ("%s×" % _c(V["Herald factor"]),)),
    # del JSON y no a mano: «38,9 %» siguio aqui diez dias despues de que la
    # medida se quedara vieja, y al volver a medir con la tanda 2 dio 39,1
    ("area equilibrada", ("%s %%" % _c(V["area equilibrada"]),)),
    ("area nulo", ("%s %%" % _c(V["area nulo"]),)),
    ("skill area", ("%s %%" % _c(V["skill area"]),)),
    ("ranker 1,57", ("1,57",)),
    ("ranker nulo 2,44", ("2,44",)),
    ("ranker 0,621", ("0,621",)),
    ("imports 18 de 20", ("18 de 20", "18/20")),
    ("282 de 284", ("282 de 284", "282 de las 284")),
    ("fibracion", ("%s %%" % _c(V["fibracion tasa%"]),)),
    ("fibracion nulo", ("%s %%" % _c(V["fibracion nulo%"]),)),
    ("fibracion pares", ("%d de %d pares" % (V["fibracion levantados"], V["fibracion pares"]),
                         "%d pares" % V["fibracion pares"])),
    ("fibracion no mutuos", ("%s %%" % _c(V["fibracion nm%"]),)),
    ("fibracion nulo no mutuos", ("%s %%" % _c(V["fibracion nulo nm%"]),)),
    ("fibracion razon no mutuos", ("%s×" % _c(V["fibracion ventaja nm"], 2),)),
    ("viajes con", ("%d levantamientos" % V["viajes con"],)),
    ("viajes no mutuos", ("%s %%" % _c(V["viajes nm%"]),)),
    ("viajes nulo no mutuos", ("%s %%" % _c(V["viajes nulo nm%"]),)),
    ("viajes razon no mutuos", ("%s×" % _c(V["viajes ventaja nm"], 2),)),
    # a igualdad de población: la horquilla de las tres tandas, y de dónde
    # sale el exceso de los viajes (las dos áreas de llegada que más reciben)
    ("viajes a igualdad de población", ("entre %s× y %s×" % tuple(
        _c(x, 1) for x in V["viajes estratificada"]),)),
    ("fibracion a igualdad de población", ("entre %s× y %s×" % tuple(
        _c(x, 2) for x in V["fibracion estratificada"]),)),
    ("viajes sin las dos áreas", ("%d contra %s" % (
        V["viajes sin las dos"][0], _c(V["viajes sin las dos"][1], 1)),)),
    ("viajes cartesianos", ("sólo %d son cartesianos" % V["viajes cartesianos"],)),
    ("morf de orden", ("%d morfismos de orden" % V["morf de orden"],)),
    ("cruzan", ("%d de %d" % (V["cruzan de area"], V["morf de orden"]),
                "%d cruzan" % V["cruzan de area"])),
    ("estados 24 752", ("24 752",)),
    ("estados 25 206", ("25 206",)),
    ("16 paralelos", ("16 pares paralelos",)),
    # LOS RECUENTOS POR SORT, que la primera version no miraba y por eso
    # dejo pasar una figura entera contradiciendo al grafo Y a su aria.
    ("CONCEPTO", ("CONCEPTO · %d" % V["CONCEPTO"], "%d conceptos" % V["CONCEPTO"],
                  "%d nodos" % V["CONCEPTO"])),
    ("MODULO", ("MODULO · %d" % V["MODULO"], "%d modulos" % V["MODULO"],
                "%d módulos" % V["MODULO"])),
    ("AREA", ("AREA · %d" % V["AREA"], "%d nodos con sort AREA" % V["AREA"])),
    ("IDENTITY", ("IDENTITY · %d" % V["IDENTITY"], "%d identidades" % V["IDENTITY"])),
    ("ANALOGY", ("ANALOGY · %d" % V["ANALOGY"], "%d analogias" % V["ANALOGY"],
                 "%d analogías" % V["ANALOGY"])),
]
# LAS TACTICAS Y LOS NOMBRES, contados como los cuenta quien los dibuja o los
# ofrece. Iban escritos a mano —«552 entran», «147 lo hacen»— y la tanda 2 del
# 29-09-2026 los dejo en 585 y 152 sin que nada avisara.
from nucleo.graph.interpretacion import (                    # noqa: E402
    nombres_de_trabajo as _ndt, ofrece_nombres as _ofrece)
_tac = {x.id for x in g.skills if meta[x.id].get("category") == "lean-tactics"}
_entran = sum(1 for m in g.morphisms if m.target_id in _tac
              and m.source_id not in _tac and m.morphism_type.name != "IDENTITY")
_salen = sum(1 for m in g.morphisms if m.source_id in _tac
             and m.target_id not in _tac and m.morphism_type.name != "IDENTITY")
_con_nombres = [x.id for x in g.skills
                if (meta[x.id].get("sort") or "CONCEPTO") == "CONCEPTO"
                and any(p.strip() for p in re.split(r"[,+]", _ndt(x.id) or ""))]
#: los que TIENEN nombres pero callan en el prompt (CALLAN_EN_EL_PROMPT): no
#: «lo hacen», aunque el inventario los cuente entre los nodos con nombres
_ofrecen = [x for x in _con_nombres if _ofrece(x)]
PARES += [
    ("tácticas: entran y salen", ("%d aristas y solo emiten %d" % (_entran, _salen),
                                  "%d aristas y sólo emiten %d" % (_entran, _salen),
                                  "%d aristas y emiten %d" % (_entran, _salen))),
    ("conceptos que ofrecen nombres", ("%d lo hacen" % len(_ofrecen),)),
]
# ── EL LAZO POR PASOS (§18): cada cifra, CALCULADA de su JSON ───────────
#: No escritas a mano como las de arriba: si se vuelve a medir, la forma
#: esperada cambia con el fichero y el documento tiene que seguirla.
def _es(x, d=1):
    return (("%." + str(d) + "f") % x).replace(".", ",")

s1, vel, cm, c2 = (J("sesion_contra_fichero.json"), J("velocidad_de_la_sesion.json"),
                   J("coste_de_mathlib.json"), J("cascada_por_estado.json"))
if s1 and vel and cm and c2:
    _fal = [x for x in c2["filas"] if not x["A_cierra"]]
    PARES += [
        ("paso 1 concordancia", ("%d de %d de acuerdo" % (s1["de_acuerdo"], s1["n"]),)),
        ("paso 1 tactica", ("%s – %s" % (_es(vel["tactica_min"], 3), _es(vel["tactica_max"], 3)),)),
        ("paso 1 fichero", (_es(vel["segundos_fichero"]),)),
        ("paso 2 fallos A", ("%s s" % _es(sum(x["A_seg"] for x in _fal), 0),)),
        ("paso 2 fallos B", ("%s s" % _es(sum(x["B_seg_sesion"] + x["B_seg_fichero"] for x in _fal)),)),
        ("paso 2 con cabeceras", ("%s s" % _es(c2["segundos_B_con_cabeceras"], 0),)),
        ("paso 2 perdidos", ("%d · %d · %d" % (c2["perdidos"], c2["ganados"], c2["falsos"]),)),
        ("Mathlib entera", ("%s s entera" % _es(cm["resumen_ancha"]["mediana"], 0),)),
        ("cabecera estrecha", ("%s s estrecha" % _es(cm["resumen_estrecha"]["mediana"], 0),)),
        # la §10 dice las mismas dos cifras con otras palabras: tienen que ser
        # las mismas. Llegaron a no serlo —24 y 11 en una, 25 y 12 en otra—.
        ("§10 estrecha frente a entera", ("compila en %s s frente a los %s s" % (
            _es(cm["resumen_estrecha"]["mediana"], 0),
            _es(cm["resumen_ancha"]["mediana"], 0)),)),
    ]
else:
    print("   FALTA algun JSON del lazo por pasos: no se comprueban sus cifras")

# ── EL CATALOGO DEL DECISOR (§12), contado del decisor ──────────────────────
#: Decia «doce capacidades» con dieciseis en el catalogo: una frase que nadie
#: releia cada vez que entraba una capacidad. Ahora el numero sale de aqui.
from nucleo.decisor import CAPACIDADES as _CAPS, Contexto as _Ctx, decidir as _dec  # noqa: E402
_NUM = {1: "una", 2: "dos", 3: "tres", 4: "cuatro", 5: "cinco", 6: "seis",
        7: "siete", 8: "ocho", 9: "nueve", 10: "diez", 11: "once", 12: "doce",
        13: "trece", 14: "catorce", 15: "quince", 16: "dieciséis",
        17: "diecisiete", 18: "dieciocho", 19: "diecinueve", 20: "veinte",
        21: "veintiuna", 22: "veintidós", 23: "veintitrés", 24: "veinticuatro",
        25: "veinticinco"}
_d = _dec(_Ctx(consulta="x", es_matematica=True))
_s3 = J("lazo_por_pasos.sin_api.json")
if _s3:
    PARES += [
        ("paso 3: A", ("%d de %d" % (_s3["A"], _s3["n"]),)),
        ("paso 3: B", ("%d de %d" % (_s3["B"], _s3["n"]),)),
        ("paso 3: A o B", ("%d de %d" % (_s3["ambas"] + _s3["solo_A"] + _s3["solo_B"], _s3["n"]),)),
        ("paso 3: reparto", ("%d · %d · %d" % (_s3["ambas"], _s3["solo_A"], _s3["solo_B"]),)),
    ]
_rp, _fl = J("recuperacion_por_estado.json"), J("fuentes_del_lazo.json")
if _rp and _fl:
    _m1, _m2, _rs = _rp["medida_1"], _rp["medida_2"], _fl["resumen"]
    _e = lambda x, d=2: (("%." + str(d) + "f") % x).replace(".", ",")
    PARES += [
        ("paso 4: rankeador m1", (_e(_m1["rankeador"]),)),
        ("paso 4: fusión m1", (_e(_m1["fusion"]),)),
        ("paso 4: V frente a R", ("%d frente a %d" % (_m2["V"], _m2["R"]),)),
        ("paso 4: D0+vecinos", ("+%d −%d" % (_rs["D0+D1v"]["gana_a_D0"], _rs["D0+D1v"]["pierde_con_D0"]),)),
        ("paso 4: p vecinos", (_e(_rs["D0+D1v"]["p"], 3),)),
    ]
_ph = J("phi_de_estados.json")
if _ph:
    _t, _lw = _ph["resumen"]["todos"], _ph["resumen"]["lw"]
    PARES += [
        ("paso 5: estados", ("Sobre %d estados raíz" % _t["n"],)),
        ("paso 5: sin portadores", ("empatan: %d contra %d" % (_t["especificas"], _t["texto"]),)),
        ("paso 5: sólo portador", ("%d de los %d estados" % (_lw["constantes"] - _lw["especificas"], _lw["n"]),)),
    ]
PARES += [
    ("catalogo: total", ("El catálogo tiene %s capacidades" % _NUM.get(len(_CAPS), len(_CAPS)),)),
    ("catalogo: corren", ("con Lean disponible corren %s" % _NUM.get(len(_d.activas), len(_d.activas)),)),
]

# ── EL CORPUS LEAN, EL DAG Y EL GRAFO, contados en su fuente ────────────────
#: Decía «387 teoremas en 22 archivos» con 405 en 23: el corpus creció
#: (FlechasComoObjetos.lean, 2026-09-12) y la cifra estaba escrita a mano.
#: La app tambien la escribia a mano —«387 teoremas»— hasta el 18-10-2026.
#: Ahora las dos leen la misma cuenta.
import glob as _glob                                          # noqa: E402
import networkx as _nx                                        # noqa: E402
from nucleo.cifras import contar_teoremas as _teoremas        # noqa: E402


#: sin `Pilotos/`, como `corpus_lean`: `lake build` no lo compila (30-10-2026)
_lean = sorted(f for f in _glob.glob(R + "MetamathProver/**/*.lean", recursive=True)
               if "Pilotos" not in f.replace("\\", "/").split("/"))
_cf = [f for f in _lean if "CategoryFoundations" in f]
_nt = sum(_teoremas(f) for f in _lean)
_ncf = sum(_teoremas(f) for f in _cf)
#: Sólo se CUENTAN las aristas del .dot, sin orientarlas; aun así, que conste:
#: `lake exe graph` las escribe `importado -> importador`, al revés de una
#: dependencia `prerrequisito -> dependiente` leída como «A necesita a B».
try:
    _dag = io.open(R + "data/mathlib_imports.dot", encoding="utf-8").read().count("->")
except OSError:
    _dag = None
_cur = sum(1 for x in g.skills if (x.metadata or {}).get("interpretado") is None)
_G = _nx.DiGraph()
_G.add_edges_from((m.source_id, m.target_id) for m in g.morphisms
                  if m.morphism_type.name != "IDENTITY")
_logica = len(_nx.descendants(_G, "fol-deduction"))
_Gd = _nx.DiGraph()
_Gd.add_edges_from((m.source_id, m.target_id) for m in g.morphisms
                   if m.morphism_type.name == "DEPENDENCY")
_aciclico = _nx.is_directed_acyclic_graph(_Gd)
print("   corpus Lean: %d teoremas en %d ficheros (%d en %d de CategoryFoundations)"
      % (_nt, len(_lean), _ncf, len(_cf)))
print("   DAG de imports: %s aristas · curados: %d · la lógica alcanza %d · "
      "dependencias acíclicas: %s" % (_dag, _cur, _logica, _aciclico))
PARES += [
    ("Lean: teoremas", ("%d teoremas" % _nt,)),
    ("Lean: ficheros", ("en %d archivos" % len(_lean),)),
    ("Lean: CategoryFoundations", ("%d ARCHIVOS · %d TEOREMAS" % (len(_cf), _ncf),)),
    ("curados", ("(%d)" % _cur, "%d curados" % _cur)),
    ("la lógica alcanza", ("%d de %d" % (_logica, VERDAD["nodos"]),)),
]
if _dag:
    PARES.append(("DAG de imports", ("%s aristas" % "{:,}".format(_dag).replace(",", " "),)))
if not _aciclico:
    print("   OJO: el grafo tiene ciclos de dependencia y el documento dice que no")

mal = []
for et, formas in PARES:
    if not hay(*formas):
        mal.append(et)
        print("   FALTA   %-22s (buscaba %s)" % (et, " | ".join(formas)))
print("   %d de %d presentes" % (len(PARES) - len(mal), len(PARES)))

suma = (VERDAD["DEPENDENCY"] + VERDAD["STUDY"] + VERDAD["TRANSLATION"] + VERDAD["ANALOGY"]
        + VERDAD["IDENTITY"])
sumas = VERDAD["CONCEPTO"] + VERDAD["MODULO"] + VERDAD["AREA"] + 9 + 6
print("\nLAS DOS SUMAS")
print("   %d+%d+%d+%d+%d = %d morfismos  %s" % (VERDAD["DEPENDENCY"], VERDAD["STUDY"],
      VERDAD["TRANSLATION"], VERDAD["ANALOGY"], VERDAD["IDENTITY"], suma,
      "OK" if suma == VERDAD["morfismos"] else "NO CUADRA"))
print("   %d+%d+%d+9+6 = %d nodos  %s" % (VERDAD["CONCEPTO"], VERDAD["MODULO"],
      VERDAD["AREA"], sumas, "OK" if sumas == VERDAD["nodos"] else "NO CUADRA"))

print("\nCIFRAS SOSPECHOSAS QUE SIGUEN EN EL TEXTO")
VIEJAS = ["58,7 %", "61,2 %", "14 de 20", "18 frente a 14",
          # «40,9 %» y «38,9 %» eran el reconocedor de área del grafo; desde el
          # 04-10-2026 son también la puerta de grano, así que se veta el
          # contexto viejo, no el número (09-10-2026)
          "frente al 40,9 % del grafo", "40,9 % vs 33,3 %",
          "frente al 38,9 % del grafo", "38,9 % vs 33,3 %",
          "exactitud equilibrada 38,9 %", "30,4 % | 38,9 %",
          # «687» era el recuento de dependencias de una etiqueta (5dac3d2); a
          # secas saltaba con «1 687 morfismos» (04-10-2026)
          "352 nodos", "1 578", "1 585", "1 349", "1 356", "687 dependencias",
          "DEPENDENCY · 687", "535",
          "24 750", "341 pares", "25 214", "1219 tests", "1238 tests",
          "1244 tests", "62 suites", "19,0×", "8,8×", "2,28×",
          # «15,7×» era el factor del vocabulario contra ProofNet; desde el
          # 02-10-2026 es también el de la puerta de la verdad, así que se
          # veta el contexto viejo, no el número
          "15,7× · aporta", "15,7× sobre el azar", "vocabulario, 15,7×",
          "0,598", "453 aristas", "3 de 860", "860 pares", "72,2 %", "30,7 %",
          "151 aristas", "109 confirmadas", "1 085 tests", "1089 tests",
          # la cifra de import Mathlib que no tenia procedencia: el documento
          # la CITA para desmentirla, asi que se veta la frase, no el numero
          "entero tarda 742", "742 s — más que", "1284 tests", "64 suites",
          # la revisión del 2026-09-24: cifras que convivían con la buena en
          # OTRA figura del mismo documento, así que buscar la buena no las veía
          "23 capacidades", "veintitrés capacidades", "387 teoremas",
          "22 archivos", "14 ARCHIVOS", "210 TEOREMAS", "doscientos treinta",
          "poset por construcción", "(173)", "173 curados", "158 · sort",
          "159 conceptos", "134 ciclos, todos entre", "21 378", "75,4 %",
          "13,2 % precisión", "21,0 del léxico", "catorce veces", "1,76×",
          "+25,4", "7,00 conceptos", "278 de 320", "1300 tests", "66 suites",
          "68 suites",  # «1373 tests» SALIO de la lista el 03-10-2026: volvio a ser la cifra buena
          # el grafo antes del 28-09-2026: dos nodos generados retirados y dos
          # flechas corregidas, una de ellas la que daba el orden 3
          "353 nodos", "353 objetos", "1 586", "1586 morfismos",
          "DEPENDENCY · 688", "688 morfismos de orden", "105 de 688",
          "MODULO · 125", "IDENTITY · 353", "353 identidades", "352 de 353",
          "73,7 %", "31,3 %", "2,35×", "112 confirmadas", "10 de 6753",
          "6753 pares", "95 de 447", "346 existen", "19,2×",
          "orden 3 del sistema",
          # el grafo antes de la curación del 29-10-2026 (y el emparejador
          # antes del 28-10): el vocabulario contra ProofNet, la puerta de la
          # verdad, Mathlib entero y el área del primer concepto. Los
          # documentos citan algunas como «antes», así que se veta el
          # contexto, no el número
          "16,5× · aporta", "16,5× sobre el azar", "vocabulario, 16,5×",
          "+5,8 · por encima del azar", "31,4×", "31,4 veces", "1,17×",
          "19,8×", "76 verdaderas", "verdaderas 76", "9,4× · aporta",
          "11,0 % precisión",
          # el grafo antes de la tanda 2 (29-09-2026), 351 nodos. «462
          # relaciones» SALIO de esta lista: la clausura de la base volvio a
          # dar 462 con la tanda, y la cifra vetada paso a ser la buena
          "351 nodos", "351 objetos", "1 580", "1580 morfismos",
          "DEPENDENCY · 684", "684 morfismos de orden", "105 de 684",
          "TRANSLATION · 538", "538 traducciones", "IDENTITY · 351",
          "351 identidades", "350 de 351", "CONCEPTO · 189", "189 conceptos",
          "189 nodos", "(206)", "206 curados", "206 a mano", "74,3 %", "30,6 %",
          "2,43×", "113 confirmadas", "24 de 6390", "6390 pares",
          "440 de las 506", "552 aristas", "147 lo hacen", "4 639",
          # el emparejamiento medido con un grafo de hace diez dias
          "7,03 conceptos",
          # docstrings y Herald sobre el grafo de 351 nodos («19,1×» SALIÓ de
          # la lista el 30-10-2026: con el grafo curado docstrings vuelve a dar
          # 19,1× y la cifra vetada pasó a ser la buena)
          "10,6 % precisión", "9,0× · aporta",
          # la verdad antes del 02-10-2026: la regla de anclas compartidas
          # juzga 23 pares más, y el teorema pasó su puerta contra un nulo nuevo
          "38,5 %", "17,4×", "60 de 156", "156 pares", "60 verdaderas",
          "55,1 %", "40,4 %", "10,8×", "no pasa · explica", "29 por 27 aristas",
          # el grafo antes de separar las lecturas (02-10-2026): 88 dependencias
          # pasaron a STUDY y volvió una flecha de enseñanza
          "DEPENDENCY · 712", "712 dependencias", "1 652", "1652 morfismos",
          "34,6 %", "62 de 179", "179 dependencias", "15,7× · discrimina",
          "36,9 %", "9,9×", "48,0 %", "13,0×", "7 de 32", "2 de los 32",
          "29 por 32 aristas", "420 teoremas",
          # la fila curada contra el DAG antes de que volviera la de enseñanza
          # («2,09×» SALIÓ de la lista el 03-10-2026: volvió a ser la buena)
          "76,6 %", "128/167", "167 aristas",
          # antes de las dos aristas que faltaban (03-10-2026):
          # abelian-groups -> ring-theory y commutative-algebra -> field-theory
          "DEPENDENCY · 624", "624 dependencias", "1 653", "1653 morfismos",
          "62 de 180", "34,4 %", "15,6× · discrimina", "2,08×", "76,2 %",
          "128/168", "168 aristas", "29 · 11 · 8", "115 de 712",
          "36,7 %", "9,8× · certifica", "47,8 %", "12,9× · certifica",
          "418 se quedan dentro",
          # antes de la tanda 3 (03-10-2026): la jerarquía algebraica de Mathlib
          "362 nodos", "362 objetos", "1 655 morfismos", "1655 morfismos",
          "DEPENDENCY · 626", "626 dependencias", "STUDY · 89", "89 flechas de estudio",
          "TRANSLATION · 571", "571 traducciones", "IDENTITY · 362", "362 identidades",
          "CONCEPTO · 200", "585 aristas", "1 391 tests", "1391 tests", "75 suites",
          "450 teoremas", "250 TEOREMAS", "6937", "115 de 714", "64 verdaderas",
          "64 de 182", "182 flechas", "15,9× · discrimina", "10,0× · certifica",
          "13,1× · certifica", "62 de las 70", "361 de 362",
          # antes del triángulo (03-10-2026)
          "1402 tests", "1 402 tests", "76 suites", "458 teoremas", "trece mediciones",
          "1 679 flechas", "200 nodos CONCEPTO", "otros 6 los tienen",
          "Los 200 conceptos curados",
          # antes de las cuatro decisiones del 04-10-2026
          "366 nodos", "366 objetos", "1 679 morfismos", "1679 morfismos",
          "1 313 flechas", "IDENTITY · 366", "366 identidades", "STUDY · 90",
          "90 flechas de estudio", "MODULO · 123", "123 módulos", "715 flechas",
          "25 de 7013", "7013 pares", "116 de 722", "76,5 %", "2,09×",
          "1406 tests", "1 406 tests", "75 verdaderas", "31,0×", "365 de 366",
          "166 levantamientos", "1,45× sobre", "no las ve como prerrequisito",
          "lo decide quien cura el grafo", "lo decide el curador",
          # lo que destapó releerlo todo para la tesis (09-10-2026): cifras que
          # ya estaban rancias antes del 04-10, o que las cuatro decisiones
          # movieron y la primera pasada no vio
          "6 937 pares", "32 · 15", "32 en el orden de estudio",
          "da 3,9 %", "169 nombres", "inyecta 169", "con 2,35 veces",
          "fibración del grafo con 0,04", "229 identificadores", "LOS 229",
          "202 · tipos", "aportan alguno 152", "plazas ocupadas 252",
          "entre áreas 63", "nivel 2 165", "area-algebra 36",
          "area-categorytheory 20",
          # y las que el corte a 60 líneas del listado de diferencias del 04-10
          # escondió: la puerta de grano y teorema, el desenlace del supergrafo
          "15,1× · certifica", "17,5× · certifica", "15,1 y 17,5", "75 de 203",
          "pendientes de curación", "En 94 conceptos", "mediana de 566,5",
          "312 343", "tiene 29:", "123 + 22 de área", "200 · sort CONCEPTO",
          "123 · sort MODULO", "Grafo-362", "4 751 palabras", "1312 tests",
          "123 nodos generados",
          # la base de áreas, remedida el 09-10-2026: su fichero era del 30-09
          # y no llevaba huella, así que nadie vio que el grafo había cambiado
          "entre áreas 73", "73 relaciones directas", "Al cerrar, 73 relaciones",
          "OrderTheory quedan fuera", "clausura 96 %", "+30 aristas cruzadas",
          "229 nombres de Mathlib", "en detalle · 21-09-2026", "41 935",
          "catorce mediciones sobre", "§18 de Metamatemático",
          "Las 567 flechas", "22 construcciones nombradas",
          "cinco traducciones llevan", "dieciséis mediciones sobre",
          # antes del entorno del alumno (10-10-2026), que trajo su suite;
          # «77 suites» volvio a ser la cifra al quitar los co-reguladores
          "1407 tests", "1 407 tests",
          # el mapa del entorno daba una cifra redonda que nada medía; el
          # índice tiene la suya, y la página la lee de los datos
          "200 000 declaraciones", "200 mil declaraciones", "nueve preguntas reales",
          # antes del test de orden determinista del grafo (10-10-2026)
          "1412 tests", "1 412 tests",
          # la emergencia mal nombrada (15-10-2026): un orden 2, un colímite,
          # un enlace complejo o un patrón nuevo no son emergencia de Ehresmann
          "competencia emergente", "Competencia emergente", "emergent competence",
          "Un emergente nuevo", "L4 — Emergencia", "L4 EMERGENCIA", "L4 emergencia",
          "capa de emergencia", "maquinaria de emergencia",
          "(evidencia, emergencia)", "pares que emergen",
          # antes de los tests de enlaces complejos y de la complexificacion
          # sin ciclos (15-10-2026)
          "1413 tests", "1 413 tests",
          # antes de ConstruccionesNombradas.lean (14-10-2026); la nota
          # fechada del diagnostico conserva su «459 teoremas en 34 archivos.»
          "459 teoremas Lean", "en 34 archivos,", "18 ARCHIVOS · 251",
          # antes de los tests del teorema espectral (15-10-2026)
          "1418 tests", "1 418 tests",
          # antes de la guardia de las cifras de la app (18-10-2026)
          "1433 tests", "1 433 tests",
          # antes de los tests de la reparacion que avanza (Lagrange, 18-10-2026)
          "1436 tests", "1 436 tests",
          # antes de los tests del teorema espectral con su nombre (18-10-2026)
          "1447 tests", "1 447 tests",
          # antes de los tests de los apellidos del traductor (18-10-2026)
          "1452 tests", "1 452 tests",
          # antes de quitar los co-reguladores (22-10-2026); su nombre no
          # entra: las paginas con parte historica cuentan que se quitaron
          "1469 tests", "1 469 tests", "461 teoremas",
          "19 ARCHIVOS · 253", "siembra al arrancar",
          "Los co-reguladores deciden",
          # antes del test de que a Lean llega el codigo del alumno (22-10-2026)
          "1450 tests", "1 450 tests",
          # antes de los tests de la cabecera y de la revision que repara
          # imports (22-10-2026); «78 suites» vuelve a ser la cifra
          "1451 tests", "1 451 tests", "77 suites",
          # antes del control del criterio de la reparacion (22-10-2026)
          "1461 tests", "1 461 tests",
          # antes de los mapas curados de Mathlib (23-10-2026): catorce
          # capacidades en el decisor, y la suite de los mapas
          "1462 tests", "1 462 tests", "78 suites",
          "con trece capacidades", "el decisor · 13 capacidades",
          "13 capacidades en el decisor", "Un catálogo de trece capacidades",
          "corren siete de las trece", "101 mediciones guardadas",
          # antes de los campos, ℂ y la norma en la reparacion de imports
          # (teorema espectral, 23-10-2026)
          "1475 tests", "1 475 tests", "1 475 tests", "79 suites",
          # antes de la teoría de cada concepto (23-10-2026)
          "1494 tests", "1 494 tests", "1 494 tests", "80 suites", "en 35 archivos,",
          # antes de la campaña con Haiku y del carcaj en Cat (25-10-2026). La
          # forma con espacio de 1508 NO va: la nota fechada del diagnóstico
          # describe fa99273 con «1 508 tests», y es verdad de ese commit
          "1508 tests", "81 suites", "1515 tests", "1 515 tests", "82 suites",
          "429 teoremas Lean", "19 ARCHIVOS · 221",
          # antes del censo de la transición (26-10-2026)
          "1530 tests", "1 530 tests", "83 suites",
          # antes del banco de la transición (26-10-2026)
          "1545 tests", "1 545 tests",
          # antes de la tanda del banco (26-10-2026)
          "1548 tests", "1 548 tests", "1555 tests", "1 555 tests", "1556 tests", "1 556 tests",
          "1557 tests", "1 557 tests",
          "1559 tests", "1 559 tests",
          "1560 tests", "1 560 tests",
          "1561 tests", "1 561 tests",
          "1563 tests", "1 563 tests",
          "1569 tests", "1 569 tests",
          "1582 tests", "1 582 tests",
          "1583 tests", "1 583 tests",
          "1587 tests", "1 587 tests",
          # el «triplica» del 10-09-2026, medido contra un suelo que solo
          # compilaba con la cabecera estrecha; desde el 30-10-2026 manda la
          # comparación simétrica de 392 consultas. Los documentos lo citan en
          # minúscula y entre comillas para decir por qué no vale: se veta la
          # frase que lo afirma, no la cita
          "El aparato triplica al modelo", "4 de 20 · 20 %", "12 de 20 · 60 %",
          "no se ve a n=20", "dieciséis veces y media",
          # el lazo antes de la curación del 29-10-2026 (78 + 3 + 26 = 107)
          "certifica hoy 106 flechas",
          # las razones brutas del 11-12-2026, que mezclaban pares mutuos (el
          # azar los tiene a montones), y los viajes con el orden de todas las
          # flechas: nunca llegaron a un commit, pero se escribieron ese día
          "163 levantamientos", "1,49×", "4,28×", "3,4×",
          # el azar de los viajes y la fibración con CINCO barajas, leído como
          # si bastara (11-12-2026): la media era 9,2 % y 4,2 %; con 200, 7,6 %
          # y 4,3 %. Se veta el contexto: la frase histórica «con cinco
          # barajas salía 1,46×» se queda
          "13,4 % frente a 9,2 %", "contra 9,2 % del azar", "2,2 % vs 4,2 %",
          "azar: 4,2 %", "con 0,53 en los pares", "1,46× el azar",
          "una ventaja no establecida", "no se distinguen del azar"]
enc = [v for v in VIEJAS if v in todo]
print("  ", enc or "ninguna")

# el número de capacidades del decisor sólo puede ser uno
_otras = sorted({int(x) for x in re.findall(r"\b(\d+) capacidades", todo)} - {len(_CAPS)})
if _otras:
    print("   OJO: el documento da otro número de capacidades:", _otras,
          "— el catálogo tiene", len(_CAPS))

# tests y suites, contados de verdad
try:
    out = subprocess.run([sys.executable, "-m", "pytest", "-o", "addopts=",
                          "--collect-only", "-q"], cwd=R, capture_output=True,
                         text=True, timeout=600).stdout
    m = re.search(r"(\d+) tests? collected", out)
    ntest = int(m.group(1)) if m else None
    import glob as _g
    nsuite = len(_g.glob(R + "tests/test_*.py"))
    print("\nRECUENTOS REALES: %s tests · %d ficheros de test" % (ntest, nsuite))
    for f in ("%d tests" % ntest, "%s tests" % ("%d" % ntest), "%d suites" % nsuite):
        print("   '%s' en el documento: %s" % (f, f in todo))
except Exception as e:
    print("no se pudo contar:", e)
