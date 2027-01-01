"""Validation of a skill's ``import_tools`` entries."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rasa.exceptions import ValidationError
from rasa.mantle.config.mcp import load_integration_mcp_servers
from rasa.mantle.llm.tool_names import FRAMEWORK_TOOL_NAMES
from rasa.mantle.skills.catalog import SkillCatalog
from rasa.mantle.skills.skill import Skill
from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES
from rasa.mantle.tools.loader import (
    ToolLoadingError,
    load_shared_tools,
    load_tools_for_target,
)
from rasa.mantle.tools.mcp_import_spec import (
    try_parse_mcp_tool_import,
    try_parse_mcp_tool_pattern,
)
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.project_structure import MANTLE_SKILLS_DIR

_IMPORT_TOOLS_CODE = "skill.import_tools.invalid_shared_tool"


def _loaded_tool_names(project_root: Path, skill_id: str | None = None) -> set[str]:
    """Return ``@tool`` names for one scope, or nothing when that scope fails to import.

    No *skill_id* loads the project ``tools/`` folder. A skill id loads that
    skill's tool modules. A scope the loader refuses, for example a file that
    fails to import or a tool with a reserved name, contributes no names. The
    tool validators report that failure; raising here would discard those
    findings.
    """
    try:
        if skill_id is None:
            loaded = load_shared_tools(project_root)
        else:
            loaded = load_tools_for_target(skill_id, project_root / MANTLE_SKILLS_DIR)
    except (ToolLoadingError, ValueError):
        return set()
    return set(loaded)


def _project_skill_local_tool_owners(project_root: Path) -> dict[str, str]:
    """Map skill-local tool name → owning skill id under *project_root*."""
    skills_root = project_root / MANTLE_SKILLS_DIR
    if not skills_root.is_dir():
        return {}

    owners: dict[str, str] = {}
    for skill_id in _project_skill_directory_names(skills_root):
        for name in _loaded_tool_names(project_root, skill_id):
            owners[name] = skill_id
    return owners


def _project_skill_directory_names(skills_root: Path) -> list[str]:
    """Return skill directory names directly under ``skills/``."""
    return [
        skill_dir.name
        for skill_dir in sorted(skills_root.iterdir())
        if skill_dir.is_dir() and not skill_dir.name.startswith("_")
    ]


def _python_tool_names_for_skill(
    skill: Skill,
    skill_catalog: SkillCatalog,
    project_root: Path,
    shared_names: set[str],
) -> set[str]:
    """Return Python ``@tool`` names this skill would bind at agent load.

    Matches :func:`rasa.mantle.tools.mcp_import_spec.parse_mcp_imports`: skill-local
    tools, shared tools declared on this skill's gates, and shared names listed
    in this skill's ``import_tools``. Tools that belong only to other skills, or
    unused shared modules, are excluded.
    """
    local_names = _loaded_tool_names(project_root, skill.id)
    declared = skill_catalog.declared_tool_names(skill.id)
    imported_shared = {
        name
        for name in skill.import_tool_names
        if not name.startswith("mcp/") and name in shared_names
    }
    return local_names | (shared_names & declared) | imported_shared


@dataclass(frozen=True)
class _ImportToolsScope:
    """Tool and MCP names already loaded for one project."""

    skill_catalog: SkillCatalog
    project_root: Path
    shared_names: set[str]
    local_owners: dict[str, str]
    mcp_server_ids: set[str]


def collect_import_tools_findings(
    skill_catalog: SkillCatalog,
    project_root: Path,
) -> list[ValidationFinding]:
    """Return one finding per invalid ``import_tools`` entry."""
    scope = _ImportToolsScope(
        skill_catalog=skill_catalog,
        project_root=project_root,
        shared_names=_loaded_tool_names(project_root),
        local_owners=_project_skill_local_tool_owners(project_root),
        mcp_server_ids=_configured_mcp_server_ids(project_root),
    )
    findings: list[ValidationFinding] = []
    for skill in skill_catalog.skills.values():
        findings.extend(_import_tools_findings_for_skill(skill, scope))
    return findings


def _configured_mcp_server_ids(project_root: Path) -> set[str]:
    """Return configured MCP server ids, or none when that config cannot be read.

    The integrations validator reports a malformed config separately.
    """
    try:
        mcp_settings = load_integration_mcp_servers(project_root)
    except Exception:
        return set()
    if mcp_settings is None:
        return set()
    return set(mcp_settings.servers)


def _import_tools_findings_for_skill(
    skill: Skill,
    scope: _ImportToolsScope,
) -> list[ValidationFinding]:
    """Return findings for one skill's ``import_tools`` entries."""
    findings: list[ValidationFinding] = []
    imported_bare_names: set[str] = set()
    for name in sorted(skill.import_tool_names):
        findings.extend(
            _findings_for_import_tools_entry(skill, name, scope, imported_bare_names)
        )
    return findings


def _findings_for_import_tools_entry(
    skill: Skill,
    name: str,
    scope: _ImportToolsScope,
    imported_bare_names: set[str],
) -> list[ValidationFinding]:
    """Return findings for one ``import_tools`` entry.

    *imported_bare_names* records MCP tool names already accepted for this skill,
    so a later import of the same bare name is reported.
    """
    pattern_findings = _mcp_pattern_findings(skill, name, scope.mcp_server_ids)
    if pattern_findings is not None:
        return pattern_findings
    mcp_findings = _mcp_import_findings(skill, name, scope, imported_bare_names)
    if mcp_findings is not None:
        return mcp_findings
    return _python_tool_import_findings(
        skill, name, scope.shared_names, scope.local_owners
    )


def _mcp_pattern_findings(
    skill: Skill,
    name: str,
    mcp_server_ids: set[str],
) -> list[ValidationFinding] | None:
    """Return findings when *name* is an MCP pattern, or ``None`` when it is not."""
    try:
        pattern = try_parse_mcp_tool_pattern(name)
    except ValueError as exc:
        return [_import_tools_finding(str(exc))]
    if pattern is None:
        return None
    if pattern.server_id in mcp_server_ids:
        return []
    return [
        _import_tools_finding(
            f"Skill {skill.id!r} imports MCP pattern {name!r}, "
            f"but server {pattern.server_id!r} is not configured "
            "under mcp_servers in integrations.yml."
        )
    ]


def _mcp_import_findings(
    skill: Skill,
    name: str,
    scope: _ImportToolsScope,
    imported_bare_names: set[str],
) -> list[ValidationFinding] | None:
    """Return findings when *name* is an MCP import, or ``None`` when it is not."""
    try:
        mcp_import = try_parse_mcp_tool_import(name)
    except ValueError as exc:
        return [_import_tools_finding(str(exc))]
    if mcp_import is None:
        return None

    findings: list[ValidationFinding] = []
    if mcp_import.server_id not in scope.mcp_server_ids:
        findings.append(
            _import_tools_finding(
                f"Skill {skill.id!r} imports MCP tool {name!r}, but "
                f"server {mcp_import.server_id!r} is not configured "
                "under mcp_servers in integrations.yml."
            )
        )
    if mcp_import.tool_name in imported_bare_names:
        findings.append(
            _import_tools_finding(
                f"Skill {skill.id!r} imports multiple MCP tools "
                f"with bare name {mcp_import.tool_name!r}."
            )
        )
    imported_bare_names.add(mcp_import.tool_name)
    colliding_python = _python_tool_names_for_skill(
        skill, scope.skill_catalog, scope.project_root, scope.shared_names
    )
    if mcp_import.tool_name in FRAMEWORK_TOOL_NAMES:
        findings.append(
            _import_tools_finding(
                f"Skill {skill.id!r} MCP import {name!r} reuses "
                f"reserved framework tool name {mcp_import.tool_name!r}."
            )
        )
    elif mcp_import.tool_name in EXECUTE_ONLY_TOOL_NAMES:
        findings.append(
            _import_tools_finding(
                f"Skill {skill.id!r} MCP import {name!r} reuses "
                "a reserved execute-only tool name. Reserved "
                f"names are: {sorted(EXECUTE_ONLY_TOOL_NAMES)}."
            )
        )
    elif mcp_import.tool_name in colliding_python:
        findings.append(
            _import_tools_finding(
                f"Skill {skill.id!r} MCP import {name!r} collides "
                f"with local/shared tool {mcp_import.tool_name!r}."
            )
        )
    return findings


def _python_tool_import_findings(
    skill: Skill,
    name: str,
    shared_names: set[str],
    local_owners: dict[str, str],
) -> list[ValidationFinding]:
    """Return a finding when a Python ``import_tools`` name is not a shared tool."""
    if name in shared_names:
        return []
    if name in local_owners:
        owner = local_owners[name]
        return [
            _import_tools_finding(
                f"Skill {skill.id!r} lists import_tools entry {name!r}, "
                f"but it is skill-local in skills/{owner}/tools/ — "
                "remove it from import_tools."
            )
        ]
    return [
        _import_tools_finding(
            f"Skill {skill.id!r} lists import_tools entry {name!r}, "
            "but no shared tool exists in tools/."
        )
    ]


def _import_tools_finding(message: str) -> ValidationFinding:
    """Return an ``import_tools`` finding with *message*."""
    return ValidationFinding(code=_IMPORT_TOOLS_CODE, message=message)


def validate_import_tools(skill_catalog: SkillCatalog, project_root: Path) -> None:
    """Check every import resolves to a shared local tool or configured MCP server.

    ``import_tools`` accepts shared ``tools/*.py`` names, explicit
    ``mcp/<server>:<tool>`` references, and ``mcp/<server>:<prefix>*`` patterns.
    A pattern checks that the server is configured and is not name-checked.
    Skill-local tools under ``skills/<id>/tools/`` are auto-discovered and must
    not appear here.

    Args:
        skill_catalog: The loaded skill catalog (project + default skills).
        project_root: Mantle project directory (parent of ``skills/``).

    Raises:
        ValidationError: When one or more skills list invalid import_tools entries.
    """
    findings = collect_import_tools_findings(skill_catalog, project_root)
    if not findings:
        return
    raise ValidationError(
        code=_IMPORT_TOOLS_CODE,
        event_info="Invalid import_tools entries:\n  "
        + "\n  ".join(finding.message for finding in findings),
    )
