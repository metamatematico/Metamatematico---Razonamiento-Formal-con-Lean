# -*- coding: utf-8 -*-
"""Revisar la prueba de una persona (20-11-2026).

El Verificador pedía al modelo que OPINARA sobre la prueba: Lean comprobaba
la que escribía el modelo, nunca la de la persona. Aquí se comprueba la suya.

    lean_ajeno   la persona trae Lean: se compila tal cual y se dice, por
                 declaración, si está completa, dónde falla y con qué meta,
                 o qué hueco deja. Sin modelo.
    texto        la persona trae texto, LaTeX o PDF: se parte en pasos con
                 ámbito, cada paso se escribe en Lean y Lean dice si se sigue,
                 si hay un contraejemplo o si no lo decidió.

El diseño, con lo que encontraron las sondas y los críticos, está en
tmp/revisor_diseno.md (v2, 20-11-2026).
"""
