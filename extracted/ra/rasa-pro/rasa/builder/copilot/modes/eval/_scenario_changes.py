"""Undo the evaluator's scenario changes that an evaluation must not commit.

The evaluator's instructions say which scenarios it may write and that it
deletes none, but it is a model, so the job enforces both before it commits.
Scenario files name no skill, so a new file cannot be matched to the skill it
covers: new files are kept when any skill may get scenarios, and dropped when
none may. A new file whose content or scenario name matches one put back is
what a rename by the evaluator leaves: its content goes back to the original
path, so an edit made with the rename is kept as an edit in place.
"""

from __future__ import annotations

import asyncio
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from rasa.builder.copilot.mcp_server.tools.scenario import parse_scenario_yaml
from rasa.builder.eval_scenarios import EVAL_SCENARIOS_DIR, SCENARIO_SUFFIXES
from rasa.builder.git_service import GitService

_DELETED = "D"
_ADDED = "A"
# Porcelain v2 kinds: "1 <XY> <6 more fields> <path>" and "? <path>".
_CHANGED = "1"
_CHANGED_FIELDS = 7
_UNTRACKED = "?"


class ScenarioRestoreError(Exception):
    """Raised when the evaluator's scenario changes could not be undone."""


@dataclass(frozen=True)
class UndoneScenarioChanges:
    """What undoing the evaluator's scenario changes did to new files.

    Attributes:
        dropped: The new scenario files removed.
        moved_back: Each renamed file, with the original path its content
            went back to.
    """

    dropped: list[str]
    moved_back: dict[str, str]


async def undo_disallowed_scenario_changes(
    git_service: GitService, project_folder: Path, keep_new_scenarios: bool
) -> UndoneScenarioChanges:
    """Put back deleted scenario files, and drop the new ones that must not stay.

    Args:
        git_service: The git service of the branch the evaluation runs on.
        project_folder: The agent project folder.
        keep_new_scenarios: Whether to keep new scenario files: True when any
            skill may get new scenarios.

    Returns:
        The new files dropped, and the renamed ones moved back.

    Raises:
        ScenarioRestoreError: When git fails or a file cannot be written or
            removed. Committing then could land a deletion, so the job must not.
    """
    try:
        deleted, added = await _scenario_changes(git_service)
        restored = [
            await git_service.read_file_at_commit("HEAD", path) for path in deleted
        ]
        for path, content in zip(deleted, restored):
            await asyncio.to_thread(_write, project_folder, path, content)
        renamed, extra_copies = await asyncio.to_thread(
            _renames_of_restored, project_folder, added, dict(zip(deleted, restored))
        )
        for copy, original in renamed.items():
            await asyncio.to_thread(_move_back, project_folder, copy, original)
        new = [path for path in added if path not in renamed]
        dropped = new if not keep_new_scenarios else extra_copies
        await asyncio.to_thread(_remove, [project_folder / path for path in dropped])
    except (subprocess.SubprocessError, OSError) as exc:
        raise ScenarioRestoreError(str(exc)) from exc
    return UndoneScenarioChanges(dropped=dropped, moved_back=renamed)


async def _scenario_changes(git_service: GitService) -> tuple[list[str], list[str]]:
    """Return the scenario files deleted and added since HEAD."""
    output = await git_service.run_git_command(
        [
            "status",
            "--porcelain=v2",
            "-z",
            "--no-renames",
            "--untracked-files=all",
            "--",
            f":(literal){EVAL_SCENARIOS_DIR}",
        ],
        check_output=True,
        # The job holds no git lock here, so status must not rewrite the index.
        env={"GIT_OPTIONAL_LOCKS": "0"},
        decode_errors="surrogateescape",
    )
    return parse_scenario_changes(output or "")


def parse_scenario_changes(status_output: str) -> tuple[list[str], list[str]]:
    """Split `git status --porcelain=v2 -z` output into deleted and added scenarios.

    A file added to the index and then deleted is neither: HEAD never had it.

    Returns:
        The deleted scenario paths, then the added ones.
    """
    deleted: list[str] = []
    added: list[str] = []
    for entry in status_output.split("\0"):
        change = _parse_entry(entry)
        if change is None or not change[1].endswith(SCENARIO_SUFFIXES):
            continue
        status, path = change
        if status == _UNTRACKED or status[0] == _ADDED:
            if _DELETED not in status:
                added.append(path)
        elif _DELETED in status:
            deleted.append(path)
    return deleted, added


def _parse_entry(entry: str) -> Optional[tuple[str, str]]:
    """Return the status and path of one porcelain v2 entry, or None for others."""
    kind, _, rest = entry.partition(" ")
    if kind == _UNTRACKED:
        return _UNTRACKED, rest
    if kind != _CHANGED:
        return None
    fields = rest.split(" ", _CHANGED_FIELDS)
    if len(fields) <= _CHANGED_FIELDS:
        return None
    return fields[0], fields[_CHANGED_FIELDS]


def _renames_of_restored(
    project_folder: Path, added: list[str], restored: dict[str, bytes]
) -> tuple[dict[str, str], list[str]]:
    """Match new files to the files put back, by content or scenario name.

    Returns:
        Each renamed file with the original path it matches, then the further
        matches of an original already claimed: keeping those would run the
        scenario twice.
    """
    renamed: dict[str, str] = {}
    extra_copies: list[str] = []
    if not restored:
        return renamed, extra_copies
    by_content = {content: path for path, content in restored.items()}
    by_name = {
        name: path
        for path, content in restored.items()
        if (name := _scenario_name(content)) is not None
    }
    for path in added:
        content = (project_folder / path).read_bytes()
        original = by_content.get(content) or by_name.get(_scenario_name(content))
        if original is None:
            continue
        if original in renamed.values():
            extra_copies.append(path)
        else:
            renamed[path] = original
    return renamed, extra_copies


def _scenario_name(content: bytes) -> Optional[str]:
    """Return the scenario's `name`, or None when the file has none to read."""
    try:
        raw: Any = parse_scenario_yaml(content.decode("utf-8"), expand_env_vars=False)
        name = raw["scenario"]["name"]
    except Exception:
        return None
    return name if isinstance(name, str) else None


def _write(project_folder: Path, path: str, content: bytes) -> None:
    file_path = project_folder / path
    # A folder the evaluator replaced with a symlink must not take the write
    # outside the project.
    if not file_path.parent.resolve().is_relative_to(project_folder.resolve()):
        raise ScenarioRestoreError(f"{path} would be written outside the project.")
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)


def _move_back(project_folder: Path, copy: str, original: str) -> None:
    _write(project_folder, original, (project_folder / copy).read_bytes())
    (project_folder / copy).unlink()


def _remove(file_paths: list[Path]) -> None:
    for file_path in file_paths:
        file_path.unlink(missing_ok=True)
