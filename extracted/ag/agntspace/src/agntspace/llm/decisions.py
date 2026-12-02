"""Typed decisions — the provider-neutral interface (2026-09-21).

Much of what AgntSpace asks a model is not "write me something" but "pick one
of these": is this open loop about a date, which taxonomy leaf, which entity
type, is this news relevant, which verdict. Today each of those is a full LLM
completion whose free text is then parsed — and parsing is where they fail
silently: a mis-shaped ``complete()`` call that returned "nothing found" for
its whole life, reasoning models that starve their output budget and answer
with zero bytes. Neither looks like an error, so neither gets fixed.

A DECISION is the other shape: a state, named questions with the answer set
fixed in advance, and back a typed answer with a probability over that set.
Nothing to parse, so nothing to mis-parse; and the probability is what lets
the caller choose between acting and asking the user (Rules 18/21/27).

This module is the interface only. Backends live in their own provider files
(Rule 2) — ``typesafe_provider.py`` is the first. No call site uses it yet:
each adoption is a measured decision, not a sweep.

Three question types, mirroring the smallest vocabulary that covers the
call sites:

* ``noul``   — yes/no. Answer: probability that the statement is true.
* ``choice`` — one of a fixed set (at most :data:`MAX_CHOICE_OPTIONS`).
* ``score``  — a position on ordered levels (between :data:`MIN_SCORE_LEVELS`
  and :data:`MAX_SCORE_LEVELS`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

QuestionType = Literal["noul", "choice", "score"]

# arch:deterministic — the interface's own shape limits, not strategy. They
# match the first backend's documented bounds so a question valid here is
# valid there; a backend with tighter bounds must refuse, never truncate.
MAX_CHOICE_OPTIONS = 255
MIN_SCORE_LEVELS = 2
MAX_SCORE_LEVELS = 10


@dataclass(frozen=True)
class DecisionQuestion:
    """One question with its answer set fixed in advance.

    ``criteria``:
      * ``noul``   — optional ``{"true": "...", "false": "..."}`` descriptions
      * ``choice`` — REQUIRED ``{option: description}``; the keys are the
        answer set
      * ``score``  — REQUIRED list of level descriptions, lowest first
    """

    type: QuestionType
    instructions: str
    criteria: dict[str, str] | list[str] | None = None

    def __post_init__(self) -> None:
        if not str(self.instructions or "").strip():
            raise ValueError("a decision question needs instructions")
        if self.type == "noul":
            if self.criteria is not None and not isinstance(self.criteria, dict):
                raise ValueError("noul criteria, when given, is {'true': ..., 'false': ...}")
        elif self.type == "choice":
            if not isinstance(self.criteria, dict) or not self.criteria:
                raise ValueError("a choice question needs criteria: {option: description}")
            if len(self.criteria) > MAX_CHOICE_OPTIONS:
                raise ValueError(
                    f"a choice question takes at most {MAX_CHOICE_OPTIONS} options "
                    f"(got {len(self.criteria)}); split it into two stages"
                )
        elif self.type == "score":
            if not isinstance(self.criteria, list):
                raise ValueError("a score question needs criteria: [level, ...] lowest first")
            if not (MIN_SCORE_LEVELS <= len(self.criteria) <= MAX_SCORE_LEVELS):
                raise ValueError(
                    f"a score question takes {MIN_SCORE_LEVELS}-{MAX_SCORE_LEVELS} levels "
                    f"(got {len(self.criteria)})"
                )
        else:
            raise ValueError(f"unknown question type {self.type!r}")


@dataclass(frozen=True)
class DecisionAnswer:
    """What came back for one question — only what the backend REPORTED.

    Fields a backend did not report stay ``None``; nothing here is derived to
    fill a gap (Rule 16). In particular a ``noul`` answer carries
    ``probability`` and, from the first backend, no separate confidence —
    a caller that wants one decides for itself what to make of the number.
    """

    type: QuestionType
    probability: float | None = None          # noul: P(true)
    choice: str | None = None                 # choice: the selected option
    score: float | None = None                # score: position on the levels
    probabilities: dict[str, float] = field(default_factory=dict)
    confidence: float | None = None           # choice/score: backend-reported


@dataclass(frozen=True)
class DecisionResult:
    answers: dict[str, DecisionAnswer]
    provider: str
    model: str
    latency_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None


# arch:deterministic — failure vocabulary, so a caller (and the Settings test
# card) can say WHICH thing went wrong rather than "the decision failed".
DecisionErrorReason = Literal[
    "not_configured",      # no key saved
    "unauthorized",        # key rejected
    "invalid_request",     # the backend refused the question's shape
    "rate_limited",        # still 429 after the retries
    "overloaded",          # still 529/5xx after the retries
    "timeout",
    "unreachable",         # DNS / connect / TLS
    "malformed_response",  # a 2xx whose body does not match the contract
]


class DecisionError(Exception):
    """A decision that did not happen, with a specific reason (Rule 16/26).

    Never caught-and-defaulted by a caller: a missing answer is escalated,
    queued, or surfaced — it is not replaced by a guess (Rule 12).
    """

    def __init__(self, reason: DecisionErrorReason, detail: str = "") -> None:
        super().__init__(f"{reason}: {detail}" if detail else reason)
        self.reason = reason
        self.detail = detail


@runtime_checkable
class DecisionProvider(Protocol):
    """A backend that answers typed questions about a state."""

    name: str

    async def decide(
        self,
        state: str | dict[str, Any] | list[Any],
        questions: dict[str, DecisionQuestion],
    ) -> DecisionResult: ...


__all__ = [
    "MAX_CHOICE_OPTIONS",
    "MAX_SCORE_LEVELS",
    "MIN_SCORE_LEVELS",
    "DecisionAnswer",
    "DecisionError",
    "DecisionErrorReason",
    "DecisionProvider",
    "DecisionQuestion",
    "DecisionResult",
    "QuestionType",
]
