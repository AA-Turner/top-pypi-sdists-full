"""Run one completion provider stream and return a serializable outcome.

`execute_completion()` is shared by direct hosts and Workflow activities. The
host supplies only the provider and a transient-delta publisher. The request is
shaped as Core asked just before the provider call (see `shape_completion_request`).

An in-context compaction request that reasons past the operator's limit
(`CompletionRequestPolicy.compaction_reasoning_limit_tokens`) is stopped and
reported as a reply cut off at its output limit. Core treats it like any cut-off
summary and asks again with its standalone retry request, so the limit needs no
failure kind of its own.

An attempt covers the whole call, from opening the stream to its finished item. A
stream that breaks or stalls after the model started answering, or ends after its first
item without its finished item, is retried from the start within
`CompletionRequestPolicy.stream_retries`, and so is a compaction reply with no part.
An agent reply with no text and no tool call is not retried: it ends the Turn with no
text, and a reply the provider's content filter stopped fails the call at once (see
`CompletionResultAssembler.finish`). Nothing from a failed attempt reaches
the result. Live output is
best effort: once a failed attempt has published deltas, a restartable publisher
decides what the retry shows (see `RestartableCompletionDeltaPublisher`), and any
other publisher is muted for the rest of the call. A stall before the first output is
not retried here: the host retries it (see `StreamStalledError`).
"""

import asyncio
import inspect
import random
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from functools import partial
from typing import Literal, Protocol, runtime_checkable

from ..genai import (
    GenAISpanParent,
    ModelOperationCancelled,
    ModelOperationCompleted,
    ModelOperationErrored,
    ModelOperationFailed,
    ModelOperationFinished,
    ModelOperationStarted,
)
from ..logging import get_logger
from ..observability import ModelAttemptProgress, ObservabilitySink, guarded_sink
from .aggregation import CompletionResultAssembler
from .first_output import activate_stream_guard
from .image_refusal_telemetry import report_image_refusal
from .image_source_resolution import require_resolved, resolve_image_sources
from .models import (
    CompletionError,
    CompletionExecutionFailed,
    CompletionExecutionResult,
    CompletionExecutionSucceeded,
    CompletionFailure,
    CompletionRequest,
    CompletionRequestDescription,
    CompletionRequestVariant,
    CompletionStreamItem,
    CompletionUsage,
    ModelCallProgress,
    ModelCompletionDelta,
    ModelCompletionFinished,
    ModelReasoningRedactedDelta,
    ModelReasoningSummaryDelta,
    ModelReasoningTextDelta,
    ModelResponseIdentified,
    ModelUsageReported,
    UnsupportedCompletionRequestError,
    is_model_output,
)
from .policy import (
    DEFAULT_COMPLETION_REQUEST_POLICY,
    CompletionRequestPolicy,
    approximate_tokens,
    compaction_reasoning_limit_tokens,
    estimate_input_tokens,
    shape_completion_request,
)
from .profile.stream_guard import StreamClock, StreamGuard, StreamStalledError
from .provider import (
    CompletionProvider,
    DescribedCompletionProvider,
    describe_completion_request,
)
from .providers.utils import (
    TRANSPORT_ERRORS,
    _cancelling_count,
    _log_close_failure,
    is_retryable_httpx_error,
)
from .retry import failure_after_retries
from .retry_notices import (
    ModelCallRetryNotices,
    ModelCallRetryReporter,
    retry_notice,
    retry_notices_scope,
)
from .sleep import SleepEpoch, retry_backoff_seconds, sleep_epoch_scope

logger = get_logger(__name__)


class CompletionDeltaPublisher(Protocol):
    """Publish best-effort stream output before the authoritative outcome commits."""

    async def publish(self, delta: ModelCompletionDelta) -> None: ...


@runtime_checkable
class RestartableCompletionDeltaPublisher(CompletionDeltaPublisher, Protocol):
    """A publisher that can drop the output of a failed attempt.

    `restart()` runs before a call is retried from the start, once a failed
    attempt published output. The publisher then tracks the retry's output
    from its initial state and decides whether to show it. A publisher without
    `restart()` is muted for the rest of the call instead.
    """

    def restart(self) -> None: ...


def stream_timeout_failure(message: str) -> CompletionFailure:
    """Return the retryable timeout failure that ends a Turn after a stream stall.

    A host returns it when a stall gets no retry: the stall retry is spent, or the
    attempt already showed live output that a retry could not continue.
    """

    return CompletionFailure(kind="timeout", message=message, retryable=True)


type CompletionFinishedHook = Callable[[CompletionUsage | None, bool], Awaitable[None] | None]
"""Called with each provider call's usage when it ends, and whether that usage is the call's
final count; an awaitable it returns is awaited.

A call cut off before the provider sent its final count reports what it had reported so far,
which is not final.
"""


async def _call_finished_hook(
    hook: CompletionFinishedHook, usage: CompletionUsage | None, *, final: bool
) -> None:
    result = hook(usage, final)
    if inspect.isawaitable(result):
        await result


async def execute_completion(
    request: CompletionRequest,
    provider: CompletionProvider,
    live_output: CompletionDeltaPublisher,
    on_finished: CompletionFinishedHook | None = None,
    *,
    first_output_timeout_seconds: float | None = None,
    idle_timeout_seconds: float | None = None,
    call_deadline_seconds: float | None = None,
    showed_live_output: Callable[[], bool] | None = None,
    on_response_identified: Callable[[ModelResponseIdentified | None], None] | None = None,
    stream_clock: StreamClock | None = None,
    policy: CompletionRequestPolicy | None = None,
    retry_reporter: ModelCallRetryReporter | None = None,
    session_id: str | None = None,
) -> CompletionExecutionResult:
    """Aggregate one provider call; unclassified infrastructure errors propagate.

    A call that runs past `call_deadline_seconds` fails as a timeout, retryable with the
    provider's wait only if it was waiting on a Retry-After. The
    stream guard bounds the silence of each model call that a `ModelCallProgress` item
    starts: `first_output_timeout_seconds` before its first output and
    `idle_timeout_seconds` after it (None for the guard's defaults). A stream silent after
    its first output is retried like a broken stream. One silent before it raises
    `StreamStalledError`, which the host retries once, unless `showed_live_output`
    reports output already shown: a retry could not continue it, so the call returns
    `stream_timeout_failure()` instead.

    The provider's response identity reaches only `on_response_identified`: the outcome
    is serialized for Workflow code that may predate it. A new model call clears it with None
    until that call names its own response. `on_finished` receives the usage that each
    provider call reports when it finishes, an empty reply's and an aborted one's included.
    A call cut off before its finished item (cancelled, failed or stalled) reports the last
    usage it streamed (`ModelUsageReported`), if any, as not final; a finished call reports
    only its finished item's usage, so each call is counted once.
    It may be a plain function or return an awaitable, which the call awaits before going
    on, so a retry's backoff starts after it.

    An in-context compaction request that reasons past `policy`'s limit stops there and
    succeeds as a reply cut off at its output limit, with the answer text it has (none) and
    estimated usage. Core answers with its cut-off retry, the standalone request.

    A stream that breaks, or ends without its finished item, after it started, or a
    compaction reply with no part, is retried from the start under the policy's
    ``stream_retries``; the call deadline covers every attempt. When the retries are
    spent, the retryable failure is returned, saying it was retried, and an exception the
    provider raises unclassified is raised, for the host to handle. A retry that the
    deadline stops before it produced output ends the call as the attempt it retried did,
    not saying it was retried, unless the provider asked to wait.

    `retry_reporter` is told of every retry the call waits for, the provider's own stream-open
    retries included, and of `None` once a later attempt answers or the call ends. A
    cancelled call reports nothing more: whoever cancelled it ends what it showed.

    Source images are resolved first (`image_source_resolution`), within the policy's
    `image_source_timeout_seconds`, `image_source_retries`,
    `image_source_retry_delay_seconds`, `max_resolved_image_bytes`, and
    `max_concurrent_image_resolutions` limits, passing `session_id` to each resolver. One
    that cannot be read right now is retried internally within that time limit before
    degrading to unavailable text, so a source image never fails the Turn. The call deadline
    starts before the resolution, so the provider call gets only the time left.
    """

    prepared = await _prepare_completion(
        request, policy, call_deadline_seconds, session_id=session_id
    )
    if isinstance(prepared, CompletionExecutionFailed):
        return prepared
    resolved_request, call_deadline = prepared
    return await _execute_completion(
        resolved_request,
        provider,
        live_output,
        on_finished,
        first_output_timeout_seconds=first_output_timeout_seconds,
        idle_timeout_seconds=idle_timeout_seconds,
        call_deadline=call_deadline,
        showed_live_output=showed_live_output,
        on_response_identified=on_response_identified,
        stream_clock=stream_clock,
        policy=policy,
        operations=None,
        retry_reporter=retry_reporter,
    )


@dataclass(frozen=True)
class _CallDeadline:
    """A call deadline of `seconds`, which expires at the event loop time `at`."""

    seconds: float
    at: float

    @classmethod
    def start(cls, seconds: float | None) -> "_CallDeadline | None":
        """The deadline of `seconds` from now, or None for no deadline."""
        if seconds is None:
            return None
        return cls(seconds=seconds, at=asyncio.get_running_loop().time() + seconds)

    def seconds_left(self) -> float:
        return max(0.0, self.at - asyncio.get_running_loop().time())


def _call_deadline_message(call_deadline: _CallDeadline) -> str:
    return (
        f"The model call did not finish within {call_deadline.seconds / 60:g} minutes "
        "and was stopped."
    )


async def _prepare_completion[RequestT: CompletionRequest](
    request: RequestT,
    policy: CompletionRequestPolicy | None,
    call_deadline_seconds: float | None,
    *,
    session_id: str | None = None,
) -> tuple[RequestT, _CallDeadline | None] | CompletionExecutionFailed:
    """Shape ``request`` and resolve its source images once, within the call deadline."""

    resolved_policy = policy or DEFAULT_COMPLETION_REQUEST_POLICY
    call_deadline = _CallDeadline.start(call_deadline_seconds)
    resolved = await _resolve_image_sources(
        shape_completion_request(request, resolved_policy),
        resolved_policy,
        call_deadline=call_deadline,
        session_id=session_id,
    )
    if call_deadline is not None and call_deadline.seconds_left() <= 0:
        return CompletionExecutionFailed(
            failure=CompletionFailure(
                kind="timeout",
                message=_call_deadline_message(call_deadline),
            )
        )
    return resolved, call_deadline


async def _resolve_image_sources[RequestT: CompletionRequest](
    request: RequestT,
    policy: CompletionRequestPolicy,
    *,
    call_deadline: _CallDeadline | None,
    session_id: str | None = None,
) -> RequestT:
    """Resolve within the policy's limits, and never past the call deadline."""

    timeout_seconds = policy.image_source_timeout_seconds
    if call_deadline is not None:
        timeout_seconds = min(timeout_seconds, call_deadline.seconds_left())
    return await resolve_image_sources(
        request,
        session_id=session_id,
        timeout_seconds=timeout_seconds,
        max_bytes=policy.max_resolved_image_bytes,
        max_concurrent=policy.max_concurrent_image_resolutions,
        retry_attempts=policy.image_source_retries,
        retry_delay_seconds=policy.image_source_retry_delay_seconds,
    )


async def _execute_completion(
    request: CompletionRequest,
    provider: CompletionProvider,
    live_output: CompletionDeltaPublisher,
    on_finished: CompletionFinishedHook | None,
    *,
    first_output_timeout_seconds: float | None,
    idle_timeout_seconds: float | None,
    call_deadline: _CallDeadline | None,
    showed_live_output: Callable[[], bool] | None,
    on_response_identified: Callable[[ModelResponseIdentified | None], None] | None,
    stream_clock: StreamClock | None,
    policy: CompletionRequestPolicy | None,
    operations: "_ModelOperations | None",
    retry_reporter: ModelCallRetryReporter | None,
) -> CompletionExecutionResult:
    """Run `execute_completion`, recording each provider call in `operations` if given.

    `call_deadline` started before the source images were resolved.
    """

    try:
        # The one guard of every provider: a source image never reaches one unresolved.
        require_resolved(request)
    except UnsupportedCompletionRequestError as error:
        return CompletionExecutionFailed(failure=error.failure)
    async with (
        retry_notices_scope(retry_reporter) as notices,
        sleep_epoch_scope(
            (policy or DEFAULT_COMPLETION_REQUEST_POLICY).max_time_with_sleep_seconds,
            (policy or DEFAULT_COMPLETION_REQUEST_POLICY).retry_seconds_after_sleep,
        ) as sleeps,
    ):
        resolved_policy = policy or DEFAULT_COMPLETION_REQUEST_POLICY
        request = shape_completion_request(request, resolved_policy)
        output = _AttemptOutput(live_output)
        if operations is not None:
            on_response_identified = operations.identify
        retries = 0
        seen_sleeps = sleeps.observe()
        # The failure of the latest attempt that was retried from the start.
        cause: Exception | None = None
        guard: StreamGuard | None = None
        call_deadline_scope = asyncio.timeout_at(
            None if call_deadline is None else call_deadline.at
        )
        try:
            async with call_deadline_scope:
                while True:
                    guard = StreamGuard(
                        first_output_timeout_seconds, idle_timeout_seconds, clock=stream_clock
                    )
                    if operations is not None:
                        operations.start(guard)
                    try:
                        with activate_stream_guard(guard):
                            outcome = await _execute_attempt(
                                request,
                                provider,
                                output,
                                on_finished,
                                showed_live_output=showed_live_output,
                                on_response_identified=on_response_identified,
                                policy=resolved_policy,
                                guard=guard,
                                notices=notices,
                                slept_during_attempt=partial(
                                    _slept_since, sleeps, sleeps.observe()
                                ),
                            )
                    except _FailedReplyError as failed:
                        if operations is not None:
                            operations.finish(
                                ModelOperationFailed(failure=failed.failure, usage=failed.usage)
                            )
                        return CompletionExecutionFailed(
                            failure=failure_after_retries(failed.failure, retries + 1)
                        )
                    except _InterruptedStreamError as interrupted:
                        if operations is not None:
                            operations.finish(_broken_attempt_outcome(interrupted))
                        if (now_sleeps := sleeps.observe()) != seen_sleeps:
                            seen_sleeps, retries = now_sleeps, 0
                        next_delay_seconds = _next_stream_retry_delay_seconds(
                            retries, resolved_policy.stream_retries, sleeps
                        )
                        if next_delay_seconds is None:
                            if isinstance(interrupted.error, CompletionError):
                                return CompletionExecutionFailed(
                                    failure=failure_after_retries(
                                        interrupted.error.failure, retries + 1
                                    )
                                )
                            raise interrupted.error from None
                        cause = interrupted.error
                    else:
                        if operations is not None:
                            operations.finish(_model_operation_outcome(outcome))
                        if isinstance(outcome, CompletionExecutionFailed):
                            # A retry from the start can fail before its output too.
                            return CompletionExecutionFailed(
                                failure=failure_after_retries(outcome.failure, retries + 1)
                            )
                        return outcome
                    retries += 1
                    delay_seconds = next_delay_seconds
                    logger.warning(
                        "Retrying model completion from the start",
                        action_id=request.action_id,
                        retry_attempt=retries,
                        delay_seconds=round(delay_seconds, 2),
                        error_type=type(cause).__name__,
                        error=str(cause),
                    )
                    # The failed attempt's response is not the retry's.
                    if on_response_identified is not None:
                        on_response_identified(None)
                    output.start_retry()
                    # The backoff is not the failed attempt's output (see the deadline below), also
                    # while the retry is announced: a deadline then ends the call as that attempt.
                    guard.hold()
                    if notices is not None:
                        category, detail = retry_notice(cause)
                        delay_seconds = await notices.announce(
                            category=category, detail=detail, delay_seconds=delay_seconds
                        )
                    await asyncio.sleep(delay_seconds)
        except TimeoutError:
            if call_deadline is not None and call_deadline_scope.expired():
                if notices is not None:
                    # The deadline cuts a clear still sending; the scope's clear sends it again.
                    await notices.cut_started_clear()
                # Returned, not raised, so a sink records a failed call, not a cancelled one.
                message = _call_deadline_message(call_deadline)
                retry_after = guard.retry_after_seconds if guard is not None else None
                if retry_after is None:
                    if cause is not None and guard is not None and not guard.output_started:
                        # A retry cut off before it answered must not end the call worse than no
                        # retry: the call fails as the attempt it retried did, not saying it was
                        # retried, as the deadline may have stopped the retry before it reached
                        # the model. The retry's own operation still ends as a timeout.
                        if operations is not None:
                            operations.finish(
                                ModelOperationFailed(
                                    failure=CompletionFailure(kind="timeout", message=message)
                                )
                            )
                        if isinstance(cause, CompletionError):
                            return CompletionExecutionFailed(failure=cause.failure)
                        raise cause from None
                    return CompletionExecutionFailed(
                        failure=CompletionFailure(kind="timeout", message=message)
                    )
                return CompletionExecutionFailed(
                    failure=CompletionFailure(
                        kind="timeout",
                        message=(
                            f"{message} The model provider asked to retry in {retry_after:g} s."
                        ),
                        retryable=True,
                        details={"retry_after_seconds": retry_after},
                    )
                )
            raise


async def _execute_attempt(
    request: CompletionRequest,
    provider: CompletionProvider,
    live_output: CompletionDeltaPublisher,
    on_finished: CompletionFinishedHook | None,
    *,
    showed_live_output: Callable[[], bool] | None,
    on_response_identified: Callable[[ModelResponseIdentified | None], None] | None,
    policy: CompletionRequestPolicy,
    guard: StreamGuard,
    notices: ModelCallRetryNotices | None,
    slept_during_attempt: Callable[[], bool],
) -> CompletionExecutionResult:
    """Run one attempt of a call; raise `_InterruptedStreamError` for a broken stream.

    Raise `_FailedReplyError` for a reply that fails after it reported its usage, so its
    model operation reports the usage the provider gave.

    A connection lost before the model's first item is nobody's to retry, but for a sleep of the
    machine during the attempt, which kills the connection of a long wait for a first token:
    `slept_during_attempt` makes such a loss a broken stream too, if it is one that opening the
    stream would retry (not a rejected certificate, a wrong proxy or URL). A reply that already
    finished is never thrown away.
    """

    reasoning_watch = _ReasoningWatch.for_request(request, policy)
    assembler = CompletionResultAssembler(purpose=request.purpose)
    result = None
    usage = None
    # The latest usage the provider reported before the finished item, which replaces it.
    reported: CompletionUsage | None = None
    # Whether the model produced anything in this attempt: a later failure is
    # retried from the start.
    started = False
    try:
        cancelling_before = _cancelling_count()
        stream = provider.complete(request)
        try:
            async for item in guard.watch(stream, starts_output=is_model_output):
                started = True
                if notices is not None:
                    # The provider answered this attempt: no retry is pending any more. The
                    # clear runs while the stream is read on, so it overlaps the model's think
                    # time and never delays the time to first token.
                    notices.start_clear()
                if isinstance(item, ModelCallProgress):
                    if item.event == "answer_started" and reasoning_watch is not None:
                        reasoning_watch.answer_started()
                    # A provider that makes a second model call gives it its own wait.
                    if item.event == "call_started":
                        if on_response_identified is not None:
                            on_response_identified(None)
                        guard.expect_first_output()
                        # The call before it ended without its finished item, after it reported
                        # usage. Cleared before the hook runs, so a cancel during it does not
                        # charge the usage again on the way out.
                        previous, reported = reported, None
                        if previous is not None and on_finished is not None:
                            await _call_finished_hook(on_finished, previous, final=False)
                    continue
                if result is not None:
                    raise RuntimeError("model stream emitted data after its finished item")
                if isinstance(item, ModelResponseIdentified):
                    if on_response_identified is not None and (
                        item.response_id or item.response_model
                    ):
                        on_response_identified(item)
                    continue
                if isinstance(item, ModelUsageReported):
                    reported = item.usage
                    continue
                if isinstance(item, ModelCompletionFinished):
                    # The finished item's usage replaces what the call reported before it.
                    usage, reported = item.usage, None
                    # Before the reply is checked: an empty reply consumed its tokens too.
                    if on_finished is not None:
                        await _call_finished_hook(on_finished, usage, final=True)
                    result = assembler.finish(
                        finish_reason=item.finish_reason,
                        usage=usage,
                    )
                    continue
                assembler.push(item)
                if notices is not None:
                    # Clients get the clear before the output that follows it.
                    await notices.clear()
                await live_output.publish(item)
                if reasoning_watch is not None and reasoning_watch.passed_limit(item):
                    await _close_quietly(stream, cancelling_before=cancelling_before)
                    result = assembler.finish(
                        finish_reason="length",
                        usage=CompletionUsage(
                            input_tokens=estimate_input_tokens(request),
                            output_tokens=reasoning_watch.estimated_tokens,
                        ),
                    )
                    # The usage is estimated, so neither the outcome nor the hook reports it,
                    # even if the provider sent an early usage report before the limit hit.
                    if on_finished is not None:
                        await _call_finished_hook(on_finished, None, final=True)
                    return CompletionExecutionSucceeded(result=result)
        except StreamStalledError as stalled:
            if result is None and not guard.output_started:
                # Before any output, the host retries with a fresh call deadline.
                raise
            await _close_quietly(stream, cancelling_before=cancelling_before)
            if result is None:
                error = CompletionError(stream_timeout_failure(str(stalled)))
                # `retry_notice()` reads the cause to report a timeout.
                error.__cause__ = stalled
                raise _InterruptedStreamError(error, usage=reported) from stalled
        if result is None:
            # A stream cut off upstream: once it started, it is retried as a broken stream.
            raise CompletionError(
                CompletionFailure(
                    kind="incomplete",
                    message="model stream ended without a finished item",
                    retryable=True,
                )
            )
        return CompletionExecutionSucceeded(result=result, usage=usage)
    except StreamStalledError as stalled:
        if showed_live_output is not None and showed_live_output():
            failure = stream_timeout_failure(str(stalled))
            if reported is not None:
                # Its model operation reports the usage too; `finally` charges it.
                raise _FailedReplyError(failure, reported) from stalled
            return CompletionExecutionFailed(failure=failure)
        raise
    except CompletionError as error:
        if result is None and usage is None:
            # A reply the provider aborted, or cut off, after reporting its usage consumed its
            # tokens too.
            final = error.usage is not None
            usage = error.usage if final else reported
            if usage is not None and on_finished is not None:
                await _call_finished_hook(on_finished, usage, final=final)
        # A stall or a host's own stream timeout is not a broken stream: the host decides.
        if (
            started
            and result is None
            and error.failure.retryable
            and error.failure.kind != "timeout"
        ):
            # An empty reply has its finished item, so its usage is known.
            raise _InterruptedStreamError(error, usage=usage) from error
        if result is None and usage is not None:
            # A reply refused after it reported its usage, as a filtered one after its finished
            # item, consumed its tokens.
            raise _FailedReplyError(error.failure, usage) from error
        return CompletionExecutionFailed(failure=error.failure)
    # httpx2 for a host's provider on the client of mistralai 3.x; a TLS fault while the body
    # streams arrives as a bare `ssl.SSLError`.
    except TRANSPORT_ERRORS as error:
        if result is None and (
            started or (is_retryable_httpx_error(error) and slept_during_attempt())
        ):
            raise _InterruptedStreamError(error) from error
        raise
    finally:
        if result is None and usage is None and reported is not None and on_finished is not None:
            # A call cut off after it reported usage, a cancelled or stalled one included,
            # consumed that usage.
            await _call_finished_hook(on_finished, reported, final=False)


async def execute_observed_completion(
    request: CompletionRequestVariant,
    provider: CompletionProvider,
    live_output: CompletionDeltaPublisher,
    *,
    sink: ObservabilitySink | None,
    provider_name: str,
    model: str,
    next_attempt: Callable[[], int],
    on_finished: CompletionFinishedHook | None = None,
    first_output_timeout_seconds: float | None = None,
    idle_timeout_seconds: float | None = None,
    call_deadline_seconds: float | None = None,
    showed_live_output: Callable[[], bool] | None = None,
    genai_parent: GenAISpanParent | None = None,
    stream_clock: StreamClock | None = None,
    policy: CompletionRequestPolicy | None = None,
    retry_reporter: ModelCallRetryReporter | None = None,
    session_id: str | None = None,
) -> CompletionExecutionResult:
    """Run `execute_completion` while emitting a model operation to `sink` per provider call.

    A call that fails because the provider refused the request's images is also logged and
    counted, with `provider_name` and `model` (`image_refusal_telemetry`).

    Each provider call is its own model operation, so a stream retried from the start
    records the broken attempt and the retry separately. `next_attempt` numbers them: it
    is called once per provider call. The source images are resolved once, before any
    provider call, so the operations record the request the provider receives; one that
    cannot be read right now is retried internally within the resolution time limit before
    degrading to unavailable text. Its resolution counts against the call deadline.
    """

    # Observe the request the provider receives: a standalone compaction drops its tools, and
    # a source image gets its bytes.
    prepared = await _prepare_completion(
        request, policy, call_deadline_seconds, session_id=session_id
    )
    if isinstance(prepared, CompletionExecutionFailed):
        return prepared
    resolved_request, call_deadline = prepared
    sink = guarded_sink(sink)
    if sink is None:
        outcome = await _execute_completion(
            resolved_request,
            provider,
            live_output,
            on_finished,
            first_output_timeout_seconds=first_output_timeout_seconds,
            idle_timeout_seconds=idle_timeout_seconds,
            call_deadline=call_deadline,
            showed_live_output=showed_live_output,
            on_response_identified=None,
            stream_clock=stream_clock,
            policy=policy,
            operations=None,
            retry_reporter=retry_reporter,
        )
        report_image_refusal(outcome, resolved_request, provider=provider_name, model=model)
        return outcome

    description = _described_request(provider, resolved_request)

    def operation_started(attempt: int) -> ModelOperationStarted:
        return ModelOperationStarted(
            action_id=resolved_request.action_id,
            turn_id=resolved_request.turn_id,
            provider=provider_name,
            model=model,
            purpose=resolved_request.purpose,
            attempt=attempt,
            request=resolved_request,
            parent=genai_parent,
            sampling=description.sampling,
            output_type=description.output_type,
            request_stream=description.request_stream,
        )

    operations = _ModelOperations(sink, operation_started, next_attempt)
    try:
        outcome = await _execute_completion(
            resolved_request,
            provider,
            live_output,
            on_finished,
            first_output_timeout_seconds=first_output_timeout_seconds,
            idle_timeout_seconds=idle_timeout_seconds,
            call_deadline=call_deadline,
            showed_live_output=showed_live_output,
            on_response_identified=None,
            stream_clock=stream_clock,
            policy=policy,
            operations=operations,
            retry_reporter=retry_reporter,
        )
    except asyncio.CancelledError:
        operations.finish(ModelOperationCancelled())
        raise
    except Exception as error:
        operations.finish(ModelOperationErrored(error_type=type(error).__name__))
        raise
    # A call deadline stops an attempt whose operation is still open.
    operations.finish(_model_operation_outcome(outcome))
    report_image_refusal(outcome, resolved_request, provider=provider_name, model=model)
    return outcome


type _ModelOperationOutcome = (
    ModelOperationCompleted | ModelOperationFailed | ModelOperationCancelled | ModelOperationErrored
)


@dataclass
class _OpenOperation:
    started: ModelOperationStarted
    # The guard of this provider call: it times the first output of the try that produced it.
    guard: StreamGuard
    identity: ModelResponseIdentified | None = None


class _ModelOperations:
    """Record each provider call of one completion as its own model operation."""

    def __init__(
        self,
        sink: ObservabilitySink,
        operation_started: Callable[[int], ModelOperationStarted],
        next_attempt: Callable[[], int],
    ) -> None:
        self._sink = sink
        self._operation_started = operation_started
        self._next_attempt = next_attempt
        self._open: _OpenOperation | None = None

    def identify(self, item: ModelResponseIdentified | None) -> None:
        if self._open is not None:
            self._open.identity = item

    def start(self, guard: StreamGuard) -> None:
        started = self._operation_started(self._next_attempt())
        self._open = _OpenOperation(started=started, guard=guard)
        self._sink.emit(started)

    def finish(self, outcome: _ModelOperationOutcome) -> None:
        """Finish the open operation, if any."""

        operation = self._open
        if operation is None:
            return
        self._open = None
        self._sink.emit(
            _model_operation_finished(
                operation.started,
                outcome=outcome,
                identity=operation.identity,
                time_to_first_token_seconds=operation.guard.time_to_first_output,
            )
        )


def _model_operation_outcome(outcome: CompletionExecutionResult) -> _ModelOperationOutcome:
    if isinstance(outcome, CompletionExecutionSucceeded):
        return ModelOperationCompleted(response=outcome.result, usage=outcome.usage)
    return ModelOperationFailed(failure=outcome.failure)


def _broken_attempt_outcome(interrupted: "_InterruptedStreamError") -> _ModelOperationOutcome:
    if isinstance(interrupted.error, CompletionError):
        return ModelOperationFailed(failure=interrupted.error.failure, usage=interrupted.usage)
    return ModelOperationErrored(error_type=type(interrupted.error).__name__)


class _ReasoningWatch:
    """Track an in-context compaction reply's reasoning against the policy's limit.

    Only a reply that is still reasoning is stopped: once answer text or a tool call
    arrives, what the model writes is kept whatever its reasoning cost. Reasoning in the
    provider event that starts the answer is not counted: an `"answer_started"` progress
    item comes before it. It stops on the reasoning item that takes the count past the
    limit, and that item is kept, as in the local harness. Redacted reasoning is still
    reasoning, so it keeps the watch on, but it is not counted: its opaque size has no
    token meaning.
    """

    def __init__(self, limit_tokens: int) -> None:
        self._limit_tokens = limit_tokens
        self._reasoning_bytes = 0
        self._answering = False

    @classmethod
    def for_request(
        cls, request: CompletionRequest, policy: CompletionRequestPolicy
    ) -> "_ReasoningWatch | None":
        limit_tokens = compaction_reasoning_limit_tokens(request, policy)
        return None if limit_tokens is None else cls(limit_tokens)

    @property
    def estimated_tokens(self) -> int:
        return approximate_tokens(self._reasoning_bytes)

    def answer_started(self) -> None:
        """Stop counting: the provider event that follows starts the answer."""
        self._answering = True

    def passed_limit(self, item: ModelCompletionDelta) -> bool:
        """Count ``item`` and return whether the reply should stop after it."""

        if self._answering:
            return False
        if isinstance(item, ModelReasoningTextDelta):
            item_bytes = len(item.text.encode())
        elif isinstance(item, ModelReasoningSummaryDelta):
            item_bytes = len(item.summary.encode())
        elif isinstance(item, ModelReasoningRedactedDelta):
            # Still reasoning, but its opaque size has no token meaning.
            return False
        else:
            self._answering = True
            return False
        self._reasoning_bytes += item_bytes
        return self.estimated_tokens > self._limit_tokens


class _InterruptedStreamError(Exception):
    """A retryable failure after the model started answering, an empty reply included."""

    def __init__(self, error: Exception, *, usage: CompletionUsage | None = None) -> None:
        super().__init__(str(error))
        self.error = error
        self.usage = usage


class _FailedReplyError(Exception):
    """A failure that is not retried, of a reply that reported its usage."""

    def __init__(self, failure: CompletionFailure, usage: CompletionUsage) -> None:
        super().__init__(failure.message)
        self.failure = failure
        self.usage = usage


class _AttemptOutput:
    """Forward live deltas and drop those of a failed attempt before a retry."""

    def __init__(self, live_output: CompletionDeltaPublisher) -> None:
        self._live_output = live_output
        self._published = False
        self._muted = False

    def start_retry(self) -> None:
        if not self._published:
            return
        self._published = False
        if isinstance(self._live_output, RestartableCompletionDeltaPublisher):
            self._live_output.restart()
            return
        self._muted = True

    async def publish(self, delta: ModelCompletionDelta) -> None:
        if self._muted:
            return
        self._published = True
        await self._live_output.publish(delta)


_MAX_RETRY_DELAY_SECONDS = 30.0
_MAX_RETRY_JITTER_SECONDS = 1.0


def _slept_since(sleeps: SleepEpoch, epoch: int) -> bool:
    return sleeps.observe() != epoch


def _next_stream_retry_delay_seconds(
    retries: int, stream_retries: int, sleeps: SleepEpoch
) -> float | None:
    """The wait before the next retry of a broken stream, `None` when it is retried no more.

    Within the window after a sleep that gave retries back the call goes on, as the local runtime
    does within its budget: the layers of the call share one count of retries since the sleep,
    and a retry whose wait, jitter included, would end after the window is not made. A call whose
    retries are off (`stream_retries=0`) stays off: a sleep gives retries back to a call that
    has some.
    """
    if sleeps.wake_window_spent():
        return None
    window_seconds = sleeps.wake_window_seconds_left() if stream_retries > 0 else 0.0
    if window_seconds <= 0:
        return None if retries >= stream_retries else _stream_retry_delay_seconds(retries + 1)
    delay_seconds = _stream_retry_delay_seconds(sleeps.count_retry_in_window())
    return None if delay_seconds > window_seconds else delay_seconds


def _stream_retry_delay_seconds(retry_attempt: int) -> float:
    backoff = retry_backoff_seconds(retry_attempt)
    jitter = random.uniform(0, _MAX_RETRY_JITTER_SECONDS)  # noqa: S311 - retry spacing, not security
    return min(backoff + jitter, _MAX_RETRY_DELAY_SECONDS)


_STREAM_CLOSE_TIMEOUT_SECONDS = 5.0


async def _close_quietly(
    stream: AsyncIterator[CompletionStreamItem],
    *,
    cancelling_before: int,
) -> None:
    aclose = getattr(stream, "aclose", None)
    if aclose is None:
        return
    baseline = min(cancelling_before, _cancelling_count())
    # A close error or a close that hangs must not replace the reply already decided.
    close_deadline = asyncio.timeout(_STREAM_CLOSE_TIMEOUT_SECONDS)
    try:
        async with close_deadline:
            await aclose()
    except Exception:
        if close_deadline.expired():
            logger.warning(
                "Model stream did not close in time and was left open",
                timeout_seconds=_STREAM_CLOSE_TIMEOUT_SECONDS,
                error_type=TimeoutError.__name__,
            )
    if _cancelling_count() > baseline:
        raise asyncio.CancelledError from None


type _CloseErrorPolicy = Literal["raise", "log"]
"""What a provider stream's close failure does after the stream ended without an error."""


async def close_provider_stream(
    stream: object,
    *,
    keep_active_error: bool,
    timeout_seconds: float | None = None,
    close_errors: _CloseErrorPolicy = "raise",
    cancelling_before: int = 0,
) -> None:
    """Close a provider's model stream, waiting at most `timeout_seconds`.

    Every Host's provider wrapper closes the stream it read with this, so a close that hangs
    never holds a Turn: the stream is left open after the timeout (`_STREAM_CLOSE_TIMEOUT_SECONDS`
    when None), and the timeout is logged, never raised. Raising it would fail a completed
    call, which the Workflow host retries as a new model call. Any other close failure is
    logged when the stream ended with an error (a stall, a failed completion or a
    cancellation), so it does not replace that error. After a stream that ended without an
    error, `close_errors="raise"` raises it, and `close_errors="log"` logs it so the call keeps
    its result. Close failures are logged by type only (a warning once per type with
    `close_errors="log"`, then at debug level), never with their message.

    With `close_errors="log"`, a cancellation of the caller's task propagates even when the
    close turned it into another error, whatever ended the stream, and a `CancelledError` the
    close raises by itself, while nothing cancels the task, is a close failure like any other.
    `cancelling_before` snapshots `Task.cancelling()` at stream start (defaulting to `0` so
    direct callers still propagate pre-close cancellations) so an earlier caught cancellation
    is not mistaken for a live one. With `close_errors="raise"`, a close's `CancelledError`
    always propagates, and an error the close turned a cancellation into is raised as is.
    """
    close = getattr(stream, "aclose", None)
    if close is None:
        return
    baseline = min(cancelling_before, _cancelling_count())
    timeout = _STREAM_CLOSE_TIMEOUT_SECONDS if timeout_seconds is None else timeout_seconds
    close_deadline = asyncio.timeout(timeout)
    close_error: BaseException | None = None
    try:
        async with close_deadline:
            await close()
    except asyncio.CancelledError as error:
        # The timeout turns its own cancellation into TimeoutError, so this is a cancellation
        # of the task, which propagates, or one the close raised by itself.
        if close_errors == "raise" or _cancelling_count() > baseline:
            raise
        close_error = error
    except Exception as error:
        if close_deadline.expired():
            logger.warning(
                "Harness model stream did not close in time and was left open",
                timeout_seconds=timeout,
                error_type=TimeoutError.__name__,
            )
        elif not keep_active_error and close_errors == "raise":
            raise
        else:
            close_error = error
    if close_errors == "log" and _cancelling_count() > baseline:
        # Keep task cancellation (also over timeout or active stream error) without
        # chaining raw provider error text.
        raise asyncio.CancelledError from None
    if close_error is not None:
        _log_close_failure(
            close_error,
            scope="model_stream",
            keep_active_error=keep_active_error,
            deduplicate=close_errors == "log",
            target_logger=logger,
        )


def task_is_cancelling() -> bool:
    """Whether the current task was cancelled, even when the cancel was caught."""

    task = asyncio.current_task()
    return task is not None and task.cancelling() > 0


class ProgressWatchedProvider(DescribedCompletionProvider):
    """Record each provider call of one model attempt, and every item it streams, in `progress`.

    Every Host wraps the attempt's provider in this, so all Hosts read output the same way. A
    caller that stops reading closes the stream; the provider's closes with it within
    `close_timeout_seconds`, and its close error never replaces the error that ended the
    stream. `close_errors` says what a close failure does after a completed stream, including
    teardown errors raised by a provider generator after yielding `ModelCompletionFinished`
    (see `close_provider_stream`).
    """

    def __init__(
        self,
        provider: CompletionProvider,
        progress: ModelAttemptProgress,
        *,
        close_timeout_seconds: float | None = None,
        close_errors: _CloseErrorPolicy = "raise",
    ) -> None:
        self._provider = provider
        self._progress = progress
        self._close_timeout_seconds = close_timeout_seconds
        self._close_errors: _CloseErrorPolicy = close_errors

    def complete(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        return self._watch(request)

    def describe_request(self, request: CompletionRequest) -> CompletionRequestDescription:
        return describe_completion_request(self._provider, request)

    async def _watch(self, request: CompletionRequest) -> AsyncIterator[CompletionStreamItem]:
        self._progress.record_call()
        cancelling_before = _cancelling_count()
        stream = aiter(self._provider.complete(request))
        active_error: BaseException | None = None
        finished = False
        try:
            async for item in stream:
                self._progress.record_item(item)
                if isinstance(item, ModelCompletionFinished):
                    finished = True
                yield item
        except BaseException as error:
            if isinstance(error, Exception) and finished and self._close_errors == "log":
                if _cancelling_count() > cancelling_before:
                    active_error = asyncio.CancelledError()
                    raise active_error from None
                _log_close_failure(
                    error,
                    scope="model_stream",
                    keep_active_error=False,
                    deduplicate=True,
                    target_logger=logger,
                )
                return
            active_error = error
            raise
        finally:
            await close_provider_stream(
                stream,
                keep_active_error=active_error is not None,
                timeout_seconds=self._close_timeout_seconds,
                close_errors=self._close_errors,
                cancelling_before=(
                    _cancelling_count()
                    if isinstance(active_error, asyncio.CancelledError)
                    else cancelling_before
                ),
            )


def _described_request(
    provider: CompletionProvider, request: CompletionRequestVariant
) -> CompletionRequestDescription:
    """Read the request a built-in provider describes; an extension's request is its own.

    The description only feeds telemetry, so one that fails to read, or that is not a
    `CompletionRequestDescription`, is left off the span rather than stopping the completion.
    """
    try:
        description = describe_completion_request(provider, request)
    except Exception as error:
        logger.debug("Completion request description failed", error_type=type(error).__name__)
        return CompletionRequestDescription()
    if not isinstance(description, CompletionRequestDescription):
        logger.debug(
            "Completion request description ignored", result_type=type(description).__name__
        )
        return CompletionRequestDescription()
    return description


def _model_operation_finished(
    started: ModelOperationStarted,
    *,
    outcome: _ModelOperationOutcome,
    identity: ModelResponseIdentified | None,
    time_to_first_token_seconds: float | None,
) -> ModelOperationFinished:
    return ModelOperationFinished(
        action_id=started.action_id,
        turn_id=started.turn_id,
        provider=started.provider,
        model=started.model,
        purpose=started.purpose,
        attempt=started.attempt,
        outcome=outcome,
        response_id=None if identity is None else identity.response_id,
        response_model=None if identity is None else identity.response_model,
        time_to_first_token_seconds=time_to_first_token_seconds,
    )


__all__ = [
    "CompletionDeltaPublisher",
    "RestartableCompletionDeltaPublisher",
    "StreamStalledError",
    "close_provider_stream",
    "execute_completion",
    "execute_observed_completion",
    "stream_timeout_failure",
    "task_is_cancelling",
]
