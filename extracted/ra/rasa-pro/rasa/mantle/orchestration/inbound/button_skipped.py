"""Answer a button tap that can no longer be applied through its built-in skill.

The engine activates ``builtin_button_skipped`` and speaks its replies itself. It
never hands the turn back to the model, and it ends the turn once the skill is
done: falling through into the normal loop would re-ask a parked collect or call
the model for a tap the user only needs to hear is stale. The skill parks the
user's active skill as an interrupt and gives it back when it completes.
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Mapping, Optional

import structlog

from rasa.agents.core.cancellation import OperationCancelled
from rasa.mantle.content.button_taps import (
    fill_button_title_in_custom,
    fill_set_memory_button_skip_notice,
)
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.turn_result import AgentResponse, TurnResult
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.turn_context import current_turn_context

structlogger = structlog.get_logger()

# The skill is one reply. A few extra laps let a builder add steps before it;
# more than that means the override never finishes.
_MAX_SKILL_ADVANCES = 10

SpeakResponse = Callable[[AgentResponse], Awaitable[Optional[TurnResult]]]
"""Deliver one reply the way the orchestrator delivers any deterministic reply.

Returns a result when delivery ended the turn, ``None`` when the turn goes on.
"""

EmitQueued = Callable[[], Awaitable[Optional[TurnResult]]]
"""Send the replies the skill's ``utter:`` triggers queued.

Returns a result only when sending was cancelled.
"""

FinishTurn = Callable[[], TurnResult]
"""End the turn, reporting a cancel instead of success when one landed."""


async def answer_skipped_button_tap(
    skill_executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn_metadata: Mapping[str, Any],
    *,
    speak: SpeakResponse,
    emit_queued: EmitQueued,
    finish_turn: FinishTurn,
) -> TurnResult:
    """Run the skipped-button skill, speak what it says, and end the turn.

    Args:
        skill_executor: Executor that owns the skill catalog and the stack.
        tracker_handle: Live tracker of the turn.
        turn_metadata: Channel metadata of the tap. Its ``button_title`` is
            filled into each reply.
        speak: Delivers one reply for the orchestrator.
        emit_queued: Sends the replies the skill's triggers queued, which the
            orchestrator loop would otherwise drain.
        finish_turn: Ends the turn once the skill is done.

    Returns:
        The result that ends the turn.
    """
    if not skill_executor.lifecycle.activate_button_skipped_skill(tracker_handle):
        structlogger.error("mantle.button_skipped.skill_unavailable")
        return finish_turn()

    try:
        result = await _speak_until_skill_ends(
            skill_executor, tracker_handle, turn_metadata, speak, emit_queued
        )
    except OperationCancelled:
        # A frame left behind would replay the notice on the user's next turn.
        skill_executor.lifecycle.discard_button_skipped_skill(tracker_handle)
        return finish_turn()
    return result if result is not None else finish_turn()


async def _speak_until_skill_ends(
    skill_executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn_metadata: Mapping[str, Any],
    speak: SpeakResponse,
    emit_queued: EmitQueued,
) -> Optional[TurnResult]:
    """Advance the skill to its end, delivering each reply.

    The skill is discarded on every way out. That does nothing once it has
    completed, and removes it when the loop was cut short.

    Returns:
        The result when delivery ended the turn, otherwise ``None``.
    """
    result = await emit_queued()
    if result is None:
        result = await _advance_and_speak(
            skill_executor, tracker_handle, turn_metadata, speak, emit_queued
        )
    skill_executor.lifecycle.discard_button_skipped_skill(tracker_handle)
    return result


async def _advance_and_speak(
    skill_executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn_metadata: Mapping[str, Any],
    speak: SpeakResponse,
    emit_queued: EmitQueued,
) -> Optional[TurnResult]:
    turn_context = current_turn_context()
    for _ in range(_MAX_SKILL_ADVANCES):
        if not skill_executor.lifecycle.is_button_skipped_skill_active(tracker_handle):
            return None
        # A cancel that only sets the flag, without raising, still ends here.
        if turn_context.is_cancelled:
            return None
        agent_response = await turn_context.run_cancellable(
            skill_executor.advance_steps(tracker_handle)
        )
        queued_result = await emit_queued()
        if queued_result is not None:
            return queued_result
        if agent_response is None:
            return None
        result = await speak(with_button_title(agent_response, turn_metadata))
        if result is not None:
            return result
    return None


def with_button_title(
    agent_response: AgentResponse, turn_metadata: Mapping[str, Any]
) -> AgentResponse:
    """Fill the channel's button title into a reply's text and ``custom`` payload.

    The executor resolves memory placeholders but leaves a bare ``{button_title}``
    alone, so the title is inserted last and is never scanned again.
    """
    return agent_response.model_copy(
        update={
            "text": fill_set_memory_button_skip_notice(
                agent_response.text, turn_metadata
            ),
            "custom": fill_button_title_in_custom(agent_response.custom, turn_metadata),
        }
    )
