"""The coding agents the installer knows, from drskill's vendored table.

``_vendor/drskill/VENDOR.md`` names the upstream commit. A row with
``paths_verified = true`` was checked against the agent's own docs or source.
Detection installs only for those rows, and ``--agent`` reaches the rest.
"""

from __future__ import annotations

import dataclasses
import functools
import importlib.resources
import tomllib
from pathlib import Path

#: The folder name every row shares for the cross-agent skills location.
SHARED_SKILLS = ".agents/skills"

USER = "user"
PROJECT = "project"


@dataclasses.dataclass(frozen=True)
class Agent:
    id: str
    display_name: str
    verified: bool
    detect: tuple[str, ...]
    project_paths: tuple[str, ...]
    global_paths: tuple[str, ...]

    def label(self) -> str:
        """The agent's name for output, marked when its paths are unverified."""
        return self.display_name if self.verified else f"{self.display_name} (unverified)"

    def skill_folders(self, scope: str) -> tuple[str, ...]:
        """The skills folders the agent reads at a scope, relative to its base.

        User-scope folders drop their leading ``~/``, so both scopes resolve
        against a base folder: the home folder or the project.
        """
        if scope == USER:
            return tuple(p[2:] for p in self.global_paths if p.startswith("~/"))
        return self.project_paths

    def reads_shared_folder(self, scope: str) -> bool:
        return SHARED_SKILLS in self.skill_folders(scope)

    def home_markers(self) -> tuple[str, ...]:
        """Detect markers under the home folder, with ``~/`` removed."""
        return tuple(m[2:] for m in self.detect if m.startswith("~/"))


@functools.cache
def all_agents() -> tuple[Agent, ...]:
    table = importlib.resources.files("cmpnd.cli.skill") / "_vendor" / "drskill" / "harnesses.toml"
    rows = tomllib.loads(table.read_text(encoding="utf-8"))["harness"]
    return tuple(
        Agent(
            id=row["id"],
            display_name=row.get("display_name", row["id"]),
            verified=bool(row.get("paths_verified", False)),
            detect=tuple(row.get("detect", ())),
            project_paths=tuple(row.get("project_paths", ())),
            global_paths=tuple(row.get("global_paths", ())),
        )
        for row in rows
    )


def by_id(agent_id: str) -> Agent | None:
    for agent in all_agents():
        if agent.id == agent_id:
            return agent
    return None


def verified_ids() -> list[str]:
    return [a.id for a in all_agents() if a.verified]


@dataclasses.dataclass(frozen=True)
class Detection:
    """What one check of the home folder found, and every path it looked at."""

    verified: tuple[Agent, ...]
    unverified: tuple[Agent, ...]
    checked: tuple[Path, ...]


def detect(home: Path) -> Detection:
    """Agents whose home-folder markers exist.

    Only markers under ``~`` count. A project-relative marker such as
    ``.claude`` says nothing about what is installed on the machine.
    """
    verified: list[Agent] = []
    unverified: list[Agent] = []
    checked: list[Path] = []
    for agent in all_agents():
        found = False
        for marker in agent.home_markers():
            path = home / marker
            checked.append(path)
            if path.exists():
                found = True
        if found:
            (verified if agent.verified else unverified).append(agent)
    return Detection(tuple(verified), tuple(unverified), tuple(checked))
