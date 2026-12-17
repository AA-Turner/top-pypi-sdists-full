"""Report the retries of one model call while it waits to try again.

A model call retries in two places: a provider retries the request that opens its stream
(`providers.utils.build_stream_open_retrying`), and `execution` retries a stream that broke
mid-answer from the start. Both announce each retry before they sleep, through the
`ModelCallRetryNotices` of the call that runs in this task, so no provider API changes. The
host's reporter turns the notices into the Session's retry state; the call clears it once a
later attempt answers, and when the call ends.
"""

import asyncio
import time
import weakref
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from http import HTTPStatus
from typing import Protocol

import httpx

from ...session_values import RetryCategory
from ..logging import get_logger
from ._httpx import httpx2
from .models import CompletionError

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ModelCallRetry:
    """A model call failed and will be tried again at `retry_at` (Unix milliseconds)."""

    category: RetryCategory
    detail: str
    retry_at: int
    retry_attempt: int


class ModelCallRetryReporter(Protocol):
    """Show the retry a model call waits for; `None` once no retry is pending."""

    async def report_retry(self, retry: ModelCallRetry | None) -> None: ...


class ModelCallRetryNotices:
    """The retry notices of one model call, numbered across both retry places.

    A reporter failure is logged and dropped: the notice is best effort and must never fail
    the call it describes.
    """

    def __init__(self, reporter: ModelCallRetryReporter) -> None:
        self._reporter = reporter
        self._retries = 0
        self._showing = False
        self._clearing: asyncio.Task[None] | None = None
        # Set when the call ends: a task that outlived it must not find these notices, also while
        # something such as the call's error keeps them in memory.
        self.closed = False

    async def announce(
        self,
        *,
        category: RetryCategory,
        detail: str,
        delay_seconds: float,
        clock: Callable[[], float] | None = None,
    ) -> float:
        """Report the next retry of the call, `delay_seconds` from now.

        Returns the seconds left until that retry once the report is done. The caller waits
        that long, not `delay_seconds`, so the retry starts at the `retry_at` it reported, or
        as soon as the report ends when it outlasts the delay (a Workflow host's publish can
        take seconds). `clock` times the report: by default the loop's clock, which a caller
        that waits on the loop follows; a caller that waits on another clock passes that one.
        """
        # A clear still running would end the retry this reports.
        await self._finish_started_clear()
        self._retries += 1
        self._showing = True
        now = clock or asyncio.get_running_loop().time
        reported_at = now()
        await self._report(
            ModelCallRetry(
                category=category,
                detail=detail,
                retry_at=time.time_ns() // 1_000_000 + round(delay_seconds * 1000),
                retry_attempt=self._retries,
            )
        )
        return max(0.0, delay_seconds - (now() - reported_at))

    def start_clear(self) -> None:
        """Start reporting that no retry is pending, without waiting for the report.

        The caller reads on while a slow report runs, and awaits `clear` before it shows
        anything that must follow the clear.
        """
        if not self._showing or self._clearing is not None:
            return
        self._clearing = asyncio.create_task(self._send_clear())

    async def clear(self) -> None:
        """Report that no retry is pending, once after each announced retry."""
        await self._finish_started_clear()
        await self._send_clear()

    async def cut_started_clear(self) -> None:
        """Cut the clear `start_clear` started, if it still runs, and wait until it stops.

        Waiting keeps the reporter to one user: whoever ends the call reports next.
        """
        if self._clearing is not None:
            self._clearing.cancel()
        await self._finish_started_clear()

    async def _finish_started_clear(self) -> None:
        clearing = self._clearing
        if clearing is None:
            return
        # Not `await clearing`: cancelling the caller must not cancel the clear.
        await asyncio.wait((clearing,))
        self._clearing = None

    async def _send_clear(self) -> None:
        if not self._showing:
            return
        # Reset only once reported: the call's final clear tries again after a clear cancelled
        # mid-send (the call deadline). On a Workflow host such a cut stops the live updates,
        # and the Turn's end clears the retry instead.
        await self._report(None)
        self._showing = False

    async def _report(self, retry: ModelCallRetry | None) -> None:
        try:
            await self._reporter.report_retry(retry)
        except Exception as error:
            # The notice is best effort: a failing reporter must not fail the call.
            logger.warning(
                "model_call_retry_report_failed",
                error_type=type(error).__name__,
                clearing=retry is None,
                exc_info=error,
            )


# The provider owns its retry loop and the host owns the reporter; the task context carries
# the notices between them, as it carries the stream guard. It holds them weakly: a task
# started during the call copies the context and may outlive the call, and the notices
# reach the reporter, which can hold a whole Session runtime.
_active_retry_notices: ContextVar[weakref.ref[ModelCallRetryNotices] | None] = ContextVar(
    "active_retry_notices", default=None
)


def active_retry_notices() -> ModelCallRetryNotices | None:
    """The retry notices of the model call that runs in this task, if any."""
    reference = _active_retry_notices.get()
    notices = None if reference is None else reference()
    return None if notices is None or notices.closed else notices


@asynccontextmanager
async def retry_notices_scope(
    reporter: ModelCallRetryReporter | None,
) -> AsyncIterator[ModelCallRetryNotices | None]:
    """Open the retry notices of one model call, reporting to `reporter`; `None` without one.

    The notices are active in this task until the block exits. They clear the retry they show
    when the block exits, normally or by an exception: the call answered or failed for good. A
    cancelled block reports nothing more: whoever cancelled the call ends what it showed.
    """
    if reporter is None:
        yield None
        return
    notices = ModelCallRetryNotices(reporter)
    token = _active_retry_notices.set(weakref.ref(notices))
    try:
        try:
            yield notices
        except Exception:
            await notices.clear()
            raise
        await notices.clear()
    finally:
        notices.closed = True
        _active_retry_notices.reset(token)
        # A cancelled call reports nothing more, also from a clear it started.
        await notices.cut_started_clear()


def retry_notice(error: BaseException, status_code: int | None = None) -> tuple[RetryCategory, str]:
    """The category and detail that announce a retry after `error`, with its HTTP status if any.

    The detail is fixed wording only, never the error's message or the provider's body: a
    message can quote the provider's error body, and clients get the detail in clear text, also
    for an encrypted Session.
    """
    if status_code is None and isinstance(error, CompletionError):
        status_code = error.failure.status_code
        if status_code is None:
            # A provider wraps a transport error it met mid-answer: name it as at stream open.
            wrapped = error.__cause__
            if wrapped is not None:
                category = _retry_category(None, wrapped)
                if category != "unknown":
                    return category, _retry_detail(None, wrapped)
            return "unknown", f"Model call failed ({error.failure.kind})"
    return _retry_category(status_code, error), _retry_detail(status_code, error)


def _retry_category(status_code: int | None, error: BaseException) -> RetryCategory:
    """Classify a retried failure from its HTTP status, or its transport error without one."""
    if status_code is not None:
        if status_code == HTTPStatus.TOO_MANY_REQUESTS:
            return "rate_limited"
        if status_code == HTTPStatus.REQUEST_TIMEOUT:
            return "timed_out"
        if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
            return "server_error"
        return "unknown"
    if isinstance(error, TimeoutError | httpx.TimeoutException | httpx2.TimeoutException):
        return "timed_out"
    if isinstance(error, OSError | httpx.TransportError | httpx2.TransportError):
        return "connection"
    return "unknown"


def _retry_detail(status_code: int | None, error: BaseException) -> str:
    """A short plain-text label of a retried failure: its HTTP status, or its error type."""
    if status_code is not None:
        try:
            return f"HTTP {status_code} {HTTPStatus(status_code).phrase}"
        except ValueError:
            return f"HTTP {status_code}"
    return type(error).__name__
