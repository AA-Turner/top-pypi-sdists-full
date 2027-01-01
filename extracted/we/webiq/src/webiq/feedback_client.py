"""High-level feedback with an isolated, unauthenticated sender."""

import asyncio
import math
import time
from collections.abc import Awaitable, Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass
from threading import Event
from typing import Literal, Protocol
from urllib.parse import urlsplit

import httpx

from .feedback import (
    ClickKind,
    FeedbackCancelledError,
    FeedbackConnectionError,
    FeedbackError,
    FeedbackHttpError,
    FeedbackNavigationError,
    FeedbackResponse,
    FeedbackResult,
    FeedbackTimeoutError,
    InvalidFeedbackInputError,
    build_citation_ping_url,
    prepare_click,
)


class CancellationSignal(Protocol):
    def is_set(self) -> bool: ...


@dataclass(frozen=True)
class FeedbackHttpResponse:
    status: int


# Keep strong references to sender tasks that outlive a timed-out or cancelled call.
_pending_send_tasks: set[asyncio.Task[FeedbackHttpResponse]] = set()


class FeedbackSender(Protocol):
    def send(
        self, url: str, *, timeout: float, signal: CancellationSignal | None = None
    ) -> FeedbackHttpResponse: ...


class AsyncFeedbackSender(Protocol):
    async def send(
        self, url: str, *, timeout: float, signal: CancellationSignal | None = None
    ) -> FeedbackHttpResponse: ...


NavigationHandler = Callable[[str], None]
AsyncNavigationHandler = Callable[[str], Awaitable[None]]


class DefaultFeedbackSender:
    def send(
        self, url: str, *, timeout: float, signal: CancellationSignal | None = None
    ) -> FeedbackHttpResponse:
        deadline = time.monotonic() + timeout
        cancel_signal = Event()

        async def send() -> FeedbackHttpResponse:
            _check_cancelled(cancel_signal)
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise FeedbackTimeoutError()
            return await _send_with_limits(
                DefaultAsyncFeedbackSender(), url, remaining, cancel_signal
            )

        def run() -> FeedbackHttpResponse:
            return asyncio.run(send())

        executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="webiq-feedback")
        try:
            future = executor.submit(run)
            while True:
                _check_cancelled(signal)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise FeedbackTimeoutError()
                if future.done():
                    return future.result()
                wait((future,), timeout=min(remaining, 0.01))
        finally:
            cancel_signal.set()
            # asyncio.run() may still be waiting for an uninterruptible DNS lookup.
            executor.shutdown(wait=False, cancel_futures=True)


class DefaultAsyncFeedbackSender:
    async def send(
        self, url: str, *, timeout: float, signal: CancellationSignal | None = None
    ) -> FeedbackHttpResponse:
        _check_cancelled(signal)
        # A fresh client prevents both Search credentials and response cookies from being reused.
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            async with client.stream("GET", url) as response:
                _check_cancelled(signal)
                return FeedbackHttpResponse(response.status_code)


@dataclass(frozen=True)
class CitationFeedbackEvent:
    results: Sequence[FeedbackResult]


@dataclass(frozen=True)
class ClickFeedbackEvent:
    result: FeedbackResult


@dataclass
class FeedbackOutcome:
    type: Literal["citation", "click"]
    feedback_status: str
    navigation_status: str
    result_count: int = 0
    click_mode: ClickKind | None = None
    navigation_url: str | None = None
    feedback_error: FeedbackError | None = None
    navigation_error: FeedbackError | None = None


@dataclass(frozen=True)
class PushEventsResult:
    outcomes: tuple[FeedbackOutcome, ...]
    submitted_event_count: int
    dispatched_event_count: int
    request_count: int
    navigated: bool


def _check_cancelled(signal: CancellationSignal | None) -> None:
    if signal is not None:
        if not callable(getattr(signal, "is_set", None)):
            raise InvalidFeedbackInputError("Invalid feedback cancellation signal.")
        if signal.is_set():
            raise FeedbackCancelledError()


def _validate_url(url: str) -> None:
    # Check the original authority before urlsplit strips tabs and newlines.
    authority = url.partition("://")[2].split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if any(
        character.isspace() or ord(character) < 32 or ord(character) == 127
        for character in authority
    ):
        raise InvalidFeedbackInputError(
            "Feedback requires an absolute HTTP(S) URL without credentials."
        )
    try:
        parsed = urlsplit(url)
        _ = parsed.port
        valid = (
            parsed.scheme in ("http", "https")
            and parsed.hostname
            and not parsed.username
            and not parsed.password
        )
    except ValueError:
        valid = False
    if not valid:
        raise InvalidFeedbackInputError(
            "Feedback requires an absolute HTTP(S) URL without credentials."
        )


def _validate_fields(value: object, fields: Sequence[str]) -> None:
    if value is None or isinstance(value, (str, int, float, bool, dict, list, tuple)):
        raise InvalidFeedbackInputError()
    for field in fields:
        if not hasattr(value, field):
            raise InvalidFeedbackInputError()
        item = getattr(value, field)
        if item is not None and not isinstance(item, str):
            raise InvalidFeedbackInputError()


def _preflight(
    response: FeedbackResponse,
    type: str,
    events: Sequence[CitationFeedbackEvent | ClickFeedbackEvent],
    navigation: str,
    navigation_policy: str,
    failure_mode: str,
    timeout: float,
) -> tuple[FeedbackOutcome, str | None]:
    url: str | None
    _validate_fields(response, ("instrumentationClickBase", "instrumentationCitationBase"))
    if (
        type not in ("citation", "click")
        or not isinstance(events, Sequence)
        or not events
        or navigation not in ("auto", "manual")
        or navigation_policy not in ("always", "on-feedback-success")
        or failure_mode not in ("collect", "throw")
        or not isinstance(timeout, (float, int))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise InvalidFeedbackInputError()
    if type == "citation":
        results: list[FeedbackResult] = []
        for event in events:
            if (
                not isinstance(event, CitationFeedbackEvent)
                or not isinstance(event.results, Sequence)
                or not event.results
            ):
                raise InvalidFeedbackInputError()
            for result in event.results:
                _validate_fields(result, ("url", "clickUrl", "instrumentationSuffix"))
            results.extend(event.results)
        url = build_citation_ping_url(response, results)
        outcome = FeedbackOutcome("citation", "submitted", "not-applicable", len(results))
    else:
        if len(events) != 1 or not isinstance(events[0], ClickFeedbackEvent):
            raise InvalidFeedbackInputError()
        _validate_fields(events[0].result, ("url", "clickUrl", "instrumentationSuffix"))
        prepared = prepare_click(response, events[0].result)
        _validate_url(prepared.navigation_url)
        outcome = FeedbackOutcome(
            "click",
            {
                ClickKind.REDIRECT: "pending-navigation",
                ClickKind.PING: "submitted",
                ClickKind.UNTRACKED: "not-instrumented",
            }[prepared.kind],
            "required",
            click_mode=prepared.kind,
            navigation_url=prepared.navigation_url,
        )
        url = prepared.ping_url
    if url is not None:
        _validate_url(url)
    return outcome, url


def _failure(outcome: FeedbackOutcome, error: BaseException) -> None:
    if isinstance(error, (httpx.TimeoutException, TimeoutError)):
        mapped: FeedbackError = FeedbackTimeoutError()
    elif isinstance(error, (asyncio.CancelledError, FeedbackCancelledError)):
        mapped = FeedbackCancelledError()
    elif isinstance(error, FeedbackError):
        mapped = error
    else:
        mapped = FeedbackConnectionError()
    outcome.feedback_status = "failed"
    outcome.feedback_error = mapped


def _check_status(response: FeedbackHttpResponse) -> None:
    if not isinstance(response.status, int):
        raise FeedbackConnectionError()
    if not 200 <= response.status < 300:
        raise FeedbackHttpError(response.status)


def _should_navigate(outcome: FeedbackOutcome, navigation: str, policy: str) -> bool:
    if outcome.type != "click":
        return False
    if outcome.feedback_error is not None and policy == "on-feedback-success":
        outcome.navigation_status = "blocked"
        return False
    return navigation == "auto"


def _navigated(outcome: FeedbackOutcome) -> None:
    outcome.navigation_status = "navigated"
    if outcome.click_mode == ClickKind.REDIRECT:
        outcome.feedback_status = "dispatched"


def _finish(outcome: FeedbackOutcome, request: bool, failure_mode: str) -> PushEventsResult:
    error = outcome.feedback_error or outcome.navigation_error
    if failure_mode == "throw" and error is not None:
        raise error from None
    return PushEventsResult(
        (outcome,),
        (outcome.result_count if outcome.type == "citation" else 1)
        if outcome.feedback_status == "submitted"
        else 0,
        int(outcome.feedback_status == "dispatched"),
        int(request),
        outcome.navigation_status == "navigated",
    )


class FeedbackClient:
    def __init__(
        self,
        *,
        sender: FeedbackSender | None = None,
        navigation_handler: NavigationHandler | None = None,
    ) -> None:
        self._sender = sender if sender is not None else DefaultFeedbackSender()
        self._navigator = navigation_handler

    def push_events(
        self,
        *,
        response: FeedbackResponse,
        type: Literal["citation", "click"],
        events: Sequence[CitationFeedbackEvent | ClickFeedbackEvent],
        navigation: Literal["auto", "manual"] = "auto",
        navigation_policy: Literal["always", "on-feedback-success"] = "always",
        failure_mode: Literal["collect", "throw"] = "collect",
        timeout: float = 10.0,
        signal: CancellationSignal | None = None,
    ) -> PushEventsResult:
        outcome, url = _preflight(
            response, type, events, navigation, navigation_policy, failure_mode, timeout
        )
        _check_cancelled(signal)
        if url is not None:
            try:
                _check_status(self._sender.send(url, timeout=timeout, signal=signal))
                _check_cancelled(signal)
            except Exception as error:
                _failure(outcome, error)
        if _should_navigate(outcome, navigation, navigation_policy) and self._navigator is not None:
            assert outcome.navigation_url is not None
            try:
                self._navigator(outcome.navigation_url)
                _navigated(outcome)
            except Exception:
                outcome.navigation_status = "failed"
                outcome.navigation_error = FeedbackNavigationError()
        return _finish(outcome, url is not None, failure_mode)


class AsyncFeedbackClient:
    def __init__(
        self,
        *,
        sender: AsyncFeedbackSender | None = None,
        navigation_handler: AsyncNavigationHandler | None = None,
    ) -> None:
        self._sender = sender if sender is not None else DefaultAsyncFeedbackSender()
        self._navigator = navigation_handler

    async def push_events(
        self,
        *,
        response: FeedbackResponse,
        type: Literal["citation", "click"],
        events: Sequence[CitationFeedbackEvent | ClickFeedbackEvent],
        navigation: Literal["auto", "manual"] = "auto",
        navigation_policy: Literal["always", "on-feedback-success"] = "always",
        failure_mode: Literal["collect", "throw"] = "collect",
        timeout: float = 10.0,
        signal: CancellationSignal | None = None,
    ) -> PushEventsResult:
        outcome, url = _preflight(
            response, type, events, navigation, navigation_policy, failure_mode, timeout
        )
        _check_cancelled(signal)
        if url is not None:
            try:
                _check_status(await _send_with_limits(self._sender, url, timeout, signal))
            except (Exception, asyncio.CancelledError) as error:
                _failure(outcome, error)
        if _should_navigate(outcome, navigation, navigation_policy) and self._navigator is not None:
            assert outcome.navigation_url is not None
            try:
                await self._navigator(outcome.navigation_url)
                _navigated(outcome)
            except (Exception, asyncio.CancelledError):
                outcome.navigation_status = "failed"
                outcome.navigation_error = FeedbackNavigationError()
        return _finish(outcome, url is not None, failure_mode)


def _complete_send_task(task: asyncio.Task[FeedbackHttpResponse]) -> None:
    _pending_send_tasks.discard(task)
    if not task.cancelled():
        # Retrieve late failures after the caller has already reported timeout/cancellation.
        task.exception()


async def _send_with_limits(
    sender: AsyncFeedbackSender, url: str, timeout: float, signal: CancellationSignal | None
) -> FeedbackHttpResponse:
    async with asyncio.timeout(timeout):
        task = asyncio.create_task(sender.send(url, timeout=timeout, signal=signal))
        try:
            while not task.done():
                _check_cancelled(signal)
                await asyncio.wait((task,), timeout=0.01)
            _check_cancelled(signal)
            return task.result()
        finally:
            if not task.done():
                _pending_send_tasks.add(task)
                task.add_done_callback(_complete_send_task)
                task.cancel()
            else:
                _complete_send_task(task)
