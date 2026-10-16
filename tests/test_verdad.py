# -*- coding: utf-8 -*-
"""La verdad del grafo la decide Lean; estos tests vigilan que siga así.

`scripts/verdad_en_lean.py` pregunta a Lean, flecha por flecha, si el modelo
dice la verdad: cada concepto denotado por constantes, cada dependencia como
«alguna constante de b extiende o usa a alguna de a», cada arista de un área
como «el concepto se declara en un módulo del área». Lo que Lean da por
verdadero queda en `MetamathProver/Verdad/Certificados.lean`, que `lake build`
vuelve a decidir en cada compilación.

Aquí no corre Lean —tarda minutos—. Se comprueba lo que se puede sin él: que el
informe describe el grafo de hoy, que la relación discriminó contra su nulo
(la puerta, escrita antes de medir), y que los certificados son exactamente
las flechas que Lean dio por verdaderas: ni una de más, ni una de menos, ni una
que el grafo no tenga.
"""
import io
import json
import os
import re

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INFORME = os.path.join(RAIZ, "data", "verdad.json")
CERT = os.path.join(RAIZ, "MetamathProver", "Verdad", "Certificados.lean")


def _informe():
    if not os.path.exists(INFORME):
        pytest.skip("falta la medicion; correr scripts/verdad_en_lean.py")
    return json.load(io.open(INFORME, encoding="utf-8"))


def _grafo():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    return n._graph


def test_el_informe_describe_el_grafo_de_hoy():
    from nucleo.graph.huella import desajuste, huella
    d = desajuste(_informe().get("grafo"), huella(_grafo()))
    assert not d, "data/verdad.json es de otro grafo (%s): volver a correr el script" % d


def test_la_relacion_discrimina_contra_su_nulo():
    """LA PUERTA. Si los pares que el grafo no une salen «verdaderos» casi tan a
    menudo como sus flechas, la relación mide que los nombres viven en la misma
    biblioteca, no que uno necesite al otro, y certificar con ella no dice nada."""
    p = _informe()["puerta"]
    assert p["tasa_nulo"] <= p["nulo_maximo"], (
        "el nulo sale verdadero el %.1f %% de las veces" % (100 * p["tasa_nulo"]))
    assert p["tasa_flechas"] >= p["factor_minimo"] * p["tasa_nulo"], (
        "las flechas (%.1f %%) no superan %s veces al nulo (%.1f %%)"
        % (100 * p["tasa_flechas"], p["factor_minimo"], 100 * p["tasa_nulo"]))
    assert p["pasa"]


def _certificados():
    if not os.path.exists(CERT):
        pytest.skip("aun no hay certificados")
    t = io.open(CERT, encoding="utf-8").read()
    afirma = set(re.findall(r'^afirma "([^"]+)" "([^"]+)"$', t, re.M))
    pertenece = set(re.findall(r'^pertenece "([^"]+)" "([^"]+)"$', t, re.M))
    return afirma, pertenece


def _granos_certificados():
    t = io.open(CERT, encoding="utf-8").read()
    return set(re.findall(r'^afirma_grano "([^"]+)" "([^"]+)"$', t, re.M))


def test_los_certificados_son_exactamente_las_verdaderas():
    inf = _informe()
    afirma, pertenece = _certificados()
    verdaderas = {(f["de"], f["a"]) for f in inf["flechas"] if f["veredicto"] == "verdadera"}
    assert afirma == verdaderas, (
        "certificados que Lean no dio por verdaderos: %s · verdaderas sin certificado: %s"
        % (sorted(afirma - verdaderas)[:5], sorted(verdaderas - afirma)[:5]))
    pert = {(f["de"], f["a"]) for f in inf["flechas"]
            if f.get("pertenencia", {}).get("veredicto") == "verdadera"}
    assert pertenece == pert


def test_el_grano_se_certifica_solo_si_paso_su_puerta():
    """`afirma_grano` es una verdad más débil que `afirma`: va con su nombre y
    solo para las dependencias cuya marca es de grano con la variante que pasó
    la puerta. Ni una de más, ni una de menos."""
    inf = _informe()
    if "no_confirmadas" not in inf:
        pytest.skip("informe anterior a la clasificación")
    _certificados()
    esperadas = {(f["de"], f["a"]) for f in inf["flechas"]
                 if f["grupo"] == "dependencia a mano"
                 and f.get("no_confirmada", {}).get("clase") == "grano"
                 and f["no_confirmada"].get("discrimina")}
    assert _granos_certificados() == esperadas
    if esperadas:
        var = inf["no_confirmadas"]["elegida"]["grano"]
        assert var and inf["no_confirmadas"]["puertas"][var]["pasa"]


def test_ningun_certificado_habla_de_una_arista_que_no_existe():
    afirma, pertenece = _certificados()
    granos = _granos_certificados()
    aristas = {(m.source_id, m.target_id) for m in _grafo().morphisms
               if m.morphism_type.name != "IDENTITY"}
    todos = afirma | pertenece | granos
    assert not todos - aristas, sorted(todos - aristas)[:5]


def test_la_compilacion_por_defecto_decide_los_certificados():
    """Si los certificados no están en la raíz de la biblioteca, `lake build`
    no los decide, y una flecha que dejara de ser verdad no rompería nada."""
    if not os.path.exists(CERT):
        pytest.skip("aun no hay certificados")
    raiz = io.open(os.path.join(RAIZ, "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.Verdad.Certificados" in raiz


def test_el_readme_dice_lo_que_lean_decidio():
    """Las cifras de la sección «La verdad del grafo, decidida por Lean» salen
    de `data/verdad.json`: si se vuelve a correr y cambian, el README tiene
    que cambiar con ellas —la cifra coherente con su párrafo y rancia contra
    su fuente es la que ya se ha colado dos veces—."""
    inf = _informe()
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    r = inf["resumen"]["dependencia a mano"]
    m = re.search(r"^flechas a mano\s+(\d+) pares", t, re.M)
    assert m and int(m.group(1)) == sum(r.values())
    # desde el 02-10-2026, por lectura: la de Lean y el orden de estudio
    le = inf["lecturas"]
    for etiqueta, lectura, clave in (
            ("verdaderas", "lean", "verdadera"), ("de grano", "lean", "grano"),
            ("de teorema", "lean", "teorema"), ("al revés", "lean", "al revés"),
            ("misma denotación", "lean", "misma denotación"),
            ("sin denotación", "lean", "sin denotación"),
            ("navegación", "estudio", "navegación"),
            ("narrativa conjuntista", "estudio", "narrativa"),
            ("enseñanza contra Lean", "estudio", "al revés")):
        m = re.search(r"^    " + etiqueta + r"\s+(\d+)", t, re.M)
        assert m, "el README no da la cifra de «%s»" % etiqueta
        assert int(m.group(1)) == le[lectura].get(clave, 0), (
            "README: %s %s; Lean dijo %d" % (etiqueta, m.group(1), le[lectura].get(clave, 0)))
    cs = inf["colimites_sobre_verdad"]
    m = re.search(r"de los (\d+) colímites que el grafo registra, sólo\s+(\d+) lo siguen", t)
    assert m and (int(m.group(1)), int(m.group(2))) == (cs["registrados"], cs["siguen"])
    f = ("%.1f" % inf["puerta"]["factor"]).replace(".", ",")
    assert re.search(r"factor\s+" + re.escape(f), t), "el README no da el factor %s" % f


# ── lo que Lean no confirma, clasificado ────────────────────────────────────
def test_cada_sin_relacion_lleva_su_clase():
    """Una «sin relación» sin clase es exactamente lo que no decía por qué. Cada
    una tiene que salir como grano, teorema o navegación, y las de grano y
    teorema, con su testigo."""
    inf = _informe()
    if "no_confirmadas" not in inf:
        pytest.skip("informe anterior a la clasificación")
    for f in inf["flechas"]:
        if f["veredicto"] not in ("sin relación", "al revés"):
            continue
        nc = f.get("no_confirmada")
        assert nc, "%s → %s no tiene clase" % (f["de"], f["a"])
        esperado = "al revés" if f["veredicto"] == "al revés" else None
        assert nc["clase"] in (("al revés",) if esperado else
                               ("grano", "teorema", "narrativa", "navegación"))
        if nc["clase"] in ("grano", "teorema"):
            assert nc.get("testigo"), "%s → %s es %s sin testigo" % (f["de"], f["a"], nc["clase"])
        if nc["clase"] == "narrativa":
            # la narrativa conjuntista sale de su suelo, y de ningún otro sitio
            from scripts.verdad_en_lean import NARRATIVA_CONJUNTISTA
            assert f["de"] in NARRATIVA_CONJUNTISTA, f["de"]


def test_en_el_orden_de_lean_no_queda_navegacion():
    """Una dependencia que Lean juzga y no ve —ni verdadera, ni de grano, ni de
    teorema— es navegación, y la navegación es `STUDY` desde el 02-10-2026.

    La tanda 3, al anclar conceptos que no denotaban nada, destapó siete
    (`model-theory → compactness-theorem`, `divisibility-gcd →
    prime-factorization`…), y el 04-10-2026 pasaron a estudio: dos son
    prerrequisitos a tres pasos y cinco no tienen relación ni a cuatro. Si una
    curación futura destapa otra, este test obliga a decidirla en vez de dejar
    en el orden de Lean una flecha que Lean no sostiene."""
    inf = _informe()
    if "no_confirmadas" not in inf:
        pytest.skip("informe anterior a la clasificación")
    nav = [(f["de"], f["a"]) for f in inf["flechas"]
           if f.get("lectura") == "lean"
           and (f.get("no_confirmada") or {}).get("clase") == "navegación"]
    assert not nav, "dependencias que Lean no sostiene, sin decidir: %s" % nav


def test_una_marca_que_no_pasa_su_puerta_lo_dice():
    """Si la relación de una familia no discrimina contra el nulo, su marca
    explica pero no certifica, y tiene que llevarlo escrito: una marca que
    parece certificado y no lo es es la cifra que promete de más."""
    inf = _informe()
    if "no_confirmadas" not in inf:
        pytest.skip("informe anterior a la clasificación")
    nc = inf["no_confirmadas"]
    for fam, var in nc["marca_con"].items():
        # o marca con la variante elegida, que pasó; o no pasó ninguna y marca
        # con una que no pasa
        if nc["elegida"][fam] is not None:
            assert var == nc["elegida"][fam] and nc["puertas"][var]["pasa"]
        else:
            assert not nc["puertas"][var]["pasa"]
        for f in inf["flechas"]:
            m = f.get("no_confirmada", {})
            if m.get("clase") == fam:
                assert m.get("discrimina") == (nc["elegida"][fam] is not None)


def test_las_aristas_que_tumban_colimites_son_del_orden_y_no_confirmadas():
    """Las aristas que tumban colímites tienen que ser dependencias del orden
    de los colímites —no traducciones ni analogías: la primera cuenta las metió
    y dio 31 en vez de 27— y tienen que ser de las que Lean juzgó y no
    confirmó."""
    inf = _informe()
    cs = inf["colimites_sobre_verdad"]
    if "aristas_que_los_sostienen" not in cs:
        pytest.skip("informe anterior a la clasificación")
    from nucleo.graph.category import SkillCategory
    orden = {(m.source_id, m.target_id) for m in _grafo().morphisms
             if m.morphism_type in SkillCategory.ORDER_MORPHISMS}
    for a in cs["aristas_que_los_sostienen"]:
        assert (a["de"], a["a"]) in orden, "%s → %s no es del orden" % (a["de"], a["a"])
        assert a["veredicto"] in ("sin relación", "al revés")
        assert a["colimites"]


def test_el_readme_marca_las_aristas_que_tumban_los_colimites():
    """La tabla del README es la de `data/verdad.json`, fila a fila: misma
    arista, misma clase, mismo número de colímites."""
    inf = _informe()
    cs = inf["colimites_sobre_verdad"]
    if "aristas_que_los_sostienen" not in cs:
        pytest.skip("informe anterior a la clasificación")
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    filas = re.findall(r"^\| `([^`]+) → ([^`]+)` \| (grano|teorema|narrativa|navegación|al revés)"
                       r" \| (?:sí|no) \| (\d+) \|", t, re.M)
    del_readme = {(a, b): (c, int(k)) for a, b, c, k in filas}
    de_lean = {(a["de"], a["a"]): (a["clase"], len(a["colimites"]))
               for a in cs["aristas_que_los_sostienen"]}
    assert del_readme == de_lean, (
        "README y verdad.json no coinciden: sobran %s · faltan %s"
        % (sorted(set(del_readme) - set(de_lean))[:3], sorted(set(de_lean) - set(del_readme))[:3]))
    m = re.search(r"caen por (\d+) aristas\*\*", t)
    assert m and int(m.group(1)) == len(de_lean)


# ── la narrativa conjuntista y la forma sobre la verdad ─────────────────────
NARRATIVA = os.path.join(RAIZ, "data", "narrativa.json")
FORMA = os.path.join(RAIZ, "data", "forma_sobre_verdad.json")


def test_la_narrativa_entra_en_la_compilacion_por_defecto():
    """Si `Narrativa.lean` no cuelga de la raíz, `lake build` no comprueba los
    hechos de la narrativa conjuntista y uno que dejara de valer no rompería
    nada."""
    raiz = io.open(os.path.join(RAIZ, "MetamathProver.lean"), encoding="utf-8").read()
    assert "import MetamathProver.Verdad.Narrativa" in raiz


def test_la_frontera_del_tercero_excluido_es_la_que_se_ensena():
    """Lo que se le muestra al estudiante: la intersección con el complemento
    es intuicionista y la unión con el complemento necesita el tercero
    excluido. Si una Mathlib nueva o una prueba nueva cambiara eso, el texto
    que lo enseña estaría mintiendo."""
    if not os.path.exists(NARRATIVA):
        pytest.skip("correr scripts/narrativa_en_lean.py")
    h = {x["teorema"]: x for x in json.load(io.open(NARRATIVA, encoding="utf-8"))["hechos"]}
    assert h["inter_compl_vacio"]["clasico"] is False
    assert h["union_compl_universo"]["clasico"] is True
    assert "Classical.choice" in h["union_compl_universo"]["axiomas"]
    fuente = io.open(os.path.join(RAIZ, "MetamathProver", "Verdad", "Narrativa.lean"),
                     encoding="utf-8").read()
    for n in h:
        assert re.search(r"theorem\s+%s\b" % re.escape(n), fuente), n


def test_el_readme_ensena_la_narrativa_de_lean():
    """La tabla de la narrativa en el README es la de `data/narrativa.json`:
    cada teorema con su marca de tercero excluido."""
    if not os.path.exists(NARRATIVA):
        pytest.skip("correr scripts/narrativa_en_lean.py")
    h = json.load(io.open(NARRATIVA, encoding="utf-8"))["hechos"]
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    for x in h:
        m = re.search(r"\| `%s` \| (\*\*sí\*\*|no) \|" % re.escape(x["teorema"]), t)
        assert m, "el README no enseña %s" % x["teorema"]
        assert (m.group(1) == "**sí**") == x["clasico"], x["teorema"]


def test_el_kernel_confirma_lo_que_el_readme_dice_de_la_forma():
    if not os.path.exists(FORMA):
        pytest.skip("correr scripts/forma_sobre_verdad.py")
    f = json.load(io.open(FORMA, encoding="utf-8"))
    from nucleo.graph.huella import desajuste, huella
    assert not desajuste(f.get("grafo"), huella(_grafo())), "forma_sobre_verdad.json es de otro grafo"
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    for nivel, etq in (("estricta", "estricta"), ("con grano", "con grano"),
                       ("con teorema", "con grano y teorema")):
        n = f["niveles"][nivel]
        assert n["kernel_confirma"] <= n["siguen"]
        assert "| %s | %d | %d | %d |" % (etq, n["aristas"], n["siguen"], n["kernel_confirma"]) in t, (
            "el README no da el nivel «%s» como lo midió el kernel" % etq)


# ── la emergencia de Ehresmann, buscada en todo el grafo ───────────────────
EMERGENCIA = os.path.join(RAIZ, "data", "emergencia.json")


def test_el_readme_dice_lo_que_dice_la_emergencia():
    """La tabla de la sección de emergencia es la de `data/emergencia.json`, y
    ninguna declaración llama emergente a lo que no lo es."""
    if not os.path.exists(EMERGENCIA):
        pytest.skip("correr scripts/emergencia_de_ehresmann.py")
    e = json.load(io.open(EMERGENCIA, encoding="utf-8"))["declaraciones"]
    t = io.open(os.path.join(RAIZ, "README.md"), encoding="utf-8").read()
    for etq, clave in (("los colímites de cada orden", "colimites de cada orden"),
                       ("predecesores en cada lectura", "predecesores"),
                       ("decididas por Lean", "decididas por Lean")):
        x = e[clave]
        m = re.search(r"^\| " + re.escape(etq) + r" \| (\d+) \| [^|]* \| (\d+) \| (\d+) \| (\d+) \|",
                      t, re.M)
        assert m, "el README no da la fila «%s»" % etq
        assert tuple(int(g) for g in m.groups()) == (
            x["descomposiciones"], len(x["complejos"]), len(x["emergentes"]),
            len(x["bloqueados_sin_explicar"]))
    # un emergente exige un enlace complejo: sin complejos, ninguno
    for x in e.values():
        if not x["complejos"]:
            assert not x["emergentes"]
