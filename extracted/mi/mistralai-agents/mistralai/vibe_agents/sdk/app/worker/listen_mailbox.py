"""Serve the router's session wire for an agent whose sessions run in a local process: the mailbox workflow.

A listened agent runs where its author works, yet the controller's router routes its channel events as a served
agent's: it starts a session workflow for each new key, then delivers each event with the ``deliver_inbound_event``
Update. The listener's worker serves this workflow instead of the session workflow. Each mailbox holds one in-process
session (``agent.start_session()``) in the listener's process. Its handlers run as a served session runs them, in the
worker's handler activity (``inbound_handlers``), and their prompts reach the in-process session in two more
activities: one opens the session, at the mailbox's first prompt, and heartbeats while the session sets up its sandbox;
one, local, admits each prompt. The controller and the
wire do not change: the mailbox takes the session's start input, answers the Update with the same refusals, and
returns a ``SessionWorkflowOutput``.

History keeps what a served session keeps for its events, in the same ``InboundLedger`` and by the same rules
(``inbound_ledger``): the keys of the events handled, failed and owed a delivery, the opening event, the handlers'
``ctx.state``, and whether a prompt was admitted. The conversation lives in the listener's process only: a listener
that restarts opens a fresh in-process session at the mailbox's next prompt, and its handlers keep their state.

The workflow and its task queue have their own name (``mailbox_workflow_name``), never the agent's: a later
``agents serve`` of the agent never replays a mailbox's history.

A mailbox ends:

- on a stop, from the console or from the listener through the controller, or on a cancel of its workflow: stopped;
- at the idle and lifetime limits of a served session (``AppSettings``): stopped, with that limit as its end cause.
  An event, the open of the in-process session, and a turn of it still running count as activity: the idle limit
  counts from about the turn's end;
- when its in-process session ended in the listener's process: stopped, and the event that found it ended is refused
  for now, so the router delivers it to a new session;
- when the event the router started it for is dropped, or its handler fails, before any prompt was admitted:
  completed, as a served session, so the router's key is free for the next event.

Each of these cancels the in-process session. When the controller terminates a mailbox, or Temporal's execution
timeout ends it, no code of it runs: its in-process session stays until the listening process exits, which closes
every local session it holds.

One process listens for an agent: the open runs on the mailbox's task queue, in whichever process polls it, and the
other activities run where the Workflow Task does. A second process polling the queue could hold a session that the
mailbox never reaches.

A start the router did not make, such as a console session or a subagent's, fails at once: only channel events start
a listened agent's sessions. A console message, a command other than a stop, a callback answer and an instructions
change are refused: the conversation is the listener's. A command sent as a signal (``submit_command``), which has no
answer, is logged and ignored instead.

The turn a prompt starts keeps running in the listener's process after the activity that admitted it returns: it is
the in-process session's work, which the listener owns, not the activity's. ``agents/AGENTS.md`` names this exception.
"""

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import TYPE_CHECKING, Annotated, Any, ClassVar, Final, Literal

import temporalio.exceptions
import temporalio.workflow
from pydantic import BaseModel, Field, JsonValue, ValidationError
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness.app_server import session as harness_session
from mistralai.vibe.harness.runtime.agents.control_plane import SendCommandRequest
from mistralai.vibe.harness.runtime.hosts.workflows.heartbeat import ACTIVITY_HEARTBEAT_TIMEOUT, heartbeat_while_running
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe.harness.runtime.model import validate_saved_state
from mistralai.vibe.harness.runtime.session.commands import SessionCommandResult
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk import channels_local
from mistralai.vibe_agents.sdk.app import config
from mistralai.vibe_agents.sdk.app.errors import AgentProjectError
from mistralai.vibe_agents.sdk.app.worker import continuation, inbound_handlers, lifecycle, usage_telemetry
from mistralai.vibe_agents.sdk.app.worker.command_admission import (
    COMMAND_UPDATE_REFUSED_ERROR_TYPE,
    WorkflowPhase,
    command_update_refused,
)
from mistralai.vibe_agents.sdk.app.worker.heartbeat import stop_when_cancelled
from mistralai.vibe_agents.sdk.app.worker.inbound_ledger import (
    DropEvent,
    InboundLedger,
    after_handler,
    after_refusal,
)
from mistralai.vibe_agents.sdk.authoring.channels.declaration import Channels
from mistralai.vibe_agents.sdk.client.records import Running
from mistralai.vibe_agents.sdk.content_encryption import worker_content_key
from mistralai.vibe_agents.sdk.transport import telemetry
from mistralai.vibe_agents.session_workflow.inbound import InboundEventDelivery, inbound_event_key
from mistralai.vibe_agents.session_workflow.update_inputs import (
    DeleteInstructionsInput,
    SendMessageInput,
    StartTurnInput,
    SteerTurnInput,
    UpsertInstructionsInput,
)

if TYPE_CHECKING:
    from mistralai.vibe_agents.sdk.client.handles import Session

logger = get_logger(__name__)

# The key of ``MailboxState`` in ``app_context["continue_as_new"]``.
MAILBOX_STATE_KEY: Final = "agents_sdk_listen_mailbox"
MAILBOX_OPEN_ACTIVITY_NAME: Final = "agents_sdk_listen_open"
MAILBOX_APPLY_ACTIVITY_NAME: Final = "agents_sdk_listen_apply"
MAILBOX_CLOSE_ACTIVITY_NAME: Final = "agents_sdk_listen_close"
MAILBOX_TURN_ACTIVITY_NAME: Final = "agents_sdk_listen_turn_running"
# Opening the in-process session sets its sandbox up, which takes as long as a served session's provisioning may: not
# a local activity, so the mailbox takes a stop meanwhile, and its heartbeat tells a lost listener. Never retried: a
# retry starts that over, and the router delivers the event again anyway.
_OPEN_TIMEOUT: Final = config.DEFAULT_SANDBOX_PROVISIONING_TIMEOUT
# Admitting a prompt to an open session takes moments, and is idempotent (the message is named after the event), so
# a retry is safe. When the attempts outlast the router's 20 s call, its next delivery of the event waits for this one
# and answers as it did.
_APPLY_TIMEOUT: Final = timedelta(seconds=5)
_APPLY_ATTEMPTS: Final = 3
# How long a delivery waits for the in-process session to open before it answers busy, and a later delivery finds it
# still opening at once. With the handler's time it may outlast the router's 20 s call: the router then reads an
# unknown outcome and delivers the event again, and that delivery waits for this one on the lock and answers as it did.
_OPEN_WAIT: Final = timedelta(seconds=10)
# How long the mailbox counts an event refused for now as owed: longer than the router delivers an event again, about
# 14 minutes after its first delivery. A key the router gave up on then no longer keeps the mailbox from ending.
_OWED_FOR: Final = timedelta(minutes=15)
# A cancel of the open activity reaches the server once the Workflow Task ends: a timer this short ends it before the
# close waits for the open on the session's lock.
_CANCEL_SENT: Final = timedelta(milliseconds=10)
# Cancelling the in-process session waits for its turn to end and its sandbox to be released.
_CLOSE_TIMEOUT: Final = timedelta(seconds=60)
# A Workflow Task between deciding to end and ending, as a served session waits after a dropped opening event: ending
# in the Task that records a handler's result fails that Task when another delivery arrived meanwhile, and the
# handler then runs again in the retried one.
_END_GRACE: Final = timedelta(seconds=1)
_AGENT_WORKFLOW_TAG: Final = "agents"
# The open activity's error when this process has no opener for the mailbox's workflow: no later delivery opens one.
_NOT_SERVED_ERROR_TYPE: Final = "LISTEN_MAILBOX_NOT_SERVED"
# Said to a console that sends a message, a command, a callback answer or instructions to a mailbox.
_LISTENING: Final = (
    "This agent runs in a local process that listens for its channel events: this session takes those events only, "
    "and its conversation is in that process. Talk to the agent where it runs."
)
_NOT_SERVED: Final = (
    "The process listening for this agent could not open its sessions: a process with no session opener for this "
    "agent took the open. Run one listening process per agent."
)
_NOT_ROUTED: Final = (
    "This agent runs in a local process that listens for its channel events: only those events start its sessions."
)


def mailbox_workflow_name(agent_name: str) -> str:
    """The name of the mailbox workflow of the agent registered as ``agent_name``, and of its task queue.

    Never the name of an agent the controller registers: its agent names take no underscore, so no served or deployed
    worker of any agent runs a mailbox's history.
    """
    return f"{agent_name}_listen"


type SessionOpener = Callable[[], Awaitable["Session"]]


@dataclass(slots=True)
class _Held:
    """The in-process session of one mailbox, in this process, and the lock its activities take in turn."""

    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    session: "Session | None" = None


# Filled when a mailbox workflow is built, before the worker runs any of its activities: how to open a session of the
# agent, by mailbox workflow name.
_openers: dict[str, SessionOpener] = {}
# The in-process sessions of the mailboxes this process holds, by mailbox workflow id.
_held: dict[str, _Held] = {}


class MailboxState(BaseModel):
    """What a mailbox carries across Continue-As-New."""

    # The mailbox's ``InboundLedger``, under its field names: the events handled and failed, and the opening event.
    handled_inbound_events: list[str] = Field(default_factory=list)
    failed_inbound_events: list[str] = Field(default_factory=list)
    opener_dedup_key: str | None = None
    opener_drop_pending: bool = False
    # The keys owed a delivery, oldest first (the ledger's ``inbound_redeliveries_owed``), each with when it was first
    # refused: the mailbox does not end on a dropped opening event while one is owed, for ``_OWED_FOR``, and forgets
    # it after.
    inbound_redeliveries_owed_since_unix_ms: dict[str, int] = Field(default_factory=dict)
    # The handlers' ``ctx.state``, as the last handled event left it.
    state: dict[str, JsonValue] | None = None
    # When the first run started: each run reads the lifetime and idle limits from the settings it runs with, as a
    # served session does (``SessionLimitState``).
    started_at_unix_ms: int = 0
    last_event_unix_ms: int = 0
    # The turn the last admitted prompt started or joined: one still running at the idle limit restarts the clock. Set
    # once a prompt was admitted: the mailbox then never ends on a dropped event, and a session missing at the next
    # prompt was lost to a restart.
    last_turn_id: str | None = None
    # Whether that turn ran at the last idle check: the check that finds it ended restarts the clock once more, so
    # the idle limit counts from about the turn's end, as a served session's does.
    turn_ran_at_idle_check: bool = False
    # Whether the last idle check could not read that turn: a failed read counts as running once, so that one failure
    # never cancels a turn that runs, and the next failed read ends the mailbox.
    turn_unread_at_idle_check: bool = False


class MailboxOpenInput(BaseModel):
    workflow_name: str
    mailbox_id: str
    session_id: str
    # Whether a prompt was admitted before: the session missing then was lost with the process that held it.
    lost: bool = False


class MailboxApplyInput(BaseModel):
    """One event's prompt, for the in-process session of one mailbox."""

    mailbox_id: str
    delivery: InboundEventDelivery
    prompt: str
    context: str | None = None


class MailboxApplyResult(BaseModel):
    """What the in-process session did with the prompt: admitted it, refused it for good (``detail`` says why), was
    busy, had ended, or is not open in this process."""

    result: Literal["admitted", "refused", "busy", "ended", "unopened"]
    turn_id: str | None = None
    detail: str | None = None


class MailboxCloseInput(BaseModel):
    mailbox_id: str


class MailboxTurnInput(BaseModel):
    mailbox_id: str
    turn_id: str


@workflows.activity(
    name=MAILBOX_OPEN_ACTIVITY_NAME,
    start_to_close_timeout=_OPEN_TIMEOUT,
    heartbeat_timeout=ACTIVITY_HEARTBEAT_TIMEOUT,
    retry_policy_max_attempts=1,
)
async def open_local_session(request: MailboxOpenInput) -> None:
    """Open the mailbox's in-process session in this process, unless it holds one already."""
    held = _held.setdefault(request.mailbox_id, _Held())
    async with heartbeat_while_running(), stop_when_cancelled(), held.lock:
        if held.session is not None:
            return
        opener = _openers.get(request.workflow_name)
        if opener is None:
            raise ApplicationError(
                f"This worker serves no mailbox workflow {request.workflow_name!r}",
                type=_NOT_SERVED_ERROR_TYPE,
                non_retryable=True,
            )
        # Shielded: a cancel (a stop, a cancel of the workflow, Continue-As-New) ends the activity at once, but an
        # opener cancelled midway can leave a Session it created and never returned. The open runs to its end in the
        # background instead, and the Session it returns is cancelled: no mailbox holds it.
        opening = asyncio.ensure_future(opener())
        try:
            held.session = await asyncio.shield(opening)
        except asyncio.CancelledError:
            _cancel_when_opened(opening)
            raise
    if request.lost:
        logger.warning(
            "listen_local_session_reopened",
            mailbox_session_id=request.session_id,
            session_id=held.session.id,
            detail="the earlier conversation was lost with the process that held it; the handlers' state is kept",
        )
    else:
        logger.info("listen_local_session_opened", mailbox_session_id=request.session_id, session_id=held.session.id)


# The cancels of Sessions whose open was cancelled: kept referenced until they end.
_abandoned: set[asyncio.Future[Any]] = set()


def _cancel_when_opened(opening: "asyncio.Future[Session]") -> None:
    """Cancel the Session ``opening`` returns, once it does: its open activity was cancelled, so no mailbox holds it."""

    def cancel(done: "asyncio.Future[Session]") -> None:
        if done.cancelled() or done.exception() is not None:
            return
        cancelling = asyncio.ensure_future(done.result().cancel())
        _abandoned.add(cancelling)
        cancelling.add_done_callback(_abandoned.discard)

    _abandoned.add(opening)
    opening.add_done_callback(_abandoned.discard)
    opening.add_done_callback(cancel)


@workflows.activity(
    name=MAILBOX_APPLY_ACTIVITY_NAME, start_to_close_timeout=_APPLY_TIMEOUT, retry_policy_max_attempts=_APPLY_ATTEMPTS
)
async def apply_to_local_session(request: MailboxApplyInput) -> MailboxApplyResult:
    """Send an event's prompt to the mailbox's in-process session, which starts a turn or joins the running one."""
    held = _held.get(request.mailbox_id)
    if held is None:
        return MailboxApplyResult(result="unopened")
    async with held.lock:
        if held.session is None:
            return MailboxApplyResult(result="unopened")
        try:
            turn = await channels_local.admit(held.session, request.delivery, request.prompt, context=request.context)
        except harness_session.SessionBusyError:
            return MailboxApplyResult(result="busy")
        except harness_session.SessionMessageRejectedError as error:
            # No delivery of this prompt can be admitted, as a served session drops a prompt it refuses for good.
            return MailboxApplyResult(result="refused", detail=f"the session refused the prompt: {error}")
        except harness_session.SessionTerminatedError:
            # Ended in this process, not by the mailbox, which cancels it only once it ends itself.
            held.session = None
            return MailboxApplyResult(result="ended")
    return MailboxApplyResult(result="admitted", turn_id=turn.id)


@workflows.activity(
    name=MAILBOX_CLOSE_ACTIVITY_NAME, start_to_close_timeout=_CLOSE_TIMEOUT, retry_policy_max_attempts=1
)
async def close_local_session(request: MailboxCloseInput) -> None:
    """Cancel the in-process session of an ending mailbox, if this process holds one.

    The session stays held when its cancel fails, for the listening process to close when it exits.
    """
    held = _held.get(request.mailbox_id)
    if held is None:
        return
    async with held.lock:
        if held.session is not None:
            await held.session.cancel()
    _held.pop(request.mailbox_id, None)


@workflows.activity(name=MAILBOX_TURN_ACTIVITY_NAME, start_to_close_timeout=_APPLY_TIMEOUT, retry_policy_max_attempts=1)
async def local_turn_running(request: MailboxTurnInput) -> bool | None:
    """Whether the in-process session of the mailbox, in this process, still runs the turn: not waiting on a callback,
    which a served session counts as idle, and not ended. None when the turn's state cannot be read."""
    held = _held.get(request.mailbox_id)
    if held is None or held.session is None:
        return False
    try:
        return isinstance(await held.session.turn(request.turn_id).get(), Running)
    except Exception as error:  # noqa: BLE001
        logger.warning(
            "listen_turn_state_unread",
            turn_id=request.turn_id,
            error_type=type(error).__name__,
            error_message=str(error),
        )
        return None


# Every activity a worker that serves mailboxes runs, besides the session event publisher every agent worker runs.
MAILBOX_ACTIVITIES: Final = (
    inbound_handlers.run_inbound_handler_activity,
    open_local_session,
    apply_to_local_session,
    close_local_session,
    local_turn_running,
)


class _ListenMailboxWorkflow:
    # Set per agent by ``build_mailbox_workflow_class``: the ids of the agent's inbounds, and the name its handlers
    # and session opener are registered under.
    _inbound_ids: ClassVar[frozenset[str]] = frozenset()
    _registry_name: ClassVar[str] = ""

    def __init__(self) -> None:
        # One event at a time, from its handler to its prompt's admission, as a served session's inbound lock.
        self._lock = asyncio.Lock()
        self._carried = MailboxState()
        self._ledger = InboundLedger()
        # When each event the ledger owes a delivery was first refused, by its key.
        self._owed_since: dict[str, int] = {}
        # The limits, read by each run from its settings.
        self._lifetime_deadline_unix_ms = 0
        self._idle_limit_ms = 0
        self._inbound_start: wire.InboundSessionStart | None = None
        self._session_id = ""
        self._mailbox_id = ""
        self._phase = WorkflowPhase.STARTING
        self._end: wire.TerminationReason | None = None
        self._end_cause: wire.SessionLimitCause | None = None
        # The keys of the deliveries past the start, waiting for the lock or holding it.
        self._inbound_keys_in_flight: list[str] = []
        self._reporter: usage_telemetry.InboundEventReporter | None = None
        self._opener_drop_check: asyncio.Task[None] | None = None
        # The open of the in-process session, which outlives the delivery that started it when it is slow. A
        # Continue-As-New does not wait for it: the server cancels the old run's open, and the next run opens again.
        self._opening: asyncio.Task[None] | None = None

    async def _run(self, params: wire.SessionWorkflowStartInput) -> wire.SessionWorkflowOutput:
        self._session_id = str(params.session_id)
        self._mailbox_id = temporalio.workflow.info().workflow_id
        carried = _carried_state(params)
        if carried is None:
            if (refusal := _refused_start(params, type(self)._inbound_ids)) is not None:
                self._phase = WorkflowPhase.TERMINAL
                return wire.SessionWorkflowOutput(
                    termination_reason=wire.TerminationReason.FAILED,
                    final_message=refusal,
                    public_final_message=lifecycle.public_final_message(wire.TerminationReason.FAILED),
                    failure_code=wire.SessionStartFailureCode.START_INPUT_INVALID,
                )
            # The controller made the session running when it started it; the waiting status frees its turn and
            # quota slot.
            await lifecycle.emit_session_started(params)
            now = _now_ms()
            self._carried.started_at_unix_ms = now
            self._carried.last_event_unix_ms = now
        else:
            self._carried = carried
            self._ledger, self._owed_since = _restored_ledger(carried)
        settings = config.get_app_settings()
        self._lifetime_deadline_unix_ms = self._carried.started_at_unix_ms + int(settings.lifetime_limit_seconds * 1000)
        self._idle_limit_ms = int(settings.idle_timeout_seconds * 1000)
        self._inbound_start = params.inbound_start
        self._reporter = _inbound_event_reporter(params)
        self._phase = WorkflowPhase.ACCEPTING_COMMANDS
        self._check_dropped_opener_later()
        try:
            await self._serve()
            if self._end is None:
                # Deliveries that wait for the lock are refused for now: the router delivers each to the next run.
                self._phase = WorkflowPhase.CONTINUING
                await workflows.workflow.wait_for_handlers()
        except asyncio.CancelledError:
            # A cancel of the workflow, as a served session takes it: a stop.
            self._stop()
        if self._end is None:
            # After the drain: a delivery refused as continuing meanwhile is owed.
            self._forget_expired_owed()
            _carry_ledger(self._carried, self._ledger, self._owed_since)
            workflows.workflow.continue_as_new(_continue_as_new_input(params, self._carried))
            raise RuntimeError("continue_as_new returned instead of restarting the Workflow")
        self._phase = WorkflowPhase.TERMINAL
        try:
            await workflows.workflow.wait_for_handlers()
            await temporalio.workflow.sleep(_END_GRACE)
        except asyncio.CancelledError:
            # A cancel while ending: the mailbox ends as it was ending, and still cancels its in-process session.
            pass
        await self._close()
        logger.info(
            "listen_mailbox_ended",
            session_id=self._session_id,
            termination_reason=self._end.value,
            end_cause=self._end_cause.value if self._end_cause is not None else None,
        )
        failed = self._end is wire.TerminationReason.FAILED
        return wire.SessionWorkflowOutput(
            termination_reason=self._end,
            end_cause=self._end_cause.value if self._end_cause is not None else None,
            final_message=_NOT_SERVED if failed else None,
            public_final_message=lifecycle.public_final_message(self._end, self._end_cause),
            # The one failure of a mailbox: no session opener in the process that took the open.
            failure_code=wire.SessionRuntimeFailureCode.INTERNAL_ERROR if failed else None,
        )

    async def _serve(self) -> None:
        """Wait for an end or for Continue-As-New, and end the mailbox at its idle or lifetime limit."""
        while self._end is None and not _continue_as_new_suggested():
            now = _now_ms()
            lifetime_left = self._lifetime_deadline_unix_ms - now
            idle_left = self._carried.last_event_unix_ms + self._idle_limit_ms - now
            if lifetime_left <= 0:
                self._end_at_limit(wire.SessionLimitCause.LIFETIME_LIMIT)
                return
            busy = self._busy()
            if idle_left <= 0 and not busy:
                last_event = self._carried.last_event_unix_ms
                running = await self._turn_running()
                if self._busy() or self._carried.last_event_unix_ms != last_event:
                    # An event came while the turn was read.
                    continue
                if running is None and not self._carried.turn_unread_at_idle_check:
                    self._carried.turn_unread_at_idle_check = True
                    self._carried.last_event_unix_ms = _now_ms()
                    continue
                self._carried.turn_unread_at_idle_check = False
                if running is None:
                    # Two failed reads in a row: the turn counts as ended, without the extra idle period a turn seen
                    # running at the last check gets.
                    self._carried.turn_ran_at_idle_check = False
                elif running or self._carried.turn_ran_at_idle_check:
                    self._carried.turn_ran_at_idle_check = bool(running)
                    self._carried.last_event_unix_ms = _now_ms()
                    continue
                self._end_at_limit(wire.SessionLimitCause.IDLE_LIMIT)
                return
            # An event resets the idle clock without waking this wait: the limit is read again when its timer fires,
            # or when the deliveries and the open in flight now are over.
            timeout = lifetime_left if busy else min(lifetime_left, idle_left)
            try:
                await workflows.workflow.wait_condition(
                    lambda: self._end is not None or _continue_as_new_suggested() or (busy and not self._busy()),
                    timeout=timedelta(milliseconds=max(timeout, 1)),
                )
            except TimeoutError:
                continue

    def _busy(self) -> bool:
        """Whether a delivery or the open of the in-process session is in flight: the mailbox is not idle."""
        return bool(self._inbound_keys_in_flight) or (self._opening is not None and not self._opening.done())

    @property
    def _admitted(self) -> bool:
        """Whether the in-process session took a prompt: the mailbox then has work, never ends on a dropped event, and
        a session missing at the next prompt was lost to a restart."""
        return self._carried.last_turn_id is not None

    async def _turn_running(self) -> bool | None:
        """Whether the last turn still runs in this process; None when its state could not be read."""
        if self._carried.last_turn_id is None:
            return False
        try:
            with workflows.run_activities_locally():
                return await local_turn_running(
                    MailboxTurnInput(mailbox_id=self._mailbox_id, turn_id=self._carried.last_turn_id)
                )
        except temporalio.exceptions.FailureError as error:
            if temporalio.exceptions.is_cancelled_exception(error):
                # A cancel of the workflow cancelled the read: it is the cancel, not a turn that could not be read.
                raise asyncio.CancelledError from error
            return None

    async def _close(self) -> None:
        opening = self._opening
        if opening is not None and not opening.done():
            # The open activity stops about a second after its cancel reaches the server, and the close waits for it
            # on the session's lock.
            opening.cancel()
            with contextlib.suppress(asyncio.CancelledError, temporalio.exceptions.FailureError):
                await opening
            with contextlib.suppress(asyncio.CancelledError):
                await temporalio.workflow.sleep(_CANCEL_SENT)
        try:
            with workflows.run_activities_locally():
                await close_local_session(MailboxCloseInput(mailbox_id=self._mailbox_id))
        except temporalio.exceptions.FailureError as error:
            # The mailbox ends all the same: its in-process session is the listener's to clean up now.
            logger.error(
                "listen_local_session_close_failed",
                session_id=self._session_id,
                error_type=type(error.cause or error).__name__,
                error_message=str(error.cause or error),
            )

    @workflows.workflow.update(name=wire.DELIVER_INBOUND_EVENT_UPDATE_NAME)
    async def deliver_inbound_event(self, delivery: InboundEventDelivery) -> JsonValue:
        """Run the handler of one of the agent's inbounds on one event, then send its prompt to the in-process session.

        Answers as a served session's Update does: ``INBOUND_HANDLER_FAILED`` when the handler failed, the
        validator's refusals for an undeclared inbound or an event already handled, and a ``session_busy`` refusal
        when the in-process session could not take the prompt yet. A session that could not be opened, or did not
        answer, is busy too, not a handler failure: the router delivers the event again. A session that ended in the
        listener's process ends the mailbox, and the event is refused with ``session_not_accepting_commands``.
        """
        while self._phase is WorkflowPhase.STARTING:
            await workflows.workflow.wait_condition(lambda: self._phase is not WorkflowPhase.STARTING)
        key = inbound_event_key(delivery.inbound_id, delivery.dedup_key)
        self._inbound_keys_in_flight.append(key)
        refused_for_now = False
        try:
            return await self._deliver(delivery)
        except ApplicationError as error:
            refused_for_now = error.message == wire.SessionCommandVerdictReason.SESSION_BUSY.value
            if error.type == COMMAND_UPDATE_REFUSED_ERROR_TYPE:
                # As a served session: every refusal of an event not handled is owed a redelivery, busy or continuing.
                self._owe(key)
            raise
        finally:
            self._inbound_keys_in_flight.remove(key)
            if not refused_for_now:
                # A delivery refused for now did nothing: a session that never opens still ends at the idle limit.
                self._carried.last_event_unix_ms = _now_ms()
                self._carried.turn_ran_at_idle_check = False
                # A turn read that failed before the event no longer counts: the next check reads afresh.
                self._carried.turn_unread_at_idle_check = False
            self._check_dropped_opener_later()

    async def _deliver(self, delivery: InboundEventDelivery) -> JsonValue:
        key = inbound_event_key(delivery.inbound_id, delivery.dedup_key)
        carried = self._carried
        ledger = self._ledger
        async with self._lock:
            known = ledger.known(key)
            if known != "new":
                # Accepted while an earlier delivery of the event ran, which answered for it: answer as it did.
                logger.info("inbound_event_duplicate", inbound_id=delivery.inbound_id, dedup_key=delivery.dedup_key)
                if known == "failed":
                    raise inbound_handlers.inbound_handler_failed()
                return None
            # Before the refusal: a delivery refused for now is still the opening event when the router delivers it
            # again.
            opener = ledger.take_opener(self._inbound_start, delivery)
            self._refuse_unless_accepting()
            # As a served session: the opening event was dropped and no prompt was taken, so this event is handled as
            # the first of a new session, which the router would start once this one ended. The handler gets
            # starts_session and an empty state, and an inbound with per(..., create=False) drops the event.
            unopened = ledger.unopened(opener=opener, has_work=self._admitted)
            if unopened:
                logger.info(
                    "inbound_event_in_unopened_session",
                    session_id=self._session_id,
                    inbound_id=delivery.inbound_id,
                    dedup_key=delivery.dedup_key,
                )
                if carried.state is not None:
                    carried.state = {}
            try:
                outcome = await inbound_handlers.run_handler_locally(
                    inbound_handlers.InboundHandlerInput(
                        workflow_name=type(self)._registry_name,
                        delivery=delivery,
                        state=carried.state,
                        starts_session=opener or unopened,
                    )
                )
            except temporalio.exceptions.FailureError as error:
                if temporalio.exceptions.is_cancelled_exception(error):
                    raise
                self._log_failure("inbound_handler_failed", delivery, error)
                self._report(delivery, opener, inbound_handlers.inbound_handler_failure_result(error))
                ledger.fail(key, opener=opener)
                raise inbound_handlers.inbound_handler_failed() from None
            # A stop or Continue-As-New may have come while the handler ran: the router delivers the event again, to
            # the next session or run, which runs the handler again.
            self._refuse_unless_accepting()
            detail = channels_local.too_large(outcome)
            step = after_handler(prompt=outcome.prompt, too_large=detail is not None)
            if isinstance(step, DropEvent):
                if step.keeps_state and outcome.state is not None:
                    carried.state = outcome.state
                self._dropped(delivery, key, opener, detail=detail, result=step.result)
                return None
            applied = await self._apply(delivery, step.prompt, outcome.context)
            if applied.result == "ended":
                if self._end is None:
                    logger.warning("listen_local_session_ended", session_id=self._session_id)
                    self._stop()
                raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)
            if applied.result != "admitted":
                # The state stays as it was, as a served session gives it back for a refused prompt.
                refused = after_refusal(_APPLY_REFUSALS[applied.result])
                if isinstance(refused, DropEvent):
                    self._dropped(delivery, key, opener, detail=applied.detail, result=refused.result)
                    return None
                # Nothing kept: the next delivery runs the handler again, from the state it had.
                raise command_update_refused(refused.reason)
            if outcome.state is not None:
                carried.state = outcome.state
            ledger.record(key)
            carried.last_turn_id = applied.turn_id
            self._report(delivery, opener, "handled", turn_id=applied.turn_id)
            logger.info(
                "listen_prompt_admitted",
                session_id=self._session_id,
                inbound_id=delivery.inbound_id,
                dedup_key=delivery.dedup_key,
                turn_id=applied.turn_id,
            )
            return None

    async def _apply(self, delivery: InboundEventDelivery, prompt: str, context: str | None) -> MailboxApplyResult:
        """Send the prompt to the in-process session, opening it first when this process holds none.

        The open runs on while the delivery waits for it no longer than ``_OPEN_WAIT``: the router's call ends at 20 s,
        so a slower open answers busy, and the router's next delivery finds the session open, or still opening.
        """
        request = MailboxApplyInput(mailbox_id=self._mailbox_id, delivery=delivery, prompt=prompt, context=context)
        stage = "apply"
        try:
            opening = self._opening
            if opening is None or opening.done():
                # While the session opens, the apply would wait for the open on the session's lock: skipped.
                with workflows.run_activities_locally():
                    applied = await apply_to_local_session(request)
                if applied.result != "unopened":
                    return applied
                # A stop, a limit or Continue-As-New may have come while the apply ran: an ending mailbox may already
                # have closed, and would never close a session opened now.
                self._refuse_unless_accepting()
                opening = self._opening = asyncio.create_task(self._open())
                opening.add_done_callback(self._open_ended)
            stage = "open"
            try:
                await workflows.workflow.wait_condition(
                    lambda: opening.done() or self._end is not None, timeout=_OPEN_WAIT
                )
            except TimeoutError:
                logger.info("listen_local_session_opening", session_id=self._session_id, dedup_key=delivery.dedup_key)
                return MailboxApplyResult(result="busy")
            if not opening.done():
                return MailboxApplyResult(result="ended")
            await opening
        except ApplicationError:
            # The mailbox's own refusal above, not a failed apply or open.
            raise
        except temporalio.exceptions.FailureError as error:
            return self._not_applied(delivery, error, stage)
        # A stop, a limit or Continue-As-New may have come while the session opened: the router delivers the event
        # again, to the next session or run.
        self._refuse_unless_accepting()
        try:
            with workflows.run_activities_locally():
                return await apply_to_local_session(request)
        except temporalio.exceptions.FailureError as error:
            return self._not_applied(delivery, error, "apply")

    def _not_applied(
        self, delivery: InboundEventDelivery, error: temporalio.exceptions.FailureError, stage: str
    ) -> MailboxApplyResult:
        if temporalio.exceptions.is_cancelled_exception(error):
            raise error
        self._log_failure("listen_prompt_not_applied", delivery, error, stage=stage)
        if _not_served(error):
            # No later delivery opens a session either: the mailbox fails, and the router's next event of the key
            # starts another, as after a served session that failed. A stop or a limit that came in the same
            # activation keeps its end.
            if self._end is None:
                self._end = wire.TerminationReason.FAILED
            return MailboxApplyResult(result="ended")
        return MailboxApplyResult(result="busy")

    def _open_ended(self, opening: asyncio.Task[None]) -> None:
        """Log an open that failed after its delivery stopped waiting for it, which nothing awaits any more: the next
        delivery opens again."""
        if opening.cancelled():
            return
        error = opening.exception()
        if error is not None:
            logger.warning(
                "listen_local_session_open_failed",
                session_id=self._session_id,
                error_type=type(getattr(error, "cause", None) or error).__name__,
                error_message=str(getattr(error, "cause", None) or error),
            )

    async def _open(self) -> None:
        await open_local_session(
            MailboxOpenInput(
                workflow_name=type(self)._registry_name,
                mailbox_id=self._mailbox_id,
                session_id=self._session_id,
                lost=self._admitted,
            )
        )
        # The open counts as activity: the router's next delivery, a minute later, finds the session open.
        self._carried.last_event_unix_ms = _now_ms()

    @deliver_inbound_event.validator  # type: ignore[attr-defined] # Temporal's update handler, typed as a Callable by the Workflow SDK
    def _validate_inbound_event(self, delivery: InboundEventDelivery) -> None:
        # As a served session's validator: a refused event stays out of history.
        inbound_handlers.refuse_known_delivery(
            delivery,
            inbound_ids=type(self)._inbound_ids,
            ledger=self._ledger,
        )
        if self._phase is WorkflowPhase.CONTINUING:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        if self._phase is WorkflowPhase.TERMINAL or self._end is not None:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)

    @workflows.workflow.update(name="submit_command_for_verdict")
    async def submit_command_for_verdict(self, command: wire.SessionWorkflowCommand) -> wire.SessionCommandVerdict:
        """Take a stop, which ends the mailbox; refuse anything else."""
        if isinstance(command, wire.SystemCommand):
            if command.action != "stop":
                # No turn of the mailbox runs: the in-process session's turns are the listener's.
                return wire.SessionCommandVerdict(accepted=False, reason=wire.SessionCommandVerdictReason.STALE_TURN)
            if self._end not in (None, wire.TerminationReason.STOPPED):
                return wire.SessionCommandVerdict(
                    accepted=False, reason=wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS
                )
            self._stop()
            return wire.SessionCommandVerdict(accepted=True)
        return wire.SessionCommandVerdict(
            accepted=False, reason=wire.SessionCommandVerdictReason.MESSAGE_REJECTED, message=_LISTENING
        )

    @workflows.workflow.signal(name="submit_command")
    async def submit_command(self, command: wire.SessionWorkflowCommand) -> None:
        if isinstance(command, wire.SystemCommand) and command.action == "stop":
            self._stop()
            return
        logger.info("listen_mailbox_command_ignored", session_id=self._session_id, command_type=command.type)

    @workflows.workflow.update(name="admit_command")
    async def admit_command(self, request: SendCommandRequest) -> SessionCommandResult:
        # A session's message to another: the mailbox's conversation is the listener's, so it takes none.
        raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)

    @workflows.workflow.update(name=wire.SEND_MESSAGE_UPDATE_NAME)
    async def send_message(self, message: SendMessageInput) -> wire.SessionMessageVerdict:
        return _refuse_message()

    @workflows.workflow.update(name=wire.START_TURN_UPDATE_NAME)
    async def start_turn(self, message: StartTurnInput) -> wire.SessionMessageVerdict:
        return _refuse_message()

    @workflows.workflow.update(name=wire.STEER_TURN_UPDATE_NAME)
    async def steer_turn(self, message: SteerTurnInput) -> wire.SessionMessageVerdict:
        return _refuse_message()

    @workflows.workflow.update(name=wire.SUBMIT_CALLBACK_RESULT_UPDATE_NAME)
    async def submit_callback_result(
        self,
        sealed_or_plain: Annotated[
            harness_session.EncryptedCallbackResult | harness_session.CallbackResult,
            Field(union_mode="left_to_right"),
        ],
    ) -> wire.SessionCommandVerdict:
        return wire.SessionCommandVerdict(accepted=False, reason=wire.SessionCommandVerdictReason.CALLBACK_UNKNOWN)

    @workflows.workflow.update(name=wire.UPSERT_INSTRUCTIONS_UPDATE_NAME)
    async def upsert_instructions(self, change: UpsertInstructionsInput) -> wire.SessionCommandVerdict:
        return _refuse_instructions()

    @workflows.workflow.update(name=wire.DELETE_INSTRUCTIONS_UPDATE_NAME)
    async def delete_instructions(self, change: DeleteInstructionsInput) -> wire.SessionCommandVerdict:
        return _refuse_instructions()

    def _stop(self) -> None:
        if self._end is None:
            logger.info("listen_mailbox_stop_requested", session_id=self._session_id)
            self._end = wire.TerminationReason.STOPPED

    def _end_at_limit(self, cause: wire.SessionLimitCause) -> None:
        if self._end is not None:
            # The end that came first stands, as a stop's does.
            return
        logger.info("listen_mailbox_limit_reached", session_id=self._session_id, end_cause=cause.value)
        self._end = wire.TerminationReason.STOPPED
        self._end_cause = cause

    def _refuse_unless_accepting(self) -> None:
        if self._phase is WorkflowPhase.CONTINUING:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_CONTINUING)
        if self._phase is not WorkflowPhase.ACCEPTING_COMMANDS or self._end is not None:
            raise command_update_refused(wire.SessionCommandVerdictReason.SESSION_NOT_ACCEPTING_COMMANDS)

    def _dropped(
        self,
        delivery: InboundEventDelivery,
        key: str,
        opener: bool,
        *,
        detail: str | None,
        result: telemetry.InboundEventResult,
    ) -> None:
        logger.info(
            "inbound_event_dropped",
            session_id=self._session_id,
            inbound_id=delivery.inbound_id,
            dedup_key=delivery.dedup_key,
            detail=detail,
        )
        self._report(delivery, opener, result)
        self._ledger.drop(key, opener=opener)

    def _owe(self, key: str) -> None:
        """Owe a delivery to an event refused for now, from its first refusal on: the router's redeliveries of it end
        ``_OWED_FOR`` after that, whatever the refusals in between."""
        owed = self._ledger.inbound_redeliveries_owed
        if key in owed:
            return
        self._ledger.owe(key)
        if key in owed:
            self._owed_since[key] = _now_ms()
        # Past the ledger's window, the oldest owed keys left it.
        for gone in self._owed_since.keys() - set(owed):
            del self._owed_since[gone]

    def _check_dropped_opener_later(self) -> None:
        """After a dropped opening event, check a Workflow Task later whether the mailbox ends on it, as a served
        session does: a delivery accepted in the Task that records the drop is in flight by then."""
        if self._ledger.opener_drop_pending and self._admitted:
            # The opening event was dropped once a prompt was taken, as after a busy first delivery: the mailbox has
            # its session, and ends at its limits only.
            self._ledger.opener_drop_pending = False
        if not self._ledger.opener_drop_pending or (
            self._opener_drop_check is not None and not self._opener_drop_check.done()
        ):
            return
        self._opener_drop_check = asyncio.create_task(self._end_on_dropped_opener_after_grace())

    async def _end_on_dropped_opener_after_grace(self) -> None:
        while True:
            await temporalio.workflow.sleep(_END_GRACE)
            owed_for = self._owed_for_ms()
            if owed_for <= 0 or self._end is not None:
                break
            with contextlib.suppress(TimeoutError):
                await workflows.workflow.wait_condition(
                    lambda: self._owed_for_ms() <= 0 or self._end is not None,
                    timeout=timedelta(milliseconds=owed_for),
                )
        self._end_on_dropped_opener()

    def _owed_for_ms(self) -> int:
        """How long the oldest event refused for now stays owed, or 0 when none is: an event owed longer than
        ``_OWED_FOR`` is one the router gave up on."""
        now = _now_ms()
        window = int(_OWED_FOR.total_seconds() * 1000)
        return max(
            (self._owed_since.get(key, now - window) + window - now for key in self._ledger.inbound_redeliveries_owed),
            default=0,
        )

    def _forget_expired_owed(self) -> None:
        """Owe no delivery to the events the router gave up on (``_OWED_FOR``), so they neither hold the mailbox open
        nor are carried across Continue-As-New."""
        now = _now_ms()
        window = int(_OWED_FOR.total_seconds() * 1000)
        for key in list(self._ledger.inbound_redeliveries_owed):
            if self._owed_since.get(key, now - window) + window <= now:
                self._ledger.forget_owed(key)
        for gone in self._owed_since.keys() - set(self._ledger.inbound_redeliveries_owed):
            del self._owed_since[gone]

    def _end_on_dropped_opener(self) -> None:
        """End as completed when the router's event was dropped before any prompt, once no other delivery is in
        flight and none refused for now is owed, so the router's key is free for the next event. Its one caller waits
        first until no event refused for now is owed (for ``_OWED_FOR``).

        Only completed, never stopped or failed: the router then reads a later delivery of that event as delivered.
        """
        self._forget_expired_owed()
        if (
            self._ledger.opener_drop_pending
            and not self._admitted
            and not self._ledger.holds_session_open(self._inbound_keys_in_flight)
            and self._end is None
            and self._phase is WorkflowPhase.ACCEPTING_COMMANDS
        ):
            logger.info("inbound_session_ended_on_dropped_first_event", session_id=self._session_id)
            self._end = wire.TerminationReason.COMPLETED

    def _log_failure(
        self,
        event: str,
        delivery: InboundEventDelivery,
        error: temporalio.exceptions.FailureError,
        *,
        stage: str | None = None,
    ) -> None:
        logger.error(
            event,
            session_id=self._session_id,
            workflow_name=type(self)._registry_name,
            inbound_id=delivery.inbound_id,
            dedup_key=delivery.dedup_key,
            stage=stage,
            error_type=type(error.cause or error).__name__,
            error_message=str(error.cause or error),
        )

    def _report(
        self,
        delivery: InboundEventDelivery,
        opener: bool,
        result: telemetry.InboundEventResult,
        *,
        turn_id: str | None = None,
    ) -> None:
        if self._reporter is not None:
            self._reporter.report(delivery, is_session_opener=opener, result=result, turn_id=turn_id)


def _refuse_message() -> wire.SessionMessageVerdict:
    return wire.SessionMessageVerdict(
        accepted=False, reason=wire.SessionCommandVerdictReason.MESSAGE_REJECTED, message=_LISTENING
    )


def _refuse_instructions() -> wire.SessionCommandVerdict:
    return wire.SessionCommandVerdict(
        accepted=False, reason=wire.SessionCommandVerdictReason.INSTRUCTIONS_REJECTED, message=_LISTENING
    )


def _not_served(error: temporalio.exceptions.FailureError) -> bool:
    # The open fails as an ``ActivityError`` around the activity's ``ApplicationError``.
    return isinstance(error.cause, ApplicationError) and error.cause.type == _NOT_SERVED_ERROR_TYPE


# What an apply that did not admit the prompt tells the ledger's ``after_refusal``: a busy session or one not open yet
# takes the event at its next delivery; one that refused the prompt never does.
_APPLY_REFUSALS: Final[dict[str, wire.SessionCommandVerdictReason]] = {
    "busy": wire.SessionCommandVerdictReason.SESSION_BUSY,
    "unopened": wire.SessionCommandVerdictReason.SESSION_BUSY,
    "refused": wire.SessionCommandVerdictReason.MESSAGE_REJECTED,
}


def _restored_ledger(carried: MailboxState) -> tuple[InboundLedger, dict[str, int]]:
    """The ledger a run carried, and when each event it owes was first refused."""
    ledger = InboundLedger(
        handled_inbound_events=list(carried.handled_inbound_events),
        failed_inbound_events=list(carried.failed_inbound_events),
        opener_dedup_key=carried.opener_dedup_key,
        opener_drop_pending=carried.opener_drop_pending,
        inbound_redeliveries_owed=list(carried.inbound_redeliveries_owed_since_unix_ms),
    )
    return ledger, dict(carried.inbound_redeliveries_owed_since_unix_ms)


def _carry_ledger(carried: MailboxState, ledger: InboundLedger, owed_since: dict[str, int]) -> None:
    """Write the ledger into what the mailbox carries across Continue-As-New: only the keys it still owes. A key with
    no first refusal counts as expired, as ``_owed_for_ms`` counts it."""
    carried.handled_inbound_events = list(ledger.handled_inbound_events)
    carried.failed_inbound_events = list(ledger.failed_inbound_events)
    carried.opener_dedup_key = ledger.opener_dedup_key
    carried.opener_drop_pending = ledger.opener_drop_pending
    carried.inbound_redeliveries_owed_since_unix_ms = {
        key: owed_since[key] for key in ledger.inbound_redeliveries_owed if key in owed_since
    }


def _now_ms() -> int:
    return int(workflows.workflow.now().timestamp() * 1000)


def _refused_start(params: wire.SessionWorkflowStartInput, inbound_ids: frozenset[str]) -> str | None:
    """Why a mailbox refuses a start, or None for a start the router made for an event of one of the agent's
    inbounds."""
    if (
        params.inbound_start is None
        or params.inbound_start.inbound_id not in inbound_ids
        or params.initial_turn is not None
        or params.initial_command is not None
        or params.child_session is not None
    ):
        return _NOT_ROUTED
    return None


def _inbound_event_reporter(params: wire.SessionWorkflowStartInput) -> usage_telemetry.InboundEventReporter | None:
    """What reports each event's outcome, as a served session's, unless telemetry is off."""
    if not config.get_app_settings().telemetry_enabled or params.agent_name is None:
        return None
    attribution = usage_telemetry.completion_attribution(
        session_id=str(params.session_id),
        # Never the start input's principal, which the caller writes: the in-process session has no attested caller.
        principal=None,
        agent_id=params.agent_id,
        application_id=params.application_id,
        correlation_id=params.correlation_id,
    )
    return usage_telemetry.InboundEventReporter(attribution, agent_name=params.agent_name)


def _carried_state(params: wire.SessionWorkflowStartInput) -> MailboxState | None:
    if not continuation.is_genuine_continuation() or not isinstance(params.app_context, dict):
        return None
    carried = params.app_context.get("continue_as_new")
    state = carried.get(MAILBOX_STATE_KEY) if isinstance(carried, dict) else None
    if state is None:
        return None
    try:
        return validate_saved_state(MailboxState, state)
    except ValidationError as error:
        raise ApplicationError(
            "Mailbox state cannot be restored by this SDK version",
            type=continuation.INCOMPATIBLE_CONTINUATION_ERROR_TYPE,
            non_retryable=True,
        ) from error


def _continue_as_new_input(
    params: wire.SessionWorkflowStartInput, state: MailboxState
) -> wire.SessionWorkflowStartInput:
    app_context = dict(params.app_context) if isinstance(params.app_context, dict) else {}
    raw_carried = app_context.get("continue_as_new")
    carried = dict(raw_carried) if isinstance(raw_carried, dict) else {}
    carried[MAILBOX_STATE_KEY] = state.model_dump(mode="json")
    app_context["continue_as_new"] = carried
    return params.model_copy(update={"app_context": app_context})


def _continue_as_new_suggested() -> bool:
    try:
        return workflows.workflow.should_continue_as_new()
    except Exception:
        return False


def build_mailbox_workflow_class(*, agent_name: str, channels: Channels | None, open_session: SessionOpener) -> type:
    """Build the mailbox workflow of the agent registered as ``agent_name``, named ``mailbox_workflow_name``, for its
    ``channels``, opening its in-process sessions with ``open_session``, such as the agent's ``start_session``.

    The worker that serves it runs ``MAILBOX_ACTIVITIES``, in the process the sessions run in.
    """
    if worker_content_key() is not None:
        # Its activities carry an event's prompt and state in plain: an encrypted Session takes no inbound event.
        raise AgentProjectError(
            "channels.listen() serves an agent's inbound events, which encrypted Sessions do not take: "
            "unset AGENTS_SDK_ENCRYPTION_KEY to listen."
        )
    name = mailbox_workflow_name(agent_name)
    _openers[name] = open_session
    # Its inbounds as this agent's (``Inbound._for_agent``): a GitHub built-in drops what this agent marked.
    channels = None if channels is None else channels._for_agent(agent_name)
    inbound_ids = inbound_handlers.register_inbounds(name, channels, agent_name=agent_name)

    async def run(self: _ListenMailboxWorkflow, params: wire.SessionWorkflowStartInput) -> wire.SessionWorkflowOutput:
        return await self._run(params)

    run.__name__ = "run"
    run.__qualname__ = "ListenMailboxWorkflow.run"
    cls = type(
        "ListenMailboxWorkflow",
        (_ListenMailboxWorkflow,),
        {
            "run": workflows.workflow.entrypoint(run),
            "__plugin_metadata__": {"tags": [_AGENT_WORKFLOW_TAG]},
            "_inbound_ids": inbound_ids,
            "_registry_name": name,
        },
    )
    return workflows.workflow.define(
        name=name,
        enforce_determinism=False,
        execution_timeout=config.get_app_settings().execution_timeout,
    )(cls)


__all__ = [
    "MAILBOX_ACTIVITIES",
    "MAILBOX_APPLY_ACTIVITY_NAME",
    "MAILBOX_CLOSE_ACTIVITY_NAME",
    "MAILBOX_OPEN_ACTIVITY_NAME",
    "MAILBOX_STATE_KEY",
    "MailboxApplyInput",
    "MailboxApplyResult",
    "MailboxCloseInput",
    "MailboxOpenInput",
    "MailboxState",
    "SessionOpener",
    "apply_to_local_session",
    "build_mailbox_workflow_class",
    "close_local_session",
    "mailbox_workflow_name",
    "open_local_session",
]
