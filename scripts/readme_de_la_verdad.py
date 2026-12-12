# -*- coding: utf-8 -*-
"""Escribe en el README la sección de la verdad del grafo desde sus fuentes.

Las cifras de esa sección cambiaron cuatro veces en dos días —60, 62
verdaderas; 27, 32 aristas; una relación de teorema que no pasaba y luego sí—
y cada vez había que perseguirlas a mano por el texto. Aquí se escriben desde
`data/verdad.json`, `data/narrativa.json`, `data/forma_sobre_verdad.json` y
`data/cadena_ejemplo.json`, y la subsección del carcaj desde
`data/dos_categorias.json`, `data/triangulo.json` y el grafo vivo: la prosa es
fija y los números son de Lean.
`tests/test_verdad.py` comprueba que el README dice lo mismo que esos ficheros.

    python -m scripts.readme_de_la_verdad
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import textwrap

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
    emer = cargar("emergencia.json")
    pu = v["puerta"]
    le = v["lecturas"]
    lean, est = le["lean"], le["estudio"]
    reves_lean = [f for f in v["flechas"] if f.get("lectura") == "lean"
                  and f["veredicto"] == "al revés"]
    reves_est = [f for f in v["flechas"] if f.get("lectura") == "estudio"
                 and f["veredicto"] == "al revés"]
    cl_lean = v["colimites_del_orden_de_lean"]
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
flechas a mano                        %(tot)3d pares
  dependencias: la lectura de Lean    %(tl)3d
    verdaderas                        %(ver)3d     certificadas: afirma
    de grano                          %(cg)3d     certificadas: afirma_grano
    de teorema                        %(ct)3d     certificadas: afirma_teorema, con su testigo
    al revés                          %(rev)3d     %(revs)s
    misma denotación                  %(md)3d     %(mds)s
    sin denotación                    %(sd)3d     ramas, fundamentos del pilar TYPE y tácticas
%(fila_lnv)s  orden de estudio: Lean no lo juzga  %(te)3d
    navegación                        %(ev)3d     ni definición, ni grano, ni teorema
    narrativa conjuntista             %(en)3d     salen de zfc-axioms o de sets: se muestran
    enseñanza contra Lean             %(ens)3d     %(enss)s
%(fila_econf)spertenencias área→concepto            %(np)3d     todas verdaderas · nulo %(pn)s
área → módulo                         %(nk)3d     todas contenidas · nulo %(kn)s
```

Lo que dice, más allá del recuento:

- **Dos lecturas, dos tipos de flecha.** Hasta el 02-10-2026 una sola clase de
  flecha cargaba dos lecturas: «para escribir b en Lean hace falta a» y «a se
  estudia antes que b». Las %(te)d que Lean no ve pasaron a `STUDY`, el orden de
  estudio, y `DEPENDENCY` quedó con la lectura de Lean. No sobran: son las que
  hacen navegable el grafo. Volvió además una de enseñanza que se había
  perdido, `homological-algebra ⇒ homological-algebra-cat`: Lean construye al
  revés, y en el orden de estudio manda ella. Dos guardas vigilan la
  separación: que ninguna dependencia de Lean sea navegación, y que ninguna
  flecha de estudio la confirme Lean (%(conf)s).%(nove)s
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
  %(ac)d (nulo %(acn)s); las dos juntas, %(ad)d, con un nulo del %(adn)s.%(amp)s
- **La proyección a la base, vista por Lean**: en %(pok)d conceptos el área
  declarada coincide con la de los módulos donde se declaran sus anclas; en %(pmal)d
  no, casi siempre porque la categoría curada es más gruesa (`algebra` frente a
  `RingTheory`, `GroupTheory`, `LinearAlgebra`…).
- **Forma y verdad juntas, en cada orden**: de los %(reg)d colímites que el grafo registra, sólo
  %(sig)d lo siguen siendo si el orden contiene únicamente aristas verdaderas; %(sgr)d
  con el grano certificado y %(ste)d con grano y teorema. Son los del orden de
  estudio. El orden de Lean tiene los suyos, calculados en él: %(lc)d, de los que
  %(ld)d valen también en el de estudio y %(lce)d se sostienen solo con aristas
  certificadas. El kernel los confirma todos (abajo, «La forma, sobre la verdad»).
- **La lista de hechos ya es una fibra** con la regla «el enunciado del lema
  menciona la constante»: de %(teo)s teoremas, cada concepto recibe los que
  mencionan su ancla.

Fuera de esta pasada, con su motivo: las %(fuera)d aristas de un concepto a una
táctica afirman que la táctica *cierra* enunciados de ese concepto, y eso se
decide ejecutándola en la categoría de estados de prueba.
""" % dict(
        fila_lnv=("    navegación: Lean no la ve         %3d     pendientes de curación (abajo)\n"
                  % lean["navegación"]) if lean.get("navegación") else "",
        ev=est.get("navegación", 0), en=est.get("narrativa", 0),
        # Las flechas de estudio que Lean confirma. Sin esta fila el bloque
        # del orden de estudio no sumaba su total: el 31-10 se escribió a mano
        # en el README, y se perdía en cuanto el README se regeneraba.
        fila_econf=("    verdaderas                        %3d     certificadas: afirma (%s)\n"
                    % (est["verdadera"], ", ".join("%s ⇒ %s" % (a, b) for a, b, _c
                                                   in le["estudio_que_lean_confirma"]))
                    if est.get("verdadera") else ""),
        pok=sum(1 for x in v["proyeccion"].values() if x["coincide"] is True),
        pmal=sum(1 for x in v["proyeccion"].values() if x["coincide"] is False),
        fuera=v["fuera_de_esta_pasada"].get("traducción a táctica o estrategia", 0),
        nv=r.get("verdadera", 0), ng=len(granos),
        nt=clase.get("teorema", 0) if nc["elegida"].get("teorema") else 0,
        np=cob["pertenencia"]["afirmadas"], nk=cob["contiene"]["afirmadas"],
        pares=pu["pares_nulos"], tn=pct(pu["tasa_nulo"]), juz=pu["flechas_juzgadas"],
        tf=pct(pu["tasa_flechas"]), fx=fac(pu["factor"]),
        ver=lean.get("verdadera", 0), rev=lean.get("al revés", 0),
        revs=", ".join("%s→%s" % (f["de"], f["a"]) for f in reves_lean),
        sr=r.get("sin relación", 0), cg=clase.get("grano", 0), ct=clase.get("teorema", 0),
        cn=clase.get("narrativa", 0), cv=clase.get("navegación", 0),
        md=lean.get("misma denotación", 0),
        mds=", ".join("%s y %s: un solo objeto" % (f["de"], f["a"]) for f in misma) or "—",
        sd=lean.get("sin denotación", 0),
        pn=pct(cob["pertenencia"]["tasa_nulo"]), kn=pct(cob["contiene"]["tasa_nulo"]),
        ai=am["instancia"]["ganadas"], ain=pct(am["instancia"]["tasa_nulo"]),
        ac=am["construccion"]["ganadas"], acn=pct(am["construccion"]["tasa_nulo"]),
        ad=am["las dos"]["ganadas"], adn=pct(am["las dos"]["tasa_nulo"]),
        amp=_puerta_de_las_ampliaciones(am),
        reg=cs["registrados"], sig=cs["siguen"], sgr=cs["siguen_con_grano"],
        ste=cs["siguen_con_teorema"], kte=nv["con teorema"]["kernel_confirma"],
        teo=("{:,}".format(v["teoremas"]).replace(",", " ")),
        tot=sum(lean.values()) + sum(est.values()), tl=sum(lean.values()),
        te=sum(est.values()), ens=est.get("al revés", 0),
        enss=", ".join("%s ⇒ %s" % (f["de"], f["a"]) for f in reves_est) or "—",
        nove=(" La primera se cumple." if not le["dependencias_que_lean_no_ve"] else
              "\n" + textwrap.fill(
                  "La primera NO se cumple hoy: al anclar en la tanda 3 conceptos que no "
                  "denotaban nada, Lean juzgó por primera vez dependencias suyas, y %d no las "
                  "ve como prerrequisito (%s). Siguen siendo `DEPENDENCY`: si pasan al orden "
                  "de estudio o si el ancla es pobre lo decide el curador, no Lean."
                  % (len(le["dependencias_que_lean_no_ve"]),
                     ", ".join("%s → %s" % (a, b) for a, b, _c in le["dependencias_que_lean_no_ve"])),
                  width=78, initial_indent="  ", subsequent_indent="  ")),
        conf=("ninguna" if not le["estudio_que_lean_confirma"]
              else "%d" % len(le["estudio_que_lean_confirma"])),
        lc=cl_lean["colimites"], ld=cl_lean["en_los_dos"],
        lce=cl_lean["certificados"]["con teorema"]))
    return "".join(t), dict(ar=ar, filas=filas, n_ar=n_ar, clase=clase, pc=pc, nc=nc,
                            granos=granos, cs=cs, pq=pq, nar=nar, filas_nar=filas_nar,
                            n_clasicos=n_clasicos, paso_c=paso_c, forma=forma, cad=cad,
                            emer=emer, cl_lean=cl_lean)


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
Estos colímites son los del orden de estudio —dependencias, especializaciones
y flechas de estudio—, que es el del sistema. De esas %(nar)d, %(ag)d son de
grano y %(at)d de teorema —certificadas desde el 02-10, y con ellas sobreviven
%(ste)d colímites— y %(an)d son de navegación:

| arista | clase | certificada | colímites que tumba | testigo |
|---|---|---|---|---|
%(filas)s

Una arista «tumba» un colímite si está en un camino de una de sus patas, y
esa pata, quitadas las aristas que Lean juzgó y no confirmó, ya no llega al
ápice. Las de navegación se decidieron el 02-10: son flechas de estudio, el
grafo las conserva porque lo hacen navegable, y los colímites que sostienen
son hechos del orden de estudio, no de Lean. Los del orden de Lean se
calculan aparte (abajo).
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
    # los axiomas de ZF, de los datos: «ocho de los nueve axiomas de ZFC» iba
    # escrito a mano, y los nueve son de ZF —la elección no está— (11-12-2026)
    zf = [h for h in d["nar"]["hechos"] if h["teorema"].startswith("zfc_")]
    zf_cla = [h["teorema"] for h in zf if h["clasico"]]
    return """
### La narrativa conjuntista, mostrada en Lean

El estudiante aprende matemáticas en la narrativa de conjuntos: todo es un
conjunto, un objeto unido a su complemento completa el universo, ZFC es el
suelo. Lean construye sobre otra cosa —universos, tipos de función
dependientes y tipos inductivos, con un núcleo de lógica intuicionista—, y el
propio Lean declara en su preludio el axioma de elección (`Classical.choice`)
y deduce de él, en `Init/Classical.lean`, el tercero excluido (`Classical.em`,
por el teorema de Diaconescu); Mathlib lo usa con libertad. Las dos narrativas no
se excluyen: `MetamathProver/Verdad/Narrativa.lean` escribe cada hecho de la
conjuntista como un teorema de Lean, con la prueba más corta posible, y Lean
dice de cada uno de qué axiomas depende su prueba. Entra en la compilación por
defecto.

```bash
python -m scripts.narrativa_en_lean   # -> data/narrativa.json
```

| hecho de la narrativa | teorema | su prueba usa el tercero excluido | axiomas |
|---|---|---|---|
%(filas)s

%(nc)d de los %(n)d tienen una prueba que pasa por `Classical.choice`, que es
por donde entra el tercero excluido. La frontera que el estudiante tiene que
ver: la prueba de `s ∩ sᶜ = ∅` no lo usa y la de `s ∪ sᶜ = univ` sí —para cada
`x` decide si `x ∈ s`—; de los %(zf)d axiomas de ZF que hay aquí, %(zf_int)d
tienen una prueba sin él%(zf_cla)s. `#print axioms` dice lo que la prueba usa,
no lo que el enunciado necesita, y eso último aquí no está demostrado. Las
pruebas son mínimas a propósito: las de Mathlib pasan casi siempre por
estructuras clásicas, y `Set.inter_compl_self` depende de `Classical.choice`
aunque su enunciado no lo necesite.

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
           zf=len(zf), zf_int=len(zf) - len(zf_cla),
           zf_cla=("; la de %s lo usa" % ", ".join("`%s`" % t for t in zf_cla)
                   if zf_cla else ""),
           num=pc["numero"], tac=pc["tactica"], clas=", ".join(pc["clasico"]))


def forma(d) -> str:
    fo = d["forma"]
    nv = fo["niveles"]

    def orden(x, etq):
        return "| %s | %d | %d | %d |" % (etq, x["aristas"], x["siguen"], x["kernel_confirma"])

    def fila(k, etq):
        return "| %s | %d | %d | %d |" % (etq, nv[k]["aristas"], nv[k]["siguen"], nv[k]["kernel_confirma"])
    return """
### La forma, sobre la verdad

Los teoremas de `CategoryFoundations/` demuestran la forma —ser colímite es
ser join en un preorden delgado— para cualquier grafo. Desde el 02-10-2026 hay
dos órdenes sobre los mismos objetos (`nucleo/graph/ordenes.py`), y cada
colímite dice en cuál vale. `scripts/forma_sobre_verdad.py` los calcula en cada
uno y a cada colímite que afirma se lo pide al kernel con `decide`:

| orden | aristas del orden | colímites | el kernel confirma |
|---|---|---|---|
%(o1)s
%(o2)s
%(o3)s

Y los del orden de estudio, restringido a lo que Lean certifica, en tres niveles:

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
           f3=fila("con teorema", "con grano y teorema"),
           o1=orden(fo["ordenes"]["estudio"], "de estudio, el del sistema"),
           o2=orden(fo["ordenes"]["lean"], "de Lean"),
           o3=orden(fo["lean_certificado"], "de Lean, solo lo certificado"))


def emergencia(d) -> str:
    e = d["emer"]["declaraciones"]
    col, pre, lean = e["colimites de cada orden"], e["predecesores"], e["decididas por Lean"]
    nu = pre["nulo"]

    def fila(etq, x):
        return "| %s | %d | %s | %d | %d | %d |" % (
            etq, x["descomposiciones"], ", ".join("`%s`" % m for m in x["multifaceticos"]) or "—",
            len(x["complejos"]), len(x["emergentes"]), len(x["bloqueados_sin_explicar"]))
    testigos = "; ".join("`%s`: %s" % (c, ", ".join("`%s`" % t for t in ts if t != "definicional"))
                         for c, ts in sorted(lean.get("testigos_multifaceticos", {}).items()))
    # el título dice el resultado; hasta el 15-10-2026 decía «por
    # complexificación», como si la emergencia ocurriera
    n_em = sum(len(x["emergentes"]) for x in (col, pre, lean))
    titulo = "no aparece" if n_em == 0 else "%d emergentes" % n_em
    cortadas = [etq for etq, x in (("los colímites de cada orden", col),
                                   ("predecesores en cada lectura", pre),
                                   ("decididas por Lean", lean)) if x.get("truncado")]
    corte = "" if not cortadas else "\n" + textwrap.fill(
        "**K cortada.** Una construcción está en un ciclo del carcaj, y los Hom de "
        "K que pasan por él son infinitos: `multiplicidad_declarada.py` corta las "
        "firmas en %d construcciones. Las filas «%s» valen hasta ahí y no están "
        "certificadas." % (d["emer"]["max_construcciones"], "» y «".join(cortadas)),
        78) + "\n"
    return """
### La emergencia de Ehresmann, buscada en todo el grafo: %(titulo)s

> Fuera del marco del proyecto desde el 26-10-2026: ni la complexificación ni
> la emergencia de Ehresmann cuentan como criterio ni como vocabulario. La
> sección se conserva como registro de lo que se buscó y de lo que Lean dijo.

Lo que el grafo llamaba emergencia aparecía y desaparecía con cada flecha
corregida: un objeto de orden 3 cayó el 28-09 y uno de orden 2 el 02-10. Era
el modelo, no la matemática. En Ehresmann, un objeto emerge cuando su orden de
complejidad sube porque un enlace COMPLEJO —compuesto de enlaces simples a
través de un objeto multifacético, que no es simple— impide aplanar su
descomposición. Tres resultados en Lean dicen dónde puede estar eso y dónde no:

- en una categoría delgada nada sube de orden 1: el colímite es el supremo y el
  supremo es asociativo (`Complexificacion.lean`, `lub_de_lubs`);
- la complexificación LIBRE, con pregavillas, tampoco: todo enlace que entra en
  el objeto nuevo pasa por una componente, dos descomposiciones del mismo
  objeto están conectadas y, por densidad, todo es colímite de la base
  (`ComplexificacionLibre.lean`);
- un cluster de Ehresmann es un morfismo entre los objetos libres de dos
  patrones, y con ligaduras DECLARADAS todo es un `MESData`: la multiplicidad
  no se construye, se declara, y un enlace complejo la exige
  (`MultiplicidadDeclarada.lean`).

`nucleo/graph/multiplicidad_declarada.py` lo calcula sobre TODO el grafo, sin
delgadez: un morfismo es la firma de un camino —solo las %(nac)d aristas de
construcción, como H_* y H^* o los tres funtores de grupos a anillos,
distinguen caminos—, los enlaces distinguidos de una descomposición son los de
su lectura y las áreas no son partes. Con tres declaraciones de qué es una
descomposición:

```bash
python -m scripts.construcciones_en_lean   # las construcciones de Mathlib (~1 min de Lean)
python -m scripts.emergencia_de_ehresmann  # las tres declaraciones y su nulo
```

| descomposiciones | cuántas | multifacéticos | enlaces complejos | emergentes | bloqueados sin explicar |
|---|---|---|---|---|---|
%(f1)s
%(f2)s
%(f3)s

- **Lo que declaraba la maquinaria delgada** —los colímites de cada orden— da
  objetos multifacéticos pero ningún enlace complejo.
- **Lo que declaramos nosotros** —cada concepto, colímite de sus predecesores
  en cada lectura— da %(npc)d enlaces complejos, ninguno dentro de un patrón: no
  emerge nada. Y no bate a su nulo, escrito antes de mirar: con la lectura de
  cada flecha barajada, la mediana es %(nm)d y el percentil 95 %(n95)d.
- **Lo que decide Lean** —los predecesores certificados y las construcciones
  que Mathlib demuestra equivalentes, leídas con `#volcar_construcciones` en
  `Verdad/Construcciones.lean`— %(dl)s

«Bloqueado sin explicar» es un orden alto que bloquea un enlace que no es
simple ni complejo: estructura que falta declarar, no emergencia. Se publica
aparte para que nunca se confunda con ella.
%(corte)s""" % dict(f1=fila("los colímites de cada orden", col), f2=fila("predecesores en cada lectura", pre),
           f3=fila("decididas por Lean", lean), npc=len(pre["complejos"]),
           nm=nu["complejos"]["mediana"], n95=nu["complejos"]["p95"],
           dl=_lo_que_decide_lean(lean, testigos), titulo=titulo,
           nac=d["emer"]["aristas_de_construccion"], corte=corte)


def _puerta_de_las_ampliaciones(am) -> str:
    """Lo que la puerta dice de las tres ampliaciones, leído de `pasaria`.

    Iba escrito a mano —«con un nulo del … que ya no pasa la puerta»— y dejó
    de ser verdad cuando el nulo de las dos juntas bajó del 5 %: el README
    afirmaba una puerta cerrada que los datos daban abierta."""
    nombres = {"instancia": "la de instancia", "construccion": "la de construcción",
               "las dos": "las dos juntas"}
    pasan = [k for k in ("instancia", "construccion", "las dos") if am[k]["pasaria"]]
    cola = (" están medidas en `data/verdad.json` y\n"
            "  no certifican nada.")
    if len(pasan) == 3:
        return " Las tres\n  pasarían la puerta, y ninguna se adopta:" + cola
    if not pasan:
        return " Ninguna\n  pasaría la puerta:" + cola
    return (" Pasarían la\n  puerta %s, y ninguna se adopta:"
            % " y ".join(nombres[k] for k in pasan)) + cola


def _lo_que_decide_lean(lean, testigos) -> str:
    """La frase de lo que decide Lean, desde los datos.

    Iba escrita para un solo objeto multifacético, `linear-algebra`, y ningún
    enlace complejo; desde el 04-10-2026 son dos objetos y un enlace, y el
    README enumeraba los dos bajo «un objeto» y negaba el enlace de su tabla."""
    ms = ["`%s`" % m for m in lean["multifaceticos"]]
    if not ms:
        frase = "no da ningún objeto multifacético."
    elif len(ms) == 1:
        frase = ("da un objeto multifacético, %s: tiene varias descomposiciones\n"
                 "  que Mathlib demuestra equivalentes, sin cluster entre ellas. Sus testigos:\n"
                 "  %s." % (ms[0], testigos or "—"))
    else:
        frase = ("da %d objetos multifacéticos, %s: cada uno tiene\n"
                 "  varias descomposiciones que Mathlib demuestra equivalentes, sin cluster\n"
                 "  entre ellas. Sus testigos: %s."
                 % (len(ms), ", ".join(ms[:-1]) + " y " + ms[-1], testigos or "—"))
    cs = lean["complejos"]
    if not cs:
        frase += " Ningún enlace complejo pasa por ellos todavía."
    elif len(cs) == 1:
        a, b, c = cs[0]
        frase += " Por `%s` pasa un enlace complejo, de `%s` a `%s`." % (b, a, c)
    else:
        frase += " Pasan %d enlaces complejos: %s." % (
            len(cs), "; ".join("de `%s` a `%s`, por `%s`" % (a, c, b) for a, b, c in cs))
    ne = len(lean["emergentes"])
    frase += " No emerge nada." if not ne else " Emergen %d." % ne
    return frase


def miles(n):
    return "{:,}".format(n).replace(",", " ")


def el_carcaj():
    """El grafo vivo, contado como carcaj: objetos, flechas por tipo (sin las
    identidades, que pone la categoría de caminos) y las flechas paralelas del
    orden de Lean, que en el orden cuentan una vez."""
    import logging
    import warnings
    from collections import Counter
    warnings.filterwarnings("ignore")
    logging.disable(logging.WARNING)
    from nucleo.core import Nucleo
    from nucleo.graph.category import SkillCategory
    from nucleo.graph.huella import huella
    n = Nucleo.__new__(Nucleo)
    n._graph = SkillCategory()
    Nucleo._load_foundational_skills(n)
    g = n._graph
    tipos = Counter(m.morphism_type.name for m in g.morphisms if m.morphism_type.name != "IDENTITY")
    pares = Counter((m.source_id, m.target_id) for m in g.morphisms
                    if m.morphism_type in SkillCategory.LEAN_ORDER and m.source_id != m.target_id)
    paralelas = sorted((p, c) for p, c in pares.items() if c > 1)
    return huella(g), len(g.skill_ids), tipos, paralelas


def carcaj() -> str:
    """El carcaj, su transcripción a Lean y el mapa de Lean, y el triángulo que
    los une. Las cifras salen de `data/dos_categorias.json`,
    `data/triangulo.json` y del grafo vivo; si los dos ficheros son de otro
    grafo, no se escribe nada."""
    from nucleo.graph.huella import desajuste
    dos, tri = cargar("dos_categorias.json"), cargar("triangulo.json")
    viva, n, tipos, paralelas = el_carcaj()
    for nombre, x in (("dos_categorias.json", dos), ("triangulo.json", tri)):
        if desajuste(x["grafo"], viva):
            raise SystemExit("%s es de otro grafo: correr antes su script" % nombre)
    if not (tri["compila"] and all(tri["conmuta"].values())):
        raise SystemExit("triangulo.json no dice que conmute: el README no puede decirlo")
    N, L, o = dos["nuestra"], dos["lean"], tri["ordenes"]
    dep = tipos["DEPENDENCY"] + tipos.get("SPECIALIZATION", 0)
    if dep - sum(c - 1 for _p, c in paralelas) != N["flechas_lean"]:
        raise SystemExit("las dependencias no dan el orden de Lean solo por las paralelas")
    grupos = ["las %d de `%s` a `%s`" % (c, a, b) for (a, b), c in paralelas]
    if not grupos:
        par = "no hay ninguna paralela"
    elif len(grupos) == 1:
        par = grupos[0] + " son una sola"
    else:
        par = "%s son una sola, y también %s" % (
            grupos[0], grupos[1] if len(grupos) == 2 else
            ", ".join(grupos[1:-1]) + " y " + grupos[-1])

    obj = re.search(r"(\d+) objetos", o["Lean"]["lean_dice"]).group(1)
    le, es = o["Lean"], o["Estudio"]
    frase = ("los %s objetos de la transcripción son los del carcaj, sin repetir; en el "
             "orden de Lean, las %d flechas tienen el mismo veredicto por los dos caminos"
             % (obj, le["flechas_transcripcion"]))
    frase += (" y no falta ninguna" if not le["fuera"] else
              ", y quedan fuera %d que hay que explicar" % len(le["fuera"]))
    frase += "; en el de estudio coinciden las %d" % es["flechas_transcripcion"]
    if len(es["fuera"]) == 1:
        a, b, _m = es["fuera"][0]
        frase += (", y la única que el camino directo juzgó y ese orden no tiene es "
                  "`%s → %s`: la anula la flecha de estudio que va al revés —en ese orden "
                  "manda ella—, y sigue en el orden de Lean." % (a, b))
    elif es["fuera"]:
        frase += (", y las %d que el camino directo juzgó y ese orden no tiene las anula, "
                  "una a una, una flecha de estudio que va al revés: %s. Siguen en el orden "
                  "de Lean." % (len(es["fuera"]), ", ".join("`%s → %s`" % (a, b)
                                                           for a, b, _m in es["fuera"])))
    else:
        frase += ", y no falta ninguna."
    return rellenar("""
### El grafo de conceptos, su transcripción y el mapa de Lean

Lean no decide aquí la estructura entera, y es a propósito. Lo que
construimos es un **grafo de conceptos**. Como objeto matemático es un carcaj
—conceptos y flechas entre ellos— que presenta tres categorías de conceptos.
Leído en `Cat` de Mathlib, cada concepto es una categoría y cada flecha pide
un funtor: esa lectura es la **metacategoría de conceptos**, y Lean comprueba
qué flechas lo tienen (`CategoryFoundations/CarcajEnCat.lean` y
`Verdad/CarcajEnCatCertificado.lean`). Los conceptos, el orden de estudio y la
narrativa son nuestros. Lean y Mathlib son los mapas que lo robustecen:
arbitran si lo que afirma de la matemática es verdad, señalan lo que le falta y
dejan ver lo que es solo suyo.

Un **carcaj** (*quiver*) es lo mínimo que hace falta para hablar de flechas:
unos objetos, y unas flechas entre ellos, cada una con un origen y un destino.
Puede haber varias entre los mismos dos objetos y no hay regla para
componerlas: todavía no es una categoría, pero las **presenta**. La primera es
la de sus caminos, en la que componer es encadenar flechas y la identidad de
cada objeto es el camino vacío. Las demás salen de decidir qué caminos cuentan
como el mismo: si todos los que tienen el mismo origen y destino, un
**orden**, una categoría delgada; si solo los que pasan por las mismas
construcciones, **K**, la categoría de firmas, que no lo es. El nuestro es un
carcaj etiquetado —cada flecha lleva su tipo, y algunas su construcción— y
presenta tres: el orden de estudio (dependencias y flechas de estudio), el
orden de Lean (solo las dependencias) y K.

Hay tres objetos, y conviene no mezclarlos:

| | qué es | de quién |
|---|---|---|
| **el carcaj** | el grafo vivo que carga el runtime (`nucleo/pillars/math_domains.py`): %(n)d objetos y %(fl)s flechas —%(dep)d de dependencia, %(stu)d de estudio, %(tra)d traducciones y %(ana)d analogías— | nuestro |
| **su transcripción a Lean** | el mismo carcaj como datos de Lean (`Verdad/LasDosCategorias.lean`), generado desde el grafo vivo con su huella: %(n)d nombres, %(fe)d flechas en el orden de estudio, %(fle)d en el de Lean y %(k)s en K, cada una con su firma | nuestra, escrita en Lean; no es parte de Mathlib |
| **el mapa de Lean** | las declaraciones de Mathlib y lo que el kernel comprueba entre ellas: una estructura extiende a otra, una definición usa otra, una instancia realiza una clase. En la jerarquía algebraica, %(cl)d clases en un orden parcial | de Mathlib: no lo hicimos, lo leemos |

En un orden, las flechas paralelas cuentan una vez: las %(dep)d dependencias
dan %(fle)d flechas en el orden de Lean porque %(par)s. En K siguen siendo
distintas, porque cada una lleva su construcción.

**Por qué Lean tiene que leer nuestro carcaj.** «El orden de estudio es un
orden parcial» es un enunciado matemático sobre un objeto concreto: estos %(n)d
conceptos y estas %(fe)d flechas. Python lo calcula, pero calcular no es
demostrar, y Lean solo demuestra cosas de objetos escritos en Lean: por eso el
carcaj se transcribe. Desde entonces es un teorema que el kernel vuelve a
comprobar en cada compilación (`estudio_delgada`, `lean_esqueletica`,
`K_no_es_delgada`). Y en una misma demostración caben nuestra categoría y la de
Mathlib: así se demostró que la correspondencia que las une, la denotación F,
no es un funtor (`F_no_es_funtor`).

**El triángulo conmuta.** Del carcaj a Mathlib hay dos caminos. El directo, F,
es el que usa el sistema: Python nombra cada flecha y Lean la decide sobre las
constantes que denotan sus extremos. El otro pasa por la transcripción, τ: Lean
lee sus propios datos y aplica ahí la misma denotación, F′. Si dan lo mismo
—F = F′ ∘ τ—, lo que Lean demuestra de la transcripción vale para el carcaj.
`#triangulo` (`Verdad/Triangulo.lean`) lo comprueba: %(tri)s Si deja de
conmutar, `lake build` falla con el nombre de la flecha.

```bash
python -m scripts.dos_categorias_en_lean   # la transcripción y sus teoremas
python -m scripts.triangulo_en_lean        # el triángulo (~1 min de Lean)
```

Ninguna librería de teoría de categorías en Python: la categoría, los
funtores, los colímites, la complexificación y los clusters son código del
proyecto, y lo que afirman está demostrado en Lean. En Lean sí se usa
Mathlib, y ahí cada paso lo verifica el kernel.
""" % dict(n=n, fl=miles(sum(tipos.values())), dep=dep, stu=tipos["STUDY"],
           tra=tipos["TRANSLATION"], ana=tipos["ANALOGY"], fe=N["flechas_estudio"],
           fle=N["flechas_lean"], k=miles(N["aristas_K"]), cl=L["clases"], par=par,
           tri=frase))


def rellenar(texto):
    """Vuelve a cortar a 78 columnas los párrafos con cifras dentro; las
    tablas, los títulos y el código se quedan como están."""
    bloques = []
    for b in texto.strip("\n").split("\n\n"):
        if b.startswith(("|", "```", "#")):
            bloques.append(b)
        else:
            bloques.append(textwrap.fill(" ".join(b.split()), width=78,
                                         break_long_words=False, break_on_hyphens=False))
    return "\n" + "\n\n".join(bloques) + "\n"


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
    nuevo = (cuerpo + "\n" + huecos + clases(d) + narrativa(d) + forma(d) + emergencia(d)
             + carcaj() + "\n")
    io.open(README, "w", encoding="utf-8", newline="\n").write(t[:i] + nuevo + t[j:])
    print("README: sección de la verdad reescrita (%d -> %d caracteres)" % (len(viejo), len(nuevo)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
