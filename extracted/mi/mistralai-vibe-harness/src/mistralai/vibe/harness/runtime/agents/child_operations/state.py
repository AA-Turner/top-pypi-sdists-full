"""Apply child-operation changes to a transaction-owned draft.

Preparation, terminal precedence, and retirement share these retained records.
These functions never save state or keep a second copy of the aggregate.
"""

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
            _fail_staged_admission(state, result.action_id, ended)
    if result.child_unavailability is not None:
        state.children[result.child_unavailability.name] = result.child_unavailability
    if result.agent_delivery_unsettled:
        if result.action_id not in state.pending_agent_mutations:
            raise RuntimeError("Unsettled agent delivery has no entered mutation")
        pending = next(
            pending
            for pending in state.pending_actions
            if pending.action.action_id == result.action_id
        )
        state.abandonment_outbox.append(PendingActionAbandonment(pending=pending))
    else:
        _retire_child_preparation(state, result.action_id, start_refused=result.child_start_refused)


def settle_child_operation_abandonment(
    state: RuntimeSessionState, action_id: str, result: ActionAbandonmentResult | None
) -> None:
    if result is not None:
        if result.child_admission is not None:
            _record_child_admission(state, action_id, result.child_admission)
        if result.child_unavailability is not None:
            state.children[result.child_unavailability.name] = result.child_unavailability
    _retire_child_preparation(
        state, action_id, start_refused=result is not None and result.child_start_refused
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


def _fail_staged_admission(
    state: RuntimeSessionState, action_id: str, ended: UnavailableChild
) -> None:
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
        raise RuntimeError("A child admission has no staged tool result")
    pending_command.command = tool_execution_result_to_core_event(
        action, build_tool_execution_failure(ended.error, code="subagent_unavailable")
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
    state: RuntimeSessionState, action_id: str, *, start_refused: bool
) -> None:
    """Retire an ended Action's preparation.

    An ended spawn keeps its name reserved, since its child Session may exist, unless
    the Host refused to start that child.
    """
    state.pending_agent_mutations.pop(action_id, None)
    state.pending_child_messages.pop(action_id, None)
    state.pending_child_interrupts.pop(action_id, None)
    for name, child in list(state.children.items()):
        if not isinstance(child, ProvisioningChild) or child.action_id != action_id:
            continue
        if start_refused:
            del state.children[name]
        else:
            state.children[name] = UnconfirmedChild(name=name, session_id=child.request.session_id)
    _prune_child_results(state)
