"""Server-pushed sampling results (``sampling_result_subscription_v1``).

The collector shards a session's handles over N ``SubscribeSamplingResults``
streams, each on its own connection. Each stream names the handles it waits
for and holds byte credit; the server sends each result once it is terminal.
One ``CreditAllocator`` per collector bounds received, undecoded bytes across
every stream: credit is granted only from ``budget - granted - held``. Streams
that end are reopened and re-watch their unresolved handles. A stream the
server cannot serve falls back to polling for a minute, and handles the server
does not push (``too_large``) or whose transfer was aborted twice are polled.
"""

from __future__ import annotations

import asyncio
import collections
import time
import zlib
from typing import TYPE_CHECKING, Any

import grpc

from ._proto import pb2

if TYPE_CHECKING:
    from .sampling import SamplingResultCollector, _Entry

FEATURE = "sampling_result_subscription_v1"
_PATH = "/river.api.v1.RiverService/SubscribeSamplingResults"
# Protocol limits: handles per watch/forget message and acknowledgements per
# credit message.
_WATCH_BATCH = 1024
_ACK_BATCH = 4096
# The server sends a heartbeat every 15 s; three missed means a dead stream,
# plus the transfer time of an announced result at the server's floor rate.
_SILENCE = 45.0
_TRANSFER_RATE = float(1 << 20)
_ABORTS_BEFORE_POLL = 2
_FALLBACK_SECONDS = 60.0
# Credit grants and acknowledgements wait at most this long to travel together
# in one message per stream.
_FLUSH_DELAY = 0.02
_ACK_RESEND_WINDOW = 1.0
# A request message that fails to send as the stream ends can mark the call
# INTERNAL just before the server's status arrives; that status replaces it
# within this long (see _EndStatus).
_STATUS_SETTLE = 1.0
_STATUS_POLL = 0.01
_SYNC_INTERVAL = 1.0
# Only a `result` response consumes credit: its field 1 key byte.
_RESULT_KEY = 0x0A
# Shards in the default count: one per 1,024 outstanding handles.
HANDLES_PER_SHARD = 1024
MIN_SHARDS, MAX_SHARDS = 2, 16


def default_shards(outstanding: int) -> int:
    """``clamp(ceil(outstanding / 1024), 2, 16)``."""
    return min(MAX_SHARDS, max(MIN_SHARDS, -(-outstanding // HANDLES_PER_SHARD)))


class CreditAllocator:
    """One byte budget across every stream of a collector.

    ``granted`` counts credit held by open streams and not yet received;
    ``held`` counts received result bytes not yet decoded or dropped. A
    reported need is served first, oldest first, and while one waits no other
    stream is topped up, so a large result is not starved by small ones. A
    need larger than the whole budget is granted once nothing else is granted
    or held.
    """

    def __init__(self, budget: int):
        self.budget = budget
        self.granted = 0
        self.held = 0
        self.shards: list[_Shard] = []
        self._needs: collections.deque[tuple[_Shard, int, float]] = collections.deque()
        self.credit_wait_seconds = 0.0
        self.credit_grants_after_need = 0

    def free(self) -> int:
        return self.budget - self.granted - self.held

    def share(self) -> int:
        return max(1, self.budget // max(1, len(self.shards)))

    def receive(self, shard: _Shard, nbytes: int) -> None:
        used = min(nbytes, shard.outstanding)
        shard.outstanding -= used
        self.granted -= used
        self.held += nbytes

    def release(self, shard: _Shard, nbytes: int) -> None:
        nbytes = min(nbytes, shard.outstanding)
        shard.outstanding -= nbytes
        self.granted -= nbytes

    def done(self, nbytes: int) -> None:
        self.held -= nbytes
        self.rebalance()

    def need(self, shard: _Shard, nbytes: int) -> None:
        self._needs = collections.deque(n for n in self._needs if n[0] is not shard)
        self._needs.append((shard, nbytes, time.monotonic()))
        self.rebalance()

    def detach(self, shard: _Shard) -> None:
        """A stream ended: its unreceived grant and need lapse."""
        self.release(shard, shard.outstanding)
        self._needs = collections.deque(n for n in self._needs if n[0] is not shard)
        self.rebalance()

    def _missing(self, shard: _Shard, needed: int) -> int | None:
        """Bytes to grant to meet a need now, or None if it must wait. Credit
        granted after the report already reached the stream and counts toward
        its need."""
        missing = max(0, needed - shard.outstanding)
        alone = self.granted - shard.outstanding == 0 and self.held == 0
        return missing if self.free() >= missing or alone else None

    def _next_need(self) -> tuple[int, int] | None:
        """The need to serve next: the oldest, or else a later one that
        already holds part of its credit and fits. Such credit cannot deliver
        anything until its need is met, so finishing it frees bytes for the
        oldest need sooner; needs holding nothing wait their turn, so freed
        bytes still accrue to the oldest."""
        for index, (shard, needed, _) in enumerate(self._needs):
            if index and not shard.outstanding:
                continue
            missing = self._missing(shard, needed)
            if missing is not None:
                return index, missing
        # Nothing waits to decode and every granted byte sits with a waiting
        # need: no credit can come back on its own. Serve the oldest anyway,
        # past the budget by at most the others' partial credit, as a need
        # larger than the budget is served once it is alone.
        if self._needs and self.held == 0:
            waiting = sum(shard.outstanding for shard, _, _ in self._needs)
            if self.granted == waiting:
                shard, needed, _ = self._needs[0]
                return 0, max(0, needed - shard.outstanding)
        return None

    def rebalance(self) -> None:
        self._needs = collections.deque(n for n in self._needs if n[0].open)
        while (served := self._next_need()) is not None:
            index, missing = served
            shard, _, since = self._needs[index]
            del self._needs[index]
            self.credit_wait_seconds += time.monotonic() - since
            self.credit_grants_after_need += 1
            if missing:
                self._grant(shard, missing)
        if self._needs:
            return
        share = self.share()
        for shard in self.shards:
            if shard.open and shard.active and shard.outstanding < share:
                amount = min(share - shard.outstanding, self.free())
                if amount > 0:
                    self._grant(shard, amount)

    def _grant(self, shard: _Shard, nbytes: int) -> None:
        shard.outstanding += nbytes
        self.granted += nbytes
        shard.send(credit=nbytes)


class _Shard:
    """One subscription stream's handles and its state across reconnects."""

    def __init__(self, group: _Group, index: int):
        self.group = group
        self.index = index
        self.members: dict[str, _Entry] = {}
        self.pending_acks: list[str] = []
        # Credit granted and not yet sent; it travels with the next flush.
        self.pending_credit = 0
        self.watched: set[str] = set()
        self.outstanding = 0
        self.active = True
        self.open = False
        self.poll_until = 0.0
        self.announced: tuple[str, int] | None = None
        self.event = asyncio.Event()
        self.queue: asyncio.Queue | None = None
        # Acknowledgements sent on the open stream, with when: if the server
        # ends the stream before reading them, the next stream sends them again.
        self.sent_acks: collections.deque[tuple[float, list[str]]] = collections.deque()
        # Acknowledgements already sent again once, which are not repeated.
        self.resent: set[str] = set()
        self.task: asyncio.Task | None = None
        self._flush_timer: asyncio.TimerHandle | None = None

    def polling(self, now: float) -> bool:
        return now < self.poll_until

    def send(self, *, credit: int = 0, acks: bool = False) -> None:
        """Add ``credit`` to the next message; with ``acks``, send it now
        with up to one batch of pending acknowledgements.

        Each message is a small DATA frame, and an HTTP/2 peer may count
        those against a per-connection budget (h2 answers a flood with
        GOAWAY ENHANCE_YOUR_CALM). Credit granted per decoded result is
        therefore coalesced with acknowledgements: a stream sends at most one
        message per ``_FLUSH_DELAY``, however many results it receives. A
        threshold on bytes would not bound that rate: large results return
        enough credit to cross any threshold every few results.
        """
        if self.queue is None:
            return
        self.pending_credit += credit
        if acks:
            self._send_pending()
        elif self.pending_credit:
            self._schedule_flush()

    def _send_pending(self) -> None:
        delivered, self.pending_acks = (
            self.pending_acks[:_ACK_BATCH],
            self.pending_acks[_ACK_BATCH:],
        )
        if delivered:
            now = time.monotonic()
            while self.sent_acks and self.sent_acks[0][0] < now - _ACK_RESEND_WINDOW:
                self.sent_acks.popleft()
            self.sent_acks.append((now, delivered))
        credit, self.pending_credit = self.pending_credit, 0
        if credit or delivered:
            self.queue.put_nowait(
                pb2.SamplingSubscriptionRequest(
                    credit=pb2.SamplingCredit(bytes=credit, delivered=delivered)
                )
            )

    def _schedule_flush(self) -> None:
        if self._flush_timer is None and self.queue is not None:
            loop = asyncio.get_running_loop()
            self._flush_timer = loop.call_later(_FLUSH_DELAY, self._flush)

    def acknowledge(self, request_id: str) -> None:
        self.pending_acks.append(request_id)
        self._schedule_flush()

    def finish(self) -> None:
        """Send pending acknowledgements and end the request stream; the
        server ends the subscription with OK after its current message."""
        if self.queue is not None:
            while self.pending_acks:
                self.send(acks=True)
            self.queue.put_nowait(None)

    def _flush(self) -> None:
        self._flush_timer = None
        while (self.pending_acks or self.pending_credit) and self.queue is not None:
            self._send_pending()

    def prune(self) -> None:
        """Drop resolved and polled members."""
        for request_id, entry in list(self.members.items()):
            if entry.future.done() or entry.poll_only:
                del self.members[request_id]

    def sync(self, now: float) -> None:
        """Watch due members, forget resolved or polled ones."""
        if self.queue is None:
            return
        watch, forget = [], []
        for request_id, entry in list(self.members.items()):
            if entry.future.done() or entry.poll_only:
                del self.members[request_id]
                if request_id in self.watched:
                    self.watched.discard(request_id)
                    forget.append(request_id)
            elif (
                request_id not in self.watched
                and not entry.busy
                and entry.next_poll <= now
            ):
                self.watched.add(request_id)
                watch.append(request_id)
        for start in range(0, len(forget), _WATCH_BATCH):
            self.queue.put_nowait(
                pb2.SamplingSubscriptionRequest(
                    forget=pb2.SamplingHandles(
                        request_ids=forget[start : start + _WATCH_BATCH]
                    )
                )
            )
        for start in range(0, len(watch), _WATCH_BATCH):
            self.queue.put_nowait(
                pb2.SamplingSubscriptionRequest(
                    watch=pb2.SamplingHandles(
                        request_ids=watch[start : start + _WATCH_BATCH]
                    )
                )
            )


class _Group:
    """The shards of one ``(session, model_id)``."""

    def __init__(self, session: Any, model_id: str | None, shards: int):
        self.session = session
        self.model_id = model_id
        self.shards = [_Shard(self, index) for index in range(shards)]

    def shard_for(self, request_id: str) -> _Shard:
        return self.shards[zlib.crc32(request_id.encode()) % len(self.shards)]


class _EndStatus:
    """The status a subscription call ended with, as the server sent it.

    grpc.aio sets a call's status to INTERNAL ("Internal error from Core")
    when a request message fails to send because the stream has just ended.
    A subscription sends credit and acknowledgements at any time, so this
    races every end. Set before the server's status is read, the server's
    status replaces it moments later; set after, it replaces the server's
    status for good. Either way a stream the server ends with OK, at its
    lifetime or to rotate, reads as failed, and a terminal status as a
    retryable INTERNAL. The done callback sees the first status set; a first
    INTERNAL waits briefly for the server's.
    """

    def __init__(self, call: grpc.aio.Call):
        self.call = call
        self.first: tuple[grpc.StatusCode, str] | None = None
        call.add_done_callback(self._on_done)

    def _on_done(self, call: grpc.aio.Call) -> None:
        code = _ready(call.code())
        if self.first is None and code is not None:
            self.first = (code, _ready(call.details()))

    async def error(self, raised: grpc.aio.AioRpcError) -> grpc.aio.AioRpcError | None:
        """None if the call ended with OK; otherwise ``raised``, or an error
        with the server's status if a failed send replaced it."""
        code, details = self.first or (raised.code(), raised.details())
        if code is grpc.StatusCode.INTERNAL:
            loop = asyncio.get_running_loop()
            deadline = loop.time() + _STATUS_SETTLE
            while (
                code := await self.call.code()
            ) is grpc.StatusCode.INTERNAL and loop.time() < deadline:
                await asyncio.sleep(_STATUS_POLL)
            details = await self.call.details()
        if code is grpc.StatusCode.OK:
            return None
        if code == raised.code():
            return raised
        return grpc.aio.AioRpcError(
            code,
            raised.initial_metadata(),
            raised.trailing_metadata(),
            details,
            raised.debug_error_string(),
        )


def _ready(accessor: Any) -> Any:
    """The result of a call's status accessor, which completes without
    waiting once the call has a status; None if it would wait."""
    try:
        accessor.send(None)
    except StopIteration as done:
        return done.value
    accessor.close()
    return None


async def run_shard(collector: SamplingResultCollector, shard: _Shard) -> None:
    """Keep one subscription open while the shard has handles."""
    from .client import _POLL_TERMINAL_STATUS_CODES
    from .types import RiverConnectionError

    backoff = 0.5
    # A closing collector still opens one stream to deliver acknowledgements.
    while not collector._closed or shard.pending_acks:
        # Resolved handles are dropped here too, so a shard that is polling
        # or idle never retains finished results.
        shard.prune()
        now = time.monotonic()
        if shard.polling(now):
            await asyncio.sleep(min(_SYNC_INTERVAL, shard.poll_until - now))
            continue
        if not shard.members and not shard.pending_acks:
            shard.event.clear()
            try:
                await asyncio.wait_for(shard.event.wait(), _SYNC_INTERVAL)
            except TimeoutError:
                pass
            continue
        try:
            await _stream(collector, shard)
            backoff = 0.5
        except asyncio.CancelledError:
            raise
        except grpc.aio.AioRpcError as error:
            code = error.code()
            if code in (
                grpc.StatusCode.UNIMPLEMENTED,
                grpc.StatusCode.RESOURCE_EXHAUSTED,
            ):
                # An older replica or a full subscription limit: poll a while.
                collector.subscription_fallbacks += 1
                shard.poll_until = time.monotonic() + _FALLBACK_SECONDS
                for request_id, entry in list(shard.members.items()):
                    collector._requeue(request_id, entry)
                continue
            if code.name in _POLL_TERMINAL_STATUS_CODES:
                # As the poller: a terminal status fails the handles at once.
                _fail(
                    collector,
                    shard,
                    RiverConnectionError.from_grpc_error(error, "Receiving samples"),
                )
                continue
            collector.subscription_reconnects += 1
            await asyncio.sleep(backoff)
            backoff = min(5.0, backoff * 2)
        except Exception as error:  # noqa: BLE001 - surfaced through futures
            _fail(collector, shard, error)
            await asyncio.sleep(backoff)
            backoff = min(5.0, backoff * 2)


def _fail(collector: SamplingResultCollector, shard: _Shard, error: Exception) -> None:
    """Fail the handles still awaiting delivery; received ones settle from
    their decodes, as the poller lets read results settle."""
    for request_id, entry in list(shard.members.items()):
        if entry.busy:
            continue
        if not entry.future.done():
            entry.future.set_exception(error)
        del shard.members[request_id]
    # The session cannot deliver them now; the store's own expiry applies.
    shard.pending_acks.clear()
    collector.wake()


async def _stream(collector: SamplingResultCollector, shard: _Shard) -> None:
    group = shard.group
    session = group.session
    loop = asyncio.get_running_loop()
    session._check_heartbeat_health()
    if session._before_poll is not None:
        await loop.run_in_executor(collector.executor, session._before_poll)
    channel = collector._subscription_channel(shard)
    queue: asyncio.Queue = asyncio.Queue()
    open_message = pb2.SamplingSubscriptionOpen(credit_bytes=0)
    if group.model_id is not None:
        open_message.model_id = group.model_id

    async def requests():
        yield pb2.SamplingSubscriptionRequest(open=open_message)
        while (message := await queue.get()) is not None:
            yield message

    call = channel.stream_stream(
        _PATH,
        request_serializer=pb2.SamplingSubscriptionRequest.SerializeToString,
        response_deserializer=None,
    )(requests(), metadata=session._live_metadata)
    end_status = _EndStatus(call)
    collector.subscription_streams_opened += 1
    shard.queue, shard.watched, shard.announced = queue, set(), None
    shard.outstanding, shard.active, shard.open = 0, True, True
    shard.sent_acks.clear()
    pump = asyncio.create_task(_pump(collector, shard))
    ended: float | None = None
    try:
        while shard.pending_acks:
            shard.send(acks=True)
        shard.sync(time.monotonic())
        if not shard.members or collector._closed:
            # Opened only to deliver acknowledgements a previous stream could
            # not: end it once they are sent.
            shard.finish()
        collector._credit.rebalance()
        while True:
            silence = _SILENCE
            if shard.announced is not None:
                silence += shard.announced[1] / _TRANSFER_RATE
            read = asyncio.ensure_future(call.read())
            done, _ = await asyncio.wait(
                {read, pump}, timeout=silence, return_when=asyncio.FIRST_COMPLETED
            )
            if pump in done:
                # A result read in the same wakeup is complete: keep it, so
                # it settles from its decode instead of failing below.
                if read in done and not read.cancelled() and read.exception() is None:
                    raw = read.result()
                    if raw is not grpc.aio.EOF:
                        _on_message(collector, shard, raw)
                    del raw
                else:
                    read.cancel()
                # A failed liveness check: surfaced through the handles.
                raise pump.exception() or RuntimeError("subscription pump ended")
            if read not in done:
                read.cancel()
                collector.subscription_reconnects += 1
                _note_abort(collector, shard)
                return
            raw = read.result()
            # Drop every reference to the message before waiting again: once
            # decoded, its bytes are no longer charged to the budget.
            del read, done
            if raw is grpc.aio.EOF:
                break
            _on_message(collector, shard, raw)
            del raw
        # EOF: the server ended with OK (lifetime or rotation); a failure
        # raises from read() instead.
    except grpc.aio.AioRpcError as raised:
        # The stream has ended. While its status settles, messages wait for
        # the next stream, and the acknowledgements to send again are those
        # recent at the end.
        ended = time.monotonic()
        shard.queue = None
        error = await end_status.error(raised)
        if error is None:
            # The server ended with OK while a request message was in
            # flight: an ended stream, not a failure.
            return
        _note_abort(collector, shard)
        if error is raised:
            raise
        raise error from raised
    finally:
        pump.cancel()
        await asyncio.gather(pump, return_exceptions=True)
        shard.open = False
        shard.queue = None
        queue.put_nowait(None)
        call.cancel()
        collector._credit.detach(shard)
        # Handles the stream was watching are re-watched by the next stream.
        shard.watched.clear()
        # A stream the server ended may not have read its last
        # acknowledgements: send recent ones again, once (retrieval reports
        # are idempotent).
        recent = (time.monotonic() if ended is None else ended) - _ACK_RESEND_WINDOW
        again = [
            request_id
            for sent, ids in shard.sent_acks
            if sent >= recent
            for request_id in ids
            if request_id not in shard.resent
        ]
        shard.resent = set(again)
        shard.pending_acks.extend(again)
        shard.sent_acks.clear()
        if shard._flush_timer is not None:
            shard._flush_timer.cancel()
            shard._flush_timer = None
        # Credit not yet sent was counted as granted; detach released it.
        shard.pending_credit = 0


async def _pump(collector: SamplingResultCollector, shard: _Shard) -> None:
    """Re-sync watched handles on registration and once a second, and keep
    the session's liveness checks running while handles are watched."""
    loop = asyncio.get_running_loop()
    session = shard.group.session
    last_liveness = time.monotonic()
    while True:
        try:
            await asyncio.wait_for(shard.event.wait(), _SYNC_INTERVAL)
        except TimeoutError:
            pass
        shard.event.clear()
        now = time.monotonic()
        shard.sync(now)
        if shard.watched and now - last_liveness >= _SYNC_INTERVAL:
            last_liveness = now
            session._check_heartbeat_health()
            if session._before_poll is not None:
                await loop.run_in_executor(collector.executor, session._before_poll)


def _note_abort(collector: SamplingResultCollector, shard: _Shard) -> None:
    """A result announced but not received counts toward polling it."""
    if shard.announced is None:
        return
    request_id, _ = shard.announced
    shard.announced = None
    entry = shard.members.get(request_id)
    if entry is not None:
        entry.aborts += 1
        if entry.aborts >= _ABORTS_BEFORE_POLL:
            entry.poll_only = True
            collector._requeue(request_id, entry)


def _on_message(collector: SamplingResultCollector, shard: _Shard, raw: bytes) -> None:
    allocator = collector._credit
    if raw[:1] == bytes((_RESULT_KEY,)):
        allocator.receive(shard, len(raw))
        shard.announced = None
        collector.pushed_bytes += len(raw)
        request_id = _result_request_id(raw)
        entry = collector._entries.get(request_id) if request_id else None
        if entry is not None and (entry.busy or entry.future.done()):
            # Already received (decoding) or resolved: drop it at once.
            collector.duplicate_results += 1
            shard.acknowledge(request_id)
            allocator.done(len(raw))
            return
        if entry is not None:
            # Received: neither a reconnect nor a sync watches it again, and
            # a failure elsewhere leaves it to its decode.
            entry.busy = True
        task = asyncio.ensure_future(_settle(collector, shard, raw))
        collector._decoding.add(task)
        task.add_done_callback(collector._decoding.discard)
        return
    response = pb2.SamplingSubscriptionResponse.FromString(raw)
    kind = response.WhichOneof("message")
    if kind == "credit":
        allocator.release(shard, response.credit.released_bytes)
        if response.credit.needed_bytes:
            shard.active = True
            allocator.need(shard, response.credit.needed_bytes)
        else:
            # The stream had nothing to send; it asks again when it does.
            shard.active = False
            allocator.rebalance()
    elif kind == "start":
        shard.announced = (response.start.request_id, response.start.bytes)
    elif kind == "too_large":
        request_id = response.too_large.request_id
        shard.watched.discard(request_id)
        entry = shard.members.pop(request_id, None)
        if entry is not None:
            entry.poll_only = True
            collector.not_pushed += 1
            collector._requeue(request_id, entry)


def _result_request_id(raw: bytes) -> str | None:
    """The `result.request_id` of an encoded response, read from its
    leading fields without parsing the rest; None if it is not first."""

    def varint(offset: int) -> tuple[int, int]:
        value = shift = 0
        while offset < len(raw):
            byte = raw[offset]
            value |= (byte & 0x7F) << shift
            offset += 1
            if byte < 0x80:
                return value, offset
            shift += 7
        raise ValueError("truncated varint")

    try:
        _, offset = varint(1)  # the result's length, after its key
        if offset >= len(raw) or raw[offset] != 0x0A:
            return None
        length, offset = varint(offset + 1)
        return raw[offset : offset + length].decode()
    except (ValueError, UnicodeDecodeError):
        return None


async def _settle(
    collector: SamplingResultCollector, shard: _Shard, raw: bytes
) -> None:
    """Decode one pushed result off the event loop and resolve its future."""
    from .sampling import _retrieval_error

    loop = asyncio.get_running_loop()
    size = len(raw)
    try:
        async with collector._decode_slots:
            result = (
                await loop.run_in_executor(
                    collector.executor, pb2.SamplingSubscriptionResponse.FromString, raw
                )
            ).result
            del raw
            request_id = result.request_id
            # The handle stays in `watched` until it resolves, and busy across
            # reconnects, so no sync watches it again while it decodes.
            entry = collector._entries.get(request_id)
            if entry is None or entry.future.done():
                collector.duplicate_results += 1
                shard.watched.discard(request_id)
                shard.acknowledge(request_id)
                return
            entry.busy = True  # set on receipt unless the ID was not peeked
            kind = result.WhichOneof("response")
            if kind == "inference":
                try:
                    sample = await loop.run_in_executor(
                        collector.executor,
                        entry.batch._parse_result,
                        entry.index,
                        result.inference,
                    )
                except Exception as error:  # noqa: BLE001 - delivered to the caller
                    _resolve(collector, shard, request_id, entry, error=error)
                else:
                    _resolve(collector, shard, request_id, entry, sample=sample)
                    shard.acknowledge(request_id)
            elif kind == "failed":
                from .types import RiverError

                _resolve(
                    collector,
                    shard,
                    request_id,
                    entry,
                    error=RiverError(
                        f"{result.failed.error_category}: {result.failed.message}"
                    ),
                )
            elif kind == "error":
                from .client import _POLL_TERMINAL_STATUS_CODES

                error = _retrieval_error(result.error)
                if error.status_code in _POLL_TERMINAL_STATUS_CODES:
                    _resolve(collector, shard, request_id, entry, error=error)
                else:
                    # Watch it again after the usual backoff, or poll it
                    # while the shard is polling.
                    collector._fail_or_retry(entry, error, True)
                    entry.busy = False
                    shard.watched.discard(request_id)
                    if entry.future.done():
                        _resolve(collector, shard, request_id, entry)
                    else:
                        collector._requeue(request_id, entry)
                    shard.event.set()
            else:
                from .types import RiverError

                _resolve(
                    collector,
                    shard,
                    request_id,
                    entry,
                    error=RiverError("Missing sampling result"),
                )
    finally:
        collector._credit.done(size)


def _resolve(collector, shard, request_id, entry, *, sample=None, error=None):
    entry.busy = False
    shard.watched.discard(request_id)
    if not entry.future.done():
        if error is not None:
            entry.future.set_exception(error)
        elif sample is not None:
            entry.future.set_result(sample)
    if entry.future.done():
        collector.pushed_results += 1
        shard.members.pop(request_id, None)
        collector._entries.pop(request_id, None)
        collector.wake()
