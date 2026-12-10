"""Log what a Session does with other agents: each `agents.*` call, each input another agent
sends it, and each child result it delivers.

A Session's history shows these as tool calls and messages, but a worker's log showed nothing of
them, so a subagent that never answered, or answered its parent with an error, left no trace an
operator could search. Each line names agents, Sessions, Turns and codes, never a message, a tool
argument, an output or an error's text, which can echo what the model wrote. Agent paths are
logged as the Session recorded them: they hold the names the model gave its children, which have no
length limit, so a logged path keeps its first 256 characters and the count of the rest. An
encrypted Session logs no agent path at all: the name can hold the user's text. The Harness
logger drops the lines while a Workflow replays, and binds the Session, Turn and Action ids in
scope. A line that cannot be built is dropped: a diagnostic never changes the Session.

A call is logged once its result is committed, with what the model receives, so a call that runs
again after a restore is still logged once. An abandoned call is logged once its cleanup is.

Levels: INFO for what the agents asked and got, including a refusal the model caused, such as a
name already taken; WARNING for what the platform failed to do, such as a child Session lost or a
delivery whose outcome is unknown; DEBUG for reads (`agents.list`) and for each delivered result.
A child's failed Turn is INFO on the parent, which only receives it: the child logs its failure
as `harness.turn_failed`. A child Session that ends while its Turn runs is a WARNING, since no
other line reports that Turn. DEBUG lines show where the host's logging lets them through, such
as a Workflows worker with `LOG_LEVEL=DEBUG`; a process that set up no logging shows only WARNING
and up.
A result whose delivery raised an unexpected error is logged as `agent_result_delivery_failed`,
at ERROR, with its traceback.
"""

from contextlib import suppress
from typing import Literal
from uuid import UUID

from ...agent_messages import AgentResultInput, AgentSessionEndedInput, EncryptedAgentInput
from ...core import protocol as core_protocol
from ...session_values import FailedTermination
from ..logging import bound_log_ids, failure_error_type, get_logger
from ..session.actions.models import ActionAbandonmentResult, ActionExecutionResult
from ..session.commands import (
    AgentMessageAccepted,
    AgentMessageCommand,
    InterruptTurnCommand,
    SessionCommandResult,
)
from ..session.state import PendingAction, RuntimeSessionState
from .child_operations.state import FailedChildTurn
from .models import (
    AgentMutationPhase,
    FailedChild,
    IdleChild,
    ProvisioningChild,
    RunningChild,
    SendMessageArguments,
    UnavailableChild,
    resolve_agent_path,
)

CHILD_OPERATION_EVENT = "harness.child_operation"
CHILD_OPERATION_ABANDONED_EVENT = "harness.child_operation_abandoned"
AGENT_INPUT_ADMITTED_EVENT = "harness.agent_input_admitted"
AGENT_RESULT_DELIVERED_EVENT = "harness.agent_result_delivered"
AGENT_RESULT_UNDELIVERABLE_EVENT = "harness.agent_result_undeliverable"

__all__ = [
    "AGENT_INPUT_ADMITTED_EVENT",
    "AGENT_RESULT_DELIVERED_EVENT",
    "AGENT_RESULT_UNDELIVERABLE_EVENT",
    "CHILD_OPERATION_ABANDONED_EVENT",
    "CHILD_OPERATION_EVENT",
    "log_agent_input_admitted",
    "log_agent_result_delivered",
    "log_agent_result_undeliverable",
    "log_child_operation",
    "log_child_operation_abandoned",
    "rejection_code",
]

logger = get_logger(__name__)

_AGENT_TOOLS = frozenset(
    {
        "agents.spawn",
        "agents.send_message",
        "agents.interrupt",
        "agents.list",
        "agents.list_configs",
    }
)
# Reads: they change nothing, and a model may call them often.
_READ_TOOLS = frozenset({"agents.list", "agents.list_configs"})
# Calls whose `agent_path` argument names the agent they reach.
_TARGETED_TOOLS = frozenset({"agents.send_message", "agents.interrupt"})
_KNOWN_CHILD = (RunningChild, IdleChild, FailedChild, UnavailableChild)
# A spawn's name has no length limit, and each line repeats the path that ends with it.
_LOGGED_PATH_CHARS = 256

# Refusals the model's own call caused: what it asked for is not allowed or does not exist. The
# model reads the reason and can act on it, so they are no platform failure. Any other code,
# including one added later, logs as a warning. These set log levels for tool results only:
# `turn_failures.py` classifies some of the same codes, for a failed Turn, as failures.
_MODEL_REFUSALS = frozenset(
    {
        "invalid_tool_call",
        "message_too_large",
        "subagent_concurrency_limit",
        "subagent_config_name_missing",
        "subagent_depth_limit",
        "subagent_name_conflict",
        # The recipient's input queue is full: backpressure the model can wait out and retry,
        # like the concurrency limit.
        "subagent_queue_full",
        "subagent_not_found",
        "subagent_not_running",
        "subagent_turn_ended",
        "subagent_type_not_found",
    }
)
# A message or interrupt to a path the tree does not allow, such as the sender's own: the model
# chose the path. On a spawn, the same codes mean the tree's configuration refused it.
_MESSAGE_REFUSALS = frozenset({"not_direct_child", "policy_rejected"})

type ChildOperationOutcome = Literal["ok", "queued", "refused", "failed", "unsettled"]


def log_child_operation(
    result: ActionExecutionResult,
    *,
    before: RuntimeSessionState,
    after: RuntimeSessionState,
    own_path: str,
    agent_paths_logged: bool,
) -> None:
    """Log one `agents.*` call this Session made, once its result is committed.

    ``before`` is the committed state the call ran against and ``after`` the one that stages its
    result: the result the model receives can differ from the call's, as when the child ended
    before its admission settled.
    """

    with suppress(Exception):
        action = _agent_action(before, result.action_id)
        if action is None:
            return
        staged = after.pending_command
        command = (
            staged.command
            if staged is not None and staged.action_id == result.action_id
            else result.command
        )
        tool = action.call.name
        phase = before.pending_agent_mutations.get(result.action_id)
        outcome = _child_operation_outcome(tool, command, result, phase)
        agent_path, child_session_id, config_name = _child_of(before, result, action, own_path)
        if agent_path is None and outcome in ("ok", "queued") and tool == "agents.send_message":
            # A parent or sibling: the Host admitted the path, so it names a real agent.
            agent_path = SendMessageArguments.model_validate(action.call.arguments).recipient_path(
                own_path
            )
        fields: dict[str, object] = {
            "tool": tool,
            "outcome": outcome,
            **_path_field("agent_path", agent_path, logged=agent_paths_logged),
            # A start the Host refused leaves the reserved id naming no Session.
            "child_session_id": None
            if child_session_id is None or result.child_start_refused
            else str(child_session_id),
        }
        if tool == "agents.spawn":
            fields["config_name"] = config_name
        if isinstance(command, core_protocol.ToolFailedEvent):
            error = command.result.error
            fields.update(
                code=error.code,
                retryable=error.retryable,
                error_type=failure_error_type(error),
            )
        # Logged after the commit, outside the Action's scope: bind its ids as it would.
        with bound_log_ids(turn_id=action.turn_id, action_id=action.action_id):
            if outcome in ("unsettled", "failed"):
                logger.warning(CHILD_OPERATION_EVENT, **fields)
            elif tool in _READ_TOOLS:
                logger.debug(CHILD_OPERATION_EVENT, **fields)
            else:
                logger.info(CHILD_OPERATION_EVENT, **fields)


def _agent_action(
    state: RuntimeSessionState, action_id: str
) -> core_protocol.RuntimeBuiltinToolCallAction | None:
    for pending in state.pending_actions:
        if pending.action.action_id == action_id:
            return _as_agent_action(pending.action)
    return None


def _as_agent_action(action: object) -> core_protocol.RuntimeBuiltinToolCallAction | None:
    if (
        isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
        and action.call.name in _AGENT_TOOLS
    ):
        return action
    return None


def _child_operation_outcome(
    tool: str,
    command: core_protocol.Event,
    result: ActionExecutionResult,
    phase: AgentMutationPhase | None,
) -> ChildOperationOutcome:
    if result.agent_delivery_unsettled:
        return "unsettled"
    if isinstance(command, core_protocol.ToolFailedEvent):
        code = command.result.error.code
        if code in _MODEL_REFUSALS or (code in _MESSAGE_REFUSALS and tool != "agents.spawn"):
            return "refused"
        # A call that sent nothing found its recipient already known lost, which was logged
        # when it was found. One that sent something found the loss now, though an interrupt
        # whose child ended while it waited also has the child's end logged, as an input.
        if code == "subagent_unavailable" and phase is None:
            return "refused"
        return "failed"
    if isinstance(command, core_protocol.ToolSucceededEvent):
        content = command.result.structured_content
        if isinstance(content, dict) and content.get("type") == "queued":
            return "queued"
    return "ok"


def _child_of(
    state: RuntimeSessionState,
    result: ActionExecutionResult | ActionAbandonmentResult | None,
    action: core_protocol.RuntimeBuiltinToolCallAction,
    own_path: str | None = None,
) -> tuple[str | None, UUID | None, str | None]:
    """The path, Session and configuration of the child the call reached, as this Session
    recorded them: never what the model wrote."""

    if result is not None:
        child = result.child_admission or result.child_unavailability
        if child is not None:
            return child.agent_path, child.session_id, child.config_name
    action_id = action.action_id
    for known in state.children.values():
        if isinstance(known, ProvisioningChild) and known.action_id == action_id:
            request = known.request
            return request.agent_path, request.session_id, request.config_name
    pending = state.pending_child_interrupts.get(action_id) or state.pending_child_messages.get(
        action_id
    )
    if pending is not None:
        known = state.children.get(pending.child_name)
        if isinstance(known, _KNOWN_CHILD):
            return known.agent_path, known.session_id, known.config_name
    if own_path is not None and action.call.name in _TARGETED_TOOLS:
        # A call refused before it reached its target: name the target only when it is a child
        # this Session recorded, never with the path as the model wrote it.
        written = action.call.arguments.get("agent_path")
        if isinstance(written, str):
            with suppress(ValueError):
                target = resolve_agent_path(own_path, written)
                for known in state.children.values():
                    if isinstance(known, _KNOWN_CHILD) and known.agent_path == target:
                        return known.agent_path, known.session_id, known.config_name
    return None, None, None


AbandonmentOutcome = Literal["admitted", "unavailable", "start_refused", "started_unused", "none"]


def log_child_operation_abandoned(
    result: ActionAbandonmentResult | None,
    *,
    pending: PendingAction,
    phase: AgentMutationPhase,
    before: RuntimeSessionState,
    agent_paths_logged: bool,
) -> None:
    """Log an abandoned `agents.*` call whose cleanup is committed.

    The model never sees an abandoned call's result, so this line is the only record of what
    the call left behind: a child admitted or lost, a start the Host refused, a child Session
    started that no task reached, or nothing. ``before`` is the state the cleanup ran against.
    """

    with suppress(Exception):
        # Core no longer holds an abandoned Action: its cleanup entry does.
        action = _as_agent_action(pending.action)
        if action is None:
            return
        outcome: AbandonmentOutcome = "none"
        if result is None:
            if phase == "start_session":
                outcome = "started_unused"
        elif result.child_admission is not None:
            outcome = "admitted"
        elif result.child_unavailability is not None or result.child_session_lost:
            outcome = "unavailable"
        elif result.child_start_refused:
            outcome = "start_refused"
        agent_path, child_session_id, _ = _child_of(before, result, action)
        fields: dict[str, object] = {
            "tool": action.call.name,
            "phase": phase,
            "outcome": outcome,
            **_path_field("agent_path", agent_path, logged=agent_paths_logged),
            "child_session_id": None if child_session_id is None else str(child_session_id),
        }
        with bound_log_ids(turn_id=action.turn_id, action_id=action.action_id):
            if outcome == "unavailable":
                logger.warning(CHILD_OPERATION_ABANDONED_EVENT, **fields)
            else:
                logger.info(CHILD_OPERATION_ABANDONED_EVENT, **fields)


def _path_field(key: str, path: str | None, *, logged: bool) -> dict[str, str | None]:
    """The log field of an agent path, or none for an encrypted Session."""

    return {key: _logged_path(path)} if logged else {}


def _logged_path(path: str | None) -> str | None:
    """``path``, or its first characters and how many were left out when it is too long."""

    if path is None or len(path) <= _LOGGED_PATH_CHARS:
        return path
    return f"{path[:_LOGGED_PATH_CHARS]}…(+{len(path) - _LOGGED_PATH_CHARS})"


def log_agent_input_admitted(
    command: AgentMessageCommand | InterruptTurnCommand,
    result: SessionCommandResult,
    *,
    failed_child_turn: FailedChildTurn | None,
    child_hold: bool,
    agent_paths_logged: bool,
) -> None:
    """Log an input another agent sent this Session, once this Session took it.

    A refused input is logged as `harness.command_refused`, and a redelivered agent message
    returns its receipt before admission, so each one is logged once; a parent's hold sent again
    is taken, and logged, again. ``failed_child_turn`` is the child Turn that a child Session's
    end fails (see ``child_turn_an_end_fails``). ``child_hold`` says the input is a parent's hold
    after a stop.
    """

    with suppress(Exception):
        fields: dict[str, object] = {}
        if isinstance(command, InterruptTurnCommand):
            fields.update(
                kind="hold" if child_hold else "interrupt",
                source_session_id=str(command.parent_session_id),
            )
        else:
            message = command.message
            if isinstance(message, EncryptedAgentInput):
                # Admission opens a sealed input first: one never reaches this line.
                return
            fields.update(
                kind=message.kind,
                source_session_id=str(message.source.session_id),
                caused_by_own_stop=command.parent_interruption_id is not None,
                **_path_field(
                    "source_agent_path", message.source.agent_path, logged=agent_paths_logged
                ),
            )
            if isinstance(message, AgentResultInput):
                termination = message.termination
                fields.update(
                    source_turn_id=message.source_turn_id, termination=termination.outcome
                )
                if isinstance(termination, FailedTermination):
                    fields["code"] = termination.error.code
            elif isinstance(message, AgentSessionEndedInput):
                fields.update(
                    code=message.error.code,
                    source_turn_id=None if failed_child_turn is None else failed_child_turn.turn_id,
                    ended_running_turn=failed_child_turn is not None and failed_child_turn.running,
                )
        if isinstance(result, AgentMessageAccepted):
            fields["disposition"] = result.disposition
        fields["turn_id"] = getattr(result, "turn_id", None)
        if failed_child_turn is not None:
            fields["error_type"] = fields.get("code")
            logger.warning(AGENT_INPUT_ADMITTED_EVENT, **fields)
        else:
            logger.info(AGENT_INPUT_ADMITTED_EVENT, **fields)


def log_agent_result_delivered(
    *, source_turn_id: str, recipient_session_id: UUID, operation_id: UUID
) -> None:
    """Log a child's result its parent took. The parent logs the same input at INFO."""

    with suppress(Exception):
        logger.debug(
            AGENT_RESULT_DELIVERED_EVENT,
            source_turn_id=source_turn_id,
            recipient_session_id=str(recipient_session_id),
            operation_id=str(operation_id),
        )


def log_agent_result_undeliverable(
    *,
    reason: str,
    source_turn_id: str,
    recipient_session_id: UUID,
    operation_id: UUID,
    code: str | None,
    parent_gone: bool,
) -> None:
    """Log a child's result its parent will never get.

    INFO when the parent Session is gone, as its end is logged there; WARNING otherwise.
    """

    with suppress(Exception):
        fields = {
            "reason": reason,
            "code": code,
            "error_type": code,
            "source_turn_id": source_turn_id,
            "recipient_session_id": str(recipient_session_id),
            "operation_id": str(operation_id),
        }
        if parent_gone:
            logger.info(AGENT_RESULT_UNDELIVERABLE_EVENT, **fields)
        else:
            logger.warning(AGENT_RESULT_UNDELIVERABLE_EVENT, **fields)


def rejection_code(rejection: core_protocol.CommandRejection) -> str:
    """The code of a refused command, as `harness.command_refused` logs it."""

    if isinstance(rejection, core_protocol.InvalidCommandRejection):
        return rejection.error.code
    return rejection.code
