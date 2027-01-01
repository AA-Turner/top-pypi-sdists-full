"""Load-time validation of memory declarations for skills.

The runtime rejects writes to memory entries not declared in a ``memory.yml``
(:meth:`~rasa.mantle.memory.manager.MemoryManager.set`). This module surfaces
that as an *authoring* error at model-load time: it checks that every ordered
block's ``collect`` field and every ``set_memory`` key resolves to a declared entry
(the owning skill's schema or the project schema), so a missing declaration
fails loudly at load instead of mid-conversation.

Checks return :class:`~rasa.mantle.validation_finding.ValidationFinding` objects
rather than raising, so :func:`rasa.mantle.validation.validate_project` can
aggregate them with the other project checks and report every problem at once.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import NamedTuple

from rasa.mantle.memory.coercion import (
    fit_to_field_type,
    is_declared_enum_member,
    unconverted_type_mismatch,
)
from rasa.mantle.memory.field import (
    MEMORY_FIELD_TYPE_CATEGORICAL,
    MEMORY_FIELD_TYPES,
    MEMORY_FIELD_VISIBILITY_PRIVATE,
    MemoryField,
    has_valid_declaration,
    is_known_memory_type,
    lacks_categorical_enum_values,
)
from rasa.mantle.memory.manager import PROJECT_NAMESPACE
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.skills.catalog import (
    ResolvedActivationTarget,
    SkillCatalog,
    blank_winning_collect_step_id,
    collect_step_descriptions,
    iter_resolved_activation_targets,
    nonempty_description,
    resolved_memory_field_description,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.skills.steps import CollectStep, SetMemoryStep
from rasa.mantle.validation_finding import ValidationFinding

_UNDECLARED_MEMORY_CODE = "mantle.validation.memory.undeclared_entry"
_DESCRIPTION_NOT_EXPOSED_CODE = "mantle.validation.memory.description_not_exposed"
_DESCRIPTION_REQUIRED_CODE = "mantle.validation.memory.description_required"
_COLLECT_DESCRIPTION_OVERRIDES_CODE = (
    "mantle.validation.memory.collect_description_overrides"
)
_PROJECT_LLM_SETTABLE_CODE = "mantle.validation.memory.project_llm_settable"
_COLLECT_ON_PROJECT_CODE = "mantle.validation.memory.collect_on_project"
_SKILL_SEED_CODE = "mantle.validation.memory.skill_seed"
_PROJECT_SEED_AND_INITIAL_VALUE_CODE = (
    "mantle.validation.memory.project_seed_and_initial_value"
)
_DEFAULT_SKILL_COLLECT_INITIAL_VALUE_CODE = (
    "mantle.validation.memory.default_skill_collect_initial_value"
)
_SKILL_FIELD_MUTABLE_NOT_ALLOWED_CODE = (
    "mantle.validation.memory.skill_field_mutable_not_allowed"
)
_SKILL_FIELD_WRITABLE_BY_NOT_ALLOWED_CODE = (
    "mantle.validation.memory.skill_field_writable_by_not_allowed"
)
_WRITABLE_BY_UNKNOWN_SKILL_CODE = (
    "mantle.validation.memory.writable_by_lists_unknown_skill"
)
_SET_MEMORY_SKILL_NOT_IN_WRITABLE_BY_CODE = (
    "mantle.validation.memory.set_memory_skill_not_in_writable_by"
)
_SET_MEMORY_VALUE_TYPE_CODE = "mantle.validation.memory.set_memory_value_type"
_INITIAL_VALUE_TYPE_CODE = "mantle.validation.memory.initial_value_type"
_CATEGORICAL_ENUM_REQUIRED_CODE = "mantle.validation.memory.categorical_enum_required"
_UNKNOWN_TYPE_CODE = "mantle.validation.memory.unknown_type"
_PROJECT_VISIBILITY_PRIVATE_CODE = "mantle.validation.memory.project_visibility_private"
WRITES_UNAVAILABLE_CONDITION_FIELD_CODE = (
    "mantle.validation.memory.writes_unavailable_condition_field"
)


def validate_memory_declarations(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check every ``collect`` field and ``set_memory`` key is declared.

    Mirrors :meth:`~rasa.mantle.memory.manager.MemoryManager.set` resolution
    (owning skill's fields, then project fields). A name that resolves to
    neither would be rejected at runtime, so it is reported here at load time.

    Args:
        skill_catalog: The loaded skill catalog (project + default skills).
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        ``collect`` field or ``set_memory`` key declared in neither the owning
        skill's nor the project's ``memory.yml``. Empty when all resolve.
    """
    project_fields = set(project_memory.fields)
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        declared = set(skill.memory.definition.all_fields()) | project_fields
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                if isinstance(step, CollectStep):
                    names = [step.collect]
                elif isinstance(step, SetMemoryStep):
                    names = list(step.set_memory)
                else:
                    continue
                findings.extend(
                    _undeclared_finding(skill.id, target, step.id, name)
                    for name in names
                    if name not in declared
                )
    return findings


def validate_project_memory_not_llm_writable(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Reject ``llm_settable`` and ``collect`` on project fields.

    Project fields stay write-once unless ``mutable: true``. The LLM must
    not set them via ``set_memory`` or ``collect``.
    """
    findings: list[ValidationFinding] = []
    for name, field in project_memory.fields.items():
        if field.llm_settable:
            findings.append(
                ValidationFinding(
                    code=_PROJECT_LLM_SETTABLE_CODE,
                    message=(
                        f"Project memory field {name!r} declares llm_settable: true. "
                        "Project fields cannot be written by the LLM."
                    ),
                )
            )

    project_fields = set(project_memory.fields)
    for skill in skill_catalog.skills.values():
        skill_fields = set(skill.memory.definition.all_fields())
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                if not isinstance(step, CollectStep):
                    continue
                name = step.collect
                if name not in project_fields or name in skill_fields:
                    continue
                location = target.file_path or f"skill {skill.id!r}"
                findings.append(
                    ValidationFinding(
                        code=_COLLECT_ON_PROJECT_CODE,
                        message=(
                            f"Collect step {step.id!r} ({location}) targets "
                            f"project field {name!r}. Project fields cannot be "
                            "collected."
                        ),
                    )
                )
    return findings


def validate_project_memory_visibility(
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Reject ``visibility: private`` on project memory fields.

    Project fields are readable by every skill; visibility applies only on skill
    fields. Explicit ``visibility: public`` is allowed and ignored.
    """
    findings: list[ValidationFinding] = []
    for name, field in project_memory.fields.items():
        if field.visibility != MEMORY_FIELD_VISIBILITY_PRIVATE:
            continue
        findings.append(
            ValidationFinding(
                code=_PROJECT_VISIBILITY_PRIVATE_CODE,
                message=(
                    f"Project memory field {name!r} declares visibility: private. "
                    "Project fields are always readable by every skill; remove "
                    "visibility or declare the field on skill memory."
                ),
            )
        )
    return findings


def validate_mutable_writable_by_declarations(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
    *,
    writer_skill_catalog: SkillCatalog | None = None,
) -> list[ValidationFinding]:
    """Reject invalid project field access flags and unknown ``writable_by`` ids.

    ``mutable`` and ``writable_by`` are project-only and independent: a
    non-empty ``writable_by`` does not require ``mutable: true``.
    ``writable_by`` entries must name skills present in *writer_skill_catalog*
    (defaults to *skill_catalog*).
    """
    findings: list[ValidationFinding] = []
    known_skills = set((writer_skill_catalog or skill_catalog).skills)
    for skill in skill_catalog.skills.values():
        schema = skill.memory.definition
        for name, field in schema.all_fields().items():
            if field.mutable:
                findings.append(
                    ValidationFinding(
                        code=_SKILL_FIELD_MUTABLE_NOT_ALLOWED_CODE,
                        message=(
                            f"Skill {skill.id!r} {field.visibility} memory field "
                            f"{name!r} declares mutable: true. mutable is "
                            "project-only; remove it or declare the field "
                            "on project memory."
                        ),
                    )
                )
            if field.writable_by:
                findings.append(
                    ValidationFinding(
                        code=_SKILL_FIELD_WRITABLE_BY_NOT_ALLOWED_CODE,
                        message=(
                            f"Skill {skill.id!r} {field.visibility} memory field "
                            f"{name!r} declares writable_by. writable_by "
                            "is project-only; remove it or declare the "
                            "field on project memory."
                        ),
                    )
                )
    for name, field in project_memory.fields.items():
        for writer_id in field.writable_by:
            if writer_id in known_skills:
                continue
            findings.append(
                ValidationFinding(
                    code=_WRITABLE_BY_UNKNOWN_SKILL_CODE,
                    message=(
                        f"Project memory field {name!r} lists unknown skill "
                        f"{writer_id!r} in writable_by."
                    ),
                )
            )
    return findings


def resolve_project_field_for_memory_key(
    entry_name: str,
    *,
    owner_fields: set[str],
    project_memory: ProjectMemorySchema,
) -> tuple[str, MemoryField] | None:
    """Return the project field *entry_name* writes, if any.

    Qualified ``project.<entry>`` always targets project memory. A bare name
    targets project memory only when declared on the project schema and not on
    the owning skill (runtime resolves a homonym to the skill field first).
    """
    project_fields = project_memory.fields
    namespace, separator, remainder = entry_name.partition(".")
    if separator:
        if namespace != PROJECT_NAMESPACE:
            return None
        field = project_fields.get(remainder)
        return (remainder, field) if field is not None else None
    if entry_name not in project_fields or entry_name in owner_fields:
        return None
    return entry_name, project_fields[entry_name]


def authored_value_mismatch(value: object, field: MemoryField) -> str | None:
    """Return why an authored *value* does not fit *field*, or ``None``.

    A field whose declaration is itself invalid is left to its own check, which
    reports the root cause.
    """
    if not has_valid_declaration(field):
        return None
    if field.type == MEMORY_FIELD_TYPE_CATEGORICAL and value is not None:
        if is_declared_enum_member(value, field):
            return None
        return _not_a_declared_value(field)
    _fitted, reason = fit_to_field_type(value, field)
    return reason


def validate_set_memory_steps_respect_writable_by(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Fail when a ``set_memory`` step writes a ``writable_by`` project field.

    Mirrors train-time tool AST checks and runtime
    :meth:`~rasa.mantle.memory.manager.MemoryManager.set` enforcement for
    literal ``memory.set`` calls.
    """
    findings: list[ValidationFinding] = []
    for write in _set_memory_writes(skill_catalog):
        owner_fields = set(write.skill.memory.definition.all_fields())
        target_field = resolve_project_field_for_memory_key(
            write.entry_name,
            owner_fields=owner_fields,
            project_memory=project_memory,
        )
        if target_field is None:
            continue
        field_name, field = target_field
        locked_write = unavailable_condition_write_finding(
            field_name,
            locked_fields=skill_catalog.locked_condition_fields,
            location=(
                f"Set-memory step {write.step.id!r} in skill "
                f"{write.skill.id!r} (target {write.target.target_id!r}, "
                f"{write.location})"
            ),
        )
        if locked_write is not None:
            findings.append(locked_write)
            continue
        if not field.writable_by or write.skill.id in field.writable_by:
            continue
        findings.append(
            ValidationFinding(
                code=_SET_MEMORY_SKILL_NOT_IN_WRITABLE_BY_CODE,
                message=(
                    f"Set-memory step {write.step.id!r} in skill "
                    f"{write.skill.id!r} (target {write.target.target_id!r}, "
                    f"{write.location}) writes project memory field "
                    f"{field_name!r} via key {write.entry_name!r}, but "
                    f"writable_by allows only {list(field.writable_by)!r}. "
                    "Run the write from a listed skill or remove writable_by."
                ),
            )
        )
    return findings


def validate_set_memory_values_fit_declared_types(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Fail when a ``set_memory`` step writes a value its field's schema rejects.

    :meth:`~rasa.mantle.memory.manager.MemoryManager.set` rejects a value that
    does not fit the field's declared ``type`` or ``enum_values``, which would
    stop the skill mid-conversation. ``set_memory`` values are literals, so the
    same check runs here at load time. An authored ``categorical`` value must
    name a declared value exactly. Keys that resolve to no declared field are
    left to :func:`validate_memory_declarations`.

    Args:
        skill_catalog: The loaded skill catalog (project skills).
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        ``set_memory`` value that does not fit its field. Empty when all fit.
    """
    findings: list[ValidationFinding] = []
    for write in _set_memory_writes(skill_catalog):
        field = _set_memory_target_field(
            write.entry_name, write.skill.memory.definition.all_fields(), project_memory
        )
        if field is None:
            continue
        reason = authored_value_mismatch(write.value, field)
        if reason is None:
            continue
        findings.append(
            ValidationFinding(
                code=_SET_MEMORY_VALUE_TYPE_CODE,
                message=(
                    f"Set-memory step {write.step.id!r} in skill "
                    f"{write.skill.id!r} ({write.location}) writes "
                    f"{write.value!r} to {write.entry_name!r}, which {reason}."
                ),
            )
        )
    return findings


class _SetMemoryWrite(NamedTuple):
    """One ``entry: value`` pair of a ``set_memory`` step, with where it sits."""

    skill: Skill
    target: ResolvedActivationTarget
    step: SetMemoryStep
    entry_name: str
    value: object

    @property
    def location(self) -> str:
        """Return the file the step comes from, else the owning skill."""
        return self.target.file_path or f"skill {self.skill.id!r}"


def _set_memory_writes(skill_catalog: SkillCatalog) -> Iterator[_SetMemoryWrite]:
    """Yield every key written by a ``set_memory`` step of a project skill."""
    for skill in skill_catalog.skills.values():
        for target in iter_resolved_activation_targets(skill):
            for step in target.steps:
                if isinstance(step, SetMemoryStep):
                    for entry_name, value in step.set_memory.items():
                        yield _SetMemoryWrite(skill, target, step, entry_name, value)


def _set_memory_target_field(
    entry_name: str,
    owner_fields: dict[str, MemoryField],
    project_memory: ProjectMemorySchema,
) -> MemoryField | None:
    """Return the field a ``set_memory`` key writes, skill field first."""
    if entry_name in owner_fields:
        return owner_fields[entry_name]
    project_field = resolve_project_field_for_memory_key(
        entry_name, owner_fields=set(owner_fields), project_memory=project_memory
    )
    return project_field[1] if project_field is not None else None


def _not_a_declared_value(field: MemoryField) -> str:
    """Return the reason for a categorical value outside ``enum_values``."""
    allowed = ", ".join(str(allowed) for allowed in field.enum_values)
    return f"is not one of the declared values: {allowed}"


def validate_initial_values_fit_declared_types(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Fail when a field's ``initial_value`` is not already in its declared type.

    The engine stores ``initial_value`` unconverted when it resets a field and
    compares stored values against it, so ``"0"`` for an ``int`` field would
    stay a string and never equal a written ``0``. Unlike a memory write, a
    value that only fits after conversion is therefore reported, and a
    ``categorical`` value must name a declared value exactly.

    Args:
        skill_catalog: The loaded skill catalog (project skills).
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        skill or project field whose ``initial_value`` does not fit. Empty when
        all fit.
    """
    return [
        _initial_value_finding(subject, field, reason)
        for subject, field in _declared_memory_fields(skill_catalog, project_memory)
        if (reason := _initial_value_mismatch(field)) is not None
    ]


def validate_categorical_enum_values(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Fail when a ``categorical`` field declares no ``enum_values``.

    A categorical with no listed values has no value space, so no write can be
    checked against it. Every skill and project field is covered, because the
    engine rejects writes to such a field.

    Args:
        skill_catalog: The loaded skill catalog (project skills).
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        ``categorical`` field without ``enum_values``. Empty when all declare them.
    """
    return [
        _categorical_enum_finding(subject)
        for subject, field in _declared_memory_fields(skill_catalog, project_memory)
        if lacks_categorical_enum_values(field)
    ]


def validate_memory_field_types(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Fail when a field's ``type`` is not a memory type.

    An unknown name such as ``str`` or a misspelt ``catgorical`` would otherwise
    pass every write unchecked, so the engine refuses those writes too.

    Args:
        skill_catalog: The loaded skill catalog (project skills).
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per field
        whose ``type`` is not one of the memory types. Empty when all are valid.
    """
    return [
        _unknown_type_finding(subject, field.type)
        for subject, field in _declared_memory_fields(skill_catalog, project_memory)
        if not is_known_memory_type(field.type)
    ]


def _declared_memory_fields(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
) -> Iterator[tuple[str, MemoryField]]:
    """Yield each skill and project field with the subject that names it in findings."""
    for skill in skill_catalog.skills.values():
        for name, field in skill.memory.definition.all_fields().items():
            yield f"Skill {skill.id!r} {field.visibility} memory field {name!r}", field
    for name, field in project_memory.fields.items():
        yield f"Project memory field {name!r}", field


def _categorical_enum_finding(subject: str) -> ValidationFinding:
    return ValidationFinding(
        code=_CATEGORICAL_ENUM_REQUIRED_CODE,
        message=(
            f"{subject} has type 'categorical' but declares no enum_values. "
            "List the allowed values under enum_values."
        ),
    )


def _unknown_type_finding(subject: str, type_name: str) -> ValidationFinding:
    known = ", ".join(sorted(MEMORY_FIELD_TYPES))
    return ValidationFinding(
        code=_UNKNOWN_TYPE_CODE,
        message=(
            f"{subject} declares type {type_name!r}, which is not a memory type. "
            f"Use one of: {known}."
        ),
    )


def _initial_value_mismatch(field: MemoryField) -> str | None:
    """Return why *field*'s ``initial_value`` does not fit it unchanged.

    A field whose declaration is itself invalid is left to its own check, which
    reports the root cause.
    """
    if not has_valid_declaration(field):
        return None
    reason = unconverted_type_mismatch(field.initial_value, field)
    if reason is not None and field.type == MEMORY_FIELD_TYPE_CATEGORICAL:
        return _not_a_declared_value(field)
    return reason


def _initial_value_finding(
    subject: str, field: MemoryField, reason: str
) -> ValidationFinding:
    """Build the finding for an ``initial_value`` outside the declared type."""
    return ValidationFinding(
        code=_INITIAL_VALUE_TYPE_CODE,
        message=(
            f"{subject} declares initial_value {field.initial_value!r}, which "
            f"{reason}. Write it in the field's declared type "
            f"({field.type!r}); the engine stores it unconverted."
        ),
    )


def unavailable_condition_write_finding(
    field_name: str,
    *,
    locked_fields: frozenset[str],
    location: str,
) -> ValidationFinding | None:
    """Return a finding when *field_name* is read by an ``unavailable`` condition.

    Such a field is set only from session-start metadata. A skill write could
    turn the condition false mid-session and bring a skill back after requests
    for it were dropped.

    Args:
        field_name: Project field a literal write targets.
        locked_fields: Fields that some skill's ``unavailable`` condition reads.
        location: Where the write is, for the message.

    Returns:
        The finding, or ``None`` when the write is allowed.
    """
    if field_name not in locked_fields:
        return None
    return ValidationFinding(
        code=WRITES_UNAVAILABLE_CONDITION_FIELD_CODE,
        message=(
            f"{location} writes project field {field_name!r}, which a skill's "
            "unavailable condition reads. Remove the write: this field is set "
            "only from session-start metadata. For a fact that changes during "
            "the session, use precondition instead."
        ),
    )


def validate_project_seed_and_initial_value_exclusive(
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Reject project memory fields declaring both ``seed: true`` and ``initial_value``.

    Session-start metadata seeding and declared ``initial_value`` defaults are
    mutually exclusive on the same project field.

    Args:
        project_memory: The project-wide memory schema.

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        project field declaring both ``seed: true`` and a non-``None``
        ``initial_value``. Empty when none do.
    """
    findings: list[ValidationFinding] = []
    for name, field in project_memory.fields.items():
        if not field.seed or field.initial_value is None:
            continue
        findings.append(
            ValidationFinding(
                code=_PROJECT_SEED_AND_INITIAL_VALUE_CODE,
                message=(
                    f"Project memory field {name!r} declares both 'seed: true' "
                    "and 'initial_value', which are mutually exclusive; remove "
                    "either 'seed: true' or 'initial_value'."
                ),
            )
        )
    return findings


def validate_skill_memory_not_seedable(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Reject ``seed: true`` on skill public and private memory fields.

    Session-start metadata seeding only applies to project fields. A skill
    field with ``seed: true`` would be ignored at runtime.

    Args:
        skill_catalog: The loaded skill catalog (project skills).

    Returns:
        One :class:`~rasa.mantle.validation_finding.ValidationFinding` per
        skill field that declares ``seed: true``. Empty when none do.
    """
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        schema = skill.memory.definition
        for name, field in schema.all_fields().items():
            if not field.seed:
                continue
            findings.append(
                ValidationFinding(
                    code=_SKILL_SEED_CODE,
                    message=(
                        f"Skill {skill.id!r} {field.visibility} memory field "
                        f"{name!r} declares seed: true. Session-start metadata "
                        "seeding is project-only; remove seed, or declare the "
                        "field on project memory."
                    ),
                )
            )
    return findings


def validate_default_skill_collect_initial_values(
    skill_catalog: SkillCatalog,
) -> list[ValidationFinding]:
    """Warn when a default skill collect field resets to a non-null initial value.

    Default skills clear declared memory on activation. A non-null
    ``initial_value`` becomes the post-reset slot value, and collect steps
    without ``ask_before_filling`` treat that as already filled and skip the
    ask.
    """
    findings: list[ValidationFinding] = []
    for skill_id, skill in skill_catalog.skills.items():
        if not skill.is_default:
            continue
        for field_name in _collect_fields_skipped_after_reset(skill):
            field = skill.memory.definition.all_fields().get(field_name)
            if field is None or field.initial_value is None:
                continue
            target = _resolved_target_for_collect_field(skill, field_name)
            findings.append(
                _default_skill_collect_initial_value_finding(
                    skill_id,
                    field_name,
                    field,
                    target,
                )
            )
    return findings


def _collect_fields_skipped_after_reset(skill: Skill) -> frozenset[str]:
    """Return collect fields that skip the ask when already at ``initial_value``."""
    skipped: set[str] = set()
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            if isinstance(step, CollectStep) and not step.ask_before_filling:
                skipped.add(step.collect)
    return frozenset(skipped)


def _resolved_target_for_collect_field(
    skill: Skill,
    field_name: str,
) -> ResolvedActivationTarget | None:
    """Return the first resolved target that collects *field_name*, if any."""
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            if isinstance(step, CollectStep) and step.collect == field_name:
                return target
    return None


def _default_skill_collect_initial_value_finding(
    skill_id: str,
    field_name: str,
    field: MemoryField,
    target: ResolvedActivationTarget | None,
) -> ValidationFinding:
    if target is None:
        location = f"skill {skill_id!r}"
    else:
        path = target.file_path or f"skill {skill_id!r}"
        location = f"target {target.target_id!r}, {path}"
    return ValidationFinding(
        code=_DEFAULT_SKILL_COLLECT_INITIAL_VALUE_CODE,
        severity="warning",
        message=(
            f"Default skill {skill_id!r} collect field {field_name!r} declares "
            f"initial_value {field.initial_value!r} without ask_before_filling. "
            "Activation reset restores that value and the collect step will be "
            "skipped. Leave initial_value unset, or set ask_before_filling: true "
            f"on the collect step ({location})."
        ),
    )


def validate_settable_field_descriptions(
    skill_catalog: SkillCatalog,
    project_memory: ProjectMemorySchema | None = None,
    *,
    require_on: SkillCatalog | None = None,
) -> list[ValidationFinding]:
    """Check descriptions on memory fields and note any not shown on ``set_memory``.

    Any project or skill memory field may declare an optional ``description``.
    When one or more fields the model cannot set (project fields or skill
    fields that are neither ``llm_settable`` nor collect-owned) declare a
    non-empty ``description``, a single ``info`` finding is emitted to note
    that those descriptions are not surfaced on ``set_memory``.

    A field the model can set needs one description the model will see. When
    both a memory description and the winning collect-step description are
    present, the collect-step text wins and training warns. That requirement
    and warning apply to skills in ``require_on`` that are not bundled
    defaults. Bundled defaults, including a project override still marked
    default, are only checked for descriptions the model cannot see.

    Whitespace does not count as a description.

    Args:
        skill_catalog: Skills to check for descriptions the model cannot see.
            Training passes project skills plus bundled default skills.
        project_memory: Project-wide memory schema. Omitted when the project
            has no ``memory.yml``.
        require_on: Skills that must have a description when the model can set
            the field. Defaults to ``skill_catalog``. Training passes the
            project's own skills so bundled defaults are not required to add one.

    Returns:
        Findings for missing descriptions on fields the model can set,
        collect-step descriptions that override a memory description, and at
        most one ``info`` finding when non-settable fields declare descriptions.
    """
    findings: list[ValidationFinding] = []
    has_unexposed_description = False
    required_ids = frozenset((require_on or skill_catalog).skills)
    for skill_id, skill in skill_catalog.skills.items():
        collect_owned = skill_catalog.collect_owned_entries.get(skill_id, frozenset())
        for name, field in skill.memory.definition.all_fields().items():
            field_findings, unexposed = _settable_description_findings(
                skill_id,
                skill,
                name,
                field,
                collect_owned,
                require_description=(skill_id in required_ids and not skill.is_default),
            )
            findings.extend(field_findings)
            has_unexposed_description = has_unexposed_description or unexposed
    if project_memory is not None and any(
        nonempty_description(field.description) is not None
        for field in project_memory.fields.values()
    ):
        has_unexposed_description = True
    if has_unexposed_description:
        findings.append(_description_not_exposed_finding())
    return findings


def _settable_description_findings(
    skill_id: str,
    skill: Skill,
    name: str,
    field: MemoryField,
    collect_owned: frozenset[str],
    *,
    require_description: bool,
) -> tuple[list[ValidationFinding], bool]:
    """Return description findings for one memory field and whether it is unexposed."""
    can_set = field.llm_settable or name in collect_owned
    memory_present = nonempty_description(field.description) is not None
    collect_present = (
        nonempty_description(collect_step_descriptions(skill).get(name)) is not None
    )
    resolved = resolved_memory_field_description(skill, name)
    findings: list[ValidationFinding] = []
    if require_description and can_set and resolved is None:
        findings.append(
            _description_required_finding(
                skill_id,
                name,
                blank_collect_step_id=blank_winning_collect_step_id(skill, name),
            )
        )
    if require_description and can_set and memory_present and collect_present:
        findings.append(_collect_description_overrides_finding(skill_id, name))
    return findings, not can_set and memory_present


def _description_not_exposed_finding() -> ValidationFinding:
    return ValidationFinding(
        code=_DESCRIPTION_NOT_EXPOSED_CODE,
        severity="info",
        message=(
            "One or more memory fields that the model cannot set (project fields "
            "or skill fields that are neither llm_settable nor collect-owned) "
            "declare a description. Those descriptions are allowed for "
            "documentation, but are not surfaced to the model on set_memory."
        ),
    )


def _description_required_finding(
    skill_id: str,
    name: str,
    *,
    blank_collect_step_id: str | None = None,
) -> ValidationFinding:
    if blank_collect_step_id is None:
        detail = (
            "Add a description on the memory field, or on the collect step "
            "that fills it."
        )
    else:
        detail = (
            f"Collect step {blank_collect_step_id!r} fills it with a blank "
            "description, which drops an earlier collect-step description. "
            "Add a description on that collect step, or on the memory field."
        )
    return ValidationFinding(
        code=_DESCRIPTION_REQUIRED_CODE,
        message=(
            f"Memory field {name!r} in skill {skill_id!r} can be set by the "
            f"model but has no description. {detail}"
        ),
    )


def _collect_description_overrides_finding(
    skill_id: str, name: str
) -> ValidationFinding:
    return ValidationFinding(
        code=_COLLECT_DESCRIPTION_OVERRIDES_CODE,
        severity="warning",
        message=(
            f"Memory field {name!r} in skill {skill_id!r} declares a "
            "description, but the collect step that fills it also has one. "
            "The collect-step description is the one used wherever the model "
            "sees this field."
        ),
    )


def _undeclared_finding(
    skill_id: str, target: ResolvedActivationTarget, step_id: str, name: str
) -> ValidationFinding:
    """Build the finding for an undeclared memory entry written by a step."""
    location = target.file_path or f"skill {skill_id!r}"
    return ValidationFinding(
        code=_UNDECLARED_MEMORY_CODE,
        message=(
            f"Memory entry {name!r} is written by step {step_id!r} of target "
            f"{target.target_id!r} (skill {skill_id!r}, {location}) but is declared "
            "in no memory.yml. Declare it in the owning skill's memory.yml "
            "or the project memory.yml."
        ),
    )
