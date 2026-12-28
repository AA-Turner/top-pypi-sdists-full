"""OpenTelemetry metrics for oversized Workflow completion activity inputs."""

from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Literal

# Imported at module level so the module is also safe in a sandboxed workflow;
# production Harness workflows run unsandboxed (enforce_determinism=False).
try:
    from opentelemetry import metrics as _otel_metrics
except ImportError:  # OpenTelemetry is optional.
    _otel_metrics = None

from ...logging import replaying

if TYPE_CHECKING:
    from opentelemetry.metrics import Histogram

_METER_NAME = "mistralai.vibe.harness"

COMPLETION_INPUT_OVERSIZED_BYTES_METRIC = (
    "agents_platform.agent_runtime.completion_input.oversized_bytes"
)

_OVERSIZED_BYTES_BUCKETS: tuple[int, ...] = (
    2_097_152,
    3_145_728,
    4_194_304,
    8_388_608,
    16_777_216,
    33_554_432,
    67_108_864,
)

type OversizedCompletionInputPath = Literal["primary", "fallback"]


@dataclass(frozen=True, slots=True)
class _Instruments:
    oversized_bytes: "Histogram"


@cache
def _instruments() -> _Instruments | None:
    if _otel_metrics is None:
        return None
    meter = _otel_metrics.get_meter(_METER_NAME)
    return _Instruments(
        oversized_bytes=meter.create_histogram(
            COMPLETION_INPUT_OVERSIZED_BYTES_METRIC,
            unit="By",
            description=(
                "Byte size of completion activity inputs refused before scheduling "
                "because they exceed the Harness's 2,000,000-byte Workflow payload limit, "
                "by path (primary or fallback). Reports encoded size when PayloadEncoder "
                "exposes estimate_encoded_payload_size, or pre-compression size on older "
                "mistralai fallback (which skips recording when offloading is configured)."
            ),
            explicit_bucket_boundaries_advisory=list(_OVERSIZED_BYTES_BUCKETS),
        ),
    )


def record_oversized_completion_input(
    request_bytes: int,
    *,
    path: OversizedCompletionInputPath,
) -> None:
    if replaying() or (instruments := _instruments()) is None:
        return
    instruments.oversized_bytes.record(max(0, request_bytes), {"path": path})


__all__ = [
    "COMPLETION_INPUT_OVERSIZED_BYTES_METRIC",
    "OversizedCompletionInputPath",
    "record_oversized_completion_input",
]
