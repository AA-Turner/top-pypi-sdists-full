"""Session lifetime and idle limits, enforced by the Session Workflow itself.

Temporal's execution timeout only backs these limits up: a Session must end through its own
terminal path, which publishes its state, settles open callbacks, and tells its parent.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, Literal

from mistralai.vibe.harness.runtime.session.conditions import SessionConditionWaiter
from mistralai.vibe.harness.runtime.session.runtime import SessionRuntime
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import callbacks as worker_callbacks


@dataclass(frozen=True)
class SessionLimits:
    """The limits one Session run enforces, as Workflow clock times in Unix milliseconds."""

    # When the Session reaches its maximum lifetime; fixed at its first run.
    lifetime_deadline_unix_ms: int
    idle_limit_ms: int
    grace_seconds: float
    # How long the Session stays idle before it frees its sandbox; None never frees it.
    sandbox_release_after_idle_ms: int | None = None
    # How often an idle Session wakes to look for another current build to continue on; None never wakes for it.
    upgrade_check_interval_ms: int | None = None


SANDBOX_IDLE: Final = "sandbox_idle"
"""Reported once per idle period, when the Session has been idle long enough to free its sandbox."""

type SessionClockEvent = wire.SessionLimitCause | Literal["sandbox_idle"]


def session_is_idle(runtime: SessionRuntime, callbacks: worker_callbacks.WorkflowCallbackStore) -> bool:
    """Whether the Session waits only on others.

    A Session is idle when no Turn runs or waits to run, or when every unfinished Action of the
    running Turn waits for the user or the app to answer its callback. One Action still running,
    such as a model call or a tool, keeps the Session busy. It is never idle while one of its
    direct children is starting or running a Turn, because the parent waits for that work.
    """

    if runtime.children_working:
        return False
    if not runtime.turn_in_progress:
        return True
    unfinished = runtime.unfinished_action_ids
    return bool(unfinished) and unfinished <= callbacks.waiting_action_ids


class SessionLimitClock:
    """Track when the Session became idle and report the first limit or sandbox idle point it reaches."""

    def __init__(
        self,
        limits: SessionLimits,
        *,
        is_idle: Callable[[], bool],
        now_unix_ms: Callable[[], int],
        condition_waiter: SessionConditionWaiter,
        idle_since_unix_ms: int | None = None,
        sandbox_idle_handled: bool = False,
        free_since_unix_ms: int | None = None,
        stopped_by: Callable[[], wire.SessionLimitCause | None] = lambda: None,
        sandbox_unused: Callable[[], bool] = lambda: True,
        upgrade_eligible: Callable[[], bool] = lambda: True,
    ) -> None:
        self._limits = limits
        self._is_idle = is_idle
        # Whether nothing uses the sandbox, such as a Turn waiting on a callback or an open child Session.
        self._sandbox_unused = sandbox_unused
        # Whether an idle Session could move to another build now; a Turn waiting on a callback cannot.
        self._upgrade_eligible = upgrade_eligible
        # A limit stop that arrived from outside, such as from a parent that ended at its limit.
        self._stopped_by = stopped_by
        self._now_unix_ms = now_unix_ms
        self._condition_waiter = condition_waiter
        # Carried across Continue-As-New, so a new run does not restart an idle Session's clock.
        self.idle_since_unix_ms = idle_since_unix_ms
        # Set once the caller acted on this idle period's sandbox idle point; the next idle period has one again.
        self._sandbox_idle_handled = sandbox_idle_handled
        # Since when the Session is idle and nothing uses its sandbox. Carried like the idle start: an upgrade at
        # each release would otherwise restart it and keep the sandbox until the idle limit.
        self.free_since_unix_ms = free_since_unix_ms

    def is_idle(self) -> bool:
        return self._is_idle()

    @property
    def sandbox_idle_was_handled(self) -> bool:
        return self._sandbox_idle_handled

    def session_was_busy(self) -> None:
        """Count the Session busy since the clock last looked: work it could not see while the caller waited."""

        self.idle_since_unix_ms = None
        self.free_since_unix_ms = None
        self._sandbox_idle_handled = False

    def sandbox_idle_handled(self) -> None:
        """Stop reporting the sandbox idle point until the Session has been busy again."""

        self._sandbox_idle_handled = True

    async def wait_for_limit(self) -> SessionClockEvent:
        """Return the first limit or sandbox idle point the Session reaches; the caller cancels this when the
        Session ends first."""

        while True:
            stopped_by = self._stopped_by()
            if stopped_by is not None:
                return stopped_by
            now = self._now_unix_ms()
            idle = self._is_idle()
            free = idle and self._sandbox_unused()
            if not idle:
                self.idle_since_unix_ms = None
                self._sandbox_idle_handled = False
            elif self.idle_since_unix_ms is None:
                self.idle_since_unix_ms = now
            if not free:
                self.free_since_unix_ms = None
            elif self.free_since_unix_ms is None:
                self.free_since_unix_ms = now
            if now >= self._limits.lifetime_deadline_unix_ms:
                return wire.SessionLimitCause.LIFETIME_LIMIT
            deadline = self._limits.lifetime_deadline_unix_ms
            if self.idle_since_unix_ms is not None:
                idle_deadline = self.idle_since_unix_ms + self._limits.idle_limit_ms
                if now >= idle_deadline:
                    return wire.SessionLimitCause.IDLE_LIMIT
                deadline = min(deadline, idle_deadline)
            release_after = self._limits.sandbox_release_after_idle_ms
            if release_after is not None and self.free_since_unix_ms is not None and not self._sandbox_idle_handled:
                # Counted from when the sandbox became unused, so work that just ended, such as a Turn that
                # waited on a callback, gets a whole period, and its idle checkpoint, before the free.
                release_deadline = self.free_since_unix_ms + release_after
                if now >= release_deadline:
                    return SANDBOX_IDLE
                deadline = min(deadline, release_deadline)
            upgrade_every = self._limits.upgrade_check_interval_ms
            upgradable = idle and self._upgrade_eligible()
            if upgrade_every is not None and upgradable:
                # Temporal refreshes "another build is current" only on a Workflow task, which an idle Session
                # does not otherwise get. The wake lets the Session's continuation policy see it.
                deadline = min(deadline, now + upgrade_every)
            # Wakes when the Session starts or stops being idle, when its sandbox becomes used or unused, or at
            # the next deadline. The idle limit keeps running while something holds the sandbox.
            await self._condition_waiter.wait_for_condition(
                lambda: (
                    self._is_idle() != idle
                    or (self._is_idle() and self._sandbox_unused()) != free
                    or (upgrade_every is not None and (self._is_idle() and self._upgrade_eligible()) != upgradable)
                    or self._stopped_by() is not None
                ),
                timeout_seconds=max(deadline - now, 0) / 1000,
            )


__all__ = [
    "SANDBOX_IDLE",
    "SessionClockEvent",
    "SessionLimitClock",
    "SessionLimits",
    "session_is_idle",
]
