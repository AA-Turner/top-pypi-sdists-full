"""Admit incoming agent input through the existing Session transaction.

`AgentInputAdmitter` holds the Session's fixed dependencies and idle-start policy once
at Runtime construction and owns recipient validation, disposition, capability context,
Core/public input, terminal facts, and parent interruption provenance. A child
result caused by the parent's own interruption reaches the parent like any other
result, but never starts its Turn: a stop must not start a Turn on its own output.
The end of a child Session fails the child Turn this Session still records
as running, as a failed result would; with no such Turn, it only marks the child
unavailable. The Runtime holds its input lock throughout admission, including the
soft capacity query, and schedules committed work afterward. Committed Core
transitions are returned so the Runtime can report the same observations as
for ordinary commands.

A child's message or result that starts a Turn is that Turn's context, not a user's
message: Core gets it as a notification and starts the Turn with an empty
`context_input`. Under the experimental `SubagentPolicy.hold_after_stop`, a Turn the
Runtime would start on its own waits instead after a controller's stop. It also waits once
the agent has started the operator's `max_automatic_turns` Turns on its own since its
controller's last input.
`AgentInputAdmitter` decides both for a child's input and for a background process's end.
"""

from collections.abc import Mapping
from typing import Literal, TypeGuard
from uuid import UUID

from ...agent_messages import (
    AgentCommandInput,
    AgentInput,
    AgentMessageInput,
    AgentResultInput,
    AgentSessionEndedInput,
    EncryptedAgentInput,
)
from ...core import protocol as core_protocol
from ...session_values import (
    CompletedTermination,
    FailedTermination,
    UnknownTermination,
    UnknownValue,
)
from ..errors import HarnessCommandRejectedError
from ..session.commands import (
    AgentMessageAccepted,
    AgentMessageCommand,
    ContextMessage,
    InterruptTurnCommand,
    SessionCommandAccepted,
    SessionCommandRejected,
    SessionCommandResult,
)
from ..session.determinism import DeterminismSource
from ..session.events.state import CompletionEventState, PublicAgentMessage
from ..session.intake import SessionCommandQueueFullError
from ..session.notices import capability_context_to_deliver
from ..session.state import IdleStartsState, PendingNotificationInput, pending_input_events
from ..session.transaction import (
    CommandReceiptCommit,
    CommandReceiptRetention,
    IdleStartHold,
    IdleStartKind,
    SessionTransaction,
)
from .child_operations.state import FailedChildTurn, child_turn_an_end_fails
from .control_plane import CountActiveRequest
from .execution import AgentRuntimeBinding
from .logs import log_agent_input_admitted
from .policy import concurrency_limit_message, is_child_path

type ProcessEndEntry = Literal["steer", "start", "pending"] | IdleStartHold


class AgentInputAdmitter:
    """Admits incoming agent commands and routes background process ends for one SessionRuntime.

    Constructed once per Runtime with the Session's fixed dependencies and idle-start
    configuration (`wakes_idle`, `max_automatic_turns`) so per-command admission does not
    drill session config on every call.
    """

    def __init__(
        self,
        *,
        binding: AgentRuntimeBinding | None,
        transaction: SessionTransaction,
        determinism: DeterminismSource,
        live_completions: Mapping[str, CompletionEventState],
        wakes_idle: bool,
        max_automatic_turns: int | None,
    ) -> None:
        self._binding = binding
        self._transaction = transaction
        self._determinism = determinism
        self._live_completions = live_completions
        self._wakes_idle = wakes_idle
        self._max_automatic_turns = max_automatic_turns

    def bind_agents(self, binding: AgentRuntimeBinding) -> None:
        """Install the Session's agent binding once the Host attaches it to the tree."""
        self._binding = binding

    async def admit_command(
        self,
        command: AgentMessageCommand | InterruptTurnCommand,
        *,
        receipt_key: str | None,
        receipt_retention: CommandReceiptRetention,
        intake_closed: bool = False,
    ) -> tuple[SessionCommandResult, list[core_protocol.SessionTransition]]:
        """Admit an agent's input or a parent's interruption.

        With ``intake_closed`` (the Session is stopping), a child's input that would wake
        this idle agent waits as pending instead: the child's result is kept, and no Turn
        starts. Under `SubagentPolicy.hold_after_stop`, a parent's interruption holds the
        Turns this agent would start on its own until the parent's next message. Each input
        taken is logged as `harness.agent_input_admitted`.
        """
        # Read before admission changes the state: the child Turn a child's end fails, which
        # `_admit` acts on and the log line names, and whether a parent's stop is a hold.
        failed_child_turn = (
            child_turn_an_end_fails(
                self._transaction.committed_state, command.message.source.session_id
            )
            if isinstance(command, AgentMessageCommand)
            and isinstance(command.message, AgentSessionEndedInput)
            else None
        )
        child_hold = isinstance(command, InterruptTurnCommand) and is_child_hold(command)
        result, transitions = await self._admit(
            command,
            receipt_key=receipt_key,
            receipt_retention=receipt_retention,
            intake_closed=intake_closed,
            failed_child_turn=failed_child_turn,
        )
        if not isinstance(result, SessionCommandRejected):
            log_agent_input_admitted(
                command,
                result,
                failed_child_turn=failed_child_turn,
                child_hold=child_hold,
                agent_paths_logged=self._binding is None or not self._binding.seals_content,
            )
        return result, transitions

    def process_end_entry(self, *, idle_starts_closed: bool) -> ProcessEndEntry:
        """Where a background process's end goes, by the same rule as a child's input.

        A running Turn takes it at its next model call. An idle agent starts a Turn on it
        only when `wakes_idle` (`builtins.wake_idle_on_commands`) is set and not while
        ``idle_starts_closed`` (the Session stops or ends). Otherwise it waits as pending
        for the agent's next Turn. A hold reason also waits as pending: in a tree, a stop
        holds the Turn the flag would start, and past `max_automatic_turns` the budget
        holds it.
        """
        if self._transaction.inspection.active_turn_id is not None:
            return "steer"
        if not self._wakes_idle or idle_starts_closed:
            return "pending"
        hold = self._idle_start_hold(self._transaction.committed_state.idle_starts)
        return hold if hold is not None else "start"

    def _idle_start_hold(self, state: IdleStartsState) -> IdleStartHold | None:
        """Why a Turn the Runtime would start on its own in this idle agent waits instead.

        Under `hold_after_stop`, a controller's stop comes first, so a held agent shows only
        the stop's notice. Otherwise the Turn waits once the agent has started
        `max_automatic_turns` Turns on its own since its controller's last input; None sets
        no budget.
        """
        hold_after_stop = self._binding is not None and self._binding.policy.hold_after_stop
        if hold_after_stop and state.held_by_interrupt:
            return "stop"
        if (
            self._max_automatic_turns is not None
            and state.automatic_turns >= self._max_automatic_turns
        ):
            return "budget"
        return None

    async def _admit(
        self,
        command: AgentMessageCommand | InterruptTurnCommand,
        *,
        receipt_key: str | None,
        receipt_retention: CommandReceiptRetention,
        intake_closed: bool,
        failed_child_turn: FailedChildTurn | None,
    ) -> tuple[SessionCommandResult, list[core_protocol.SessionTransition]]:
        if isinstance(command, InterruptTurnCommand):
            return await self._admit_parent_interruption(
                command,
                receipt_key=receipt_key,
                receipt_retention=receipt_retention,
            )
        binding = self._binding
        if binding is None or command.message.recipient.session_id != binding.topology.session_id:
            raise RuntimeError("Agent input requires the recipient's Runtime binding")
        assert receipt_key is not None
        if isinstance(command.message, EncryptedAgentInput):
            # The recipient's host decrypts a sealed input before its Runtime admits it.
            raise RuntimeError("An encrypted agent input must be opened before admission")
        ended: AgentSessionEndedInput | None = None
        allow_idle_wake = True
        if isinstance(command.message, AgentSessionEndedInput):
            ended = command.message
            if failed_child_turn is None:
                return await self._record_child_session_end(
                    ended,
                    receipt=CommandReceiptCommit(
                        key=receipt_key,
                        result=AgentMessageAccepted(turn_id=None, disposition="pending"),
                        retention=receipt_retention,
                    ),
                )
            # The host cannot know which child Turn was running; this Session can. Its model
            # and public history see an ordinary failed result for that Turn.
            if not failed_child_turn.running:
                allow_idle_wake = False
            message: AgentInput = AgentResultInput(
                message_id=ended.message_id,
                source=ended.source,
                recipient=ended.recipient,
                source_turn_id=failed_child_turn.turn_id,
                termination=FailedTermination(error=ended.error),
            )
        else:
            message = command.message
        # A parent-requested cancellation is an ordinary result: the parent sees it exactly
        # as when a client interrupted the child, though it starts no Turn. Only its retained
        # terminal fact keeps provenance.
        result, hold = await self._choose_admission(
            message,
            command.new_turn_id,
            binding,
            allow_idle_wake=allow_idle_wake,
            intake_closed=intake_closed,
            caused_by_own_stop=command.parent_interruption_id is not None,
        )
        if isinstance(result, SessionCommandRejected):
            return result, []
        is_result = isinstance(message, AgentResultInput)
        # A child's result carries no context: the next message the model gets delivers it.
        pending_context = (
            []
            if is_result
            else list(capability_context_to_deliver(self._transaction.committed_state).values())
        )
        from_parent = message.source.session_id == binding.topology.parent_session_id
        starts_turn = result.disposition == "started"
        core_commands = _build_core_inputs(
            message,
            command.task_context,
            result,
            pending_context,
            # A direct child's message or result is not the Turn's user input. Core renders
            # it from a notification, and an empty `context_input` starts the Turn, so a
            # `pre_agent_turn` Hook reads `input_kind` "context".
            context_turn=starts_turn and not from_parent,
        )
        # The parent's input lifts the hold its stop set, also when it waits as pending: the
        # parent's next input is what ends the hold.
        idle_start: IdleStartKind | None = None
        if from_parent:
            idle_start = "controller"
        elif starts_turn:
            idle_start = "automatic"
        if result.disposition == "pending":
            # Core gets this input with the batch that starts the next Turn, not between Turns.
            return await self._hold_pending_input(
                message,
                core_commands,
                receipt=CommandReceiptCommit(
                    key=receipt_key, result=result, retention=receipt_retention
                ),
                received_child_result=message
                if isinstance(message, AgentResultInput) and ended is None
                else None,
                received_parent_interruption_id=command.parent_interruption_id,
                ended_child_session=ended,
                idle_start_hold=hold,
                idle_start=idle_start,
            )
        if starts_turn:
            core_commands = [
                *pending_input_events(self._transaction.committed_state.pending_inputs),
                *core_commands,
            ]
        try:
            transitions = await self._transaction.apply_many(
                [(core_command, self._determinism.next()) for core_command in core_commands],
                command_receipt=CommandReceiptCommit(
                    key=receipt_key, result=result, retention=receipt_retention
                ),
                consume_capability_context_messages=bool(
                    pending_context and result.disposition != "pending"
                ),
                public_user_message=PublicAgentMessage(turn_id=result.turn_id, message=message),
                admitted_turn_id=result.turn_id if result.disposition == "started" else None,
                admitted_turn_genai_parent=(
                    command.genai_trace_parent if result.disposition == "started" else None
                ),
                # A parent's task or message starts a Turn below the sending Turn; any other
                # input, such as a child's result or message, starts its own root.
                admitted_turn_lineage=(command.turn_lineage or "unknown")
                if starts_turn and from_parent
                else "own_root",
                # A failed result made from a child's end records no terminal fact for the Turn.
                received_child_result=message
                if isinstance(message, AgentResultInput) and ended is None
                else None,
                received_parent_interruption_id=command.parent_interruption_id,
                ended_child_session=ended,
                consume_pending_inputs=starts_turn,
                idle_start=idle_start,
            )
        except HarnessCommandRejectedError as error:
            return SessionCommandRejected(turn_id=result.turn_id, rejection=error.rejection), []
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=result.turn_id, rejection=core_protocol.QueueFullRejection()
            ), []
        return result, transitions

    async def _hold_pending_input(
        self,
        message: AgentInput,
        core_commands: list[core_protocol.Event],
        *,
        receipt: CommandReceiptCommit,
        received_child_result: AgentResultInput | None,
        received_parent_interruption_id: UUID | None,
        ended_child_session: AgentSessionEndedInput | None,
        idle_start_hold: IdleStartHold | None,
        idle_start: IdleStartKind | None,
    ) -> tuple[SessionCommandResult, list[core_protocol.SessionTransition]]:
        """Keep an input no Turn takes now in the Runtime's state, for the next Turn's start."""
        [notification] = core_commands
        assert isinstance(notification, core_protocol.NotificationEvent)
        try:
            await self._transaction.hold_pending_inputs(
                [PendingNotificationInput(notification=notification.notification)],
                emitted_at=self._determinism.time_unix_ms(),
                command_receipt=receipt,
                public_message=PublicAgentMessage(turn_id=None, message=message),
                received_child_result=received_child_result,
                received_parent_interruption_id=received_parent_interruption_id,
                ended_child_session=ended_child_session,
                idle_start_hold=idle_start_hold,
                idle_start=idle_start,
            )
        except HarnessCommandRejectedError as error:
            return SessionCommandRejected(turn_id=None, rejection=error.rejection), []
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=None, rejection=core_protocol.QueueFullRejection()
            ), []
        return receipt.result, []

    async def _record_child_session_end(
        self,
        ended: AgentSessionEndedInput,
        *,
        receipt: CommandReceiptCommit,
    ) -> tuple[SessionCommandResult, list[core_protocol.SessionTransition]]:
        """Mark the child unavailable when no Turn of it runs: its last outcome already arrived."""
        try:
            await self._transaction.record_child_session_end(ended, command_receipt=receipt)
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=None, rejection=core_protocol.QueueFullRejection()
            ), []
        return receipt.result, []

    async def _admit_parent_interruption(
        self,
        command: InterruptTurnCommand,
        *,
        receipt_key: str | None,
        receipt_retention: CommandReceiptRetention,
    ) -> tuple[
        SessionCommandAccepted | SessionCommandRejected, list[core_protocol.SessionTransition]
    ]:
        binding = self._binding
        if binding is None or command.parent_session_id != binding.topology.parent_session_id:
            raise RuntimeError("A parent interruption requires the direct parent's identity")
        assert command.idempotency_key is not None
        hold_after_stop = command.idempotency_key if binding.policy.hold_after_stop else None
        if is_child_hold(command):
            # A held parent sends each child a stop that names no Turn: this agent and the
            # agents below it start none on their own until the parent's next message. The
            # child takes the hold; it is no refused stop.
            held = SessionCommandAccepted(turn_id=None)
            await self._transaction.hold_idle_starts(
                hold_after_stop,
                command_receipt=(
                    CommandReceiptCommit(key=receipt_key, result=held, retention=receipt_retention)
                    if receipt_key is not None
                    else None
                ),
            )
            return held, []
        if self._transaction.inspection.active_turn_id != command.turn_id:
            if hold_after_stop is not None and stale_stop_holds_idle_starts(
                self._transaction.inspection,
                self._transaction.committed_state.idle_starts,
                command.turn_id,
            ):
                # The parent's stop ends no Turn, but holds all the same, as a client's stale
                # stop does: when this agent is idle, or the Turn it names was the last before
                # one the Runtime started on its own. A Turn the parent started since lifts it.
                await self._transaction.hold_idle_starts(hold_after_stop)
            rejected = SessionCommandRejected(
                turn_id=command.turn_id,
                rejection=core_protocol.InvalidCommandRejection(
                    error=core_protocol.ProtocolError(
                        code="subagent_turn_ended",
                        message="The exact child Turn ended before interruption",
                        retryable=False,
                    )
                ),
            )
            return rejected, []
        result = SessionCommandAccepted(turn_id=command.turn_id)
        try:
            transitions = await self._transaction.apply_many(
                [
                    (
                        core_protocol.InterruptEvent(
                            expected_turn_id=command.turn_id, reason=command.reason
                        ),
                        self._determinism.next(),
                    )
                ],
                command_receipt=(
                    CommandReceiptCommit(
                        key=receipt_key, result=result, retention=receipt_retention
                    )
                    if receipt_key is not None
                    else None
                ),
                parent_interruption_id=UUID(command.idempotency_key),
                live_completions=self._live_completions,
                hold_after_stop=hold_after_stop,
            )
        except HarnessCommandRejectedError as error:
            return SessionCommandRejected(turn_id=command.turn_id, rejection=error.rejection), []
        except SessionCommandQueueFullError:
            return SessionCommandRejected(
                turn_id=command.turn_id, rejection=core_protocol.QueueFullRejection()
            ), []
        return result, transitions

    async def _choose_admission(
        self,
        message: AgentInput,
        new_turn_id: str,
        binding: AgentRuntimeBinding,
        *,
        allow_idle_wake: bool,
        intake_closed: bool,
        caused_by_own_stop: bool,
    ) -> tuple[AgentMessageAccepted | SessionCommandRejected, IdleStartHold | None]:
        """Start, steer, pending or a refusal for `message`, and why the Turn it would start
        waits, if it does."""
        active_turn_id = self._transaction.inspection.active_turn_id
        is_from_parent = message.source.session_id == binding.topology.parent_session_id
        if message.kind == "task" and not is_from_parent:
            # Only a Turn can receive a task, and only the direct parent can start one.
            return SessionCommandRejected(
                turn_id=new_turn_id,
                rejection=core_protocol.InvalidCommandRejection(
                    error=core_protocol.ProtocolError(
                        code="not_direct_child",
                        message="Only the direct parent can send a task",
                        retryable=False,
                    )
                ),
            ), None
        if message.kind == "task" and active_turn_id is not None:
            return SessionCommandRejected(
                turn_id=new_turn_id,
                rejection=core_protocol.InvalidStateRejection(
                    command_type="agent_message", state="running"
                ),
            ), None
        if active_turn_id is not None:
            return AgentMessageAccepted(turn_id=active_turn_id, disposition="steered"), None
        if not agent_input_can_start_turn(
            message, binding, wakes_idle=self._wakes_idle and allow_idle_wake
        ):
            return AgentMessageAccepted(turn_id=None, disposition="pending"), None
        if not is_from_parent:
            if caused_by_own_stop or intake_closed:
                # This agent's own stop of the child caused the result: starting a Turn on it
                # would undo the stop. A stopping agent starts no Turn either.
                return AgentMessageAccepted(turn_id=None, disposition="pending"), None
            hold = self._idle_start_hold(self._transaction.committed_state.idle_starts)
            if hold is not None:
                return AgentMessageAccepted(turn_id=None, disposition="pending"), hold
            # A child's input that wakes its idle parent is not held at the tree's child Turn
            # limit, which is soft: the count is read, no slot is taken. Holding the wake could
            # stall the tree, since the running children may be the ones waiting for this
            # parent's answer. So a woken parent below the root can take the tree over the limit.
            return AgentMessageAccepted(turn_id=new_turn_id, disposition="started"), None
        active = await binding.control_plane.count_active(
            CountActiveRequest(
                source_session_id=binding.topology.session_id,
                root_session_id=binding.topology.root_session_id,
                caller_agent_path=message.source.agent_path,
            )
        )
        if active.count >= binding.policy.concurrent_child_turn_limit:
            return SessionCommandRejected(
                turn_id=None,
                rejection=core_protocol.InvalidCommandRejection(
                    error=core_protocol.ProtocolError(
                        code="subagent_concurrency_limit",
                        message=concurrency_limit_message(
                            limit=binding.policy.concurrent_child_turn_limit,
                            running=active.count,
                            active_agent_paths=active.agent_paths,
                            caller_agent_path=message.source.agent_path,
                        ),
                        retryable=False,
                    )
                ),
            ), None
        return AgentMessageAccepted(turn_id=new_turn_id, disposition="started"), None


def agent_input_can_start_turn(
    message: AgentCommandInput, binding: AgentRuntimeBinding, *, wakes_idle: bool
) -> bool:
    """Whether this input starts a Turn in an idle recipient.

    From the direct parent: a task, or a message the tree's policy lets start an idle
    child. From a direct child, a message or a result, only when ``wakes_idle``, the
    recipient's experimental `builtins.wake_idle_on_commands`. A Session end counts as a
    result: it starts a Turn only when it fails a running child Turn, which admission checks.
    Any other input waits as pending for the recipient's next Turn. So does the result of a
    child the recipient stopped: the stop is itself a result, but it does not wake the
    recipient again, to avoid a loop. So does a child's input that the admitter holds after
    a stop or past `max_automatic_turns`. Admission checks both.
    """

    if _from_parent(message, binding):
        return _parent_message_starts_turn(message, binding)
    # The host builds `source` from its record of the sending Session, so the path names
    # the real sender.
    if not is_child_path(message.source.agent_path, binding.topology.agent_path):
        return False
    if isinstance(message, AgentMessageInput):
        return message.kind == "message" and wakes_idle
    return wakes_idle


def agent_input_refused_at_stop(message: AgentCommandInput, binding: AgentRuntimeBinding) -> bool:
    """Whether a stopping Session refuses this input, which would start a Turn in it while idle:
    a task from the direct parent, or a message the tree's policy lets start an idle child.

    A child's message or result is never refused, even when the experimental
    `builtins.wake_idle_on_commands` lets it start a Turn: the stopping Session keeps it as
    pending, so it is not lost.
    """

    return _from_parent(message, binding) and _parent_message_starts_turn(message, binding)


def _from_parent(
    message: AgentCommandInput, binding: AgentRuntimeBinding
) -> TypeGuard[AgentMessageInput]:
    return (
        isinstance(message, AgentMessageInput)
        and message.source.session_id == binding.topology.parent_session_id
    )


def _parent_message_starts_turn(message: AgentMessageInput, binding: AgentRuntimeBinding) -> bool:
    return message.kind == "task" or binding.policy.idle_message_starts == "direct_children"


CHILD_HOLD_TURN_PREFIX = "idle:"
"""A stop that names a Turn id with this prefix names no Turn: it is how a held parent holds its
child, or how a client stops an idle agent."""


def is_child_hold(command: InterruptTurnCommand) -> bool:
    """Whether a parent's stop is the hold a held parent sends its child: it names no Turn."""

    return command.turn_id.startswith(CHILD_HOLD_TURN_PREFIX)


def stale_stop_holds_idle_starts(
    inspection: core_protocol.SessionInspection, idle_starts: IdleStartsState, turn_id: str
) -> bool:
    """Whether a client's stop of `turn_id`, which ends no Turn, still holds the Turns the
    Runtime would start on its own, under `SubagentPolicy.hold_after_stop`.

    It does when the agent is idle. It also does when `turn_id` is Core's last finished Turn and
    the Turn that runs since is one the Runtime started on its own: the stop raced that start.
    That Turn runs on; the Turns the Runtime would start after it wait.
    """

    active_turn_id = inspection.active_turn_id
    if active_turn_id is None:
        return True
    return (
        turn_id != active_turn_id
        and turn_id == inspection.last_turn_id
        and idle_starts.last_turn_automatic
    )


def _build_core_inputs(
    message: AgentInput,
    task_context: core_protocol.AgentTaskContext | None,
    admission: AgentMessageAccepted,
    pending_context: list[ContextMessage],
    *,
    context_turn: bool,
) -> list[core_protocol.Event]:
    message_content: list[core_protocol.ContentBlock] = (
        []
        if isinstance(message, AgentResultInput)
        else [core_protocol.TextContentBlock(text=message.text)]
    )
    if isinstance(message, AgentResultInput):
        # The result request refuses an outcome this Runtime does not know.
        assert not isinstance(message.termination, UnknownTermination)
        # Core agent results carry no limit cause or retry flag; both stay on the public
        # termination. The cancel reason already names the limit for the model, and a
        # recipient agent reads the failure itself, not the client's retry hint.
        core_termination = message.termination.model_dump(
            by_alias=False, exclude={"cause": True, "error": {"retryable"}}
        )
        # A child on a newer build may end with a stop reason this build does not know. The
        # public result keeps it; Core reads the child's output as completed.
        if isinstance(message.termination, CompletedTermination) and isinstance(
            message.termination.stop_reason, UnknownValue
        ):
            core_termination["stop_reason"] = None
        termination = core_protocol.AgentResultTerminationAdapter.validate_python(core_termination)
        agent_context = core_protocol.AgentResultContext(
            sender_agent_path=message.source.agent_path, termination=termination
        )
        notification_source = core_protocol.AgentResultNotificationSource(
            sender_agent_path=message.source.agent_path, termination=termination
        )
    else:
        if message.kind == "task":
            assert task_context is not None
            agent_context = core_protocol.AgentTaskMessageContext(
                sender_agent_path=message.source.agent_path,
                context=task_context,
                content=message_content,
            )
        else:
            agent_context = core_protocol.AgentMessageContext(
                sender_agent_path=message.source.agent_path, content=message_content
            )
        notification_source = core_protocol.AgentMessageNotificationSource(
            sender_agent_path=message.source.agent_path
        )
    notification = core_protocol.NotificationEvent(
        notification=core_protocol.HarnessNotification(
            id=str(message.message_id),
            level="info",
            message="Agent input",
            source=notification_source,
            content=message_content,
        )
    )
    if admission.disposition == "pending":
        return [notification]
    assert admission.turn_id is not None
    context_events = [
        core_protocol.ContextMessageEvent(content=context.content) for context in pending_context
    ]
    if context_turn:
        # Empty content: the notification is the Turn's input, as when a process's end
        # starts a Turn.
        assert admission.disposition == "started"
        return [
            *context_events,
            notification,
            core_protocol.ContextInputEvent(turn_id=admission.turn_id, mode="queue"),
        ]
    return [
        *context_events,
        core_protocol.AgentMessageEvent(
            turn_id=admission.turn_id,
            mode="queue" if admission.disposition == "started" else "steer",
            message=agent_context,
            # Core holds a steer as a notification while the Turn's pre-agent Hook decides,
            # so a Hook that skips the Turn does not drop it.
            message_id=str(message.message_id) if admission.disposition == "steered" else None,
        ),
    ]
