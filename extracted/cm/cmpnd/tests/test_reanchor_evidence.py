"""The SDK bins a ReAnchor output's calls as serve's report builder does.

`docs/schemas/reanchor-decision-evidence-fixture.json` holds each case's calls and
the summary both sides must produce. Serve's
`TestStatedEvidenceMatchesTheReportBuilder` checks its builder against the same file.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from cmpnd import _reanchor_evidence

FIXTURE = Path(__file__).resolve().parents[2] / "docs/schemas/reanchor-decision-evidence-fixture.json"
CASES = json.loads(FIXTURE.read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_the_summary_matches_the_shared_fixture(case):
    summary = _reanchor_evidence.summarize(
        case["kind"], case["labels"], case["evidence"], case["start"], case["fitted"]
    )
    assert summary == case["summary"]


def test_a_score_level_takes_its_first_string_value_or_its_repr():
    labels = [_reanchor_evidence._level_label(d) for d in ["poor", {"n": 3, "what": "Fair"}, ["Good", "x"], {"n": 3}]]
    assert labels == ["poor", "Fair", "Good", "{'n': 3}"]


def test_a_score_with_one_level_states_only_its_calls():
    summary = _reanchor_evidence.summarize("score", ["only"], [{"probabilities": {"0": 1.0}}], {}, {})
    assert summary == {"kind": "score", "labels": ["only"], "calls": 1}
