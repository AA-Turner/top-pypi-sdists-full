"""LandedMarks and Cut: what of the row files is in line already, and the op being put there now, so a crash between the
two sends no row twice and loses none. Written only under the promotion lock."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from probe.foundation.durable.durable import write_text_atomic

MARKS_FILE = ".landed.json"
CUT_FILE = ".cut.json"

#: [file name, start, end]: rows of one file, whole frames.
Span = list


@dataclass
class FileMark:
    """How far one file's rows are in line: all before ``done``, and the ``spans`` past it."""

    done: int = 0
    spans: list[list[int]] = field(default_factory=list)
    #: Envelope number -> where it is in the file: a row after ``done`` may use one before it.
    envelopes: dict[int, int] = field(default_factory=dict)
    #: A landing passed over bytes no kill leaves: the file is kept for a person, also by a landing that never sees them.
    is_damaged: bool = False

    def add(self, start: int, end: int) -> None:
        merged: list[list[int]] = []
        for one in sorted([*self.spans, [start, end]]):
            if merged and one[0] <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], one[1])
            else:
                merged.append(list(one))
        while merged and merged[0][0] <= self.done:
            self.done = max(self.done, merged.pop(0)[1])
        self.spans = merged


@dataclass
class LandedMarks:
    """`wal/.landed.json`. A file it does not name has no row in line yet."""

    files: dict[str, FileMark] = field(default_factory=dict)
    #: The last op put in line: a `Cut` naming it is over.
    last_op: str | None = None
    #: How many ops were put in line, for a name in front of a waiting op (`waits.py`).
    count: int = 0

    @classmethod
    def load(cls, folder: Path) -> "LandedMarks":
        """The marks on disk; none for a file that is missing or damaged (its rows go again, under new op ids: the
        server keeps the first of each point)."""
        try:
            data = json.loads((folder / MARKS_FILE).read_text())
            files = {name: FileMark(mark["done"], mark["spans"], {int(k): v for k, v in mark["envelopes"].items()},
                                    bool(mark["is_damaged"]))
                     for name, mark in data["files"].items()}
            return cls(files, data["last_op"], int(data["count"]))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return cls()

    def save(self, folder: Path) -> None:
        write_text_atomic(folder / MARKS_FILE, json.dumps(asdict(self), separators=(",", ":")) + "\n", mode=0o600)

    def get_done(self, name: str, begin: int) -> int:
        mark = self.files.get(name)
        return max(mark.done, begin) if mark is not None else begin

    def get_mark(self, name: str, begin: int) -> FileMark:
        mark = self.files.setdefault(name, FileMark())
        mark.done = max(mark.done, begin)
        return mark


@dataclass
class Cut:
    """`wal/.cut.json`: the op about to be put in line, saved first. After a crash the same rows go again as the same
    op: its id, its place in line and its producer number."""

    op_id: str
    queue: str
    queue_filename: str
    #: [file name, where the envelope is].
    envelope: list
    spans: list[Span]
    producer_id: str | None = None
    producer_sequence: int | None = None

    @classmethod
    def load(cls, folder: Path) -> "Cut | None":
        try:
            return cls(**json.loads((folder / CUT_FILE).read_text()))
        except (OSError, ValueError, TypeError):
            return None

    def save(self, folder: Path) -> None:
        write_text_atomic(folder / CUT_FILE, json.dumps(asdict(self), separators=(",", ":")) + "\n", mode=0o600)

    @staticmethod
    def clear(folder: Path) -> None:
        """Works on a full disk, where nothing can be written over it."""
        (folder / CUT_FILE).unlink(missing_ok=True)
