"""Replay a recorded GEPA run through the SDK's fold, for the run-record fixture.

``docs/schemas/optimization-record/gepa-run-events.json`` holds every callback event
one real GEPA run sent (``scripts/record_gepa_events.py``), and
``gepa-run-record.json`` beside it the record rows, candidates and settle scalars the
fold must make of them. ``tests/test_gepa_fold.py`` replays the one into the other,
and the Go optimizer's ``internal/runreport/gepa_record_fixture_test.go`` holds its own
record to the same file. Rewriting the record here changes what both producers must make.

    uv run python -m tests.gepa_record_fixture   # rewrites gepa-run-record.json
"""

from __future__ import annotations

import json
import types
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest import mock

from cmpnd.optimizers import gepa_callback, tracker

FIXTURES = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "optimization-record"
EVENTS = FIXTURES / "gepa-run-events.json"
RECORD = FIXTURES / "gepa-run-record.json"

EPOCH = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)


class Clock:
    """A clock that advances one second each time it is read."""

    def __init__(self) -> None:
        self.reads = 0

    def __call__(self) -> datetime:
        self.reads += 1
        return EPOCH + timedelta(seconds=self.reads)


def _trace_ids(outputs: Any = None) -> list[uuid.UUID]:
    """The trace ids the recorded rollouts were stamped with."""
    values = outputs.values() if isinstance(outputs, dict) else outputs or []
    return [uuid.UUID(o["trace_id"]) for o in values if isinstance(o, dict) and "trace_id" in o]


def _recorded_trace_id(prediction: Any) -> str | None:
    """The trace a recorded rollout was stamped with: the recording keeps each
    Prediction's stamp as a ``{"trace_id": ...}`` dict."""
    return prediction.get("trace_id") if isinstance(prediction, dict) else None


def _event(method: str, recorded: dict[str, Any]) -> dict[str, Any]:
    event = dict(recorded)
    if method == "on_iteration_start":
        event["state"] = types.SimpleNamespace(total_num_evals=event.pop("total_num_evals"))
    if method == "on_optimization_end":
        state = event["final_state"]
        event["final_state"] = types.SimpleNamespace(
            program_candidates=state["program_candidates"],
            parent_program_for_candidate=state["parent_program_for_candidate"],
            prog_candidate_val_subscores=state["prog_candidate_val_subscores"],
            num_metric_calls_by_discovery=state["num_metric_calls_by_discovery"],
            program_at_pareto_front_valset={k: set(v) for k, v in state["program_at_pareto_front_valset"].items()},
        )
    return event


def replay(events: list[dict[str, Any]]) -> tuple[tracker.OptimizationTracker, list[dict[str, Any]]]:
    """Fold ``events`` into a tracker with no exporter, and return it and every patch it built."""
    trk = tracker.OptimizationTracker(optimizer_type="gepa", program_name="Toy")
    trk.start_time = EPOCH
    patches: list[dict[str, Any]] = []

    def send() -> None:
        patch = trk.to_progress_dict()
        patch.pop("elapsed_ms")
        patches.append(patch)
        trk.mark_progress_delivered(patch)

    cb = gepa_callback.CmpndGEPACallback(trk, defer_finalize=True, now=Clock())
    with (
        mock.patch.object(gepa_callback, "_read_eval_trace_ids", side_effect=_trace_ids),
        mock.patch.object(gepa_callback.trace_callback, "trace_id", autospec=True, side_effect=_recorded_trace_id),
        mock.patch.object(trk, "start", autospec=True),
        mock.patch.object(trk, "send_progress_update", autospec=True, side_effect=send),
        mock.patch.object(gepa_callback, "_EMIT_COALESCE_SECONDS", 0),
    ):
        for recorded in events:
            method = recorded["method"]
            handler = getattr(cb, method, None)
            if handler is not None:
                handler(_event(method, recorded["event"]))
    return trk, patches


def record_of(trk: tracker.OptimizationTracker) -> dict[str, Any]:
    """The record the fold made: its rows, candidates and the settle's scalars."""
    settle = trk.to_api_dict()
    return {
        "rows": [row.to_api_dict() for row in trk.iterations],
        "candidates": settle["candidates"],
        "settle": {
            key: settle.get(key)
            for key in (
                "total_iterations",
                "total_candidates",
                "total_metric_calls",
                "max_metric_calls",
                "current_metric_calls",
                "best_candidate_idx",
                "best_score",
                "pareto_frontier",
                "trainset_size",
                "valset_size",
            )
        },
    }


def main() -> None:
    events = json.loads(EVENTS.read_text())["events"]
    trk, _ = replay(events)
    RECORD.write_text(json.dumps(record_of(trk), indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
