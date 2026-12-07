"""
Consultores Avanzados
=====================
Una llamada al modelo escribe N candidatos —su .lean, su estrategia y, si el
problema lo pide, un script de Python—; Lean compila cada .lean y una fórmula
fija los ordena. Los scripts solo se ejecutan si se pulsa «Ejecutar solver».
Este camino no usa el grafo de conceptos para escribir; lo que Lean usó de
cada candidato sí se lleva al grafo y a Mathlib, en el panel y en el informe.
"""
from __future__ import annotations

import asyncio
import io
import json
import sys
import zipfile
from pathlib import Path

# LA CLAVE DEL .env TAMBIÉN AQUÍ (28-11-2026): como en el Verificador, entrar
# directamente en esta página no ejecuta `app.py`, que era el único que lo cargaba
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except Exception:                                              # noqa: BLE001
    pass

import streamlit as st

# ─── Estilo ───────────────────────────────────────────────────────────────────
st.markdown("""
<style>
.block-container { padding-top: 1.5rem; }
h1, h2, h3 { color: #c9d1d9; }
.card {
    background: #131c2e; border: 1px solid #30363d;
    border-radius: 10px; padding: 1rem 1.2rem; margin-bottom: 0.8rem;
}
.badge-ok   { color: #3fb950; font-weight: bold; }
.badge-warn { color: #d29922; font-weight: bold; }
.badge-err  { color: #f85149; font-weight: bold; }
.badge-pend { color: #8b949e; }
</style>
""", unsafe_allow_html=True)

# ─── Botón volver ─────────────────────────────────────────────────────────────
st.title("🔭 Consultores Avanzados")
st.markdown(
    "**Una sola llamada al modelo** escribe **N candidatos**: cada uno con su archivo "
    "`.lean`, una estrategia de prueba en palabras y, si el problema lo pide, un script "
    "de Python. **Lean compila cada `.lean`**; los scripts de Python solo se ejecutan "
    "si pulsas «Ejecutar solver». Los candidatos se ordenan con una fórmula fija.\n\n"
    "A diferencia del chat, aquí el modelo escribe **sin el grafo de conceptos**, sin "
    "traducir la pregunta y sin rondas de reparación con el error de Lean. Lo que Lean "
    "usó de cada candidato sí se lleva al grafo y a Mathlib: lo ves en el panel de cada "
    "candidato y en su informe en PDF."
)

# ─── Nucleo — compartido con app.py ───────────────────────────────────────────

# El arranque, del módulo sin interfaz (28-11-2026): `sys.modules["__main__"]` no es
# app.py, así que siempre se acababa en `import app`, que ejecuta el chat entero aquí
# dentro (StreamlitDuplicateElementId) y arrancaba un segundo Núcleo
from nucleo.arranque_de_la_app import _get_nucleo, _get_nucleo_error  # noqa: E402

nucleo = _get_nucleo()

if nucleo is None:
    st.error("El Núcleo Lógico Evolutivo no está disponible.")
    err = _get_nucleo_error()
    with st.expander("🔍 Detalle del error de inicialización"):
        st.code(err if err else "(sin detalle — ver logs en Manage app)", language="text")

    st.info(
        "Intenta ir al **chat principal** primero para inicializar el sistema, "
        "luego vuelve aquí."
    )
    if st.button("→ Ir al chat principal"):
        home = st.session_state.get("_home_page")
        if home:
            st.switch_page(home)
        else:
            st.rerun()
    st.stop()

# ─── Proveedores (misma tabla que app.py) ────────────────────────────────────

import os as _os

_PROVIDERS_CA = {
    "Anthropic": {
        # `claude-haiku-5-5` se ofrece desde el 13-11-2026; va al final para no
        # cambiar el que sale elegido en esta página.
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
        "models": ["llama-3.3-70b-versatile", "gemma2-9b-it", "mixtral-8x7b-32768"],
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

_PROVIDER_MAP_CA = {
    "Google AI Studio":   "google",
    "Groq (gratis)":      "groq",
    "Anthropic":          "anthropic",
    "DeepSeek":           "deepseek",
    "Demo (sin API key)": "demo",
}

# ─── Panel de configuración ───────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
<div style="padding:0.6rem 0 0.4rem">
  <div style="font-family:'Space Grotesk','Inter',sans-serif;font-size:1rem;font-weight:800;
              background:linear-gradient(120deg,#e8e8ff,#b04fff,#06d6c7);
              -webkit-background-clip:text;-webkit-text-fill-color:transparent;
              background-clip:text">METAMATEMÁTICO</div>
  <div style="font-size:0.65rem;color:#5858a0;margin-top:4px;letter-spacing:.07em;
              text-transform:uppercase;font-weight:600">🔭 Consultores Avanzados</div>
</div>
""", unsafe_allow_html=True)
    st.divider()

    # ── API key (misma lógica que Verificador) ──────────────────────────────
    _prov_list_ca = list(_PROVIDERS_CA.keys())
    _default_prov_ca = st.session_state.get("_provider", "Anthropic")
    _default_idx_ca = _prov_list_ca.index(_default_prov_ca) if _default_prov_ca in _prov_list_ca else 0

    ca_provider = st.selectbox("Proveedor", _prov_list_ca, index=_default_idx_ca, key="_ca_provider")
    ca_cfg = _PROVIDERS_CA[ca_provider]

    ca_api_key = ""
    if ca_cfg["key_label"]:
        # La clave es de su proveedor: ver la nota en `pages/2_Verificador.py`
        # (27-11-2026). Antes se escribía `_api_key` —la del chat, de cualquier
        # proveedor— en el campo en cada ejecución.
        _persist_ca = f"_apikey_persist_{ca_provider}"
        _widget_ca = f"_ca_apikey_{ca_provider}"
        if _widget_ca not in st.session_state:
            _pre_ca = st.session_state.get(_persist_ca, "")
            if not _pre_ca and ca_cfg["env_var"]:
                try:
                    _pre_ca = st.secrets.get(ca_cfg["env_var"], "") or ""
                except Exception:
                    _pre_ca = ""
                _pre_ca = _pre_ca or _os.environ.get(ca_cfg["env_var"], "")
            st.session_state[_widget_ca] = _pre_ca
        ca_api_key = st.text_input(
            ca_cfg["key_label"],
            type="password",
            placeholder=ca_cfg["key_placeholder"],
            help=ca_cfg.get("key_help", ""),
            key=_widget_ca,
        )

    # el modelo del chat, o el barato: ver la nota en `pages/2_Verificador.py`
    _modelos_ca = ca_cfg["models"]
    _pref_ca = st.session_state.get("_model")
    _idx_ca = (_modelos_ca.index(_pref_ca) if _pref_ca in _modelos_ca
               else _modelos_ca.index("claude-haiku-5-5") if "claude-haiku-5-5" in _modelos_ca
               else 0)
    ca_model = st.selectbox("Modelo", _modelos_ca, index=_idx_ca, key="_ca_model")
    ca_max_tokens = st.slider(
        "Tokens máx.", 512, 8192,
        st.session_state.get("_max_tokens", 4096),
        256,
        key="_ca_max_tokens",
    )

    st.divider()

    # ── Configuración del módulo ────────────────────────────────────────────
    st.header("⚙️ Módulo")
    n_candidates = st.slider("Número de candidatos", min_value=1, max_value=6, value=3)
    activate = st.toggle("Activar módulo", value=nucleo.consultores_active)

    if activate and not nucleo.consultores_active:
        try:
            nucleo.set_consultores_mode(n_candidates=n_candidates)
            st.success(f"Módulo activo ({n_candidates} candidatos)")
        except RuntimeError as e:
            st.error(str(e))
    elif not activate and nucleo.consultores_active:
        nucleo.disable_consultores_mode()
        st.info("Módulo desactivado")

    if nucleo.consultores_active:
        if st.button("Actualizar n_candidatos"):
            nucleo.set_consultores_mode(n_candidates=n_candidates)
            st.success(f"Actualizado a {n_candidates} candidatos")

    st.divider()
    if st.button("← Volver al chat", width="stretch", key="_ca_back"):
        home = st.session_state.get("_home_page")
        if home:
            st.switch_page(home)
        else:
            st.rerun()

# ─── Estado del módulo ────────────────────────────────────────────────────────

if not nucleo.consultores_active:
    st.info(
        "El módulo Consultores Avanzados está **desactivado**. "
        "Actívalo en el panel lateral para continuar."
    )
    st.stop()

# ─── Validar API key ──────────────────────────────────────────────────────────

if not ca_api_key and ca_provider != "Demo (sin API key)":
    st.warning(
        f"⚠️ Introduce tu **{ca_cfg['key_label']}** en el panel izquierdo para usar los Consultores. "
        "Si ya la pusiste en el chat principal y estás en la misma pestaña, "
        "debería aparecer pre-rellenada arriba."
    )

# ─── Formulario de consulta ───────────────────────────────────────────────────

st.subheader("Consulta matemática")

query = st.text_area(
    "Enunciado del problema o teorema",
    height=180,
    placeholder=(
        "Ejemplo: Demuestra que para todo entero n ≥ 2, el producto de los primeros n "
        "primos más 1 no es necesariamente primo. Genera candidatos Lean 4 con Mathlib."
    ),
    key="consultores_query",
)

_no_key = not ca_api_key and ca_provider != "Demo (sin API key)"
run_btn = st.button("🚀 Generar artefactos", type="primary",
                    disabled=not query.strip() or _no_key)

# ─── Ejecución ────────────────────────────────────────────────────────────────

def _run_async(coro):
    """Run async coroutine in sync Streamlit context."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result(timeout=300)
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


if run_btn and query.strip():
    # Aplicar la API key seleccionada en el sidebar de esta página
    try:
        nucleo.reconfigure_llm(
            _PROVIDER_MAP_CA.get(ca_provider, "demo"),
            ca_model,
            ca_api_key,
            ca_max_tokens,
        )
    except Exception as _recfg_err:
        st.warning(f"No se pudo reconfigurar el LLM: {_recfg_err}")

    with st.spinner("Generando y verificando artefactos (puede tardar 30-90 s)…"):
        try:
            result = _run_async(nucleo._consultores.process(query.strip()))
            st.session_state["consultores_result"] = result
        except Exception as e:
            st.error(f"Error al procesar: {e}")
            st.stop()

# ─── Resultados ───────────────────────────────────────────────────────────────

result = st.session_state.get("consultores_result")
if result is None:
    st.stop()

if result.error:
    st.error(f"El módulo reportó un error: {result.error}")
    with st.expander("Respuesta LLM cruda"):
        st.code(result.raw_llm_response, language="text")
    st.stop()

# Encabezado de resultados
col_type, col_verified, col_total = st.columns(3)
col_type.metric("Tipo de petición", result.request_type.value.capitalize())
n_verified = sum(
    1 for rc in result.ranked_candidates if rc.candidate.lean_verified is True
)
col_verified.metric("Aceptados por Lean, sin sorry",
                    f"{n_verified}/{len(result.ranked_candidates)}")
best_score = result.best.metrics.total_score if result.best else 0.0
col_total.metric("Puntuación del mejor", f"{best_score:.2f}")

# Resumen ejecutivo
if result.executive_summary:
    st.subheader("Resumen ejecutivo")
    st.markdown(result.executive_summary)

# Spec formal
if result.spec and result.spec.enunciado_formal:
    with st.expander("📋 Especificación formal"):
        st.markdown(f"**Enunciado formal:**\n```\n{result.spec.enunciado_formal}\n```")
        if result.spec.mathlib_anchors:
            st.markdown("**Anclajes Mathlib:**")
            for a in result.spec.mathlib_anchors:
                st.markdown(f"- `{a}`")
        if result.spec.supuestos:
            st.markdown("**Supuestos:** " + "; ".join(result.spec.supuestos))

st.divider()
st.subheader("Candidatos")

# ─── Tabs por candidato ───────────────────────────────────────────────────────

tabs = st.tabs([
    f"#{rc.rank} {rc.candidate.verification_badge}" for rc in result.ranked_candidates
])

for tab, rc in zip(tabs, result.ranked_candidates):
    cand = rc.candidate
    m = rc.metrics

    with tab:
        # Métricas del candidato
        mc1, mc2, mc3, mc4 = st.columns(4)
        mc1.metric("Puntuación total", f"{m.total_score:.2f}")
        mc2.metric("Completitud", f"{m.completeness:.0%}")
        mc3.metric("Lean score", f"{m.lean_score:.2f}")
        # por lo que CONTESTÓ Lean: un candidato que compila con `sorry` salía
        # en rojo, como si no compilara (15-11-2026)
        badge_color = (
            "badge-ok" if cand.lean_status == "SUCCESS" or (cand.lean_verified and not cand.lean_status)
            else "badge-warn" if cand.lean_status in ("SORRY", "TIMEOUT", "NOT_AVAILABLE")
            else "badge-err" if cand.lean_status or cand.lean_verified is False
            else "badge-pend"
        )
        mc4.markdown(
            f'<span class="{badge_color}">{cand.verification_badge}</span>',
            unsafe_allow_html=True,
        )

        if cand.lean_errors:
            with st.expander("⚠️ Errores Lean"):
                for err in cand.lean_errors:
                    st.code(err, language="text")

        # Archivo .lean
        if cand.lean_file:
            st.markdown("**Archivo `.lean`**")
            st.code(cand.lean_file, language="lean")

        # Skeleton
        if cand.proof_skeleton:
            with st.expander("🧩 Skeleton / estrategia de demostración"):
                st.markdown(cand.proof_skeleton)

        # Solver script + botón de ejecución
        if cand.solver_script:
            with st.expander("🐍 Script Python (solver numérico / OR-Tools)"):
                st.code(cand.solver_script, language="python")

            # ── Ejecución del solver ──────────────────────────────────
            run_key = f"run_solver_{rc.rank}"
            res_key = f"solver_result_{rc.rank}"

            col_run, col_timeout = st.columns([2, 1])
            with col_timeout:
                solver_timeout = st.number_input(
                    "Timeout (s)", min_value=5, max_value=300,
                    value=60, key=f"timeout_{rc.rank}",
                    label_visibility="collapsed",
                    help="Tiempo máximo de ejecución del solver",
                )
            with col_run:
                do_run = st.button(
                    "▶ Ejecutar solver",
                    key=run_key,
                    type="primary",
                    width="stretch",
                    help="Ejecuta el script Python y corre el bridge → Lean",
                )

            if do_run:
                from nucleo.consultores.solver_runner import run_full_pipeline
                with st.spinner("Ejecutando solver…"):
                    sr = _run_async(run_full_pipeline(
                        solver_script=cand.solver_script,
                        bridge_script=cand.verification_bridge or "",
                        lean_client=nucleo._lean,
                        solver_timeout=int(solver_timeout),
                    ))
                st.session_state[res_key] = sr

            # ── Mostrar resultado del solver ──────────────────────────
            sr = st.session_state.get(res_key)
            if sr is not None:
                st.markdown("##### Resultado del solver")
                s_col1, s_col2, s_col3 = st.columns(3)
                s_col1.metric("Estado", "OK" if sr.success else "Error")
                s_col2.metric("Tiempo", f"{sr.elapsed_s:.1f}s")
                lean_badge = (
                    "✓ Lean OK" if sr.lean_verified
                    else "✗ Lean error" if sr.lean_verified is False
                    else "— sin bridge" if sr.lean_instance is None
                    else "☁ sin entorno"
                )
                s_col3.metric("Verificación formal", lean_badge)

                if sr.error_msg:
                    if "SyntaxError" in sr.error_msg:
                        st.error(
                            f"**El código Python generado tiene un error de sintaxis** "
                            f"y no se ejecutó.\n\n"
                            f"```\n{sr.error_msg}\n```\n\n"
                            "Puedes editar el script en el bloque de código arriba y volver a intentarlo."
                        )
                    else:
                        st.error(sr.error_msg)

                if sr.stdout:
                    with st.expander("📤 Output del solver", expanded=True):
                        st.code(sr.stdout, language="text")

                if sr.stderr:
                    with st.expander("⚠️ Stderr"):
                        st.code(sr.stderr, language="text")

                if sr.solution:
                    with st.expander("📦 solution.json generado", expanded=True):
                        st.json(sr.solution)

                if sr.lean_instance:
                    with st.expander("📐 Lean generado por el bridge", expanded=True):
                        st.code(sr.lean_instance, language="lean")
                    if sr.lean_errors:
                        with st.expander("❌ Errores Lean del bridge"):
                            for e in sr.lean_errors:
                                st.code(e, language="text")

                # Badge final integrado
                if sr.lean_verified:
                    st.success(
                        "Solución encontrada por el optimizador y "
                        "**verificada formalmente por Lean 4**"
                    )
                elif sr.lean_verified is False:
                    st.warning(
                        "Solución encontrada pero la verificación Lean reportó errores. "
                        "Revisa el bridge o el archivo `.lean`."
                    )
                elif sr.success and sr.solution:
                    st.info(
                        "Solución encontrada. Configura el bridge para verificación formal."
                    )

        # Bridge
        if cand.verification_bridge:
            with st.expander("🌉 Bridge de verificación (solution.json → Lean)"):
                st.code(cand.verification_bridge, language="python")

        # Plan de verificación
        if cand.verification_plan:
            with st.expander("📝 Plan de verificación"):
                for step in cand.verification_plan:
                    st.markdown(f"- {step}")

        # Comandos
        if cand.lean_commands:
            with st.expander("💻 Comandos exactos"):
                st.code("\n".join(cand.lean_commands), language="bash")

        # Descarga de artefactos
        st.divider()
        _download_files: dict[str, bytes] = {}
        if cand.lean_file:
            _download_files[f"candidato_{rc.rank}.lean"] = cand.lean_file.encode()
        if cand.solver_script:
            _download_files[f"solver_{rc.rank}.py"] = cand.solver_script.encode()
        if cand.verification_bridge:
            _download_files[f"bridge_{rc.rank}.py"] = cand.verification_bridge.encode()

        # EL RASTRO DE ESTE CANDIDATO Y SU INFORME (15-11-2026): lo que Lean
        # dijo que usó, llevado al grafo y a Mathlib con las mismas reglas que
        # en el chat, y el proceso dicho entero —una llamada, sin grafo—.
        try:
            from nucleo.consultores.explicacion import explicacion_del_candidato
            from nucleo.utils.panel_app import boton_pdf, pinta_explicacion
            _ex_c = explicacion_del_candidato(nucleo, result, rc)
            pinta_explicacion(_ex_c, titulo="🔍 El rastro de este candidato")
            _respuesta_c = "\n\n".join(x for x in (
                result.executive_summary,
                ("## Estrategia de este candidato\n\n" + cand.proof_skeleton)
                if cand.proof_skeleton else "",
            ) if x)
            boton_pdf(
                consulta=result.query, respuesta=_respuesta_c, explic=_ex_c,
                veredicto=_ex_c.get("veredicto", ""), modelo=ca_model,
                lean_code=cand.lean_file,
                origen="consultores",
                encargo="candidato %d de %d" % (rc.rank, len(result.ranked_candidates)),
                clave=f"_pdf_cand_{rc.rank}",
                fichero=f"consultores_candidato_{rc.rank}.pdf",
                etiqueta=f"⬇️ Informe en PDF (candidato #{rc.rank})")
        except Exception as _ex_err:
            st.caption(f"Informe no disponible: {_ex_err}")

        if _download_files:
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for fname, data in _download_files.items():
                    zf.writestr(fname, data)
            buf.seek(0)
            st.download_button(
                label=f"⬇️ Descargar artefactos (candidato #{rc.rank})",
                data=buf,
                file_name=f"consultores_candidato_{rc.rank}.zip",
                mime="application/zip",
            )

# ─── Audit trace ──────────────────────────────────────────────────────────────

if result.audit:
    with st.expander("🔍 Traza de auditoría"):
        st.json(result.audit.to_dict())

# ─── Descarga global ──────────────────────────────────────────────────────────

st.divider()
st.subheader("Descarga completa")

full_report = {
    "query": result.query,
    "request_type": result.request_type.value,
    "executive_summary": result.executive_summary,
    "spec": {
        "enunciado_formal": result.spec.enunciado_formal if result.spec else "",
        "mathlib_anchors": result.spec.mathlib_anchors if result.spec else [],
    },
    "candidates": [
        {
            "rank": rc.rank,
            "verification_badge": rc.candidate.verification_badge,
            "lean_verified": rc.candidate.lean_verified,
            "sorry_count": rc.candidate.sorry_count,
            "total_score": round(rc.metrics.total_score, 4),
            "lean_file": rc.candidate.lean_file,
            "solver_script": rc.candidate.solver_script,
            "verification_bridge": rc.candidate.verification_bridge,
            "lean_commands": rc.candidate.lean_commands,
        }
        for rc in result.ranked_candidates
    ],
    "audit": result.audit.to_dict() if result.audit else {},
}

st.download_button(
    label="⬇️ Descargar reporte completo (JSON)",
    data=json.dumps(full_report, ensure_ascii=False, indent=2).encode("utf-8"),
    file_name="consultores_reporte.json",
    mime="application/json",
)

# Mega-zip con todo
mega_buf = io.BytesIO()
with zipfile.ZipFile(mega_buf, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("reporte.json", json.dumps(full_report, ensure_ascii=False, indent=2))
    for rc in result.ranked_candidates:
        if rc.candidate.lean_file:
            zf.writestr(f"lean/candidato_{rc.rank}.lean", rc.candidate.lean_file)
        if rc.candidate.solver_script:
            zf.writestr(f"scripts/solver_{rc.rank}.py", rc.candidate.solver_script)
        if rc.candidate.verification_bridge:
            zf.writestr(f"scripts/bridge_{rc.rank}.py", rc.candidate.verification_bridge)
mega_buf.seek(0)
st.download_button(
    label="⬇️ Descargar todo en ZIP",
    data=mega_buf,
    file_name="consultores_artefactos.zip",
    mime="application/zip",
)
