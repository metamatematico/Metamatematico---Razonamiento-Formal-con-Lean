"""
Núcleo Lógico Evolutivo — Visualizaciones del Sistema
======================================================
El grafo de conceptos por partes, la traza de una consulta en el grafo, el
recorrido de una consulta, la arquitectura, los colímites, la sintaxis y las
mediciones. Solo lo que el sistema hace hoy (15-11-2026).
BIOMAT · Centro de Biomatemáticas
"""

import os, sys
# Ensure nucleo is importable when page is accessed directly on Streamlit Cloud
_page_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _page_dir not in sys.path:
    sys.path.insert(0, _page_dir)

import streamlit as st
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import networkx as nx
import warnings
warnings.filterwarnings("ignore")

st.markdown("""
<style>
.block-container { padding-top: 1.5rem; }
h1, h2, h3 { color: #c9d1d9; }
</style>
""", unsafe_allow_html=True)

# ── Botón volver al chat ─────────────────────────────────────────────────────
_back_col, _ = st.columns([1, 5])
with _back_col:
    if st.button("← Volver al chat", width="stretch"):
        home = st.session_state.get("_home_page")
        if home:
            st.switch_page(home)
        else:
            st.rerun()
st.title("📊 Visualizaciones — Núcleo Lógico Evolutivo")

# ── Consulta activa desde el Demostrador ──────────────────────────────────────
_cq = st.session_state.get("current_query", "")
if _cq:
    st.markdown(
        f'<div style="background:#131c2e;border:1px solid #818cf8;border-left:4px solid #818cf8;'
        f'border-radius:10px;padding:.8rem 1.2rem;margin-bottom:1rem;">'
        f'<span style="font-size:.72rem;color:#6e7681;text-transform:uppercase;'
        f'letter-spacing:.07em">Consulta activa</span><br>'
        f'<span style="font-size:.95rem;color:#c9d1d9;font-weight:500">{_cq}</span>'
        f'<span style="float:right;font-size:.72rem;color:#484f58">La pestaña «Tu consulta en el grafo» la dibuja entera</span>'
        f'</div>',
        unsafe_allow_html=True,
    )
    if st.button("✕ Limpiar — mostrar sistema completo", key="clear_query"):
        del st.session_state["current_query"]
        st.rerun()
else:
    st.caption("Grafo de conceptos · Tu consulta en el grafo · Recorrido de una consulta · Arquitectura · Colímites · Sintaxis · Mediciones")

# ─── DATOS DEL SISTEMA ────────────────────────────────────────────────────────
# Copia ESTATICA de reserva: 75 skills. Solo se usa si el Nucleo aun no
# esta disponible; el grafo real tiene 172 y lo lee _grafo_vivo_datos().

SKILLS = [
    # Level 0 — Fundamentos (10)
    ("zfc-axioms",      "ZFC Axioms",          0, "Fundamentos",    "#ef5350"),
    ("ordinals",        "Ordinales",           0, "Fundamentos",    "#ef5350"),
    ("category-basics", "Categorías (base)",   0, "Fundamentos",    "#ef5350"),
    ("functors",        "Funtores",            0, "Fundamentos",    "#ef5350"),
    ("nat-trans",       "Trans. Naturales",    0, "Fundamentos",    "#ef5350"),
    ("limits",          "Límites",             0, "Fundamentos",    "#ef5350"),
    ("fol-deduction",   "Deducción FOL",       0, "Fundamentos",    "#ef5350"),
    ("fol-metatheory",  "Metateoría FOL",      0, "Fundamentos",    "#ef5350"),
    ("type-theory",     "Teoría de Tipos",     0, "Fundamentos",    "#ef5350"),
    ("lean-kernel",     "Lean Kernel",         0, "Fundamentos",    "#ef5350"),
    # Level 1 — Álgebra (7)
    ("group-theory",    "Teoría de Grupos",    1, "Álgebra",        "#42a5f5"),
    ("ring-theory",     "Teoría de Anillos",   1, "Álgebra",        "#42a5f5"),
    ("field-theory",    "Teoría de Campos",    1, "Álgebra",        "#42a5f5"),
    ("module-theory",   "Módulos",             1, "Álgebra",        "#42a5f5"),
    ("comm-algebra",    "Álgebra Conmutativa", 1, "Álgebra",        "#42a5f5"),
    ("homological-alg", "Álgebra Homológica",  1, "Álgebra",        "#42a5f5"),
    ("repres-theory",   "Teoría de Repres.",   1, "Álgebra",        "#42a5f5"),
    # Level 1 — Geometría (6)
    ("euclidean-geo",   "Geom. Euclidiana",    1, "Geometría",      "#66bb6a"),
    ("projective-geo",  "Geom. Proyectiva",    1, "Geometría",      "#66bb6a"),
    ("diff-geo",        "Geom. Diferencial",   1, "Geometría",      "#66bb6a"),
    ("alg-geo",         "Geom. Algebraica",    1, "Geometría",      "#66bb6a"),
    ("symplectic-geo",  "Geom. Simpléctica",   1, "Geometría",      "#66bb6a"),
    ("complex-geo",     "Geom. Compleja",      1, "Geometría",      "#66bb6a"),
    # Level 1 — Análisis (6)
    ("real-analysis",   "Análisis Real",       1, "Análisis",       "#ffa726"),
    ("complex-analysis","Análisis Complejo",   1, "Análisis",       "#ffa726"),
    ("func-analysis",   "Análisis Funcional",  1, "Análisis",       "#ffa726"),
    ("harmonic-anal",   "Análisis Armónico",   1, "Análisis",       "#ffa726"),
    ("pde-techniques",  "EDPs",                1, "Análisis",       "#ffa726"),
    ("operator-theory", "Teoría de Op.",       1, "Análisis",       "#ffa726"),
    # Level 1 — Topología (5)
    ("point-set-topo",  "Top. Puntual",        1, "Topología",      "#ab47bc"),
    ("alg-topology",    "Top. Algebraica",     1, "Topología",      "#ab47bc"),
    ("diff-topology",   "Top. Diferencial",    1, "Topología",      "#ab47bc"),
    ("homotopy-theory", "Teoría de Homotopía", 1, "Topología",      "#ab47bc"),
    ("geometric-topo",  "Top. Geométrica",     1, "Topología",      "#ab47bc"),
    # Level 1 — Lógica (3)
    ("model-theory",    "Teoría de Modelos",   1, "Lógica",         "#26c6da"),
    ("proof-theory",    "Teoría de Pruebas",   1, "Lógica",         "#26c6da"),
    ("hott",            "HoTT",                1, "Lógica",         "#26c6da"),
    # Level 1 — Teoría de Números (4)
    ("elem-nt",         "TN Elemental",        1, "T. Números",     "#ef9a9a"),
    ("alg-nt",          "TN Algebraica",       1, "T. Números",     "#ef9a9a"),
    ("analytic-nt",     "TN Analítica",        1, "T. Números",     "#ef9a9a"),
    ("arith-geo",       "Geom. Aritmética",    1, "T. Números",     "#ef9a9a"),
    # Level 1 — Combinatoria (6)
    ("enumerative",     "Enumerativa",         1, "Combinatoria",   "#a5d6a7"),
    ("graph-theory",    "Teoría de Grafos",    1, "Combinatoria",   "#a5d6a7"),
    ("ramsey-theory",   "Ramsey",              1, "Combinatoria",   "#a5d6a7"),
    ("extremal-comb",   "Extremal",            1, "Combinatoria",   "#a5d6a7"),
    ("alg-comb",        "Algebraica",          1, "Combinatoria",   "#a5d6a7"),
    ("prob-method",     "Método Prob.",        1, "Combinatoria",   "#a5d6a7"),
    # Level 1 — Probabilidad (4)
    ("prob-theory",     "Probabilidad",        1, "Probabilidad",   "#ffcc80"),
    ("stochastic",      "Proc. Estocásticos",  1, "Probabilidad",   "#ffcc80"),
    ("martingale",      "Martingalas",         1, "Probabilidad",   "#ffcc80"),
    ("ergodic",         "Teoría Ergódica",     1, "Probabilidad",   "#ffcc80"),
    # Level 1 — T. Categorías avanzada (2)
    ("higher-cat",      "Cat. Superiores",     1, "Categorías",     "#ce93d8"),
    ("homol-cat",       "Álg. Hom. Categórica",1, "Categorías",     "#ce93d8"),
    # Level 1 — Computación (4)
    ("computability",   "Computabilidad",      1, "Computación",    "#80cbc4"),
    ("complexity",      "Complejidad",         1, "Computación",    "#80cbc4"),
    ("algo-analysis",   "Análisis de Alg.",    1, "Computación",    "#80cbc4"),
    ("formal-verif",    "Verif. Formal",       1, "Computación",    "#80cbc4"),
    # Level 1 — Optimización (3)
    ("convex-opt",      "Optim. Convexa",      1, "Optimización",   "#bcaaa4"),
    ("discrete-opt",    "Optim. Discreta",     1, "Optimización",   "#bcaaa4"),
    ("variational",     "Métodos Variacional.", 1, "Optimización",   "#bcaaa4"),
    # Level 1 — Tácticas Lean (9)
    ("tactic-simp",     "simp",                1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-ring",     "ring",                1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-omega",    "omega",               1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-linarith", "linarith",            1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-exact",    "exact",               1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-apply",    "apply",               1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-induction","induction",           1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-aesop",    "aesop",               1, "Tácticas Lean",  "#f48fb1"),
    ("tactic-calc",     "calc",                1, "Tácticas Lean",  "#f48fb1"),
    # Level 2 — Estrategias de prueba (6)
    ("strat-backward",  "Hacia atrás",         2, "Estrategias",    "#fff59d"),
    ("strat-forward",   "Hacia adelante",      2, "Estrategias",    "#fff59d"),
    ("strat-contra",    "Contradicción",       2, "Estrategias",    "#fff59d"),
    ("strat-cases",     "Por casos",           2, "Estrategias",    "#fff59d"),
    ("strat-inductive", "Inductiva",           2, "Estrategias",    "#fff59d"),
    ("strat-construct", "Constructiva",        2, "Estrategias",    "#fff59d"),
]

# Conexiones clave (src_id, tgt_id, tipo)
EDGES = [
    # Fundamentos → dominios
    ("zfc-axioms", "group-theory", "dep"),
    ("zfc-axioms", "real-analysis", "dep"),
    ("zfc-axioms", "point-set-topo", "dep"),
    ("zfc-axioms", "elem-nt", "dep"),
    ("zfc-axioms", "prob-theory", "dep"),
    ("category-basics", "functors", "dep"),
    ("functors", "nat-trans", "dep"),
    ("nat-trans", "limits", "dep"),
    ("limits", "higher-cat", "dep"),
    ("fol-deduction", "model-theory", "dep"),
    ("fol-deduction", "proof-theory", "dep"),
    ("type-theory", "hott", "dep"),
    ("type-theory", "lean-kernel", "dep"),
    # Álgebra
    ("group-theory", "ring-theory", "dep"),
    ("ring-theory", "field-theory", "dep"),
    ("ring-theory", "module-theory", "dep"),
    ("module-theory", "comm-algebra", "dep"),
    ("comm-algebra", "homological-alg", "dep"),
    ("homological-alg", "repres-theory", "dep"),
    # Geometría
    ("euclidean-geo", "diff-geo", "dep"),
    ("alg-geo", "homological-alg", "dep"),   # cross
    ("diff-geo", "symplectic-geo", "dep"),
    # Análisis → topología
    ("real-analysis", "complex-analysis", "dep"),
    ("real-analysis", "func-analysis", "dep"),
    ("func-analysis", "operator-theory", "dep"),
    ("point-set-topo", "alg-topology", "dep"),
    ("alg-topology", "homotopy-theory", "dep"),
    ("homotopy-theory", "diff-topology", "dep"),
    # Lógica → computación
    ("proof-theory", "formal-verif", "dep"),
    ("proof-theory", "computability", "dep"),
    ("computability", "complexity", "dep"),
    # HoTT ↔ homotopy (traducción)
    ("hott", "homotopy-theory", "trans"),
    # Homological algebra ↔ topology (analogía)
    ("homological-alg", "alg-topology", "analogy"),
    # Lean tácticas → estrategias
    ("lean-kernel", "tactic-simp", "dep"),
    ("lean-kernel", "tactic-ring", "dep"),
    ("lean-kernel", "tactic-omega", "dep"),
    ("lean-kernel", "tactic-exact", "dep"),
    ("tactic-simp", "strat-forward", "dep"),
    ("tactic-exact", "strat-backward", "dep"),
    ("tactic-induction", "strat-inductive", "dep"),
]

# Índices

PALETTE = {
    "Fundamentos":   "#ef5350",
    "Álgebra":       "#42a5f5",
    "Geometría":     "#66bb6a",
    "Análisis":      "#ffa726",
    "Topología":     "#ab47bc",
    "Lógica":        "#26c6da",
    "T. Números":    "#ef9a9a",
    "Combinatoria":  "#a5d6a7",
    "Probabilidad":  "#ffcc80",
    "Categorías":    "#ce93d8",
    "Computación":   "#80cbc4",
    "Optimización":  "#bcaaa4",
    "Tácticas Lean": "#f48fb1",
    "Estrategias":   "#fff59d",
    # Sin entrada propia caia en el azul por defecto, indistinguible de Álgebra
    "T. Conjuntos":  "#9fa8da",
}

BG = "#0d1117"
FG = "#c9d1d9"

plt.rcParams.update({
    "figure.facecolor": BG, "axes.facecolor": BG,
    "text.color": FG, "axes.labelcolor": FG,
    "xtick.color": FG, "ytick.color": FG,
    "axes.edgecolor": "#21262d",
    "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 9,
})


# ─── GRAFO DE SKILLS ──────────────────────────────────────────────────────────


# ─── LIVE DATA HELPERS ────────────────────────────────────────────────────────

_LIVE_CMAP = {
    "algebra": "Álgebra", "geometry": "Geometría",
    "analysis": "Análisis", "topology": "Topología",
    "logic": "Lógica", "number-theory": "T. Números",
    "combinatorics": "Combinatoria", "probability": "Probabilidad",
    "category-theory": "Categorías", "computation": "Computación",
    "optimization": "Optimización", "lean-tactics": "Tácticas Lean",
    "proof-strategies": "Estrategias", "foundations": "Fundamentos",
    "set-theory": "T. Conjuntos",
    "SET": "Fundamentos", "CAT": "Categorías",
    "LOG": "Lógica", "TYPE": "Fundamentos",
}


def _live_cat(category_key):
    return _LIVE_CMAP.get(category_key, category_key.title() if category_key else "Fundamentos")




@st.cache_data(ttl=120, show_spinner=False)
def _grafo_vivo_datos():
    """
    Lee el grafo REAL del Nucleo y lo devuelve como dicts planos (cacheables).

    SKILLS/EDGES, las listas de arriba, son una copia hardcodeada que quedo
    obsoleta: 75 skills y 40 aristas frente a los 172 skills y 556 morfismos
    del grafo real. Solo 29 de esos 75 ids existian todavia (38%); 46 nodos
    dibujados —alg-geo, comm-algebra, point-set-topo...— ya no existen, y 143
    skills reales no se dibujaban en absoluto. Toda visualizacion construida
    sobre ellas mostraba un sistema que no es este.

    Se conservan como ultimo recurso si el Nucleo no esta disponible (por
    ejemplo al abrir la pagina antes de que arranque).
    """
    _PILAR_CAT = {"SET": "foundations", "CAT": "category-theory",
                  "LOG": "logic", "TYPE": "foundations"}
    try:
        nucleo = _get_nucleo_viz()
    except Exception:
        return None
    if nucleo is None or getattr(nucleo, "graph", None) is None:
        return None

    g = nucleo.graph
    nodos, aristas = [], []
    for sid in g.skill_ids:
        sk = g.get_skill(sid)
        if sk is None:
            continue
        cat = sk.metadata.get("category") or _PILAR_CAT.get(
            sk.pillar.name if sk.pillar else "SET", "foundations"
        )
        nodos.append({
            "id": sid,
            "name": sk.name or sid,
            "level": sk.level,
            "cn": getattr(sk, "cn", 0),
            "cat": _live_cat(cat),
        })
    for mor in g.morphisms:
        mt = mor.morphism_type.name
        if mt == "IDENTITY":
            continue
        kind = ("trans" if "TRANS" in mt
                else "analogy" if "ANALOG" in mt else "dep")
        aristas.append({"source": mor.source_id, "target": mor.target_id,
                        "kind": kind})
    return {"nodos": nodos, "aristas": aristas}


@st.cache_resource(show_spinner=False)
def _grafo_de_ficheros():
    """El grafo leído de sus ficheros, para cuando el núcleo aún no arrancó."""
    try:
        from nucleo.core import Nucleo
        from nucleo.graph.category import SkillCategory
        n = Nucleo.__new__(Nucleo)
        n._graph = SkillCategory()
        n._set_theory_pillar = None
        Nucleo._load_foundational_skills(n)
        return n._graph
    except Exception:
        return None


def _grafo_para_dibujar():
    """El grafo del núcleo que responde; si no ha arrancado, el de sus ficheros.
    Son el mismo grafo: el núcleo lo carga de esos ficheros al arrancar."""
    try:
        n = _get_nucleo_viz()
        if n is not None and getattr(n, "graph", None) is not None:
            return n.graph
    except Exception:
        pass
    return _grafo_de_ficheros()


def build_graph():
    """
    Grafo para las visualizaciones: SIEMPRE el real si el Nucleo esta vivo.

    Antes devolvia la copia estatica de SKILLS/EDGES incondicionalmente, asi
    que las pestanas de grafo, embeddings, complexificacion y traza dibujaban
    un sistema distinto del que estaba corriendo.
    """
    datos = _grafo_vivo_datos()
    G = nx.DiGraph()

    if datos is None:
        # Ultimo recurso: el Nucleo aun no esta disponible.
        for sid, name, level, cat, color in SKILLS:
            G.add_node(sid, name=name, level=level, cat=cat, color=color, cn=0)
        for src, tgt, kind in EDGES:
            G.add_edge(src, tgt, kind=kind)
        G.graph["fuente"] = "estatico"
        return G

    for n in datos["nodos"]:
        G.add_node(n["id"], name=n["name"], level=n["level"], cn=n["cn"],
                   cat=n["cat"], color=PALETTE.get(n["cat"], "#42a5f5"))
    for e in datos["aristas"]:
        if G.has_node(e["source"]) and G.has_node(e["target"]):
            G.add_edge(e["source"], e["target"], kind=e["kind"])
    G.graph["fuente"] = "vivo"
    return G


def _skills_viz():
    """
    Skills para las visualizaciones, con la MISMA forma que la lista SKILLS:
        (id, nombre, nivel, categoria, color)

    Pero tomados del grafo VIVO. Cinco funciones de esta pagina —el layout,
    los embeddings, el heatmap y las dos distribuciones— iteraban SKILLS
    directamente, asi que seguian dibujando los 75 nodos obsoletos aunque
    build_graph() ya devolviera los 172 reales. Peor: al mezclarse ambas
    fuentes saltaban KeyError ('cat-basics' en el layout, 'T. Conjuntos' en
    el heatmap) porque las posiciones y los centroides se calculaban sobre un
    conjunto de nodos distinto del que se dibujaba.
    """
    G = build_graph()
    return [
        (sid, d.get("name", sid), d.get("level", 0),
         d.get("cat", "Fundamentos"), d.get("color", "#42a5f5"))
        for sid, d in G.nodes(data=True)
    ]















# ─── ESPACIO DE EMBEDDINGS ────────────────────────────────────────────────────





# ─── ARQUITECTURA NLE ─────────────────────────────────────────────────────────

@st.cache_data(ttl=600, show_spinner=False)
def _cifras_de_la_figura() -> dict:
    """Las cifras que pinta la figura, ya escritas: las del grafo y los
    teoremas sobre los que L4 calcula sus colimites. Sin fuente, «—»."""
    c = {}
    try:
        from nucleo.cifras import cifras_del_grafo, con_miles
        c = {k: con_miles(v) for k, v in cifras_del_grafo().items()}
        import json
        from nucleo.rutas import dato
        c["teoremas_l4"] = con_miles(json.loads(dato(
            "l4_coocurrencia_verificada.json").read_text(encoding="utf-8"))["teoremas"])
    except Exception:
        pass
    # las de L0 y L1, leídas de su medición: decía «21,6 % vs 1,45 % (14,9x)»
    # escrito a mano y el fichero dice 21,5 y 14,8 (15-11-2026)
    try:
        from nucleo.cifras import factor, medida, porcentaje
        for clave, capacidad in (("l0", "clasificacion_por_palabras_clave"),
                                 ("l1", "nombres_de_mathlib_en_el_prompt")):
            real, nulo = medida(capacidad)
            if real is not None:
                c[clave] = "%s vs %s" % (porcentaje(real), porcentaje(nulo))
                c[clave + "_factor"] = factor(real, nulo)
    except Exception:
        pass
    return c


def fig_architecture():
    """Las cinco capas y la frontera de formalizacion.

    QUE CAMBIO, Y POR QUE. El diagrama anterior dibujaba una caja «GNN + PPO,
    ordena DENTRO de la cascada» que era falsa dos veces: la red esta
    degenerada —da la misma accion a las cuatro entradas de la sonda, que es
    exactamente lo que da la politica constante— y quien ordena la cascada es
    L3, un clasificador sobre la forma del objetivo. Tambien dibujaba una
    flecha de «reward» de un bucle de refuerzo que ya no corre.

    La linea vertical del centro es la FRONTERA DE FORMALIZACION: el momento
    en que existe un enunciado formal. A su izquierda el problema es de
    palabras humanas y el grafo gana; a su derecha el objeto es un tipo, y
    sobre tipos busca mejor Lean. No se eligio: aparecio al medir capacidad
    por capacidad contra su nulo.

    Cada caja lleva su cifra CON su nulo al lado. Una cifra sola no dice nada.
    """
    fig, ax = plt.subplots(figsize=(14, 8.6), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 8.6)
    ax.axis("off")

    def box(x, y, w, h, label, sublabel="", color="#1f2937",
            textcolor="#e5e7eb", fontsize=8.5, borde="#374151"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.08",
                                    facecolor=color, edgecolor=borde,
                                    linewidth=1.3, zorder=3))
        dy = 0.16 if sublabel else 0
        ax.text(x + w / 2, y + h / 2 + dy, label, ha="center", va="center",
                fontsize=fontsize, color=textcolor, fontweight="bold", zorder=4)
        if sublabel:
            ax.text(x + w / 2, y + h / 2 - 0.26, sublabel, ha="center",
                    va="center", fontsize=6.2, color="#9ca3af", zorder=4)

    def arrow(x0, y0, x1, y1, label="", color="#58a6ff", estilo="arc3,rad=0"):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5,
                                    connectionstyle=estilo))
        if label:
            ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.13, label, ha="center",
                    va="bottom", fontsize=6.3, color=color)

    ANTES, DESPUES = "#1a1a2e", "#0d1f1f"
    VERDE, AMBAR, ROJO = "#4ade80", "#fbbf24", "#f87171"

    # ── LA FRONTERA ─────────────────────────────────────────────────────────
    ax.axvline(7.55, ymin=0.135, ymax=0.93, color="#f59e0b", lw=2.2,
               linestyle=(0, (6, 3)), zorder=2)
    ax.text(7.55, 8.15, "FRONTERA DE FORMALIZACIÓN", ha="center", fontsize=8.4,
            color="#f59e0b", fontweight="bold")
    ax.text(7.55, 7.88, "existe un enunciado formal", ha="center", fontsize=6.4,
            color="#b45309")
    ax.text(3.7, 7.88, "el problema es de PALABRAS", ha="center", fontsize=7,
            color="#818cf8", style="italic")
    ax.text(11.2, 7.88, "el problema es de TIPOS", ha="center", fontsize=7,
            color="#2dd4bf", style="italic")

    # ── ANTES DE LA FRONTERA ────────────────────────────────────────────────
    box(0.2, 6.15, 1.7, 1.0, "Consulta", "castellano\no inglés",
        "#0d2137", "#60a5fa")

    box(0.2, 4.75, 1.7, 1.0, "Sintaxis", "árbol + rasgos\ndelimitadores",
        "#0b1f22", "#2dd4bf")

    # Contadas en el grafo. Decia «4 687» y «147» escritos a mano y, en L1,
    # el numero de TODOS los nodos del grafo como si fueran los curados.
    _c = _cifras_de_la_figura()

    box(2.3, 6.15, 2.5, 1.0, "L0  LENGUA",
        f"{_c.get('palabras_clave', '—')} palabras clave ES/EN\n{_c.get('l0', '—')} del nulo",
        ANTES, "#818cf8")
    box(2.3, 4.75, 2.5, 1.0, "L1  CONCEPTO",
        f"{_c.get('conceptos', '—')} curados · #check\n{_c.get('l1', '—')}  ({_c.get('l1_factor', '—')})",
        ANTES, "#818cf8", borde=VERDE)
    box(2.3, 3.35, 2.5, 1.0, "L2  TERRITORIO",
        f"{_c.get('generados', '—')} generados · alcance\nno transfiere (3 vías)",
        ANTES, "#6b6f8f")

    box(5.15, 4.75, 2.1, 1.0, "Prompt", "vocabulario verificado\n+ few-shot miniF2F",
        "#1f1107", "#fb923c")
    box(5.15, 3.35, 2.1, 1.0, "Modelo", "escribe Lean 4\nno juzga verdad",
        "#1f1107", "#fb923c")

    # El decisor gobierna las dos mitades: va abajo y cruza la frontera.
    #
    # LAS CIFRAS DEL DECISOR SE LEEN DEL DECISOR. Decía «4 apagadas por
    # perder» escrito a mano, y hoy ninguna se apaga por perder: las que
    # perdieron contra su nulo se quitaron del código (`data/descartado.json`)
    # y las apagadas lo están por no estar cableadas o por no tener medida.
    try:
        from nucleo.decisor import Contexto as _CtxA, decidir as _decA
        _dA = _decA(_CtxA())
        _sub_dec = ("corren %d de %d con Lean · %d apagadas, ninguna por perder\n"
                    "lo que perdió se quitó del código · el veredicto se LEE del fichero"
                    % (len(_dA.activas), len(_dA.activas) + len(_dA.apagadas),
                       len(_dA.apagadas)))
    except Exception:
        _sub_dec = "corre si y sólo si su medición gana a su nulo · el veredicto se LEE del fichero"
    box(2.3, 1.15, 4.95, 0.95, "DECISOR  —  gobierno por evidencia", _sub_dec,
        "#0b1f22", "#2dd4bf", fontsize=8)

    # ── DESPUÉS DE LA FRONTERA ──────────────────────────────────────────────
    box(7.95, 5.55, 2.3, 1.15, "LEAN 4  verifica",
        "la decisión sale del modelo\nocho veredictos, no dos",
        "#0d1f0d", VERDE, fontsize=9, borde=VERDE)

    box(7.95, 3.9, 2.3, 1.05, "L3  EVIDENCIA",
        "forma del objetivo → táctica\n1,57 vs 2,44 · 3,7x menos",
        DESPUES, "#2dd4bf", borde=VERDE)

    box(7.95, 2.45, 2.3, 1.0, "Cascada", "12 tácticas en UN compilado\n`first |` + `done`",
        DESPUES, "#2dd4bf")

    box(10.75, 3.9, 2.55, 1.05, "L4  LIGADURA",
        f"coocurrencia en {_c.get('teoremas_l4', '—')}\nteoremas · sin lector desde el 22-10",
        "#1a0d2e", "#6b6f8f")

    box(10.75, 5.55, 2.55, 1.15, "Veredicto",
        "verificado · parcial · refutado\nvacuo · sin_teorema · timeout…",
        "#1a1007", AMBAR)

    box(10.75, 1.3, 2.55, 1.0, "Respuesta",
        "el veredicto DELANTE\ndel texto, y el código real",
        "#1a1007", AMBAR)

    # ── FLECHAS ─────────────────────────────────────────────────────────────
    arrow(1.05, 6.15, 1.05, 5.75, "", "#2dd4bf")
    arrow(1.9, 6.65, 2.3, 6.65)
    arrow(1.9, 5.25, 2.3, 5.25, "", "#2dd4bf")
    arrow(3.55, 6.15, 3.55, 5.75, "concepto")
    arrow(3.55, 4.75, 3.55, 4.35, "área")
    arrow(4.8, 5.25, 5.15, 5.25, "nombres")
    arrow(6.2, 4.75, 6.2, 4.35)
    # LA FRONTERA SE CRUZA EN LOS DOS SENTIDOS, y ensenarlo es el punto: de
    # ida va el codigo que el modelo escribio; de vuelta, el error de Lean.
    # La reparacion es la unica pieza medida que NUNCA estropea un caso
    # (rescata 4, rompe 0), y no se veia en el diagrama anterior porque su
    # flecha no unia dos cajas: nacia y moria en el vacio.
    # Los dos sentidos comparten un corredor de 0,7 de ancho, asi que las
    # flechas se cruzan por fuerza. Lo que NO puede pasar es que sus etiquetas
    # se pisen entre si y sobre la raya de la frontera, que es lo que hacian.
    # Cada una va a un extremo del corredor, con fondo opaco para que se lea
    # por encima de la linea discontinua.
    arrow(7.25, 4.15, 8.0, 5.58, "", "#fb923c", "arc3,rad=-0.18")
    ax.annotate("", xy=(7.28, 3.55), xytext=(7.97, 5.62),
                arrowprops=dict(arrowstyle="-|>", color=ROJO, lw=1.4,
                                connectionstyle="arc3,rad=-0.30"))

    def etiqueta(x, y, txt, color):
        ax.text(x, y, txt, fontsize=6.3, color=color, ha="center", va="center",
                zorder=6, bbox=dict(boxstyle="round,pad=0.22", facecolor=BG,
                                    edgecolor=color, linewidth=0.6, alpha=0.95))

    etiqueta(7.58, 5.98, "el código\nque escribió", "#fb923c")
    etiqueta(7.58, 3.02, "y el error\nvuelve  ×2", ROJO)

    arrow(9.1, 5.55, 9.1, 4.95, "queda `sorry`", ROJO)
    arrow(9.1, 3.9, 9.1, 3.45)

    arrow(10.25, 6.1, 10.75, 6.1, "acepta", VERDE)
    arrow(10.25, 4.4, 10.75, 4.4, "qué cerró")
    arrow(12.0, 3.9, 12.0, 2.3, "explica", "#c084fc")
    arrow(12.0, 5.55, 12.0, 4.95, "", AMBAR)

    # El decisor gobierna: dos flechas finas hacia arriba, una a cada lado.
    for x in (4.0, 6.6):
        ax.annotate("", xy=(x, 3.35), xytext=(x, 2.1),
                    arrowprops=dict(arrowstyle="-|>", color="#2dd4bf", lw=1.0,
                                    linestyle="dotted"))
    ax.annotate("", xy=(8.6, 3.9), xytext=(7.27, 1.9),
                arrowprops=dict(arrowstyle="-|>", color="#2dd4bf", lw=1.0,
                                linestyle="dotted", connectionstyle="arc3,rad=0.2"))

    # ── LO QUE SE MIDIÓ Y NO ESTÁ ───────────────────────────────────────────
    ax.text(0.2, 0.55,
            "Quitado del código por su propia cifra:  enrutado neuronal (1 acción distinta "
            "contra un nulo constante de 1) · orden de cascada por área (1,262 vs 1,091) · "
            "poda por área (0,42 vs 0,93) · recuperación léxica de lemas (0,065 vs 7,78)",
            fontsize=6.4, color="#6b7280")
    ax.text(0.2, 0.25,
            "El sistema completo verifica 153 de 392 donde el modelo solo verifica 122  "
            "(fieles según el juez; McNemar exacto, p = 0,001).  El vocabulario: "
            "rescata 18, rompe 18, p = 1 — puntería, no resultado.",
            fontsize=6.6, color="#9ca3af")

    ax.set_title("Metamatemático — cinco capas y una frontera",
                 color=FG, fontsize=12.5, pad=10, fontweight="bold")
    fig.tight_layout()
    return fig


# ─── MES: COMPLEXIFICACIÓN ────────────────────────────────────────────────────





# ─── PIPELINE CR_TAC ─────────────────────────────────────────────────────────

# =============================================================================
# COLIMITES — co-conos, co-conos limite y huecos conceptuales
# =============================================================================

def _get_nucleo_viz():
    """El Núcleo compartido, del módulo sin interfaz (28-11-2026: `import app` ejecutaba
    el chat entero dentro de esta página y arrancaba un segundo Núcleo)."""
    from nucleo.arranque_de_la_app import _get_nucleo
    return _get_nucleo()


def _get_nucleo_error_viz() -> str:
    """Motivo por el que el Nucleo no arranco, si lo hay."""
    try:
        from nucleo.arranque_de_la_app import _get_nucleo_error
        return _get_nucleo_error() or ""
    except Exception:
        return ""


def _colimites_data():
    """
    Extrae del Nucleo los co-conos limite descubiertos y los huecos.

    NO se cachea con @st.cache_data a proposito: el trabajo es de milisegundos
    (el Nucleo ya esta construido) y cachearlo guardaba tambien los FALLOS —
    un None por un arranque a medias se quedaba pegado 5 minutos y la pestana
    seguia diciendo "no inicializado" mucho despues de que el Nucleo existiera.

    Returns:
        (datos, estado) donde estado es "ok" | "sin_nucleo" | "obsoleto",
        y datos es None salvo en "ok".
    """
    try:
        nucleo = _get_nucleo_viz()
    except Exception:
        return None, "sin_nucleo"
    if nucleo is None or getattr(nucleo, "graph", None) is None:
        return None, "sin_nucleo"

    # El Nucleo en memoria puede ser de una version anterior del codigo:
    # Streamlit recarga los .py al vuelo pero @st.cache_resource NO reconstruye
    # los objetos que ya cacheo. Se detecta por atributo, no por excepcion.
    if not hasattr(nucleo, "concept_gaps"):
        return None, "obsoleto"

    g = nucleo.graph
    # Se agrupa por APICE, no por componentes.
    #
    # Desde que el descubrimiento emite tambien las descomposiciones por
    # subconjunto, un mismo objeto puede ser colimite de VARIOS patrones:
    # `homological-algebra-cat` tiene 8. Deduplicando por componentes salian
    # las 8 como colimites distintos y la pestaña mostraba el mismo apice ocho
    # veces, como si el sistema hubiera descubierto ocho conceptos.
    #
    # Son ocho DESCOMPOSICIONES de uno, y que las haya es justo lo que hace
    # que se cumpla el Principio de Multiplicidad.
    _por_apice: dict = {}
    for c in nucleo._colimit_builder.all_colimits:
        pat = nucleo._pattern_manager.get_pattern(c.pattern_id)
        if not pat:
            continue
        apex = g.get_skill(c.skill_id)
        if apex is None:
            continue
        comps = tuple(sorted(pat.component_ids))
        entrada = _por_apice.get(c.skill_id)
        if entrada is None:
            _por_apice[c.skill_id] = {"pat": pat, "apex": apex,
                                      "descs": {comps}}
        else:
            entrada["descs"].add(comps)
            # se conserva la descomposicion MAS GRANDE como la principal
            if len(comps) > len(entrada["pat"].component_ids):
                entrada["pat"] = pat

    colimites = []
    for skill_id, e in _por_apice.items():
        pat, apex = e["pat"], e["apex"]
        colimites.append({
            "componentes": list(pat.component_ids),
            "descomposiciones": sorted(e["descs"], key=len, reverse=True),
            "n_descomposiciones": len(e["descs"]),
            "apex": skill_id,
            "apex_nombre": apex.name,
            "cn": getattr(apex, "cn", 0),
            "level": apex.level,
            # Espurio = una TACTICA/ESTRATEGIA aparece como colimite de
            # DOMINIOS MATEMATICOS. Que una estrategia sea el colimite de
            # tacticas (strategy-forward = join(tactic-rewrite, tactic-apply))
            # es legitimo: es la jerarquia interna del pilar de pruebas.
            "espurio": (
                skill_id.startswith(("tactic-", "strategy-"))
                and any(not x.startswith(("tactic-", "strategy-"))
                        for x in pat.component_ids)
            ),
        })
    huecos = [
        {"componentes": list(gp.component_ids),
         "n_cocones": gp.n_cocones,
         "cocones": list(gp.cocones)[:12]}
        for gp in nucleo.concept_gaps
    ]
    datos = {
        "colimites": sorted(colimites, key=lambda d: (-d["cn"], d["apex"])),
        "huecos": sorted(huecos, key=lambda d: -d["n_cocones"]),
        "hierarchy": nucleo.stats.get("hierarchy", {}),
        "nombres": {sid: (g.get_skill(sid).name if g.get_skill(sid) else sid)
                    for sid in g.skill_ids},
    }
    return datos, "ok"


def fig_cocone_diagram(componentes, apex, apex_nombre, cocones_extra, nombres):
    """
    Dibuja el co-cono limite: componentes -> apex, y el mediador unico
    apex -> X hacia cualquier otro co-cono X.

    En la categoria thin el mediador es unico automaticamente
    (thin_unique_hom, ComplexityOrder.lean), por eso se dibuja punteado.
    """
    fig, ax = plt.subplots(figsize=(11, 5.6), facecolor=BG)
    ax.set_facecolor(BG); ax.axis("off")
    ax.set_xlim(-1.2, 11.2); ax.set_ylim(-1.4, 4.6)

    n = len(componentes)
    xs = np.linspace(1.0, 6.0, max(n, 2))[:n] if n > 1 else np.array([3.5])
    y_comp, y_apex = 0.2, 2.9
    x_apex = float(np.mean(xs))

    # Componentes del patron P
    for x, cid in zip(xs, componentes):
        ax.add_patch(FancyBboxPatch((x - 0.72, y_comp - 0.28), 1.44, 0.56,
                                    boxstyle="round,pad=0.05",
                                    facecolor="#1f2937", edgecolor="#4b5563",
                                    linewidth=1.2, zorder=3))
        ax.text(x, y_comp, nombres.get(cid, cid)[:20], ha="center", va="center",
                color=FG, fontsize=7.6, zorder=4)
        ax.annotate("", xy=(x_apex, y_apex - 0.30), xytext=(x, y_comp + 0.30),
                    arrowprops=dict(arrowstyle="-|>", color="#22c55e",
                                    linewidth=1.7, shrinkA=1, shrinkB=1))

    # Apex = co-cono limite
    ax.add_patch(FancyBboxPatch((x_apex - 1.15, y_apex - 0.34), 2.30, 0.68,
                                boxstyle="round,pad=0.06",
                                facecolor="#166534", edgecolor="#22c55e",
                                linewidth=2.0, zorder=3))
    ax.text(x_apex, y_apex, apex_nombre[:24], ha="center", va="center",
            color="#dcfce7", fontsize=9, fontweight="bold", zorder=4)
    ax.text(x_apex, y_apex + 0.62, "co-cono LÍMITE  (colim P)", ha="center",
            color="#22c55e", fontsize=8, zorder=4)

    # Otros co-conos + mediador unico
    if cocones_extra:
        ys = np.linspace(3.9, 0.2, min(len(cocones_extra), 4))
        for y, xid in zip(ys, cocones_extra[:4]):
            ax.add_patch(FancyBboxPatch((8.5, y - 0.24), 2.3, 0.48,
                                        boxstyle="round,pad=0.04",
                                        facecolor="#161b22", edgecolor="#30363d",
                                        linewidth=1.0, zorder=3))
            ax.text(9.65, y, nombres.get(xid, xid)[:22], ha="center", va="center",
                    color="#9ca3af", fontsize=7.2, zorder=4)
            ax.annotate("", xy=(8.45, y), xytext=(x_apex + 1.2, y_apex),
                        arrowprops=dict(arrowstyle="-|>", color="#f59e0b",
                                        linewidth=1.3, linestyle=(0, (4, 2)),
                                        shrinkA=2, shrinkB=2))
        ax.text(9.65, 4.32, "otros co-conos", ha="center",
                color="#9ca3af", fontsize=8)
        ax.text((x_apex + 9.0) / 2, y_apex + 0.30, "∃! mediador",
                ha="center", color="#f59e0b", fontsize=7.6, style="italic")

    ax.text(x_apex, -1.05, "patrón P", ha="center", color="#6b7280", fontsize=8)
    fig.tight_layout()
    return fig


def fig_pipeline():
    """El recorrido real de una consulta, tal y como lo ejecuta `Nucleo.process`.

    QUE FALTABA, Y POR QUE IMPORTABA
    --------------------------------
    El diagrama anterior ya ponia a Lean EN MEDIO —eso estaba bien— pero se
    dejaba fuera cuatro cosas que no son adorno:

      · LA FRONTERA DEL IDIOMA. Si el alumno pregunta en castellano, el resto
        del sistema NO lee su frase: lee una traduccion. Empezar el diagrama en
        «consulta del usuario» esconde el punto donde mas facil es perder el
        sentido de la pregunta, y el mas invisible de todos.

      · EL LAZO AL MODELO. Estaban dibujados `repair_imports` (mecanico) y la
        cascada (el `sorry`), y faltaba justo el que da nombre a la
        arquitectura: cuando el error es SEMANTICO, el error estructurado de
        Lean vuelve a quien escribio el codigo, maximo dos rondas, y SOLO se
        acepta el reintento si mejora. Sin esa condicion no es un lazo, es una
        deriva.

      · EL ARBOL DE VEREDICTO. El diagrama iba «LEAN VERIFICA -> SUCCESS ->
        LLM TRADUCE», que dice que compilar es demostrar. No lo es: tres de los
        ocho veredictos nombran casos en que Lean acepta el archivo y aun asi
        no se demostro lo que se pregunto.

      · EL PANEL DE EXPLICABILIDAD, que es lo unico de todo esto que el alumno
        llega a ver.
    """
    fig, ax = plt.subplots(figsize=(15.0, 12.2), facecolor=BG)
    ax.set_facecolor(BG)
    ax.set_xlim(0, 14)
    ax.set_ylim(-0.75, 12.45)
    ax.axis("off")

    VERDE, NARANJA, AZUL, MORADO, GRIS = ("#4ade80", "#fb923c", "#60a5fa",
                                          "#818cf8", "#9ca3af")
    #: lo que es LOCAL — ni llamada al modelo ni compilado de Lean
    CIAN = "#2dd4bf"
    #: la frontera del idioma, que se cruza dos veces
    IDIOMA = "#38bdf8"
    #: lo que Lean acepta y aun asi NO demuestra lo que se pregunto
    AMBAR = "#f59e0b"

    def caja(x, y, w, h, titulo, borde, relleno="#161b22", sub="",
             fs=8.4, fs_sub=6.6):
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.08",
            facecolor=relleno, edgecolor=borde, linewidth=1.4, zorder=3))
        cx = x + w / 2
        if sub:
            ax.text(cx, y + h * 0.63, titulo, ha="center", va="center",
                    fontsize=fs, color=borde, fontweight="bold", zorder=4)
            ax.text(cx, y + h * 0.25, sub, ha="center", va="center",
                    fontsize=fs_sub, color=GRIS, style="italic", zorder=4)
        else:
            ax.text(cx, y + h / 2, titulo, ha="center", va="center",
                    fontsize=fs, color=borde, fontweight="bold", zorder=4)

    def flecha(p0, p1, color=AZUL, lw=1.5, curva=0.0, ls="-"):
        ax.annotate("", xy=p1, xytext=p0, zorder=6, arrowprops=dict(
            arrowstyle="-|>", color=color, lw=lw, linestyle=ls,
            connectionstyle=f"arc3,rad={curva}", shrinkA=3, shrinkB=3))

    def etiqueta(x, y, txt, color=GRIS, fs=7.0, style="normal", ha="center"):
        ax.text(x, y, txt, ha=ha, va="center", fontsize=fs,
                color=color, style=style, zorder=7)

    # ═══ BANDA 0 — LA FRONTERA DEL IDIOMA, A LA ENTRADA ══════════════════════
    #
    # Es lo PRIMERO que le pasa a la consulta y lo que el diagrama anterior no
    # tenia. Todo el aparato es ingles: las palabras clave del grafo, los
    # 183 433 hechos de Mathlib, los ejemplos de miniF2F y el propio Lean.
    ax.add_patch(FancyBboxPatch(
        (0.30, 10.75), 13.40, 1.15, boxstyle="round,pad=0.10",
        facecolor="#0b1a24", edgecolor=IDIOMA, linewidth=1.6, zorder=1))
    etiqueta(7.00, 12.18, "① LA FRONTERA DEL IDIOMA — se cruza al entrar y al salir",
             IDIOMA, 8.8)
    caja(0.55, 10.95, 2.55, 0.68, "Consulta del alumno", IDIOMA, "#0e2230",
         sub="castellano o inglés", fs=8.0, fs_sub=6.2)
    caja(3.60, 10.95, 4.30, 0.68, "TRADUCE es → en  ·  una sola vez", IDIOMA,
         "#0e2230", sub="modelo local de 74 M · 0 € por consulta", fs=8.0,
         fs_sub=6.2)
    caja(8.40, 10.95, 5.05, 0.68, "la notación se extrae y se restituye", IDIOMA,
         "#0e2230", sub="sin proteger, `\\sin x` → `\\without x`", fs=8.0,
         fs_sub=6.2)
    flecha((3.10, 11.29), (3.60, 11.29), IDIOMA)
    flecha((7.90, 11.29), (8.40, 11.29), IDIOMA)
    etiqueta(7.00, 10.58,
             "de aquí en adelante el sistema trabaja en UN idioma — lo que lee "
             "no es la frase del alumno, y por eso el panel le enseña las dos",
             GRIS, 6.4)

    # ═══ BANDA 1 — DINÁMICA GLOBAL Y LO QUE NO CUESTA NADA ═══════════════════
    caja(0.55, 9.05, 2.05, 0.85, "consulta\nya en inglés", AZUL, "#132033",
         fs=7.8)
    flecha((1.58, 10.95), (1.58, 9.90), IDIOMA)

    ax.add_patch(FancyBboxPatch(
        (2.95, 8.55), 4.75, 1.60, boxstyle="round,pad=0.10",
        facecolor="#12151d", edgecolor=MORADO, linewidth=1.6, zorder=1))
    # LOS CO-REGULADORES YA NO ESTÁN (se quitaron el 22-10-2026: no cambiaban
    # ninguna decisión en 96 consultas). El dibujo los siguió enseñando hasta
    # el 14-11-2026. Lo que decide aquí es la forma del texto y las palabras.
    etiqueta(5.32, 9.98, "② QUÉ CLASE DE TEXTO ES — lo decide su forma", MORADO, 8.2)
    caja(3.12, 9.20, 4.40, 0.60, "el área, por palabras clave", MORADO, "#1a1a2e",
         sub="sin llamar al modelo", fs=7.3, fs_sub=5.9)
    caja(3.12, 8.68, 4.40, 0.46,
         "el grafo: qué nodos activan tus palabras", MORADO, "#1a1a2e", fs=7.1)
    flecha((2.60, 9.48), (3.12, 9.50), MORADO)

    caja(8.05, 9.02, 1.80, 0.88, "¿es\nmatemática?", AZUL, "#132033", fs=7.9)
    flecha((7.70, 9.46), (8.05, 9.46), MORADO)
    caja(10.60, 9.10, 3.05, 0.70, "LLM conversacional", NARANJA, "#1f1107",
         sub="no formaliza · sin veredicto", fs=7.8, fs_sub=6.0)
    flecha((9.85, 9.46), (10.60, 9.46), NARANJA)
    etiqueta(10.22, 9.68, "no", NARANJA, 7.0)

    # lo LOCAL: cambia lo que pasa despues y no cuesta ni una llamada
    caja(8.00, 8.05, 2.55, 0.72, "PASO 0 · SINTAXIS", CIAN, "#0b1f22",
         sub="árbol · avisa delimitadores", fs=7.1, fs_sub=5.3)
    caja(10.90, 8.05, 2.75, 0.72, "DECISOR", CIAN, "#0b1f22",
         sub="qué corre, por medición", fs=7.1, fs_sub=5.3)
    flecha((10.55, 8.41), (10.90, 8.41), CIAN)
    etiqueta(11.35, 8.95, "LOCALES: ni llamada al modelo ni compilado", GRIS, 5.8)
    flecha((8.95, 9.02), (9.25, 8.77), AZUL)
    etiqueta(9.52, 8.95, "sí", VERDE, 7.4)

    # ═══ BANDA 2 — EL LAZO ═══════════════════════════════════════════════════
    ax.add_patch(FancyBboxPatch(
        (0.30, 2.95), 13.40, 4.75, boxstyle="round,pad=0.12",
        facecolor="#0e1a12", edgecolor=VERDE, linewidth=2.0, zorder=1))
    etiqueta(7.00, 7.44,
             "③ EL LAZO — el modelo propone un paso, Lean lo evalúa, y lo que "
             "Lean dice condiciona el siguiente",
             VERDE, 9.0)
    flecha((12.28, 8.05), (12.28, 7.72), CIAN)

    caja(0.70, 5.55, 2.80, 1.05, "EL MODELO PROPONE", NARANJA, "#1f1107",
         sub="rol: formalizador, no razonador", fs=8.5, fs_sub=6.2)
    etiqueta(2.10, 6.82, "few-shot miniF2F + nombres del grafo", GRIS, 6.2)

    # LA CABECERA, QUE SON DOS COSAS Y SOLO UNA ES INERTE. El diagrama
    # anterior tenia esto como «paso 3 · el grafo elige los modulos» con un
    # solo veredicto, y al redibujarlo se perdio entero. Van las dos: el
    # modulo del nombre OFRECIDO va siempre —sin el, 282 de 284 consultas
    # reciben un nombre que Lean no resuelve— y proponer vecinos ademas de
    # esos es lo unico que midio inerte.
    # UNA SOLA CAJA CON SUS DOS MITADES DENTRO. Tres cajas apiladas en este
    # hueco se tocaban entre si y con las etiquetas de los lazos; el veredicto
    # distinto de cada mitad se ve igual de bien con dos lineas de color.
    ax.add_patch(FancyBboxPatch(
        (3.62, 5.62), 2.25, 1.00, boxstyle="round,pad=0.07",
        facecolor="#0b1f22", edgecolor=CIAN, linewidth=1.4, zorder=3))
    ax.text(4.74, 6.44, "LA CABECERA QUE VE LEAN", ha="center", va="center",
            fontsize=7.2, color=CIAN, fontweight="bold", zorder=4)
    ax.text(3.74, 6.18, "a · el módulo del nombre ofrecido", ha="left",
            va="center", fontsize=6.6, color=VERDE, zorder=4)
    ax.text(3.80, 6.01, "va siempre — sin él, 282 de 284", ha="left",
            va="center", fontsize=5.9, color=GRIS, style="italic", zorder=4)
    ax.text(3.74, 5.83, "b · si da ERROR: Mathlib entero", ha="left", va="center",
            fontsize=6.6, color=GRIS, zorder=4)
    ax.text(3.80, 5.68, "antes de pedirle nada al modelo", ha="left",
            va="center", fontsize=5.9, color=GRIS, style="italic", zorder=4)
    flecha((3.50, 6.12), (3.62, 6.12), CIAN)
    # y la reparacion de nombres, que es OTRA cosa: cualifica identificadores
    caja(3.62, 4.72, 2.25, 0.62, "cualifica nombres", CIAN, "#0b1f22",
         sub="índice de 217 419 · antes de compilar", fs=7.0, fs_sub=5.4)
    flecha((3.50, 5.03), (3.62, 5.03), CIAN)

    caja(6.15, 5.45, 3.05, 1.25, "LEAN VERIFICA", VERDE, "#0d2416",
         sub="fuente de verdad · inapelable", fs=10.2, fs_sub=7.0)
    flecha((5.87, 6.12), (6.15, 6.00), VERDE, lw=2.0)
    flecha((5.87, 5.03), (6.15, 5.70), VERDE, lw=2.0)
    etiqueta(7.67, 5.22, "lake env lean --json · Mathlib", GRIS, 6.2)

    # ── los tres lazos, por severidad ────────────────────────────────────────
    #
    # EL DEL MEDIO ES EL QUE FALTABA. `repair_imports` y la cascada ya estaban;
    # el error SEMANTICO volviendo al modelo, no.
    caja(0.75, 3.95, 2.55, 0.68, "repair_imports", AZUL, "#132033",
         sub="1 vuelta · solo si mejora", fs=7.4, fs_sub=5.8)
    flecha((6.30, 5.45), (3.30, 4.50), AZUL, curva=0.22, ls=(0, (4, 2)))
    etiqueta(4.30, 4.35, "falta un módulo", AZUL, 6.8)
    flecha((1.35, 4.63), (1.25, 5.55), AZUL, curva=0.14, ls=(0, (4, 2)))

    caja(4.35, 3.35, 3.35, 0.72, "el error VUELVE al modelo", NARANJA,
         "#1f1107", sub="máx 2 rondas · solo si mejora", fs=7.8, fs_sub=6.0)
    flecha((6.90, 5.45), (6.30, 4.07), NARANJA, curva=0.12, ls=(0, (5, 2)),
           lw=1.9)
    etiqueta(6.98, 4.72, "error semántico", NARANJA, 6.9)
    flecha((4.35, 3.71), (1.50, 5.55), NARANJA, curva=0.22, ls=(0, (5, 2)),
           lw=1.9)
    etiqueta(2.60, 3.20, "el `kind` del JSON de Lean, no una subcadena",
             NARANJA, 6.2)

    caja(9.75, 3.95, 3.25, 0.68, "las 12 tácticas, un compilado", AZUL,
         "#132033", sub="first | … | done · 7,0× más rápido", fs=7.4,
         fs_sub=5.8)
    flecha((9.00, 5.45), (10.40, 4.63), AZUL, curva=-0.18, ls=(0, (4, 2)))
    etiqueta(9.95, 5.06, "queda un `sorry`", AZUL, 6.8)
    flecha((12.70, 4.63), (12.80, 5.45), AZUL, curva=-0.16, ls=(0, (4, 2)))

    # ── el arbol de veredicto: compilar NO es demostrar ──────────────────────
    ax.add_patch(FancyBboxPatch(
        (9.90, 5.35), 3.55, 1.95, boxstyle="round,pad=0.10",
        facecolor="#131108", edgecolor=AMBAR, linewidth=1.5, zorder=2))
    etiqueta(11.67, 7.12, "ACEPTAR NO ES DEMOSTRAR", AMBAR, 7.4)
    etiqueta(11.67, 6.85, "¿la conclusión es `True`?   →  vacuo", AMBAR, 6.6)
    etiqueta(11.67, 6.58, "¿hay algún teorema?         →  sin_teorema", AMBAR, 6.6)
    etiqueta(11.67, 6.31, "¿es la negación de lo pedido? → refutado", AMBAR, 6.6)
    ax.plot([10.15, 13.20], [6.12, 6.12], color=AMBAR, lw=0.8, zorder=3)
    etiqueta(11.67, 5.88, "si sobrevive a las tres  →  VERIFICADO", VERDE, 7.4)
    etiqueta(11.67, 5.58, "ocho veredictos, no dos", GRIS, 6.2)
    flecha((9.20, 6.30), (9.90, 6.30), VERDE, lw=2.2)
    etiqueta(9.55, 6.55, "acepta", VERDE, 6.8)

    # ═══ BANDA 3 — LO QUE LLEGA AL ALUMNO ════════════════════════════════════
    caja(0.70, 1.80, 2.85, 0.80, "EL MODELO TRADUCE", NARANJA, "#1f1107",
         sub="el código que Lean aceptó", fs=8.0, fs_sub=6.0)
    # LA BAJADA RODEA POR LA DERECHA. En recto atravesaba la caja de las
    # 12 tacticas, y una flecha que cruza una caja dice que pasa por ella.
    ax.plot([13.35, 13.35], [5.35, 2.80], color=NARANJA, lw=1.5, zorder=6)
    ax.plot([13.35, 2.10], [2.80, 2.80], color=NARANJA, lw=1.5, zorder=6)
    flecha((2.10, 2.80), (2.10, 2.60), NARANJA)

    caja(4.15, 1.80, 3.20, 0.80, "vuelve a TU idioma", IDIOMA, "#0e2230",
         sub="la «pregunta original» es la tuya", fs=8.0, fs_sub=6.0)
    flecha((3.55, 2.20), (4.15, 2.20), IDIOMA)

    caja(7.95, 1.80, 3.10, 0.80, "PANEL DE EXPLICABILIDAD", CIAN, "#0b1f22",
         sub="los pasos del recorrido, y el informe", fs=7.8, fs_sub=6.0)
    flecha((7.35, 2.20), (7.95, 2.20), CIAN)
    caja(11.55, 1.80, 2.10, 0.80, "Respuesta", VERDE, "#0d2416", fs=8.2)
    flecha((11.05, 2.20), (11.55, 2.20), VERDE)
    etiqueta(4.05, 1.10, "el panel y el informe son lo único de todo esto que el "
                         "alumno llega a ver —\ny lo que NO se usó va con su motivo",
             GRIS, 6.2)

    # ── lo que Lean dice que usó, y el informe ───────────────────────────────
    #
    # AQUÍ HABÍA TRES CAJAS —«Evaluación», «Memoria MES», «Complexificación»—
    # de cosas que no le pasan a una consulta: la memoria se escribía y nadie
    # la leía, y la complexificación está aparcada. Lo que sí pasa después de
    # que Lean acepta es esto (desde el 10-11-2026): se le pregunta qué
    # constantes usó y se llevan a los nodos del grafo.
    caja(7.95, 0.55, 3.10, 0.62, "lo que usó Lean, al grafo", CIAN, "#0b1f22",
         sub="constantes y lemas → nodos", fs=7.4, fs_sub=5.8)
    flecha((9.50, 1.17), (9.50, 1.80), CIAN)
    caja(11.55, 0.55, 2.10, 0.62, "Informe en PDF", VERDE, "#0d2416", fs=7.6)
    flecha((12.60, 1.80), (12.60, 1.17), VERDE)

    # ── la nota honesta ──────────────────────────────────────────────────────
    ax.text(7.00, -0.42,
            "El orden de la cascada lo fija el TacticRanker: 0,621 de acierto "
            "contra 0,318 de responder siempre la mayoritaria, y 1,57 posiciones "
            "contra 2,44 de su nulo por frecuencia.\n"
            "El ORDEN POR ÁREA se quitó — medía 1,262 posiciones contra 1,091 "
            "del nulo «simp primero».\n"
            "Los imports son los módulos de los nombres ofrecidos; proponer "
            "módulos vecinos se quitó: 18 de 20, los mismos que un conjunto fijo.",
            ha="center", fontsize=6.8, color=AMBAR, zorder=7,
            bbox=dict(boxstyle="round", facecolor="#1c1710",
                      edgecolor="#7c5a1e", alpha=0.95))

    ax.set_title("El recorrido de una consulta — Nucleo.process()",
                 color=FG, fontsize=12.5, pad=12)
    fig.tight_layout()
    return fig


# ─── DISTRIBUCIÓN POR CATEGORÍA ──────────────────────────────────────────────

def fig_distribution():
    from collections import Counter
    _sk = _skills_viz()
    cat_counts = Counter(s[3] for s in _sk)
    cats = list(cat_counts.keys())
    counts = [cat_counts[c] for c in cats]
    colors = [PALETTE.get(c, "#42a5f5") for c in cats]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), facecolor=BG)

    # Barras horizontales
    ax1.set_facecolor(BG)
    bars = ax1.barh(cats[::-1], counts[::-1], color=[PALETTE.get(c, "#42a5f5") for c in cats[::-1]],
                    edgecolor="#21262d", linewidth=0.5, height=0.7)
    for bar, count in zip(bars, counts[::-1]):
        ax1.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2,
                 str(count), va="center", fontsize=8, color=FG)
    ax1.set_xlabel("Número de conceptos", color=FG)
    ax1.set_title("Conceptos por categoría matemática", color=FG, fontsize=10)
    ax1.tick_params(colors=FG, labelsize=8)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_edgecolor("#21262d")
    ax1.spines["bottom"].set_edgecolor("#21262d")

    # Pie chart por nivel
    ax2.set_facecolor(BG)
    level_counts = Counter(s[2] for s in _sk)
    _NOMBRE_NIVEL = {
        0: "Nivel 0\nFundamentos", 1: "Nivel 1\nRamas",
        2: "Nivel 2\nSub-áreas",   3: "Nivel 3\nSub-ramas",
    }
    _PALETA_NIVEL = ["#ef5350", "#42a5f5", "#fff59d", "#ce93d8", "#80cbc4"]
    # Los niveles se leen del grafo: la lista fija 0/1/2 dejaba fuera los 95
    # skills de L3 y el porcentaje del quesito no sumaba el sistema real.
    _niveles = sorted(level_counts)
    level_labels = [_NOMBRE_NIVEL.get(k, f"Nivel {k}") for k in _niveles]
    level_colors = [_PALETA_NIVEL[k % len(_PALETA_NIVEL)] for k in _niveles]
    wedges, texts, autotexts = ax2.pie(
        [level_counts[k] for k in _niveles],
        labels=level_labels, colors=level_colors,
        autopct="%1.0f%%", startangle=90,
        textprops={"color": FG, "fontsize": 8},
        wedgeprops={"edgecolor": BG, "linewidth": 2},
    )
    for at in autotexts:
        at.set_fontsize(9)
        at.set_color(BG)
        at.set_fontweight("bold")
    ax2.set_title("Distribución por nivel jerárquico", color=FG, fontsize=10)

    fig.tight_layout()
    return fig


# ─── MAPA DE CALOR INTER-CATEGORÍAS ──────────────────────────────────────────



# ─── TRAZA DE PRUEBA ─────────────────────────────────────────────────────────

# Mapa keyword → skill IDs activados
_KW_MAP = {
    "irracional":    ["real-analysis", "elem-nt", "zfc-axioms", "strat-contra"],
    "√2":            ["real-analysis", "elem-nt", "strat-contra"],
    "primo":         ["elem-nt", "alg-nt"],
    "prime":         ["elem-nt", "alg-nt"],
    "grupo":         ["group-theory", "category-basics"],
    "group":         ["group-theory", "category-basics"],
    "anillo":        ["ring-theory", "tactic-ring"],
    "ring":          ["ring-theory", "tactic-ring"],
    "campo":         ["field-theory"],
    "field":         ["field-theory"],
    "módulo":        ["module-theory"],
    "module":        ["module-theory"],
    "homológ":       ["homological-alg", "alg-topology"],
    "homolog":       ["homological-alg"],
    "yoneda":        ["category-basics", "functors", "nat-trans", "limits"],
    "funtor":        ["functors", "category-basics"],
    "functor":       ["functors", "category-basics"],
    "categoría":     ["category-basics"],
    "category":      ["category-basics"],
    "colímite":      ["limits", "category-basics", "functors"],
    "colimit":       ["limits", "category-basics"],
    "límite":        ["limits"],
    "limit":         ["limits"],
    "lean":          ["lean-kernel", "tactic-simp"],
    "simp":          ["tactic-simp", "lean-kernel"],
    "omega":         ["tactic-omega", "lean-kernel"],
    "linarith":      ["tactic-linarith", "lean-kernel"],
    "exact":         ["tactic-exact", "lean-kernel"],
    "apply":         ["tactic-apply", "lean-kernel"],
    "aesop":         ["tactic-aesop", "lean-kernel"],
    "calc":          ["tactic-calc", "lean-kernel"],
    "inducción":     ["tactic-induction", "strat-inductive"],
    "induction":     ["tactic-induction", "strat-inductive"],
    "nat":           ["lean-kernel", "tactic-omega", "tactic-induction"],
    "succ":          ["tactic-induction", "lean-kernel"],
    "curry":         ["type-theory", "proof-theory", "hott"],
    "howard":        ["type-theory", "proof-theory"],
    "tipos":         ["type-theory"],
    "type":          ["type-theory"],
    "hott":          ["hott", "homotopy-theory"],
    "homotop":       ["homotopy-theory", "alg-topology"],
    "diferencial":   ["diff-geo", "real-analysis"],
    "integral":      ["real-analysis", "complex-analysis"],
    "análisis":      ["real-analysis"],
    "analysis":      ["real-analysis"],
    "topolog":       ["point-set-topo", "alg-topology"],
    "contradicción": ["strat-contra"],
    "contradict":    ["strat-contra"],
    "casos":         ["strat-cases"],
    "probabilidad":  ["prob-theory"],
    "probability":   ["prob-theory"],
    "combinatoria":  ["enumerative", "graph-theory"],
    "combinat":      ["enumerative"],
    "grafo":         ["graph-theory"],
    "graph":         ["graph-theory"],
    "optimiz":       ["convex-opt", "discrete-opt"],
    "theorem":       ["proof-theory", "lean-kernel"],
    "lemma":         ["lean-kernel", "proof-theory"],
    "formal":        ["formal-verif", "lean-kernel"],
    "computab":      ["computability"],
    "demostrar":     ["strat-forward", "proof-theory"],
    "proof":         ["strat-forward", "proof-theory"],
    "prueba":        ["strat-forward", "proof-theory"],
    "backward":      ["strat-backward"],
    "hacia atrás":   ["strat-backward"],
    "constructiv":   ["strat-construct", "type-theory"],
}








# ─── INTERFAZ STREAMLIT ───────────────────────────────────────────────────────


# ═══════════════════════════════════════════════════════════════════════════
# LECTURA DE LAS MEDICIONES
# ═══════════════════════════════════════════════════════════════════════════
# Se leen los FICHEROS, no se copian los numeros. Un numero escrito a mano en
# la interfaz envejece en silencio en cuanto alguien vuelve a medir, y esta
# pagina es justo donde mas dano hace: es la que se ensena.
import json as _json
import pathlib as _pathlib

_DATOS_DIR = _pathlib.Path(_page_dir) / "data"


@st.cache_data(ttl=60)
def _leer_medicion(nombre):
    try:
        return _json.loads((_DATOS_DIR / nombre).read_text(encoding="utf-8"))
    except Exception:
        return None


def _buscar(d, ruta):
    for k in ruta:
        if d is None:
            return None
        d = d[k] if isinstance(k, int) else d.get(k)
    return d


def _coma(x, dec=2) -> str:
    return f"{x:.{dec}f}".replace(".", ",")


def _rango_x(xs) -> str:
    """«1,90×» o «entre 1,85× y 1,90×»: la razón en las tandas de barajas."""
    xs = [x for x in xs if x is not None]
    if not xs:
        return "—"
    lo, hi = _coma(min(xs)), _coma(max(xs))
    return f"{lo}×" if lo == hi else f"entre {lo}× y {hi}×"


def _rango_p(ps) -> str:
    ps = sorted({str(p).replace(".", ",") for p in ps if p is not None},
                key=lambda s: float(s.replace(",", ".")))
    return ps[0] if len(ps) == 1 else f"{ps[0]} a {ps[-1]}"


#: la regla de `scripts/nulo_estratificado.py`, dicha para el alumno
_REGLA_ESTRATIFICADA = (
    "la regla del script no lo establece: pide, en cada estandarización, que "
    "el intervalo deje fuera el 1 y que la permutación frente a las barajas lo "
    "confirme (2,5 % por cola), que las estandarizaciones coincidan y que lo "
    "hagan las tandas")


def _y(partes) -> str:
    """«a, b y c»."""
    return partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " y " + partes[-1]


def _estratificado(ne: dict, nombre: str, cola: str, estratos) -> tuple:
    """(lo que sale en cada estandarización, la lectura, cuántas tandas) del
    nulo estratificado, con las tandas extra si el fichero las trae. La
    lectura no se escribe aquí: la pone la regla del script."""
    m = ne[nombre]
    tandas = [t[nombre] for t in ne.get("tandas") or []]
    partes, todas = [], []
    for k, rotulo in estratos:
        e = m["estandarizada"][k]
        if e["veredicto"] == "sin cobertura":
            continue
        razones = (m.get("razones_entre_tandas") or {}).get(k) or [e["razon"]]
        todas += [x for x in razones if x is not None]
        ps = [e[cola]] + [t["estandarizada"][k][cola] for t in tandas]
        partes.append(f"{_rango_x(razones)} {rotulo} (p {_rango_p(ps)})")
    lect = m.get("lectura_entre_tandas") or m["lectura"]
    if lect.startswith("no establece"):
        # lo que dice la estimación, y por qué la regla no lo da por bueno
        lado = ("por debajo del azar" if todas and max(todas) < 1 else
                "por encima del azar" if todas and min(todas) > 1 else
                "a uno y otro lado del azar")
        lect = f"{lado} en la estimación, pero {_REGLA_ESTRATIFICADA}"
    return partes, lect, 1 + len(tandas)


def _nulo_estratificado(d):
    """`data/nulo_estratificado.json` —200 barajas por tanda, y las mismas
    cinco primeras que `d`—, si es del mismo grafo que `d`; si no, None.
    Con cinco barajas la media del azar no basta: la de los viajes daba 1,46×
    y con 200 da 1,77× (revisión del 11-12-2026)."""
    ne = _leer_medicion("nulo_estratificado.json")
    if not ne or not d or (ne.get("grafo") or {}).get("hash") != \
            (d.get("grafo") or {}).get("hash"):
        return None
    return ne


def _a_igualdad_de_poblacion(fb) -> str:
    """El nulo estratificado de la fibración, leído de su fichero
    (`scripts/nulo_estratificado.py`), o nada si falta o es de otro grafo.

    Las comparaciones de arriba enfrentan poblaciones distintas —los pares no
    mutuos del grafo salen de dos áreas y los de cada baraja de otras—; esta
    no: los mismos conceptos de partida, o las mismas áreas de llegada."""
    ne = _nulo_estratificado(fb)
    if not ne:
        return ""
    partes, lect, n = _estratificado(
        ne, "fibracion", "p_por_debajo",
        (("origen", "por concepto de partida"), ("destino", "por área de llegada")))
    if not partes:
        return ""
    return (" Comparados a igualdad de población, con %s de %d barajas, los "
            "levantamientos salen %s: %s." % (
                "%d tandas" % n if n > 1 else "una tanda", ne["barajas"],
                _y(partes), lect))


#: (fichero, etiqueta, ruta al valor real, ruta al nulo, mas es mejor[, ruta a
#: las tiradas del nulo]). Con tiradas, «aporta» exige que ninguna llegue al
#: valor real: una media de cinco barajas escondía que una superaba a los
#: viajes, y la tabla decía «aporta» al lado de un pie que decía lo contrario
#: (11-12-2026).
_MEDICIONES = [
    ("recuperacion_proofnet.json", "Vocabulario contra ProofNet (precisión)",
     ("resultados", "lexico", "precision"),
     ("resultados", "nulo", "precision"), True),
    ("premisas_sin_simp.json", "Selección de premisas (precisión)",
     ("global", "HIBRIDO", "precision"),
     ("global", "nulo", "precision"), True),
    ("tactic_ranker_report.json", "TacticRanker (acierto)",
     ("accuracy",), ("baseline_mayoritaria",), True),
    ("sintaxis_falsos_positivos.json", "Revisión de sintaxis (caza)",
     ("tasa_caza",), ("nulo_moneda",), True),
    ("sintaxis_de_consulta_contra_lemas.json",
     "Rasgos del árbol + n-gramas (cobertura)",
     ("resultados", "las dos", 0), ("resultados", "n-gramas", 0), True),
    ("sintaxis_de_consulta_contra_lemas.json",
     "Rasgos del árbol donde el léxico falla (cobertura)",
     ("estrato_sin_lexico", "resultados", "ESTRUCTURA", 0),
     ("estrato_sin_lexico", "resultados", "nulo", 0), True),
    # EN LOS PARES NO MUTUOS desde el 11-12-2026: arreglada la condición
    # universal de `levantar`, el nulo bruto cayó al 0,08 % porque al barajar
    # las áreas el 98 % de los pares son mutuos y ahí no se levanta nada; con
    # `tasa` contra `nulo_media` esta fila decía «aporta» (3,4x) y es al revés.
    # Y CON 200 BARAJAS desde el 11-12-2026 (`scripts/nulo_estratificado.py`,
    # que comprueba que sus cinco primeras son las de los dos ficheros de
    # antes): con cinco, la media del azar de los viajes salía 9,2 % y con 200
    # sale 7,6 %.
    ("nulo_estratificado.json",
     "Fibración π : Conceptos → Áreas (levantados, en pares no mutuos, 200 barajas)",
     ("fibracion", "real", "tasa"), ("fibracion", "nulo", "tasa_media"), True,
     ("fibracion", "nulo", "tasas_por_baraja")),
    ("nulo_estratificado.json",
     "Viajes por la base directa (en pares no mutuos, 200 barajas)",
     ("viajes", "real", "tasa"), ("viajes", "nulo", "tasa_media"), True,
     ("viajes", "nulo", "tasas_por_baraja")),
]


# LAS PESTAÑAS, LAS DE LO QUE EL SISTEMA HACE (15-11-2026). Se quitaron tres:
# «Espacio de embeddings» (el sistema no busca por embeddings: el emparejador
# semántico se midió y se descartó, `data/descartado.json`), «Extensión del
# grafo» (la complexificación automática está apagada) y «Agentes» (dibujaba
# una jerarquía con ids que ya no existen). Y el mapa de calor, que comparaba
# esos embeddings.
(tab_grafo, tab_consulta, tab_recorrido, tab_capas, tab_colim, tab_sintaxis,
 tab_medic, tab_estado) = st.tabs([
    "⬡ Grafo de conceptos",
    "🔍 Tu consulta en el grafo",
    "→ Recorrido de una consulta",
    "⚙ Arquitectura · 5 capas",
    "⧉ Colímites",
    "📐 Sintaxis",
    "📊 Mediciones",
    "⊛ Estado del sistema",
])

with tab_grafo:
    _gv = _grafo_para_dibujar()
    if _gv is None:
        st.warning("No se pudo leer el grafo de conceptos. Vuelve al chat, espera "
                   "a que arranque el núcleo y regresa aquí.", icon="⚠️")
    else:
        from nucleo.utils import grafo_dot as _gd
        from nucleo.graph import subcarcaj as _sc
        from nucleo.graph.nombres_es import NOMBRES as _NOM_ES
        _meta = {s.id: (s.metadata or {}) for s in _gv.skills}
        _n_flechas = sum(1 for m in _gv.morphisms if m.source_id != m.target_id)
        st.markdown(
            "**El grafo de conceptos, por partes.** Tiene %d nodos y %d flechas entre "
            "nodos distintos: dibujados todos a la vez no se lee ninguno. Aquí se ve "
            "por partes: las áreas, y después un área por dentro con **todas** las "
            "flechas del grafo entre sus nodos, sin añadir ni quitar ninguna."
            % (len(_meta), _n_flechas))
        _vista = st.radio("Qué ver", ["Las áreas", "Un área por dentro"],
                          horizontal=True, key="_vista_grafo")
        _por_area = {}
        for _sid, _md in _meta.items():
            _por_area.setdefault(_md.get("area"), []).append(_sid)
        _areas = sorted((s for s, md in _meta.items() if md.get("sort") == "AREA"),
                        key=lambda s: _NOM_ES.get(s, s))

        def _cuenta(area_md):
            ids = _por_area.get(area_md) or []
            c = sum(1 for x in ids if (_meta[x].get("sort") or "CONCEPTO") == "CONCEPTO")
            m = sum(1 for x in ids if _meta[x].get("sort") == "MODULO")
            return c, m

        if _vista == "Las áreas":
            _nodos = []
            for _a in _areas:
                _n = _sc._nodo(_gv, _a, "")
                _c, _m = _cuenta(_meta[_a].get("area"))
                _n["nota"] = "%d conceptos · %d módulos de Mathlib" % (_c, _m) if _meta[_a].get("area") else ""
                _nodos.append(_n)
            _sub = {"nodos": _nodos, "flechas": _sc.flechas_entre(_gv, _areas)}
            st.graphviz_chart(_gd.dot_de_subcarcaj(_sub, "areas", rankdir="LR",
                                                   papel_por_clase=True),
                              use_container_width=False)
            st.caption(
                "Cada área es un nodo del grafo. Las flechas son las que el grafo "
                "tiene entre áreas: los axiomas de ZFC sostienen las áreas de "
                "Mathlib. Debajo de cada área, cuántos conceptos curados y cuántos "
                "módulos de Mathlib cuelgan de ella. " + _gd.leyenda(_sub, True))
        else:
            # Solo las áreas de verdad: los axiomas de ZFC y el núcleo de Lean
            # son nodos de área sin área, y contarles «sus» conceptos les
            # atribuía los nodos que no tienen ninguna (las tácticas, el CIC).
            _opciones = [a for a in _areas if _meta[a].get("area")
                         and sum(_cuenta(_meta[a].get("area"))) > 0]

            def _rotulo_area(a):
                c, m = _cuenta(_meta[a].get("area"))
                return "%s — %d %s, %d %s" % (
                    _NOM_ES.get(a, a).replace("Área · ", ""),
                    c, "concepto" if c == 1 else "conceptos",
                    m, "módulo" if m == 1 else "módulos")

            _sel = st.selectbox(
                "Área", _opciones, format_func=_rotulo_area,
                index=_opciones.index("area-algebra") if "area-algebra" in _opciones else 0,
                key="_area_grafo")
            _con_mod = st.checkbox("Incluir los módulos de Mathlib del área", value=False,
                                   key="_area_con_modulos")
            _ids = [x for x in (_por_area.get(_meta[_sel].get("area")) or [])
                    if (_meta[x].get("sort") or "CONCEPTO") == "CONCEPTO"
                    or (_con_mod and _meta[x].get("sort") == "MODULO")]
            if not _ids:
                st.info("Esta área no tiene conceptos curados: sus nodos son módulos de "
                        "Mathlib. Marca la casilla de arriba para verlos.")
            else:
                _dot, _sub = _gd.dot_del_grafo(_gv, _ids, "area")
                if len(_ids) > 20:
                    _dot = _dot.replace("rankdir=TB", "rankdir=LR", 1)
                st.graphviz_chart(_dot, use_container_width=False)
                _dentro = set(_ids)
                _fuera = sum(1 for m in _gv.morphisms
                             if m.source_id != m.target_id
                             and ((m.source_id in _dentro) != (m.target_id in _dentro))
                             and m.morphism_type.name != "IDENTITY")
                st.caption(
                    "%d nodos y las %d flechas que el grafo tiene entre ellos. "
                    "No se dibujan: el nodo del área (del que cuelgan todos), las %d "
                    "flechas que salen hacia nodos de otras áreas o hacia tácticas. "
                    % (len(_ids), len(_sub["flechas"]), _fuera) + _gd.leyenda(_sub, True))
                with st.expander("Los nodos de esta vista, en lista"):
                    st.dataframe([{"nodo": n["es"], "identificador": n["id"],
                                   "clase": _gd.PAPELES.get(n["clase"], ("", "", n["clase"]))[2]}
                                  for n in _sub["nodos"]], width="stretch", hide_index=True)
        if _cq:
            st.info("Lo que tocó tu consulta está en la pestaña **🔍 Tu consulta en el grafo**.")

with tab_capas:
    st.markdown(
        "**Las cinco capas y la frontera de formalización.** La línea naranja "
        "del centro es lo que hay que mirar: a su izquierda el problema es de "
        "**palabras** y el grafo gana; a su derecha ya es un **tipo**, y sobre "
        "tipos busca mejor Lean. No se eligió — apareció al medir cada "
        "capacidad contra su modelo nulo."
    )
    try:
        with st.spinner("Generando arquitectura..."):
            fig = fig_architecture()
        st.pyplot(fig, width="stretch")
        plt.close(fig)
    except Exception as _e:
        st.error(f"Error al renderizar arquitectura: {_e}")

with tab_recorrido:
    st.markdown("**Flujo de una consulta** — desde el texto del alumno hasta la "
                "respuesta, el panel de explicabilidad y el informe en PDF. Cada caja "
                "es un paso que el código da hoy.")
    try:
        with st.spinner("Generando el recorrido..."):
            fig = fig_pipeline()
        st.pyplot(fig, width="stretch")
        plt.close(fig)
    except Exception as _e:
        st.error(f"Error al dibujar el recorrido: {_e}")
    st.divider()
    st.markdown("**Cuántos nodos tiene cada categoría del grafo**")
    try:
        with st.spinner("Contando..."):
            fig = fig_distribution()
        st.pyplot(fig, width="stretch")
        plt.close(fig)
    except Exception as _e:
        st.error(f"Error al dibujar la distribución: {_e}")

with tab_estado:
    st.markdown(
        "**El sistema de hoy, en cifras que se leen del repositorio.** La red "
        "GNN+PPO que tuvo esta pestaña se retiró: aprendió una constante —la "
        "misma acción para un teorema, un saludo y código Lean—. Lo que sigue "
        "en pie, y por qué, está en «📊 Mediciones»."
    )
    col1, col2, col3, col4 = st.columns(4)
    # Cifras en vivo desde el grafo real; los literales quedaban obsoletos con
    # cada ampliacion del dominio (decian 76 con 172 nodos cargados).
    _n_skills6, _sub6 = None, ""
    try:
        _em6, _est6 = _colimites_data()
        if _em6:
            _ld6 = {int(k): v for k, v in _em6["hierarchy"].get("level_distribution", {}).items()}
            _n_skills6 = sum(_ld6.values())
            _sub6 = f"{_ld6.get(0, 0)} fundamentos + {_n_skills6 - _ld6.get(0, 0)} dominio"
    except Exception:
        pass
    if _n_skills6 is None:
        _g6 = _grafo_para_dibujar()
        _n_skills6 = len(_g6.skills) if _g6 is not None else 0
    col1.metric("Nodos del grafo", str(_n_skills6), _sub6 or None)
    try:
        from nucleo.decisor import CAPACIDADES as _CAPS6
        col2.metric("Capacidades en el decisor", str(len(_CAPS6)),
                    "cada una contra su nulo")
    except Exception:
        col2.metric("Capacidades en el decisor", "—")
    # LAS DOS CIFRAS VAN LITERALES A PROPOSITO. Intente contar las suites en
    # vivo con un glob y eso DESACTIVO el guardian: `test_ui_coherencia.py`
    # busca el patron `"Tests", "N", "M suites"` con una regex, y un f-string
    # no encaja, asi que el test pasaba a saltarse en silencio. Una cifra
    # viva que apaga su propio control es peor que una literal vigilada.
    col3.metric("Tests", "2465", "107 suites")
    col4.metric("Categorías matemáticas", "14", "4 niveles jerárquicos")


with tab_consulta:
    from nucleo.utils import grafo_dot as _gd7
    st.markdown(
        "**Tu consulta en el grafo.** Lo que la búsqueda hace con una pregunta: los "
        "mismos pasos que el chat antes de llamar al modelo —traducir al inglés, "
        "buscar en el grafo los nodos que nombran tus palabras, sus requisitos y "
        "sus tácticas, y los nombres de Mathlib que se le pasan al modelo—. Con "
        "una pregunta que ya hiciste en el chat se ve además lo que pasó después: "
        "lo que Lean usó de verdad y dónde vive en Mathlib.")
    _ult7 = st.session_state.get("ultima_explicacion") or {}
    _ultq7 = (st.session_state.get("current_query") or "").strip()
    with st.form("_form_traza", border=False):
        _txt7 = st.text_area(
            "Pregunta", value=_ultq7, height=90, label_visibility="collapsed",
            placeholder="Ej: Demuestra que todo grupo de orden primo es cíclico")
        _ok7 = st.form_submit_button("Trazar en el grafo →", type="primary")
    if _ok7 and _txt7.strip():
        _n7 = _get_nucleo_viz()
        if _n7 is None or not hasattr(_n7, "traza_de_la_busqueda"):
            st.warning("El núcleo no está listo. Vuelve al chat, espera a que arranque "
                       "y regresa: sin él no se puede enseñar lo que el sistema haría.",
                       icon="⚠️")
        else:
            with st.spinner("Traduciendo y buscando en el grafo..."):
                st.session_state["_traza7"] = _n7.traza_de_la_busqueda(_txt7.strip())
    _tr7 = st.session_state.get("_traza7")
    # LO QUE PASÓ DE VERDAD MANDA SOBRE LO QUE PASARÍA. Si el texto es el de la
    # última consulta del chat, se enseña lo que el chat guardó —con Lean—; si
    # es otro, la búsqueda sin modelo.
    if _ult7.get("grafos") and (_tr7 is None or _tr7.get("original", "") == _ultq7):
        _graf7, _entr7, _completa7 = _ult7["grafos"], _ult7.get("entrada") or {}, True
    elif _tr7:
        _graf7 = _tr7.get("grafos") or {}
        _entr7 = {"original": _tr7["original"], "leida": _tr7["leida"],
                  "traducida": _tr7["traducida"], "traductor": _tr7.get("traductor", "")}
        _completa7 = False
    else:
        _graf7 = None

    def _dibuja7(sub, titulo, pie, con_motivo=False):
        dot = _gd7.dot_de_subcarcaj(sub, "s", con_motivo=con_motivo)
        if not dot:
            return False
        st.markdown("#### " + titulo)
        st.graphviz_chart(dot, use_container_width=False)
        st.caption(pie + " " + _gd7.leyenda(sub))
        if sub.get("omitidos"):
            st.caption("No caben en el dibujo %d nodos más: %s."
                       % (len(sub["omitidos"]), ", ".join(sub["omitidos"][:10])))
        return True

    if not _graf7:
        st.info("Escribe una pregunta y pulsa **Trazar en el grafo**, o haz una "
                "consulta en el chat y vuelve aquí para verla entera.")
    else:
        if _entr7.get("traducida") and _entr7.get("leida"):
            from nucleo.explicabilidad import quien_traduce as _quien7
            st.markdown("**Escribiste:** %s  \n**Para buscar se leyó:** %s"
                        % (_entr7.get("original", ""), _entr7.get("leida", "")))
            st.caption("Lo tradujo %s.%s"
                       % (_quien7(_entr7.get("traductor", "")),
                          "" if _completa7 or _entr7.get("traductor") != "local" else
                          " Aquí no se gasta: en el chat traduce el modelo que elijas, así "
                          "que la búsqueda puede encontrar más."))
        _b7 = _graf7.get("busqueda") or {}
        if not _dibuja7(_b7, "1 · La búsqueda: lo que activaron tus palabras",
                        "Los nodos que nombran tus palabras y los que el grafo les pone "
                        "como requisito, con todas las flechas del grafo entre ellos."):
            st.info("Ningún nodo del grafo se activó con estas palabras: el modelo "
                    "trabajaría sin vocabulario del grafo.")
        _filas7 = [{"nodo": n["es"], "identificador": n["id"],
                    "nombres de Mathlib que se le pasan al modelo": ", ".join(n.get("nombres") or []) or "ninguno"}
                   for n in _b7.get("nodos") or [] if n.get("papel") == "activado"]
        if _filas7:
            st.dataframe(_filas7, width="stretch", hide_index=True)
        if _b7.get("temas"):
            st.caption("Además, de los mapas temáticos de Mathlib: " + "; ".join(
                "%s (%s)" % (k.replace("Mathlib · ", ""), ", ".join(v[:4]))
                for k, v in _b7["temas"].items()))
        _dibuja7(_graf7.get("tacticas"), "2 · De esos conceptos a las tácticas",
                 "Las tácticas de Lean a las que el grafo une cada concepto, y las "
                 "estrategias de prueba en las que entra cada táctica. Es una "
                 "sugerencia: qué táctica cierra la prueba lo decide Lean.")
        if not _completa7:
            st.info("**Lo que usó Lean** solo existe para una pregunta que pasó por "
                    "Lean. Hazla en el chat y vuelve: verás aquí lo que Lean usó de "
                    "verdad, comparado con esto, y dónde vive en Mathlib.")
        else:
            if not _dibuja7(_graf7.get("lean"), "3 · El resultado: lo que usó Lean",
                            "Los nodos que encienden las constantes del enunciado que "
                            "Lean aceptó y los lemas de su prueba; debajo de cada uno, "
                            "por qué.", con_motivo=True):
                st.caption("Lean no llegó a decir qué usó en esta consulta, o ningún "
                           "nodo del grafo nombra lo que usó.")
            _dibuja7(_graf7.get("comparacion"), "4 · Lo que se creyó y lo que pasó",
                     "Lo que activaron tus palabras frente a lo que Lean usó.")
            _dm7 = _gd7.dot_de_mathlib(_graf7.get("mathlib"))
            if _dm7:
                st.markdown("#### 5 · En Mathlib: dónde vive lo que usó Lean")
                st.graphviz_chart(_dm7, use_container_width=False)
                st.caption("Las carpetas de Mathlib que tocó la prueba; el módulo de "
                           "cada constante lo dice Lean. En verde, las carpetas que "
                           "son nodos del grafo; en gris, las que son áreas.")

with tab_colim:
    st.markdown("### ⧉ Colímites — co-conos límite y huecos conceptuales")
    st.caption(
        "El grafo **descubre** sus colímites; no los fabrica. Un co-cono sobre un "
        "patrón P es una cota superior de sus componentes; el **co-cono límite** es "
        "la minimal entre ellas — el colímite. En la categoría delgada la unicidad "
        "del mediador es automática (`thin_unique_hom`, `ComplexityOrder.lean`)."
    )

    _em, _estado = None, "sin_nucleo"
    try:
        _em, _estado = _colimites_data()
    except Exception as _e:
        st.error(f"No se pudo leer el estado de los colímites: {_e}")

    if _estado == "obsoleto":
        st.warning(
            "**Reinicia la aplicación para ver esta vista.** "
            "El Núcleo en memoria se creó con una versión anterior del código y "
            "`@st.cache_resource` no lo reconstruye al recargar la página. "
            "Cierra la app y vuelve a abrirla desde el acceso directo "
            "*Metamatemático*, o pulsa «Clear cache» en el menú ⋮ de Streamlit.",
            icon="🔄",
        )
    elif _estado == "sin_nucleo":
        _err = _get_nucleo_error_viz()
        st.warning(
            "**El Núcleo no está disponible en esta página.** "
            "Vuelve al chat, espera a que arranque, y regresa aquí.",
            icon="⚠️",
        )
        if _err:
            with st.expander("Motivo del fallo de arranque"):
                st.code(_err[-3000:], language="text")
        if st.button("Reintentar", key="_retry_emerg"):
            st.rerun()
    else:
        _h = _em["hierarchy"]
        _legit = [c for c in _em["colimites"] if not c["espurio"]]
        _esp   = [c for c in _em["colimites"] if c["espurio"]]

        _n_desc = sum(c["n_descomposiciones"] for c in _em["colimites"])
        _multi = [c for c in _em["colimites"] if c["n_descomposiciones"] > 1]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Co-conos límite", len(_em["colimites"]),
                  delta=f"{_n_desc} descomposiciones" if _n_desc > len(_em["colimites"]) else None,
                  delta_color="off",
                  help="Objetos que SON colímite de algún patrón. Se cuentan una "
                       "vez cada uno: varios pueden tener más de una descomposición.")
        c2.metric("Profundidad cn", _h.get("max_cn", 0),
                  help="Orden de complejidad constructivo máximo. cn(J)=1+max{cn(Pi)}.")
        c3.metric("Huecos conceptuales", len(_em["huecos"]),
                  help="Patrones con co-conos pero sin co-cono límite.")
        c4.metric("Multiplicidad", len(_multi),
                  help="Objetos con MÁS DE UNA descomposición. Es la condición "
                       "necesaria para que existan enlaces complejos "
                       "(multiplicidad_necesaria_para_complejidad, Lean).")
        if _multi:
            st.caption(
                "Con más de una descomposición: "
                + ", ".join(f"`{c['apex']}` ({c['n_descomposiciones']})"
                            for c in sorted(_multi, key=lambda d: -d["n_descomposiciones"])[:3])
                + "."
            )

        # ── LO QUE EL SISTEMA HACE CON ESTO, dicho entero (15-11-2026) ───────
        #
        # La pestaña enseñaba los colímites como estructura del grafo y nada
        # más. Pero tres cosas del camino real salen de aquí, y una gasta.
        _ng = _get_nucleo_viz()
        _compuestos = 0
        try:
            _compuestos = sum(1 for s in _ng.graph.skills
                              if (s.metadata or {}).get("compuesto"))
        except Exception:
            pass
        st.info(
            "**Qué hace el sistema con los colímites.**\n\n"
            "1. Los calcula al arrancar, sobre el grafo tal como está.\n"
            "2. Marca %d %s del grafo como concepto compuesto. Si tu consulta "
            "toca un nodo vecino de uno de ellos, el compuesto y sus componentes "
            "entran en el contexto que se le pasa al modelo "
            "(`contexto_del_grafo_en_el_sistema`, que corre sin medir).\n"
            "3. Cada 5 consultas con modelo, después de responder, le pide al "
            "modelo el concepto que falta en el hueco con más co-conos y Lean lo "
            "comprueba. **Gasta una llamada al modelo y un compilado de Lean, y no "
            "está en el catálogo del decisor.**"
            % (_compuestos, "nodo" if _compuestos == 1 else "nodos"))

        st.divider()

        # ── Jerarquía: taxonomía vs construcción ─────────────────────────────
        st.markdown("#### Taxonomía curada vs. capas de colímites")
        st.caption(
            "`level` = dónde sitúan las matemáticas al concepto (lo cura el humano). "
            "`cn` = cuántas capas de colímites construyó el sistema. "
            "**Son ortogonales**: una sub-rama L3 recién declarada tiene `level=3` y `cn=0`."
        )
        _ld = {int(k): v for k, v in _h.get("level_distribution", {}).items()}
        _cd = {int(k): v for k, v in _h.get("cn_distribution", {}).items()}
        _figh, _axh = plt.subplots(1, 2, figsize=(11, 3.2), facecolor=BG)
        for _ax, _d, _t, _c in (
            (_axh[0], _ld, "level — taxonomía curada", "#60a5fa"),
            (_axh[1], _cd, "cn — capas de colímites", "#22c55e"),
        ):
            _ax.set_facecolor(BG)
            _ks = sorted(_d)
            _ax.bar([str(k) for k in _ks], [_d[k] for k in _ks], color=_c, alpha=0.85)
            _ax.set_title(_t, color=FG, fontsize=9)
            _ax.tick_params(colors="#8b949e", labelsize=8)
            for _sp in _ax.spines.values():
                _sp.set_color("#30363d")
            for _k in _ks:
                _ax.text(str(_k), _d[_k], str(_d[_k]), ha="center", va="bottom",
                         color=FG, fontsize=8)
        _figh.tight_layout()
        st.pyplot(_figh, width="stretch")
        plt.close(_figh)

        st.divider()

        # ── Co-conos límite descubiertos ─────────────────────────────────────
        st.markdown(f"#### Co-conos límite descubiertos ({len(_legit)} legítimos)")
        if not _legit:
            st.info("Aún no se ha descubierto ningún colímite.")
        else:
            _nom = _em["nombres"]
            _opts = [
                f"cn={c['cn']} · {' + '.join(_nom.get(x, x) for x in c['componentes'][:3])} → {c['apex_nombre']}"
                for c in _legit
            ]
            _sel = st.selectbox("Selecciona un colímite para ver su diagrama", _opts, key="colim_sel")
            _c = _legit[_opts.index(_sel)]

            _gap_map = {frozenset(g["componentes"]): g for g in _em["huecos"]}
            _extra = [x for x in _gap_map.get(frozenset(_c["componentes"]), {}).get("cocones", [])
                      if x != _c["apex"]]
            try:
                _figc = fig_cocone_diagram(_c["componentes"], _c["apex"],
                                           _c["apex_nombre"], _extra, _nom)
                st.pyplot(_figc, width="stretch")
                plt.close(_figc)
            except Exception as _e:
                st.error(f"Error al dibujar el co-cono: {_e}")

            st.markdown("**Todos los colímites descubiertos**")
            st.dataframe(
                [{"cn": c["cn"],
                  "componentes (patrón P)": " + ".join(_nom.get(x, x) for x in c["componentes"]),
                  "co-cono límite": c["apex_nombre"]}
                 for c in _legit],
                width="stretch", hide_index=True,
            )
            if _esp:
                with st.expander(f"⚠ {len(_esp)} colímite(s) con ápex en una táctica — revisar aristas de orden"):
                    st.caption(
                        "Una táctica o estrategia como colímite de **dominios matemáticos** "
                        "indica una arista `DEPENDENCY` mal puesta: los dominios deben "
                        "conectarse a las tácticas con `TRANSLATION`, que queda fuera del orden. "
                        "(Una estrategia como colímite de *tácticas* sí es legítima y no aparece aquí.)"
                    )
                    st.dataframe(
                        [{"componentes": " + ".join(_nom.get(x, x) for x in c["componentes"]),
                          "ápex": c["apex"]} for c in _esp],
                        width="stretch", hide_index=True,
                    )

        st.divider()

        # ── Huecos conceptuales ──────────────────────────────────────────────
        st.markdown(f"#### Huecos conceptuales ({len(_em['huecos'])})")
        st.caption(
            "Patrones con co-conos pero **ninguno minimal**: el colímite no existe en el grafo. "
            "No son errores — señalan dónde falta el concepto que unifica las componentes, "
            "o una arista de orden en la base estructural. Lo que el sistema hace con ellos: "
            "cada 5 consultas con modelo, después de responder, le pide al modelo el "
            "concepto que falta en el hueco con más co-conos y Lean lo comprueba; si no "
            "verifica, el hueco sigue abierto. Ese paso gasta una llamada al modelo y un "
            "compilado de Lean, y no está en el catálogo del decisor."
        )
        if not _em["huecos"]:
            st.success("Sin huecos: todo patrón de convergencia tiene su co-cono límite.")
        else:
            _nom = _em["nombres"]
            st.dataframe(
                [{"patrón P": " + ".join(_nom.get(x, x) for x in g["componentes"]),
                  "co-conos": g["n_cocones"],
                  "algunas cotas superiores": ", ".join(
                      _nom.get(x, x) for x in g["cocones"][:4])}
                 for g in _em["huecos"]],
                width="stretch", hide_index=True,
            )


# ═══════════════════════════════════════════════════════════════════════════
# PESTANA 10 · SINTAXIS — la consulta como arbol
# ═══════════════════════════════════════════════════════════════════════════
with tab_sintaxis:
    st.markdown("### La consulta como árbol")
    st.caption(
        "Lo que había era una regex, y una regex no puede reconocer una "
        "expresión porque una expresión es un **árbol**. Partía "
        "`(a+b)^2 = a^2 + 2ab + b^2` por la mitad y no encontraba nada en "
        "`∀x ∈ ℝ, x² ≥ 0`: el alumno que escribe con símbolos era invisible."
    )

    _q = st.text_input(
        "Escribe una consulta y mira qué ve la capa de sintaxis",
        value=_cq or "Demuestra que ∀x ∈ ℝ, x² ≥ 0",
        key="viz_sintaxis_q")

    try:
        from nucleo.sintaxis import bien_formada, extraer, revisar

        _tramos = extraer(_q)
        _d = bien_formada(_q)
        _rev = revisar(_q)

        c1, c2, c3 = st.columns(3)
        c1.metric("Tramos de notación", str(len(_tramos)))
        c2.metric("¿Bien formada?", "sí" if _d.ok else "NO",
                  None if _d.ok else _d.fallos[0])
        _rel = next((k[4:] for k in _rev.rasgos
                     if k.startswith("rel=") and _rev.rasgos[k]), "ninguna")
        c3.metric("Relación principal", _rel)

        if _rev.aviso:
            st.warning(_rev.aviso)

        if _tramos:
            st.markdown("**Notación encontrada**")
            st.dataframe(
                [{"tramo": t.texto,
                  "desde": t.inicio, "hasta": t.fin,
                  "¿entre $...$?": "sí" if t.explicito else "no"}
                 for t in _tramos],
                width="stretch", hide_index=True)
        else:
            st.info(
                "Sin notación. **Eso no es un hueco**: dice que el enunciado "
                "está en prosa, y la prosa se recupera por otras vías. Una "
                "consulta sin fórmula está bien formada por definición.")

        if _d.ok and _d.arbol is not None:
            st.markdown("**El árbol**")
            st.code(repr(_d.arbol), language="text")

        _act = {k: v for k, v in _rev.rasgos.items() if v}
        if _act:
            st.markdown("**Rasgos del árbol** — hoy solo los mira el decisor para saber si la "
                        "consulta trae notación: ningún paso del camino servido "
                        "ofrece lemas con ellos (ver «📊 Mediciones»)")
            st.code("  ".join(sorted(str(k) for k in _act)), language="text")

    except Exception as _e:
        st.error(f"la capa de sintaxis no está disponible: {_e}")

    st.divider()
    st.markdown("#### Las dos cifras que la gobiernan")
    st.caption(
        "Sobre los 23 243 enunciados de LeanWorkbook — todos correctos: los "
        "formalizó alguien y Lean los aceptó."
    )
    try:
        _fp = _leer_medicion("sintaxis_falsos_positivos.json")
        if _fp:
            m1, m2, m3 = st.columns(3)
            m1.metric("Falsos positivos",
                      f"{100 * _fp['tasa_falsos_positivos']:.1f} %",
                      "rechaza lo que está bien")
            m2.metric("Caza de roturas", f"{100 * _fp['tasa_caza']:.1f} %",
                      "99 % si es un delimitador")
            m3.metric("Ventaja sobre el nulo",
                      f"+{100 * _fp['ventaja_sobre_nulo']:.1f} pts",
                      "contra una moneda")
            st.caption(
                "La primera versión daba **22,3 %** de falsos positivos. Las "
                "doce correcciones que lo bajaron salieron de mirar qué "
                "rechazaba: `[0,∞)`, `\\mathbb{R^+}`, el espaciado `\\;`, el "
                "guion de «Cauchy-Schwarz». El instrumento estaba mal, no los "
                "datos.")
    except Exception:
        st.info("Corre `scripts/sintaxis_falsos_positivos.py` para ver las cifras.")


# ═══════════════════════════════════════════════════════════════════════════
# PESTANA 11 · MEDICIONES — lo que corre, con su numero y su nulo
# ═══════════════════════════════════════════════════════════════════════════
with tab_medic:
    st.markdown("### Qué corre para una consulta, y por qué")
    st.caption(
        "Una capacidad se ejecuta si (1) su guarda aplica **y** (2) su "
        "evidencia gana a su **modelo nulo**. La (2) no se negocia. El "
        "veredicto se **lee** del fichero de medición en cada llamada —se "
        "guarda la ruta, no el número— así que volver a medir cambia la "
        "decisión sola."
    )

    try:
        from nucleo.decisor import (COMPILADO, Contexto, LLAMADA, LOCAL,
                                    decidir, decidir_todo)
        from nucleo.sintaxis import revisar as _rev_sx

        _qd = _cq or "Demuestra que (a+b)^2 = a^2 + 2ab + b^2"
        _ctx = Contexto(consulta=_qd, es_matematica=True,
                        rasgos=_rev_sx(_qd).rasgos)
        _plan = decidir(_ctx)
        _todo = decidir_todo(_ctx)

        st.markdown(f"Consulta evaluada: `{_qd[:90]}`")

        d1, d2, d3 = st.columns(3)
        d1.metric("Capacidades activas", str(len(_plan.activas)))
        d2.metric("Apagadas", str(len(_plan.apagadas)))
        d3.metric("Compilados de Lean",
                  str(_plan.coste[COMPILADO]),
                  f"el nulo gasta {_todo.coste[COMPILADO]}")

        def _fila(cap, corre):
            v = _plan.veredictos.get(cap.nombre)
            return {
                "capacidad": cap.nombre,
                "corre": "sí" if corre else "no",
                "coste": cap.coste,
                "real": ("—" if not v or v.real is None
                         else f"{v.real:.3f}"),
                "nulo": ("—" if not v or v.nulo is None
                         else f"{v.nulo:.3f}"),
                "por qué": _plan.motivos.get(cap.nombre, "")[:120],
            }

        st.markdown("#### El catálogo")
        st.dataframe(
            [_fila(c, True) for c in _plan.activas]
            + [_fila(c, False) for c in _plan.apagadas],
            width="stretch", hide_index=True)

        _perd = [c for c in _plan.apagadas
                 if (_plan.veredictos.get(c.nombre)
                     and _plan.veredictos[c.nombre].gana is False)]
        if _perd:
            st.warning(
                "**Apagadas porque se midieron peor que no hacerlas:** "
                + ", ".join(f"`{c.nombre}`" for c in _perd)
                + ". La más cara estaba en producción: ordenar la cascada por "
                "área hacía falta más invocaciones de Lean que probar `simp` "
                "y seguir por frecuencia.")

    except Exception as _e:
        st.error(f"el decisor no está disponible: {_e}")

    st.divider()

    # ── la fibracion ───────────────────────────────────────────────────
    st.markdown("#### El funtor existe; la fibración no")
    st.caption(
        "Que π : Conceptos → Áreas sea funtor dice que está bien definida, no "
        "que la base sirva: un funtor constante también cumple las dos leyes. "
        "La condición que sí lo dice es la de **fibración**, demostrada en "
        "`MetamathProver/CategoryFoundations/Fibracion.lean` (0 sorry)."
    )
    _fb = _leer_medicion("fibracion_del_grafo.json")
    if _fb:
        f1, f2, f3 = st.columns(3)
        f1.metric("Pares que se levantan",
                  f"{100 * _fb['tasa']:.2f} %",
                  f"{_fb['levantados']} de {_fb['pares']}")
        # EL NULO SE COMPARA EN LOS PARES NO MUTUOS (11-12-2026). El bruto
        # (`nulo_media`, 0,08 % ese dia) es bajo porque al barajar las areas el
        # 98 % de los pares son mutuos, y ahi no se levanta nada: puesto al
        # lado del 0,26 % parecia que el grafo batia al azar, y es al reves.
        # Y SE DICE CONTRA LAS BARAJAS, NO CONTRA «EL AZAR» (11-12-2026): los
        # pares no mutuos del grafo salen de dos areas (NumberTheory y
        # Computability) y los de cada baraja de otras, asi que no comparan la
        # misma poblacion; con cinco barajas, la lectura honesta es descriptiva.
        # Y CON 200 BARAJAS, si está la medición de ese grafo: con cinco, «por
        # debajo de las 5 barajas»; con 200, el real queda en el borde de lo
        # que dan (revisión del 11-12-2026).
        _nef = _nulo_estratificado(_fb)
        if _nef:
            _tf = _nef["fibracion"]["real"]["tasa"]
            _nu = _nef["fibracion"]["nulo"]
            _ts = [_t for _t in _nu["tasas_por_baraja"] if _t is not None]
            _deb = sum(1 for _t in _ts if _t <= _tf)
            f2.metric("En pares no mutuos, frente al azar",
                      f"{100 * _tf:.1f} % vs {100 * _nu['tasa_media']:.1f} %",
                      f"{_deb} de {len(_ts)} barajas quedan en ella o por debajo",
                      delta_color="off")
        elif _fb.get("nulo_en_no_mutuos") is not None:
            _tf = _fb["tasa_en_no_mutuos"]
            _nf = _fb.get("nulo_tasas_en_no_mutuos") or [_fb["nulo_en_no_mutuos"]]
            f2.metric("En pares no mutuos, frente al azar",
                      f"{100 * _tf:.1f} % vs {100 * _fb['nulo_en_no_mutuos']:.1f} %",
                      f"por debajo de las {len(_nf)} barajas" if _tf < min(_nf) else
                      f"por encima de las {len(_nf)} barajas" if _tf > max(_nf) else
                      "dentro de lo que dan las barajas", delta_color="off")
        else:
            f2.metric("Modelo nulo", f"{100 * _fb['nulo_media']:.2f} %",
                      "áreas barajadas")
        f3.metric("Morfismos que cruzan de área",
                  f"{_fb['morfismos_que_cruzan']} de "
                  f"{_fb['morfismos_de_orden']}",
                  f"generan {_fb['relaciones_entre_areas_por_clausura']} "
                  "relaciones por clausura")
        # «el 93 % de los objetos» estaba escrito a mano, sin fuente en el repo y
        # en otra unidad: lo medido es por PAR (objeto, área estrictamente por
        # debajo) y sale de la medición (27-11-2026, el recorrido de la app)
        _sin = (_fb.get("por_que_falla") or {}).get("sin soporte del area de abajo", 0)
        # decía «Peor que el azar» fijo: hasta el 11-12-2026 `levantar` no
        # probaba la condición universal con el propio objeto, y el nulo salía
        # inflado (4,0 % frente a 0,08 %). Lo que no cambia es que NO es fibración
        st.error(
            "**No es una fibración**: se levanta el "
            f"{100 * _fb['tasa']:.2f} % de los pares, y la razón está medida: esos "
            f"{_fb['morfismos_que_cruzan']} morfismos generan "
            f"{_fb['relaciones_entre_areas_por_clausura']} relaciones entre "
            "áreas al cerrar transitivamente. La base **afirma de más**: en "
            f"{_sin} de los {_fb['pares']} pares (objeto, área de abajo) "
            f"—el {100 * _sin / max(1, _fb['pares']):.1f} %— no hay ni un concepto "
            "del área de abajo por debajo del objeto.")
        # ESTA LINEA DECIA «faltan morfismos que crucen», Y EL PROPIO REPO LO
        # REFUTA. `scripts/base_no_es_un_orden.py` demuestra que la clausura
        # transitiva es monotona: una arista nueva solo puede AÑADIR
        # relaciones a la base, nunca quitarlas, y las areas ya forman una
        # componente fuertemente conexa de 21 de 23. Añadir morfismos que
        # crucen agranda la componente y EMPEORA la tasa. La pagina publicaba
        # como remedio exactamente lo contrario de lo que el script mide.
        st.caption(
            "Y **no se arregla añadiendo morfismos que crucen**: la clausura "
            "transitiva es monótona, así que una arista nueva sólo puede "
            "añadir relaciones a la base. Las áreas ya forman una componente "
            "fuertemente conexa de 21 de 23 — "
            "`scripts/base_no_es_un_orden.py` lo mide. Por eso los pares donde "
            "un levantamiento es posible (los no mutuos) salen en el grafo de "
            "las dos áreas que quedan fuera, y en cada baraja de otras: la "
            "comparación de arriba no mide la misma población y no es "
            "concluyente." + _a_igualdad_de_poblacion(_fb))
    else:
        st.info("Corre `scripts/fibracion_del_grafo.py`.")

    # ── viajar: los soportes que SI existen ─────────────────────────────
    st.markdown("##### Viajar: ¿qué sostiene a este concepto?")
    _vj = _leer_medicion("viajes.json")
    if not _vj:
        st.info("Corre `scripts/viajes_del_grafo.py`.")
    else:
        # la lectura sale de la cifra: decia «casi ninguna» fijo, y la cifra
        # ha sido 0,91x (por debajo del azar) y 1,45x con dos grafos seguidos.
        # Desde el 11-12-2026 se lee la de los pares NO mutuos: la bruta mezcla
        # los mutuos, donde no hay viaje posible y que el azar tiene a montones
        # (ese dia, 4,19x la bruta y 1,46x la comparable). Y no se llama
        # «modesta» si alguna baraja llega a la tasa del grafo: con cinco, una
        # (15,1 %) la supera, y 77 de los 161 viajes van a dos areas.
        # CON 200 BARAJAS si está la medición de ese grafo (11-12-2026): con
        # las cinco de `viajes.json` la media del azar salía 9,2 % y la razón
        # 1,46×; con 200, 7,6 % y 1,77×. Y «sin establecer», no «no se
        # distingue del azar»: que unas barajas lleguen no lo hace igual.
        _ne = _nulo_estratificado(_vj)
        if _ne:
            _nu = _ne["viajes"]["nulo"]
            _tv, _nulo_nm = _ne["viajes"]["real"]["tasa"], _nu["tasa_media"]
            _vt = _comparable = _ne["viajes"]["razon_bruta_media"]
            _nm = [_t for _t in _nu["tasas_por_baraja"] if _t is not None]
        else:
            _comparable = _vj.get("ventaja_en_no_mutuos")
            _vt = _comparable or _vj["ventaja_sobre_el_nulo"]
            _nm = _vj.get("nulo_tasas_en_no_mutuos") or []
            _tv, _nulo_nm = _vj.get("tasa_en_no_mutuos", 1.0), _vj.get("nulo_en_no_mutuos")
        _llegan = sum(1 for _t in _nm if _t >= _tv)
        if _vt < 1:
            _lect = "por debajo del azar"
        elif _llegan:
            _lect = (f"sin establecer: {_llegan} de las {len(_nm)} "
                     f"barajas {'llegan' if _llegan > 1 else 'llega'} a esa tasa")
        elif _vt < 1.2:
            _lect = "o sea casi ninguna"
        else:
            _lect = "modesta"
        _dos = sorted(((v["con_viaje"], k) for k, v in (_vj.get("por_area") or {}).items()),
                      reverse=True)[:2]
        _conc = ""
        _s2 = (_ne["viajes"]["estandarizada"]["destino"].get("sin_las_dos_de_mas_viajes")
               if _ne else None)
        if _s2:
            # de dónde sale el exceso, área a área: lo pone la medición
            _f2 = {f["estrato"]: f for f in
                   _ne["viajes"]["estandarizada"]["destino"]["por_estrato"]}
            _a, _b = (_f2[x] for x in _s2["fuera"])
            _conc = (
                f" Y el exceso lo ponen dos áreas de llegada: {_a['estrato']} "
                f"recibe {_a['observado']} viajes donde el azar daría "
                f"{_coma(_a['esperado'], 1)}, y {_b['estrato']} {_b['observado']} "
                f"donde daría {_coma(_b['esperado'], 1)}; sin ellas, "
                f"{_s2['observado']} contra {_coma(_s2['esperado'], 1)}, lo que "
                "daría el azar.")
        elif len(_dos) == 2 and _vj["con_viaje"]:
            _conc = (f" Y {_dos[0][0] + _dos[1][0]} de los {_vj['con_viaje']} van "
                     f"a solo dos áreas, {_dos[0][1]} y {_dos[1][1]}.")
        if _comparable:
            _contra = (
                f"En los pares donde un viaje es posible —los que la base no "
                f"hace mutuos—, {_coma(100 * _tv, 1)} % contra "
                f"un azar de {_coma(100 * _nulo_nm, 1)} % (media de {len(_nm)} "
                f"barajas): **{_coma(_vt)}×**, {_lect}.{_conc} La razón bruta, "
                f"{_coma(_vj['ventaja_sobre_el_nulo'])}× sobre un azar del "
                f"{_coma(100 * _vj['nulo_base_directa'])} %, la inflan los pares "
                f"mutuos: al barajar las áreas son el "
                f"{100 * _vj['nulo_fraccion_de_mutuos']:.0f} %, y en ellos no "
                "hay viaje posible con el orden de π, que no tiene ciclos. ")
        else:
            _contra = (
                f"Contra un azar de {100 * _vj['nulo_base_directa']:.1f} %, "
                f"**{_vt}×**, {_lect}. ")
        # SOLO LOS CARTESIANOS, desde el 11-12-2026. Hasta ese día se enseñaban
        # los 161 soportes con una marca en 18, y solo esos 18 son el
        # levantamiento de `EsCartesiano` (Fibracion.lean): la base directa no
        # es un preorden. Los demás quedan en `data/viajes.json` con su marca y
        # aquí se cuentan, sin lista: una lista invitaría a leerlos como viajes
        # con un teorema detrás.
        _cart = [v for v in _vj["viajes"] if v.get("cartesiano")]
        _n_cart, _otros = len(_cart), _vj["con_viaje"] - len(_cart)
        # Y EL AZAR A IGUALDAD DE POBLACIÓN (`scripts/nulo_estratificado.py`):
        # la lectura sale de la regla del script, no se escribe aquí, y solo
        # se cita si es del mismo grafo que los viajes.
        _estr = ""
        if _ne:
            _pe, _le, _nt = _estratificado(
                _ne, "viajes", "p_por_encima",
                (("origen", "por concepto de partida"),
                 ("destino", "por área de llegada"),
                 ("origen_destino", "por par de áreas")))
            if _pe:
                _estr = (
                    f"Con {'%d tandas' % _nt if _nt > 1 else 'una tanda'} de "
                    f"{_ne['barajas']} barajas y a igualdad de población —los "
                    "mismos conceptos de partida, las mismas áreas de llegada o "
                    "los mismos pares de áreas—, los soportes salen "
                    + _y(_pe) + f": {_le}. ")
        st.caption(
            "Cada viaje contesta a «¿qué parte de aquella área sostiene a este "
            "concepto?» con el **mayor** concepto de esa área que está por "
            f"debajo. Se enseñan solo los **{_n_cart}** que son levantamientos "
            "cartesianos —los que respalda `EsCartesiano` de Lean, confirmados "
            f"en la base cerrada—. La base directa da otros **{_otros}** "
            "soportes, cada uno por un camino de flechas de orden del grafo, "
            "pero no son ese levantamiento —la base directa no es un preorden— "
            "y no se enseñan como viajes. En total son "
            f"{_vj['con_viaje']} soportes en {_vj['pares']} pares que la base "
            f"promete ({_coma(100 * _vj['tasa'], 1)} %). " + _contra + _estr +
            "Nada de esto dice que el sistema sepa viajar en general.")
        _por_origen = {}
        for _v in _cart:
            _por_origen.setdefault(_v["origen"], []).append(_v)
        if _por_origen:
            _sel = st.selectbox(
                "Concepto de partida (sólo los que tienen un viaje cartesiano)",
                sorted(_por_origen), key="viaje_origen")
            if _sel:
                st.caption("vive en **%s**" % _por_origen[_sel][0]["area_origen"])
                for _v in sorted(_por_origen[_sel], key=lambda x: x["destino"]):
                    st.markdown(
                        "- hacia **%s** → lo sostiene `%s`  (%d candidatos, "
                        "se elige el mayor)"
                        % (_v["destino"], _v["soporte"], _v["candidatos"]))
        with st.expander("Los %d viajes cartesianos" % _n_cart):
            import pandas as _pd
            st.dataframe(
                _pd.DataFrame([
                    {"concepto": v["origen"], "vive en": v["area_origen"],
                     "viaja a": v["destino"], "lo sostiene": v["soporte"]}
                    for v in _cart]),
                use_container_width=True, hide_index=True)

    st.divider()

    # ── el reparto sintaxis / semantica ────────────────────────────────
    st.markdown("#### Sintaxis y semántica se reparten el trabajo")
    _est = _leer_medicion("sintaxis_de_consulta_contra_lemas.json")
    if _est and _est.get("estrato_sin_lexico"):
        _c = _est.get("complementariedad", {})
        _r = _est["estrato_sin_lexico"]["resultados"]
        _n = _est["estrato_sin_lexico"]["n"]
        st.caption(
            f"En el promedio los rasgos del árbol suman +0,8 puntos sobre los "
            f"n-gramas — poco. Pero en las **{_n} consultas donde los "
            f"n-gramas no aciertan ni un lema**, el reparto es otro."
        )
        st.dataframe(
            [{"configuración": k,
              "cobertura": f"{v[0]:.1f} %",
              "acierta alguno": f"{v[1]:.1f} %",
              "precisión": f"{v[2]:.1f} %"}
             for k, v in _r.items()],
            width="stretch", hide_index=True)
        if _c:
            st.caption(
                "Y sobre el test entero, quién acierta al menos un lema:  "
                + " · ".join(f"**{k}** {v}" for k, v in _c.items())
                + ".  La celda «sólo estructura» es exactamente lo que un "
                "promedio no puede enseñar.")
    else:
        st.info("Corre `scripts/sintaxis_de_consulta_contra_lemas.py`.")

    st.divider()

    # ── el resto de mediciones con nulo ────────────────────────────────
    st.markdown("#### Todas las mediciones con modelo nulo")
    st.caption(
        "Sin modelo nulo un porcentaje no dice nada: *61 % de acierto* suena "
        "bien hasta que se sabe que responder siempre lo mismo acierta el "
        "79 %. Todo esto se lee de `data/` al abrir la página."
    )
    _tabla = []
    for _fila in _MEDICIONES:
        _f, _et, _rr, _rn, _mej = _fila[:5]
        _dd = _leer_medicion(_f)
        if not _dd:
            continue
        _vr, _vn = _buscar(_dd, _rr), _buscar(_dd, _rn)
        if _vr is None or _vn is None:
            continue
        _gana = _vr > _vn if _mej else _vr < _vn
        # una tirada sin valor (una baraja sin pares) no llega ni deja de llegar
        _tir = [t for t in (_buscar(_dd, _fila[5]) if len(_fila) > 5 else None) or []
                if t is not None]
        _llegan = sum(1 for t in _tir if ((t >= _vr) if _mej else (t <= _vr)))
        _tabla.append({
            "qué": _et,
            "resultado": f"{_vr:.3f}",
            "modelo nulo": f"{_vn:.3f}",
            # «sin establecer» y no «no se distingue»: que algunas barajas
            # lleguen no dice que el resultado sea el del azar
            "veredicto": ("NO bate al nulo" if not _gana else
                          f"sin establecer: {_llegan} de {len(_tir)} barajas llegan"
                          if _llegan else "aporta"),
            "fichero": _f,
        })
    if _tabla:
        st.dataframe(_tabla, width="stretch", hide_index=True)
    else:
        st.info("No se pudo leer ninguna medición de `data/`.")

    # ── lo que se probó y se quitó ─────────────────────────────────────
    st.divider()
    st.markdown("#### Lo que se probó y se quitó")
    _desc = _leer_medicion("descartado.json")
    if _desc:
        st.caption(
            "Midieron peor que su modelo nulo, o no pagaban en el camino real, "
            "y su código se quitó. Queda la cifra, y el código entero en el "
            "commit que se indica: cada uno se quitó en una fecha distinta."
        )
        st.dataframe([{
            "qué hacía": c["que_hacia"],
            "resultado": c["real"],
            "modelo nulo": c["nulo"],
            "métrica": c.get("metrica") or "—",
            "commit": c["codigo_en_el_commit"],
        } for c in _desc["capacidades"]], width="stretch", hide_index=True)
