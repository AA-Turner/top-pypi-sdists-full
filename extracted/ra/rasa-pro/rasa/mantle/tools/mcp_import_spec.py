"""Parse skill-scoped MCP imports into static binding metadata."""

from __future__ import annotations

import re
from collections.abc import Iterable, Set
from typing import Callable, Mapping

from pydantic import BaseModel, ConfigDict, Field

from rasa.mantle.skills.catalog import SkillCatalog
from rasa.shared.utils.mcp.utils import (
    MAX_TOOL_NAME_LENGTH,
    PROVIDER_SAFE_TOOL_NAME_PATTERN,
)

_MCP_IMPORT_PATTERN = re.compile(
    r"^mcp/(?P<server_id>[A-Za-z0-9][A-Za-z0-9_.-]*):"
    r"(?P<tool_name>[A-Za-z0-9][A-Za-z0-9_.-]*)$"
)
# A prefix has to leave room for at least the trailing ``*``, and for a listed
# name that is still a provider-safe function name.
_MAX_TOOL_NAME_PREFIX_LENGTH = MAX_TOOL_NAME_LENGTH - 1
_MCP_TOOL_PATTERN = re.compile(
    rf"^mcp/(?P<server_id>[A-Za-z0-9][A-Za-z0-9_.-]*):"
    rf"(?P<tool_name_prefix>[A-Za-z0-9_-]{{0,{_MAX_TOOL_NAME_PREFIX_LENGTH}}})\*$"
)
# Server ids allow letters, digits, `_`, `.`, `-`, so ``com.acme.banking``
# parses the same as the YAML ``name`` value. Tool names are checked against the
# stricter provider rule instead, since they are offered to the LLM verbatim.


class MCPToolReference(BaseModel):
    """Parsed ``mcp/<server>:<tool>`` import reference."""

    model_config = ConfigDict(frozen=True)

    server_id: str = Field(min_length=1)
    tool_name: str = Field(min_length=1)


class MCPToolPattern(BaseModel):
    """Parsed ``mcp/<server>:<prefix>*`` import.

    An empty prefix is the whole-server form ``mcp/<server>:*``.
    """

    model_config = ConfigDict(frozen=True)

    server_id: str = Field(min_length=1)
    tool_name_prefix: str = ""

    def matches(self, tool_name: str) -> bool:
        """Return whether *tool_name* starts with this prefix."""
        return tool_name.startswith(self.tool_name_prefix)

    def import_reference(self) -> str:
        """Return the ``import_tools`` string for this pattern."""
        return f"mcp/{self.server_id}:{self.tool_name_prefix}*"


MCPToolImport = MCPToolReference | MCPToolPattern


def _provider_unsafe_tool_name_message(
    tool_name: str, tool_import_reference: str
) -> str:
    return (
        f"Invalid MCP tool name {tool_name!r} in {tool_import_reference!r}; "
        "the tool name is sent to the LLM as a function name and may only "
        f"contain letters, digits, '_', and '-' "
        f"(at most {MAX_TOOL_NAME_LENGTH} characters)."
    )


def try_parse_mcp_tool_pattern(tool_import_reference: str) -> MCPToolPattern | None:
    """Parse an MCP import pattern, returning ``None`` when it is not one.

    A ``mcp/`` string that contains ``*`` but is not a single trailing wildcard
    raises ``ValueError``. Concrete imports and local tool names return ``None``.
    """
    if not tool_import_reference.startswith("mcp/"):
        return None
    match = _MCP_TOOL_PATTERN.fullmatch(tool_import_reference)
    if match is not None:
        return MCPToolPattern(
            server_id=match.group("server_id"),
            tool_name_prefix=match.group("tool_name_prefix"),
        )
    if "*" in tool_import_reference:
        raise ValueError(
            f"Invalid MCP tool import pattern {tool_import_reference!r}; expected "
            "'mcp/<server-id>:*' or 'mcp/<server-id>:<prefix>*', where <prefix> "
            f"is at most {_MAX_TOOL_NAME_PREFIX_LENGTH} characters from "
            "letters, digits, '_', and '-'."
        )
    return None


def try_parse_mcp_tool_import(tool_import_reference: str) -> MCPToolReference | None:
    """Parse an MCP import reference, returning ``None`` for local tool names."""
    if not tool_import_reference.startswith("mcp/"):
        return None
    match = _MCP_IMPORT_PATTERN.fullmatch(tool_import_reference)
    if match is None:
        raise ValueError(
            f"Invalid MCP tool import {tool_import_reference!r}; expected "
            "'mcp/<server-id>:<tool-name>'."
        )
    tool_name = match.group("tool_name")
    if not PROVIDER_SAFE_TOOL_NAME_PATTERN.fullmatch(tool_name):
        raise ValueError(
            _provider_unsafe_tool_name_message(tool_name, tool_import_reference)
        )
    return MCPToolReference(
        server_id=match.group("server_id"),
        tool_name=tool_name,
    )


def classify_import_tool(
    tool_import_reference: str,
) -> MCPToolPattern | MCPToolReference | str:
    """Classify one ``import_tools`` entry.

    Returns an :class:`MCPToolPattern`, an :class:`MCPToolReference`, or the
    original string for a local or shared tool name. A malformed ``mcp/``
    string raises ``ValueError``.
    """
    pattern = try_parse_mcp_tool_pattern(tool_import_reference)
    if pattern is not None:
        return pattern
    mcp_import = try_parse_mcp_tool_import(tool_import_reference)
    if mcp_import is not None:
        return mcp_import
    return tool_import_reference


def mcp_server_id_for_import(tool_import_reference: str) -> str | None:
    """Return the server id of a concrete MCP import or a pattern.

    A local or shared tool name returns ``None``. A malformed ``mcp/`` string
    raises ``ValueError``.
    """
    classified = classify_import_tool(tool_import_reference)
    if isinstance(classified, (MCPToolPattern, MCPToolReference)):
        return classified.server_id
    return None


def get_bare_tool_name(tool_import_reference: str) -> str:
    """Return the callable name the skill registry and LLM see.

    ``mcp/<server-id>:<tool-name>`` yields ``tool-name``. A pattern has no bare
    name until the server lists its tools, so the import string is returned
    unchanged. Shared or local tool names are returned unchanged.
    """
    classified = classify_import_tool(tool_import_reference)
    if isinstance(classified, MCPToolPattern):
        return tool_import_reference
    if isinstance(classified, MCPToolReference):
        return classified.tool_name
    return classified


def listed_tool_name_skip_reason(tool_name: str) -> str | None:
    """Return why a pattern-matched name is omitted, or ``None`` when it can be offered.

    Too-long and other non-provider-safe names are omitted. Collisions are not
    decided here.
    """
    if len(tool_name) > MAX_TOOL_NAME_LENGTH:
        return "too long"
    if PROVIDER_SAFE_TOOL_NAME_PATTERN.fullmatch(tool_name):
        return None
    return "not provider-safe"


def reject_conflicting_mcp_tool_name(
    skill_id: str,
    tool_import_reference: str,
    tool_name: str,
    *,
    seen_tool_names: Set[str],
    local_tool_names: Set[str],
) -> None:
    """Raise if *tool_name* is not a name *skill_id* can import.

    A name in *seen_tool_names*, a framework or execute-only name, a local or
    shared tool of that name, and a name that is not provider-safe all fail.
    Pattern expansion skips :func:`listed_tool_name_skip_reason` before calling
    this, so an unsafe listed name does not raise.
    """
    from rasa.mantle.llm.tool_names import FRAMEWORK_TOOL_NAMES
    from rasa.mantle.tools.execute_only import EXECUTE_ONLY_TOOL_NAMES

    if tool_name in seen_tool_names:
        raise ValueError(
            f"Skill {skill_id!r} imports more than one MCP tool named {tool_name!r} "
            f"via {tool_import_reference!r}."
        )
    if not PROVIDER_SAFE_TOOL_NAME_PATTERN.fullmatch(tool_name):
        raise ValueError(
            _provider_unsafe_tool_name_message(tool_name, tool_import_reference)
        )
    if tool_name in FRAMEWORK_TOOL_NAMES:
        raise ValueError(
            f"Skill {skill_id!r} MCP import {tool_import_reference!r} "
            f"reuses reserved framework tool name {tool_name!r}."
        )
    if tool_name in EXECUTE_ONLY_TOOL_NAMES:
        raise ValueError(
            f"Skill {skill_id!r} MCP import {tool_import_reference!r} "
            "reuses a reserved execute-only tool name. Reserved names "
            f"are: {sorted(EXECUTE_ONLY_TOOL_NAMES)}."
        )
    if tool_name in local_tool_names:
        raise ValueError(
            f"Skill {skill_id!r} MCP import {tool_import_reference!r} "
            f"collides with the local/shared tool {tool_name!r}."
        )


def collect_mcp_imports(
    skill_id: str,
    import_tool_names: Iterable[str],
    local_tool_names: Set[str],
) -> tuple[MCPToolImport, ...]:
    """Return MCP imports from *import_tool_names*, concrete names checked.

    Identical import strings are kept once. Patterns are not name-checked:
    the names they admit are known only after ``list_tools``.
    """
    skill_mcp_imports: list[MCPToolImport] = []
    seen_imports: set[str] = set()
    seen_tool_names: set[str] = set()
    for tool_import_reference in sorted(import_tool_names):
        if tool_import_reference in seen_imports:
            continue
        seen_imports.add(tool_import_reference)

        classified = classify_import_tool(tool_import_reference)
        if isinstance(classified, MCPToolPattern):
            skill_mcp_imports.append(classified)
            continue
        if not isinstance(classified, MCPToolReference):
            continue
        reject_conflicting_mcp_tool_name(
            skill_id,
            tool_import_reference,
            classified.tool_name,
            seen_tool_names=seen_tool_names,
            local_tool_names=local_tool_names,
        )
        seen_tool_names.add(classified.tool_name)
        skill_mcp_imports.append(classified)
    return tuple(skill_mcp_imports)


def parse_mcp_imports(
    skill_catalog: SkillCatalog,
    skill_tool_funcs: Mapping[str, Mapping[str, Callable[..., object]]],
) -> dict[str, tuple[MCPToolImport, ...]]:
    """Collect MCP imports from the catalog and fail on concrete-name collisions.

    Remote existence is not checked here: that requires ``list_tools`` at
    connection time. Collisions with local/shared callables and reserved
    framework names are static and fail at agent load. Patterns are stored
    and name-checked only after the server lists its tools.
    """
    mcp_tool_allowlist_by_skill: dict[str, tuple[MCPToolImport, ...]] = {}
    for skill_id, skill in skill_catalog.skills.items():
        skill_mcp_imports = collect_mcp_imports(
            skill_id,
            skill.import_tool_names,
            set(skill_tool_funcs.get(skill_id, {})),
        )
        if skill_mcp_imports:
            mcp_tool_allowlist_by_skill[skill_id] = skill_mcp_imports

    return mcp_tool_allowlist_by_skill
