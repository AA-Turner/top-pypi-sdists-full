"""TimelineMixin, Run's methods: timeline_events and step records: TimelineEventHandle, event ids, event upserts and the
flush an event citation needs."""

from __future__ import annotations

import contextvars
import os
from typing import TYPE_CHECKING, Any
from uuid import NAMESPACE_URL as NAMESPACE_URL
from uuid import UUID, uuid4, uuid5

from ....foundation.safe_warn import safe_warn as _diagnostics
from ....foundation.signal_safe import keep_handlers_out
from ..context import context as unit_context
from ...guard import guard_methods, mark_forwarder
from ...values.unstorable import to_step_index
from ....models import (
    TimelineEventBatch,
    TimelineEventCreate)
from probe.sdk.run.handle import _UNSET
from probe.sdk.routes import WriteOp, path_for

if TYPE_CHECKING:  # Run only in annotations: importing it here would loop back into run.py
    from ..run import Run

#: The event currently entered via ``with run.timeline_event(...)``, or None. A contextvar
#: rather than an attribute on Run: concurrent rollouts in threads or asyncio
#: tasks each get their own view, so they never adopt each other as parents. This
#: is event NESTING, distinct from unit_context's coords/labels contextvar.
_current_timeline_event: contextvars.ContextVar["TimelineEventHandle | None"] = contextvars.ContextVar(
    "probe_current_timeline_event", default=None
)


#: Namespace for :func:`_timeline_event_id_for`. Frozen: changing it re-points every
#: external-keyed event at a new id, which is a data migration, not a refactor.
_EVENT_NS = UUID("96eb00e6-9a22-5af3-9875-96d0c6906cc7")


def _timeline_event_id_for(run_id: str, event_type: str, external_key: str | None) -> str:
    """This event's id: derived from its identity when it has one, else random.

    An event is upserted ``ON CONFLICT (id)``, but the server ALSO holds a partial
    unique index on ``(run_id, event_type, external_key)`` -- so identity is stated
    twice, and a client that minted a fresh uuid per call made the two disagree.
    `probe timeline add --external-key k` twice was the observable form: the second
    call sent a NEW id carrying an external_key the first had already taken, and
    the write that reads as an upsert failed the uniqueness constraint instead
    (dead-lettered on the async path, where nobody was watching).

    Deriving the id from the natural key makes repeat calls address the SAME row,
    which is what "upsert one event" has always claimed. Costs no request and
    holds offline -- it has to, because the async path has no server to ask.

    An `external_key` is what a caller passes when the event has an identity in
    somebody else's system; without one there is no natural key to derive from
    and a random id is right. `event_type` is lowercased to match the server,
    which stores ``event_type.strip().lower()`` -- deriving from the raw casing
    would give ``LLM`` and ``llm`` two ids for one row.

    Events written before this (random id + external_key) are NOT addressed by the
    derived id, so a re-push against one still conflicts. It now fails naming the
    incumbent: the backend resolves `existing_id` on this constraint too.
    """
    if not external_key:
        return str(uuid4())
    return str(uuid5(_EVENT_NS, f"{run_id}\0{event_type.strip().lower()}\0{external_key}"))


class TimelineEventHandle(str):
    """An event id that is also a context manager.

    Subclasses ``str`` because a event's handle IS its id: existing callers do
    ``timeline_event_id = run.timeline_event(...)`` and pass that string onward, so scope behaviour
    has to arrive without changing what :meth:`Run.timeline_event` returns.

        with run.timeline_event("rollout", name="rollout-0") as event:
            event.attributes["reward"] = reward

    Leaving the block upserts the same event id with ``ended_at``, a terminal
    status, and whatever accumulated in ``attributes``. An exception sets status
    ``failed`` and records its type and message.

    That last part is the reason this exists. An event opened with the two-call
    form and abandoned by a raise stays ``running`` forever: runs have a
    heartbeat and a server-side reaper, timeline_events have neither, so nothing ever
    corrects it. The block closes the event on both paths.
    """

    def __new__(
        cls,
        timeline_event_id: str,
        *,
        run: "Run",
        event_type: str,
        fields: dict[str, Any],
        attributes: dict[str, Any],
        failure_values: dict[str, Any] | None = None,
    ) -> "TimelineEventHandle":
        # str is variable-length, so no __slots__ here — these live in __dict__.
        self = super().__new__(cls, timeline_event_id)
        self._run = run
        self._event_type = event_type
        self._fields = fields
        self.attributes = attributes
        self._failure_values = dict(
            failure_values if failure_values is not None else fields.get("coords") or {}
        )
        self._token: contextvars.Token | None = None
        return self

    # An event id used to be a plain ``str``, and plain strings survive being
    # copied, pickled, and shipped across a process boundary — which distributed
    # training does routinely (Ray, multiprocessing, a checkpoint state dict).
    # Reconstructing goes through ``__new__``, which needs a live Run and a
    # thread lock, so without these a copy raises. Degrade to the plain id: the
    # scope behaviour is meaningless in another process anyway.
    def __reduce__(self):
        return (str, (str(self),))

    def __copy__(self) -> str:
        return str(self)

    def __deepcopy__(self, memo: dict) -> str:
        return str(self)

    def __enter__(self) -> "TimelineEventHandle":
        # No write here: `event()` already upserted the row as `running`, so the
        # event is visible for the whole time the body runs rather than appearing
        # only once it closes.
        self._token = _current_timeline_event.set(self)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            if exc is not None:
                from ..context.failure import identifiers, remember

                remember(
                    exc,
                    self._run.id,
                    {
                        **self._failure_values,
                        **identifiers(self.attributes),
                        "phase": self._fields.get("name") or self._event_type,
                        "step": self._fields.get("step_index"),
                    },
                )
        except BaseException:  # noqa: BLE001 -- capture cannot replace the body error
            pass
        if self._token is not None:
            _current_timeline_event.reset(self._token)
            self._token = None
        if exc_type is not None:
            # setdefault: an explicit attribute the body already set about the
            # failure is better information than the exception repr.
            self.attributes.setdefault("error.type", exc_type.__name__)
            # str() on the caller's LIVE exception, during unwinding. Framework
            # exceptions in ML code format lazily -- a released CUDA context, a
            # closed file, a tensor repr -- so this can raise and destroy the
            # very exception it is trying to record.
            message = _diagnostics.describe(exc) if exc is not None else ""
            try:
                message = str(exc) if exc is not None else ""
            except BaseException:  # noqa: BLE001 -- keep the describe() fallback
                pass
            if message:
                self.attributes.setdefault("error.message", message)
        # `_fields` carries the RESOLVED parent, start time and coords, so this
        # upsert re-sends them verbatim instead of re-deriving them from a
        # contextvar that has already been reset (which would re-parent to the
        # grandparent). Re-sending an identical coords map is accepted — the
        # server's set-once rule 409s only on a DIFFERENT one.
        #
        # `attributes` is re-sent, not the copy event() sanitised — the body has
        # been assigning into it, so anything it added is unvetted. event() runs
        # it through _json_safe again on the way.
        # BaseException, and swallowed when the body already failed. This close
        # runs DURING unwinding, so anything it raises displaces the body's
        # exception -- the failure mode that killed a live campaign's workers,
        # and `with run.timeline_event(...)` is the SDK's advertised rollout API, so this
        # is its most-travelled unguarded path. `_run.event` can raise from at
        # least four places: attribute sanitising, coordinate merging, a strict
        # write, and the journal's own OSError. A stale event row is strictly
        # better than a lost traceback.
        #
        # With no body exception the raise still propagates: there is nothing to
        # protect, and a caller closing a event deserves to hear it failed.
        #
        # Detached from the ambient unit: `_fields["coords"]` is already merged and fitted, and merging it over the
        # unit again would fold a 9-coord unit a second time into a different `_more` (a 409, the close lost). Fitting
        # a fitted map alone gives it back (O3).
        try:
            with unit_context.detached():
                self._run.timeline_event(
                    self._event_type,
                    id=str(self),
                    status="failed" if exc_type is not None else "completed",
                    ended_at=_now(),
                    attributes=self.attributes,
                    **self._fields,
                )
        except BaseException as close_error:  # noqa: BLE001
            if exc_type is None:
                raise
            _diagnostics.warn(
                f"event {self!s} did not close cleanly "
                f"({_diagnostics.describe(close_error)}); re-raising the "
                "original error from the with-block instead."
            )
        # Returns None, so the exception keeps propagating. The event records that
        # it failed; it does not swallow the failure.


#: How long `Run._flush_for_event` waits for the drain lock before it lets the upload go on (its presign retries).
def _return_event(event: TimelineEventHandle, *_args: Any) -> TimelineEventHandle:
    return event


# Entering or closing a event never stops the block for a Probe reason; the block's own error always passes.
guard_methods(TimelineEventHandle, prefix="timeline_event", fallbacks={"__enter__": _return_event}, run_of=lambda event, *_a: event._run)

EVENT_FLUSH_SECONDS = 10.0


#: The `/steps` record's fields `step` passes on from ``**kw`` (the server's `StepCreate`; its writer fence is stamped).
STEP_FIELDS = frozenset({"attributes", "summary_metrics", "summary"})


class TimelineMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    # -- trajectory (timeline events) -------------------------------------------------
    def timeline_event(
        self,
        event_type: str,
        *,
        id: str | None = None,
        parent_event_id: str | None = _UNSET,
        name: str | None = None,
        step: int | None = None,
        step_index: int | None = None,
        external_key: str | None = None,
        provider: str | None = None,
        status: str = "running",
        started_at: str | None = _UNSET,
        ended_at: str | None = None,
        attributes: dict | None = None,
        summary: dict | None = None,
        coords: dict[str, Any] | None = None,
        strict: bool | None = None,
        blocking: bool = True,
    ) -> "TimelineEventHandle":
        """Upsert one event (client-generated UUID). Returns the event id. ``step`` is ``step_index``, which wins.

        ``coords`` is the event's below-run coordinate — the same bounded map
        metric points carry in ``dimensions`` — merged over the ambient
        :meth:`unit` context (call site wins per key). Sent as the dedicated
        ``coords`` field, never folded into ``attributes``: the server
        canonicalizes + hashes it (and mirrors it for display) itself. An event's
        coordinate is set-once server-side — a re-push may add one, an empty map
        keeps the existing coordinate, and a different one is a 409."""
        step_index = to_step_index(step, step_index)
        self._progress.bump()  # 2.8: a event (a step, a rollout, a trial) is work done
        timeline_event_id = id or _timeline_event_id_for(self.id, event_type, external_key)
        UUID(timeline_event_id)  # validate shape early
        if parent_event_id is _UNSET:
            enclosing = _current_timeline_event.get()
            # Only adopt a parent from the SAME run. `with runA.timeline_event(...):` around
            # a `runB.timeline_event(...)` would otherwise write runB a parent_event_id that
            # does not exist in runB — timeline events are per-run, and a dangling FK is a
            # worse record than no parent.
            parent_event_id = (
                str(enclosing) if enclosing is not None and enclosing._run.id == self.id else None
            )
        if started_at is _UNSET:
            # Only when CREATING. An explicit `id=` means this is an upsert of an
            # existing event — the documented two-call close does exactly that —
            # and stamping now() there would rewrite the start time to the close
            # time and collapse the event's duration to zero.
            started_at = _now() if id is None else None
        # Through _json_safe for the same reason log() is: `attributes` is JSONB,
        # so an unserialisable value blows up in model_dump() BEFORE the strict/
        # spool boundary — inside the training loop. Worse in the `with` form,
        # where the raise happens during unwinding and displaces the body's own
        # exception as the visible failure.
        attrs = {key: _json_safe(key, value) for key, value in (attributes or {}).items()}
        resolved_coords = unit_context.merged_coords(coords)
        event = TimelineEventCreate(
            id=timeline_event_id,
            event_type=event_type,
            parent_event_id=parent_event_id,
            name=name,
            step_index=step_index,
            external_key=external_key,
            provider=provider,
            status=status,
            started_at=started_at,
            ended_at=ended_at,
            attributes=attrs,
            # `summary_metrics` IS THE GENERATED FIELD'S NAME, and passing the
            # old `summary=` here stopped landing the moment the models were
            # regenerated after the rename: the kwarg went nowhere, the field
            # stayed None, and -- because this body serializes WITHOUT
            # exclude_none -- every event shipped `summary_metrics: null` into a
            # server field that is a plain `dict`. 56 timeline events rejected, and the
            # run then refused to close on its own outbox.
            summary_metrics=summary or {},
            # Always a dict, never None: the event body serializes without
            # exclude_none, and the server's coords field is non-nullable with
            # {} meaning "no coordinate stated" (keeps any existing one).
            coords=resolved_coords,
        )
        body = TimelineEventBatch(timeline_events=[event]).model_dump(mode="json")
        # BOTH NAMES ON THE WIRE, for the reason `_summary_wire` gives for a
        # run: the generated model can only carry one, and a server older than
        # the rename reads only `summary`.
        for wire_event in body["timeline_events"]:
            wire_event.update(_summary_wire(wire_event.get("summary_metrics") or {}))
        self._client.write(
            "POST",
            path_for(WriteOp.TIMELINE_EVENTS, self.id),
            self._stamp_writer(body),
            strict=strict,
            blocking=blocking,
        )
        return TimelineEventHandle(
            timeline_event_id,
            run=self,
            event_type=event_type,
            fields={
                "parent_event_id": parent_event_id,
                "name": name,
                "step_index": step_index,
                "external_key": external_key,
                "provider": provider,
                "started_at": started_at,
                # A Python kwarg replayed into `Run.timeline_event()`, NOT a wire body --
                # the wire names belong only where a body is posted.
                "summary": summary,
                # The RESOLVED coordinate, so the close re-sends the same map the
                # open did. Identical coords are accepted; the server's set-once
                # rule 409s only on a different one.
                "coords": resolved_coords,
                "strict": strict,
            },
            attributes=attrs,
            failure_values=unit_context.failure_values(self.id, coords),
        )

    @mark_forwarder(STEP_FIELDS)
    def step(self, step_index: int, *, name: str | None = None, strict: bool | None = None, **kw):
        """Upsert the step record. The per-step home for anything that is not a
        number, which is what :meth:`log` routes non-numeric values into.

        ``strict`` is forwarded so this obeys fail-open like every other write —
        it used to swallow the argument and always take the client default.

        Below a resumed run's resume point it is dropped like :meth:`log`
        (plan 2.4): `/steps` is last-write-wins, so a re-logged record would
        silently replace the first execution's."""
        return self._send_step_record(step_index, name, kw, strict, is_whole=True)

    def _send_step_record(
        self, step_index: int, name: str | None, kw: dict[str, Any], is_strict: bool | None, *, is_whole: bool = False
    ) -> Any:
        """``is_whole``: what it carries replaces what this handle remembers of the record (:meth:`step`)."""
        if (
            self._resume_from_step is not None
            and step_index is not None
            and step_index <= self._resume_from_step
        ):
            return self._drop_below_resume(step_index, strict=is_strict)
        if os.getpid() != self._opened_pid:
            self._note_forked_writer()
        self._progress.bump()  # 2.8: a step record is progress too
        body = {"step_index": step_index, "name": name, **kw}
        if is_whole:
            # Plan (f): the server replaces the record whole, so remember what was
            # sent; a later log() at this step keeps this name and these keys.
            self._step_records.replace(step_index, name, kw.get("attributes"))
        return self._client.write(
            "POST", path_for(WriteOp.STEPS, self.id), self._stamp_writer(body), strict=is_strict
        )

    def _flush_for_event(self, timeline_event_id: str | None) -> None:
        """Deliver THIS RUN's queued timeline_events before a direct post citing ``timeline_event_id``.

        Scoped with ``run_ref``, not ``client.flush()``. flush() is a
        machine-wide drain -- every run's ops, unbounded, behind the exclusive
        drain flock -- and this sits on a hot path: harbor calls
        ``log_artifact(path=..., timeline_event_id=...)`` once per file per trial, so a
        neighbour's queued backlog would be dragged through an artifact upload.
        That is the hazard `probe run end` already refuses for the same reason
        ("finish() would foreground-drain the whole machine-wide journal").

        Gated on a queued EVENT specifically, and only the run's event ops are
        sent (``only_ops``): a pending metric point says nothing about whether
        the event this artifact cites has landed, and an upload or sample batch
        queued behind the event must not spend this upload's time. A best-effort
        event (`blocking=False`, e.g. a rollout's `environment` event) counts too:
        `_queued_ops` leaves those out because they must not hold the run's
        close, and skipping them here let the presign beat the event (422
        "timeline_event_id not found for this run"; 25 of 72 rollout files on a verl run,
        11-13). The drain lock is waited for at most `EVENT_FLUSH_SECONDS`.

        One pass, best-effort: it can return with the event still queued
        (another drain is sending this run's lane, the lane is backed off, the
        lock stayed busy, the drain failed). The presign then retries its 422
        (`uploads.EVENT_PRESIGN_RETRY_DELAYS`, flushing again each time) before
        its fail-open path records a reference.
        """
        if not timeline_event_id or not self._client.async_writes:
            return
        queued = self._get_queued_event_ops()
        if not queued:
            return
        from ...delivery.outbox.drain.drain import drain

        try:
            keep_handlers_out(drain)(
                self._client.journal,
                run_ref=self.id,
                only_ops=queued,
                lock_timeout=EVENT_FLUSH_SECONDS,
                client_factory=self._client._outbox_client_factory(),
            )
        except Exception:  # noqa: BLE001 -- drain records last_error itself
            pass

    def _get_queued_event_ops(self) -> frozenset[str]:
        """The op ids of this run's queued event writes, blocking or best-effort."""
        return frozenset(
            op["op_id"]
            for _, op in self._client.journal.pending()
            if op.get("run_ref") == self.id and op.get("path", "").endswith("/timeline/events") and op.get("op_id")
        )
from probe.sdk.run.metrics.values import _json_safe, _now  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.summary import _summary_wire  # noqa: E402 -- pieces need each other; the front door loads this one first
