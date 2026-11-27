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
.block-container { padding-top: 1.5rem; }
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
        # Pre-rellenar con el valor del chat principal (misma sesión) o variable de entorno
        _pre = st.session_state.get("_api_key", "")
        if not _pre and v_cfg["env_var"]:
            try:
                _pre = st.secrets.get(v_cfg["env_var"], "")
            except Exception:
                _pre = os.environ.get(v_cfg["env_var"], "")
        # Force-sync: once a keyed widget exists in session_state, value= is ignored.
        if _pre:
            st.session_state["_v_api_key_input"] = _pre
        v_api_key = st.text_input(
            v_cfg["key_label"],
            value=_pre,
            type="password",
            placeholder=v_cfg["key_placeholder"],
            help=v_cfg.get("key_help", ""),
            key="_v_api_key_input",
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
    # Sincronizar API key en env var y session_state para que persista entre páginas
    if v_api_key:
        st.session_state["_api_key"] = v_api_key
        _key_env_map = {
            "anthropic": "ANTHROPIC_API_KEY",
            "google":    "GOOGLE_API_KEY",
            "groq":      "GROQ_API_KEY",
            "deepseek":  "DEEPSEEK_API_KEY",
        }
        _env_name = _key_env_map.get(_PROVIDER_MAP.get(v_provider, ""), "")
        if _env_name:
            os.environ[_env_name] = v_api_key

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
    "**Revisar una demostración** comprueba en Lean TU prueba: paso a paso si es texto, "
    "declaración por declaración si es Lean, y te da el análisis en PDF. Con un documento "
    "entero —un paper, unos apuntes—, el modo **Demostrar los enunciados del documento** saca "
    "sus enunciados matemáticos y formaliza y demuestra en **Lean 4** cada uno por "
    "separado. Con una sola demostración o conjetura, los demás modos la formalizan y "
    "te dicen qué contestó Lean. Lean comprueba el código, no tu texto: "
    "que el enunciado formal diga lo mismo que el tuyo lo tienes que mirar tú, y "
    "por eso se te enseña, junto con el rastro de la consulta en el grafo de "
    "conceptos, en Lean y en Mathlib. Todo eso va también en el informe en PDF."
)
st.divider()


# ─── Extracción de texto ──────────────────────────────────────────────────────

def _extract_pdf(data: bytes) -> str:
    try:
        import fitz
        doc = fitz.open(stream=data, filetype="pdf")
        pages_text = [page.get_text("text") for page in doc]
        doc.close()
        return "\n\n".join(pages_text)
    except Exception as e:
        return f"[Error al leer el PDF: {e}]"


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
    markers = [r'\begin{', r'\end{', r'\frac', r'\forall', r'\exists',
               r'\mathbb', r'\mathcal', r'\sum', r'\prod', r'\int']
    return any(m in text for m in markers)


# ─── Nucleo — compartido con app.py via cache_resource ────────────────────────

def _get_nucleo():
    for mod_name in ("__main__", "app"):
        mod = sys.modules.get(mod_name)
        if mod is not None and hasattr(mod, "_get_nucleo"):
            return mod._get_nucleo()
    import importlib
    root = str(Path(__file__).parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)
    return importlib.import_module("app")._get_nucleo()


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
        st.graphviz_chart(dibujo, width="stretch")
    except Exception:                                               # noqa: BLE001
        st.code(dibujo, language="dot")


_MODO_REVISAR = "Revisar una demostración"


def _es_codigo_lean(texto: str, ext: str) -> bool:
    """Un `.lean`, un bloque ```lean, o un `.txt` con declaraciones de Lean."""
    import re as _re
    if ext == ".lean" or "```lean" in (texto or ""):
        return True
    return ext == ".txt" and bool(_re.search(
        r"(?m)^\s*(?:theorem|lemma|example)\b[^\n]*(?::=|\bwhere\b)", texto or "")) and \
        bool(_re.search(r"(?m)^\s*import\s+Mathlib", texto or ""))


def _pinta_modo_revisar(texto: str, fname: str, ext: str, es_latex: bool) -> None:
    """Revisar la prueba DE LA PERSONA, no escribir otra (20-11-2026).

    POR QUÉ. «Verificar demostración» (quitado el 21-11-2026) pedía al modelo que
    opinara: Lean comprobaba la prueba que escribía el modelo, nunca la tuya. Aquí:
      · si traes Lean, se compila TAL CUAL y se dice por declaración si está
        completa, dónde falla y con qué meta, o qué hueco deja (sin modelo);
      · si traes un PDF, un LaTeX o un texto, se sacan sus enunciados con su
        prueba (sin modelo), se leen los pasos de las que marques (una
        llamada por prueba; puedes corregir la lectura), y cada paso se
        escribe en Lean y Lean dice si se sigue, si hay un contraejemplo o si
        no lo decidió (otra llamada por prueba).
    Todo acaba en un informe en PDF. El diseño: tmp/revisor_diseno.md."""
    import hashlib
    from datetime import datetime as _dt
    import pandas as _pd_
    from nucleo import documento as _doc
    from nucleo.explicabilidad import coste_en_palabras
    from nucleo.revisor import lectura as _lec
    from nucleo.revisor import pruebas_del_documento as _pdd
    from nucleo.revisor.decidir import ESTADOS as _EST
    from nucleo.revisor.decidir import frase_de_estructura as _frase_de_estructura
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
                 "cada declaración, los contraejemplos y el fichero que comprobó Lean.")

    # ── EL CAMINO LEAN: sin modelo ──────────────────────────────────────────
    if _es_codigo_lean(texto, ext):
        from nucleo.revisor.lean_ajeno import ESTADOS as _EL, codigo_de, revisar_sync
        st.markdown(
            "Tu archivo trae **código Lean**: se compila **tal cual** —sin reescribirlo— y "
            "Lean dice, declaración por declaración, si está completa, en qué línea falla y "
            "con qué meta, o qué hueco (`sorry`) deja. **No usa ningún modelo ni gasta API.** "
            "Con `import Mathlib` tarda entre uno y dos minutos en este equipo.")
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
        _boton_pdf([], r, "⬇️ Informe de la revisión (PDF)")
        return

    # ── EL CAMINO DE TEXTO ──────────────────────────────────────────────────
    piezas = [p.a_dict() for p in _pdd.extraer(texto, es_latex=es_latex)]
    if not piezas:
        piezas = [{"numero": 1, "tipo": "", "nombre": "", "titulo": "El texto entero",
                   "enunciado": "", "prueba": texto[:12000], "inicio": 0}]
        st.info("No encontré enunciados con su prueba (ni «Proof.» … «□», ni entornos "
                "`proof`): se revisa el texto entero como una sola prueba.")
    else:
        st.markdown(
            "Encontré **%d** enunciados con su prueba, sin usar ningún modelo. Marca los que "
            "quieras revisar. Para cada uno: **1** · el modelo lee los pasos de la prueba "
            "(una llamada) y tú puedes corregir esa lectura; **2** · cada paso se escribe en "
            "Lean (otra llamada) y Lean dice si se sigue de lo anterior, si encontró un "
            "contraejemplo o si no lo pudo decidir. Lean solo puede usar lo que Mathlib "
            "tiene: un paso que se apoya en una teoría que Mathlib no tiene saldrá «no se "
            "pudo escribir en Lean» o «Lean no lo decidió», y eso no es un juicio sobre la "
            "prueba." % len(piezas))
        if ext == ".pdf":
            st.caption("Del PDF se lee texto plano: los exponentes y los subíndices se pierden "
                       "(x² puede salir «x2»). Si tienes el .tex, súbelo.")
    marcadas = []
    for p in piezas:
        n = p["numero"]
        with st.container(border=True):
            c1, c2 = st.columns([0.06, 0.94])
            with c1:
                m = st.checkbox("revisar", key="_rev_marca_%s_%d" % (clave[:10], n),
                                value=len(piezas) == 1, label_visibility="collapsed")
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

    if v_provider == "Demo (sin API key)":
        st.info("Leer los pasos y escribirlos en Lean necesita un modelo de verdad: elige un "
                "proveedor en el panel izquierdo. Si tu prueba está en Lean, sube el `.lean`: "
                "ese camino no usa modelo.")
        return
    if not v_api_key:
        st.warning(f"Introduce tu **{v_cfg['key_label']}** en el panel izquierdo.")
        return

    def _texto_de(p: dict) -> str:
        return ("%s\n\nDemostración:\n%s" % (p["enunciado"], p["prueba"])).strip()

    if st.button("📖 1 · Leer los pasos de las %d marcadas" % len(marcadas),
                 disabled=not marcadas, key="_rev_leer",
                 help="Una llamada al modelo por prueba. Luego puedes corregir la lectura."):
        nucleo = _nucleo_listo()
        barra = st.progress(0.0)
        for k, p in enumerate(marcadas):
            barra.progress(k / len(marcadas), text="Leyendo la prueba %d…" % p["numero"])
            lect = _lec.leer_sync(nucleo, _texto_de(p), "%s · %s" % (fname, p["titulo"]))
            estado["lecturas"][str(p["numero"])] = lect.a_dict()
        barra.progress(1.0, text="Leídas.")
        st.session_state["_rev_estado"] = estado

    listas = [p for p in marcadas if str(p["numero"]) in estado["lecturas"]]
    corregidas = {}
    for p in listas:
        lect = estado["lecturas"][str(p["numero"])]
        st.markdown("#### Los pasos de %s" % p["titulo"])
        if lect.get("error"):
            st.error(lect["error"])
            continue
        st.caption("Así leyó el modelo tu prueba. Corrige lo que no diga lo que escribiste "
                   "—la clase, lo que afirma, tu razón, qué usa— antes de mandarla a Lean. "
                   "«Supone» abre un caso, un absurdo o la hipótesis de inducción y no se juzga.")
        df = _pd_.DataFrame([{
            "id": x["id"], "clase": x["clase"], "dentro_de": x.get("dentro_de", ""),
            "afirma": x["afirma"], "porque": x.get("porque", ""),
            "hechos": "; ".join(x.get("hechos") or []), "usa": ", ".join(x.get("usa") or []),
            "cita": x.get("cita", ""), "avisos": " | ".join(x.get("problemas") or [])}
            for x in lect["pasos"]])
        editado = st.data_editor(
            df, key="_rev_editor_%s_%s" % (clave[:10], p["numero"]), hide_index=True,
            width="stretch", disabled=["id", "cita", "avisos"],
            column_config={"clase": st.column_config.SelectboxColumn(
                "clase", options=list(_lec.CLASES), required=True)})
        # cada paso parte del original: la tabla no tiene su subclase (absurdo,
        # caso…), y rehacerlo desde ella la perdía (la revisión adversarial, 21-11)
        corregidas[str(p["numero"])] = _lec.corregida(lect, editado.to_dict("records"))

    if listas and st.button("🔬 2 · Escribir en Lean y comprobar", type="primary",
                            key="_rev_comprobar",
                            help="Una llamada al modelo por prueba para escribir cada paso en "
                                 "Lean; después todo lo decide Lean. Unos minutos por prueba."):
        from nucleo.revisor.texto import revisar_texto_sync
        nucleo = _nucleo_listo()
        barra = st.progress(0.0)
        for k, p in enumerate(listas):
            if str(p["numero"]) not in corregidas:
                continue
            barra.progress(k / len(listas),
                           text="Prueba %d: escribiendo los pasos en Lean y comprobando…"
                                % p["numero"])
            lect = _lec.Lectura.de_dict(corregidas[str(p["numero"])])
            try:
                rev = revisar_texto_sync(nucleo, _texto_de(p), "%s · %s" % (fname, p["titulo"]),
                                         lectura=lect)
            except Exception as e:                              # noqa: BLE001
                # una prueba que falla no se lleva las demás (la revisión adversarial)
                st.error("Prueba %d: la revisión falló (%s). Sigo con las demás."
                         % (p["numero"], " ".join(str(e).split())[:200]))
                continue
            estado["revisiones"][str(p["numero"])] = rev.a_dict()
        barra.progress(1.0, text="Hecho.")
        st.session_state["_rev_estado"] = estado

    hechas = [(p, estado["revisiones"][str(p["numero"])]) for p in piezas
              if str(p["numero"]) in estado["revisiones"]]
    if not hechas:
        return
    st.markdown("### Lo que dijo Lean")
    st.caption("Lo que está comprobado es el código de Lean. Que cada paso escrito en Lean "
               "diga lo mismo que tu frase no lo comprueba nadie: compáralos en la tabla.")
    for p, rev in hechas:
        titulo, _c = VEREDICTO_PRUEBA.get(rev["veredicto_prueba"], ("Revisión", "gris"))
        pinta = {"bien_hecha": st.success, "no_se_sigue": st.info}.get(
            rev["veredicto_prueba"], st.warning)
        with st.container(border=True):
            st.markdown("**%s**" % p["titulo"])
            pinta(rev["resumen"])
            st.markdown("**El enunciado:** %s." % VEREDICTO_ENUNCIADO.get(
                rev["veredicto_enunciado"], "—"))
            _f = rev.get("formal") or {}
            for _a in _f.get("avisos") or []:
                st.warning(_a)
            if _f.get("citados") or _f.get("abstractos"):
                with st.expander("Lo que la prueba toma de fuera (%d nociones abstractas, "
                                 "%d resultados citados)" % (len(_f.get("abstractos") or []),
                                                             len(_f.get("citados") or []))):
                    st.caption("Mathlib no tiene estas nociones: aquí son abstractas, y lo "
                               "citado entra como hipótesis. Lean comprueba la lógica de la "
                               "prueba relativa a ellas, no los resultados citados.")
                    st.dataframe(_pd_.DataFrame(
                        [{"Nombre": a["nombre"], "En Lean": a["tipo"], "Qué es": "noción abstracta"}
                         for a in _f.get("abstractos") or []]
                        + [{"Nombre": c[0], "En Lean": c[1],
                            "Qué es": (c[2] if len(c) > 2 and c[2] else "citado")}
                           for c in _f.get("citados") or []]),
                        hide_index=True, width="stretch")
            props = {k: (v.get("prop") if isinstance(v, dict) else "")
                     for k, v in ((rev.get("formal") or {}).get("pasos") or {}).items()}
            frases = {x["id"]: (x.get("cita") or x.get("afirma") or "")
                      for x in (rev.get("lectura") or {}).get("pasos") or []}
            filas = []
            for pid, d in (rev.get("decisiones") or {}).items():
                icono, rotulo = _EST.get(d["estado"], ("", d["estado"]))
                porque = []
                if d.get("testigo"):
                    porque.append("contraejemplo: " + ", ".join(
                        "%s = %s" % kv for kv in d["testigo"].items()))
                if d.get("tactica") and d["estado"] != "no_decidido":
                    porque.append("cerró con " + " ".join(d["tactica"].split()))
                if d.get("nota"):
                    porque.append(d["nota"])
                # el pegamento, la inducción, el cierre de un caso: no son frases
                # tuyas, y se dice qué son (antes, su id y «Tu frase» vacía)
                filas.append({"Paso": pid,
                              "Tu frase": (_frase_de_estructura(pid)
                                           or frases.get(pid.partition(".r")[0], "")),
                              "En Lean": props.get(pid, "") or (
                                  (rev.get("formal") or {}).get("conclusion", "")
                                  if pid == "pegamento" else
                                  ((d.get("declaracion") or {}).get("prop") or "")),
                              "Lo que dijo Lean": "%s %s%s" % (
                                  icono, rotulo, " ✓" if d.get("certificado") else ""),
                              "Por qué": "; ".join(porque),
                              # la vuelta por paso (21-11-2026): solo de lo certificado
                              "Conceptos del grafo": _conceptos_es(d.get("conceptos"))})
            if filas:
                st.dataframe(_pd_.DataFrame(filas), hide_index=True, width="stretch")
            _pinta_dibujo_de_lean(rev.get("dibujo") or "")
            if rev.get("fichero"):
                with st.expander("El fichero que comprobó Lean"):
                    st.code(rev["fichero"], language="lean")
    gasto = _doc.gasto_total([l.get("gasto") for l in estado["lecturas"].values()]
                             + [g for _, r in hechas for g in (r.get("gasto") or [])])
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
        f"Se lee el documento **entero** ({leidos} caracteres). Primero el modelo saca "
        "sus enunciados matemáticos, cada uno con sus hipótesis escritas y con las "
        "definiciones que necesita, para que se pueda comprobar solo; lo biológico, lo "
        "empírico y la opinión se quedan fuera. Después, cada enunciado que marques se "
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
    if not uploaded:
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

if not uploaded:
    st.stop()

# ─── Procesar archivo ─────────────────────────────────────────────────────────

raw_bytes = uploaded.read()
fname     = uploaded.name
ext       = Path(fname).suffix.lower()

with st.spinner("Leyendo archivo…"):
    if ext == ".pdf":
        text_original = _extract_pdf(raw_bytes)
        is_latex = False
        latex_blocks: list[dict] = []
    elif ext in (".tex", ".latex"):
        text_original = raw_bytes.decode("utf-8", errors="replace")
        latex_blocks  = _extract_latex_blocks(text_original)
        is_latex      = True
    else:
        text_original = raw_bytes.decode("utf-8", errors="replace")
        is_latex      = _is_latex_content(text_original)
        latex_blocks  = _extract_latex_blocks(text_original) if is_latex else []

# ─── Preview del archivo ──────────────────────────────────────────────────────

st.markdown(f"### 📄 `{fname}`")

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
            nr = nucleo.process_sync(prompt)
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
