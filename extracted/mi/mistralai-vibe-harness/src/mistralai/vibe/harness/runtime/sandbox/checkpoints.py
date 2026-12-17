"""Keep a Session's sandbox durable: checkpoint it, and restore a lost one from a checkpoint."""

from collections.abc import Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from pydantic import Field, JsonValue, model_validator

from ...core import protocol as core_protocol
from ..logging import get_logger
from ..model import RuntimeModel, validate_carried_state
from .activity_errors import is_cancelled_exception, is_retryable
from .checkpoint_bookkeeping import (
    RestoredInPlaceNotices,
    SandboxCheckpointNotices,
    abandons_restore,
    loss_kind,
    pending_notice,
    restored_notice,
    seeded_generation,
    supersedes,
)
from .definitions import (
    JsonObject,
    SandboxCheckpoint,
    SandboxCheckpointing,
    SandboxCheckpointJobs,
    SandboxCheckpointLoss,
    SandboxCheckpointOwner,
    SandboxCheckpointRequest,
    SandboxCheckpointTrigger,
    SandboxDriver,
    SandboxPausing,
    SandboxRestoreAbandonedError,
    SandboxRestoreOutcome,
    SandboxRestoreRequest,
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


@runtime_checkable
class SandboxDriverBinding(Protocol):
    """A durability that reads the driver of its sandbox as soon as the resource builds one."""

    def bind_driver(self, driver: SandboxDriver) -> None:
        """Read ``driver`` from now on, without I/O; called before it creates any sandbox."""
        ...


type SandboxCheckpointJobsFactory = Callable[[SandboxDriver], SandboxCheckpointJobs]
"""Builds the checkpoint jobs that run for ``driver``, each time the resource builds a driver.

It runs in the Workflow, also on replay: it must be pure, with no I/O, and only wrap the driver it
gets. It raises ``TypeError`` for a driver it cannot run jobs for.
"""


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


@dataclass(frozen=True)
class _WholeSandboxNotices:
    replacing: str = REPLACING_NOTICE
    lost_saved: str = RESTORED_SAVED_NOTICE
    lost_stale: str = RESTORED_STALE_NOTICE
    lost_empty: str = EMPTY_NOTICE
    fallback: str = RESTORE_FAILED_NOTICE
    # Each notice tells the whole story: the one told at the loss is dropped once the next is known.
    outcome_replaces_replacing: bool = True


_NOTICES: SandboxCheckpointNotices = _WholeSandboxNotices()


class ForeignSandboxCheckpointsError(ValueError):
    """What a Session carried was checkpointed by another kind of driver, as when its agent moved
    to another sandbox type: the Session's checkpoints start over. Any other state they cannot
    read raises the read's own error."""


class SandboxCheckpointsState(RuntimeModel):
    # Counts what may have changed the sandbox: every command, and every change.
    generation: int = 0
    accepted: SandboxCheckpoint | None = None
    # A loss not yet over. A ``SandboxCheckpointing`` driver creates each new sandbox from the
    # checkpoint until a checkpoint of the replacement is accepted, also after provisioning
    # discarded a replacement it had restored. A driver with checkpoint jobs restores the
    # checkpoint into every new sandbox, and the loss is over once its replacement's outcome
    # is told.
    loss: SandboxCheckpointLoss | None = None
    # ``replacing``, ``restore_failures``, ``reviving`` and ``provider`` are left out at their
    # default, so a state that never sets them carries what it always did.
    # The notices' ``replacing`` is pending: told at the loss, until a command carrying it is
    # accepted.
    replacing: bool = Field(default=False, exclude_if=lambda value: not value)
    # What the replacement holds, told after ``replacing``, or instead of it when the notices say
    # so; also a loss told at once.
    notice: str | None = None
    # The sandboxes whose workspace failed to restore the accepted checkpoint since the loss.
    restore_failures: int = Field(default=0, ge=0, exclude_if=lambda value: value == 0)
    # A revived Session, until its first sandbox looks up the Session's last checkpoint.
    reviving: bool = Field(default=False, exclude_if=lambda value: not value)
    # What a ``SandboxCheckpointJobs`` driver carries, as its ``jobs_continuation()`` returns it.
    provider: JsonObject | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="before")
    @classmethod
    def _replacing_in_notice(cls, data: Any) -> Any:
        # Builds before ``replacing`` kept the notice told at the loss in ``notice``.
        if (
            isinstance(data, dict)
            and "replacing" not in data
            and data.get("notice") == REPLACING_NOTICE
        ):
            return {**data, "notice": None, "replacing": True}
        return data


@dataclass(frozen=True)
class _CheckpointRun:
    checkpoints: "SandboxCheckpoints"
    sandbox_id: str
    generation: int
    is_idle: Callable[[], bool]

    def current(self) -> bool:
        return (
            not self.changed()
            and self.checkpoints._sandbox_id == self.sandbox_id
            and self.is_idle()
        )

    def changed(self) -> bool:
        return self.checkpoints.state.generation != self.generation

    def superseded(self, generation: int) -> bool:
        return self.checkpoints._accepted_supersedes(generation)

    def accept(self, checkpoint: SandboxCheckpoint) -> bool:
        # A checkpoint of a sandbox lost meanwhile is not the one its replacement restores.
        checkpoints = self.checkpoints
        if checkpoints._sandbox_id != self.sandbox_id or not checkpoints._replaces_accepted(
            checkpoint.generation
        ):
            return False
        checkpoints._accept(checkpoint)
        return True

    def accept_frozen(self, checkpoint: SandboxCheckpoint) -> bool:
        # Its sandbox may be lost since, as long as no sandbox was provisioned after it, even one
        # lost too, whichever run settles it: the loss stays, so the next sandbox restores this
        # checkpoint and tells it as the loss says.
        checkpoints = self.checkpoints
        provisioned_at = checkpoints._provisioned_at
        if (
            provisioned_at is not None and checkpoint.generation < provisioned_at
        ) or not checkpoints._replaces_accepted(checkpoint.generation):
            return False
        checkpoints.state.accepted = checkpoint
        return True


class SandboxCheckpoints(SandboxDurability, SandboxDriverBinding):
    """Keep a Session's sandbox durable through the checkpoints its driver takes.

    A ``SandboxCheckpointing`` sandbox is checkpointed after each change and when its Session goes
    idle, and a lost one is replaced by one created from the last checkpoint. A
    ``SandboxCheckpointJobs`` sandbox is checkpointed at each idle period, and a lost one's
    replacement restores the last checkpoint into its workspace. A ``SandboxPausing`` sandbox is
    paused instead of deleted at the idle release.
    """

    @property
    def workspace_attempts(self) -> int:
        # One more sandbox than restore attempts: the last one starts with an empty workspace.
        return self._jobs.restore_attempts + 1 if self._jobs is not None else 1

    @classmethod
    def from_continuation(
        cls,
        continuation: Mapping[str, JsonValue] | None,
        *,
        session_id: str,
        revived: bool = False,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> "SandboxCheckpoints":
        """Rebuild what a previous run carried in ``continuation()``; None starts anew.

        ``revived`` starts anew a Session started again under its own id after its run ended: its
        first sandbox with checkpoint jobs restores the Session's last checkpoint. ``jobs`` builds
        the checkpoint jobs of each driver; without it, a ``SandboxCheckpointing`` driver is
        checkpointed whole.

        Raises ``ForeignSandboxCheckpointsError`` when the other kind of driver carried
        ``continuation``, whose checkpoints the Session's drivers cannot restore.
        """

        # Before the Harness ran a driver's checkpoint jobs, the driver carried its own whole
        # state, with a ``phase`` this state never had. With ``jobs``, that state is the jobs
        # product's own older form, which it converts first: one left unconverted fails loud.
        if jobs is None and continuation and "phase" in continuation:
            raise ForeignSandboxCheckpointsError("a driver's own checkpoint jobs carried it")
        if not continuation:
            state = SandboxCheckpointsState(reviving=revived)
        elif "phase" in continuation:
            # Read strictly, so it fails rather than drop its pending jobs as unknown fields.
            state = SandboxCheckpointsState.model_validate(continuation)
        else:
            # Read as ADR 0050 says: a field an older build carried and this one removed is dropped.
            state = validate_carried_state(SandboxCheckpointsState, continuation)
        # Only a jobs driver carries its own part, and every checkpoint it accepted comes with it.
        if jobs is not None and state.accepted is not None and state.provider is None:
            raise ForeignSandboxCheckpointsError("a driver with no checkpoint jobs carried it")
        if jobs is None and state.provider is not None:
            raise ForeignSandboxCheckpointsError("a driver's checkpoint jobs carried it")
        return cls(state, session_id=session_id, jobs=jobs)

    def __init__(
        self,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> None:
        self.state = state
        self._session_id = session_id
        # Builds the checkpoint jobs of each driver; None when drivers are checkpointed whole.
        self._jobs_factory = jobs
        # The driver the current jobs run for.
        self._jobs_driver: SandboxDriver | None = None
        self._session: SandboxSessionActivity | None = None
        self._wake: Callable[[], None] = lambda: None
        # The sandbox checkpoints are taken of; None until one is provisioned or reattached, and
        # once lost.
        self._driver: SandboxCheckpointing | None = None
        self._sandbox_id: str | None = None
        # The generation the last sandbox provisioned in this run started at: a job frozen on an
        # earlier one holds an older one. One frozen before Continue-As-New, the jobs drop as the
        # next sandbox is restored.
        self._provisioned_at: int | None = None
        # The checkpoint jobs of the bound driver, until the resource builds another.
        self._jobs: SandboxCheckpointJobs | None = None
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
        if self._jobs is not None:
            self._jobs.work_arrived()

    @contextmanager
    def writing(self) -> Iterator[None]:
        try:
            yield
        finally:
            # A driver that checkpoints only at idle counts commands alone: each already counts in
            # `activity()`.
            if self._jobs is None:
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

    def _accepted_supersedes(self, generation: int) -> bool:
        accepted = self.state.accepted
        return accepted is not None and supersedes(accepted.generation, generation)

    def _replaces_accepted(self, generation: int) -> bool:
        # Only one checkpoint or pause runs at a time: the one just taken follows the accepted one.
        accepted = self.state.accepted
        return accepted is None or supersedes(generation, accepted.generation)

    def _accept(self, checkpoint: SandboxCheckpoint) -> None:
        self.state.accepted = checkpoint
        # Its sandbox was in use: a later sandbox restores this checkpoint, after a loss of its own.
        self.state.loss = None

    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        if self._jobs is not None:
            return self._jobs.expired(provider_state)
        # No lease to watch: an operation on a gone sandbox reports the loss.
        del provider_state
        return False

    def lost(self) -> None:
        accepted = self.state.accepted
        notices = self._notices
        # An outcome not yet told describes an earlier sandbox: this loss's own supersedes it.
        self.state.notice = None
        self.state.restore_failures = 0
        if accepted is None:
            self.state.loss = "empty"
            # With no checkpoint, a replacement created from one is known empty at the loss. One
            # that restores into its workspace may yet restore a frozen job accepted meanwhile, so
            # it tells what it holds once it exists.
            told_at_loss = self._jobs is None
            self.state.replacing = not told_at_loss
            if told_at_loss:
                self.state.notice = notices.lost_empty
        else:
            # A busy Session may have changed the sandbox unseen since the checkpoint: a process it
            # started, a stdio MCP server, a working subagent. So may one since a checkpoint taken
            # while it was busy, until a checkpoint at idle. A driver's jobs wait for the sandbox's
            # writers before they checkpoint, and count each command as it arrives: only a command
            # since their checkpoint changed it.
            idle = self._jobs is not None or self._session is None or sandbox_idle(self._session)
            self.state.loss = loss_kind(idle and accepted.generation >= self.state.generation)
            self.state.replacing = True
        self._sandbox_id = None

    def restore_from(self) -> str | None:
        if self._jobs is not None:
            # Restored into the new sandbox, in the workspace step.
            return None
        accepted = self.state.accepted
        return (
            accepted.checkpoint_id if self.state.loss is not None and accepted is not None else None
        )

    def restore_owner(self) -> str | None:
        """The owner that took the accepted checkpoint, which ``restore_from`` names after a loss,
        if its driver named one."""
        accepted = self.state.accepted
        return accepted.owner if accepted is not None else None

    def reattach(self, driver: SandboxDriver) -> None:
        self._observe(driver)

    def bind_driver(self, driver: SandboxDriver) -> None:
        if self._jobs_factory is None or driver is self._jobs_driver:
            return
        if self._jobs is not None:
            # What the provider carries goes on with the Session's next driver.
            self.state.provider = self._jobs.jobs_continuation()
        jobs = self._jobs_factory(driver)
        jobs.bind_jobs(self.state.provider)
        self._jobs = jobs
        self._jobs_driver = driver

    async def provision(self, driver: SandboxDriver) -> None:
        self._observe(driver)
        if self._jobs is not None:
            await self._restore_workspace(self._jobs)
            return
        # Only a driver that restores in the workspace step looks up a revived Session's checkpoint.
        self.state.reviving = False
        loss = self.state.loss
        accepted = self.state.accepted
        if loss is None or accepted is None:
            return
        if self._driver is not None and self._driver.restored_from == accepted.checkpoint_id:
            self._tell(restored_notice(self._notices, loss == "saved"))
            return
        # The checkpoint could not be restored, as when it expired or the driver cannot restore
        # one: the replacement started empty.
        logger.warning(
            "sandbox_checkpoint_not_restored",
            session_id=self._session_id,
            checkpoint_id=accepted.checkpoint_id,
        )
        self.state.accepted = None
        self._tell(self._notices.fallback)

    async def _restore_workspace(self, jobs: SandboxCheckpointJobs) -> None:
        if self.state.reviving:
            try:
                found = await jobs.find_checkpoint()
            except Exception as error:
                if is_cancelled_exception(error):
                    raise
                # Starts empty, as when nothing is found: a lookup that fails at every sandbox
                # would leave the Session with none.
                logger.warning(
                    "sandbox_checkpoint_lookup_failed",
                    session_id=self._session_id,
                    error_type=type(error).__name__,
                )
                found = None
            self.state.reviving = False
            self.state.loss = "revived"
            if found is not None:
                self.state.accepted = found
                # Later checkpoints must count as newer.
                self.state.generation = seeded_generation(self.state.generation, found.generation)
        # A new sandbox is a change: its first idle period checkpoints it.
        self.state.generation += 1
        self._provisioned_at = self.state.generation
        loss = self.state.loss
        # Also restored without a loss, as into a sandbox replacing one provisioning discarded.
        checkpoint = self.state.accepted
        attempt = self.state.restore_failures + 1
        try:
            outcome = await jobs.restore(
                SandboxRestoreRequest(
                    checkpoint=checkpoint,
                    attempt=attempt,
                    last_attempt=abandons_restore(attempt, jobs.restore_attempts),
                    loss=loss,
                    generation=self.state.generation,
                )
            )
        except Exception as error:
            if is_cancelled_exception(error) or checkpoint is None:
                raise
            self.state.restore_failures += 1
            retryable = is_retryable(error)
            if (
                not retryable
                or isinstance(error, SandboxRestoreAbandonedError)
                or abandons_restore(self.state.restore_failures, jobs.restore_attempts)
            ):
                # The next sandbox starts empty.
                self._give_up(jobs)
            if not retryable:
                # The provider refused this checkpoint, not the next sandbox: raised as is, the
                # error would end provisioning before the empty one.
                raise SandboxRestoreAbandonedError(str(error)) from None
            raise
        if checkpoint is not None:
            self.state.restore_failures = 0
        if checkpoint is not None and not outcome.restored:
            self._give_up(jobs)
            return
        if loss is None:
            # Only a sandbox replacing a lost one, or a revived Session's first, is told.
            return
        self._tell(self._restored(jobs.notices, loss, checkpoint, outcome))
        # Told once: a sandbox replacing this one, as when provisioning discards it, is not.
        self.state.loss = None

    def _give_up(self, jobs: SandboxCheckpointJobs) -> None:
        # The jobs log the restore they give up on, with what they know of it.
        revived = self.state.loss == "revived"
        self.state.accepted = None
        self.state.restore_failures = 0
        self.state.loss = None
        # A revival is never told as a lost sandbox: only what the model must act on.
        self._tell(jobs.notices.revived_empty if revived else jobs.notices.fallback)

    @staticmethod
    def _restored(
        notices: RestoredInPlaceNotices,
        loss: SandboxCheckpointLoss,
        checkpoint: SandboxCheckpoint | None,
        outcome: SandboxRestoreOutcome,
    ) -> str:
        if checkpoint is None:
            return notices.revived_empty if loss == "revived" else notices.lost_empty
        if loss == "revived":
            return notices.revived_stale_partial if outcome.partial else notices.revived_stale
        if outcome.partial:
            return notices.lost_saved_partial if loss == "saved" else notices.lost_stale_partial
        return restored_notice(notices, loss == "saved")

    def _observe(self, driver: SandboxDriver) -> None:
        self.bind_driver(driver)
        self._driver = (
            driver if self._jobs is None and isinstance(driver, SandboxCheckpointing) else None
        )
        bound = self._jobs or self._driver
        self._sandbox_id = bound.sandbox_id if bound is not None else None

    def _bound_driver(self) -> SandboxCheckpointing | None:
        driver = self._driver
        # Provisioning discarded the sandbox after binding it: it must not settle the loss.
        if driver is None or self._sandbox_id is None or driver.sandbox_id != self._sandbox_id:
            return None
        return driver

    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
        if self._jobs is not None:
            await self._checkpoint_jobs(self._jobs, is_idle)
            return
        driver = self._bound_driver()
        sandbox_id = self._sandbox_id
        generation = self.state.generation
        at_idle = is_idle()
        if driver is None or self._accepted_supersedes(generation):
            return
        if not at_idle and not self.checkpoint_due():
            return
        trigger: SandboxCheckpointTrigger = "idle" if at_idle else "change"
        owner = _owner(driver)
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
            self._accept(
                SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=recorded, owner=owner)
            )

    async def _checkpoint_jobs(
        self, jobs: SandboxCheckpointJobs, is_idle: Callable[[], bool]
    ) -> None:
        sandbox_id = self._sandbox_id
        generation = self.state.generation
        # Provisioning discarded the sandbox after binding it, or nothing changed since the last.
        if (
            sandbox_id is None
            or jobs.sandbox_id != sandbox_id
            or self._accepted_supersedes(generation)
        ):
            return

        try:
            await jobs.take_checkpoint(_CheckpointRun(self, sandbox_id, generation, is_idle))
        except Exception as error:
            if is_cancelled_exception(error):
                raise
            # The Session goes on: the last accepted checkpoint stays, and the next idle period
            # tries again.
            logger.warning(
                "sandbox_checkpoint_failed",
                session_id=self._session_id,
                error_type=type(error).__name__,
            )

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
        owner = _owner(driver)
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
            self._accept(
                SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=generation, owner=owner)
            )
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

    @property
    def _notices(self) -> SandboxCheckpointNotices:
        return self._jobs.notices if self._jobs is not None else _NOTICES

    def _tell(self, outcome: str) -> None:
        self.state.notice = outcome
        if self._notices.outcome_replaces_replacing:
            self.state.replacing = False

    def notice(self) -> str | None:
        return pending_notice(
            self._notices.replacing if self.state.replacing else None, self.state.notice
        )

    def notice_delivered(self, notice: str) -> None:
        if notice == self.notice():
            self.state.replacing = False
            self.state.notice = None

    def continuation(self) -> dict[str, JsonValue]:
        carried = self.state.model_dump(mode="json")
        if self._jobs is not None:
            carried["provider"] = self._jobs.jobs_continuation()
        return carried


def _owner(driver: SandboxCheckpointing) -> str | None:
    return driver.checkpoint_owner if isinstance(driver, SandboxCheckpointOwner) else None


__all__ = [
    "EMPTY_NOTICE",
    "REPLACING_NOTICE",
    "RESTORED_SAVED_NOTICE",
    "RESTORED_STALE_NOTICE",
    "RESTORE_FAILED_NOTICE",
    "ForeignSandboxCheckpointsError",
    "SandboxCheckpointJobsFactory",
    "SandboxCheckpoints",
    "SandboxCheckpointsState",
    "SandboxDriverBinding",
    "SandboxDurability",
    "SandboxSessionActivity",
    "sandbox_idle",
]
