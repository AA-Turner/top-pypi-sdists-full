"""Explicit adapter completion and lightweight parent-reference contracts."""

import gc
import json
import weakref
from collections.abc import Sequence

from conftest import FakeChatCompletionAdapter, SDKHarness, histogram_points, metrics_by_name
from opentelemetry.trace import NonRecordingSpan, Span, SpanContext, TraceFlags, TraceState, get_current_span

from mistralai.observability.otel import (
    ChatCompletionDetails,
    ChatCompletionMetadata,
    ChatCompletionRequest,
    Operation,
    SpanReference,
)
from mistralai.observability.otel import semconv_constants as c
from mistralai.observability.otel.models import EventAttributeValue, GenAiMessage


def test_completion_adapter_records_explicit_request_response_and_usage(harness: SDKHarness) -> None:
    """*Prepare*: An adapter describes the actual request and a complete response.
    *Do*: Record it once on an operation created with a configured model and custom attributes.
    *Assert*: Standard fields, structured custom attributes, and one pair of token measurements are recorded.
    """
    # Prepare
    adapter = ChatCompletionDetails(
        response_id="response-1",
        response_model="served-model",
        input_messages=[{"role": "user", "parts": [{"type": "text", "content": "sent input"}]}],
        output_messages=[{"role": "assistant", "parts": [{"type": "text", "content": "returned output"}]}],
        finish_reasons=["stop"],
        input_tokens=10,
        output_tokens=4,
        metadata=ChatCompletionMetadata(
            request=ChatCompletionRequest(model="sent-model", max_tokens=20, temperature=0.0, stream=False),
            response_time_to_first_chunk=0.25,
            cache_read_input_tokens=3,
            cache_creation_input_tokens=2,
            reasoning_output_tokens=1,
        ),
        system_instructions=[{"type": "text", "content": "instructions"}],
        tool_definitions=[{"type": "function", "name": "lookup"}],
    )
    # Do
    with harness.observability.operation(
        "chat",
        model="configured-model",
        include_content=True,
        attributes={"test.initial": {"options": {"stream": False}}},
    ) as operation:
        operation.completion(adapter, attributes={"test.late": {"value": [1, 2]}})
    harness.observability.flush()
    # Assert
    attributes = dict(harness.span_exporter.get_finished_spans()[0].attributes or {})
    assert attributes[c.ATTR_GEN_AI_REQUEST_MODEL] == "sent-model"
    assert attributes[c.ATTR_GEN_AI_RESPONSE_ID] == "response-1"
    assert attributes[c.ATTR_GEN_AI_RESPONSE_MODEL] == "served-model"
    assert attributes[c.ATTR_GEN_AI_REQUEST_TEMPERATURE] == 0.0
    assert attributes[c.ATTR_GEN_AI_REQUEST_STREAM] is False
    assert attributes[c.ATTR_GEN_AI_USAGE_CACHE_READ_INPUT_TOKENS] == 3
    assert attributes[c.ATTR_GEN_AI_USAGE_CACHE_CREATION_INPUT_TOKENS] == 2
    assert attributes[c.ATTR_GEN_AI_USAGE_CACHE_CREATION_INPUT_TOKENS_LEGACY] == 2
    assert attributes[c.ATTR_GEN_AI_USAGE_REASONING_OUTPUT_TOKENS] == 1
    assert attributes[c.ATTR_GEN_AI_RESPONSE_TIME_TO_FIRST_CHUNK] == 0.25
    assert json.loads(str(attributes[c.ATTR_GEN_AI_SYSTEM_INSTRUCTIONS])) == adapter.system_instructions
    assert json.loads(str(attributes[c.ATTR_GEN_AI_TOOL_DEFINITIONS])) == adapter.tool_definitions
    assert attributes["test.initial"] == '{"options":{"stream":false}}'
    assert attributes["test.late"] == '{"value":[1,2]}'
    points = histogram_points(
        metrics_by_name(harness.metric_reader.get_metrics_data())[c.METRIC_GEN_AI_CLIENT_TOKEN_USAGE]
    )
    assert len(points) == 2
    assert sum(point.count for point in points) == 2


def test_completion_adapter_content_is_not_read_when_content_is_disabled(harness: SDKHarness) -> None:
    """*Prepare*: An adapter rejects any access to content conversion.
    *Do*: Record its metadata with content capture disabled.
    *Assert*: Identity and usage are recorded without asking the adapter for content.
    """

    # Prepare
    class MetadataOnlyAdapter(FakeChatCompletionAdapter):
        """Fail if a metadata-only operation requests message conversion."""

        @property
        def input_messages(self) -> Sequence[GenAiMessage] | None:
            """Reject input conversion."""
            message = "input conversion was requested"
            raise AssertionError(message)

        @property
        def output_messages(self) -> Sequence[GenAiMessage]:
            """Reject output conversion."""
            message = "output conversion was requested"
            raise AssertionError(message)

        @property
        def system_instructions(self) -> EventAttributeValue | None:
            """Reject instruction conversion."""
            message = "instruction conversion was requested"
            raise AssertionError(message)

        @property
        def tool_definitions(self) -> EventAttributeValue | None:
            """Reject tool conversion."""
            message = "tool conversion was requested"
            raise AssertionError(message)

    # Do
    with harness.observability.operation("chat", include_content=False) as operation:
        operation.completion(MetadataOnlyAdapter())
    harness.observability.flush()
    # Assert
    attributes = dict(harness.span_exporter.get_finished_spans()[0].attributes or {})
    assert attributes[c.ATTR_GEN_AI_RESPONSE_ID] == "resp_123"
    assert c.ATTR_GEN_AI_INPUT_MESSAGES not in attributes


def test_parent_reference_does_not_retain_operation_or_span(harness: SDKHarness) -> None:
    """*Prepare*: A completed operation holds a large input and has a child reference.
    *Do*: Release the operation, then record a child using the saved reference.
    *Assert*: Payload owners are collected while trace lineage, conversation, and an
    unsampled parent's flags and state are preserved.
    """

    # Prepare
    def parent_reference() -> tuple[SpanReference, weakref.ReferenceType[Operation], weakref.ReferenceType[Span]]:
        with harness.observability.operation(
            "chat",
            conversation_id="session-1",
            conversation_compacted=True,
            include_content=True,
            input_messages=[{"role": "user", "parts": [{"type": "text", "content": "large input" * 1000}]}],
        ) as operation:
            reference = operation.reference()
            operation_ref = weakref.ref(operation)
            span_ref = weakref.ref(get_current_span())
        return reference, operation_ref, span_ref

    # Do
    reference, operation_ref, span_ref = parent_reference()
    gc.collect()
    assert operation_ref() is None
    assert span_ref() is None
    assert isinstance(get_current_span(reference.otel_context), NonRecordingSpan)
    with harness.observability.tool("lookup", parent=reference):
        pass
    harness.observability.flush()
    # Assert
    child = harness.span_exporter.get_finished_spans()[-1]
    assert child.parent is not None and child.parent.span_id == reference.span_context.span_id
    assert (child.attributes or {})[c.ATTR_GEN_AI_CONVERSATION_ID] == "session-1"
    assert (child.attributes or {})[c.ATTR_GEN_AI_CONVERSATION_COMPACTED] is True
    unsampled = SpanReference(
        name="chat",
        span_context=SpanContext(
            trace_id=123,
            span_id=456,
            is_remote=False,
            trace_flags=TraceFlags(TraceFlags.DEFAULT),
            trace_state=TraceState([("vendor", "state")]),
        ),
    )
    with harness.observability.operation("chat", parent=unsampled):
        context = get_current_span().get_span_context()
        assert context.trace_id == unsampled.span_context.trace_id
        assert context.trace_flags == TraceFlags.DEFAULT
        assert context.trace_state == unsampled.span_context.trace_state
