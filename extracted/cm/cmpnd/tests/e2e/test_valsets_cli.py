"""End-to-end tests for the `cmpnd valsets` CLI against a live server.

Drives the real command handlers through a real ApiClient against a live
backend — the level that catches a CLI↔API contract mismatch a mocked client
cannot. Skipped unless CMPND_E2E_API_KEY is set (see conftest).
"""

from __future__ import annotations

import argparse
import uuid

import dspy
import pytest

from cmpnd.cli import api_client
from cmpnd.cli.commands import assessments, valsets
from tests.e2e.conftest import CMPND_E2E_API_KEY, E2E_ENDPOINT, flush_and_wait
from tests.e2e.helpers import (
    cli_args,
    declaring_program,
    named_program,
    platform_client,
    retry_while_trace_arrives,
)

pytestmark = pytest.mark.e2e


def _ns(**kw: object) -> argparse.Namespace:
    # Carries the pagination defaults argparse applies in the real CLI; a list
    # handler reads --limit/--offset whether or not a test mentions them.
    return cli_args(**kw)


def _program_and_trace(server_client, trace_capture) -> tuple[str, str, str, str]:
    """Deploy and run a program under a fresh name.

    Returns (program name, program_id, trace_id, first span id).

    A valset takes its field shape from a signature its program carries, and a
    minted program carries one once a deployment names it, so the program is
    deployed as well as run.
    """
    program = named_program("test_valsets_cli", dspy.Predict("question -> answer"))
    with declaring_program("test_valsets_cli", name=program.name) as program_id:
        # The deployment and the traces name the same program.
        platform_client().deploy_program(program, timeout=120)
        dspy.Predict("question -> answer")(question="Who represents District 4?")
        flush_and_wait()
    trace_id = trace_capture.last_trace_id
    assert trace_id is not None, "no trace captured"
    data = server_client.get_trace(trace_id)
    return program.name, program_id, trace_id, data["spans"][0]["span_id"]


class TestValsetsCliE2E:
    def test_valset_and_entry_lifecycle(self, server_client, trace_capture):
        name, program_id, _trace_id, _span = _program_and_trace(server_client, trace_capture)
        client = api_client.ApiClient(CMPND_E2E_API_KEY, E2E_ENDPOINT)

        # create names the owning program by its name, and derives the field shape from it.
        vs = valsets.handle_create(client, _ns(program=name, name=f"e2e gold {uuid.uuid4().hex[:8]}"))
        assert vs["id"].startswith("vs_")
        assert vs["program_id"] == program_id
        assert "program_signature_hash" not in vs
        assert vs["input_fields"] == ["question"]

        # list by program finds it; show returns the header.
        listed = valsets.handle_list(client, _ns(program=program_id))
        assert vs["id"] in [v["id"] for v in listed["valsets"]]
        assert valsets.handle_show(client, _ns(id=vs["id"]))["id"] == vs["id"]

        # entries create — a manual entry matching the field shape.
        entry = valsets.handle_entries_create(
            client,
            _ns(
                valset_id=vs["id"],
                inputs='{"question": "Who represents District 4?"}',
                expected_outputs='{"answer": "Rep. Alice Nguyen"}',
                from_assessment=None,
            ),
        )
        assert entry["id"].startswith("ve_")
        assert entry["origin"] == "manual"

        # entries list shows it; entries delete retires it (versioned).
        assert entry["id"] in [e["id"] for e in valsets.handle_entries_list(client, _ns(valset_id=vs["id"]))["entries"]]
        assert valsets.handle_entries_delete(client, _ns(entry_id=entry["id"])) == {"deleted": entry["id"]}
        assert entry["id"] not in [
            e["id"] for e in valsets.handle_entries_list(client, _ns(valset_id=vs["id"]))["entries"]
        ]

    def test_entry_from_assessment(self, server_client, trace_capture):
        _name, program_id, trace_id, span_id = _program_and_trace(server_client, trace_capture)
        client = api_client.ApiClient(CMPND_E2E_API_KEY, E2E_ENDPOINT)

        # An assessment of the trace, then an entry created from it.
        assessment = retry_while_trace_arrives(
            lambda: assessments.handle_create(
                client,
                _ns(
                    trace_id=trace_id,
                    conclusion="down",
                    body="corrected",
                    annotations=[["span", span_id, "wrong field"]],
                ),
            )
        )
        vs = valsets.handle_create(client, _ns(program=program_id, name=f"e2e from-assessment {uuid.uuid4().hex[:8]}"))
        entry = valsets.handle_entries_create(
            client,
            _ns(
                valset_id=vs["id"],
                inputs='{"question": "Who represents District 4?"}',
                expected_outputs='{"answer": "Rep. Alice Nguyen"}',
                from_assessment=assessment["id"],
            ),
        )
        assert entry["origin"] == "assessment"
        assert entry["source_assessment_id"] == assessment["id"]
