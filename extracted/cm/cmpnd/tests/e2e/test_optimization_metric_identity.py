"""E2E test: metric identity tracking through optimization.

Requires a live Rails server and env vars:
  - CMPND_E2E_API_KEY

Run with: python -m pytest tests/e2e/test_optimization_metric_identity.py -v
"""

from __future__ import annotations

import dspy

from cmpnd.identity import compute_metric_hash
from tests.e2e.conftest import flush_and_wait


class SimpleQA(dspy.Module):
    def __init__(self):
        self.predict = dspy.Predict("question -> answer")

    def forward(self, question: str):
        return self.predict(question=question)


def metric_v1(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """Simple exact-match metric."""
    return example.answer == prediction.answer


def metric_v2(example, prediction, trace=None, pred_name=None, pred_trace=None):
    """Case-insensitive match metric."""
    return example.answer.strip().lower() == prediction.answer.strip().lower()


TRAINSET = [
    dspy.Example(question="What is 2+2?", answer="4").with_inputs("question"),
    dspy.Example(question="What is the capital of France?", answer="Paris").with_inputs("question"),
    dspy.Example(question="What color is the sky?", answer="Blue").with_inputs("question"),
]


def test_metric_hash_sent_to_server(server_client, trace_capture):
    """Run a real GEPA optimization and verify metric_hash arrives on the server."""
    gepa = dspy.GEPA(
        metric=metric_v1,
        max_metric_calls=10,
        reflection_lm=dspy.settings.lm,
    )

    student = SimpleQA()
    try:
        gepa.compile(student, trainset=TRAINSET)
    except Exception:
        # Optimization may fail with small data — that's OK.
        # We just need it to start and send the initial payload.
        pass

    flush_and_wait(seconds=5)

    # Find the optimization run on the server
    search = server_client.search_optimizations(program_name="SimpleQA")
    runs = search.get("optimization_runs", [])
    assert len(runs) > 0, "No optimization runs found on server"

    latest_run = runs[0]
    opt = server_client.get_optimization(latest_run["run_id"])

    # Verify metric_hash was sent and matches what we'd compute locally
    expected_hash = compute_metric_hash(metric_v1)
    assert opt.get("metric_hash") == expected_hash, (
        f"Server metric_hash={opt.get('metric_hash')}, expected={expected_hash}"
    )
    assert opt.get("metric_name") == "metric_v1"


def test_different_metrics_produce_different_hashes_on_server(server_client, trace_capture):
    """Run two optimizations with different metrics, verify they get different hashes."""
    # First run with metric_v1
    gepa_v1 = dspy.GEPA(
        metric=metric_v1,
        max_metric_calls=10,
        reflection_lm=dspy.settings.lm,
    )
    try:
        gepa_v1.compile(SimpleQA(), trainset=TRAINSET)
    except Exception:
        pass

    flush_and_wait(seconds=3)

    # Second run with metric_v2
    gepa_v2 = dspy.GEPA(
        metric=metric_v2,
        max_metric_calls=10,
        reflection_lm=dspy.settings.lm,
    )
    try:
        gepa_v2.compile(SimpleQA(), trainset=TRAINSET)
    except Exception:
        pass

    flush_and_wait(seconds=5)

    # Find both runs on the server
    search = server_client.search_optimizations(program_name="SimpleQA")
    runs = search.get("optimization_runs", [])
    assert len(runs) >= 2, f"Expected at least 2 runs, got {len(runs)}"

    hashes = [r.get("metric_hash") for r in runs[:2]]
    assert hashes[0] != hashes[1], f"Two runs with different metrics should have different hashes, got {hashes}"
