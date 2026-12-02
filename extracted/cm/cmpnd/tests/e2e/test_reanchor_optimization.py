"""A ReAnchor calibration run through a client is an optimization run on the platform.

The calibration runs in the test process on the deterministic fake LM, which
answers a fixed P(urgent) per ticket. The test then reads the run back through
the API the optimizations pages read: the run, its two candidates and its one
iteration, the traces of the passes before and after calibration, and the
compiled program, which must rebuild the calibrated program.
"""

from __future__ import annotations

import json
import uuid
from typing import Any

import dspy
import pytest

from tests.e2e import fake_lm
from tests.e2e.helpers import platform_client, poll_until

pytestmark = pytest.mark.e2e

experimental = pytest.importorskip("dspy.experimental")
if not hasattr(experimental, "ReAnchor"):
    pytest.skip("this DSPy has no ReAnchor", allow_module_level=True)


class Triage(dspy.Signature):
    """Decide whether a ticket is urgent."""

    ticket: str = dspy.InputField()
    urgent: experimental.Noul = dspy.OutputField(desc="True when the ticket is urgent.")


# The model rates many non-urgent tickets 0.9, so ReAnchor raises the threshold above 0.9.
ROWS = [
    (0.95, True),
    (0.95, True),
    (0.9, False),
    (0.9, False),
    (0.2, False),
    (0.3, False),
    (0.95, True),
    (0.9, False),
    (0.9, False),
    (0.2, False),
    (0.9, False),
    (0.9, False),
]
VAL_ROWS = [(0.9, False), (0.95, True), (0.2, False)]


def _metric(example: Any, prediction: Any, trace: Any = None) -> float:
    return float(bool(prediction.urgent) == example.urgent)


@pytest.fixture
def tickets():
    """Tickets unique to this run, and a fake LM that answers each one's probability."""
    run = uuid.uuid4().hex[:8]
    probabilities: dict[str, float] = {}

    def examples(rows: list[tuple[float, bool]], split: str) -> list[dspy.Example]:
        made = []
        for i, (p, label) in enumerate(rows):
            ticket = f"reanchor {run} {split} ticket {i}"
            probabilities[ticket] = p
            made.append(dspy.Example(ticket=ticket, urgent=label).with_inputs("ticket"))
        return made

    trainset, valset = examples(ROWS, "train"), examples(VAL_ROWS, "val")

    def respond(messages: list[dict[str, Any]], fields: list[str]) -> dict[str, str]:
        ticket = fake_lm.input_value(messages[-1].get("content", ""), "ticket")
        return {field: json.dumps({"noul": probabilities.get(ticket or "", 0.5)}) for field in fields}

    fake_lm.register(respond)
    try:
        yield trainset, valset, run
    finally:
        fake_lm.register()


def test_reanchor_run_reads_back_through_the_api(server_client, tickets):
    import cmpnd

    trainset, valset, run = tickets
    # A cached LM, as ReAnchor requires: each candidate setting reruns the trainset.
    lm = dspy.LM(fake_lm.FAKE_MODEL, api_key="stub", api_base="http://fake.invalid", max_tokens=300, cache=True)
    program = cmpnd.Program(f"reanchor-e2e-{run}", module=dspy.Predict(Triage), lm=lm)
    optimizer = experimental.ReAnchor(metric=_metric, num_threads=2)

    with platform_client() as client:
        calibrated = client.optimize_program(program, optimizer, trainset=trainset, valset=valset)

    run_id = calibrated.module._optimization_run_id
    assert run_id.startswith("op_"), run_id
    threshold = calibrated.module.fields["urgent"]["threshold"]
    assert threshold > 0.9

    def _completed():
        detail = server_client.get_optimization(run_id)
        return detail if detail.get("status") == "completed" else None

    detail = poll_until(_completed, timeout=60.0, interval=3.0)
    assert detail, f"run {run_id} did not complete"
    assert detail["optimizer_type"] == "reanchor"
    assert detail["best_score"] == optimizer.report["val_score"]

    found = server_client.search_optimizations(optimizer_type="reanchor", per_page=100)
    rows = found.get("optimization_runs") or found.get("optimizations") or found.get("data") or []
    assert run_id in {row.get("run_id") or row.get("id") or row.get("optimization_run_id") for row in rows}

    candidates = server_client.get_optimization_candidates(run_id)
    candidates = candidates.get("candidates", candidates) if isinstance(candidates, dict) else candidates
    assert len(candidates) == 2

    iterations = server_client.get_optimization_iterations(run_id)
    iterations = iterations.get("iterations", iterations) if isinstance(iterations, dict) else iterations
    (iteration,) = iterations
    row = optimizer.report["fitted"][0]
    assert iteration["components_label"] == "self.urgent"
    assert iteration["accepted"] is True
    assert iteration["parent_minibatch_score"] == pytest.approx(row["train_score_original"])
    assert iteration["proposal_minibatch_score"] == pytest.approx(row["train_score"])

    # The passes before and after calibration trace under the run, and the
    # calibration search sends none: two passes over each split.
    program_id = detail["program_id"]

    def _run_traces():
        traces = server_client.search_traces(program_id=program_id, page_size=500).get("traces", [])
        mine = [t for t in traces if t.get("optimization_run_id") == run_id]
        return mine if len(mine) >= 2 * (len(trainset) + len(valset)) else None

    traced = poll_until(_run_traces, timeout=60.0, interval=3.0)
    assert traced and len(traced) == 2 * (len(trainset) + len(valset))

    # The download rebuilds the calibrated program from the user's own class.
    resp = server_client._client.get(f"/api/v1/optimizations/{run_id}/compiled-program")
    resp.raise_for_status()
    state = resp.json()["compiled_program"]
    rebuilt = dspy.Predict(Triage)
    rebuilt.load_state(state)
    assert rebuilt.fields == calibrated.module.fields
    with dspy.context(lm=lm):
        for example in trainset + valset:
            expected = calibrated.module(ticket=example.ticket).urgent
            assert bool(rebuilt(ticket=example.ticket).urgent) == bool(expected)
