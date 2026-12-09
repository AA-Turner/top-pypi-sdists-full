"""Show the partial results of one running provided tool call, with rules that know no Host.

A Host supplies an `ActionResultPublisher` that publishes a partial result for one call. The
`ActionResultReporter` around it holds the rules of the call: once closed it drops every update,
and a failing publisher never fails the tool. Whoever opens a reporter closes it when the call
ends. The callable reads its call's reporter once, with `current_provided_tool_result_reporter()`
in `capabilities.callables`, next to the call's invocation.
"""

from collections.abc import Callable
from typing import Protocol, Self

from ..logging import get_logger
from .models import ProvidedToolInvocationSucceeded

logger = get_logger(__name__)


class ActionResultPublisher(Protocol):
    """A Host's publication of one running call's partial results to the Session's clients."""

    async def publish(self, partial: ProvidedToolInvocationSucceeded) -> None:
        """Show `partial` on the call's generating result entry, replacing the previous one."""
        ...

    async def close(self, *, send_unsent: bool) -> None:
        """Stop publishing, after sending the updates not yet sent when `send_unsent` is true."""
        ...


class ActionResultReporter:
    """The partial results of one running call, published through its Host's publisher.

    A partial result is display only: the model reads only the final result. So an update after
    the reporter closed is dropped, and a publisher that fails to publish or to close is logged
    and never changes the call's outcome.
    """

    def __init__(self, publisher: ActionResultPublisher) -> None:
        self._publisher = publisher
        self._closed = False

    @classmethod
    def open(cls, open_publisher: Callable[[], ActionResultPublisher | None]) -> Self | None:
        """Open a reporter around the publisher `open_publisher` returns.

        `None` when there is no publisher, or when it fails to open: that is logged, and the call
        runs without partial results.
        """

        try:
            publisher = open_publisher()
        except Exception as error:  # noqa: BLE001 - a partial result is observational.
            logger.warning(
                "Harness partial result publisher could not open",
                error_type=type(error).__name__,
                exc_info=error,
            )
            return None
        return cls(publisher) if publisher is not None else None

    @property
    def closed(self) -> bool:
        return self._closed

    async def update(self, partial: ProvidedToolInvocationSucceeded) -> None:
        """Show `partial` as the call's result so far, unless the call has ended."""

        # After the call ends, an update from a task the tool left running must not reach
        # clients.
        if self._closed:
            return
        try:
            await self._publisher.publish(partial)
        except Exception as error:  # noqa: BLE001 - a partial result is observational.
            logger.warning(
                "Harness partial result publication failed",
                error_type=type(error).__name__,
                exc_info=error,
            )

    async def aclose(self, *, send_unsent: bool) -> None:
        """End the call's partial results, before its result is returned.

        With `send_unsent`, the updates not yet sent go out first. Without it they are dropped,
        as when the call's result replaces them or the call was cancelled. Closing twice has no
        effect.
        """

        if self._closed:
            return
        self._closed = True
        try:
            await self._publisher.close(send_unsent=send_unsent)
        except Exception as error:  # noqa: BLE001 - a partial result is observational.
            logger.warning(
                "Harness partial result publisher failed to close",
                error_type=type(error).__name__,
                exc_info=error,
            )


__all__ = ["ActionResultPublisher", "ActionResultReporter"]
