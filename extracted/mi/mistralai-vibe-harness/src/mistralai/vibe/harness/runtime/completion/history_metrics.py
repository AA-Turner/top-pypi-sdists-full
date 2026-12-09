"""OpenTelemetry metrics for completion history reads, appends, plans, and reconciliation."""

from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Literal

# Imported at module level so the module is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from ..logging import replaying
from .state import CompletionHistoryMode

if TYPE_CHECKING:
    from opentelemetry.metrics import Counter, Histogram

_METER_NAME = "mistralai.vibe.harness"

SHADOW_COMPARISONS_METRIC = "agents_platform.agent_runtime.completion_history.shadow.comparisons"
READ_DURATION_METRIC = "agents_platform.agent_runtime.completion_history.read.duration_seconds"
READ_DOWNLOAD_BYTES_METRIC = "agents_platform.agent_runtime.completion_history.read.download_bytes"
APPEND_WAIT_METRIC = "agents_platform.agent_runtime.completion_history.append.wait_seconds"
PLAN_TOTAL_METRIC = "agents_platform.agent_runtime.completion_history.plan.total"
FALLBACK_TOTAL_METRIC = "agents_platform.agent_runtime.completion_history.fallback.total"
INPUT_MESSAGE_BYTES_METRIC = "agents_platform.agent_runtime.completion_history.input.message_bytes"
RECONCILE_TOTAL_METRIC = "agents_platform.agent_runtime.completion_history.reconcile.total"

_READ_DURATION_BUCKETS: tuple[float, ...] = (
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
    10.0,
)
_READ_DOWNLOAD_BYTES_BUCKETS: tuple[int, ...] = (
    0,
    1_024,
    4_096,
    16_384,
    65_536,
    262_144,
    524_288,
    1_048_576,
    2_097_152,
    4_194_304,
    8_388_608,
    16_777_216,
    33_554_432,
    67_108_864,
)
_APPEND_WAIT_BUCKETS: tuple[float, ...] = (
    0.0,
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
)
_INPUT_MESSAGE_BYTES_BUCKETS: tuple[int, ...] = (
    1_024,
    4_096,
    16_384,
    65_536,
    131_072,
    262_144,
    524_288,
    1_048_576,
    2_097_152,
    4_194_304,
    8_388_608,
    16_777_216,
)

type ShadowComparisonOutcome = Literal["same", "different", "read_failed"]
type ReadOutcome = Literal["ok", "error"]
type CacheOutcome = Literal["hit", "partial", "miss"]
type AppendWaitOutcome = Literal["ok", "timeout", "error"]
type PlanKind = Literal["delta", "full"]
type FallbackReason = Literal["no_store", "mode_changed", "read_error", "too_big", "append_error"]
type InputMessageKind = Literal["delta", "full"]
type ReconcileOutcome = Literal[
    "matched",
    "digest_mismatch",
    "config_changed",
    "missing_metadata",
    "count_exceeded",
]


@dataclass(frozen=True, slots=True)
class _Instruments:
    shadow_comparisons: "Counter"
    read_duration_seconds: "Histogram"
    read_download_bytes: "Histogram"
    append_wait_seconds: "Histogram"
    plan_total: "Counter"
    fallback_total: "Counter"
    input_message_bytes: "Histogram"
    reconcile_total: "Counter"


@cache
def _instruments() -> _Instruments | None:
    if _otel_metrics is None:
        return None
    meter = _otel_metrics.get_meter(_METER_NAME)
    return _Instruments(
        shadow_comparisons=meter.create_counter(
            SHADOW_COMPARISONS_METRIC,
            unit="{comparison}",
            description="Completion history shadow comparison outcomes.",
        ),
        read_duration_seconds=meter.create_histogram(
            READ_DURATION_METRIC,
            unit="s",
            description="Duration of completion history store reads.",
            explicit_bucket_boundaries_advisory=list(_READ_DURATION_BUCKETS),
        ),
        read_download_bytes=meter.create_histogram(
            READ_DOWNLOAD_BYTES_METRIC,
            unit="By",
            description="Bytes downloaded from remote storage during completion history reads.",
            explicit_bucket_boundaries_advisory=list(_READ_DOWNLOAD_BYTES_BUCKETS),
        ),
        append_wait_seconds=meter.create_histogram(
            APPEND_WAIT_METRIC,
            unit="s",
            description="Wait time for completion history append after the model call finishes.",
            explicit_bucket_boundaries_advisory=list(_APPEND_WAIT_BUCKETS),
        ),
        plan_total=meter.create_counter(
            PLAN_TOTAL_METRIC,
            unit="{call}",
            description="Completion calls by history plan kind and completion history mode.",
        ),
        fallback_total=meter.create_counter(
            FALLBACK_TOTAL_METRIC,
            unit="{fallback}",
            description="Completion history fallbacks by reason.",
        ),
        input_message_bytes=meter.create_histogram(
            INPUT_MESSAGE_BYTES_METRIC,
            unit="By",
            description="UTF-8 serialized input message size in bytes by kind and history mode.",
            explicit_bucket_boundaries_advisory=list(_INPUT_MESSAGE_BYTES_BUCKETS),
        ),
        reconcile_total=meter.create_counter(
            RECONCILE_TOTAL_METRIC,
            unit="{reconcile}",
            description="Post-restore completion history head reconciliation outcomes.",
        ),
    )


def record_shadow_comparison(outcome: ShadowComparisonOutcome) -> None:
    if (instruments := _instruments()) is None:
        return
    instruments.shadow_comparisons.add(1, {"outcome": outcome})


def record_read_duration(
    duration_seconds: float,
    *,
    outcome: ReadOutcome,
    cache_outcome: CacheOutcome | None = None,
) -> None:
    if (instruments := _instruments()) is None:
        return
    attributes: dict[str, str] = {"outcome": outcome}
    if cache_outcome is not None:
        attributes["cache_outcome"] = cache_outcome
    instruments.read_duration_seconds.record(max(0.0, duration_seconds), attributes)


def record_read_download_bytes(
    download_bytes: int | None,
    *,
    cache_outcome: CacheOutcome | None = None,
) -> None:
    if download_bytes is None or (instruments := _instruments()) is None:
        return
    attributes: dict[str, str] = (
        {"cache_outcome": cache_outcome} if cache_outcome is not None else {}
    )
    instruments.read_download_bytes.record(max(0, download_bytes), attributes)


def record_append_wait(wait_seconds: float, *, outcome: AppendWaitOutcome) -> None:
    if (instruments := _instruments()) is None:
        return
    instruments.append_wait_seconds.record(max(0.0, wait_seconds), {"outcome": outcome})


def record_plan(plan: PlanKind, *, mode: CompletionHistoryMode) -> None:
    if (instruments := _instruments()) is None:
        return
    instruments.plan_total.add(1, {"plan": plan, "completion_history_mode": mode.value})


def record_fallback(reason: FallbackReason) -> None:
    if (instruments := _instruments()) is None:
        return
    instruments.fallback_total.add(1, {"reason": reason})


def record_input_message_bytes(
    message_bytes: int,
    *,
    kind: InputMessageKind,
    mode: CompletionHistoryMode,
) -> None:
    if (instruments := _instruments()) is None:
        return
    instruments.input_message_bytes.record(
        max(0, message_bytes),
        {"kind": kind, "completion_history_mode": mode.value},
    )


def record_reconcile(outcome: ReconcileOutcome) -> None:
    """Record one post-restore head reconciliation outcome, skipped during replay."""
    if replaying():
        return
    if (instruments := _instruments()) is None:
        return
    instruments.reconcile_total.add(1, {"outcome": outcome})


__all__ = [
    "APPEND_WAIT_METRIC",
    "AppendWaitOutcome",
    "CacheOutcome",
    "FALLBACK_TOTAL_METRIC",
    "FallbackReason",
    "INPUT_MESSAGE_BYTES_METRIC",
    "InputMessageKind",
    "PLAN_TOTAL_METRIC",
    "PlanKind",
    "READ_DOWNLOAD_BYTES_METRIC",
    "READ_DURATION_METRIC",
    "RECONCILE_TOTAL_METRIC",
    "ReadOutcome",
    "ReconcileOutcome",
    "SHADOW_COMPARISONS_METRIC",
    "ShadowComparisonOutcome",
    "record_append_wait",
    "record_fallback",
    "record_input_message_bytes",
    "record_plan",
    "record_read_download_bytes",
    "record_read_duration",
    "record_reconcile",
    "record_shadow_comparison",
]
