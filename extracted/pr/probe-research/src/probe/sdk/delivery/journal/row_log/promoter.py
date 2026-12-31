"""RowPromoter: a client's own thread that puts the rows of its `log()` calls in line, about every 0.25 s, and everything
else `log()` once did per call: whether rows may be written at all, the outbox's room, the uninstall look, the run's lease
and waking the drainer. `log()` itself only appends (`write`)."""

from __future__ import annotations

import atexit
import logging
import os
import sys
import threading
import weakref
from typing import Any

from probe.foundation.durable import removal
from probe.foundation.safe_warn import safe_warn as _diagnostics
from probe.foundation.signal_safe import SignalSafeEvent, run_uninterrupted
from probe.generated.units import BYTES_PER_MIB
from probe.sdk.delivery.journal.flusher import get_backlog, get_journal_flusher, get_lock_wait_seconds
from probe.sdk.delivery.journal.row_log.following import add_promoter, list_promoters
from probe.sdk.delivery.journal.row_log.landed import LandedMarks
from probe.sdk.delivery.journal.row_log.landing import LandReport, RowLander
from probe.sdk.delivery.journal.row_log.row_log import find_row_log
from probe.sdk.delivery.journal.row_log.writer import RowWriter
from probe.sdk.delivery.outbox.drainer import DrainerKind

LAND_EVERY_SECONDS = 0.25
#: Rows with this many points land at once: what one op put in line holds (`landing.MAX_POINTS`).
LAND_AT_POINTS = 5_000
#: A file past this many bytes is given up for a new one: nothing is cut from the front of a file.
MAX_FILE_BYTES = 64 * BYTES_PER_MIB
#: After a landing that failed (a full disk), the next waits this long, doubling to the last.
_RETRY_SECONDS = (0.25, 5.0)
#: How many passes after a `log()` that found no file look whether the outbox's worker reads rows by now.
_OPEN_TRIES = 40
#: An idle thread looks this often whether its client was dropped without a close.
_IDLE_LOOK_SECONDS = 5.0
_log = logging.getLogger("probe.outbox")


#: Held while a promoter or its thread is made: one of each, whichever threads log first. Never waited for: a row that
#: finds it held goes the ordinary way, so a signal handler that logs never waits for the frame it interrupted.
start_lock = threading.Lock()


def get_promoter(client: Any, before: "RowPromoter | None") -> "RowPromoter":
    """The promoter of ``client``'s journal as it is now, ``before`` when that one is its; a sign-in gave it another queue
    otherwise, and ``before`` puts its last rows in line and ends."""
    if before is not None and before.journal is client.journal:
        return before
    if before is not None:
        before.stop_soon()
    return RowPromoter(client)


class RowsNotTaken(Exception):
    """This row goes the ordinary way: no file is open for it any more."""


class RowPromoter:
    """The rows of one client's journal. Rows are written only while the outbox's worker says it reads them
    (`lease.ROW_LOG_FEATURE`), asked again on every pass, and only while there is room; else `is_ready` is False and
    `log()` queues its op as it always did."""

    def __init__(self, client: Any) -> None:
        self.journal = client.journal
        #: Weak: a dropped client is freed at once, and the thread ends at its next look.
        self._client = weakref.ref(client)
        self._drainer = client._drainer
        self._lander = RowLander(self.journal)
        self._writer: RowWriter | None = None
        #: How far this process's file is in line, by its last landing.
        self._done = 0
        self._points = 0
        self._run_paths: set[str] = set()
        self._opens_left = 0
        self._failures = 0
        #: Rows written may still be in a file of this process: the last landing was not whole.
        self._is_landing_owed = False
        #: Set for good: rows never go to a file here (network storage, a daemon's command, a thread that died).
        self._is_off = False
        self._is_stopping = False
        self._thread: threading.Thread | None = None
        self._is_exit_registered = False
        self._has_asked_worker = False
        self._reset_locks()
        add_promoter(self)

    def _reset_locks(self) -> None:
        #: One row at a time, and the swap to a new file. Never taken on the main thread, where a signal handler may come
        #: in (`run_uninterrupted`).
        self._lock = threading.Lock()
        self._work = SignalSafeEvent()
        self._tick = SignalSafeEvent()

    # -- on `log()`'s thread ---------------------------------------------------------------------
    def is_ready(self) -> bool:
        """Whether a row may be written now. No: the thread is asked to make a file, once it may. Touches no file."""
        writer = self._writer
        if writer is None or writer.is_broken:
            self._ask_for_file()
            return False
        if self._thread is None or not self._thread.is_alive():
            self._stop_for_good("the thread that queues logged rows ended")
            return False
        # Earlier writes still wait for the append lock: rows would have to wait for those (`AppendBacklog`).
        backlog = get_backlog(self.journal.dir)
        return not (backlog is not None and backlog.is_holding()) and not removal.was_removed()

    def _ask_for_file(self) -> None:
        if self._is_off or self._is_stopping:
            return
        self._opens_left = _OPEN_TRIES
        if self._thread is None:
            if start_lock.acquire(blocking=False):  # else another first `log()` is at it
                try:
                    if self._thread is None and not self._is_off:
                        self._start()
                finally:
                    start_lock.release()
        elif not self._thread.is_alive():
            self._stop_for_good("the thread that queues logged rows ended")
        self._work.set()

    def _start(self) -> None:
        thread = threading.Thread(target=self._run, name="probe-row-promoter", daemon=True)
        try:
            thread.start()
        except RuntimeError:  # the interpreter is exiting, or a thread limit
            self._is_off = True
            return
        self._thread = thread

    def write(self, op: bytes, points: int, text: bytes, *, run_path: str) -> None:
        """One row, in the file before this returns. Raises `RowsNotTaken` or an OSError with nothing written, and
        `WriteAbandoned` when the caller no longer waits."""
        with self._lock:
            writer = self._writer
            if writer is None or writer.is_broken:
                raise RowsNotTaken
            writer.write(op, points, text)
            self._points += points
            is_batch_full = self._points >= LAND_AT_POINTS
            self._run_paths.add(run_path)
            self._save_to_disk(writer)
        if not self._work.is_set():
            self._work.set()
        if is_batch_full:
            self._tick.set()

    def _save_to_disk(self, writer: RowWriter) -> None:
        """The row is written; its fsync is the flusher's, or this write's own (`PROBE_OUTBOX_FSYNC=each`, a slow disk).
        Never raises: a failed fsync is counted by the flusher, never a row written twice."""
        flusher = get_journal_flusher()
        try:
            if not flusher.can_defer_fsync():
                writer.sync()
                return
        except OSError:
            pass
        try:
            flusher.record_growing(writer.path)
        except RuntimeError:  # its thread cannot start (the interpreter is exiting, a thread limit)
            _log.debug("outbox: a logged row's fsync has no thread", exc_info=True)

    # -- for every other write of this process -----------------------------------------------------
    def get_position(self) -> tuple[str, int] | None:
        """(this process's file, where its last row ends), for an op that must follow it."""
        writer = self._writer
        return None if writer is None else (writer.path.name, writer.end)

    def request_landing(self) -> None:
        """An op waits for rows: land them now, not at the next turn."""
        self._work.set()
        self._tick.set()

    # -- the thread --------------------------------------------------------------------------------
    def _run(self) -> None:
        while not self._is_stopping:
            has_work = self._work.wait(_IDLE_LOOK_SECONDS)
            if self._client() is None:
                break
            if not has_work and (self._writer is None or not self._is_turned_off()):
                continue  # turned off in a running job that logs no more numbers: the file is let go all the same
            self._tick.wait(self._get_pause())
            self._tick.clear()
            self._work.clear()
            if self._is_stopping:
                break
            try:
                self._run_pass()
            except Exception as exc:  # noqa: BLE001 -- the rows are in their file; the next pass tries again
                self._failures += 1
                self._work.set()
                _log.warning("outbox: logged rows stay in their file for now: %s: %s", type(exc).__name__, exc)
        self._finish(lock_timeout=1.0)

    def _get_pause(self) -> float:
        first, last = _RETRY_SECONDS
        return LAND_EVERY_SECONDS if not self._failures else min(last, first * 2**min(self._failures, 10))

    def _run_pass(self) -> None:
        client = self._client()
        if client is None:
            return
        if client._delivery._is_uninstalled():
            self._is_off = True  # `log()` asks, says and counts it itself from here on
            self._is_landing_owed = False
            self._drop_writer()
            return
        failures, error = self._failures, None
        try:
            self._update_file(client)
        except Exception as exc:  # noqa: BLE001 -- raised below: what is in a file lands all the same
            error = exc
        if self._writer is not None or self._is_landing_owed:
            self._notify_delivery(client, self._run_landing())
        if error is not None:
            self._failures = failures
            raise error

    def _update_file(self, client: Any) -> None:
        """Open, replace, change or drop this process's file, as this pass finds it."""
        if self._writer is None:
            self._try_to_open(client)
        elif not self._writer.is_in_place():
            self._replace_lost_file()
        elif self._writer.is_broken or not self._can_write(client):
            self._drop_writer()  # today's path from here; what is in the file lands next
            self._is_landing_owed = True
        elif self._writer.end > MAX_FILE_BYTES:
            try:
                self._swap_writer(RowWriter.open(self.journal))
            except Exception:
                self._drop_writer()  # never a file that only grows: `log()` asks for another
                self._is_landing_owed = True
                raise

    def _try_to_open(self, client: Any) -> None:
        if self._opens_left <= 0:
            return
        self._opens_left -= 1
        if self._can_write(client):
            self._swap_writer(RowWriter.open(self.journal))
            self._failures = 0
            self._register_exit()
        elif not self._is_off:
            self._work.set()

    def _run_landing(self) -> LandReport:
        with self._lock:
            self._points = 0
        report = self._lander.run()
        writer = self._writer
        if writer is not None:
            self._done = max(self._done, report.done.get(writer.path.name, 0))
        self._failures = 0 if report.is_complete or report.is_busy else self._failures + 1
        self._is_landing_owed = not report.is_complete or report.is_busy
        if self._is_landing_owed:
            self._work.set()  # another landing was at it, or an op waits for one that looks later
        return report

    def _notify_delivery(self, client: Any, report: LandReport) -> None:
        from probe.sdk.delivery import sink

        with self._lock:
            paths, self._run_paths = self._run_paths, set()
        for path in paths:
            sink._touch_run_lease(path, base_url=client.settings.base_url, spool_dir=str(self.journal.dir))
        if report.landed:
            client._after_enqueue()

    # -- the file ----------------------------------------------------------------------------------
    @staticmethod
    def _is_turned_off() -> bool:
        from probe.sdk.delivery.sinks.rows import is_row_log_on

        return not is_row_log_on()

    def _can_write(self, client: Any) -> bool:
        """Whether rows may go to a file now: `PROBE_ROW_LOG`, storage only this machine has, room for more, and a worker
        that reads them. A worker nobody runs yet says nothing: a file waits for the first one's word, and outlives its rest."""
        from probe.sdk.delivery.outbox.lease import ROW_LOG_FEATURE, ask_worker_to_step_aside, get_worker_answer

        if self._is_turned_off():
            return False
        if self._writer is None and self._is_place_unfit():
            self._is_off = True
            return False
        self.journal._refresh_pending_estimate()  # its rows are queued by another `Journal`
        if self.journal._append_headroom(check_free=False) is not None or self._is_disk_low():
            return False
        if client._drainer.kind is DrainerKind.NONE:
            return True  # an offline run, or a client that sends its own queue: both by this release
        answer = get_worker_answer(ROW_LOG_FEATURE, self.journal)
        if answer is False and not self._has_asked_worker:
            self._has_asked_worker = True  # once: an older service would only start another like it
            ask_worker_to_step_aside(ROW_LOG_FEATURE, str(self.journal.dir))
        return answer is True or (answer is None and self._writer is not None)

    def _is_place_unfit(self) -> bool:
        from probe.foundation.os_backend.filesystems import get_network_fstype
        from probe.sdk.delivery.outbox.kept_key.kept_key import is_daemon_child

        return (find_row_log(self.journal.dir) is None or is_daemon_child()
                or get_network_fstype(self.journal.outbox_root) is not None)

    def _is_disk_low(self) -> bool:
        floor, free = self.journal._get_data_floor(), self.journal._measure_free_bytes()
        return floor > 0 and free is not None and free < floor

    def _swap_writer(self, writer: RowWriter | None) -> None:
        with self._lock:
            before, self._writer, self._done = self._writer, writer, 0
        if before is not None:
            before.close()

    def _drop_writer(self) -> None:
        self._swap_writer(None)

    def _save_lost_rows(self) -> None:
        """Before the file is let go for good: with its folder deleted, only this process can still read its rows."""
        client = self._client()
        is_uninstalled = client._delivery._is_uninstalled() if client is not None else removal.was_removed()
        try:
            if self._writer is not None and not is_uninstalled and not self._writer.is_in_place():
                self._replace_lost_file()
        except OSError as exc:
            _log.warning("outbox: %s was deleted with logged rows not sent yet, and they could not be saved again: %s: %s",
                         self.journal.outbox_root, type(exc).__name__, exc)

    def _replace_lost_file(self) -> None:
        """The outbox was deleted under this process, not by an uninstall (`_run_pass` asked): its folders are made
        again, and the rows not in line yet, readable only here now, go to a new file."""
        journal = self.journal
        journal._ensure_again()
        writer = RowWriter.open(journal)
        with self._lock:
            before = self._writer
            try:
                if before is not None:  # another process may have landed more of it than this one knows
                    landed = LandedMarks.load(before.path.parent).get_done(before.path.name, before.begin)
                    writer.copy_rows(before, max(self._done, landed))
            except BaseException:  # tried again at the next pass, with a file of its own
                writer.close()
                raise
            self._writer, self._done = writer, 0
        if before is not None:
            before.close()

    # -- the end -----------------------------------------------------------------------------------
    def _register_exit(self) -> None:
        """Once a file is open: by then the drainer's own exit hook is in place, and exit hooks run last first."""
        if self._is_exit_registered:
            return
        self._is_exit_registered = True
        atexit.register(_close_at_exit, weakref.ref(self), os.getpid())
        process = sys.modules.get("multiprocessing.process")
        if process is not None and process.parent_process() is not None:  # it ends by `os._exit`: no `atexit`
            from multiprocessing import util

            util.Finalize(None, _close_at_exit, args=(weakref.ref(self), os.getpid()), exitpriority=90)

    def stop_soon(self) -> None:
        """No more rows; the thread puts those written in line and ends. For a client that moved to another queue."""
        self._is_stopping = True
        self.request_landing()

    def close(self, timeout: float | None = None) -> None:
        """No more rows: those written are put in line, by ``timeout`` when another process is at it, and the file is
        let go. What does not land stays on disk for the next drain."""
        self.stop_soon()
        wait = get_lock_wait_seconds() if timeout is None else timeout
        thread = self._thread
        if thread is not None and thread.is_alive():
            thread.join(wait)
            if not thread.is_alive():
                return
            self._ask_for_drain()  # still at it, on a disk that is slow or stuck: this caller never joins it there
            return
        run_uninterrupted(lambda: self._finish(lock_timeout=min(1.0, wait)))

    def _finish(self, *, lock_timeout: float) -> None:
        if self._writer is None and not self._is_landing_owed:
            return
        self._save_lost_rows()
        self._drop_writer()
        self._is_landing_owed = False
        report = self._lander.run(lock_timeout=lock_timeout)
        if report.landed or not report.is_complete:  # what did not land here is a drain's to land
            self._ask_for_drain()

    def _ask_for_drain(self) -> None:
        """The service is asked now: this process may be gone before a thread would ask it."""
        if self._drainer.kind is DrainerKind.WORKER:
            self._drainer.kick(force=True)
        else:
            self._drainer.wake()

    def _stop_for_good(self, why: str) -> None:
        if self._is_off:
            return
        self._is_off = True
        run_uninterrupted(self._drop_writer)
        self._drainer.wake()  # a drain lands what is in the file
        _diagnostics.warn(f"probe: {why}; log() queues each write itself from here on, a little slower")

    def _forget_in_child(self) -> None:
        """A forked child: the parent has the thread, the file (`writer._close_open_in_child`) and its rows."""
        self._reset_locks()
        self._lander = RowLander(self.journal)
        self._writer, self._thread, self._done, self._points = None, None, 0, 0
        self._run_paths = set()
        self._is_exit_registered = self._is_landing_owed = False


def _close_at_exit(promoter_ref: "weakref.ref[RowPromoter]", pid: int) -> None:
    promoter = promoter_ref()
    if promoter is None or os.getpid() != pid:
        return
    try:
        promoter.close()
    except Exception as exc:  # noqa: BLE001 -- an exit never raises; the rows are on disk
        _log.warning("outbox: logged rows stay on disk for the next drain: %s: %s", type(exc).__name__, exc)


def _forget_all_in_child() -> None:
    global start_lock
    start_lock = threading.Lock()
    for promoter in list_promoters():
        promoter._forget_in_child()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_forget_all_in_child)
