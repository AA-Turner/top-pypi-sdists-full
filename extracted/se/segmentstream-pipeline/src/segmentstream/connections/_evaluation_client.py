"""Evaluation client for Vercel AI Gateway's evaluation API, without a model or options.

Questions follow the gateway's evaluation types: ``boolean`` returns ``probability``,
``choice`` returns ``choice`` and ``probabilities``, and ``score`` returns an
interpolated ``score`` and ``probabilities``. Requests are checked here so a mistake
fails with a specific message rather than a rejected request.
"""

import json
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

_MAX_REQUEST_BYTES = 1024 * 1024
_QUESTION_FIELDS = frozenset({"type", "instructions", "criteria"})


class EvaluationProvider(Protocol):
    """Where an evaluation is sent: a managed run's broker, or the deployed SegmentStream
    engine's identity. Both answer, and fail, alike."""

    def evaluation_request(self, key: str, payload: Mapping[str, Any]) -> dict[str, Any]: ...


class EvaluationClient:
    def __init__(self, key: str, provider: EvaluationProvider) -> None:
        self.key = key
        self._provider = provider

    def evaluate(
        self, *, state: str | Mapping[str, Any] | Sequence[Any], questions: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Answer every question against one state in a single request.

        Returns ``{"answers": {...}}``, with ``"usage"`` when the gateway reports it.
        """
        _validate_questions(questions)
        payload = {"state": state, "questions": dict(questions)}
        try:
            size = len(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        except (TypeError, ValueError) as error:
            raise ValueError("Evaluation state and questions must be JSON values.") from error
        if size > _MAX_REQUEST_BYTES:
            raise ValueError("Evaluation request exceeds 1 MiB.")
        return self._provider.evaluation_request(self.key, payload)


def _validate_questions(questions: Mapping[str, Any]) -> None:
    if not isinstance(questions, Mapping) or not questions:
        raise ValueError("Evaluation questions must be a nonempty mapping of names to questions.")
    for name, question in questions.items():
        _validate_question(name, question)


def _validate_question(name: object, question: object) -> None:
    if not isinstance(name, str) or not name:
        raise ValueError("Evaluation question names must be nonempty strings.")
    if not isinstance(question, Mapping) or not set(question) <= _QUESTION_FIELDS:
        raise ValueError(
            f"Evaluation question {name!r} accepts only type, instructions and criteria."
        )
    instructions = question.get("instructions")
    if not isinstance(instructions, str) or not instructions.strip():
        raise ValueError(f"Evaluation question {name!r} needs instructions.")
    kind = question.get("type")
    check = _CRITERIA.get(kind) if isinstance(kind, str) else None
    if check is None:
        raise ValueError(f"Evaluation question {name!r} type must be boolean, choice or score.")
    check(name, question.get("criteria"))


def _boolean_criteria(name: str, criteria: object) -> None:
    if criteria is not None and (
        not isinstance(criteria, Mapping)
        or not criteria
        or not set(criteria) <= {"true", "false"}
        or not all(isinstance(value, str) for value in criteria.values())
    ):
        raise ValueError(f"Boolean question {name!r} criteria may only describe true and false.")


def _choice_criteria(name: str, criteria: object) -> None:
    if (
        not isinstance(criteria, Mapping)
        or not criteria
        or not all(isinstance(option, str) and option for option in criteria)
        or not all(isinstance(value, str) for value in criteria.values())
    ):
        raise ValueError(
            f"Choice question {name!r} criteria must map option names to descriptions."
        )


def _score_criteria(name: str, criteria: object) -> None:
    if (
        isinstance(criteria, (str, bytes))
        or not isinstance(criteria, Sequence)
        or len(criteria) < 2
        or not all(isinstance(level, str) and level for level in criteria)
    ):
        raise ValueError(
            f"Score question {name!r} criteria must list at least two levels, lowest first."
        )


_CRITERIA = {"boolean": _boolean_criteria, "choice": _choice_criteria, "score": _score_criteria}
