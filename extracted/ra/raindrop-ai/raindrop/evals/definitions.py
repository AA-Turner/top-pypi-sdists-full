"""Definition helpers for grader programs, eval sets and local graders."""

from __future__ import annotations

from collections.abc import Sequence
from types import ModuleType
from typing import Any

from .models import (
    EvalProgram,
    EvalSuite,
    Evaluator,
    LocalEvaluator,
)


def define_local_evaluator(
    evaluator: dict[str, Any] | None = None, **kwargs: Any
) -> LocalEvaluator:
    return LocalEvaluator.model_validate(dict(evaluator or {}, **kwargs))


def define_local_grader(
    grader: dict[str, Any] | None = None, **kwargs: Any
) -> LocalEvaluator:
    """Define a Python callback that grades one scenario against its trace."""
    return define_local_evaluator(grader, **kwargs)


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


def define_eval_set(
    definition: dict[str, Any] | None = None,
    *,
    graders: Sequence[Evaluator | dict[str, Any]] | None = None,
    run: Any = None,
    agent: Any = None,
    **kwargs: Any,
) -> EvalSuite:
    """Pair a dataset with graders and an agent or replay callback.

    Each entry in `graders` has a `grader` (saved slug, local callback definition,
    or pinned program), plus optional `threshold` and `criteria`.
    """
    if graders is not None:
        kwargs["graders"] = graders
    return define_eval_suite(definition, run=run, agent=agent, **kwargs)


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


def module_eval_set(module: ModuleType) -> EvalSuite:
    """Use the new export while continuing to discover existing suite modules."""
    definition = getattr(module, "eval_set", None)
    if not isinstance(definition, EvalSuite):
        definition = getattr(module, "suite", None)
    if not isinstance(definition, EvalSuite):
        raise ValueError(
            "Module must export eval_set = define_eval_set(...) or suite = define_eval_suite(...)"
        )
    return definition
