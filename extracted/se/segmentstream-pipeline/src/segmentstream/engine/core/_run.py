"""The run state machine: an event-sourced fold over events.

A step is a function invocation, so there are no claims and no heartbeats: the service emits
``StepStarted`` when it invokes the step and ``StepSucceeded`` or ``StepFailed`` when the
invocation returns, including a function that hit its duration limit. An attempt that was
launched but ended before it recorded its start is reported with ``StepFailed`` while the step
is still ready: a lost attempt fails like any other. Retries are the engine's: a retryable
failure schedules the next attempt, which the run workflow sleeps towards and then marks
``StepReady`` through :meth:`Run.due`. A run whose coordinator gave up, or whose coordinator
workflow was cancelled, is abandoned: it fails at once with that reason, its running steps fail
and the others are cancelled.

A step is ready once every step it depends on succeeded, except over an edge that allows
failure (``s.AllowFailure``), which asks only that the upstream step ended in this run:
succeeded, failed for good, or left unable to start because a step it needs failed. A step
nothing can start any more stays pending, and the run ends failed, as before.

A run's state serializes to a snapshot (:meth:`Run.snapshot`) that, with the log's first event
and the events after it, folds to the same run as the whole log (:meth:`Run.resume`): the ledger
keeps one beside each log so that applying an event costs the same however long the log is.
"""

from __future__ import annotations

import json
import re
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import ClassVar

from segmentstream.engine.core._ids import AttemptId, RunId, StepId
from segmentstream.engine.core._plan import Plan, PlanError
from segmentstream.engine.core._retry import retry_jitter

DEADLINE_EXCEEDED_ERROR = "deadline exceeded"
_MAX_DATETIME = datetime.max.replace(tzinfo=UTC)
#: The shape of :meth:`Run.snapshot`; a snapshot of another version is folded from the log.
SNAPSHOT_VERSION = 1
#: The most characters of free text an event carries: a step failure's error and an abandoned
#: run's reason, which the run's state and its snapshot keep. Longer text is cut to it wherever
#: the event is made, by a report or read back from a log written before the bound, so the log's
#: events, the run's state and its snapshot are bounded by the one rule. The attempt's full
#: error ends its step log tail instead.
MAX_ERROR_CHARS = 2_000
#: The most characters of a check result's description; a longer one is cut to them.
MAX_CHECK_DESCRIPTION_CHARS = 8_000
#: The most bytes of a check result's metadata, as compact UTF-8 JSON of the kept entries.
MAX_CHECK_METADATA_BYTES = 16 * 1024
#: A check result's severities, as Dagster's ``AssetCheckSeverity`` names them.
CHECK_SEVERITIES = frozenset({"ERROR", "WARN"})
#: How many lists and mappings a check result's metadata value may nest; a deeper one is dropped.
MAX_CHECK_METADATA_DEPTH = 32


class StepState(Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"

    @property
    def in_flight(self) -> bool:
        return self in (StepState.READY, StepState.RUNNING, StepState.RETRYING)


class RunState(Enum):
    RUNNING = "running"
    CANCELLING = "cancelling"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def terminal(self) -> bool:
        return self in (RunState.SUCCEEDED, RunState.FAILED, RunState.CANCELLED)


@dataclass(frozen=True, slots=True)
class Output:
    """A table a successful step wrote."""

    name: str
    table: str
    rows: int | None = None


@dataclass(frozen=True, slots=True)
class CheckResult:
    """The answer a check step's ``s.CheckResult`` gave, as the engine keeps it.

    A check that ran answered, passed or not: its step succeeds with this result, which the run's
    log, the ledger and the reads carry. ``severity`` is ``ERROR`` or ``WARN``, None only for a
    check step that succeeded before the engine recorded results. ``metadata`` holds plain JSON
    values by name.

    A result is bounded wherever it is made, by a runner or read back from a log, and making one
    never raises, so a result never fails its step:

    - ``description`` keeps its first :data:`MAX_CHECK_DESCRIPTION_CHARS` characters, without
      the characters the ledger cannot store (NUL and lone surrogates); one that is not text is
      dropped.
    - ``metadata`` keeps its entries in name order (by code point) while the compact UTF-8 JSON
      of the kept ones, keys sorted, stays within :data:`MAX_CHECK_METADATA_BYTES` bytes, and
      drops the first entry that does not fit and every entry after it. A value that is not
      plain JSON (``NaN`` and the infinities, an object) is kept as its text, and a key that is
      not text as its text. An entry that cannot be kept at all is dropped: one whose key or
      value has no text (an integer too long to write, an object whose text raises), holds a
      character the ledger cannot store, or nests more than :data:`MAX_CHECK_METADATA_DEPTH`
      lists and mappings deep; so is a second entry whose key reads as an earlier one's.
    - A ``severity`` other than ``ERROR`` or ``WARN`` reads as none.

    ``truncated`` says that something was cut or dropped. Nothing is added to what the check
    wrote.
    """

    passed: bool
    severity: str | None = None
    description: str | None = None
    metadata: Mapping[str, object] = field(default_factory=dict, hash=False)
    truncated: bool = False

    def __post_init__(self) -> None:
        description, cut = _bounded_description(self.description)
        metadata, dropped = _bounded_metadata(self.metadata)
        severity = self.severity if isinstance(self.severity, str) else None
        object.__setattr__(self, "severity", severity if severity in CHECK_SEVERITIES else None)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "metadata", metadata)
        object.__setattr__(self, "truncated", self.truncated is True or cut or dropped)

    def to_dict(self) -> dict[str, object]:
        """The result as the run's log, the ledger and the reads write it."""
        return {
            "passed": self.passed,
            "severity": self.severity,
            "description": self.description,
            "metadata": dict(self.metadata),
            "truncated": self.truncated,
        }

    def to_lean_dict(self) -> dict[str, object]:
        """Whether the check passed and its severity, without its text: what lists carry."""
        return {"passed": self.passed, "severity": self.severity}

    @classmethod
    def from_dict(cls, value: object) -> CheckResult:
        """Reads :meth:`to_dict`'s output; raises ``ValueError`` if it is malformed."""
        if not isinstance(value, Mapping):
            raise ValueError("check must be an object")
        passed = value.get("passed")
        severity = value.get("severity")
        description = value.get("description")
        metadata = value.get("metadata", {})
        truncated = value.get("truncated", False)
        if (
            type(passed) is not bool
            or (severity is not None and severity not in CHECK_SEVERITIES)
            or (description is not None and not isinstance(description, str))
            or not isinstance(metadata, Mapping)
            or type(truncated) is not bool
        ):
            raise ValueError("malformed check result")
        return cls(passed, severity, description, metadata, truncated)


#: Characters the ledger's database cannot store in text: NUL, and lone surrogates, which UTF-8
#: cannot encode.
_UNSTORABLE = re.compile("[\x00\ud800-\udfff]")


def _bounded_description(value: object) -> tuple[str | None, bool]:
    """The description :class:`CheckResult` keeps, and whether anything of it was cut."""
    if value is None:
        return None, False
    if not isinstance(value, str):
        return None, True
    kept = _UNSTORABLE.sub("", str.__str__(value)[:MAX_CHECK_DESCRIPTION_CHARS])
    return kept, len(value) > MAX_CHECK_DESCRIPTION_CHARS or len(kept) < min(
        len(value), MAX_CHECK_DESCRIPTION_CHARS
    )


def _bounded_metadata(metadata: object) -> tuple[dict[str, object], bool]:
    """The entries :class:`CheckResult` keeps, as plain JSON, and whether any was dropped."""
    if not isinstance(metadata, Mapping):
        return {}, metadata is not None
    try:
        items = list(metadata.items())
    except Exception:  # noqa: BLE001 - a mapping that cannot be read keeps nothing
        return {}, True
    entries: dict[str, tuple[str, object]] = {}
    dropped = False
    for key, value in items:
        name = _entry_name(key)
        converted = None if name is None or name in entries else _entry_value(value)
        if name is None or converted is None:
            dropped = True
            continue
        entries[name] = converted
    kept: dict[str, object] = {}
    # The kept mapping's size: its braces, then each entry with the comma before it.
    size = 2
    for name in sorted(entries):
        text, plain = entries[name]
        entry = len(json.dumps(name, ensure_ascii=False).encode()) + 1 + len(text.encode())
        entry += 1 if kept else 0
        if size + entry > MAX_CHECK_METADATA_BYTES:
            return kept, True
        kept[name] = plain
        size += entry
    return kept, dropped


def _entry_name(key: object) -> str | None:
    """A metadata key as text the ledger can store, or None."""
    try:
        name = key if isinstance(key, str) else str(key)
    except Exception:  # noqa: BLE001 - a key without text is dropped
        return None
    return None if _UNSTORABLE.search(name) else str.__str__(name)


def _entry_value(value: object) -> tuple[str, object] | None:
    """A metadata value as compact JSON, keys sorted, with the plain value that JSON reads back
    as; a value that is not plain JSON as its text; None for one that cannot be kept."""
    try:
        text = json.dumps(
            value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False
        )
    except Exception:  # noqa: BLE001 - not plain JSON: kept as its text, if it has one
        try:
            text = json.dumps(str(value), ensure_ascii=False)
        except Exception:  # noqa: BLE001 - a value without text is dropped
            return None
    try:
        plain = json.loads(text)
    except Exception:  # noqa: BLE001 - JSON this process cannot read back
        return None
    return (text, plain) if _storable(plain) else None


def _storable(value: object) -> bool:
    """Whether a plain JSON value nests at most :data:`MAX_CHECK_METADATA_DEPTH` lists and
    mappings deep and holds only text the ledger can store; walked without recursion."""
    stack: list[tuple[object, int]] = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        if isinstance(item, str):
            if _UNSTORABLE.search(item):
                return False
        elif isinstance(item, list | dict):
            if depth >= MAX_CHECK_METADATA_DEPTH:
                return False
            if isinstance(item, dict):
                if any(_UNSTORABLE.search(key) for key in item):
                    return False
                stack.extend((child, depth + 1) for child in item.values())
            else:
                stack.extend((child, depth + 1) for child in item)
    return True


@dataclass(slots=True)
class StepStatus:
    """Per-step bookkeeping inside a run."""

    state: StepState = StepState.PENDING
    # The attempt the next start gets while READY, the one in progress while RUNNING. Bumped
    # when a retry is scheduled.
    attempt: int = 1
    # Failed attempts so far, compared against the step's retry policy.
    failures: int = 0
    started_at: datetime | None = None
    retry_at: datetime | None = None
    error: str | None = None
    outputs: tuple[Output, ...] = ()


def snapshot_seq(snapshot: object) -> int | None:
    """How many events a snapshot covers, or None when this version cannot resume from it.

    A run without a usable snapshot (recorded before snapshots, or written by another version)
    is folded from its whole log instead.
    """
    if not isinstance(snapshot, Mapping) or snapshot.get("version") != SNAPSHOT_VERSION:
        return None
    seq = snapshot.get("seq")
    return seq if type(seq) is int and seq >= 1 else None


def _status_to_dict(status: StepStatus) -> dict[str, object]:
    value: dict[str, object] = {"state": status.state.value}
    if status.attempt != 1:
        value["attempt"] = status.attempt
    if status.failures:
        value["failures"] = status.failures
    if status.started_at is not None:
        value["started_at"] = status.started_at.isoformat()
    if status.retry_at is not None:
        value["retry_at"] = status.retry_at.isoformat()
    if status.error is not None:
        value["error"] = status.error
    if status.outputs:
        value["outputs"] = [_output_to_dict(output) for output in status.outputs]
    return value


def _status_from_dict(value: object) -> StepStatus:
    if not isinstance(value, Mapping):
        raise ValueError("step state must be an object")
    attempt = value.get("attempt", 1)
    failures = value.get("failures", 0)
    error = value.get("error")
    outputs = value.get("outputs", [])
    if (
        type(attempt) is not int
        or attempt < 1
        or type(failures) is not int
        or failures < 0
        or (error is not None and not isinstance(error, str))
        or not isinstance(outputs, list)
    ):
        raise ValueError("malformed step state")
    started_at, retry_at = value.get("started_at"), value.get("retry_at")
    return StepStatus(
        StepState(value.get("state")),
        attempt,
        failures,
        None if started_at is None else _datetime(started_at),
        None if retry_at is None else _datetime(retry_at),
        error,
        tuple(_output_from_dict(output) for output in outputs),
    )


# ---- events -------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RunCreated:
    kind: ClassVar[str] = "run_created"
    plan: Plan


@dataclass(frozen=True, slots=True)
class StepReady:
    kind: ClassVar[str] = "step_ready"
    step: StepId


@dataclass(frozen=True, slots=True)
class StepStarted:
    kind: ClassVar[str] = "step_started"
    attempt: AttemptId
    at: datetime


@dataclass(frozen=True, slots=True)
class StepSucceeded:
    kind: ClassVar[str] = "step_succeeded"
    attempt: AttemptId
    outputs: tuple[Output, ...]
    at: datetime
    #: A check step's answer, passed or not: a check that ran succeeds. None for every other
    #: step, and in a log written before the engine recorded results, where a check step that
    #: succeeded had passed (one that did not pass failed its step then).
    check: CheckResult | None = None


@dataclass(frozen=True, slots=True)
class StepFailed:
    kind: ClassVar[str] = "step_failed"
    attempt: AttemptId
    #: At most :data:`MAX_ERROR_CHARS` characters; a longer error is cut to them.
    error: str
    retryable: bool
    at: datetime
    #: The attempt stopped because its run is being cancelled (between two legs of a step that
    #: outlasts one function), not because its work failed: the step ends cancelled, as a step
    #: the cancellation reached before it started, so a cancelled run ends cancelled. Only while
    #: the run is being cancelled; otherwise the failure is one that is not retried.
    cancelled: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "error", self.error[:MAX_ERROR_CHARS])


@dataclass(frozen=True, slots=True)
class StepRetryScheduled:
    """Follow-up of a retryable failure: ``attempt`` is the next one, ready at ``at``."""

    kind: ClassVar[str] = "step_retry_scheduled"
    attempt: AttemptId
    at: datetime


@dataclass(frozen=True, slots=True)
class StepGaveUp:
    """Follow-up of a final failure: ``attempt`` was the last one."""

    kind: ClassVar[str] = "step_gave_up"
    attempt: AttemptId
    at: datetime


@dataclass(frozen=True, slots=True)
class CancelRequested:
    """Someone asked the run to stop: nothing new starts; running steps finish."""

    kind: ClassVar[str] = "cancel_requested"
    at: datetime


@dataclass(frozen=True, slots=True)
class StepCancelled:
    """Follow-up of a cancellation for a step that had not started its current attempt."""

    kind: ClassVar[str] = "step_cancelled"
    step: StepId
    at: datetime


@dataclass(frozen=True, slots=True)
class RunAbandoned:
    """Nothing drives the run any more: it fails now, with ``reason``."""

    kind: ClassVar[str] = "run_abandoned"
    #: At most :data:`MAX_ERROR_CHARS` characters; a longer reason is cut to them.
    reason: str
    at: datetime

    def __post_init__(self) -> None:
        object.__setattr__(self, "reason", self.reason[:MAX_ERROR_CHARS])


@dataclass(frozen=True, slots=True)
class RunFinished:
    """Follow-up: the run reached a terminal state."""

    kind: ClassVar[str] = "run_finished"
    state: RunState
    at: datetime


type Event = (
    RunCreated
    | StepReady
    | StepStarted
    | StepSucceeded
    | StepFailed
    | StepRetryScheduled
    | StepGaveUp
    | CancelRequested
    | StepCancelled
    | RunAbandoned
    | RunFinished
)


def event_to_dict(event: Event) -> dict[str, object]:
    """Serializes an event for the ledger; :func:`event_from_dict` reads it back."""
    value: dict[str, object] = {"type": event.kind}
    match event:
        case RunCreated(plan):
            value["plan"] = plan.to_dict()
        case StepReady(step) | StepCancelled(step, _):
            value["step"] = step
        case RunFinished(state, _):
            value["state"] = state.value
        case RunAbandoned(reason, _):
            value["reason"] = reason
        case StepSucceeded(attempt, outputs, _, check):
            value["attempt"] = _attempt_to_dict(attempt)
            value["outputs"] = [_output_to_dict(output) for output in outputs]
            # Written only for a check step's answer, so every other success reads the same.
            value.update({} if check is None else {"check": check.to_dict()})
        case StepFailed(attempt, error, retryable, _, cancelled):
            value["attempt"] = _attempt_to_dict(attempt)
            value["error"] = error
            value["retryable"] = retryable
            # Written only when set, so every failure recorded before it reads the same.
            value.update({"cancelled": True} if cancelled else {})
        case StepStarted(attempt, _) | StepRetryScheduled(attempt, _) | StepGaveUp(attempt, _):
            value["attempt"] = _attempt_to_dict(attempt)
        case CancelRequested(_):
            pass
    at = getattr(event, "at", None)
    if at is not None:
        value["at"] = at.isoformat()
    return value


def event_from_dict(value: Mapping[str, object]) -> Event:
    """Reads a serialized event; raises ``ValueError`` if it is malformed."""
    kind = value.get("type")
    parser = _PARSERS.get(kind) if isinstance(kind, str) else None
    if parser is None:
        raise ValueError("Invalid event: unknown event type.")
    try:
        return parser(value)
    except (TypeError, ValueError, KeyError, AttributeError, PlanError) as error:
        raise ValueError(f"Invalid event: {error}") from error


def _step_failed(value: Mapping[str, object]) -> StepFailed:
    retryable = value.get("retryable")
    if type(retryable) is not bool:
        raise ValueError("retryable must be a boolean")
    cancelled = value.get("cancelled", False)
    if type(cancelled) is not bool:
        raise ValueError("cancelled must be a boolean")
    return StepFailed(
        _attempt(value), _string(value.get("error")), retryable, _at(value), cancelled
    )


def _step_succeeded(value: Mapping[str, object]) -> StepSucceeded:
    outputs = value.get("outputs", [])
    if not isinstance(outputs, list):
        raise ValueError("outputs must be a list")
    check = value.get("check")
    return StepSucceeded(
        _attempt(value),
        tuple(_output_from_dict(o) for o in outputs),
        _at(value),
        None if check is None else CheckResult.from_dict(check),
    )


def _run_created(value: Mapping[str, object]) -> RunCreated:
    plan = value.get("plan")
    if not isinstance(plan, Mapping):
        raise ValueError("plan must be an object")
    return RunCreated(Plan.from_dict(plan))


_PARSERS: dict[str, Callable[[Mapping[str, object]], Event]] = {
    RunCreated.kind: _run_created,
    StepReady.kind: lambda v: StepReady(_string(v.get("step"))),
    StepStarted.kind: lambda v: StepStarted(_attempt(v), _at(v)),
    StepSucceeded.kind: _step_succeeded,
    StepFailed.kind: _step_failed,
    StepRetryScheduled.kind: lambda v: StepRetryScheduled(_attempt(v), _at(v)),
    StepGaveUp.kind: lambda v: StepGaveUp(_attempt(v), _at(v)),
    CancelRequested.kind: lambda v: CancelRequested(_at(v)),
    StepCancelled.kind: lambda v: StepCancelled(_string(v.get("step")), _at(v)),
    RunAbandoned.kind: lambda v: RunAbandoned(_string(v.get("reason")), _at(v)),
    RunFinished.kind: lambda v: RunFinished(RunState(v.get("state")), _at(v)),
}


def _attempt_to_dict(attempt: AttemptId) -> dict[str, object]:
    return {"step": attempt.step, "attempt": attempt.attempt}


def _attempt(value: Mapping[str, object]) -> AttemptId:
    return _attempt_from_dict(value.get("attempt"))


def _at(value: Mapping[str, object]) -> datetime:
    return _datetime(value.get("at"))


def _attempt_from_dict(value: object) -> AttemptId:
    if not isinstance(value, Mapping):
        raise ValueError("attempt must be an object")
    number = value.get("attempt")
    if type(number) is not int:
        raise ValueError("attempt number must be an integer")
    return AttemptId(_string(value.get("step")), number)


def _output_to_dict(output: Output) -> dict[str, object]:
    return {"name": output.name, "table": output.table, "rows": output.rows}


def _output_from_dict(value: object) -> Output:
    if not isinstance(value, Mapping):
        raise ValueError("output must be an object")
    rows = value.get("rows")
    if rows is not None and type(rows) is not int:
        raise ValueError("rows must be an integer")
    return Output(_string(value.get("name")), _string(value.get("table")), rows)


def _datetime(value: object) -> datetime:
    parsed = datetime.fromisoformat(_string(value))
    if parsed.tzinfo is None:
        raise ValueError("timestamps must carry a timezone")
    return parsed


def _string(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("expected a string")
    return value


# ---- commands and rejections ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Rejection:
    """Why :meth:`Run.apply` refused an event; a refused event changes nothing."""

    reason: str
    detail: str
    attempt: AttemptId | None = None
    current: int | None = None

    @property
    def benign(self) -> bool:
        """A late or duplicate report of a superseded attempt: acknowledge and drop."""
        return self.reason == "stale_attempt"


@dataclass(frozen=True, slots=True)
class Emit:
    """Append this follow-up to the log and apply it next; applying it only advances ``seq``."""

    event: Event


@dataclass(frozen=True, slots=True)
class Notify:
    """The run finished in this state."""

    state: RunState


@dataclass(frozen=True, slots=True)
class Reject:
    """The event was refused and must not be persisted. Always the only command."""

    rejection: Rejection


type Command = Emit | Notify | Reject


@dataclass(frozen=True, slots=True)
class ReplayError(Exception):
    """Replay met an event that :meth:`Run.apply` refuses."""

    index: int
    rejection: Rejection

    def __str__(self) -> str:
        return f"event #{self.index} rejected: {self.rejection.detail}"


# ---- the run ------------------------------------------------------------------------------


@dataclass(eq=True)
class Run:
    """Event-sourced state of one run; build with :meth:`new` or :meth:`replay`.

    Pure: time enters only through event timestamps and the ``now`` of :meth:`due`.
    """

    id: RunId
    plan: Plan = field(default_factory=lambda: Plan((), ()))
    steps: dict[StepId, StepStatus] = field(default_factory=dict)
    state: RunState = RunState.RUNNING
    seq: int = 0
    #: Why the run was abandoned, when it was.
    error: str | None = None

    @classmethod
    def new(cls, run_id: RunId, plan: Plan) -> tuple[Run, list[Event]]:
        """Creates a run; returns it with the events to persist, already applied."""
        plan.check()
        run = cls(run_id)
        events: list[Event] = []
        queue: deque[Event] = deque([RunCreated(plan)])
        while queue:
            event = queue.popleft()
            for command in run.apply(event):
                if isinstance(command, Emit):
                    queue.append(command.event)
            events.append(event)
        return run, events

    @classmethod
    def replay(cls, run_id: RunId, events: Iterable[Event]) -> Run:
        """Folds a whole log (from seq 1) into a fresh run."""
        return cls(run_id)._fold(events)

    @classmethod
    def resume(
        cls,
        run_id: RunId,
        created: RunCreated,
        snapshot: Mapping[str, object],
        tail: Iterable[Event],
    ) -> Run:
        """The run ``snapshot`` describes, with the events after it folded in.

        ``created`` is the log's first event, which carries the plan the snapshot leaves out, and
        ``tail`` the events after the snapshot's ``seq``: the result equals :meth:`replay` of the
        whole log. Raises ``ValueError`` for a snapshot that does not describe a run of that plan,
        and :class:`ReplayError` as :meth:`replay` does.
        """
        plan = created.plan
        try:
            seq = snapshot["seq"]
            steps = snapshot["steps"]
            error = snapshot.get("error")
            if (
                snapshot.get("version") != SNAPSHOT_VERSION
                or type(seq) is not int
                or seq < 1
                or not isinstance(steps, Mapping)
                or (error is not None and not isinstance(error, str))
                or len(steps) != len(plan.steps)
            ):
                raise ValueError("malformed snapshot")
            run = cls(
                run_id,
                plan,
                {step.id: _status_from_dict(steps[step.id]) for step in plan.steps},
                RunState(snapshot["state"]),
                seq,
                error,
            )
        except (KeyError, TypeError, ValueError, AttributeError) as failure:
            raise ValueError(f"Invalid run snapshot: {failure}") from failure
        return run._fold(tail)

    def snapshot(self) -> dict[str, object]:
        """The run's state after its first ``seq`` events, as JSON; :meth:`resume` reads it.

        Everything a transition reads except the plan, which the log's first event carries.
        Deterministic: equal runs give equal snapshots, steps keyed by id and fields left out at
        their defaults.
        """
        return {
            "version": SNAPSHOT_VERSION,
            "seq": self.seq,
            "state": self.state.value,
            "error": self.error,
            "steps": {step_id: _status_to_dict(status) for step_id, status in self.steps.items()},
        }

    def _fold(self, events: Iterable[Event]) -> Run:
        """Applies logged events, follow-ups included, without emitting anything."""
        for event in events:
            rejection = self._transition(event)
            if rejection is not None:
                raise ReplayError(self.seq, rejection)
            self.seq += 1
        return self

    def step(self, step_id: StepId) -> StepStatus | None:
        return self.steps.get(step_id)

    def ready(self) -> list[StepId]:
        """Steps the service may start now, sorted; empty unless the run is running."""
        if self.seq == 0 or self.state != RunState.RUNNING:
            return []
        return [
            step_id for step_id, status in self.steps.items() if status.state == StepState.READY
        ]

    def next_wakeup(self) -> datetime | None:
        """The earliest retry due, which the run workflow sleeps towards."""
        if self.state.terminal:
            return None
        due = [
            status.retry_at
            for status in self.steps.values()
            if status.state == StepState.RETRYING and status.retry_at is not None
        ]
        return min(due) if due else None

    def due(self, now: datetime) -> list[Event]:
        """``StepReady`` for every retry due at ``now``, in step order; apply each."""
        if self.seq == 0 or self.state != RunState.RUNNING:
            return []
        return [
            StepReady(step_id)
            for step_id, status in self.steps.items()
            if status.state == StepState.RETRYING
            and status.retry_at is not None
            and status.retry_at <= now
        ]

    def apply(self, event: Event) -> list[Command]:
        """Applies one event. Total: never raises, whatever the event.

        On acceptance ``seq`` advances and the commands are ``Emit`` follow-ups, then ``Notify``
        if the run just finished. On refusal the state is untouched and the result is exactly
        ``[Reject(...)]``.
        """
        rejection = self._transition(event)
        if rejection is not None:
            return [Reject(rejection)]
        self.seq += 1
        return self._pending

    # ---- transitions ------------------------------------------------------------------------

    _pending: list[Command] = field(default_factory=list, compare=False, repr=False)

    def _transition(self, event: Event) -> Rejection | None:
        self._pending = []
        if self.seq == 0:
            if isinstance(event, RunCreated):
                return self._on_created(event.plan)
            return Rejection("not_created", "The run is not created yet.")
        match event:
            case RunCreated():
                return Rejection("already_created", "The run is already created.")
            case StepReady(step):
                return self._on_ready(step)
            case StepStarted(attempt, at):
                return self._on_started(attempt, at)
            case StepSucceeded(attempt, outputs, at):
                return self._on_succeeded(attempt, outputs, at)
            case StepFailed(attempt, error, retryable, at, cancelled):
                return self._on_failed(attempt, error, retryable, at, cancelled=cancelled)
            case CancelRequested(at):
                return self._on_cancel(at)
            case RunAbandoned(reason, at):
                return self._on_abandoned(reason, at)
        return self._on_follow_up(event)

    def _on_follow_up(self, event: Event) -> Rejection | None:
        """Follow-ups the run emitted itself: accepted when they describe the current state."""
        match event:
            case StepRetryScheduled(attempt, at):
                return self._expect_attempt(event, attempt, StepState.RETRYING, at)
            case StepGaveUp(attempt, _):
                return self._expect_attempt(event, attempt, StepState.FAILED)
            case StepCancelled(step, _):
                existing = self.steps.get(step)
                if existing is None:
                    return Rejection("unknown_step", f"Unknown step {step!r}.")
                if existing.state == StepState.CANCELLED:
                    return None
                return _invalid(event, f"step {step} is {existing.state.value}")
            case RunFinished(state, _):
                if self.state.terminal and self.state == state:
                    return None
                return _invalid(event, f"run is {self.state.value}, event says {state.value}")
        return Rejection("invalid_transition", "Unknown event.")

    def _expect_attempt(
        self, event: Event, attempt: AttemptId, state: StepState, retry_at: datetime | None = None
    ) -> Rejection | None:
        status, rejection = self._current(attempt)
        if rejection is not None:
            return rejection
        if status.state == state and (retry_at is None or status.retry_at == retry_at):
            return None
        return _invalid(event, f"step {attempt} is {status.state.value}")

    def _on_created(self, plan: Plan) -> Rejection | None:
        try:
            plan.check()
        except PlanError as error:
            return Rejection("invalid_plan", error.message)
        self.plan = plan
        self.steps = {step.id: StepStatus() for step in plan.steps}
        self.state = RunState.RUNNING
        for step in plan.steps:
            if not plan.upstream(step.id):
                self.steps[step.id].state = StepState.READY
                self._pending.append(Emit(StepReady(step.id)))
        return None

    def _on_ready(self, step: StepId) -> Rejection | None:
        status = self.steps.get(step)
        if status is None:
            return Rejection("unknown_step", f"Unknown step {step!r}.")
        if status.state == StepState.READY:
            return None
        if self.state != RunState.RUNNING:
            return _invalid(StepReady(step), f"run is {self.state.value}")
        if status.state == StepState.PENDING and self._startable(step, {}):
            status.state = StepState.READY
            return None
        if status.state == StepState.RETRYING:
            status.state = StepState.READY
            status.retry_at = None
            return None
        return _invalid(StepReady(step), f"step {step} is {status.state.value}")

    def _on_started(self, attempt: AttemptId, at: datetime) -> Rejection | None:
        status, rejection = self._current(attempt, StepState.READY)
        if rejection is not None:
            return rejection
        status.state = StepState.RUNNING
        status.started_at = at
        return None

    def _on_succeeded(
        self, attempt: AttemptId, outputs: tuple[Output, ...], at: datetime
    ) -> Rejection | None:
        status, rejection = self._current(attempt, StepState.RUNNING)
        if rejection is not None:
            return rejection
        status.state = StepState.SUCCEEDED
        status.outputs = tuple(outputs)
        status.started_at = None
        self._release(attempt.step, failed=False)
        self._finish_if_settled(at)
        return None

    def _on_failed(
        self,
        attempt: AttemptId,
        error: str,
        retryable: bool,
        at: datetime,
        *,
        cancelled: bool = False,
    ) -> Rejection | None:
        # From ready too: the attempt was launched and lost before it recorded its start.
        status, rejection = self._current(attempt, StepState.RUNNING, StepState.READY)
        if rejection is not None:
            return rejection
        step = self.plan.step(attempt.step)
        policy = step.retry if step is not None else None
        status.failures += 1
        status.error = error
        status.started_at = None
        if cancelled and self.state == RunState.CANCELLING:
            # Stopped by the cancellation: the step is cancelled, as one it reached first.
            status.state = StepState.CANCELLED
            status.retry_at = None
            self._pending.append(Emit(StepCancelled(attempt.step, at)))
            self._finish_if_settled(at)
            return None
        if (
            retryable
            and policy is not None
            and status.failures <= policy.max_retries
            and self.state == RunState.RUNNING
        ):
            delay = policy.delay(status.failures, retry_jitter(self.id, attempt))
            due = _add(at, delay)
            status.state = StepState.RETRYING
            status.retry_at = due
            status.attempt += 1
            self._pending.append(
                Emit(StepRetryScheduled(AttemptId(attempt.step, status.attempt), due))
            )
            return None
        status.state = StepState.FAILED
        self._pending.append(Emit(StepGaveUp(attempt, at)))
        if self.plan.tolerant:
            self._release(attempt.step, failed=True)
        self._finish_if_settled(at)
        return None

    def _on_cancel(self, at: datetime) -> Rejection | None:
        if self.state != RunState.RUNNING:
            return _invalid(CancelRequested(at), f"run is {self.state.value}")
        self.state = RunState.CANCELLING
        for step_id, status in self.steps.items():
            if status.state in (StepState.PENDING, StepState.READY, StepState.RETRYING):
                status.state = StepState.CANCELLED
                status.retry_at = None
                self._pending.append(Emit(StepCancelled(step_id, at)))
        self._finish_if_settled(at)
        return None

    def _on_abandoned(self, reason: str, at: datetime) -> Rejection | None:
        if self.state.terminal:
            return _invalid(RunAbandoned(reason, at), f"run is {self.state.value}")
        for step_id, status in self.steps.items():
            if status.state == StepState.RUNNING:
                status.state = StepState.FAILED
                status.error = reason
                status.started_at = None
                self._pending.append(Emit(StepGaveUp(AttemptId(step_id, status.attempt), at)))
            elif status.state in (StepState.PENDING, StepState.READY, StepState.RETRYING):
                status.state = StepState.CANCELLED
                status.retry_at = None
                self._pending.append(Emit(StepCancelled(step_id, at)))
        self.state = RunState.FAILED
        self.error = reason
        self._pending.append(Emit(RunFinished(self.state, at)))
        self._pending.append(Notify(self.state))
        return None

    def _finish_if_settled(self, at: datetime) -> None:
        if self.state.terminal or any(status.state.in_flight for status in self.steps.values()):
            return
        states = {status.state for status in self.steps.values()}
        if StepState.CANCELLED in states:
            self.state = RunState.CANCELLED
        elif states == {StepState.SUCCEEDED}:
            self.state = RunState.SUCCEEDED
        else:
            self.state = RunState.FAILED
        self._pending.append(Emit(RunFinished(self.state, at)))
        self._pending.append(Notify(self.state))

    def _release(self, ended: StepId, *, failed: bool) -> None:
        """Marks ready, in plan order, what may start now that ``ended`` ended.

        Its downstream steps; when it failed, also the downstream steps of every step its
        failure leaves unable to start, since a step that allows their failure waits only for
        them to end. A run that is not running starts nothing.
        """
        if self.state != RunState.RUNNING:
            return
        blocked: dict[StepId, bool] = {}
        queue = deque(self.plan.downstream(ended))
        seen: set[StepId] = set()
        while queue:
            step = queue.popleft()
            if step in seen or self.steps[step].state != StepState.PENDING:
                continue
            seen.add(step)
            if self._startable(step, blocked):
                self.steps[step].state = StepState.READY
                self._pending.append(Emit(StepReady(step)))
            elif failed and self._blocked(step, blocked):
                queue.extend(self.plan.downstream(step))

    def _startable(self, step: StepId, blocked: dict[StepId, bool]) -> bool:
        """Every upstream step succeeded, or ended where ``step`` allows its failure."""
        tolerated = self.plan.tolerated(step)
        return all(
            self.steps[upstream].state == StepState.SUCCEEDED
            or (upstream in tolerated and self._ended(upstream, blocked))
            for upstream in self.plan.upstream(step)
        )

    def _ended(self, step: StepId, blocked: dict[StepId, bool]) -> bool:
        """Done in this run: it succeeded, failed for good or was cancelled, or cannot start."""
        state = self.steps[step].state
        if state in (StepState.SUCCEEDED, StepState.FAILED, StepState.CANCELLED):
            return True
        return state == StepState.PENDING and self._blocked(step, blocked)

    def _blocked(self, step: StepId, blocked: dict[StepId, bool]) -> bool:
        """Whether pending ``step`` can no longer start in this run.

        It can not when an upstream step it needs to succeed (any but those whose failure it
        allows) failed or was cancelled, or is pending and blocked itself. ``blocked`` keeps
        the answers for the steps asked about while the run's state does not change; the walk
        up the plan uses a stack, not recursion, however long the chain.
        """
        stack = [step]
        while stack:
            current = stack[-1]
            if current in blocked:
                stack.pop()
                continue
            tolerated = self.plan.tolerated(current)
            needed = [
                upstream for upstream in self.plan.upstream(current) if upstream not in tolerated
            ]
            states = [self.steps[upstream].state for upstream in needed]
            if StepState.FAILED in states or StepState.CANCELLED in states:
                blocked[current] = True
                stack.pop()
                continue
            pending = [
                upstream
                for upstream, state in zip(needed, states, strict=True)
                if state == StepState.PENDING
            ]
            unknown = [upstream for upstream in pending if upstream not in blocked]
            if unknown:
                stack.extend(unknown)
                continue
            blocked[current] = any(blocked[upstream] for upstream in pending)
            stack.pop()
        return blocked[step]

    def _current(
        self, attempt: AttemptId, *allowed: StepState
    ) -> tuple[StepStatus, Rejection | None]:
        status = self.steps.get(attempt.step)
        if status is None:
            return StepStatus(), Rejection("unknown_step", f"Unknown step {attempt.step!r}.")
        if attempt.attempt < status.attempt:
            return status, Rejection(
                "stale_attempt",
                f"Stale attempt {attempt}, current is {status.attempt}.",
                attempt,
                status.attempt,
            )
        if attempt.attempt > status.attempt:
            return status, Rejection(
                "future_attempt",
                f"Future attempt {attempt}, current is {status.attempt}.",
                attempt,
                status.attempt,
            )
        if allowed and status.state not in allowed:
            return status, Rejection(
                "invalid_transition",
                f"Step {attempt} is {status.state.value}.",
                attempt,
                status.attempt,
            )
        return status, None


def _invalid(event: Event, detail: str) -> Rejection:
    return Rejection("invalid_transition", f"{event.kind} not allowed: {detail}.")


def _add(at: datetime, seconds: float) -> datetime:
    try:
        return at + timedelta(seconds=seconds)
    except (OverflowError, ValueError):
        return _MAX_DATETIME
