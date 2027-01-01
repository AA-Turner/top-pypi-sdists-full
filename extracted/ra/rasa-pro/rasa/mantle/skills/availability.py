"""Per-session availability of a skill with an ``unavailable`` condition.

A seed field that is unset at session start makes the skill unavailable for
the whole session, so the decision fails closed. An unreadable condition
does the same. A write-once field that is not seeded (an *open* field) is the
exception: unset means "not done yet" and is evaluated like any other value.
"""

import ast
from functools import lru_cache
from typing import Any, Collection, Iterable, Mapping

import structlog

from rasa.mantle.memory.field import MemoryField
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    evaluate_expression,
    extract_memory_keys,
)

structlogger = structlog.get_logger()

PROJECT_KEY_PREFIX = "project."


def is_unavailable_this_session(
    condition: str,
    memory_values: Mapping[str, Any],
    *,
    open_fields: Collection[str] = frozenset(),
    skill_id: str | None = None,
) -> bool:
    """Return ``True`` when the skill is unavailable in this session.

    Args:
        condition: The skill's ``unavailable`` condition.
        memory_values: Current memory values keyed ``project.<field>``.
        open_fields: Bare project field names whose unset value is evaluated
            plainly instead of failing closed.
        skill_id: Only labels the warning for an unreadable condition.
    """
    try:
        referenced_keys = _referenced_keys(condition)
    except ConditionEvaluationError as exc:
        return _unreadable(condition, exc, skill_id)
    open_keys = {f"{PROJECT_KEY_PREFIX}{name}" for name in open_fields}
    if any(
        key not in open_keys and memory_values.get(key) is None
        for key in referenced_keys
    ):
        return True
    values = dict(memory_values)
    for key in referenced_keys & open_keys:
        values.setdefault(key, None)
    try:
        return evaluate_expression(condition, values)
    except ConditionEvaluationError as exc:
        return _unreadable(condition, exc, skill_id)


def is_write_once_field(field: MemoryField) -> bool:
    """Return whether *field* is written at most once and never seeded.

    Train and runtime both classify condition fields with this, so a rule
    change cannot reach one and miss the other.
    """
    return not field.seed and not field.mutable and field.initial_value is None


def turn_off_only_problem(condition: str, field_name: str) -> str | None:
    """Return why *condition* could turn a skill back on, or ``None`` when safe.

    A write-once field is set during a session and cannot be cleared, so it is
    safe only when the condition reads that field alone and is false while the
    field is unset: setting it can then only turn the skill off.
    """
    key = f"{PROJECT_KEY_PREFIX}{field_name}"
    try:
        keys = extract_memory_keys(condition)
        if keys != {key}:
            return (
                f"project field {field_name!r} is not seeded, so the condition "
                "may read only that field."
            )
        starts_unavailable = evaluate_expression(condition, {key: None})
    except ConditionEvaluationError as exc:
        return f"the condition cannot be evaluated while the field is unset: {exc}"
    if starts_unavailable:
        return (
            f"the skill starts unavailable because {field_name!r} is not set yet. "
            "A write-once field may only turn a skill off once something is done. "
            "To wait for something to become true, use precondition instead."
        )
    return None


def have_identical_condition(left: str | None, right: str | None) -> bool:
    """Return whether two ``unavailable`` conditions parse to the same expression.

    Whitespace and quoting style do not matter. Two skills with the identical
    condition are unavailable in exactly the same sessions, so one may start
    the other. Different expressions are never compared for implication.
    """
    if left is None or right is None:
        return False
    try:
        return ast.dump(ast.parse(left, mode="eval")) == ast.dump(
            ast.parse(right, mode="eval")
        )
    except SyntaxError:
        return False


def project_fields_read_by(conditions: Iterable[str]) -> frozenset[str]:
    """Return the project field names that *conditions* read.

    A condition that cannot be parsed contributes nothing; train rejects it
    separately.
    """
    fields: set[str] = set()
    for condition in conditions:
        try:
            keys = extract_memory_keys(condition)
        except ConditionEvaluationError:
            continue
        fields.update(
            key.removeprefix(PROJECT_KEY_PREFIX)
            for key in keys
            if key.startswith(PROJECT_KEY_PREFIX)
        )
    return frozenset(fields)


@lru_cache(maxsize=256)
def _referenced_keys(condition: str) -> frozenset[str]:
    """Cache the parse: routing re-checks the same few conditions every turn."""
    return extract_memory_keys(condition)


def _unreadable(
    condition: str, exc: ConditionEvaluationError, skill_id: str | None
) -> bool:
    _warn_unreadable_once(skill_id, condition, type(exc).__name__)
    return True


@lru_cache(maxsize=256)
def _warn_unreadable_once(
    skill_id: str | None, condition: str, error_type: str
) -> None:
    """Warn once per skill and condition: routing re-checks every turn.

    The message carries the error type, not the exception text, because that
    text quotes the builder's expression.
    """
    structlogger.warning(
        "mantle.skill_availability.condition_unreadable",
        skill_id=skill_id,
        error_type=error_type,
    )
