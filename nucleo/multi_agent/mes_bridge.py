"""
MES Bridge — conexión entre los 14 agentes especializados y el sistema MES.
===========================================================================

Implementa la arquitectura MES completa para los agentes multi-categoría:

  Cada SpecializedAgent es un co-regulador L1 con:
  - ProceduralMemory propia (tácticas exitosas por categoría)
  - Conexión al PatternManager global (patrones compartidos)
  - Reporte al ColimitBuilder cuando convergen dos agentes en un problema

  Cuando dos o más agentes resuelven un mismo problema por rutas distintas,
  el ColimitBuilder construye el colímite del patrón de convergencia, que
  captura la solución más general — conforme al Teorema 2.10 del paper v7.0.

Flujo:
  query → agente_cat → Lean → éxito
                              ↓
                    MESBridge.record_success()
                              ↓
                    ProceduralMemory[cat].add_procedure()
                    PatternManager.update_or_create()
                              ↓
                    ¿Otro agente resolvió lo mismo?
                              ↓ sí
                    ColimitBuilder → colímite + registro de convergencia
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple

logger = logging.getLogger(__name__)


@dataclass
class AgentSolution:
    """Registro de una solución encontrada por un agente."""
    category: str
    query: str
    tactic: str
    lean_result: str          # "success" | "partial" | "failed"
    reward: float
    timestamp: datetime = field(default_factory=datetime.now)
    pattern_id: str = ""      # ID del patrón MES asociado


class MESBridge:
    """
    Puente entre los SpecializedAgents y el sistema MES (PatternManager,
    ColimitBuilder, ProceduralMemory global).

    Cada instancia es compartida por todos los agentes vía el orquestador.
    """

    def __init__(
        self,
        pattern_manager=None,
        colimit_builder=None,
        skill_graph=None,
    ):
        """
        Args:
            pattern_manager: PatternManager del sistema MES.
            colimit_builder: ColimitBuilder del sistema MES.
            skill_graph:     SkillCategory global (para registrar las convergencias).
        """
        self.pattern_manager = pattern_manager
        self.colimit_builder = colimit_builder
        self.skill_graph = skill_graph

        # ProceduralMemory por categoría (cada agente tiene la suya)
        self._procedural_memories: Dict[str, Any] = {}

        # Historial de soluciones por query_hash → lista de AgentSolution
        # Usado para detectar convergencia entre agentes
        self._solutions_by_query: Dict[str, List[AgentSolution]] = {}

        # Registros de convergencia entre agentes. Hasta el 15-10-2026 se
        # llamaban «skills emergentes»: son un registro, y el colimite que se
        # construye con ellos no es un objeto emergente.
        self._convergencias: List[Dict[str, Any]] = []

        # Estadísticas
        self.total_recorded = 0
        self.total_convergencias = 0

    def get_memory(self, category: str):
        """Obtiene (o crea) la ProceduralMemory para una categoría."""
        if category not in self._procedural_memories:
            try:
                from nucleo.mes.memory import ProceduralMemory
                self._procedural_memories[category] = ProceduralMemory(
                    max_procedures=500
                )
            except ImportError:
                self._procedural_memories[category] = _FallbackMemory(category)
        return self._procedural_memories[category]

    def record_success(
        self,
        category: str,
        query: str,
        tactic: str,
        lean_result: str,
        reward: float,
        skill_ids: Optional[List[str]] = None,
    ) -> Optional[str]:
        """
        Registra una solución exitosa de un agente especializado.

        1. Guarda en ProceduralMemory de la categoría.
        2. Crea o actualiza patrón en PatternManager global.
        3. Comprueba si otro agente ya resolvió la misma query (convergencia).
        4. Si hay convergencia → llama a ColimitBuilder para el colímite.

        Args:
            category:    Categoría del agente ("algebra", "geometry", etc.)
            query:       Texto del problema
            tactic:      Táctica Lean usada ("norm_num", "simp", etc.)
            lean_result: "success" | "partial" | "failed"
            reward:      Recompensa recibida (0.0 - 1.0)
            skill_ids:   Skills del grafo activadas (para el patrón)

        Returns:
            ID del patrón creado o None
        """
        self.total_recorded += 1
        success = lean_result == "success" or reward >= 0.8

        # 1. ProceduralMemory de la categoría
        memory = self.get_memory(category)
        pattern_id = f"pat_{category}_{hash(query) % 100000:05d}"
        memory.add_procedure(
            pattern_id=pattern_id,
            action_sequence=[tactic],
            success=success,
            query_text=query,
            tactic_used=tactic,
        )

        # 2. PatternManager global
        if self.pattern_manager is not None and skill_ids:
            try:
                pat = self.pattern_manager.create_pattern(
                    component_ids=skill_ids,
                    distinguished_links=[],
                    metadata={
                        "category": category,
                        "tactic": tactic,
                        "reward": reward,
                        "query_snippet": query[:80],
                    },
                    graph=self.skill_graph,
                )
                pattern_id = pat.id
            except Exception as e:
                logger.debug(f"PatternManager.create_pattern error: {e}")

        # 3. Registrar en historial de convergencia
        solution = AgentSolution(
            category=category,
            query=query,
            tactic=tactic,
            lean_result=lean_result,
            reward=reward,
            pattern_id=pattern_id,
        )
        qhash = _query_hash(query)
        if qhash not in self._solutions_by_query:
            self._solutions_by_query[qhash] = []
        self._solutions_by_query[qhash].append(solution)

        # 4. Detectar convergencia entre agentes
        existing = self._solutions_by_query[qhash]
        categories_solved = {s.category for s in existing if s.reward >= 0.5}
        if len(categories_solved) >= 2:
            self._handle_convergence(query, existing, categories_solved)

        return pattern_id

    def _handle_convergence(
        self,
        query: str,
        solutions: List[AgentSolution],
        categories: set,
    ) -> None:
        """
        Dos o más agentes resolvieron el mismo problema.
        Construye el colímite del patrón de convergencia y deja un registro.
        """
        cats_str = "+".join(sorted(categories))
        conv_id = f"convergencia_{cats_str}_{hash(query) % 10000:04d}"

        # Verificar que no existe ya
        if any(e["id"] == conv_id for e in self._convergencias):
            return

        logger.info(
            f"Convergencia detectada: [{cats_str}] en query {query[:50]!r}"
        )

        # Colímite real si está disponible.
        # Los componentes del patrón deben ser IDs de skills que YA existen
        # en el grafo (no marcadores sintéticos "skill_<categoria>", que
        # nunca fueron nodos reales — build_colimit fallaba silenciosamente
        # contra ellos). Se usa el skill representativo de cada categoría,
        # identificado por metadata["category"] tal como lo etiqueta
        # nucleo/pillars/math_domains.py::load_math_domains.
        if self.colimit_builder is not None and self.skill_graph is not None:
            try:
                skill_ids = self._representative_skill_ids(categories)
                pat = None
                if self.pattern_manager and len(skill_ids) >= 2:
                    pat = self.pattern_manager.create_pattern(
                        component_ids=skill_ids,
                        distinguished_links=[],
                        metadata={"convergence": True, "categories": list(categories)},
                        graph=self.skill_graph,
                    )
                if pat:
                    _, colimit = self.colimit_builder.build_colimit(pat, self.skill_graph, verify=False)
                    logger.info(f"Colímite de convergencia construido: {colimit.id}")
            except Exception as e:
                logger.debug(f"ColimitBuilder error (no bloqueante): {e}")

        # Registrar la convergencia
        registro = {
            "id": conv_id,
            "categories": list(categories),
            "query_snippet": query[:100],
            "tactics": list({s.tactic for s in solutions}),
            "avg_reward": sum(s.reward for s in solutions) / len(solutions),
            "created_at": datetime.now().isoformat(),
        }
        self._convergencias.append(registro)
        self.total_convergencias += 1

        # Añadir al grafo de skills si está disponible.
        # nucleo.graph.skills no existe: el módulo real es nucleo.graph.category,
        # y add_skill() espera un nucleo.types.Skill, no un SkillNode (ese es un
        # wrapper interno que SkillCategory construye por sí sola).
        if self.skill_graph is not None and not self.skill_graph.get_skill(conv_id):
            try:
                from nucleo.types import Skill
                skill = Skill(
                    id=conv_id,
                    name=f"Convergencia: {cats_str}",
                    description=f"Convergencia de agentes: {cats_str}",
                    level=2,
                    metadata={"convergencia": True, "categories": list(categories)},
                )
                self.skill_graph.add_skill(skill)
                logger.info(f"Convergencia añadida al grafo: {conv_id}")
            except Exception as e:
                logger.debug(f"No se pudo añadir la convergencia al grafo: {e}")

    def _representative_skill_ids(self, categories: set) -> List[str]:
        """
        Para cada categoria, devuelve el ID de un skill real del grafo
        etiquetado con metadata["category"] == categoria (el esquema que usa
        nucleo/pillars/math_domains.py). Se prefiere el skill de menor nivel
        (mas fundamental) de cada categoria. Categorias sin ningun skill
        etiquetado se omiten en vez de inventar un ID sintetico.
        """
        if self.skill_graph is None:
            return []
        by_category: Dict[str, Tuple[int, str]] = {}
        for sk in self.skill_graph.skills:
            cat = sk.metadata.get("category") if sk.metadata else None
            if cat in categories:
                best = by_category.get(cat)
                if best is None or sk.level < best[0]:
                    by_category[cat] = (sk.level, sk.id)
        return [skill_id for _, skill_id in by_category.values()]

    def query_best_tactic(self, category: str, query: str) -> Optional[str]:
        """
        Consulta la mejor táctica conocida para una query en esta categoría.
        Busca primero en la memoria propia, luego en otras categorías.

        Returns:
            Nombre de la táctica o None si no hay historial.
        """
        # Memoria propia
        memory = self.get_memory(category)
        pattern_id = f"pat_{category}_{hash(query) % 100000:05d}"
        try:
            proc = memory.get_best_for_query(query)
            if proc and proc.tactic_used:
                return proc.tactic_used
        except Exception:
            pass

        # Buscar en convergencias registradas
        qhash = _query_hash(query)
        solutions = self._solutions_by_query.get(qhash, [])
        if solutions:
            best = max(solutions, key=lambda s: s.reward)
            if best.reward >= 0.5:
                return best.tactic

        return None

    def stats(self) -> Dict[str, Any]:
        """Estadísticas del bridge MES."""
        return {
            "total_recorded": self.total_recorded,
            "total_convergencias": self.total_convergencias,
            "categories_with_memory": list(self._procedural_memories.keys()),
            "convergent_queries": len([
                k for k, v in self._solutions_by_query.items()
                if len({s.category for s in v}) >= 2
            ]),
            "convergencias": [e["id"] for e in self._convergencias[-10:]],
        }

    def print_stats(self):
        s = self.stats()
        print(f"\n=== MES Bridge Stats ===")
        print(f"  Soluciones registradas : {s['total_recorded']}")
        print(f"  Convergencias          : {s['total_convergencias']}")
        print(f"  Queries convergentes   : {s['convergent_queries']}")
        print(f"  Memorias por categoría : {len(s['categories_with_memory'])}")
        if s['convergencias']:
            print(f"  Últimas convergencias  : {s['convergencias']}")


# ──────────────────────────────────────────────────────────────────────────────
# Fallback cuando MES no está disponible
# ──────────────────────────────────────────────────────────────────────────────

class _FallbackMemory:
    """ProceduralMemory mínima cuando el import MES falla."""

    def __init__(self, category: str):
        self.category = category
        self._records: list = []

    def add_procedure(self, pattern_id, action_sequence, success=True,
                      query_text="", tactic_used="", lean_goal=""):
        self._records.append({
            "pattern_id": pattern_id,
            "tactic": tactic_used,
            "success": success,
            "query": query_text[:80],
        })

    def get_best_for_query(self, query: str):
        matches = [r for r in self._records if r["success"] and
                   any(w in query.lower() for w in r["query"].lower().split()[:5])]
        return matches[-1] if matches else None


# ──────────────────────────────────────────────────────────────────────────────
# Utilidades
# ──────────────────────────────────────────────────────────────────────────────

def _query_hash(query: str) -> str:
    """Hash estable de una query para detectar duplicados entre agentes."""
    # Normalizar: minúsculas, sin espacios extra, primeras 200 chars
    normalized = " ".join(query.lower().split())[:200]
    return f"qh_{hash(normalized) % 1_000_000:06d}"
