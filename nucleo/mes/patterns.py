"""
Patterns and Colimits - MES v7.0
================================

Gestion de patrones y colimites en la categoria de skills.

Seccion 2 del documento v7.0:
- Patron: Funtor P: I -> K desde categoria de indices (Def 2.1)
- Colimite: Objeto universal con co-cono (Def 2.2)
- Principio de Multiplicidad: Patrones homologos no conectados (Def 2.5)
- Complejificacion: Teorema 2.10
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional, TYPE_CHECKING
import uuid

from nucleo.types import (
    Pattern,
    Colimit,
    Skill,
    Morphism,
    MorphismType,
    PillarType,
)

if TYPE_CHECKING:
    from nucleo.graph.category import SkillCategory

logger = logging.getLogger(__name__)


class PatternManager:
    """
    Gestor de patrones en la categoria de skills.

    Un patron P: I -> K representa un sub-grafo de skills
    interconectados que actuan coherentemente.
    """

    def __init__(self):
        self._patterns: dict[str, Pattern] = {}
        self._by_component: dict[str, list[str]] = {}  # skill_id -> pattern_ids

    def create_pattern(
        self,
        component_ids: list[str],
        distinguished_links: list[str],
        metadata: Optional[dict[str, Any]] = None,
        graph: Optional[SkillCategory] = None,
    ) -> Pattern:
        """
        Crear un nuevo patron como funtor P: I -> K (Def 2.1 v7.0).

        Si se proporciona `graph`, construye los datos del funtor
        (categoria de indices I y mapeos P) a partir de los componentes
        y enlaces distinguidos. Sin graph, crea un patron sin datos
        de funtor (compatibilidad con codigo existente).

        Args:
            component_ids: IDs de skills componentes (objetos P_i)
            distinguished_links: IDs de morfismos distinguidos
            metadata: Metadatos opcionales
            graph: Grafo de skills (para construir datos de funtor)

        Returns:
            Patron creado con datos de funtor si graph fue proporcionado
        """
        # Build functor data if graph is provided
        index_objects: list[str] = []
        index_morphisms: dict[str, tuple[str, str]] = {}
        functor_map_objects: dict[str, str] = {}
        functor_map_morphisms: dict[str, str] = {}

        if graph:
            # Create index objects: one per component
            comp_id_to_idx: dict[str, str] = {}
            for i, comp_id in enumerate(component_ids):
                idx = str(i)
                index_objects.append(idx)
                functor_map_objects[idx] = comp_id
                comp_id_to_idx[comp_id] = idx

            # Create index morphisms from distinguished links
            for link_id in distinguished_links:
                morph = graph.get_morphism(link_id)
                if morph and morph.source_id in comp_id_to_idx and morph.target_id in comp_id_to_idx:
                    src_idx = comp_id_to_idx[morph.source_id]
                    tgt_idx = comp_id_to_idx[morph.target_id]
                    # El nombre lleva un contador porque DOS ENLACES
                    # PARALELOS son dos morfismos distintos del indice. Con la
                    # clave f"d_{src}_{tgt}" el segundo sobreescribia al
                    # primero y la categoria de indices quedaba delgada aunque
                    # el grafo no lo fuera — la ultima capa donde se perdia la
                    # multiplicidad.
                    #
                    # Importa porque la discrepancia entre "co-cono" y "cota
                    # superior" solo aparece con enlaces paralelos: con uno
                    # solo la familia queda determinada por propagacion y
                    # siempre existe (cf. delgado_cocono_automatico).
                    k = 0
                    idx_morph_name = f"d_{src_idx}_{tgt_idx}"
                    while idx_morph_name in index_morphisms:
                        k += 1
                        idx_morph_name = f"d_{src_idx}_{tgt_idx}_{k}"
                    index_morphisms[idx_morph_name] = (src_idx, tgt_idx)
                    functor_map_morphisms[idx_morph_name] = link_id

        pattern = Pattern(
            id=f"pat_{uuid.uuid4().hex[:8]}",
            component_ids=component_ids,
            distinguished_links=distinguished_links,
            metadata=metadata or {},
            index_objects=index_objects,
            index_morphisms=index_morphisms,
            functor_map_objects=functor_map_objects,
            functor_map_morphisms=functor_map_morphisms,
        )

        self._patterns[pattern.id] = pattern
        for comp_id in component_ids:
            if comp_id not in self._by_component:
                self._by_component[comp_id] = []
            self._by_component[comp_id].append(pattern.id)

        logger.debug(
            f"Creado patron {pattern.id} con {len(component_ids)} componentes"
            f"{' (diagrama)' if pattern.is_diagram else ''}"
        )
        return pattern

    def get_pattern(self, pattern_id: str) -> Optional[Pattern]:
        """Obtener patron por ID."""
        return self._patterns.get(pattern_id)

    def get_patterns_containing(self, skill_id: str) -> list[Pattern]:
        """Obtener patrones que contienen un skill."""
        pattern_ids = self._by_component.get(skill_id, [])
        return [self._patterns[pid] for pid in pattern_ids if pid in self._patterns]

    def find_homologous_patterns(
        self,
        pattern: Pattern,
        graph: SkillCategory,
        similarity_threshold: float = 0.7
    ) -> list[Pattern]:
        """
        Buscar patrones homologos (Def. 2.5 v7.0).

        Dos patrones son homologos si sus campos operativos son isomorfos,
        es decir, son funcionalmente equivalentes aunque tengan componentes
        distintos.

        Args:
            pattern: Patron de referencia
            graph: Grafo de skills
            similarity_threshold: Umbral de similitud

        Returns:
            Lista de patrones homologos
        """
        homologous = []

        for other_id, other in self._patterns.items():
            if other_id == pattern.id:
                continue

            # Verificar isomorfismo de campos operativos
            if self._are_homologous(pattern, other, graph, similarity_threshold):
                # Verificar que no esten conectados por cluster
                if not self._connected_by_cluster(pattern, other, graph):
                    homologous.append(other)
                    if pattern.id not in other.is_homologous_to:
                        other.is_homologous_to.append(pattern.id)
                    if other.id not in pattern.is_homologous_to:
                        pattern.is_homologous_to.append(other.id)

        return homologous

    def son_homologos(
        self,
        p1: Pattern,
        p2: Pattern,
        colimit_builder: "ColimitBuilder",
    ) -> bool:
        """
        Homologia de Ehresmann: dos patrones son homologos si tienen el MISMO
        COLIMITE, es decir, si son dos descomposiciones del mismo objeto.

        Respaldo formal: `Homologos` y `colimite_unico` en EhresmannLinks.lean.
        La unicidad del colimite en un orden parcial es lo que hace que esta
        definicion este bien puesta.

        Es la nocion que el Principio de Multiplicidad necesita, y la que
        `multiplicidad_necesaria_para_complejidad` usa para demostrar que sin
        MP todo compuesto de enlaces simples es simple.

        No confundir con `campos_operativos_isomorfos`, que compara la forma
        del campo operativo y no exige colimite comun.
        """
        if set(p1.component_ids) == set(p2.component_ids):
            return False          # el mismo patron no es homologo de si mismo
        c1 = colimit_builder.get_colimit_for_pattern(p1.id)
        c2 = colimit_builder.get_colimit_for_pattern(p2.id)
        if c1 is None or c2 is None:
            return False          # sin colimite no hay homologia que comprobar
        return bool(c1.skill_id) and c1.skill_id == c2.skill_id

    def campos_operativos_isomorfos(
        self,
        p1: Pattern,
        p2: Pattern,
        graph: SkillCategory,
        colimit_builder: Optional[ColimitBuilder] = None,
    ) -> bool:
        """
        Verificar si dos patrones son homologos (Def 2.5 v7.0).

        Dos patrones P, P' son homologos si sus campos operativos
        son isomorfos: los conjuntos de enlaces colectivos desde
        sus colimites hacia el resto del grafo tienen la misma
        estructura (biyeccion que preserva targets por nivel/tipo).

        Si no tienen colimites, usa heuristica estructural:
        mismo numero de componentes, misma topologia de enlaces,
        pilares distintos.

        Args:
            p1, p2: Patrones a comparar
            graph: Grafo de skills
            colimit_builder: Builder de colimites (para acceder a campos operativos)

        Returns:
            True si son homologos
        """
        # Deben tener componentes distintos
        if set(p1.component_ids) == set(p2.component_ids):
            return False

        # Deben tener misma estructura interna
        if len(p1.component_ids) != len(p2.component_ids):
            return False
        if len(p1.distinguished_links) != len(p2.distinguished_links):
            return False

        # Si tenemos colimites, comparar campos operativos
        if colimit_builder:
            col1 = colimit_builder.get_colimit_for_pattern(p1.id)
            col2 = colimit_builder.get_colimit_for_pattern(p2.id)

            if col1 and col2:
                return self._operational_fields_isomorphic(
                    col1, col2, graph
                )

        # Fallback: heuristica estructural
        pillars1 = self._get_pillar_signature(p1, graph)
        pillars2 = self._get_pillar_signature(p2, graph)

        # Misma estructura de enlaces + pilares distintos = homologos
        return pillars1 != pillars2

    def _operational_fields_isomorphic(
        self,
        col1: Colimit,
        col2: Colimit,
        graph: SkillCategory,
    ) -> bool:
        """
        Verificar si dos colimites tienen campos operativos isomorfos.

        El campo operativo de un colimite cP es el conjunto de morfismos
        salientes de cP que NO son parte del co-cono (enlaces colectivos).
        """
        of1 = self._get_operational_field(col1, graph)
        of2 = self._get_operational_field(col2, graph)

        if len(of1) != len(of2):
            return False

        if not of1 and not of2:
            # Sin campo operativo externo: comparar estructura interna
            return len(col1.cocone_morphisms) == len(col2.cocone_morphisms)

        # Comparar firmas de targets: (level, pillar, morphism_type)
        sig1 = sorted(of1)
        sig2 = sorted(of2)
        return sig1 == sig2

    def _get_operational_field(
        self,
        colimit: Colimit,
        graph: SkillCategory,
    ) -> list[tuple]:
        """
        Obtener campo operativo de un colimite.

        Returns:
            Lista de firmas (target_level, target_pillar_name, morph_type_name)
        """
        cocone_set = set(colimit.cocone_morphisms)
        field = []
        for morph in graph.outgoing_morphisms(colimit.skill_id):
            if morph.id in cocone_set:
                continue
            if morph.morphism_type == MorphismType.IDENTITY:
                continue
            target = graph.get_skill(morph.target_id)
            if target:
                sig = (
                    target.level,
                    target.pillar.name if target.pillar else "None",
                    morph.morphism_type.name,
                )
                field.append(sig)
        return field

    # Keep the old name as alias for backward compatibility
    def _are_homologous(
        self,
        p1: Pattern,
        p2: Pattern,
        graph: SkillCategory,
        threshold: float
    ) -> bool:
        """Backward-compatible wrapper for campos_operativos_isomorfos."""
        return self.campos_operativos_isomorfos(p1, p2, graph)

    def _get_pillar_signature(self, pattern: Pattern, graph: SkillCategory) -> set:
        """Obtener firma de pilares de un patron."""
        pillars = set()
        for comp_id in pattern.component_ids:
            skill = graph.get_skill(comp_id)
            if skill and skill.pillar:
                pillars.add(skill.pillar)
        return pillars

    def verify_multiplicity_principle(
        self,
        graph: SkillCategory,
        colimit_builder: Optional[ColimitBuilder] = None,
    ) -> dict[str, Any]:
        """
        Verificar Principio de Multiplicidad (Axioma 8.2 v7.0).

        Deben existir patrones homologos P, P' con colim P = colim P'
        que NO estan conectados por un cluster.

        Esto asegura robustez del sistema: multiples descomposiciones
        para la misma funcionalidad.

        Args:
            graph: Grafo de skills
            colimit_builder: Builder de colimites

        Returns:
            Dict con {satisfies, homologous_pairs, violations}
        """
        result: dict[str, Any] = {
            "satisfies": False,
            "homologous_pairs": [],
            "disconnected_pairs": [],
            "violations": [],
        }

        patterns = list(self._patterns.values())
        if len(patterns) < 2:
            result["violations"].append(
                "Menos de 2 patrones: multiplicidad imposible"
            )
            return result

        # Homologia de EHRESMANN: mismo colimite. Antes se usaba
        # `campos_operativos_isomorfos`, que compara la FORMA del campo y no
        # exige colimite comun; sobre el grafo real daba 1683 pares "homologos"
        # de los cuales 0 compartian colimite, de modo que este verificador
        # reportaba `satisfies: True` sobre un sistema que no cumple MP.
        #
        # MP es la condicion NECESARIA de la complejidad
        # (multiplicidad_necesaria_para_complejidad, EhresmannLinks.lean), asi
        # que medirlo mal no es un detalle.
        if colimit_builder is None:
            result["violations"].append(
                "Sin colimit_builder no se puede comprobar la homologia de "
                "Ehresmann: hace falta saber el colimite de cada patron"
            )
            return result

        for i, p1 in enumerate(patterns):
            for p2 in patterns[i + 1:]:
                if self.son_homologos(p1, p2, colimit_builder):
                    result["homologous_pairs"].append((p1.id, p2.id))
                    if not self._connected_by_cluster(p1, p2, graph):
                        result["disconnected_pairs"].append((p1.id, p2.id))

        if result["disconnected_pairs"]:
            result["satisfies"] = True
        else:
            if not result["homologous_pairs"]:
                result["violations"].append(
                    "No se encontraron patrones homologos"
                )
            else:
                result["violations"].append(
                    "Todos los patrones homologos estan conectados por cluster"
                )

        return result

    def _connected_by_cluster(
        self,
        p1: Pattern,
        p2: Pattern,
        graph: SkillCategory
    ) -> bool:
        """
        Verificar si dos patrones estan conectados por un CLUSTER.

        Un cluster de P a Q exige que TODA componente de P tenga enlace a
        ALGUNA de Q: es un ∀∃, no un ∃∃. La version anterior devolvia True en
        cuanto UN par cualquiera de componentes estaba unido, con lo que
        declaraba conectado casi todo y el Principio de Multiplicidad no se
        cumplia nunca.

        Se usa alcanzabilidad por ORDER_MORPHISMS y no morfismos directos: un
        enlace en la categoria es un camino, no solo una arista. TRANSLATION
        queda fuera por la misma razon que en el resto del sistema.

        Contraparte formal: `EnPreorden.Conectados` en EhresmannLinks.lean.
        Se consideran conectados si hay cluster en CUALQUIERA de los dos
        sentidos.
        """
        ORD = type(graph).ORDER_MORPHISMS

        def _leq(a: str, b: str) -> bool:
            return a == b or b in graph.reachable_from(a, morphism_types=ORD)

        def _cluster(origen, destino) -> bool:
            return all(any(_leq(s, t) for t in destino) for s in origen)

        return (_cluster(p1.component_ids, p2.component_ids)
                or _cluster(p2.component_ids, p1.component_ids))

    def hay_cluster(
        self,
        origen: Pattern,
        destino: Pattern,
        graph: SkillCategory,
    ) -> bool:
        """
        Clúster DIRIGIDO de `origen` a `destino`: toda componente del origen
        tiene enlace a alguna del destino (∀∃).

        `_connected_by_cluster` responde la version simetrica —hay clúster en
        alguno de los dos sentidos—, que es lo que necesita el Principio de
        Multiplicidad. Para `EsSimple` (EhresmannLinks.lean) hace falta el
        sentido concreto: `f : cP → cQ` es simple si hay clúster `P → Q`.

        Contraparte formal: `EnPreorden.Conectados`.
        """
        ORD = type(graph).ORDER_MORPHISMS

        def _leq(a: str, b: str) -> bool:
            return a == b or b in graph.reachable_from(a, morphism_types=ORD)

        return all(
            any(_leq(s, t) for t in destino.component_ids)
            for s in origen.component_ids
        )

    def detect_pattern_in_graph(
        self,
        graph: SkillCategory,
        min_size: int = 2,
        max_size: int = 5
    ) -> list[Pattern]:
        """
        Detectar patrones potenciales en el grafo.

        Busca subgrafos fuertemente conectados que podrian
        formar patrones para colimites. Construye datos de funtor
        completos para cada patron detectado.

        Args:
            graph: Grafo de skills
            min_size: Tamano minimo del patron
            max_size: Tamano maximo del patron

        Returns:
            Lista de patrones detectados (con datos de funtor)
        """
        detected = []

        # Estrategia simple: buscar clusters de skills conectados
        visited = set()
        for skill_id in graph.skill_ids:
            if skill_id in visited:
                continue

            # BFS para encontrar componente conectado
            component = []
            queue = [skill_id]
            while queue and len(component) < max_size:
                current = queue.pop(0)
                if current in visited:
                    continue
                visited.add(current)
                component.append(current)

                # Agregar vecinos
                for neighbor in graph.get_neighbors(current):
                    if neighbor not in visited:
                        queue.append(neighbor)

            # Verificar si forma patron valido
            if min_size <= len(component) <= max_size:
                # Obtener enlaces distinguidos
                links = []
                for i, c1 in enumerate(component):
                    for c2 in component[i+1:]:
                        morph = graph.get_morphism_between(c1, c2)
                        if morph:
                            links.append(morph.id)
                        else:
                            morph = graph.get_morphism_between(c2, c1)
                            if morph:
                                links.append(morph.id)

                if links:  # Al menos un enlace
                    pattern = self.create_pattern(
                        component, links, graph=graph
                    )
                    detected.append(pattern)

        return detected

    @property
    def all_patterns(self) -> list[Pattern]:
        """Todos los patrones registrados."""
        return list(self._patterns.values())

    @property
    def stats(self) -> dict[str, Any]:
        """Estadisticas de patrones."""
        sizes = [len(p.component_ids) for p in self._patterns.values()]
        diagrams = sum(1 for p in self._patterns.values() if p.is_diagram)
        return {
            "num_patterns": len(self._patterns),
            "num_diagrams": diagrams,
            "avg_pattern_size": sum(sizes) / max(len(sizes), 1),
            "max_pattern_size": max(sizes) if sizes else 0,
        }


class ColimitBuilder:
    """
    Constructor de nodos de integración — análogos a colímites en la subcategoría finita.

    PRECISIÓN MATEMÁTICA IMPORTANTE:
    Lo que este builder construye es un nodo I con morfismos desde cada componente
    del patrón P, tal que I satisface la propiedad universal del colímite dentro
    de la SUBCATEGORÍA FINITA de skills actualmente conocidos.

    Claim correcto: "I es colímite de P en la subcategoría finita G_n"
    Claim incorrecto (no afirmado aquí): "I es colímite en la categoría libre infinita"

    La verificación es DECIDIBLE porque G_n es finito: el cuantificador universal
    ∀X. ∀co-cono sobre X. ∃!h: I→X se verifica exhaustivamente sobre los n skills.

    Para verificación formal (no sólo estructural) está `verificar_con_lean`,
    que genera el mismo enunciado en Lean y deja que lo cierre el kernel con
    `decide`. Se pide con `build_colimit(..., con_lean=True)` porque cuesta
    un compilado; el veredicto queda en `Colimit.lean_verified`, donde None
    significa «no se sabe» y no «no cumple».

    Implementa:
    - Construcción de co-cono con verificación estructural
    - Propiedad universal sobre todos los co-conos conocidos (subcategoría finita)
    - Complexificación: añadir nodo de integración preservando coherencia
    """

    def __init__(self, pattern_manager: PatternManager):
        self._pattern_manager = pattern_manager
        self._colimits: dict[str, Colimit] = {}
        self._pattern_to_colimit: dict[str, str] = {}

    # =========================================================================
    # VERIFICACION DE CO-CONO (Def 2.2a)
    # =========================================================================

    def verify_cocone(
        self,
        pattern: Pattern,
        cocone_skill_id: str,
        cocone_map: dict[str, str],
        graph: SkillCategory,
    ) -> bool:
        """
        Verificar condicion de co-cono (Def 2.2a v7.0).

        Para todo morfismo d: i -> j en I, se cumple:
            c_j . P(d) = c_i
        donde c_i es el morfismo del co-cono desde P(i) al colimite.

        Cuando la igualdad de morfismos no es decidible (categoria libre),
        verificamos compatibilidad estructural: las composiciones deben
        tener el mismo source y target.

        Args:
            pattern: Patron (debe tener datos de funtor)
            cocone_skill_id: ID del skill colimite
            cocone_map: Mapeo component_id -> cocone_morphism_id
            graph: Grafo de skills

        Returns:
            True si el co-cono es valido
        """
        # Verificacion estructural basica: todo componente tiene cocone
        for comp_id in pattern.component_ids:
            if comp_id not in cocone_map:
                logger.warning(f"Componente {comp_id} sin morfismo de co-cono")
                return False
            morph = graph.get_morphism(cocone_map[comp_id])
            if not morph:
                logger.warning(f"Morfismo de co-cono {cocone_map[comp_id]} no encontrado")
                return False
            if morph.source_id != comp_id or morph.target_id != cocone_skill_id:
                logger.warning(
                    f"Co-cono {morph.id}: esperado {comp_id} -> {cocone_skill_id}, "
                    f"encontrado {morph.source_id} -> {morph.target_id}"
                )
                return False

        # Si no hay datos de funtor, solo verificacion estructural
        if not pattern.is_diagram:
            return True

        # Verificacion de conmutatividad del co-cono
        for d_name, (src_idx, tgt_idx) in pattern.index_morphisms.items():
            # P(d): morfismo en K de P(src_idx) a P(tgt_idx)
            pd_id = pattern.functor_map_morphisms.get(d_name)
            if not pd_id:
                logger.warning(f"Morfismo de funtor {d_name} no encontrado")
                return False
            pd = graph.get_morphism(pd_id)
            if not pd:
                logger.warning(f"Morfismo {pd_id} no existe en el grafo")
                return False

            # Componentes
            src_comp_id = pattern.functor_map_objects.get(src_idx)
            tgt_comp_id = pattern.functor_map_objects.get(tgt_idx)

            # Co-cono de source y target
            c_src_id = cocone_map.get(src_comp_id)
            c_tgt_id = cocone_map.get(tgt_comp_id)
            if not c_src_id or not c_tgt_id:
                return False

            c_src = graph.get_morphism(c_src_id)
            c_tgt = graph.get_morphism(c_tgt_id)
            if not c_src or not c_tgt:
                return False

            # Verificar composabilidad: c_tgt . P(d) requiere target(P(d)) = source(c_tgt)
            if pd.target_id != c_tgt.source_id:
                logger.warning(
                    f"Co-cono no composable: P(d).target={pd.target_id} "
                    f"!= c_tgt.source={c_tgt.source_id}"
                )
                return False

            # Verificar: c_tgt . P(d) tiene source = P(src_idx) = c_src.source
            if pd.source_id != c_src.source_id:
                logger.warning(
                    f"Co-cono no conmuta: P(d).source={pd.source_id} "
                    f"!= c_src.source={c_src.source_id}"
                )
                return False

            # Verificar: c_tgt . P(d) tiene target = colimit = c_src.target
            if c_tgt.target_id != c_src.target_id:
                logger.warning(
                    f"Co-cono no conmuta: c_tgt.target={c_tgt.target_id} "
                    f"!= c_src.target={c_src.target_id}"
                )
                return False

        return True

    # =========================================================================
    # IS_JOIN — verificación directa en el preorden inducido (Lean-aligned)
    # =========================================================================

    def decomposiciones_de(self, skill_id: str) -> list[Pattern]:
        """
        Patrones cuyo colimite registrado es `skill_id`.

        Que haya mas de uno es exactamente el Principio de Multiplicidad
        (`Descomposicion` en EhresmannLinks.lean). Lista vacia significa que el
        objeto no es colimite de nada: no tiene descomposiciones entre las que
        buscar un clúster, y `classify_link` devuelve NO_APLICA.
        """
        out: list[Pattern] = []
        for col in self.all_colimits:
            if col.skill_id != skill_id or not col.pattern_id:
                continue
            pat = self._pattern_manager.get_pattern(col.pattern_id)
            if pat is not None:
                out.append(pat)
        return out

    def is_join(
        self,
        apex_id: str,
        component_ids: list[str],
        graph: SkillCategory,
    ) -> dict[str, Any]:
        """
        Verificar que apex_id es el JOIN (ínfimo superior) de component_ids
        en el preorden inducido por el grafo de skills.

        FUNDAMENTO MATEMÁTICO (probado en JoinColimit.lean):
        En una categoría thin (preorden), join = colímite.
        El preorden del sistema: s ≤ t  iff  existe ruta de s a t en el grafo.

        Condiciones verificadas:
          1. COTA SUPERIOR: ∀ c ∈ components, c ≤ apex  (apex es co-cono)
          2. MINIMALIDAD: ∀ x ∈ G_n, (∀ c ≤ x) → apex ≤ x  (apex es la menor)

        La condición 2 es lo que convierte una cota superior en colímite.
        verify_universal_property() verifica esto; is_join() lo expresa directamente
        en términos del preorden sin pasar por morfismos explícitos.

        Returns:
            {
              "is_join": bool,
              "upper_bound": bool,      # condición 1
              "minimal": bool,          # condición 2
              "failed_minimality": list[str],  # skills x que violan minimalidad
              "n_skills": int,          # tamaño de G_n (universo de verificación)
            }
        """
        result: dict[str, Any] = {
            "is_join": False,
            "upper_bound": False,
            "minimal": False,
            "failed_minimality": [],
            "n_skills": len(graph.skills),
        }

        # El preorden se genera SOLO con los morfismos de orden (jerarquia
        # teoria ⊃ subteoria). Si se siguiera TRANSLATION, las skills-tactica
        # —sumideros del pilar TYPE— saldrian certificadas como colimites de
        # dominios matematicos arbitrarios. Ver SkillCategory.ORDER_MORPHISMS.
        _ORD = type(graph).ORDER_MORPHISMS

        # Condición 1: apex es cota superior (upper bound)
        for c_id in component_ids:
            if not graph.is_preorder_leq(c_id, apex_id, _ORD):
                result["is_join"] = False
                return result
        result["upper_bound"] = True

        # Condición 2: minimalidad — para cada x ∈ G_n que sea cota superior,
        # debe existir ruta apex → x  (apex es el mínimo entre todas las cotas).
        minimal = True
        failed: list[str] = []
        for x_id in graph.skill_ids:
            if x_id == apex_id:
                continue
            # ¿Es x cota superior de todos los componentes?
            x_is_upper_bound = all(
                graph.is_preorder_leq(c_id, x_id, _ORD) for c_id in component_ids
            )
            if x_is_upper_bound:
                # Debe existir morfismo apex → x (apex ≤ x en el preorden)
                if not graph.is_preorder_leq(apex_id, x_id, _ORD):
                    minimal = False
                    failed.append(x_id)

        result["minimal"] = minimal
        result["failed_minimality"] = failed
        result["is_join"] = minimal  # upper_bound ya se verificó arriba

        if not minimal:
            n_failed = len(failed)
            logger.debug(
                f"is_join falla: {apex_id} es cota superior pero NO minimal. "
                f"{n_failed} skill(s) son cotas superiores menores: {failed[:5]}"
            )
        else:
            logger.debug(
                f"is_join OK: {apex_id} es join de {component_ids} "
                f"en G_{result['n_skills']} (preorden de skills)"
            )

        return result

    # =========================================================================
    # PROPIEDAD UNIVERSAL (Def 2.2b)
    # =========================================================================

    def verify_universal_property(
        self,
        pattern: Pattern,
        cocone_skill_id: str,
        cocone_map: dict[str, str],
        graph: SkillCategory,
    ) -> bool:
        """
        Verificar propiedad universal del colímite en la subcategoría finita.

        PRECISIÓN MATEMÁTICA:
        Verifica: ∀ X ∈ obj(G_n). si X es co-cono sobre P → ∃ h: cocone_skill_id → X.
        El cuantificador ∀ recorre TODOS los nodos actualmente en graph (finito),
        no todos los objetos posibles de una categoría infinita.

        Esto es CORRECTO y COMPLETO dentro de G_n. El claim que se puede hacer es:
          "cocone_skill_id es colímite de P en la subcategoría finita G_n con n={len(graph.skills)} skills"

        Las componentes mismas son candidatas: si las demás llegan a una, es
        co-cono por la identidad, y el ápice tiene que llegar a ella (desde el
        11-12-2026; ver `_find_compatible_targets`).

        Para verificación formal con Lean, usar:
          from nucleo.graph.lean_proof_generator import verify_colimit_in_lean

        Args:
            pattern: Patrón con datos de funtor
            cocone_skill_id: ID del skill candidato a colímite (nodo de integración)
            cocone_map: Mapeo component_id -> cocone_morphism_id
            graph: Subcategoría finita de skills (universo de verificación)

        Returns:
            True si la propiedad universal se satisface en G_n
        """
        # Encontrar todos los B candidatos: skills que reciben morfismos
        # de TODOS los componentes del patron
        candidate_targets = self._find_compatible_targets(
            pattern, cocone_skill_id, graph
        )

        if not candidate_targets:
            # Sin candidatos: propiedad universal vacuamente verdadera
            return True

        for b_id, g_morphisms in candidate_targets.items():
            # Verificar compatibilidad de la familia si hay datos de funtor
            if pattern.is_diagram:
                if not self._is_compatible_family(pattern, g_morphisms, graph):
                    continue  # Familia no compatible, no aplica

            # Verificar: existe h ÚNICO h: cP -> B  (∃!h es la condición de colímite)
            all_h = graph.hom(cocone_skill_id, b_id)
            # Filtrar morfismos identidad — no cuentan como morfismos mediadores
            all_h = [m for m in all_h if m.morphism_type != MorphismType.IDENTITY]
            if len(all_h) == 0:
                logger.warning(
                    f"Propiedad universal falla: no existe h: {cocone_skill_id} -> {b_id}"
                )
                return False
            if len(all_h) > 1:
                logger.warning(
                    f"Propiedad universal falla: h no es único "
                    f"({len(all_h)} morfismos {cocone_skill_id} -> {b_id}); "
                    f"un colímite requiere ∃!h, no solo ∃h"
                )
                return False
            h = all_h[0]

            # Verificar: h . c_i tiene misma estructura que g_i para todo i
            for comp_id in pattern.component_ids:
                c_i = graph.get_morphism(cocone_map.get(comp_id, ""))
                g_i = g_morphisms.get(comp_id)
                if not c_i or not g_i:
                    continue

                # h . c_i debe tener: source=comp_id, target=b_id
                # c_i: comp_id -> cocone_skill_id
                # h: cocone_skill_id -> b_id
                # h . c_i: comp_id -> b_id (misma estructura que g_i)
                if c_i.target_id != h.source_id:
                    return False
                if c_i.source_id != g_i.source_id:
                    return False
                if h.target_id != g_i.target_id:
                    return False

        return True

    def verificar_con_lean(
        self,
        pattern: Pattern,
        cocone_skill_id: str,
        graph: SkillCategory,
        timeout: int = 120,
    ) -> dict:
        """Le pide al KERNEL de Lean la misma propiedad que acaba de mirar Python.

        POR QUE EXISTE. `verify_universal_property` recorre el grafo en
        Python y devuelve un bool. Esta funcion genera el mismo enunciado en
        Lean —finito y decidible, sin `import Mathlib`— y deja que lo cierre
        `decide`, que lo comprueba el kernel. La diferencia entre las dos no
        es de rigor formal sino de QUIEN lo comprueba: la primera se cree a
        si misma, la segunda no.

        SIRVE SOBRE TODO PARA VERLAS DISCREPAR. Si Python dice que si y Lean
        refuta, una de las dos implementaciones esta mal, y el aviso sale en
        el log en vez de quedarse en un colimite afirmado de mas.

        HUBO UN CASO EN QUE DISCREPABAN, hasta el 11-12-2026: cuando una
        componente domina a las demas (a->b en {a, b}). Lean cuenta la
        identidad en el co-cono y refuta el apice nuevo, porque el supremo es
        b; Python no la contaba —`reachable_from` excluye a la propia
        componente— y aceptaba. Acertaba Lean, y Python ya hace lo mismo:
        `_find_compatible_targets` cuenta la identidad, y `build_colimit`
        devuelve la componente dominante en vez de crear un apice encima.

        CUESTA UN COMPILADO, entre 1 y 15 segundos segun el caso, asi que no
        corre sola: hay que pedirla con `build_colimit(..., con_lean=True)`.
        Refutar es barato —`decide` para en el primer contraejemplo— y
        confirmar es caro, porque obliga a reducir la conjuncion entera.

        Returns:
            El dict de `verify_colimit_in_lean`: `verified` es True, False o
            None, y los tres significan cosas distintas. None es "no se
            sabe" —sin Lean, o Lean no termino— y NO es "no cumple".
        """
        from nucleo.graph.lean_proof_generator import verify_colimit_in_lean

        # EL ENUNCIADO ES SOBRE EL ORDEN DELGADO, NO SOBRE LAS ARISTAS. Aquí se
        # pasaban las aristas directas de TODOS los tipos, y el enunciado de
        # Lean mira morfismos directos: una pata que es un CAMINO no contaba
        # —un colímite correcto salía refutado— y una cota superior a la que
        # solo se llega por un camino nunca se le preguntaba al kernel —uno
        # incorrecto salía confirmado—. Python decide sobre la alcanzabilidad
        # por ORDER_MORPHISMS (`_leq` de arriba), así que eso es lo que viaja:
        # el cierre desde el diagrama y el ápice, que es todo lo que el
        # enunciado consulta. Visto el 02-10-2026 en `forma_sobre_verdad`:
        # Python decía colímite y el kernel lo refutaba.
        ORD = type(graph).ORDER_MORPHISMS
        fuentes = set(pattern.component_ids) | {cocone_skill_id}
        morfismos = sorted({(s, t) for s in fuentes
                            for t in graph.reachable_from(s, morphism_types=ORD)
                            if t != s})
        return verify_colimit_in_lean(
            diagram_ids=list(pattern.component_ids),
            apex_id=cocone_skill_id,
            all_skill_ids=[sk.id for sk in graph.skills],
            morphisms=morfismos,
            timeout=timeout,
        )

    def _find_compatible_targets(
        self,
        pattern: Pattern,
        cocone_skill_id: str,
        graph: SkillCategory,
    ) -> dict[str, dict[str, Morphism]]:
        """
        Encontrar objetos B que reciben morfismos de todos los componentes.

        Returns:
            Dict {b_id: {comp_id: morphism}} para cada B candidato
        """
        # Para cada componente, obtener targets alcanzables por CUALQUIER RUTA
        # (no solo aristas directas). En la categoría libre, un co-cono sobre X
        # existe si hay ALGÚN morfismo (ruta) de cada componente a X.
        # Usamos reachable_from() en lugar de outgoing_morphisms() para capturar
        # todos los objetos donde existe un morfismo mediador en la cat. libre.
        #
        # La componente MISMA cuenta: la identidad id_c es un morfismo de c a
        # c, así que si las demás llegan a c, c es co-cono de su propio
        # patrón. Así lo cuentan ColimitVerifier.lean (`i == j || ...`) e
        # is_join (is_preorder_leq con a == b). `reachable_from` excluye al
        # origen, y hasta el 11-12-2026 eso hacía aceptar sobre {a -> b} un
        # ápice nuevo que no es el supremo —lo es b— y que el kernel refutaba.
        targets_per_component: list[set[str]] = []
        for comp_id in pattern.component_ids:
            reachable = graph.reachable_from(comp_id) | {comp_id}
            reachable.discard(cocone_skill_id)  # excluir el propio colímite candidato
            targets_per_component.append(reachable)

        if not targets_per_component:
            return {}

        # Intersección: B debe ser alcanzable desde TODOS los componentes
        common_targets = targets_per_component[0].copy()
        for reachable in targets_per_component[1:]:
            common_targets &= reachable

        # Reconstruir dict con el morfismo DIRECTO más cercano para cada comp->B
        # (para compatibilidad con _is_compatible_family que espera Morphism objects)
        result: dict[str, dict[str, Morphism]] = {}
        for b_id in common_targets:
            family: dict[str, Morphism] = {}
            for comp_id in pattern.component_ids:
                # Buscar morfismo directo comp→b (si existe); si no, marcar None
                direct = graph.get_morphism_between(comp_id, b_id)
                if direct:
                    family[comp_id] = direct
                # Si no hay morfismo directo la ruta es multi-salto; la propiedad
                # universal se verifica a nivel de existencia de h: apex→B (ya hecho arriba)
            result[b_id] = family

        return result

    @staticmethod
    def _componente_dominante(
        pattern: Pattern,
        graph: SkillCategory,
    ) -> Optional[str]:
        """La componente a la que llegan todas las demás, o None si no la hay.

        Si existe, es el colímite del patrón: es cota superior —las demás
        llegan a ella y ella a sí misma por la identidad— y está por debajo de
        cualquier otra cota, porque una cota recibe de todas las componentes y
        ella es una. En un orden es el supremo, y el patrón ya lo tiene.

        La alcanzabilidad es la de `_find_compatible_targets`, la misma
        relación: si fueran distintas, `_build_universal_morphisms` podría
        poner h: ápice -> d sobre un d dominante y cerrar el ciclo d -> ápice
        -> d.
        """
        comps = list(pattern.component_ids)
        for d in comps:
            if all(c == d or d in graph.reachable_from(c) for c in comps):
                return d
        return None

    def _is_compatible_family(
        self,
        pattern: Pattern,
        g_morphisms: dict[str, Morphism],
        graph: SkillCategory,
    ) -> bool:
        """
        Verificar que una familia (g_i: P_i -> B) es compatible con el diagrama.

        Compatible significa: para todo d: i -> j en I, g_j . P(d) = g_i
        (verificado estructuralmente).
        """
        for d_name, (src_idx, tgt_idx) in pattern.index_morphisms.items():
            pd_id = pattern.functor_map_morphisms.get(d_name)
            if not pd_id:
                continue
            pd = graph.get_morphism(pd_id)
            if not pd:
                continue

            src_comp = pattern.functor_map_objects.get(src_idx)
            tgt_comp = pattern.functor_map_objects.get(tgt_idx)
            g_src = g_morphisms.get(src_comp)
            g_tgt = g_morphisms.get(tgt_comp)

            if not g_src or not g_tgt:
                return False

            # g_tgt . P(d) debe tener misma estructura que g_src
            # P(d): P(src) -> P(tgt), g_tgt: P(tgt) -> B
            # g_tgt . P(d): P(src) -> B = g_src
            if pd.target_id != g_tgt.source_id:
                return False
            if pd.source_id != g_src.source_id:
                return False
            if g_tgt.target_id != g_src.target_id:
                return False

        return True

    # =========================================================================
    # CONSTRUCCION DE COLIMITE
    # =========================================================================

    def build_colimit(
        self,
        pattern: Pattern,
        graph: SkillCategory,
        name: Optional[str] = None,
        verify: bool = True,
        con_lean: bool = False,
    ) -> tuple[Skill, Colimit]:
        """
        Construir colimite de un patron (Complejificacion simple, Def 2.2).

        Si una componente recibe de todas las demas, el patron YA tiene
        colimite —esa componente— y no se crea nada: se devuelve sin
        registrarlo, como TrivialColimit en complexity.py. Un nodo nuevo
        encima recibiria de ella y le mandaria el mediador, y el ciclo
        romperia la antisimetria del orden.

        Si no, crea:
        1. Un nuevo skill s_new = colim P
        2. Un co-cono (c_i: P_i -> s_new) verificado
        3. Morfismos universales h: s_new -> B para familias compatibles
        4. Verificacion de propiedad universal

        Args:
            pattern: Patron a ligar
            graph: Grafo de skills
            name: Nombre opcional para el colimite
            verify: Si True, verifica co-cono y propiedad universal

        Returns:
            Tupla (skill colimite, objeto colimite)

        Raises:
            ValueError: Si la verificacion falla y verify=True
        """
        # Verificar que el patron no tenga colimite ya
        if pattern.id in self._pattern_to_colimit:
            existing = self._colimits[self._pattern_to_colimit[pattern.id]]
            existing_skill = graph.get_skill(existing.skill_id)
            return existing_skill, existing

        # El patron ya tiene colimite en el grafo: la componente dominante.
        # Hasta el 11-12-2026 se creaba un apice encima, Python lo aceptaba
        # y el kernel de Lean lo refutaba (el supremo es la componente).
        #
        # Se devuelve y NO se registra, como TrivialColimit en complexity.py:
        # `AciclicoMulti` exige cada componente ESTRICTAMENTE menor que su
        # colimite, y aqui una de ellas lo es (`join_propio_rompe_aciclicidad`,
        # ComplexityOrder.lean). Las patas son las aristas directas c -> d;
        # "" si la pata es un camino, y la de d, su identidad, no se lista.
        dominante = self._componente_dominante(pattern, graph)
        if dominante is not None:
            cocone_map: dict[str, str] = {}
            for comp_id in pattern.component_ids:
                directo = (graph.get_morphism_between(comp_id, dominante)
                           if comp_id != dominante else None)
                cocone_map[comp_id] = directo.id if directo else ""
            colimit = Colimit(
                pattern_id=pattern.id,
                skill_id=dominante,
                cocone_morphisms=[m for m in cocone_map.values() if m],
                cocone_map=cocone_map,
                cocone_verified=True,
                universal_property_verified=True,
            )
            if con_lean:
                r = self.verificar_con_lean(pattern, dominante, graph)
                colimit.lean_verified = r.get("verified")
                colimit.lean_claim = r.get("claim", "")
            logger.info(
                f"El patron {pattern.id} ya tiene colimite: su componente "
                f"{dominante}, a la que llegan las demas. No se crea nodo "
                f"ni se registra.")
            return graph.get_skill(dominante), colimit

        # Determinar nivel taxonomico y orden de complejidad del colimite.
        #
        # Son dos cuentas distintas sobre las mismas componentes:
        #   level = 1 + max(level de componentes)  -> estimacion taxonomica
        #   cn    = 1 + max(cn de componentes)     -> orden constructivo real
        #
        # cn es la formula de ComplexityOrder.lean (cn_strict_increase). Antes
        # se calculaba con los `level`, mezclando taxonomia curada dentro de un
        # conteo constructivo: un join de dos sub-ramas L3 nacia con 4, que no
        # es ni su profundidad taxonomica ni su orden de construccion.
        max_component_level = 0
        max_component_cn = 0
        component_pillars = set()
        for comp_id in pattern.component_ids:
            skill = graph.get_skill(comp_id)
            if skill:
                max_component_level = max(max_component_level, skill.level)
                max_component_cn = max(max_component_cn, skill.cn)
                if skill.pillar:
                    component_pillars.add(skill.pillar)

        colimit_level = max_component_level + 1
        colimit_cn = max_component_cn + 1

        # Determinar pilar del colimite
        # Si todos los componentes son del mismo pilar, heredar
        # Si son de pilares diferentes, es None (meta-skill)
        colimit_pillar = None
        if len(component_pillars) == 1:
            colimit_pillar = list(component_pillars)[0]

        # Crear skill colimite.
        #
        # El nombre se deriva de lo que el colimite INTEGRA, no de un hash.
        # Un "colim_pat_edfa0746" es ilegible y, sobre todo, no puede
        # inyectarse en el prompt del LLM con ningun sentido. El colimite es
        # el skill compuesto que integra la funcionalidad colectiva del patron
        # (Seccion 2.1), asi que su nombre debe decir que integra.
        if not name:
            partes = [
                (graph.get_skill(cid).name if graph.get_skill(cid) else cid)
                for cid in pattern.component_ids[:3]
            ]
            resto = len(pattern.component_ids) - len(partes)
            name = " + ".join(partes) + (f" (+{resto})" if resto > 0 else "")
        colimit_name = name
        colimit_skill = Skill(
            id=f"skill_{uuid.uuid4().hex[:8]}",
            name=colimit_name,
            description=(
                "Concepto compuesto: integra "
                + ", ".join(pattern.component_ids)
            ),
            pillar=colimit_pillar,
            level=colimit_level,
            cn=colimit_cn,
            pattern_ids=pattern.component_ids.copy(),
            metadata={
                "pattern_id": pattern.id,
                "compuesto": True,
                "components": list(pattern.component_ids),
            },
        )

        # Agregar skill al grafo
        graph.add_skill(colimit_skill)

        # Crear morfismos del co-cono y cocone_map
        cocone_morphisms = []
        cocone_map: dict[str, str] = {}
        for comp_id in pattern.component_ids:
            morph = graph.add_morphism(
                source_id=comp_id,
                target_id=colimit_skill.id,
                morphism_type=MorphismType.SPECIALIZATION,
                metadata={"is_cocone": True, "pattern_id": pattern.id}
            )
            cocone_morphisms.append(morph.id)
            cocone_map[comp_id] = morph.id

        # Verificar co-cono
        cocone_ok = self.verify_cocone(
            pattern, colimit_skill.id, cocone_map, graph
        )
        if verify and not cocone_ok:
            # Rollback: remove the skill and morphisms
            graph.remove_skill(colimit_skill.id)
            raise ValueError(
                f"Verificacion de co-cono fallo para patron {pattern.id}"
            )

        # Construir morfismos universales (Def 2.2b)
        universal_morphisms = self._build_universal_morphisms(
            pattern, colimit_skill.id, cocone_map, graph
        )

        # Verificar propiedad universal
        up_ok = self.verify_universal_property(
            pattern, colimit_skill.id, cocone_map, graph
        )
        if verify and not up_ok:
            graph.remove_skill(colimit_skill.id)
            raise ValueError(
                f"Verificacion de propiedad universal fallo para patron {pattern.id}"
            )

        # Confirmacion formal, si se pide. Cuesta un compilado de Lean.
        lean_verdict, lean_claim = None, ""
        if con_lean:
            r = self.verificar_con_lean(pattern, colimit_skill.id, graph)
            lean_verdict, lean_claim = r.get("verified"), r.get("claim", "")
            if up_ok and lean_verdict is False:
                logger.error(
                    "DISCREPANCIA: Python acepta la propiedad universal de %s"
                    " y el kernel de Lean la REFUTA. Una de las dos"
                    " implementaciones esta mal, y el colimite queda"
                    " construido con el veredicto de Lean anotado. Salida: %s",
                    colimit_skill.id, (r.get("output") or "")[:300])
            elif lean_verdict is None:
                logger.warning(
                    "sin confirmacion formal de %s: Lean no estaba o no pudo"
                    " terminar. NO significa que la propiedad falle",
                    colimit_skill.id)

        # Crear objeto Colimit
        colimit = Colimit(
            pattern_id=pattern.id,
            skill_id=colimit_skill.id,
            cocone_morphisms=cocone_morphisms,
            cocone_map=cocone_map,
            universal_morphisms=universal_morphisms,
            cocone_verified=cocone_ok,
            universal_property_verified=up_ok,
            lean_verified=lean_verdict,
            lean_claim=lean_claim,
        )

        self._colimits[colimit.id] = colimit
        self._pattern_to_colimit[pattern.id] = colimit.id

        logger.info(
            f"Construido colimite {colimit_skill.name} (nivel {colimit_level}) "
            f"para patron de {len(pattern.component_ids)} componentes "
            f"[cocone={'OK' if cocone_ok else 'FAIL'}, "
            f"UP={'OK' if up_ok else 'FAIL'}]"
        )

        return colimit_skill, colimit

    def _build_universal_morphisms(
        self,
        pattern: Pattern,
        cocone_skill_id: str,
        cocone_map: dict[str, str],
        graph: SkillCategory,
    ) -> dict[str, str]:
        """
        Construir morfismos universales h: cP -> B para cada familia compatible.

        Para cada B en el grafo que reciba morfismos de todos los componentes
        del patron (formando una familia compatible), crea el unico
        morfismo mediador h: cP -> B tal que h . c_i = g_i.

        Returns:
            Dict {target_id: morphism_id} de morfismos universales creados
        """
        universal_morphisms: dict[str, str] = {}

        candidates = self._find_compatible_targets(
            pattern, cocone_skill_id, graph
        )

        for b_id, g_morphisms in candidates.items():
            # Verificar compatibilidad si hay datos de funtor
            if pattern.is_diagram:
                if not self._is_compatible_family(pattern, g_morphisms, graph):
                    continue

            # Verificar que no exista ya un morfismo cP -> B
            existing = graph.get_morphism_between(cocone_skill_id, b_id)
            if existing:
                universal_morphisms[b_id] = existing.id
                continue

            # Crear morfismo mediador h: cP -> B
            h = graph.add_morphism(
                source_id=cocone_skill_id,
                target_id=b_id,
                morphism_type=MorphismType.DEPENDENCY,
                metadata={
                    "is_universal": True,
                    "pattern_id": pattern.id,
                    "mediates_for": list(g_morphisms.keys()),
                }
            )
            if h:
                universal_morphisms[b_id] = h.id
                logger.debug(
                    f"Creado morfismo universal h: {cocone_skill_id} -> {b_id}"
                )

        return universal_morphisms

    # =========================================================================
    # CONSULTAS
    # =========================================================================

    def get_colimit_for_pattern(self, pattern_id: str) -> Optional[Colimit]:
        """Obtener colimite de un patron."""
        colimit_id = self._pattern_to_colimit.get(pattern_id)
        if colimit_id:
            return self._colimits.get(colimit_id)
        return None

    def has_colimit(self, pattern_id: str) -> bool:
        """Verificar si un patron tiene colimite."""
        return pattern_id in self._pattern_to_colimit

    def get_colimit(self, colimit_id: str) -> Optional[Colimit]:
        """Obtener colimite por ID."""
        return self._colimits.get(colimit_id)

    @property
    def all_colimits(self) -> list[Colimit]:
        """Todos los colimites registrados."""
        return list(self._colimits.values())

    # =========================================================================
    # REGISTER HELPERS (used by nucleo/graph/complexity.py)
    # =========================================================================

    def _register_existing_join(
        self,
        pattern: Pattern,
        join_id: str,
        graph: SkillCategory,
    ) -> Colimit:
        """
        Register an existing skill as the verified join of a pattern.

        Called by build_join_for_pattern when find_existing_join succeeds.
        Builds the cocone_map from existing graph morphisms (direct edges only;
        the universal property was confirmed by is_join()).
        """
        cocone_map: dict[str, str] = {}
        for comp_id in pattern.component_ids:
            morph = graph.get_morphism_between(comp_id, join_id)
            if morph:
                cocone_map[comp_id] = morph.id

        colimit = Colimit(
            pattern_id=pattern.id,
            skill_id=join_id,
            cocone_map=cocone_map,
            cocone_morphisms=list(cocone_map.values()),
            cocone_verified=True,
            universal_property_verified=True,
        )
        self._colimits[colimit.id] = colimit
        self._pattern_to_colimit[pattern.id] = colimit.id
        logger.debug(
            f"_register_existing_join: {join_id} as join of pattern {pattern.id}"
        )
        return colimit

    def _register_new_colimit(
        self,
        pattern: Pattern,
        join_id: str,
        cocone_map: dict[str, str],
        graph: SkillCategory,
    ) -> Colimit:
        """
        Register a newly created join skill as a colimit.

        Runs verify_cocone and verify_universal_property to set the
        verification flags. Called by build_join_for_pattern after the
        new skill and its cocone/universal morphisms are in the graph.
        """
        cocone_ok = self.verify_cocone(pattern, join_id, cocone_map, graph)
        up_ok = self.verify_universal_property(pattern, join_id, cocone_map, graph)

        colimit = Colimit(
            pattern_id=pattern.id,
            skill_id=join_id,
            cocone_map=cocone_map,
            cocone_morphisms=list(cocone_map.values()),
            cocone_verified=cocone_ok,
            universal_property_verified=up_ok,
        )
        self._colimits[colimit.id] = colimit
        self._pattern_to_colimit[pattern.id] = colimit.id
        logger.debug(
            f"_register_new_colimit: {join_id} for pattern {pattern.id} "
            f"(cocone={cocone_ok}, UP={up_ok})"
        )
        return colimit

    # =========================================================================
    # COMPLEJIFICACION (Thm 2.10)
    # =========================================================================

    def complexify(
        self,
        graph: SkillCategory,
        patterns_to_bind: list[Pattern],
        verify: bool = True,
    ) -> list[tuple[Skill, Colimit]]:
        """
        Complejificar el grafo ligando multiples patrones.

        Teorema 2.10: La complejificacion satisface propiedad universal
        y preserva el principio de multiplicidad.

        Args:
            graph: Grafo de skills
            patterns_to_bind: Patrones que deben adquirir colimite
            verify: Si True, verifica cada colimite

        Returns:
            Lista de (skill, colimit) creados. Un patron que ya tiene
            colimite —registrado, o una componente a la que llegan las
            demas— no adquiere otro y no aparece.
        """
        results = []

        for pattern in patterns_to_bind:
            if self.has_colimit(pattern.id):
                continue
            if self._componente_dominante(pattern, graph) is not None:
                continue
            skill, colimit = self.build_colimit(
                pattern, graph, verify=verify
            )
            results.append((skill, colimit))

        return results

    @property
    def stats(self) -> dict[str, Any]:
        """Estadisticas de colimites."""
        verified_cocone = sum(
            1 for c in self._colimits.values() if c.cocone_verified
        )
        verified_up = sum(
            1 for c in self._colimits.values() if c.universal_property_verified
        )
        return {
            "num_colimits": len(self._colimits),
            "patterns_with_colimit": len(self._pattern_to_colimit),
            "cocone_verified": verified_cocone,
            "universal_property_verified": verified_up,
        }
