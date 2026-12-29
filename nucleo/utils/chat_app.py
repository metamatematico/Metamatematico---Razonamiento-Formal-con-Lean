# -*- coding: utf-8 -*-
"""Cómo se pinta una respuesta del chat, y sus botones.

Vive fuera de `app.py` porque importar `app.py` lo ejecuta entero, y así los botones
se pueden probar pulsándolos (`tests/test_chat_app.py`)."""
from __future__ import annotations

from datetime import datetime

import streamlit as st

from nucleo.utils.panel_app import boton_pdf, pinta_explicacion


def vuelve_a_preguntar(item: dict, quitar: bool = False) -> None:
    """`on_click`: manda otra vez la misma consulta. Corre ANTES de repintar, así
    que no depende de en qué rama estaba el botón."""
    st.session_state["_pending_query"] = item.get("prompt") or item["q"]
    st.session_state["_pending_query_display"] = item["q"]
    st.session_state["_pending_doc"] = item.get("archivo") or ""
    if quitar and item in st.session_state.history:
        st.session_state.history.remove(item)


def opina(item: dict, vale: bool) -> None:
    """`on_click` de «¿es lo que preguntaste?». Se guarda con la prueba
    (`nucleo/memoria_de_pruebas.py`): decide si se vuelve a servir."""
    from nucleo.arranque_de_la_app import _get_nucleo
    nucleo = _get_nucleo()
    if nucleo is not None and nucleo.opinar(item.get("id_prueba", ""), vale):
        item["opinion"] = vale
    else:
        item["opinion_error"] = True


def _pregunta_si_era_eso(item: dict, idx: int) -> None:
    """Lean comprueba el teorema, no que sea la pregunta: eso solo lo sabe quien
    preguntó. Sustituye a 👍/👎 (27-12-2026), que no servían para nada."""
    if not item.get("id_prueba"):
        return
    opinion = item.get("opinion")
    if opinion is None:
        c_q, c_si, c_no = st.columns([6, 1, 1])
        c_q.caption("¿Lo que comprobó Lean responde a lo que preguntaste?")
        c_si.button("Sí", key=f"_era_si_{idx}", on_click=opina, args=(item, True))
        c_no.button("No", key=f"_era_no_{idx}", on_click=opina, args=(item, False))
        if item.get("opinion_error"):
            st.caption("No se pudo guardar tu respuesta.")
    elif opinion:
        st.caption("✔️ Dijiste que responde a tu pregunta. Si la repites, Lean "
                   "comprobará esta misma prueba y no se pagará otra vez al modelo.")
    else:
        c_q, c_otra = st.columns([5, 3])
        c_q.caption("Dijiste que no responde a tu pregunta. Esta prueba no se volverá a dar "
                    "aquí, y al modelo se le dirá qué enunciado no era.")
        c_otra.button("Volver a intentarlo", key=f"_otra_{idx}",
                      on_click=vuelve_a_preguntar, args=(item,))


def pinta_respuesta(item: dict, idx: int, ultima: bool = False) -> None:
    """Una respuesta del chat, recién dada o antigua: las dos se pintan aquí.

    Hasta el 27-12-2026 la recién dada se pintaba aparte, dentro de `if prompt`. Al
    pulsar uno de sus botones la página se ejecuta otra vez sin `prompt`, el botón
    ya no existía y el clic se perdía."""
    if item.get("fallo"):
        st.error(item["a"])
        if ultima:
            st.button("Volver a intentarlo", key=f"_reintenta_{idx}",
                      on_click=vuelve_a_preguntar, args=(item, True))
        return
    st.markdown(item["a"])
    # POR QUE PLEGADO Y NO ABIERTO. El alumno vino a por una demostracion; el
    # proceso es lo segundo. Pero tiene que ESTAR, y a un clic.
    # EL PANEL Y SU GRAFO salen de `nucleo/utils/panel_app.py`, el mismo para el
    # chat, el Verificador y Consultores Avanzados: lo que activaron las palabras
    # frente a lo que Lean usó, y dónde vive en Mathlib (15-11-2026).
    pinta_explicacion(item.get("explic") or {})
    _pregunta_si_era_eso(item, idx)
    tok_str = (f' · {item["in_tok"]}→{item["out_tok"]} tok' if item.get("in_tok") else "")
    _cap_c, _pdf_c = st.columns([8, 2])
    with _cap_c:
        st.caption(f'◆ {item["model"]} · {item["t"]}s{tok_str}')
    with _pdf_c:
        try:
            _momento = datetime.strptime(
                datetime.now().strftime(f"%Y%m%d {item.get('ts', '00:00')}"), "%Y%m%d %H:%M")
            boton_pdf(
                consulta=item["q"], respuesta=item["a"],
                explic=item.get("explic") or {},
                veredicto=item.get("vstatus", ""), area=item.get("area", ""),
                modelo=item.get("modelo", ""), lean_code=item.get("lean", ""),
                confianza=item.get("conf", 0.0), momento=_momento,
                segundos=item.get("t"), clave=f"_pdf_hist_{idx}", adjunto=item.get("archivo", ""),
                fichero=f"metamat_hist_{idx}.pdf")
        except Exception as _pdf_err:                           # noqa: BLE001
            st.caption(f"PDF: {_pdf_err}")
