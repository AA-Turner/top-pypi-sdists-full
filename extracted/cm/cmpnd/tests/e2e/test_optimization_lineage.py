"""E2E: compiled-from lineage survives a state-only save/load, end to end (CMP-444).

Acceptance for CMP-444's SDK half: a program tagged by a prior optimization
(run A), saved to a state-only `.json` and reloaded in a fresh instance, still
carries the tag — so a *new* optimization started from it (run B) stamps
`compiled_from_run_id = A` all the way through the exporter to what the server
API returns. This is the one path unit tests can't cover: SDK serialization →
exporter payload → serve store → API.

It exercises the real machinery deterministically (no GEPA proposal loop, which
is unreliable in the e2e lane): `_program_patch`'s dump_state/load_state wrapping
does the round-trip, `enrich_from_program` derives compiled_from from the loaded
program, and the run is created + finalized against the live backend the same way
`test_optimize_review_committee.py` drives the tracker directly.
"""

from __future__ import annotations

import dspy
import pytest

from cmpnd.optimizers import tracker
from tests.e2e import conftest

pytestmark = pytest.mark.e2e

_TRAIN = [
    dspy.Example(question="What is 2+2?", answer="4").with_inputs("question"),
    dspy.Example(question="What is 3+1?", answer="4").with_inputs("question"),
]


def _completed_tracker(program, *, best_score: float) -> tracker.OptimizationTracker:
    """A minimal completed-run tracker for `program`, ready for start()/finalize()."""
    trk = tracker.OptimizationTracker(
        optimizer_type="GEPA",
        program_name=program.__class__.__name__,
    )
    trk.project_tags = ["e2e"]
    trk._trainset = list(_TRAIN)
    trk._valset = list(_TRAIN)
    trk.best_score = best_score
    trk.total_metric_calls = 10
    trk.max_metric_calls = 10
    trk.current_metric_calls = 10
    return trk


class TestCompiledFromLineageRoundTrip:
    def test_compiled_from_survives_state_only_save_load(self, server_client, tmp_path):
        # Run A — a real, completed optimization row; the backend assigns its id.
        program = dspy.Predict("question -> answer")
        trk_a = _completed_tracker(program, best_score=0.5)
        trk_a.start()
        run_id_a = trk_a.optimization_run_id
        assert run_id_a, "backend must assign run A an id"
        trk_a.finalize()

        # A's compiled program carries its run id (as gepa.py stamps the result).
        # Persist it through the state-only .json path — the one DSPy serializes
        # by named parameters only, which dropped the tag pre-CMP-444.
        program._optimization_run_id = run_id_a
        path = tmp_path / "prog_a.json"
        program.save(str(path))

        # Reload into a fresh instance (a stand-in for a later process). The
        # _program_patch load_state wrapper must restore the tag.
        loaded = dspy.Predict("question -> answer")
        loaded.load(str(path))
        assert getattr(loaded, "_optimization_run_id", None) == run_id_a, "state-only save/load dropped the lineage tag"

        # Run B — a new optimization continued from the loaded program.
        # enrich_from_program reads the restored tag into compiled_from_run_id.
        trk_b = tracker.OptimizationTracker(optimizer_type="GEPA", program_name=loaded.__class__.__name__)
        tracker.enrich_from_program(trk_b, student=loaded, trainset=_TRAIN)
        trk_b.project_tags = ["e2e"]
        trk_b.best_score = 0.7
        trk_b.total_metric_calls = 10
        trk_b.max_metric_calls = 10
        trk_b.current_metric_calls = 10
        assert trk_b.compiled_from_run_id == run_id_a, "enrich did not carry the loaded tag into compiled_from"
        trk_b.start()
        run_id_b = trk_b.optimization_run_id
        assert run_id_b and run_id_b != run_id_a
        trk_b.finalize()

        conftest.flush_and_wait(seconds=5)

        # The server round-tripped the lineage: B's detail reports A as its parent.
        detail = server_client.get_optimization(str(run_id_b))
        assert detail.get("compiled_from_run_id") == run_id_a, (
            f"expected B.compiled_from_run_id == {run_id_a!r}, got {detail.get('compiled_from_run_id')!r}"
        )
