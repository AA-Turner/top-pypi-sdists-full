"""Storage version 8: what a checkpoint has written, carried on the objects.

Every array, span metadata record and message is written once, by whoever
produces it, and from then on travels as a reference (design:
``river-client/docs/design-rl-state-store.md``). This module holds those
references and the encodings Python writes into blobs; ``store`` owns files
and bytes.

- An array with a reference is a ``_Spilled`` whose holder is a ``File`` and
  whose offset is absolute in that file.
- A span whose metadata is written holds ``_meta_ref``, a ``BlobRef``. Spans
  are immutable: an edit makes a new span without one, sharing the arrays.
- A written message is a ``WrittenMessage`` (``trajectory.written_message``)
  whose ``ref`` is a ``BlobRef``.

A reference keeps its file alive while the object holding it lives: the
store's collection never deletes a file a live ``File`` names (``pins``).
"""

from __future__ import annotations

import base64
import json
import os
import threading
import weakref
from collections.abc import Mapping

import numpy as np

from river_client.images import map_images

from .trajectory import (
    _SPAN_ARRAYS,
    PolicySpan,
    PolicyVersion,
    Span,
    WrittenMessage,
    _Spilled,
    _thawed,
    decode_state,
    encode_state,
    load_all,
    unloaded,
    written_message,
)

# Arrays smaller than this go inline in the span metadata record.
SMALL_BYTES = 1024


class File:
    """A file of a storage version 8 directory, by its global name (file id).

    One per name and directory while referenced (``Files.file``); reads go
    through the directory's store. Live ``File`` objects pin their files.
    """

    __slots__ = ("files", "name", "__weakref__")

    def __init__(self, files, name):
        self.files, self.name = files, name

    def read(self, values):
        """The arrays ``values`` (``_Spilled`` of this file), read together."""
        return self.files.read_arrays([(self, v) for v in values])

    def __reduce__(self):
        return (_file_by_name, (self.name,))

    def __deepcopy__(self, memo):
        return self


def _file_by_name(name):
    """A ``File`` unpickled outside a channel: resolved by the receiving
    process's directory (``Files.current``)."""
    files = Files.current
    if files is None:
        raise RuntimeError(
            f"cannot resolve checkpoint file {name}: no storage version 8 "
            "directory is open in this process"
        )
    return files.file(name)


class BlobRef:
    """A written blob: a span metadata record or a message."""

    __slots__ = ("file", "offset", "length")

    def __init__(self, file, offset, length):
        self.file, self.offset, self.length = file, int(offset), int(length)

    def row(self):
        return (self.file.name, self.offset, self.length)

    def __reduce__(self):
        return (BlobRef, (self.file, self.offset, self.length))

    def __deepcopy__(self, memo):
        return self

    def __eq__(self, other):
        return isinstance(other, BlobRef) and self.row() == other.row()

    def __hash__(self):
        return hash(self.row())

    def __repr__(self):
        return f"BlobRef{self.row()}"


# Views (``Files``) of each directory in this process, by real path.
_VIEWS = {}
_VIEWS_LOCK = threading.Lock()


class Files:
    """A process's view of one storage version 8 directory: its ``Store``,
    the ``File`` per name, and the file index of each name in that store."""

    # The directory unpickled references resolve against in this process.
    current = None

    def __init__(self, store):
        self.store = store
        self.lock = threading.Lock()
        self._files = weakref.WeakValueDictionary()
        self._indexes = {}
        # Loaders of unloaded trajectories, by id: their references pin their
        # files. (A loader compares by content, which reads through a view.)
        self._loaders = weakref.WeakValueDictionary()
        # Images of the trajectories this view's commits named, while they
        # live: one a later snapshot leaves out may be saved again.
        self._image_roots = weakref.WeakKeyDictionary()
        # Every view of the same directory pins for the others: an object
        # kept from a store closed before still reads its files.
        with _VIEWS_LOCK:
            _VIEWS.setdefault(os.path.realpath(store.directory), weakref.WeakSet()).add(
                self
            )

    @property
    def directory(self):
        return self.store.directory

    def file(self, name):
        with self.lock:
            found = self._files.get(name)
            if found is None:
                found = self._files[name] = File(self, name)
            return found

    def index(self, name):
        """The store's file index of ``name``."""
        found = self._indexes.get(name)
        if found is None:
            (found,) = self.store.intern([name]).tolist()
            self._indexes[name] = found
        return found

    def indexes(self, names):
        missing = [name for name in set(names) if name not in self._indexes]
        if missing:
            for name, index in zip(
                missing, self.store.intern(missing).tolist(), strict=True
            ):
                self._indexes[name] = index
        return [self._indexes[name] for name in names]

    def names(self, indexes):
        return self.store.names(np.asarray(indexes, dtype=np.int64))

    def track(self, loader):
        """Pin the files ``loader``'s references name while it lives."""
        with self.lock:
            self._loaders[id(loader)] = loader

    def _siblings(self):
        """This directory's views in this process, this one included."""
        with _VIEWS_LOCK:
            return list(_VIEWS.get(os.path.realpath(self.store.directory), ()))

    def pins(self):
        """Files live objects reference, through any view of this directory:
        the in-memory root set (``File`` objects, and the references of
        unloaded trajectories' loaders)."""
        names = set()
        for view in self._siblings():
            names.update(view._own_pins())
        return names

    def root_images(self, trajectory, images):
        """Keep ``images`` while ``trajectory`` lives: a commit named them for
        it."""
        with self.lock:
            self._image_roots[trajectory] = set(images)

    def live_images(self):
        """The images live trajectories name, through any view of this
        directory: those unloaded trajectories' loaders name, and those
        commits named for loaded ones (``root_images``)."""
        found = set()
        for view in self._siblings():
            with view.lock:
                loaders = list(view._loaders.values())
                roots = list(view._image_roots.values())
            for loader in loaders:
                found.update(loader.images)
            for images in roots:
                found.update(images)
        return found

    def move_loader(self, loader, update):
        """Have this view track ``loader``, whose rows ``update`` sets to
        this store's file indexes: under the locks of both views, so no pin
        set reads its rows by the other store's indexes."""
        old = loader.files
        if old is self:
            with self.lock:
                update()
            return
        first, second = sorted((old, self), key=id)
        with first.lock, second.lock:
            old._loaders.pop(id(loader), None)
            update()
            loader.files = self
            self._loaders[id(loader)] = loader

    def _own_pins(self):
        with self.lock:
            names = set(self._files.keys())
            # Rows read under the lock: move_loader changes them with it.
            rows = [
                (loader.span_rows, loader.message_rows, loader.file_rows)
                for loader in self._loaders.values()
            ]
        columns = [
            np.asarray(refs, dtype=np.int64).reshape(-1, 3)[:, 0]
            for spans, messages, _ in rows
            for refs in (spans, messages)
            if refs is not None and len(refs)
        ]
        columns += [
            np.asarray(files, dtype=np.int64)
            for _, _, files in rows
            if files is not None and len(files)
        ]
        if columns:
            names.update(self.names(np.unique(np.concatenate(columns))))
        return names

    def refs(self, rows):
        """Store references (int64 (n, 3)) of ``(name, offset, length)`` rows."""
        rows = list(rows)
        indexes = self.indexes([row[0] for row in rows])
        return np.asarray(
            [(index, row[1], row[2]) for index, row in zip(indexes, rows, strict=True)],
            dtype=np.int64,
        ).reshape(-1, 3)

    def read_arrays(self, pairs):
        """``(File, _Spilled)`` pairs' arrays, read together."""
        if not pairs:
            return []
        refs = self.refs(
            (file.name, value.offset, value.nbytes) for file, value in pairs
        )
        return self.store.read_arrays(
            refs,
            [value.dtype for _, value in pairs],
            [value.shape for _, value in pairs],
        )

    def read_blobs(self, blob_refs):
        if not blob_refs:
            return []
        return self.store.read_blobs(self.refs(ref.row() for ref in blob_refs))

    def blob_refs(self, rows):
        """``BlobRef`` objects of store references (file index, offset, len)."""
        rows = np.asarray(rows, dtype=np.int64).reshape(-1, 3)
        if not len(rows):
            return []
        names = self.names(rows[:, 0])
        return [
            BlobRef(self.file(name), offset, length)
            for name, (_, offset, length) in zip(names, rows.tolist(), strict=True)
        ]


# Arrays a span holds, by where they are in its metadata.
def _span_arrays(span):
    """``(path, array)`` of each array of ``span``: its logprob-like arrays
    by name, and each text chunk's token ids by chunk index."""
    values = span.__dict__
    for name in _SPAN_ARRAYS:
        value = values.get(name)
        if value is not None:
            yield name, value
    for index, chunk in enumerate(values["_chunks"]):
        if chunk["type"] == "text":
            yield index, chunk["tokens"]


def unwritten_arrays(span):
    """``span``'s arrays with no reference that are too large to go inline."""
    return [
        (path, value)
        for path, value in _span_arrays(span)
        if isinstance(value, np.ndarray) and value.nbytes >= SMALL_BYTES
    ]


def _array_json(value, written):
    if isinstance(value, _Spilled):
        if not isinstance(value.holder, File):
            raise ValueError("a span array is not in a storage version 8 file")
        return {
            "ref": [value.holder.name, value.offset, value.nbytes],
            "dtype": value.dtype.str,
            "shape": list(value.shape),
        }
    found = written.get(id(value))
    value = np.asarray(value)
    if found is not None:
        name, offset = found
        return {
            "ref": [name, offset, value.nbytes],
            "dtype": value.dtype.str,
            "shape": list(value.shape),
        }
    if value.nbytes >= SMALL_BYTES:
        raise ValueError("a large span array has no reference")
    return {
        "inline": base64.b64encode(np.ascontiguousarray(value).tobytes()).decode(
            "ascii"
        ),
        "dtype": value.dtype.str,
        "shape": list(value.shape),
    }


def encode_json(value, *, sort_keys=False, surrogate_errors="replace"):
    """Encode ``value`` as compact UTF-8 JSON bytes.

    Valid UTF-8 takes the strict fast path; lone UTF-16 surrogates
    (U+D800..U+DFFF) fall back to ``surrogate_errors`` (default ``"replace"``
    so persisted blobs and manifests are always valid RFC 8259 UTF-8 JSON;
    callers computing cryptographic digests may pass ``"surrogatepass"`` for
    lossless encoding of distinct surrogate code points).
    """
    text = json.dumps(
        value,
        sort_keys=sort_keys,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False,
    )
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        return text.encode("utf-8", errors=surrogate_errors)


def encode_span(span, written=None):
    """A span's metadata record: its fields and array references, no array
    bytes. ``written`` maps ``id(array)`` to ``(file name, offset)`` for
    arrays just written."""
    written = written or {}
    state = span._state(read=False)
    for name in _SPAN_ARRAYS:
        if state.get(name) is not None:
            state[name] = _array_json(span.__dict__[name], written)
    chunks = []
    for chunk, raw in zip(state["chunks"], span._chunks, strict=True):
        if raw["type"] == "text":
            chunk = {**chunk, "tokens": _array_json(raw["tokens"], written)}
        chunks.append(chunk)
    state["chunks"] = chunks
    return encode_json(state)


def _array_value(entry, files):
    dtype = np.dtype(entry["dtype"])
    shape = tuple(entry["shape"])
    if "inline" in entry:
        array = np.frombuffer(base64.b64decode(entry["inline"]), dtype=dtype).reshape(
            shape
        )
        array.flags.writeable = False
        return array
    name, offset, length = entry["ref"]
    value = _Spilled(files.file(name), offset, shape, dtype)
    if value.nbytes != length:
        raise ValueError("span array reference has the wrong length")
    return value


def decode_span(blob, files, ref=None, images=None):
    """The span of a metadata record, its arrays as references.

    ``images`` maps a digest to the handle that replaces the record's (a
    resume's re-uploaded image); a span with one replaced is not the written
    record, so it keeps no reference to it."""
    state = decode_state(json.loads(blob))
    if images:
        remapped = [
            {**chunk, "data": images[chunk["data"].sha256]}
            if chunk.get("type") == "image"
            and getattr(chunk.get("data"), "sha256", None) in images
            and images[chunk["data"].sha256] != chunk["data"]
            else chunk
            for chunk in state["chunks"]
        ]
        if any(a is not b for a, b in zip(remapped, state["chunks"], strict=True)):
            state["chunks"], ref = remapped, None
    for name in _SPAN_ARRAYS:
        if state.get(name) is not None:
            state[name] = _array_value(state[name], files)
    state["chunks"] = [
        {**chunk, "tokens": _array_value(chunk["tokens"], files)}
        if chunk["type"] == "text"
        else chunk
        for chunk in state["chunks"]
    ]
    if state.get("policy_version") is not None:
        state["policy_version"] = PolicyVersion(**state["policy_version"])
    if state.get("kv_cache_policy_version") is not None:
        state["kv_cache_policy_version"] = PolicyVersion(
            **state["kv_cache_policy_version"]
        )
    state["policy_spans"] = tuple(
        PolicySpan(**s) if isinstance(s, dict) else s
        for s in state.get("policy_spans", ())
    )
    span = Span(**state)
    if ref is not None:
        span.__dict__["_meta_ref"] = ref
    return span


def encode_message(message):
    return encode_json(encode_state(dict(message)))


def decode_message(blob, ref, remap=None):
    """A written message from its blob. ``remap`` replaces its images by
    digest with handles of the same content (a resume's re-uploads); a
    message it changes is no longer its blob's content, so it comes back
    unwritten, and the next save writes it."""
    message = decode_state(json.loads(blob))
    if remap:
        changed = []

        def replace(image):
            new = remap.get(image.sha256, image)
            if new != image:
                changed.append(new)
            return new

        message = map_images(message, replace)
        if changed:
            return message
    return written_message(message, ref)


class ReleasedMessage:
    """A written message held as its reference only: the trainer's copy of
    a rollout a worker runs keeps no message content
    (``release_messages``). Equal to the message it stands for; read back
    with ``resolved_messages``."""

    __slots__ = ("ref",)
    __hash__ = None

    def __init__(self, ref):
        self.ref = ref

    def __eq__(self, other):
        # By reference only: no read. A message not written (no reference)
        # never equals a written one; its owner then takes the other's list.
        other_ref = message_ref(other)
        return other_ref is not None and other_ref == self.ref

    def __reduce__(self):
        # Pickled outside a worker channel: the message, read back.
        (message,) = resolved_messages([self])
        return (dict, (_thawed(dict(message)),))

    def _channel_reduce(self):
        """Through a worker channel (``workers._dumps``): the reference."""
        return (ReleasedMessage, (self.ref,))


class UnloadedMessage(Mapping):
    """A written message a rollout worker holds as its reference: read from
    the worker's own records on first access and cached until the next
    release pass drops the content again (``release_written``). Immutable,
    equal to the message it stands for. It holds its file (through the
    reference), so the file outlives it. Pickled, it is a
    ``ReleasedMessage``: what another process receives today."""

    __slots__ = ("ref", "_content")
    __hash__ = None
    _lock = threading.Lock()

    def __init__(self, ref):
        self.ref = ref
        self._content = None

    def _read(self):
        content = self._content
        if content is None:
            with self._lock:
                content = self._content
                if content is None:
                    (blob,) = self.ref.file.files.read_blobs([self.ref])
                    content = self._content = decode_message(blob, self.ref)
        return content

    def drop(self):
        """Release the cached content; the next access reads it again."""
        self._content = None

    def __getitem__(self, key):
        return self._read()[key]

    def __iter__(self):
        return iter(self._read())

    def __len__(self):
        return len(self._read())

    def __eq__(self, other):
        # References compare by reference, without a read; anything else by
        # content.
        other_ref = message_ref(other)
        if other_ref is not None:
            return other_ref == self.ref
        return isinstance(other, Mapping) and self._read() == other

    def __deepcopy__(self, memo):
        return self

    def __reduce__(self):
        # Pickled outside a worker channel: the message, read back.
        return (dict, (_thawed(dict(self._read())),))

    def _channel_reduce(self):
        """Through a worker channel (``workers._dumps``): the reference, a
        ``ReleasedMessage`` there."""
        return (ReleasedMessage, (self.ref,))


def readable_messages(messages):
    """Turn the ``ReleasedMessage``s in the list ``messages`` into
    ``UnloadedMessage``s, in place: a rollout worker reads them when used.
    Call on the thread that owns the list."""
    if messages is None:
        return
    for index, message in enumerate(messages):
        if isinstance(message, ReleasedMessage):
            messages[index] = UnloadedMessage(message.ref)


def release_written(messages, keep, history=None):
    """Hold written messages before the last ``keep`` in the list
    ``messages`` as references (``UnloadedMessage``), in place, and drop the
    content of those read since. ``history`` (the engine's on-turn history
    check) is updated the same way, so it neither restarts nor reads. Call on
    the thread that owns the list."""
    sources = history.sources if history is not None else ()
    copies = history.copies if history is not None else ()
    for index in range(max(0, len(messages) - keep)):
        message = messages[index]
        if isinstance(message, WrittenMessage):
            unloaded_message = UnloadedMessage(message.ref)
            messages[index] = unloaded_message
            if index < len(sources) and sources[index] is message:
                sources[index] = copies[index] = unloaded_message
        elif isinstance(message, UnloadedMessage):
            message.drop()


def release_messages(messages):
    """Replace written messages in the list ``messages`` with their
    references. Call on the thread that owns it."""
    for index, message in enumerate(messages):
        if isinstance(message, WrittenMessage):
            messages[index] = ReleasedMessage(message.ref)


# Messages held as references, read back before a trajectory leaves the
# trainer (a step's trajectories, a new rollout worker).
_HELD = (ReleasedMessage, UnloadedMessage)


def keep_messages(trajectory):
    """Read a trajectory's released or unloaded messages back: another process (a new
    rollout worker) continues its conversation. A trajectory not loaded
    reads its messages there."""
    messages = trajectory.__dict__.get("messages")
    if messages is not None and any(isinstance(m, _HELD) for m in messages):
        messages[:] = resolved_messages(messages)


def plain_message(message):
    """``message`` as a plain dict, for a process with no checkpoint store
    (a sandbox or tool worker): a written message's content without its
    reference, a released one read back. Pickling a written message keeps its
    reference, which only a process that opened the run's store resolves."""
    if isinstance(message, ReleasedMessage):
        (message,) = resolved_messages([message])
    elif isinstance(message, UnloadedMessage):
        message = message._read()
    return _thawed(message)


def needs_messages(trajectory):
    """Whether a trajectory's messages are not all in memory: it is not
    loaded, or holds released or unloaded ones."""
    if unloaded(trajectory) is not None:
        return True
    messages = trajectory.__dict__.get("messages") or ()
    return any(isinstance(m, _HELD) for m in messages)


def load_messages(trajectories):
    """Load restored trajectories whole and read released messages back, so
    callers see every message: for the trajectories a step yields. Call off
    the event loop."""
    from concurrent.futures import ThreadPoolExecutor

    waiting = [t for t in trajectories if needs_messages(t)]
    load_all([t for t in waiting if unloaded(t) is not None])
    released = [t for t in waiting if unloaded(t) is None]
    if len(released) <= 1:
        for trajectory in released:
            keep_messages(trajectory)
        return
    with ThreadPoolExecutor(min(16, len(released))) as pool:
        for _ in pool.map(keep_messages, released):
            pass


def resolved_messages(messages):
    """``messages`` with released ones read back."""
    messages = [m._read() if isinstance(m, UnloadedMessage) else m for m in messages]
    released = [m for m in messages if isinstance(m, ReleasedMessage)]
    if not released:
        return messages
    by_files = {}
    for message in released:
        by_files.setdefault(message.ref.file.files, []).append(message)
    content = {}
    for files, group in by_files.items():
        blobs = files.read_blobs([m.ref for m in group])
        for message, blob in zip(group, blobs, strict=True):
            content[id(message)] = decode_message(blob, message.ref)
    return [content.get(id(m), m) for m in messages]


def message_ref(message):
    if isinstance(message, (WrittenMessage, ReleasedMessage, UnloadedMessage)):
        return message.ref
    return None


def meta_ref(span):
    return span.__dict__.get("_meta_ref")
