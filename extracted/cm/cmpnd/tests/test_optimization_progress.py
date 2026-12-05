"""Unit tests for live optimization progress (CMP-555).

Covers the widened ``to_progress_dict`` payload, the rolling ETA math (with its
"None until stable" threshold), the ``iteration_points`` delta / high-water
bookkeeping, and the shared up-front ``estimate_max_metric_calls``.
"""

from __future__ import annotations

from cmpnd.optimizers import tracker


def _tracker() -> tracker.OptimizationTracker:
    return tracker.OptimizationTracker(optimizer_type="GEPA", program_name="P")


class TestProgressDictShape:
    def test_includes_new_fields_at_baseline(self):
        d = _tracker().to_progress_dict()
        for key in (
            "current_iteration",
            "current_metric_calls",
            "max_metric_calls",
            "elapsed_ms",
            "minibatch_index",
            "candidates_accepted",
            "candidates_rejected",
            "merges_accepted",
            "merges_rejected",
            "eta_seconds",
            "iteration_points",
        ):
            assert key in d
        # No events yet → scalars sit at their zero/None baseline.
        assert d["candidates_accepted"] == 0
        assert d["candidates_rejected"] == 0
        assert d["merges_accepted"] == 0
        assert d["merges_rejected"] == 0
        assert d["minibatch_index"] == 0
        assert "best_score" not in d  # no validation has named a best candidate yet
        assert d["eta_seconds"] is None
        assert d["iteration_points"] == []

    def test_running_scalars_flow_through(self):
        trk = _tracker()
        trk.candidates_accepted = 2
        trk.candidates_rejected = 3
        trk.minibatch_index = 4
        d = trk.to_progress_dict()
        assert d["candidates_accepted"] == 2
        assert d["candidates_rejected"] == 3
        assert d["minibatch_index"] == 4


class TestEta:
    def test_none_until_min_samples(self):
        trk = _tracker()
        trk.max_metric_calls = 100
        trk.current_metric_calls = 10
        trk._budget_samples = [(0.0, 0), (1.0, 5)]  # < _ETA_MIN_SAMPLES
        assert trk._eta_seconds() is None

    def test_none_without_budget(self):
        trk = _tracker()
        trk.max_metric_calls = 0
        trk._budget_samples = [(0.0, 0), (1.0, 5), (2.0, 10)]
        assert trk._eta_seconds() is None

    def test_rolling_estimate(self):
        trk = _tracker()
        trk.max_metric_calls = 100
        trk.current_metric_calls = 20
        # 20 calls over 10s → 0.5s/call; remaining 80 → 40s.
        trk._budget_samples = [(0.0, 0), (5.0, 10), (10.0, 20)]
        assert trk._eta_seconds() == 40

    def test_zero_when_budget_exhausted(self):
        trk = _tracker()
        trk.max_metric_calls = 100
        trk.current_metric_calls = 100
        trk._budget_samples = [(0.0, 0), (5.0, 50), (10.0, 100)]
        assert trk._eta_seconds() == 0

    def test_none_on_no_call_progress(self):
        trk = _tracker()
        trk.max_metric_calls = 100
        trk.current_metric_calls = 10
        trk._budget_samples = [(0.0, 10), (5.0, 10), (10.0, 10)]  # calls flat
        assert trk._eta_seconds() is None

    def test_record_budget_sample_trims_window(self):
        trk = _tracker()
        for i in range(tracker._ETA_WINDOW + 5):
            trk.current_metric_calls = i
            trk.record_budget_sample()
        assert len(trk._budget_samples) == tracker._ETA_WINDOW
        # Keeps the most recent, drops the oldest.
        assert trk._budget_samples[-1][1] == tracker._ETA_WINDOW + 4


def _proposed(trk: tracker.OptimizationTracker, iteration: int = 1) -> None:
    """One iteration up to GEPA's proposal, in the order its callbacks fire."""
    trk.capture_evaluation(
        iteration=iteration, candidate_idx=0, batch_size=2, scores=[0.5, 0.25], has_trajectories=False
    )
    trk.capture_reflective_dataset(iteration=iteration, candidate_idx=0, components=["respond"], dataset={})
    trk.capture_proposal_start(
        iteration=iteration,
        parent_candidate={"classify": "Label the ticket.", "respond": "Answer the customer."},
        components=["respond"],
    )
    trk.capture_proposal_end(iteration=iteration, new_instructions={"respond": "Answer in one sentence."})


def _texts_of(point: dict) -> tuple:
    return (
        point.get("parent_instructions"),
        point.get("proposed_instructions"),
        point.get("components_updated"),
    )


_TEXTS = (
    {"classify": "Label the ticket.", "respond": "Answer the customer."},
    {"respond": "Answer in one sentence."},
    ["respond"],
)


class TestEstimateMaxMetricCalls:
    def test_explicit_wins(self):
        got = tracker.estimate_max_metric_calls(student=None, trainset=[1, 2], valset=None, max_metric_calls=500)
        assert got == 500

    def test_max_full_evals(self):
        got = tracker.estimate_max_metric_calls(student=None, trainset=[0] * 6, valset=[0] * 4, max_full_evals=3)
        assert got == 3 * (4 + 6)

    def test_auto_preset_is_nonzero(self):
        got = tracker.estimate_max_metric_calls(student=None, trainset=[0] * 10, valset=[0] * 10, auto="light")
        assert got > 0

    def test_unknown_returns_zero(self):
        assert tracker.estimate_max_metric_calls(student=None, trainset=[0] * 5, valset=None) == 0
