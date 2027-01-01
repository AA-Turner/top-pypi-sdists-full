"""Train-time checks for the ``unavailable`` condition of a skill.

A condition may read ``seed: true`` project fields, or one write-once
(non-seed, non-mutable, no ``initial_value``) project field in the direction
that can only turn the skill off.
"""

from rasa.mantle.memory.field import MemoryField
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.skills.availability import (
    PROJECT_KEY_PREFIX,
    is_write_once_field,
    turn_off_only_problem,
)
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.conditions import (
    ConditionEvaluationError,
    extract_memory_keys,
    validate_condition_syntax,
)
from rasa.mantle.skills.engine_managed import is_engine_managed
from rasa.mantle.skills.skill import Skill
from rasa.mantle.validation_finding import ValidationFinding

_INVALID_CONDITION_CODE = "mantle.validation.skill.unavailable_invalid_condition"
_READS_NOTHING_CODE = "mantle.validation.skill.unavailable_reads_nothing"
_UNSUPPORTED_FIELD_CODE = "mantle.validation.skill.unavailable_unsupported_field"
_ENGINE_MANAGED_CODE = "mantle.validation.skill.unavailable_on_engine_managed"


def validate_unavailable_conditions(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check every ``unavailable`` condition parses and reads allowed fields."""
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        if is_engine_managed(skill.id):
            if skill.unavailable or skill.unavailable_when is not None:
                findings.append(_engine_managed_finding(skill))
            continue
        if skill.unavailable_when is None:
            continue
        findings.extend(_findings_for_condition(skill, project_memory))
    return findings


def _engine_managed_finding(skill: Skill) -> ValidationFinding:
    return ValidationFinding(
        code=_ENGINE_MANAGED_CODE,
        message=(
            f"Skill {skill.id!r} is engine-managed: the engine starts it "
            "directly, so its unavailable key would be ignored. Remove "
            "the unavailable key."
        ),
    )


def _findings_for_condition(
    skill: Skill, project_memory: ProjectMemorySchema
) -> list[ValidationFinding]:
    condition = skill.unavailable_when or ""
    try:
        validate_condition_syntax(condition)
        keys = extract_memory_keys(condition)
    except ConditionEvaluationError as exc:
        return [
            ValidationFinding(
                code=_INVALID_CONDITION_CODE,
                message=(
                    f"Skill {skill.id!r} has an invalid unavailable condition "
                    f"{condition!r}: {exc}"
                ),
            )
        ]
    if not keys:
        return [
            ValidationFinding(
                code=_READS_NOTHING_CODE,
                message=(
                    f"Skill {skill.id!r} has the unavailable condition "
                    f"{condition!r}, which reads no memory. Reference a seed or "
                    "write-once field such as memory.project.<field>."
                ),
            )
        ]
    return [
        ValidationFinding(
            code=_UNSUPPORTED_FIELD_CODE,
            message=(
                f"Skill {skill.id!r} unavailable condition {condition!r}: {problem}"
            ),
        )
        for key in sorted(keys)
        if (problem := _unsupported_key_problem(key, condition, project_memory))
        is not None
    ]


def _unsupported_key_problem(
    key: str,
    condition: str,
    project_memory: ProjectMemorySchema,
) -> str | None:
    if not key.startswith(PROJECT_KEY_PREFIX):
        return (
            f"{key!r} is not project memory. Read only memory.project.<field> "
            "fields that are seeded from session-start metadata or write-once."
        )
    field_name = key.removeprefix(PROJECT_KEY_PREFIX)
    field = project_memory.fields.get(field_name)
    if field is None:
        return f"project field {field_name!r} is not declared in memory.yml."
    if field.seed:
        return _seed_field_problem(field_name, field)
    return _write_once_field_problem(field_name, field, condition)


def _seed_field_problem(field_name: str, field: MemoryField) -> str | None:
    if field.mutable:
        return (
            f"project field {field_name!r} is mutable, so its value could change "
            "during the session. Remove mutable: true."
        )
    if field.initial_value is not None:
        return (
            f"project field {field_name!r} declares an initial_value, so it is "
            "never unset and session-start metadata cannot seed it. Remove "
            "initial_value."
        )
    return None


def _write_once_field_problem(
    field_name: str,
    field: MemoryField,
    condition: str,
) -> str | None:
    """Accept a write-once field only when it can turn the skill off, never on."""
    if field.mutable:
        return (
            f"project field {field_name!r} is mutable and not seed: true, so the "
            "skill could come back after it was unavailable. To gate a skill on "
            "something the agent collects mid-conversation, use precondition "
            "instead."
        )
    if not is_write_once_field(field):
        return (
            f"project field {field_name!r} declares an initial_value, so it is "
            "never unset. A write-once unavailable condition needs the field "
            "empty until something is done. Remove initial_value."
        )
    return turn_off_only_problem(condition, field_name)
