"""LeftRecords: which writes the record of a capture window waits for. Whoever sends the last of them drops the record
(DESIGN.md)."""

from __future__ import annotations

import contextlib
import json
import os
import re
from collections.abc import Callable, Iterable
from pathlib import Path

from probe.foundation.durable.durable import SYNC_NONE, write_text_atomic

#: In the outbox's root: a note per window, named after its record.
LEFT_DIR = "left-records"
#: The folders of a queue that hold a write until it is sent. Each names its file after the write's id.
_UNSENT_FOLDERS = ("spill", "waiting", "ops", "held", "multipart/ops", "multipart/held")
_OP_ID = re.compile(r"[0-9a-f]{32}")


class LeftRecords:
    """One outbox's notes. They are on its own disk, so a pass with none costs one look there and none in the home."""

    def __init__(self, root: str | os.PathLike) -> None:
        self.root = Path(root)
        self.path = self.root / LEFT_DIR

    def save(self, entry: Path, op_ids: Iterable[str]) -> bool:
        """That the record at ``entry`` goes once ``op_ids`` are sent."""
        text = json.dumps({"entry": os.path.abspath(entry), "op_ids": sorted(op_ids)})
        for _ in range(3):
            try:
                self.path.mkdir(mode=0o700, exist_ok=True)  # never the outbox: one deleted since stays gone
                write_text_atomic(self.path / entry.name, text, mode=0o600, sync=SYNC_NONE)
                return True
            except FileNotFoundError:
                continue  # the last note went, and the folder with it
            except OSError:
                return False
        return False

    def has(self, entry: Path) -> bool:
        return os.path.lexists(self.path / entry.name)

    def forget(self, entry: Path) -> None:
        with contextlib.suppress(OSError):
            (self.path / entry.name).unlink(missing_ok=True)
            self.path.rmdir()  # fails while another note is there

    def has_unsent(self, op_ids: Iterable[str]) -> bool:
        """Whether one of ``op_ids`` is still in the outbox. A folder that cannot be read may have it."""
        return bool(self._list_unsent(set(op_ids)))

    def drop_sent(self, drop: Callable[[Path], bool]) -> None:
        """``drop`` each record whose writes are all sent. False: it could not say, so a later pass asks again. A write
        that was refused for good is not waited for."""
        notes = self._load()
        unsent = self._list_unsent({op_id for _entry, op_ids in notes for op_id in op_ids}) if notes else set()
        for entry, op_ids in notes:
            if unsent.isdisjoint(op_ids) and drop(entry):
                self.forget(entry)

    def _load(self) -> list[tuple[Path, list[str]]]:
        try:
            names = [name for name in os.listdir(self.path) if not name.startswith(".")]  # not one being written
        except OSError:
            return []
        notes = []
        for name in names:
            try:
                note = json.loads((self.path / name).read_text())
                notes.append((Path(note["entry"]), list(note["op_ids"])))
            except OSError:
                continue
            except (ValueError, KeyError, TypeError):  # a power cut: the machine's next run drops the record
                self.forget(Path(name))
        return notes

    def _list_unsent(self, op_ids: set[str]) -> set[str]:
        """Looks twice, as a write moves between the folders meanwhile."""
        found: set[str] = set()
        try:
            for _ in range(2):
                found |= op_ids & self._list_queued() if found != op_ids else set()
        except OSError:
            return op_ids
        return found

    def _list_queued(self) -> set[str]:
        from probe.sdk.delivery.journal.journal import Journal

        names: list[str] = []
        for queue in Journal(self.root).namespaces():
            for folder in _UNSENT_FOLDERS:
                for _folder, _folders, files in os.walk(queue.dir / folder, onerror=_raise_unless_missing):
                    names += files
        return {op_id for name in names for op_id in _OP_ID.findall(name)}


def _raise_unless_missing(exc: OSError) -> None:
    if not isinstance(exc, FileNotFoundError):
        raise exc
