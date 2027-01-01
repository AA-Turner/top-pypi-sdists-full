"""Listing and creating the branches of an agent's repository.

Branches live in the repository of the agent's main workspace. Their
checkouts are managed by `rasa.builder.workspace.WorkspaceManager`.
"""

import asyncio
import re
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Set

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.builder.commit_authors import (
    STUDIO_APP_EMAIL,
    StudioUser,
    commit_identity_env,
    commit_info_for,
    commit_message,
)
from rasa.builder.exceptions import (
    VERSION_NOT_FOUND,
    BranchAlreadyExistsError,
    BranchNotFoundError,
    BranchPublishError,
    BranchUpdateError,
    InvalidBranchNameError,
    VersionRestoreError,
)
from rasa.builder.git_push_record import delete_last_push
from rasa.builder.git_remote import sync_ref
from rasa.builder.git_service import DEFAULT_COMMIT_INFO, GitService
from rasa.builder.models import (
    BranchChanges,
    BranchContributor,
    BranchInfo,
    GitCommitInfo,
    PublishResult,
    RestoreResult,
    UpdateBranchResult,
    VersionInfo,
)
from rasa.builder.workspace import (
    DEFAULT_BRANCH,
    Workspace,
    branch_checkout_path,
    validate_branch_name,
)

structlogger = structlog.get_logger()

_FIELD_SEPARATOR = "\t"
_BRANCH_FORMAT = _FIELD_SEPARATOR.join(
    [
        "%(refname:lstrip=2)",
        "%(objectname)",
        "%(authorname)",
        "%(committerdate:iso8601-strict)",
    ]
)
_TYPE_CLASHES = {"CONFLICT (file/directory)", "CONFLICT (distinct modes)"}
_VERSION_TAG = re.compile(r"^v(\d+)$")
_RESTORED_FROM = re.compile(r"^Restored-From: v(\d+)$", re.MULTILINE)
_PUBLISHED_BY = re.compile(r"^Published-By: (.+)$", re.MULTILINE)
_TRAILERS = re.compile(r"^(Restored-From|Published-By): .*$", re.MULTILINE)
BOT_IDENTITY = commit_identity_env(DEFAULT_COMMIT_INFO)
_VERSION_FORMAT = _FIELD_SEPARATOR.join(
    [
        "%(refname:lstrip=2)",
        "%(*objectname)",
        "%(objectname)",
        "%(creatordate:iso-strict)",
        "%(contents:body)",
    ]
)


async def list_branches(main: Workspace, root: Path) -> List[BranchInfo]:
    """Return every local branch of an agent, compared with `main`.

    Args:
        main: The agent's main workspace.
        root: The workspaces root, to tell which branches have a checkout.

    Returns:
        The agent's branches, `main` first, then by name. An agent without
        commits has no branches yet.
    """
    git_service = main.git_service
    output = await git_service.run_git_command(
        ["branch", "--list", f"--format={_BRANCH_FORMAT}"], check_output=True
    )
    branches = []
    for line in (output or "").splitlines():
        name, head_sha, author, date = line.split(_FIELD_SEPARATOR)
        ahead, behind = 0, 0
        contributors: List[BranchContributor] = []
        if name == DEFAULT_BRANCH:
            authors = await _main_authors(main)
        else:
            ahead, behind = await _ahead_behind(main, name)
            authors = await _branch_authors(main, name)
            contributors = await _branch_contributors(main, name)
        has_checkout = (
            True
            if name == DEFAULT_BRANCH
            else branch_checkout_path(root, main.agent_id, name).is_dir()
        )
        branches.append(
            BranchInfo(
                name=name,
                head_sha=head_sha,
                ahead=ahead,
                behind=behind,
                last_commit_author=author,
                last_commit_date=date,
                has_checkout=has_checkout,
                authors=authors,
                contributors=contributors,
            )
        )
    branches.sort(key=lambda branch: (branch.name != DEFAULT_BRANCH, branch.name))
    return branches


async def branches_besides_main(main: Workspace) -> List[str]:
    """Return the names of an agent's branches other than `main`."""
    output = await main.git_service.run_git_command(
        ["branch", "--list", "--format=%(refname:lstrip=2)"], check_output=True
    )
    return [name for name in (output or "").splitlines() if name != DEFAULT_BRANCH]


async def create_branch(
    main: Workspace, name: str, from_ref: Optional[str] = None
) -> None:
    """Create a branch in an agent's repository without checking it out.

    Args:
        main: The agent's main workspace.
        name: Name of the new branch.
        from_ref: Branch name or commit SHA to start from; `main` if `None`.

    Raises:
        InvalidBranchNameError: If `name` is not a valid branch name.
        BranchAlreadyExistsError: If the agent already has a branch `name`.
        BranchNotFoundError: If `from_ref` names no branch or commit of the
            agent, including when the agent has no commits yet.
    """
    async with main.git_service.git_operation():
        await create_branch_unlocked(main, name, from_ref)


async def create_branch_unlocked(
    main: Workspace, name: str, from_ref: Optional[str] = None
) -> None:
    """Create a branch like `create_branch`, with the lock already held.

    The caller must hold the git operation lock of the main workspace.

    Raises:
        InvalidBranchNameError: If `name` is not a valid branch name.
        BranchAlreadyExistsError: If the agent already has a branch `name`.
        BranchNotFoundError: If `from_ref` names no branch or commit of the
            agent, including when the agent has no commits yet.
    """
    validate_branch_name(name)
    start = from_ref or DEFAULT_BRANCH

    start_sha = await _resolve_commit(main, f"refs/heads/{start}")
    if start_sha is None:
        start_sha = await _resolve_commit(main, start)
    if start_sha is None:
        raise BranchNotFoundError(
            f"Agent '{main.agent_id}' has no branch or commit '{start}'."
        )
    if await _resolve_commit(main, f"refs/heads/{name}") is not None:
        raise BranchAlreadyExistsError(
            f"Agent '{main.agent_id}' already has a branch named '{name}'."
        )
    # A sync ref left by a removed branch of this name would report it deleted.
    # Deleting it first means a held ref lock stops before the branch exists.
    await main.git_service.run_git_command(["update-ref", "-d", sync_ref(name)])
    await delete_last_push(main.git_service, name)
    await main.git_service.run_git_command(["branch", name, start_sha])


async def _resolve_commit(main: Workspace, ref: str) -> Optional[str]:
    """Return the commit SHA `ref` points to, or `None` if it points nowhere."""
    try:
        output = await main.git_service.run_git_command(
            [
                "rev-parse",
                "--verify",
                "--quiet",
                "--end-of-options",
                f"{ref}^{{commit}}",
            ],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return None
    return (output or "").strip() or None


async def _ahead_behind(main: Workspace, branch: str) -> tuple[int, int]:
    """Return how many commits `branch` is ahead of and behind `main`."""
    output = await main.git_service.run_git_command(
        [
            "rev-list",
            "--left-right",
            "--count",
            f"refs/heads/{DEFAULT_BRANCH}...refs/heads/{branch}",
        ],
        check_output=True,
    )
    behind, ahead = (output or "0\t0").split()
    return int(ahead), int(behind)


async def _branch_authors(main: Workspace, branch: str) -> List[str]:
    """Return who asked for the commits `main` lacks, newest first, no repeats."""
    output = await main.git_service.run_git_command(
        [
            "log",
            "--format=%(trailers:key=Co-authored-by,valueonly)",
            f"refs/heads/{DEFAULT_BRANCH}..refs/heads/{branch}",
        ],
        check_output=True,
    )
    user_ids = [line.strip() for line in (output or "").splitlines()]
    # Since commits name the Studio user as author, the co-author is Rasa
    # (`Name <email>`); only older commits hold a bare user id there.
    return list(
        dict.fromkeys(user_id for user_id in user_ids if user_id and "<" not in user_id)
    )


async def _branch_contributors(main: Workspace, branch: str) -> List[BranchContributor]:
    """Return who wrote the commits `main` lacks, newest first, one per email."""
    output = await main.git_service.run_git_command(
        [
            "log",
            "--format=%an%x00%ae",
            f"refs/heads/{DEFAULT_BRANCH}..refs/heads/{branch}",
        ],
        check_output=True,
    )
    contributors: Dict[str, BranchContributor] = {}
    for line in (output or "").splitlines():
        name, _, email = line.partition("\0")
        if email and email != STUDIO_APP_EMAIL:
            contributors.setdefault(email, BranchContributor(name=name, email=email))
    return list(contributors.values())


async def _main_authors(main: Workspace) -> List[str]:
    """Return who published the latest version, if anyone is recorded."""
    versions = await list_versions(main)
    publisher = versions[0].published_by if versions else None
    return [publisher] if publisher else []


async def _next_version_number(git_service: GitService) -> int:
    """Return one above the highest existing version number."""
    output = await git_service.run_git_command(
        ["tag", "--list", "v*"], check_output=True
    )
    numbers = [
        int(match.group(1))
        for name in (output or "").splitlines()
        if (match := _VERSION_TAG.match(name))
    ]
    return max(numbers, default=0) + 1


async def tag_version_unlocked(
    git_service: GitService,
    commit_sha: str,
    comment: Optional[str] = None,
    published_by: Optional[str] = None,
    restored_from: Optional[int] = None,
) -> int:
    """Tag a commit as the next version of the agent.

    The caller must hold the git operation lock of the main workspace, so two
    callers cannot take the same number.

    Args:
        git_service: The git service of the agent's main workspace.
        commit_sha: The commit to tag.
        comment: Comment to store in the tag message, below the version name.
            Lines shaped like the trailers below are dropped.
        published_by: User who published the version, stored as a trailer.
        restored_from: Version this one restores, stored as a trailer.

    Returns:
        The number of the new version, one above the highest existing one.
    """
    number = await _next_version_number(git_service)
    name = f"v{number}"
    trailers = [
        f"Restored-From: v{restored_from}" if restored_from is not None else None,
        f"Published-By: {published_by}" if published_by else None,
    ]
    body = "\n\n".join(
        part
        for part in [
            _TRAILERS.sub("", comment or "").strip(),
            "\n".join(trailer for trailer in trailers if trailer),
        ]
        if part
    )
    message = f"{name}\n\n{body}" if body else name
    await git_service.run_git_command(
        ["tag", "-a", name, commit_sha, "-m", message],
        env={
            "GIT_COMMITTER_NAME": DEFAULT_COMMIT_INFO.author,
            "GIT_COMMITTER_EMAIL": DEFAULT_COMMIT_INFO.email,
        },
    )
    return number


async def publish_branch(
    main: Workspace,
    branch_checkout: Optional[Workspace],
    name: str,
    comment: Optional[str] = None,
    published_by: Optional[str] = None,
    author: Optional[StudioUser] = None,
) -> PublishResult:
    """Merge a branch into `main`, tag the merge as the next version, drop the branch.

    The caller must hold the git operation lock of the main workspace and, if
    the branch has a checkout, of that checkout.

    Args:
        main: The agent's main workspace.
        branch_checkout: The branch's checkout, or `None` if it has none.
        name: Name of the branch to publish.
        comment: Comment to store on the new version.
        published_by: User who published the branch.
        author: The Studio user the merge commit is written as, or None to
            write it as Rasa.

    Returns:
        The new version and the SHA of the merge commit.

    Raises:
        InvalidBranchNameError: If `name` is invalid or is `main`.
        BranchNotFoundError: If the agent has no branch `name`.
        BranchPublishError: If `main` has uncommitted changes, the branch lacks
            commits of `main`, or the branch has nothing new.
    """
    await _require_branch_besides_main(main, name)
    git_service = main.git_service
    if await git_service.has_uncommitted_changes():
        raise BranchPublishError(
            "main_has_changes", "main has uncommitted changes. Save them first."
        )
    ahead, behind = await _ahead_behind(main, name)
    if behind > 0:
        raise BranchPublishError(
            "branch_out_of_date",
            f"main has moved on since {name} started. Update {name} from main first.",
        )
    if ahead == 0:
        raise BranchPublishError(
            "nothing_to_publish", f"{name} has no changes that main lacks."
        )

    number = await _next_version_number(git_service)
    commit_info = commit_info_for(author, f"Publish {name} as v{number}")
    await git_service.run_git_command(
        [
            "merge",
            "--no-ff",
            "--no-edit",
            "-m",
            commit_message(commit_info),
            f"refs/heads/{name}",
        ],
        env=commit_identity_env(commit_info),
    )
    sha = await git_service.get_current_commit_sha()
    await tag_version_unlocked(git_service, sha, comment, published_by)
    await _remove_branch_unlocked(main, branch_checkout, name)
    return PublishResult(version=number, sha=sha)


async def restore_version_unlocked(
    main: Workspace,
    version: int,
    published_by: Optional[str] = None,
    author: Optional[StudioUser] = None,
) -> RestoreResult:
    """Commit the files of an earlier version onto `main` and tag it as a new version.

    The caller must hold the git operation lock of the main workspace. History
    is kept: the restore is a new commit on top of `main`.

    Args:
        main: The agent's main workspace.
        version: Number of the version to restore.
        published_by: User who restored the version.
        author: The Studio user the restore commit is written as, or None to
            write it as Rasa.

    Returns:
        The new version, the SHA of the restore commit and the restored version.

    Raises:
        VersionRestoreError: If `main` has uncommitted changes, the version
            does not exist, or `main` already matches it.
    """
    git_service = main.git_service
    if await git_service.run_git_command(
        ["status", "--porcelain", "--untracked-files=normal"], check_output=True
    ):
        raise VersionRestoreError(
            "main_has_changes", "main has uncommitted changes. Save them first."
        )
    name = f"v{version}"
    try:
        trees = await git_service.run_git_command(
            ["rev-parse", f"refs/tags/{name}^{{tree}}", "HEAD^{tree}"],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        raise VersionRestoreError(VERSION_NOT_FOUND, f"Version {name} not found.")
    tree, head_tree = (trees or "").split()
    if tree == head_tree:
        raise VersionRestoreError("nothing_to_restore", f"main already matches {name}.")

    commit_info = commit_info_for(author, f"Restore {name}")
    sha = await git_service.run_git_command(
        ["commit-tree", tree, "-p", "HEAD", "-m", commit_message(commit_info)],
        check_output=True,
        env=commit_identity_env(commit_info),
    )
    # Tag before moving main, so a failed tag leaves main as it was.
    number = await tag_version_unlocked(
        git_service, str(sha), published_by=published_by, restored_from=version
    )
    try:
        await git_service.run_git_command(["reset", "--hard", str(sha)])
    except (subprocess.CalledProcessError, asyncio.CancelledError):
        await git_service.run_git_command(["tag", "--delete", f"v{number}"])
        raise
    return RestoreResult(version=number, sha=str(sha), restored_from=version)


async def update_branch_from_main(
    branch: Workspace, name: str, author: Optional[StudioUser] = None
) -> UpdateBranchResult:
    """Merge `main` into a branch. Where both changed the same part, the branch wins.

    The caller must hold the git operation lock and the workspace claim of the
    branch checkout. Either the update completes or the checkout is put back as
    it was, also when the request is cancelled.

    Args:
        branch: The checkout of the branch to update.
        name: Name of the branch.
        author: The Studio user the merge commit is written as, or None to
            write it as Rasa.

    Returns:
        The new head of the branch and the files where the branch's version
        replaced main's.

    Raises:
        InvalidBranchNameError: If `name` is invalid or is `main`.
        BranchNotFoundError: If the agent has no branch `name`.
        BranchUpdateError: If the checkout has uncommitted changes, unsaved
            files are in the way of main's changes, or the update cannot be
            completed.
    """
    await _require_branch_besides_main(branch, name)
    git_service = branch.git_service
    _, behind = await _ahead_behind(branch, name)
    branch_sha = await git_service.get_current_commit_sha()
    if behind == 0:
        return UpdateBranchResult(sha=branch_sha, updated=False, kept_from_branch=[])
    if await git_service.has_uncommitted_changes():
        raise BranchUpdateError(
            "uncommitted_changes", f"{name} has uncommitted changes. Save them first."
        )

    main_sha = (
        await git_service.run_git_command(
            ["rev-parse", f"refs/heads/{DEFAULT_BRANCH}"], check_output=True
        )
        or ""
    ).strip()
    commit_info = commit_info_for(author, f"Update {name} from main")
    paths = await _merge_main(git_service, name, main_sha, commit_info)
    kept = await _kept_from_branch(git_service, paths, branch_sha, main_sha)
    sha = await git_service.get_current_commit_sha()
    return UpdateBranchResult(sha=sha, updated=True, kept_from_branch=kept)


async def _merge_main(
    git_service: GitService, name: str, main_sha: str, commit_info: GitCommitInfo
) -> List[str]:
    """Merge `main_sha` into the checkout and return the paths both sides changed."""
    try:
        dry_run = await dry_run_merge(git_service, main_sha)
        if dry_run.has_type_clash:
            raise BranchUpdateError(
                "update_conflict",
                f"{name} and main have a different kind of item at the same path, "
                "like a file and a folder.",
            )
        await _merge_keeping_branch(
            git_service, name, main_sha, dry_run.moved_into_renamed_folder, commit_info
        )
    except (BranchUpdateError, asyncio.CancelledError):
        await abort_merge(git_service)
        raise
    except subprocess.CalledProcessError as error:
        await abort_merge(git_service)
        raise BranchUpdateError(
            "update_failed", f"Could not update {name} from main."
        ) from error
    return dry_run.paths


class DryRunResult(BaseModel):
    """What a merge that was tried without touching the checkout found."""

    model_config = ConfigDict(frozen=True)

    paths: List[str] = []
    moved_into_renamed_folder: FrozenSet[str] = frozenset()
    has_type_clash: bool = False
    conflicted: bool = False


async def dry_run_merge(git_service: GitService, other: str) -> DryRunResult:
    """Try merging `other` into HEAD and report the conflicts.

    Raises:
        subprocess.CalledProcessError: If `merge-tree` fails for a reason other
            than conflicts, such as an unknown commit.
    """
    try:
        await git_service.run_git_command(
            ["merge-tree", "--write-tree", "-z", "--name-only", other, "HEAD"],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError as error:
        if error.returncode != 1 or not error.stdout:
            raise
        return _parse_dry_run(error.stdout)
    return DryRunResult()


def _parse_dry_run(output: str) -> DryRunResult:
    """Parse the `merge-tree -z` output of a merge with conflicts.

    The output is the tree id, the conflicted paths, an empty token, then
    records of: path count, the paths, conflict type and message.
    """
    tokens = output.split("\0")
    split = tokens.index("", 1)
    paths = tokens[1:split]
    records = tokens[split + 1 :]
    suggested: Set[str] = set()
    in_other_conflicts: Set[str] = set()
    types: Set[str] = set()
    index = 0
    while index < len(records) and records[index]:
        count = int(records[index])
        record_paths = records[index + 1 : index + 1 + count]
        conflict_type = records[index + 1 + count]
        types.add(conflict_type)
        if conflict_type == "CONFLICT (directory rename suggested)":
            suggested.update(path for path in record_paths if path in paths)
        elif conflict_type.startswith("CONFLICT ("):
            in_other_conflicts.update(record_paths)
        index += count + 3
    # A suggested move only counts when no other conflict claims the path.
    # A rename/rename or rename/delete record means the file is not new.
    moved = suggested - in_other_conflicts
    return DryRunResult(
        paths=paths,
        moved_into_renamed_folder=frozenset(moved),
        has_type_clash=bool(types & _TYPE_CLASHES),
        conflicted=True,
    )


async def _merge_keeping_branch(
    git_service: GitService,
    name: str,
    main_sha: str,
    moved_into_renamed_folder: FrozenSet[str],
    commit_info: GitCommitInfo,
) -> None:
    """Merge `main_sha` into the checkout, settling every conflict for the branch.

    `-X ours` settles conflicting lines. A file deleted or renamed on one side
    still stops the merge, so those files are settled by hand before committing.
    The merge commit is written as `commit_info` says.
    """
    identity_env = commit_identity_env(commit_info)
    try:
        await git_service.run_git_command(
            ["merge", "-X", "ours", "--no-edit", "-m", commit_message(commit_info)]
            + [main_sha],
            env=identity_env,
            skip_error_logging=True,
        )
        return
    except subprocess.CalledProcessError as error:
        if not await merge_in_progress(git_service):
            raise BranchUpdateError(
                "uncommitted_changes",
                f"{name} has unsaved files in the way of main's changes. "
                "Save or remove them first.",
            ) from error
    for path, stages in (await _unmerged_stages(git_service)).items():
        if "2" in stages:
            await git_service.run_git_command(
                ["--literal-pathspecs", "checkout", "--ours", "--", path]
            )
            await git_service.run_git_command(
                ["--literal-pathspecs", "add", "--", path]
            )
        elif path in moved_into_renamed_folder:
            await git_service.run_git_command(
                ["--literal-pathspecs", "checkout", "--theirs", "--", path]
            )
            await git_service.run_git_command(
                ["--literal-pathspecs", "add", "--", path]
            )
        else:
            await git_service.run_git_command(
                ["--literal-pathspecs", "rm", "-q", "-f", "--", path]
            )
    await git_service.run_git_command(
        ["commit", "--no-edit", "--cleanup=strip"], env=identity_env
    )


async def merge_in_progress(git_service: GitService) -> bool:
    """Return whether the checkout has a merge in progress."""
    return await git_service.answers_yes(["rev-parse", "-q", "--verify", "MERGE_HEAD"])


async def _kept_from_branch(
    git_service: GitService, paths: List[str], branch_sha: str, main_sha: str
) -> List[str]:
    """List the paths where the branch's version replaced main's."""
    if not paths:
        return []
    base_sha = (
        await git_service.run_git_command(
            ["merge-base", branch_sha, main_sha], check_output=True
        )
        or ""
    ).strip()
    base, before, after, main = [
        await _tree_entries(git_service, rev)
        for rev in (base_sha, branch_sha, "HEAD", main_sha)
    ]
    return [
        path
        for path in paths
        if (path in base or path in before) and after.get(path) != main.get(path)
    ]


async def _tree_entries(git_service: GitService, rev: str) -> dict[str, str]:
    """Map each file of a commit to its mode and object id."""
    output = await git_service.run_git_command(
        ["ls-tree", "-r", "-z", rev], check_output=True
    )
    entries: dict[str, str] = {}
    # Entries look like "<mode> <type> <oid>\t<path>".
    for entry in (output or "").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            mode, _, oid = meta.split()
            entries[path] = f"{mode} {oid}"
    return entries


async def _unmerged_stages(git_service: GitService) -> dict[str, set[str]]:
    """Map each unmerged path to its index stages (2 is the branch's side)."""
    output = await git_service.run_git_command(
        ["ls-files", "-u", "-z"], check_output=True
    )
    stages: dict[str, set[str]] = {}
    # Entries look like "<mode> <oid> <stage>\t<path>".
    for entry in (output or "").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            stages.setdefault(path, set()).add(meta.split()[2])
    return stages


async def abort_merge(git_service: GitService) -> None:
    """Abort the merge in progress, if there is one."""
    try:
        await git_service.run_git_command(["merge", "--abort"], skip_error_logging=True)
    except subprocess.CalledProcessError:
        pass


async def discard_branch(
    main: Workspace, name: str, branch_checkout: Optional[Workspace] = None
) -> None:
    """Delete a branch and its checkout without merging it.

    The caller must hold the git operation lock of the main workspace.

    Args:
        main: The agent's main workspace.
        name: Name of the branch to delete.
        branch_checkout: The branch's checkout, or `None` if it has none.

    Raises:
        InvalidBranchNameError: If `name` is invalid or is `main`.
        BranchNotFoundError: If the agent has no branch `name`.
    """
    await _require_branch_besides_main(main, name)
    await _remove_branch_unlocked(main, branch_checkout, name)


async def branch_changes(main: Workspace, name: str) -> BranchChanges:
    """Return the files a branch changed since it left `main`.

    Paths are relative to the agent folder. Changes made on `main` after the
    branch started are not included.

    Args:
        main: The agent's main workspace.
        name: Name of the branch.

    Returns:
        The added, changed and removed files, each sorted.

    Raises:
        InvalidBranchNameError: If `name` is invalid or is `main`.
        BranchNotFoundError: If the agent has no branch `name`.
    """
    await _require_branch_besides_main(main, name)
    output = await main.git_service.run_git_command(
        [
            "diff",
            "--name-status",
            "--no-renames",
            "-z",
            f"refs/heads/{DEFAULT_BRANCH}...refs/heads/{name}",
        ],
        check_output=True,
    )
    fields = (output or "").split("\0")
    paths: dict[str, List[str]] = {"A": [], "M": [], "T": [], "D": []}
    for status, path in zip(fields[0::2], fields[1::2]):
        paths[status].append(path)
    return BranchChanges(
        added=sorted(paths["A"]),
        changed=sorted(paths["M"] + paths["T"]),
        removed=sorted(paths["D"]),
    )


async def _require_branch_besides_main(main: Workspace, name: str) -> None:
    validate_branch_name(name)
    if name == DEFAULT_BRANCH:
        raise InvalidBranchNameError(
            f"This works only on branches besides '{DEFAULT_BRANCH}'."
        )
    if await _resolve_commit(main, f"refs/heads/{name}") is None:
        raise BranchNotFoundError(
            f"Agent '{main.agent_id}' has no branch named '{name}'."
        )


async def _remove_branch_unlocked(
    main: Workspace, branch_checkout: Optional[Workspace], name: str
) -> None:
    git_service = main.git_service
    if branch_checkout is not None and branch_checkout.path.is_dir():
        await git_service.run_git_command(
            ["worktree", "remove", "--force", str(branch_checkout.path)]
        )
    await git_service.run_git_command(["worktree", "prune"])
    await git_service.run_git_command(["branch", "-D", name])
    await _delete_sync_state(git_service, name)


async def _delete_sync_state(git_service: GitService, name: str) -> None:
    """Delete a removed branch's sync ref and last push; creating it again does too."""
    await delete_last_push(git_service, name)
    try:
        await git_service.run_git_command(
            ["update-ref", "-d", sync_ref(name)], skip_error_logging=True
        )
    except subprocess.CalledProcessError:
        structlogger.warning("branches.sync_ref_not_deleted", branch=name)


async def list_versions(main: Workspace) -> List[VersionInfo]:
    """Return the published versions of an agent.

    Args:
        main: The agent's main workspace.

    Returns:
        The versions, newest first.
    """
    output = await main.git_service.run_git_command(
        ["for-each-ref", f"--format={_VERSION_FORMAT}%00", "refs/tags/v*"],
        check_output=True,
    )
    versions = []
    for record in (output or "").split("\0"):
        if not record.strip():
            continue
        name, peeled_sha, object_sha, created_at, body = record.strip("\n").split(
            _FIELD_SEPARATOR, maxsplit=4
        )
        match = _VERSION_TAG.match(name)
        if match is None:
            continue
        restored = _RESTORED_FROM.search(body)
        publishers = _PUBLISHED_BY.findall(body)
        versions.append(
            VersionInfo(
                version=int(match.group(1)),
                name=name,
                sha=peeled_sha or object_sha,
                created_at=datetime.fromisoformat(created_at),
                comment=_TRAILERS.sub("", body).strip() or None,
                restored_from=int(restored.group(1)) if restored else None,
                published_by=publishers[-1] if publishers else None,
            )
        )
    return sorted(versions, key=lambda version: version.version, reverse=True)
