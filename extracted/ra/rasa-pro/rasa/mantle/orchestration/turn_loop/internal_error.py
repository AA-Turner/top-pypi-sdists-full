"""Answer an engine-handled turn error through the internal error skill.

The engine activates ``builtin_internal_error`` and speaks its replies itself.
It never hands the turn back to the model: a model that just failed, or looped,
must not get a second call to explain itself. Once the skill ends, the user's
interrupted skill is active again and the turn is over.
"""

from __future__ import annotations

import traceback
from typing import Any, Optional, Protocol

import structlog

from rasa.agents.core.cancellation import OperationCancelled
from rasa.mantle.builtin_skills import ErrorHandledBy, InternalErrorReason
from rasa.mantle.content.responses import ResponseButton
from rasa.mantle.memory.manager import ERROR_COUNT_ENTRY
from rasa.mantle.orchestration.skill_executor import SkillExecutor
from rasa.mantle.orchestration.turn_result import (
    AgentResponse,
    NaturalRephrase,
    Rephrase,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.turn_context import MessageTurnContext, current_turn_context

structlogger = structlog.get_logger()

TURN_ERROR_DEFAULT_TEXT = (
    "I'm sorry, I'm having trouble processing that. Please try again."
)
"""Spoken when a turn-error reply is missing, unmatched, or cannot be produced.

The response name itself is never sent. ``metadata.rephrase`` on these replies is
ignored unless the caller passes a rephraser: this path runs because the model
call cannot be trusted.
"""

# The skill is one gate step and one reply. A few extra laps let a builder add
# steps before the reply; more than that means the override never finishes.
_MAX_ERROR_SKILL_ADVANCES = 10


def usable_turn_error_text(text: object, response_name: Optional[str]) -> Optional[str]:
    """Return *text* stripped, or ``None`` when there is nothing real to speak.

    A missing template resolves to the response name, so a text equal to the name
    counts as missing, as do blank and non-string text. Callers speak
    ``TURN_ERROR_DEFAULT_TEXT`` in that case.
    """
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if not stripped or stripped == response_name:
        return None
    return stripped


def traceback_frames(exc: BaseException) -> str:
    """Return the stack frames of *exc*, never its message.

    The message can echo user text or provider payloads, so it stays out of logs
    above DEBUG. The frames still show where the failure came from.
    """
    return "".join(traceback.format_tb(exc.__traceback__))


class ReplyRephraser(Protocol):
    """Reword a reply and send it, falling back to the text as written.

    ``TurnResults`` implements it, as a closure over the turn, only for the
    iteration limit: the one failure after which the model is known to work.
    Every other caller passes ``None``, so those replies are always sent as
    written.
    """

    async def __call__(
        self,
        text: str,
        *,
        response_name: Optional[str],
        buttons: tuple[ResponseButton, ...],
        variant_metadata: Optional[dict[str, Any]],
        custom: Optional[dict[str, Any]],
    ) -> None:
        """Send *text*, reworded when the model can do it."""


def consecutive_error_count(tracker_handle: TrackerHandle) -> int:
    """Return how many turns in a row ended in an engine-handled error."""
    current_count = tracker_handle.memory.get_system(ERROR_COUNT_ENTRY)
    return current_count if isinstance(current_count, int) else 0


def record_consecutive_error(tracker_handle: TrackerHandle) -> int:
    """Count one more turn that ended in an engine-handled error.

    Returns:
        The consecutive error count, this error included.
    """
    error_count = consecutive_error_count(tracker_handle) + 1
    tracker_handle.memory.set_system(ERROR_COUNT_ENTRY, error_count)
    return error_count


def reset_consecutive_errors(tracker_handle: TrackerHandle) -> None:
    """Clear the consecutive error count after a turn that did not end in one.

    Writes only when the count is non-zero, so healthy turns add no events.
    """
    if consecutive_error_count(tracker_handle):
        tracker_handle.memory.set_system(ERROR_COUNT_ENTRY, 0)


async def answer_with_internal_error_skill(
    skill_executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    *,
    reason: InternalErrorReason,
    rephraser: Optional[ReplyRephraser] = None,
) -> Optional[ErrorHandledBy]:
    """Run the internal error skill for *reason* and speak what it says.

    Args:
        skill_executor: Executor that owns the skill catalog and the stack.
        tracker_handle: Live tracker of the failed turn.
        reason: Why the turn failed. It selects the skill's reply.
        rephraser: Rewords a reply that asks for it. Without one, every reply
            is sent as written. Only the iteration limit passes one: its model
            is known to work.

    Returns:
        ``ErrorHandledBy.BUILTIN_INTERNAL_ERROR_SKILL`` when the skill answered.
        ``FIXED_FALLBACK`` when the skill failed part way and the fixed sentence was
        spoken instead. ``None`` when nothing was spoken: the turn was cancelled, or
        the skill is not available, so the caller must speak the packaged reply.
    """
    turn_context = current_turn_context()
    if turn_context.is_cancelled:
        return None

    record_consecutive_error(tracker_handle)
    if not skill_executor.lifecycle.activate_internal_error_skill(
        tracker_handle, reason=reason.value
    ):
        return None

    try:
        spoke = await _speak_until_skill_ends(
            skill_executor, tracker_handle, turn_context, rephraser
        )
    except OperationCancelled:
        # A frame left behind would replay the apology on the user's next turn.
        _discard_unfinished_skill(skill_executor, tracker_handle)
        return ErrorHandledBy.BUILTIN_INTERNAL_ERROR_SKILL
    except Exception as exc:
        structlogger.error(
            "mantle.internal_error.skill_failed",
            reason=reason.value,
            error_type=type(exc).__name__,
            stack=traceback_frames(exc),
        )
        _discard_unfinished_skill(skill_executor, tracker_handle)
        await turn_context.send(TURN_ERROR_DEFAULT_TEXT)
        return ErrorHandledBy.FIXED_FALLBACK
    if not spoke and not turn_context.is_cancelled:
        # A builder's override can finish without an utter step.
        await turn_context.send(TURN_ERROR_DEFAULT_TEXT)
        return ErrorHandledBy.FIXED_FALLBACK
    return ErrorHandledBy.BUILTIN_INTERNAL_ERROR_SKILL


async def _speak_until_skill_ends(
    skill_executor: SkillExecutor,
    tracker_handle: TrackerHandle,
    turn_context: MessageTurnContext,
    rephraser: Optional[ReplyRephraser],
) -> bool:
    """Advance the skill to its end, delivering each reply.

    Returns:
        Whether any reply was delivered.
    """
    spoke = False
    for _ in range(_MAX_ERROR_SKILL_ADVANCES):
        if not skill_executor.lifecycle.is_internal_error_skill_active(tracker_handle):
            return spoke
        # A cancel that only sets the flag, without raising, still ends here.
        if turn_context.is_cancelled:
            break
        agent_response = await turn_context.run_cancellable(
            skill_executor.advance_steps(tracker_handle)
        )
        if agent_response is None:
            break
        await _deliver(agent_response, turn_context, rephraser)
        spoke = True
        if agent_response.completes_current_step:
            skill_executor.complete_delivered_step(tracker_handle)
    _discard_unfinished_skill(skill_executor, tracker_handle)
    return spoke


async def _deliver(
    agent_response: AgentResponse,
    turn_context: MessageTurnContext,
    rephraser: Optional[ReplyRephraser],
) -> None:
    """Send one reply, never the response name and never an empty text."""
    text = usable_turn_error_text(agent_response.text, agent_response.response_name)
    await send_turn_error_reply(
        turn_context,
        text or TURN_ERROR_DEFAULT_TEXT,
        response_name=agent_response.response_name,
        rephrase=agent_response.rephrase,
        buttons=agent_response.buttons,
        variant_metadata=agent_response.variant_metadata,
        custom=agent_response.custom,
        rephraser=rephraser,
    )


async def send_turn_error_reply(
    turn_context: MessageTurnContext,
    text: str,
    *,
    response_name: Optional[str],
    rephrase: Optional[Rephrase],
    buttons: tuple[ResponseButton, ...],
    variant_metadata: Optional[dict[str, Any]],
    custom: Optional[dict[str, Any]],
    rephraser: Optional[ReplyRephraser],
) -> None:
    """Send an error reply, reworded only if it asks and a rephraser is given."""
    if rephraser is not None and isinstance(rephrase, NaturalRephrase):
        await rephraser(
            text,
            response_name=response_name,
            buttons=buttons,
            variant_metadata=variant_metadata,
            custom=custom,
        )
        return
    await turn_context.send(
        text,
        response_name=response_name,
        buttons=buttons,
        variant_metadata=variant_metadata,
        custom=custom,
    )


def _discard_unfinished_skill(
    skill_executor: SkillExecutor, tracker_handle: TrackerHandle
) -> None:
    """Drop the error skill if it is still active and hand the user's task back."""
    skill_executor.lifecycle.discard_internal_error_skill(tracker_handle)
