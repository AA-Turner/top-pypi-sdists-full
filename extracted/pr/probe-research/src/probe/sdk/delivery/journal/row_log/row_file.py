"""RowFile: one process's row file, read: its header, its envelopes and its rows; and the bytes of each, for its writer
(`writer.py`). The format: DESIGN.md."""

from __future__ import annotations

import json
import os
import re
import struct
import zlib
from collections.abc import Iterator
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path, PurePosixPath

from probe.foundation.os_backend import os_backend as oscompat
from probe.generated.units import BYTES_PER_MIB

MAGIC = b"PRBROWS\n"
#: The format this release reads. A file of a newer one is left alone (`RowFile.is_newer`).
VERSION = 1
SUFFIX = ".rows"
#: After the magic: the version. Before each frame's body: its kind, the body's length, the checksum.
_VERSION = struct.Struct("<H")
_FRAME = struct.Struct("<BII")
#: What the checksum covers besides the body: the kind and the length, so a wrong length never passes.
_CHECKED = struct.Struct("<BI")
_ENVELOPE = struct.Struct("<I")
#: A row's envelope number, its monotonic nanoseconds and how many points its text holds.
_ROW = struct.Struct("<IQI")
#: A header's `queue` for a write of the outbox itself, no credential queue.
ROOT_QUEUE = "."
_BUFFER_BYTES = BYTES_PER_MIB
_CREDENTIAL_QUEUE = re.compile(r"credential-v1/[0-9a-f]{16}\Z")


class FrameKind(IntEnum):
    HEADER = 1
    ENVELOPE = 2
    ROW = 3


_KINDS = frozenset(FrameKind)


class UnreadableRows(Exception):
    """The file's first bytes are no row file's header."""


@dataclass(frozen=True)
class RowHeader:
    """What a file says once, for every row in it."""

    #: The queue its rows belong to, below the outbox: `ROOT_QUEUE` or `credential-v1/<fingerprint>`.
    queue: str
    boot: str | None
    #: The monotonic and the wall clock read together, so a row's clock gives its time of day.
    clock: int
    wall: float
    producer_id: str | None = None
    producer_role: str | None = None

    @classmethod
    def from_json(cls, body: bytes) -> "RowHeader":
        try:
            data = json.loads(body)
            queue = data["queue"]
            if queue != ROOT_QUEUE and not _CREDENTIAL_QUEUE.match(queue):
                raise ValueError("not a queue of this outbox")
            producer = data.get("producer") or {}
            return cls(queue, data.get("boot"), int(data["clock"]), float(data["wall"]),
                       producer.get("id"), producer.get("role"))
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise UnreadableRows(str(exc)) from exc

    def get_wall_time(self, clock: int) -> float:
        return self.wall + (clock - self.clock) / 1e9

    def to_json(self) -> bytes:
        producer = {"producer": {"id": self.producer_id, "role": self.producer_role}} if self.producer_id else {}
        return _dump_json({"queue": self.queue, "boot": self.boot, "clock": self.clock, "wall": self.wall, **producer})


def _dump_json(value: dict) -> bytes:
    return json.dumps(value, separators=(",", ":")).encode()


def _pack_frame(kind: FrameKind, head: bytes, text: bytes = b"") -> bytes:
    """A frame whose body is ``head`` then ``text``."""
    length = len(head) + len(text)
    checksum = zlib.crc32(text, zlib.crc32(_CHECKED.pack(kind, length) + head))
    return _FRAME.pack(kind, length, checksum) + head + text


def pack_start(header: RowHeader) -> bytes:
    """What a file begins with: the magic, the version, the header."""
    return MAGIC + _VERSION.pack(VERSION) + _pack_frame(FrameKind.HEADER, header.to_json())


def pack_envelope(number: int, op: bytes) -> bytes:
    return _pack_frame(FrameKind.ENVELOPE, _ENVELOPE.pack(number), op)


def pack_row(envelope: int, clock: int, points: int, text: bytes) -> bytes:
    return _pack_frame(FrameKind.ROW, _ROW.pack(envelope, clock, points), text)


@dataclass(frozen=True)
class Frame:
    kind: int
    start: int
    end: int


@dataclass(frozen=True)
class Row:
    """One `log()` call: its place in the file (``start``: the end of the row before it), its envelope and its points."""

    start: int
    end: int
    envelope: int
    clock: int
    points: int
    text: bytes


class RowFile:
    """The file at ``path``, as long as it was when opened. Close it, or use it in a `with`. Read, never mapped: its
    writer may cut a failed write back meanwhile, and a mapped page past the end kills the reader (SIGBUS)."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.name = path.name
        #: A damaged frame was passed over: some of what it holds cannot be read.
        self.has_damage = False
        # Asked before the length is read: once its process is gone the file never grows.
        self.is_owned = is_owned(path)
        self._file = open(path, "rb", buffering=_BUFFER_BYTES)
        try:
            self.size = os.fstat(self._file.fileno()).st_size
            self._read_start()
        except BaseException:
            self.close()
            raise

    def _read_start(self) -> None:
        """The magic, the version and the header, laid out the same in every version."""
        begin = len(MAGIC) + _VERSION.size
        start = self._read(0, begin)
        if len(start) < begin or start[: len(MAGIC)] != MAGIC:
            raise UnreadableRows("it does not start as a row file does")
        self.version = _VERSION.unpack_from(start, len(MAGIC))[0]
        frame = self._read_frame(begin)
        if frame is None or frame.kind != FrameKind.HEADER:
            raise UnreadableRows("its header is cut short or damaged")
        self.header = RowHeader.from_json(self._read_body(frame))
        #: Where the first frame after the header starts.
        self.begin = frame.end

    def __enter__(self) -> "RowFile":
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._file.close()

    @property
    def is_newer(self) -> bool:
        """Written by a newer release: only its header can be read here."""
        return self.version > VERSION

    def _read(self, start: int, length: int) -> bytes:
        self._file.seek(start)
        return self._file.read(length)

    def _read_body(self, frame: Frame) -> bytes:
        return self._read(frame.start + _FRAME.size, frame.end - frame.start - _FRAME.size)

    def _read_frame(self, start: int, *, should_check: bool = True) -> Frame | None:
        """The whole frame at ``start``; None when it is cut short, still being written or damaged."""
        head = self._read(start, _FRAME.size)
        if len(head) < _FRAME.size:
            return None
        kind, length, checksum = _FRAME.unpack(head)
        frame = Frame(kind, start, start + _FRAME.size + length)
        if kind not in _KINDS or frame.end > self.size:
            return None  # a new kind is a new version, so an unknown one is damage
        if should_check and zlib.crc32(self._read_body(frame), zlib.crc32(_CHECKED.pack(kind, length))) != checksum:
            return None
        return frame

    def read_frames(self, start: int, end: int | None = None, *, should_check: bool = True) -> Iterator[Frame]:
        """Each whole frame from ``start`` up to ``end`` or the file's last. Damaged ones with a whole one after them (a
        power cut lost a block) are passed over (`has_damage`). Without ``should_check`` no checksum is read: enough to
        count rows."""
        while end is None or start < end:
            frame = self._read_frame(start, should_check=should_check) or self._find_next_whole(start)
            if frame is None:
                return
            yield frame
            start = frame.end

    def _find_next_whole(self, start: int) -> Frame | None:
        """The first whole frame after the damaged ones at ``start``, by the lengths they give; None for none."""
        while (damaged := self._read_frame(start, should_check=False)) is not None:
            start = damaged.end
            if (frame := self._read_frame(start)) is not None:
                self.has_damage = True
                return frame
        return None

    def is_torn_at(self, start: int) -> bool:
        """Whether what is left from ``start`` looks like one frame a kill cut short: its first bytes, no more."""
        head = self._read(start, _FRAME.size)
        if len(head) < _FRAME.size:
            return True
        kind, length, _checksum = _FRAME.unpack(head)
        return kind in _KINDS and start + _FRAME.size + length > self.size

    def read_envelope(self, start: int) -> tuple[int, dict]:
        """(its number, the op its rows go in) of the envelope at ``start``. Raises `UnreadableRows`."""
        frame = self._read_frame(start)
        if frame is None or frame.kind != FrameKind.ENVELOPE:
            raise UnreadableRows(f"no envelope at {start}")
        body = self._read_body(frame)
        try:
            number = _ENVELOPE.unpack_from(body)[0]
            op = json.loads(body[_ENVELOPE.size:])
        except (struct.error, ValueError) as exc:
            raise UnreadableRows(f"the envelope at {start}: {exc}") from exc
        if not isinstance(op, dict) or not isinstance(op.get("body"), dict):
            raise UnreadableRows(f"the envelope at {start} holds no write")
        return number, op

    def read_row(self, frame: Frame, start: int) -> Row:
        """The row in ``frame``; ``start``: the end of the row before it. Raises `UnreadableRows`."""
        body = self._read_body(frame)
        if len(body) < _ROW.size:
            raise UnreadableRows(f"the row at {frame.start} is too short")
        envelope, clock, points = _ROW.unpack_from(body)
        return Row(start, frame.end, envelope, clock, points, body[_ROW.size:])

    def read_row_facts(self, frame: Frame) -> tuple[int, int]:
        """(envelope number, clock) of the row in ``frame``, its points not read. Raises `UnreadableRows`."""
        body = self._read(frame.start + _FRAME.size, _ROW.size)
        if len(body) < _ROW.size:
            raise UnreadableRows(f"the row at {frame.start} is too short")
        envelope, clock, _points = _ROW.unpack(body)
        return envelope, clock


def is_owned(path: Path) -> bool:
    """Whether the process that writes the file at ``path`` still has it (its flock). False once it is gone."""
    try:
        with open(path, "rb") as handle:
            # Shared, so two readers asking at once never read each other as its owner.
            oscompat.flock(handle.fileno(), oscompat.LOCK_SH | oscompat.LOCK_NB)
            oscompat.flock(handle.fileno(), oscompat.LOCK_UN)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    return False


def get_queue_name(queue_dir: Path, root: Path) -> str:
    """How a header names the queue at ``queue_dir`` of the outbox ``root``."""
    return ROOT_QUEUE if queue_dir == root else PurePosixPath(*queue_dir.relative_to(root).parts).as_posix()
