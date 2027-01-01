"""Cancellation and barge-in for one turn.

The two signals mean different things:

- *Cancelled*: stop working. The per-turn token is shared across tasks, and is
  set on call teardown.
- *Interrupted*: stay quiet. A voice barge-in mutes the output channel while
  the engine keeps working.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Awaitable, Optional, TypeVar

if TYPE_CHECKING:
    from rasa.agents.core.cancellation import CancellationToken
    from rasa.core.channels.channel import OutputChannel

T = TypeVar("T")


class TurnCancellation:
    """Read the cancel token and the output channel's mute state for a turn."""

    def __init__(
        self,
        token: Optional["CancellationToken"],
        output_channel: "OutputChannel",
    ) -> None:
        self._token = token
        self._output_channel = output_channel

    @property
    def is_cancelled(self) -> bool:
        """Whether execution has been cancelled, such as on call teardown.

        The token is created per turn by the caller, so a set token always
        reflects an interrupt of *this* turn.
        """
        return self._token is not None and self._token.is_cancelled

    @property
    def is_interrupted(self) -> bool:
        """Whether output is suppressed while execution continues."""
        return self._output_channel.is_response_interrupted

    async def run_cancellable(self, awaitable: Awaitable[T]) -> T:
        """Await *awaitable*, aborting immediately when this turn is cancelled.

        Races the work against the per-turn cancellation token so an in-flight
        LLM call, tool call, or skill step does not block call teardown. Raises
        :exc:`~rasa.agents.core.cancellation.OperationCancelled` when cancel
        wins. Without a token, behaves as a plain ``await``.
        """
        if self._token is None:
            return await awaitable
        return await self._token.race(awaitable)
