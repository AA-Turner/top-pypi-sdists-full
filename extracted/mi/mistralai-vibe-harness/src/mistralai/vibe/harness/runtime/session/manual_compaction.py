"""Manual context compaction between Turns, shared by every Host.

A client asks an idle Session to compact its model context. Core starts a
between-Turn compaction, its completion Actions run like any other, and Core
ends it with a `context_compacted` or `context_compaction_failed` observation.
A failure leaves the model context unchanged. Public history keeps the full
transcript. A compaction that sends a summary request gains one compaction
checkpoint, also when it fails; one that Core refuses to plan, because what it
must keep cannot fit, fails at once and adds none.

`ManualCompactionCoordinator` owns the compaction's lifetime for one
`SessionRuntime`: the callers waiting for an outcome, the one task that drives
the compaction, and the failure that stops it. The Runtime keeps the Core
transaction, the scheduler, and the gates that hold Turn starts and buffered
commands back while a compaction runs.
"""

import asyncio
from collections.abc import Awaitable, Callable
from typing import Literal, NoReturn

from ...core import protocol as core_protocol
from ..model import RuntimeModel
from ..task_ownership import wait_for_owned_task
from .commands import SessionCommandRejected, SessionCommandResult


class ContextCompacted(RuntimeModel):
    """The model context was replaced by `summary` and what Core carries after it."""

    type: Literal["compacted"] = "compacted"
    compaction_id: str
    summary: str


class ContextCompactionFailed(RuntimeModel):
    """The compaction ended without a usable summary; the model context is unchanged."""

    type: Literal["failed"] = "failed"
    compaction_id: str
    error: core_protocol.ProtocolError


type ManualCompactionOutcome = ContextCompacted | ContextCompactionFailed
type ContextCompactionResult = ManualCompactionOutcome | SessionCommandRejected
"""What a compaction request ends with: an outcome, or Core's refusal to start one."""


class ManualCompactionCoordinator:
    """Start, drive, and answer manual compactions for one Runtime.

    `compacting` reads whether Core runs a manual compaction now. `commit_start` commits
    Core's `compact` command and returns its transition, or the refusal. Under the
    Runtime's input lock it first calls `raise_if_stuck`, and it calls its callback with
    the committed transition before the compaction's Actions start. `advance` applies
    one result or waits for one and reports whether it did; it returns False once nothing
    runs. `has_pending_actions` reads whether Core still waits for an Action, so a driver
    that can no longer advance knows it is stuck. `closing` reads whether the Runtime
    closes. `notify_changed` wakes the Runtime's waiters.
    """

    def __init__(
        self,
        *,
        compacting: Callable[[], bool],
        commit_start: Callable[
            [str, Callable[[core_protocol.SessionTransition], None]],
            Awaitable[core_protocol.SessionTransition | SessionCommandRejected],
        ],
        advance: Callable[[], Awaitable[bool]],
        has_pending_actions: Callable[[], bool],
        closing: Callable[[], bool],
        notify_changed: Callable[[], None],
    ) -> None:
        self._compacting = compacting
        self._commit_start = commit_start
        self._advance = advance
        self._has_pending_actions = has_pending_actions
        self._closing = closing
        self._notify_changed = notify_changed
        # The callers still waiting, by compaction id; each removes its own.
        self._outcomes: dict[str, asyncio.Future[ManualCompactionOutcome]] = {}
        # The one task that drives a running compaction, whoever started it.
        self._driver: asyncio.Task[None] | None = None
        # Why that driver stopped before Core ended the compaction.
        self._failure: Exception | None = None

    @property
    def stuck(self) -> bool:
        """Whether a compaction runs that nothing in this Runtime drives to its end."""
        return self._failure is not None and self._compacting()

    def raise_if_stuck(self) -> None:
        if self.stuck:
            raise RuntimeError("Manual compaction failed and cannot end") from self._failure

    async def compact(self, extra_instructions: str) -> ContextCompactionResult:
        """Start a compaction and return its outcome once Core ends it.

        The start and the drive run in owned tasks: a cancelled caller stops waiting once
        the start is committed, and the compaction runs on to its end.
        """
        outcome: asyncio.Future[ManualCompactionOutcome] = (
            asyncio.get_running_loop().create_future()
        )
        start = asyncio.create_task(
            self._start(extra_instructions, outcome), name="harness-compaction-start"
        )
        started, cancellation = await wait_for_owned_task(
            start, failure_note="Manual compaction start also failed"
        )
        if cancellation is not None:
            if isinstance(started, str):
                self._outcomes.pop(started, None)
            raise cancellation
        if isinstance(started, SessionCommandRejected):
            return started
        try:
            if not outcome.done():
                try:
                    await asyncio.shield(self.ensure_driver())
                except Exception:
                    # Work after the end failed; the compaction itself is committed.
                    if not outcome.done():
                        raise
            if not outcome.done():
                if self._closing():
                    raise RuntimeError("Session Runtime is closed")
                raise RuntimeError(f"Manual compaction {started!r} ended without an outcome")
            return outcome.result()
        finally:
            self._outcomes.pop(started, None)

    def settle(self, transition: core_protocol.SessionTransition) -> None:
        """Answer the caller waiting for the compaction this transition ends, if any."""
        ended = find_manual_compaction_outcome(transition)
        if ended is None:
            return
        # The compaction a failed driver left has ended through another path.
        self._failure = None
        waiter = self._outcomes.get(ended.compaction_id)
        if waiter is not None and not waiter.done():
            waiter.set_result(ended)

    def ensure_driver(self) -> asyncio.Task[None]:
        """Return the one task that drives the running compaction, starting it if needed.

        A driver that failed is returned as it is, so every caller that joins it gets its error.
        """
        driver = self._driver
        if driver is None or (driver.done() and not self.stuck):
            driver = asyncio.create_task(self._drive(), name="harness-compaction")
            driver.add_done_callback(_consume_driver_result)
            self._driver = driver
        return driver

    async def close(self) -> None:
        """Wait for the driver to stop; the Runtime's closed scheduler ends it at its next step."""
        if self._driver is not None:
            await asyncio.gather(self._driver, return_exceptions=True)
        self.unbind()

    def unbind(self) -> None:
        """Drop Runtime callbacks so a closed Runtime leaves no reference cycle."""
        self._driver = None
        self._outcomes.clear()
        self._failure = None
        self._compacting = lambda: False
        self._commit_start = _closed_runtime
        self._advance = _closed_runtime
        self._has_pending_actions = lambda: False
        self._closing = lambda: True
        self._notify_changed = lambda: None

    async def _start(
        self,
        extra_instructions: str,
        outcome: asyncio.Future[ManualCompactionOutcome],
    ) -> str | SessionCommandRejected:
        compaction_id: str | None = None

        def register(transition: core_protocol.SessionTransition) -> None:
            # Runs under the commit's lock, before any of the compaction's Actions start, so
            # no result can end the compaction before its caller waits for the outcome.
            nonlocal compaction_id
            compaction_id = started_compaction_id(transition)
            # Core accepted a new compaction, so an earlier failed one has ended since: its
            # failure must not mark this one stuck.
            self._failure = None
            self._outcomes[compaction_id] = outcome
            self.settle(transition)

        try:
            committed = await self._commit_start(extra_instructions, register)
        except BaseException:
            # The caller never learns the id, so it cannot remove its waiter itself. A committed
            # compaction still ends through the driver, also for a Host that runs no `serve()`.
            if compaction_id is not None:
                self._outcomes.pop(compaction_id, None)
                if self._compacting() and not self._closing():
                    self.ensure_driver()
            raise
        if isinstance(committed, SessionCommandRejected):
            return committed
        if compaction_id is None:
            raise RuntimeError("Manual compaction committed without registering its caller")
        if self._compacting():
            self.ensure_driver()
        return compaction_id

    async def _drive(self) -> None:
        try:
            while self._compacting():
                if await self._advance():
                    continue
                if self._compacting() and not self._has_pending_actions():
                    raise RuntimeError("Manual compaction cannot make progress")
        except Exception as error:
            # A close stops the compaction; the saved state resumes it on reopen.
            if self._closing():
                return
            if self._compacting():
                # Waiters for the end would otherwise wait for a compaction nothing drives.
                self._failure = error
            raise
        finally:
            self._notify_changed()


def is_compacting_rejection(result: SessionCommandResult) -> bool:
    """Whether a command was refused only because a manual compaction runs."""
    return (
        isinstance(result, SessionCommandRejected)
        and isinstance(result.rejection, core_protocol.InvalidStateRejection)
        and result.rejection.state == "compacting"
    )


def find_manual_compaction_outcome(
    transition: core_protocol.SessionTransition,
) -> ManualCompactionOutcome | None:
    """The outcome a transition reports for a manual compaction, if it ends one."""

    for observation in transition.observations:
        if isinstance(observation, core_protocol.ManualContextCompactedObservation):
            return ContextCompacted(
                compaction_id=observation.compaction_id, summary=observation.summary
            )
        if isinstance(observation, core_protocol.ManualContextCompactionFailedObservation):
            return ContextCompactionFailed(
                compaction_id=observation.compaction_id, error=observation.error
            )
    return None


def started_compaction_id(transition: core_protocol.SessionTransition) -> str:
    """The identity of the manual compaction a `compact` command started."""

    outcome = find_manual_compaction_outcome(transition)
    if outcome is not None:
        return outcome.compaction_id
    for action in transition.actions:
        if isinstance(action, core_protocol.ManualCompactionLLMCallAction):
            return action.compaction_id
    raise RuntimeError("Core accepted a manual compaction without starting or ending one")


async def _closed_runtime(*_args: object) -> NoReturn:
    raise RuntimeError("Session Runtime is closed")


def _consume_driver_result(task: asyncio.Task[None]) -> None:
    # Callers that join the driver get its error; with none left, it must not be reported
    # as never retrieved.
    if not task.cancelled():
        task.exception()


__all__ = [
    "ContextCompacted",
    "ContextCompactionFailed",
    "ContextCompactionResult",
    "ManualCompactionCoordinator",
    "ManualCompactionOutcome",
    "find_manual_compaction_outcome",
    "is_compacting_rejection",
    "started_compaction_id",
]
