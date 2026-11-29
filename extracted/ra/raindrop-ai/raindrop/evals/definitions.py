"""Definition helpers for eval programs, suites and local evaluators."""

from __future__ import annotations

from typing import Any

from .models import (
    EvalProgram,
    EvalSuite,
    LocalEvaluator,
)


def define_local_evaluator(
    evaluator: dict[str, Any] | None = None, **kwargs: Any
) -> LocalEvaluator:
    return LocalEvaluator.model_validate(dict(evaluator or {}, **kwargs))


def define_evaluator_program(
    program: dict[str, Any] | None = None, **kwargs: Any
) -> EvalProgram:
    return EvalProgram.model_validate(dict(program or {}, **kwargs))


def define_eval_suite(
    definition: dict[str, Any] | None = None,
    *,
    run: Any = None,
    agent: Any = None,
    **kwargs: Any,
) -> EvalSuite:
    raw = dict(definition or {})
    if run is not None:
        raw["run"] = run
    if agent is not None:
        raw["agent"] = agent
    raw.update(kwargs)
    return EvalSuite.model_validate(raw)


def is_eval_suite_definition(value: Any) -> bool:
    return isinstance(value, EvalSuite)


def is_published_eval_suite(value: EvalSuite) -> bool:
    return (
        value.dataset_version_id is not None
        and all(
            not isinstance(e.evaluator, str)
            and (
                not isinstance(e.evaluator, EvalProgram)
                or e.evaluator.expected is not None
            )
            for e in value.evaluators
        )
    )
