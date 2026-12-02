"""Candidate lineage capture and emission.

serve reconstructs a run's candidate tree — generation, mutation type, the
parent chain shown on the lineage tab — purely from what the SDK posts per
candidate. It mints the `ca_…` candidate ids itself, so the only lineage the
SDK can express is by index into its own candidate list. These tests pin that:
the full parent list survives extraction (a GEPA merge has two parents, and
collapsing to the first loses the merge), and it reaches the wire payload.
"""

from unittest import mock

from cmpnd.optimizers.gepa_callback import CmpndGEPACallback
from cmpnd.optimizers.tracker import CandidateData, OptimizationTracker


def _tracker() -> OptimizationTracker:
    return OptimizationTracker(optimizer_type="gepa", program_name="P")


class _FakeState:
    def __init__(self, **kw):
        self.program_candidates = kw.get("program_candidates", [])
        self.parent_program_for_candidate = kw.get("parent_program_for_candidate", [])
        self.prog_candidate_objective_scores = kw.get("prog_candidate_objective_scores", [])
        self.prog_candidate_val_subscores = kw.get("prog_candidate_val_subscores", [])
        self.num_metric_calls_by_discovery = kw.get("num_metric_calls_by_discovery", [])
        self.program_at_pareto_front_valset = kw.get("program_at_pareto_front_valset", {})


class TestCandidateDataLineage:
    def test_parent_idx_populates_parent_indices(self):
        """The single-parent constructor form still yields a parent list."""
        c = CandidateData(candidate_idx=1, instructions={}, parent_idx=0)
        assert c.parent_indices == [0]
        assert c.to_api_dict()["parent_indices"] == [0]

    def test_parent_indices_populates_parent_idx(self):
        """The multi-parent form keeps parent_idx as its first parent."""
        c = CandidateData(candidate_idx=3, instructions={}, parent_indices=[1, 2])
        assert c.parent_idx == 1
        assert c.to_api_dict()["parent_indices"] == [1, 2]

    def test_seed_has_no_parents(self):
        c = CandidateData(candidate_idx=0, instructions={})
        assert c.parent_idx is None
        assert c.to_api_dict()["parent_indices"] == []

    def test_none_parents_are_dropped(self):
        """GEPA pads parent lists with None; those are not real edges."""
        c = CandidateData(candidate_idx=2, instructions={}, parent_indices=[None, 1])  # pyright: ignore[reportArgumentType]
        assert c.parent_indices == [1]
        assert c.parent_idx == 1


class TestStateExtractionLineage:
    """gepa_callback._extract_candidates_from_state — the on_optimization_end path."""

    def test_merge_keeps_both_parents(self):
        tracker = _tracker()
        cb = CmpndGEPACallback(tracker)
        state = _FakeState(
            program_candidates=[{"m": "seed"}, {"m": "a"}, {"m": "b"}, {"m": "merged"}],
            parent_program_for_candidate=[[None], [0], [0], [1, 2]],
            prog_candidate_objective_scores=[{"acc": 0.4}, {"acc": 0.5}, {"acc": 0.6}, {"acc": 0.8}],
        )
        with mock.patch.object(tracker, "finalize", autospec=True):
            cb.on_optimization_end({"final_state": state})

        assert [c.parent_indices for c in tracker.candidates] == [[], [0], [0], [1, 2]]
        assert [c.parent_idx for c in tracker.candidates] == [None, 0, 0, 1]

    def test_scalar_parent_form(self):
        """A bare int (or None) per candidate reads as a one-parent (or no-parent) list."""
        tracker = _tracker()
        cb = CmpndGEPACallback(tracker)
        state = _FakeState(
            program_candidates=[{"m": "seed"}, {"m": "a"}],
            parent_program_for_candidate=[None, 0],
        )
        with mock.patch.object(tracker, "finalize", autospec=True):
            cb.on_optimization_end({"final_state": state})

        assert [c.parent_indices for c in tracker.candidates] == [[], [0]]

    def test_no_lineage_available_is_a_flat_seed_set(self):
        """A state with no parent information must not invent edges."""
        tracker = _tracker()
        cb = CmpndGEPACallback(tracker)
        state = _FakeState(program_candidates=[{"m": "a"}, {"m": "b"}])
        with mock.patch.object(tracker, "finalize", autospec=True):
            cb.on_optimization_end({"final_state": state})

        assert [c.parent_indices for c in tracker.candidates] == [[], []]

    def test_tracker_payload_carries_lineage(self):
        """The wire payload serve decodes carries every candidate's parents."""
        tracker = _tracker()
        cb = CmpndGEPACallback(tracker)
        state = _FakeState(
            program_candidates=[{"m": "seed"}, {"m": "a"}, {"m": "merged"}],
            parent_program_for_candidate=[[None], [0], [0, 1]],
            prog_candidate_objective_scores=[{"acc": 0.4}, {"acc": 0.5}, {"acc": 0.8}],
        )
        with mock.patch.object(tracker, "finalize", autospec=True):
            cb.on_optimization_end({"final_state": state})

        payload = tracker.to_api_dict()
        assert [c["parent_indices"] for c in payload["candidates"]] == [[], [0], [0, 1]]
