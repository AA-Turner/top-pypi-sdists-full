from __future__ import annotations

import copy
import datetime
import json
import sys
import threading
import time
from collections.abc import Awaitable, Callable, Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any

from bitfab.constants import (
    _replay_context,
    _seed_context,
    running_replay_sandboxes,
)
from bitfab.mock_override import MockOverrideCtx, SpanNodeMeta
from bitfab.real_services import RealServices, calls_real_service
from bitfab.running_trace import traced_function_is_running
from bitfab.subtree import unrecorded
from bitfab.warn_once import warn_once

SANDBOX_SESSION_KEY = "sandbox_session"
SANDBOX_REPORT_CONTEXT_KEY = "__bitfabSandbox"
SANDBOX_FIXTURE_PREFIX = "sandbox:"
NO_RECORDING = "no-recording"
STARTED_EMPTY = "empty"
STARTED_WITH_NOTHING = (NO_RECORDING, STARTED_EMPTY)
RECORDING_TRACE_KEY = "recordingTraceId"
SANDBOXES_WITH_RECORDING_CHECK = ("Browserbase",)
DATETIME_SANDBOX_NAME = "datetime"
CLOCK_STARTED_AT = "clockStartedAt"
CLOCK_SET_BY = "setBy"


@dataclass(frozen=True)
class RecordedSpan:
    """One span from the original trace, as ``SandboxStartCtx.recorded_spans`` returns it.

    Attributes:
        span_name: The span's name in the original trace.
        trace_function_key: Its trace function key, or ``None`` for a span an
            integration recorded without one.
        input: The recorded input.
        output: The recorded output.
    """

    span_name: str
    trace_function_key: str | None
    input: Any
    output: Any


@dataclass(frozen=True)
class SandboxStartCtx:
    """What a sandbox's ``start`` receives when a scenario run first calls it.

    Attributes:
        name: The sandbox's name.
        original_trace_id: The trace being run again.
        trace_started_at: When the original trace started (ISO 8601), or
            ``None`` when it is not known.
        attempt: The attempt number for this item, starting at 0.
        recorded_state: The state recorded for this sandbox on the original
            trace with ``get_current_trace().record_sandbox_state``, or
            ``None`` when nothing was recorded.
        recorded_modes: The modes the original trace noted its recording of
            this service can run in, such as ``("recorded",)``. ``None``
            when it noted none: the client had not set the service in
            ``sandboxes``, so the trace may hold none of its calls.
    """

    name: str
    original_trace_id: str | None
    trace_started_at: str | None
    attempt: int
    recorded_state: Any
    load_recorded_spans: Callable[
        [str | Callable[[str], bool] | None], list[RecordedSpan]
    ] = field(repr=False)
    recorded_modes: tuple[str, ...] | None = None

    def recorded_spans(
        self, name: str | None = None, *, prefix: str | None = None
    ) -> list[RecordedSpan]:
        """Spans of the original trace, in the order they started.

        Args:
            name: Only spans with this span name.
            prefix: Only spans whose name starts with this text.

        With neither, every span below the root is returned, which downloads
        each one, so narrow it when you can. Only the spans asked for are
        downloaded from Bitfab, each the first time any sandbox in the item
        asks for it, then reused.
        """
        if prefix is None:
            return self.load_recorded_spans(name)
        return self.load_recorded_spans(
            lambda span_name: (
                span_name.startswith(prefix) and (name is None or span_name == name)
            )
        )


@dataclass(frozen=True)
class Sandbox:
    """A stand-in for one outside service that answers its calls during a scenario run.

    Unlike a mock, a sandbox keeps state for the length of one scenario run, so
    a write followed by a read sees the write.

    Args:
        name: The service it stands in for, such as ``"Gmail"`` or
            ``"Payments"``. Shown on every call it answers.
        match: Chooses the calls it answers, from the same span metadata a
            mock override's ``match`` receives. Beneath a ``trace`` root every
            call's ``trace_function_key`` is the root's, so match on
            ``span_name``, the name ``node(name=...)`` gives a call. A custom
            sandbox that answers no calls in a scenario run warns once.
        handle: ``handle(state, call)`` answers one call and may change
            ``state``. ``call`` carries the call's ``node``, ``inputs`` and
            ``kwargs``. What it returns is the call's result.
        start: ``start(ctx)`` builds the starting state for one scenario run,
            before its first matched call. ``None`` starts from the state the
            original trace recorded for this sandbox, or ``{}``. Change the
            state here to run a different scenario. The state must be
            JSON.
        integration: The ``Bitfab(integrations=...)`` name that covers this
            service's data, such as ``"gmail"``. While the client has it off,
            the run's trace shows how many calls the sandbox answered but
            not its state. ``None`` (default) always shows the state.
        mode: The mode the sandbox runs in, such as ``"recorded"`` or
            ``"read-real-write-fake"``, shown on the run's trace. ``None``
            (default) shows none.
        load: ``load(ctx, value)`` builds the starting state from the state
            saved for this sandbox and the original trace (see
            :class:`~bitfab.sandbox_stores.SandboxStoresClient`). When there
            is saved state, it is used instead of ``start``. ``None``
            (default) starts from the saved state as it is.
        is_write: ``is_write(call)`` says whether a call writes. The
            sandbox's state is saved to the run's trace right after each
            call it returns ``True`` for, in the background, as well as when
            the scenario run ends. ``None`` (default) saves only when the item
            ends. Also marks each call's access on the run's trace as a read
            or a write.
        accessed_object: ``accessed_object(call)`` names the object one call
            reads or writes, such as a channel and message timestamp or a
            repository path, shown on that call's access in the run's trace.
            Return ``None`` when the call touches no one object. ``None``
            (default) shows no object.
        inside_trace_only: ``True`` answers only the calls your traced
            function makes before it returns. A call made outside it, such as
            one in a background task that runs after the response, goes to the
            real service, and what it writes there stays. ``False`` (default)
            answers every call during a scenario run.
    """

    name: str
    match: Callable[[SpanNodeMeta], bool]
    handle: Callable[[Any, MockOverrideCtx], Any]
    start: Callable[[SandboxStartCtx], Any] | None = None
    integration: str | None = None
    mode: str | None = None
    load: Callable[[SandboxStartCtx, Any], Any] | None = None
    is_write: Callable[[MockOverrideCtx], bool] | None = None
    accessed_object: Callable[[MockOverrideCtx], str | None] | None = None
    inside_trace_only: bool = False


@dataclass(frozen=True)
class LiveSandbox(Sandbox):
    recording_trace_id: str | None = None
    load_recording: Callable[[], bool] | None = None


@dataclass(frozen=True)
class DatetimeSandbox(Sandbox):
    start_at: datetime.datetime | None = None
    offset: datetime.timedelta = datetime.timedelta(0)
    packages: tuple[str, ...] = ()


def clock_state(started_at: datetime.datetime, set_by: str) -> dict[str, Any]:
    return {CLOCK_STARTED_AT: _iso(started_at), CLOCK_SET_BY: set_by}


def serves_recording_in_seed(sandbox: Sandbox) -> bool:
    return isinstance(sandbox, LiveSandbox) and sandbox.recording_trace_id is not None


def is_live_sandbox(sandbox: Sandbox) -> bool:
    return isinstance(sandbox, LiveSandbox)


def _as_stored(_start_ctx: SandboxStartCtx, value: Any) -> Any:
    return value


@dataclass(frozen=True)
class SandboxStoreBinding:
    read: Callable[[str], dict[str, Any] | None]
    write: Callable[[dict[str, Any]], Any]
    read_saved: Callable[[str], dict[str, Any] | None] | None = None

    def write_states(self, states: dict[str, Any]) -> None:
        if states:
            self.write(states)


def _ensure_json(name: str, state: Any) -> None:
    try:
        json.dumps(state)
    except (TypeError, ValueError) as error:
        raise TypeError(
            f"The {name} sandbox's state must be JSON ({error}); return dicts, "
            "lists, strings, numbers, booleans and None from start."
        ) from error


def _iso(moment: datetime.datetime) -> str:
    return (
        moment.astimezone(datetime.timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def recorded_state(start_ctx: SandboxStartCtx) -> Any:
    return {} if start_ctx.recorded_state is None else start_ctx.recorded_state


@dataclass
class ReplayClock:
    zero: datetime.datetime
    from_recording: datetime.timedelta | None = None

    @staticmethod
    def starting_at(moment: datetime.datetime) -> ReplayClock:
        clock = ReplayClock(moment)
        clock.move_to(moment)
        return clock

    def now(self) -> datetime.datetime:
        return self.zero + datetime.timedelta(seconds=time.monotonic())

    def move_to(self, moment: datetime.datetime) -> None:
        self.zero = moment - datetime.timedelta(seconds=time.monotonic())


@dataclass
class SandboxSession:
    sandboxes: Sequence[Sandbox]
    client: Any
    make_start_ctx: Callable[[Sandbox], SandboxStartCtx]
    trace_started_at: str | None = None
    store: SandboxStoreBinding | None = None
    keep_start_states: bool = False
    chosen_by: Callable[[Sandbox], str] | None = None
    started: float = field(default_factory=time.monotonic)
    _states: dict[str, Any] = field(default_factory=dict)
    _start_states: dict[str, Any] = field(default_factory=dict)
    _stored_entries: dict[str, dict[str, Any] | None] = field(default_factory=dict)
    _reports: dict[str, dict[str, Any]] = field(default_factory=dict)
    _failures: list[BaseException] = field(default_factory=list)
    _lock: threading.RLock = field(default_factory=threading.RLock)
    _save_pending: bool = False
    _saving: bool = False
    _saved: threading.Condition | None = None
    _at_item_end: list[Callable[[], Awaitable[None]]] = field(default_factory=list)
    _clock: ReplayClock | None = None

    def datetime_sandbox(self) -> DatetimeSandbox | None:
        return next(
            (s for s in self.sandboxes if isinstance(s, DatetimeSandbox)),
            None,
        )

    def start_clock(self) -> None:
        sandbox = self.datetime_sandbox()
        if sandbox is None:
            return
        with self._lock:
            state = self._state_for(sandbox, _ignore_report)
            started_at = parse_timestamp(state[CLOCK_STARTED_AT])
            if started_at is not None:
                self._clock = ReplayClock.starting_at(started_at)

    def clock_report(self) -> dict[str, Any] | None:
        report = self._reports.get(DATETIME_SANDBOX_NAME)
        return None if report is None else {SANDBOX_REPORT_CONTEXT_KEY: report}

    def clock_at(self, recorded: datetime.datetime | None) -> datetime.datetime | None:
        sandbox = self.datetime_sandbox()
        with self._lock:
            clock = self._clock
            if sandbox is None or clock is None:
                return None
            if recorded is None:
                return clock.now()
            if clock.from_recording is None:
                self._place_in_recording(sandbox, clock, recorded)
            else:
                clock.move_to(max(clock.now(), recorded + clock.from_recording))
            return clock.now()

    def _place_in_recording(
        self,
        sandbox: DatetimeSandbox,
        clock: ReplayClock,
        recorded: datetime.datetime,
    ) -> None:
        entry = self._stored_entries.get(sandbox.name)
        if sandbox.start_at is not None or entry is not None:
            clock.from_recording = clock.now() - recorded
            return
        clock.from_recording = sandbox.offset
        clock.move_to(recorded + sandbox.offset)
        started_at = _iso(recorded + sandbox.offset)
        self._states[sandbox.name][CLOCK_STARTED_AT] = started_at
        self._reports[sandbox.name]["startState"][CLOCK_STARTED_AT] = started_at

    def when_item_ends(self, run: Callable[[], Awaitable[None]]) -> None:
        with self._lock:
            self._at_item_end.append(run)

    async def end_item(self) -> None:
        with self._lock:
            ending, self._at_item_end = self._at_item_end, []
        for run in ending:
            try:
                await run()
            except Exception as error:
                self.fail(error)

    def has_work_at_item_end(self) -> bool:
        with self._lock:
            return bool(self._at_item_end)

    def load_linked_recordings(self) -> None:
        for sandbox in self.sandboxes:
            if (
                isinstance(sandbox, LiveSandbox)
                and sandbox.recording_trace_id is not None
                and sandbox.load_recording is not None
            ):
                sandbox.load_recording()

    def saved_state(self, name: str) -> Any:
        if self.store is None or self.store.read_saved is None:
            return None
        return (self.store.read_saved(name) or {}).get("state")

    def fail(self, error: BaseException) -> None:
        with self._lock:
            self._failures.append(error)

    def failure(self) -> BaseException | None:
        with self._lock:
            return self._failures[0] if self._failures else None

    def elapsed_ms(self) -> int:
        return int((time.monotonic() - self.started) * 1000)

    def find(self, node: SpanNodeMeta) -> Sandbox | None:
        return next(
            (sandbox for sandbox in self.sandboxes if unrecorded(sandbox.match, node)),
            None,
        )

    def answers_now(self, name: str) -> bool:
        sandbox = self.find_named(name)
        return sandbox is not None and not leaves_calls_to_the_service(sandbox)

    def leaves_to_the_service(self, integration: str) -> bool:
        return any(
            not is_sandbox_off(sandbox)
            and (sandbox.integration or sandbox.name.lower()) == integration
            and leaves_calls_to_the_service(sandbox)
            for sandbox in self.sandboxes
        )

    def has(self, name: str) -> bool:
        return any(sandbox.name == name for sandbox in self.sandboxes)

    def answer(
        self,
        sandbox: Sandbox,
        call: MockOverrideCtx,
        attach_report: Callable[[dict[str, Any]], None],
        attach_access: Callable[[dict[str, Any]], None] = lambda _access: None,
    ) -> Any:
        with self._lock:
            access = self._access_of(sandbox, call)
            try:
                state = self._state_for(sandbox, attach_report)
                result = unrecorded(sandbox.handle, state, call)
                self._reports[sandbox.name]["calls"] += 1
                if access["access"] == "write":
                    self._save_soon()
                return result
            except BaseException:
                access["failed"] = True
                raise
            finally:
                attach_access(access)

    def answer_live(
        self,
        sandbox: Sandbox,
        call: MockOverrideCtx,
        run: Callable[[], Any],
        attach_report: Callable[[dict[str, Any]], None],
        attach_access: Callable[[dict[str, Any]], None] = lambda _access: None,
    ) -> Any:
        access = self._record_live(sandbox, call, attach_report, attach_access)
        try:
            return run()
        except BaseException:
            access["failed"] = True
            raise

    async def answer_live_async(
        self,
        sandbox: Sandbox,
        call: MockOverrideCtx,
        run: Callable[[], Awaitable[Any]],
        attach_report: Callable[[dict[str, Any]], None],
        attach_access: Callable[[dict[str, Any]], None] = lambda _access: None,
    ) -> Any:
        access = self._record_live(sandbox, call, attach_report, attach_access)
        try:
            return await run()
        except BaseException:
            access["failed"] = True
            raise

    def _record_live(
        self,
        sandbox: Sandbox,
        call: MockOverrideCtx,
        attach_report: Callable[[dict[str, Any]], None],
        attach_access: Callable[[dict[str, Any]], None],
    ) -> dict[str, Any]:
        with self._lock:
            access = self._access_of(sandbox, call)
            attach_access(access)
            try:
                state = self._state_for(sandbox, attach_report)
                unrecorded(sandbox.handle, state, call)
                self._reports[sandbox.name]["calls"] += 1
            except BaseException:
                access["failed"] = True
                raise
            return access

    def _access_of(self, sandbox: Sandbox, call: MockOverrideCtx) -> dict[str, Any]:
        writes = (
            None
            if sandbox.is_write is None
            else bool(unrecorded(sandbox.is_write, call))
        )
        withheld = sandbox.integration in getattr(
            self.client, "_disabled_integrations", ()
        )
        accessed = None
        if not withheld and sandbox.accessed_object is not None:
            accessed = unrecorded(sandbox.accessed_object, call)
        now = self.now()
        access: dict[str, Any] = {
            "sandbox": sandbox.name,
            "call": call.node.trace_function_key,
            "access": None if writes is None else ("write" if writes else "read"),
            "object": accessed,
            "at": _iso(datetime.datetime.now(datetime.timezone.utc)),
            "sandboxTime": None if now is None else _iso(now),
        }
        if withheld and sandbox.accessed_object is not None:
            access["objectWithheldBecauseOff"] = sandbox.integration
        return access

    def now(self) -> datetime.datetime | None:
        clock = self._clock
        if clock is not None:
            return clock.now()
        started_at = parse_timestamp(self.trace_started_at)
        if started_at is None:
            return None
        return started_at + datetime.timedelta(milliseconds=self.elapsed_ms())

    def _saved_condition(self) -> threading.Condition:
        if self._saved is None:
            self._saved = threading.Condition(self._lock)
        return self._saved

    def _save_soon(self) -> None:
        if self.store is None:
            return
        self._save_pending = True
        if self._saving:
            return
        self._saving = True
        threading.Thread(target=self._save_while_changed, daemon=True).start()

    def _save_while_changed(self) -> None:
        while True:
            with self._lock:
                if not self._save_pending or self.store is None:
                    self._saving = False
                    self._saved_condition().notify_all()
                    return
                self._save_pending = False
                snapshot = copy.deepcopy(self._stored_states())
                store = self.store
            try:
                store.write_states(snapshot)
            except Exception:
                continue

    def unanswered_sandboxes(self) -> list[str]:
        with self._lock:
            return [
                sandbox.name
                for sandbox in self.sandboxes
                if sandbox.match is not _never
                and not is_live_sandbox(sandbox)
                and sandbox.name not in self._reports
            ]

    def find_named(self, name: str) -> Sandbox | None:
        return next(
            (
                sandbox
                for sandbox in self.sandboxes
                if sandbox.name == name and sandbox.match is not _never
            ),
            None,
        )

    def state_of(
        self, sandbox: Sandbox, attach_report: Callable[[dict[str, Any]], None]
    ) -> Any:
        with self._lock:
            return self._state_for(sandbox, attach_report)

    def _state_for(
        self, sandbox: Sandbox, attach_report: Callable[[dict[str, Any]], None]
    ) -> Any:
        if sandbox.name in self._states:
            return self._states[sandbox.name]
        start_ctx = self.make_start_ctx(sandbox)
        live = is_live_sandbox(sandbox)
        entry = None if live else self._stored_entry(sandbox.name)
        if entry is None:
            state = unrecorded(sandbox.start or recorded_state, start_ctx)
        else:
            state = unrecorded(
                sandbox.load or _as_stored,
                start_ctx,
                copy.deepcopy(entry.get("state")),
            )
        _ensure_json(sandbox.name, state)
        self._states[sandbox.name] = state
        if self.keep_start_states:
            self._start_states[sandbox.name] = copy.deepcopy(state)
        report: dict[str, Any] = {
            "name": sandbox.name,
            "traceStartedAt": start_ctx.trace_started_at,
            "calls": 0,
        }
        if self.store is not None and not live:
            report["startedFromSavedState"] = entry is not None
            if entry is not None and entry.get("savedStateOf") is not None:
                report["savedStateOf"] = entry["savedStateOf"]
        if self.chosen_by is not None:
            report["chosenBy"] = self.chosen_by(sandbox)
        if sandbox.mode is not None:
            report["mode"] = sandbox.mode
        started_from = _started_from(state)
        if started_from is not None:
            report["startedFrom"] = started_from
        if sandbox.integration in getattr(self.client, "_disabled_integrations", ()):
            report["stateWithheldBecauseOff"] = sandbox.integration
        else:
            report["startState"] = copy.deepcopy(state)
            report["endState"] = state
        self._reports[sandbox.name] = report
        attach_report({SANDBOX_REPORT_CONTEXT_KEY: report})
        return state

    def _stored_entry(self, name: str) -> dict[str, Any] | None:
        if self.store is None:
            return None
        if name not in self._stored_entries:
            self._stored_entries[name] = self.store.read(name)
        return self._stored_entries[name]

    def start_states(self) -> dict[str, Any]:
        with self._lock:
            for sandbox in self.sandboxes:
                if not is_sandbox_off(sandbox):
                    self._state_for(sandbox, _ignore_report)
            return copy.deepcopy(self._start_states)

    def save_to_store(self) -> None:
        if self.store is None:
            return
        with self._lock:
            while self._saving:
                self._saved_condition().wait()
            states = self._stored_states()
        self.store.write_states(states)

    def _stored_states(self) -> dict[str, Any]:
        live = {sandbox.name for sandbox in self.sandboxes if is_live_sandbox(sandbox)}
        return {name: state for name, state in self._states.items() if name not in live}


def _started_from(state: Any) -> str | None:
    if not isinstance(state, dict):
        return None
    boxes = state.get("mailboxes")
    held = boxes[0] if isinstance(boxes, list) and boxes else state
    found = held.get("startedFrom") if isinstance(held, dict) else None
    return found if found in STARTED_WITH_NOTHING else None


def _ignore_report(_report: dict[str, Any]) -> None:
    return None


def leaves_calls_to_the_service(sandbox: Sandbox) -> bool:
    return sends_for_real(sandbox) or (
        sandbox.inside_trace_only and not traced_function_is_running()
    )


def sends_for_real(sandbox: Sandbox) -> bool:
    return calls_real_service(sandbox.name, sandbox.integration)


def _never(_node: SpanNodeMeta) -> bool:
    return False


def _unreachable(_state: Any, _call: MockOverrideCtx) -> Any:
    raise RuntimeError("A sandbox turned off answers no calls.")


POSTGRES_SANDBOX_NAME = "postgres"


def is_sandbox_off(sandbox: Sandbox) -> bool:
    return sandbox.match is _never


def sandbox_off(name: str) -> Sandbox:
    """Turn a built-in sandbox off for a scenario run, by name.

    Pass it in ``sandboxes``: ``sandboxes=[sandbox_off("Gmail")]``. Gmail and
    GitHub calls then get their recorded output when the run mocks them, and
    are otherwise refused, never sent. Calls to every other service are sent as
    they are in production.
    """
    return Sandbox(name=name, match=_never, handle=_unreachable)


@dataclass(frozen=True)
class WithoutSandbox(RealServices, Sandbox):
    """What ``without_sandbox`` returns: a ``with`` block or a decorator.

    It is a ``Sandbox`` too, so one passed in ``sandboxes`` still turns that
    sandbox off. That use is deprecated: pass ``sandbox_off(name)`` instead.
    """

    services: tuple[str, ...] = ()
    check: Callable[[tuple[str, ...]], None] = field(
        default=lambda _services: None, repr=False
    )


def block_without_sandbox(
    services: tuple[str, ...], check: Callable[[tuple[str, ...]], None]
) -> WithoutSandbox:
    return WithoutSandbox(
        name=services[0],
        match=_never,
        handle=_unreachable,
        services=services,
        check=check,
    )


def warn_of_blocks_used_as_settings(sandboxes: Iterable[Any]) -> None:
    for sandbox in sandboxes:
        if not isinstance(sandbox, WithoutSandbox):
            continue
        if len(sandbox.services) > 1:
            raise TypeError(
                "without_sandbox with several services is a with block or a "
                "decorator, not a value for sandboxes. Pass sandbox_off(name) once "
                "for each sandbox to turn off."
            )
        warn_once(
            "deprecated-without-sandbox",
            f"without_sandbox({sandbox.name!r}) in sandboxes is deprecated; pass "
            f"sandbox_off({sandbox.name!r}) instead.",
        )


def combine_sandboxes(
    chosen: Sequence[Sandbox] | None, defaults: Sequence[Sandbox]
) -> list[Sandbox]:
    explicit = list(chosen or [])
    names = [sandbox.name for sandbox in explicit]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise ValueError(
            f"sandboxes has more than one sandbox named {', '.join(duplicates)}; "
            "each name answers one service."
        )
    return [
        *explicit,
        *(sandbox for sandbox in defaults if sandbox.name not in names),
    ]


def _session_in(ctx: dict[str, Any] | None) -> SandboxSession | None:
    session = (ctx or {}).get(SANDBOX_SESSION_KEY)
    return session if isinstance(session, SandboxSession) else None


def seeding_session() -> SandboxSession | None:
    return _session_in(_seed_context.get())


def current_session() -> SandboxSession | None:
    return _session_in(_replay_context.get()) or seeding_session()


_lost_context_lock = threading.Lock()
_lost_context_sessions: dict[int, SandboxSession] = {}


def lost_context_session() -> SandboxSession | None:
    running = running_replay_sandboxes()
    if running is None:
        return None
    replay, sandboxes, client = running
    with _lost_context_lock:
        session = _lost_context_sessions.get(replay)
        if session is None:
            started_at = _iso(datetime.datetime.now(datetime.timezone.utc))
            session = SandboxSession(
                sandboxes=[
                    sandbox for sandbox in sandboxes if not is_live_sandbox(sandbox)
                ],
                client=client,
                make_start_ctx=lambda sandbox: SandboxStartCtx(
                    name=sandbox.name,
                    original_trace_id=None,
                    trace_started_at=started_at,
                    attempt=0,
                    recorded_state=None,
                    load_recorded_spans=lambda _filter: [],
                ),
                trace_started_at=started_at,
            )
            _lost_context_sessions.clear()
            _lost_context_sessions[replay] = session
        return session


def seeding_with(integration: str) -> bool:
    session = seeding_session()
    return session is not None and any(
        sandbox.integration == integration and not is_sandbox_off(sandbox)
        for sandbox in session.sandboxes
    )


def _attach_to_replay_root(context: dict[str, Any]) -> None:
    from_client = sys.modules.get("bitfab.client")
    if from_client is not None:
        from_client._attach_to_trace_root(context)


def sandbox_active(name: str) -> bool:
    """Whether the sandbox named ``name`` answers this service's calls right now.

    True only inside a scenario run with that sandbox on, or
    inside a ``seed_trace`` call given that sandbox, so code that refuses to
    reach a service during its own simulations can let the call through to
    the sandbox instead. False in production and outside a scenario run. ``"postgres"``
    is true when the item has its own copy of your database to run against.
    """
    session = current_session()
    if session is not None and session.answers_now(name):
        return True
    if name != POSTGRES_SANDBOX_NAME:
        return False
    ctx = _replay_context.get()
    return bool(ctx and ctx.get("db_branch_lease"))


def sandbox_has_recording(name: str) -> bool:
    """Whether the sandbox named ``name`` has a recording to answer from in the current scenario run or ``seed_trace`` call.

    Ask it before you choose between the sandbox and a stand-in of your own.
    It is true when the original trace, or the trace its recording is linked
    to with ``recording_trace_id``, recorded calls the sandbox can serve. It
    is false when there are none, when the sandbox is off, and outside a
    scenario run or a seed. When the linked trace cannot be read or has no
    recording, it returns true and the scenario run fails with an error naming
    that trace, so a broken link is never mistaken for having no recording.

    Args:
        name: The sandbox's name. Only ``"Browserbase"`` for now.

    Raises:
        ValueError: For any other name.
    """
    if name not in SANDBOXES_WITH_RECORDING_CHECK:
        raise ValueError(
            f"sandbox_has_recording cannot check {name!r}. It takes "
            f"{', '.join(repr(n) for n in SANDBOXES_WITH_RECORDING_CHECK)}."
        )
    session = current_session()
    sandbox = session.find_named(name) if session is not None else None
    if not isinstance(sandbox, LiveSandbox) or sandbox.load_recording is None:
        return False
    try:
        return sandbox.load_recording()
    except Exception as error:
        fail_replay_item(error)
        return True


def sandbox_state(name: str) -> Any:
    """The live state of the sandbox named ``name`` in the current scenario run or ``seed_trace`` call.

    Starts the sandbox if no call has reached it yet. Read it to learn what
    the sandbox holds, such as which accounts a Gmail sandbox has mailboxes
    for. Returns ``None`` outside a scenario run or when that sandbox is off.
    """
    session = current_session()
    sandbox = session.find_named(name) if session is not None else None
    if session is None or sandbox is None:
        return None
    return session.state_of(sandbox, _attach_to_replay_root)


def fail_replay_item(error: BaseException) -> None:
    session = current_session()
    if session is not None:
        session.fail(error)


def sandbox_elapsed_ms() -> int:
    session = current_session()
    if session is None:
        return 0
    now, started_at = session.now(), parse_timestamp(session.trace_started_at)
    if now is None or started_at is None:
        return session.elapsed_ms()
    return int((now - started_at).total_seconds() * 1000)


def parse_timestamp(value: str | None) -> datetime.datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=datetime.timezone.utc)
    return parsed


def sandbox_now() -> datetime.datetime | None:
    """The time sandboxes use in the current scenario run.

    It starts at the moment the original trace started and moves forward as
    the scenario run goes, so a sandbox answers as if the run were happening
    again at its original time. Use it in a sandbox's ``handle`` to date what
    the call writes. Returns ``None`` outside a scenario run, or when the
    original start time is not known. The datetime sandbox changes where it
    starts. ``datetime.now()`` returns this time in your code only while that
    sandbox is on.
    """
    session = current_session()
    return None if session is None else session.now()


def replay_clock_at(recorded_ms: int | None) -> int | None:
    session = current_session()
    if session is None:
        return None
    recorded = (
        None
        if recorded_ms is None
        else datetime.datetime.fromtimestamp(
            recorded_ms / 1000, tz=datetime.timezone.utc
        )
    )
    now = session.clock_at(recorded)
    return None if now is None else int(now.timestamp() * 1000)
