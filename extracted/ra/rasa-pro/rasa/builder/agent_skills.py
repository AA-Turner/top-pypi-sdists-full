"""List an agent project's skills the way `rasa train` loads them."""

import ast
from pathlib import Path
from typing import Dict, FrozenSet, List, Literal, Optional, Set

import yaml  # type: ignore[import-untyped]
from pydantic import BaseModel, ConfigDict

from rasa.builder.models import (
    BotFiles,
    SkillInfo,
    SkillResponseRef,
    SkillsResponse,
    SkillToolRef,
)
from rasa.builder.project_generator.project_utils import (
    is_restricted_path,
    strip_project_folder,
)
from rasa.mantle.agent_archive.bootstrap import load_bundled_response_registry
from rasa.mantle.content.response_references import (
    response_names_referenced_by_skill,
)
from rasa.mantle.content.responses import RESPONSES_FILENAME
from rasa.mantle.content.validation import (
    iter_authored_response_files,
    parse_responses_file_leniently,
)
from rasa.mantle.memory.validation_tools import (
    is_memory_validation_tool,
)
from rasa.mantle.skills.catalog import (
    iter_resolved_activation_targets,
    load_skill_catalog_result,
)
from rasa.mantle.skills.conditions import GatedTool, is_confirmation_gate_active
from rasa.mantle.skills.skill import Skill
from rasa.mantle.tools.mcp_import_spec import (
    MCPToolPattern,
    MCPToolReference,
    classify_import_tool,
)
from rasa.mantle.tools.validation.files import skill_tool_files
from rasa.shared.project_structure import MANTLE_SKILLS_DIR


def list_agent_skills(project_folder: Path) -> SkillsResponse:
    """List every skill folder of the project, with its load error if it fails.

    Skills are loaded by the Mantle skill catalog without bundled default
    skills, so a skill has an `error` exactly when its folder fails
    `rasa train` (`mantle.validation.skill.failed_to_load`). Like the catalog,
    `_`-prefixed folders are skipped.

    Args:
        project_folder: The agent project folder (parent of `skills/`).

    Returns:
        One entry per skill folder with its raw files, the tools it can use,
        and the responses it defines or references, sorted case-insensitively
        by name (falling back to id). Broken skills have no tools or responses.
    """
    skills_root = project_folder / MANTLE_SKILLS_DIR
    result = load_skill_catalog_result(project_folder)
    definitions = _load_response_definitions(project_folder)

    skills = [
        SkillInfo(
            id=skill_id,
            name=skill.name,
            description=skill.description,
            path=f"{MANTLE_SKILLS_DIR}/{skill_id}",
            error=None,
            files=_skill_files(project_folder, skills_root / skill_id),
            tools=_skill_tools(skills_root / skill_id, skill),
            responses=_skill_responses(
                skill_id,
                response_names_referenced_by_skill(result.catalog, skill_id),
                definitions,
            ),
        )
        for skill_id, skill in result.catalog.skills.items()
    ]
    skills.extend(
        SkillInfo(
            id=directory,
            name=None,
            description=None,
            path=f"{MANTLE_SKILLS_DIR}/{directory}",
            error=strip_project_folder(error, project_folder),
            files=_skill_files(project_folder, skills_root / directory),
        )
        for directory, error in result.load_errors
    )
    skills.sort(key=lambda skill: ((skill.name or skill.id).casefold(), skill.id))

    return SkillsResponse(skills=skills)


def shared_tool_imports(project_folder: Path) -> Dict[str, FrozenSet[str]]:
    """Return the shared tool names each skill lists in its `import_tools`.

    These are the entries `GET /api/skills` lists with `source: "shared"`
    (plain names, not `mcp/` imports). Skills that fail to load are left out.

    Args:
        project_folder: The agent project folder (parent of `skills/`).

    Returns:
        Skill id to the shared tool names the skill imports.
    """
    catalog = load_skill_catalog_result(project_folder).catalog
    return {
        skill_id: _shared_import_names(skill)
        for skill_id, skill in catalog.skills.items()
    }


def _shared_import_names(skill: Skill) -> FrozenSet[str]:
    """Return the plain tool names in the skill's `import_tools`."""
    names: Set[str] = set()
    for reference in skill.import_tool_names:
        try:
            classified = classify_import_tool(reference)
        except ValueError:
            # Validation reports a malformed mcp/ import.
            continue
        if isinstance(classified, str):
            names.add(classified)
    return frozenset(names)


class _ResponseDefinitions(BaseModel):
    """Where each response is defined, following the engine's merge order."""

    model_config = ConfigDict(frozen=True)

    winning_files: Dict[str, str]
    """Response name to the project `responses.yml` whose definition wins."""
    names_by_skill: Dict[str, FrozenSet[str]]
    """Skill id to the names its own `responses.yml` defines."""
    bundled_names: FrozenSet[str]
    """Names the packaged system and default-skill responses define."""


def _load_response_definitions(project_folder: Path) -> _ResponseDefinitions:
    """Index the project's `responses.yml` files and the bundled responses.

    Files are read in the order `load_response_registry` merges them (skill
    folders sorted, then the top-level file), so the last file to define a
    name is the one that wins.
    """
    winning_files: Dict[str, str] = {}
    names_by_skill: Dict[str, FrozenSet[str]] = {}
    for path, skill_id in iter_authored_response_files(project_folder):
        names = _response_names_in_file(path)
        file_key = path.relative_to(project_folder).as_posix()
        winning_files.update(dict.fromkeys(names, file_key))
        if skill_id is not None:
            names_by_skill[skill_id] = names
    return _ResponseDefinitions(
        winning_files=winning_files,
        names_by_skill=names_by_skill,
        bundled_names=frozenset(load_bundled_response_registry().responses),
    )


def _response_names_in_file(path: Path) -> FrozenSet[str]:
    """Return the names one `responses.yml` defines, ignoring invalid rows.

    A file that cannot be read or parsed defines nothing here; validation
    reports it. `AttributeError` covers a YAML document that is not a mapping.
    """
    try:
        registry, _ = parse_responses_file_leniently(path)
    except (OSError, UnicodeDecodeError, yaml.YAMLError, AttributeError):
        return frozenset()
    return frozenset(registry.responses)


def _skill_responses(
    skill_id: str,
    referenced: FrozenSet[str],
    definitions: _ResponseDefinitions,
) -> List[SkillResponseRef]:
    """List the responses a skill defines or references, sorted by name.

    Args:
        skill_id: The skill id.
        referenced: Response names the skill's logic uses.
        definitions: Where every response is defined.

    Returns:
        One entry per name in the skill's own `responses.yml` or *referenced*.
    """
    own_names = definitions.names_by_skill.get(skill_id, frozenset())
    own_file = f"{MANTLE_SKILLS_DIR}/{skill_id}/{RESPONSES_FILENAME}"
    responses = []
    for name in sorted(own_names | referenced):
        defined_in = definitions.winning_files.get(name)
        responses.append(
            SkillResponseRef(
                name=name,
                defined_in=defined_in,
                defined_in_skill=name in own_names,
                referenced=name in referenced,
                overridden=name in own_names and defined_in != own_file,
                missing=(
                    name in referenced
                    and defined_in is None
                    and name not in definitions.bundled_names
                ),
            )
        )
    return responses


def _skill_files(project_folder: Path, skill_dir: Path) -> BotFiles:
    """Read every file in *skill_dir* the way `GET /api/files` reads it."""
    files: BotFiles = {}
    for file in sorted(skill_dir.rglob("*")):
        if not file.is_file() or is_restricted_path(project_folder, file):
            continue
        key = file.relative_to(project_folder).as_posix()
        try:
            files[key] = file.read_text(encoding="utf-8")
        except Exception:
            files[key] = None
    return files


def _skill_tools(skill_dir: Path, skill: Skill) -> List[SkillToolRef]:
    """List tools and MCP import patterns for *skill*, without importing code.

    Skill-local tools are the module-level `@tool` functions in the skill's
    tool files; shared and MCP tools are its `import_tools` entries.     A pattern
    is one row with ``kind="pattern"`` whose name is the pattern itself, such
    as ``card_*`` or ``*``. Gate flags on a named tool come from the skill's
    ``tool_constraints`` and its ordered blocks' ``tools``, matched on that
    tool's name. A pattern row is never gated: runtime applies a gate only to
    the exact tool name, so a constraint on the pattern string would not
    protect the tools it admits. A gate on a bare name a pattern might admit
    does not add a row. Memory validation tools are left out because only the
    engine calls them.

    Args:
        skill_dir: The skill folder (`skills/<skill_id>/`).
        skill: The loaded skill.

    Returns:
        One entry per tool name, and one entry per pattern. A skill-local tool
        wins over an import of the same name. Two patterns with the same name
        on different servers are both listed.
    """
    gates = _tool_gates(skill)
    tools: Dict[str, SkillToolRef] = {}
    for name in sorted(_skill_local_tool_names(skill_dir)):
        tools[name] = _tool_ref(name, "skill", gates)
    for reference in sorted(skill.import_tool_names):
        try:
            classified = classify_import_tool(reference)
        except ValueError:
            # Validation reports a malformed mcp/ import.
            continue
        if isinstance(classified, MCPToolPattern):
            pattern_name = f"{classified.tool_name_prefix}*"
            tools.setdefault(
                f"{classified.server_id}:{pattern_name}",
                _tool_ref(
                    pattern_name,
                    "mcp",
                    {},
                    classified.server_id,
                    kind="pattern",
                ),
            )
        elif isinstance(classified, MCPToolReference):
            tools.setdefault(
                classified.tool_name,
                _tool_ref(classified.tool_name, "mcp", gates, classified.server_id),
            )
        else:
            tools.setdefault(classified, _tool_ref(classified, "shared", gates))
    return sorted(
        (tool for tool in tools.values() if not is_memory_validation_tool(tool.name)),
        key=lambda tool: (tool.name, tool.mcp_server or ""),
    )


def _tool_gates(skill: Skill) -> Dict[str, List[GatedTool]]:
    """Group the skill-level and ordered-block tool gates by tool name."""
    gates: Dict[str, List[GatedTool]] = {}
    all_gates = list(skill.tools)
    for target in iter_resolved_activation_targets(skill):
        all_gates.extend(target.tools)
    for gate in all_gates:
        gates.setdefault(gate.name, []).append(gate)
    return gates


def _tool_ref(
    name: str,
    source: Literal["skill", "shared", "mcp"],
    gates: Dict[str, List[GatedTool]],
    mcp_server: Optional[str] = None,
    *,
    kind: Literal["tool", "pattern"] = "tool",
) -> SkillToolRef:
    """Build a tool or pattern entry, flagged by any gate on *name* in the skill."""
    tool_gates = gates.get(name, [])
    return SkillToolRef(
        name=name,
        kind=kind,
        source=source,
        mcp_server=mcp_server,
        gated=any(gate.requires is not None for gate in tool_gates),
        requires_confirmation=any(
            is_confirmation_gate_active(gate.requires_confirmation)
            for gate in tool_gates
        ),
    )


def _skill_local_tool_names(skill_dir: Path) -> Set[str]:
    """Return the module-level `@tool` function names in the skill's tool files.

    The files are parsed, not imported, so listing skills never runs agent
    code. A tool the loader would find some other way (e.g. one imported into
    the module from elsewhere) is not listed; files that do not parse are
    skipped, since validation already reports them.
    """
    names: Set[str] = set()
    for tools_path in skill_tool_files(skill_dir):
        try:
            tree = ast.parse(tools_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, SyntaxError, ValueError):
            continue
        names.update(
            node.name
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and any(_is_tool_decorator(decorator) for decorator in node.decorator_list)
        )
    return names


def _is_tool_decorator(decorator: ast.expr) -> bool:
    """Return whether *decorator* is `@tool(...)` or `@<module>.tool(...)`."""
    func = decorator.func if isinstance(decorator, ast.Call) else decorator
    if isinstance(func, ast.Name):
        return func.id == "tool"
    return isinstance(func, ast.Attribute) and func.attr == "tool"
