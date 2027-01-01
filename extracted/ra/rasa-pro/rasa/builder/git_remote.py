"""Push an agent's branch, with its history, to a remote Git repository.

Studio's proxy sends the repository and a credential with each push call.
The credential is passed to git as an HTTP header through the environment, so
it never appears in a command line, a log line, the repository config or the
reflog. No remote is stored.

Git reads only the agent repository's own settings, and only those that `git init`
and the builder write. System and global settings and hooks are ignored. Any
other setting could send the push elsewhere, change how TLS is checked, or start
a program, which would inherit the credential with the environment.

A push never rewrites history, on the remote or in the agent: commits keep the
authors they were written with, and the remote only gains commits. A remote with
unrelated history gets one merge commit on top, written as the Studio user.
"""

import asyncio
import os
import subprocess
from contextlib import AsyncExitStack, asynccontextmanager
from typing import (
    AsyncIterator,
    Awaitable,
    Callable,
    Dict,
    List,
    Optional,
    Type,
    Union,
)

import structlog

from rasa.builder.commit_authors import STUDIO_APP_CO_AUTHOR, git_author_name
from rasa.builder.git_push_failure import (
    BRANCH_BUSY_ANSWER,
    BRANCH_NAME_CONFLICT_CODE,
    PUSH_FAILURE_ANSWERS,
    REPOSITORY_ERROR_ANSWER,
    GitPushFailure,
    PushFailureAnswer,
    classify_push_failure,
    main_sent_answer,
)
from rasa.builder.git_push_record import (
    is_synced_repository,
    record_push,
    start_synced_repository,
)
from rasa.builder.git_service import (
    SYNC_REF_PREFIX,
    GitOperationInProgressError,
    GitService,
    sync_ref,
)
from rasa.builder.models import (
    GitAccess,
    GitPullStatus,
    GitPushResponse,
    GitPushStatus,
)
from rasa.builder.workspace import DEFAULT_BRANCH

structlogger = structlog.get_logger()

PUSH_COMMIT_SUBJECT = "Add the agent from Rasa Studio"
LOW_SPEED_LIMIT_BYTES_PER_SECOND = 1000
LOW_SPEED_TIME_SECONDS = 60
REMOTE_COMMAND_TIMEOUT_SECONDS = 120


def remote_command_limit(cpu_count: Optional[int]) -> int:
    """Return how many remote git commands may run at once.

    Git runs on the default thread pool, which has `min(32, cpu_count + 4)`
    threads. During a Git host outage each remote command holds a thread for
    up to the timeout, so half the pool stays free for local commits.
    """
    return max(2, min(32, (cpu_count or 1) + 4) // 2)


_REMOTE_COMMAND_SLOTS = asyncio.Semaphore(remote_command_limit(os.cpu_count()))

_ALLOWED_PROTOCOLS = "https"
_ACCESS_REFUSED_MARKERS = (
    "returned error: 401",
    "returned error: 403",
    "Authentication failed",
)
_SYMLINK_MODE = "120000"
_CHANGE_VERBS = {"A": "added", "M": "changed", "D": "removed"}

_ALLOWED_REPOSITORY_SETTINGS = frozenset(
    {
        "core.repositoryformatversion",
        "core.filemode",
        "core.bare",
        "core.logallrefupdates",
        "core.ignorecase",
        "core.precomposeunicode",
        "core.symlinks",
        "user.name",
        "user.email",
        # An agent imported from GitHub keeps the origin its clone wrote. The push
        # and pull pass the URL, so git never resolves this remote.
        "remote.origin.url",
        "remote.origin.fetch",
        # Only the extensions of the repository's format; others, such as
        # `extensions.partialclone`, make git fetch from elsewhere.
        "extensions.objectformat",
        "extensions.refstorage",
        "extensions.worktreeconfig",
    }
)
_ALLOWED_BRANCH_KEYS = (".remote", ".merge")
_REPOSITORY_SCOPES = ("local", "worktree")
_ISOLATED_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
_REF_LOCKED_MARKER = "cannot lock ref"


class GitCommandError(Exception):
    """Raised when a git command of the push fails.

    The message holds git's own output for the log. It can name the repository
    URL, so it is not for the caller.
    """

    def __init__(self, message: str, returncode: Optional[int] = None) -> None:
        """Keep git's exit code, or None when git did not exit on its own."""
        super().__init__(message)
        self.returncode = returncode


class GitPushError(GitCommandError):
    """Raised when the remote rejects a fetch or push, or cannot be reached."""

    def __init__(
        self,
        message: str,
        returncode: Optional[int] = None,
        failure: GitPushFailure = GitPushFailure.UNKNOWN,
    ) -> None:
        """Keep git's exit code and why the remote did not take the push."""
        super().__init__(message, returncode)
        self.failure = failure


class GitRepositoryError(GitCommandError):
    """Raised when the agent's own repository fails a command or is refused."""


class GitBranchNameConflictError(GitPushError):
    """Raised when the checkout's branch has the remote default branch's name."""


class GitBranchDivergedError(GitPushError):
    """Raised when the remote branch has commits the agent's branch lacks."""


class GitBranchBusyError(GitCommandError):
    """Raised when the checkout's branch needed a merge commit while it was busy."""


class GitPartialPushError(GitCommandError):
    """Raised when main went to the remote but the checkout's own branch did not."""

    def __init__(self, branch: str, cause: GitCommandError) -> None:
        """Keep the branch that was not pushed and why."""
        super().__init__(str(cause), cause.returncode)
        self.branch = branch
        self.cause = cause


class UnsafeRepositoryConfigError(GitRepositoryError):
    """Raised when the repository has Git settings that git could use against it."""


def push_failure_answer(exc: GitCommandError) -> PushFailureAnswer:
    """Return the code and message a caller gets for a failed push.

    Git's own output can name the repository URL, so only the branch name
    conflict passes its message on: the builder wrote it.
    """
    if isinstance(exc, GitPartialPushError):
        return main_sent_answer(exc.branch, push_failure_answer(exc.cause))
    if isinstance(exc, GitBranchNameConflictError):
        return PushFailureAnswer(BRANCH_NAME_CONFLICT_CODE, str(exc), str(exc))
    if isinstance(exc, GitBranchBusyError):
        return BRANCH_BUSY_ANSWER
    if isinstance(exc, GitBranchDivergedError):
        return PUSH_FAILURE_ANSWERS[GitPushFailure.NOT_FAST_FORWARD]
    if isinstance(exc, GitPushError):
        return PUSH_FAILURE_ANSWERS[exc.failure]
    return REPOSITORY_ERROR_ANSWER


async def list_refs(
    git_service: GitService, *prefixes: str
) -> Dict[str, Dict[str, str]]:
    """Return the commit of each ref under `prefixes`, by prefix and by name below it.

    One `for-each-ref` reads every prefix, so the refs come from one moment.
    """
    listing = await git_service.run_git_command(
        ["for-each-ref", "--format=%(refname) %(objectname)", *prefixes],
        check_output=True,
    )
    refs: Dict[str, Dict[str, str]] = {prefix: {} for prefix in prefixes}
    for line in (listing or "").splitlines():
        ref, _, commit_sha = line.partition(" ")
        prefix = next(prefix for prefix in prefixes if ref.startswith(prefix))
        refs[prefix][ref[len(prefix) :]] = commit_sha
    return refs


async def forget_another_repository(git_service: GitService, url: str) -> None:
    """Drop the sync refs and last pushes kept for a repository other than `url`.

    Studio connects and disconnects a repository without calling the builder,
    so the first push or fetch to a new URL still finds the old repository's
    state. Safe without the git lock.
    """
    if await is_synced_repository(git_service, url):
        return
    synced = await list_refs(git_service, SYNC_REF_PREFIX)
    for local_branch, commit_sha in synced[SYNC_REF_PREFIX].items():
        try:
            await git_service.delete_sync_ref(local_branch, commit_sha)
        except subprocess.CalledProcessError:
            # The next push or fetch tries again, as the repository stays unknown.
            structlogger.warning("git_remote.sync_ref_not_deleted")
            return
    await start_synced_repository(git_service, url)


def check_branch_name(local_branch: str, access: GitAccess) -> None:
    """Refuse a branch that has the name of the repository's default branch.

    Raises:
        GitBranchNameConflictError: If `local_branch` is not the agent's main but
            has the name of the branch that gets the agent's main.
    """
    if local_branch != DEFAULT_BRANCH and local_branch == access.branch:
        raise GitBranchNameConflictError(
            f"The branch '{local_branch}' has the same name as the repository's "
            "default branch, which gets the agent's main. Rename the branch "
            "to push it."
        )


def remote_branch_for(local_branch: str, access: GitAccess) -> str:
    """Return the remote branch that `local_branch` is mirrored to."""
    return access.branch if local_branch == DEFAULT_BRANCH else local_branch


def _remote_env(access: GitAccess) -> Dict[str, str]:
    """Return the environment that authenticates git against the remote."""
    authorization = access.authorization
    return {
        **_ISOLATED_ENV,
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_ALLOW_PROTOCOL": _ALLOWED_PROTOCOLS,
        "GIT_ASKPASS": "true",
        # Keeps git's messages in English, which `classify_push_failure` reads.
        "LC_ALL": "C",
        # A missing object must fail the push, not be fetched from a promisor
        # remote, which would get the credential too.
        "GIT_NO_LAZY_FETCH": "1",
        # Abort a stalled transfer, which would otherwise hold the git lock forever.
        "GIT_HTTP_LOW_SPEED_LIMIT": str(LOW_SPEED_LIMIT_BYTES_PER_SECOND),
        "GIT_HTTP_LOW_SPEED_TIME": str(LOW_SPEED_TIME_SECONDS),
        "GIT_CONFIG_COUNT": "9",
        "GIT_CONFIG_KEY_0": "http.extraHeader",
        "GIT_CONFIG_VALUE_0": f"Authorization: {authorization.get_secret_value()}",
        # Ignore whatever helper the host has; only the header authenticates.
        "GIT_CONFIG_KEY_1": "credential.helper",
        "GIT_CONFIG_VALUE_1": "",
        "GIT_CONFIG_KEY_2": "core.hooksPath",
        "GIT_CONFIG_VALUE_2": os.devnull,
        # The command inherits this environment, the header included.
        "GIT_CONFIG_KEY_3": "core.alternateRefsCommand",
        "GIT_CONFIG_VALUE_3": "",
        # A submodule fetch would send the header to the submodule's own URL.
        "GIT_CONFIG_KEY_4": "fetch.recurseSubmodules",
        "GIT_CONFIG_VALUE_4": "false",
        "GIT_CONFIG_KEY_5": "submodule.recurse",
        "GIT_CONFIG_VALUE_5": "false",
        "GIT_CONFIG_KEY_6": "push.recurseSubmodules",
        "GIT_CONFIG_VALUE_6": "no",
        # An automatic gc would run on after the timeout kills the command.
        "GIT_CONFIG_KEY_7": "gc.auto",
        "GIT_CONFIG_VALUE_7": "0",
        "GIT_CONFIG_KEY_8": "maintenance.auto",
        "GIT_CONFIG_VALUE_8": "false",
    }


def _is_allowed_setting(name: str) -> bool:
    return name in _ALLOWED_REPOSITORY_SETTINGS or (
        name.startswith("branch.") and name.endswith(_ALLOWED_BRANCH_KEYS)
    )


def _setting_label(name: str) -> str:
    """Name a setting without its subsection, which may hold a URL."""
    parts = name.split(".")
    return f"{parts[0]}.*.{parts[-1]}" if len(parts) > 2 else name


async def check_repository_settings(git_service: GitService) -> None:
    """Refuse a repository whose settings git could use against the push.

    Raises:
        UnsafeRepositoryConfigError: If the repository has a setting outside
            the allowed ones.
        GitRepositoryError: If git cannot list the settings.
    """
    listing = await _run_local(
        git_service,
        ["config", "--list", "--name-only", "--show-scope", "--includes"],
        _ISOLATED_ENV,
    )
    names = [
        line.split("\t", 1)[1].lower()
        for line in (listing or "").splitlines()
        if line.startswith(_REPOSITORY_SCOPES) and "\t" in line
    ]
    refused = sorted(
        {_setting_label(name) for name in names if not _is_allowed_setting(name)}
    )
    if refused:
        raise UnsafeRepositoryConfigError(
            "The agent's repository has Git settings that a push does not allow: "
            + ", ".join(refused)
        )


def _author_env(access: GitAccess) -> Dict[str, str]:
    """Return the environment that makes the Studio user author and committer."""
    name = git_author_name(access.author_name, access.author_email)
    return {
        "GIT_AUTHOR_NAME": name,
        "GIT_AUTHOR_EMAIL": access.author_email,
        "GIT_COMMITTER_NAME": name,
        "GIT_COMMITTER_EMAIL": access.author_email,
    }


def _merge_message(file_changes: Dict[str, int]) -> str:
    """Describe, in plain words, what the merge does to the repository's files.

    Args:
        file_changes: How many files the merge adds, changes and removes, keyed
            by the letter `git diff-tree --name-status` reports them with.
    """
    counts = [
        f"{file_changes[status]} {verb}"
        for status, verb in _CHANGE_VERBS.items()
        if file_changes.get(status)
    ]
    files = (
        f"The files now match the agent in Studio: {', '.join(counts)}."
        if counts
        else "The files already matched the agent in Studio."
    )
    return (
        f"{PUSH_COMMIT_SUBJECT}\n\n"
        "Rasa Studio joined the agent's history to this repository's. "
        f"{files} Earlier commits stay as they were.\n\n"
        f"Co-authored-by: {STUDIO_APP_CO_AUTHOR}"
    )


async def _file_changes(
    git_service: GitService, remote_head: str, head: str
) -> Dict[str, int]:
    """Count the files the agent adds, changes and removes on the remote."""
    listing = await _run_local(
        git_service,
        ["diff-tree", "-r", "--no-renames", "--name-status", remote_head, head],
        _ISOLATED_ENV,
    )
    statuses = [line[:1] for line in (listing or "").splitlines() if line]
    return {status: statuses.count(status) for status in _CHANGE_VERBS}


def _command_error(
    exc: subprocess.CalledProcessError, error_type: Type[GitCommandError]
) -> GitCommandError:
    return error_type((exc.stderr or "").strip() or str(exc), exc.returncode)


async def _run(
    git_service: GitService,
    args: List[str],
    env: Dict[str, str],
    error_type: Type[GitCommandError],
) -> Optional[str]:
    try:
        return await git_service.run_git_command(
            args, check_output=True, env=env, timeout=REMOTE_COMMAND_TIMEOUT_SECONDS
        )
    except subprocess.CalledProcessError as exc:
        raise _command_error(exc, error_type) from exc
    except subprocess.TimeoutExpired as exc:
        raise error_type(
            f"The repository did not answer within {REMOTE_COMMAND_TIMEOUT_SECONDS} "
            f"seconds (git {args[0]})"
        ) from exc


async def _run_remote(
    name: str, command: Callable[[], Awaitable[Optional[str]]]
) -> Optional[str]:
    """Run the git command `name` that talks to the remote.

    Raises:
        GitBranchDivergedError: If the remote refused a push that is not a
            fast-forward, because the remote branch moved on in between.
        GitPushError: If the remote failed in any other way, with the reason.
    """
    try:
        async with _REMOTE_COMMAND_SLOTS:
            return await command()
    except subprocess.CalledProcessError as exc:
        output = (exc.stderr or "").strip() or str(exc)
        failure = classify_push_failure(output)
        if failure == GitPushFailure.NOT_FAST_FORWARD:
            raise GitBranchDivergedError(output, exc.returncode, failure) from exc
        raise GitPushError(output, exc.returncode, failure) from exc
    except subprocess.TimeoutExpired as exc:
        raise GitPushError(
            f"The repository did not answer within {REMOTE_COMMAND_TIMEOUT_SECONDS} "
            f"seconds (git {name})",
            failure=GitPushFailure.UNREACHABLE,
        ) from exc


async def _run_local(
    git_service: GitService, args: List[str], env: Dict[str, str]
) -> Optional[str]:
    """Run a git command on the agent's own repository."""
    return await _run(git_service, args, env, GitRepositoryError)


async def _fetch_remote_branch(
    git_service: GitService, access: GitAccess, local_branch: str
) -> bool:
    """Fetch the remote branch of `local_branch` into its sync ref, if it exists.

    The fetch writes only the sync ref, not `FETCH_HEAD`, so it needs no git
    lock. A pull's fetch that moves the sync ref meanwhile makes git refuse
    the update, so the fetch then runs once more.

    Returns:
        Whether the remote branch exists.
    """
    env = _remote_env(access)
    remote_branch = remote_branch_for(local_branch, access)
    refs = await _run_remote(
        "ls-remote",
        lambda: git_service.run_git_command(
            ["ls-remote", access.url, f"refs/heads/{remote_branch}"],
            check_output=True,
            env=env,
            timeout=REMOTE_COMMAND_TIMEOUT_SECONDS,
        ),
    )
    if not refs:
        return False

    async def fetch() -> Optional[str]:
        return await git_service.run_git_command(
            _sync_fetch_args(access, local_branch),
            check_output=True,
            env=env,
            timeout=REMOTE_COMMAND_TIMEOUT_SECONDS,
        )

    try:
        await _run_remote("fetch", fetch)
    except GitPushError as exc:
        if _REF_LOCKED_MARKER not in str(exc):
            raise
        await _run_remote("fetch", fetch)
    return True


async def _merge_base(git_service: GitService, *args: str) -> bool:
    """Run `git merge-base` and answer whether it found what it was asked."""
    try:
        return await git_service.answers_yes(["merge-base", *args])
    except subprocess.CalledProcessError as exc:
        raise _command_error(exc, GitRepositoryError) from exc


async def _merge_commit(
    git_service: GitService, access: GitAccess, remote_head: str, head: str
) -> str:
    """Join unrelated remote history to the branch, keeping the agent's files."""
    message = _merge_message(await _file_changes(git_service, remote_head, head))
    sha = await _run_local(
        git_service,
        [
            "commit-tree",
            f"{head}^{{tree}}",
            "-p",
            remote_head,
            "-p",
            head,
            "-m",
            message,
        ],
        _author_env(access),
    )
    return str(sha)


async def _read_sync_ref(git_service: GitService, local_branch: str) -> Optional[str]:
    """Return the commit the sync ref of `local_branch` points at, or None."""
    try:
        sha = await git_service.run_git_command(
            ["rev-parse", "-q", "--verify", sync_ref(local_branch)],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return None
    return str(sha).strip() or None


async def _set_sync_ref(
    git_service: GitService,
    local_branch: str,
    commit_sha: str,
    synced: Optional[str],
) -> None:
    """Move the sync ref from `synced` to `commit_sha`.

    A pull's fetch that moved the sync ref meanwhile saw a newer remote head,
    so its value stays.
    """
    try:
        await git_service.move_sync_ref(local_branch, commit_sha, synced)
    except subprocess.CalledProcessError:
        structlogger.warning(
            "git_remote.sync_ref_not_set", branch=local_branch, commit_sha=commit_sha
        )


async def push_sha(
    git_service: GitService,
    access: GitAccess,
    local_branch: str,
    commit_sha: str,
    synced: Optional[str],
) -> None:
    """Push `commit_sha` to the remote branch of `local_branch` and record it.

    Never force-pushes: the remote refuses anything but a fast-forward.

    Raises:
        GitBranchDivergedError: If the remote branch moved on and the push is
            not a fast-forward.
        GitPushError: If the remote cannot be reached or rejects the push.
    """
    remote_branch = remote_branch_for(local_branch, access)
    env = _remote_env(access)
    await _run_remote(
        "push",
        lambda: git_service.push_commit(
            access.url,
            commit_sha,
            remote_branch,
            env,
            REMOTE_COMMAND_TIMEOUT_SECONDS,
        ),
    )
    await _set_sync_ref(git_service, local_branch, commit_sha, synced)
    structlogger.info("git_remote.pushed", branch=remote_branch, commit_sha=commit_sha)


async def _push_ref(
    git_service: GitService,
    main_git_service: GitService,
    access: GitAccess,
    local_branch: str,
) -> GitPushResponse:
    """Push `local_branch`, with its history, to its remote branch.

    Afterwards the sync ref of `local_branch` points at the remote head.

    An empty remote branch, or one whose head is already in the history of
    `local_branch`, gets the commits as they are, without the git lock. One
    with unrelated commits, such as a new repository's first commit, gets a
    merge commit on top, authored by the Studio user, that joins both
    histories and holds exactly the agent's files. `local_branch` then moves
    to that merge, so the next push fast-forwards. Only this merge holds the
    git locks, because it writes a commit and moves the branch. Never
    force-pushes.

    Raises:
        GitBranchDivergedError: If the remote branch shares history with
            `local_branch` but has commits it lacks. Nothing is pushed.
        GitOperationInProgressError: If a merge commit is needed while another
            git operation runs on the checkout or on `main`'s checkout, or
            after a commit moved `local_branch` during the push.
    """
    remote_branch = remote_branch_for(local_branch, access)
    head = await _branch_head(git_service, local_branch)
    remote_exists = await _fetch_remote_branch(git_service, access, local_branch)
    synced = await _read_sync_ref(git_service, local_branch)
    remote_head = synced if remote_exists else None
    if remote_head and await _merge_base(
        git_service, "--is-ancestor", head, remote_head
    ):
        return GitPushResponse(
            commit_sha=remote_head,
            branch=remote_branch,
            pushed=False,
            status=(
                GitPushStatus.UP_TO_DATE
                if remote_head == head
                else GitPushStatus.BEHIND
            ),
        )

    commit_sha = head
    if remote_head and not await _merge_base(
        git_service, "--is-ancestor", remote_head, head
    ):
        if await _merge_base(git_service, remote_head, head):
            raise GitBranchDivergedError(
                f"The remote branch '{remote_branch}' has commits the agent's "
                f"'{local_branch}' does not have"
            )
        async with _held_for_push(git_service, main_git_service):
            if await _branch_head(git_service, local_branch) != head:
                raise GitOperationInProgressError(
                    f"A commit landed on '{local_branch}' during the push"
                )
            commit_sha = await _merge_commit(git_service, access, remote_head, head)
            await push_sha(git_service, access, local_branch, commit_sha, synced)
            await _adopt_merge(git_service, local_branch, commit_sha, head)
    else:
        await push_sha(git_service, access, local_branch, commit_sha, synced)
    return GitPushResponse(
        commit_sha=commit_sha,
        branch=remote_branch,
        pushed=True,
        status=GitPushStatus.PUSHED,
    )


async def _branch_head(git_service: GitService, local_branch: str) -> str:
    # A version tag such as `v1` would shadow a branch of the same name.
    return str(
        await _run_local(git_service, ["rev-parse", f"refs/heads/{local_branch}"], {})
    )


async def _adopt_merge(
    git_service: GitService, local_branch: str, merge: str, head: str
) -> None:
    """Move `local_branch` from `head` to the pushed merge, which has the same files.

    The move happens only while `local_branch` is still at `head`. Otherwise the
    next push reports the branch as diverged.
    """
    try:
        await _run_local(
            git_service, ["update-ref", f"refs/heads/{local_branch}", merge, head], {}
        )
    except GitRepositoryError as exc:
        structlogger.warning(
            "git_remote.merge_not_adopted",
            branch=local_branch,
            returncode=exc.returncode,
        )


@asynccontextmanager
async def _held_for_push(
    git_service: GitService, main_git_service: GitService
) -> AsyncIterator[None]:
    """Lock the checkout and, for a branch checkout, `main`'s checkout too.

    A push's merge can move `main`, which `main`'s checkout must not commit
    over meanwhile. `main` is locked first, as the branch routes do.
    """
    async with AsyncExitStack() as stack:
        if main_git_service is not git_service:
            await stack.enter_async_context(main_git_service.git_operation())
        await stack.enter_async_context(git_service.git_operation())
        yield


async def push_branch(
    git_service: GitService, main_git_service: GitService, access: GitAccess
) -> GitPushResponse:
    """Mirror the checkout's branch, and the agent's main, to the remote.

    The agent's `main` goes to the remote's default branch, `access.branch`.
    Any other branch goes to the remote branch of the same name, after `main`,
    so an empty remote gets its default branch first. Branch checkouts share
    the repository with `main`, so its commits are at hand. Tags are not pushed.
    The push holds no git lock, so commits go on meanwhile, unless a branch
    needs a merge commit. A local branch changes only then: it moves to that
    merge, which holds the same files.

    Args:
        git_service: The git service of the checkout to push.
        main_git_service: The git service of the agent's `main` checkout. It
            is `git_service` itself when the checkout is `main`.
        access: The repository and the credential to push with.

    Returns:
        The result for the checkout's own branch; `pushed` is true if any
        branch was pushed.

    Raises:
        GitOperationInProgressError: If a branch needs a merge commit while
            another git operation runs on the checkout or on `main`'s checkout,
            or a commit moved the branch during the push, and nothing was
            pushed.
        GitBranchNameConflictError: If the checkout's branch, other than `main`,
            has the name of the remote's default branch.
        GitBranchDivergedError: If a remote branch has commits the agent's
            branch lacks, on top of shared history.
        GitRepositoryError: If the agent's repository has settings a push does
            not allow, or a git command on it fails.
        GitPushError: If the remote cannot be reached or rejects the push.
        GitPartialPushError: If `main` went to the remote but the checkout's
            own branch did not, for example because it needed a merge commit
            while it was busy.
    """
    await check_repository_settings(git_service)
    await forget_another_repository(git_service, access.url)
    current = await git_service.get_current_branch()
    check_branch_name(current, access)
    main = await _push_ref(git_service, main_git_service, access, DEFAULT_BRANCH)
    if current == DEFAULT_BRANCH:
        return main
    await record_push(git_service, DEFAULT_BRANCH, main)
    try:
        own = await _push_ref(git_service, main_git_service, access, current)
    except GitOperationInProgressError as exc:
        if main.pushed:
            raise GitPartialPushError(current, GitBranchBusyError(str(exc))) from exc
        raise
    except GitCommandError as exc:
        if main.pushed:
            raise GitPartialPushError(current, exc) from exc
        raise
    return own.model_copy(
        update={"pushed": own.pushed or main.pushed, "status": _combined(main, own)}
    )


def _combined(main: GitPushResponse, own: GitPushResponse) -> GitPushStatus:
    """Report `behind` if either branch is, else `pushed` if either was pushed."""
    statuses = {main.status, own.status}
    if GitPushStatus.BEHIND in statuses:
        return GitPushStatus.BEHIND
    if GitPushStatus.PUSHED in statuses:
        return GitPushStatus.PUSHED
    return GitPushStatus.UP_TO_DATE


async def count_unpushed_commits(git_service: GitService) -> Optional[int]:
    """Count the checkout's commits that no sync ref has, or None if git can't.

    A commit that any branch already synced is on the repository, so a new
    branch counts only its own commits.
    """
    try:
        count = await git_service.run_git_command(
            ["rev-list", "--count", "HEAD", "--not", f"--glob={SYNC_REF_PREFIX}*"],
            check_output=True,
            skip_error_logging=True,
        )
    except subprocess.CalledProcessError:
        return None
    return int(count or 0)


def pull_status_for_fetch_error(stderr: str, has_sync_ref: bool) -> GitPullStatus:
    """Map the stderr of a failed fetch to the status a pull reports.

    A missing remote branch is `OK` when the branch was never synced, and
    `BRANCH_DELETED` when it was.
    """
    if "couldn't find remote ref" in stderr:
        return GitPullStatus.BRANCH_DELETED if has_sync_ref else GitPullStatus.OK
    if _REF_LOCKED_MARKER in stderr:
        return GitPullStatus.BUSY
    if any(marker in stderr for marker in _ACCESS_REFUSED_MARKERS):
        return GitPullStatus.ACCESS_REFUSED
    return GitPullStatus.UNREACHABLE


async def _tracks_unsafe_paths(git_service: GitService, commit: str) -> bool:
    """Tell whether `commit` tracks a symlink or a path the checkout ignores."""
    tree = await git_service.run_git_command(
        ["ls-tree", "-r", "-z", commit],
        check_output=True,
        decode_errors="surrogateescape",
    )
    entries = [entry.partition("\t") for entry in (tree or "").split("\0") if entry]
    if any(meta.startswith(_SYMLINK_MODE) for meta, _, _ in entries):
        return True
    return await _ignores_any(git_service, [path for _, _, path in entries])


async def _ignores_any(git_service: GitService, paths: List[str]) -> bool:
    # A merge or reset overwrites ignored files, such as `.env`, without asking.
    return await git_service.answers_yes(
        ["check-ignore", "-z", "--stdin"],
        stdin="\0".join(paths).encode("utf-8", errors="surrogateescape"),
    )


def _sync_fetch_args(access: GitAccess, local_branch: str) -> List[str]:
    remote_branch = remote_branch_for(local_branch, access)
    return [
        "fetch",
        "--no-tags",
        "--no-write-fetch-head",
        "--no-auto-maintenance",
        "--no-recurse-submodules",
        access.url,
        f"+refs/heads/{remote_branch}:{sync_ref(local_branch)}",
    ]


async def fetch_for_pull(
    git_service: GitService,
    access: GitAccess,
    local_branch: str,
    local_head: Optional[str],
    discard: bool = False,
) -> Union[str, GitPullStatus]:
    """Fetch the remote branch of `local_branch` into its sync ref.

    Runs without the git lock: the fetch only writes the sync ref. With
    `discard`, a branch that already has the remote head is not a stop.

    Returns:
        The remote head to merge, or the status to report when there is
        nothing to merge or the remote head cannot be merged.
    """
    try:
        await check_repository_settings(git_service)
    except UnsafeRepositoryConfigError:
        return _stopped(local_branch, GitPullStatus.UNSAFE_CONTENT)
    await forget_another_repository(git_service, access.url)
    ref = sync_ref(local_branch)
    had_sync_ref = await git_service.answers_yes(["rev-parse", "-q", "--verify", ref])
    try:
        async with _REMOTE_COMMAND_SLOTS:
            await git_service.run_git_command(
                _sync_fetch_args(access, local_branch),
                skip_error_logging=True,
                env=_remote_env(access),
                timeout=REMOTE_COMMAND_TIMEOUT_SECONDS,
            )
    except subprocess.CalledProcessError as exc:
        status = pull_status_for_fetch_error(exc.stderr or "", had_sync_ref)
        return _stopped(local_branch, status)
    except subprocess.TimeoutExpired:
        return _stopped(local_branch, GitPullStatus.UNREACHABLE)
    remote_head = str(
        await git_service.run_git_command(["rev-parse", ref], check_output=True)
    )
    if (
        not discard
        and local_head
        and await _merge_base(git_service, "--is-ancestor", remote_head, local_head)
    ):
        return _stopped(local_branch, GitPullStatus.OK)
    if await _tracks_unsafe_paths(git_service, remote_head):
        return _stopped(local_branch, GitPullStatus.UNSAFE_CONTENT)
    return remote_head


def _stopped(local_branch: str, status: GitPullStatus) -> GitPullStatus:
    structlogger.info(
        "git_remote.pull_fetch_stopped", branch=local_branch, status=status.value
    )
    return status
