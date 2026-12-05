"""How long a Session waited from its Runtime opening until the Turn it started with began to run.

Only a Session started with a message or a Turn owes a bootstrap, measured once, also across
continue-as-new: a Session started idle or revived has none. Runtime metrics and ``agents.turn.done``
both read it from the one ``SessionBootstrap`` a Workflow run holds.
"""

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.app.worker.continuation import WorkflowContinuationState


class NotApplicable(BaseModel):
    """The Session started without a Turn, so it has no bootstrap."""

    model_config = ConfigDict(frozen=True)


class Owed(BaseModel):
    """The Session started with a Turn that has not begun to run yet."""

    model_config = ConfigDict(frozen=True)


class Measured(BaseModel):
    """The Session's measured bootstrap and the Turn it belongs to."""

    model_config = ConfigDict(frozen=True)

    turn_id: str
    duration_ms: int


type SessionBootstrapState = NotApplicable | Owed | Measured


class SessionBootstrap:
    """Hold a Workflow run's bootstrap state; the only transition is from ``Owed`` to ``Measured``."""

    def __init__(self, state: SessionBootstrapState) -> None:
        self._state = state

    @classmethod
    def for_new_session(cls, *, starts_with_turn: bool) -> "SessionBootstrap":
        return cls(Owed() if starts_with_turn else NotApplicable())

    @classmethod
    def from_continuation(cls, state: "WorkflowContinuationState") -> "SessionBootstrap":
        if state.session_bootstrap is not None:
            return cls(state.session_bootstrap)
        return cls(Owed() if state.bootstrap_metric_pending else NotApplicable())

    def write_continuation(self, state: "WorkflowContinuationState") -> None:
        state.bootstrap_metric_pending = self.owed
        state.session_bootstrap = self._state if isinstance(self._state, Measured) else None

    @property
    def state(self) -> SessionBootstrapState:
        return self._state

    @property
    def owed(self) -> bool:
        return isinstance(self._state, Owed)

    def measure(self, turn_id: str, duration_ms: int) -> Measured | None:
        """Measure the bootstrap still owed; return ``None`` when none is owed."""
        if not isinstance(self._state, Owed):
            return None
        measured = Measured(turn_id=turn_id, duration_ms=duration_ms)
        self._state = measured
        return measured

    def duration_ms(self, turn_id: str) -> int | None:
        state = self._state
        return state.duration_ms if isinstance(state, Measured) and state.turn_id == turn_id else None


__all__ = [
    "Measured",
    "NotApplicable",
    "Owed",
    "SessionBootstrap",
    "SessionBootstrapState",
]
