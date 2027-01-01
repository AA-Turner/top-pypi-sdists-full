"""Static AST validation of tool memory writes, bypasses, and validation tools."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Mapping

import structlog

from rasa.mantle.memory.field import MemoryField
from rasa.mantle.memory.manager import PROJECT_NAMESPACE, SYSTEM_NAMESPACE
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.memory.validation import (
    authored_value_mismatch,
    resolve_project_field_for_memory_key,
    unavailable_condition_write_finding,
)
from rasa.mantle.memory.validation_tools import (
    MEMORY_VALIDATION_TOOL_PREFIX,
    is_memory_validation_tool,
)
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    skill_settable_entry_names,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.tools.loader import (
    ToolLoadingError,
    load_shared_tools,
    load_tools_for_target,
)
from rasa.mantle.tools.memory_keys import tool_memory_key_scoping_message
from rasa.mantle.tools.validation.files import shared_tool_files, skill_tool_files
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

structlogger = structlog.get_logger()

_UNDECLARED_WRITE_CODE = "mantle.validation.tools.undeclared_memory_write"
# AST: a literal value passed to memory.set that its field's type or enum_values
# would reject at runtime.
_TOOL_MEMORY_VALUE_TYPE_CODE = "mantle.validation.tools.tool_memory_set_value_type"
# AST: literal memory.set targets project.* but tools.py owner skill_id is
# not listed on that field's writable_by (train error).
_TOOL_SETS_PROJECT_FIELD_SKILL_NOT_IN_WRITABLE_BY_CODE = (
    "mantle.validation.tools.tool_sets_project_field_skill_not_in_writable_by"
)
_UNSCOPED_MEMORY_KEY_CODE = "mantle.validation.tools.unscoped_memory_key"
_NON_LITERAL_MEMORY_KEY_WARNING_CODE = "mantle.validation.tools.non_literal_memory_key"
_INVALID_MEMORY_VALIDATION_TOOL_CODE = (
    "mantle.validation.tools.invalid_memory_validation_tool"
)
_MEMORY_SLICE_METHODS = frozenset({"get", "get_declared", "set"})


def validate_tool_memory_writes(
    project_catalog: SkillCatalog,
    project_root: Path,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check literal ``memory.set`` writes in every tool module are declared.

    Args:
        project_catalog: Catalog of the project's own skills (defaults excluded).
        project_root: Directory containing the project's ``skills/`` tree and
            the shared ``tools/`` folder.
        project_memory: The project-wide memory schema.

    Returns:
        One finding per ``<param>.memory.set("<literal>", ...)`` call whose
        entry name is not declared: skill-local modules check the owning
        skill's schema plus the project ``memory.yml``; shared modules check
        the union of every skill's schema plus the project ``memory.yml``.
        Fully-qualified literals (``project.<entry>``, ``<skill_id>.<entry>``)
        use the same writable scopes as runtime ``MemoryManager.set``.
        Project fields with ``writable_by`` must be written only from listed
        skills' tool modules (static check; shared modules cannot satisfy this).
        Literal ``memory.get`` / ``memory.set`` keys must be scoped as
        ``<scope>.<entry>`` (not bare names or ``memory.`` / ``session.`` prefixes).
        A literal value that the
        resolved field's ``type`` or ``enum_values`` would reject is reported
        too, as for a ``set_memory:`` step; a shared module is checked only when
        exactly one declaration of the bare name exists. Dynamically computed
        entry names and values are not checked.
    """
    project_root = Path(project_root)
    skills_root = project_root / MANTLE_SKILLS_DIR
    project_fields = set(project_memory.fields)
    findings: list[ValidationFinding] = []

    declared_by_skill = {
        skill.id: skill.memory.definition.all_fields()
        for skill in project_catalog.skills.values()
    }
    fields_by_skill = {
        skill_id: set(fields) for skill_id, fields in declared_by_skill.items()
    }
    all_skill_fields: set[str] = set()
    for skill_fields in fields_by_skill.values():
        all_skill_fields |= skill_fields

    for skill in project_catalog.skills.values():
        for tools_path in skill_tool_files(skills_root / skill.id):
            relative_path = tools_path.relative_to(project_root)
            findings.extend(_unscoped_memory_access_findings(relative_path, tools_path))
            findings.extend(
                _non_literal_memory_access_warnings(relative_path, tools_path)
            )
            findings.extend(
                _undeclared_write_findings(
                    tools_path,
                    project_root,
                    owner_skill_id=skill.id,
                    owner_fields=fields_by_skill[skill.id],
                    project_fields=project_fields,
                    fields_by_skill=fields_by_skill,
                )
            )
            findings.extend(
                _findings_for_tool_sets_project_field_outside_writable_by(
                    tools_path,
                    project_root,
                    owner_skill_id=skill.id,
                    owner_fields=fields_by_skill[skill.id],
                    project_memory=project_memory,
                    locked_fields=project_catalog.locked_condition_fields,
                )
            )
            findings.extend(
                _tool_value_type_findings(
                    tools_path,
                    project_root,
                    owner_skill_id=skill.id,
                    declared_by_skill=declared_by_skill,
                    project_memory=project_memory,
                )
            )

    for tools_path in shared_tool_files(project_root):
        relative_path = tools_path.relative_to(project_root)
        findings.extend(_unscoped_memory_access_findings(relative_path, tools_path))
        findings.extend(_non_literal_memory_access_warnings(relative_path, tools_path))
        findings.extend(
            _undeclared_write_findings(
                tools_path,
                project_root,
                owner_skill_id=None,
                owner_fields=all_skill_fields,
                project_fields=project_fields,
                fields_by_skill=fields_by_skill,
            )
        )
        findings.extend(
            _findings_for_tool_sets_project_field_outside_writable_by(
                tools_path,
                project_root,
                owner_skill_id=None,
                owner_fields=all_skill_fields,
                project_memory=project_memory,
                locked_fields=project_catalog.locked_condition_fields,
            )
        )
        findings.extend(
            _tool_value_type_findings(
                tools_path,
                project_root,
                owner_skill_id=None,
                declared_by_skill=declared_by_skill,
                project_memory=project_memory,
            )
        )
    return findings


def validate_memory_validation_tools(
    project_catalog: SkillCatalog,
    project_root: Path,
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Check memory validation tools and emit INFO/WARN hints for settable fields."""
    project_root = Path(project_root)
    skills_root = project_root / MANTLE_SKILLS_DIR
    findings: list[ValidationFinding] = []
    project_fields = set(project_memory.fields)

    for skill in project_catalog.skills.values():
        collect_owned = project_catalog.collect_owned_entries.get(skill.id, frozenset())
        settable = skill_settable_entry_names(skill, collect_owned=collect_owned)
        llm_settable = {
            name
            for name, field in skill.memory.definition.all_fields().items()
            if field.llm_settable
        }
        try:
            local_tools = load_tools_for_target(skill.id, skills_root)
        except (ToolLoadingError, ValueError):
            continue

        memory_validation_entries = {
            name[len(MEMORY_VALIDATION_TOOL_PREFIX) :]
            for name in local_tools
            if is_memory_validation_tool(name)
        }
        findings.extend(
            _memory_validation_tool_target_findings(skill, local_tools, settable)
        )
        _log_settable_fields_without_memory_validation_tool(
            skill, llm_settable, memory_validation_entries
        )
        _log_memory_validation_tools_writing_llm_settable(
            skill, skills_root, llm_settable
        )

    try:
        shared_tools = load_shared_tools(project_root)
    except (ToolLoadingError, ValueError):
        shared_tools = {}
    declared_owners, settable_owners = _skill_field_owners(project_catalog)
    findings.extend(
        _shared_memory_validation_tool_target_findings(
            shared_tools,
            project_fields,
            declared_owners,
            settable_owners,
        )
    )
    return findings


def _skill_field_owners(
    project_catalog: SkillCatalog,
) -> tuple[dict[str, set[str]], dict[str, set[str]]]:
    """Return declared owners and settable owners for skill memory entries.

    A memory validation tool runs only for an ``llm_settable`` or
    collect-owned entry, so a declared field outside that set cannot be a
    move target.
    """
    declared: dict[str, set[str]] = {}
    settable: dict[str, set[str]] = {}
    for skill in project_catalog.skills.values():
        collect_owned = project_catalog.collect_owned_entries.get(skill.id, frozenset())
        settable_names = skill_settable_entry_names(skill, collect_owned=collect_owned)
        for name in skill.memory.definition.all_fields():
            declared.setdefault(name, set()).add(skill.id)
        for name in settable_names:
            settable.setdefault(name, set()).add(skill.id)
            declared.setdefault(name, set()).add(skill.id)
    return declared, settable


def _shared_memory_validation_tool_target_findings(
    shared_tools: Mapping[str, object],
    project_fields: set[str],
    declared_owners: Mapping[str, set[str]],
    settable_owners: Mapping[str, set[str]],
) -> list[ValidationFinding]:
    """Flag shared memory validation tools that cannot fire.

    Shared ``run_after_setting_*`` tools used to target LLM-settable project
    fields. Project fields are never LLM-settable, so a shared tool named
    after a project field never runs. Shared tools named after skill fields
    are also invalid: skill settable writes run skill-local tools.
    """
    findings: list[ValidationFinding] = []
    for tool_name in sorted(shared_tools):
        if not is_memory_validation_tool(tool_name):
            continue
        entry_name = tool_name[len(MEMORY_VALIDATION_TOOL_PREFIX) :]
        findings.append(
            ValidationFinding(
                code=_INVALID_MEMORY_VALIDATION_TOOL_CODE,
                message=_shared_memory_validation_tool_message(
                    tool_name,
                    entry_name,
                    project_fields=project_fields,
                    declared_owners=declared_owners,
                    settable_owners=settable_owners,
                ),
            )
        )
    return findings


def _shared_memory_validation_tool_message(
    tool_name: str,
    entry_name: str,
    *,
    project_fields: set[str],
    declared_owners: Mapping[str, set[str]],
    settable_owners: Mapping[str, set[str]],
) -> str:
    """Explain why a shared memory validation tool cannot run."""
    if entry_name in project_fields:
        return (
            f"Shared memory validation tool {tool_name!r} targets project "
            f"field {entry_name!r}. Project fields are not LLM-writable, so "
            f"this tool never runs. Write the project field from a "
            f"skill-field memory validation tool or another tool instead; "
            f"remove {tool_name!r}."
        )
    settable = settable_owners.get(entry_name)
    if settable:
        return (
            f"Shared memory validation tool {tool_name!r} targets skill field "
            f"{entry_name!r}{_skill_owner_phrase(settable)}. Skill writes run "
            f"a skill-local memory validation tool, so move {tool_name!r} "
            f"into {_move_destination(settable)}."
        )
    declared = declared_owners.get(entry_name)
    if declared:
        return (
            f"Shared memory validation tool {tool_name!r} targets skill field "
            f"{entry_name!r}{_skill_owner_phrase(declared)}, which is not "
            f"settable. A memory validation tool runs only after an "
            f"llm_settable or collect-owned write, so this tool cannot run. "
            f"Remove {tool_name!r}."
        )
    return (
        f"Shared memory validation tool {tool_name!r} targets {entry_name!r}, "
        f"which is not a declared memory field. Remove {tool_name!r}, or name "
        f"it after a settable skill field and put it in that skill."
    )


def _move_destination(owners: set[str]) -> str:
    """Name where a shared memory validation tool should move."""
    if len(owners) == 1:
        return "that skill"
    names = ", ".join(repr(name) for name in sorted(owners))
    return f"skills {names}"


def _skill_owner_phrase(owners: set[str]) -> str:
    """Format the skills that declare a field named by a shared tool."""
    names = ", ".join(repr(name) for name in sorted(owners))
    if len(owners) == 1:
        return f" on skill {names}"
    return f" on skills {names}"


def _memory_validation_tool_target_findings(
    skill: Skill,
    local_tools: Mapping[str, object],
    settable: set[str],
) -> list[ValidationFinding]:
    """Return a finding for each memory validation tool targeting a non-settable entry.

    A ``run_after_setting_<entry>`` tool is only meaningful when ``<entry>`` is
    itself settable (``llm_settable`` or collect-owned): the runtime runs the
    tool right after that entry is written. A tool naming anything else can
    never fire, so it is almost certainly a typo or a stale name and is flagged.
    """
    findings: list[ValidationFinding] = []
    for tool_name in sorted(local_tools):
        if not is_memory_validation_tool(tool_name):
            continue
        entry_name = tool_name[len(MEMORY_VALIDATION_TOOL_PREFIX) :]
        if entry_name not in settable:
            findings.append(
                ValidationFinding(
                    code=_INVALID_MEMORY_VALIDATION_TOOL_CODE,
                    message=(
                        f"Memory validation tool {tool_name!r} in skill "
                        f"{skill.id!r} must target a settable memory entry "
                        f"(llm_settable or collect-owned), but {entry_name!r} "
                        f"is not in the settable set for this skill."
                    ),
                )
            )
    return findings


def _log_settable_fields_without_memory_validation_tool(
    skill: Skill,
    llm_settable: set[str],
    memory_validation_entries: set[str],
) -> None:
    """Emit one INFO hint per skill for settable fields without validation tools.

    Not an error — such fields are written directly with no validation or side
    effects — but surfacing them helps an author notice tools they meant to add.
    One log per skill keeps train output readable when many fields are direct-write.
    """
    missing = sorted(llm_settable - memory_validation_entries)
    if not missing:
        return
    field_list = ", ".join(missing)
    structlogger.info(
        "mantle.validation.settable_field.no_memory_validation_tool",
        event_info=(
            f"Skill {skill.id!r} declares {len(missing)} llm_settable field(s) "
            f"with no memory validation tool — direct writes only: {field_list}."
        ),
        skill_id=skill.id,
        entry_names=missing,
        field_count=len(missing),
    )


def _log_memory_validation_tools_writing_llm_settable(
    skill: Skill,
    skills_root: Path,
    llm_settable: set[str],
) -> None:
    """Warn once per skill when validation tools write ``llm_settable`` fields.

    Memory validation tools should derive *non-settable* fields; writing a
    settable field from one risks clobbering the user-provided value that just
    triggered the tool, so each such write is flagged for review. One WARNING
    per skill lists every hit so train stays readable.
    """
    hits: list[tuple[str, str, int]] = []
    project_root = skills_root.parent
    for tools_path in skill_tool_files(skills_root / skill.id):
        for entry_name, line_number in _memory_set_literals(
            tools_path, only_in_memory_validation_tools=True
        ):
            namespace, _, field_name = entry_name.partition(".")
            if (
                not field_name
                or namespace != skill.id
                or field_name not in llm_settable
            ):
                continue
            try:
                logged_path = str(tools_path.relative_to(project_root))
            except ValueError:
                logged_path = str(tools_path)
            hits.append((field_name, logged_path, line_number))

    if not hits:
        return

    field_names = sorted({field_name for field_name, _, _ in hits})
    detail = "; ".join(
        f"{field_name} at line {line_number} in {Path(path).name}"
        for field_name, path, line_number in hits
    )
    structlogger.warning(
        "mantle.validation.memory_validation_tool.writes_llm_settable_field",
        event_info=(
            f"Memory validation tool(s) for skill {skill.id!r} write "
            f"{len(field_names)} llm_settable field(s) ({', '.join(field_names)}). "
            f"Prefer writing derived, non-settable fields from memory "
            f"validation tools. Details: {detail}."
        ),
        skill_id=skill.id,
        entry_names=field_names,
        field_count=len(field_names),
        writes=[
            {"entry_name": f"{skill.id}.{field}", "path": path, "line": line}
            for field, path, line in hits
        ],
    )


def _findings_for_tool_sets_project_field_outside_writable_by(
    tools_path: Path,
    project_root: Path,
    *,
    owner_skill_id: str | None,
    owner_fields: set[str],
    project_memory: ProjectMemorySchema,
    locked_fields: frozenset[str],
) -> list[ValidationFinding]:
    """Fail when a tool ``memory.set`` hits a locked or ``writable_by`` field.

    A field is locked when a skill's ``unavailable`` condition reads it.
    """
    relative_path = tools_path.relative_to(project_root)
    findings: list[ValidationFinding] = []
    for entry_name, line_number in _memory_set_literals(tools_path):
        if tool_memory_key_scoping_message(entry_name) is not None:
            continue
        target = resolve_project_field_for_memory_key(
            entry_name,
            owner_fields=owner_fields,
            project_memory=project_memory,
        )
        if target is None:
            continue
        field_name, field = target
        locked_write = unavailable_condition_write_finding(
            field_name,
            locked_fields=locked_fields,
            location=f"Tool in {relative_path} at line {line_number}",
        )
        if locked_write is not None:
            findings.append(locked_write)
            continue
        if not field.writable_by:
            continue
        if owner_skill_id is not None and owner_skill_id in field.writable_by:
            continue
        findings.append(
            ValidationFinding(
                code=_TOOL_SETS_PROJECT_FIELD_SKILL_NOT_IN_WRITABLE_BY_CODE,
                message=_tool_writable_by_violation_message(
                    relative_path,
                    line_number,
                    field_name,
                    owner_skill_id,
                ),
            )
        )
    return findings


def _tool_writable_by_violation_message(
    relative_path: Path,
    line_number: int,
    field_name: str,
    owner_skill_id: str | None,
) -> str:
    """Return the train message for one ``writable_by`` tool write."""
    location = f"Tool in {relative_path} at line {line_number}"
    if owner_skill_id is None:
        return (
            f"{location} writes project field {field_name!r}. Shared tools "
            "have no owning skill, so they cannot satisfy writable_by."
        )
    return (
        f"{location} writes project field {field_name!r}, but skill "
        f"{owner_skill_id!r} is not in writable_by."
    )


def _unscoped_memory_access_findings(
    relative_path: Path, tools_path: Path
) -> list[ValidationFinding]:
    """Return findings for literal ``memory.get`` / ``set`` keys that are not scoped."""
    findings: list[ValidationFinding] = []
    for method in ("get", "get_declared", "set"):
        for entry_name, line_number in _memory_access_literals(
            tools_path, method=method
        ):
            message = tool_memory_key_scoping_message(entry_name)
            if message is None:
                continue
            findings.append(
                ValidationFinding(
                    code=_UNSCOPED_MEMORY_KEY_CODE,
                    message=(
                        f"Tool in {relative_path} at line {line_number} "
                        f"calls memory.{method}({entry_name!r}, ...). {message}"
                    ),
                )
            )
    return findings


def _non_literal_memory_access_warnings(
    relative_path: Path, tools_path: Path
) -> list[ValidationFinding]:
    """Warn when ``memory.get`` / ``set`` use a non-literal entry name.

    Scoped keys are enforced at runtime; train only verifies string literals.
    """
    findings: list[ValidationFinding] = []
    for method, line_number in _memory_access_non_literal_calls(tools_path):
        findings.append(
            ValidationFinding(
                code=_NON_LITERAL_MEMORY_KEY_WARNING_CODE,
                severity="warning",
                message=(
                    f"Tool in {relative_path} at line {line_number} calls "
                    f"memory.{method}(...) with a non-literal entry name. "
                    "Train cannot verify scoping; use a string literal "
                    "'<skill_id>.<entry>' or 'project.<entry>', or runtime "
                    "may raise when the key is unscoped."
                ),
            )
        )
    return findings


def _undeclared_write_findings(
    tools_path: Path,
    project_root: Path,
    *,
    owner_skill_id: str | None,
    owner_fields: set[str],
    project_fields: set[str],
    fields_by_skill: dict[str, set[str]],
) -> list[ValidationFinding]:
    """Return a finding per undeclared literal ``memory.set`` in *tools_path*."""
    relative_path = tools_path.relative_to(project_root)
    return [
        ValidationFinding(
            code=_UNDECLARED_WRITE_CODE,
            message=(
                f"A tool in {relative_path} writes undeclared memory entry "
                f"{entry_name!r} via memory.set(...) at line {line_number}. "
                "Declare it in the skill's memory.yml or the "
                "project memory.yml, or it will be rejected at runtime."
            ),
        )
        for entry_name, line_number in _memory_set_literals(tools_path)
        if tool_memory_key_scoping_message(entry_name) is None
        and not _is_declared_write(
            entry_name,
            owner_skill_id=owner_skill_id,
            owner_fields=owner_fields,
            project_fields=project_fields,
            fields_by_skill=fields_by_skill,
        )
    ]


def _is_declared_write(
    entry_name: str,
    *,
    owner_skill_id: str | None,
    owner_fields: set[str],
    project_fields: set[str],
    fields_by_skill: dict[str, set[str]],
) -> bool:
    """Return whether a literal ``memory.set`` name is a declared writable entry.

    Unscoped bare names are rejected earlier by
    :func:`_unscoped_memory_access_findings`. ``project.X``
    matches the project schema only. ``{skill_id}.X`` matches that skill's
    schema when the writer is that skill, or any skill when the module is
    shared. Other skills' FQNs in a skill-local module are undeclared.
    Dotted names whose first segment is not ``project``, ``system``, or a
    known skill id are treated as bare names.
    """
    namespace, separator, remainder = entry_name.partition(".")
    if not separator:
        return False
    if namespace == PROJECT_NAMESPACE:
        return remainder in project_fields
    if namespace == SYSTEM_NAMESPACE:
        return False
    skill_fields = fields_by_skill.get(namespace)
    if skill_fields is None:
        return entry_name in owner_fields | project_fields
    if owner_skill_id is not None and namespace != owner_skill_id:
        return False
    return remainder in skill_fields


def _tool_value_type_findings(
    tools_path: Path,
    project_root: Path,
    *,
    owner_skill_id: str | None,
    declared_by_skill: dict[str, dict[str, MemoryField]],
    project_memory: ProjectMemorySchema,
) -> list[ValidationFinding]:
    """Return a finding per literal ``memory.set`` value its field would reject."""
    relative_path = tools_path.relative_to(project_root)
    findings: list[ValidationFinding] = []
    for entry_name, call in _memory_set_calls(tools_path):
        field = _written_field(
            entry_name,
            owner_skill_id=owner_skill_id,
            declared_by_skill=declared_by_skill,
            project_memory=project_memory,
        )
        found, value = _literal_value(call)
        if field is None or not found:
            continue
        reason = authored_value_mismatch(value, field)
        if reason is None:
            continue
        findings.append(
            ValidationFinding(
                code=_TOOL_MEMORY_VALUE_TYPE_CODE,
                message=(
                    f"A tool in {relative_path} writes {value!r} to "
                    f"{entry_name!r} via memory.set(...) at line {call.lineno}, "
                    f"which {reason}."
                ),
            )
        )
    return findings


def _written_field(
    entry_name: str,
    *,
    owner_skill_id: str | None,
    declared_by_skill: dict[str, dict[str, MemoryField]],
    project_memory: ProjectMemorySchema,
) -> MemoryField | None:
    """Return the field a literal ``memory.set`` name writes, if it is certain.

    Resolves like runtime :meth:`MemoryManager.set`: ``project.X`` is project
    memory, ``<skill_id>.X`` that skill's field (a skill-local module may name
    only its own skill), and a bare name the owning skill's field before the
    project's. A shared module has no owning skill, so a bare name resolves
    only when exactly one skill or project field has it; otherwise the active
    skill decides at runtime and the write is not checked. Undeclared names are
    reported by their own check.
    """
    namespace, separator, remainder = entry_name.partition(".")
    if separator and namespace == SYSTEM_NAMESPACE:
        return None
    if separator and namespace == PROJECT_NAMESPACE:
        return project_memory.fields.get(remainder)
    if separator and namespace in declared_by_skill:
        if owner_skill_id is not None and namespace != owner_skill_id:
            return None
        return declared_by_skill[namespace].get(remainder)
    project_field = project_memory.fields.get(entry_name)
    if owner_skill_id is not None:
        owner_field = declared_by_skill.get(owner_skill_id, {}).get(entry_name)
        return owner_field if owner_field is not None else project_field
    candidates = [
        fields[entry_name]
        for fields in declared_by_skill.values()
        if entry_name in fields
    ]
    if project_field is not None:
        candidates.append(project_field)
    return candidates[0] if len(candidates) == 1 else None


def _literal_value(call: ast.Call) -> tuple[bool, object]:
    """Return ``(True, value)`` for a literal written value, else ``(False, None)``."""
    argument = _value_argument(call)
    if argument is None:
        return False, None
    try:
        return True, ast.literal_eval(argument)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False, None


def _memory_set_literals(
    tools_path: Path,
    *,
    only_in_memory_validation_tools: bool = False,
) -> list[tuple[str, int]]:
    """Return literal ``memory.set`` keys (see :func:`_memory_access_literals`)."""
    return _memory_access_literals(
        tools_path,
        method="set",
        only_in_memory_validation_tools=only_in_memory_validation_tools,
    )


def _memory_access_literals(
    tools_path: Path,
    *,
    method: str,
    only_in_memory_validation_tools: bool = False,
) -> list[tuple[str, int]]:
    """Return ``(entry_name, line_number)`` for literal ``memory.<method>`` calls.

    Matches ``<name>.memory.<method>(...)`` calls whose receiver ``<name>`` is a
    parameter of the nearest enclosing function — the shape of a
    ``ToolContext`` argument (e.g. ``context.memory.set(...)``). Restricting to
    parameters avoids false positives on unrelated clients such as a
    module-level ``redis_client.memory.set("cache_ttl", 300)``. Remaining
    limitation: a non-context object *passed as a parameter* still matches.

    When *only_in_memory_validation_tools* is ``True``, only ``set`` on memory
    validation tools is returned (``run_after_setting_*``).

    The entry name is taken from the first positional argument or the
    ``entry=`` keyword (the runtime API's parameter name), when it is a string
    literal. Non-literal entry names are skipped (they cannot be resolved
    statically). A file that fails to parse yields no results; its import error
    is surfaced separately by :func:`validate_tool_references`.
    """
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []

    parent_by_node = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }

    literals: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == method):
            continue
        memory_attr = func.value
        if not (
            isinstance(memory_attr, ast.Attribute) and memory_attr.attr == "memory"
        ):
            continue
        receiver = memory_attr.value
        if not isinstance(receiver, ast.Name):
            continue
        if receiver.id not in _enclosing_function_parameters(node, parent_by_node):
            continue
        if only_in_memory_validation_tools:
            if method != "set":
                continue
            enclosing = _enclosing_function(node, parent_by_node)
            if enclosing is None or not is_memory_validation_tool(enclosing.name):
                continue
        entry_argument = _entry_argument(node)
        if isinstance(entry_argument, ast.Constant) and isinstance(
            entry_argument.value, str
        ):
            literals.append((entry_argument.value, node.lineno))
    return literals


def _memory_access_non_literal_calls(
    tools_path: Path,
) -> list[tuple[str, int]]:
    """Return ``(method, line_number)`` for ``memory.<method>`` with dynamic keys."""
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []

    parent_by_node = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }

    calls: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr in _MEMORY_SLICE_METHODS):
            continue
        memory_attr = func.value
        if not (
            isinstance(memory_attr, ast.Attribute) and memory_attr.attr == "memory"
        ):
            continue
        receiver = memory_attr.value
        if not isinstance(receiver, ast.Name):
            continue
        if receiver.id not in _enclosing_function_parameters(node, parent_by_node):
            continue
        entry_argument = _entry_argument(node)
        if entry_argument is None:
            continue
        if isinstance(entry_argument, ast.Constant) and isinstance(
            entry_argument.value, str
        ):
            continue
        # ``set(collected, …)`` is common after a collect step; scope is unknowable.
        # ``get(name)`` has the same limitation but we still warn so authors notice.
        if func.attr == "set" and isinstance(entry_argument, ast.Name):
            continue
        calls.append((func.attr, node.lineno))
    return calls


def _memory_set_calls(
    tools_path: Path,
    *,
    only_in_memory_validation_tools: bool = False,
) -> list[tuple[str, ast.Call]]:
    """Return ``(entry_name, call)`` for ``memory.set`` calls with a literal name.

    See :func:`_memory_access_literals` for which calls match. Returns the AST
    call node so callers can inspect the written value.
    """
    try:
        tree = ast.parse(tools_path.read_text(encoding="utf-8"))
    except (SyntaxError, ValueError, OSError):
        return []

    parent_by_node = {
        child: parent
        for parent in ast.walk(tree)
        for child in ast.iter_child_nodes(parent)
    }

    literals: list[tuple[str, ast.Call]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if not (isinstance(func, ast.Attribute) and func.attr == "set"):
            continue
        memory_attr = func.value
        if not (
            isinstance(memory_attr, ast.Attribute) and memory_attr.attr == "memory"
        ):
            continue
        receiver = memory_attr.value
        if not isinstance(receiver, ast.Name):
            continue
        if receiver.id not in _enclosing_function_parameters(node, parent_by_node):
            continue
        if only_in_memory_validation_tools:
            enclosing = _enclosing_function(node, parent_by_node)
            if enclosing is None or not is_memory_validation_tool(enclosing.name):
                continue
        entry_argument = _entry_argument(node)
        if isinstance(entry_argument, ast.Constant) and isinstance(
            entry_argument.value, str
        ):
            literals.append((entry_argument.value, node))
    return literals


def _entry_argument(call: ast.Call) -> ast.expr | None:
    """Return the expression holding the entry name of a ``memory.set`` call."""
    if call.args:
        return call.args[0]
    for keyword in call.keywords:
        if keyword.arg == "entry":
            return keyword.value
    return None


def _value_argument(call: ast.Call) -> ast.expr | None:
    """Return the expression holding the value of a ``memory.set`` call."""
    if len(call.args) > 1:
        return call.args[1]
    for keyword in call.keywords:
        if keyword.arg == "value":
            return keyword.value
    return None


def _enclosing_function(
    node: ast.AST, parent_by_node: dict[ast.AST, ast.AST]
) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    """Return the nearest enclosing function definition of *node*, if any."""
    current = parent_by_node.get(node)
    while current is not None:
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return current
        current = parent_by_node.get(current)
    return None


def _enclosing_function_parameters(
    node: ast.AST, parent_by_node: dict[ast.AST, ast.AST]
) -> set[str]:
    """Return the parameter names of the nearest enclosing function definition."""
    current = _enclosing_function(node, parent_by_node)
    if current is None:
        return set()
    arguments = current.args
    return {
        arg.arg
        for arg in (
            *arguments.posonlyargs,
            *arguments.args,
            *arguments.kwonlyargs,
            *([arguments.vararg] if arguments.vararg is not None else []),
            *([arguments.kwarg] if arguments.kwarg is not None else []),
        )
    }
