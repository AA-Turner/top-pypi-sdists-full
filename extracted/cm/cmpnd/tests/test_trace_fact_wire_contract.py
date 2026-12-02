"""SDK serializers emit the same fixture that the real ingest API persists."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from cmpnd import labels as trace_labels
from cmpnd.trace_lifecycle import TraceDraft
from cmpnd_ingest.bodies import completed_trace_body, metadata_fact_json, trace_finalize_body, trace_start_body
from cmpnd_ingest.trace_facts import LabelsChange, MetadataFact

FIXTURE = Path(__file__).resolve().parents[2] / "docs/schemas/trace-fact-producer-fixture.json"
START = datetime(2020, 1, 2, tzinfo=timezone.utc)


@pytest.fixture
def fixture_releases(monkeypatch: pytest.MonkeyPatch) -> None:
    """The DSPy and SDK releases the fixture's labels name."""
    monkeypatch.setattr(trace_labels, "dspy_version", lambda: "3.0.4")
    monkeypatch.setattr(trace_labels, "sdk_version", lambda: "0.80.0")


def _without_trace_id(body: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in body.items() if key != "trace_id"}


@pytest.mark.usefixtures("fixture_releases")
def test_trace_serializers_match_shared_ingest_fixture() -> None:
    """The SDK sends the labels_ cases: labels on the start's fact, then a labels delta.

    The labels are all the SDK sends of the trace's metadata, tags, projects and
    class. Serve's persistence test sends the same bodies.
    """
    fixture: dict[str, dict[str, Any]] = json.loads(FIXTURE.read_text())
    prefix = "labels_"
    trace = TraceDraft(
        trace_id=UUID(fixture[prefix + "full"]["trace_id"]),
        module_class="Answer",
        signature_input_fields=["question"],
        signature_output_fields=["answer"],
        metadata={"keep": "first"},
        project_tags=["reports"],
        program_id="p_0123456789Ab",
        # A list goes out in the order given; ingest sorts it.
        labels={"remove": "old", "env": "prod", "teams": ("search", "ranking")},
        optimization_phase="rollout",
        root_span_type="module",
    ).start(at=START)
    # The start and finalize routes name the trace in their path, and the fixture holds
    # their bodies without the id the exporter repeats in them.
    start = _without_trace_id(trace_start_body(trace.start_record()))
    # A later change goes out as one delta. A label set over a metadata key moves it.
    trace.change_labels(set={"keep": "last", "env": "staging"}, remove=["remove", "teams"])
    completed = trace.end(at=START + timedelta(seconds=7))
    full = completed_trace_body(completed)

    # Map random identities once. Comparing every body with the same mapping
    # still catches reminting or losing a previously sealed fact on finalize.
    identities = {
        fixture[prefix + "start"]["started_fact"]["fact_id"]: start["started_fact"]["fact_id"],
        fixture[prefix + "full"]["completion_fact"]["fact_id"]: full["completion_fact"]["fact_id"],
    }
    for expected, actual in zip(fixture[prefix + "full"]["metadata_facts"], full["metadata_facts"], strict=True):
        identities[expected["fact_id"]] = actual["fact_id"]
    assert len(set(identities.values())) == len(identities)
    assert all(UUID(value).version == 4 for value in identities.values())

    for kind, actual in (
        ("start", start),
        ("full", full),
        ("finalize", _without_trace_id(trace_finalize_body(completed))),
    ):
        expected_json = json.dumps(fixture[prefix + kind])
        for original, generated in identities.items():
            expected_json = expected_json.replace(original, generated)
        assert actual == json.loads(expected_json), kind


def test_labels_patch_matches_shared_ingest_fixture() -> None:
    """`cmpnd traces update` sends this body to PATCH /api/v1/traces/{id}/labels."""
    fixture = json.loads(FIXTURE.read_text())["labels_patch"]
    fact = MetadataFact(LabelsChange(set_items=(("reviewed", "yes"),)), fact_id=UUID(fixture["fact_id"]))
    assert metadata_fact_json(fact) == fixture
