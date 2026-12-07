"""Bounded delivery progress referencing the Session's canonical Turn outcomes."""

from ..agents.models import AgentResultDeliveryOutcome, UndeliverableAgentResult
from .intake import SessionIntakeLimits
from .state import RuntimeSessionState


def enqueue_terminal_result(
    state: RuntimeSessionState, turn_id: str, limits: SessionIntakeLimits
) -> None:
    if turn_id in state.pending_result_turns or turn_id in state.result_delivery_outcomes:
        return
    candidate = [*state.pending_result_turns, turn_id]
    size = sum(
        len(identity.encode()) + len(state.terminal_turns[identity].model_dump_json().encode())
        for identity in candidate
    )
    if len(candidate) > limits.pending_commands or size > limits.pending_bytes:
        settle_terminal_result(
            state,
            turn_id,
            UndeliverableAgentResult(reason="capacity_exceeded"),
            limits,
        )
        return
    state.pending_result_turns.append(turn_id)


def settle_terminal_result(
    state: RuntimeSessionState,
    turn_id: str,
    outcome: AgentResultDeliveryOutcome,
    limits: SessionIntakeLimits,
) -> None:
    state.pending_result_turns = [
        identity for identity in state.pending_result_turns if identity != turn_id
    ]
    state.result_delivery_outcomes[turn_id] = outcome
    if turn_id not in state.result_delivery_order:
        state.result_delivery_order.append(turn_id)
    while len(state.result_delivery_order) > limits.recent_results:
        del state.result_delivery_outcomes[state.result_delivery_order.pop(0)]
    prune_terminal_outcomes(state)


def prune_terminal_outcomes(state: RuntimeSessionState) -> None:
    retained = {*state.pending_result_turns, state.latest_terminal_turn_id}
    state.terminal_turns = {
        identity: outcome
        for identity, outcome in state.terminal_turns.items()
        if identity in retained
    }
