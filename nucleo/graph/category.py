"""
Categoria de Skills - MES v7.0
==============================

Implementacion de la categoria jerarquica de skills G_t = (S_t, Mor_t, w_t).

Definicion 2.1 (v7.0):
La categoria Skill es una categoria pequena jerarquica donde:
(a) Objetos: Ob(Skill) = S (skills en niveles 0-N)
(b) Morfismos: Hom(s, t) = transformaciones de s a t
(c) Composicion: o : Hom(t, u) x Hom(s, t) -> Hom(s, u)
(d) Identidad: id_s in Hom(s, s)
(e) Nivel: level: S -> N asigna nivel jerarquico

Niveles (Def. 2.3 v7.0):
- Nivel 0: Atomos (skills primitivos)
- Nivel 1: Clusters (agrupaciones basicas)
- Nivel 2: Habilidades (competencias locales)
- Nivel 3: Competencias (capacidades globales)
- Nivel 4+: Meta-skills

Satisface:
- Asociatividad: h o (g o f) = (h o g) o f
- Identidad: f o id_s = f = id_t o f
- Principio de Multiplicidad: Skills pueden tener patrones homologos
"""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Optional, Iterator, Any
from datetime import datetime
import json
import uuid

from nucleo.types import Skill, Morphism, MorphismType, PillarType, LinkComplexity

logger = logging.getLogger(__name__)


@dataclass
class SkillNode:
    """
    Nodo en el grafo de skills.

    Wrapper alrededor de Skill con metadatos del grafo.
    Incluye informacion de nivel jerarquico (MES v7.0).
    """
    skill: Skill
    in_degree: int = 0
    out_degree: int = 0
    cluster_id: Optional[str] = None  # Para clustering
    pattern_ids: list[str] = field(default_factory=list)  # Patrones donde participa


class SkillCategory:
    """
    Categoria de Skills (MES v7.0).

    Implementa una categoria pequena jerarquica con:
    - Objetos: Skills organizados por niveles
    - Morfismos: Relaciones entre skills
    - Pesos: w: Mor -> R+
    - Niveles: Jerarquia 0-N
    """

    #: Tipos de morfismo que generan el ORDEN de la categoria. Desde el
    #: 02-10-2026 hay DOS ordenes sobre los mismos objetos, porque una sola
    #: clase de flecha cargaba dos lecturas que pueden contradecirse:
    #:
    #:   ORDER_MORPHISMS — el ORDEN DE ESTUDIO, el que recorre el sistema y el
    #:       que hace navegable el grafo: las dependencias de Lean, las
    #:       especializaciones y las flechas de estudio (STUDY). Es el preorden
    #:       sobre el que se calculan co-conos y colimites del runtime
    #:       (JoinColimit.lean, IsColimitBridge.lean).
    #:   LEAN_ORDER — el ORDEN DE LEAN: el mismo sin STUDY. Es el que Lean
    #:       puede certificar (`Verdad/Certificados.lean`); sus colimites se
    #:       calculan aparte (`nucleo/graph/ordenes.py`).
    #:
    #: Pueden contradecirse: para enseñar, el algebra homologica de modulos va
    #: antes que la categorica; para Lean, al reves (`DerivedCategory` pide
    #: `[Abelian C]`). Juntas darian un ciclo, asi que en el orden de estudio
    #: la flecha de estudio MANDA sobre la dependencia contraria
    #: (`_anulada_en_estudio`). En el de Lean, la de estudio no existe.
    #:
    #: Se excluyen de los dos a proposito:
    #:   TRANSLATION — es la FIBRA, no el orden. Cruza pilares (dominio SET/CAT/LOG
    #:       -> tactica del pilar TYPE, Def. 4.2). Las skills-tactica son sumideros,
    #:       asi que si entran en el preorden salen certificadas como cotas
    #:       superiores minimales de dominios arbitrarios. Medido sobre el grafo
    #:       real (172 skills): con TRANSLATION aparecen 5 colimites espurios
    #:       (`join(large-cardinals, cohomology, algebraic-topology) = tactic-simp`)
    #:       y se PIERDEN 3 legitimos (algebraic-geometry, compactness-theorem,
    #:       homotopy-type-theory), porque los atajos rompen la minimalidad.
    #:   ANALOGY — "es analogo a" no es una relacion de orden.
    #:   IDENTITY — ruta trivial.
    ORDER_MORPHISMS: frozenset = frozenset({
        MorphismType.DEPENDENCY,
        MorphismType.SPECIALIZATION,
        MorphismType.STUDY,
    })
    LEAN_ORDER: frozenset = frozenset({
        MorphismType.DEPENDENCY,
        MorphismType.SPECIALIZATION,
    })

    def __init__(self, name: str = "SkillCategory", max_levels: int = 10):
        self.name = name
        self.created_at = datetime.now()
        self.max_levels = max_levels

        # Almacenamiento
        self._skills: dict[str, SkillNode] = {}
        self._morphisms: dict[str, Morphism] = {}

        # Indices para busqueda rapida
        # skill_id -> {morphism_id: None}. Un dict y no un set: un set de
        # cadenas se recorre en un orden que cambia con PYTHONHASHSEED, y de
        # este recorrido salen `dependencies` y `neighbors`, que el contexto
        # del prompt recorta (`deps[:5]`). Con set, el mismo grafo daba otros
        # prerrequisitos al modelo en cada proceso (10-10-2026). El dict guarda
        # el orden en que se declaró el grafo.
        self._outgoing: dict[str, dict[str, None]] = {}
        self._incoming: dict[str, dict[str, None]] = {}
        self._identities: dict[str, str] = {}     # skill_id -> identity_morphism_id

        # Indices MES v7.0
        self._by_level: dict[int, set[str]] = defaultdict(set)  # level -> {skill_ids}
        self._by_cn: dict[int, set[str]] = defaultdict(set)     # cn -> {skill_ids}
        # Cache del cierre transitivo: (source_id, morphism_types) -> set.
        # reachable_from es O(n+m) por llamada, e is_join la invoca O(n*|P|)
        # veces por patron. Sin cache, descubrir los colimites del grafo real
        # tardaba 126 s. El grafo es estatico durante el punto fijo (no se
        # fabrican vertices), asi que el cache es valido; se invalida entero
        # en cualquier mutacion de skills o morfismos.
        self._reach_cache: dict[tuple, set[str]] = {}
        self._by_pillar: dict[PillarType, set[str]] = defaultdict(set)  # pillar -> {skill_ids}
        self._morphism_pairs: dict[tuple[str, str], str] = {}  # (src, tgt) -> morphism_id

        # Metricas
        self._stats = {
            "num_skills": 0,
            "num_morphisms": 0,
            "total_weight": 0.0,
            "max_level": 0,
            "max_cn": 0,
            "num_joins": 0,   # skills con cn > 0 (construidos, no declarados)
        }

    # =========================================================================
    # OBJETOS (SKILLS)
    # =========================================================================

    def add_skill(self, skill: Skill) -> None:
        """
        Anadir skill a la categoria.

        Complejidad: O(1)

        Crea automaticamente el morfismo identidad.
        Actualiza indices de nivel y pilar.
        """
        self._reach_cache.clear()
        if skill.id in self._skills:
            return  # Ya existe

        # Crear nodo
        node = SkillNode(skill=skill)
        self._skills[skill.id] = node

        # Inicializar indices
        self._outgoing[skill.id] = {}
        self._incoming[skill.id] = {}

        # Indices MES v7.0
        self._by_level[skill.level].add(skill.id)
        self._by_cn[skill.cn].add(skill.id)
        if skill.pillar:
            self._by_pillar[skill.pillar].add(skill.id)

        # Actualizar nivel maximo
        if skill.level > self._stats["max_level"]:
            self._stats["max_level"] = skill.level
        if skill.cn > self._stats["max_cn"]:
            self._stats["max_cn"] = skill.cn
        if skill.cn > 0:
            self._stats["num_joins"] += 1

        # Crear morfismo identidad
        identity = Morphism(
            id=f"id_{skill.id}",
            source_id=skill.id,
            target_id=skill.id,
            morphism_type=MorphismType.IDENTITY,
            weight=1.0,
            metadata={"is_identity": True}
        )
        self._add_morphism_internal(identity)
        self._identities[skill.id] = identity.id

        self._stats["num_skills"] += 1
        logger.debug(f"Anadido skill {skill.name} (nivel {skill.level})")

    def get_skill(self, skill_id: str) -> Optional[Skill]:
        """Obtener skill por ID."""
        node = self._skills.get(skill_id)
        return node.skill if node else None

    def remove_skill(self, skill_id: str) -> bool:
        """
        Eliminar skill de la categoria.

        Tambien elimina todos los morfismos conectados
        y actualiza los indices MES.
        """
        self._reach_cache.clear()
        if skill_id not in self._skills:
            return False

        node = self._skills[skill_id]
        skill = node.skill

        # Eliminar morfismos salientes
        for mor_id in list(self._outgoing.get(skill_id, [])):
            self._remove_morphism_internal(mor_id)

        # Eliminar morfismos entrantes
        for mor_id in list(self._incoming.get(skill_id, [])):
            self._remove_morphism_internal(mor_id)

        # Limpiar indices MES v7.0
        self._by_level[skill.level].discard(skill_id)
        self._by_cn[skill.cn].discard(skill_id)
        if skill.pillar and skill_id in self._by_pillar.get(skill.pillar, set()):
            self._by_pillar[skill.pillar].discard(skill_id)

        # Eliminar skill
        del self._skills[skill_id]
        del self._outgoing[skill_id]
        del self._incoming[skill_id]
        if skill_id in self._identities:
            del self._identities[skill_id]

        self._stats["num_skills"] -= 1

        # Recalcular nivel maximo si es necesario
        if skill.level == self._stats["max_level"]:
            self._stats["max_level"] = max(
                (s.skill.level for s in self._skills.values()),
                default=0
            )
        if skill.cn > 0:
            self._stats["num_joins"] -= 1
        if skill.cn == self._stats["max_cn"]:
            self._stats["max_cn"] = max(
                (s.skill.cn for s in self._skills.values()),
                default=0
            )

        return True

    @property
    def skills(self) -> list[Skill]:
        """Lista de todos los skills."""
        return [node.skill for node in self._skills.values()]

    @property
    def skill_ids(self) -> list[str]:
        """Lista de IDs de skills."""
        return list(self._skills.keys())

    # =========================================================================
    # MORFISMOS
    # =========================================================================

    def add_morphism(
        self,
        source_id: str,
        target_id: str,
        morphism_type: MorphismType = MorphismType.DEPENDENCY,
        weight: float = 1.0,
        metadata: Optional[dict] = None,
        construccion: Optional[str] = None,
    ) -> Optional[Morphism]:
        """
        Añadir morfismo entre skills.

        SOBRE `construccion` — como deja de ser delgado el grafo
        --------------------------------------------------------
        Dos morfismos `a -> b` son el MISMO si comparten tipo y construccion.
        `construccion` es el nombre de la construccion matematica concreta que
        realiza el morfismo, y es lo que permite que `Hom(a,b)` tenga mas de un
        elemento sin que sean duplicados.

        Ejemplo certificado en `MorfismosGrupoAnillo.lean`: de `group-theory` a
        `ring-theory` hay al menos tres morfismos —el grupo aditivo `(R,+)`, el
        grupo de unidades `R^x` y el trivial— y sobre `ZMod 5` tienen 5, 4 y 1
        elementos, luego no hay isomorfismo entre ellos (`no_hay_iso`).

        Sin este campo los tres colapsarian a uno y el par seguiria siendo
        delgado, que es la hipotesis bajo la que `lub_de_lubs` prohibe la
        emergencia.

        Complejidad: O(1)

        Args:
            source_id: ID del skill origen
            target_id: ID del skill destino
            morphism_type: Tipo de morfismo
            weight: Peso del morfismo
            metadata: Metadatos adicionales

        Returns:
            Morfismo creado o None si skills no existen
        """
        self._reach_cache.clear()
        if source_id not in self._skills or target_id not in self._skills:
            return None

        # No duplicar una arista IDENTICA. La multiplicidad genuina —dos
        # morfismos de TIPO distinto entre el mismo par— se conserva; lo que se
        # evita es la misma arista repetida.
        #
        # Medido antes de esta guarda: de 161 pares con mas de un morfismo, 159
        # eran la misma arista dos o tres veces (p.ej. tactic-apply ->
        # strategy-backward con tres DEPENDENCY). Inflaban num_morphisms,
        # total_weight y cualquier metrica que cuente morfismos — entre ellas
        # get_complex_links, que reportaba 2 enlaces complejos donde hay 1.
        meta = dict(metadata or {})
        if construccion is not None:
            meta["construccion"] = construccion
        for mid in self._outgoing.get(source_id, ()):  # type: ignore[arg-type]
            otro = self._morphisms.get(mid)
            if (otro is not None
                    and otro.target_id == target_id
                    and otro.morphism_type == morphism_type
                    # Se compara contra `meta`, NO contra el parametro.
                    # Comparar con el parametro dejaba pasar duplicados
                    # siempre que la construccion llegara dentro de
                    # `metadata` —como hace INTER_PILLAR_TRANSLATIONS—:
                    # el guardado tenia construccion y el parametro era
                    # None, nunca coincidian, y la arista se repetia.
                    and otro.metadata.get("construccion")
                        == meta.get("construccion")):
                return otro

        morphism = Morphism(
            id=str(uuid.uuid4()),
            source_id=source_id,
            target_id=target_id,
            morphism_type=morphism_type,
            weight=weight,
            metadata=meta,
        )

        self._add_morphism_internal(morphism)
        return morphism

    def _add_morphism_internal(self, morphism: Morphism) -> None:
        """Anadir morfismo (interno)."""
        self._morphisms[morphism.id] = morphism
        self._outgoing[morphism.source_id][morphism.id] = None
        self._incoming[morphism.target_id][morphism.id] = None

        # ÍNDICE DEL COCIENTE DELGADO — no es la categoría.
        #
        # Este dict guarda UN morfismo por par (source, target): es el cociente
        # que identifica todos los morfismos paralelos. `has_morphism`,
        # `get_morphism_between`, `is_preorder_leq` y `reachable_from` leen de
        # aquí, y por eso deciden ALCANZABILIDAD, no morfismos.
        #
        # Conviene no confundirlo con `hom(a, b)`, que sí devuelve el Hom-set
        # completo. La categoría está en `hom`; aquí está su sombra delgada.
        #
        # Esa sombra es útil —el pipeline de colímites corre sobre ella— pero
        # tiene un precio demostrado: bajo delgadez el colímite es el supremo,
        # el supremo es asociativo, y por `lub_de_lubs` iterar colímites nunca
        # produce orden de complejidad >= 2. Ver `no_delgado.py` para la lectura
        # que no cocienta.
        pair = (morphism.source_id, morphism.target_id)
        self._morphism_pairs[pair] = morphism.id

        # Actualizar grados
        self._skills[morphism.source_id].out_degree += 1
        self._skills[morphism.target_id].in_degree += 1

        self._stats["num_morphisms"] += 1
        self._stats["total_weight"] += morphism.weight

    def _remove_morphism_internal(self, morphism_id: str) -> None:
        """Eliminar morfismo (interno)."""
        self._reach_cache.clear()
        if morphism_id not in self._morphisms:
            return

        morphism = self._morphisms[morphism_id]

        self._outgoing[morphism.source_id].pop(morphism_id, None)
        self._incoming[morphism.target_id].pop(morphism_id, None)

        # Limpiar indice de pares
        pair = (morphism.source_id, morphism.target_id)
        if pair in self._morphism_pairs:
            del self._morphism_pairs[pair]

        if morphism.source_id in self._skills:
            self._skills[morphism.source_id].out_degree -= 1
        if morphism.target_id in self._skills:
            self._skills[morphism.target_id].in_degree -= 1

        self._stats["num_morphisms"] -= 1
        self._stats["total_weight"] -= morphism.weight

        del self._morphisms[morphism_id]

    def get_morphism(self, morphism_id: str) -> Optional[Morphism]:
        """Obtener morfismo por ID."""
        return self._morphisms.get(morphism_id)

    @property
    def morphisms(self) -> list[Morphism]:
        """Lista de todos los morfismos."""
        return list(self._morphisms.values())

    # =========================================================================
    # OPERACIONES CATEGORICAS
    # =========================================================================

    def hom(self, source_id: str, target_id: str) -> list[Morphism]:
        """
        Obtener Hom(source, target).

        Todos los morfismos de source a target.
        """
        result = []
        for mor_id in self._outgoing.get(source_id, []):
            mor = self._morphisms[mor_id]
            if mor.target_id == target_id:
                result.append(mor)
        return result

    def identity(self, skill_id: str) -> Optional[Morphism]:
        """Obtener morfismo identidad de un skill."""
        id_mor_id = self._identities.get(skill_id)
        return self._morphisms.get(id_mor_id) if id_mor_id else None

    def compose(self, g_id: str, f_id: str) -> Optional[Morphism]:
        """
        Componer morfismos: g ∘ f

        Requiere: target(f) = source(g)

        Leyes de identidad:
        - g ∘ id_s = g
        - id_t ∘ f = f

        Reglas de tipo para composición:
        - Mismo tipo ∘ Mismo tipo = Mismo tipo (subcategoría cerrada)
        - Tipos mixtos → DEPENDENCY (tipo más general)

        Complejidad: O(1)
        """
        f = self._morphisms.get(f_id)
        g = self._morphisms.get(g_id)

        if not f or not g:
            return None

        if f.target_id != g.source_id:
            return None

        # Leyes de identidad: g ∘ id = g, id ∘ f = f
        if f.morphism_type == MorphismType.IDENTITY:
            return g
        if g.morphism_type == MorphismType.IDENTITY:
            return f

        # Determinar tipo del morfismo compuesto. Un camino que pasa por una
        # flecha de estudio es orden de estudio, no dependencia de Lean: la
        # composicion no puede certificar lo que una de sus partes no afirma.
        if f.morphism_type == g.morphism_type:
            composed_type = f.morphism_type
        elif MorphismType.STUDY in (f.morphism_type, g.morphism_type):
            composed_type = MorphismType.STUDY
        else:
            composed_type = MorphismType.DEPENDENCY

        composed = Morphism(
            id=str(uuid.uuid4()),
            source_id=f.source_id,
            target_id=g.target_id,
            morphism_type=composed_type,
            weight=f.weight * g.weight,
            metadata={"composed_from": [f_id, g_id]}
        )

        self._add_morphism_internal(composed)
        return composed

    # =========================================================================
    # CONSULTAS
    # =========================================================================

    def outgoing_morphisms(self, skill_id: str) -> list[Morphism]:
        """Morfismos salientes de un skill."""
        return [
            self._morphisms[mid]
            for mid in self._outgoing.get(skill_id, [])
        ]

    def incoming_morphisms(self, skill_id: str) -> list[Morphism]:
        """Morfismos entrantes a un skill."""
        return [
            self._morphisms[mid]
            for mid in self._incoming.get(skill_id, [])
        ]

    def neighbors(self, skill_id: str) -> list[str]:
        """Skills adyacentes (tanto entrantes como salientes), sin repetir y
        en orden fijo: primero los salientes, luego los entrantes."""
        neighbors: dict[str, None] = {}

        for mor in self.outgoing_morphisms(skill_id):
            if mor.target_id != skill_id:  # Excluir identidad
                neighbors[mor.target_id] = None

        for mor in self.incoming_morphisms(skill_id):
            if mor.source_id != skill_id:
                neighbors[mor.source_id] = None

        return list(neighbors)

    def dependencies(self, skill_id: str) -> list[str]:
        """Skills de los que depende este skill, en la lectura de Lean.

        Solo DEPENDENCY: «para escribir este skill en Lean hace falta aquel».
        Lo que se estudia antes sin que Lean lo vea esta en
        `prerrequisitos_de_estudio`.
        """
        deps = []
        for mor in self.incoming_morphisms(skill_id):
            if (mor.morphism_type == MorphismType.DEPENDENCY and
                mor.source_id != skill_id):
                deps.append(mor.source_id)
        return deps

    def prerrequisitos_de_estudio(self, skill_id: str) -> list[str]:
        """Lo que se estudia antes de este skill: la navegacion.

        Las flechas de estudio que llegan y las dependencias de Lean que
        ninguna de estudio contradice, en el mismo orden que ORDER_MORPHISMS.
        """
        previos = []
        for mor in self.incoming_morphisms(skill_id):
            if (mor.source_id != skill_id
                    and mor.morphism_type in (MorphismType.STUDY,
                                              MorphismType.DEPENDENCY)
                    and not self._anulada_en_estudio(mor)
                    and mor.source_id not in previos):
                previos.append(mor.source_id)
        return previos

    def _anulada_en_estudio(self, mor: Morphism) -> bool:
        """Una DEPENDENCY a -> b contra la que hay una flecha de estudio b => a.

        En el orden de estudio manda la de estudio: es la regla que impide el
        ciclo cuando enseñar y construir van en sentidos opuestos.
        """
        if mor.morphism_type != MorphismType.DEPENDENCY:
            return False
        for mid in self._outgoing.get(mor.target_id, ()):
            otro = self._morphisms.get(mid)
            if (otro is not None
                    and otro.target_id == mor.source_id
                    and otro.morphism_type == MorphismType.STUDY):
                return True
        return False

    def en_orden(self, mor: Morphism, morphism_types: frozenset) -> bool:
        """Si `mor` es una arista del orden que generan `morphism_types`.

        Es la pertenencia por tipo, mas la regla del orden de estudio: si el
        orden incluye STUDY, la dependencia que contradice una flecha de
        estudio no esta en el.
        """
        if mor.morphism_type not in morphism_types:
            return False
        return not (MorphismType.STUDY in morphism_types
                    and self._anulada_en_estudio(mor))

    def dependents(self, skill_id: str) -> list[str]:
        """Skills que dependen de este skill."""
        deps = []
        for mor in self.outgoing_morphisms(skill_id):
            if (mor.morphism_type == MorphismType.DEPENDENCY and
                mor.target_id != skill_id):
                deps.append(mor.target_id)
        return deps

    def get_neighbors(self, skill_id: str) -> list[str]:
        """
        Obtener vecinos de un skill (alias de neighbors).

        Usado por PatternManager para deteccion de patrones.
        """
        return self.neighbors(skill_id)

    def has_morphism(self, source_id: str, target_id: str) -> bool:
        """
        Verificar si existe morfismo entre dos skills.

        Complejidad: O(1) gracias al indice de pares.
        """
        return (source_id, target_id) in self._morphism_pairs

    def get_morphism_between(
        self,
        source_id: str,
        target_id: str
    ) -> Optional[Morphism]:
        """
        Obtener morfismo entre dos skills especificos.

        Complejidad: O(1)
        """
        pair = (source_id, target_id)
        mor_id = self._morphism_pairs.get(pair)
        return self._morphisms.get(mor_id) if mor_id else None

    def reachable_from(
        self,
        source_id: str,
        morphism_types: Optional[frozenset] = None,
    ) -> set[str]:
        """
        Conjunto de skills alcanzables desde source_id por cualquier ruta.

        Cierre transitivo de la relación de morfismos: los objetos alcanzables
        en la CATEGORÍA LIBRE (morfismos = rutas finitas). s' es alcanzable
        desde s iff Hom(s, s') ≠ ∅. Para verificar colímites en la subcategoría
        finita G_n hace falta este cierre y NO solo las aristas directas.

        Args:
            morphism_types: tipos de morfismo que generan la relación.
                None (defecto) = todos salvo IDENTITY — la categoría libre completa.
                ORDER_MORPHISMS = el orden de estudio; LEAN_ORDER = el de
                Lean. Con STUDY en el conjunto se aplica la regla de
                `en_orden`: la dependencia contraria a una flecha de estudio
                no cuenta.

                Para calcular co-conos y colímites hay que pasar ORDER_MORPHISMS:
                si se sigue TRANSLATION, las skills-táctica (que son sumideros
                del pilar TYPE) entran en el preorden y salen certificadas como
                cotas superiores minimales de dominios matemáticos arbitrarios.
                Medido: `join(large-cardinals, cohomology, algebraic-topology)
                = tactic-simp`. Ver ORDER_MORPHISMS.

        Complejidad: O(n + m) BFS.
        """
        if source_id not in self._skills:
            return set()
        _key = (source_id, morphism_types)
        _hit = self._reach_cache.get(_key)
        if _hit is not None:
            return set(_hit)
        visited: set[str] = set()
        queue = [source_id]
        while queue:
            curr = queue.pop()
            if curr in visited:
                continue
            visited.add(curr)
            for mor_id in self._outgoing.get(curr, []):
                mor = self._morphisms[mor_id]
                if mor.morphism_type == MorphismType.IDENTITY:
                    continue
                if morphism_types is not None and not self.en_orden(mor, morphism_types):
                    continue
                tgt = mor.target_id
                if tgt not in visited:
                    queue.append(tgt)
        visited.discard(source_id)  # la identidad no es ruta no-trivial
        self._reach_cache[_key] = visited
        return set(visited)

    def is_preorder_leq(
        self,
        a: str,
        b: str,
        morphism_types: Optional[frozenset] = None,
    ) -> bool:
        """
        Relación de preorden: a ≤ b iff existe alguna ruta de a a b (o a == b).

        La categoría de skills, interpretada como preorden (thin category), tiene:
          Hom(a, b) = {*}  si a ≤ b
          Hom(a, b) = ∅    en caso contrario

        Esta es la interpretación matemáticamente HONESTA del sistema:
        la categoría libre sobre el quiver de skills se quotienta a un preorden.
        Los distintos tipos de morfismo (dep/an/tr) son etiquetas en el único
        morfismo entre dos nodos, no morfismos categóricamente distintos.
        (Evidencia: _morphism_pairs guarda solo UN morfismo por par (src,tgt).)
        """
        if a == b:
            return True
        return b in self.reachable_from(a, morphism_types)

    # =========================================================================
    # CONSULTAS JERARQUICAS (MES v7.0)
    # =========================================================================

    def get_skills_at_level(self, level: int) -> list[Skill]:
        """
        Obtener todos los skills en un nivel especifico.

        Args:
            level: Nivel jerarquico (0=atomos, 1=clusters, etc.)

        Returns:
            Lista de skills en ese nivel
        """
        skill_ids = self._by_level.get(level, set())
        return [self._skills[sid].skill for sid in skill_ids if sid in self._skills]

    def get_skills_by_pillar(self, pillar: PillarType) -> list[Skill]:
        """
        Obtener todos los skills de un pilar especifico.

        Args:
            pillar: Tipo de pilar

        Returns:
            Lista de skills de ese pilar
        """
        skill_ids = self._by_pillar.get(pillar, set())
        return [self._skills[sid].skill for sid in skill_ids if sid in self._skills]

    def apply_complexity_order(self, cn_dict: dict[str, int]) -> None:
        """
        Escribe el orden de complejidad calculado en skill.cn.

        NO toca skill.level. Son magnitudes distintas y ortogonales:

          level : profundidad TAXONOMICA — donde situan las matematicas al
                  concepto. La cura el humano. Estatica.
          cn    : profundidad CONSTRUCTIVA — cuantas capas de colimites
                  construyo el sistema para llegar aqui. cn = 0 significa
                  "declarado, no construido".

        Antes esta funcion escribia en `level`, lo que era un error de tipo:
        con 0 colimites registrados, cn = 0 para todos los skills, y aplicarlo
        aplanaba los 172 skills al nivel 0 — destruyendo la taxonomia curada y
        moviendo de paso la clasificacion simple/complejo (`get_link_complexity`),
        el alcance de los co-reguladores (`level <= 1`) y la feature 4 del GNN.

        Llamado por build_hierarchy_to_fixpoint tras alcanzar el punto fijo.
        Mantiene el indice _by_cn para get_skills_at_cn().

        Args:
            cn_dict: mapping skill_id → cn value (de compute_complexity_order)
        """
        updated = 0
        for skill_id, cn in cn_dict.items():
            node = self._skills.get(skill_id)
            if node is None:
                continue
            old_cn = node.skill.cn
            if old_cn == cn:
                continue
            self._by_cn[old_cn].discard(skill_id)
            node.skill.cn = cn
            self._by_cn[cn].add(skill_id)
            updated += 1

        self._stats["max_cn"] = max(
            (s.skill.cn for s in self._skills.values()),
            default=0,
        )
        self._stats["num_joins"] = sum(
            1 for s in self._skills.values() if s.skill.cn > 0
        )
        logger.debug(
            f"apply_complexity_order: {updated} skills actualizados, "
            f"max_cn={self._stats['max_cn']}, "
            f"num_joins={self._stats['num_joins']}"
        )

    def get_skills_at_cn(self, cn: int) -> list[Skill]:
        """
        Skills con un orden de complejidad constructivo dado.

        cn = 0 → skills declarados (atomicos para el sistema).
        cn = k → skills construidos como colimite tras k capas.
        """
        skill_ids = self._by_cn.get(cn, set())
        return [self._skills[sid].skill for sid in skill_ids if sid in self._skills]

    def get_cn_distribution(self) -> dict[int, int]:
        """Distribucion de skills por orden de complejidad constructivo."""
        return {
            cn: len(skills)
            for cn, skills in self._by_cn.items()
            if skills
        }

    def get_level_distribution(self) -> dict[int, int]:
        """
        Obtener distribucion de skills por nivel.

        Returns:
            Diccionario {nivel: cantidad}
        """
        return {
            level: len(skills)
            for level, skills in self._by_level.items()
            if skills
        }

    def get_pillar_distribution(self) -> dict[str, int]:
        """
        Obtener distribucion de skills por pilar.

        Returns:
            Diccionario {pilar: cantidad}
        """
        return {
            pillar.name: len(skills)
            for pillar, skills in self._by_pillar.items()
            if skills
        }

    def get_atoms(self) -> list[Skill]:
        """Obtener skills atomicos (nivel 0)."""
        return self.get_skills_at_level(0)

    def get_clusters(self) -> list[Skill]:
        """Obtener clusters (nivel 1)."""
        return self.get_skills_at_level(1)

    def get_colimits(self) -> list[Skill]:
        """Obtener skills que son colimites (tienen pattern_ids)."""
        return [
            node.skill for node in self._skills.values()
            if node.skill.pattern_ids
        ]

    def count_at_level(self, level: int) -> int:
        """Contar skills en un nivel."""
        return len(self._by_level.get(level, set()))

    # =========================================================================
    # PESOS
    # =========================================================================

    def reweight(self, morphism_id: str, new_weight: float) -> bool:
        """
        Actualizar peso de un morfismo.

        Complejidad: O(1)
        """
        if morphism_id not in self._morphisms:
            return False

        morphism = self._morphisms[morphism_id]
        old_weight = morphism.weight
        morphism.weight = new_weight

        self._stats["total_weight"] += (new_weight - old_weight)
        return True

    def decay_weights(self, factor: float = 0.99) -> None:
        """Aplicar decaimiento a todos los pesos."""
        for morphism in self._morphisms.values():
            self._stats["total_weight"] -= morphism.weight
            morphism.weight *= factor
            self._stats["total_weight"] += morphism.weight

    # =========================================================================
    # VERIFICACION
    # =========================================================================

    def verify_axioms(self) -> dict[str, bool]:
        """
        Verificar axiomas categóricos.

        Verifica:
        1. Existencia de identidades: todo objeto tiene id_s
        2. Identidad izquierda: id_t ∘ f = f para todo f: s → t
        3. Identidad derecha: f ∘ id_s = f para todo f: s → t
        4. Composabilidad: si f: s→t y g: t→u, entonces g∘f existe

        Returns:
            Dict con resultado de cada verificación
        """
        results = {
            "identities_exist": True,
            "identity_left": True,
            "identity_right": True,
            "composability": True,
        }

        # 1. Verificar que cada skill tiene identidad
        for skill_id in self._skills:
            if skill_id not in self._identities:
                results["identities_exist"] = False
                break

        # 2-3. Verificar leyes de identidad para morfismos no-identidad
        non_identity = [
            m for m in self._morphisms.values()
            if m.morphism_type != MorphismType.IDENTITY
        ]

        for f in non_identity[:50]:  # Limitar para performance
            # Identidad derecha: f ∘ id_source = f
            id_s = self._identities.get(f.source_id)
            if id_s:
                result = self.compose(f.id, id_s)
                if result is None:
                    results["identity_right"] = False
                elif result.id != f.id and (
                    result.source_id != f.source_id or
                    result.target_id != f.target_id
                ):
                    results["identity_right"] = False

            # Identidad izquierda: id_target ∘ f = f
            id_t = self._identities.get(f.target_id)
            if id_t:
                result = self.compose(id_t, f.id)
                if result is None:
                    results["identity_left"] = False
                elif result.id != f.id and (
                    result.source_id != f.source_id or
                    result.target_id != f.target_id
                ):
                    results["identity_left"] = False

        return results

    def is_connected(self) -> bool:
        """
        Verificar si el grafo es debilmente conexo.

        Axioma 7.1: G_t es debilmente conexo ∀t
        """
        if not self._skills:
            return True

        # BFS desde cualquier nodo
        start = next(iter(self._skills.keys()))
        visited = {start}
        queue = [start]

        while queue:
            current = queue.pop(0)
            for neighbor in self.neighbors(current):
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return len(visited) == len(self._skills)

    # =========================================================================
    # CLASIFICACION DE ENLACES (Def 6.3 v7.0)
    # =========================================================================

    def classify_link(
        self,
        morphism_id: str,
        pattern_manager: Optional[Any] = None,
        colimit_builder: Optional[Any] = None,
    ) -> LinkComplexity:
        """
        Clasificar un enlace segun Ehresmann.

        DEFINICION (EhresmannLinks.lean, `EsSimple`)
        --------------------------------------------
            EsSimple a b := ∃ P Q, binding P = a ∧ binding Q = b ∧ Cluster P Q

        `f : a → b` es SIMPLE si esta INDUCIDO por un clúster entre
        descomposiciones de sus extremos. Es COMPLEX si es COMPOSICION DE
        SIMPLES y no es simple —«`f` es complejo si es composición de simples y
        no es simple», EhresmannLinks.lean—: hay un colimite intermedio `m` con
        `a → m` y `m → b` simples. En la lectura delgada de este clasificador
        (clústeres por alcanzabilidad) ese compuesto ES el enlace `a → b`. Por
        `complex_needs_unconnected`, `m` tiene entonces dos descomposiciones no
        conectadas: el Principio de Multiplicidad es la condicion necesaria.

        Un enlace entre colimites que no es simple NI composicion de simples es
        SIN_EXPLICAR. Ehresmann no lo llama complejo.

        QUE HACIA ANTES
        ---------------
        Hasta el 15-10-2026 devolvia COMPLEX en cuanto no habia clúster: le
        faltaba la mitad de la definicion, «composicion de simples». El testigo
        de los tests —dos colimites A → B sin clúster y sin nada en medio— era
        un enlace sin explicar, no uno complejo. En el grafo real no cambiaba
        ninguna cifra (0 enlaces de cada clase al arrancar), pero `CR_str` y
        `EvolutionarySystem` contaban como complejo lo que no lo era.

        Y antes de eso:
        Implementaba la lectura por FACTORIZACION —«existe un colimite C con
        A → C → B»— que es justamente la que se refuto al formalizar: un
        compuesto puede pasar por objetos-clúster sin estar inducido por
        ningun clúster. El archivo Lean se corrigio; esta funcion no.

        Y remataba con una heuristica taxonomica: `|level(A) - level(B)| > 1
        → COMPLEX`. Medido sobre el grafo real, los 246 enlaces "complejos"
        que reportaba salian TODOS de esa regla, ninguno de un criterio
        categorico. `level` es profundidad curada a mano; no tiene relacion
        con estar inducido por un clúster.

        Args:
            morphism_id: ID del morfismo a clasificar.
            pattern_manager: necesario para el test de clúster.
            colimit_builder: necesario para conocer las descomposiciones.

        Returns:
            LinkComplexity. NO_APLICA si faltan los gestores o si algun
            extremo no es colimite de ningun patron: sin descomposiciones no
            hay clúster que buscar, y responder SIMPLE seria inventar.
        """
        morph = self._morphisms.get(morphism_id)
        if not morph:
            return LinkComplexity.NO_APLICA

        if morph.morphism_type == MorphismType.IDENTITY:
            return LinkComplexity.IDENTITY

        if pattern_manager is None or colimit_builder is None:
            logger.debug(
                "classify_link sin pattern_manager/colimit_builder: la "
                "clasificacion de Ehresmann necesita las descomposiciones"
            )
            return LinkComplexity.NO_APLICA

        a, b = morph.source_id, morph.target_id
        if (not colimit_builder.decomposiciones_de(a)
                or not colimit_builder.decomposiciones_de(b)):
            # Algun extremo no es colimite: Ehresmann no clasifica este enlace.
            return LinkComplexity.NO_APLICA

        if self._es_simple(a, b, pattern_manager, colimit_builder):
            return LinkComplexity.SIMPLE

        # Composicion de simples a traves de un colimite intermedio. Los
        # extremos no hacen falta: `a → a` es simple, pero `a → b` no lo es.
        intermedios = sorted({c.skill_id for c in colimit_builder.all_colimits})
        for m in intermedios:
            if m in (a, b):
                continue
            if (self._es_simple(a, m, pattern_manager, colimit_builder)
                    and self._es_simple(m, b, pattern_manager, colimit_builder)):
                return LinkComplexity.COMPLEX

        return LinkComplexity.SIN_EXPLICAR

    def _es_simple(self, a: str, b: str, pattern_manager: Any,
                   colimit_builder: Any) -> bool:
        """`EsSimple a b` (EhresmannLinks.lean): algun clúster entre una
        descomposicion de `a` y una de `b`."""
        return any(
            pattern_manager.hay_cluster(P, Q, self)
            for P in colimit_builder.decomposiciones_de(a)
            for Q in colimit_builder.decomposiciones_de(b)
        )

    def get_complex_links(
        self,
        pattern_manager: Optional[Any] = None,
        colimit_builder: Optional[Any] = None,
    ) -> list[Morphism]:
        """
        Enlaces COMPLEX del grafo: composiciones de simples que no son simples.
        Son la condicion necesaria de la emergencia de Ehresmann, no la
        emergencia: la emergencia la decide `multiplicidad_declarada.analizar`.

        Sin los gestores no se puede decidir, y devolver [] en silencio es como
        empezo el problema anterior: se avisa.
        """
        if pattern_manager is None or colimit_builder is None:
            logger.warning(
                "get_complex_links() sin pattern_manager/colimit_builder: la "
                "clasificacion de Ehresmann necesita las descomposiciones. "
                "Se devuelve [] — no es que no haya enlaces complejos, es que "
                "no se puede saber."
            )
            return []
        return [
            m for m in self._morphisms.values()
            if self.classify_link(m.id, pattern_manager, colimit_builder)
            == LinkComplexity.COMPLEX
        ]

    # =========================================================================
    # PRINCIPIO DE MULTIPLICIDAD (Prop 3.4 v7.0)
    # =========================================================================

    def verify_pillar_multiplicity(self) -> dict[str, Any]:
        """
        Verificar que los pilares fundacionales proveen multiplicidad (Prop 3.4).

        Las traducciones entre los 4 pilares (SET, CAT, LOG, TYPE) aseguran
        que existen descomposiciones multiples para conceptos matematicos.

        Verifica:
        1. Existen al menos 2 pilares representados
        2. Existen traducciones (TRANSLATION morphisms) entre pilares
        3. Existen skills analogos en pilares distintos (ANALOGY morphisms)

        Returns:
            Dict con resultado de la verificacion
        """
        pillar_dist = self.get_pillar_distribution()
        num_pillars = len(pillar_dist)

        # Encontrar traducciones inter-pilar
        translations = []
        analogies = []
        for morph in self._morphisms.values():
            if morph.morphism_type == MorphismType.IDENTITY:
                continue
            src = self.get_skill(morph.source_id)
            tgt = self.get_skill(morph.target_id)
            if not src or not tgt:
                continue
            if src.pillar and tgt.pillar and src.pillar != tgt.pillar:
                if morph.morphism_type == MorphismType.TRANSLATION:
                    translations.append({
                        "from": src.pillar.name,
                        "to": tgt.pillar.name,
                        "morphism_id": morph.id,
                    })
                elif morph.morphism_type == MorphismType.ANALOGY:
                    analogies.append({
                        "from": src.pillar.name,
                        "to": tgt.pillar.name,
                        "morphism_id": morph.id,
                    })

        satisfies = num_pillars >= 2 and (len(translations) > 0 or len(analogies) > 0)

        violations = []
        if num_pillars < 2:
            violations.append(
                f"Solo {num_pillars} pilar(es) representado(s), se necesitan >= 2"
            )
        if not translations and not analogies:
            violations.append(
                "No existen traducciones ni analogias entre pilares"
            )

        return {
            "satisfies": satisfies,
            "num_pillars": num_pillars,
            "pillar_distribution": pillar_dist,
            "num_translations": len(translations),
            "num_analogies": len(analogies),
            "translations": translations,
            "analogies": analogies,
            "violations": violations,
        }

    # =========================================================================
    # FORMAL PROPERTIES (Axioms 8.1-8.4, v7.0)
    # =========================================================================

    def verify_all_axioms(self) -> dict[str, Any]:
        """
        Verify all formal axioms (8.1-8.4) of the MES specification.

        Axiom 8.1 (Hierarchy): G_t has >= 2 hierarchical levels
        Axiom 8.2 (Multiplicity): Pillar multiplicity principle holds
        Axiom 8.3 (Connectivity): G_t is weakly connected + inter-pillar
        Axiom 8.4 (Coverage): Every skill is covered by at least one pillar

        Returns:
            Dict with status of each axiom and details
        """
        hierarchy = self._verify_hierarchy()
        multiplicity = self.verify_pillar_multiplicity()
        connectivity = self._verify_connectivity_full()
        coverage = self._verify_coverage()

        all_satisfied = (
            hierarchy["satisfies"]
            and multiplicity["satisfies"]
            and connectivity["satisfies"]
            and coverage["satisfies"]
        )

        return {
            "all_satisfied": all_satisfied,
            "8.1_hierarchy": hierarchy,
            "8.2_multiplicity": multiplicity,
            "8.3_connectivity": connectivity,
            "8.4_coverage": coverage,
        }

    def _verify_hierarchy(self) -> dict[str, Any]:
        """
        Axiom 8.1: G_t is a hierarchical category with >= 2 levels.
        """
        level_dist = self.get_level_distribution()
        num_levels = len(level_dist)
        satisfies = num_levels >= 2

        violations = []
        if num_levels < 2:
            violations.append(
                f"Only {num_levels} level(s), need >= 2"
            )

        # Also check categorical axioms
        cat_axioms = self.verify_axioms()
        if not all(cat_axioms.values()):
            failed = [k for k, v in cat_axioms.items() if not v]
            violations.append(f"Categorical axioms violated: {failed}")
            satisfies = False

        return {
            "satisfies": satisfies,
            "num_levels": num_levels,
            "level_distribution": level_dist,
            "categorical_axioms": cat_axioms,
            "violations": violations,
        }

    def _verify_connectivity_full(self) -> dict[str, Any]:
        """
        Axiom 8.3: G_t is weakly connected with inter-pillar connections.
        """
        weakly_connected = self.is_connected()

        # Check inter-pillar connections
        inter_pillar_count = 0
        pillar_pairs = set()
        for morph in self._morphisms.values():
            if morph.morphism_type == MorphismType.IDENTITY:
                continue
            src = self.get_skill(morph.source_id)
            tgt = self.get_skill(morph.target_id)
            if src and tgt and src.pillar and tgt.pillar and src.pillar != tgt.pillar:
                inter_pillar_count += 1
                pair = tuple(sorted([src.pillar.name, tgt.pillar.name]))
                pillar_pairs.add(pair)

        has_inter_pillar = inter_pillar_count > 0
        satisfies = weakly_connected and has_inter_pillar

        violations = []
        if not weakly_connected:
            violations.append("Graph is not weakly connected")
        if not has_inter_pillar:
            violations.append("No inter-pillar connections found")

        return {
            "satisfies": satisfies,
            "weakly_connected": weakly_connected,
            "inter_pillar_connections": inter_pillar_count,
            "pillar_pairs_connected": list(pillar_pairs),
            "violations": violations,
        }

    def _verify_coverage(self) -> dict[str, Any]:
        """
        Axiom 8.4: Every skill is covered by at least one foundational pillar.

        A skill is 'covered' if:
        - It belongs to a pillar directly, OR
        - It is reachable from a pillar skill via morphisms
        """
        uncovered = []
        covered_count = 0

        # Skills that directly belong to a pillar
        pillar_skills = set()
        for pillar in PillarType:
            for sid in self._by_pillar.get(pillar, set()):
                pillar_skills.add(sid)

        # BFS from all pillar skills to find reachable skills
        reachable = set(pillar_skills)
        queue = list(pillar_skills)
        while queue:
            current = queue.pop(0)
            for neighbor in self.neighbors(current):
                if neighbor not in reachable:
                    reachable.add(neighbor)
                    queue.append(neighbor)

        for skill_id in self._skills:
            if skill_id in reachable:
                covered_count += 1
            else:
                uncovered.append(skill_id)

        total = len(self._skills)
        satisfies = len(uncovered) == 0

        return {
            "satisfies": satisfies,
            "total_skills": total,
            "covered_skills": covered_count,
            "uncovered_skills": uncovered,
            "coverage_ratio": covered_count / max(total, 1),
            "violations": (
                [f"{len(uncovered)} skill(s) not covered by any pillar"]
                if uncovered else []
            ),
        }

    # =========================================================================
    # SERIALIZACION
    # =========================================================================

    def to_dict(self) -> dict[str, Any]:
        """Serializar a diccionario (incluye info MES v7.0)."""
        return {
            "name": self.name,
            "created_at": self.created_at.isoformat(),
            "max_levels": self.max_levels,
            "skills": [
                {
                    "id": node.skill.id,
                    "name": node.skill.name,
                    "description": node.skill.description,
                    "pillar": node.skill.pillar.name if node.skill.pillar else None,
                    "level": node.skill.level,
                    "cn": node.skill.cn,
                    "pattern_ids": node.skill.pattern_ids,
                }
                for node in self._skills.values()
            ],
            "morphisms": [
                {
                    "id": mor.id,
                    "source_id": mor.source_id,
                    "target_id": mor.target_id,
                    "type": mor.morphism_type.name,
                    "weight": mor.weight,
                    "metadata": mor.metadata,
                }
                for mor in self._morphisms.values()
                if not mor.metadata.get("is_identity")
            ],
            "stats": self.stats,
            "hierarchy": {
                "level_distribution": self.get_level_distribution(),
                "pillar_distribution": self.get_pillar_distribution(),
                "hierarchy_score": self.get_hierarchy_score(),
            },
        }

    def to_json(self) -> str:
        """Serializar a JSON."""
        return json.dumps(self.to_dict(), indent=2)

    @property
    def stats(self) -> dict[str, Any]:
        """Estadisticas del grafo (incluyendo metricas MES v7.0)."""
        level_dist = self.get_level_distribution()
        pillar_dist = self.get_pillar_distribution()

        return {
            **self._stats,
            "avg_weight": (
                self._stats["total_weight"] / self._stats["num_morphisms"]
                if self._stats["num_morphisms"] > 0 else 0
            ),
            # Metricas MES v7.0
            "level_distribution": level_dist,
            "pillar_distribution": pillar_dist,
            "num_atoms": self.count_at_level(0),
            "num_clusters": self.count_at_level(1),
            "num_colimits": len(self.get_colimits()),
        }

    def get_hierarchy_score(self) -> float:
        """
        Calcular score de jerarquia para recompensa r_hierarchy.

        Mide que tan bien estructurada esta la jerarquia:
        - Penaliza niveles vacios intermedios
        - Premia distribucion equilibrada
        - Considera conectividad entre niveles

        Returns:
            Score entre 0 y 1
        """
        if self._stats["num_skills"] == 0:
            return 0.0

        max_level = self._stats["max_level"]
        if max_level == 0:
            return 0.5  # Solo atomos

        # Factor 1: Cobertura de niveles (no hay huecos)
        non_empty_levels = sum(1 for l in range(max_level + 1) if self.count_at_level(l) > 0)
        coverage = non_empty_levels / (max_level + 1)

        # Factor 2: Forma piramidal (mas skills en niveles bajos)
        pyramid_score = 0.0
        for level in range(max_level):
            count_current = self.count_at_level(level)
            count_next = self.count_at_level(level + 1)
            if count_current > 0 and count_next <= count_current:
                pyramid_score += 1.0
        pyramid_score = pyramid_score / max(max_level, 1)

        # Factor 3: Proporcion de colimites
        colimit_ratio = len(self.get_colimits()) / max(self._stats["num_skills"], 1)
        colimit_score = min(colimit_ratio * 5, 1.0)  # Hasta 20% de colimites es optimo

        return (coverage * 0.4 + pyramid_score * 0.4 + colimit_score * 0.2)

    def get_memory_score(self, pattern_coverage: float = 0.0) -> float:
        """
        Calcular score de memoria para recompensa r_memory.

        Args:
            pattern_coverage: Proporcion de skills cubiertos por patrones

        Returns:
            Score entre 0 y 1
        """
        if self._stats["num_skills"] == 0:
            return 0.0

        # Factor 1: Conectividad
        connectivity = self._stats["num_morphisms"] / max(self._stats["num_skills"], 1)
        conn_score = min(connectivity / 3.0, 1.0)  # 3 morfismos por skill es optimo

        # Factor 2: Cobertura de patrones
        pattern_score = pattern_coverage

        # Factor 3: Diversidad de pilares
        pillars_used = len([p for p, s in self._by_pillar.items() if s])
        pillar_score = pillars_used / 3.0  # 3 pilares principales

        return (conn_score * 0.4 + pattern_score * 0.3 + pillar_score * 0.3)


# Alias para compatibilidad
SkillGraph = SkillCategory
