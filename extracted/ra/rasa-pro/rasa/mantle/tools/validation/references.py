"""Static validation of tool references, button sources, schemas, and MCP fields."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Mapping, Optional

from rasa.exceptions import ValidationError as RasaValidationError
from rasa.mantle.config.mcp import load_integration_mcp_servers
from rasa.mantle.content.response_references import skills_referencing_responses
from rasa.mantle.llm.custom_tool_schemas import llm_offerable_tool_funcs
from rasa.mantle.llm.tool_names import (
    FRAMEWORK_TOOL_NAMES,
    TURN_CONTROL_EXECUTE_TOOL_NAMES,
)
from rasa.mantle.memory.manager import memory_name_is_readable
from rasa.mantle.memory.schema import ProjectMemorySchema
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    iter_resolved_activation_targets,
    llm_facing_instruction_texts,
)
from rasa.mantle.skills.conditions import is_confirmation_gate_active
from rasa.mantle.skills.prose_at_tokens import COMPLETE_PROSE_TOOL_REF_PATTERN
from rasa.mantle.skills.skill import Skill
from rasa.mantle.skills.steps import ExecuteStep
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.tools.execute_step_argument_check import (
    execute_step_literal_argument_findings,
)
from rasa.mantle.tools.loader import (
    TOOLS_DIR_NAME,
    TOOLS_FILE_NAME,
    ToolLoadingError,
    load_shared_tools,
    load_tools_for_skill_catalog,
    load_tools_for_target,
)
from rasa.mantle.tools.mcp_import_spec import (
    MCPToolPattern,
    mcp_server_id_for_import,
    try_parse_mcp_tool_import,
    try_parse_mcp_tool_pattern,
)
from rasa.mantle.tools.memory_keys import tool_memory_key_scoping_message
from rasa.mantle.tools.parameter_schema_check import (
    tool_parameter_schema_findings,
)
from rasa.mantle.tools.validation.files import (
    ToolFuncs,
    load_validation_tool_funcs,
)
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.exceptions import RasaException
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

if TYPE_CHECKING:
    from rasa.mantle.content.responses import ResponseRegistry
    from rasa.mantle.content.validation import ParsedResponseFile

# Retired LLM tool names still allowed as ``@tool.<name>`` prose references.
_LEGACY_FRAMEWORK_PROSE_TOOL_ALIASES: frozenset[str] = frozenset({"set_memory"})

_UNRESOLVED_TOOL_CODE = "mantle.validation.tools.unresolved_tool"
_IMPORT_FAILED_CODE = "mantle.validation.tools.import_failed"
_RESERVED_NAME_CODE = "mantle.validation.tools.reserved_name"
UNKNOWN_BUTTON_SOURCE_TOOL_CODE = (
    "mantle.validation.response.unknown_button_source_tool"
)
MCP_BUTTON_SOURCE_TOOL_CODE = "mantle.validation.response.mcp_button_source_tool"
CONFIRMING_BUTTON_SOURCE_TOOL_CODE = (
    "mantle.validation.response.confirming_button_source_tool"
)
UNBOUND_BUTTON_SOURCE_CODE = "mantle.validation.response.unbound_button_source"
UNKNOWN_FROM_MEMORY_FIELD_CODE = "mantle.validation.mcp.unknown_from_memory_field"
_UNSCOPED_FROM_MEMORY_FIELD_CODE = "mantle.validation.mcp.unscoped_from_memory_field"


def validate_button_source_tools(
    catalog: SkillCatalog,
    parsed_response_files: Iterable["ParsedResponseFile"],
    project_root: Path,
    *,
    project_skill_ids: frozenset[str] | None = None,
    tool_funcs: Optional[ToolFuncs] = None,
) -> list[ValidationFinding]:
    """Validate that every button source is a non-confirming local tool.

    Pass *tool_funcs* when the caller has loaded the tools already.
    """
    parsed_response_files = tuple(parsed_response_files)
    if not any(
        variant.button_source is not None
        for parsed_file in parsed_response_files
        for registered in parsed_file.registry.responses.values()
        for variant in registered.variants
    ):
        return []

    project_root = Path(project_root)
    if tool_funcs is None:
        try:
            tool_funcs = load_tools_for_skill_catalog(
                catalog,
                project_root / MANTLE_SKILLS_DIR,
                defaults_skills_root=Path(__file__).resolve().parents[2]
                / "builtin_skills",
            )
        except ToolLoadingError as import_error:
            return [
                ValidationFinding(code=_IMPORT_FAILED_CODE, message=str(import_error))
            ]
        except ValueError as reserved_name_error:
            return [
                ValidationFinding(
                    code=_RESERVED_NAME_CODE,
                    message=str(reserved_name_error),
                )
            ]

    skills_by_response = skills_referencing_responses(catalog)
    findings: list[ValidationFinding] = []
    for parsed_file in parsed_response_files:
        for response_name, registered in parsed_file.registry.responses.items():
            observing_skills = _button_source_observing_skills(
                parsed_file,
                response_name,
                skills_by_response,
            )
            if project_skill_ids is not None and parsed_file.skill_id is None:
                observing_skills = frozenset(
                    skill_id
                    for skill_id in observing_skills
                    if skill_id in project_skill_ids
                )
            for variant_index, variant in enumerate(registered.variants):
                source = variant.button_source
                if source is None:
                    continue
                location = _button_source_location(
                    parsed_file.path,
                    response_name,
                    variant_index,
                )
                if not observing_skills:
                    findings.append(
                        ValidationFinding(
                            code=UNBOUND_BUTTON_SOURCE_CODE,
                            message=(
                                f"{location} uses button source {source!r}, but no "
                                "skill references this project-level response."
                            ),
                        )
                    )
                    continue
                for skill_id in sorted(observing_skills):
                    findings.extend(
                        _button_source_tool_findings(
                            catalog,
                            tool_funcs,
                            skill_id=skill_id,
                            source=source,
                            location=location,
                        )
                    )
    return findings


def validate_tool_parameter_schemas(
    catalog: SkillCatalog,
    project_root: Path,
    response_registry: ResponseRegistry,
    *,
    tool_funcs: Optional[ToolFuncs] = None,
) -> list[ValidationFinding]:
    """Reject a tool parameter whose annotation cannot be described to the LLM.

    Only tools the LLM can be offered are checked; tools the engine runs itself
    never get a schema. Pass *tool_funcs* when the caller has loaded the tools.
    """
    if tool_funcs is None:
        tool_funcs = load_validation_tool_funcs(catalog, project_root)
    if tool_funcs is None:
        return []
    return tool_parameter_schema_findings(
        llm_offerable_tool_funcs(catalog, tool_funcs, response_registry)
    )


def validate_execute_step_literal_arguments(
    catalog: SkillCatalog,
    project_root: Path,
    *,
    tool_funcs: Optional[ToolFuncs] = None,
) -> list[ValidationFinding]:
    """Check execute-step literals against the tool schemas, without conversion.

    Pass *tool_funcs* when the caller has loaded the tools already.
    """
    if tool_funcs is None:
        tool_funcs = load_validation_tool_funcs(catalog, project_root)
    if tool_funcs is None:
        return []
    return execute_step_literal_argument_findings(catalog, tool_funcs)


def validate_tool_references(
    project_catalog: SkillCatalog,
    project_root: Path,
) -> list[ValidationFinding]:
    """Check every referenced tool resolves the way the runtime resolves it.

    This includes ``@tool.<name>`` references in ``skill.md`` prose. A skill's
    available tools are its skill-local ``@tool`` functions overlaid on the
    shared agent-root tools it declares (the same scoping the runtime's
    ``load_tools_for_skill_catalog`` applies), plus the bare names of its
    declared MCP imports. A bundled execute-only name such as ``record_handoff``
    is valid only as an ``execute_tool`` step.

    Args:
        project_catalog: Catalog of the project's own skills (defaults excluded).
        project_root: Directory containing the project's ``skills/`` tree and
            the shared ``tools/`` folder.

    Returns:
        One finding per referenced tool name that no source provides. When a
        tool module fails to import, a single finding reports the import error
        instead of a per-tool finding for everything it defines; unresolved
        findings that a failed shared ``tools/`` folder might explain are
        suppressed to avoid noise. Empty when all references resolve.
    """
    project_root = Path(project_root)
    skills_root = project_root / MANTLE_SKILLS_DIR
    findings: list[ValidationFinding] = []

    shared_tools, shared_load_failed = _load_shared_tools_findings(
        project_root, findings
    )

    for skill in project_catalog.skills.values():
        referenced = _referenced_tool_names(skill)
        prose_references = _prose_tool_reference_names(skill)
        builder_references = _builder_tool_reference_names(skill)
        try:
            local_tools = load_tools_for_target(skill.id, skills_root)
        except ToolLoadingError as import_error:
            findings.append(
                ValidationFinding(
                    code=_IMPORT_FAILED_CODE,
                    message=(
                        f"{import_error} None of the tools of skill "
                        f"{skill.id!r} can be loaded until the import error "
                        "is fixed."
                    ),
                )
            )
            continue
        except ValueError as reserved_name_error:
            findings.append(
                ValidationFinding(
                    code=_RESERVED_NAME_CODE,
                    message=str(reserved_name_error),
                )
            )
            continue
        if not referenced:
            continue

        declared = project_catalog.declared_tool_names(skill.id)
        builder_available = (
            set(local_tools)
            | (set(shared_tools) & declared)
            | _mcp_imported_tool_names(skill)
        )
        unresolved = referenced - builder_available
        # Engine framework tools are valid only as ``@tool.<name>`` prose tokens.
        unresolved -= (
            prose_references & set(FRAMEWORK_TOOL_NAMES)
        ) - builder_references
        unresolved -= (
            prose_references & _LEGACY_FRAMEWORK_PROSE_TOOL_ALIASES
        ) - builder_references
        unresolved -= _accepted_execute_only_names(
            skill,
            referenced=referenced,
        )
        unresolved -= _accepted_turn_control_execute_names(
            skill,
            referenced=referenced,
        )
        if shared_load_failed:
            # A declared name could have come from the unloadable shared
            # folder — the import_failed finding already covers it.
            unresolved -= declared
        import_patterns = _mcp_import_patterns(skill)
        for name in sorted(unresolved):
            prose_context = " in instruction prose" if name in prose_references else ""
            findings.append(
                ValidationFinding(
                    code=_UNRESOLVED_TOOL_CODE,
                    message=(
                        f"Skill {skill.id!r} references tool {name!r}"
                        f"{prose_context}, but it is not visible while this skill "
                        "is active: it is neither provided by a declared MCP import "
                        "nor by a "
                        "matching @tool function in "
                        f"{MANTLE_SKILLS_DIR}/{skill.id}/{TOOLS_FILE_NAME}, "
                        f"{MANTLE_SKILLS_DIR}/{skill.id}/{TOOLS_DIR_NAME}/, or the "
                        f"declared shared {TOOLS_DIR_NAME}/ folder. Add the "
                        "tool function (its name must match the reference) or "
                        "remove the reference."
                        f"{_pattern_import_hint(name, import_patterns)}"
                    ),
                )
            )
    return findings


def validate_mcp_from_memory_fields(
    catalog: SkillCatalog,
    project_memory: ProjectMemorySchema,
    project_root: Path,
) -> list[ValidationFinding]:
    """Return findings for ``from_memory`` fields a skill cannot resolve.

    Each skill that imports a concrete tool or a pattern from the server must
    be able to read the field (its own memory, project memory, or a readable
    qualified name). A pattern records the server id only; the names it will
    admit are unknown here. A server no skill imports is skipped. Malformed
    ``integrations.yml`` is reported by the integrations check, not here.

    Args:
        catalog: Skills visible at runtime, including bundled defaults.
        project_memory: Project ``memory.yml`` schema.
        project_root: Directory containing ``integrations.yml``.

    Returns:
        One finding per unknown field on each importing skill.
    """
    try:
        settings = load_integration_mcp_servers(project_root)
    except (RasaException, RasaValidationError):
        # Malformed ``mcp_servers`` is reported by the integrations check.
        return []
    if settings is None:
        return []

    importers: dict[str, set[str]] = {}
    for skill in catalog.skills.values():
        for name in skill.import_tool_names:
            try:
                server_id = mcp_server_id_for_import(name)
            except ValueError:
                continue
            if server_id is None:
                continue
            importers.setdefault(skill.id, set()).add(server_id)

    findings: list[ValidationFinding] = []
    for server in settings.servers.values():
        meta_map = server.meta_map
        if meta_map is None or not meta_map.from_memory:
            continue
        importing_skills = sorted(
            skill_id
            for skill_id, server_ids in importers.items()
            if server.name in server_ids
        )
        for skill_id in importing_skills:
            reported: set[str] = set()
            for entry in meta_map.from_memory:
                if entry.field in reported:
                    continue
                scoping_message = tool_memory_key_scoping_message(entry.field)
                if scoping_message is not None:
                    reported.add(entry.field)
                    findings.append(
                        ValidationFinding(
                            code=_UNSCOPED_FROM_MEMORY_FIELD_CODE,
                            message=(
                                f"MCP server {server.name!r} meta_map.from_memory "
                                f"field {entry.field!r} for skill {skill_id!r} is "
                                f"not scoped. {scoping_message} Use "
                                "'<skill_id>.<entry>' or 'project.<entry>'."
                            ),
                        )
                    )
                    continue
                if memory_name_is_readable(
                    catalog, project_memory, skill_id, entry.field
                ):
                    continue
                reported.add(entry.field)
                findings.append(
                    ValidationFinding(
                        code=UNKNOWN_FROM_MEMORY_FIELD_CODE,
                        message=(
                            f"MCP server {server.name!r} meta_map.from_memory "
                            f"field {entry.field!r} is not declared for skill "
                            f"{skill_id!r}. Declare it in that skill's memory.yml "
                            "or in the project memory.yml using a scoped name "
                            "(project.<field> or <skill_id>.<field>) readable "
                            "while the skill is active."
                        ),
                    )
                )
    return findings


def _button_source_observing_skills(
    parsed_file: "ParsedResponseFile",
    response_name: str,
    skills_by_response: Mapping[str, frozenset[str]],
) -> frozenset[str]:
    if parsed_file.skill_id is not None:
        return frozenset({parsed_file.skill_id})
    return skills_by_response.get(response_name, frozenset())


def _button_source_tool_findings(
    catalog: SkillCatalog,
    tool_funcs: Mapping[str, Mapping[str, object]],
    *,
    skill_id: str,
    source: str,
    location: str,
) -> list[ValidationFinding]:
    skill = catalog.skills.get(skill_id)
    if skill is None:
        return [
            ValidationFinding(
                code=UNKNOWN_BUTTON_SOURCE_TOOL_CODE,
                message=(
                    f"{location} uses button source {source!r}, but owning skill "
                    f"{skill_id!r} does not exist."
                ),
            )
        ]

    if source in _mcp_imported_tool_names(skill):
        return [
            ValidationFinding(
                code=MCP_BUTTON_SOURCE_TOOL_CODE,
                message=(
                    f"{location} uses button source {source!r} for skill "
                    f"{skill_id!r}, but response button sources must be local "
                    "tools and cannot be MCP imports."
                ),
            )
        ]
    if source not in tool_funcs.get(skill_id, {}):
        return [
            ValidationFinding(
                code=UNKNOWN_BUTTON_SOURCE_TOOL_CODE,
                message=(
                    f"{location} uses button source {source!r}, but no local tool "
                    f"with that name is available to skill {skill_id!r}."
                ),
            )
        ]
    if _tool_requires_confirmation(skill, source):
        return [
            ValidationFinding(
                code=CONFIRMING_BUTTON_SOURCE_TOOL_CODE,
                message=(
                    f"{location} uses button source {source!r} for skill "
                    f"{skill_id!r}, but a response button source cannot require "
                    "confirmation."
                ),
            )
        ]
    return []


def _tool_requires_confirmation(skill: Skill, tool_name: str) -> bool:
    gates = list(skill.tools)
    for target in iter_resolved_activation_targets(skill):
        gates.extend(target.tools)
    return any(
        gate.name == tool_name
        and is_confirmation_gate_active(gate.requires_confirmation)
        for gate in gates
    )


def _button_source_location(
    source_path: Path,
    response_name: str,
    variant_index: int,
) -> str:
    return f"{source_path}: response {response_name!r}, variant {variant_index}"


def _mcp_import_patterns(skill: Skill) -> list[MCPToolPattern]:
    """Return the valid MCP import patterns of *skill*, in a stable order."""
    patterns: list[MCPToolPattern] = []
    for reference in sorted(skill.import_tool_names):
        try:
            pattern = try_parse_mcp_tool_pattern(reference)
        except ValueError:
            continue
        if pattern is not None:
            patterns.append(pattern)
    return patterns


def _pattern_import_hint(tool_name: str, patterns: list[MCPToolPattern]) -> str:
    """Return how to name *tool_name* when a pattern would admit it at startup.

    A pattern does not name a tool at train time, so the hint suggests the
    concrete import instead of accepting the reference. The longest matching
    prefix wins. An empty prefix matches every name and sorts before a tighter
    one, so taking the first match would name the wrong server. A name that
    contains ``*`` is not a tool name, and suggesting an import of it would
    repeat the pattern the skill already has.
    """
    if "*" in tool_name:
        return ""
    matches = [pattern for pattern in patterns if pattern.matches(tool_name)]
    if not matches:
        return ""
    pattern = max(matches, key=lambda item: len(item.tool_name_prefix))
    return (
        f" Import pattern {pattern.import_reference()!r} does not name a "
        f"tool; add 'mcp/{pattern.server_id}:{tool_name}' to import_tools "
        "to reference it."
    )


def _mcp_imported_tool_names(skill: Skill) -> set[str]:
    """Return the bare callable names declared as MCP imports by *skill*.

    Static validation can verify the import syntax and configured server, but
    remote tool existence requires ``list_tools`` when the runtime connects.
    Invalid references are skipped here because ``collect_import_tools_findings``
    reports them with the more specific import-tools validation code.
    """
    names: set[str] = set()
    for reference in skill.import_tool_names:
        try:
            parsed = try_parse_mcp_tool_import(reference)
        except ValueError:
            continue
        if parsed is not None:
            names.add(parsed.tool_name)
    return names


def _load_shared_tools_findings(
    project_root: Path,
    findings: list[ValidationFinding],
) -> tuple[dict, bool]:
    """Load the shared ``tools/`` folder, appending findings on failure.

    Returns:
        ``(shared_tools, load_failed)`` — the loaded shared funcs (empty on
        failure) and whether loading failed. The folder is loaded even when no
        skill references a tool, so a broken shared module is still reported.
    """
    try:
        return load_shared_tools(project_root), False
    except ToolLoadingError as import_error:
        findings.append(
            ValidationFinding(
                code=_IMPORT_FAILED_CODE,
                message=(
                    f"{import_error} None of the shared {TOOLS_DIR_NAME}/ "
                    "tools can be loaded until the import error is fixed."
                ),
            )
        )
    except ValueError as reserved_name_error:
        findings.append(
            ValidationFinding(
                code=_RESERVED_NAME_CODE,
                message=str(reserved_name_error),
            )
        )
    return {}, True


def _accepted_execute_only_names(
    skill: Skill,
    *,
    referenced: set[str],
) -> set[str]:
    """Return bundled execute-only names used only by ``execute_tool`` steps.

    A prose ``@tool`` reference or a ``tools:`` gate keeps the name unresolved.
    The model is not offered these tools, so those authoring forms have no
    runtime to resolve to.
    """
    execute_step_names = _execute_step_tool_names(skill)
    other_references = _prose_tool_reference_names(skill) | _gated_tool_names(skill)
    return {
        name
        for name in referenced & EXECUTE_ONLY_TOOL_NAMES
        if name in execute_step_names and name not in other_references
    }


def _accepted_turn_control_execute_names(
    skill: Skill,
    *,
    referenced: set[str],
) -> set[str]:
    """Return ``listen`` and ``hangup`` names used by an ``execute_tool`` step.

    A ``tools:`` gate keeps the name unresolved. Prose ``@tool`` mentions stay
    valid: ``listen`` is a framework tool the model can call, and ``hangup``
    is a reserved framework name.
    """
    execute_step_names = _execute_step_tool_names(skill)
    return {
        name
        for name in referenced & TURN_CONTROL_EXECUTE_TOOL_NAMES
        if name in execute_step_names and name not in _gated_tool_names(skill)
    }


def _execute_step_tool_names(skill: Skill) -> set[str]:
    """Return tool names named by ``execute_tool`` steps."""
    names: set[str] = set()
    for target in iter_resolved_activation_targets(skill):
        for step in target.steps:
            if isinstance(step, ExecuteStep):
                names.add(step.execute_tool)
    return names


def _gated_tool_names(skill: Skill) -> set[str]:
    """Return tool names named by skill and ordered-block ``tools:`` gates."""
    names = {gated.name for gated in skill.tools}
    for target in iter_resolved_activation_targets(skill):
        names.update(gated.name for gated in target.tools)
    return names


def _builder_tool_reference_names(skill: Skill) -> set[str]:
    """Return tool names from ``tools:`` gates and ``execute_tool`` steps."""
    return _gated_tool_names(skill) | _execute_step_tool_names(skill)


def _referenced_tool_names(skill: Skill) -> set[str]:
    """Return every tool name referenced by a skill."""
    return _builder_tool_reference_names(skill) | _prose_tool_reference_names(skill)


def _prose_tool_reference_names(skill: Skill) -> set[str]:
    """Return tool names referenced with ``@tool.<name>`` in skill prose."""
    return {
        match.group(1)
        for text in llm_facing_instruction_texts(skill)
        for match in COMPLETE_PROSE_TOOL_REF_PATTERN.finditer(text)
    }
