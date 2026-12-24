"""CodeState: whether a run's code can be rebuilt, and why not."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .....generated.code_state import SET_BY_HAND_KEY

#: The reason of a job that asked what code its run has and heard nothing.
NO_ANSWER = "Probe did not answer"


@dataclass(frozen=True)
class CodeState:
    """``state`` is one of `probe.generated.code_state`. ``is_checked`` False: the remote gave no answer."""

    state: str
    reason: str | None = None
    is_checked: bool | None = None

    def to_meta(self, *, is_set_by_hand: bool = False) -> dict[str, Any]:
        by_hand = {SET_BY_HAND_KEY: True} if is_set_by_hand else {}
        return {"state": self.state, "reason": self.reason, "checked": self.is_checked, **by_hand}
