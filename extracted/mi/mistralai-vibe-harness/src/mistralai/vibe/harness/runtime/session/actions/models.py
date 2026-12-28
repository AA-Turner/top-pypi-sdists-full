"""Typed values exchanged between action orchestration and effect adapters."""

from pydantic import ConfigDict, Field, JsonValue

from ....core import protocol as core_protocol
from ....session_values import CancelledCause
from ...agents.models import RunningChild, UnavailableChild
from ...completion.state import CompletionHistoryHead, CompletionHistoryMode
from ...genai import (
    HookOperationFinished,
    ToolApprovalResolution,
    ToolOperationFinished,
)
from ...model import RuntimeModel
from ...processes import ProcessStateUpdate
from ..events.state import CompletionEventState
from ..hook_runs import HookRun


class ActionAbandonmentResult(RuntimeModel):
    """Settled external work without resurrecting the abandoned Core Action."""

    child_admission: RunningChild | None = None
    child_unavailability: UnavailableChild | None = None
    # The Host refused to start the spawned child, so the child's name can be reused.
    child_start_refused: bool = False
    # The target child's Session was lost, or refused the command because it was stopping. Only
    # a spawn reads it, in `_spawn_failed_because_of_child`.
    child_session_lost: bool = False


class SignInRefusals(RuntimeModel):
    """Newly refused sources to commit with a sign-in Action result."""

    model_config = ConfigDict(frozen=True)
    turn_id: str
    source_ids: frozenset[str]


class ActionExecutionResult(RuntimeModel):
    """Completed external work staged as the next command for Harness Core."""

    action_id: str
    command: core_protocol.Event
    completion_events: CompletionEventState | None = None
    annotations: dict[str, JsonValue] = Field(default_factory=dict)
    session_grant_key: str | None = None
    # How an approval Action was resolved; set by approval execution only.
    approval: ToolApprovalResolution | None = None
    refresh_capabilities_requested: bool = False
    sign_in_refusals: SignInRefusals | None = Field(default=None, exclude=True)
    # The tool call's final outcome, emitted once the result is committed.
    tool_finished: ToolOperationFinished | None = None
    hook_finished: HookOperationFinished | None = None
    hook_runs: list[HookRun] = Field(default_factory=list)
    process_state_update: ProcessStateUpdate | None = None
    child_admission: RunningChild | None = None
    child_unavailability: UnavailableChild | None = None
    agent_delivery_unsettled: bool = False
    # The Host refused to start the spawned child, so the child's name can be reused.
    child_start_refused: bool = False
    # The target child's Session was lost, or refused the command because it was stopping. Only
    # a spawn reads it, in `_spawn_failed_because_of_child`.
    child_session_lost: bool = False
    # Why the command interrupts its Turn, when the Host names it: a spent completion budget.
    interruption_cause: CancelledCause | None = Field(
        default=None, exclude_if=lambda cause: cause is None
    )
    # The head the model call left; None keeps the Session's head.
    completion_history: CompletionHistoryHead | None = Field(
        default=None, exclude_if=lambda head: head is None
    )
    # Recorded activity flag for the next call; omitted from serialized state.
    completion_history_mode: CompletionHistoryMode | None = Field(default=None, exclude=True)
    # The image limit named by the provider's refusal of the agent's request, which the
    # Session lowers its own limit to. Not saved: a replayed Workflow reads it again from
    # the call's result.
    refused_image_limit: int | None = Field(default=None, exclude=True)


__all__ = [
    "ActionAbandonmentResult",
    "ActionExecutionResult",
    "SignInRefusals",
]
