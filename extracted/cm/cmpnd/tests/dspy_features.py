"""Markers for tests that need a DSPy feature the SDK's test matrix does not always have."""

from __future__ import annotations

import pytest


def _has_instruction_proposer() -> bool:
    try:
        from dspy.teleprompt.gepa import instruction_proposal
    except ImportError:
        return False
    return hasattr(instruction_proposal, "InstructionProposer")


# DSPy added InstructionProposer in 3.4.1, and the matrix still covers older releases,
# where a declared one cannot exist.
needs_instruction_proposer = pytest.mark.skipif(
    not _has_instruction_proposer(), reason="this DSPy has no InstructionProposer"
)
