"""Record the callback events one real GEPA run sends, for the run-record fold fixture.

Runs `gepa.optimize` with a deterministic adapter and reflection model, so no model
provider is called, and writes every callback event GEPA sent, in order, as JSON. The
run reflects, accepts, rejects and skips a perfect parent, so the fixture
exercises the reflective arms of the fold. GEPA's state objects are left out, and
each evaluation's outputs are the trace ids its rollouts were stamped with.

    uv run python scripts/record_gepa_events.py ../docs/schemas/optimization-record/gepa-run-events.json
"""

from __future__ import annotations

import json
import sys
import uuid
from typing import Any

import gepa
from gepa.core.adapter import EvaluationBatch

# A rollout's trace id, derived from what it ran so the recording is deterministic.
_NAMESPACE = uuid.UUID("6f1c2a64-8c1e-4f43-9d0b-6d6b8e3b1a10")

EXAMPLES = list(range(6))


def _score(candidate: dict[str, str], example: int) -> float:
    a = 1.0 if f"k{example % 3}" in candidate["a"] else 0.0
    b = 1.0 if f"m{example % 2}" in candidate["b"] else 0.0
    return (a + b) / 2


class ToyAdapter:
    """Scores a candidate by the keywords its two components hold."""

    propose_new_texts = None

    def evaluate(self, batch: list[int], candidate: dict[str, str], capture_traces: bool = False) -> EvaluationBatch:
        outputs = [{"trace_id": str(uuid.uuid5(_NAMESPACE, f"{candidate['a']}|{candidate['b']}|{x}"))} for x in batch]
        scores = [_score(candidate, x) for x in batch]
        trajectories = None
        if capture_traces:
            trajectories = [{"example": x, "score": s} for x, s in zip(batch, scores, strict=True)]
        return EvaluationBatch(outputs=outputs, scores=scores, trajectories=trajectories)

    def make_reflective_dataset(
        self, candidate: dict[str, str], eval_batch: EvaluationBatch, components_to_update: list[str]
    ) -> dict[str, list[dict[str, Any]]]:
        rows = [{"Inputs": t["example"], "Feedback": f"score {t['score']}"} for t in eval_batch.trajectories or []]
        return {name: rows for name in components_to_update}


class ReflectionModel:
    """Answers each reflection with the next text of a fixed script."""

    def __init__(self) -> None:
        self.script = iter(["k0 m0", "k0 k1", "zz", "m0 m1", "k0 k1 k2", "zz"] * 6)

    def __call__(self, prompt: str) -> str:
        return f"```\n{next(self.script)}\n```"


class Recorder:
    """Keeps every callback event GEPA sends, as JSON."""

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []

    def __getattr__(self, method: str):
        if not method.startswith("on_"):
            raise AttributeError(method)

        def record(event: dict[str, Any]) -> None:
            self.events.append({"method": method, "event": _jsonable(method, event)})

        return record


_DROPPED = {"state", "final_state", "trainset_loader", "trajectories", "inputs", "config", "prompts", "raw_lm_outputs"}


def _jsonable(method: str, event: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in event.items():
        if key in _DROPPED:
            continue
        if key == "exception":
            value = str(value)
        if key in ("outputs", "outputs_by_val_id") and value is not None:
            value = {str(k): v for k, v in value.items()} if isinstance(value, dict) else list(value)
        if key == "scores_by_val_id":
            value = {str(k): v for k, v in value.items()}
        out[key] = value
    if method == "on_iteration_start":
        out["total_num_evals"] = event["state"].total_num_evals
    if method == "on_optimization_end":
        state = event["final_state"]
        out["final_state"] = {
            "program_candidates": state.program_candidates,
            "parent_program_for_candidate": state.parent_program_for_candidate,
            "prog_candidate_val_subscores": [
                {str(k): v for k, v in s.items()} for s in state.prog_candidate_val_subscores
            ],
            "num_metric_calls_by_discovery": state.num_metric_calls_by_discovery,
            "program_at_pareto_front_valset": {
                str(k): sorted(v) for k, v in state.program_at_pareto_front_valset.items()
            },
        }
    return out


def main() -> None:
    recorder = Recorder()
    gepa.optimize(
        seed_candidate={"a": "start", "b": "start"},
        trainset=EXAMPLES,
        valset=EXAMPLES,
        adapter=ToyAdapter(),  # pyright: ignore[reportArgumentType]
        reflection_lm=ReflectionModel(),
        reflection_minibatch_size=3,
        use_merge=True,
        max_merge_invocations=2,
        max_metric_calls=66,
        callbacks=[recorder],
        seed=0,
        display_progress_bar=False,
        raise_on_exception=True,
    )
    with open(sys.argv[1], "w", encoding="utf-8") as out:
        json.dump({"events": recorder.events}, out, indent=1)
        out.write("\n")


if __name__ == "__main__":
    main()
