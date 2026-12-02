"""Tests for trace/span context management."""

from dataclasses import dataclass

from cmpnd import context
from cmpnd.context import (
    clear_context,
    get_current_span,
    get_current_trace,
    pop_span,
    push_span,
    set_current_trace,
)
from tests._lifecycle import lone_span, started_trace


def test_producer_context_preserves_frozen_errors_and_restores_nested_context():
    @dataclass(frozen=True)
    class FrozenFailure(Exception):
        message: str

    failure = FrozenFailure("original failure")
    with context.producer_context('{"tags":{"caller":"outer"}}'):
        caught = None
        try:
            with context.producer_context('{"tags":{"caller":"inner"}}'):
                raise failure
        except FrozenFailure as error:
            caught = error
        assert caught is failure
        assert context._current_producer_context() == {"tags": {"caller": "outer"}}
    assert context._current_producer_context() == {}


class TestTraceContext:
    """Tests for trace context management."""

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()

    def test_get_current_trace_when_empty(self):
        """Test getting current trace when none set."""
        assert get_current_trace() is None

    def test_set_and_get_current_trace(self):
        """Test setting and getting current trace."""
        trace = started_trace()
        set_current_trace(trace)

        assert get_current_trace() is trace

    def test_clear_current_trace(self):
        """Test clearing current trace."""
        trace = started_trace()
        set_current_trace(trace)
        set_current_trace(None)

        assert get_current_trace() is None


class TestSpanContext:
    """Tests for span context management."""

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()

    def test_get_current_span_when_empty(self):
        """Test getting current span when none set."""
        assert get_current_span() is None

    def test_push_and_get_span(self):
        """Test pushing and getting span."""
        span = lone_span(name="test")
        push_span(span)

        assert get_current_span() is span

    def test_push_multiple_spans(self):
        """Test pushing multiple spans creates stack."""
        span1 = lone_span(name="span1")
        span2 = lone_span(name="span2")
        span3 = lone_span(name="span3")

        push_span(span1)
        push_span(span2)
        push_span(span3)

        # Current span should be the last pushed
        assert get_current_span() is span3

    def test_pop_span(self):
        """Test popping span from stack."""
        span1 = lone_span(name="span1")
        span2 = lone_span(name="span2")

        push_span(span1)
        push_span(span2)

        popped = pop_span()
        assert popped is span2
        assert get_current_span() is span1

    def test_pop_span_returns_none_when_empty(self):
        """Test popping from empty stack returns None."""
        assert pop_span() is None

    def test_span_stack_behavior(self):
        """Test full span stack LIFO behavior."""
        spans = [lone_span(name=f"span{i}") for i in range(5)]

        for span in spans:
            push_span(span)

        # Pop in reverse order
        for span in reversed(spans):
            assert get_current_span() is span
            assert pop_span() is span

        assert get_current_span() is None


class TestClearContext:
    """Tests for clear_context function."""

    def test_clear_context_clears_trace(self):
        """Test clear_context clears trace."""
        set_current_trace(started_trace())
        clear_context()
        assert get_current_trace() is None

    def test_clear_context_clears_spans(self):
        """Test clear_context clears span stack."""
        push_span(lone_span(name="test"))
        push_span(lone_span(name="test2"))
        clear_context()
        assert get_current_span() is None


class TestCreateChildSpan:
    """Tests for the create_child_span helper."""

    def teardown_method(self):
        clear_context()

    def test_creates_span_with_name_and_type(self):
        """Basic span creation with name and type."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        span = create_child_span("predict", SpanType.PREDICT)

        assert span.name == "predict"
        assert span.span_type == SpanType.PREDICT
        assert span.span_id is not None
        assert span.start_time is not None

    def test_inherits_trace_id_from_current_trace(self):
        """Span should get trace_id from the active trace."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        trace = started_trace()
        set_current_trace(trace)

        span = create_child_span("lm_call", SpanType.LM_CALL)

        assert span.trace_id == trace.trace_id

    def test_generates_trace_id_when_no_trace(self):
        """Span should generate its own trace_id if no trace is active."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        span = create_child_span("orphan", SpanType.MODULE)

        assert span.trace_id is not None

    def test_sets_parent_span_id_from_current_span(self):
        """Span should get parent_span_id from the active span."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        trace = started_trace()
        set_current_trace(trace)
        parent = lone_span(name="parent")
        push_span(parent)

        child = create_child_span("child", SpanType.LM_CALL)

        assert child.parent_span_id == parent.span_id

    def test_no_parent_span_when_stack_empty(self):
        """Span should have None parent_span_id when no active span."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        span = create_child_span("root", SpanType.MODULE)

        assert span.parent_span_id is None

    def test_passes_the_adapter_type_to_the_span(self):
        """An adapter span names its adapter."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        span = create_child_span(
            "adapter",
            SpanType.ADAPTER_FORMAT,
            adapter_type="ChatAdapter",
        )

        assert span.adapter_type == "ChatAdapter"

    def test_each_call_gets_unique_span_id(self):
        """Two calls should produce different span_ids."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        span1 = create_child_span("a", SpanType.MODULE)
        span2 = create_child_span("b", SpanType.MODULE)

        assert span1.span_id != span2.span_id

    def test_nested_spans_chain_parent_ids(self):
        """Pushing spans and creating children should chain parent_span_ids."""
        from cmpnd.context import create_child_span
        from cmpnd.models import SpanType

        trace = started_trace()
        set_current_trace(trace)

        root = create_child_span("root", SpanType.MODULE)
        push_span(root)

        child = create_child_span("child", SpanType.PREDICT)
        push_span(child)

        grandchild = create_child_span("grandchild", SpanType.LM_CALL)

        assert root.parent_span_id is None
        assert child.parent_span_id == root.span_id
        assert grandchild.parent_span_id == child.span_id
        assert grandchild.trace_id == trace.trace_id


def test_the_span_start_listener_sees_each_span_as_it_is_pushed():
    seen = []
    previous = context.set_span_start_listener(seen.append)
    try:
        span = lone_span(name="root")
        push_span(span)
        assert [content.span_id for content in seen] == [span.span_id]
        assert not span.closed, "the listener sees the span before it ends"
        pop_span()
    finally:
        assert context.set_span_start_listener(previous) == seen.append


def test_a_failing_span_start_listener_never_fails_the_push():
    def refuse(_span):
        raise RuntimeError("the worker refused the start")

    previous = context.set_span_start_listener(refuse)
    try:
        span = lone_span(name="root")
        push_span(span)
        assert get_current_span() is span
        pop_span()
    finally:
        context.set_span_start_listener(previous)
