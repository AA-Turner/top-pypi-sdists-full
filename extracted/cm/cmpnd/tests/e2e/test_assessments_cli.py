"""End-to-end tests for the `cmpnd assessments` CLI against a live server.

The CLI is an API consumer, so these drive the real command handlers through a
real ApiClient against a live backend — the level that catches a contract
mismatch a mocked client cannot (e.g. the program-hash wire format). Skipped
unless CMPND_E2E_API_KEY is set (see conftest).
"""

from __future__ import annotations

import argparse

import dspy
import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import assessments
from tests.e2e.conftest import CMPND_E2E_API_KEY, E2E_ENDPOINT, flush_and_wait
from tests.e2e.helpers import cli_args, declaring_program, retry_while_trace_arrives

pytestmark = pytest.mark.e2e


def _ns(**kw: object) -> argparse.Namespace:
    # Carries the pagination defaults argparse applies in the real CLI; a list
    # handler reads --limit/--offset whether or not a test mentions them.
    return cli_args(**kw)


class TestAssessmentsCliE2E:
    def test_create_list_show_against_live_api(self, server_client, trace_capture):
        # Produce a real trace to assess under a minted program, then read back a span.
        with declaring_program("test_assessments_cli") as program_id:
            dspy.Predict("question -> answer")(question="Who represents District 4?")
            flush_and_wait()
        trace_id = trace_capture.last_trace_id
        assert trace_id is not None, "no trace captured"
        data = server_client.get_trace(trace_id)
        assert data["spans"], "trace has no spans to annotate"
        span_id = data["spans"][0]["span_id"]

        client = api_client.ApiClient(CMPND_E2E_API_KEY, E2E_ENDPOINT)

        # create — a down judgement with one span annotation and one output
        # pointer into the root span's `answer` output.
        created = retry_while_trace_arrives(
            lambda: assessments.handle_create(
                client,
                _ns(
                    trace_id=trace_id,
                    conclusion="down",
                    body="the answer names the office, not the representative",
                    annotations=[
                        ["span", span_id, "this predict returned the wrong field"],
                        ["output", "/answer", "the answer field is the wrong value"],
                    ],
                ),
            )
        )
        assert created["id"].startswith("as_")
        assert created["conclusion"] == "down"
        # The assessment names the trace's program by its id, never by a signature hash.
        assert created["program_id"] == program_id
        assert "program_signature_hash" not in created
        anns = {(a["kind"], a["ref"]): a for a in created["annotations"]}
        assert ("span", span_id) in anns
        assert ("output", "/answer") in anns

        # list by program (its id) finds the assessment we just created.
        listed = assessments.handle_list(client, _ns(program=program_id, trace_id=None))
        assert created["id"] in [a["id"] for a in listed["assessments"]]

        # list by trace finds it too, without needing the program hash.
        by_trace = assessments.handle_list(client, _ns(program=None, trace_id=trace_id))
        assert created["id"] in [a["id"] for a in by_trace["assessments"]]

        # show round-trips the body and the annotation note.
        shown = assessments.handle_show(client, _ns(id=created["id"]))
        assert shown["id"] == created["id"]
        assert shown["annotations"][0]["note"] == "this predict returned the wrong field"

        # delete removes it: the verb reports the id, and it leaves both lists.
        deleted = assessments.handle_delete(client, _ns(id=created["id"]))
        assert deleted == {"deleted": created["id"]}
        after = assessments.handle_list(client, _ns(program=None, trace_id=trace_id))
        assert created["id"] not in [a["id"] for a in after["assessments"]]

        # deleting it again is a 404 the CLI surfaces as an error.
        with pytest.raises(api_client.CliError):
            assessments.handle_delete(client, _ns(id=created["id"]))
