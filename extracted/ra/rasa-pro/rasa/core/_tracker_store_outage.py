"""What happens when a turn fails because the tracker store is down.

One code path answers the user, and which one depends on the engine:

- An engine with its own recovery for failed turns (Mantle,
  ``recovers_from_outside_turn_failures``) answers through that recovery, in
  its own words. The recovery records the outage on the output channel and
  logs it; nothing here builds a message for it.
- An engine without one (CALM) is answered by the agent. Its internal-error
  pattern needs a tracker and a save, so the helpers here build the message
  from static model data. They touch no store or broker, call no NLG server
  or model, and do not raise.

The outage itself is a signal, the same for both: the record on the output
channel (``rasa.api.channels._tracker_store_outage``) and one error log line.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

import structlog

from rasa.core.nlg.response import TemplatedNaturalLanguageGenerator
from rasa.exceptions import TrackerStoreUnavailable
from rasa.shared.constants import TEXT
from rasa.shared.core.trackers import DialogueStateTracker

if TYPE_CHECKING:
    from rasa.core.channels.channel import OutputChannel

structlogger = structlog.get_logger()

INTERNAL_ERROR_RESPONSE_NAME = "utter_internal_error_rasa"
# The packaged text of ``utter_internal_error_rasa``, for a model whose domain
# has no such response (one without flows).
TRACKER_STORE_OUTAGE_DEFAULT_TEXT = (
    "Sorry, I am having trouble with that. Please try again in a few minutes."
)
_CONTENT_KEYS = (TEXT, "custom", "image", "attachment", "elements")


def tracker_store_outage_in(
    error: Optional[BaseException],
) -> Optional[TrackerStoreUnavailable]:
    """Return the tracker store outage that ``error`` is or was raised for.

    Follows ``__cause__`` and ``__context__``, so an error raised while a
    ``TrackerStoreUnavailable`` was being handled still counts.
    """
    seen = set()
    while error is not None and id(error) not in seen:
        if isinstance(error, TrackerStoreUnavailable):
            return error
        seen.add(id(error))
        error = error.__cause__ or error.__context__
    return None


def log_outage_turn_failed(
    sender_id: str,
    error: TrackerStoreUnavailable,
    *,
    turn_executed: bool,
    input_channel: Optional[str],
) -> None:
    """Log the one error line of a turn that failed on a tracker store outage.

    It has no traceback: the store wrapper already logged the failed call.
    """
    structlogger.error(
        "tracker_store.outage.turn_failed",
        sender_id=sender_id,
        operation=error.operation,
        turn_executed=turn_executed,
        input_channel=input_channel,
    )


def log_unsolicited_turn_dropped(
    trigger: str,
    sender_id: Optional[str],
    error: TrackerStoreUnavailable,
) -> None:
    """Log a turn the user did not start that is dropped on a store outage.

    Nobody waits for the answer of a reminder, a session timeout, a silence
    timer or an async task result, so it sends no message.

    Args:
        trigger: What started the turn, such as ``"reminder"``.
        sender_id: The conversation.
        error: The store failure.
    """
    structlogger.warning(
        "tracker_store.outage.unsolicited_turn_dropped",
        trigger=trigger,
        sender_id=sender_id,
        operation=error.operation,
    )


async def send_outage_response(
    output_channel: "OutputChannel",
    sender_id: str,
    response: Dict[str, Any],
    *,
    hang_up: bool,
) -> None:
    """Send the outage message through the channel and optionally end the call.

    A channel that cannot send or hang up is logged as a warning and never
    raises, so the caller's cleanup always runs.

    Args:
        output_channel: Channel of the failed turn.
        sender_id: Conversation the message goes to.
        response: The message, as ``tracker_store_outage_response`` built it.
        hang_up: Whether to ask the channel to end the call after the message.
    """
    try:
        await output_channel.send_response(sender_id, response)
    except Exception as error:
        structlogger.warning(
            "tracker_store.outage.response_not_sent",
            sender_id=sender_id,
            error_type=type(error).__name__,
        )
    if not hang_up:
        return
    # Imported here because the actions package imports the processor's modules.
    from rasa.core.actions.action_hangup import request_agent_hangup

    try:
        await request_agent_hangup(output_channel, sender_id)
    except Exception as error:
        structlogger.warning(
            "tracker_store.outage.hangup_not_requested",
            sender_id=sender_id,
            error_type=type(error).__name__,
        )


def outage_response_or_default(
    resolve: Callable[[], Optional[Dict[str, Any]]],
    default_text: str = TRACKER_STORE_OUTAGE_DEFAULT_TEXT,
) -> Dict[str, Any]:
    """Return the message to send for a tracker store outage.

    Args:
        resolve: Builds the message from the model's own responses. It may
            return ``None`` or raise.
        default_text: The text to send when ``resolve`` gives nothing to send.

    Returns:
        What ``resolve`` returned when that has content, otherwise only
        ``default_text``. An error in ``resolve`` is logged, never raised.
    """
    try:
        response = resolve()
    except Exception as error:
        structlogger.error(
            "tracker_store_outage.response_not_resolved",
            event_info="Sending the default text for a tracker store outage.",
            error_type=type(error).__name__,
        )
        structlogger.debug(
            "tracker_store_outage.response_not_resolved.details", exc_info=error
        )
        response = None
    if not response or not any(response.get(key) for key in _CONTENT_KEYS):
        return {TEXT: default_text}
    return response


def templated_internal_error_response(
    responses: Dict[str, List[Dict[str, Any]]],
    output_channel_name: str,
    tracker: Optional[DialogueStateTracker] = None,
) -> Optional[Dict[str, Any]]:
    """Resolve ``utter_internal_error_rasa`` from a domain's responses.

    The templated generator picks the variant, so channel-specific variants,
    conditions and translations apply. It is used whatever generator the agent
    has, because a rephraser or an NLG server would add a model or network
    call to an outage.

    Args:
        responses: The domain's responses.
        output_channel_name: Name of the channel the message goes to.
        tracker: The conversation, when the caller has it; only read. Without
            it no slot is set and the default language is used.

    Returns:
        The response, or ``None`` when the domain has none that applies.
    """
    generator = TemplatedNaturalLanguageGenerator(responses)
    filled_slots = tracker.current_slot_values() if tracker is not None else {}
    stack_context = tracker.stack.current_context() if tracker is not None else {}
    language = tracker.current_language if tracker is not None else None
    response = generator.generate_from_slots(
        INTERNAL_ERROR_RESPONSE_NAME,
        filled_slots,
        stack_context,
        output_channel_name,
        language,
    )
    if response is None:
        return None
    return generator.translate_response(response, language)
