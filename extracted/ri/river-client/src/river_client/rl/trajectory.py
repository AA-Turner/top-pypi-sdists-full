"""Token-exact trajectories. Messages are an inspection/environment view only."""

from __future__ import annotations

import base64
import copy
import logging
import math
import threading
import uuid
import warnings
import weakref
from dataclasses import asdict, dataclass
from typing import Literal

import numpy as np

from river_client.images import ImageHandle
from river_client.renderers import ModelInputChunk
from river_client.types import (
    _MAX_ROUTING_CHUNKS,
    PolicySpan,
    PolicyVersion,
    Sample,
    _routing_handle_value,
    _tile_routing,
)


from .requirements import LossRequirements


_RECOVERING_UNSET = object()
_logger = logging.getLogger(__name__)
# ``Span.routing_start`` of a capture that cannot be placed in its run: the
# run's datum then carries no routing.
UNPLACED_ROUTING = -1


def _readonly_array(value, dtype):
    if (
        isinstance(value, np.ndarray)
        and value.dtype == dtype
        and value.flags.c_contiguous
        and not value.flags.writeable
    ):
        return value
    array = np.array(value, dtype=dtype, copy=True, order="C")
    array.flags.writeable = False
    return array


# Span arrays that move to disk: as a span arrives when a trainer spills
# arrays, or once a checkpoint commits them.
_SPAN_ARRAYS = (
    "logprobs",
    "sampler_topk_ids",
    "sampler_topk_logprobs",
    "sampling_log_masses",
)


class _Spilled:
    """A read-only array stored in a segment or arrival file, read on access.

    ``holder`` names the segment record and reads from it; ``offset`` is
    relative to that record, so the record can move by updating
    only the holder.
    """

    __slots__ = ("holder", "offset", "shape", "dtype", "cached")

    def __init__(self, holder, offset, shape, dtype, cached=None):
        self.holder, self.offset = holder, offset
        self.shape, self.dtype = tuple(shape), np.dtype(dtype)
        # The array itself, still in memory: written, so it has a reference,
        # but kept because the next turn resends it (current-run token ids).
        self.cached = cached

    def __len__(self):
        return self.shape[0]

    @property
    def nbytes(self):
        return math.prod(self.shape) * self.dtype.itemsize

    def read(self):
        cached = self.cached
        if cached is not None:
            return cached
        return self.holder.read([self])[0]

    def __array__(self, dtype=None, copy=None):
        array = self.read()
        return array if dtype is None else array.astype(dtype)

    def __deepcopy__(self, memo):
        # The stored bytes never change; copies share them.
        return self

    def __reduce__(self):
        return self.read().__reduce__()

    def __repr__(self):
        return f"_Spilled(shape={self.shape}, dtype={self.dtype.str})"


class _FrozenList(list):
    """A list that raises on mutation: part of a written message."""

    __slots__ = ()

    def _frozen(self, *args, **kwargs):
        raise TypeError("a written message is immutable; build a new message")

    append = extend = insert = pop = remove = clear = sort = reverse = _frozen
    __setitem__ = __delitem__ = __iadd__ = __imul__ = _frozen

    def __reduce__(self):
        return (_FrozenList, (list(self),))

    def __deepcopy__(self, memo):
        return _thawed(self)


class _FrozenDict(dict):
    """A dict that raises on mutation: part of a written message."""

    __slots__ = ()

    def _frozen(self, *args, **kwargs):
        raise TypeError("a written message is immutable; build a new message")

    __setitem__ = __delitem__ = update = pop = popitem = clear = _frozen
    setdefault = __ior__ = _frozen

    def __reduce__(self):
        return (_FrozenDict, (dict(self),))

    def __deepcopy__(self, memo):
        return _thawed(self)


class WrittenMessage(_FrozenDict):
    """A message a checkpoint holds: equal to the message, immutable, and
    holding the reference of its blob, so no save writes it again."""

    __slots__ = ("ref",)

    def __reduce__(self):
        # Pickled outside a worker channel: the message alone, which any
        # process reads.
        return (dict, (_thawed(dict(self)),))

    def _channel_reduce(self):
        """Through a worker channel (``workers._dumps``): its reference too."""
        return (_written_message, (dict(self), self.ref))


def _written_message(content, ref):
    return written_message(content, ref)


def _frozen(value):
    if isinstance(value, dict):
        return _FrozenDict({key: _frozen(item) for key, item in value.items()})
    if isinstance(value, list):
        return _FrozenList(_frozen(item) for item in value)
    return value


def _thawed(value):
    """A mutable deep copy of a (possibly frozen) message value."""
    if isinstance(value, dict):
        return {key: _thawed(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_thawed(item) for item in value]
    return copy.deepcopy(value)


def written_message(message, ref):
    """``message``, frozen, holding the reference of its written blob."""
    result = WrittenMessage({key: _frozen(item) for key, item in message.items()})
    result.ref = ref
    return result


def _materialized(value):
    return value.read() if isinstance(value, _Spilled) else value


def _spilled(value, shape, dtype):
    """Check a restored on-disk array's metadata against what a span needs."""
    if value.dtype != dtype or (
        len(value.shape) != 1 if shape is None else value.shape != shape
    ):
        raise ValueError("restored span array has the wrong shape or dtype")
    return value


def _spilled_or_array(value, shape, dtype):
    if isinstance(value, _Spilled):
        return _spilled(value, value.shape if shape is None else shape, dtype)
    array = _readonly_array(value, dtype)
    if shape is not None and array.shape != shape:
        raise ValueError("restored span array has the wrong shape or dtype")
    return array


def _read_spans(spans, *, topk):
    """Return private copies of ``spans`` with spilled arrays read.

    Each segment record is read once. Positions line up with ``spans``.
    Top-K candidates are read only if ``topk``.
    """
    names = _SPAN_ARRAYS if topk else ("logprobs", "sampling_log_masses")
    # A committing save may spill arrays concurrently: use one snapshot each.
    snapshots = [
        (dict(span.__dict__), [dict(c) for c in span._chunks]) for span in spans
    ]
    wanted = {}
    for values, chunks in snapshots:
        for value in (
            *(values[name] for name in names),
            *(c["tokens"] for c in chunks if c["type"] == "text"),
        ):
            if isinstance(value, _Spilled) and value.cached is None:
                wanted.setdefault(value.holder, []).append(value)
    arrays = {}
    for holder, values in wanted.items():
        arrays.update(zip(map(id, values), holder.read(values), strict=True))

    def resolved(value):
        if not isinstance(value, _Spilled):
            return value
        return (
            value.cached if value.cached is not None else arrays.get(id(value), value)
        )

    # Copies built from the snapshots, even of spans with nothing spilled yet:
    # a commit may replace a live span's arrays while the caller uses them.
    result = []
    for values, chunks in snapshots:
        for name in names:
            values[name] = resolved(values[name])
        values["_chunks"] = tuple(
            {**c, "tokens": resolved(c["tokens"])} if c["type"] == "text" else c
            for c in chunks
        )
        span = object.__new__(Span)
        span.__dict__.update(values)
        result.append(span)
    return result


def encode_state(value):
    """Encode image handles and bytes without copying numeric arrays."""
    if isinstance(value, ImageHandle):
        return {"__river_image_handle__": asdict(value)}
    if isinstance(value, bytes):
        return {"__river_bytes__": base64.b64encode(value).decode("ascii")}
    if isinstance(value, (list, tuple)):
        return [encode_state(item) for item in value]
    if isinstance(value, dict):
        return {key: encode_state(item) for key, item in value.items()}
    return value


def decode_state(value):
    if isinstance(value, dict):
        if set(value) == {"__river_image_handle__"}:
            return ImageHandle(**value["__river_image_handle__"])
        if set(value) == {"__river_bytes__"}:
            return base64.b64decode(value["__river_bytes__"], validate=True)
        return {key: decode_state(item) for key, item in value.items()}
    if isinstance(value, list):
        return [decode_state(item) for item in value]
    return value


def _span_from_state(cls, state):
    result = object.__new__(cls)
    result.__dict__.update(state)
    return result


@dataclass(frozen=True, init=False)
class Span:
    kind: Literal["prompt", "generated", "framing"]
    policy_step: int | None
    policy_version: PolicyVersion | None
    policy_spans: tuple[PolicySpan, ...]
    kv_cache_policy_version: PolicyVersion | None
    retained_kv: bool
    routing_handle: str | None
    routing_num_tokens: int | None
    run: int
    logprobs: np.ndarray | None
    sampler_topk_ids: np.ndarray | None
    sampler_topk_logprobs: np.ndarray | None
    sampling_log_masses: np.ndarray | None
    _chunks: tuple[dict, ...]
    # First position of this span's routing capture when it is a chunk (see
    # ``datum_routing``); ``UNPLACED_ROUTING`` when the capture cannot be
    # placed in its run. None for a capture of the whole sequence, which is
    # all that spans saved before routing chunks hold.
    routing_start: int | None = None

    def __reduce_ex__(self, protocol):
        # Pickled outside a worker channel: without its metadata reference,
        # which only a process with the run's store open resolves.
        state = {k: v for k, v in self.__dict__.items() if k != "_meta_ref"}
        return (_span_from_state, (type(self), state))

    def _channel_reduce(self):
        """Through a worker channel (``workers._dumps``): its reference too."""
        return (_span_from_state, (type(self), dict(self.__dict__)))

    def __deepcopy__(self, memo):
        # A copy shares the reference: the stored record is the same.
        result = object.__new__(type(self))
        memo[id(self)] = result
        result.__dict__.update(copy.deepcopy(self.__dict__, memo))
        return result

    def __init__(
        self,
        kind,
        chunks,
        *,
        logprobs=None,
        policy_step=None,
        run=0,
        policy_version=None,
        policy_spans=(),
        retained_kv=False,
        kv_cache_policy_version=None,
        routing_handle=None,
        routing_num_tokens=None,
        sampler_topk_ids=None,
        sampler_topk_logprobs=None,
        sampling_log_masses=None,
        routing_start=None,
    ):
        if isinstance(kv_cache_policy_version, dict):
            kv_cache_policy_version = PolicyVersion(**kv_cache_policy_version)
        if isinstance(policy_version, dict):
            policy_version = PolicyVersion(**policy_version)
        if kind not in {"prompt", "generated", "framing"} or run < 0:
            raise ValueError("invalid span kind or run")
        if routing_start is not None and (
            routing_handle is None
            or type(routing_start) is not int
            or routing_start < UNPLACED_ROUTING
        ):
            raise ValueError("a routing chunk needs a handle and a start position")
        policy_spans = tuple(
            PolicySpan(**span) if isinstance(span, dict) else span
            for span in policy_spans
        )
        stored = []
        for chunk in chunks:
            if chunk["type"] == "text" and isinstance(chunk["tokens"], _Spilled):
                # Restored from a checkpoint without reading it; values were
                # validated when the span was first built.
                stored.append(
                    {
                        "type": "text",
                        "tokens": _spilled(chunk["tokens"], None, np.int32),
                    }
                )
            elif chunk["type"] == "text":
                ids = np.asarray(chunk["tokens"])
                # min and max: no temporary arrays over a long chunk.
                if ids.ndim != 1 or (
                    ids.size
                    and (
                        ids.dtype.kind not in "iu"
                        or ids.min() < 0
                        or ids.max() > np.iinfo(np.int32).max
                    )
                ):
                    raise ValueError(
                        "token ids must be one-dimensional nonnegative int32 values"
                    )
                ids = _readonly_array(ids, np.int32)
                stored.append({"type": "text", "tokens": ids})
            elif chunk["type"] == "image":
                if kind == "generated" or int(chunk["expected_tokens"]) <= 0:
                    raise ValueError(
                        "images must be conditioning chunks with positive expected_tokens"
                    )
                image = chunk["data"]
                stored.append(
                    {
                        **chunk,
                        "data": image
                        if isinstance(image, ImageHandle)
                        else bytes(image),
                    }
                )
            else:
                raise ValueError(f"unknown chunk type: {chunk['type']}")
        n = sum(
            len(c["tokens"]) if c["type"] == "text" else c["expected_tokens"]
            for c in stored
        )
        if n == 0:
            raise ValueError("spans must contain at least one token")
        if policy_spans:
            ends = [0, *(span.end for span in policy_spans)]
            if ends[-1] != n or any(a >= b for a, b in zip(ends, ends[1:])):
                raise ValueError("policy spans must cover generated tokens in order")
            if kind != "generated" or policy_version != policy_spans[0].policy_version:
                raise ValueError(
                    "the summary policy must be the first generated-token policy"
                )
        lp = None
        if kind == "generated":
            if policy_step is None or policy_step < 0:
                raise ValueError("generated spans require a nonnegative policy_step")
            if isinstance(logprobs, _Spilled):
                lp = _spilled(logprobs, (n,), np.float32)
            else:
                lp = _readonly_array(logprobs, np.float32)
                if lp.shape != (n,) or not np.isfinite(lp).all():
                    raise ValueError("generated tokens require one finite logprob each")
        elif logprobs is not None or policy_step is not None:
            raise ValueError("only generated spans carry logprobs and policy_step")
        head_ids = head_lp = None
        if (sampler_topk_ids is None) != (sampler_topk_logprobs is None):
            raise ValueError("top-k IDs and logprobs must be supplied together")
        if isinstance(sampler_topk_ids, _Spilled) or isinstance(
            sampler_topk_logprobs, _Spilled
        ):
            if sampler_topk_ids is None or sampler_topk_logprobs is None:
                raise ValueError("top-k IDs and logprobs must be supplied together")
            source = (
                sampler_topk_ids
                if isinstance(sampler_topk_ids, _Spilled)
                else np.asarray(sampler_topk_ids)
            )
            if kind != "generated" or len(source.shape) != 2:
                raise ValueError(
                    "top-k arrays must have matching [generated tokens, K] shapes"
                )
            shape = (n, source.shape[1])
            head_ids = _spilled_or_array(sampler_topk_ids, shape, np.int32)
            head_lp = _spilled_or_array(sampler_topk_logprobs, shape, np.float32)
        elif sampler_topk_ids is not None:
            ids = np.asarray(sampler_topk_ids)
            head_lp = _readonly_array(sampler_topk_logprobs, np.float32)
            if (
                kind != "generated"
                or ids.ndim != 2
                or ids.shape[0] != n
                or ids.shape[1] < 1
                or head_lp.shape != ids.shape
            ):
                raise ValueError(
                    "top-k arrays must have matching [generated tokens, K] shapes"
                )
            # Never narrow caller-supplied ID arrays; wire/checkpoint arrays are
            # int32. Lists (such as JSON-restored state) carry no dtype, so they
            # convert when every value fits.
            limits = np.iinfo(np.int32)
            if ids.dtype.kind not in "iu" or not (
                np.can_cast(ids.dtype, np.int32, casting="safe")
                or (
                    not isinstance(sampler_topk_ids, np.ndarray)
                    and limits.min <= ids.min()
                    and ids.max() <= limits.max
                )
            ):
                raise ValueError("top-k ID dtype must convert losslessly to int32")
            head_ids = _readonly_array(ids, np.int32)
        masses = None
        if sampling_log_masses is not None:
            masses = _spilled_or_array(sampling_log_masses, None, np.float32)
            if kind != "generated" or masses.shape != (n,):
                raise ValueError("generated tokens require one sampling log mass each")
        for name, value in (
            ("kind", kind),
            ("_chunks", tuple(stored)),
            ("logprobs", lp),
            ("sampler_topk_ids", head_ids),
            ("sampler_topk_logprobs", head_lp),
            ("sampling_log_masses", masses),
            ("policy_step", policy_step),
            ("policy_version", policy_version),
            ("policy_spans", policy_spans),
            ("kv_cache_policy_version", kv_cache_policy_version),
            ("retained_kv", retained_kv),
            ("routing_handle", routing_handle),
            ("routing_num_tokens", routing_num_tokens),
            ("routing_start", routing_start),
            ("run", run),
        ):
            # Bypass the frozen dataclass and the read-on-access properties.
            self.__dict__[name] = value

    @property
    def chunks(self) -> list[ModelInputChunk]:
        return [
            {**c, "tokens": _materialized(c["tokens"]).tolist()}
            if c["type"] == "text"
            else dict(c)
            for c in self._chunks
        ]

    def _chunk_arrays(self):
        return [
            {**c, "tokens": _materialized(c["tokens"])}
            if c["type"] == "text"
            else dict(c)
            for c in self._chunks
        ]

    def _with_policy_step(self, policy_step):
        """Return this span stamped with ``policy_step``, sharing its arrays."""
        if policy_step < 0:
            raise ValueError("generated spans require a nonnegative policy_step")
        span = object.__new__(Span)
        span.__dict__.update(self.__dict__, policy_step=policy_step)
        # The record written on arrival holds the old step: saves copy it.
        span.__dict__.pop("_arrival", None)
        # New metadata: a save writes it; the arrays keep their references.
        span.__dict__.pop("_meta_ref", None)
        return span

    def __len__(self):
        return sum(
            len(c["tokens"]) if c["type"] == "text" else c["expected_tokens"]
            for c in self._chunks
        )

    def state_dict(self):
        return self._state(read=True)

    def _state(self, *, read):
        """Return span state; without ``read``, spilled arrays stay references."""
        values = self.__dict__
        array = _materialized if read else (lambda value: value)
        return encode_state(
            {
                **(
                    {
                        "sampler_topk_ids": array(values["sampler_topk_ids"]),
                        "sampler_topk_logprobs": array(values["sampler_topk_logprobs"]),
                    }
                    if values["sampler_topk_ids"] is not None
                    else {}
                ),
                **(
                    {"sampling_log_masses": array(values["sampling_log_masses"])}
                    if values["sampling_log_masses"] is not None
                    else {}
                ),
                "kind": self.kind,
                # Token and logprob arrays are immutable; share them uncopied.
                "chunks": [
                    {**c, "tokens": array(c["tokens"])}
                    if c["type"] == "text"
                    else dict(c)
                    for c in self._chunks
                ],
                "logprobs": array(values["logprobs"]),
                "policy_step": self.policy_step,
                "retained_kv": self.retained_kv,
                "routing_handle": self.routing_handle,
                "routing_num_tokens": self.routing_num_tokens,
                # Only chunks carry the key: a whole-sequence capture is saved
                # as before routing chunks, so the releases before them read it.
                **(
                    {"routing_start": self.routing_start}
                    if self.routing_start is not None
                    else {}
                ),
                "kv_cache_policy_version": None
                if self.kv_cache_policy_version is None
                else asdict(self.kv_cache_policy_version),
                "policy_spans": [asdict(span) for span in self.policy_spans],
                "policy_version": None
                if self.policy_version is None
                else asdict(self.policy_version),
                "run": self.run,
            }
        )


def _span_array(name):
    def get(span):
        return _materialized(span.__dict__[name])

    return property(get, doc=f"The span's {name} array, read from disk if spilled.")


# A checkpoint replaces committed arrays with ``_Spilled`` references to save
# memory; these properties keep reading them as ordinary arrays.
for _name in _SPAN_ARRAYS:
    setattr(Span, _name, _span_array(_name))
del _name


# A restored trajectory whose spans and messages are still on disk: a saved
# state carries a loader under this key (see ``checkpoint._Loader``),
# and ``_LAZY`` maps the trajectory to it until first access loads them.
_MISSING = object()
_LAZY_KEY = "__river_lazy__"
# Beside ``_LAZY_KEY`` in a journaled trajectory's state: the image handles
# its spans name. A resume remaps them to its own session's uploads with the
# rest of the state; the spans, which load later, then use the remapped ones.
_IMAGE_HANDLES_KEY = "__river_span_image_handles__"
_LAZY = weakref.WeakKeyDictionary()
# Each loaded trajectory's span and message lists as loaded, with their
# lengths: a rollout worker's first snapshot sends what was added since.
_LOADED = weakref.WeakKeyDictionary()
_LAZY_LOCK = threading.Lock()


def _lazy_trajectory(cls, fields, loader):
    """Unpickle a trajectory not yet loaded (``Trajectory.__reduce_ex__``)."""
    result = object.__new__(cls)
    result.__dict__.update(fields)
    with _LAZY_LOCK:
        _LAZY[result] = loader
    return result


def unloaded(trajectory):
    """The loader of a restored trajectory not yet loaded, or None."""
    if "_spans" in trajectory.__dict__:
        return None
    with _LAZY_LOCK:
        return _LAZY.get(trajectory)


def ensure_loaded(trajectory):
    """Load a restored trajectory's spans and messages; call off the event loop."""
    if unloaded(trajectory) is not None:
        trajectory._load()


# Threads ``load_all`` reads a group's records on: each load waits on many
# small reads, which a shared file system answers slowly one at a time.
_LOAD_THREADS = 16


def load_all(trajectories):
    """Load restored trajectories in parallel; call off the event loop."""
    waiting = [t for t in trajectories if unloaded(t) is not None]
    if len(waiting) <= 1:
        for trajectory in waiting:
            trajectory._load()
        return
    loaders = [unloaded(t) for t in waiting]
    if all(getattr(loader, "load_many", None) for loader in loaders):
        # Read every rollout's records in one batch, then install each.
        for trajectory, loaded in zip(
            waiting, type(loaders[0]).load_many(loaders), strict=True
        ):
            trajectory._load(loaded)
        return
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(min(_LOAD_THREADS, len(waiting))) as pool:
        for _ in pool.map(Trajectory._load, waiting):
            pass


def load_spans(trajectories):
    """Load restored trajectories' spans in parallel, their messages left on
    disk as references (``ReleasedMessage``, read when used): for edits of
    span metadata such as a restamp, which need no message content. Call off
    the event loop."""
    waiting = [t for t in trajectories if unloaded(t) is not None]
    if len(waiting) <= 1:
        for trajectory in waiting:
            trajectory._load(released=True)
        return
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(min(_LOAD_THREADS, len(waiting))) as pool:
        for _ in pool.map(lambda t: t._load(released=True), waiting):
            pass


def extend_unloaded(trajectory, span_start, spans, message_start, messages):
    """Append to a restored trajectory not yet loaded, without loading it.

    ``span_start`` and ``message_start`` are where ``spans`` and ``messages``
    start in the whole trajectory, as a rollout worker's snapshot sends them;
    what overlaps what this trajectory already holds is skipped. A
    ``message_start`` of None replaces the messages with ``messages``. The first
    extension starts after the restored records, which is where the worker,
    having loaded the same records, starts. Returns False, changing nothing,
    when the trajectory is loaded or the additions do not continue it.
    """
    loader = unloaded(trajectory)
    if loader is None or span_start is None:
        return False
    with loader.guard:
        if "_spans" in trajectory.__dict__:
            return False
        tail = loader.tail
        if tail is None:
            # The records end where the worker's loaded copy does; their
            # span count checks the first addition.
            base = loader.summary["spans"]
            if span_start > base:
                return False
            tail = [base, [], 0 if message_start is None else message_start, []]
        span_end = tail[0] + len(tail[1])
        if span_start > span_end:
            return False
        if message_start is None:
            # The messages were replaced (a rewrite): the records' are not kept.
            tail[2], tail[3] = 0, list(messages)
        else:
            message_end = tail[2] + len(tail[3])
            if message_start > message_end:
                return False
            tail[3].extend(messages[message_end - message_start :])
        tail[1].extend(spans[span_end - span_start :])
        loader.tail = tail
    return True


def replace_unloaded(trajectory, spans, messages):
    """Give a restored trajectory not yet loaded new spans and messages,
    without loading the old. Returns False when it is loaded."""
    loader = unloaded(trajectory)
    if loader is None:
        return False
    with loader.guard:
        if "_spans" in trajectory.__dict__:
            return False
        trajectory.__dict__["messages"] = list(messages)
        trajectory.__dict__["_spans"] = list(spans)
        with _LAZY_LOCK:
            _LAZY.pop(trajectory, None)
    return True


def take_unloaded(trajectory, other):
    """Make ``trajectory`` the unloaded ``other`` (the same rollout, sent by
    another process): its fields, and its loader for spans and messages,
    which load on first use. Returns False, changing nothing, when ``other``
    is loaded."""
    loader = unloaded(other)
    if loader is None:
        return False
    fields = {
        key: value
        for key, value in dict(vars(other)).items()
        if key not in ("_spans", "messages")
    }
    unload(trajectory, loader, fields)
    return True


def read_unloaded(loader):
    """Read an unloaded trajectory's spans and messages without installing them
    on the trajectory (leaving it unloaded)."""
    while True:
        materialize = getattr(loader, "materialize", None)
        if materialize is not None:
            materialize()
        with loader.guard:
            holders = loader.holders
        state = loader.load(holders)
        spans = [s if isinstance(s, Span) else Span(**s) for s in state["spans"]]
        messages = state["messages"]
        with loader.guard:
            if loader.holders is not holders:
                continue
            if loader.tail is not None:
                span_start, tail_spans, message_start, tail_messages = loader.tail
                if span_start > len(spans) or message_start > len(messages):
                    raise RuntimeError("a restored rollout's additions skip content")
                spans = [*spans[:span_start], *tail_spans]
                messages = [*messages[:message_start], *tail_messages]
            return spans, messages


def unload(trajectory, loader, fields=None):
    """Drop a loaded trajectory's spans and messages, which ``loader``'s
    records hold: they load again on first use, as a restored trajectory's
    do (see ``checkpoint.StateStore.unload``)."""
    # Under the guard a load installs under, so a reader that loads it
    # meanwhile finds both or neither.
    with loader.guard:
        with _LAZY_LOCK:
            _LOADED.pop(trajectory, None)
            _LAZY[trajectory] = loader
        trajectory.__dict__.pop("_spans", None)
        trajectory.__dict__.pop("messages", None)
        if fields is not None:
            trajectory.__dict__.update(fields)


# Whether the chunk limit of a datum was already logged (``datum_routing``).
_warned_chunk_limit = False


def _captures(spans):
    """``(handle, num_tokens, start)`` of each generated span, in order."""
    return [
        (span.routing_handle, span.routing_num_tokens, span.routing_start)
        for span in spans
        if span.kind == "generated"
    ]


def datum_routing(captures, rows):
    """The routing a datum sends for its run.

    ``captures`` is ``(handle, num_tokens, start)`` of each of the datum's
    generated spans in order, with a None handle where none was captured;
    ``rows`` is the datum's token count minus one. Returns ``(value,
    dropped)``: the ``expert_routing_handle`` value, or None for a datum
    without routing, and whether a capture could not be placed, in which
    case the datum trains without routing like a restored one.

    A run sampled in chunks sends the ordered list of its chunks when they
    cover ``[0, rows)``. A run whose last capture covers the whole sequence
    sends that handle alone, as does a run that ends on a skipped capture,
    which the server trains with its own routing. A run with more chunks
    than the server admits for one datum sends none.
    """
    if not captures or captures[-1][0] is None:
        if any(handle is not None for handle, _, _ in captures):
            raise ValueError("routing disappeared before the final sampled segment")
        return None, False
    tiled = _tile_routing([c for c in captures if c[0] is not None])
    if tiled is None:
        return None, True
    handles, end = tiled
    if handles and end == rows:
        if len(handles) > _MAX_ROUTING_CHUNKS:
            global _warned_chunk_limit
            if not _warned_chunk_limit:
                _warned_chunk_limit = True
                _logger.warning(
                    "A run sampled in %d routing chunks exceeds the %d a datum "
                    "may list; such datums train without routing replay.",
                    len(handles),
                    _MAX_ROUTING_CHUNKS,
                )
            return None, True
        return _routing_handle_value(handles), False
    handle, num_tokens, start = captures[-1]
    if start is not None or num_tokens != rows:
        raise ValueError("routing handle does not align with the training datum")
    return handle.encode("utf-8"), False


def layout_summary(spans):
    """What training decides on, from ``spans`` without their arrays: per
    run with generated tokens (``Trajectory._runs``), its datum's spans as
    ``[length]`` or, generated, ``[length, policy_step, policy version step,
    lineage index]``, its last span's index and whether its datum sends
    routing (None when a capture could not be placed: ``datum_routing``).
    Saved in a trajectory's head (``summary["layout"]``) so a trainer can
    batch it before loading it (``Trajectory._layout``)."""
    runs, lineages, result = {}, [], []
    for index, span in enumerate(spans):
        runs.setdefault(span.run, []).append(index)
    for run in sorted(runs):
        indices = runs[run]
        generated = [
            i for i, index in enumerate(indices) if spans[index].kind == "generated"
        ]
        if not generated:
            continue
        indices = indices[: generated[-1] + 1]
        entries = []
        for index in indices:
            span = spans[index]
            if span.kind != "generated":
                entries.append([len(span)])
                continue
            version = span.policy_version
            if version is None:
                entries.append([len(span), span.policy_step, None, None])
                continue
            if version.lineage_id not in lineages:
                lineages.append(version.lineage_id)
            entries.append(
                [
                    len(span),
                    span.policy_step,
                    version.step,
                    lineages.index(version.lineage_id),
                ]
            )
        last = indices[-1]
        try:
            value, dropped = datum_routing(
                _captures(spans[index] for index in indices),
                sum(entry[0] for entry in entries) - 1,
            )
            routed = None if dropped else value is not None
        except ValueError:
            # Building the datum raises it.
            routed = spans[last].routing_handle is not None
        result.append([run, last, routed, entries])
    run = spans[-1].run if spans else 0
    return {
        "runs": result,
        "lineages": lineages,
        "run": run,
        "generated_tokens": sum(len(s) for s in spans if s.kind == "generated"),
        "context_tokens": sum(len(s) for s in spans if s.run == run),
    }


def summary_layout(trajectory):
    """A trajectory's saved layout (``layout_summary``) while it is not
    loaded and nothing was added since its records, else None."""
    loader = unloaded(trajectory)
    if loader is None:
        return None
    with loader.guard:
        if loader.tail is not None or "_spans" in trajectory.__dict__:
            return None
        return loader.summary.get("layout")


def has_generated(trajectory):
    """Whether any span was sampled, without loading a restored trajectory."""
    loader = unloaded(trajectory)
    if loader is None:
        return any(span.kind == "generated" for span in trajectory._spans)
    return loader.summary["generated"]


def recover_routing_from_load(trajectory):
    """Spans restored with ``trajectory`` may have expired routing captures:
    training replaces them through its recovery fallback (see
    ``_routing_recovery_start``), without loading it."""
    loader = unloaded(trajectory)
    if loader is not None:
        # Under the guard a load installs under: a load meanwhile has
        # installed the spans counted below, or reads them after.
        with loader.guard:
            if "_spans" not in trajectory.__dict__:
                tail = loader.tail
                count = (
                    tail[0] + len(tail[1])
                    if tail is not None
                    else loader.summary["spans"]
                )
                trajectory.__dict__["_routing_recovery_start"] = max(
                    trajectory.__dict__.get("_routing_recovery_start", 0), count
                )
                return
    trajectory._routing_recovery_start = max(
        trajectory._routing_recovery_start, len(trajectory._spans)
    )


def _check_runs(spans):
    if not spans or spans[0].kind != "prompt" or spans[0].run != 0:
        raise ValueError("trajectory state must start with a prompt in run zero")
    previous = 0
    for s in spans[1:]:
        if s.run not in (previous, previous + 1) or (s.run != previous) != (
            s.kind == "prompt"
        ):
            raise ValueError("invalid trajectory run boundary")
        previous = s.run


class Trajectory:
    """A rollout's conversation, exact model inputs, and generated spans.

    The ``messages`` and ``final_text`` views support tools, rewards, and
    inspection. Training uses the recorded token spans, preserving the exact
    inputs and outputs sampled by the model. ``rewrite`` starts a new
    conditioning run when the conversation must be compacted.

    ``loss_mask_end`` limits which generated tokens train. When an environment
    sets it, generated tokens at or past that offset (counted over every
    generated span in order, across runs) stay in the training input as
    context but get zero advantage. An environment that cuts a turn short, for
    example at the start of a degenerate repetition loop, sets it where the cut
    falls, so the reward trains the tokens that led there and not the tail that
    still has to be fed back for expert-routing replay.

    ``active_turn_max_tokens`` is engine state: the cap from the
    ``TurnResult`` whose continuation the engine accepted, kept until that
    turn ends so it survives a checkpoint taken mid-turn.
    """

    def __init__(self, chunks: list[ModelInputChunk], *, messages=None, id=None):
        self.id = id or uuid.uuid4().hex
        self._kv_cache_group = self.id
        self._kv_cache_start = 0
        self._routing_recovery_start = 0
        self._spans = [Span("prompt", chunks)]
        self.messages = copy.deepcopy(messages or [])
        self.final_text = ""
        self.last_stop_reason = ""
        self.reward: float | None = None
        self.failure: dict[str, str] | None = None
        self.truncated: str | None = None
        self.done = False
        self.turns = 0
        self.metrics: dict[str, float] = {}
        # Engine continuation state is stored with the trajectory, including
        # unfinished assistant segments, so recovery does not repeat a turn.
        self.pending_tokens: list[int] = []
        self.phase = "sample"
        self.elapsed = 0.0
        self.wrap_up = False
        self.sample_index = 0
        self.loss_mask_end: int | None = None
        self.active_turn_max_tokens: int | None = None

    @property
    def dropped(self) -> bool:
        """Whether error handling ended this rollout without a reward.

        Dropped trajectories are terminal (``done``) but never train. ``failure``
        records the operation, exception type, and message for diagnostics.
        The persisted terminal phase prevents resume from replaying them.
        """
        return self.phase == "dropped"

    @property
    def spans(self) -> tuple[Span, ...]:
        return tuple(self._spans)

    @property
    def run(self) -> int:
        saved = summary_layout(self)
        if saved is not None:
            return saved["run"]
        return self._spans[-1].run

    @property
    def generated_tokens(self) -> int:
        saved = summary_layout(self)
        if saved is not None:
            return saved["generated_tokens"]
        return sum(len(s) for s in self._spans if s.kind == "generated")

    @property
    def context_tokens(self) -> int:
        saved = summary_layout(self)
        if saved is not None:
            return saved["context_tokens"]
        return sum(len(s) for s in self._spans if s.run == self.run)

    def model_input(self) -> list[ModelInputChunk]:
        return [c for s in self._spans if s.run == self.run for c in s.chunks]

    def prompt_ids(self) -> list[int]:
        chunks = self.model_input()
        if any(c["type"] != "text" for c in chunks):
            raise ValueError(
                "image trajectories must use model_input(), not prompt_ids()"
            )
        return [t for c in chunks for t in c["tokens"]]

    def routing_start(self) -> int | Literal["generated"]:
        """The ``routing_start`` for this trajectory's next sample when its
        routing is stored in chunks: the position its current run's captures
        cover up to, which is 0 for a new run.

        Every value is one the server returned for an earlier sample, never
        a position counted from this trajectory's own tokens. Once a capture
        of the run could not be placed, the result is ``"generated"``: the
        run's datum carries no routing, so later requests store only their
        own rows.
        """
        tiled = _tile_routing(
            [
                capture
                for capture in _captures(s for s in self._spans if s.run == self.run)
                if capture[0] is not None
            ]
        )
        return "generated" if tiled is None else tiled[1]

    def _placed_routing(self, sample, sent):
        """Where ``sample``'s routing capture goes in the current run: the
        ``Span.routing_start`` to record for it.

        ``sent`` is the ``routing_start`` its request carried. Positions come
        from the reply. This trajectory's own token count only checks them.
        """
        routing = sample.expert_routing
        rows = self.context_tokens + len(sample.tokens) - 1
        if sent is None and routing.chunk_start is None:
            if routing.num_tokens != rows:
                raise ValueError(
                    "routing handle must cover the complete sampled prefix (n-1 tokens)"
                )
            return None
        covered = self.routing_start()
        if covered == "generated":
            return UNPLACED_ROUTING
        # The sampler's own count of the sequence, images expanded.
        stored_end = (sample.prompt_tokens or self.context_tokens) + (
            len(sample.tokens) - 1
        )
        start = None if routing.chunk_start is None else int(routing.chunk_start)
        problem = None
        if start is None:
            if routing.num_tokens == stored_end:
                # A whole-sequence capture, or a skipped one: a sampler
                # that predates chunks answers with either.
                if stored_end != rows:
                    raise ValueError(
                        "routing handle must cover the complete sampled prefix (n-1 tokens)"
                    )
                return None
            if (
                type(sent) is int
                and sent > 0
                and routing.num_tokens == stored_end - sent
            ):
                # The chunk that was asked for, from an API replica that
                # predates the field that reports its start.
                start = sent
            else:
                problem = (
                    f"{routing.num_tokens} rows without a start, for a sequence "
                    f"of {stored_end} rows and routing_start={sent!r}"
                )
        elif type(sent) is int and start != sent:
            problem = f"a chunk at {start} for routing_start={sent}"
        if problem is None and start + routing.num_tokens != stored_end:
            problem = (
                f"a chunk of {routing.num_tokens} rows at {start} that does not "
                f"end at the sequence's {stored_end} rows"
            )
        if problem is None and start != covered:
            problem = f"a chunk at {start} after captures that end at {covered}"
        if problem is not None:
            _logger.warning(
                "Trajectory %s: the sampler returned %s; run %d trains without "
                "routing replay.",
                self.id,
                problem,
                self.run,
            )
            return UNPLACED_ROUTING
        if stored_end != rows:
            raise ValueError(
                "routing chunk must end at the complete sampled prefix (n-1 tokens)"
            )
        return start

    def append_span(
        self,
        sample: Sample,
        *,
        policy_step: int | None = None,
        routing_start: int | Literal["generated"] | None = None,
    ):
        """Append a sampled segment.

        ``routing_start`` is the value the sample's request sent, when its
        routing is stored in chunks (see ``Trajectory.routing_start``).
        """
        if self.done:
            raise ValueError("cannot append to a completed trajectory")
        if not sample.token_data_is_exact:
            raise ValueError(
                "RL requires native token ids and complete sampled logprobs; legacy reconstruction is unsafe"
            )
        routing = sample.expert_routing
        previous = next(
            (s for s in reversed(self._spans) if s.kind == "generated"), None
        )
        if previous is not None and (previous.routing_handle is not None) != (
            routing is not None
        ):
            raise ValueError(
                "routing capture must be consistent throughout a trajectory"
            )
        if routing is not None and not routing.handle:
            raise ValueError(
                "routing handle must cover the complete sampled prefix (n-1 tokens)"
            )
        placed = (
            None if routing is None else self._placed_routing(sample, routing_start)
        )
        self._spans.append(
            Span(
                "generated",
                [{"type": "text", "tokens": sample.tokens}],
                logprobs=sample.logprobs,
                sampler_topk_ids=(
                    sample.top_logprobs.token_ids
                    if sample.top_logprobs is not None
                    else None
                ),
                sampler_topk_logprobs=(
                    sample.top_logprobs.logprobs
                    if sample.top_logprobs is not None
                    else None
                ),
                sampling_log_masses=sample.sampling_log_masses,
                policy_step=sample.model_step if policy_step is None else policy_step,
                run=self.run,
                policy_version=sample.policy_version,
                policy_spans=sample.policy_spans,
                retained_kv=sample.retained_kv,
                kv_cache_policy_version=sample.kv_cache_policy_version,
                routing_handle=routing.handle if routing else None,
                routing_num_tokens=routing.num_tokens if routing else None,
                routing_start=placed,
            )
        )

    def append_framing(self, chunks: list[ModelInputChunk]):
        self._spans.append(Span("framing", chunks, run=self.run))

    def rewrite(self, messages, *, chunks: list[ModelInputChunk]):
        """Replace conversation context while retaining earlier training spans.

        Supply freshly rendered chunks for the replacement messages. The next
        model turn must prefill this new context; earlier samples are unchanged.
        """
        self._spans.append(Span("prompt", chunks, run=self.run + 1))
        self.messages = copy.deepcopy(messages)
        self.metrics["compactions"] = self.metrics.get("compactions", 0) + 1
        self.metrics["cache_miss_tokens"] = (
            self.metrics.get("cache_miss_tokens", 0) + self.context_tokens
        )

    def to_data(
        self,
        advantage: float,
        *,
        current_step: int | None = None,
        max_staleness: int | None = None,
        requirements: LossRequirements | None = None,
    ) -> list[dict]:
        """Return one training datum per conditioning run.

        Token ids, attention masks, behavior logprobs, advantages, and
        sampling log masses are NumPy arrays. Text chunks in ``model_input``
        share the trajectory's read-only token arrays.
        """
        return self._data(
            advantage,
            current_step=current_step,
            max_staleness=max_staleness,
            requirements=requirements,
        )[0]

    def _datum_source(self):
        """A copy of the fields training datums are built from.

        It shares the span list and its read-only arrays, and omits messages
        and other rollout state, so a batch can keep it cheaply until it is
        encoded. Each batch item names its run, and spans are only appended
        to a trajectory or replaced as a list (``_apply_policy_provenance``),
        never edited in place, so the datums it builds stay the same.
        """
        if summary_layout(self) is not None:
            # Not loaded: it loads where its datums are built, in a helper
            # process or on a building thread, never here.
            return self
        source = object.__new__(Trajectory)
        source.__dict__.update(
            phase=self.phase,
            # A save releases a finished source's token ids (journal).
            done=self.done,
            loss_mask_end=self.loss_mask_end,
            _spans=self._spans,
            _routing_recovery_start=self._routing_recovery_start,
        )
        return source

    def _check_data(self, advantage, current_step, max_staleness):
        if self.dropped:
            raise ValueError("dropped trajectories cannot enter training")
        if not math.isfinite(advantage):
            raise ValueError("advantage must be finite")
        if max_staleness is not None and (max_staleness < 0 or current_step is None):
            raise ValueError(
                "staleness masking needs current_step and a nonnegative limit"
            )
        mask_end = self.loss_mask_end
        if mask_end is not None and (
            type(mask_end) is not int or mask_end < 0  # bool is not an offset
        ):
            raise ValueError("loss_mask_end must be a nonnegative token offset")

    def _runs(self):
        """Each run with generated tokens: its trained spans' indices, in order.

        A run's datum ends at its last generated span.
        """
        runs = {}
        for index, span in enumerate(self._spans):
            runs.setdefault(span.run, []).append(index)
        result = []
        for run in sorted(runs):
            indices = runs[run]
            generated = [
                i
                for i, index in enumerate(indices)
                if self._spans[index].kind == "generated"
            ]
            if generated:
                result.append((run, indices[: generated[-1] + 1]))
        return result

    def _layout(self, *, current_step=None, max_staleness=None):
        """Describe each datum ``_data`` returns without reading any arrays.

        Returns ``(run, length, trained, routing_handle, recovered)`` per
        datum: its input length, how many positions get the advantage (the
        loss mask's sum), whether it sends routing, and whether it may train
        without (it is restored from a checkpoint, or a capture could not be
        placed).
        """
        self._check_data(0.0, current_step, max_staleness)
        mask_end, generated_before, layout = self.loss_mask_end, 0, []
        for run, last, routed, entries in self._layout_entries():
            length = trained = 0
            for entry in entries:
                if len(entry) > 1:
                    if length == 0:
                        raise ValueError("generated tokens need a conditioning prefix")
                    age = 0 if current_step is None else current_step - entry[1]
                    if age < 0:
                        raise ValueError(
                            "trajectory contains a policy step newer than the trainer"
                        )
                    if max_staleness is None or age <= max_staleness:
                        keep = entry[0]
                        if mask_end is not None:
                            keep = max(0, min(keep, mask_end - generated_before))
                        trained += keep
                    generated_before += entry[0]
                length += entry[0]
            layout.append(
                (
                    run,
                    length,
                    trained,
                    bool(routed),
                    last < self._routing_recovery_start or routed is None,
                )
            )
        return layout

    def _layout_entries(self):
        """``layout_summary``'s runs: from the saved summary while this
        trajectory is not loaded, else from its spans."""
        saved = summary_layout(self)
        return (saved or layout_summary(self._spans))["runs"]

    def _generated_steps(self):
        """(length, policy_step) of each generated span, without loading."""
        return [
            (entry[0], entry[1])
            for _, _, _, entries in self._layout_entries()
            for entry in entries
            if len(entry) > 1
        ]

    def _data(
        self,
        advantage,
        *,
        current_step=None,
        max_staleness=None,
        requirements=None,
        masks=False,
        runs=None,
    ):
        """Return ``to_data`` datums and, optionally, each datum's loss mask.

        The mask is 1.0 at every position that ``to_data`` would assign an
        advantage to, independent of the advantage's value. ``runs`` limits
        the datums to those runs; only their spans' arrays are read.
        """
        self._check_data(advantage, current_step, max_staleness)
        mask_end = self.loss_mask_end
        data, loss_masks = [], []
        selected = [
            (run, indices)
            for run, indices in self._runs()
            if runs is None or run in runs
        ]
        # Read spilled arrays once per segment record rather than per span.
        wanted = [index for _, indices in selected for index in indices]
        read = dict(
            zip(
                wanted,
                _read_spans(
                    [self._spans[index] for index in wanted],
                    topk=requirements is not None
                    and requirements.top_logprobs is not None,
                ),
                strict=True,
            )
        )
        for run, indices in selected:
            # Generated tokens in earlier spans, across runs.
            generated_before = sum(
                len(span)
                for span in self._spans
                if span.kind == "generated" and span.run < run
            )
            recovered = indices[-1] < self._routing_recovery_start
            spans = [read[index] for index in indices]
            n = sum(map(len, spans))
            with_masses = {
                s.sampling_log_masses is not None
                for s in spans
                if s.kind == "generated"
            }
            if len(with_masses) > 1:
                raise ValueError(
                    "sampling log masses must cover every generated span or none"
                )
            masses = np.zeros(n, dtype=np.float32) if True in with_masses else None
            old = np.zeros(n, dtype=np.float32)
            adv = np.zeros(n, dtype=np.float32)
            mask = np.zeros(n, dtype=np.float32) if masks else None
            metadata = {}
            if requirements is not None:
                if requirements.policy_age:
                    if current_step is None:
                        raise ValueError("policy ages require current_step")
                    metadata["policy_age_steps"] = np.zeros(n, dtype=np.int64)
                width = requirements.top_logprobs
                if width is not None:
                    if any(
                        s.sampler_topk_ids is None
                        or s.sampler_topk_ids.shape[1] != width
                        for s in spans
                        if s.kind == "generated"
                    ):
                        raise ValueError(
                            "every generated span must carry the required top-K width"
                        )
                    id_dtype = np.result_type(
                        *(
                            s.sampler_topk_ids.dtype
                            for s in spans
                            if s.kind == "generated"
                        )
                    )
                    metadata["sampler_topk_ids"] = np.zeros((n, width), dtype=id_dtype)
                    metadata["sampler_topk_logprobs"] = np.zeros(
                        (n, width), dtype=np.float32
                    )
            offset = 0
            for span in spans:
                if span.kind == "generated":
                    if offset == 0:
                        raise ValueError("generated tokens need a conditioning prefix")
                    old[offset - 1 : offset + len(span) - 1] = span.logprobs
                    if masses is not None:
                        masses[offset - 1 : offset + len(span) - 1] = (
                            span.sampling_log_masses
                        )
                    age = 0 if current_step is None else current_step - span.policy_step
                    if age < 0:
                        raise ValueError(
                            "trajectory contains a policy step newer than the trainer"
                        )
                    positions = slice(offset - 1, offset + len(span) - 1)
                    if "policy_age_steps" in metadata:
                        metadata["policy_age_steps"][positions] = age
                        start = offset - 1
                        for policy_span in span.policy_spans:
                            policy = policy_span.policy_version
                            if policy.lineage_id != span.policy_version.lineage_id:
                                raise ValueError("policy spans must share a lineage")
                            token_age = age - (policy.step - span.policy_version.step)
                            if token_age < 0:
                                raise ValueError(
                                    "trajectory contains a policy step newer than the trainer"
                                )
                            end = offset - 1 + policy_span.end
                            metadata["policy_age_steps"][start:end] = token_age
                            start = end
                    if "sampler_topk_ids" in metadata:
                        metadata["sampler_topk_ids"][positions] = span.sampler_topk_ids
                        metadata["sampler_topk_logprobs"][positions] = (
                            span.sampler_topk_logprobs
                        )
                    if max_staleness is None or age <= max_staleness:
                        keep = len(span)
                        if mask_end is not None:
                            keep = max(0, min(keep, mask_end - generated_before))
                        adv[offset - 1 : offset - 1 + keep] = advantage
                        if mask is not None:
                            mask[offset - 1 : offset - 1 + keep] = 1.0
                    generated_before += len(span)
                offset += len(span)
            chunks = [dict(c) for s in spans for c in s._chunks]
            datum = {"old_logprobs": old, "advantages": adv}
            if masses is not None:
                datum["sampling_log_masses"] = masses
            if metadata:
                datum["sampling_metadata"] = metadata
            if any(c["type"] == "image" for c in chunks):
                datum["model_input"] = chunks
            else:
                # int64 matches the wire dtype the client gives integer lists.
                datum["input_ids"] = np.concatenate(
                    [c["tokens"] for c in chunks], dtype=np.int64
                )
                datum["attention_mask"] = np.ones(n, dtype=np.int64)
            routing, dropped = datum_routing(_captures(spans), n - 1)
            if recovered or dropped:
                datum["_rl_recovered_routing"] = True
            if routing is not None:
                datum["expert_routing_handle"] = routing
            data.append(datum)
            loss_masks.append(mask)
        return data, loss_masks

    def state_dict(self):
        """Return recoverable state for ``from_state_dict``.

        Token ids, logprobs, and sampler candidates are the span's read-only
        NumPy arrays, shared rather than copied, so the state is not plain
        JSON. Checkpoints store these arrays in a binary sidecar.
        """
        self._load()
        fields = {k: v for k, v in vars(self).items() if k != "_spans"}
        if not all(isinstance(m, dict) for m in self.messages):
            # The trainer's copy of a worker's rollout holds written messages
            # as references: read them back.
            from .blobs import resolved_messages

            fields["messages"] = resolved_messages(self.messages)
        return encode_state(
            {
                "version": 1,
                "spans": [s.state_dict() for s in self._spans],
                **fields,
            }
        )

    def __getattr__(self, name):
        # Only for attributes not in the instance: a restored trajectory's
        # spans and messages load on first access. Another thread may load
        # it between the failed lookup and this call; ``_load`` is then a
        # no-op and the attribute is there.
        if name in ("_spans", "messages"):
            self._load()
            value = self.__dict__.get(name, _MISSING)
            if value is not _MISSING:
                return value
        raise AttributeError(
            f"{type(self).__name__!r} object has no attribute {name!r}"
        )

    def __setattr__(self, name, value):
        # Replacing the spans or messages of a restored trajectory not yet
        # loaded reads the records first, so it never holds one without
        # the other.
        if (
            name in ("_spans", "messages")
            and name not in self.__dict__
            and unloaded(self) is not None
        ):
            self._load()
        object.__setattr__(self, name, value)

    def __reduce_ex__(self, protocol):
        # Pickled outside a worker channel: whole, so any process reads it.
        self._load()
        return super().__reduce_ex__(protocol)

    def _channel_reduce(self):
        """Through a worker channel (``workers._dumps``), one not yet loaded
        goes with its loader: the other process reads the records itself
        when it needs them."""
        loader = unloaded(self)
        if loader is None:
            return NotImplemented
        return (_lazy_trajectory, (type(self), dict(self.__dict__), loader))

    def __deepcopy__(self, memo):
        # A copy of one not yet loaded shares its loader.
        loader = unloaded(self)
        result = object.__new__(type(self))
        memo[id(self)] = result
        result.__dict__.update(copy.deepcopy(self.__dict__, memo))
        if loader is not None:
            with _LAZY_LOCK:
                _LAZY[result] = loader
        return result

    def _load(self, loaded=None, *, released=False):
        """Load the records; ``loaded`` is ``(holders, state)`` already read.
        ``released`` leaves the messages on disk as references."""
        loader = unloaded(self)
        if loader is None:
            return
        with loader.lock:
            while not self._install(loader, loaded, released):
                loaded = None

    def _install(self, loader, loaded=None, released=False):
        """Read the records and install them; False when a save added
        records meanwhile, which means reading again."""
        if "_spans" in self.__dict__:
            return True
        if loaded is None:
            materialize = getattr(loader, "materialize", None)
            if materialize is not None:
                materialize()
            with loader.guard:
                holders = loader.holders
            # Records decode as they are read (checkpoint._rebuild).
            state = (
                loader.load(holders, released=True)
                if released
                else loader.load(holders)
            )
        else:
            holders, state = loaded
        spans = [s if isinstance(s, Span) else Span(**s) for s in state["spans"]]
        messages = state["messages"]
        with loader.guard:
            if "_spans" in self.__dict__:
                # Replaced whole meanwhile (replace_unloaded).
                return True
            if loader.holders is not holders:
                return False
            if loader.tail is not None:
                # What snapshots added since the records were written.
                span_start, tail_spans, message_start, tail_messages = loader.tail
                if span_start > len(spans) or message_start > len(messages):
                    raise RuntimeError("a restored rollout's additions skip content")
                spans = [*spans[:span_start], *tail_spans]
                messages = [*messages[:message_start], *tail_messages]
            _check_runs(spans)
            with _LAZY_LOCK:
                # The loader too: while it lives, its store keeps the files
                # and images of what was loaded (``blobs.Files``).
                _LOADED[self] = (spans, len(spans), messages, len(messages), loader)
            self.__dict__["messages"] = messages
            self.__dict__["_spans"] = spans
        with _LAZY_LOCK:
            # An unload after this load (checkpoint.StateStore.unload) has
            # registered another loader, which stays.
            if _LAZY.get(self) is loader:
                del _LAZY[self]
        return True

    @classmethod
    def from_state_dict(cls, state, *, recovering=_RECOVERING_UNSET):
        if isinstance(state, dict) and _LAZY_KEY in state:
            fields = dict(state)
            loader = fields.pop(_LAZY_KEY)
            handles = fields.pop(_IMAGE_HANDLES_KEY, None)
            if handles:
                loader.remap_images(handles)
            if fields.pop("version") != 1:
                raise ValueError("unsupported trajectory state version")
            fields = copy.deepcopy(decode_state(fields))
            # Defaults for any field the saved state lacks, as below.
            result = cls([{"type": "text", "tokens": [0]}], id=fields.get("id"))
            del result.__dict__["_spans"], result.__dict__["messages"]
            result.__dict__.update(fields)
            with _LAZY_LOCK:
                _LAZY[result] = loader
            return result
        return cls._from_state_dict(state, recovering)

    @classmethod
    def _from_state_dict(cls, state, recovering):
        if recovering is not _RECOVERING_UNSET:
            warnings.warn(
                "Trajectory.from_state_dict(recovering=...) is deprecated and ignored; "
                "saved routing captures are reused whenever available.",
                DeprecationWarning,
                stacklevel=3,
            )
        state = decode_state(state)
        if state.pop("version") != 1:
            raise ValueError("unsupported trajectory state version")
        spans = [Span(**s) for s in state.pop("spans")]
        state = copy.deepcopy(state)
        _check_runs(spans)
        result = cls(list(spans[0]._chunks), id=state.get("id"))
        result.__dict__.update(state)
        result._spans = spans
        return result
