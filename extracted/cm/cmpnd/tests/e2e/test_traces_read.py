"""End-to-end tests for the programmatic trace reads against a live server.

Drives ``cmpnd.traces`` — the library surface a user reaches through
``import cmpnd`` — against a real backend: run a program, then list and show the
trace it produced. This is the level that catches a library↔API contract
mismatch a mocked transport cannot. Skipped unless CMPND_E2E_API_KEY is set
(see conftest).
"""

from __future__ import annotations

import time

import dspy
import pytest

import cmpnd
from tests.e2e.conftest import CMPND_E2E_API_KEY, E2E_ENDPOINT, flush_and_wait
from tests.e2e.helpers import declaring_program

pytestmark = pytest.mark.e2e


class TestTracesReadE2E:
    def test_list_and_show_round_trip(self, server_client, trace_capture):
        with declaring_program("test_traces_read") as program_id:
            dspy.Predict("question -> answer")(question="Who represents District 4?")
            flush_and_wait()
        trace_id = trace_capture.last_trace_id
        assert trace_id is not None, "no trace captured"

        # Trace headers and spans publish independently. Wait until both are visible
        # before checking the SDK's detail read.
        server_client.get_trace(trace_id)
        detail = cmpnd.traces.show(trace_id, api_key=CMPND_E2E_API_KEY, endpoint=E2E_ENDPOINT)
        assert detail["trace"]["trace_id"] == trace_id
        assert isinstance(detail["spans"], list)
        assert len(detail["spans"]) >= 1

        # Collection publication is asynchronous. Allow its 30-second idle
        # cooldown plus processing time, polling the same trace rather than
        # rerunning the program and restarting the freshness window.
        deadline = time.monotonic() + 90
        while True:
            page = cmpnd.traces.list(program=program_id, limit=50, api_key=CMPND_E2E_API_KEY, endpoint=E2E_ENDPOINT)
            listed_ids = [t["trace_id"] for t in page["traces"]]
            if trace_id in listed_ids:
                break
            remaining = deadline - time.monotonic()
            assert remaining > 0, (
                f"Trace {trace_id} is readable in detail but absent from its program's collection after 90s; "
                f"program={program_id}, last listed trace IDs={listed_ids}"
            )
            time.sleep(min(2, remaining))

    def test_show_missing_trace_raises(self):
        with pytest.raises(cmpnd.ApiError):
            cmpnd.traces.show("00000000-0000-0000-0000-000000000000", api_key=CMPND_E2E_API_KEY, endpoint=E2E_ENDPOINT)
