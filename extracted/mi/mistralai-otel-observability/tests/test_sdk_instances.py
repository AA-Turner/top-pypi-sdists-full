"""Bound facades have independent providers and operation bindings."""

from conftest import SDKHarness
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from mistralai.observability.otel import ChatCompletionDetails, Observability, ObservabilityConfig
from mistralai.observability.otel.sdk import require_configured


def test_closing_one_bound_facade_keeps_another_and_the_default_sdk_running(harness: SDKHarness) -> None:
    """*Prepare*: Two bound facades and an independently configured default facade.
    *Do*: Close the first owner, then record an agent/model/tool trace through the second.
    *Assert*: The second owner exports its trace and the default SDK is unchanged.
    """
    # Prepare
    left_spans = InMemorySpanExporter()
    right_spans = InMemorySpanExporter()
    left = Observability.create(
        ObservabilityConfig(service_name="left"),
        span_exporter=left_spans,
        metric_reader=InMemoryMetricReader(),
        log_exporter=InMemoryLogRecordExporter(),
        operation_data_transformers=[],
    )
    right = Observability.create(
        ObservabilityConfig(service_name="right"),
        span_exporter=right_spans,
        metric_reader=InMemoryMetricReader(),
        log_exporter=InMemoryLogRecordExporter(),
        operation_data_transformers=[],
    )
    # Do
    try:
        with left.operation("chat", span_name="left/model"):
            pass
        left.shutdown()
        with right.agent("agent", span_name="right/agent", include_content=True) as agent:
            assert right.current_operation() is agent
            with right.operation("chat", span_name="right/model", request_temperature=0.0) as model:
                assert right.current_operation() is model
                model.completion(ChatCompletionDetails(input_tokens=2, output_tokens=1))
                parent = model.reference()
            assert right.current_operation() is agent
            with right.tool("lookup", parent=parent, span_name="right/tool") as tool:
                tool.tool_result({"answer": "done"})
        right.flush()
        recorded = right_spans.get_finished_spans()
    finally:
        left.shutdown()
        right.shutdown()
    # Assert
    assert require_configured() is harness.observability
    assert [span.name for span in left_spans.get_finished_spans()] == ["left/model"]
    assert {span.name for span in recorded} == {"right/agent", "right/model", "right/tool"}
    model_span = next(span for span in recorded if span.name == "right/model")
    tool_span = next(span for span in recorded if span.name == "right/tool")
    assert (model_span.attributes or {})["gen_ai.request.temperature"] == 0.0
    assert model_span.context is not None and tool_span.parent is not None
    assert tool_span.parent.span_id == model_span.context.span_id
    assert all(span.resource.attributes["service.name"] == "right" for span in recorded)
