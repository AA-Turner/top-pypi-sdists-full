"""Describe an agent's tools with the skills that use them."""

from pathlib import Path
from typing import FrozenSet, Iterable, List, Mapping, Set, Tuple

from rasa.builder.agent_skills import shared_tool_imports
from rasa.builder.models import ToolInfo
from rasa.mantle.tools.inventory import ToolEntry, ToolInventory


def tool_infos(
    project_folder: Path, inventory: ToolInventory, entries: Iterable[ToolEntry]
) -> List[ToolInfo]:
    """Return `entries` as API tools, each with the skills that use it.

    A skill's own tool is used by that skill. A shared tool is used by each
    skill that lists it in `import_tools`, unless the skill has its own tool
    of the same name, which wins. These are the `source: "shared"` rows of
    `GET /api/skills`. Reads the skills' `skill.md` files, so callers on the
    event loop run it in a worker thread.

    Args:
        project_folder: The agent project folder (parent of `skills/`).
        inventory: All tools of the project, to find skills' own tools.
        entries: The tools to describe, from `inventory`.

    Returns:
        One tool per entry, in the order of `entries`.
    """
    entries = list(entries)
    imports: Mapping[str, FrozenSet[str]] = (
        shared_tool_imports(project_folder)
        if any(entry.skill_id is None for entry in entries)
        else {}
    )
    own_tools = {
        (tool.skill_id, tool.name) for tool in inventory.tools if tool.skill_id
    }
    return [
        ToolInfo.model_validate(
            {**entry.model_dump(), "used_by": _used_by(entry, imports, own_tools)}
        )
        for entry in entries
    ]


def _used_by(
    entry: ToolEntry,
    imports: Mapping[str, FrozenSet[str]],
    own_tools: Set[Tuple[str, str]],
) -> List[str]:
    """Return the ids of the skills that use tool `entry`, sorted."""
    if entry.skill_id is not None:
        return [entry.skill_id]
    return sorted(
        skill_id
        for skill_id, names in imports.items()
        if entry.name in names and (skill_id, entry.name) not in own_tools
    )
