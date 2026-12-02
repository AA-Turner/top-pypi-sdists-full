"""One optimization, written the way an author writes one, run hosted unchanged.

`cmpnd optimize gepa optimize_hosted.py --include judge.py` stages this file and
its sibling, imports them once in a child with no environment, and uploads the
bytes. The kernel that scores each rollout imports those same bytes. That
preserves the authored metric and sibling code. Model bindings, adapters, and
runtime configuration also shape prompts and scores.

Three shapes this file carries on purpose, each one a thing a metric rebuilt
from a live function used to lose:

* `Rating` is a `TypedDict` this file defines and a signature in this file
  annotates. Under `from __future__ import annotations` the annotation is the
  string "Rating", and whatever resolves it looks this module up — so a copy
  that carries the signature without the type raises at import.
* `LocalJudge` is a `dspy.Module` in `judge.py`, and the signature it names sits
  inside a method body, which a copy loses without failing to import.
* `grade` is an ordinary function in that sibling, and the metric's score comes
  from it — so a run that scored at all ran the sibling.

The model is named and never keyed: the org's sealed credential is what a hosted
run spends, and this file is imported where no environment exists.
"""

from __future__ import annotations

import dspy
from judge import LocalJudge, grade
from typing_extensions import TypedDict

MODEL = "openai/deterministic"
JUDGE_MODEL = "openai/judge-deterministic"

dspy.configure(lm=dspy.LM(MODEL, temperature=0.0, max_tokens=256))
lms = {"critic": dspy.LM(JUDGE_MODEL, temperature=0.0, max_tokens=256)}


class ShortAnswer(dspy.Signature):
    """Answer the question with a single lowercase word or phrase."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


program = dspy.Predict(ShortAnswer)


class Rating(TypedDict):
    """A type this file defines, which the signature below annotates a field with."""

    score: float
    reason: str


class Rate(dspy.Signature):
    """Rate an answer against the one expected."""

    question: str = dspy.InputField()
    answer: str = dspy.InputField()
    rating: Rating = dspy.OutputField()


# At module scope, so resolving `Rating` happens at IMPORT — in the child that
# checks this file and again in the kernel that runs it. A type that did not
# travel fails here, loudly, rather than on the first scoring call.
rater = dspy.Predict(Rate)

EXAMPLES = [
    {"question": "What colour is the sky on a clear day?", "answer": "blue"},
    {"question": "How many legs does a spider have?", "answer": "eight"},
    {"question": "What is the capital of France?", "answer": "paris"},
    {"question": "What gas do plants take in?", "answer": "carbon dioxide"},
]

trainset = [dspy.Example(**row).with_inputs("question") for row in EXAMPLES]
valset = [dspy.Example(**row).with_inputs("question") for row in EXAMPLES]


def metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    """The run's metric: exact-match arithmetic from the sibling, plus feedback.

    The score is the sibling's `grade`, so it is deterministic and a run that
    scored at all imported `judge.py`. The judge spends the named `critic`
    binding, while the score stays deterministic so the hosted lane can tell a
    broken metric from a search result.
    """
    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()
    LocalJudge()(question=str(getattr(gold, "question", "")), answer=got, lm=lms["critic"])
    score = grade(want, got)
    if score == 1.0:
        return dspy.Prediction(score=score, feedback="exactly right")
    if score > 0.0:
        return dspy.Prediction(
            score=score,
            feedback=f"answered {got!r} but the expected answer is {want!r}; answer in one lowercase word",
        )
    return dspy.Prediction(score=score, feedback=f"answered nothing; the expected answer is {want!r}")
