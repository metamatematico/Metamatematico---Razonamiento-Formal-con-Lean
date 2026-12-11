"""
Genera docs/respaldo_lean.tex a partir de data/respaldo_lean.json.

Ninguna cifra del reporte se escribe a mano: si el respaldo cambia, se
regenera y el documento cambia con el. Es la misma disciplina que
docs/funtor_pi.tex.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data" / "respaldo_lean.json"
TEX = RAIZ / "docs" / "respaldo_lean.tex"

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def esc(t: str) -> str:
    """Escapa lo que LaTeX interpreta."""
    # los cuantificadores van al final, para que su $ no se escape: pdflatex
    # no los acepta en texto y xelatex los deja en blanco
    for a, b in [("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"),
                 ("&", r"\&"), ("#", r"\#"), ("$", r"\$"),
                 ("∃", r"$\exists$"), ("∀", r"$\forall$")]:
        t = t.replace(a, b)
    return t


def texto_sorry(d: dict) -> str:
    """
    Los `item` de la seccion de `sorry`, segun lo que la auditoria comprobo.

    Hasta el 10-12-2026 un dato ausente se escribia «Ninguno»: lo mismo daba
    una auditoria sin --sorry que un `lake build` roto. Ahora solo dice
    «Ninguno» una compilacion que termino bien y no aviso de ninguno.
    """
    c = d.get("compilacion")
    if c is not None and not c.get("ok"):
        return (r"\item Sin cifra: \texttt{lake build} no terminó bien ("
                + esc(c.get("motivo") or "") + "), y un fichero que no compila"
                r" no avisa de sus \texttt{sorry}.")
    sorries = d.get("sorries")
    if sorries is None:
        return (r"\item Sin comprobar: la auditoría se corrió sin"
                r" \texttt{-{}-sorry}.")
    if not sorries:
        return r"\item Ninguno."
    return "\n".join(r"\item \texttt{" + esc(s.replace("warning: ", "")) + "}"
                     for s in sorries)


def main() -> int:
    if not DATOS.exists():
        print("falta data/respaldo_lean.json — corre auditar_respaldo_lean.py")
        return 1
    d = json.loads(DATOS.read_text(encoding="utf-8"))

    res, sin, rotas = d["respaldadas"], d["sin_respaldo"], d["mapeo_roto"]
    n = d["auditadas"]
    pct = 100 * len(res) / n

    # Un teorema demuestra; una instancia demuestra las leyes al construirse;
    # una definicion fija la nocion y no demuestra nada de ella. Hasta el
    # 10-12-2026 todo salia como «respaldadas por un teorema», con 10
    # definiciones dentro.
    por_tipo = d.get("respaldo_por_tipo") or {}
    nombres_tipo = [("teorema", "por un teorema"),
                    ("instancia", "por una instancia"),
                    ("definicion", "por una definición"),
                    ("axioma", "por un axioma")]
    partes_tipo = [(por_tipo[k], txt) for k, txt in nombres_tipo if por_tipo.get(k)]
    filas_tipo = "\n".join(
        r"\quad " + txt + f" & {v} & {100 * v / n:.0f}" + r" \\"
        for v, txt in partes_tipo)
    txt_tipos = (": " + ", ".join(f"{v} {txt}" for v, txt in partes_tipo[:-1])
                 + (" y " if len(partes_tipo) > 1 else "")
                 + f"{partes_tipo[-1][0]} {partes_tipo[-1][1]}") if partes_tipo else ""
    leer_tipos = (r"\noindent Un teorema demuestra lo que la fila afirma; una"
                  r" instancia demuestra las leyes al construirse; una definición"
                  r" fija la noción en Lean y no demuestra nada de ella."
                  if partes_tipo else "")
    marca_tipo = {"instancia": "instancia", "definicion": "definición", "axioma": "axioma"}

    filas = []
    modulo_actual = None
    for r in res:
        if r["modulo"] != modulo_actual:
            modulo_actual = r["modulo"]
            filas.append(r"\midrule \multicolumn{3}{l}{\textit{" +
                         esc(modulo_actual) + r"}} \\")
        marca = (r" {\footnotesize(" + marca_tipo[r["tipo"]] + ")}"
                 if r.get("tipo") in marca_tipo else "")
        filas.append(
            f"  & \\texttt{{{esc(r['operacion'])}}} & \\texttt{{{esc(r['teorema'])}}}{marca} \\\\"
            f"\n  &  & \\footnotesize {esc(r['afirma'])} \\\\"
        )

    filas_sin = "\n".join(
        f"\\texttt{{{esc(x['modulo'])}}} & \\texttt{{{esc(x['operacion'])}}} & "
        f"\\footnotesize {esc(x['afirma'])} \\\\" for x in sin)

    # lo que queda sin respaldo, dicho desde los datos: hasta el 15-10-2026
    # el texto decía a mano «las tres pertenecen a evolution.py... detección
    # de emergencia», y quedaba una sola, en otro módulo
    if not sin:
        cierre_sin = r"\noindent No queda ninguna."
    else:
        mods = sorted({x["modulo"] for x in sin})
        cierre_sin = (r"\noindent " + ("Queda una" if len(sin) == 1 else f"Quedan {len(sin)}")
                      + ", en " + ", ".join(r"\texttt{" + esc(m) + "}" for m in mods) + ".")

    # la emergencia, medida: el informe la cuenta, no la afirma
    em_ruta = RAIZ / "data" / "emergencia.json"
    if em_ruta.exists():
        em = json.loads(em_ruta.read_text(encoding="utf-8"))["declaraciones"]
        n_em = sum(len(x["emergentes"]) for x in em.values())
        cortadas = sum(1 for x in em.values() if x.get("truncado"))
        txt_em = ("cero emergentes" if n_em == 0 else f"{n_em} emergentes") + (
            f"; en {cortadas} de sus {len(em)} declaraciones $K$ está cortada, porque "
            r"una construcción está en un ciclo, y esas filas no están certificadas"
            if cortadas else "")
    else:
        txt_em = "nada todavía: falta \\texttt{data/emergencia.json}"

    txt_sorry = texto_sorry(d)

    tex = r"""\documentclass[11pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[spanish,es-noquoting]{babel}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage[margin=2.4cm]{geometry}
\usepackage{microtype}
\sloppy

\title{Respaldo formal de la teoría de categorías\\[.3em]
\large Auditoría completa: qué afirma Python y qué demuestra Lean}
\author{Leonardo Jiménez Martínez\\ \small en colaboración con Claude Opus 5 (Anthropic)}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
\textsc{Metamatemático} implementa teoría de categorías a mano: no hay ninguna
librería detrás de \texttt{nucleo/graph/} ni de \texttt{nucleo/mes/}, solo
\texttt{dataclasses}, diccionarios y recorridos en anchura. Eso hace que cada
propiedad categórica sea una afirmación del autor hasta que Lean~4 la respalda.
Este documento audita, operación por operación, cuáles lo están. El resultado
es """ + f"{len(res)}" + r" de " + f"{n}" + r""" (""" + f"{pct:.0f}" + r"""\,\%)""" + txt_tipos + r""". Todas las cifras
proceden de \texttt{data/respaldo\_lean.json}, generado por
\texttt{scripts/auditar\_respaldo\_lean.py}; ninguna se escribe a mano.
\end{abstract}

\section{Por qué esta auditoría existe}

Tres defectos reales, encontrados en código que funcionaba y no fallaba
ruidosamente:

\begin{itemize}
\item \texttt{reachable\_from} seguía morfismos de tipo \textsc{translation}, lo
      que producía colímites espurios como \texttt{=~tactic-simp}.
\item \texttt{build\_join\_for\_pattern} \emph{fabricaba} vértices cuando no
      encontraba el colímite, y por eso la iteración no convergía.
\item \texttt{patterns.py} exigía $\exists h$ donde la propiedad universal pide
      $\exists! h$.
\end{itemize}

Ninguno se detectó leyendo el código: los tres salieron al medir y al
formalizar. Los dos primeros eran errores al llevar la teoría a este grafo
---qué flechas son del orden, cuándo un colímite se busca y cuándo se
construye---, y de esos no protege ninguna librería, que recorre el grafo que se
le da. El tercero era de la teoría misma: de ese protege una librería correcta,
pero que lo sea habría que demostrarlo, y aquí lo demuestra Lean. La existencia
del mediador es la minimalidad del join (\texttt{isJoin\_categorical}), su
unicidad sale de la delgadez (\texttt{join\_mediating\_morphism\_unique}), y
las dos juntas son el \texttt{IsColimit} de Mathlib
(\texttt{isJoin\_iff\_nonempty\_isColimit}).

\section{Resumen}

\begin{center}
\begin{tabular}{lrr}
\toprule
 & Operaciones & \% \\
\midrule
Respaldadas por una declaración de Lean & """ + f"{len(res)}" + r""" & """ + f"{pct:.0f}" + r""" \\
""" + filas_tipo + r"""
Sin respaldo formal & """ + f"{len(sin)}" + r""" & """ + f"{100*len(sin)/n:.0f}" + r""" \\
Mapeo roto & """ + f"{len(rotas)}" + r""" & """ + f"{100*len(rotas)/n:.0f}" + r""" \\
\midrule
Total auditado & """ + f"{n}" + r""" & 100 \\
\bottomrule
\end{tabular}
\end{center}

""" + leer_tipos + r"""

\noindent Declaraciones formales disponibles en
\texttt{MetamathProver/CategoryFoundations/}: \textbf{""" + f"{d['declaraciones_lean']}" + r"""}.

\section{Operaciones respaldadas}

\begin{longtable}{@{}p{1.2cm}p{5.9cm}p{7.2cm}@{}}
\toprule
\small Módulo & \small Operación en Python & \small Declaración en Lean \\
\midrule
\endhead
""" + "\n".join(filas) + r"""
\bottomrule
\end{longtable}

\section{Sin respaldo formal}

Lo que sigue no está demostrado. Está aquí porque un hueco anotado es
distinguible de un hueco olvidado, y \texttt{tests/test\_respaldo\_lean.py}
falla si esta lista cambia sin que alguien lo declare.

\begin{center}
\begin{tabular}{@{}p{2.2cm}p{5.6cm}p{6.3cm}@{}}
\toprule
Módulo & Operación & Qué afirma \\
\midrule
""" + filas_sin + r"""
\bottomrule
\end{tabular}
\end{center}

""" + cierre_sin + r"""

\section{Un resultado negativo, y su alcance}

Al formalizar la distinción simple/complejo se empezó con una noción de simple
que no es la de Ehresmann: \emph{factorizar por un objeto-clúster}. Con ella se
intentó exhibir dos enlaces simples cuya composición no fuera simple, y Lean lo
refutó. Si $a \le k \le b$ y $b \le n \le d$, la transitividad da $k \le d$, de
modo que el propio $k$ factoriza $a \to d$. El teorema verdadero es el
contrario:

\[
  \text{\texttt{composite\_of\_simple\_is\_simple}}:\quad
  \text{simple}(a,b) \wedge \text{simple}(b,d) \;\Rightarrow\; \text{simple}(a,d).
\]

De ahí se concluyó que la emergencia era imposible, y \textbf{la conclusión no
se seguía}: la definición era otra. En Ehresmann un enlace es simple si lo
\emph{induce un clúster} entre descomposiciones, y complejo si es composición de
simples y no es simple. Con esa definición los enlaces complejos existen
(\texttt{enlaces\_complejos\_existen}, en un modelo de juguete) y exigen un
objeto intermedio con dos descomposiciones no conectadas
(\texttt{complex\_needs\_unconnected}).

Un enlace complejo es la condición necesaria de la emergencia, no la emergencia.
Emergente es un objeto de orden $\ge 2$ porque un enlace complejo impide aplanar
su descomposición. En una categoría delgada no hay ninguno: nada sube de orden 1
(\texttt{lub\_de\_lubs}). Por eso se busca en $K$, la categoría de firmas de
caminos, que no es delgada (\texttt{K\_no\_es\_delgada}), y sobre el grafo
entero \texttt{scripts/emergencia\_de\_ehresmann.py} da """ + txt_em + r""".

\section{Declaraciones con \texttt{sorry}}

\begin{itemize}
""" + txt_sorry + r"""
\end{itemize}

\noindent Se cuentan preguntándole al compilador, no con \texttt{grep}: un
\texttt{sorry} dentro de un comentario no es un \texttt{sorry}.

\section*{Reproducibilidad}
\addcontentsline{toc}{section}{Reproducibilidad}

\begin{itemize}
\item \texttt{scripts/auditar\_respaldo\_lean.py} — la auditoría; genera el JSON.
\item \texttt{scripts/generar\_reporte\_respaldo.py} — genera este documento.
\item \texttt{tests/test\_respaldo\_lean.py} — falla si el mapeo se rompe, si
      el respaldo retrocede o si un \texttt{lake build} roto se lee como
      «ningún \texttt{sorry}».
\item \texttt{MetamathProver/CategoryFoundations/} — """ + f"{d['declaraciones_lean']}" + r""" declaraciones.
\end{itemize}

\end{document}
"""
    TEX.parent.mkdir(parents=True, exist_ok=True)
    TEX.write_text(tex, encoding="utf-8")
    print(f"{TEX} generado ({len(tex):,} chars)")

    tect = Path(r"C:\Users\Leonardo\AppData\Local\Temp\claude"
                r"\c--Users-Leonardo-OneDrive-Desktop-ProyectoPoloProofMAth-metamath-prover"
                r"\035f402f-bcba-4d12-b650-4018d81102eb\scratchpad\tectonic\tectonic.exe")
    if tect.exists():
        r = subprocess.run([str(tect), "-X", "compile", TEX.name, "--keep-logs"],
                           cwd=TEX.parent, capture_output=True, text=True, timeout=600)
        pdf = TEX.with_suffix(".pdf")
        print(f"PDF: {'OK' if pdf.exists() else 'FALLO'}"
              + ("" if pdf.exists() else "\n" + r.stderr[-800:]))
    elif shutil.which("pdflatex"):
        # el tectonic de arriba vivía en el scratchpad de otra sesión; sin él,
        # pdflatex en un directorio temporal, para no dejar auxiliares en docs/
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(TEX, tmp)
            for _ in range(2):          # dos pasadas: longtable
                r = subprocess.run(["pdflatex", "-interaction=nonstopmode",
                                    "-halt-on-error", TEX.name], cwd=tmp,
                                   capture_output=True, text=True, errors="replace",
                                   timeout=600)
            hecho = Path(tmp) / TEX.with_suffix(".pdf").name
            if r.returncode == 0 and hecho.exists():
                shutil.copy(hecho, TEX.with_suffix(".pdf"))
                print("PDF: OK (pdflatex)")
            else:
                print("PDF: FALLO (pdflatex)\n" + (r.stdout or "")[-800:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
