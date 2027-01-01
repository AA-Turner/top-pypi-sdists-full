"""User input that arrives while a turn is running.

Finding the next input is separate from acting on it. The turn context owns
the switch, because it changes the current turn, the skipped collects, and
the output channel's floor.
"""

from __future__ import annotations

from typing import Awaitable, Callable, Optional

from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.mantle.state.turn import IncomingTurn, IncomingTurnTrigger

ConsumePendingInput = Callable[[TrackerHandle], Awaitable[Optional[IncomingTurn]]]


async def next_pending_turn(
    consume: Optional[ConsumePendingInput],
    tracker_handle: TrackerHandle,
    current_turn: IncomingTurn,
) -> Optional[IncomingTurn]:
    """Take in user input that arrived while the turn was running.

    Args:
        consume: Appends queued input to the tracker and returns it as a turn.
            ``None`` when the caller does not queue input.
        tracker_handle: Live tracker the input is appended to.
        current_turn: The turn being handled. A session start never takes in
            input.

    Returns:
        The turn for the new input, or ``None`` when there is none.
    """
    if consume is None or current_turn.trigger is IncomingTurnTrigger.SESSION_START:
        return None
    return await consume(tracker_handle)
