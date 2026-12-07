"""Record Harness API outcomes and latencies as OpenTelemetry metrics.

`HarnessMetricsSink` is an `ObservabilitySink`: it records each
`session_command.finished` and `turn.finished` event on one histogram and ignores
every other event. A Host fans it out next to its own sink, so the API SLA needs no
Host change.

It uses only the OpenTelemetry metrics API and the process-wide MeterProvider the
host process configures; it never configures an exporter. Without the API, or
without a configured MeterProvider, the sink records nothing.
"""

from functools import cache
from typing import TYPE_CHECKING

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
    from opentelemetry.metrics import Histogram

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

_METER_NAME = "mistralai.vibe.harness"

# Every code the Harness classifies, the set its source-scan test enforces: a command
# can be refused with a Turn failure code (`message_too_large`, a subagent's refusal)
# as well as with a rejection.
_LISTED_CODES = (
    frozenset(TURN_FAILURE_CLASSIFICATION)
    | frozenset(COMMAND_REJECTION_CLASSIFICATION)
    | CALL_REFUSAL_CODES
    | TOOL_CALL_ONLY_CODES
)


class HarnessMetricsSink:
    """Record each Harness API call on the
    ``agents_platform.agent_runtime.harness.api.duration_seconds`` histogram.

    Its labels are bounded: ``api``, ``outcome``, ``cause``, ``code`` and ``harness_host``.
    ``code`` is the failure or refusal code when the Harness lists it, ``other`` for a
    code it does not, and ``none`` without one. Session ids and Turn ids stay in the
    event, never on the metric.
    """

    def __init__(self, *, harness_host: HarnessHost) -> None:
        self._harness_host: HarnessHost = harness_host
        self._duration = _api_duration_histogram()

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
            case _:
                return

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


__all__ = [
    "API_DURATION_BUCKETS",
    "API_DURATION_METRIC",
    "HarnessMetricsSink",
]
