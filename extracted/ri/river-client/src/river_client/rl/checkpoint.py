"""Atomic local trainer state paired with River training checkpoints.

Storage version 8: blobs plus an index of references (design:
``python/river-client/docs/design-rl-state-store.md``). Whether something is
written is a fact the object carries (``blobs``): a save writes only arrays,
span metadata and messages without a reference, then the heads and the
manifest, through ``store.Store``. It never compares and never reads back.
A run directory of storage version 4 or 5 is read by
``_legacy_checkpoint`` and migrated to version 8 by its first save, behind
an opt-in.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import hashlib
import json
import math
import operator
import threading
import time
import warnings
import os
import weakref
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from river_client.images import ImageHandle, ImageStore, image_handles, map_images

from . import _legacy_checkpoint as _legacy
from . import store as v8
from .batch import TrainingBatch
from .blobs import (
    BlobRef,
    File,
    Files,
    ReleasedMessage,
    UnloadedMessage,
    decode_message,
    decode_span,
    encode_json,
    encode_message,
    encode_span,
    message_ref,
    meta_ref,
    unwritten_arrays,
)
from .config import _integer
from .trajectory import (
    _LAZY,
    _LOADED,
    _IMAGE_HANDLES_KEY,
    _LAZY_KEY,
    _LAZY_LOCK,
    _SPAN_ARRAYS,
    _Spilled,
    decode_state,
    encode_state,
    layout_summary,
    unloaded,
    written_message,
)


# The rollout group whose trajectories a capture is taking: their blobs and
# heads go to the group's own files.
_capture_key = ContextVar("_capture_key", default=None)


@contextlib.contextmanager
def _capturing_group(key):
    """Capture trajectories inside as rollout group ``key``'s."""
    token = _capture_key.set(key)
    try:
        yield
    finally:
        _capture_key.reset(token)


def identity_state(value):
    # Session handles change on recovery; content and renderer dimensions do not.
    return encode_state(
        map_images(
            value,
            lambda image: {
                "__river_image_content__": {
                    "sha256": image.sha256,
                    "byte_count": image.byte_count,
                    "width": image.width,
                    "height": image.height,
                }
            },
        )
    )


def fingerprint(value):
    return hashlib.sha256(
        encode_json(
            identity_state(value), sort_keys=True, surrogate_errors="surrogatepass"
        )
    ).hexdigest()


def row_order_fingerprint(rows):
    digest = hashlib.sha256()
    for row in rows:
        digest.update(
            encode_json(
                identity_state(row), sort_keys=True, surrogate_errors="surrogatepass"
            )
        )
        digest.update(b"\n")
    return digest.hexdigest()


def training_plan_fingerprint(rows, groups_per_step, steps, *, repeat_dataset=True):
    digest = hashlib.sha256()
    for step in range(steps):
        digest.update(f"step:{step}\n".encode())
        for i in range(groups_per_step):
            index = step * groups_per_step + i
            if not repeat_dataset and index >= len(rows):
                break
            row = rows[index % len(rows)]
            digest.update(
                encode_json(
                    identity_state(row),
                    sort_keys=True,
                    surrogate_errors="surrogatepass",
                )
            )
            digest.update(b"\n")
    return digest.hexdigest()


@dataclass(frozen=True)
class Checkpointing:
    """Store recoverable trainer and rollout state in a durable directory.

    Attributes:
        run_dir: Local or shared filesystem directory for this run's state.
        weights_every: Optimizer updates between training recovery checkpoints.
            Rolling saves stay on shared training storage until their TTL expires;
            completed runs save a final checkpoint with durable=True. For LoRA,
            the final save uses cloud storage; full-weight saves stay on shared
            storage and durable selects the default TTL only. Recovery also
            requires run_dir. Save milestones separately to retain them.
        recovery_ttl_seconds: Lifetime of each NFS recovery save, default seven days.
            Must fit the server retention cap. Resume before the base expires.
        rollout_every: Seconds between rollout-state snapshots.
        on_signal: Signals that request a final checkpoint before shutdown.
        spill_arrays: Deprecated; use ``AsyncTrainer(spill=...)``, where
            ``spill=False`` keeps span arrays in memory.
    """

    run_dir: str | Path
    weights_every: int = 20
    rollout_every: float = 60.0
    on_signal: tuple[str, ...] = ()
    recovery_ttl_seconds: int = 7 * 24 * 60 * 60
    spill_arrays: bool | None = None

    def __post_init__(self):
        _integer(self.weights_every, "weights_every", 1)
        _integer(self.recovery_ttl_seconds, "recovery_ttl_seconds", 1)
        if "://" in str(self.run_dir):
            raise ValueError(
                "run_dir must be a durable local/shared filesystem directory; River currently stores weights, not arbitrary trainer metadata"
            )
        if (
            self.weights_every < 1
            or self.rollout_every <= 0
            or not math.isfinite(self.rollout_every)
        ):
            raise ValueError("checkpoint cadences must be finite and positive")
        if any(s not in {"SIGINT", "SIGTERM"} for s in self.on_signal):
            raise ValueError("supported checkpoint signals are SIGINT and SIGTERM")
        if self.spill_arrays is not None:
            if not isinstance(self.spill_arrays, bool):
                raise ValueError("spill_arrays must be a bool")
            warnings.warn(
                "Checkpointing(spill_arrays=...) is deprecated and will be removed "
                "in a future river-client release; use AsyncTrainer(spill=...)",
                DeprecationWarning,
                stacklevel=3,
            )


STORAGE_VERSION = v8.STORAGE_VERSION
MIGRATE_ENV = _legacy.MIGRATE_ENV
# The start of every storage version 8 manifest (``rust/src/records/v8``):
# telling version 8 apart reads no more of it.
_V8_MANIFEST = b'{"__river_arrays__":{"version":8,'


def _legacy_manifest(path: Path):
    """The manifest of an earlier storage version this client migrates, or
    None for a version 8 manifest or none at all; refuses any other."""
    try:
        with path.open("rb") as stream:
            if stream.read(len(_V8_MANIFEST)) == _V8_MANIFEST:
                return None
    except FileNotFoundError:
        return None
    manifest = _legacy.read_manifest(path)
    storage = manifest.get("__river_arrays__")
    version = storage.get("version") if isinstance(storage, dict) else None
    if version == STORAGE_VERSION:
        return None
    if version not in _legacy.VERSIONS:
        raise RuntimeError(
            f"{path.parent} holds a storage version {version} RL checkpoint. "
            f"This client resumes storage version {STORAGE_VERSION}, and "
            "migrates versions "
            + " and ".join(str(v) for v in _legacy.VERSIONS)
            + " (river-client 0.20.0 to 0.23.0): resume an older run with the "
            "client that wrote it, or start a new run in another directory."
        )
    return manifest


_TRAJECTORY = "__river_trajectory__"
_ROLLOUT = "__river_rollout__"
_SPAN_REFS = "__river_span_refs__"
# The files a journaled trajectory's span arrays are in: roots of the commit.
_SPAN_FILES = "__river_span_files__"
_BLOB = "__river_blob__"
_ARRAY = "__river_array_ref__"
_UPDATE = "__river_update__"
_SUMMARY = "__river_summary__"
# The images a journaled trajectory's spans name (sha256 hex).
_SPAN_IMAGES = "__river_span_images__"
_RESERVED = (
    _IMAGE_HANDLES_KEY,
    _TRAJECTORY,
    _ROLLOUT,
    _SPAN_REFS,
    _SPAN_FILES,
    _SPAN_IMAGES,
    _BLOB,
    _ARRAY,
    _UPDATE,
)


def _span_images(spans):
    """The image handles the chunks of ``spans`` name, by digest."""
    found = {}
    for span in spans:
        for chunk in span.__dict__.get("_chunks", ()):
            data = chunk.get("data") if chunk.get("type") == "image" else None
            if isinstance(data, ImageHandle):
                found[data.sha256] = data
    return found


def _state_handles(value):
    """The image handles ``value`` names, as objects or encoded
    (``{"__river_image_handle__": fields}``, as ``encode_state`` writes them)."""
    if isinstance(value, ImageHandle):
        yield value
    elif isinstance(value, dict):
        encoded = value.get("__river_image_handle__")
        if len(value) == 1 and isinstance(encoded, dict):
            yield ImageHandle(**encoded)
            return
        for item in value.values():
            yield from _state_handles(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _state_handles(item)


def _handles_entry(handles):
    """A journaled trajectory's image handles, encoded (none: no entry)."""
    if not handles:
        return {}
    return {_IMAGE_HANDLES_KEY: encode_state(sorted(handles.values(), key=_sha))}


def _sha(handle):
    return handle.sha256


def _message_images(messages):
    """The image handles ``messages`` name, by digest. A released or
    unloaded message's are read from its stored blob (not kept in memory)."""
    messages = list(messages)
    kinds = (ReleasedMessage, UnloadedMessage)
    held = [m for m in messages if isinstance(m, kinds)]
    found = {
        handle.sha256: handle
        for handle in image_handles([m for m in messages if not isinstance(m, kinds)])
    }
    by_files = {}
    for message in held:
        by_files.setdefault(message.ref.file.files, []).append(message.ref)
    for files, refs in by_files.items():
        for blob in files.read_blobs(refs):
            for handle in image_handles(decode_state(json.loads(blob))):
                found[handle.sha256] = handle
    return found


def _digest(data):
    return hashlib.blake2b(data, digest_size=16).digest()


def _json(value):
    return encode_json(value)


class _Loader:
    """A restored trajectory not yet loaded: its committed references.

    Implements the loader protocol ``Trajectory`` uses (``trajectory._LAZY``):
    ``guard``, ``lock``, ``holders``, ``tail``, ``summary``, ``load``.
    """

    def __init__(
        self, files, spans, messages, summary, files_rows=None, fields=None, images=()
    ):
        # Its references pin their files while it lives (``Files.track``).
        self.files = files
        # The images the committed head names (sha256 hex).
        self.images = tuple(images)
        # Handles that replace its spans' images by digest when they load
        # (``remap_images``).
        self.image_remap = {}
        # The digest of the committed head's fields, so an unchanged unloaded
        # trajectory keeps its head.
        self.fields = None if fields is None else _digest(fields)
        # Store references (file index, offset, length) of the committed
        # span metadata and messages, as restored.
        self.span_rows, self.message_rows = spans, messages
        self.file_rows = files_rows
        # Store references of its spans' arrays, while no commit here has
        # made them durable (a worker's rollout delivered unloaded): a
        # commit names them, wherever they are. None when not needed.
        self.array_rows = None
        self.summary = summary
        self.guard = threading.Lock()
        self.lock = threading.Lock()
        self.tail = None
        # Changes whenever what is committed changes (``_commit_lazy``).
        self.holders = object()
        # Over a journaled trajectory's spans (``StateStore.read``).
        self.journal = False
        files.track(self)

    def __reduce__(self):
        # Another process gets references, which its channel adopts; its
        # loader reads them there. What snapshots added since the head goes
        # along as objects.
        with self.guard:
            tail = None if self.tail is None else list(self.tail)
            summary = dict(self.summary)
        return (
            _loader_from_refs,
            (
                self.span_refs(),
                self.message_refs(),
                summary,
                tail,
                self.array_files(),
                self.images,
                tuple(self.image_remap.values()),
                self.array_refs(),
            ),
        )

    def remap_images(self, handles):
        """Its spans use ``handles`` for their images of the same digests
        when they load: a resume re-uploaded them to its own session."""
        self.image_remap = {handle.sha256: handle for handle in handles}

    def image_handles(self):
        """The image handles its committed spans and messages name, by
        digest (read from them; empty without images)."""
        if not self.images:
            return {}
        spans = [
            decode_span(blob, self.files)
            for blob in self.files.read_blobs(self.span_refs())
        ]
        messages = [
            decode_state(json.loads(blob))
            for blob in self.files.read_blobs(self.message_refs())
        ]
        return {**_span_images(spans), **_message_images(messages)}

    def array_files(self):
        """The ``File`` of each file its spans' arrays are in, so another
        process it is sent to adopts them too."""
        if self.file_rows is None:
            spans = [
                decode_span(blob, self.files)
                for blob in self.files.read_blobs(self.span_refs())
            ]
            names = {
                value.holder.name
                for span in spans
                for value in _span_values(span)
                if isinstance(value, _Spilled) and isinstance(value.holder, File)
            }
            self.file_rows = np.asarray(
                sorted(self.files.indexes(sorted(names))), dtype=np.int64
            )
        return [self.files.file(name) for name in self.files.names(self.file_rows)]

    def __deepcopy__(self, memo):
        return self

    def _identity(self):
        return (
            [ref.row() for ref in self.span_refs()],
            [ref.row() for ref in self.message_refs()],
            self.tail,
        )

    def __eq__(self, other):
        # Loaders over the same committed references are the same content.
        if not isinstance(other, _Loader):
            return NotImplemented
        return self._identity() == other._identity()

    __hash__ = object.__hash__

    def span_refs(self):
        return self.files.blob_refs(self.span_rows)

    def array_refs(self):
        rows = self.array_rows
        return [] if rows is None else self.files.blob_refs(rows)

    def message_refs(self):
        return self.files.blob_refs(self.message_rows)

    def load(self, holders=None, *, released=False):
        """Its spans and messages; ``released`` leaves the messages on disk,
        as ``ReleasedMessage`` references read when used."""
        span_refs, message_refs = self.span_refs(), self.message_refs()
        span_blobs = self.files.read_blobs(span_refs)
        # A released message is read later without this loader: with images
        # to remap, they are read now.
        if released and not self.image_remap:
            messages = [ReleasedMessage(ref) for ref in message_refs]
        else:
            messages = [
                decode_message(blob, ref, self.image_remap)
                for blob, ref in zip(
                    self.files.read_blobs(message_refs), message_refs, strict=True
                )
            ]
        return {
            "spans": [
                decode_span(blob, self.files, ref, self.image_remap)
                for blob, ref in zip(span_blobs, span_refs, strict=True)
            ],
            "messages": messages,
        }


def _span_values(span):
    values = span.__dict__
    yield from (values.get(name) for name in _SPAN_ARRAYS)
    yield from (c["tokens"] for c in values["_chunks"] if c["type"] == "text")


def _loader_from_refs(
    span_refs,
    message_refs,
    summary,
    tail,
    array_files=(),
    images=(),
    remap=(),
    arrays=(),
):
    """A loader unpickled in another process, over references its channel
    adopted into its own directory (``array_files``: the files its spans'
    arrays are in, adopted too; ``arrays``: their extents, not yet durable
    there)."""
    refs = [*span_refs, *message_refs]
    files = refs[0].file.files if refs else Files.current
    if files is None or not isinstance(files, Files):
        raise RuntimeError("a restored rollout was sent to a process with no directory")
    loader = _Loader(
        files,
        files.refs(ref.row() for ref in span_refs),
        files.refs(ref.row() for ref in message_refs),
        summary,
        np.asarray(
            sorted(files.indexes([f.name for f in array_files])), dtype=np.int64
        ),
    )
    loader.images = tuple(images)
    loader.remap_images(remap)
    loader.tail = tail
    if arrays:
        loader.array_rows = files.refs(ref.row() for ref in arrays)
    return loader


def _array_rows(spans):
    """The spilled arrays ``spans`` name, as ``(name, offset, length)``
    rows."""
    return [
        (array.holder.name, array.offset, array.nbytes)
        for span in spans
        for array in _span_values(span)
        if isinstance(array, _Spilled) and isinstance(array.holder, File)
    ]


class _TrajectoryCapture:
    """A trajectory's content at the capture, for the save's thread."""

    __slots__ = (
        "trajectory",
        "key",
        "spans",
        "messages",
        "loader",
        "tail",
        "tail_messages",
        "summary",
        "fields",
        "state",
    )

    def __init__(self, trajectory, key):
        self.trajectory, self.key = trajectory, key
        self.take()

    def take(self):
        """Take the trajectory's content now. A save that names it again
        later (an unfinished member, then the same rollout finished in the
        outbox) takes it again: every reference to it saves the latest."""
        trajectory = self.trajectory
        # Its fields, detached: sampling may change a mutable one (pending
        # tokens, say) before the save encodes them.
        self.fields = copy.deepcopy(
            {
                key: value
                for key, value in vars(trajectory).items()
                if key not in ("_spans", "messages")
            }
        )
        self.loader = loader = unloaded(trajectory)
        self.tail = None
        # The tail's message list itself: a rewrite reported since replaces
        # it, and the commit leaves the replacement whole.
        self.tail_messages = None
        if loader is not None:
            with loader.guard:
                tail = loader.tail
                self.tail = (
                    None
                    if tail is None
                    else (tail[0], list(tail[1]), tail[2], list(tail[3]))
                )
                self.tail_messages = None if tail is None else tail[3]
                summary = dict(loader.summary)
            self.spans = self.messages = None
            if self.tail is not None:
                summary["spans"] = self.tail[0] + len(self.tail[1])
                summary.pop("layout", None)
                if any(span.kind == "generated" for span in self.tail[1]):
                    summary["generated"] = True
            self.summary = summary
        else:
            self.spans = list(trajectory._spans)
            self.messages = list(trajectory.messages)
            self.summary = {
                "spans": len(self.spans),
                "generated": any(span.kind == "generated" for span in self.spans),
                "done": bool(trajectory.done),
                "layout": layout_summary(self.spans),
            }
        self.summary["done"] = bool(trajectory.done)


class _JournalCapture:
    """A journal update, written once and referenced by later saves."""

    __slots__ = ("update", "committed", "payload", "sources")

    def __init__(self, update, committed=None, payload=None, sources=()):
        self.update, self.committed = update, committed
        self.payload, self.sources = payload, sources


class _CommittedUpdate:
    """A journal update in the checkpoint: its encoded marker and the
    references it names (``StateStore.release``, ``StateStore.read``)."""

    __slots__ = ("marker", "rows")

    def __init__(self, marker, rows):
        self.marker, self.rows = marker, rows

    def __eq__(self, other):
        if not isinstance(other, _CommittedUpdate):
            return NotImplemented
        return self.marker == other.marker

    __hash__ = None


class _Capture:
    """State captured for one save (``StateStore.capture``). Runs on the
    thread that mutates trajectories; the save encodes it off that thread."""

    def __init__(self, store):
        self.store = store
        store._apply_promotions()
        self.trajectories = {}
        self.spills = []

    def trajectory(self, trajectory):
        """The trajectory's fields, standing for it in the saved state; its
        spans and messages are referenced through its head."""
        capture = self.trajectories.get(trajectory.id)
        if capture is None or capture.trajectory is not trajectory:
            capture = _TrajectoryCapture(trajectory, _capture_key.get())
            self.trajectories[trajectory.id] = capture
        else:
            capture.take()
        # The state callers get, and may adjust (the engine does): the save
        # encodes the latest one taken for the trajectory.
        capture.state = {**capture.fields, _TRAJECTORY: capture}
        return capture.state

    def spill(self, trajectory):
        """An unfinished trajectory not saved for recovery. Its arrays already
        have references (written on arrival); the save releases the token
        ids of its earlier runs."""
        self.spills.append(trajectory)

    def update(self, update):
        """A journal update: written on its first save, referenced after.

        An update whose chunks are ``TrainingBatch`` objects is journaled by
        reference: its trajectories' span metadata references plus a recipe
        per datum, as ``StateStore.read`` returns it to the trainer
        (``AsyncTrainer._restore_update``). Others are written as they are.
        """
        if isinstance(update, _CommittedUpdate):
            return _JournalCapture(update, committed=update)
        committed = self.store._journal.get(id(update))
        if committed is not None and committed[0] is update:
            return _JournalCapture(update, committed=committed[1])
        if not isinstance(update, dict):
            return _JournalCapture(update, payload=update)
        chunks, kind = update.get("chunks"), "chunks"
        if chunks is None:
            chunks, kind = [update.get("data")], "data"
        if not all(isinstance(chunk, TrainingBatch) for chunk in chunks):
            return _JournalCapture(update, payload=update)
        sources, builds, trajectories, recipes, proximal = {}, {}, [], [], []
        for chunk in chunks:
            custom = {item.custom is not None for item in chunk._items}
            if len(custom) > 1:
                return _JournalCapture(update, payload=update)
            items = []
            for item in chunk._items:
                source = item.source
                if id(source) not in sources:
                    sources[id(source)] = len(trajectories)
                    trajectories.append(
                        (
                            {
                                key: value
                                for key, value in dict(vars(source)).items()
                                # A replay builds datums from spans: a source
                                # that is the trajectory itself (restored, not
                                # loaded when batched) may hold messages since,
                                # as references or content, and none are kept.
                                if key not in ("_spans", "_source_id", "messages")
                            },
                            # Not loaded: its committed references, read
                            # off the event loop by the save.
                            unloaded(source) or list(source._spans),
                        )
                    )
                build = item.build
                if id(build) not in builds:
                    builds[id(build)] = (
                        len(builds),
                        {
                            "current_step": build.current_step,
                            "max_staleness": build.max_staleness,
                            "include_loss_mask": build.include_loss_mask,
                            "loss": build.loss is not None,
                        },
                    )
                row = None
                if item.proximal is not None:
                    row = len(proximal)
                    array = np.asarray(item.proximal[0])
                    if array.dtype not in (np.float32, np.float64):
                        array = array.astype(np.float64)
                    proximal.append(array)
                items.append(
                    {
                        "trajectory": sources[id(source)],
                        "run": item.run,
                        "advantage": float(item.advantage),
                        "denominator": float(item.denominator),
                        "length": item.length,
                        "advantaged": item.advantaged,
                        "routing_handle": item.routing_handle,
                        "recovered": item.recovered,
                        "build": builds[id(build)][0],
                        "proximal": row,
                        "max_importance_weight": None
                        if item.proximal is None
                        else float(item.proximal[1]),
                        "drop_recovery": item.drop_recovery,
                        "drop_routing": item.drop_routing,
                    }
                )
            recipes.append({"custom": True in custom, "items": items})
        payload = {
            "kind": kind,
            "optimizer": update["optimizer"],
            "chunks": recipes,
            "builds": [build for _, build in builds.values()],
            "proximal": proximal,
        }
        return _JournalCapture(update, payload=payload, sources=trajectories)

    def record(self, value):
        return self.update(value)


@dataclass
class _HeadRows:
    """A loaded trajectory's committed head: the span and message objects it
    names, with their rows, files and images, so the next save writes rows
    for what the trajectory added since, not all of it again."""

    trajectory: weakref.ref
    spans: list
    messages: list
    span_rows: np.ndarray
    message_rows: np.ndarray
    files: np.ndarray
    images: tuple
    fields: str

    def extends(self, trajectory, spans, messages):
        """Whether ``spans`` and ``messages`` begin with the committed ones,
        the same objects (a replaced span or message names new content), each
        message now immutable (written and promoted: a plain dict written but
        not yet promoted could still change in place)."""
        return (
            self.trajectory() is trajectory
            and len(spans) >= len(self.spans)
            and len(messages) >= len(self.messages)
            and all(map(operator.is_, spans, self.spans))
            and all(map(operator.is_, messages, self.messages))
            and all(message_ref(m) is not None for m in self.messages)
        )

    def names_all(self, trajectory):
        """Whether the committed head names all ``trajectory`` holds now."""
        state = trajectory.__dict__
        spans, messages = state.get("_spans"), state.get("messages")
        return (
            spans is not None
            and messages is not None
            and len(spans) == len(self.spans)
            and len(messages) == len(self.messages)
            and self.extends(trajectory, spans, messages)
        )


class _Save:
    """One save's encoding, on the save's thread."""

    def __init__(self, store):
        self.store, self.files = store, store.files
        self.heads, self.keep = [], set()
        self.state_rows = []
        # Objects this save wrote, promoted to references once it commits:
        # (span, metadata (name, offset, length), {path: (name, offset)}),
        # (trajectory, index, message, (name, offset, length)).
        self.span_promotions, self.message_promotions = [], []
        # The journal's sources' spans, with whether each source is done.
        self.journal_spans = []
        self.journal = []
        self.stats = {
            "spans_written": 0,
            "messages_written": 0,
            "arrays_written": 0,
            "array_bytes_written": 0,
            "heads": 0,
        }
        self._written_spans = {}
        # Rollout id -> trajectory of each head this save names.
        self._headed = {}
        # id(array) -> file name of arrays this save wrote.
        self._array_files = {}
        # Unloaded trajectories whose head this save extends: their loaders
        # take the new head once it commits.
        self.lazy = []
        # Loaded trajectories whose head this save writes: what it names,
        # kept once it commits so the next save extends it (_HeadRows).
        self.loaded = []
        # Image handles of content this save names, to copy into the
        # checkpoint's image store, and the images the run state names
        # outside heads (journal entries, handles in the state itself).
        self.image_handles = {}
        self.state_images = set()
        # Image stores of other checkpoints whose rollouts this save brings
        # in, by directory: sources of their images.
        self.image_sources = {}

    def writer(self, key):
        return self.store._store.writer(key)

    def resolve(self, value):
        if isinstance(value, dict) and isinstance(
            value.get(_TRAJECTORY), _TrajectoryCapture
        ):
            capture = value[_TRAJECTORY]
            self._head(
                capture, {k: v for k, v in capture.state.items() if k != _TRAJECTORY}
            )
            return {_ROLLOUT: capture.trajectory.id}
        if isinstance(value, _JournalCapture):
            return self._journal(value)
        if isinstance(value, dict) and isinstance(value.get(_LAZY_KEY), _Loader):
            # A restored state saved back as it was loaded: its references.
            return self._restored(value)
        if isinstance(value, dict):
            if any(key in value for key in _RESERVED):
                raise ValueError("checkpoint state contains reserved record metadata")
            return {key: self.resolve(item) for key, item in value.items()}
        if isinstance(value, (list, tuple)):
            return [self.resolve(item) for item in value]
        if isinstance(value, np.ndarray):
            return self._array(value, None)
        return encode_state(value)

    def _restored(self, state):
        loader = state[_LAZY_KEY]
        fields = {
            k: v for k, v in state.items() if k not in (_LAZY_KEY, _IMAGE_HANDLES_KEY)
        }
        if loader.tail is not None:
            raise ValueError("a restored state with additions cannot be saved back")
        # Loaded from another directory: its files become this one's.
        self._adopt(self._loader_files(loader))
        span_rows = [ref.row() for ref in loader.span_refs()]
        files = self._committed_files(loader)
        if loader.journal:
            names = self.files.names(files)
            self.state_rows.extend(span_rows)
            self.state_rows.extend((name, 0, 0) for name in names)
            self.state_images.update(loader.images)
            handles = {**loader.image_handles(), **loader.image_remap}
            self.image_handles.update(handles)
            return {
                **encode_state(fields),
                _SPAN_REFS: [list(row) for row in span_rows],
                _SPAN_FILES: names,
                _SPAN_IMAGES: sorted(loader.images),
                **_handles_entry(handles),
            }
        rollout = fields.get("id")
        if rollout in self._headed:
            return {_ROLLOUT: rollout}
        self._headed[rollout] = state
        encoded = encode_state(fields)
        encoded[_SUMMARY] = loader.summary
        span_rows, message_rows = self._loader_rows(loader)
        self.heads.append(
            v8.Head(
                rollout,
                None,
                _json(encoded),
                span_rows,
                message_rows,
                files,
                loader.images,
            )
        )
        return {_ROLLOUT: rollout}

    def _array(self, value, key):
        """A state array: written once, referenced (journal datums, packed
        state arrays)."""
        value = np.ascontiguousarray(value)
        if value.dtype.kind not in "biuf":
            raise ValueError(f"cannot store a {value.dtype} array in a checkpoint")
        (row,) = self.writer(key).write_arrays([value]).tolist()
        self.stats["array_bytes_written"] += value.nbytes
        (name,) = self.files.names([row[0]])
        self.state_rows.append((name, row[1], row[2]))
        return {
            _ARRAY: [name, row[1], row[2]],
            "dtype": value.dtype.str,
            "shape": list(value.shape),
        }

    def _span_rows(self, spans, key):
        """Metadata references of ``spans``, writing those without one."""
        missing = [
            span
            for span in spans
            if meta_ref(span) is None and id(span) not in self._written_spans
        ]
        if missing:
            self._write_spans(missing, key)
        rows = []
        for span in spans:
            ref = meta_ref(span)
            rows.append(
                ref.row() if ref is not None else self._written_spans[id(span)][1]
            )
        return rows

    def _write_spans(self, spans, key):
        writer = self.writer(key)
        # Arrays without a reference: a sampler in this process produced them
        # (with rollout workers, workers write every array on arrival).
        pending = [
            (span, path, value)
            for span in spans
            for path, value in unwritten_arrays(span)
        ]
        written = {}
        locations = {}
        if pending:
            rows = writer.write_arrays([value for _, _, value in pending]).tolist()
            names = self.files.names([row[0] for row in rows])
            for (span, path, value), row, name in zip(
                pending, rows, names, strict=True
            ):
                written[id(value)] = (name, row[1])
                self._array_files[id(value)] = name
                locations.setdefault(id(span), {})[path] = (name, row[1])
                self.stats["arrays_written"] += 1
                self.stats["array_bytes_written"] += value.nbytes
        blobs = [encode_span(span, written) for span in spans]
        rows = writer.write_blobs(blobs).tolist()
        names = self.files.names([row[0] for row in rows])
        for span, row, name in zip(spans, rows, names, strict=True):
            meta = (name, row[1], row[2])
            self._written_spans[id(span)] = (span, meta)
            self.span_promotions.append((span, meta, locations.get(id(span), {})))
        self.stats["spans_written"] += len(spans)

    def _message_rows(self, trajectory, messages, key, start=0):
        """Message references; ``trajectory`` (None for an unloaded one's
        additions) gets its written messages promoted after the commit
        (``messages`` are its own from index ``start``)."""
        missing = [
            (index, message)
            for index, message in enumerate(messages)
            if message_ref(message) is None
        ]
        written = {}
        if missing:
            blobs = [encode_message(message) for _, message in missing]
            rows = self.writer(key).write_blobs(blobs).tolist()
            names = self.files.names([row[0] for row in rows])
            for (index, message), row, name in zip(missing, rows, names, strict=True):
                ref = (name, row[1], row[2])
                written[index] = ref
                if trajectory is not None:
                    self.message_promotions.append(
                        (trajectory, start + index, message, ref)
                    )
            self.stats["messages_written"] += len(missing)
        return [
            message.ref.row() if index not in written else written[index]
            for index, message in enumerate(messages)
        ]

    def _head(self, capture, fields):
        trajectory, key = capture.trajectory, capture.key
        if trajectory.id in self._headed:
            # Named again (a pending group and the engine's state share it):
            # one head.
            if self._headed[trajectory.id] is not trajectory:
                raise ValueError(
                    f"two different trajectories with id {trajectory.id} in one save"
                )
            return
        self._headed[trajectory.id] = trajectory
        self._adopt_foreign(capture)
        encoded = encode_state(fields)
        encoded[_SUMMARY] = capture.summary
        fields_bytes = _json(encoded)
        loader = capture.loader
        if loader is not None and capture.tail is None:
            if (
                _digest(fields_bytes) == loader.fields
                and loader.files is self.files
                and trajectory.id in self.store._committed_ids
            ):
                # Unloaded and unchanged: its committed head stays.
                self.keep.add(trajectory.id)
                return
            span_rows, message_rows = self._loader_rows(loader)
            files = self._committed_files(loader)
            arrays = self._loader_arrays(loader)
            # A committed head's images stay (the store keeps them); an
            # unloaded rollout never committed here names its own.
            images = sorted(loader.images)
            self.image_handles.update(loader.image_remap)
        elif loader is not None:
            span_start, tail_spans, message_start, tail_messages = capture.tail
            # Its committed rows, by this store's file indexes.
            prefix_spans, prefix_messages = self._loader_rows(loader)
            if span_start > len(prefix_spans) or message_start > len(prefix_messages):
                raise RuntimeError("a restored rollout's additions skip content")
            span_rows = np.concatenate(
                [
                    prefix_spans[:span_start],
                    self.files.refs(self._span_rows(tail_spans, key)),
                ]
            )
            message_rows = np.concatenate(
                [
                    prefix_messages[:message_start],
                    self.files.refs(self._message_rows(None, tail_messages, key)),
                ]
            )
            files = np.union1d(
                self._committed_files(loader), self._span_files(tail_spans)
            )
            arrays = np.concatenate(
                [self._loader_arrays(loader), self._arrays(tail_spans)]
            )
            images = sorted(
                set(loader.images) | set(self._images(tail_spans, tail_messages))
            )
            self.image_handles.update(loader.image_remap)
            self.lazy.append(
                (capture, span_rows, message_rows, files, fields_bytes, images)
            )
        else:
            spans, messages = capture.spans, capture.messages
            committed = self.store._loaded_heads.get(trajectory.id)
            if committed is not None and committed.extends(trajectory, spans, messages):
                if (
                    len(spans) == len(committed.spans)
                    and len(messages) == len(committed.messages)
                    and _digest(fields_bytes) == committed.fields
                ):
                    # Loaded and unchanged: its committed head stays.
                    self.keep.add(trajectory.id)
                    return
                # Only what it added since its committed head: the rest has
                # rows, files and images already.
                tail_spans = spans[len(committed.spans) :]
                tail_messages = messages[len(committed.messages) :]
                span_rows = np.concatenate(
                    [
                        committed.span_rows,
                        self.files.refs(self._span_rows(tail_spans, key)),
                    ]
                )
                message_rows = np.concatenate(
                    [
                        committed.message_rows,
                        self.files.refs(
                            self._message_rows(
                                trajectory,
                                tail_messages,
                                key,
                                start=len(committed.messages),
                            )
                        ),
                    ]
                )
                files = np.union1d(committed.files, self._span_files(tail_spans))
                arrays = self._arrays(tail_spans)
                images = sorted(
                    set(committed.images) | set(self._images(tail_spans, tail_messages))
                )
            else:
                span_rows = self.files.refs(self._span_rows(spans, key))
                message_rows = self.files.refs(
                    self._message_rows(trajectory, messages, key)
                )
                files = self._span_files(spans)
                arrays = self._arrays(spans)
                images = self._images(spans, messages)
            self.loaded.append(
                _HeadRows(
                    weakref.ref(trajectory),
                    spans,
                    messages,
                    span_rows,
                    message_rows,
                    files,
                    tuple(images),
                    _digest(fields_bytes),
                )
            )
        self.heads.append(
            v8.Head(
                trajectory.id,
                key,
                fields_bytes,
                span_rows,
                message_rows,
                files,
                images,
                arrays,
            )
        )

    def _images(self, spans, messages):
        """The images ``spans`` and ``messages`` name (sha256 hex, sorted);
        their handles are copied into the checkpoint's image store."""
        found = {**_span_images(spans), **_message_images(messages)}
        self.image_handles.update(found)
        return sorted(found)

    def _span_files(self, spans):
        """File indexes of the arrays ``spans`` name, written now or before."""
        names = set()
        for span in spans:
            values = span.__dict__
            arrays = [values.get(name) for name in _SPAN_ARRAYS]
            arrays += [c["tokens"] for c in values["_chunks"] if c["type"] == "text"]
            for array in arrays:
                if isinstance(array, _Spilled) and isinstance(array.holder, File):
                    names.add(array.holder.name)
                elif isinstance(array, np.ndarray) and id(array) in self._array_files:
                    names.add(self._array_files[id(array)])
        return np.asarray(sorted(self.files.indexes(sorted(names))), dtype=np.int64)

    def _arrays(self, spans):
        """References of the spilled arrays ``spans`` name
        (``store.Head.arrays``): the commit makes them durable with it, in
        whatever file they are (a worker's arrays may be in a file their
        metadata is not)."""
        return self.files.refs(_array_rows(spans))

    def _loader_arrays(self, loader):
        """The array extents a rollout's loader holds (a worker's rollout
        delivered unloaded, not yet committed here), in this store."""
        return self.files.refs(ref.row() for ref in loader.array_refs())

    def _foreign(self, files):
        """Whether ``files`` is a view of another directory."""
        return files is not self.files and os.path.realpath(
            files.directory
        ) != os.path.realpath(self.files.directory)

    def _adopt_foreign(self, capture):
        """Bring in the files of another directory a captured trajectory's
        references name (restored there, saved here)."""
        files = []
        loader = capture.loader
        spans, messages = capture.spans or (), capture.messages or ()
        if loader is not None:
            files.extend(self._loader_files(loader))
            if capture.tail is not None:
                spans, messages = capture.tail[1], capture.tail[3]
        for span in spans:
            ref = meta_ref(span)
            files.append(None if ref is None else ref.file)
            for value in _span_values(span):
                if isinstance(value, _Spilled) and isinstance(value.holder, File):
                    files.append(value.holder)
        for message in messages:
            ref = message_ref(message)
            files.append(None if ref is None else ref.file)
        self._adopt(files)

    def _loader_files(self, loader):
        """The files a restored rollout's loader names when it is a view of
        another directory, whose image handles it takes; none otherwise."""
        if not self._foreign(loader.files):
            return []
        if loader.images:
            self.image_handles.update(loader.image_handles())
        return [
            *(ref.file for ref in loader.span_refs()),
            *(ref.file for ref in loader.message_refs()),
            *loader.array_files(),
        ]

    def _adopt(self, files):
        """Adopt the files of other directories among ``files`` under their
        own names, with each directory's image store as a source of the
        images they name."""
        found = {}
        for file in files:
            if file is not None and self._foreign(file.files):
                found[(os.fspath(file.files.directory), file.name)] = file.files
        for directory, name in found:
            path = Path(directory) / v8.segment_file(name)
            # Another store's writes may not be durable: synced here, the
            # whole file is (a head may name its arrays only by file).
            with open(path, "rb") as file:
                os.fsync(file.fileno())
                size = os.fstat(file.fileno()).st_size
            self.store._store.adopt(path, size)
            self.image_sources.setdefault(
                directory, ImageStore(Path(directory) / "images")
            )

    def _loader_rows(self, loader):
        """A loader's span and message references in this store (another
        store object's loader, over the same directory, names files by
        their own indexes)."""
        if loader.files is self.files:
            return loader.span_rows, loader.message_rows
        return (
            self.files.refs(ref.row() for ref in loader.span_refs()),
            self.files.refs(ref.row() for ref in loader.message_refs()),
        )

    def _committed_files(self, loader):
        """The files a restored rollout's committed head reaches."""
        if loader.file_rows is not None and loader.files is not self.files:
            return np.asarray(
                self.files.indexes(loader.files.names(loader.file_rows)),
                dtype=np.int64,
            )
        if loader.file_rows is not None:
            return np.asarray(loader.file_rows, dtype=np.int64)
        # Restored without file sets: read its span metadata once.
        spans = [
            decode_span(blob, self.files)
            for blob in self.files.read_blobs(loader.span_refs())
        ]
        loader.file_rows = self._span_files(spans)
        return loader.file_rows

    def _journal(self, capture):
        if capture.committed is not None:
            self.state_rows.extend(capture.committed.rows)
            self.state_images.update(capture.committed.marker.get("images", ()))
            return capture.committed.marker
        rows_before = len(self.state_rows)
        images = {handle.sha256: handle for handle in _state_handles(capture.payload)}
        body = self.resolve(capture.payload)
        if capture.sources:
            trajectories = []
            for fields, spans in capture.sources:
                if isinstance(spans, _Loader):
                    loader = spans
                    with loader.guard:
                        tail = None if loader.tail is None else list(loader.tail[1])
                        start = None if loader.tail is None else loader.tail[0]
                    rows = [ref.row() for ref in loader.span_refs()]
                    # Its arrays' extents, while not yet committed here.
                    self.state_rows.extend(ref.row() for ref in loader.array_refs())
                    if tail is not None:
                        rows = rows[:start] + self._span_rows(tail, None)
                        files = np.union1d(
                            self._committed_files(loader), self._span_files(tail)
                        )
                        self.state_rows.extend(_array_rows(tail))
                    else:
                        files = self._committed_files(loader)
                    found = {
                        **loader.image_handles(),
                        **loader.image_remap,
                        **_span_images(tail or ()),
                    }
                    named = set(loader.images) | set(found)
                    images.update(found)
                else:
                    rows = self._span_rows(spans, None)
                    files = self._span_files(spans)
                    self.state_rows.extend(_array_rows(spans))
                    self.journal_spans.append((spans, bool(fields.get("done"))))
                    found = _span_images(spans)
                    named = set(found)
                    images.update(found)
                self.state_rows.extend(rows)
                # The journal may be the only root of the files these spans'
                # arrays are in: an empty reference to each keeps it.
                names = self.files.names(files)
                self.state_rows.extend((name, 0, 0) for name in names)
                trajectories.append(
                    {
                        **encode_state(fields),
                        _SPAN_REFS: [list(row) for row in rows],
                        _SPAN_FILES: names,
                        _SPAN_IMAGES: sorted(named),
                        **_handles_entry(found),
                    }
                )
            body["trajectories"] = trajectories
        (row,) = self.writer(None).write_blobs([_json(body)]).tolist()
        (name,) = self.files.names([row[0]])
        ref = (name, row[1], row[2])
        self.state_rows.append(ref)
        marker = {_UPDATE: 1, _BLOB: list(ref)}
        digests = set(images)
        for trajectory in body.get("trajectories", ()):
            digests.update(trajectory.get(_SPAN_IMAGES, ()))
        if digests:
            marker["images"] = sorted(digests)
        self.state_images.update(digests)
        self.image_handles.update(
            {d: h for d, h in images.items() if isinstance(h, ImageHandle)}
        )
        self.journal.append(
            (capture.update, _CommittedUpdate(marker, self.state_rows[rows_before:]))
        )
        return marker


class StateStore:
    """Trainer state in ``run_dir``, storage version 8."""

    def __init__(self, config: Checkpointing, *, spill_arrays=None):
        self.directory = Path(config.run_dir)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.images = ImageStore(self.directory / "images")
        # The manifest (the run state, with the storage entry).
        self.path = self.directory / "trainer.json"
        self.stats = {"saves": 0, "seconds": 0.0, "new_bytes": 0, "adopted_bytes": 0}
        if spill_arrays is None:
            spill_arrays = config.spill_arrays is not False
        self._spill_arrays = spill_arrays
        self._lock = None
        # Opening has no side effects until something writes or commits.
        self._store = v8.Store.open(self.directory)
        self.files = Files(self._store)
        # id(update) -> (update, _CommittedUpdate) of committed journal updates.
        self._journal = {}
        self._promotions = []
        self._promotions_lock = threading.Lock()
        # Digest of each committed head's fields, by rollout id.
        self._committed_fields = {}
        # Rollout ids of the committed heads: an unchanged unloaded rollout
        # keeps its head only while it is one.
        self._committed_ids = set()
        # Loaded trajectories' committed heads, by rollout id (_HeadRows).
        self._loaded_heads = {}
        self._flusher = None
        self._flushing = threading.Event()
        # The storage entry of an earlier version's manifest this store
        # migrates on its first save (``_legacy_checkpoint``); None once
        # checked and there is none.
        self._migrating = None
        self._checked_version = False

    # Seconds between write-backs of what workers appended to adopted files.
    FLUSH_INTERVAL = 30.0

    def _flush_adopted(self):
        """Write back workers' new bytes between saves (``Store.flush_adopted``),
        so a save's sync finds them already written. Only a performance aid:
        a failure here leaves the next commit's own sync to do the work."""
        while not self._flushing.wait(self.FLUSH_INTERVAL):
            try:
                files, written = self._store.flush_adopted()
            except Exception as error:
                # Never fatal, and never silent: the commit still syncs.
                self.stats["flush_error"] = repr(error)
                continue
            self.stats["flushed_bytes"] = self.stats.get("flushed_bytes", 0) + written
            self.stats["flushed_files"] = self.stats.get("flushed_files", 0) + files

    def __enter__(self):
        import fcntl

        self._lock = (self.directory / ".lock").open("a+")
        try:
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self._lock.close()
            raise RuntimeError(
                "another trainer owns this checkpoint directory"
            ) from None
        # References unpickled outside a rollout worker channel resolve here.
        Files.current = self.files
        self._flushing.clear()
        self._flusher = threading.Thread(
            target=self._flush_adopted, name="river-checkpoint-flush", daemon=True
        )
        self._flusher.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        if Files.current is self.files:
            Files.current = None
        if self._flusher is not None:
            self._flushing.set()
            self._flusher.join()
            self._flusher = None
        self._store.close()
        self._lock.close()

    def capture(self):
        return _Capture(self)

    def _live_images(self):
        """Images live rollouts name outside the commit: those of unloaded
        ones (their loaders) and of loaded ones whose head a store of this
        directory committed before, in this process. A rollout a snapshot
        left out may be saved again."""
        return self.files.live_images()

    def _check_version(self):
        """Find an earlier storage version's manifest (once) and refuse to
        migrate it without the opt-in."""
        if not self._checked_version:
            legacy = _legacy_manifest(self.path)
            self._migrating = None if legacy is None else legacy["__river_arrays__"]
            self._checked_version = True
            if legacy is not None:
                _legacy.require_migration(
                    self.directory, self._migrating["version"], STORAGE_VERSION
                )
                return legacy
        elif self._migrating is not None:
            _legacy.require_migration(
                self.directory, self._migrating["version"], STORAGE_VERSION
            )
        return None

    def save(self, state, *, images=None, spills=()):
        """Commit ``state``: write what has no reference, then the heads and
        the manifest."""
        self._check_version()
        if self._migrating is not None:
            # Before the first commit replaces the older version's manifest.
            _legacy.preserve(
                self.directory, self.path, self._migrating, self.images.directory
            )
        started = time.monotonic()
        # Seconds of each step of the save, to tell a slow encode from a slow
        # commit (``commit_phases`` splits the commit itself).
        phases = {}
        mark = started

        def step(name):
            nonlocal mark
            now = time.monotonic()
            phases[name] = phases.get(name, 0.0) + now - mark
            mark = now

        encoder = _Save(self)
        encoded = encoder.resolve(state)
        # Images: those the state names itself and those of content this save
        # writes are copied (verified when present) into the checkpoint's
        # image store before the commit names them; after it, the store keeps
        # only the images a committed head or the state names.
        in_state = {handle.sha256: handle for handle in _state_handles(state)}
        handles = {**encoder.image_handles, **in_state}
        if handles:
            _copy_images(
                self.images,
                list(handles.values()),
                [images, *encoder.image_sources.values()],
            )
        state_bytes = _json(encoded)
        state_refs = self.files.refs(encoder.state_rows)
        step("encode")

        def pins():
            step("commit")
            names = self.files.pins()
            step("pins")
            return names

        committed = self._store.commit(
            encoder.heads,
            sorted(encoder.keep),
            state_bytes,
            state_refs,
            # Called once the commit has taken its starting point, so a file
            # adopted meanwhile is spared by its collection.
            pins,
            state_images=sorted(encoder.state_images | set(in_state)),
        )
        step("commit")
        # Migrated: the manifest is version 8 now.
        self._migrating = None
        self.images.prune(self._store.live_images() | self._live_images())
        step("images")
        # Before the promotions, which update their messages.
        with self._promotions_lock:
            loaded = {
                rollout: rows
                for rollout, rows in self._loaded_heads.items()
                if rollout in encoder._headed
                and not isinstance(encoder._headed[rollout], dict)
                and unloaded(encoder._headed[rollout]) is None
            }
            loaded.update({rows.trajectory().id: rows for rows in encoder.loaded})
            self._loaded_heads = loaded
        self._promote(encoder)
        self._release_tokens(encoder, spills)
        self._commit_lazy(encoder)
        for head in encoder.heads:
            self._committed_fields[head.rollout_id] = _digest(head.fields)
            named = encoder._headed.get(head.rollout_id)
            if head.images and named is not None and not isinstance(named, dict):
                self.files.root_images(named, head.images)
        self._committed_ids = {head.rollout_id for head in encoder.heads} | set(
            encoder.keep
        )
        for update, entry in encoder.journal:
            self._journal[id(update)] = (update, entry)
        step("promote")
        last = {
            "seconds": time.monotonic() - started,
            # Bytes the trainer wrote, and the workers' content it made
            # durable (adopted, never copied).
            "new_bytes": committed.written_bytes,
            "adopted_bytes": committed.adopted_bytes,
            "index_bytes": committed.index_bytes,
            # The heads and the index: what a save writes besides content.
            "head_bytes": committed.index_bytes,
            "heads_written": committed.heads_written,
            "heads_unchanged": committed.heads_unchanged,
            # Heads kept without being named again (unchanged since committed).
            "heads_kept": len(encoder.keep),
            "files_deleted": len(committed.deleted),
            # Seconds to the end of each commit phase (heads, synced, index,
            # manifest, replaced, collected).
            "commit_phases": {k: round(v, 3) for k, v in committed.phases.items()},
            # Seconds of the save's steps: encode (heads, state, images
            # copied), commit (less pins), pins, images (pruned), promote.
            "save_phases": {k: round(v, 3) for k, v in phases.items()},
            **encoder.stats,
        }
        self.stats["saves"] += 1
        self.stats["seconds"] += last["seconds"]
        self.stats["new_bytes"] += last["new_bytes"]
        self.stats["adopted_bytes"] += last["adopted_bytes"]
        self.stats["last"] = last

    def _promote(self, encoder):
        """References onto the objects this save wrote, now committed. With
        spilling off, their arrays stay in memory as well."""
        files = self.files
        keep = not self._spill_arrays
        for span, meta, locations in encoder.span_promotions:
            values = span.__dict__
            for path, (name, offset) in locations.items():
                if isinstance(path, str):
                    array = values[path]
                    values[path] = _Spilled(
                        files.file(name),
                        offset,
                        array.shape,
                        array.dtype,
                        array if keep else None,
                    )
                else:
                    chunk = values["_chunks"][path]
                    tokens = np.asarray(chunk["tokens"])
                    tokens.flags.writeable = False
                    # Token ids stay in memory too: the next turn resends them.
                    chunk["tokens"] = _Spilled(
                        files.file(name), offset, tokens.shape, tokens.dtype, tokens
                    )
            values["_meta_ref"] = BlobRef(files.file(meta[0]), meta[1], meta[2])
        with self._promotions_lock:
            self._promotions.extend(
                (
                    trajectory,
                    index,
                    message,
                    BlobRef(files.file(ref[0]), ref[1], ref[2]),
                )
                for trajectory, index, message, ref in encoder.message_promotions
            )

    def _release_tokens(self, encoder, spills):
        """With spilling on, written token ids stay in memory only for an
        unfinished rollout's current run, which the next turn resends: a
        finished rollout's, and those of runs a rewrite replaced, leave it.
        For the rollouts this save named (its heads, the journal's sources)
        and those it was given to spill."""
        if not self._spill_arrays:
            return
        named = [
            trajectory
            for trajectory in (*encoder._headed.values(), *spills)
            if not isinstance(trajectory, dict) and unloaded(trajectory) is None
        ]
        for spans, done in (
            *((list(t._spans), t.done) for t in named),
            *encoder.journal_spans,
        ):
            current = None if done or not spans else spans[-1].run
            for span in spans:
                if current is not None and span.run >= current:
                    continue
                for chunk in span._chunks:
                    tokens = chunk.get("tokens")
                    if isinstance(tokens, _Spilled):
                        tokens.cached = None

    def _commit_lazy(self, encoder):
        """Unloaded trajectories whose additions this save committed: their
        loaders now hold the new head, and the additions leave the tail."""
        for capture, span_rows, message_rows, files, fields, images in encoder.lazy:
            loader = capture.loader
            span_start, spans, message_start, messages = capture.tail
            with loader.guard:
                tail = loader.tail
                if tail is None:
                    continue

                # Its new head's rows name this store's files (it reads
                # through this store now), and its images include the
                # additions'.
                def update(loader=loader, rows=(span_rows, message_rows, files)):
                    loader.span_rows, loader.message_rows, loader.file_rows = rows
                    # Committed: its arrays are durable here.
                    loader.array_rows = None

                self.files.move_loader(loader, update)
                loader.fields = _digest(fields)
                loader.images = tuple(images)
                tail[0] = span_start + len(spans)
                del tail[1][: len(spans)]
                if tail[3] is capture.tail_messages:
                    added = message_start + len(messages) - tail[2]
                    tail[2] += added
                    del tail[3][:added]
                if not tail[1] and not tail[3]:
                    loader.tail = None
                loader.summary = dict(capture.summary)
                loader.holders = object()

    def _apply_promotions(self):
        """Written messages become ``WrittenMessage``s, on the thread that
        owns the trajectories (``capture``)."""
        with self._promotions_lock:
            promotions, self._promotions = self._promotions, []
        for trajectory, index, message, ref in promotions:
            messages = trajectory.__dict__.get("messages")
            if (
                messages is not None
                and index is not None
                and index < len(messages)
                and messages[index] is message
            ):
                messages[index] = written = written_message(message, ref)
                # Its committed head names the same message.
                committed = self._loaded_heads.get(trajectory.id)
                if (
                    committed is not None
                    and index < len(committed.messages)
                    and committed.messages[index] is message
                ):
                    committed.messages[index] = written

    def load(self, *, lazy_records=False, restore=False):
        """The committed state, or None: trajectories come back unloaded,
        journal updates as references (``read``).

        A run directory of storage version 4 or 5 comes back fully read, as
        plain state, and its first save migrates it (``_legacy_checkpoint``).
        """
        self._checked_version = False
        legacy = self._check_version()
        if legacy is not None:
            return _legacy.load(self.directory, legacy)
        restored = self._store.restore()
        if restored is None:
            return None
        files = self.files
        heads = {}
        for index, rollout in enumerate(restored.rollout_ids):
            heads[rollout] = index
        self._committed_ids = set(heads)

        def trajectory(rollout):
            index = heads[rollout]
            fields = json.loads(restored.fields[index])
            summary = fields.pop(_SUMMARY, {})
            span_rows = restored.spans[
                restored.span_starts[index] : restored.span_starts[index + 1]
            ]
            message_rows = restored.messages[
                restored.message_starts[index] : restored.message_starts[index + 1]
            ]
            file_rows = None
            if getattr(restored, "file_starts", None) is not None:
                file_rows = restored.files[
                    restored.file_starts[index] : restored.file_starts[index + 1]
                ]
            loader = _Loader(
                files,
                span_rows,
                message_rows,
                summary,
                file_rows,
                restored.fields[index],
                restored.images[
                    restored.image_starts[index] : restored.image_starts[index + 1]
                ],
            )
            self._committed_fields[rollout] = loader.fields
            state = {**fields, "version": fields.get("version", 1), _LAZY_KEY: loader}
            if not self._spill_arrays:
                # Nothing stays on disk to read later: it comes back whole.
                return _read_whole(state, files)
            if loader.images:
                # Its content's image handles, for a resume to re-upload and
                # remap (``Trajectory.from_state_dict`` gives the remapped
                # ones to the loader, which uses them as it loads).
                state[_IMAGE_HANDLES_KEY] = list(loader.image_handles().values())
            return state

        def expand(value):
            if isinstance(value, dict):
                if _ROLLOUT in value and len(value) == 1:
                    return trajectory(value[_ROLLOUT])
                if value.get(_UPDATE) == 1 and _BLOB in value:
                    committed = _CommittedUpdate(value, self._update_rows(value))
                    # Without ``lazy_records``, its content, as written.
                    return committed if lazy_records else self.read(committed)
                if _ARRAY in value:
                    return self._read_array(value)
                if _SPAN_REFS in value:
                    # A journaled trajectory saved inline (a loaded state
                    # saved back).
                    return self._journal_trajectory(value)
                return {key: expand(item) for key, item in value.items()}
            if isinstance(value, list):
                return [expand(item) for item in value]
            return value

        return decode_state(expand(json.loads(restored.state)))

    def _update_rows(self, marker):
        """Every reference a committed journal update names: its body, and
        what the body names (span metadata, the files of span arrays, state
        arrays). A later save names them all again."""
        name, offset, length = marker[_BLOB]
        (blob,) = self.files.read_blobs(
            [BlobRef(self.files.file(name), offset, length)]
        )
        rows = [(name, offset, length)]

        def walk(item):
            if isinstance(item, dict):
                if _ARRAY in item:
                    rows.append(tuple(item[_ARRAY]))
                rows.extend(tuple(row) for row in item.get(_SPAN_REFS, ()))
                rows.extend((file, 0, 0) for file in item.get(_SPAN_FILES, ()))
                for value in item.values():
                    walk(value)
            elif isinstance(item, list):
                for value in item:
                    walk(value)

        walk(json.loads(blob))
        return rows

    def _read_array(self, entry):
        name, offset, length = entry[_ARRAY]
        dtype, shape = np.dtype(entry["dtype"]), tuple(entry["shape"])
        (array,) = self._store.read_arrays(
            self.files.refs([(name, offset, length)]), [dtype], [shape]
        )
        return array

    def read(self, value):
        """A journal update's content, from its reference: its arrays read,
        its trajectories unloaded (their spans load when a datum builds)."""
        if not isinstance(value, _CommittedUpdate):
            return value
        name, offset, length = value.marker[_BLOB]
        (blob,) = self.files.read_blobs(
            [BlobRef(self.files.file(name), offset, length)]
        )
        body = json.loads(blob)

        def expand(item):
            if isinstance(item, dict):
                if _ARRAY in item:
                    return self._read_array(item)
                if _SPAN_REFS in item:
                    return self._journal_trajectory(item)
                return {k: expand(v) for k, v in item.items()}
            if isinstance(item, list):
                return [expand(x) for x in item]
            return item

        return decode_state(expand(body))

    def _journal_trajectory(self, item):
        """A journaled trajectory's state, unloaded, over its span references."""
        files = self.files
        rows = files.refs(tuple(row) for row in item[_SPAN_REFS])
        fields = {
            k: v
            for k, v in item.items()
            if k not in (_SPAN_REFS, _SPAN_FILES, _SPAN_IMAGES, _IMAGE_HANDLES_KEY)
        }
        loader = _Loader(
            files,
            rows,
            v8.refs(),
            {"spans": len(rows), "generated": True, "done": True},
            np.asarray(
                sorted(files.indexes(item.get(_SPAN_FILES, []))), dtype=np.int64
            ),
            images=item.get(_SPAN_IMAGES, ()),
        )
        loader.journal = True
        state = {**fields, "version": fields.get("version", 1), _LAZY_KEY: loader}
        if loader.images:
            # Its spans' image handles, for a resume to re-upload and remap
            # with the rest of the update (``Trajectory.from_state_dict``
            # gives the remapped ones to the loader).
            handles = {
                handle.sha256: handle
                for handle in _state_handles(item.get(_IMAGE_HANDLES_KEY, ()))
            }
            if not set(loader.images) <= set(handles):
                handles = {**loader.image_handles(), **handles}
            state[_IMAGE_HANDLES_KEY] = list(handles.values())
        return state

    def release(self, value):
        """A committed journal update's reference, else ``value``."""
        entry = self._journal.pop(id(value), None)
        if entry is None or entry[0] is not value:
            return value
        return entry[1]

    def unload(self, trajectory, *, finished=True):
        """Drop a trajectory's spans and messages from memory when every one
        has a reference; they load again on first use. A finished one's head
        is committed as it is; ``finished=False`` also takes one still
        running (another process's copy, which it extends unloaded)."""
        if (finished and not trajectory.done) or unloaded(trajectory) is not None:
            return False
        self._apply_promotions()
        committed = self._loaded_heads.get(trajectory.id)
        # Whether its committed head names all it holds: a running copy may
        # have grown since the save captured it.
        current = committed is not None and committed.names_all(trajectory)
        loader = unload_written(trajectory, self.files, finished=finished)
        if loader is None:
            return False
        # Its loader names its head from now on.
        self._loaded_heads.pop(trajectory.id, None)
        # A save keeps its committed head unless the fields change, when that
        # head names all it holds.
        loader.fields = (
            self._committed_fields.get(trajectory.id) if finished or current else None
        )
        return True


def _copy_images(store, handles, sources):
    """Copy each of ``handles``' images into ``store`` from the first of
    ``sources`` holding it (the caller's, then other checkpoints')."""
    sources = [source for source in sources if source is not None]
    for handle in {handle.sha256: handle for handle in handles}.values():
        error = None
        for source in sources:
            try:
                store.copy_images([handle], source)
                break
            except (OSError, ValueError) as failed:
                error = failed
        else:
            if error is not None:
                raise error
            store.copy_images([handle], None)


def _read_whole(state, files):
    """A restored trajectory's state with its spans and messages read, as
    plain values, instead of its loader."""
    loader = state[_LAZY_KEY]
    fields = {k: v for k, v in state.items() if k != _LAZY_KEY}
    spans = [decode_span(blob, files) for blob in files.read_blobs(loader.span_refs())]
    return {
        **fields,
        "spans": [span.state_dict() for span in spans],
        "messages": [
            json.loads(blob) for blob in files.read_blobs(loader.message_refs())
        ],
    }


def unload_written(trajectory, files, *, finished=True):
    """Drop a finished trajectory's spans and messages from memory when every
    one is written (has a reference): it keeps only references and loads on
    first use. Returns its loader, or None when something is unwritten.
    ``finished=False`` takes a running one too. Call on the thread that owns
    the trajectory."""
    state = trajectory.__dict__
    spans, messages = state.get("_spans"), state.get("messages")
    if spans is None or messages is None or (finished and not trajectory.done):
        return None
    span_refs = [meta_ref(span) for span in spans]
    message_refs = [message_ref(message) for message in messages]
    if None in span_refs or None in message_refs:
        return None
    names = {
        value.holder.name
        for span in spans
        for value in _span_values(span)
        if isinstance(value, _Spilled) and isinstance(value.holder, File)
    }
    loader = _Loader(
        files,
        files.refs(ref.row() for ref in span_refs),
        files.refs(ref.row() for ref in message_refs),
        {
            "spans": len(spans),
            "generated": any(span.kind == "generated" for span in spans),
            "done": bool(trajectory.done),
            "layout": layout_summary(spans),
        },
        np.asarray(sorted(files.indexes(sorted(names))), dtype=np.int64),
    )
    # Its arrays' extents: a worker's rollout reaches the trainer unloaded,
    # and the trainer's first commit of it makes them durable.
    loader.array_rows = files.refs(_array_rows(spans))
    # Its images, by digest: a save that names it before any head of it is
    # committed (a worker's rollout the trainer first saves unloaded) copies
    # them into the checkpoint and keeps them.
    handles = {**_span_images(spans), **_message_images(messages)}
    loader.images = tuple(sorted(handles))
    loader.image_remap = handles
    with loader.guard:
        with _LAZY_LOCK:
            # What it loaded from, if it was restored: released with it.
            _LOADED.pop(trajectory, None)
            _LAZY[trajectory] = loader
        state.pop("_spans", None)
        state.pop("messages", None)
    return loader


def _set_array(span, path, value):
    """Point ``span``'s array at ``path`` (a name, or a text chunk's index)
    at ``value``: the same content, now with a reference."""
    if isinstance(path, str):
        span.__dict__[path] = value
    else:
        chunks = list(span._chunks)
        chunks[path] = {**chunks[path], "tokens": value}
        span.__dict__["_chunks"] = tuple(chunks)


class Arrivals:
    """Writes each span (its arrays and metadata) and each message as it
    arrives, into the files of its rollout group's key, and puts the
    references on the objects at once: nothing written here is written
    again, by this process or any other it is sent to.

    Token ids keep their arrays in memory as well (``_Spilled.cached``): the
    next turn resends them. ``drop`` releases them once a rollout is done.
    """

    def __init__(self, files):
        self.files, self.store = files, files.store
        self.lock = threading.Lock()
        self.keys = set()

    def write_new(self, spans, key=None, messages=None):
        """Write the spans without a reference at the end of ``spans`` (the
        sampled span and the prompt or framing before it) and the messages
        without one."""
        start = len(spans)
        while start > 0 and meta_ref(spans[start - 1]) is None:
            start -= 1
        self.write_spans(spans[start:], key)
        if messages is not None:
            self.write_messages(messages, key)

    def write_spans(self, spans, key=None):
        spans = [span for span in spans if meta_ref(span) is None]
        if not spans:
            return
        files = self.files
        with self.lock:
            writer = self.store.writer(key)
            self.keys.add(key)
            pending = [
                (span, path, value)
                for span in spans
                for path, value in unwritten_arrays(span)
            ]
            written = {}
            arrays = {}
            if pending:
                rows = writer.write_arrays([value for _, _, value in pending]).tolist()
                names = files.names([row[0] for row in rows])
                for (_, path, value), row, name in zip(
                    pending, rows, names, strict=True
                ):
                    written[id(value)] = (name, row[1])
                    # The File first, under the lock: it pins the file before
                    # any collection can see it unreferenced.
                    arrays[id(value)] = (files.file(name), row[1])
            rows = writer.write_blobs([encode_span(s, written) for s in spans]).tolist()
            names = files.names([row[0] for row in rows])
            metas = [
                BlobRef(files.file(name), row[1], row[2])
                for row, name in zip(rows, names, strict=True)
            ]
        for span, path, value in pending:
            file, offset = arrays[id(value)]
            cached = None
            if not isinstance(path, str):
                # Token ids stay in memory for the next turn, read-only.
                cached = np.asarray(value)
                cached.flags.writeable = False
            _set_array(
                span, path, _Spilled(file, offset, value.shape, value.dtype, cached)
            )
        for span, meta in zip(spans, metas, strict=True):
            span.__dict__["_meta_ref"] = meta

    def write_messages(self, messages, key=None):
        """Write the messages without a reference and replace each with its
        ``WrittenMessage``. Call on the thread that owns ``messages``."""
        missing = [
            (index, message)
            for index, message in enumerate(messages)
            if message_ref(message) is None
        ]
        if not missing:
            return
        with self.lock:
            rows = (
                self.store.writer(key)
                .write_blobs([encode_message(m) for _, m in missing])
                .tolist()
            )
            names = self.files.names([row[0] for row in rows])
            refs = [
                BlobRef(self.files.file(name), row[1], row[2])
                for row, name in zip(rows, names, strict=True)
            ]
            self.keys.add(key)
        for (index, message), ref in zip(missing, refs, strict=True):
            if messages[index] is message:
                messages[index] = written_message(message, ref)

    def unload(self, trajectory, key=None):
        """A finished rollout keeps only references: its remaining messages
        are written, and its spans and messages leave memory."""
        if unloaded(trajectory) is not None or not trajectory.done:
            return False
        self.write_spans(list(trajectory._spans), key)
        self.write_messages(trajectory.messages, key)
        return unload_written(trajectory, self.files) is not None

    def drop(self, trajectories):
        """Release in-memory copies of written token ids: the trajectories
        are done, so no turn resends them."""
        for trajectory in trajectories:
            if unloaded(trajectory) is not None:
                continue
            for span in list(trajectory._spans):
                for chunk in span._chunks:
                    tokens = chunk.get("tokens")
                    if isinstance(tokens, _Spilled):
                        tokens.cached = None

    def close_key(self, key):
        with self.lock:
            if key in self.keys:
                self.keys.discard(key)
                self.store.close_key(key)

    def retain(self, groups):
        """Close the files of keys no group in ``groups`` writes to."""
        for key in [k for k in self.keys if k not in groups]:
            self.close_key(key)


class _UnlinkedFile:
    """Another process's file that could not be adopted here (no directory
    is bound): arrays referencing it are read at once, while the sender's
    pin keeps it in place."""

    __slots__ = ("path",)

    def __init__(self, path):
        self.path = path


def reduce_file(file, lent):
    """Pickle a ``File`` for another process: its directory and name. The
    sender keeps the ``File`` (``lent``), so its file stays until the
    receiver has adopted it."""
    lent.append(file)
    return (_adopt_file, (str(file.files.directory), file.name))


def _adopt_file(directory, name):
    """Unpickle a ``File`` with no receiving directory."""
    return _UnlinkedFile(str(Path(directory) / v8.segment_file(name)))


def reduce_spilled(value):
    return (_adopt_spilled, (value.holder, value.offset, value.shape, value.dtype.str))


def _adopt_spilled(holder, offset, shape, dtype):
    if not isinstance(holder, _UnlinkedFile):
        return _Spilled(holder, offset, shape, dtype)
    import os

    dtype = np.dtype(dtype)
    count = int(np.prod(shape)) if shape else 1
    descriptor = os.open(holder.path, os.O_RDONLY)
    try:
        data = os.pread(descriptor, count * dtype.itemsize, offset)
    finally:
        os.close(descriptor)
    array = np.frombuffer(data, dtype=dtype, count=count).reshape(shape)
    array.flags.writeable = False
    return array


class Adopter:
    """Adopts the files another process sends references to into ``files``'
    directory, under their own names (``_Unpickler``).

    Every reference received adopts its file again: a collection deletes an
    adopted file once nothing here references it, while its writer may still
    append to it and send references to what it appended. Adopting again
    links a deleted file back in; a file still here is only marked as used,
    so a collection running now spares it, and needs its sender's file no
    more (a worker may exit with references still unread)."""

    def __init__(self, files):
        self.files = files

    def __call__(self, directory, name):
        files = self.files
        path = Path(directory) / v8.segment_file(name)
        # The reference first: it pins the file from here on, so a collection
        # that starts once the file is adopted finds it referenced.
        file = files.file(name)
        if path.parent != files.directory:
            # Only a link hands the file over: received references stay
            # readable after the sender acknowledges and removes its
            # directory. A copy would be filled only as bytes are read,
            # possibly after that, so a file that cannot be linked here
            # (another file system, or a bind mount) is refused while the
            # message is received, before it is acknowledged.
            try:
                files.store.adopt_linked(path)
            except ValueError as error:
                raise RuntimeError(
                    f"cannot receive rollout worker file {path}: {error}. "
                    "Keep the workers' directory on the same file system "
                    f"(and mount) as {files.directory}"
                ) from error
        return file


class ScratchStore:
    """A process's own storage version 8 directory under ``root``: a rollout
    worker's arrivals, or a trainer's scratch spill. Removed when closed;
    orphans of exited processes are removed on the next open."""

    def __init__(self, root, *, durable=False):
        import atexit
        import fcntl
        import os
        import uuid

        from .spill import _remove_orphans

        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
        with (root / ".river-spill.lock").open("a+") as root_lock:
            fcntl.flock(root_lock, fcntl.LOCK_EX)
            _remove_orphans(root)
            self.directory = root / f"river-spill-{os.getpid()}-{uuid.uuid4().hex[:12]}"
            self.directory.mkdir()
            self._lock = (self.directory / ".lock").open("a+")
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.files = Files(v8.Store.open(self.directory, durable=durable))
        self.arrivals = Arrivals(self.files)
        self._owner = os.getpid()
        self._closed = False
        atexit.register(self.close)

    def spill(self, trajectories):
        """Write what finished trajectories still hold only in memory and
        drop their token ids from memory: no turn resends them."""
        for trajectory in trajectories:
            if unloaded(trajectory) is None:
                self.arrivals.write_spans(list(trajectory._spans))
        self.arrivals.drop(trajectories)
        self.collect()

    def collect(self):
        """Delete files nothing in this process references any more."""
        if not self._closed:
            # Called after the collection takes its tick: a file adopted
            # meanwhile, on any thread, is spared.
            self.files.store.collect(self.files.pins)

    def close(self):
        import os
        import shutil

        if self._closed or os.getpid() != self._owner:
            return
        self._closed = True
        with contextlib.suppress(Exception):
            self.files.store.close()
        shutil.rmtree(self.directory, ignore_errors=True)
        self._lock.close()


@dataclasses.dataclass
class ArrivalTarget:
    """Where a trainer's rollouts write as they arrive: ``files`` (the run
    directory, or a scratch spill); rollout workers write under
    ``worker_root``, each in a directory of its own, and the trainer adopts
    what they send."""

    files: Files
    durable: bool
    worker_root: Path | None = None
    _arrivals: Arrivals | None = None

    def writer(self):
        if self._arrivals is None:
            self._arrivals = Arrivals(self.files)
        return self._arrivals
