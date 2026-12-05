"""Serializable state carried between Unified Harness Workflow runs."""

from typing import Annotated, Any, Literal

import temporalio.workflow
from pydantic import BaseModel, Field, JsonValue
from temporalio.exceptions import ApplicationError

from mistralai.vibe.harness.core import protocol as core_protocol
from mistralai.vibe.harness.runtime.agents.models import StartSessionRequest
from mistralai.vibe.harness.runtime.hosts.workflows import ContinuationState, continuation_state
from mistralai.vibe.harness.runtime.hosts.workflows.content_encryption import open_compact_from_codec
from mistralai.vibe.harness.runtime.model import validate_saved_state
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker.session_bootstrap import Measured
from mistralai.vibe_agents.sdk.app.worker.session_inbounds import SessionInboundsState

# The key an older build carried ``WorkflowContinuationState`` under in ``app_context["continue_as_new"]``.
# Read as the version before ``SessionStartIntent.continuation_state``; no build writes it any more.
_LEGACY_CONTINUATION_KEY = "agents_sdk_continuation"
# Written by SDK versions before the Harness Runtime owned command intake; never restored.
_LEGACY_RUNTIME_STATE_KEY = "x-agents-sdk-harness-runtime-state"
INCOMPATIBLE_CONTINUATION_ERROR_TYPE = "INCOMPATIBLE_CONTINUATION"


class AdmittedWorkflowMessage(BaseModel):
    """The identity of an already-admitted Turn, without a second execution payload."""

    turn_id: str
    idempotency_key: str


class MessageCommandPublication(BaseModel):
    type: Literal["start_message", "steer_message"]
    command: wire.MessageCommand
    turn_id: str


class UserMessagePublication(BaseModel):
    """The user message row to publish for a ``send_message``, a ``start_turn`` or a first Turn.

    Holds no content and no Turn ID. The row is built from the accepted command, so a message
    carried across Continue-As-New travels once, in the Runtime's pending commands.
    """

    # Named before the first Turn used it. Continue-As-New carries this value, so it stays.
    type: Literal["send_message"] = "send_message"


class ScopedInterruptPublication(BaseModel):
    type: Literal["scoped_interrupt"] = "scoped_interrupt"


class UnscopedInterruptPublication(BaseModel):
    type: Literal["unscoped_interrupt"] = "unscoped_interrupt"


type CommandPublication = Annotated[
    MessageCommandPublication | UserMessagePublication | ScopedInterruptPublication | UnscopedInterruptPublication,
    Field(discriminator="type"),
]


class MessageReceiptRecord(BaseModel):
    """What a message Update decided for one command id, so a retry gets the same answer."""

    # Set once the Runtime admitted the message.
    turn_id: str | None = None
    # Set with turn_id: the message joined the running Turn rather than starting turn_id.
    steered: bool = False
    # Set with turn_id: the entry id the first answer named, so a retry names it too.
    message_entry_id: str | None = None
    # Buffered and refused by the Runtime for the stop, so no Turn runs it and a retry stays refused.
    refused: bool = False
    # Rejected by Harness, which keeps that answer for the command id, so a retry is rejected too.
    rejected: bool = False
    # With rejected: the code and words of a refused Turn format, so a retry names it too.
    rejection_code: str | None = Field(default=None, exclude_if=lambda value: value is None)
    rejection_message: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # A steer committed while its row was not published, so its Turn is unset but the id is taken.
    committed: bool = False
    # Admitted context only, which names no Turn.
    context_delivered: bool = False


class WorkflowPublicationState(BaseModel):
    """Product publications still owed for commands the Runtime has not yet answered."""

    commands: dict[str, CommandPublication] = Field(default_factory=dict)
    processed_callback_ids: list[str] = Field(default_factory=list)
    message_receipts: dict[str, MessageReceiptRecord] = Field(default_factory=dict)


class SessionLimitState(BaseModel):
    """Session limit clocks, carried so a new run does not restart them."""

    started_at_unix_ms: int
    idle_since_unix_ms: int | None = None
    # Whether the current idle period already reached its sandbox idle point and freed the sandbox.
    sandbox_idle_handled: bool = False
    # Since when nothing uses the sandbox of the idle Session.
    free_since_unix_ms: int | None = None
    # The limit that stopped the Session, when a limit did.
    end_cause: str | None = None


class WorkflowContinuationState(BaseModel):
    """Serializable state carried only by a genuine Continue-As-New run."""

    hosted: ContinuationState
    publications: WorkflowPublicationState = Field(default_factory=WorkflowPublicationState)
    stop_requested: bool = False
    limits: SessionLimitState | None = None
    bootstrap_metric_pending: bool = False
    session_bootstrap: Measured | None = None
    # The saved values of the run's stateful objects, such as Hooks with fields, by state key.
    stateful_values: dict[str, JsonValue] = Field(default_factory=dict)
    sandbox_lifecycle: dict[str, JsonValue] | None = None
    # A freed sandbox not yet announced to the model, when no sandbox lifecycle announces it.
    new_sandbox_notice_pending: bool = False
    # The caller the first run attested: a continued run checks its own lookup against it, and keeps it while the
    # lookup cannot answer, so an outage of the lookup does not end the Session.
    caller: wire.Principal | None = None
    # The keys of the inbound events the Session handled, oldest first, so a later delivery of one is ignored.
    handled_inbound_events: list[str] = Field(default_factory=list)
    # Those of them whose handler failed, so a later delivery of one fails again rather than reading as delivered.
    failed_inbound_events: list[str] = Field(default_factory=list)
    # Whether a Turn ran in an earlier run: a Session the router started then never ends as unused on a dropped event.
    turn_seen: bool = False
    # For a router that names the event a Session was opened for by its inbound alone, the dedup key of the event
    # taken as it: a later run takes only a delivery of that event as the opening one.
    opener_dedup_key: str | None = None
    # Whether that event was dropped and the Session is to end on it once nothing else runs: the next run checks.
    opener_drop_pending: bool = False
    # The keys of the events whose delivery was refused for now, which the router delivers again: the Session does
    # not end on a dropped opening event before they are handled.
    inbound_redeliveries_owed: list[str] = Field(default_factory=list)
    # The Session's own inbounds, and the version it last sent the controller. Left out until the Session first
    # changes its inbounds, so the state of every other Session keeps its payload. A build before this field drops
    # it: roll a worker that holds them back only to a build that has it.
    session_inbounds: SessionInboundsState = Field(
        default_factory=SessionInboundsState, exclude_if=lambda value: value == SessionInboundsState()
    )


def build_continuation_state(
    params: wire.SessionWorkflowStartInput,
) -> WorkflowContinuationState | None:
    if not is_genuine_continuation():
        return None
    continuation = _legacy_continuation(params)
    state = _saved_continuation(params)
    if state is None and _LEGACY_RUNTIME_STATE_KEY in continuation:
        # Silently starting fresh would drop the carried conversation and pending commands.
        raise ApplicationError(
            "Continuation written by an incompatible SDK version cannot be restored",
            type=INCOMPATIBLE_CONTINUATION_ERROR_TYPE,
            non_retryable=True,
        )
    if state is None:
        return None
    try:
        return _restored_continuation(state)
    except ValueError as error:
        # A ValidationError, an UnsupportedContinuationStateVersionError and a failed restore are all ValueErrors.
        raise ApplicationError(
            "Continuation state cannot be restored by this SDK version",
            type=INCOMPATIBLE_CONTINUATION_ERROR_TYPE,
            non_retryable=True,
        ) from error


def _saved_continuation(params: wire.SessionWorkflowStartInput) -> object | None:
    """The continuation state a continue-as-new carried: the top-level field, or, as an older build
    wrote it, under ``app_context["continue_as_new"]`` (read as the version before the field)."""

    if params.continuation_state is not None:
        return params.continuation_state
    # An encrypted Session seals it for the codec, which this run opens here, not in open_start_input, which
    # runs later: the caller check reads the same state with or without encryption.
    if params.encrypted_continuation_state is not None:
        try:
            return open_compact_from_codec(params.encrypted_continuation_state)
        except ValueError as error:
            # Without the key the codec leaves the ciphertext in place, which is not JSON: this worker
            # cannot read the state.
            raise ApplicationError(
                "Sealed continuation state does not open with this worker's encryption key",
                type=INCOMPATIBLE_CONTINUATION_ERROR_TYPE,
                non_retryable=True,
            ) from error
    return _legacy_continuation(params).get(_LEGACY_CONTINUATION_KEY)


def _legacy_continuation(params: wire.SessionWorkflowStartInput) -> dict[str, Any]:
    """The ``continue_as_new`` dict of ``app_context``, where the Harness state of older builds sat."""

    app_context = params.app_context
    continuation = app_context.get("continue_as_new") if isinstance(app_context, dict) else None
    return continuation if isinstance(continuation, dict) else {}


def _restored_continuation(state: object) -> WorkflowContinuationState:
    """The carried continuation, its hosted state read through the Harness's one load step.

    The previous run may be an older build (Harness ADR 0050): the validation ignores what this
    build no longer has. The hosted state's version is the Harness's to read (ADR 0044).
    """

    if isinstance(state, dict) and isinstance(state.get("hosted"), dict):
        state = {**state, "hosted": continuation_state.load(state["hosted"])}
    return validate_saved_state(WorkflowContinuationState, state)


def build_continue_as_new_input(
    params: wire.SessionWorkflowStartInput,
    state: WorkflowContinuationState,
) -> wire.SessionWorkflowStartInput:
    """The next run's input. The hosted state is written in the latest version the Harness knows (ADR 0044)."""

    app_context = dict(params.app_context) if isinstance(params.app_context, dict) else {}
    # Keep explicit nulls: Runtime state has required nullable fields, such as max_iterations.
    dumped = state.model_dump(mode="json", by_alias=True, exclude={"hosted"})
    dumped["hosted"] = continuation_state.save(state.hosted)
    # The state is written once, at the top level: an older build's copy under app_context is dropped.
    carried = {key: value for key, value in _legacy_continuation(params).items() if key != _LEGACY_CONTINUATION_KEY}
    if carried:
        app_context["continue_as_new"] = carried
    else:
        app_context.pop("continue_as_new", None)
    # The restored Runtime already owns the child conversation; seeding it again would duplicate it.
    # This run accepted the request at its start, maybe as an older build's saved state (Harness ADR 0050).
    child_session = (
        validate_saved_state(StartSessionRequest, params.child_session)
        .model_copy(update={"conversation": core_protocol.ConversationSeed()})
        .model_dump(mode="json")
        if params.child_session is not None
        else None
    )
    return params.model_copy(
        update={
            "app_context": app_context,
            "continuation_state": dumped,
            "child_session": child_session,
            "initial_command": wire.SystemCommand(
                action="resume",
                reason="continue_as_new",
            ),
            # The first run started this Turn, so the Runtime state above already holds it.
            "initial_turn": None,
            # The first run took these inbounds: the state above holds the ones the Session keeps.
            "channels": None,
        }
    )


def is_genuine_continuation() -> bool:
    """Whether this run continues its own Workflow, whose previous run, not a caller, wrote its start input."""

    try:
        info = temporalio.workflow.info()
    except Exception:
        return False
    # Temporal also names the previous run for a retry or a cron run, which start again from the caller's input:
    # only a Continue-As-New starts on its first attempt with no schedule. Session Workflows run on none.
    return info.continued_run_id is not None and info.attempt == 1 and not info.cron_schedule


__all__ = [
    "INCOMPATIBLE_CONTINUATION_ERROR_TYPE",
    "AdmittedWorkflowMessage",
    "CommandPublication",
    "MessageCommandPublication",
    "MessageReceiptRecord",
    "SessionLimitState",
    "ScopedInterruptPublication",
    "UserMessagePublication",
    "UnscopedInterruptPublication",
    "WorkflowContinuationState",
    "WorkflowPublicationState",
    "build_continuation_state",
    "build_continue_as_new_input",
    "is_genuine_continuation",
]
