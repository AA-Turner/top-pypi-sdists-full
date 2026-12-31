"""Keep a Session's sandbox durable: checkpoint it, and restore a lost one from a checkpoint."""

from abc import abstractmethod
from collections.abc import Awaitable, Callable, Iterator, Mapping
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Any, Protocol, Self, overload, runtime_checkable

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
    SandboxCheckpointDeleting,
    SandboxCheckpointFinding,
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

# A Session keeps one or two checkpoints left to delete in normal use: the one its sandbox was
# created from, refused until the next pause, and one whose delete was cancelled. Past this many,
# the oldest is left to the provider's own expiry, so the state a Session carries stays bounded.
_MAX_UNNEEDED = 16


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

    async def ended(self, *, revivable: bool) -> None:
        """Delete what only this Session needed, such as its checkpoints. Runs once, after the
        Session has closed and its sandbox's deletion was attempted.

        ``revivable``: a later run of the Session may restore its last checkpoint, as after a stop
        at its idle or lifetime limit, which the control plane can revive; that checkpoint is then
        kept, and only those the Session no longer needs are deleted.

        A provider may expire a deleted sandbox's own checkpoints, but not those an earlier
        sandbox of the Session took, such as the one a replacement was restored from: without
        ``ended``, those stay until their own expiry.

        Not called at Continue-As-New, whose next run carries the durability on, nor for a
        Session that ends without closing, such as one terminated or crashed.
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
# Told to a revived Session: its run ended, so it cannot know whether its last checkpoint holds its
# last change.
REVIVED_STALE_NOTICE = (
    "Your sandbox was replaced by one restored from your last checkpoint: your most recent file "
    "changes may be missing, so check them before continuing. Running processes are gone; restart "
    "what you need."
)
# Also told when the Session never had a sandbox: no checkpoint found cannot tell that apart, so
# the wording stays conditional ("if any") instead of claiming earlier files existed.
REVIVED_EMPTY_NOTICE = (
    "Your sandbox started empty: files you created or changed earlier, if any, and "
    "any running processes are not there; check before continuing."
)


@dataclass(frozen=True)
class _WholeSandboxNotices:
    replacing: str = REPLACING_NOTICE
    lost_saved: str = RESTORED_SAVED_NOTICE
    lost_stale: str = RESTORED_STALE_NOTICE
    lost_empty: str = EMPTY_NOTICE
    fallback: str = RESTORE_FAILED_NOTICE
    revived_stale: str = REVIVED_STALE_NOTICE
    revived_empty: str = REVIVED_EMPTY_NOTICE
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

    # Checkpoints the Session no longer needs but has not deleted yet: one a sandbox still used
    # when the provider refused the delete, one whose delete was cancelled, or one that failed to
    # restore. Tried again after a pause, which frees the checkpoint the paused sandbox was
    # created from, and at the end. Until then, and past the latest ``_MAX_UNNEEDED``, each is
    # left to the provider's own expiry. Left out while empty, so a Session with no delete pending
    # carries the same state as before the field.
    unneeded: list[SandboxCheckpoint] = Field(
        default_factory=list, exclude_if=lambda value: not value
    )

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


class SandboxCheckpoints:
    """Keep a Session's sandbox durable across losses, idle releases and Continue-As-New, in one of
    two strategies: :class:`WholeSandboxCheckpoints` checkpoints the whole sandbox through its
    driver, and :class:`JobsSandboxCheckpoints` runs the checkpoint jobs a factory builds from each
    driver.

    The Session's host attaches the strategy to the sandbox resource and drives it through
    ``SandboxCoordinator``. This base holds what both strategies do: the carried state, the change
    generation, the loss, and the notices; each strategy fills in the hooks where the two kinds
    differ. It satisfies :class:`SandboxDurability` and :class:`SandboxDriverBinding`
    structurally.

    The resource binds the driver before any sandbox exists, so ``lost()``, ``writing()`` and
    ``restore_from()`` never run on an unbound strategy; :meth:`_require_bound` turns a violation
    of that invariant into an error instead of a silent wrong branch.

    The constructor released before the split, ``SandboxCheckpoints(state, *, session_id,
    jobs=None)``, keeps working: ``__new__`` dispatches the call to
    :class:`JobsSandboxCheckpoints` when ``jobs`` carries a factory and to
    :class:`WholeSandboxCheckpoints` otherwise, as :meth:`from_continuation` does. The hooks
    below stay abstract: a subclass that leaves one unfilled fails when it is defined
    (:meth:`__init_subclass__` checks every hook, inherited or new).
    """

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        # The hooks are abstract without ABCMeta, so they are checked here: a strategy that
        # leaves one unfilled fails when the class is defined, instead of when it runs.
        declared = {
            name
            for base in cls.__mro__
            for name, member in vars(base).items()
            if getattr(member, "__isabstractmethod__", False)
        }
        missing = sorted(
            name
            for name in declared
            if getattr(getattr(cls, name, None), "__isabstractmethod__", False)
        )
        if missing:
            raise TypeError(f"{cls.__name__} leaves abstract: {', '.join(missing)}")

    @overload
    def __new__(
        cls,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory,
        **kwargs: object,
    ) -> "JobsSandboxCheckpoints": ...

    @overload
    def __new__(
        cls,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: None = None,
        **kwargs: object,
    ) -> "WholeSandboxCheckpoints": ...

    def __new__(
        cls,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory | None = None,
        **kwargs: object,
    ) -> "SandboxCheckpoints":
        if cls is SandboxCheckpoints:
            # The released constructor picks the strategy from ``jobs``, as ``from_continuation``
            # does: with a factory, the jobs strategy; without one, the whole-sandbox one. The
            # instance is built bare; the outer call runs the strategy's ``__init__`` once, with
            # the original arguments.
            target = JobsSandboxCheckpoints if jobs is not None else WholeSandboxCheckpoints
            return object.__new__(target)
        return super().__new__(cls)

    def __init__(
        self,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> None:
        # ``jobs`` is read by ``__new__``, which dispatches to a strategy whose own
        # ``__init__`` then runs; the base one only types the released constructor's call.
        del jobs
        self.state = state
        self._session_id = session_id
        self._session: SandboxSessionActivity | None = None
        self._wake: Callable[[], None] = lambda: None
        # The sandbox checkpoints are taken of; None until one is provisioned or reattached, and
        # once lost.
        self._sandbox_id: str | None = None

    # The hooks: what each strategy does where the two kinds differ. A strategy fills them all in;
    # a strategy must fill them all in, checked when the subclass is defined.

    @property
    @abstractmethod
    def workspace_attempts(self) -> int:
        """Fresh sandboxes the workspace provisioning step may use."""
        ...

    @abstractmethod
    def bind_driver(self, driver: SandboxDriver) -> None:
        """Read ``driver`` from now on, without I/O; called before it creates any sandbox."""
        ...

    @abstractmethod
    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        """Whether a ready sandbox must be replaced before new work reaches it; pure."""
        ...

    @abstractmethod
    def restore_from(self) -> str | None:
        """The checkpoint the next new sandbox is created from, or None to create it empty; pure.

        Read only for a driver that is ``SandboxCheckpointing``. A durability that restores into a
        new sandbox in ``provision`` returns None.
        """
        ...

    def restore_owner(self) -> str | None:
        """The owner that took the accepted checkpoint, which ``restore_from`` names after a loss,
        if its driver named one."""
        accepted = self.state.accepted
        return accepted.owner if accepted is not None else None

    @abstractmethod
    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
        """Take a checkpoint now, at idle or because a change ended."""

    @abstractmethod
    def checkpoint_due(self) -> bool:
        """Whether to checkpoint now though the Session may be busy, as after a change; pure."""

    @abstractmethod
    async def before_release(self, still_unused: Callable[[], bool]) -> bool:
        """Run before an idle sandbox is released; True when the release must not delete it."""

    @abstractmethod
    async def _provision(self) -> None:
        """Prepare the workspace of a new sandbox, after ``_observe`` bound its driver."""

    @property
    @abstractmethod
    def _told_at_loss(self) -> bool:
        """Whether a loss with no checkpoint is told at once, before the replacement exists."""

    @abstractmethod
    def _idle_at_loss(self) -> bool:
        """Whether the Session was idle at the loss: no unseen change since its last checkpoint."""

    @abstractmethod
    def _work_arrived(self) -> None:
        """A command reached the Session."""

    @abstractmethod
    def _after_writing(self) -> None:
        """One change to the sandbox ended."""

    @property
    @abstractmethod
    def _notices(self) -> SandboxCheckpointNotices:
        """The wording of what the model is told."""

    @abstractmethod
    def _carry(self, carried: dict[str, JsonValue]) -> None:
        """Add what this strategy carries beyond the shared state to ``continuation()``."""

    @abstractmethod
    def _bound_sandbox_id(self, driver: SandboxDriver) -> str | None:
        """The id of the sandbox now checkpoints are taken of, as ``driver`` reports it."""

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
        self._work_arrived()

    @abstractmethod
    def _require_bound(self) -> None:
        """Raise if this strategy cannot run before a driver is bound."""
        ...

    @contextmanager
    def writing(self) -> Iterator[None]:
        self._require_bound()
        try:
            yield
        finally:
            self._after_writing()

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

    def lost(self) -> None:
        self._require_bound()
        accepted = self.state.accepted
        notices = self._notices
        # An outcome not yet told describes an earlier sandbox: this loss's own supersedes it.
        self.state.notice = None
        self.state.restore_failures = 0
        if accepted is None:
            self.state.loss = "empty"
            told_at_loss = self._told_at_loss
            self.state.replacing = not told_at_loss
            if told_at_loss:
                self.state.notice = notices.lost_empty
        else:
            idle = self._idle_at_loss()
            self.state.loss = loss_kind(idle and accepted.generation >= self.state.generation)
            self.state.replacing = True
        self._sandbox_id = None

    def reattach(self, driver: SandboxDriver) -> None:
        self._observe(driver)

    async def provision(self, driver: SandboxDriver) -> None:
        self._observe(driver)
        await self._provision()

    def _observe(self, driver: SandboxDriver) -> None:
        self.bind_driver(driver)
        self._sandbox_id = self._bound_sandbox_id(driver)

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
        self._carry(carried)
        return carried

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

        Picks the strategy from ``jobs``: with it, :class:`JobsSandboxCheckpoints` runs the
        checkpoint jobs it builds for each driver; without it,
        :class:`WholeSandboxCheckpoints` checkpoints the whole sandbox through its driver. Each
        strategy rebuilds its own carried state and raises ``ForeignSandboxCheckpointsError``
        where the other kind's state cannot be read.
        """
        if jobs is not None:
            return JobsSandboxCheckpoints.from_continuation(
                continuation, session_id=session_id, revived=revived, jobs=jobs
            )
        return WholeSandboxCheckpoints.from_continuation(
            continuation, session_id=session_id, revived=revived
        )

    @classmethod
    def _carried_state(
        cls, continuation: Mapping[str, JsonValue] | None, *, revived: bool
    ) -> SandboxCheckpointsState:
        """The state a previous run carried in ``continuation()``, or a fresh anew one."""
        if not continuation:
            return SandboxCheckpointsState(reviving=revived)
        if "phase" in continuation:
            # Before the Harness ran a driver's checkpoint jobs, the driver carried its own whole
            # state, with a ``phase`` this state never had: the jobs product converts that older
            # form first. Read strictly, so one left unconverted fails rather than drop its pending
            # jobs as unknown fields.
            return SandboxCheckpointsState.model_validate(continuation)
        # Read as ADR 0050 says: a field an older build carried and this one removed is dropped.
        return validate_carried_state(SandboxCheckpointsState, continuation)

    async def _attempt[T](
        self,
        attempt: Callable[[], Awaitable[T]],
        *,
        failure_event: str = "sandbox_checkpoint_failed",
    ) -> T | None:
        """Run one attempt; None when it failed, logged as ``failure_event``.

        A failure is swallowed, as the Session goes on: the last accepted checkpoint stays, and
        the next checkpoint tries again. A cancellation is re-raised: the caller must then return,
        or serving never ends.
        """
        try:
            return await attempt()
        except Exception as error:
            if is_cancelled_exception(error):
                raise
            logger.warning(
                failure_event,
                session_id=self._session_id,
                error_type=type(error).__name__,
            )
            return None

    @abstractmethod
    async def ended(self, *, revivable: bool) -> None:
        """Delete what only this Session needed; see ``SandboxDurability.ended``."""

    @abstractmethod
    async def find_revived_checkpoint(self, driver: SandboxDriver) -> None:
        """Before a revived Session's first sandbox is created, find the Session's last checkpoint,
        which ``restore_from`` then names; a driver with checkpoint jobs finds it as it
        restores."""
        ...


class WholeSandboxCheckpoints(SandboxCheckpoints):
    """Experimental: keep a Session's sandbox durable through the checkpoints its driver takes of
    the whole sandbox.

    A ``SandboxCheckpointing`` sandbox is checkpointed after each change and when its Session goes
    idle, and a lost one is replaced by one created from the last checkpoint. A ``SandboxPausing``
    sandbox is paused instead of deleted at the idle release.

    Each newer checkpoint deletes the one it replaces, and the end of the Session deletes the
    last, unless a revived run may restore it; one it fails to delete is left to the provider's
    expiry.
    """

    def __new__(cls, state: SandboxCheckpointsState, *, session_id: str, **kwargs: object) -> Self:
        # Concrete strategies build themselves; only the base dispatches on ``jobs``.
        return object.__new__(cls)

    def __init__(
        self,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> None:
        # The released constructor accepts an explicit ``jobs=None``; a factory here is a
        # mistake, as in ``from_continuation``.
        if jobs is not None:
            raise TypeError("WholeSandboxCheckpoints takes no checkpoint jobs")
        super().__init__(state, session_id=session_id)
        # The driver the checkpoints are taken of; None until one is provisioned or reattached, and
        # once lost.
        self._driver: SandboxCheckpointing | None = None
        # The changes counted in this run, and the changes and generation when the last checkpoint
        # started, accepted or not: a failed one is retried only after the sandbox changes again.
        self._written = 0
        self._tried = (0, state.accepted.generation if state.accepted is not None else 0)
        # Whether a subagent was seen working since the last checkpoint started.
        self._subagents_worked = False

    def _start_checkpoint(self, generation: int) -> None:
        self._tried = (self._written, generation)
        self._subagents_worked = False

    @classmethod
    def from_continuation(
        cls,
        continuation: Mapping[str, JsonValue] | None,
        *,
        session_id: str,
        revived: bool = False,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> "WholeSandboxCheckpoints":
        """Rebuild what a previous run carried in ``continuation()``; None starts anew.

        ``revived`` starts anew a Session started again under its own id after its run ended.
        ``jobs`` is only the base's dispatching parameter; passing it here is a mistake and
        raises ``TypeError``.

        Raises ``ForeignSandboxCheckpointsError`` when a driver's checkpoint jobs carried
        ``continuation``, whose checkpoints a whole-sandbox driver cannot restore.
        """

        # Before the Harness ran a driver's checkpoint jobs, the driver carried its own whole
        # state, with a ``phase`` this state never had.
        if continuation and "phase" in continuation:
            raise ForeignSandboxCheckpointsError("a driver's own checkpoint jobs carried it")
        if jobs is not None:
            raise TypeError("WholeSandboxCheckpoints.from_continuation takes no checkpoint jobs")
        state = cls._carried_state(continuation, revived=revived)
        if state.provider is not None:
            raise ForeignSandboxCheckpointsError("a driver's checkpoint jobs carried it")
        return cls(state, session_id=session_id)

    @property
    def workspace_attempts(self) -> int:
        # One sandbox: its replacement is created from the checkpoint, not restored into.
        return 1

    def bind_driver(self, driver: SandboxDriver) -> None:
        # A whole-sandbox driver needs no per-driver jobs.
        del driver

    def _require_bound(self) -> None:
        # The whole-sandbox strategy reads its driver only once one is bound, and works unbound.
        pass

    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        # No lease to watch: an operation on a gone sandbox reports the loss.
        del provider_state
        return False

    def restore_from(self) -> str | None:
        accepted = self.state.accepted
        return (
            accepted.checkpoint_id if self.state.loss is not None and accepted is not None else None
        )

    async def find_revived_checkpoint(self, driver: SandboxDriver) -> None:
        """Before a revived Session's first sandbox is created, find the Session's last checkpoint,
        which ``restore_from`` then names."""

        if not self.state.reviving:
            return
        found: SandboxCheckpoint | None = None
        if isinstance(driver, SandboxCheckpointFinding):
            try:
                found = await driver.find_checkpoint(self._session_id)
            except Exception as error:
                if is_cancelled_exception(error):
                    raise
                # Starts empty, as when nothing is found.
                logger.warning(
                    "sandbox_checkpoint_lookup_failed",
                    session_id=self._session_id,
                    error_type=type(error).__name__,
                )
        self.state.reviving = False
        if not isinstance(driver, SandboxCheckpointFinding):
            # It cannot find the Session's checkpoints: nothing to tell of them.
            return
        self.state.loss = "revived"
        if found is not None:
            self.state.accepted = found
            # Later checkpoints must count as newer, and the earlier run may have changed the
            # sandbox after it: a loss of the revived sandbox is told as missing recent changes.
            self.state.generation = seeded_generation(self.state.generation, found.generation + 1)

    async def _provision(self) -> None:
        # A sandbox created without `find_revived_checkpoint` first looks up nothing later.
        self.state.reviving = False
        loss = self.state.loss
        accepted = self.state.accepted
        if loss is None:
            return
        if accepted is None:
            if loss == "revived":
                # Nothing was found: the revived Session's first sandbox started empty.
                self.state.loss = None
                self._tell(self._notices.revived_empty)
            return
        if self._driver is not None and self._driver.restored_from == accepted.checkpoint_id:
            self._tell(
                self._notices.revived_stale
                if loss == "revived"
                else restored_notice(self._notices, loss == "saved")
            )
            return
        # The checkpoint could not be restored, as when it expired or the driver cannot restore
        # one: the replacement started empty.
        logger.warning(
            "sandbox_checkpoint_not_restored",
            session_id=self._session_id,
            checkpoint_id=accepted.checkpoint_id,
        )
        self.state.accepted = None
        # Deleted after the next pause or at the Session's end, not here: a delete here would delay
        # the sandbox's first command.
        self._track(accepted)
        if loss == "revived":
            self.state.loss = None
            self._tell(self._notices.revived_empty)
            return
        self._tell(self._notices.fallback)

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

    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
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
        checkpoint_id = await self._attempt(
            lambda: driver.checkpoint(
                SandboxCheckpointRequest(
                    # The idle checkpoint after one taken while busy is at the same change.
                    idempotency_key=f"{sandbox_id}-c{generation}{'' if at_idle else '-busy'}",
                    session_id=self._session_id,
                    change_generation=generation,
                    trigger=trigger,
                )
            )
        )
        if checkpoint_id is None:
            return
        recorded = generation if at_idle else generation - 1
        await self._discard(
            self._settle_taken(
                sandbox_id,
                SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=recorded, owner=owner),
            )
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
        checkpoint_id = await self._attempt(
            lambda: driver.pause(), failure_event="sandbox_idle_pause_failed"
        )
        if checkpoint_id is None:
            # Deleting it could lose its files: it keeps running until the next idle release.
            return True
        # The pause saved everything up to now, the Session idle: a loss while paused restores it.
        # Deleted after the resume below, not at once as a checkpoint's is, so a command waiting
        # for the sandbox is not held up; kept before the awaits, so a cancellation during them
        # carries it on to a later try.
        self._track(
            self._settle_taken(
                sandbox_id,
                SandboxCheckpoint(checkpoint_id=checkpoint_id, generation=generation, owner=owner),
            )
        )
        if not still_unused():
            # A command started during the pause: a pause landing on it could freeze it mid-run.
            # A resume that fails leaves it paused: its next command resumes it.
            await self._attempt(lambda: driver.resume(), failure_event="sandbox_resume_failed")
        await self._discard_unneeded()
        return True

    def _settle_taken(
        self, sandbox_id: str | None, checkpoint: SandboxCheckpoint
    ) -> SandboxCheckpoint | None:
        """Accept a checkpoint just taken of ``sandbox_id`` when it replaces the accepted one;
        return the one the Session no longer needs: the one it replaced, or itself."""

        # A checkpoint of a sandbox lost meanwhile is not the one its replacement restores, nor is
        # one older than a checkpoint of a later change accepted meanwhile.
        if self._sandbox_id != sandbox_id or not self._replaces_accepted(checkpoint.generation):
            return checkpoint
        replaced = self.state.accepted
        self._accept(checkpoint)
        return replaced

    async def ended(self, *, revivable: bool) -> None:
        accepted = self.state.accepted
        # The sandbox is deleted: the last driver seen still reaches its provider.
        if self._deleting() is None:
            # No sandbox in this run, such as one lost before Continue-As-New and not replaced
            # since, or a driver that deletes nothing: the provider expires the checkpoints.
            return
        await self._discard_unneeded()
        if accepted is not None and not revivable:
            await self._settle(accepted)

    def _deleting(self) -> SandboxCheckpointDeleting | None:
        driver = self._driver
        return driver if isinstance(driver, SandboxCheckpointDeleting) else None

    async def _discard(self, checkpoint: SandboxCheckpoint | None) -> None:
        """Delete a checkpoint the Session no longer needs; one a sandbox still uses waits for
        ``_discard_unneeded``.

        Not safe to run twice at once: the coordinator runs ``checkpoint``, ``before_release`` and
        ``ended`` one at a time.
        """

        # Tracked first, and removed only once deleted: a cancellation, such as at the Session's
        # end, keeps it for the next try.
        if checkpoint is not None and self._track(checkpoint):
            await self._delete(checkpoint)

    def _track(self, checkpoint: SandboxCheckpoint | None) -> bool:
        """Keep a checkpoint the Session no longer needs until a delete settles it; False for none
        to keep, or a driver that deletes nothing.
        """

        accepted = self.state.accepted
        unneeded = self.state.unneeded
        if checkpoint is None or self._deleting() is None:
            return False
        if accepted is not None and checkpoint.checkpoint_id == accepted.checkpoint_id:
            # A checkpoint of a paused sandbox can be the one it is paused on, the accepted one.
            return False
        unneeded.append(checkpoint)
        if len(unneeded) > _MAX_UNNEEDED:
            logger.warning(
                "sandbox_checkpoint_left_to_expire",
                session_id=self._session_id,
                checkpoint_id=unneeded.pop(0).checkpoint_id,
            )
        return True

    async def _discard_unneeded(self) -> None:
        """Try again to delete the checkpoints a sandbox used, once a pause or the Session's end
        freed them.
        """

        for checkpoint in list(self.state.unneeded):
            await self._delete(checkpoint)

    async def _delete(self, checkpoint: SandboxCheckpoint) -> None:
        """Delete a tracked checkpoint; it leaves ``unneeded`` only once the delete settles."""

        if await self._settle(checkpoint):
            # A provisioning during the delete, whose restore failed, may have tracked one more and
            # left this one to expire already.
            self.state.unneeded = [
                kept
                for kept in self.state.unneeded
                if kept.checkpoint_id != checkpoint.checkpoint_id
            ]

    async def _settle(self, checkpoint: SandboxCheckpoint) -> bool:
        """Try to delete the checkpoint; True when the Session stops tracking it: deleted, or left
        to expire after a failed delete.
        """

        deleting = self._deleting()
        if deleting is None:
            return True
        try:
            return await deleting.delete_checkpoint(checkpoint)
        except Exception as error:
            if is_cancelled_exception(error):
                raise
            # The Session goes on: the provider expires the checkpoint on its own.
            logger.warning(
                "sandbox_checkpoint_delete_failed",
                session_id=self._session_id,
                checkpoint_id=checkpoint.checkpoint_id,
                error_type=type(error).__name__,
            )
            return True

    def _bound_driver(self) -> SandboxCheckpointing | None:
        driver = self._driver
        # Provisioning discarded the sandbox after binding it: it must not settle the loss.
        if driver is None or self._sandbox_id is None or driver.sandbox_id != self._sandbox_id:
            return None
        return driver

    @property
    def _told_at_loss(self) -> bool:
        # With no checkpoint, a replacement created from one is known empty at the loss.
        return True

    def _idle_at_loss(self) -> bool:
        # A busy Session may have changed the sandbox unseen since the checkpoint: a process it
        # started, a stdio MCP server, a working subagent. So may one since a checkpoint taken
        # while it was busy, until a checkpoint at idle.
        return self._session is None or sandbox_idle(self._session)

    def _work_arrived(self) -> None:
        # Each command already counted in `activity()`. A subagent changes the sandbox unseen:
        # once none works, the commands it sent count as changes in `checkpoint_due()`.
        if self._session is not None and self._session.children_working:
            self._subagents_worked = True

    def _after_writing(self) -> None:
        # A call that failed, timed out or was cancelled may have changed files first.
        self.state.generation += 1
        self._written += 1
        self._wake()

    @property
    def _notices(self) -> SandboxCheckpointNotices:
        return _NOTICES

    def _carry(self, carried: dict[str, JsonValue]) -> None:
        del carried

    def _bound_sandbox_id(self, driver: SandboxDriver) -> str | None:
        self._driver = driver if isinstance(driver, SandboxCheckpointing) else None
        return self._driver.sandbox_id if self._driver is not None else None


class JobsSandboxCheckpoints(SandboxCheckpoints):
    """Experimental: keep a Session's sandbox durable through the checkpoint jobs its driver's
    factory builds.

    A ``SandboxCheckpointJobs`` sandbox is checkpointed at each idle period, and a lost one's
    replacement restores the last checkpoint into its workspace.
    """

    def __new__(
        cls,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory,
        **kwargs: object,
    ) -> Self:
        # Concrete strategies build themselves; only the base dispatches on ``jobs``.
        return object.__new__(cls)

    def __init__(
        self,
        state: SandboxCheckpointsState,
        *,
        session_id: str,
        jobs: SandboxCheckpointJobsFactory,
    ) -> None:
        super().__init__(state, session_id=session_id)
        # Builds the checkpoint jobs of each driver.
        self._jobs_factory = jobs
        # The driver the current jobs run for.
        self._jobs_driver: SandboxDriver | None = None
        # The checkpoint jobs of the bound driver, until the resource builds another.
        self._jobs: SandboxCheckpointJobs | None = None
        # The generation the last sandbox provisioned in this run started at: a job frozen on an
        # earlier one holds an older one. One frozen before Continue-As-New, the jobs drop as the
        # next sandbox is restored.
        self._provisioned_at: int | None = None

    @classmethod
    def from_continuation(
        cls,
        continuation: Mapping[str, JsonValue] | None,
        *,
        session_id: str,
        revived: bool = False,
        jobs: SandboxCheckpointJobsFactory | None = None,
    ) -> "JobsSandboxCheckpoints":
        """Rebuild what a previous run carried in ``continuation()``; None starts anew.

        ``revived`` starts anew a Session started again under its own id after its run ended: its
        first sandbox restores the Session's last checkpoint. ``jobs`` builds the checkpoint jobs of
        each driver; the base's dispatching signature calls this only with it.

        Raises ``ForeignSandboxCheckpointsError`` when a driver without checkpoint jobs carried
        ``continuation``, whose checkpoints these jobs cannot run.
        """

        if jobs is None:
            raise TypeError("JobsSandboxCheckpoints.from_continuation requires jobs")
        state = cls._carried_state(continuation, revived=revived)
        # Only a jobs driver carries its own part, and every checkpoint it accepted comes with it.
        if state.accepted is not None and state.provider is None:
            raise ForeignSandboxCheckpointsError("a driver with no checkpoint jobs carried it")
        return cls(state, session_id=session_id, jobs=jobs)

    @property
    def workspace_attempts(self) -> int:
        # One more sandbox than restore attempts: the last one starts with an empty workspace.
        return self._jobs.restore_attempts + 1 if self._jobs is not None else 1

    def bind_driver(self, driver: SandboxDriver) -> None:
        if driver is self._jobs_driver:
            return
        if self._jobs is not None:
            # What the provider carries goes on with the Session's next driver.
            self.state.provider = self._jobs.jobs_continuation()
        jobs = self._jobs_factory(driver)
        jobs.bind_jobs(self.state.provider)
        self._jobs = jobs
        self._jobs_driver = driver

    def expired(self, provider_state: Mapping[str, JsonValue]) -> bool:
        if self._jobs is None:
            return False
        return self._jobs.expired(provider_state)

    def _require_bound(self) -> None:
        if self._jobs is None:
            raise RuntimeError("a jobs strategy runs only after its driver is bound")

    def restore_from(self) -> str | None:
        self._require_bound()
        # Restored into the new sandbox, in the workspace step.
        return None

    async def find_revived_checkpoint(self, driver: SandboxDriver) -> None:
        # A driver with checkpoint jobs finds the Session's last checkpoint as it restores, in the
        # workspace step.
        del driver

    async def _provision(self) -> None:
        jobs = self._jobs
        assert jobs is not None, "the resource bound a driver before provisioning its sandbox"
        await self._restore_workspace(jobs)

    async def checkpoint(self, is_idle: Callable[[], bool]) -> None:
        jobs = self._jobs
        if jobs is None:
            return
        sandbox_id = self._sandbox_id
        generation = self.state.generation
        # Provisioning discarded the sandbox after binding it, or nothing changed since the last.
        if (
            sandbox_id is None
            or jobs.sandbox_id != sandbox_id
            or self._accepted_supersedes(generation)
        ):
            return

        await self._attempt(
            lambda: jobs.take_checkpoint(_CheckpointRun(self, sandbox_id, generation, is_idle))
        )

    def checkpoint_due(self) -> bool:
        # The jobs checkpoint at each idle period, not after a change.
        return False

    async def before_release(self, still_unused: Callable[[], bool]) -> bool:
        # No sandbox to pause: the release deletes it, and the next sandbox operation restores the
        # last checkpoint into the replacement's workspace.
        del still_unused
        return False

    @property
    def _told_at_loss(self) -> bool:
        # One that restores into its workspace may yet restore a frozen job accepted meanwhile, so
        # it tells what it holds once it exists.
        return False

    def _idle_at_loss(self) -> bool:
        # A driver's jobs wait for the sandbox's writers before they checkpoint, and count each
        # command as it arrives: only a command since their checkpoint changed it.
        return True

    def _work_arrived(self) -> None:
        if self._jobs is not None:
            self._jobs.work_arrived()

    def _after_writing(self) -> None:
        # A driver that checkpoints only at idle counts commands alone: each already counts in
        # `activity()`.
        pass

    @property
    def _notices(self) -> SandboxCheckpointNotices:
        return self._jobs.notices if self._jobs is not None else _NOTICES

    def _carry(self, carried: dict[str, JsonValue]) -> None:
        if self._jobs is not None:
            carried["provider"] = self._jobs.jobs_continuation()

    def _bound_sandbox_id(self, driver: SandboxDriver) -> str | None:
        del driver
        return self._jobs.sandbox_id if self._jobs is not None else None

    async def ended(self, *, revivable: bool) -> None:
        # The checkpoint jobs own their checkpoints' lifetime, such as VibeFS's retention.
        del revivable

    async def _restore_workspace(self, jobs: SandboxCheckpointJobs) -> None:
        if self.state.reviving:
            # Starts empty, as when nothing is found: a lookup that fails at every sandbox
            # would leave the Session with none.
            found = await self._attempt(
                lambda: jobs.find_checkpoint(), failure_event="sandbox_checkpoint_lookup_failed"
            )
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


@dataclass(frozen=True)
class _CheckpointRun:
    checkpoints: "JobsSandboxCheckpoints"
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


def _owner(driver: SandboxCheckpointing) -> str | None:
    return driver.checkpoint_owner if isinstance(driver, SandboxCheckpointOwner) else None


__all__ = [
    "EMPTY_NOTICE",
    "REPLACING_NOTICE",
    "RESTORED_SAVED_NOTICE",
    "RESTORED_STALE_NOTICE",
    "RESTORE_FAILED_NOTICE",
    "REVIVED_EMPTY_NOTICE",
    "REVIVED_STALE_NOTICE",
    "ForeignSandboxCheckpointsError",
    "JobsSandboxCheckpoints",
    "SandboxCheckpointJobsFactory",
    "SandboxCheckpoints",
    "SandboxCheckpointsState",
    "SandboxDriverBinding",
    "SandboxDurability",
    "SandboxSessionActivity",
    "WholeSandboxCheckpoints",
    "sandbox_idle",
]
