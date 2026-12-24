"""End-to-end coverage for per-user attribution on traces and programs."""

from __future__ import annotations

import os
import uuid

import dspy
import pytest

import cmpnd
from cmpnd_ingest.endpoints import Endpoints
from tests.e2e.conftest import CMPND_E2E_API_KEY, E2E_ENDPOINT, flush_and_wait

pytestmark = pytest.mark.e2e


class _QA(dspy.Signature):
    """Answer a simple factual question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def _run_minimal_program() -> None:
    """Run a fixed-signature program — fine for trace-level assertions where
    re-sighting an existing program is OK."""
    dspy.Predict(_QA)(question="What is the capital of France?")


def test_trace_user_id_matches_api_key_owner(server_client, trace_capture, current_user_id):
    """Trace written via an attributed api key carries the user_id of that key's owner."""
    if current_user_id is None:
        pytest.skip("test api key has no user attribution; recreate it via the web UI")

    trace_capture.reset()
    _run_minimal_program()
    flush_and_wait()

    assert trace_capture.last_trace_id is not None

    # Serve folds a trace's attribution into its header after the trace is readable,
    # so the first read can show the trace without its user_id.
    def ready(detail: dict) -> bool:
        return (detail.get("trace") or detail).get("user_id") is not None

    trace_response = server_client.get_trace(trace_capture.last_trace_id, ready=ready)
    trace = trace_response.get("trace") or trace_response
    assert trace.get("user_id") == current_user_id


def test_program_registry_created_by_user(current_user_id):
    """Creating a program records its API-key owner as the program's creator."""
    if current_user_id is None:
        pytest.skip("test api key has no user attribution; recreate it via the web UI")

    # The create route, with the configured key.
    config = cmpnd.configuration.require_config()
    client = cmpnd._http.ApiClient(config.api_key, config.endpoint)
    created = client.post("/api/v1/programs", json={"name": f"test_user_attribution-{uuid.uuid4().hex[:8]}"})
    assert created["id"].startswith("p_"), f"expected a program id, got {created!r}"
    assert created.get("created_by_user_id") == current_user_id, (
        f"expected program.created_by_user_id == {current_user_id}, "
        f"got {created.get('created_by_user_id')}; "
        "program creation must preserve the API-key owner's attribution."
    )


@pytest.mark.skipif(
    not os.getenv("CMPND_E2E_LEGACY_API_KEY"),
    reason="CMPND_E2E_LEGACY_API_KEY not set; skipping legacy negative case",
)
def test_legacy_api_key_produces_null_user_id(trace_capture):
    """Traces written with a legacy (unattributed) api key must have user_id == None.

    Requires CMPND_E2E_LEGACY_API_KEY to be set to a real api key that has
    NO user_id (e.g. a system-generated key or a pre-migration legacy key).

    Reconfigures the SDK globally to use the legacy key for the duration of
    this test, then ALWAYS restores the default e2e config in the finally
    block — otherwise any test that runs afterward in the same pytest
    invocation would emit traces under the wrong key/project and fail for
    unrelated reasons.
    """
    import cmpnd
    from cmpnd.exporter import shutdown_exporter

    legacy_key = os.environ["CMPND_E2E_LEGACY_API_KEY"]
    endpoint = os.getenv("CMPND_E2E_ENDPOINT", E2E_ENDPOINT)

    try:
        shutdown_exporter()
        cmpnd.configure(
            api_key=legacy_key,
            endpoint=endpoint,
            project="e2e-tests-legacy",
            flush_interval_seconds=1,
        )

        trace_capture.reset()
        _run_minimal_program()
        flush_and_wait()
        assert trace_capture.last_trace_id is not None

        import httpx

        r = httpx.get(
            Endpoints(endpoint, legacy_key).url("GET", f"/api/v1/traces/{trace_capture.last_trace_id}"),
            headers={"X-API-Key": legacy_key},
        )
        r.raise_for_status()
        body = r.json()
        trace = body.get("trace") or body
        # Strict: user_id must be absent or JSON null. Empty strings or the
        # literal string "null" would indicate a serialization bug we want
        # this test to catch, not paper over.
        assert "user_id" not in trace or trace["user_id"] is None, (
            f"expected trace.user_id to be absent or null for legacy api key, got {trace.get('user_id')!r}"
        )
    finally:
        # Restore the default e2e config so subsequent tests in this pytest
        # invocation use the attributed key/project, not the legacy one.
        # Mirrors conftest.py:configure_cmpnd_and_dspy.
        shutdown_exporter()
        cmpnd.configure(
            api_key=CMPND_E2E_API_KEY or "",
            endpoint=E2E_ENDPOINT,
            project="e2e-tests",
            flush_interval_seconds=1,
        )
