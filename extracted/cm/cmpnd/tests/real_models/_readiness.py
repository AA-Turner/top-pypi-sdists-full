"""Bounded publication polling for stress-test read assertions."""

from __future__ import annotations

import time
import urllib.error
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from typing import Generic, TypeAlias, TypeVar

T = TypeVar("T")
RemainingTimeout = Callable[[], float | None]
TraceSearch: TypeAlias = Callable[[str, float], Sequence[Mapping[str, object]]]
TraceDetail: TypeAlias = Callable[[str, float], Mapping[str, object]]


@dataclass(frozen=True)
class PublicationResult(Generic[T]):
    """The last scoped read and whether it became visible before the deadline."""

    published: bool
    value: T | None


@dataclass(frozen=True)
class ScopeSourceEvidence:
    """The source-span model names observed for every required deployment."""

    complete: bool
    models_by_scope: dict[str, set[str | None]]


def read_scope_source_models(
    deployment_ids: Sequence[str],
    search_traces: TraceSearch,
    get_trace: TraceDetail,
    remaining_timeout: RemainingTimeout,
    *,
    fake_prefix: str,
) -> ScopeSourceEvidence:
    """Read every scoped trace detail while the shared deadline permits it.

    The collection summary does not own source model names, so this function
    reads each listed trace's spans instead. It returns incomplete evidence if
    the deadline runs out before every required collection and trace detail.
    """
    models_by_scope: dict[str, set[str | None]] = {deployment_id: set() for deployment_id in deployment_ids}

    for deployment_id in deployment_ids:
        timeout = remaining_timeout()
        if timeout is None:
            return ScopeSourceEvidence(complete=False, models_by_scope=models_by_scope)
        traces = search_traces(deployment_id, timeout)

        for trace in traces:
            trace_id = trace.get("trace_id")
            assert isinstance(trace_id, str) and trace_id, "the trace collection returned no trace id"

            timeout = remaining_timeout()
            if timeout is None:
                return ScopeSourceEvidence(complete=False, models_by_scope=models_by_scope)
            detail = get_trace(trace_id, timeout)
            spans = detail.get("spans")
            assert isinstance(spans, list), f"trace {trace_id} did not return source spans"

            source_models: set[str | None] = set()
            for span in spans:
                assert isinstance(span, Mapping), f"trace {trace_id} returned an invalid source span"
                model = span.get("model_name")
                assert model is None or isinstance(model, str), f"trace {trace_id} returned an invalid model name"
                source_models.add(model)
            assert_no_fake_models(source_models, fake_prefix=fake_prefix)
            models_by_scope[deployment_id].update(source_models)

    return ScopeSourceEvidence(complete=True, models_by_scope=models_by_scope)


def assert_no_fake_models(models: Collection[str | None], *, fake_prefix: str) -> None:
    """Fail as soon as a scoped trace reports a stand-in model."""
    faked = {model for model in models if model and model.startswith(fake_prefix)}
    assert not faked, f"the run scored against the fake provider: {faked}"


def real_model_is_published(models: Collection[str | None], *, model: str, fake_prefix: str) -> bool:
    """Require the configured model while preserving its scalar identifier check."""
    assert_no_fake_models(models, fake_prefix=fake_prefix)
    return any(candidate and model.split("/", 1)[1] in candidate for candidate in models)


def each_scope_has_real_model(
    evidence: ScopeSourceEvidence,
    *,
    model: str,
    fake_prefix: str,
) -> bool:
    """Require a real model in every deployment, never a baseline substitute."""
    return evidence.complete and all(
        real_model_is_published(models, model=model, fake_prefix=fake_prefix)
        for models in evidence.models_by_scope.values()
    )


def read_tolerating_timeout(
    read: Callable[[RemainingTimeout], T],
    unpublished: T,
) -> Callable[[RemainingTimeout], T]:
    """Wrap a read so a request timeout counts as "not published yet".

    Only a timeout is tolerated: a read-phase ``TimeoutError`` (a socket timeout
    after the request was sent) and a connect-phase ``urllib.error.URLError``
    whose ``.reason`` is a timeout. Inside a bounded poll that is not a failure —
    the value is simply not visible yet — so return ``unpublished`` and let
    ``wait_for_publication`` poll again to the deadline, rather than crashing the
    whole run on one slow request. Other ``URLError`` reasons (DNS, TLS,
    connection refused) propagate: they are real misconfigurations to surface, not
    "not published yet", so they must fail rather than be retried to the deadline.
    Every other exception still surfaces too, so a real HTTP error (which the
    callers raise as ``AssertionError``) still fails fast. ``socket.timeout`` is an
    alias of ``TimeoutError``, so the checks cover it. Pair with
    ``wait_for_publication``'s ``read_timeout`` cap, which bounds how long each
    such request can block before it is retried.
    """

    def wrapped(remaining_timeout: RemainingTimeout) -> T:
        try:
            return read(remaining_timeout)
        except TimeoutError:
            return unpublished
        except urllib.error.URLError as exc:
            # URLError also wraps DNS / TLS / connection-refused failures, which
            # are real problems to surface — not "not published yet". Only a
            # connect-phase timeout (its reason is a timeout) is tolerated.
            if isinstance(exc.reason, TimeoutError):
                return unpublished
            raise

    return wrapped


def wait_for_publication(
    read: Callable[[RemainingTimeout], T],
    ready: Callable[[T], bool],
    *,
    timeout: float = 90.0,
    interval: float = 3.0,
    read_timeout: float = 10.0,
) -> PublicationResult[T]:
    """Read until ``ready`` observes publication within one monotonic deadline.

    ``read`` receives a ``remaining_timeout`` callable and must use a fresh
    positive value for each blocking HTTP request it makes; the HTTP client uses
    that value for network-operation timeouts. That value is capped at
    ``read_timeout`` so one slow request cannot consume the whole window — the loop
    keeps polling to the deadline instead of blocking for the full budget in a
    single attempt. ``read`` should treat a request timeout as "not published yet"
    (wrap it with ``read_tolerating_timeout``) so a slow read is retried rather
    than fatal; other exceptions from either callback surface immediately. This
    helper rejects late results but does not cancel in-flight requests. The
    returned value remains available for a scoped timeout diagnostic, but a result
    observed after the deadline is not accepted.
    """
    deadline = time.monotonic() + timeout
    last_value: T | None = None

    def remaining_timeout() -> float | None:
        remaining = deadline - time.monotonic()
        return remaining if remaining > 0 else None

    def read_budget() -> float | None:
        # Bound each request so a single slow read is capped and the loop can poll
        # again, rather than spending the entire deadline waiting on one request.
        remaining = remaining_timeout()
        return None if remaining is None else min(remaining, read_timeout)

    while remaining_timeout() is not None:
        last_value = read(read_budget)
        if remaining_timeout() is None:
            return PublicationResult(published=False, value=last_value)

        published = ready(last_value)
        if published:
            return PublicationResult(published=remaining_timeout() is not None, value=last_value)

        remaining = remaining_timeout()
        if remaining is None:
            return PublicationResult(published=False, value=last_value)
        time.sleep(min(interval, remaining))

    return PublicationResult(published=False, value=last_value)
