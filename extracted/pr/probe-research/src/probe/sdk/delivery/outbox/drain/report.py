"""what one drain pass reports: ops held here or in progress, lane stalls, and the pass totals; and what a barrier
counts as settled beside it (`QueueSnapshot`)."""

from __future__ import annotations
from dataclasses import dataclass, field
import os
import json
from pathlib import Path
import re
from typing import Any, Iterator


class OpHeldHere(Exception):
    """This drainer must leave the op queued, untouched: not this process's to send, and
    nothing was learned about the op or its run.

    Raised while resolving the op's client, before anything is sent. The drain holds the op
    (a coalesced batch whole) with no attempt counted and nothing dead-lettered, and parks its
    run for the rest of the pass: not a stall, so no back-off follows. The seam for #2041's
    `CredentialNotHere` (a write queued under a credential this process does not hold)."""


class OpInProgress(OpHeldHere):
    """A long op made progress and is not finished: leave it queued, charge no attempt, let
    the other lanes go (plan item (g): a multipart upload moves one slice of parts per pass,
    then waits for the server's verifier). The op persisted its own progress before raising.

    ``retry_after`` None: come back on the very next pass (more parts to send). A number: its
    lane waits at least that long (server still verifying), through the same per-lane backoff
    a stall uses, with nothing counted against the op's failure budget."""

    def __init__(
        self, message: str, *, retry_after: float | None = None, wake_by: float | None = None
    ) -> None:
        super().__init__(message)
        self.retry_after = retry_after
        #: Look again within this many seconds, however far the lane's
        #: backoff has grown (`LaneStall.wake_by`).
        self.wake_by = wake_by


class UploadReplaced(Exception):
    """A queued big file whose staged bytes changed, with a newer log of the same file queued behind it (newest wins,
    D1): the drain keeps it in ``discarded/`` (reason ``replaced``), aborts its server upload and drops its staged
    link. No pointer row, no dead letter."""

    def __init__(self, newer_op_id: str) -> None:
        super().__init__(f"replaced before upload by a newer version of the same file ({newer_op_id})")
        self.newer_op_id = newer_op_id


class StaffReportRefused(Exception):
    """A queued debug log an agent sent, on a computer whose person turned "Share product feedback" off since: kept in
    ``discarded/``, never sent, no dead letter (agent-feedback-setting D7)."""


def mark_replaced(op: dict, newer_op_id: str) -> None:
    """Stamp a replaced op for `discarded/` (E7): why it is there, and the newer version's op id."""
    op["discard_reason"] = "replaced"
    op["replaced_by"] = newer_op_id


@dataclass
class LaneStall:
    """Why one run's lane stopped for the rest of a pass (plan 1.6)."""

    error: str
    #: The server's ``Retry-After`` on that failure, when it named one.
    retry_after: float | None = None
    #: The failure's HTTP status; None when no answer came at all (a network
    #: failure or a timeout), which a caller with a budget may stop on.
    status: int | None = None
    #: Not a failure at all: the run is HELD -- its op is not this drainer's to send (#2035), or
    #: its close waits for its writes in another queue. Nothing was sent, so this says nothing
    #: about the server (#2041 round 5: the takeover barrier read a held run as "unreachable"
    #: and stopped).
    held: bool = False
    #: Held since Probe refused the key itself, or this run's own write, earlier (`DeliveryErrorKind.LOGIN_REFUSED`).
    is_key_refused: bool = False
    #: Seconds after which the run must be looked at again whatever its
    #: backoff says (a close hold that expires then), or None.
    wake_by: float | None = None
    #: The run's head write itself failed (an answer, or one lost response): the clock of the
    #: stall rule runs while this repeats with no progress (R12). Not a hold, not an upload
    #: waiting on the server, not an unknown kind.
    failing: bool = False
    #: Held for a drain that reads a newer journal version or op kind (plan 1.11, D8, M4).
    needs_newer: bool = False
    #: That write's file, which the worker sets aside once the run stalls (`outbox/held`).
    path: "Path | None" = None
    #: The server answered that another write of this run held its lock (`ops.classify.is_write_busy`).
    is_busy: bool = False
    #: Held because the run waits for its chat's project (daemon-files-runs B4): waiting by design, not an error
    #: (no `DeliveryErrorKind`, never status.json's `last_error`).
    is_waiting_for_chat: bool = False
    #: Held because it is a big captured output and a close goes first (`_is_behind_a_close`): by design too.
    is_behind_a_close: bool = False


@dataclass
class DrainReport:
    delivered: int = 0
    dead_lettered: int = 0
    remaining: int = 0
    #: Writes a busy lock spilled that are not in the queue yet (T20): not in ``remaining``, which says what a pass
    #: could send (a live process lands its own; counting them made the worker spin), but not delivered (`clean`).
    spilled: int = 0
    auth_blocked: bool = False
    #: The refusal that set `auth_blocked`: its HTTP status and message (a 401, or a 403 that may
    #: name a missing SCOPE rather than the credential -- `key_refusal.credential_refused`), and
    #: the refused op's pinned context, since a machine-wide pass can stop on ANOTHER context's
    #: credential.
    auth_status: int | None = None
    auth_message: str | None = None
    auth_context: dict | None = None
    stopped_transient: bool = False
    #: Ops left queued behind an earlier upload of their run still waiting for
    #: its credential scan (see `Journal.waiting_positions`).
    held_back: int = 0
    #: Ops left queued because this drainer holds no credential matching the
    #: one that queued them (#2035); another process with it delivers them.
    credential_held: int = 0
    #: Stamped ops whose OWN credential the API refused this pass. Set aside
    #: with every other op of that credential; the pass goes on (#2041 review).
    credential_refused: int = 0
    #: True only when a refusal STOPPED the pass: an unstamped op (queued by an
    #: older release), whose credential nothing can tell apart from the rest.
    queue_auth_stopped: bool = False
    #: Every refusal this pass: ``{"status", "message", "context",
    #: "fingerprint"}`` (the refused key). ``auth_*`` above hold the first.
    auth_refusals: list[dict] = field(default_factory=list)
    #: Why ops were kept (`credential_held`), each reason once, for the CLI.
    held_reasons: list[str] = field(default_factory=list)
    #: Of `credential_held`, ops no credential on this machine will match as
    #: things stand (an unknown or another account: `CredentialNotHere.permanent`),
    #: the ones `probe outbox discard --held` drops.
    permanently_held: int = 0
    errors: list[str] = field(default_factory=list)
    #: The server's ``Retry-After`` on the failure that stopped this pass, in
    #: seconds, when it named one. Every retry loop waits at least this long.
    retry_after: float | None = None
    #: The pass stopped because the CALLER's deadline ran out (see
    #: `transport.deadline_scope`), not because an op failed.
    deadline_reached: bool = False
    #: Another drain held the lock for the whole of ``lock_timeout``: this pass
    #: attempted nothing.
    lock_busy: bool = False
    #: Per-run lanes (plan 1.6). A run whose head op failed transiently, by
    #: ``run_ref`` (None: ops that name no run): the op is parked in place, the
    #: rest of that run waits, and every other run's ops were still attempted.
    stalled_runs: dict[str | None, LaneStall] = field(default_factory=dict)
    #: Runs that had an op delivered or dead-lettered this pass: their backoff,
    #: if any, starts over.
    progressed_runs: set = field(default_factory=set)
    #: Runs this pass left because another drain was sending them, its drain
    #: lock let go for their upload (#3618). Also in ``stalled_runs``, held.
    busy_runs: set = field(default_factory=set)
    #: Ops the server refuses for good, moved to ``discarded/`` rather than dead-lettered, by
    #: `DiscardReason`: ``superseded`` (a newer attempt owns their run, T24).
    set_aside: "dict[str, DiscardCounts]" = field(default_factory=dict)
    #: The runs (``run_ref``) of those ops: the worker posts each run's refused count onto it (B-7).
    set_aside_refs: set = field(default_factory=set)
    #: Older versions of a big file skipped for a newer one (`UploadReplaced`): status.json's ``replaced``, never
    #: ``set_aside`` (that is the "refused for good" banner).
    replaced: int = 0
    #: Past attempts' closes repeating the status their run already ended with (closing follow-ups T3): settled as
    #: delivered, status.json's ``repeated_closes``, never ``set_aside``.
    repeated_closes: int = 0
    #: The pass stopped for EVERY run because the server could not be reached
    #: at all (a connect failure) or stopped answering (a second response lost
    #: after sending in one pass): trying each run's head op in turn would only
    #: wait out one timeout per run.
    unreachable: bool = False
    #: Why this computer's own switch stopped the pass (`TransportError.retired_here`), not the network.
    retired_here: str | None = None
    #: Every run with an op in this pass's scan (None: not known, e.g. the pass
    #: never scanned), so a caller's backoff can forget the ones that left.
    queued_runs: set | None = None
    #: Ops held because this release does not know their kind (plan 1.11).
    unknown_kinds: int = 0
    #: Long ops (multipart uploads, plan (g)) that made progress this pass and
    #: stay queued for the next (`OpInProgress`).
    in_progress: int = 0
    #: Ops delivered inside a multi-op POST (plan 1.2); counted in
    #: ``delivered`` too.
    coalesced: int = 0
    #: Run closes held because writes of the same run, queued earlier under
    #: another credential, sit in another queue (#2041 round 3).
    close_held: int = 0
    #: Ops of runs the caller is backing off (``skip_runs``): not looked at,
    #: so the holds among them were not recounted this pass.
    skipped: int = 0
    #: ``{run_ref, op_id, error, status}`` for each op this pass dead-lettered,
    #: kept in ``dead_letters.json`` (`Journal.recent_dead_letters`) so a
    #: training process can say so while it runs (plan 1.7).
    dead_letter_records: list = field(default_factory=list)
    #: The same records for dead letters an automatic retry sent again and the server refused
    #: again (`auto_retries`): kept in ``dead_letters.json``, never counted as a new loss.
    retried_letter_records: list = field(default_factory=list)
    #: Ops a drainer's collect window held this pass (`window.CollectWindow`): queued until
    #: their run's `send_after`, never attempted, never failed. Counted in ``remaining``.
    deferred: int = 0
    #: Seconds until the soonest held run may send, or None when the window held nothing.
    send_in: float | None = None
    #: What each held run holds, by lane: a `LaneLoad`, so a drainer's sleep wakes early once
    #: new writes fill a POST (`CollectWindow.wait`).
    deferred_loads: dict = field(default_factory=dict)
    #: Per run (``run_ref``, not lane: a multipart upload rides a lane of its own): writes
    #: delivered this pass, and every run that moved at all (a delivery, a dead letter, a
    #: superseded write, a slice of an upload). The worker's progress record reads these (R1).
    delivered_by_run: dict = field(default_factory=dict)
    progressed_refs: set = field(default_factory=set)
    #: Lane -> ``run_ref`` for every op the pass read, so a lane's stall names its run.
    lane_refs: dict = field(default_factory=dict)
    #: Writes set aside to ``held/`` this pass: a write let out of it that failed again (R9).
    held_again: int = 0
    #: Ops left queued because their run waits on this machine for its chat's project (daemon-files-runs B4): a
    #: `create_waiting_run` with none set yet (`RunWaitsForChatProject`) and its run's later writes. Counted in
    #: ``remaining``. Nothing a pass can change: a worker left with only these exits as an idle one does
    #: (`_WorkerEpisode.wait_for_chat_projects`).
    chat_held: int = 0
    #: Their lanes, each with the chat (session id) it waits for: a waiting run's, and a lane whose op waits for one
    #: (a child's create, the run's upload in a lane of its own).
    chat_lanes: dict = field(default_factory=dict)
    #: Each of those chats with its project record as the pass read it (`session_marker.get_session_home_mark`: None while
    #: unset, else one set for another Probe server or team): the worker passes again only once it changed.
    chat_homes: dict = field(default_factory=dict)
    #: Ops left queued because their run's lane is held (`outbox/held`): nothing of that run passes
    #: its stuck write. Counted in ``remaining``.
    lane_held: int = 0
    #: Servers (`held.get_server_key`: base URLs) a write landed on this pass, and
    #: those a write never held before failed on: the worker lets a server's held writes out once
    #: it answers again (I14).
    answered_servers: set = field(default_factory=set)
    failing_servers: set = field(default_factory=set)
    #: I15d: runs whose close the server held this pass for queued data (``run_ref`` -> its
    #: pending points): moving, not failing; the waiting finish() says so.
    server_storing: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        #: The op ids this pass delivered, so a barrier tells them from what another drain sent (`QueueSnapshot`).
        #: Not a field: the drain goldens record every field, and op ids are random.
        self.delivered_ops: set = set()

    def note_run_progress(self, op: Any, *, delivered: bool) -> None:
        """One write of ``op``'s run moved: counted per run for the progress record."""
        if delivered and isinstance(op, dict):
            self.answered_servers.add(get_server_key(op))
            if isinstance(op.get("op_id"), str):
                self.delivered_ops.add(op["op_id"])
        ref = op.get("run_ref") if isinstance(op, dict) else None
        if ref is not None and not isinstance(ref, str):
            return
        self.progressed_refs.add(ref)
        if delivered:
            self.delivered_by_run[ref] = self.delivered_by_run.get(ref, 0) + 1

    @property
    def clean(self) -> bool:
        return self.dead_lettered == 0 and self.remaining == 0 and self.spilled == 0 and not self.auth_blocked

    @property
    def auth_stopped(self) -> bool:
        """A refusal stopped the pass, rather than setting one credential's writes aside. A
        report naming no set-aside credential reads as stopped, as every report did before
        (#2041 review)."""
        return self.queue_auth_stopped or (self.auth_blocked and not self.credential_refused)


#: Where a queued write waits (`outbox/held` moves one beside `ops/`), and where a refused one goes.
_WAITING_FOLDERS = ("ops", "held", "multipart/ops", "multipart/held")
_FAILED_FOLDERS = ("failed", "multipart/failed")
#: A queue file's name (`Journal._op_filename`: ``<seq>-<ns>-<op_id>.json``; a large file's has no ``<seq>-``),
#: anywhere in it: a collision rename in ``discarded/`` puts ``<queue>-<n>-`` in front (`discards._move_discards`).
_OP_FILE = re.compile(r"(?:\d{12}-)?(\d{20})-(.+)\.json$")


@dataclass
class QueueSnapshot:
    """The writes queued in one outbox when a barrier (`probe outbox drain`) started, by op id. Another drain (the
    worker) sends beside the barrier's pass (#11: "delivered 15" with 47 queued), so the barrier counts what left
    the outbox since, whoever sent it. An op id survives every move and rename: a lane moved to a credential queue
    (`adoption.move_lane`), held/ and back, a collision rename in ``discarded/``."""

    journal: Any
    queued: set = field(default_factory=set)
    #: Of ``queued``, dead letters an automatic retry put back in line (`auto_retries`): refused again, the worker
    #: never counts them as a new loss, so neither does the barrier.
    letters: set = field(default_factory=set)
    #: Op id -> (its ``run_ref``, its key's fingerprint), each file read once.
    _facts: dict = field(default_factory=dict)
    #: Row file -> where its rows not in line yet ended then: an op holding one of them joins ``queued`` once seen.
    _row_ends: dict = field(default_factory=dict)
    #: The op each of ``queued`` was split from (`row_ops.get_origin`): a later piece of it is of the snapshot too.
    _origins: set = field(default_factory=set)
    #: The rows that say whether a run's outputs are all sent (`SWEEP_PREFIX`): each recovery queues its own, so one that
    #: is delivered says nothing about the files.
    sweep_rows: set = field(default_factory=set)
    #: What was refused before: a refused op id that is not here is a loss since.
    _refused_before: set = field(default_factory=set)
    #: When the newest of ``queued`` was queued, as its file's name says it: a large file's and a held write's too.
    last_queued_at: str = ""
    #: What the outbox's writes name their runs by, those of other runs too.
    run_refs: set = field(default_factory=set)

    @classmethod
    def take(cls, journal: Any, run_ref: str | None = None) -> "QueueSnapshot":
        """What ``journal``'s queues (`Journal.namespaces`) hold now; with ``run_ref``, only that run's writes."""
        from probe.sdk.delivery.journal.failures.auto_retries import is_auto_retry

        snapshot = cls(journal)
        snapshot._refused_before = set(snapshot._find_refused())
        queue_rows(journal, lock_timeout=2.0)  # each row in line is an op, counted like any other
        for queue in journal.namespaces():
            # Kept from landing by another process. Before the folders: landed in between, they are ops of those.
            for one in read_unlanded_rows(queue.dir, run_ref)[0]:
                snapshot._row_ends[one.path.name] = max(one.end, snapshot._row_ends.get(one.path.name, 0))
            for folder in _WAITING_FOLDERS:
                for path, op in queue._read_dir(queue.dir / folder):
                    op_id = _get_op_id(path.name)
                    snapshot._note_facts(op_id, op)
                    snapshot._note_run_ref(op.get("run_ref"))
                    if run_ref is not None and op.get("run_ref") != run_ref:
                        continue
                    snapshot.queued.add(op_id)
                    snapshot._note_queued_at(path.name)
                    snapshot._origins.add(get_origin(op))
                    if is_auto_retry(op):
                        snapshot.letters.add(op_id)
            for op in read_spilled(queue.dir)[0]:  # a pass moves a dead process's into ``ops/``
                snapshot._note_run_ref(op.get("run_ref"))
                if run_ref is None or op.get("run_ref") == run_ref:
                    snapshot.queued.add(op.get("op_id"))
            for name, op_id, ref, *_ in queue._waiting_items():  # uploads not scanned for keys yet: they keep their id
                snapshot._note_run_ref(ref)
                if run_ref is None or ref == run_ref:
                    snapshot.queued.add(op_id)
                    snapshot._note_queued_at(name)
        return snapshot

    def _note_run_ref(self, run_ref: object) -> None:
        if isinstance(run_ref, str):  # a broken write's may be anything
            self.run_refs.add(run_ref)

    def _note_queued_at(self, file_name: str) -> None:
        if found := _OP_FILE.search(file_name):
            self.last_queued_at = max(self.last_queued_at, found[1])

    def look(self, run_ref: str | None = None) -> "QueueLook":
        """What waits in the outbox now; with ``run_ref``, that run's alone."""
        look = self._look_once(run_ref)
        return look if look.left else self._look_once(run_ref)  # a write moving between two folders is missed by one

    def _look_once(self, run_ref: str | None) -> "QueueLook":
        look = QueueLook()
        for queue in self.journal.namespaces():  # before the ops: rows landing meanwhile are read as those
            rows, unreadable = read_unlanded_rows(queue.dir, run_ref)
            look.unreadable += unreadable
            for one in rows:
                write = WaitingWrite(*_read_facts(one.op)[:1], queue.dir.name, _read_facts(one.op)[1])
                is_old = one.start < self._row_ends.get(one.path.name, 0)
                (look.left if is_old else look.newer)[f"{one.path.name}:{one.start}"] = write
        for op_id, write in self._find_waiting(look.unreadable):
            if run_ref is None or write.run_ref == run_ref:
                (look.left if op_id in self.queued else look.newer)[op_id] = write
        return look

    def _find_waiting(self, unreadable: list[str]) -> "Iterator[tuple[str, WaitingWrite]]":
        """Every write waiting in the outbox's queues now, by op id. One whose file cannot be read names no run;
        ``unreadable`` gets each folder that cannot be listed."""
        for queue in self.journal.namespaces():
            name = queue.dir.name
            for _, op_id, ref, *_ in queue._waiting_items(unreadable=unreadable):
                yield op_id, WaitingWrite(ref, name)
            for sub in _WAITING_FOLDERS:
                found = _Found()
                names = found.read_names(queue.dir / sub)
                if found.is_unreadable:
                    unreadable.append(str(queue.dir / sub))
                for file in names:
                    op_id = _get_op_id(file)
                    if op_id not in self._facts:
                        try:
                            op = json.loads((queue.dir / sub / file).read_text())
                        except FileNotFoundError:
                            continue  # sent meanwhile
                        except (OSError, ValueError):
                            op = None
                        self._note_facts(op_id, op)
                        if self._is_of_snapshot(op):
                            self.queued.add(op_id)
                            self._origins.add(get_origin(op))
                    ref, key = self._facts[op_id]
                    yield op_id, WaitingWrite(ref, name, key, is_large_file=sub.startswith("multipart/"))

    def _note_facts(self, op_id: str, op: Any) -> None:
        self._facts[op_id] = _read_facts(op)
        if _is_sweep_row(op):
            self.sweep_rows.add(op_id)

    def add_refused(self, run_refs: set) -> None:
        """The writes of ``run_refs`` refused since the start that no look saw waiting: what a killed job's recovery
        queued and sent by itself. Of the snapshot, so counted once, as any other refused beside this command."""
        if not run_refs:
            return
        for op_id, path in self._find_refused().items():
            if op_id in self._refused_before or op_id in self.queued:
                continue
            if op_id not in self._facts:
                try:
                    self._note_facts(op_id, json.loads(path.read_text()))
                except (OSError, ValueError):
                    continue  # put back in line, or half written: the next look has it
            if self._facts[op_id][0] in run_refs:
                self.queued.add(op_id)

    def _find_refused(self) -> dict[str, Path]:
        found = _Found()
        return {_get_op_id(name): queue.dir / sub / name for queue in self.journal.namespaces() for sub in _FAILED_FOLDERS
                for name in found.read_names(queue.dir / sub)}

    def _is_of_snapshot(self, op: Any) -> bool:
        """Whether an op made since holds writes of the snapshot: logged rows put in line, or what a refused op of
        several rows left for later."""
        return isinstance(op, dict) and (op.get(SPLIT_FROM_KEY) in self._origins or holds_rows_before(op, self._row_ends))

    def count_settled_elsewhere(self, report: "DrainReport") -> tuple[int, int]:
        """(delivered, dead-lettered) of the snapshot's writes by a drain other than ``report``'s. A write is
        delivered once its op id is in no waiting, refused or set-aside folder of any of the outbox's queues, in
        two reads one after the other (a write moving between folders is missed by one); a folder that could not
        be read counts nothing as delivered."""
        # Not `retried_letter_records`: a write first refused in this drain, by the worker, then put back by an
        # automatic retry and refused again by this pass is a new loss; a letter at snapshot is in `letters`.
        own = report.delivered_ops | {record.get("op_id") for record in report.dead_letter_records}
        first, second = self._find_queued(), self._find_queued()
        dead = len((second.failed & self.queued) - own - self.letters)
        if first.is_unreadable or second.is_unreadable:
            return 0, dead
        gone = self.queued - first.present - second.present - own
        return len(gone), dead

    def _find_queued(self) -> "_Found":
        """Every op id in the outbox's waiting, refused and set-aside folders now, from file names."""
        found = _Found()
        for queue in self.journal.namespaces():
            spilled, unreadable = read_spilled(queue.dir)
            found.present |= {op.get("op_id") for op in spilled}
            found.present |= {op_id for _, op_id, *_ in queue._waiting_items(unreadable=unreadable)}
            found.is_unreadable |= bool(unreadable)
            for sub in _WAITING_FOLDERS + _FAILED_FOLDERS:
                ids = found.read(queue.dir / sub)
                if sub in _FAILED_FOLDERS:
                    found.failed |= ids
            for folder in {queue.dir / "discarded", queue.dir / "multipart" / "discarded", queue._discard_dir()}:
                found.read(folder)
        return found


@dataclass(frozen=True)
class WaitingWrite:
    """A write waiting in an outbox: its run, the folder name of its queue, and the fingerprint of the key it goes with."""

    run_ref: str | None
    queue_name: str
    key: str | None = None
    is_large_file: bool = False


@dataclass
class QueueLook:
    """What waits in an outbox at one moment, by op id: ``left`` of the barrier's snapshot, and ``newer``."""

    left: dict[str, WaitingWrite] = field(default_factory=dict)
    newer: dict[str, WaitingWrite] = field(default_factory=dict)
    #: Folders that could not be listed: each counts as a write that waits, never as empty.
    unreadable: list[str] = field(default_factory=list)

    def count(self) -> int:
        return len(self.left) + len(self.newer) + len(self.unreadable)


@dataclass
class _Found:
    present: set = field(default_factory=set)
    failed: set = field(default_factory=set)
    is_unreadable: bool = False

    def read(self, folder: Path) -> set:
        ids = {_get_op_id(name) for name in self.read_names(folder)}
        self.present |= ids
        return ids

    def read_names(self, folder: Path) -> list[str]:
        try:
            return [name for name in os.listdir(folder) if name.endswith(".json")]
        except FileNotFoundError:
            return []
        except OSError:
            self.is_unreadable = True
            return []


def _read_facts(op: Any) -> tuple[str | None, str | None]:
    """(``run_ref``, the fingerprint of the key) of a queued op; (None, None) for one that could not be read."""
    from probe.sdk.delivery.outbox.drain.credentials import op_credential

    if not isinstance(op, dict):
        return None, None
    ref = op.get("run_ref")
    return (ref if isinstance(ref, str) else None), op_credential(op)[0]


def _is_sweep_row(op: Any) -> bool:
    body = op.get("body") if isinstance(op, dict) else None
    name = body.get("name") if isinstance(body, dict) else None
    if not isinstance(name, str):
        return False
    from probe.generated.held_outputs import SWEEP_PREFIX  # here: most processes that load the drain read no named row

    return name.startswith(SWEEP_PREFIX)


def _get_op_id(name: str) -> str:
    """The op id in a queue file's name; the whole stem for a name of no known shape."""
    match = _OP_FILE.search(name)
    return match.group(2) if match else name.removesuffix(".json")


class CredentialNotHere(OpHeldHere):
    """This drainer holds no credential it may send the op with (#2035): the op stays queued,
    untouched, for a process that does. ``permanent``: none on this machine will match it as things
    stand (#2041 round 4); only those go with `probe outbox discard --held`. ``is_key_refused``: Probe refused that
    key itself earlier (not for a permission it lacks: ``is_scope_refused``)."""

    def __init__(self, message: str = "", *, permanent: bool = False, is_scope_refused: bool = False,
                 is_key_refused: bool = False):
        super().__init__(message)
        self.permanent = permanent
        self.is_scope_refused = is_scope_refused
        self.is_key_refused = is_key_refused


class CredentialUnconfirmed(CredentialNotHere):
    """A key that may send the op is saved here, but this pass could not use it: the account check got no answer, Probe
    refused that login a moment ago, or this shell names another server. It waits, as any `CredentialNotHere`."""


class CredentialNotRead(CredentialNotHere):
    """The home did not answer the op's credential lookup (`home_look.HomeNotAnswering`): it waits, as any
    `CredentialNotHere`, and its drainer looks again after a transient stop's backoff instead of leaving."""
from probe.sdk.delivery.journal.row_log.landing import queue_rows  # noqa: E402 -- as below
from probe.sdk.delivery.journal.row_log.row_log import read_unlanded_rows  # noqa: E402 -- as below
from probe.sdk.delivery.journal.row_log.row_ops import SPLIT_FROM_KEY, get_origin, holds_rows_before  # noqa: E402 -- as below
from probe.sdk.delivery.journal.spill.spill import read_spilled  # noqa: E402 -- as below
from probe.sdk.delivery.journal.failures.discards import DiscardCounts  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.held import get_server_key  # noqa: E402 -- pieces need each other; the front door loads this one first
