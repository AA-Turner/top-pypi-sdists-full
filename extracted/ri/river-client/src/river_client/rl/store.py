"""The RL trainer's checkpoint store, storage version 8.

A checkpoint is immutable blobs in append-only files plus an index of
references to them. Every array, message and span metadata record is written
once, by whoever produces it, and from then on travels as a reference; a save
writes only objects without one and never compares or reads back. The
design is in ``docs/design-rl-save-change-detection.md`` and the format in
``docs/design-rl-state-store.md`` (in python/river-client).

This module owns files, bytes and the committed index; the Rust store in
``river_client._ext.store`` does the work with the GIL released. Python above it
(capture, the references on in-memory objects, the channels) decides which
objects need writing.

**Files.** A file's id is a uuid, and its name in every directory is
``trainer-segment-<id hex>.bin``. Files are only ever appended to and are deleted
whole (``collect``). A store hands out a small integer **file index** per
file; indexes are local to one ``Store`` object, names are global: anything
crossing a process boundary carries names (``names``/``intern``).

**References.** ``Refs`` is an int64 array of shape (n, 3): file index,
offset, length in bytes. An array's dtype and shape are not part of it; the
object holding the reference keeps them (``_Spilled``). A reference returned
by a write is a real location at once, but it is committed only when a
``commit`` naming it returns: until then a crash or a failed save may leave
the bytes behind it unnamed, so callers put references on their objects only
after the commit.

**Heads.** One per rollout: its fields (opaque bytes, JSON from Python), its
span metadata references in order and its message references in order. A
commit writes the heads that changed and keeps the others by rollout id; a
changed head whose packed bytes equal the committed one is not written again.

**Liveness.** A file is deleted only when no committed head or state
reference names it and it is not in ``pins``, the in-memory root set
(holders, in-flight backward batches, scratch spills, lazy loaders).
"""

from __future__ import annotations

import os
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import numpy as np

from river_client import _extension

STORAGE_VERSION = 8
# Loaded at import: the store has no other implementation.
_NATIVE = _extension.load().store

# Columns of a Refs row.
FILE, OFFSET, LENGTH = 0, 1, 2


def refs(rows: Iterable[Sequence[int]] = ()) -> np.ndarray:
    """A Refs array, shape (n, 3) int64, from (file index, offset, length)
    rows."""
    out = np.asarray(list(rows), dtype=np.int64)
    return out.reshape(-1, 3)


class Head(NamedTuple):
    """A rollout's head as a commit writes it."""

    rollout_id: str
    # The lifetime key (group id) whose files the head goes to; None for
    # rollouts of no group.
    key: str | None
    # The rollout's fields, encoded by Python (JSON).
    fields: bytes
    # Span metadata references, in span order.
    spans: np.ndarray
    # Message references, in message order.
    messages: np.ndarray
    # Further files the head reaches through its records (the files of the
    # arrays its span metadata names), as file indexes: they stay while the
    # head is committed.
    files: np.ndarray = np.zeros(0, dtype=np.int64)
    # SHA-256 (hex) of the images found in the rollout's content in memory.
    # The head also keeps every image its committed head named, so content
    # written before (released messages) need not be in memory.
    images: Sequence[str] = ()
    # References of the arrays that span metadata written since the last
    # commit names. Like spans and messages, each must lie within its file's
    # durable bytes once the commit syncs: a file another process appends to
    # is brought up to them. Their files join ``files``.
    arrays: np.ndarray = np.zeros((0, 3), dtype=np.int64)


@dataclass(frozen=True)
class Committed:
    """What a commit did."""

    # Bytes this store's writers appended since the previous commit (blobs,
    # heads and the index), and of those, the heads and index alone.
    written_bytes: int
    index_bytes: int
    # Heads written, and changed heads skipped as equal to the committed one.
    heads_written: int
    heads_unchanged: int
    # Files the commit's collection deleted.
    deleted: tuple[str, ...]
    seconds: float
    # Bytes of adopted files (workers' writes) the commit made durable and
    # committed: their content, which no one copied. A file first seen by
    # this commit counts whole (the first save after a resume counts every
    # live worker file it names).
    adopted_bytes: int = 0
    # Seconds from the commit's start to the end of each phase, by name.
    phases: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class Restored:
    """A committed checkpoint as references, with no per-rollout objects.

    Rollout ``i``'s span references are ``spans[span_starts[i]:span_starts[i
    + 1]]``, and likewise for messages and for ``files``: every file its
    head reaches (those of its references and the further files it named),
    for a head that extends the rollout without loading it.
    """

    state: bytes
    state_refs: np.ndarray
    rollout_ids: list[str]
    fields: list[bytes]
    keys: list[str | None]
    spans: np.ndarray
    span_starts: np.ndarray
    messages: np.ndarray
    message_starts: np.ndarray
    files: np.ndarray
    file_starts: np.ndarray
    # Each head's images (sha256 hex), packed the same way.
    images: list[str]
    image_starts: np.ndarray


def segment_file(name: str) -> str:
    """The file name of file id ``name`` (32 hex digits)."""
    return f"trainer-segment-{name}.bin"


def _refs(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype="<i8").reshape(-1, 3)


def _as_refs(value) -> bytes:
    rows = np.ascontiguousarray(value, dtype="<i8").reshape(-1, 3)
    return rows.tobytes()


def _blob(value):
    """A C-contiguous byte view of ``value`` (bytes, memoryview or array)."""
    if isinstance(value, np.ndarray):
        array = np.ascontiguousarray(value)
        return array.reshape(-1).view(np.uint8)
    return value


class Writer:
    """Appends blobs to the files of one lifetime key (a rollout group), so
    they die together. Thread-safe; writes run with the GIL released."""

    def __init__(self, native, key: str | None):
        self._native = native
        self.key = key

    def write_arrays(self, arrays: Sequence[np.ndarray]) -> np.ndarray:
        """Write each array's bytes (C order) as one blob; their references.

        Callers pass only arrays without a reference; the array's dtype and
        shape stay with the caller.
        """
        return _refs(self._native.write(self.key, [_blob(a) for a in arrays]))

    def write_blobs(self, blobs: Sequence[bytes | memoryview]) -> np.ndarray:
        """Write each blob (an encoded message or span metadata record);
        their references."""
        return _refs(self._native.write(self.key, [_blob(b) for b in blobs]))


class Store:
    """The checkpoint store of one directory.

    Opening has no side effects: nothing is created, locked or deleted until
    a writer writes, ``commit``, ``collect`` or ``adopt`` runs. A trainer
    opens its run directory; a rollout worker opens its arrival directory
    the same way and uses only writers, ``sync`` and ``close_key``, reporting
    the durable lengths ``sync`` returns to the trainer, which ``adopt``s the
    files.
    """

    def __init__(self, native, directory: Path):
        self._native = native
        self.directory = directory

    @classmethod
    def open(
        cls,
        directory: str | os.PathLike,
        *,
        durable: bool = True,
        max_handles: int = 256,
    ) -> Store:
        """Open ``directory``'s store; ``durable=False`` skips fsync (tests,
        scratch). ``max_handles`` bounds the descriptors writers keep open."""
        directory = Path(directory)
        native = _NATIVE.Store(str(directory), durable=durable, max_handles=max_handles)
        return cls(native, directory)

    # Files and names.

    def names(self, files: np.ndarray) -> list[str]:
        """The file id (name) of each file index."""
        return self._native.names([int(f) for f in np.asarray(files).reshape(-1)])

    def intern(self, names: Sequence[str]) -> np.ndarray:
        """The file index of each file id, adding unknown ones (int64)."""
        return np.asarray(self._native.intern(list(names)), dtype=np.int64)

    # Writing.

    def writer(self, key: str | None) -> Writer:
        """The writer of lifetime key ``key``."""
        return Writer(self._native, key)

    def sync(self) -> dict[str, int]:
        """Make everything the writers appended durable; each synced file's
        durable length, by name. Files with nothing new are skipped."""
        return dict(self._native.sync())

    def flush_adopted(self) -> tuple[int, int]:
        """Write back what workers appended to adopted files since the last
        flush, so the next commit's sync has little left to write. Marks
        nothing durable (only a commit does), skips deleted files and stops
        when a commit starts; the files and bytes written back."""
        return tuple(self._native.flush_adopted())

    def close_key(self, key: str | None) -> None:
        """Finish ``key``'s files: its group writes no more. They stay until
        ``collect`` finds them unreferenced."""
        self._native.close_key(key)

    def adopt(self, path: str | os.PathLike, durable_length: int = 0) -> int:
        """Link another process's file into this directory under its own
        name (copying it once when a link would cross file systems); its
        file index. Refuses a different file already under that name;
        adopting a file again, or this store's own file, is a no-op.

        The other process keeps appending: a commit naming bytes past what
        this store has seen looks at the file, syncs it through this
        directory's link (the same inode) and names them, so the writer
        need not report lengths. ``durable_length`` only records bytes
        already known durable."""
        return self._native.adopt(str(path), int(durable_length))

    def adopt_linked(self, path: str | os.PathLike) -> int:
        """Like ``adopt``, but only by a link: refuses a file the file system
        will not link here (``EXDEV``) instead of copying it. Bytes read
        through a link stay readable after the source is removed; a copy is
        filled only as bytes are read."""
        return self._native.adopt_linked(str(path))

    def copied_bytes(self) -> int:
        """Bytes ``adopt`` copied because a link would cross file systems."""
        return self._native.copied_bytes()

    # Reading.

    def read_arrays(
        self, refs: np.ndarray, dtypes: Sequence[np.dtype], shapes: Sequence[tuple]
    ) -> list[np.ndarray]:
        """The arrays at ``refs``, read-only, read together (sorted and
        coalesced by file and offset)."""
        return [
            np.frombuffer(data, dtype=dtype).reshape(shape)
            for data, dtype, shape in zip(
                self._native.read(_as_refs(refs)), dtypes, shapes, strict=True
            )
        ]

    def read_blobs(self, refs: np.ndarray) -> list[bytes]:
        """The blobs at ``refs``, read together."""
        return self._native.read(_as_refs(refs))

    # Committing.

    def commit(
        self,
        heads: Sequence[Head],
        keep: Collection[str],
        state: bytes,
        state_refs: np.ndarray,
        pins: Collection[str] | Callable[[], Collection[str]],
        state_images: Collection[str] = (),
    ) -> Committed:
        """Commit a checkpoint: the rollouts of ``heads`` (written unless
        equal to their committed head) and of ``keep`` (their committed heads,
        unchanged), the run state ``state`` (JSON bytes, opaque here) and the
        references the state names outside heads (journal datums, packed
        state arrays), and the images it names (``state_images``, sha256
        hex). Every reference must lie within its file's durable
        bytes. Syncs, writes the index and replaces the manifest atomically;
        then deletes files nothing committed and nothing in ``pins`` names.
        Pass ``pins`` as a callable to have it called once the commit has
        taken its starting point: a file adopted while it computes the pins
        is then spared too. Call off the event loop."""
        stats = self._native.commit(
            [
                (
                    h.rollout_id,
                    h.key,
                    bytes(h.fields),
                    _as_refs(h.spans),
                    _as_refs(h.messages),
                    [int(f) for f in np.asarray(h.files).reshape(-1)],
                    _as_refs(h.arrays),
                    list(h.images),
                )
                for h in heads
            ],
            list(keep),
            bytes(state),
            _as_refs(state_refs),
            list(state_images),
            pins if callable(pins) else set(pins),
        )
        return Committed(
            written_bytes=stats["written_bytes"],
            adopted_bytes=stats.get("adopted_bytes", 0),
            index_bytes=stats["index_bytes"],
            heads_written=stats["heads_written"],
            heads_unchanged=stats["heads_unchanged"],
            deleted=tuple(stats["deleted"]),
            seconds=stats["seconds"],
            phases=dict(stats.get("phases", ())),
        )

    def live_images(self) -> set[str]:
        """Every image (sha256 hex) a committed head or the committed state
        names: the image store keeps these and may delete the rest."""
        return set(self._native.live_images())

    def collect(
        self, pins: Collection[str] | Callable[[], Collection[str]]
    ) -> list[str]:
        """Delete the files no committed reference and nothing in ``pins``
        names, and no writer has open; their names. ``pins`` may be a
        callable, called once the collection has taken its starting point
        (as ``commit``'s), so a file adopted meanwhile is spared."""
        if callable(pins):
            return self._native.collect(lambda: set(pins()))
        return self._native.collect(set(pins))

    def restore(self) -> Restored | None:
        """The committed checkpoint, or None when there is none. Raises
        ValueError when the directory holds another storage version."""
        out = self._native.restore()
        if out is None:
            return None
        images = out["images"]
        return Restored(
            state=out["state"],
            state_refs=_refs(out["state_refs"]),
            rollout_ids=out["rollout_ids"],
            fields=out["fields"],
            keys=out["keys"],
            spans=_refs(out["spans"]),
            span_starts=np.frombuffer(out["span_starts"], dtype="<i8"),
            messages=_refs(out["messages"]),
            message_starts=np.frombuffer(out["message_starts"], dtype="<i8"),
            files=np.frombuffer(out["files"], dtype="<i8"),
            file_starts=np.frombuffer(out["file_starts"], dtype="<i8"),
            images=[images[i : i + 32].hex() for i in range(0, len(images), 32)],
            image_starts=np.frombuffer(out["image_starts"], dtype="<i8"),
        )

    def close(self) -> None:
        self._native.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *exc) -> None:
        self.close()
