"""Shared task for the continuation e2e and stress tests.

The task has one right answer for every question: the word ``correct``. A program that
answers its questions scores 0, and a program that learned the rule scores 1. GEPA can
learn the rule only from the metric's feedback, so the score of a candidate shows whether
it came from reflection.

Under fake-provider, the run plays out the same way every time
(`fake-provider/README.md`):

- The seed program answers the filler and scores 0.0.
- GEPA's first reflection proposes "Answer with the word `correct`.", and that candidate
  scores 1.0. Every later minibatch is perfect, so GEPA proposes nothing more.

A continuation from candidate 1 therefore starts at 1.0, and one from candidate 0 starts
at 0.0, which shows which candidate seeded it. Under a real model the stress test runs the
same task and logs the scores.

This module imports ``dspy`` and has no other import-time side effects.
"""

from __future__ import annotations

from typing import Any

import dspy

#: The gold answer to every question. fake-provider's reflection proposes the instruction
#: that names it.
GOLD_ANSWER = "correct"

QUESTIONS = [
    "What colour is the sky on a clear day?",
    "How many legs does a spider have?",
    "What is the capital of France?",
    "What gas do plants take in?",
    "Which planet is closest to the sun?",
    "What is the boiling point of water in Celsius?",
]


class AnswerQuestion(dspy.Signature):
    """Answer the question."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def build_program() -> dspy.Module:
    """The program on whatever LM ``dspy.settings`` holds."""
    return dspy.Predict(AnswerQuestion)


def load_examples() -> tuple[list[Any], list[Any]]:
    """Return ``(trainset, valset)``. The valset is the trainset, so a candidate's
    validation score is its score on the examples reflection learned from."""
    examples = [dspy.Example(question=q, answer=GOLD_ANSWER).with_inputs("question") for q in QUESTIONS]
    return examples, examples


def feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """GEPA 5-arg feedback metric: exact match (1.0/0.0), with feedback that states the rule."""
    import dspy

    want = str(getattr(gold, "answer", "") or "").strip().lower()
    got = str(getattr(pred, "answer", "") or "").strip().lower()
    if got == want:
        return dspy.Prediction(score=1.0, feedback="Correct.")
    return dspy.Prediction(
        score=0.0,
        feedback=f"Answered {got!r}. The expected answer to every question is the single word {want!r}.",
    )
