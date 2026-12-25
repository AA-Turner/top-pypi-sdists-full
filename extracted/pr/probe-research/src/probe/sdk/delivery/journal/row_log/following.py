"""An op queued while rows logged before it are not in line yet: they are landed first, or the op says which rows it must
follow and waits for them (`waits.py`)."""

from __future__ import annotations

import sys
import time
import weakref
from collections.abc import Callable
from typing import Any, Protocol

from probe.foundation.durable.durable import SYNC_FULL, SYNC_NONE
from probe.foundation.os_backend.boot import get_boot_id
from probe.sdk.delivery.journal.row_log.landed import LandedMarks
from probe.sdk.delivery.journal.row_log.landing import queue_rows
from probe.sdk.delivery.journal.row_log.row_file import RowFile, UnreadableRows
from probe.sdk.delivery.journal.row_log.row_log import RowLog, find_row_log, has_unlanded_row
from probe.sdk.delivery.journal.row_log.row_ops import ROWS_KEY
from probe.sdk.delivery.journal.row_log.waits import AFTER_ROWS_KEY, SUFFIX, UNLISTED, RowWait

#: A close with less than this left of its limit lands no rows itself: its op waits for them.
_MIN_LAND_SECONDS = 0.5
#: How long an op that may wait gives another landing (this process's own thread, mostly) to end.
_LANDING_WAIT_SECONDS = 0.25


class Promoter(Protocol):
    """Whoever lands this process's rows (`promoter.RowPromoter`)."""

    journal: Any

    def get_position(self) -> tuple[str, int] | None: ...

    def request_landing(self) -> None: ...


#: This process's, each here from its first row on.
_PROMOTERS: "weakref.WeakSet[Promoter]" = weakref.WeakSet()


def add_promoter(promoter: Promoter) -> None:
    _PROMOTERS.add(promoter)


def list_promoters() -> list[Any]:
    while True:
        try:
            return list(_PROMOTERS)
        except RuntimeError:  # another thread made a client meanwhile
            continue


def place_behind_rows(
    journal: Any, op: dict, before_write: Callable[[], None] | None, *, is_bounded: bool,
) -> Callable[[], None] | None:
    """`row_log.follow_rows` once there is a row file. An op that may wait (not ``is_bounded``: a close, an upload) lands
    the rows before it here first; one on `log()`'s path never does (a landing syncs the disk)."""
    found = find_row_log(journal.dir)
    if found is None or ROWS_KEY in op or _is_step_record(op) or op.get("queue_filename"):
        return before_write  # the last: an upload that waited for its scan took its place, behind its rows, when queued
    log, queue = found
    if not is_bounded and _has_time_left():
        queue_rows(journal, lock_timeout=_LANDING_WAIT_SECONDS)

    def save_wait() -> None:
        for key in (AFTER_ROWS_KEY, "queue_filename"):
            op.pop(key, None)  # an append's second try takes its place afresh
        _save_wait(journal, op, log, queue, is_bounded=is_bounded)
        if before_write is not None:
            before_write()

    return save_wait


def _save_wait(journal: Any, op: dict, log: RowLog, queue: str, *, is_bounded: bool) -> None:
    """Under the append lock: with rows of ``queue`` still not in line, ``op`` takes its place now, says which rows go
    first, and its marker tells whoever lands them. The marker is on disk before the op is."""
    ahead = _find_rows_ahead(log, queue)
    if not ahead:
        return
    op["queue_filename"] = journal._op_filename(op["op_id"], sync=SYNC_NONE if is_bounded else SYNC_FULL)
    op[AFTER_ROWS_KEY] = ahead
    path = log.folder / f"{op['op_id']}{SUFFIX}"
    try:
        RowWait(path, queue, op["queue_filename"], ahead, time.monotonic_ns(), get_boot_id()).save(sync=SYNC_FULL)
    except OSError:
        if UNLISTED not in ahead:
            raise
        del op[AFTER_ROWS_KEY]  # the folder takes nothing either: no row known of is held against the op
        return
    if is_bounded:
        return
    for promoter in list_promoters():
        if promoter.journal.outbox_root == journal.outbox_root:
            promoter.request_landing()


def _is_step_record(op: dict) -> bool:
    """A step record and the metrics beside it have no order between them (`CONTRACT.md`, "Order within a run")."""
    return op.get("method") == "POST" and str(op.get("path") or "").endswith("/steps")


def _has_time_left() -> bool:
    """Whether this close may still spend a few fsyncs (`finish(flush_timeout=0)` may not)."""
    deadlines = sys.modules.get("probe.sdk.delivery.transport.deadlines")  # no request made here: no deadline either
    deadline = deadlines._request_deadline.get() if deadlines is not None else None
    return deadline is None or deadline - time.monotonic() >= _MIN_LAND_SECONDS


def _find_rows_ahead(log: RowLog, queue: str) -> dict[str, int]:
    """{file: how far the op must wait for it} of each file with rows of ``queue`` not in line yet. This process's own
    file up to its last row; another's says 0: which of its rows were logged before the op, their clocks tell."""
    positions = [promoter.get_position() for promoter in list_promoters() if promoter.journal.outbox_root == log.root]
    own = dict(position for position in positions if position is not None)
    marks = LandedMarks.load(log.folder)
    ahead: dict[str, int] = {}
    try:
        paths = log.list_files()
    except OSError:
        return own or {UNLISTED: 0}  # the disk does not say what is there: whatever was logged before the op
    for path in paths:
        try:
            with RowFile(path) as file:
                if file.header.queue == queue and not file.is_newer and has_unlanded_row(file, marks):
                    ahead[path.name] = own.get(path.name, 0)
        except (FileNotFoundError, UnreadableRows):
            continue  # landed and gone meanwhile, or nothing a landing can read
        except OSError:  # it may be read again soon, and its rows would land then
            ahead[path.name] = own.get(path.name, 0)
    return ahead
