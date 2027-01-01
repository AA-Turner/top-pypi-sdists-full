"""Count one worker's queues per run from the folders themselves (R10): queued (ops, multipart,
waiting for a scan), held, refused, discarded (set aside: refused for good). "Delivered" is none
of these left."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from probe.sdk.answer_records.patch_outcomes import is_script_offer

#: Dead-letter folders: `probe outbox retry` keeps a letter's name, so one retried and refused
#: again may be the same name with another error (and finality): re-read when its mtime moved.
_LETTER_FOLDERS = frozenset({"failed", "multipart/failed"})

#: Folder (under a queue) -> the count it feeds.
_FOLDERS = (
    ("ops", "pending"),
    ("multipart/ops", "pending"),
    ("held", "held"),
    ("multipart/held", "held"),
    ("failed", "failed"),
    ("multipart/failed", "failed"),
    ("discarded", "discarded"),
)


@dataclass
class RunCount:
    """One run's writes in the folders, at the moment of the count."""

    #: Writes that hold the run's result: blocking ones and multipart uploads (the user's files).
    pending: int = 0
    pending_bytes: int = 0
    held: int = 0
    #: Refused writes that hold the run's result (``blocking`` not False) and a retry may still
    #: deliver, as the close counts them (`REFUSED`).
    failed: int = 0
    #: Of ``failed``: writes kept unsent because their live send may already be in Probe and a second send could
    #: write them twice (`KEY_EXPIRED_KEY`: `KeyNotKept`, `KeyExpired`). The server never refused them.
    unsent: int = 0
    discarded: int = 0
    #: Writes that hold the run's result and the server refuses for good (`discards.is_final_letter`:
    #: a past epoch, the run in the trash), dead-lettered or in discarded/ (`SET_ASIDE`). A past
    #: epoch's only when the run's current epoch is known (``min_epochs``): else it may be any
    #: earlier attempt's, and discarded/ is never pruned.
    set_aside: int = 0
    #: Every dead letter of the run, blocking or not, final or not: what `probe outbox status` shows.
    dead_letters: int = 0
    #: Best-effort writes still in line (`held.is_best_effort`): waited for, never a reason to raise;
    #: one set aside after a failure, alone or with its lane, is `best_effort_aside`.
    best_effort: int = 0
    #: Those set aside: still to send, waited for by nothing.
    best_effort_aside: int = 0
    #: A finished run's log copies in line or held (`ops.is_after_finish`): counted nowhere else, waited for by nothing.
    after_finish: int = 0
    #: Big captured outputs in line or held (`ops.is_sent_after_close`): the same, though a write still to deliver.
    after_close: int = 0


@dataclass(frozen=True)
class _OpFacts:
    run_ref: str | None
    size: int
    blocking: bool
    lane: Any = None
    best_effort: bool = False
    epoch: int | None = None
    is_final: bool = False
    is_stale_epoch: bool = False
    is_unsent: bool = False
    #: An upload's file name, its run anchor (`upload.anchor_id`) and whether it is a checkpoint file (a checkpoint
    #: kind in any spelling `normalize_artifact_kind` takes, or a member of a checkpoint set): `UnsentWrite`.
    name: str | None = None
    anchor: str | None = None
    is_checkpoint: bool = False
    #: (server, team, credential) the write was queued for, kept only when its ref or upload anchor is a petname
    #: (unique per team only); an id or a `local:` ref names one run on its own.
    service: tuple | None = None
    #: A big-file dead letter its run's landing still requeues (`multipart.is_resent_when_its_run_lands`): not
    #: counted (multipart writes never hold the result), only listed for a caller that waits for every file.
    is_resent_when_run_lands: bool = False
    is_after_finish: bool = False
    is_sent_after_close: bool = False
    #: A joining script's words for its run (`patch_outcomes.is_script_offer`): set aside, the run has its own.
    is_script_offer: bool = False


@dataclass(frozen=True)
class UnsentWrite:
    """One write a count saw still to deliver (`QueueTally.count(writes=...)`): ``state`` is the count it fed --
    ``pending`` (in line, or waiting for its credential scan), ``held`` (set aside after a stall) or ``failed`` (a
    dead letter a retry may still deliver) -- under the same rules, so it never disagrees with the counts."""

    state: str
    facts: _OpFacts
    queue_dir: str


class QueueTally:
    """Per-run counts over the queues one worker serves (its own namespaces). Names are listed on
    every count; an op file is parsed once, the first time its name is seen (plan 1.9's rule), or in
    a dead-letter folder again when its mtime moved (`_LETTER_FOLDERS`)."""

    def __init__(self, journal: Any) -> None:
        self._journal = journal
        self._facts: dict[tuple[str, str], _OpFacts] = {}
        #: A dead letter's ``st_mtime_ns`` when its facts were read.
        self._stamps: dict[tuple[str, str], int] = {}
        #: A run's pinned context (from its first op seen), for the stall report's credential.
        self.contexts: dict[str, dict] = {}
        #: The op files the last count could not read (torn, a link, a FIFO, not JSON), skipped as before: only a
        #: caller that must not guess (`probe run resume`) refuses on them.
        self.unreadable: list[str] = []

    def count(
        self, min_epochs: dict | None = None, *, writes: list[UnsentWrite] | None = None,
    ) -> tuple[dict[str | None, RunCount], int]:
        """(run_ref -> its counts, writes queued in all), refreshed from disk. ``min_epochs``:
        run -> its current write epoch; an older attempt's writes are left out (the server refuses
        them as superseded, so nothing waits for them: `RunOps` ``min_epoch``). ``writes``: also given each
        write counted pending, held or failed (`UnsentWrite`)."""
        counts: dict[str | None, RunCount] = {}
        queued = 0
        self.unreadable = []
        for queue in self._journal.own_namespaces():
            base = Path(queue.dir)
            lanes_held = held_lanes(base)
            for relative, field_name in _FOLDERS:
                for facts in self._read_folder(base / relative, should_recheck=relative in _LETTER_FOLDERS):
                    if facts.is_after_finish and field_name == "failed":
                        continue  # nothing waits for it, dead letter or not
                    if field_name == "failed":
                        counts.setdefault(facts.run_ref, RunCount()).dead_letters += 1
                        if not facts.blocking:
                            if writes is not None and facts.is_resent_when_run_lands:
                                writes.append(UnsentWrite("failed", facts, str(base)))
                            continue
                    if _is_superseded(facts, min_epochs) or (field_name == "discarded" and facts.is_script_offer):
                        continue
                    if facts.is_after_finish:
                        if field_name in ("pending", "held"):
                            counts.setdefault(facts.run_ref, RunCount()).after_finish += 1
                            queued += field_name == "pending"  # still work for the worker
                        continue
                    if facts.is_sent_after_close and field_name in ("pending", "held"):
                        counts.setdefault(facts.run_ref, RunCount()).after_close += 1
                        queued += field_name == "pending"
                        if writes is not None:
                            writes.append(UnsentWrite(field_name, facts, str(base)))
                        continue
                    if field_name in ("failed", "discarded") and facts.is_final:
                        if facts.blocking and (not facts.is_stale_epoch or _has_floor(facts, min_epochs)):
                            counts.setdefault(facts.run_ref, RunCount()).set_aside += 1
                        if field_name == "failed":
                            continue
                    if facts.best_effort and field_name in ("pending", "held"):
                        # Waited for while in line; once set aside after a failure, never.
                        if field_name == "pending" and facts.lane not in lanes_held:
                            counts.setdefault(facts.run_ref, RunCount()).best_effort += 1
                            queued += 1
                        else:
                            counts.setdefault(facts.run_ref, RunCount()).best_effort_aside += 1
                        continue
                    if field_name == "pending" and facts.lane in lanes_held:
                        # Its run's lane is held after a stall: waiting an hour, not in line.
                        run = counts.setdefault(facts.run_ref, RunCount())
                        run.held += 1
                        if writes is not None:
                            writes.append(UnsentWrite("held", facts, str(base)))
                        continue
                    run = counts.setdefault(facts.run_ref, RunCount())
                    setattr(run, field_name, getattr(run, field_name) + 1)
                    if writes is not None and field_name in ("pending", "held", "failed"):
                        writes.append(UnsentWrite(field_name, facts, str(base)))
                    if field_name == "failed" and facts.is_unsent:
                        run.unsent += 1
                    if field_name == "pending":
                        run.pending_bytes += facts.size
                        queued += 1
            if not getattr(queue, "receipt_enabled", False):
                queued += self._count_waiting(queue, counts, writes)
            if writes is not None:
                self._list_unlanded(queue, writes)
        for ref in [ref for ref in self.contexts if ref not in counts]:
            del self.contexts[ref]
        return counts, queued

    def _read_folder(self, folder: Path, *, should_recheck: bool = False) -> list[_OpFacts]:
        """The facts of each op file in ``folder``; ``should_recheck``: a file whose mtime moved since it was
        read is read again."""
        try:
            names = [n for n in os.listdir(folder) if n.endswith(".json")]
        except FileNotFoundError:
            names = []
        except OSError:
            names = []
            self.unreadable.append(str(folder))  # no permission, an I/O error: unknown, never empty
        where = str(folder)
        present = set(names)
        for key in [k for k in self._facts if k[0] == where and k[1] not in present]:
            del self._facts[key]
            self._stamps.pop(key, None)
        out: list[_OpFacts] = []
        for name in names:
            key = (where, name)
            facts = self._facts.get(key)
            stamp = None
            if should_recheck:
                try:
                    stamp = os.stat(folder / name).st_mtime_ns
                except OSError:
                    continue  # gone meanwhile
                if facts is not None and self._stamps.get(key) != stamp:
                    facts = None
            if facts is None:
                facts = self._parse(folder / name)
                if facts is None:
                    continue  # gone meanwhile, or torn: read again next time
                self._facts[key] = facts
                if stamp is not None:
                    self._stamps[key] = stamp
            out.append(facts)
        return out

    def _parse(self, path: Path) -> _OpFacts | None:
        try:
            op = json.loads(read_plain_file(path))
        except FileNotFoundError:
            return None  # gone meanwhile
        except (OSError, ValueError):
            op = None
        if not isinstance(op, dict):
            self.unreadable.append(str(path))  # torn, a link, a FIFO: read again next time
            return None
        return self._get_facts(op)

    def _get_facts(self, op: dict) -> _OpFacts:
        ref = op.get("run_ref")
        if ref is not None and not isinstance(ref, str):
            ref = None
        if ref is not None and ref not in self.contexts and isinstance(op.get("context"), dict):
            self.contexts[ref] = op["context"]
        error = str(op.get("last_error") or "")
        upload = op.get("upload") if isinstance(op.get("upload"), dict) else {}
        name = upload.get("name") if isinstance(upload.get("name"), str) else None
        anchor = upload.get("anchor_id") if isinstance(upload.get("anchor_id"), str) else None
        return _OpFacts(
            ref, _size_of(op), op.get("blocking", True) is not False, _lane_of(op), is_best_effort(op),
            _write_epoch_of(op), is_final_letter(op, error), is_stale_epoch_letter(error), bool(op.get(KEY_EXPIRED_KEY)),
            name, anchor, bool(upload) and _is_checkpoint_upload(upload), _get_petname_service(op, ref, anchor),
            _is_resent_when_run_lands(op), is_after_finish(op),
            is_sent_after_close(op), is_script_offer(op),
        )

    def _count_waiting(self, queue: Any, counts: dict, writes: list[UnsentWrite] | None = None) -> int:
        """Uploads still waiting for their credential scan: queued too, sizes unknown. ``writes``: each also given
        as a pending `UnsentWrite`, from its waiting record (only read for that)."""
        waiting = 0
        try:
            items = list(queue._waiting_items(unreadable=self.unreadable))
        except Exception:  # noqa: BLE001 -- the waiting room is the drain's to repair
            return 0
        for item in items:
            ref = item[2] if len(item) > 2 and isinstance(item[2], str) else None
            counts.setdefault(ref, RunCount()).pending += 1
            waiting += 1
            if writes is not None:
                writes.append(UnsentWrite("pending", self._read_waiting(queue, item, ref), str(queue.dir)))
        return waiting

    def _list_unlanded(self, queue: Any, writes: list[UnsentWrite]) -> None:
        """Writes not in the queue's folders yet, which its writer or the next drain puts in line: spilled past a busy
        append lock (`spill/`, landed by `move_orphans`), receipt appends a crash cut short (`intents/`, restored by
        `recover_intents`) and logged rows, each one (`row_log`). Given to ``writes`` as pending only, never counted:
        the worker's counts stay as they were (an uploader slot reads `spill/` itself, `uploader_slot.record`)."""
        ops, unreadable = read_spilled(queue.dir)
        if getattr(queue, "receipt_enabled", False):
            interrupted, bad = queue.list_interrupted_intents()
            ops, unreadable = ops + interrupted, unreadable + bad
        rows, bad = read_unlanded_rows(queue.dir)
        unreadable = unreadable + bad
        ops = ops + [one.op for one in rows for _ in range(one.count)]
        self.unreadable.extend(unreadable)
        writes.extend(UnsentWrite("pending", self._get_facts(op), str(queue.dir)) for op in ops)

    def _read_waiting(self, queue: Any, item: tuple, ref: str | None) -> _OpFacts:
        """A waiting upload's facts from its record (or the op it was promoted to halfway); an unreadable one is named
        in `unreadable` and stands as a write of ``ref`` (None when its run could not be read either)."""
        for path in queue._waiting_paths(item[1])[:2]:
            try:
                body = json.loads(read_plain_file(path))
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                body = None
            op = (body.get("op") or body) if isinstance(body, dict) else None
            if isinstance(op, dict):
                return self._get_facts(op)
            self.unreadable.append(str(path))
            break
        return _OpFacts(ref, 0, True)


def _has_floor(facts: _OpFacts, min_epochs: dict | None) -> bool:
    return (min_epochs or {}).get(facts.run_ref) is not None


def _is_superseded(facts: _OpFacts, min_epochs: dict | None) -> bool:
    floor = (min_epochs or {}).get(facts.run_ref)
    return floor is not None and facts.epoch is not None and facts.epoch < floor


def _is_checkpoint_upload(upload: dict) -> bool:
    from probe.sdk.artifact.kinds import ArtifactKind, normalize_artifact_kind
    from probe.sdk.run.readback.readback import MEMBER_OF_KEY

    meta = upload.get("meta") if isinstance(upload.get("meta"), dict) else {}
    kind = upload.get("kind")
    return MEMBER_OF_KEY in meta or (
        isinstance(kind, str) and normalize_artifact_kind(kind)[0] == ArtifactKind.CHECKPOINT
    )


def _is_resent_when_run_lands(op: dict) -> bool:
    from probe.sdk.artifact.storage_handlers.multipart.queue import KIND, is_resent_when_its_run_lands

    return op.get("kind") == KIND and is_resent_when_its_run_lands(op)


def _get_petname_service(op: dict, *refs: Any) -> tuple | None:
    """(base URL, team, credential fingerprint) of a write whose ref or upload anchor is a petname; None when
    neither is."""
    from probe.sdk.delivery.offline.offline import LOCAL_PREFIX
    from probe.sdk.routes import is_run_id

    if not any(isinstance(ref, str) and ref and not ref.startswith(LOCAL_PREFIX)
               and not is_run_id(ref.removeprefix("id:")) for ref in refs):
        return None
    context = op.get("context") if isinstance(op.get("context"), dict) else {}
    principal = context.get("principal") if isinstance(context.get("principal"), dict) else {}
    return (context.get("base_url"), principal.get("customer_id"), principal.get("fingerprint"))


def _size_of(op: dict) -> int:
    try:
        return max(0, int((op.get("upload") or {}).get("size_bytes") or 0))
    except (TypeError, ValueError, AttributeError):
        return 0


from probe.sdk.delivery.ops.ops import _write_epoch_of  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.ops.ops import KEY_EXPIRED_KEY, _lane_of, is_after_finish, is_sent_after_close  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.failures.discards import is_final_letter, is_stale_epoch_letter  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.foundation.durable.durable import read_plain_file  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.row_log.row_log import read_unlanded_rows  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.journal.spill.spill import read_spilled  # noqa: E402 -- pieces need each other; the front door loads this one first
from probe.sdk.delivery.outbox.held import held_lanes, is_best_effort  # noqa: E402 -- pieces need each other; the front door loads this one first
