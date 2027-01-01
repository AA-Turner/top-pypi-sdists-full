"""PendingRowsMixin, Run's methods: log(commit=False): hold a step's values until it commits, and
flush held rows before anything that needs them."""

from __future__ import annotations
import json
import os
import threading
from typing import Any
import weakref

from ....foundation.safe_warn import safe_warn as _diagnostics
from ....generated.metric_vocabulary import is_hardware_kind
from ..context import context as unit_context
from .encode import PointGroup, validate_points

#: How long a held row waits for the thread that has it. A SIGTERM may have stopped that thread there for good, while
#: another one closes the run.
_ROWS_WAIT_SECONDS = 0.5

#: This process's runs.
_RUNS: "weakref.WeakSet[PendingRowsMixin]" = weakref.WeakSet()


def add_run_with_rows(run: "PendingRowsMixin") -> None:
    _RUNS.add(run)


def _free_rows_in_child() -> None:
    """A forked child (a data loader's worker) may get a lock that a thread it did not get had."""
    for run in list(_RUNS):
        if not run._pending_lock._is_owned():  # else the thread that forked has it, and goes on
            run._pending_lock = threading.RLock()
            run._is_row_in_hand = False


if hasattr(os, "register_at_fork"):  # POSIX only
    os.register_at_fork(after_in_child=_free_rows_in_child)


def _take_rows_lock(lock: Any, came: list[bool]) -> None:
    """Whether ``lock``, a run's `_pending_lock`, came within `_ROWS_WAIT_SECONDS`, in ``came``: one C call takes it and
    says so. The caller releases that same lock (a fork gives the run another) in a `finally` that calls nothing before
    it, so an exception a signal handler raises at any point (Ctrl-C) leaves it free."""
    came.extend(map(lock.acquire, (True,), (_ROWS_WAIT_SECONDS,)))


class _PendingRow:
    """One step's values held by ``Run.log(commit=False)`` (plan (f)).

    Last value per key wins. A numeric point's identity includes its
    dimensions and labels, as a series' does, so two ranks' ``loss`` stay two
    points; a key logged as a number and then as a string, a ``probe.Audio`` /
    ``probe.Image`` (or back) keeps only the latest. Media upload when the row
    is written, so a value that replaced one never leaves its file on the run.
    ``wall_clock`` is the latest contributing call's time. ``is_auto``: no call
    named its step, so it is only expected until the row is written."""

    __slots__ = ("step", "is_auto", "points", "other", "media", "wall_clock")

    def __init__(self, step: int | None, *, is_auto: bool = False) -> None:
        self.step, self.is_auto = step, is_auto
        self.points: dict[tuple[str, str, str], tuple] = {}
        self.other: dict[str, Any] = {}
        self.media: dict[str, Any] = {}
        self.wall_clock: str | None = None

    def merge(
        self,
        numeric: dict[str, float],
        other: dict[str, Any],
        dims: dict[str, Any],
        labs: dict[str, Any],
        timeline_event_id: str | None,
        agg: str | None,
        wall_clock: str,
        media: dict[str, Any] | None = None,
    ) -> None:
        for key in (*numeric, *other):
            self.media.pop(key, None)
        if media:
            for ident in [i for i in self.points if i[0] in media]:
                del self.points[ident]
            for key in media:
                self.other.pop(key, None)
            self.media.update(media)
        if other:
            for ident in [i for i in self.points if i[0] in other]:
                del self.points[ident]
            self.other.update(other)
        if numeric:
            shared = (dims, labs, timeline_event_id, agg)
            coords = json.dumps(dims, sort_keys=True, default=repr)
            labels = json.dumps(labs, sort_keys=True, default=repr)
            for key, value in numeric.items():
                self.other.pop(key, None)
                ident = (key, coords, labels)
                self.points.pop(ident, None)
                self.points[ident] = (key, value, shared)
        self.wall_clock = wall_clock

    def copy(self) -> "_PendingRow":
        row = _PendingRow(self.step, is_auto=self.is_auto)
        row.points, row.other, row.media = self.points.copy(), self.other.copy(), self.media.copy()
        row.wall_clock = self.wall_clock
        return row

    def group_points(self) -> list[PointGroup]:
        """The row's points in order: neighbours one call logged are one group, so no key repeats inside one."""
        groups: list[PointGroup] = []
        latest = None
        for key, value, shared in self.points.values():
            if shared is not latest:
                groups.append(PointGroup({}, *shared))
                latest = shared
            groups[-1].values[key] = value
        return groups


class PendingRowsMixin:
    """Part of Run: its methods run with `self` the Run; compose() folds them into Run."""

    def _log_pending(
        self,
        kind: str,
        step: Any,
        numeric: dict[str, float],
        other: dict[str, Any],
        dimensions: dict[str, Any] | None,
        labels: dict[str, Any] | None,
        timeline_event_id: str | None,
        agg: str | None,
        wall_clock: str | None,
        strict: bool | None,
        commit: bool | None,
        media: dict[str, Any] | None = None,
    ):
        """Plan (f)'s buffered path; the rules are in :meth:`log`'s docstring.
        ``media`` (``probe.Audio`` / ``probe.Image`` values) wait in the row and
        upload once it is written, at its step (``_write_held``).

        A pending row with an omitted step PEEKS the auto counter rather than
        drawing from it, so ``commit=False`` never advances the axis; the row
        claims its step when it is written. The network I/O runs outside the
        lock.

        A signal handler's ``log()`` runs on the thread it interrupted, maybe
        inside the locked block below (`_is_row_in_hand`): it is then written at
        once, as an ordinary write at a step of its own, and holds nothing. A
        held row is never edited, only replaced by a changed copy, so a
        handler's ``finish()`` finds it whole and sends it."""
        dims, labs = unit_context.merged(dimensions, labels)
        stamp = wall_clock if wall_clock is not None else _log_stamp()
        if commit is False:
            # Validate NOW (#2025 review): a bad point surfacing at the next,
            # innocent call would lose both that call and this row.
            if numeric:
                validate_points(PointGroup(numeric, dims, labs, timeline_event_id, agg), kind=kind, wall_clock=stamp)
            if self._closed_status is not None and not self._commit_after_finish_warned:
                self._commit_after_finish_warned = True
                _diagnostics.warn(
                    "probe.log(commit=False) after finish(): this row is held until the "
                    "next log() call on this run, and finish() will not send it.",
                    stacklevel=3,
                )
        values = (numeric, other, dims, labs, timeline_event_id, agg, stamp, media)
        is_auto = step is _UNSET
        flush: _PendingRow | None = None
        row: _PendingRow | None = None
        lock, came = self._pending_lock, []
        try:
            _take_rows_lock(lock, came)
            if not came[0] or self._is_row_in_hand:  # by another thread, or the log() this call interrupted (docstring)
                target = self._peek_step(kind) if is_auto else (None if step is None else int(step))
                commit = None
            else:
                try:
                    self._is_row_in_hand = True
                    held = self._get_pending_row(kind)
                    if is_auto:
                        target = held.step if held is not None else self._peek_step(kind)
                    else:
                        target = None if step is None else int(step)
                    if held is not None and held.step != target:
                        flush, held = self._take_pending_row(kind), None
                    if commit is False:
                        if numeric or other or media:
                            self._hold(kind, held, values, _PendingRow(target, is_auto=is_auto))
                    elif held is not None:
                        row = self._take_pending_row(kind)
                        if row is not None:  # else a handler's finish() just sent it, and this call's values go alone
                            row.merge(*values)
                            row.is_auto = row.is_auto and is_auto
                finally:
                    self._is_row_in_hand = False
        finally:
            if came and came[0]:
                lock.release()
        if flush is not None:
            self._flush_row(kind, flush)
        if commit is False:
            return None
        if row is None:
            # Nothing was pending at this call's step (a row at another step was
            # just flushed): this call is an ordinary write.
            if not numeric and not other and not media:
                return None
            row = _PendingRow(target, is_auto=is_auto)
            row.merge(*values)
        self._claim_step(kind, row)
        return self._write_held(kind, row, strict, stacklevel=5)

    def _get_pending_row(self, kind: str) -> "_PendingRow | None":
        """The row held for ``kind``, left where it is."""
        try:
            return self._pending_rows[kind][0]
        except (KeyError, IndexError):  # none, or being taken
            return None

    def _take_pending_row(self, kind: str) -> "_PendingRow | None":
        """The row held for ``kind``, now this caller's alone."""
        try:
            return self._pending_rows.pop(kind).pop()
        except (KeyError, IndexError):
            return None

    def _hold(self, kind: str, held: "_PendingRow | None", values: tuple, fresh: "_PendingRow") -> None:
        """Hold ``values`` on top of ``held``, or on ``fresh`` when no row is held at their step."""
        fresh.merge(*values)
        if held is not None:
            row = held.copy()
            row.merge(*values)
            row.is_auto = row.is_auto and fresh.is_auto
            try:
                self._pending_rows[kind][0] = row
                return
            except (KeyError, IndexError):  # a handler's finish() sent the held row meanwhile
                pass
        self._pending_rows[kind] = [fresh]

    def _claim_step(self, kind: str, row: "_PendingRow") -> None:
        """Move the counter past ``row``'s step as it is written, and tell plan
        2.4's resume guard, exactly as the ordinary path in :meth:`log` does. A
        row whose step no call named takes the next one when a signal handler's
        ``log()`` drew the expected one meanwhile."""
        if row.step is None:
            return
        if row.is_auto:
            expected = row.step
            row.step = self._get_step_mark(kind).take_next(lambda next_step: max(next_step, expected) + 1) - 1
        else:
            self._note_step(kind, row.step)
        if self._resume_drops and not is_hardware_kind(kind):
            self._note_resumed(row.step)

    def _write_held(self, kind: str, row: "_PendingRow", is_strict: bool | None, *, stacklevel: int):
        """A held row's metrics (none for a row of media alone), then its media at its step."""
        try:
            if not row.points and not row.other:
                return None
            return self._write_row(
                kind, row.step, row.group_points(), row.other, row.wall_clock, is_strict, stacklevel=stacklevel
            )
        finally:
            if row.media:
                send_media(self, row.media, row.step)

    def _flush_row(self, kind: str, row: "_PendingRow") -> None:
        """Write a pending row fail-open, and never raise: this runs inside a
        later ``log()`` or inside ``finish()``, and a row the caller already let
        go of must not fail either. ``strict=False`` journals it on a transport
        failure (even on a ``fail_open=False`` client) so the close barrier
        delivers it."""
        try:
            self._claim_step(kind, row)
            # 6 frames: _write_row <- _write_held <- here <- _log_pending/_flush_pending_rows
            # <- log/finish <- the caller's line.
            self._write_held(kind, row, False, stacklevel=6)
        except Exception as exc:  # noqa: BLE001 -- see docstring
            _diagnostics.warn(
                f"probe.log: could not write the commit=False row for step {row.step} "
                f"({type(exc).__name__}: {_diagnostics.describe(exc)}); it was dropped.",
                stacklevel=4,
            )

    def _flush_pending_rows(self) -> None:
        """Write every row ``log(commit=False)`` still holds. Called first thing
        in ``finish()``, which every close funnels through (``__exit__``, the
        exit hook). Never raises. Each row is taken in one C call: a signal
        handler's ``finish()`` may come in the middle of a ``log()``, or of this."""
        for kind in list(self._pending_rows):
            lock, came = self._pending_lock, []
            try:
                _take_rows_lock(lock, came)
                row = self._take_pending_row(kind)  # whether the lock came or not: `log()` allows for it
            finally:
                if came and came[0]:
                    lock.release()
            if row is not None:
                self._flush_row(kind, row)


from probe.sdk.run.handle import _UNSET  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.media.media import send_media  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.run.metrics.values import _log_stamp  # noqa: E402 -- pieces need each other; the front door loads this one first
