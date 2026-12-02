"""A judge the optimize file imports from beside it, carried by `--include`.

The shape this exists for: a `dspy.Module` whose own method body names a
`dspy.Signature`, in a file the metric imports rather than defines. A metric
regenerated from bytecode loses the signature — the walk that collected the
module did not follow what the module referenced — and raises `NameError` on the
first scoring call, after a deploy and a round of rollouts have been paid for.
Carried as the author's own file, there is nothing to follow: the kernel imports
this module from the mount exactly as the author's machine imports it from disk.
"""

from __future__ import annotations

import dspy


class Verdict(dspy.Signature):
    """Say in a word whether the answer given is the one expected."""

    question: str = dspy.InputField()
    answer: str = dspy.InputField()
    verdict: str = dspy.OutputField()


class LocalJudge(dspy.Module):
    """The judge. Its signature is named inside a method body, which is where a
    regenerated copy's dangling name hides until the first call."""

    def __init__(self) -> None:
        super().__init__()
        self.rate = dspy.Predict(Verdict)

    def forward(self, question: str, answer: str, lm=None):
        return self.rate(question=question, answer=answer, lm=lm)


def grade(expected: str, answered: str) -> float:
    """Exact match, with partial credit for an answer that is present and wrong.

    Partial credit is deliberate: a seed candidate that already scores perfectly
    makes the search exit after one iteration, and a run that never proposes
    exercises neither the reflection turn nor the second evaluation pass.
    """
    if answered and answered == expected:
        return 1.0
    return 0.25 if answered else 0.0
