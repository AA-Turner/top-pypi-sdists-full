from importlib.util import find_spec
from typing import (
    Literal,
    Tuple,
)

from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.trace import TracerProvider

from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core.tracing._otel_logs_compat import LoggerProvider

try:
    from opentelemetry.instrumentation.aiohttp_client import AioHttpClientInstrumentor

    _HAS_AIOHTTP_INSTRUMENTATION = True
except ImportError:
    _HAS_AIOHTTP_INSTRUMENTATION = False

# mistralai 3 builds its client on httpx2, which HTTPXClientInstrumentor does not patch.
# HTTPX2ClientInstrumentor ships in opentelemetry-instrumentation-httpx>=0.65b0. The floor stays
# lower because mistralai-agents-sdk-alpha pins 0.60b1. Without httpx2 installed (mistralai 2),
# the instrumentor would log an error on every start, so it is skipped then too.
try:
    from opentelemetry.instrumentation.httpx import HTTPX2ClientInstrumentor

    _HAS_HTTPX2_INSTRUMENTATION = find_spec("httpx2") is not None
except ImportError:
    _HAS_HTTPX2_INSTRUMENTATION = False

from mistralai.workflows.core.config.config import config
from mistralai.workflows.core.temporal.runtime_metrics import build_temporal_metric_views
from mistralai.workflows.core.tracing._otel_config import (
    WORKER_SERVICE_NAME,
    build_runtime_metrics_meter_provider,
    config_otel,
    config_otel_local,
)
from mistralai.workflows.core.tracing.exporters import OtelExportOptions, resolve_otlp_export_options

logger = get_logger(__name__)


def _signal_log_field(export_config: OtelExportOptions) -> dict[str, object]:
    # A custom destination (a per-signal endpoint override) brings its own auth,
    # so use_api_key is False; the default Mistral /telemetry ingest uses the service-account bearer.
    mode = "custom" if not export_config.use_api_key else "mistral"
    return {"mode": mode, "endpoint": export_config.endpoint, "enabled": export_config.enabled}


def _instrument_http_clients(*, meter_provider: MeterProvider | None, tracer_provider: TracerProvider | None) -> None:
    HTTPXClientInstrumentor().instrument(meter_provider=meter_provider, tracer_provider=tracer_provider)
    if _HAS_HTTPX2_INSTRUMENTATION:
        HTTPX2ClientInstrumentor().instrument(meter_provider=meter_provider, tracer_provider=tracer_provider)


def init_tracing(
    component: Literal["api", "worker"],
    *,
    deployment_name: str | None = None,
    worker_name: str | None = None,
) -> Tuple[MeterProvider | None, TracerProvider | None, LoggerProvider | None, MeterProvider | None]:
    """
    Initialize OpenTelemetry tracing for either the API or worker component.

    Args:
        component: Either "api" or "worker"
        deployment_name: Worker deployment name, attached as a `deploymentName` log attribute
        worker_name: Worker name, attached as a `workerName` log attribute

    Returns:
        (meter_provider, tracer_provider, logger_provider, runtime_metrics_meter_provider), all may be None.
        The last is the worker-only provider for re-emitted Temporal runtime metrics (no ``worker_id``);
        None for non-worker components.
        TODO: Remove once Temporal handles SA for metrics (then the Rust-core exporter can push directly).
    """
    if not config.common.otel_enabled:
        logger.debug("OpenTelemetry tracing is disabled")
        return None, None, None, None

    service_name = WORKER_SERVICE_NAME if component == "worker" else f"{config.common.app_name}-{component}"

    if config.common.otel_local:
        logger.info(
            "Initializing local OpenTelemetry tracing",
            service=service_name,
            sample_rate=config.common.otel_sample_rate,
        )
        # Local mode ships traces + metrics to console exporters (no log export) and ignores the per-signal toggles.
        logger.info(
            "Telemetry enabled",
            service=service_name,
            traces={"mode": "local", "endpoint": None, "enabled": True},
            metrics={"mode": "local", "endpoint": None, "enabled": True},
            logs={"mode": "local", "endpoint": None, "enabled": False},
        )
        meter_provider, tracer_provider, logger_provider = config_otel_local(
            service_name=service_name,
            service_version=config.common.app_version,
            sample_rate=config.common.otel_sample_rate,
            redaction=config.common.otel_redaction,
            metric_views=build_temporal_metric_views() if component == "worker" else None,
        )
        # Local/console dev: the pump reuses this provider (worker_id churn is a prod-mimir concern only).
        runtime_metrics_meter_provider = meter_provider if component == "worker" else None
    else:
        otlp_exports = resolve_otlp_export_options()

        logger.info(
            "Telemetry enabled",
            service=service_name,
            traces=_signal_log_field(otlp_exports.trace),
            metrics=_signal_log_field(otlp_exports.metric),
            logs=_signal_log_field(otlp_exports.log),
        )

        meter_provider, tracer_provider, logger_provider = config_otel(
            service_name=service_name,
            service_version=config.common.app_version,
            sample_rate=config.common.otel_sample_rate,
            export_otlp_interval_ms=config.common.otel_export_interval_ms,
            component=component,
            token_provider=otlp_exports.token_provider,
            trace_config=otlp_exports.trace,
            metric_config=otlp_exports.metric,
            log_config=otlp_exports.log,
            deployment_name=deployment_name,
            worker_name=worker_name,
            redaction=config.common.otel_redaction,
        )
        # Temporal runtime metrics re-emit through a dedicated provider whose Resource omits worker_id, so
        # temporal_* keep the old core label set (no per-restart PID churn). Worker-only.
        # TODO: Remove once Temporal handles SA for metrics (Rust-core exporter can then push directly).
        runtime_metrics_meter_provider = (
            build_runtime_metrics_meter_provider(
                service_name,
                config.common.app_version,
                token_provider=otlp_exports.token_provider,
                metric_config=otlp_exports.metric,
                export_otlp_interval_ms=config.common.otel_export_interval_ms,
                views=build_temporal_metric_views(),
            )
            if component == "worker"
            else None
        )

    # Instrument common libraries.
    # AsyncioInstrumentor is deliberately not enabled: it wraps every coroutine passed to
    # asyncio.create_task/gather/wait/to_thread, and that bookkeeping breaks against Temporal's
    # separate deterministic workflow event loop ("Cannot enter into task X while another task Y is
    # being executed"), which can leave a workflow task hung until its start-to-close timeout.
    _instrument_http_clients(meter_provider=meter_provider, tracer_provider=tracer_provider)

    # Only instrument aiohttp if it's available (GCS storage dependency)
    if _HAS_AIOHTTP_INSTRUMENTATION:
        AioHttpClientInstrumentor().instrument(meter_provider=meter_provider, tracer_provider=tracer_provider)

    return meter_provider, tracer_provider, logger_provider, runtime_metrics_meter_provider
