"""AppendMixin: append ops in FIFO order -- op file names, producer sequence stamps, the locked append, http and catalog-manifest ops."""

from __future__ import annotations

from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
import errno
import json
import math
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Iterator
import uuid

from probe.foundation.durable.durable import (
    SYNC_FILE,
    SYNC_FULL,
    SYNC_NONE,
    AppendLockBusy,
    file_lock,
    fsync_directory,
    now_iso,
    write_text_atomic,
)
from probe.foundation.durable import removal
from probe.foundation.safe_warn import safe_warn as _diagnostics
from probe.sdk import errors
from probe.sdk.agent_session import queued_event_at, queued_session, run_write_origin
from probe.sdk.artifact.anchors import Anchor
from probe.sdk.delivery.journal.artifact_names.artifact_names import refuse_unsendable_name
from probe.sdk.delivery.journal.contract import is_plain_name
from probe.sdk.delivery.ops.ops import TYPED_REF_KEY
from probe.sdk.keep_secrets import stamp_queued_op, use_keep_reason
# At module load, not in the drain: a module first imported while a script exits clears its
# pending KeyboardInterrupt (tests/test_ctrlc_exit_code.py).
from probe.sdk.values import unstorable


#: How long a `log()` append waits for the queue's `.append.lock` before the write is dropped and
#: counted. The lock guards a few file writes; on a shared filesystem (NFS) another machine's
#: holder or a lost lock held each `log()` without bound. `0` waits forever. Uploads and a run's
#: terminal status always wait.
APPEND_LOCK_TIMEOUT_ENV = "PROBE_OUTBOX_LOCK_TIMEOUT_SEC"
APPEND_LOCK_TIMEOUT_SECONDS = 10.0
#: (op kind, journal folder) pairs this process already asked a live worker to deliver (`_ask_worker_for`).
_ASKED_FOR: set[tuple[str, str]] = set()
#: After a bounded wait gives up, later ones wait at most `APPEND_LOCK_RETRY_SECONDS` for
#: `APPEND_LOCK_BUSY_WINDOW_SECONDS`, or until a wait gets the lock: a wedged lock costs one full
#: wait, not one per `log()`, a brief contention inside the window still gets the lock, and a
#: lock that came free again gets the full bound back.
APPEND_LOCK_RETRY_SECONDS = 0.25
APPEND_LOCK_BUSY_WINDOW_SECONDS = 60.0


#: The run ref a person typed, for `set_typed_ref`.
_typed_ref: ContextVar[str | None] = ContextVar("probe_typed_run_ref", default=None)


@contextmanager
def set_typed_ref(ref: str) -> Iterator[None]:
    """Ops queued inside carry ``ref`` as `TYPED_REF_KEY` when they are filed under another ref."""
    token = _typed_ref.set(ref)
    try:
        yield
    finally:
        _typed_ref.reset(token)


def append_lock_timeout() -> float | None:
    """`PROBE_OUTBOX_LOCK_TIMEOUT_SEC` in seconds, None for no bound (`0` or less); default 10, also
    for a value that is not a finite number (`nan`, `inf`): only `0` turns the bound off."""
    raw = (os.environ.get(APPEND_LOCK_TIMEOUT_ENV) or "").strip()
    if not raw:
        return APPEND_LOCK_TIMEOUT_SECONDS
    try:
        value = float(raw)
    except ValueError:
        return APPEND_LOCK_TIMEOUT_SECONDS
    if not math.isfinite(value):
        return APPEND_LOCK_TIMEOUT_SECONDS
    return value if value > 0 else None


def get_anchor_run(upload: dict) -> str | None:
    """The run an upload hangs off (`Anchor.RUN`), else None: its target when it names no run_ref."""
    return upload.get("anchor_id") if upload.get("anchor") == Anchor.RUN.value else None


def _refuse_after_removal(*, watched: Path | None = None) -> None:
    """Probe was uninstalled under this process (`foundation.durable.removal`): nothing is queued
    again, so its state folder stays gone. An OSError, as a broken queue's: callers drop and count it.
    ``watched``: also look at it afresh (`removal.is_removed`), not only at what was seen before."""
    if removal.was_removed() or (watched is not None and removal.is_removed(watched)):
        raise OSError(errno.ENOENT, "Probe was uninstalled from this computer; nothing more is queued")


#: Set while this thread imports the old spool (`import_spool`): a write it makes must not start a second import.
_importing_spool: ContextVar[bool] = ContextVar("importing_spool", default=False)


def _is_spool_left(spool: Any) -> bool:
    """Is a pre-journal spool (in the home) there to fold in? Looked at on the home's helper (`home_look.run_home_look`,
    bound once an SDK client set it): a home that does not answer reads as none, and the next queue opened looks again
    (a queue opened in a freeze waited it out on this look, cluster smoke S6)."""
    from probe.foundation.durable import home_look

    return bool(home_look.run_home_look(lambda: spool.file.exists() or spool.inflight_file.exists(), False,
                                        spool.dir.parent))


def _prepare_http_body(method: str, path: str, body: dict | None) -> tuple[dict | None, str | None] | None:
    """``body`` as `Client.write` prepares it (review of #2053: the hardware rail and other direct appends reach the
    queue unprepared), and its NUL refusal or None; None when nothing is left to queue (every point unstorable)."""
    body = unstorable.normalize_json(body)
    body, unstorable_reasons = unstorable.drop_unstorable_points(method, path, body)
    if unstorable_reasons and not body.get("points"):
        return None
    try:
        unstorable.validate_nuls(body, path=path, method=method)
    except errors.ValidationError as exc:
        return body, str(exc)
    # scanning disabled: body = scrub_body(body)
    return body, None


def _save_new_file(path: Path, data: bytes) -> None:
    """``data`` at ``path`` (0600), synced, by a temp file renamed into place: no reader sees it half written.
    Its folder (one level, never the queue's own) is made when missing."""
    path.parent.mkdir(exist_ok=True, mode=0o700)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise
    fsync_directory(path.parent)


class AppendMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    @contextmanager
    def _lock_append_bounded(self) -> Iterator[None]:
        """`.append.lock` within the `log()` bound (`append_lock_timeout`; shorter inside the busy
        window after a give-up), else `AppendLockBusy`, which opens that window; getting the lock
        closes it."""
        timeout = append_lock_timeout()
        started = time.monotonic()
        if timeout is not None and started < self._append_lock_busy_until:
            timeout = min(timeout, APPEND_LOCK_RETRY_SECONDS)
        left = get_time_left()
        if timeout is not None and left is not None:
            timeout = min(timeout, left)  # the work before the lock spent part of the one bound (T2)
        with ExitStack() as stack:
            try:
                # A deleted queue is `_ensure_again`'s to make, never the lock's (it checks for an uninstall).
                stack.enter_context(file_lock(self.append_lock, timeout=timeout, should_make_parent=False))
            except AppendLockBusy:
                self._append_lock_busy_until = time.monotonic() + APPEND_LOCK_BUSY_WINDOW_SECONDS
                raise
            # The lock is free again: a long but healthy hold (a drain's recount on a deep queue)
            # must not drop writes at the short wait (review of #6098). Not a window another
            # thread opened while this one waited: that give-up is newer than this success.
            if self._append_lock_busy_until <= started + APPEND_LOCK_BUSY_WINDOW_SECONDS:
                self._append_lock_busy_until = float("-inf")
            yield

    # -- append -------------------------------------------------------------
    def _op_filename(self, op_id: str, *, sync: str = SYNC_FULL) -> str:
        """FIFO name: per-journal sequence first, wall clock second, so a clock step cannot reorder ops.
        Under the append lock; starts above the highest sequence queued (`.seq` is not fsynced)."""
        seq_file = self.dir / ".seq"
        try:
            seq = int(seq_file.read_text().strip() or 0)
        except (OSError, ValueError):
            seq = 0
        if not self._seq_recovered:
            floor = self._seq_floor
            if floor is None:
                floor = self._queued_seq_high_water()
            seq = max(seq, floor)
            self._seq_recovered = True
            self._seq_floor = None
        if not is_plain_name(op_id):
            raise ValueError("an op id that is not one plain name names no queue file")  # review of #6879 N1
        seq += 1
        write_text_atomic(seq_file, f"{seq}\n", mode=0o600, sync=sync)
        return f"{seq:012d}-{time.time_ns():020d}-{op_id}.json"

    def _queued_seq_high_water(self) -> int:
        """The highest queue sequence any op still holds: queued, dead-lettered (a retry puts it
        back in line) or reserved by a waiting upload. Op files are read by NAME only; waiting
        records are few and parsed.

        Safe WITHOUT the append lock (the `log()` path takes none, so a deep queue's listing does
        not hold every other writer): it exists to lift `.seq` above ops that survived a machine
        crash, which were on disk before any process of this boot appended. An op another process
        adds meanwhile took its number from `.seq`, which the lock-holder reads."""
        high = 0
        for directory in (self.ops_dir, self.failed_dir):
            try:
                names = os.listdir(directory)
            except OSError:
                continue
            for name in names:
                head = name.split("-", 1)[0]
                if head.isdigit():
                    high = max(high, int(head))
        for position, *_ in self._waiting_items():
            head = str(position).split("-", 1)[0]
            if head.isdigit():
                high = max(high, int(head))
        return high

    def _stamp_producer_locked(self, op: dict, *, sync: str = SYNC_FULL) -> None:
        if self._producer_id is None:
            return
        # Sequence allocation reads the registry INSIDE the lock, not an in-memory counter: a
        # producer_id shared across processes (the CLI's per-host one) must never mint the same
        # sequence twice (parity F4).
        record = self._read_producer_locked(self._producer_id)
        sequence = self._take_next_sequence_locked(record)
        op["producer_id"] = self._producer_id
        op["producer_sequence"] = sequence
        # `sync`: the `log()` path does not fsync this (plan 1.3). A power loss can regress
        # `last_sequence` and a later op reuse a number; the sequence is this machine's own
        # accounting (gaps name it), never sent.
        self._update_producer_locked(
            self._producer_id, record, role=self._producer_role, last_sequence=sequence,
            sync=sync,
        )

    def _unstamp_producer_locked(self, op: dict, path: Path | None) -> None:
        """Give back the sequence `_stamp_producer_locked` took for an op whose file never landed
        (a Ctrl-C mid-append, #2055 lets it through; a full disk). Kept, it read as a write handed
        to the journal that nothing accounts for: `last_sequence` one above what could ever be
        delivered, with no gap (a drop then burned a SECOND number for its gap). Under the append
        lock, so no later op holds a higher number; the op loses its stamp so a retry (`_append`)
        stamps it afresh. An op whose file DID land keeps both. Never raises."""
        producer_id = op.get("producer_id")
        sequence = op.get("producer_sequence")
        if producer_id is None or sequence is None:
            return
        try:
            if path is not None and path.exists():
                return
            op.pop("producer_id", None)
            op.pop("producer_sequence", None)
            record = self._read_producer_locked(producer_id)
            if int(record.get("last_sequence") or 0) == int(sequence):
                record["last_sequence"] = int(sequence) - 1
                self._update_producer_locked(producer_id, record, sync=SYNC_NONE)
        except Exception:  # noqa: BLE001 -- best effort: the caller's error is what matters
            pass

    def _base_op(
        self, kind: str, run_ref: str | None, *, anchor_run: str | None = None, path: str | None = None,
        op_id: str | None = None,
    ) -> dict:
        """Every queued op starts here. ``anchor_run``: an upload's run anchor; ``path``: an http op's path. Raises
        `errors.ForeignRunWrite` for a write a per-run token may not make (A2): nothing is queued, so nothing
        dead-letters later. Each run the op names is checked on its own: one of this run hides no other."""
        self._check_new_op(path, is_imported=_importing_spool.get())
        path_run = routes.classify("POST", path).run if path is not None else None
        self._refuse_foreign_run(run_ref, anchor_run, path_run)
        session = queued_session()
        op = {
            "schema": SCHEMA,
            "op_id": op_id or uuid.uuid4().hex,
            "kind": kind,
            "run_ref": run_ref,
            "context": self.context,
            "attribution": self.attribution,
            "enqueued_at": now_iso(),
            # The session that queued it, sent at delivery whoever drains it, (a daemon command's)
            # when its work happened, and (a run process's) that a run made it: `_delivery_scope`.
            "agent_session": session,
            "attempts": 0,
            "last_error": None,
        }
        if event_at := queued_event_at():
            op["event_at"] = event_at
        if self.surface:
            op["surface"] = self.surface
        if origin := run_write_origin(session):
            op["write_origin"] = origin
        stamp_queued_op(op, run_ref, anchor_run, path_run)
        typed = _typed_ref.get()
        if typed is not None and typed != run_ref:
            op[TYPED_REF_KEY] = typed
        if self.uploader_slot is not None:
            self.uploader_slot(self, op, run_ref or anchor_run or path_run)
        return op

    def _is_another_runs_path(self, path: str) -> bool:
        """Whether `append_http` would refuse a write to ``path`` as another run's (`_base_op`)."""
        try:
            self._refuse_foreign_run(routes.run_ref_of(path), routes.classify("POST", path).run)
        except errors.ForeignRunWrite:
            return True
        return False

    def _refuse_foreign_run(self, *targets: str | None) -> None:
        """A write naming a run other than the one this journal's per-run token names (its stamp's
        `run_id`; a login or API key names none and is never checked)."""
        context = self.context if isinstance(self.context, dict) else {}
        stamp = context.get("principal")
        own_run = stamp.get("run_id") if isinstance(stamp, dict) else None
        if not own_run:
            return
        for target in targets:
            if routes.is_foreign_run(own_run, target):
                raise errors.ForeignRunWrite(str(own_run), str(target))

    def _append(self, op: dict, **kw: Any) -> str:
        """`_append_op`, inside the journal's ``append_watch`` when it has one: the watch sees each op before it is
        queued and whether it was (a tokenless Ray worker's note of what it leaves here, `offline.worker_token`).
        An unbounded append (a run's terminal status, an upload) says once after 30 s what it waits on (T2)."""
        if kw.get("should_bound_lock") and append_lock_timeout() is not None:
            return self._append_watched(op, **kw)
        with watch_slow_wait(self.dir):
            return self._append_watched(op, **kw)

    def _append_watched(self, op: dict, **kw: Any) -> str:
        watch = self.append_watch
        if watch is None:
            return self._append_op(op, **kw)
        with watch(op):
            return self._append_op(op, **kw)

    def _append_op(
        self,
        op: dict,
        *,
        before_write=None,
        unstaged_low_disk: int = 0,
        headroom_checked: bool = False,
        write_op=None,
        admitted: bool = False,
        sync: str = SYNC_FULL,
        should_bound_lock: bool = False,
        is_loss_owned: bool = False,
    ) -> str:
        # The ENVELOPE only: `append_http` or `Client.write` already scrubbed a `body`, and scrubbing the whole op again
        # was a second full pass over every metric point of every `log()` (plan 1.3).
        # scanning disabled: op.update(scrub_envelope(op))
        if op.get("kind") in RUN_CREATE_KINDS and isinstance(op.get("create"), dict):
            # A deferred run's create naming a project or experiment whose create is queued here waits for it and
            # is filed in what it made, never in whoever holds the slug at drain (T9.13, review of #6849 A).
            from probe.sdk.delivery.ops.awaited import stamp_awaited

            stamp_awaited(self, op)
        if not should_bound_lock:
            # Behind this process's writes still waiting for the lock (B-3): an upload never passes the span it cites,
            # nor a run's close its data. The backlog's own thread never waits on itself.
            backlog = get_backlog(self.dir)
            if backlog is not None:
                backlog.wait_until_empty()
        before_write = follow_rows(self, op, before_write, is_bounded=should_bound_lock)
        try:
            return self._append_locked(
                op,
                before_write=before_write,
                unstaged_low_disk=unstaged_low_disk,
                headroom_checked=headroom_checked,
                write_op=write_op,
                admitted=admitted,
                sync=sync,
                should_bound_lock=should_bound_lock,
                is_loss_owned=is_loss_owned,
            )
        except OutboxFull:
            # A deliberate refusal, not a broken layout. Re-asserting the directories would not
            # create room, and retrying would double-count the capture gap already recorded.
            raise
        except AppendLockBusy as exc:
            # Another process held the append lock past the bound: nothing was written, and a
            # retry would only wait again. Caught by name: any ETIMEDOUT is a TimeoutError.
            raise AppendLockBusy(
                exc.path,
                exc.timeout,
                f"the outbox's append lock stayed busy for {exc.timeout:g} s (on a shared "
                f"filesystem such as NFS, set PROBE_OUTBOX_DIR to a local disk)",
            ) from exc
        except OSError:
            # Any OSError, not only a missing folder (a transient EIO too): the layout may have gone
            # (a tmpdir reaped, a mount that came back empty), so it is made again (`_ensure_again`,
            # never after an uninstall) and the append retried once. A blob `before_write` already
            # published stays published (`_publish_blob`).
            self._ensure_again()
            return self._append_locked(
                op,
                before_write=before_write,
                unstaged_low_disk=unstaged_low_disk,
                headroom_checked=headroom_checked,
                write_op=write_op,
                admitted=admitted,
                sync=sync,
                should_bound_lock=should_bound_lock,
                is_loss_owned=is_loss_owned,
            )

    def _append_locked(
        self,
        op: dict,
        *,
        before_write=None,
        unstaged_low_disk: int = 0,
        headroom_checked: bool = False,
        write_op=None,
        admitted: bool = False,
        sync: str = SYNC_FULL,
        should_bound_lock: bool = False,
        is_loss_owned: bool = False,
    ) -> str:
        """``should_bound_lock``: wait at most `PROBE_OUTBOX_LOCK_TIMEOUT_SEC` for the append lock, then raise
        `AppendLockBusy` (a `log()` write); else wait for as long as it takes.
        ``sync`` is the op file's durability (`durable.write_text_atomic`). The rare paths
        (uploads, receipts, promotions) keep ``"full"`` for everything. The `log()` path passes
        ``"file"``: the op file is fsynced (by `JournalFlusher` within ~2 s by default, plan T6;
        at once under `PROBE_OUTBOX_FSYNC=each` or past its backlog cap), so a process killed
        after this returns loses nothing and a power cut at most those ~2 s, a torn op going to
        `failed/` (`torn`);
        the bookkeeping beside it (`.seq`, the producer record, status.json) is not fsynced at all.
        The drain rebuilds the status counts and the sequence is recovered from op filenames.
        That took `log()` from eight fsyncs to one (plan 1.3, D5)."""
        bookkeeping = SYNC_FULL if sync == SYNC_FULL else SYNC_NONE
        self._ensure()
        if not self._seq_recovered and self._seq_floor is None:
            self._seq_floor = self._queued_seq_high_water()  # outside the lock
        if self._pending_estimate is None:
            self._refresh_pending_estimate()
        refusal = None if admitted else self._append_headroom(check_free=not headroom_checked)
        if refusal is not None:
            # Refuse the NEW write rather than evicting an old one: dropping an op under a
            # concurrent drain is a race, and the oldest entries are what a barrier waits on. The
            # loss is recorded as a numbered gap in the producer registry, a hole in the record
            # rather than silence. A best-effort op (hardware) is not the user's data: its loss
            # is neither.
            refused = OutboxFull(refusal)
            if not op.get("best_effort") and not is_loss_owned:
                self.note_refusal(refused)
            raise refused
        if op.get("queue_filename") and not is_plain_name(op["queue_filename"]):
            raise ValueError("an op's queue file is not one plain name")  # never written outside `ops/` (N1)
        with (self._lock_append_bounded() if should_bound_lock
              else file_lock(self.append_lock, should_make_parent=False)):
            claim_write()  # a `log()` whose caller already dropped it writes nothing from here (T2)
            # A waiting upload was stamped when it was QUEUED, by the producer that queued it; its
            # promoter is someone else.
            stamping = "producer_id" not in op
            path = None
            flusher, deferred = None, False
            try:
                if stamping:
                    self._stamp_producer_locked(op, sync=bookkeeping)
                if self.key_keeper is not None:
                    self.key_keeper()
                if before_write is not None:
                    # Runs INSIDE the lock, before the op file exists: append_upload publishes its
                    # staged blob atomically with the op that references it, so gc_blobs (same lock)
                    # never sees the blob as unreferenced garbage.
                    before_write()
                path = self.ops_dir / (
                    op.get("queue_filename") or self._op_filename(op["op_id"], sync=bookkeeping)
                )
                if write_op is not None:
                    write_op(path, op)
                elif sync == SYNC_FULL:
                    write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
                else:
                    # The `log()` path's one fsync goes to the flusher (plan T6, D1 = A) unless
                    # `PROBE_OUTBOX_FSYNC=each`, its thread died or it is behind: a process death
                    # loses nothing either way, a power cut at most the last ~2 s.
                    flusher = get_journal_flusher() if sync == SYNC_FILE else None
                    deferred = flusher is not None and flusher.can_defer_fsync()
                    # Compact: `indent=` takes json's pure-Python encoder.
                    write_text_atomic(
                        path,
                        json.dumps(op, separators=(",", ":")) + "\n",
                        mode=0o600,
                        sync=SYNC_NONE if deferred else sync,
                    )
            except BaseException:
                if stamping:
                    self._unstamp_producer_locked(op, path)
                raise
            if deferred:
                # Outside the `try`: the op is on disk and queued, so nothing here may count it
                # dropped (review of #3785, C5); `record` never raises.
                flusher.record(path)
            if op.get("path") == REGISTRATIONS_PATH:
                # A dataset's registration joins the index a later use of it finds it by (T9.22, R23-5); never raises.
                from probe.sdk.delivery.ops.awaited import index_registration_locked

                index_registration_locked(self, op, path.name)
            # The count this status write just stored: status.json's previous value (which another
            # process's drain may have lowered) plus one. The op file is ON DISK here: the write is
            # queued whatever the bookkeeping does next. A volume full but for the few KB the op
            # needed fails this status rewrite with ENOSPC; raising made the caller count a drop
            # for a write the drain later delivered, made `_append` queue the op a second time,
            # and left the run's lane non-empty so every later write was dropped instead of sent
            # directly (lane S soak, 0.195.0). The drain rebuilds the counts.
            try:
                self._pending_estimate = self._write_status_locked(
                    unstaged_low_disk=unstaged_low_disk,
                    recount=False,
                    pending_delta=1,
                    enqueued_at=op.get("enqueued_at"),
                    is_awaited=not is_after_finish(op),
                    pending_bytes_delta=int((op.get("upload") or {}).get("size_bytes") or 0),
                    sync=bookkeeping,
                )
            except OSError:
                self._pending_estimate = (self._pending_estimate or 0) + 1
        return op["op_id"]

    def append_http(
        self,
        method: str,
        path: str,
        body: dict | None,
        *,
        run_ref: str | None = None,
        blocking: bool = True,
        correlation: str | None = None,
        validation_error: str | None = None,
        best_effort: bool = False,
        admitted: bool = False,
        tag: str | None = None,
        on_late_drop: Callable[[BaseException], None] | None = None,
        should_wait_for_lock: bool = False,
        sent: SentWrite | None = None,
        after: dict | None = None,
        page_checkout: dict | None = None,
        lane: str | None = None,
        _prepared: bool = False,
    ) -> str:
        """Journal one HTTP op; returns its op id. ``after``: the earlier queued ops it needs first (`AFTER_KEY`).
        ``lane``: a lane of its own, apart from its run's (`_lane_of`), e.g. a dataset's (`ops.get_dataset_lane`).
        ``page_checkout``: a summary PUT's checkout (`PAGE_CHECKOUT_KEY`, `op_handlers/page_push.py`).

        A write to a route the server keys (`foundation.idempotency.is_covered`) is kind `keyed_http`
        with its own `idempotency_key`, sent by every attempt, so a retry after a lost reply replays
        on the server instead of writing twice (T9.1, D3). ``sent``: the live send this op falls back
        from (`Sender.land`): the op keeps its op id and key, and when that send may have landed, the
        attempt and `first_sent_at`. ``should_wait_for_lock``: on disk before this returns, however
        long the append lock is busy, never held in this process's backlog (a command that then says
        `queued`); unlike ``admitted`` it keeps the cap and the free-space floor.

        ``tag``: what the op is, for a later reader (`"late_hash"`); never sent. ``_prepared``: the
        body was normalized, NUL-checked and scrubbed already (`Client.write`). ``admitted``: skips the
        cap and the free-space floor and waits for the append lock without a bound (a run's terminal
        status); otherwise a busy lock raises `AppendLockBusy` past `PROBE_OUTBOX_LOCK_TIMEOUT_SEC`. ``best_effort``: not the user's data, so
        a refusal for room drops it quietly. ``blocking=False``: does not hold the run's close. A bounded write the busy
        lock turned away waits in this process's backlog instead (B-3); ``on_late_drop(exc)`` hears if it fails there.
        A caller passing it owns the write's loss: the journal records no gap or warning for it, now or later (O6)."""
        _refuse_after_removal()
        # An experiment's child write is journaled by its EXPERIMENT, never the project it sat in
        # when queued: the drain places it (`_placed`), so a move between the two cannot
        # dead-letter it, and its correlation digest is the same whichever project answered.
        path = routes.unplaced_experiment_path(path)

        if not _prepared:
            prepared = _prepare_http_body(method, path, body)
            if prepared is None:
                return ""
            body, validation_error = prepared[0], prepared[1] or validation_error
        refuse_unsendable_name({"method": method, "path": path, "body": body})  # an artifact name Probe refuses (T2)
        if validation_error is not None and correlation is not None:
            raise errors.ValidationError(validation_error, status=422)
        if correlation is not None:
            if not self.receipt_enabled:
                return self.get_receipt_queue().append_http(
                    method, path, body, run_ref=run_ref, blocking=blocking, correlation=correlation
                )
            if (
                method.upper() != "POST"
                or not body
                or body.get("is_reference") is not True
                or not re.fullmatch(
                    r"/v1/(runs|experiments|projects)/[^/]+(/experiments/[^/]+)?/artifacts", path
                )
            ):
                raise ValueError("correlated HTTP operations must create an artifact reference")
            self._receipt_dirs()
            key = self._correlation_key(correlation)
            request = {
                "kind": "http",
                "method": method,
                "path": path,
                "body": body,
                "context": self.context,
                "attribution": self.attribution,
            }
            with self._correlation_lock(key):
                prior = self._replay_correlation(correlation, request)
                if prior is not None:
                    return prior["op_id"]
                op = self._base_op("http", run_ref or routes.run_ref_of(path), path=path)
                op.update({"method": method, "path": path, "body": body})
                return self._publish_receipt_op(correlation, request, op)["op_id"]
        if self.receipt_enabled:
            raise ValueError("delivery-v1 requires an explicit correlation")
        op = self._build_http_op(method, path, body, run_ref=run_ref, validation_error=validation_error, sent=sent,
                                 after=after, lane=lane, page_checkout=page_checkout, is_blocking=blocking,
                                 is_best_effort=best_effort, tag=tag, is_admitted=admitted)
        # The `log()` path: one fsync, of the op file (`_append_locked`), and a bounded wait for the
        # append lock. An admitted op (a run's terminal status, once per run) keeps every fsync
        # and waits for the lock however long it takes.
        if admitted:
            return self._append(op, admitted=True, sync=SYNC_FULL)
        if should_wait_for_lock:
            return self._append(op, sync=SYNC_FULL)
        return self._append_or_park(op, on_late_drop)

    def _build_http_op(
        self, method: str, path: str, body: dict | None, *, run_ref: str | None = None,
        validation_error: str | None = None, sent: SentWrite | None = None, after: dict | None = None,
        lane: str | None = None, page_checkout: dict | None = None, is_blocking: bool = True,
        is_best_effort: bool = False, tag: str | None = None, is_admitted: bool = False,
    ) -> dict:
        """`append_http`'s op for a placed ``path`` and a prepared ``body``, not queued yet: its kind and key, and its
        binding to a queued create its slug names. The old spool's refused write is built here too, for `failed/`
        (`set_aside_unsendable`). Raises what a refused slug raises (`refuse_refused_slugs`)."""
        # An unknown kind makes older drainers refuse this too; a new field on kind=http would be
        # ignored and could upload a scrubbed identity alias.
        kind = "rejected_http" if validation_error is not None else "http"
        key = None
        if validation_error is None and is_covered(method, path):
            kind = KEYED_HTTP
            self._ask_worker_for(KEYED_HTTP)
        op = self._base_op(kind, run_ref or routes.run_ref_of(path), path=path,
                           op_id=sent.op_id if sent is not None else None)
        op.update({"method": method, "path": path, "body": body})
        if after:
            op[AFTER_KEY] = dict(after)
        if lane:
            op["lane"] = lane
        if page_checkout:
            op[PAGE_CHECKOUT_KEY] = dict(page_checkout)
        from probe.sdk.delivery.ops.awaited import can_name_scope

        if validation_error is None and can_name_scope(path):
            # A create by slug, and a write naming a slug whose create waits here, bind to that create (T9.13);
            # one naming a slug whose create Probe refused is refused (review of #6849 E2).
            from probe.sdk.delivery.ops.awaited import refuse_refused_slugs, stamp_awaited

            refuse_refused_slugs(self, op)
            stamp_awaited(self, op)
        if validation_error is None:
            # A registration rides its dataset's lane; a use of `dataset:x` (or a composition naming it) waits for
            # x's registrations queued before it (T9.22): read as of its time, it would otherwise name the version
            # before theirs, whose bytes go on that lane.
            from probe.sdk.delivery.ops.awaited import stamp_read_after

            stamp_read_after(self, op)
        if kind == KEYED_HTTP:
            # Lazily: the transport package loads httpx and rich, and the machine service imports this
            # module for its outbox look (`test_rss_after_a_hundred_requests_is_under_budget`).
            from probe.sdk.delivery.transport.transport import make_idempotency_key

            key = sent.key if sent is not None else make_idempotency_key(op["op_id"])
            op["idempotency_key"] = key
        if sent is not None and sent.is_possibly_landed:
            # The live send was this op's first attempt (E17, E18): the key's life runs from it.
            op["attempts"] = 1
            op["last_error"] = sent.error
            op[FIRST_SENT_KEY] = sent.sent_at
        if validation_error is not None:
            op["validation_error"] = validation_error
        if not is_blocking:
            op["blocking"] = False
        if is_best_effort:
            op["best_effort"] = True
        if tag is not None:
            op["tag"] = tag
        if not is_admitted and validation_error is None:
            # The writer's collect window (plan T2): a drainer may hold this run's telemetry
            # until then and send it in one POST. Optional on disk: older drainers send at once.
            stamp_send_after(op, cap=self.window_cap)
        return op

    def _ask_worker_for(self, kind: str) -> None:
        """Once per journal and process: a live worker from before ``kind`` is asked to step aside after its
        pass (`ready_for`), so the next kick starts one that sends it; meanwhile it holds such ops in order."""
        if (kind, str(self.dir)) in _ASKED_FOR:
            return
        _ASKED_FOR.add((kind, str(self.dir)))
        try:
            from .. import outbox as outbox_worker

            outbox_worker.ready_for(kind, str(self.dir))
        except Exception:  # noqa: BLE001 -- a nudge, never a condition
            pass

    def append_note_change(self, note: dict, *, sent: SentWrite | None = None, note_sent: dict | None = None) -> str:
        """Journal one note change whose send failed (`op_handlers/note_change.py`, `NoteChange.to_record`);
        returns its op id. ``sent``/``note_sent``: the live replace it falls back from and what it sent
        (`base_version`, `text`); when that may have landed, the op's first send is the same request under
        the same key, which the server replays (T9.1, D1). Raises what the append raised: the caller says
        the write was not kept."""
        _refuse_after_removal()
        # The checks every queued write meets (`append_http`): another run's note under a per-run token,
        # and text Probe cannot store (a NUL), refused now rather than dead-lettered later.
        if note.get("target") == "run":
            self._refuse_foreign_run(str(note.get("ref") or "").removeprefix("id:"))
        note = unstorable.normalize_json(note)
        unstorable.validate_nuls(note, path="/v1/runs" if note.get("target") == "run" else "/v1/projects", method="PATCH")
        # A sub-note create or rename is a kind of its own: a worker from before it holds it (review of #6873 F4).
        kind = SUB_NOTE_CHANGE if note.get("change") in ("create", "rename") else NOTE_CHANGE
        op = self._base_op(kind, None, op_id=sent.op_id if sent is not None else None)
        op["note"] = note
        # A project or experiment named by the slug of a create queued here: bound to that create, never to whoever
        # holds the slug at drain; one whose create Probe refused is refused (review of #6849 A2, E2).
        from probe.sdk.delivery.ops.awaited import refuse_refused_slugs, stamp_awaited

        refuse_refused_slugs(self, op)
        stamp_awaited(self, op)
        if sent is not None and sent.is_possibly_landed and note_sent is not None:
            op["note_sent"] = {"n": 1, "key": sent.key, **note_sent}
            op["attempts"] = 1
            op["last_error"] = sent.error
            # The key's life runs from the live send (I2), as a keyed http op's does.
            op[FIRST_SENT_KEY] = sent.sent_at
        try:
            from .. import outbox as outbox_worker

            # An older live worker holds the kind in its lane; this asks it to step aside.
            outbox_worker.ready_for(kind, str(self.dir))
        except Exception:  # noqa: BLE001 -- a nudge, never a condition
            pass
        return self._append(op)

    def append_tag_change(self, change: dict) -> str:
        """Journal one tag change whose read or write Probe did not answer (`op_handlers/tag_change.py`,
        `TagChange.to_record`); returns its op id. It is read and applied when sent, so it holds no key: sent
        twice, it changes nothing more (outbox T9.14). Raises what the append raised."""
        _refuse_after_removal()
        if change.get("target") == "run":
            self._refuse_foreign_run(str(change.get("ref") or "").removeprefix("id:"))
        op = self._base_op(TAG_CHANGE, None)
        op["tag_change"] = unstorable.normalize_json(change)
        # Bound to a project create queued here, or refused when Probe refused it (as a note change, T9.13).
        from probe.sdk.delivery.ops.awaited import refuse_refused_slugs, stamp_awaited

        refuse_refused_slugs(self, op)
        stamp_awaited(self, op)
        self._ask_worker_for(TAG_CHANGE)  # an older live worker holds the kind in its lane: it steps aside
        return self._append(op)

    def note_refusal(self, refused: OutboxFull) -> None:
        """A write the outbox had no room for: a capture gap, and once per outbox the warning. Recorded by the write's
        last attempt only (`is_loss_owned`): the client's drop handler, or the journal for a caller with none."""
        try:
            self.note_capture_gap(str(refused))
        except AppendLockBusy:
            pass  # still counted on dropped_writes; the refusal stays the reason
        refused.gap_recorded = True  # once is enough (a busy lock: none)
        if not self._headroom_warned:
            self._headroom_warned = True
            _diagnostics.warn(f"probe: dropping queued writes — {refused}")

    def _append_or_park(self, op: dict, on_late_drop: Callable[[BaseException], None] | None) -> str:
        """Append within the `log()` bound, or spill the op to disk for this process's backlog when the lock stays
        busy or earlier writes already wait there (order kept): on disk before this returns, so never dropped for
        a busy lock (T20). Raises OSError when the spill cannot be written, and `OutboxFull` when the queue and the
        writes already spilled reach its ceiling or the disk its floor (spilled writes count as queued).
        All of it, the work before the lock included, runs on the outbox's helper thread within the one bound:
        an outbox that does not answer (a dead hard NFS mount) raises `OutboxNotAnswering`, a drop (T2)."""
        return run_bounded(self.dir, lambda: self._append_or_park_now(op, on_late_drop),
                           bound=append_lock_timeout(), landing=op["op_id"],
                           on_late_error=lambda exc: report_drop(self, exc, on_late_drop))

    def _append_or_park_now(self, op: dict, on_late_drop: Callable[[BaseException], None] | None) -> str:
        backlog = get_backlog(self.dir)
        if backlog is None or not backlog.is_holding():
            try:
                return self._append(op, sync=SYNC_FILE, should_bound_lock=True, is_loss_owned=on_late_drop is not None)
            except AppendLockBusy:
                backlog = get_backlog(self.dir, should_create=True)
        else:
            refusal = self._append_headroom(extra=backlog.count_held())
            if refusal is not None:
                raise OutboxFull(refusal)
        claim_write()
        backlog.hold(self, op, on_late_drop)
        return op["op_id"]

    def release_held_writes(self) -> int:
        """At a close: wait up to `PROBE_OUTBOX_LOCK_TIMEOUT_SEC` for this process's writes held for the lock
        (B-3), then hand what is left to the next drain; returns how many. They are on disk, never dropped (T20)."""
        backlog = get_backlog(self.dir)
        if backlog is None or not backlog.is_holding():
            return 0
        return backlog.release_waiting(time.monotonic() + get_lock_wait_seconds())

    def catalog_manifest_path(self, op_id: str) -> Path:
        """Where a queued catalog manifest's gzip bytes wait (`CATALOG_MANIFEST`)."""
        return self.dir / "catalog" / f"{op_id}.json.gz"

    def append_catalog_manifest(
        self, digest: str, gz: bytes, *, run_ref: str | None = None, lane: str | None = None
    ) -> str:
        """Queue `PUT /v1/catalog/manifests/{digest}` with ``gz`` as its body. The bytes are
        written (and synced) before the op naming them, so no op points at a missing file.
        ``run_ref``: the run that made it (a `local:` run's hosted dataset, bound when its create lands);
        ``lane``: the lane it rides (`ops.get_dataset_lane`). Returns the op id."""
        if not re.fullmatch(r"[0-9a-f]{64}", digest or ""):
            raise errors.ValidationError(f"not a manifest digest: {digest!r}", status=422)
        op = self._base_op(CATALOG_MANIFEST, run_ref)
        op["digest"] = digest
        if lane:
            op["lane"] = lane
        path = self.catalog_manifest_path(op["op_id"])
        self._ensure()
        self._retry_if_folder_gone(lambda: _save_new_file(path, bytes(gz)))
        try:
            from .. import outbox as outbox_worker

            outbox_worker.ready_for(CATALOG_MANIFEST, str(self.dir))
        except Exception:  # noqa: BLE001 -- a nudge, never a condition
            pass
        return self._append(op)

    def append_catalog_host(
        self, door: dict, files: list[dict], *, after: dict, run_ref: str | None = None, lane: str | None = None
    ) -> str:
        """Queue a hosted dataset's bytes (`CATALOG_HOST`, outbox T9.22). ``door``: the hosting door's
        `{name, manifest_hash}`; ``files``: one `{blob, size_bytes, relpath, path}` per distinct blob, each copied
        into `blobs/.host-<sha256>` (`get_host_blob_name`) and checked against it; ``after``: the queued manifest it
        follows; ``run_ref``: the run that made them (a `local:` run's); ``lane``: the lane it rides. One op names them all and publishes them with
        itself, whatever their number. Returns its op id;
        raises `OutboxFull` when the disk has no room for the copies, ValueError when a file changed after it was
        hashed (nothing queued either way)."""
        import shutil

        self._ensure()  # the outbox's folders exist 0700 before the copies land in `blobs/`
        total = sum(int(f["size_bytes"]) for f in files)
        try:
            free = self._retry_if_folder_gone(lambda: shutil.disk_usage(self.blobs_dir).free)
            room = free - total - self._free_floor()
        except OSError:
            room = 0  # unmeasurable is no breach (`_staging_headroom`)
        if room < 0:
            raise OutboxFull(f"low disk: staging the dataset's {total} bytes would leave less than the "
                             f"{self._free_floor()}-byte floor free on {self.blobs_dir} (PROBE_OUTBOX_MIN_FREE_BYTES)")
        lead = self._base_op(CATALOG_HOST, run_ref)
        lead[HOST_KEY] = {**door, "files": [{k: f[k] for k in ("blob", "size_bytes", "relpath")} for f in files]}
        lead[AFTER_KEY] = dict(after)
        if lane:
            lead["lane"] = lane
        staged: list[tuple[Path, str]] = []
        try:
            for f in files:
                with open(f["path"], "rb") as source:
                    staged.append((self.stage_blob(source, lead["op_id"], digest=f["blob"],
                                                   size_bytes=int(f["size_bytes"])), f["blob"]))

            def publish() -> None:
                for (staging, digest), copied in zip(staged, files):
                    def stage_again(staging: Path = staging, copied: dict = copied) -> None:
                        self._stage_file_again(copied["path"], staging, digest=copied["blob"],
                                               size_bytes=int(copied["size_bytes"]))

                    self.publish_blob(staging, get_host_blob_name(digest), restage=stage_again)

            self._ask_worker_for(CATALOG_HOST)
            return self._append(lead, before_write=publish, headroom_checked=True)
        finally:
            for staging, _digest in staged:
                staging.unlink(missing_ok=True)  # published ones are renamed away; a failed append leaves no copy

    def append_diagnostic_bundle(self, zip_path: Path, slot: dict, *, stored_id: str | None = None) -> str:
        """Queue a debug log (`DIAGNOSTIC_BUNDLE`): a copy of the zip at ``zip_path`` staged in `blobs/` under
        its sha256, and ``slot``, the `POST /v1/diagnostics/bundles` body naming it; ``stored_id``, a bundle whose
        zip is already stored (its complete's answer was lost), is completed first. The copy is published under
        the append lock with the op, so gc never sees it unreferenced. Returns the op id; raises `OutboxFull`
        when the disk has no room for the copy."""
        digest = str(slot.get("sha256") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise errors.ValidationError(f"not a debug log digest: {digest!r}", status=422)
        self._ensure()  # the outbox's folders exist 0700 before a copy of the debug log lands in `blobs/`
        refusal = self._staging_headroom(str(zip_path))
        if refusal is not None:
            raise OutboxFull(refusal)
        from probe.sdk.delivery.journal.uploads import snapshot_file

        op = self._base_op(DIAGNOSTIC_BUNDLE, None)
        op["bundle"] = {"slot": dict(slot), **({BUNDLE_UPLOADED_KEY: stored_id} if stored_id else {})}
        op["upload"] = {"staged": True, "blob": digest, "size_bytes": int(slot.get("bytes") or 0)}
        staging, final = self.blobs_dir / f".staging-{op['op_id']}", self.blobs_dir / digest

        def copy_bundle() -> None:
            try:
                if snapshot_file(str(zip_path), staging) != digest:  # 0600, O_EXCL, fsynced
                    raise errors.ValidationError("the debug log changed after it was hashed", status=422)
            except BaseException:
                staging.unlink(missing_ok=True)
                raise

        self._retry_if_folder_gone(copy_bundle)

        def publish() -> None:
            _publish_blob(staging, final, is_addressed=True, restage=copy_bundle)

        self._ask_worker_for(DIAGNOSTIC_BUNDLE)
        try:
            return self._append(op, before_write=publish, headroom_checked=True)
        finally:
            staging.unlink(missing_ok=True)  # an append that failed leaves no copy behind

    # -- legacy spool import -------------------------------------------------
    def import_spool(self, spool=None) -> int:
        """Fold a surviving pre-journal spool into the journal, in order. The spool's two-file
        protocol is honored by reading inflight first, the order ``Spool.flush`` would replay.
        Records import with the CURRENT context pin (the spool never recorded one) and the spool
        files are removed, so this runs once per machine, ever. A record naming an artifact Probe
        refuses is kept as a dead letter (`set_aside_unsendable`), not imported.
        """
        from ..spool import Spool

        spool = spool or Spool()
        if not _is_spool_left(spool):
            return 0
        if _importing_spool.get():
            # Re-entered by a write below, through a fresh Journal's `_ensure_layout` (`live_worker_kinds`): waiting for
            # the spool lock this import holds would wait forever (flock is not reentrant across handles).
            return 0
        if self.context is None:
            # Stamp the records with the context current AT IMPORT TIME (red team: a null pin
            # resolves at drain time, so a context switch in between would deliver the old spool's
            # writes to a different tenant than the one that captured them).
            from ...settings.settings import current_context_name, resolve

            self.context = {"name": current_context_name() or None, "base_url": resolve().base_url}
        reset = _importing_spool.set(True)
        try:
            with use_keep_reason(None):  # writes of an earlier command: this one's `--keep-secrets` is not theirs
                return self._import_spool_records(spool)
        finally:
            _importing_spool.reset(reset)

    def _import_spool_records(self, spool: Any) -> int:
        """`import_spool`'s records, under the spool lock: imported in order, then the spool removed."""
        imported = 0
        with file_lock(spool.lock_file):
            # NOT spool.pending(): it takes the same lock we hold and flock is not reentrant across
            # file handles.
            records = spool._read_records(spool.inflight_file) + spool._read_records(
                spool.file
            )
            if any(self._is_another_runs_path(record.path) for record in records):
                # The spool is the machine's, maybe written under a login: a process whose run
                # token may write only its own run leaves all of it for one that may write them
                # all. Importing the rest and deleting the files lost the other runs' writes.
                _diagnostics.warn(
                    "probe: left the old spool for a later process: it holds writes for another "
                    "run than this process's run token may write"
                )
                return 0
            for record in records:
                # Admitted: a give-up part-way would leave the imported records in the spool, and
                # the next process would replay them over newer writes (review of #6098).
                try:
                    self.append_http(record.method, record.path, record.json_body, admitted=True)
                except errors.UnsendableName as refused:
                    # Refused on every send (T2): kept as a dead letter, never sent, for `probe outbox rename`; said by
                    # name, and the rest still imported once, whatever keeping it raised.
                    try:
                        self.set_aside_unsendable(record.method, record.path, record.json_body, refused)
                    except Exception as exc:  # noqa: BLE001 -- the rest is imported and the spool removed regardless
                        _diagnostics.warn(f"probe: the old spool's {record.method} {record.path} was not imported: "
                                          f"{refused} (and it could not be kept as a dead letter: {exc})")
                        continue
                    _diagnostics.warn(f"probe: the old spool's {record.method} {record.path} is kept as a dead letter, "
                                      f"never sent: artifact {refused.problem}; `probe outbox rename --all` gives it "
                                      "a name Probe takes and sends it")
                    continue
                imported += 1
            spool.file.unlink(missing_ok=True)
            spool.inflight_file.unlink(missing_ok=True)
        return imported
from probe.sdk.delivery.ops.ops import AFTER_KEY, BUNDLE_UPLOADED_KEY, CATALOG_HOST, CATALOG_MANIFEST, DIAGNOSTIC_BUNDLE, FIRST_SENT_KEY, HOST_KEY, KEYED_HTTP, NOTE_CHANGE, PAGE_CHECKOUT_KEY, REGISTRATIONS_PATH, SUB_NOTE_CHANGE, TAG_CHANGE, RUN_CREATE_KINDS, SentWrite, get_host_blob_name, is_after_finish  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.headroom import OutboxFull  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.uploads import _publish_blob  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import SCHEMA  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk import routes  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.flusher import get_backlog, get_journal_flusher, get_lock_wait_seconds, report_drop  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import follow_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.window import stamp_send_after  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.foundation.idempotency import is_covered  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.hung_mount import claim_write, get_time_left, run_bounded, watch_slow_wait  # noqa: E402 -- pieces need each other; the front door loads this one first
