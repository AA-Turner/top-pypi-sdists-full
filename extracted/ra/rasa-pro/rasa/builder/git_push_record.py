"""Keep the outcome of each branch's last push, so Studio can show it later.

Each local branch has a small JSON file in the repository's common Git
directory, which every checkout of the agent shares. A branch keeps its record
when its worktree is removed, and the record never shows up as a change in the
agent's files.
"""

import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import quote

import structlog
from pydantic import ValidationError

from rasa.builder.git_push_failure import PushFailureAnswer
from rasa.builder.git_service import GitService
from rasa.builder.models import GitLastPush, GitPushResponse

structlogger = structlog.get_logger()

LAST_PUSH_FOLDER = "rasa-last-push"
SYNCED_REPOSITORY_FILE = "rasa-synced-repository"


async def record_push(
    git_service: GitService, local_branch: str, result: GitPushResponse
) -> None:
    """Keep a push that went through as the branch's last push."""
    await _write(
        git_service,
        local_branch,
        GitLastPush(
            pushed_at=_now(),
            status=result.status,
            branch=result.branch,
            commit_sha=result.commit_sha,
        ),
    )


async def record_push_failure(
    git_service: GitService, local_branch: str, answer: PushFailureAnswer
) -> None:
    """Keep a failed push, with the code and message the caller got."""
    await _write(
        git_service,
        local_branch,
        GitLastPush(pushed_at=_now(), error_code=answer.code, error=answer.message),
    )


async def read_last_push(
    git_service: GitService, local_branch: str
) -> Optional[GitLastPush]:
    """Return the branch's last push, or None if there is none to read."""
    try:
        path = await _record_path(git_service, local_branch)
        if not path.exists():
            return None
        return GitLastPush.model_validate_json(path.read_text())
    except (OSError, subprocess.CalledProcessError, ValidationError) as exc:
        structlogger.warning(
            "git_push_record.read_failed", error_type=type(exc).__name__
        )
        return None


async def delete_last_push(git_service: GitService, local_branch: str) -> None:
    """Delete the branch's last push, so a new branch of its name starts clean."""
    try:
        (await _record_path(git_service, local_branch)).unlink(missing_ok=True)
    except (OSError, subprocess.CalledProcessError) as exc:
        structlogger.warning(
            "git_push_record.delete_failed", error_type=type(exc).__name__
        )


async def is_synced_repository(git_service: GitService, url: str) -> bool:
    """Tell whether the sync refs and last pushes are those of the repository at `url`.

    A repository that cannot be read counts as the same one, so a broken file
    does not drop the agent's sync state on every push.
    """
    try:
        path = await _common_git_dir(git_service) / SYNCED_REPOSITORY_FILE
        return path.exists() and path.read_text() == url
    except (OSError, subprocess.CalledProcessError) as exc:
        structlogger.warning(
            "git_push_record.repository_read_failed", error_type=type(exc).__name__
        )
        return True


async def start_synced_repository(git_service: GitService, url: str) -> None:
    """Delete every branch's last push and keep `url` as the synced repository."""
    try:
        git_dir = await _common_git_dir(git_service)
        shutil.rmtree(git_dir / LAST_PUSH_FOLDER, ignore_errors=True)
        _replace(git_dir / SYNCED_REPOSITORY_FILE, url)
    except (OSError, subprocess.CalledProcessError) as exc:
        structlogger.warning(
            "git_push_record.repository_write_failed", error_type=type(exc).__name__
        )


async def _write(
    git_service: GitService, local_branch: str, last_push: GitLastPush
) -> None:
    # A lost record only hides the last result, so it never fails the push.
    try:
        path = await _record_path(git_service, local_branch)
        path.parent.mkdir(exist_ok=True)
        _replace(path, last_push.model_dump_json())
    except (OSError, subprocess.CalledProcessError) as exc:
        structlogger.warning(
            "git_push_record.write_failed", error_type=type(exc).__name__
        )


def _replace(path: Path, text: str) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text)
    os.replace(temporary, path)


async def _record_path(git_service: GitService, local_branch: str) -> Path:
    name = quote(local_branch, safe="")
    return await _common_git_dir(git_service) / LAST_PUSH_FOLDER / f"{name}.json"


async def _common_git_dir(git_service: GitService) -> Path:
    # In a worktree `.git` is a file, so ask git where the shared Git directory is.
    git_dir = await git_service.run_git_command(
        ["rev-parse", "--path-format=absolute", "--git-common-dir"],
        check_output=True,
    )
    return Path((git_dir or "").strip())


def _now() -> datetime:
    return datetime.now(timezone.utc)
