-- This module serves as the root of the `MetamathProver` library.
--
-- MATHEMATICAL FOUNDATIONS
-- ========================
-- The CategoryFoundations modules establish the formal mathematical basis
-- for the claims made by the METAMATEMÁTICO system. They clarify:
--
-- 1. The skill graph is a QUIVER — a directed multigraph.
-- 2. The CATEGORY used is the FREE CATEGORY (path category) on that quiver.
-- 3. "Colimit" claims are formally correct only in the FINITE subcategory
--    of currently known skills (decidable, exhaustively checkable).
-- 4. MES terminology is used as analogy, not as formal MES (Ehresmann).
--
-- These files do NOT prove that the Python NetworkX graph IS the category —
-- the graph is a representation of the quiver; the category is constructed here.

-- Category theory foundations for the skill graph
import MetamathProver.CategoryFoundations.SkillCategory
import MetamathProver.CategoryFoundations.ColimitVerifier
-- Central theorem: join = colimit in the preorder (thin) interpretation
import MetamathProver.CategoryFoundations.JoinColimit
-- Colimit hierarchy: complexity order and its well-foundedness
import MetamathProver.CategoryFoundations.ComplexityOrder
-- La cascada de tacticas: correcta, monotona, y el orden de sus intentos no
-- cambia el veredicto (cascade_perm_iff, sin axiomas propios). Era
-- CoRegulatorNetwork.lean hasta el 22-10-2026, cuando se quito la red de
-- co-reguladores que modelaba.
import MetamathProver.CategoryFoundations.CascadaDeTacticas
-- Formal bridge closing the IsColimit gap:
--   IsJoin S j ↔ ∃ hub, Nonempty (CategoryTheory.Limits.IsColimit (joinCocone S j hub))
-- Proved in any preorder (thin category). 0 sorry.
import MetamathProver.CategoryFoundations.IsColimitBridge
-- Funtor cociente pi: Skills -> Agentes. Demuestra que pi es funtor, que
-- preserva co-conos (18/18 medido) y que NO preserva la minimalidad, con
-- contraejemplo finito (12/18 medido).
import MetamathProver.CategoryFoundations.QuotientFunctor
-- La fibracion: la condicion que hace utilizable la base de areas
import MetamathProver.CategoryFoundations.Fibracion
-- Enlaces simples/complejos con una nocion de simple que NO es la de Ehresmann
-- (factorizar por un objeto-cluster): con ella los simples cierran por
-- composicion. No dice que la emergencia sea imposible —el propio fichero lo
-- aclara—: la nocion de Ehresmann esta en EhresmannLinks, y lo que cierra el
-- caso delgado es `lub_de_lubs` (Complexificacion).
import MetamathProver.CategoryFoundations.SimpleComplexLinks
-- Enlaces simples/complejos en el sentido REAL de Ehresmann: inducidos por un
-- cluster entre descomposiciones, no por factorizar via un objeto. Demuestra
-- que el Principio de Multiplicidad es condicion NECESARIA de la complejidad.
import MetamathProver.CategoryFoundations.EhresmannLinks
-- Funtores de transicion entre instantaneas: composicion parcial, asociatividad
-- y compatibilidad (Def 3.2) = ley de funtor sobre el orden del tiempo.
import MetamathProver.CategoryFoundations.Evolution
-- La complexificacion de Ehresmann en el caso delgado: todo patron adquiere
-- colimite, los que ya lo tenian lo conservan, y los homologos lo comparten.
import MetamathProver.CategoryFoundations.Complexificacion
-- La complexificacion LIBRE, sin delgadez (pregavillas): liga todo patron, pero
-- todo enlace entrante pasa por una componente, dos descomposiciones del mismo
-- objeto estan conectadas y, por densidad, nada sube de orden 1. Tambien es
-- reduccionista: la emergencia tiene que venir de descomposiciones declaradas.
import MetamathProver.CategoryFoundations.ComplexificacionLibre
-- Un cluster de Ehresmann es un morfismo entre objetos libres: los clusters
-- componen y, con ligaduras DECLARADAS, todo es un MESData. La multiplicidad
-- no se construye: se declara, y la complejidad la exige.
import MetamathProver.CategoryFoundations.MultiplicidadDeclarada
-- Cuantos morfismos hay de group-theory a ring-theory: al menos tres, y dos de
-- ellos son los que nombraria cualquier algebrista. El dominio NO es delgado.
import MetamathProver.CategoryFoundations.MorfismosGrupoAnillo
-- Los demas pares del grafo donde la multiplicidad se puede certificar. El
-- separador no siempre es el cardinal: group-actions se separa por puntos fijos.
import MetamathProver.CategoryFoundations.MultiplicidadDelGrafo
-- Las construcciones nombradas que van solas, cada una con el hecho de Mathlib
-- que la hace verdadera y que la flecha cita en `teorema_lean`.
import MetamathProver.CategoryFoundations.ConstruccionesNombradas
-- La marca `F` del grafo («esto es una flecha, no un vertice») es relativa al
-- ambiente, no absoluta: las flechas de C son EXACTAMENTE los objetos de
-- Arrow C, y los funtores son los objetos de C ⥤ D. Ambos casos son comas.
import MetamathProver.CategoryFoundations.FlechasComoObjetos
-- El carcaj dentro de Cat (25-10-2026): con UNA categoría por concepto la
-- denotación es un funtor desde la categoría de caminos hasta Catᵒᵖ, donde
-- hacia el orden de clases no lo era (`F_no_es_funtor`): el cambio de notación
-- aditiva a multiplicativa es un funtor y no una instancia. Dos paralelas van
-- a funtores distintos, así que no pasa por ningún orden; y lo que vive sobre
-- Type compone.
import MetamathProver.CategoryFoundations.CarcajEnCat

-- La VERDAD del grafo de conceptos, no solo su forma: cada concepto denotado
-- por constantes de Lean, cada dependencia decidida como «alguna constante de
-- b extiende o usa a alguna de a», cada area como prefijos de modulo. Generado
-- por scripts/verdad_en_lean.py; si una flecha deja de ser verdad, esta
-- compilacion falla con su nombre.
import MetamathProver.Verdad.Certificados
-- La narrativa conjuntista del estudiante, mostrada en Lean: los conjuntos como
-- predicados, el complemento y los axiomas de ZFC sobre ZFSet, cada uno con la
-- prueba minima. `#print axioms` dice cuales usan el tercero excluido
-- (scripts/narrativa_en_lean.py -> data/narrativa.json).
import MetamathProver.Verdad.Narrativa
-- Dos construcciones del mismo objeto: `#volcar_construcciones` lee cada
-- equivalencia de Mathlib (≃, ≌, ≃+*...) con los conceptos de cada lado. Es la
-- multiplicidad que decide Lean (scripts/construcciones_en_lean.py).
import MetamathProver.Verdad.Construcciones
-- La jerarquía algebraica que Mathlib se dio a sí misma: `#volcar_jerarquia`
-- lee sus clases, el orden que decide la síntesis de instancias y si sus
-- diamantes conmutan (scripts/jerarquia_de_mathlib.py).
import MetamathProver.Verdad.Jerarquia
-- La teoría de cada concepto del carcaj: los axiomas de cada clase o estructura
-- que lo denota —sus proposiciones que Mathlib no cierra por reflexividad, con
-- la clase de la que viene cada una— se vuelven a calcular aquí y la
-- compilación falla si Mathlib los cambia (scripts/teorias_en_lean.py ->
-- data/teorias.json).
import MetamathProver.Verdad.AxiomasCertificados
-- Las dos categorías, demostradas: un grafo con rango es un orden parcial
-- (categoría delgada y esquelética) y las firmas de caminos forman una
-- categoría; con los datos reales, nuestro grafo en sus dos órdenes y en K, y
-- la jerarquía de Mathlib con cada instancia y cada diamante comprobados
-- (scripts/dos_categorias_en_lean.py).
import MetamathProver.CategoryFoundations.DosCategorias
import MetamathProver.Verdad.LasDosCategorias
import MetamathProver.Verdad.JerarquiaCategoria
-- El triángulo: del carcaj a Mathlib, directo o por su transcripción a Lean,
-- da lo mismo en objetos y en flechas; si deja de conmutar, la compilación
-- falla con el nombre de la flecha (scripts/triangulo_en_lean.py).
import MetamathProver.Verdad.Triangulo
-- El carcaj en Cat, certificado: cada concepto con la categoría que es la
-- comprensión de su clase, cada flecha como instancia sobre el mismo portador,
-- funtor sobre Type o funtor sin más, y la traducción de la parte del carcaj
-- que vive en Cat como funtor desde su categoría de caminos
-- (scripts/carcaj_en_cat.py).
import MetamathProver.Verdad.CarcajEnCatCertificado

-- Ring isomorphism theorems (uses Mathlib)
import MetamathProver.Ring.FirstIsomorphism
import MetamathProver.Ring.SecondIsomorphism
import MetamathProver.Ring.ThirdIsomorphism
import MetamathProver.Ring.LatticeTheorem

-- Group isomorphism theorems (uses Mathlib)
import MetamathProver.Group.FirstIsomorphism
import MetamathProver.Group.SecondIsomorphism
import MetamathProver.Group.ThirdIsomorphism
import MetamathProver.Group.LatticeTheorem
