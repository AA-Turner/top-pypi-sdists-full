"""Merging the fetched remote head of a branch into its checkout."""

import asyncio
import subprocess
import uuid
from pathlib import PurePosixPath
from typing import List, Optional, Union

import structlog
from pydantic import BaseModel, ConfigDict

from rasa.builder.agent_id import (
    read_agent_id,
    restore_agent_id_in_file,
    set_assistant_id,
)
from rasa.builder.branches import (
    BOT_IDENTITY,
    abort_merge,
    branches_besides_main,
    dry_run_merge,
    merge_in_progress,
)
from rasa.builder.git_service import GITIGNORE_FILE, GitService
from rasa.builder.models import GitPullStatus
from rasa.builder.thread_runner import complete_to_thread
from rasa.builder.workspace import DEFAULT_BRANCH, Workspace, is_agent_empty
from rasa.shared.project_structure import MANTLE_AGENT_FILE

structlogger = structlog.get_logger()

KEEP_AGENT_ID_MESSAGE = "Keep the agent id of this Studio agent"
IMPORT_AGENT_ID_MESSAGE = "Set the agent id of this Studio agent"
_UNTRACKED_IN_THE_WAY = "untracked working tree files would be overwritten"


class PullMergeResult(BaseModel):
    """The outcome of merging a remote head into a branch."""

    model_config = ConfigDict(frozen=True)

    status: GitPullStatus
    conflict_authors: List[str] = []


class GitPullError(Exception):
    """A pull failed after it changed the checkout, which was reset."""


async def merge_remote_head(
    checkout: Workspace, remote_head: str, assistant_id: Optional[str] = None
) -> PullMergeResult:
    """Merge `remote_head` into the branch checkout, keeping its `agent.id`.

    The caller must hold the workspace claim and the git operation lock of
    `checkout`. No outcome, a cancellation included, leaves a merge in
    progress, and a conflict leaves the branch unchanged.

    An empty `main` imports `remote_head` instead, see `pull_imports`.

    Args:
        checkout: The checkout of the branch.
        remote_head: The fetched head of the remote branch.
        assistant_id: The Studio assistant id an import sets as `agent.id`.

    Returns:
        `ok` after a merge or when the branch has the remote head,
        `uncommitted_changes` when unsaved files are in the way, `conflict`
        with the authors of the remote commits, `unsafe_content` when an
        import cannot set `agent.id`, or `agent_id_mismatch` when the imported
        `agent.id` is another one.

    Raises:
        GitPullError: If an aborted merge stayed in progress, or the agent id
            could not be kept, after resetting the checkout to its local head.
        subprocess.CalledProcessError: If git fails for another reason.
    """
    if await pull_imports(checkout):
        return await _import_remote_head(checkout, remote_head, assistant_id)
    git_service = checkout.git_service
    local_head = await git_service.get_current_commit_sha()
    previous_id = await _agent_id_at(git_service, local_head)
    if await git_service.has_uncommitted_changes():
        return PullMergeResult(status=GitPullStatus.UNCOMMITTED_CHANGES)
    if await git_service.answers_yes(
        ["merge-base", "--is-ancestor", remote_head, local_head]
    ):
        return PullMergeResult(status=GitPullStatus.OK)
    if not await git_service.answers_yes(["merge-base", local_head, remote_head]):
        return await _conflict(git_service, local_head, remote_head)
    if (await dry_run_merge(git_service, remote_head)).conflicted:
        return await _conflict(git_service, local_head, remote_head)
    try:
        result = await _merge_remote(git_service, local_head, remote_head)
        if result.status == GitPullStatus.OK:
            await _keep_agent_id_or_reset(checkout, local_head, previous_id)
    except asyncio.CancelledError:
        await _clean_up_after_cancel(checkout, local_head, previous_id)
        raise
    return result


async def discard_to_remote_head(
    checkout: Workspace,
    remote_head: str,
    expected_head: str,
    assistant_id: Optional[str] = None,
) -> PullMergeResult:
    """Reset the branch to `remote_head`, keeping its `agent.id`.

    The caller must hold the workspace claim and the git operation lock of
    `checkout`. The dropped head stays in the reflog. An empty `main` imports
    `remote_head` whatever `expected_head` is, see `pull_imports`.

    Args:
        checkout: The checkout of the branch.
        remote_head: The fetched head of the remote branch.
        expected_head: The branch head the client saw; another head means
            commits arrived since, and nothing changes.
        assistant_id: The Studio assistant id an import sets as `agent.id`.

    Returns:
        `ok` after the reset or when another branch head already has
        `remote_head`, `uncommitted_changes` when unsaved files are in the
        way, `conflict` with the authors of the remote commits when the
        branch head is not `expected_head`, `unsafe_content` when an import
        cannot set `agent.id`, or `agent_id_mismatch` when the imported
        `agent.id` is another one.

    Raises:
        GitPullError: If the agent id could not be kept, after resetting the
            checkout to its local head.
        subprocess.CalledProcessError: If git fails.
    """
    if await pull_imports(checkout):
        return await _import_remote_head(checkout, remote_head, assistant_id)
    git_service = checkout.git_service
    local_head = await git_service.get_current_commit_sha()
    if local_head != expected_head:
        if await git_service.answers_yes(
            ["merge-base", "--is-ancestor", remote_head, local_head]
        ):
            return PullMergeResult(status=GitPullStatus.OK)
        return await _conflict(git_service, local_head, remote_head)
    if await _unsaved_files_in_the_way(git_service, remote_head):
        return PullMergeResult(status=GitPullStatus.UNCOMMITTED_CHANGES)
    previous_id = await _agent_id_at(git_service, local_head)
    try:
        await git_service.run_git_command(["reset", "--hard", remote_head])
        structlogger.info(
            "branches.pull_discarded", local_head=local_head, remote_head=remote_head
        )
        await _keep_agent_id_or_reset(checkout, local_head, previous_id)
    except asyncio.CancelledError:
        await _clean_up_after_cancel(checkout, local_head, previous_id)
        raise
    return PullMergeResult(status=GitPullStatus.OK)


async def pull_imports(checkout: Workspace) -> bool:
    """Tell whether a pull into `checkout` imports the repository.

    It does for `main` while it has no commits, or only the builder's
    template commit, and the agent has no other branch: the agent has nothing
    of its own to merge. A branch started from the template commit would share
    no history with the imported `main`, so it could never be published.
    """
    return (
        checkout.branch == DEFAULT_BRANCH
        and await asyncio.to_thread(is_agent_empty, checkout)
        and not await branches_besides_main(checkout)
    )


async def _import_remote_head(
    checkout: Workspace, remote_head: str, assistant_id: Optional[str]
) -> PullMergeResult:
    """Point an empty `main` at `remote_head`, with `agent.id` set to `assistant_id`.

    The commit that fills a missing id is built before `main` moves, so a
    failure leaves the agent empty for the next pull. A template commit stays
    in the reflog. `reset --hard` replaces the builder's untracked `.gitignore`
    with a tracked one, and a commit adds the builder entries that it lacks.
    """
    git_service = checkout.git_service
    if await git_service.has_uncommitted_changes():
        return PullMergeResult(status=GitPullStatus.UNCOMMITTED_CHANGES)
    in_the_way = await _untracked_paths_in_the_way(git_service, remote_head)
    if set(in_the_way) - {GITIGNORE_FILE}:
        return PullMergeResult(status=GitPullStatus.UNCOMMITTED_CHANGES)
    imported = await _import_commit(git_service, remote_head, assistant_id)
    if isinstance(imported, GitPullStatus):
        structlogger.info(
            "branches.pull_import_refused",
            remote_head=remote_head,
            status=imported.value,
        )
        return PullMergeResult(status=imported)
    await git_service.run_git_command(["reset", "--hard", imported])
    await asyncio.to_thread(git_service.commit_builder_gitignore_entries)
    structlogger.info("branches.pull_imported", remote_head=remote_head, head=imported)
    return PullMergeResult(status=GitPullStatus.OK)


async def _import_commit(
    git_service: GitService, remote_head: str, assistant_id: Optional[str]
) -> Union[str, GitPullStatus]:
    """Return the commit an import points `main` at, or the status that refuses it.

    That is `remote_head` itself unless its `agent.yml` has no `agent.id`,
    which a commit on top fills with `assistant_id`. An `agent.id` other than
    `assistant_id` refuses the import with `agent_id_mismatch`. An `agent.yml`
    that cannot take the id (not UTF-8, not valid YAML, or no usable `agent`
    mapping) refuses it with `unsafe_content`.
    """
    if assistant_id is None:
        return remote_head
    try:
        agent_bytes = await git_service.read_file_at_commit(
            remote_head, MANTLE_AGENT_FILE
        )
    except subprocess.CalledProcessError:
        return remote_head
    try:
        agent_yml = agent_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return GitPullStatus.UNSAFE_CONTENT
    agent_id = read_agent_id(agent_yml)
    if agent_id == assistant_id:
        return remote_head
    if agent_id is not None:
        return GitPullStatus.AGENT_ID_MISMATCH
    updated, _ = set_assistant_id(assistant_id, agent_yml)
    if read_agent_id(updated) != assistant_id:
        return GitPullStatus.UNSAFE_CONTENT
    return await _commit_agent_yml(git_service, remote_head, updated)


async def _commit_agent_yml(
    git_service: GitService, parent: str, agent_yml: str
) -> str:
    """Commit `agent_yml` on top of `parent` without touching the checkout."""
    index_file = git_service.git_dir / f"import-index-{uuid.uuid4().hex}"
    env = {**BOT_IDENTITY, "GIT_INDEX_FILE": str(index_file)}
    try:
        await git_service.run_git_command(["read-tree", parent], env=env)
        blob = await git_service.run_git_command(
            ["hash-object", "-w", "--stdin"],
            check_output=True,
            stdin=agent_yml.encode("utf-8"),
        )
        await git_service.run_git_command(
            [
                "update-index",
                "--add",
                "--cacheinfo",
                f"100644,{blob},{MANTLE_AGENT_FILE}",
            ],
            env=env,
        )
        tree = await git_service.run_git_command(
            ["write-tree"], check_output=True, env=env
        )
        commit = await git_service.run_git_command(
            ["commit-tree", str(tree), "-p", parent, "-m", IMPORT_AGENT_ID_MESSAGE],
            check_output=True,
            env=env,
        )
    finally:
        index_file.unlink(missing_ok=True)
    return str(commit)


async def _unsaved_files_in_the_way(git_service: GitService, remote_head: str) -> bool:
    return await git_service.has_uncommitted_changes() or await _untracked_in_the_way(
        git_service, remote_head
    )


async def _untracked_in_the_way(git_service: GitService, remote_head: str) -> bool:
    """Tell whether `reset --hard remote_head` would replace an untracked path."""
    return bool(await _untracked_paths_in_the_way(git_service, remote_head))


async def _untracked_paths_in_the_way(
    git_service: GitService, remote_head: str
) -> List[str]:
    """List the untracked paths `reset --hard remote_head` would replace.

    A path is in the way when `remote_head` tracks it, tracks something below
    it, or tracks a file it lies below.
    """
    untracked = await git_service.run_git_command(
        ["ls-files", "--others", "--exclude-standard", "-z"],
        check_output=True,
        decode_errors="surrogateescape",
    )
    tracked = await git_service.run_git_command(
        ["ls-tree", "-r", "--name-only", "-z", remote_head],
        check_output=True,
        decode_errors="surrogateescape",
    )
    tracked_files = set(_split_nul(tracked))
    tracked_folders = {
        str(parent)
        for tracked_file in tracked_files
        for parent in PurePosixPath(tracked_file).parents
    }
    return [
        path
        for path in _split_nul(untracked)
        if path in tracked_files
        or path in tracked_folders
        or not tracked_files.isdisjoint(map(str, PurePosixPath(path).parents))
    ]


def _split_nul(output: Optional[str]) -> List[str]:
    return [name for name in (output or "").split("\0") if name]


async def _clean_up_after_cancel(
    checkout: Workspace, local_head: str, previous_id: Optional[str]
) -> None:
    """Abort a merge in progress, or keep the agent id after a merge or reset."""
    task = asyncio.current_task()
    # While the task counts a cancellation, each git command raises it again
    # once its process ends, which would stop the clean-up after one command.
    while task is not None and task.uncancel():
        pass
    if await merge_in_progress(checkout.git_service):
        await _abort_or_reset(checkout.git_service, local_head)
    else:
        await _keep_agent_id(checkout, previous_id)


async def _agent_id_at(git_service: GitService, commit_sha: str) -> Optional[str]:
    """Return the `agent.id` of the agent file in `commit_sha`, if it has one."""
    try:
        agent_yml = await git_service.read_file_at_commit(commit_sha, MANTLE_AGENT_FILE)
    except subprocess.CalledProcessError:
        return None
    return read_agent_id(agent_yml.decode("utf-8", errors="replace"))


async def _merge_remote(
    git_service: GitService, local_head: str, remote_head: str
) -> PullMergeResult:
    """Run the merge, undoing it when it stops."""
    try:
        await git_service.run_git_command(
            ["merge", "--no-edit", remote_head],
            env={**BOT_IDENTITY, "LC_ALL": "C"},
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError as error:
        if not await merge_in_progress(git_service):
            if _UNTRACKED_IN_THE_WAY in (error.stderr or ""):
                return PullMergeResult(status=GitPullStatus.UNCOMMITTED_CHANGES)
            raise
        await _abort_or_reset(git_service, local_head)
        return await _conflict(git_service, local_head, remote_head)
    return PullMergeResult(status=GitPullStatus.OK)


async def _conflict(
    git_service: GitService, local_head: str, remote_head: str
) -> PullMergeResult:
    authors = await _conflict_authors(git_service, local_head, remote_head)
    return PullMergeResult(status=GitPullStatus.CONFLICT, conflict_authors=authors)


async def _conflict_authors(
    git_service: GitService, local_head: str, remote_head: str
) -> List[str]:
    """List the authors of the remote commits the branch lacks, newest first."""
    output = await git_service.run_git_command(
        ["log", "--format=%an", f"{local_head}..{remote_head}"], check_output=True
    )
    return list(dict.fromkeys((output or "").splitlines()))


async def _abort_or_reset(git_service: GitService, local_head: str) -> None:
    """Abort the merge in progress, resetting to `local_head` if the abort fails.

    Raises:
        GitPullError: If the abort failed, after the reset.
    """
    await abort_merge(git_service)
    # A held index.lock fails the abort and leaves a checkout that looks clean.
    if not await merge_in_progress(git_service):
        return
    structlogger.error("branches.pull_abort_failed", local_head=local_head)
    await git_service.run_git_command(["reset", "--hard", local_head])
    raise GitPullError("A merge could not be aborted; the branch was reset.")


async def _keep_agent_id_or_reset(
    checkout: Workspace, local_head: str, previous_id: Optional[str]
) -> None:
    """Keep the agent id, or reset the checkout to `local_head` if that fails.

    Raises:
        GitPullError: If the agent id could not be kept, after the reset.
    """
    try:
        await _keep_agent_id(checkout, previous_id)
    except Exception as error:
        structlogger.error("branches.pull_agent_id_not_kept", local_head=local_head)
        await checkout.git_service.run_git_command(["reset", "--hard", local_head])
        raise GitPullError(
            "The agent id could not be kept; the branch was reset."
        ) from error


async def _keep_agent_id(checkout: Workspace, previous_id: Optional[str]) -> None:
    """Set `agent.id` back to `previous_id` and commit it if that changed the file.

    Commits with git directly: `commit_changes` takes the git lock the caller holds.
    """
    if previous_id is None:
        return
    async with complete_to_thread(
        restore_agent_id_in_file, checkout.path / MANTLE_AGENT_FILE, previous_id
    ):
        pass
    if await checkout.git_service.answers_yes(
        ["diff", "--quiet", "--", MANTLE_AGENT_FILE]
    ):
        return
    await checkout.git_service.run_git_command(
        ["commit", "-m", KEEP_AGENT_ID_MESSAGE, "--", MANTLE_AGENT_FILE],
        env=BOT_IDENTITY,
    )
