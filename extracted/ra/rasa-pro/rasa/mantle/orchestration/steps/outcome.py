"""Control signals returned by per-step handlers to the step loop."""

from __future__ import annotations

from enum import Enum
from typing import Union

from rasa.mantle.orchestration.turn_result import AgentResponse


class StepLoopSignal(Enum):
    """Control signal returned by per-step handlers in ``advance_steps``.

    ``CONTINUE`` means the step was transparent and the loop should run again.
    ``BREAK`` means the step requires LLM involvement and the loop should stop.
    """

    CONTINUE = "continue"
    BREAK = "break"


# Return type for per-step handlers:
#   StepLoopSignal.CONTINUE  → advance the loop
#   StepLoopSignal.BREAK     → stop, let LLM handle; advance_steps returns None
#   AgentResponse            → stop, return this utterance to the orchestrator
StepOutcome = Union[StepLoopSignal, AgentResponse]
