"""Trace structure integrity tests.

Verify that traces have correct span hierarchies, valid timing,
proper error handling, and consistent signature hashes.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import dspy
import pytest

from tests.e2e.conftest import ServerClient, flush_and_wait, generated_program_id

pytestmark = pytest.mark.e2e


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _fetch_trace(server_client: ServerClient, trace_capture, ready: Callable[[dict[str, Any]], bool]):
    """Flush, then fetch the last captured trace and its spans."""
    flush_and_wait()
    trace_id = trace_capture.last_trace_id
    assert trace_id is not None, "No trace was captured"
    data = server_client.get_trace(trace_id, ready=ready)
    return data["trace"], data["spans"]


def _program_ready(data: dict, expected_program: str) -> bool:
    return (
        data["trace"].get("status") == "ok"
        and bool(data["spans"])
        and data["trace"].get("program_id") == expected_program
    )


# ---------------------------------------------------------------------------
# 1. Span hierarchy
# ---------------------------------------------------------------------------


class TestSpanHierarchy:
    def test_single_root_span(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("question -> answer")
        predict(question="What color is the sky?")

        trace, spans = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: (
                data["trace"]["status"] in ("ok", "error")
                and len([span for span in data["spans"] if not span.get("parent_span_id")]) == 1
            ),
        )

        root_spans = [s for s in spans if s.get("parent_span_id") is None or s.get("parent_span_id") == ""]
        assert len(root_spans) == 1, f"Expected 1 root span, got {len(root_spans)}"

    def test_all_parents_exist(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("question -> answer")
        predict(question="Name a prime number.")

        def ready(data: dict) -> bool:
            spans = data["spans"]
            ids = {span["span_id"] for span in spans}
            return (
                data["trace"]["status"] in ("ok", "error")
                and bool(spans)
                and all(not span.get("parent_span_id") or span["parent_span_id"] in ids for span in spans)
            )

        trace, spans = _fetch_trace(server_client, trace_capture, ready)

        span_ids = {s["span_id"] for s in spans}
        for span in spans:
            parent_id = span.get("parent_span_id")
            if parent_id and parent_id != "":
                assert parent_id in span_ids, f"Span {span['span_id']} references missing parent {parent_id}"


# ---------------------------------------------------------------------------
# 2. Trace timing
# ---------------------------------------------------------------------------


class TestTraceTiming:
    def test_trace_time_ordering(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("question -> answer")
        predict(question="What is 2+2?")

        trace, spans = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: (
                data["trace"].get("start_time") is not None
                and data["trace"].get("end_time") is not None
                and data["trace"]["start_time"] < data["trace"]["end_time"]
            ),
        )

        assert trace["start_time"] < trace["end_time"]

    def test_span_time_ordering(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("question -> answer")
        predict(question="What is the capital of France?")

        trace, spans = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: (
                bool(data["spans"])
                and all(
                    span.get("start_time") is not None
                    and span.get("end_time") is not None
                    and span["start_time"] <= span["end_time"]
                    for span in data["spans"]
                )
            ),
        )

        for span in spans:
            start = span.get("start_time")
            end = span.get("end_time")
            assert start is not None and end is not None
            assert start <= end, f"Span {span['span_id']} start ({start}) > end ({end})"


# ---------------------------------------------------------------------------
# 3. Error trace
# ---------------------------------------------------------------------------


class TestErrorTrace:
    def test_error_trace_still_recorded(self, server_client: ServerClient, trace_capture):
        class BadOutput(dspy.Signature):
            """Return a nested dictionary — likely to cause parse issues."""

            question: str = dspy.InputField()
            result: dict = dspy.OutputField(desc="a dictionary with nested keys")

        predict = dspy.Predict(BadOutput)
        try:
            predict(question="Give me a complex nested dictionary with 10 keys.")
        except Exception:
            pass

        flush_and_wait()

        assert len(trace_capture.trace_ids) > 0, "No trace was captured"

        trace_id = trace_capture.last_trace_id
        data = server_client.get_trace(trace_id, ready=lambda detail: detail["trace"]["status"] in ("ok", "error"))
        trace = data["trace"]

        assert trace["status"] in ("ok", "error")


# ---------------------------------------------------------------------------
# 4. Signature hash consistency
# ---------------------------------------------------------------------------


class TestProgramConsistency:
    def test_same_signature_same_program(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("city -> population_estimate")
        expected_program = generated_program_id(predict)

        # First call
        predict(city="Tokyo")
        flush_and_wait()
        first_trace_id = trace_capture.trace_ids[0]
        first_data = server_client.get_trace(first_trace_id, ready=lambda data: _program_ready(data, expected_program))
        first_program = first_data["trace"]["program_id"]
        assert first_program == expected_program

        # Second call — different input, same signature
        predict(city="London")
        flush_and_wait()
        second_trace_id = trace_capture.trace_ids[1]
        second_data = server_client.get_trace(
            second_trace_id, ready=lambda data: _program_ready(data, expected_program)
        )
        second_program = second_data["trace"]["program_id"]
        assert second_program == expected_program

        assert first_program == second_program, (
            f"Same signature produced different programs: {first_program} vs {second_program}"
        )

    def test_trace_program_matches_sdk(self, server_client: ServerClient, trace_capture):
        predict = dspy.Predict("topic -> summary")
        expected_program = generated_program_id(predict)
        predict(topic="Machine learning")

        trace, _ = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: _program_ready(data, expected_program),
        )

        assert trace["program_id"] == expected_program


# ---------------------------------------------------------------------------
# 5. User attribution
# ---------------------------------------------------------------------------


def test_trace_has_user_attribution(server_client: ServerClient, trace_capture, current_user_id: str | None):
    """Verifies the selected trace carries user_id matching the API key owner."""
    if current_user_id is None:
        pytest.skip(
            "test api key is not attributed to a user; recreate it via the web account UI "
            "to enable attribution assertions"
        )

    class QA(dspy.Signature):
        """Answer simple factual questions."""

        question: str = dspy.InputField()
        answer: str = dspy.OutputField()

    dspy.Predict(QA)(question="What is 2 plus 2?")

    flush_and_wait()
    assert trace_capture.last_trace_id is not None, "exporter did not capture any trace"

    trace_response = server_client.get_trace(
        trace_capture.last_trace_id,
        ready=lambda data: data["trace"].get("user_id") == current_user_id,
    )
    # get_trace returns { "trace": {...}, "spans": [...] }
    trace = trace_response.get("trace") or trace_response
    assert trace.get("user_id") == current_user_id, (
        f"expected trace.user_id == {current_user_id}, got {trace.get('user_id')}"
    )
