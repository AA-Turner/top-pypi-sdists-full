"""Per-turn mutable state shared across ``SkillExecutor`` components.

``SkillExecutor`` keeps this on ``_turn_state``. ``begin_user_turn`` resets it
once per user turn so extracted step, tool-call, and lifecycle helpers can
share one state container instead of reaching back into private attributes on
the executor.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from rasa.mantle.orchestration.lifecycle.collect_ask_state import (
    CollectAskTurnState,
    CollectStepPosition,
)


@dataclass
class ExecutorTurnState:
    """Mutable per-turn state reset at the start of every user turn."""

    # Tracks parked, consumed, and re-ask signals for collect steps this turn.
    # Reset with the turn's starting parked collect; updated by step handlers
    # and lifecycle helpers.
    collect_ask: CollectAskTurnState = field(default_factory=CollectAskTurnState)

    # Set by the ``hangup`` execute_tool step; read and cleared by the
    # orchestrator to end the conversation cleanly after the turn finishes.
    hangup_requested: bool = False

    # Set once the model, a static button, or a ``/<skill_id>`` command has
    # handled this turn's user input; prevents parked collects from treating
    # the same input as an unanswered ask.
    input_handled_this_turn: bool = False

    # Carries the queued-consumer note from ``_park_pending_under_live_resolver``
    # back to ``dispatch_activate`` so it is returned as the tool result;
    # cleared on cancel.
    parked_consumer_note: Optional[str] = None

    # Set when ``cannot_help`` is held back because a queued consumer is still
    # waiting; ``note_model_responded`` promotes it into ``queued_decline_note_seen``.
    queued_decline_held_back: bool = False

    # True once the model has seen the decline hold-back note in this turn, so
    # a subsequent ``cannot_help`` is allowed to decline.
    queued_decline_note_seen: bool = False

    # Number of tool-driven skill activations performed this turn; checked
    # against the per-turn cap to prevent activation loops.
    tool_driven_activation_count: int = 0

    # Ensures the per-turn tool-driven activation cap warning is logged once.
    tool_driven_cap_logged: bool = False

    def reset(self, *, parked: Optional[CollectStepPosition] = None) -> None:
        """Reset all per-turn state at the start of a new user turn."""
        self.collect_ask = CollectAskTurnState(parked=parked)
        self.hangup_requested = False
        self.input_handled_this_turn = False
        self.parked_consumer_note = None
        self.queued_decline_held_back = False
        self.queued_decline_note_seen = False
        self.tool_driven_activation_count = 0
        self.tool_driven_cap_logged = False
