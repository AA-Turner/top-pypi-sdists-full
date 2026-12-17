"""Record Harness API outcomes and latencies, and the memory its Sessions hold, as
OpenTelemetry metrics.

`HarnessMetricsSink` is an `ObservabilitySink`: it records each
`session_command.finished` and `turn.finished` event on one histogram, and the Session
state size a `turn.finished` event carries on another, and ignores every other event. A
Host fans it out next to its own sink, so the API SLA needs no Host change.

`hold_session` registers each Session Runtime a Host opens, by a weak reference: two
observable gauges read, at each collection, how many Sessions this process holds in
memory and the sum of their state sizes. A Session leaves them when it closes, which a
Workflow evicted from its worker's cache does as Temporal tears it down, or once nothing
references it any more and Python frees it.

It uses only the OpenTelemetry metrics API and the process-wide MeterProvider the
host process configures; it never configures an exporter. Without the API, or
without a configured MeterProvider, the sink records nothing.
"""

import threading
import weakref
from collections.abc import Iterable
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from typing import TYPE_CHECKING, Protocol

# Imported at module level so the sink is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from .observability import (
    CALL_REFUSAL_CODES,
    COMMAND_REJECTION_CLASSIFICATION,
    TOOL_CALL_ONLY_CODES,
    TURN_FAILURE_CLASSIFICATION,
    HarnessApi,
    HarnessApiCause,
    HarnessApiOutcome,
    HarnessHost,
    ObservabilityEvent,
    SessionCommandFinished,
    TurnFinished,
)

if TYPE_CHECKING:
    from opentelemetry.metrics import CallbackOptions, Histogram, Observation

API_DURATION_METRIC = "agents_platform.agent_runtime.harness.api.duration_seconds"
"""Exported to Prometheus as ``agents_platform_agent_runtime_harness_api_duration_seconds``."""

# Commands answer in milliseconds; Turns can last up to an hour.
API_DURATION_BUCKETS: tuple[float, ...] = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.075,
    0.1,
    0.25,
    0.5,
    0.75,
    1,
    2.5,
    5,
    10,
    30,
    60,
    120,
    300,
    600,
    1800,
    3600,
)

SESSION_STATE_BYTES_METRIC = "agents_platform.agent_runtime.harness.session.state_bytes"
"""Exported to Prometheus as ``agents_platform_agent_runtime_harness_session_state_bytes``."""

SESSIONS_LIVE_METRIC = "agents_platform.agent_runtime.harness.sessions.live"
"""Exported to Prometheus as ``agents_platform_agent_runtime_harness_sessions_live``."""

SESSIONS_HELD_BYTES_METRIC = "agents_platform.agent_runtime.harness.sessions.held_bytes"
"""Exported to Prometheus as ``agents_platform_agent_runtime_harness_sessions_held_bytes``."""

# From a new Session's few kilobytes to the hundred megabytes of a runaway one.
_SESSION_STATE_BYTES_BUCKETS: tuple[float, ...] = (
    1_000,
    2_500,
    5_000,
    10_000,
    25_000,
    50_000,
    100_000,
    250_000,
    500_000,
    1_000_000,
    2_500_000,
    5_000_000,
    10_000_000,
    25_000_000,
    50_000_000,
    100_000_000,
)

_METER_NAME = "mistralai.vibe.harness"
_HARNESS_DISTRIBUTION = "mistralai-vibe-harness"
# Read once at import: `emit` must not block, and the first read hits the filesystem.
try:
    _HARNESS_VERSION = version(_HARNESS_DISTRIBUTION)
except PackageNotFoundError:
    _HARNESS_VERSION = "unknown"

# Every code the Harness classifies, the set its source-scan test enforces: a command
# can be refused with a Turn failure code (`message_too_large`, a subagent's refusal)
# as well as with a rejection.
_LISTED_CODES = (
    frozenset(TURN_FAILURE_CLASSIFICATION)
    | frozenset(COMMAND_REJECTION_CLASSIFICATION)
    | CALL_REFUSAL_CODES
    | TOOL_CALL_ONLY_CODES
)


class HeldSession(Protocol):
    """A Session Runtime as the held-Session gauges read it."""

    @property
    def held_state_bytes(self) -> int | None:
        """The size of the state it holds now; None once it is closed."""
        ...


class HarnessMetricsSink:
    """Record each Harness API call on the
    ``agents_platform.agent_runtime.harness.api.duration_seconds`` histogram, and the
    Session state size at each Turn end on the
    ``agents_platform.agent_runtime.harness.session.state_bytes`` histogram.

    Its labels are bounded: ``api``, ``outcome``, ``cause``, ``code``, ``harness_host`` and
    ``harness_version``. ``code`` is the failure or refusal code when the Harness lists it,
    ``other`` for a code it does not, and ``none`` without one. ``harness_version`` is the
    installed ``mistralai-vibe-harness`` version, one value per release. The state size
    is labelled by ``outcome``, ``harness_host`` and ``harness_version`` only. Session ids
    and Turn ids stay in the event, never on the metric.
    """

    def __init__(self, *, harness_host: HarnessHost) -> None:
        self._harness_host: HarnessHost = harness_host
        self._duration = _api_duration_histogram()
        self._state_bytes = _session_state_bytes_histogram()
        _register_held_session_gauges()

    def emit(self, event: ObservabilityEvent) -> None:
        match event:
            case SessionCommandFinished():
                self._record(
                    event.api,
                    event.outcome,
                    event.cause,
                    _code_label(event.code),
                    event.duration_seconds,
                )
            case TurnFinished():
                self._record(
                    "turn",
                    event.outcome,
                    event.cause,
                    _code_label(event.code),
                    event.duration_seconds,
                )
                if event.state_bytes is not None:
                    self._record_state_bytes(event.outcome, event.state_bytes)
            case _:
                return

    def _record_state_bytes(self, outcome: HarnessApiOutcome, state_bytes: int) -> None:
        if self._state_bytes is None:
            return
        self._state_bytes.record(
            state_bytes,
            attributes={
                "outcome": outcome,
                "harness_host": self._harness_host,
                "harness_version": _HARNESS_VERSION,
            },
        )

    def _record(
        self,
        api: HarnessApi,
        outcome: HarnessApiOutcome,
        cause: HarnessApiCause,
        code: str,
        duration_seconds: float,
    ) -> None:
        if self._duration is None:
            return
        self._duration.record(
            duration_seconds,
            attributes={
                "api": api,
                "outcome": outcome,
                "cause": cause,
                "code": code,
                "harness_host": self._harness_host,
                "harness_version": _HARNESS_VERSION,
            },
        )


def _code_label(code: str | None) -> str:
    """The code as a metric label: a listed code as is, any other as ``other``, so a
    caller's own codes cannot grow the label's values."""
    if code is None:
        return "none"
    return code if code in _LISTED_CODES else "other"


@cache
def _api_duration_histogram() -> "Histogram | None":
    """Create the histogram once: without a MeterProvider, OpenTelemetry keeps every
    proxy instrument it hands out, so one per Host would grow for the process's life."""
    if _otel_metrics is None:
        return None
    # The global meter delegates to whichever MeterProvider the process sets, even later.
    return _otel_metrics.get_meter(_METER_NAME).create_histogram(
        API_DURATION_METRIC,
        unit="s",
        description="Harness API call and Turn duration, by outcome, cause and code.",
        explicit_bucket_boundaries_advisory=list(API_DURATION_BUCKETS),
    )


@cache
def _session_state_bytes_histogram() -> "Histogram | None":
    """Create the histogram once, as ``_api_duration_histogram`` does."""
    if _otel_metrics is None:
        return None
    return _otel_metrics.get_meter(_METER_NAME).create_histogram(
        SESSION_STATE_BYTES_METRIC,
        unit="By",
        description="Harness Session state size at each Turn end, by outcome.",
        explicit_bucket_boundaries_advisory=list(_SESSION_STATE_BYTES_BUCKETS),
    )


@cache
def _register_held_session_gauges() -> None:
    """Register the held-Session gauges once per process; their callbacks read
    ``_held`` at each collection."""
    if _otel_metrics is None:
        return
    meter = _otel_metrics.get_meter(_METER_NAME)
    meter.create_observable_gauge(
        SESSIONS_LIVE_METRIC,
        callbacks=[_observe_live_sessions],
        # A curly-brace unit is an annotation: Prometheus adds no suffix for it, where "1"
        # would make the gauge `..._sessions_live_ratio`.
        unit="{session}",
        description="Harness Sessions this process holds in memory, by Host.",
    )
    meter.create_observable_gauge(
        SESSIONS_HELD_BYTES_METRIC,
        callbacks=[_observe_held_bytes],
        unit="By",
        description="Sum of the state sizes of the Harness Sessions this process holds, by Host.",
    )


# The Session Runtimes this process opened, by weak reference, with their Host. The gauges
# read it from the exporter's thread while Hosts add to it, hence the lock, which every
# change takes: no weak-reference callback changes it.
_held_lock = threading.Lock()
_held: list[tuple[weakref.ref[HeldSession], HarnessHost]] = []
# Every Host that held a Session in this process: its gauges report 0 once it holds none,
# rather than no value.
_held_hosts: set[HarnessHost] = set()
# A registration prunes freed Sessions once `_held` is longer than this, twice its length
# after the last prune: a registration costs O(1) amortized, and a process that never
# collects metrics keeps at most about twice the entries of the Sessions it holds.
_prune_above = 0


def hold_session(session: HeldSession, harness_host: HarnessHost) -> None:
    """Count ``session`` in the held-Session gauges of ``harness_host`` while it lives and
    is open. Only ``SessionRuntime`` calls it, when a Host opens one.

    Holds only a weak reference: a Session nothing else references leaves the gauges once
    Python frees it, with no close. A Runtime sits in reference cycles, so that waits for
    Python's next cyclic garbage collection; its memory is held until then too.
    """
    if _otel_metrics is None:
        return
    # The gauges read `_held`: registered here too, so a Session counts without a sink.
    _register_held_session_gauges()
    with _held_lock:
        _held.append((weakref.ref(session), harness_host))
        _held_hosts.add(harness_host)
        if len(_held) > _prune_above:
            _prune_held()


def _prune_held() -> None:
    """Drop the freed Sessions from `_held`. The caller holds `_held_lock`."""
    global _prune_above
    _held[:] = [(ref, host) for ref, host in _held if ref() is not None]
    _prune_above = 2 * len(_held)


def _held_sizes() -> dict[HarnessHost, list[int]]:
    """The state size of each open Session this process holds, by Host."""
    with _held_lock:
        _prune_held()
        entries: list[tuple[HeldSession | None, HarnessHost]] = [
            (ref(), host) for ref, host in _held
        ]
        sizes: dict[HarnessHost, list[int]] = {host: [] for host in _held_hosts}
    for session, host in entries:
        if session is None:
            continue
        size = session.held_state_bytes
        if size is not None:
            sizes[host].append(size)
    return sizes


def _observe_live_sessions(_options: "CallbackOptions") -> Iterable["Observation"]:
    return _observations({host: len(sizes) for host, sizes in _held_sizes().items()})


def _observe_held_bytes(_options: "CallbackOptions") -> Iterable["Observation"]:
    return _observations({host: sum(sizes) for host, sizes in _held_sizes().items()})


def _observations(values: dict[HarnessHost, int]) -> list["Observation"]:
    # Only the gauges call this, and they exist only when OpenTelemetry does.
    assert _otel_metrics is not None
    return [
        _otel_metrics.Observation(
            value, {"harness_host": host, "harness_version": _HARNESS_VERSION}
        )
        for host, value in values.items()
    ]


__all__ = [
    "API_DURATION_BUCKETS",
    "API_DURATION_METRIC",
    "SESSIONS_HELD_BYTES_METRIC",
    "SESSIONS_LIVE_METRIC",
    "SESSION_STATE_BYTES_METRIC",
    "HarnessMetricsSink",
]
