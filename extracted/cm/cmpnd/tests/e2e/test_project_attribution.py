"""End-to-end coverage for project attribution on traces.

These tests query the live serve API for a trace's `project` label. A span
carries no labels of its own: serve's trace answer (schema version 2) has no
`project` or `project_tags` on a span. Follows the style
established by
tests/e2e/test_user_attribution.py.

Each test that reconfigures the SDK restores the session default in a finally
block so subsequent tests in the same pytest invocation are not affected.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

import dspy
import pytest

import cmpnd
from cmpnd.exporter import ensure_exporter_started, shutdown_exporter
from tests.e2e.conftest import (
    CMPND_E2E_API_KEY,
    E2E_ENDPOINT,
    flush_and_wait,
)
from tests.e2e.helpers import poll_until

pytestmark = pytest.mark.e2e


class _QA(dspy.Signature):
    """Answer a simple factual question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def _run_predict(question: str = "What is the capital of France?") -> None:
    """Run a minimal DSPy program that produces one trace with one predict span."""
    dspy.Predict(_QA)(question=question)


def _restore_session_config() -> None:
    """Restore the standard e2e session config after a test reconfigures the SDK.

    Mirrors conftest.py:configure_cmpnd_and_dspy so that tests run after a
    per-test reconfigure() call see the expected state.
    """
    shutdown_exporter()
    cmpnd.configure(
        api_key=CMPND_E2E_API_KEY or "",
        endpoint=E2E_ENDPOINT,
        project="e2e-tests",
        flush_interval_seconds=1,
    )
    ensure_exporter_started()


def _trace_projects(trace: dict[str, Any]) -> list[str]:
    """The projects a trace answer's ``project`` label names, in order."""
    value = (trace.get("labels") or {}).get("project")
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def _wait_for_projected_trace(
    server_client,
    trace_id: str,
    ready: Callable[[dict[str, Any], list[dict[str, Any]]], bool],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Wait for the asserted project fields to reach the selected summary."""
    last_response: dict[str, Any] = {}

    def _fetch() -> dict[str, Any] | None:
        nonlocal last_response
        response = server_client._client.get(f"/api/v1/traces/{trace_id}")
        if response.status_code == 404:
            return None
        response.raise_for_status()
        last_response = response.json()
        trace = last_response.get("trace") or last_response
        spans = last_response.get("spans", [])
        return last_response if ready(trace, spans) else None

    response = poll_until(_fetch, timeout=60.0, interval=2.0) or last_response
    return response.get("trace") or response, response.get("spans", [])


def test_project_stamped_on_trace(server_client, trace_capture):
    """A configured project is the trace's project label, and no span repeats it."""
    project = f"e2e-project-{uuid.uuid4().hex[:8]}"
    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project=project,
            flush_interval_seconds=1,
        )
        ensure_exporter_started()
        trace_capture.reset()
        _run_predict()
        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id, "exporter did not record a trace_id"

        trace, spans = _wait_for_projected_trace(
            server_client,
            trace_id,
            lambda trace, spans: _trace_projects(trace) == [project] and bool(spans),
        )

        assert _trace_projects(trace) == [project], f"trace project mismatch: {trace.get('labels')!r}"
        assert spans, "trace has no spans"
        for span in spans:
            assert "project" not in span and "project_tags" not in span, (
                f"span {span.get('span_id')} carries labels: {span!r}"
            )
    finally:
        _restore_session_config()


def test_project_null_when_unset(server_client, trace_capture):
    """Without configure(project=...), the trace has no project label."""
    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            # project intentionally omitted
            flush_interval_seconds=1,
        )
        ensure_exporter_started()
        trace_capture.reset()
        _run_predict()
        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id, "exporter did not record a trace_id"

        response = server_client.get_trace(trace_id)
        trace = response.get("trace") or response
        spans = response.get("spans", [])

        assert _trace_projects(trace) == [], f"trace should have no project, got {trace.get('labels')!r}"
        for span in spans:
            assert "project" not in span, f"span {span.get('span_id')} carries a project: {span!r}"
    finally:
        _restore_session_config()


def test_project_tags_array_round_trips(server_client, trace_capture):
    """Multiple project tags round-trip through the SDK and serve API."""
    tag_a = f"e2e-tag-a-{uuid.uuid4().hex[:8]}"
    tag_b = f"e2e-tag-b-{uuid.uuid4().hex[:8]}"
    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project_tags=[tag_a, tag_b],
            flush_interval_seconds=1,
        )
        ensure_exporter_started()
        trace_capture.reset()
        _run_predict()
        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id, "exporter did not record a trace_id"

        trace, spans = _wait_for_projected_trace(
            server_client,
            trace_id,
            lambda trace, spans: _trace_projects(trace) == [tag_a, tag_b] and bool(spans),
        )

        # The trace's project label carries both tags, in order.
        assert _trace_projects(trace) == [tag_a, tag_b], f"trace project label mismatch: {trace.get('labels')!r}"
        # The label lives on the trace; no span repeats it.
        assert spans, "trace has no spans"
        for span in spans:
            assert "project_tags" not in span, f"span {span.get('span_id')} carries project_tags: {span!r}"
    finally:
        _restore_session_config()


def test_project_tags_empty_when_unset(server_client, trace_capture):
    """Without project_tags, the trace lands with no project label."""
    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            # project_tags intentionally omitted
            flush_interval_seconds=1,
        )
        ensure_exporter_started()
        trace_capture.reset()
        _run_predict()
        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id, "exporter did not record a trace_id"

        response = server_client.get_trace(trace_id)
        trace = response.get("trace") or response

        assert _trace_projects(trace) == [], f"trace should have no project, got {trace.get('labels')!r}"
    finally:
        _restore_session_config()


def test_project_unicode_and_spaces(server_client, trace_capture):
    """Unicode and spaces in project names round-trip correctly through the full pipeline."""
    project = f"Test Run \u2728 {uuid.uuid4().hex[:4]}"
    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project=project,
            flush_interval_seconds=1,
        )
        ensure_exporter_started()
        trace_capture.reset()
        _run_predict()
        flush_and_wait()

        trace_id = trace_capture.last_trace_id
        assert trace_id, "exporter did not record a trace_id"

        trace, _ = _wait_for_projected_trace(
            server_client,
            trace_id,
            lambda trace, _spans: _trace_projects(trace) == [project],
        )

        assert _trace_projects(trace) == [project], f"unicode project round-trip failed: {trace.get('labels')!r}"
    finally:
        _restore_session_config()
