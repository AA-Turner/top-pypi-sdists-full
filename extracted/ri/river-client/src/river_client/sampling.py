"""Batched sampling admission and shared, bounded completion transport."""

from __future__ import annotations

import asyncio
import heapq
import itertools
import math
import os
import time
import uuid
import warnings
from collections.abc import AsyncIterator, Callable
from concurrent.futures import Executor
from dataclasses import dataclass
from functools import partial
from typing import Any

import grpc

from . import _subscription
from ._proto import pb2, pb2_grpc
from .types import RiverConnectionError, RiverError, RiverTimeoutError, Sample

MAX_SAMPLING_BATCH = 128
# Default ceiling on concurrent result snapshots: 64 x 128 = 8,192 handles
# polled per sweep. Streams open only for handles that are due.
MAX_POLL_RPCS = 64
# Per-stream HTTP/2 read-ahead before gRPC's bandwidth-delay probe grows it:
# several typical results (0.3-1 MB with top-k logprobs) in one round trip.
STREAM_WINDOW_BYTES = 4 << 20
# gRPC reads channel arguments as C ints.
_MAX_STREAM_WINDOW_BYTES = 2**31 - 1
_STREAMS_PER_CONNECTION = 8
# SubmitSamplingBatch calls a collector keeps in flight per connection, and
# the connections it spreads them over. Calls past a connection's HTTP/2
# stream limit (200 on River's api-server) would wait inside the channel,
# and that wait would count against their deadline; the server's own
# capacity is its database pool, which more calls only queue on. Each
# connection is its own TCP connection, which a ClusterIP service gives to
# one api-server replica, so two reach both of a two-replica service.
_SUBMITS_PER_CONNECTION = 32
_SUBMIT_CONNECTIONS = 2
# One submission attempt's deadline, from when its call goes out: an
# admission under load takes up to about 20 s.
_SUBMIT_ATTEMPT_TIMEOUT = 90.0
# Results a stream has read and handed to the executor but not yet settled.
_DECODE_AHEAD = 2
# Pushed results decoding at once; received bytes waiting are bounded by credit.
_DECODE_SLOTS = 8
# Default byte credit for pushed results: twice the 1 GB a 500 results/s run
# of 10 MB results keeps in flight at a 200 ms round trip. Never derived from
# system memory; lower it explicitly on a small machine.
RESULT_CREDIT_BYTES = 2 << 30
# How long closing waits for subscriptions to send their acknowledgements.
_DRAIN_SECONDS = 2.0
# The scheduler sleeps until the next handle falls due, at least _MIN_WAKE so
# handles falling due together share a sweep, and at most _MAX_WAKE.
_MIN_WAKE = 0.01
_MAX_WAKE = 0.05


@dataclass(frozen=True)
class TransportOptions:
    """How a client receives sampling results.

    Applies wherever results arrive through a ``SamplingResultCollector``:
    ``PendingSamplingBatch.as_completed`` and the RL rollout engine. Pass it
    as ``Client(transport=...)``; every session, model and RL engine of that
    client uses it. ``sample()`` and ``submit_sample()`` wait on one unary
    call per request over the client's shared channel, which these limits do
    not change.

    The defaults assume a client with the memory and bandwidth to take every
    finished result at once, and nothing here is sized from the machine.
    Lower a limit only on a client that cannot afford that: memory peaks near
    streams x (``stream_window_bytes`` + 2 results).

    Attributes:
        max_poll_rpcs: Most concurrent result-retrieval streams. ``None``
            opens enough for one sweep to ask after every outstanding
            result: up to 64 for ``as_completed``; the RL engine uses
            ``ceil(max_sample_requests / 128)`` clamped to 4..64.
        stream_window_bytes: Per-stream HTTP/2 read-ahead, 4 MiB.
        result_credit_bytes: Byte budget for results pushed by servers that
            advertise ``sampling_result_subscription_v1``, received and not
            yet decoded, across every subscription: 2 GiB. The RL engine
            raises it to eight of the largest result its caps allow per
            subscription, with a warning.
    """

    max_poll_rpcs: int | None = None
    stream_window_bytes: int = STREAM_WINDOW_BYTES
    result_credit_bytes: int = RESULT_CREDIT_BYTES

    def __post_init__(self):
        if self.max_poll_rpcs is not None and (
            type(self.max_poll_rpcs) is not int or self.max_poll_rpcs < 1
        ):
            raise ValueError("max_poll_rpcs must be a positive integer or None")
        if (
            type(self.stream_window_bytes) is not int
            or not 0 < self.stream_window_bytes <= _MAX_STREAM_WINDOW_BYTES
        ):
            raise ValueError(
                f"stream_window_bytes must be an integer in 1..{_MAX_STREAM_WINDOW_BYTES}"
            )
        if type(self.result_credit_bytes) is not int or self.result_credit_bytes < 1:
            raise ValueError("result_credit_bytes must be a positive integer")

    def poll_rpc_limit(self, outstanding: int | None = None) -> int:
        """Stream limit for a caller with at most ``outstanding`` results."""
        if self.max_poll_rpcs is not None:
            return self.max_poll_rpcs
        if outstanding is None:
            return MAX_POLL_RPCS
        return min(MAX_POLL_RPCS, max(4, -(-outstanding // MAX_SAMPLING_BATCH)))


def _submission_request(
    source,
    *,
    timeout: float,
    idempotency_key: str | None = None,
    pinned_policy_id: str | None = None,
    policy_selection: str = "ordered",
    retained_kv_groups: list[str] | None = None,
    kv_cache_policy: dict | None = None,
    envelope: pb2.SubmitSamplingBatchRequest | None = None,
) -> pb2.SubmitSamplingBatchRequest:
    """Build and validate the envelope shared by both sampling transports.

    ``envelope`` is an otherwise empty request that already holds ``source``;
    it is completed in place rather than copying the source into a new one.
    """
    if not math.isfinite(timeout) or not 0 < timeout <= 24 * 3600:
        raise ValueError("sampling timeout must be positive and at most 24 hours")
    field = {
        pb2.SampleFromTrainingRequest: "training",
        pb2.InferenceGenerateRequest: "base",
        pb2.SampleFromCheckpointRequest: "checkpoint",
    }[type(source)]
    if not 1 <= len(source.prompts) <= MAX_SAMPLING_BATCH:
        raise ValueError(
            f"submit_sampling_batch accepts 1..{MAX_SAMPLING_BATCH} samples"
        )
    selections = {
        "ordered": pb2.SAMPLING_POLICY_SELECTION_ORDERED,
        "latest_snapshot": pb2.SAMPLING_POLICY_SELECTION_LATEST_SNAPSHOT,
    }
    if policy_selection not in selections:
        raise ValueError("policy_selection must be ordered or latest_snapshot")
    if policy_selection == "latest_snapshot" and (
        field != "training" or pinned_policy_id
    ):
        raise ValueError(
            "latest_snapshot requires a training source and no explicit policy pin"
        )
    if kv_cache_policy is not None and retained_kv_groups is None:
        raise ValueError("kv_cache_policy requires retained_kv_groups")
    if retained_kv_groups is not None:
        if (
            kv_cache_policy is None
            or field != "training"
            or pinned_policy_id
            or len(retained_kv_groups) != len(source.prompts)
        ):
            raise ValueError(
                "retained_kv_groups requires a bounded kv_cache_policy, one group per training prompt, and no pinned_policy_id"
            )
        retained_kv_groups = [str(uuid.UUID(group)) for group in retained_kv_groups]
    key = uuid.uuid4() if idempotency_key is None else uuid.UUID(idempotency_key)
    header = pb2.SubmitSamplingBatchRequest(
        idempotency_key=str(key),
        pinned_policy_id=pinned_policy_id or "",
        policy_selection=selections[policy_selection],
        retained_kv_groups=retained_kv_groups or [],
        kv_cache_policy=None
        if kv_cache_policy is None
        else pb2.KvCachePolicy(**kv_cache_policy),
    )
    if envelope is None:
        request = pb2.SubmitSamplingBatchRequest(**{field: source})
    elif envelope.WhichOneof("source") != field:
        raise ValueError("envelope must already hold the sampling source")
    else:
        request = envelope
    request.MergeFrom(header)
    from .client import _GRPC_MAX_MESSAGE_SIZE_BYTES

    if request.ByteSize() > _GRPC_MAX_MESSAGE_SIZE_BYTES:
        raise ValueError(
            "Sampling submission exceeds the message limit; reduce the batch size"
        )
    return request


def _acknowledged_ids(response, request):
    ids = tuple(response.request_ids)
    source = getattr(request, request.WhichOneof("source"))
    if (
        len(ids) != len(source.prompts)
        or len(set(ids)) != len(ids)
        or any(not id for id in ids)
    ):
        raise RiverError("Invalid sampling batch acknowledgement")
    return ids


_SUBMISSION_RETRY_CODES = {
    "UNAVAILABLE",
    "DEADLINE_EXCEEDED",
    "ABORTED",
    "RESOURCE_EXHAUSTED",
}


def submit_batch(session, source, *, timeout, **kwargs) -> tuple[str, ...]:
    """Retry the same immutable admission envelope, including a lost ack."""
    request = _submission_request(source, timeout=timeout, **kwargs)
    deadline = time.monotonic() + timeout
    delay = 0.5
    while True:
        session._check_heartbeat_health()
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise RiverTimeoutError("Sampling submission timed out")
        try:
            if (
                request.policy_selection
                == pb2.SAMPLING_POLICY_SELECTION_LATEST_SNAPSHOT
            ):
                session._require_latest_snapshot_sampling()
            response = session._client._rpc(
                lambda remaining=remaining: session._live_stub.SubmitSamplingBatch(
                    request,
                    metadata=session._live_metadata,
                    timeout=min(30.0, remaining),
                ),
                context="Submitting independent samples",
            )
            return _acknowledged_ids(response, request)
        except RiverConnectionError as error:
            if (
                not session._client._enable_retries
                or error.status_code not in _SUBMISSION_RETRY_CODES
            ):
                raise
            time.sleep(min(delay, max(0.0, deadline - time.monotonic())))
            delay = min(5.0, delay * 2)


@dataclass(frozen=True)
class SamplingCompletion:
    """One sample or failure, identified in the original prompt/sample grid."""

    prompt_index: int
    sample_index: int
    request_id: str
    sample: Sample | None = None
    error: Exception | None = None


@dataclass
class PendingSamplingBatch:
    """Independent operations accepted together; results arrive in completion order.

    ``as_completed`` reports failures per sample. Cancelling local waiting does
    not cancel accepted server operations. Retain request_ids to retrieve them.
    """

    request_ids: tuple[str, ...]
    _session: Any
    _deadline: float
    _parse_result: Callable[[int, Any], Sample]
    _num_samples: int
    _model_id: str | None = None
    _poll_interval: float = 0.1

    async def as_completed(
        self,
        *,
        executor: Executor | None = None,
        collector: SamplingResultCollector | None = None,
    ) -> AsyncIterator[SamplingCompletion]:
        """Consume independently; share a collector across concurrent batches."""
        owned = collector is None
        if collector is None:
            # Uses the client's TransportOptions, adopted on registration.
            collector = SamplingResultCollector(executor=executor)
        indices = {
            future: index for index, future in enumerate(collector.register(self))
        }
        remaining = set(indices)

        def completion(future):
            index = indices.pop(future)
            try:
                sample, error = future.result(), None
            except Exception as exc:
                sample, error = None, exc
            return SamplingCompletion(
                index // self._num_samples,
                index % self._num_samples,
                self.request_ids[index],
                sample,
                error,
            )

        try:
            while remaining:
                done, remaining = await asyncio.wait(
                    remaining, return_when=asyncio.FIRST_COMPLETED
                )
                while done:
                    yield completion(done.pop())
        finally:
            for future in indices:
                if not future.done():
                    future.cancel()
                elif not future.cancelled():
                    future.exception()  # consume failures if the iterator closed early
            collector.wake()
            if owned:
                await collector.aclose()


def _retrieval_error(error) -> RiverConnectionError:
    """A per-handle retrieval error as the exception the poller raises."""
    code = next(
        (code.name for code in grpc.StatusCode if code.value[0] == error.code),
        "UNKNOWN",
    )
    return RiverConnectionError(error.message, status_code=code)


# A key whose server capability is being checked: its handles wait.
_PROBING = object()


@dataclass
class _Connection:
    channel: Any
    stub: Any
    streams: int = 0
    submits: int = 0  # SubmitSamplingBatch calls in flight


@dataclass
class _Entry:
    batch: PendingSamplingBatch
    index: int
    future: asyncio.Future
    # Registration order breaks ties between handles due at the same time.
    order: int = 0
    next_poll: float = 0.0
    busy: bool = False
    retries: int = 0
    delay: float = 0.5
    # Pushed by a subscription stream unless that stream is polling.
    shard: Any = None
    # The server does not push it (too large), or its transfer was aborted
    # twice: poll it.
    poll_only: bool = False
    aborts: int = 0


RESULT_TRANSPORT_ENV = "RIVER_SAMPLING_RESULT_TRANSPORT"


def result_transport(value: str | None = None) -> str:
    """The result transport: ``value``, else ``RIVER_SAMPLING_RESULT_TRANSPORT``,
    else ``auto``. ``auto`` subscribes where the server supports it and polls
    elsewhere; ``poll`` never subscribes. ``stream`` (subscribe without asking
    the server) exists for tests."""
    if value is None:
        value = os.environ.get(RESULT_TRANSPORT_ENV, "").strip().lower() or "auto"
        if value not in ("auto", "poll"):
            raise ValueError(f'{RESULT_TRANSPORT_ENV} must be "auto" or "poll"')
    elif value not in ("auto", "stream", "poll"):
        raise ValueError('transport must be "auto", "stream" or "poll"')
    return value


class SamplingResultCollector:
    """Coalesce result snapshots across batches on one event loop.

    Each snapshot is a short stream querying up to 128 handles, and one opens
    for every 128 handles due for a poll, up to max_poll_rpcs at once, so by
    default every outstanding handle is asked after in one sweep. Streams
    spread over connections of at most eight streams each. Each stream reads
    on while the result before it decodes on the executor.
    Channels are owned by this collector; executors are caller-owned and only
    run preparation, decoding, and synchronous hooks, never sampling RPC waits.

    Limits come from ``options``; without them the collector uses the
    ``TransportOptions`` of the client whose batch it serves first. The
    defaults assume a client with the memory and bandwidth to take every
    finished result at once. Each stream buffers up to stream_window_bytes
    gRPC has received but the collector has not read (gRPC's bandwidth probe
    may grow this on a fast link, within its memory quota) and up to two
    results waiting on the executor, so memory peaks near max_poll_rpcs x
    (window + 2 results): 64 x (4 MiB + 2 x 10 MB) is about 1.5 GB for
    10 MB results at 32k generated tokens, about 0.3 GB for 0.6 MB results.
    Lower max_poll_rpcs, or stream_window_bytes, only on a client that cannot
    afford that.

    Against a server advertising ``sampling_result_subscription_v1``,
    results are pushed over ``subscription_streams`` subscriptions per
    session instead (by default derived from the outstanding handles), each
    on its own connection, and ``TransportOptions.result_credit_bytes``
    bounds received, undecoded bytes across all of them. Polling remains for
    older servers, for a stream the server cannot serve (for a minute), and
    for results the server does not push. ``transport`` defaults to
    ``RIVER_SAMPLING_RESULT_TRANSPORT`` (``auto``); ``poll`` never
    subscribes, for debugging.

    ``max_poll_rpcs`` and ``stream_window_bytes`` keywords are deprecated
    (river-client 0.23.0) and will be removed in a future release; pass
    ``options=TransportOptions(...)``.
    """

    def __init__(
        self,
        *,
        executor: Executor | None = None,
        options: TransportOptions | None = None,
        max_poll_rpcs: int | None = None,
        stream_window_bytes: int | None = None,
        transport: str | None = None,
        subscription_streams: int | None = None,
    ):
        legacy = {
            name: value
            for name, value in (
                ("max_poll_rpcs", max_poll_rpcs),
                ("stream_window_bytes", stream_window_bytes),
            )
            if value is not None
        }
        if legacy:
            if options is not None:
                raise ValueError(
                    "pass transport limits in options, not also as keywords"
                )
            warnings.warn(
                "SamplingResultCollector(max_poll_rpcs=..., stream_window_bytes=...) "
                "is deprecated and will be removed in a future river-client "
                "release; use options=river_client.TransportOptions(...).",
                FutureWarning,
                stacklevel=2,
            )
            options = TransportOptions(**legacy)
        if options is not None and not isinstance(options, TransportOptions):
            raise TypeError("options must be a TransportOptions or None")
        self.executor = executor
        self._options = options
        self.transport = result_transport(transport)
        if subscription_streams is not None and (
            type(subscription_streams) is not int or subscription_streams < 1
        ):
            raise ValueError("subscription_streams must be a positive integer")
        self.subscription_streams = subscription_streams
        # Sized from the options; adopted options resize it before any
        # subscription exists.
        self._credit = _subscription.CreditAllocator(self.options.result_credit_bytes)
        # (session, model_id) -> a subscription group, _PROBING, or None
        # (poll) with the time to probe again.
        self._groups: dict[tuple, Any] = {}
        self._decoding: set[asyncio.Task] = set()
        self._decode_slots = asyncio.Semaphore(_DECODE_SLOTS)
        self.pushed_results = 0
        self.pushed_bytes = 0
        self.not_pushed = 0
        self.duplicate_results = 0
        self.subscription_streams_opened = 0
        self.subscription_reconnects = 0
        self.subscription_fallbacks = 0
        # SubmitSamplingBatch calls made, those that hit their deadline, and
        # the time submissions waited for a free call slot.
        self.submit_attempts = 0
        self.submit_attempt_timeouts = 0
        self.submit_wait_seconds = 0.0
        self._submit_freed = asyncio.Event()
        # grpc.aio channels belong to the event loop that made them.
        self._loop = None
        self._connections: dict[Any, list[_Connection]] = {}
        self._latest_snapshot_capable = set()
        # Pending handles. A handle leaves when its future completes.
        self._entries: dict[str, _Entry] = {}
        # Every pending handle not in a snapshot, as (next_poll, order, id),
        # so a sweep reads only the handles that are due. Handles that
        # completed while waiting here are dropped when they surface; the
        # heap holds no reference to their batches meanwhile.
        self._idle: list[tuple[float, int, str]] = []
        self._order = itertools.count()
        # No pending handle's deadline is earlier than this.
        self._expire_at = math.inf
        self._event = asyncio.Event()
        self._task = None
        self._probes: set[asyncio.Task] = set()
        self._subscription_channels: dict[Any, Any] = {}
        self._closed = False
        self.snapshot_rpcs = 0
        self.polled_handles = 0

    @property
    def options(self) -> TransportOptions:
        return TransportOptions() if self._options is None else self._options

    @property
    def max_poll_rpcs(self) -> int:
        return self.options.poll_rpc_limit()

    @property
    def stream_window_bytes(self) -> int:
        return self.options.stream_window_bytes

    def _adopt(self, session):
        """Without explicit options, use those of the first client served."""
        if self._options is None:
            self._options = session._client.transport
            self._credit.budget = self._options.result_credit_bytes

    def _connection(self, session, *, stream=False) -> _Connection:
        """Submissions use a client's first connection; a snapshot the least busy.

        Each connection is its own channel with a local subchannel pool, so it
        owns a TCP connection instead of sharing one by target.
        """
        if self._closed:
            raise RuntimeError("sampling collector is closed")
        self._check_loop()
        self._adopt(session)
        connections = self._connections.setdefault(session._client, [])
        if stream and connections:
            least = min(connections, key=lambda connection: connection.streams)
            if least.streams < _STREAMS_PER_CONNECTION:
                return least
        elif connections:
            return connections[0]
        return self._new_connection(session)

    def _check_loop(self):
        """grpc.aio channels are not thread-safe and belong to the event loop
        that opened them: refuse any other."""
        loop = asyncio.get_running_loop()
        if self._loop is None:
            self._loop = loop
        elif loop is not self._loop:
            raise RuntimeError(
                "a sampling collector's connections belong to the event loop "
                "that opened them; use one collector per event loop"
            )

    def _new_connection(self, session) -> _Connection:
        self._check_loop()
        connections = self._connections.setdefault(session._client, [])
        channel = session._client._new_async_channel(
            (
                ("grpc.use_local_subchannel_pool", 1),
                ("grpc.http2.lookahead_bytes", self.stream_window_bytes),
            )
        )
        connections.append(_Connection(channel, pb2_grpc.RiverServiceStub(channel)))
        return connections[-1]

    async def submit(self, session, source, *, timeout, **kwargs):
        request = _submission_request(source, timeout=timeout, **kwargs)
        return await self._submit(session, request, timeout=timeout)

    async def _submit_slot(self, session, deadline) -> _Connection:
        """A connection with a free submission call slot, waiting for one
        while every connection the collector submits on is full, until the
        submission's ``deadline`` (``time.monotonic()``)."""
        self._connection(session)
        while True:
            connections = self._connections[session._client]
            free = [
                c
                for c in connections[:_SUBMIT_CONNECTIONS]
                if c.submits < _SUBMITS_PER_CONNECTION
            ]
            if free:
                connection = min(free, key=lambda c: c.submits)
            elif len(connections) < _SUBMIT_CONNECTIONS:
                connection = self._new_connection(session)
            else:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RiverTimeoutError("Sampling submission timed out")
                self._submit_freed.clear()
                try:
                    await asyncio.wait_for(self._submit_freed.wait(), remaining)
                except TimeoutError:
                    raise RiverTimeoutError(
                        "Sampling submission timed out waiting for a call slot"
                    ) from None
                continue
            connection.submits += 1
            return connection

    def _release_submit_slot(self, connection):
        connection.submits -= 1
        self._submit_freed.set()

    async def _submit(self, session, request, *, timeout):
        """Submit a built envelope, retrying it unchanged.

        Each attempt first takes a call slot (_SUBMITS_PER_CONNECTION), so it
        never queues inside the channel, and its deadline starts once it has
        one.
        """
        deadline = time.monotonic() + timeout
        delay = 0.5
        while True:
            session._check_heartbeat_health()
            waited = time.monotonic()
            try:
                connection = await self._submit_slot(session, deadline)
            finally:
                self.submit_wait_seconds += time.monotonic() - waited
            stub = connection.stub
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self._release_submit_slot(connection)
                raise RiverTimeoutError("Sampling submission timed out")
            try:
                if (
                    request.policy_selection
                    == pb2.SAMPLING_POLICY_SELECTION_LATEST_SNAPSHOT
                    and stub not in self._latest_snapshot_capable
                ):
                    capabilities = await stub.GetServerCapabilities(
                        pb2.GetServerCapabilitiesRequest(),
                        metadata=session._live_metadata,
                        timeout=min(30.0, remaining),
                    )
                    if "sampling_latest_snapshot_v1" not in capabilities.features:
                        raise RiverError("Server requires sampling_latest_snapshot_v1")
                    self._latest_snapshot_capable.add(stub)
                    continue  # Recompute the remaining deadline after negotiation.
                self.submit_attempts += 1
                response = await stub.SubmitSamplingBatch(
                    request,
                    metadata=session._live_metadata,
                    timeout=min(_SUBMIT_ATTEMPT_TIMEOUT, remaining),
                )
                return _acknowledged_ids(response, request)
            except grpc.RpcError as error:
                failure = RiverConnectionError.from_grpc_error(
                    error, "Submitting independent samples"
                )
            except RiverConnectionError as error:
                failure = error
            except (RiverError, asyncio.CancelledError):
                raise
            except Exception as error:  # noqa: BLE001 - the transport's own failure
                # Anything else the call raises is a failure of this one
                # submission, never of its caller's other work.
                raise RiverConnectionError(
                    f"Submitting independent samples: {type(error).__name__}: {error}",
                    status_code="INTERNAL",
                    original_error=error,
                ) from error
            finally:
                self._release_submit_slot(connection)
            if failure.status_code == "DEADLINE_EXCEEDED":
                self.submit_attempt_timeouts += 1
            if (
                not session._client._enable_retries
                or failure.status_code not in _SUBMISSION_RETRY_CODES
            ):
                raise failure from None
            await asyncio.sleep(min(delay, max(0.0, deadline - time.monotonic())))
            delay = min(5.0, delay * 2)

    def register(self, batch: PendingSamplingBatch) -> list[asyncio.Future]:
        if self._closed:
            raise RuntimeError("sampling collector is closed")
        if any(id in self._entries for id in batch.request_ids):
            raise ValueError("sample already registered with this collector")
        self._adopt(batch._session)
        loop = asyncio.get_running_loop()
        futures = []
        group = self._groups.get((batch._session, batch._model_id))
        for index, id in enumerate(batch.request_ids):
            future = loop.create_future()
            futures.append(future)
            entry = self._entries[id] = _Entry(
                batch, index, future, order=next(self._order)
            )
            future.add_done_callback(partial(self._discard, id))
            if isinstance(group, _subscription._Group):
                self._join(group, id, entry)
            else:
                heapq.heappush(self._idle, (entry.next_poll, entry.order, id))
        self._expire_at = min(self._expire_at, batch._deadline)
        if self._task is None:
            self._task = asyncio.create_task(self._run())
        self.wake()
        return futures

    def wake(self):
        self._event.set()

    @property
    def credit_wait_seconds(self) -> float:
        return self._credit.credit_wait_seconds

    @property
    def credit_budget_bytes(self) -> int:
        return self._credit.budget

    def _subscription_channel(self, shard):
        """A channel of the shard's own, so each subscription has its own TCP
        connection and window. A closing collector may still open one to
        deliver acknowledgements; `aclose` closes them all."""
        channel = self._subscription_channels.get(shard)
        if channel is None:
            # Uncompressed: the server refuses compressed subscriptions.
            channel = shard.group.session._client._new_async_channel(
                (("grpc.use_local_subchannel_pool", 1),), compression=False
            )
            self._subscription_channels[shard] = channel
        return channel

    def _join(self, group, id, entry) -> None:
        shard = group.shard_for(id)
        entry.shard = shard
        shard.members[id] = entry
        shard.event.set()
        if shard.polling(time.monotonic()):
            self._requeue(id, entry)

    def _route(self, key, now) -> Any:
        """The subscription group for a key, starting a probe when unknown."""
        state = self._groups.get(key)
        if isinstance(state, _subscription._Group) or state is _PROBING:
            return state
        if self.transport == "poll" or (state is not None and now < state):
            return None
        self._groups[key] = _PROBING
        task = asyncio.create_task(self._probe(key))
        self._probes.add(task)
        task.add_done_callback(self._probes.discard)
        return _PROBING

    async def _probe(self, key) -> None:
        session, model_id = key
        supported = self.transport == "stream"
        if not supported:
            try:
                capabilities = await self._connection(
                    session
                ).stub.GetServerCapabilities(
                    pb2.GetServerCapabilitiesRequest(),
                    metadata=session._live_metadata,
                    timeout=30.0,
                )
                supported = _subscription.FEATURE in capabilities.features
            except Exception:  # noqa: BLE001 - any failure means poll for now
                # Poll for now; ask again later.
                self._groups[key] = time.monotonic() + 60.0
                self._requeue_key(key)
                return
        if not supported:
            # An older server: poll for this collector's life.
            self._groups[key] = float("inf")
            self._requeue_key(key)
            return
        shards = self.subscription_streams or _subscription.default_shards(
            len(self._entries)
        )
        group = _subscription._Group(session, model_id, shards)
        self._groups[key] = group
        self._credit.shards.extend(group.shards)
        for id, entry in self._entries.items():
            if (entry.batch._session, entry.batch._model_id) == key:
                self._join(group, id, entry)
        for shard in group.shards:
            shard.task = asyncio.create_task(_subscription.run_shard(self, shard))
        self.wake()

    def _discard(self, id, future):
        entry = self._entries.get(id)
        if entry is not None and entry.future is future:
            del self._entries[id]

    def _requeue(self, id, entry) -> None:
        """Put a handle a subscription no longer delivers back in the poll
        queue. A fresh order makes any older queue item for it stale."""
        if entry.future.done() or entry.busy or self._entries.get(id) is not entry:
            return
        entry.order = next(self._order)
        heapq.heappush(self._idle, (entry.next_poll, entry.order, id))
        self.wake()

    def _requeue_key(self, key) -> None:
        """Requeue a session's handles once its probe settles on polling."""
        for id, entry in list(self._entries.items()):
            if (entry.batch._session, entry.batch._model_id) == key:
                self._requeue(id, entry)

    async def aclose(self):
        self._closed = True
        # Let subscriptions send their last acknowledgements and end cleanly,
        # so the server can expire delivered results early.
        shards = [
            shard
            for group in self._groups.values()
            if isinstance(group, _subscription._Group)
            for shard in group.shards
            if shard.task is not None
        ]
        for shard in shards:
            shard.finish()
        if shards:
            await asyncio.wait([shard.task for shard in shards], timeout=_DRAIN_SECONDS)
        tasks = [*self._probes, *self._decoding, *(shard.task for shard in shards)]
        if self._task is not None:
            tasks.append(self._task)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        self._groups.clear()
        await asyncio.gather(
            *(channel.close() for channel in self._subscription_channels.values())
        )
        self._subscription_channels.clear()
        for entry in list(self._entries.values()):
            entry.future.cancel()
        self._entries.clear()
        self._idle.clear()
        await asyncio.gather(
            *(
                connection.channel.close()
                for connections in self._connections.values()
                for connection in connections
            )
        )
        self._connections.clear()
        self._latest_snapshot_capable.clear()

    async def _run(self):
        active = set()
        try:
            while True:
                self._event.clear()
                active = {task for task in active if not task.done()}
                self._poll_due(active)
                try:
                    await asyncio.wait_for(self._event.wait(), self._sleep(active))
                except TimeoutError:
                    pass
        finally:
            for task in active:
                task.cancel()
            await asyncio.gather(*active, return_exceptions=True)

    def _sleep(self, active) -> float:
        wake = self._expire_at
        if self._idle and len(active) < self.max_poll_rpcs:
            wake = min(wake, self._idle[0][0])
        return min(_MAX_WAKE, max(_MIN_WAKE, wake - time.monotonic()))

    def _expire(self, now):
        """Fail every handle past its deadline, polled or not."""
        self._expire_at = math.inf
        for id, entry in list(self._entries.items()):
            if entry.future.done():
                del self._entries[id]
            elif now >= entry.batch._deadline:
                entry.future.set_exception(
                    RiverTimeoutError("Sampling timed out", request_id=id)
                )
                del self._entries[id]
            else:
                self._expire_at = min(self._expire_at, entry.batch._deadline)

    def _poll_due(self, active):
        # Scheduling locals must not retain completed futures across RPC waits.
        now = time.monotonic()
        if now >= self._expire_at:
            self._expire(now)
        if len(active) >= self.max_poll_rpcs:
            return
        # Due handles in next_poll order, so due retries cannot starve samples
        # that have never been polled, even when a slow snapshot outlasts the
        # polling interval.
        due = []
        while self._idle and self._idle[0][0] <= now:
            item = heapq.heappop(self._idle)
            entry = self._entries.get(item[2])
            if (
                entry is None
                or entry.order != item[1]
                or entry.future.done()
                or entry.busy
            ):
                continue
            key = (entry.batch._session, entry.batch._model_id)
            if not entry.poll_only and self._pushed(key, entry, now):
                # A subscription delivers it: it leaves the poll queue until
                # something hands it back (_requeue).
                continue
            due.append((item, entry))
        eligible: dict[tuple, dict[str, _Entry]] = {}
        for (_, _, id), entry in due:
            key = (entry.batch._session, entry.batch._model_id)
            eligible.setdefault(key, {})[id] = entry
        for entries in eligible.values():
            items = list(entries.items())
            for start in range(0, len(items), MAX_SAMPLING_BATCH):
                if len(active) >= self.max_poll_rpcs:
                    break
                chunk = dict(items[start : start + MAX_SAMPLING_BATCH])
                for entry in chunk.values():
                    entry.busy = True
                task = asyncio.create_task(self._snapshot(chunk))
                task.add_done_callback(lambda completed: self.wake())
                active.add(task)
        for item, entry in due:
            if not entry.busy:
                heapq.heappush(self._idle, item)

    def _pushed(self, key, entry, now) -> bool:
        """Whether a subscription delivers this entry rather than a poll."""
        if entry.shard is not None:
            return not entry.shard.polling(now)
        return self._route(key, now) is _PROBING

    async def _snapshot(self, entries: dict[str, _Entry]):
        loop = asyncio.get_running_loop()
        session = next(iter(entries.values())).batch._session
        self.snapshot_rpcs += 1
        self.polled_handles += len(entries)

        from .client import _POLL_TERMINAL_STATUS_CODES

        seen, retrying = set(), set()
        call = connection = None
        # Results read from the stream and not yet settled; each settles as
        # soon as its decode finishes, even while the stream waits.
        decoding: set[asyncio.Task] = set()
        try:
            model_id = next(iter(entries.values())).batch._model_id
            session._check_heartbeat_health()
            if session._before_poll is not None:
                await loop.run_in_executor(self.executor, session._before_poll)
            remaining = (
                max(entry.batch._deadline for entry in entries.values())
                - time.monotonic()
            )
            if remaining <= 0:
                raise RiverTimeoutError("Sampling timed out before result retrieval")
            request = pb2.RetrieveSamplingResultsRequest(request_ids=list(entries))
            if model_id is not None:
                request.model_id = model_id
            connection = self._connection(session, stream=True)
            connection.streams += 1
            call = connection.stub.RetrieveSamplingResults(
                request,
                metadata=session._live_metadata,
                timeout=min(30.0, remaining),
            )
            async for item in call:
                id = item.request_id
                if id not in entries or id in seen:
                    raise RiverError(
                        "Invalid sampling snapshot: unknown or duplicate handle"
                    )
                seen.add(id)
                kind = item.WhichOneof("response")
                if kind == "pending":
                    continue
                entry = entries[id]
                if entry.future.done():
                    del entries[id], entry, item
                    continue
                try:
                    if kind == "failed":
                        raise RiverError(
                            f"{item.failed.error_category}: {item.failed.message}"
                        )
                    if kind == "error":
                        error = _retrieval_error(item.error)
                        if error.status_code not in _POLL_TERMINAL_STATUS_CODES:
                            self._fail_or_retry(entry, error, True)
                            retrying.add(id)
                            continue
                        raise error
                    if kind != "inference":
                        raise RiverError("Missing sampling result")
                    # Keep reading while earlier results decode, but bound how
                    # many a stream holds to retain backpressure.
                    decoding.add(
                        asyncio.create_task(
                            self._settle(
                                entries,
                                id,
                                entry,
                                loop.run_in_executor(
                                    self.executor,
                                    entry.batch._parse_result,
                                    entry.index,
                                    item.inference,
                                ),
                            )
                        )
                    )
                except Exception as error:
                    if not entry.future.done():
                        entry.future.set_exception(error)
                finally:
                    if entry.future.done():
                        del entries[id]
                    del entry, item
                if len(decoding) >= _DECODE_AHEAD:
                    _, decoding = await asyncio.wait(
                        decoding, return_when=asyncio.FIRST_COMPLETED
                    )
            await asyncio.gather(*decoding)
            if len(seen) != len(request.request_ids):
                raise RiverError("Incomplete sampling snapshot")
        except Exception as error:
            # Results already read are delivered, not retried.
            await asyncio.gather(*decoding)
            retry = isinstance(error, grpc.RpcError)
            if retry:
                error = RiverConnectionError.from_grpc_error(
                    error, "Retrieving samples"
                )
            for id, entry in entries.items():
                if not entry.future.done():
                    self._fail_or_retry(entry, error, retry)
                    retrying.add(id)
        finally:
            for task in decoding:
                task.cancel()
            await asyncio.gather(*decoding, return_exceptions=True)
            decoding.clear()
            if call is not None:
                call.cancel()
            if connection is not None:
                connection.streams -= 1
            self._release(entries, retrying)
            self.wake()

    def _release(self, entries: dict[str, _Entry], retrying: set[str]):
        """Return a finished snapshot's pending handles to the idle queue."""
        now = time.monotonic()
        for id, entry in entries.items():
            entry.busy = False
            if id not in retrying:
                entry.retries, entry.delay = 0, 0.5
                entry.next_poll = now + entry.batch._poll_interval
            if not entry.future.done() and self._entries.get(id) is entry:
                heapq.heappush(self._idle, (entry.next_poll, entry.order, id))

    async def _settle(self, entries, id, entry, decode):
        try:
            sample = await decode
        except Exception as error:
            if not entry.future.done():
                entry.future.set_exception(error)
        else:
            if not entry.future.done():
                entry.future.set_result(sample)
            del sample
        finally:
            if entry.future.done():
                entries.pop(id, None)

    @staticmethod
    def _fail_or_retry(entry, error, retry):
        from .client import (
            _POLL_MAX_RETRIES,
            _POLL_TERMINAL_STATUS_CODES,
            _is_transient_connection_error,
        )

        if (
            retry
            and isinstance(error, RiverConnectionError)
            and error.status_code not in _POLL_TERMINAL_STATUS_CODES
        ):
            if not _is_transient_connection_error(error):
                entry.retries += 1
            if entry.retries <= _POLL_MAX_RETRIES:
                entry.next_poll = time.monotonic() + entry.delay
                entry.delay = min(5.0, entry.delay * 2)
                return
        entry.future.set_exception(error)
