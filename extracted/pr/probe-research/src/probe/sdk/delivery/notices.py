"""DeliveryNoticesMixin, Client's methods: poll and report what the drain delivered, dropped or was
refused, in plain lines."""

from __future__ import annotations
import errno
import os
import threading
import uuid
from collections import Counter
from pathlib import Path
from typing import Any
from ...foundation.compat.compat import StrEnum
from ...foundation.durable.durable import AppendLockBusy
from ...foundation.request_identity.surface import Surface
from ...foundation.safe_warn import safe_warn as _diagnostics
from .. import errors
from .journal.journal import Journal, take_folder_rebuilds
from ..answer_records.patch_outcomes import warn_recorded_outcomes
from ..artifact.kept_coordinates import warn_recorded_kept
from ..keep_secrets import warn_recorded_hidden
from .ops.ignored_points import warn_recorded_ignored
from .status_fields import StatusField, get_oldest_awaited
from .journal.failures.dead_letters import cap_causes, count_cause, get_refusal_reason, make_dead_letter

# Eager, not lazy (review of #2056): first importing a module during
# interpreter finalization made an uncaught Ctrl-C exit 1 instead of
# re-raising SIGINT (observed on 3.12; pre-importing fixes it).
# `_report_delivery` below used to do this import lazily, right there in the
# finalizer -- which is exactly the first-import-at-exit case that trips it.
# Importing it here, at ordinary module load time (well before any close can
# run), keeps the module already imported by the time exit teardown starts.
from probe import analytics as _telemetry
from probe.generated.units import SECONDS_PER_MINUTE

#: A dead-letter record's flag for a refusal of what the caller sent (`settle`'s record) -> the
#: `sdk.delivery.summary` count of it, spelled as `outbox.drained` spells it.
_CALLER_REFUSALS = {
    "no_such_run": "dead_lettered_no_such_run",
    "invalid_request": "dead_lettered_invalid_request",
    "in_trash": "dead_lettered_in_trash",
}


class DropCause(StrEnum):
    """Why a write never reached the outbox: `sdk.delivery.summary.dropped_by_cause`'s keys (alerts 12-07 T3)."""

    APPEND_LOCK_BUSY = "append_lock_busy"
    BACKLOG_FULL = "backlog_full"
    OUT_OF_SPACE = "out_of_space"
    STATE_DIR_UNWRITABLE = "state_dir_unwritable"
    UNINSTALLED = "uninstalled"
    READ_ONLY_SEAT = "read_only_seat"
    OTHER = "other"


#: `_say_team_slowed`'s claim-and-say, one step across threads and clients; held for no file read.
_SLOWED_LOCK = threading.RLock()
#: The queues this process already said were slowed: two clients of one queue say it once.
_SLOWED_SAID: set[str] = set()


def _reset_slowed_lock() -> None:
    """A forked child's lock: one held by another thread at the fork is never released there."""
    global _SLOWED_LOCK
    _SLOWED_LOCK = threading.RLock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_slowed_lock)

#: The notice when the server slows the team's metric writes (`errors.TeamWriteSlowedError`, team-metric-guard O5).
SLOWED_WORDS = (
    "Probe is slowing this team's metric writes (it holds a very large amount of metric data); points will wait "
    "and may be dropped if logging stays this fast"
)


def is_team_slowed(status: dict) -> bool:
    """Whether the last drain pass of this queue (or a delivery queue it folds in) was told to slow down."""
    marker = f"{errors.TeamWriteSlowedError.__name__}:"
    return any(
        str(status.get(field) or "").startswith(marker)
        for field in (StatusField.LAST_ERROR, StatusField.DELIVERY_LAST_ERROR)
    )


#: Each cause in plain words, for the summary's `cause` the Data-loss alert shows (never the slug).
DROP_WORDS = {
    DropCause.APPEND_LOCK_BUSY: "another process held the local queue's lock too long",
    DropCause.BACKLOG_FULL: "the local queue was full",
    DropCause.OUT_OF_SPACE: "the disk was full",
    DropCause.STATE_DIR_UNWRITABLE: "Probe's local folder could not be written",
    DropCause.UNINSTALLED: "Probe was uninstalled while the run was writing",
    DropCause.READ_ONLY_SEAT: "your seat on the team is read-only",
    DropCause.OTHER: "the local queue raised an unexpected error",
}

#: What to do about each cause, after its `DROP_WORDS` in the drop warning (D5); "" when nothing helps.
DROP_NEXT_STEPS = {
    DropCause.APPEND_LOCK_BUSY: "if the outbox is on a shared drive such as NFS, point Probe at a local disk "
                                "(PROBE_OUTBOX_DIR)",
    DropCause.BACKLOG_FULL: "see `probe outbox status` for why it is not sending",
    DropCause.OUT_OF_SPACE: "free disk space next to the outbox",
    DropCause.STATE_DIR_UNWRITABLE: "make the outbox folder writable, or point Probe at one that is (PROBE_OUTBOX_DIR)",
    DropCause.UNINSTALLED: "",
    DropCause.READ_ONLY_SEAT: "ask an owner of the team to change your seat",
    DropCause.OTHER: "see `probe outbox status`, and tell Probe if it keeps happening",
}

#: Errors the drop warning words apart from their counted cause, as (words, next step): the counted cause stays one
#: of `DropCause`, the summary's and the Data-loss alert's keys.
_HUNG_MOUNT_ADVICE = ("the outbox's folder stopped answering (a network mount?)",
                      "point Probe at a local disk (PROBE_OUTBOX_DIR)")
_UNREADABLE_FILE_ADVICE = ("the file to upload could not be read", "check it exists and is readable")


def get_drop_advice(error: BaseException, cause: DropCause) -> tuple[str, str]:
    """The drop warning's words and next step for ``error``: a hung mount (counted as a busy lock) and an unreadable
    upload source (counted as `other`) get their own; any other error, its ``cause``'s."""
    from .journal.hung_mount import OutboxNotAnswering
    from ..secret_gate import SourceUnreadable

    if isinstance(error, OutboxNotAnswering):
        return _HUNG_MOUNT_ADVICE
    if isinstance(error, SourceUnreadable):
        return _UNREADABLE_FILE_ADVICE
    return (DROP_WORDS.get(cause, DROP_WORDS[DropCause.OTHER]),
            DROP_NEXT_STEPS.get(cause, DROP_NEXT_STEPS[DropCause.OTHER]))


def get_drop_words(dropped_by_cause: dict[str, int]) -> str | None:
    """`412 writes dropped: the local queue was full`, the most frequent cause first, at most two."""
    ranked = sorted(dropped_by_cause.items(), key=lambda item: (-item[1], item[0]))[:2]
    words = [
        f"{n:,} {'write' if n == 1 else 'writes'} dropped: {DROP_WORDS.get(cause, DROP_WORDS[DropCause.OTHER])}"
        for cause, n in ranked
    ]
    return "; ".join(words) or None


#: What a write refused for a read-only seat says, and how its drop is told apart (`get_drop_cause`).
READ_ONLY_SEAT_TEXT = "nothing is recorded"

_OUT_OF_SPACE = {code for code in (errno.ENOSPC, getattr(errno, "EDQUOT", None)) if code is not None}
_UNWRITABLE = {errno.EACCES, errno.EROFS, errno.EPERM}


def get_drop_cause(error: BaseException) -> DropCause:
    """The cause of one drop, from what the outbox raised (`OutboxFull` says "outbox full" or "low disk")."""
    from .journal.headroom import OutboxFull

    if isinstance(error, AppendLockBusy):
        return DropCause.APPEND_LOCK_BUSY
    if isinstance(error, OutboxFull):
        return DropCause.OUT_OF_SPACE if str(error).startswith("low disk") else DropCause.BACKLOG_FULL
    code = getattr(error, "errno", None)
    if code in _OUT_OF_SPACE:
        return DropCause.OUT_OF_SPACE
    if code == errno.ENOENT and "uninstalled" in str(error):  # `append._refuse_after_removal`
        return DropCause.UNINSTALLED
    if code == errno.EPERM and READ_ONLY_SEAT_TEXT in str(error):  # `Delivery.refuse_read_only_seat`
        return DropCause.READ_ONLY_SEAT
    if code in _UNWRITABLE:
        return DropCause.STATE_DIR_UNWRITABLE
    return DropCause.OTHER


#: Writes dropped before the outbox on each thread, any client's (`get_thread_drop_count`).
_thread_drops = threading.local()


def get_thread_drop_count() -> int:
    """How many writes this thread has dropped before the outbox so far. A caller diffs it across its own write:
    `dropped_writes` also counts other threads' drops (review of #6875 fix round 2, L3)."""
    return getattr(_thread_drops, "count", 0)


def _get_run_id(run_ref: object) -> str | None:
    """A run ref as a run id, or None: only an id goes on the summary, never a name."""
    try:
        return str(uuid.UUID(str(run_ref)))
    except ValueError:
        return None


def _age_seconds(stamp: object) -> int | None:
    """Seconds since an ISO timestamp from status.json, or None."""
    if not stamp:
        return None
    try:
        from datetime import datetime, timezone

        then = datetime.fromisoformat(str(stamp))
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        return max(0, int((datetime.now(timezone.utc) - then).total_seconds()))
    except (TypeError, ValueError):
        return None


def _minutes_since(stamp: object) -> int | None:
    try:
        from datetime import datetime, timezone

        then = datetime.fromisoformat(str(stamp))
        if then.tzinfo is None:
            then = then.replace(tzinfo=timezone.utc)
        return max(0, int((datetime.now(timezone.utc) - then).total_seconds() // SECONDS_PER_MINUTE))
    except (TypeError, ValueError):
        return None


class DeliveryNoticesMixin:
    """Part of Client: its methods run with `self` the Client; compose() folds them into Client."""

    def _init_delivery_notices(self) -> None:
        """The baseline the delivery poller compares against (plan 1.7): what
        was already dead-lettered or auth-blocked before this client existed
        is not news."""
        from .journal.paths import _rank_suffix
        from ...foundation.safe_warn.safe_warn import DeliveryNotices

        try:
            suffix = _rank_suffix()
        except Exception:  # noqa: BLE001
            suffix = None
        self._notices = DeliveryNotices(prefix=f"probe[{suffix}]" if suffix else "probe")
        self._notice_polled_at = self._notices.clock()
        self._my_runs: set[str] = set()
        try:
            status = Journal.read_status(self.journal.dir, should_follow_pause=False) or {}
            recent = self.journal.recent_dead_letters()
        except Exception:  # noqa: BLE001
            status, recent = {}, []
        self._dead_seen = {str(entry.get("op_id")) for entry in recent}
        self._failed_seen = int(status.get(StatusField.FAILED) or 0)
        self._auth_seen = self._auth_blocked_since(status)
        self._auth_block_started(self._auth_seen)
        self._pending_seen = int(status.get(StatusField.PENDING) or 0)
        #: The queues' slow-down marks now: an older one is not news; a newer one is said once (`_say_team_slowed`).
        self._slowed_seen = self._load_slowed_marks()
        self._has_said_slowed = False
        self._delivered_seen = self._own_delivered()
        # Plan 1.12: what this process's delivery report counts, and what its
        # last report already said (the report carries deltas).
        self._attempted_writes = 0
        self._dead_lettered_mine = 0
        self._dead_lettered_by_status: dict[str, int] = {}
        #: How many of those the server refused for what the caller sent (the dead-letter
        #: record's flags, as `outbox.drained` counts them), so the loss alert can excuse them.
        self._dead_lettered_caller = dict.fromkeys(_CALLER_REFUSALS, 0)
        #: Each of those by cause (`dead_letters.get_cause_key`), sent capped (B3).
        self._dead_lettered_by_cause: dict[str, int] = {}
        #: Drops by `DropCause` and by run id, and dead letters by run id: the summary names a run and a cause.
        self._dropped_by_cause: Counter[str] = Counter()
        self._dropped_by_run: Counter[str] = Counter()
        self._lost_by_run: Counter[str] = Counter()
        self._last_status: dict = {}
        self._reported: dict = {}
        self._reported_at = self._notice_polled_at

    def _auth_blocked_since(self, status: dict) -> str | None:
        """When delivery of this client's writes was last refused (401/403),
        or None: the queue-wide block, or THIS client's credential among the
        ones a drain set aside (`journal.auth_blocked_since`)."""
        from .journal.status_file import auth_blocked_since

        mine = set(self.__dict__.get("_credential_fingerprints") or ())
        mine |= set(self.__dict__.get("_ingest_fingerprints") or ())
        return auth_blocked_since(status, mine)

    def _auth_block_started(self, blocked: str | None) -> str | None:
        """When the current, unbroken block began, as far as this client has
        seen: the first `_auth_blocked_since` stamp of it. A drain rewrites
        that stamp at every refusal (the credential cooldown counts from the
        latest), so "stopped for N min" read from it always said 0-5 min."""
        if not blocked:
            self._auth_first = None
            return None
        first = self.__dict__.get("_auth_first")
        if first is None:
            self._auth_first = first = blocked
        return first

    def _own_delivered(self) -> int | None:
        """How many of this client's queued writes have landed so far (its
        producer record, one small file), or None without a producer."""
        producer_id = getattr(self.journal, "_producer_id", None)
        if not producer_id:
            return None
        try:
            record = self.journal._read_producer_locked(producer_id)
            return int(record.get("delivered") or 0)
        except Exception:  # noqa: BLE001
            return None

    def _note_drop(self, detail: str, error: BaseException, cause: DropCause) -> None:
        """One dropped write, through the rate-limited notices (plan 1.7), said with its next step (D5)."""
        words, next_step = get_drop_advice(error, cause)
        notices = getattr(self, "_notices", None)
        if notices is None:  # a Client built without __init__ (a test double)
            said = f"{words}; {next_step}" if next_step else words
            _diagnostics.warn(f"probe: dropped a write before it reached the outbox: {detail}: {said}")
            return
        notices.note(notices.DROP, "{n} write(s) dropped before they reached the outbox",
                     detail=detail, cause=words, next_step=next_step)

    @property
    def lost_writes(self) -> int:
        """This process's writes lost so far: dropped before the outbox, or refused for good (a dead letter)."""
        return int(getattr(self, "dropped_writes", 0)) + int(getattr(self, "_dead_lettered_mine", 0))

    def _count_dead_letter(self, entry: dict) -> None:
        """One of this process's writes lost for good, in the counts `sdk.delivery.summary` sends."""
        self._dead_lettered_mine += 1
        code = str(entry.get("status") or "none")
        self._dead_lettered_by_status[code] = self._dead_lettered_by_status.get(code, 0) + 1
        for flag in _CALLER_REFUSALS:
            self._dead_lettered_caller[flag] += bool(entry.get(flag))
        count_cause(self.__dict__.setdefault("_dead_lettered_by_cause", {}), entry)
        self._count_lost_run(entry.get("run_ref"))

    def _count_drop_cause(self, cause: DropCause, run_ref: object, call: Any = None) -> None:
        """One write dropped before the outbox, by cause and run (alerts 12-07 T3), on this thread's count and on
        the call that made it (``call``: its `CallWrites`, default the enclosing block)."""
        from .sender.call_writes import WriteOutcome, count_call_write, get_call_writes

        call = call if call is not None else get_call_writes()
        if call is not None:
            call.drop_cause = str(cause)
        count_call_write(WriteOutcome.DROPPED, call)
        _thread_drops.count = get_thread_drop_count() + 1
        self.__dict__.setdefault("_dropped_by_cause", Counter())[str(cause)] += 1
        self._count_lost_run(run_ref, "_dropped_by_run")

    def _count_lost_run(self, run_ref: object, counter: str = "_lost_by_run") -> None:
        """A drop counts on its own (`_dropped_by_run`), so the summary's run is the one its drop `cause` is about."""
        run_id = _get_run_id(run_ref)
        if run_id is not None:
            self.__dict__.setdefault(counter, Counter())[run_id] += 1

    def _record_set_aside(self, entry: dict, method: str, path: str) -> None:
        """A write this process set aside itself (`QueuedSink.set_aside`): lost until a person retries it,
        so counted as a dead letter now, and not again when the poll reads its letter. Said with what to
        do in the notice's own fix (`SET_ASIDE`); the detail is only which write, so no cut drops it."""
        from .sender.call_writes import WriteOutcome, count_call_write

        count_call_write(WriteOutcome.REFUSED)  # not resent: this call's write is not taken
        try:
            self.__dict__.setdefault("_set_aside_ids", set()).add(str(entry.get("op_id")))
            self._count_dead_letter(entry)
            notices = self._notices
            notices.note(
                notices.SET_ASIDE,
                "{n} of this process's writes may already be in Probe and were kept, not resent",
                detail=f"op {entry.get('op_id')}: {method} {path}"[:200],
            )
        except Exception:  # noqa: BLE001 -- a notice may never break a write
            pass

    def _record_refused_write(self, op: dict, exc: BaseException) -> None:
        """A write the journal refused for good before queueing it (`errors.ForeignRunWrite`): lost
        as a dead letter is, so counted and said as one, never as a full outbox's drop, and on the call that made it."""
        from .sender.call_writes import WriteOutcome, count_call_write

        count_call_write(WriteOutcome.REFUSED)
        try:
            entry = make_dead_letter(op, error=str(exc), reason=get_refusal_reason(exc), exc=exc)
            self._count_dead_letter(entry)
            notices = self._notices
            notices.note(
                notices.REFUSED,
                "{n} of this process's writes were refused before they were queued",
                detail=str(exc)[:200],
            )
        except Exception:  # noqa: BLE001 -- a notice may never break a write
            pass

    def _poll_delivery(self, *, force: bool = False) -> None:
        """Say, in THIS process, when this process's writes are in trouble:
        dead letters of its own runs, an auth block, a queue stalled for 10
        minutes. At most one status.json read per `NOTICE_POLL_SECONDS`.
        Never raises. Not for a queue only `probe sync` drains (an offline run,
        plan 2.12): nothing delivers it by design, so "stalled" would be noise."""
        if getattr(self, "_drains_by_hand", False):
            return
        try:
            now = self._notices.clock()
            if not force and now - self._notice_polled_at < self.NOTICE_POLL_SECONDS:
                return
            self._notice_polled_at = now
            status = Journal.read_status(self.journal.dir, should_follow_pause=False) or {}
            notices = self._notices
            recent = self.journal.recent_dead_letters()
            new = [e for e in recent if str(e.get("op_id")) not in self._dead_seen]
            # A letter sent again by itself and refused again (`auto_retries.RETRIED_KEY`) was
            # counted when it first failed: not this process's loss again, yet it still accounts
            # for its own place in the failed count (`unnamed`).
            set_aside = getattr(self, "_set_aside_ids", ())
            fresh = [e for e in new if not e.get("retried") and str(e.get("op_id")) not in set_aside]
            self._dead_seen = {str(e.get("op_id")) for e in recent}
            mine = [e for e in fresh if e.get("run_ref") in self._my_runs]
            for entry in mine:
                self._count_dead_letter(entry)
            self._last_status = status
            if mine:
                notices.note(
                    notices.DEAD_LETTER,
                    "{n} of this process's writes were permanently rejected by the "
                    "server (dead-lettered)",
                    count=len(mine),
                    detail=str(mine[-1].get("error") or "")[:200] or None,
                )
            # Dead letters no status entry accounts for were written by a worker
            # that predates 1.7 (it names no runs): the machine's, said so.
            failed = int(status.get(StatusField.FAILED) or 0)
            unnamed = failed - self._failed_seen - len(new)
            if unnamed > 0:
                notices.note(
                    notices.DEAD_LETTER,
                    "{n} write(s) in this machine's outbox were dead-lettered",
                    count=unnamed,
                )
            self._failed_seen = failed
            blocked = self._auth_blocked_since(status)
            started = self._auth_block_started(blocked)
            if blocked and blocked != self._auth_seen:
                # The elapsed time is in the text: Python's default warning
                # filter shows an identical message from one place only once,
                # so a reminder that never changed never repeated (review of
                # #2055).
                minutes = _minutes_since(started)
                notices.note(
                    notices.AUTH_BLOCK,
                    "delivery has been stopped"
                    + (f" for {minutes} min" if minutes is not None else "")
                    + f": the server refused this machine's credential (401/403) since {started}",
                )
            oldest = get_oldest_awaited(status)
            pending = int(status.get(StatusField.PENDING) or 0)
            # Progress since the last look -- this client's writes landing, or
            # the queue shrinking -- means a drain is working through it, if
            # slowly (a long recovery pass after an outage), not stalled
            # (review of #2055).
            delivered = self._own_delivered()
            progressed = (
                delivered is not None
                and self._delivered_seen is not None
                and delivered > self._delivered_seen
            ) or pending < self._pending_seen
            self._delivered_seen, self._pending_seen = delivered, pending
            if pending and oldest and not progressed:
                from datetime import datetime, timezone

                waited = (
                    datetime.now(timezone.utc) - datetime.fromisoformat(str(oldest))
                ).total_seconds()
                if waited >= self.STALLED_AFTER_SECONDS:
                    notices.note(
                        notices.STALLED,
                        f"{pending} write(s) are queued and the oldest has waited "
                        f"{int(waited // 60)} min: the server is not taking them",
                    )
            self._say_team_slowed(status)
            # Points the drain recorded as ignored (steps already written with other values), once per key.
            warn_recorded_ignored(self.journal.dir, self._my_runs)
            # Files the drain recorded as keeping their first coordinate over the one logged, once per file.
            warn_recorded_kept(self.journal.dir, self._my_runs)
            # Text the drain recorded as hidden for looking like a key, once per field.
            warn_recorded_hidden(self.journal.dir, self._my_runs)
            # What the drain recorded as not taken of this process's words about its run, or of a config update.
            warn_recorded_outcomes(self)
            if not force and now - self._reported_at >= self.DELIVERY_REPORT_SECONDS:
                self._report_delivery()
        except Exception:  # noqa: BLE001 -- a notice may never break a write
            pass

    def _load_slowed_marks(self) -> tuple[str | None, ...]:
        """This client's queue's slow-down mark and its delivery queue's (`ops.slowed_mark`)."""
        from .ops.ops import DELIVERY_NAMESPACE
        from .ops.slowed_mark import load_slowed_mark

        try:
            root = Path(self.journal.dir)
        except Exception:  # noqa: BLE001 -- a client without a journal (a test double)
            return ()
        return (load_slowed_mark(root), load_slowed_mark(root / DELIVERY_NAMESPACE))

    def _say_team_slowed(self, status: dict | None = None) -> None:
        """Say once, in this process, that the server slows the team's metric writes (team-metric-guard O5). From
        every poll, and from each progress tick of a waiting close and its end (`DeliveryWaiter.on_poll`): logging
        has stopped by then. ``status``: the poll's folded read, so a poll that finds nothing reads no more.
        Never raises."""
        if getattr(self, "_drains_by_hand", False) or self.__dict__.get("_has_said_slowed"):
            return
        try:
            claim = self._get_slowed_claim(status)
            if claim is None:
                return
            # Claim and say in one step, the flag last: a waiting close returns only once it is said.
            with _SLOWED_LOCK:
                if self.__dict__.get("_has_said_slowed"):
                    return
                if claim not in _SLOWED_SAID:  # else another client of this process said it for this queue
                    _SLOWED_SAID.add(claim)
                    self._notices.note(self._notices.SLOWED, SLOWED_WORDS)
                self._has_said_slowed = True
        except Exception:  # noqa: BLE001 -- a notice may never break a write
            pass

    def _get_slowed_claim(self, folded: dict | None) -> str | None:
        """This client's queue when it was slowed since the client started: a mark that changed (a mark is only
        ever rewritten by a 429), or its last pass's error; None otherwise. Never another credential's."""
        root = str(self.journal.dir)
        seen = (*(self.__dict__.get("_slowed_seen") or ()), None, None)
        for mark, was in zip(self._load_slowed_marks(), seen):
            if mark is not None and mark != was:
                return root
        if folded is not None and not is_team_slowed(folded):
            return None  # folded in every queue's error: not slowed here either
        status = Journal.read_status(self.journal.dir, credential_queues=False, should_follow_pause=False) or {}
        if is_team_slowed(status):
            return root
        return None

    def _report_delivery(self, *, final: bool = False) -> None:
        """Send this process's delivery counts since its last report (plan 1.12): counts only, never a
        key, body, name or path; nothing when telemetry is off, the backend is not ours, or the queue is
        offline. Periodic reports go from a daemon thread; a close's on the calling thread, since the
        interpreter may exit milliseconds after `finish()`."""
        if getattr(self, "_drains_by_hand", False):
            return
        try:
            if final:
                self._poll_delivery(force=True)
            now = self._notices.clock()
            status = self._last_status or {}
            counts = {
                "attempted": self._attempted_writes,
                "dropped": int(self.dropped_writes or 0),
                "direct_sends": int(self.direct_sends or 0),
                "dead_lettered": self._dead_lettered_mine,
                "discarded": int(getattr(self, "_discarded_requests", 0) or 0),
            }
            caller = dict(getattr(self, "_dead_lettered_caller", {}))
            counts.update({key: caller.get(flag, 0) for flag, key in _CALLER_REFUSALS.items()})
            delta = {k: v - int(self._reported.get(k, 0)) for k, v in counts.items()}
            # ONE copy of each tally, read for both this event's delta and `_reported`: a write
            # refused on another thread (`_record_refused_write`) adds keys while this runs, and
            # iterating the live dict raised, or a key landing between the two reads was lost.
            statuses = dict(self._dead_lettered_by_status)
            causes = dict(getattr(self, "_dead_lettered_by_cause", {}))
            by_status = {
                code: n - int((self._reported.get("dead_lettered_by_status") or {}).get(code, 0))
                for code, n in statuses.items()
            }
            by_status = {code: n for code, n in by_status.items() if n > 0}
            reported_causes = self._reported.get("dead_lettered_by_cause") or {}
            by_cause = cap_causes({
                key: n - int(reported_causes.get(key, 0)) for key, n in causes.items()
            })
            drops = Counter(dict(getattr(self, "_dropped_by_cause", {})))
            dropped_by_cause = drops - Counter(self._reported.get("dropped_by_cause") or {})
            lost_runs = Counter(dict(getattr(self, "_lost_by_run", {})))
            dropped_runs = Counter(dict(getattr(self, "_dropped_by_run", {})))
            # The run beside `cause`: a dropping run when any dropped (`cause` is about drops), else a dead letter's.
            lost_now = (dropped_runs - Counter(self._reported.get("dropped_by_run") or {})) or (
                lost_runs - Counter(self._reported.get("lost_by_run") or {})
            )
            if not final and not any(delta.values()):
                return
            # Process-wide, taken once: every client of this process reports a rebuild at most once.
            remade = take_folder_rebuilds()
            props: dict[str, Any] = {
                **delta,
                "dead_lettered_by_status": by_status or None,
                "dead_lettered_by_cause": by_cause,
                "dropped_by_cause": dict(dropped_by_cause) or None,
                "cause": get_drop_words(dropped_by_cause),
                "queue_folder_remade_by_kind": remade or None,
                # The run that lost the most writes since the last report: the loss alert names it.
                "run_id": max(lost_now, key=lambda run: (lost_now[run], run)) if lost_now else None,
                "pending": int(status.get(StatusField.PENDING) or 0),
                "oldest_pending_s": _age_seconds(status.get(StatusField.OLDEST_PENDING)),
                "auth_blocked_s": _age_seconds(
                    self._auth_block_started(self._auth_blocked_since(status))
                ),
                "final": final,
                "interval_s": round(now - self._reported_at, 1),
            }
            self._reported = {
                **counts,
                "dead_lettered_by_status": statuses,
                "dead_lettered_by_cause": causes,
                "dropped_by_cause": drops,
                "lost_by_run": lost_runs,
                "dropped_by_run": dropped_runs,
            }
            self._reported_at = now
            base_url = self.settings.base_url
            # A `probe` command's client says so; every other journaled client is a script's.
            surface = (_telemetry.ProductSurface.CLI if getattr(self.transport, "surface", None) == Surface.CLI.value
                       else _telemetry.ProductSurface.SDK)

            def send(flush: bool = False) -> None:
                try:
                    _telemetry.emit_delivery_summary(base_url=base_url, surface=surface, flush=flush, **props)
                except Exception:  # noqa: BLE001 -- observability is a bystander
                    pass

            if final:
                send(flush=not threading.main_thread().is_alive())
            else:
                threading.Thread(target=send, name="probe-delivery-report", daemon=True).start()
        except Exception:  # noqa: BLE001
            pass

    def _after_enqueue(self) -> None:
        """Wake delivery for a just-journaled op (F1/F2): the drainer this client
        picked at construction (`pick_drainer`) decides how."""
        self._poll_delivery()
        self._drainer.wake()
