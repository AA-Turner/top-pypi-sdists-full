"""Configuration helper tests."""

import pytest
from opentelemetry import trace
from opentelemetry._logs import NoOpLoggerProvider
from opentelemetry.context import Context
from opentelemetry.metrics import NoOpMeterProvider
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import ReadableSpan, Span, SpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON

from mistralai.observability.otel import ObservabilityConfig, observability
from mistralai.observability.otel.sdk import ObservabilitySDK, require_configured


def test_unconfigured_sdk_uses_a_disabled_pipeline() -> None:
    """Unconfigured recording should create nested operations without exporting them."""
    observability.shutdown()

    with observability.agent("agent") as agent:
        assert observability.current_operation() is agent
        with observability.operation("chat") as completion:
            assert observability.current_operation() is completion
        assert observability.current_operation() is agent

    assert observability.current_operation() is None
    assert require_configured().config.enabled is False
    observability.shutdown()


def test_mistral_helper_configures_telemetry_endpoint_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """The Mistral helper should read authentication from the environment."""
    monkeypatch.setenv("MISTRAL_API_KEY", "test-key")
    observability.configure_mistral(service_name="agent-service", service_version="1.2.3")
    configured = require_configured()
    try:
        assert configured.config.service_name == "agent-service"
        assert configured.config.service_version == "1.2.3"
        assert configured.config.endpoint == "https://api.mistral.ai/telemetry"
        assert configured.config.protocol == "http/protobuf"
        assert configured.config.headers == {"Authorization": "Bearer test-key"}
    finally:
        observability.shutdown()


def test_mistral_helper_accepts_explicit_api_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Explicit Mistral auth should override environment lookup."""
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    observability.configure_mistral(
        service_name="agent-service",
        api_key="explicit-key",
        endpoint="https://example.test/telemetry",
    )
    configured = require_configured()
    try:
        assert configured.config.endpoint == "https://example.test/telemetry"
        assert configured.config.headers == {"Authorization": "Bearer explicit-key"}
    finally:
        observability.shutdown()


def test_mistral_helper_requires_authentication(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mistral configuration should fail without any authentication source."""
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    with pytest.raises(ValueError, match="MISTRAL_API_KEY"):
        observability.configure_mistral(service_name="agent-service")


class _StampingSpanProcessor(SpanProcessor):
    """Span processor that enriches every span at start."""

    def on_start(self, span: Span, parent_context: Context | None = None) -> None:
        del parent_context
        span.set_attribute("test.stamped", "yes")

    def on_end(self, span: ReadableSpan) -> None:
        del span

    def shutdown(self) -> None:
        return None

    def force_flush(self, timeout_millis: int = 30_000) -> bool:
        del timeout_millis
        return True


def test_configure_attaches_extra_span_processors() -> None:
    """Extra span processors run against spans exported by the owned provider."""
    exporter = InMemorySpanExporter()
    observability.configure(
        ObservabilityConfig(service_name="test-service"),
        span_exporter=exporter,
        span_processors=(_StampingSpanProcessor(),),
        metric_reader=InMemoryMetricReader(),
    )
    try:
        with observability.agent("agent"):
            pass
        observability.flush()
        spans = exporter.get_finished_spans()
        assert len(spans) == 1
        attributes = spans[0].attributes or {}
        assert attributes["test.stamped"] == "yes"
    finally:
        observability.shutdown()


def test_configured_sampler_records_children_of_an_unsampled_parent() -> None:
    """An explicit always-on sampler records spans whose remote parent was not sampled."""
    exporter = InMemorySpanExporter()
    observability.configure(
        ObservabilityConfig(service_name="test-service", sampler=ALWAYS_ON),
        span_exporter=exporter,
        metric_reader=InMemoryMetricReader(),
    )
    try:
        context = trace.set_span_in_context(
            trace.NonRecordingSpan(
                trace.SpanContext(
                    trace_id=int("a" * 32, 16),
                    span_id=int("b" * 16, 16),
                    is_remote=True,
                    trace_flags=trace.TraceFlags(trace.TraceFlags.DEFAULT),
                )
            )
        )
        with observability.agent("agent", context=context):
            pass
        observability.flush()
        spans = exporter.get_finished_spans()
        assert len(spans) == 1
        assert spans[0].context is not None
        assert spans[0].context.trace_id == int("a" * 32, 16)
    finally:
        observability.shutdown()


def test_default_sampler_drops_children_of_an_unsampled_parent() -> None:
    """Without a configured sampler the provider stays parent-based."""
    exporter = InMemorySpanExporter()
    observability.configure(
        ObservabilityConfig(service_name="test-service"), span_exporter=exporter, metric_reader=InMemoryMetricReader()
    )
    try:
        context = trace.set_span_in_context(
            trace.NonRecordingSpan(
                trace.SpanContext(
                    trace_id=int("a" * 32, 16),
                    span_id=int("b" * 16, 16),
                    is_remote=True,
                    trace_flags=trace.TraceFlags(trace.TraceFlags.DEFAULT),
                )
            )
        )
        with observability.agent("agent", context=context):
            pass
        observability.flush()
        assert exporter.get_finished_spans() == ()
    finally:
        observability.shutdown()


def test_disabled_sdk_uses_otel_noop_providers_without_building_export_pipelines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Disabled recording uses OTel no-op providers even with an always-on sampler and exporters supplied."""

    # Prepare
    def reject_pipeline(*_args: object, **_kwargs: object) -> None:
        message = "disabled telemetry must not construct export pipelines"
        raise AssertionError(message)

    for name in (
        "_build_resource",
        "_build_span_exporter",
        "_build_metric_exporter",
        "_build_log_exporter",
        "_build_metric_views",
    ):
        monkeypatch.setattr(ObservabilitySDK, name, reject_pipeline)
    spans = InMemorySpanExporter()
    logs = InMemoryLogRecordExporter()
    sdk = ObservabilitySDK(
        ObservabilityConfig(enabled=False, sampler=ALWAYS_ON),
        span_exporter=spans,
        log_exporter=logs,
        span_processors=[_StampingSpanProcessor()],
    )
    # Do
    try:
        with sdk.operation("chat") as operation:
            span = trace.get_current_span()
            operation.completion(input_tokens=3, output_tokens=2)
            operation.log("ignored", attributes={"custom.value": "value"})
            operation.event("ignored.event")
        flushed = sdk.flush()
    finally:
        sdk.shutdown()
        sdk.shutdown()
    # Assert
    assert isinstance(sdk.tracer_provider, trace.NoOpTracerProvider)
    assert isinstance(sdk.meter_provider, NoOpMeterProvider)
    assert isinstance(sdk.logger_provider, NoOpLoggerProvider)
    assert isinstance(span, trace.NonRecordingSpan)
    assert not span.is_recording()
    assert flushed is True
    assert spans.get_finished_spans() == ()
    assert logs.get_finished_logs() == ()


def test_disabled_span_preserves_parent_trace_context() -> None:
    """A no-op tracer preserves the parent's identifiers, sampling flag, and trace state."""
    # Prepare
    parent = trace.SpanContext(
        trace_id=123,
        span_id=456,
        is_remote=True,
        trace_flags=trace.TraceFlags(trace.TraceFlags.SAMPLED),
        trace_state=trace.TraceState([("vendor", "state")]),
    )
    context = trace.set_span_in_context(trace.NonRecordingSpan(parent))
    sdk = ObservabilitySDK(ObservabilityConfig(enabled=False))
    # Do
    try:
        with sdk.operation("chat", context=context) as operation:
            span = trace.get_current_span()
            reference = operation.reference()
    finally:
        sdk.shutdown()
    # Assert
    assert isinstance(span, trace.NonRecordingSpan)
    assert not span.is_recording()
    assert span.get_span_context() == parent
    assert reference.span_context == parent
