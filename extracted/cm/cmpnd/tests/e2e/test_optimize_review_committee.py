"""Synthetic-but-realistic committee GEPA run — hermetic coverage of the
client-side optimization export path, with no third-party provider.

The live client-side path (cmpnd.auto_instrument + dspy.GEPA over the committee
task with real LMs) runs in tests/real_models/test_optimize_client_committee.py;
per-deploy review data is replayed from a captured fixture by
scripts/seed_review_run.py. Reproducing a real run in the hermetic e2e suite would
need real LMs, so instead this hand-authors an OptimizationTracker with the same
shape a real run emits — several candidates with a seed→best lift, per-iteration
eval detail, proposed instructions, token usage — and lands it (plus a few stamped
traces) through the exporter, exactly as a real run would.

It mirrors the *short* budget-60 run (best 1.0, 3 candidates, ~7 iterations); the
scores/instructions are fabricated (deterministic, no LM call), the run/candidate/
iteration/trace shapes are authentic. Tagged "e2e". Runs in well under a second,
no third-party provider — fits the e2e suite's no-real-provider invariant.
"""

from __future__ import annotations

import dspy
import pytest

from cmpnd import context, identity
from cmpnd.optimizers import tracker
from tests.e2e import committee_task, conftest

pytestmark = pytest.mark.e2e

# Fabricated instructions — the seed and two accepted proposals, as GEPA reflection
# would produce them.
SEED_INSTR = {"self": "Extract the committee."}
INSTR_1 = {
    "self": "Extract the name of the committee that paid for this political fundraising "
    "email. Look for the 'Paid for by' disclaimer."
}
INSTR_2 = {
    "self": "Return ONLY the committee name from the 'Paid for by' disclaimer — drop any "
    "leading 'The', mailing address, or URL."
}


def _subscores(n_correct: int, n_total: int = 20) -> list[float]:
    return [1.0 if i < n_correct else 0.0 for i in range(n_total)]


def _candidate(idx, instr, score, n_correct, parent, discovery, pareto):
    c = tracker.CandidateData(candidate_idx=idx, instructions=instr, parent_idx=parent, discovery_iteration=discovery)
    c.val_aggregate_score = score
    c.val_subscores = _subscores(n_correct)
    c.val_scores_by_id = {f"ex-{i}": s for i, s in enumerate(c.val_subscores)}
    c.is_pareto_member = pareto
    return c


def _iteration(i, cand_idx, minibatch, accepted, parent_instr, proposed_instr, before, after):
    it = tracker.IterationData(iteration=i, candidate_idx=cand_idx)
    it.eval_batch_size = len(minibatch)
    it.eval_scores = minibatch
    it.eval_mean_score = sum(minibatch) / len(minibatch)
    it.accepted = accepted
    it.rejection_reason = None if accepted else "subsample score not better than parent"
    it.components_updated = ["self"] if accepted else []
    it.parent_instructions = parent_instr
    it.proposed_instructions = proposed_instr
    it.subsample_score_before = before
    it.subsample_score_after = after
    it.duration_ms = 2000 + i * 500
    return it


def _build_synthetic_run():
    """A short, rich committee GEPA run: seed 0.40 → best 1.00 over 3 candidates / 7 iters.

    Returns ``(tracker, program, valset)``.
    """
    program = dspy.Predict(committee_task.ExtractCommittee)
    trainset, valset = committee_task.load_examples()  # vendored committee subset: 30 train / 20 val

    trk = tracker.OptimizationTracker(
        optimizer_type="GEPA",
        program_name=program.__class__.__name__,
        config={
            "seed": 0,
            "components": [{"name": "self", "inputs": ["email_body"], "outputs": ["committee"]}],
            "max_metric_calls": 60,
        },
        model_name=committee_task.STUDENT_3B,
        reflection_model_name=committee_task.REFLECTION_MODEL,
    )
    # Origin tag ("e2e") so this run is identifiable as e2e-test data.
    trk.project_tags = ["e2e"]
    trk.metric_name = "committee_feedback_metric"
    trk.metric_hash = identity.compute_metric_hash(committee_task.committee_feedback_metric)
    trk._trainset = list(trainset)
    trk._valset = list(valset)

    # All three sit on the Pareto front, matching a real GEPA run's candidates.
    trk.candidates = [
        _candidate(0, SEED_INSTR, 0.40, 8, parent=None, discovery=0, pareto=True),
        _candidate(1, INSTR_1, 0.75, 15, parent=0, discovery=2, pareto=True),
        _candidate(2, INSTR_2, 1.00, 20, parent=1, discovery=5, pareto=True),
    ]
    trk.iterations = [
        _iteration(0, 0, [1, 0, 0, 1, 0], False, SEED_INSTR, INSTR_1, 0.40, 0.40),
        _iteration(1, 0, [1, 0, 1, 0, 0], False, SEED_INSTR, INSTR_1, 0.40, 0.40),
        _iteration(2, 0, [1, 1, 1, 0, 1], True, SEED_INSTR, INSTR_1, 0.40, 0.80),
        _iteration(3, 1, [1, 1, 0, 1, 1], False, INSTR_1, INSTR_2, 0.80, 0.80),
        _iteration(4, 1, [1, 1, 1, 0, 1], False, INSTR_1, INSTR_2, 0.80, 0.80),
        _iteration(5, 1, [1, 1, 1, 1, 1], True, INSTR_1, INSTR_2, 0.80, 1.00),
        _iteration(6, 2, [1, 1, 1, 1, 1], False, INSTR_2, INSTR_2, 1.00, 1.00),
    ]

    trk.best_candidate_idx = 2
    trk.best_score = 1.00
    trk.total_metric_calls = 60
    trk.max_metric_calls = 60
    trk.current_metric_calls = 60
    trk.pareto_frontier = [0, 1, 2]
    trk.untraced_lm_usage = {committee_task.REFLECTION_MODEL: {"prompt_tokens": 10240, "completion_tokens": 2555}}
    return trk, program, valset


class TestOptimizeReviewCommitteeSynthetic:
    def test_synthetic_committee_run_lands_with_lift(self, server_client, trace_capture):
        trk, program, valset = _build_synthetic_run()

        trk.start()  # server assigns the run id
        assert trk.optimization_run_id, "expected the backend to assign an optimization run id"

        # Stamp a few committee traces with the run id (student = the session fake LM),
        # so the run has associated traces like the real one.
        context.set_current_optimization_run_id(trk.optimization_run_id)
        try:
            for ex in valset[:5]:
                try:
                    program(email_body=ex.email_body)
                except Exception:
                    pass
        finally:
            context.set_current_optimization_run_id(None)

        trk.finalize()  # exports the full run (iterations + candidates + datasets)
        conftest.flush_and_wait(seconds=5)

        detail = server_client.get_optimization(str(trk.optimization_run_id))
        assert detail.get("status") == "completed"
        assert detail.get("optimizer_type") == "GEPA"
        assert detail.get("metric_name") == "committee_feedback_metric"
        assert detail.get("model_name") == committee_task.STUDENT_3B
        assert detail.get("total_candidates") == 3
        assert detail.get("total_iterations") == 7
        # The whole point: a real seed→best lift landed, not a flat/degenerate run.
        assert detail.get("best_score") == pytest.approx(1.0)
        seed_score = trk.candidates[0].val_aggregate_score
        assert detail.get("best_score") > seed_score
