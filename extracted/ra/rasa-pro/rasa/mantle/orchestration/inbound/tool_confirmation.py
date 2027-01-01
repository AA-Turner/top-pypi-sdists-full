"""Agree, decline, or drop a pending tool confirmation outside the turn loop.

The orchestrator still decides when a turn speaks or ends. This module owns
the confirmation-specific decisions: an offered confirmation tap, whether an
ask the user never heard should clear the pause, and dropping that pause.
"""

from __future__ import annotations

from typing import Optional, Protocol

import structlog

from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_UNHEARD_METADATA_KEY,
)
from rasa.mantle.content.static_buttons import (
    ConfirmationPayloadKind,
    classify_confirmation_payload,
)
from rasa.mantle.llm.client import LLMClient
from rasa.mantle.orchestration.inbound.set_memory_button import (
    latest_bot_message_button_payloads,
)
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    ResponseMode,
    TurnResult,
)
from rasa.mantle.prompts.messages import is_discarded_utterance
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn
from rasa.mantle.turn_context.response_metadata import UTTER_ACTION_METADATA_KEY
from rasa.shared.core.events import BotUttered, UserUttered

structlogger = structlog.get_logger()

_SOURCE_CONFIRMATION_BUTTON_DECLINED = "confirmation_button_declined"


class _SpeakResponse(Protocol):
    async def __call__(
        self,
        response: AgentResponse,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
    ) -> Optional[TurnResult]: ...


class _FinishTurn(Protocol):
    def __call__(self, result: TurnResult, *, source: str) -> TurnResult: ...


class _EmitQueued(Protocol):
    async def __call__(
        self,
        tracker_handle: TrackerHandle,
        turn: IncomingTurn,
        llm_client: LLMClient,
        iteration: int,
    ) -> Optional[TurnResult]: ...


def awaits_tool_confirmation(tracker_handle: TrackerHandle) -> bool:
    """Return whether the active frame is paused on ``requires_confirmation``."""
    return tracker_handle.pending_tool_confirmation_for_active_frame() is not None


def confirmation_ask_was_delivered(
    tracker_handle: TrackerHandle, ask: AgentResponse
) -> bool:
    """Check whether *ask* already produced a ``BotUttered`` the user heard.

    A recorded question keeps pending confirmation available even when a
    barge-in cut it off. One recorded while the user had the floor was
    never played, so it does not count: the user's next words must not
    answer a question they did not hear. Only events after the latest
    ``UserUttered`` count — an earlier turn's same template must not look
    like this ask was delivered.
    """
    response_name = ask.response_name
    canned_text = ask.text
    for event in reversed(tracker_handle.tracker.events):
        if isinstance(event, UserUttered):
            return False
        if not isinstance(event, BotUttered):
            continue
        if is_discarded_utterance(event):
            continue
        metadata = event.metadata or {}
        if metadata.get(RESPONSE_UNHEARD_METADATA_KEY):
            continue
        if (
            response_name is not None
            and metadata.get(UTTER_ACTION_METADATA_KEY) == response_name
        ):
            return True
        if event.text == canned_text:
            return True
    return False


def drop_unsent_confirmation_handshake(
    executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    skipped_ask: Optional[AgentResponse] = None,
) -> None:
    """Abort a confirmation ask that never reached the user.

    A cancelled queued rephrase, or an outgoing-text rejection of the ask,
    returns before the user hears the question. Consume a leftover executor
    ask so it cannot leak. Ordered-block ``execute_tool`` already consumed
    the ask into ``advance_steps``'s response, so *skipped_ask* is that
    unsent WAIT payload.
    """
    leftover_ask = executor.consume_confirmation_ask()
    pending = tracker_handle.pending_tool_confirmation
    if leftover_ask is not None:
        tracker_handle.clear_pending_tool_confirmation()
        return
    if skipped_ask is None or pending is None or skipped_ask.mode != ResponseMode.WAIT:
        return
    if (
        pending.confirmation_ask is not None
        and skipped_ask.text != pending.confirmation_ask
        and pending.execute_step_id is None
    ):
        return
    tracker_handle.clear_pending_tool_confirmation()


async def resolve_offered_confirmation_button(
    executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn: IncomingTurn,
    llm_client: LLMClient,
    iteration: int,
    *,
    speak: _SpeakResponse,
    finish_turn: _FinishTurn,
    emit_queued: _EmitQueued,
) -> tuple[IncomingTurn, Optional[TurnResult]]:
    """Agree or decline when this text is an offered confirmation tap.

    Returns the turn to continue with, and a finished result when a
    decline should end the turn. A ``set:memory.system.confirmation=``
    payload that was not offered, that arrives with nothing pending, or
    that is not exactly ``true`` or ``false`` ends on the
    unavailable-selection notice instead of the model.
    ``Set:memory.system.confirmation=true`` is ordinary text and is left
    unchanged.
    """
    kind = classify_confirmation_payload(turn.text)
    if kind is ConfirmationPayloadKind.NOT_CONFIRMATION:
        return turn, None
    pending = tracker_handle.pending_tool_confirmation_for_active_frame()
    offered = turn.text in latest_bot_message_button_payloads(
        tracker_handle.tracker.events
    )
    if kind is ConfirmationPayloadKind.OTHER or pending is None or not offered:
        structlogger.info(
            "mantle.confirmation_button.rejected",
            reason=_rejection_reason(
                kind, offered=offered, pending=pending is not None
            ),
        )
        return _unusable_button_turn(turn), None

    confirmed = kind is ConfirmationPayloadKind.YES
    structlogger.info(
        "mantle.confirmation_button.resolved",
        confirmed=confirmed,
        tool_name=pending.tool_name,
    )
    await executor.resolve_confirmation_button(tracker_handle, confirmed=confirmed)
    suppressed = turn.model_copy(update={"suppress_llm_user_message": True})
    if tracker_handle.pending_tool_confirmation_for_active_frame() is not None:
        # Stored args that fail schema checks leave the pause in place.
        # Falling through would yield to the model with the raw payload.
        structlogger.info(
            "mantle.confirmation_button.unresolved",
            tool_name=pending.tool_name,
        )
        return _unusable_button_turn(suppressed), None
    if not confirmed:
        return suppressed, await _finish_decline(
            executor,
            tracker_handle,
            suppressed,
            llm_client,
            iteration,
            speak=speak,
            finish_turn=finish_turn,
            emit_queued=emit_queued,
        )
    return suppressed, None


def _rejection_reason(
    kind: ConfirmationPayloadKind, *, offered: bool, pending: bool
) -> str:
    """Name why a confirmation tap must not resolve, without the payload text."""
    if kind is ConfirmationPayloadKind.OTHER:
        return "invalid_payload"
    if not offered:
        return "not_offered"
    if not pending:
        return "nothing_pending"
    raise RuntimeError(
        "Confirmation rejection reason is missing a branch for this tap."
    )


def _unusable_button_turn(turn: IncomingTurn) -> IncomingTurn:
    """Return a turn that ends on the packaged unavailable-selection notice.

    Suppresses the raw payload so a later prompt in this turn cannot read it.
    """
    return turn.model_copy(
        update={
            "suppress_llm_user_message": True,
            "skip_set_memory_button_tap": True,
        }
    )


async def _finish_decline(
    executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn: IncomingTurn,
    llm_client: LLMClient,
    iteration: int,
    *,
    speak: _SpeakResponse,
    finish_turn: _FinishTurn,
    emit_queued: _EmitQueued,
) -> TurnResult:
    """Speak a queued denial, or end the turn when none was queued.

    Activations released by the decline queue ``on: activate`` lines. The
    next turn clears that queue, so those lines are spoken before the denial,
    matching the model resolve path.
    """
    queued_result = await emit_queued(tracker_handle, turn, llm_client, iteration)
    if queued_result is not None:
        return queued_result
    denial = executor.consume_confirmation_denial()
    if denial is not None:
        result = await speak(denial, tracker_handle, turn, llm_client, iteration)
        if result is not None:
            return result
    return finish_turn(
        TurnResult(iteration_count=iteration),
        source=_SOURCE_CONFIRMATION_BUTTON_DECLINED,
    )
