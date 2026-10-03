# -*- coding: utf-8 -*-
"""Escribe en el README la sección de la verdad del grafo desde sus fuentes.

Las cifras de esa sección cambiaron cuatro veces en dos días —60, 62
verdaderas; 27, 32 aristas; una relación de teorema que no pasaba y luego sí—
y cada vez había que perseguirlas a mano por el texto. Aquí se escriben desde
`data/verdad.json`, `data/narrativa.json`, `data/forma_sobre_verdad.json` y
`data/cadena_ejemplo.json`: la prosa es fija y los números son de Lean.
`tests/test_verdad.py` comprueba que el README dice lo mismo que esos ficheros.

    python -m scripts.readme_de_la_verdad
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
README = RAIZ + "/README.md"
INICIO = "### La verdad del grafo, decidida por Lean\n"
FIN = "### La primera tanda desde el mapa: once conceptos, cinco hablan\n"
#: lo que va entre la sección de la verdad y la de las clases, y no es de Lean:
#: el mapa de huecos. Se copia tal cual del README actual.
HUECOS = "Y para **crecer el grafo curado desde Mathlib**, el mapa de huecos:"


def pct(x):
    return ("%.1f" % (100 * x)).replace(".", ",") + " %"


def fac(x):
    return ("%.1f" % x).replace(".", ",") if x else "—"


def cargar(nombre):
    return json.load(io.open(RAIZ + "/data/" + nombre, encoding="utf-8"))


def seccion() -> str:
    v = cargar("verdad.json")
    nar = cargar("narrativa.json")
    forma = cargar("forma_sobre_verdad.json")
    cad = cargar("cadena_ejemplo.json")
    pu = v["puerta"]
    r = v["resumen"]["dependencia a mano"]
    nc = v["no_confirmadas"]
    pc = nc["puertas"]
    cob = v["cobertura"]
    cs = v["colimites_sobre_verdad"]
    am = v["ampliaciones_medidas"]
    mano = [f for f in v["flechas"] if f["grupo"] == "dependencia a mano" and "no_confirmada" in f]
    clase = {}
    for f in mano:
        clase[f["no_confirmada"]["clase"]] = clase.get(f["no_confirmada"]["clase"], 0) + 1
    granos = [f for f in mano if f["no_confirmada"]["clase"] == "grano"]
    reves = [f for f in v["flechas"] if f["grupo"] == "dependencia a mano"
             and f["veredicto"] == "al revés"]
    misma = [f for f in v["flechas"] if f["grupo"] == "dependencia a mano"
             and f["veredicto"] == "misma denotación"]
    nv = forma["niveles"]

    # ── la tabla de las aristas que tumban colímites ──
    orden_clase = {"grano": 0, "teorema": 1, "narrativa": 2, "navegación": 3, "al revés": 4}
    ar = sorted(cs["aristas_que_los_sostienen"],
                key=lambda a: (orden_clase.get(a["clase"], 9), -len(a["colimites"]), a["de"], a["a"]))
    por_par = {(f["de"], f["a"]): f for f in v["flechas"]}

    def testigo(a):
        f = por_par[(a["de"], a["a"])]
        n = f["no_confirmada"]
        t, m = n.get("testigo"), n.get("medido", {})
        if a["clase"] == "grano":
            return "`%s` necesita `%s`, %s de `%s`" % (t["de_b"], t["necesita"], t["y_es"], t["de_a"])
        if a["clase"] == "teorema":
            return "`%s`" % t
        if not m.get("T1"):
            return "ningún teorema menciona a los dos"
        if not m.get("T2"):
            return ("1 teorema los menciona, uno solo como instancia" if m["T1"] == 1 else
                    "%d teoremas los mencionan, uno solo como instancia" % m["T1"])
        return ("1 teorema los menciona; no concluye uno desde el otro" if m["T2"] == 1 else
                "%d teoremas los mencionan; ninguno concluye uno desde el otro" % m["T2"])

    def certificada(a):
        n = por_par[(a["de"], a["a"])]["no_confirmada"]
        return "sí" if n.get("discrimina") and a["clase"] in ("grano", "teorema") else "no"

    n_ar = {}
    for a in ar:
        n_ar[a["clase"]] = n_ar.get(a["clase"], 0) + 1
    filas = "\n".join("| `%s → %s` | %s | %s | %d | %s |" % (
        a["de"], a["a"], a["clase"], certificada(a), len(a["colimites"]), testigo(a)) for a in ar)

    # ── la tabla de la narrativa ──
    def hecho(x):
        return x["dice"].split(":")[0].rstrip(".")

    filas_nar = "\n".join("| %s | `%s` | %s | %s |" % (
        hecho(x), x["teorema"], "**sí**" if x["clasico"] else "no",
        ", ".join("`%s`" % a for a in x["axiomas"]) or "ninguno") for x in nar["hechos"])
    n_clasicos = sum(1 for x in nar["hechos"] if x["clasico"])

    # ── el paso clásico de la cadena de ejemplo ──
    ej = cad["ejemplos"]["de_morgan_inter"]
    paso_c = next(p for p in ej["pasos"] if p["clasico"])

    pq = cs["por_que"]
    t = []
    t.append(INICIO)
    t.append("""
Lean ve lo que ya es Lean: módulos, declaraciones, estados, tácticas y
enunciados. Hasta el 30-09-2026 verificaba la **forma** del modelo —orden,
colímites— sobre la instancia que Python le pasaba, pero no su **verdad**.
Ahora decide también la verdad, con dos condiciones:

- **cada extremo está ligado a términos de Lean.** Un concepto se *denota*
  por constantes (`finite-sums` es `Finset.sum` y `Finset.prod`), un área y un
  nodo de módulo por prefijos de módulo (`area-algebra` es `Mathlib.Algebra`),
  y `zfc-axioms` por los axiomas de ZFC tal como están en Mathlib: teoremas
  sobre el tipo `ZFSet`. El nodo **es** su denotación; las palabras del
  emparejador son su índice, y ése se mide contra bancos;
- **cada arista es una relación que Lean comprueba.** Una dependencia
  `a → b` es verdadera si alguna constante de `b` **extiende** o **usa** a
  alguna de `a` (`Field` extiende `Ring`; la definición de `Finset.sum` usa
  `Finset`). Una arista de un área a un concepto, si el concepto se
  **declara** en un módulo del área; de un área a un módulo, si los módulos
  están **contenidos** en el área.

```bash
python -m scripts.verdad_en_lean       # el informe (~2 min de Lean) y los certificados
python -m scripts.readme_de_la_verdad  # esta sección, desde lo que Lean dijo
```

Las relaciones están en `MetamathProver/Verdad/Relaciones.lean`. Lo que Lean
da por verdadero queda en `MetamathProver/Verdad/Certificados.lean`, que entra
en la compilación por defecto: si cambia Mathlib o un ancla y una flecha deja
de ser verdad, `lake build` falla con su nombre. Cada clase de verdad va con su
nombre y nunca se mezclan: `afirma` (%(nv)d), `afirma_grano` (%(ng)d),
`afirma_teorema` con su teorema testigo (%(nt)d), `pertenece` (%(np)d) y
`afirma_contiene` (%(nk)d).

**La puerta se escribió antes de medir**: una relación que casi cualquier par
cumple no certifica nada. Sobre %(pares)d pares que el grafo no une, la relación sale
verdadera en el %(tn)s; en las %(juz)d dependencias curadas que Lean puede juzgar, en el
%(tf)s — factor %(fx)s. Pasa, y el resultado es este:

```
dependencias a mano        284 pares
  verdaderas               %(ver)3d     certificadas: afirma
  al revés                 %(rev)3d     %(revs)s
  sin relación             %(sr)3d     Lean no ve que b necesite a a
    de grano               %(cg)3d     certificadas aparte: afirma_grano
    de teorema             %(ct)3d     certificadas aparte: afirma_teorema, con su testigo
    narrativa conjuntista  %(cn)3d     salen de zfc-axioms o de sets: se muestran
    navegación             %(cv)3d     ni definición, ni grano, ni teorema
  misma denotación         %(md)3d     %(mds)s
  sin denotación           %(sd)3d     ramas, fundamentos del pilar TYPE y tácticas
pertenencias área→concepto %(np)3d     todas verdaderas · nulo %(pn)s
área → módulo              %(nk)3d     todas contenidas · nulo %(kn)s
```

Lo que dice, más allá del recuento:

- **La narrativa conjuntista se muestra, y Lean la respalda por dentro.**
  `sets → monoids` o `zfc-axioms → area-algebra` no son dependencias que Lean
  vea: Mathlib construye sobre tipos, y los axiomas de ZFC no son su suelo
  sino teoremas que demuestra sobre `ZFSet`. Pero es la narrativa del
  estudiante, y se marca como tal, no se borra. Lo que Lean sí hace es
  demostrarla, y decir en qué paso entra el tercero excluido (abajo).
- **Muchas «sin relación» son de grano del ancla**, no de flecha mala:
  `Set.Icc` pide `Preorder`, no `PartialOrder`; `IsStrictOrderedRing` pide
  `Semiring`, no `Ring`. Desde el 02-10 eso lo decide y lo certifica Lean.
- **Lo compartido**: 11 dependencias no se podían juzgar porque el padre
  ofrecía en su vocabulario todo lo que denota el hijo (`group-theory` ofrece
  `Subgroup`). Con la regla del 02-10 se juzgan; y `algebraic-geometry` y
  `schemes` resultan ser dos nodos para un solo objeto de Lean, `Scheme`.
- **Ampliar la definición de verdad por otro lado gana poco.** Admitir «b es
  instancia de a» añadiría %(ai)d flechas (nulo %(ain)s); «de a se construye b»,
  %(ac)d (nulo %(acn)s); las dos juntas, %(ad)d, con un nulo del %(adn)s que ya no
  pasa la puerta. Están medidas en `data/verdad.json` y no certifican nada.
- **La proyección a la base, vista por Lean**: en 94 conceptos el área
  declarada coincide con la de los módulos donde se declaran sus anclas; en 61
  no, casi siempre porque la categoría curada es más gruesa (`algebra` frente a
  `RingTheory`, `GroupTheory`, `LinearAlgebra`…).
- **Forma y verdad juntas**: de los %(reg)d colímites que el grafo registra, sólo
  %(sig)d lo siguen siendo si el orden contiene únicamente aristas verdaderas; %(sgr)d
  con el grano certificado y %(ste)d con grano y teorema, y el kernel de Lean
  confirma los %(kte)d (abajo, «La forma, sobre la verdad»).
- **La lista de hechos ya es una fibra** con la regla «el enunciado del lema
  menciona la constante»: de %(teo)s teoremas, cada concepto recibe los que
  mencionan su ancla.

Fuera de esta pasada, con su motivo: las 567 aristas de un concepto a una
táctica afirman que la táctica *cierra* enunciados de ese concepto, y eso se
decide ejecutándola en la categoría de estados de prueba.
""" % dict(
        nv=r.get("verdadera", 0), ng=len(granos),
        nt=clase.get("teorema", 0) if nc["elegida"].get("teorema") else 0,
        np=cob["pertenencia"]["afirmadas"], nk=cob["contiene"]["afirmadas"],
        pares=pu["pares_nulos"], tn=pct(pu["tasa_nulo"]), juz=pu["flechas_juzgadas"],
        tf=pct(pu["tasa_flechas"]), fx=fac(pu["factor"]),
        ver=r.get("verdadera", 0), rev=r.get("al revés", 0),
        revs=", ".join("%s→%s" % (f["de"], f["a"]) for f in reves),
        sr=r.get("sin relación", 0), cg=clase.get("grano", 0), ct=clase.get("teorema", 0),
        cn=clase.get("narrativa", 0), cv=clase.get("navegación", 0),
        md=r.get("misma denotación", 0),
        mds=", ".join("%s y %s: un solo objeto" % (f["de"], f["a"]) for f in misma) or "—",
        sd=r.get("sin denotación", 0),
        pn=pct(cob["pertenencia"]["tasa_nulo"]), kn=pct(cob["contiene"]["tasa_nulo"]),
        ai=am["instancia"]["ganadas"], ain=pct(am["instancia"]["tasa_nulo"]),
        ac=am["construccion"]["ganadas"], acn=pct(am["construccion"]["tasa_nulo"]),
        ad=am["las dos"]["ganadas"], adn=pct(am["las dos"]["tasa_nulo"]),
        reg=cs["registrados"], sig=cs["siguen"], sgr=cs["siguen_con_grano"],
        ste=cs["siguen_con_teorema"], kte=nv["con teorema"]["kernel_confirma"],
        teo=("{:,}".format(v["teoremas"]).replace(",", " "))))
    return "".join(t), dict(ar=ar, filas=filas, n_ar=n_ar, clase=clase, pc=pc, nc=nc,
                            granos=granos, cs=cs, pq=pq, nar=nar, filas_nar=filas_nar,
                            n_clasicos=n_clasicos, paso_c=paso_c, forma=forma, cad=cad)


def clases(d) -> str:
    pc, nc, cs, pq = d["pc"], d["nc"], d["cs"], d["pq"]

    def linea(etq, var):
        p = pc[var]
        return "%-38s %8s   %8s   %6s   %s   %s" % (
            etq, pct(p["tasa_flechas"]), pct(p["tasa_nulo"]), fac(p["factor"]),
            "pasa" if p["pasa"] else "no pasa",
            "nulo nuevo" if p.get("nulo") == "nulo2" else "")
    tabla = "\n".join([
        "relación ampliada «verdadera o X»     dependencias      nulo   factor",
        linea("grano, un escalón", "G1"), linea("grano, toda la jerarquía", "G"),
        linea("teorema, en el tipo", "T1"), linea("teorema, fuera de las instancias", "T2"),
        linea("teorema, como conclusión", "T3"),
        linea("teorema, como conclusión, de b", "T4a"),
        linea("teorema, como conclusión, del directorio", "T4b")])
    c = d["clase"]
    return """
### Lo que Lean no confirma: grano, teorema, narrativa o navegación

«Sin relación» no decía por qué. Desde el 02-10-2026 Lean lo separa con dos
relaciones más (`#volcar_clases` en `Relaciones.lean`), con la puerta de
siempre y cada regla escrita en la cabecera de `scripts/verdad_en_lean.py`
antes de medir:

- **grano**: la dependencia existe un escalón más arriba o más abajo en la
  jerarquía de estructuras (`extends`). Mathlib enuncia cada cosa con la
  estructura más débil que basta: `IsStrictOrderedRing` pide `Semiring`, no
  `Ring`.
- **teorema**: el vínculo no está en ninguna definición sino en un
  enunciado. En la teoría de tipos de Lean el tipo de un teorema *es* la
  proposición que afirma, y su prueba es un término de ese tipo que el kernel
  ya comprobó al compilar Mathlib; por la irrelevancia de las pruebas, todo lo
  que el teorema dice está en su tipo, y sólo el tipo se mira. La forma que
  pasa: un teorema cuya conclusión es la propiedad de uno de los dos, que
  menciona al otro fuera del contexto de instancias, y que es **de b** —se
  declara en su territorio—. Abel–Ruffini, `solvableByRad.isSolvable`, une
  `solvable-groups` y `galois-theory`.
- **narrativa**: sale de `zfc-axioms` o de `sets` y Lean no la sostiene así.
  Es la narrativa conjuntista del estudiante: se muestra.
- **navegación**: ni definición, ni grano, ni teorema así. Puede ser orden de
  estudio o matemática que Mathlib aún no formaliza; Lean no distingue entre
  las dos.

```
%(tabla)s
```

**El grano de un escalón pasa, y se certifica**: `afirma_grano` decide en cada
compilación %(ng)d dependencias más. **La relación de teorema pasa en la forma
T4** —un teorema de b que concluye la propiedad de uno y menciona al otro—, y
como esa forma se pensó después de ver el nulo de T3, se midió contra un nulo
NUEVO de 600 pares: %(t4f)s frente a %(t4n)s. Se certifica con `afirma_teorema`,
que nombra su teorema testigo; Lean vuelve a comprobar en cada compilación que
ese enunciado une a los dos. Las formas más laxas no pasan: Mathlib tiene
enunciados que relacionan demasiados pares. Las %(sr)d «sin relación» quedan en
%(cg)d de grano, %(ct)d de teorema, %(cn)d de narrativa y %(cv)d de navegación.

#### Las %(nar)d aristas que tumban los colímites

De los %(reg)d colímites, %(sig)d siguen siéndolo sobre aristas verdaderas, %(pden)d cae
sólo por falta de denotación (`homotopy-type-theory`: `cic` no denota nada) y
**%(pari)d caen por %(nar)d aristas** que Lean juzgó y no confirmó con la verdad estricta.
El orden de los colímites es el de `ORDER_MORPHISMS`, sólo dependencias. De esas
%(nar)d, %(ag)d son de grano y %(at)d de teorema —certificadas desde el 02-10, y con
ellas sobreviven %(ste)d colímites— y %(an)d son de navegación:

| arista | clase | certificada | colímites que tumba | testigo |
|---|---|---|---|---|
%(filas)s

Una arista «tumba» un colímite si está en un camino de una de sus patas, y
esa pata, quitadas las aristas que Lean juzgó y no confirmó, ya no llega al
ápice. Lo que queda por decidir son las de navegación: si el grafo las
conserva sabiendo que Lean no las respalda, o si cambian de tipo y los
colímites que sostienen dejan de serlo.
""" % dict(tabla=tabla, ng=len(d["granos"]),
           t4f=pct(pc["T4a"]["tasa_flechas"]), t4n=pct(pc["T4a"]["tasa_nulo"]),
           sr=sum(c.get(k, 0) for k in ("grano", "teorema", "narrativa", "navegación")),
           cg=c.get("grano", 0), ct=c.get("teorema", 0), cn=c.get("narrativa", 0),
           cv=c.get("navegación", 0), nar=len(d["ar"]), reg=cs["registrados"], sig=cs["siguen"],
           pden=pq.get("cae solo por falta de denotación", 0),
           pari=pq.get("lo tumba una arista que Lean juzgó y no confirmó", 0),
           ag=d["n_ar"].get("grano", 0), at=d["n_ar"].get("teorema", 0),
           an=d["n_ar"].get("navegación", 0) + d["n_ar"].get("narrativa", 0),
           ste=cs["siguen_con_teorema"], filas=d["filas"])


def narrativa(d) -> str:
    pc = d["paso_c"]
    return """
### La narrativa conjuntista, mostrada en Lean

El estudiante aprende matemáticas en la narrativa de conjuntos: todo es un
conjunto, un objeto unido a su complemento completa el universo, ZFC es el
suelo. Lean construye sobre otra cosa —universos, tipos de función
dependientes y tipos inductivos, con un núcleo de lógica intuicionista—, y
Mathlib añade el axioma de elección, del que sale el tercero excluido
(`Classical.em`, por el teorema de Diaconescu). Las dos narrativas no se
excluyen: `MetamathProver/Verdad/Narrativa.lean` escribe cada hecho de la
conjuntista como un teorema de Lean, con la prueba más corta posible, y Lean
dice de cada uno de qué axiomas depende. Entra en la compilación por defecto.

```bash
python -m scripts.narrativa_en_lean   # -> data/narrativa.json
```

| hecho de la narrativa | teorema | tercero excluido | axiomas |
|---|---|---|---|
%(filas)s

%(nc)d de los %(n)d necesitan el tercero excluido. La frontera es la que el
estudiante tiene que ver: `s ∩ sᶜ = ∅` es intuicionista y `s ∪ sᶜ = univ` no
—para cada `x` hay que decidir si `x ∈ s`—; ocho de los nueve axiomas de ZFC
son teoremas intuicionistas sobre `ZFSet`, y la regularidad no. Las pruebas
son mínimas a propósito: las de Mathlib pasan casi siempre por estructuras
clásicas, y `Set.inter_compl_self` depende de `Classical.choice` aunque su
enunciado no lo necesite.

### La cadena de la prueba, paso a paso

Un teorema es una definición cuyo tipo es una proposición, y eso al alumno no
le basta: tiene que ver que la prueba es una cadena lógica consistente y
entender cada paso. `nucleo/lean/cadena.py` se la pide a la sesión de Lean
(el `allTactics` del REPL) sobre una prueba ya verificada, y devuelve, paso a
paso, lo que se tenía —hipótesis ⊢ meta—, la táctica, el hecho de la
biblioteca o la regla lógica que usó **con su enunciado**, y lo que quedó. Lean
imprime los objetivos con la notación de conjuntos, así que la cadena se lee
en la narrativa del estudiante; y cada paso dice si razonó clásicamente.

```bash
python -m scripts.cadena_de_la_prueba   # dos leyes de De Morgan -> data/cadena_ejemplo.json
```

En `(A ∪ B)ᶜ = Aᶜ ∩ Bᶜ` ningún paso es clásico. En `(A ∩ B)ᶜ = Aᶜ ∪ Bᶜ` uno lo
es, y Lean lo señala:

```
Paso %(num)d · `%(tac)s`
  usa:       by_cases — ∀ {p q : Prop}, (p → q) → (¬p → q) → q
  CLÁSICO:   este paso usa %(clas)s (tercero excluido)
```

El paso que traduce conjuntos a lógica sale con sus tres enunciados —
`x ∈ sᶜ ↔ x ∉ s`, `x ∈ a ∪ b ↔ x ∈ a ∨ x ∈ b`, `x ∈ a ∩ b ↔ x ∈ a ∧ x ∈ b`—, y
cada regla lógica con la suya (`Iff.intro`, `Or.inl`, `And.intro`). La cadena
no certifica: el sello sigue saliendo del fichero. Todavía no llega al alumno
en el camino servido.
""" % dict(filas=d["filas_nar"], nc=d["n_clasicos"], n=len(d["nar"]["hechos"]),
           num=pc["numero"], tac=pc["tactica"], clas=", ".join(pc["clasico"]))


def forma(d) -> str:
    nv = d["forma"]["niveles"]

    def fila(k, etq):
        return "| %s | %d | %d | %d |" % (etq, nv[k]["aristas"], nv[k]["siguen"], nv[k]["kernel_confirma"])
    return """
### La forma, sobre la verdad

Los teoremas de `CategoryFoundations/` demuestran la forma —ser colímite es
ser join en un preorden delgado— para cualquier grafo. Lo que el grafo afirma
de SUS colímites se decidía sobre el orden entero, con aristas que Lean no
respalda. `scripts/forma_sobre_verdad.py` restringe el orden a lo que Lean
certifica, en tres niveles, y a cada colímite que sobrevive se lo pide al
kernel con `decide`:

| nivel de verdad | aristas del orden | colímites que siguen | el kernel confirma |
|---|---|---|---|
%(f1)s
%(f2)s
%(f3)s

Al hacerlo apareció un fallo del verificador: el enunciado que se le daba a
Lean miraba aristas DIRECTAS y Python decide sobre CAMINOS. Así refutaba un
colímite correcto cuya pata es un camino, y —peor— confirmaba uno incorrecto
cuya cota rival solo se alcanza por un camino. Desde el 02-10 viaja el orden
delgado entero, y dos tests fijan los dos sentidos.
""" % dict(f1=fila("estricta", "estricta"), f2=fila("con grano", "con grano"),
           f3=fila("con teorema", "con grano y teorema"))


def main() -> int:
    t = io.open(README, encoding="utf-8").read()
    i, j = t.find(INICIO), t.find(FIN)
    if i < 0 or j < 0:
        raise SystemExit("no encuentro la sección en el README")
    viejo = t[i:j]
    k = viejo.find(HUECOS)
    m = viejo.find("### Lo que Lean no confirma")
    if k < 0 or m < 0:
        raise SystemExit("no encuentro el mapa de huecos o las clases en la sección")
    huecos = viejo[k:m].rstrip("\n") + "\n"
    cuerpo, d = seccion()
    nuevo = cuerpo + "\n" + huecos + clases(d) + narrativa(d) + forma(d) + "\n"
    io.open(README, "w", encoding="utf-8", newline="\n").write(t[:i] + nuevo + t[j:])
    print("README: sección de la verdad reescrita (%d -> %d caracteres)" % (len(viejo), len(nuevo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
