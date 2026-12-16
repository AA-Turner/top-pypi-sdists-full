"""Keep a Session's sandbox durable: checkpoint it, and restore a lost one from a checkpoint."""

from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from typing import Literal, Protocol

from pydantic import JsonValue

from ...core import protocol as core_protocol
from ..logging import get_logger
from ..model import RuntimeModel
from .activity_errors import is_cancelled_exception
from .checkpoint_bookkeeping import loss_kind, supersedes
from .definitions import (
    SandboxCheckpointing,
    SandboxCheckpointRequest,
    SandboxCheckpointTrigger,
    SandboxDriver,
    SandboxPausing,
)

logger = get_logger(__name__)


class SandboxSessionActivity(Protocol):
    """What sandbox durability reads of its Session; ``SessionRuntime`` satisfies it."""

    @property
    def safely_idle(self) -> bool: ...

    @property
    def children_working(self) -> bool: ...

    @property
    def inspection(self) -> core_protocol.SessionInspection: ...


def sandbox_idle(session: SandboxSessionActivity) -> bool:
    """Whether nothing in the Session may change its sandbox now: it awaits a command and no
    subagent works in the sandbox it shares."""

    return session.safely_idle and not session.children_working


class SandboxDurability(Protocol):
    """What keeps one Session's sandbox durable across losses, idle releases and Continue-As-New.

    The Session's host attaches it to the sandbox resource and drives it through
    ``SandboxCoordinator``.
    """

    @property
    def workspace_attempts(self) -> int:
        """Fresh sandboxes the workspace provisioning step may use."""
        ...

    def bind_session(self, session: SandboxSessionActivity, *, changed: Callable[[], None]) -> None:
        """Read ``session`` from now on; the coordinator binds it before any command.

        ``changed`` wakes the coordinator when ``checkpoint_due()`` may have turned true.
        """
        ...

    def activity(self) -> None:
        """A command reached the Session."""
        ...

    def writing(self) -> AbstractContextManager[None]:
        """One change to the sandbox runs in the block."""
        ...

    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        """Whether a ready sandbox must be replaced before new work reaches it; pure."""
        ...

    def lost(self) -> None:
        """Record that the ready sandbox was marked lost.

        Called on lease expiry before ``activity()``, or mid-Turn when a sandbox operation confirms
        the loss.
        """
        ...

    def restore_from(self) -> str | None:
        """The checkpoint the next new sandbox is created from, or None to create it empty; pure.

        Read only for a driver that is ``SandboxCheckpointing``. A durability that restores into a
        new sandbox in ``provision`` returns None.
        """
        ...

    def reattach(self, driver: SandboxDriver) -> None:
        """Bind a sandbox carried through Continue-As-New, without I/O."""
        ...

    async def provision(self, driver: SandboxDriver) -> None:
        """Prepare the workspace of a new sandbox, as its workspace provisioning step."""
        ...

    def checkpoint_due(self) -> bool:
        """Whether to checkpoint now though the Session may be busy, as after a change; pure."""
        ...

    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
        """Run when the Session is idle or ``checkpoint_due()``, never twice at once.

        Retry only while ``is_idle()`` reads True: it reads False once serving stops, and a
        checkpoint that takes the stop's cancellation for a failure must then return, or serving
        never ends.
        """
        ...

    async def before_release(self, still_unused: Callable[[], bool]) -> bool:
        """Run before an idle sandbox is released; True when the release must not delete it.

        ``still_unused`` turns False once a command starts work on the sandbox.

        True when the durability freed the sandbox its own way, as by pausing it, or keeps it
        running because that failed. Otherwise the release deletes it, and the next sandbox
        operation replaces it.
        """
        ...

    def notice(self) -> str | None:
        """Model context the next Start, Steer, or Send Message must carry, or the running Turn's
        next model call when an Action raised it; pure and cheap, as the Runtime reads it before
        each Action result."""
        ...

    def notice_delivered(self, notice: str) -> None: ...

    def continuation(self) -> dict[str, JsonValue]: ...


# Told at the loss, before the replacement exists: the restore may still fail.
REPLACING_NOTICE = (
    "Your sandbox ended. Its replacement is restored from your last checkpoint if possible; "
    "running processes are gone. You will be told what was restored."
)
# Each tells the model what the replacement holds.
RESTORED_SAVED_NOTICE = (
    "Your sandbox ended and was replaced by one restored from a checkpoint taken after your last "
    "change: your files are as you left them, but running processes are gone; restart what you "
    "need."
)
RESTORED_STALE_NOTICE = (
    "Your sandbox ended and was replaced by one restored from an earlier checkpoint: your most "
    "recent file changes may be missing, so check them before continuing. Running processes are "
    "gone; restart what you need."
)
EMPTY_NOTICE = (
    "Your sandbox ended before any checkpoint was saved and was replaced by an empty one: files "
    "you created or changed, and running processes, are gone; check before continuing."
)
RESTORE_FAILED_NOTICE = (
    "Your sandbox ended, and restoring its last checkpoint failed, so it was replaced by an empty "
    "one: files you created or changed, and running processes, are gone; check before continuing."
)

type Loss = Literal["saved", "stale", "empty"]


class SandboxCheckpoint(RuntimeModel):
    checkpoint_id: str
    # The change generation when the checkpoint started: it holds every change counted up to it. One
    # started while the Session was busy is recorded one lower: what ran unseen after it, as a
    # background process or a subagent, may be missing, so it reads as stale and the Session
    # checkpoints again at idle, in an older build too.
    generation: int


class SandboxCheckpointsState(RuntimeModel):
    # Counts what may have changed the sandbox: every command, and every change.
    generation: int = 0
    accepted: SandboxCheckpoint | None = None
    # A loss not yet followed by a checkpoint of its replacement: until then, each new sandbox
    # restores the checkpoint, also after provisioning discarded a replacement it had restored.
    loss: Loss | None = None
    notice: str | None = None


class SandboxCheckpoints(SandboxDurability):
    """Checkpoint a ``SandboxCheckpointing`` sandbox after each change and when its Session goes
    idle, and pause a ``SandboxPausing`` one instead of deleting it at the idle release.
    """

    @property
    def workspace_attempts(self) -> int:
        return 1

    @classmethod
    def from_continuation(
        cls, continuation: Mapping[str, JsonValue] | None, *, session_id: str
    ) -> "SandboxCheckpoints":
        """Rebuild what a previous run carried in ``continuation()``; None starts anew."""

        return cls(
            SandboxCheckpointsState.model_validate(continuation or {}), session_id=session_id
        )

    def __init__(self, state: SandboxCheckpointsState, *, session_id: str) -> None:
        self.state = state
        self._session_id = session_id
        self._session: SandboxSessionActivity | None = None
        self._wake: Callable[[], None] = lambda: None
        # The sandbox checkpoints are taken of; None until one is provisioned or reattached, and
        # once lost.
        self._driver: SandboxCheckpointing | None = None
        self._sandbox_id: str | None = None
        # The changes counted in this run, and the changes and generation when the last checkpoint
        # started, accepted or not: a failed one is retried only after the sandbox changes again.
        self._written = 0
        self._tried = (0, state.accepted.generation if state.accepted is not None else 0)
        # Whether a subagent was seen working since the last checkpoint started.
        self._subagents_worked = False

    def bind_session(self, session: SandboxSessionActivity, *, changed: Callable[[], None]) -> None:
        self._session = session
        self._wake = changed

    def unbind_session(self, session: SandboxSessionActivity | None = None) -> None:
        if session is None or self._session is session:
            self._session = None
            self._wake = lambda: None

    def activity(self) -> None:
        # A command may change the sandbox through a child Session, or a writer that reaches it
        # without `writing()`, such as a stdio MCP server. So a loss found during a command is told
        # as possibly missing recent changes, and the next idle period checkpoints again.
        self.state.generation += 1
        if self._session is not None and self._session.children_working:
            self._subagents_worked = True

    @contextmanager
    def writing(self) -> Iterator[None]:
        try:
            yield
        finally:
            # A call that failed, timed out or was cancelled may have changed files first.
            self.state.generation += 1
            self._written += 1
            self._wake()

    def checkpoint_due(self) -> bool:
        # Due once a change ends, also while another runs: the checkpoint may hold part of that
        # one, and the next checkpoint follows it.
        if self._bound_driver() is None:
            return False
        written, generation = self._tried
        if self._written > written:
            return True
        # A subagent changes the sandbox unseen: once none works, the commands it sent count it.
        session = self._session
        return (
            self._subagents_worked
            and session is not None
            and not session.children_working
            and self.state.generation > generation
        )

    def _start_checkpoint(self, generation: int) -> None:
        self._tried = (self._written, generation)
        self._subagents_worked = False

    def _replaces_accepted(self, generation: int) -> bool:
        # Only one checkpoint or pause runs at a time: the one just taken follows the accepted one.
        accepted = self.state.accepted
        return accepted is None or supersedes(generation, accepted.generation)

    def _accept(self, checkpoint: SandboxCheckpoint) -> None:
        self.state.accepted = checkpoint
        # Its sandbox was in use: a later sandbox restores this checkpoint, after a loss of its own.
        self.state.loss = None

    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        # No lease to watch: an operation on a gone sandbox reports the loss.
        del provider_state
        return False

    def lost(self) -> None:
        accepted = self.state.accepted
        if accepted is None:
            self.state.loss = "empty"
            self.state.notice = EMPTY_NOTICE
        else:
            # A busy Session may have changed the sandbox unseen since the checkpoint: a process it
            # started, a stdio MCP server, a working subagent. So may one since a checkpoint taken
            # while it was busy, until a checkpoint at idle.
            idle = self._session is None or sandbox_idle(self._session)
            self.state.loss = loss_kind(idle and accepted.generation >= self.state.generation)
            self.state.notice = REPLACING_NOTICE
        self._sandbox_id = None

    def restore_from(self) -> str | None:
        accepted = self.state.accepted
        return (
            accepted.checkpoint_id if self.state.loss is not None and accepted is not None else None
        )

    def reattach(self, driver: SandboxDriver) -> None:
        self._observe(driver)

    async def provision(self, driver: SandboxDriver) -> None:
        self._observe(driver)
        loss = self.state.loss
        accepted = self.state.accepted
        if loss is None or accepted is None:
            return
        if self._driver is not None and self._driver.restored_from == accepted.checkpoint_id:
            self.state.notice = RESTORED_SAVED_NOTICE if loss == "saved" else RESTORED_STALE_NOTICE
            return
        # The checkpoint could not be restored, as when it expired or the driver cannot restore
        # one: the replacement started empty.
        logger.warning(
            "sandbox_checkpoint_not_restored",
            session_id=self._session_id,
            checkpoint_id=accepted.checkpoint_id,
        )
        self.state.accepted = None
        self.state.notice = RESTORE_FAILED_NOTICE

    def _observe(self, driver: SandboxDriver) -> None:
        self._driver = driver if isinstance(driver, SandboxCheckpointing) else None
        self._sandbox_id = self._driver.sandbox_id if self._driver is not None else None

    def _bound_driver(self) -> SandboxCheckpointing | None:
        driver = self._driver
        # Provisioning discarded the sandbox after binding it: it must not settle the loss.
        if driver is None or self._sandbox_id is None or driver.sandbox_id != self._sandbox_id:
            return None
        return driver

    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
        driver = self._bound_driver()
        sandbox_id = self._sandbox_id
        generation = self.state.generation
        accepted = self.state.accepted
        at_idle = is_idle()
        if driver is None or (accepted is not None and accepted.generation >= generation):
            return
        if not at_idle and not self.checkpoint_due():
            return
        trigger: SandboxCheckpointTrigger = "idle" if at_idle else "change"
        self._start_checkpoint(generation)
        try:
            checkpoint_id = await driver.checkpoint(
                SandboxCheckpointRequest(
                    # The idle checkpoint after one taken while busy is at the same change.
                    idempotency_key=f"{sandbox_id}-c{generation}{'' if at_idle else '-busy'}",
                    session_id=self._session_id,
                    change_generation=generation,
                    trigger=trigger,
                )
            )
        except Exception as error:
            if is_cancelled_exception(error):
                raise
            # The Session goes on: the last accepted checkpoint stays, and the next change or idle
            # period tries again.
            logger.warning(
                "sandbox_checkpoint_failed",
                session_id=self._session_id,
                error_type=type(error).__name__,
            )
            return
        recorded = generation if at_idle else generation - 1
        # A checkpoint of a sandbox lost meanwhile is not the one its replacement restores.
        if self._sandbox_id == sandbox_id and self._replaces_accepted(recorded):
            self._accept(SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=recorded))

    async def before_release(self, still_unused: Callable[[], bool]) -> bool:
        """Pause the idle sandbox rather than let the release delete it: a paused sandbox keeps the
        checkpoint it is paused on, and its next command resumes it with its files, memory and
        processes.
        """

        driver = self._bound_driver()
        sandbox_id = self._sandbox_id
        if not isinstance(driver, SandboxPausing):
            return False
        generation = self.state.generation
        self._start_checkpoint(generation)
        try:
            checkpoint_id = await driver.pause()
        except Exception as error:
            if is_cancelled_exception(error):
                raise
            # Deleting it could lose its files: it keeps running until the next idle release.
            logger.warning(
                "sandbox_idle_pause_failed",
                session_id=self._session_id,
                error_type=type(error).__name__,
            )
            return True
        # The pause saved everything up to now, the Session idle: a loss while paused restores it,
        # unless a checkpoint of a later change was accepted meanwhile.
        if self._sandbox_id == sandbox_id and self._replaces_accepted(generation):
            self._accept(SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=generation))
        if not still_unused():
            # A command started during the pause: a pause landing on it could freeze it mid-run.
            try:
                await driver.resume()
            except Exception as error:
                if is_cancelled_exception(error):
                    raise
                # Its next command resumes it.
                logger.warning(
                    "sandbox_resume_failed",
                    session_id=self._session_id,
                    error_type=type(error).__name__,
                )
        return True

    def notice(self) -> str | None:
        return self.state.notice

    def notice_delivered(self, notice: str) -> None:
        if notice == self.state.notice:
            self.state.notice = None

    def continuation(self) -> dict[str, JsonValue]:
        return self.state.model_dump(mode="json")


__all__ = [
    "EMPTY_NOTICE",
    "REPLACING_NOTICE",
    "RESTORED_SAVED_NOTICE",
    "RESTORED_STALE_NOTICE",
    "RESTORE_FAILED_NOTICE",
    "SandboxCheckpoint",
    "SandboxCheckpoints",
    "SandboxCheckpointsState",
    "SandboxDurability",
    "SandboxSessionActivity",
    "sandbox_idle",
]
