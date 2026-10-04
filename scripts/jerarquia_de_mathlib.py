# -*- coding: utf-8 -*-
"""La jerarquía algebraica de Mathlib frente a la nuestra: las dos categorías.

EL ENUNCIADO
------------
Acordado el 03-10-2026: hay dos categorías, las dos legítimas y siempre
marcadas. La de LEAN es la estructura que Mathlib se dio a sí misma, y la
decide Lean. La CURADA es nuestro modelo de comprensión y de enseñanza. Lo que
se estudia es el funtor que las une y dónde falla. Este piloto lo hace en la
jerarquía algebraica, de los semigrupos a los cuerpos: qué multiplicidad tiene
cada una y qué emergencia aparece en una y no en la otra.

La categoría de Lean la lee `MetamathProver/Verdad/Jerarquia.lean`
(`#volcar_jerarquia`); su cabecera dice qué es objeto, qué es flecha y qué es
un diamante. Aquí se calcula sobre lo que Lean volcó.

LO YA VISTO ANTES DE ESCRIBIR ESTO
----------------------------------
La prueba de humo de `Jerarquia.lean`, importando solo los cuatro módulos: 70
clases, 772 flechas, 0 errores de síntesis, 3839 diamantes y 0 que no
conmutan. Lo de abajo se escribió después de verla y ANTES de calcular nada
más. La medición de verdad importa Mathlib entero, porque una instancia que une
dos clases puede estar en cualquier módulo.

ESCRITO ANTES DE MEDIR (03-10-2026)
-----------------------------------
1. LA CATEGORÍA DE LEAN. Objetos: las clases unarias de Mathlib.Algebra.Group.
   Defs, GroupWithZero.Defs, Ring.Defs y Field.Defs. Flechas: X ⇒ Y si de
   [Y α] la síntesis saca X α. Si dos clases se derivan una de la otra son un
   mismo objeto; si la síntesis no es transitiva se usa el cierre y se cuenta
   lo que faltaba. Si todo diamante conmuta, es un preorden.
2. LOS COLÍMITES son los supremos dentro de los objetos (`JoinColimit.lean`).
   Una CARA de x es un par {a, b} de clases incomparables, las dos por debajo
   de x, cuyo supremo es x: un patrón discreto de dos objetos con colímite x.
   Se miran pares porque bastan para exhibir la multiplicidad y se leen; un
   objeto multifacético solo por anticadenas mayores no se contaría, y se dice.
3. EL CLUSTER entre caras lo decide la misma función que en el grafo
   (`multiplicidad_declarada.hay_cluster`), sobre la categoría de Lean dada
   como grafo de cubrimientos. Para patrones discretos ese criterio es exacto:
   `MultiplicidadDeclarada.cluster_discreto_iff`.
4. LA MULTIPLICIDAD: x es MULTIFACÉTICO si tiene dos caras sin cluster de una a
   la otra (`EhresmannLinks.PrincipioDeMultiplicidad`), y FUERTEMENTE
   multifacético si no lo hay en ningún sentido.
5. LA EMERGENCIA. En un preorden iterar supremos no sube el orden
   (`Complexificacion.lean` §8): si la categoría es delgada, no hay emergencia,
   por teorema. La comprobación de que el cálculo dice lo mismo: los objetos
   de orden 0 son los irreducibles —no son el supremo de lo que tienen
   debajo— y todo reducible tiene que ser el supremo de los irreducibles que
   tiene debajo, el patrón aplanado del teorema. Uno que no lo sea es un error
   del cálculo, no un hallazgo.
6. LOS PADRES. Para cada clase: si añade campos a sus padres de `extends`, y si
   es el supremo de los padres que son objetos. Se cruzan las dos lecturas, la
   de la estructura y la del orden.
7. EL FUNTOR F: curada → Lean. Cada concepto va a las clases de su denotación
   (`verdad_en_lean.denotaciones`) que son objetos; el dominio son los
   conceptos con alguna. Una flecha curada directa a → b (DEPENDENCY o STUDY)
   COLAPSA si a y b comparten clase, se CONSERVA si alguna clase de a está por
   debajo de alguna de b, va AL REVÉS si solo al contrario y, si no, NO SE VE.
   Nulo: los pares ordenados de conceptos del dominio que el grafo no une
   directamente en ningún sentido.
8. LA CURADA, CON LA MISMA REGLA: objetos, los conceptos del dominio; a ≤ b si
   b se alcanza desde a en el orden de estudio del grafo entero; caras y
   multiplicidad como arriba. Y lo que `data/emergencia.json` ya dijo del grafo
   entero sobre esos conceptos.
9. LO QUE EL MAPA NO VE: las clases fuera de la imagen de F; los pares x < y de
   la imagen cuyos conceptos la curada no ordena; y, para cada multifacético
   de Lean que F toca, qué caras se ven desde el mapa.

COSTE
-----
Una compilación con `import Mathlib` (unos minutos en el USB). Sin API.

    python -m scripts.jerarquia_de_mathlib
    python -m scripts.jerarquia_de_mathlib --reusar    # sin Lean: relee el volcado
"""
from __future__ import annotations

import argparse
import io
import itertools
import json
import logging
import os
import subprocess
import sys
import time
import warnings

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

INFORME = RAIZ + "/tmp/jerarquia_informe.lean"
CRUDO = RAIZ + "/tmp/jerarquia.tsv"
SALIDA = RAIZ + "/data/jerarquia_mathlib.json"
#: los objetos de la categoría de Lean: las clases unarias de estos módulos
MODULOS = ("Mathlib.Algebra.Group.Defs", "Mathlib.Algebra.GroupWithZero.Defs",
           "Mathlib.Algebra.Ring.Defs", "Mathlib.Algebra.Field.Defs")


# ── Lean ────────────────────────────────────────────────────────────────────
def volcar() -> float:
    os.makedirs(os.path.dirname(INFORME), exist_ok=True)
    io.open(INFORME, "w", encoding="utf-8").write(
        "import Mathlib\nimport MetamathProver.Verdad.Jerarquia\n\n"
        "set_option maxHeartbeats 0 in\n#volcar_jerarquia \"%s\" %s\n"
        % (CRUDO, " ".join('"%s"' % m for m in MODULOS)))
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", INFORME], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((r.stdout + r.stderr).strip())
    if r.returncode != 0:
        raise SystemExit("Lean falló (código %d)" % r.returncode)
    return time.time() - t0


def leer(ruta: str = CRUDO) -> dict:
    clases, orden, diamantes, errores = {}, set(), [], []
    for linea in io.open(ruta, encoding="utf-8"):
        p = linea.rstrip("\n").split("\t")
        if p[0] == "C":
            clases[p[1]] = {"modulo": p[2],
                            "padres": [x for x in p[3].split(",") if x],
                            "subobjeto": [x for x in p[4].split(",") if x],
                            "nuevos": [x for x in p[5].split(",") if x]}
        elif p[0] == "O":
            orden.add((p[1], p[2]))
        elif p[0] == "D":
            diamantes.append((p[1], p[2], p[3], p[4] == "ok"))
        elif p[0] == "E":
            errores.append(tuple(p[1:]))
    return {"clases": clases, "orden": orden, "diamantes": diamantes, "errores": errores}


# ── el preorden ─────────────────────────────────────────────────────────────
class Preorden:
    """Objetos y x ≤ y. Con la clausura transitiva y las equivalencias juntas."""

    def __init__(self, objetos, menores):
        objetos = sorted(set(objetos))
        arriba = {x: {x} for x in objetos}
        for x, y in menores:
            arriba[x].add(y)
        # la clausura, por si la relación de partida no la tuviera
        cambio = True
        while cambio:
            cambio = False
            for x in objetos:
                nuevo = set().union(*(arriba[y] for y in arriba[x]))
                if nuevo != arriba[x]:
                    arriba[x] = nuevo
                    cambio = True
        self.faltaban = sorted((x, y) for x in objetos for y in arriba[x]
                               if x != y and (x, y) not in set(menores))
        # las clases que se derivan una de la otra son un mismo objeto
        self.rep = {}
        for x in objetos:
            eq = sorted(y for y in arriba[x] if x in arriba[y])
            self.rep[x] = eq[0]
        self.equivalentes = sorted({tuple(sorted(y for y in objetos if self.rep[y] == self.rep[x]))
                                    for x in objetos if sum(1 for y in objetos
                                                            if self.rep[y] == self.rep[x]) > 1})
        self.objetos = sorted(set(self.rep.values()))
        self.arriba = {x: frozenset(self.rep[y] for y in arriba[x]) for x in self.objetos}
        self.abajo = {x: frozenset(y for y in self.objetos if x in self.arriba[y])
                      for x in self.objetos}

    def le(self, x, y) -> bool:
        return y in self.arriba[x]

    def comparables(self, x, y) -> bool:
        return self.le(x, y) or self.le(y, x)

    def sup(self, S):
        """El supremo de S dentro de los objetos, o None si no hay uno."""
        cotas = frozenset.intersection(*(self.arriba[s] for s in S))
        minimos = [u for u in cotas if all(self.le(u, v) for v in cotas)]
        return minimos[0] if len(minimos) == 1 else None

    def cubrimientos(self):
        return sorted((x, y) for x in self.objetos for y in self.arriba[x]
                      if x != y and not any(z not in (x, y) and self.le(x, z) and self.le(z, y)
                                            for z in self.objetos))

    def irreducible(self, x) -> bool:
        """Orden 0: x no es el supremo de lo que tiene estrictamente debajo."""
        debajo = self.abajo[x] - {x}
        return not debajo or self.sup(debajo) != x

    def caras(self, x):
        """Los pares incomparables por debajo de x cuyo supremo es x."""
        debajo = sorted(self.abajo[x] - {x})
        return [(a, b) for a, b in itertools.combinations(debajo, 2)
                if not self.comparables(a, b) and self.sup((a, b)) == x]


def como_grafo(P: Preorden, nombre: str):
    """El preorden como `SkillCategory` de cubrimientos, para la misma máquina."""
    from nucleo.graph.category import SkillCategory
    from nucleo.types import MorphismType, PillarType, Skill
    g = SkillCategory(name=nombre)
    for x in P.objetos:
        g.add_skill(Skill(id=x, name=x, pillar=PillarType.SET, level=0))
    for x, y in P.cubrimientos():
        g.add_morphism(x, y, MorphismType.DEPENDENCY)
    return g


def altura(P: Preorden, cara) -> int:
    """Cuánto tiene debajo una cara: para enseñar primero las que se leen."""
    return sum(len(P.abajo[c]) for c in cara)


def multiplicidad(P: Preorden, K, objetos=None) -> dict:
    """x -> sus caras, y los pares de caras sin cluster (en un sentido y en los
    dos). Los fuertes van de las caras más altas a las más bajas."""
    from nucleo.graph import multiplicidad_declarada as md
    out = {}
    for x in (objetos or P.objetos):
        cs = P.caras(x)
        if len(cs) < 2:
            continue
        D = {c: md.Descomposicion(x, "cara", c, ()) for c in cs}
        cl = {(s, t): md.hay_cluster(K, D[s], D[t]) for s in cs for t in cs if s != t}
        una = [(s, t) for (s, t), h in cl.items() if not h]
        fuerte = sorted(((s, t) for (s, t) in una if s < t and not cl[(t, s)]),
                        key=lambda p: (-altura(P, p[0]) - altura(P, p[1]), p))
        if una:
            out[x] = {"caras": cs, "sin_cluster": una, "fuertes": fuerte, "cluster": cl}
    return out


# ── la curada ───────────────────────────────────────────────────────────────
def dominio_de_F(graph, objetos) -> dict:
    from scripts.verdad_en_lean import denotaciones
    den = denotaciones(graph)
    obj = set(objetos)
    return {c: sorted(n for n in ns if n in obj) for c, ns in sorted(den.items())
            if any(n in obj for n in ns)}


def clasificar(P: Preorden, xs, ys) -> str:
    if set(xs) & set(ys):
        return "colapsa"
    if any(P.le(x, y) for x in xs for y in ys):
        return "conserva"
    if any(P.le(y, x) for x in xs for y in ys):
        return "al revés"
    return "no se ve"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reusar", action="store_true", help="relee tmp/jerarquia.tsv sin Lean")
    args = ap.parse_args()
    segundos = None if args.reusar else volcar()
    v = leer()

    from nucleo.graph import multiplicidad_declarada as md
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import huella_viva
    from scripts.verdad_en_lean import cargar_grafo

    # 1 · la categoría de Lean
    P = Preorden(v["clases"], v["orden"])
    fallan = [d for d in v["diamantes"] if not d[3]]
    delgada = not fallan
    print("\n1 · LA CATEGORÍA DE LEAN")
    print("   %d clases · %d flechas que da la síntesis · %d cubrimientos"
          % (len(v["clases"]), len(v["orden"]), len(P.cubrimientos())))
    print("   errores de síntesis: %d · flechas que faltaban para la clausura: %d"
          % (len(v["errores"]), len(P.faltaban)))
    print("   clases equivalentes: %s" % (P.equivalentes or "ninguna"))
    print("   diamantes: %d · no conmutan: %d  ->  %s"
          % (len(v["diamantes"]), len(fallan), "DELGADA, un preorden" if delgada else "NO delgada"))

    # 2-4 · caras y multiplicidad, con la misma máquina
    G = como_grafo(P, "lean")
    K = md.CategoriaDeFirmas(G)
    mul = multiplicidad(P, K)
    fuertes = {x: m for x, m in mul.items() if m["fuertes"]}
    con_caras = [x for x in P.objetos if P.caras(x)]
    print("\n2-4 · CARAS Y MULTIPLICIDAD")
    print("   con alguna cara: %d de %d · multifacéticos: %d · fuertemente: %d"
          % (len(con_caras), len(P.objetos), len(mul), len(fuertes)))
    for x in sorted(fuertes):
        s, t = fuertes[x]["fuertes"][0]
        print("     %-24s = %s ∨ %s  =  %s ∨ %s   (%d caras)"
              % (x, s[0], s[1], t[0], t[1], len(mul[x]["caras"])))

    # DESPUÉS DE MEDIR, y por eso aparte: muchas caras no son combinaciones
    # sino huecos del vocabulario —`Ring` es el supremo de
    # `AddCancelCommMonoid` y `Monoid` porque Mathlib dice «semianillo
    # cancelativo» con un añadido y no con una clase—. Mathlib DECLARA una sola
    # cara por clase: sus padres de `extends`. ¿Cuántas declaradas tienen otra
    # cara sin cluster en ningún sentido?
    declaradas, con_otra = {}, {}
    for x, c in v["clases"].items():
        pad = tuple(sorted({P.rep[p] for p in c["padres"] if p in P.rep}))
        if len(pad) == 2 and P.sup(pad) == P.rep[x]:
            declaradas[P.rep[x]] = pad
            m = mul.get(P.rep[x])
            if m:
                otras = sorted((t for t in m["caras"] if t != pad
                                and not m["cluster"][(pad, t)] and not m["cluster"][(t, pad)]),
                               key=lambda t: (-altura(P, t), t))
                if otras:
                    con_otra[P.rep[x]] = otras
    print("\n   DESPUÉS DE MEDIR · la cara que Mathlib declara (padres de `extends`, dos y con"
          " supremo la clase): %d; con otra cara sin cluster en ningún sentido: %d"
          % (len(declaradas), len(con_otra)))
    for x in sorted(con_otra):
        a, b = declaradas[x]
        print("     %-24s declarada %s ∨ %s · la más alta sin cluster: %s ∨ %s  (%d)"
              % (x, a, b, con_otra[x][0][0], con_otra[x][0][1], len(con_otra[x])))

    # 5 · la emergencia: el patrón aplanado del teorema
    irreducibles = [x for x in P.objetos if P.irreducible(x)]
    reducibles = [x for x in P.objetos if x not in irreducibles]
    aplanado_falla = [x for x in reducibles
                      if P.sup(sorted(set(irreducibles) & (P.abajo[x] - {x}))) != x]
    print("\n5 · LA EMERGENCIA")
    print("   orden 0 (irreducibles): %d · reducibles: %d · el aplanado falla en: %s"
          % (len(irreducibles), len(reducibles), aplanado_falla or "ninguno"))
    print("   -> %s" % ("delgada: ningún objeto de orden >= 2, por teorema y por cálculo"
                        if delgada and not aplanado_falla else "REVISAR"))

    # 6 · los padres: estructura contra orden
    cruce = {}
    for x, c in v["clases"].items():
        x = P.rep[x]
        pad = sorted({P.rep[p] for p in c["padres"] if p in P.rep})
        sup = P.sup(pad) == x if len(pad) >= 2 else False
        clave = ("sin campos nuevos" if not c["nuevos"] else "añade campos",
                 "supremo de sus padres" if sup else "no es supremo de sus padres")
        cruce.setdefault(" · ".join(clave), []).append(x)
    print("\n6 · LOS PADRES: ESTRUCTURA CONTRA ORDEN")
    for k in sorted(cruce):
        print("   %-55s %3d  %s" % (k, len(cruce[k]), ", ".join(sorted(cruce[k])[:6])
                                     + (" …" if len(cruce[k]) > 6 else "")))

    # 7 · el funtor
    graph = cargar_grafo()
    dom = dominio_de_F(graph, P.objetos)
    tipos = {"DEPENDENCY": "lean", "STUDY": "estudio"}
    flechas, unidos = [], set()
    for m in graph.morphisms:
        t = m.morphism_type.name
        if t in tipos and m.source_id in dom and m.target_id in dom and m.source_id != m.target_id:
            unidos |= {(m.source_id, m.target_id), (m.target_id, m.source_id)}
            flechas.append((m.source_id, m.target_id, tipos[t],
                            md.firma_de(m)[0] if md.firma_de(m) else "",
                            clasificar(P, dom[m.source_id], dom[m.target_id])))
    flechas.sort()
    #: las paralelas son morfismos DISTINTOS en la curada —una construcción
    #: cada una— y en la de Lean, que es delgada, caen en una sola flecha
    por_par = {}
    for a, b, lec, con, ver in flechas:
        p = por_par.setdefault((a, b), {"lecturas": [], "construcciones": [], "veredicto": ver})
        if lec not in p["lecturas"]:
            p["lecturas"].append(lec)
        p["construcciones"].append(con or "—")
    nulo = [clasificar(P, dom[a], dom[b]) for a in dom for b in dom
            if a != b and (a, b) not in unidos]

    def cuenta(xs):
        return {k: xs.count(k) for k in ("colapsa", "conserva", "al revés", "no se ve")}
    print("\n7 · EL FUNTOR F: CURADA -> LEAN")
    print("   dominio: %d conceptos -> %d clases"
          % (len(dom), len({x for xs in dom.values() for x in xs})))
    for c, xs in dom.items():
        print("     %-24s -> %s" % (c, ", ".join(xs)))
    print("   flechas curadas entre ellos: %d en %d pares" % (len(flechas), len(por_par)))
    print("     por flecha %s" % cuenta([f[4] for f in flechas]))
    print("     por par    %s" % cuenta([p["veredicto"] for p in por_par.values()]))
    for (a, b), p in sorted(por_par.items()):
        print("     %-20s -> %-20s %-8s %-9s %s" % (a, b, ",".join(p["lecturas"]), p["veredicto"],
                                                  " · ".join(p["construcciones"])))
    print("   nulo (pares ordenados no unidos): %d  %s" % (len(nulo), cuenta(nulo)))

    # 8 · la curada con la misma regla
    orden_estudio = SkillCategory.ORDER_MORPHISMS
    menores = {(a, b) for a in dom for b in graph.reachable_from(a, orden_estudio)
               if b in dom and b != a}
    C = Preorden(dom, menores)
    Kc = md.CategoriaDeFirmas(graph)
    mul_c = multiplicidad(C, Kc)
    em = json.load(io.open(RAIZ + "/data/emergencia.json", encoding="utf-8"))
    en_el_grafo = {}
    for decl, d in em["declaraciones"].items():
        toca = {"multifaceticos": sorted(set(d.get("multifaceticos", [])) & set(dom)),
                "emergentes": sorted(set(d.get("emergentes", {})) & set(dom)),
                "bloqueados_sin_explicar": sorted(set(d.get("bloqueados_sin_explicar", {})) & set(dom))}
        en_el_grafo[decl] = toca
    print("\n8 · LA CURADA, CON LA MISMA REGLA")
    print("   %d objetos · %d pares ordenados · con alguna cara: %d · multifacéticos: %d"
          % (len(C.objetos), len(menores), sum(1 for x in C.objetos if C.caras(x)), len(mul_c)))
    for decl, toca in en_el_grafo.items():
        print("   en el grafo entero, %-24s %s" % (decl + ":", toca))

    # 9 · lo que el mapa no ve
    imagen = sorted({x for xs in dom.values() for x in xs})
    fuera = [x for x in P.objetos if x not in imagen]
    pre = {x: [c for c, xs in dom.items() if x in xs] for x in imagen}
    sin_orden = sorted((x, y) for x in imagen for y in imagen if x != y and P.le(x, y)
                       and not any(C.le(a, b) for a in pre[x] for b in pre[y]))
    tocados = {}
    for x in sorted(set(imagen) & set(fuertes)):
        caras = fuertes[x]["fuertes"]
        tocados[x] = [{"caras": [list(s), list(t)],
                       "visibles": [all(y in imagen for y in s), all(y in imagen for y in t)]}
                      for s, t in caras]
    print("\n9 · LO QUE EL MAPA NO VE")
    print("   clases fuera de la imagen: %d de %d" % (len(fuera), len(P.objetos)))
    print("   pares x < y de la imagen que la curada no ordena: %s" % (sin_orden or "ninguno"))
    for x, ps in tocados.items():
        vis = sum(1 for p in ps if all(p["visibles"]))
        print("   %-10s %d pares de caras sin cluster; con las dos caras visibles desde el mapa: %d"
              % (x, len(ps), vis))

    out = {
        "grafo": huella_viva(),
        "modulos": list(MODULOS),
        "segundos_lean": segundos,
        "lean": {
            "clases": len(v["clases"]), "flechas": len(v["orden"]),
            "cubrimientos": len(P.cubrimientos()), "errores": len(v["errores"]),
            "faltaban_para_la_clausura": len(P.faltaban), "equivalentes": P.equivalentes,
            "diamantes": len(v["diamantes"]), "no_conmutan": len(fallan),
            "delgada": delgada,
            "irreducibles": irreducibles, "reducibles": len(reducibles),
            "aplanado_falla": aplanado_falla,
            "con_caras": len(con_caras),
            "multifaceticos": sorted(mul), "fuertes": sorted(fuertes),
            "ejemplos_fuertes": {x: [list(map(list, p)) for p in m["fuertes"][:3]]
                                 for x, m in sorted(fuertes.items())},
            "caras": {x: [list(c) for c in P.caras(x)] for x in con_caras},
            "padres": {k: sorted(v_) for k, v_ in sorted(cruce.items())},
            "cubrimientos_lista": [list(p) for p in P.cubrimientos()],
            # después de medir: la cara que Mathlib declara, y las otras
            "caras_declaradas": {x: list(p) for x, p in sorted(declaradas.items())},
            "declaradas_con_otra_cara": {x: [list(t) for t in ts[:3]]
                                         for x, ts in sorted(con_otra.items())},
        },
        "funtor": {
            "dominio": dom,
            "flechas": [{"de": a, "a": b, "lectura": lec, "construccion": con, "veredicto": ver}
                        for a, b, lec, con, ver in flechas],
            "cuenta": cuenta([f[4] for f in flechas]),
            "cuenta_por_par": cuenta([p["veredicto"] for p in por_par.values()]),
            "pares": len(por_par),
            "por_lectura": {lec: cuenta([f[4] for f in flechas if f[2] == lec])
                            for lec in ("lean", "estudio")},
            "nulo": cuenta(nulo), "pares_nulo": len(nulo),
        },
        "curada": {
            "objetos": C.objetos, "pares_ordenados": len(menores),
            "caras": {x: [list(c) for c in C.caras(x)] for x in C.objetos if C.caras(x)},
            "multifaceticos": sorted(mul_c),
            "en_el_grafo_entero": en_el_grafo,
        },
        "no_ve": {
            "fuera_de_la_imagen": fuera,
            "pares_sin_orden_en_la_curada": [list(p) for p in sin_orden],
            "multifaceticos_tocados": tocados,
        },
    }
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))
    print("\n-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
