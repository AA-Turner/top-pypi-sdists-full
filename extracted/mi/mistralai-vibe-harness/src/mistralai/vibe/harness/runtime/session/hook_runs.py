"""The record of one Hook that ran, which the Session writes to its history."""

from typing import Literal

from pydantic import ConfigDict

from ...core import protocol as core_protocol
from ..model import RuntimeModel

type HookRunOutcome = Literal["continue", "skip", "accept", "retry", "reject", "failed"]


class HookRun(RuntimeModel):
    """One Hook binding that ran in a Hook Action, or the Action itself when it failed first."""

    model_config = ConfigDict(frozen=True)
    hook_id: str | None
    point: core_protocol.HookPoint
    turn_id: str
    outcome: HookRunOutcome
    reason: str | None = None
    error: core_protocol.ProtocolError | None = None
    tool_call_id: str | None = None
    duration_ms: int | None = None


__all__ = ["HookRun", "HookRunOutcome"]
