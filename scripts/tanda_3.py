# -*- coding: utf-8 -*-
"""Tanda 3: la jerarquía algebraica de Mathlib entra en el grafo curado.

DE DONDE SALE (03-10-2026)
--------------------------
El piloto de las dos categorías (`scripts/jerarquia_de_mathlib.py`) leyó de
Lean las 70 clases de un argumento de Mathlib.Algebra.{Group,GroupWithZero,
Ring,Field}.Defs. Nuestro grafo nombraba 8. El usuario pidió asociar las 62
restantes a conceptos y hacer crecer el grafo curado, «con sumo cuidado»:
cuanto más completo, más plena la correspondencia F con la categoría de Lean.

QUE HACE, ESCRITO ANTES DE MEDIR
--------------------------------
1. CUATRO CONCEPTOS NUEVOS, cada uno una familia de clases de Mathlib con su
   interpretación categórica: `semigroups` (14 clases), `monoids-with-zero` (7),
   `semirings` (9) y `division-rings` (2). Van CALLADOS en el prompt
   (`CALLAN_EN_EL_PROMPT`): son conceptos de estructura, como `monoids`, y lo
   que se busca es la correspondencia F, no vocabulario.
2. SUS FLECHAS, todas `DEPENDENCY` (la lectura de Lean), cada una con la
   `extends` de Mathlib que la respalda:
       semigroups       -> monoids          Monoid extiende Semigroup
       monoids           -> monoids-with-zero MonoidWithZero extiende Monoid
       monoids-with-zero -> semirings         Semiring extiende MonoidWithZero
       semirings         -> ring-theory       Ring extiende Semiring
       ring-theory       -> division-rings    DivisionRing extiende Ring
       monoids-with-zero -> division-rings    DivisionSemiring extiende GroupWithZero
       division-rings    -> field-theory      Field extiende DivisionRing
   y `sets => semigroups` de estudio, como la de `monoids`.
   REGLA: toda flecha nueva tiene que salir VERDADERA en `verdad_en_lean`. Una
   que no, no entra como dependencia.
3. LAS OTRAS 30 CLASES van a conceptos que ya existen, como ANCLAS: constantes
   que denotan el concepto para F y que NO llegan al prompt ni al selector de
   módulos (campo `Etiqueta.anclas`). `monoids` 10, `group-theory` 13,
   `ring-theory` 6, `field-theory` 1.
4. LAS ANCLAS ROTAS: cinco nombres de la denotación no son constantes —tres
   son espacios de nombres y dos no existen en esta Mathlib—. Los dos que no
   existen se corrigen también en lo que se ofrece al prompt; los espacios de
   nombres se quedan como pista y la denotación gana una constante real.
5. CONCEPTOS SIN DENOTACION que Mathlib sí formaliza: se anclan, callados,
   con constantes verificadas en Lean. Solo los que no dejan duda; el resto se
   queda sin ancla y se dice.

CORRECCIONES ANTES DE TOCAR EL GRAFO (03-10-2026, la misma tarde, sin medir)
---------------------------------------------------------------------------
Al preparar el cambio salieron tres cosas que el plan no sabía. Se corrigen
aquí, antes de editar el grafo, de juzgar ninguna flecha y de la rama B:

  a. EL PROMPT NO SE TOCA EN NINGÚN CASO. Los cinco nombres rotos ya no llegan
     al modelo: `Nucleo._MATHLIB_INVALIDOS` filtra los tres espacios de nombres
     y `RelCWComplex`, e `interpretacion.SIN_VERIFICAR_EN_ESTE_ARBOL` filtra
     `ProbabilityTheory.IsBrownianReal`, que no es un error: está verificado en
     el árbol de Mathlib del 14-09-2026 (17019dc), y el local es del 07-03-2026.
     `brownian-motion` se queda como está —sin denotación en este árbol— y sin
     ancla, porque `IsPreBrownianReal` tampoco existe aquí. Los otros cuatro
     ganan una constante real como ancla, y su `lean` no cambia.
  b. UNA CONSTANTE QUE YA DENOTA A OTRO NODO NO SE REPITE COMO ANCLA. Lean no
     la cuenta entre esos dos nodos, pero frente a un tercero los hace
     parecerse: emborrona F. Sale `RingHom` de `semirings` (es de `ring-theory`).
  c. LOS CONCEPTOS SIN DENOTACIÓN se anclan con estas reglas:
       - el ancla formaliza el concepto mismo —el resultado que lo nombra o su
         noción definitoria— o es la constante que el curador escribió en su
         etiqueta (`nota` o `evidencia`);
       - no se ancla una RAMA cuyos temas son nodos propios —su denotación es
         la de sus hijos—, ni un concepto cuyo objeto curado no tiene
         contraparte en Mathlib o cuyo resultado no está en Mathlib;
       - y vale (b).
     Quedan 10 anclados y 10 sin ancla, cada uno con su motivo (`SIN_ANCLA`).
     Anclar hace que Lean juzgue flechas que hoy no juzga. Las DEPENDENCY que
     salgan navegación NO se mueven a STUDY aquí: puede que el ancla sea pobre,
     y eso lo decide el usuario. Se informan.
  d. `groups-with-zero` decía que Mathlib no empaqueta su categoría, y sí
     empaqueta la de los grupos con cero (`GrpWithZero`). Va de ancla; `lean`
     sigue en None porque el objeto es el monoide con cero.

CORRECCIÓN DESPUÉS DE MEDIR (03-10-2026), Y POR QUÉ NO TOCA LA PUERTA
---------------------------------------------------------------------
  e. `groups-with-zero` PASA A LLAMARSE `monoids-with-zero` («Monoids with
     Zero»), que es lo que su etiqueta ya decía que es su objeto: un monoide
     con cero. Medido con la tanda puesta, en un canal que la puerta no mide
     —las cuatro primeras skills, que eligen los módulos que importa Lean, y
     las cinco del contexto—: el token «groups» del id la metía en el top-4
     de 7 de los 371 ejercicios de ProofNet y de 14 de 3000 consultas, todos
     de grupos, desplazando a abelian-groups, quotient-groups y free-groups.
     Ganaba los empates por ser de nivel 1. Las frases «grupo con cero» y
     «group with zero» siguen en sus palabras clave. La puerta mide los
     nombres y estos conceptos callan, así que su veredicto no depende de
     esto; se vuelve a pasar igual.

LA PUERTA, ESCRITA ANTES DE MEDIR
---------------------------------
`puerta_de_tanda --regla neutra`: como la tanda no ofrece nombres nuevos al
prompt, su efecto ahí debe ser NULO. ProofNet no puede bajar en precisión, y en
la zona (docstrings y Herald de los cuatro módulos Defs) no pueden bajar ni la
precisión ni la cobertura. El beneficio se mide en F: clases de la jerarquía
con concepto (8 de 70 antes), conceptos con denotación (158 de 200 antes) y
flechas que Lean juzga y certifica.

    python -m scripts.tanda_3              # verifica en Lean y escribe la propuesta
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

SALIDA = RAIZ + "/data/tanda_3_propuesta.json"
INFORME = RAIZ + "/tmp/tanda_3_nombres.lean"
VOLCADO = RAIZ + "/tmp/tanda_3_nombres.tsv"
MODULOS_DEFS = ["Mathlib.Algebra.Group.Defs", "Mathlib.Algebra.GroupWithZero.Defs",
                "Mathlib.Algebra.Ring.Defs", "Mathlib.Algebra.Field.Defs"]

#: Los cuatro conceptos nuevos. `clases` son las de la jerarquía que denotan;
#: `teoria` las que se nombran primero; el resto van como anclas.
NUEVOS = {
    "semigroups": {
        "nombre": "Semigroups and Magmas",
        "descripcion": "Semigroups and magmas: an associative operation without identity; "
                       "cancellation",
        "marca": "C", "objeto": "un semigrupo", "morfismos": "homomorfismos de semigrupos",
        "lean": "Semigrp", "teoria": "Semigroup, CommSemigroup",
        "clases": ["Semigroup", "CommSemigroup", "AddSemigroup", "AddCommSemigroup",
                   "CommMagma", "AddCommMagma", "LeftCancelSemigroup", "RightCancelSemigroup",
                   "AddLeftCancelSemigroup", "AddRightCancelSemigroup", "MulOne", "AddZero",
                   "MulOneClass", "AddZeroClass"],
        "anclas_extra": ["MulHom", "MagmaCat"],
        "dependencias": [], "estudio": ["sets"], "nivel": 1,
        "keywords": ["semigrupo", "semigrupos", "magma", "magmas", "semigroup", "semigroups"],
        "nota": "Monoid extiende Semigroup y MulOneClass en Mathlib: por eso va debajo de "
                "monoids. Tanda 3 (03-10-2026), desde la jerarquía que lee Verdad/Jerarquia.lean",
    },
    "monoids-with-zero": {
        "nombre": "Monoids with Zero",
        "descripcion": "Monoids and groups with an absorbing zero: the multiplicative "
                       "structure of rings and fields",
        "marca": "C", "objeto": "un monoide con cero",
        "morfismos": "homomorfismos de monoides con cero",
        "lean": None, "teoria": "MonoidWithZero, GroupWithZero",
        "clases": ["MonoidWithZero", "GroupWithZero", "MulZeroClass", "SemigroupWithZero",
                   "MulZeroOneClass", "CommMonoidWithZero", "CommGroupWithZero"],
        "anclas_extra": ["MonoidWithZeroHom", "GrpWithZero"],
        "dependencias": ["monoids"], "estudio": [], "nivel": 1,
        "keywords": ["monoide con cero", "monoides con cero", "grupo con cero",
                     "grupos con cero", "monoid with zero", "group with zero",
                     "groups with zero"],
        "nota": "Mathlib empaqueta solo la categoría de los grupos con cero (GrpWithZero, "
                "que va de ancla); la de los monoides con cero no: lean es None. Semiring "
                "extiende MonoidWithZero y DivisionSemiring extiende GroupWithZero. Tanda 3",
    },
    "semirings": {
        "nombre": "Semirings",
        "descripcion": "Semirings: two operations, without additive inverses; the natural "
                       "numbers, ideals of a ring",
        "marca": "C", "objeto": "un semianillo", "morfismos": "homomorfismos de semianillos",
        "lean": "SemiRingCat", "teoria": "Semiring, CommSemiring",
        "clases": ["Semiring", "CommSemiring", "Distrib", "NonUnitalNonAssocSemiring",
                   "NonUnitalSemiring", "NonAssocSemiring", "NonUnitalNonAssocCommSemiring",
                   "NonUnitalCommSemiring", "NonAssocCommSemiring"],
        "anclas_extra": ["CommSemiRingCat"],
        "dependencias": ["monoids-with-zero"], "estudio": [], "nivel": 1,
        "keywords": ["semianillo", "semianillos", "semiring", "semirings"],
        "nota": "Ring extiende Semiring en Mathlib, y Semiring extiende MonoidWithZero. "
                "Tanda 3",
    },
    "division-rings": {
        "nombre": "Division Rings",
        "descripcion": "Division rings (skew fields): every nonzero element is invertible; "
                       "quaternions, Wedderburn's theorem",
        "marca": "C", "objeto": "un anillo de division",
        "morfismos": "homomorfismos de anillos",
        "lean": None, "teoria": "DivisionRing, DivisionSemiring",
        "clases": ["DivisionRing", "DivisionSemiring"],
        "anclas_extra": [],
        "dependencias": ["ring-theory", "monoids-with-zero"], "estudio": [], "nivel": 2,
        "keywords": ["anillo de division", "anillos de division", "cuerpo no conmutativo",
                     "cuerpos no conmutativos", "division ring", "division rings",
                     "skew field"],
        "nota": "Mathlib no tiene la categoría empaquetada: lean es None. Field extiende "
                "CommRing y DivisionRing. Tanda 3",
    },
}

#: Las flechas nuevas hacia conceptos que ya existían (las de los nuevos van en
#: sus `dependencias`): `semigroups -> monoids`, `semirings -> ring-theory`,
#: `division-rings -> field-theory`.
FLECHAS_A_EXISTENTES = [("semigroups", "monoids"), ("semirings", "ring-theory"),
                        ("division-rings", "field-theory")]

#: Las clases que van a conceptos existentes, como anclas.
ANCLAS_DE_CLASES = {
    "monoids": ["AddMonoid", "AddCommMonoid", "LeftCancelMonoid", "RightCancelMonoid",
                "CancelMonoid", "CancelCommMonoid", "AddLeftCancelMonoid",
                "AddRightCancelMonoid", "AddCancelMonoid", "AddCancelCommMonoid"],
    "group-theory": ["DivInvMonoid", "SubNegMonoid", "InvolutiveInv", "InvolutiveNeg",
                     "InvOneClass", "NegZeroClass", "DivInvOneMonoid", "SubNegZeroMonoid",
                     "DivisionMonoid", "SubtractionMonoid", "DivisionCommMonoid",
                     "SubtractionCommMonoid", "AddGroup"],
    "ring-theory": ["NonUnitalNonAssocRing", "NonUnitalRing", "NonAssocRing",
                    "NonUnitalCommRing", "NonUnitalNonAssocCommRing", "NonAssocCommRing"],
    "field-theory": ["Semifield"],
}

#: Las anclas rotas y su arreglo, que es solo de la denotación (corrección a):
#: `ancla` son las constantes reales que se añaden; `probada`, candidatas que
#: se comprobaron y no existen.
ARREGLOS = {
    "algebraic-topology": {"no_existe": "RelCWComplex",
                           "ancla": ["Topology.RelCWComplex", "Topology.CWComplex"]},
    "brownian-motion": {"no_existe": "ProbabilityTheory.IsBrownianReal", "ancla": [],
                        "probada": ["ProbabilityTheory.IsPreBrownianReal"],
                        "nota": "no se toca: el nombre está verificado en el árbol "
                                "17019dc (SIN_VERIFICAR_EN_ESTE_ARBOL) y el prompt ya "
                                "lo filtra"},
    "ideals-quotient-rings": {"espacio": "Ideal.Quotient", "ancla": ["Ideal.Quotient.mk"]},
    "subgroups-cosets": {"espacio": "QuotientGroup", "ancla": ["QuotientGroup.mk"]},
    "triangle-geometry": {"espacio": "EuclideanGeometry", "ancla": ["EuclideanGeometry.angle"]},
}

#: Conceptos sin denotación que se anclan (corrección c). Entran solo las
#: constantes que Lean confirma.
SIN_DENOTACION = {
    # el functor de Yoneda (lo escribió el curador) y la biyección que es el lema
    "yoneda-lemma": ["CategoryTheory.yoneda", "CategoryTheory.yonedaEquiv"],
    # `IsInitial` y `Functor.Representable` los escribió el curador; el segundo
    # se llama hoy `Functor.IsRepresentable`
    "universal-properties": ["CategoryTheory.Limits.IsInitial", "CategoryTheory.Limits.IsTerminal",
                             "CategoryTheory.Limits.IsLimit", "CategoryTheory.Limits.IsColimit",
                             "CategoryTheory.Functor.IsRepresentable"],
    # el teorema mismo, que es lo que escribió el curador
    "compactness-theorem": ["FirstOrder.Language.Theory.isSatisfiable_iff_isFinitelySatisfiable"],
    # el principio, en sus dos formas, y la inversión de Möbius del curador
    "inclusion-exclusion": ["Finset.inclusion_exclusion_card_biUnion",
                            "Finset.inclusion_exclusion_sum_biUnion", "IncidenceAlgebra"],
    # la factorización misma; `UniqueFactorizationMonoid` es de unique-factorization (b)
    "prime-factorization": ["Nat.factorization", "Nat.primeFactors"],
    "circle-geometry": ["EuclideanGeometry.Sphere", "EuclideanGeometry.Cospherical",
                        "EuclideanGeometry.Concyclic"],
    # de la `evidencia` del curador; `Continuous` y `Filter.Tendsto` ya son de
    # point-set-topology y sequences-series (b)
    "limits-continuity": ["ContinuousAt"],
    "quadratic-residues": ["legendreSym", "jacobiSym"],
    "contour-integration": ["circleIntegral"],
    # la ley fuerte de los grandes números; el teorema central del límite no
    # está en esta Mathlib
    "limit-theorems": ["ProbabilityTheory.strong_law_ae"],
}

#: Los que se quedan sin ancla, y por qué (corrección c).
SIN_ANCLA = {
    "computability-theory": "una rama cuyos temas son nodos propios (partial-recursive-functions, "
                            "primitive-recursive-functions, turing-machines, turing-degrees, "
                            "formal-languages, partial-functions); `TuringDegree` y `Computable` "
                            "ya los denotan ellos",
    "enumerative-combinatorics": "una rama cuyos temas son nodos propios (generating-functions, "
                                 "inclusion-exclusion, partitions...); el curador anotó "
                                 "`FintypeCat` como su ambiente, no como el concepto",
    "analytic-number-theory": "una rama cuyos temas son nodos propios (riemann-zeta, "
                              "prime-number-theorem, slash-invariant-forms); `riemannZeta` y "
                              "`LSeries` son de riemann-zeta",
    "matching-theory": "su etiqueta baja el objeto un nivel, a `matchings`, que ya denota "
                       "`SimpleGraph.Subgraph.IsMatching`",
    "extremal-combinatorics": "su etiqueta baja el objeto un nivel, a `extremal-graphs`",
    "homotopy-theory": "su objeto curado es Top[W^-1] (DECIDIDO: no hTop) y Mathlib no lo tiene; "
                       "`ContinuousMap.Homotopy` denotaría hTop, que la curación descartó, y "
                       "`MorphismProperty` es genérico",
    "prime-number-theorem": "el teorema no está en Mathlib (está en PrimeNumberTheoremAnd); "
                            "`Nat.primeCounting` es de lo que habla, no él",
    "diophantine-equations": "una familia de problemas: `Pell.Solution₁` y `Zsqrtd` son una "
                             "ecuación de la familia, no el concepto",
    "convex-optimization": "`ConvexOn` ya denota a convexity, e `IsMinOn` solo es optimización, "
                           "no convexa",
    "algebraic-combinatorics": "una rama sin etiqueta; `YoungDiagram` es de partitions, y una "
                               "tabla de Young sola no es la rama",
}

PLANTILLA = r"""import Mathlib
open Lean Meta Elab Command

def nombresTanda3 : List Name := [%s]

run_cmd do
  let env ← getEnv
  let mut out : Array String := #[]
  for n in nombresTanda3 do
    match env.find? n with
    | none => out := out.push s!"{n}\tNO EXISTE"
    | some ci =>
      let clase :=
        if isClass env n then "clase"
        else if isStructure env n then "estructura"
        else match ci with
          | .thmInfo _ => "teorema"
          | .defnInfo _ => "definición"
          | .inductInfo _ => "tipo inductivo"
          | .axiomInfo _ => "axioma"
          | .opaqueInfo _ => "opaca"
          | .ctorInfo _ => "constructor"
          | .recInfo _ => "recursor"
          | .quotInfo _ => "cociente"
      out := out.push s!"{n}\t{clase}"
  IO.FS.writeFile "%s" ("\n".intercalate out.toList)
"""


def todos_los_nombres() -> list[str]:
    ns = set()
    for c in NUEVOS.values():
        ns |= set(c["clases"]) | set(c["anclas_extra"])
        if c["lean"]:
            ns.add(c["lean"])
    for v in ANCLAS_DE_CLASES.values():
        ns |= set(v)
    for a in ARREGLOS.values():
        ns |= set(a["ancla"]) | set(a.get("probada", []))
    for v in SIN_DENOTACION.values():
        ns |= set(v)
    return sorted(ns)


def verificar(nombres: list[str]) -> dict:
    lista = ", ".join("`" + n for n in nombres)
    io.open(INFORME, "w", encoding="utf-8").write(PLANTILLA % (lista, VOLCADO))
    t0 = time.time()
    r = subprocess.run(["lake", "env", "lean", "-DmaxErrors=100000", INFORME], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-2000:])
        raise SystemExit("Lean falló al verificar los nombres")
    print("Lean: %d nombres verificados en %.0f s" % (len(nombres), time.time() - t0))
    out = {}
    for l in io.open(VOLCADO, encoding="utf-8"):
        n, k = l.rstrip("\n").split("\t")
        out[n] = k
    return out


def main() -> int:
    from nucleo.graph.huella import huella_viva
    from scripts.jerarquia_de_mathlib import leer, Preorden

    # las 62 clases: que esten todas, y una sola vez
    v = leer(RAIZ + "/tmp/jerarquia.tsv")
    P = Preorden(v["clases"], v["orden"])
    ya = {"Monoid", "CommMonoid", "Group", "CommGroup", "AddCommGroup", "Ring", "CommRing", "Field"}
    asignadas = [x for c in NUEVOS.values() for x in c["clases"]] + \
                [x for xs in ANCLAS_DE_CLASES.values() for x in xs]
    assert len(asignadas) == len(set(asignadas)) == 62, (len(asignadas), len(set(asignadas)))
    assert set(asignadas) | ya == set(P.objetos), sorted(set(P.objetos) - set(asignadas) - ya)

    k = verificar(todos_los_nombres())
    faltan = sorted(n for n, c in k.items() if c == "NO EXISTE")
    print("no existen: %s" % (faltan or "ninguno"))
    clases_mal = [x for x in asignadas if k.get(x) not in ("clase",)]
    assert not clases_mal, clases_mal

    candidatos = {}
    for cid, c in NUEVOS.items():
        anclas = [x for x in c["clases"] + c["anclas_extra"]
                  if x not in [t.strip() for t in c["teoria"].split(",")] and k.get(x) != "NO EXISTE"]
        candidatos[cid] = dict(c, anclas=anclas, modulos=MODULOS_DEFS,
                               lean=c["lean"] if c["lean"] and k.get(c["lean"]) != "NO EXISTE" else None)
    sin = {cid: [x for x in ns if k.get(x) != "NO EXISTE"] for cid, ns in SIN_DENOTACION.items()}
    sin = {cid: ns for cid, ns in sin.items() if ns}
    assert not set(SIN_DENOTACION) & set(SIN_ANCLA)
    arreglos = {cid: dict(a, ancla=[x for x in a["ancla"] if k.get(x) != "NO EXISTE"])
                for cid, a in ARREGLOS.items()}
    io.open(SALIDA, "w", encoding="utf-8").write(json.dumps({
        "grafo": huella_viva(), "fecha": time.strftime("%Y-%m-%d %H:%M"),
        "regla": "neutra", "candidatos": candidatos,
        "flechas_a_existentes": FLECHAS_A_EXISTENTES,
        "anclas_de_clases": ANCLAS_DE_CLASES, "arreglos": arreglos,
        "sin_denotacion": sin, "sin_denotacion_sin_confirmar": sorted(set(SIN_DENOTACION) - set(sin)),
        "sin_ancla": SIN_ANCLA, "verificacion": k}, ensure_ascii=False, indent=1))
    print("conceptos sin denotación que se anclan: %d · sin ancla confirmada: %s · sin ancla "
          "por regla: %d" % (len(sin), sorted(set(SIN_DENOTACION) - set(sin)) or "ninguno",
                             len(SIN_ANCLA)))
    print("-> %s" % SALIDA)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
