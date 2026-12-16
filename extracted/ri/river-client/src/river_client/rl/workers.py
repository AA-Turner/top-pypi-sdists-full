"""Rollout groups run by worker processes behind one trainer-side engine.

``RolloutEngine.spawn(factory, workers=N)`` starts N processes. Each builds
its own ``RolloutEngine`` with ``factory`` and runs whole groups: sampling,
result collection, tokenization, environment calls and grading. This
process keeps everything the trainer owns (admission, staleness, batching,
updates, checkpoints) and talks to the workers through
``ProcessRolloutEngine``, which offers the trainer the methods of a
``RolloutEngine``.

Protocol. One ordered channel per worker (``_Channel``) carries pickled
messages of plain values. The trainer sends ``start`` (the factory, its
arguments and settings), ``run``/``restore`` (start a group), ``policy`` (the
committed step), ``history``, ``accept``/``acknowledge`` (forwarded engine
calls), ``snapshot`` and ``stop``. A worker sends ``ready`` (with its protocol
and river-client version), ``slots`` (free trajectory slots), ``group`` (an
emitted result), ``image`` (bytes of an image it uploaded), ``error``,
``fatal``, ``progress`` and ``snapshot``. Workers are launched as local child
processes connected by a socket pair (``_launch_local``); nothing in a message
refers to this host, so a launcher for another host only needs a network
channel and its own process handle.
Order on one socket carries meaning: a step is broadcast before the groups
admitted under it, accept/acknowledge reach a worker before a later snapshot,
and every result a worker emitted reaches the trainer before its snapshot.

Scheduling. Groups wait here, ordered as the engine orders trajectory slots
(priority, then admission order), until a worker reports free slots, so the
oldest reservations start first across all workers. A group runs in one
worker; trajectory and sampling limits are divided among the workers.

Checkpoints. The trainer is the only writer of checkpoints. A snapshot asks
every worker for its engine state; each sends the spans and messages added to
a trajectory since its last snapshot, and this process appends them to its own
copy of the trajectory (a mirror). The trainer's checkpoint capture then
writes the mirrors in the engine's usual state format, so a checkpoint resumes
with any worker count, including the in-process engine.

Span arrays. When the trainer spills, each worker writes its spans' arrays to
its own directory as they arrive (under the run directory, or the spill
directory) and messages carry references to those records, never the arrays;
the receiver hard-links each file under a name of its own (``_Channel``).
Each rollout group's spans go to a file of their own. At each snapshot a
worker makes its files durable so far and lists how many bytes of each are,
which the trainer's save may then reference. When a checkpoint moves span arrays
out of memory, each worker also moves whatever arrays it still holds (prompt
and framing token ids, mostly) to files of its own (``_WorkerServer.spill``).

Crashes. A crashed worker is restarted. Its groups resume from their last
snapshot, or rerun from reset, and the trainer readmits groups that kept no
generated tokens at its committed policy, as on resume.
"""

from __future__ import annotations

import asyncio
import collections
import copy
import copyreg
import functools
import io
import logging
import math
import multiprocessing
import os
import pickle
import signal
import socket
import threading
import time
from dataclasses import dataclass, field, replace

from ._group_runner import _GroupRunnerEngine, _RunnerGroup
from .blobs import (
    File,
    keep_messages,
    meta_ref,
    plain_message,
    readable_messages,
    release_messages,
)
from .checkpoint import (
    Adopter,
    ScratchStore,
    _adopt_file,
    _capturing_group,
    reduce_file,
    reduce_spilled,
)
from .config import _budget_state, _integer
from .engine import (
    CompletedGroup,
    _engine,
    _PrioritySlots,
    _recovery_barrier_seconds,
    _state_uses_per_row_budget,
    group_from_state,
    group_state,
    spill_directory,
    trajectory_capture,
    trajectory_spill,
)
from river_client.images import ImageStore

from .trajectory import (
    _LOADED,
    Trajectory,
    _Spilled,
    encode_state,
    extend_unloaded,
    read_unloaded,
    recover_routing_from_load,
    replace_unloaded,
    take_unloaded,
    unload,
    unloaded,
)

LOG = logging.getLogger(__name__)

_PROGRESS_SECONDS = 1.0
# Running copies unloaded between event-loop turns after a save.
_UNLOAD_BATCH = 256
_SHUTDOWN_SECONDS = 300.0
_DELTA = "__river_worker_delta__"
# A restored trajectory that was sent to the trainer before it loaded.
_UNLOADED = object()
# Sampling counters that only grow; a crashed worker's totals are kept.
_CUMULATIVE = (
    "requests",
    "prompts",
    "submitted_requests",
    "submit_seconds",
    "generated_tokens",
    "prompt_tokens",
    "cached_prompt_tokens",
    "kv_refreshes",
    "queue_seconds",
    "request_seconds",
    "completion_rpcs",
    "polled_handles",
    "submit_attempts",
    "submit_attempt_timeouts",
    "submit_wait_seconds",
)
_GAUGES = (
    "inflight_requests",
    "inflight_prompts",
    "peak_inflight_prompts",
    "peak_batch_bytes_estimate",
    "ready_prompts",
)


@dataclass(frozen=True)
class WorkerInfo:
    """Which rollout worker an engine factory builds for.

    ``index`` counts from zero; ``count`` is the number of workers. An optional
    ``worker_id`` identifies a specific worker instance when supplied by a
    pluggable rollout engine. A factory called with ``worker=None`` describes
    the engine in the trainer's process and must not start environments or
    other work.
    """

    index: int
    count: int
    worker_id: str | None = None


class _ModelSampler:
    """A picklable recipe for a sampling-only handle on a River ``Model``.

    The handle opens its own client to the same endpoint, with the same
    transport options, and samples for the trainer's session and model. It
    neither sends heartbeats nor reports metrics: the trainer owns both.
    """

    def __init__(self, model):
        client = model._session._client
        self.client = {
            "api_key": client._api_key,
            "endpoint": client._endpoint,
            "port": client._port,
            "timeout": client._timeout,
            "use_ssl": client._use_ssl,
            "enable_retries": client._enable_retries,
            "compression": client._compression,
            "transport": client.transport,
        }
        self.session_id = model._session.session_id
        self.model = {
            "model_id": model._model_id,
            "training_run_id": model._training_run_id,
            "base_model": model._base_model,
            "full_weight": model._full_weight,
        }
        self.requested_base_model = model._requested_base_model
        # Factories build renderers from ``sampler.tokenizer``: the worker's
        # handle carries the trainer model's own tokenizer, or reloads it by
        # name when it does not pickle.
        self.tokenizer = model._tokenizer
        try:
            pickle.dumps(self.tokenizer)
        except Exception:
            name = getattr(self.tokenizer, "name_or_path", None)
            if not name:
                raise TypeError(
                    "the model's tokenizer can neither be pickled for worker "
                    "processes nor reloaded by name"
                ) from None
            self.tokenizer = str(name)

    def __call__(self):
        from river_client.client import Client, Model, Session
        from river_client.tokenizers import load_tokenizer

        client = Client(**self.client)
        session = Session(
            client, self.session_id, client._get_stub(), client._get_metadata()
        )
        tokenizer = self.tokenizer
        if isinstance(tokenizer, str):
            tokenizer = load_tokenizer(tokenizer, base_model=self.model["base_model"])
        model = Model(session, tokenizer=tokenizer, **self.model)
        model._requested_base_model = self.requested_base_model
        return model


def _set_policy_step(sampler, step):
    """Stamp later samples with the trainer's committed step."""
    from river_client.client import Model

    if isinstance(sampler, Model):
        sampler._step = step
    elif hasattr(sampler, "step"):
        sampler.step = step


# Messages are tuples of a kind and picklable values: rows, trajectories,
# completion policies, metrics and exceptions. Span arrays kept on disk travel
# as references to their files (see ``_Channel``), which assumes both ends
# share the filesystem; otherwise nothing refers to a file, process or other
# resource of one host. Both ends must run the same river-client (checked at
# ``ready``). Version 2 sends span arrays by reference and acknowledges
# messages; version 3 sent replaced span lists from their first change
# (``replace_from``, since withdrawn); version 4 reports arrival files by
# durable length (``arrivals["durable"]``) instead of a list of sealed files.
_PROTOCOL = 6


def _directory():
    """The directory a worker moves arrays out of memory to, as a string."""
    directory = spill_directory.get()
    return None if directory is None else str(directory)


def _dumps(message, lent):
    """Pickle ``message``, written arrays, span metadata and messages as
    references (storage version 8).

    Appends every ``File`` referenced to ``lent``: the sender keeps them, and
    so their files, until the receiver acknowledges the message.
    """
    buffer = io.BytesIO()
    pickler = _ChannelPickler(buffer, protocol=pickle.HIGHEST_PROTOCOL)
    pickler.dispatch_table = {
        **copyreg.dispatch_table,
        _Spilled: reduce_spilled,
        File: functools.partial(reduce_file, lent=lent),
    }
    pickler.dump(message)
    return buffer.getvalue()


def _take_spans(mirror, delivered):
    """Give a loaded mirror the delivered spans: the worker's are the
    rollout's (``prepare_delivery`` may have replaced some). The mirror keeps
    its own span object where it is the same stored record; the list is
    replaced, never edited in place, when an earlier span changed (datum
    sources share it)."""
    spans = mirror._spans
    taken = [
        spans[index]
        if index < len(spans)
        and meta_ref(spans[index]) is not None
        and meta_ref(spans[index]) == meta_ref(span)
        else span
        for index, span in enumerate(delivered)
    ]
    kept = len(spans) <= len(taken) and all(
        a is b for a, b in zip(spans, taken, strict=False)
    )
    if kept:
        spans.extend(taken[len(spans) :])
    else:
        mirror._spans = taken


class _ChannelPickler(pickle.Pickler):
    """Spans, written messages and trajectories not yet loaded carry their
    references here only; pickled elsewhere, they carry their content."""

    def reducer_override(self, obj):
        reduce = getattr(type(obj), "_channel_reduce", None)
        return NotImplemented if reduce is None else reduce(obj)


class _Unpickler(pickle.Unpickler):
    def __init__(self, file, adopter):
        super().__init__(file)
        self.adopter = adopter

    def find_class(self, module, name):
        if (
            self.adopter is not None
            and module == _adopt_file.__module__
            and name == _adopt_file.__name__
        ):
            return self.adopter
        return super().find_class(module, name)


class _Frames(asyncio.BufferedProtocol):
    """Length-prefixed frames, each read straight into a buffer of its size.

    A ``StreamReader`` appends what arrives to one buffer and copies each
    frame out of it, then moves what follows to the front: for the large
    frames rollout workers send, that is several copies of every byte, and
    more while frames queue behind one another. Here the socket writes each
    frame into its own buffer once.
    """

    def __init__(self):
        self.transport = None
        self.frames = collections.deque()
        self.waiter = None
        self.lost = None
        self.paused = False
        self.drained = None
        self._start_header()

    def _start_header(self):
        self.target, self.filled, self.header = bytearray(8), 0, True

    def connection_made(self, transport):
        self.transport = transport

    def get_buffer(self, sizehint):
        return memoryview(self.target)[self.filled :]

    def buffer_updated(self, nbytes):
        self.filled += nbytes
        if self.filled < len(self.target):
            return
        if self.header:
            size = int.from_bytes(self.target, "big")
            self.target, self.filled, self.header = bytearray(size), 0, False
            if size:
                return
        self.frames.append(self.target)
        self._start_header()
        self._wake()

    def eof_received(self):
        return False  # close the transport

    def connection_lost(self, exc):
        self.lost = ConnectionError("rollout worker channel closed")
        self._wake()
        if self.drained is not None and not self.drained.done():
            self.drained.set_exception(self.lost)

    def _wake(self):
        if self.waiter is not None and not self.waiter.done():
            self.waiter.set_result(None)

    async def frame(self):
        while not self.frames:
            if self.lost is not None:
                raise self.lost
            self.waiter = asyncio.get_running_loop().create_future()
            await self.waiter
        return self.frames.popleft()

    def write(self, data):
        self.transport.write(data)

    def pause_writing(self):
        self.paused = True

    def resume_writing(self):
        self.paused = False
        if self.drained is not None and not self.drained.done():
            self.drained.set_result(None)

    async def drain(self):
        if self.lost is not None:
            raise self.lost
        if self.paused:
            if self.drained is None or self.drained.done():
                self.drained = asyncio.get_running_loop().create_future()
            await asyncio.shield(self.drained)

    def close(self):
        self.transport.close()

    def abort(self):
        self.transport.abort()


class _StreamFrames:
    """Frames over a ``StreamReader`` and ``StreamWriter`` pair."""

    def __init__(self, reader, writer):
        self.reader, self.writer = reader, writer
        self.write, self.drain, self.close = writer.write, writer.drain, writer.close

    def abort(self):
        transport = getattr(self.writer, "transport", None)
        if transport is not None:
            transport.abort()
        else:
            self.writer.close()

    async def frame(self):
        try:
            size = int.from_bytes(await self.reader.readexactly(8), "big")
            return await self.reader.readexactly(size)
        except asyncio.IncompleteReadError as error:
            raise ConnectionError("rollout worker channel closed") from error


class _Channel:
    """An ordered, reliable message stream between the trainer and one worker.

    Order carries meaning (see the module docstring). This one runs over a
    byte stream; a remote host's worker can use the same framing over a
    network connection.

    Span arrays on disk are sent as references to their records. The sender
    pins each referenced file until the peer reports, by its count of
    messages received, that it has read the message; the receiver, once
    ``bind`` gives it a directory, hard-links the file there under a name of
    its own (see ``checkpoint.Adopter``). Without one, it reads the arrays.
    """

    def __init__(self, reader, writer=None):
        # A _Frames protocol, or a stream reader and writer.
        self.io = reader if writer is None else _StreamFrames(reader, writer)
        self.sent = self.received = 0
        self.lent = collections.deque()
        self.adopter = None

    def bind(self, files):
        """Adopt the files the peer sends references to into ``files``'
        directory."""
        self.adopter = Adopter(files)

    def send(self, *message):
        lent = []
        data = _dumps(message, lent)
        self.sent += 1
        if lent:
            self.lent.append((self.sent, lent))
        self.io.write(len(data).to_bytes(8, "big"))
        # As a view: asyncio's socket transport keeps what a partial send left
        # by slicing it, which copies bytes but not a view. A frame queued as
        # bytes behind a full socket buffer costs time quadratic in its size,
        # seconds of CPU for the tens of megabytes a group or snapshot holds.
        self.io.write(memoryview(data))

    async def receive(self):
        """The next message; raises ``ConnectionError`` when the peer is gone."""
        data = await self.io.frame()
        message = _Unpickler(io.BytesIO(data), self.adopter).load()
        self.received += 1
        return message

    def acknowledged(self, count):
        """The peer has read ``count`` messages: unpin the files they named."""
        while self.lent and self.lent[0][0] <= count:
            self.lent.popleft()

    def release(self):
        """The peer is gone: unpin everything sent to it."""
        self.acknowledged(math.inf)

    async def drain(self):
        await self.io.drain()

    def close(self):
        self.io.close()

    def abort(self):
        abort = getattr(self.io, "abort", None)
        if abort is not None:
            abort()
        else:
            self.io.close()


async def _pipe_channel(connection):
    """A channel over a ``multiprocessing`` duplex pipe (a local socket pair)."""
    sock = socket.socket(fileno=os.dup(connection.fileno()))
    connection.close()
    _, frames = await asyncio.get_running_loop().create_unix_connection(
        _Frames, sock=sock
    )
    return _Channel(frames)


def _detached(trajectory):
    """A copy of ``trajectory`` without storage references: its arrays,
    span metadata and messages as content, for a process that opened no
    checkpoint store."""
    copy = Trajectory.from_state_dict(trajectory.state_dict())
    copy.__dict__["messages"] = [plain_message(m) for m in copy.messages]
    return copy


class _LocalProcess:
    """A worker started as a child process of the trainer on this host.

    The trainer launches workers through ``_launch_local``, which returns a
    channel and one of these. A launcher for another host would return the
    same pair, with a handle that stops its worker there.
    """

    def __init__(self, process):
        self.process = process

    @property
    def exitcode(self):
        return self.process.exitcode

    async def stop(self, timeout):
        """Wait up to ``timeout`` seconds for the worker to exit, then kill it."""
        await asyncio.to_thread(self.process.join, timeout)
        if self.process.is_alive():
            self.process.kill()
            await asyncio.to_thread(self.process.join, 10)


async def _launch_local(name):
    context = multiprocessing.get_context("spawn")
    parent, child = context.Pipe()
    process = context.Process(target=_worker_main, args=(child,), name=name)
    await asyncio.to_thread(process.start)
    child.close()
    return await _pipe_channel(parent), _LocalProcess(process)


def _portable(error):
    """The exception itself if it survives pickling, else a description."""
    try:
        pickle.loads(pickle.dumps(error))
        return error
    except Exception:
        return RuntimeError(f"{type(error).__name__}: {error}")


def _record(group):
    """A restored group in saved-state form, with trajectory objects."""
    return {
        "id": group.id,
        "row": encode_state(group.row),
        "members": [
            {
                "seed": member.seed,
                "traj": member.traj,
                "recoverable": True,
                "env_state": encode_state(member.recovery_state),
                "cause": member.cause,
                **(
                    {"budget": _budget_state(member.budget)}
                    if member.budget is not None and member.save_budget
                    else {}
                ),
            }
            for member in group.members
        ],
        "completion": vars(group.completion),
        "priority": group.priority,
        "admission_order": group.admission_order,
        "elapsed": group.elapsed,
        "quorum_elapsed": group.quorum_elapsed,
        "quorum_tokens": group.quorum_tokens,
        "emitted": sorted(group.emitted),
        "closed": group.closed,
        "finished": group.finished,
    }


def _saved(record, capture):
    with _capturing_group(record["id"]):
        members = [
            {**m, "traj": None if m["traj"] is None else capture(m["traj"])}
            for m in record["members"]
        ]
    return {**record, "members": members}


def _shares(total, count):
    return [total // count + (i < total % count) for i in range(count)]


# ---------------------------------------------------------------------------
# Worker process
# ---------------------------------------------------------------------------


class _ReportingSlots(_PrioritySlots):
    def __init__(self, capacity, changed):
        super().__init__(capacity)
        self.capacity, self.changed = capacity, changed

    def _wake(self):
        super()._wake()
        self.changed()


def _unfinished_members(engine):
    """Members that hold or will want a trajectory slot.

    Counted from the groups themselves, not the slots: a group just started
    has not scheduled its members' tasks yet.
    """
    return sum(
        member.traj is None or not member.traj.done
        for group in engine._groups.values()
        if not group.finished
        for member in group.members
    )


class _DeltaCapture:
    """Trajectory capture that sends only what a trajectory gained.

    Spans are append-only in a rollout. Messages are too, until a rewrite
    replaces the list; a replaced list is sent whole.
    """

    def __init__(self, *, loader_delta: bool = False):
        self.loader_delta = loader_delta
        self.sent, self.pending, self._added = {}, {}, {}

    def begin(self):
        """Start a snapshot capture; baselines arriving before ``commit`` survive it."""
        self.pending, self._added = {}, {}

    def __call__(self, traj):
        loader = unloaded(traj)
        if loader is not None:
            sent = self.sent.get(traj.id)
            self.pending[traj.id] = (_UNLOADED, loader)
            fields = {
                k: v
                # A copy first: a load on another thread may add keys.
                for k, v in dict(vars(traj)).items()
                if k not in ("_spans", "messages")
            }
            if (
                isinstance(sent, tuple)
                and len(sent) == 2
                and sent[0] is _UNLOADED
                and sent[1] is loader
            ):
                # Restored untouched or already mirrored with this loader:
                # the trainer holds its records as they are.
                return {**copy.deepcopy(fields), _DELTA: None}
            if self.loader_delta:
                # Unloaded locally (e.g. by spill()) before the trainer mirrored
                # this loader: send the loader references along with the fields.
                return {**copy.deepcopy(fields), _DELTA: loader}
            # Older coordinator without loader_delta capability: read spans and
            # messages from the loader (leaving traj unloaded here) and send a
            # standard 4-tuple full replacement.
            spans, messages = read_unloaded(loader)
            return {
                **copy.deepcopy(fields),
                _DELTA: (None, spans, None, messages),
            }
        spans, messages = traj._spans, traj.messages
        sent = self.sent.get(traj.id)
        if isinstance(sent, tuple) and len(sent) == 2 and sent[0] is _UNLOADED:
            # Restored (or previously mirrored) unloaded: only use the loaded
            # baseline if this trajectory loaded from that same loader.
            loaded = _LOADED.get(traj)
            sent = loaded if loaded is not None and loaded[4] is sent[1] else None
        span_start = message_start = None
        if sent is not None and sent[0] is spans and len(spans) >= sent[1]:
            span_start = sent[1]
        if span_start is not None and sent[2] is messages and len(messages) >= sent[3]:
            # A replaced span list goes with its messages whole, so the
            # trainer's copy takes both and never reads records to merge them.
            message_start = sent[3]
        self.pending[traj.id] = (spans, len(spans), messages, len(messages))
        # Copied now: sampling may change fields such as ``pending_tokens``
        # while the snapshot awaits another rollout's environment.
        fields = {
            k: v
            # A copy first: a load on another thread may add keys.
            for k, v in dict(vars(traj)).items()
            if k not in ("_spans", "messages")
        }
        return {
            **copy.deepcopy(fields),
            _DELTA: (
                span_start,
                spans[span_start or 0 :],
                message_start,
                messages[message_start or 0 :],
            ),
        }

    def commit(self):
        self.sent = {**self._added, **self.pending}
        self.pending, self._added = {}, {}

    def baseline(self, traj):
        """The trainer already holds this trajectory as it is now."""
        loader = unloaded(traj)
        entry = (
            (_UNLOADED, loader)
            if loader is not None
            else (
                traj._spans,
                len(traj._spans),
                traj.messages,
                len(traj.messages),
            )
        )
        self.sent[traj.id] = entry
        self._added[traj.id] = entry


class _ForwardingImageStore(ImageStore):
    """The worker client's image store, which also hands each new image's
    bytes to ``forward`` once."""

    def __init__(self, directory, forward):
        super().__init__(directory)
        self.forward, self.sent = forward, set()
        self.lock = threading.Lock()

    def put(self, data):
        digest = super().put(data)
        with self.lock:
            new = digest not in self.sent
            self.sent.add(digest)
        if new:
            self.forward(bytes(data))
        return digest


def _client_version():
    from river_client import __version__

    return __version__


def _log_spill_failure(task):
    if not task.cancelled() and task.exception() is not None:
        # The arrays stay in memory; the next save tries again.
        LOG.warning(
            "rollout worker could not move span arrays to disk",
            exc_info=task.exception(),
        )


class _Forward:
    """Stands in for the engine's result queue: results leave at once."""

    def __init__(self, deliver):
        self.put_nowait = deliver

    def qsize(self):
        return 0


class _WorkerServer:
    def __init__(self, channel, start):
        self.channel, self.start = channel, start
        self.deliveries, self.next_delivery = {}, 0
        self.run_seq = 0
        # The run/restore message that started each group, by group id.
        self.placements = {}
        self.slots_pending = False
        self.capture = _DeltaCapture(
            loader_delta=bool(start.get("settings", {}).get("loader_delta", False))
        )
        # Writes span arrays to disk as they arrive, when the trainer spills.
        self.arrivals = None
        self.scratch = self.spilling = None
        self.stop_reason: str | None = None
        self._handle_task: asyncio.Task | None = None
        self._snapshot_tasks: set[asyncio.Task] = set()
        self._snapshot_lock = asyncio.Lock()
        self._state_changed = asyncio.Event()
        self._reported_per_row_budget = False

    def write_unwritten(self):
        """Write what the trainer is about to be sent and has no reference
        yet (spans appended since the last sample, new messages): the
        trainer's saves then write nothing a worker produced."""
        arrivals = self.arrivals
        if arrivals is None:
            return
        for group in self.engine._groups.values():
            for member in group.members:
                traj = member.traj
                if traj is None or unloaded(traj) is not None:
                    continue
                arrivals.write_spans(list(traj._spans), group.id)
                arrivals.write_messages(traj.messages, group.id)

    def spill(self, directory):
        """Hold only references to what no turn needs in memory: finished
        rollouts are unloaded (everything they hold was written as it
        arrived), and the written token ids of runs before a rewrite leave
        memory."""
        arrivals = self.arrivals
        if arrivals is None:
            return
        for group in self.engine._groups.values():
            for member in group.members:
                traj = member.traj
                if traj is None or unloaded(traj) is not None:
                    continue
                if traj.done:
                    arrivals.unload(traj, group.id)
                    continue
                spans = list(traj._spans)
                run = spans[-1].run if spans else 0
                for span in spans:
                    if span.run < run:
                        for chunk in span._chunks:
                            tokens = chunk.get("tokens")
                            if isinstance(tokens, _Spilled):
                                tokens.cached = None
        if self.scratch is not None:
            self.scratch.collect()

    async def close_spill(self):
        if self.scratch is not None:
            self.scratch.close()

    def send(self, *message):
        self.channel.send(*message)

    def metrics(self):
        engine = self.engine
        return {
            "sampling": engine.sampling_metrics(),
            "environment": engine._activities.snapshot(),
            "groups": len(engine._groups),
        }

    def deliver(self, item):
        if self.stop_reason is not None:
            # Worker is already shutting down: suppress teardown cancellations
            # and late deliveries so they never surface as rollout errors.
            return
        if isinstance(item, BaseException):
            self.send("error", _portable(item))
            return
        # With no await before the send: a snapshot in between would see the
        # edits as a replaced span list and resend the whole rollout. A
        # failure leaves the group as it is, delivered unedited.
        try:
            self.engine.prepare_delivery(item)
        except Exception:  # noqa: BLE001 - the delivery matters more
            LOG.exception(
                "prepare_delivery failed; delivering group %s unedited", item.id
            )
        if self.arrivals is not None:
            # Everything a finished rollout holds was written as it arrived:
            # it is held, and sent, as references.
            for traj in item.trajectories:
                self.arrivals.unload(traj, item.id)
            # The unloads may have reopened the group's file (prepare_delivery's
            # edits); it is finished, so a later retain does not close it again.
            self.arrivals.close_key(item.id)
        self.next_delivery += 1
        self.deliveries[self.next_delivery] = item
        if self.engine._uses_per_row_budget and not self._reported_per_row_budget:
            self._reported_per_row_budget = True
            self.send("per_row_budget")
        self.send("group", self.next_delivery, item, self.metrics())
        self._state_changed.set()

    # -- subclass extension hooks -------------------------------------------

    async def _setup_arrivals(self, engine, arrivals_cfg) -> bool:
        """Bind storage v8 arrivals from ``start['settings']['arrivals']``."""
        await self._write_arrivals(engine, **arrivals_cfg)
        return True

    def _ready_info(self, *, shared_arrivals: bool) -> dict:
        """Metadata sent in the ``ready`` handshake once the engine is running."""
        return {
            "protocol": _PROTOCOL,
            "river_client": _client_version(),
            "host": socket.gethostname(),
            "pid": os.getpid(),
            "worker_id": self.start.get("worker_id"),
            "shared_arrivals": shared_arrivals,
            "per_row_budget": self.engine._uses_per_row_budget,
        }

    def _extra_tasks(self, handle_task: asyncio.Task) -> list[asyncio.Task]:
        """Optional background tasks run alongside ``handle()``."""
        return []

    def _handle_custom(self, kind: str, message: tuple) -> bool:
        """Handle a subclass-specific frame; return True if consumed."""
        return False

    def _is_expected_cancel(self) -> bool:
        """Whether ``handle_task`` cancellation was requested by this server."""
        return self.stop_reason == "error"

    def _teardown_deadline(self) -> float | None:
        """Optional monotonic deadline bounding teardown (None = unbounded)."""
        return None

    def _on_before_teardown(self) -> None:
        """Called before ``engine.__aexit__`` begins."""

    async def _on_after_teardown(self, *, timed_out: bool) -> None:
        """Called after ``engine.__aexit__`` completes (or times out), before channel close."""

    def _close_channel_on_exit(self) -> None:
        self.channel.close()

    def slots_changed(self):
        if not self.slots_pending:
            self.slots_pending = True
            asyncio.get_running_loop().call_soon(self.report_slots)

    def report_slots(self):
        self.slots_pending = False
        slots = self.engine._slots
        self.send(
            "slots", self.run_seq, slots.capacity - _unfinished_members(self.engine)
        )

    async def serve(self):
        start = self.start
        sampler = engine = None
        shared_arrivals = False
        try:
            sampler = start["sampler"]()
            engine = _engine(
                start["factory"](
                    sampler,
                    *start["args"],
                    worker=WorkerInfo(
                        start["index"],
                        start["count"],
                        worker_id=start.get("worker_id"),
                    ),
                )
            )
            settings = start["settings"]
            # The trainer's settings, including any assigned after spawn.
            for name, value in settings["configuration"].items():
                setattr(engine, name, value)
            engine.schedule = replace(
                engine.schedule,
                concurrency=settings["concurrency"],
                max_sample_requests=settings["max_sample_requests"],
            )
            _set_policy_step(sampler, settings["step"])
            engine.policy_step_offset = settings["policy_step_offset"]
            self.sampler, self.engine = sampler, engine
            if settings.get("arrivals") is not None:
                shared_arrivals = await self._setup_arrivals(
                    engine, settings["arrivals"]
                )
            self._forward_images(sampler)
            await engine.__aenter__()
        except Exception as error:
            self.stop_reason = "fatal"
            self.send("fatal", _portable(error))
            try:
                await self.channel.drain()
            except (ConnectionError, OSError):
                pass
            self._close_client(sampler)
            return
        timed_out = False
        try:
            engine._slots = _ReportingSlots(
                engine.schedule.concurrency, self.slots_changed
            )
            engine._completed = _Forward(self.deliver)
            self.send("ready", self._ready_info(shared_arrivals=shared_arrivals))
            handle_task = asyncio.create_task(self.handle())
            self._handle_task = handle_task
            aux = [
                asyncio.create_task(self.report_progress()),
                *self._extra_tasks(handle_task),
            ]
            try:
                await handle_task
            except asyncio.CancelledError:
                if not self._is_expected_cancel():
                    raise
            finally:
                close_deadline = self._teardown_deadline()
                for task in aux:
                    task.cancel()
                pending_snapshots = list(self._snapshot_tasks)
                for task in pending_snapshots:
                    task.cancel()
                pending = [*aux, *pending_snapshots]
                if pending:
                    if close_deadline is None:
                        await asyncio.gather(*pending, return_exceptions=True)
                    else:
                        remaining = max(0.0, close_deadline - time.monotonic())
                        try:
                            await asyncio.wait_for(
                                asyncio.gather(*pending, return_exceptions=True),
                                timeout=remaining,
                            )
                        except TimeoutError:
                            timed_out = True
                self._snapshot_tasks.clear()
                self._handle_task = None
        finally:
            close_deadline = self._teardown_deadline()
            self._on_before_teardown()
            try:
                if close_deadline is None:
                    await engine.__aexit__(None, None, None)
                else:
                    remaining = max(0.0, close_deadline - time.monotonic())
                    try:
                        await asyncio.wait_for(
                            engine.__aexit__(None, None, None),
                            timeout=remaining,
                        )
                    except TimeoutError:
                        timed_out = True
                        LOG.error(
                            "rollout worker %s teardown exceeded deadline; "
                            "aborting stuck environment cleanup",
                            self.stop_reason or "unexpected",
                        )
            finally:
                self._close_client(sampler)
                await self._on_after_teardown(timed_out=timed_out)
                self._close_channel_on_exit()
                try:
                    if close_deadline is None:
                        await self.close_spill()
                    else:
                        remaining = max(0.0, close_deadline - time.monotonic())
                        if remaining > 0:
                            await asyncio.wait_for(
                                self.close_spill(), timeout=remaining
                            )
                        else:
                            timed_out = True
                except TimeoutError:
                    timed_out = True

    async def _run_snapshot(self, epoch, directory):
        """Capture and send a worker snapshot off the channel reader loop."""
        engine = self.engine
        try:
            async with self._snapshot_lock:
                # Capture placements synchronously before engine.state_dict()
                # snapshots list(engine._groups.values()) and yields to
                # Env.snapshot(), so concurrent acknowledge + resubmission can
                # never stamp an earlier rollout stage with a newer placement.
                placements_at_start = {
                    group_id: self.placements.get(group_id)
                    for group_id in engine._groups
                }
                self.write_unwritten()
                self.capture.begin()
                capture = trajectory_capture.set(self.capture)
                spill = trajectory_spill.set(None)
                try:
                    state = await engine.state_dict()
                finally:
                    trajectory_spill.reset(spill)
                    trajectory_capture.reset(capture)
                self.capture.commit()
                state["placements"] = {
                    group["id"]: placements_at_start.get(group["id"])
                    for group in state["groups"]
                }
                # Separate channel I/O from Env.snapshot() I/O so OSError /
                # ConnectionError inside Env.snapshot() surfaces cleanly rather
                # than dropping the reply and hanging coordinator checkpointing.
                try:
                    self.send("snapshot", epoch, state)
                    await self.channel.drain()
                except (ConnectionError, OSError):
                    return
                if directory is not None:
                    try:
                        self.spill(directory)
                    except Exception:  # noqa: BLE001 - arrays stay in memory
                        LOG.warning(
                            "rollout worker could not move span arrays to disk",
                            exc_info=True,
                        )
        except asyncio.CancelledError:
            return
        except Exception as error:
            LOG.exception("rollout worker snapshot failed")
            self.stop_reason = "error"
            try:
                self.send("snapshot_error", epoch, _portable(error))
                await self.channel.drain()
            except (ConnectionError, OSError):
                pass
            if self._handle_task is not None and not self._handle_task.done():
                self._handle_task.cancel()

    async def _write_arrivals(self, engine, *, root):
        """Write spans, their arrays and messages as they arrive, into a
        storage version 8 directory of this worker's own; the trainer adopts
        the files it is sent references to, and its commits make them
        durable."""
        scratch = await asyncio.to_thread(ScratchStore, root)
        self.scratch = scratch
        self.arrivals = engine._arrivals = scratch.arrivals
        self.channel.bind(scratch.files)

    def _forward_images(self, sampler):
        """Send the trainer the bytes of each image this worker uploads.

        A checkpoint stores the bytes of every image its trajectories show,
        read from the trainer client's image store; the trainer's session also
        releases the session's images when it closes, once it knows of any.
        """
        client = getattr(getattr(sampler, "_session", None), "_client", None)
        store = getattr(client, "_local_images", None)
        if store is None:
            return
        loop = asyncio.get_running_loop()
        client._local_images = _ForwardingImageStore(
            store.directory,
            # Uploads run on executor threads.
            lambda data: loop.call_soon_threadsafe(self.send, "image", data),
        )

    @staticmethod
    def _close_client(sampler):
        session = getattr(sampler, "_session", None)
        client = getattr(session, "_client", None)
        if callable(getattr(client, "close", None)):
            client.close()

    async def report_progress(self):
        while True:
            await asyncio.sleep(self.start["settings"]["progress_seconds"])
            # Also reports how many messages this worker has read, and what
            # the engine adds (RolloutEngine.progress_details). A failing
            # progress_details costs only its own report.
            try:
                details = self.engine.progress_details()
            except Exception:
                LOG.exception("progress_details failed; reporting without it")
                details = None
            try:
                self.send(
                    "progress",
                    {
                        **self.metrics(),
                        **({} if details is None else {"details": details}),
                    },
                    self.channel.received,
                )
                await self.channel.drain()
            except (ConnectionError, OSError):
                return

    async def handle(self):
        engine = self.engine
        while True:
            try:
                message = await self.channel.receive()
            except (ConnectionError, OSError):
                if self.stop_reason is None:
                    self.stop_reason = "disconnected"
                return
            kind = message[0]
            if kind == "run":
                _, seq, group_id, row, size, completion, priority, index, order = (
                    message
                )
                self.placements[group_id] = seq
                engine._start_group(
                    row,
                    group_size=size,
                    completion=completion,
                    id=group_id,
                    priority=priority,
                    index=index,
                    admission_order=order,
                )
                self.run_seq = seq
                self.slots_changed()
            elif kind == "restore":
                _, seq, records = message
                groups, _ = engine._restore_groups(records)
                for group in groups:
                    engine._groups[group.id] = group
                    self.placements[group.id] = seq
                    for member in group.members:
                        if member.traj is not None:
                            # Messages sent as references are read when used.
                            readable_messages(member.traj.__dict__.get("messages"))
                            self.capture.baseline(member.traj)
                engine._start_restored(groups)
                self.run_seq = seq
                self.slots_changed()
            elif kind == "policy":
                _set_policy_step(self.sampler, message[1])
                engine.policy_step_offset = message[2]
            elif kind == "history":
                engine.length_history.update(message[1])
            elif kind == "accept":
                result = self.deliveries.pop(message[1], None)
                if result is not None and any(r is result for r in engine._outbox):
                    engine.accept(result)
                self._state_changed.set()
            elif kind == "acknowledge":
                if message[1] in engine._groups:
                    engine.acknowledge(message[1])
                    self.placements.pop(message[1], None)
                self._state_changed.set()
            elif kind == "ack":
                self.channel.acknowledged(message[1])
            elif kind == "snapshot":
                _, epoch, directory = message
                # Capture off the reader loop so slow Env.snapshot() calls
                # never block channel frames or shutdown messages.
                snap_task = asyncio.create_task(self._run_snapshot(epoch, directory))
                self._snapshot_tasks.add(snap_task)
                snap_task.add_done_callback(self._snapshot_tasks.discard)
            elif kind == "stop":
                self.stop_reason = "stop"
                return
            else:
                self._handle_custom(kind, message)
            try:
                await self.channel.drain()
            except (ConnectionError, OSError):
                if self.stop_reason is None:
                    self.stop_reason = "disconnected"
                return


async def _serve(channel, *, server_cls=_WorkerServer, **server_kwargs):
    kind, start = await channel.receive()
    if kind != "start":
        raise RuntimeError(f"rollout worker expected start, got {kind!r}")
    server = server_cls(channel, start, **server_kwargs)
    await server.serve()
    return server.stop_reason


def _worker_main(connection):
    # The trainer handles Ctrl-C and stops its workers.
    signal.signal(signal.SIGINT, signal.SIG_IGN)

    async def main():
        await _serve(await _pipe_channel(connection))

    asyncio.run(main())


# ---------------------------------------------------------------------------
# Trainer side
# ---------------------------------------------------------------------------


class _WorkerLost(Exception):
    pass


@dataclass(eq=False)
class _Worker:
    index: int
    capacity: int
    requests: int
    generation: int = 0
    # The worker's process handle and message channel; see _launch_local.
    handle: object = None
    channel: object = None
    task: object = None
    alive: bool = False
    ready: asyncio.Event = field(default_factory=asyncio.Event)
    seq: int = 0
    reported_seq: int = 0
    reported_free: int = 0
    inflight: dict = field(default_factory=dict)
    snapshots: dict = field(default_factory=dict)
    metrics: dict = field(default_factory=dict)
    # What the worker's engine added to its last progress report
    # (RolloutEngine.progress_details).
    details: object = None
    restarts: int = 0
    worker_id: str | None = None
    draining: bool = False
    fenced: bool = False
    shared_arrivals: bool = False

    def send(self, *message):
        self.channel.send(*message)

    def free(self):
        return self.reported_free - sum(
            n for seq, n in self.inflight.items() if seq > self.reported_seq
        )


class ProcessRolloutEngine(_GroupRunnerEngine):
    """A ``RolloutEngine`` whose groups run in worker processes.

    Build it with ``RolloutEngine.spawn(..., workers=N)``. Configuration
    attributes (budget, schedule, sampling settings) are those of the engine
    the factory builds; ``concurrency`` and the sampling request limit apply
    to all workers together.
    """

    def __init__(
        self,
        factory,
        *,
        model,
        args=(),
        workers,
        sampler=None,
        max_worker_restarts=3,
        restart_window=1800.0,
    ):
        _integer(workers, "workers", 2)
        _integer(max_worker_restarts, "max_worker_restarts", 0)
        if not math.isfinite(restart_window) or restart_window <= 0:
            raise ValueError("restart_window must be finite and positive")
        self._init_common(factory, model=model, args=args, sampler=sampler)
        self.max_worker_restarts, self.restart_window = (
            max_worker_restarts,
            restart_window,
        )
        self._workers = [_Worker(index, 0, 0) for index in range(workers)]
        self._divide_limits()

    def _init_common(self, factory, *, model, args, sampler):
        """Initialize shared coordinator state (reusable by engine subclasses)."""
        from river_client.client import Model

        args = tuple(args)
        if sampler is None:
            if not isinstance(model, Model):
                raise TypeError(
                    "pass sampler=... to run worker processes for a sampler "
                    "other than a River Model"
                )
            sampler = _ModelSampler(model)
        try:
            pickle.dumps((factory, args, sampler))
        except Exception as error:
            raise TypeError(
                "worker processes need an importable factory and picklable "
                "args and sampler"
            ) from error
        prototype = _engine(factory(model, *args, worker=None))
        super().__init__(prototype, model)
        self._factory, self._args, self._sampler = factory, args, sampler
        # Delivered results awaiting acceptance: (worker, generation, delivery).
        self._deliveries = {}
        self._mirrors: dict[str, Trajectory] = {}
        # Whether prepare_state gathered the snapshots the next state_dict uses;
        # from the gather's start to the capture, the workers to ask again
        # (see _accepted).
        self._prepared = self._tracking = False
        self._stale: set[int] = set()
        self._ownership: dict[str, set[str]] = {}
        # The committed step the workers last heard.
        self._step = None
        self._started_at = 0.0
        self._retired_sampling = dict.fromkeys(_CUMULATIVE, 0)
        self._retired_activities = {}
        # Where workers write span arrays as they arrive; see _bind_arrivals.
        self._arrival_target = None
        self._seen_per_row_budget = prototype._uses_per_row_budget
        # Monotonic deadline holding back all dispatches when resuming a
        # checkpoint that carried an active recovery barrier.
        self._recovery_barrier_until = 0.0
        self._recovery_barrier_task: asyncio.Task | None = None
        self._clean_shutdown_complete = False

    # -- subclass extension hooks -------------------------------------------

    def _iter_workers(self):
        return self._workers

    def _worker_by_index(self, index):
        if 0 <= index < len(self._workers):
            return self._workers[index]
        return None

    def _total_sample_request_limit(self):
        return self.schedule.sample_request_limit

    @property
    def _uses_per_row_budget(self) -> bool:
        return self._seen_per_row_budget or self._prototype._uses_per_row_budget

    def _own_recovery_barrier_seconds(self) -> float:
        """Default recovery barrier written into checkpoints by this engine (0 for local)."""
        return 0.0

    def _on_load_state_dict(self, state) -> None:
        """Hook called by ``load_state_dict`` before dispatching restored groups."""

    def _handle_custom(self, worker, kind: str, message: tuple) -> None:
        """Hook for subclass-specific worker frames."""

    @property
    def needs_checkpoint_before_dispatch(self) -> bool:
        """True when ``AsyncTrainer`` must commit a checkpoint before releasing dispatch."""
        return False

    def on_checkpoint_committed(self) -> None:
        """Called by ``AsyncTrainer`` after committing a pre-dispatch checkpoint."""

    @property
    def require_durable_initial_checkpoint(self) -> bool:
        """True when ``AsyncTrainer`` must wait for the step-0 checkpoint before admitting work."""
        return False

    def _ensure_recovery_barrier_task(self):
        if self._recovery_barrier_task is None or self._recovery_barrier_task.done():
            self._recovery_barrier_task = asyncio.create_task(
                self._run_recovery_barrier()
            )

    async def _run_recovery_barrier(self):
        while True:
            remaining = self._recovery_barrier_until - time.monotonic()
            if remaining <= 0:
                break
            LOG.info(
                "holding rollout admissions for %.2fs until recovery barrier expires",
                remaining,
            )
            closed = getattr(self, "_closed", None)
            if closed is not None:
                try:
                    await asyncio.wait_for(closed.wait(), timeout=remaining)
                    return
                except TimeoutError:
                    pass
            else:
                await asyncio.sleep(remaining)
        if self._closing or self._failure is not None:
            return
        self._dispatch()

    @property
    def workers(self):
        return len(self._iter_workers())

    def _bind_arrivals(self, target):
        """Have workers write span arrays to disk as they arrive.

        Each worker writes under ``target.worker_root`` and sends references;
        this process links the files into ``target.files``' directory. Takes
        effect for workers started afterwards; None stops it.
        """
        self._arrival_target = target

    def _divide_limits(self):
        """Split trajectory and sampling limits, totals over all workers."""
        schedule, count = self.schedule, len(self._workers)
        limits = (schedule.concurrency, schedule.sample_request_limit)
        if min(limits) < count:
            raise ValueError(
                "concurrency and max_sample_requests must be at least workers"
            )
        for worker, capacity, requests in zip(
            self._workers, _shares(limits[0], count), _shares(limits[1], count)
        ):
            worker.capacity, worker.requests = capacity, requests

    # How a worker starts: returns its channel and a handle that stops it.
    _launch = staticmethod(_launch_local)

    # -- lifecycle ----------------------------------------------------------

    async def __aenter__(self):
        if self._dispatcher is not None:
            raise RuntimeError("engine is already running")
        self._divide_limits()
        await self._prototype._negotiate()
        self._open()
        self._failure, self._failed = None, asyncio.Event()
        self._closing, self._closed = False, asyncio.Event()
        self._respawns = set()
        self._crashes = collections.deque()
        self._epoch = 0
        # (model step, policy step offset) last sent to the workers.
        self._step = None
        self._started_at = time.monotonic()
        self._dispatcher = set()
        for worker in self._workers:
            # Events belong to the loop that runs the engine.
            worker.ready = asyncio.Event()
        try:
            await asyncio.gather(*(self._spawn(w) for w in self._workers))
            if self._failure is not None:
                raise self._failure
            if time.monotonic() < self._recovery_barrier_until:
                self._ensure_recovery_barrier_task()
            elif self._heap:
                self._dispatch()
        except BaseException:
            await self.__aexit__(None, None, None)
            raise
        return self

    async def __aexit__(self, exc_type, exc, tb):
        self._closing = True
        self._closed.set()
        if self._recovery_barrier_task is not None:
            self._recovery_barrier_task.cancel()
            await asyncio.gather(self._recovery_barrier_task, return_exceptions=True)
            self._recovery_barrier_task = None
        self._recovery_barrier_until = 0.0
        # A restart in progress finishes starting its process, so the stop
        # below reaches it too.
        await asyncio.gather(*self._respawns, return_exceptions=True)
        for worker in self._workers:
            if worker.alive:
                worker.send("stop")
        await asyncio.gather(*(self._stop(w) for w in self._workers))
        self._dispatcher = None
        self._groups.clear()
        self._outbox.clear()
        self._mirrors.clear()
        self._ownership.clear()

    async def _stop(self, worker):
        if worker.handle is not None:
            await worker.handle.stop(_SHUTDOWN_SECONDS)
        if worker.task is not None:
            worker.task.cancel()
            await asyncio.gather(worker.task, return_exceptions=True)
        if worker.channel is not None:
            worker.channel.close()
        worker.alive = False

    async def _spawn(self, worker):
        self._bind_policy()
        start = {
            "index": worker.index,
            "count": len(self._workers),
            "factory": self._factory,
            "args": self._args,
            "sampler": self._sampler,
            "settings": {
                "configuration": self._configuration(),
                "concurrency": worker.capacity,
                "max_sample_requests": worker.requests,
                "step": self._step[0] if self._step else None,
                "policy_step_offset": self.policy_step_offset,
                "progress_seconds": _PROGRESS_SECONDS,
                "loader_delta": True,
            },
        }
        target = self._arrival_target
        if target is not None:
            start["settings"]["arrivals"] = {"root": str(target.worker_root)}
        channel, handle = await self._launch(f"river-rl-rollouts-{worker.index}")
        if target is not None:
            channel.bind(target.files)
        channel.send("start", start)
        worker.generation += 1
        worker.handle, worker.channel = handle, channel
        worker.alive, worker.seq, worker.reported_seq = True, 0, 0
        worker.reported_free, worker.inflight = worker.capacity, {}
        worker.shared_arrivals = target is not None
        worker.metrics = {}
        worker.details = None
        worker.ready.clear()
        # The step may have advanced while this process started; it must
        # reach the worker before any group does.
        step = getattr(self.model, "step", None)
        if step is not None:
            worker.send("policy", step, self.policy_step_offset)
        if self.length_history:
            worker.send("history", dict(self.length_history))
        worker.task = asyncio.create_task(self._read(worker, worker.generation))
        self._dispatcher.add(worker.task)
        waits = [
            asyncio.create_task(event.wait())
            for event in (worker.ready, self._failed, self._closed)
        ]
        try:
            await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in waits:
                task.cancel()
        if not self._closing:
            self._dispatch()

    async def _read(self, worker, generation):
        # The channel closing is how a worker's loss shows. That holds for a
        # local child; across a network, a silent partition needs heartbeats.
        try:
            while True:
                self._handle(worker, await worker.channel.receive())
        except (ConnectionError, OSError):
            pass
        except Exception as error:
            self._fail(error)
        finally:
            if worker.generation == generation:
                self._lost(worker)

    def _handle(self, worker, message):
        kind = message[0]
        if kind == "ready":
            info = message[1]
            if (info["protocol"], info["river_client"]) != (
                _PROTOCOL,
                _client_version(),
            ):
                self._fail(
                    RuntimeError(
                        f"rollout worker on {info['host']} runs river-client "
                        f"{info['river_client']} (protocol {info['protocol']}); "
                        f"the trainer runs {_client_version()} (protocol "
                        f"{_PROTOCOL})"
                    )
                )
                return
            if "shared_arrivals" in info:
                worker.shared_arrivals = (
                    bool(info["shared_arrivals"]) and self._arrival_target is not None
                )
                if (
                    worker.shared_arrivals
                    and self._arrival_target is not None
                    and worker.channel is not None
                    and worker.channel.adopter is None
                ):
                    worker.channel.bind(self._arrival_target.files)
            if info.get("per_row_budget"):
                self._seen_per_row_budget = True
            worker.ready.set()
        elif kind == "draining":
            worker.draining = True
        elif kind == "slots":
            _, seq, free = message
            worker.reported_seq, worker.reported_free = seq, free
            worker.inflight = {s: n for s, n in worker.inflight.items() if s > seq}
            self._dispatch()
        elif kind == "group":
            _, delivery, result, metrics = message
            worker.metrics = metrics
            self._deliver(worker, delivery, result)
        elif kind == "progress":
            worker.metrics = message[1]
            worker.details = worker.metrics.pop("details", None)
            worker.channel.acknowledged(message[2])
            worker.send("ack", worker.channel.received)
        elif kind == "snapshot":
            # Incorporated even when no save waits for it any more: the
            # worker's next snapshot sends only what this one did not.
            self._incorporate(worker, message[2])
            future = worker.snapshots.pop(message[1], None)
            if future is not None and not future.done():
                future.set_result(None)
        elif kind == "snapshot_error":
            _, epoch, error = message
            future = worker.snapshots.pop(epoch, None)
            if future is not None and not future.done():
                future.set_exception(error)
            else:
                self._completed.put_nowait(error)
        elif kind == "error":
            self._completed.put_nowait(message[1])
        elif kind == "fatal":
            self._fail(message[1])
        elif kind == "image":
            self._store_image(message[1])
        elif kind == "per_row_budget":
            self._seen_per_row_budget = True
        else:
            self._handle_custom(worker, kind, message)

    def _store_image(self, data):
        """Keep a worker-uploaded image where checkpoints read image bytes."""
        session = getattr(self.model, "_session", None)
        if session is None:
            return
        session._client._local_images.put(data)
        with session._image_scope_lock:
            # The session's images are released when the session closes.
            session._image_scope_used = True

    def _fail(self, error):
        if self._failure is None:
            self._failure = error
            self._completed.put_nowait(error)
            self._failed.set()

    def _lost(self, worker):
        started = worker.ready.is_set()
        worker.alive = False
        if worker.channel is not None:
            worker.channel.release()
        worker.ready.clear()
        for future in worker.snapshots.values():
            if not future.done():
                future.set_exception(_WorkerLost())
        worker.snapshots.clear()
        for key in _CUMULATIVE:
            self._retired_sampling[key] += worker.metrics.get("sampling", {}).get(
                key, 0
            )
        for name, entry in worker.metrics.get("environment", {}).items():
            retired = self._retired_activities.setdefault(
                name, {"calls": 0, "active": 0, "seconds": 0.0}
            )
            retired["calls"] += entry["calls"]
            retired["seconds"] += entry["seconds"]
        worker.metrics = {}
        worker.details = None
        self._deliveries = {
            k: v for k, v in self._deliveries.items() if v[0] != worker.index
        }
        if self._closing or self._failure is not None:
            return
        exitcode = worker.handle.exitcode if worker.handle else None
        if not started:
            self._fail(
                RuntimeError(
                    f"rollout worker {worker.index} exited while starting "
                    f"(exit code {exitcode})"
                )
            )
            return
        now = time.monotonic()
        self._crashes.append(now)
        while self._crashes and now - self._crashes[0] > self.restart_window:
            self._crashes.popleft()
        LOG.warning(
            "rollout worker %d exited (code %s); restarting it", worker.index, exitcode
        )
        if len(self._crashes) > self.max_worker_restarts:
            self._fail(
                RuntimeError(
                    f"rollout workers exited {len(self._crashes)} times within "
                    f"{self.restart_window:g}s (max_worker_restarts="
                    f"{self.max_worker_restarts})"
                )
            )
            return
        worker.restarts += 1
        self._recover(worker.index)
        task = asyncio.create_task(self._respawn(worker))
        self._respawns.add(task)
        task.add_done_callback(self._respawns.discard)

    async def _respawn(self, worker):
        if worker.handle is not None:
            await worker.handle.stop(10)
        if self._closing:
            return
        try:
            await self._spawn(worker)
        except Exception as error:
            self._fail(error)

    def _recover(self, index):
        """Requeue a lost worker's groups to resume or rerun elsewhere."""
        reruns = []
        for group in self._groups.values():
            if group.runner != index:
                continue
            group.runner = None
            if group.final:
                continue
            if group.delivered:
                # Its emitted portion trained already; the rest is lost.
                group.final = True
                self._emit(CompletedGroup(group.id, group.row, [], True, True))
                continue
            if group.saved is not None:
                for member in group.saved["members"]:
                    traj = member["traj"]
                    if traj is None:
                        continue
                    if self._arrival_target is None:
                        # Its new worker continues the conversation (one with
                        # arrival files reads references itself).
                        keep_messages(traj)
                    # As on resume: spans sampled before the crash may have
                    # expired routing captures, which training then replaces
                    # through its recovery fallback.
                    recover_routing_from_load(traj)
                [restored], rerun = self._prototype._restore_groups([group.saved])
                group.saved = _record(restored)
                if rerun:
                    reruns.append(group)
            else:
                reruns.append(group)
            group.queued = True
        priority = (
            self._readmit([g.id for g in reruns])
            if reruns and self._readmit is not None
            else None
        )
        for group in reruns:
            if priority is not None:
                group.priority = max(group.priority, priority)
        for group in self._groups.values():
            if group.queued and group.runner is None:
                self._push(group)
        self._dispatch()

    # -- scheduling ---------------------------------------------------------

    def _place(self, group):
        if time.monotonic() < self._recovery_barrier_until:
            if self._dispatcher is not None:
                self._ensure_recovery_barrier_task()
            return False
        need = group.unfinished()
        best = None
        for worker in self._iter_workers():
            if not (worker.alive and worker.ready.is_set() and not worker.draining):
                continue
            free = worker.free()
            if free >= min(need, worker.capacity) and (
                best is None or free > best.free()
            ):
                best = worker
        if best is None:
            return False
        best.seq += 1
        group.runner, group.placement = best.index, best.seq
        best.inflight[best.seq] = need
        if group.saved is None:
            best.send(
                "run",
                best.seq,
                group.id,
                group.row,
                group.size,
                group.completion,
                group.priority,
                group.index,
                group.admission_order,
            )
        else:
            saved = group.saved
            if not best.shared_arrivals:
                # A worker without a shared checkpoint directory can't read
                # references: it gets copies holding their content.
                saved = {
                    **saved,
                    "members": [
                        member
                        if member["traj"] is None
                        else {**member, "traj": _detached(member["traj"])}
                        for member in saved["members"]
                    ],
                }
            best.send("restore", best.seq, [{**saved, "priority": group.priority}])
        return True

    def _bind_policy(self):
        step = getattr(self.model, "step", None)
        policy = (step, self.policy_step_offset)
        if step is None or policy == self._step:
            return
        self._step = policy
        for worker in self._iter_workers():
            if worker.alive:
                worker.send("policy", *policy)

    def _adopt(self, traj):
        """Share one object per trajectory with the mirrors, as one process would.

        A save may have released the mirror's messages (they compare equal by
        digest); the delivered trajectory brings them back.
        """
        mirror = self._mirrors.get(traj.id)
        if mirror is None or mirror is traj:
            self._mirrors[traj.id] = traj
            return traj
        if take_unloaded(mirror, traj):
            # Delivered as references (the worker unloaded it): nothing to
            # read here until training needs it.
            return mirror
        if replace_unloaded(mirror, traj._spans, traj.messages):
            # A restored copy this process never loaded: the delivered
            # rollout is all of it, so its records need not be read.
            mirror.__dict__.update(
                {
                    k: v
                    # A copy first: a load on another thread may add keys.
                    for k, v in dict(vars(traj)).items()
                    if k not in ("_spans", "messages")
                }
            )
            return mirror
        _take_spans(mirror, traj._spans)
        if mirror.messages == traj.messages[: len(mirror.messages)]:
            # Messages only grow in a rollout, unless rewritten (or edited
            # before delivery).
            mirror.messages[:] = traj.messages
        else:
            mirror.messages = list(traj.messages)
        mirror.__dict__.update(
            {
                k: v
                # A copy first: a load on another thread may add keys.
                for k, v in dict(vars(traj)).items()
                if k not in ("_spans", "messages")
            }
        )
        return mirror

    def _deliver(self, worker, delivery, result):
        if worker.fenced or not worker.alive:
            return
        group = self._groups.get(result.id)
        if group is None or group.runner != worker.index:
            return
        result.trajectories = [self._adopt(t) for t in result.trajectories]
        self._owned(group.id).update(t.id for t in result.trajectories)
        if group.saved is not None:
            group.saved = self._with_finished(group.saved)
        group.delivered = True
        group.final = group.final or result.final
        self._deliveries[id(result)] = (worker.index, worker.generation, delivery)
        self._emit(result)

    def _accepted(self, result):
        group = self._groups.get(result.id)
        if self._tracking and group is not None and group.runner is not None:
            held = {
                id(m["traj"])
                for m in (group.saved or {"members": ()})["members"]
                if m["traj"] is not None
            }
            if any(id(t) not in held for t in result.trajectories):
                # Consumed after this worker's snapshot, which does not hold
                # it: the capture asks this worker again.
                self._stale.add(group.runner)
        info = self._deliveries.pop(id(result), None)
        if info is not None:
            worker = self._worker_by_index(info[0])
            if worker is not None and worker.alive and worker.generation == info[1]:
                worker.send("accept", info[2])

    def _released(self, group):
        for traj_id in self._ownership.pop(group.id, ()):
            self._mirrors.pop(traj_id, None)
        if group.runner is not None:
            worker = self._worker_by_index(group.runner)
            if worker is not None and worker.alive:
                worker.send("acknowledge", group.id)

    def _owned(self, group_id):
        """IDs of the trajectories mirrored for a group, released with it."""
        return self._ownership.setdefault(group_id, set())

    def _incorporate(self, worker, state):
        """Apply a worker's snapshot to the mirrors and its groups' records."""
        if _state_uses_per_row_budget(state):
            self._seen_per_row_budget = True
        self.length_history.update(state["length_history"])
        for saved in state["groups"]:
            group = self._groups.get(saved["id"])
            # A late reply can describe an earlier stage of a resubmitted id.
            if (
                group is None
                or group.runner != worker.index
                or state["placements"].get(group.id) != group.placement
            ):
                continue
            members = []
            for member in saved["members"]:
                traj = member["traj"]
                if traj is not None:
                    traj = self._mirror(traj)
                    self._owned(group.id).add(traj.id)
                members.append({**member, "traj": traj})
            group.saved = self._with_finished({**saved, "members": members})

    def _with_finished(self, saved):
        """``saved`` with members it left out (their environments could not
        resume) that have since finished and been delivered recorded done.

        Snapshots are gathered ahead of a capture (prepare_state), so the
        trainer may consume such a result before the capture, or before a
        snapshot taken earlier arrives; restore would otherwise find it
        nowhere and sample it again.
        """
        members = saved["members"]
        finished = [
            self._mirrors.get(m.get("omitted")) if m["traj"] is None else None
            for m in members
        ]
        if not any(t is not None and t.done for t in finished):
            return saved
        return {
            **saved,
            "members": [
                {**m, "traj": t} if t is not None and t.done else m
                for m, t in zip(members, finished, strict=True)
            ],
        }

    # -- checkpoints --------------------------------------------------------

    def _mirror(self, delta):
        parts = delta.pop(_DELTA)
        mirror = self._mirrors.get(delta["id"])
        if parts is None:
            # Restored and untouched in the worker: fields only.
            if mirror is None:
                raise RuntimeError("rollout worker extended an unknown trajectory")
            if not mirror.done:
                mirror.__dict__.update(delta)
            return mirror
        if not isinstance(parts, tuple):
            # Unloaded trajectory sent with its loader (e.g. unloaded by the
            # worker's spill() before the trainer mirrored this state): keep it
            # as references without reading its records into memory.
            if mirror is not None and mirror.done:
                return mirror
            if mirror is None:
                mirror = object.__new__(Trajectory)
                unload(mirror, parts, delta)
                self._mirrors[delta["id"]] = mirror
            else:
                unload(mirror, parts, delta)
            return mirror
        span_start, spans, message_start, messages = parts
        if mirror is not None and not mirror.done and unloaded(mirror) is not None:
            # A restored copy this process never loaded: keep its records on
            # disk and hold only what the worker added.
            if extend_unloaded(mirror, span_start, spans, message_start, messages) or (
                span_start is None
                and message_start is None
                and replace_unloaded(mirror, spans, messages)
            ):
                mirror.__dict__.update(delta)
                return mirror
            if unloaded(mirror) is not None:
                raise RuntimeError("rollout worker skipped trajectory spans")
        if mirror is not None and mirror.done:
            return mirror
        if mirror is None:
            if span_start or message_start:
                raise RuntimeError("rollout worker extended an unknown trajectory")
            mirror = object.__new__(Trajectory)
            mirror._spans, mirror.messages = list(spans), list(messages)
            self._mirrors[delta["id"]] = mirror
        else:
            if span_start is None:
                mirror._spans = list(spans)
            elif len(mirror._spans) >= span_start:
                mirror._spans.extend(spans[len(mirror._spans) - span_start :])
            else:
                raise RuntimeError("rollout worker skipped trajectory spans")
            if message_start is None:
                mirror.messages = list(messages)
            elif len(mirror.messages) >= message_start:
                mirror.messages.extend(messages[len(mirror.messages) - message_start :])
            else:
                raise RuntimeError("rollout worker skipped trajectory messages")
        mirror.__dict__.update(delta)
        return mirror

    async def _snapshot(self, worker, directory):
        """The worker's engine state, or None once the run failed without it."""
        while True:
            if not worker.alive and self._failure is not None:
                return worker.index, None
            if not (worker.alive and worker.ready.is_set()):
                ready = asyncio.create_task(worker.ready.wait())
                failed = asyncio.create_task(self._failed.wait())
                try:
                    await asyncio.wait(
                        (ready, failed), return_when=asyncio.FIRST_COMPLETED
                    )
                finally:
                    for task in (ready, failed):
                        task.cancel()
                continue
            self._epoch += 1
            future = asyncio.get_running_loop().create_future()
            worker.snapshots[self._epoch] = future
            worker.send("snapshot", self._epoch, directory)
            try:
                return worker.index, await future
            except _WorkerLost:
                continue

    async def prepare_state(self):
        """Gather the workers' snapshots for the next ``state_dict``.

        The gather waits on every worker and takes most of a capture. A
        trainer calls this before it takes the lock that stops its training
        for the capture: the snapshots stay valid records of their groups,
        as in a capture without it, where workers also reply at different
        times while rollouts go on.
        """
        if self._dispatcher is None:
            raise RuntimeError("use 'async with engine' before prepare_state")
        # Each reply updates the groups it holds; see _incorporate.
        # A local worker keeps the arrays it moves out of memory under the
        # trainer's run directory; one on another host would use its own disk.
        self._stale.clear()
        self._tracking = True
        await asyncio.gather(
            *(self._snapshot(w, _directory()) for w in self._iter_workers())
        )
        self._prepared = True

    async def state_dict(self):
        """Capture rollout state for a checkpoint, in the in-process engine's format."""
        if self._dispatcher is None:
            raise RuntimeError("use 'async with engine' before state_dict")
        capture = trajectory_capture.get()
        # Messages the workers wrote are held as references: the workers
        # keep the content of the rollouts they run.
        for mirror in self._mirrors.values():
            messages = mirror.__dict__.get("messages")
            if messages is not None and not mirror.done:
                release_messages(messages)
        if self._prepared:
            stale, self._stale = self._stale, set()
            targets = [
                worker
                for i in stale
                if (worker := self._worker_by_index(i)) is not None
            ]
            await asyncio.gather(*(self._snapshot(w, _directory()) for w in targets))
        else:
            await self.prepare_state()
        self._prepared = self._tracking = False
        # A group not in the latest snapshots (queued, dispatched since, or on
        # a worker lost when the run failed) keeps its previous record, or
        # restarts from reset.
        # A finished group stays until acknowledged, as in one process, so a
        # restored run can still accept, acknowledge or resubmit it.
        records = {
            group.id: {
                **(group.saved or self._fresh_record(group)),
                **({"finished": True} if group.final else {}),
            }
            for group in self._groups.values()
        }
        # Mirrors live as long as their group: a worker's next snapshot
        # extends what it already sent.
        owned = set().union(*(self._owned(g) for g in self._groups))
        self._mirrors = {i: m for i, m in self._mirrors.items() if i in owned}
        self._ownership = {g: self._ownership[g] for g in self._groups}
        saved_groups = [
            _saved(record, capture)
            for record in sorted(records.values(), key=lambda r: r["admission_order"])
        ]
        has_row_budget = self._uses_per_row_budget or any(
            "budget" in member for group in saved_groups for member in group["members"]
        )
        remaining_barrier = max(0.0, self._recovery_barrier_until - time.monotonic())
        own_barrier = self._own_recovery_barrier_seconds()
        has_own_barrier = own_barrier > 0
        barrier_seconds = max(own_barrier, remaining_barrier)
        version = (
            2 if (has_row_budget or has_own_barrier or remaining_barrier > 0) else 1
        )
        state = {
            "version": version,
            "counter": self._counter,
            "length_history": self.length_history.copy(),
            "groups": saved_groups,
            "outbox": [group_state(g, capture) for g in self._outbox],
        }
        if has_row_budget:
            state["per_row_budget"] = True
        if has_own_barrier or remaining_barrier > 0:
            state["recovery_barrier_seconds"] = barrier_seconds
            state["clean_shutdown"] = (
                bool(self._clean_shutdown_complete) and remaining_barrier <= 0
                if has_own_barrier
                else False
            )
        return state

    def _fresh_record(self, group):
        from .engine import _group_seed

        base = _group_seed(self.seed, group.index)
        return {
            "id": group.id,
            "row": encode_state(group.row),
            "members": [
                {
                    "seed": (base + i) % (2**31),
                    "traj": None,
                    "recoverable": True,
                    "env_state": None,
                    "cause": None,
                }
                for i in range(group.size)
            ],
            "completion": vars(group.completion),
            "priority": group.priority,
            "admission_order": group.admission_order,
            "elapsed": 0.0,
            "quorum_elapsed": None,
            "quorum_tokens": [],
            "emitted": [],
            "closed": False,
            "finished": False,
        }

    def load_state_dict(
        self,
        state,
        *,
        restart_pinned_trajectories=False,
        trajectories=None,
        rerun_priority=None,
    ):
        """Restore saved rollout state, written with any worker count.

        Same contract as ``RolloutEngine.load_state_dict``; groups resume in
        whichever worker has room.
        """
        trajectories = {} if trajectories is None else trajectories
        if state["version"] not in (1, 2) or self._groups:
            raise ValueError(
                "restore requires a fresh engine and supported state version"
            )
        if _state_uses_per_row_budget(state):
            self._seen_per_row_budget = True
        barrier_seconds = _recovery_barrier_seconds(state)
        if barrier_seconds > 0:
            wait_seconds = max(self._own_recovery_barrier_seconds(), barrier_seconds)
            self._recovery_barrier_until = max(
                self._recovery_barrier_until,
                time.monotonic() + wait_seconds,
            )
            if self._dispatcher is not None:
                self._ensure_recovery_barrier_task()
        self._on_load_state_dict(state)
        self._counter = state["counter"]
        self.length_history = dict(state["length_history"])
        for worker in self._iter_workers():
            if worker.alive:
                worker.send("history", dict(self.length_history))
        for saved in state.get("outbox", []):
            result = group_from_state(saved, trajectories)
            result.trajectories = [self._adopt(t) for t in result.trajectories]
            self._owned(result.id).update(t.id for t in result.trajectories)
            self._emit(result)
        completed_ids = {g["id"] for g in state.get("outbox", []) if g["final"]}
        returned = {t.id: t for r in self._outbox for t in r.trajectories}
        groups, rerun = self._prototype._restore_groups(
            state["groups"],
            completed_ids=completed_ids,
            returned=returned,
            restart_pinned_trajectories=restart_pinned_trajectories,
            trajectories=trajectories,
            rerun_priority=rerun_priority,
        )
        for restored in groups:
            for member in restored.members:
                if member.traj is not None:
                    member.traj = self._adopt(member.traj)
                    self._owned(restored.id).add(member.traj.id)
            group = _RunnerGroup(
                restored.id,
                restored.row,
                len(restored.members),
                restored.completion,
                restored.priority,
                restored.admission_order,
                None,
                saved=_record(restored),
                delivered=bool(restored.emitted) or restored.finished,
                final=restored.finished,
            )
            self._groups[group.id] = group
            if not group.final:
                self._push(group)
        self._dispatch()
        return rerun

    # -- progress -----------------------------------------------------------

    def sampling_metrics(self):
        """Sampling counters summed over the workers."""
        workers = self._iter_workers()
        totals = dict(self._retired_sampling)
        for key in _GAUGES:
            totals[key] = 0
        for worker in workers:
            sampling = worker.metrics.get("sampling", {})
            for key in (*_CUMULATIVE, *_GAUGES):
                totals[key] += sampling.get(key, 0)
        schedule = self.schedule
        totals.update(
            {
                "max_sample_requests": self._total_sample_request_limit(),
                "max_rpc_workers": schedule.max_rpc_workers * len(workers),
                "max_batch": schedule.max_batch,
                "max_batch_bytes": schedule.max_batch_bytes,
                "elapsed_seconds": time.monotonic() - self._started_at
                if self._started_at
                else 0.0,
            }
        )
        return totals

    async def unload_running(self, store):
        """After a save commits, drop the copies of running rollouts whose
        content all has references: the workers' later additions extend them
        unloaded (``_mirror``), as for restored copies, so what this process
        holds of a running rollout is what it added since the last save.
        Returns how many it dropped.

        It yields to the event loop every ``_UNLOAD_BATCH`` copies: the first
        save of a run unloads every running copy at once. Each copy is
        unloaded in one go, and a worker's delta between two copies extends
        whichever form a copy is in."""
        dropped = 0
        for count, mirror in enumerate(list(self._mirrors.values()), 1):
            if not mirror.done and unloaded(mirror) is None:
                dropped += store.unload(mirror, finished=False)
            if count % _UNLOAD_BATCH == 0:
                await asyncio.sleep(0)
        return dropped

    def loaded_running(self):
        """How many running rollouts' copies hold their spans and messages."""
        return sum(
            1
            for mirror in self._mirrors.values()
            if not mirror.done and unloaded(mirror) is None
        )

    def worker_progress_details(self):
        """What each live worker's engine added to its last progress report
        (RolloutEngine.progress_details), in worker order; None for a worker
        that has not reported or adds nothing."""
        return [worker.details for worker in self._iter_workers()]

    def progress(self):
        """Rollout and environment activity summed over the workers."""
        workers = self._iter_workers()
        environment = copy.deepcopy(self._retired_activities)
        for worker in workers:
            for name, entry in worker.metrics.get("environment", {}).items():
                total = environment.setdefault(
                    name, {"calls": 0, "active": 0, "seconds": 0.0}
                )
                for key in ("calls", "active", "seconds"):
                    total[key] += entry[key]
        return {
            "running": self._dispatcher is not None,
            "groups": len(self._groups),
            "finished_groups": len({g.id for g in self._outbox if g.final}),
            "sampling": self.sampling_metrics() if self._started_at else {},
            "environment": environment,
            "workers": {
                str(worker.index): {
                    "alive": float(worker.alive),
                    "groups": float(worker.metrics.get("groups", 0)),
                    "restarts": float(worker.restarts),
                }
                for worker in workers
            },
        }
