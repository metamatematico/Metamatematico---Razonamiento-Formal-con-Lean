"""
Memory Evolutive Systems (MES) Module
======================================

Implementacion del marco teorico de Ehresmann & Vanbremeersch
para el Nucleo Logico Evolutivo v7.0.

Componentes:
- Memory: Sistema de memoria (empirica, procedimental, semantica, consolidada)
- Complexification: Operaciones de complejificacion
- Patterns: Patrones y colimites

La red de co-reguladores se quito el 22-10-2026: era una analogia en Python
del formalismo, no su formalizacion, y medida no cambiaba ninguna decision ni
el grafo (data/descartado.json).

Reference:
- Ehresmann, A. C. & Vanbremeersch, J.-P. (2007). Memory Evolutive Systems.
"""

from nucleo.mes.memory import (
    MESMemory,
    ProceduralMemory,
    SemanticMemory,
)
from nucleo.mes.patterns import (
    PatternManager,
    ColimitBuilder,
)

__all__ = [
    # Memory
    "MESMemory",
    "ProceduralMemory",
    "SemanticMemory",
    # Patterns
    "PatternManager",
    "ColimitBuilder",
]
