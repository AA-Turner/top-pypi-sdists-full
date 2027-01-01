"""Validate an edit of an agent's files and commit it.

An edit replaces whole files of the committed project of a branch. It is
validated in a copy of that commit and committed only when it is valid. An
edit of `main` is committed to a new draft branch, so `main` stays untouched.
"""

import asyncio
import errno
import io
import secrets
import tarfile
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Literal, Optional, Tuple

import structlog

from rasa.builder.branches import create_branch_unlocked
from rasa.builder.commit_authors import StudioUser, commit_info_for
from rasa.builder.git_service import GitService
from rasa.builder.models import BehaviorFinding, GitCommitInfo
from rasa.builder.project_generator.project_utils import strip_project_folder
from rasa.builder.secret_scan import scan_files
from rasa.builder.validation_service import collect_mantle_findings
from rasa.builder.workspace import DEFAULT_BRANCH, Workspace, WorkspaceManager
from rasa.mantle.validation_finding import ValidationFinding
from rasa.shared.exceptions import RasaException

structlogger = structlog.get_logger()

# Prefix of the temporary folder an edit is validated in.
_CANDIDATE_FOLDER_PREFIX = "agent-edit-"

SECRET_IN_FILE_CODE = "builder.secret_in_file"


class EditValidationError(Exception):
    """The project with an edit has errors, so nothing was committed."""

    def __init__(
        self, errors: List[BehaviorFinding], warnings: List[BehaviorFinding]
    ) -> None:
        super().__init__("The edit is invalid.")
        self.errors = errors
        self.warnings = warnings


@dataclass(frozen=True)
class CommittedEdit:
    """Where a validated edit was committed, and the warnings validation gave."""

    workspace: Workspace
    commit_sha: str
    warnings: List[BehaviorFinding]


async def validate_and_commit(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    head_sha: str,
    files: Dict[str, str],
    commit_message: str,
    aborted_code: str,
    author: Optional[StudioUser] = None,
) -> CommittedEdit:
    """Validate `files` on top of `head_sha` and commit them when valid.

    The caller holds the git operation lock of `workspace`. The commit goes to
    a new draft branch when `workspace` is `main` (see `commit_edit`).

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the edit is for.
        head_sha: The commit the edit is based on.
        files: Text of the edited files, keyed by path relative to the
            project folder.
        commit_message: Message of the commit.
        aborted_code: Code of the finding returned when validation cannot
            run to the end.
        author: The Studio user the commit is written as, if Studio named one.

    Returns:
        The workspace of the branch holding the commit, the commit's SHA, and
        the validation warnings.

    Raises:
        EditValidationError: If the project with `files` has errors.
    """
    findings = await validate_candidate(
        workspace.git_service, head_sha, files, aborted_code
    )
    errors = [to_api_finding(f) for f in findings if f.severity == "error"]
    warnings = [to_api_finding(f) for f in findings if f.severity == "warning"]
    if errors:
        raise EditValidationError(errors, warnings)

    target, commit_sha = await commit_edit(
        workspace_manager,
        workspace,
        head_sha,
        files,
        commit_info_for(author, commit_message),
    )
    return CommittedEdit(workspace=target, commit_sha=commit_sha, warnings=warnings)


async def validate_candidate(
    git_service: GitService,
    head_sha: str,
    files: Dict[str, str],
    aborted_code: str,
) -> List[ValidationFinding]:
    """Validate the commit `head_sha` with `files` in place of its own.

    The commit is exported to a temporary folder, so the checkout stays
    untouched, including by validation filling in a missing `agent.id`.

    Args:
        git_service: Git service of the repository holding the commit.
        head_sha: The commit the edit is based on.
        files: Text of the edited files, keyed by path relative to the
            project folder. A file the commit does not have is added.
        aborted_code: Code of the finding returned when validation cannot
            run to the end.

    Returns:
        An error finding with `SECRET_IN_FILE_CODE` for each secret in `files`,
        which must never be committed, then every finding of Mantle
        validation. A tool module that fails to import is one of those
        findings. When validation raises instead of finishing, a single error
        finding with `aborted_code` takes their place. Paths in either case
        are relative to the project, not the temporary copy.
    """
    secret_findings = [
        ValidationFinding(code=SECRET_IN_FILE_CODE, message=finding.message())
        for finding in scan_files(files)
    ]
    return secret_findings + await _validate_in_copy(
        git_service, head_sha, files, aborted_code
    )


async def _validate_in_copy(
    git_service: GitService,
    head_sha: str,
    files: Dict[str, str],
    aborted_code: str,
) -> List[ValidationFinding]:
    """Run Mantle validation on an export of `head_sha` with `files` written in."""
    archive = await git_service.archive_commit(head_sha)
    with tempfile.TemporaryDirectory(prefix=_CANDIDATE_FOLDER_PREFIX) as folder:
        project_root = Path(folder)
        await asyncio.to_thread(_extract_archive, archive, project_root)
        try:
            _write_files(project_root, files)
        except OSError as exc:
            if exc.errno != errno.ENAMETOOLONG:
                raise
            return [
                ValidationFinding(
                    code=aborted_code,
                    message="A file path of the edit is too long for the file system.",
                )
            ]
        try:
            findings = await asyncio.to_thread(collect_mantle_findings, project_root)
        except RasaException as exc:
            structlogger.info(
                "builder.file_edits.validation_aborted",
                error_type=type(exc).__name__,
            )
            findings = [
                ValidationFinding(
                    code=aborted_code,
                    message=str(exc),
                )
            ]
        return [_without_project_folder(finding, project_root) for finding in findings]


def _without_project_folder(
    finding: ValidationFinding, project_root: Path
) -> ValidationFinding:
    """Return *finding* with the temporary project folder removed from its message.

    Validation runs in a copy of the commit. A finding that names a file by its
    absolute path would otherwise show that copy.
    """
    message = strip_project_folder(finding.message, project_root)
    if message == finding.message:
        return finding
    return finding.model_copy(update={"message": message})


async def commit_edit(
    workspace_manager: WorkspaceManager,
    workspace: Workspace,
    head_sha: str,
    files: Dict[str, str],
    commit_info: GitCommitInfo,
) -> Tuple[Workspace, str]:
    """Write `files` and commit them, to a new draft branch when on `main`.

    The caller holds the git operation lock of `workspace` and has validated
    the edit against `head_sha`.

    Args:
        workspace_manager: Owner of the agent's checkouts, to add a draft branch.
        workspace: The checkout of the branch the request names.
        head_sha: The commit the edit was validated against.
        files: Text of the edited files, keyed by path relative to the
            project folder.
        commit_info: Author and message of the commit.

    Returns:
        The workspace of the branch holding the commit and the commit's SHA.
    """
    if workspace.branch != DEFAULT_BRANCH:
        return workspace, await _write_and_commit(workspace, files, commit_info)
    return await _commit_to_draft_branch(
        workspace_manager, workspace, head_sha, files, commit_info
    )


def to_api_finding(finding: ValidationFinding) -> BehaviorFinding:
    """Return a Mantle validation finding in the shape of the API."""
    if finding.severity == "error":
        severity: Literal["error", "warning"] = "error"
    elif finding.severity == "warning":
        severity = "warning"
    else:
        raise ValueError(
            f"Unsupported API finding severity {finding.severity!r} for "
            f"{finding.code!r}; expected 'error' or 'warning'."
        )
    return BehaviorFinding(
        code=finding.code,
        message=finding.message,
        severity=severity,
        docs_url=finding.docs_url,
    )


def draft_branch_name(now: Optional[datetime] = None) -> str:
    """Return a fresh name for a draft branch, e.g. `draft-20261016T143200Z-a3f9`."""
    moment = now or datetime.now(timezone.utc)
    return f"draft-{moment:%Y%m%dT%H%M%SZ}-{secrets.token_hex(2)}"


def _extract_archive(archive: bytes, destination: Path) -> None:
    """Extract a `git archive` tar into `destination`."""
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as tar:
        tar.extractall(destination, filter="data")


def _write_files(project_root: Path, files: Dict[str, str]) -> None:
    """Write `files` into `project_root`, creating missing folders."""
    for relative_path, content in files.items():
        path = project_root / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        # Keep line endings as sent, see `unsafe_write_to_bot_files`.
        path.write_text(content, encoding="utf-8", newline="")


async def _write_and_commit(
    workspace: Workspace, files: Dict[str, str], commit_info: GitCommitInfo
) -> str:
    """Write `files` into a checkout and commit them alone.

    The caller holds the git operation lock of `workspace`.
    """
    _write_files(workspace.path, files)
    return await workspace.git_service.commit_paths_unlocked(list(files), commit_info)


async def _commit_to_draft_branch(
    workspace_manager: WorkspaceManager,
    main: Workspace,
    head_sha: str,
    files: Dict[str, str],
    commit_info: GitCommitInfo,
) -> Tuple[Workspace, str]:
    """Create a draft branch at `head_sha` and commit the edit there.

    The caller holds the git operation lock of `main`. The draft starts at
    the commit the edit was validated against, even if `main` moved since.

    Returns:
        The draft branch's workspace and the SHA of the commit.
    """
    name = draft_branch_name()
    await create_branch_unlocked(main, name, from_ref=head_sha)
    draft = workspace_manager.get_or_create(main.agent_id, name)
    async with draft.git_service.git_operation():
        commit_sha = await _write_and_commit(draft, files, commit_info)
    structlogger.info(
        "builder.file_edits.draft_branch_created",
        agent_id=main.agent_id,
        branch=name,
        commit_sha=commit_sha,
    )
    return draft, commit_sha
