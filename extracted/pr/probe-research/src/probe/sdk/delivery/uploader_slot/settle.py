"""A drain pass's end: each uploader slot whose process is done writing (or gone) is beaten while any queue it used
holds its writes, then released and its token's use ended once none does (D19b). Never raises."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable

from . import record as _records
from .record import SlotRecord, delete_record, is_session_unsent, load_records
from .wire import INTERVAL_SECONDS, BeatAnswer, SlotIdentity, send_beat, send_release_and_end

#: Session -> when this process last beat it, or last failed to end it: at most one try a slot per interval, however
#: often passes run.
_last_beats: dict[str, float] = {}
_last_end_tries: dict[str, float] = {}


def settle_slots(drain_pass: Any) -> None:
    """After a pass's sends, under its drain lock; not a barrier's (one run's close). Each queue is read once a pass."""
    journal, options = drain_pass.journal, drain_pass.options
    if options.run_ref is not None or options.only_ops is not None:
        return
    queue_dir = Path(journal.dir)
    records = [record for record in load_records(queue_dir)
               if record.is_handed_off or not _is_owner_running(record.owner)]  # else its process ends it
    indexes: dict[str, dict[str, int]] = {}

    def is_unsent(record: SlotRecord) -> bool:
        for folder in {str(queue_dir), *record.queues}:
            if folder not in indexes:
                indexes[folder] = _records.build_unsent_index(Path(folder))
            if is_session_unsent(indexes[folder], record.session_id):
                return True
        return False

    for record in records:
        try:
            _settle_one(drain_pass, queue_dir, record, is_unsent)
        except Exception:  # noqa: BLE001 -- the server's 24 h rule ends a slot this missed
            continue


def _settle_one(drain_pass: Any, queue_dir: Path, record: SlotRecord, is_unsent: Callable[[SlotRecord], bool]) -> None:
    if is_unsent(record):
        now = time.monotonic()
        if now - _last_beats.get(record.session_id, float("-inf")) < INTERVAL_SECONDS:
            return
        transport = _get_transport(drain_pass, record)
        if transport is None:
            return
        _last_beats[record.session_id] = now
        answer, _epoch = send_beat(transport, _to_identity(record), is_open=True)
        if answer is BeatAnswer.REFUSED:
            _delete_everywhere(queue_dir, record)  # no slot: today's behaviour, never ended
        return
    now = time.monotonic()
    if now - _last_end_tries.get(record.session_id, float("-inf")) < INTERVAL_SECONDS:
        return
    transport = _get_transport(drain_pass, record)
    if transport is None:
        return
    if send_release_and_end(transport, _to_identity(record)) is None:
        _last_end_tries[record.session_id] = now  # unanswered: the record stays, tried again next interval
        return
    _delete_everywhere(queue_dir, record)
    _last_beats.pop(record.session_id, None)
    _last_end_tries.pop(record.session_id, None)


def _get_transport(drain_pass: Any, record: SlotRecord) -> Any:
    try:
        return drain_pass.choose_client(record.context).transport
    except Exception:  # noqa: BLE001 -- no credential here for it: its holder's drain does it
        return None


def _to_identity(record: SlotRecord) -> SlotIdentity:
    return SlotIdentity(record.run_id, record.session_id, record.write_epoch, record.host, record.pid)


def _delete_everywhere(queue_dir: Path, record: SlotRecord) -> None:
    for folder in {str(queue_dir), *record.queues}:
        delete_record(Path(folder), record.session_id)


def _is_owner_running(owner: Any) -> bool:
    """Alive, or cannot tell (another host, no start time): only a process known gone hands its slot over unasked."""
    from ..outbox.drain.holders import HolderState, holder_state

    return holder_state(owner if isinstance(owner, dict) else {}) != HolderState.GONE
