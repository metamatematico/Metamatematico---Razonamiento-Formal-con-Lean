"""
Verificador de Demostraciones y Conjeturas
==========================================
Carga un archivo .txt, .tex o .pdf con una demostración, una conjetura o un
documento entero. En el modo «Demostrar los enunciados del documento» se leen
todos sus enunciados matemáticos y cada uno se formaliza y se intenta demostrar
en Lean por separado (`nucleo/documento.py`, `Nucleo.demostrar`). En los demás
modos se formaliza un enunciado y se dice qué contestó Lean.
Que la formalización diga lo mismo que el texto no lo garantiza Lean: por eso
se enseña el enunciado que se comprobó, el rastro en el grafo y el informe.
"""
from __future__ import annotations

import logging
import os
import re
import sys
import time
from pathlib import Path

# LA CLAVE DEL .env TAMBIÉN AQUÍ (28-11-2026). Solo `app.py` cargaba el `.env`, y
# Streamlit no ejecuta `app.py` si se entra (o se recarga) directamente esta página:
# tras un reinicio de la app el campo de la clave salía vacío aunque la clave
# estuviera en `.env`. `load_dotenv` no pisa lo que ya haya en el entorno.
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except Exception:                                              # noqa: BLE001
    pass

import streamlit as st


@st.cache_data(ttl=600, show_spinner=False)
def _cifras_del_grafo() -> dict:
    """El pie de la barra lateral, contado del grafo como en app.py.

    Iba escrito a mano —«76 skills matemáticos · 14 categorías», «GNN + PPO»—:
    la GNN se quitó del código el 21-09-2026 y el grafo dejó de ser ese mucho
    antes. Si no se puede contar, el pie no da cifra: mejor un hueco que una
    cifra vieja."""
    try:
        from nucleo.cifras import cifras_del_grafo, con_miles
        return {k: con_miles(v) for k, v in cifras_del_grafo().items()}
    except Exception as e:
        logging.getLogger(__name__).warning(
            "No se pudieron contar las cifras del grafo: %s", e)
        return {}

# ─── Estilo ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ancha: aquí se compara tu frase con lo que dice Lean, lado a lado (19-12-2026: en los
   700 px de siempre, la columna «Lo que dijo Lean» quedaba fuera de la vista) */
[data-testid="stMainBlockContainer"].block-container { padding-top: 1.5rem; max-width: 1180px; }
h1, h2, h3 { color: #c9d1d9; }
.result-box {
    background: #131c2e; border: 1px solid #30363d;
    border-radius: 10px; padding: 1rem 1.2rem; margin-top: 1rem;
}
section[data-testid="stSidebar"] {
    background: #0a0a12 !important;
    border-right: 1px solid #2a2a48;
}
section[data-testid="stSidebar"] .stSelectbox label,
section[data-testid="stSidebar"] .stSlider  label,
section[data-testid="stSidebar"] .stTextInput label {
    font-size: 0.73rem;
    font-weight: 600;
    color: #5858a0;
    text-transform: uppercase;
    letter-spacing: 0.09em;
}
</style>
""", unsafe_allow_html=True)

# ─── Sidebar: configuración API (independiente del chat principal) ─────────────

_PROVIDERS = {
    "Anthropic": {
        # `claude-haiku-5-5` se ofrece desde el 13-11-2026 (es el modelo barato
        # con el que está medido el sistema); va al final para no cambiar el
        # que sale elegido en esta página.
        "models": ["claude-opus-5", "claude-sonnet-5",
                   "claude-haiku-4-5-20251001", "claude-sonnet-4-6",
                   "claude-haiku-5-5"],
        "key_label": "Anthropic API Key",
        "key_placeholder": "sk-ant-...",
        "key_help": "Obtener en console.anthropic.com",
        "env_var": "ANTHROPIC_API_KEY",
    },
    "Google AI Studio": {
        "models": ["gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-1.5-pro"],
        "key_label": "Google AI Studio API Key",
        "key_placeholder": "AIza...",
        "key_help": "Obtener gratis en aistudio.google.com",
        "env_var": "GOOGLE_API_KEY",
    },
    "Groq (gratis)": {
        "models": ["llama-3.3-70b-versatile", "gemma2-9b-it", "mixtral-8x7b-32768", "llama-3.1-8b-instant"],
        "key_label": "Groq API Key",
        "key_placeholder": "gsk_...",
        "key_help": "Obtener gratis en console.groq.com",
        "env_var": "GROQ_API_KEY",
    },
    "DeepSeek": {
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "key_label": "DeepSeek API Key",
        "key_placeholder": "sk-...",
        "key_help": "Obtener en platform.deepseek.com",
        "env_var": "DEEPSEEK_API_KEY",
    },
    "Demo (sin API key)": {
        "models": ["demo"],
        "key_label": None,
        "env_var": None,
    },
}

_PROVIDER_MAP = {
    "Google AI Studio":   "google",
    "Groq (gratis)":      "groq",
    "Anthropic":          "anthropic",
    "DeepSeek":           "deepseek",
    "Demo (sin API key)": "demo",
}

with st.sidebar:
    st.markdown("""
<div style="padding:0.8rem 0 0.5rem">
  <div style="font-family:'Space Grotesk','Inter',sans-serif;font-size:1.05rem;font-weight:800;
              letter-spacing:0.04em;
              background:linear-gradient(120deg,#e8e8ff,#b04fff,#06d6c7);
              -webkit-background-clip:text;-webkit-text-fill-color:transparent;
              background-clip:text">METAMATEMÁTICO</div>
  <div style="font-size:0.67rem;color:#5858a0;margin-top:5px;letter-spacing:0.07em;
              text-transform:uppercase;font-weight:600">🔬 Verificador</div>
</div>
""", unsafe_allow_html=True)
    st.divider()

    # Pre-seleccionar el proveedor del chat principal si está en la misma sesión
    _prov_list = list(_PROVIDERS.keys())
    _default_prov = st.session_state.get("_provider", "Anthropic")
    _default_idx = _prov_list.index(_default_prov) if _default_prov in _prov_list else 0

    v_provider = st.selectbox("Proveedor", _prov_list, index=_default_idx)
    v_cfg = _PROVIDERS[v_provider]

    v_api_key = ""
    if v_cfg["key_label"]:
        # LA CLAVE ES DE SU PROVEEDOR (27-11-2026). Se rellenaba con `_api_key`
        # —la clave del chat, fuera del proveedor que fuera— y se escribía en el
        # campo en CADA ejecución, antes de dibujarlo: lo que la persona tecleaba
        # se perdía, y con Anthropic en el chat y Groq aquí se mandaba la clave
        # de Anthropic a Groq. Ahora, como en app.py, cada proveedor tiene su
        # copia (`_apikey_persist_<proveedor>`, la misma que escribe el chat) y
        # el campo solo se siembra cuando todavía no existe.
        _persist_v = f"_apikey_persist_{v_provider}"
        _widget_v = f"_v_apikey_{v_provider}"
        if _widget_v not in st.session_state:
            _pre = st.session_state.get(_persist_v, "")
            if not _pre and v_cfg["env_var"]:
                try:
                    _pre = st.secrets.get(v_cfg["env_var"], "") or ""
                except Exception:
                    _pre = ""
                _pre = _pre or os.environ.get(v_cfg["env_var"], "")
            st.session_state[_widget_v] = _pre
        v_api_key = st.text_input(
            v_cfg["key_label"],
            type="password",
            placeholder=v_cfg["key_placeholder"],
            help=v_cfg.get("key_help", ""),
            key=_widget_v,
        )

    # EL MODELO DEL CHAT, O EL BARATO (15-11-2026). Salía el primero de la
    # lista —Opus 5, unas cincuenta veces el precio de Haiku 5.5— aunque en el
    # chat se hubiera elegido otro. El proyecto trabaja con presupuesto casi
    # nulo y está medido con Haiku 5.5.
    _modelos_v = v_cfg["models"]
    _pref_v = st.session_state.get("_model")
    _idx_v = (_modelos_v.index(_pref_v) if _pref_v in _modelos_v
              else _modelos_v.index("claude-haiku-5-5") if "claude-haiku-5-5" in _modelos_v
              else 0)
    v_model = st.selectbox("Modelo", _modelos_v, index=_idx_v)
    # EL MISMO TOPE QUE EL CHAT. Iba de 256 a 4096 con 1024 por defecto, y los
    # modelos actuales gastan ese tope en razonar y en responder juntos: con
    # 1024 la formalización salía cortada (ver el comentario en `app.py`).
    v_max_tokens = st.slider(
        "Tokens máx.", 256, 16000,
        max(256, min(16000, int(st.session_state.get("_max_tokens", 8192)))),
        256,
    )
    # La copia de cada proveedor, como en app.py: vaciar el campo la borra
    # (también de os.environ, de donde la lee el Núcleo), y `_api_key` —la del
    # chat— solo se toca si este proveedor es el mismo que el del chat.
    if v_cfg["key_label"]:
        _key_env_map = {
            "anthropic": "ANTHROPIC_API_KEY",
            "google":    "GOOGLE_API_KEY",
            "groq":      "GROQ_API_KEY",
            "deepseek":  "DEEPSEEK_API_KEY",
        }
        _env_name = _key_env_map.get(_PROVIDER_MAP.get(v_provider, ""), "")
        if v_api_key:
            st.session_state[f"_apikey_persist_{v_provider}"] = v_api_key
            if _env_name:
                os.environ[_env_name] = v_api_key
        else:
            st.session_state.pop(f"_apikey_persist_{v_provider}", None)
            if _env_name:
                os.environ.pop(_env_name, None)
        if st.session_state.get("_provider") == v_provider:
            st.session_state["_api_key"] = v_api_key

    st.divider()
    if st.button("← Volver al chat", width="stretch"):
        home = st.session_state.get("_home_page")
        if home:
            st.switch_page(home)
        else:
            st.rerun()

    st.divider()
    _cg = _cifras_del_grafo()
    st.markdown(
        '<div style="font-size:0.64rem;color:#5858a0;line-height:1.7">'
        + (f'{_cg["conceptos"]} conceptos · {_cg["objetos"]} objetos en el grafo<br>'
           if _cg else '')
        + 'Lean 4 · Mathlib</div>',
        unsafe_allow_html=True,
    )


# ─── Cabecera ────────────────────────────────────────────────────────────────

st.title("🔬 Verificador de Demostraciones")
st.markdown(
    "Carga un archivo **`.txt`**, **`.tex`** (LaTeX), **`.pdf`** o **`.lean`**. El modo "
    "**Revisar una demostración** comprueba en Lean TU prueba: paso a paso si es texto "
    "(un modelo pasa cada paso a Lean, y que diga lo mismo que tu frase no lo comprueba "
    "nadie: por eso se enseñan juntos), declaración por declaración si es Lean, y te da "
    "el análisis en PDF. Con un documento "
    "entero —un paper, unos apuntes—, el modo **Demostrar los enunciados del documento** saca "
    "sus enunciados matemáticos y formaliza y demuestra en **Lean 4** cada uno por "
    "separado. Con una sola demostración o conjetura, los demás modos la formalizan y "
    "te dicen qué contestó Lean. Lean comprueba el código, no tu texto: "
    "que el enunciado formal diga lo mismo que el tuyo lo tienes que mirar tú, y "
    "por eso se te enseña, junto con el rastro de la consulta en el grafo de "
    "conceptos, en Lean y en Mathlib. Todo eso va también en el informe en PDF."
)
st.divider()


_LATEX_ENVS = re.compile(
    r'\\begin\{(theorem|Theorem|lemma|Lemma|proposition|Proposition|'
    r'corollary|Corollary|definition|Definition|proof|Proof|'
    r'claim|Claim|conjecture|Conjecture|remark|Remark|example|Example)\*?\}'
    r'(.*?)'
    r'\\end\{\1\*?\}',
    re.DOTALL,
)


def _extract_latex_blocks(tex: str) -> list[dict]:
    blocks = []
    for m in _LATEX_ENVS.finditer(tex):
        env = m.group(1).lower()
        content = m.group(2).strip()
        if len(content) > 10:
            blocks.append({"type": env, "content": content})
    return blocks


def _strip_latex(tex: str) -> str:
    tex = re.sub(r'\\(text|mathrm|mathit|mathbf|mathbb|emph)\{([^}]+)\}', r'\2', tex)
    tex = re.sub(r'\\(label|ref|cite|footnote|index)\{[^}]*\}', '', tex)
    tex = re.sub(r'%.*', '', tex)
    tex = re.sub(r'\s+', ' ', tex)
    return tex.strip()


def _is_latex_content(text: str) -> bool:
    from nucleo.revisor.pruebas_del_documento import es_latex
    return es_latex("", text)


# ─── Nucleo — compartido con app.py via cache_resource ────────────────────────

def _get_nucleo():
    """El Núcleo compartido, del módulo sin interfaz (28-11-2026). Antes se buscaba en
    `__main__` —que no es app.py— y se acababa en `import app`: la primera vez por
    proceso, eso ejecutaba el chat entero dentro de esta página, «1 · Leer los pasos»
    terminaba con StreamlitDuplicateElementId y sin el botón «2», y quedaban dos Núcleos
    en memoria (lo destapó el agente probador)."""
    from nucleo.arranque_de_la_app import _get_nucleo as _arranque
    return _arranque()


# ─── Construcción del prompt de verificación ──────────────────────────────────

def _build_verify_prompt(content: str, filename: str, mode: str,
                         content_type: str) -> str:
    is_latex = _is_latex_content(content)
    fmt_tag  = "[LaTeX]" if is_latex else "[Texto plano]"

    # «Verificar demostración» y «Detectar errores» se quitaron el 21-11-2026: le
    # pedían al MODELO que opinara de la prueba (Lean comprobaba la formalización del
    # modelo, no la de la persona). Lo hace de verdad «Revisar una demostración».
    mode_instructions = {
        "Evaluar conjetura": (
            "El siguiente texto contiene una conjetura matemática (no demostrada). Tu tarea es:\n"
            "1. Identificar el enunciado de la conjetura.\n"
            "2. Formalizarlo en Lean 4.\n"
            "3. Intentar verificarlo con las tácticas disponibles (norm_num, ring, omega, etc.).\n"
            "4. Si Lean no puede verificarlo, explicar qué parte requeriría demostración adicional."
        ),
        "Solo formalizar en Lean 4": (
            "El siguiente texto contiene un enunciado matemático. Tu tarea es:\n"
            "1. Escribir el código Lean 4 equivalente con los imports correctos de Mathlib.\n"
            "2. Asegurarte de que la sintaxis sea válida (puedes usar `sorry` para huecos).\n"
            "3. Explicar qué representa cada línea del código generado."
        ),
    }

    instr = mode_instructions.get(mode, mode_instructions["Evaluar conjetura"])
    return (
        f"{instr}\n\n"
        f"Archivo: `{filename}` — Tipo: {content_type} {fmt_tag}\n\n"
        f"--- CONTENIDO ---\n{content}\n--- FIN DEL CONTENIDO ---"
    )


# ─── El modo documento ────────────────────────────────────────────────────────

#: lee el documento ENTERO y verifica cada enunciado por separado (17-11-2026)
_MODO_DOCUMENTO = "Demostrar los enunciados del documento"

_ICONO = {"verificado": "✅", "refutado": "🔍", "parcial": "⚠️", "no_verificado": "❌",
          "sin_teorema": "⊘", "vacuo": "⊘", "timeout": "⏱", "sin_entorno": "☁️"}


def _nucleo_listo():
    """El Núcleo, con el modelo y la clave de esta página."""
    nucleo = _get_nucleo()
    if nucleo is None:
        st.error("El Núcleo no está disponible. Recarga la aplicación.")
        st.stop()
    try:
        nucleo.reconfigure_llm(_PROVIDER_MAP.get(v_provider, "demo"), v_model,
                               v_api_key, v_max_tokens)
    except Exception as _err:
        st.warning(f"No se pudo reconfigurar el LLM: {_err}")
    return nucleo


def _conceptos_es(conceptos) -> str:
    """Los conceptos del grafo que Lean usó en un paso, con su nombre en español:
    primero los de lo que el paso DICE (su enunciado), luego los que solo salen en
    cómo Lean lo PROBÓ (21-11-2026, la vuelta por paso)."""
    from nucleo.graph.nombres_es import nombre_es
    c = conceptos or {}
    dice = sorted(c.get("enunciado") or {})
    usa = [x for x in sorted(c.get("prueba") or {}) if x not in dice]
    partes = []
    if dice:
        partes.append(", ".join(nombre_es(x) for x in dice))
    if usa:
        partes.append("para probarlo: " + ", ".join(nombre_es(x) for x in usa))
    return " · ".join(partes)


def _pinta_dibujo_de_lean(dibujo: str) -> None:
    """La prueba dentro del grafo de conceptos: lo que Lean usó, con las flechas
    curadas que hay entre esos conceptos."""
    if not dibujo:
        return
    st.markdown("**Lo que usó Lean, en el grafo de conceptos.** Cada constante de "
                "Mathlib que aparece en lo comprobado se lleva al concepto que la nombra "
                "(dos reglas exactas: el nombre en Lean de un concepto lo enciende; un "
                "lema usado en la prueba enciende los conceptos de su enunciado). "
                "Ningún modelo interviene.")
    try:
        # su ancho, sin pasar del de la columna (21-12-2026): estirado, un dibujo de un solo
        # concepto salía como una píldora de 840 px que tapaba media pantalla
        st.graphviz_chart(dibujo, width="content")
    except Exception:                                               # noqa: BLE001
        st.code(dibujo, language="dot")


def _en_md(texto) -> str:
    """Un texto que no es nuestro, dentro de Markdown: tal cual. `x_1 * x_2` salía en
    cursiva y `$…$`, como una fórmula."""
    return re.sub(r"([\\`*_{}\[\]<>()#+!|$~:-])", r"\\\1", str(texto or ""))


_MODO_REVISAR = "Revisar una demostración"


def _es_codigo_lean(texto: str, ext: str) -> bool:
    """Un `.lean`, un bloque ```lean, o un `.txt` con declaraciones de Lean."""
    import re as _re
    if ext == ".lean" or "```lean" in (texto or ""):
        return True
    return ext == ".txt" and bool(_re.search(
        r"(?m)^\s*(?:theorem|lemma|example)\b[^\n]*(?::=|\bwhere\b)", texto or "")) and \
        bool(_re.search(r"(?m)^\s*import\s+Mathlib", texto or ""))


def _clave_de_la_hoja(clave: str, hoja) -> str:
    """La del recuadro donde se corrigen: otra en cuanto cambian, para que enseñe las de ahora."""
    import hashlib
    return "_rev_hoja_texto_%s_%s" % (clave[:10], hashlib.sha1(
        hoja.para_corregir().encode("utf-8")).hexdigest()[:8])


def _clave_de_usarlas(clave: str) -> str:
    """La de la casilla con que la persona dice que las comparó."""
    return "_rev_hoja_usar_%s" % clave[:10]


def _tabla_de_definiciones(definiciones: list) -> None:
    """Cada definición aceptada, al lado de la frase del documento, y lo que conviene mirar."""
    from nucleo.revisor import presentar as _pre
    for d in definiciones:
        if not d.get("aceptada"):
            continue
        izq, der = st.columns([0.42, 0.58])
        izq.text(d.get("frase") or "— sin frase del documento")
        der.code(d.get("lean") or "", language="lean", wrap_lines=True)
        for a in _pre.avisos_de_definicion(d):
            der.caption("⚠️ %s" % a)


def _pinta_definiciones(estado: dict, clave: str, sin_modelo: bool, limpio, escribe,
                        apunta) -> None:
    """Las definiciones del documento en Lean, para compararlas y corregirlas antes de seguir
    (28-12-2026). `limpio()`: el texto del documento; `escribe(nucleo)`: pedirlas al modelo;
    `apunta(hoja)`: guardarlas en la sesión.

    SOLO SI SE PIDEN Y SE COMPARAN: que digan lo mismo que el texto no lo comprueba nadie, y en la
    medida (`hoja.MEDIDA`) no se vio que con ellas vaya mejor."""
    from nucleo.revisor import hoja as _hoja
    from nucleo.revisor import presentar as _pre
    with st.container(border=True):
        st.markdown("#### Las definiciones de tu documento, en Lean")
        if estado.get("hoja_error"):
            st.warning("%s. Puedes volver a intentarlo; sin ellas, lo que tu documento define entra "
                       "en Lean como un nombre sin definición." % estado["hoja_error"].rstrip("."))
        if not estado.get("hoja"):
            st.caption("**Es opcional.** Lo que tu documento define y Mathlib no tiene entra en Lean "
                       "como un nombre sin definición, y Lean solo puede ver cómo encajan los pasos. "
                       "Si lo pides, el modelo escribe esas definiciones en Lean, una vez para todas "
                       "las pruebas (de una a tres llamadas), y tú las comparas con tu texto. Con "
                       "ellas el sistema no añade hechos suyos, y lo que las tácticas no deciden lo "
                       "intenta demostrar el modelo.\n\n"
                       "No se hace solo porque no está demostrado que vaya mejor: %s." % _hoja.medida())
            if st.button("📐 Escribir las definiciones de mi documento",
                         key="_rev_hoja_%s" % clave[:10], disabled=sin_modelo):
                with st.spinner("Escribiendo las definiciones y comprobándolas en Lean: carga "
                                "Mathlib entera, tarda unos minutos…"):
                    escribe(_nucleo_listo())
                st.rerun()
            return
        h = _hoja.Hoja.de_dict(estado["hoja"])
        ds = h.definiciones()
        bien, mal = [d for d in ds if d["aceptada"]], [d for d in ds if not d["aceptada"]]
        if not ds:
            st.markdown("El modelo no encontró en tu documento nada que Mathlib no tenga: los pasos "
                        "se escriben con Mathlib.")
        elif len(bien) == 1:
            st.markdown("**1** definición. Lean comprobó que está bien escrita; **que diga lo mismo "
                        "que tu texto no lo comprueba nadie**: compárala antes de usarla, porque de "
                        "ella dependería todo lo demás.")
        else:
            st.markdown("**%d** definiciones. Lean comprobó que están bien escritas; **que digan lo "
                        "mismo que tu texto no lo comprueba nadie**: compáralas antes de usarlas, "
                        "porque de ellas dependería todo lo demás." % len(bien))
        if estado.get("hoja_de"):
            st.caption("Ya estaban escritas en este equipo (%s): no se ha gastado nada."
                       % estado["hoja_de"].replace("T", " ")[:16])
        con_aviso = [d["nombre"] for d in bien if _pre.avisos_de_definicion(d)]
        if con_aviso:
            st.warning("Conviene mirar sobre todo %s." % ", ".join("`%s`" % n for n in con_aviso))
        if bien:
            with st.expander("Compararlas (%d)" % len(bien), expanded=not estado.get("revisiones")):
                _tabla_de_definiciones(bien)
        if mal:
            with st.expander("Lean no aceptó %d: %s" % (
                    len(mal), "no se usa" if len(mal) == 1 else "no se usan")):
                for d in mal:
                    st.code(d["lean"], language="lean", wrap_lines=True)
                    st.caption(" ".join(str(d["error"]).split())[:400])
        if h.sin_definir:
            st.caption("El modelo contestó que con Mathlib no se puede definir: %s." % "; ".join(
                _hoja.lo_que_no_se_definio(h.sin_definir)))
        with st.expander("Corregirlas"):
            st.caption("Cambia lo que no diga lo que dice tu texto, añade las que falten o quita las "
                       "que sobren; delante de cada una, su frase entre `/--` y `-/`. Lean las "
                       "comprueba en este equipo, sin gastar API.")
            nuevo = st.text_area("Las definiciones, en Lean", height=360,
                                 label_visibility="collapsed", value=h.para_corregir(),
                                 key=_clave_de_la_hoja(clave, h))
            if st.button("🔎 Comprobar en Lean lo que he cambiado",
                         key="_rev_hoja_corrige_%s" % clave[:10]):
                try:
                    with st.spinner("Lean está leyendo tus definiciones: carga Mathlib entera, tarda "
                                    "unos minutos…"):
                        otra = _hoja.corregir(nuevo, h, limpio())
                except Exception as e:                          # noqa: BLE001
                    st.error("Lean no pudo comprobarlas: %s" % " ".join(str(e).split())[:300])
                else:
                    _hoja.guardar(otra, limpio())
                    apunta(otra)
                    st.rerun()
        if bien:
            estado["hoja_usar"] = st.checkbox(
                "%s con mi texto: comprobar los pasos con %s" % (
                    ("La he comparado", "ella") if len(bien) == 1 else ("Las he comparado", "ellas")),
                value=bool(estado.get("hoja_usar")), key=_clave_de_usarlas(clave),
                help="Sin marcarla, los pasos se comprueban como siempre y estas definiciones no se "
                     "usan. Con ella, las razones que das dentro de un paso («como n es par») no se "
                     "miran aparte.")


def _pinta_modo_revisar(texto: str, fname: str, ext: str, es_latex: bool) -> None:
    """Revisar la prueba DE LA PERSONA, no escribir otra (20-11-2026).

    POR QUÉ. «Verificar demostración» (quitado el 21-11-2026) pedía al modelo que
    opinara: Lean comprobaba la prueba que escribía el modelo, nunca la tuya. Aquí:
      · si traes Lean, se compila TAL CUAL y se dice por declaración si está
        completa, dónde falla y con qué meta, o qué hueco deja (sin modelo);
      · si traes un PDF, un LaTeX o un texto, se sacan sus enunciados con su
        prueba (sin modelo), se leen los pasos de las que marques (una
        llamada por prueba, como mucho dos; puedes corregir la lectura), otra
        llamada (como mucho dos) escribe en Lean la proposición de cada paso,
        Python monta las declaraciones y Lean dice si se sigue, si hay un
        contraejemplo o si no lo decidió (los matices, en decidir.ESTADOS);
      · al pasar la prueba a Lean, el sistema escribe hechos que el texto usa sin
        demostrarlos: cada paso dice si depende de alguno y de cuál (19-12-2026,
        `revisor/dependencias.py`; las tablas, en `revisor/presentar.py`);
      · si la persona lo pide, el modelo escribe en Lean lo que el documento define, cada
        definición al lado de su frase, y ella las compara; con ellas no hay hechos del
        sistema, y lo que las tácticas no deciden lo demuestra el modelo, si Lean acepta la
        prueba (28-12-2026, `revisor/hoja.py` y `revisor/probar.py`).
    Todo acaba en un informe en PDF. El diseño: tmp/revisor_diseno.md."""
    import hashlib
    from datetime import datetime as _dt
    import pandas as _pd_
    from nucleo import documento as _doc
    from nucleo.explicabilidad import coste_en_palabras
    from nucleo.revisor import hoja as _hoja
    from nucleo.revisor import lectura as _lec
    from nucleo.revisor import pruebas_del_documento as _pdd
    from nucleo.revisor import presentar as _pre
    from nucleo.revisor.informe import (VEREDICTO_ENUNCIADO, VEREDICTO_LEAN,
                                        VEREDICTO_PRUEBA, pdf_de_la_revision)

    st.divider()
    st.markdown("### 🧾 Revisar una demostración")
    clave = hashlib.sha1(("\0".join((fname, texto))).encode("utf-8")).hexdigest()
    estado = st.session_state.get("_rev_estado")
    if not estado or estado.get("clave") != clave:
        estado = {"clave": clave, "lean": None, "lecturas": {}, "revisiones": {}}
        st.session_state["_rev_estado"] = estado
    _momento = _dt.now()

    def _boton_pdf(revisiones: list, lean, etiqueta: str, gasto: str = "") -> None:
        def _hace():
            return pdf_de_la_revision(fname, revisiones, lean, modelo=v_model,
                                      momento=_momento, gasto=gasto)
        st.download_button(
            etiqueta, data=_hace, mime="application/pdf", on_click="ignore",
            file_name="revision_%s_%s.pdf" % (fname.replace(".", "_"),
                                              _momento.strftime("%Y%m%d_%H%M%S")),
            key="_rev_pdf_%s_%d" % (clave[:10], len(revisiones)), type="primary",
            help="El análisis y la verificación en un PDF: qué dijo Lean de cada paso o de "
                 "cada declaración, los contraejemplos, el fichero que comprobó Lean y una "
                 "sección de explicabilidad: quién hizo cada cosa, en qué orden, qué no se "
                 "hizo y por qué, y lo que costó.")

    def _pinta_explicabilidad(explic: dict, de_que: str) -> None:
        # LA EXPLICABILIDAD, TAMBIÉN EN PANTALLA (06-12-2026): la misma que la sección
        # del PDF, del mismo rastro (`revisor/explicacion.py`)
        try:
            from nucleo.utils.panel_app import pinta_explicacion
            pinta_explicacion(explic, titulo="🔍 Explicabilidad: qué hizo el sistema con %s, "
                                             "y por qué" % de_que)
        except Exception as _e:                                 # noqa: BLE001
            st.caption("Explicabilidad no disponible: %s" % _e)

    # ── EL CAMINO LEAN: sin modelo ──────────────────────────────────────────
    if _es_codigo_lean(texto, ext):
        from nucleo.revisor.lean_ajeno import ESTADOS as _EL, codigo_de, revisar_sync
        st.markdown(
            "Tu archivo trae **código Lean**: se compila **tal cual** —sin reescribirlo— y "
            "Lean dice, declaración por declaración, si está completa, en qué línea falla y "
            "con qué meta, o qué hueco (`sorry`) deja. **No usa ningún modelo ni gasta API.** "
            "Si trae algo que se ejecutaría en este ordenador al compilarlo (`#eval`, `IO`…), no "
            "se compila, y se dice qué es. "
            "Con `import Mathlib` tarda unos minutos en este equipo (medido: de 2 a 5).")
        if st.button("🔬 Comprobar en Lean", type="primary", key="_rev_lean_btn"):
            with st.spinner("Lean está compilando tu código…"):
                estado["lean"] = revisar_sync(codigo_de(texto)).a_dict()
            st.session_state["_rev_estado"] = estado
        r = estado.get("lean")
        if not r:
            return
        titulo, _c = VEREDICTO_LEAN.get(r["veredicto"], ("Revisión", "gris"))
        pinta = {"completa": st.success, "falla": st.error, "rechazada": st.error,
                 "axiomas_ajenos": st.error, "incompleta": st.warning}.get(r["veredicto"], st.info)
        pinta(r["resumen"])
        for a in r.get("avisos") or []:
            st.caption(a)
        filas = [{"Declaración": d["visible"], "Líneas": "%s–%s" % (d["linea"], d["hasta"]),
                  "Lo que dijo Lean": _EL.get(d["estado"], d["estado"]),
                  "Axiomas": ", ".join(d.get("axiomas") or []),
                  "Conceptos del grafo": _conceptos_es(d.get("conceptos"))}
                 for d in r.get("declaraciones") or []]
        if filas:
            st.dataframe(_pd_.DataFrame(filas), hide_index=True, width="stretch")
        _pinta_dibujo_de_lean(r.get("dibujo") or "")
        for e in r.get("errores") or []:
            st.markdown("**Línea %s**%s: %s" % (
                e["linea"], (" (`%s`)" % e["declaracion"]) if e.get("declaracion") else "",
                " ".join(str(e["texto"]).split())[:400]))
            if e.get("meta"):
                st.code(e["meta"], language="lean")
        for linea, meta in sorted((r.get("metas_de_huecos") or {}).items(),
                                  key=lambda x: int(x[0])):
            st.markdown("**Hueco de la línea %s** — lo que queda por demostrar:" % linea)
            st.code(meta, language="lean")
        from nucleo.revisor.explicacion import explicar_revision_lean
        _pinta_explicabilidad(explicar_revision_lean(r), "tu código")
        _boton_pdf([], r, "⬇️ Informe de la revisión (PDF)")
        return

    # ── EL CAMINO DE TEXTO ──────────────────────────────────────────────────
    piezas = [p.a_dict() for p in _pdd.extraer(texto, es_latex=es_latex)]
    if not piezas:
        # se corta en 12 000 caracteres, y se dice: antes ponía «el texto entero»
        # aunque el resto no se revisara (27-11-2026)
        entero = len(texto) <= 12000
        piezas = [{"numero": 1, "tipo": "", "nombre": "",
                   "titulo": "El texto entero" if entero else "Los primeros 12 000 caracteres",
                   "enunciado": "", "prueba": texto[:12000], "inicio": 0}]
        st.info("No encontré enunciados con su prueba (ni «Proof.» … «□», ni entornos "
                "`proof`): %s" % ("se revisa el texto entero como una sola prueba." if entero
                                  else "se revisan sus primeros 12 000 caracteres como una "
                                       "sola prueba; el resto, no."))
    else:
        st.markdown(
            "Encontré **%d** enunciados con su prueba, sin usar ningún modelo. Marca los que "
            "quieras revisar. Para cada uno:\n"
            "1. **Leer.** El modelo saca de tu texto las hipótesis, lo que se quiere probar y "
            "los pasos (una llamada; como mucho otra si su respuesta no sirve). Tú lo ves y lo "
            "corriges antes de seguir.\n"
            "2. **Escribir en Lean y comprobar.** Otra llamada, con el mismo reintento, escribe "
            "en Lean lo que dice cada paso. El revisor monta cada declaración con lo que el paso "
            "tiene delante, y Lean dice si se sigue, si encontró un contraejemplo o si no lo "
            "pudo decidir; la tabla da los matices (por ejemplo, «no se sigue de lo que citas» "
            "o «vacuo»).\n"
            "3. **De qué depende.** Al pasar la prueba a Lean, el sistema escribe también los "
            "hechos que tu texto usa o da por sabidos sin demostrarlos (F1, F2…). Lean los toma "
            "como hipótesis y **nadie los comprueba**. Por eso cada paso dice de qué sale: «Se "
            "sigue», «Se sigue si vale el hecho F2, que escribió el sistema» o «No comprobado», "
            "si el paso es uno de esos hechos.\n"
            "4. **Con las definiciones de tu documento, si lo pides.** El modelo escribe en Lean lo "
            "que tu documento define y Mathlib no tiene, y tú lo comparas con tu texto. Con ellas "
            "no se añaden hechos, y lo que las tácticas no deciden lo intenta demostrar el modelo. "
            "Todo depende entonces de que esas definiciones digan lo que las tuyas." % len(piezas))
        with st.expander("Cuándo se hace otra llamada, y qué no puede decidir Lean"):
            st.markdown(
                "- Si un paso sobre nociones que Mathlib no tiene no se sigue, una llamada más "
                "(y otra solo si ese hecho no sirvió) escribe el hecho que tu texto usa ahí "
                "para unirlo con lo anterior. Sale en el informe, con su número, para que lo "
                "compruebes.\n"
                "- Lean solo puede usar lo que Mathlib tiene: un paso que se apoya en una teoría "
                "que Mathlib no tiene puede salir «no se pudo escribir en Lean» o «Lean no lo "
                "decidió», y eso no es un juicio sobre la prueba.\n"
                "- Con las definiciones de tu documento, lo que Lean no acepta vuelve al modelo con "
                "su error: las definiciones y las pruebas, hasta dos veces; los pasos, una.")
        if ext == ".pdf":
            st.caption("De un PDF las fórmulas se leen peor que de un .tex: las fracciones y los "
                       "sumatorios pueden salir desordenados. Si lo tienes, sube el .tex.")
    marcadas = []
    _marcas = {p["numero"]: "_rev_marca_%s_%d" % (clave[:10], p["numero"]) for p in piezas}
    for _k in _marcas.values():
        # sembradas una vez, sin `value=`: así «Marcar todas» las puede cambiar sin
        # que Streamlit avise de un valor puesto por dos sitios
        if _k not in st.session_state:
            st.session_state[_k] = len(piezas) == 1
    if len(piezas) > 1:
        _todas = "_rev_todas_%s" % clave[:10]

        def _marcar_todas():
            for _k in _marcas.values():
                st.session_state[_k] = st.session_state[_todas]

        # EL DOCUMENTO ENTERO (27-11-2026): con 22 pruebas había que marcar 22 casillas
        st.checkbox("Marcar todas (%d) para revisar el documento entero" % len(piezas),
                    key=_todas, on_change=_marcar_todas,
                    help="Cada prueba gasta de dos a cuatro llamadas al modelo (como mucho ocho) y "
                         "unos minutos de Lean. Al final sale el veredicto del documento.")
    for p in piezas:
        n = p["numero"]
        with st.container(border=True):
            c1, c2 = st.columns([0.06, 0.94])
            with c1:
                m = st.checkbox("revisar", key=_marcas[n], label_visibility="collapsed")
            with c2:
                st.markdown("**%d. %s**" % (n, p["titulo"] or "Prueba"))
                with st.expander("Enunciado y prueba, tal como están en el documento"):
                    if p["enunciado"]:
                        st.markdown("_Enunciado:_")
                        st.text(p["enunciado"][:1500])
                    st.markdown("_Prueba:_")
                    st.text(p["prueba"][:3000])
        if m:
            marcadas.append(p)
    if len(piezas) > 1:
        st.caption("%d de %d marcadas." % (len(marcadas), len(piezas)))

    _texto_de = _pdd.texto_para_revisar

    # SI SE CORTA LA RED, SE PARA (20-12-2026, el «visor»: el 18-12, con la red caída diez minutos,
    # 47 pruebas seguidas salieron «Connection error.» y la página siguió con todas). Lo hecho se
    # guarda; al pulsar otra vez el mismo botón se sigue por lo que falta, sin repetir lo hecho.
    # Con `getattr`: una app que ya corría con la versión anterior de `lectura` no se cae
    _corte = getattr(_lec, "es_corte_de_red", lambda _e: False)

    def _de_red(r: dict) -> bool:
        """¿Esta revisión no se hizo porque se cortó la conexión con el modelo?"""
        return (r or {}).get("veredicto_prueba") == "no_se_pudo" and any(
            _corte(((r or {}).get(c) or {}).get("error")) for c in ("lectura", "formal"))

    def _aviso_de_corte(que: str) -> None:
        c = estado.get("cortada") or {}
        if c.get("que") != que:
            return
        n = int(c.get("faltan") or 0)
        st.warning(
            "**Se cortó la conexión con el modelo** al %s la prueba %s (%s). Para no gastar turnos "
            "en vano, la página paró ahí, y lo hecho hasta entonces está guardado. Cuando vuelva la "
            "conexión, pulsa otra vez «%s»: seguirá por %s, sin repetir lo hecho."
            % ("leer" if que == "lectura" else "escribir en Lean", c.get("en"),
               " ".join(str(c.get("error") or "")[:160].split()),
               "1 · Leer los pasos" if que == "lectura" else "2 · Escribir en Lean y comprobar",
               "la que falta" if n == 1 else "las %d que faltan" % n))

    # LO QUE YA SE REVISÓ Y SE PERDIÓ DE LA PÁGINA (07-12-2026). Cada revisión se graba
    # en disco al terminar (`texto._grabar`), pero la página solo enseñaba las de ESTA
    # sesión: un documento de 24 pruebas tardó 2 h 15 min, el navegador perdió la
    # conexión antes del final y la página quedó en blanco con las 24 en el disco.
    # Antes de pedir modelo o clave: recuperar no gasta nada.
    from nucleo.revisor.texto import revisiones_grabadas as _grabadas
    _guardadas = {n: v for n, v in _grabadas(
        {p["numero"]: _pdd.clave_de_revision(fname, p) for p in piezas}
    ).items() if str(n) not in estado["revisiones"]}
    if _guardadas:
        _tss = sorted(ts for ts, _r in _guardadas.values())
        # los modelos, del gasto de cada revisión CON su lectura (la que se lee en la
        # página va aparte, en «lectura»): solo de «gasto», el aviso podía nombrar
        # menos modelos que la cabecera del PDF de esas mismas revisiones (11-12-2026)
        from nucleo.revisor.explicacion import _gasto as _gasto_rev
        _mods = sorted({m for _ts, _r in _guardadas.values()
                        for m in (_gasto_rev(_r).get("modelos") or {}) if m})

        def _cuando(ts: str) -> str:
            try:
                return _dt.fromisoformat(ts).strftime("%d-%m-%Y %H:%M")
            except ValueError:
                return ts

        with st.container(border=True):
            st.markdown(
                "**Este documento ya se revisó en este equipo.** Hay **%d** %s de sus "
                "pruebas (%s%s). Si la página se cerró, se recargó o perdió la conexión "
                "mientras revisaba, aquí %s. Recuperarlas **no gasta API ni Lean**: su "
                "coste se pagó cuando se hicieron." % (
                    len(_guardadas),
                    "revisión guardada" if len(_guardadas) == 1 else "revisiones guardadas",
                    _cuando(_tss[0]) if len(_tss) == 1 else "de %s a %s" % (
                        _cuando(_tss[0]), _cuando(_tss[-1])),
                    "; modelo: " + ", ".join(_mods) if _mods else "",
                    "está" if len(_guardadas) == 1 else "están"))
            if st.button("↩️ Recuperar %s" % ("la revisión guardada" if len(_guardadas) == 1
                                              else "las %d revisiones guardadas" % len(_guardadas)),
                         key="_rev_recuperar_%s" % clave[:10]):
                for n, (_ts, _r) in _guardadas.items():
                    estado["revisiones"][str(n)] = _r
                    estado.setdefault("fechas", {})[str(n)] = _cuando(_ts)
                st.session_state["_rev_estado"] = estado
                st.rerun()

    # sin modelo no se lee ni se escribe en Lean, pero lo ya revisado (también lo
    # recuperado del disco) se enseña igual: antes se salía aquí y no se veía
    sin_modelo = True
    if v_provider == "Demo (sin API key)":
        st.info("Leer los pasos y escribirlos en Lean necesita un modelo de verdad: elige un "
                "proveedor en el panel izquierdo. Si tu prueba está en Lean, sube el `.lean`: "
                "ese camino no usa modelo.")
    elif not v_api_key:
        st.warning(f"Introduce tu **{v_cfg['key_label']}** en el panel izquierdo.")
    else:
        sin_modelo = False

    if st.button("📖 1 · Leer los pasos de las %d marcadas" % len(marcadas),
                 disabled=sin_modelo or not marcadas, key="_rev_leer",
                 help="Una llamada al modelo por prueba (como mucho dos, si la primera "
                      "respuesta no sirve, y una más si se corta la conexión). Luego puedes "
                      "corregir la lectura."):
        nucleo = _nucleo_listo()
        barra = st.progress(0.0)
        # SI LA VEZ ANTERIOR SE CORTÓ LA RED, SE SIGUE: se saltan las leídas EN ESA TANDA, no las de
        # antes (la persona pudo cambiar algo entre medias; los revisores, 20-12-2026)
        _seguir = (estado.get("cortada") or {}).get("que") == "lectura"
        if not _seguir:
            estado["tanda_lectura"] = []
        estado.pop("cortada", None)
        for k, p in enumerate(marcadas):
            if _seguir and str(p["numero"]) in estado.get("tanda_lectura", []):
                continue                    # leída en esta tanda, antes del corte
            barra.progress(k / len(marcadas), text="Leyendo la prueba %d…" % p["numero"])
            # LO QUE VA DELANTE EN EL DOCUMENTO (28-11-2026): sus definiciones y supuestos
            # generales no están en la pieza. Desde el 29-11, también el principio del
            # documento (`lectura.contexto_de`): los supuestos de la sección 1 llegan a una
            # pieza de la sección 6
            _ini = int(p.get("inicio") or 0)
            lect = _lec.leer_sync(nucleo, _texto_de(p), "%s · %s" % (fname, p["titulo"]),
                                  contexto=_lec.contexto_de(
                                      _pdd.texto_limpio(texto, es_latex), _ini))
            if _corte(lect.error):
                # un corte no trae nada: no pisa la lectura que hubiera
                estado["cortada"] = {"que": "lectura", "en": p["numero"], "error": lect.error,
                                     "faltan": len(marcadas) - k}
                break
            estado["lecturas"][str(p["numero"])] = lect.a_dict()
            estado.setdefault("tanda_lectura", []).append(str(p["numero"]))
        barra.progress(1.0, text="Parada: se cortó la conexión." if estado.get("cortada")
                       else "Leídas.")
        st.session_state["_rev_estado"] = estado
    _aviso_de_corte("lectura")

    listas = [p for p in marcadas if str(p["numero"]) in estado["lecturas"]]
    corregidas = {}
    for p in listas:
        lect = estado["lecturas"][str(p["numero"])]
        st.markdown("#### Los pasos de %s" % p["titulo"])
        if lect.get("error"):
            st.error(lect["error"])
            continue
        # EL ENUNCIADO, ANTES QUE LOS PASOS (19-12-2026): lo que se demuestra es lo que se
        # leyó. Con una hipótesis de menos, «verdadero» era de otro enunciado, y la página
        # no lo enseñaba. Las claves llevan la lectura: si se lee otra vez, lo corregido
        # sobre la de antes no se aplica a la nueva
        _que = hashlib.sha1(repr([lect.get("hipotesis"), lect.get("conclusion"),
                                  lect["pasos"]]).encode("utf-8")).hexdigest()[:8]
        _clave_de = "%s_%s_%s" % (clave[:10], p["numero"], _que)
        st.caption("**El enunciado, tal como lo leyó el modelo.** Es lo que se va a escribir en "
                   "Lean y a demostrar: si falta una hipótesis, añádela en la última fila; si "
                   "una no dice lo que escribiste, corrígela; si sobra, vacíala.")
        _hips = st.data_editor(
            _pd_.DataFrame([{"id": h["id"], "dice": h["dice"],
                             "sale de": _lec.de_donde_sale(h)}
                            for h in lect.get("hipotesis") or []],
                           columns=["id", "dice", "sale de"], dtype="object"),
            key="_rev_hips_" + _clave_de, hide_index=True, width="stretch", num_rows="dynamic",
            disabled=["id", "sale de"],
            column_config={"dice": st.column_config.TextColumn("hipótesis", width="large")})
        _concl = st.text_area("Lo que se quiere probar", value=lect.get("conclusion") or "",
                              key="_rev_concl_" + _clave_de, height=80)
        st.caption("**Los pasos.** Corrige lo que no diga lo que escribiste —la clase, lo que "
                   "afirma, tu razón, qué usa— antes de mandarla a Lean. «Supone» abre un caso, "
                   "un absurdo o la hipótesis de inducción y no se juzga. «Queda sin decir» es "
                   "lo que el modelo echó en falta al leer: si el paso lo necesita, escríbelo en "
                   "«hechos»; si no, puede que lo escriba el sistema.")
        df = _pd_.DataFrame([{
            "id": x["id"], "clase": x["clase"], "dentro_de": x.get("dentro_de", ""),
            "afirma": x["afirma"], "porque": x.get("porque", ""),
            "hechos": "; ".join(x.get("hechos") or []), "usa": ", ".join(x.get("usa") or []),
            "queda sin decir": x.get("implicito", ""),
            "cita": x.get("cita", ""), "avisos": " | ".join(x.get("problemas") or [])}
            for x in lect["pasos"]])
        editado = st.data_editor(
            df, key="_rev_editor_" + _clave_de, hide_index=True,
            width="stretch", disabled=["id", "queda sin decir", "cita", "avisos"],
            column_config={"clase": st.column_config.SelectboxColumn(
                "clase", options=list(_lec.CLASES), required=True)})
        # cada paso parte del original: la tabla no tiene su subclase (absurdo,
        # caso…), y rehacerlo desde ella la perdía (la revisión adversarial, 21-11)
        corregidas[str(p["numero"])] = _lec.corregida(lect, editado.to_dict("records"),
                                                      _hips.to_dict("records"), _concl)

    # ── LAS DEFINICIONES DEL DOCUMENTO (28-12-2026, `revisor/hoja.py`) ───────
    # Sin ellas, lo que el documento define entra en Lean como un nombre sin definición. Se
    # escriben si la persona lo pide, una vez, y se usan si dice que las comparó. Solo con un
    # documento con enunciados: en un texto suelto no hay de dónde sacarlas
    _con_definiciones = bool(listas) and any(p["tipo"] or p["nombre"] for p in piezas)
    _hueco_definiciones = st.container()        # se pinta debajo, con lo que haya entonces

    def _limpio() -> str:
        return _pdd.texto_limpio(texto, es_latex)

    def _apunta_hoja(h, de: str = "") -> None:
        estado["hoja"], estado["hoja_de"] = h.a_dict(), de
        estado.pop("hoja_error", None)
        st.session_state["_rev_estado"] = estado

    def _escribe_hoja(nucleo) -> None:
        """Las pide, las guarda y las apunta; si no se pudo, queda dicho en `hoja_error`."""
        h = _hoja.pedir_sync(nucleo, _limpio())
        if h.error:
            estado["hoja_error"] = h.error
            return
        _hoja.guardar(h, _limpio(), fname)
        _apunta_hoja(h)

    if _con_definiciones and not estado.get("hoja") and not estado.get("hoja_buscada"):
        estado["hoja_buscada"] = True           # las que ya se escribieron no se pagan otra vez
        _ts, _h = _hoja.guardada(_limpio())
        if _h is not None:
            _apunta_hoja(_h, _ts)

    if listas and st.button("🔬 2 · Escribir en Lean y comprobar", type="primary",
                            key="_rev_comprobar", disabled=sin_modelo,
                            help="Una llamada al modelo por prueba (como mucho dos, y una más "
                                 "si se corta la conexión) para "
                                 "escribir en Lean lo que dice cada paso; el revisor monta las "
                                 "declaraciones y Lean las decide. Si un paso sobre nociones "
                                 "abstractas no se sigue, una llamada más escribe el hecho "
                                 "del texto que lo une con lo anterior, y otra solo si ese "
                                 "hecho no sirvió (cada una, como mucho dos). Con las "
                                 "definiciones de tu documento, si las marcaste, no hay hechos "
                                 "que escribir: de una a tres llamadas para las pruebas que las "
                                 "tácticas no encuentran. Unos minutos por prueba."):
        from nucleo.revisor.texto import revisar_texto_sync
        nucleo = _nucleo_listo()
        barra = st.progress(0.0)
        _seguir = (estado.get("cortada") or {}).get("que") == "comprobar"
        if not _seguir:
            estado["tanda_comprobar"] = []
        estado.pop("cortada", None)
        _sesion, _defs, _tanda = None, None, listas
        try:
            if _con_definiciones and estado.get("hoja") and st.session_state.get(
                    _clave_de_usarlas(clave), estado.get("hoja_usar")):
                _defs = _hoja.Hoja.de_dict(estado["hoja"])
                # UNA SESIÓN DE LEAN PARA TODAS LAS PRUEBAS (28-12-2026): con las definiciones hace
                # falta Mathlib entera, y cargarla tarda de medio minuto a tres
                try:
                    from nucleo.lean.sesion import SesionLean
                    _sesion = SesionLean().abrir()
                except Exception as e:                          # noqa: BLE001
                    logging.getLogger(__name__).warning("no se abrió la sesión de Lean: %s", e)
                # lo que la persona cambió en el recuadro y no mandó a Lean: se manda ahora, no se
                # deja atrás en silencio. Si Lean no lo acepta, se para antes de gastar
                _suyo = st.session_state.get(_clave_de_la_hoja(clave, _defs))
                if _suyo is not None and _suyo.strip() != _defs.para_corregir().strip():
                    barra.progress(0.0, text="Lean está leyendo las definiciones que has cambiado…")
                    try:
                        _defs = _hoja.corregir(_suyo, _defs, _limpio(), _sesion)
                    except Exception as e:                      # noqa: BLE001
                        st.error("Lean no pudo comprobar las definiciones que has cambiado (%s): no se "
                                 "ha comprobado ningún paso ni se ha gastado nada."
                                 % " ".join(str(e).split())[:300])
                        _tanda = []
                    else:
                        _hoja.guardar(_defs, _limpio(), fname)
                        _apunta_hoja(_defs)
                        if _defs.fuera:
                            st.error("Lean no aceptó %s de las definiciones que has cambiado: %s "
                                     "arriba, con su error. No se ha comprobado ningún paso ni se ha "
                                     "gastado nada." % (("una", "está") if len(_defs.fuera) == 1 else
                                                        (len(_defs.fuera), "están")))
                            _tanda = []
                if not _defs.trozos:            # las quitó todas: como siempre, cada una su sesión
                    _defs = None
                    if _sesion is not None:
                        _sesion.cerrar()
                        _sesion = None
            for k, p in enumerate(_tanda):
                if str(p["numero"]) not in corregidas:
                    continue
                if _seguir and str(p["numero"]) in estado.get("tanda_comprobar", []):
                    continue                    # comprobada en esta tanda, antes del corte
                barra.progress(k / len(listas),
                               text="Prueba %d: escribiendo los pasos en Lean y comprobando…"
                                    % p["numero"])
                lect = _lec.Lectura.de_dict(corregidas[str(p["numero"])])
                try:
                    # LO QUE LA PRUEBA CITA DEL PROPIO DOCUMENTO, con su enunciado (29-11-2026):
                    # así la cita se escribe como la dice el documento y un hueco de cita se ve
                    rev = revisar_texto_sync(nucleo, _texto_de(p), "%s · %s" % (fname, p["titulo"]),
                                             lectura=lect, citables=_pdd.enunciados_citados(
                                                 p.get("prueba") or "", piezas, p),
                                             hoja=_defs, sesion=_sesion)
                except Exception as e:                              # noqa: BLE001
                    if _corte(e):
                        estado["cortada"] = {"que": "comprobar", "en": p["numero"], "error": str(e),
                                             "faltan": len(listas) - k}
                        break
                    # una prueba que falla no se lleva las demás (la revisión adversarial)
                    st.error("Prueba %d: la revisión falló (%s). Sigo con las demás."
                             % (p["numero"], " ".join(str(e).split())[:200]))
                    continue
                _r = rev.a_dict()
                if _de_red(_r):
                    # un corte no trae nada: no pisa la revisión que hubiera (ni la tapa al recuperar)
                    estado["cortada"] = {"que": "comprobar", "en": p["numero"], "faltan": len(listas) - k,
                                         "error": ((_r.get("formal") or {}).get("error")
                                                   or (_r.get("lectura") or {}).get("error"))}
                    break
                estado["revisiones"][str(p["numero"])] = _r
                estado.setdefault("tanda_comprobar", []).append(str(p["numero"]))
                _enl = [a for a in (_r.get("formal") or {}).get("avisos") or []
                        if str(a).startswith("No se escribieron los hechos que unen") and _corte(a)]
                if _enl:
                    # G12: la revisión vale, pero la red se cortó en la pasada de enlace: se para aquí
                    estado["cortada"] = {"que": "comprobar", "en": p["numero"],
                                         "faltan": len(listas) - k - 1, "error": _enl[0]}
                    break
        finally:
            if _sesion is not None:
                _sesion.cerrar()
        barra.progress(1.0, text="Parada: se cortó la conexión." if estado.get("cortada")
                       else "Hecho." if _tanda else "Parada: mira las definiciones.")
        st.session_state["_rev_estado"] = estado
    if _con_definiciones:
        with _hueco_definiciones:
            _pinta_definiciones(estado, clave, sin_modelo, _limpio, _escribe_hoja, _apunta_hoja)
    _aviso_de_corte("comprobar")

    hechas = [(p, estado["revisiones"][str(p["numero"])]) for p in piezas
              if str(p["numero"]) in estado["revisiones"]]
    if not hechas:
        return
    st.markdown("### Lo que dijo Lean")
    st.caption("Lo que está comprobado es el código de Lean. Que cada paso escrito en Lean "
               "diga lo mismo que tu frase no lo comprueba nadie: compáralos en la tabla. "
               "Tampoco los hechos que escribió el sistema (F1, F2…): cada paso dice si depende "
               "de alguno.")
    # LO REVISADO ANTES DEL 19-12-2026 no dice de qué depende cada paso. Se lee en el fichero
    # que Lean ya comprobó: ni el modelo ni la API intervienen
    from nucleo.revisor.texto import por_leer as _por_leer
    _viejas = [(p, r) for p, r in hechas if _por_leer(r)]
    if _viejas:
        with st.container(border=True):
            st.markdown(
                "**%s no dice%s si un paso se apoya en un hecho que escribió el sistema** (%s de "
                "antes del 19-12-2026, o Lean no terminó esa lectura). Lean lo puede leer en el "
                "fichero que ya comprobó: no usa ningún modelo ni gasta API, y tarda de 15 a 40 "
                "segundos por prueba."
                % (("Una de estas revisiones", "", "es") if len(_viejas) == 1 else
                   ("%d de estas revisiones" % len(_viejas), "n", "son")))
            if st.button("🔎 Leer de qué depende cada paso (%d)" % len(_viejas),
                         key="_rev_releer_%s" % clave[:10]):
                from nucleo.revisor.texto import releer_sync
                barra, _sin = st.progress(0.0), []
                for k, (p, r) in enumerate(_viejas):
                    barra.progress(k / len(_viejas),
                                   text="Lean está leyendo la prueba %d…" % p["numero"])
                    try:
                        _nueva = releer_sync(
                            r, _texto_de(p), "%s · %s" % (fname, p["titulo"]),
                            de=(estado.get("fechas") or {}).get(str(p["numero"]), ""))
                    except Exception as e:                      # noqa: BLE001
                        logging.getLogger(__name__).warning("releer: %s", e)
                        _nueva = None
                    if _nueva is None:
                        _sin.append(p["titulo"] or "Prueba %d" % p["numero"])
                    else:
                        estado["revisiones"][str(p["numero"])] = _nueva.a_dict()
                estado["sin_releer"] = _sin
                st.session_state["_rev_estado"] = estado
                st.rerun()
    if estado.get("sin_releer"):
        st.warning("Lean no terminó de leer %s: queda como estaba, sin decir de qué depende "
                   "cada paso. Puedes volver a intentarlo." % ", ".join(estado["sin_releer"]))
    # CON QUÉ DEFINICIONES SE COMPROBÓ (28-12-2026): las de cada revisión, que pueden no ser las de
    # arriba (se cambiaron después, o la revisión se recuperó del disco)
    for _h, _con in _pre.hojas(hechas):
        with st.expander("Las definiciones de tu documento con que se comprobó %s" % (
                ", ".join(_con) if len(_con) <= 3 else "%d pruebas" % len(_con))):
            _tabla_de_definiciones(_h["definiciones"])
    if len(hechas) > 1:
        # el veredicto del documento, desde las decisiones de Lean (`revisor/documento.py`).
        # CON OTRO NOMBRE (28-11-2026): como `_doc` pisaba al `nucleo.documento` del principio
        # de esta función, y con dos pruebas o más la página caía al final con «no attribute
        # 'gasto_total'» (lo destapó el agente probador con el paper)
        from nucleo.revisor import documento as _docrev
        _res = _docrev.resumen(hechas)
        with st.container(border=True):
            st.markdown("#### El documento")
            for _fr in _docrev.frases(_res):
                st.markdown("- " + _fr)
            st.dataframe(_pd_.DataFrame([{
                "Prueba": f["titulo"],
                # separados (19-12-2026): los que salen de tu texto, los que valen si vale un
                # hecho del sistema y los que SON uno de esos hechos
                "Pasos que se siguen": _docrev.en_palabras(f),
                # el mismo título que el PDF y el recuadro de la prueba (29-11-2026)
                "La prueba": (_docrev.titulo_condicionado(f)
                              or VEREDICTO_PRUEBA.get(f["prueba"], ("—",)))[0],
                "El enunciado": VEREDICTO_ENUNCIADO.get(f["enunciado"], "—"),
                "Lo que cita (sin comprobar)": "; ".join(f["citas"])} for f in _res["filas"]]),
                hide_index=True, width="stretch")
            _mirar = _docrev.para_revisar(_res)
            if _mirar:
                st.markdown("**Lo que conviene mirar**")
                for _t, _f in _mirar:
                    st.markdown("- **%s**: %s" % (_t, _f))
    from nucleo.revisor.informe import titulo_de_la_prueba as _titulo_de_la_prueba
    for p, rev in hechas:
        # el título y su color, los del PDF: «bien hecha» que solo lo es si vale un hecho del
        # sistema, en ámbar y con la condición delante
        titulo, _color = _titulo_de_la_prueba(rev)
        pinta = {"verde": st.success, "azul": st.info}.get(_color, st.warning)
        with st.container(border=True):
            st.markdown("**%s**" % p["titulo"])
            _dicho = _pre.frases_del_resumen(rev)
            _primera = _dicho[0] if _dicho else ""
            # «Un paso no se sigue. Un paso no se sigue: el p1…»: el título, una vez
            pinta(_en_md(_primera) if _primera.startswith(titulo) else
                  "**%s.** %s" % (_en_md(titulo), _en_md(_primera)))
            if _dicho[1:]:
                st.markdown("\n".join("- " + _en_md(x) for x in _dicho[1:]))
            # lo del enunciado ya va en la lista: «El enunciado: Lean no lo decidió» lo repetía
            # (20-12-2026)
            # los avisos de la formalización, en llano (los grabados traían «vuelve a ligar»)
            for _a in _pre.avisos(rev):
                st.warning(_a)
            # EL ENUNCIADO, LADO A LADO (19-12-2026): lo que Lean demuestra es lo de la derecha
            _lado = _pre.enunciado(rev)
            for _a in _lado["avisos"]:
                st.warning(_a)
            if _lado["filas"]:
                with st.expander("El enunciado: el tuyo y el de Lean",
                                 expanded=bool(_lado["avisos"]) or len(hechas) == 1):
                    st.caption("Lean comprueba lo de la derecha. Que diga lo mismo que tu texto no "
                               "lo comprueba nadie: compáralos tú.")
                    for _x in _lado["filas"]:
                        _izq, _der = st.columns(2)
                        _izq.markdown("**%s**" % _x["id"])
                        _izq.text(_x["tuyo"] or "— %s" % _x["aviso"])
                        if _x["lean"]:
                            _der.code(_x["lean"], language="lean", wrap_lines=True)
                        else:
                            _der.warning(_x["aviso"])
            # LO QUE SE TOMA SIN COMPROBAR, CON SU LEAN ENTERO: una tabla lo cortaba, y es lo
            # que una persona tiene que leer para saber qué vale
            _fuera = _pre.de_fuera(rev)
            _hechos = [x for x in _fuera if x["clase"] in ("hecho", "de_mas")]
            _usados = [x for x in _hechos if x["lo_usan"] is None or x["lo_usan"]]
            _citas = [x for x in _fuera if x["clase"] == "cita"]
            _supuestas = [x for x in _fuera if x["clase"] == "estructura"]
            _nociones = [x for x in _fuera if x["clase"] == "abstracta"]
            if _fuera:
                with st.expander(
                        "Lo que la prueba toma de fuera sin comprobar (%s)" % ", ".join(
                            "%d %s" % (len(xs), uno if len(xs) == 1 else varios)
                            for xs, uno, varios in (
                                (_usados, "hecho que escribió el sistema", "hechos que escribió "
                                 "el sistema"), (_citas, "resultado citado", "resultados citados"),
                                (_supuestas, "estructura supuesta", "estructuras supuestas"),
                                (_nociones, "noción abstracta", "nociones abstractas")) if xs),
                        expanded=bool(_usados)):
                    for _cab, _xs in (
                            ("**Los escribió el sistema al pasar tu prueba a Lean.** Comprueba que "
                             "dicen lo que tu texto quería: si uno no vale, lo que sale de él "
                             "tampoco.", _usados),
                            ("**Los cita tu prueba.** La cita es tuya, pero cómo está escrita en "
                             "Lean lo puso el sistema: compárala con su fuente.", _citas),
                            ("**Las supuso el sistema.** Sin ellas tu prueba no se podía ni "
                             "escribir en Lean; tu texto no las nombra.", _supuestas)):
                        if _xs:
                            st.markdown(_cab)
                        for _x in _xs:
                            st.markdown("**%s** %s  \n_%s · lo usa: %s_" % (
                                _en_md(_x["numero"] or "·"), _en_md(_x["dice"]),
                                _en_md(_x["que"]), _en_md(_pre.quien_lo_usa(_x))))
                            st.code(_x["lean"], language="lean", wrap_lines=True)
                    _sobran = [x for x in _hechos if x not in _usados]
                    if _sobran:
                        st.caption("También escribió, y ningún paso que se siga %s usa (no hace "
                                   "falta comprobarlo%s): %s." % (
                                       "lo" if len(_sobran) == 1 else "los",
                                       "" if len(_sobran) == 1 else "s", "; ".join(
                                           "%s, %s" % (x["numero"], _en_md(x["dice"]))
                                           for x in _sobran)))
                    if _nociones:
                        st.markdown("**Nociones que Mathlib no tiene.** Aquí son abstractas —un "
                                    "nombre y un tipo, sin definición—: Lean comprueba la lógica "
                                    "de la prueba, no lo que son.")
                        st.dataframe(_pd_.DataFrame(
                            [{"Noción": x["nombre"], "En Lean": x["lean"]} for x in _nociones]),
                            hide_index=True, width="stretch")
                    # los hechos que la pasada de enlace descartó iban aquí, con «regla 4» y
                    # «pegamento» (20-12-2026): lo que el modelo vio en el texto va en la fila de
                    # su paso; lo demás, en la explicabilidad
            filas = [{"Paso": x["paso"], "Tu frase": x["frase"], "En Lean": x["lean"],
                      "Lo que dijo Lean": "%s %s" % (x["icono"], x["dicho"]),
                      "De qué sale": x["sale_de"], "Por qué": x["por_que"],
                      # la vuelta por paso (21-11-2026): solo de lo certificado
                      "Conceptos del grafo": _conceptos_es(x["conceptos"])}
                     for x in _pre.pasos(rev)]
            if filas:
                st.dataframe(
                    _pd_.DataFrame(filas), hide_index=True, width="stretch", row_height=88,
                    column_config={c: st.column_config.TextColumn(width=w) for c, w in (
                        ("Paso", 95), ("Tu frase", 210), ("En Lean", 220),
                        ("Lo que dijo Lean", 200), ("De qué sale", 190), ("Por qué", 260),
                        ("Conceptos del grafo", 180))})
                st.caption(_pre.leyenda(rev))
            # LAS PRUEBAS QUE ESCRIBIÓ EL MODELO (28-12-2026), al lado de lo que dice cada paso
            _suyas = [x for x in _pre.pasos(rev) if x["prueba"]]
            if _suyas:
                with st.expander("Las pruebas que escribió el modelo y Lean aceptó (%d)"
                                 % len(_suyas)):
                    for _x in _suyas:
                        st.markdown("**%s** · %s" % (_en_md(_x["paso"]), _en_md(_x["frase"])))
                        st.code(_x["prueba"], language="lean", wrap_lines=True)
            _pinta_dibujo_de_lean(rev.get("dibujo") or "")
            if rev.get("fichero"):
                with st.expander("El fichero que comprobó Lean"):
                    # el exacto, para compilarlo (20-12-2026: el PDF lo enseña compacto)
                    import hashlib as _hashlib
                    st.download_button(
                        "⬇️ Descargar el fichero de Lean", data=rev["fichero"],
                        file_name="prueba_%s.lean" % re.sub(r"\W+", "_", p["titulo"])[:40],
                        mime="text/plain", key="_lean_%s" % _hashlib.sha1(
                            rev["fichero"].encode("utf-8")).hexdigest()[:12],
                        on_click="ignore")
                    st.code(rev["fichero"], language="lean")
            from nucleo.revisor.explicacion import explicar_revision
            _pinta_explicabilidad(explicar_revision(rev, p), "esta prueba")
    # con la lectura de cada revisión recuperada del disco, que no está en la sesión
    from nucleo.revisor.explicacion import gasto_de_todo
    gasto = gasto_de_todo(estado["lecturas"], hechas)
    gasto_txt = "Lo que gastó todo, medido: " + coste_en_palabras(gasto) + "."
    st.caption(gasto_txt)
    _boton_pdf([(p, r) for p, r in hechas], None,
               "⬇️ Informe de la revisión (PDF, %d)" % len(hechas), gasto_txt)


def _pinta_modo_documento(texto: str, fname: str) -> None:
    """Los enunciados del documento: sacarlos (una llamada), marcar cuáles, y
    formalizar y demostrar en Lean cada uno por separado.

    POR QUÉ (17-11-2026). Con un paper, el Verificador mandaba sus primeros
    3 000 caracteres y pedía «el enunciado principal»: de un documento con
    siete afirmaciones salía, como mucho, un teorema elegido por el modelo.
    En la sesión se guarda el texto de las respuestas, no objetos: la página
    se vuelve a ejecutar con cada botón."""
    import collections
    import hashlib
    from datetime import datetime as _dt
    from nucleo import documento as _doc
    from nucleo.explicabilidad import (VEREDICTO as _V, coste_en_palabras,
                                       veredicto_de_un_enunciado as _veredicto_de_un_enunciado)
    from nucleo.utils.informe_pdf import VEREDICTOS as _T
    from nucleo.utils.panel_app import boton_pdf, pinta_explicacion

    st.divider()
    st.markdown("### 🧮 Los enunciados matemáticos del documento")
    leidos = min(len(texto), _doc.LIMITE_DE_CARACTERES)
    st.markdown(
        (f"Se lee el documento **entero** ({leidos} caracteres). " if len(texto) <= leidos
         else f"Se leen los primeros {leidos} de sus {len(texto)} caracteres. ")
        + "Primero el modelo saca "
        "sus enunciados matemáticos, cada uno con sus hipótesis escritas y con las "
        "definiciones que necesita, para que se pueda comprobar solo; lo que no es "
        "matemático (datos empíricos, interpretaciones, opiniones) se queda fuera. Después, cada enunciado que marques se "
        "formaliza en Lean y se intenta demostrar por separado, con el mismo camino que "
        "el chat. Lean dice si cada uno está demostrado, si es falso o si quedó un hueco; "
        "la cita del documento va al lado para que veas si se formalizó lo que dice el texto.")
    if len(texto) > leidos:
        st.warning(f"El documento tiene {len(texto)} caracteres y se leen los primeros "
                   f"{leidos}: lo que viene después no se mira.")
    if v_provider == "Demo (sin API key)":
        st.info("Sacar los enunciados y formalizarlos necesita un modelo de verdad: elige "
                "un proveedor en el panel izquierdo.")
        return
    if not v_api_key:
        st.warning(f"Introduce tu **{v_cfg['key_label']}** en el panel izquierdo.")
        return

    clave = hashlib.sha1("\0".join((fname, v_model, texto)).encode("utf-8")).hexdigest()
    estado = st.session_state.get("_doc_verif")
    if not estado or estado.get("clave") != clave:
        estado = {"clave": clave, "lectura": None, "resultados": {}}

    if st.button("📋 1 · Sacar los enunciados del documento",
                 type="secondary" if estado["lectura"] else "primary",
                 help="Una llamada al modelo con el documento entero."):
        nucleo = _nucleo_listo()
        with st.spinner("Leyendo el documento…"):
            lectura = _doc.extraer_sync(nucleo, texto, fname)
        estado = {"clave": clave, "lectura": lectura.a_dict(), "resultados": {}}
        st.session_state["_doc_verif"] = estado

    lect = estado.get("lectura")
    if not lect:
        st.caption("Cuesta una llamada al modelo. Luego eliges qué enunciados se demuestran.")
        return
    if lect.get("error"):
        st.error(lect["error"])
        return
    enunciados = lect.get("enunciados") or []
    if not enunciados:
        st.warning("El modelo no encontró enunciados matemáticos en el documento.")
        return
    n_form = sum(1 for e in enunciados if e["formalizable"])
    st.success(f"**{len(enunciados)} enunciados**; {n_form} se pueden formalizar. Marca "
               "los que quieras demostrar.")
    marcados = []
    for e in enunciados:
        with st.container(border=True):
            c_marca, c_texto = st.columns([0.06, 0.94])
            with c_marca:
                marca = st.checkbox("demostrar", value=bool(e["formalizable"]),
                                    key=f"_doc_marca_{clave[:10]}_{e['numero']}",
                                    label_visibility="collapsed")
            with c_texto:
                st.markdown(f"**{e['numero']}. {e['tipo'].capitalize()}**"
                            + (f" · {e['donde']}" if e["donde"] else ""))
                st.markdown(e["enunciado"])
                if e["cita"]:
                    st.caption("En el documento: «%s»" % e["cita"])
                if e["nota"]:
                    st.caption(("No se puede formalizar: " if not e["formalizable"]
                                else "Nota: ") + e["nota"])
        if marca:
            marcados.append(e)

    if st.button(f"🔬 2 · Formalizar y demostrar en Lean los {len(marcados)} marcados",
                 type="primary", disabled=not marcados,
                 help="Cada enunciado: la formalización con el modelo, Lean, la reparación, "
                      "la cascada y la explicación. Unos minutos por enunciado."):
        nucleo = _nucleo_listo()
        barra = st.progress(0.0)
        for k, e in enumerate(marcados):
            barra.progress(k / len(marcados),
                           text=f"Enunciado {e['numero']} ({k + 1} de {len(marcados)}): "
                                "formalizando y comprobando en Lean…")
            t0 = time.time()
            try:
                nr = nucleo.demostrar_sync(e["enunciado"])
                r = _doc.resultado_de(_doc.Enunciado(**e), nr)
            except Exception as _err:
                logging.getLogger(__name__).exception("enunciado %s", e["numero"])
                r = {"enunciado": e, "veredicto": "", "error": str(_err)}
            r["segundos"] = round(time.time() - t0, 1)
            estado["resultados"][str(e["numero"])] = r
            st.session_state["_doc_verif"] = estado
        barra.progress(1.0, text="Hecho.")

    resultados = estado.get("resultados") or {}
    if not resultados:
        return
    st.markdown("### Lo que dijo Lean, enunciado a enunciado")
    cuenta = collections.Counter(r.get("veredicto") or "error" for r in resultados.values())
    st.markdown(" · ".join(
        f"{_ICONO.get(v, '❗')} {_T.get(v, ('Con un fallo del sistema',))[0]}: **{n}**"
        for v, n in cuenta.most_common()))
    total = len(resultados)
    gasto = _doc.gasto_total([lect.get("gasto")] + [r.get("gasto") for r in resultados.values()])
    _momento = _dt.now()
    _aparte = [e for e in enunciados if str(e["numero"]) not in resultados]

    def _todas_en_un_pdf():
        from nucleo.utils.informe_pdf import pdf_del_documento
        return pdf_del_documento(fname, list(resultados.values()), aparte=_aparte,
                                 modelo=v_model, momento=_momento, gasto=gasto)

    # Se compone al pulsar, no al pintar (cada informe tarda unos segundos), y
    # `on_click="ignore"` no vuelve a ejecutar la página: los resultados siguen.
    st.download_button(
        f"⬇️ Todas las pruebas en un PDF ({total})", data=_todas_en_un_pdf,
        file_name="pruebas_%s_%s.pdf" % (fname.replace(".", "_"),
                                         _momento.strftime("%Y%m%d_%H%M%S")),
        mime="application/pdf", key=f"_pdf_doc_todas_{clave[:10]}", on_click="ignore",
        type="primary",
        help="Un solo PDF para imprimir o guardar: un resumen con lo que dijo Lean de "
             "cada enunciado y en qué página está, y detrás el informe de cada prueba "
             "con su cita del documento, con marcadores para saltar de una a otra. "
             "Se compone al pulsar: unos 40 segundos por enunciado.")
    for num in sorted(resultados, key=int):
        r = resultados[num]
        e = r["enunciado"]
        v = r.get("veredicto") or ""
        titulo = _T.get(v, ("Sin veredicto",))[0]
        with st.expander(f"{_ICONO.get(v, '❗')} {e['numero']}. {e['tipo'].capitalize()}"
                         + (f" · {e['donde']}" if e["donde"] else "") + f" — {titulo}"):
            st.markdown("**Lo que se quiso demostrar:** " + e["enunciado"])
            if e["cita"]:
                st.caption("En el documento: «%s»" % e["cita"])
            if r.get("error"):
                st.error("El sistema falló en este enunciado: %s" % r["error"])
                continue
            if v in _V:
                _dicho = _veredicto_de_un_enunciado(v)
                st.markdown("**%s.** %s" % (titulo, _dicho[:1].upper() + _dicho[1:]))
            st.markdown(r.get("contenido") or "")
            pinta_explicacion(r.get("explic") or {})
            boton_pdf(e["enunciado"], r.get("contenido") or "", r.get("explic") or {},
                      clave=f"_pdf_doc_{clave[:10]}_{num}",
                      fichero="enunciado_%s_%s_%s.pdf" % (
                          num, fname.replace(".", "_"), _dt.now().strftime("%Y%m%d_%H%M%S")),
                      veredicto=v, area=r.get("area", ""), modelo=v_model,
                      segundos=r.get("segundos"), origen="documento",
                      encargo="Enunciado %s de %d%s" % (
                          num, total, (" (%s)" % e["donde"]) if e["donde"] else ""),
                      adjunto=fname, cita=e.get("cita") or "", donde=e.get("donde") or "")
    st.caption("Lo que gastó todo, medido: " + coste_en_palabras(gasto) + ".")


# ─── UI Principal ─────────────────────────────────────────────────────────────

col_upload, col_config = st.columns([2, 1])

with col_upload:
    uploaded = st.file_uploader(
        "Carga tu archivo matemático",
        type=["txt", "tex", "latex", "pdf", "lean"],
        help="Soporta texto plano (.txt), LaTeX (.tex / .latex), PDF (.pdf) y Lean (.lean)",
        label_visibility="collapsed",
    )
    # el que ya está abierto en el chat, sin tener que subirlo otra vez (28-12-2026)
    _del_chat = None if uploaded else (st.session_state.get("_active_file") or {})
    if _del_chat and _del_chat.get("datos"):
        st.info("Se usa **%s**, el archivo que tienes abierto en el chat. Para revisar otro, "
                "cárgalo arriba." % _del_chat["name"])
    elif not uploaded:
        st.markdown("""
        <div style="background:#0d1117;border:2px dashed #30363d;border-radius:12px;
                    padding:2rem;text-align:center;color:#6e7681;">
        <div style="font-size:2.5rem">📁</div>
        <div style="margin-top:.5rem">Arrastra un archivo aquí o haz click arriba</div>
        <div style="font-size:.8rem;margin-top:.3rem">.txt · .tex · .latex · .pdf · .lean</div>
        </div>
        """, unsafe_allow_html=True)

with col_config:
    st.markdown("**Tipo de análisis**")
    mode = st.radio(
        "modo",
        [_MODO_REVISAR, _MODO_DOCUMENTO, "Evaluar conjetura", "Solo formalizar en Lean 4"],
        label_visibility="collapsed",
        help="«Revisar una demostración» comprueba TU prueba paso a paso en Lean; "
             "«Demostrar los enunciados del documento» escribe pruebas nuevas de cada "
             "enunciado; los demás modos verifican uno.",
    )
    max_chars = 3000
    if mode not in (_MODO_DOCUMENTO, _MODO_REVISAR):
        st.markdown("**Límite de caracteres**")
        max_chars = st.slider("max_chars", 500, 8000, 3000, 500, label_visibility="collapsed",
                              help="Caracteres máximos enviados al NLE (archivos grandes se truncan)")

if not uploaded and not (_del_chat or {}).get("datos"):
    st.stop()

# ─── Procesar archivo ─────────────────────────────────────────────────────────

raw_bytes = uploaded.getvalue() if uploaded else _del_chat["datos"]
fname     = uploaded.name if uploaded else _del_chat["name"]
ext       = Path(fname).suffix.lower()

from nucleo.leer_pdf import NoSePudoLeer, leer_archivo                       # noqa: E402

with st.spinner("Leyendo archivo…"):
    try:
        text_original, avisos_de_lectura = leer_archivo(fname, raw_bytes)
    except NoSePudoLeer as _e:
        st.error(str(_e))
        st.stop()
    from nucleo.revisor.pruebas_del_documento import es_latex as _es_latex
    is_latex = _es_latex(fname, text_original)
    latex_blocks: list[dict] = _extract_latex_blocks(text_original) if is_latex else []

# ─── Preview del archivo ──────────────────────────────────────────────────────

st.markdown(f"### 📄 `{fname}`")
for _aviso in avisos_de_lectura:
    st.caption(_aviso)

tab_preview, tab_bloques = st.tabs(["Vista del archivo", "Bloques matemáticos detectados"])

with tab_preview:
    if ext == ".pdf":
        st.text_area("Texto extraído del PDF", value=text_original[:3000], height=250,
                     disabled=True, label_visibility="collapsed")
        if len(text_original) > 3000:
            st.caption(f"Mostrando los primeros 3,000 de {len(text_original):,} caracteres.")
    else:
        st.code(text_original[:3000], language="latex" if is_latex else "text")
        if len(text_original) > 3000:
            st.caption(f"Mostrando los primeros 3,000 de {len(text_original):,} caracteres.")

with tab_bloques:
    if latex_blocks:
        st.success(f"Se encontraron **{len(latex_blocks)}** bloques matemáticos en el archivo.")
        for i, b in enumerate(latex_blocks):
            ico = {"theorem": "📐", "lemma": "📎", "proof": "✏️", "definition": "📖",
                   "conjecture": "❓", "corollary": "➡️", "proposition": "💡"}.get(b["type"], "•")
            with st.expander(f"{ico} **{b['type'].capitalize()}** #{i+1} "
                             f"— {_strip_latex(b['content'])[:70]}…"):
                st.code(b["content"][:800], language="latex")
    else:
        if is_latex or ext in (".tex", ".latex"):
            st.warning("No se encontraron entornos theorem/lemma/proof explícitos. "
                       "Se analizará el archivo completo.")
        else:
            st.info("Archivo de texto plano — se analizará el contenido completo.")

# ─── Revisar TU prueba ────────────────────────────────────────────────────────
if mode == _MODO_REVISAR:
    _pinta_modo_revisar(text_original, fname, ext, is_latex)
    st.stop()

# ─── El documento entero, enunciado a enunciado ──────────────────────────────
if mode == _MODO_DOCUMENTO:
    _pinta_modo_documento(text_original, fname)
    st.stop()

# ─── Selector de contenido a verificar ───────────────────────────────────────

st.divider()
st.markdown("### 🎯 ¿Qué quieres verificar?")

if latex_blocks:
    block_options = {
        f"[{i+1}] {b['type'].capitalize()} — {_strip_latex(b['content'])[:60]}…": i
        for i, b in enumerate(latex_blocks)
    }
    block_options["📄 Analizar el archivo completo"] = -1

    selected_label = st.selectbox(
        "Selecciona el bloque o el documento completo",
        list(block_options.keys()),
        label_visibility="collapsed",
    )
    selected_idx = block_options[selected_label]

    if selected_idx == -1:
        content_to_verify = text_original[:max_chars]
        content_type = "documento completo"
    else:
        content_to_verify = latex_blocks[selected_idx]["content"]
        content_type = latex_blocks[selected_idx]["type"]
else:
    content_to_verify = text_original[:max_chars]
    content_type = "texto"

with st.expander("Ver lo que se enviará al NLE", expanded=False):
    st.code(content_to_verify[:1500], language="latex" if _is_latex_content(content_to_verify) else "text")
    if len(content_to_verify) > 1500:
        st.caption(f"… y {len(content_to_verify)-1500} caracteres más.")
    st.caption(f"Total: {len(content_to_verify):,} caracteres · Tipo: {content_type}")

# ─── Verificación ─────────────────────────────────────────────────────────────

st.divider()

# Validar que hay API key antes de mostrar el botón
_is_demo_mode = (v_provider == "Demo (sin API key)")
if not v_api_key and not _is_demo_mode:
    st.warning(
        f"⚠️ Introduce tu **{v_cfg['key_label']}** en el panel izquierdo para usar el Verificador. "
        f"Si acabas de ponerla en el chat principal y estás en la misma pestaña, "
        f"ya debería aparecer pre-rellenada arriba."
    )
if _is_demo_mode:
    st.info(
        "ℹ️ **Modo demo** — sin API key solo se muestra contenido educativo estático. "
        "Para verificación real con Lean 4, selecciona **Anthropic**, **Google** o **Groq** "
        "e introduce tu API key en el panel izquierdo.",
        icon=None,
    )

col_btn, col_hint = st.columns([2, 3])
with col_btn:
    run = st.button("🔬 Verificar con Lean 4", type="primary", width="stretch",
                    disabled=(not v_api_key and not _is_demo_mode))
with col_hint:
    _model_str = f"`{v_model}`" if not _is_demo_mode else "modo demo"
    st.markdown(
        f"<div style='padding:.6rem;color:#6e7681;font-size:.85rem'>"
        f"Proveedor: <b>{v_provider}</b> · modelo {_model_str}<br>"
        f"Primera verificación del día puede tardar <b>~2 min</b> (carga de Mathlib).</div>",
        unsafe_allow_html=True,
    )

# EL RESULTADO SE GUARDA EN LA SESIÓN (15-11-2026). Antes solo existía en la
# ejecución en que se pulsaba «Verificar»: cualquier botón de debajo —ver la
# consulta en el grafo, seguir en el chat— volvía a ejecutar la página, `run`
# valía False y la página se paraba aquí, así que esos botones no hacían nada.
# Ahora el resultado sigue a la vista mientras el texto, el encargo y el modelo
# sean los mismos, y se vuelve a verificar solo si se pulsa otra vez.
_clave_verif = (fname, mode, v_model, content_to_verify)
_guardado = st.session_state.get("_verificacion")
if not run and not (_guardado and _guardado.get("clave") == _clave_verif):
    st.stop()

if run:
    # ─── Ejecutar verificación ────────────────────────────────────────────────
    prompt = _build_verify_prompt(content_to_verify, fname, mode, content_type)

    nucleo = _get_nucleo()
    if nucleo is None:
        st.error("El Núcleo no está disponible. Recarga la aplicación.")
        st.stop()

    # Configurar el LLM con los valores del sidebar de esta página
    try:
        nucleo.reconfigure_llm(
            _PROVIDER_MAP.get(v_provider, "demo"),
            v_model,
            v_api_key,
            v_max_tokens,
        )
    except Exception as _recfg_err:
        st.warning(f"No se pudo reconfigurar el LLM: {_recfg_err}")

    t0 = time.time()
    _lean_info = st.info(
        "⏳ El NLE está formalizando en Lean 4… "
        "La **primera verificación del día** puede tardar hasta ~2 minutos "
        "mientras Mathlib carga sus módulos compilados (.olean). "
        "Las verificaciones siguientes serán rápidas (~10 s).",
        icon=None,
    )

    try:
        with st.spinner("Verificando con Lean 4 + Mathlib…"):
            # qué se pide lo dice el modo; dentro del encargo va el documento, y sus
            # palabras no piden nada (28-12-2026)
            nr = nucleo.process_sync(prompt, pide="demostrar")
        elapsed = time.time() - t0
        _lean_info.empty()
    except Exception as e:
        import traceback, logging
        logging.getLogger(__name__).error(
            f"Error verificador: {e}\n{traceback.format_exc()}"
        )
        _lean_info.empty()
        st.error(f"Error durante la verificación: {e}")
        with st.expander("🔍 Traceback completo"):
            st.code(traceback.format_exc())
        st.stop()
    st.session_state["_verificacion"] = {"clave": _clave_verif, "nr": nr,
                                         "elapsed": elapsed}
else:
    nr, elapsed = _guardado["nr"], _guardado["elapsed"]

# ─── Mostrar resultado ────────────────────────────────────────────────────────

conf     = getattr(nr, "confidence", 0.5)
lean_res = getattr(nr, "lean_result", None)
_meta_v  = getattr(nr, "metadata", None) or {}
_vstatus = _meta_v.get("verification_status", "")

# EL VEREDICTO ES EL DE LEAN, NO UN UMBRAL DE «CONFIANZA» (15-11-2026).
#
# Esto decía «Verificado formalmente» si la confianza pasaba de 0,9. La
# confianza es una cifra fija que el código pone según el veredicto, no una
# probabilidad medida, y el umbral no distinguía los ocho veredictos: una
# negación verificada —el enunciado es FALSO— podía salir como «verificado».
# Ahora se nombra el veredicto que dio el camino, con las mismas palabras que
# el panel y el informe.
from nucleo.explicabilidad import VEREDICTO as _VEREDICTO
from nucleo.utils.informe_pdf import VEREDICTOS as _TITULOS
_titulo_v = _TITULOS.get(_vstatus, ("Respuesta sin verificación formal", "gris"))[0]
_texto_v = _VEREDICTO.get(_vstatus, "esta respuesta no pasó por Lean.")
_texto_v = _texto_v[:1].upper() + _texto_v[1:]
if _vstatus == "verificado":
    st.success(f"✅ **{_titulo_v}.** {_texto_v}")
elif _vstatus == "refutado":
    st.info(f"🔍 **{_titulo_v}.** {_texto_v}")
elif _vstatus in ("parcial", "timeout", "sin_entorno"):
    st.warning(f"⚠️ **{_titulo_v}.** {_texto_v}")
else:
    st.error(f"❌ **{_titulo_v}.** {_texto_v}")

mc1, mc2, mc3 = st.columns(3)
mc1.metric("Veredicto", _vstatus or "—")
mc2.metric("Tiempo", f"{elapsed:.1f} s")
if lean_res:
    status_label = {
        "SUCCESS":       "✅ Lean OK",
        "SORRY":         "⚠️ Sorry parcial",
        "ERROR":         "❌ Error Lean",
        "TIMEOUT":       "⏱ Timeout",
        "NOT_AVAILABLE": "☁️ Sin entorno",
    }.get(lean_res.status.name if hasattr(lean_res.status, "name") else str(lean_res.status), "—")
    mc3.metric("Lean 4", status_label)
else:
    mc3.metric("Lean 4", "—")

st.divider()
st.markdown("### 📊 Análisis del NLE")
st.markdown(nr.content)

# ─── Detalle del error Lean (cuando hay error real de compilación) ────────────
if lean_res and hasattr(lean_res, "status") and lean_res.status.name == "ERROR":
    with st.expander("🔍 Ver error exacto de Lean 4"):
        _lean_msgs = getattr(lean_res, "messages", []) or []
        if _lean_msgs:
            for _m in _lean_msgs:
                # messages is list[dict] from Lean JSON output
                if isinstance(_m, dict):
                    _sev_str = str(_m.get("severity", "info")).lower()
                    _msg     = _m.get("data", _m.get("message", str(_m)))
                    _pos_d   = _m.get("pos") or {}
                    _loc     = f" (línea {_pos_d['line']})" if _pos_d.get("line") else ""
                else:
                    # LeanMessage object (future-proof)
                    _sev_obj = getattr(_m, "severity", None)
                    _sev_str = (getattr(_sev_obj, "name", str(_sev_obj)) or "info").lower()
                    _msg     = getattr(_m, "message", str(_m))
                    _pos_obj = getattr(_m, "position", None)
                    _loc     = f" (línea {_pos_obj.line})" if _pos_obj else ""
                if _sev_str == "error":
                    st.error(f"**Error{_loc}:** {_msg}")
                elif _sev_str == "warning":
                    st.warning(f"**Advertencia{_loc}:** {_msg}")
                else:
                    st.info(_msg)
        else:
            st.code(getattr(lean_res, "output", "sin output"), language="text")
        # DE QUIÉN ES EL CÓDIGO (20-11-2026). Si el fichero traía código Lean,
        # el error es de ese código, no del modelo; y no se compila «tal cual»:
        # el sistema le pone su cabecera de imports, así que la línea puede
        # no coincidir con la de tu fichero.
        if (getattr(nr, "metadata", None) or {}).get("codigo_del_usuario"):
            st.caption(
                "💡 Este error es de tu código Lean, no de un modelo. La línea es la del "
                "código que vio Lean: el sistema le cambia la cabecera de imports, así que "
                "puede no coincidir con la de tu fichero."
            )
        else:
            st.caption(
                "💡 Este error es del código Lean que escribió el modelo, no de tu texto. "
                "Puedes reformular el texto con más detalle, o pegar tú el código Lean "
                "en el chat: un mensaje que trae código Lean se compila sin pasar por el "
                "modelo."
            )

# ─── El rastro de la consulta y el informe ───────────────────────────────────
#
# LO MISMO QUE EN EL CHAT (15-11-2026). La verificación pasa por el mismo
# camino y deja el mismo rastro —qué activó el texto en el grafo, qué se le
# pasó al modelo, qué dijo Lean, qué usó Lean de verdad y dónde vive en
# Mathlib—, pero esta página no lo enseñaba, y su PDF era el sencillo, sin un
# solo grafo. Ahora el panel y el informe son los del chat.
_explic_v = _meta_v.get("explicabilidad") or {}
try:
    from nucleo.utils.panel_app import boton_pdf, pinta_explicacion
    from datetime import datetime as _dt
    pinta_explicacion(_explic_v)
    _lean_code = ""
    try:
        from nucleo.utils.informe_pdf import separar_codigo
        _lean_code = separar_codigo(nr.content)[1]
    except Exception:
        pass
    boton_pdf(
        consulta=content_to_verify, respuesta=nr.content, explic=_explic_v,
        veredicto=_vstatus, area=_meta_v.get("area", ""), modelo=v_model,
        lean_code=_lean_code, confianza=conf, segundos=elapsed,
        origen="verificador", encargo=mode, adjunto=fname,
        clave="_pdf_verificador",
        fichero=f"verificacion_{fname.replace('.', '_')}_{_dt.now().strftime('%Y%m%d_%H%M%S')}.pdf",
        etiqueta="⬇️ Descargar el informe en PDF", ancho="stretch")
except Exception as _pdf_err:
    st.caption(f"Informe no disponible: {_pdf_err}")

# ─── Para la página de visualizaciones ───────────────────────────────────────
# Lo que «Tu consulta en el grafo» dibuja entero: el rastro de ESTA consulta.
st.session_state["current_query"] = content_to_verify
st.session_state["ultima_explicacion"] = _explic_v

st.divider()
col_v1, col_v2 = st.columns(2)
with col_v1:
    if st.button("📊 Ver esta consulta en el grafo de conceptos →", width="stretch"):
        st.switch_page("pages/1_Visualizaciones.py")
with col_v2:
    if st.button("💬 Continuar en el chat →", width="stretch"):
        st.session_state["_pending_query"] = (
            f"Analiza y explica la verificación del archivo `{fname}`, "
            f"cuyo veredicto fue «{_vstatus or 'sin verificar'}»"
        )
        home = st.session_state.get("_home_page")
        if home:
            st.switch_page(home)
        else:
            st.rerun()
