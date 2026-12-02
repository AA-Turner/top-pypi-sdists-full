"""Tests for decorators and context managers."""

import logging
from typing import Any
from unittest import mock

import pytest

from cmpnd.configuration import configure
from cmpnd.context import clear_context, get_current_span, set_current_trace
from cmpnd.decorators import start_span, trace
from cmpnd.exporter_http import BatchExporter
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import ClosedSpan, TraceDraft


class TestStartSpan:
    """Tests for start_span context manager."""

    def setup_method(self):
        """Configure SDK before each test."""
        configure(api_key="test_key")
        self._patchers: list[Any] = []

    def teardown_method(self):
        """Clear context after each test."""
        for patcher in self._patchers:
            patcher.stop()
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_start_span_creates_span(self):
        """Test start_span creates a span."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            with start_span("test_span") as span:
                assert span.name == "test_span"
                assert span.span_type == SpanType.UNKNOWN
                assert span.start_time is not None

    def test_start_span_with_type(self):
        """Test start_span with custom span type."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            with start_span("retrieval", span_type=SpanType.RETRIEVE) as span:
                assert span.span_type == SpanType.RETRIEVE

    def test_start_span_with_tags(self):
        """Test start_span with tags."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            with start_span("tagged", tags={"key": "value"}) as span:
                assert span.attributes["key"] == "value"

    def test_start_span_closes_the_span_on_exit(self):
        """The span closes when its block ends, and the closed span is exported."""
        exported = self._export_in_a_trace()
        with start_span("test") as span:
            assert not span.closed
        assert span.closed
        (closed,) = exported
        assert closed.span_id == span.span_id
        assert closed.end_time >= closed.start_time

    def test_start_span_sets_ok_status(self):
        """Test start_span sets OK status on successful exit."""
        exported = self._export_in_a_trace()
        with start_span("test"):
            pass
        assert exported[0].outcome == "ok"

    def test_start_span_sets_error_on_exception(self):
        """Test start_span sets error status on exception."""
        exported = self._export_in_a_trace()
        with pytest.raises(ValueError):
            with start_span("test"):
                raise ValueError("test error")

        (closed,) = exported
        assert closed.outcome == "error"
        assert closed.error_message == "test error"
        assert closed.error_type == "ValueError"

    def _export_in_a_trace(self) -> list[ClosedSpan]:
        """Open a trace for the spans to join, and record the spans it exports."""
        set_current_trace(TraceDraft().start())
        exported: list[ClosedSpan] = []
        exporter = mock.create_autospec(BatchExporter, instance=True)
        exporter.export_span.side_effect = exported.append
        patcher = mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter)
        patcher.start()
        self._patchers.append(patcher)
        return exported

    def test_start_span_nesting(self):
        """Test nested start_span creates parent-child relationship."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            with start_span("parent") as parent_span:
                assert get_current_span() is parent_span

                with start_span("child") as child_span:
                    assert get_current_span() is child_span
                    assert child_span.parent_span_id == parent_span.span_id

                # After child exits, parent is current again
                assert get_current_span() is parent_span

    def test_start_span_allows_setting_outputs(self):
        """Test can set outputs within span context."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):
            with start_span("test") as span:
                span.set_outputs({"result": 42})

            assert span.outputs == {"result": 42}


class TestTraceDecorator:
    """Tests for @trace decorator."""

    def setup_method(self):
        """Configure SDK and open a trace for the decorated calls to join."""
        configure(api_key="test_key")
        set_current_trace(TraceDraft().start())

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_trace_decorator_sync_function(self):
        """Test @trace decorator on sync function."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):

            @trace(name="my_func")
            def my_function(x, y):
                return x + y

            result = my_function(2, 3)
            assert result == 5

    def test_trace_decorator_preserves_function_name(self):
        """Test @trace preserves function metadata."""

        @trace()
        def original_function():
            """Original docstring."""
            pass

        assert original_function.__name__ == "original_function"
        assert original_function.__doc__ == "Original docstring."

    def test_trace_decorator_default_name(self):
        """Test @trace uses function name as default span name."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace()
            def my_custom_function():
                return 42

            my_custom_function()

        assert captured_span is not None
        assert captured_span.name == "my_custom_function"

    def test_trace_decorator_captures_inputs(self):
        """Test @trace captures function inputs."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace(capture_inputs=True)
            def func_with_args(name, count=10):
                return f"{name}: {count}"

            func_with_args("test", count=5)

        assert captured_span.detail.inputs["name"] == "test"
        assert captured_span.detail.inputs["count"] == 5

    def test_trace_decorator_captures_outputs(self):
        """Test @trace captures function outputs."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace(capture_outputs=True)
            def returning_func():
                return {"answer": 42}

            returning_func()

        assert captured_span.detail.outputs == {"answer": 42}

    def test_trace_decorator_with_exception(self):
        """Test @trace handles exceptions."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace()
            def failing_func():
                raise RuntimeError("intentional failure")

            with pytest.raises(RuntimeError):
                failing_func()

        assert captured_span.outcome == "error"
        assert "intentional failure" in captured_span.error_message

    def test_trace_decorator_with_span_type(self):
        """Test @trace with custom span type."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace(span_type=SpanType.RETRIEVE)
            def retrieval_func():
                return ["doc1", "doc2"]

            retrieval_func()

        assert captured_span.span_type == SpanType.RETRIEVE


class TestTraceDecoratorAsync:
    """Tests for @trace decorator on async functions."""

    def setup_method(self):
        """Configure SDK and open a trace for the decorated calls to join."""
        configure(api_key="test_key")
        set_current_trace(TraceDraft().start())

    def teardown_method(self):
        """Clear context after each test."""
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    @pytest.mark.asyncio
    async def test_trace_decorator_async_function(self):
        """Test @trace decorator on async function."""
        with mock.patch("cmpnd.exporter.get_exporter", return_value=None):

            @trace(name="async_func")
            async def my_async_function(x):
                return x * 2

            result = await my_async_function(5)
            assert result == 10

    @pytest.mark.asyncio
    async def test_trace_decorator_async_with_exception(self):
        """Test @trace handles async exceptions."""
        captured_span = None

        def mock_exporter():
            class MockExporter:
                def export_span(self, span):
                    nonlocal captured_span
                    captured_span = span

            return MockExporter()

        with mock.patch("cmpnd.exporter.get_exporter", mock_exporter):

            @trace()
            async def failing_async():
                raise ValueError("async error")

            with pytest.raises(ValueError):
                await failing_async()

        assert captured_span.outcome == "error"


class TestSpansOutsideATrace:
    """A span joins a started trace or is not exported (see test_untraced_spans.py)."""

    def setup_method(self):
        configure(api_key="test_key")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_a_span_with_no_trace_in_context_is_not_exported_and_warns_once(self, caplog):
        exporter = mock.create_autospec(BatchExporter, instance=True)
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            with caplog.at_level(logging.WARNING, logger="cmpnd"):
                with start_span("first") as span:
                    span.set_attribute("k", "v")
                with start_span("second"):
                    pass

        exporter.export_span.assert_not_called()
        warnings = [r for r in caplog.records if "no trace in its context" in r.getMessage()]
        assert len(warnings) == 1
        assert "contextvars.copy_context()" in warnings[0].getMessage()

    def test_an_explicit_parent_gives_the_span_its_trace(self):
        """A thread that does not carry the caller's context joins the trace of the parent it is handed."""
        import threading

        exported = []
        exporter = mock.create_autospec(BatchExporter, instance=True)
        exporter.export_span.side_effect = exported.append
        parent_trace = TraceDraft().start()
        set_current_trace(parent_trace)
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            with start_span("parent") as parent:

                def work() -> None:
                    with start_span("child", parent=parent):
                        pass

                worker = threading.Thread(target=work)
                worker.start()
                worker.join(timeout=10)

        child = next(s for s in exported if s.name == "child")
        assert child.parent_span_id == parent.span_id
        assert child.trace_id == parent_trace.trace_id

    def test_a_child_of_a_span_outside_any_trace_is_not_exported(self):
        """A parent that joined no trace hands its child no started trace to join."""
        exporter = mock.create_autospec(BatchExporter, instance=True)
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            with start_span("parent") as parent:
                pass
            with start_span("child", parent=parent):
                pass

        exporter.export_span.assert_not_called()

    def test_a_span_nested_under_an_explicit_parent_joins_the_parents_trace(self):
        """On a thread that carries no trace, a span nested in ``start_span(parent=...)`` joins that trace too."""
        import threading

        exported = []
        exporter = mock.create_autospec(BatchExporter, instance=True)
        exporter.export_span.side_effect = exported.append
        parent_trace = TraceDraft().start()
        set_current_trace(parent_trace)
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exporter):
            with start_span("parent") as parent:

                @trace(name="decorated")
                def decorated() -> None:
                    pass

                def work() -> None:
                    with start_span("child", parent=parent) as child:
                        with start_span("grandchild"):
                            decorated()
                    assert child.in_started_trace

                worker = threading.Thread(target=work)
                worker.start()
                worker.join(timeout=10)

        by_name = {s.name: s for s in exported}
        assert set(by_name) == {"parent", "child", "grandchild", "decorated"}
        assert {s.trace_id for s in exported} == {parent_trace.trace_id}
        assert by_name["grandchild"].parent_span_id == by_name["child"].span_id
        assert by_name["decorated"].parent_span_id == by_name["grandchild"].span_id
