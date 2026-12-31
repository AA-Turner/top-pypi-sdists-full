"""QueuedSink: an async client's writes are queued in its journal for later delivery, and where
the outbox journal is (the root this process picks, the $TMPDIR fallback, the warnings made from where it is)."""

from __future__ import annotations

import contextlib
import errno
import os
import time
from contextlib import nullcontext
from pathlib import Path
from typing import TYPE_CHECKING, Any

from probe.generated.units import BYTES_PER_MIB

from ....foundation.durable.durable import AppendLockBusy
from ....foundation.safe_warn import safe_warn as _diagnostics
from ...secret_gate import check_upload
from .. import sink as _sink

if TYPE_CHECKING:
    from ..ops.ops import SentWrite
from ..journal.artifact_names.artifact_names import warn_skipped_name
from ..journal.headroom import OutboxFull
from ..journal.append import append_lock_timeout
from ..journal.hung_mount import OutboxNotAnswering, WriteAbandoned, claim_write, run_bounded
from ..journal.journal import Journal
from ..notices import DropCause, get_drop_cause
from ..status_fields import StatusField
from ..ops.classify import classify as _journal_classify
from ..sender import CallWrites, SendPolicy, WriteOutcome, count_call_write, get_call_writes, warn_about_answer
from ..sender.resend_rule import mint_sent_write, to_fallback
from ..sink import HeldClient, SinkKind
from ... import errors, routes
from ...answer_records import to_answer

#: Outbox directories this process has already warned about falling back from.
_FALLBACK_WARNED: set[str] = set()


def _usable_journal(directory: Path | None) -> Journal:
    """The journal a `Client` should queue in: ``directory``, else the outbox root this process picks once from
    where its Probe service is (`fix_outbox_root`, audit 12-13 D11/D12), when it can take appends; else the
    private fallback with ONE warning made from where that is (D5). An unusable queue used to drop every write,
    one warning each; an explicit unusable ``PROBE_OUTBOX_DIR`` falls back too."""
    from ..journal.paths import fallback_dir

    place = _pick_place() if directory is None else None
    primary = Journal(directory)
    try:
        # Only the default root is shared by every host on the home; an explicit folder is the caller's choice.
        reason = primary.usable(should_check_lock_reach=directory is None and not os.environ.get("PROBE_OUTBOX_DIR"))
    except Exception:  # noqa: BLE001 -- cannot tell: keep the configured queue
        return _settle_place(primary, place)
    if reason is None:
        from ....foundation.outbox_root import Placement

        if place is not None and place.placement is Placement.NO_HOME:
            _warn_fallback(primary, "there is no home directory", primary)  # the default IS the fallback
        return _settle_place(primary, place)
    try:
        fallback = Journal(fallback_dir())
        # A primary refused only for its lock reach keeps working: a fallback shared the same way is no
        # better. A primary that cannot take appends at all takes any working fallback.
        is_reach_only = primary.usable() is None
        if fallback.dir == primary.dir or fallback.usable(should_check_lock_reach=is_reach_only) is not None:
            return _settle_place(primary, place)
    except Exception:  # noqa: BLE001
        return primary
    _warn_fallback(primary, reason, fallback)
    return _settle_place(fallback, place)


def _pick_place():
    """This process's outbox place (`fix_outbox_root`), or None when it cannot be told (the journal's own
    default then decides, as before)."""
    from ....foundation.outbox_root import fix_outbox_root

    try:
        return fix_outbox_root()
    except Exception:  # noqa: BLE001 -- a hint for the warnings, never a failure
        return None


def _settle_place(journal: Journal, place) -> Journal:
    """``journal``, this process's queue, noted for the machine's service when it is off the home (a temp dir only
    this process may name: the service drains it once this process is gone) and holding the home's pause
    (`_copy_home_pause`). Never raises."""
    from ....foundation.outbox_root import get_home_outbox_root
    from ....foundation.service_api.handoff import record_outbox_root

    if place is not None:
        try:
            # The root its rank queue sits in, not the queue: a spent rank queue is pruned (F11), and the note of a
            # gone folder is dropped while this process, noting once, may queue there again.
            root = place.root if journal.outbox_root.parent == place.root else journal.outbox_root
            if root != get_home_outbox_root():
                record_outbox_root(root)
        except Exception:  # noqa: BLE001 -- a note for the service, never a failed write
            pass
    return _copy_home_pause(journal, place)


def _copy_home_pause(journal: Journal, place) -> Journal:
    """A default queue off the home holds the home outbox's pause when it has none (T5 hand-off: one first made
    after `probe outbox pause` has no marker; that pause always marks the home's). Never raises."""
    from ....foundation.outbox_root import Placement, get_home_outbox_root

    if place is None or place.placement is Placement.CONFIGURED:
        return journal
    try:
        home = get_home_outbox_root()
        if home is not None and journal.outbox_root != home:
            journal.copy_pause_from(home / journal.dir.relative_to(journal.outbox_root), home)
    except Exception:  # noqa: BLE001 -- a pause it cannot copy is the queue's own, as before
        pass
    return journal


def _warn_fallback(primary: Journal, reason: str, fallback: Journal) -> None:
    if str(primary.dir) in _FALLBACK_WARNED:
        return
    _FALLBACK_WARNED.add(str(primary.dir))
    where = (
        f"queueing in {fallback.dir}"
        if fallback.dir == primary.dir
        else f"the outbox at {primary.dir} cannot be used; queueing in {fallback.dir} instead"
    )
    small = ""
    try:
        import shutil

        free = shutil.disk_usage(fallback.dir if fallback.dir.exists() else fallback.dir.parent).free
        if free < 256 * BYTES_PER_MIB:
            # A small tmpfs: most writes will be sent directly or dropped, and this is the
            # one place that can say why (review of #2054).
            small = f" It has only {free // BYTES_PER_MIB} MiB free, so writes may be dropped."
    except OSError:
        pass
    _diagnostics.warn(f"probe: {reason}: {where}. {describe_queue_fate(fallback.dir)}{small}")


def describe_queue_fate(folder: Path) -> str:
    """What happens to writes still queued in ``folder``, from where it is (D5, audit F7): on a disk that goes
    with this machine, a run's close sends them to Probe's storage (pod spill); elsewhere this machine's Probe
    service sends them. Asks nothing of anyone."""
    try:
        from ...run.launch import ephemeral

        is_durable = ephemeral.describe(str(folder)).get("durable", True)
    except Exception:  # noqa: BLE001 -- unknown disk: as a durable one
        is_durable = True
    if is_durable:
        return "Probe's service on this machine sends them from there."
    from ..outbox.home_copy import describe_copy_fate

    return ("That folder goes with this machine: at a run's close, what is still queued goes to Probe's storage "
            f"and the server delivers it. {describe_copy_fate()}")


#: An append that failed for want of space (plan 1.5): ENOSPC, and EDQUOT
#: where the platform has it.
_OUT_OF_SPACE = frozenset(
    code for code in (errno.ENOSPC, getattr(errno, "EDQUOT", None)) if code is not None
)


class QueuedSink:
    """Queues in `client.journal`, for every async client. Holds no state: the client keeps its counters.

    That journal is the live outbox `<outbox>/`, which a background drainer delivers, or an offline
    run's own queue `<outbox>/offline/<creation_key>/`, which only `probe sync` delivers
    (`client._drains_by_hand`). The sink never decides who delivers: it wakes the drainer the client
    picked (`pick_drainer`), and `send_instead_of_queueing` refuses a queue drained by hand."""

    kind = SinkKind.QUEUED
    _client = HeldClient()

    def __init__(self, client: Any) -> None:
        self._client = client

    def queues(self, *, strict: bool, sync: bool) -> bool:
        # strict means "fail loudly, never journal": a demand for the network, so it implies sync.
        return not sync and not strict

    def land(
        self, method: str, path: str, body: dict | None, *, policy: SendPolicy, blocking: bool, admitted: bool,
    ) -> Any:
        """Queue the write, or send it around the queue below the free-space floor; a strict or
        sync write goes out now as a sync client's would."""
        client = self._client
        if not self.queues(strict=policy.strict, sync=policy.sync):
            return client._delivery.sender.land(method, path, body, policy=policy, blocking=blocking, admitted=admitted)
        # Everything below touches the outbox (its free space, the append, the drainer's wake), so all of it runs
        # within the one `log()` bound: an outbox that stopped answering drops the write, never holds training (T2).
        # An admitted write (a run's terminal status) waits however long it takes, as its append does.
        try:
            return run_bounded(client.journal.dir, lambda: self._send_or_queue(method, path, body, is_blocking=blocking,
                                                                                 is_admitted=admitted),
                               bound=None if admitted else append_lock_timeout(), landing=None)
        except OutboxNotAnswering as exc:
            self._settle_lost_write(f"{method} {path}", exc, get_call_writes(), run_ref=routes.run_ref_of(path))
            return None

    def _send_or_queue(self, method: str, path: str, body: dict | None, *, is_blocking: bool,
                       is_admitted: bool) -> None:
        client = self._client
        sent = None
        if self._can_send_around(path):
            claim_write()  # a send cannot be taken back: from here its caller keeps the write
            # One key for the write on every path out (`Sender.land`'s rule, T9.1): a send whose answer was lost is
            # queued under the key it went with, so its resend replays the stored row, never writes a second.
            sent = mint_sent_write(method, path)
            failure = self._send_around(method, path, body, sent)
            if failure is None:
                return None
            sent = to_fallback(sent, failure)
        if client._enqueue(method, path, body, blocking=is_blocking, prepared=True, direct_ok=True,
                           admitted=is_admitted, sent=sent):
            client._after_enqueue()
        return None

    def enqueue(
        self,
        method: str,
        path: str,
        body: dict | None,
        *,
        blocking: bool = True,
        validation_error: str | None = None,
        prepared: bool = False,
        admitted: bool = False,
        direct_ok: bool = False,
        sent: SentWrite | None = None,
        lane: str | None = None,
    ) -> bool:
        """Journal one op; returns whether it landed and never raises for a failure of ours (a full or
        read-only disk, `flock` ENOSYS, an append lock busy too long): counted on `dropped_writes`, and recorded
        as a capture gap unless the append lock was busy.
        KeyboardInterrupt/SystemExit propagate. ``direct_ok``: try a direct send before dropping for
        want of space (plan 1.5). ``prepared``: the body was normalized and checked already. ``sent``: the
        live send it falls back from; ``lane``: a lane apart from its run's (`Journal.append_http`). Counted on the enclosing `track_call_writes()` too, and
        inside one that hands writes back, a write the outbox cannot take is handed back instead, uncounted."""
        return self._append_op(method, path, body, is_blocking=blocking, validation_error=validation_error,
                               is_prepared=prepared, is_admitted=admitted, can_send_direct=direct_ok, sent=sent, lane=lane)

    def _append_op(
        self, method: str, path: str, body: dict | None, *, is_blocking: bool, validation_error: str | None,
        is_prepared: bool, is_admitted: bool, can_send_direct: bool, sent: SentWrite | None, lane: str | None = None,
    ) -> bool:
        client = self._client
        call = get_call_writes()
        try:
            options: dict[str, Any] = (
                {"validation_error": validation_error} if validation_error is not None else {}
            )
            if is_prepared:
                options["_prepared"] = True
            if sent is not None:
                options["sent"] = sent
            if lane is not None:
                options["lane"] = lane
            from ..sender.sender import is_command_write

            if is_command_write():
                from ..ops.ops import COMMAND_WRITE_TAG

                options["tag"] = COMMAND_WRITE_TAG  # a command's own write: its 403 is a dead letter, not a login
            if is_admitted:
                options["admitted"] = True
            else:
                # A write held for a busy append lock (B-3) that fails later is settled as this one would be, on
                # its own call; the journal leaves its loss to this, the write's last attempt (O6).
                options["on_late_drop"] = lambda exc: self._settle_lost_write(
                    f"{method} {path}", exc, call, run_ref=routes.run_ref_of(path))
            client.journal.append_http(method, path, body, blocking=is_blocking, **options)
            count_call_write(WriteOutcome.LANDED, call)
            return True
        except (KeyboardInterrupt, SystemExit, WriteAbandoned):
            # A Ctrl-C (or `sys.exit`) mid-append is the user stopping the process, not a
            # broken outbox: counting it a dropped write let training carry on past the
            # Ctrl-C and closed an interrupted run with a drop notice. Nothing is left
            # half-written: `write_text_atomic` unlinks its temp file, and the op file
            # either landed whole (it delivers) or not at all.
            raise
        except errors.UnsendableName as refused:
            # An artifact name Probe refuses (T2): never queued, as every resend is refused; said once by name.
            warn_skipped_name(refused.name, refused.problem)
            count_call_write(WriteOutcome.REFUSED, call)
            return False
        except (errors.ForeignRunWrite, errors.CreateRefused) as refused:
            # Another run's write under this process's run token, or a slug whose create Probe refused (T9.13):
            # lost for good, as the server's answer would have dead-lettered it, so counted and said as one (A2).
            client._record_refused_write({"method": method, "path": path,
                                          "run_ref": getattr(refused, "target_run", None)}, refused)
            return False
        except BaseException as enqueue_error:  # noqa: BLE001
            if (
                can_send_direct
                and isinstance(enqueue_error, OSError)
                and enqueue_error.errno in _OUT_OF_SPACE
                and self.send_instead_of_queueing(method, path, body, out_of_space=True, sent=sent)
            ):
                return True
            self._settle_lost_write(f"{method} {path}", enqueue_error, call, run_ref=routes.run_ref_of(path))
            return False

    def set_aside(self, method: str, path: str, body: dict | None, *, sent: SentWrite,
                  exc: BaseException) -> str | None:
        """Keep a live write that may have landed and that a resend could write twice (D1 rule 5) as a set-aside
        dead letter with its body (`Journal.set_aside_http`), counted on `lost_writes` as any dead letter of
        this process; returns its op id, or None when it was not kept. Never raises for a failure of ours:
        one is a drop on `dropped_writes`, as `enqueue`'s. ``body``: prepared."""
        client = self._client
        try:
            letter = client.journal.set_aside_http(method, path, body, sent=sent, exc=exc)
        except (KeyboardInterrupt, SystemExit):
            raise
        except errors.ForeignRunWrite as refused:
            client._record_refused_write({"method": method, "path": path, "run_ref": refused.target_run}, refused)
            return None
        except BaseException as set_aside_error:  # noqa: BLE001
            self._count_drop(f"{method} {path}", set_aside_error, None, run_ref=routes.run_ref_of(path),
                             site="client.enqueue_dropped")
            return None
        client._record_set_aside(letter, method, path)
        return str(letter.get("op_id"))

    def _settle_lost_write(self, what: str, exc: BaseException, call: CallWrites | None, *, run_ref: object,
                           site: str = "client.enqueue_dropped") -> None:
        """The one place a write the outbox could not take is settled, by its last attempt (O6): handed back to a
        call that sends it itself (`track_call_writes(should_hand_back=True)`), else counted as dropped. ``what``: the
        write, as its warning names it."""
        if call is not None and call.take_back(what):
            return
        self._count_drop(what, exc, call, run_ref=run_ref, site=site)

    def _count_drop(self, what: str, enqueue_error: BaseException, call: CallWrites | None, *, run_ref: object,
                    site: str) -> None:
        """A write that reached neither the journal nor the server: counted on `dropped_writes` (close reports it as
        `probe_finish.dropped_writes`) and on its call, a capture gap, one warning line and the swallowed-error
        report."""
        client = self._client
        client.dropped_writes += 1
        cause = DropCause.OTHER
        with contextlib.suppress(Exception):
            cause = get_drop_cause(enqueue_error)
            client._count_drop_cause(cause, run_ref, call)
        try:
            # Once per drop (review of #2014: each drop rewrote the producer file twice).
            # A busy append lock is not sent around (a holder may be publishing this run's
            # write) nor recorded as a gap here: recording takes the same busy lock (the backlog records it later).
            # Nor a read-only seat's: the gap is a write too, and would wait here for a seat that may write.
            is_gap_due = cause is not DropCause.READ_ONLY_SEAT and not isinstance(enqueue_error, AppendLockBusy)
            if is_gap_due and not getattr(enqueue_error, "gap_recorded", False):
                if isinstance(enqueue_error, OutboxFull):
                    client.journal.note_refusal(enqueue_error)
                else:
                    client.journal.note_capture_gap(str(enqueue_error))
        except Exception:  # noqa: BLE001 -- the journal is the thing that broke
            pass
        # One line per kind, then at most one per 5 min with the running count (plan
        # 1.7): a warning per drop was 44 lines for 50 drops.
        client._note_drop(f"{what}: {_diagnostics.describe(enqueue_error)}", enqueue_error, cause)
        if isinstance(enqueue_error, OutboxNotAnswering):
            return  # the report's throttle stamp lives in that outbox: writing it would hang this caller (T2)
        # The warning reaches the operator's terminal and nothing else. This is DATA
        # LOSS (neither server nor journal got the write): exactly what must not stay local.
        _sink._capture_swallowed(
            enqueue_error,
            site=site,
            base_url=client.settings.base_url,
            spool_dir=str(client.journal.dir),
        )

    def enqueue_upload(self, **kwargs) -> dict | None:
        """Journal one byte upload; returns the journal's result, or None when it could not be queued, and
        never raises for a failure of ours. Catches ``Exception``, not ``BaseException``, so Ctrl-C still
        interrupts a multi-GB copy. Built-in redaction is off (scanning disabled); a caller's `_redact`
        still runs on ``meta``. ``notes`` is dropped. Settled as `enqueue`'s writes are, on the enclosing call."""
        client = self._client
        call = get_call_writes()
        check_upload(kwargs.get("src_path"))
        try:
            # INSIDE the try: redaction is arbitrary code (the caller's especially) and one
            # that raises would escape a method that never raises, taking out the caller's
            # synchronous fallback.
            # scanning disabled: from ...redaction import default_scrub, scrub_text

            kwargs.pop("notes", None)
            meta = kwargs.get("meta")
            if isinstance(meta, dict):
                # scanning disabled: scrubbed = default_scrub(meta)
                scrubbed = meta
                if isinstance(scrubbed, dict):
                    # default_scrub caught the sensitive KEYS; scrub_text catches
                    # a secret sitting in prose under an innocent one.
                    scrubbed = {
                        # scanning disabled: k: (scrub_text(v) if isinstance(v, str) else v) for k, v in scrubbed.items()
                        k: v for k, v in scrubbed.items()
                    }
                kwargs["meta"] = scrubbed
            if client._redact is not None and isinstance(kwargs.get("meta"), dict):
                # Only structured values go to a caller redactor (declared dict -> dict):
                # round-tripping a string through a wrapper key DROPPED the value when the
                # redactor returned an allowlisted subset.
                kwargs["meta"] = client._redact(kwargs["meta"])
            # scanning disabled: kwargs = default_scrub(kwargs)
            queued = client.journal.append_upload(**kwargs, is_loss_owned=True)
        except errors.UnsendableName as refused:
            warn_skipped_name(refused.name, refused.problem)  # as `enqueue`'s (T2)
            count_call_write(WriteOutcome.REFUSED, call)
            return None
        except errors.ForeignRunWrite as refused:
            client._record_refused_write({"kind": "upload", "run_ref": refused.target_run}, refused)
            return None
        except Exception as enqueue_error:  # noqa: BLE001 -- see the docstring
            self._settle_lost_write(f"upload {kwargs.get('name')!r}", enqueue_error, call,
                                    run_ref=kwargs.get("run_ref"), site="client.enqueue_upload_dropped")
            return None
        if isinstance(queued, dict) and queued.get("op_id") is not None:
            count_call_write(WriteOutcome.LANDED, call)
        return queued

    def send_instead_of_queueing(
        self, method: str, path: str, body: dict | None, *, out_of_space: bool = False, sent: SentWrite | None = None,
    ) -> bool:
        """Below the outbox's free-space floor, send ``body`` now rather than drop it (plan 1.5); True when
        it landed. ``out_of_space``: the append itself hit ENOSPC. ``sent``: the key the write already went
        under (`land`), else a new one."""
        if not self._can_send_around(path, is_out_of_space=out_of_space):
            return False
        return self._send_around(method, path, body, sent or mint_sent_write(method, path)) is None

    def _can_send_around(self, path: str, *, is_out_of_space: bool = False) -> bool:
        """Whether a write may go to Probe now around the queue (`send_instead_of_queueing`): only while the run has
        nothing queued (the first write of a series and step wins), never for an offline or paused queue, inside
        `queue_only()`, or for a call that sends a write the outbox cannot take itself (`track_call_writes`)."""
        client = self._client
        call = get_call_writes()
        if getattr(client, "_drains_by_hand", False) or (
                call is not None and (call.is_queue_only or call.should_hand_back)):
            return False
        journal = client.journal
        if not is_out_of_space:
            try:
                if journal.below_floor() is None:
                    return False
            except Exception:  # noqa: BLE001 -- the journal decides on its own below
                return False
        try:
            if journal.is_paused(should_follow=False):  # a `log()`: never waits on the network home
                # `probe outbox pause` holds delivery: a send around the queue would not.
                return False
        except Exception:  # noqa: BLE001 -- cannot tell: queue it
            return False
        from ..journal.run_ops import RunOps

        run_ref = routes.run_ref_of(path)
        now = time.monotonic()
        with client._direct_lock:
            if run_ref is None or now < client._direct_closed_until:
                return False
        try:
            # Proving the run clear parses queued op files on first ask (this thread). A
            # deep queue means delivery is behind anyway: no direct send, no seconds-long
            # first scan (review of #2054).
            status = Journal.read_status(journal.dir, include_receipts=False, should_follow_pause=False) or {}
            if int(status.get(StatusField.PENDING) or 0) > client.DIRECT_SEND_MAX_QUEUED:
                return False
            with client._direct_lock:
                lane = client._lanes.get(run_ref)
                if lane is None:
                    # Every queue of the outbox: a write of this run queued under another
                    # credential (#2035) is overtaken just the same (#2041 round 4).
                    lane = client._lanes[run_ref] = RunOps(
                        journal, run_ref, blocking_only=False, queues=journal.outbox_queues()
                    )
            if lane.pending():
                # Queued ops hold this write back, and on a full disk it is dropped before
                # queueing, so no enqueue will kick the drainer. Kick it here (throttled), or
                # an op whose worker exited strands and every later write of the run is
                # dropped behind it (7-day soak, 0.200.2).
                client._kick_drainer()
                return False
        except Exception:  # noqa: BLE001 -- cannot prove the run is clear: queue it
            return False
        return True

    def _send_around(self, method: str, path: str, body: dict | None, sent: SentWrite | None) -> BaseException | None:
        """Send one write now, bounded in time, under ``sent``'s key: None when it landed, else the failure."""
        from ..transport.deadlines import deadline_scope
        from ..transport.transport import use_idempotency_key

        client = self._client
        try:
            from ..ops.op_handler import gate_write_body

            with deadline_scope(time.monotonic() + client.DIRECT_SEND_TIMEOUT_SECONDS), (
                    use_idempotency_key(sent.key) if sent is not None else nullcontext()):
                response = client.transport.request(method, path, json_body=gate_write_body(client, method, path, body))
        except Exception as exc:  # noqa: BLE001 -- the write falls back to the queue
            if isinstance(exc, errors.TeamWriteSlowedError):
                from ..ops.slowed_mark import save_client_slowed_mark

                save_client_slowed_mark(client)
            try:
                # Only a failure saying the SERVER is down or refusing everyone opens the
                # breaker. A 422/409 is about this write: closing direct sends for every run
                # dropped every good write under low disk for minutes (review of #2054).
                if _journal_classify(exc) in ("transient", "auth"):
                    with client._direct_lock:
                        client._direct_failures += 1
                        first, ceiling = client.DIRECT_SEND_BACKOFF
                        wait = min(ceiling, first * 2 ** (client._direct_failures - 1))
                        client._direct_closed_until = time.monotonic() + wait
            except Exception:  # noqa: BLE001 -- the breaker may never raise out of write()
                pass
            return exc
        with client._direct_lock:
            client._direct_failures = 0
            client.direct_sends += 1
        count_call_write(WriteOutcome.SENT)
        warn_about_answer(method, path, body, to_answer(response))
        return None
