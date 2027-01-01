"""The native ``discard_changes`` tool.

A stopped turn is not committed, so the files it wrote stay changed. The next
turn of the thread is told which files they are (see
:mod:`rasa.builder.copilot.pydantic_ai.leftover_changes`), and this tool puts
the ones it names back to how they were at the last commit.
"""

from __future__ import annotations

import dataclasses
import os
import subprocess

import structlog
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.tools import ToolDefinition

from rasa.builder.copilot.constants import TOOL_CREATE_BRANCH, TOOL_DISCARD_CHANGES
from rasa.builder.copilot.file_operations import delete_paths
from rasa.builder.copilot.pydantic_ai.leftover_changes import (
    LeftoverChange,
    LeftoverChanges,
    LeftoverFile,
    quote_path,
)
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.git_service import GitOperationInProgressError, GitService

structlogger = structlog.get_logger()

# Each refusal is a tool retry, and pydantic-ai ends the run once a tool has
# failed more often than this.
_DISCARD_TOOL_RETRIES = 3

_DISCARD_TOOL_DESCRIPTION = (
    "Put files your stopped turn left changed back to how they were at the last "
    "commit. Changed and deleted files are restored, added files are "
    "removed. Only accepts paths from the list in the stop note."
)

_ADDED: LeftoverChange = "added"

# Paths are file names, never patterns, so a file named `*` restores only itself.
_LITERAL_PATHSPECS = "--literal-pathspecs"

_NOTHING_LEFT_MESSAGE = "No files are left changed by a stopped turn."
_NOT_AVAILABLE_MESSAGE = "Discarding changes is not available in this session."
_MOVED_BRANCH_MESSAGE = (
    f"This turn moved to a new branch with {TOOL_CREATE_BRANCH}. The files your "
    "stopped turn left changed are on the branch it started on and cannot be "
    "discarded from here."
)
_NO_PATHS_MESSAGE = "No paths given."
_UNKNOWN_PATHS_MESSAGE = (
    "These paths are not in the list of files your stopped turn left changed: "
    "{unknown}."
)
_ACCEPTED_PATHS_MESSAGE = "Nothing was discarded. Accepted paths: {accepted}."
_GIT_BUSY_MESSAGE = "Another git operation is running. Try again in a moment."
_DISCARD_FAILED_MESSAGE = (
    "The changes could not be discarded. Try again with the same paths, or keep "
    "the files."
)


class _AddedFileRemovalError(Exception):
    """Raised when added files could not be removed from the project."""


def register_discard_tool(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``discard_changes`` tool on the agent.

    The tool is offered only while ``ctx.deps.leftover_changes`` lists files.
    It takes the workspace's git lock, so it never runs under another git
    operation on the same checkout. Discarded files are dropped from
    ``ctx.deps.leftover_changes``, so they cannot be discarded twice, and the
    tool is no longer offered once none are left. It never sets
    ``ctx.deps.made_changes``: files put back to the last commit leave nothing
    to commit.
    """

    @agent.tool(
        name=TOOL_DISCARD_CHANGES,
        description=_DISCARD_TOOL_DESCRIPTION,
        retries=_DISCARD_TOOL_RETRIES,
        prepare=_offer_when_files_are_left_changed,
        sequential=True,
    )
    async def discard_changes(
        ctx: RunContext[CopilotRunContext],
        paths: list[str],
    ) -> dict[str, list[str]]:
        """Put the named leftover files back to the last commit and report the rest."""
        leftover_changes, git_service = _discard_target(ctx.deps)
        files = _files_to_discard(leftover_changes, paths)
        try:
            await _discard(git_service, leftover_changes.project_path, files)
        except GitOperationInProgressError as exc:
            raise ModelRetry(_GIT_BUSY_MESSAGE) from exc
        except (subprocess.SubprocessError, OSError, _AddedFileRemovalError) as exc:
            structlogger.warning(
                "copilot_v2.discard_changes.failed",
                error_type=type(exc).__name__,
                file_count=len(files),
                thread_id=ctx.deps.request.thread_id,
                run_id=ctx.deps.request.run_id,
            )
            raise ModelRetry(_DISCARD_FAILED_MESSAGE) from exc
        remaining = tuple(file for file in leftover_changes.files if file not in files)
        ctx.deps.leftover_changes = dataclasses.replace(
            leftover_changes, files=remaining
        )
        return {
            "discarded": [file.path for file in files],
            "still_changed": [file.path for file in remaining],
        }


async def _offer_when_files_are_left_changed(
    ctx: RunContext[CopilotRunContext], tool_def: ToolDefinition
) -> ToolDefinition | None:
    """Offer the tool only while a stopped turn's changed files are left."""
    leftover_changes = ctx.deps.leftover_changes
    if leftover_changes is not None and leftover_changes.files:
        return tool_def
    return None


def _discard_target(
    run_context: CopilotRunContext,
) -> tuple[LeftoverChanges, GitService]:
    """Return the leftover changes and the git service to discard them with.

    Raises:
        ModelRetry: If no files are left changed, the run has no git service,
            or the run moved to another checkout than the one the leftover
            changes were read from.
    """
    leftover_changes = run_context.leftover_changes
    if leftover_changes is None or not leftover_changes.files:
        raise ModelRetry(_NOTHING_LEFT_MESSAGE)
    git_service = run_context.git_service
    if git_service is None:
        raise ModelRetry(_NOT_AVAILABLE_MESSAGE)
    if run_context.project_path != leftover_changes.project_path:
        raise ModelRetry(_MOVED_BRANCH_MESSAGE)
    return leftover_changes, git_service


def _files_to_discard(
    leftover_changes: LeftoverChanges, paths: list[str]
) -> tuple[LeftoverFile, ...]:
    """Return the leftover files ``paths`` names, in the leftover changes' order.

    Raises:
        ModelRetry: If ``paths`` is empty or names a path that is not a leftover
            file. The message names the unknown paths and the accepted ones.
    """
    leftover_paths = [file.path for file in leftover_changes.files]
    unknown = [path for path in dict.fromkeys(paths) if path not in leftover_paths]
    if not paths or unknown:
        reason = (
            _UNKNOWN_PATHS_MESSAGE.format(unknown=_quoted(unknown))
            if unknown
            else _NO_PATHS_MESSAGE
        )
        accepted = _ACCEPTED_PATHS_MESSAGE.format(accepted=_quoted(leftover_paths))
        raise ModelRetry(f"{reason} {accepted}")
    named = set(paths)
    return tuple(file for file in leftover_changes.files if file.path in named)


async def _discard(
    git_service: GitService, project_path: str, files: tuple[LeftoverFile, ...]
) -> None:
    """Put ``files`` back to the last commit, holding the workspace's git lock.

    Changed and deleted files are restored in the index and the working tree.
    Added files are taken out of the index, in case they were staged, and
    removed with the folders they leave empty. Every step can run again on
    files it already discarded, so a retry after a failure is safe.

    Raises:
        GitOperationInProgressError: If another git operation holds the lock.
        subprocess.SubprocessError: If a git command fails.
        OSError: If git cannot be started.
        _AddedFileRemovalError: If an added file could not be removed.
    """
    restored = [file.path for file in files if file.change != _ADDED]
    added = [file.path for file in files if file.change == _ADDED]
    async with git_service.git_operation():
        if restored:
            await git_service.run_git_command(
                [
                    _LITERAL_PATHSPECS,
                    "restore",
                    "--source=HEAD",
                    "--staged",
                    "--worktree",
                    "--",
                    *restored,
                ],
                skip_error_logging=True,
            )
        if added:
            await git_service.run_git_command(
                [
                    _LITERAL_PATHSPECS,
                    "rm",
                    "--cached",
                    "--ignore-unmatch",
                    "--quiet",
                    "--",
                    *added,
                ],
                skip_error_logging=True,
            )
            await _remove_added_files(project_path, added)


async def _remove_added_files(project_path: str, added: list[str]) -> None:
    """Remove the added files still on disk, and the folders they leave empty.

    Raises:
        _AddedFileRemovalError: If a file could not be removed.
    """
    present = [
        path for path in added if os.path.lexists(os.path.join(project_path, path))
    ]
    if not present:
        return
    response = await delete_paths(project_path, present)
    if not response.success:
        raise _AddedFileRemovalError(response.message)


def _quoted(paths: list[str]) -> str:
    return ", ".join(quote_path(path) for path in paths)
