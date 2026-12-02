"""The shared half of an optimization task for support-triage.

Hosted runs import a per-model file (task_gpt5mini.py, ...) that calls `build`.
Local runs (optimize.py) import `metric`, `trainset` and `valset` from here.
Everything here must import with no environment variables set.
"""

import json
from pathlib import Path

import dspy
from program import make_program

HERE = Path(__file__).parent


def load(name: str) -> list[dspy.Example]:
    lines = (HERE / "data" / name).read_text().splitlines()
    return [dspy.Example(**json.loads(line)).with_inputs("ticket") for line in lines if line.strip()]


trainset = load("train.jsonl")
valset = load("val.jsonl")


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """Score the team; explain a miss so GEPA can learn from it."""
    if pred.team == gold.team:
        return dspy.Prediction(score=1.0, feedback=f"Correct: this ticket belongs to {gold.team}.")
    return dspy.Prediction(
        score=0.0,
        feedback=f"Routed to {pred.team}, but the ticket belongs to {gold.team}. Ticket: {gold.ticket!r}",
    )


def build(model: str, **lm_kwargs) -> dspy.Predict:
    """The program on one model. Hosted runs pick the model here, never from os.environ."""
    lm = dspy.LM(model, **lm_kwargs)
    dspy.configure(lm=lm)
    program = make_program()
    program.set_lm(lm)
    return program
