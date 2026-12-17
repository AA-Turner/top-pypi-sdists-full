"""OpenTelemetry SDK self-metrics for the span pipeline the runtime installs.

The SDK counts spans started, dropped and exported (``otel.sdk.*``). Chalk compares a
process's exported count with the spans its aggregator receives from the same process,
marked by :data:`SDK_METRICS_RESOURCE_ATTRIBUTE`, to count spans lost on the way. These
metrics are diagnostic: nothing here may delay an invocation or fail tracing.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
import os
import re
import threading
from typing import Any

SDK_METRICS_RESOURCE_ATTRIBUTE = "chalk.telemetry.sdk_metrics"
"""Resource attribute set to ``"true"`` only by a process that exports SDK self-metrics."""

_SWITCH_ENV_VAR = "OTEL_PYTHON_SDK_INTERNAL_METRICS_ENABLED"
# 1.45.0 counts otel.sdk.processor.span.processed when a span is queued rather than after export.
_MIN_SDK_VERSION = (1, 45, 0)
# Matches OTEL_BSP_SCHEDULE_DELAY on Chalk AI workloads: a killed process hides at most about
# one second of counts.
_EXPORT_INTERVAL_MILLIS = 1000
# Bounds each background push; a push lost to a slow collector is made up by the next one.
_EXPORT_TIMEOUT_MILLIS = 1000
# Bounds the final push at exit. Invocations never push metrics.
SHUTDOWN_TIMEOUT_MILLIS = 1000

# Settings the gRPC span and metric exporters read per signal. They share the generic
# OTEL_EXPORTER_OTLP_* forms, so they connect alike only when neither signal overrides them.
_PER_SIGNAL_CONNECTION_VARIABLES = tuple(
    name
    for signal in ("TRACES", "METRICS")
    for name in (
        *(
            f"OTEL_EXPORTER_OTLP_{signal}_{setting}"
            for setting in ("HEADERS", "CERTIFICATE", "CLIENT_KEY", "CLIENT_CERTIFICATE", "COMPRESSION", "INSECURE")
        ),
        f"OTEL_PYTHON_EXPORTER_OTLP_GRPC_{signal}_CREDENTIAL_PROVIDER",
    )
)

_logger = logging.getLogger(__name__)


def sdk_metrics_enabled() -> bool:
    """Whether this process should export SDK self-metrics beside its spans.

    Requires the switch (parsed like the SDK parses it), an SDK that counts correctly, and no
    per-signal connection setting that could let spans through while the metric pushes fail.
    """
    if os.environ.get(_SWITCH_ENV_VAR, "").strip().lower() != "true":
        return False
    if any(os.environ.get(name) for name in _PER_SIGNAL_CONNECTION_VARIABLES):
        return False
    return _sdk_version() >= _MIN_SDK_VERSION


def _sdk_version() -> tuple[int, ...]:
    try:
        version = importlib.metadata.version("opentelemetry-sdk")
    except importlib.metadata.PackageNotFoundError:
        return ()
    match = re.match(r"(\d+)\.(\d+)\.(\d+)", version)
    return tuple(int(part) for part in match.groups()) if match else ()


def create_meter_provider(resource: Any, endpoint: str, channel_options: Any) -> Any:
    """A meter provider that pushes cumulative OTLP metrics to the span collector every second.

    ``endpoint`` and ``channel_options`` are the span exporter's, so spans and their counts
    reach the same collector. Pass the provider explicitly to the tracer provider, span
    processor and exporter, and never install it globally: processors and exporters a
    customer adds then report to the global provider, not into this process's marked series.
    """
    sdk_metrics = importlib.import_module("opentelemetry.sdk.metrics")
    sdk_metrics_export = importlib.import_module("opentelemetry.sdk.metrics.export")
    grpc_metric_exporter = importlib.import_module("opentelemetry.exporter.otlp.proto.grpc.metric_exporter")

    # Cumulative for every instrument, whatever the environment prefers, so a push lost to a
    # collector outage is made up by the next one.
    temporality = {
        kind: sdk_metrics_export.AggregationTemporality.CUMULATIVE
        for kind in (
            sdk_metrics.Counter,
            sdk_metrics.UpDownCounter,
            sdk_metrics.Histogram,
            sdk_metrics.ObservableCounter,
            sdk_metrics.ObservableUpDownCounter,
            sdk_metrics.ObservableGauge,
        )
    }
    exporter = grpc_metric_exporter.OTLPMetricExporter(
        endpoint=endpoint, channel_options=channel_options, preferred_temporality=temporality
    )
    reader = sdk_metrics_export.PeriodicExportingMetricReader(
        quiet_metric_exporter(exporter),
        export_interval_millis=_EXPORT_INTERVAL_MILLIS,
        export_timeout_millis=_EXPORT_TIMEOUT_MILLIS,
    )
    # The runtime shuts it down after the tracer provider, with a short bound; the SDK's own
    # exit hook would wait up to 30 seconds.
    return sdk_metrics.MeterProvider(resource=resource, metric_readers=[reader], shutdown_on_exit=False)


def shutdown(meter_provider: Any) -> None:
    try:
        meter_provider.shutdown(timeout_millis=SHUTDOWN_TIMEOUT_MILLIS)
    except Exception:
        _logger.debug("Failed to shut down OpenTelemetry SDK self-metrics", exc_info=True)


def quiet_metric_exporter(exporter: Any) -> Any:
    """Wrap ``exporter`` so its failures stay out of the function's logs.

    A one-second push would otherwise log on every attempt during a collector outage.
    """
    sdk_metrics_export = importlib.import_module("opentelemetry.sdk.metrics.export")

    class QuietMetricExporter(sdk_metrics_export.MetricExporter):
        def __init__(self) -> None:
            super().__init__(
                preferred_temporality=exporter._preferred_temporality,
                preferred_aggregation=exporter._preferred_aggregation,
            )
            self._exporter = exporter
            self._filter = _ExportLogFilter()
            self._loggers = _exporter_loggers(exporter)
            for exporter_logger in self._loggers:
                exporter_logger.addFilter(self._filter)

        def export(self, metrics_data: Any, timeout_millis: float = 10_000, **kwargs: Any) -> Any:
            self._filter.active.value = True
            try:
                return self._exporter.export(metrics_data, timeout_millis=timeout_millis, **kwargs)
            except Exception:
                _logger.debug("Metric export failed", exc_info=True)
                return sdk_metrics_export.MetricExportResult.FAILURE
            finally:
                self._filter.active.value = False

        def force_flush(self, timeout_millis: float = 10_000) -> bool:
            return self._exporter.force_flush(timeout_millis)

        def shutdown(self, timeout_millis: float = 30_000, **kwargs: Any) -> None:
            # PeriodicExportingMetricReader passes its remaining time as ``timeout``.
            timeout_millis = kwargs.pop("timeout", timeout_millis)
            try:
                self._exporter.shutdown(timeout_millis=timeout_millis, **kwargs)
            finally:
                for exporter_logger in self._loggers:
                    exporter_logger.removeFilter(self._filter)

    return QuietMetricExporter()


def _exporter_loggers(exporter: object) -> list[logging.Logger]:
    modules = {type(exporter).__module__}
    modules.update(
        cls.__module__ for cls in type(exporter).__mro__ if cls.__module__.startswith("opentelemetry.exporter.otlp.")
    )
    return [logging.getLogger(module) for module in modules]


class _ExportLogFilter(logging.Filter):
    """Demote warnings logged by the exporter during our own export call to debug."""

    def __init__(self) -> None:
        super().__init__()
        self.active = threading.local()

    def filter(self, record: logging.LogRecord) -> bool:
        if getattr(self.active, "value", False) and record.levelno >= logging.WARNING:
            _logger.debug("%s", record.getMessage(), exc_info=record.exc_info)
            return False
        return True
