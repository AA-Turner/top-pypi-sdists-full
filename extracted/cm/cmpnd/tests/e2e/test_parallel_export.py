"""Parallel export dispatch e2e tests.

Verify that the parallel fan-out in BatchExporter._flush_batch() delivers
data correctly to the live server. These tests exercise real HTTP calls
across multiple endpoint types in a single flush cycle.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import dspy
import pytest

from cmpnd.exporter import get_exporter
from tests.e2e.conftest import ServerClient, flush_and_wait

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


# ---------------------------------------------------------------------------
# 1. Trace + spans integrity through parallel dispatch
# ---------------------------------------------------------------------------


class TestParallelExportTraceIntegrity:
    """Verify traces and spans arrive intact after parallel dispatch."""

    def test_trace_with_spans_arrives_intact(self, server_client: ServerClient, trace_capture):
        """A standard DSPy call should produce a complete trace with all spans."""
        predict = dspy.Predict("question -> answer")
        predict(question="What is the speed of light?")

        trace, spans = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: (
                (data["trace"].get("labels") or {}).get("dspy.module_class") is not None
                and data["trace"]["status"] in ("ok", "error")
                and len(data["spans"]) >= 1
                and all(span["span_type"] is not None and span["name"] is not None for span in data["spans"])
            ),
        )

        assert trace["labels"]["dspy.module_class"] is not None
        assert trace["status"] in ("ok", "error")
        assert len(spans) >= 1, "Expected at least one span"

        # Verify span types are valid
        for span in spans:
            assert span["span_type"] is not None
            assert span["name"] is not None

    def test_token_counts_populated(self, server_client: ServerClient, trace_capture):
        """Token counts should survive parallel serialization."""
        predict = dspy.Predict("topic -> explanation")
        predict(topic="Gravity")

        trace, spans = _fetch_trace(
            server_client,
            trace_capture,
            lambda data: (
                (data["trace"].get("total_tokens") or 0) > 0
                and (data["trace"].get("prompt_tokens") or 0) > 0
                and (data["trace"].get("completion_tokens") or 0) > 0
            ),
        )

        assert trace["total_tokens"] > 0
        assert trace["prompt_tokens"] > 0
        assert trace["completion_tokens"] > 0

    def test_no_data_loss_after_parallel_flush(self, server_client: ServerClient, trace_capture):
        """Exporter stats should show zero drops/errors for a clean call."""
        predict = dspy.Predict("animal -> habitat")
        predict(animal="Penguin")

        flush_and_wait()

        exporter = get_exporter()
        if exporter:
            assert exporter._error_count == 0, f"Exporter had {exporter._error_count} errors after clean call"


# ---------------------------------------------------------------------------
# 2. Mixed workload in one flush window
# ---------------------------------------------------------------------------


class TestParallelExportMixedWorkload:
    """Verify multiple export types dispatched in parallel all land on server."""

    def test_multiple_traces_in_quick_succession(self, server_client: ServerClient, trace_capture):
        """Multiple DSPy calls before flush should all arrive via parallel dispatch."""
        predict = dspy.Predict("fruit -> color")

        predict(fruit="Banana")
        predict(fruit="Strawberry")
        predict(fruit="Blueberry")

        flush_and_wait()

        assert len(trace_capture.trace_ids) >= 3, f"Expected at least 3 traces, got {len(trace_capture.trace_ids)}"

        # Verify all traces are retrievable from the server
        for trace_id in trace_capture.trace_ids[-3:]:
            data = server_client.get_trace(
                trace_id,
                ready=lambda detail: detail["trace"]["status"] in ("ok", "error") and len(detail["spans"]) >= 1,
            )
            assert data["trace"]["status"] in ("ok", "error")
            assert len(data["spans"]) >= 1
