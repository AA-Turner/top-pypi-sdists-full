"""Skill-exit completion collaborators.

Owns the hard ``complete`` gate.
"""

from rasa.mantle.orchestration.skill_completion.gate import (
    SkillCompletionGate,
    format_complete_gate_error,
)

__all__ = [
    "SkillCompletionGate",
    "format_complete_gate_error",
]
