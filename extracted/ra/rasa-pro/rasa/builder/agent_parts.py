"""The agent parts that commits change, for telling users who changed what."""

from typing import Any, Dict, Iterable, List

from rasa.builder.git_service import GitService
from rasa.shared.project_structure import (
    MANTLE_AGENT_FILE,
    MANTLE_INTEGRATIONS_FILE,
    MANTLE_SKILLS_DIR,
)


def agent_parts(paths: Iterable[str]) -> List[str]:
    """Map changed paths to the agent parts they belong to, in first-seen order."""
    parts: Dict[str, None] = {}
    for path in paths:
        segments = path.split("/")
        if path == MANTLE_AGENT_FILE:
            part = "behavior"
        elif path == MANTLE_INTEGRATIONS_FILE:
            part = "integrations"
        elif segments[0] == MANTLE_SKILLS_DIR and len(segments) > 2:
            part = f"skill:{segments[1]}"
        else:
            part = "other"
        parts[part] = None
    return list(parts)


async def with_agent_parts(
    git_service: GitService, commits: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """Return `commits`, each with the agent `parts` it changed."""
    paths_by_sha = await git_service.get_changed_paths([c["sha"] for c in commits])
    return [
        {**commit, "parts": agent_parts(paths_by_sha.get(commit["sha"], []))}
        for commit in commits
    ]
