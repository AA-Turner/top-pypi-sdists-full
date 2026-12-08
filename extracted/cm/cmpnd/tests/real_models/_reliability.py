"""Keep real-LLM / external-dependency stress failures honest.

These stress tests run on the merge-queue gate against a live staging stack
with real model providers and (inside deployed ReAct tools) the live Wikipedia
API. That real-provider coverage is the point of the lane — but a red gate must
mean *cmpnd* broke, not that Groq/Wikipedia hiccupped or that the model phrased
a valid answer in words our allowlist didn't anticipate. Neither of those is a
regression a PR author can fix, so neither should block their merge.

Two primitives draw that line:

- ``tolerate_external_outage`` — a call into an upstream we don't own (a real
  LM, Wikipedia) that times out or can't connect becomes a *skip*, not a
  failure. The test couldn't run, through no fault of ours.
- ``soft_content_check`` — the platform ran the program and returned well-formed
  output, but the model's *content* didn't match what we hoped for. That's model
  nondeterminism, so it's a warning (visible in the run summary via ``-rs`` /
  ``-W``), not a gate failure.

Everything the platform is actually on the hook for — deploy succeeds, execute
returns the declared output fields, traces/spans/token counts are recorded —
stays a hard assertion in the tests themselves.
"""

from __future__ import annotations

import signal
import warnings
from contextlib import contextmanager
from typing import TYPE_CHECKING

import httpx
import pytest
import requests

from cmpnd.deployment_runs import RunSubmissionUncertain, RunWaitTimeout
from cmpnd.execution import RetryableProviderError

MODEL_FORMAT_OR_PROVIDER_FAILURE = pytest.mark.flaky(
    reruns=2,
    reruns_delay=120,
    only_rerun=["AdapterParseError", RetryableProviderError.__name__],
)

if TYPE_CHECKING:
    from collections.abc import Generator

# Failures that mean an upstream we don't own was unreachable or too slow — never
# a cmpnd regression. Client-side timeouts talking to our own endpoint count too:
# a deployed ReAct loop's wall-clock is dominated by the external LM + Wikipedia
# calls it makes server-side, so a read timeout there is upstream latency, not a
# broken executor. A genuine executor error surfaces as a 4xx or a 5xx *other*
# than 504, which stays a hard failure — see the 504 note below.
#
# `RunWaitTimeout` is the same client-side timeout one layer up: `client.run_deployment()`
# stopped waiting on an accepted run within its local budget, so it counts like a
# read timeout. A lost submission reply surfaces as `RunSubmissionUncertain` with
# the transport error as its cause, which the cause walk below recognizes.
_EXTERNAL_ERRORS: tuple[type[BaseException], ...] = (
    RunWaitTimeout,
    httpx.TimeoutException,
    httpx.ConnectError,
    httpx.RemoteProtocolError,
    requests.exceptions.Timeout,
    requests.exceptions.ConnectionError,
)

# A 504 Gateway Timeout is the gateway-level twin of the read timeout above: the
# ALB in front of staging gives up waiting on that same slow-but-working ReAct
# loop and returns 504 before the client's own read timeout fires. Same upstream
# latency, just surfaced one hop out — so it skips like the other timeouts.
# Every *other* 5xx (a genuine executor 500, a 502/503) stays a hard failure.
# A submission the gateway answered with 504 raises `RunSubmissionUncertain`
# carrying that status, and counts the same way.
_GATEWAY_TIMEOUT = 504


@contextmanager
def tolerate_external_outage(what: str) -> Generator[None]:
    """Skip (don't fail) when an external dependency is unreachable or too slow."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001 — re-raised below unless external
        if is_external_outage(exc):
            pytest.skip(
                f"{what} unavailable — {type(exc).__name__}: {exc} (external dependency, not a cmpnd regression)"
            )
        raise


def is_external_outage(exc: BaseException) -> bool:
    """Classify an already-caught exception the way ``tolerate_external_outage``
    would — an external-dependency timeout / unreachable (including a 504). For
    call sites that can't wrap the call in the context manager and must decide
    after the fact, e.g. a ``ThreadPoolExecutor`` worker whose exception is
    collected and re-examined on the main thread (``pytest.skip`` only works
    there).

    Walks the ``__cause__`` chain so an SDK-wrapped transport error also counts
    — e.g. ``cmpnd.optimization._request`` re-raises an httpx timeout as
    ``OptimizeError(...) from exc``; the ``OptimizeError`` itself isn't
    external, but the httpx timeout it wraps is.

    Also recognizes a 504 the SDK surfaces *without* an httpx cause: an ALB
    gateway timeout on optimize initiate/poll comes back as
    ``OptimizeError(..., status_code=504)`` (no ``__cause__``), so a bare
    ``status_code == 504`` on any link counts as the same upstream-latency
    outage. Every other status (a 4xx, a 500/502/503) stays a hard failure."""
    seen: set[int] = set()
    link: BaseException | None = exc
    while link is not None and id(link) not in seen:
        seen.add(id(link))
        if isinstance(link, httpx.HTTPStatusError):
            if link.response.status_code == _GATEWAY_TIMEOUT:
                return True
        elif isinstance(link, RunSubmissionUncertain):
            if link.status_code == _GATEWAY_TIMEOUT:
                return True
        elif getattr(link, "status_code", None) == _GATEWAY_TIMEOUT:
            return True
        elif isinstance(link, _EXTERNAL_ERRORS):
            return True
        link = link.__cause__
    return False


def is_search_timeout(exc: BaseException) -> bool:
    """Say whether serve answered a trace search with its own time limit.

    ``POST /api/v1/traces/search`` answers a search that runs past its budget
    with 422 and ``error_code`` ``search_timed_out``. After a stress run that
    is the same staging latency a read timeout shows, surfaced by serve
    instead of the client. It is not an external outage, so
    ``is_external_outage`` does not count it. A caller that tolerates a slow
    search checks it on its own. Every other 422 stays a failure."""
    if not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code != 422:
        return False
    try:
        body = exc.response.json()
    except ValueError:
        return False
    return isinstance(body, dict) and body.get("error_code") == "search_timed_out"


@contextmanager
def skip_if_slower_than(seconds: int, what: str) -> Generator[None]:
    """Skip (don't fail) when ``what`` runs past ``seconds``.

    The third reliability primitive, for the outage a raised error cannot signal. A
    provider that answers every call late but throttle-free and error-free never raises,
    and GEPA scores each slow call at ``failure_score`` and grinds through its whole budget,
    so neither ``tolerate_external_outage`` nor a per-call timeout fires and the run rides
    the job's 40-minute cap. A wall-clock ceiling turns that into a skip within minutes,
    the same verdict ``tolerate_external_outage`` gives a provider that errors, so a slow
    provider bounces a PR no more than an unreachable one does.

    The ceiling is blind to cause, so a genuine cmpnd slowdown past it skips too. Set it far
    enough above a healthy run that only a degraded provider reaches it.

    ``pytest.skip`` raises ``Skipped``, a ``BaseException``. That is deliberate: GEPA
    catches ``Exception`` around each rollout, so a plain exception raised at the deadline
    would be swallowed and scored rather than ending the run. ``SIGALRM`` fires on the
    calling thread, which the stress lane runs on (single-process pytest, no xdist), and it
    reaches the main thread even while a GEPA compile waits on its own thread pool.
    """

    def _fire(signum: int, frame: object) -> None:
        pytest.skip(f"{what} exceeded {seconds}s — provider too slow to run the gate, not a cmpnd regression")

    previous = signal.signal(signal.SIGALRM, _fire)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def soft_content_check(ok: bool, message: str) -> None:  # noqa: FBT001
    """Warn instead of failing when the model's output content misses our
    expectation. The platform did its job (it ran the program and returned
    output); the model just chose different words, which must not red the gate."""
    if not ok:
        warnings.warn(message, stacklevel=2)
