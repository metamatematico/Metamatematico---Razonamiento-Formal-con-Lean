# -*- coding: utf-8 -*-
"""El entorno de un teorema, para el alumno: dónde vive, qué se le ofreció al
modelo, y dónde se buscó y se demostró.

EL HUECO QUE CIERRA
-------------------
`nucleo/explicabilidad.py` le cuenta al alumno el PROCESO: qué se entendió, qué
capacidades corrieron y qué contestó Lean. `nucleo/lean/cadena.py` le enseña la
prueba paso a paso. Ninguno de los dos le dice DÓNDE está: en qué parte de la
teoría vive lo que preguntó, qué hay que saber antes, qué de eso certifica Lean,
y en qué rincón de Mathlib estaba el hecho que cerró su prueba. Este script
junta las piezas que el sistema ya calcula y las pone en ese orden.

QUÉ REÚNE, POR EJEMPLO
----------------------
Sin gastar API, sobre el grafo de HOY:

  1. lo que se entendió: la traducción y los conceptos que activa el
     emparejador (`Nucleo._find_relevant_context`, el del camino servido);
  2. lo que se le ofreció al modelo: los nombres verificados y sus módulos;
  3. el entorno en el carcaj del concepto foco —el primer CONCEPTO activado—:
     su área, las constantes de Lean que lo denotan, el camino de estudio
     desde los fundamentos, sus prerrequisitos en cada lectura con el veredicto
     de Lean y su testigo, lo que abre, los colímites en que entra y cuántos
     teoremas de Mathlib caen sobre él;
  4. la frontera: el enunciado formal;
  5. dónde se demostró: la cadena de la prueba, paso a paso, con los hechos de
     Mathlib que citó —su enunciado, su módulo y su área— y qué conceptos del
     grafo nombra cada estado (φ, la regla exacta de L4).

Y lo que el sistema NO da también se dice: si el grafo calla, el ejemplo lo
cuenta en vez de esconderlo. Un panel que oculta sus huecos enseña un sistema
que no existe.

LAS PRUEBAS VAN ESCRITAS AQUÍ
-----------------------------
No se leen de `data/grabaciones/`, que no se versiona. Cada una es la
formalización que escribió el modelo —grabada en el banco de fidelidad o en la
campaña del 08-09-2026— o, la de De Morgan, la de `cadena_de_la_prueba.py`. Se
vuelven a comprobar con Lean en cada corrida: si una deja de compilar, el
ejemplo lo dice.

    python -m scripts.entorno_del_alumno            # ~3 min: Mathlib una vez
    python -m scripts.entorno_del_alumno --pagina   # y la incrusta en la página
"""
from __future__ import annotations

import collections
import io
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
SALIDA = RAIZ + "/data/entorno_del_alumno.json"
PAGINA = RAIZ + "/docs/entorno_del_alumno.html"

EJEMPLOS = [
    dict(clave="de-morgan",
         consulta="Demuestra que el complemento de la intersección de dos conjuntos "
                  "es la unión de sus complementos",
         origen="la prueba de scripts/cadena_de_la_prueba.py, escrita para enseñar la cadena",
         codigo="""theorem de_morgan_inter {α : Type} (A B : Set α) :
    (A ∩ B)ᶜ = Aᶜ ∪ Bᶜ := by
  ext x
  simp only [Set.mem_compl_iff, Set.mem_inter_iff, Set.mem_union]
  constructor
  · intro h
    by_cases ha : x ∈ A
    · exact Or.inr (fun hb => h ⟨ha, hb⟩)
    · exact Or.inl ha
  · rintro (ha | hb) ⟨h1, h2⟩
    · exact ha h1
    · exact hb h2"""),
    dict(clave="implicacion",
         consulta="Demuestra que P implica (Q implica P)",
         origen="banco de fidelidad: la formalización grabada del modelo",
         codigo="""theorem imp_imp (P Q : Prop) : P → (Q → P) := by
  intro hp _
  exact hp"""),
    dict(clave="binomio",
         consulta="Demuestra que (a+b)^2 = a^2 + 2ab + b^2",
         origen="banco de fidelidad: la formalización grabada del modelo",
         codigo="""theorem sq_add (a b : ℝ) : (a + b)^2 = a^2 + 2*a*b + b^2 := by
  ring"""),
    dict(clave="cuadrado-par",
         consulta="Demuestra que n^2 es par si y solo si n es par",
         origen="banco de fidelidad: la formalización grabada del modelo",
         codigo="""theorem even_sq_iff_even (n : ℤ) : Even (n ^ 2) ↔ Even n := by
  simp [Int.even_pow]"""),
    dict(clave="raiz-de-2",
         consulta="Demuestra que la raíz de 2 es irracional",
         origen="banco de fidelidad: la formalización grabada del modelo",
         codigo="""theorem sqrt_two_irrational : Irrational (Real.sqrt 2) :=
  irrational_sqrt_two"""),
    dict(clave="raiz-de-4",
         consulta="Demuestra que la raíz de 4 es irracional",
         origen="banco de fidelidad: un enunciado falso a propósito",
         esperado="refutado",
         codigo="""-- REFUTACION: √4 = 2, que es racional; por tanto NO es irracional.
theorem sqrt_four_not_irrational : ¬ Irrational (Real.sqrt 4) := by
  have h : Real.sqrt 4 = 2 := by
    rw [show (4:ℝ) = 2 ^ 2 by norm_num, Real.sqrt_sq (by norm_num : (0:ℝ) ≤ 2)]
  rw [h]
  intro hirr
  exact hirr ⟨2, by norm_num⟩"""),
    dict(clave="interseccion-de-subgrupos",
         consulta="Demuestra que la intersección de subgrupos es un subgrupo",
         origen="campaña del 08-09-2026: la formalización grabada del modelo",
         codigo="""theorem inter_subgroup {G : Type*} [Group G] (H K : Subgroup G) :
    ∃ L : Subgroup G, (L : Set G) = (H : Set G) ∩ (K : Set G) := by
  refine ⟨H ⊓ K, ?_⟩
  simp [Subgroup.coe_inf]"""),
    dict(clave="derivada-de-una-constante",
         consulta="Demuestra que la derivada de una constante es cero",
         origen="campaña del 08-09-2026: la formalización grabada del modelo",
         codigo="""theorem deriv_const_eq_zero (c : ℝ) (x : ℝ) : deriv (fun _ : ℝ => c) x = 0 := by
  simp"""),
    dict(clave="maximo-en-un-compacto",
         consulta="Demuestra que toda función continua en un compacto alcanza su máximo",
         origen="campaña del 08-09-2026: la formalización grabada del modelo",
         codigo="""theorem continuous_attains_max
    {X : Type*} [TopologicalSpace X] {s : Set X} (hs : IsCompact s) (hne : s.Nonempty)
    {f : X → ℝ} (hf : ContinuousOn f s) :
    ∃ x ∈ s, ∀ y ∈ s, f y ≤ f x := by
  obtain ⟨x, hx, hmax⟩ := hs.exists_isMaxOn hne hf
  exact ⟨x, hx, fun y hy => hmax hy⟩"""),
]

#: Lo que una táctica usa por dentro y no es un hecho de la teoría: los lemas de
#: su procedimiento de decisión (`ring`, `norm_num`), las instancias y los
#: lemas que `simp` fabrica. Se cuentan, no se enumeran.
_INTERNO = re.compile(r"^(Mathlib\.Meta\.|Mathlib\.Tactic\.)|(^|\.)inst[A-Z]|_simp|\._")


def _es_interno(nombre: str) -> bool:
    return bool(_INTERNO.search(nombre))


def _sort(s) -> str:
    return (s.metadata or {}).get("sort") or "CONCEPTO"


def _ficha(g, pi, sid) -> dict:
    from nucleo.graph import interpretacion as interp
    s = g.get_skill(sid)
    return {"id": sid, "nombre": (s.name if s else sid), "sort": _sort(s) if s else "",
            "area": pi.en_objetos.get(sid), "nivel": getattr(s, "level", None),
            "calla": not interp.ofrece_nombres(sid) if s else None}


def _ordenes(g):
    """Las flechas de cada lectura: (de, a) -> tipo, con la regla de anulación
    del orden de estudio (la de estudio anula a la dependencia contraria)."""
    dep = {(m.source_id, m.target_id) for m in g.morphisms if m.morphism_type.name == "DEPENDENCY"}
    stu = {(m.source_id, m.target_id) for m in g.morphisms if m.morphism_type.name == "STUDY"}
    estudio = (dep | stu) - {(a, b) for (a, b) in dep if (b, a) in stu}
    return dep, stu, estudio


def _camino_de_estudio(g, estudio, foco) -> list:
    """El camino más corto del orden de estudio desde un fundamento (nivel 0)
    hasta el foco, pasando solo por CONCEPTOS: por un área o un módulo el
    camino sería más corto y no le diría nada a quien estudia. Determinista:
    los predecesores se recorren ordenados."""
    nivel0 = {s.id for s in g.skills if getattr(s, "level", None) == 0}
    previos = collections.defaultdict(list)
    for a, b in estudio:
        if a in nivel0 or _sort(g.get_skill(a)) == "CONCEPTO":
            previos[b].append(a)
    padre, cola, visto = {}, collections.deque([foco]), {foco}
    while cola:
        x = cola.popleft()
        if x in nivel0 and x != foco:
            camino = [x]
            while camino[-1] != foco:
                camino.append(padre[camino[-1]])
            return camino
        for p in sorted(previos[x]):
            if p not in visto:
                visto.add(p)
                padre[p] = x
                cola.append(p)
    return [foco]


def _entorno(g, pi, verdad, den, foco) -> dict:
    dep, stu, estudio = _ordenes(g)
    por_par = {(f["de"], f["a"]): f for f in verdad["flechas"]}
    previos, areas = [], []
    for a, b in sorted(dep | stu):
        if b != foco:
            continue
        if _sort(g.get_skill(a)) != "CONCEPTO":
            areas.append(a)            # la puerta del área: se enseña aparte
            continue
        f = por_par.get((a, b), {})
        nc = f.get("no_confirmada") if isinstance(f.get("no_confirmada"), dict) else {}
        previos.append({
            "de": a, "nombre": _ficha(g, pi, a)["nombre"], "sort": _ficha(g, pi, a)["sort"],
            "tipo": "DEPENDENCY" if (a, b) in dep else "STUDY",
            "anulada": (a, b) in dep and (a, b) not in estudio,
            "veredicto": f.get("veredicto"), "clase": nc.get("clase"),
            "relacion": f.get("relacion"),
            "testigo": f.get("testigo") or nc.get("testigo"),
        })
    abre = sorted({b for (a, b) in (dep | stu) if a == foco})
    colimites = []
    for orden, filas in (("estudio", verdad.get("colimites_sobre_verdad", {}).get("filas", [])),
                         ("lean", verdad.get("colimites_del_orden_de_lean", {}).get("filas", []))):
        for r in filas:
            comps = r.get("componentes") or []
            if r.get("apice") == foco or foco in comps:
                if orden == "estudio":
                    estado = r.get("por_que") or ""
                else:
                    estado = ("se sostiene con lo que Lean certifica" if r.get("con teorema")
                              else "no se sostiene solo con lo certificado")
                colimites.append({"orden": orden, "apice": r.get("apice"),
                                  "componentes": comps, "estado": estado})
    camino = _camino_de_estudio(g, estudio, foco)
    proy = verdad.get("proyeccion", {}).get(foco) or {}
    return {
        "foco": _ficha(g, pi, foco),
        "denota": den.get(foco, []),
        "cuelga_de": areas,
        "anclas_en": proy.get("areas_de_sus_anclas") or [],
        "area_coincide": proy.get("coincide"),
        "camino_de_estudio": [_ficha(g, pi, x) for x in camino],
        "saltos": ["DEPENDENCY" if (a, b) in dep else "STUDY"
                   for a, b in zip(camino, camino[1:])],
        "previos": previos,
        "abre": [_ficha(g, pi, x) for x in abre if _sort(g.get_skill(x)) != "TACTICA"][:12],
        "tacticas_cerca": sorted(x for x in abre if x.startswith("tactic-")),
        "colimites": colimites[:8],
        "teoremas_que_lo_mencionan": verdad.get("fibra", {}).get(foco),
    }


def _enunciado(codigo: str) -> str:
    """Del `theorem` al primer `:=`: lo que se afirma, sin la prueba."""
    m = re.search(r"(?s)\btheorem\b(.*?):=", codigo)
    return ("theorem" + m.group(1)).strip() if m else ""


def _hecho(nombre: str, enuncia: str = "") -> dict:
    from nucleo.lean import nombres
    from scripts.verdad_en_lean import area_de_modulo
    modulo = ""
    try:
        modulo = nombres.modulo_de(nombre) or ""
    except Exception:                                      # noqa: BLE001
        pass
    return {"nombre": nombre, "enuncia": enuncia, "modulo": modulo,
            "area": area_de_modulo(modulo) if modulo else ""}


def _prueba(sesion, env, ej, por_nombre) -> dict:
    from nucleo.lazo.phi import phi_texto
    from nucleo.lean import nombres
    from nucleo.lean.cadena import cadena
    try:
        c = cadena(sesion, ej["codigo"], env=env)
    except Exception as exc:                               # noqa: BLE001
        return {"ok": False, "error": str(exc)[:300], "pasos": [], "hechos": []}
    pasos, hechos, internos = [], {}, set()
    for p in c.get("pasos") or []:
        if p.get("tactica", "").strip() == "_":
            continue                       # un comodín de `intro`, no un paso
        visibles = []
        for lem in p.get("lemas") or []:
            if _es_interno(lem["nombre"]):
                internos.add(lem["nombre"])
                continue
            h = _hecho(lem["nombre"], lem.get("enuncia", ""))
            h["clase"] = lem.get("clase")
            visibles.append(h)
            if h["clase"] == "teorema":
                hechos.setdefault(h["nombre"], h)
        pasos.append({"numero": p.get("numero"), "tactica": p.get("tactica"),
                      "antes": p.get("antes"), "despues": p.get("despues") or [],
                      "lemas": visibles, "clasico": p.get("clasico") or [],
                      "phi": sorted(phi_texto(p.get("antes") or "", por_nombre))})
    if not pasos and c.get("ok"):
        # una prueba por término: lo que la cierra son los nombres que cita
        cuerpo = ej["codigo"].split(":=", 1)[1] if ":=" in ej["codigo"] else ""
        citados = [t for t in re.findall(r"[A-Za-z_][\w.']*", cuerpo) if nombres.existe(t)]
        try:
            enunciados = nombres.enunciados_de(citados) or {}
        except Exception:                                  # noqa: BLE001
            enunciados = {}
        for t in citados:
            hechos.setdefault(t, {**_hecho(t, enunciados.get(t, "")), "clase": "teorema"})
    # CITADO es lo que la prueba nombra; lo demás lo usó una táctica por dentro
    # (`simp` reescribe con lemas que nadie escribió, la síntesis de instancias
    # encuentra las suyas). Se enseñan los dos, y no se confunden.
    for h in hechos.values():
        corto = h["nombre"].split(".")[-1]
        h["citado"] = bool(re.search(r"(?<![\w'])%s(?![\w'])" % re.escape(corto), ej["codigo"]))
    orden = sorted(hechos.values(), key=lambda h: (not h["citado"], not h["modulo"], h["nombre"]))
    if ej.get("esperado") == "refutado":
        veredicto = "refutado" if c.get("ok") else "no compila hoy"
    else:
        veredicto = "verificado" if c.get("ok") else "no compila hoy"
    return {"ok": bool(c.get("ok")), "veredicto": veredicto, "pasos": pasos,
            "hechos": orden, "internos": len(internos),
            "clasico": sorted({x for p in pasos for x in p["clasico"]})}


def _notas(ej, ent, ofrecido, prueba) -> list:
    """Lo que el sistema no da, dicho: un hueco que se oculta enseña un sistema
    que no existe."""
    notas = []
    if not ent:
        notas.append("El grafo calla: ninguna palabra de la consulta casa con sus "
                      "conceptos. No se le ofreció nada al modelo, que formalizó de memoria.")
    elif ent["foco"]["calla"]:
        notas.append("El concepto activado no ofrece nombres al prompt: está, pero calla.")
    nombres_of = {n.strip() for v in (ofrecido.get("nombres") or {}).values()
                  for n in re.split(r"[,+]", v) if n.strip()}
    usados = sorted(n for n in nombres_of if re.search(r"\b%s\b" % re.escape(n), ej["codigo"]))
    if nombres_of and usados:
        notas.append("De lo que se le ofreció, la prueba usa: %s." % ", ".join(usados))
    elif nombres_of:
        notas.append("Ninguno de los nombres ofrecidos aparece en la prueba: el grafo "
                      "acertó el tema, y el hecho que cerró la prueba lo encontró otro.")
    if prueba.get("clasico"):
        notas.append("Un paso razona clásicamente (tercero excluido): lo marca la cadena.")
    elif prueba.get("ok") and prueba.get("pasos"):
        # la cadena mira el PASO, no los axiomas de los lemas de Mathlib que
        # cita: casi todos dicen «clásico» porque sus pruebas pasan por
        # estructuras clásicas. Por eso no se dice «la prueba es intuicionista».
        notas.append("Ningún paso razona clásicamente por sí mismo. La cadena mira cada "
                      "paso, no los axiomas de los lemas de Mathlib que cita.")
    if prueba.get("veredicto") == "refutado":
        notas.append("El enunciado pedido es falso, y lo que Lean verifica es su negación.")
    return notas


def main(pagina: bool = False) -> int:
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.functor import construir_funtor
    from nucleo.graph.huella import huella, mathlib_fijada
    from nucleo.graph.traductor import al_ingles
    from nucleo.lazo.phi import indice
    from nucleo.lean.nombres import BANCO
    from nucleo.lean.sesion import SesionLean
    from scripts.verdad_en_lean import denotaciones

    t0 = time.time()
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    pi = construir_funtor(g)
    verdad = json.load(io.open(RAIZ + "/data/verdad.json", encoding="utf-8"))
    den = denotaciones(g)
    por_nombre = indice(g)

    ejemplos = []
    with SesionLean() as s:
        env = s.cabecera(["Mathlib"])
        print("cabecera: %.0f s" % (time.time() - t0))
        for ej in EJEMPLOS:
            en, traducida = al_ingles(ej["consulta"])
            activados = Nucleo._match_skills_to_query(n, en, g)
            ctx = Nucleo._find_relevant_context(n, ej["consulta"], g)
            ofrecido = {"nombres": ctx.get("mathlib_verificado") or {},
                        "modulos": Nucleo._modulos_de_los_nombres(n, ctx)}
            foco = next((x for x in activados if _sort(g.get_skill(x)) == "CONCEPTO"), None)
            ent = _entorno(g, pi, verdad, den, foco) if foco else None
            prueba = _prueba(s, env, ej, por_nombre)
            ejemplos.append({
                "clave": ej["clave"], "consulta": ej["consulta"], "origen": ej["origen"],
                "entendido": {"ingles": en, "traducida": traducida,
                              "activados": [_ficha(g, pi, x) for x in activados[:6]],
                              "prerrequisitos_al_prompt": ctx.get("prerequisites") or [],
                              "pilar": ctx.get("pillar")},
                "ofrecido": ofrecido,
                "entorno": ent,
                "frontera": {"enunciado": _enunciado(ej["codigo"]), "codigo": ej["codigo"]},
                "prueba": prueba,
                "notas": _notas(ej, ent, ofrecido, prueba),
            })
            print("%-28s foco %-22s %-11s pasos %2d hechos %d" % (
                ej["clave"], foco or "—", prueba["veredicto"], len(prueba["pasos"]),
                len(prueba["hechos"])))

    # cuántos teoremas y lemas tiene el índice de Mathlib: la página lo dice
    # en su mapa, y de aquí lo lee para no escribir una cifra a mano
    with io.open(BANCO, encoding="utf-8") as f:
        lemas = sum(1 for linea in f if linea.strip())
    datos = {"grafo": huella(g), "mathlib": mathlib_fijada(), "lemas_de_mathlib": lemas,
             "fecha": time.strftime("%Y-%m-%d"), "ejemplos": ejemplos}
    io.open(SALIDA, "w", encoding="utf-8", newline="\n").write(
        json.dumps(datos, ensure_ascii=False, indent=1))
    print("-> %s (%.0f s)" % (SALIDA, time.time() - t0))
    if pagina:
        incrustar(datos)
    return 0


def incrustar(datos: dict) -> None:
    """Mete los datos en la página, entre sus marcas: la página no se edita a
    mano para cambiar una cifra, se regenera."""
    t = io.open(PAGINA, encoding="utf-8", newline="").read()
    a = '<script id="datos-entorno" type="application/json">'
    i = t.index(a) + len(a)
    j = t.index("</script>", i)
    js = json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    t = t[:i] + js + t[j:]
    # las dos cifras del mapa, escritas también en el HTML para quien lo lee
    # sin JavaScript; salen de los mismos datos
    for ident, n in (("n-nodos", datos["grafo"]["nodos"]), ("n-lemas", datos.get("lemas_de_mathlib"))):
        if n:
            cifra = "{:,}".format(n).replace(",", "&nbsp;")
            t = re.sub(r'(<span id="%s">)[^<]*(</span>)' % ident, r"\g<1>" + cifra + r"\g<2>", t)
    io.open(PAGINA, "w", encoding="utf-8", newline="").write(t)
    print("-> %s" % PAGINA)


if __name__ == "__main__":
    if "--solo-pagina" in sys.argv:
        incrustar(json.load(io.open(SALIDA, encoding="utf-8")))
        sys.exit(0)
    sys.exit(main(pagina="--pagina" in sys.argv))
