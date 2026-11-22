# -*- coding: utf-8 -*-
"""El panel de explicabilidad y el botón del informe, para las páginas de la app.

POR QUÉ UN SOLO SITIO (15-11-2026). El chat tenía su panel «Cómo se llegó a
esta respuesta» y su botón de PDF; el Verificador y Consultores Avanzados no
tenían ni lo uno ni lo otro, aunque sus consultas pasan por el mismo camino y
dejan el mismo rastro. Con un módulo común, las tres páginas enseñan lo mismo
de la misma consulta: el proceso paso a paso, los grafos y el informe.

Streamlit se importa dentro de las funciones: este módulo se puede importar
—y probar— sin una sesión de Streamlit.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional


def pinta_explicacion(explic: Optional[dict], titulo: str = "🔍 Cómo se llegó a esta respuesta",
                      abierto: bool = False) -> None:
    """El panel plegado: los pasos, el grafo de lo que se creyó frente a lo que
    usó Lean y, si lo hay, dónde vive en Mathlib."""
    import streamlit as st
    ex = explic or {}
    if not ex.get("pasos"):
        return
    with st.expander(titulo, expanded=abierto):
        try:
            from nucleo.explicabilidad import Explicacion, Paso, en_markdown
            e = Explicacion(pasos=[Paso(**d) for d in ex.get("pasos", [])],
                            apagadas=ex.get("apagadas", []), coste=ex.get("coste", {}))
            st.markdown(en_markdown(e), unsafe_allow_html=True)
        except Exception as err:                                # noqa: BLE001
            st.caption("no se pudo montar el panel: %s" % err)
        grafos = ex.get("grafos") or {}
        try:
            from nucleo.utils import grafo_dot as gd
            dot = gd.dot_de_subcarcaj(grafos.get("comparacion"), "comparacion")
            if dot:
                st.markdown("**Lo que activaron tus palabras y lo que usó Lean, en el grafo**")
                st.graphviz_chart(dot, use_container_width=False)
                st.caption(gd.leyenda(grafos.get("comparacion")))
            elif ex.get("dibujo"):
                # una respuesta guardada antes del 15-11-2026: solo trae el DOT
                st.graphviz_chart(ex["dibujo"], use_container_width=False)
            dm = gd.dot_de_mathlib(grafos.get("mathlib"))
            if dm:
                st.markdown("**Dónde vive en Mathlib lo que usó Lean**")
                st.graphviz_chart(dm, use_container_width=False)
                st.caption("El módulo de cada constante lo dice Lean. En verde, las "
                           "carpetas de Mathlib que son nodos del grafo; en gris, las "
                           "que son áreas.")
        except Exception as err:                                # noqa: BLE001
            st.caption("no se pudo dibujar el grafo: %s" % err)
        st.caption("El informe en PDF lleva todo esto entero: la búsqueda en el grafo, "
                   "las tácticas, lo que usó Lean, dónde vive en Mathlib y cada paso "
                   "con la medida en que se apoya.")


def boton_pdf(consulta: str, respuesta: str, explic: Optional[dict], clave: str,
              fichero: str, veredicto: str = "", area: str = "", modelo: str = "",
              lean_code: str = "", momento: Optional[datetime] = None,
              confianza: float = 0.0, segundos: Optional[float] = None,
              origen: str = "chat", encargo: str = "", adjunto: str = "",
              etiqueta: str = "⬇️ PDF", ancho: str = "content", cita: str = "",
              donde: str = "") -> None:
    """El botón que descarga el informe de una consulta.

    EL PDF SE COMPONE AL PULSAR, NO AL PINTAR LA PÁGINA: `st.download_button`
    admite una función como `data` y la llama al pulsar. Componerlo con LaTeX
    tarda unos segundos, y hacerlo en cada redibujado dejaría la página parada.
    Si en el equipo no hay LaTeX, o no compila, sale el PDF sencillo de siempre
    (`nucleo/utils/informe_pdf.py::pdf_de_la_respuesta`).
    """
    import streamlit as st
    _momento = momento or datetime.now()

    def _hace_el_pdf():
        from nucleo.utils.informe_pdf import pdf_de_la_respuesta
        return pdf_de_la_respuesta(
            consulta, respuesta, explic=explic, lean_code=lean_code,
            veredicto=veredicto, area=area, modelo=modelo, momento=_momento,
            confianza=confianza, segundos=segundos, origen=origen,
            encargo=encargo, adjunto=adjunto, cita=cita, donde=donde)

    # `on_click="ignore"`: descargar no vuelve a ejecutar la página. En el
    # Verificador el resultado solo existe tras pulsar «Verificar»; con el
    # redibujado por defecto, descargar el PDF lo hacía desaparecer.
    st.download_button(
        etiqueta, data=_hace_el_pdf, file_name=fichero, mime="application/pdf",
        key=clave, width=ancho, on_click="ignore",
        help="El informe de esta consulta: la respuesta con sus fórmulas, el código "
             "de Lean, los grafos de la búsqueda y de lo que usó Lean, dónde vive "
             "en Mathlib y el proceso paso a paso. Tarda unos segundos en componerse.")
