"""SlotRecord: an uploader slot written beside each queue that holds its writes, so whichever process drains them
beats and ends it (D19b). Only the uploading process writes it; a drainer reads it, and deletes it once ended."""

from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ....foundation.durable.durable import write_text_atomic
from ..ops.ops import UPLOADER_SESSION_KEY

#: In a queue's folder; no older release reads it.
SLOTS_DIR = "uploader-slots"
SCHEMA = 1
#: Where a queue keeps writes not yet stored or finally refused. A write moves into ops/ (a spill lands, waiting and
#: held are promoted, a due dead letter is retried) and out of it (refused into failed/, set aside into held/), so
#: ops/ is read first and last: a write moving either way while the others are read is seen at least once. failed/
#: counts only a letter still due an automatic retry.
SCAN_ORDER = ("ops", "multipart/ops", "spill", "waiting", "held", "multipart/held", "failed", "ops", "multipart/ops")
FAILED_DIR = "failed"
#: Any session: a file that could not be read counts for every slot (unknown is unsent).
UNKNOWN = "*"
_SESSION_PATTERN = re.compile(rb'"' + UPLOADER_SESSION_KEY.encode() + rb'":\s*"([0-9A-Za-z-]{1,64})"')


@dataclass
class SlotRecord:
    run_id: str
    session_id: str
    write_epoch: int | None
    host: str
    pid: int
    #: The uploading process (`holders.holder_state`): pid, its start, host, PID namespace.
    owner: dict
    #: The queue's pinned context: which server and credential a drainer beats and ends it with.
    context: dict | None
    #: The uploader is done writing; the drainer sending its writes ends the slot after them.
    is_handed_off: bool = False
    schema: int = field(default=SCHEMA)
    #: Every queue folder holding writes of this session: it ends only once none of them has any left.
    queues: list = field(default_factory=list)

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2) + "\n"

    @classmethod
    def from_json(cls, text: str) -> "SlotRecord | None":
        """The record, or None for anything damaged or from a newer release."""
        try:
            data = json.loads(text)
            if not isinstance(data, dict) or int(data.get("schema") or 0) > SCHEMA:
                return None
            record = cls(**{k: data[k] for k in cls.__dataclass_fields__ if k in data})
        except (ValueError, TypeError):
            return None
        is_valid = (isinstance(record.run_id, str) and isinstance(record.session_id, str)
                    and isinstance(record.owner, dict) and isinstance(record.context, (dict, type(None)))
                    and isinstance(record.write_epoch, (int, type(None))) and isinstance(record.queues, list)
                    and all(isinstance(queue, str) for queue in record.queues))
        return record if is_valid and record.run_id and record.session_id else None


def save_record(queue_dir: Path, record: SlotRecord) -> None:
    """Raises OSError when it cannot be written (a full disk)."""
    folder = Path(queue_dir) / SLOTS_DIR
    for attempt in range(3):
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            write_text_atomic(folder / f"{record.session_id}.json", record.to_json(), mode=0o600)
            return
        except FileNotFoundError:
            if attempt == 2:  # `delete_record` took the empty folder meanwhile: made again
                raise


def load_records(queue_dir: Path) -> list[SlotRecord]:
    """Every readable record of the queue, named for its own session; a damaged one is skipped."""
    found = []
    try:
        paths = sorted((Path(queue_dir) / SLOTS_DIR).glob("*.json"))
    except OSError:
        return found
    for path in paths:
        try:
            record = SlotRecord.from_json(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):  # ValueError: not UTF-8
            continue
        if record is not None and path.stem == record.session_id:
            found.append(record)
    return found


def delete_record(queue_dir: Path, session_id: str) -> None:
    folder = Path(queue_dir) / SLOTS_DIR
    try:
        os.unlink(folder / f"{session_id}.json")
    except OSError:
        pass
    try:
        folder.rmdir()  # the last one: a spent queue is pruned (`paths._EMPTY_QUEUE_ENTRIES`)
    except OSError:
        pass


def has_unsent_writes(queue_dir: Path, session_id: str) -> bool:
    """Whether the queue still holds a write of ``session_id`` not stored or finally refused. Unknown is yes."""
    return is_session_unsent(build_unsent_index(Path(queue_dir)), session_id)


def is_session_unsent(index: dict[str, int], session_id: str) -> bool:
    return bool(index.get(session_id) or index.get(UNKNOWN))


def build_unsent_index(queue_dir: Path) -> dict[str, int]:
    """Session -> how often one of its writes was seen in the queue (`SCAN_ORDER`; ops/ twice): unsent when any."""
    from ..journal.row_log.row_log import read_unlanded_rows

    index: dict[str, int] = {}
    rows, unreadable = read_unlanded_rows(queue_dir)  # before the folders: they land in ops/
    for one in rows:
        if isinstance(session := one.op.get(UPLOADER_SESSION_KEY), str):
            index[session] = index.get(session, 0) + one.count
    if unreadable:
        index[UNKNOWN] = 1
    for name in SCAN_ORDER:
        folder = Path(queue_dir) / name
        try:
            paths = sorted(folder.rglob("*.json")) if folder.is_dir() else []
        except OSError:
            index[UNKNOWN] = 1
            continue
        for path in paths:
            session = _read_session(path, is_letter=name == FAILED_DIR)
            if session is not None:
                index[session] = index.get(session, 0) + 1
    return index


def _read_session(path: Path, *, is_letter: bool) -> str | None:
    """The write's slot session, or None: not a slot's write, moved on, or a letter never retried by itself."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None  # moved on: to a folder read after this one, or stored
    except OSError:
        return UNKNOWN
    match = _SESSION_PATTERN.search(data)
    if match is None:
        return None
    if is_letter and not _is_letter_due(data):
        return None
    return match.group(1).decode()


def _is_letter_due(data: bytes) -> bool:
    from ..journal.failures.auto_retries import get_cli_version, get_next_retry_at

    try:
        op: Any = json.loads(data)
        return isinstance(op, dict) and get_next_retry_at(op, get_cli_version()) is not None
    except Exception:  # noqa: BLE001 -- unknown is due
        return True
