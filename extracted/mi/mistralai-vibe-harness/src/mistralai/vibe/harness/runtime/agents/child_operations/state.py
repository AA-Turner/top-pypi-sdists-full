"""Apply child-operation changes to a transaction-owned draft.

Preparation, terminal precedence, and retirement share these retained records.
These functions never save state or keep a second copy of the aggregate.
"""

from dataclasses import dataclass
from uuid import UUID

from ....agent_messages import AgentResultInput, AgentSessionEndedInput
from ....core import protocol as core_protocol
from ....session_values import UnknownTermination
from ...session.actions.models import ActionAbandonmentResult, ActionExecutionResult
from ...session.state import PendingActionAbandonment, RuntimeSessionState
from ...tools.execution import tool_execution_result_to_core_event
from ...tools.models import build_tool_execution_failure
from ..models import (
    AgentMutationPhase,
    ChildTerminalFact,
    FailedChild,
    IdleChild,
    PendingChildInterrupt,
    PendingChildMessage,
    ProvisioningChild,
    RunningChild,
    UnavailableChild,
    UnconfirmedChild,
)

type ChildOperationPreparation = ProvisioningChild | PendingChildMessage | PendingChildInterrupt

# What the model reads once a spawn's child Session ended before it took its first message.
NO_NEW_AGENTS = (
    "Do not spawn again, under any name: a new spawn most likely fails the same way. "
    "Finish the task without new agents."
)


def spawn_ended_before_first_message(session_end_error: str | None) -> str:
    """What a spawn's tool call reads when its new child Session ended before its first message.

    Without the end's reason, the child's worker most often refused to start it: a served
    worker ends such a child at once and logs the reason only on its own side.
    """
    if session_end_error is None:
        return (
            "The new agent's Session ended before it took its first message, most often because "
            f"its worker refused to start it; the worker's log gives the reason. {NO_NEW_AGENTS}"
        )
    return (
        f"The new agent's Session ended before it took its first message. {NO_NEW_AGENTS} "
        f"{session_end_error}"
    )


def has_pending_child_operations(state: RuntimeSessionState) -> bool:
    return bool(
        state.pending_child_messages
        or state.pending_child_interrupts
        or state.pending_agent_mutations
    )


def retain_child_preparation(
    state: RuntimeSessionState, preparation: ChildOperationPreparation
) -> None:
    if isinstance(preparation, ProvisioningChild):
        if preparation.request.name in state.children:
            raise ValueError("Child alias is already reserved")
        state.children[preparation.request.name] = preparation
    elif isinstance(preparation, PendingChildMessage):
        state.pending_child_messages[preparation.action_id] = preparation
    else:
        state.pending_child_interrupts[preparation.action_id] = preparation


def record_agent_mutation(
    state: RuntimeSessionState, action_id: str, phase: AgentMutationPhase | None
) -> None:
    if phase is None:
        state.pending_agent_mutations.pop(action_id, None)
    else:
        state.pending_agent_mutations[action_id] = phase


def stage_child_operation_result(state: RuntimeSessionState, result: ActionExecutionResult) -> None:
    """Record the child effects of the Action result staged as ``state.pending_command``."""
    if result.child_admission is not None:
        ended = _record_child_admission(state, result.action_id, result.child_admission)
        if ended is not None:
            # The child Session ended before this admission settled, so the admitted Turn
            # never sends a result. The model learns it from this tool call instead.
            _fail_staged_tool_call(state, result.action_id, ended.error)
    if result.child_unavailability is not None:
        state.children[result.child_unavailability.name] = result.child_unavailability
    ended_spawn = _ended_spawn(state, result.action_id)
    if ended_spawn is not None:
        # The child Session ended while the spawn sent its first message, so that message
        # failed too, whatever its delivery says. The end's reason is the one the model needs.
        _fail_staged_tool_call(
            state, result.action_id, spawn_ended_before_first_message(ended_spawn)
        )
    # The child's end settles an unanswered delivery: its Session existed and ended, so
    # nothing is left to resend.
    if result.agent_delivery_unsettled and ended_spawn is None:
        if result.action_id not in state.pending_agent_mutations:
            raise RuntimeError("Unsettled agent delivery has no entered mutation")
        pending = next(
            pending
            for pending in state.pending_actions
            if pending.action.action_id == result.action_id
        )
        state.abandonment_outbox.append(PendingActionAbandonment(pending=pending))
    else:
        _retire_child_preparation(
            state,
            result.action_id,
            start_refused=result.child_start_refused,
            session_lost=result.child_session_lost,
            settling=False,
        )


def settle_child_operation_abandonment(
    state: RuntimeSessionState, action_id: str, result: ActionAbandonmentResult | None
) -> None:
    if result is not None:
        if result.child_admission is not None:
            _record_child_admission(state, action_id, result.child_admission)
        if result.child_unavailability is not None:
            state.children[result.child_unavailability.name] = result.child_unavailability
    _retire_child_preparation(
        state,
        action_id,
        start_refused=result is not None and result.child_start_refused,
        session_lost=result is not None and result.child_session_lost,
        settling=True,
    )


def record_child_result(
    state: RuntimeSessionState,
    result: AgentResultInput,
    *,
    parent_interruption_id: UUID | None = None,
) -> None:
    identity = _child_turn_key(result.source.session_id, result.source_turn_id)
    # The result request refuses an outcome this Runtime does not know.
    assert not isinstance(result.termination, UnknownTermination)
    fact = ChildTerminalFact(
        session_id=result.source.session_id,
        turn_id=result.source_turn_id,
        outcome=result.termination.outcome,
        parent_interruption_id=parent_interruption_id,
        error=result.termination.error.message if result.termination.outcome == "failed" else None,
    )
    previous = state.received_child_results.get(identity)
    if previous is not None and previous != fact:
        raise RuntimeError("Contradictory terminal facts for the same child Session and Turn")
    if identity not in state.received_child_results:
        state.received_child_result_order.append(identity)
    state.received_child_results[identity] = fact
    for name, child in state.children.items():
        # An unfinished spawn keeps its preparation until its actual reply settles.
        # That request pins earlier exact results even if later Turns finish first.
        if (
            isinstance(child, RunningChild)
            and child.session_id == result.source.session_id
            and child.turn_id == result.source_turn_id
        ):
            state.children[name] = _terminal_child(child, fact)
    _prune_child_results(state)


def running_child(state: RuntimeSessionState, session_id: UUID) -> RunningChild | None:
    """The record of the child Session's Turn this Session still waits on, if any."""
    return next(
        (
            child
            for child in state.children.values()
            if isinstance(child, RunningChild) and child.session_id == session_id
        ),
        None,
    )


@dataclass(frozen=True, slots=True)
class FailedChildTurn:
    """The child Turn that a child Session's end fails.

    ``running``: this Session waits on that Turn. Otherwise it is the first Turn of a spawn that
    failed because of its child: the end's reason reaches a running Turn, or waits for the next
    one, but starts none.
    """

    turn_id: str
    running: bool


def child_turn_an_end_fails(state: RuntimeSessionState, session_id: UUID) -> FailedChildTurn | None:
    """The child Turn that the child Session's end fails: the Turn this Session waits on, or
    the first Turn of a spawn that failed because of its child (``_spawn_failed_because_of_child``
    decides it). Only until this Session read the end or any result from that child, which shows
    the child took that Turn."""
    running = running_child(state, session_id)
    if running is not None:
        return FailedChildTurn(turn_id=running.turn_id, running=True)
    if received_a_result_from(state, session_id):
        return None
    for child in state.children.values():
        if isinstance(child, UnconfirmedChild) and child.session_id == session_id:
            if child.lost_turn_id is None or child.session_end_error is not None:
                return None
            return FailedChildTurn(turn_id=child.lost_turn_id, running=False)
        if isinstance(child, ProvisioningChild) and child.request.session_id == session_id:
            # A spawn whose tool call still runs reads the end in its own result.
            settling = any(entry.action_id == child.action_id for entry in state.abandonment_outbox)
            if (
                settling
                and child.session_end_error is None
                and _spawn_failed_because_of_child(state, child, session_gone=True, settling=True)
            ):
                return FailedChildTurn(turn_id=str(child.request.turn_id), running=False)
            return None
    return None


def _sent_first_message(state: RuntimeSessionState, action_id: str) -> bool:
    """Whether the spawn sent, or tried to send, its first message: before that the child has
    no Turn its end can fail."""
    return state.pending_agent_mutations.get(action_id) == "send_command"


def received_a_result_from(state: RuntimeSessionState, session_id: UUID) -> bool:
    """Whether this Session holds a result from that child, which shows the child took its
    first Turn. Pruning keeps the latest result of each child."""
    return any(fact.session_id == session_id for fact in state.received_child_results.values())


def record_child_session_end(state: RuntimeSessionState, ended: AgentSessionEndedInput) -> None:
    """Mark the ended child Session unavailable; a spawn still settling learns it later.

    No terminal fact is recorded for its last Turn: the host does not know that Turn, so a
    real result for it, if one still comes, is admitted as usual instead of contradicting
    a guess.
    """
    error = f"Child Session ended: {ended.error.message}"
    for name, child in state.children.items():
        if (
            isinstance(child, ProvisioningChild)
            and child.request.session_id == ended.source.session_id
        ):
            state.children[name] = child.model_copy(update={"session_end_error": error})
            return
        if isinstance(child, UnconfirmedChild) and child.session_id == ended.source.session_id:
            state.children[name] = child.model_copy(update={"session_end_error": error})
            return
        if (
            isinstance(child, RunningChild | IdleChild | FailedChild)
            and child.session_id == ended.source.session_id
        ):
            state.children[name] = UnavailableChild(
                name=child.name,
                config_name=child.config_name,
                session_id=child.session_id,
                agent_path=child.agent_path,
                turn_id=child.turn_id,
                error=error,
            )
            return


def _record_child_admission(
    state: RuntimeSessionState, action_id: str, admission: RunningChild
) -> UnavailableChild | None:
    """Record an admitted child Turn; return the child's record if its Session already ended."""
    child = state.children.get(admission.name)
    if isinstance(child, UnavailableChild):
        return child
    if isinstance(child, ProvisioningChild) and child.session_end_error is not None:
        ended = UnavailableChild(
            name=admission.name,
            config_name=admission.config_name,
            session_id=admission.session_id,
            agent_path=admission.agent_path,
            turn_id=admission.turn_id,
            error=child.session_end_error,
        )
        state.children[admission.name] = ended
        return ended
    pending = state.pending_child_messages.get(action_id)
    if (
        isinstance(child, RunningChild | IdleChild | FailedChild)
        and child.turn_id != admission.turn_id
        and (pending is None or child.turn_id != pending.observed_turn_id)
    ):
        return
    if _child_turn_key(admission.session_id, admission.turn_id) in state.received_child_results:
        latest = next(
            state.received_child_results[identity]
            for identity in reversed(state.received_child_result_order)
            if state.received_child_results[identity].session_id == admission.session_id
        )
        state.children[admission.name] = _terminal_child(admission, latest)
    else:
        state.children[admission.name] = admission
    return None


def _ended_spawn(state: RuntimeSessionState, action_id: str) -> str | None:
    """The end reason of the child this spawn started, when its Session already ended."""
    return next(
        (
            child.session_end_error
            for child in state.children.values()
            if isinstance(child, ProvisioningChild) and child.action_id == action_id
        ),
        None,
    )


def _fail_staged_tool_call(state: RuntimeSessionState, action_id: str, error: str) -> None:
    pending_command = state.pending_command
    action = next(
        (
            pending.action
            for pending in state.pending_actions
            if pending.action.action_id == action_id
        ),
        None,
    )
    if (
        pending_command is None
        or pending_command.action_id != action_id
        or not isinstance(action, core_protocol.RuntimeBuiltinToolCallAction)
    ):
        raise RuntimeError("A child operation has no staged tool result")
    pending_command.command = tool_execution_result_to_core_event(
        action, build_tool_execution_failure(error, code="subagent_unavailable")
    )


def _prune_child_results(state: RuntimeSessionState) -> None:
    referenced = {
        _child_turn_key(child.session_id, turn_id)
        for pending in state.pending_child_messages.values()
        for child in [state.children.get(pending.child_name)]
        if isinstance(child, RunningChild | IdleChild | FailedChild | UnavailableChild)
        for turn_id in (pending.observed_turn_id, pending.proposed_turn_id)
    }
    referenced.update(
        _child_turn_key(pending.session_id, pending.turn_id)
        for pending in state.pending_child_interrupts.values()
    )
    referenced.update(
        _child_turn_key(child.request.session_id, str(child.request.turn_id))
        for child in state.children.values()
        if isinstance(child, ProvisioningChild)
    )
    latest: dict[str, str] = {}
    for identity in state.received_child_result_order:
        fact = state.received_child_results[identity]
        latest[str(fact.session_id)] = identity
    referenced.update(latest.values())
    state.received_child_results = {
        identity: fact
        for identity, fact in state.received_child_results.items()
        if identity in referenced
    }
    state.received_child_result_order = [
        identity for identity in state.received_child_result_order if identity in referenced
    ]


def _child_turn_key(session_id: UUID, turn_id: str) -> str:
    return f"{session_id}:{turn_id}"


def _terminal_child(child: RunningChild, fact: ChildTerminalFact) -> IdleChild | FailedChild:
    fields = {**child.model_dump(exclude={"type"}), "turn_id": fact.turn_id}
    if fact.outcome == "failed":
        return FailedChild.model_validate({**fields, "error": fact.error or "Child Turn failed"})
    return IdleChild.model_validate(fields)


def _retire_child_preparation(
    state: RuntimeSessionState,
    action_id: str,
    *,
    start_refused: bool,
    session_lost: bool,
    settling: bool,
) -> None:
    """Retire an ended Action's preparation.

    An ended spawn keeps its name reserved, since its child Session may exist, unless
    the Host refused to start that child. It keeps the first Turn it asked that child to run
    when ``_spawn_failed_because_of_child``.
    """
    for name, child in list(state.children.items()):
        if not isinstance(child, ProvisioningChild) or child.action_id != action_id:
            continue
        if start_refused:
            del state.children[name]
        else:
            failed = _spawn_failed_because_of_child(
                state, child, session_gone=session_lost, settling=settling
            )
            state.children[name] = UnconfirmedChild(
                name=name,
                session_id=child.request.session_id,
                lost_turn_id=str(child.request.turn_id) if failed else None,
                session_end_error=child.session_end_error,
            )
    state.pending_agent_mutations.pop(action_id, None)
    state.pending_child_messages.pop(action_id, None)
    state.pending_child_interrupts.pop(action_id, None)
    _prune_child_results(state)


def _spawn_failed_because_of_child(
    state: RuntimeSessionState, spawn: ProvisioningChild, *, session_gone: bool, settling: bool
) -> bool:
    """Whether a spawn failed because of its child Session. It decides both what that child's
    end fails, the first Turn the spawn asked it to run, and what a later spawn under its name
    reads: that a new agent most likely fails the same way.

    The child caused the failure when its Session was lost, was stopping or ended
    (``session_gone``, or an end already recorded). A spawn whose tool call ended read that
    cause. A ``settling`` spawn read only that the control plane gave no answer, or nothing
    when its Turn was interrupted: its child caused the failure only once the spawn sent it
    the first message.
    """
    if not session_gone and spawn.session_end_error is None:
        return False
    return not settling or _sent_first_message(state, spawn.action_id)
