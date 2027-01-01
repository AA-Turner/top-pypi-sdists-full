"""PII redaction for ordered-block ``execute_tool`` step arguments."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from rasa.mantle.memory.manager import PROJECT_NAMESPACE
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.prompts.memory_lines import PII_SET_PLACEHOLDER
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.conditions import _try_parse_memory_reference

if TYPE_CHECKING:
    from rasa.mantle.memory.schema import MemoryField


def _memory_field_for_memory_key(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
    reference: str,
) -> MemoryField | None:
    """Return the memory field for a ``<namespace>.<entry>`` memory key."""
    namespace, _, entry = reference.partition(".")
    if not namespace or not entry:
        return None
    if namespace == PROJECT_NAMESPACE:
        return project_memory.fields.get(entry)
    skill = catalog.skill_by_id(namespace)
    if skill is None:
        return None
    return skill.memory.definition.all_fields().get(entry)


def redact_pii_in_execute_step_arguments(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
    scope_skill_id: str | None,
    parameter_map: Mapping[str, Any],
    arguments: Mapping[str, Any],
) -> dict[str, Any]:
    """Replace ``pii: true`` values bound into ordered-block ``execute_tool`` args.

    Resolved ``memory.*`` parameter references and argument names that match a
    skill's declared memory fields are checked. Values land on ``ToolExecuted`` and in
    the replayed tool-call header, so they use :data:`PII_SET_PLACEHOLDER` like
    the memory section rather than tracker redaction tokens.

    Args:
        catalog: Skill catalog for schema lookup.
        project_memory: Shared project memory schema for ``memory.project.*``.
        scope_skill_id: Skill that owns the execute step.
        parameter_map: Authored step ``parameters`` before resolution.
        arguments: Arguments passed to the tool after resolution.

    Returns:
        A shallow copy of *arguments* with private values replaced.
    """
    recorded = dict(arguments)
    scope_skill = catalog.skill_by_id(scope_skill_id) if scope_skill_id else None
    scope_fields = (
        scope_skill.memory.definition.all_fields() if scope_skill is not None else {}
    )
    for name in arguments:
        raw = parameter_map.get(name)
        if isinstance(raw, str):
            memory_key = _try_parse_memory_reference(raw)
            if memory_key is not None:
                field = _memory_field_for_memory_key(
                    catalog, project_memory, memory_key
                )
                if field is not None and field.pii:
                    recorded[name] = PII_SET_PLACEHOLDER
                continue
        field = scope_fields.get(name)
        if field is not None and field.pii:
            recorded[name] = PII_SET_PLACEHOLDER
    return recorded
