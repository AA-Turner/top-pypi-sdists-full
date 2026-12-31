"""ProducerRegistry: each producer's sequence high-water, settled tally, capture gaps, clean seal and pruning."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import time
from typing import Iterable

from probe.foundation.durable import removal
from probe.foundation.durable.durable import SYNC_FULL, SYNC_NONE, AppendLockBusy, file_lock, now_iso, write_text_atomic
from probe.generated.units import SECONDS_PER_WEEK

#: How many capture-gap records a producer file keeps; `gap_count` keeps the total. The list
#: grew by one per dropped write and the file is rewritten on every drop: 6,000 drops made a
#: refused `log()` 16 ms -> 107 ms.
_GAPS_KEPT = 32
#: A ``producer_id`` filter meaning every producer's (a tokenless Ray worker's move names its own, E9).
ANY_PRODUCER = object()


#: On a producer record `probe outbox status` reads: how many of its queued writes belong to a run waiting for its chat's
#: project (`get_chat_waiting_refs`). Never written to the record file.
WAITING_FOR_PROJECT_KEY = "waiting_for_project"
#: Beside it on a status row: all of the producer's writes still queued (`probe outbox status`), so a wait by design
#: is read from the unsent writes themselves, never from `last_sequence`, which a power loss can wind back.
UNSENT_KEY = "unsent"

#: How many producers `probe outbox status` lists without `--verbose`: only ones with a capture
#: gap or a write not settled yet, and the rest are only counted. A long-lived machine's outbox
#: keeps one record per process that ever wrote, so the full list ran to hundreds of rows.
STATUS_LISTED = 10

#: A closed, fully settled one-run producer with no gap goes once its record is this old (T3): one
#: record per process that ever wrote piled up on a long-lived machine.
PRUNE_AFTER_SECONDS = SECONDS_PER_WEEK
#: How often one process looks for producers to prune in one queue (the drain runs every few seconds).
_PRUNE_EVERY_SECONDS = 3600.0
_pruned_at: dict[str, float] = {}
#: A one-run producer id, as `Client` makes one: `surface:host:pid:uuid8`. Only these are pruned: the
#: per-host CLI id and a `PROBE_OUTBOX_PRODUCER_ID` name come back and read their next sequence from
#: the record, so deleting it would restart them at 1 (re-review OV-R9). A name spelled like one is
#: kept too: its record says ``named`` (`register_producer`).
_ONE_RUN_ID = re.compile(r"[^:\s]+:[^:\s]+:[0-9]+:[0-9a-f]{8}")
#: How many records one prune deletes per hold of the append lock: a `log()` waits at most 10 s for it.
_PRUNE_BATCH = 32
#: On an op whose producer was credited `settled_undelivered` for it (G14): the queue whose record was credited, as its
#: path under the outbox ("" for the root; `get_settled_mark`). Written with the op before the credit, so a restore that
#: queues it again takes that credit back from that queue (`_change_settled_locked`). An older CLI's op has none.
SETTLED_KEY = "settled_counted"
#: How long a restore waits for another queue's append lock to take a credit back; past it the op stays aside.
_TAKE_BACK_LOCK_SECONDS = 10.0


#: On a producer record whose line was restored from a sequence-floor scan that ran out of time
#: (`_find_sequence_floor`): every file it did not read counted as this producer's op still queued, other
#: producers' too, so `settled` can stay below `last_sequence` for good. Status calls its counts approximate
#: rather than short; the prune deletes it once none of its ops is queued.
FLOOR_ESTIMATED_KEY = "floor_estimated"
#: How long `_find_sequence_floor` reads queued ops at most: it runs on a `log()` whose write is still to land.
_FLOOR_SCAN_SECONDS = 1.0


#: On a producer record: the scheduler job its writes were made in (`JobInstance` record), None for none or for more
#: than one (an id several processes share). The home copy holds only writes of a job its scheduler can end (F3c).
JOB_KEY = "job"


def _read_job_and_process() -> tuple[dict | None, dict]:
    """This process's scheduler job (from its variables alone) and its identity, for its producer record."""
    from probe.foundation.identity import ProcessIdentity
    from probe.foundation.job_state import get_current_job

    job = get_current_job()
    try:
        process = ProcessIdentity.get_current().to_record()
    except Exception:  # noqa: BLE001 -- accounting never blocks writes
        process = {"pid": os.getpid()}
    return (job.to_record() if job is not None else None), process


def _note_job(record: dict, job: dict | None, process: dict) -> None:
    """Record ``job`` on a producer ``record``: kept while every process registering under its id ran in that one job,
    None once one did not (a record an older release wrote counts as unknown)."""
    is_new = "registered_at" not in record
    if is_new or record.get(JOB_KEY) == job:
        record[JOB_KEY] = job
    else:
        record[JOB_KEY] = None
    record["process"] = process


def _read_queued_op(path: Path) -> dict | None:
    """The op in the queued file at ``path`` (a waiting record wraps it), else None: gone, or not an op."""
    try:
        body = json.loads(path.read_text())
        op = body.get("op") if isinstance(body.get("op"), dict) else body
    except (OSError, ValueError, AttributeError):
        return None
    return op if isinstance(op, dict) else None


def _as_count(value: object) -> int:
    """A record's count field as an int; 0 for one missing or unreadable (a hand-edited record)."""
    try:
        return int(value or 0)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return 0


def get_settled(record: dict) -> int:
    """How many of a producer's ops left the queue for good: delivered, or settled without delivery
    (`settled_undelivered`: set aside, discarded, replaced; G14). A record without that field (an
    older CLI's) counts delivered alone, as before."""
    return _as_count(record.get("delivered")) + _as_count(record.get("settled_undelivered"))


def _build_status_row(record: dict) -> dict:
    return {
        "producer_id": record.get("producer_id"),
        "role": record.get("role"),
        "last_sequence": record.get("last_sequence"),
        # A FLOOR, written after the op file is unlinked. Beside last_sequence it answers the only
        # question worth asking of a writer that has gone away: did what it queued actually land.
        "delivered": record.get("delivered"),
        # Delivered plus settled without delivery: what `_is_short` and the prune both read.
        "settled": get_settled(record),
        "state": record.get("state"),
        "gaps": record.get("gaps") or [],
        # Which queue under the outbox read holds it (`credential-v1/<fingerprint>`); absent for the queue read itself.
        **({"queue": record["queue"]} if record.get("queue") else {}),
        # Its counts are approximate (`FLOOR_ESTIMATED_KEY`): `settled` may stay below `last_sequence` for good.
        **({FLOOR_ESTIMATED_KEY: True} if record.get(FLOOR_ESTIMATED_KEY) else {}),
        # Its queued writes of a run waiting for its chat's project (`WAITING_FOR_PROJECT_KEY`).
        **({WAITING_FOR_PROJECT_KEY: record[WAITING_FOR_PROJECT_KEY]} if record.get(WAITING_FOR_PROJECT_KEY) else {}),
        **({UNSENT_KEY: record[UNSENT_KEY]} if record.get(WAITING_FOR_PROJECT_KEY) and UNSENT_KEY in record else {}),
    }


def _is_short(row: dict) -> bool:
    """Not every op it queued has settled yet (delivered or not). Status and the prune share it. Never for a
    record whose counts are approximate (`FLOOR_ESTIMATED_KEY`): its shortfall is no write lost, and the prune
    asks its queue instead (`_prune_producers_now`)."""
    if row.get(FLOOR_ESTIMATED_KEY):
        return False
    return _as_count(row.get("settled")) < _as_count(row.get("last_sequence"))


def _count_by_producer(ops: Iterable[dict | None]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for op in ops:
        producer_id = op.get("producer_id") if isinstance(op, dict) else None
        if producer_id and isinstance(producer_id, str):
            counts[producer_id] = counts.get(producer_id, 0) + 1
    return counts


def _is_waiting(row: dict) -> bool:
    """Short, with no gap, only by writes of a run waiting for its chat's project (`WAITING_FOR_PROJECT_KEY`): held by
    design, not undelivered (12-15 smoke: an SDK producer read `undelivered` and `flagged` for that wait alone). Both
    counts must say so: every write it still has queued (`UNSENT_KEY`) is such a run's (`last_sequence` is not
    fsynced and can go back after a power loss, hiding an ordinary one), and so is its shortfall (`last_sequence -
    settled`, which also counts a write held outside its queue)."""
    if row["gaps"] or not _is_short(row) or UNSENT_KEY not in row:
        return False
    waiting = _as_count(row.get(WAITING_FOR_PROJECT_KEY))
    short = _as_count(row.get("last_sequence")) - _as_count(row.get("settled"))
    return 0 < waiting and _as_count(row.get(UNSENT_KEY)) <= waiting and short <= waiting


def _is_undelivered(row: dict) -> bool:
    """Not every op it queued has settled yet, beyond a run's wait for its chat's project (`_is_waiting`)."""
    return _is_short(row) and not _is_waiting(row)


def _is_flagged(row: dict) -> bool:
    """A producer worth a look: it lost a write (a gap), or not all it queued has settled yet beyond a wait by
    design (`_is_waiting`)."""
    return bool(row["gaps"]) or _is_undelivered(row)


def _get_listing_order(record: dict) -> tuple[bool, str]:
    """A lost write (a gap) before a short tally, then the latest activity first: past the cap,
    the producers left out are the older ones, never an arbitrary slice of the file names."""
    gaps = record.get("gaps") or []
    last_gap = gaps[-1] if gaps and isinstance(gaps[-1], dict) else {}
    times = (record.get("closed_at"), last_gap.get("at"), record.get("registered_at"))
    return bool(gaps), max(str(moment or "") for moment in times)


def get_status_report(records: list[dict], *, should_list_all: bool) -> dict:
    """`probe outbox status`'s producer fields: `producer_counts`, and `producers` -- every one
    under `should_list_all`, else at most `STATUS_LISTED` with a gap or a write not yet delivered,
    gaps first and newest first; `flagged` counts all of those, listed or not. A producer whose
    unsettled writes all wait for their run's chat project counts `waiting`, never `undelivered`
    or `flagged`."""
    if not records:
        return {}
    rows = [_build_status_row(record) for record in records]
    flagged = [row for row in rows if _is_flagged(row)]
    if should_list_all:
        listed = rows
    else:
        newest_first = map(_build_status_row, sorted(records, key=_get_listing_order, reverse=True))
        listed = [row for row in newest_first if _is_flagged(row)][:STATUS_LISTED]
    counts = {
        "total": len(rows),
        "open": sum(row["state"] != "closed" for row in rows),
        "with_gaps": sum(bool(row["gaps"]) for row in rows),
        "undelivered": sum(_is_undelivered(row) for row in rows),
        "waiting": sum(_is_waiting(row) for row in rows),
        "flagged": len(flagged),
        "not_listed": len(rows) - len(listed),
    }
    return {"producer_counts": counts, "producers": listed}


class ProducersMixin:
    """Part of Journal: its methods run with `self` the Journal; fold_parts() copies them into Journal."""

    # -- producer registry (parity F4) --------------------------------------
    def _producer_file(self, producer_id: str) -> Path:
        return self.producers_dir / f"{_safe_component(producer_id)}.json"

    def _ensure_producers_dir(self) -> None:
        self.producers_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            os.chmod(self.producers_dir, 0o700)
        except OSError:
            pass

    def _read_producer_locked(self, producer_id: str) -> dict:
        try:
            return json.loads(self._producer_file(producer_id).read_text())
        except (OSError, json.JSONDecodeError, ValueError):
            return {}

    def _update_producer_locked(
        self,
        producer_id: str,
        record: dict,
        *,
        role: str | None = None,
        last_sequence: int | None = None,
        delivered: int | None = None,
        settled_undelivered: int | None = None,
        gap: dict | None = None,
        state: str | None = None,
        sync: str = SYNC_FULL,
    ) -> None:
        record.setdefault("schema", SCHEMA)
        record.setdefault("producer_id", producer_id)
        record.setdefault("role", role)
        record.setdefault("registered_at", now_iso())
        record.setdefault("last_sequence", 0)
        record.setdefault("delivered", 0)
        record.setdefault("gaps", [])
        record.setdefault("gap_count", len(record["gaps"]))
        record.setdefault("closed_at", None)
        if last_sequence is not None:
            record["last_sequence"] = max(int(record["last_sequence"]), last_sequence)
        if delivered is not None:
            # Additive, and re-read from disk under the lock by every caller: the drainer and a
            # live writer touch the same record from different processes, so an in-memory counter
            # would clobber.
            record["delivered"] = int(record.get("delivered") or 0) + int(delivered)
        if settled_undelivered is not None:
            # A field of its own beside `delivered`, never folded into it: an older drain sharing
            # the outbox adds to `delivered` only, and each op lands in exactly one of the two.
            # Written only once one such op settles: a record without it reads as 0.
            # Never below 0: a restore takes back only what a marked op was credited (`SETTLED_KEY`).
            record["settled_undelivered"] = max(0, int(record.get("settled_undelivered") or 0) + int(settled_undelivered))
        if gap is not None:
            # A count plus the most recent few: the full list grew by one per dropped write and
            # is rewritten with every drop.
            record["gap_count"] = int(record.get("gap_count") or 0) + 1
            record["gaps"] = [*record["gaps"], gap][-_GAPS_KEPT:]
        if state is not None:
            record["state"] = state
            record["closed_at"] = now_iso() if state == "closed" else None
        else:
            record.setdefault("state", "open")
        write_text_atomic(
            self._producer_file(producer_id),
            json.dumps(record, indent=2) + "\n",
            mode=0o600,
            sync=sync,
        )

    def register_producer(self, producer_id: str, *, role: str = "sdk", is_named: bool = False) -> None:
        """Join this journal's producer registry. Sequences make silent capture loss VISIBLE:
        every later append stamps ``producer_id`` + a per-producer sequence and the registry
        records the high-water mark. A registry saying N with no op (queued, dead-lettered or
        delivered) ever stamped N is a write lost between caller and journal; ``note_capture_gap``
        records those the caller catches itself. Re-registering an existing id resumes its
        sequence (restarts, and ids shared across short-lived processes, continue the same line).
        ``is_named``: the caller chose the id (`PROBE_OUTBOX_PRODUCER_ID`), so it comes back: its record
        says so and is never pruned, however it is spelled.
        """
        self._ensure()
        self._ensure_producers_dir()
        self._producer_id = producer_id
        self._producer_role = role
        job, process = _read_job_and_process()

        def register() -> None:
            with file_lock(self.append_lock):
                record = self._read_producer_locked(producer_id)
                if is_named:
                    record["named"] = True
                _note_job(record, job, process)
                self._update_producer_locked(
                    producer_id, record, role=role, state="open"
                )

        self._retry_if_folder_gone(register)

    def _take_next_sequence_locked(self, record: dict) -> int:
        """This producer's next sequence from its ``record``, under the append lock: above the ops it still had
        queued when its record went with a deleted folder (`_ensure_again`), so no number is minted twice. The
        numbers below those went with the folder: settled, so the record can still be pruned."""
        last = _as_count(record.get("last_sequence"))
        floor, self._sequence_floor = self._sequence_floor, None
        if floor is not None and last < floor[0]:
            high, here, is_estimated = floor
            if is_estimated:
                record[FLOOR_ESTIMATED_KEY] = True
            settled = get_settled(record)
            record["last_sequence"] = high
            record["settled_undelivered"] = (
                _as_count(record.get("settled_undelivered")) + max(0, high - here - settled)
            )
            last = high
        self._sequence_taken = max(self._sequence_taken, last + 1)
        return last + 1

    def _find_sequence_floor(self, producer_id: str) -> tuple[int, int, bool] | None:
        """(highest sequence, how many ops, whether both are estimated) ``producer_id`` holds in `ops/`, `failed/`
        and `waiting/`; None when it holds none. Only after its record was found gone (`_ensure_again`), outside the append lock:
        a deep queue's parse must never hold a `log()` waiting on it.

        Bounded (`_FLOOR_SCAN_SECONDS`, at most half of what is left of the `log()` bound): the sequence is this
        machine's own loss accounting, never worth a write. A scan that runs out of time takes the highest
        sequence this Journal took itself (`_sequence_taken`) as well, so a one-run producer's line (an SDK
        process: no one else writes it) still goes above every op it queued. A producer id another process
        shares (the CLI's per-host one) may then get a floor below an op of the other process it did not read:
        a number minted twice in the local accounting, accepted over a dropped write. Each op it did not read
        counts as still queued, so no op is reported settled that may not be; the record says its counts are
        estimated (`FLOOR_ESTIMATED_KEY`)."""
        budget = _FLOOR_SCAN_SECONDS
        left = get_time_left()
        if left is not None:
            budget = min(budget, left / 2)
        deadline = time.monotonic() + budget
        sequences: dict[str, int] = {}
        unread = 0
        for folder in (self.ops_dir, self.failed_dir, self.waiting_dir):
            try:
                names = [name for name in os.listdir(folder) if name.endswith(".json")]
            except OSError:
                continue
            for position, name in enumerate(names):
                if time.monotonic() >= deadline:
                    unread += len(names) - position
                    break
                op = _read_queued_op(folder / name)
                if op is not None and op.get("producer_id") == producer_id:
                    sequences[str(op.get("op_id"))] = _as_count(op.get("producer_sequence"))
        if unread:
            high = max([self._sequence_taken, *sequences.values()])
            return (high, len(sequences) + unread, True) if high else None
        return (max(sequences.values()), len(sequences), False) if sequences else None

    def note_capture_gap(self, reason: str) -> None:
        """Burn a sequence for a write that never reached the journal, so the loss is a visible
        hole, not silence (Miles' capture_gaps)."""
        if self._producer_id is None or removal.was_removed():
            return  # removed: Probe was uninstalled under this process, nothing is written again
        producer_id = self._producer_id

        def note() -> None:
            # Bounded like a `log()` append: a drop is recorded from the training loop.
            with self._lock_append_bounded():
                record = self._read_producer_locked(producer_id)
                sequence = self._take_next_sequence_locked(record)
                self._update_producer_locked(
                    producer_id,
                    record,
                    role=self._producer_role,
                    last_sequence=sequence,
                    # scanning disabled: gap={"sequence": sequence, "reason": scrub_text(reason), "at": now_iso()},
                    gap={"sequence": sequence, "reason": reason, "at": now_iso()},
                )

        self._retry_if_folder_gone(note)

    def note_delivered(self, producer_id: str, count: int = 1) -> None:
        """Add ``count`` landed ops to one producer's tally, per delivered op (a pass may die mid-way). A
        floor: written after the op file is gone, so a crash under-counts by at most one."""
        if not producer_id or count <= 0:
            return
        self._ensure_producers_dir()
        with file_lock(self.append_lock):
            record = self._read_producer_locked(producer_id)
            self._update_producer_locked(producer_id, record, delivered=count)

    def count_settled_undelivered(self, ops: Iterable[dict | None]) -> None:
        """`_count_settled_undelivered_locked`, taking the append lock. Never raises."""
        ops = list(ops)
        if not _count_by_producer(ops):
            return
        try:
            with file_lock(self.append_lock):
                self._count_settled_undelivered_locked(ops)
        except Exception:  # noqa: BLE001 -- accounting never breaks a settle
            pass

    def _count_settled_undelivered_locked(self, ops: Iterable[dict | None]) -> None:
        """Count ops that left this queue for good WITHOUT being delivered (set aside, discarded,
        replaced, dropped) in their producers' ``settled_undelivered``, after they moved (G14):
        counted on ``delivered`` alone, such a producer read "undelivered" forever and was never
        pruned. Only records this queue holds: none is created. Under the append lock. Never raises."""
        try:
            for producer_id, count in _count_by_producer(ops).items():
                record = self._read_producer_locked(producer_id)
                if record:
                    self._update_producer_locked(producer_id, record, settled_undelivered=count)
        except Exception:  # noqa: BLE001 -- accounting never breaks a settle
            pass

    def get_settled_mark(self) -> str:
        """This queue's path under its outbox, "" for the root: the `SETTLED_KEY` of an op it credits."""
        relative = self.dir.relative_to(self.outbox_root).as_posix()
        return "" if relative == "." else relative

    def mark_settled(self, op: dict) -> dict:
        """Stamp `SETTLED_KEY` on ``op`` (in memory) when it has a producer this queue credits; the caller writes it with
        the op, before the credit. Returns ``op``."""
        if _count_by_producer([op]):
            op[SETTLED_KEY] = self.get_settled_mark()
        return op

    def _move_settled_locked(self, path: Path, target: Path) -> dict | None:
        """Move the op file at ``path`` to ``target`` (the move claims it: the drain unlinks a delivered op with no
        lock), then mark it there (`mark_settled`), its mtime kept. Returns the op to credit once the move is durable;
        None when there is nothing to credit: no producer, marked already, or unreadable. Raises `FileNotFoundError`
        when it is gone meanwhile (delivered), and what the move raised. Under the append lock."""
        os.replace(path, target)
        try:
            op = json.loads(target.read_text())
            if not isinstance(op, dict) or SETTLED_KEY in op or not _count_by_producer([op]):
                return None
            st = target.stat()
            # No file fsync: a mark lost to a power loss is healed at the next restore (`clamp_settled_locked`).
            write_text_atomic(target, json.dumps(self.mark_settled(op), indent=2) + "\n", mode=0o600, sync=SYNC_NONE)
            os.utime(target, ns=(st.st_atime_ns, st.st_mtime_ns))
        except (OSError, ValueError):
            return None  # moved, not credited: an under-count, the floor the tally keeps
        return op

    def _change_settled_locked(self, op: dict, queues: "dict[str, ProducersMixin]", delta: int) -> bool:
        """Add ``delta`` to ``settled_undelivered`` of the record ``op``'s mark names (`SETTLED_KEY`): -1 takes back
        the credit of an op a restore queues again, +1 gives it back when that move failed. ``self``: the outbox
        root, its append lock held; ``queues``: its queues by mark (`get_settled_mark`). True when nothing is owed
        (no mark, no producer, its queue or record gone) or it was changed; False when it could not be (another
        queue's lock busy, a failed write): the caller leaves the op where it is. Never raises."""
        mark = op.get(SETTLED_KEY)
        producer_id = op.get("producer_id")
        queue = queues.get(mark) if isinstance(mark, str) else None
        if queue is None or not isinstance(producer_id, str) or not producer_id:
            return True
        try:
            if queue is self:
                return queue._add_settled_locked(producer_id, delta)
            with file_lock(queue.append_lock, timeout=_TAKE_BACK_LOCK_SECONDS):
                return queue._add_settled_locked(producer_id, delta)
        except Exception:  # noqa: BLE001 -- accounting never breaks a restore
            return False

    def _add_settled_locked(self, producer_id: str, delta: int) -> bool:
        record = self._read_producer_locked(producer_id)
        if record:
            self._update_producer_locked(producer_id, record, settled_undelivered=delta)
        return True

    def clamp_settled_locked(self, producer_ids: "set[str]") -> None:
        """Heal an over-counted tally (after a restore): each named producer's ``settled_undelivered`` lowered so that
        delivered + settled_undelivered <= last_sequence - its ops still here (`ops/`, `failed/`, `waiting/`). Only
        ever lowers it: an op the drain unlinked but has not counted yet only loosens the bound. Mends a credit an
        older CLI gave unmarked (0.832-0.838), a lost mark and a swallowed take-back. Under the append lock. Never
        raises."""
        try:
            records = {pid: record for pid in producer_ids if (record := self._read_producer_locked(pid))}
            if not records:
                return
            here = self._count_ops_here(set(records))
            for producer_id, record in records.items():
                room = max(0, _as_count(record.get("last_sequence")) - here.get(producer_id, 0)
                           - _as_count(record.get("delivered")))
                settled = _as_count(record.get("settled_undelivered"))
                if settled > room:
                    self._update_producer_locked(producer_id, record, settled_undelivered=room - settled)
        except Exception:  # noqa: BLE001 -- accounting never breaks a restore
            pass

    def _count_ops_here(self, producer_ids: "set[str]") -> dict[str, int]:
        """{producer id: its ops in this queue's `ops/`, `failed/` and `waiting/`}, for ``producer_ids`` only."""
        found: dict[str, int] = {}
        for folder in (self.ops_dir, self.failed_dir, self.waiting_dir):
            try:
                names = [name for name in os.listdir(folder) if name.endswith(".json")]
            except OSError:
                continue
            for name in names:
                op = _read_queued_op(folder / name)  # a waiting record wraps its op
                producer_id = op.get("producer_id") if op is not None else None
                if producer_id in producer_ids:
                    found[producer_id] = found.get(producer_id, 0) + 1
        return found

    def prune_producers(self, *, now: float | None = None) -> int:
        """The cleanup pass's producer step: delete each record that is a one-run id, closed, fully
        settled (`_is_short`, as status reads it), with no capture gap, and unwritten for
        `PRUNE_AFTER_SECONDS` (T3). At most once per process per hour per queue. Returns how many
        went. Never raises."""
        moment = time.time() if now is None else now
        key = str(self.producers_dir)
        if moment - _pruned_at.get(key, float("-inf")) < _PRUNE_EVERY_SECONDS:
            return 0
        _pruned_at[key] = moment
        try:
            return self._prune_producers_now(moment)
        except Exception:  # noqa: BLE001 -- hygiene is best-effort
            return 0

    def _prune_producers_now(self, moment: float) -> int:
        """`prune_producers` without the hourly limit: picked unlocked, deleted under the append
        lock after a second read, so a record written meanwhile stays. The lock is let go every
        `_PRUNE_BATCH` records, so a `log()` waiting on it never runs out of time."""
        try:
            paths = [p for p in self.producers_dir.iterdir() if p.name.endswith(".json")]
        except OSError:
            return 0
        doomed = [path for path in paths if _is_prunable(path, moment)]
        doomed = self._drop_estimated_with_ops(doomed)
        removed = 0
        for start in range(0, len(doomed), _PRUNE_BATCH):
            with file_lock(self.append_lock):
                for path in doomed[start : start + _PRUNE_BATCH]:
                    if _is_prunable(path, moment):
                        path.unlink(missing_ok=True)
                        removed += 1
        return removed

    def _drop_estimated_with_ops(self, paths: list[Path]) -> list[Path]:
        """``paths`` less each record with approximate counts (`FLOOR_ESTIMATED_KEY`, never short by `_is_short`)
        whose producer still has an op queued here: its tally is not over yet. One listing of the queue, only when
        such a record is up for pruning; a closed one-run producer queues nothing more meanwhile."""
        estimated: dict[str, Path] = {}
        for path in paths:
            try:
                record = json.loads(path.read_text())
            except (OSError, ValueError):
                continue
            if isinstance(record, dict) and record.get(FLOOR_ESTIMATED_KEY):
                estimated[str(record.get("producer_id"))] = path
        if not estimated:
            return paths
        busy = {estimated[producer_id] for producer_id in self._count_ops_here(set(estimated))}
        return [path for path in paths if path not in busy]

    def seal_producer(self) -> None:
        """Mark this producer cleanly closed. A producer left "open" whose process is gone is a
        crashed writer: the report shows exactly that."""
        producer_id = self._producer_id
        if producer_id is None or removal.was_removed():
            return

        def write_closed() -> None:
            # Bounded: `Client.close` runs it after the drain, and a wedged lock must not keep the
            # process from exiting. Skipped, the producer reads as a crashed writer.
            with self._lock_append_bounded():
                record = self._read_producer_locked(producer_id)
                self._update_producer_locked(producer_id, record, role=self._producer_role, state="closed")

        try:
            self._retry_if_folder_gone(write_closed)  # a deleted queue is made again, never after an uninstall
        except (AppendLockBusy, FileNotFoundError):
            pass

    def producer_report(self) -> list[dict]:
        """Every producer this journal knows: sequence high-water, ``delivered`` tally, capture
        gaps, open/closed state. Unparseable records are skipped, not raised: diagnostics, never a
        blocker."""
        if not self.producers_dir.exists():
            return []
        out: list[dict] = []
        for path in sorted(self.producers_dir.iterdir()):
            if not path.name.endswith(".json"):
                continue
            try:
                out.append(json.loads(path.read_text()))
            except (OSError, json.JSONDecodeError, ValueError):
                continue
        return out


def _is_prunable(path: Path, moment: float) -> bool:
    """Whether the record at ``path`` may go (`prune_producers`): mtime first, so a young record
    is never parsed. A record it cannot read (a field of the wrong type) stays, and never stops
    the others from going."""
    try:
        if moment - path.stat().st_mtime <= PRUNE_AFTER_SECONDS:
            return False
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    if not isinstance(record, dict) or record.get("named"):
        return False
    if not _ONE_RUN_ID.fullmatch(str(record.get("producer_id") or "")):
        return False
    if record.get("state") != "closed" or record.get("gaps") or (record.get("gap_count") or 0) != 0:
        return False
    if not isinstance(record.get("last_sequence"), int):
        return False
    return not _is_short(_build_status_row(record))


from probe.sdk.delivery.journal.hung_mount import get_time_left  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import SCHEMA  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import _safe_component  # noqa: E402 -- pieces need each other; the front door loads this one first
