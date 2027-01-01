"""Metrics of live anonymization: declarative specs, registration, recording.

The live anonymizer drops a save rather than send it unanonymized, so each
drop is an event that never reaches Studio. These counters let operators see
how many saves are lost and why, and alert when every worker is stuck.

Instruments exist only after :func:`register_privacy_metric_instruments` runs
(from ``rasa.tracing.metrics_config.configure_metrics``); until then the
recording functions are no-ops.
"""

from __future__ import annotations

from typing import List, Tuple

from opentelemetry.metrics import Counter
from opentelemetry.sdk.metrics.view import View

from rasa.tracing.shared import semconv
from rasa.tracing.shared.instrument_registry import (
    get_registered_instrument,
    register_instruments,
)
from rasa.tracing.shared.instrument_spec import InstrumentKind, InstrumentSpec

DROPPED_SAVES_SPEC = InstrumentSpec(
    name=semconv.METRIC_PRIVACY_DROPPED_SAVES,
    kind=InstrumentKind.COUNTER,
    unit="{save}",
    description=(
        "Saves the live anonymizer dropped instead of sending them "
        "unanonymized, so their events never reached the event broker. "
        "Attribute: rasa.privacy.drop_reason (anonymization_failed, "
        "copy_failed, serialisation_failed, publish_failed, timeout, "
        "at_capacity, closed or shutdown)."
    ),
    allowed_attribute_keys=frozenset({semconv.METRIC_ATTR_PRIVACY_DROP_REASON}),
)
ALL_WORKERS_STUCK_SPEC = InstrumentSpec(
    name=semconv.METRIC_PRIVACY_ALL_WORKERS_STUCK,
    kind=InstrumentKind.COUNTER,
    unit="{stall}",
    description=(
        "Times every anonymization worker was still busy with a save that "
        "had timed out. Until one returns, new saves wait, and are dropped "
        "once too many are pending."
    ),
    allowed_attribute_keys=frozenset(),
)

PRIVACY_INSTRUMENT_SPECS: Tuple[InstrumentSpec, ...] = (
    DROPPED_SAVES_SPEC,
    ALL_WORKERS_STUCK_SPEC,
)


def privacy_metric_views() -> List[View]:
    """Build the OpenTelemetry Views that enforce the specs at export time."""
    return [spec.to_view() for spec in PRIVACY_INSTRUMENT_SPECS]


def register_privacy_metric_instruments() -> None:
    """Register the privacy instruments with the configured SDK provider."""
    register_instruments(semconv.PRIVACY_METER_NAME, PRIVACY_INSTRUMENT_SPECS)


def record_dropped_save(reason: str) -> None:
    """Count one save the live anonymizer dropped, by its drop reason."""
    instrument = get_registered_instrument(semconv.METRIC_PRIVACY_DROPPED_SAVES)
    if isinstance(instrument, Counter):
        instrument.add(1, {semconv.METRIC_ATTR_PRIVACY_DROP_REASON: reason})


def record_all_workers_stuck() -> None:
    """Count one moment at which every anonymization worker became stuck."""
    instrument = get_registered_instrument(semconv.METRIC_PRIVACY_ALL_WORKERS_STUCK)
    if isinstance(instrument, Counter):
        instrument.add(1)
