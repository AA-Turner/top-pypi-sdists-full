"""A Session's own inbounds, in its Workflow: the set it holds, and each change to it.

A tool or a hook adds or removes one with the ``add_session_inbound`` and ``remove_session_inbound`` Updates, and a
start request can give some (``SessionWorkflowStartInput.channels``). The Workflow owns the set: at each change it
sends all of it to the controller with ``put_session_inbounds``, versioned, and keeps the change only once the
controller accepted it. The controller mirrors the set, keeps one Triggers trigger per inbound, and delivers their
events with ``deliver_inbound_event``, which takes an own inbound's id as it takes a declared one.

The inbound's class is the author's code, so the Workflow builds it from its worker form in a local activity
(``compile_session_inbound_activity``), from the classes the worker imported with the agent's code only
(``channels.inbound.freeze_registry``). History records the compiled entry, so a replay builds nothing.
"""

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Final, Protocol, cast

import temporalio.activity
from pydantic import BaseModel, Field
from temporalio.exceptions import ActivityError, is_cancelled_exception

import mistralai.workflows as workflows
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents.sdk.app.worker import inbound_handlers
from mistralai.vibe_agents.sdk.app.worker.control_plane import (
    PutAnswered,
    PutAnsweredError,
    PutNoAnswer,
    PutUnsupported,
    SessionInboundsPut,
)
from mistralai.vibe_agents.sdk.assembly.session_inbounds import (
    MAX_SESSION_INBOUNDS,
    CompiledEntry,
    CompiledSessionInbound,
    CompileRefused,
    InboundAlreadyHeld,
    OwnSessionInbounds,
    compile_session_inbound,
    refusal,
    start_cap_refusal,
    start_entry,
)
from mistralai.vibe_agents.sdk.authoring.channels.errors import ChannelErrorCode
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    SESSION_INBOUND_FORM_MAX_BYTES,
    SESSION_INBOUNDS_VERSION_MAX,
    AddSessionInboundResult,
    ChannelRefusal,
    ClassInbound,
    PutSessionInboundsOutcome,
    PutSessionInboundsRequest,
    RemoveSessionInboundResult,
    SessionInboundInput,
    SessionInboundPutEntry,
    StoredSessionInbound,
)

logger = get_logger(__name__)

COMPILE_SESSION_INBOUND_ACTIVITY_NAME: Final = "agents_sdk_compile_session_inbound"
# How long one change may take from the moment its Update arrives, its wait for earlier changes, its stale retry and
# its restore included, unless a put ran past it, whose restore still gets ``RESTORE_BUDGET``: ``add`` says up to
# about a minute.
CHANGE_BUDGET: Final = timedelta(seconds=45)
# The end of a change's budget kept for the restore: a change the controller may have stored though it never answered
# is undone with one short put of the set the Session holds, so the controller does not keep a trigger the Session
# refuses the events of.
RESTORE_BUDGET: Final = timedelta(seconds=10)


@workflows.activity(
    name=COMPILE_SESSION_INBOUND_ACTIVITY_NAME,
    start_to_close_timeout=timedelta(seconds=10),
    retry_policy_max_attempts=1,
)
async def compile_session_inbound_activity(
    form: ClassInbound, declared: list[str], workflow_name: str
) -> CompiledSessionInbound:
    """Build the inbound ``form`` describes, from the frozen registry only, and compile its entry.

    ``declared`` is the ids of the inbounds the agent declares, read from the code running now. Checked here rather
    than in the Workflow: a later deploy may declare an id a Session added, and the recorded result keeps the
    Session's history replaying as it ran. ``workflow_name`` is the name the Workflow registered its agent's inbounds
    under: not the Workflow type the activity reports, which a worker's ``WORKFLOW_NAME_PREFIX`` precedes.
    """

    agent_name = inbound_handlers.registered_agent_name(workflow_name)
    return compile_session_inbound(
        form,
        declared,
        agent_name=agent_name,
        on_author_failure=lambda event, error: _log_author_failure(event, form, error),
    )


def _log_author_failure(event: str, form: ClassInbound, error: Exception) -> None:
    logger.warning(
        event,
        session_id=temporalio.activity.info().workflow_id,
        class_path=form.class_path,
        error_type=type(error).__name__,
        error_message=str(error),
    )


async def _compile(form: ClassInbound, declared: frozenset[str], workflow_name: str) -> CompiledSessionInbound:
    if len(form.model_dump_json().encode()) > SESSION_INBOUND_FORM_MAX_BYTES:
        return CompileRefused(refusal=refusal(ChannelErrorCode.TOO_LARGE))
    try:
        with workflows.run_activities_locally():
            return await compile_session_inbound_activity(form, sorted(declared), workflow_name)
    except ActivityError as error:
        if is_cancelled_exception(error):
            raise
        # The build outlasted its local activity, or the worker failed it: a refusal still, never an Update error.
        logger.warning(
            "session_inbound_compile_failed",
            class_path=form.class_path,
            failure=_failure_text(error),
        )
        message = (
            "The inbound's class could not be built in time: building it and its subscription() must be quick. "
            "The inbound was not added."
        )
        return CompileRefused(refusal=refusal(ChannelErrorCode.UNKNOWN_CLASS, message=message))


def _failure_text(error: BaseException) -> str:
    # An ActivityError says only "Activity task failed": its cause says why.
    cause = error.__cause__
    return f"{type(error).__name__}: {error}" + (f" ({type(cause).__name__}: {cause})" if cause is not None else "")


class SessionInboundsPutter(Protocol):
    async def put_session_inbounds(
        self, request: PutSessionInboundsRequest, budget_seconds: float
    ) -> SessionInboundsPut: ...


class SessionInboundsState(BaseModel):
    """What Continue-As-New carries of the set: the next run holds the same inbounds, at the same version."""

    inbounds: list[StoredSessionInbound] = Field(default_factory=list)
    version: int = 0
    origin_released: bool = False


class _InFlight[ResultT]:
    """A change being made: the same change sent again waits for its answer rather than making its own."""

    def __init__(self, form: ClassInbound | None) -> None:
        self.form = form
        self.done = asyncio.Event()
        self.result: ResultT | None = None


@dataclass(frozen=True)
class _Run:
    """What every change of a run sends with: fixed for the run, so bound once rather than passed to each change."""

    putter: SessionInboundsPutter
    session_id: str
    chain_id: str
    now: Callable[[], float]


class SessionInboundSet:
    """The inbounds a Session holds besides its agent's, in the order it added them, and the last version it sent.

    Changes run one at a time, under a lock of their own: never the lock of the inbound handlers, so an event's
    handler never waits for the controller, nor a change for a handler. The Workflows API cuts an Update's call at 20
    seconds while the Update goes on, and the tool's call is then sent again as a new Update: that one joins the
    change in flight, so a slow controller gets one change, not one per resend.

    The set is the source of truth, and the controller's rows a copy: a stale answer sends the set again above the
    controller's version, and an unanswered put sends the set held before it again. When that put goes unanswered
    too, the controller may keep rows the Session no longer holds, or miss one it holds, until the Session's next
    change: the tool got ``unavailable``, and sending the change again sends the whole set.

    Each run binds the set (``bind``) before it takes a change; a set bound with no controller to send to, or never
    bound, refuses every change ``no_control_plane``.

    ``workflow_name`` is the name the Session's Workflow registered its agent's inbounds under
    (``inbound_handlers.register_inbounds``): the inbounds it adds are built for that agent.
    """

    def __init__(self, workflow_name: str) -> None:
        self._workflow_name = workflow_name
        self._held = OwnSessionInbounds()
        self._version = 0
        # The ids of the inbounds being added: an event for one may come before the controller answers the put.
        self._pending: set[str] = set()
        self._lock = asyncio.Lock()
        self._in_flight: dict[tuple[str, str], _InFlight[AddSessionInboundResult | RemoveSessionInboundResult]] = {}
        # Set by ``bind``: the Session's id for the log, and what this run's changes send with, None for a worker with
        # no controller to send to.
        self._session_id: str | None = None
        self._run: _Run | None = None

    def bind(
        self,
        putter: SessionInboundsPutter | None,
        *,
        session_id: str,
        chain_id: Callable[[], str],
        now: Callable[[], float],
    ) -> None:
        """Send this run's changes with ``putter``, None for no controller: once per run, a continued one included,
        before any change. ``chain_id`` is read only with a putter, as only a Workflow has a chain."""

        self._session_id = session_id
        self._run = (
            _Run(putter=putter, session_id=session_id, chain_id=chain_id(), now=now) if putter is not None else None
        )

    def _bound(self, change: str) -> _Run | None:
        # The one place a change finds no controller to send to: the caller refuses it ``no_control_plane``.
        if self._run is None:
            logger.warning("session_inbounds_no_control_plane", session_id=self._session_id, change=change)
        return self._run

    def restore(self, state: SessionInboundsState) -> None:
        self._held = OwnSessionInbounds.of(state.inbounds, origin_released=state.origin_released)
        self._version = state.version

    def export(self) -> SessionInboundsState:
        return SessionInboundsState(
            inbounds=list(self._held.inbounds.values()),
            version=self._version,
            origin_released=self._held.origin_released,
        )

    @property
    def origin_released(self) -> bool:
        return self._held.origin_released

    def stored(self, inbound_id: str) -> StoredSessionInbound | None:
        return self._held.get(inbound_id)

    def pending(self, inbound_id: str) -> bool:
        return inbound_id in self._pending

    def holds_own(self) -> bool:
        """Whether the Session holds an inbound of its own, or is adding one."""

        return bool(self._held.inbounds or self._pending)

    def ids(self, origin: str | None) -> list[str]:
        """The origin first, unless released, then the Session's own in the order it added them."""

        return self._held.ids(origin)

    async def apply_start(self, forms: Sequence[ClassInbound], *, declared: frozenset[str]) -> ChannelRefusal | None:
        """Take the inbounds of the start request, all or none: None once the controller accepted them all."""

        run = self._bound("start")
        if run is None:
            return refusal(ChannelErrorCode.NO_CONTROL_PLANE)
        too_many = start_cap_refusal(len(forms), cap=MAX_SESSION_INBOUNDS)
        if too_many is not None:
            return too_many
        compiled: dict[str, StoredSessionInbound] = {}
        for index, form in enumerate(forms):
            result = await _compile(form, declared, self._workflow_name)
            entry = start_entry(index, form, result, compiled)
            if isinstance(entry, ChannelRefusal):
                return entry
            compiled[entry.id] = StoredSessionInbound(inbound=form, entry=entry)
        deadline = run.now() + CHANGE_BUDGET.total_seconds()
        async with self._lock:
            started = OwnSessionInbounds(compiled)
            refused = await self._change(run, started, deadline=deadline, change="start")
            if refused is not None:
                return refused
            self._held = started
            return None

    async def add(self, form: ClassInbound, *, declared: frozenset[str]) -> AddSessionInboundResult:
        run = self._bound("add")
        if run is None:
            return AddSessionInboundResult(refusal=refusal(ChannelErrorCode.NO_CONTROL_PLANE))
        # From the Update's arrival: a change waiting for an earlier one spends its own budget waiting.
        deadline = run.now() + CHANGE_BUDGET.total_seconds()
        compiled = await _compile(form, declared, self._workflow_name)
        if isinstance(compiled, CompileRefused):
            return AddSessionInboundResult(refusal=compiled.refusal)
        entry = compiled.entry
        return await self._once(
            ("add", entry.id),
            form,
            lambda: self._add(run, form, entry, deadline=deadline),
            lambda: AddSessionInboundResult(refusal=_unavailable("add", entry.id)),
        )

    async def _add(
        self, run: _Run, form: ClassInbound, entry: SessionInboundInput, *, deadline: float
    ) -> AddSessionInboundResult:
        async with self._lock:
            stored = StoredSessionInbound(inbound=form, entry=entry)
            added = self._held.add(stored, cap=MAX_SESSION_INBOUNDS)
            if isinstance(added, ChannelRefusal):
                return AddSessionInboundResult(refusal=added)
            if isinstance(added, InboundAlreadyHeld):
                return AddSessionInboundResult(inbound_id=entry.id)
            self._pending.add(entry.id)
            try:
                refused = await self._change(run, added.inbounds, deadline=deadline, change="add", inbound_id=entry.id)
                if refused is not None:
                    return AddSessionInboundResult(refusal=_naming(refused, entry.id))
                self._held = added.inbounds
                return AddSessionInboundResult(inbound_id=entry.id)
            finally:
                self._pending.discard(entry.id)

    async def remove(self, inbound_id: str, *, origin: str | None) -> RemoveSessionInboundResult:
        # From the Update's arrival, as an add's. An unbound set has no clock, and ``_remove`` refuses before it reads
        # the deadline, once it knows whether the Session holds the inbound.
        run = self._run
        deadline = run.now() + CHANGE_BUDGET.total_seconds() if run is not None else 0.0
        return await self._once(
            ("remove", inbound_id),
            None,
            lambda: self._remove(inbound_id, origin=origin, deadline=deadline),
            lambda: RemoveSessionInboundResult(refusal=_unavailable("remove", inbound_id)),
        )

    async def _remove(self, inbound_id: str, *, origin: str | None, deadline: float) -> RemoveSessionInboundResult:
        async with self._lock:
            removed = self._held.remove(inbound_id, origin=origin)
            if removed is None:
                return RemoveSessionInboundResult(removed=False)
            run = self._bound("remove")
            if run is None:
                return RemoveSessionInboundResult(refusal=refusal(ChannelErrorCode.NO_CONTROL_PLANE))
            refused = await self._change(
                run, removed.inbounds, deadline=deadline, change="remove", inbound_id=inbound_id
            )
            if refused is not None:
                return RemoveSessionInboundResult(refusal=_naming(refused, inbound_id))
            self._held = removed.inbounds
            return RemoveSessionInboundResult(removed=True)

    async def _once[ResultT: AddSessionInboundResult | RemoveSessionInboundResult](
        self,
        key: tuple[str, str],
        form: ClassInbound | None,
        run: Callable[[], Awaitable[ResultT]],
        unavailable: Callable[[], ResultT],
    ) -> ResultT:
        """Make the change under ``key``, or join the same change in flight under it and answer what it answers.

        A change joins only one of the same ``form`` (a removal has none, so it always joins). A change of another
        form runs on its own, after the one in flight, and registers under ``key`` only when nothing is in flight
        there. A joined change that ended with no answer, such as one cancelled, answers ``unavailable``.
        """

        joined = self._in_flight.get(key)
        if joined is not None and joined.form == form:
            await joined.done.wait()
            if joined.result is not None:
                # The change under ``key`` is of the same kind, so its answer is of the same type.
                return cast(ResultT, joined.result)
            return unavailable()
        in_flight = _InFlight[AddSessionInboundResult | RemoveSessionInboundResult](form)
        if joined is None:
            self._in_flight[key] = in_flight
        try:
            result = await run()
            in_flight.result = result
            return result
        finally:
            in_flight.done.set()
            if self._in_flight.get(key) is in_flight:
                del self._in_flight[key]

    async def _change(
        self,
        run: _Run,
        inbounds: OwnSessionInbounds,
        *,
        deadline: float,
        change: str,
        inbound_id: str | None = None,
    ) -> ChannelRefusal | None:
        """Send the set the change makes; None once the controller accepted it, else why the change is refused.

        A stale answer (a later version is stored, such as after a reset) is sent once more, above that version.
        A put that got no answer may have been stored, so the set the Session holds is sent again, best effort, in
        the end of the budget kept for it. A put the controller answered with an error was not stored: no restore.
        A cancellation, such as of the Update that made the change, goes on up: it is no answer to restore after.
        """

        log = {"session_id": run.session_id, "chain_id": run.chain_id, "change": change, "inbound_id": inbound_id}
        entries = [stored.entry for stored in inbounds.inbounds.values()]
        origin_released = inbounds.origin_released
        put_deadline = deadline - RESTORE_BUDGET.total_seconds()
        for _ in range(2):
            put, sent = await self._put(run, entries, origin_released, budget=put_deadline - run.now())
            if isinstance(put, PutAnswered):
                result = put.result
                if result.outcome == PutSessionInboundsOutcome.STALE:
                    if result.current_version is not None:
                        self._version = max(self._version, result.current_version)
                    continue
                if result.outcome == PutSessionInboundsOutcome.ACCEPTED:
                    return None
                if result.outcome == PutSessionInboundsOutcome.REFUSED:
                    return result.refusal or refusal(ChannelErrorCode.UNAVAILABLE)
            if isinstance(put, PutUnsupported):
                logger.warning("session_inbounds_put_unsupported", version=self._version, **log)
                return refusal(ChannelErrorCode.UNSUPPORTED)
            logger.warning(
                "session_inbounds_put_failed",
                version=self._version,
                outcome=put.result.outcome if isinstance(put, PutAnswered) else None,
                failure=put.failure if isinstance(put, PutAnsweredError | PutNoAnswer) else None,
                status_code=put.status_code if isinstance(put, PutAnsweredError) else None,
                **log,
            )
            if isinstance(put, PutAnsweredError):
                return refusal(ChannelErrorCode.UNAVAILABLE, message=_answered_error(put.status_code, change))
            if sent:
                await self._restore(run, deadline=deadline, log=log)
            return _unavailable(change)
        logger.warning("session_inbounds_put_stale", version=self._version, **log)
        return _unavailable(change)

    async def _restore(self, run: _Run, *, deadline: float, log: dict[str, str | None]) -> None:
        # A cancellation of the restore's put goes on up from ``_put``, as the change's own does.
        put, _sent = await self._put(
            run,
            [stored.entry for stored in self._held.inbounds.values()],
            self._held.origin_released,
            # Its own share at least: a put that ran past its end, such as one retried on another worker, still gets
            # the restore that undoes what it may have stored.
            budget=max(deadline - run.now(), RESTORE_BUDGET.total_seconds()),
        )
        if not isinstance(put, PutAnswered) or put.result.outcome != PutSessionInboundsOutcome.ACCEPTED:
            logger.warning(
                "session_inbounds_restore_failed",
                version=self._version,
                outcome=put.result.outcome if isinstance(put, PutAnswered) else None,
                failure=put.failure if isinstance(put, PutAnsweredError | PutNoAnswer) else None,
                **log,
            )

    async def _put(
        self, run: _Run, entries: list[SessionInboundInput], origin_released: bool, *, budget: float
    ) -> tuple[SessionInboundsPut, bool]:
        """The put's outcome, and whether it was sent: a put never sent leaves nothing at the controller to restore.

        Raises:
            ActivityError: the put's cancellation, such as its Update's, which goes on up as a cancelled compile does.
        """

        if budget <= 0:
            return PutNoAnswer(failure="no time left for the change"), False
        if self._version >= SESSION_INBOUNDS_VERSION_MAX:
            return PutNoAnswer(failure="the Session has sent as many versions as the controller stores"), False
        # One more than the last put sent, accepted or not: the controller tells a retry by its version.
        self._version += 1
        request = PutSessionInboundsRequest(
            session_id=run.session_id,
            chain_id=run.chain_id,
            version=self._version,
            inbounds=[SessionInboundPutEntry.model_validate(entry, from_attributes=True) for entry in entries],
            origin_released=origin_released,
        )
        try:
            put = await run.putter.put_session_inbounds(request, budget)
        except Exception as error:  # noqa: BLE001 - such as the Activity timing out: the change waits no more
            if is_cancelled_exception(error):
                raise
            return PutNoAnswer(failure=_failure_text(error)), True
        return put, True


def _answered_error(status_code: int, change: str) -> str:
    return (
        f"The agents control plane refused the change (HTTP {status_code}), so the inbound was not "
        f"{_CHANGED[change]}. The worker's log says why."
    )


_CHANGED: Final = {"start": "added", "add": "added", "remove": "removed"}


def _naming(refused: ChannelRefusal, inbound_id: str) -> ChannelRefusal:
    """The refusal of a change, naming the inbound it changed unless the controller named another entry of the set.

    The controller can refuse a put for an inbound the Session already holds, such as one whose trigger is gone.
    """

    return refused if refused.inbound_id is not None else refused.model_copy(update={"inbound_id": inbound_id})


def _unavailable(change: str, inbound_id: str | None = None) -> ChannelRefusal:
    # The code's fixed text says "was not added": a removal says so of itself.
    message = (
        None
        if _CHANGED[change] == "added"
        else "The inbound could not be removed in time, and is kept: try again later."
    )
    return refusal(ChannelErrorCode.UNAVAILABLE, inbound_id=inbound_id, message=message)


__all__ = [
    "CHANGE_BUDGET",
    "COMPILE_SESSION_INBOUND_ACTIVITY_NAME",
    "MAX_SESSION_INBOUNDS",
    "RESTORE_BUDGET",
    "CompileRefused",
    "CompiledEntry",
    "CompiledSessionInbound",
    "SessionInboundSet",
    "SessionInboundsPutter",
    "SessionInboundsState",
    "compile_session_inbound",
    "compile_session_inbound_activity",
    "refusal",
]
