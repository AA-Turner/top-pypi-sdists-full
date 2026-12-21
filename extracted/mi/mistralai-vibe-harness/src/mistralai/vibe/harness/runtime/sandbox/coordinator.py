"""Coordinate sandbox durability for one Session."""

import asyncio
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from pydantic import JsonValue

from ...core import protocol as core_protocol
from ..logging import get_logger
from ..session.commands import (
    ContextMessage,
    SendMessageCommand,
    SessionCommand,
    StartTurnCommand,
    SteerTurnCommand,
)
from ..session.conditions import SessionConditionWaiter
from .checkpoints import SandboxCheckpoints, SandboxDurability, SandboxSessionActivity, sandbox_idle
from .definitions import (
    SandboxReplacementReason,
    UnprovisionedSandbox,
)
from .resource import SandboxResource

logger = get_logger(__name__)

# How long ``stop_watching`` waits before it logs a watch that outlives its stop. It outlasts the
# longest cleanup a cancelled ``SandboxDurability.checkpoint`` awaits (978 s today), so it logs
# only a checkpoint that retries while not idle.
_IDLE_WATCH_STOP_LOG_SECONDS = 1200.0

# Without a SandboxDurability to restore the workspace, the model must not expect its earlier files.
NEW_SANDBOX_NOTICE = (
    "This session's sandbox was deleted while the session was idle. Your next sandbox command "
    "runs in a new, empty sandbox: earlier files and background processes are gone."
)


class SandboxCoordinator:
    """Own command invalidation, sandbox replacement, checkpoints, and their carried state."""

    def __init__(
        self,
        session: SandboxSessionActivity,
        condition_waiter: SessionConditionWaiter,
        *,
        sandbox: SandboxResource,
        session_id: str | None = None,
        on_replacement: Callable[[SandboxReplacementReason], None] | None = None,
        new_sandbox_notice_pending: bool = False,
    ) -> None:
        """Drive the durability ``sandbox`` holds, if any, and hear its losses.

        ``on_replacement`` hears why each sandbox the Session replaces is replaced.
        """

        lifecycle = sandbox.durability
        self._session = session
        self._condition_waiter = condition_waiter
        self._lifecycle = lifecycle
        self._sandbox = sandbox
        self._session_id = session_id
        self._on_replacement = on_replacement
        self._activity_generation = 0
        # Carried by the caller across Continue-As-New, for a sandbox released before it and not yet
        # announced.
        self._new_sandbox_notice_pending = new_sandbox_notice_pending
        self._releasing = False
        self._checkpointing = False
        self._watching = False
        # What wakes the watcher's current wait: true once a checkpoint is about to start.
        self._wake_on: Callable[[], bool] | None = None
        if lifecycle is not None:
            lifecycle.bind_session(session, changed=condition_waiter.notify_changed)
        # Every loss the resource confirms, by lease expiry or by the provider, picks the
        # replacement notice and counts once: the resource forgets each ready generation only
        # once.
        sandbox.on_loss(self._sandbox_lost)

    def close(self) -> None:
        """Stop hearing the sandbox's losses and release its Session binding."""

        self._sandbox.remove_loss_listener(self._sandbox_lost)
        if isinstance(self._lifecycle, SandboxCheckpoints):
            self._lifecycle.unbind_session(self._session)

    def command_received(self, *, starts_turn: bool = False) -> None:
        """Invalidate a checkpoint. Call it when a command arrives, before any input lock or wait.

        A command that starts a Turn while none runs first replaces an expired sandbox. Commands
        inside a Turn never do: the Turn's work since the last idle checkpoint would be lost. Nor
        does one while a child works in the shared sandbox.
        """

        self._record_activity(replaces_expired=starts_turn)

    def app_call_received(self) -> None:
        """Count an MCP App's tool call, as `command_received` counts a command.

        An App's call reaches the Runtime through its own Workflow Update, never through command
        admission, so `command_received` never sees it. Without this, a Session its user drives
        from a View alone looks unused, and the idle sandbox release deletes the sandbox the
        View's next call needs.

        It never replaces a sandbox whose lease nears its end, as a command does when no Turn runs
        and no child Session works. A lease counts as expired inside its margin, so that sandbox
        still runs, and the replacement notice reaches the model only through a Turn: with the next
        client Turn input, or steered into a Turn that already runs, before its next model call. A
        Session its user drives from a View alone starts no Turn, so the call would discard the
        sandbox's changes since the last idle checkpoint without a word. The operation that meets a
        lease that did run out reports the loss itself.
        """

        self._record_activity(replaces_expired=False)

    def _record_activity(self, *, replaces_expired: bool) -> None:
        # Every command and every App's call counts, also without a lifecycle: the idle sandbox
        # release reads this count too.
        self._activity_generation += 1
        if self._lifecycle is None:
            return
        if (
            replaces_expired
            and self._session.inspection.active_turn_id is None
            and not self._session.children_working
        ):
            self._replace_expired_sandbox(self._lifecycle)
        self._lifecycle.activity()
        self._condition_waiter.notify_changed()

    def _replace_expired_sandbox(self, lifecycle: SandboxDurability) -> None:
        # Deterministic: Workflow time against carried provider state; the next sandbox operation
        # provisions anew.
        generation = self._sandbox.current_generation
        if generation is None:
            return
        provider_state = self._sandbox.provider_state
        if provider_state is None or not lifecycle.expired(provider_state):
            return
        # The resource reports the loss to the lifecycle; a closed one, as during Continue-As-New,
        # keeps its generation.
        self._sandbox.mark_lost(generation, reason="lease_expired")

    def _sandbox_lost(self, reason: SandboxReplacementReason) -> None:
        # The resource has already told the lifecycle, which picks the notice itself.
        if self._lifecycle is None and self._releasing:
            # Set when the resource forgets the sandbox, before the delete waits: a command admitted
            # during the delete, or after a failed one, still carries it. A loss inside a Turn tells
            # the model through the failed call instead.
            self._new_sandbox_notice_pending = True
        try:
            self._report_loss(reason)
        except Exception as error:
            logger.warning("Failed to report sandbox loss", error_type=type(error).__name__)

    def _report_loss(self, reason: SandboxReplacementReason) -> None:
        if self._on_replacement is not None:
            self._on_replacement(reason)
        # The resource moved to the next generation before it called the listener.
        pending = self._sandbox.continued_sandbox
        logger.info(
            "sandbox_lost",
            session_id=self._session_id,
            generation=pending.next_generation - 1
            if isinstance(pending, UnprovisionedSandbox)
            else None,
            reason=reason,
        )

    @property
    def activity_generation(self) -> int:
        return self._activity_generation

    @property
    def checkpointing(self) -> bool:
        """Whether the watcher is taking a checkpoint now, or is about to start one for the idle
        period that just began.

        The watcher's task runs after the change that made the Session idle: a host that reads this
        flag in between must still count the checkpoint that is about to start. Pure: read it
        anywhere, a condition included.
        """

        wake_on = self._wake_on
        return self._checkpointing or (wake_on is not None and self._sandbox_idle() and wake_on())

    async def release_sandbox(self, *, still_unused: Callable[[], bool] = lambda: True) -> bool:
        """Free the Session's sandbox; the next sandbox operation provisions a new one, unless the
        lifecycle kept it.

        Returns False, freeing nothing, when work started on the sandbox while the release waited.
        """

        # A checkpoint reading the sandbox finishes first, so it never saves a sandbox being
        # deleted.
        await self._wait_until(lambda: not self._checkpointing)
        # A command that started meanwhile is still writing: a checkpoint now would save it half
        # done.
        kept = False
        if self._lifecycle is not None and self._sandbox_ready() and still_unused():
            self._checkpointing = True
            try:
                kept = await self._lifecycle.before_release(still_unused)
            finally:
                self._checkpointing = False
                self._condition_waiter.notify_changed()
        # No await from this check to the moment the resource forgets the sandbox: no command can
        # start on it in between.
        if not still_unused():
            return False
        if kept:
            # The lifecycle paused it, or keeps it: the next sandbox operation uses it again.
            return True
        self._releasing = True
        try:
            return await self._sandbox.release()
        finally:
            self._releasing = False

    @property
    def new_sandbox_notice_pending(self) -> bool:
        return self._new_sandbox_notice_pending

    def _notice(self) -> str | None:
        if self._lifecycle is not None:
            return self._lifecycle.notice()
        return NEW_SANDBOX_NOTICE if self._new_sandbox_notice_pending else None

    def context_messages(self) -> list[ContextMessage]:
        notice = self._notice()
        if notice is None:
            return []
        return [ContextMessage(content=[core_protocol.TextContentBlock(text=notice)])]

    def context_accepted(self, command: SessionCommand) -> None:
        """Clear the notice once the Runtime accepted a command that carries it."""

        if not isinstance(command, StartTurnCommand | SteerTurnCommand | SendMessageCommand):
            return
        notice = self._notice()
        if notice is not None and any(
            isinstance(block, core_protocol.TextContentBlock) and block.text == notice
            for message in command.model_context_messages
            for block in message.content
        ):
            if self._lifecycle is not None:
                self._lifecycle.notice_delivered(notice)
            else:
                self._new_sandbox_notice_pending = False

    def _sandbox_idle(self) -> bool:
        # Children share this sandbox and start Turns only from this Session's work; their results
        # arrive as agent commands, so a child's work counts as activity like this Session's own.
        return sandbox_idle(self._session)

    def _sandbox_ready(self) -> bool:
        # A sandbox provisioning discarded may still exist: it is not the Session's to checkpoint
        # or pause.
        return self._sandbox.is_ready

    async def _wait_until(self, condition: Callable[[], bool]) -> None:
        # A Workflow host wakes every wait a change satisfies at once: one that another took the
        # turn from finds its condition false, and waits again.
        while not await self._condition_waiter.wait_for_condition(condition):
            pass

    def _checkpoint_due(self, lifecycle: SandboxDurability) -> bool:
        # A sandbox not ready is not checkpointed: a due checkpoint skipped would wake the watcher
        # again at once.
        return self._sandbox_ready() and lifecycle.checkpoint_due()

    async def watch_idle(self) -> None:
        """Checkpoint at each idle period and whenever the lifecycle says one is due, one at a time.

        A checkpoint runs beside the Turn and never holds its next tool call; what is due while one
        runs makes a single next one. It runs until ``stop_watching``.
        """

        lifecycle = self._lifecycle
        if lifecycle is None:
            return
        self._watching = True

        def idle() -> bool:
            return self._watching and self._sandbox_idle()

        while True:
            # Never beside the idle release's pause, which takes a checkpoint of its own: both
            # also delete checkpoints, and the durability runs them one at a time.
            with self._waking_on(
                lambda: (
                    self._watching
                    and not self._checkpointing
                    and (self._sandbox_idle() or self._checkpoint_due(lifecycle))
                )
            ) as condition:
                await self._wait_until(condition)
            generation = self._activity_generation
            started_idle = self._sandbox_idle()
            if self._sandbox_ready():
                self._checkpointing = True
                try:
                    await lifecycle.checkpoint(idle)
                finally:
                    self._checkpointing = False
                    self._condition_waiter.notify_changed()
            if not self._watching:
                return
            if not started_idle:
                # One taken while busy may miss what runs unseen after it: wait for idle again, so
                # one follows at idle, also when the Session went idle while this one ran.
                continue
            with self._waking_on(
                lambda generation=generation: (
                    self._watching
                    and (
                        self._checkpoint_due(lifecycle)
                        or not self._sandbox_idle()
                        or generation != self._activity_generation
                    )
                )
            ) as condition:
                await self._condition_waiter.wait_for_condition(condition)

    @contextmanager
    def _waking_on(self, condition: Callable[[], bool]) -> Iterator[Callable[[], bool]]:
        # ``checkpointing`` reads the very condition the watcher waits on, so the two cannot drift.
        self._wake_on = condition
        try:
            yield condition
        finally:
            self._wake_on = None

    async def session_ended(self, *, revivable: bool) -> None:
        """Call the durability's ``ended()``, which deletes what only this Session needed, such as
        its checkpoints; does nothing without a durability, or while the sandbox is kept for a
        next run (Continue-As-New), which still needs those checkpoints.

        ``revivable``: a later run of the Session may restore its last checkpoint, which is then
        kept. Call it after the Session has closed and its sandbox's deletion was attempted.
        """

        if self._lifecycle is None:
            return
        if self._sandbox is not None and self._sandbox.kept_for_continuation:
            return
        # A release cancelled at the close may still be pausing: its checkpoint is deleted too.
        await self._wait_until(lambda: not self._checkpointing)
        await self._lifecycle.ended(revivable=revivable)

    async def stop_watching(self, watch: asyncio.Task[None]) -> None:
        """End ``watch``, a task running ``watch_idle``, and wait for it.

        The running checkpoint then reads the Session as busy, and the watch ends once that
        checkpoint returns, also after it took its cancellation for a failure. A watch still running
        long after a checkpoint's cleanup would end, as when it retries while busy, is logged as
        an error, and still waited for.
        """

        self._watching = False
        watch.cancel()
        # A timer on the loop still fires when the caller is cancelled before the wait ends, as a
        # Session limit's grace cancels serving.
        outlived_timer = asyncio.get_running_loop().call_later(
            _IDLE_WATCH_STOP_LOG_SECONDS, self._log_if_outlived, watch
        )
        try:
            # A cancelled gather passes the caller's cancellation on to the watch and still waits
            # for it: a watch left running would checkpoint a Session being closed.
            await asyncio.gather(watch, return_exceptions=True)
        finally:
            outlived_timer.cancel()

    def _log_if_outlived(self, watch: asyncio.Task[None]) -> None:
        if not watch.done():
            logger.error(
                "idle_sandbox_watch_outlived_stop",
                session_id=self._session_id,
                waited_seconds=_IDLE_WATCH_STOP_LOG_SECONDS,
            )

    def durability(self) -> dict[str, JsonValue] | None:
        return self._lifecycle.continuation() if self._lifecycle is not None else None
