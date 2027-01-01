"""Private way for a built-in output channel to learn that its turn failed.

A turn that fails on a tracker store outage is answered without raising, so a
channel that also reports the failure on its own transport (an HTTP status, an
error event, a failed task) needs a hook the published ``OutputChannel``
contract does not have. The hook is one optional method, looked up by name:

    ``_record_tracker_store_outage(turn_executed: bool) -> bool``

Whoever answers the failed turn calls it: the engine's own recovery when the
engine has one (Mantle), otherwise the agent (CALM). It is called before the
internal error message is sent. ``turn_executed`` is ``True`` when the turn
ran and its save failed, ``False`` when the conversation could not be read.
Returning ``False`` stops the message, for a turn the user did not start, such
as a silence timer. Only built-in channels implement it, through
``TrackerStoreOutageRecorder``.

A second optional method, ``_clear_tracker_store_outage()``, forgets the
record. A voice call that continues after a failed turn calls it when a later
turn succeeds, so only an outage still in effect is reported when the call
ends.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from rasa.exceptions import TrackerStoreUnavailable
from rasa.utils.sanic_error_handler import (
    TRACKER_STORE_UNAVAILABLE_STATUS as TRACKER_STORE_UNAVAILABLE_STATUS,
)

TRACKER_STORE_UNAVAILABLE_ERROR_CODE = TrackerStoreUnavailable.error_code


class TrackerStoreOutageRecorder:
    """Mixin that keeps what the agent reported about a tracker store outage."""

    tracker_store_outage_turn_executed: Optional[bool] = None
    """``None`` until the turn fails, then whether the turn had run."""

    sends_tracker_store_outage_message: bool = True
    """Set to ``False`` on the channel of a turn the user did not start."""

    tracker_store_outage_replies_already_sent: int = 0
    """How many of the last messages sent before the record are its answer."""

    @property
    def has_tracker_store_outage(self) -> bool:
        """Whether the turn of this channel failed on a tracker store outage."""
        return self.tracker_store_outage_turn_executed is not None

    def _record_tracker_store_outage(self, turn_executed: bool) -> bool:
        self.tracker_store_outage_turn_executed = turn_executed
        return self.sends_tracker_store_outage_message

    def _clear_tracker_store_outage(self) -> None:
        self.tracker_store_outage_turn_executed = None
        self.tracker_store_outage_replies_already_sent = 0


def record_tracker_store_outage(
    output_channel: Any, turn_executed: bool, *, replies_already_sent: int = 0
) -> bool:
    """Tell ``output_channel`` that its turn failed, when it has the hook.

    Args:
        output_channel: Channel of the failed turn.
        turn_executed: Whether the turn had run before the store failed.
        replies_already_sent: How many of the channel's last messages already
            answer the failure. Not zero when the store failed only after the
            answer went out, so a channel that reports the answer with the
            outage does not lose it.

    Returns:
        Whether to send the internal error message; ``True`` without the hook.
    """
    hook = getattr(output_channel, "_record_tracker_store_outage", None)
    if hook is None:
        # A channel without the hook, such as a custom one, still gets the message.
        return True
    if isinstance(output_channel, TrackerStoreOutageRecorder):
        output_channel.tracker_store_outage_replies_already_sent = replies_already_sent
    return bool(hook(turn_executed))


def clear_tracker_store_outage(output_channel: Any) -> None:
    """Forget a recorded outage on ``output_channel``, when it has the hook."""
    clear = getattr(output_channel, "_clear_tracker_store_outage", None)
    if clear is not None:
        clear()


def tracker_store_outage_body(
    turn_executed: bool, messages: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Return the HTTP body of a turn that failed on a tracker store outage.

    Args:
        turn_executed: Whether the turn had run before the store failed.
        messages: The internal error message(s), in the channel's own format.
    """
    return {
        "error": TRACKER_STORE_UNAVAILABLE_ERROR_CODE,
        "messages": messages,
        "turn_executed": turn_executed,
    }
