import pytest

from elementary_runtime.coordinator.errors import TelemetryConfigError
from elementary_runtime.coordinator.telemetry.flush import get_backoff_seconds
from elementary_runtime.coordinator.telemetry.sender import TelemetrySenderConfig
from elementary_runtime.protocol.limits import MAX_TELEMETRY_EVENTS


def test_default_config_is_valid() -> None:
    config = TelemetrySenderConfig()
    assert config.drain_timeout_seconds == 10.0
    assert config.max_attempts == 3


def test_rejects_batch_larger_than_the_buffer() -> None:
    with pytest.raises(TelemetryConfigError, match="max_buffered_events"):
        TelemetrySenderConfig(max_buffered_events=2, max_batch_size=3)


def test_rejects_batch_above_protocol_limit() -> None:
    with pytest.raises(TelemetryConfigError, match="protocol batch limit"):
        TelemetrySenderConfig(
            max_buffered_events=MAX_TELEMETRY_EVENTS + 1,
            max_batch_size=MAX_TELEMETRY_EVENTS + 1,
        )


def test_rejects_negative_duration_and_zero_attempts() -> None:
    with pytest.raises(TelemetryConfigError, match="flush_interval_seconds"):
        TelemetrySenderConfig(flush_interval_seconds=-1)
    with pytest.raises(TelemetryConfigError, match="max_attempts"):
        TelemetrySenderConfig(max_attempts=0)


def test_rejects_backoff_max_below_base() -> None:
    with pytest.raises(TelemetryConfigError, match="backoff_max_seconds"):
        TelemetrySenderConfig(backoff_base_seconds=2, backoff_max_seconds=1)


def test_drain_timeout_must_cover_retries_before_the_last_attempt() -> None:
    sleeps = sum(
        get_backoff_seconds(attempt, base_seconds=1.0, max_seconds=30.0)
        for attempt in range(1, 3)
    )
    assert sleeps == 3.0
    with pytest.raises(TelemetryConfigError, match="drain_timeout_seconds"):
        TelemetrySenderConfig(drain_timeout_seconds=sleeps - 0.1)
    TelemetrySenderConfig(drain_timeout_seconds=sleeps)
