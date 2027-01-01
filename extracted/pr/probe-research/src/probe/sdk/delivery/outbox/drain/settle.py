"""DrainSettleMixin: settle each op a pass attempted -- landed, held, in progress, or failed per classify()."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import time
from typing import Any, Callable

from probe.foundation.durable.durable import fsync_directory, write_text_atomic
from probe.foundation.signal_safe import post_to_caller
from probe.sdk import errors, session_marker
from probe.sdk.answer_records.patch_outcomes import find_declined_offer, is_script_offer, record_outcomes
from probe.sdk.delivery.journal.artifact_names.artifact_names import get_artifact_name, get_name_refusal
from probe.sdk.delivery.ops.ops import CATALOG_HOST, DIAGNOSTIC_BUNDLE, NOTE_CHANGE, TAG_CHANGE
from probe.sdk.delivery.ops.ops import UPLOADER_SESSION_KEY
from probe.sdk.delivery.uploader_slot import is_run_token_ended, mark_ended_token
from probe.sdk.secret_gate import CredentialBlocked


#: ...AND at least this many attempts. Time alone would dead-letter a laptop's whole queue on
#: the first blip after a day asleep; attempts alone let the poll rate decide. Both must be
#: spent. Cost, until per-run lanes (plan 1.6) stop one run's head holding the others: a
#: poison op the server always answers 5xx blocks the machine's FIFO for a day.
MIN_TRANSIENT_ATTEMPTS = 50
#: How soon a pass looks again at a run another drain is sending (holds its lock): a ceiling
#: on that run's backoff, not a failure.
_RUN_BUSY_RECHECK_SECONDS = 5.0
#: How soon a pass looks again at a `local:` run whose create has no server id yet (T9.8).
LOCAL_RUN_RECHECK_SECONDS = 30.0
#: Kinds whose op holds staged bytes in `blobs/`: once one settles, a pass ends with `gc_blobs`. A tuple: an
#: op's kind may be anything on disk (a list), and a tuple compares it, never hashes it.
BLOB_KINDS = ("upload", DIAGNOSTIC_BUNDLE, CATALOG_HOST)
#: A lane's note while the server holds its run's close for queued data (I15d).
SERVER_STORING_NOTE = "the server is storing this run's queued data; the close is sent again shortly"
#: Called with the run ref of each write set aside because a newer attempt owns its run (B-2): the run layer counts
#: it on that run's `losses` (`run.losses.count_superseded_write`), so delivery never imports the run.
_superseded_listeners: list[Callable[[str], None]] = []


def listen_superseded(callback: Callable[[str], None]) -> None:
    """Call ``callback(run_ref)`` for every superseded write set aside in this process. Once per callback."""
    if callback not in _superseded_listeners:
        _superseded_listeners.append(callback)


def _send_superseded(op: dict) -> None:
    for callback in list(_superseded_listeners):
        try:
            callback(str(op.get("run_ref") or ""))
        except Exception:  # noqa: BLE001 -- a count never breaks the drain
            pass


def _is_own_run_in_trash(op: dict, exc: Exception) -> bool:
    """The server's trash notice (410 `in_trash`, never another 410) names this op's OWN run. Not a
    project or experiment it resolves, not another run, and never a run's create (`probe sync
    --project` refiles one)."""
    from probe.sdk.delivery.offline.offline import CREATE_KINDS

    if not (isinstance(exc, errors.RosError) and exc.in_trash) or op.get("kind") in CREATE_KINDS:
        return False
    run_id = exc.in_trash_id
    if exc.in_trash_kind != "run" or not run_id:
        return False
    # An offline run's op keeps `local:<key>` as its run_ref; its path names the bound server id.
    path = str(op.get("path") or "")
    upload = op.get("upload")
    anchor = upload.get("anchor_id") if isinstance(upload, dict) else None
    return run_id in (op.get("run_ref"), anchor) or re.search(rf"/runs/{re.escape(run_id)}(?:[/?]|$)", path) is not None


def stamp_first_sent(op: dict, exc: BaseException) -> None:
    """Stamp when a keyed op first may have reached the server (T9.1, D2), once: the server's key life
    runs from then, and past it the op is set aside, never resent blind (`_refuse_expired_key`)."""
    if not isinstance(op.get("idempotency_key"), str) or FIRST_SENT_KEY in op:
        return
    # Lazily, as `drain/lock.py` loads the transport: it imports httpx, and the machine service loads this
    # module through the journal (`test_rss_after_a_hundred_requests_is_under_budget`).
    from ...transport.failures import is_possibly_landed

    if is_possibly_landed(exc):
        op[FIRST_SENT_KEY] = time.time()


def _is_refused_for_good(exc: Exception) -> bool:
    """The server (a 4xx that is not a "not now", or a 501) or the credential gate refused the write itself; not
    an outage or a rate limit that outlasted its patience, nor a refusal on the adopted route (B-5)."""
    if isinstance(exc, AdoptedRouteRefused):
        return False
    status = getattr(exc, "status", None)
    if isinstance(exc, CredentialBlocked) or status in _PERMANENT_STATUSES:
        return True
    return isinstance(status, int) and 400 <= status < 500 and status not in _TRANSIENT_STATUSES


def _stamp_trash_refusal(op: dict, exc: Exception) -> None:
    """Mark a write the server refused as in the trash with what the notice named (`TRASH_REFUSAL_KEY`):
    it dead-letters as before (an older SDK's `finish()` sharing this outbox must see it in failed/,
    or it reports "delivered" and waits on a run it can no longer read), and the rescuer's sweep
    takes it once the trashed thing is its own run (`discards.is_final_letter`)."""
    if not (isinstance(exc, errors.RosError) and exc.in_trash):
        op.pop(TRASH_REFUSAL_KEY, None)
        return
    op[TRASH_REFUSAL_KEY] = {
        "kind": exc.in_trash_kind, "id": exc.in_trash_id, "own_run": _is_own_run_in_trash(op, exc),
    }


#: Op kinds whose request is built at send time from what Probe holds then, never the stored body: a tag change
#: re-reads the entity's tags (a 422 at the 32-tag cap passes once a tag is freed), a note change re-reads the note.
#: D8's premise, a body resent unchanged and refused the same way, does not hold for them (`_is_shape_refused_for_good`).
_BUILT_AT_SEND_KINDS = frozenset({TAG_CHANGE, NOTE_CHANGE})
#: FastAPI's error for a field this server does not know (`extra="forbid"`): the CLI shipped ahead of the server,
#: and a newer server takes the same body. A 422 naming only these keeps its backoff; T21's 7-day cap bounds it.
_FIELD_UNKNOWN_HERE = "extra_forbidden"


def _is_shape_refused_for_good(op: dict, exc: Exception) -> bool:
    """Whether the server refused ``op`` for its shape in a way no later send can change (D8): FastAPI's 422 list
    (`errors.names_invalid_request`), on a body resent as stored (`_BUILT_AT_SEND_KINDS`), not only for fields
    this server does not know yet (`_FIELD_UNKNOWN_HERE`), and not while a ref lookup may still find its row
    (`awaits_ref`, set by the op handler)."""
    return (errors.names_invalid_request(exc)
            and not getattr(exc, "awaits_ref", False)
            and not _can_land_when_rebuilt(op)
            and not all(item.get("type") == _FIELD_UNKNOWN_HERE for item in exc.detail))


def _can_land_when_rebuilt(op: dict) -> bool:
    """Whether a later send, built from what Probe holds then (`_BUILT_AT_SEND_KINDS`), may land: never for a tag
    change whose own tags break a cap (a `--set` over the limit, a tag over 64 characters; B3)."""
    if op.get("kind") not in _BUILT_AT_SEND_KINDS:
        return False
    if op.get("kind") != TAG_CHANGE:
        return True
    from probe.sdk.delivery.ops import TAG_CHANGE_FIELD, TagChange

    try:
        return not TagChange.from_record(op.get(TAG_CHANGE_FIELD)).can_never_land()
    except errors.ValidationError:
        return True


def _stamp_shape_refusal(op: dict, exc: Exception) -> None:
    """Mark a write the server refused for its shape (`SHAPE_REFUSAL_KEY`, D8): resent unchanged, it is refused the
    same way, so it waits for a person. Only one refused for good (`_is_shape_refused_for_good`); any other failure
    clears it."""
    if not _is_shape_refused_for_good(op, exc):
        op.pop(SHAPE_REFUSAL_KEY, None)
        return
    fields = list(dict.fromkeys(_get_field_name(item["loc"]) for item in exc.detail))
    # One item per bad element (a batch names thousands), and a `loc` can carry a caller's dict key: the first few,
    # redacted as `last_error` is, then how many more.
    named = ", ".join(fields[:_SHAPE_FIELDS_SHOWN]) + (
        f" and {len(fields) - _SHAPE_FIELDS_SHOWN} more" if len(fields) > _SHAPE_FIELDS_SHOWN else "")
    op[SHAPE_REFUSAL_KEY] = _redact(named) or "request"


#: The refused fields a `SHAPE_REFUSAL_KEY` stamp names, at most.
_SHAPE_FIELDS_SHOWN = 5


def _get_field_name(loc: object) -> str:
    """A 422 item's `loc` as a field name, a list index as `*` (`body.timeline_events.*.id`): the same field refused in
    another element, or in another letter, reads the same, so `probe outbox status` names it once."""
    if not isinstance(loc, (list, tuple)):
        return str(loc)
    return ".".join("*" if isinstance(part, int) and not isinstance(part, bool) else str(part) for part in loc)


def _stamp_waits_for_run(op: dict, exc: Exception) -> None:
    """Mark a write set aside because the deferred run it needs was refused with that run (`WAITS_FOR_RUN_KEY`), so
    the run's landing requeues it (`create_run.deliver_create`); any other failure clears it."""
    waits = getattr(exc, "waits_for_run", None)
    if isinstance(waits, str) and waits:
        op[WAITS_FOR_RUN_KEY] = waits
    else:
        op.pop(WAITS_FOR_RUN_KEY, None)
    if getattr(exc, "is_create_discarded", False):
        op[CREATE_DISCARDED_KEY] = True  # what it waits for was discarded: set aside for good (L-f)
    else:
        op.pop(CREATE_DISCARDED_KEY, None)


def _stamp_refused_status(op: dict, exc: Exception) -> None:
    """On an op others may wait for (a queued create, a manifest, a dataset's registration): the 4xx Probe refused it
    with (`REFUSED_STATUS_KEY`), else cleared. A transient failure, a key not kept or a create it waits for is not
    Probe refusing it, so what waits for it keeps waiting (review of #6849 B2; #6884 R23-4)."""
    is_registration = op.get("method") == "POST" and op.get("path") == REGISTRATIONS_PATH
    if not op.get(CREATES_KEY) and op.get("kind") not in ORDER_ONLY_KINDS and not is_registration:
        return
    # A `RunNeverCreated` names what it waits for (`waits_for_run`): set aside with that, not refused itself.
    if (_is_refused_for_good(exc) and not isinstance(exc, errors.KeyExpired)
            and not getattr(exc, "waits_for_run", None)):
        op[REFUSED_STATUS_KEY] = getattr(exc, "status", None) or 422
    else:
        op.pop(REFUSED_STATUS_KEY, None)


def _unlink_landed(path: Path) -> bool:
    """Remove a delivered op's file. False when it was already gone: what else takes queued files (a
    discard, a sync's drop) took it meanwhile and counted it on its producer, so the drain does not
    count it delivered too (G14)."""
    try:
        path.unlink()
    except FileNotFoundError:
        return False
    return True


class DrainSettleMixin:
    """Part of DrainPass: its methods run with `self` the DrainPass; fold_parts() copies them into DrainPass."""

    def _record_in_progress(self, progress: OpInProgress, lane: Any, op: dict | None = None) -> None:
        """Plan (g): the long op moved (or waits on the server) and saved where it is;
        nothing failed, so no attempt is charged."""
        if progress.retry_after is not None:
            # Waiting (server verifying, its own hash in the background, another upload
            # of the same bytes): this lane backs off, at least `retry_after`, growing.
            self.stalled[lane] = LaneStall(
                str(progress), progress.retry_after, wake_by=progress.wake_by
            )
        else:
            # A slice of parts went: that IS progress (the worker must not sleep to
            # another lane's backoff after it); the next pass takes the next slice.
            self.report.in_progress += 1
            self.report.progressed_runs.add(lane)
            self.report.note_run_progress(op, delivered=False)
            if lane is not None:
                self.held_runs.add(lane)

    def _record_server_storing(self, pending_points: int, retry_after: float | None, lane: Any, op: dict) -> None:
        """I15d: the server holds this run's close until its queued data is stored (503
        `data_pending`). Not a failure: no attempt charged, no stall clock; the lane waits the
        Retry-After, the run counts as moving, and its pending points reach the waiting finish()."""
        wait = float(retry_after or 1.0)
        self.stalled[lane] = LaneStall(SERVER_STORING_NOTE, wait, status=503, wake_by=wait)
        self.report.in_progress += 1
        self.report.progressed_runs.add(lane)
        self.report.note_run_progress(op, delivered=False)
        ref = op.get("run_ref")
        if isinstance(ref, str):
            self.report.server_storing[ref] = pending_points

    def _settle_landed(self, path: Path, op: dict, lane: Any, went_away: int) -> None:
        """A delivered op leaves the queue, durably, and is counted."""
        report = self.report
        if self.drain_hold.let_go != went_away and not path.exists():
            report.delivered += 1  # it landed; another drain settled its file
            report.progressed_runs.add(lane)
            report.note_run_progress(op, delivered=True)
            return
        removed = _unlink_landed(path)
        # fsync so a post-delivery crash cannot resurrect the op file and replay a write
        # the server already committed (codex: replay is at-least-once; keep the window
        # as small as disk semantics allow).
        fsync_directory(self.journal.ops_dir)
        if removed:
            self.count_delivered(op)
        report.delivered += 1
        report.progressed_runs.add(lane)
        report.note_run_progress(op, delivered=True)
        self.notify_delivered(op)
        self.settled_upload = self.settled_upload or op.get("kind") in BLOB_KINDS

    def _drop_untrue(self, path: Path, op: dict) -> None:
        """A write that says all of its run arrived, when that will not be true: it leaves the queue unsent."""
        _unlink_landed(path)
        fsync_directory(self.journal.ops_dir)
        self.report.note_run_progress(op, delivered=False)

    # -- settling -------------------------------------------------------------------------------
    def count_delivered(self, op: dict) -> None:
        """Credit one landed op to the producer that enqueued it. Runs AFTER the op file is gone
        (see ``note_delivered``) and never fails a delivery: accounting is diagnostics, the
        write already happened."""
        producer_id = op.get("producer_id")
        if not producer_id:
            return
        try:
            self.journal.note_delivered(producer_id)
        except Exception:  # noqa: BLE001 -- accounting must never break the drain
            pass

    def notify_delivered(self, op: dict) -> None:
        """Tell the observer, on the thread that asked for the pass: what it writes to may be that thread's alone."""
        on_delivered = self.options.on_delivered
        if on_delivered is None:
            return

        def notify() -> None:
            try:
                on_delivered(op.get("correlation"))
            except Exception:  # noqa: BLE001 -- observers cannot fail a committed delivery
                pass

        if not post_to_caller(notify):
            notify()

    def hold(self, lane: Any, ops: list, held: OpHeldHere) -> None:
        """Where every `OpHeldHere` lands, for a lone op or a batch: each op stays queued as
        it is and its run's later ops (its close) wait out the pass behind it. An op naming
        no run holds only itself. #2041 counts `credential_held` and its reasons here."""
        report = self.report
        if len(ops) == 1 and is_unsendable_here(ops[0][1], held, self.journal.dir) and keep_bytes(self.journal, *ops[0]):
            from ..... import analytics as _telemetry
            self._set_aside(*ops[0], held, lane, _telemetry.DiscardReason.AFTER_FINISH_NO_KEY)
            return
        if lane is not None:
            self.held_runs.add(lane)
        if isinstance(held, CredentialNotHere):
            # Not this drainer's to send (#2035): untouched, no attempt counted, nothing
            # dead-lettered, every op this drainer CAN send still goes. Its run's lane STALLS
            # as well as parks: a worker backs that run off and stays up instead of exiting
            # and being forked again on the next kick (#2041 round 3, MED-2).
            note = self.held_note = str(held)
            report.credential_held += len(ops)
            if held.is_scope_refused:
                self.scope_held_count += len(ops)
                self.scope_lanes.update(() if lane is None else (lane,))
            if held.permanent:
                report.permanently_held += len(ops)
            self.held_paths.update(item[0] for item in ops)
            if note not in report.held_reasons:
                report.held_reasons.append(note)
            if lane is not None:
                self.credential_lanes[lane] = self.credential_lanes.get(lane, False) or held.permanent
                was_refused = any(op.get("refused_for_scope") for _, op in ops)  # this very write, not only its key
                self.stalled[lane] = LaneStall(note, held=True, is_key_refused=held.is_key_refused or was_refused)
            elif isinstance(held, CredentialNotRead):
                # The home did not answer, not a credential this drainer lacks: with no run lane to back off, the
                # pass stops as a transient one does, so a worker looks again instead of leaving it queued.
                report.stopped_transient = True
                report.errors.append(note)
        log.debug("outbox: %d op(s) of run %s held: %s", len(ops), lane, held)

    def _hold_for_chat_project(self, lane: Any, session_id: str, why: str) -> None:
        """A run's create waits for its chat's project (daemon-files-runs B4), or an op of another lane waits for that
        run (a child's create, its upload): it stays queued as it is, no attempt charged, and its lane's later ops
        wait the pass behind it (counted in `chat_held`). Not a transient stop: a worker left with nothing else exits
        as an idle one does, and `probe session project set` wakes it (D20)."""
        report = self.report
        report.chat_held += 1
        report.chat_lanes[lane] = session_id
        report.errors.append(_redact(why))
        # Held for the pass (a waiter reads why); never backed off (`LaneBackoff.record`): a pass looks again.
        # Waiting by design only while the chat has no project: one set for another server or team needs a person.
        is_unset = session_marker.read_run_home(session_id) is None
        self.stalled[lane] = LaneStall(_redact(why), held=True, is_waiting_for_chat=is_unset)

    def _get_waited_chat(self, ref: Any) -> "str | None":
        """The chat whose project the run ``ref`` waits for, or None: held this pass already (`chat_lanes`), or its
        queued create, read from this pass's scan, is a `create_waiting_run` with no project fixed yet, or a child's
        create whose `local:` parent waits so, up the chain (`waiting_creates.get_waited_chat`). From the ops, not the
        pass's order: a child a `finish()` waits on is sent before its parent's create is tried. Only a lane's first
        create-kind op is the run's create: the walk stops there, never reading the run's other writes."""
        from ...ops.ops import RUN_CREATE_KINDS
        from ...ops.waiting_creates import get_waited_chat

        if not isinstance(ref, str) or not ref:
            return None
        if ref in self.report.chat_lanes:
            return self.report.chat_lanes[ref]

        def find_create(run_ref: str) -> "dict | None":
            return next((op for _, op in self.lanes.get(run_ref, ())
                         if isinstance(op, dict) and op.get("kind") in RUN_CREATE_KINDS), None)

        return get_waited_chat(ref, find_create)

    def mark_run_busy(self, lane: Any) -> None:
        """Another drain is sending ``lane`` (it let go of the drain lock for that run's
        upload, #3618): the run waits out this pass, its later ops with it. Not a failure:
        looked at again soon."""
        reason = f"another drain is sending the writes of run {lane}"
        self.stalled[lane] = LaneStall(reason, held=True, wake_by=_RUN_BUSY_RECHECK_SECONDS)
        self.report.busy_runs.add(lane)

    def settle_batch(self, batch: list, landed: list, failed: list, lane: Any) -> str:
        """Credit what a coalesced POST delivered, settle each op that did not land as if
        sent alone, and put the ops the batch never reached back in line for this pass."""
        journal = self.journal
        report = self.report
        removed = [item for item in landed if _unlink_landed(item[0])]
        if landed:
            # One fsync for the batch, as the single path does per op.
            fsync_directory(journal.ops_dir)
            for producer_id, count in _count_producers(removed).items():
                try:
                    journal.note_delivered(producer_id, count)
                except Exception:  # noqa: BLE001 -- accounting never breaks the drain
                    pass
            for _, landed_op in landed:
                report.delivered += 1
                report.note_run_progress(landed_op, delivered=True)
                self.notify_delivered(landed_op)
                landed_fp = _stamp_fingerprint(landed_op)
                if landed_fp is not None:
                    self.delivered_fps.add(landed_fp)
                    self.record_token_account(landed_op)
            report.progressed_runs.add(lane)
        settled = {item[0] for item in landed} | {item[0] for item, _ in failed}
        for item_path, _ in batch:
            if item_path not in settled:
                self.consumed.discard(item_path)
        for (failed_path, failed_op), exc in failed:
            if self.settle_failure(failed_path, failed_op, exc, lane) == "break":
                return "break"
        return "continue"

    def settle_window(self, items: list, landed: dict) -> dict:
        """Credit the uploads a window sent (`_prefetch_uploads`), now: each leaves the queue
        (one fsync for all) and is counted as the serial pass counts one. Returns what could
        not be settled (a receipt the server's answer cannot make) for the serial pass."""
        journal = self.journal
        report = self.report
        ops_of = {item_path: item_op for item_path, item_op in items}
        left: dict = {}
        gone: list = []
        for landed_path, result in landed.items():
            try:
                journal._save_delivery_receipt(ops_of[landed_path], result)
            except Exception:  # noqa: BLE001 -- settled by the serial pass, as before
                left[landed_path] = result
                continue
            removed = _unlink_landed(landed_path)
            self.consumed.add(landed_path)
            gone.append((landed_path, removed))
        if not gone:
            return left
        fsync_directory(journal.ops_dir)
        for landed_path, removed in gone:
            landed_op = ops_of[landed_path]
            journal._scan_forget(landed_path.name)
            if removed:
                self.count_delivered(landed_op)
            report.delivered += 1
            report.progressed_runs.add(_lane_of(landed_op))
            report.note_run_progress(landed_op, delivered=True)
            self.notify_delivered(landed_op)
            landed_fp = _stamp_fingerprint(landed_op)
            if landed_fp is not None:
                self.delivered_fps.add(landed_fp)
                self.record_token_account(landed_op)
        self.settled_upload = True
        return left

    def settle_failure(self, path: Path, op: dict, exc: Exception, lane: Any) -> str:
        """What one op's failure does to it and the pass: ``"continue"`` or ``"break"``. The
        single path and a coalesced batch (plan 1.2) both come here, so a merged op fails
        as it would alone."""
        report = self.report
        if getattr(exc, HAS_ROWS_BEHIND, False):
            self.held_runs.add(lane)  # its later rows are an op of their own now, which this pass did not read
        if isinstance(exc, UploadReplaced):
            return self._settle_replaced(path, op, exc, lane)
        if isinstance(exc, errors.RunWaitsForChatProject):
            report.chat_homes[exc.session_id] = exc.home_mark
            self._hold_for_chat_project(lane, exc.session_id, str(exc))
            return "continue"
        waited_chat = self._get_waited_chat(getattr(exc, "waits_for", None)) if isinstance(
            exc, errors.OfflineRunNotCreated) else None
        if waited_chat is not None:
            # It waits for a run that waits for its chat's project: so does this, on its own lane, never on a 30 s look
            # that keeps a worker up while nothing can land.
            self._hold_for_chat_project(lane, waited_chat, str(exc))
            return "continue"
        if isinstance(exc, errors.OfflineRunNotCreated):
            # A `local:` run's op ahead of its run: its create was refused, waits behind a transient stop, or is
            # another node's (T9.8). Not this op's fault: no attempt charged, it keeps its place. Only its run
            # waits: in the outbox itself, a run whose create was refused must not hold every other run's writes.
            report.stopped_transient = True
            report.errors.append(_redact(str(exc)))
            self.stalled[lane] = LaneStall(_redact(str(exc)), held=True, wake_by=LOCAL_RUN_RECHECK_SECONDS)
            return "continue"
        if getattr(exc, "offline", False):
            # An in-process drain of an offline run's own queue (`flush()`) meeting its refusing transport:
            # nothing can be sent from here; `probe sync` delivers it.
            report.stopped_transient = True
            report.errors.append(_redact(str(exc)))
            return "break"
        if isinstance(exc, errors.DeadlineExceeded):
            return self._settle_deadline(path, op, exc)
        if isinstance(exc, errors.TeamWriteSlowedError):
            from ...ops.slowed_mark import save_slowed_mark

            save_slowed_mark(self.journal.dir)  # at the 429, so a waiting finish() reads it (O5)
        pending_points = get_data_pending_points(exc)
        if pending_points is not None:
            self._record_server_storing(pending_points, getattr(exc, "retry_after", None), lane, op)
            return "continue"
        if self.options.on_error is not None:
            self.options.on_error(exc)
        if is_repeated_close(op, exc):
            # A past attempt's close of the status the run already ended with: nothing is lost (T3), so it leaves as
            # delivered, with no stall report (no "writes lost" email) and no loss on an open handle.
            self.report.repeated_closes += 1
            return self._settle_already_there(path, op, exc, lane)
        declined = find_declined_offer(op, exc)  # the run has its own words: said, never a loss
        is_superseded = declined is not None or (errors.names_stale_write_epoch(exc) and not _is_multipart(op))
        if is_superseded or isinstance(exc, StaffReportRefused):
            from ..... import analytics as _telemetry
            if declined is not None:
                record_outcomes(self.journal.dir, op, [declined])
            elif is_superseded:
                _send_superseded(op)
            return self._set_aside(path, op, exc, lane, _telemetry.DiscardReason.SUPERSEDED if is_superseded
                                   else _telemetry.DiscardReason.FEEDBACK_OFF)
        _stamp_trash_refusal(op, exc)
        _stamp_shape_refusal(op, exc)
        _stamp_waits_for_run(op, exc)
        _stamp_refused_status(op, exc)
        if is_run_token_ended(exc):
            mark_ended_token(op, exc)  # counted, hinted, never sent again by itself; `classify` makes it a dead letter
        if op.get(CREATE_DISCARDED_KEY):
            self._set_aside_own_waiters(op)
        verdict = classify(exc)
        if _relation_already_there(op, exc) or _is_paper_recorded(op, exc) or (
            verdict == "idempotent"
            and _attempts(op) > 0
            and not op.get("correlation")
            # A conflict letter sent again by itself: its 409 never landed (`_is_conflict_letter`).
            and not (is_auto_retry(op) and _is_conflict_letter(op))
        ):
            return self._settle_already_there(path, op, exc, lane)
        if is_after_finish(op) and is_refused_for_itself(exc, verdict) and keep_bytes(self.journal, path, op):
            from ..... import analytics as _telemetry
            return self._set_aside(path, op, exc, lane, _telemetry.DiscardReason.AFTER_FINISH)
        op["attempts"] = _attempts(op) + 1
        op["last_error"] = op["last_error"] if is_run_token_ended(exc) else _redact(f"{type(exc).__name__}: {exc}")
        # Sent: a rename's mark left on it (`outbox_rename._move_into_queue`) must never make a later refusal of it read
        # as a stopped rename's letter.
        op.pop(RENAME_PENDING_KEY, None)
        stamp_first_sent(op, exc)
        if verdict == "transient" and is_auto_retry(op):
            # An automatic retry is one attempt: back to failed/, never parked; a server down for
            # everyone still ends the pass, or a pass would try the whole due backlog. Before the
            # transient budget, which a letter that once spent it would spend again at once.
            self._move_to_failed(path, op, exc, lane, "permanent")
            return "break" if self._is_unreachable(exc) else "continue"
        verdict = self._apply_transient_budget(verdict, exc, op)
        if verdict == "auth":
            return self._settle_refusal(path, op, exc, lane)
        if verdict in ("permanent", "idempotent"):
            return self._move_to_failed(path, op, exc, lane, verdict)
        return self._hold_transient(path, op, exc, lane)

    def _set_aside_own_waiters(self, op: dict) -> None:
        """An op set aside for good because what it waits for was discarded makes nothing either: when others wait
        for it (a queued create, a manifest, a deferred run's create), it is recorded discarded and the letters
        waiting for it are set aside for good too, as a person's discard does (review of #6849 C). Under the append
        lock, which a person's retry and discard take to move letters."""
        from probe.foundation.durable.durable import file_lock
        from probe.sdk.delivery.ops.awaited import set_aside_waiters

        with file_lock(self.journal.append_lock):
            set_aside_waiters(self.journal, [op])

    def _settle_deadline(self, path: Path, op: dict, exc: Exception) -> str:
        """The CALLER's clock ran out (finish()'s close budget), not the op: nothing was
        learned about the server, so no error is recorded, the failure clock does not
        start, and the op keeps its place for the detached worker. Exception: when the
        request had fully left (`sent`) the server may have applied it, so the ATTEMPT
        is recorded; a replayed create whose 409 names `existing_id` is then read as
        its own earlier delivery, not a first-attempt conflict."""
        if getattr(exc, "sent", False):
            op["attempts"] = _attempts(op) + 1
            stamp_first_sent(op, exc)
            write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
            self.known[path.name] = _meta_of(op)  # the recount's cache follows
        self.report.deadline_reached = True
        return "break"

    def _set_aside(self, path: Path, op: dict, exc: Exception, lane: Any, reason: str) -> str:
        """Move a write the server refuses every time to discarded/ (kept, never sent), counted
        under ``reason`` (`DiscardReason`): a newer attempt owns its run (a past write epoch,
        #3629, T24), or it is a finished run's log copy nothing will send (B2; its bytes kept first,
        `keep_bytes`). As a dead letter it nagged every session start and `probe outbox retry` could
        never deliver it. Before the idempotent check: the heartbeat's stale-epoch refusal names
        `existing_id`. A run in the trash is NOT set aside here: an older SDK sharing this outbox
        reads its close from failed/ (`_stamp_trash_refusal`)."""
        op["attempts"] = _attempts(op) + 1
        if not is_run_token_ended(exc):  # `mark_ended_token` said what to do
            op["last_error"] = _redact(f"{type(exc).__name__}: {exc}")
        op.pop(RENAME_PENDING_KEY, None)  # sent: no stopped rename owns it, whatever refused it
        self.journal.mark_settled(op)  # with the op, before its credit: a restore takes it back
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        target = self.journal._discard_dir()
        target.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.replace(path, target / path.name)
        fsync_directory(target)
        fsync_directory(path.parent)
        self.journal.count_settled_undelivered([op])
        self.report.set_aside.setdefault(reason, DiscardCounts()).add(op)
        if not is_after_finish(op):
            if isinstance(op.get("run_ref"), str) and not is_script_offer(op):
                self.report.set_aside_refs.add(op["run_ref"])
        elif not isinstance(exc, CredentialNotHere) and not is_auto_retry(op):
            # Reported as any refused write, once, with its own error (`report_new_stalls`).
            self.report.dead_letter_records.append(
                make_dead_letter(op, error=str(op["last_error"]), reason=get_refusal_reason(exc), exc=exc))
        self.report.progressed_runs.add(lane)
        self.report.note_run_progress(op, delivered=False)
        self.settled_upload = self.settled_upload or op.get("kind") in BLOB_KINDS
        return "continue"

    def _settle_replaced(self, path: Path, op: dict, exc: UploadReplaced, lane: Any) -> str:
        """An older version of a big file, skipped for the newer one queued behind it (D1): kept in discarded/ with
        why, then its server upload aborted and staged link dropped (a crash between leaves a link `gc_staging`
        drops). Never a DELETE through an adopting login: the server sweeps that idle upload in 24 h (E6). No
        pointer row, no dead letter; counted in status.json's ``replaced``, not the "refused for good" banner (E7)."""
        mark_replaced(op, exc.newer_op_id)
        self.journal.mark_settled(op)
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        target = self.journal._discard_dir()
        target.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.replace(path, target / path.name)
        fsync_directory(target)
        fsync_directory(path.parent)
        self.journal.count_settled_undelivered([op])
        state = op.get("multipart") or {}
        fingerprint = _stamp_fingerprint(op)
        if fingerprint and self._is_possibly_adopted(fingerprint):
            state = {**state, "upload_id": None}
        try:
            multipart_storage("multipart").on_dead_letter(self.journal, self.choose_client, {**op, "multipart": state})
        except Exception:  # noqa: BLE001 -- cleanup never breaks the drain
            pass
        self.report.replaced += 1
        self.report.progressed_runs.add(lane)
        self.report.note_run_progress(op, delivered=False)
        return "continue"

    def _is_possibly_adopted(self, fingerprint: str) -> bool:
        """`is_adopted`, or True while the home cannot say (no DELETE through a login that may be adopting)."""
        try:
            return self.is_adopted(fingerprint)
        except CredentialNotHere:
            return True

    def _settle_already_there(self, path: Path, op: dict, exc: Exception, lane: Any) -> str:
        """A 409-with-existing_id on a RETRY plausibly names our own earlier
        half-delivered attempt. On a FIRST attempt it is a genuine natural-key conflict:
        treating it as success would silently discard the queued write (codex), so it
        falls to the permanent path. Exceptions: an edge that already exists, and a paper add sent
        with ``if_source_absent`` whose source is recorded (`_is_paper_recorded`), ARE the write done."""
        extra = sorted(k for k in ("reason", "meta", "provenance") if (op.get("body") or {}).get(k))
        if extra and _relation_already_there(op, exc):
            log.info("outbox: edge op %s already existed; its %s was not applied",
                     op.get("op_id"), ", ".join(extra))
        if op.get(CREATES_KEY) and getattr(exc, "existing_id", None):
            # An unkept key's create read as its own earlier delivery: what waits for it binds to that row (T9.13).
            from probe.sdk.delivery.ops.awaited import record_landing

            record_landing(self.journal, None, op, {"id": str(exc.existing_id)})
        removed = _unlink_landed(path)
        fsync_directory(self.journal.ops_dir)
        if removed:
            self.count_delivered(op)
        self.report.delivered += 1
        self.report.progressed_runs.add(lane)
        self.report.note_run_progress(op, delivered=True)
        self.notify_delivered(op)
        self.settled_upload = self.settled_upload or op.get("kind") in BLOB_KINDS
        return "continue"

    @staticmethod
    def _apply_transient_budget(verdict: str, exc: Exception, op: dict) -> str:
        """``"permanent"`` for a transient failure that has spent its patience, else ``verdict``. A failure that
        never reached the server is an outage, not this op's fault: it spends none and restarts the clock (B-5)."""
        if verdict == "transient" and getattr(exc, "unreachable", False):
            op.pop("first_failed_at", None)
            return verdict
        if (
            verdict == "transient"
            # This computer's workspace limit refused (e.g. it names a deleted workspace):
            # every op fails alike until a person runs `probe workspace limit`, so none may
            # run out of patience meanwhile. Ordinary lane backoff, never a hot loop.
            and not isinstance(exc, errors.WorkspaceLimitError)
            # A write the stall rule set aside goes back to held/, never to failed/ (R9); one its lane waits for
            # is given up, or a run's snapshot row would never say its code was not saved.
            and (not was_held(op) or is_lane_followed(op))
            # A finished run's log copy waits out any outage: nothing waits for it (B2).
            and not is_after_finish(op)
            and _failing_for_seconds(op, time.time()) >= _transient_budget_seconds()
            and op["attempts"] >= MIN_TRANSIENT_ATTEMPTS
        ):
            # Out of patience, not politeness. Parking is right for a blip and ruinous for a
            # permanent fault: the queue behind this op never moves and the run never closes.
            # Past the budget (WALL-CLOCK since the first failure, so no loop's poll rate
            # decides it, AND a floor of attempts, so one blip after a day asleep cannot
            # either) we stop calling it transient and let the permanent path record what it
            # can and move on.
            verdict = "permanent"
        return verdict

    def _settle_refusal(self, path: Path, op: dict, exc: Exception, lane: Any) -> str:
        """The API refused the op's credential: a stamped op stops that credential's writes for
        the pass, an unstamped one the whole queue."""
        from ....settings.key_refusal import credential_refused

        report, refused_fp = self.report, _stamp_fingerprint(op)
        is_scope_only = (
            refused_fp not in self.adopted_login
            and isinstance(exc, errors.ScopeError)
            and not credential_refused(403, str(exc))
        )
        if refused_fp in self.adopted_login:
            # Refused while going out with the ADOPTING login: what that login may do
            # says nothing about the credential that queued it (`op_refusal`).
            op["refused_via_adoption"] = True
        elif is_scope_only:
            # Sticky: a later 401 (token revoked) rewrites `last_error` and must not
            # erase that this write asked for more than its credential may do (`op_refusal`).
            op["refused_for_scope"] = True
            op.pop("refused_via_adoption", None)
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        self.known[path.name] = _meta_of(op)  # a hashed upload now has a size
        refused_context = op.get("context")
        if not report.auth_blocked:
            report.auth_status = getattr(exc, "status", None)
            report.auth_message = str(exc)
            report.auth_context = refused_context
        report.auth_blocked = True
        report.auth_refusals.append(
            {"status": getattr(exc, "status", None), "message": str(exc), "context": refused_context, "fingerprint": refused_fp}
        )
        report.errors.append(op["last_error"])
        if refused_fp is not None:
            # A stamped op names its credential, so only that credential's writes stop (#2041 review).
            self._note_refusal_fingerprint(refused_fp, is_scope_only=is_scope_only)
            self._note_job_key(refused_fp, refused_context, is_ingest=op_credential(op)[1])
            if lane is not None:
                self.stalled[lane] = LaneStall(op["last_error"], status=getattr(exc, "status", None))
            report.credential_refused += 1
            return "continue"
        report.queue_auth_stopped = True
        return "break"

    def _move_to_failed(self, path: Path, op: dict, exc: Exception, lane: Any, verdict: str) -> str:
        """A permanent failure: the op moves to failed/ (an upload keeps a reference row first,
        a multipart upload drops its staged bytes) and the queue flows on."""
        report = self.report
        retried = is_auto_retry(op)  # a dead letter sent again by itself, refused again
        # A big file set aside with its deferred run's refused create keeps its bytes (until 7 days after staging)
        # and records no pointer: the run's landing requeues it (#6897 R2; `multipart.list_letters_waiting_for_run`).
        # A discarded run's never lands, so its bytes go now (F1).
        is_waiting_upload = (_is_multipart(op) and bool(getattr(exc, "waits_for_run", None))
                             and not getattr(exc, "is_create_discarded", False))
        if (
            verdict == "permanent"
            and not is_waiting_upload
            and op.get("kind") in ("upload", "multipart_upload")
            and not op.get("correlation")
            # Recorded when it first failed: once per letter, not once per retry.
            and not retried
            # An adopted credential's refused upload: nothing may write for it with the
            # adopting login, a fallback row included.
            and not isinstance(exc, (CredentialBlocked, AdoptedRouteRefused))
            # Its token ended: a reference row would go with the same token and be refused too.
            and not is_run_token_ended(exc)
            # A name Probe refuses can never be stored, a reference under it neither: no second request, no
            # second letter (T2). Only the name: a valid one refused for another field keeps its reference.
            and get_name_refusal(get_artifact_name(op)) is None
        ):
            self._record_fallback_row(op)
        if _is_multipart(op) and _is_refused_for_good(exc) and not is_waiting_upload:
            # Plan (g): a multipart upload the server refused (a 4xx) keeps no bytes. One that ran out of
            # transient patience keeps them for `probe outbox retry` (B-5), as does one refused on the adopted
            # route, for a retry with its own credential (never aborted with the adopting login: a DELETE).
            # Otherwise its staged copy goes and the server's upload is aborted (the server sweeps an idle one).
            try:
                multipart_storage("multipart").on_dead_letter(self.journal, self.choose_client, op)
            except Exception:  # noqa: BLE001 -- cleanup never breaks the drain
                pass
        if verdict == "idempotent":
            # A first-attempt 409 naming `existing_id`: kept on the letter, which a later failure's
            # `last_error` does not overwrite (`_is_conflict_letter`).
            op[CONFLICT_KEY] = True
        now = time.time()
        stamp_dead_letter(op, now)  # its automatic retry's backoff starts now
        # Refused for data not landed yet (T19): counted once its retries give up, not now (`defer_data_loss`).
        is_deferred = not retried and defer_data_loss(op, exc, now)
        if op.get(PAGE_REFUSAL_KEY) or op.get(SHAPE_REFUSAL_KEY):
            # Refused for how it is written, after a data refusal deferred it: never counted as lost (T21).
            op.pop(COUNT_AT_GIVE_UP_KEY, None)
        # Update in place, then MOVE atomically: writing a failed/ copy before unlinking
        # the original leaves the op in both queues across a crash (codex).
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        # A multipart op dead-letters into its own queue's failed/, never the shared one,
        # where an older release's `probe outbox retry` would move it into ops/ for a
        # worker that cannot send it.
        failed_dir = path.parent.parent / "failed" if _is_multipart(op) else self.journal.failed_dir
        failed_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.replace(path, failed_dir / path.name)
        remember_failed_run(failed_dir / path.name, op)
        fsync_directory(failed_dir)
        fsync_directory(path.parent)
        report.progressed_runs.add(lane)
        report.note_run_progress(op, delivered=False)
        report.errors.append(op["last_error"])
        record = make_dead_letter(op, error=str(op["last_error"]), reason=get_refusal_reason(exc), exc=exc)
        if retried or is_deferred:
            # Its loss was counted when it first failed (telemetry, the stall report, a training
            # process's warning), or waits for its retries to give up: kept for `probe outbox status`.
            record[RETRIED_KEY] = True
            report.retried_letter_records.append(record)
        else:
            report.dead_lettered += 1
            report.dead_letter_records.append(record)
        self.settled_upload = self.settled_upload or op.get("kind") in BLOB_KINDS
        return "continue"

    def _set_best_effort_aside(
        self, path: Path, op: dict, lane: Any, *, cause: HeldCause | None = None
    ) -> bool:
        with holding_run_lock(self.journal, lane) as locked:
            if not locked:
                return False
            if hold_op(path, op, cause=cause or HeldCause.STALLED, retry_seconds=best_effort_retry(op)) is None:
                return False
        self.report.note_run_progress(op, delivered=False)
        return True

    def _hold_again(self, path: Path, op: dict, lane: Any) -> bool:
        """Set a write let out of held/ aside again: a metric, step or upload alone (the rest of
        its run goes on), anything else by holding its run's lane, so nothing passes it."""
        if not is_set_aside_alone(op):
            return self._hold_lane(path, op, lane)
        with holding_run_lock(self.journal, lane) as locked:
            if not locked or hold_op(path, op, cause=HeldCause.STALLED) is None:
                return False
        self.report.note_run_progress(op, delivered=False)
        return True

    def _hold_lane(self, path: Path, op: dict, lane: Any) -> bool:
        """Hold ``op``'s lane in place, for this pass too."""
        if lane is None or not hold_lane(
            self.journal.dir, lane, path, run_ref=op.get("run_ref"), error=op.get("last_error")
        ):
            return False
        self.held_lanes.add(lane)
        return True

    def _record_fallback_row(self, op: dict) -> None:
        """A permanently rejected UPLOAD must still leave a record. The sync path degrades
        to a reference artifact (`meta.upload = "failed"`), which `check_run` counts as
        a capture gap. The drainer had no such path: a rejected queued upload left NO
        artifact row, only an outbox dead letter nobody reads. A capability regression
        inside the async upload, closed BEFORE uploads may be queued at all."""
        # BUILDING the fallback client resolves credentials, which can itself fail
        # (always, for an unroutable endpoint). Evaluated bare as an argument it
        # raised out of this `except`, the loop and drain(), stranding every op
        # behind it: the wedge the permanent verdict exists to remove. A fallback may
        # never break the drain.
        try:
            fallback = self.choose_client(op.get("context"))
        except Exception:
            fallback = None
        with _delivery_scope(op):
            recorded = fallback is not None and _record_upload_fallback(
                self.journal, fallback, op
            )
        if recorded:
            # THE FALLBACK IS THE RESOLUTION, so this op stops holding the run open.
            # The sync upload path degrades to exactly this row and leaves no failure
            # state; a queued upload reaching the same end must not be why
            # `Run.finish` refuses to close. The dead letter is still written (the
            # audit trail `probe outbox status` shows), no longer counting as
            # blocking (`Run._queued_ops`).
            op["blocking"] = False
            return
        shaped = None if self.journal.receipt_enabled else _upload_fallback_request(op)
        if shaped is not None:
            # No answer now (a multipart copy past its 7-day TTL fails before any request, often offline): the row
            # is queued in the run's lane, as `settle_for_close` queues one, never lost with the bytes (C-11).
            try:
                row = self.journal._base_op("http", op.get("run_ref"), path=shaped[0])
                # Sent as the upload would have been: its credential, attribution and surface, not this drain's.
                row.update(context=op.get("context"), attribution=op.get("attribution", row["attribution"]))
                for key in ("agent_session", "event_at", "write_origin", "surface", "keep_secrets", UPLOADER_SESSION_KEY):
                    if key in op:
                        row[key] = op[key]
                    else:
                        row.pop(key, None)
                row.update({"method": "POST", "path": shaped[0], "body": shaped[1]})
                self.journal._append(row)
                op["blocking"] = False
            except Exception:  # noqa: BLE001 -- the dead letter still names the file
                pass

    def _is_unreachable(self, exc: Exception) -> bool:
        """Whether ``exc`` says nobody's op can land, so the pass stops (`report.unreachable`)."""
        if getattr(exc, "unreachable", False):
            self.report.unreachable = True  # nobody's op can land: stop the pass, as before lanes
            self.report.retired_here = self.report.retired_here or getattr(exc, "retired_here", None)
            return True
        if (
            isinstance(exc, errors.TransportError)
            and getattr(exc, "status", None) is None
            and not isinstance(exc, errors.DeadlineExceeded)
        ):
            # Sent, and no answer came. Once may be this op; twice in one pass is a server
            # that accepts and hangs, and trying every run's head would hold the drain lock
            # (`finish()` waits on it) for one read timeout per run (review of #2051).
            self.lost_responses += 1
            if self.lost_responses >= 2:
                self.report.unreachable = True
                return True
        return False

    def _hold_transient(self, path: Path, op: dict, exc: Exception, lane: Any) -> str:
        """Transient: park in place, order preserved; its run waits, or the pass ends when the
        server is unreachable for everyone."""
        report = self.report
        if not was_held(op):
            # Evidence its server is down (I14); a let-out write failing again is not: it may be
            # the one bad write, and counting it would let it out again at every landing.
            report.failing_servers.add(get_server_key(op))
        write_text_atomic(path, json.dumps(op, indent=2) + "\n", mode=0o600)
        self.known[path.name] = _meta_of(op)  # a hashed upload now has a size
        report.stopped_transient = True
        report.errors.append(op["last_error"])
        retry_after = getattr(exc, "retry_after", None)
        if retry_after is not None:
            report.retry_after = max(report.retry_after or 0.0, float(retry_after))
        if self._is_unreachable(exc):
            return "break"
        if (
            self.options.set_best_effort_aside
            and is_best_effort(op)
            and not self.journal.receipt_enabled
            and (self._hold_lane if is_lane_followed(op) else self._set_best_effort_aside)(path, op, lane)
        ):
            # Best-effort (lineage, captured outputs, the exit event): never holds its run's line,
            # its close included. Aside at once (a code diff with its row), tried again in a minute, doubling (R9).
            report.held_again += 1
            return "continue"
        if was_held(op) and not self.journal.receipt_enabled and self._hold_again(path, op, lane):
            # Let out of held/ and still failing: straight back for another hour, not another
            # stall window (R9).
            report.held_again += 1
            return "continue"
        self.stalled[lane] = LaneStall(
            op["last_error"], retry_after, getattr(exc, "status", None), failing=True, path=path,
            is_busy=is_write_busy(exc),
        )
        return "continue"
from probe.sdk.delivery.journal.row_log.row_ops import HAS_ROWS_BEHIND  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.adoption import AdoptedRouteRefused  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.report import CredentialNotRead  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.report import CredentialNotHere  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.report import LaneStall, OpHeldHere, OpInProgress, StaffReportRefused, UploadReplaced, mark_replaced  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _attempts  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ingest_queue import get_data_pending_points  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.coalesce import _count_producers  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handler import _delivery_scope  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import CONFLICT_KEY, _relation_already_there, _is_conflict_letter, _is_paper_recorded  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import _PERMANENT_STATUSES, _TRANSIENT_STATUSES  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import _failing_for_seconds  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _is_multipart, is_repeated_close  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _lane_of  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _meta_of  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handler import _upload_fallback_request  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handler import _record_upload_fallback  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.discards import DiscardCounts, TRASH_REFUSAL_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import _redact  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.drain.credentials import _stamp_fingerprint, op_credential  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import _transient_budget_seconds  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import classify  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.classify import is_write_busy  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.journal import log  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.op_handler import multipart_storage  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.held import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    HeldCause,
    best_effort_retry,
    get_server_key,
    hold_lane,
    hold_op,
    is_best_effort,
    is_lane_followed,
    is_set_aside_alone,
    was_held,
)
from probe.sdk.delivery.outbox.drain.lock import holding_run_lock  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.failed_runs import remember_failed_run  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.dead_letters import (  # noqa: E402 -- pieces need each other; the front door loads this one first
    DEAD_LETTER_ERROR_CHARS as _DEAD_LETTER_ERROR_CHARS,  # noqa: F401 -- the journal front door re-exports it
    get_refusal_reason,
    make_dead_letter,
)
from probe.sdk.delivery.journal.failures.auto_retries import COUNT_AT_GIVE_UP_KEY, RETRIED_KEY, defer_data_loss, is_auto_retry, stamp_dead_letter  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import FIRST_SENT_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import ORDER_ONLY_KINDS, REFUSED_STATUS_KEY, REGISTRATIONS_PATH  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import CREATE_DISCARDED_KEY, CREATES_KEY, PAGE_REFUSAL_KEY, SHAPE_REFUSAL_KEY, WAITS_FOR_RUN_KEY  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import RENAME_PENDING_KEY, is_after_finish  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.after_finish import is_refused_for_itself, is_unsendable_here, keep_bytes  # noqa: E402 -- pieces need each other; the front door loads this one first
