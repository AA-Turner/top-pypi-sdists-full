"""The interpreter-execute callback records one span per REPL code cell.

These drive DSPy's *real* ``@with_callbacks`` dispatch — a fake interpreter that
decorates its own ``execute`` the way ``PythonInterpreter`` does — so the span
shape is proven against the dispatch that a real run takes, without Deno. No
module is involved, which is exactly why it proves the instrumentation is
interpreter-level rather than coupled to ``RLM``.
"""

import contextvars
import importlib.util
import json
from unittest import mock
from uuid import uuid4

import pytest

from cmpnd.configuration import configure
from cmpnd.context import (
    clear_context,
    get_current_span,
    get_current_trace,
    push_span,
    set_current_trace,
)
from cmpnd.models import SpanType
from cmpnd.trace_lifecycle import TraceDraft

pytest.importorskip("dspy")

import dspy
from dspy.utils.callback import BaseCallback, with_callbacks

# The CodeInterpreter callbacks (and the python_interpreter symbols below) are a
# DSPy >= 3.3.1 addition. The CI matrix also runs older DSPy, where importing them
# raises — skip the whole module there rather than failing collection.
if not hasattr(BaseCallback, "on_interpreter_execute_start"):
    pytest.skip("needs DSPy>=3.3.1 (CodeInterpreter callbacks)", allow_module_level=True)

from dspy.primitives.python_interpreter import (
    CodeExecutionError,
    CodeInterpreterError,
    FinalOutput,
)


class FakeInterpreter:
    """A stand-in for ``PythonInterpreter`` that runs no Deno.

    ``execute`` is decorated exactly as the real one is, so calling it fires the
    ``on_interpreter_execute_*`` hooks through DSPy's own dispatch. Its return
    value is scripted per test: a stdout string, a ``FinalOutput``, or a raise.
    """

    def __init__(self, result=None, raises=None):
        self._result = result
        self._raises = raises

    @property
    def tools(self):
        return {}

    @with_callbacks
    def start(self):
        pass

    @with_callbacks
    def shutdown(self):
        pass

    @with_callbacks
    def execute(self, code: str, variables=None):
        if self._raises is not None:
            raise self._raises
        return self._result

    @with_callbacks
    def invoke_tool(self, tool_name: str, kwargs: dict):
        # A real interpreter routes a user dspy.Tool through Tool.__call__ here (so
        # an on_tool_* pair fires); a builtin returns a value directly. _real_tool
        # scripts which case this fake takes.
        real = getattr(self, "_real_tool", None)
        if real is not None:
            return real(**kwargs)
        return f"{tool_name}({kwargs}) -> ok"


class _CaptureExporter:
    def __init__(self):
        self.spans = []

    def export_span(self, span):
        self.spans.append(span)

    def export_trace_start(self, trace):
        pass


def _callback():
    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        from cmpnd.callback import CmpndCallback

        return CmpndCallback()


def _root_rlm_span(trace_id):
    """Push a streaming RLM parent span + trace the way a real RLM run would."""
    trace = TraceDraft(trace_id=trace_id, streaming=True).start()
    set_current_trace(trace)
    parent = trace.open_span("RLM.forward", SpanType.RLM)
    push_span(parent)
    return parent


class TestInterpreterExecuteSpan:
    def setup_method(self):
        configure(api_key="test_key", endpoint="http://localhost:8000")

    def teardown_method(self):
        clear_context()
        import cmpnd.configuration

        cmpnd.configuration._config = None
        from cmpnd.exporter import shutdown_exporter

        shutdown_exporter()

    def test_execute_emits_one_span_nested_under_the_active_span(self):
        callback = _callback()
        trace_id = uuid4()
        parent = _root_rlm_span(trace_id)
        exp = _CaptureExporter()

        interp = FakeInterpreter(result="hello from cell 1\n")
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                out = interp.execute("print('hello from cell 1')")

        assert out == "hello from cell 1\n"  # dispatch did not swallow the return
        assert len(exp.spans) == 1
        span = exp.spans[0]
        assert span.span_type == SpanType.INTERPRETER_EXECUTE
        assert span.trace_id == trace_id
        assert span.parent_span_id == parent.span_id  # nested under RLM, not a root
        assert span.outcome == "ok"
        assert span.detail.inputs == {"code": "print('hello from cell 1')"}
        assert span.detail.outputs == {"stdout": "hello from cell 1\n"}
        # The span closed: the interpreter did not leave itself on the stack.
        assert get_current_span() is parent

    def test_final_output_is_recorded_distinctly_from_stdout(self):
        callback = _callback()
        _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        interp = FakeInterpreter(result=FinalOutput("4"))
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.execute("SUBMIT(answer='4')")

        span = exp.spans[0]
        assert span.detail.outputs == {"final_output": "4"}
        assert "stdout" not in (span.detail.outputs or {})
        assert span.detail.attributes.get("interpreter.submitted") == "true"

    @pytest.mark.parametrize(
        "exc",
        [
            CodeExecutionError("NameError: name 'x' is not defined"),
            CodeInterpreterError("interpreter died"),
        ],
    )
    def test_a_raised_cell_errors_the_span(self, exc):
        callback = _callback()
        _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        interp = FakeInterpreter(raises=exc)
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                with pytest.raises(type(exc)):
                    interp.execute("x + 1")

        span = exp.spans[0]
        assert span.outcome == "error"
        assert span.error_type == type(exc).__name__
        assert get_current_span() is not None  # the stack was unwound to the RLM parent

    def test_stdout_is_truncated_at_the_output_field_cap(self):
        callback = _callback()
        callback._max_output_field_size = 128
        _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        big = "x" * 10_000
        interp = FakeInterpreter(result=big)
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.execute("print('x' * 10000)")

        # The closed span holds its outputs as they go on the wire, within the cap.
        assert len(json.dumps(exp.spans[0].detail.outputs)) < len(big)

    def _push_execute_span(self, trace_id, parent):
        """Stand in for being mid-execute(): push an interpreter_execute span."""
        trace = get_current_trace()
        assert trace is not None and trace.trace_id == trace_id
        exec_span = trace.open_span("PythonInterpreter.execute", SpanType.INTERPRETER_EXECUTE, parent=parent)
        push_span(exec_span)
        return exec_span

    def test_a_builtin_tool_call_synthesizes_one_tool_span_under_execute(self):
        callback = _callback()
        trace_id = uuid4()
        parent = _root_rlm_span(trace_id)
        exec_span = self._push_execute_span(trace_id, parent)
        exp = _CaptureExporter()

        interp = FakeInterpreter()  # no _real_tool: a builtin path
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.invoke_tool("llm_query", {"prompt": "hi"})

        tools = [s for s in exp.spans if s.span_type == SpanType.TOOL]
        assert len(tools) == 1
        span = tools[0]
        assert span.parent_span_id == exec_span.span_id  # nested under execute
        assert span.detail.attributes.get("tool.synthesized") == "true"
        assert span.detail.attributes.get("tool.name") == "llm_query"
        assert span.detail.inputs == {"prompt": "hi"}
        assert span.outcome == "ok"
        assert not callback._interpreter_tool_frames  # frame was closed

    def test_a_real_tool_call_is_not_duplicated_by_a_synthesized_span(self):
        callback = _callback()
        trace_id = uuid4()
        parent = _root_rlm_span(trace_id)
        self._push_execute_span(trace_id, parent)
        exp = _CaptureExporter()

        def add(a: int, b: int) -> int:
            "Add two ints."
            return a + b

        real_tool = dspy.Tool(add)
        interp = FakeInterpreter()
        interp._real_tool = real_tool  # invoke_tool routes through Tool.__call__

        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                out = interp.invoke_tool("add", {"a": 2, "b": 3})

        assert out == 5
        tools = [s for s in exp.spans if s.span_type == SpanType.TOOL]
        assert len(tools) == 1  # the real Tool span only — the synthesized row is suppressed
        assert tools[0].detail.attributes.get("tool.synthesized") != "true"
        assert tools[0].detail.attributes.get("tool.name") == "add"
        assert not callback._interpreter_tool_frames

    def test_overlapping_interpreter_tool_calls_stay_isolated_across_contexts(self):
        # Two RLM runs on different execution contexts (e.g. threads under
        # dspy.Evaluate) both drive interpreter tool calls against the one shared
        # callback. Their tool-call frames must not cross: A runs a real dspy.Tool,
        # B is a builtin, and A's real tool must mark A's frame — not whichever was
        # opened last. copy_context() stands in for the two threads exactly, since
        # the isolation this relies on IS the contextvar copy a thread gets.
        callback = _callback()
        exp = _CaptureExporter()

        def add(a: int, b: int) -> int:
            "Add two ints."
            return a + b

        real_tool = dspy.Tool(add)

        def setup_and_open(trace_id, call_id, tool_name):
            parent = _root_rlm_span(trace_id)
            trace = get_current_trace()
            assert trace is not None
            push_span(trace.open_span("X.execute", SpanType.INTERPRETER_EXECUTE, parent=parent))
            callback.on_interpreter_tool_call_start(call_id, object(), {"tool_name": tool_name, "kwargs": {}})

        ctx_a = contextvars.copy_context()
        ctx_b = contextvars.copy_context()
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            ctx_a.run(setup_and_open, uuid4(), "A", "real_tool")
            ctx_b.run(setup_and_open, uuid4(), "B", "llm_query")  # opened last — the old bug's "[-1]"
            # A's real dspy.Tool fires within A's context.
            ctx_a.run(callback.on_tool_start, "tool-A", real_tool, {"kwargs": {"a": 1, "b": 2}})
            ctx_a.run(callback.on_tool_end, "tool-A", 3, None)
            ctx_a.run(callback.on_interpreter_tool_call_end, "A", "ok", None)
            ctx_b.run(callback.on_interpreter_tool_call_end, "B", "builtin-out", None)

        tools = [s for s in exp.spans if s.span_type == SpanType.TOOL]
        synth = [s for s in tools if s.detail.attributes.get("tool.synthesized") == "true"]
        real = [s for s in tools if s.detail.attributes.get("tool.synthesized") != "true"]
        # A's real tool marked A's frame → A's synthesized row suppressed, one real span.
        # B saw no real tool → exactly one synthesized span. Under the old shared-list
        # code A's tool marked B, inverting both.
        assert [s.detail.attributes.get("tool.name") for s in synth] == ["llm_query"]
        assert [s.detail.attributes.get("tool.name") for s in real] == ["add"]

    @pytest.mark.parametrize("setup_variable", ["__dspy_host_token", "__dspy_spec"])
    def test_the_sandboxed_dspy_setup_run_records_no_span(self, setup_variable):
        # RLM starts each forward by running the sandbox side of its dspy as the
        # session's first cell, marked by `__dspy_host_token` on DSPy 3.4.x and by
        # `__dspy_spec` from DSPy 3.5. That cell is DSPy's machinery rather than a step
        # the program took, so it records nothing, and the program's own first cell is
        # the first span.
        callback = _callback()
        parent = _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        interp = FakeInterpreter(result="")
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.execute('"""Sandbox side of the dspy facade."""', variables={setup_variable: "t0k"})
                assert exp.spans == []
                assert get_current_span() is parent
                interp.execute("print(rows[0])")

        assert [span.detail.inputs for span in exp.spans] == [{"code": "print(rows[0])"}]

    @pytest.mark.skipif(
        importlib.util.find_spec("dspy.primitives.facade") is None,
        reason="DSPy before 3.4.1 runs no sandboxed-dspy setup",
    )
    def test_the_setup_run_is_recognized_by_dspys_own_variable_name(self):
        from dspy.primitives import facade

        from cmpnd.callback import SANDBOX_SETUP_VARIABLES

        if hasattr(facade, "HOST_TOKEN_VAR"):  # DSPy 3.4.x
            assert facade.HOST_TOKEN_VAR in SANDBOX_SETUP_VARIABLES
        else:  # DSPy 3.5 runs BOOTSTRAP with its spec as the cell's one variable.
            assert "__dspy_bootstrap(__dspy_spec)" in facade.BOOTSTRAP
            assert "__dspy_spec" in SANDBOX_SETUP_VARIABLES

    @pytest.mark.parametrize(
        ("sent", "recorded"),
        [
            ("print(rows[0])", "print(rows[0])"),
            ("{prelude}print(rows[0])", "print(rows[0])"),
            (
                "from __future__ import annotations\n{prelude}print(rows[0])",
                "from __future__ import annotations\nprint(rows[0])",
            ),
        ],
        ids=["plain", "prelude", "after-future-import"],
    )
    def test_a_cell_records_the_code_the_model_wrote(self, sent, recorded):
        # DSPy 3.5's RLM adds a rebinding line to each cell before it runs in a sandbox,
        # after any `from __future__` imports. The span records the cell without it.
        from cmpnd.callback import RLM_CELL_PRELUDE

        callback = _callback()
        _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        interp = FakeInterpreter(result="")
        with mock.patch("cmpnd.exporter.get_exporter", autospec=True, return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.execute(sent.format(prelude=RLM_CELL_PRELUDE))

        assert [span.detail.inputs for span in exp.spans] == [{"code": recorded}]

    @pytest.mark.skipif(
        importlib.util.find_spec("dspy.predict.rlm") is None
        or not hasattr(importlib.import_module("dspy.predict.rlm"), "_REBIND"),
        reason="DSPy before 3.5 adds no prelude to a cell",
    )
    def test_the_prelude_is_dspys_own(self):
        from dspy.predict import rlm

        from cmpnd.callback import RLM_CELL_PRELUDE

        assert rlm._REBIND == RLM_CELL_PRELUDE

    def test_no_span_when_no_trace_and_no_span_are_active(self):
        callback = _callback()
        exp = _CaptureExporter()

        interp = FakeInterpreter(result="orphan output")
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                out = interp.execute("print('orphan')")

        assert out == "orphan output"  # the call still runs
        assert exp.spans == []  # but no span is attached to nothing
        assert get_current_span() is None

    def test_startup_and_shutdown_fold_into_the_enclosing_span_as_attributes(self):
        callback = _callback()
        parent = _root_rlm_span(uuid4())
        exp = _CaptureExporter()

        interp = FakeInterpreter()
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.start()
                interp.shutdown()

        assert exp.spans == []  # lifecycle events emit no span of their own
        assert "interpreter.startup_ms" in parent.attributes
        assert "interpreter.shutdown_ms" in parent.attributes
        float(parent.attributes["interpreter.startup_ms"])  # parses as a number

    def test_a_lifecycle_event_with_no_enclosing_span_is_dropped(self):
        callback = _callback()
        exp = _CaptureExporter()

        interp = FakeInterpreter()
        with mock.patch("cmpnd.exporter.get_exporter", return_value=exp):
            with dspy.context(callbacks=[callback]):
                interp.start()  # pooled pre-warm: no trace, no span

        assert exp.spans == []
        assert not callback._interpreter_lifecycle_starts  # frame cleaned up, not leaked
