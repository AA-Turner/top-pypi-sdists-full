"""The size report's own instrument: its byte and copy counts mean what they say."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from dspy.utils.callback import BaseCallback

from tests.load import rlm_size_report as report

needs_rlm_hooks = pytest.mark.skipif(
    not hasattr(BaseCallback, "on_interpreter_execute_start"),
    reason="needs DSPy>=3.3.1 (RLM with a caller-owned CodeInterpreter)",
)


def test_turn_markers_are_unique_to_their_turn():
    outputs = {t: report.interpreter_output(t, 2_000) for t in range(1, 40)}
    for t, out in outputs.items():
        assert out.count(report.turn_marker(t)) == 1
        for other, other_out in outputs.items():
            if other != t:
                assert report.turn_marker(t) not in other_out


def test_the_tally_counts_bytes_and_copies_per_span_type():
    one, two = report.interpreter_output(1, 500), report.interpreter_output(2, 500)
    wire = [
        {"span_type": "interpreter_execute", "outputs": {"stdout": one}},
        {"span_type": "interpreter_execute", "outputs": {"stdout": two}},
        {"span_type": "adapter_format", "outputs": {"result": [{"content": one + two}]}},
        {"span_type": "lm_call", "inputs": {"messages": {"_same_as": {"span_id": "x"}}}},
    ]
    got = report.size_report(wire, turns=2)
    assert got.total_bytes == sum(len(json.dumps(s)) for s in wire)
    assert {k: (v.spans, v.copies) for k, v in got.by_type.items()} == {
        "interpreter_execute": (2, 2),
        "adapter_format": (1, 2),
        "lm_call": (1, 0),
    }
    assert got.copies_per_turn == 2.0


@needs_rlm_hooks
@pytest.mark.parametrize("adapter", sorted(report.ADAPTERS))
def test_a_real_run_stores_each_turns_output_on_its_own_span_and_not_on_the_lm_call(adapter):
    turns = 4
    wire = report.run_rlm(turns, 2_000, adapter)
    got = report.size_report(wire, turns)
    assert got.by_type["interpreter_execute"].copies == turns
    assert got.by_type["lm_call"].copies == 0
    assert got.by_type["adapter_format"].spans == turns + 1, "one format span per adapter call"


@needs_rlm_hooks
def test_the_report_measures_an_earlier_revision():
    script = Path(report.__file__)
    out = subprocess.run(
        [sys.executable, str(script), "--turns", "2", "--output-size", "500", "--at", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert out.startswith("=== ")
    assert "cmpnd-size-report-" in out, "the child must import the extracted cmpnd, not the working tree's"
    assert "2 turns:" in out
