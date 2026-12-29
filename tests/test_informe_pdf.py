# -*- coding: utf-8 -*-
"""El informe en PDF de una consulta y lo que lo alimenta (14/15-11-2026).

Lo que se fija aquí:

  · los nombres de los nodos en español cubren el grafo entero
  · los subcarcajes son trozos del grafo, sin flechas inventadas, y el de la
    comparación es el mismo que dibuja la pantalla
  · el rastro en Mathlib sale del módulo que dice Lean y sigue las reglas con
    que el grafo creó sus áreas y sus módulos
  · el conversor de Markdown a LaTeX no deja pasar órdenes que no son de
matemáticas, ni una fórmula rota
  · nada de lo que viene de fuera se ejecuta al componer el PDF
  · el trazado no pone una caja encima de otra ni una flecha por un nodo
  · el informe compila con LaTeX, dice las cosas en español y, si una fórmula
    está rota, la escribe literal en vez de no salir
  · sin LaTeX sale el PDF sencillo
  · Consultores Avanzados dice lo que contestó Lean
"""
from __future__ import annotations

import ast
import io
import json
import pathlib
import random
import re

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
DATOS = RAIZ / "tests" / "datos_informe"


@pytest.fixture(scope="module")
def grafo():
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    n._set_theory_pillar = None
    Nucleo._load_foundational_skills(n)
    return n._graph


def _caso(nombre: str) -> dict:
    return json.load(io.open(DATOS / ("%s.json" % nombre), encoding="utf-8"))


# ── los nombres en español ──────────────────────────────────────────────────
class TestNombresEnEspanol:
    def test_todo_nodo_que_no_es_modulo_tiene_nombre(self, grafo):
        from nucleo.graph.nombres_es import NOMBRES
        faltan = [s.id for s in grafo.skills
                  if (s.metadata or {}).get("sort") != "MODULO" and s.id not in NOMBRES]
        assert not faltan, "nodos sin nombre en español: %s" % faltan

    def test_no_sobra_ninguno(self, grafo):
        from nucleo.graph.nombres_es import NOMBRES
        ids = {s.id for s in grafo.skills}
        sobran = sorted(set(NOMBRES) - ids)
        assert not sobran, "nombres de nodos que ya no están en el grafo: %s" % sobran

    def test_un_modulo_se_dice_por_su_nombre_de_mathlib(self):
        from nucleo.graph.nombres_es import nombre_es
        assert nombre_es("mathlib-order-filter", "Order · Filter", "MODULO") == "Mathlib · Order · Filter"
        assert nombre_es("triangle-geometry") == "Geometría del triángulo"


# ── los subcarcajes ─────────────────────────────────────────────────────────
DECO = {
    "disponible": True, "declaraciones": ["t"],
    "enunciado": {"group-theory": ["Group"], "subgroups-cosets": ["Subgroup"]},
    "prueba": {"semigroups": ["mul_one"]},
    "lemas": [{"nombre": "mul_one", "nodos": ["semigroups"]}],
    "portadores": ["Nat"], "fuera": {"definiciones": ["Nat.card"], "lemas": []},
    "maquinaria": 3, "con_sorry": False,
    "modulos": {"Group": "Mathlib.Algebra.Group.Defs", "Subgroup": "Mathlib.Algebra.Group.Subgroup.Defs",
                "mul_one": "Mathlib.Algebra.Group.Defs", "Nat.card": "Mathlib.SetTheory.Cardinal.Finite"},
}


class TestSubcarcajes:
    def test_las_flechas_son_del_grafo_y_no_hay_identidades(self, grafo):
        from nucleo.graph import subcarcaj as sc
        ids = ["group-theory", "subgroups-cosets", "sylow-theory", "area-algebra"]
        reales = {(m.source_id, m.target_id, m.morphism_type.name) for m in grafo.morphisms}
        for f in sc.flechas_entre(grafo, ids):
            assert f["de"] != f["a"]
            assert (f["de"], f["a"], f["tipo"]) in reales

    def test_la_comparacion_es_la_misma_que_dibuja_la_pantalla(self, grafo):
        """El PDF y el panel no pueden enseñar dos grafos de la misma consulta."""
        from nucleo.graph import codificacion as cod
        from nucleo.graph import subcarcaj as sc
        mostrado = ["group-theory", "area-algebra", "abelian-groups"]
        dot = cod.dibujo(grafo, mostrado, DECO)
        nodos_dot = set(re.findall(r'^\s+"([^"]+)" \[label', dot, re.M))
        flechas_dot = set(re.findall(r'^\s+"([^"]+)" -> "([^"]+)";', dot, re.M))
        comp = sc.comparacion(grafo, mostrado, DECO)
        assert {n["id"] for n in comp["nodos"]} == nodos_dot
        assert {(f["de"], f["a"]) for f in comp["flechas"]} == flechas_dot

    def test_la_busqueda_es_lo_activado_y_sus_requisitos(self, grafo):
        from nucleo.graph import subcarcaj as sc
        ctx = {"relevant_skills": ["sylow-theory"], "prerequisites": ["group-theory"],
               "mathlib_verificado": {"sylow-theory": "Sylow, IsPGroup"}}
        b = sc.de_la_busqueda(grafo, ctx)
        papeles = {n["id"]: n["papel"] for n in b["nodos"]}
        assert papeles == {"sylow-theory": "activado", "group-theory": "requisito"}
        assert b["nodos"][0]["nombres"] == ["Sylow", "IsPGroup"]

    def test_sin_lean_no_hay_subcarcaj_de_lean(self, grafo):
        from nucleo.graph import subcarcaj as sc
        s = sc.subcarcajes(grafo, {"relevant_skills": ["group-theory"]}, None)
        assert s["lean"] is None and s["comparacion"] is None and s["mathlib"] is None


# ── el rastro en Mathlib ────────────────────────────────────────────────────
class TestRastroEnMathlib:
    def test_lean_dice_el_modulo_y_la_orden_lo_lee(self):
        from nucleo.lean import constantes_usadas as cu
        assert "getModuleIdxFor?" in cu.ORDEN and cu.MARCA_MODULO in cu.ORDEN
        crudo = cu.leer(["NLE-MODULO nhds := Mathlib.Topology.Defs.Filter",
                         "NLE-DECODIFICACION-FIN"])
        assert crudo["modulos"] == {"nhds": "Mathlib.Topology.Defs.Filter"}
        assert cu.es_de_la_orden("NLE-MODULO x := y")

    def test_el_decodificador_pasa_solo_los_modulos_de_lo_que_ensena(self):
        from nucleo.graph import codificacion as cod
        crudo = {"completa": True,
                 "declaraciones": {"t": {"clase": "T", "enunciado": ["Group"], "prueba": ["Group"]}},
                 "lemas": {}, "clases": {"Group": "I", "Eq": "I"},
                 "modulos": {"Group": "Mathlib.Algebra.Group.Defs", "Eq": "Init.Prelude"}}
        d = cod.decodificar(crudo)
        assert d["modulos"] == {"Group": "Mathlib.Algebra.Group.Defs"}

    def test_area_y_carpeta_salen_de_las_reglas_del_grafo(self, grafo):
        from nucleo.graph import subcarcaj as sc
        m = sc.de_mathlib(grafo, DECO)
        filas = {f["nombre"]: f for f in m["constantes"]}
        assert filas["Group"]["area"] == "area-algebra"
        assert filas["Nat.card"]["area"] == "area-settheory"
        assert filas["mul_one"]["tipo"] == "lema de la prueba"
        assert "group-theory" in filas["Group"]["nodos"]

    def test_el_arbol_junta_las_carpetas_de_una_sola_cosa(self, grafo):
        from nucleo.graph import subcarcaj as sc
        filas = [{"nombre": "x", "modulo": "Mathlib.Topology.UniformSpace.Cauchy"},
                 {"nombre": "y", "modulo": "Mathlib.Topology.Sequences"}]
        arbol = sc.arbol_de_carpetas(filas, {}, lambda r: "")
        rotulos = [(n["hondura"], n["rotulo"]) for n in arbol]
        assert (2, "UniformSpace.Cauchy") in rotulos and (2, "Sequences") in rotulos
        # una carpeta que es nodo del grafo no se junta con nada: tiene que verse
        arbol2 = sc.arbol_de_carpetas(filas, {"Mathlib.Topology.UniformSpace": "mathlib-x"},
                                      lambda r: "")
        assert any(n["rotulo"] == "UniformSpace" and n["nodo"] == "mathlib-x" for n in arbol2)


# ── el conversor de Markdown a LaTeX ────────────────────────────────────────
class TestMarkdownALatex:
    def test_una_formula_que_no_es_de_matematicas_sale_literal(self):
        from nucleo.utils.md_a_latex import formula_segura
        for f in (r"\input{secreto}", r"\directlua{os.exit()}", r"\def\x{1}",
                  r"\write18{rm -rf}", r"\openout\f=x", r"\csname x\endcsname"):
            assert formula_segura(f) is None, f

    def test_la_lista_de_ordenes_es_cerrada(self):
        """Hasta el 29-12-2026 se decía lo prohibido, y siempre faltaba algo."""
        from nucleo.utils.md_a_latex import formula_segura
        from nucleo.utils.ordenes_de_formula import ENTORNOS, ORDENES
        for f in (r"\ordenquenoexiste{x}", r"\alpha\show\alpha", r"\begin{tabbing}x\end{tabbing}",
                  r"\begin{{directlua}}x\end{{directlua}}", r"\bgroup x\egroup"):
            assert formula_segura(f) is None, f
        # pegado a un salto de fila no hay ninguna orden: TeX lee `\\\\` y después una `x`
        f = r"\begin{cases}a\\x\end{cases} \iff \forall \varepsilon > 0,\; \operatorname{rk} A \neq 5\%"
        assert formula_segura(f) == f
        assert not {"def", "let", "csname", "input", "write", "char", "href", "catcode",
                    "directlua", "ExplSyntaxOn", "UseName", "empty", "show", "relax"} & ORDENES
        assert all(e.isalpha() for e in ENTORNOS | ORDENES)

    def test_una_formula_rota_sale_literal(self):
        from nucleo.utils.md_a_latex import formula_segura
        for f in (r"\frac{1}{2", r"\left( x", r"\begin{cases} 1", r"x % y", "}{"):
            assert formula_segura(f) is None, f
        assert formula_segura(r"\left( x \right)") == r"\left( x \right)"

    def test_el_texto_se_escapa_y_los_nombres_de_lean_no_pierden_el_guion_bajo(self):
        from nucleo.utils.md_a_latex import Conversor
        tex = Conversor().convertir("Cuesta 5 $ y 100% & más: `intervalIntegral.integral_eq_sub_of_hasDerivAt` "
                                    "y nombre_con_guiones fuera de código.")
        assert r"5 \$" in tex and r"100\%" in tex and r"\&" in tex
        assert r"integral\_\allowbreak{}eq" in tex
        assert r"nombre\_con\_guiones" in tex and r"\emph" not in tex

    def test_las_formulas_se_marcan_para_poder_atribuir_un_error(self):
        from nucleo.utils.md_a_latex import Conversor, formulas_por_linea
        c = Conversor()
        tex = c.convertir("Sea $x \\in \\mathbb{R}$ y\n\n$$\\int_0^1 f$$\n")
        lineas = formulas_por_linea(tex)
        assert set(lineas.values()) == set(c.formulas) == {1, 2}
        # una fórmula marcada como literal ya no se compone
        tex2 = Conversor(literales={1}).convertir("Sea $x \\in \\mathbb{R}$ y $y$.")
        assert r"\cod{x\ \textbackslash{}in" in tex2

    def test_una_formula_en_linea_no_se_come_el_espacio_de_detras(self):
        from nucleo.utils.md_a_latex import Conversor
        tex = Conversor().convertir("Sean $x$ tres puntos")
        assert "%%F1z\n{} tres" in tex

    def test_un_subindice_que_es_una_orden_lleva_llaves(self):
        """`\\mathrm{finrank}_\\mathbb{R} E` salía literal en el informe del
        teorema espectral: LaTeX lo rechaza («Missing { inserted»)."""
        from nucleo.utils.md_a_latex import formula_segura
        assert formula_segura(r"n = \mathrm{finrank}_\mathbb{R} E") == \
            r"n = \mathrm{finrank}_{\mathbb{R}} E"
        assert formula_segura(r"x^\frac{1}{2} + y_\infty") == r"x^{\frac{1}{2}} + y_\infty"
        assert formula_segura(r"a_{\mathbb{R}}") == r"a_{\mathbb{R}}"

    def test_una_formula_aparte_se_puede_partir_en_sus_comas(self):
        from nucleo.utils.md_a_latex import Conversor, cortes_en_comas
        assert cortes_en_comas(r"\forall i,\ T(b_i) = \mu_i b_i").count(r"\allowbreak") == 1
        assert r"\allowbreak" not in cortes_en_comas(r"f(x, y) = \{a, b\} + \left[c, d\right]")
        tex = Conversor().convertir("$$\\exists n,\\ \\forall i,\\ x_i = 0$$")
        assert tex.count(r"\allowbreak") == 2


# ── el trazado ──────────────────────────────────────────────────────────────
def test_el_trazado_no_pisa_cajas_ni_cruza_nodos():
    """300 grafos al azar, con ciclos y flechas repetidas: ninguna caja pisa a
    otra y ninguna flecha pasa por dentro de un nodo que no es suyo."""
    from nucleo.utils import trazado as tz
    rnd = random.Random(20261115)
    for caso in range(300):
        n = rnd.randint(2, 12)
        ids = ["n%d" % i for i in range(n)]
        flechas = []
        for _ in range(rnd.randint(1, min(20, n * (n - 1)))):
            a, b = rnd.sample(ids, 2)
            if rnd.random() < 0.85 and a > b:
                a, b = b, a
            flechas.append((a, b))
        if rnd.random() < 0.3:
            flechas += [flechas[0], (flechas[0][1], flechas[0][0])]
        tocados = {x for f in flechas for x in f}
        ids = [i for i in ids if i in tocados]
        tam = {i: (rnd.choice((2.7, 3.0, 3.5)), rnd.choice((0.9, 1.3, 1.7))) for i in ids}
        t = tz.trazar(ids, flechas, tam)
        assert not tz.cajas_solapadas(t.caja, margen=0.3), caso
        assert not tz.cruces_con_cajas(t.rutas, flechas, t.caja), caso
        assert all(len(r) >= 2 for r in t.rutas), caso


def test_los_trozos_apilados_no_pisan_ni_cruzan_nodos():
    """Cuando los trozos de un grafo no caben uno al lado de otro se apilan
    (15-11-2026). 200 grafos al azar de 2 a 4 trozos: ninguna caja pisa a
    otra, ninguna flecha pasa por una caja ajena y cada una conserva su ruta."""
    from nucleo.utils import grafo_tikz as gt
    from nucleo.utils import trazado as tz
    rnd = random.Random(20261116)
    for caso in range(200):
        ids, flechas = [], []
        for t in range(rnd.randint(2, 4)):
            trozo = ["t%dn%d" % (t, i) for i in range(rnd.randint(2, 6))]
            ids += trozo
            for i in range(1, len(trozo)):
                flechas.append((trozo[rnd.randrange(i)], trozo[i]))
            for _ in range(rnd.randint(0, 3)):
                flechas.append(tuple(rnd.sample(trozo, 2)))
        tam = {i: (rnd.choice((2.7, 3.0, 3.5)), rnd.choice((0.9, 1.3, 1.7))) for i in ids}
        p = gt._apilados(gt._componentes(ids, flechas), flechas, tam)
        assert not tz.cajas_solapadas(p.caja, margen=0.3), caso
        assert not tz.cruces_con_cajas(p.rutas, flechas, p.caja), caso
        assert len(p.rutas) == len(flechas) and all(len(r) >= 2 for r in p.rutas), caso


def test_la_busqueda_del_teorema_espectral_cabe_sin_encogerse(grafo):
    """Sus dos trozos, uno al lado del otro, medían 29 cm: la figura se
    encogía al 57 % y los nodos quedaban en letra de cinco puntos."""
    from nucleo.graph import subcarcaj as sc
    from nucleo.utils import grafo_tikz as gt
    ctx = {"relevant_skills": ["linear-algebra", "spectral-theory", "commutative-algebra",
                               "tactic-ring", "homological-algebra"],
           "prerequisites": ["area-algebra", "ring-theory", "cic", "lean-kernel",
                             "exact-sequences"]}
    fig = gt.figura(sc.de_la_busqueda(grafo, ctx), "b")
    xs = [c for caja in fig["plan"].values() for c in (caja[0], caja[2])]
    assert (max(xs) - min(xs)) / gt.CM <= gt.ANCHO_DE_PAGINA + 1e-6


def test_las_tacticas_dicen_cuanto_tienen_de_tu_pregunta(grafo):
    """Los cuatro conceptos de la consulta iban a simp, rw y aesop, como 144
    de los 204 conceptos del grafo: el informe tiene que poder decirlo."""
    from nucleo.graph import subcarcaj as sc
    ctx = {"relevant_skills": ["linear-algebra", "spectral-theory"],
           "suggested_tactics": ["tactic-simp", "tactic-rewrite", "tactic-aesop"]}
    comunes = sc.de_las_tacticas(grafo, ctx)["comunes"]
    assert comunes and comunes[0]["conceptos"] * 2 >= comunes[0]["de"]
    assert set(comunes[0]["activados"]) == {"linear-algebra", "spectral-theory"}


class TestElInformeDiceLoQuePaso:
    """Lo que el informe del teorema espectral decía de más, de menos o dos veces."""

    def _informe(self, **kw):
        from nucleo.utils import informe_pdf as ip
        d = _caso("triangulo")
        return ip.Informe(kw.pop("consulta", d["consulta"]), kw.pop("respuesta", d["respuesta"]),
                          explic=kw.pop("explic", d["explic"]), veredicto="verificado", **kw)

    def test_la_lectura_no_sale_dos_veces(self):
        lectura = "la versión real | also: la compleja"
        resp = ("ℹ️ **La pregunta admitía varias lecturas.** Se ha tomado ésta: la versión "
                "real. Otras lecturas posibles: la compleja\n\n---\n\n## La demostración\n\nSea $x$.")
        inf = self._informe(respuesta=resp, explic={"entrada": {"lectura": lectura}})
        assert inf.respuesta.startswith("## La demostración")
        sin = self._informe(respuesta=resp, explic={"entrada": {}})
        assert "admitía varias lecturas" in sin.respuesta

    def test_las_tablas_largas_se_pueden_partir_entre_filas(self):
        """Una `tabular` por fila, pegadas, con permiso para cortar entre ellas.
        `longtable` no sirve aquí: la de esta instalación falla con LuaLaTeX
        en cuanto una tabla cruza de página."""
        from nucleo.utils import informe_pdf as ip
        t = ip._tabla_larga("\\small", (0.5, 0.5), ("A", "B"), ["x & y \\\\", "z & w \\\\"])
        assert "longtable" not in t
        assert t.count("\\begin{tabular}") == 2 and t.count("\\penalty0\\nointerlineskip") == 1
        assert t.index("\\textbf{A}") < t.index("x & y") < t.index("\\end{tabular}"), (
            "la cabecera va con la primera fila: nunca sola al pie de una página")
        assert t.count("\\toprule") == 1 and t.count("\\bottomrule") == 1
        assert ip._tabla_larga("\\small", (1.0,), ("A",), []) == ""
        assert "longtable" not in ip._PREAMBULO

    def test_los_conceptos_que_van_a_las_mismas_tacticas_van_en_una_fila(self):
        from nucleo.utils import informe_pdf as ip
        nodos = ([{"id": c, "es": c.upper(), "papel": "activado", "clase": "CONCEPTO"}
                  for c in ("a", "b", "c")]
                 + [{"id": t, "es": t, "papel": "tactica", "clase": "TACTICA"}
                    for t in ("tactic-simp", "tactic-rw")])
        flechas = [{"de": c, "a": t, "tipo": "TRANSLATION"}
                   for c in ("a", "b", "c") for t in ("tactic-simp", "tactic-rw")]
        tabla = self._informe()._tabla_de_tacticas({"nodos": nodos, "flechas": flechas})
        assert tabla.count("tactic-simp") == 1, "una sola fila para los tres"

    def test_el_arbol_de_mathlib_no_se_parte_de_su_raiz(self):
        inf = self._informe()
        arbol = [{"ruta": "Mathlib", "rotulo": "Mathlib", "hondura": 0, "constantes": [],
                  "nodo": "", "area": ""},
                 {"ruta": "Mathlib.Algebra", "rotulo": "Algebra", "hondura": 1,
                  "constantes": ["Group"], "nodo": "", "area": "area-algebra"}]
        assert "\\begin{minipage}" in inf._arbol_de_mathlib({"arbol": arbol})


# ── el informe entero, con LaTeX ────────────────────────────────────────────
# ── lo que viene de fuera no ejecuta nada (29-12-2026) ──────────────────────
LUA = 'local f=io.open("%s.txt","w") f:write("x") f:close()'
#: LuaLaTeX ejecuta Lua, y con cada una de estas se ejecutaba al componer el informe: bastaba con
#: que la fórmula, el enlace o el código vinieran en el documento de otra persona
SE_EJECUTABAN = {
    "la barra dicha con acentos": r"\(^^5cdirectlua{LUA} x\)",
    "una letra dicha con acentos": r"\(\d^^69rectlua{LUA} x\)",
    "con cuatro acentos": r"\(^^^^005cdirectlua{LUA} x\)",
    "en una fórmula aparte": r"$$^^5cdirectlua{LUA} x$$",
    "de entorno": r"\(\begin{directlua}{LUA}\end{directlua} x\)",
    "de entorno, disfrazado": r"\(\begin{\empty directlua}{LUA}\end{\empty directlua} x\)",
    "la sintaxis de expl3": r"\(\ExplSyntaxOn\lua_now:n{LUA}\ExplSyntaxOff x\)",
    "por su nombre": r"\(\UseName{directlua}{LUA} x\)",
    # se miraba antes de quitar lo que LaTeX no entiende, y al quitarlo se juntaba
    "partida por una etiqueta": r"\(\dir\label{a}ectlua{LUA} x\)",
    "partida por un `\\notag`": r"\(^\notag^5cdirectlua{LUA} x\)",
    "en la dirección de un enlace": "[aquí](https://a.b/%s)" % "".join(
        "^^%02x" % ord(c) if c in "\\{}() \"" else c for c in "\\directlua{LUA}"),
    "cerrando el código antes": "```lean\n\\end\x01{Verbatim}\n\\directlua{LUA}\n```",
}
#: todo lo que un texto podría traer, y cómo se vería si llegara sin escapar
CANARIO = (r"^^5cCANARIO \CANARIO $\CANARIO$ $^^5cCANARIO$ \(\begin{CANARIO}x\end{CANARIO}\) "
           r"[x](https://a.b/^^5cCANARIO) `\CANARIO` } { % # & ~ _"
           "\n\\end\x01{Verbatim}\\end{Verbatim}\\CANARIO")


def _crudo(tex: str) -> list:
    fuera = re.sub(r"\\begin\{Verbatim\}.*?\\end\{Verbatim\}", "", tex, flags=re.S)
    return re.findall(r"\^\^|\\CANARIO|\\(?:begin|end)\s*\{CANARIO\}", fuera)


def _con_canario(x):
    """El canario en cada texto; las claves del sistema (`verificado`, `p2`) son una palabra."""
    if isinstance(x, dict):
        return {k: _con_canario(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return type(x)(_con_canario(v) for v in x)
    return x + CANARIO if isinstance(x, str) and re.search(r"[^\w.\-/]", x) else x


class TestLoDeFueraNoEjecutaNada:
    @pytest.mark.parametrize("forma", SE_EJECUTABAN)
    def test_ninguna_forma_llega_cruda(self, forma):
        from nucleo.utils.md_a_latex import Conversor
        tex = Conversor().convertir(SE_EJECUTABAN[forma])
        fuera = re.sub(r"\\begin\{Verbatim\}.*?\\end\{Verbatim\}", "", tex, flags=re.S)
        assert "LUA" in tex, "se enseña como texto, no se esconde"
        assert not re.search(r"\^\^|\\(?:directlua|dir\b|ExplSyntaxOn|UseName|begin\{[^}]*lua)", fuera)

    def test_el_canario_no_llega_crudo_al_informe_de_una_consulta(self):
        from nucleo.utils import informe_pdf as ip
        d = _caso("espectral")
        for origen in ("chat", "verificador", "consultores", "documento"):
            tex = ip.Informe(d["consulta"] + CANARIO, d["respuesta"] + "\n\n" + CANARIO,
                             explic=_con_canario(d["explic"]), veredicto=d["veredicto"],
                             lean_code="theorem t : True := trivial" + CANARIO, area="x" + CANARIO,
                             modelo="m" + CANARIO, origen=origen, encargo="e" + CANARIO,
                             adjunto="a.pdf" + CANARIO, pie="p" + CANARIO, cita="c" + CANARIO,
                             donde="Def. 1" + CANARIO).tex()
            assert "CANARIO" in tex and not _crudo(tex), origen

    def test_ni_al_de_un_documento_ni_al_de_una_revision(self):
        from datetime import datetime
        from nucleo.revisor.informe import InformeDeRevision
        from nucleo.utils.informe_pdf import ResumenDelDocumento
        from tests.test_explicabilidad_en_los_pdf import _LEAN, _rev
        tex = ResumenDelDocumento(
            "a.pdf" + CANARIO,
            _con_canario([{"enunciado": {"numero": 1, "enunciado": "x es y", "cita": "c d",
                                         "donde": "Def. 1"}, "veredicto": "verificado"},
                          {"enunciado": {"numero": 2, "enunciado": "z es y"}, "error": "se cayó"}]),
            _con_canario([{"donde": "Def. 1", "enunciado": "y es z", "nota": "sin definir"}]),
            "m" + CANARIO, datetime(2026, 12, 29), {"medido": True, "llamadas": 2}, {"1": 2}).tex()
        assert "CANARIO" in tex and not _crudo(tex)
        pieza = {"titulo": "Lema 1", "tipo": "lema", "nombre": "1", "enunciado": "x es y"}
        lean = dict(_LEAN, avisos=["un aviso"], errores=[
            {"linea": 3, "declaracion": "uno" + CANARIO, "texto": "un error", "meta": "⊢ True"}])
        lean["declaraciones"] = [dict(lean["declaraciones"][0], visible="uno" + CANARIO)]
        for revisiones, l in (([(_con_canario(pieza), _con_canario(_rev())),
                                (_con_canario(pieza), _rev())], None), ([], _con_canario(lean))):
            tex = InformeDeRevision("a.pdf" + CANARIO, revisiones, l, modelo="m" + CANARIO).tex()
            assert "CANARIO" in tex and not _crudo(tex)


def _hay_latex() -> bool:
    from nucleo.utils.informe_pdf import lualatex
    return bool(lualatex())


@pytest.mark.skipif(not _hay_latex(), reason="no hay LuaLaTeX en este equipo")
class TestElInformeCompila:
    @pytest.fixture(scope="class")
    def compacto(self, tmp_path_factory):
        from nucleo.utils import informe_pdf as ip
        d = _caso("compacto")
        inf = ip.Informe(d["consulta"], d["respuesta"], explic=d["explic"],
                         veredicto=d["veredicto"], area=d["area"], modelo="claude-haiku-5-5")
        pdf, resumen = ip.componer(inf, guardar_en=str(tmp_path_factory.mktemp("informe")))
        return pdf, resumen

    def test_sale_a_la_primera_y_con_todas_sus_figuras(self, compacto):
        pdf, resumen = compacto
        assert pdf.startswith(b"%PDF")
        assert resumen["compilados"] == 1, resumen
        assert resumen["figuras"] == 4 and not resumen["figuras_en_tabla"], resumen
        assert not resumen["formulas_literales"] and not resumen["faltan_signos"], resumen

    def test_dice_en_español_lo_que_paso(self, compacto):
        fitz = pytest.importorskip("fitz")
        doc = fitz.open(stream=compacto[0], filetype="pdf")
        t = " ".join(" ".join(p.get_text() for p in doc).split())
        for frase in ("Verificado por Lean 4", "Tu pregunta", "lo que leyó la búsqueda",
                      "Lo que se formaliza no es esa frase",
                      "La búsqueda: lo que activaron tus palabras",
                      "El resultado: lo que usó Lean", "En Mathlib",
                      "Compacidad", "Espacios métricos", "Mathlib.Topology.Sequences",
                      "Lo que se creyó y lo que pasó", "paso a paso"):
            assert frase in t, frase
        # ni los símbolos traducidos a palabras inglesas del PDF de antes
        assert "forall" not in t and "Group Theory" not in t

    @pytest.fixture(scope="class")
    def espectral(self, tmp_path_factory):
        """La consulta del informe que mandó el usuario el 15-11-2026, rehecha por
        el camino servido con un modelo fingido (`tmp/probar_informe.py espectral`)."""
        from nucleo.utils import informe_pdf as ip
        d = _caso("espectral")
        inf = ip.Informe(d["consulta"], d["respuesta"], explic=d["explic"],
                         veredicto=d["veredicto"], area=d["area"], modelo=d["modelo"])
        return ip.componer(inf, guardar_en=str(tmp_path_factory.mktemp("espectral")))

    def test_el_teorema_espectral_sale_entero(self, espectral):
        """Su búsqueda tiene dos trozos que, uno al lado del otro, no cabían; su
        explicación trae `finrank_\\mathbb{R}` sin llaves, y su tabla de la
        búsqueda cruza de página."""
        pdf, resumen = espectral
        assert pdf.startswith(b"%PDF")
        assert not resumen["formulas_literales"] and not resumen["todo_literal"], resumen
        assert resumen["figuras"] == 4 and not resumen["figuras_en_tabla"], resumen

    def test_el_teorema_espectral_dice_lo_que_paso(self, espectral):
        fitz = pytest.importorskip("fitz")
        doc = fitz.open(stream=espectral[0], filetype="pdf")
        t = " ".join(" ".join(p.get_text() for p in doc).split())
        for frase in ("Lo que Lean no puede comprobar", "Qué capacidades actuaron",
                      "no les dio trabajo", "2 compilados de Lean", "21,5 %",
                      "la cabecera fija", "los añadió la reparación", "144 de los 204",
                      "5 nodos (4 conceptos y 1 táctica)", "22 de sus carpetas"):
            assert frase in t, frase
        for mal in ("no es una opinión", "pasos locales", "23,9", "y 1 más",
                    "ERROR -> SUCCESS", "admitía varias lecturas"):
            assert mal not in t, mal

    def test_nada_de_fuera_se_ejecuta_al_componer(self, tmp_path):
        """Con LuaLaTeX de verdad. La última es la orden a pelo: si su fichero no sale, es que la
        prueba no prueba nada."""
        from nucleo.utils import informe_pdf as ip
        from nucleo.utils.md_a_latex import Conversor
        cuerpo = "\n\n".join(Conversor().convertir(f.replace("LUA", LUA % ("f%d" % i)))
                             for i, f in enumerate(SE_EJECUTABAN.values()))
        tex = ip.Informe("x", "y").tex()
        assert tex.count("\\end{document}") == 1
        ip._compila(tex.replace("\\end{document}", cuerpo + "\n\n\\directlua{%s}\n\\end{document}"
                                % (LUA % "control")), str(tmp_path))
        assert sorted(p.name for p in tmp_path.glob("*.txt")) == ["control.txt"]

    def test_una_formula_rota_se_escribe_literal_y_el_informe_sale(self, tmp_path):
        from nucleo.utils import informe_pdf as ip
        d = _caso("triangulo")
        # `\noexiste` no está en la lista y no llega a LaTeX; la otra llega, y LaTeX la rechaza
        rota = ("Una fórmula rota: $\\noexiste{x}+1$, otra: $x^2^3$, y otra bien: $x^2$.\n\n"
                + d["respuesta"])
        inf = ip.Informe(d["consulta"], rota, explic=d["explic"], veredicto=d["veredicto"])
        pdf, resumen = ip.componer(inf, guardar_en=str(tmp_path))
        assert pdf.startswith(b"%PDF")
        assert len(resumen["formulas_literales"]) == 1 and not resumen["todo_literal"], resumen


def test_sin_latex_sale_el_pdf_sencillo(monkeypatch):
    from nucleo.utils import informe_pdf as ip
    monkeypatch.setattr(ip, "lualatex", lambda: None)
    ip._cache.clear()
    d = _caso("triangulo")
    pdf = ip.pdf_de_la_respuesta(d["consulta"], d["respuesta"], explic=d["explic"],
                                 veredicto=d["veredicto"])
    assert pdf.startswith(b"%PDF")


# ── Consultores Avanzados ───────────────────────────────────────────────────
class TestConsultores:
    def test_compilar_con_sorry_no_es_un_error_de_lean(self):
        from nucleo.consultores.artifacts import Candidate, CandidateMetrics
        c = Candidate(lean_file="theorem t : 1 = 1 := by\n  sorry\n", lean_verified=False,
                      lean_status="SORRY", sorry_count=1)
        assert "sorry" in c.verification_badge and "rechaz" not in c.verification_badge
        assert CandidateMetrics.compute(c).lean_score == 0.5
        e = Candidate(lean_file="x", lean_verified=False, lean_status="ERROR")
        assert "rechaz" in e.verification_badge
        assert CandidateMetrics.compute(e).lean_score == 0.0

    def test_el_orquestador_guarda_lo_que_lean_dijo_que_uso(self):
        fuente = (RAIZ / "nucleo" / "consultores" / "orchestrator.py").read_text(encoding="utf-8")
        assert "cand.lean_status" in fuente and "cand.lean_constantes" in fuente

    def test_el_rastro_dice_que_este_camino_no_usa_el_grafo(self, grafo):
        from nucleo.consultores.artifacts import (Candidate, CandidateMetrics,
                                                  ConsultingResult, RankedCandidate)
        from nucleo.consultores.explicacion import explicacion_del_candidato

        class _N:
            def grafos_de_la_consulta(self, ctx, deco):
                from nucleo.graph import subcarcaj as sc
                return sc.subcarcajes(grafo, ctx, deco)

        c = Candidate(lean_file="theorem t : True := trivial", lean_verified=True,
                      lean_status="SUCCESS")
        rc = RankedCandidate(candidate=c, metrics=CandidateMetrics.compute(c), rank=1)
        ex = explicacion_del_candidato(_N(), ConsultingResult(query="q", ranked_candidates=[rc]), rc)
        assert ex["veredicto"] == "lean_acepta"
        primero = ex["pasos"][0]["detalle"]
        assert "no recibe el grafo" in primero and "no se traduce" in primero


# ── lo que se pinta en la app ───────────────────────────────────────────────
def _cadenas_que_se_pintan(ruta):
    arbol = ast.parse(io.open(ruta, encoding="utf-8").read())
    docs = set()
    for n in ast.walk(arbol):
        if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and n.body:
            p = n.body[0]
            if isinstance(p, ast.Expr) and isinstance(p.value, ast.Constant) and isinstance(p.value.value, str):
                docs.add(id(p.value))
    for n in ast.walk(arbol):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
            yield n.lineno, n.value


@pytest.mark.parametrize("pagina", ["app.py", "nucleo/utils/chat_app.py",
                                    "pages/1_Visualizaciones.py", "pages/2_Verificador.py",
                                    "pages/4_Consultores_Avanzados.py"])
def test_la_app_no_dice_skills(pagina):
    """«Skill» salió del vocabulario el 26-10-2026: se dice nodo o concepto.
    Solo se miran las cadenas que se pintan, no los identificadores del código."""
    malas = [(l, s[:80]) for l, s in _cadenas_que_se_pintan(RAIZ / pagina)
             if re.search(r"\bskills?\b", s, re.I) and not re.search(r"\b(skill_ids|get_skill)\b", s)]
    assert not malas, "%s dice «skill»: %s" % (pagina, malas)


def test_el_verificador_toma_el_veredicto_de_lean_y_no_de_la_confianza():
    fuente = (RAIZ / "pages" / "2_Verificador.py").read_text(encoding="utf-8")
    assert "conf >= 0.9" not in fuente, (
        "el Verificador vuelve a decidir «verificado» por un umbral de confianza")
    assert '_meta_v.get("verification_status"' in fuente
    assert "pinta_explicacion(" in fuente and 'origen="verificador"' in fuente
