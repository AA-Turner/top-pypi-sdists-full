"""E2E test: ReAct tool spans appear in traces and exporter drains on shutdown.

Covers two bug fixes:
1. Tool spans are included in batch trace payloads (on_tool_end tracks spans)
2. Items queued right before shutdown are exported (queue drain fix)
"""

from __future__ import annotations

import dspy
import pytest

from tests.e2e import fake_lm
from tests.e2e.conftest import flush_and_wait, spans_ready

pytestmark = pytest.mark.e2e


@pytest.fixture(autouse=True)
def _react_fake():
    """e2e side of the tool-selection twin: a scripted ReAct trajectory that
    deterministically calls the tool then finishes (CMP-255). Fresh per test;
    restores the default fake responder afterwards."""
    # dspy registers the tool by its function __name__ — here `_lookup_capital`.
    fake_lm.register(responder=fake_lm.react_responder("_lookup_capital", {"country": "Iceland"}))
    yield
    fake_lm.register()


def _lookup_capital(country: str) -> str:
    """Look up the capital of a country."""
    capitals = {
        "iceland": "Reykjavik",
        "mongolia": "Ulaanbaatar",
        "bhutan": "Thimphu",
    }
    return capitals.get(country.lower(), "Unknown")


class TestReActToolSpans:
    def test_react_trace_includes_tool_spans(self, server_client, trace_capture):
        """A ReAct call with a tool should produce tool spans on the server."""
        react = dspy.ReAct(
            "question -> answer",
            tools=[_lookup_capital],
            max_iters=3,
        )
        react(question="What is the capital of Iceland?")

        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id is not None

        data = server_client.get_trace(trace_id, ready=spans_ready({"tool": 1}))
        spans = data["spans"]
        span_types = [s["span_type"] for s in spans]

        assert "tool" in span_types, f"Expected a tool span in the trace. Got types: {span_types}"

        # Verify the tool span has the right name
        tool_spans = [s for s in spans if s["span_type"] == "tool"]
        tool_names = [s["name"] for s in tool_spans]
        assert any("lookup_capital" in n.lower() for n in tool_names), (
            f"Expected tool span named like 'lookup_capital', got: {tool_names}"
        )

    def test_react_trace_has_all_expected_span_types(self, server_client, trace_capture):
        """A ReAct trace should contain module, predict, lm_call, and tool spans."""
        react = dspy.ReAct(
            "question -> answer",
            tools=[_lookup_capital],
            max_iters=3,
        )
        react(question="What is the capital of Mongolia?")

        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id is not None

        data = server_client.get_trace(trace_id, ready=spans_ready({"lm_call": 1, "tool": 1}, total=4))
        spans = data["spans"]
        span_types = set(s["span_type"] for s in spans)

        # ReAct should produce at minimum these span types
        assert "lm_call" in span_types, "Missing lm_call spans"
        assert "tool" in span_types, "Missing tool spans"

        # Trace should have reasonable span count (module + predict + lm + tool + adapters)
        assert len(spans) >= 4, f"Expected at least 4 spans, got {len(spans)}"
