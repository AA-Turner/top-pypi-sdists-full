"""Tool spans for ``dspy.RLM`` user tools.

RLM hands its code interpreter each user tool wrapped in a function that calls
``dspy.Tool.__call__`` (``RLM._make_interpreter_tool``), so DSPy's own
``on_tool_start``/``on_tool_end`` callbacks fire and cmpnd records a TOOL span
under the RLM span. cmpnd leaves RLM's tool path as DSPy built it, so a tool
also gets DSPy's conversion of its arguments to their annotated types.
"""

import contextlib
import inspect

import dspy
import pydantic
import pytest

import cmpnd
from cmpnd import callback, configuration, context, models
from cmpnd.trace_lifecycle import TraceDraft


@pytest.fixture(autouse=True)
def _configured():
    configuration.configure(api_key="test_key", endpoint="http://localhost:8000")
    yield


@pytest.fixture
def use_callbacks():
    """Installs DSPy callbacks for the rest of one test through dspy.context.

    monkeypatch cannot set them: dspy.settings serves callbacks from its config
    through __getattr__, so pytest 9.2's monkeypatch records the attribute as
    unset and its teardown delattr fails.
    """
    with contextlib.ExitStack() as stack:
        yield lambda *cbs: stack.enter_context(dspy.context(callbacks=list(cbs)))


@pytest.fixture
def instrumented():
    """Runs one test under auto_instrument(), as a user's process would, and undoes it."""
    cmpnd.auto_instrument()
    try:
        yield
    finally:
        cmpnd.de_instrument()


@contextlib.contextmanager
def _under_rlm_span():
    """Pushes an RLM.forward span on a fresh trace, as RLM.forward's own callback does."""
    context.clear_context()
    context.set_current_trace(TraceDraft().start())
    rlm_span = context.create_child_span("RLM.forward", models.SpanType.MODULE)
    context.push_span(rlm_span)
    try:
        yield rlm_span
    finally:
        # Leave no trace open for the next test, whose hooks would join it.
        context.clear_context()


def _make_rlm():
    def add_pages(first: int, last: int) -> int:
        """Sum a page range."""
        return sum(range(first, last + 1))

    return dspy.RLM("context, query -> answer", tools=[add_pages]), add_pages


def _tracking_callback(monkeypatch):
    tracked = []
    cb = callback.CmpndCallback()
    monkeypatch.setattr(cb, "_track_span", lambda span: tracked.append(span))
    return cb, tracked


def test_auto_instrument_leaves_rlm_tool_path_as_dspy_built_it(instrumented):
    """The interpreter tool is DSPy's own, which routes through dspy.Tool."""
    rlm, add_pages = _make_rlm()
    tool = rlm._prepare_execution_tools()["add_pages"]
    # functools.update_wrapper gives the tool the user function's names, so read the code's own.
    assert tool.__code__.co_qualname.startswith("RLM._make_interpreter_tool")
    # The interpreter builds its sandbox stub from inspect.signature.
    assert inspect.signature(tool) == inspect.signature(add_pages)


def test_tool_span_created_and_nested_under_rlm(monkeypatch, use_callbacks, instrumented):
    """With a callback and an RLM.forward span on the stack, invoking an
    interpreter tool creates one TOOL span parented to the RLM span."""
    cb, tracked = _tracking_callback(monkeypatch)
    use_callbacks(cb)

    with _under_rlm_span() as rlm_span:
        rlm, _ = _make_rlm()
        tools = rlm._prepare_execution_tools()
        result = tools["add_pages"](first=1, last=3)
        # the tool span is unwound after the tool returns, leaving the RLM span
        span_after_tool = context.get_current_span()

    assert result == 6
    assert span_after_tool is rlm_span
    tool_spans = [s for s in tracked if s.span_type == models.SpanType.TOOL]
    assert len(tool_spans) == 1
    span = tool_spans[0]
    assert span.name == "Tool.add_pages"
    assert span.parent_span_id == rlm_span.span_id
    assert span.trace_id == rlm_span.trace_id


def test_tracing_off_calls_tool_without_span():
    """No cmpnd callback registered -> the tool still runs, no span emitted."""
    context.clear_context()
    with dspy.context(callbacks=[]):
        rlm, _ = _make_rlm()
        tools = rlm._prepare_execution_tools()
        assert tools["add_pages"](first=2, last=4) == 9
        assert context.get_current_span() is None


def test_raising_tool_closes_span_and_reraises(monkeypatch, use_callbacks, instrumented):
    cb, tracked = _tracking_callback(monkeypatch)
    use_callbacks(cb)

    def boom(x: int) -> int:
        raise ValueError("nope")

    rlm = dspy.RLM("context, query -> answer", tools=[boom])

    with _under_rlm_span() as rlm_span:
        tools = rlm._prepare_execution_tools()
        with pytest.raises(ValueError, match="nope"):
            tools["boom"](x=1)
        # the tool span is closed even when the tool raises
        span_after_tool = context.get_current_span()

    assert span_after_tool is rlm_span
    tool_spans = [s for s in tracked if s.span_type == models.SpanType.TOOL]
    assert len(tool_spans) == 1
    assert tool_spans[0].outcome == "error"


class Order(pydantic.BaseModel):
    sku: str
    qty: int


def test_typed_tool_argument_arrives_as_its_type_under_auto_instrument(monkeypatch, use_callbacks, instrumented):
    """The interpreter passes a tool JSON values. DSPy converts each to the
    parameter's annotated type, and tracing keeps that conversion."""
    cb, tracked = _tracking_callback(monkeypatch)
    use_callbacks(cb)

    def place(order: Order) -> str:
        """Place an order."""
        return f"{order.qty} x {order.sku}"

    rlm = dspy.RLM("question -> answer", tools=[place])

    with _under_rlm_span():
        tools = rlm._prepare_execution_tools()
        assert tools["place"](order={"sku": "A1", "qty": 2}) == "2 x A1"

    assert [s.name for s in tracked if s.span_type == models.SpanType.TOOL] == ["Tool.place"]
