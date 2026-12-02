"""Where spans go: every span to the OTel collector (then Tempo), LLM and agent spans to Langfuse.

    service ──OTLP──▶ otel-collector (yantram-obs) ──▶ Tempo          all spans: the request path across services
            └─OTLP──▶ Langfuse (per tenant project)                    LLM / agent spans: prompts, cost, evaluations

Langfuse gets everything except the HTTP plumbing (FastAPI / ASGI server spans and outgoing httpx, requests,
urllib calls): those are infrastructure, useful in Tempo and noise in Langfuse. The same list is given to the
Langfuse client (blocked_instrumentation_scopes), because its own span processor exports every span on the
tracer provider unless told otherwise (langfuse 3.x).
"""
from __future__ import annotations

import os
from typing import Optional, Sequence

from guardianhub import get_logger

logger = get_logger(__name__)

# Instrumentation scopes whose spans stay out of Langfuse (they still go to the collector).
INFRASTRUCTURE_SCOPES = [
    # FastAPI's own telemetry (0.165+): it traces every request, /health included, whenever the OTel ASGI middleware
    # is not in the app's stack, and ignores configure_instrumentation's excluded_urls. On 1 Dec it was 420 of the
    # latest 500 Langfuse traces (Kubernetes probes on aiops, self-org-agent and lexguard-compliance).
    "fastapi",
    "opentelemetry.instrumentation.fastapi",
    "opentelemetry.instrumentation.asgi",
    "opentelemetry.instrumentation.httpx",
    "opentelemetry.instrumentation.requests",
    "opentelemetry.instrumentation.urllib",
    "opentelemetry.instrumentation.urllib3",
]

DEFAULT_COLLECTOR = "http://otel-collector.yantram-obs.svc.cluster.local:4318"


def is_infrastructure_span(span) -> bool:
    scope = getattr(span, "instrumentation_scope", None)
    return bool(scope is not None and scope.name in INFRASTRUCTURE_SCOPES)


def collector_traces_endpoint(configured: Optional[str]) -> Optional[str]:
    """The collector's OTLP/HTTP traces URL from OTEL_EXPORTER_OTLP_ENDPOINT, or None (no collector export).

    A value that points at Langfuse (the old meaning of this key in some configs) is ignored: Langfuse has its own
    exporter, and sending every span there is exactly what this split avoids.
    """
    base = (configured or "").strip().rstrip("/")
    if not base:
        return None
    if "langfuse" in base:
        logger.warning(f"OTEL_EXPORTER_OTLP_ENDPOINT={base} points at Langfuse; not exporting to it as the collector "
                       f"(Langfuse gets LLM spans through its own exporter). Set it to {DEFAULT_COLLECTOR}.")
        return None
    return base if base.endswith("/v1/traces") else f"{base}/v1/traces"


def configured_collector(settings) -> Optional[str]:
    endpoints = getattr(settings, "endpoints", None)
    value = None
    if endpoints is not None:
        value = endpoints.get("OTEL_EXPORTER_OTLP_ENDPOINT") if hasattr(endpoints, "get") else \
            getattr(endpoints, "OTEL_EXPORTER_OTLP_ENDPOINT", None)
    return collector_traces_endpoint(value or os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"))


try:
    from opentelemetry.sdk.trace.export import SpanExporter, SpanExportResult

    class LlmSpanExporter(SpanExporter):
        """Wraps the Langfuse exporter: passes every span except the HTTP plumbing (INFRASTRUCTURE_SCOPES)."""

        def __init__(self, wrapped: SpanExporter):
            self._wrapped = wrapped

        def export(self, spans: Sequence) -> "SpanExportResult":
            keep = [s for s in spans if not is_infrastructure_span(s)]
            return self._wrapped.export(keep) if keep else SpanExportResult.SUCCESS

        def shutdown(self) -> None:
            self._wrapped.shutdown()

        def force_flush(self, timeout_millis: int = 30000) -> bool:
            return self._wrapped.force_flush(timeout_millis)
except ImportError:  # propagation-only installs (no OTel SDK)
    LlmSpanExporter = None  # type: ignore
