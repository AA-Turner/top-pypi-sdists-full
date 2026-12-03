"""Read a run directory written in storage version 4 or 5, to migrate it.

river-client 0.20.0 to 0.21.1 wrote storage version 4, and 0.22.0 to 0.23.0
version 5: a ``trainer.json`` manifest holding the run state, plus append-only
``trainer-segment-<id>.bin`` files of records (a record is a run of array
bytes followed by its JSON text). This module only reads them, and returns
the committed state fully read, as plain values: trajectories as state dicts
with their arrays in memory, journal updates with their recipes and the
trajectories they build from. ``checkpoint.StateStore`` then saves that state
as storage version 8, after keeping a copy of the old files
(``preserve``). The reader is the one those clients used, without their
writer.

Remove it, and the migration, once no supported run directory can still hold
storage version 4 or 5.
"""

from __future__ import annotations

import codecs
import json
import math
import os
import re
import shutil
from collections import OrderedDict
from pathlib import Path

import numpy as np

from .trajectory import decode_state

VERSIONS = (4, 5)
MIGRATE_ENV = "RIVER_RL_MIGRATE_CHECKPOINT"
# The clients that wrote each storage version this client migrates.
WRITTEN_BY = {4: "0.20.0 to 0.21.1", 5: "0.22.0 to 0.23.0"}

_TRAJECTORY = "__river_trajectory__"
_RECORD = "__river_record__"
_UPDATE = "__river_update__"
_JOURNAL_TRAJECTORY = "__river_journal_trajectory__"
_STORED_DTYPES = {"<i8", "<i4", "|u1", "<f8", "<f4", "|b1"}
# One read transfers at most about 2 GiB on Linux; records can be larger.
_READ_CHUNK = 1 << 30
_OPEN_SEGMENTS = 64
_NON_ASCII = re.compile(r"[^\x00-\x7f]+")
_JSON_CHUNK = 16 << 20


def backup_directory(version: int) -> str:
    return f"checkpoint-v{version}-backup"


def require_migration(directory: Path, version: int, current: int) -> None:
    """Refuse a one-way rewrite of an older storage version unless opted in."""
    if os.environ.get(MIGRATE_ENV) == "1":
        return
    raise RuntimeError(
        f"{directory} holds a storage version {version} RL checkpoint written "
        f"by river-client {WRITTEN_BY[version]}. Resuming it with this client "
        f"migrates it to storage version {current} on the next save; older "
        "clients cannot resume it afterwards. Back up the directory first (for "
        f"example, cp -a {directory} {directory}.bak), then set {MIGRATE_ENV}=1 "
        f"to resume and migrate. The migration also keeps the version {version} "
        f"state in {directory / backup_directory(version)}."
    )


def read_manifest(path: Path) -> dict:
    """Parse a manifest without one document-wide string of its widest
    character.

    A str stores every character at the width of its widest one, so a single
    emoji makes a decoded multi-GiB manifest four bytes per character.
    Escaping non-ASCII characters, which JSON allows only inside strings,
    keeps the document one byte per character.
    """
    decoder = codecs.getincrementaldecoder("utf-8")()
    parts = []

    def ascii_text(text):
        if text.isascii():
            return text
        return _NON_ASCII.sub(
            lambda match: json.encoder.encode_basestring_ascii(match.group())[1:-1],
            text,
        )

    with path.open("rb") as stream:
        remaining = os.fstat(stream.fileno()).st_size
        while remaining and (chunk := stream.read(min(_JSON_CHUNK, remaining))):
            remaining -= len(chunk)
            parts.append(ascii_text(decoder.decode(chunk)))
    parts.append(ascii_text(decoder.decode(b"", final=True)))
    text = "".join(parts)
    del parts
    return json.loads(text)


def load(directory: Path, manifest: dict) -> dict:
    """The committed state of a version 4 or 5 ``manifest``, fully read."""
    state = dict(manifest)
    storage = state.pop("__river_arrays__")
    segments = storage["segments"]
    _check_segments(directory, segments)
    readers = _Readers(directory)
    try:

        def read(name, offset, length):
            if (
                name not in segments
                or type(offset) is not int
                or type(length) is not int
                or offset < 0
                or length < 0
                or offset + length > segments[name]["bytes"]
            ):
                raise ValueError("invalid checkpoint record bounds")
            return readers.read(name, offset, length)

        name, offset, length = storage["arrays"]
        state = _unpack_arrays(decode_state(state), read(name, offset, length))
        return _expand(state, read, {})
    finally:
        readers.close()


def preserve(directory: Path, manifest_path: Path, storage: dict, images: Path):
    """Keep a resumable copy of a version 4 or 5 state before replacing it.

    Files are hard-linked where possible: storage version 8 never modifies an
    existing file, it only deletes ones it no longer needs. Every attempt
    rebuilds the copy from the committed state, so a copy left by an
    interrupted migration is never trusted.
    """
    name = backup_directory(storage["version"])
    backup = directory / name
    staging = directory / f".{name}.tmp"
    shutil.rmtree(staging, ignore_errors=True)
    (staging / "images").mkdir(parents=True)
    sources = [
        manifest_path,
        *(directory / _segment_file(segment) for segment in storage["segments"]),
        *(images.iterdir() if images.exists() else ()),
    ]
    for source in sources:
        if not source.is_file():
            continue
        target = staging / source.relative_to(directory)
        try:
            os.link(source, target)
        except OSError:
            shutil.copy2(source, target)
            with target.open("rb") as copied:
                os.fsync(copied.fileno())
    for path in (staging / "images", staging):
        _sync(path)
    stale = directory / f".{name}.stale"
    shutil.rmtree(stale, ignore_errors=True)
    if backup.exists():
        os.replace(backup, stale)
    os.replace(staging, backup)
    _sync(directory)
    shutil.rmtree(stale, ignore_errors=True)


def _sync(path):
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _segment_file(name):
    return f"trainer-segment-{name}.bin"


class _Readers:
    """Segment files opened for reading, at most ``_OPEN_SEGMENTS`` at once."""

    def __init__(self, directory):
        self.directory, self.files = directory, OrderedDict()

    def read(self, name, offset, length):
        stream = self.files.pop(name, None)
        if stream is None:
            stream = (self.directory / _segment_file(name)).open("rb")
        self.files[name] = stream
        while len(self.files) > _OPEN_SEGMENTS:
            self.files.popitem(last=False)[1].close()
        return b"".join(_read_chunks(stream.fileno(), length, offset))

    def close(self):
        while self.files:
            self.files.popitem()[1].close()


def _check_segments(directory, segments):
    """Fail early when a segment is missing, renamed, or not its committed
    size."""
    for name, meta in segments.items():
        if not re.fullmatch(r"[0-9a-f]{32}", name):
            raise ValueError("invalid checkpoint segment name")
        try:
            size = (directory / _segment_file(name)).stat().st_size
        except FileNotFoundError:
            raise ValueError(
                f"checkpoint segment {_segment_file(name)} is missing"
            ) from None
        if size != meta["bytes"]:
            raise ValueError(
                f"checkpoint segment {_segment_file(name)} is {size} bytes, not "
                f"the committed {meta['bytes']}; was the run directory truncated "
                "or copied while a trainer wrote it?"
            )


def _read_chunks(descriptor, length, offset):
    """Yield exactly ``length`` bytes from ``offset``, failing on early EOF."""
    while length:
        data = os.pread(descriptor, min(length, _READ_CHUNK), offset)
        if not data:
            raise ValueError("checkpoint segment ended before its record")
        yield data
        offset += len(data)
        length -= len(data)


def _expand(value, read, cache):
    """Replace record references with their content."""
    if isinstance(value, dict):
        if _TRAJECTORY in value:
            fields = {k: v for k, v in value.items() if k != _TRAJECTORY}
            return _trajectory_state(fields, value[_TRAJECTORY], read, cache)
        if _UPDATE in value:
            return {
                "optimizer": value["optimizer"],
                **_read_record(value["recipes"][_RECORD][0], read, cache),
                "trajectories": [
                    _trajectory_state(
                        {k: v for k, v in t.items() if k != _JOURNAL_TRAJECTORY},
                        t[_JOURNAL_TRAJECTORY],
                        read,
                        cache,
                        messages=False,
                    )
                    for t in value["trajectories"]
                ],
            }
        if _RECORD in value:
            return _read_record(value[_RECORD][0], read, cache)
        return {key: _expand(item, read, cache) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand(item, read, cache) for item in value]
    return value


def _trajectory_state(fields, records, read, cache, *, messages=True):
    """A ``Trajectory.state_dict`` from its fields and records, in order."""
    spans, history = [], []
    for ref in records:
        content = _read_record(ref, read, cache)
        spans.extend(content["spans"])
        if messages:
            history = [*history[: content["messages_start"]], *content["messages"]]
    return {"version": 1, **fields, "spans": spans, "messages": history}


def _read_record(ref, read, cache):
    key = tuple(ref[:4])
    if key not in cache:
        name, offset, array_bytes, text_bytes = key
        payload = read(name, offset, array_bytes + text_bytes)
        cache[key] = _unpack_arrays(
            decode_state(json.loads(payload[array_bytes:])), payload[:array_bytes]
        )
    return cache[key]


def _unpack_arrays(value, payload):
    """Restore packed arrays: list-packed ones as lists, others as read-only
    arrays."""
    if isinstance(value, dict):
        if set(value) in ({"__river_array__"}, {"__river_ndarray_storage__"}):
            marker = next(iter(value))
            offset, shape, dtype = value[marker]
            dimensions = shape if isinstance(shape, list) else [shape]
            if len(dimensions) not in {1, 2} or any(
                type(size) is not int or size < 0 for size in dimensions
            ):
                raise ValueError("invalid checkpoint array shape")
            count = math.prod(dimensions)
            if (
                dtype not in _STORED_DTYPES
                or type(offset) is not int
                or offset < 0
                or offset + count * np.dtype(dtype).itemsize > len(payload)
            ):
                raise ValueError("invalid checkpoint array bounds or dtype")
            array = np.frombuffer(
                payload, dtype=dtype, count=count, offset=offset
            ).reshape(dimensions)
            # Copied: a leaf must not pin the payload.
            if marker == "__river_ndarray_storage__":
                array = array.copy()
                array.flags.writeable = False
                return array
            return array.tolist()
        return {key: _unpack_arrays(item, payload) for key, item in value.items()}
    if isinstance(value, list):
        return [_unpack_arrays(item, payload) for item in value]
    return value
