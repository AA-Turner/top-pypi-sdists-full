"""Push an agent's branches to its repository in the background.

A write call that brings Git access asks for a sync. The sync compares each
local branch with its sync ref, the last remote head the builder saw, and
pushes the branches that are ahead with a fast-forward. It takes no git lock,
so a commit never waits for it, and it never makes a commit itself. A request
is only a hint: each pass checks every branch, so a lost request loses no data.
"""

import asyncio
import time
from typing import Callable, Dict, List, NamedTuple, Optional

import structlog
from sanic.request import Request

from rasa.builder.constants import HEADER_AGENT_ID, HEADER_USER_ID
from rasa.builder.git_access import GitAccessUnavailable, read_git_access
from rasa.builder.git_push_failure import (
    PUSH_FAILURE_ANSWERS,
    GitPushFailure,
    PushFailureAnswer,
)
from rasa.builder.git_push_record import record_push, record_push_failure
from rasa.builder.git_remote import (
    GitBranchDivergedError,
    GitBranchNameConflictError,
    GitCommandError,
    check_branch_name,
    check_repository_settings,
    forget_another_repository,
    list_refs,
    push_failure_answer,
    push_sha,
    remote_branch_for,
)
from rasa.builder.git_service import SYNC_REF_PREFIX, GitService
from rasa.builder.logging_utils import capture_exception_with_context
from rasa.builder.models import GitAccess, GitPushResponse, GitPushStatus
from rasa.builder.workspace import DEFAULT_BRANCH

structlogger = structlog.get_logger()

UNREACHABLE_RETRY_SECONDS = 60
_UNREACHABLE_CODE = PUSH_FAILURE_ANSWERS[GitPushFailure.UNREACHABLE].code
_WRITE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# A pull brings a read-only token, so a push with it would fail as refused.
# The explicit push has just pushed, and records its own failure.
_SKIPPED_PATH_SUFFIXES = ("/git/pull", "/git/push")
_STUDIO_AUTHENTICATED = "studio_authenticated"
_HEADS = "refs/heads/"


class _SyncRequest(NamedTuple):
    access: GitAccess
    user_id: Optional[str]


class _Failure(NamedTuple):
    head: str
    code: str
    at: float


class AgentSync:
    """Keep one agent's branches in step with its repository."""

    def __init__(
        self,
        agent_id: str,
        git_service: GitService,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Sync the agent whose `main` checkout `git_service` serves.

        Branch checkouts share their refs with `main`, so one checkout reaches
        every branch.
        """
        self.agent_id = agent_id
        self.lock = asyncio.Lock()
        self._git_service = git_service
        self._clock = clock
        self._repository_url: Optional[str] = None
        self._waiting: Optional[_SyncRequest] = None
        self._task: Optional[asyncio.Task] = None
        self._failures: Dict[str, _Failure] = {}

    def request(self, access: GitAccess, user_id: Optional[str] = None) -> asyncio.Task:
        """Ask for a sync with `access` and return the task that runs it.

        Does not wait for git. The newest access replaces one still waiting.
        `user_id` names the Studio user whose call brought the access, for
        the log.
        """
        self._waiting = _SyncRequest(access, user_id)
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._drain())
        return self._task

    def forget_failures(self) -> None:
        """Let the next sync retry every branch that failed."""
        self._failures.clear()

    async def _drain(self) -> None:
        while True:
            async with self.lock:
                waiting, self._waiting = self._waiting, None
                if waiting is None:
                    return
                try:
                    await self._sync_branches(waiting)
                except Exception as exc:
                    self._report(exc, branch=None)

    async def _sync_branches(self, waiting: _SyncRequest) -> None:
        access = waiting.access
        if access.url != self._repository_url:
            self.forget_failures()
            self._repository_url = access.url
        await forget_another_repository(self._git_service, access.url)
        refs = await list_refs(self._git_service, _HEADS, SYNC_REF_PREFIX)
        heads, synced = refs[_HEADS], refs[SYNC_REF_PREFIX]
        ahead: List[str] = []
        for branch in sorted(heads, key=lambda name: name != DEFAULT_BRANCH):
            try:
                if await self._should_push(access, branch, heads[branch], synced):
                    ahead.append(branch)
            except Exception as exc:
                self._report(exc, branch=branch)
        if not ahead:
            return
        try:
            await check_repository_settings(self._git_service)
        except GitCommandError as exc:
            for branch in ahead:
                await self._fail(branch, heads[branch], push_failure_answer(exc))
            return
        for index, branch in enumerate(ahead):
            try:
                failure = await self._push(
                    waiting, branch, heads[branch], synced.get(branch)
                )
            except Exception as exc:
                self._report(exc, branch=branch)
                continue
            if failure is not None and failure.code == _UNREACHABLE_CODE:
                # Each further branch would hold the lock up to the timeout too.
                for rest in ahead[index + 1 :]:
                    await self._remember_failure(rest, heads[rest], failure)
                return

    async def _should_push(
        self, access: GitAccess, branch: str, head: str, synced: Dict[str, str]
    ) -> bool:
        """Apply the sync rule; record a branch that cannot be pushed."""
        remote_head = synced.get(branch)
        if remote_head == head or self._remembers_failure(branch, head):
            return False
        try:
            check_branch_name(branch, access)
        except GitBranchNameConflictError as exc:
            await self._fail(branch, head, push_failure_answer(exc))
            return False
        if remote_head is None or await self._is_ancestor(remote_head, head):
            return True
        if not await self._is_ancestor(head, remote_head):
            await self._fail(
                branch, head, push_failure_answer(GitBranchDivergedError(branch))
            )
        return False

    async def _is_ancestor(self, ancestor: str, descendant: str) -> bool:
        return await self._git_service.answers_yes(
            ["merge-base", "--is-ancestor", ancestor, descendant]
        )

    def _remembers_failure(self, branch: str, head: str) -> bool:
        failure = self._failures.get(branch)
        if failure is None:
            return False
        if failure.code == _UNREACHABLE_CODE:
            return self._clock() - failure.at < UNREACHABLE_RETRY_SECONDS
        return failure.head == head

    async def _push(
        self, waiting: _SyncRequest, branch: str, head: str, synced: Optional[str]
    ) -> Optional[PushFailureAnswer]:
        """Push one branch, log the attempt, and return its failure, if any."""
        access = waiting.access
        started = time.monotonic()
        failure: Optional[PushFailureAnswer] = None
        try:
            await push_sha(self._git_service, access, branch, head, synced)
        except GitCommandError as exc:
            failure = push_failure_answer(exc)
        structlogger.info(
            "agent_sync.push",
            agent_id=self.agent_id,
            branch=branch,
            user_id=waiting.user_id,
            head=head,
            synced=synced,
            outcome="failed" if failure else "pushed",
            failure=failure.code if failure else None,
            duration_ms=round((time.monotonic() - started) * 1000),
        )
        if failure is not None:
            await self._remember_failure(branch, head, failure)
            return failure
        self._failures.pop(branch, None)
        await record_push(
            self._git_service,
            branch,
            GitPushResponse(
                commit_sha=head,
                branch=remote_branch_for(branch, access),
                pushed=True,
                status=GitPushStatus.PUSHED,
            ),
        )
        return None

    async def _fail(self, branch: str, head: str, answer: PushFailureAnswer) -> None:
        """Record a branch that the sync does not push."""
        await self._remember_failure(branch, head, answer)
        structlogger.info(
            "agent_sync.not_pushed",
            agent_id=self.agent_id,
            branch=branch,
            head=head,
            failure=answer.code,
        )

    async def _remember_failure(
        self, branch: str, head: str, answer: PushFailureAnswer
    ) -> None:
        self._failures[branch] = _Failure(head, answer.code, self._clock())
        await record_push_failure(self._git_service, branch, answer)

    def _report(self, exc: Exception, branch: Optional[str]) -> None:
        capture_exception_with_context(
            exc,
            "agent_sync.unexpected_error",
            extra={"agent_id": self.agent_id, "branch": branch},
        )


class AgentSyncRegistry:
    """Hold one `AgentSync` per agent for the life of the process."""

    def __init__(self) -> None:
        """Start with no agent."""
        self._syncs: Dict[str, AgentSync] = {}

    def for_agent(self, agent_id: str, git_service: GitService) -> AgentSync:
        """Return the agent's sync, made on first use with its `main` checkout."""
        sync = self._syncs.get(agent_id)
        if sync is None:
            sync = AgentSync(agent_id, git_service)
            self._syncs[agent_id] = sync
        return sync


def mark_studio_authenticated(request: Request) -> None:
    """Note that Studio's access token on the request was verified."""
    setattr(request.ctx, _STUDIO_AUTHENTICATED, True)


def request_sync_after_write(request: Request, registry: AgentSyncRegistry) -> None:
    """Ask for a background push after a write call that brought Git access.

    Only a call whose Studio token was verified counts: the access header
    itself is not signed. Reads the access from the request's own headers, so
    a later request on the same connection never pushes with it. Waits for
    no git command.

    Raises:
        InvalidAgentIdError: If the agent header is not a valid agent id.
    """
    if (
        request.method not in _WRITE_METHODS
        or request.path.endswith(_SKIPPED_PATH_SUFFIXES)
        or not getattr(request.ctx, _STUDIO_AUTHENTICATED, False)
    ):
        return
    agent_id = request.headers.get(HEADER_AGENT_ID)
    if not agent_id:
        return
    try:
        access = read_git_access(request.headers)
    except GitAccessUnavailable:
        access = None
    if access is None:
        structlogger.debug("agent_sync.no_access", agent_id=agent_id)
        return
    main = request.app.ctx.workspace_manager.get(agent_id)
    if main is not None:
        registry.for_agent(agent_id, main.project_generator.git_service).request(
            access, request.headers.get(HEADER_USER_ID)
        )
