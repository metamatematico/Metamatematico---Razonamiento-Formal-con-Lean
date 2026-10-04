-- MultiplicidadDeclarada.lean: un cluster es un morfismo entre objetos libres,
-- y la multiplicidad tiene que venir de descomposiciones DECLARADAS
import MetamathProver.CategoryFoundations.ComplexificacionLibre
import MetamathProver.CategoryFoundations.EhresmannLinks

/-!
# Clusters como morfismos libres, y la multiplicidad declarada

## El puente

Un cluster de Ehresmann de `P` a `Q` es una familia maximal de enlaces de las
componentes de `P` a las de `Q` tal que: cada componente de `P` tiene alguno;
dos que salen de la misma componente estan correlacionados por un zigzag de
enlaces distinguidos de `Q`; y la familia es cerrada por composicion con los
enlaces distinguidos de `P` y de `Q`.

Eso es exactamente un elemento de `lim_i colim_j Hom(P_i, Q_j)`: una CLASE de
enlaces por componente de `P` —la clase es el zigzag—, compatible con los
enlaces de `P`. Y ese conjunto es, por Yoneda y por la formula de los colimites
de pregavillas, el de los morfismos `ligar P ⟶ ligar Q`. Por eso aqui se
DEFINE

    Cluster P Q  :=  Nonempty (ligar P ⟶ ligar Q)

y lo que Ehresmann exige a los clusters sale gratis:

1. `cluster_comp`, `cluster_id` — los clusters componen y hay identidad.
2. `cluster_llega` — si hay cluster, cada componente de `P` tiene un enlace a
   alguna de `Q`. Su contrapuesta, `sin_cluster_si_no_llega`, es el criterio
   que se puede comprobar: basta UNA componente que no llegue a ninguna. Y
   para un patron DISCRETO el criterio es exacto (`cluster_discreto_iff`):
   hay cluster si y solo si cada componente llega a alguna.
3. `mesDeclarado` — con ligaduras DECLARADAS (que objeto es colimite de que
   patron) esto es un `EhresmannLinks.MESData`, y todos sus teoremas aplican.

## Lo que dice

4. `libre_sin_multiplicidad` — si la ligadura es la libre, no hay Principio de
   Multiplicidad: dos patrones con el mismo objeto libre tienen la identidad
   como cluster. Es `ComplexificacionLibre` dicho en el lenguaje de `MESData`.
5. `complejidad_exige_multiplicidad_declarada` — un enlace complejo exige un
   objeto con dos descomposiciones DECLARADAS sin cluster entre ellas.

Juntos: la multiplicidad no se construye, se declara. En el grafo la declaran
las dos lecturas de una flecha —lo que Lean necesita y lo que se estudia
antes—, que dan a un mismo concepto descomposiciones distintas.
-/

namespace MetamathProver.MultiplicidadDeclarada

open CategoryTheory CategoryTheory.Limits
open MetamathProver.ComplexificacionLibre (ligar enlace_entrante_por_componente)

universe u v

variable {C : Type u} [SmallCategory C]

/-- Un patron de `C`: un funtor desde una categoria pequeña de indices. Sus
enlaces distinguidos son las imagenes de los morfismos de `J`. -/
structure Patron (C : Type u) [SmallCategory C] where
  J : Type u
  [cat : SmallCategory J]
  F : J ⥤ C

attribute [instance] Patron.cat

/-- **Cluster de `P` a `Q`**: un morfismo entre sus objetos libres. -/
def Cluster (P Q : Patron C) : Prop :=
  Nonempty (ligar P.F ⟶ ligar Q.F)

theorem cluster_comp {P Q R : Patron C} (h₁ : Cluster P Q) (h₂ : Cluster Q R) :
    Cluster P R := by
  obtain ⟨f⟩ := h₁
  obtain ⟨g⟩ := h₂
  exact ⟨f ≫ g⟩

theorem cluster_id (P : Patron C) : Cluster P P :=
  ⟨𝟙 _⟩

/-- Si hay cluster de `P` a `Q`, cada componente de `P` tiene un enlace a
alguna componente de `Q`. -/
theorem cluster_llega {P Q : Patron C} (h : Cluster P Q) (i : P.J) :
    ∃ j : Q.J, Nonempty (P.F.obj i ⟶ Q.F.obj j) := by
  obtain ⟨φ⟩ := h
  obtain ⟨j, f, -⟩ :=
    enlace_entrante_por_componente Q.F (colimit.ι (P.F ⋙ yoneda) i ≫ φ)
  exact ⟨j, ⟨f⟩⟩

/-- **El criterio comprobable.** Si una componente de `P` no tiene enlace a
ninguna componente de `Q`, no hay cluster de `P` a `Q`. -/
theorem sin_cluster_si_no_llega {P Q : Patron C} (i : P.J)
    (h : ∀ j : Q.J, IsEmpty (P.F.obj i ⟶ Q.F.obj j)) : ¬ Cluster P Q := by
  intro hc
  obtain ⟨j, ⟨f⟩⟩ := cluster_llega hc i
  exact (h j).false f

/-- **El reciproco, para patrones discretos.** Si `P` no tiene enlaces
distinguidos —su categoria de indices es discreta— basta que cada componente
llegue a alguna de `Q`: la compatibilidad con los enlaces de `P` es vacia. Es el
caso de las anticadenas de un preorden. -/
theorem cluster_discreto {ι : Type u} (F : Discrete ι ⥤ C) (Q : Patron C)
    (h : ∀ i : ι, ∃ j : Q.J, Nonempty (F.obj ⟨i⟩ ⟶ Q.F.obj j)) :
    Cluster ⟨Discrete ι, F⟩ Q := by
  choose j f using h
  exact ⟨colimit.desc (F ⋙ yoneda)
    ⟨ligar Q.F, Discrete.natTrans fun i =>
      yoneda.map (f i.as).some ≫ colimit.ι (Q.F ⋙ yoneda) (j i.as)⟩⟩

/-- **El criterio entero, para patrones discretos**: hay cluster si y solo si
cada componente llega a alguna de `Q`. Es lo que se calcula en Python. -/
theorem cluster_discreto_iff {ι : Type u} (F : Discrete ι ⥤ C) (Q : Patron C) :
    Cluster ⟨Discrete ι, F⟩ Q ↔
      ∀ i : ι, ∃ j : Q.J, Nonempty (F.obj ⟨i⟩ ⟶ Q.F.obj j) :=
  ⟨fun hc i => cluster_llega hc ⟨i⟩, cluster_discreto F Q⟩

/-- **El modelo MES de las descomposiciones declaradas.** `binding p` es el
objeto que se DECLARA colimite del patron `patron p`; los clusters son los
libres. -/
def mesDeclarado {O Pat : Type v} (binding : Pat → O) (patron : Pat → Patron C) :
    EhresmannLinks.MESData O Pat where
  binding := binding
  Cluster p q := Cluster (patron p) (patron q)
  cluster_comp := cluster_comp
  cluster_id p := cluster_id (patron p)

/-- **Sin multiplicidad en la ligadura libre.** Si cada patron se liga a su
objeto libre, dos patrones con el mismo objeto estan conectados por la
identidad: ningun objeto es multifacetico. -/
theorem libre_sin_multiplicidad {Pat : Type (u + 1)} (patron : Pat → Patron C)
    (b : Cᵒᵖ ⥤ Type u) :
    ¬ EhresmannLinks.PrincipioDeMultiplicidad
        (mesDeclarado (fun p => ligar (patron p).F) patron) b := by
  rintro ⟨Q, Q', hQ, hQ', -, hno⟩
  exact hno ⟨eqToHom (hQ.trans hQ'.symm)⟩

/-- **La complejidad exige multiplicidad declarada.** Si `a → b` y `b → c` son
simples a traves de dos descomposiciones distintas de `b`, y el compuesto
`a → c` no es simple, entonces `b` es multifacetico: tiene dos descomposiciones
declaradas sin cluster entre ellas. -/
theorem complejidad_exige_multiplicidad_declarada {O Pat : Type v}
    (binding : Pat → O) (patron : Pat → Patron C) {a b c : O} {P Q Q' R : Pat}
    (hP : binding P = a) (hQ : binding Q = b) (hQ' : binding Q' = b)
    (hR : binding R = c)
    (h₁ : Cluster (patron P) (patron Q)) (h₂ : Cluster (patron Q') (patron R))
    (hdistintas : Q ≠ Q')
    (hcomplejo : ¬ EhresmannLinks.EsSimple (mesDeclarado binding patron) a c) :
    EhresmannLinks.PrincipioDeMultiplicidad (mesDeclarado binding patron) b := by
  by_contra hsin
  exact hcomplejo (EhresmannLinks.multiplicidad_necesaria_para_complejidad
    (mesDeclarado binding patron) hsin hQ hQ' hP hR h₁ h₂ hdistintas)

end MetamathProver.MultiplicidadDeclarada
